"""The submission record: what a submission was when its evidence became final at the server, captured once, kept
whole, and linked to the attempt (or causal report) applied from it.

A record holds the payload itself, the assessment it is bound to, the help it had taken, the measurement it was sent
for, and its knowledge: the evidence order's maximum (its cutoff), the largest reveal verdict seq, and the item's
anchors, all read under the capture's write lock. Its identity is (source, key, revision): the revision hash covers
the payload and the assessment, so a resend of the same words under the same assessment finds the record it made, and
changed words, or the same words under an edited item, make another.

Nothing that decides reads a record. Every record captured here is read ``legacy`` (today's rules, for a live source)
or ``historical`` (a bounded window at the writer's own instant), and no reader consults either: the record's
watermark, help and cutoff stand beside the draft's own, which every decision keeps using. So capture is **best
effort**: each capture or link is its own unit (a short transaction before grading, or a savepoint inside the
transaction it joins), an ordinary failure rolls back that unit alone and leaves the draft without a record id, and
before writing the unit asks the writer fence without raising and skips for a stale process, so it can never add a
refusal where the answer's path had none. Its ids come from a stream of their own, so capturing never moves the id,
seed or arm of any decision that draws from :func:`learnloop.ids.new_ulid`.

The one value that leaves a capture is the record's id on the draft (``AttemptDraft.evidence_submission_id``), read
only by the link written in the attempt's application and by the cold-submission admission that creates a row.
"""

from __future__ import annotations

import functools
import hashlib
import json
import logging
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db import evidence_order, writer_fence
from learnloop.db.stores import evidence_submissions as store
from learnloop.ids import UlidStream

LOG = logging.getLogger(__name__)

#: The capture contract: fields, canonical payload and help rows. It changes when capture changes; nothing reads it to
#: decide.
CAPTURE_VERSION = "submission-capture/1"
LEGACY = "legacy"
HISTORICAL = "historical"
OBSERVED = "observed"
DOOR_DECISION = "door_decision"
NOT_EVALUATED = "not_evaluated"
#: Record ids and shadow-only identities: never :func:`learnloop.ids.new_ulid`'s stream, which decision ids and their
#: draw seeds come from.
_IDS = UlidStream()
#: Sources whose capture runs at application: their writers are historical (a bounded window at their own instant).
_HISTORICAL: ContextVar[bool] = ContextVar("evidence_capture_historical_writer", default=False)
#: Help rows: ``(help_kind, help_id, counted_as)``.
HelpRow = tuple[str, str, str]


@dataclass(frozen=True)
class _Capture:
    source: str
    submission_key: str
    keyed: bool
    practice_item_id: str | None
    payload: Mapping[str, Any]
    binding: Mapping[str, Any]
    algorithm_version: str
    learning_object_id: str | None = None
    session_id: str | None = None
    owner_kind: str = "attempt"
    interpretation: str = LEGACY
    #: Reads the measurement under the capture's lock: ``(measurement_key, measurement_json)``.
    measure: Callable[[], tuple[str | None, Mapping[str, Any]]] = field(
        default=lambda: (None, {"status": NOT_EVALUATED}))
    #: Reads the help on the capture's own connection, under its lock: ``(help_json, rows)``.
    help: Callable[[Any], tuple[Mapping[str, Any], Sequence[HelpRow]]] = field(
        default=lambda _connection: ({"status": NOT_EVALUATED}, ()))
    #: An attempt written in the capture's own transaction (a historical writer's), which is not before it.
    excluding_attempt_id: str | None = None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def payload_version(source: str) -> str:
    return f"{source}/1"


def revision_hash(source: str, payload: Mapping[str, Any], binding: Mapping[str, Any]) -> str:
    """The revision's identity: SHA-256 over the payload's version and the canonical payload and binding."""

    text = payload_version(source) + "\n" + _canonical({"binding": dict(binding), "payload": dict(payload)})
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _unkeyed() -> str:
    return f"unkeyed:{_IDS().lower()}"


def _item_reference_hash(item: Any) -> str | None:
    if item is None:
        return None
    from learnloop.db.stores.source_service import reference_content_hash

    return reference_content_hash(item)


def _tag(vault: Any) -> str:
    return str(vault.config.algorithms.algorithm_version)


def _skip(source: str, failure: BaseException) -> None:
    # Ids and kinds only: never the learner's words.
    LOG.warning("evidence capture skipped (%s): %s", source, type(failure).__name__)


def _write(repository: Any, source: str, build: Callable[[], _Capture], *, clock: Clock | None) -> str | None:
    """The capture's unit: the payload built, canonicalized and hashed before the transaction; then, under its write
    lock, the fence asked without raising, the revision looked up (a found record is returned as it is: nothing is
    appended to it), and the knowledge, the anchors, the help and the record written together. Returns the record's
    id, or None when the capture was skipped (any failure, building included, is the shadow's alone)."""

    try:
        capture = build()
        digest = revision_hash(capture.source, capture.payload, capture.binding)
        payload_json, binding_json = _canonical(dict(capture.payload)), _canonical(dict(capture.binding))
        with repository.atomic():
            connection = repository.connection()
            if writer_fence.would_refuse(connection):
                LOG.info("evidence capture skipped (%s): this process's tag is not the vault's", capture.source)
                return None
            found = store.find_revision(connection, source=capture.source, submission_key=capture.submission_key,
                                        revision_hash=digest)
            if found is not None:
                return found
            help_json, help_rows = capture.help(connection)
            measurement_key, measurement = capture.measure()
            record_id = f"es_{_IDS().lower()}"
            store.insert_record(connection, {
                "id": record_id, "source": capture.source, "submission_key": capture.submission_key,
                "keyed": 1 if capture.keyed else 0, "practice_item_id": capture.practice_item_id,
                "learning_object_id": capture.learning_object_id, "session_id": capture.session_id,
                "owner_kind": capture.owner_kind, "payload_version": payload_version(capture.source),
                "payload_json": payload_json, "binding_json": binding_json, "revision_hash": digest,
                "help_json": _canonical(dict(help_json)), "measurement_key": measurement_key,
                "measurement_json": _canonical(dict(measurement)), "capture_version": CAPTURE_VERSION,
                "interpretation": capture.interpretation, "algorithm_version": capture.algorithm_version,
                "exposure_cutoff": evidence_order.cutoff(connection),
                "verdict_watermark": store.verdict_watermark(connection),
                **store.anchors(connection, capture.practice_item_id,
                                excluding_attempt_id=capture.excluding_attempt_id),
                "finalized_at": utc_now_iso(clock),
            }, help_rows)
            return record_id
    except Exception as failure:  # noqa: BLE001 - a shadow record never fails or alters the answer it describes
        _skip(source, failure)
        return None


def _link(repository: Any, *, owner_kind: str, owner_id: str, record_id: str, clock: Clock | None) -> bool:
    """The application link, in a savepoint of the application's transaction; False when it was skipped."""

    try:
        with repository.atomic():
            connection = repository.connection()
            if writer_fence.would_refuse(connection):
                return False
            identity = store.record_identity(connection, record_id)
            if identity is None:
                return False
            _kind, item_id, interpretation = identity
            store.insert_application(connection, owner_kind=owner_kind, owner_id=owner_id, submission_id=record_id,
                                     practice_item_id=item_id, interpretation=interpretation,
                                     applied_at=utc_now_iso(clock))
            return True
    except Exception as failure:  # noqa: BLE001 - a link never fails the application it records
        _skip("application", failure)
        return False


# -- The practice door ------------------------------------------------------------------------------------------------


def _practice_help(draft: Any) -> Callable[[Any], tuple[Mapping[str, Any], Sequence[HelpRow]]]:
    """The door's help as it decided it, with the rows of its server fold read on the capture's connection by the
    fold's own row definition; the held and worked rows as the door's fold observed them. Question hints are not
    collected (null), never reported as none."""

    def read(connection: Any) -> tuple[Mapping[str, Any], Sequence[HelpRow]]:
        from learnloop.db.stores.help_assists import fold_row_levels

        fold = draft.server_hint_fold
        rows: list[HelpRow] = []
        scalars: dict[str, Any] | None = None
        if fold is not None:
            scalars = {"folded_hints": fold.folded_hints, "folded_primed": bool(fold.folded_primed),
                       "base_hints": fold.base_hints, "base_primed": bool(fold.base_primed), "since": fold.since,
                       "held_hints": fold.held_hints, "held_primed": bool(fold.held_primed),
                       "fold_submission_id": fold.submission_id, "session_id": fold.session_id}
            for help_id, level in fold_row_levels(connection, practice_item_id=fold.practice_item_id,
                                                  session_id=fold.session_id, submission_id=fold.submission_id,
                                                  since=fold.since):
                rows.append(("help_assist", help_id, "hint" if 1 <= level <= 3 else "primed" if level >= 4 else "none"))
            held = {row[1] for row in rows}
            rows += [("help_assist", str(help_id), "held") for help_id in fold.held_union
                     if not str(help_id).startswith("#") and str(help_id) not in held]
            rows += [("help_assist", str(help_id), "worked") for help_id in fold.held_worked
                     if str(help_id) not in held and str(help_id) not in set(fold.held_union)]
        return {"status": OBSERVED, "hints_used": int(draft.hints_used or 0), "primed": bool(draft.primed),
                "auto_primed_reveal_total": draft.auto_primed_reveal_total, "server_fold": scalars,
                "held_rows_from": "door_fold" if fold is not None and fold.held_reader is not None else None,
                "question_hint_ids": None}, rows

    return read


def _door_measurement(inputs: Any, decision: Any,
                      measurement_key: Callable[[], str | None]) -> Callable[[], tuple[str | None, Mapping[str, Any]]]:
    """The measurement the door's decision named: the decision as it was taken, and its key read through the caller's
    ``measurement_key`` (whose delayed-check read goes through the repository's connection, inside the capture's unit
    the capture's own)."""

    def measure() -> tuple[str | None, Mapping[str, Any]]:
        key = measurement_key()
        return key, {"status": DOOR_DECISION, "key": key, "verdict": decision.verdict, "reason": decision.reason,
                     "task_ids": list(decision.task_ids), "decided_at": inputs.at}

    return measure


def _reused_freeze(repository: Any, draft: Any) -> str | None:
    """A self-grade's freeze record this final submission may stand on: the same key, item and trace, and the same
    interpretation a live capture takes now."""

    from learnloop.serve_eligibility import trace_hash

    if not draft.submission_id:
        return None
    with repository.connection() as connection:
        records = store.records_for_key(connection, source="self_grade_freeze", submission_key=draft.submission_id)
    wanted = trace_hash(draft.learner_answer_md)
    for record in records:
        if (record["practice_item_id"] == draft.practice_item_id and record["interpretation"] == LEGACY
                and record["payload"].get("trace_hash") == wanted):
            return record["id"]
    return None


def at_practice_door(vault: Any, repository: Any, draft: Any, *, item: Any, learning_object_id: str | None,
                     inputs: Any, decision: Any, measurement_key: Callable[[], str | None],
                     clock: Clock | None = None) -> Any:
    """The record of a live door's submission at its first decision, before grading: ``draft`` with the record's id
    (unchanged otherwise), or ``draft`` itself when the capture was skipped. A submission with no key gets an identity
    of its own for this invocation; its nested doors decide again but capture nothing more. A plain self-grade's final
    submission stands on its freeze's record when key, item, trace and interpretation all match."""

    try:
        reused = _reused_freeze(repository, draft)
    except Exception as failure:  # noqa: BLE001 - the answer goes on; a new record is tried below
        _skip("practice_door", failure)
        reused = None
    if reused is not None:
        return replace(draft, evidence_submission_id=reused)

    def build() -> _Capture:
        return _Capture(
            source="practice_door", submission_key=draft.submission_id or _unkeyed(),
            keyed=bool(draft.submission_id), practice_item_id=draft.practice_item_id,
            learning_object_id=learning_object_id, session_id=draft.session_id,
            payload={"learner_answer_md": draft.learner_answer_md, "attempt_type": draft.attempt_type,
                     "declared_stuck": bool(draft.declared_stuck), "declared_dont_know": bool(draft.declared_dont_know),
                     "elicited_explanation_md": draft.elicited_explanation_md,
                     "probe_presentation_id": draft.probe_presentation_id,
                     "plan_presentation_id": draft.plan_presentation_id,
                     "answer_confidence": draft.answer_confidence, "entry_surface": draft.entry_surface},
            binding={"practice_item_id": draft.practice_item_id,
                     "assessment_contract_version_id": draft.assessment_contract_version_id,
                     "item_reference_hash": _item_reference_hash(item)},
            algorithm_version=_tag(vault), measure=_door_measurement(inputs, decision, measurement_key),
            help=_practice_help(draft))

    record_id = _write(repository, "practice_door", build, clock=clock)
    return draft if record_id is None else replace(draft, evidence_submission_id=record_id)


# -- The other live sources -------------------------------------------------------------------------------------------


def at_self_grade_freeze(vault: Any, repository: Any, *, item: Any, session_id: str | None, submission_id: str,
                         answer_md: str, explanation_md: str | None, clock: Clock | None = None) -> str | None:
    """The record of a plain self-grade's frozen trace, once the freeze is saved and before the key is shown."""

    def build() -> _Capture:
        from learnloop.attempts.trace_evidence import compose_learner_trace
        from learnloop.serve_eligibility import trace_hash

        trace = compose_learner_trace(answer_md, explanation_md)
        return _Capture(
            source="self_grade_freeze", submission_key=submission_id, keyed=True, practice_item_id=item.id,
            learning_object_id=item.learning_object_id, session_id=session_id,
            payload={"learner_answer_md": trace, "answer_md": answer_md, "explanation_md": explanation_md,
                     "trace_hash": trace_hash(trace)},
            binding={"practice_item_id": item.id, "item_reference_hash": _item_reference_hash(item)},
            algorithm_version=_tag(vault))

    return _write(repository, "self_grade_freeze", build, clock=clock)


def at_exam_answer(vault: Any, repository: Any, *, session_id: str, practice_item_id: str, answer_md: str,
                   clock: Clock | None = None) -> str | None:
    """The record of an exam answer, inside the transaction that stored it (a savepoint): keyed by the answer's
    persisted id, read back here because the store returns none and keeps an existing row."""

    def build() -> _Capture:
        stored = repository.exam_answer(session_id, practice_item_id)
        if stored is None or not stored.get("id"):
            raise LookupError("the exam answer was not stored")
        item = vault.practice_items.get(practice_item_id)
        return _Capture(
            source="exam_answer", submission_key=str(stored["id"]), keyed=True, practice_item_id=practice_item_id,
            learning_object_id=getattr(item, "learning_object_id", None),
            payload={"answer_md": answer_md, "exam_session_id": session_id},
            binding={"practice_item_id": practice_item_id, "item_reference_hash": _item_reference_hash(item)},
            algorithm_version=_tag(vault))

    return _write(repository, "exam_answer", build, clock=clock)


def staged_exam_record(repository: Any, answer_id: str) -> str | None:
    """The record an exam answer's Next captured, for its attempt at Finish; None for an answer staged before
    records existed or whose capture was skipped (its attempt is then read ``legacy``)."""

    try:
        with repository.connection() as connection:
            records = store.records_for_key(connection, source="exam_answer", submission_key=str(answer_id))
    except Exception as failure:  # noqa: BLE001 - Finish goes on; the attempt is read legacy
        _skip("exam_answer", failure)
        return None
    return records[0]["id"] if records else None


def at_teach_back_close(vault: Any, repository: Any, *, item: Any, conversation_id: str | None, transcript_md: str,
                        asked_criterion_ids: Sequence[str], session_id: str | None,
                        clock: Clock | None = None) -> str | None:
    """The record of a teach-back's close, once its transcript is rendered and before grading: keyed by the
    conversation; a close with no conversation id is its own identity, as its paid-result recovery treats it."""

    def build() -> _Capture:
        asked = sorted(str(criterion) for criterion in asked_criterion_ids)
        return _Capture(
            source="teach_back_close", submission_key=conversation_id or _unkeyed(), keyed=bool(conversation_id),
            practice_item_id=item.id, learning_object_id=item.learning_object_id, session_id=session_id,
            payload={"transcript_md": transcript_md, "asked_criterion_ids": asked},
            binding={"practice_item_id": item.id, "item_reference_hash": _item_reference_hash(item),
                     "asked_criterion_ids": asked},
            algorithm_version=_tag(vault))

    return _write(repository, "teach_back_close", build, clock=clock)


def at_lesson_check(vault: Any, repository: Any, *, lesson_id: str, check_ref: str, item: Any, answer: str,
                    clock: Clock | None = None) -> str | None:
    """The record of a lesson check's answer at its acceptance, before grading. A check reference is the lesson's own
    (``c1``, ``c2``, …), so the key names the lesson too."""

    return _write(repository, "lesson_check_answer", lambda: _Capture(
        source="lesson_check_answer", submission_key=f"lesson:{lesson_id}:check:{check_ref}", keyed=True,
        practice_item_id=item.id, learning_object_id=item.learning_object_id,
        payload={"answer": answer, "check_ref": check_ref},
        binding={"practice_item_id": item.id, "item_reference_hash": _item_reference_hash(item),
                 "lesson_id": lesson_id, "check_ref": check_ref},
        algorithm_version=_tag(vault)), clock=clock)


def at_lesson_probe(vault: Any, repository: Any, *, lesson_id: str, probe_id: str, attempt_id: str, item: Any,
                    answer: str, clock: Clock | None = None) -> str | None:
    """The record of a lesson probe's answer at its acceptance, before grading."""

    return _write(repository, "lesson_probe_answer", lambda: _Capture(
        source="lesson_probe_answer", submission_key=f"lesson:{lesson_id}:probe:{attempt_id}", keyed=True,
        practice_item_id=item.id, learning_object_id=item.learning_object_id,
        payload={"answer": answer, "probe_id": probe_id},
        binding={"practice_item_id": item.id, "item_reference_hash": _item_reference_hash(item),
                 "lesson_id": lesson_id, "probe_id": probe_id},
        algorithm_version=_tag(vault)), clock=clock)


def at_eliciting_response(vault: Any, repository: Any, *, report_id: str, attempt: Mapping[str, Any],
                          factor_id: str, response_md: str, suggestion_index: Any, suggestion_id: str | None,
                          clock: Clock | None = None) -> str | None:
    """The record of an eliciting repair's answer and its link to the causal report, inside the report's own
    transaction (each a savepoint of it)."""

    def build() -> _Capture:
        item_id = str(attempt.get("practice_item_id") or "") or None
        attempt_id = str(attempt.get("id") or "")
        return _Capture(
            source="eliciting_response", submission_key=report_id, keyed=True, practice_item_id=item_id,
            learning_object_id=str(attempt.get("learning_object_id") or "") or None, owner_kind="causal_report",
            payload={"response_md": response_md, "suggestion_index": suggestion_index,
                     "suggestion_id": suggestion_id, "factor_id": factor_id, "attempt_id": attempt_id},
            binding={"practice_item_id": item_id, "attempt_id": attempt_id},
            algorithm_version=_tag(vault))

    record_id = _write(repository, "eliciting_response", build, clock=clock)
    if record_id is not None:
        _link(repository, owner_kind="causal_report", owner_id=report_id, record_id=record_id, clock=clock)
    return record_id


# -- Historical writers and the application link ----------------------------------------------------------------------


@contextmanager
def historical_writer() -> Iterator[None]:
    """Attempts applied in this context are a historical writer's (an import, seeding, a self-report, a calibration,
    a simulation): each is captured at its application as ``historical``."""

    token = _HISTORICAL.set(True)
    try:
        yield
    finally:
        _HISTORICAL.reset(token)


def historical(writer: Callable[..., Any]) -> Callable[..., Any]:
    """A historical writer's function, run inside :func:`historical_writer`."""

    @functools.wraps(writer)
    def run(*args: Any, **kwargs: Any) -> Any:
        with historical_writer():
            return writer(*args, **kwargs)

    return run


def link_application(vault: Any, repository: Any, attempt: Any, attempt_id: str, *,
                     clock: Clock | None = None) -> None:
    """Inside a new attempt's application transaction: the link to the record its draft carries, or, for a historical
    writer's attempt, its capture at application and that link. An attempt whose capture was skipped, or whose answer
    was staged before records existed, gets no link (it is read ``legacy``): never a historical record."""

    draft = attempt.draft
    record_id = getattr(draft, "evidence_submission_id", None)
    if record_id is None and _HISTORICAL.get():

        def build() -> _Capture:
            item = vault.practice_items.get(draft.practice_item_id)
            return _Capture(
                source="historical", submission_key=attempt_id, keyed=True, practice_item_id=draft.practice_item_id,
                learning_object_id=getattr(item, "learning_object_id", None), session_id=draft.session_id,
                interpretation=HISTORICAL,
                payload={"learner_answer_md": draft.learner_answer_md, "attempt_type": draft.attempt_type,
                         "entry_surface": draft.entry_surface, "evidence_origin": draft.evidence_origin},
                binding={"practice_item_id": draft.practice_item_id, "item_reference_hash": _item_reference_hash(item)},
                algorithm_version=_tag(vault), excluding_attempt_id=attempt_id,
                help=lambda _connection: ({"status": OBSERVED, "hints_used": int(draft.hints_used or 0),
                                           "primed": bool(draft.primed)}, ()))

        record_id = _write(repository, "historical", build, clock=clock)
    if record_id is not None:
        _link(repository, owner_kind="attempt", owner_id=attempt_id, record_id=record_id, clock=clock)


__all__ = ["CAPTURE_VERSION", "HISTORICAL", "LEGACY", "at_eliciting_response", "at_exam_answer", "at_lesson_check",
           "at_lesson_probe", "at_practice_door", "at_self_grade_freeze", "at_teach_back_close", "historical",
           "historical_writer", "link_application", "payload_version", "revision_hash", "staged_exam_record"]
