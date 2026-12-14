"""What ended a check on your own before any attempt, as decision records (ADR-017).

A check on your own can end before the learner answers it: a lesson's generated delayed check is withdrawn by the
delayed checks' worker, a serving door or the serving build because its topic was shown since its commitment (or its
lesson's journal moved after its last screen), or refused by its screen at serve or at its lesson's close; a
certification probe is withdrawn in the queue's cold lane. Each writer stores the end itself as it always has (an
``exposed`` or ``missing`` event, an expired task). The end's own row names a reason, and one reason
(``answer_shown_since``) covers three branches of the exposure rule, so the row alone cannot say how much cold-check
evidence each rule costs or why a given check vanished. These records add which writer ended it, by which rule and
with what evidence, taken from the deciding read itself: the branch that held and the rows it counted, the branches
it read before that and found not holding, the verdicts applied, and the instant. A writer that ends the check outside
a write lock also has the decision read the branches it did not need, in the same call and at the same instant, so the
record can say whether the deciding cause decided alone; nothing is read after the decision, so evidence that arrived
later is never mixed in. Those facts cannot be recovered afterwards: routine rows lapse, verdicts arrive after the fact
and the instant of the decision is stored nowhere else.

The record keeps ids, hashes and codes only. It never says "decided by a lesson reply the learner had not opened": a
reader asks that of the ids and the instant (``db.lesson_replies``), so a later definition of "opened" re-attributes
old ends without rewriting them. ``causes`` is a derived summary (:func:`cause_classes`) of the rows' kinds.

Recording only, with a stated limit. Every write goes through :func:`write` inside :func:`quietly`, argument building
included, so an exception in the recording never reaches the end's code; a read the record needs that fails gives a
record carrying the error's type and place instead of those facts. The insert runs in a savepoint of the end's own
transaction, so an ordinary statement failure (a constraint, a trigger's abort, a value the table refuses) rolls back
the record alone and never changes the end. A failure that aborts the whole transaction (the disk full, an I/O error)
is not isolated by a savepoint, and the end goes with it, as it would with any other statement of that transaction. A
failed write leaves no record at all, so the records alone cannot prove that every end was recorded: a report counts
the ends without one from the ends' own rows.

Bounded: the record reuses the rows the decision already read and keeps ids up to the cap a record keeps
(``provenance.MAX_ALTERNATIVES``) with their count. The later branches are the rule's own reads, the same work the
decision does for a check it leaves cold, made only by the worker and a door, outside any transaction; the serving
build, under its write lock (and the lesson lock in a step's drain), reads none of them. Nothing replays these records
(``tests/test_provenance.py``).

It imports only the provenance leaf, so the serving doors, the teacher, the cold lane and the plan can all import it
without joining an import cycle; the evidence it summarises is taken by its callers and handed in.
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

# -- the exposure rule's branches, in its order (``attempts.delayed_check_exposure.topic_exposure``) -----------------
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
#: The lesson's journal moved after the screen a claim recorded, with no displayed turn after it established.
JOURNAL_ADVANCED = "journal_advanced"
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
#: The cold lane's withdrawal for an answer shown with no lapse (``serve_eligibility``); pinned equal by a test.
COLD_CHECK_ANSWER_SHOWN = "cold_check_answer_shown"
#: Whether the deciding branch decided alone could not be established (a later branch's read failed, or none was read).
UNKNOWN_ALONE = "unknown"
#: How a screen's non-transcript inputs compare with those of the check's latest passing screen.
INPUTS_SAME, INPUTS_DIFFERENT, INPUTS_UNKNOWN = "same", "different", "unknown"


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
    if rule == ANSWER_SHOWN:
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


# -- reads the builders need (from the caller's connection, bounded by the cap a record keeps) ------------------------


def row_kinds(connection: Any, row_ids: Iterable[Any]) -> dict[str, tuple[Any, Any]]:
    """``id -> (source_kind, basis)`` for at most :data:`provenance.MAX_ALTERNATIVES` reveal rows or verdicts (a verdict
    stands in for its display, so it takes that display's kind), read by id. A table the vault does not have yet reads
    as no rows."""

    import sqlite3

    wanted = sorted({str(value) for value in row_ids if value})[:provenance.MAX_ALTERNATIVES]
    out: dict[str, tuple[Any, Any]] = {}
    for table, kind in (("reveal_events", "source_kind"), ("reveal_verdicts", "display_kind")):
        missing = [value for value in wanted if value not in out]
        if not missing:
            break
        try:
            rows = connection.execute(
                f"SELECT id, {kind}, basis FROM {table} WHERE id IN ({', '.join('?' for _ in missing)})", missing)
        except sqlite3.OperationalError as exc:
            if "no such table" in str(exc):
                continue
            raise
        out.update({str(row[0]): (row[1], row[2]) for row in rows})
    return out


def event_row(connection: Any, *, lesson_id: str, node_id: str, purpose: str, event: str) -> tuple[str, str] | None:
    """``(id, created_at)`` of a check's event of that kind (at most one per kind and check): the record points at
    it and, where it names no instant of its own, takes the event's."""

    row = connection.execute(
        "SELECT id, created_at FROM lesson_delayed_checks WHERE lesson_id = ? AND node_id = ? AND purpose = ? "
        "AND event = ?", (lesson_id, node_id, purpose, event)).fetchone()
    return (str(row[0]), str(row[1])) if row is not None else None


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


def _ids_fact(facts: dict[str, Any], name: str, values: Iterable[Any], *, count: int | None = None) -> None:
    """``values`` under ``name``, capped, and ``<name>_overflow`` when more were found (``count``: how many there
    were in all, when the caller read only the first ones)."""

    kept, overflow = capped(values)
    if count is not None:
        overflow = max(overflow, count - len(kept))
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


def _versions(algorithm_version: Any) -> dict[str, Any]:
    return _compact({"algorithm_version": _code(algorithm_version)})


def exposure_end(*, writer: str, rule: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any,
                 observed: Mapping[str, Any] | None, algorithm_version: Any = None) -> DecisionRecord:
    """A generated delayed check withdrawn because its topic was shown since its commitment (or re-taught), by the
    worker, a door or the serving build, from what its deciding read saw (``observed``,
    ``topic_exposure``'s): the branch that decided (``deciding_branch``) and the ids it counted, the branches read
    before it that did not hold (``not_holding``), each read branch's ids capped with its overflow, the topic's total
    when it was read, the verdicts applied, ``at``/``since``/``lesson_end`` and the after-close read's own instant,
    the cause classes of the deciding branch's rows, and, when the writer read them, the branches after it
    (:func:`_later_facts`: whether the deciding cause decided alone). Without the decision's evidence the record says
    so (``evidence: missing``) and names no rows."""

    facts = _check_facts(lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id)
    record = DecisionRecord(kind=KIND, status="withdrawn", subject_kind="item", subject_id=provenance.ref(item_id),
                            decided_by=writer, rule=_code(rule) or "unspecified", detail_table="lesson_delayed_checks",
                            versions=_versions(algorithm_version))
    observed = dict(observed or {})
    branches = [dict(branch) for branch in observed.get("branches") or ()]
    deciding = branches[-1] if branches and branches[-1].get("holds") else None
    facts.update(_compact({"at": _code(observed.get("at")), "since": _code(observed.get("since")),
                           "lesson_end": _code(observed.get("lesson_end")),
                           "after_close_read_at": _code(observed.get("after_close_read_at"))}))
    if deciding is None:
        facts["evidence"] = "missing"
        facts["causes"] = [UNCLASSIFIED]
        return replace(record, facts=facts)
    facts["deciding_branch"] = deciding["name"]
    facts["not_holding"] = [branch["name"] for branch in branches[:-1]]
    for branch in branches:
        _ids_fact(facts, str(branch["name"]), (row[0] for row in branch.get("rows") or ()), count=branch.get("count"))
        if branch["name"] == "topic" and branch.get("total") is not None:
            facts["topic_total"] = _number(round(float(branch["total"]), 6))
    _ids_fact(facts, "verdicts", dict.fromkeys(value for branch in branches for value in branch.get("verdicts") or ()))
    rows = [(row[1], row[2]) for row in deciding.get("rows") or ()] if deciding["name"] != "retaught" else []
    facts["causes"] = list(cause_classes(rule, rows, retaught=deciding["name"] == "retaught"))
    later = _later_facts(observed)
    facts.update(later)
    # An empty list here is a finding (nothing before it, nothing after it held), not a missing value.
    kept = {name: later[name] for name in ("also_held", "did_not_hold") if name in later}
    facts = _compact(facts) | {"not_holding": facts["not_holding"], **kept}
    return replace(record, facts=facts)


def _later_facts(observed: Mapping[str, Any]) -> dict[str, Any]:
    """The branches after the deciding one, as a writer ending the check read them (``observed["later"]``):
    ``also_held`` and ``did_not_hold`` by name, each one's ids capped with their overflow, and ``decided_alone``:
    true when every later branch was read and none held, false when one held, ``unknown`` when none held but a read
    failed (``later_failed``) or they were not read at all (``later_branches: not_read``, under a write lock)."""

    later = observed.get("later")
    if later is None:
        return {"later_branches": "not_read", "decided_alone": UNKNOWN_ALONE}
    later = [dict(branch) for branch in later]
    failed = [str(name) for name in observed.get("later_failed") or ()]
    out: dict[str, Any] = {"also_held": [branch["name"] for branch in later if branch.get("holds")],
                           "did_not_hold": [branch["name"] for branch in later if not branch.get("holds")],
                           "later_branches": "failed" if failed else "read"}
    for branch in later:
        _ids_fact(out, str(branch["name"]), (row[0] for row in branch.get("rows") or ()), count=branch.get("count"))
        if branch["name"] == "topic" and branch.get("total") is not None:
            out["topic_total"] = _number(round(float(branch["total"]), 6))
    if failed:
        out["later_failed"] = failed
    out["decided_alone"] = False if out["also_held"] else (UNKNOWN_ALONE if failed else True)
    return out


def publication_end(*, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, claimed_turn: Any,
                    latest_turn: Any, displayed_after_claim: bool | None, at: Any,
                    algorithm_version: Any = None, error: BaseException | None = None) -> DecisionRecord:
    """A claimed check the serving build never published because its lesson's journal moved after the screen the
    claim recorded: the turn claimed, the latest turn then, and whether a displayed turn followed the claim
    (``lesson_reply`` when one did; ``journal_advanced`` when only bookkeeping did, or when it could not be read)."""

    facts = _check_facts(lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id)
    facts.update(_compact({"at": _code(at), "claimed_turn": _number(claimed_turn),
                           "latest_turn": _number(latest_turn)}))
    if displayed_after_claim is not None:
        facts["displayed_after_claim"] = bool(displayed_after_claim)
    facts["causes"] = [LESSON_REPLY if displayed_after_claim else JOURNAL_ADVANCED]
    record = DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item", subject_id=provenance.ref(item_id),
        decided_by=SERVING_BUILD, rule=LESSON_WENT_ON, facts=facts, detail_table="lesson_delayed_checks",
        versions=_versions(algorithm_version))
    return _failed(record, error) if error is not None else record


def inputs_comparison(current: Mapping[str, Any] | None, passing: Mapping[str, Any] | None) -> str:
    """How a refusing screen's input fingerprint compares with its latest passing screen's: the same digest of the
    same version means only the lesson's text differed between them; anything else (no passing screen, one from
    before fingerprints, another version or source, a different digest) cannot separate the lesson from the inputs."""

    current, passing = dict(current or {}), dict(passing or {})
    if not current.get("digest") or not passing.get("digest") or current.get("version") != passing.get("version"):
        return INPUTS_UNKNOWN
    return INPUTS_SAME if current["digest"] == passing["digest"] else INPUTS_DIFFERENT


def screen_end(*, writer: str, gate: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any,
               receipt: Mapping[str, Any] | None, turn_read: Any, last_passing_turn: Any = None,
               last_passing_inputs: Mapping[str, Any] | None = None, algorithm_version: Any = None,
               error: BaseException | None = None) -> DecisionRecord:
    """A generated check refused by its screen (at serve: ``exposed``; at the close: ``missing``): the gate, the
    lesson turn the screen read, at serve the turn of its latest passing screen before it, the fingerprint of the
    non-transcript inputs it compared (the receipt's ``inputs``: candidate, lineage, comparator, passage and probe
    material, and where they came from) and how it compares with the latest passing screen's, and the receipt's
    numbers and codes, never its objects. ``error``: a read the record needs failed; the record names the gate and
    says so. Its instant is the end event's (the writer fills ``at``)."""

    receipt = dict(receipt or {})
    comparator = dict(receipt.get("comparator") or {})
    reveal = dict(receipt.get("reveal") or {})
    independence = dict(receipt.get("independence") or {})
    inputs = dict(receipt.get("inputs") or {})
    facts = _check_facts(lesson_id=lesson_id, node_id=node_id, learning_object_id=learning_object_id)
    facts.update(_compact({
        "turn_read": _number(turn_read), "last_passing_turn": _number(last_passing_turn),
        "screen_version": _code(receipt.get("version")), "question_overlap": _number(receipt.get("question_overlap")),
        "threshold": _number(receipt.get("threshold")), "lineage_n": len(receipt.get("lineage") or ()) or None,
        "check_overlap": _number(comparator.get("question_overlap")),
        "solution_gives_answer": comparator.get("solution_gives_answer") or None,
        "reveal_overlap": _number(reveal.get("overlap")), "reveal_leaks": reveal.get("leaks") or None,
        "key_measurable": independence.get("key_measurable"),
        "shared_objects_n": len(independence.get("shared_objects") or ()) or None,
        "inputs": _compact({key: _code(value) for key, value in inputs.items()}),
        "last_passing_inputs": _compact({key: _code(value) for key, value in (last_passing_inputs or {}).items()}),
    }))
    facts["inputs_comparison"] = inputs_comparison(inputs, last_passing_inputs)
    facts["causes"] = list(cause_classes(gate, screen=receipt))
    record = DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item", subject_id=provenance.ref(item_id), decided_by=writer,
        rule=_code(gate) or "unspecified", facts=facts, detail_table="lesson_delayed_checks",
        versions=_versions(algorithm_version))
    return _failed(record, error) if error is not None else record


def _get(decision: Any, name: str) -> Any:
    if isinstance(decision, Mapping):
        return decision.get(name)
    return getattr(decision, name, None)


def eligibility_facts(decision: Any, *, ids_kept: int, count_overflow: bool = False) -> dict[str, Any]:
    """The facts of a planned cold check the serve could not take cold (``serve_eligibility.EligibilityDecision`` or
    its ``record()``), as the daily plan's record keeps them: verdict, request, holds, total, rows and tasks.
    ``count_overflow``: also say how many ids each capped list left out (the plan's record never did)."""

    retimes = _get(decision, "retimes") or ()
    withdrawals = _get(decision, "withdrawals") or ()
    retimes = dict(retimes.items() if isinstance(retimes, Mapping) else retimes)
    withdrawals = dict(withdrawals.items() if isinstance(withdrawals, Mapping) else withdrawals)
    out = _compact({
        "verdict": _code(_get(decision, "verdict")),
        "request": _code(_get(decision, "request")),
        "until": _code(_get(decision, "until")),
        "window_until": _code(_get(decision, "window_until")),
        "reveal_total": _number(_get(decision, "reveal_total")),
        "primed": bool(_get(decision, "primed") or False),
        "task_withdrawals": sorted({code for code in (_code(value) for value in withdrawals.values()) if code}),
    })
    for name, values in (("reveal_events", _get(decision, "reveal_event_ids")), ("tasks", _get(decision, "task_ids")),
                         ("retimed", retimes)):
        kept, overflow = capped([value for value in (values or ()) if value is not None], limit=ids_kept)
        if kept:
            out[name] = kept
        if count_overflow and overflow:
            out[f"{name}_overflow"] = overflow
    return out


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
    """A certification probe the cold lane withdrew (its task expires), from this task's own reason and evidence.
    The eligibility decision it acted on is kept as context, in the serve-eligibility record's shape with overflow
    counts (``decision``: the whole decision, which can concern other tasks on the item). Only a withdrawal for an
    answer shown counts the decision's rows as its evidence (``reveal_events``, its causes): that decision withdraws
    every open cold task on the item for the same standing exposure, so its rows are each task's. A withdrawal for
    practice since the check was set has no rows of its own; whatever rows the decision names belong to the tasks it
    held, and are kept as ``context_reveal_events``."""

    decision = dict(decision or {})
    facts = {f"decision_{key}": value
             for key, value in eligibility_facts(decision, ids_kept=provenance.MAX_ALTERNATIVES,
                                                 count_overflow=True).items()}
    own = reason == COLD_CHECK_ANSWER_SHOWN
    _ids_fact(facts, "reveal_events" if own else "context_reveal_events", reveal_event_ids)
    facts.update(_compact({"at": _code(decision.get("at")), "task": provenance.ref(task_id),
                           "task_kind": _code(task_kind)}))
    kinds = dict(kinds or {})
    rows = [kinds.get(str(row_id), (None, None)) for row_id in reveal_event_ids[:provenance.MAX_ALTERNATIVES]] \
        if own else []
    facts["causes"] = list(cause_classes(reason, rows))
    record = DecisionRecord(
        kind=KIND, status="withdrawn", subject_kind="item",
        subject_id=provenance.ref(item_id or decision.get("practice_item_id")),
        decided_by=CERTIFICATION_WITHDRAWAL, rule=_code(reason) or "unspecified", facts=facts,
        detail_table="followup_tasks", detail_id=provenance.ref(task_id))
    return _failed(record, error) if error is not None else record


# -- writing ---------------------------------------------------------------------------------------------------------


def write(repository: Any, record: DecisionRecord | None) -> str | None:
    """Write ``record`` through ``repository``, in a savepoint of the caller's transaction when one is open; its id,
    or None. Never raises (the module docstring says what a savepoint does and does not isolate)."""

    if record is None:
        return None
    return provenance.write_through(repository, record)


def quietly(build: Any, fallback: Any = None) -> Any:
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


def record_quietly(repository: Any, build: Any, fallback: Any = None) -> str | None:
    """The whole optional recording of an end: ``build()`` (or ``fallback(error)``) and its write, one call that
    never raises, so not even building the arguments can fail the end."""

    return quietly(lambda: write(repository, quietly(build, fallback)))


__all__ = [
    "BRANCHES", "CERTIFICATION_WITHDRAWAL", "COLD_CHECK_ANSWER_SHOWN", "DOOR", "FEEDBACK_DISPLAY", "HELP",
    "INPUTS_DIFFERENT", "INPUTS_SAME", "INPUTS_UNKNOWN", "JOURNAL_ADVANCED", "KIND", "LESSON_REPLY", "LINEAGE",
    "OWN_CHECK", "PRACTISED", "READER_PASSAGE", "REPAIR", "RE_TEACHING", "SCREEN_AT_CLOSE", "SCREEN_AT_SERVE",
    "SCREEN_LIMIT", "SERVING_BUILD", "TUTOR_ANSWER", "UNCLASSIFIED", "UNKNOWN_ALONE", "WORKER", "WRITERS", "capped", "cause_classes",
    "certification_withdrawal", "eligibility_facts", "event_row", "exposure_end", "inputs_comparison",
    "publication_end", "quietly", "record_quietly", "row_class", "row_kinds", "screen_end", "serve_eligibility",
    "write",
]
