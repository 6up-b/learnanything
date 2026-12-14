"""Lesson replies the learner had not opened: the answers they made count as practice, and the checks on your own they
ended before any answer. Two counters for ``learnloop teacher report``, per month, read from stored facts alone.

Read-only, and nothing decides by them. Neither counter rebuilds history: a reply counts as exposure from the moment it
is committed, and which rows a decision summed, what was known of the reveal verdicts and when it was taken are facts
of that moment, recorded then or not at all.

* **Attempts** (deduplicated by attempt): what the attempt's own transaction recorded on its debug payload when submit's
  rule, or its generated delayed check's exposure, primed it (``attempts.lesson_priming``): decided by unopened lesson
  replies (with the lessons named), primed for other reasons, or unknown. A primed attempt with no such record is primed
  by help or by the learner's choice when no rule could have primed it, and cannot be attributed (from before the
  record began) when one did.
* **Checks on your own ended before any answer** (deduplicated by follow-up task, or by generated check: lesson, node,
  purpose): each end by what its writer stored. A repair cold retry withdrawn at serve keeps its reason and the rows the
  decision counted on its outcome; a lesson's generated check and a certification probe keep a ``check_end`` decision
  record (``attempts.check_end_records``) naming the rule's branch that decided, the rows it counted, whether another
  branch also held, how a screen's inputs compare with its last pass, or what followed a claim. Attribution asks of
  those ids and instants which rows were lesson replies not opened then (``db.lesson_replies``), and whether the end
  still follows without them. An end with no record (before recording began, or a failed write) cannot be attributed
  and is counted as such.

"Ended by such a reply" means the cause that decided was lesson replies not opened, and nothing else decided it: the
record says no other branch held, or, for the cold lane, before any answer nothing else can withdraw a check. Every
other outcome is shown as its own class with its count, never folded into yes or no: decided by them while another
branch also held (whether through the same replies or not), decided by them with whether it was alone unknown, and
each reason the stored facts cannot answer.

The two counters can include the same check (ended early, then answered and primed), so they are shown side by side
and never summed.

Cost: one ordered read each of the primed attempts, the end events, the end records, the withdrawn cold retries and
the checks' starts; the named rows by id, a statement per record-sized chunk; each lesson's turns and foreground
intervals once (the intervals folded so that "opened through" at any instant is a binary search); one indexed
attempt lookup per ended check. Nothing grows with attempts times rows.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from learnloop import serve_eligibility as SE
from learnloop.attempts import check_end_records as CE
from learnloop.attempts import lesson_priming as LP
from learnloop.db import lesson_replies as LR
from learnloop.provenance import MAX_ALTERNATIVES

# -- the stored facts' shared reads (the check-end record's read-only SQL, run by the report as written there) --------

#: The records of what ended a check, each with its month (the decision's instant) and its evidence class. The same
#: text opens every query in ``docs/reviews/lessons-ls6a-followup-check-ends.md``; a test holds the two together.
ENDS_CTE = """WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')"""

#: A generated check's ends that are not an answer's: every ``exposed`` but the one an answer recorded, and every
#: ``missing`` a screen decided. The same condition counts the ends without a record in the stage record's last query.
GENERATED_ENDS = """(e.event = 'exposed' AND COALESCE(json_extract(e.detail_json, '$.at'), '') != 'answer')
   OR (e.event = 'missing'
       AND e.reason IN ('restates_lesson', 'same_as_lesson_check', 'answer_shown', 'screen_uncertain'))"""

EVIDENCE_CLASSES = ("complete", "ids_overflowed", "unknown:pruned", "unknown:errored", "unknown:missing")

# -- counter A: the live doors ----------------------------------------------------------------------------------------
#
# ``evidence_origin`` is ``human`` at every door a learner answers through (the sidecar's practice, workbench, pads,
# inline checks and queue; teach-back; the CLI and the TUI), but also at writers that are not live answers, which
# ``attempt_type`` and ``entry_surface`` name: an exam's sitting and its seeding, an imported observation, a re-rung
# request recorded as a self-report. A lesson's own checks and probes (``lesson_check``, ``lesson_probe``), the
# simulators and the default ``unknown`` (a caller that names no origin) are not a learner's own practice either.
LIVE_ORIGIN = "human"
NOT_LIVE_ATTEMPT_TYPES = ("exam_attempt", "exam_evidence", "self_report")
NOT_LIVE_SURFACES = ("exam", "exam_seeding", "observation", "desktop_rung_variant")

ATTEMPT_CLASSES = ("decided", "not_decided", "help_or_choice", "unknown", "before_record", "not_live")

# -- counter B: the classes of an ended check -------------------------------------------------------------------------
BY_REPLY = "by_reply"
#: Decided by unopened replies; another branch of the rule held too, but only through those same replies.
BY_REPLY_OTHERS_SAME = "by_reply_others_same"
#: Decided by unopened replies; another branch held without them, so it would have ended anyway.
BY_REPLY_NOT_ALONE = "by_reply_not_alone"
BY_REPLY_ALONE_UNKNOWN = "by_reply_alone_unknown"
NOT_BY_REPLY = "not_by_reply"
#: The lesson's journal moved after a claim with nothing displayed after it: no reply at all.
JOURNAL_ADVANCED = "journal_advanced"
SCREEN_SAME_UNOPENED = "screen_same_unopened"
SCREEN_SAME_OPENED = "screen_same_opened"
SCREEN_SAME_UNKNOWN = "screen_same_unknown"
SCREEN_DIFFERENT = "screen_different"
SCREEN_UNKNOWN = "screen_unknown"
UNKNOWN = "unknown"
NO_RECORD = "no_record"
ANSWERED_FIRST = "answered_first"
SAME_SECOND = "same_second"
AT_ANSWER = "at_answer"
CHECK_CLASSES = (BY_REPLY, BY_REPLY_OTHERS_SAME, BY_REPLY_NOT_ALONE, BY_REPLY_ALONE_UNKNOWN, NOT_BY_REPLY,
                 JOURNAL_ADVANCED, SCREEN_SAME_UNOPENED, SCREEN_SAME_OPENED, SCREEN_SAME_UNKNOWN, SCREEN_DIFFERENT,
                 SCREEN_UNKNOWN, UNKNOWN, NO_RECORD, ANSWERED_FIRST, SAME_SECOND, AT_ANSWER)

#: Why the stored facts cannot say whether unopened replies decided an end.
NOT_JUDGED = "not_judged"            # a lesson among the rows does not record its screen's intervals
STAND_IN = "stand_in"                # a reveal verdict stood in for a row whose own stamp and lesson decide
IDS_OVERFLOWED = "ids_overflowed"    # the record kept only the count of some of the rows
UNREADABLE = "unreadable"            # a named row is gone, or the record lacks what the question needs
NOT_REPRODUCED = "not_reproduced"    # the named rows no longer give the decision they gave
PRUNED, ERRORED, MISSING = "pruned", "errored", "missing"
UNKNOWN_REASONS = (NOT_JUDGED, STAND_IN, IDS_OVERFLOWED, UNREADABLE, NOT_REPRODUCED, PRUNED, ERRORED, MISSING)

_REVEAL_BRANCHES = ("own_item", "topic", "after_close")
_SCREEN_WRITERS = (CE.SCREEN_AT_SERVE, CE.SCREEN_AT_CLOSE)
_EXPOSURE_WRITERS = (CE.WORKER, CE.DOOR, CE.SERVING_BUILD)


# =====================================================================================================================
# "Opened through" for many instants: each lesson's intervals read once
# =====================================================================================================================


class Openings:
    """Each lesson's :class:`LR.Opening` at any instant, from its foreground intervals read once.

    ``LR.opened_through`` is the latest end, cut at the instant's boundary, over the intervals that started within the
    instant; over intervals sorted by start, that is the running maximum of their ends up to the last one started
    within it. Both the boundary ("started within") and the cut are asked of ``LR.opened_through`` itself, so the
    definition (instants, a whole second covering its second) stays in one place: the last interval started within is
    found by a binary search whose probe is that read on one interval, and the answer is that read on one interval
    spanning the first start to the running maximum."""

    def __init__(self, judged: Mapping[str, bool], intervals: Mapping[str, Iterable[tuple[Any, Any]]],
                 cost: Counter | None = None) -> None:
        self._judged = dict(judged)
        self._starts: dict[str, list[str]] = {}
        self._reach: dict[str, list[str]] = {}
        for lesson, rows in intervals.items():
            parsed = []
            for started, ended in rows:
                if cost is not None:
                    cost["intervals"] += 1
                start, end = LR.instant(started), LR.instant(ended)
                if start is not None and end is not None:
                    parsed.append((start, str(started), end, str(ended)))
            parsed.sort(key=lambda row: row[0])
            reach, latest = [], None
            for _start, _started, end, ended in parsed:
                if latest is None or end > latest[0]:
                    latest = (end, ended)
                reach.append(latest[1])
            self._starts[lesson] = [row[1] for row in parsed]
            self._reach[lesson] = reach

    def judged(self, lesson: str) -> bool:
        return self._judged.get(lesson, False)

    def at(self, lesson: str, instant: Any) -> LR.Opening:
        if not self.judged(lesson):
            return LR.NOT_JUDGED
        starts = self._starts.get(lesson, [])

        def within(index: int) -> bool:
            return LR.opened_through([{"started_at": starts[index], "ended_at": starts[index], "foreground": 1}],
                                     instant) is not None

        low, high = 0, len(starts)
        while low < high:
            middle = (low + high) // 2
            if within(middle):
                low = middle + 1
            else:
                high = middle
        if low == 0:
            return LR.Opening(judged=True)
        return LR.Opening(judged=True, opened_through=LR.opened_through(
            [{"started_at": starts[0], "ended_at": self._reach[lesson][low - 1], "foreground": 1}], instant))

    def for_rows(self, rows: Iterable[Any], instant: Any) -> dict[str, LR.Opening]:
        return {lesson: self.at(lesson, instant) for lesson in LP.lessons_in(rows)}


# =====================================================================================================================
# Counter A: attempts
# =====================================================================================================================


def live_door(origin: Any, attempt_type: Any, surface: Any) -> bool:
    """Whether an attempt was written by a door a learner answers through (see the codes above)."""

    return origin == LIVE_ORIGIN and attempt_type not in NOT_LIVE_ATTEMPT_TYPES and surface not in NOT_LIVE_SURFACES


def attempt_class(payload: Mapping[str, Any] | None, *, exposed_at_answer: bool) -> tuple[str, tuple[str, ...]]:
    """One primed live attempt's class and, when decided, the lessons named (pure).

    Recorded routes: both must say ``decided`` (an answer primed by both needs both); either ``not_decided`` primes it
    without the unopened replies whatever the other says; otherwise ``unknown``. With no route recorded: a door total
    (``auto_primed_reveal_total``) or a delayed exposure recorded by this answer means a rule primed it before the
    record began (or, for the delayed route, the learner primed it first: the stored facts don't say which), so it
    cannot be attributed; with neither, no rule primed it, so the learner's own priming or help did. A missing payload
    cannot be attributed either."""

    if payload is None:
        return "before_record", ()
    routes = [key for key in (LP.DOOR_KEY, LP.DELAYED_KEY) if key in payload]
    if routes:
        facts = [LP.PrimingFact.from_payload(payload.get(key)) for key in routes]
        if any(fact is not None and fact.outcome == LP.NOT_DECIDED for fact in facts):
            return "not_decided", ()
        if any(fact is None or fact.outcome != LP.DECIDED for fact in facts):
            return "unknown", ()
        return "decided", tuple(sorted({lesson for fact in facts if fact is not None for lesson in fact.lessons}))
    if isinstance(payload.get("auto_primed_reveal_total"), (int, float)) or exposed_at_answer:
        return "before_record", ()
    return "help_or_choice", ()


# =====================================================================================================================
# Counter B: the pure classification of one end
# =====================================================================================================================


@dataclass(frozen=True)
class Rows:
    """The rows and checks the records name, read by id: ledger rows, verdict stand-ins (``(display kind, basis)``),
    other lessons' checks (``(lesson, created_at)``)."""

    ledger: Mapping[str, SE.RevealRow] = field(default_factory=dict)
    verdicts: Mapping[str, tuple[Any, Any]] = field(default_factory=dict)
    checks: Mapping[str, tuple[str, str]] = field(default_factory=dict)


HOLDS, GONE = "holds", "gone"


def _first_reason(reasons: Iterable[str]) -> str:
    found = set(reasons)
    return next(reason for reason in UNKNOWN_REASONS if reason in found)


def branch_without_unopened(name: str, ids: Sequence[str], overflow: int, rows: Rows, openings: Openings,
                            at: Any) -> tuple[str, frozenset[str]]:
    """Whether a branch of the delayed checks' exposure rule that held still holds without the lesson rows (or, for
    re-teaching, other lessons' checks) not opened as of ``at``: ``holds``, ``gone`` (with the ids removed), or the
    reason it cannot be said. A row that stays (not a lesson's, opened, or a stand-in for something else) is enough
    for a branch that holds on any row; the topic's sum is asked of ``serve_eligibility.answer_shown`` over the rows
    that stay. Unread rows (a stand-in for a lesson's row, a lesson not judged, ids only counted) leave it unknown
    unless what stays already holds: removing more could only lower it."""

    problems: list[str] = [IDS_OVERFLOWED] if overflow else []
    if name == "retaught":
        stays = False
        removed = set()
        for check in ids:
            found = rows.checks.get(check)
            if found is None:
                problems.append(UNREADABLE)
                continue
            lesson, created = found
            opening = openings.at(lesson, at)
            if not opening.judged:
                problems.append(NOT_JUDGED)
            elif opening.unopened(created, at):
                removed.add(check)
            else:
                stays = True
        if stays:
            return HOLDS, frozenset()
        return (UNKNOWN + ":" + _first_reason(problems), frozenset()) if problems else (GONE, frozenset(removed))
    ledger = [rows.ledger[row_id] for row_id in ids if row_id in rows.ledger]
    found = LP.unopened_rows(ledger, openings.for_rows(ledger, at), at)
    stay = [row for row in ledger if row.id not in found.ids
            and not (LR.lesson_of(row.basis) and not openings.judged(LR.lesson_of(row.basis) or ""))]
    if found.unjudged:
        problems.append(NOT_JUDGED)
    other_stand_ins = False
    for row_id in ids:
        if row_id in rows.ledger:
            continue
        if row_id not in rows.verdicts:
            problems.append(UNREADABLE)
        elif LR.lesson_of(rows.verdicts[row_id][1]) is not None or name == "topic":
            problems.append(STAND_IN)
        else:
            other_stand_ins = True
    if name == "topic":
        holds = SE.answer_shown(stay).reaches(SE.AUTO_PRIME_REVEAL_THRESHOLD)
    else:
        holds = bool(stay) or other_stand_ins
    if holds:
        return HOLDS, frozenset()
    return (UNKNOWN + ":" + _first_reason(problems), frozenset()) if problems else (GONE, found.ids)


def exposure_class(facts: Mapping[str, Any], rows: Rows, openings: Openings) -> str:
    """An end the worker, a door or the serving build recorded (pure): the deciding branch without the unopened rows,
    then whether it decided alone (the record's ``decided_alone``; when false, each branch that also held asked the same
    question, so a branch held only through the same replies is told from one that held without them)."""

    at = facts.get("at")
    deciding = facts.get("deciding_branch")
    if not at or deciding not in (*_REVEAL_BRANCHES, "retaught"):
        return f"{UNKNOWN}:{UNREADABLE}"

    def ask(name: str) -> str:
        return branch_without_unopened(name, [str(v) for v in facts.get(name) or ()],
                                       int(facts.get(f"{name}_overflow") or 0), rows, openings, at)[0]

    decided = ask(str(deciding))
    if decided == HOLDS:
        return NOT_BY_REPLY
    if decided != GONE:
        return decided
    alone = facts.get("decided_alone")
    if alone is True:
        return BY_REPLY
    if alone is not False:
        return BY_REPLY_ALONE_UNKNOWN
    others = [ask(str(name)) for name in facts.get("also_held") or ()]
    if any(other == HOLDS for other in others):
        return BY_REPLY_NOT_ALONE
    if others and all(other == GONE for other in others):
        return BY_REPLY_OTHERS_SAME
    return BY_REPLY_ALONE_UNKNOWN


@dataclass(frozen=True)
class Turns:
    """A lesson's turns, by seq: ``(seq, display, created_at)``."""

    rows: Sequence[tuple[int, bool, str]] = ()

    def between(self, after: Any, through: Any) -> list[tuple[int, bool, str]]:
        low = int(after) if isinstance(after, (int, float)) else None
        high = int(through) if isinstance(through, (int, float)) else None
        return [row for row in self.rows if (low is None or row[0] > low) and (high is None or row[0] <= high)]


def _displays_unopened(turns: list[tuple[int, bool, str]], opening: LR.Opening, at: Any) -> str | None:
    """``unopened`` when every display among ``turns`` was saved after the lesson was last opened as of ``at``,
    ``opened`` when one was not, ``None`` when there is no display, ``not_judged`` when nothing can be said."""

    displays = [row for row in turns if row[1]]
    if not displays:
        return None
    if not opening.judged:
        return NOT_JUDGED
    return "unopened" if all(opening.unopened(row[2], at) for row in displays) else "opened"


def publication_class(facts: Mapping[str, Any], turns: Turns, opening: LR.Opening, at: Any) -> str:
    """A claimed check never published because its lesson's journal moved (pure). Any turn moves it, so a reply decided
    it alone only when every turn after the claim was a display not opened; bookkeeping turns beside it would have
    ended it anyway."""

    causes = list(facts.get("causes") or ())
    if causes == [CE.JOURNAL_ADVANCED]:
        return JOURNAL_ADVANCED
    claimed, latest = facts.get("claimed_turn"), facts.get("latest_turn")
    if causes != [CE.LESSON_REPLY] or claimed is None or latest is None:
        return f"{UNKNOWN}:{UNREADABLE}"
    after = turns.between(claimed, latest)
    seen = _displays_unopened(after, opening, at)
    if seen is None:
        return f"{UNKNOWN}:{UNREADABLE}"
    if seen == NOT_JUDGED:
        return f"{UNKNOWN}:{NOT_JUDGED}"
    if seen == "opened":
        return NOT_BY_REPLY
    return BY_REPLY if all(row[1] for row in after) else BY_REPLY_NOT_ALONE


def screen_class(facts: Mapping[str, Any], turns: Turns, opening: LR.Opening, at: Any) -> str:
    """A question its screen refused (pure). ``same`` inputs as the latest pass mean only the lesson's text differed;
    whether that text, since the last pass, was opened is then asked of its displays. Never "ended by such a reply":
    the screen's refusal is not monotone in the lesson's text, and nothing records whether the new text alone did it."""

    comparison = facts.get("inputs_comparison")
    if comparison == CE.INPUTS_DIFFERENT:
        return SCREEN_DIFFERENT
    if comparison != CE.INPUTS_SAME:
        return SCREEN_UNKNOWN
    seen = _displays_unopened(turns.between(facts.get("last_passing_turn"), facts.get("turn_read")), opening, at)
    return {"unopened": SCREEN_SAME_UNOPENED, "opened": SCREEN_SAME_OPENED}.get(str(seen), SCREEN_SAME_UNKNOWN)


def standing(item: str, at: str, rows: Sequence[SE.RevealRow]) -> bool:
    """The cold lane's withdrawal for an answer shown: submit's exposure primes the item and no lapse of time clears it."""

    exposure = SE.submit_exposure(SE.EligibilityInputs(practice_item_id=item, learning_object_id=None, at=at,
                                                       reveals=tuple(rows)))
    return exposure.primed_by_ledger and exposure.lapses_at is None


def cold_lane_class(item: str | None, at: Any, ids: Sequence[str], overflow: int, rows: Rows,
                    openings: Openings) -> str:
    """A repair cold retry or a certification probe withdrawn because its answer was shown (pure): the decision's rows
    again, as submit's exposure reads them at the decision's instant, without the lesson rows not opened then. Before
    any answer nothing else withdraws such a check (practice since it was set needs an answer; every other hold
    defers it), so decided by those rows is decided alone."""

    if not item or not at:
        return f"{UNKNOWN}:{UNREADABLE}"
    if overflow:
        return f"{UNKNOWN}:{IDS_OVERFLOWED}"
    if any(row_id not in rows.ledger for row_id in ids):
        return f"{UNKNOWN}:{STAND_IN}" if any(row_id in rows.verdicts for row_id in ids) else f"{UNKNOWN}:{UNREADABLE}"
    ledger = [rows.ledger[row_id] for row_id in ids]
    if not standing(item, str(at), ledger):
        return f"{UNKNOWN}:{NOT_REPRODUCED}"
    found = LP.unopened_rows(ledger, openings.for_rows(ledger, at), at)
    if found.ids and not standing(item, str(at), [row for row in ledger if row.id not in found.ids]):
        return BY_REPLY
    return f"{UNKNOWN}:{NOT_JUDGED}" if found.unjudged else NOT_BY_REPLY


def _second(stamp: Any) -> str | None:
    moment = LR.instant(stamp)
    return None if moment is None else moment.strftime("%Y-%m-%dT%H:%M:%S")


def before_any_attempt(first_attempt: str | None, end: Any) -> str | None:
    """``None`` when no attempt came on the check's item between its start and its end; ``answered_first`` when one
    did; ``same_second`` when the first came in the end's own second (which came first cannot be told). ``first_attempt``:
    the second of the earliest attempt after the start, up to the end's second."""

    if first_attempt is None:
        return None
    return SAME_SECOND if first_attempt == _second(end) else ANSWERED_FIRST


# =====================================================================================================================
# The shell: one pass of reads
# =====================================================================================================================


@dataclass
class End:
    """One ended check, before attribution."""

    key: tuple[str, ...]
    month: str
    kind: str                      # generated | cold_retry | certification
    at: Any                        # the end's instant (the decision's, where stored)
    item: str | None = None
    start: str | None = None
    lesson: str | None = None
    record: Mapping[str, Any] | None = None     # writer, rule, facts, evidence
    preset: str | None = None      # a class the end's own row already decides
    ids: tuple[str, ...] = ()
    overflow: int = 0


def _loads(text: Any) -> dict[str, Any]:
    try:
        value = json.loads(text) if text else {}
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _chunks(values: Iterable[str]) -> Iterable[list[str]]:
    # A record keeps at most this many ids per list, so one record's list is one statement.
    ordered = sorted(set(values))
    for start in range(0, len(ordered), MAX_ALTERNATIVES):
        yield ordered[start:start + MAX_ALTERNATIVES]


def _by_ids(connection: Any, sql: str, ids: Iterable[str], cost: Counter) -> list[Any]:
    out: list[Any] = []
    for chunk in _chunks(ids):
        rows = connection.execute(sql.format(marks=", ".join("?" for _ in chunk)), chunk).fetchall()
        cost["rows_by_id"] += len(rows)
        out.extend(rows)
    return out


def _attempts(connection: Any, exposed_at_answer: set[str], cost: Counter) -> dict[str, dict[str, Any]]:
    months: dict[str, dict[str, Any]] = {}
    rows = connection.execute(
        "SELECT a.id, substr(a.created_at, 1, 7), a.evidence_origin, a.attempt_type, a.entry_surface, p.payload_json "
        "FROM practice_attempts AS a LEFT JOIN attempt_debug_payloads AS p ON p.attempt_id = a.id "
        "WHERE a.primed = 1 ORDER BY a.created_at, a.id").fetchall()
    seen: set[str] = set()
    for attempt_id, month, origin, attempt_type, surface, payload_json in rows:
        cost["attempts"] += 1
        if attempt_id in seen:
            continue
        seen.add(attempt_id)
        entry = months.setdefault(str(month), {"counts": Counter(), "lessons": set()})
        if not live_door(origin, attempt_type, surface):
            entry["counts"]["not_live"] += 1
            continue
        payload = None if payload_json is None else _loads(payload_json)
        name, lessons = attempt_class(payload, exposed_at_answer=str(attempt_id) in exposed_at_answer)
        entry["counts"][name] += 1
        entry["lessons"] |= set(lessons)
    return months


def _ends(connection: Any, cost: Counter) -> tuple[list[End], Counter, list[Mapping[str, Any]]]:
    """Every ended check as its writer stored it, the answers' own ends per month, and the certification records."""

    starts: dict[tuple[str, str, str], dict[str, str]] = {}
    for lesson, node, purpose, event, created in connection.execute(
            "SELECT lesson_id, node_id, purpose, event, created_at FROM lesson_delayed_checks "
            "WHERE event IN ('committed', 'ready')"):
        cost["events"] += 1
        starts.setdefault((str(lesson), str(node), str(purpose)), {})[str(event)] = str(created)
    records: dict[str, dict[str, Any]] = {}
    certifications: list[Mapping[str, Any]] = []
    for record_id, writer, rule, facts_json, evidence, detail_table, detail_id, created in connection.execute(
            f"{ENDS_CTE}\nSELECT ends.id, ends.writer, ends.rule, ends.facts_json, ends.evidence, d.detail_table, "
            "d.detail_id, d.created_at FROM ends JOIN decision_records AS d ON d.id = ends.id "
            "ORDER BY d.created_at, d.id"):
        cost["records"] += 1
        record = {"id": record_id, "writer": writer, "rule": rule, "facts": _loads(facts_json), "evidence": evidence,
                  "created_at": created, "detail_id": detail_id}
        if detail_table == "lesson_delayed_checks":
            records.setdefault(str(detail_id), record)
        elif writer == CE.CERTIFICATION_WITHDRAWAL:
            certifications.append(record)
    ends: list[End] = []
    for event_id, lesson, node, purpose, _event, _reason, item, created in connection.execute(
            "SELECT e.id, e.lesson_id, e.node_id, e.purpose, e.event, e.reason, e.item_id, e.created_at "
            f"FROM lesson_delayed_checks AS e WHERE {GENERATED_ENDS} ORDER BY e.created_at, e.id"):
        cost["events"] += 1
        key = (str(lesson), str(node), str(purpose))
        found = starts.get(key, {})
        record = records.get(str(event_id))
        at = (record or {}).get("facts", {}).get("at") or created
        ends.append(End(key=("check", *key), month=str(created)[:7], kind="generated", at=at,
                        item=str(item) if item else None, start=found.get("ready") or found.get("committed"),
                        lesson=str(lesson), record=record, preset=None if record else NO_RECORD))
    answered: Counter = Counter()
    for (month,) in connection.execute(
            "SELECT substr(created_at, 1, 7) FROM lesson_delayed_checks "
            "WHERE event = 'exposed' AND json_extract(detail_json, '$.at') = 'answer'"):
        cost["events"] += 1
        answered[str(month)] += 1
    return ends, answered, certifications


def _cold_retries(connection: Any, cost: Counter) -> list[End]:
    from learnloop.diagnosis.remediation import WITHDRAWN_COLD_RETRY_OUTCOME

    ends: list[End] = []
    for task_id, created, detail_json, task_created, selected in connection.execute(
            "SELECT o.followup_task_id, o.created_at, o.detail_json, t.created_at, t.selected_item_id "
            "FROM causal_cold_outcomes AS o LEFT JOIN followup_tasks AS t ON t.id = o.followup_task_id "
            "WHERE o.outcome = ? AND o.followup_task_id IS NOT NULL "
            "AND json_extract(o.detail_json, '$.stage') IN ('serve', 'submit') ORDER BY o.created_at, o.id",
            (WITHDRAWN_COLD_RETRY_OUTCOME,)):
        cost["outcomes"] += 1
        detail = _loads(detail_json)
        decision = detail.get("eligibility") if isinstance(detail.get("eligibility"), dict) else {}
        preset = None
        if detail.get("stage") == "submit":
            preset = AT_ANSWER
        elif detail.get("reason") == SE.COLD_CHECK_PRACTISED_SINCE_SCHEDULED:
            preset = ANSWERED_FIRST
        elif detail.get("reason") != SE.COLD_CHECK_ANSWER_SHOWN:
            preset = f"{UNKNOWN}:{UNREADABLE}"
        ends.append(End(key=("task", str(task_id)), month=str(created)[:7], kind="cold_retry",
                        at=decision.get("at") or created, item=decision.get("practice_item_id") or selected,
                        start=task_created, preset=preset,
                        ids=tuple(str(value) for value in detail.get("reveal_event_ids") or ())))
    return ends


def _certifications(connection: Any, records: list[Mapping[str, Any]], cost: Counter) -> list[End]:
    facts_of = [(record, record["facts"]) for record in records]
    tasks = {str(row[0]): (row[1], row[2]) for row in _by_ids(
        connection, "SELECT id, created_at, selected_item_id FROM followup_tasks WHERE id IN ({marks})",
        [str(facts["task"]) for _record, facts in facts_of if facts.get("task")], cost)}
    ends: list[End] = []
    for record, facts in facts_of:
        task = str(facts.get("task") or record["detail_id"] or record["id"])
        created, item = tasks.get(task, (None, None))
        at = facts.get("at") or record["created_at"]
        preset = None
        if record["rule"] == SE.COLD_CHECK_PRACTISED_SINCE_SCHEDULED:
            preset = ANSWERED_FIRST
        elif record["rule"] != SE.COLD_CHECK_ANSWER_SHOWN:
            preset = f"{UNKNOWN}:{UNREADABLE}"
        ends.append(End(key=("task", task), month=str(at)[:7], kind="certification", at=at, item=item,
                        start=created, record=record, preset=preset,
                        ids=tuple(str(value) for value in facts.get("reveal_events") or ()),
                        overflow=int(facts.get("reveal_events_overflow") or 0)))
    return ends


def _first_attempt(connection: Any, end: End, cost: Counter) -> str | None:
    start, until = _second(end.start), _second(end.at)
    if not end.item or start is None or until is None:
        return None
    row = connection.execute(
        "SELECT MIN(substr(created_at, 1, 19)) FROM practice_attempts WHERE practice_item_id = ? "
        "AND substr(created_at, 1, 19) > ? AND substr(created_at, 1, 19) <= ?", (end.item, start, until)).fetchone()
    cost["attempt_lookups"] += 1
    return None if row is None or row[0] is None else str(row[0])


def _named(end: End) -> tuple[set[str], set[str]]:
    """The reveal ids and other lessons' check ids an end's attribution reads."""

    if end.kind != "generated":
        return set(end.ids), set()
    facts = (end.record or {}).get("facts") or {}
    if (end.record or {}).get("writer") not in _EXPOSURE_WRITERS:
        return set(), set()
    reveals = {str(v) for name in _REVEAL_BRANCHES for v in facts.get(name) or ()}
    return reveals, {str(v) for v in facts.get("retaught") or ()}


def _rows(connection: Any, reveal_ids: set[str], check_ids: set[str], cost: Counter) -> Rows:
    ledger = {str(row["id"]): SE.RevealRow.from_row(dict(row)) for row in _by_ids(
        connection, "SELECT id, practice_item_id, learning_object_id, source_kind, basis, amount, created_at, "
        "attempt_id, question_event_id FROM reveal_events WHERE id IN ({marks})", reveal_ids, cost)}
    verdicts = {str(row[0]): (row[1], row[2]) for row in _by_ids(
        connection, "SELECT id, display_kind, basis FROM reveal_verdicts WHERE id IN ({marks})",
        reveal_ids - set(ledger), cost)}
    checks = {str(row[0]): (str(row[1]), str(row[2])) for row in _by_ids(
        connection, "SELECT id, lesson_id, created_at FROM lesson_checks WHERE id IN ({marks})", check_ids, cost)}
    return Rows(ledger=ledger, verdicts=verdicts, checks=checks)


def _openings(connection: Any, lessons: set[str], cost: Counter) -> Openings:
    # Whether a lesson is judged does not depend on the instant: no instant is asked, so no opening is read for one.
    judged = {lesson: opening.judged for lesson, opening in LR.opening(connection, lessons, None).items()}
    intervals: dict[str, list[tuple[Any, Any]]] = {}
    for lesson in sorted(lesson for lesson, yes in judged.items() if yes):
        intervals[lesson] = [tuple(row) for row in connection.execute(
            "SELECT started_at, ended_at FROM lesson_activity_intervals WHERE lesson_id = ? AND foreground = 1",
            (lesson,))]
    return Openings(judged, intervals, cost)


def _turns(connection: Any, lessons: set[str], cost: Counter) -> dict[str, Turns]:
    out: dict[str, Turns] = {}
    for lesson in sorted(lessons):
        rows = []
        for seq, action, validation, created in connection.execute(
                "SELECT seq, action, validation, created_at FROM lesson_turns WHERE lesson_id = ? ORDER BY seq",
                (lesson,)):
            cost["turns"] += 1
            rows.append((int(seq), LR.is_display({"action": action, "validation": validation}), str(created)))
        out[lesson] = Turns(tuple(rows))
    return out


def _lessons_named(rows: Rows) -> set[str]:
    return {lesson for row in rows.ledger.values() if (lesson := LR.lesson_of(row.basis))} | {
        lesson for lesson, _created in rows.checks.values()}


def classify(end: End, *, first_attempt: str | None, rows: Rows, openings: Openings,
             turns: Mapping[str, Turns]) -> str:
    """An end's class (pure): what its own row decides; then "before any answer"; then its record."""

    if end.preset in (AT_ANSWER, ANSWERED_FIRST):
        return end.preset
    answered = before_any_attempt(first_attempt, end.at)
    if answered is not None:
        return answered
    if end.preset is not None:
        return end.preset
    record = end.record or {}
    evidence = str(record.get("evidence") or "")
    if evidence.startswith("unknown:"):
        return f"{UNKNOWN}:{evidence.split(':', 1)[1]}"
    if end.kind == "cold_retry" or end.kind == "certification":
        return cold_lane_class(end.item, end.at, end.ids, end.overflow, rows, openings)
    facts, writer = record.get("facts") or {}, record.get("writer")
    lesson_turns = turns.get(end.lesson or "", Turns())
    opening = openings.at(end.lesson or "", end.at)
    if writer in _SCREEN_WRITERS:
        return screen_class(facts, lesson_turns, opening, end.at)
    if writer == CE.SERVING_BUILD and record.get("rule") == CE.LESSON_WENT_ON:
        return publication_class(facts, lesson_turns, opening, end.at)
    if writer in _EXPOSURE_WRITERS:
        return exposure_class(facts, rows, openings)
    return f"{UNKNOWN}:{UNREADABLE}"


def _check_months(connection: Any, cost: Counter) -> dict[str, dict[str, Any]]:
    generated, answered, certification_records = _ends(connection, cost)
    candidates = [*generated, *_cold_retries(connection, cost), *_certifications(connection, certification_records,
                                                                                 cost)]
    ends: dict[tuple[str, ...], End] = {}
    for end in candidates:
        ends.setdefault(end.key, end)
    reveal_ids: set[str] = set()
    check_ids: set[str] = set()
    for end in ends.values():
        reveals, checks = _named(end)
        reveal_ids |= reveals
        check_ids |= checks
    rows = _rows(connection, reveal_ids, check_ids, cost)
    turn_lessons = {end.lesson for end in ends.values() if end.lesson and end.record
                    and end.record.get("writer") in (*_SCREEN_WRITERS, CE.SERVING_BUILD)}
    openings = _openings(connection, _lessons_named(rows) | turn_lessons, cost)
    turns = _turns(connection, turn_lessons, cost)
    months: dict[str, dict[str, Any]] = {}
    for end in ends.values():
        entry = months.setdefault(end.month, {"counts": Counter(), "unknown": Counter(), "evidence": Counter()})
        if end.record is not None:
            entry["evidence"][str(end.record.get("evidence"))] += 1
        first = None if end.preset in (AT_ANSWER, ANSWERED_FIRST) else _first_attempt(connection, end, cost)
        name = classify(end, first_attempt=first, rows=rows, openings=openings, turns=turns)
        if name.startswith(UNKNOWN + ":"):
            entry["counts"][UNKNOWN] += 1
            entry["unknown"][name.split(":", 1)[1]] += 1
        else:
            entry["counts"][name] += 1
    for month, count in answered.items():
        months.setdefault(month, {"counts": Counter(), "unknown": Counter(), "evidence": Counter()})["counts"][
            AT_ANSWER] += count
    return months


# =====================================================================================================================
# The report
# =====================================================================================================================

#: What "not opened" can and cannot show, said once beneath the months.
LIMITS = (
    "\"Not opened\" means the lesson screen was not in the foreground, with input, after the reply was saved. It does "
    "not show whether the reply was read or even loaded: a reply read in a finished lesson's review, on a device whose "
    "activity doesn't reach this library, or just before LearnLoop closed counts as not opened, and one left on screen "
    "unread counts as opened. A clock change during a session can misplace intervals. Lessons opened while the episode "
    "log was off are not judged. Checks ended before their ends were recorded cannot be attributed. No acceptable rate "
    "has been set."
)

_UNKNOWN_WORDS = {NOT_JUDGED: "a lesson not judged", STAND_IN: "a verdict stood in for a row",
                  IDS_OVERFLOWED: "some rows only counted", UNREADABLE: "a row or fact not readable",
                  NOT_REPRODUCED: "the rows no longer give the decision", PRUNED: "the record pruned",
                  ERRORED: "a read failed when it was recorded", MISSING: "no deciding evidence recorded"}


def _attempt_words(month: str, entry: Mapping[str, Any]) -> str:
    c = entry["counts"]
    lessons = ", ".join(entry["lessons"]) or "none"
    return (f"lesson replies not opened, {month}: attempts: {c['decided']} counted as practice because of lesson "
            f"replies not opened before them (lessons: {lessons}), {c['not_decided']} primed for other reasons, "
            f"{c['help_or_choice']} primed by help or by choice, {c['unknown']} unknown, {c['before_record']} from "
            f"before this was recorded; {c['not_live']} primed outside your own practice (exams, imports, "
            "self-reports, a lesson's own checks, simulations) are not counted.")


def _check_words(entry: Mapping[str, Any]) -> str:
    c, unknown, evidence = entry["counts"], entry["unknown"], entry["evidence"]
    reasons = ", ".join(f"{_UNKNOWN_WORDS[reason]} {unknown[reason]}" for reason in UNKNOWN_REASONS if unknown[reason])
    return (f"Checks on your own ended before an answer: {c[BY_REPLY]} by such a reply alone, "
            f"{c[BY_REPLY_OTHERS_SAME]} by such a reply that another of the rule's tests also caught (through the same "
            f"replies), {c[BY_REPLY_NOT_ALONE]} by such a reply beside another cause that would have ended it, "
            f"{c[BY_REPLY_ALONE_UNKNOWN]} by such a reply where whether it was alone is unknown, "
            f"{c[JOURNAL_ADVANCED]} by the lesson going on with nothing shown, {c[NOT_BY_REPLY]} by something else, "
            f"{c[UNKNOWN]} unknown" + (f" ({reasons})" if reasons else "") + "; "
            f"questions their screen refused: {c[SCREEN_SAME_UNOPENED]} where only the lesson's text had changed since "
            f"the last pass and none of it was opened, {c[SCREEN_SAME_OPENED]} where some of it was opened, "
            f"{c[SCREEN_SAME_UNKNOWN]} where that can't be said, {c[SCREEN_DIFFERENT]} where other inputs had changed "
            f"too, {c[SCREEN_UNKNOWN]} that can't be compared with a pass; {c[NO_RECORD]} cannot be attributed (no "
            "record of what ended them: from before this was recorded, or the record failed); "
            f"{c[ANSWERED_FIRST]} answered first and {c[SAME_SECOND]} answered in the same second as the end "
            f"(unknown) are not counted; {c[AT_ANSWER]} ended at an answer are counted with the attempts; "
            "certification checks that expired without a record are not counted. Records: "
            f"{evidence['complete']} complete, {evidence['ids_overflowed']} with some rows only counted, "
            f"{evidence['unknown:pruned']} pruned, {evidence['unknown:errored']} with a failed read, "
            f"{evidence['unknown:missing']} with no deciding evidence. The two lists can include the same check and "
            "its later answer: don't add them.")


def report(repository: Any, *, cost: Counter | None = None) -> dict[str, Any]:
    """Both counters per month, and their lines. ``cost``: filled with the rows each fold visited (for the cost test;
    nothing reads it otherwise)."""

    cost = Counter() if cost is None else cost
    with repository.connection() as connection:
        exposed_at_answer = {str(row[0]) for row in connection.execute(
            "SELECT json_extract(detail_json, '$.attempt_id') FROM lesson_delayed_checks "
            "WHERE event = 'exposed' AND json_extract(detail_json, '$.at') = 'answer' "
            "AND json_extract(detail_json, '$.attempt_id') IS NOT NULL")}
        cost["events"] += len(exposed_at_answer)
        attempts = _attempts(connection, exposed_at_answer, cost)
        checks = _check_months(connection, cost)
    empty_attempts = {"counts": Counter(), "lessons": set()}
    empty_checks = {"counts": Counter(), "unknown": Counter(), "evidence": Counter()}
    months: dict[str, Any] = {}
    lines: list[str] = []
    for month in sorted(set(attempts) | set(checks)):
        a, b = attempts.get(month, empty_attempts), checks.get(month, empty_checks)
        a = {"counts": a["counts"], "lessons": sorted(a["lessons"])}
        months[month] = {
            "attempts": {**{name: a["counts"].get(name, 0) for name in ATTEMPT_CLASSES}, "lessons": a["lessons"]},
            "checks": {**{name: b["counts"].get(name, 0) for name in CHECK_CLASSES},
                       "unknown_by_reason": {reason: b["unknown"].get(reason, 0) for reason in UNKNOWN_REASONS},
                       "records_by_evidence": {name: b["evidence"].get(name, 0) for name in EVIDENCE_CLASSES}},
        }
        lines.append(_attempt_words(month, a) + " " + _check_words(b))
    if lines:
        lines.append(LIMITS)
    return {"months": months, "lines": lines}


__all__ = [
    "ATTEMPT_CLASSES", "CHECK_CLASSES", "ENDS_CTE", "EVIDENCE_CLASSES", "End", "GENERATED_ENDS", "LIMITS",
    "Openings", "Rows", "Turns", "UNKNOWN_REASONS", "attempt_class", "before_any_attempt", "branch_without_unopened",
    "classify", "cold_lane_class", "exposure_class", "live_door", "publication_class", "report", "screen_class",
    "standing",
]
