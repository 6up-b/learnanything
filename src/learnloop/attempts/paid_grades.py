"""The grading doors' paid results (:mod:`learnloop.attempts.paid_results`): what a grading request is, and the
practice door's, a regrade's and the vault door's use of the one mechanism.

Every door below keeps its result only at the capture tag (``learnloop.ai.input_capture.enabled``): below it nothing
is kept, as before. A door's operation is what its retry names; the request is the complete grading request,
rendered from the context the door would grade now (:func:`grading_request`).
"""

from __future__ import annotations

from dataclasses import asdict, fields, replace
from typing import Any, Callable, Mapping

from learnloop.ai import input_capture as policy
from learnloop.attempts import paid_results
from learnloop.attempts.input_capture import GradeRequest
from learnloop.attempts.paid_results import Operation
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores.input_captures import CaptureIntegrityError, require
from learnloop.grading_epochs import current_epoch

#: The practice door's operation kind: a submission (desktop, phone, workbench, TUI, CLI, inline check).
PRACTICE = "practice_submit"


def route(client: Any) -> dict[str, Any]:
    """The model route a request is sent on: another provider or model answers another request."""

    return {"provider": getattr(client, "provider_name", None), "provider_type": getattr(client, "provider_type", None),
            "model": getattr(client, "model", None) or getattr(client, "model_id", None)}


def grading_request(context: Any, *, sample_count: int, client: Any, revisions: Mapping[str, Any],
                    prompt: str | None = None) -> str:
    """The hash of the complete request a grading context sends (``prompt``: the rendered request when it is in
    hand, else rendered here exactly as the capture renders it)."""

    from learnloop.attempts.ai_contracts import GradingProposal
    from learnloop.attempts.blind_grading import BlindGradingContext
    from learnloop.attempts.grading_support import blind_result_model, capture_prompt

    rendered, version = capture_prompt(context)
    model = blind_result_model(context) if isinstance(context, BlindGradingContext) else GradingProposal
    return paid_results.request_hash(
        prompt=rendered if prompt is None else prompt, schema=model.model_json_schema(), sample_count=sample_count,
        route=route(client), revisions={"prompt_version": version, **revisions})


def vault_request_context(context: Any) -> Any:
    """The context the vault door (``grading.request_vault_grading_proposal``) renders its request from."""

    from learnloop.attempts.blind_grading import blind_context_from_grading_context

    return blind_context_from_grading_context(context)


def revisions(vault: Any, contract_version_id: str | None) -> dict[str, Any]:
    return {"algorithm_version": vault.config.algorithms.algorithm_version, "contract_version_id": contract_version_id}


def operation(vault: Any, door: str, name: str | None) -> Operation | None:
    """The door's operation at the capture tag; None below it, or when the door names no operation (a submit whose
    client sent no submission id: nothing a retry could name)."""

    return Operation(door, name) if name and policy.enabled(vault) else None


def find(repository: Any, op: Operation | None, context_for: Callable[[Mapping[str, Any]], Any], *,
         sample_count: int, client: Any, revisions: Mapping[str, Any]) -> paid_results.Paid | None:
    """The operation's restorable result for the request the door would send now (``context_for`` renders the
    door's context for a row's binding)."""

    if op is None:
        return None
    return paid_results.restorable(repository, op, lambda binding: grading_request(
        context_for(binding), sample_count=sample_count, client=client, revisions=revisions))


def captured_request(repository: Any, paid: paid_results.Paid, context: Any) -> GradeRequest | None:
    """The request capture a restored result was paid under: it must belong to the same attempt and request under
    this tag (the request text itself is in the key's hash)."""

    saved = paid.result.get("captured")
    if saved is None:
        return None
    captured = GradeRequest(**saved)
    with repository.connection() as connection:
        parent = require(connection, captured.capture_id)
    if (parent.owner_kind, parent.owner_id, parent.owner_revision, parent.purpose, parent.algorithm_version) != (
        "grade_request", context.attempt_id, captured.request_id, "grading_request", captured.algorithm_version,
    ):
        raise CaptureIntegrityError("paid grading request capture belongs to another request; live repair required")
    return captured


def run_values(run: Any) -> dict[str, Any]:
    values = {field.name: getattr(run, field.name) for field in fields(run)}
    for key in ("proposal", "ungated_proposal", "stuck_reading"):
        if values[key] is not None:
            values[key] = values[key].model_dump(mode="json")
    return values


def restored_run(paid: paid_results.Paid) -> Any:
    from learnloop.attempts.blind_grading import BlindGradingProposal
    from learnloop.attempts.grading_support import BlindGradingRun
    from learnloop.attempts.stuck import StuckReading

    values = dict(paid.result["run"])
    values["proposal"] = BlindGradingProposal.model_validate(values["proposal"])
    if values["ungated_proposal"] is not None:
        values["ungated_proposal"] = BlindGradingProposal.model_validate(values["ungated_proposal"])
    if values["stuck_reading"] is not None:
        values["stuck_reading"] = StuckReading.model_validate(values["stuck_reading"])
    return BlindGradingRun(**values)


def restored_proposal(paid: paid_results.Paid) -> Any:
    from learnloop.attempts.ai_contracts import GradingProposal

    return GradingProposal.model_validate(paid.result["proposal"])


# -- the practice door ------------------------------------------------------------------------------------------


def admission(draft: Any) -> dict[str, Any]:
    """What the submission's first admission sent and was stamped with: the attempt publishes these."""

    fold = getattr(draft, "server_hint_fold", None)
    return {"latency_seconds": draft.latency_seconds, "active_seconds": draft.active_seconds,
            "submitted_at": getattr(fold, "submitted_at", None) if fold is not None else None}


def practice_start(vault: Any, repository: Any, draft: Any, client: Any, *, plan: Callable[[str], Any],
                   new_id: Callable[[], str], sample_count: int) -> tuple[paid_results.Paid | None, str, Any]:
    """The submission's restorable grade, the attempt id it publishes under, and the blind plan for that id."""

    op = operation(vault, PRACTICE, draft.submission_id)
    paid = find(repository, op, lambda binding: plan(binding["attempt_id"]).context, sample_count=sample_count,
                client=client, revisions=revisions(vault, draft.assessment_contract_version_id))
    attempt_id = paid.binding["attempt_id"] if paid is not None else new_id()
    return paid, attempt_id, plan(attempt_id)


def practice_run(vault: Any, repository: Any, draft: Any, context: Any, client: Any, *, paid, request_id: str,
                 rubric: Any, sample_count: int, request_run: Callable[..., Any], clock: Clock | None = None):
    """``(run, captured, kept, draft, clock)``: a restored grade with the first admission's draft and the clock it
    publishes under (:func:`paid_results.publication_clock`), or a newly paid one, retained before validation."""

    from learnloop.attempts.grading_support import capture_prompt
    from learnloop.attempts.input_capture import grade_request

    if paid is not None:
        captured = captured_request(repository, paid, context)
        publish_clock, first = paid_results.publication_clock(repository, paid, clock)
        first_draft = replace(draft, latency_seconds=paid.admission.get("latency_seconds"),
                              active_seconds=paid.admission.get("active_seconds"),
                              received_at=utc_now_iso(clock) if first else draft.received_at)
        fold = getattr(draft, "server_hint_fold", None)
        if fold is not None and paid.admission.get("submitted_at") is not None:
            first_draft = replace(first_draft, server_hint_fold=replace(fold, submitted_at=paid.admission["submitted_at"]))
        return restored_run(paid), captured, paid, first_draft, publish_clock
    with grade_request(vault, repository, context, request_id=request_id, clock=clock, render=capture_prompt,
                       rubric=rubric, assessment_contract_version_id=draft.assessment_contract_version_id) as captured:
        run = request_run(client, context, rubric=rubric, sample_count=sample_count,
                          **({"captured_prompt": captured.request} if captured else {}))
    op = operation(vault, PRACTICE, draft.submission_id) if captured is not None else None
    kept = None
    if op is not None:
        kept = paid_results.retain(
            repository, op, binding={"attempt_id": context.attempt_id, "request_id": request_id},
            request=grading_request(context, sample_count=sample_count, client=client, prompt=captured.request,
                                    revisions=revisions(vault, draft.assessment_contract_version_id)),
            result={"captured": asdict(captured), "run": run_values(run)}, admission=admission(draft))
    return run, captured, kept, draft, clock


def practice_operation(vault: Any, draft: Any) -> Operation | None:
    return operation(vault, PRACTICE, draft.submission_id)


# -- regrades --------------------------------------------------------------------------------------------------


def regrade_operation(vault: Any, repository: Any, attempt_id: str, purpose: str, *, blind: bool) -> Operation | None:
    """A regrade's operation: the attempt, the purpose and the grading epoch it regrades, through the practice
    door's blind run or the vault door's proposal (a teach-back). Once a regrade publishes, the epoch moves and a
    later regrade is another operation."""

    epoch = current_epoch(repository.fetch_grading_evidence(attempt_id))
    name = f"{attempt_id}:{purpose}:{epoch.key if epoch is not None else 'ungraded'}"
    return operation(vault, "regrade_blind" if blind else "regrade_vault", name)


def keep(repository: Any, op: Operation | None, *, context: Any, client: Any, revisions: Mapping[str, Any],
         binding: Mapping[str, Any], result: Mapping[str, Any], sample_count: int = 1, prompt: str | None = None,
         clock: Clock | None = None, admission: Mapping[str, Any] | None = None) -> paid_results.Paid | None:
    """Keep a result the door validated as it returned, awaiting publication."""

    if op is None:
        return None
    return paid_results.keep_validated(
        repository, op, binding=binding, result=result, admission=admission, observed_at=utc_now_iso(clock),
        request=grading_request(context, sample_count=sample_count, client=client, revisions=revisions, prompt=prompt))


__all__ = [
    "PRACTICE", "admission", "captured_request", "find", "grading_request", "keep", "operation", "practice_operation",
    "practice_run", "practice_start", "regrade_operation", "restored_proposal", "restored_run", "revisions", "route",
    "run_values", "vault_request_context",
]
