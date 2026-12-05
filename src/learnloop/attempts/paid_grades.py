"""The grading doors' side of the paid results (:mod:`learnloop.attempts.paid_results`): each door's operation,
the route and revisions a request carries, and a restored result's
request capture. The request itself is rendered beside the renderers (``grading_support.grading_request``), so this
module imports nothing that imports the attempt step.

Every door keeps its result only at the capture tag (``learnloop.ai.input_capture.enabled``): below it nothing is
kept, as before. A door's operation is what its retry names.
"""

from __future__ import annotations

from dataclasses import fields
from typing import Any

from learnloop.ai import input_capture as policy
from learnloop.ai.transport import generation_settings
from learnloop.attempts import paid_results
from learnloop.attempts.input_capture import GradeRequest
from learnloop.attempts.paid_results import Operation
from learnloop.db.stores.input_captures import CaptureIntegrityError, require
from learnloop.grading_epochs import current_epoch

#: The practice door's operation kind: a submission (desktop, phone, workbench, TUI, CLI, inline check).
PRACTICE = "practice_submit"


def route(client: Any, *, allowance: int | None = None) -> dict[str, Any]:
    """The route and generation settings a request is sent under (``ai.transport.generation_settings``, what the
    transport sends): another provider, model, effort, output limit or response format answers another request."""

    return generation_settings(client, allowance=allowance)


def revisions(vault: Any, contract_version_id: str | None) -> dict[str, Any]:
    return {"algorithm_version": vault.config.algorithms.algorithm_version, "contract_version_id": contract_version_id}


def operation(vault: Any, door: str, name: str | None) -> Operation | None:
    """The door's operation at the capture tag; None below it, or when the door names no operation (a submit whose
    client sent no submission id: nothing a retry could name)."""

    return Operation(door, name) if name and policy.enabled(vault) else None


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


def serialized_run(run: Any) -> dict[str, Any]:
    values = {field.name: getattr(run, field.name) for field in fields(run)}
    for key in ("proposal", "ungated_proposal", "stuck_reading"):
        if values[key] is not None:
            values[key] = values[key].model_dump(mode="json")
    return values


def restored_proposal(paid: paid_results.Paid) -> Any:
    from learnloop.attempts.ai_contracts import GradingProposal

    return GradingProposal.model_validate(paid.result["proposal"])


# -- the practice door ------------------------------------------------------------------------------------------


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


def require_epoch(vault: Any, repository: Any, attempt_id: str, purpose: str, expected: Operation | None, *,
                  blind: bool) -> None:
    """Inside a regrade's publication: the attempt is still at the grading epoch its kept result was paid for,
    else another regrade published since and this one publishes nothing (``paid_results.AlreadyPublished``)."""

    if expected is not None and regrade_operation(vault, repository, attempt_id, purpose, blind=blind) != expected:
        raise paid_results.AlreadyPublished(expected.operation)


__all__ = [
    "PRACTICE", "captured_request", "operation", "practice_operation", "regrade_operation",
    "require_epoch", "restored_proposal", "revisions", "route", "serialized_run",
]
