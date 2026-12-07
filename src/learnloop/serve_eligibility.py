"""One serve/administration eligibility decision (the "one eligibility decision"
stage, ``docs/reviews/serve-eligibility-decision.md``).

Before this module every serve path asked its own question about the reveal
ledger, and they disagreed. Submit's auto-prime counts a non-routine reveal
(a tutor answer, a repair display, a guided redo, a source re-read) from the
item's last attempt, with no lapse; the scheduler's cold deferral counted the
same kinds only from the cold task's creation, for one cold delay. So a cold
retry created after an old tutor answer was served as the cold check, the
learner wrote an answer, and submit refused it as primed; the task stayed due
and every serve walked into the same refusal until it expired.

Now one pure function, :func:`decide`, answers for every path:

* **submit** (``attempts._resolve_attempt_target``; the CLI asks it before it
  prompts): is this draft admissible, and is it primed;
* **a cold check's serve** (the queue's cold lane, the daily plan's pool,
  reconcile and serve, the pick, the session serve, ``open_queue_item``, the
  TUI's open, the CLI's attempt);
* **a probe or placement presentation** (the probe commit, the TUI's probe,
  the causal offer, a precommitted block);
* **a quick-check offer** (the placement quick check's candidates);
* **a learner's "Check once"** (daily-loop DL2: a ``test_me_later``
  commitment's check on your own, selected and served by
  ``scheduling.intent``; DL2 Codex review F3).

Submit's rule is persisted meaning (it decides whether an attempt counts as
cold), so it is kept exactly (:func:`submit_exposure` and its SQL twin
:func:`total_shown` agree row for row; any primed draft is refused a
cold check, an auto-primed one included) and serving agrees with it: an item
submit would prime is never served as a measurement. When the exposure lapses
by time alone (only routine displays, ``reveal_coverage``) the cold check is
deferred until it does. When it does not (a non-routine reveal since the last
attempt, which only an attempt absorbs), the item can never give its open cold
checks a cold reading: unpractised, submit primes it; practised, the coldness
receipt reads that attempt as a hard exposure of the cold item and its surface
as administered. So the item is served as ordinary practice, honestly
labelled, and those checks are withdrawn now with their typed disposition
(Codex review F2, F3), never re-timed into a check that cannot be cold. The
same holds for a cold check whose item was attempted after the check was
scheduled. Never left due to walk into a refusal or to expire.

The successor ``mvp-0.27``; every path asks it (its kill switch went once
every vault was past the tag).

Functional core, imperative shell: :func:`decide` and the helpers above it
are pure (inputs in, a :class:`EligibilityDecision` record out, with a reason
code); :func:`gather` reads the inputs from a repository and :func:`retime`
applies a decision's re-times. Dependency free apart from
``learnloop.reveal_coverage`` (stdlib only), so attempts, scheduling,
diagnosis, the daily plan and the adapters can all import it; ``repository``
is duck-typed (a ``Repository``), never imported.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import sqlite3
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any

from learnloop.reveal_coverage import (
    ROUTINE_DISPLAY_COVERAGE,
    is_routine_display,
    routine_coverage_sql,
    routine_covered_from,
    routine_display_sql,
    routine_released_at,
    routine_row_covers,
)

logger = logging.getLogger(__name__)

# -- the policy constants (one definition; ``attempts`` re-exports them) ---------------------

#: Summed exposure at or above which submit records an attempt as primed
#: (``attempts.AUTO_PRIME_REVEAL_THRESHOLD``, the reasoning is there).
AUTO_PRIME_REVEAL_THRESHOLD = 0.35

#: The delayed follow-up lanes whose claim is an UNASSISTED attempt
#: (``attempts.COLD_FOLLOWUP_TASK_KINDS``).
COLD_FOLLOWUP_TASK_KINDS: frozenset[str] = frozenset({"cold_retry", "certification_cold_probe"})

#: Reveal kinds written only after the attempt they link
#: (``reveal_ledger.POST_ATTEMPT_REVEAL_KINDS``).
POST_ATTEMPT_REVEAL_KINDS: tuple[str, ...] = ("answer_display",)

#: The cold retrieval delay (``diagnosis.remediation.COLD_RETRIEVAL_DELAY``,
#: pinned equal by a test; not imported, so this module stays a leaf).
COLD_RETRIEVAL_DELAY = timedelta(days=1)

#: When a hold's release cannot be read (an unreadable stamp): held, never
#: lifting on its own clock (fail closed; ``scheduler.COLD_CHECK_HOLD_UNKNOWN_RELEASE``).
UNKNOWN_RELEASE = "9999-12-31T23:59:59Z"

# -- what is asked, and the verdicts ------------------------------------------------------------

#: Submit: is this draft admissible (and is it primed)?
SUBMIT = "submit"
#: Serve the item's open cold follow-up (cold_retry, certification_cold_probe).
COLD_CHECK = "cold_check"
#: Commit (or serve) a probe or placement presentation of the item.
PROBE = "probe"
#: Offer the item in the placement quick check.
QUICK_CHECK = "quick_check"
#: Serve the item as a learner's own "Check once" (daily-loop DL2, a
#: ``test_me_later`` commitment, not a follow-up task): a check on your own
#: is a measurement of the item alone, so it asks what a cold check asks.
CHECK_ONCE = "check_once"

REQUESTS = (SUBMIT, COLD_CHECK, PROBE, QUICK_CHECK, CHECK_ONCE)

SERVE = "serve"
SERVE_AS_ORDINARY = "serve_as_ordinary"
DEFER_UNTIL = "defer_until"
REFUSE = "refuse"

# -- reason codes (the decision record's ``reason``) -------------------------------------------

#: Nothing holds the request back: serve it as asked (at submit: admissible).
ELIGIBLE = "eligible"
#: A cold check was asked for, but no open cold task selects the item.
NO_COLD_CHECK = "no_cold_check"
#: A routine display covers the item or its learning object (or primes it at
#: submit): time alone clears it (``reveal_coverage``). Unchanged code.
COLD_CHECK_ROUTINE_DISPLAY = "cold_check_routine_display"
#: A non-routine reveal on the item or its learning object since the task was
#: created, within one cold delay (the scheduler's own deferral).
COLD_CHECK_REVEALED_SINCE_SCHEDULED = "cold_check_revealed_since_scheduled"
#: Submit would prime the item and no lapse of time clears it (a non-routine
#: reveal since the item's last attempt): its open cold checks can never be
#: taken cold on it, so the item is served as ordinary practice and they are
#: withdrawn (Codex review F2).
COLD_CHECK_ANSWER_SHOWN = "cold_check_answer_shown"
#: The item was attempted after its cold check was scheduled, and that attempt
#: did not answer it: the coldness receipt reads the attempt as a hard
#: exposure of the cold item, so the check is withdrawn and the item served as
#: ordinary practice (Codex review F3).
COLD_CHECK_PRACTISED_SINCE_SCHEDULED = "cold_check_practised_since_scheduled"
#: Submit: a cold check declared primed. Decisions logged before Reader CA2's
#: one help rule also gave it to a cold check answered with hints.
COLD_CHECK_ASSISTED = "cold_check_assisted"
#: Submit: a cold check whose answer the ledger says was shown (primed).
COLD_CHECK_PRIMED = "cold_check_primed"
#: Submit: a cold check answered with a draft submit auto-primed earlier (the
#: answer was still shown when its grading began), though the ledger no longer
#: primes it now: refused like any primed draft (Codex review F1).
COLD_CHECK_AUTO_PRIMED = "cold_check_auto_primed"
#: Submit (Reader CA2's one help rule): help was taken on a cold follow-up, so
#: the attempt is practice with help (admitted, never the cold measurement: the
#: decision claims no task, and the next serve withdraws it as practised since
#: scheduled).
COLD_CHECK_HELP_TAKEN = "cold_check_help_taken"
#: A probe or placement presentation of an item whose answer was shown
#: (``probe_presentations.PROBE_ITEM_ANSWER_SHOWN``, unchanged code).
PROBE_ITEM_ANSWER_SHOWN = "probe_item_answer_shown"
#: A quick-check offer of an item submit would prime.
QUICK_CHECK_ANSWER_SHOWN = "quick_check_answer_shown"
#: A "Check once" whose item submit would prime and no lapse of time clears
#: (a non-routine reveal since its last attempt): it can only be practice now
#: (DL2 Codex review F3). Time-bounded exposure defers the check instead
#: (``COLD_CHECK_ROUTINE_DISPLAY`` / ``COLD_CHECK_REVEALED_SINCE_SCHEDULED``).
CHECK_ONCE_ANSWER_SHOWN = "check_once_answer_shown"

#: The refusal submit has always raised for a cold check (tests match on it).
COLD_CHECK_REFUSAL = "a cold retry must be unassisted and unprimed"


# -- the disclosures attributable to one attempt (orchestrator ruling R2) ------------------------

#: The basis a plain self-grade's disclosure rows start with
#: (``reveal_ledger.SELF_GRADE_DISCLOSURE_BASIS``).
SELF_GRADE_DISCLOSURE_BASIS = "self_grade_disclosure"

#: The disclosure identity's encoding version (round 5, F1-2): a basis
#: ``self_grade_disclosure:v2:`` followed by canonical JSON with exactly the
#: fields ``v``, ``submission``, ``trace`` and ``display``. Rows in any other
#: shape (the round-3 and round-4 colon-joined ones, a hash-less settle row)
#: are legacy: they count like every routine display and exempt nothing.
DISCLOSURE_IDENTITY_VERSION = 2
DISCLOSURE_PREFIX = f"{SELF_GRADE_DISCLOSURE_BASIS}:v{DISCLOSURE_IDENTITY_VERSION}:"


def trace_hash(learner_answer_md: str | None) -> str:
    """The identity of a learner's whole trace (the answer and the volunteered
    line, as ``trace_evidence.compose_learner_trace`` composes them)."""

    return hashlib.sha256((learner_answer_md or "").encode("utf-8")).hexdigest()[:32]


def disclosure_identity(row: Mapping[str, Any]) -> dict[str, Any] | None:
    """The structured identity a disclosure row carries, or None for any row
    that is not a well-formed current-version disclosure (legacy rows too)."""

    basis = row.get("basis")
    if row.get("source_kind") != "answer_display" or not isinstance(basis, str) or not basis.startswith(DISCLOSURE_PREFIX):
        return None
    try:
        identity = json.loads(basis[len(DISCLOSURE_PREFIX):], object_pairs_hook=_unique_fields)
    except ValueError:
        return None
    if (
        not isinstance(identity, dict)
        or set(identity) != {"v", "submission", "trace", "display"}
        # The integer 2 exactly: not 2.0, not a boolean (round 6).
        or type(identity["v"]) is not int
        or identity["v"] != DISCLOSURE_IDENTITY_VERSION
        or not isinstance(identity["submission"], str)
        or not isinstance(identity["trace"], str)
        or not (identity["display"] is None or isinstance(identity["display"], str))
    ):
        return None
    return identity


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject a JSON object that names a field twice (``json.loads`` would keep
    the last value, round 6): such an identity is malformed."""

    identity: dict[str, Any] = {}
    for key, value in pairs:
        if key in identity:
            raise ValueError(f"duplicate identity field {key!r}")
        identity[key] = value
    return identity


def is_own_disclosure(row: Mapping[str, Any], submission_id: str | None, learner_answer_md: str | None) -> bool:
    """Is ``row`` the disclosure of exactly this submission: the same retry key
    AND the hash of exactly this trace, each compared for equality (round 5,
    F1-2)? The key alone never exempts (a changed trace under the same key was
    written with the key in view), nor does the trace alone (the same words in
    another draft came after it); a legacy row never does, nor a submission
    with no trace at all (not even the empty one's hash matches it)."""

    if not submission_id or learner_answer_md is None:
        return False
    identity = disclosure_identity(row)
    return (
        identity is not None
        and identity["submission"] == submission_id
        and identity["trace"] == trace_hash(learner_answer_md)
    )


def attributable_disclosure_ids(
    rows: Iterable[Mapping[str, Any]],
    *,
    practice_item_id: str,
    submission_id: str | None,
    learner_answer_md: str | None,
) -> frozenset[str]:
    """THE disclosures attributable to one submission: the plain self-grade
    disclosure rows (``answer_display``) on the item itself whose identity is
    exactly this submission's retry key and trace (:func:`is_own_disclosure`).

    The one exemption every reader grants a submission's own self-grade (the
    key was shown only after the trace was frozen, so it was not seen before
    the answer): submit's exposure total and auto-prime (:func:`gather`), a
    "Check once" read at that attempt (:func:`check_once_at_attempt`), and a
    serve's cold-check hold, which names the draft the serve would submit
    (``scheduler.cold_check_decision``, the deferral's ``deadline_check``) so
    that serve and submit judge one display alike; in each it is exempt from
    the exposure and from the learning object's hold alike. A disclosure of
    another item, of another draft or trace, a legacy row, or any other
    display is never attributable (orchestrator ruling R2)."""

    if not submission_id:
        return frozenset()
    return frozenset(
        str(row.get("id") or "")
        for row in rows
        if is_attributable(row, practice_item_id=practice_item_id, submission_id=submission_id,
                           learner_answer_md=learner_answer_md)
    )


def is_attributable(row: Mapping[str, Any], *, practice_item_id: str, submission_id: str | None,
                    learner_answer_md: str | None) -> bool:
    """One row of :func:`attributable_disclosure_ids`: a plain self-grade disclosure (``answer_display``) on the item
    itself, carrying exactly this submission's retry key and trace."""

    return (
        bool(submission_id)
        and str(row.get("practice_item_id") or "") == practice_item_id
        and row.get("source_kind") == "answer_display"
        and is_own_disclosure(row, submission_id, learner_answer_md)
    )


@dataclass(frozen=True)
class ServingDraft:
    """The draft a serve in one session would submit, when a plain self-grade froze it and the session's current
    draft is still exactly that (``reveal_ledger.serving_draft`` reads it, once per batch): its item, retry key and
    whole trace. A serve names it so that its own disclosure is judged as submit judges it."""

    practice_item_id: str
    submission_id: str
    learner_answer_md: str


def draft_on(draft: ServingDraft | None, practice_item_id: str) -> tuple[str | None, str | None]:
    """``(retry key, trace)`` of ``draft`` when it is on ``practice_item_id``, else ``(None, None)`` (no exemption)."""

    if draft is None or draft.practice_item_id != practice_item_id:
        return None, None
    return draft.submission_id, draft.learner_answer_md


def attempt_submission(repository: Any, attempt_id: str | None, practice_item_id: str | None) -> tuple[str | None, str | None]:
    """``(retry key, trace)`` of the committed attempt ``attempt_id`` on this
    item: the identity its own disclosure rows must match exactly; ``(None,
    None)`` without an id, or for an attempt on another item (no exemption)."""

    if not attempt_id or not practice_item_id:
        return None, None
    attempt = repository.fetch_practice_attempt(attempt_id)
    if attempt is None or str(attempt.get("practice_item_id") or "") != practice_item_id:
        return None, None
    return str(attempt.get("submission_id") or "") or None, attempt.get("learner_answer_md")


# -- reveal verdicts: what the Decider's judgment of a display does to the read ----------------------------------------
#
# A display of help writes rows to the reveal ledger, each the word count's measure of how much of the answer key its
# text shares. The Decider's verdict on the same display (``reveal_verdicts``, one row per display and item) judges it
# against the question's rubric instead. How the two combine, from plain rows:
#
# * a display whose ``ok`` verdict the read may know (:class:`Knowledge`) is read from the verdict. Its own ledger rows
#   (the reply's ``tutor_answer`` row, and the chip and excerpt rows the judgment also saw) drop out, and when the
#   verdict says the help gave the answer away, or fully revealed at least one rubric criterion, one stand-in row takes
#   the display's place at the moment it was shown, with amount 0.0 (the verdict, not a number, says how much);
# * except a display whose shown text contains the item's key of twelve characters or more (the verdict's
#   ``key_stated``): it stays a reveal by its own rows whatever the verdict says; a shorter key is the verdict's;
# * a display with no verdict the read may know, or one the Decider gave no answer on (any other status), counts by
#   its rows exactly as before;
# * a criterion judged only partly revealed is kept on the verdict (it can be quoted) and moves nothing here.
#
# What a read may know is ordered by the verdicts' sequence, never by a clock: a live read knows every verdict, a read
# of a recorded decision (an attempt, replayed or judged as of itself) those at or below the watermark the decision
# recorded, a read below the tag none (and the verdicts' table is never read).
#
# The strict question ("was any part of the answer shown") is then answered by the rows that remain, stand-ins
# included; the sum question ("was the answer given") by the count's remaining rows summed against the reader's cutoff,
# or by the verdicts in the window (:func:`verdicts_given`).


def _column_or_none(row: Any, name: str) -> Any:
    return row.get(name) if isinstance(row, Mapping) else getattr(row, name, None)


#: The key (a mapping row) or attribute (a ``RevealRow``) that carries a verdict in a stream of ledger rows.
REVEAL_VERDICT_KEY = "reveal_verdict"
#: A verdict that judged its display; every other status is "no answer" and moves nothing.
VERDICT_OK = "ok"
#: The ledger kind a stand-in row takes (the judged displays are tutor replies).
VERDICT_STAND_IN_KIND = "tutor_answer"
#: A criterion's judgment that counts: fully revealed. ``partial`` and ``false`` move nothing.
CRITERION_REVEALED = "true"


@dataclass(frozen=True)
class Knowledge:
    """Which verdicts a read applies: none (``reads`` false: below the reveal adjudication's tag, where the verdicts'
    table is never read), every one (``watermark`` None: a live read), or those whose sequence is at or below a
    decision's recorded watermark. A clock is never a knowledge bound: the display window is the read's other bound."""

    reads: bool = False
    watermark: int | None = None

    def admits(self, seq: int) -> bool:
        return self.reads and (self.watermark is None or seq <= self.watermark)


#: Below the tag: the ledger alone.
NO_VERDICTS = Knowledge()
#: A live read: every stored verdict.
LIVE = Knowledge(reads=True)


def through(watermark: int | None) -> Knowledge:
    """The verdicts a recorded decision knew: those at or below its watermark (none for a decision with no watermark)."""

    return Knowledge(reads=True, watermark=int(watermark or 0))


@dataclass(frozen=True)
class RevealVerdict:
    """One ``ok`` verdict, as the read uses it."""

    id: str
    display_id: str
    practice_item_id: str
    seq: int
    gave_away: bool
    #: Every criterion the verdict judged, and those it judged fully revealed.
    criteria: tuple[str, ...] = ()
    revealed: tuple[str, ...] = ()
    #: The shown text states the item's key exactly: the display stays a reveal by its own rows.
    key_stated: bool = False

    @property
    def shows(self) -> bool:
        """Was any part of the answer shown, by this verdict."""

        return self.gave_away or bool(self.revealed)


def verdict_of(row: Any) -> RevealVerdict | None:
    """The verdict a stream row stands in for, or None for a ledger row."""

    value = row.get(REVEAL_VERDICT_KEY) if isinstance(row, Mapping) else getattr(row, "verdict", None)
    return value if isinstance(value, RevealVerdict) else None


def _criteria(raw: Any) -> list[Mapping[str, Any]]:
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return []
    return [entry for entry in value or () if isinstance(entry, Mapping)]


def verdict_from_stored(row: Mapping[str, Any]) -> RevealVerdict:
    """A stored ``reveal_verdicts`` row (``ok``) as the read uses it."""

    criteria = _criteria(row.get("criteria_json"))
    return RevealVerdict(
        id=str(row["id"]), display_id=str(row["display_id"]), practice_item_id=str(row["practice_item_id"]),
        seq=int(row["seq"]), gave_away=bool(row.get("gave_away_answer")), key_stated=bool(row.get("key_stated")),
        criteria=tuple(str(entry.get("criterion_id")) for entry in criteria),
        revealed=tuple(str(entry.get("criterion_id")) for entry in criteria
                       if entry.get("revealed") == CRITERION_REVEALED),
    )


def verdict_stream_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """A stored ``ok`` verdict as a row of the ledger's stream: the ledger's columns at the display's instant, amount
    0.0, carrying the verdict (:data:`REVEAL_VERDICT_KEY`). :func:`resolve_verdicts` decides whether it stands in for
    its display."""

    return {
        "id": str(row["id"]), "practice_item_id": str(row["practice_item_id"]),
        "learning_object_id": row.get("learning_object_id"), "remediation_episode_id": None,
        "source_kind": VERDICT_STAND_IN_KIND, "amount": 0.0, "basis": row.get("basis"),
        "question_event_id": str(row["display_id"]), "attempt_id": row.get("attempt_id"),
        "created_at": str(row["displayed_at"]), REVEAL_VERDICT_KEY: verdict_from_stored(row),
    }


def resolve_verdicts(rows: Iterable[Any], *, knowledge: Knowledge = LIVE) -> tuple[list[Any], tuple[Any, ...]]:
    """The stream as a read with ``knowledge`` sees it, and the rows of the verdicts it applies (whether or not they
    show anything, a key-stated one included), for a record of what decided.

    A stream without verdict rows comes back as it was, in its order (a vault with no verdict reads exactly as the
    ledger alone). Otherwise the applied verdicts' displays lose their ledger rows (unless the display stated the key),
    the verdicts that show stand in for them, and the rows are ordered by their instant (a stable sort: the ledger's
    own order kept among equals)."""

    rows = list(rows)
    marked = [(row, verdict) for row in rows if (verdict := verdict_of(row)) is not None]
    if not marked:
        return rows, ()
    applied = [(row, verdict) for row, verdict in marked if knowledge.admits(verdict.seq)]
    replacing = [(row, verdict) for row, verdict in applied if not verdict.key_stated]
    judged = {(verdict.display_id, verdict.practice_item_id) for _row, verdict in replacing}
    kept = [row for row in rows if verdict_of(row) is None and (
        str(_column_or_none(row, "question_event_id") or ""),
        str(_column_or_none(row, "practice_item_id") or "")) not in judged]
    kept.extend(row for row, verdict in replacing if verdict.shows)
    kept.sort(key=lambda row: str(_column_or_none(row, "created_at") or ""))
    return kept, tuple(row for row, _verdict in applied)


def verdicts_given(rows: Iterable[Any]) -> bool:
    """Was the answer given, by the verdicts among ``rows`` (the rows a reader counts): on some item, one display gave
    the answer away, or the criteria judged fully revealed across its displays cover a rubric judged there."""

    by_item: dict[str, list[RevealVerdict]] = {}
    for row in rows:
        verdict = verdict_of(row)
        if verdict is not None:
            by_item.setdefault(verdict.practice_item_id, []).append(verdict)
    for verdicts in by_item.values():
        if any(verdict.gave_away for verdict in verdicts):
            return True
        revealed = {criterion for verdict in verdicts for criterion in verdict.revealed}
        if any(verdict.criteria and set(verdict.criteria) <= revealed for verdict in verdicts):
            return True
    return False


# -- the SQL twin's source ------------------------------------------------------------------------------------------


def any_verdict_judged(connection: Any) -> bool:
    """Whether the database holds an ``ok`` verdict. Without one the SQL twin reads ``reveal_events`` itself, the
    same statement it always ran (so a vault with no verdict keeps its query plans and its row order)."""

    try:
        return bool(connection.execute("SELECT 1 FROM reveal_verdicts WHERE status = 'ok' LIMIT 1").fetchall())
    except sqlite3.OperationalError as exc:
        # A copy older than the verdicts' table has none; anything else is a real failure.
        if "no such table" in str(exc):
            return False
        raise


def verdict_ledger_source(watermark: int | None) -> tuple[str, list[Any]]:
    """``FROM`` text (and its parameters, which come before the ``WHERE``'s) that reads the ledger as
    :func:`resolve_verdicts` does with the verdicts at or below ``watermark`` (None: every one), under the ledger's
    own name and columns, so every window clause applies unchanged."""

    known = " AND v.seq <= ?" if watermark is not None else ""
    sql = (
        "(SELECT r.id, r.practice_item_id, r.learning_object_id, r.remediation_episode_id, r.source_kind, r.amount, "
        "r.basis, r.question_event_id, r.attempt_id, r.created_at FROM reveal_events r WHERE NOT EXISTS ("
        "SELECT 1 FROM reveal_verdicts v WHERE v.status = 'ok' AND v.key_stated = 0 "
        f"AND v.display_id = r.question_event_id AND v.practice_item_id = r.practice_item_id{known}) "
        "UNION ALL SELECT v.id, v.practice_item_id, v.learning_object_id, NULL, 'tutor_answer', 0.0, v.basis, "
        "v.display_id, v.attempt_id, v.displayed_at FROM reveal_verdicts v WHERE v.status = 'ok' AND v.key_stated = 0 "
        f"AND v.shows_any = 1{known}) AS reveal_events"
    )
    return sql, ([watermark, watermark] if watermark is not None else [])


def verdict_given_items(connection: Any, source: str, source_parameters: list[Any], where: str,
                        parameters: list[Any]) -> set[str]:
    """The items whose answer the verdicts in the window gave (:func:`verdicts_given`, per item), ``where`` being the
    reader's window over ``source`` (:func:`verdict_ledger_source`)."""

    rows = connection.execute(
        "SELECT id, display_id, practice_item_id, seq, gave_away_answer, criteria_json FROM reveal_verdicts "
        f"WHERE status = 'ok' AND id IN (SELECT id FROM {source}{where})", [*source_parameters, *parameters],
    ).fetchall()
    names = ("id", "display_id", "practice_item_id", "seq", "gave_away_answer", "criteria_json")
    verdicts = [verdict_from_stored(dict(zip(names, row, strict=True))) for row in rows]
    return {verdict.practice_item_id for verdict in verdicts
            if verdicts_given({REVEAL_VERDICT_KEY: other} for other in verdicts
                              if other.practice_item_id == verdict.practice_item_id)}


# -- inputs -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class RevealRow:
    """One ``reveal_events`` row (every column the decision reads)."""

    id: str
    practice_item_id: str
    learning_object_id: str | None
    source_kind: str
    basis: str | None
    amount: float
    created_at: str
    attempt_id: str | None = None
    #: The display the row was written for (a tutor reply's question event), which a verdict on it replaces.
    question_event_id: str | None = None
    #: Set on a verdict's stand-in row (:func:`verdict_stream_row`), never on a ledger row.
    verdict: RevealVerdict | None = None

    @property
    def routine(self) -> bool:
        return is_routine_display(self.source_kind, self.basis)

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> RevealRow:
        return cls(
            id=str(row.get("id") or ""),
            practice_item_id=str(row.get("practice_item_id") or ""),
            learning_object_id=(str(row["learning_object_id"]) if row.get("learning_object_id") else None),
            source_kind=str(row.get("source_kind") or ""),
            basis=row.get("basis") if isinstance(row.get("basis"), str) else None,
            amount=float(row.get("amount") or 0.0),
            created_at=str(row.get("created_at") or ""),
            attempt_id=(str(row["attempt_id"]) if row.get("attempt_id") else None),
            question_event_id=(str(row["question_event_id"]) if row.get("question_event_id") else None),
            verdict=verdict_of(row),
        )


# -- was this answer shown: the one read of the reveal ledger -------------------------------------


def _column(row: Any, name: str) -> Any:
    """A ledger row's column, from a :class:`RevealRow` or a row read as a mapping (readers keep the rows they read)."""

    return row.get(name) if isinstance(row, Mapping) else getattr(row, name)


@dataclass(frozen=True)
class AnswerShown:
    """What the reveal ledger says was shown of an answer, in one reader's scope and window.

    Every reader asks one of two questions of it:

    * :attr:`any_shown`, was any part of the answer shown: any row counts, whatever its amount (cold holds, a
      delayed check's own item, a production's independence, the coldness receipt, the "never revealed" filters);
    * :meth:`reaches`, was the answer given: the rows' summed amount at or above the reader's cutoff (priming at
      submit, the delayed-check picker, a delayed check's topic).

    ``rows`` are the rows that count, in the order they were read (every read here is oldest first); ``total`` is
    their correctly rounded sum (``math.fsum``: the order rows are read in never moves a total across a cutoff, and
    it equals SQLite's compensated ``SUM``).

    Where a verdict on a display is known (:func:`verdict_stream_row`), it answers for that display: ``rows``
    then hold its stand-in instead of the display's own rows when it shows anything, ``given`` says whether the
    window's verdicts gave the answer, and ``verdict_ids`` name every verdict applied in scope and window, whether it
    showed anything or not (what decided, for the records)."""

    rows: tuple[Any, ...] = ()
    total: float = 0.0
    given: bool = False
    verdict_ids: tuple[str, ...] = ()

    @property
    def any_shown(self) -> bool:
        return bool(self.rows)

    def reaches(self, cutoff: float) -> bool:
        return self.given or self.total >= cutoff


def answer_shown(
    reveals: Iterable[Any],
    *,
    practice_item_id: str | None = None,
    learning_object_id: str | None = None,
    since: str | None = None,
    until: str | None = None,
    rule: Callable[[Any], bool] | None = None,
    knowledge: Knowledge = LIVE,
) -> AnswerShown:
    """THE read of "was this answer shown", from ledger rows (:class:`RevealRow` or mappings).

    A row counts when it is in scope (on ``practice_item_id`` OR anywhere in ``learning_object_id``; with neither,
    every row), stamped inside ``(since, until]`` (each bound optional, the ledger's window convention: ``since`` is
    exclusive, ``until`` inclusive), and admitted by the reader's own ``rule`` (its exemptions, a routine display's
    coverage, a display linked to an attempt), which a reader whose window is not a plain interval passes in place of
    the bounds. The cutoff is the reader's, passed to :meth:`AnswerShown.reaches` from where it is defined.

    Verdict rows in ``reveals`` (:func:`verdict_stream_row`) are applied as ``knowledge`` admits them (by default
    every one given: the caller loaded what its read may know). ``until`` bounds the display window only, never what
    was known."""

    def in_scope(row: Any) -> bool:
        # Compared as stored, as SQL's ``=`` compares: a row read without a learning object matches no target.
        if practice_item_id is None and learning_object_id is None:
            return True
        return (practice_item_id is not None and _column(row, "practice_item_id") == practice_item_id) or (
            learning_object_id is not None and _column(row, "learning_object_id") == learning_object_id
        )

    def in_window(row: Any) -> bool:
        stamped = str(_column(row, "created_at") or "")
        return (since is None or stamped > since) and (until is None or stamped <= until)

    resolved, applied = resolve_verdicts(reveals, knowledge=knowledge)
    rows = tuple(row for row in resolved if in_scope(row) and in_window(row) and (rule is None or rule(row)))
    return AnswerShown(rows=rows, total=max(math.fsum(float(_column(row, "amount") or 0.0) for row in rows), 0.0),
                       given=verdicts_given(rows),
                       verdict_ids=tuple(str(_column(row, "id")) for row in applied
                                         if in_scope(row) and in_window(row)))


def repository_knowledge(repository: Any, *, attempt_id: str | None = None) -> Knowledge:
    """What a read through ``repository`` may know: none below the tag of the vault it works for, else every verdict
    (live), or, for a read as of ``attempt_id``, the verdicts that attempt recorded knowing (none when it recorded
    none). A repository that keeps no verdicts knows none."""

    read = getattr(repository, "reveal_knowledge", None)
    return NO_VERDICTS if read is None else read(attempt_id=attempt_id)


def verdict_rows(repository: Any, *, practice_item_id: str | None, learning_object_id: str | None = None,
                 knowledge: Knowledge) -> list[Any]:
    """The stored ``ok`` verdicts on the item or its learning object that ``knowledge`` admits, as rows of the ledger's
    stream (oldest first); none below the tag, where the verdicts' table is not read."""

    read = getattr(repository, "reveal_verdict_rows_for_target", None)
    if read is None or not knowledge.reads or (practice_item_id is None and learning_object_id is None):
        return []
    return list(read(practice_item_id=practice_item_id, learning_object_id=learning_object_id,
                     watermark=knowledge.watermark))


def read_answer_shown(
    repository: Any,
    *,
    practice_item_id: str | None,
    learning_object_id: str | None = None,
    since: str | None = None,
    until: str | None = None,
    rule: Callable[[Any], bool] | None = None,
    knowledge: Knowledge | None = None,
) -> AnswerShown:
    """:func:`answer_shown` over the rows the ledger holds on the item or its learning object in ``(since, until]``
    (``Repository.reveal_events_for_target``, oldest first; with neither target, nothing), for a reader that holds
    a repository rather than rows, with the verdicts ``knowledge`` admits (None: the repository's live knowledge).
    ``until`` bounds the display window only."""

    knowledge = repository_knowledge(repository) if knowledge is None else knowledge
    rows = repository.reveal_events_for_target(
        practice_item_id=practice_item_id, learning_object_id=learning_object_id, since=since, until=until,
    ) + verdict_rows(repository, practice_item_id=practice_item_id, learning_object_id=learning_object_id,
                     knowledge=knowledge)
    return answer_shown(rows, practice_item_id=practice_item_id, learning_object_id=learning_object_id, since=since,
                        until=until, rule=rule)


# The SQL twin: the same read for a reader that answers in SQL (a set of items, a sum per item, a correlated
# subquery). Each knob is one reader's window rule as it stood when that reader queried the ledger itself.


def answer_shown_where(
    *,
    items: Sequence[str] | None = None,
    basis: str | None = None,
    since: str | None = None,
    since_inclusive: bool = False,
    until: str | None = None,
    linked_attempt_id: str | None = None,
    linked_kinds: Sequence[str] = (),
    routine_from: str | None = None,
    routine_by_coverage_only: bool = False,
    bound: str | None = None,
    unlinked_kinds: Sequence[str] = (),
    exclude_ids: Sequence[str] = (),
) -> tuple[str, list[Any]]:
    """The ``WHERE`` clause (empty: every row) and its parameters of one reader's window over ``reveal_events``:

    * ``items``: rows on these items only; ``basis``: rows with exactly this basis;
    * ``since`` (exclusive, or inclusive with ``since_inclusive``) and ``until`` (inclusive): the time window;
      ``linked_attempt_id``/``linked_kinds``: rows of those kinds linked to that attempt count from ``since``
      inclusive (written after it, in its own second at the ledger's precision);
    * ``routine_from``: a routine full-answer display stamped at or after it counts whatever the time window
      (``reveal_coverage``); with ``routine_by_coverage_only`` a routine display counts by that coverage alone, never
      by the window (submit's rule);
    * ``bound``: no row stamped after it counts, routine or not (a historical writer's instant, Q33);
    * ``unlinked_kinds``: a row of those kinds linked to an attempt never counts (that attempt's own feedback);
    * ``exclude_ids``: rows the reader may not see."""

    clauses: list[str] = []
    parameters: list[Any] = []
    if items is not None:
        clauses.append(f"practice_item_id IN ({','.join('?' for _ in items)})")
        parameters.extend(items)
    if basis is not None:
        clauses.append("basis = ?")
        parameters.append(basis)
    if bound is not None:
        clauses.append("created_at <= ?")
        parameters.append(bound)
    time: list[str] = []
    time_parameters: list[Any] = []
    if since is not None:
        time.append("created_at >= ?" if since_inclusive else "created_at > ?")
        time_parameters.append(since)
    if until is not None:
        time.append("created_at <= ?")
        time_parameters.append(until)
    window = " AND ".join(time)
    if since is not None and linked_attempt_id is not None and linked_kinds:
        # ``until`` bounds the linked rows too: a display linked to the attempt but stamped after the window
        # is outside it, as every other row is.
        linked = (f"attempt_id = ? AND source_kind IN ({', '.join('?' for _ in linked_kinds)}) AND created_at >= ?"
                  + (" AND created_at <= ?" if until is not None else ""))
        window = f"(({window}) OR ({linked}))" if until is not None else f"({window} OR ({linked}))"
        time_parameters.extend([linked_attempt_id, *linked_kinds, since, *([until] if until is not None else [])])
    elif len(time) > 1:
        window = f"({window})"
    if routine_from is not None:
        covered, covered_parameters = routine_coverage_sql(routine_from)
        if routine_by_coverage_only:
            routine, routine_parameters = routine_display_sql()
            clauses.append(f"({covered} OR (NOT {routine}" + (f" AND {window}" if window else "") + "))")
            parameters.extend([*covered_parameters, *routine_parameters, *time_parameters])
        else:
            clauses.append(f"({window} OR {covered})" if window else covered)
            parameters.extend([*time_parameters, *covered_parameters])
    elif window:
        clauses.append(window)
        parameters.extend(time_parameters)
    if unlinked_kinds:
        clauses.append(f"(source_kind NOT IN ({','.join('?' for _ in unlinked_kinds)}) OR attempt_id IS NULL)")
        parameters.extend(unlinked_kinds)
    if exclude_ids:
        clauses.append(f"id NOT IN ({', '.join('?' for _ in exclude_ids)})")
        parameters.extend(exclude_ids)
    return " AND ".join(clauses), parameters


def _where(clause: str) -> str:
    return f" WHERE {clause}" if clause else ""


def _source(connection: Any, knowledge: Knowledge) -> tuple[str, list[Any]]:
    """What the twin reads ``FROM``: ``reveal_events`` itself below the tag, or while the database holds no ``ok``
    verdict (the same statement as ever), else the ledger with the verdicts ``knowledge`` admits applied
    (:func:`verdict_ledger_source`)."""

    if not knowledge.reads or not any_verdict_judged(connection):
        return "reveal_events", []
    return verdict_ledger_source(knowledge.watermark)


def items_shown(connection: Any, *, knowledge: Knowledge, cutoff: float | None = None, **window: Any) -> set[str]:
    """The items whose answer was shown in the window (:func:`answer_shown_where`): any row (``cutoff`` None), or
    rows summing to ``cutoff`` or more (SQLite's compensated ``SUM``, as :class:`AnswerShown` sums), or, by the
    verdicts in the window, the answer given (:attr:`AnswerShown.given`)."""

    clause, parameters = answer_shown_where(**window)
    source, source_parameters = _source(connection, knowledge)
    if cutoff is None:
        sql = f"SELECT DISTINCT practice_item_id FROM {source}" + _where(clause)
        return {str(row[0]) for row in connection.execute(sql, [*source_parameters, *parameters])}
    sql = (f"SELECT practice_item_id FROM {source}" + _where(clause)
           + " GROUP BY practice_item_id HAVING SUM(amount) >= ?")
    items = {str(row[0]) for row in connection.execute(sql, [*source_parameters, *parameters, cutoff])}
    if source != "reveal_events":
        items |= verdict_given_items(connection, source, source_parameters, _where(clause), parameters)
    return items


def shown_exists(connection: Any, *, knowledge: Knowledge, **window: Any) -> bool:
    """Whether any row counts in the window (:func:`answer_shown_where`): the first match answers, so the work does
    not grow with an item's history."""

    clause, parameters = answer_shown_where(**window)
    source, source_parameters = _source(connection, knowledge)
    return connection.execute(
        f"SELECT 1 FROM {source}" + _where(clause) + " LIMIT 1", [*source_parameters, *parameters],
    ).fetchone() is not None


def rows_shown(connection: Any, columns: Sequence[str], *, knowledge: Knowledge, distinct: bool = False,
               order: str | None = None, **window: Any) -> list[Any]:
    """The rows that count in the window (:func:`answer_shown_where`), as ``columns``: in ``order`` when it names
    columns, else in the order SQLite reads them (a reader that records the row ids keeps the order it always had).
    A verdict's stand-in row comes back under the verdict's id."""

    clause, parameters = answer_shown_where(**window)
    source, source_parameters = _source(connection, knowledge)
    sql = (f"SELECT {'DISTINCT ' if distinct else ''}{', '.join(columns)} FROM {source}" + _where(clause)
           + (f" ORDER BY {order}" if order else ""))
    return connection.execute(sql, [*source_parameters, *parameters]).fetchall()


def total_shown(connection: Any, *, knowledge: Knowledge, **window: Any) -> float:
    """The rows' summed amount in the window (:func:`answer_shown_where`); 0.0 for none. A verdict's stand-in adds
    nothing: what it gave is :func:`items_shown`'s with a cutoff."""

    clause, parameters = answer_shown_where(**window)
    source, source_parameters = _source(connection, knowledge)
    row = connection.execute(
        f"SELECT COALESCE(SUM(amount), 0.0) AS total FROM {source}" + _where(clause),
        [*source_parameters, *parameters]).fetchone()
    return float(row[0]) if row is not None else 0.0


def shown_before_sql(*, alias: str, item: str, before: str, attempt: str, knowledge: Knowledge) -> str:
    """``EXISTS`` a row on the outer query's item stamped strictly before its instant (``item``, ``before`` and
    ``attempt`` are the outer query's column expressions), for a reader that filters its own rows in SQL. Below the tag
    (``knowledge`` reads nothing) the ledger alone; else a display's verdict answers for it when the attempt recorded
    knowing it (its ``reveal_watermarks`` row; none recorded, none known), as :func:`resolve_verdicts` reads it."""

    if not knowledge.reads:
        return (f"EXISTS (SELECT 1 FROM reveal_events {alias} WHERE {alias}.practice_item_id = {item} "
                f"AND {alias}.created_at < {before})")
    known = (f"(SELECT COALESCE(MAX({alias}w.watermark), 0) FROM reveal_watermarks {alias}w "
             f"WHERE {alias}w.owner_kind = 'attempt' AND {alias}w.owner_id = {attempt})")
    return (f"(EXISTS (SELECT 1 FROM reveal_events {alias} WHERE {alias}.practice_item_id = {item} "
            f"AND {alias}.created_at < {before} AND NOT EXISTS (SELECT 1 FROM reveal_verdicts {alias}v "
            f"WHERE {alias}v.status = 'ok' AND {alias}v.key_stated = 0 AND {alias}v.display_id = {alias}.question_event_id "
            f"AND {alias}v.practice_item_id = {alias}.practice_item_id AND {alias}v.seq <= {known})) "
            f"OR EXISTS (SELECT 1 FROM reveal_verdicts {alias}s WHERE {alias}s.status = 'ok' AND {alias}s.key_stated = 0 "
            f"AND {alias}s.shows_any = 1 AND {alias}s.practice_item_id = {item} AND {alias}s.displayed_at < {before} "
            f"AND {alias}s.seq <= {known}))")


@dataclass(frozen=True)
class FollowupTask:
    """One open (``pending`` or ``served``) follow-up task selecting the item."""

    id: str
    kind: str
    created_at: str
    not_before: str | None
    expires_at: str | None
    case_ref: str | None = None

    @property
    def cold(self) -> bool:
        return self.kind in COLD_FOLLOWUP_TASK_KINDS

    def unexpired(self, at: str) -> bool:
        return not self.expires_at or self.expires_at >= at

    def due(self, at: str) -> bool:
        # SQL's ``not_before <= ?``: a NULL never compares true.
        return self.not_before is not None and self.not_before <= at and self.unexpired(at)

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> FollowupTask:
        return cls(
            id=str(row.get("id") or ""),
            kind=str(row.get("kind") or ""),
            created_at=str(row.get("created_at") or ""),
            not_before=(str(row["not_before"]) if row.get("not_before") else None),
            expires_at=(str(row["expires_at"]) if row.get("expires_at") else None),
            case_ref=(str(row["case_ref"]) if row.get("case_ref") else None),
        )


@dataclass(frozen=True)
class EligibilityInputs:
    """Everything the decision reads, as of one instant.

    ``reveals`` holds the item's rows and its learning object's, at every
    stamp (the decision applies each reader's window itself). ``last_attempt``
    is the item's latest attempt as submit reads it (``(id, created_at)``,
    the latest at or before ``window_until`` when that is set). ``tasks`` are
    the open follow-up tasks of every kind selecting the item, ordered as the
    repository orders them (``not_before, created_at, id``).

    ``exempt_reveal_ids`` are the rows attributable to the submission read
    (:func:`attributable_disclosure_ids`): exempt from its exposure and from
    the holds on it.

    ``window_until`` (Q33): a historical writer (exam seeding, an exam's
    finish, a kept-state sim) bounds its window at its own instant, so a
    reveal stamped after it, and an attempt after it, do not count. None for
    every live caller, where a routine row stamped after the clock (the clock
    went back) still counts (``reveal_coverage``, round 4).
    """

    practice_item_id: str
    learning_object_id: str | None
    at: str
    reveals: tuple[RevealRow, ...] = ()
    last_attempt: tuple[str, str] | None = None
    tasks: tuple[FollowupTask, ...] = ()
    window_until: str | None = None
    #: The submission's own self-grade disclosure rows (exempt, round 5; R2).
    exempt_reveal_ids: frozenset[str] = frozenset()
    #: The draft's own declarations (submit only). ``declared_primed`` is the
    #: draft's ``primed`` flag, whoever set it; ``auto_primed`` says submit's
    #: own auto-prime set it, earlier (it explains a refusal, never exempts).
    declared_primed: bool = False
    auto_primed: bool = False
    hints_used: int = 0
    attempt_type: str | None = None
    #: ``check_once`` only: when the "Check once" was chosen (its commitment's
    #: creation). Reveals before it were visible to the learner's choice, as
    #: reveals before a cold task were visible to the decision that set it.
    check_created_at: str | None = None
    #: Submit only (Codex review F4): worked help (a level 4-5 rung) the hint
    #: service showed on this attempt, read from its persisted rows (the
    #: submit's server fold, or an open problem's held help), never from the
    #: client's ``primed``. It primes without adding to ``hints_used``, and
    #: it is help taken all the same.
    worked_help_taken: bool = False


# -- the decision record --------------------------------------------------------------------------


@dataclass(frozen=True)
class EligibilityDecision:
    """What a path may do with the item now, and why (inspectable: callers log
    :meth:`record` where they already record serving decisions)."""

    request: str
    verdict: str
    reason: str
    practice_item_id: str
    at: str
    #: ``defer_until``: the first moment the hold no longer holds (ledger format).
    until: str | None = None
    #: Submit's summed exposure on the item now, and whether it primes.
    reveal_total: float = 0.0
    primed: bool = False
    #: The ledger rows behind the verdict (empty when it serves).
    reveal_event_ids: tuple[str, ...] = ()
    #: The cold task(s) concerned: the one submit answers, or the ones a serve holds.
    task_ids: tuple[str, ...] = ()
    #: ``defer_until``: task id -> its new ``not_before`` (a time-bounded hold).
    retimes: tuple[tuple[str, str], ...] = ()
    #: Open cold tasks on the item that can no longer be taken cold on it,
    #: each ``(task id, reason code)``: withdrawn with their typed disposition
    #: by the shell that acts on the decision (``scheduler``).
    withdrawals: tuple[tuple[str, str], ...] = ()
    window_until: str | None = None
    #: A plain sentence for a refusal or a label (never jargon).
    message: str | None = None

    @property
    def serves(self) -> bool:
        """Can the path serve the item as it asked?"""

        return self.verdict == SERVE

    @property
    def writes(self) -> bool:
        """Does acting on the decision write anything (a re-time, a withdrawal)?"""

        return bool(self.retimes or self.withdrawals)

    def record(self) -> dict[str, Any]:
        return {
            "request": self.request,
            "verdict": self.verdict,
            "reason": self.reason,
            "practice_item_id": self.practice_item_id,
            "at": self.at,
            "until": self.until,
            "reveal_total": round(self.reveal_total, 6),
            "primed": self.primed,
            "reveal_event_ids": list(self.reveal_event_ids),
            "task_ids": list(self.task_ids),
            "retimes": {task_id: not_before for task_id, not_before in self.retimes},
            "withdrawals": {task_id: reason for task_id, reason in self.withdrawals},
            "window_until": self.window_until,
        }


# -- the pure core ----------------------------------------------------------------------------------


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parsed(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _plus(stamp: str, delta: timedelta) -> str | None:
    moment = _parsed(stamp)
    return _iso(moment + delta) if moment is not None else None


@dataclass(frozen=True)
class SubmitExposure:
    """Submit's reading of the item's exposure at one instant."""

    total: float
    primed_by_ledger: bool
    #: Rows counted (after the exemption), oldest first.
    counted: tuple[RevealRow, ...]
    #: The part no lapse of time clears: non-routine rows since the last attempt.
    standing_total: float
    #: When the ledger stops priming by time alone (routine rows lapse), or
    #: None when it does not prime, or never lapses (standing exposure).
    lapses_at: str | None
    #: Whether the window's verdicts gave the answer (they never lapse), and every verdict applied in the window.
    given: bool = False
    verdict_ids: tuple[str, ...] = ()


def submit_exposure(inputs: EligibilityInputs) -> SubmitExposure:
    """Submit's auto-prime total, exactly as its SQL twin :func:`total_shown`
    computes it (and ``attempts.reveal_total_for_submission`` subtracts
    the draft's own disclosure), row for row:

    * the item's rows only;
    * a routine display counts by its coverage: stamped at or after
      ``routine_covered_from(until or at)``, whatever attempts came between,
      with no upper bound unless the window is bounded;
    * every other row counts after the last attempt (exclusive), or a
      post-attempt display linked to it in its own second; with no attempt,
      every row;
    * a bounded window (``window_until``) drops every row stamped after it.
    """

    until = inputs.window_until
    covered_from = routine_covered_from(until or inputs.at)
    since, linked = (inputs.last_attempt[1], inputs.last_attempt[0]) if inputs.last_attempt else (None, None)

    def in_window(row: RevealRow) -> bool:
        if since is None:
            return True
        if row.created_at > since:
            return True
        return (
            linked is not None
            and row.attempt_id == linked
            and row.source_kind in POST_ATTEMPT_REVEAL_KINDS
            and row.created_at >= since
        )

    def counts(row: RevealRow) -> bool:
        if covered_from is not None and row.routine:
            return row.created_at >= covered_from and row.id not in inputs.exempt_reveal_ids
        return in_window(row)

    shown = answer_shown(inputs.reveals, practice_item_id=inputs.practice_item_id, until=until, rule=counts)
    counted = list(shown.rows)
    total = shown.total
    standing = [row for row in counted if not (covered_from is not None and row.routine)]
    standing_total = math.fsum(row.amount for row in standing)
    primed = shown.reaches(AUTO_PRIME_REVEAL_THRESHOLD)
    lapses_at: str | None = None
    if primed and not shown.given and standing_total < AUTO_PRIME_REVEAL_THRESHOLD:
        # Only routine rows keep it primed; they lapse one by one at their
        # release. The first release after which the total is under the
        # threshold is when submit stops priming (an unreadable stamp never
        # releases: fail closed).
        routine = sorted((row for row in counted if row not in standing), key=lambda row: row.created_at)
        remaining = total
        lapses_at = UNKNOWN_RELEASE
        for row in routine:
            released = routine_released_at(row.created_at)
            if released is None:
                break
            remaining -= row.amount
            if remaining < AUTO_PRIME_REVEAL_THRESHOLD:
                lapses_at = released
                break
    return SubmitExposure(
        total=total,
        primed_by_ledger=primed,
        counted=tuple(counted),
        standing_total=standing_total,
        lapses_at=lapses_at,
        given=shown.given,
        verdict_ids=shown.verdict_ids,
    )


def active_task(inputs: EligibilityInputs) -> FollowupTask | None:
    """The task submit answers: the first due, unexpired open task of ANY kind
    selecting the item (``Repository.active_followup_task_for_item``, its
    order). Submit's cold guard applies only when that task is a cold one."""

    for task in inputs.tasks:
        if task.due(inputs.at):
            return task
    return None


def cold_task_holds(inputs: EligibilityInputs, task: FollowupTask) -> list[tuple[RevealRow, str, str]]:
    """The serving holds on one cold task now, each ``(row, released_at, reason)``:
    the scheduler's deferral scope, the item or anywhere in its learning object.

    * a non-routine reveal stamped after the task was created (and not after
      now), for one cold delay: reveals before the task were visible to the
      decision that scheduled it;
    * a routine display covering now, whenever stamped, until its coverage ends.
    """

    # The submission's own self-grade disclosure (R2) is exempt: shown after its
    # trace was frozen, so it holds nothing back from that trace.
    shown = answer_shown(
        inputs.reveals, practice_item_id=inputs.practice_item_id, learning_object_id=inputs.learning_object_id,
        until=inputs.window_until, rule=lambda row: row.id not in inputs.exempt_reveal_ids,
    )
    holds: list[tuple[RevealRow, str, str]] = []
    for row in shown.rows:
        if row.routine:
            if routine_row_covers(row.created_at, inputs.at):
                holds.append((row, routine_released_at(row.created_at) or UNKNOWN_RELEASE, COLD_CHECK_ROUTINE_DISPLAY))
            continue
        # ``reveal_events_for_target(since=created_at or None, until=now)``.
        if (not task.created_at or row.created_at > task.created_at) and row.created_at <= inputs.at:
            released = _plus(row.created_at, COLD_RETRIEVAL_DELAY)
            if released is not None and released > inputs.at:
                holds.append((row, released, COLD_CHECK_REVEALED_SINCE_SCHEDULED))
    return sorted(holds, key=lambda hold: (hold[0].created_at, hold[0].id))


def reveals_holding(rows: Iterable[Mapping[str, Any]], *, practice_item_id: str, since: str, now: str,
                    draft: ServingDraft | None = None) -> list[tuple[Mapping[str, Any], str]]:
    """The ledger rows (the item's and its learning object's, as read) that hold a cold task created at ``since``
    back now, each with the first moment it no longer holds it, oldest first: the queue's held-back list.

    A routine display counts by its coverage, whenever stamped (also after ``now``: the clock went back); any other
    row counts when stamped in ``(since, now]``, for one cold delay. ``draft``'s own disclosure holds nothing
    (:func:`draft_on`). Unlike :func:`cold_task_holds`, a non-routine row is listed even once its delay has passed:
    the list explains a ``not_before`` already pushed."""

    def release(row: Mapping[str, Any]) -> str | None:
        created_at = str(row.get("created_at") or "")
        if is_routine_display(row.get("source_kind"), row.get("basis")):
            released = routine_released_at(created_at)
            return released if released is not None and routine_row_covers(created_at, now) else None
        if (since and created_at <= since) or created_at > now:
            return None
        # ``datetime.fromisoformat`` as the scheduler parsed it: an unreadable stamp raises, as it always did.
        stamped = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        stamped = stamped if stamped.tzinfo is not None else stamped.replace(tzinfo=UTC)
        return (stamped.astimezone(UTC) + COLD_RETRIEVAL_DELAY).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    key, trace = draft_on(draft, practice_item_id)
    held = [(row, str(release(row))) for row in rows if release(row) is not None and not is_attributable(
        row, practice_item_id=practice_item_id, submission_id=key, learner_answer_md=trace)]
    return sorted(held, key=lambda pair: (str(pair[0].get("created_at") or ""), str(pair[0].get("id") or "")))


def _ids(rows: Iterable[RevealRow]) -> tuple[str, ...]:
    seen: dict[str, None] = {}
    for row in rows:
        seen.setdefault(row.id, None)
    return tuple(seen)


def _shown(rows: Sequence[RevealRow]) -> str:
    """"its answer was shown (tutor answer at …)" for a refusal."""

    if not rows:
        return "its answer was shown"
    parts = [f"{row.source_kind.replace('_', ' ')} at {row.created_at}" for row in rows[-3:]]
    more = f" and {len(rows) - 3} earlier" if len(rows) > 3 else ""
    return f"its answer was shown ({', '.join(parts)}{more})"


def decide(inputs: EligibilityInputs, request: str) -> EligibilityDecision:
    """THE decision. Pure: the same inputs give the same record."""

    if request not in REQUESTS:
        raise ValueError(f"unknown eligibility request {request!r}")
    exposure = submit_exposure(inputs)
    base = {
        "request": request,
        "practice_item_id": inputs.practice_item_id,
        "at": inputs.at,
        "reveal_total": exposure.total,
        "primed": exposure.primed_by_ledger or inputs.declared_primed,
        "window_until": inputs.window_until,
    }
    if request == SUBMIT:
        return _decide_submit(inputs, exposure, base)
    if request == COLD_CHECK:
        return _decide_cold_check(inputs, exposure, base)
    if request == CHECK_ONCE:
        return _decide_check_once(inputs, exposure, base)
    # A probe, placement presentation or quick-check offer is a measurement
    # of the item alone: never administered on an item submit would prime,
    # nor (probes, the round-6 guard kept) while a routine display covers it.
    covering = [row for row in inputs.reveals
                if row.practice_item_id == inputs.practice_item_id and row.routine
                and (inputs.window_until is None or row.created_at <= inputs.window_until)
                and routine_row_covers(row.created_at, inputs.at)] if request == PROBE else []
    if exposure.primed_by_ledger or covering:
        rows = list(exposure.counted) + [row for row in covering if row not in exposure.counted]
        reason = PROBE_ITEM_ANSWER_SHOWN if request == PROBE else QUICK_CHECK_ANSWER_SHOWN
        return EligibilityDecision(
            **base, verdict=REFUSE, reason=reason, reveal_event_ids=_ids(rows),
            message="You saw this question's answer, so it can't test you yet.",
        )
    return EligibilityDecision(**base, verdict=SERVE, reason=ELIGIBLE)


def _decide_submit(inputs: EligibilityInputs, exposure: SubmitExposure, base: dict[str, Any]) -> EligibilityDecision:
    task = active_task(inputs)
    if task is None or not task.cold:
        return EligibilityDecision(**base, verdict=SERVE, reason=ELIGIBLE, task_ids=(task.id,) if task else ())
    if inputs.hints_used > 0 or inputs.attempt_type == "hinted_attempt" or inputs.worked_help_taken:
        # Reader CA2 (§15 Q4): help is never withheld on a check on your own;
        # taking it converts the attempt. Admitted as practice with help,
        # primed or not (the help may have shown the answer), and it claims no
        # task: the cold measurement is not answered by an assisted attempt
        # (the consumers skip it) and the next serve withdraws it.
        return EligibilityDecision(
            **base, verdict=SERVE, reason=COLD_CHECK_HELP_TAKEN,
            message="Practice with help: help was taken, so this attempt is not the check on your own.",
        )
    if exposure.primed_by_ledger:
        # Every serve path asks the same question first, so a cold check
        # served as one reaches this only when its answer was shown after the
        # serve: the refusal names those rows.
        return EligibilityDecision(
            **base, verdict=REFUSE, reason=COLD_CHECK_PRIMED, task_ids=(task.id,),
            reveal_event_ids=_ids(exposure.counted), until=exposure.lapses_at,
            message=f"{COLD_CHECK_REFUSAL}: {_shown(exposure.counted)}",
        )
    if inputs.declared_primed:
        # Any primed draft is refused a cold check, whoever primed it (submit's
        # guard, kept exactly; Codex review F1). An auto-primed one reaches
        # here when its answer was still shown as grading began and the ledger
        # no longer primes it now (a routine display lapsed, or the task fell
        # due, during grading): the provenance explains the refusal.
        auto = inputs.auto_primed
        return EligibilityDecision(
            **base, verdict=REFUSE, reason=COLD_CHECK_AUTO_PRIMED if auto else COLD_CHECK_ASSISTED,
            task_ids=(task.id,),
            message=(
                f"{COLD_CHECK_REFUSAL}: its answer was still shown when this answer was started"
                if auto else f"{COLD_CHECK_REFUSAL}: it was declared primed"
            ),
        )
    return EligibilityDecision(**base, verdict=SERVE, reason=ELIGIBLE, task_ids=(task.id,))


def _decide_cold_check(inputs: EligibilityInputs, exposure: SubmitExposure, base: dict[str, Any]) -> EligibilityDecision:
    tasks = [task for task in inputs.tasks if task.cold and task.unexpired(inputs.at)]
    if not tasks:
        return EligibilityDecision(**base, verdict=SERVE, reason=NO_COLD_CHECK)
    # Which open cold checks this item can no longer take cold, due or not
    # (Codex review F2, F3). Re-timing them would only promise a check that
    # cannot be cold: unpractised, submit primes the item (only an attempt
    # absorbs a non-routine reveal); practised, the coldness receipt reads
    # that attempt as a hard exposure of the cold item
    # (``cold_item_answer_reveal``) and its surface as administered. So they
    # are withdrawn now, with their typed disposition, and the item served as
    # ordinary practice.
    standing = exposure.primed_by_ledger and exposure.lapses_at is None
    withdrawals: list[tuple[str, str]] = []
    for task in tasks:
        if standing:
            withdrawals.append((task.id, COLD_CHECK_ANSWER_SHOWN))
        elif inputs.last_attempt is not None and task.created_at and inputs.last_attempt[1] > task.created_at:
            withdrawals.append((task.id, COLD_CHECK_PRACTISED_SINCE_SCHEDULED))
    withdrawn = {task_id for task_id, _reason in withdrawals}
    tasks = [task for task in tasks if task.id not in withdrawn]
    if withdrawals and not tasks:
        reason = COLD_CHECK_ANSWER_SHOWN if standing else COLD_CHECK_PRACTISED_SINCE_SCHEDULED
        return EligibilityDecision(
            **base, verdict=SERVE_AS_ORDINARY, reason=reason,
            reveal_event_ids=_ids(exposure.counted) if standing else (),
            task_ids=tuple(task_id for task_id, _reason in withdrawals), withdrawals=tuple(withdrawals),
            message=(
                "Practice: you've seen this answer, so this question no longer counts as a check."
                if standing else
                "Practice: you've answered this question since its check was set, so it no longer counts as a check."
            ),
        )
    due = [task for task in tasks if task.due(inputs.at)]
    held: list[tuple[FollowupTask, str]] = []
    rows: list[RevealRow] = []
    reasons: set[str] = set()
    for task in tasks:
        holds = cold_task_holds(inputs, task)
        task_rows = [row for row, _released, _reason in holds]
        releases = [released for _row, released, _reason in holds]
        task_reasons = {reason for _row, _released, reason in holds}
        if exposure.primed_by_ledger and exposure.lapses_at is not None:
            releases.append(exposure.lapses_at)
            task_rows.extend(exposure.counted)
            task_reasons.add(COLD_CHECK_ROUTINE_DISPLAY)
        if not releases:
            continue
        release = max(releases)
        if release <= inputs.at or (task.not_before is not None and task.not_before > release):
            # The hold has lifted, or lifts before the task is due: left alone.
            continue
        held.append((task, release))
        rows.extend(task_rows)
        reasons |= task_reasons
    if not held:
        return EligibilityDecision(
            **base, verdict=SERVE, reason=ELIGIBLE, task_ids=tuple(task.id for task in due),
            withdrawals=tuple(withdrawals),
        )
    until = max(release for _task, release in held)
    return EligibilityDecision(
        **base, verdict=DEFER_UNTIL,
        reason=COLD_CHECK_ROUTINE_DISPLAY if COLD_CHECK_ROUTINE_DISPLAY in reasons else COLD_CHECK_REVEALED_SINCE_SCHEDULED,
        until=until, reveal_event_ids=_ids(sorted(rows, key=lambda row: (row.created_at, row.id))),
        task_ids=tuple(task.id for task, _release in held),
        # An unreadable stamp holds without a persisted push (fail closed).
        retimes=tuple((task.id, release) for task, release in held if release != UNKNOWN_RELEASE),
        withdrawals=tuple(withdrawals),
        message="Its answer was shown recently, so its check waits until it is cold again.",
    )


def _decide_check_once(inputs: EligibilityInputs, exposure: SubmitExposure, base: dict[str, Any]) -> EligibilityDecision:
    """A learner's "Check once" (daily-loop DL2) asks the cold check's question
    without a task: the same holds (:func:`cold_task_holds`, counted from the
    check's choice), the same standing exposure. Nothing is persisted: the
    check is dated by its commitment and recomputed at every build, so a hold
    defers it (``defer_until``, no re-time) and standing exposure makes the
    item practice, honestly labelled (``serve_as_ordinary``); an attempt that
    is not on your own then dates the check again (``scheduling.intent``)."""

    if exposure.primed_by_ledger and exposure.lapses_at is None:
        return EligibilityDecision(
            **base, verdict=SERVE_AS_ORDINARY, reason=CHECK_ONCE_ANSWER_SHOWN,
            reveal_event_ids=_ids(exposure.counted),
            message="Practice: you've seen this answer, so this one is practice, not your check on your own.",
        )
    pseudo = FollowupTask(
        id="check_once", kind=CHECK_ONCE, created_at=inputs.check_created_at or "", not_before=None, expires_at=None,
    )
    holds = cold_task_holds(inputs, pseudo)
    rows = [row for row, _released, _reason in holds]
    releases = [released for _row, released, _reason in holds]
    reasons = {reason for _row, _released, reason in holds}
    if exposure.primed_by_ledger and exposure.lapses_at is not None:
        releases.append(exposure.lapses_at)
        rows.extend(exposure.counted)
        reasons.add(COLD_CHECK_ROUTINE_DISPLAY)
    pending = [released for released in releases if released > inputs.at]
    if not pending:
        return EligibilityDecision(**base, verdict=SERVE, reason=ELIGIBLE)
    return EligibilityDecision(
        **base, verdict=DEFER_UNTIL,
        reason=COLD_CHECK_ROUTINE_DISPLAY if COLD_CHECK_ROUTINE_DISPLAY in reasons else COLD_CHECK_REVEALED_SINCE_SCHEDULED,
        until=max(pending), reveal_event_ids=_ids(sorted(rows, key=lambda row: (row.created_at, row.id))),
        message="Its answer was shown recently, so your check waits until it is cold again.",
    )


# -- the imperative shell ---------------------------------------------------------------------------


def gather(
    repository: Any,
    *,
    practice_item_id: str,
    learning_object_id: str | None,
    at: str,
    window_until: str | None = None,
    submission_id: str | None = None,
    learner_answer_md: str | None = None,
    declared_primed: bool = False,
    auto_primed: bool = False,
    hints_used: int = 0,
    attempt_type: str | None = None,
    reveal_rows: Sequence[Mapping[str, Any]] | None = None,
    check_created_at: str | None = None,
    draft: ServingDraft | None = None,
    knowledge: Knowledge | None = None,
) -> EligibilityInputs:
    """Read the decision's inputs for one item from ``repository``, with the verdicts ``knowledge`` admits (None:
    the repository's live knowledge; a decision that records a watermark passes the one it records).

    ``submission_id`` and ``learner_answer_md`` name the submitting draft:
    its own disclosure rows are exempt (:func:`attributable_disclosure_ids`);
    a serve names its session's ``draft`` instead (:func:`draft_on`).
    ``reveal_rows`` lets a batch caller pass rows it already read (the quick
    check reads the ledger once)."""

    if submission_id is None:
        submission_id, learner_answer_md = draft_on(draft, practice_item_id)

    rows = (
        reveal_rows
        if reveal_rows is not None
        else repository.reveal_events_for_target(
            practice_item_id=practice_item_id, learning_object_id=learning_object_id,
        )
    )
    knowledge = repository_knowledge(repository) if knowledge is None else knowledge
    reveals = tuple(RevealRow.from_row(row) for row in [
        *rows, *verdict_rows(repository, practice_item_id=practice_item_id, learning_object_id=learning_object_id,
                             knowledge=knowledge)])
    exempt = attributable_disclosure_ids(
        rows, practice_item_id=practice_item_id, submission_id=submission_id, learner_answer_md=learner_answer_md,
    )
    attempts = repository.list_recent_attempts_by_practice_item(practice_item_id, limit=1, until=window_until)
    last_attempt = (str(attempts[0]["id"]), str(attempts[0]["created_at"])) if attempts else None
    tasks = tuple(FollowupTask.from_row(row) for row in repository.open_followup_tasks_for_item(practice_item_id))
    return EligibilityInputs(
        practice_item_id=practice_item_id,
        learning_object_id=learning_object_id,
        at=at,
        reveals=reveals,
        last_attempt=last_attempt,
        tasks=tasks,
        window_until=window_until,
        exempt_reveal_ids=exempt,
        declared_primed=declared_primed,
        auto_primed=auto_primed,
        hints_used=int(hints_used or 0),
        attempt_type=attempt_type,
        check_created_at=check_created_at,
    )


def cold_check_due_now(
    repository: Any,
    *,
    practice_item_id: str,
    learning_object_id: str | None,
    at: str,
    submission_id: str | None = None,
    learner_answer_md: str | None = None,
    draft: ServingDraft | None = None,
) -> bool:
    """Is the item a cold follow-up check taken now: a cold task selecting it is due at ``at`` (``not_before``
    passed, window open) and :func:`decide` administers it cold (an item whose answer was shown or that was practised
    since is practice). A task due later is not: until then the item is ordinary practice. ``submission_id`` and
    ``learner_answer_md`` name a draft whose own disclosure is exempt, as at submit, or ``draft`` a serve's. A read."""

    tasks = [FollowupTask.from_row(row) for row in repository.open_followup_tasks_for_item(practice_item_id)]
    if not any(task.cold and task.due(at) for task in tasks):
        return False
    decision = decide(gather(repository, practice_item_id=practice_item_id, learning_object_id=learning_object_id, at=at,
                             submission_id=submission_id, learner_answer_md=learner_answer_md, draft=draft),
                      COLD_CHECK)
    return decision.verdict == SERVE and bool(decision.task_ids)


def check_once_at_attempt(
    repository: Any,
    *,
    practice_item_id: str,
    learning_object_id: str | None,
    attempt_id: str,
    attempt_at: str,
    check_created_at: str | None,
) -> EligibilityDecision:
    """The ``CHECK_ONCE`` decision as it stood when an attempt was submitted
    (daily-loop DL2 Codex re-review F3): only an attempt the decision would
    have served cold can answer a "Check once".

    The window is bounded at the attempt (a reveal stamped after it does not
    count, Q33's bound), the attempt's own linked rows (its feedback) are left
    out, and the exposure is read since the item's previous attempt, so a
    sibling's reveal holding the learning object, or a routine display still
    covering it, makes the attempt practice even when submit did not prime it
    (submit reads the item's own exposure only).

    The disclosures attributable to the attempt are exempt from both, as
    submit exempted them (:func:`attributable_disclosure_ids` over the
    attempt's own retry key and trace, :func:`attempt_submission`;
    orchestrator ruling R2): a frozen self-grade's key, displayed unlinked
    before the commit, neither exposes the attempt nor holds its learning
    object. Another item's disclosure, another draft's, or any other display
    still does (DL2 verify F12)."""

    rows = [
        row
        for row in [*repository.reveal_events_for_target(
            practice_item_id=practice_item_id, learning_object_id=learning_object_id,
        ), *verdict_rows(repository, practice_item_id=practice_item_id, learning_object_id=learning_object_id,
                         knowledge=repository_knowledge(repository, attempt_id=attempt_id))]
        if str(row.get("attempt_id") or "") != attempt_id
    ]
    submission_id, learner_answer_md = attempt_submission(repository, attempt_id, practice_item_id)
    earlier = [
        row
        for row in repository.list_recent_attempts_by_practice_item(practice_item_id, limit=5, until=attempt_at)
        if str(row["id"]) != attempt_id
    ]
    inputs = EligibilityInputs(
        practice_item_id=practice_item_id,
        learning_object_id=learning_object_id,
        at=attempt_at,
        reveals=tuple(RevealRow.from_row(row) for row in rows),
        last_attempt=(str(earlier[0]["id"]), str(earlier[0]["created_at"])) if earlier else None,
        window_until=attempt_at,
        exempt_reveal_ids=attributable_disclosure_ids(
            rows, practice_item_id=practice_item_id, submission_id=submission_id, learner_answer_md=learner_answer_md,
        ),
        check_created_at=check_created_at,
    )
    return decide(inputs, CHECK_ONCE)


def pending_writes(decision: EligibilityDecision) -> dict[str, str | None]:
    """The decision's writes as one map, for a reader that must judge as if
    they were made without making them (the CLI's validation before it
    prompts, a dry run): task id -> its new ``not_before``, or None for a
    withdrawn task."""

    writes: dict[str, str | None] = dict(decision.retimes)
    writes.update({task_id: None for task_id, _reason in decision.withdrawals})
    return writes


def with_pending_writes(inputs: EligibilityInputs, writes: Mapping[str, str | None] | None) -> EligibilityInputs:
    """``inputs`` as they would read once ``writes`` (:func:`pending_writes`)
    were made: re-timed tasks pushed (monotone), withdrawn ones gone."""

    if not writes:
        return inputs
    tasks = []
    for task in inputs.tasks:
        if task.id not in writes:
            tasks.append(task)
        elif writes[task.id] is not None:
            tasks.append(replace(task, not_before=max(task.not_before or "", str(writes[task.id]))))
    tasks.sort(key=lambda task: (task.not_before or "", task.created_at, task.id))
    return replace(inputs, tasks=tuple(tasks))


def retime(repository: Any, decision: EligibilityDecision, *, clock: Any = None) -> None:
    """Apply a decision's re-times (monotone pushes of ``not_before``; never
    the expiry, so an episode that keeps being revealed still censors at its
    original end)."""

    for task_id, not_before in decision.retimes:
        repository.defer_followup_task(task_id, not_before=not_before, clock=clock)


def log_decision(decision: EligibilityDecision, *, path: str) -> None:
    """The decision's trace line, at the path that acted on it. Serving
    verdicts other than ``serve`` are info; a serve is debug."""

    level = logging.DEBUG if decision.verdict == SERVE else logging.INFO
    logger.log(level, "eligibility %s at %s: %s", path, decision.at, decision.record())


__all__ = [
    "AUTO_PRIME_REVEAL_THRESHOLD",
    "AnswerShown",
    "Knowledge",
    "LIVE",
    "NO_VERDICTS",
    "CHECK_ONCE",
    "CHECK_ONCE_ANSWER_SHOWN",
    "COLD_CHECK",
    "COLD_CHECK_ANSWER_SHOWN",
    "COLD_CHECK_AUTO_PRIMED",
    "COLD_CHECK_HELP_TAKEN",
    "COLD_CHECK_PRACTISED_SINCE_SCHEDULED",
    "COLD_FOLLOWUP_TASK_KINDS",
    "COLD_RETRIEVAL_DELAY",
    "DEFER_UNTIL",
    "EligibilityDecision",
    "EligibilityInputs",
    "FollowupTask",
    "PROBE",
    "QUICK_CHECK",
    "REFUSE",
    "RevealRow",
    "ROUTINE_DISPLAY_COVERAGE",
    "SERVE",
    "SERVE_AS_ORDINARY",
    "SUBMIT",
    "DISCLOSURE_IDENTITY_VERSION",
    "SELF_GRADE_DISCLOSURE_BASIS",
    "active_task",
    "answer_shown",
    "answer_shown_where",
    "attempt_submission",
    "ServingDraft",
    "attributable_disclosure_ids",
    "check_once_at_attempt",
    "cold_check_due_now",
    "cold_task_holds",
    "decide",
    "draft_on",
    "is_attributable",
    "reveals_holding",
    "disclosure_identity",
    "gather",
    "is_own_disclosure",
    "items_shown",
    "log_decision",
    "pending_writes",
    "read_answer_shown",
    "repository_knowledge",
    "retime",
    "rows_shown",
    "shown_exists",
    "shown_before_sql",
    "submit_exposure",
    "total_shown",
    "trace_hash",
    "through",
    "verdict_rows",
    "with_pending_writes",
]
