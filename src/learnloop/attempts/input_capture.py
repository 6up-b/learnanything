"""A grade request's exact input, bound to the epoch only in publication."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass

from learnloop.clock import utc_now_iso
from learnloop.db.stores.input_captures import CaptureIntegrityError, canonical, digest, require
from learnloop.db.stores.write_provenance import Inputs, WriteRecord, answer_inputs
from learnloop.input_capture import CapturedFragment, Fragment, IdentityFragment, capture_context, capture_requests
from learnloop import input_capture as policy
from learnloop.grading_epochs import current_epoch


@dataclass
class GradeRequest:
    request: str
    capture_id: str
    request_id: str
    attempt_id: str
    algorithm_version: str


def _prompt(context):
    from learnloop.attempts.blind_grading import BlindGradingContext, blind_grading_prompt, blind_prompt_version
    from learnloop.attempts.ai_contracts import grading_prompt, grading_prompt_version

    if isinstance(context, BlindGradingContext):
        return blind_grading_prompt(context), blind_prompt_version(context)
    return grading_prompt(context), grading_prompt_version(context)


@contextmanager
def grade_request(vault, repository, context, *, request_id, clock=None, owner_guard=lambda: None,
                  history_stamps=None):
    if not policy.enabled(vault):
        yield None
        return
    prompt, version = _prompt(context)
    item_id = context.practice_item_id
    record = WriteRecord(Inputs.of(items=[item_id], solution_items=[item_id]))

    def read(connection):
        inputs = record
        history = getattr(context, "diagnostic_history", ())
        if history:
            inputs = inputs.with_inputs(answer_inputs(connection, [row["attempt_id"] for row in history]))
            if history_stamps is None:
                inputs = inputs.join(WriteRecord.incomplete("joint_history_revision_unstamped"))
        prior = dict(prior_read=bool(history), grading_stamps=tuple(sorted((history_stamps or {}).items())))
        return (
            Fragment(id="request", text=prompt, record=inputs, **prior),
            Fragment(id="context", text=canonical(asdict(context)), record=inputs,
                     source_kind="practice_item", source_id=item_id, source_revision=digest(canonical(asdict(context))), **prior),
            Fragment(id="answer", text=context.learner_answer_md, record=record,
                     source_kind="answer", source_id=context.attempt_id, source_revision=digest(context.learner_answer_md)),
        )

    prepared = capture_context(
        repository, owner_kind="grade_request", owner_id=context.attempt_id, owner_revision=request_id,
        purpose="grading_request", algorithm_version=vault.config.algorithms.algorithm_version,
        builder_version="grading_capture_v1", prompt_version=version, cutoff={},
        read=read, render=lambda values: values[0], owner_guard=lambda connection: owner_guard(),
        recorded_at=utc_now_iso(clock),
    )
    result = GradeRequest(prepared.request, prepared.capture_id, request_id, context.attempt_id,
                          vault.config.algorithms.algorithm_version)
    with capture_requests(repository, prepared, owner_guard=owner_guard, recorded_at=utc_now_iso(clock)) as dispatched:
        yield result
        result.capture_id = dispatched.capture_id


def publish(repository, captured, *, attempt_id, request_id, clock=None):
    if captured is None:
        return None
    with repository.connection() as connection:
        parent = require(connection, captured.capture_id)
    if (parent.owner_kind, parent.owner_id, parent.owner_revision, parent.algorithm_version) != (
        "grade_request", attempt_id, request_id, captured.algorithm_version,
    ):
        raise CaptureIntegrityError("grade capture belongs to another request; live repair required")
    epoch = current_epoch(repository.fetch_grading_evidence(attempt_id))
    if epoch is None or request_id not in epoch.agent_run_ids:
        raise CaptureIntegrityError("grade capture does not own the published epoch; live repair required")
    binding = {"epoch": epoch.key, "contract_version_id": epoch.contract_version_id,
               "request_id": request_id, "request_capture_id": parent.id,
               "evidence_ids": sorted(row.id for row in epoch.rows)}
    record = WriteRecord(Inputs.of(answers={attempt_id: epoch.contract_version_id}))
    if epoch.contract_version_id is None:
        record = record.join(WriteRecord.incomplete("grade_contract_revision_unknown"))
    published = capture_context(
        repository, owner_kind="grade_request", owner_id=attempt_id, owner_revision=request_id,
        purpose="grading_publication", algorithm_version=captured.algorithm_version,
        builder_version="grading_epoch_binding_v1", prompt_version=parent.prompt_version, cutoff=binding,
        read=lambda connection: (CapturedFragment(id="request", text="", capture_id=parent.id),
                                 IdentityFragment(id="epoch", text=canonical(binding), record=record)),
        render=lambda values: "", owner_guard=lambda connection: None, recorded_at=utc_now_iso(clock),
        parent_capture_id=parent.id,
    )
    return published.capture_id
