"""Tutor Q&A ("ask"): classified learner questions in three contexts.

Design decisions (agreed spec):

- **Uncertainty is read-side.** Questions never write facet_uncertainty rows or
  touch mastery means. Because ``question_events`` persist, the effect is
  derivable at read time: ``mastery_diagnostic_view`` folds recent unresolved
  questions about a facet into that facet's displayed uncertainty/state as a
  bounded bump (see ``facet_diagnostics.unresolved_question_facet_counts``).
  This is simpler than a write-side update, cannot drift from a
  rebuild-derived-state replay, and reaches every consumer of the diagnostic
  view (facet radar, diagnostics) without new plumbing.
- **Hint equivalence.** Substantive questions (prerequisite, mechanism,
  strategy) about a bound practice item are hint-equivalents; clarification,
  verification, and other are free. This follows the ITEM, not the surface —
  a feedback-screen question counts for the next attempt exactly as a
  mid-attempt one does. The sidecar submit path counts hint-equivalent
  question events for the (practice item, session) newer than the previous
  attempt on the item and adds them to the UI hint count, flowing through the
  existing hint dampening / FSRS rating caps.
- **Reveal accounting.** Every answer about a bound item is scored for how
  much of the expected answer it exposed (``answer_leak_overlap``) and, when
  that is non-zero, debited to the cross-channel ``reveal_events`` ledger
  (migration 154). The submit path sums the ledger since the last attempt and
  auto-primes an attempt whose answer was substantially given away, so a
  revealed item cannot be re-recorded as clean unassisted evidence. Source
  spans chosen by retrieval (Slice 2 T6) are a second channel: the learner can
  open a cited span, so a cited span's overlap with the expected answer
  (``span_answer_overlap``, which also measures short answers) is debited too.
- **Guardrails.** The practice prompt forbids stating the answer, completing
  the derivation, or confirming/denying the learner's approach; verification
  questions are deflected with a guiding question. A post-hoc leak check flags
  (never blocks) answers that overlap the expected answer.
- **Two-phase persistence.** The question row is inserted with
  ``answer_status='pending'`` before the provider call (and, outside the
  reader, before any source retrieval) and updated to
  ``answered`` (with classification) or ``failed`` after. Asking is
  elicitation evidence about the learner's knowledge state, so a tutor outage
  must not erase the question. Only ``answered`` turns consume the Q&A budget
  or appear in transcripts/threads; each turn records a ``tutor_qa``
  agent_run for observability.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from learnloop import confidence_events
from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.content.sources.exam_material import (
    HELD_REFUSALS, held_item, held_out_among, held_out_refusal, surface_material,
)
from learnloop.ai.transport import OperationClient, execute_structured_operation
from learnloop.tutor.ai_contracts import (
    READER_GOAL_SUFFIX,
    READER_LEARNER_STATE_SUFFIX,
    READER_TUTOR_EXPLORABLE_PROMPT_VERSION,
    READER_TUTOR_EXPLORABLE_SHOW_ME_PROMPT_VERSION,
    READER_TUTOR_EXPLORABLE_SHOW_ME_TOOLS_PROMPT_VERSION,
    READER_TUTOR_EXPLORABLE_TOOLS_PROMPT_VERSION,
    READER_TUTOR_PROMPT_VERSION,
    READER_TUTOR_SHOW_ME_PROMPT_VERSION,
    READER_TUTOR_SHOW_ME_TOOLS_PROMPT_VERSION,
    READER_TUTOR_TOOLS_PROMPT_VERSION,
    TUTOR_QA_PROMPT_VERSION,
    TUTOR_QA_ANSWER_MODE_SUFFIX,
    TUTOR_QA_TOOLS_PROMPT_VERSION,
    ReaderTutorAnswer,
    ReaderTutorAnswerWithTools,
    ReaderTutorExplorableAnswer,
    ReaderTutorExplorableAnswerWithTools,
    ReaderTutorExplorableQAContext,
    ReaderTutorExplorableShowMeAnswer,
    ReaderTutorExplorableShowMeAnswerWithTools,
    ReaderTutorExplorableShowMeQAContext,
    ReaderTutorQAContext,
    ReaderTutorShowMeAnswer,
    ReaderTutorShowMeAnswerWithTools,
    ReaderTutorShowMeQAContext,
    TutorAnswer,
    TutorAnswerWithTools,
    TutorQAContext,
    tutor_context_payload,
    tutor_qa_prompt,
    reader_goal_on,
    reader_learner_state_on,
)
from learnloop.router_objective import question_state
from learnloop.tutor import reader_modes
from learnloop.config.schema import TutorQAConfig
from learnloop.algorithm_versions import reveal_verdicts_judged
from learnloop.data_capture.gates import objective_receipts_on
from learnloop.db.repositories import Repository
from learnloop.ids import new_ulid
from learnloop.substrate.passage_spans import write_through_question_events
from learnloop.ai.runs import finish_agent_run
from learnloop.ai.spend import is_subscription_transport
from learnloop.tutor.context_delivery import (
    MAX_REFERENCES,
    NEIGHBOUR_RADIUS,
    PREDECESSOR_RADIUS,
    PREVIEW_CHARS,
    SPAN_CHARS,
    BlockFilter,
    BlockSource,
    References,
    apply_budget,
    follow_references,
    hydrate,
    neighbour_order,
    notable,
    passage_label,
    predecessor_cut,
    predecessor_window,
)
from learnloop.learner.assessment_contracts import snapshot_for_presentation
from learnloop.learner.facet_diagnostics import required_facets, scope_facets
from learnloop.attempts.reveal_ledger import reveal_episode_id
from learnloop.source_retrieval.display_accounting import record_tutor_display
from learnloop.vault.loader import add_note
from learnloop.vault.models import LoadedVault, PracticeItem
from learnloop.vault.required_method import presented_prompt

logger = logging.getLogger(__name__)

QUESTION_CONTEXTS = ("library", "practice", "feedback", "reader")

# Slice 2 T6 injection seams (the adapter supplies learnloop.source_retrieval's).
# A span provider returns (spans or None to keep the linked spans, a manifest or
# None); a suggester returns labelled LO suggestions for a reader span.
SourceSpanProvider = Callable[..., tuple[list[dict[str, Any]] | None, dict[str, Any] | None]]
LearningObjectSuggester = Callable[..., list[dict[str, Any]]]
# Tutor delivery fixes (Codex review F1): the rules a numbered block cited by a
# learning object's linked span passes, built per question as
# ``(vault, repository, *, context, learning_object_ids, item) -> BlockFilter``
# (``source_retrieval.tutor.linked_reference_filter``: the teaching scope with
# the item's exclusions). Without it a linked span's references are not
# followed (fail closed).
LinkedReferenceFilter = Callable[..., BlockFilter]

# U-033 (§7.6): per-ask reader answer modes. answer_directly is the launch default.
READER_ANSWER_MODES = ("answer_directly", "help_me_reason", "ask_me_first")
READER_ANSWER_MODE_DEFAULT = "answer_directly"

#: Reader CA2 (ux_reader_compare_ask_v1 §7.4, §15 Q5): the help style IS Ask's
#: answer mode, one vocabulary on every host (``ask.panel_enabled``).
HELP_STYLE_ANSWER_MODES: dict[str, str] = {
    "let_me_struggle": "ask_me_first",
    "balanced": "help_me_reason",
    "guide_me": "answer_directly",
}
#: The label an answer carries for the mode it was written in (§7.4).
ANSWER_MODE_LABELS: dict[str, str] = {
    "ask_me_first": "asking you first",
    "help_me_reason": "helping you reason",
    "answer_directly": "answering directly",
}
#: The contexts whose answer mode the help style sets (the library and capture
#: contexts keep today's answer until a later phase moves them, §13).
HELP_STYLE_MODE_CONTEXTS = ("practice", "feedback", "reader")


def ask_panel_enabled(vault: LoadedVault) -> bool:
    """Reader CA2's presentation switch (``ask.panel_enabled``): off, Ask is
    exactly as before (the overlay, the Reader's per-source mode, no mode in
    the practice prompt, the practice thread and budget of B3)."""

    return bool(getattr(getattr(vault.config, "ask", None), "panel_enabled", False))


def help_style_answer_mode(help_style: str | None) -> str:
    """The answer mode a help style asks for (unknown: *balanced*'s)."""

    return HELP_STYLE_ANSWER_MODES.get(str(help_style or ""), HELP_STYLE_ANSWER_MODES["balanced"])


def request_tutor_answer(
    client: OperationClient,
    context: TutorQAContext,
    *,
    tools: bool = False,
) -> TutorAnswer:
    """Run the feature-owned tutor-Q&A operation (``tools``: S4's request field;
    a :class:`ReaderTutorQAContext`: RW1c's three answer modes)."""

    return execute_structured_operation(
        client,
        purpose="tutor_qa",
        prompt=tutor_qa_prompt(context, tools=tools),
        result_model=_answer_model(context, tools=tools),
        legacy_capability="tutor_qa",
        legacy_context=context,
    )


def _answer_model(context: TutorQAContext, *, tools: bool) -> type[TutorAnswer]:
    # RW5d P1: with show me on, the answer may also carry a figure goal.
    if isinstance(context, ReaderTutorExplorableShowMeQAContext):
        return ReaderTutorExplorableShowMeAnswerWithTools if tools else ReaderTutorExplorableShowMeAnswer
    if isinstance(context, ReaderTutorShowMeQAContext):
        return ReaderTutorShowMeAnswerWithTools if tools else ReaderTutorShowMeAnswer
    if isinstance(context, ReaderTutorExplorableQAContext):
        # RW5b: with figure offers on, the answer judges its cited equation and figure blocks.
        return ReaderTutorExplorableAnswerWithTools if tools else ReaderTutorExplorableAnswer
    if isinstance(context, ReaderTutorQAContext):
        return ReaderTutorAnswerWithTools if tools else ReaderTutorAnswer
    return TutorAnswerWithTools if tools else TutorAnswer


def _prompt_version(context: TutorQAContext, *, tools: bool) -> str:
    version = _base_prompt_version(context, tools=tools)
    if reader_learner_state_on(context):
        # Learner-blindness relax: the Reader context carries the learner state.
        version = version + READER_LEARNER_STATE_SUFFIX
    if reader_goal_on(context):
        # The workbench companion's goal in view.
        version = version + READER_GOAL_SUFFIX
    return version


def _base_prompt_version(context: TutorQAContext, *, tools: bool) -> str:
    if isinstance(context, ReaderTutorExplorableShowMeQAContext):
        return (READER_TUTOR_EXPLORABLE_SHOW_ME_TOOLS_PROMPT_VERSION if tools
                else READER_TUTOR_EXPLORABLE_SHOW_ME_PROMPT_VERSION)
    if isinstance(context, ReaderTutorShowMeQAContext):
        return READER_TUTOR_SHOW_ME_TOOLS_PROMPT_VERSION if tools else READER_TUTOR_SHOW_ME_PROMPT_VERSION
    if isinstance(context, ReaderTutorExplorableQAContext):
        return READER_TUTOR_EXPLORABLE_TOOLS_PROMPT_VERSION if tools else READER_TUTOR_EXPLORABLE_PROMPT_VERSION
    if isinstance(context, ReaderTutorQAContext):
        return READER_TUTOR_TOOLS_PROMPT_VERSION if tools else READER_TUTOR_PROMPT_VERSION
    version = TUTOR_QA_TOOLS_PROMPT_VERSION if tools else TUTOR_QA_PROMPT_VERSION
    if context.context in ("practice", "feedback") and context.answer_mode:
        # Reader CA2: answered in a help-style mode (the prompt says so too).
        version = version + TUTOR_QA_ANSWER_MODE_SUFFIX
    return version


def _record_explorable_verdicts(repository: Repository, event_id: str, answer: Any, *, model: str | None,
                                prompt_version: str, clock: Clock | None) -> None:
    """RW5b (Codex review F3): the tutor's ``explorable`` verdicts, one
    ``judgment_ledger`` row per judged block (task ``figure_explorable``), as
    every LLM verdict is. The press reads its offer back from these rows and
    the stored view together. Bookkeeping: a failure is logged, never raised,
    and costs the learner only that answer's offers."""

    from learnloop.ai.execution import content_key
    from learnloop.db.stores.judgments import append_judgment
    from learnloop.db.stores.practice_index import judgments_by_ids
    from learnloop.figure_admission import TUTOR_EXPLORABLE_TASK, explorable_yes, tutor_explorable_judgment_id

    judged: dict[tuple[str, str], str] = {}
    for entry in list(getattr(answer, "explorable", None) or ())[:40]:
        key = (str(getattr(entry, "extraction_id", "") or ""), str(getattr(entry, "span_id", "") or ""))
        if all(key) and key not in judged:
            judged[key] = "yes" if explorable_yes(getattr(entry, "explorable", None)) else "no"
    if not judged:
        return
    try:
        with repository.connection() as connection:
            ids = {key: tutor_explorable_judgment_id(event_id, *key) for key in judged}
            existing = judgments_by_ids(connection, list(ids.values()))
            for key, verdict in judged.items():
                if ids[key] in existing:
                    continue
                append_judgment(
                    connection, id=ids[key], task=TUTOR_EXPLORABLE_TASK, left_kind="question_event",
                    left_id=str(event_id), right_kind="source_span", right_id=f"{key[0]}:{key[1]}", judge="llm",
                    judge_model=model or "unspecified", prompt_version=prompt_version,
                    # The input only (fix round 2, F10): an owner or verifier
                    # label on the same answer and block pairs with this row
                    # (ai/agreement.py matches on input_hash); the verdict is
                    # the row's verdict, and its rationale says it.
                    input_hash=content_key([prompt_version, str(event_id), *key])[:40], verdict=verdict,
                    score=1.0 if verdict == "yes" else 0.0, rationale=json.dumps({"explorable": verdict}),
                    created_at=utc_now_iso(clock))
    except Exception as exc:  # noqa: BLE001 - offers are optional
        logger.warning("tutor explorable verdicts not recorded: %s", type(exc).__name__)


def _record_figure_goal(repository: Repository, event_id: str, goal: Mapping[str, Any], *, model: str | None,
                        prompt_version: str, clock: Clock | None) -> None:
    """RW5d P1 (Codex review F6): the tutor's figure goal is an LLM judgment
    (a figure would help this question), so it gets its ``judgment_ledger``
    row as RW5b's ``explorable`` verdicts do: task ``figure_goal_offer``, the
    model and prompt version, the input's identity (prompt version and the
    answer's event) and, as its right id, the goal's digest (its text and its
    grounding keys). Idempotent (the id is derived from the answer). The press
    reads it back; without it the goal is not offered. Bookkeeping: a failure
    is logged, never raised, and costs the learner only that answer's button."""

    from learnloop.ai.execution import content_key
    from learnloop.db.stores.judgments import append_judgment
    from learnloop.db.stores.practice_index import judgments_by_ids
    from learnloop.figure_admission import (
        FIGURE_GOAL_OFFERED,
        TUTOR_FIGURE_GOAL_TASK,
        figure_goal_digest,
        tutor_figure_goal_judgment_id,
    )

    text, keys = goal.get("text"), [list(key) for key in goal.get("span_keys") or ()]
    if not str(text or "").strip():
        return
    found_id = tutor_figure_goal_judgment_id(event_id)
    try:
        with repository.connection() as connection:
            if found_id in judgments_by_ids(connection, [found_id]):
                return
            append_judgment(
                connection, id=found_id, task=TUTOR_FIGURE_GOAL_TASK, left_kind="question_event",
                left_id=str(event_id), right_kind="figure_goal", right_id=figure_goal_digest(text, keys),
                judge="llm", judge_model=model or "unspecified", prompt_version=prompt_version,
                input_hash=content_key([prompt_version, str(event_id)])[:40], verdict=FIGURE_GOAL_OFFERED,
                score=1.0, rationale=json.dumps({"figure_goal": str(text), "span_keys": keys}, sort_keys=True),
                created_at=utc_now_iso(clock))
    except Exception as exc:  # noqa: BLE001 - the goal button is optional
        logger.warning("tutor figure goal not recorded: %s", type(exc).__name__)


def tutor_show_me_enabled(vault: LoadedVault) -> bool:
    """RW5d P1: the Reader tutor may write an optional ``figure_goal`` whenever
    it judges ``explorable`` (:func:`tutor_explorable_enabled`); off, its prompt
    and output are RW1c's (G-SM7)."""

    return tutor_explorable_enabled(vault)


def tutor_explorable_enabled(vault: LoadedVault) -> bool:
    """RW5b: the Reader tutor judges ``explorable`` on cited equation and
    figure blocks only while figures are on and RW1c's offers (the buttons
    under an answer, where "make this explorable" shows) are on."""

    from learnloop.figure_admission import figures_enabled

    section = getattr(vault.config, "reader_tutor", None)
    return figures_enabled(vault) and bool(getattr(section, "offers_enabled", False))


def reader_span_key(extraction_id: str, span_id: str) -> str:
    """The persistence/budget key for a reader exchange: one source block span.

    Reader Ask anchors to source block ids from the ingest structure (§7.6), so a
    reader exchange is keyed by its span rather than a vault note. The key is
    stored in ``question_events.note_id`` (a distinct ``reader`` context, so it
    never collides with library note ids) which gives per-span budgeting and
    per-span exchange history for free through the existing store."""

    return f"span:{extraction_id}/{span_id}"

# question_type → counts as a hint. Substantive content help is a hint;
# clarifying the prompt, asking "am I right?" (which the tutor deflects), or
# off-topic chatter is not.
HINT_EQUIVALENT_TYPES = frozenset({"prerequisite", "mechanism", "strategy"})

_LEAK_MIN_TOKENS = 3
_LEAK_OVERLAP_THRESHOLD = 0.8

# ING M8 (§9.2): total source-span citations offered to one tutor turn. Bounded so
# the grading/tutor context does not grow with source count (KM §12.9).
_MAX_CITATION_SPANS = 4
# A multi-block reader selection may legitimately cover more blocks than the
# neighbour-window citation cap — bounded separately so a selected exercise
# list arrives whole without unbounding the manifest.
_MAX_SELECTION_SPANS = 8
#: ``tutor_qa.context_token_budget``'s default, for callers without a vault config.
DEFAULT_CONTEXT_TOKEN_BUDGET: int = TutorQAConfig.model_fields["context_token_budget"].default


class TutorQAError(ValueError):
    pass


class HeldOutMaterialRefused(TutorQAError):
    """A Reader question about held-out material (exam protection, 2026-10-13):
    refused before anything is written or sent, with the learner-facing reason."""


class HeldForAssessment(TutorQAError):
    """A question about an item an assessment holds (``exam_material.held_items``: an exam item, or a lesson's delayed
    check until it is answered): no help of any kind, so refused before anything is written or sent."""

    def __init__(self, message: str, *, kind: str) -> None:
        super().__init__(message)
        self.kind = kind


def refuse_held_item(repository: Repository, item: PracticeItem | None) -> None:
    """Raise :class:`HeldForAssessment` when an assessment holds ``item``. Every place this module puts an item's stem,
    key or rubric into a model's context asks it first, so an exam item's question goes out no more than a check's
    (it used to go out "cold", key and rubric included)."""

    kind = held_item(repository, item.id) if item is not None else None
    if kind is not None:
        raise HeldForAssessment(HELD_REFUSALS[kind], kind=kind)


@dataclass(frozen=True)
class QuestionLimitReached(Exception):
    context: str
    limit: int
    used: int

    def __str__(self) -> str:
        return (
            f"Question limit reached for this {self.context} context "
            f"({self.used}/{self.limit})."
        )


def practice_thread_events(
    repository: Repository, *, practice_item_id: str | None, session_id: str | None,
    submission_id: str | None = None, workbench_session_id: str | None = None,
    aliases: AttemptAliases | None = None,
) -> list[dict[str, Any]]:
    """The practice Ask thread of the attempt being composed: the answered
    practice questions on (item, session) asked since the item's last
    attempt (owner capture 2026-10-25, B3). ``aliases``: the attempt's other
    identities (:class:`AttemptAliases`), read as its own.

    The window is the one a question is counted in as a hint
    (:func:`hint_equivalents_for_submission`: after the item's most recent
    attempt), so the thread the learner sees, the turns the tutor is given
    and the budget are this attempt's. A question asked on an earlier
    serving stays on record (its evidence, its saved note, its promotion)
    and in the feedback and history views; it is no longer shown or sent as
    if it were this attempt's conversation."""

    events = repository.question_events(
        context="practice",
        practice_item_id=practice_item_id,
        # Codex review F6: an unfinished workbench is one attempt whichever
        # host (and practice session) it is worked in; its key, not the
        # session, says which questions are its.
        session_id=None if workbench_session_id or (aliases and aliases.workbench_session_ids) else session_id,
        answer_status="answered",
    )
    if not practice_item_id:
        return events
    attempts = repository.list_recent_attempts_by_practice_item(practice_item_id, limit=1)
    since = attempts[0]["created_at"] if attempts else None
    windowed = [event for event in events if since is None or str(event["created_at"]) > str(since)]
    if submission_id is None and workbench_session_id is None:
        return windowed
    # Reader CA2 (K5): the thread is the attempt's, keyed by its submission id
    # (the key the hint service counts by). A question asked under another
    # key is another serving's, even in the same window (the item skipped and
    # served again); a question recorded before CA2 carries no key and keeps
    # the window's rule (in its session). Astra batch review: with the
    # attempt's other identities (the answer box's draft handed into Work in
    # Steps and resumed in the Reader), one thread and one budget.
    submission_ids = {submission_id} - {None} | set(aliases.submission_ids if aliases else ())
    workbench_ids = {workbench_session_id} - {None} | set(aliases.workbench_session_ids if aliases else ())
    return [event for event in windowed
            if _key_in(event, submission_ids, workbench_ids, session_id=session_id)]


@dataclass(frozen=True)
class AttemptAliases:
    """The other identities of the one attempt in progress a practice
    question names (Astra batch review, Medium): the answer box's draft keys
    handed into Work in Steps and the workbenches they were handed into, as
    the caller resolved them (``reader.workbench.attempt_identities``; this
    module never reads the workbench, contract W1). Read time only: every
    question row keeps the key it was asked under."""

    submission_ids: frozenset[str] = frozenset()
    workbench_session_ids: frozenset[str] = frozenset()


def _key_in(event: Mapping[str, Any], submission_ids: frozenset[str] | set[str],
            workbench_ids: frozenset[str] | set[str], *, session_id: str | None) -> bool:
    key = attempt_key_of(event)
    if not key:
        return session_id is None or event.get("session_id") == session_id
    return key.get("submission_id") in submission_ids or key.get("workbench_session_id") in workbench_ids


def attempt_key_of(event: Mapping[str, Any]) -> dict[str, Any]:
    """The attempt key a practice question was asked under (Reader CA2,
    ``source_context.attempt_key``), or ``{}`` for one recorded before it."""

    key = (event.get("source_context") or {}).get("attempt_key")
    return dict(key) if isinstance(key, Mapping) else {}


#: keep: a display bound on *earlier on this question* (the attempts listed,
#: newest first), a guardrail on how much history one panel loads, not a
#: model or decision parameter.
EARLIER_THREADS_LIMIT = 20


def earlier_threads(
    vault: LoadedVault, repository: Repository, *, practice_item_id: str, limit: int = EARLIER_THREADS_LIMIT,
) -> list[dict[str, Any]]:
    """Reader CA2 (§7.3, K6): the item's earlier attempts' help, newest first,
    read-only and never current. Each entry is one attempt with something to
    show: its date and how it ended (``outcome``, the evidence vocabulary),
    the questions asked during it (practice questions in its window, after
    the previous attempt on the item and at or before it) and on its feedback
    screen, and the hints it took. Nothing here enters any model context: it
    is a read for the learner (C6). Whether opening it costs a hint is the
    caller's (before Submit one hint-equivalent, after it free; absent on a
    cold check)."""

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return []
    attempts = repository.list_recent_attempts_by_practice_item(practice_item_id, limit=limit + 1)
    rubric = vault.rubric_for_item(item)
    max_points = rubric.max_points if rubric is not None else None
    asked = repository.question_events(practice_item_id=practice_item_id, answer_status="answered")
    entries: list[dict[str, Any]] = []
    for index, attempt in enumerate(attempts[:limit]):
        previous = attempts[index + 1]["created_at"] if index + 1 < len(attempts) else None
        at = str(attempt["created_at"])
        exchanges = [
            event for event in asked
            if (event.get("context") == "practice" and str(event["created_at"]) <= at
                and (previous is None or str(event["created_at"]) > str(previous)))
            or (event.get("context") == "feedback" and event.get("attempt_id") == attempt["id"])
        ]
        hints = _attempt_hints(repository, item, str(attempt["id"]))
        if not exchanges and not hints:
            continue
        entries.append({
            "attempt_id": attempt["id"],
            "at": at,
            "outcome": _attempt_outcome(attempt, max_points),
            "exchanges": [
                {
                    "event_id": event["id"],
                    "context": event["context"],
                    "question_md": event["question_md"],
                    "answer_md": delivered_answer_md(event),
                    "question_type": event.get("question_type"),
                    "hint_equivalent": bool(event.get("hint_equivalent")),
                    "created_at": event["created_at"],
                }
                for event in exchanges
            ],
            "hints": hints,
        })
    return entries


def _attempt_outcome(attempt: Mapping[str, Any], max_points: int | None) -> dict[str, Any]:
    """How an attempt ended, in the evidence vocabulary: left unfinished, with
    help, or on your own (no correctness cut: the score is shown as it is)."""

    attempt_type = str(attempt.get("attempt_type") or "")
    answer = str(attempt.get("learner_answer_md") or "").strip()
    assisted = int(attempt.get("hints_used") or 0) > 0 or bool(attempt.get("primed")) \
        or attempt_type == "hinted_attempt"
    if attempt_type == "dont_know" or (bool(attempt.get("declared_stuck")) and not answer):
        label = "left unfinished"
    elif assisted:
        label = "with help ◌"
    else:
        label = "on your own ●"
    return {"label": label, "assisted": assisted, "rubric_score": attempt.get("rubric_score"),
            "max_points": max_points}


def _attempt_hints(repository: Repository, item: Any, attempt_id: str) -> list[dict[str, Any]]:
    """The hints an attempt took (``help_assists`` rows shown and attached to
    it), in order; an authored reveal's text is the item's own hint."""

    try:
        with repository.connection() as connection:
            rows = connection.execute(
                "SELECT hint_kind, level, body_md, authored_index, shown_at, requested_at FROM help_assists "
                "WHERE attempt_id = ? AND shown = 1 AND assist_kind = 'hint' ORDER BY requested_at, id",
                (attempt_id,),
            ).fetchall()
    except Exception:  # noqa: BLE001 - a vault before help_assists shows no hints
        return []
    hints: list[dict[str, Any]] = []
    authored = list(getattr(item, "hints", None) or [])
    for row in rows:
        body = row["body_md"]
        index = row["authored_index"]
        if body is None and index is not None and 0 <= int(index) < len(authored):
            body = authored[int(index)]
        if not body:
            continue
        hints.append({"kind": row["hint_kind"], "level": row["level"], "body_md": body,
                      "at": row["shown_at"] or row["requested_at"]})
    return hints


def question_usage(
    vault: LoadedVault,
    repository: Repository,
    *,
    context: str,
    practice_item_id: str | None = None,
    attempt_id: str | None = None,
    note_id: str | None = None,
    session_id: str | None = None,
    clock: Clock | None = None,
    submission_id: str | None = None,
    workbench_session_id: str | None = None,
    metered: bool = True,
    aliases: AttemptAliases | None = None,
) -> tuple[int, int | None]:
    """(used, limit) for one Q&A budget window.

    practice: per attempt (the attempt's thread); feedback: per attempt;
    library: per note per UTC day.

    Practice is PER ATTEMPT (owner decisions 2026-10-26, restoring owner
    capture 2026-10-25 B3's rule over Reader CA2's K5 per-item, per-UTC-day
    bound): each attempt gets its own ``max_questions_practice``, counted over
    the same thread its tutor is given (:func:`practice_thread_events`). With
    the Ask panel on, the thread is keyed by the attempt's ``submission_id``
    (or the unfinished workbench the server names), so a new serve of the
    item starts a fresh budget as it starts a fresh thread, and a question on
    a subscription route (Codex, the ChatGPT plan: ``metered`` False) has no
    request bound at all, so ``limit`` is None (Codex review F8, kept by the
    owner 2026-10-26; Slice A plan §5 rule 6: its cost is estimated from the
    agent run's token usage, never a physical-request cap). The cap applies
    on metered routes."""

    config = vault.config.tutor_qa
    # Only answered turns consume budget: a provider failure (answer_status
    # 'failed'/'pending') keeps the question on record without charging for it.
    if context == "practice":
        # Owner capture 2026-10-25 (B3), kept by the owner 2026-10-26: the
        # budget is the current attempt's, as its thread is.
        keyed = ask_panel_enabled(vault)
        used = len(practice_thread_events(
            repository, practice_item_id=practice_item_id, session_id=session_id,
            submission_id=submission_id if keyed else None,
            workbench_session_id=workbench_session_id if keyed else None,
            aliases=aliases if keyed else None,
        ))
        return used, (config.max_questions_practice if metered or not keyed else None)
    if context == "feedback":
        used = repository.count_question_events(
            context="feedback", attempt_id=attempt_id, answer_status="answered"
        )
        return used, config.max_questions_feedback
    if context == "library":
        now = parse_utc(utc_now_iso(clock))
        day_start = now.strftime("%Y-%m-%dT00:00:00Z")
        used = repository.count_question_events(
            context="library", note_id=note_id, since=day_start, answer_status="answered"
        )
        return used, config.max_questions_library
    if context == "reader":
        # Per source span (note_id carries the reader_span_key) per UTC day.
        now = parse_utc(utc_now_iso(clock))
        day_start = now.strftime("%Y-%m-%dT00:00:00Z")
        used = repository.count_question_events(
            context="reader", note_id=note_id, since=day_start, answer_status="answered"
        )
        return used, config.max_questions_reader
    raise TutorQAError(f"Unknown question context {context!r}")


def _record_dialogue_causal_signals(
    vault: LoadedVault,
    repository: Repository,
    *,
    answer: Any,
    attempt_id: str | None,
    practice_item_id: str | None,
    question_event_id: str,
    remediation_episode_id: str | None,
    leak_overlap: float,
    model: str | None = None,
    clock: Clock | None = None,
) -> None:
    """Fold what the learner's question revealed back into the causal record.

    Fires only for a question stamped with a remediation episode: outside a
    repair there is no open causal question for the answer to bear on, and
    minting hypotheses off ordinary library browsing would fill the substrate
    with claims nothing will ever test.

    Two signals, and they are admitted on opposite grounds:

    * ``embedded_prediction`` is a falsifiable expectation the learner's own
      question asserted. It is admissible however much has been revealed — the
      question predates the answer to it, and exposure cannot reach backwards
      into a sentence already typed.
    * ``new_candidate_cause`` is a hypothesis, and the tutor has just been
      talking. It is recorded with ``post_reveal`` stamped from the measured
      leak so a reader can weigh it; the constraint that keeps it honest (only
      causes grounded in what the LEARNER said) lives in the prompt, where the
      generation actually happens.

    Best-effort: bookkeeping never fails the learner's answer.
    """

    if not remediation_episode_id or attempt_id is None:
        return
    prediction = str(getattr(answer, "embedded_prediction", None) or "").strip()
    candidate = getattr(answer, "new_candidate_cause", None)
    if not prediction and candidate is None:
        return

    if prediction:
        try:
            from learnloop.diagnosis.causal_discrimination import record_learner_embedded_prediction

            factors = repository.unresolved_cause_factors_for_attempt(
                attempt_id, status="open"
            )
            if factors:
                record_learner_embedded_prediction(
                    repository,
                    factor_id=str(factors[0]["id"]),
                    prediction=prediction,
                    question_event_id=question_event_id,
                    attempt_id=attempt_id,
                    practice_item_id=practice_item_id,
                    remediation_episode_id=remediation_episode_id,
                    clock=clock,
                )
        except Exception:  # pragma: no cover - bookkeeping is best-effort
            logger.warning(
                "failed to record embedded prediction for question %s",
                question_event_id,
                exc_info=True,
            )

    if candidate is not None:
        try:
            from learnloop.diagnosis.causal_attribution import (
                append_dialogue_candidate,
            )

            append_dialogue_candidate(
                vault,
                repository,
                attempt_id=attempt_id,
                candidate=candidate.model_dump(mode="json", exclude_none=True)
                if hasattr(candidate, "model_dump")
                else dict(candidate),
                question_event_id=question_event_id,
                remediation_episode_id=remediation_episode_id,
                post_reveal=leak_overlap > 0.0,
                model=model,
                clock=clock,
            )
        except Exception:  # pragma: no cover - bookkeeping is best-effort
            logger.warning(
                "failed to append dialogue candidate for question %s",
                question_event_id,
                exc_info=True,
            )


def ask_question(
    vault: LoadedVault,
    repository: Repository,
    client: Any,
    *,
    context: str,
    question_md: str,
    practice_item_id: str | None = None,
    attempt_id: str | None = None,
    note_id: str | None = None,
    session_id: str | None = None,
    seconds_into_attempt: float | None = None,
    question_context: Mapping[str, Any] | None = None,
    extraction_id: str | None = None,
    span_id: str | None = None,
    answer_mode: str | None = None,
    selection_span_ids: Sequence[str] = (),
    selection_quote_md: str | None = None,
    question_event_id: str | None = None,
    source_span_provider: SourceSpanProvider | None = None,
    learning_object_suggester: LearningObjectSuggester | None = None,
    reader_thread: Sequence[Mapping[str, Any]] | None = None,
    tool_request_handler: Callable[..., list[dict[str, Any]]] | None = None,
    learner_draft_md: str | None = None,
    linked_reference_filter: LinkedReferenceFilter | None = None,
    reader_tutor: reader_modes.ReaderTutorRequest | None = None,
    reader_caller: Mapping[str, Any] | None = None,
    reader_binding: reader_modes.BoundAsk | None = None,
    submission_id: str | None = None,
    workbench_session_id: str | None = None,
    about_step: int | None = None,
    attempt_aliases: AttemptAliases | None = None,
    worked_help_check: Callable[[str, Any], Sequence[str]] | None = None,
    reader_learner_state: Any = None,
    reader_withheld: Any = None,
    reader_goal: Mapping[str, Any] | None = None,
    on_question_recorded: Callable[[str], None] | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """``question_context`` carries the §13.4 generating-process fields
    (preceding_tutor_move, scaffold_level, warning_state, learner_mode,
    question_opportunity, hints_used_before, direct_explanation_request,
    attempt_progress). They are persisted verbatim for later contextual
    likelihood calibration; unknown keys are ignored.

    Slice 2 T6, injected by the adapter (this package never imports the
    retrieval package): ``source_span_provider`` chooses the practice, feedback
    and library contexts' source spans from the question (None keeps the
    learning object's linked spans), and ``learning_object_suggester`` records a
    labelled nearest-LO suggestion for a reader span without provenance. Neither
    changes the facet -> LO mapping, the candidate LOs or any evidence.
    ``linked_reference_filter`` (tutor delivery fixes, Codex review F1) is the
    teaching scope's rule for the numbered blocks a linked span cites; None
    follows none of them.

    Canonical sources S4, injected by the adapter: ``tool_request_handler``
    turns on the answer's ``tool_requests`` field (prompt and contract) and
    validates the requests after the answer is stored; None keeps S0's tutor
    byte for byte. ``learner_draft_md`` passes the learner's current draft as
    context ("Explain this with my work").

    Reader workbench RW1c, injected by the adapter: ``reader_tutor`` (a
    :class:`reader_modes.ReaderTutorRequest`) makes a Reader question a tutor
    that looks things up: its retrieval runs before the question row lands
    (as RW4a's pinned provider does), the retrieved passages join the
    selection and its neighbours after them, and the answer comes in RW1c's
    three modes with abstention (``reader_modes.finalize``). None keeps the
    Reader tutor of before, byte for byte. ``reader_caller`` (RW1c, Codex
    re-review F2) is the server-derived restriction a Reader question was
    asked under (a cold administration, a bound item), stored on the
    question's ``source_context`` as it lands so anything later rebuilt from
    it (``instructional.policy.caller_for_question_event``) is never wider;
    None (an unrestricted question) stores nothing. ``reader_binding`` (RW1c
    fix round 5, R1: a :class:`reader_modes.BoundAsk`, independent of
    ``reader_tutor``) binds a Reader question to a workbench item: the row is
    stored on the item, its hint flag is ``BoundAsk.hint_equivalent`` and its
    reveals are debited, and the item's guard holds for the complete
    delivered context and the thread, with retrieval on or off; None keeps
    the unbound Reader of before.

    Reader CA2 (``ask.panel_enabled``; ux_reader_compare_ask_v1 §7):
    ``answer_mode`` also applies to a practice or feedback question (the
    help style's mode, resolved by the adapter, or a one-question change),
    stored on the row and rendered in the prompt; None keeps today's
    practice prompt. ``submission_id`` (practice: the attempt's key, K5),
    ``workbench_session_id`` and ``about_step`` (a question asked from Work in
    Steps about one step, K7) are stored on the question's
    ``source_context.attempt_key``; the thread is the attempt's. Every
    answer's ``source_context.receipt`` names the model, prompt version and
    agent run its ``question_type`` came from (§7.5's receipt).

    Reader CA2, Codex review: a practice question the adapter bound to a
    workbench during a cold administration counts as any practice question
    does (F3: the one help rule). ``worked_help_check`` (F2,
    K9; injected by the adapter, ``(answer_md, item) -> leak flags``: the hint
    service's leak control, which this package never imports) runs on the
    answer before it is shown: an answer that would give the item's answer away is never
    delivered on the spot; the learner gets the ladder's take step
    (``result["take_offer"]``) instead, nothing is counted or debited for
    the withheld text, and the row keeps it with ``source_context.withheld``.
    ``attempt_aliases`` (Astra batch review; resolved by the adapter): the
    attempt's other identities, read as its own by the budget and the thread;
    the row stores only the key it is asked under.

    Learner-blindness relax (``reader_tutor.learner_state_enabled``, built
    by the adapter: ``learnloop.reader_learner_state.ReaderLearnerState``):
    ``reader_learner_state`` adds the learner's state on the passage's
    learning objects to a Reader context (``learner_state``, and TE0's
    ``learner_confidence``) under its own prompt version suffix, and its
    receipt to the question's ``source_context.learner_state``. Context
    only: no facet, attempt, claim or mastery reads it. None keeps today's
    Reader context byte for byte."""

    if context not in QUESTION_CONTEXTS:
        raise TutorQAError(f"Unknown question context {context!r}")
    if not question_md.strip():
        raise TutorQAError("Question must not be empty.")

    item: PracticeItem | None = None
    attempt: dict[str, Any] | None = None
    note = None
    reader_held_out: Any = None

    if context == "feedback":
        if attempt_id is None:
            raise TutorQAError("Feedback questions require attempt_id.")
        attempt = repository.fetch_practice_attempt(attempt_id)
        if attempt is None:
            raise TutorQAError(f"Attempt {attempt_id} was not found.")
        practice_item_id = practice_item_id or attempt["practice_item_id"]
        # Feedback questions are now hint-equivalent for the NEXT attempt on the
        # item, and that window is session-scoped. A client that omits the
        # session would otherwise write an unattributable row that no submit
        # path counts, so inherit the graded attempt's session.
        session_id = session_id or attempt.get("session_id")
    if context in {"practice", "feedback"}:
        if practice_item_id is None:
            raise TutorQAError(f"{context} questions require practice_item_id.")
        if answer_mode is not None and answer_mode not in READER_ANSWER_MODES:
            raise TutorQAError(f"Unknown answer mode {answer_mode!r}.")
        item = vault.practice_items.get(practice_item_id)
        if item is None:
            raise TutorQAError(f"Practice item {practice_item_id} was not found.")
        refuse_held_item(repository, item)
    if context == "reader" and reader_binding is not None:
        refuse_held_item(repository, reader_binding.item)
    if context == "library":
        if note_id is None:
            raise TutorQAError("Library questions require note_id.")
        note = vault.notes.get(note_id)
        if note is None:
            raise TutorQAError(f"Note {note_id} was not found.")
    if context == "reader":
        # Reader Ask (§7.6) anchors to a source block span, never a practice item
        # or vault note. The span key is stored in note_id so the existing
        # per-context budget/thread store carries per-span history.
        if not extraction_id or not span_id:
            raise TutorQAError("Reader questions require extraction_id and span_id.")
        if answer_mode is None:
            answer_mode = READER_ANSWER_MODE_DEFAULT
        if answer_mode not in READER_ANSWER_MODES:
            raise TutorQAError(f"Unknown reader answer mode {answer_mode!r}.")
        # Exam protection (2026-10-13): held-out material (the one held-out
        # partition: held-out units and exam units' held-out assessment
        # signals, Codex review F3) is never shown to a model as explanation,
        # whoever selects it. A question about it is refused before anything
        # is written or sent; a held-out neighbour of the passage is left out
        # of the manifest (``_reader_source_spans``).
        reader_held_out = surface_material(vault, repository, "reader_ask")
        if reader_withheld is not None:
            # K6-4: the destination's own predicate (the phone's exam material) withholds
            # from every passage this context assembles -- neighbours, the blocks they cite,
            # retrieved passages, the excerpt -- not only from the selection its door checked.
            reader_held_out = reader_held_out.union(reader_withheld)
        if held_out_among(reader_held_out, extraction_id, [span_id, *selection_span_ids]):
            raise HeldOutMaterialRefused(held_out_refusal(reader_held_out, extraction_id))
        note_id = reader_span_key(extraction_id, span_id)

    used, limit = question_usage(
        vault,
        repository,
        context=context,
        practice_item_id=practice_item_id,
        attempt_id=attempt_id,
        note_id=note_id,
        session_id=session_id,
        clock=clock,
        submission_id=submission_id,
        workbench_session_id=workbench_session_id,
        metered=not is_subscription_transport(client=client),
        aliases=attempt_aliases,
    )
    if limit is not None and used >= limit:
        raise QuestionLimitReached(context=context, limit=limit, used=used)

    candidates = _candidate_facets(vault, repository, context, item=item, note=note)
    # Reader branches (RW1a) resolve a follow-up's durable ancestors server-side
    # in the reader dialogue: an explicit empty sequence starts a new root, and
    # None (the kill switch off, or a direct caller) keeps the same-span thread.
    thread = (
        [dict(turn) for turn in reader_thread]
        if context == "reader" and reader_thread is not None
        else _thread(
            repository,
            context=context,
            practice_item_id=practice_item_id,
            attempt_id=attempt_id,
            note_id=note_id,
            session_id=session_id,
            submission_id=submission_id,
            workbench_session_id=workbench_session_id,
            aliases=attempt_aliases,
            reader_withheld=reader_held_out,
        )
    )
    # Two-phase write: the question row lands BEFORE the provider call. The
    # learner asking is elicitation evidence about their knowledge state
    # regardless of whether the tutor manages to answer, so a provider failure
    # must not erase it (classification arrives with the answer, or never).
    # Outside the reader the row also lands before source retrieval (Slice 2
    # T6), so a slow or interrupted retrieval cannot lose the question either.
    qc = dict(question_context or {})
    objective_receipts = objective_receipts_on(vault.config)
    if not objective_receipts:
        # RO0 (§4): off, none of its fields is written, whoever sent one.
        for field_name in question_state.PROCESS_FIELDS:
            qc.pop(field_name, None)
    question_row = {
        "id": question_event_id,
        "context": context,
        "note_id": note_id,
        "practice_item_id": practice_item_id,
        "attempt_id": attempt_id,
        "session_id": session_id,
        "question_md": question_md,
        "answer_status": "pending",
        # Q10: the item contract the question is asked about.
        "assessment_contract_version_id": _question_contract(vault, repository, item, attempt_id),
        "seconds_into_attempt": seconds_into_attempt,
        "provider": getattr(client, "provider_name", None),
        # §13.4 generating-process context, persisted for later contextual
        # likelihood calibration.
        "preceding_tutor_move": qc.get("preceding_tutor_move"),
        "scaffold_level": qc.get("scaffold_level"),
        "warning_state": qc.get("warning_state"),
        "learner_mode": qc.get("learner_mode"),
        "question_opportunity": qc.get("question_opportunity"),
        "hints_used_before": qc.get("hints_used_before"),
        "direct_explanation_request": bool(qc.get("direct_explanation_request")),
        "attempt_progress": qc.get("attempt_progress"),
        # Adaptive difficulty AD1 (§5.11, fix round 4, V5): the answer mode
        # the learner chose, stored when the question is asked (the reading
        # opportunity's subkind); only a reader question has one.
        # Reader CA2: a practice or feedback question's mode (the help style's,
        # or a one-question change) is stored the same way.
        "answer_mode": answer_mode if context in HELP_STYLE_MODE_CONTEXTS else None,
    }
    attempt_key = {
        key: value for key, value in (
            ("submission_id", submission_id), ("workbench_session_id", workbench_session_id),
            ("about_step", about_step),
        ) if value is not None
    } if context == "practice" else {}
    source_context: dict[str, Any] | None = None
    provided_spans: list[dict[str, Any]] | None = None
    # RW1c: the Reader tutor's own retrieval (None: not a lookup).
    lookup = context == "reader" and reader_tutor is not None and source_span_provider is None
    # RW1c (Codex review F1): a Reader question asked inside a workbench
    # session bound to an item is help on that item. The server-derived
    # binding (never the client's word) is persisted on the question row, so
    # the submit's existing fold (``hint_equivalents_for_submission``, the
    # item's window) and the reveal ledger see it, as they see a
    # practice-context question. Fix round 5 (R1): the binding is its own
    # value, so it holds with retrieval off too. K6-2: it holds with the
    # learner's pins too ("ask the tutor about these" from a bound library
    # ask): the pins-only provider still decides what is delivered, the
    # binding what the answer's help costs the item.
    binding = reader_binding if context == "reader" else None
    bound_item: PracticeItem | None = binding.item if binding is not None else None
    if binding is not None:
        question_row["practice_item_id"] = bound_item.id
        question_row["session_id"] = binding.practice_session_id
        question_row["assessment_contract_version_id"] = _question_contract(vault, repository, bound_item, None)
    if objective_receipts:
        # RO0 rows 1 to 3: the state this question was asked in, read before any model call.
        question_row.update(question_state.fields_at_ask(
            repository, context=context, practice_item_id=question_row["practice_item_id"], attempt_id=attempt_id,
            session_id=question_row["session_id"], question_context=qc, workbench_session_id=workbench_session_id,
        ))
    lookup_spans: list[dict[str, Any]] | None = None
    lookup_manifest: dict[str, Any] = {}
    # What the source delivery recorded (a trim, a drop, a reference followed
    # or not), persisted on the question's source_context.delivery.
    delivery: dict[str, Any] = {}
    bound_plan: reader_modes.BoundDelivery | None = None
    if binding is not None:
        # Fix round 7 (R1): every model-written text this question delivers
        # to any model call -- the earlier answers, and with a lookup the
        # gap statements of its query, the misconceptions and corrections of
        # its verification and the bridge's open questions and problem line
        # -- is withheld from ONE plan, which reads each call's union as one.
        # The thread below, the lookup's query and verification inputs, the
        # bridge's work and the manifest are all delivered from it; the
        # stored exchanges are untouched and the learner's own words are
        # never withheld.
        bound_plan = reader_modes.plan_bound_delivery(
            binding, thread=thread,
            gaps=reader_tutor.gaps if lookup and reader_tutor is not None else (),
            misconceptions=reader_tutor.misconceptions if lookup and reader_tutor is not None else None,
            learner_work=reader_tutor.learner_work if lookup and reader_tutor is not None else (),
            query_learner=reader_tutor.query_learner if lookup and reader_tutor is not None else None,
            query_limit=reader_tutor.query_limit if lookup and reader_tutor is not None else None,
            practice_question_limit=reader_tutor.practice_question_limit
            if lookup and reader_tutor is not None else None,
        )
        thread = bound_plan.thread
        if lookup and reader_tutor is not None:
            reader_tutor = dataclasses.replace(reader_tutor, learner_work=bound_plan.learner_work,
                                               gaps=bound_plan.gaps, misconceptions=bound_plan.misconceptions)
        if bound_plan.withheld.get("answers"):
            delivery["earlier_answers_left_out"] = bound_plan.withheld["answers"]
        if bound_plan.withheld:
            delivery["bound_withheld"] = dict(sorted(bound_plan.withheld.items()))
        if bound_plan.stem_leaks_alone:
            # Recorded, Low (fix round 10, R2): the item's own question states
            # its answer; nothing is withheld on its account.
            delivery["practice_question_states_key"] = True

    def build_context() -> TutorQAContext:
        return _build_context(
            vault,
            repository,
            context=context,
            question_md=question_md,
            candidates=candidates,
            thread=thread,
            item=item,
            attempt=attempt,
            note=note,
            note_id=note_id,
            extraction_id=extraction_id,
            span_id=span_id,
            answer_mode=answer_mode,
            selection_span_ids=selection_span_ids,
            selection_quote_md=selection_quote_md,
            provided_source_spans=provided_spans,
            learner_draft_md=_with_step_focus(learner_draft_md, about_step),
            reader_withheld=reader_held_out,
            delivery_receipt=delivery,
            linked_reference_filter=linked_reference_filter,
            reader_lookup=(lookup_spans, lookup_manifest, reader_tutor) if lookup else None,
            reader_binding=binding,
            now_iso=utc_now_iso(clock),
        )

    if context == "reader":
        reader_retrieval: dict[str, Any] | None = None
        if source_span_provider is not None:
            # Reader workbench RW4a (§3.4 item 11): "ask the tutor about
            # these" grounds a reader question in the passages the learner
            # pinned, across sources; the injected provider's spans replace
            # the selection's delivery, so the citation allowlist is exactly
            # them. None (every other reader ask) keeps today's delivery.
            provided_spans, reader_retrieval = _provided_source_spans(
                vault, repository, source_span_provider, context=context,
                question_md=question_md, learning_object_ids=[], item=None,
            )
            if provided_spans is None:
                provided_spans = []
        elif lookup and reader_tutor is not None:
            # RW1c: the tutor forms its own query and looks it up (the
            # adapter's injected retrieval under the server-derived policy).
            lookup_spans, lookup_manifest = reader_modes.run_retrieval(
                reader_tutor, inputs=bound_plan.lookup_inputs if bound_plan is not None else None)
            reader_retrieval = dict(lookup_manifest)
        ai_context = build_context()
        if reader_learner_state is not None:
            # Learner-blindness relax: the learner state joins the Reader
            # context as built (every delivery path: the selection, a
            # lookup, pinned passages); the guards above never read it.
            ai_context = reader_learner_state.apply(ai_context)
        if reader_goal is not None:
            # The workbench companion's goal in view (its sentence and depth, already checked against the goal
            # lens's protection by the adapter); joins the context as built, as the learner state does.
            ai_context = dataclasses.replace(ai_context, goal_in_view={
                key: value for key, value in reader_goal.items() if key != "goal_id"})
        if extraction_id and span_id:
            from learnloop.reader.reader_progression import learning_objects_for_span

            source_context = {
                "extraction_id": extraction_id,
                "span_id": span_id,
                "candidate_learning_object_ids": learning_objects_for_span(
                    vault,
                    repository,
                    extraction_id=extraction_id,
                    span_id=span_id,
                ),
                "source_spans": list(ai_context.source_spans),
            }
            if reader_retrieval is not None:
                source_context["source_retrieval"] = reader_retrieval
            if not source_context["candidate_learning_object_ids"] and learning_object_suggester is not None:
                suggestions = _suggested_learning_objects(
                    vault, repository, learning_object_suggester,
                    extraction_id=extraction_id, span_id=span_id,
                )
                if suggestions:
                    # Labelled suggestions, never candidates: promotion, the learner
                    # field and filing read only candidate_learning_object_ids.
                    source_context["suggested_learning_objects"] = suggestions
            if delivery:
                source_context["delivery"] = dict(delivery)
            if reader_caller:
                source_context["reader_caller"] = dict(reader_caller)
            if reader_learner_state is not None:
                source_context["learner_state"] = reader_learner_state.receipt()
            if reader_goal is not None:
                source_context["goal_in_view"] = {"goal_id": reader_goal.get("goal_id"), "given": True}
        event_id = repository.insert_question_event(
            {**question_row, "source_context": source_context}, clock=clock,
        )
        write_through_question_events(repository, vault, [event_id])
        if on_question_recorded is not None:
            # The question exists before its answer is asked for, so a caller recording where it was asked
            # (the workbench companion) does it now, and a failed or cancelled answer keeps it too.
            on_question_recorded(str(event_id))
    else:
        # Reader CA2 (K5): the attempt key lands with the question, so the
        # thread and *earlier on this question* read it even when the answer
        # never arrives.
        source_context = {"attempt_key": attempt_key} if attempt_key else None
        event_id = repository.insert_question_event(
            {**question_row, "source_context": source_context}, clock=clock,
        )
        write_through_question_events(repository, vault, [event_id])
        if on_question_recorded is not None:
            # The question exists before its answer is asked for, so a caller recording where it was asked
            # (the workbench companion) does it now, and a failed or cancelled answer keeps it too.
            on_question_recorded(str(event_id))
        try:
            if source_span_provider is not None:
                provided_spans, retrieval_manifest = _provided_source_spans(
                    vault, repository, source_span_provider, context=context,
                    question_md=question_md, learning_object_ids=_context_learning_objects(item, note),
                    item=item,
                )
                if retrieval_manifest is not None:
                    source_context = {**(source_context or {}), "source_retrieval": retrieval_manifest}
            ai_context = build_context()
            if delivery:
                source_context = {**(source_context or {}), "delivery": dict(delivery)}
        except Exception as exc:
            repository.update_question_event_answer(
                event_id,
                answer_md=None,
                question_type=None,
                facets=None,
                hint_equivalent=False,
                leak_suspected=False,
                answer_status="failed",
                source_context=source_context,
            )
            logger.warning("tutor context failed before the provider call: %s", type(exc).__name__)
            raise
    tools = tool_request_handler is not None
    agent_run_id = repository.insert_agent_run(
        {
            "id": new_ulid(),
            "purpose": "tutor_qa",
            "provider": getattr(client, "provider_name", None) or "codex",
            "provider_type": getattr(client, "provider_type", None),
            "model": getattr(client, "model", None),
            "prompt_template": "tutor_qa",
            "prompt_version": _prompt_version(ai_context, tools=tools),
            "input_context_hash": _tutor_context_hash(ai_context),
            "output_schema": _answer_model(ai_context, tools=tools).__name__,
            "started_at": utc_now_iso(clock),
            "status": "running",
        }
    )
    try:
        answer = request_tutor_answer(client, ai_context, tools=tools)
    except Exception as exc:
        finish_agent_run(
            repository, agent_run_id, client,
            status="failed", error_message=str(exc), clock=clock,
        )
        repository.update_question_event_answer(
            event_id,
            answer_md=None,
            question_type=None,
            facets=None,
            hint_equivalent=False,
            leak_suspected=False,
            answer_status="failed",
            source_context=source_context,
        )
        raise
    finish_agent_run(repository, agent_run_id, client, clock=clock)
    # Reader CA2 (§7.5, K10): the question type is the model's judgment; its
    # receipt (model, prompt version, run) rides with the answer.
    source_context = {**(source_context or {}), "receipt": {
        "model": getattr(client, "model", None),
        "prompt_version": _prompt_version(ai_context, tools=tools),
        "agent_run_id": agent_run_id,
    }}

    facets = sorted(
        {vault.canonical_facet_id(str(facet)) for facet in answer.facets}
        & set(candidates)
    )
    if facets:
        # The facet -> LO mapping as of this question, persisted so the learner
        # field never re-derives history from today's mutable membership. It is
        # grounded in what this question is about (its item's LO or its note's
        # LOs; for a prerequisite question, their declared prerequisites), never
        # in vault-wide facet membership. An unresolved or ambiguous facet is
        # left to the opt-in classifier. Each target keeps its own subject.
        source_context = dict(source_context or {})
        source_context.update(_grounded_facet_targets(
            vault, repository, facets,
            question_type=answer.question_type, item=item, note=note,
        ))
    citations = _validated_citations(answer, ai_context.source_spans)
    if context in ("practice", "feedback") and ask_panel_enabled(vault):
        # Reader CA2 (K11; Codex review F9): book first. Each kept citation
        # carries the passage it names, as provided to the tutor (the books'
        # own text, never the model's), so the panel shows the excerpt
        # before the explanation, live and restored.
        citations = _with_excerpts(citations, ai_context.source_spans)
    reader_view: dict[str, Any] | None = None
    if lookup and reader_tutor is not None:
        # RW1c: the three modes, the excerpt quote-verified against its
        # passage, and abstention (no citation shown as the books').
        reader_view, citations = reader_modes.finalize(
            answer, ai_context.source_spans, citations, retrieval=lookup_manifest, request=reader_tutor,
            withheld=reader_held_out, item=bound_item,
        )
        source_context = {**(source_context or {}), "reader_tutor": reader_view}
    if citations:
        source_context = dict(source_context or {})
        # Persist the model-selected citation only after it has passed the
        # provided-span allowlist. Today can then link this exact discussion
        # instead of guessing from the broader learning-object source set.
        source_context["citations"] = citations
        _record_retrieval_citations(vault, repository, source_context, citations)
    learner_gap = _learner_gap_reading(answer, model=getattr(client, "model", None))
    if learner_gap is not None:
        source_context = dict(source_context or {})
        # Learner-text gaps: the tutor's reading of the question, persisted
        # with the answer (a paid output; the gap pipeline matches it to a
        # target later and never asks again).
        source_context["learner_gap"] = learner_gap
    # Hint equivalence and leak accounting follow the ITEM, not the surface. A
    # mechanism question asked from the feedback screen — where the graded
    # solution is already on display — helps the next attempt on that item at
    # least as much as the same question asked mid-attempt; scoring it only in
    # the practice context let a fully revealed answer be re-recorded as clean
    # unassisted evidence. Reader/library asks stay exempt: no item is bound,
    # so there is nothing to contaminate.
    if binding is not None:
        # RW1c (Codex review F1): the bound workbench item, for the hint and
        # reveal accounting below; ``practice_item_id`` follows it so the
        # episode and the dialogue's causal join name the same item.
        item, practice_item_id = bound_item, bound_item.id
        # Fix round 5 (R1): the binding's rule, the one value stored here and
        # returned (``result["hint_equivalent"]``, which the Reader's response
        # reads): the ordinary classification, cold or not (Reader CA2's one
        # help rule). The cold path's practice row only deduplicates
        # (``reader_dialogue._record_cold_hint_equivalent``), so it counts once.
        hint_equivalent = binding.hint_equivalent(answer.question_type in HINT_EQUIVALENT_TYPES)
    else:
        hint_equivalent = item is not None and (
            answer.question_type in HINT_EQUIVALENT_TYPES)
    measured = (reader_modes.displayed_text(answer.answer_md, reader_view, excerpt=False)
                if bound_item is not None else answer.answer_md)
    leak_overlap = (
        # A bound Reader answer shows its bridge too, scored with the
        # explanation; the excerpt is debited once, with the passages it
        # opens, as a source review below (Codex re-review F11).
        answer_leak_overlap(measured, item.expected_answer)
        if item is not None
        else 0.0
    )
    # The guard before the text is shown reads the measure it always read.
    guard_suspected = leak_overlap >= _LEAK_OVERLAP_THRESHOLD
    if item is not None and reveal_verdicts_judged(vault.config.algorithms.algorithm_version):
        # The count the ledger keeps uses the span measure hints use: a short key ("2/13") stated outright has too
        # few content tokens for the token share and would read as nothing shown.
        leak_overlap = span_answer_overlap(measured, item.expected_answer)
    leak_suspected = leak_overlap >= _LEAK_OVERLAP_THRESHOLD
    withhold = worked_help_check is not None and item is not None
    withheld = _worked_help_leaks(worked_help_check, answer.answer_md, item) if withhold and worked_help_check else []
    if guard_suspected and withhold and "answer_overlap" not in withheld:
        withheld = [*withheld, "answer_overlap"]
    if withheld:
        # Codex review F2 (K9): worked help is the learner's to take, never
        # served on the spot through the Ask door. Nothing was shown, so the
        # answer counts as no hint and exposes nothing (its reveal row
        # debits 0); the stored text stays for the record.
        hint_equivalent = False
        leak_overlap = 0.0
        leak_suspected = False
        citations = []
        source_context = {key: value for key, value in (source_context or {}).items() if key != "citations"}
        source_context["withheld"] = withheld_record(answer.answer_md, withheld)
    episode = reveal_episode_id(repository, practice_item_id) if item is not None else None
    # §13.4 channel: an explicit direct-explanation request is
    # interaction-preference by construction, whatever the classifier said.
    signal_channel = (
        "interaction_preference"
        if qc.get("direct_explanation_request")
        else getattr(answer, "question_channel", None) or "epistemic"
    )

    repository.update_question_event_answer(
        event_id,
        # Codex re-review F12: a withheld worked answer is stored as its take
        # step, so no read, export or promotion path can deliver its text.
        answer_md=WITHHELD_ANSWER_MD if withheld else answer.answer_md,
        question_type=answer.question_type,
        facets=facets,
        hint_equivalent=hint_equivalent,
        leak_suspected=leak_suspected,
        answer_status="answered",
        signal_channel=signal_channel,
        source_context=source_context,
        leak_overlap=leak_overlap if item is not None else None,
        remediation_episode_id=episode,
        # When the answer completed, on the turn's own clock (AD1's reading
        # sweep stamps the exchange by it; Codex review F4).
        answered_at=utc_now_iso(clock),
    )
    if reader_view is not None and "explorable" in reader_view:
        _record_explorable_verdicts(repository, event_id, answer, model=getattr(client, "model", None),
                                    prompt_version=_prompt_version(ai_context, tools=tools), clock=clock)
    if reader_view is not None and isinstance(reader_view.get("figure_goal"), Mapping):
        _record_figure_goal(repository, event_id, reader_view["figure_goal"], model=getattr(client, "model", None),
                            prompt_version=_prompt_version(ai_context, tools=tools), clock=clock)
    record_tutor_display(repository, item, leak_overlap=leak_overlap, episode=episode, context=context,
                         event_id=event_id, attempt_id=attempt_id, bound_item=bound_item, citations=citations,
                         reader_view=reader_view, source_span_provider=source_span_provider,
                         measure_citations=_shown_citation_overlap, measure_span=span_answer_overlap, clock=clock)
    if item is not None and not withheld and reveal_verdicts_judged(vault.config.algorithms.algorithm_version):
        # What the reveal judgment will read, recorded as shown (the draft included), so a judgment after a restart
        # reads the same.
        from learnloop.tutor.reveal_inputs import record_display_input

        record_display_input(vault, repository, event_id, states_key=states_key,
                             displayed_text=reader_modes.displayed_text, draft_md=learner_draft_md, clock=clock)

    # The question join. A question asked INSIDE a repair episode is causal
    # evidence in its own right, and until now it was only ever a hint debit.
    # Best-effort like every other post-answer bookkeeping step: a failure here
    # is logged, never raised, and never costs the learner their answer.
    _record_dialogue_causal_signals(
        vault,
        repository,
        answer=answer,
        attempt_id=attempt_id,
        practice_item_id=practice_item_id,
        question_event_id=event_id,
        remediation_episode_id=episode,
        leak_overlap=leak_overlap,
        model=getattr(client, "model", None),
        clock=clock,
    )

    # Feedback wiring: a post-grade question about facet X is a signal the
    # existing intervention need (if any) should also target X.
    if context == "feedback" and facets and attempt_id is not None:
        need = repository.intervention_need_for_attempt(attempt_id)
        if need is not None and need.get("status") == "pending":
            repository.append_intervention_need_target_facets(need["id"], facets, clock=clock)

    result = {
        "event_id": event_id,
        "answer_md": answer.answer_md,
        "question_type": answer.question_type,
        "signal_channel": signal_channel,
        "facets": facets,
        "hint_equivalent": hint_equivalent,
        "leak_suspected": leak_suspected,
        "leak_overlap": leak_overlap,
        "remediation_episode_id": episode,
        "citations": citations,
        "learner_gap": learner_gap,
        "remaining": None if limit is None else max(0, limit - used - 1),
        "answer_mode": answer_mode if context in HELP_STYLE_MODE_CONTEXTS else None,
    }
    if withheld:
        result.update(answer_md=WITHHELD_ANSWER_MD, citations=[],
                      take_offer={"levels": list(WORKED_HELP_TAKE_LEVELS), "reason": "worked_help"})
    if tool_request_handler is not None:
        # Canonical sources S4: validated before anything is shown; a failure
        # here never costs the learner their answer.
        try:
            result["tool_requests"] = tool_request_handler(
                vault, repository, event_id=event_id,
                requests=list(getattr(answer, "tool_requests", None) or []),
                model=getattr(client, "model", None), prompt_version=_prompt_version(ai_context, tools=True), clock=clock,
            )
        except Exception as exc:  # noqa: BLE001 - offers are optional
            logger.warning("tutor tool requests failed: %s", type(exc).__name__)
            result["tool_requests"] = []
    if reader_view is not None:
        result["reader_tutor"] = reader_view
    if bound_plan is not None:
        # The thread as delivered, for the exchange's manifest (fix round 7, R1).
        result["bound_thread"] = [dict(turn) for turn in bound_plan.thread]
    suggested = (source_context or {}).get("suggested_learning_objects")
    if suggested:
        # Slice 2 T6: labelled suggestions for a reader span without provenance
        # (absent when there are none, so the kill switch changes nothing).
        result["suggested_learning_objects"] = list(suggested)
    return result


def _question_contract(vault: LoadedVault, repository: Repository, item: Any, attempt_id: str | None) -> str | None:
    """The contract (revision) of the item a question is asked about (Q10):
    for a question about a graded attempt the repository records the
    attempt's pinned contract; mid-attempt it is the item as presented
    (``assessment_contracts.snapshot_for_presentation``, content-addressed).
    None on no item, or when it cannot be compiled (the question is then
    held back from chat, never mislabelled)."""

    if item is None or attempt_id:
        return None
    try:
        return snapshot_for_presentation(repository, vault, item, save_revision=False)
    except Exception:  # noqa: BLE001 - recorded as unknown; the question still lands
        logger.warning("question contract not recorded for %s", getattr(item, "id", None), exc_info=True)
        return None


def _learner_gap_reading(answer: Any, *, model: Any = None) -> dict[str, Any] | None:
    """The tutor's named gap, trimmed, with the prompt it was read under.

    None when the tutor gave none. A name the kind does not use is kept: the
    gap pipeline's chooser may be the Decider, which names nothing.
    """

    gap = getattr(answer, "learner_gap", None)
    if gap is None:
        return None
    data = gap.model_dump(mode="json") if hasattr(gap, "model_dump") else dict(gap)
    reading: dict[str, Any] = {"kind": str(data.get("kind") or "none")}
    for key in ("prerequisite_name", "prerequisite_line", "belief_statement"):
        value = " ".join(str(data.get(key) or "").split())[:500]
        reading[key] = value or None
    reading["prompt_version"] = TUTOR_QA_PROMPT_VERSION
    reading["model"] = str(model) if model else None
    return reading


def _record_retrieval_citations(vault: LoadedVault, repository: Repository,
                                source_context: Mapping[str, Any] | None,
                                citations: list[dict[str, Any]]) -> None:
    """Local contextual retrieval P1 (spec §9.2): a validated citation is a
    relevance signal on the span the tutor's search delivered. It joins that
    search's delivery receipt by the question's retrieval owner id; with no
    logged delivery (no new embedding space on) nothing is written. Never
    fails the answer. While neither new space is switched on (the defaults)
    nothing is read either, so today's path does no new work."""

    embedding = vault.config.embedding
    if not (embedding.local.enabled or embedding.fallback.enabled) or not embedding.source_space.log_feedback:
        return
    retrieval = (source_context or {}).get("source_retrieval") or {}
    owner_id = str(retrieval.get("owner_id") or "") if isinstance(retrieval, Mapping) else ""
    if not owner_id:
        return
    from learnloop.db.stores.retrieval_spaces import has_tables, record_citation_signals

    try:
        with repository.connection() as connection:
            if has_tables(connection):
                record_citation_signals(connection, consumer="tutor", owner_id=owner_id, citations=citations)
    except Exception:  # noqa: BLE001 - a signal never fails the answer
        logger.warning("retrieval citations could not be logged", exc_info=True)


def _validated_citations(answer: Any, source_spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only citations naming a span actually provided in context (§9.2).

    Never model-invented: a citation whose (extraction_id, span_id) was not in
    ``source_spans`` is dropped. Labels are taken from the provided span so the UI
    chip is trustworthy regardless of what the model echoed."""

    provided = {
        (str(span.get("extraction_id")), str(span.get("span_id"))): span
        for span in source_spans
    }
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for citation in getattr(answer, "citations", None) or []:
        key = (str(citation.extraction_id), str(citation.span_id))
        if key not in provided or key in seen:
            continue
        seen.add(key)
        span = provided[key]
        out.append(
            {
                "extraction_id": key[0],
                "span_id": key[1],
                "label": span.get("label") or citation.label,
            }
        )
    return out


#: keep: a display bound on one book excerpt shown above an Ask answer
#: (characters of the cited passage), a guardrail on the panel's length, not
#: a model or decision parameter.
CITATION_EXCERPT_CHARS = 600


def _with_excerpts(citations: list[dict[str, Any]], source_spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Codex review F9 (K11): each citation with its passage's text as the
    tutor was given it (cut to :data:`CITATION_EXCERPT_CHARS`)."""

    texts = {(str(span.get("extraction_id")), str(span.get("span_id"))): str(span.get("text") or "")
             for span in source_spans}
    out: list[dict[str, Any]] = []
    for citation in citations:
        text = texts.get((str(citation["extraction_id"]), str(citation["span_id"])), "").strip()
        if len(text) > CITATION_EXCERPT_CHARS:
            text = text[:CITATION_EXCERPT_CHARS].rstrip() + "…"
        out.append({**citation, **({"excerpt": text} if text else {})})
    return out


def build_tutor_opening(
    vault: LoadedVault,
    repository: Repository,
    client: Any,
    *,
    practice_item_id: str,
    linked_reference_filter: LinkedReferenceFilter | None = None,
) -> str | None:
    """A proactive tutor opening for a just-closed diagnostic block (§12.1).

    Ephemeral: unlike ``ask_question`` this never inserts a question_event —
    an unprompted opening isn't elicitation evidence and must not consume the
    Q&A budget or count as a hint. Returns None when there is no persisted
    decision to open with (block still measuring, never routed to tutoring,
    or unknown item) so the caller falls back to the ordinary learner-speaks-
    first overlay.
    """

    item = vault.practice_items.get(practice_item_id)
    if item is None:
        return None
    if _diagnostic_decision_for(vault, repository, item, "practice") is None:
        return None
    candidates = _candidate_facets(vault, repository, "practice", item=item, note=None)
    ai_context = _build_context(
        vault,
        repository,
        context="practice",
        question_md="",
        candidates=candidates,
        thread=[],
        item=item,
        attempt=None,
        note=None,
        note_id=None,
        linked_reference_filter=linked_reference_filter,
    )
    answer = request_tutor_answer(client, ai_context)
    return answer.answer_md


def hint_equivalents_for_submission(
    repository: Repository,
    practice_item_id: str,
    session_id: str | None,
    *,
    until: str | None = None,
    item_window_only: bool = False,
) -> int:
    """Hint-equivalent questions since the item was last attempted.

    Window start = created_at of the most recent prior attempt on the item
    (questions asked before an already-graded attempt were already dampened
    into that attempt's evidence). Practice- and feedback-context questions
    both count: the window explicitly spans the feedback screen shown between
    attempt N and attempt N+1. A Reader question a workbench session binds
    to the item counts whatever its practice session (RW1c fix round 4, F1:
    ``Repository.count_hint_equivalent_question_events``); ``item_window_only``
    counts only those."""

    attempts = repository.list_recent_attempts_by_practice_item(practice_item_id, limit=1)
    since = attempts[0]["created_at"] if attempts else None
    return repository.count_hint_equivalent_question_events(
        practice_item_id, session_id, since=since, until=until, item_window_only=item_window_only,
    )


def hint_equivalents_for_attempt(repository: Repository, attempt: dict[str, Any]) -> int:
    """Reconstruct a graded attempt's question-hint count from persisted rows.

    Same window as ``hint_equivalents_for_submission``, evaluated post hoc:
    questions on (item, session) after the previous attempt on the item and at
    or before this attempt (a workbench-bound Reader question on the item in
    any session, RW1c fix round 4, F1)."""

    prior = [
        row
        for row in repository.list_recent_attempts_by_practice_item(
            attempt["practice_item_id"], limit=50
        )
        if (row["created_at"], row.get("id", "")) < (attempt["created_at"], attempt.get("id", ""))
    ]
    since = max((row["created_at"] for row in prior), default=None)
    return repository.count_hint_equivalent_question_events(
        attempt["practice_item_id"],
        attempt.get("session_id"),
        since=since,
        until=attempt["created_at"],
    )


def answer_leak_overlap(answer_md: str, expected_answer: str | dict[str, Any]) -> float:
    """How much of the expected answer the tutor's answer exposed (0..1).

    The quantity behind ``answer_leaks_expected``. A normalized-substring hit
    is a full reveal (1.0); otherwise the fraction of the expected answer's
    content tokens that appear in the tutor's answer. 0.0 when the comparison
    cannot be made at all (empty text, or too few content tokens to distinguish
    a real overlap from incidental vocabulary).

    A quantity rather than a flag because reveals *accumulate*: two partial
    answers across two turns can hand over as much as one leak, and the submit
    path thresholds a sum. Heuristic and lexical — it measures surface overlap,
    not semantic equivalence, so it under-reports a paraphrased solution."""

    expected_text = (
        expected_answer if isinstance(expected_answer, str) else json.dumps(expected_answer, sort_keys=True)
    )
    answer_norm = _normalize(answer_md)
    expected_norm = _normalize(expected_text)
    if not expected_norm or not answer_norm:
        return 0.0
    if len(expected_norm) >= 12 and expected_norm in answer_norm:
        return 1.0
    expected_tokens = {token for token in expected_norm.split() if len(token) > 2}
    if len(expected_tokens) < _LEAK_MIN_TOKENS:
        return 0.0
    answer_tokens = {token for token in answer_norm.split() if len(token) > 2}
    return len(expected_tokens & answer_tokens) / len(expected_tokens)


def answer_leaks_expected(answer_md: str, expected_answer: str | dict[str, Any]) -> bool:
    """Heuristic answer-leak telemetry: did the tutor give the answer away?

    Kept as the boolean face of ``answer_leak_overlap`` (same threshold as
    before). Flags, never blocks."""

    return answer_leak_overlap(answer_md, expected_answer) >= _LEAK_OVERLAP_THRESHOLD


#: A short expected answer (fewer than ``_LEAK_MIN_TOKENS`` content tokens) is
#: matched as a token sequence in a source span when it has at most this many
#: tokens. A lone token must contain a digit and be at least two characters
#: ("154"), since a single short word or digit appears in passages by accident.
_SHORT_ANSWER_MAX_TOKENS = 8


def span_answer_overlap(text: str, expected_answer: str | dict[str, Any]) -> float:
    """How much of the expected answer a source span exposes (0..1).

    ``answer_leak_overlap`` measures long answers. A short answer, which it
    cannot measure (``2/13``, ``0.154``, ``2 and 3``), counts as fully exposed
    when its normalized tokens appear in order and adjacent in the span: a
    passage that states the number is the solution as far as the learner is
    concerned. Used to withhold retrieved spans before the tutor sees them and
    to debit cited ones, so it errs towards exposure."""

    overlap = answer_leak_overlap(text, expected_answer)
    if overlap >= 1.0:
        return overlap
    expected_text = (
        expected_answer if isinstance(expected_answer, str) else json.dumps(expected_answer, sort_keys=True)
    )
    expected_tokens = _normalize(expected_text).split()
    content = [token for token in expected_tokens if len(token) > 2]
    if not expected_tokens or len(expected_tokens) > _SHORT_ANSWER_MAX_TOKENS or len(content) >= _LEAK_MIN_TOKENS:
        return overlap
    if len(expected_tokens) == 1:
        token = expected_tokens[0]
        if len(token) < 2 or not any(character.isdigit() for character in token):
            return overlap
    span_tokens = _normalize(text).split()
    width = len(expected_tokens)
    for start in range(len(span_tokens) - width + 1):
        if span_tokens[start:start + width] == expected_tokens:
            return 1.0
    return overlap


def states_key(text: str, expected_answer: str | dict[str, Any]) -> bool:
    """Whether ``text`` states the expected answer exactly: its normalized key (twelve characters or more) as a
    substring, or a short key's tokens in order and adjacent (:func:`span_answer_overlap`'s two exact tests, without
    its token share, which a reply can reach by vocabulary alone)."""

    expected_text = (
        expected_answer if isinstance(expected_answer, str) else json.dumps(expected_answer, sort_keys=True)
    )
    expected_norm, text_norm = _normalize(expected_text), _normalize(text)
    if not expected_norm or not text_norm:
        return False
    if len(expected_norm) >= 12 and expected_norm in text_norm:
        return True
    return answer_leak_overlap(text, expected_answer) < 1.0 and span_answer_overlap(text, expected_answer) >= 1.0


def span_answer_measurable(expected_answer: str | dict[str, Any]) -> bool:
    """Whether :func:`span_answer_overlap` can measure this answer at all: False for an empty answer and for a
    one-token answer it deliberately leaves to ``answer_leak_overlap`` (a single character, or a word with no digit:
    ``0``, ``No``), whose presence in a span says nothing about whether the span gave it away."""

    expected_text = (
        expected_answer if isinstance(expected_answer, str) else json.dumps(expected_answer, sort_keys=True)
    )
    tokens = _normalize(expected_text).split()
    if not tokens:
        return False
    content = [token for token in tokens if len(token) > 2]
    if len(tokens) > _SHORT_ANSWER_MAX_TOKENS or len(content) >= _LEAK_MIN_TOKENS or len(tokens) > 1:
        return True
    return len(tokens[0]) >= 2 and any(character.isdigit() for character in tokens[0])


def span_leaks_expected(text: str, expected_answer: str | dict[str, Any]) -> bool:
    """A source span that gives the expected answer away (withheld from the tutor)."""

    return span_answer_overlap(text, expected_answer) >= _LEAK_OVERLAP_THRESHOLD


def _shown_citation_overlap(
    citations: Sequence[Mapping[str, Any]],
    expected_answer: str | dict[str, Any],
) -> float:
    """The largest expected-answer overlap among the citations as shown (K6-9).

    A chip shows its label and, in the Ask panel, its excerpt (the passage's
    first :data:`CITATION_EXCERPT_CHARS` characters); the rest of the passage
    is shown only when the learner opens it, which the source viewer records
    as an exposure of its own. Measuring the whole passage here charged the
    next attempt for text the learner was never shown."""

    def shown(citation: Mapping[str, Any]) -> str:
        return "\n".join(str(citation.get(field) or "") for field in ("label", "excerpt"))

    return max((span_answer_overlap(shown(c), expected_answer) for c in citations), default=0.0)


def tutor_qa_note_title(question_md: str) -> str:
    text = " ".join(question_md.split())
    if len(text) <= 60:
        return text
    return text[:59].rstrip() + "…"


def build_tutor_qa_note(
    vault: LoadedVault,
    repository: Repository,
    event: Mapping[str, Any],
    *,
    subject_id: str | None = None,
    related_lo_ids: list[str] | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Materialize a tutor Q&A turn as a vault note and persist the back-link.

    Shared by the ``save_tutor_answer_note`` handler and the promotion
    pipeline's grounding step (spec_tutor_promotion.md §3 Step 1). Idempotent:
    if the event already carries a ``saved_note_id`` the existing note is
    returned unchanged (``reused=True``) without writing a duplicate;
    otherwise the note is written, the ``question_events.saved_note_id``
    back-link is persisted via ``set_question_event_saved_note``, and the
    created note is returned (``reused=False``).

    The note body carries the full turn (learner question + tutor answer, which
    contains the socratic question) and its ``related_los``/subject are resolved
    from the event's practice item or source note. The caller is responsible for
    reloading the vault so a newly created note becomes visible. Raises
    ``TutorQAError`` when no subject can be resolved to file the note under.
    """

    existing_note_id = event.get("saved_note_id")
    if existing_note_id:
        return {"note_id": existing_note_id, "path": None, "reused": True}
    if answer_withheld(event):
        # Codex re-review F12: a withheld worked answer is never a note; the
        # worked help is taken from the ladder (its take step), not saved.
        raise TutorQAError(WITHHELD_NOT_SAVED)

    related_los: list[str] = list(related_lo_ids or [])
    subjects: list[str] = []
    item_id = event.get("practice_item_id")
    if item_id is not None:
        item = vault.practice_items.get(item_id)
        if item is not None:
            related_los.append(item.learning_object_id)
            subjects = vault.subjects_for_item(item)
    source_note_id = event.get("note_id")
    if source_note_id is not None:
        source_note = vault.notes.get(source_note_id)
        if source_note is not None:
            related_los.extend(source_note.related_los)
            subjects = subjects or list(source_note.subjects)

    resolved_subject = subject_id or (subjects[0] if subjects else None)
    if resolved_subject is None and vault.subjects:
        resolved_subject = sorted(vault.subjects)[0]
    if resolved_subject is None:
        raise TutorQAError("No subject available to file the note under.")

    title = tutor_qa_note_title(event["question_md"])
    body = (
        f"**Q ({event['context']}):** {event['question_md'].strip()}\n\n"
        f"**A:** {(event.get('answer_md') or '').strip()}\n"
    )
    path = add_note(
        vault.root,
        resolved_subject,
        f"tutor_qa_{new_ulid().lower()}",
        title,
        body,
        related_los=sorted(set(related_los)),
        clock=clock,
    )
    note_id = path.stem
    repository.set_question_event_saved_note(str(event["id"]), note_id)
    return {"note_id": note_id, "path": str(path), "reused": False}


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()


def _prerequisite_learning_objects(vault: LoadedVault, anchors: Sequence[str]) -> set[str]:
    """LOs on the concepts the anchor LOs declare as prerequisites.

    Declared by the LO's own ``prerequisites`` (concept ids) or by a
    ``prerequisite`` relation edge into its concept. The anchors are excluded:
    a prerequisite question points below the item, never at it."""

    concepts: set[str] = set()
    for lo_id in anchors:
        learning_object = vault.learning_objects.get(lo_id)
        if learning_object is None:
            continue
        concepts.update(learning_object.prerequisites)
        concepts.update(
            edge.source for edge in vault.edges
            if edge.relation_type == "prerequisite" and edge.target == learning_object.concept
        )
    return {
        learning_object.id for learning_object in vault.learning_objects.values()
        if learning_object.concept in concepts
    } - set(anchors)


def _grounded_facet_targets(
    vault: LoadedVault,
    repository: Repository,
    facets: Sequence[str],
    *,
    question_type: str,
    item: PracticeItem | None,
    note: Any,
) -> dict[str, Any]:
    """The question-time facet -> LO mapping, grounded in the question's context.

    A facet two LOs both measure is not a relationship between them: a generic
    facet such as ``recall`` is shared across unrelated subjects. Targets are
    therefore drawn only from the LOs this question is about:

    - an item question (practice or feedback) targets its item's LO, and a note
      question (library) the note's related LOs;
    - a ``prerequisite`` question points below those, to the LOs their declared
      prerequisites name (``_prerequisite_learning_objects``).

    A facet resolves only when exactly one grounded LO is responsible for it
    (``scope_facets``). None or several leaves it unresolved, for the opt-in
    classifier. Each target's subject is recorded as of now: the item's own
    subject for its LO, else the target LO's primary subject.
    """

    if item is not None:
        anchors = [item.learning_object_id]
    elif note is not None:
        anchors = sorted({lo for lo in note.related_los if lo in vault.learning_objects})
    else:
        anchors = []
    if question_type == "prerequisite":
        scope = sorted(_prerequisite_learning_objects(vault, anchors))
    else:
        scope = anchors
    responsible = {
        lo_id: {vault.canonical_facet_id(f) for f in scope_facets(vault, lo_id, repository)}
        for lo_id in scope
    }
    if item is not None and item.learning_object_id in responsible:
        # The item's own facets are the item's LO's, whatever its scope says.
        responsible[item.learning_object_id] |= {
            vault.canonical_facet_id(str(f)) for f in item.evidence_facets
        }
    mapping: dict[str, list[str]] = {}
    for facet in sorted(facets):
        owners = [lo_id for lo_id in scope if facet in responsible[lo_id]]
        if len(owners) == 1:
            mapping[facet] = owners
    subjects: dict[str, str] = {}
    for lo_id in sorted({lo for owners in mapping.values() for lo in owners}):
        if item is not None and lo_id == item.learning_object_id:
            candidates = vault.subjects_for_item(item)
        else:
            candidates = vault.learning_objects[lo_id].subjects
        if candidates:
            subjects[lo_id] = candidates[0]
    return {"facet_learning_object_ids": mapping, "learning_object_subject_ids": subjects}


def _candidate_facets(
    vault: LoadedVault,
    repository: Repository,
    context: str,
    *,
    item: PracticeItem | None,
    note,
) -> list[str]:
    facets: set[str] = set()
    if item is not None:
        facets.update(str(facet) for facet in item.evidence_facets)
        facets.update(required_facets(vault, item.learning_object_id, repository))
    if context == "library" and note is not None:
        for lo_id in note.related_los:
            facets.update(required_facets(vault, lo_id, repository))
    return sorted({vault.canonical_facet_id(facet) for facet in facets})


def _thread(
    repository: Repository,
    *,
    context: str,
    practice_item_id: str | None,
    attempt_id: str | None,
    note_id: str | None,
    session_id: str | None,
    submission_id: str | None = None,
    workbench_session_id: str | None = None,
    aliases: AttemptAliases | None = None,
    reader_withheld: Any = None,
) -> list[dict[str, Any]]:
    """The earlier turns a question's model context carries. ``reader_withheld`` (the Reader's destination
    material: held out on the desktop, also exam material on the phone) decides which earlier same-span Reader
    answers are sent as written (:func:`sendable_reader_answer_md`)."""

    if context == "practice":
        # B3: only this attempt's turns (an earlier serving's are not this
        # conversation); Reader CA2 (K5, C6): only this submission's (and its
        # handoff's other identities, Astra batch review).
        events = practice_thread_events(repository, practice_item_id=practice_item_id, session_id=session_id,
                                        submission_id=submission_id, workbench_session_id=workbench_session_id,
                                        aliases=aliases)
    elif context == "feedback":
        events = repository.question_events(
            context="feedback", attempt_id=attempt_id, answer_status="answered"
        )
    elif context == "reader":
        # Prior reader exchanges on the SAME span only (note_id is the span key);
        # never the practice/feedback history, never cold attempt content (§7.6).
        events = repository.question_events(
            context="reader", note_id=note_id, answer_status="answered"
        )
    else:
        events = repository.question_events(
            context="library", note_id=note_id, answer_status="answered"
        )
    return [
        {
            "question_md": event["question_md"],
            # The conversation as the learner had it (a withheld worked answer
            # is its take step, Codex review F2).
            "answer_md": (sendable_reader_answer_md(event, reader_withheld) if context == "reader"
                          else delivered_answer_md(event)),
            "question_type": event["question_type"],
        }
        for event in events
    ]


#: What a model reads in place of an earlier Reader answer that drew on material now withheld from it (the
#: learner's question stays).
READER_ANSWER_WITHHELD = "[An earlier answer is left out: it drew on material that is now held out.]"


def reader_answer_places(event: Mapping[str, Any]) -> list[tuple[str, str]] | None:
    """Every ``(reading, span)`` a stored Reader question's answer may quote: its anchor, every passage the
    tutor was given, its citations, its excerpt and the passages it retrieved, read from the question row the
    tutor wrote. None when the row does not record what the tutor was given.

    Read from the question row rather than the Reader's ``reader_answer_submitted`` event
    (``reader_dialogue.ask_provenance``, which judges a branch's ancestors): a direct caller of
    :func:`ask_question` writes only this row."""

    stored = event.get("source_context")
    if not isinstance(stored, Mapping) or "source_spans" not in stored:
        return None
    anchor = str(stored.get("extraction_id") or "")
    places: list[tuple[str, str]] = []

    def add(value: Any) -> None:
        if isinstance(value, Mapping) and value.get("span_id"):
            places.append((str(value.get("extraction_id") or anchor), str(value["span_id"])))

    view = stored.get("reader_tutor") if isinstance(stored.get("reader_tutor"), Mapping) else {}
    for value in [stored, *(stored.get("source_spans") or []), *(stored.get("citations") or []),
                  view.get("excerpt")]:
        add(value)
    for key in (view.get("retrieval") or {}).get("span_keys") or []:
        reading, _, span = str(key).partition(":")  # as ``reader_tutor.shown_span_keys`` reads them
        if reading and span:
            places.append((reading, span))
    return places


def sendable_reader_answer_md(event: Mapping[str, Any], withheld: Any) -> str | None:
    """An earlier same-span Reader answer as a model may read it again: as delivered, or
    :data:`READER_ANSWER_WITHHELD` when ``withheld`` covers a passage it may quote, or its row does not say which
    passages those were. The answer's prose quotes what it was given and cited, so a mark made since it was
    answered withholds the answer too. ``withheld`` None (no destination named) sends it as delivered."""

    if withheld is None:
        return delivered_answer_md(event)
    places = reader_answer_places(event)
    if places is None or any(withheld.covers(reading, span) for reading, span in places):
        return READER_ANSWER_WITHHELD
    return delivered_answer_md(event)


#: Codex review F2 (K9, §7.5): the ladder's worked-help rungs a withheld
#: answer offers instead (the hint service's ``WORKED_LEVELS``).
WORKED_HELP_TAKE_LEVELS = (4, 5)
#: What the learner reads in the answer's place (§7.5's take step, inline).
WITHHELD_ANSWER_MD = (
    "That's worked help ◌ — it would show the answer. Take it from the ladder (work a piece of it for me · "
    "show me the worked answer), or ask something smaller."
)


#: Codex re-review F12: why a withheld answer cannot be saved or promoted.
WITHHELD_NOT_SAVED = "That answer was worked help, so it was not shown: take it from the hints instead."


def _worked_help_leaks(check: Callable[[str, Any], Sequence[str]], answer_md: str | None, item: Any) -> list[str]:
    """The hint service's leak control for an Ask answer at levels 1-3 (hints
    spec §4.6, through the adapter's ``check``): why the text would give the
    item's answer away, empty when it does not."""

    try:
        return list(check(str(answer_md or ""), item))
    except Exception:  # noqa: BLE001 - the overlap check (``leak_suspected``) still decides
        logger.warning("worked-help leak check failed", exc_info=True)
        return []


def withheld_record(answer_md: str | None, leaks: Sequence[str]) -> dict[str, Any]:
    """What a question row keeps of a withheld worked answer (Codex re-review
    F12): why it was withheld and a digest of the text (sha256 and length,
    as ``help_assists`` keeps the learner's work), never the text itself.
    Taking the worked help is the ladder's (rung 4 or 5, which writes its own
    help), so nothing ever needs the withheld text delivered; stored, any
    read, export or promotion path could expose it without that acceptance."""

    text = str(answer_md or "")
    return {
        "reason": "worked_help", "leaks": list(leaks), "take_levels": list(WORKED_HELP_TAKE_LEVELS),
        "answer_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "answer_chars": len(text),
    }


def answer_withheld(event: Mapping[str, Any]) -> bool:
    """Whether a stored question's answer was withheld as worked help (F2, F12)."""

    return ((event.get("source_context") or {}).get("withheld") or {}).get("reason") == "worked_help"


def delivered_answer_md(event: Mapping[str, Any]) -> str | None:
    """The answer the learner was shown for a stored question: a withheld
    worked answer (Codex review F2) reads as its take step, never the text."""

    if answer_withheld(event):
        return WITHHELD_ANSWER_MD
    return event.get("answer_md")


def _with_step_focus(learner_draft_md: str | None, about_step: int | None) -> str | None:
    """Reader CA2 (§7.6): a question asked under one step says so to the tutor
    (the steps stay the learner's work, as B1 sends them)."""

    if about_step is None or not (learner_draft_md and learner_draft_md.strip()):
        return learner_draft_md
    return f"{learner_draft_md}\n\n(The learner's question is about step {int(about_step)}.)"


def _tutor_context_hash(context: TutorQAContext) -> str:
    payload = json.dumps(tutor_context_payload(context), sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _build_context(
    vault: LoadedVault,
    repository: Repository,
    *,
    context: str,
    question_md: str,
    candidates: list[str],
    thread: list[dict[str, Any]],
    item: PracticeItem | None,
    attempt: dict[str, Any] | None,
    note,
    note_id: str | None,
    extraction_id: str | None = None,
    span_id: str | None = None,
    answer_mode: str | None = None,
    selection_span_ids: Sequence[str] = (),
    selection_quote_md: str | None = None,
    provided_source_spans: list[dict[str, Any]] | None = None,
    learner_draft_md: str | None = None,
    reader_withheld: Any = None,
    delivery_receipt: dict[str, Any] | None = None,
    linked_reference_filter: LinkedReferenceFilter | None = None,
    reader_lookup: tuple[Any, Mapping[str, Any], Any] | None = None,
    reader_binding: reader_modes.BoundAsk | None = None,
    now_iso: str | None = None,
) -> TutorQAContext:
    """The tutor's context. ``delivery_receipt`` (when given) receives the
    source delivery's receipt when it records something: a trim or drop at
    ``tutor_qa.context_token_budget``, or a reference followed or not.

    ``reader_lookup`` (RW1c: retrieved spans or None, the retrieval's
    manifest, the request) adds the retrieved passages after the selection
    and its neighbours and returns a :class:`ReaderTutorQAContext`.
    ``reader_binding`` (RW1c fix round 5, R1 and R2) guards the Reader
    context with the bound item's guard, retrieval on or off: the selection,
    its neighbours and the blocks they cite, and every earlier answer in the
    thread (``reader_modes.guard_thread``).

    Teacher TE0 (spec_teacher_v1 §15.2): a practice, feedback or library
    context carries the learner's confidence events on its topics
    (``learner_confidence``, ``learnloop.confidence_events``: each tap or
    hedge read with its outcome, protected attempts left out, fail closed),
    absent with none. The Reader context builds none here: with the
    learner-blindness relax on (``reader_tutor.learner_state_enabled``) the
    adapter's ``reader_learner_state`` adds it, and the learner state, to the
    context ``ask_question`` built; off, its manifest carries no learner
    ability reading (design A.2)."""

    # Every context that carries an item's stem, key or rubric is built here: a caller that skipped the question's own
    # refusal (an opening, a later context) still sends nothing of an item an assessment holds.
    refuse_held_item(repository, item)
    if reader_binding is not None:
        refuse_held_item(repository, reader_binding.item)
    settings = vault.config.tutor_qa
    if context == "reader" and provided_source_spans is not None:
        # RW4a: a reader question grounded in the learner's pinned passages
        # (the injected provider already applied the policy's filters), held
        # to ``tutor_qa.context_token_budget`` like every delivery (Codex
        # review F7): in order, the first that does not fit trimmed, the rest
        # dropped, the receipt on the question's ``source_context.delivery``.
        pinned_spans, receipt = apply_budget([dict(span) for span in provided_source_spans],
                                             settings.context_token_budget)
        if delivery_receipt is not None and notable(receipt):
            delivery_receipt.update(receipt)
        return TutorQAContext(
            context="reader",
            question_md=question_md,
            candidate_facets=[],
            thread=thread,
            source_spans=pinned_spans,
            answer_mode=answer_mode or READER_ANSWER_MODE_DEFAULT,
        )
    if context == "reader":
        # The reader_context_manifest_v1 (design A.2): the exact span(s) in view
        # (the learner's selection + neighbours) + the question + the chosen
        # mode. It MUST NOT carry the learner ability estimate, any
        # assessment-reserved surface's statement/rubric, or any cold in-flight
        # response -- so no note body, no rubric, no expected answer, no
        # diagnostic decision, no candidate facets.
        reader_spans, receipt = _reader_delivery(
            repository,
            extraction_id,
            span_id,
            selection_span_ids=selection_span_ids,
            selection_quote_md=selection_quote_md,
            withheld=reader_withheld,
            budget_tokens=settings.context_token_budget,
            resolve_references=settings.resolve_references,
            expanded=settings.expanded_delivery,
        )
        if delivery_receipt is not None and notable(receipt):
            delivery_receipt.update(receipt)
        guarded: dict[str, int] = {}
        if reader_binding is not None and reader_binding.context_guard is not None:
            # Fix round 5 (R1): bound, the item's guard holds for the
            # complete delivered context whatever the retrieval switch. The
            # thread arrives already planned (``ask_question``:
            # ``reader_modes.plan_bound_delivery``, fix round 7).
            reader_spans, guarded = reader_binding.context_guard(reader_spans)
        if reader_lookup is not None:
            return _reader_lookup_context(
                repository, reader_spans, reader_lookup, question_md=question_md, thread=thread,
                answer_mode=answer_mode, withheld=reader_withheld, delivery_receipt=delivery_receipt,
                budget_tokens=settings.context_token_budget, expanded=settings.expanded_delivery,
                guard=reader_binding.context_guard if reader_binding is not None else None, guarded=guarded,
                explorable=tutor_explorable_enabled(vault), show_me=tutor_show_me_enabled(vault),
            )
        if delivery_receipt is not None and guarded:
            delivery_receipt["item_bound_withheld"] = dict(sorted(guarded.items()))
        return TutorQAContext(
            context="reader",
            question_md=question_md,
            candidate_facets=[],
            thread=thread,
            source_spans=reader_spans,
            answer_mode=answer_mode or READER_ANSWER_MODE_DEFAULT,
        )

    lo_summaries: list[dict[str, Any]] = []
    lo_ids: list[str] = []
    if item is not None:
        lo_ids = [item.learning_object_id]
    elif note is not None:
        lo_ids = list(note.related_los)
    for lo_id in lo_ids:
        lo = vault.learning_objects.get(lo_id)
        if lo is not None:
            lo_summaries.append({"id": lo.id, "title": lo.title, "summary": lo.summary})

    source_spans = _delivered_source_spans(
        vault, repository, context=context, item=item, lo_ids=lo_ids,
        provided_source_spans=provided_source_spans, delivery_receipt=delivery_receipt,
        linked_reference_filter=linked_reference_filter,
    )

    rubric = vault.rubric_for_item(item) if item is not None else None
    expected = None
    if item is not None:
        expected = (
            item.expected_answer
            if isinstance(item.expected_answer, str)
            else json.dumps(item.expected_answer, sort_keys=True)
        )

    learner_answer = None
    grading_feedback = None
    if context == "feedback" and attempt is not None:
        learner_answer = attempt.get("learner_answer_md")
        metadata = repository.fetch_attempt_feedback_metadata(attempt["id"]) or {}
        grading_feedback = {
            "rubric_score": attempt.get("rubric_score"),
            "correctness": attempt.get("correctness"),
            "feedback_md": metadata.get("feedback_md"),
            "fatal_errors": metadata.get("fatal_errors") or [],
            "criterion_evidence": [
                {
                    "criterion_id": row.get("criterion_id"),
                    "points_awarded": row.get("points_awarded"),
                    "evidence": row.get("evidence"),
                }
                for row in _grading_evidence_rows(repository, attempt["id"])
            ],
        }

    if learner_answer is None and learner_draft_md and learner_draft_md.strip():
        # S4's "Explain this with my work": the learner's current draft.
        learner_answer = learner_draft_md
    return TutorQAContext(
        # Reader CA2 (§7.4): the help style's mode, practice and feedback only
        # (None: today's prompt, byte for byte).
        answer_mode=answer_mode if context in ("practice", "feedback") else None,
        context=context,
        question_md=question_md,
        candidate_facets=candidates,
        thread=thread,
        # The question as the learner was shown it (round 3: a required
        # method's instruction is rendered after the statement).
        practice_item_prompt=presented_prompt(item.prompt, item.required_method) if item is not None else None,
        expected_answer=expected,
        rubric=rubric.model_dump() if rubric is not None else None,
        learner_answer_md=learner_answer,
        grading_feedback=grading_feedback,
        note_title=note_id,
        note_body=note.body if note is not None else None,
        learning_object_summaries=lo_summaries,
        diagnostic_decision=_diagnostic_decision_for(vault, repository, item, context),
        source_spans=source_spans,
        learner_confidence=confidence_events.safe_learner_events(
            vault, repository, learning_object_ids=lo_ids, before_iso=now_iso or utc_now_iso(),
            titles={lo.id: lo.title for lo in vault.learning_objects.values()}),
    )


def _reader_lookup_context(
    repository: Repository,
    reader_spans: list[dict[str, Any]],
    reader_lookup: tuple[Any, Mapping[str, Any], Any],
    *,
    question_md: str,
    thread: list[dict[str, Any]],
    answer_mode: str | None,
    withheld: Any,
    delivery_receipt: dict[str, Any] | None,
    budget_tokens: int,
    expanded: bool,
    guard: Any = None,
    guarded: Mapping[str, int] | None = None,
    explorable: bool = False,
    show_me: bool = False,
) -> ReaderTutorQAContext:
    """RW1c's Reader context: the selection and its neighbours first, then the
    retrieved passages (each its complete canonical block unless
    ``tutor_qa.expanded_delivery`` is off; a held-out one never), all within
    ``tutor_qa.context_token_budget``; and what the three modes need
    (``books_cover``, the intent, how the passages differ, the learner's work)."""

    retrieved, manifest, request = reader_lookup
    spans = [dict(span) for span in retrieved or ()]
    if spans and expanded:
        spans, _completed = hydrate(BlockSource(repository.sqlite_path), spans)
    guarded = dict(guarded or {})
    if guard is not None:
        # Item-bound (Codex review F3): the item's scope, role and
        # answer-overlap guards hold for the COMPLETE delivered context -- the
        # selection, its neighbours and the blocks they cite (guarded by the
        # caller, ``_build_context``, retrieval on or off: fix round 5, R1)
        # and the retrieved passages (after hydration, which may complete a
        # block) -- not only for what retrieval added.
        spans, far = guard(spans)
        for key, value in far.items():
            guarded[key] = guarded.get(key, 0) + value
    kept, receipt = reader_modes.deliver(reader_spans, spans, budget_tokens=budget_tokens, withheld=withheld)
    if guard is not None:
        # Fix round 8 (R1's audit): the budget may trim a passage after the
        # guard read it whole, and a trimmed text can state what the whole
        # did not ("2/130" cut to "2/13"); the guard reads what is delivered.
        kept, trimmed = guard(kept)
        for key, value in trimmed.items():
            guarded[key] = guarded.get(key, 0) + value
    if delivery_receipt is not None and guarded:
        delivery_receipt["item_bound_withheld"] = dict(sorted(guarded.items()))
    if delivery_receipt is not None and spans:
        delivery_receipt["retrieved"] = receipt["retrieved"]
        if receipt.get("trimmed") or receipt.get("dropped"):
            delivery_receipt["lookup_budget"] = {key: receipt[key] for key in
                                                 ("budget_tokens", "used_tokens", "trimmed", "dropped")}
    # RW5b: with figure offers on, the same context asks for the explorable
    # judgment (its own prompt version and answer model; no new field), and
    # only when an equation or figure block is among the delivered passages:
    # with nothing to judge, the request is RW1c's, byte for byte.
    if explorable:
        from learnloop.figure_admission import offerable_blocks

        kinds = offerable_blocks(repository, [
            (str(span.get("extraction_id")), str(span.get("span_id"))) for span in kept
            if span.get("extraction_id") and span.get("span_id")])
        explorable = bool(kinds)
        if explorable:
            # Codex review F7: each equation or figure block is marked
            # (``block``), as the organizer marks its candidates, so a figure
            # whose text is only its caption is still judged.
            kept = [{**span, "block": kinds[key]} if (key := (str(span.get("extraction_id")),
                                                               str(span.get("span_id")))) in kinds else span
                    for span in kept]
    context_type = ReaderTutorExplorableQAContext if explorable else ReaderTutorQAContext
    if show_me and guard is None and getattr(request, "policy", "reading") == "reading":
        # RW5d P1: the optional figure goal, whatever is delivered (its own
        # prompt version); never for a question bound to an item or asked
        # during a check on your own (SM4: P1 builds nothing in attempts).
        context_type = ReaderTutorExplorableShowMeQAContext if explorable else ReaderTutorShowMeQAContext
    return context_type(
        context="reader",
        question_md=question_md,
        candidate_facets=[],
        thread=thread,
        source_spans=kept,
        answer_mode=answer_mode or READER_ANSWER_MODE_DEFAULT,
        reader_tutor={
            "books_cover": manifest.get("books_cover"),
            "intent": getattr(request, "intent", "explain"),
            "label": manifest.get("label"),
            "learner_work": list(getattr(request, "learner_work", None) or []),
        },
    )


def _delivered_source_spans(
    vault: LoadedVault,
    repository: Repository,
    *,
    context: str,
    item: PracticeItem | None,
    lo_ids: list[str],
    provided_source_spans: list[dict[str, Any]] | None,
    delivery_receipt: dict[str, Any] | None,
    linked_reference_filter: LinkedReferenceFilter | None = None,
) -> list[dict[str, Any]]:
    """A practice, feedback or library turn's source spans, as delivered.

    ING M8 §9.2: at most ``_MAX_CITATION_SPANS`` chosen spans (the provider's
    picks or pins, else the learning objects' linked spans), each its complete
    canonical block (the linked spans arrive cut at 600 characters), plus the
    numbered blocks they cite (``referenced``: the provider resolves its own
    within its scope; a linked span's under the injected
    ``linked_reference_filter``, the same teaching scope and item exclusions,
    and none without it), all within ``tutor_qa.context_token_budget``.

    ``tutor_qa.expanded_delivery = false`` (the kill switch, Codex review F5)
    restores the predecessor's passages: the provider's spans as it cut them
    (600 characters, ``source_retrieval.tutor.span_context``) and the linked
    spans at their 600-character cut, not completed; a referenced block is
    cut the same way."""

    settings = vault.config.tutor_qa
    expanded = settings.expanded_delivery
    source = BlockSource(repository.sqlite_path)
    references = References()
    if provided_source_spans is not None:
        provided = [dict(span) for span in provided_source_spans]
        chosen = [span for span in provided if span.get("relation") != "referenced"][:_MAX_CITATION_SPANS]
        keys = {(str(span.get("extraction_id")), str(span.get("span_id"))) for span in chosen}
        cited = [span for span in provided if span.get("relation") == "referenced"
                 and tuple(str(part) for part in span.get("referenced_from") or ()) in keys]
        chosen, completed = hydrate(source, chosen) if expanded else (chosen, 0)
        candidates = chosen + cited
    else:
        linked = _source_spans(vault, repository, lo_ids)
        allow = (linked_reference_filter(vault, repository, context=context, learning_object_ids=list(lo_ids),
                                         item=item)
                 if linked_reference_filter is not None else None)
        if allow is not None and linked:
            # K6-3: the linked spans are the fallback when retrieval declines
            # or fails, so they pass the rules a retrieved span (and their own
            # references) pass, before any text is read: an LO's link to a
            # block that is also the practised item's solution must not hand
            # it to the tutor, or to a citation chip, because verification
            # was unavailable.
            linked, withheld = _admitted_linked(source, linked, allow)
            if withheld and delivery_receipt is not None:
                delivery_receipt["linked_withheld"] = withheld
        chosen, completed = hydrate(source, linked) if expanded else (linked, 0)
        candidates = list(chosen)
        if settings.resolve_references and chosen and allow is not None:
            keys = {(str(span.get("extraction_id")), str(span.get("span_id"))) for span in chosen}
            references = follow_references(source, chosen, allow=allow, delivered=keys)
            if not expanded:
                references.spans = [predecessor_cut(span, SPAN_CHARS) for span in references.spans]
            candidates += references.spans
    spans, receipt = apply_budget(candidates, settings.context_token_budget)
    if not references.empty:
        receipt["references"] = references.describe()
    if delivery_receipt is not None and notable(receipt):
        delivery_receipt.update(receipt, completed=completed)
    return spans


def _admitted_linked(source: BlockSource, spans: list[dict[str, Any]],
                     allow: BlockFilter) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The linked spans ``allow`` admits, and those it withheld with why (K6-3).

    A span whose block cannot be read cannot be judged, so it is withheld
    (fail closed), never delivered on the strength of its link alone."""

    kept: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    for span in spans:
        extraction_id, span_id = str(span.get("extraction_id")), str(span.get("span_id"))
        block = source.block(extraction_id, span_id)
        reason = "its passage could not be read" if block is None else allow(extraction_id, block)
        if reason is None:
            kept.append(span)
        else:
            withheld.append({"extraction_id": extraction_id, "span_id": span_id, "reason": reason})
    return kept, withheld


def _context_learning_objects(item: PracticeItem | None, note: Any) -> list[str]:
    """The LOs a non-reader question is about: its item's, or its note's related LOs."""

    if item is not None:
        return [item.learning_object_id]
    if note is not None:
        return list(note.related_los)
    return []


def _provided_source_spans(
    vault: LoadedVault,
    repository: Repository,
    provider: SourceSpanProvider,
    *,
    context: str,
    question_md: str,
    learning_object_ids: list[str],
    item: PracticeItem | None,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    """The injected span provider's choice; any failure keeps the linked spans.

    The receipt records the provider's wall time (``timings_ms.total``) on
    every path, failures included, unless the provider timed its own steps.
    """

    started = time.monotonic()
    try:
        spans, manifest = provider(
            vault, repository, context=context, question_md=question_md,
            learning_object_ids=learning_object_ids, item=item,
        )
    except Exception as exc:  # noqa: BLE001 - retrieval is context; never lose the question
        logger.warning("tutor source retrieval failed: %s", type(exc).__name__)
        return None, {"basis": "lo_provenance", "reason": f"retrieval failed ({type(exc).__name__})",
                      "timings_ms": {"total": int(round((time.monotonic() - started) * 1000))}}
    if spans is not None:
        spans = [dict(span) for span in spans]
    if manifest is None:
        return spans, None
    manifest = dict(manifest)
    manifest.setdefault("timings_ms", {"total": int(round((time.monotonic() - started) * 1000))})
    return spans, manifest


def _suggested_learning_objects(
    vault: LoadedVault,
    repository: Repository,
    suggester: LearningObjectSuggester,
    *,
    extraction_id: str,
    span_id: str,
) -> list[dict[str, Any]]:
    try:
        return [dict(entry) for entry in suggester(vault, repository, extraction_id=extraction_id,
                                                   span_id=span_id)]
    except Exception as exc:  # noqa: BLE001 - a suggestion is optional
        logger.warning("learning-object suggestion failed: %s", type(exc).__name__)
        return []


def _source_spans(
    vault: LoadedVault, repository: Repository, lo_ids: list[str]
) -> list[dict[str, Any]]:
    """Bounded semantic-authority source spans for the LO(s) in tutor context (§9.2).

    Reuses the cross-source span builder (semantic authority first, alternates for
    variety, held-out excluded) and caps the TOTAL across LOs so the context does
    not grow with source count (KM §12.9). Degrades to [] when no links exist."""

    from learnloop.content.authoring.practice_leakage import build_cross_source_spans

    spans: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for lo_id in lo_ids:
        for span in build_cross_source_spans(
            vault, repository, lo_id, max_spans_per_item=_MAX_CITATION_SPANS
        ):
            key = (span.extraction_id, span.span_id)
            if key in seen:
                continue
            seen.add(key)
            spans.append(span.as_dict())
            if len(spans) >= _MAX_CITATION_SPANS:
                return spans
    return spans


def _reader_source_spans(
    repository: Repository,
    extraction_id: str | None,
    span_id: str | None,
    *,
    selection_span_ids: Sequence[str] = (),
    selection_quote_md: str | None = None,
    withheld: Any = None,
    budget_tokens: int = DEFAULT_CONTEXT_TOKEN_BUDGET,
    resolve_references: bool = True,
    expanded: bool = True,
) -> list[dict[str, Any]]:
    """The reader manifest's citable spans (:func:`_reader_delivery`)."""

    return _reader_delivery(
        repository, extraction_id, span_id, selection_span_ids=selection_span_ids,
        selection_quote_md=selection_quote_md, withheld=withheld, budget_tokens=budget_tokens,
        resolve_references=resolve_references, expanded=expanded,
    )[0]


def _reader_delivery(
    repository: Repository,
    extraction_id: str | None,
    span_id: str | None,
    *,
    selection_span_ids: Sequence[str] = (),
    selection_quote_md: str | None = None,
    withheld: Any = None,
    budget_tokens: int = DEFAULT_CONTEXT_TOKEN_BUDGET,
    resolve_references: bool = True,
    expanded: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Block-level spans for the reader manifest (§7.6) and their delivery receipt.

    In priority order, as citable {extraction_id, span_id, label, text}
    spans (the tutor may cite ONLY these): the learner's exact quote, every
    block the selection covers (``in_view``), the numbered blocks those cite
    (``referenced``, ``context_delivery.follow_references``), the nearest
    content blocks around the selection on both sides (``surrounding``, i-1
    and i+1 first, then widening to ``NEIGHBOUR_RADIUS``; ``offset`` is the
    signed distance), then what those neighbours cite. Every passage is its
    complete canonical block; ``budget_tokens`` bounds the whole list
    (``context_delivery.apply_budget``). NOT the P3 annotation layer. Degrades
    to [] when the span cannot be resolved.

    ``expanded`` false (``tutor_qa.expanded_delivery``, the kill switch;
    Codex review F5) restores the predecessor's window: the span view's three
    blocks before and after the primary block (furniture and empty blocks
    included), each a 240-character preview, until the list holds max(4,
    spans + 2) spans; a referenced block is then a preview too.

    ``withheld`` (the held-out material, ``content.sources.exam_material``):
    a neighbour or referenced block it covers is never in the manifest (exam
    protection; a selection in it never reaches here, ``ask_question``
    refuses it)."""

    if not extraction_id or not span_id:
        return [], {}
    source = BlockSource(repository.sqlite_path)
    text = source.extraction(extraction_id)
    primary = text.position(span_id) if text is not None else None
    if text is None or primary is None:
        return [], {}
    extraction_id = str(extraction_id)

    def _refused(owner: str, block: Any) -> str | None:
        if withheld is not None and withheld.covers(owner, str(block.span_id)):
            return "held-out material"
        return None

    def _span(block: Any, relation: str, **extra: Any) -> dict[str, Any]:
        return {"extraction_id": extraction_id, "span_id": block.span_id,
                "label": passage_label(block.text), "text": block.text, "relation": relation, **extra}

    spans: list[dict[str, Any]] = []
    # The exact selected passage leads: it tells the tutor which PART of the
    # in-view blocks the question is about (a multi-block selection is joined
    # client-side in reading order). Anchored to the primary block, so the
    # citation contract (extraction_id/span_id pairs from this list) holds.
    if selection_quote_md and selection_quote_md.strip():
        spans.append({"extraction_id": extraction_id, "span_id": span_id, "label": "learner selection",
                      "text": selection_quote_md, "relation": "selected_text"})
    spans.append(_span(text.blocks[primary], "in_view"))
    in_view = [primary]
    # Every other block the selection covers is in view too (bounded).
    for extra_id in list(dict.fromkeys(selection_span_ids))[:_MAX_SELECTION_SPANS]:
        position = text.position(extra_id)
        if extra_id == span_id or position is None:
            continue
        in_view.append(position)
        spans.append(_span(text.blocks[position], "in_view"))
    delivered = {(extraction_id, str(span["span_id"])) for span in spans}
    cited = References()
    if resolve_references:
        cited = follow_references(source, spans, allow=_refused, delivered=delivered)
        if not expanded:
            cited.spans = [predecessor_cut(span, PREVIEW_CHARS) for span in cited.spans]
        delivered |= {(extraction_id, str(span["span_id"])) for span in cited.spans}
    if not expanded:
        return _predecessor_reader_delivery(text, primary, spans, cited, _refused, budget_tokens)
    neighbours: list[dict[str, Any]] = []
    withheld_neighbours = 0
    for position, offset in neighbour_order(text, min(in_view), max(in_view)):
        block = text.blocks[position]
        if (extraction_id, block.span_id) in delivered:
            continue
        if _refused(extraction_id, block) is not None:
            withheld_neighbours += 1
            continue
        neighbours.append(_span(block, "surrounding", offset=offset))
        delivered.add((extraction_id, block.span_id))
    further = References()
    if resolve_references:
        further = follow_references(source, neighbours, allow=_refused, delivered=delivered,
                                    max_references=max(0, MAX_REFERENCES - len(cited.resolved)))
    kept, receipt = apply_budget([*spans, *cited.spans, *neighbours, *further.spans], budget_tokens)
    receipt["neighbours"] = {"radius": NEIGHBOUR_RADIUS, "delivered": len(neighbours),
                             "withheld": withheld_neighbours}
    receipt["references"] = {"resolved": [*cited.resolved, *further.resolved],
                             "unresolved": [*cited.unresolved, *further.unresolved]}
    return kept, receipt


def _predecessor_reader_delivery(
    text: Any,
    primary: int,
    spans: list[dict[str, Any]],
    cited: References,
    refused: BlockFilter,
    budget_tokens: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The predecessor's Reader window (``tutor_qa.expanded_delivery = false``).

    As ``reader.span_view`` gave it before the tutor delivery fixes: the three
    ordinal-adjacent blocks before the primary block, then the three after
    (furniture and empty blocks included), each cut to its 240-character
    preview, a held-out one skipped, until the list holds max(4, spans + 2)
    spans (the quote and the blocks in view count; references do not)."""

    extraction_id = text.extraction_id
    limit = max(_MAX_CITATION_SPANS, len(spans) + 2)
    referenced = {str(span["span_id"]) for span in cited.spans}
    neighbours: list[dict[str, Any]] = []
    withheld_neighbours = 0
    for position in predecessor_window(text, primary):
        if len(spans) + len(neighbours) >= limit:
            break
        block = text.blocks[position]
        if str(block.span_id) in referenced:
            continue
        if refused(extraction_id, block) is not None:
            withheld_neighbours += 1
            continue
        preview = (block.text or "")[:PREVIEW_CHARS]
        neighbours.append({"extraction_id": extraction_id, "span_id": block.span_id,
                           "label": passage_label(preview), "text": preview, "relation": "surrounding"})
    kept, receipt = apply_budget([*spans, *cited.spans, *neighbours], budget_tokens)
    receipt["neighbours"] = {"window": "predecessor", "radius": PREDECESSOR_RADIUS,
                             "delivered": len(neighbours), "withheld": withheld_neighbours}
    receipt["references"] = cited.describe()
    return kept, receipt


def _diagnostic_decision_for(
    vault: LoadedVault, repository: Repository, item: PracticeItem | None, context: str
) -> dict[str, Any] | None:
    """The §12.1 typed transition decision steering post-diagnosis tutoring.

    Attached only when the item's LO has no open episode (measurement has
    ended — attaching it mid-measurement would lift the no-reveal guardrail
    while a block is still measuring) and the latest closed episode persisted
    a decision on its way into tutoring. An unanswered opening episode
    placement ignores is not measuring anything (owner decision 2026-10-12).

    Only a typed transition counts (Codex re-review F2). ``target_decision``
    also records how an episode was opened or relocked, as ``{"kind": ...}``
    (an opening episode a door adopted, the causal quick check), until a block
    routes it into tutoring and overwrites it with the typed decision, which
    has no ``kind``. An episode that completed without a gap keeps that stamp;
    it is no decision, so it neither opens the tutor nor reaches the model.
    """

    if item is None or context not in ("practice", "feedback"):
        return None
    lo_id = item.learning_object_id
    from learnloop.placement.state import servable_open_episode

    if servable_open_episode(vault, repository, lo_id) is not None:
        return None
    for episode in reversed(repository.probe_episodes_for_learning_object(lo_id)):
        decision = episode.target_decision
        if (
            episode.status in ("complete", "converted_to_tutoring")
            and isinstance(decision, Mapping)
            and decision
            and "kind" not in decision
        ):
            return dict(decision)
    return None


def _grading_evidence_rows(repository: Repository, attempt_id: str) -> list[dict[str, Any]]:
    rows = repository.fetch_grading_evidence(attempt_id)
    normalized: list[dict[str, Any]] = []
    for row in rows:
        if isinstance(row, dict):
            normalized.append(row)
        else:
            normalized.append(
                {
                    "criterion_id": getattr(row, "criterion_id", None),
                    "points_awarded": getattr(row, "points_awarded", None),
                    "evidence": getattr(row, "evidence", None),
                }
            )
    return normalized
