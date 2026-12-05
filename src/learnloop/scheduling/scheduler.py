from __future__ import annotations

import copy
import hashlib
import json
import logging
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import cached_property
from math import exp, log
from typing import Any, Mapping, Sequence

from learnloop.algorithm_versions import probe_router_fixes_on
from learnloop.clock import Clock, SystemClock, parse_utc, utc_now_iso
from learnloop.config import LearnLoopConfig
from learnloop.db.repositories import MasteryState, PracticeItemState, Repository
from learnloop.db.stores.learner_model import ActiveErrorEvent
from learnloop.db.stores.practice_state import PracticeItemQualityState
from learnloop.db.scopes import pinned_repository_call
from learnloop.params.fitted_params import resolve_fsrs_weights
from learnloop.substrate.instrument_serving import unservable_reason
from learnloop.scheduling.fsrs import FSRS6_DEFAULT_WEIGHTS, retrievability
from learnloop.substrate.canonical_projection import surface_group_id
from learnloop.diagnosis.probe_episodes import (
    EligibleInstrument,
    EpisodePosterior,
    administered_surface_exclusions,
    eligible_instruments,
    episode_hypothesis_set,
    episode_posterior,
    qualifying_observation_count,
    router_pin_first,
    router_pinned_item,
    router_selected_episode,
    session_qualifying_total,
)
from learnloop.diagnosis.probe_presentations import (
    EpisodeOwned, RoutineDisplayCovered,
    presentation_commit_payload,
    probe_serving_block_reason,
    record_presentation_forecast,
)
from learnloop.diagnosis.probe_completion import robust_gate_counterfactual
from learnloop.diagnosis.probes import HypothesisSet
from learnloop.numeric import clamp
from learnloop.goals.goal_projection import build_goal_frontier
from learnloop.learner.facet_state_reader import facet_states_by_lo as read_facet_states_by_lo
from learnloop.learner.recall_coverage import (
    familiarity_discount_from_attempts,
    resolve_coverage,
)
from learnloop.scheduling.serving_exclusions import (
    DEVICE_INELIGIBLE,
    PROBE_RESERVED_GATES,
    admission_reason,
    out_of_timing_serving_exclusions,
    routine_serving_exclusions,
    reachable_withhold_reason,
)
from learnloop.diagnosis import voi_stopping as voi
from learnloop.scheduling import serving_exclusions, slate_record
from learnloop.scheduling.slate_record import record_slate
from learnloop.scheduling.selection_rewards import (
    SchedulerIntent,
    ability_vector,
    item_demand_vector,
    score_selection_reward,
)
from learnloop.scheduling.device_eligibility import DeviceFilter
from learnloop.vault.lifecycle import practice_item_servable
from learnloop.vault.models import LoadedVault, PracticeItem

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SchedulerSession:
    session_id: str | None = None
    available_minutes: int | None = None
    energy: str | None = None
    #: Whether the build may apply the seeded epsilon tie-break (router R1's
    #: ``scheduler_seeded_exploration``). False makes the build greedy, and its
    #: logged design probabilities say so (one on the head), as a build with no
    #: session does. The daily plan turns it off where the router composes
    #: Today (``daily_plan.engine.plan_scheduler_session``): staged plans are
    #: deterministic, and the router's only exploration is the mixture's floor.
    seeded_exploration: bool = True
    #: What a contrast pair's member-order draw (Meas §3.A4) is seeded on
    #: (``diagnosis.contrast_pairs.serving_seed``): ``"session"`` (the session
    #: and the pair; the order varies across sessions) or ``"pair"`` (the pair
    #: alone; the same order in every session, still drawn across pairs and
    #: recorded). The daily plan draws per pair wherever its pool is greedy
    #: (plan-determinism Codex review F1): the plan packs its pool in this
    #: order, so a per-session order would choose a different member, or order
    #: a block differently, by session.
    contrast_order_seed: str = "session"


@dataclass(frozen=True)
class ScheduledItem:
    practice_item_id: str
    learning_object_id: str
    priority: float
    components: dict[str, float]
    readiness_factor: float | None
    selected_mode: str
    plain_english: list[str]
    reward_debug: dict[str, object] | None = None
    #: Which delayed follow-up lane resurrected this item, or ``None`` for an
    #: ordinary due pick. Three lanes (``intervention_followup``, ``cold_retry``,
    #: ``certification_cold_probe``) share the one ``intervention_followup``
    #: priority component, so the component alone cannot say what the item is
    #: FOR: a §5.7 certification cold probe is a held-out validity check on an
    #: already-certified skill, not a repair retry. This carries the originating
    #: ``followup_tasks.kind`` so surfaces need not reverse-engineer the lane
    #: from the learner-facing prose.
    followup_kind: str | None = None
    scheduler_slate_id: str | None = None
    scheduler_candidate_id: str | None = None
    #: mvp-0.21 (voi_stopping): an in-episode probe's likelihood rows over its
    #: open episode's hypotheses (``{belief_key, prior, likelihood,
    #: objective}``), so checks chosen together (teach-backs, project probes)
    #: value its hypothesis information over the expected posterior branches
    #: the others leave (``voi_stopping.HypothesisChannel``). Never persisted,
    #: never compared; None below mvp-0.21 and for every other item.
    hypothesis_channel: Mapping[str, Any] | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class ExplorationOutcome:
    """One outcome of the seeded epsilon tie-break and the offer it composes to.

    ``explored_item_id`` is the near-tie moved to the front, or ``None`` for the
    greedy order. ``composed`` is the queue after the whole deterministic
    composition (and the committed presentation pin) under that outcome, before
    ``limit``: what the build would have produced had the draw landed there.
    """

    explored_item_id: str | None
    probability: float
    composed: tuple[ScheduledItem, ...]


@dataclass
class OfferTrace:
    """What one queue build decided, for router decision logging (router R1).

    Filled only when a caller passes it to :func:`serve_due_queue`; the build
    itself is unchanged. ``exclusions`` maps a reason code to the item ids the
    candidate loop withheld for it. ``outcomes`` enumerates the exploration's
    whole support, each recomposed through the same steps as the live build,
    so a caller can compute the exact probability of whichever item heads the
    offer it shows. ``realized`` indexes the outcome the seeded draw chose.
    """

    exclusions: dict[str, list[str]] = field(default_factory=dict)
    algorithm_version: str | None = None
    session_id: str | None = None
    now_iso: str | None = None
    limit: int | None = None
    slate_id: str | None = None
    candidate_ids: dict[str, str] = field(default_factory=dict)
    greedy_item_ids: tuple[str, ...] = ()
    #: The greedy order before the draw: each candidate's planner values with
    #: no outcome-specific mark (an explored item's ``exploration_selected``).
    greedy: tuple[ScheduledItem, ...] = ()
    considered: tuple[ScheduledItem, ...] = ()
    base_propensity: dict[str, float] = field(default_factory=dict)
    exploration: dict[str, Any] = field(default_factory=dict)
    outcomes: tuple[ExplorationOutcome, ...] = ()
    realized: int = 0
    pinned_item_id: str | None = None
    probe_block_reason: str | None = None
    cold_deferrals: tuple[dict[str, Any], ...] = ()
    placement_active: bool = False
    #: The session the build was composed for (budget, energy, readiness).
    session_context: dict[str, Any] = field(default_factory=dict)
    #: The configuration that shaped the build (hashed into the decision).
    config_snapshot: dict[str, Any] = field(default_factory=dict)
    #: mvp-0.21: every value-of-information stop/continue decision the build
    #: made (probe episodes, further teach-backs), each with its forecast.
    voi_decisions: tuple[dict[str, Any], ...] = ()
    #: Data capture A1: every probe candidate's whole forecast, rejected ones too, for the prefilter
    #: receipt alone (the decision's ``voi_decisions`` go inline on its row and keep summaries).
    voi_forecasts: tuple[dict[str, Any], ...] = ()
    #: The exclusion reason for teach-back items the composition dropped:
    #: the count cap below mvp-0.21, their value at it.
    teach_back_exclusion_reason: str = "teach_back_session_cap"


@pinned_repository_call
def serve_due_queue(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None = None,
    session: SchedulerSession | None = None,
    limit: int | None = None,
    offer_trace: OfferTrace | None = None,
    device_filter: DeviceFilter | None = None,
) -> list[ScheduledItem]:
    """Today's routine queue, built to serve: the build's writes go with it.

    Before ranking it reconciles supply, placement's fast track and the cold
    lane's deferrals; with a session it then makes the one persist call
    (:func:`_persist_due_queue`: a presentation the composition left no place
    for ended, the contrast pair's drawn order, the slate, its explanations
    and forecasts, then the slate's decision record). :func:`read_due_queue`
    returns the same queue and writes none of these.
    """

    return _due_queue(
        vault, repository, clock=clock, session=session, limit=limit, offer_trace=offer_trace,
        device_filter=device_filter, serving=True,
    )


@pinned_repository_call
def read_due_queue(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None = None,
    session: SchedulerSession | None = None,
    limit: int | None = None,
    offer_trace: OfferTrace | None = None,
    device_filter: DeviceFilter | None = None,
) -> list[ScheduledItem]:
    """The queue :func:`serve_due_queue` would serve now, for a caller that
    only looks at it (a chart, a shadow comparison, the simulator, the plan's
    prefetch on a read-only attach). The build writes nothing of its own; the
    follow-up tasks' lazy status marks (``Repository.due_followup_tasks``)
    still apply on a writable attach."""

    return _due_queue(
        vault, repository, clock=clock, session=session, limit=limit, offer_trace=offer_trace,
        device_filter=device_filter, serving=False,
    )


def _due_queue(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None,
    session: SchedulerSession | None,
    limit: int | None,
    offer_trace: OfferTrace | None,
    device_filter: DeviceFilter | None,
    serving: bool,
) -> list[ScheduledItem]:
    """The shell around the two pure stages: reads, :func:`admit_due`, the check split, :func:`rank_due`, persist.

    It reads what the admission and the ranking need (a serving build's
    writes before ranking stay among those reads: the reads after them must
    see them), builds stage one over the admission's reads, lets intent split
    its due checks with it (the one read between the stages), adds the reads
    the split decides, and ranks. A serving build with a session then makes
    one persist call (:func:`_persist_due_queue`: the offer and the slate's
    decision record); the offer trace, when asked for, is filled last, from
    the queue the persist step stamped.
    """

    now = (clock or SystemClock()).now().astimezone(UTC)
    session = session or SchedulerSession()
    config = vault.config
    # The slate's record goes with the slate row: a sessionless build (a plan read with no session, the TUI) writes
    # neither, so a read that changes nothing still commits nothing and the plan's memo stays warm.
    records_slate = serving and session.session_id is not None
    # Reason codes for the candidates the loop withholds, recorded when a caller
    # logs the offer. Never consulted by the build.
    traced_exclusions = offer_trace.exclusions if offer_trace is not None else None

    if serving:
        # Freshness supply reconciliation: a consumed (administered) single-use
        # diagnostic_probe surface leaves a diagnostic-coverage hole; derive the
        # deduplicated replacement-generation need here, on the path that always
        # runs right after an attempt. Idempotent and replay-safe (needs are a
        # function of attempts + item state); a read build never writes them.
        from learnloop.diagnosis.diagnostic_surface_supply import (
            reconcile_diagnostic_surface_needs,
            reconcile_empty_probe_pools,
        )

        reconcile_diagnostic_surface_needs(vault, repository, clock=clock)
        # Owner decision: an EMPTY eligible pool behind an open probe episode or
        # a pending diagnostic need must never be silent. Queue generation
        # through the existing needs→commissioning path when an authoring
        # provider is routed, and always raise one urgent deduplicated
        # maintenance notice per LO (self-resolving when a fresh surface
        # appears). Same guard as the supply sweep: side-effect-free builds
        # stay pure.
        reconcile_empty_probe_pools(vault, repository, clock=clock)
        # Teacher TE6: a lesson's generated delayed check due today is served by this build, so its sealed question
        # becomes an item here, before the reads below, which then see it as any parked item with its own check.
        # A read build never publishes one: it lists no generated check that is still sealed.
        from learnloop.scheduling.lesson_delayed_serve import publish_due

        publish_due(vault, repository, session_id=session.session_id, clock=clock)
    cap_lifted = False
    if session.session_id is not None:
        from learnloop.diagnosis.calibration_sessions import calibration_cap_lifted

        cap_lifted = calibration_cap_lifted(repository, session.session_id)
    probe_block_reason = probe_serving_block_reason(
        vault,
        repository,
        session_id=session.session_id,
        cap_lifted=cap_lifted,
    )
    # mvp-0.21 (voi_stopping): the session's qualifying-observation cap no
    # longer blocks probes; each episode's next observation is served while
    # its value pays for its minutes. A calibration session (an explicit
    # learner opt-in) lifts the value gate as it lifted the cap.
    voi_context = voi.VoiContext(vault, repository)
    voi_probe_active = voi.voi_stopping_active(config, voi.SITE_PROBE_EPISODE) and not cap_lifted
    voi_probe_decisions: dict[str, voi.SiteDecision] = {}
    # Checks chosen together (teach-backs here, project probes in the plan)
    # need an in-episode probe's likelihood rows to value its hypothesis
    # information conditionally (review F2 reopened).
    carry_hypothesis_channels = voi.voi_stopping_active(config, voi.SITE_TEACH_BACK) or voi.voi_stopping_active(
        config, voi.SITE_PROJECT_PROBE
    )
    item_states = repository.practice_item_states()
    quality_states = repository.practice_item_quality_states()
    # The routine-serving exclusions, shared with the quick check
    # (``serving_exclusions``): items reserved for a goal's held-out exam are
    # quarantined from practice so the exam stays an honest, uncontaminated
    # test; pending-variant holds and staged-owned commitments are below.
    exclusions = routine_serving_exclusions(vault, repository, now=now)
    reserved_item_ids = set(exclusions.reserved_exam_item_ids)
    # Exam protection (Codex review F1): an item made from held-out material
    # is never routine practice, however long ago it was imported.
    held_out_item_ids = set(exclusions.held_out_item_ids)
    rung_variant_hold_ids = set(exclusions.rung_variant_hold_ids)
    # Learner-requested items (tutor promotions + applied rung variants, never
    # attempted). Fetched once: the in-loop eligibility floor and the §4a
    # requested-items reorder floor must see the same set — a fresh sibling has
    # no attempts, stability, or due_at, so without the eligibility floor it
    # zeroes out at the priority filter and the reorder floor never sees it.
    # Daily-loop DL2 (intent; the successor mvp-0.29): None when intent
    # changes nothing (no commitment covers an item), and every branch below is
    # then exactly the predecessor's.
    intent_view = _intent_serving(vault, repository, now)
    if intent_view is None:
        requested_item_ids = repository.requested_practice_item_ids()
    else:
        # Read here; intent's filter (which adds the due checks' candidates,
        # so reads the build's admission) applies once that is bound, below.
        requested_item_ids = repository.requested_practice_item_ids(
            skip_commitment_ids=intent_view.intent_control_request_commitments()
        )
    # P4 §14.2 step 3 (design §A.2 rule 3): during the dual-controller cutover the
    # staged policy owns P2 golden-path commitments. Their practice items are EXCLUDED
    # from the legacy queue so no commitment is scheduled by both controllers. Empty
    # (a no-op, byte-identical legacy queue) when no commitment is staged-owned.
    staged_owned_item_ids = set(exclusions.staged_owned_item_ids)
    # Learner field F2 (mvp-0.11, kill switch placement.enabled): starting new
    # material without ceremony. Fast-track runs first on the persisting path
    # (the one that always follows an attempt), so an LO it assumes known stops
    # being served as new material in this very build. None when placement is
    # off: every branch below then behaves exactly as the predecessor.
    placement_serving = _placement_serving(
        vault,
        repository,
        clock=clock,
        persist=serving,
        item_states=item_states,
        excluded_item_ids=reserved_item_ids | rung_variant_hold_ids | staged_owned_item_ids | held_out_item_ids,
    )
    mastery_states = repository.mastery_states()
    # Probe redesign: open diagnostic episodes replace lo_probe_state (frozen
    # legacy). `pending_items` episodes keep their LO schedulable for ordinary
    # practice; only `in_progress` episodes score probe EIG.
    if placement_serving is not None:
        # F2 (owner decision 2026-10-12): an opening episode an earlier version
        # opened and nobody answered is ignored while placement serves, so its
        # never-practised LO enters as new material. It is not rewritten or
        # closed: the kill switch serves it again exactly.
        from learnloop.placement.state import servable_open_episodes

        open_episodes = servable_open_episodes(vault, repository)
    else:
        open_episodes = repository.open_probe_episodes()
    errors_by_lo = _errors_by_learning_object(repository.active_error_events())
    short_session = (
        session.available_minutes is not None
        and session.available_minutes <= config.scheduler.short_session_minutes
    )
    readiness_factor = _readiness_factor(session, config)
    fsrs_weights = resolve_fsrs_weights(repository)
    pending_followups = repository.pending_followup_practice_items(clock=clock)
    # Meas §6.2: a due cold task whose item's answer has been revealed since the
    # task was created must be DEFERRED, not served. Burning the one single-use
    # measurement on contaminated evidence is the failure this prevents.
    pending_followups, cold_deferrals = _defer_revealed_cold_followups(
        vault, repository, pending_followups, clock=clock, persist=serving, session_id=session.session_id
    )
    # KM2b: canonical shared facet state under mvp-0.7 (byte-identical legacy
    # per-LO reads under mvp-0.6). One reader build feeds the whole vault sweep.
    facet_states_by_lo = read_facet_states_by_lo(vault, repository)
    frontier = build_goal_frontier(
        vault,
        repository,
        clock=clock,
        item_states=item_states,
        facet_states_by_lo=facet_states_by_lo,
    )

    # P0.4 §3.4: practice progression reads the confirmed terminal-contract HEAD at
    # each decision and logs the evaluated version in its trace -- it holds NO
    # cross-decision pin. Resolved once per build; inert (empty) for unconfirmed
    # goals so legacy scheduling is byte-identical.
    from learnloop.goals.goal_contracts import resolve_head

    evaluated_head_ids: list[str] = []
    for goal_id in frontier.active_goal_ids:
        head = resolve_head(repository, goal_id)
        if head is not None:
            evaluated_head_ids.append(head.id)

    # One partitioned query supplies the familiarity window for every LO that
    # can contribute to an active goal frontier.  The former lazy cache still
    # issued one query per frontier LO on every queue rebuild.
    recent_attempts_by_lo = repository.list_recent_attempts_by_learning_objects(
        frontier.by_lo,
        limit=config.recall_coverage.familiarity_recent_attempt_window,
    )
    # held-grade-evidence: an exposure is an exposure, but a held grade's
    # provisional score never weighs it (THE held predicate marks the rows).
    from learnloop.held_grades import held_attempt_ids
    from learnloop.outcome_contract import HELD_ROW_KEY

    held_recent = held_attempt_ids(
        repository, (row.get("id") for rows in recent_attempts_by_lo.values() for row in rows)
    )
    if held_recent:
        recent_attempts_by_lo = {
            lo_id: [{**row, HELD_ROW_KEY: True} if row.get("id") in held_recent else row for row in rows]
            for lo_id, rows in recent_attempts_by_lo.items()
        }
    # The build's admission (``serving_exclusions.admission_reason``, the one
    # per-item predicate; orchestrator ruling R1): the routine gate, the
    # freshness reserve, placement, the cold-start gate and the probe-episode
    # gates over this build's reads. A DL2 "Check once" asks the same
    # predicate of every candidate before it prefers a cold one over
    # practice, so a candidate this build would not serve never decides a
    # check (Codex re-review F11).
    reads = _gather_admission_reads(
        vault,
        repository,
        session=session,
        exclusions=exclusions,
        item_states=item_states,
        placement_serving=placement_serving,
        open_episodes=open_episodes,
        probe_block_reason=probe_block_reason,
        mastery_states=mastery_states,
        frontier=frontier,
        errors_by_lo=errors_by_lo,
        fsrs_weights=fsrs_weights,
        recent_attempts_by_lo=recent_attempts_by_lo,
        voi_context=voi_context,
        voi_probe_active=voi_probe_active,
        device_filter=device_filter,
        intent_view=intent_view,
        # With an intent view, only the episodes its check split can consult; the rest once the split is done.
        episodes=_reachable_episodes(
            vault,
            _probing_episodes(open_episodes, probe_block_reason),
            _reachable_items(
                vault,
                item_states=item_states,
                exclusions=exclusions,
                intent_gate=None,
                item_ids=_check_split_candidates(intent_view) if intent_view is not None else None,
            ),
        ),
    )
    admission = admit_due(
        vault,
        reads,
        now=now,
        session=session,
        voi_probe_active=voi_probe_active,
        carry_hypothesis_channels=carry_hypothesis_channels,
        short_session=short_session,
        voi_probe_decisions=voi_probe_decisions,
    )
    # Between the two stages, the shell's one read in intent: the check split asks stage one of the due checks'
    # candidates.
    if intent_view is not None:
        intent_view.bind_admission(admission.check_candidate_refusal)
        requested_item_ids = intent_view.filter_requests(requested_item_ids)
    # What can pass the routine gate and intent's whole gate (the split is done, so intent answers without reading).
    reachable = _reachable_items(
        vault,
        item_states=item_states,
        exclusions=exclusions,
        intent_gate=intent_view.withhold_reason if intent_view is not None else None,
    )
    if intent_view is not None:
        # The check split was the one read left in intent; everything after it reads the view as the split left it.
        # Only a reachable item's effective due is ever asked (the ranking's), so only theirs may need the anchors.
        intent_view = intent_view.frozen(anchors_for=[
            item.id for item in reachable
            if (state := item_states.get(item.id)) is not None and state.due_at is not None
        ])
    admission.reads = reads = _after_check_split(
        reads, vault, repository, session=session, voi_context=voi_context, voi_probe_active=voi_probe_active,
        intent_view=intent_view, reachable=reachable,
    )
    # The head probe's presentation (the persist step) reads its episode from these; that episode is always one
    # the admission consulted, so a failed read here was already raised.
    episode_posterior_cache: dict[str, tuple[HypothesisSet, dict[str, float], float] | None] = {
        episode_id: context
        for episode_id, context in reads.episode_contexts.items()
        if not isinstance(context, _ReadFailed)
    }
    episode_eligible_cache: dict[str, dict[str, EligibleInstrument]] = {
        episode_id: eligible
        for episode_id, eligible in reads.episode_eligibles.items()
        if not isinstance(eligible, _ReadFailed)
    }
    taught_first = None
    if placement_serving is not None and any(
        admission.placement(item, item_states.get(item.id))[1] for item in reachable
    ):
        from learnloop.placement.signals import taught_first_by_predecessor

        # Read only when a reachable item can be new material (stage one's own placement answer, which reads
        # nothing); every LO's, which the ranking filters to its new-material slots as the read filtered them.
        taught_first = taught_first_by_predecessor(vault, repository, vault.learning_objects.keys())
    from learnloop.followup_serve.identity import generated_probe_ids

    ranked = rank_due(vault, admission, RankInputs(
        now=now,
        session=session,
        limit=limit,
        readiness_factor=readiness_factor,
        short_session=short_session,
        requested_item_ids=requested_item_ids,
        pending_followups=pending_followups,
        quality_states=quality_states,
        facet_states_by_lo=facet_states_by_lo,
        evaluated_head_ids=evaluated_head_ids,
        taught_first=taught_first,
        generated_probe_ids=generated_probe_ids(repository),
        active_session_presentation=(
            repository.active_probe_presentation_for_session(session.session_id)
            if session.session_id is not None
            else None
        ),
        cold_deferrals=cold_deferrals,
        records_slate=records_slate,
    ))
    if traced_exclusions is not None:
        for reason, item_ids in ranked.exclusions.items():
            traced_exclusions.setdefault(reason, []).extend(item_ids)
    if device_filter is not None:
        device_filter.deferred.update(ranked.device_deferred)
    queue, considered_queue, greedy_queue = ranked.queue, ranked.considered_queue, ranked.greedy_queue
    active_session_presentation = ranked.active_session_presentation
    propensity_by_id, compose = ranked.propensity_by_id, ranked.compose
    teach_back_voi_decisions = ranked.teach_back_voi_decisions
    traced_slate_id: str | None = None
    traced_candidate_ids: dict[str, str] = {}
    if serving and session.session_id is not None:
        queue, traced_slate_id, traced_candidate_ids = _persist_due_queue(
            vault, repository, clock=clock, session=session, limit=limit, ranked=ranked,
            cold_deferrals=cold_deferrals, readiness_factor=readiness_factor, short_session=short_session,
            open_episodes=open_episodes, probe_block_reason=probe_block_reason,
            episode_posterior_cache=episode_posterior_cache, episode_eligible_cache=episode_eligible_cache,
            voi_probe_decisions=voi_probe_decisions, mastery_states=mastery_states,
            facet_states_by_lo=facet_states_by_lo, quality_states=quality_states,
        )
    if offer_trace is not None:
        _fill_offer_trace(
            offer_trace,
            config=config,
            session=session,
            now=now,
            limit=limit,
            greedy_queue=greedy_queue,
            considered=considered_queue,
            compose=compose,
            base_propensity=propensity_by_id,
            pinned_item_id=(
                active_session_presentation.practice_item_id
                if active_session_presentation is not None
                else None
            ),
            probe_block_reason=probe_block_reason,
            cold_deferrals=cold_deferrals,
            slate_id=traced_slate_id,
            candidate_ids=traced_candidate_ids,
            placement_active=placement_serving is not None,
            session_context=_session_context(
                session, short_session=short_session, readiness_factor=readiness_factor
            ),
        )
        offer_trace.voi_decisions = tuple(
            [decision.as_dict() for _episode_id, decision in sorted(voi_probe_decisions.items())]
            + list(teach_back_voi_decisions)
        )
        offer_trace.voi_forecasts = tuple(
            voi.candidate_forecasts(decision for _episode_id, decision in sorted(voi_probe_decisions.items()))
        )
        if voi.voi_stopping_active(config, voi.SITE_TEACH_BACK):
            offer_trace.teach_back_exclusion_reason = "teach_back_value_below_minutes_cost"
    return queue


@dataclass(frozen=True)
class RankInputs:
    """What the ranking reads besides the admission's reads (:class:`AdmissionReads`), all read by the shell.

    ``requested_item_ids`` are after intent's filter (the check split's
    candidates added) and ``pending_followups`` after the cold lane's
    deferrals. ``taught_first`` is ``(taught_first, predecessor_taught_first)``
    over every LO (``placement.signals.taught_first_by_predecessor``), None
    when placement does not serve. ``active_session_presentation`` is the
    session's committed presentation as the shell read it, before the ranking
    decides whether it stays pinned. ``cold_deferrals`` are the cold lane's,
    for the slate's record, which ``records_slate`` asks for (a serving build
    with a session, the one that writes a slate row)."""

    now: datetime
    session: SchedulerSession
    limit: int | None
    readiness_factor: float | None
    short_session: bool
    requested_item_ids: list[str]
    pending_followups: list[dict[str, Any]]
    quality_states: Mapping[str, PracticeItemQualityState]
    facet_states_by_lo: Mapping[str, Any]
    evaluated_head_ids: list[str]
    taught_first: tuple[set[str], set[str]] | None
    generated_probe_ids: frozenset[str]
    active_session_presentation: Any
    cold_deferrals: Sequence[Mapping[str, Any]] = ()
    records_slate: bool = False


@dataclass(frozen=True)
class RankedQueue:
    """The ranking's result: the queue to serve (``limit`` applied), what it was cut from (``considered_queue``) and
    ranked as (``greedy_queue``), and everything the persist step and the offer trace record of it.

    ``compose`` is the composition after the exploration draw, for the trace's
    and the head probe's counterfactual outcomes. ``exclusions`` are the
    withheld items by reason, in the order withheld; ``device_deferred`` the
    items waiting for the desktop (``DeviceFilter.deferred``); ``record`` the
    slate's decision record, when the inputs asked for it, before the persist
    step names its slate row."""

    queue: list[ScheduledItem]
    considered_queue: list[ScheduledItem]
    greedy_queue: list[ScheduledItem]
    probe_reserved_exclusions: list[ScheduledItem]
    probe_item_ids: dict[str, str]
    probe_entropy_before: dict[str, float]
    propensity_by_id: dict[str, float]
    check_item_ids: frozenset[str]
    teach_back_voi_decisions: list[dict[str, Any]]
    contrast_decisions: list[Any]
    active_session_presentation: Any
    invalidated_presentation_id: str | None
    shadow_intent: Any
    compose: Any
    exclusions: dict[str, list[str]]
    device_deferred: frozenset[str]
    record: Any = None


def admit_due(
    vault: LoadedVault,
    reads: AdmissionReads,
    *,
    now: datetime,
    session: SchedulerSession,
    voi_probe_active: bool,
    carry_hypothesis_channels: bool,
    short_session: bool,
    voi_probe_decisions: dict[str, Any],
) -> "_BuildAdmission":
    """Stage one: the build's admission over its gathered reads, which reads nothing. The shell asks it of the due
    checks' candidates (the check split, the one read between the stages), then gives it the reads after the split
    (``admission.reads``) and hands it to :func:`rank_due`."""

    return _BuildAdmission(
        vault,
        reads=reads,
        now=now,
        session=session,
        voi_probe_active=voi_probe_active,
        carry_hypothesis_channels=carry_hypothesis_channels,
        short_session=short_session,
        voi_probe_decisions=voi_probe_decisions,
    )


def rank_due(vault: LoadedVault, admission: "_BuildAdmission", inputs: RankInputs) -> RankedQueue:
    """Stage two: every item through the admission, ranked, drawn from and composed, from values alone.

    The follow-up doors are filtered by intent and the device; each item is asked
    ``admission_reason`` once (a withheld item's reason is kept, never
    consulted); the admitted ones are scored (:func:`_score_candidates`) and
    sorted by selection reward; new material is ordered, the due checks picked,
    the propensities taken on the greedy order, the teach-backs valued, the
    seeded exploration drawn; the composition (teach-back cap, goal quota,
    requested floor, follow-ups, contrast pairs) reorders it; the session's
    committed presentation is pinned or let go; ``limit`` cuts it; the slate's record comes with it when asked
    (:func:`_slate_decision`). Reads no repository and writes nothing: :func:`_due_queue` persists what it returns."""

    reads = admission.reads
    config = vault.config
    now, session, limit = inputs.now, inputs.session, inputs.limit
    item_states, frontier, intent_view = reads.item_states, reads.frontier, reads.intent_view
    placement_serving, probe_block_reason = reads.placement_serving, reads.probe_block_reason
    device_refusals = reads.device_refusals
    readiness_factor = inputs.readiness_factor
    requested_item_ids = inputs.requested_item_ids
    pending_followups = inputs.pending_followups
    taught_first, generated_probe_ids = inputs.taught_first, inputs.generated_probe_ids
    exclusions: dict[str, list[str]] = {}
    device_deferred: set[str] = set()

    def withheld(reason: str, item_id: str) -> None:
        exclusions.setdefault(reason, []).append(item_id)

    if intent_view is not None:
        # DL2 (Codex review F1): follow-up insertion is a second door that
        # rebuilds an item by id after the ranked loop, so the intent gate
        # applies here too: a paused, referenced, let-go or answered-check
        # item, or one a "Check once" still holds, is never resurrected. The
        # task stays pending (nothing is written) and serves once intent
        # allows it again.
        pending_followups = [pending for pending in pending_followups
                             if intent_view.withhold_reason(str(pending["practice_item_id"])) is None]
    pending_followups = serving_exclusions.hold_deferred_followups(pending_followups, admission.reads.exclusions, withheld)
    if device_refusals is not None:
        # Mobile PR-6: the follow-up door again; the task stays pending for the desktop.
        pending_followups = [
            pending
            for pending in pending_followups
            if not _held_for_device(vault, device_refusals, str(pending["practice_item_id"]), withheld, device_deferred)
        ]
    requested_id_set = set(requested_item_ids)
    queue, probe_reserved_exclusions, probe_item_ids, probe_entropy_before = _score_candidates(
        vault, admission, inputs, requested_id_set, withheld, device_deferred
    )
    queue.sort(
        key=lambda scheduled: (
            -scheduled.components.get("selection_reward", 0.0),
            -scheduled.priority,
            scheduled.practice_item_id,
        )
    )
    if placement_serving is not None:
        queue = _order_new_material(vault, queue, placement_serving, taught_first)
    # DL2 (§5.2): the items due "Check once" requests chose; composition never
    # drops them for value or cost (fix round 4, R2: the learner asked).
    check_item_ids: frozenset[str] = frozenset()
    if intent_view is not None and intent_view.due_checks():
        # DL2 (§5.2): one item per due "Check once", the top-ranked of its
        # candidates; the dated request is that item.
        queue, chosen_checks = intent_view.pick_checks(queue)
        chosen = set(chosen_checks)
        check_item_ids = frozenset(chosen)
        candidates = {item_id for check in intent_view.due_checks() for item_id in check.candidates}
        requested_item_ids = [
            item_id for item_id in requested_item_ids if item_id not in candidates or item_id in chosen
        ]
    # Propensity is computed on the greedy-sorted order, before exploration reorders
    # it: it is P(this candidate is served | slate) under the seeded exploration
    # policy, which is what off-policy estimation reweights by.
    propensity_by_id = _selection_propensities(queue, session, config)
    greedy_queue = list(queue)
    # mvp-0.21 (voi_stopping): no teach-back count; each teach-back stays
    # while its value, conditional on those already kept, pays for its
    # minutes (a teach-back is a valued probe, router D11). Valued once,
    # before the draw.
    # A due check's teach-back is the learner's request, served, not valued
    # (DL2 verify F14, fix round 4 R2): it is left out of the value
    # admission and kept by the cap without counting toward it.
    teach_back_admitted, teach_back_voi_decisions = _teach_back_value_admission(
        vault,
        reads.voi_context,
        [scheduled for scheduled in greedy_queue if scheduled.practice_item_id not in check_item_ids]
        if check_item_ids
        else greedy_queue,
        config,
    )
    queue = _apply_seeded_exploration(queue, session, config, now)

    # The contrast pairs' drawn order of the live composition, recorded by the persist step.
    live_contrast_decisions: list[Any] = []
    pin_in_composition = probe_router_fixes_on(config.algorithms.algorithm_version)  # see router_pin_first

    def compose(composed: list[ScheduledItem], *, record: bool) -> list[ScheduledItem]:
        # The deterministic composition after the exploration draw. One function
        # for the live build and for router R1's counterfactual outcomes, so an
        # offer's logged propensity is computed through exactly these steps;
        # ``record`` is False only for those counterfactuals, whose pair order is
        # never the one served.
        composed = _enforce_teach_back_session_cap(
            composed, config.teach_back.session_cap, admitted=teach_back_admitted, keep=check_item_ids
        )
        # Goal-composition quota: guarantee a floor share of goal-frontier items in the
        # ordered queue while a goal has at-risk facets. Applied before the limit slice
        # so the floor holds even in short sessions, and before follow-up insertion
        # (force-inserted follow-ups are a separate triggered decision).
        composed = _apply_goal_quota(composed, frontier.quota_floor)
        # Requested-items floor (spec §4a): the learner explicitly asked to chase a
        # promoted item, so guarantee up to N of them a front slot. Applied AFTER the
        # goal quota — the goal quota establishes its floor first, then this pulls at
        # most `requested_items_per_session` items to the very front, displacing the
        # goal prefix by at most that many positions (a tiny cap, default 1). Reorder
        # only: it can never surface a requested item that failed eligibility/gates,
        # because it only touches items already in the built (eligible) queue.
        composed = _apply_requested_floor(
            composed,
            requested_item_ids,
            config.tutor_promotion.requested_items_per_session,
        )
        composed = _rotate_same_day_frontier_repeats(composed, item_states, now)
        composed = _insert_pending_followups(
            vault, composed, pending_followups, readiness_factor, item_states=item_states,
            generated_probes=generated_probe_ids,
        )
        composed, decisions = _apply_contrast_pair_order(vault, composed, session)
        if record:
            live_contrast_decisions[:] = decisions
        return router_pin_first(composed) if pin_in_composition else composed

    queue = compose(queue, record=True) if pin_in_composition else router_pin_first(compose(queue, record=True))
    active_session_presentation = inputs.active_session_presentation
    # The session's committed presentation this build ends ("invalidated"), by the persist step.
    invalidated_presentation_id: str | None = None
    if active_session_presentation is not None and probe_block_reason is not None:
        invalidated_presentation_id = active_session_presentation.id
        active_session_presentation = None
    if active_session_presentation is not None:
        # A selected presentation is a durable assignment, not a suggestion to
        # recompute on every queue refresh. Keep it at the front until it is
        # served/consumed or explicitly ended.
        assigned = next(
            (
                item
                for item in queue
                if item.practice_item_id == active_session_presentation.practice_item_id
            ),
            None,
        )
        if assigned is not None:
            queue = [assigned] + [item for item in queue if item is not assigned]
        elif device_refusals is not None and _held_for_device(vault, device_refusals, active_session_presentation.practice_item_id, withheld, device_deferred):
            # Not this device's to show, and still the session's assignment: the
            # desktop resumes it, so this build neither pins nor ends it.
            active_session_presentation = None
        else:
            invalidated_presentation_id = active_session_presentation.id
            active_session_presentation = None
    considered_queue = list(queue)
    if limit is not None:
        queue = queue[:limit]
    # §11.2 intent-first composition — SHADOW ONLY. Compute the intent + rankings
    # over the already-composed live queue and log them alongside live behavior;
    # the live queue is NOT reordered (promotion needs held-out gains, not here).
    shadow_intent = None
    if vault.config.probe.shadow.enabled:
        from learnloop.scheduling.intent_planner import shadow_intent_plan

        shadow_intent = shadow_intent_plan(vault, considered_queue)
    ranked = RankedQueue(
        queue=queue,
        considered_queue=considered_queue,
        greedy_queue=greedy_queue,
        probe_reserved_exclusions=probe_reserved_exclusions,
        probe_item_ids=probe_item_ids,
        probe_entropy_before=probe_entropy_before,
        propensity_by_id=propensity_by_id,
        check_item_ids=check_item_ids,
        teach_back_voi_decisions=teach_back_voi_decisions,
        contrast_decisions=live_contrast_decisions,
        active_session_presentation=active_session_presentation,
        invalidated_presentation_id=invalidated_presentation_id,
        shadow_intent=shadow_intent,
        compose=compose,
        exclusions=exclusions,
        device_deferred=frozenset(device_deferred),
    )
    return replace(ranked, record=_slate_decision(config, reads, inputs, ranked)) if inputs.records_slate else ranked


def _slate_decision(config: LearnLoopConfig, reads: Any, inputs: RankInputs, ranked: RankedQueue) -> Any:
    """The slate's record of what :func:`rank_due` decided: the head, the rule that put it first, the candidates
    below it and everything kept off (``slate_record.slate_decision``; None when it cannot be built)."""

    presentation, placement = ranked.active_session_presentation, reads.placement_serving
    return slate_record.slate_decision(
        served=ranked.queue, considered=ranked.considered_queue, greedy=ranked.greedy_queue, withheld=ranked.exclusions,
        teach_back_value=voi.voi_stopping_active(config, voi.SITE_TEACH_BACK), cold_deferrals=inputs.cold_deferrals,
        placement_check_exclusions=placement.check_exclusions if placement is not None else {},
        propensity=ranked.propensity_by_id, limit=inputs.limit, session_id=inputs.session.session_id,
        pinned_item_id=presentation.practice_item_id if presentation is not None else None,
        check_item_ids=ranked.check_item_ids, probe_block_reason=reads.probe_block_reason,
        algorithm_version=config.algorithms.algorithm_version, selection_policy=SELECTION_POLICY,
    )


def _score_candidates(
    vault: LoadedVault,
    admission: "_BuildAdmission",
    inputs: RankInputs,
    requested_id_set: set[str],
    withheld: Any,
    device_deferred: set[str],
) -> tuple[list[ScheduledItem], list[ScheduledItem], dict[str, str], dict[str, float]]:
    """The candidate loop: each item's admission reason, then the admitted items' ranking components, selection
    reward and floors. Returns ``(queue, probe_reserved_exclusions, probe_item_ids, probe_entropy_before)``, the
    queue unsorted."""

    reads = admission.reads
    config = vault.config
    item_states, exclusions, intent_view = reads.item_states, reads.exclusions, reads.intent_view
    mastery_states, open_episodes, errors_by_lo = reads.mastery_states, reads.open_episodes, reads.errors_by_lo
    placement_serving, device_refusals = reads.placement_serving, reads.device_refusals
    readiness_factor, quality_states = inputs.readiness_factor, inputs.quality_states
    facet_states_by_lo, evaluated_head_ids = inputs.facet_states_by_lo, inputs.evaluated_head_ids
    queue: list[ScheduledItem] = []
    # Annotation-only rows for diagnostic surfaces the freshness rules kept out
    # of the queue. Logged with the slate ("no silent caps"), never served.
    probe_reserved_exclusions: list[ScheduledItem] = []
    probe_item_ids: dict[str, str] = {}
    probe_entropy_before: dict[str, float] = {}
    for item in vault.practice_items.values():
        state = item_states.get(item.id)
        requested = item.id in requested_id_set
        # THE admission predicate, with intent's gate after the routine one
        # (DL2 §5.3: Pause, Reference, Let go and an answered "Check once" are
        # not served, requests included; a check holds its items back until
        # its date; a held-out or reserved item is never a check).
        reason = admission_reason(
            vault,
            item,
            state,
            exclusions,
            admission,
            requested=requested,
            intent_gate=intent_view.withhold_reason if intent_view is not None else None,
        )
        device_held = reason == DEVICE_INELIGIBLE
        if reason is not None and not device_held:
            if reason in PROBE_RESERVED_GATES:
                # In an open probe episode but not servable as a probe this
                # refresh. The surface stays reserved rather than leaking into
                # ordinary practice; the exclusion is logged with the slate so
                # it never fails silently.
                score = admission.probe_score(item, state)
                score.record(item.id, probe_item_ids, probe_entropy_before)
                probe_reserved_exclusions.append(admission.reserved_annotation(item, score, readiness_factor))
            withheld(reason, item.id)
            continue
        learning_object = vault.learning_object_for_item(item)
        mastery = mastery_states.get(learning_object.id)
        episode = open_episodes.get(learning_object.id)
        in_probe = admission.in_probe(item)
        new_material, assumed_check = (False, False) if requested else admission.placement(item, state)[1:]
        # The ranking components and, in an open probe episode, the probe's
        # (``_BuildAdmission.probe_score``: read once per build, so the probe
        # gate above and this ranking see the same values).
        score = admission.probe_score(item, state)
        score.record(item.id, probe_item_ids, probe_entropy_before)
        components = dict(score.components)
        goal_frontier_component = components["goal_frontier"]
        probe_familiarity_discount = score.probe_familiarity_discount
        hypothesis_channel = score.hypothesis_channel

        legacy_priority = _priority(components, config)
        intent = _intent_for_item(item, in_probe=in_probe, components=components)
        reward = score_selection_reward(
            vault,
            item,
            learning_object,
            mastery=mastery,
            facet_states=facet_states_by_lo.get(learning_object.id, []),
            quality_state=quality_states.get(item.id),
            active_errors=errors_by_lo.get(learning_object.id, []),
            base_components=components,
            probe_eig=components.get("probe_eig_raw", components["probe_eig"]),
            probe_familiarity_discount=probe_familiarity_discount,
            intent=intent,
        )
        components.update(reward.as_components())
        boundary_priority = 0.20 * max(0.0, components.get("targeted_boundary_fit", 0.0))
        components["boundary_target"] = boundary_priority
        components["legacy_priority"] = legacy_priority
        priority = max(legacy_priority, boundary_priority)
        if item.practice_mode == "teach_back":
            # Small floor (not a new weight): transfer escalation keeps solid
            # items weakly schedulable, so a teach_back item must survive the
            # zero-priority filter and rank by its selection reward.
            priority = max(priority, _TEACH_BACK_PRIORITY_FLOOR)
        if new_material or assumed_check:
            # F2: the same small floor the predecessor's opening episode gave a
            # never-attempted LO; the selection reward decides the rest.
            components["new_material" if new_material else "assumed_check"] = 1.0
            if new_material and state is not None and state.last_attempt_at is not None:
                # mvp-0.56's receipt: absent on every never-attempted item, so a build without one is the predecessor's.
                components["unevidenced_return"] = 1.0
            if assumed_check and placement_serving is not None:
                if learning_object.id in placement_serving.committed_learning_object_ids:
                    # A prerequisite created from the learner's own text.
                    components["gap_commitment_check"] = 1.0
                elif (
                    learning_object.id in placement_serving.gap_check_learning_object_ids
                    or learning_object.id in placement_serving.advanced_learning_object_ids
                ):
                    components["gap_sooner_check"] = 1.0
            priority = max(priority, _TEACH_BACK_PRIORITY_FLOOR)
        if episode is not None and (mastery is None or mastery.last_evidence_at is None):
            # Cold-start floor (probe redesign §10): an open episode — including
            # a pending_items one — keeps its never-attempted LO practicable for
            # belief-only ordinary practice instead of blocking on instruments.
            priority = max(priority, _TEACH_BACK_PRIORITY_FLOOR)
        if intent_view is not None and intent_view.pushes(item.id, state):
            # DL2 (§6.1): Learn and Master keep their not-yet-due items in
            # reach of the push lane, as a goal frontier does.
            components["intent_push"] = 1.0
            priority = max(priority, _TEACH_BACK_PRIORITY_FLOOR)
        if item.id in requested_id_set:
            # Requested-items eligibility floor: the learner explicitly asked
            # for this card (promotion or easier/harder variant) and it has no
            # attempt/state/due signal yet — zero scheduler priority by
            # construction. It must survive this filter for the §4a requested
            # reorder floor below to be able to pull it forward.
            priority = max(priority, _REQUESTED_PRIORITY_FLOOR)
        if priority <= 0:
            withheld("zero_priority", item.id)
            continue
        if device_held:
            # Mobile PR-6 (§6.4): this device cannot answer it. Held here, not at
            # the gate, so only an item the build would have served counts as
            # waiting; before the draw, the composition and the limit, which only
            # ever see what it can answer.
            _held_for_device(vault, device_refusals, item.id, withheld, device_deferred)
            continue
        plain_english = _plain_english(item, components)
        if evaluated_head_ids and goal_frontier_component > 0:
            plain_english = plain_english + [
                f"evaluated terminal-contract head {version_id}"
                for version_id in evaluated_head_ids
            ]
        queue.append(
            ScheduledItem(
                practice_item_id=item.id,
                learning_object_id=learning_object.id,
                priority=priority,
                components=components,
                readiness_factor=readiness_factor,
                selected_mode=item.practice_mode,
                plain_english=plain_english,
                reward_debug=reward.as_debug(),
                hypothesis_channel=hypothesis_channel,
            )
        )

    return queue, probe_reserved_exclusions, probe_item_ids, probe_entropy_before


def _persist_due_queue(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None,
    session: SchedulerSession,
    limit: int | None,
    ranked: RankedQueue,
    cold_deferrals: list[dict[str, Any]],
    readiness_factor: float | None,
    short_session: bool,
    open_episodes: Mapping[str, Any],
    probe_block_reason: str | None,
    episode_posterior_cache: dict[str, Any],
    episode_eligible_cache: dict[str, Any],
    voi_probe_decisions: dict[str, Any],
    mastery_states: Mapping[str, MasteryState],
    facet_states_by_lo: Mapping[str, Any],
    quality_states: Mapping[str, PracticeItemQualityState],
) -> tuple[list[ScheduledItem], str, dict[str, str]]:
    """The one persist call a serving build with a session makes: the offer (:func:`_persist_offer`), then the
    slate's decision record the ranking returned (ADR-017: one record per slate row, written after everything the
    build decided). Returns the served queue stamped with its slate and candidate ids, the slate id and the candidate
    ids by item."""

    queue, slate_id, candidate_ids = _persist_offer(
        vault, repository, clock=clock, session=session, limit=limit, queue=ranked.queue,
        considered_queue=ranked.considered_queue, greedy_queue=ranked.greedy_queue,
        probe_reserved_exclusions=ranked.probe_reserved_exclusions, cold_deferrals=cold_deferrals,
        readiness_factor=readiness_factor, short_session=short_session, shadow_intent=ranked.shadow_intent,
        open_episodes=open_episodes, active_session_presentation=ranked.active_session_presentation,
        invalidated_presentation_id=ranked.invalidated_presentation_id, contrast_decisions=ranked.contrast_decisions,
        probe_block_reason=probe_block_reason, episode_posterior_cache=episode_posterior_cache,
        episode_eligible_cache=episode_eligible_cache, propensity_by_id=ranked.propensity_by_id,
        voi_probe_decisions=voi_probe_decisions, teach_back_voi_decisions=ranked.teach_back_voi_decisions,
        compose=ranked.compose, mastery_states=mastery_states, facet_states_by_lo=facet_states_by_lo,
        quality_states=quality_states, probe_item_ids=ranked.probe_item_ids,
        probe_entropy_before=ranked.probe_entropy_before,
    )
    record_slate(repository, ranked.record, slate_id=slate_id)
    return queue, slate_id, candidate_ids


def _persist_offer(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None,
    session: SchedulerSession,
    limit: int | None,
    queue: list[ScheduledItem],
    considered_queue: list[ScheduledItem],
    greedy_queue: list[ScheduledItem],
    probe_reserved_exclusions: list[ScheduledItem],
    cold_deferrals: list[dict[str, Any]],
    readiness_factor: float | None,
    short_session: bool,
    shadow_intent: Any,
    open_episodes: Mapping[str, Any],
    active_session_presentation: Any,
    invalidated_presentation_id: str | None,
    contrast_decisions: list[Any],
    probe_block_reason: str | None,
    episode_posterior_cache: dict[str, Any],
    episode_eligible_cache: dict[str, Any],
    propensity_by_id: dict[str, float],
    voi_probe_decisions: dict[str, Any],
    teach_back_voi_decisions: list[dict[str, Any]],
    compose: Any,
    mastery_states: Mapping[str, MasteryState],
    facet_states_by_lo: Mapping[str, Any],
    quality_states: Mapping[str, PracticeItemQualityState],
    probe_item_ids: dict[str, str],
    probe_entropy_before: dict[str, float],
) -> tuple[list[ScheduledItem], str, dict[str, str]]:
    """Every write a serving build with a session makes after its composition.

    In order: the session's presentation the composition left no place for is
    ended, the contrast pairs' drawn order recorded, then the slate with its
    explanations, decision features, the head probe's presentation and the
    value forecasts. Returns the served queue stamped with its slate and
    candidate ids, the slate id and the candidate ids by item. A read build
    never reaches this, so it writes none of these rows.
    """

    config = vault.config
    if invalidated_presentation_id is not None:
        repository.end_probe_presentation(invalidated_presentation_id, end_reason="invalidated", clock=clock)
    if contrast_decisions:
        _record_contrast_pair_servings(repository, contrast_decisions, session, clock=clock)
    selected_ids = {item.practice_item_id for item in queue}
    explanations = [
        _explanation_payload(
            item,
            selected=item.practice_item_id in selected_ids,
            # Later composition and learner choice change the action
            # distribution. The pre-composition draw is not an OPE weight.
            selection_propensity=None,
        )
        for item in considered_queue
    ] + [
        # "No silent caps": reserved diagnostic surfaces excluded by the
        # freshness rules are logged as unselected candidates, so the slate
        # says WHY a probe surface was withheld instead of omitting it.
        _explanation_payload(excluded, selected=False, selection_propensity=None)
        for excluded in probe_reserved_exclusions
    ]
    # Same contract for the cold lane: a single-use measurement held back
    # because its answer was revealed is visible in the slate instead of
    # looking like the task silently vanishing for a day. Merged onto the
    # item's own row when it is already a candidate (the cold item is an
    # ordinary practice card too, and the slate holds one row per item);
    # appended as an unselected annotation when the deferral is the only
    # reason the item was considered at all.
    explanations = _merge_cold_deferral_explanations(
        vault, explanations, cold_deferrals, readiness_factor
    )
    probe_presentation, probe_forecast_context = _head_probe_presentation(
        vault, repository, clock=clock, session=session, queue=queue, considered_queue=considered_queue,
        greedy_queue=greedy_queue, open_episodes=open_episodes,
        active_session_presentation=active_session_presentation, probe_block_reason=probe_block_reason,
        episode_posterior_cache=episode_posterior_cache, episode_eligible_cache=episode_eligible_cache,
        propensity_by_id=propensity_by_id, voi_probe_decisions=voi_probe_decisions, compose=compose,
    )
    ability_by_lo: dict[str, dict[str, object]] = {}
    # The decision_features receipt reads the error events through the
    # diagnosis overlay (owner decision 2026-10-12/13, the Guide-fix
    # audit's question 3): on a split vault its misconception posterior is
    # the diagnoser's verdict, not the blind grader's taxonomy prior. A
    # joint-graded event reads as stored, so a joint vault logs what it
    # always logged. Logging only: nothing here is served.
    feature_errors_by_lo = _errors_by_learning_object(repository.active_error_events_overlaid())
    for explanation in explanations:
        explanation["components"]["base_selection_propensity"] = propensity_by_id.get(explanation["practice_item_id"], 0.0)
        explanation["propensity_kind"] = UNAVAILABLE_PROPENSITY_KIND
        decision_item = vault.practice_items.get(explanation["practice_item_id"])
        if decision_item is None:
            continue
        features = _selection_decision_features(
            vault,
            decision_item,
            mastery_states=mastery_states,
            facet_states_by_lo=facet_states_by_lo,
            errors_by_lo=feature_errors_by_lo,
            quality_states=quality_states,
            ability_by_lo=ability_by_lo,
        )
        if features is not None:
            explanation["decision_features"] = features
    slate_id = repository.record_scheduler_slate(
        explanations,
        session_id=session.session_id,
        algorithm_version=config.algorithms.algorithm_version,
        requested_limit=limit,
        session_context=_session_context(session, short_session=short_session, readiness_factor=readiness_factor, shadow_intent=shadow_intent),
        config_snapshot=_scheduler_config_snapshot(config),
        selection_policy=SELECTION_POLICY,
        probe_presentation=probe_presentation,
        clock=clock,
    )
    candidates = {row["practice_item_id"]: row["id"] for row in repository.scheduler_slate_candidates(slate_id)}
    queue = [replace(scheduled, scheduler_slate_id=slate_id, scheduler_candidate_id=candidates[scheduled.practice_item_id]) for scheduled in queue]
    if voi_probe_decisions or teach_back_voi_decisions:
        # mvp-0.21 composed with EVSI calibration: the value decisions this
        # offer acted on (teach-backs kept or dropped, probes withheld) are
        # forecasts, one per decision per offer (router R1's grain), with
        # R1's exploration marker on a teach-back the draw moved forward.
        voi.record_offer_value_forecasts(
            vault,
            repository,
            slate_id=slate_id,
            candidate_ids=candidates,
            probe_decisions=voi_probe_decisions,
            teach_back_receipts=teach_back_voi_decisions,
            exploration_by_item={
                scheduled.practice_item_id: {
                    "mechanism": "scheduler_seeded_exploration",
                    "exploration_selected": True,
                    "exploration_rate": scheduled.components.get("exploration_rate"),
                    "exploration_propensity": propensity_by_id.get(scheduled.practice_item_id, 0.0),
                    "greedy_item_id": greedy_queue[0].practice_item_id if greedy_queue else None,
                }
                for scheduled in queue
                if scheduled.components.get("exploration_selected", 0.0) > 0.0
            },
            clock=clock,
        )
    committed = repository.active_probe_presentation_for_session(session.session_id)
    if (
        committed is not None
        and probe_presentation is not None
        and probe_forecast_context is not None
        and committed.practice_item_id == probe_presentation["practice_item_id"]
    ):
        # EVSI calibration Part B: the selection's forecast, logged beside
        # it (no serving change; idempotent per presentation).
        record_presentation_forecast(
            vault,
            repository,
            committed,
            learning_object_id=probe_forecast_context[0],
            candidate_count=probe_forecast_context[1],
            clock=clock,
        )
    if committed is not None:
        for scheduled in queue:
            scheduled.components["probe_committed"] = (
                1.0 if scheduled.practice_item_id == committed.practice_item_id else 0.0
            )
    repository.insert_scheduler_explanations(
        explanations,
        session_id=session.session_id,
        algorithm_version=config.algorithms.algorithm_version,
        retention_limit=config.scheduler.candidate_log_retention_limit,
        clock=clock,
    )
    _record_probe_elicitation(
        repository, queue, probe_item_ids, session, entropy_before=probe_entropy_before, clock=clock
    )
    return queue, slate_id, candidates


def _head_probe_presentation(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None,
    session: SchedulerSession,
    queue: list[ScheduledItem],
    considered_queue: list[ScheduledItem],
    greedy_queue: list[ScheduledItem],
    open_episodes: Mapping[str, Any],
    active_session_presentation: Any,
    probe_block_reason: str | None,
    episode_posterior_cache: dict[str, Any],
    episode_eligible_cache: dict[str, Any],
    propensity_by_id: dict[str, float],
    voi_probe_decisions: dict[str, Any],
    compose: Any,
) -> tuple[dict[str, Any] | None, tuple[str, int] | None]:
    """The presentation the slate commits when the served head is an in-progress
    episode's probe (and the forecast context to log beside it), or ``(None, None)``."""

    config = vault.config
    probe_presentation = None
    probe_forecast_context: tuple[str, int] | None = None
    if queue:
        selected = queue[0]
        episode = open_episodes.get(selected.learning_object_id)
        if (
            episode is not None
            and episode.status == "in_progress"
            and selected.components.get("probe_eig", 0.0) > 0.0
            and active_session_presentation is None
            and repository.active_probe_presentation(episode.id) is None
            and probe_block_reason is None
        ):
            context = _load_episode_context(
                vault, repository, episode, episode_posterior_cache
            )
            if context is not None:
                eligible_by_id = _load_episode_eligible(
                    vault,
                    repository,
                    episode,
                    context,
                    episode_eligible_cache,
                )
                eligible = eligible_by_id.get(selected.practice_item_id)
                if eligible is not None:
                    extra_components = None
                    if vault.config.probe.shadow.enabled:
                        from learnloop.diagnosis.calibration_sessions import (
                            routine_planner_shadow,
                        )

                        planner = routine_planner_shadow(vault, repository, episode.id)
                        if planner is not None:
                            extra_components = {"shadow_planner": planner}
                    if selected.components.get("exploration_selected", 0.0) > 0.0:
                        # Router R1 (mvp-0.15): the seeded exploration moved
                        # this probe to the front; it is not the EIG pick
                        # the presentation's other components describe.
                        extra_components = {
                            **(extra_components or {}),
                            "scheduler_exploration": {
                                "mechanism": "scheduler_seeded_exploration",
                                "exploration_selected": True,
                                "exploration_rate": selected.components.get("exploration_rate"),
                                "exploration_propensity": propensity_by_id.get(
                                    selected.practice_item_id, 0.0
                                ),
                                "greedy_item_id": greedy_queue[0].practice_item_id,
                            },
                        }
                    voi_decision = voi_probe_decisions.get(episode.id)
                    if voi_decision is not None:
                        # mvp-0.21: the continue decision that admitted
                        # this observation. It names value's own pick
                        # (``recommended_ref``) and the item served, with
                        # the SERVED item's complete forecast and how it
                        # came to the front (router R1's seeded
                        # exploration and its propensity, or the queue's
                        # greedy order), so calibration scores the answer
                        # against the forecast of the question asked.
                        explored = selected.components.get("exploration_selected", 0.0) > 0.0
                        served_by: dict[str, Any] = {
                            "mechanism": (
                                "scheduler_seeded_exploration" if explored else "scheduler_greedy_order"
                            ),
                            # Review F11: the probability this item heads
                            # the COMPOSED queue (every draw outcome
                            # recomposed as the build composes), not the
                            # pre-composition draw's, which is kept apart.
                            "selection_propensity": _composed_head_probability(
                                selected.practice_item_id,
                                greedy_queue=greedy_queue,
                                considered=considered_queue,
                                session=session,
                                config=config,
                                compose=compose,
                                pinned_item_id=None,
                            ),
                            "selection_propensity_kind": "composed_outcomes",
                            "base_draw_propensity": propensity_by_id.get(selected.practice_item_id, 0.0),
                            "greedy_item_id": greedy_queue[0].practice_item_id,
                        }
                        if explored:
                            served_by["exploration_rate"] = selected.components.get("exploration_rate")
                        # The multi-family EVSI study's rank 1: where value
                        # outranked the robust completion gate, the
                        # committed receipt says what the gate would have
                        # said (computed once per committed observation).
                        gate_applies, gate_verdict = robust_gate_counterfactual(
                            vault, repository, episode, context[1]
                        )
                        if gate_applies:
                            voi_decision = voi.with_robust_gate_counterfactual(voi_decision, gate_verdict)
                        extra_components = {
                            **(extra_components or {}),
                            "voi_stopping": voi_decision.as_dict(
                                served_ref=selected.practice_item_id, served_by=served_by
                            ),
                        }
                    try:
                        probe_presentation = presentation_commit_payload(
                            vault,
                            repository,
                            episode,
                            eligible,
                            candidates=list(eligible_by_id.values()),
                            extra_selection_components=extra_components,
                            clock=clock,
                        )
                    except (RoutineDisplayCovered, EpisodeOwned):
                        # UX Phase 4 round 7: its answer was just shown on
                        # a routine display. No presentation is committed;
                        # the slate still records and the item is served
                        # as ordinary practice.
                        probe_presentation = None
                    else:
                        probe_forecast_context = (episode.learning_object_id, len(eligible_by_id))
    return probe_presentation, probe_forecast_context


def _exploration_support(
    queue: list[ScheduledItem],
    session: SchedulerSession,
    config: LearnLoopConfig,
) -> tuple[float, list[ScheduledItem]] | None:
    """The seeded epsilon tie-break's design: ``(rate, near-tie alternatives)``.

    ``None`` means the build is greedy: exploration is off (its rate, or the
    session's ``seeded_exploration``), there is no session to seed it, a single
    candidate, or no alternative within the reward window. PROBE-intent items
    (in-episode diagnostic probes and teach-backs) are ordinary near-ties
    (``mvp-0.15``; teach-backs included: owner decision D11, a teach-back
    dialogue is a high-value probe).
    """

    rate = clamp(config.scheduler.selection_exploration_rate)
    if rate <= 0 or session.session_id is None or not session.seeded_exploration or len(queue) < 2:
        return None
    best = queue[0]
    best_reward = best.components.get("selection_reward", 0.0)
    window = max(config.scheduler.selection_exploration_reward_window, 0.0)
    alternatives = [
        item
        for item in queue[1:]
        if best_reward - item.components.get("selection_reward", 0.0) <= window
    ]
    if not alternatives:
        return None
    return rate, alternatives


def _explore_to_front(
    queue: list[ScheduledItem], selected: ScheduledItem, rate: float
) -> list[ScheduledItem]:
    """The order an exploration draw that chose ``selected`` produces."""

    promoted = replace(
        selected,
        components={
            **selected.components,
            "exploration_selected": 1.0,
            "exploration_rate": rate,
        },
        plain_english=[
            "seeded exploration"
        ] + [reason for reason in selected.plain_english if reason != "seeded exploration"],
    )
    return [promoted] + [
        item
        for item in queue
        if item.practice_item_id != selected.practice_item_id
    ]


def _pin_presentation(
    queue: list[ScheduledItem], practice_item_id: str | None
) -> list[ScheduledItem]:
    """The committed presentation pin, without its invalidation side effect."""

    if practice_item_id is None:
        return list(queue)
    assigned = next((item for item in queue if item.practice_item_id == practice_item_id), None)
    if assigned is None:
        return list(queue)
    return [assigned] + [item for item in queue if item is not assigned]


def _exploration_draws(
    queue: list[ScheduledItem], session: SchedulerSession, now: datetime, alternatives: list[ScheduledItem]
) -> tuple[float, float]:
    """The seeded roll and choice fractions ``_apply_seeded_exploration`` uses."""

    roll = _stable_fraction("roll", str(session.session_id), now, [item.practice_item_id for item in queue])
    choice = _stable_fraction(
        "choice", str(session.session_id), now, [item.practice_item_id for item in alternatives]
    )
    return roll, choice


def _held_for_device(
    vault: LoadedVault, device_refusals: Mapping[str, Any], practice_item_id: str, withheld: Any, deferred: set[str]
) -> bool:
    """The by-id ways into a build: a follow-up task, a committed presentation. A
    task naming a retired card is not an item waiting for the desktop.

    ``device_refusals``: the device's refusal of every item, gathered
    (``AdmissionReads.device_refusals``); an item it refuses is added to
    ``deferred``, which the shell adds to ``DeviceFilter.deferred``
    (``DeviceFilter.holds_back``, without the host call)."""

    item = vault.practice_items.get(practice_item_id)
    if item is None or item.status != "active" or not practice_item_servable(vault, item):
        return False
    if not _gathered(device_refusals[item.id]):
        return False
    deferred.add(item.id)
    withheld("device_ineligible", practice_item_id)
    return True


def _fill_offer_trace(
    trace: OfferTrace,
    *,
    config: LearnLoopConfig,
    session: SchedulerSession,
    now: datetime,
    limit: int | None,
    greedy_queue: list[ScheduledItem],
    considered: list[ScheduledItem],
    compose,
    base_propensity: dict[str, float],
    pinned_item_id: str | None,
    probe_block_reason: str | None,
    cold_deferrals: list[dict[str, Any]],
    slate_id: str | None,
    candidate_ids: dict[str, str],
    placement_active: bool,
    session_context: dict[str, Any] | None = None,
) -> None:
    """Record the build's decision inputs and its exploration's whole support.

    Each outcome of the seeded draw is recomposed through ``compose`` (the live
    build's own composition, without audit writes) and the committed
    presentation pin, so the composed order under every outcome is exactly what
    the build would have produced. Read-only: nothing here changes the queue.
    """

    trace.algorithm_version = config.algorithms.algorithm_version
    trace.session_id = session.session_id
    trace.now_iso = now.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    trace.limit = limit
    trace.slate_id = slate_id
    trace.candidate_ids = dict(candidate_ids)
    trace.greedy_item_ids = tuple(item.practice_item_id for item in greedy_queue)
    trace.greedy = tuple(greedy_queue)
    trace.considered = tuple(considered)
    trace.base_propensity = dict(base_propensity)
    trace.pinned_item_id = pinned_item_id
    trace.probe_block_reason = probe_block_reason
    trace.cold_deferrals = tuple(dict(row) for row in cold_deferrals)
    trace.placement_active = placement_active
    trace.session_context = dict(session_context or {})
    trace.config_snapshot = {
        "algorithm_version": config.algorithms.algorithm_version,
        "scheduler": config.scheduler.model_dump(mode="json"),
        "teach_back_session_cap": config.teach_back.session_cap,
        "requested_items_per_session": config.tutor_promotion.requested_items_per_session,
        "router": config.router.model_dump(mode="json"),
    }
    # The value-of-information switches shape the build too.
    trace.config_snapshot["voi_stopping"] = config.voi_stopping.model_dump(mode="json")
    rate = clamp(config.scheduler.selection_exploration_rate)
    window = max(config.scheduler.selection_exploration_reward_window, 0.0)
    support = _exploration_support(greedy_queue, session, config)
    exploration: dict[str, Any] = {
        "mechanism": "scheduler_seeded_exploration",
        "rate": rate,
        "reward_window": window,
        # Every vault has admitted probe ties since mvp-0.15; the logged trace keeps the key (the due-queue
        # goldens hold it).
        "probe_ties_admitted": True,
        "best_item_id": greedy_queue[0].practice_item_id if greedy_queue else None,
        "alternative_item_ids": [],
        "realized_item_id": None,
    }
    if support is None:
        trace.exploration = exploration
        trace.outcomes = (ExplorationOutcome(None, 1.0, tuple(considered)),)
        trace.realized = 0
        return
    support_rate, alternatives = support
    roll, choice = _exploration_draws(greedy_queue, session, now, alternatives)
    explored = roll < support_rate
    realized_item_id = None
    if explored:
        index = int(choice * len(alternatives))
        realized_item_id = alternatives[min(index, len(alternatives) - 1)].practice_item_id
    exploration.update(
        {
            "alternative_item_ids": [item.practice_item_id for item in alternatives],
            "realized_item_id": realized_item_id,
            "roll": roll,
            "choice": choice,
            # The draw's seed material is (label, session, UTC date, sorted
            # candidate ids); its hash identifies the draw without the ids.
            "seed": hashlib.sha256(
                "|".join(
                    [str(session.session_id), now.date().isoformat(), *sorted(trace.greedy_item_ids)]
                ).encode("utf-8")
            ).hexdigest()[:32],
        }
    )
    outcomes = _support_outcomes(greedy_queue, support, compose, pinned_item_id)
    realized = next(
        (index for index, outcome in enumerate(outcomes) if outcome.explored_item_id == realized_item_id),
        0,
    )
    trace.exploration = exploration
    trace.outcomes = tuple(outcomes)
    trace.realized = realized


def _support_outcomes(
    greedy_queue: list[ScheduledItem],
    support: tuple[float, list[ScheduledItem]],
    compose,
    pinned_item_id: str | None,
) -> list[ExplorationOutcome]:
    """Every outcome of the seeded draw, each recomposed through ``compose``
    (the live build's own composition, without audit writes) and the committed
    presentation pin: the greedy order (when ``1 - rate > 0``) first, then one
    outcome per near-tie alternative."""

    support_rate, alternatives = support
    outcomes: list[ExplorationOutcome] = []
    greedy_probability = 1.0 - support_rate
    if greedy_probability > 0:
        outcomes.append(
            ExplorationOutcome(
                None,
                greedy_probability,
                tuple(_pin_presentation(compose(list(greedy_queue), record=False), pinned_item_id)),
            )
        )
    share = support_rate / len(alternatives)
    for alternative in alternatives:
        pre = _explore_to_front(list(greedy_queue), alternative, support_rate)
        outcomes.append(
            ExplorationOutcome(
                alternative.practice_item_id,
                share,
                tuple(_pin_presentation(compose(pre, record=False), pinned_item_id)),
            )
        )
    return outcomes


def _composed_head_probability(
    practice_item_id: str,
    *,
    greedy_queue: list[ScheduledItem],
    considered: list[ScheduledItem],
    session: SchedulerSession,
    config: LearnLoopConfig,
    compose,
    pinned_item_id: str | None,
) -> float:
    """``P(practice_item_id heads the composed queue)`` over the seeded draw's
    whole support: each outcome recomposed exactly as the live build composes
    (router R1's offer-trace machinery), so a teach-back value dropped, a
    requested floor or a follow-up insertion is accounted for. Review F11: the
    pre-composition draw probability (``_selection_propensities``) is the
    probability of the draw, not of the item served."""

    support = _exploration_support(greedy_queue, session, config)
    if support is None:
        outcomes = [ExplorationOutcome(None, 1.0, tuple(considered))]
    else:
        outcomes = _support_outcomes(greedy_queue, support, compose, pinned_item_id)
    return float(
        sum(
            outcome.probability
            for outcome in outcomes
            if outcome.composed and outcome.composed[0].practice_item_id == practice_item_id
        )
    )


@dataclass(frozen=True)
class _PlacementServing:
    """What learner-field F2 placement changes about one queue build."""

    open_learning_object_ids: frozenset[str]
    #: Passed their check: remaining learning items withheld (maintenance).
    maintained_learning_object_ids: frozenset[str]
    back_to_learning_learning_object_ids: frozenset[str]
    #: One first-review check item per assumed LO whose review is due.
    check_items: dict[str, str]
    predictor: Any
    #: Learner-text gaps: maintenance LOs whose brought-forward check is due
    #: (mvp-0.16), open assumptions it brought forward, and created LOs whose
    #: light commitment is open (their check is the seed item).
    gap_check_learning_object_ids: frozenset[str] = frozenset()
    advanced_learning_object_ids: frozenset[str] = frozenset()
    committed_learning_object_ids: frozenset[str] = frozenset()
    #: mvp-0.56: answered items with no due time, free of the out-of-timing holds. With no evidence on their LO they
    #: start as learning (``_BuildAdmission.placement``). Empty below the tag or with the switch off.
    unevidenced_return_item_ids: frozenset[str] = frozenset()
    #: Items of an LO whose check is due that the check could not be chosen from, by rule (the slate record's).
    check_exclusions: Mapping[str, tuple[str, ...]] = field(default_factory=dict)


#: Practice modes never used as an assumed-known first review: the check is a
#: normal cold item, not a single-use diagnostic surface or an AI conversation.
_CHECK_EXCLUDED_MODES = frozenset({"diagnostic_probe", "diagnostic_microprobe", "teach_back"})


def _placement_serving(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None,
    persist: bool,
    item_states: Mapping[str, PracticeItemState],
    excluded_item_ids: set[str],
) -> _PlacementServing | None:
    """F2 placement state for one build, or None when placement is off.

    ``excluded_item_ids`` are the build's own exclusions (exam reservations,
    pending rung variants, staged-owned commitments), so a first-review check
    is chosen only among items the queue may actually serve. The check is a
    normal cold item picked for its LO rather than by the routine timing, so
    it also skips an open cold follow-up's reserved item and an item whose
    answer was revealed within the cold retrieval delay
    (``serving_exclusions.out_of_timing_serving_exclusions``), as the quick
    check and ``find_practice`` do.
    """

    from learnloop.placement.decisions import reconcile_fast_track
    from learnloop.placement.predictor import active_predictor
    from learnloop.placement.state import (
        choose_check_items,
        load_placement_state,
        placement_active,
        unevidenced_return_active,
    )

    if not placement_active(vault):
        return None
    if persist:
        reconcile_fast_track(vault, repository, clock=clock)
    now_iso = utc_now_iso(clock)
    state = load_placement_state(vault, repository, now_iso=now_iso)
    predictor = active_predictor(vault, repository, now_iso=now_iso)
    # A check answer whose diagnosis has not landed is the check: the decision
    # waits on it (owner decision 2026-10-12), so no second check item is served.
    due = state.due_learning_object_ids(now_iso) - state.awaiting_diagnosis_learning_object_ids
    gap_due = state.due_gap_check_learning_object_ids(now_iso) - state.awaiting_diagnosis_learning_object_ids
    due = due | gap_due
    # mvp-0.56: answers that set no review. Nothing about them gave the item a moment, so, like the check below, an
    # item here is picked outside the routine timing and takes the same holds: it never returns while a cold follow-up
    # has it or within the cold retrieval delay of its answer being shown, which is what keeps a primed answer's item
    # from coming straight back in the session that showed it.
    answered_unscheduled = (
        frozenset(
            item_id for item_id, item_state in item_states.items()
            if item_state.active and item_state.last_attempt_at is not None and item_state.due_at is None
            and getattr(vault.practice_items.get(item_id), "status", None) == "active"
        )
        if unevidenced_return_active(vault)
        else frozenset()
    )
    unevidenced_return_item_ids: frozenset[str] = frozenset()
    routine_excluded_item_ids = excluded_item_ids
    if due or answered_unscheduled:
        from learnloop.attempts.attempts import COLD_FOLLOWUP_TASK_KINDS
        from learnloop.diagnosis.remediation import COLD_RETRIEVAL_DELAY

        out_of_timing = out_of_timing_serving_exclusions(
            vault, repository, cold_followup_kinds=COLD_FOLLOWUP_TASK_KINDS,
            reveal_window=COLD_RETRIEVAL_DELAY, clock=clock or SystemClock(),
        ).out_of_timing_item_ids
        unevidenced_return_item_ids = answered_unscheduled - out_of_timing
        if due:
            excluded_item_ids = set(excluded_item_ids) | out_of_timing
    candidates: dict[str, list[str]] = {}
    # Why each other item of a due LO is not a check candidate, in the order the rules are asked: an LO whose check
    # never comes is otherwise unexplained.
    check_exclusions: dict[str, list[str]] = {}
    for item in vault.practice_items.values():
        if item.learning_object_id not in due:
            continue
        item_state = item_states.get(item.id)
        if item.status != "active":
            reason = "retired"
        elif item_state is not None and not item_state.active:
            reason = "inactive_state"
        elif item.id in excluded_item_ids:
            reason = "routine_exclusion" if item.id in routine_excluded_item_ids else "out_of_timing"
        elif item.practice_mode in _CHECK_EXCLUDED_MODES:
            reason = "check_excluded_mode"
        elif unservable_reason(item) is not None:
            reason = "unservable_stimulus"
        elif vault.learning_object_for_item(item) is None:
            reason = "no_learning_object"
        elif not practice_item_servable(vault, item):
            reason = "lifecycle_put_away"
        else:
            candidates.setdefault(str(item.learning_object_id), []).append(item.id)
            continue
        check_exclusions.setdefault(reason, []).append(item.id)
    attempted = {item_id for item_id, item_state in item_states.items() if item_state.last_attempt_at is not None}
    return _PlacementServing(
        open_learning_object_ids=frozenset(state.open_by_lo),
        maintained_learning_object_ids=state.maintained_learning_object_ids,
        back_to_learning_learning_object_ids=state.back_to_learning_learning_object_ids,
        check_items=choose_check_items(predictor, candidates, attempted_item_ids=attempted),
        predictor=predictor,
        gap_check_learning_object_ids=frozenset(gap_due),
        advanced_learning_object_ids=state.advanced_learning_object_ids,
        committed_learning_object_ids=state.committed_learning_object_ids,
        unevidenced_return_item_ids=unevidenced_return_item_ids,
        check_exclusions={reason: tuple(ids) for reason, ids in check_exclusions.items()},
    )


def _order_new_material(
    vault: LoadedVault,
    queue: list[ScheduledItem],
    placement: _PlacementServing,
    taught_first_signals: tuple[set[str], set[str]],
) -> list[ScheduledItem]:
    """Reorder new-material items among the slots they already hold.

    Field §5.2: new material is ordered by prerequisites, then LOs the learner
    asked about or needed help on (taught first), then the active predictor's
    predicted success, easiest first. Every other item keeps its position, so
    the rest of the queue's composition is unchanged.
    """

    slots = [index for index, scheduled in enumerate(queue) if scheduled.components.get("new_material", 0.0) > 0]
    if not slots:
        return queue
    from learnloop.placement.state import order_new_material

    by_id = {queue[index].practice_item_id: queue[index] for index in slots}
    # ``taught_first_signals``: every LO's (``taught_first_by_predecessor``), filtered to the slots' LOs as the read
    # filtered them.
    slot_learning_objects = {queue[index].learning_object_id for index in slots}
    taught_first = {lo for lo in slot_learning_objects if lo in taught_first_signals[0]}
    predecessor_taught_first = {lo for lo in slot_learning_objects if lo in taught_first_signals[1]}
    ordered = order_new_material(
        vault,
        placement.predictor,
        [(queue[index].practice_item_id, queue[index].learning_object_id) for index in slots],
        taught_first=taught_first,
    )
    result = list(queue)
    for index, (item_id, components) in zip(slots, ordered, strict=True):
        scheduled = by_id[item_id]
        scheduled.components.update(components)
        if (scheduled.learning_object_id in predecessor_taught_first) != (components["taught_first"] > 0):
            # RW2d's receipt (spec §5.11): only workbench signals put this LO
            # first; the predecessor's derivation would have left it in place.
            # Absent wherever the two agree, so a build without such a
            # difference is the predecessor's exactly.
            scheduled.components["taught_first_predecessor"] = (
                1.0 if scheduled.learning_object_id in predecessor_taught_first else 0.0
            )
        if components["taught_first"] > 0:
            scheduled.plain_english.insert(0, "taught first: you asked about this topic or needed help on it")
        result[index] = scheduled
    return result


#: Policy name recorded on every persisted slate built by ``serve_due_queue``.
SELECTION_POLICY = "composed_offer_v2"

#: ``propensity_kind`` of every candidate on a composed-offer slate. The offer
#: is composed after the exploration draw and then chosen from by the learner,
#: so no selection propensity is recorded for it.
UNAVAILABLE_PROPENSITY_KIND = "unavailable_composed_offer"

#: Shape tag for ``decision_features`` rows of ``decision_type='selection'``.
#: Components, propensity, policy and collection version are not repeated in
#: the row: they live on the candidate and slate rows its ``decision_id``
#: (the scheduler candidate id) points at.
SELECTION_FEATURE_SCHEMA = "selection_features_v1"


def _selection_decision_features(
    vault: LoadedVault,
    item: PracticeItem,
    *,
    mastery_states: Mapping[str, MasteryState],
    facet_states_by_lo: Mapping[str, list[Any]],
    errors_by_lo: Mapping[str, list[ActiveErrorEvent]],
    quality_states: Mapping[str, PracticeItemQualityState],
    ability_by_lo: dict[str, dict[str, object]],
) -> dict[str, object] | None:
    """Compact, immutable features for one considered candidate.

    The rows are append-only and written for every candidate of every saved
    queue build, so they hold only what the selector consumes: the learner's
    ability vector for the item's learning object and the item's numeric and
    categorical demand. The scored item revision is referenced by the hash of
    its full serialized form; ``item_snapshot`` carries that serialization so
    the repository stores it once per distinct revision in
    ``practice_item_snapshots``.
    """

    learning_object = vault.learning_object_for_item(item)
    if learning_object is None:
        return None
    learning_object_id = learning_object.id
    ability = ability_by_lo.get(learning_object_id)
    if ability is None:
        ability = _selection_ability_features(
            vault,
            learning_object_id,
            mastery=mastery_states.get(learning_object_id),
            facet_states=facet_states_by_lo.get(learning_object_id, []),
            active_errors=errors_by_lo.get(learning_object_id, []),
        )
        ability_by_lo[learning_object_id] = ability
    demand = item_demand_vector(vault, item, learning_object, quality_states.get(item.id))
    snapshot_hash, item_json = _practice_item_snapshot(item)
    item_demand = {
        "practice_item_id": item.id,
        "content_hash": snapshot_hash,
        **demand.as_dict(),
    }
    return {
        "ability_vector": ability,
        "item_demand_vector": item_demand,
        "context": {
            "feature_schema": SELECTION_FEATURE_SCHEMA,
            # The ability vector's misconception posterior reads the diagnoser's
            # verdict where one is in force (the overlay); said, not silent.
            "error_events": "diagnosis_overlay",
        },
        "item_snapshot": {
            "content_hash": snapshot_hash,
            "practice_item_id": item.id,
            "item_json": item_json,
        },
    }


def _practice_item_snapshot(item: PracticeItem) -> tuple[str, str]:
    """Canonical JSON of the whole item and the SHA-256 of exactly that text.

    ``practice_item_hash`` covers only the grading-relevant fields, so two
    revisions that differ in a scored demand field (scaffold level, transfer
    distance, surface family) would share it. The snapshot key must change
    whenever anything the selector could have read changes.
    """

    item_json = json.dumps(
        item.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(item_json.encode("utf-8")).hexdigest(), item_json


def _selection_ability_features(
    vault: LoadedVault,
    learning_object_id: str,
    *,
    mastery: MasteryState | None,
    facet_states: list[Any],
    active_errors: list[ActiveErrorEvent],
) -> dict[str, object]:
    """The selector's ability vector plus the mastery summary behind it.

    ``LearnerAbilityVector`` squashes the mastery logit; the blueprint
    correctness projection also reads the raw logit and its evidence count, so
    both are kept to make the recorded features sufficient to recompute it.
    """

    ability = ability_vector(
        learning_object_id,
        mastery,
        facet_states,
        active_errors,
        facet_aliases=vault.facet_aliases,
    ).as_dict()
    ability["mastery"] = (
        {
            "logit_mean": mastery.logit_mean,
            "logit_variance": mastery.logit_variance,
            "evidence_count": mastery.evidence_count,
            "last_evidence_at": mastery.last_evidence_at,
        }
        if mastery is not None
        else None
    )
    return ability


#: Learner-facing reason per delayed follow-up lane. Keyed on the
#: ``followup_tasks.kind`` the repository now passes through as ``action_type``.
FOLLOWUP_REASONS: dict[str, str] = {
    "cold_retry": "unassisted cold retry",
    "certification_cold_probe": "held-out check on a certified skill",
}

#: Follow-up lanes that ride the ``intervention_followup`` priority component.
#: Anything outside this set is treated as a negative-surprise insertion, which
#: is also the ``action_type`` default when a task does not name one.
_INTERVENTION_FOLLOWUP_KINDS: frozenset[str] = frozenset(
    {"intervention_followup", "cold_retry", "certification_cold_probe"}
)

#: Task kinds created by explicit repair/diagnostic JOURNEYS, whose by-id
#: selections are honored even when they name a ``diagnostic_probe`` item the
#: learner has already administered. Today that is exactly the remediation
#: ``cold_retry`` lane: its cold item is chosen at prescription time as part of
#: the repair measurement pair, and refusing the injection would strand the
#: episode in ``cold_scheduled`` forever. (In practice the remediation ranker
#: never picks an administered diagnostic item — attempt recording deactivates
#: it and ``_rank_items`` skips inactive state — so the allowlist protects
#: explicit-journey injections, not staleness.) Probe-episode serving does not
#: ride ``followup_tasks`` at all (it commits presentations), so no episode
#: kind appears here. Every OTHER kind — ``certification_cold_probe``,
#: ``intervention_followup``, ``negative_surprise_followup`` — is a generic
#: selection and must not resurrect a burned single-use surface: selection
#: time refuses to pick one (followups / certification_cold_probe), and the
#: serving door below refuses a stale task that still names one.
REPAIR_JOURNEY_TASK_KINDS: frozenset[str] = frozenset({"cold_retry"})


def _cold_task_reveals(
    repository: Repository,
    *,
    item_id: str,
    learning_object_id: str | None,
    since: str,
    now_iso: str,
    submission_id: str | None = None,
    learner_answer_md: str | None = None,
) -> list[tuple[dict[str, Any], str]]:
    """The reveals that hold a cold task back now, each with the first moment it
    no longer holds it (ledger format), oldest first.

    Every reveal kind except the routine displays: one on the task's item or
    learning object after the task was created, counting for the lane's own
    retrieval delay (the reveals before it were visible to the scheduling
    decision). A routine full-answer display counts by its coverage, the one
    definition the submit path reads too (``learnloop.reveal_coverage``, UX
    Phase 4 round 4): whenever it was stamped, until its coverage ends, and
    also when stamped after now (the clock went back). So the queue never
    serves a cold task whose submission auto-prime would refuse ("a cold retry
    must be unassisted and unprimed"). ``submission_id`` and
    ``learner_answer_md`` name the draft a serve would submit
    (``reveal_ledger.session_frozen_self_grade``): its own disclosure holds
    nothing, as at submit (``serve_eligibility.attributable_disclosure_ids``).
    """

    from learnloop import serve_eligibility
    from learnloop.diagnosis.remediation import COLD_RETRIEVAL_DELAY
    from learnloop.reveal_coverage import is_routine_display, routine_released_at, routine_row_covers

    def release(row: Mapping[str, Any]) -> str | None:
        """When ``row`` stops holding the task, or None when it never held it now."""

        created_at = str(row.get("created_at") or "")
        if is_routine_display(row.get("source_kind"), row.get("basis")):
            released = routine_released_at(created_at)
            return released if released is not None and routine_row_covers(created_at, now_iso) else None
        if (since and created_at <= since) or created_at > now_iso:
            return None
        stamped = parse_utc(created_at)
        if stamped is None:
            return None
        return (stamped.astimezone(UTC) + COLD_RETRIEVAL_DELAY).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    shown = serve_eligibility.read_answer_shown(
        repository, practice_item_id=item_id or None, learning_object_id=learning_object_id,
        rule=lambda row: release(row) is not None,
    )
    exempt = serve_eligibility.attributable_disclosure_ids(
        shown.rows, practice_item_id=item_id, submission_id=submission_id, learner_answer_md=learner_answer_md,
    )
    held = [(row, str(release(row))) for row in shown.rows if str(row.get("id") or "") not in exempt]
    return sorted(held, key=lambda pair: (str(pair[0].get("created_at") or ""), str(pair[0].get("id") or "")))


def cold_check_decision(
    vault: LoadedVault,
    repository: Repository,
    practice_item_id: str,
    *,
    clock: Clock | None = None,
    now_iso: str | None = None,
    learning_object_id: str | None = None,
    session_id: str | None = None,
):
    """The one eligibility decision for serving the item's cold check now
    (``serve_eligibility.decide(..., COLD_CHECK)``): serve it, serve the item
    as ordinary practice (re-timing the due cold task), or defer it until a
    time-bounded hold lifts. Every cold-check serve path asks this.

    ``session_id`` is the serving session: the draft it would submit, when a
    plain self-grade froze it (``reveal_ledger.session_frozen_self_grade``),
    is read as submit reads it, its own key display exempt. Without a session
    the serve opens a new draft, which submit would judge by that display."""

    from learnloop import serve_eligibility
    from learnloop.attempts.reveal_ledger import session_frozen_self_grade

    item = vault.practice_items.get(practice_item_id)
    lo = (str(getattr(item, "learning_object_id", "") or "") or None) if item is not None else learning_object_id
    submission_id, learner_answer_md = session_frozen_self_grade(repository, session_id, practice_item_id)
    inputs = serve_eligibility.gather(
        repository, practice_item_id=practice_item_id, learning_object_id=lo, at=now_iso or utc_now_iso(clock),
        submission_id=submission_id, learner_answer_md=learner_answer_md,
    )
    return serve_eligibility.decide(inputs, serve_eligibility.COLD_CHECK)


def apply_eligibility_writes(
    vault: LoadedVault,
    repository: Repository,
    decision: Any,
    *,
    clock: Clock | None = None,
) -> None:
    """Act on a cold-check decision's writes (the one eligibility decision's
    imperative shell): its re-times (monotone pushes of a time-bounded hold)
    and its withdrawals (a check the item can no longer take cold ends now,
    with its typed disposition: ``remediation.withdraw_cold_measurement``)."""

    from learnloop import serve_eligibility
    from learnloop.diagnosis.remediation import withdraw_cold_measurement

    serve_eligibility.retime(repository, decision, clock=clock)
    for task_id, reason in decision.withdrawals:
        withdraw_cold_measurement(
            vault, repository, task_id, reason=reason, reveal_event_ids=decision.reveal_event_ids,
            decision=decision.record(), clock=clock,
        )


def _defer_revealed_cold_followups(
    vault: LoadedVault,
    repository: Repository,
    pending_followups: list[dict[str, str]],
    *,
    clock: Clock | None = None,
    persist: bool = True,
    session_id: str | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """The queue's cold lane: hold back, or withdraw, due cold tasks that
    cannot be served as cold checks now (for the session's own draft, as
    :func:`cold_check_decision` reads it).

    It asks the one eligibility decision (``serve_eligibility``) per item, so
    the lane never serves a cold check submit would refuse:

    * ``defer_until``: a time-bounded hold (a non-routine reveal on the item or
      its learning object since the task was created, for the lane's delay; a
      routine display's coverage): the task is withheld and its push persisted,
      exactly as the lane always deferred;
    * ``serve_as_ordinary``: the item can never give the task a cold reading
      (submit primes it with no lapse, or it was attempted since the task was
      set): the task is withdrawn with its typed disposition and the item stays
      in the queue as ordinary practice, labelled (Codex review F2, F3).

    The writes are persisted only on a serving build (:func:`serve_due_queue`);
    a read build (:func:`read_due_queue`) still withholds the
    task and recomputes the same decision next time. ``expires_at`` is never
    extended. Non-cold lanes are untouched.
    """

    from learnloop import serve_eligibility

    if not pending_followups:
        return pending_followups, []

    from learnloop.attempts.attempts import COLD_FOLLOWUP_TASK_KINDS

    # Second-resolution, exactly like every other timestamp the lane writes
    # (`clock.utc_now_iso`): these strings are compared against stored ones.
    now_iso = utc_now_iso(clock)
    kept: list[dict[str, str]] = []
    deferrals: list[dict[str, Any]] = []
    decisions: dict[str, Any] = {}
    applied: set[str] = set()
    for pending in pending_followups:
        task_id = pending.get("followup_task_id")
        if not task_id or pending.get("action_type") not in COLD_FOLLOWUP_TASK_KINDS:
            kept.append(pending)
            continue
        task = repository.followup_task(str(task_id))
        if task is None:
            kept.append(pending)
            continue
        item_id = str(task.get("selected_item_id") or "")
        # The one eligibility decision (``serve_eligibility``), per item: the
        # scheduler's deferral scope (the item or its learning object, since
        # the task was created, for the lane's delay), routine-display
        # coverage, AND submit's own verdict, so the lane never serves a cold
        # check submit would refuse.
        try:
            decision = decisions.get(item_id)
            if decision is None:
                decision = decisions[item_id] = cold_check_decision(
                    vault, repository, item_id, now_iso=now_iso,
                    learning_object_id=str(task.get("learning_object_id") or "") or None, session_id=session_id,
                )
        except Exception:  # pragma: no cover - a ledger read must not break the queue
            kept.append(pending)
            continue
        if persist and decision.writes and item_id not in applied:
            applied.add(item_id)
            apply_eligibility_writes(vault, repository, decision, clock=clock)
        withdrawn = dict(decision.withdrawals)
        if str(task_id) not in withdrawn and (
            decision.verdict == serve_eligibility.SERVE or str(task_id) not in decision.task_ids
        ):
            kept.append(pending)
            continue
        retimes = dict(decision.retimes)
        deferred_to = None if str(task_id) in withdrawn else (retimes.get(str(task_id)) or decision.until or now_iso)
        selected_item = vault.practice_items.get(item_id) if item_id else None
        reveals = [
            row
            for row in repository.reveal_events_for_target(
                practice_item_id=item_id or None,
                learning_object_id=(
                    str(getattr(selected_item, "learning_object_id", "") or "") or None
                    if selected_item is not None
                    else (str(task.get("learning_object_id") or "") or None)
                ),
            )
            if str(row.get("id")) in decision.reveal_event_ids
        ]
        expires_at = str(task.get("expires_at") or "")
        withdrawal = withdrawn.get(str(task_id))
        deferral = {
            "followup_task_id": str(task_id),
            "practice_item_id": item_id or None,
            "kind": str(task.get("kind") or ""),
            "remediation_episode_id": (
                str(task.get("remediation_episode_id") or "") or None
            ),
            "reveal_event_ids": list(decision.reveal_event_ids),
            "reveal_amount": sum(float(row.get("amount") or 0.0) for row in reveals),
            "last_reveal_at": max((str(row.get("created_at") or "") for row in reveals), default=None),
            "deferred_to": deferred_to,
            "expires_at": expires_at or None,
            # No expiry extension: past this point the deferral simply outlives
            # the task and the expiry sweep records the censoring.
            "beyond_expiry": bool(expires_at and deferred_to and deferred_to > expires_at),
            "delay_seconds": serve_eligibility.COLD_RETRIEVAL_DELAY.total_seconds(),
            "reason": withdrawal or decision.reason,
            "served_as_practice": withdrawal is not None,
            "withdrawn": withdrawal is not None,
        }
        # A session build also writes the slate annotation below; the log line
        # is what a CLI or session-less build leaves behind, so the deferral is
        # never invisible on any path.
        serve_eligibility.log_decision(decision, path="queue_cold_lane")
        logger.info(
            "cold %s task %s %s: %d reveal(s) (%s)",
            deferral["kind"],
            task_id,
            "withdrawn, its item served as practice" if withdrawal else f"deferred to {deferred_to}",
            len(decision.reveal_event_ids),
            deferral["reason"],
        )
        deferrals.append(deferral)
        if withdrawal is not None and not any(
            entry.get("practice_item_id") == item_id and entry.get("action_type") == ANSWER_SHOWN_PRACTICE
            for entry in kept
        ):
            # The item can no longer be the cold check: it stays in the queue as
            # ordinary practice, labelled; the check itself was withdrawn.
            kept.append({
                "practice_item_id": item_id,
                "action_type": ANSWER_SHOWN_PRACTICE,
                "followup_task_id": str(task_id),
                "practice_reason": decision.message or "",
            })
    return kept, deferrals


#: The pending entry a cold task leaves when its item is served as practice
#: instead (``serve_eligibility.SERVE_AS_ORDINARY``, the check withdrawn): no
#: follow-up lane.
ANSWER_SHOWN_PRACTICE = "answer_shown_practice"


#: When a routine-display hold's release cannot be read (an unreadable
#: stamp): held, and never lifting on its own clock (fail closed).
COLD_CHECK_HOLD_UNKNOWN_RELEASE = "9999-12-31T23:59:59Z"


def cold_check_hold_until(
    vault: LoadedVault,
    repository: Repository,
    practice_item_id: str,
    *,
    clock: Clock | None = None,
    persist: bool = True,
    session_id: str | None = None,
) -> str | None:
    """When a cold check's hold lifts (ledger format), or None when it is not
    held: the one eligibility decision's ``defer_until``
    (``serve_eligibility``). Every hold is time-bounded (round-6 ruling 2):
    routine-display coverage (D + G), a reveal since the task was created
    (one cold delay), or a submit priming that only routine displays cause.
    Every open, unexpired cold task on the item that falls due within the hold
    is judged, so a task for later never masks one due now (round 6, E); the
    held ones are deferred, persisted when ``persist``. An unreadable stamp
    holds, with :data:`COLD_CHECK_HOLD_UNKNOWN_RELEASE` and nothing persisted.

    A cold check the item can no longer take cold (submit primes it with no
    lapse, or it was practised since the check was set) is not held: it is
    withdrawn (persisted when ``persist``) and the item served as ordinary
    practice, so this returns None."""

    from learnloop import serve_eligibility

    decision = cold_check_serve_decision(vault, repository, practice_item_id, clock=clock, persist=persist,
                                         session_id=session_id)
    if decision.verdict != serve_eligibility.DEFER_UNTIL:
        return None
    return decision.until or COLD_CHECK_HOLD_UNKNOWN_RELEASE


def cold_check_serve_hold(
    vault: LoadedVault,
    repository: Repository,
    practice_item_id: str,
    *,
    clock: Clock | None = None,
    persist: bool = True,
    session_id: str | None = None,
) -> str | None:
    """Revalidate a cold check at the moment it would be served (UX Phase 4,
    rounds 5 to 7; one eligibility decision): the reason it cannot be served
    AS the cold check now and must wait (the decision's reason code), or None
    when it is served, as the cold check or as practice with its check
    withdrawn (:func:`cold_check_serve_decision` says which). Every path that
    serves an item it chose earlier (a daily-plan block, a learner's pick, a
    session serve, the TUI's open) calls it."""

    from learnloop import serve_eligibility

    decision = cold_check_serve_decision(vault, repository, practice_item_id, clock=clock, persist=persist,
                                         session_id=session_id)
    return decision.reason if decision.verdict == serve_eligibility.DEFER_UNTIL else None


def cold_check_serve_decision(
    vault: LoadedVault,
    repository: Repository,
    practice_item_id: str,
    *,
    clock: Clock | None = None,
    persist: bool = True,
    session_id: str | None = None,
):
    """:func:`cold_check_decision` at a serve in ``session_id`` (its draft
    read as submit reads it), with its writes applied (persisted when
    ``persist``: :func:`apply_eligibility_writes`) and its record logged."""

    from learnloop import serve_eligibility

    decision = cold_check_decision(vault, repository, practice_item_id, clock=clock, session_id=session_id)
    if persist and decision.writes:
        apply_eligibility_writes(vault, repository, decision, clock=clock)
    if persist and (decision.verdict != serve_eligibility.SERVE or decision.writes):
        # Logged where it acts; a read (the plan's pool, ``persist=False``) is silent.
        serve_eligibility.log_decision(decision, path="cold_check_serve")
    return decision


def deferred_cold_followups(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None = None,
    session_id: str | None = None,
) -> list[dict[str, Any]]:
    """Live cold tasks currently held back because their answer was shown.

    Purely a READ. ``_defer_revealed_cold_followups`` decides and persists the
    push, but it only ever sees a task on the build that defers it: afterwards
    ``not_before`` sits in the future, ``due_followup_tasks`` filters the row
    out, and the deferral becomes invisible to every surface. That silence is
    the problem this exists to fix — a queue that quietly withholds a scheduled
    measurement and says nothing is indistinguishable from one that lost it.

    A future ``not_before`` alone is not evidence of a deferral (every cold task
    spends its first day that way), so the reveal ledger is re-consulted for the
    same window the deferral used, for ``session_id``'s own draft as the
    deferral reads it (:func:`cold_check_decision`). Nothing is written and
    nothing is decided here; a task whose push has elapsed simply does not
    appear.
    """

    from learnloop.attempts.attempts import COLD_FOLLOWUP_TASK_KINDS
    from learnloop.attempts.reveal_ledger import session_frozen_self_grade

    now_iso = utc_now_iso(clock)
    deferred: list[dict[str, Any]] = []
    for kind in sorted(COLD_FOLLOWUP_TASK_KINDS):
        try:
            tasks = repository.open_followup_tasks_of_kind(kind)
        except Exception:  # pragma: no cover - a queue read must not break here
            continue
        for task in tasks:
            not_before = str(task.get("not_before") or "")
            if not not_before or not_before <= now_iso:
                continue
            item_id = str(task.get("selected_item_id") or "")
            selected_item = vault.practice_items.get(item_id) if item_id else None
            learning_object_id = (
                str(getattr(selected_item, "learning_object_id", "") or "") or None
                if selected_item is not None
                else (str(task.get("learning_object_id") or "") or None)
            )
            try:
                submission_id, learner_answer_md = session_frozen_self_grade(repository, session_id, item_id)
                reveals = [
                    row
                    for row, _until in _cold_task_reveals(
                        repository,
                        item_id=item_id,
                        learning_object_id=learning_object_id,
                        since=str(task.get("created_at") or ""),
                        now_iso=now_iso,
                        submission_id=submission_id,
                        learner_answer_md=learner_answer_md,
                    )
                ]
            except Exception:  # pragma: no cover - ledger read is advisory here
                continue
            if not reveals:
                # Ordinary cold-retrieval wait, not a deferral. Saying "held
                # back" about it would invent a reason that never happened.
                continue
            deferred.append(
                {
                    "followup_task_id": str(task.get("id") or ""),
                    "kind": kind,
                    "practice_item_id": item_id or None,
                    "learning_object_id": learning_object_id,
                    "deferred_to": not_before,
                    "last_reveal_at": max(
                        str(row.get("created_at") or "") for row in reveals
                    ),
                }
            )
    deferred.sort(key=lambda row: (row["deferred_to"], row["followup_task_id"]))
    return deferred


#: Plain-English reason on the annotation row a deferred cold task leaves in the
#: slate. Same "no silent caps" contract as the reserved-probe exclusions: an
#: item withheld from the queue says why, in the log the queue already writes.
_COLD_DEFERRAL_REASON = "cold check held back: its answer was shown since it was scheduled"
#: The same, when the item is served as practice instead and its check
#: withdrawn (one eligibility decision: the item can no longer be taken cold).
_COLD_PRACTICE_REASON = "practice, not a check: this question can no longer be a fresh check"


def _merge_cold_deferral_explanations(
    vault: LoadedVault,
    explanations: list[dict[str, Any]],
    deferrals: list[dict[str, Any]],
    readiness_factor: float | None,
) -> list[dict[str, Any]]:
    """Mark every deferred cold task in the slate, exactly once per item."""

    if not deferrals:
        return explanations
    by_item = {
        str(deferral.get("practice_item_id") or ""): deferral
        for deferral in deferrals
        if deferral.get("practice_item_id")
    }
    merged = list(explanations)
    for row in merged:
        deferral = by_item.pop(str(row.get("practice_item_id") or ""), None)
        if deferral is None:
            continue
        row["components"] = dict(row.get("components") or {}) | _deferral_components(
            deferral
        )
        reasons = list((row.get("plain_english") or {}).get("reasons") or [])
        row["plain_english"] = {
            "reasons": [*_deferral_reasons(deferral), *reasons]
        }
    for item_id, deferral in by_item.items():
        item = vault.practice_items.get(item_id)
        if item is None:
            continue
        learning_object = vault.learning_object_for_item(item)
        if learning_object is None:
            continue
        merged.append(
            _explanation_payload(
                ScheduledItem(
                    practice_item_id=item.id,
                    learning_object_id=learning_object.id,
                    priority=0.0,
                    components=_deferral_components(deferral),
                    readiness_factor=readiness_factor,
                    selected_mode=item.practice_mode,
                    plain_english=_deferral_reasons(deferral),
                    reward_debug=None,
                    followup_kind=str(deferral.get("kind") or "") or None,
                ),
                selected=False,
                selection_propensity=None,
            )
        )
    return merged


def _deferral_components(deferral: Mapping[str, Any]) -> dict[str, float]:
    return {
        "cold_followup_deferred_reveal": 1.0,
        "cold_followup_reveal_amount": float(deferral.get("reveal_amount") or 0.0),
    }


def _deferral_reasons(deferral: Mapping[str, Any]) -> list[str]:
    if deferral.get("withdrawn"):
        return [_COLD_PRACTICE_REASON, "its check no longer counts and was withdrawn"]
    return [_COLD_DEFERRAL_REASON, f"deferred until {deferral.get('deferred_to')}"]


def _bare_scheduled(vault: LoadedVault, practice_item: Any, readiness_factor: float | None) -> ScheduledItem | None:
    """A queue row for an item the ranked queue did not hold (a follow-up's item)."""

    learning_object = vault.learning_object_for_item(practice_item) if practice_item is not None else None
    if practice_item is None or learning_object is None:
        return None
    return ScheduledItem(
        practice_item_id=practice_item.id,
        learning_object_id=learning_object.id,
        priority=0.0,
        components={
            "forgetting_risk": 0.0,
            "goal_frontier": 0.0,
            "recent_error": 0.0,
            "probe_eig": 0.0,
        },
        readiness_factor=readiness_factor,
        selected_mode=practice_item.practice_mode,
        plain_english=[],
        reward_debug=None,
    )


def followup_head_item(vault: LoadedVault, item: PracticeItem, *, priority: float) -> ScheduledItem | None:
    """FG1 §5.1: a generated probe at the queue's head; its workflow's door still decides the serve."""

    bare = _bare_scheduled(vault, item, None)
    if bare is None:
        return None
    return replace(bare, priority=priority, followup_kind="intervention_followup",
                   components={**bare.components, "intervention_followup": 1.0},
                   plain_english=["a new question from your last answer"])


def _insert_pending_followups(
    vault: LoadedVault,
    queue: list[ScheduledItem],
    pending_followups: list[dict[str, str]],
    readiness_factor: float | None,
    *,
    item_states: dict[str, PracticeItemState] | None = None,
    generated_probes: frozenset[str] = frozenset(),
) -> list[ScheduledItem]:
    if not pending_followups:
        return queue

    max_priority = max((item.priority for item in queue), default=0.0)
    by_id = {item.practice_item_id: item for item in queue}
    followups: list[ScheduledItem] = []
    inserted_ids: set[str] = set()
    for index, pending in enumerate(pending_followups):
        practice_item_id = pending["practice_item_id"]
        if practice_item_id in inserted_ids:
            continue
        # Meas §3.A2/§3.A3, second door. `serve_due_queue`'s loop refuses an item
        # whose stimulus the practice surface cannot render, and this function
        # then RESURRECTS it: a follow-up task naming that id rebuilds a
        # `ScheduledItem` from the vault and pushes it above every ordinary pick.
        # So the cold retry of a repair, or the held-out check on a certified
        # skill, could serve the exact instrument the queue had just excluded --
        # and at maximum priority. Checked here rather than only in the
        # reconstruct branch below so a future refactor that widens `by_id`
        # cannot reopen it.
        candidate_item = vault.practice_items.get(practice_item_id)
        # The main queue loop rejects retired items, but this second door can
        # reconstruct one by id after that loop. Retirement is terminal even
        # when a stale delayed task still names the card.
        if candidate_item is None or candidate_item.status != "active":
            continue
        # Same lifecycle rule as the main loop: a stale task naming a card of a
        # dormant/resolved LO (or a switched-off adopted card) must not bring it
        # back at maximum priority.
        if not practice_item_servable(vault, candidate_item):
            continue
        if candidate_item is not None and unservable_reason(candidate_item) is not None:
            continue
        action_type = pending.get("action_type") or "negative_surprise_followup"
        if action_type == ANSWER_SHOWN_PRACTICE:
            # One eligibility decision: the item's cold check cannot be taken
            # now (submit would prime it), so the item is ordinary practice,
            # labelled; the cold task was re-timed. Same doors as above.
            practice = by_id.get(practice_item_id) or _bare_scheduled(vault, candidate_item, readiness_factor)
            if practice is None:
                continue
            reason = pending.get("practice_reason") or "practice: its answer was shown, so its check comes later"
            followups.append(
                replace(
                    practice,
                    priority=max_priority + len(pending_followups) - index,
                    plain_english=[reason] + [existing for existing in practice.plain_english if existing != reason],
                    followup_kind=None,
                )
            )
            inserted_ids.add(practice_item_id)
            continue
        # Single-use diagnostic surfaces stay single-use through this door too:
        # a stale GENERIC delayed task naming an ALREADY-ADMINISTERED
        # diagnostic_probe item must not resurrect the burned surface. A fresh
        # (never-attempted) diagnostic surface remains injectable by id — that
        # is a legitimate diagnostic serving path — and an explicit
        # repair-journey kind (REPAIR_JOURNEY_TASK_KINDS) keeps its selection
        # even post-administration, consistent with the selection-time rule.
        if practice_item_id in generated_probes:
            # FG1 §4.2: the identity overrides even a repair journey's by-id selection.
            continue
        if (
            candidate_item.practice_mode == "diagnostic_probe"
            and action_type not in REPAIR_JOURNEY_TASK_KINDS
            and item_states is not None
        ):
            candidate_state = item_states.get(practice_item_id)
            if candidate_state is not None and candidate_state.last_attempt_at is not None:
                continue
        scheduled = by_id.get(practice_item_id)
        if scheduled is None:
            practice_item = candidate_item
            learning_object = vault.learning_object_for_item(practice_item) if practice_item is not None else None
            if practice_item is None or learning_object is None:
                continue
            scheduled = ScheduledItem(
                practice_item_id=practice_item.id,
                learning_object_id=learning_object.id,
                priority=0.0,
                components={
                    "forgetting_risk": 0.0,
                    "goal_frontier": 0.0,
                    "recent_error": 0.0,
                    "probe_eig": 0.0,
                },
                readiness_factor=readiness_factor,
                selected_mode=practice_item.practice_mode,
                plain_english=[],
                reward_debug=None,
            )
        components = dict(scheduled.components)
        is_intervention = action_type in _INTERVENTION_FOLLOWUP_KINDS
        component = "intervention_followup" if is_intervention else "negative_surprise_followup"
        # The lane survives on the item itself, not only in the prose below.
        # An unrecognised action_type lands on the negative-surprise component,
        # so it reports that lane rather than inventing a kind no surface knows.
        followup_kind = action_type if is_intervention else "negative_surprise_followup"
        # Measurement §5.7's probe is a retention/validity check, not a repair
        # retry, and the learner-facing reason says so: it is the one item in the
        # queue whose purpose is to test something the system already claimed.
        reason = FOLLOWUP_REASONS.get(action_type, "intervention follow-up")
        components[component] = 1.0
        reasons = [reason] + [existing for existing in scheduled.plain_english if existing != reason]
        followups.append(
            replace(
                scheduled,
                priority=max_priority + len(pending_followups) - index,
                components=components,
                plain_english=reasons,
                followup_kind=followup_kind,
            )
        )
        inserted_ids.add(practice_item_id)

    if not followups:
        return queue
    return followups + [item for item in queue if item.practice_item_id not in inserted_ids]


# Floor keeping teach_back items schedulable at low priority (transfer
# escalation on solid items). A constant, not a config weight: the scheduler
# priority-weight sweep showed those knobs are decision-inert.
_TEACH_BACK_PRIORITY_FLOOR = 0.05
# Eligibility floor for learner-requested items (promotions, rung variants):
# just enough to survive the zero-priority filter; the requested reorder floor
# and the selection reward decide actual placement.
_REQUESTED_PRIORITY_FLOOR = 0.05


def _apply_contrast_pair_order(
    vault: LoadedVault,
    queue: list[ScheduledItem],
    session: SchedulerSession,
) -> tuple[list[ScheduledItem], list[Any]]:
    """Meas §3.A4: randomize which member of a contrast pair is served first.

    Returns the reordered queue and the decisions a serving build records
    (:func:`_record_contrast_pair_servings`, from :func:`_persist_offer`):
    empty without a session.

    "*Revert if:* within-pair outcome differences are dominated by order effects —
    check by randomizing which member is served first." The randomization has to
    happen HERE, because this is the only place the order exists: by the time the
    attempts are read back, the order they show is the order the learner chose to
    work in, which is a different quantity.

    Three properties, all of them load-bearing:

    * **Reorder only, and only within the pair.** The two members swap SLOTS, so
      every other item keeps its position and the selection reward's ordering
      survives. A control that reshuffled the queue would confound the nuisance
      parameter it exists to remove.
    * **Deterministic per session.** ``serve_due_queue`` is called repeatedly for
      one session and must produce the same slate; the draw is seeded on
      ``(session_id, pair_key)``, so it varies across sessions — where the
      balance accumulates — and never within one. A staged plan's pool
      (``session.contrast_order_seed == "pair"``) seeds it on the pair alone:
      one order per pair in every session, the balance accumulating across
      pairs (plan-determinism Codex review F1).
    * **Recorded, including the adjacency basis.** §3.A4 also forbids serving the
      two adjacent "unless the surfaces differ enough that the manipulation is
      not salient". Whether that held is a property of the realized queue, so it
      is observed and stored rather than assumed.

    A build with no session id is never recorded: there is nothing to key an
    idempotent serving record on, and a serving record that duplicated on every
    call would poison the balance audit the metric depends on. Its order: a
    per-session draw has no seed without a session, so the queue is left
    untouched (an ad-hoc build); the pair's own draw (``"pair"``) needs none
    and is applied, so a staged plan built with no session (Start's build,
    ``get_daily_plan`` with no session) orders a pair as every named session
    does (plan-determinism Codex re-review F1).

    PLACEMENT. This runs before the ``limit`` truncation and before the probe
    presentation pin, both deliberately. Ahead of the pin, because a committed
    probe presentation is a durable assignment and must keep the front of the
    queue whatever this does. Ahead of truncation, because the draw has to be
    independent of how many slots the session happens to have — a pair whose
    second member falls outside the limit is simply never *completed*, and
    ``contrast_pair_order_effect`` requires attempts on both members before it
    counts a pair at all.
    """

    from learnloop.diagnosis.contrast_pairs import (
        SEED_PER_PAIR,
        apply_serving_decisions,
        plan_contrast_pair_serving,
    )

    if not queue:
        return queue, []
    if session.session_id is None and session.contrast_order_seed != SEED_PER_PAIR:
        return queue, []
    ordered_ids = [item.practice_item_id for item in queue]
    decisions = plan_contrast_pair_serving(
        vault, ordered_ids, session_id=session.session_id, seed_scope=session.contrast_order_seed
    )
    if not decisions:
        return queue, []
    reordered_ids = apply_serving_decisions(ordered_ids, decisions)
    by_id = {item.practice_item_id: item for item in queue}
    # A staged plan built with no session takes the pair's order but has no
    # serving to record (the pair's draw depends only on its seed, never on the
    # order it is applied to).
    return [by_id[item_id] for item_id in reordered_ids], (list(decisions) if session.session_id is not None else [])


def _record_contrast_pair_servings(
    repository: Repository, decisions: list[Any], session: SchedulerSession, *, clock: Clock | None
) -> None:
    """The serving build's audit of the pairs' drawn order (Meas §3.A4)."""

    from learnloop.diagnosis.contrast_pairs import record_contrast_pair_servings

    try:
        record_contrast_pair_servings(
            repository, decisions, session_id=session.session_id, clock=clock
        )
    except Exception:  # pragma: no cover - defensive
        # The order still changes; only the audit is lost. Failing the whole queue
        # build over a measurement record would trade the learner's session for a
        # metric, which is the wrong direction on standing constraint 10.
        logging.getLogger(__name__).warning(
            "failed to record contrast pair servings for session %s",
            session.session_id,
            exc_info=True,
        )


def _rotate_same_day_frontier_repeats(
    queue: list[ScheduledItem],
    item_states: dict[str, PracticeItemState],
    now: datetime,
) -> list[ScheduledItem]:
    """Within goal-frontier queue slots, serve items not yet attempted today first.

    The at-risk treadmill: with no exposure term a failed frontier item stays
    argmax, so "practice at-risk facets" re-serves the same problem all day.
    Frontier items keep their queue slots as a group (non-frontier positions
    are untouched); within those slots, items attempted on the current UTC day
    sort after fresh ones, preserving reward order inside each half. If every
    frontier item was already attempted today the order is unchanged — the
    pool is genuinely exhausted and generation, not rotation, is the fix.
    """

    slots = [
        index
        for index, scheduled in enumerate(queue)
        if scheduled.components.get("goal_frontier", 0.0) > 0
    ]
    if len(slots) < 2:
        return queue
    today = now.strftime("%Y-%m-%d")

    def attempted_today(scheduled: ScheduledItem) -> int:
        state = item_states.get(scheduled.practice_item_id)
        last = state.last_attempt_at if state is not None else None
        return 1 if last is not None and last[:10] == today else 0

    rotated = sorted((queue[index] for index in slots), key=attempted_today)
    reordered = list(queue)
    for index, scheduled in zip(slots, rotated, strict=True):
        reordered[index] = scheduled
    return reordered


def _enforce_teach_back_session_cap(
    queue: list[ScheduledItem],
    cap: int,
    *,
    admitted: frozenset[str] | None = None,
    keep: frozenset[str] = frozenset(),
) -> list[ScheduledItem]:
    """Keep at most ``cap`` teach_back items per built queue (config
    ``teach_back.session_cap``), preserving order for everything else.

    ``keep`` (DL2 fix round 4, R2): a due "Check once"'s item, which always
    stays and counts toward neither the cap nor the value admission.

    ``admitted`` (mvp-0.21, ``voi_stopping``): the teach-backs whose value of
    information pays for their minutes, each valued conditionally on those
    admitted before it; exactly these stay, the first included (the count is
    neither a cap nor a floor). ``None`` is the count cap exactly.
    """

    capped: list[ScheduledItem] = []
    teach_back_count = 0
    for scheduled in queue:
        if scheduled.selected_mode == "teach_back" and scheduled.practice_item_id not in keep:
            if admitted is not None:
                if scheduled.practice_item_id not in admitted:
                    continue
            elif teach_back_count >= cap:
                continue
            teach_back_count += 1
        capped.append(scheduled)
    return capped


def _teach_back_value_admission(
    vault: LoadedVault,
    context: "voi.VoiContext",
    greedy_queue: list[ScheduledItem],
    config: LearnLoopConfig,
) -> tuple[frozenset[str] | None, list[dict[str, Any]]]:
    """mvp-0.21 (c): value every teach-back, greedily and conditionally.

    Returns ``(admitted, receipts)``: ``admitted`` is ``None`` (the count cap
    serves exactly) unless the teach-back site is on. A teach-back's
    information is its reward's ``probe_eig_total`` (the existing LO-mastery
    and facet-recall entropy reduction, familiarity-discounted), decomposed
    from the reward's own body so each next teach-back is valued given the
    belief the ones already admitted are expected to leave
    (``voi_stopping.greedy_information_admission``): two teach-backs that
    would tell LearnLoop the same thing are not both kept. No hypothesis set
    is locked for a teach-back, so no next-action decision is at stake and its
    robust EIG in minutes must exceed its minutes. One receipt per
    teach-back: the step that admitted it, or the stop that left it out.
    """

    if not voi.voi_stopping_active(config, voi.SITE_TEACH_BACK):
        return None, []
    teach_backs = [scheduled for scheduled in greedy_queue if scheduled.selected_mode == "teach_back"]
    if not teach_backs:
        return frozenset(), []
    entries = []
    for index, scheduled in enumerate(teach_backs):
        item = vault.practice_items.get(scheduled.practice_item_id)
        eig = float(scheduled.components.get("probe_eig_total", 0.0) or 0.0)
        entries.append(
            voi.InformationEntry(
                ref=scheduled.practice_item_id,
                learning_object_id=scheduled.learning_object_id,
                eig_nats=eig,
                minutes=context.item_minutes(item),
                predicted_correct=scheduled.components.get("predicted_correctness"),
                terms=voi.InformationTerms.from_reward_debug(
                    scheduled.learning_object_id,
                    scheduled.reward_debug,
                    total_nats=eig,
                    hypothesis_channel=scheduled.hypothesis_channel,
                ),
                detail={"greedy_rank": index},
            )
        )
    admission = voi.greedy_information_admission(
        context, voi.SITE_TEACH_BACK, entries, cap_value=int(config.teach_back.session_cap)
    )
    receipts = [
        receipt
        for receipt in (admission.receipt_for(scheduled.practice_item_id) for scheduled in teach_backs)
        if receipt is not None
    ]
    return frozenset(admission.admitted), receipts


def _load_episode_context(
    vault: LoadedVault,
    repository: Repository,
    episode,
    cache: dict[str, tuple[HypothesisSet, dict[str, float], float] | None],
) -> tuple[HypothesisSet, dict[str, float], float] | None:
    # The locked entry prior is conditioned on the episode's observed evidence
    # so probe-EIG is computed against the live posterior, not the entry prior.
    # One locked set per episode, so the episode id is a stable cache key.
    if episode.id not in cache:
        hypothesis_set = episode_hypothesis_set(repository, episode)
        posterior: EpisodePosterior | None = (
            episode_posterior(vault, repository, episode, hypothesis_set=hypothesis_set)
            if hypothesis_set is not None
            else None
        )
        if hypothesis_set is None or posterior is None:
            cache[episode.id] = None
        else:
            cache[episode.id] = (hypothesis_set, posterior.posterior, posterior.entropy)
    return cache[episode.id]


def _load_episode_eligible(
    vault: LoadedVault,
    repository: Repository,
    episode,
    context: tuple[HypothesisSet, dict[str, float], float],
    cache: dict[str, dict[str, EligibleInstrument]],
) -> dict[str, EligibleInstrument]:
    """The episode's eligible instruments (with §7.4 predictive components),
    computed once per episode per queue build and keyed by item id."""

    if episode.id not in cache:
        hypothesis_set, posterior, _entropy_before = context
        # The probe router's tag: a router-owned episode's next instrument is the router's decision, so its only
        # candidate is the item its standing pin names (none while it decides), eligible whatever its EIG.
        pinned = router_pinned_item(repository, episode)
        entries = eligible_instruments(
            vault, repository, episode, hypothesis_set=hypothesis_set, posterior=posterior, reserved_for=pinned
        )
        if pinned is not None or router_selected_episode(vault, repository, episode):
            entries = [entry for entry in entries if entry.item.id == pinned]
        cache[episode.id] = {entry.item.id: entry for entry in entries}
    return cache[episode.id]


def _record_probe_elicitation(
    repository: Repository,
    queue: list[ScheduledItem],
    probe_item_ids: dict[str, str],
    session: SchedulerSession,
    *,
    entropy_before: dict[str, float] | None = None,
    clock: Clock | None,
) -> None:
    probe_items = [item for item in queue if item.practice_item_id in probe_item_ids]
    if not probe_items:
        return
    selected = probe_items[0]
    repository.insert_elicitation_event(
        {
            "session_id": session.session_id,
            "selected_practice_item_id": selected.practice_item_id,
            "target_scope": {"learning_object_id": selected.learning_object_id},
            "policy": "probe_eig",
            "candidate_scores": {
                item.practice_item_id: item.components.get("probe_eig", 0.0) for item in probe_items
            },
            # §13.1: routine probe selections never log null entropy.
            "entropy_before": (entropy_before or {}).get(selected.practice_item_id),
            "expected_information_gain": selected.components.get("probe_eig", 0.0),
            "selected_reason": "highest probe expected information gain",
            "hypothesis_set_id": probe_item_ids[selected.practice_item_id],
            "trigger": "probe_phase_routine",
            "fallback_outcome": "existing_pi",
        },
        clock=clock,
    )


def explain_practice_item(vault: LoadedVault, repository: Repository, practice_item_id: str) -> ScheduledItem | None:
    queue = read_due_queue(vault, repository)
    for item in queue:
        if item.practice_item_id == practice_item_id:
            return item
    return None


def exclusion_now(vault: LoadedVault, repository: Repository, practice_item_id: str) -> str | None:
    """The rule that keeps ``practice_item_id`` off a slate built now, or None. A read: it persists nothing.

    The slate record names only a few ids per rule, so ``why item:<id>`` asks
    the build itself for an item it does not find there.
    """

    from learnloop.scheduling.slate_record import TEACH_BACK_SESSION_CAP, TEACH_BACK_VALUE, merged_exclusions

    trace = OfferTrace()
    read_due_queue(vault, repository, offer_trace=trace)
    exclusions = merged_exclusions(
        trace.exclusions,
        greedy_ids=trace.greedy_item_ids,
        considered_ids=[item.practice_item_id for item in trace.considered],
        teach_back_rule=TEACH_BACK_VALUE if trace.teach_back_exclusion_reason == TEACH_BACK_VALUE else TEACH_BACK_SESSION_CAP,
        cold_deferrals=trace.cold_deferrals,
    )
    return next((rule for rule, ids in sorted(exclusions.items()) if practice_item_id in ids), None)


def _practice_information(item, learning_object, mastery, config: LearnLoopConfig) -> float:
    """Display-only measurement value of one ordinary attempt (never selection).

    Fisher information of a Bernoulli observation under the mastery channel's
    2PL link — ``a²·p·(1−p)`` with ``p = sigmoid(a·(θ − b))`` at the learner's
    current mastery logit θ (claim-seeded states carry the claim; no state →
    θ=0) — scaled by the default attempt type's evidence mass so the number
    reflects what a normal independent attempt actually moves. Peaks when the
    item sits on the learner's boundary (p≈0.5); near-zero for items far above
    or below their level. Deliberately NOT a priority term: practice selection
    optimizes learning (desirable difficulty), probes optimize measurement.
    """

    from learnloop.attempt_types import DEFAULT_ATTEMPT_TYPE
    from learnloop.attempts.evidence import attempt_evidence_mass
    from learnloop.learner.mastery import resolve_item_irt_params

    a, b = resolve_item_irt_params(item, learning_object, config.mastery,
                                   algorithm_version=config.algorithms.algorithm_version)
    theta = mastery.logit_mean if mastery is not None else 0.0
    p = 1.0 / (1.0 + exp(-a * (theta - b)))
    mass = attempt_evidence_mass(DEFAULT_ATTEMPT_TYPE, config.evidence)
    return round(a * a * p * (1.0 - p) * mass, 3)


def _priority(components: dict[str, float], config: LearnLoopConfig) -> float:
    return (
        config.scheduler.forgetting_risk_weight * components["forgetting_risk"]
        + config.scheduler.goal_frontier_weight * components.get("goal_frontier", 0.0)
        + config.scheduler.recent_error_weight * components["recent_error"]
        + config.scheduler.probe_eig_weight * components["probe_eig"]
    )


def dominant_scheduler_reason(components: dict[str, float], config: LearnLoopConfig) -> str:
    """Stable learner-facing reason from the same weighted ranking terms."""

    if components.get("intervention_followup", 0.0) > 0:
        return "unassisted follow-up"
    if components.get("negative_surprise_followup", 0.0) > 0:
        return "recent surprising result"
    candidates = {
        "memory is due": config.scheduler.forgetting_risk_weight * components.get("forgetting_risk", 0.0),
        "active goal frontier": config.scheduler.goal_frontier_weight * components.get("goal_frontier", 0.0),
        "recent error": config.scheduler.recent_error_weight * components.get("recent_error", 0.0),
        "diagnostic information": config.scheduler.probe_eig_weight * components.get("probe_eig", 0.0),
        "boundary fit": components.get("boundary_target", 0.0),
    }
    reason, value = max(candidates.items(), key=lambda pair: (pair[1], pair[0]))
    return reason if value > 0 else "best available practice"


def _selection_propensities(
    queue: list[ScheduledItem],
    session: SchedulerSession,
    config: LearnLoopConfig,
) -> dict[str, float]:
    """``P(item is served as the top candidate | slate)`` under seeded exploration.

    Mirrors the gating of `_apply_seeded_exploration` exactly so the logged
    propensity is the true probability the (stochastic) selection policy serves each
    candidate. The seeded hash is the policy's *randomization source*, so the
    propensity is the design probability — ``1 - rate`` on the greedy best and
    ``rate`` split uniformly over the eligible near-tie alternatives — not the
    realized deterministic outcome. Logging the design probability (rather than a
    degenerate 1.0/0.0) is what makes IPS / doubly-robust off-policy estimation
    identifiable across the logged dataset.

    Scope is the selection-reward policy over its candidates; force-inserted pending
    follow-ups (a separate, triggered decision) are not in this map and are logged
    with a NULL propensity by the caller.
    """

    if not queue:
        return {}
    propensity = {item.practice_item_id: 0.0 for item in queue}
    best = queue[0]
    # One support for both functions, so the logged design probability and the
    # draw can never disagree about the gating (including the probe-tie gate).
    support = _exploration_support(queue, session, config)
    if support is None:
        propensity[best.practice_item_id] = 1.0
        return propensity
    rate, alternatives = support
    propensity[best.practice_item_id] = 1.0 - rate
    share = rate / len(alternatives)
    for item in alternatives:
        propensity[item.practice_item_id] = share
    return propensity


def _apply_seeded_exploration(
    queue: list[ScheduledItem],
    session: SchedulerSession,
    config: LearnLoopConfig,
    now: datetime,
) -> list[ScheduledItem]:
    support = _exploration_support(queue, session, config)
    if support is None:
        return queue
    rate, alternatives = support
    roll, choice = _exploration_draws(queue, session, now, alternatives)
    if roll >= rate:
        return queue
    index = int(choice * len(alternatives))
    selected = alternatives[min(index, len(alternatives) - 1)]
    return _explore_to_front(queue, selected, rate)


def _stable_fraction(label: str, session_id: str, now: datetime, candidate_ids: list[str]) -> float:
    seed = "|".join([label, session_id, now.date().isoformat(), *sorted(candidate_ids)])
    value = int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:8], "big")
    return value / float(2**64 - 1)


def _intent_for_item(item: PracticeItem, *, in_probe: bool, components: dict[str, float]) -> SchedulerIntent:
    if in_probe and components.get("probe_eig", 0.0) > 0:
        return SchedulerIntent.PROBE
    # Teach-back is elicitation, not retrieval practice: its reward is the
    # probe-EIG-style expected information gain over the item's facet pool
    # (existing PROBE machinery, no new priority weights).
    if item.practice_mode == "teach_back":
        return SchedulerIntent.PROBE
    if item.practice_mode == "diagnostic_probe":
        # Effectively dead in `serve_due_queue` since the freshness reserve:
        # diagnostic surfaces only reach intent scoring with probe_eig > 0
        # (caught by the PROBE branch above). Kept for defense in depth — a
        # diagnostic surface must never be scored as ordinary practice/repair
        # supply by a future caller.
        if components.get("recent_error", 0.0) > 0 and item.repair_targets:
            return SchedulerIntent.REPAIR
        return SchedulerIntent.PRACTICE
    if components.get("recent_error", 0.0) > 0 and item.repair_targets:
        return SchedulerIntent.REPAIR
    if (item.transfer_distance or 0.0) > 0.0:
        return SchedulerIntent.TRANSFER
    return SchedulerIntent.PRACTICE


def _readiness_factor(session: SchedulerSession, config: LearnLoopConfig) -> float | None:
    factors: list[float] = []
    if session.energy is not None:
        energy = session.energy.strip().lower()
        factors.append(
            {
                "low": 0.5,
                "medium": 0.75,
                "normal": 0.75,
                "high": 1.0,
            }.get(energy, 0.75)
        )
    if session.available_minutes is not None:
        short_minutes = max(1, config.scheduler.short_session_minutes)
        factors.append(max(0.0, min(1.0, session.available_minutes / short_minutes)))
    if not factors:
        return None
    return sum(factors) / len(factors)


def _session_context(
    session: SchedulerSession,
    *,
    short_session: bool,
    readiness_factor: float | None,
    shadow_intent: dict[str, object] | None = None,
) -> dict[str, object]:
    context: dict[str, object] = {
        "session_id": session.session_id,
        "available_minutes": session.available_minutes,
        "energy": session.energy,
        "short_session": short_session,
        "readiness_factor": readiness_factor,
    }
    if shadow_intent is not None:
        # §11.2 shadow log: intent + within-intent rankings, decision-inert.
        context["shadow_intent"] = shadow_intent
    return context


def _scheduler_config_snapshot(config: LearnLoopConfig) -> dict[str, object]:
    scheduler = config.scheduler
    return {
        "forgetting_risk_weight": scheduler.forgetting_risk_weight,
        "goal_frontier_weight": scheduler.goal_frontier_weight,
        "goal_quota_floor_min": scheduler.goal_quota_floor_min,
        "goal_quota_floor_max": scheduler.goal_quota_floor_max,
        "goal_quota_ramp_days": scheduler.goal_quota_ramp_days,
        "recent_error_weight": scheduler.recent_error_weight,
        "probe_eig_weight": scheduler.probe_eig_weight,
        "short_session_minutes": scheduler.short_session_minutes,
        "selection_exploration_rate": scheduler.selection_exploration_rate,
        "selection_exploration_reward_window": scheduler.selection_exploration_reward_window,
        "algorithm_version": config.algorithms.algorithm_version,
    }


def _forgetting_risk(
    state: PracticeItemState | None,
    now: datetime,
    weights: tuple[float, ...] = FSRS6_DEFAULT_WEIGHTS,
    *,
    effective_due: datetime | None = None,
) -> float:
    """``effective_due`` (DL2, §5.3) replaces ``due_at`` as the due gate when
    given; the retrievability is the item's own, as before."""

    if state is None or state.due_at is None:
        return 0.0
    due_at = effective_due if effective_due is not None else parse_utc(state.due_at)
    if due_at is None or due_at > now:
        return 0.0
    if state.stability is None:
        return 1.0
    last_attempt_at = parse_utc(state.last_attempt_at) or due_at
    elapsed_days = max(0.0, (now - last_attempt_at).total_seconds() / 86400)
    return 1 - retrievability(state.stability, elapsed_days, weights)


def _intent_serving(vault: LoadedVault, repository: Repository, now: datetime):
    """DL2's per-build intent view (``learnloop.scheduling.intent.serving``), or None."""

    from learnloop.scheduling.intent.serving import intent_serving

    return intent_serving(vault, repository, now=now)


@dataclass(frozen=True)
class _ReadFailed:
    """A read the gather made ahead of the admission's decisions that raised.

    The lazy build made some of these reads only for an item that reached them
    (an episode's instruments, say, only once one of its items passed the
    earlier gates). Raising at the gather would fail a build that never needed
    the value, so the error is kept and raised where the admission first asks
    for it (:func:`_gathered`), which is where the lazy build raised it."""

    error: Exception


def _attempted_read(read: Any, *args: Any) -> Any:
    try:
        return read(*args)
    except Exception as error:  # raised again by _gathered, where the admission needs the value
        return _ReadFailed(error)


def _gathered(value: Any) -> Any:
    if isinstance(value, _ReadFailed):
        raise value.error
    return value


@dataclass(frozen=True)
class AdmissionReads:
    """Everything one queue build's admission (:class:`_BuildAdmission`) reads, read before it decides.

    The first ten fields are the build's own reads, which it makes in a fixed
    order between its pre-ranking writes (placement's fast track, the cold
    lane's deferrals) because the reads after each write must see it. The rest
    the admission used to read on first use, and the gather
    (:func:`_gather_admission_reads`) now reads for everything that could need
    them: the in-progress, unblocked probe episodes an item could reach (keyed
    by episode id; the familiarity by episode and item id), what their value
    decisions read, and the device's refusal of every item. The value
    decisions themselves are computed where the admission consults them, from
    these fields alone. A gathered read that raised holds a :class:`_ReadFailed`.
    """

    exclusions: Any
    item_states: Mapping[str, PracticeItemState]
    placement_serving: Any
    open_episodes: Mapping[str, Any]
    probe_block_reason: str | None
    mastery_states: Mapping[str, MasteryState]
    frontier: Any
    errors_by_lo: Mapping[str, list[ActiveErrorEvent]]
    fsrs_weights: Any
    recent_attempts_by_lo: Mapping[str, list[dict[str, Any]]]
    #: DL2's intent view (None when intent changes nothing): the live view while the build splits its checks, then
    #: the view after the split (``IntentServing.frozen``), which reads nothing.
    intent_view: Any
    #: ``(attempted item ids, attempted surface groups)``; None when no episode can probe.
    administered_surfaces: Any
    #: ``(hypothesis set, posterior, entropy)`` or None, per probing episode.
    episode_contexts: Mapping[str, Any]
    #: The eligible instruments by item id, per probing episode with a context.
    episode_eligibles: Mapping[str, Any]
    #: What a probe value decision reads (latencies, triage routes, intervention durations, the measured
    #: unresolved cost), loaded for the gathered episodes; it reads no repository. None when no episode needs one.
    voi_context: Any
    #: The episode's qualifying observations, per probing episode with an instrument (value stopping on).
    qualifying_observations: Mapping[str, Any]
    #: The session's qualifying observations; None when no episode needs it.
    session_qualifying_observations: Any
    #: The episode's pinned channel (``load_pinned_channel``), per such episode with a calibration model hash.
    pinned_channels: Mapping[str, Any]
    #: ``familiarity_discount`` of each eligible instrument, by ``(episode id, item id)``.
    probe_familiarity: Mapping[tuple[str, str], Any]
    #: Whether the build's device refuses each item, by item id; None without a device filter.
    device_refusals: Mapping[str, Any] | None
    #: The probing episodes whose probe the router selected (``probe_authority``): at the probe router's tag no value
    #: decision admits or withholds their instruments; EIG still ranks them.
    router_owned_episodes: frozenset[str] = frozenset()
    #: The items the router's standing pins name in those episodes: admitted by the router's decision whatever their
    #: EIG, and served first.
    router_pinned_items: frozenset[str] = frozenset()


def _probing_episodes(open_episodes: Mapping[str, Any], probe_block_reason: str | None) -> list[Any]:
    """The episodes whose items the admission may value as probes (``_BuildAdmission.in_probe`` with a locked set)."""

    if probe_block_reason is not None:
        return []
    return [
        episode
        for episode in open_episodes.values()
        if episode.status == "in_progress" and episode.hypothesis_set_id is not None
    ]


def _prospective_familiarity(vault: LoadedVault, item: PracticeItem, recent: list[dict[str, Any]]) -> Any:
    """``probe_score``'s familiarity for a probe candidate, from the coverage a probe answer would have.

    ``recent``: the item's LO's recent attempts with the held mark, which
    ``familiarity_discount`` reads for each item; read here once per LO (every
    instrument of an episode is on its LO), so the gather adds no read per
    instrument."""

    config = vault.config
    rubric = vault.rubric_for_item(item)
    prospective_coverage = resolve_coverage(
        item,
        rubric,
        attempt_type="diagnostic_probe",
        hints_used=0,
        learner_answer_md="prospective_probe",
        evidence=vault.config.evidence,
    )
    return familiarity_discount_from_attempts(
        recent,
        item,
        covered_facets=prospective_coverage.covered_facets,
        config=config,
    )


def _recent_attempts_marked(vault: LoadedVault, repository: Repository, learning_object_id: str) -> list[dict[str, Any]]:
    """The rows ``familiarity_discount`` reads for an item of ``learning_object_id``."""

    from learnloop.held_grades import mark_held_attempts

    return mark_held_attempts(
        repository,
        repository.list_recent_attempts_by_learning_object(
            learning_object_id,
            limit=vault.config.recall_coverage.familiarity_recent_attempt_window,
        ),
    )


class _NoRepository:
    """The repository of the probe site's value context once the gather has loaded it: any read fails loudly
    instead of reaching the database from a decision the admission computes from gathered values."""

    def __getattr__(self, name: str) -> Any:
        raise RuntimeError(f"a probe value decision read the repository ({name}) after the admission's reads were gathered")


def _load_voi_reads(voi_context: Any, eligible: Mapping[str, Any], posterior: Mapping[str, float]) -> None:
    """Make every repository read ``voi.probe_episode_decision`` makes for this episode, through ``voi_context``'s
    own caches: the latencies (``item_minutes``), and for the posterior's labels with mass the triage routes
    (``label_actions``) and the routes' intervention durations and measured unresolved cost (``loss_table``),
    as ``value_candidates`` asks them."""

    first = next(iter(eligible.values()))
    voi_context.item_minutes(first.item)
    labels = sorted(label for label, value in posterior.items() if float(value) > 0)
    if not labels:
        return
    label_actions = voi_context.label_actions(labels)
    if label_actions:
        voi_context.loss_table(label_actions)


def _episode_probe_reads(
    vault: LoadedVault,
    repository: Repository,
    episodes: list[Any],
    *,
    session_id: str | None,
    voi_context: Any,
    voi_probe_active: bool,
) -> dict[str, Any]:
    """Each episode's context, instruments and instruments' familiarity, and what its value decision reads: every
    read the admission's probe score could make for it."""

    contexts: dict[str, Any] = {}
    eligibles: dict[str, Any] = {}
    familiarity: dict[tuple[str, str], Any] = {}
    qualifying: dict[str, Any] = {}
    channels: dict[str, Any] = {}
    session_qualifying: Any = None
    voi_loaded = False
    router_owned = frozenset(str(episode.id) for episode in episodes
                             if router_selected_episode(vault, repository, episode))
    pinned_items = frozenset(item for episode in episodes if str(episode.id) in router_owned
                             if (item := router_pinned_item(repository, episode)) is not None)
    for episode in episodes:
        context = _attempted_read(_load_episode_context, vault, repository, episode, contexts)
        contexts[episode.id] = context
        if context is None or isinstance(context, _ReadFailed):
            continue
        eligible = _attempted_read(_load_episode_eligible, vault, repository, episode, context, eligibles)
        eligibles[episode.id] = eligible
        if isinstance(eligible, _ReadFailed) or not eligible:
            continue
        if voi_probe_active and str(episode.id) not in router_owned:
            qualifying[episode.id] = _attempted_read(qualifying_observation_count, vault, repository, episode.id)
            if session_qualifying is None:
                session_qualifying = _attempted_read(session_qualifying_total, vault, repository, session_id)
            if getattr(episode, "calibration_model_hash", None) is not None:
                channels[episode.id] = _attempted_read(voi.read_pinned_channel, repository, episode)
            loaded = _attempted_read(_load_voi_reads, voi_context, eligible, context[1])
            if isinstance(loaded, _ReadFailed):
                # Kept per episode: its decision raises this where the admission computes it.
                channels[episode.id] = loaded
            voi_loaded = True
        recent_by_lo: dict[str, Any] = {}
        for item_id, entry in eligible.items():
            learning_object = vault.learning_object_for_item(entry.item)
            if learning_object is None:
                continue  # its item never reaches the probe score (the routine gate withholds it)
            if learning_object.id not in recent_by_lo:
                recent_by_lo[learning_object.id] = _attempted_read(
                    _recent_attempts_marked, vault, repository, learning_object.id
                )
            recent = recent_by_lo[learning_object.id]
            familiarity[(episode.id, item_id)] = (
                recent if isinstance(recent, _ReadFailed) else _attempted_read(
                    _prospective_familiarity, vault, entry.item, recent
                )
            )
    return {
        "episode_contexts": contexts,
        "episode_eligibles": eligibles,
        "probe_familiarity": familiarity,
        "voi_context": _decision_context(voi_context) if voi_loaded else None,
        "qualifying_observations": qualifying,
        "session_qualifying_observations": session_qualifying,
        "pinned_channels": channels,
        "router_owned_episodes": router_owned,
        "router_pinned_items": pinned_items,
    }


def _reachable_items(
    vault: LoadedVault,
    *,
    item_states: Mapping[str, PracticeItemState],
    exclusions: Any,
    intent_gate: Any,
    item_ids: Any = None,
) -> list[PracticeItem]:
    """The items that pass the routine gate (``routine_withhold_reason``) and ``intent_gate`` (intent's whole gate,
    ``IntentServing.withhold_reason``, or None), among ``item_ids`` (None: every item). The admission scores an
    item's probe, and ranks it, only past both gates."""

    items = (
        vault.practice_items.values()
        if item_ids is None
        else [vault.practice_items[item_id] for item_id in item_ids if item_id in vault.practice_items]
    )
    return [
        item
        for item in items
        if reachable_withhold_reason(vault, item, item_states.get(item.id), exclusions) is None
        and (intent_gate is None or intent_gate(item.id) is None)
    ]


def _reachable_episodes(vault: LoadedVault, episodes: list[Any], items: list[PracticeItem]) -> list[Any]:
    """The probing episodes with one of ``items`` on their LO: an episode none of them is on is never consulted."""

    if not episodes:
        return []
    reachable = {
        learning_object.id
        for item in items
        if (learning_object := vault.learning_object_for_item(item)) is not None
    }
    return [episode for episode in episodes if episode.learning_object_id in reachable]


def _check_split_candidates(intent_view: Any) -> list[str]:
    """The candidates the check split asks the build's admission about: every due, unanswered check's."""

    return [
        item_id
        for check in intent_view.raw_checks.values()
        if check.due and check.answered_by is None
        for item_id in check.candidates
    ]


def _decision_context(voi_context: Any) -> Any:
    """A copy of the build's value context after the gather loaded it, reading no repository."""

    context = copy.copy(voi_context)
    context.repository = _NoRepository()
    return context


def _gather_admission_reads(
    vault: LoadedVault,
    repository: Repository,
    *,
    session: SchedulerSession,
    exclusions: Any,
    item_states: Mapping[str, PracticeItemState],
    placement_serving: Any,
    open_episodes: Mapping[str, Any],
    probe_block_reason: str | None,
    mastery_states: Mapping[str, MasteryState],
    frontier: Any,
    errors_by_lo: Mapping[str, list[ActiveErrorEvent]],
    fsrs_weights: Any,
    recent_attempts_by_lo: Mapping[str, list[dict[str, Any]]],
    voi_context: Any,
    voi_probe_active: bool,
    device_filter: DeviceFilter | None,
    intent_view: Any,
    episodes: list[Any],
) -> AdmissionReads:
    """The build's admission reads: its own, already made, and the ones the admission used to make on first use.

    ``episodes``: the probing episodes to read now (the caller's choice: the
    ones the check split can consult, or with no intent view every reachable
    one); :func:`_after_check_split` adds the rest. Reads more than the lazy
    admission did: an episode an item reaches past the routine and intent
    gates though a later gate withholds it, and the device's refusal of items
    another gate withholds. Nothing between this and the candidate loop
    writes, so the values are the ones the lazy reads returned."""

    return AdmissionReads(
        exclusions=exclusions,
        item_states=item_states,
        placement_serving=placement_serving,
        open_episodes=open_episodes,
        probe_block_reason=probe_block_reason,
        mastery_states=mastery_states,
        frontier=frontier,
        errors_by_lo=errors_by_lo,
        fsrs_weights=fsrs_weights,
        recent_attempts_by_lo=recent_attempts_by_lo,
        intent_view=intent_view,
        administered_surfaces=(
            _attempted_read(administered_surface_exclusions, vault, repository) if episodes else None
        ),
        **_episode_probe_reads(
            vault,
            repository,
            episodes,
            session_id=session.session_id,
            voi_context=voi_context,
            voi_probe_active=voi_probe_active,
        ),
        device_refusals=(
            None
            if device_filter is None
            else {item.id: _attempted_read(device_filter.refuses, item) for item in vault.practice_items.values()}
        ),
    )


def _after_check_split(
    reads: AdmissionReads,
    vault: LoadedVault,
    repository: Repository,
    *,
    session: SchedulerSession,
    voi_context: Any,
    voi_probe_active: bool,
    intent_view: Any,
    reachable: list[PracticeItem],
) -> AdmissionReads:
    """The admission's reads once the check split is done: ``intent_view`` (the view after the split, or None), the
    episodes of ``reachable`` (the items past the routine gate and intent's whole gate) that the split did not
    read, and the teach-back site's latencies when a reachable teach-back can be valued; one value context, loaded,
    for both value sites."""

    episodes = [
        episode
        for episode in _reachable_episodes(
            vault, _probing_episodes(reads.open_episodes, reads.probe_block_reason), reachable
        )
        if episode.id not in reads.episode_contexts
    ]
    more = _episode_probe_reads(
        vault, repository, episodes, session_id=session.session_id, voi_context=voi_context,
        voi_probe_active=voi_probe_active,
    )
    # The teach-back site values with the latencies alone (an empty prior: no routes, durations or channel).
    teach_back = next(
        (item for item in reachable if item.practice_mode == "teach_back"), None
    ) if voi.voi_stopping_active(vault.config, voi.SITE_TEACH_BACK) else None
    if teach_back is not None:
        _attempted_read(voi_context.item_minutes, teach_back)
    loaded = reads.voi_context is not None or more["voi_context"] is not None or teach_back is not None
    session_qualifying = reads.session_qualifying_observations
    if session_qualifying is None:
        session_qualifying = more["session_qualifying_observations"]
    return replace(
        reads,
        intent_view=intent_view,
        administered_surfaces=(
            reads.administered_surfaces
            if reads.administered_surfaces is not None or not episodes
            else _attempted_read(administered_surface_exclusions, vault, repository)
        ),
        episode_contexts={**reads.episode_contexts, **more["episode_contexts"]},
        episode_eligibles={**reads.episode_eligibles, **more["episode_eligibles"]},
        probe_familiarity={**reads.probe_familiarity, **more["probe_familiarity"]},
        qualifying_observations={**reads.qualifying_observations, **more["qualifying_observations"]},
        session_qualifying_observations=session_qualifying,
        pinned_channels={**reads.pinned_channels, **more["pinned_channels"]},
        router_owned_episodes=reads.router_owned_episodes | more["router_owned_episodes"],
        router_pinned_items=reads.router_pinned_items | more["router_pinned_items"],
        voi_context=_decision_context(voi_context) if loaded else None,
    )


class _LazyAdmissionReads:
    """:class:`AdmissionReads` for an admission asked outside a queue build
    (:func:`check_admission`, :func:`pool_admission`): each field is read on
    first use, so a view that never meets a gate never pays for its reads. The
    probing episodes' reads are made together, for every probing episode, the
    first time one is needed."""

    device_refusals = None

    def __init__(
        self,
        vault: LoadedVault,
        repository: Repository,
        *,
        now: datetime,
        item_states: Any,
        voi_probe_active: bool,
        intent_view: Any,
    ) -> None:
        from learnloop.clock import FrozenClock

        self.vault = vault
        self.repository = repository
        self.now = now
        self.clock = FrozenClock(now)
        self._given_item_states = item_states
        self.voi_probe_active = voi_probe_active
        #: The live view: an admission outside a build splits nothing first, so it reads intent as it goes.
        self.intent_view = intent_view

    @cached_property
    def item_states(self) -> Any:
        if self._given_item_states is not None:
            return self._given_item_states
        return self.repository.practice_item_states()

    @cached_property
    def exclusions(self) -> Any:
        return routine_serving_exclusions(self.vault, self.repository, now=self.now)

    @cached_property
    def placement_serving(self) -> Any:
        excluded = self.exclusions
        return _placement_serving(
            self.vault,
            self.repository,
            clock=self.clock,
            persist=False,
            item_states=self.item_states,
            excluded_item_ids=set(
                excluded.reserved_exam_item_ids
                | excluded.rung_variant_hold_ids
                | excluded.staged_owned_item_ids
                | excluded.held_out_item_ids
            ),
        )

    @cached_property
    def open_episodes(self) -> Any:
        if self.placement_serving is not None:
            from learnloop.placement.state import servable_open_episodes

            return servable_open_episodes(self.vault, self.repository)
        return self.repository.open_probe_episodes()

    @cached_property
    def probe_block_reason(self) -> Any:
        return probe_serving_block_reason(self.vault, self.repository, session_id=None, cap_lifted=False)

    @cached_property
    def mastery_states(self) -> Any:
        return self.repository.mastery_states()

    @cached_property
    def frontier(self) -> Any:
        return build_goal_frontier(
            self.vault,
            self.repository,
            clock=self.clock,
            item_states=self.item_states,
            facet_states_by_lo=read_facet_states_by_lo(self.vault, self.repository),
        )

    @cached_property
    def errors_by_lo(self) -> Any:
        return _errors_by_learning_object(self.repository.active_error_events())

    @cached_property
    def fsrs_weights(self) -> Any:
        return resolve_fsrs_weights(self.repository)

    @cached_property
    def recent_attempts_by_lo(self) -> Any:
        rows_by_lo = self.repository.list_recent_attempts_by_learning_objects(
            self.frontier.by_lo,
            limit=self.vault.config.recall_coverage.familiarity_recent_attempt_window,
        )
        from learnloop.held_grades import held_attempt_ids
        from learnloop.outcome_contract import HELD_ROW_KEY

        held = held_attempt_ids(self.repository, (row.get("id") for rows in rows_by_lo.values() for row in rows))
        if not held:
            return rows_by_lo
        return {
            lo_id: [{**row, HELD_ROW_KEY: True} if row.get("id") in held else row for row in rows]
            for lo_id, rows in rows_by_lo.items()
        }

    @cached_property
    def administered_surfaces(self) -> Any:
        return administered_surface_exclusions(self.vault, self.repository)

    @cached_property
    def _episode_reads(self) -> dict[str, Any]:
        return _episode_probe_reads(
            self.vault,
            self.repository,
            _probing_episodes(self.open_episodes, self.probe_block_reason),
            session_id=None,
            voi_context=voi.VoiContext(self.vault, self.repository),
            voi_probe_active=self.voi_probe_active,
        )

    @property
    def episode_contexts(self) -> Any:
        return self._episode_reads["episode_contexts"]

    @property
    def episode_eligibles(self) -> Any:
        return self._episode_reads["episode_eligibles"]

    @property
    def voi_context(self) -> Any:
        return self._episode_reads["voi_context"]

    @property
    def qualifying_observations(self) -> Any:
        return self._episode_reads["qualifying_observations"]

    @property
    def session_qualifying_observations(self) -> Any:
        return self._episode_reads["session_qualifying_observations"]

    @property
    def pinned_channels(self) -> Any:
        return self._episode_reads["pinned_channels"]

    @property
    def router_owned_episodes(self) -> Any:
        return self._episode_reads["router_owned_episodes"]

    @property
    def router_pinned_items(self) -> Any:
        return self._episode_reads["router_pinned_items"]

    @property
    def probe_familiarity(self) -> Any:
        return self._episode_reads["probe_familiarity"]


@dataclass
class _ProbeScore:
    """An item's ranking components before its selection reward, with its
    probe's when it is a candidate of an in-progress probe episode."""

    components: dict[str, float]
    hypothesis_channel: dict[str, Any] | None = None
    probe_familiarity_discount: float = 1.0
    probe_surface_repeat: bool = False
    #: Set when the probe was valued (the build records it for presentation).
    hypothesis_set_id: str | None = None
    entropy_before: float | None = None

    def record(self, item_id: str, probe_item_ids: dict[str, str], entropy_before: dict[str, float]) -> None:
        if self.hypothesis_set_id is not None:
            probe_item_ids[item_id] = self.hypothesis_set_id
            entropy_before[item_id] = float(self.entropy_before or 0.0)


class _BuildAdmission:
    """One build's gates after the routine one (``serving_exclusions.BuildGates``)
    over the reads behind them (``reads``: :class:`AdmissionReads`, gathered
    before the build decides), each item's score computed once per build.

    ``serve_due_queue`` asks them through ``serving_exclusions.admission_reason``
    for every item, and binds :meth:`admits_check_candidate` (the same
    predicate, for a request) to its DL2 intent view, so a "Check once"
    prefers a cold candidate over practice only among candidates this build
    admits (orchestrator ruling R1). A view built outside the queue (the
    plan, the practice view, settling) gets one over its own reads with no
    session (:func:`check_admission`)."""

    def __init__(
        self,
        vault: LoadedVault,
        *,
        reads: Any,
        now: datetime,
        session: SchedulerSession,
        voi_probe_active: bool,
        carry_hypothesis_channels: bool,
        short_session: bool,
        voi_probe_decisions: dict[str, Any],
    ) -> None:
        self.vault = vault
        #: :class:`AdmissionReads` in a build, :class:`_LazyAdmissionReads` outside one.
        self.reads = reads
        self.config = vault.config
        self.now = now
        self.session = session
        self.voi_probe_active = voi_probe_active
        self.carry_hypothesis_channels = carry_hypothesis_channels
        self.short_session = short_session
        # The episodes' value decisions this build consulted, in the order it consulted them: the offer trace and
        # the slate record carry exactly these, not every episode the gather valued.
        self.voi_probe_decisions = voi_probe_decisions
        self._placement: dict[str, tuple[str | None, bool, bool]] = {}
        self._scores: dict[str, _ProbeScore] = {}

    # -- the check's question -------------------------------------------------

    def admits_check_candidate(self, item_id: str) -> bool:
        """Would this build serve ``item_id`` as a due check's candidate (a
        request, intent's own gate aside)? The one predicate the loop asks."""

        return self.check_candidate_refusal(item_id) is None

    def check_candidate_refusal(self, item_id: str) -> str | None:
        """Why this build would not serve ``item_id`` as a due check's
        candidate, or None: the reason the one check gate keeps (DL2 fix
        round 6, F20)."""

        item = self.vault.practice_items.get(item_id)
        if item is None:
            return "unknown_item"
        state = self.reads.item_states.get(item_id)
        return admission_reason(self.vault, item, state, self.reads.exclusions, self, requested=True)

    # -- the gates (``serving_exclusions.BuildGates``) ---------------------------

    def in_probe(self, item: PracticeItem) -> bool:
        learning_object = self.vault.learning_object_for_item(item)
        episode = self.reads.open_episodes.get(learning_object.id)
        return episode is not None and episode.status == "in_progress" and self.reads.probe_block_reason is None

    def device_gate(self, item: PracticeItem, state: Any) -> str | None:
        if self.reads.device_refusals is None or not _gathered(self.reads.device_refusals[item.id]):
            return None
        return "device_ineligible"

    def freshness_gate(self, item: PracticeItem, state: Any) -> str | None:
        # Freshness reserve (owner design intent): a diagnostic_probe surface
        # exists to carry one *diagnostic* administration on a never-before-seen
        # problem. Serving it as ordinary practice would burn that freshness on
        # a non-diagnostic administration, so the mode is excluded from the
        # ordinary pool ENTIRELY — not merely after administration. Diagnostic
        # surfaces reach the learner only through explicit diagnostic flows:
        # the probe-episode branch, and the by-id injection doors that bypass
        # this candidate gate (delayed follow-up tasks, exam pools, and repair
        # paths that request a specific item).
        return None if self.in_probe(item) else "diagnostic_freshness_reserve"

    def placement(self, item: PracticeItem, state: Any) -> tuple[str | None, bool, bool]:
        """``(reason, new_material, assumed_check)`` for an unrequested item."""

        cached = self._placement.get(item.id)
        if cached is not None:
            return cached
        placement_serving = self.reads.placement_serving
        learning_object = self.vault.learning_object_for_item(item)
        result: tuple[str | None, bool, bool] = (None, False, False)
        # F2 placement (None when off). New material: a never-attempted item
        # on an LO with no direct evidence (or back to learning after a missed
        # check, a miss in maintenance or "I don't know this") enters as
        # learning, where the predecessor opened an initial diagnostic episode
        # for it. An assumed LO is on its long first interval: nothing of it is
        # served routinely until its first review falls due, and then only the
        # check. After a passed check the LO is in maintenance: its practised
        # items keep their normal reviews, its remaining learning items stay
        # withheld. Learner-requested cards are the explicit exception.
        if placement_serving is not None:
            never_attempted = state is None or state.last_attempt_at is None
            mastery = self.reads.mastery_states.get(learning_object.id)
            episode = self.reads.open_episodes.get(learning_object.id)
            frontier_entry = self.reads.frontier.by_lo.get(learning_object.id)
            if learning_object.id in placement_serving.open_learning_object_ids:
                if placement_serving.check_items.get(learning_object.id) != item.id:
                    result = ("placement_assumed_withheld", False, False)
                else:
                    result = (None, False, True)
            elif (
                learning_object.id in placement_serving.gap_check_learning_object_ids
                and placement_serving.check_items.get(learning_object.id) == item.id
            ):
                # mvp-0.16: a learner-text gap brought this maintenance LO's
                # next check forward and it is due: serve its check item.
                result = (None, False, True)
            elif learning_object.id in placement_serving.maintained_learning_object_ids:
                if never_attempted:
                    result = ("placement_maintained_withheld", False, False)
            elif (
                episode is None
                and frontier_entry is None
                and (
                    (
                        never_attempted
                        and (
                            mastery is None
                            or mastery.last_evidence_at is None
                            or learning_object.id in placement_serving.back_to_learning_learning_object_ids
                        )
                    )
                    # mvp-0.56: an answer that set no review on an LO with no evidence demonstrated nothing, so the
                    # item starts as learning like a never-attempted one; without this no gate ever lets it back.
                    or (
                        item.id in placement_serving.unevidenced_return_item_ids
                        and (mastery is None or mastery.last_evidence_at is None)
                    )
                )
            ):
                result = (None, True, False)
        self._placement[item.id] = result
        return result

    def placement_gate(self, item: PracticeItem, state: Any) -> str | None:
        return self.placement(item, state)[0]

    def cold_start_gate(self, item: PracticeItem, state: Any) -> str | None:
        # Cold-start gate: never-attempted LOs stay out of the routine queue —
        # EXCEPT when the LO is on an active goal's at-risk frontier or has an
        # open diagnostic episode. A `pending_items` episode explicitly keeps
        # the LO schedulable for belief-only ordinary practice (§10). The
        # frontier's widened semantics put unexamined facets at risk precisely
        # so the goal's untouched material gets scheduled before the due date;
        # skipping those items here would leave "practice at-risk facets"
        # re-serving the goal's only attempted item. A learner-requested card
        # (promotion, rung variant, a question written while reading) is also
        # exempt (``admission_reason`` never asks this of a request): the
        # learner explicitly adopted it, so a never-practised LO must not
        # swallow it.
        learning_object = self.vault.learning_object_for_item(item)
        _reason, new_material, assumed_check = self.placement(item, state)
        mastery = self.reads.mastery_states.get(learning_object.id)
        if (
            (mastery is None or mastery.last_evidence_at is None)
            and self.reads.open_episodes.get(learning_object.id) is None
            and self.reads.frontier.by_lo.get(learning_object.id) is None
            and not new_material
            and not assumed_check
        ):
            return "cold_start_unattempted"
        return None

    def probe_gate(self, item: PracticeItem, state: Any) -> str | None:
        if item.id in self.reads.router_pinned_items:
            # The router decided this observation: eligibility is its decision's, never a positive EIG.
            return None
        score = self.probe_score(item, state)
        if score.components.get("probe_eig", 0.0) <= 0.0:
            # Already-seen surface group, no eligible instrument binding, a
            # value below its minutes, or a short session withholding probe EIG.
            return "voi_value_below_minutes_cost" if score.components.get("voi_stop", 0.0) > 0.0 else "diagnostic_reserved"
        return None

    # -- the reads behind them ---------------------------------------------------

    def probe_score(self, item: PracticeItem, state: Any) -> _ProbeScore:
        """The item's ranking components and, in an in-progress probe episode,
        its probe's value: computed once per build (the probe gate and the
        ranking read the same values)."""

        cached = self._scores.get(item.id)
        if cached is not None:
            return cached
        vault, config = self.vault, self.config
        learning_object = vault.learning_object_for_item(item)
        mastery = self.reads.mastery_states.get(learning_object.id)
        episode = self.reads.open_episodes.get(learning_object.id)
        in_probe = self.in_probe(item)
        frontier_entry = self.reads.frontier.by_lo.get(learning_object.id)
        intent_view = self.reads.intent_view
        goal_frontier_component = _goal_frontier(vault, item, frontier_entry)
        components: dict[str, float] = {
            "forgetting_risk": _forgetting_risk(
                state,
                self.now,
                self.reads.fsrs_weights,
                effective_due=intent_view.effective_due_or_none(item.id, state) if intent_view is not None else None,
            ),
            "recent_error": _recent_error(self.reads.errors_by_lo.get(learning_object.id, []), self.now),
            "probe_eig": 0.0,
            # DISPLAY ONLY (never a priority input — _priority reads exactly its
            # four weighted keys): how much one ordinary graded attempt is
            # expected to inform the LO mastery latent.
            "practice_information": _practice_information(item, learning_object, mastery, config),
        }
        if goal_frontier_component > 0:
            # Exposure discount: evidence from re-serving a just-attempted item
            # (or its surface family) is dependent evidence, worth less toward
            # the goal — and without this the argmax re-serves the same frontier
            # item after every failure. Reuses the follow-up/probe familiarity
            # machinery; no new constants.
            recent = self.reads.recent_attempts_by_lo.get(learning_object.id, [])
            exposure = familiarity_discount_from_attempts(
                recent,
                item,
                covered_facets={str(facet): 1.0 for facet in item.evidence_facets},
                config=config,
            ).independent_evidence_discount
            components["goal_frontier_exposure_discount"] = exposure
            goal_frontier_component *= exposure
        components["goal_frontier"] = goal_frontier_component
        score = _ProbeScore(components=components)

        if in_probe and episode.hypothesis_set_id is not None:
            # Never-before-seen probe gate: familiarity merely DISCOUNTS
            # ordinary priority, but a probe administered on an already-seen
            # surface (same item, or any item in an attempted item's surface
            # group) measures memorization of the question, not understanding.
            # `eligible_instruments` enforces the same exclusion; the check here
            # exists so the exclusion is annotated instead of silent.
            attempted_ids, attempted_surfaces = _gathered(self.reads.administered_surfaces)
            score.probe_surface_repeat = (
                item.id in attempted_ids or surface_group_id(item) in attempted_surfaces
            )
            if score.probe_surface_repeat:
                components["probe_surface_repeat_excluded"] = 1.0
        if in_probe and episode.hypothesis_set_id is not None and not score.probe_surface_repeat:
            context = _gathered(self.reads.episode_contexts[episode.id])
            eligible_entry = (
                _gathered(self.reads.episode_eligibles[episode.id]).get(item.id)
                if context is not None
                else None
            )
            # §4.2 fix: only items with an executable instrument binding for
            # this episode's locked set (admitted card, or the logged registry
            # fallback) are probe candidates. Everything else scores zero
            # hypothesis EIG and stays ordinary practice.
            voi_withheld = False
            # The probe router's tag: a probe the router selected is not admitted or withheld again by value.
            if (context is not None and eligible_entry is not None and self.voi_probe_active
                    and str(episode.id) not in self.reads.router_owned_episodes):
                voi_decision = self.voi_probe_decisions.get(episode.id)
                if voi_decision is None:
                    voi_decision = voi.probe_episode_decision(
                        self.reads.voi_context,
                        episode,
                        list(_gathered(self.reads.episode_eligibles[episode.id]).values()),
                        context[1],
                        session_id=self.session.session_id,
                        qualifying_observations=_gathered(self.reads.qualifying_observations[episode.id]),
                        session_qualifying_observations=_gathered(self.reads.session_qualifying_observations),
                        pinned_channel=_gathered(self.reads.pinned_channels.get(episode.id)),
                    )
                    self.voi_probe_decisions[episode.id] = voi_decision
                voi_value = voi_decision.value_for(item.id)
                if voi_value is not None:
                    components["voi_value_minutes"] = voi_value.value_robust_minutes
                    components["voi_cost_minutes"] = voi_value.cost_minutes
                if not voi_decision.admits(item.id):
                    # Not worth its minutes this refresh: the item is not a
                    # probe candidate (a diagnostic surface stays reserved).
                    components["voi_stop"] = 1.0
                    voi_withheld = True
            if eligible_entry is not None and item.id in self.reads.router_pinned_items:
                components["router_pinned_probe"] = 1.0
            if context is not None and eligible_entry is not None and not voi_withheld:
                hypothesis_set, posterior, entropy_before = context
                prospective_familiarity = _gathered(self.reads.probe_familiarity[(episode.id, item.id)])
                # Card-compiled, grader-composed conditionals — the same ones
                # posterior replay uses (§7.2). The primary objective is §7.4
                # predictive EIG (fraction of held-out predictive uncertainty
                # removed, [0, 1]) when the episode's target set is adequate;
                # hypothesis EIG normalized by the locked set's maximum
                # entropy is the fallback. Both are logged; never added (§7.4).
                eig_nats = eligible_entry.expected_information_gain
                size = len(posterior)
                hypothesis_eig_normalized = eig_nats / log(size) if size > 1 else 0.0
                predictive_primary = eligible_entry.selection_objective == "predictive_eig"
                if predictive_primary and eligible_entry.predictive_prior_entropy > 0:
                    candidate_probe_eig_raw = (
                        eligible_entry.predictive_eig / eligible_entry.predictive_prior_entropy
                    )
                else:
                    candidate_probe_eig_raw = hypothesis_eig_normalized
                score.probe_familiarity_discount = prospective_familiarity.independent_evidence_discount
                candidate_probe_eig = candidate_probe_eig_raw * score.probe_familiarity_discount
                if not self.short_session or _priority(components, config) <= 0:
                    components["probe_eig"] = candidate_probe_eig
                    components["probe_eig_raw"] = candidate_probe_eig_raw
                    # §7.3 telemetry separation: only response-conditioned
                    # entropy reduction is labeled EIG; coverage value is
                    # logged separately by the selection reward.
                    components["actual_hypothesis_eig"] = eig_nats
                    components["predictive_eig"] = eligible_entry.predictive_eig
                    components["predictive_information_rate"] = eligible_entry.predictive_information_rate
                    components["probe_predictive_primary"] = 1.0 if predictive_primary else 0.0
                    components["probe_eig_familiarity_discount"] = score.probe_familiarity_discount
                    score.hypothesis_set_id = episode.hypothesis_set_id
                    score.entropy_before = entropy_before
                    if self.carry_hypothesis_channels:
                        score.hypothesis_channel = voi.hypothesis_channel_body(
                            str(episode.id),
                            eligible_entry,
                            posterior,
                            objective="predictive_eig" if predictive_primary else "hypothesis_eig",
                        )
        self._scores[item.id] = score
        return score

    def reserved_annotation(
        self, item: PracticeItem, score: _ProbeScore, readiness_factor: float | None
    ) -> ScheduledItem:
        """The slate's annotation for a reserved diagnostic surface ("no silent caps")."""

        components = score.components
        reason = (
            "diagnostic probe excluded: surface group already administered"
            if score.probe_surface_repeat
            else (
                "diagnostic probe withheld: its value does not pay for its minutes this refresh"
                if components.get("voi_stop", 0.0) > 0.0
                else "diagnostic probe reserved: no eligible probe binding this refresh"
            )
        )
        return ScheduledItem(
            practice_item_id=item.id,
            learning_object_id=self.vault.learning_object_for_item(item).id,
            priority=0.0,
            components={**components, "diagnostic_reserved_excluded": 1.0},
            readiness_factor=readiness_factor,
            selected_mode=item.practice_mode,
            plain_english=[reason],
            reward_debug=None,
        )


def check_admission(
    vault: LoadedVault, repository: Repository, *, now: datetime, intent_view: Any, reasons: bool = False
) -> Any:
    """The build's admission for a DL2 intent view built outside the queue
    (the plan's pool, the practice view, settling): the same predicate over
    the same reads, with no session and nothing written, each read on first
    use. Returns ``admits_check_candidate``."""

    admission = _outside_build_admission(vault, repository, now=now, intent_view=intent_view)
    # ``reasons``: the refusal reason (or None) the one check gate keeps.
    return admission.check_candidate_refusal if reasons else admission.admits_check_candidate


def pool_admission(
    vault: LoadedVault, repository: Repository, *, now: datetime, item_states: Any = None
) -> Any:
    """THE plan pool's per-item predicate asked of one item outside a queue
    build: ``refusal(item_id) -> reason | None``.

    It is ``serve_due_queue``'s own loop question (``admission_reason``,
    orchestrator ruling R1) over the same reads: the routine gate, DL2's
    intent gate (intent's view built as the build builds it, its checks split
    by this admission), and the build's gates (freshness reserve, placement,
    the cold-start gate, the probe-episode gates), each item a request
    exactly when the build's request set holds it. A selector that serves an
    item the build did not put in its pool asks it (adaptive difficulty's
    slot draw, in the serve transaction), so a rule the build adds to that
    predicate applies to the selector with no second list kept in sync.
    ``item_states``: the states the predicate reads (default the
    repository's); nothing is written."""

    intent_view = _intent_serving(vault, repository, now)
    admission = _outside_build_admission(
        vault, repository, now=now, intent_view=intent_view, item_states=item_states
    )
    if intent_view is None:
        requested = repository.requested_practice_item_ids()
    else:
        requested = repository.requested_practice_item_ids(
            skip_commitment_ids=intent_view.intent_control_request_commitments()
        )
        intent_view.bind_admission(admission.check_candidate_refusal)
        requested = intent_view.filter_requests(requested)
    requested_ids = frozenset(requested)
    intent_gate = intent_view.withhold_reason if intent_view is not None else None

    def refusal(item_id: str) -> str | None:
        item = vault.practice_items.get(item_id)
        if item is None:
            return "unknown_item"
        state = admission.reads.item_states.get(item_id)
        return admission_reason(
            vault,
            item,
            state,
            admission.reads.exclusions,
            admission,
            requested=item_id in requested_ids,
            intent_gate=intent_gate,
        )

    return refusal


def _outside_build_admission(
    vault: LoadedVault, repository: Repository, *, now: datetime, intent_view: Any, item_states: Any = None
) -> "_BuildAdmission":
    voi_probe_active = voi.voi_stopping_active(vault.config, voi.SITE_PROBE_EPISODE)
    return _BuildAdmission(
        vault,
        reads=_LazyAdmissionReads(
            vault, repository, now=now, item_states=item_states, voi_probe_active=voi_probe_active,
            intent_view=intent_view,
        ),
        now=now.astimezone(UTC),
        session=SchedulerSession(),
        voi_probe_active=voi_probe_active,
        carry_hypothesis_channels=False,
        short_session=False,
        voi_probe_decisions={},
    )


def _goal_frontier(vault: LoadedVault, item: PracticeItem, entry) -> float:
    """Fraction of the item's evidence facets on its LO's goal frontier, scaled by goal priority.

    ``entry`` is the ``FrontierEntry`` for the item's LO (or ``None``). The frontier
    now spans unexamined/known-gap facets AND solid facets projected to decay below
    the goal's target_recall by its due date. The frontier's facet ids are canonical,
    so item evidence facets are canonicalized before the overlap.
    """

    if entry is None or not entry.facets or entry.goal_priority <= 0:
        return 0.0
    facets = [vault.canonical_facet_id(str(facet)) for facet in item.evidence_facets]
    if not facets:
        return 0.0
    overlap = sum(1 for facet in facets if facet in entry.facets) / len(facets)
    return entry.goal_priority * overlap


def _apply_goal_quota(queue: list[ScheduledItem], floor: float) -> list[ScheduledItem]:
    """Reorder-only greedy quota guaranteeing a floor share of goal-frontier items.

    Composition gating (not a score weight): walk output positions ``k = 1..n``
    maintaining the running goal share; whenever it would fall below ``floor`` and a
    goal item remains, pull the highest-ranked remaining goal item forward, else emit
    the highest-ranked remaining item. Relative order is otherwise preserved (stable).
    """

    if floor <= 0:
        return queue

    def is_goal(item: ScheduledItem) -> bool:
        return item.components.get("goal_frontier", 0.0) > 0

    if not any(is_goal(item) for item in queue):
        return queue

    remaining = list(queue)
    result: list[ScheduledItem] = []
    goal_count = 0
    reason = f"goal quota: pulled forward (floor {floor:.2f})"
    while remaining:
        k = len(result) + 1
        if goal_count < floor * k and any(is_goal(item) for item in remaining):
            index = next(i for i, item in enumerate(remaining) if is_goal(item))
        else:
            index = 0
        chosen = remaining.pop(index)
        if index > 0:
            # Pulled ahead of higher-ranked non-goal items it would otherwise trail.
            chosen = replace(
                chosen,
                plain_english=[reason] + [existing for existing in chosen.plain_english if existing != reason],
            )
        if is_goal(chosen):
            goal_count += 1
        result.append(chosen)
    return result


def _apply_requested_floor(
    queue: list[ScheduledItem],
    requested_item_ids: list[str],
    cap: int,
) -> list[ScheduledItem]:
    """Prefix-floor reorder guaranteeing requested items a front slot (spec §4a).

    ``requested_item_ids`` are the learner's promoted-but-unattempted items,
    oldest promotion first. Among those that are ALSO eligible candidates in the
    built queue, pull the first ``cap`` to the front in that oldest-first order.
    Reorder only (never adds ineligible items — an id not already in the queue is
    skipped), and stable for everything else. Composes after the goal quota.
    """

    if cap <= 0 or not requested_item_ids:
        return queue
    by_id = {item.practice_item_id: item for item in queue}
    eligible = [item_id for item_id in requested_item_ids if item_id in by_id]
    if not eligible:
        return queue
    pull_ids = eligible[:cap]
    pull_set = set(pull_ids)
    reason = "requested: you asked to chase this"
    pulled = [
        replace(
            by_id[item_id],
            plain_english=[reason] + [existing for existing in by_id[item_id].plain_english if existing != reason],
        )
        for item_id in pull_ids
    ]
    rest = [item for item in queue if item.practice_item_id not in pull_set]
    return pulled + rest


def _recent_error(errors: list[ActiveErrorEvent], now: datetime) -> float:
    score = 0.0
    for error in errors:
        created_at = parse_utc(error.created_at)
        if created_at is None:
            continue
        days_since = max(0.0, (now - created_at).total_seconds() / 86400)
        score = max(score, error.severity * exp(-days_since / 7))
    return score


def _errors_by_learning_object(errors: list[ActiveErrorEvent]) -> dict[str, list[ActiveErrorEvent]]:
    """Active LEARNER errors per LO. Assessment-side events (the item or the
    grading was at fault — e.g. assessment_ambiguity from regrading a
    rung-variant placeholder answer) are excluded: they must not boost repair
    practice on an LO the learner never got wrong. They still influence the
    item-quality path (bad_item_suspicion) independently."""

    from learnloop.diagnosis.error_taxonomy_map import (
        ASSESSMENT_SIDE_ERROR_TYPES,
        map_legacy_error_type,
    )

    grouped: dict[str, list[ActiveErrorEvent]] = {}
    for error in errors:
        canonical = map_legacy_error_type(error.error_type) or error.error_type
        if canonical in ASSESSMENT_SIDE_ERROR_TYPES:
            continue
        grouped.setdefault(error.learning_object_id, []).append(error)
    return grouped


def _plain_english(item: PracticeItem, components: dict[str, float]) -> list[str]:
    reasons: list[str] = []
    if components.get("gap_commitment_check", 0.0) > 0:
        reasons.append("the one check on a topic added from your question")
    elif components.get("gap_sooner_check", 0.0) > 0:
        reasons.append("a check brought forward: your question pointed at this topic")
    elif components.get("assumed_check", 0.0) > 0:
        reasons.append("first review of a topic assumed known (not tested): this is the check")
    if components.get("unevidenced_return", 0.0) > 0:
        reasons.append("back as learning: an earlier answer set no review and gave no evidence")
    elif components.get("new_material", 0.0) > 0:
        reasons.append("new material: starts as learning, no opening probe")
    if components["forgetting_risk"] > 0:
        reasons.append(f"forgetting risk {components['forgetting_risk']:.2f}")
    if components.get("goal_frontier", 0.0) > 0:
        reasons.append(f"goal frontier weight {components['goal_frontier']:.2f}")
    if components["recent_error"] > 0:
        reasons.append(f"recent error boost {components['recent_error']:.2f}")
    if components["probe_eig"] > 0:
        reasons.append(f"probe information gain {components['probe_eig']:.2f}")
    if components.get("boundary_target", 0.0) > 0:
        reasons.append(f"facet boundary fit {components['boundary_target']:.2f}")
    if components.get("probe_surface_repeat_excluded", 0.0) > 0:
        # Never-before-seen probe gate: the surface stays ordinary practice.
        reasons.append("probe excluded: surface group already administered")
    if components.get("selection_reward", 0.0) > 0:
        reasons.append(f"selection reward {components['selection_reward']:.2f}")
    if not reasons:
        reasons.append(f"{item.practice_mode} item is available")
    return reasons


def _explanation_payload(
    item: ScheduledItem,
    *,
    selected: bool = True,
    selection_propensity: float | None = None,
) -> dict[str, object]:
    components = dict(item.components)
    components["selected"] = 1.0 if selected else 0.0
    return {
        "practice_item_id": item.practice_item_id,
        "selected_mode": item.selected_mode,
        "priority": item.priority,
        "components": components,
        "readiness_factor": item.readiness_factor,
        "plain_english": {"reasons": item.plain_english},
        "expected_information_gain": item.components.get("probe_eig", 0.0),
        "selection_propensity": selection_propensity,
        # Realized flag: set only on the candidate actually promoted by exploration
        # (`_apply_seeded_exploration` tags it `exploration_selected`).
        "exploration_flag": 1 if float(item.components.get("exploration_selected") or 0.0) > 0.0 else 0,
        "target_scope": {
            "learning_object_id": item.learning_object_id,
            "selection_reward": item.reward_debug,
        },
    }
