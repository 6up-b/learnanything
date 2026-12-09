"""Request-scoped limits and durable call observations, without storage coupling.

An observer must durably accept a start before a paid request begins. A process
that disappears leaves an honest `started` receipt with unknown final usage.
Observers receive request text, schema, hashes and returned text for replay and
failure analysis. Provider credentials and inline media payloads are excluded.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import wraps
import hashlib
import json
import logging
from typing import Any, Callable, Generic, Protocol, TypeVar
from uuid import uuid4

from learnloop.ai import model_use
from learnloop.ai.errors import AIInterrupted, AIOutputTruncated
from learnloop.db.paid_capture import finishing
from learnloop.provenance import current_trace

logger = logging.getLogger(__name__)
T = TypeVar("T")

_observer: ContextVar[Callable[[str, dict[str, Any]], Any] | None] = ContextVar("model_observer", default=None)
_parent: ContextVar[str | None] = ContextVar("model_call_parent", default=None)
_output_limit: ContextVar[int | None] = ContextVar("model_output_limit", default=None)
_output_ceiling: ContextVar[int | None] = ContextVar("model_output_ceiling", default=None)
_metadata: ContextVar[dict[str, Any] | None] = ContextVar("model_call_metadata", default=None)
_budgets: ContextVar[dict[str, Any] | None] = ContextVar("model_call_budgets", default=None)
_single_request: ContextVar[bool] = ContextVar("model_single_request", default=False)
_labels: ContextVar[dict[str, str] | None] = ContextVar("model_call_labels", default=None)
_annotations: ContextVar[dict[str, Any] | None] = ContextVar("model_call_annotations", default=None)
_reasoning_effort: ContextVar[str | None] = ContextVar("model_reasoning_effort", default=None)
_withhold_input: ContextVar[bool] = ContextVar("model_withhold_input", default=False)
_withhold_output: ContextVar[bool] = ContextVar("model_withhold_output", default=False)
_truncation_retry: ContextVar[bool] = ContextVar("model_truncation_retry", default=False)
_request_gate: ContextVar["RequestGate | None"] = ContextVar("model_request_gate", default=None)
_background: ContextVar[bool] = ContextVar("model_background", default=False)
_output_observer: ContextVar[Callable[[str | None, int], Any] | None] = ContextVar("model_output_observer", default=None)
_input_capture: ContextVar[Callable[..., None] | None] = ContextVar("model_input_capture", default=None)


class PaidAnswerCapture(Protocol):
    """A paid answer's restorable envelope (lesson steps spec §8.1), written in the transaction that finishes the
    operation's receipt. The storage side is ``learnloop.db.stores.model_calls.PaidCapture``; this layer only binds
    the answer, hands the capture to the receipt store's finish (``learnloop.db.paid_capture``), and has it committed
    on its own when no receipt store took it (``committed`` still false)."""

    committed: bool

    def bind(self, answer: Any) -> None:
        ...

    def commit_alone(self) -> None:
        ...


@contextmanager
def capture_model_inputs(capture: Callable[..., None]):
    """Require durable input evidence before operation and physical dispatch."""
    token = _input_capture.set(capture)
    try:
        yield
    finally:
        _input_capture.reset(token)


@contextmanager
def background_model_work():
    """The ingest host owns these calls; no learner request is waiting for them."""

    token = _background.set(True)
    try:
        yield
    finally:
        _background.reset(token)


def background_model_work_active() -> bool:
    return _background.get()

#: Receipt labels a caller may attach to the calls in its context (router
#: spec §6.2): which judge answered, the versioned question set, and the hash
#: of the state it was given. Unknown labels are refused, never stored.
CALL_LABELS = frozenset({"judge", "question_set_version", "state_hash"})
JUDGE_LABELS = frozenset({"decider", "llm"})


@contextmanager
def withhold_receipt_input():
    """Calls started in this context keep no prompt text on their receipts.

    For a route whose prompt carries text that must not stay on a receipt (no caller
    since curriculum C2b: note text is learner text, owner 2026-11-01). The receipt
    keeps everything else: the prompt and schema
    hashes, the request identity it declared (so a paid answer is still recovered
    from its receipt), the usage and the answer (the verdicts). Nested contexts
    inherit it; there is no way to switch it back off inside one.
    """

    token = _withhold_input.set(True)
    try:
        yield
    finally:
        _withhold_input.reset(token)


@contextmanager
def withhold_receipt_text():
    """Calls started in this context keep neither prompt nor answer text on their receipts.

    For a call whose answer must exist in one store only: a lesson's generated delayed check (teacher TE6), sealed
    until it is served, would otherwise sit word for word in ``model_call_receipts``, which exports, receipts views and
    every receipt reader show. The receipt keeps its hashes, usage, status and budget, so the call is accounted and
    audited; a crash after the answer cannot be recovered from the receipt, and the job's next run writes it again.
    """

    tokens = (_withhold_input.set(True), _withhold_output.set(True))
    try:
        yield
    finally:
        _withhold_output.reset(tokens[1])
        _withhold_input.reset(tokens[0])


@contextmanager
def call_labels(**labels: str | None):
    """Label every model call started in this context on its receipt.

    ``judge`` is ``decider`` or ``llm``. Labels nest: an inner context adds to
    or replaces the outer one's values.
    """

    unknown = set(labels) - CALL_LABELS
    if unknown:
        raise ValueError(f"Unknown receipt labels: {', '.join(sorted(unknown))}")
    judge = labels.get("judge")
    if judge is not None and judge not in JUDGE_LABELS:
        raise ValueError(f"judge must be one of {sorted(JUDGE_LABELS)}")
    merged = {**(_labels.get() or {}), **{k: v for k, v in labels.items() if v is not None}}
    token = _labels.set(merged)
    try:
        yield
    finally:
        _labels.reset(token)


@contextmanager
def single_request():
    """Disable hidden paid retries/repairs for a caller-budgeted transport call.

    Wrap exactly one ``complete`` invocation per budget authorization. This is
    a transport policy, not a spend meter or a limit on caller-authored calls.
    Transports unable to bound their internal physical attempts must fail closed.
    Context-local state is restored even on failure and supports nested scopes.
    """

    token = _single_request.set(True)
    try:
        yield
    finally:
        _single_request.reset(token)


def single_request_active() -> bool:
    return _single_request.get()


@contextmanager
def annotate_calls(**notes: Any):
    """Add ``notes`` to the ``budget_json`` of every root receipt started here.

    Used for facts about why a request was sent, such as a truncation retry at
    double the output budget (``learnloop.ai.output_budget``). Notes nest.
    """

    merged = {**(_annotations.get() or {}), **notes}
    token = _annotations.set(merged)
    try:
        yield
    finally:
        _annotations.reset(token)


@contextmanager
def requested_reasoning_effort(effort: str | None):
    """Ask every request started here for ``effort`` (None keeps the profile's).

    A transport that supports a reasoning effort sends it (OpenRouter's
    ``reasoning.effort``, the Codex turn effort); others ignore it. The route
    owner resolves it from ``ai.route_reasoning_effort``.
    """

    token = _reasoning_effort.set(effort or None)
    try:
        yield
    finally:
        _reasoning_effort.reset(token)


def reasoning_effort_request() -> str | None:
    return _reasoning_effort.get()


@contextmanager
def truncation_retry_allowed():
    """Let the transport retry a truncated answer once at double the budget.

    For callers that admit every physical request as it starts (Slice 1's
    ``ReviewSpend``, the project probes) and so can pay for a retry the
    transport makes. Callers that own the retry (``single_request``) and
    owner-set budgets (``[ingest.budgets]``) never set it: there a truncation
    is raised, logged, and never answered past the budget.
    """

    token = _truncation_retry.set(True)
    try:
        yield
    finally:
        _truncation_retry.reset(token)


def truncation_retry_permitted() -> bool:
    return _truncation_retry.get()


def report_call_usage(values: dict[str, Any]) -> None:
    metadata = _metadata.get()
    if metadata is not None:
        for key, value in values.items():
            if key in {"input_tokens", "output_tokens", "cached_input_tokens", "cache_write_tokens", "reasoning_tokens", "cost"} and value is not None:
                metadata[key] = (metadata.get(key) or 0) + value
            else:
                metadata[key] = value


@contextmanager
def observe_model_output(observer: Callable[[str | None, int], Any]):
    """Tell ``observer`` as a streamed model request in this context produces output: with the request's receipt
    id (None where no receipt is kept) and how many non-empty output pieces it has streamed so far. A transport
    that does not stream reports nothing, so its silence never reads as a stalled reply."""

    token = _output_observer.set(observer)
    try:
        yield
    finally:
        _output_observer.reset(token)


def report_model_output(pieces: int) -> None:
    """The request in flight in this context has streamed ``pieces`` non-empty output pieces so far. A measurement
    only: what the observer does with it never touches the request (its failure is logged, never raised)."""

    observer = _output_observer.get()
    if observer is None:
        return
    try:
        observer(_parent.get(), pieces)
    except Exception:  # noqa: BLE001 - a measurement never fails the call it measures
        logger.exception("A model-output observer failed")


def content_key(payload: Any) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def model_settings(client: Any) -> dict[str, Any]:
    """The client settings that change what a request produces.

    Checkpoint keys include these so that switching the endpoint, reasoning
    effort, thinking mode or response format never replays output produced
    under different settings. Clients expose their settings as an
    ``AIProviderConfig`` (``profile``; a client with only ``config`` is read the same way).
    """

    profile = getattr(client, "profile", None) or getattr(client, "config", None)
    return {
        "provider": getattr(client, "provider_name", None) or getattr(client, "provider_type", None),
        "model": getattr(client, "model", None) or getattr(profile, "model", None),
        "endpoint": getattr(profile, "base_url", None) or getattr(client, "default_base_url", None),
        "reasoning_effort": getattr(profile, "reasoning_effort", None),
        "thinking": getattr(profile, "thinking", None),
        "response_format": getattr(profile, "response_format", None),
    }


class CheckpointStore(Protocol):
    """Where paid answers are kept (``model_work_checkpoints``; a ``Repository``)."""

    def model_checkpoint(self, cache_key: str) -> dict[str, Any] | None:
        ...

    def save_model_checkpoint(
        self, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None = None,
    ) -> None:
        ...

    def discard_model_checkpoint(self, cache_key: str, *, result: Any = None) -> None:
        ...


def request_key(
    *, purpose: str, prompt: Any, schema: Any = None, settings: dict[str, Any] | None = None,
    identity_extra: dict[str, Any] | None = None,
) -> str:
    """Checkpoint identity of one paid structured request: what it sends.

    The purpose, the rendered prompt, the result schema and the client
    settings that shape the answer (``model_settings``). The output budget is
    left out, so an answer that validated is reused under any budget; a caller
    adds it through ``identity_extra`` only where a truncated answer could
    still validate (the facet judge). Two older keys keep their bytes through
    ``identity_extra`` too: the inventory window names its schema by version,
    and the legacy window carries provider and model in place of settings.
    """

    identity: dict[str, Any] = {"purpose": purpose, "prompt": prompt}
    if schema is not None:
        identity["schema"] = schema
    if settings is not None:
        identity["settings"] = settings
    identity.update(identity_extra or {})
    return content_key(identity)


@dataclass(frozen=True)
class ModelCheckpoint(Generic[T]):
    """One paid answer's slot: load, validate, discard, save.

    ``read`` turns the stored result back into the answer and raises
    ``ValueError`` (a pydantic ``ValidationError`` is one), ``KeyError`` or
    ``TypeError`` when it no longer reads. Such an answer is discarded on load:
    checkpoints are write-once, so it would otherwise fail every retry of the
    work it was meant to save, and a budget preflight would count it as paid.
    """

    store: CheckpointStore
    key: str
    purpose: str
    read: Callable[[Any], T]

    def fetch(self) -> tuple[T, Any] | None:
        """The saved answer and the stored result it was read from (what :meth:`discard` names)."""

        saved = self.store.model_checkpoint(self.key)
        if saved is None:
            return None
        try:
            return self.read(saved["result"]), saved["result"]
        except (ValueError, KeyError, TypeError):
            self.discard(saved["result"])
            return None

    def load(self) -> T | None:
        fetched = self.fetch()
        return None if fetched is None else fetched[0]

    def save(self, result: Any, usage: dict[str, Any] | None = None) -> Any:
        """Save ``result`` and return the stored form :meth:`discard` names (kept only if
        nothing was saved under the key first: checkpoints are write-once)."""

        payload = result.model_dump(mode="json") if hasattr(result, "model_dump") else dict(result)
        self.store.save_model_checkpoint(self.key, purpose=self.purpose, result=payload, usage=usage)
        return payload

    def discard(self, stored: Any) -> None:
        """Drop the saved answer ``stored`` (from :meth:`fetch` or :meth:`save`), and only it:
        dropped by key alone, a rejection could delete a fresh answer another run saved since."""

        self.store.discard_model_checkpoint(self.key, result=stored)

    def answer(
        self, call: Callable[[], T], *, usage: Callable[[T], dict[str, Any]] | None = None,
    ) -> tuple[T, bool]:
        """The saved answer, or ``call()``'s saved before it is returned, and
        whether it was reused. ``call`` returns an answer it has already
        checked; the caller's budget checks come after, so an answer that is
        over budget is still kept for a retry under a larger one."""

        result, reused, _stored = self.answer_stored(call, usage=usage)
        return result, reused

    def answer_stored(
        self, call: Callable[[], T], *, usage: Callable[[T], dict[str, Any]] | None = None,
    ) -> tuple[T, bool, Any]:
        """:meth:`answer`, with the stored form of the answer served (what :meth:`discard` names)."""

        fetched = self.fetch()
        if fetched is not None:
            return fetched[0], True, fetched[1]
        result = call()
        return result, False, self.save(result, usage(result) if usage is not None else None)


def checkpointed(
    store: CheckpointStore, *, purpose: str, prompt: Any, schema: Any, settings: dict[str, Any] | None,
    result_model: type[T], identity_extra: dict[str, Any] | None = None,
    validate: Callable[[T], Any] | None = None,
) -> ModelCheckpoint[T]:
    """The checkpoint of one paid structured call keyed on what it sends
    (:func:`request_key`), reading its answer back as ``result_model`` and,
    when given, ``validate`` (which raises on an answer that no longer holds)."""

    def read(stored: Any) -> T:
        answer = result_model.model_validate(stored)  # type: ignore[attr-defined]
        if validate is not None:
            validate(answer)
        return answer

    key = request_key(purpose=purpose, prompt=prompt, schema=schema, settings=settings, identity_extra=identity_extra)
    return ModelCheckpoint(store, key, purpose, read)


@contextmanager
def observe_model_calls(observer: Callable[[str, dict[str, Any]], Any]):
    token = _observer.set(observer)
    try:
        yield
    finally:
        _observer.reset(token)


@contextmanager
def tee_model_calls(observer: Callable[[str, dict[str, Any]], Any], *, require_start: bool = False):
    """Also observe model calls with ``observer``, keeping the context's own observer.

    The existing observer runs first and its failures propagate. The added
    observer is best-effort by default. Set ``require_start`` when the
    request depends on state the added observer must persist before send.
    """

    previous = _observer.get()

    def both(action: str, event: dict[str, Any]) -> Any:
        result = previous(action, event) if previous is not None else None
        if require_start and action == "start":
            observer(action, event)
            return result
        try:
            observer(action, event)
        except Exception:  # noqa: BLE001 - a measurement never fails the call it measures
            logger.exception("A model-call observer failed on %s", action)
        return result

    token = _observer.set(both)
    try:
        yield
    finally:
        _observer.reset(token)


class RequestGate(Protocol):
    """Admission for each physical model request made in a context.

    ``admit`` runs immediately before a request is sent (before its receipt
    opens) and raises to refuse it; whatever it returns is handed back to
    ``settle`` with the usage the request reported, once it has finished.
    Transport retries, a provider's JSON repair and any follow-up call are
    physical requests of their own; the structured operation around them is
    not (``model_call(..., wrapper=True)``). Inventory workers run in copies
    of the context and share the gate, so a gate must be thread-safe.
    """

    def admit(self, client: Any, *, purpose: str, prompt: Any, budget: int | None) -> Any:
        ...

    def settle(self, admission: Any, usage: dict[str, Any]) -> None:
        ...


@contextmanager
def gate_model_requests(gate: RequestGate):
    """Admit every physical model request started in this context through ``gate``."""

    token = _request_gate.set(gate)
    try:
        yield gate
    finally:
        _request_gate.reset(token)


def active_request_gate() -> RequestGate | None:
    """The request gate installed in this context, if any: a caller adding a
    check of its own composes with it instead of replacing it."""

    return _request_gate.get()


class ModelEventStore(Protocol):
    def record_model_event(self, action: str, event: dict[str, Any], *, owner_kind: str, owner_id: str) -> None:
        ...


def record_model_calls(store: ModelEventStore, *, owner_kind: str, owner_id: str):
    """Observe every model call in this context into ``store`` under one owner.

    ``store`` is usually a ``Repository``; the owner names the unit of work
    (a sidecar request, a CLI command, a TUI session) whose calls these are.
    """

    return observe_model_calls(
        lambda action, event: store.record_model_event(action, event, owner_kind=owner_kind, owner_id=owner_id)
    )


@contextmanager
def declared_budgets(budgets: dict[str, Any]):
    """Record the token budgets an operation runs under on its root receipts.

    Budgets can be overridden per request, so the vault's configuration at
    report time is not evidence of the budgets a past run was held to.
    """

    token = _budgets.set(dict(budgets))
    try:
        yield
    finally:
        _budgets.reset(token)


def limits_under(output_tokens: int | None, *, ceiling: int | None = None) -> tuple[int | None, int | None]:
    """The output limit and ceiling :func:`generation_limit` (``output_tokens``, ``ceiling``) would hold calls in
    this context to, without entering it: an inner context never loosens an outer one."""

    existing = _output_limit.get()
    limit = min(existing, output_tokens) if existing is not None and output_tokens is not None else (existing if output_tokens is None else output_tokens)
    own = ceiling if ceiling is not None and (output_tokens is None or ceiling > output_tokens) else output_tokens
    bounds = [bound for bound in (_output_ceiling.get(), own) if bound is not None]
    held = min(bounds) if bounds else None
    if held is not None and limit is not None:
        held = max(held, limit)
    return limit, held


@contextmanager
def generation_limit(output_tokens: int | None, *, ceiling: int | None = None):
    """Hold the calls in this context to ``output_tokens``, the size an answer
    is asked to aim for (a route that takes no output cap states it in the
    prompt).

    ``ceiling``, when above it, is the most a complete answer may be: a
    transport with a hard output cap sends the ceiling as that cap, so an
    answer a little over the working size arrives whole instead of cut off.
    Without one the working size is its own ceiling. An inner context never
    loosens an outer one."""

    if output_tokens is not None and output_tokens <= 0:
        raise ValueError("No output token budget remains")
    limit, held = limits_under(output_tokens, ceiling=ceiling)
    token = _output_limit.set(limit)
    ceiling_token = _output_ceiling.set(held)
    try:
        yield
    finally:
        _output_ceiling.reset(ceiling_token)
        _output_limit.reset(token)


def output_limit() -> int | None:
    return _output_limit.get()


def generation_ceiling() -> int | None:
    """The most a complete answer in this context may be (at least
    :func:`output_limit`), or None when nothing holds it."""

    return _output_ceiling.get()


def observed_sdk_turn(function):
    @wraps(function)
    def wrapped(client, prompt, output_schema, *, purpose, **kwargs):
        with model_call(client, purpose=f"{purpose}:sdk_turn", prompt=prompt, schema=output_schema, budget=output_limit()) as metadata:
            result = function(client, prompt, output_schema, purpose=purpose, **kwargs)
            metadata["output_text"] = result
            return result
    return wrapped


@contextmanager
def model_call(
    client: Any,
    *,
    purpose: str,
    prompt: Any = None,
    schema: Any = None,
    budget: int | None = None,
    wrapper: bool = False,
    capture_payload: Any = None,
):
    """One model call: a receipt for the observer and, unless ``wrapper`` (an
    operation around the physical requests a provider makes), admission
    through the context's request gate before anything is sent.

    First of all, the learner's one OK to use AI (:mod:`learnloop.ai.model_use`):
    without it nothing is sent, no receipt opens and no gate is charged."""

    model_use.admit(client)
    capture = _input_capture.get()
    if capture is not None:
        capture(purpose=purpose, prompt=prompt if capture_payload is None else capture_payload,
                schema=schema, wrapper=wrapper)
    gate = None if wrapper else _request_gate.get()
    if gate is None:
        with _observed_call(client, purpose=purpose, prompt=prompt, schema=schema, budget=budget) as metadata:
            yield metadata
        return
    admission = gate.admit(client, purpose=purpose, prompt=prompt, budget=budget)
    usage: dict[str, Any] = {}
    try:
        with _observed_call(
            client, purpose=purpose, prompt=prompt, schema=schema, budget=budget, collect_usage=True,
            reservation_ref=getattr(admission, "reservation_ref", None),
        ) as metadata:
            usage = metadata
            yield metadata
    finally:
        try:
            gate.settle(admission, usage)
        except Exception:  # noqa: BLE001 - accounting must never replace the call's own outcome
            logger.exception("Could not settle the admission of model call %r", purpose)


@contextmanager
def _observed_call(
    client: Any, *, purpose: str, prompt: Any, schema: Any, budget: int | None, collect_usage: bool = False,
    reservation_ref: str | None = None
):
    observer = _observer.get()
    metadata: dict[str, Any] = {}
    if observer is None:
        if not collect_usage:
            yield metadata
            return
        # No receipt, but a request gate settles from the reported usage.
        metadata_token = _metadata.set(metadata)
        try:
            yield metadata
        finally:
            _metadata.reset(metadata_token)
        return
    call_id = f"call_{uuid4().hex}"
    profile = getattr(client, "profile", None) or getattr(client, "config", None)
    is_root = _parent.get() is None
    budgets = _budgets.get()
    annotations = _annotations.get()
    if annotations:
        budgets = {**(budgets or {}), **annotations}
    receipt_budget = budgets if is_root else None
    if reservation_ref:
        receipt_budget = {**(receipt_budget or {}), "request_reservation": reservation_ref}
    observer("start", {
        "id": call_id, "parent_call_id": _parent.get(), "purpose": purpose,
        "provider": getattr(client, "provider_name", None), "model": getattr(client, "model", None) or getattr(profile, "model", None),
        "endpoint": getattr(profile, "base_url", None) or getattr(client, "default_base_url", None),
        "prompt_hash": content_key(prompt), "schema_hash": content_key(schema),
        "input_text": prompt if isinstance(prompt, str) and is_root and not _withhold_input.get() else None,
        "schema_json": json.dumps(schema, sort_keys=True) if is_root else None,
        "budget_json": json.dumps(receipt_budget, sort_keys=True) if receipt_budget is not None else None,
        "output_budget_tokens": budget, "started_at": datetime.now(timezone.utc).isoformat(),
        # The action this call belongs to (ADR-017): joins a decision to its calls without the boundary key.
        "trace_id": current_trace(),
        **(_labels.get() or {}),
    })
    token = _parent.set(call_id)
    metadata_token = _metadata.set(metadata)
    withhold_output = _withhold_output.get()
    try:
        yield metadata
    except BaseException as exc:
        metadata.update(status=_failure_status(exc), error_type=type(exc).__name__)
        raise
    else:
        # A caller that handles a request failure itself (to classify it for
        # retry) records status "failed" on the metadata and exits normally.
        metadata.setdefault("status", "completed")
    finally:
        _parent.reset(token)
        _metadata.reset(metadata_token)
        capture = metadata.pop("capture", None)
        _record_finish(observer, call_id, {**metadata, "output_text": None} if withhold_output else metadata,
                       capture=capture if metadata.get("status") == "completed" else None)


def _failure_status(exc: BaseException) -> str:
    if isinstance(exc, AIOutputTruncated):
        return "truncated"
    if isinstance(exc, (AIInterrupted, KeyboardInterrupt)):
        return "interrupted"
    return "failed"


def _record_finish(observer: Callable[[str, dict[str, Any]], Any], call_id: str, metadata: dict[str, Any], *,
                   capture: "PaidAnswerCapture | None" = None) -> None:
    """Best-effort: the durable start is the safety guarantee, the finish is telemetry.

    Raising here would discard a response that was already paid for, or replace
    the call's own exception with a storage error. The receipt stays
    ``started`` with unknown usage, which is the honest record of a lost finish.

    ``capture`` (a completed call's paid answer, lesson steps spec §8.1): the receipt store's finish commits it in
    the receipt's own transaction (``learnloop.db.paid_capture``). Its failures are not telemetry: a capture that
    cannot commit raises ``ResultNotSaved`` and the fence's refusal raises as it is (both ``BaseException``, so they
    pass the handler below); a capture no store took is committed alone by the operation (``ai.transport``).
    """

    try:
        with finishing(capture):
            observer("finish", {"id": call_id, "finished_at": datetime.now(timezone.utc).isoformat(), **metadata})
    except Exception:
        logger.exception("Could not record the outcome of model call %s; its receipt stays 'started'", call_id)
