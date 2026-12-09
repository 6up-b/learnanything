"""Diagnostic block boundary semantics (spec_probe_eig_redesign.md §5.7).

During an active diagnostic block, per-attempt side effects that could leak
feedback or duplicate diagnosis are DEFERRED, not skipped: intervention
follow-up evaluation, follow-up queue insertion, and misconception
normalization do not run per attempt (``learnloop.diagnosis.followups`` defers
them for
in-block diagnostic attempts). At block end, one hook runs in order:

1. release withheld feedback;
2. run misconception normalization over the block's attempts;
3. evaluate the open-set trigger (§6.3);
4. evaluate the completion policy (§11);
5. route to the typed transition (§12.1), the next block, or ordinary practice.

Every modality funnels here: dialogue blocks end through
``end_dialogue_block`` (probe_dialogue.py), sequential
microprobe blocks end from ``record_episode_evidence`` once the block's
observation target is reached (probe_evidence.py). Steps 1 and 2 are
``settle_block_answers``, which "Stop diagnosing and teach me"
(``stop_diagnosing_and_teach``) also runs, since a stopped block never
reaches its block end.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from learnloop.clock import Clock
from learnloop.db.repositories import Repository
from learnloop.db.stores.probes import ProbeEpisodeRecord
from learnloop.diagnosis.probe_episodes import (
    EpisodePosterior,
    effective_episode_observations,
    session_qualifying_total,
    eligible_instruments,
    episode_posterior,
)
from learnloop.diagnosis.probe_completion import (
    complete_on_router_stop,
    episode_maximum_binds,
    evaluate_completion,
    persist_episode_beliefs,
    set_target_decision,
)
from learnloop.diagnosis.probe_hypotheses import H_OTHER
from learnloop.vault.models import LoadedVault

# Deduplicated open-set generation-need capability (§6.3): the review path
# picks it up as a misconception generate-retrieve-rerank / review proposal
# target rather than a missing instrument family.
OPEN_SET_REVIEW_CAPABILITY = "open_set_misconception_review"


def block_observation_rows(repository: Repository, episode: ProbeEpisodeRecord) -> list[dict[str, Any]]:
    """The active block's observation rows: observations whose committed
    presentation belongs to the episode's active state segment."""

    segment_id = episode.active_state_segment_id
    if segment_id is None:
        return []
    return [
        row
        for row in repository.probe_observations_for_episode(episode.id)
        if row.get("state_segment_id") == segment_id
    ]


def block_complete(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord,
    probe_presentation_id: str,
) -> bool:
    """Whether recording this presentation's observation closed the block.

    Dialogue blocks never auto-close here — their explicit endpoint
    (``end_dialogue_block``) owns the boundary. Sequential probes close after
    the configured default block size. Exhausting the episode's qualifying
    budget always closes the block so the completion policy can run.
    """

    presentation = repository.probe_presentation(probe_presentation_id)
    components = dict(presentation.selection_components or {}) if presentation is not None else {}
    if components.get("dialogue_block_id"):
        return False
    causal = components.get("causal_probe")
    if isinstance(causal, Mapping) and causal.get("followup_workflow_id"):
        # FG1 §3: a generated follow-up probe is one question: its answer closes the
        # block, so the held feedback and the repair follow at once.
        return True
    from learnloop.diagnosis.probe_authority import router_selected_presentation

    if router_selected_presentation(repository, presentation):
        # The probe router's tag: the router decided one question; whether another is asked is not this block's
        # value decision.
        return True

    rows = effective_episode_observations(vault, repository, episode.id)
    qualifying_rows = [row for row in rows if row["observation"].eligible_for_completion]
    qualifying = len(qualifying_rows)
    # mvp-0.21 (voi_stopping): while value decides, the episode's own count
    # neither closes the block nor bounds its size.
    maximum_binds = episode_maximum_binds(vault, repository, qualifying_rows, episode=episode)
    if maximum_binds and qualifying >= episode.maximum_observations:
        return True

    segment_rows = [
        row for row in rows if row.get("state_segment_id") == episode.active_state_segment_id
    ]
    target = (
        min(vault.config.probe.block.default_block_observations, episode.maximum_observations)
        if maximum_binds
        else vault.config.probe.block.default_block_observations
    )
    if len(segment_rows) >= target:
        return True
    # mvp-0.21 (voi_stopping): a sequential block also closes when the
    # episode's next observation no longer pays for its minutes, so the
    # learner's deferred feedback is released and the completion policy (which
    # then ends the episode on that value stop) runs now, not never.
    return _next_observation_does_not_pay(vault, repository, episode, rows)


def _next_observation_does_not_pay(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord,
    rows: list[dict],
) -> bool:
    from learnloop.diagnosis import voi_stopping as voi

    if not voi.voi_stopping_active(vault.config, voi.SITE_PROBE_EPISODE):
        return False
    qualifying = [row for row in rows if row["observation"].eligible_for_completion]
    if not qualifying:
        return False
    attempt = repository.fetch_practice_attempt(str(qualifying[-1].get("attempt_id") or ""))
    session_id = attempt.get("session_id") if attempt else None
    if session_id is not None:
        from learnloop.diagnosis.calibration_sessions import calibration_cap_lifted

        if calibration_cap_lifted(repository, str(session_id)):
            return False
    posterior = episode_posterior(vault, repository, episode)
    if posterior is None:
        return False
    candidates = eligible_instruments(vault, repository, episode, posterior=posterior.posterior)
    if not candidates:
        # An empty pool keeps its own rule (the completion policy parks it).
        return False
    decision = voi.probe_episode_decision(
        voi.VoiContext(vault, repository), episode, candidates, posterior.posterior, session_id=session_id,
        qualifying_observations=len(qualifying),
        session_qualifying_observations=session_qualifying_total(vault, repository, session_id),
    )
    return decision.decision == voi.STOP


def evaluate_open_set_trigger(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord,
    posterior: EpisodePosterior,
    *,
    clock: Clock | None = None,
) -> dict[str, Any] | None:
    """§6.3: when ``other_or_unknown`` becomes competitive, trigger the
    misconception review path — evaluated at block end, never per attempt.

    The episode's hypothesis set stays locked (§6.3); the trigger records one
    deduplicated review need (keyed by episode + open-set capability) that the
    diagnostic-proposal pipeline resolves into a generate-retrieve-rerank
    misconception review or an authoring proposal. Firing is idempotent per
    episode by the need's dedup key.
    """

    threshold = vault.config.probe.episode.open_set_trigger_threshold
    if threshold <= 0:
        return None
    open_set_mass = posterior.posterior.get(H_OTHER, 0.0)
    top_label, top_probability = posterior.top
    competitive = open_set_mass >= threshold or (
        top_label == H_OTHER and open_set_mass > 0.0
    )
    if not competitive:
        return None
    need_id = repository.upsert_probe_generation_need(
        probe_episode_id=episode.id,
        learning_object_id=episode.learning_object_id,
        target_key=H_OTHER,
        missing_capability=OPEN_SET_REVIEW_CAPABILITY,
        clock=clock,
    )
    return {
        "fired": True,
        "open_set_mass": open_set_mass,
        "threshold": threshold,
        "top_label": top_label,
        "top_probability": top_probability,
        "action": "misconception_review_need",
        "need_id": need_id,
    }


# §12.1 stable tutor-move taxonomy, keyed by the card's instructional action
# for the diagnosed state. Falls back to the diagnosed-label mapping below.
_TUTOR_MOVE_BY_ACTION: dict[str, str] = {
    "contrastive_repair": "contrast_cases",
    "misconception_repair": "counterexample",
    "foundational_instruction": "explanation",
    "mechanism_instruction": "explanation",
    "varied_surface_practice": "transfer_question",
    "shifted_surface_practice": "transfer_question",
    "transfer_practice": "transfer_question",
    "procedure_selection_practice": "state_subgoal",
    "diagnostic_followup": "elicit_reasoning",
}

_TUTOR_MOVE_BY_LABEL: dict[str, str] = {
    "unfamiliar": "explanation",
    "surface_only": "transfer_question",
    "recall_without_mechanism": "explanation",
    "procedure_without_selection": "state_subgoal",
    "schema_without_transfer": "transfer_question",
    "confuses_with_neighbor": "contrast_cases",
}


def _derive_tutor_move(
    top_label: str,
    top_probability: float,
    first_error: str | None,
    instructional_action: str | None,
) -> str:
    # Low diagnostic confidence: gather the learner's reasoning before
    # committing to an instructional move.
    if top_probability < 0.5:
        return "elicit_reasoning"
    # A concrete first divergent step is the highest-precision target.
    if first_error:
        return "localize_error"
    if instructional_action in _TUTOR_MOVE_BY_ACTION:
        return _TUTOR_MOVE_BY_ACTION[instructional_action]
    if top_label.startswith(("misconception:", "confuses_with")):
        return "counterexample"
    return _TUTOR_MOVE_BY_LABEL.get(top_label, "localize_error")


def build_typed_transition_decision(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord,
    posterior: EpisodePosterior | None,
    *,
    first_error_step_or_claim: str | None = None,
) -> dict[str, Any]:
    """The §12.1 typed transition decision, persisted before tutor prose."""

    top_label, top_probability = posterior.top if posterior is not None else ("", 0.0)
    misconception_id = None
    if top_label.startswith("misconception:"):
        misconception_id = top_label.split(":", 1)[1]
    instructional_action = None
    for row in reversed(repository.probe_observations_for_episode(episode.id)):
        snapshot = row.get("instrument_card_snapshot")
        if isinstance(snapshot, dict):
            actions = snapshot.get("instructional_actions") or {}
            if top_label in actions:
                instructional_action = actions[top_label]
                break
    tutor_move = _derive_tutor_move(
        top_label, top_probability, first_error_step_or_claim, instructional_action
    )
    instructional_intent = (
        "repair" if top_label.startswith(("misconception:", "confuses_with:")) else "instruct"
    )
    # Scaffolding scales with remaining uncertainty and instructional intent:
    # instruction for an unfamiliar learner scaffolds high; repair of a
    # confidently diagnosed belief scaffolds mid so the learner does the work.
    base_scaffold = 0.7 if instructional_intent == "instruct" else 0.5
    scaffold_level = round(min(0.9, max(0.2, base_scaffold + (0.5 - top_probability) * 0.4)), 2)
    # Eliciting moves must not reveal answers; explanatory moves may.
    answer_reveal_budget = (
        0
        if tutor_move in ("elicit_reasoning", "transfer_question")
        else 2 if tutor_move in ("explanation", "worked_example") else 1
    )
    learning_object = vault.learning_objects.get(episode.learning_object_id)
    source_ref_ids = (
        [ref.ref_id for ref in learning_object.provenance.source_refs]
        if learning_object is not None
        else []
    )
    return {
        "target_facets": list(episode.required_facets),
        "diagnosed_gap": top_label or None,
        "first_error_step_or_claim": first_error_step_or_claim,
        "misconception_id": misconception_id,
        "diagnostic_confidence": top_probability,
        "tutor_move": tutor_move,
        "instructional_intent": instructional_intent,
        "instructional_action": instructional_action,
        "scaffold_level": scaffold_level,
        "answer_reveal_budget": answer_reveal_budget,
        "expected_learner_action": "attempt_targeted_practice",
        "source_ref_ids": source_ref_ids,
        "posterior": posterior.posterior if posterior is not None else {},
    }


def first_error_from_block(rows: list[dict[str, Any]]) -> str | None:
    """First divergent step/claim from the block's structured traces (§8.2)."""

    for row in rows:
        features = row["observation"].features or {}
        trace = features.get("structured_trace") or {}
        first_invalid = trace.get("first_invalid_id")
        if first_invalid:
            return str(first_invalid)
    return None


def _withheld_feedback(vault: LoadedVault, repository: Repository, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The block's answers' feedback as persisted at grading time (the client withholds it until the block ends)."""

    entries: list[dict[str, Any]] = []
    for row in rows:
        attempt_id = str(row["attempt_id"])
        metadata = repository.fetch_attempt_feedback_metadata(attempt_id) or {}
        item = vault.practice_items.get(str(row.get("practice_item_id") or ""))
        rubric = vault.rubric_for_item(item) if item is not None else None
        entries.append(
            {
                "attempt_id": attempt_id,
                "practice_item_id": row.get("practice_item_id"),
                "rubric_score": row.get("rubric_score"),
                "max_points": rubric.max_points if rubric is not None else 4,
                "feedback_md": metadata.get("feedback_md"),
                "fatal_errors": metadata.get("fatal_errors") or [],
            }
        )
    return entries


def segment_observation_rows(repository: Repository, episode: ProbeEpisodeRecord, segment_id: str) -> list[dict[str, Any]]:
    """The observations an episode recorded in one state segment: a block that has ended, as it was."""

    return [row for row in repository.probe_observations_for_episode(episode.id)
            if row.get("state_segment_id") == segment_id]


def ended_block_review(
    vault: LoadedVault, repository: Repository, episode: ProbeEpisodeRecord, segment_id: str,
) -> dict[str, Any]:
    """The review of a block that already ended, read back without settling anything again.

    A client whose block-end response was lost asks again; running the block end a second time would settle and
    segment the episode twice, so the answers' feedback is rebuilt from what grading persisted and what the block end
    recorded (the claim-checked feedback reads its receipts). Nothing is written: the repair offer, which marks a
    belief as shown when it is computed, is left to the first showing. The route is read from where the episode
    stands now, the same three a block end reports."""

    from learnloop.diagnosis.causal_attribution import claim_checked_feedback
    from learnloop.diagnosis.guided_redo import guided_redo_available

    rows = segment_observation_rows(repository, episode, segment_id)
    released = _withheld_feedback(vault, repository, rows)
    for entry in released:
        attempt_id = str(entry["attempt_id"])
        causal = claim_checked_feedback(vault, repository, attempt_id)
        entry["causal_feedback"] = causal
        entry["guided_redo_available"] = guided_redo_available(repository, attempt_id)
    decision = episode.target_decision if isinstance(episode.target_decision, dict) else None
    if episode.status in ("in_progress", "pending_items"):
        route = "next_block" if episode.status == "in_progress" else "ordinary_practice"
    elif decision and decision.get("diagnosed_gap") not in (None, "", "robust_initial_grasp"):
        route = "tutoring"
    else:
        route = "ordinary_practice"
    return {
        "episode_id": episode.id,
        "status": episode.status,
        "released_feedback": released,
        "normalized_misconception_ids": [],
        "open_set": None,
        "completion_reason": episode.completion_reason,
        "first_error_step_or_claim": first_error_from_block(rows),
        "route": route,
        "decision": decision if route == "tutoring" else None,
    }


def settle_block_answers(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord,
    *,
    ai_client: object | None = None,
    clock: Clock | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """What the attempt pipeline deferred for the active block's committed answers:
    their withheld feedback (claim-checked), their normalization or blind diagnosis
    job, and their causal hooks. Returns the released feedback and the touched
    misconception ids.

    The block end runs it, and so does a mid-check stop, which converts the
    episode so that no block end ever runs for that block: without it those
    answers would stay un-normalized, undiagnosed and unseen. It neither routes
    nor ends the episode.
    """

    from learnloop.diagnosis.misconceptions import normalize_and_resolve_attempt

    rows = block_observation_rows(repository, episode)

    # 1. Release withheld feedback: feedback is persisted at grading time and
    # withheld by the client contract (§5.6); the hook returns it for reveal.
    released_feedback = _withheld_feedback(vault, repository, rows)

    # 2. Misconception normalization over the block's attempts — deferred from
    # the per-attempt path (§5.7), idempotent per error event.
    normalized_misconception_ids: list[str] = []
    for row in rows:
        if repository.latest_blind_grade_record(str(row["attempt_id"])) is not None:
            # Slice 1 M2: a blind-graded block attempt is normalized by the
            # diagnosis worker once its diagnosis lands; its job is queued here,
            # at the point a joint attempt would have been normalized.
            from learnloop.diagnosis.split.jobs import enqueue_diagnosis

            enqueue_diagnosis(vault, repository, attempt_id=str(row["attempt_id"]), clock=clock)
            continue
        normalized_misconception_ids.extend(
            normalize_and_resolve_attempt(
                vault,
                repository,
                attempt_id=str(row["attempt_id"]),
                learning_object_id=episode.learning_object_id,
                ai_client=ai_client,
                clock=clock,
            )
        )
    # 2b. Resume the deferred per-attempt causal-orchestrator hooks (§5.7):
    # the live path deferred them for every in-block attempt, and without this
    # no decision receipt — `skip_common_repair` / `skip_action_equivalent` /
    # `start_durable_repair` — ever existed for the block's failures, so the
    # review surface had no repair recommendation to read. Runs AFTER
    # normalization so factors/hypotheses/durable records are settled, and
    # before the claim-checked render below so it reads the recorded receipts.
    # Runs once per block: the block end and the stop each act only on an open
    # episode and leave it terminal or in a fresh segment (so this block's rows
    # are no longer the active segment's), and the consultation itself skips
    # factors that already carry a common-repair receipt.
    from learnloop.diagnosis.followups import (
        common_repair_recommendation,
        run_deferred_block_repair_hooks,
    )

    for row in rows:
        run_deferred_block_repair_hooks(
            vault,
            repository,
            attempt_id=str(row["attempt_id"]),
            learning_object_id=episode.learning_object_id,
            clock=clock,
        )
    # P1 claim-checking happens after normalization, because normalization may
    # append a newer hypothesis/receipt version. Diagnostic-block review must
    # never bypass the learner-facing authority gate by rendering the withheld
    # raw grader prose directly.
    from learnloop.diagnosis.causal_attribution import claim_checked_feedback
    from learnloop.diagnosis.guided_redo import guided_redo_available

    for released in released_feedback:
        attempt_id = str(released["attempt_id"])
        causal = claim_checked_feedback(vault, repository, attempt_id)
        if isinstance(causal, dict):
            # Same repair affordance the FeedbackScreen bundle carries: the
            # already-recorded recommendation rides inside the claim-checked
            # overlay (mirroring `causalFeedback.commonRepair`), gated on the
            # receipt's own probe-need shape.
            hypotheses = causal.get("causal_hypotheses") or []
            recommendation = common_repair_recommendation(
                repository,
                attempt_id,
                probe_need=causal.get("probe_need"),
                fallback_misconception_id=str(
                    (hypotheses[0] or {}).get("hypothesis_id") or ""
                )
                if hypotheses
                else "",
                surface="diagnostic_block_common_repair",
                clock=clock,
            )
            if recommendation is not None:
                causal["common_repair"] = recommendation
        released["causal_feedback"] = causal
        # Server truth for "redo the part you missed" — the same rule
        # `start_guided_redo` enforces, so a visible affordance cannot refuse.
        released["guided_redo_available"] = guided_redo_available(
            repository, attempt_id
        )

    return released_feedback, normalized_misconception_ids


def stop_on_router_decision(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord,
    *,
    router_decision_id: str,
    clock: Clock | None = None,
) -> str:
    """The probe router's stop on a router-owned episode between blocks (``daily_plan.probe_continuation``): the
    episode completes with ``router_stop``, and, as a block end that completes it, a diagnosed gap gets its typed
    transition decision and the tutoring segment. Its last block already released its feedback."""

    posterior = episode_posterior(vault, repository, episode)
    reason = complete_on_router_stop(repository, episode, router_decision_id=router_decision_id,
                                     posterior=posterior, clock=clock)
    refreshed = repository.probe_episode(episode.id) or episode
    top_label = posterior.top[0] if posterior is not None else ""
    if posterior is not None and top_label and top_label not in ("robust_initial_grasp",):
        decision = build_typed_transition_decision(vault, repository, refreshed, posterior,
                                                   first_error_step_or_claim=None)
        set_target_decision(repository, refreshed.id, decision, clock=clock)
        repository.open_state_segment(learning_object_id=episode.learning_object_id, probe_episode_id=episode.id,
                                      reason="tutoring_transition", clock=clock)
    return reason


def end_diagnostic_block(
    vault: LoadedVault,
    repository: Repository,
    episode: ProbeEpisodeRecord | str,
    *,
    ai_client: object | None = None,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """The §5.7 block-end hook. Runs the ordered sequence and returns what the
    client needs to reveal feedback and route the learner."""

    if isinstance(episode, str):
        fetched = repository.probe_episode(episode)
        if fetched is None:
            return {}
        episode = fetched
    if episode.status != "in_progress":
        return {"episode_id": episode.id, "status": episode.status, "route": None}

    rows = block_observation_rows(repository, episode)
    released_feedback, normalized_misconception_ids = settle_block_answers(
        vault, repository, episode, ai_client=ai_client, clock=clock
    )

    # 3+4. Open-set trigger and completion policy run on the
    # post-normalization posterior.
    posterior = episode_posterior(vault, repository, episode)
    open_set = None
    completion_reason = None
    if posterior is not None:
        persist_episode_beliefs(vault, repository, episode, posterior, clock=clock)
        open_set = evaluate_open_set_trigger(vault, repository, episode, posterior, clock=clock)
        completion_reason = evaluate_completion(vault, repository, episode, posterior, clock=clock)

    refreshed = repository.probe_episode(episode.id) or episode
    first_error = first_error_from_block(rows)

    # 5. Route: typed transition, the next block, or ordinary practice.
    route = "ordinary_practice"
    decision: dict[str, Any] | None = None
    if refreshed.status == "in_progress":
        route = "next_block"
    elif refreshed.status == "complete":
        top_label, top_probability = posterior.top if posterior is not None else ("", 0.0)
        diagnosed_gap = bool(top_label) and top_label not in ("robust_initial_grasp",)
        if diagnosed_gap:
            route = "tutoring"
            decision = build_typed_transition_decision(
                vault, repository, refreshed, posterior, first_error_step_or_claim=first_error
            )
            set_target_decision(repository, refreshed.id, decision, clock=clock)

    # Segment boundary (§5.1): revealing feedback is an intervention boundary;
    # a continuing (or parked) episode measures its next block in a fresh
    # segment. Any uncommitted presentation from the closing segment is stale
    # (§5.1 `invalidated`) — it was selected against a pre-reveal learner state.
    if refreshed.status in ("in_progress", "pending_items"):
        active = repository.active_probe_presentation(episode.id)
        if active is not None and active.status in ("selected", "served"):
            repository.end_probe_presentation(active.id, end_reason="invalidated", clock=clock)
        repository.open_state_segment(
            learning_object_id=episode.learning_object_id,
            probe_episode_id=episode.id,
            reason="feedback_reveal" if released_feedback else "block_end",
            clock=clock,
        )
    elif route == "tutoring":
        repository.open_state_segment(
            learning_object_id=episode.learning_object_id,
            probe_episode_id=episode.id,
            reason="tutoring_transition",
            clock=clock,
        )

    return {
        "episode_id": episode.id,
        "status": refreshed.status,
        "released_feedback": released_feedback,
        "normalized_misconception_ids": normalized_misconception_ids,
        "open_set": open_set,
        "completion_reason": completion_reason or refreshed.completion_reason,
        "first_error_step_or_claim": first_error,
        "route": route,
        "decision": decision,
    }
