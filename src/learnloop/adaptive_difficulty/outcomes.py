"""The outcome categories: help-adjusted, ordinal, with an explicit censored class.

One definition of success is shared with the certification cold probe
(correctness >= 0.8) and the partial threshold with the ledger (0.40). The
forecast event everywhere (band, receipts, scoring, the update) is ``Y = 2``
on a first presentation that ends in a submitted, graded attempt.

**Help timing** ``h_t`` is a per-attempt label with an explicit ``unknown``:
ordinary hints keep only their total before the first-hint marker existed, so a hint with no
``first_hint_progress`` marker is ``unknown``, never "after work began". A
help-equivalent question is a practice-context tutor question bound to the
attempt that field reads as help (``hint_equivalent``, or a help type), timed
by its ``attempt_progress`` (or ``seconds_into_attempt = 0``).

**Primed attempts.** A presentation whose answer was exposed before it was
served (``pre_exposed``) is not a fresh presentation: excluded from the update
and from scoring. A primed attempt revealed during its bound presentation is
the censored factor ``{0, 1}`` (its correctness is never used). A primed
attempt with no bound presentation is excluded (its reveal's timing is unknown).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from learnloop.adaptive_difficulty import priors as P
from learnloop.adaptive_difficulty.model import CENSORED
from learnloop.delayed_completion import HELP_TYPES

NO_DRAFT = "no_draft"
DRAFT_STARTED = "draft_started"

NONE = "none"
BEFORE_WORK = "before_work"
AFTER_WORK = "after_work"
UNKNOWN = "unknown"

#: Update step 1 (with a deviation: hinted and "I don't know" answers are presentations too).
ELIGIBLE_TYPES = frozenset({"independent_attempt", "open_text", "diagnostic_probe", "exam_attempt", "hinted_attempt",
                            "dont_know"})


@dataclass(frozen=True)
class HelpQuestion:
    """A help-equivalent practice question bound to the attempt: its logged progress marker."""

    attempt_progress: str | None = None
    seconds_into_attempt: float | None = None

    @property
    def before_work(self) -> bool:
        return self.attempt_progress == NO_DRAFT or self.seconds_into_attempt == 0

    @property
    def after_work(self) -> bool:
        return self.attempt_progress == DRAFT_STARTED


@dataclass(frozen=True)
class AttemptFacts:
    correctness: float | None
    hints_used: int = 0
    first_hint_progress: str | None = None
    help_questions: tuple[HelpQuestion, ...] = field(default_factory=tuple)
    primed: bool = False
    pre_exposed: bool = False
    bound_presentation: bool = False
    #: An empty "I'm stuck" submission or an "I don't know" answer (a fail whatever its grade);
    #: a stuck learner who wrote an answer is not this (replay.forced_failure).
    stuck: bool = False


@dataclass(frozen=True)
class EligibilityAnswer:
    eligible: bool
    reason: str | None


@dataclass(frozen=True)
class Eligibility:
    score: EligibilityAnswer
    measure: EligibilityAnswer
    learn: EligibilityAnswer
    category: int | None

    @classmethod
    def resolved(cls, eligible: bool, reason: str | None, category: int | None, *,
                 bound_presentation: bool) -> Eligibility:
        """The predecessor's resolved event, without adding fields to its fingerprint."""

        answer = EligibilityAnswer(eligible, reason)
        score = answer if bound_presentation else EligibilityAnswer(False, "no_bound_presentation")
        return cls(score, answer, answer, category)


def eligibility(*, attempt_type: str, first_surface: bool, held: bool, unassessed: bool,
                zero_mass: bool, inputs_excluded: bool, facts: AttemptFacts | None,
                bound_presentation: bool) -> Eligibility:
    """The predecessor's three answers, with its exclusion precedence and its repeat exclusion intact.

    The loader supplies current corrections through its material view. It takes the surface
    before calling this function, even for an ineligible grade. ``facts`` may be absent only
    when an earlier gate excludes the attempt. Receipt validity remains the scorer's gate;
    historical inputs can still score, and repeats still neither score, measure nor learn.
    """

    reason = None
    value = None
    if attempt_type not in ELIGIBLE_TYPES:
        reason = "attempt_type"
    elif not first_surface:
        reason = "repeat_surface"
    elif held:
        reason = "held_for_review"
    elif unassessed:
        reason = "unassessed"
    elif zero_mass:
        reason = "zero_mass"
    elif inputs_excluded:
        reason = "inputs_excluded"
    else:
        if facts is None:
            raise ValueError("an admitted attempt needs outcome facts")
        value = category(facts)
        if value is None:
            reason = "pre_exposed" if facts.pre_exposed else "primed_unbound"
    return Eligibility.resolved(reason is None, reason, value, bound_presentation=bound_presentation)


def help_timing(facts: AttemptFacts) -> str:
    hints = int(facts.hints_used or 0) > 0
    questions = tuple(facts.help_questions)
    if not hints and not questions:
        return NONE
    if (hints and facts.first_hint_progress == NO_DRAFT) or any(q.before_work for q in questions):
        return BEFORE_WORK
    hint_after = (not hints) or facts.first_hint_progress == DRAFT_STARTED
    if hint_after and all(q.after_work for q in questions):
        return AFTER_WORK
    return UNKNOWN


def category(facts: AttemptFacts) -> int | None:
    """``2``, ``1``, ``0``, :data:`CENSORED`, or None when the attempt is excluded."""

    if facts.pre_exposed:
        return None
    if facts.primed:
        return CENSORED if facts.bound_presentation else None
    if facts.stuck:
        return 0
    if facts.correctness is None:
        return None
    y = float(facts.correctness)
    timing = help_timing(facts)
    if timing == BEFORE_WORK:
        return 0
    if y >= P.SUCCESS:
        return {NONE: 2, AFTER_WORK: 1, UNKNOWN: CENSORED}[timing]
    if y >= P.PARTIAL and timing == NONE:
        return 1
    return 0


def unassisted_success(category_value: int | None) -> float | None:
    """The binary event: 1 for ``Y = 2``, 0 otherwise; None when excluded. Any help, or a
    reveal during the presentation, makes it 0."""

    if category_value is None:
        return None
    return 1.0 if category_value == 2 else 0.0


def help_questions_from_rows(rows: Iterable[dict]) -> tuple[HelpQuestion, ...]:
    questions = []
    for row in rows:
        if row.get("context") != "practice":
            continue
        if not (bool(row.get("hint_equivalent")) or row.get("question_type") in HELP_TYPES):
            continue
        seconds = row.get("seconds_into_attempt")
        questions.append(HelpQuestion(row.get("attempt_progress"), float(seconds) if seconds is not None else None))
    return tuple(questions)


__all__ = [
    "AFTER_WORK",
    "AttemptFacts",
    "BEFORE_WORK",
    "DRAFT_STARTED",
    "ELIGIBLE_TYPES",
    "Eligibility",
    "EligibilityAnswer",
    "HELP_TYPES",
    "HelpQuestion",
    "NONE",
    "NO_DRAFT",
    "UNKNOWN",
    "category",
    "eligibility",
    "help_questions_from_rows",
    "help_timing",
    "unassisted_success",
]
