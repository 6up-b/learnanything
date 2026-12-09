"""Learner controls and the shared diagnostic client contract.

"Stop diagnosing and teach me" settles committed answers and releases their
feedback, invalidates the active presentation, records a typed transition,
converts the episode to tutoring, and opens a post-intervention segment.
The client contract exposes the next observation number, assistance
restrictions, delayed-feedback message, and available learner actions.
A read-only next-item peek supports continuing an active diagnostic block.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.repositories import Repository
from learnloop.vault.models import LoadedVault
from learnloop.diagnosis.probe_episodes import (
    EligibleInstrument,
    eligible_instruments,
    episode_hypothesis_set,
    episode_posterior,
)
from learnloop.diagnosis.probe_blocks import (
    first_error_from_block,
    block_observation_rows,
    build_typed_transition_decision,
    end_diagnostic_block,
    settle_block_answers,
)
from learnloop.diagnosis.probe_completion import (
    set_target_decision,
    voi_probe_site_active,
)


PROBE_ASSISTANCE_RESTRICTIONS = {
    "hints_disabled": True,
    "ask_tutor_disabled": True,
    "worked_example_disabled": True,
    "answer_reveal_disabled": True,
    "feedback_deferred": True,
}


@dataclass(frozen=True)
class StoppedCheck:
    """What `Stop diagnosing and teach me` did: the typed transition decision it
    persisted, and the block's committed answers' feedback it released."""

    decision: dict[str, Any]
    released_feedback: list[dict[str, Any]]


def stop_diagnosing_and_teach(
    vault: LoadedVault,
    repository: Repository,
    learning_object_id: str,
    *,
    clock: Clock | None = None,
) -> StoppedCheck | None:
    """`Stop diagnosing and teach me`: settle the block's committed answers, end
    measurement, open a post-intervention state segment, and persist a typed
    transition decision (§12.1)."""

    episode = repository.open_probe_episode(learning_object_id)
    if episode is None:
        return None

    # The attempt pipeline deferred these answers' normalization, diagnosis and
    # feedback to a block end that the conversion below means never runs. No
    # model client, as the attempt step's block end: normalization then asks no
    # model. Before the posterior, which the block end also reads after it.
    released_feedback, _ = settle_block_answers(vault, repository, episode, ai_client=None, clock=clock)
    # One transaction from the reread to the conversion: the probe router's continuation job decides inside its own
    # transaction against the episode as it then stands, so it either sees the episode converted and records nothing,
    # or it committed first and its pin is ended here.
    with repository.atomic():
        episode = repository.probe_episode(episode.id)
        if episode is None or repository.open_probe_episode(learning_object_id) is None:
            return None
        posterior = episode_posterior(vault, repository, episode)
        active = repository.active_probe_presentation(episode.id)
        if active is not None:
            repository.end_probe_presentation(active.id, end_reason="invalidated", clock=clock)

        decision = build_typed_transition_decision(
            vault,
            repository,
            episode,
            posterior,
            first_error_step_or_claim=first_error_from_block(
                block_observation_rows(repository, episode)
            ),
        )
        repository.update_probe_episode_status(
            episode.id,
            status="converted_to_tutoring",
            completion_reason="converted_to_tutoring",
            completed_at=utc_now_iso(clock),
            clock=clock,
        )
        set_target_decision(repository, episode.id, decision, clock=clock)
        repository.open_state_segment(
            learning_object_id=learning_object_id,
            probe_episode_id=episode.id,
            reason="tutoring_transition",
            clock=clock,
        )
    return StoppedCheck(decision=decision, released_feedback=released_feedback)


def episode_contract(
    vault: LoadedVault,
    repository: Repository,
    learning_object_id: str,
) -> dict[str, Any] | None:
    """The probe UX contract for one LO, or None when no episode is active.

    Shared by the Tauri sidecar and the Textual UI so both surfaces enforce
    the same measurement conditions (§12).
    """

    episode = repository.open_probe_episode(learning_object_id)
    if episode is None or episode.status != "in_progress":
        return None
    posterior = episode_posterior(vault, repository, episode)
    qualifying = posterior.qualifying_observations if posterior is not None else 0
    contract = {
        "episode_id": episode.id,
        "status": episode.status,
        "observation_number": qualifying + 1,
        "maximum_observations": episode.maximum_observations,
        "forced_attempt_type": "diagnostic_probe",
        "restrictions": dict(PROBE_ASSISTANCE_RESTRICTIONS),
        "capability_summary": "Checking what you already know so practice can target the right gap.",
        "feedback_note": "Feedback is delayed until this short diagnostic block completes.",
        "actions": {"stop_and_teach": True, "leave_and_resume": True},
    }
    if voi_probe_site_active(vault):
        # mvp-0.21: the episode asks while the next question is worth its
        # minutes, not up to ``maximum_observations`` (outside a calibration
        # session), so a surface must not say "of up to N".
        contract["value_stopping"] = True
    return contract


#: :func:`router_next`'s states: the router has not decided the next question yet; its question stands; the episode
#: is done (its status says how: complete, parked for questions, converted to teaching).
PENDING = "pending"
STANDING = "standing"
COMPLETED = "completed"


@dataclass(frozen=True)
class RouterNext:
    """Where a router-owned episode's next question stands, for every client's "Continue"."""

    state: str
    episode_id: str
    practice_item_id: str | None = None
    presentation_id: str | None = None
    episode_status: str | None = None
    completion_reason: str | None = None


def router_next(vault: Any, repository: Any, learning_object_id: str, *, episode_id: str | None = None,
                clock: Clock | None = None) -> RouterNext | None:
    """The one resolver of a router-owned episode's next question, which the desktop's and the terminal's Continue
    both read: ``pending`` (the router's decision job has not decided yet: no door commits another instrument),
    ``standing`` (the exact presentation the router's decision pinned: open and answer that one) or ``completed``
    (the transition: the episode's status and reason). None when the episode is no router's (the ordinary peek
    applies). A pin whose item became protected or ineligible (``item_refusals``) is retired here, unshown, and the
    router decides again (``pending``). ``episode_id`` names the episode a block end reported (a completed episode is
    no longer the learning object's open one)."""

    from learnloop.algorithm_versions import probe_router_on
    from learnloop.diagnosis.probe_episodes import item_refusals, router_pinned_item, router_selected_episode

    if not probe_router_on(vault.config):
        return None
    episode = (repository.probe_episode(episode_id) if episode_id is not None
               else repository.open_probe_episode(learning_object_id))
    if episode is None or str(episode.learning_object_id) != str(learning_object_id):
        return None
    if not router_selected_episode(vault, repository, episode):
        return None
    if episode.status != "in_progress":
        return RouterNext(COMPLETED, str(episode.id), episode_status=str(episode.status),
                          completion_reason=episode.completion_reason)
    item_id = router_pinned_item(repository, episode)
    standing = repository.active_probe_presentation(str(episode.id)) if item_id is not None else None
    if item_id is not None and standing is not None:
        item = vault.practice_items.get(item_id)
        if item is not None and not item_refusals(vault, repository, [item]):
            return RouterNext(STANDING, str(episode.id), practice_item_id=item_id, presentation_id=str(standing.id))
        # Protected or no longer eligible since it was pinned: retired unshown; its boundary reopens.
        repository.end_probe_presentation(standing.id, end_reason="invalidated", clock=clock)
    return RouterNext(PENDING, str(episode.id))


def next_probe_item(
    vault: LoadedVault,
    repository: Repository,
    learning_object_id: str,
) -> EligibleInstrument | None:
    """The item that would be served next for this LO's open episode, or None.

    Read-only peek (§5.7 continuity) — unlike `commit_item_presentation`, this
    never writes a presentation. The Tauri UI uses it to jump straight to the
    next observation within an in-progress block instead of round-tripping
    through the general queue between every attempt.
    """

    episode = repository.open_probe_episode(learning_object_id)
    if episode is None or episode.status != "in_progress":
        return None
    hypothesis_set = episode_hypothesis_set(repository, episode)
    if hypothesis_set is None:
        return None
    posterior = episode_posterior(vault, repository, episode, hypothesis_set=hypothesis_set)
    candidates = eligible_instruments(
        vault,
        repository,
        episode,
        hypothesis_set=hypothesis_set,
        posterior=posterior.posterior if posterior is not None else None,
    )
    if not candidates:
        return None
    # §11.1 priority 1: when this LO carries an open, repair-divergent cause set,
    # serve the instrument that DISCRIMINATES the candidate causes (KM4 contrast
    # bindings) instead of the plain top-EIG pick. Gated on a cause set existing,
    # so ordinary diagnostic serving is unchanged.
    from learnloop.diagnosis.probe_targeting import (
        open_cause_sets_for_learning_object,
        select_discriminating_instrument,
    )

    cause_sets = open_cause_sets_for_learning_object(vault, repository, learning_object_id)
    if cause_sets:
        discriminating = select_discriminating_instrument(cause_sets[0], candidates)
        if discriminating is not None:
            return discriminating
    return candidates[0]


#: Why :func:`end_block_after_answer` ended nothing: the check has a next question (or a dialogue, which owns its own
#: end); whether one follows could not be established (the probe router has not decided yet); the answer was never an
#: observation of a check's block.
BLOCK_CONTINUES = "next_question"
BLOCK_UNCERTAIN = "uncertain"
BLOCK_NOT_OPEN = "not_in_open_block"


@dataclass(frozen=True)
class AnswerBlockEnd:
    """What :func:`end_block_after_answer` did: the block end's payload (``recovered`` when the block had already
    ended and its review was read back), or why it ended nothing."""

    block_end: dict[str, Any] | None
    refusal: str | None = None
    recovered: bool = False


def _block_holds_dialogue(repository: Repository, episode: Any) -> bool:
    """Whether any presentation of the episode's active block, standing or answered, is a dialogue's turn: a dialogue
    ends at its own endpoint, which also settles its unsubmitted turns, and its turns are kept out of ordinary
    instrument selection, so "no instrument left" says nothing about whether it is finished."""

    segment = episode.active_state_segment_id
    return any((presentation.selection_components or {}).get("dialogue_block_id")
               for presentation in repository.probe_presentations_for_episode(str(episode.id))
               if presentation.state_segment_id == segment)


def _router_holds_next(vault: LoadedVault, repository: Repository, episode: Any) -> str | None:
    """Where an episode the probe router owns stands, read without writing: ``standing`` while its pinned question is
    open, ``pending`` otherwise (the router has not decided, or its pin is about to be retired and decided again);
    None when the router does not own it. :func:`router_next` retires a pin whose item became ineligible as it reads,
    which an admission check that may refuse must not do."""

    from learnloop.algorithm_versions import probe_router_on
    from learnloop.diagnosis.probe_episodes import item_refusals, router_pinned_item, router_selected_episode

    if not probe_router_on(vault.config) or not router_selected_episode(vault, repository, episode):
        return None
    item_id = router_pinned_item(repository, episode)
    item = vault.practice_items.get(item_id) if item_id is not None else None
    if item is not None and not item_refusals(vault, repository, [item]):
        return STANDING
    return PENDING


def end_block_after_answer(
    vault: LoadedVault,
    repository: Repository,
    attempt_id: str,
    *,
    clock: Clock | None = None,
) -> AnswerBlockEnd:
    """End the open block of the check an answer belongs to, when the server finds no next question for it.

    A check's answers keep their grades until the block ends, and an answer that does not close its block leaves the
    grade waiting for the next question. When there is none (no dialogue in the block, the router owns no standing or
    pending question, and no instrument is left to serve), nothing would ever end the block, so its grades would never
    be shown: this runs the same block end an answer that closes its block runs, and the terminal client's reveal runs,
    with no model client (as the mid-check stop settles answers). It records only what that block end records.

    Everything runs in one write transaction, from the episode as read inside it: two callers (two processes, or a
    retry beside a still-running first call) are serialized, and the second finds the block already ended instead of
    settling it again; a question committed meanwhile is seen by the candidate check rather than invalidated by the
    end. A refusal writes nothing. An answer whose block has already ended gets that block's review read back
    (``recovered``), so a client whose first response was lost can still open it."""

    from learnloop.diagnosis.probe_blocks import ended_block_review

    with repository.atomic():
        attempt = repository.fetch_practice_attempt(attempt_id) or {}
        presentation_id = attempt.get("probe_presentation_id")
        presentation = repository.probe_presentation(str(presentation_id)) if presentation_id else None
        episode = repository.probe_episode(str(presentation.probe_episode_id)) if presentation is not None else None
        if presentation is None or episode is None:
            return AnswerBlockEnd(None, BLOCK_NOT_OPEN)
        segment = presentation.state_segment_id
        observed = {str(row.get("attempt_id")) for row in repository.probe_observations_for_episode(str(episode.id))
                    if row.get("state_segment_id") == segment}
        if str(attempt_id) not in observed:
            return AnswerBlockEnd(None, BLOCK_NOT_OPEN)
        if episode.status != "in_progress" or episode.active_state_segment_id != segment:
            # The answer's block is over (its segment closed, or the episode ended): its grades were released then.
            return AnswerBlockEnd(ended_block_review(vault, repository, episode, segment), recovered=True)
        current = repository.open_probe_episode(str(episode.learning_object_id))
        if current is None or str(current.id) != str(episode.id):
            return AnswerBlockEnd(None, BLOCK_NOT_OPEN)
        if _block_holds_dialogue(repository, episode):
            return AnswerBlockEnd(None, BLOCK_CONTINUES)
        held = _router_holds_next(vault, repository, episode)
        if held is not None:
            # An in-progress episode the router owns always has its question standing or still being decided.
            return AnswerBlockEnd(None, BLOCK_CONTINUES if held == STANDING else BLOCK_UNCERTAIN)
        if next_probe_item(vault, repository, str(episode.learning_object_id)) is not None:
            return AnswerBlockEnd(None, BLOCK_CONTINUES)
        return AnswerBlockEnd(end_diagnostic_block(vault, repository, episode, ai_client=None, clock=clock))
