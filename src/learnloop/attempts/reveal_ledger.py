"""The cross-channel answer-reveal ledger (migration 154).

Several surfaces can hand a learner part of a graded solution — a tutor answer,
a repair suggestion rendered on the feedback screen, a guided redo, a source
re-read — and before this module each one accounted for that privately or not
at all. The consequence was a real integrity hole: a learner could read the
answer off the feedback screen and the next attempt on the same item was still
recorded as clean unassisted evidence.

Every writer appends one ``reveal_events`` row saying *how much* of the item's
answer was exposed (0..1), by which surface, and which repair episode it
belongs to (when it belongs to one). One reader — the attempt submit path —
sums the ledger over the window since the item's last attempt and forces
``primed`` above ``attempts.AUTO_PRIME_REVEAL_THRESHOLD``.

Two rules hold for every writer here:

- **Best effort.** Ledger bookkeeping never fails the learner's action. A write
  that raises is logged and swallowed; the action it was accounting for still
  completes. Silence is not acceptable, an exception is.
- **Attribution is optional.** ``remediation_episode_id`` is stamped when the
  item is bound to a live repair, and left NULL otherwise. An unattributed
  reveal is still a reveal and still counts against the next attempt.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from learnloop.clock import Clock, utc_now_iso
from learnloop import serve_eligibility
from learnloop.db.repositories import Repository
from learnloop.reveal_coverage import (
    ROUTINE_DISPLAY_BASES,
    ROUTINE_DISPLAY_COVERAGE,
    ROUTINE_DISPLAY_HORIZON,
    ROUTINE_DISPLAY_RENEWAL_GRACE,  # noqa: F401  re-exported: other modules import it from here
    is_routine_display,
    routine_covered_from,
)

logger = logging.getLogger(__name__)

REVEAL_SOURCE_KINDS = ("tutor_answer", "repair_display", "guided_redo", "source_review", "answer_display")

#: Kinds written only AFTER the attempt they link (``attempt_id``): the display
#: of that attempt's feedback. Such a row counts against the NEXT attempt even
#: when it is stamped in the linked attempt's own second (timestamps have
#: one-second resolution, and the submit window's lower bound is exclusive).
#: ``answer_display`` (migration 179, mvp-0.13) is the expected answer itself,
#: shown on a feedback screen.
POST_ATTEMPT_REVEAL_KINDS = serve_eligibility.POST_ATTEMPT_REVEAL_KINDS

#: The basis of the full answer the desktop's plain feedback shows,
#: one per exposure (``feedback_full_answer:desktop:<display>``,
#: :func:`record_feedback_answer_display_reveal`), and of the full answer a
#: plain self-grade shows, one per draft retry key
#: (:func:`record_self_grade_disclosure_reveal`).
FEEDBACK_FULL_ANSWER_BASIS = "feedback_full_answer"
SELF_GRADE_DISCLOSURE_BASIS = serve_eligibility.SELF_GRADE_DISCLOSURE_BASIS

#: The ROUTINE full-answer displays: the plain surface shows the expected
#: answer on every feedback and every plain self-grade, not as an
#: exception a learner asked for. An ``answer_display`` row whose basis starts
#: with one of these counts against a production within
#: :data:`ROUTINE_ANSWER_DISPLAY_COVERAGE` of its stamp (the horizon plus the
#: renewal grace), whatever attempts came between. The one definition every
#: reader uses lives in :mod:`learnloop.reveal_coverage`.
ROUTINE_ANSWER_DISPLAY_BASES = ROUTINE_DISPLAY_BASES

#: How long a routine display counts after the last moment it was on screen:
#: the cold retrieval delay (``diagnosis.remediation.COLD_RETRIEVAL_DELAY``,
#: pinned equal by a test). Why a horizon: without one, a
#: display shown on every feedback would prime EVERY later attempt on the item
#: and make every later production on its learning object not independent,
#: forever. A retry or an unaided answer while the answer is fresh is caught; a
#: review after the delay is a retrieval, as it was before the surface showed
#: the answer. Every other reveal keeps its window exactly.
ROUTINE_ANSWER_DISPLAY_HORIZON = ROUTINE_DISPLAY_HORIZON

#: The renewal grace and the coverage a row stamped s has,
#: [s, s + horizon + grace]: the screens show the answer only while a
#: committed row stamped at most the grace ago exists, so every read within
#: the horizon after any moment the answer was on screen falls inside some
#: row's coverage, however the screen ended.
ROUTINE_ANSWER_DISPLAY_COVERAGE = ROUTINE_DISPLAY_COVERAGE


def is_routine_answer_display(row: Mapping[str, Any]) -> bool:
    """Is this ledger row one of the plain surface's routine full-answer displays?"""

    return is_routine_display(row.get("source_kind"), row.get("basis"))


def routine_display_lapsed_before(at: str | None) -> str | None:
    """The instant (ledger timestamp format) before which a routine display no
    longer counts against a production at ``at`` (its coverage has ended);
    None when ``at`` is unknown (nothing lapses: fail closed)."""

    return routine_covered_from(at) if at else None


#: The disclosure identity (its encoding version, the parse, the trace hash
#: and the comparison) is the eligibility decision's, so the exemption it
#: grants has one definition for submit and for a "Check once" at its
#: attempt (``serve_eligibility.attributable_disclosure_ids``). Re-exported
#: here, where the writers and readers have always found it.
trace_hash = serve_eligibility.trace_hash
DISCLOSURE_IDENTITY_VERSION = serve_eligibility.DISCLOSURE_IDENTITY_VERSION
_DISCLOSURE_PREFIX = serve_eligibility.DISCLOSURE_PREFIX
disclosure_identity = serve_eligibility.disclosure_identity
is_own_disclosure = serve_eligibility.is_own_disclosure


def frozen_trace_hash(answer_md: str, explanation_md: str | None) -> str:
    """The identity of the trace a plain self-grade froze before it showed the key."""

    from learnloop.attempts.trace_evidence import compose_learner_trace

    return trace_hash(compose_learner_trace(answer_md, explanation_md))


def disclosure_basis(submission_id: str, frozen_hash: str, display_id: str | None = None) -> str:
    """The basis of a plain self-grade's disclosure row: a versioned, canonical
    JSON identity (its retry key, the hash of the trace it froze and, for a
    display row, the display id). Unambiguous whatever a key contains: each
    field is parsed and compared on its own, never by prefix."""

    identity = {
        "v": DISCLOSURE_IDENTITY_VERSION,
        "submission": submission_id,
        "trace": frozen_hash,
        "display": display_id,
    }
    return _DISCLOSURE_PREFIX + json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


#: The practice envelope's key, in a session checkpoint, for the trace a plain
#: self-grade froze before showing a full answer (no schema change).
SELF_GRADE_DISCLOSURE_CHECKPOINT_KEY = "selfGradeDisclosure"


def draft_self_grade_disclosure(checkpoint: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The trace a plain self-grade froze for the checkpoint's draft, or None.

    Only while the draft is still the one it froze: the same item and the
    same retry key. ``{"practice_item_id", "learning_object_id",
    "submission_id", "answer_md", "explanation_md"}``.
    """

    if not checkpoint:
        return None
    focus = checkpoint.get("focus_block_state")
    practice = focus.get("practice") if isinstance(focus, dict) else None
    if not isinstance(practice, dict):
        return None
    stored = practice.get(SELF_GRADE_DISCLOSURE_CHECKPOINT_KEY)
    if not isinstance(stored, dict):
        return None
    item_id = stored.get("practiceItemId")
    submission_id = stored.get("submissionId")
    draft_key = practice.get("submissionId") or practice.get("submission_id")
    if (
        not isinstance(item_id, str)
        or not isinstance(submission_id, str)
        or item_id != checkpoint.get("current_practice_item_id")
        or submission_id != draft_key
        or not isinstance(stored.get("answerMd"), str)
    ):
        return None
    explanation = stored.get("explanationMd")
    return {
        "practice_item_id": item_id,
        "learning_object_id": stored.get("learningObjectId") if isinstance(stored.get("learningObjectId"), str) else None,
        "submission_id": submission_id,
        "answer_md": stored["answerMd"],
        "explanation_md": explanation if isinstance(explanation, str) and explanation.strip() else None,
    }


def serving_draft(repository: Repository, session_id: str | None) -> serve_eligibility.ServingDraft | None:
    """The draft a serve in ``session_id`` would submit, when a plain self-grade froze it: read once per serving batch
    (a queue build, a plan's holds, the held-back list), each item matched against it locally
    (``serve_eligibility.draft_on``).

    Only while the session's CURRENT draft is exactly what the self-grade froze: the same item and retry key
    (:func:`draft_self_grade_disclosure`), and the current answer, composed with the frozen volunteered line as
    submit composes a trace, hashing to the frozen trace's hash (``trace_hash``, the comparison submit's exemption
    makes). A restoring surface that let the frozen answer be edited and saved leaves the key's display on the
    ledger: that draft is no longer the one the display came after, so submit would count the display and the serve
    must too. None without a session, without a frozen self-grade, for an edited draft, or for a checkpoint that
    cannot be read (malformed: no exemption, and the ledger is read as for any other draft)."""

    from learnloop.attempts.trace_evidence import compose_learner_trace

    if not session_id:
        return None
    try:
        checkpoint = repository.fetch_session_checkpoint(session_id)
        disclosure = draft_self_grade_disclosure(checkpoint)
        current = checkpoint.get("current_answer") if disclosure is not None else None
    except Exception:  # noqa: BLE001 - an unreadable checkpoint exempts nothing
        logger.warning("session %s: checkpoint unreadable, no draft exemption", session_id, exc_info=True)
        return None
    if disclosure is None or not isinstance(current, str):
        return None
    frozen = compose_learner_trace(disclosure["answer_md"], disclosure["explanation_md"])
    trace = compose_learner_trace(current, disclosure["explanation_md"])
    if trace_hash(trace) != trace_hash(frozen):
        return None
    return serve_eligibility.ServingDraft(disclosure["practice_item_id"], disclosure["submission_id"], trace)


def _lapsed_routine_display(row: Mapping[str, Any], cutoff: str | None) -> bool:
    """A routine row whose coverage no longer reaches the read (the one
    convention, ``reveal_coverage``: covered when stamped at or after
    ``cutoff``, inclusive)."""

    if cutoff is None or not is_routine_answer_display(row):
        return False
    return str(row.get("created_at") or "") < cutoff


def reveal_episode_id(repository: Repository, practice_item_id: str | None, *, strict: bool = False) -> str | None:
    """The live repair episode an exposure on this item belongs to, if any.
    ``strict``: a failed lookup raises instead of answering None."""

    if not practice_item_id:
        return None
    try:
        from learnloop.diagnosis.remediation import open_episode_for_practice_item

        episode = open_episode_for_practice_item(repository, practice_item_id)
    except Exception:  # pragma: no cover - defensive
        if strict:
            raise
        logger.warning(
            "reveal episode lookup failed for %s", practice_item_id, exc_info=True
        )
        return None
    return str(episode["id"]) if episode else None


def record_reveal(
    repository: Repository,
    *,
    practice_item_id: str,
    source_kind: str,
    amount: float,
    learning_object_id: str | None = None,
    remediation_episode_id: str | None = None,
    basis: str | None = None,
    question_event_id: str | None = None,
    attempt_id: str | None = None,
    clock: Clock | None = None,
) -> str | None:
    """Append one reveal. Returns the row id, or None if nothing was recorded.

    A non-positive ``amount`` writes nothing: the ledger records exposures, not
    the absence of them, and a zero row would only dilute later aggregates."""

    try:
        return record_reveal_strict(
            repository, practice_item_id=practice_item_id, source_kind=source_kind, amount=amount,
            learning_object_id=learning_object_id, remediation_episode_id=remediation_episode_id, basis=basis,
            question_event_id=question_event_id, attempt_id=attempt_id, clock=clock,
        )
    except Exception:  # pragma: no cover - bookkeeping never fails the action
        logger.warning(
            "failed to record %s reveal for item %s",
            source_kind,
            practice_item_id,
            exc_info=True,
        )
        return None


def record_reveal_strict(
    repository: Repository,
    *,
    practice_item_id: str,
    source_kind: str,
    amount: float,
    learning_object_id: str | None = None,
    remediation_episode_id: str | None = None,
    basis: str | None = None,
    question_event_id: str | None = None,
    attempt_id: str | None = None,
    clock: Clock | None = None,
) -> str | None:
    """:func:`record_reveal` for a caller whose action must not stand without
    its reveal: a failed write raises (inside the caller's transaction, so the
    action rolls back with it). Adaptive hints: a
    hint is shown in the same transaction as its ``tutor_answer`` reveal."""

    if amount <= 0:
        return None
    return repository.insert_reveal_event(
        {
            "practice_item_id": practice_item_id,
            "learning_object_id": learning_object_id,
            "remediation_episode_id": remediation_episode_id,
            "source_kind": source_kind,
            "amount": amount,
            "basis": basis,
            "question_event_id": question_event_id,
            "attempt_id": attempt_id,
        },
        clock=clock,
    )


@dataclass(frozen=True)
class ProductionAdmissibility:
    """Whether a learner production counts as INDEPENDENT evidence.

    Independence is a different question from correctness and from whether an
    instrument discriminated. A learner who was shown the answer and then
    reproduces it has demonstrated reading; treating that as discriminating
    evidence about their causal state would let a revealed solution close the
    very factor the reveal contaminated.
    """

    admissible: bool
    reason: str | None
    reveal_event_id: str | None = None
    reveal_amount: float = 0.0


def production_admissibility(
    repository: Repository,
    *,
    practice_item_id: str | None,
    learning_object_id: str | None = None,
    produced_at: str | None,
    since: str | None = None,
    strict: bool = False,
    production_id: str | None = None,
    clock: Clock | None = None,
    read_at: str | None = None,
    excluding_attempt_id: str | None = None,
    exempt: Callable[[Mapping[str, Any]], bool] | None = None,
    knowledge: serve_eligibility.Knowledge | None = None,
) -> ProductionAdmissibility:
    """Admit a learner production unless a reveal preceded it in its window.

    The window is ``(since, produced_at]`` over reveals on this ITEM or anywhere
    in this LEARNING OBJECT — the same OR-widened target the coldness receipt
    scans, because a solution shown on a sibling item of the same LO is material
    exposure too. ``since`` defaults to open-ended: any reveal at all before the
    production contaminates it, which is the fail-closed reading.

    A routine full-answer display (:func:`is_routine_answer_display`) counts by
    its coverage instead (:mod:`learnloop.reveal_coverage`): stamped within
    :data:`ROUTINE_ANSWER_DISPLAY_COVERAGE` before the production, also before
    ``since``, and also when stamped after this reader's own clock,
    since the clock went back after it was written (a row is
    never invisible for that). A display stamped after the production and no
    later than now came after it and does not count. The one exception is the
    production's own self-grade disclosure: when ``production_id`` names the
    attempt that committed exactly the trace a disclosure froze (its retry key
    and trace hash, compared field by field: :func:`is_own_disclosure`),
    never by timestamp or prefix.

    ``read_at`` stands in for this reader's clock in that rule: a stored production judged later passes a
    persisted instant (when its own record was written), so the same database gives the same verdict whenever it is
    read. ``excluding_attempt_id``: reveals linked to that attempt (its own feedback, shown after it in the same
    second at the ledger's precision) never count against it. Both default to the live reading. ``exempt``: rows
    the caller's own rule attributes to the production itself (a delayed check's own self-grade disclosure, judged
    before its attempt exists), dropped like the production's own disclosure.

    ``knowledge``: the reveal verdicts the read applies. Unset, a production that is an attempt (``production_id``)
    is read as of itself, with the verdicts it recorded knowing when it was submitted, whenever it is read (a replay,
    a field-memory or placement read); any other production, live. ``read_at`` never bounds what was known.

    Best-effort by construction. A lookup that fails ADMITS, because refusing
    evidence on the strength of a database error would silently starve the lane
    while looking like a finding. Offline research passes ``strict=True`` to
    propagate lookup failures rather than report an unverified cold opportunity.
    """

    reveals = _production_reveals(
        repository, practice_item_id=practice_item_id, learning_object_id=learning_object_id, produced_at=produced_at,
        since=since, strict=strict, production_id=production_id, clock=clock, read_at=read_at,
        excluding_attempt_id=excluding_attempt_id, exempt=exempt, knowledge=knowledge)
    if not reveals:
        return ProductionAdmissibility(True, None)
    # Oldest first; the FIRST reveal is the one that broke independence, and
    # naming it makes the finding auditable back to a row instead of a window.
    first = reveals[0]
    # Summed in row order as it always was, not the read's correctly rounded
    # total: the two can differ in the last bit of the amount reported.
    total = sum(float(row.get("amount") or 0.0) for row in reveals)
    return ProductionAdmissibility(
        admissible=False,
        reason="post_reveal_not_independent",
        reveal_event_id=str(first.get("id") or "") or None,
        reveal_amount=total,
    )


def production_reveal_ids(repository: Repository, **kwargs: Any) -> tuple[str, ...]:
    """Every row :func:`production_admissibility` finds breaking independence, oldest first (it names the first): a
    record of exposure provenance names all of them. The same arguments, the same read."""

    return tuple(str(row.get("id")) for row in _production_reveals(repository, **kwargs) if row.get("id"))


def _production_reveals(
    repository: Repository,
    *,
    practice_item_id: str | None,
    learning_object_id: str | None = None,
    produced_at: str | None,
    since: str | None = None,
    strict: bool = False,
    production_id: str | None = None,
    clock: Clock | None = None,
    read_at: str | None = None,
    excluding_attempt_id: str | None = None,
    exempt: Callable[[Mapping[str, Any]], bool] | None = None,
    knowledge: serve_eligibility.Knowledge | None = None,
) -> list[Any]:
    if not produced_at or not (practice_item_id or learning_object_id):
        return []
    cutoff = routine_display_lapsed_before(produced_at)
    now_iso = read_at if read_at is not None else utc_now_iso(clock)
    try:
        own_key, own_trace = _production_trace(repository, production_id, practice_item_id)

        def counts(row: Mapping[str, Any]) -> bool:
            created_at = str(row.get("created_at") or "")
            # Routine displays by their coverage: also before ``since``,
            # and stamped after this reader's clock (the clock went back).
            seen = (created_at <= produced_at and (since is None or created_at > since)) or (
                is_routine_answer_display(row) and (created_at <= produced_at or created_at > max(produced_at, now_iso))
            )
            return (
                seen and not _lapsed_routine_display(row, cutoff) and not is_own_disclosure(row, own_key, own_trace)
                and not (excluding_attempt_id and str(row.get("attempt_id") or "") == excluding_attempt_id)
                and not (exempt is not None and exempt(row))
            )

        if knowledge is None:
            knowledge = serve_eligibility.repository_knowledge(repository, attempt_id=production_id)
        reveals = list(serve_eligibility.read_answer_shown(
            repository, practice_item_id=practice_item_id, learning_object_id=learning_object_id, rule=counts,
            knowledge=knowledge,
        ).rows)
    except Exception:  # pragma: no cover - defensive
        if strict:
            raise
        logger.warning(
            "reveal admissibility lookup failed for item %s",
            practice_item_id,
            exc_info=True,
        )
        return []
    return reveals


def _production_trace(
    repository: Repository, production_id: str | None, practice_item_id: str | None
) -> tuple[str | None, str | None]:
    """(retry key, trace) of the attempt ``production_id`` names on this item,
    the identity its own disclosure rows must match exactly; (None, None)
    without an id: no exemption (``serve_eligibility.attempt_submission``)."""

    return serve_eligibility.attempt_submission(repository, production_id, practice_item_id)


def repair_display_amounts(
    repair_suggestions: Sequence[Mapping[str, Any]] | None,
) -> list[tuple[str, float]]:
    """(repair id, declared reveal budget) for suggestions that reveal anything.

    ``answer_reveal_budget`` is what a repair lane *declares* it is licensed to
    show. Displaying the suggestion is when that licence is spent, so the budget
    is the honest debit — it was written by the grader that authored the repair,
    on the same 0..1 scale the ledger uses."""

    out: list[tuple[str, float]] = []
    for suggestion in repair_suggestions or []:
        if not isinstance(suggestion, Mapping):
            continue
        try:
            budget = float(suggestion.get("answer_reveal_budget") or 0.0)
        except (TypeError, ValueError):
            continue
        if budget <= 0:
            continue
        out.append((str(suggestion.get("id") or suggestion.get("repair_class_id") or ""), budget))
    return out


def record_repair_display_reveals(
    repository: Repository,
    *,
    attempt_id: str,
    practice_item_id: str | None,
    learning_object_id: str | None = None,
    repair_suggestions: Sequence[Mapping[str, Any]] | None = None,
    clock: Clock | None = None,
) -> int:
    """Debit the ledger for repair suggestions shown on a feedback screen.

    Called on the FIRST open of an attempt's feedback only. Re-reading the same
    suggestions does not reveal anything new, and charging every reopen would
    make an attentive learner look contaminated. Returns the number of rows
    written."""

    if not practice_item_id:
        return 0
    amounts = repair_display_amounts(repair_suggestions)
    if not amounts:
        return 0
    episode_id = reveal_episode_id(repository, practice_item_id)
    written = 0
    for repair_id, budget in amounts:
        row_id = record_reveal(
            repository,
            practice_item_id=practice_item_id,
            learning_object_id=learning_object_id,
            remediation_episode_id=episode_id,
            source_kind="repair_display",
            amount=budget,
            basis=f"repair_display:{repair_id}" if repair_id else "repair_display",
            attempt_id=attempt_id,
            clock=clock,
        )
        if row_id is not None:
            written += 1
    return written


def record_answer_display_reveal(
    repository: Repository,
    *,
    attempt_id: str,
    practice_item_id: str,
    learning_object_id: str | None = None,
    basis: str,
    clock: Clock | None = None,
) -> str | None:
    """Debit the ledger for the full expected answer shown after an attempt.

    Amount 1.0: the expected answer itself was shown. Linked to the committed
    attempt whose feedback showed it, and charged once per attempt and basis:
    the TUI's worked answer after an empty stuck answer (which never lapses)
    and a plain self-grade's committed disclosure. Once per basis, not per
    attempt, so a routine display that lapses never stands in for one that
    does not. The plain feedback screen, which shows the
    answer on every visit, charges each visit instead
    (:func:`record_feedback_answer_display_reveal`). Best effort, like every
    writer here: a failure is logged and the screen still shows the answer.
    """

    try:
        if any(
            row.get("basis") == basis
            for row in repository.reveal_events(attempt_id=attempt_id, source_kind="answer_display")
        ):
            return None
    except Exception:  # pragma: no cover - defensive
        logger.warning("answer-display reveal lookup failed for %s", attempt_id, exc_info=True)
        return None
    return record_reveal(
        repository,
        practice_item_id=practice_item_id,
        learning_object_id=learning_object_id,
        remediation_episode_id=reveal_episode_id(repository, practice_item_id),
        source_kind="answer_display",
        amount=1.0,
        basis=basis,
        attempt_id=attempt_id,
        clock=clock,
    )


@dataclass(frozen=True)
class DisplayReceipt:
    """A routine display row the ledger holds: its id, its stamp (ledger
    format), and whether it was already there (a retry of the same display)."""

    row_id: str
    recorded_at: str
    already_recorded: bool


class DisplayNotRecorded(Exception):
    """The display row could not be written: the screen must not show the
    answer on its strength, and retries under the same display id."""


def _record_routine_display(
    repository: Repository,
    *,
    basis: str,
    practice_item_id: str,
    learning_object_id: str | None,
    attempt_id: str | None,
    clock: Clock | None,
) -> DisplayReceipt:
    """Write one routine display row, or find it already written; raise
    :class:`DisplayNotRecorded` on any failure.

    Unlike the best-effort writers above, the screen gates the full answer on
    this row (it shows the answer only while a committed row covers it), so
    a failure is reported, never swallowed: an acknowledgement means a row
    is in the ledger. Idempotent per basis, which names the display."""

    try:
        rows = (
            repository.reveal_events(attempt_id=attempt_id, source_kind="answer_display")
            if attempt_id
            else repository.reveal_events(practice_item_id=practice_item_id, source_kind="answer_display")
        )
        existing = next((row for row in rows if row.get("basis") == basis), None)
        if existing is not None:
            return DisplayReceipt(str(existing["id"]), str(existing["created_at"]), True)
        created_at = utc_now_iso(clock)
        row_id = repository.insert_reveal_event(
            {
                "practice_item_id": practice_item_id,
                "learning_object_id": learning_object_id,
                "remediation_episode_id": reveal_episode_id(repository, practice_item_id),
                "source_kind": "answer_display",
                "amount": 1.0,
                "basis": basis,
                "attempt_id": attempt_id,
                "created_at": created_at,
            },
            clock=clock,
        )
    except Exception as exc:  # noqa: BLE001 - reported, never swallowed
        logger.warning("routine display %s was not recorded for item %s", basis, practice_item_id, exc_info=True)
        raise DisplayNotRecorded(basis) from exc
    return DisplayReceipt(str(row_id), created_at, False)


def record_feedback_answer_display_reveal(
    repository: Repository,
    *,
    attempt_id: str,
    practice_item_id: str,
    display_id: str,
    learning_object_id: str | None = None,
    surface: str = "desktop",
    clock: Clock | None = None,
) -> DisplayReceipt:
    """Record one display of the full answer on a feedback screen.

    The plain surface's feedback shows the expected answer on every visit, and
    it shows it only while a committed row covers it: the desktop
    writes a row under a new ``display_id`` before the answer first appears,
    whenever it comes back after its row's grace ran out, and at least every
    renewal interval while it stays on screen and in use
    (``apps/learnloop-tauri/src/screens/feedback/answerExposure.ts``). Each
    row counts within :data:`ROUTINE_ANSWER_DISPLAY_COVERAGE` of its stamp. A
    retry of the same display returns the row already written. Linked to the
    attempt, like every feedback display: it counts against the NEXT attempt.
    Raises :class:`DisplayNotRecorded` when nothing could be written.
    """

    return _record_routine_display(
        repository,
        basis=f"{FEEDBACK_FULL_ANSWER_BASIS}:{surface}:{display_id}",
        practice_item_id=practice_item_id,
        learning_object_id=learning_object_id,
        attempt_id=attempt_id,
        clock=clock,
    )


def record_self_grade_disclosure_display(
    repository: Repository,
    *,
    practice_item_id: str,
    submission_id: str,
    frozen_hash: str,
    display_id: str,
    learning_object_id: str | None = None,
    clock: Clock | None = None,
) -> DisplayReceipt:
    """Record one display of the key on a pending plain self-grade.

    Written while the draft is still pending, so every other production (an
    attempt in another window, an unaided answer on the learning object) is
    judged against it at once. The frozen trace's own commit is exempt
    (:func:`is_own_disclosure`): it was written before the key appeared,
    and the row carries the hash of that trace (``frozen_hash``) as the proof.
    Unlinked (the draft has no attempt yet); idempotent per display; raises
    :class:`DisplayNotRecorded` when nothing could be written.
    """

    return _record_routine_display(
        repository,
        basis=disclosure_basis(submission_id, frozen_hash, display_id),
        practice_item_id=practice_item_id,
        learning_object_id=learning_object_id,
        attempt_id=None,
        clock=clock,
    )


def record_self_grade_disclosure_reveal(
    repository: Repository,
    *,
    practice_item_id: str,
    submission_id: str,
    frozen_hash: str,
    learning_object_id: str | None = None,
    attempt_id: str | None = None,
    clock: Clock | None = None,
) -> str | None:
    """Debit the ledger for the full answer a plain self-grade showed.

    The desktop's plain self-grade shows the expected answer beside the
    learner's answer, and only after that whole trace was frozen in the
    session checkpoint (so the answer it grades was written before the answer
    was seen). The exposure is settled when the frozen draft is done with:

    * committed (``attempt_id``): the attempt that answered it links the row
      (:func:`record_answer_display_reveal`, once per retry key), as the
      feedback screen links its displays: it counts against the NEXT
      attempt, never against the trace frozen before it;
    * abandoned (no attempt under its retry key): an unlinked row stamped now,
      so a later attempt on the item, and a later production on the item or
      its learning object, was produced after the answer was seen.

    Either way it is a routine display (:data:`ROUTINE_ANSWER_DISPLAY_BASES`):
    it counts within :data:`ROUTINE_ANSWER_DISPLAY_COVERAGE`, and never against
    the draft's own commit (:func:`is_own_disclosure`). While the draft is
    pending, the key's display rows (:func:`record_self_grade_disclosure_display`)
    already count against every other production. Idempotent per
    retry key; best effort, like every writer here.
    """

    basis = disclosure_basis(submission_id, frozen_hash)
    if attempt_id:
        return record_answer_display_reveal(
            repository,
            attempt_id=attempt_id,
            practice_item_id=practice_item_id,
            learning_object_id=learning_object_id,
            basis=basis,
            clock=clock,
        )
    try:
        if any(
            row.get("basis") == basis
            for row in repository.reveal_events(practice_item_id=practice_item_id, source_kind="answer_display")
        ):
            return None
    except Exception:  # pragma: no cover - defensive
        logger.warning("self-grade disclosure lookup failed for %s", practice_item_id, exc_info=True)
        return None
    return record_reveal(
        repository,
        practice_item_id=practice_item_id,
        learning_object_id=learning_object_id,
        remediation_episode_id=reveal_episode_id(repository, practice_item_id),
        source_kind="answer_display",
        amount=1.0,
        basis=basis,
        clock=clock,
    )


def capture_eliciting_response(vault: Any, repository: Repository, **fields: Any) -> str | None:
    """The eliciting answer's submission record and its link to the causal report
    (``evidence_capture.at_eliciting_response``), offered here because the report's writer reaches this package
    through this module only, beside the independence read it takes in the same transaction."""

    from learnloop.attempts import evidence_capture

    return evidence_capture.at_eliciting_response(vault, repository, **fields)
