"""A grade request's exact input, bound to the epoch only in publication."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass

from learnloop.clock import utc_now_iso
from learnloop.db.stores.input_captures import CaptureIntegrityError, canonical, digest, require
from learnloop.db.stores.write_provenance import Inputs, WriteRecord, answer_inputs
from learnloop.input_capture import CapturedFragment, Fragment, IdentityFragment, capture_context, capture_requests
from learnloop import input_capture as policy
from learnloop.grading_epochs import current_epoch
from learnloop.learner.assessment_contracts import snapshot_for_presentation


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
                  history_stamps=None, assessment_contract_version_id=None, rubric=None):
    if not policy.enabled(vault):
        yield None
        return
    prompt, version = _prompt(context)
    item_id = context.practice_item_id
    record = WriteRecord(Inputs.of(items=[item_id], solution_items=[item_id]))
    contract_id = assessment_contract_version_id or snapshot_for_presentation(
        repository, vault, vault.practice_items[item_id], rubric=rubric, clock=clock, save_revision=False,
    )
    contract = repository.fetch_assessment_contract_version(contract_id)
    if contract is None or contract["practice_item_id"] != item_id:
        raise CaptureIntegrityError("grading contract missing or belongs to another item; live repair required")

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
                     source_kind="grading_context", source_id=context.attempt_id,
                     source_revision=digest(canonical(asdict(context))), **prior),
            Fragment(id="contract", text=canonical(contract["contract"]), record=record,
                     source_kind="practice_item", source_id=item_id, source_revision=contract_id),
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


def _grading_identity(draft):
    """What owns a paid grade and what it was graded from: the submission, and the draft's inputs to the grader's
    request (its item, the answer, the contract it was presented under, the stuck rule). The rest of a door's draft
    is not graded: a retry of the same submission sends its latency again later, the sidecar stamps the admission
    again on every try, and the hint fold is refolded in the attempt's transaction, so comparing the whole draft
    refused every ordinary retry. The rendered request itself is compared again on restore (:func:`restore_run`)."""

    return {"submission_id": draft.submission_id, "practice_item_id": draft.practice_item_id,
            "learner_answer_md": draft.learner_answer_md,
            "assessment_contract_version_id": draft.assessment_contract_version_id,
            "declared_stuck": bool(draft.declared_stuck)}


def _admitted_at(draft):
    fold = getattr(draft, "server_hint_fold", None)
    return getattr(fold, "submitted_at", None) if fold is not None else None


def live_checkpoint(vault, repository, draft):
    """A submission id owns paid work; equal answer text alone never permits reuse."""
    if not policy.enabled(vault) or not draft.submission_id:
        return None
    saved = repository.model_checkpoint("captured-live-grade:" + draft.submission_id)
    if saved is None:
        return None
    saved = saved["result"]
    if saved["grading"] != _grading_identity(draft) or saved["captured"]["algorithm_version"] != vault.config.algorithms.algorithm_version:
        raise CaptureIntegrityError("paid grading inputs changed; live repair required")
    return saved


def restore_live(repository, saved, context, draft, *, sample_count):
    """A live grade's paid run, its request, and the draft it publishes (:func:`first_admission`)."""

    run, captured = restore_run(repository, saved, context, sample_count=sample_count)
    return run, captured, first_admission(draft, saved)


def first_admission(draft, saved):
    """The draft a recovered grade publishes: the retry's, with the submission's first admission stamp (the one
    the paid grade answered) in place of the one this try stamped again."""

    from dataclasses import replace

    fold = getattr(draft, "server_hint_fold", None)
    if not saved or fold is None or saved.get("admitted_at") is None:
        return draft
    return replace(draft, server_hint_fold=replace(fold, submitted_at=saved["admitted_at"]))


def _restored_request(repository, saved, context):
    """The request a paid grade was sent, when it is still this grade's: its capture belongs to the same attempt and
    request under the same tag, and the request it rendered is the one this context renders now."""

    captured = GradeRequest(**saved["captured"])
    with repository.connection() as connection:
        parent = require(connection, captured.capture_id)
    if (parent.owner_kind, parent.owner_id, parent.owner_revision, parent.purpose, parent.algorithm_version) != (
        "grade_request", context.attempt_id, captured.request_id, "grading_request", captured.algorithm_version,
    ) or captured.request != _prompt(context)[0]:
        raise CaptureIntegrityError("paid grading request changed; live repair required")
    return captured


def restore_run(repository, saved, context, *, sample_count):
    from learnloop.attempts.blind_grading import BlindGradingProposal
    from learnloop.attempts.grading_support import BlindGradingRun
    from learnloop.attempts.stuck import StuckReading

    captured = _restored_request(repository, saved, context)
    if saved["sample_count"] != sample_count:
        raise CaptureIntegrityError("paid grading request changed; live repair required")
    values = dict(saved["run"])
    values["proposal"] = BlindGradingProposal.model_validate(values["proposal"])
    if values["ungated_proposal"] is not None:
        values["ungated_proposal"] = BlindGradingProposal.model_validate(values["ungated_proposal"])
    if values["stuck_reading"] is not None:
        values["stuck_reading"] = StuckReading.model_validate(values["stuck_reading"])
    return BlindGradingRun(**values), captured


def restore_proposal(repository, saved, context):
    """A non-practice grade's paid proposal (the vault door: teach-back), restored as :func:`restore_run` restores
    a practice grade's run."""

    from learnloop.attempts.ai_contracts import GradingProposal

    captured = _restored_request(repository, saved, context)
    return GradingProposal.model_validate(saved["proposal"]), captured


def _run_values(run):
    from dataclasses import fields

    values = {field.name: getattr(run, field.name) for field in fields(run)}
    for key in ("proposal", "ungated_proposal", "stuck_reading"):
        if values[key] is not None:
            values[key] = values[key].model_dump(mode="json")
    return values


def _live_key(draft, captured):
    return "captured-live-grade:" + (draft.submission_id or captured.request_id)


def save_run(repository, draft, run, captured, *, sample_count):
    """The paid response, retained before it is validated or published: a crash or a failed publication leaves it
    for the same submission's retry. It is the submission's grade only while validation accepts it
    (:func:`reject_run`)."""

    if captured is None:
        return
    repository.save_model_checkpoint(_live_key(draft, captured), purpose="captured_live_grade", result={
        "state": "retained", "grading": _grading_identity(draft), "admitted_at": _admitted_at(draft),
        "captured": asdict(captured), "run": _run_values(run), "sample_count": sample_count,
    })


def reject_run(repository, draft, run, captured, *, sample_count, reason):
    """A retained response the grade's validation rejected (schema-valid, domain-invalid): kept as evidence under
    its own request, and released from the submission, so the same submission's retry asks again under a new
    request and its own capture, and the call fails as it failed before the tag. Kept as the submission's grade it
    would be restored and rejected on every retry. How many retries there are is the caller's, as before."""

    if captured is None:
        return
    repository.save_model_checkpoint("captured-live-grade-rejected:" + captured.request_id,
                                     purpose="captured_live_grade_rejected", result={
        "state": "rejected", "reason": reason, "grading": _grading_identity(draft), "captured": asdict(captured),
        "run": _run_values(run), "sample_count": sample_count,
    })
    saved = repository.model_checkpoint(_live_key(draft, captured))
    if saved is not None and saved["result"]["captured"]["request_id"] == captured.request_id:
        repository.discard_model_checkpoint(_live_key(draft, captured), result=saved["result"])


def regrade_key(repository, attempt_id, purpose):
    """A regrade's paid work belongs to the attempt's grading epoch it regrades: a retry after its publication
    failed finds it; once a regrade publishes, the epoch moves and a later regrade is a new request."""

    epoch = current_epoch(repository.fetch_grading_evidence(attempt_id))
    return f"captured-regrade:{attempt_id}:{purpose}:{epoch.key if epoch is not None else 'ungraded'}"


def saved_regrade(vault, repository, key):
    if not policy.enabled(vault):
        return None
    saved = repository.model_checkpoint(key)
    if saved is None:
        return None
    saved = saved["result"]
    # Captured under another tag: not this tag's evidence, so the regrade asks again live.
    return saved if saved["captured"]["algorithm_version"] == vault.config.algorithms.algorithm_version else None


def save_regrade(repository, key, run, captured, *, sample_count):
    if captured is None:
        return
    repository.save_model_checkpoint(key, purpose="captured_regrade", result={
        "captured": asdict(captured), "run": _run_values(run), "sample_count": sample_count,
    })


def save_regrade_proposal(repository, key, proposal, captured):
    """The vault door's validated proposal, under the same epoch key as a practice regrade's run."""

    if captured is None:
        return
    repository.save_model_checkpoint(key, purpose="captured_regrade", result={
        "captured": asdict(captured), "proposal": proposal.model_dump(mode="json"),
    })
