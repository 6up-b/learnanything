"""What ended a check on your own before any attempt, as decision records (ADR-017).

A check on your own can end before the learner answers it: a lesson's generated delayed check is withdrawn by the
delayed checks' worker, a serving door or the serving build because its topic was shown since its commitment (or its
lesson went on after its last screen), or refused by its screen at serve or at its lesson's close; a certification
probe is withdrawn in the queue's cold lane. Each writer stores the end itself as it always has (an ``exposed`` or
``missing`` event, an expired task). The end's own row names a reason, and one reason (``answer_shown_since``) covers
three branches of the exposure rule, so the row alone cannot say how much cold-check evidence each rule costs or why a
given check vanished. These records add, at the moment it was decided, which writer ended it, by which rule, which
branches held, which rows and other lessons' checks they counted and which reveal verdicts they applied. Those facts
cannot be recovered later: routine rows lapse, verdicts arrive after the fact and the instant of the decision is not
stored anywhere else.

The record keeps ids and codes only. It never says "decided by a lesson reply the learner had not opened": a reader
asks that of the ids and the instant (``db.lesson_replies``), so a later definition of "opened" re-attributes old ends
without rewriting them. ``causes`` is a derived summary (:func:`cause_classes`) of the rows' kinds for counting.

Recording only. Builders are pure and every write goes through :func:`write`, which never raises; a reading that
fails gives a record carrying the error's type and place instead of its facts, and the end it describes stands either
way. Nothing replays these records (``tests/test_provenance.py``).

It imports only the provenance leaf, so the serving doors, the teacher, the cold lane and the plan can all import it
without joining an import cycle; the readings it summarises are taken by its callers and handed in.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from learnloop import provenance
from learnloop.provenance import DecisionRecord

KIND = "check_end"

# -- writers (the record's ``decided_by``) ---------------------------------------------------------------------------
#: The delayed checks' worker (``scheduling.lesson_delayed.record_exposures``).
WORKER = "worker"
#: A serving door's verdict (``scheduling.lesson_delayed.serve_refusal``).
DOOR = "door"
#: The serving build that publishes a due check (``scheduling.lesson_delayed_serve``).
SERVING_BUILD = "serving_build"
#: The screen of a check a partial receipt committed, when it is served (``teacher.delayed_generated``).
SCREEN_AT_SERVE = "screen_at_serve"
#: The screen at the lesson's close, or as a question written after the close is admitted.
SCREEN_AT_CLOSE = "screen_at_close"
#: A certification probe withdrawn by the queue's cold lane (``diagnosis.remediation.withdraw_cold_measurement``).
CERTIFICATION_WITHDRAWAL = "certification_withdrawal"
WRITERS = (WORKER, DOOR, SERVING_BUILD, SCREEN_AT_SERVE, SCREEN_AT_CLOSE, CERTIFICATION_WITHDRAWAL)

# -- the exposure rule's branches, in its order (``attempts.delayed_check_exposure.ExposureReading``) ----------------
BRANCHES = ("own_item", "topic", "after_close", "retaught")

# -- cause classes: only the kinds of row and rule the writers above can meet ----------------------------------------
#: A row a lesson wrote (basis ``lesson:<id>``): its replies, quick questions and cited passages; or, for a screen
#: or a publication, the lesson's own displayed text.
LESSON_REPLY = "lesson_reply"
#: An answer of the tutor outside a lesson (and a reveal verdict standing in for one).
TUTOR_ANSWER = "tutor_answer"
#: A source passage shown outside a lesson (the Reader, a cited span, an inline check's opened veil).
READER_PASSAGE = "reader_passage"
#: The expected answer shown on a feedback screen (the plain feedback, a self-grade's disclosure, a worked answer).
FEEDBACK_DISPLAY = "feedback_display"
#: Repair suggestions shown on a feedback screen.
REPAIR = "repair"
#: Help the learner asked for: a hint, a workbench hint, a figure, a method compared with a solution.
HELP = "help"
#: Another lesson checked the topic since the commitment.
RE_TEACHING = "re_teaching"
#: The screen could not establish independence (an answer its lexical stand-in cannot measure, a shared object).
SCREEN_LIMIT = "screen_limit"
#: The question shares lineage with an item the lesson showed.
LINEAGE = "lineage"
#: One of the lesson's own checks asked it or gave its answer.
OWN_CHECK = "own_check"
#: The item was answered after its cold check was set.
PRACTISED = "practised"
#: A row whose kind none of the above names (a writer added after this module): counted, never guessed.
UNCLASSIFIED = "unclassified"

#: The basis prefixes of help the learner asked for (``hints.service``, ``hints.workbench``, the figure door,
#: ``workbench.compare_methods``); a lesson's basis is ``lesson:``.
_HELP_BASES = ("hint:", "workbench_hint:", "figure:", "compare_methods:")
_KIND_CLASSES = {"tutor_answer": TUTOR_ANSWER, "source_review": READER_PASSAGE, "answer_display": FEEDBACK_DISPLAY,
                 "repair_display": REPAIR}

#: The screen's gates (``teacher.delayed_generated.screen``) and the lesson-went-on reason
#: (``scheduling.lesson_delayed_serve.SHOWN_BEFORE_PUBLICATION``), as the classes read them; pinned equal by tests.
RESTATES_LESSON, SAME_AS_LESSON_CHECK, ANSWER_SHOWN, SCREEN_UNCERTAIN = (
    "restates_lesson", "same_as_lesson_check", "answer_shown", "screen_uncertain")
LESSON_WENT_ON = "lesson_went_on_before_publication"
#: The cold lane's withdrawal for an answer since the check was set (``serve_eligibility``); pinned equal by a test.
PRACTISED_SINCE_SCHEDULED = "cold_check_practised_since_scheduled"
RETAUGHT_SINCE = "retaught_since"

#: The first failing turn could not be established: a later prefix passed after an earlier one failed, or the screen
#: on the whole journal did not refuse as the recorded screen did.
UNKNOWN_TURN = "unknown"


def row_class(source_kind: Any, basis: Any) -> str:
    """The cause class of one counted row, from its ``source_kind`` and ``basis`` alone (pure)."""

    basis = str(basis or "")
    if basis.startswith("lesson:"):
        return LESSON_REPLY
    if basis.startswith(_HELP_BASES):
        return HELP
    return _KIND_CLASSES.get(str(source_kind or ""), UNCLASSIFIED)


def cause_classes(rule: Any, rows: Iterable[tuple[Any, Any]] = (), *, retaught: bool = False,
                  screen: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    """The classes of cause behind an end (pure): each counted row's (:func:`row_class` of ``(source_kind, basis)``),
    re-teaching when another lesson's check counted, and for a screen's gate or a publication what the rule itself
    names. Sorted and without repeats, so two ends with the same causes compare equal."""

    out = {row_class(kind, basis) for kind, basis in rows}
    if retaught or rule == RETAUGHT_SINCE:
        out.add(RE_TEACHING)
    if rule == PRACTISED_SINCE_SCHEDULED:
        out.add(PRACTISED)
    if rule in (LESSON_WENT_ON, ANSWER_SHOWN):
        out.add(LESSON_REPLY)
    if rule == SAME_AS_LESSON_CHECK:
        out.add(OWN_CHECK)
    if rule == SCREEN_UNCERTAIN:
        out.add(SCREEN_LIMIT)
    if rule == RESTATES_LESSON:
        receipt = dict(screen or {})
        threshold = receipt.get("threshold")
        overlap = receipt.get("question_overlap")
        if receipt.get("lineage"):
            out.add(LINEAGE)
        if isinstance(overlap, (int, float)) and isinstance(threshold, (int, float)) and overlap >= threshold:
            out.add(LESSON_REPLY)
        if not receipt:
            out.add(UNCLASSIFIED)
    return tuple(sorted(out))


# -- reads the builders need (by id, from the caller's connection) ---------------------------------------------------


def _chunks(values: Sequence[str], size: int = 500) -> Iterable[list[str]]:
    for start in range(0, len(values), size):
        yield list(values[start:start + size])


def row_kinds(connection: Any, row_ids: Iterable[Any]) -> dict[str, tuple[Any, Any]]:
    """``id -> (source_kind, basis)`` for reveal rows and reveal verdicts (a verdict stands in for its display, so it
    takes that display's kind), read by id. A table the vault does not have yet reads as no rows."""

    import sqlite3

    wanted = sorted({str(value) for value in row_ids if value})
    out: dict[str, tuple[Any, Any]] = {}
    for table, kind in (("reveal_events", "source_kind"), ("reveal_verdicts", "display_kind")):
        missing = [value for value in wanted if value not in out]
        for chunk in _chunks(missing):
            try:
                rows = connection.execute(
                    f"SELECT id, {kind}, basis FROM {table} WHERE id IN ({', '.join('?' for _ in chunk)})", chunk)
            except sqlite3.OperationalError as exc:
                if "no such table" in str(exc):
                    break
                raise
            out.update({str(row[0]): (row[1], row[2]) for row in rows})
    return out


def event_id(connection: Any, *, lesson_id: str, node_id: str, purpose: str, event: str) -> str | None:
    """The id of a check's event of that kind (at most one per kind and check), for the record's ``detail_id``."""

    row = connection.execute(
        "SELECT id FROM lesson_delayed_checks WHERE lesson_id = ? AND node_id = ? AND purpose = ? AND event = ?",
        (lesson_id, node_id, purpose, event)).fetchone()
    return str(row[0]) if row is not None else None


# -- builders (pure) -------------------------------------------------------------------------------------------------


def _code(value: Any) -> str | None:
    return value if provenance.is_code(value) else None


def _number(value: Any) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(float(value)) else None


def _compact(values: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None and value != [] and value != {}}


def capped(values: Iterable[Any], *, limit: int = provenance.MAX_ALTERNATIVES) -> tuple[list[str], int]:
    """The first ``limit`` ids as a record keeps them (``provenance.ref``), and how many more there were."""

    refs = [value for value in (provenance.ref(item) for item in values) if value is not None]
    return refs[:limit], max(0, len(refs) - limit)


def _ids_fact(facts: dict[str, Any], name: str, values: Iterable[Any]) -> None:
    kept, overflow = capped(values)
    if kept:
        facts[name] = kept
    if overflow:
        facts[f"{name}_overflow"] = overflow


def _check_facts(*, lesson_id: Any, node_id: Any, learning_object_id: Any) -> dict[str, Any]:
    return _compact({"lesson": provenance.ref(lesson_id), "node": provenance.ref(node_id),
                     "learning_object": provenance.ref(learning_object_id)})


def _failed(record: DecisionRecord, error: BaseException) -> DecisionRecord:
    return replace(record, error_type=_code(type(error).__name__), error_where=_where(provenance.where(error)))


def _where(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    return "".join(ch if (ch.isalnum() or ch in "_.:/@+#=-") else "_" for ch in value)[:160]


def exposure_end(*, writer: str, rule: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any,
                 reading: Any = None, kinds: Mapping[str, tuple[Any, Any]] | None = None, now: Any = None,
                 since: Any = None, algorithm_version: Any = None, error: BaseException | None = None
                 ) -> DecisionRecord:
    """A generated delayed check withdrawn because its topic was shown since its commitment (or re-taught), by the
    worker, a door or the serving build: the rule the end stored (``rule``) and the exposure rule read once at the
    same instant (``reading``, an ``ExposureReading``): every branch that holds, the ids each branch counted (capped,
    with the overflow counted), the topic's total, the verdicts applied, ``at``/``since``/``lesson_end``, whether the
    reading's first holding branch agrees with the stored reason, and the cause classes of the holding branches'
    rows (``kinds``: :func:`row_kinds`). ``error``: the reading failed; the record says so and names no rows."""

    facts = _check_facts(lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id)
    record = DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item", subject_id=provenance.ref(item_id), decided_by=writer,
        rule=_code(rule) or "unspecified", detail_table="lesson_delayed_checks",
        versions=_compact({"algorithm_version": _code(algorithm_version)}))
    if reading is None or error is not None:
        facts.update(_compact({"at": _code(now), "since": _code(since)}))
        record = replace(record, facts=facts)
        return _failed(record, error) if error is not None else record
    kinds = dict(kinds or {})
    holding = [name for name in BRANCHES if getattr(reading, name).holds]
    facts.update(_compact({"at": _code(reading.at), "since": _code(reading.since),
                           "lesson_end": _code(reading.lesson_end), "holding": holding,
                           "agrees": reading.reason == rule,
                           "topic_total": _number(round(float(reading.topic.total), 6))
                           if reading.topic.total is not None else None}))
    for name in BRANCHES:
        _ids_fact(facts, name, getattr(reading, name).ids)
    _ids_fact(facts, "verdicts", reading.verdict_ids)
    rows = [kinds[str(row_id)] if str(row_id) in kinds else (None, None)
            for name in holding if name != "retaught" for row_id in getattr(reading, name).ids]
    facts["causes"] = list(cause_classes(rule, rows, retaught="retaught" in holding))
    return replace(record, facts=facts)


def publication_end(*, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, claimed_turn: Any,
                    latest_turn: Any, at: Any, algorithm_version: Any = None) -> DecisionRecord:
    """A claimed check the serving build never published because its lesson went on after the screen the claim
    recorded: the turn claimed and the lesson's latest turn then."""

    facts = _check_facts(lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id)
    facts.update(_compact({"at": _code(at), "claimed_turn": _number(claimed_turn),
                           "latest_turn": _number(latest_turn)}))
    facts["causes"] = list(cause_classes(LESSON_WENT_ON))
    return DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item", subject_id=provenance.ref(item_id),
        decided_by=SERVING_BUILD, rule=LESSON_WENT_ON, facts=facts, detail_table="lesson_delayed_checks",
        versions=_compact({"algorithm_version": _code(algorithm_version)}))


def screen_end(*, writer: str, gate: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any,
               receipt: Mapping[str, Any] | None, turn_read: Any, last_passing_turn: Any = None, at: Any = None,
               algorithm_version: Any = None) -> DecisionRecord:
    """A generated check refused by its screen (at serve: ``exposed``; at the close: ``missing``): the gate, the
    lesson turn the screen read and, at serve, the turn of its latest passing screen before it. Only codes and
    numbers from the screen's receipt (its version and the measures beside their threshold), never its objects."""

    receipt = dict(receipt or {})
    comparator = dict(receipt.get("comparator") or {})
    reveal = dict(receipt.get("reveal") or {})
    independence = dict(receipt.get("independence") or {})
    facts = _check_facts(lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id)
    facts.update(_compact({
        "at": _code(at), "turn_read": _number(turn_read), "last_passing_turn": _number(last_passing_turn),
        "screen_version": _code(receipt.get("version")), "question_overlap": _number(receipt.get("question_overlap")),
        "threshold": _number(receipt.get("threshold")), "lineage_n": len(receipt.get("lineage") or ()) or None,
        "check_overlap": _number(comparator.get("question_overlap")),
        "solution_gives_answer": comparator.get("solution_gives_answer") or None,
        "reveal_overlap": _number(reveal.get("overlap")), "reveal_leaks": reveal.get("leaks") or None,
        "key_measurable": independence.get("key_measurable"),
        "shared_objects_n": len(independence.get("shared_objects") or ()) or None,
    }))
    facts["causes"] = list(cause_classes(gate, screen=receipt))
    return DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item", subject_id=provenance.ref(item_id), decided_by=writer,
        rule=_code(gate) or "unspecified", facts=facts, detail_table="lesson_delayed_checks",
        versions=_compact({"algorithm_version": _code(algorithm_version)}))


def first_failing_turn(parent: DecisionRecord, *, first_failing: Any, turns: int, screens_run: int,
                       error: BaseException | None = None) -> DecisionRecord:
    """The child of a screen's end: the earliest lesson turn whose journal prefix the same screen refuses (``0``: the
    lesson's text did not matter), :data:`UNKNOWN_TURN` when that could not be established, with how many prefix
    screens it took. ``first_failing <= last_passing_turn`` on the parent means the vault view changed, not the
    lesson."""

    facts = _compact({"first_failing_turn": first_failing if isinstance(first_failing, int)
                      and not isinstance(first_failing, bool) else _code(first_failing),
                      "turn_read": parent.facts.get("turn_read"),
                      "last_passing_turn": parent.facts.get("last_passing_turn"),
                      "turns": _number(turns), "screens_run": _number(screens_run)})
    record = DecisionRecord(
        kind=f"{KIND}_turn", status="withdrawn", subject_kind=parent.subject_kind, subject_id=parent.subject_id,
        decided_by=parent.decided_by, rule=parent.rule, facts=facts, parent_id=parent.id,
        detail_table=parent.detail_table, detail_id=parent.detail_id)
    return _failed(record, error) if error is not None else record


def _get(decision: Any, name: str) -> Any:
    if isinstance(decision, Mapping):
        return decision.get(name)
    return getattr(decision, name, None)


def eligibility_facts(decision: Any, *, ids_kept: int) -> dict[str, Any]:
    """The facts of a planned cold check the serve could not take cold (``serve_eligibility.EligibilityDecision`` or
    its ``record()``), as the daily plan's record keeps them: verdict, request, holds, total, rows and tasks."""

    def refs(values: Any) -> list[str]:
        out = [provenance.ref(value) for value in (values or ()) if value is not None]
        return [value for value in out[:ids_kept] if value is not None]

    retimes = _get(decision, "retimes") or ()
    withdrawals = _get(decision, "withdrawals") or ()
    retimes = dict(retimes.items() if isinstance(retimes, Mapping) else retimes)
    withdrawals = dict(withdrawals.items() if isinstance(withdrawals, Mapping) else withdrawals)
    return _compact({
        "verdict": _code(_get(decision, "verdict")),
        "request": _code(_get(decision, "request")),
        "until": _code(_get(decision, "until")),
        "window_until": _code(_get(decision, "window_until")),
        "reveal_total": _number(_get(decision, "reveal_total")),
        "primed": bool(_get(decision, "primed") or False),
        "reveal_events": refs(_get(decision, "reveal_event_ids")),
        "tasks": refs(_get(decision, "task_ids")),
        "retimed": refs(retimes),
        "task_withdrawals": sorted({code for code in (_code(value) for value in withdrawals.values()) if code}),
    })


def serve_eligibility(decision: Any, *, block_id: Any, displaced: bool, ids_kept: int) -> DecisionRecord:
    """A planned cold check the serve could not take cold: displaced from its block, or served as ordinary practice
    with its task re-timed. The daily plan's record (``daily_plan.plan_records``), here so the cold lane's withdrawal
    can keep the same shape without importing the plan."""

    item = provenance.ref(_get(decision, "practice_item_id"))
    return DecisionRecord(
        kind="serve_eligibility",
        status="excluded" if displaced else "fallback",
        subject_kind="item",
        subject_id=item,
        chosen_ref=None if displaced else item,
        decided_by="serve_eligibility",
        rule=_code(_get(decision, "reason")) or "unspecified",
        facts=_compact({**eligibility_facts(decision, ids_kept=ids_kept), "block": provenance.ref(block_id)}),
    )


def certification_withdrawal(decision: Mapping[str, Any] | None, *, task_id: Any, task_kind: Any, item_id: Any,
                             reason: Any, reveal_event_ids: Sequence[Any],
                             kinds: Mapping[str, tuple[Any, Any]] | None = None,
                             error: BaseException | None = None) -> DecisionRecord:
    """A certification probe the cold lane withdrew (its task expires): the eligibility decision it acted on, in the
    serve-eligibility record's shape, with its ``at``, every row id it named (the overflow counted) and the causes."""

    decision = dict(decision or {})
    facts = eligibility_facts(decision, ids_kept=provenance.MAX_ALTERNATIVES)
    facts.pop("reveal_events", None)
    _ids_fact(facts, "reveal_events", reveal_event_ids)
    facts.update(_compact({"at": _code(decision.get("at")), "task": provenance.ref(task_id),
                           "task_kind": _code(task_kind)}))
    kinds = dict(kinds or {})
    rows = [kinds.get(str(row_id), (None, None)) for row_id in reveal_event_ids]
    facts["causes"] = list(cause_classes(reason, rows))
    record = DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item",
        subject_id=provenance.ref(item_id or decision.get("practice_item_id")),
        decided_by=CERTIFICATION_WITHDRAWAL, rule=_code(reason) or "unspecified", facts=facts,
        detail_table="followup_tasks", detail_id=provenance.ref(task_id))
    return _failed(record, error) if error is not None else record


# -- writing ---------------------------------------------------------------------------------------------------------


def write(repository: Any, record: DecisionRecord | None) -> str | None:
    """Write ``record`` through ``repository`` (in the caller's transaction when one is open); its id, or None. Never
    raises: a record never changes the end it describes."""

    if record is None:
        return None
    return provenance.write_through(repository, record)


def quietly(build: Any, fallback: Any = None) -> DecisionRecord | None:
    """``build()``, or ``fallback(error)`` when it raises (a record carrying the error), or None. Never raises."""

    try:
        return build()
    except Exception as error:  # noqa: BLE001 - a record never changes the end it describes
        if fallback is None:
            return None
        try:
            return fallback(error)
        except Exception:  # noqa: BLE001 - nothing is left to record
            return None


__all__ = [
    "BRANCHES", "CERTIFICATION_WITHDRAWAL", "DOOR", "FEEDBACK_DISPLAY", "HELP", "KIND", "LESSON_REPLY", "LINEAGE",
    "OWN_CHECK", "PRACTISED", "READER_PASSAGE", "REPAIR", "RE_TEACHING", "SCREEN_AT_CLOSE", "SCREEN_AT_SERVE",
    "SCREEN_LIMIT", "SERVING_BUILD", "TUTOR_ANSWER", "UNCLASSIFIED", "UNKNOWN_TURN", "WORKER", "WRITERS", "capped",
    "cause_classes", "certification_withdrawal", "eligibility_facts", "event_id", "exposure_end",
    "first_failing_turn", "publication_end", "quietly", "row_class", "row_kinds", "screen_end",
    "serve_eligibility", "write",
]
