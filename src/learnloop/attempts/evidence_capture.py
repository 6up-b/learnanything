"""The submission record: what a submission was when its evidence became final at the server, captured once and kept
whole.

A record holds the payload itself, the assessment it is bound to, the help it had taken, the measurement it was sent
for, and its knowledge: the evidence order's maximum (its cutoff), the largest reveal verdict seq, and the item's
anchors, read under the capture's write lock. Its identity is (source, key, revision): the revision hash covers the
payload and the **effective** assessment (the item's prompt, expected answer and required method, and the rubric it is
graded by, an inherited default rubric included), so a resend of the same words under the same assessment finds the
record it made, and changed words, or the same words under a changed assessment, make another.

Nothing that decides reads a record: every record captured here is read ``legacy`` (today's rules), and no reader
consults it. So capture is **best effort, and never part of an answer's transaction**. A capture is its own
transaction, opened and finished before the answer's authoritative work begins on its connection; on a connection
already inside a transaction it does nothing (joining would let a failure that SQLite turns into a whole-transaction
rollback, a full disk or an interrupt, take the answer's work with it, which no savepoint can prevent). Any failure
rolls back the capture alone and leaves no record. Before writing, the capture asks the writer fence's own rule under
its lock and writes only when the answer is a clear yes: an unknown answer skips, so a capture can never raise the
fence's refusal on a path that had none. Its ids come from a stream of its own and its timestamp from the system clock,
never from the caller's clock: capturing moves no id, seed, draw or stamp of the work it describes.

The one value that leaves a capture is the record's id on the practice door's draft
(``AttemptDraft.evidence_submission_id``), read only by the cold-submission admission that creates a row. A record is
found for an attempt by its key: a practice door's by the attempt's submission key and item, a lesson's check by its
lesson and check reference, a probe's by its attempt id, a teach-back by its conversation.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from learnloop.clock import utc_now_iso
from learnloop.db import evidence_order, writer_fence
from learnloop.db.stores import evidence_submissions as store
from learnloop.ids import UlidStream

LOG = logging.getLogger(__name__)

#: The capture contract: fields, canonical payload, help rows and provenance. It changes when capture changes; nothing
#: reads it to decide.
CAPTURE_VERSION = "submission-capture/1"
LEGACY = "legacy"
#: Provenance words: a value as the door decided it (before the capture), a value read inside the capture's
#: transaction, a value the door observed and handed over, a value this capture does not establish.
DOOR = "door_decision"
AT_CAPTURE = "read_at_capture"
DOOR_OBSERVED = "door_observation"
NOT_EVALUATED = "not_evaluated"
#: Record ids and shadow-only identities: never :func:`learnloop.ids.new_ulid`'s stream, which decision ids and their
#: draw seeds come from.
_IDS = UlidStream()
#: Help rows: ``(help_kind, help_id, counted_as)``.
HelpRow = tuple[str, str, str]
#: The anchors a capture reads (each one indexed lookup) and those it leaves for the reads that will decide by them.
_ANCHORS = {"legacy_position_anchor": AT_CAPTURE, "last_attempt": AT_CAPTURE, "frontier_cutoff": NOT_EVALUATED,
            "time_anchor": NOT_EVALUATED}


def _not_evaluated(_connection: Any) -> tuple[Mapping[str, Any], Sequence[HelpRow]]:
    return {"status": NOT_EVALUATED}, ()


def _no_measurement() -> tuple[str | None, Mapping[str, Any]]:
    return None, {"status": NOT_EVALUATED}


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
    #: Reads the help on the capture's own connection, under its lock: ``(help_json, rows)``.
    help: Callable[[Any], tuple[Mapping[str, Any], Sequence[HelpRow]]] = field(default=_not_evaluated)
    #: Reads the measurement under the capture's lock: ``(measurement_key, measurement_json)``.
    measure: Callable[[], tuple[str | None, Mapping[str, Any]]] = field(default=_no_measurement)
    #: A record this submission stands on instead of a new one (read under the capture's lock), or None.
    reuse: Callable[[Any], str | None] | None = None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def payload_version(source: str) -> str:
    return f"{source}/1"


def revision_hash(source: str, payload: Mapping[str, Any], binding: Mapping[str, Any]) -> str:
    """The revision's identity: SHA-256 over the payload's version and the canonical payload and binding."""

    text = payload_version(source) + "\n" + _canonical({"binding": dict(binding), "payload": dict(payload)})
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _digest(value: Any) -> str | None:
    """A rubric's content digest, by the vault's own content hash (the one item revisions use)."""

    from learnloop.vault.hashes import content_hash

    return None if value is None else content_hash({"value": value})


def assessment(vault: Any, item: Any) -> dict[str, Any]:
    """The effective assessment of an item: its reference content (prompt, expected answer, inline rubric, required
    method) and the rubric it is graded by, a practice mode's default rubric when the item has none."""

    from learnloop.db.stores.source_service import reference_content_hash

    return {"item_reference_hash": reference_content_hash(item), "rubric_digest": _digest(vault.rubric_for_item(item))}


def _unkeyed() -> str:
    return f"unkeyed:{_IDS().lower()}"


def _tag(vault: Any) -> str:
    return str(vault.config.algorithms.algorithm_version)


def _skip(source: str, reason: str) -> None:
    # Ids and kinds only: never the learner's words.
    LOG.warning("evidence capture skipped (%s): %s", source, reason)


def _joined(repository: Any) -> bool:
    """Whether a capture now would join a transaction already open on the repository's connection."""

    from learnloop.db.scopes import OwnedConnection

    if repository.in_atomic():
        return True
    # Read, never entered: entering a pinned connection would commit the caller's pending work.
    connection = repository.connection()
    try:
        return bool(getattr(connection, "in_transaction", False))
    finally:
        if isinstance(connection, OwnedConnection):
            connection.close()


def _write(repository: Any, source: str, build: Callable[[], _Capture]) -> str | None:
    """The capture's own transaction: the payload built, canonicalized and hashed first; then, under its write lock,
    the fence's answer (a write only on a clear yes), a record this submission stands on, the revision looked up (a
    found record is returned as it is: nothing is appended to it), and the knowledge, the anchors, the help and the
    record written together. Returns the record's id, or None when the capture was skipped. Never runs inside another
    transaction."""

    try:
        if _joined(repository):
            _skip(source, "the connection is inside a transaction")
            return None
        capture = build()
        digest = revision_hash(capture.source, capture.payload, capture.binding)
        payload_json, binding_json = _canonical(dict(capture.payload)), _canonical(dict(capture.binding))
        with repository.atomic():
            connection = repository.connection()
            if not writer_fence.allows_optional_write(connection):
                _skip(source, "the writer fence did not allow it")
                return None
            reused = capture.reuse(connection) if capture.reuse is not None else None
            if reused is not None:
                return reused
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
                "owner_kind": "attempt", "payload_version": payload_version(capture.source),
                "payload_json": payload_json, "binding_json": binding_json, "revision_hash": digest,
                "help_json": _canonical(dict(help_json)), "measurement_key": measurement_key,
                "measurement_json": _canonical(dict(measurement)), "capture_version": CAPTURE_VERSION,
                "interpretation": LEGACY, "algorithm_version": capture.algorithm_version,
                "exposure_cutoff": evidence_order.cutoff(connection),
                "verdict_watermark": store.verdict_watermark(connection),
                **store.anchors(connection, capture.practice_item_id), "anchors_json": _canonical(_ANCHORS),
                # The system clock, never the caller's: a stateful clock read here would shift the answer's own stamps.
                "finalized_at": utc_now_iso(),
            }, help_rows)
            return record_id
    except Exception as failure:  # noqa: BLE001 - a shadow record never fails or alters the answer it describes
        _skip(source, type(failure).__name__)
        return None


# -- The practice door ------------------------------------------------------------------------------------------------


def _practice_help(draft: Any) -> Callable[[Any], tuple[Mapping[str, Any], Sequence[HelpRow]]]:
    """The door's help, each part with its own provenance: the counts as the door decided them, the server fold's
    rows read inside the capture by the fold's own row definition (they may differ from the counts: a hint delivered
    since the door's read is a row the count did not see), and the held and worked rows as the door's fold observed
    them. Question hints are not collected."""

    def read(connection: Any) -> tuple[Mapping[str, Any], Sequence[HelpRow]]:
        from learnloop.db.stores.help_assists import fold_row_levels

        fold = draft.server_hint_fold
        rows: list[HelpRow] = []
        door: dict[str, Any] = {"status": DOOR, "hints_used": int(draft.hints_used or 0), "primed": bool(draft.primed),
                                "auto_primed_reveal_total": draft.auto_primed_reveal_total, "server_fold": None}
        if fold is None:
            return {"door": door, "fold_rows": {"status": NOT_EVALUATED}, "held_rows": {"status": NOT_EVALUATED},
                    "question_hints": {"status": NOT_EVALUATED}}, rows
        door["server_fold"] = {
            "folded_hints": fold.folded_hints, "folded_primed": bool(fold.folded_primed), "base_hints": fold.base_hints,
            "base_primed": bool(fold.base_primed), "since": fold.since, "held_hints": fold.held_hints,
            "held_primed": bool(fold.held_primed), "fold_submission_id": fold.submission_id,
            "session_id": fold.session_id}
        for help_id, level in fold_row_levels(connection, practice_item_id=fold.practice_item_id,
                                              session_id=fold.session_id, submission_id=fold.submission_id,
                                              since=fold.since):
            rows.append(("help_assist", help_id, "hint" if 1 <= level <= 3 else "primed" if level >= 4 else "none"))
        seen = {row[1] for row in rows}
        held = [str(help_id) for help_id in fold.held_union if not str(help_id).startswith("#")]
        worked = [str(help_id) for help_id in fold.held_worked]
        rows += [("help_assist", help_id, "held") for help_id in held if help_id not in seen]
        rows += [("help_assist", help_id, "worked") for help_id in worked if help_id not in seen and help_id not in held]
        return {"door": door,
                "fold_rows": {"status": AT_CAPTURE, "counted_as": ["hint", "primed", "none"]},
                "held_rows": {"status": DOOR_OBSERVED, "counted_as": ["held", "worked"]},
                "question_hints": {"status": NOT_EVALUATED}}, rows

    return read


def _door_measurement(inputs: Any, decision: Any,
                      measurement_key: Callable[[], str | None]) -> Callable[[], tuple[str | None, Mapping[str, Any]]]:
    """The measurement, in two parts: the decision as the door took it (before the capture), and the measurement key
    read inside the capture through the caller's ``measurement_key`` (its delayed-check lookup is a later read than
    the decision's, and is labelled so)."""

    def measure() -> tuple[str | None, Mapping[str, Any]]:
        key = measurement_key()
        return key, {"decision": {"status": DOOR, "verdict": decision.verdict, "reason": decision.reason,
                                  "task_ids": list(decision.task_ids), "decided_at": inputs.at},
                     "key": {"status": AT_CAPTURE, "value": key}}

    return measure


def _freeze_binding(vault: Any, item: Any) -> dict[str, Any]:
    return {"practice_item_id": item.id, "assessment": assessment(vault, item)}


def _reused_freeze(draft: Any, wanted_assessment: Mapping[str, Any]) -> Callable[[Any], str | None]:
    """The newest freeze record this final submission may stand on: the same key, item, trace and interpretation, and
    the same effective assessment. Anything that differs is captured as a new practice record."""

    def find(connection: Any) -> str | None:
        from learnloop.serve_eligibility import trace_hash

        if not draft.submission_id:
            return None
        wanted = trace_hash(draft.learner_answer_md)
        for record in store.records_for_key(connection, source="self_grade_freeze",
                                            submission_key=draft.submission_id, newest_first=True):
            if (record["practice_item_id"] == draft.practice_item_id and record["interpretation"] == LEGACY
                    and record["payload"].get("trace_hash") == wanted
                    and record["binding"].get("assessment") == dict(wanted_assessment)):
                return record["id"]
        return None

    return find


def at_practice_door(vault: Any, repository: Any, draft: Any, *, item: Any, rubric: Any,
                     learning_object_id: str | None, inputs: Any, decision: Any,
                     measurement_key: Callable[[], str | None]) -> Any:
    """The record of a live door's submission at its first decision, before grading: ``draft`` with the record's id
    (unchanged otherwise), or ``draft`` itself when the capture was skipped. ``rubric`` is the one the door grades by
    (a frozen contract's, or the item's effective rubric). A submission with no key gets an identity of its own for
    this invocation; its nested doors decide again but capture nothing more."""

    def build() -> _Capture:
        effective = assessment(vault, item)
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
                     "assessment": effective, "graded_rubric_digest": _digest(rubric)},
            algorithm_version=_tag(vault), measure=_door_measurement(inputs, decision, measurement_key),
            help=_practice_help(draft), reuse=_reused_freeze(draft, effective))

    record_id = _write(repository, "practice_door", build)
    return draft if record_id is None else replace(draft, evidence_submission_id=record_id)


# -- The other live sources -------------------------------------------------------------------------------------------


def at_self_grade_freeze(vault: Any, repository: Any, *, item: Any, session_id: str | None, submission_id: str,
                         answer_md: str, explanation_md: str | None) -> str | None:
    """The record of a plain self-grade's frozen trace, after the freeze is saved and before the key is shown."""

    def build() -> _Capture:
        from learnloop.attempts.trace_evidence import compose_learner_trace
        from learnloop.serve_eligibility import trace_hash

        trace = compose_learner_trace(answer_md, explanation_md)
        return _Capture(
            source="self_grade_freeze", submission_key=submission_id, keyed=True, practice_item_id=item.id,
            learning_object_id=item.learning_object_id, session_id=session_id,
            payload={"learner_answer_md": trace, "answer_md": answer_md, "explanation_md": explanation_md,
                     "trace_hash": trace_hash(trace)},
            binding=_freeze_binding(vault, item), algorithm_version=_tag(vault))

    return _write(repository, "self_grade_freeze", build)


def at_teach_back_close(vault: Any, repository: Any, *, item: Any, conversation_id: str | None, transcript_md: str,
                        asked_criteria: Sequence[Any], session_id: str | None) -> str | None:
    """The record of a teach-back's close, once its transcript is rendered and before grading: keyed by the
    conversation; a close with no conversation id is its own identity, as its paid-result recovery treats it. The
    binding holds each asked criterion's content digest, not only its id."""

    def build() -> _Capture:
        criteria = sorted(({"id": str(criterion.id), "content_digest": _digest(criterion)} for criterion in asked_criteria),
                          key=lambda criterion: criterion["id"])
        return _Capture(
            source="teach_back_close", submission_key=conversation_id or _unkeyed(), keyed=bool(conversation_id),
            practice_item_id=item.id, learning_object_id=item.learning_object_id, session_id=session_id,
            payload={"transcript_md": transcript_md,
                     "asked_criterion_ids": [str(criterion.get("id")) for criterion in criteria]},
            binding={"practice_item_id": item.id, "assessment": assessment(vault, item), "asked_criteria": criteria},
            algorithm_version=_tag(vault))

    return _write(repository, "teach_back_close", build)


def at_lesson_check(vault: Any, repository: Any, *, lesson_id: str, check_ref: str, item: Any,
                    answer: str) -> str | None:
    """The record of a lesson check's answer at its acceptance, before grading. A check reference is the lesson's own
    (``c1``, ``c2``, …), so the key names the lesson too."""

    return _write(repository, "lesson_check_answer", lambda: _Capture(
        source="lesson_check_answer", submission_key=f"lesson:{lesson_id}:check:{check_ref}", keyed=True,
        practice_item_id=item.id, learning_object_id=item.learning_object_id,
        payload={"answer": answer, "check_ref": check_ref},
        binding={"practice_item_id": item.id, "assessment": assessment(vault, item), "lesson_id": lesson_id,
                 "check_ref": check_ref},
        algorithm_version=_tag(vault)))


def at_lesson_probe(vault: Any, repository: Any, *, lesson_id: str, probe_id: str, attempt_id: str, item: Any,
                    answer: str) -> str | None:
    """The record of a lesson probe's answer at its acceptance, before grading."""

    return _write(repository, "lesson_probe_answer", lambda: _Capture(
        source="lesson_probe_answer", submission_key=f"lesson:{lesson_id}:probe:{attempt_id}", keyed=True,
        practice_item_id=item.id, learning_object_id=item.learning_object_id,
        payload={"answer": answer, "probe_id": probe_id},
        binding={"practice_item_id": item.id, "assessment": assessment(vault, item), "lesson_id": lesson_id,
                 "probe_id": probe_id},
        algorithm_version=_tag(vault)))


__all__ = ["CAPTURE_VERSION", "LEGACY", "assessment", "at_lesson_check", "at_lesson_probe", "at_practice_door",
           "at_self_grade_freeze", "at_teach_back_close", "payload_version", "revision_hash"]
