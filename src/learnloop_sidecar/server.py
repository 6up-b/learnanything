from __future__ import annotations

import json
import logging
import sqlite3
import time
from contextlib import nullcontext
from typing import Any, TextIO

from pydantic import ValidationError

import learnloop_sidecar.handlers  # noqa: F401
from learnloop import provenance
from learnloop.db import writer_fence
from learnloop.vault.repository import ConfigBehindDatabase, config_behind_database, vault_writes
from learnloop.ai import plan_fallback
from learnloop.ai.execution import record_model_calls
from learnloop.ai.model_use import ModelUseNotAccepted
from learnloop.attempts.completion_lock import AttemptCompletionBusy
from learnloop.ids import new_ulid
from learnloop_sidecar.context import UNSERVABLE, SidecarContext, unservable_error
from learnloop_sidecar.dto import to_camel
from learnloop.content.sources.exam_material import SourceSetsUnreadable
from learnloop_sidecar.errors import SidecarError, json_rpc_error, sidecar_error, waiting_for_ok_error
from learnloop_sidecar.handlers.practice import submission_key
from learnloop_sidecar.logging import log_event
from learnloop_sidecar.registry import METHOD_REGISTRY

LOG = logging.getLogger(__name__)

_INTERNAL_ERROR_MESSAGE = (
    "LearnLoop could not confirm whether this action completed. Check the current "
    "state before trying it again."
)


def serve(stdin: TextIO, stdout: TextIO) -> None:
    ctx = SidecarContext()
    try:
        for raw_line in stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
            except json.JSONDecodeError as exc:
                _write(stdout, {"jsonrpc": "2.0", "id": None, "error": json_rpc_error(-32700, str(exc))})
                continue
            response = _handle(ctx, request)
            if response is not None:
                _write(stdout, response)
            if ctx.shutdown_requested:
                break
    finally:
        # Shutdown or EOF: every background owner stops (bounded joins) and
        # map builds stop writing.
        ctx.close()


def _handle(ctx: SidecarContext, request: Any, *, trace_id: str | None = None) -> dict[str, Any] | None:
    """One RPC under its trace (ADR-017): a new one per request, or the phone host's, which it births first.

    The trace reaches every model call's receipt, every log event and every
    decision record this request makes, and the threads it starts in a copied
    context; it ends with the request.
    """

    with provenance.trace_scope(trace_id):
        try:
            return _handle_request(ctx, request)
        except writer_fence.WriterFenceRefusal:
            # The last boundary of every request, on every host that dispatches here (the desktop's stdio loop, the
            # phone host's workers): a refusal raised while another failure was being answered (a recovery's
            # reload, an error handler's own record) is answered too, and the host keeps serving.
            return _refused_again(request)


def _handle_request(ctx: SidecarContext, request: Any) -> dict[str, Any] | None:
    if (
        not isinstance(request, dict)
        or request.get("jsonrpc") != "2.0"
        or not isinstance(request.get("method"), str)
        or not request["method"]
    ):
        return {"jsonrpc": "2.0", "id": _request_id(request), "error": json_rpc_error(-32600, "Invalid request.")}
    request_id = request.get("id")
    method_name = request["method"]
    if request_id is None and str(method_name).startswith("$/"):
        return None
    spec = METHOD_REGISTRY.get(method_name)
    if spec is None:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": json_rpc_error(-32601, f"Unknown method {method_name}."),
        }
    started = time.perf_counter()
    log_event("rpc.request", method=method_name, id=request_id)
    offer: dict[str, Any] | None = None
    params = None
    try:
        raw_params = request.get("params")
        params = spec.params_model.model_validate({} if raw_params is None else raw_params)
        # T1 landing redesign D (owner Q1-Q3): every RPC is one request of the
        # action ``method_name``. A grant names the action that asked, so it
        # counts here only when this method's own offer was answered; the
        # work this request creates belongs to it and is listed on its offer.
        _reload_after_a_refusal_elsewhere(ctx)
        # The writer fence: everything this request writes is bound to the vault it computes from, the
        # context's, whatever another context or thread of this process loaded since.
        with plan_fallback.request(getattr(ctx, "vault_root", None), method_name), \
                plan_fallback.collecting(origin=method_name) as offers, \
                _observed_model_calls(ctx, method_name, params), \
                _foreground(method_name), \
                vault_writes(getattr(ctx, "vault", None)):
            try:
                result = spec.handler(ctx, params)
                # Round 5, Medium 3: a response that reports a batch shows that
                # batch's queued offer (once), so a press whose work runs later
                # (a book card's build) asks on the read that follows it.
                plan_fallback.relay_batch_offers(_reported_batches(result))
            except SidecarError as exc:
                plan_fallback.relay_batch_offers(_reported_batches(exc.details))
                _attach_fallback_offer(exc, _offered(ctx, offers, method_name))
                raise
            except BaseException:
                # Review F8: an error that is not a SidecarError keeps the offer too.
                offer = _offered(ctx, offers, method_name)
                raise
        result = _with_fallback_offer(result, _offered(ctx, offers, method_name))
    except ValidationError as exc:
        if method_name in {"figure.request", "reader.figure_request", "reader.figure_revise"} and params is None:
            from learnloop.figures import records

            if ctx.repository is not None:
                records.write_records(ctx.repository, [records.request_record(None, status="refused", rule="validation_error")])
        log_event("rpc.error", method=method_name, id=request_id, code="validation_error",
                  duration_ms=_elapsed_ms(started))
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": json_rpc_error(
                -32602,
                "Invalid params.",
                stable_code="validation_error",
                details={"errors": _safe_validation_errors(exc)},
            ),
        }
    except SidecarError as exc:
        log_event("rpc.error", method=method_name, id=request_id, code=exc.code,
                  message=exc.message, duration_ms=_elapsed_ms(started))
        return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(exc)}
    except SourceSetsUnreadable as exc:
        # Every exam-material reader refuses a vault whose source sets did not load. The refusal is
        # the answer (never "no exam material"): the learner is told which file and how to fix it.
        LOG.warning("source sets unreadable (%s)", "; ".join(exc.reasons))
        refusal = SidecarError(exc.code, str(exc))
        log_event("rpc.error", method=method_name, id=request_id, code=refusal.code,
                  duration_ms=_elapsed_ms(started))
        return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(refusal)}
    except UNSERVABLE as exc:
        # A load refused (initialize, a reload, a settings save's reload): unmapped, it reaches the desktop as an
        # internal error with no message, and the message is what names the command to run.
        refusal = unservable_error(exc)
        log_event("rpc.error", method=method_name, id=request_id, code=refusal.code,
                  duration_ms=_elapsed_ms(started))
        return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(refusal)}
    except ModelUseNotAccepted:
        # Model work that no early check stopped: nothing was sent, and the learner is asked.
        waiting = waiting_for_ok_error()
        log_event("rpc.error", method=method_name, id=request_id, code=waiting.code,
                  duration_ms=_elapsed_ms(started))
        return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(waiting)}
    except (sqlite3.IntegrityError, writer_fence.WriterFenceRefusal) as exc:
        if not writer_fence.is_refusal(exc):
            return _internal_error(request_id, method_name, started, offer=offer)
        refusal = _fenced_write_error(ctx, details=getattr(exc, "details", None))
        log_event("rpc.error", method=method_name, id=request_id, code=refusal.code,
                  message=refusal.message, duration_ms=_elapsed_ms(started))
        return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(refusal)}
    except (sqlite3.OperationalError, AttemptCompletionBusy) as exc:
        busy = _busy_error(exc)
        if busy is None:
            return _internal_error(request_id, method_name, started, offer=offer)
        log_event("rpc.error", method=method_name, id=request_id, code=busy.code,
                  message=busy.message, duration_ms=_elapsed_ms(started))
        return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(busy)}
    except Exception:
        return _internal_error(request_id, method_name, started, offer=offer)
    log_event("rpc.response", method=method_name, id=request_id, duration_ms=_elapsed_ms(started))
    if request_id is None:
        return None
    return {"jsonrpc": "2.0", "id": request_id, "result": result if result is not None else {"ok": True}}


def _offered(ctx: SidecarContext, offers: plan_fallback.OfferCollector, method_name: str) -> dict[str, Any] | None:
    """Mint this response's offer (redesign D): the action that asked, its units, the vault's epoch.

    The action is this request's method, or, for an offer relayed from a job
    or a batch, the method that started it (never the poll's). The hint the
    desktop gets carries ``fallback_offer_id`` (what "Use OpenRouter instead"
    answers) and ``fallback_origin`` ("Not now" mutes that action).
    """

    hint, vault_key = plan_fallback.take_offer(offers, getattr(ctx, "vault_root", None))
    if hint is None or vault_key is None:
        return None
    hint.pop("fallback_vault", None)
    hint.pop("fallback_epoch", None)
    origin = str(hint.get("fallback_origin") or method_name)
    units = [(str(kind), str(unit)) for kind, unit in hint.pop("fallback_units", None) or []]
    offer_id = plan_fallback.mint_offer(vault_key, hint, origin, units)
    if offer_id is None:
        return None
    return {**hint, "fallback_origin": origin, "fallback_offer_id": offer_id}


_BATCH_KEYS = frozenset({"batch_id", "batchId", "build_batch_id", "buildBatchId", "import_batch_id",
                         "importBatchId", "generation_batch_id", "generationBatchId"})


def _reported_batches(value: Any, depth: int = 0) -> list[str]:
    """The ingest batch ids a response reports, in order (bounded walk)."""

    found: list[str] = []
    if depth > 8:
        return found
    if isinstance(value, dict):
        # A batch row itself (``list_ingest_batches``, ``get_ingest_batch``).
        if ("workflow_type" in value or "workflowType" in value) and isinstance(value.get("id"), str):
            found.append(value["id"])
        for key, child in value.items():
            if key in _BATCH_KEYS and isinstance(child, str) and child:
                found.append(child)
            elif isinstance(child, (dict, list)):
                found.extend(_reported_batches(child, depth + 1))
    elif isinstance(value, list):
        for child in value[:500]:
            found.extend(_reported_batches(child, depth + 1))
    return found


def _attach_fallback_offer(exc: SidecarError, hint: dict[str, Any] | None) -> None:
    """Plan-first transport T1: an unavailable ChatGPT-plan route offers OpenRouter.

    The typed hint (``fallback_available``, ``fallback_tasks``,
    ``fallback_profile``) rides on the error's details; the desktop shows
    "Use OpenRouter instead", which calls ``ai_use_fallback``. An offer only.
    """

    if hint is not None and "fallback_available" not in exc.details:
        exc.details = {**exc.details, **hint}


def _with_fallback_offer(result: Any, hint: dict[str, Any] | None) -> Any:
    """The same hint on a result that degraded instead of failing (a dict result only).

    Results are camelCase (``versioned``): ``fallbackAvailable``,
    ``fallbackTasks``, ``fallbackProfile``; error details keep snake_case.
    """

    if hint is None or not isinstance(result, dict) or "fallbackAvailable" in result:
        return result
    return {**result, **to_camel(hint)}


def _foreground(method_name: str):
    """RW5d P5 (spec §10b.4): a learner-facing method in flight is foreground work, which
    background figure prebuilds yield to (no prebuild starts while it runs)."""

    from learnloop.figures.foreground import FOREGROUND_METHODS, foreground

    kind = FOREGROUND_METHODS.get(method_name)
    return foreground(kind) if kind is not None else nullcontext()


def _observed_model_calls(ctx: SidecarContext, method_name: str, params: Any):
    """Record every model call the handler makes, owned by its submission or RPC."""

    repository = ctx.repository
    if repository is None:
        return nullcontext()
    submission_id = submission_key(params)
    owner_kind = "submission" if submission_id else "sidecar_rpc"
    owner_id = submission_id or f"{method_name}:{new_ulid()}"
    return record_model_calls(repository, owner_kind=owner_kind, owner_id=owner_id)


def _fenced_write_error(ctx: SidecarContext, *, details: dict[str, Any] | None = None) -> SidecarError:
    """The writer fence refused a write (``learnloop.db.writer_fence``): the vault was upgraded after this process
    loaded it. Nothing of the write was saved; the context reloads the vault, so a retry runs under the new tag.

    ``details``: what the refused unit of work said about itself (a lesson step, LS4: its lesson, its input's outbox
    state and what *Try again* does), passed on to the screen."""

    reloaded = True
    try:
        # The load compares the config's tag with the database's before it writes anything.
        ctx.reload(maintenance=False)
    except ConfigBehindDatabase as behind:
        # the config itself disagrees with the database; reloading it again would refuse again.
        return SidecarError("vault_upgraded_while_open", str(behind), retryable=False, details=dict(details or {}))
    except (Exception, writer_fence.WriterFenceRefusal):  # noqa: BLE001 - the refusal is the answer; the next
        # request's own load reports what failed
        LOG.warning("reload after a fenced write failed", exc_info=True)
        reloaded = False
    behind = _config_behind(ctx) if reloaded else None
    if behind is not None:
        # the config itself disagrees with the database; reloading it again would refuse again.
        return SidecarError("vault_upgraded_while_open", behind, retryable=False, details=dict(details or {}))
    message = (
        "LearnLoop was upgraded while this vault was open, so that change was not saved. "
        + ("The vault has been reloaded: try again." if reloaded else "Restart LearnLoop, then try again.")
    )
    return SidecarError("vault_upgraded_while_open", message, retryable=reloaded, details=dict(details or {}))


def _config_behind(ctx: SidecarContext) -> str | None:
    try:
        return None if ctx.vault is None else config_behind_database(ctx.vault)
    except (Exception, writer_fence.WriterFenceRefusal):  # noqa: BLE001 - a diagnosis only; the refusal stands
        LOG.warning("could not compare the config with the database's tag", exc_info=True)
        return None


def _reload_after_a_refusal_elsewhere(ctx: SidecarContext) -> None:
    """Background work of this process met the fence since this context's last request (a job, a worker): reload the
    vault now if its tag is no longer the database's, so this request computes under the database's tag."""

    repository = getattr(ctx, "repository", None)
    vault = getattr(ctx, "vault", None)
    if repository is None or vault is None:
        return
    seen = writer_fence.refusals(repository.sqlite_path)
    if seen == getattr(ctx, "fence_refusals_seen", 0):
        return
    ctx.fence_refusals_seen = seen
    try:
        from contextlib import closing

        from learnloop.db.connection import connect

        with closing(connect(repository.sqlite_path, read_only=True)) as connection:
            recorded = writer_fence.recorded_tag(connection)
        if recorded is not None and recorded != vault.config.algorithms.algorithm_version:
            ctx.reload(maintenance=False)
    except (Exception, writer_fence.WriterFenceRefusal):  # noqa: BLE001 - the request itself meets the fence (or
        # the refused load) and reports it
        LOG.warning("reload after a refusal elsewhere failed", exc_info=True)


def _refused_again(request: Any) -> dict[str, Any] | None:
    """The answer to a refusal raised while another failure was being answered: nothing was saved, and this process
    could not recover by itself (it builds a response and logs; it calls nothing that writes)."""

    LOG.warning("the writer fence refused a write while a failure was being answered", exc_info=True)
    request_id = _request_id(request)
    if request_id is None:
        return None
    refusal = SidecarError(
        "vault_upgraded_while_open",
        "LearnLoop was upgraded while this vault was open, so that change was not saved. Restart LearnLoop, then "
        "try again.",
        retryable=False,
    )
    return {"jsonrpc": "2.0", "id": request_id, "error": sidecar_error(refusal)}


def _busy_error(exc: Exception) -> SidecarError | None:
    """Map lock contention to a retryable error; None for any other failure.

    The transaction that met the lock was rolled back. Retrying is the right
    response: submissions resume by their submission id rather than applying
    twice, and the other writes on these paths are idempotent.
    """

    if isinstance(exc, AttemptCompletionBusy):
        return SidecarError(
            "completion_busy",
            "Another LearnLoop process is finishing this attempt. Try again in a moment.",
            retryable=True,
        )
    message = str(exc).lower()
    if message.startswith("database is locked") or message.startswith("database is busy"):
        return SidecarError(
            "database_busy",
            "The vault database is busy with another write. Try again in a moment.",
            retryable=True,
        )
    return None


def _internal_error(request_id: Any, method_name: str, started: float, *,
                    offer: dict[str, Any] | None = None) -> dict[str, Any]:
    LOG.exception("handler failed")
    log_event("rpc.error", level=logging.ERROR, method=method_name, id=request_id,
              code="internal", duration_ms=_elapsed_ms(started))
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": json_rpc_error(
            -32603,
            _INTERNAL_ERROR_MESSAGE,
            stable_code="internal",
            retryable=False,
            details={"method": method_name, "outcome": "unknown", **(offer or {})},
        ),
    }


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 2)


def _write(stdout: TextIO, response: dict[str, Any]) -> None:
    try:
        encoded = json.dumps(response, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        LOG.exception("sidecar response was not JSON serializable")
        encoded = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": response.get("id"),
                "error": json_rpc_error(
                    -32603,
                    _INTERNAL_ERROR_MESSAGE,
                    stable_code="internal",
                    retryable=False,
                    details={"phase": "serialize_response", "outcome": "unknown"},
                ),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    stdout.write(encoded + "\n")
    stdout.flush()


def _request_id(request: Any) -> Any:
    return request.get("id") if isinstance(request, dict) else None


def _safe_validation_errors(exc: ValidationError) -> list[dict[str, Any]]:
    """Return actionable Pydantic diagnostics without echoing request values.

    ``ValidationError.errors()`` includes the rejected ``input`` by default.
    Some sidecar inputs contain learner answers or API keys, and this data is
    forwarded through Tauri to the UI.  Location, type, and message are enough
    for schema-drift handling and field-level diagnostics.
    """

    return [
        {
            "location": list(error.get("loc") or ()),
            "type": error.get("type", "value_error"),
            "message": error.get("msg", "Invalid value."),
        }
        for error in exc.errors(include_url=False)
    ]
