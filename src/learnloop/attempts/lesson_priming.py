"""Whether lesson replies the learner had not opened decided an answer's priming: recorded when it happens.

A lesson reply counts as exposure from the moment it is committed, opened or not (``learnloop.db.lesson_replies``). So a
reply the learner never had on screen can make their next answer on its topic count as practice. To tell them so
honestly, and to count how often it happens, the decision is asked a second question at the moment it is taken: would
it still have primed without the rows of lesson replies not opened as of that moment? History is never rebuilt for
this: a window rebuilt from stamps is not exact, and a total that matches proves nothing about which rows it summed.

* :func:`decided_by`: primed, and not primed on the same inputs without the unopened lesson rows. Holding the inputs
  and what was known of the reveal verdicts fixed, removing only lesson rows is a sound counterfactual: a separately
  sufficient display or verdict still primes. This names the cause of a decision already taken (a record, a refusal's
  words); it is never shown before the answer, since a tutor verdict still on its way or a routine display about to
  lapse can reverse a decision before Submit.
* :func:`sufficient`: the unopened lesson rows' summed amount alone reaches the threshold. Lesson rows never lapse
  and are never judged by the Decider, so this holds until the item's next attempt whatever else changes: it is the
  only reading a screen may show before the answer.
* The outcome is ``decided`` (with the lessons whose rows were removed), ``not_decided``, or ``unknown`` (it still
  primes without the unopened rows, but a lesson among the counted rows does not record its screen's intervals, so its
  rows may have been unopened too; or the read failed). A priming the learner chose (a
  draft primed before the ledger was read: the source-review retry, worked help) is never a lesson's: nothing is
  recorded for it.

Nothing that decides reads these facts. They feed the feedback line and the teacher report only, are written by the
attempt's own transaction on its debug payload, and a replay carries them verbatim (never re-derived: the window and
the openings have moved on by then).
"""

from __future__ import annotations

import json
import logging
import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from learnloop.db import lesson_replies as LR
from learnloop import serve_eligibility

LOG = logging.getLogger(__name__)

DECIDED = "decided"
NOT_DECIDED = "not_decided"
UNKNOWN = "unknown"
OUTCOMES = (DECIDED, NOT_DECIDED, UNKNOWN)

#: The debug payload's keys (absent where the door's rule did not prime, so every other payload is unchanged).
COUNTED_IDS_KEY = "auto_primed_reveal_ids"
DOOR_KEY = "lesson_reply_priming"
READ_AT_KEY = "lesson_reply_read_at"
DELAYED_KEY = "delayed_priming"


@dataclass(frozen=True)
class PrimingFact:
    """What a route's priming owed to lesson replies the learner had not opened."""

    outcome: str
    lessons: tuple[str, ...] = ()

    def payload(self) -> dict[str, Any]:
        return {"outcome": self.outcome, "lessons": list(self.lessons)}

    @classmethod
    def from_payload(cls, value: Any) -> PrimingFact | None:
        if not isinstance(value, Mapping) or value.get("outcome") not in OUTCOMES:
            return None
        return cls(outcome=str(value["outcome"]), lessons=tuple(str(lesson) for lesson in value.get("lessons") or ()))


UNKNOWN_FACT = PrimingFact(UNKNOWN)


# -- the pure rule ----------------------------------------------------------------------------------------------------


def _row_id(row: Any) -> str:
    return str(row.get("id") if isinstance(row, Mapping) else getattr(row, "id", "") or "")


def _row_field(row: Any, name: str) -> Any:
    return row.get(name) if isinstance(row, Mapping) else getattr(row, name, None)


def primed(inputs: serve_eligibility.EligibilityInputs) -> bool:
    return serve_eligibility.submit_exposure(inputs).primed_by_ledger


def without(inputs: serve_eligibility.EligibilityInputs,
            ids: Iterable[str]) -> serve_eligibility.EligibilityInputs:
    """The same inputs without the rows named."""

    removed = set(ids)
    return replace(inputs, reveals=tuple(row for row in inputs.reveals if row.id not in removed))


def decided_by(inputs: serve_eligibility.EligibilityInputs, unopened_ids: Iterable[str]) -> bool:
    """Primed on ``inputs``, and not primed on the same inputs without the rows in ``unopened_ids``."""

    ids = set(unopened_ids)
    return bool(ids) and primed(inputs) and not primed(without(inputs, ids))


def sufficient(rows: Iterable[Any], unopened_ids: Iterable[str]) -> bool:
    """The rows named in ``unopened_ids`` alone reach the priming threshold."""

    ids = set(unopened_ids)
    total = math.fsum(float(_row_field(row, "amount") or 0.0) for row in rows if _row_id(row) in ids)
    return total >= serve_eligibility.AUTO_PRIME_REVEAL_THRESHOLD


@dataclass(frozen=True)
class Unopened:
    """The lesson rows among some counted rows that were not opened as of an instant."""

    ids: frozenset[str]
    lessons: tuple[str, ...]
    #: A lesson among the rows does not record its screen's intervals: nothing can be said of it.
    unjudged: bool


def unopened_rows(rows: Iterable[Any], openings: Mapping[str, LR.Opening], at: Any) -> Unopened:
    """Which of ``rows`` (ledger rows or verdict stand-ins) are a lesson's display not opened as of ``at``."""

    ids: set[str] = set()
    lessons: set[str] = set()
    unjudged = False
    for row in rows:
        lesson = LR.lesson_of(_row_field(row, "basis"))
        if lesson is None:
            continue
        found = openings.get(lesson, LR.NOT_JUDGED)
        if not found.judged:
            unjudged = True
            continue
        if found.unopened(_row_field(row, "created_at"), at):
            ids.add(_row_id(row))
            lessons.add(lesson)
    return Unopened(ids=frozenset(ids - {""}), lessons=tuple(sorted(lessons)), unjudged=unjudged)


def lessons_in(rows: Iterable[Any]) -> set[str]:
    return {lesson for row in rows if (lesson := LR.lesson_of(_row_field(row, "basis"))) is not None}


def door_fact(inputs: serve_eligibility.EligibilityInputs, exposure: serve_eligibility.SubmitExposure,
              openings: Mapping[str, LR.Opening]) -> PrimingFact:
    """The fact for a priming submit's rule decided on ``inputs`` (whose reading is ``exposure``). Removing the
    unopened rows of judged lessons and finding it no longer primes is ``decided`` whatever else counted (removing more
    rows could only lower the total). When it still primes but a lesson among the counted rows does not record its
    screen's intervals, its rows might have been unopened too: ``unknown``."""

    found = unopened_rows(exposure.counted, openings, inputs.at)
    if decided_by(inputs, found.ids):
        return PrimingFact(DECIDED, found.lessons)
    return UNKNOWN_FACT if found.unjudged else PrimingFact(NOT_DECIDED)


# -- the shell --------------------------------------------------------------------------------------------------------


def read_openings(repository: Any, lesson_ids: Iterable[str], at: Any) -> dict[str, LR.Opening]:
    wanted = set(lesson_ids)
    if not wanted:
        return {}
    with repository.connection() as connection:
        return LR.opening(connection, wanted, at)


def at_door(repository: Any, inputs: serve_eligibility.EligibilityInputs,
            exposure: serve_eligibility.SubmitExposure) -> PrimingFact:
    """:func:`door_fact` with the openings read now. A failed read records ``unknown`` and never fails the answer."""

    try:
        return door_fact(inputs, exposure, read_openings(repository, lessons_in(exposure.counted), inputs.at))
    except Exception:  # noqa: BLE001 - an audit fact about a decision already taken must never fail the answer
        LOG.warning("lesson reply openings not read for %s; recorded unknown", inputs.practice_item_id, exc_info=True)
        return UNKNOWN_FACT


def refusal_decided(repository: Any, inputs: serve_eligibility.EligibilityInputs) -> bool:
    """Whether a refusal decided on ``inputs`` was decided by unopened lesson replies (its words name that cause). A
    failed read keeps the refusal's own words."""

    try:
        exposure = serve_eligibility.submit_exposure(inputs)
        openings = read_openings(repository, lessons_in(exposure.counted), inputs.at)
        return door_fact(inputs, exposure, openings).outcome == DECIDED
    except Exception:  # noqa: BLE001 - the words only name the cause; the refusal stands either way
        LOG.warning("lesson reply openings not read for %s's refusal", inputs.practice_item_id, exc_info=True)
        return False


def sufficient_alone(repository: Any, inputs: serve_eligibility.EligibilityInputs, *,
                     strict: bool = False) -> tuple[str, ...]:
    """For a screen shown before the answer: the lessons whose replies, not opened as of ``inputs.at``, are enough on
    their own to make an answer on the item count as practice (their rows in submit's window, summed); empty when they
    are not. Nothing the Decider or time does can undo that before the item's next attempt. A read that fails shows
    nothing, unless ``strict``: then it raises, for a caller that must tell "not new" from "could not tell" (a re-read
    that would otherwise put back a sentence saying the learner saw the answer)."""

    try:
        counted = serve_eligibility.submit_exposure(inputs).counted
        found = unopened_rows(counted, read_openings(repository, lessons_in(counted), inputs.at), inputs.at)
        return found.lessons if found.ids and sufficient(counted, found.ids) else ()
    except Exception:  # noqa: BLE001 - a label that is not shown misleads no one
        if strict:
            raise
        LOG.warning("lesson reply openings not read for %s's practice line", inputs.practice_item_id, exc_info=True)
        return ()


# -- the record on the draft and the payload --------------------------------------------------------------------------


#: Every key this record writes, in the order it writes them.
PAYLOAD_KEYS = (COUNTED_IDS_KEY, DOOR_KEY, READ_AT_KEY, DELAYED_KEY)


@dataclass(frozen=True)
class LessonReplyRecord:
    """What decided an answer's priming, carried on its draft from the decision to the debug payload. Where submit's
    rule primed it: the ids of the rows it counted, whether lesson replies the learner had not opened decided it, and the
    instant whose openings were read. Where a delayed check's exposure primed it, the same fact for that route. A
    replayed attempt carries its recorded keys instead, as JSON text, written back exactly. Audit facts only: nothing
    that decides reads them."""

    counted_ids: tuple[str, ...] = ()
    door: PrimingFact | None = None
    read_at: str | None = None
    delayed: PrimingFact | None = None
    recorded_json: tuple[tuple[str, str], ...] = ()


def door_record(repository: Any, inputs: serve_eligibility.EligibilityInputs,
                exposure: serve_eligibility.SubmitExposure, *, at: str) -> LessonReplyRecord:
    """The record where submit's rule primed the draft, taken at the decision: the counted rows and the openings move
    on after this instant."""

    return LessonReplyRecord(counted_ids=tuple(row.id for row in exposure.counted),
                             door=at_door(repository, inputs, exposure), read_at=at)


def with_delayed(record: LessonReplyRecord | None, fact: PrimingFact) -> LessonReplyRecord:
    """``record`` with the delayed route's fact added (a draft the door did not prime has no record yet)."""

    return replace(record or LessonReplyRecord(), delayed=fact)


def payload_facts(draft: Any) -> dict[str, Any]:
    """The attempt's debug payload keys for what primed it (none where nothing was recorded, so every other payload is
    unchanged). A replayed draft carries the recorded keys themselves, written back exactly as they were."""

    record = getattr(draft, "lesson_reply_record", None)
    if record is None:
        return {}
    if record.recorded_json:
        return {key: json.loads(value) for key, value in record.recorded_json}
    out: dict[str, Any] = {}
    if record.door is not None:
        out[COUNTED_IDS_KEY] = list(record.counted_ids)
        out[DOOR_KEY] = record.door.payload()
        out[READ_AT_KEY] = record.read_at
    if record.delayed is not None:
        out[DELAYED_KEY] = record.delayed.payload()
    return out


def replayed_facts(payload: Mapping[str, Any]) -> dict[str, Any]:
    """The replay draft's priming record: the recorded keys, present ones only, their values kept as JSON text so that a
    field a later writer adds survives and nothing is synthesized (never re-derived: the window and the openings have
    moved on by then)."""

    recorded = tuple((key, json.dumps(payload[key])) for key in PAYLOAD_KEYS if key in payload)
    return {"lesson_reply_record": LessonReplyRecord(recorded_json=recorded)} if recorded else {}


def recorded_lesson_reply_primed(payload: Mapping[str, Any]) -> bool:
    """Whether the attempt's recorded facts say lesson replies not opened decided its priming: every route recorded
    says ``decided`` (an answer primed by both routes needs both), and at least one was recorded."""

    facts = [fact for fact in (PrimingFact.from_payload(payload.get(DOOR_KEY)),
                               PrimingFact.from_payload(payload.get(DELAYED_KEY))) if fact is not None]
    return bool(facts) and all(fact.outcome == DECIDED for fact in facts)


def evaluate_quietly(read: Callable[[], PrimingFact], *, what: str) -> PrimingFact:
    """``read()``, or ``unknown`` when it fails (logged): a fact about a decision never fails the answer."""

    try:
        return read()
    except Exception:  # noqa: BLE001 - see above
        LOG.warning("lesson reply priming not evaluated for %s; recorded unknown", what, exc_info=True)
        return UNKNOWN_FACT


__all__ = [
    "COUNTED_IDS_KEY", "DECIDED", "DELAYED_KEY", "DOOR_KEY", "LessonReplyRecord", "NOT_DECIDED", "OUTCOMES",
    "PAYLOAD_KEYS", "PrimingFact", "READ_AT_KEY",
    "UNKNOWN", "UNKNOWN_FACT", "Unopened", "at_door", "decided_by", "door_fact", "door_record", "evaluate_quietly",
    "lessons_in",
    "payload_facts", "primed", "read_openings", "recorded_lesson_reply_primed", "refusal_decided", "replayed_facts",
    "sufficient", "sufficient_alone", "unopened_rows", "with_delayed", "without",
]
