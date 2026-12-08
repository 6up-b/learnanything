"""Forward projection of facet recall against a goal's due date.

Goals commit to a ``target_recall`` over a facet set by a ``due_at`` (or, for
open-ended goals, the default projection horizon). Deciding whether a facet is
*on track* requires projecting its recall forward to that horizon.

Facet recall states are beta distributions with **no time decay** (the mean is
evidence, not a memory trace). The forgetting information lives on FSRS per
*practice item* (``stability`` + ``last_attempt_at``). So a facet-level forward
projection must be derived from the FSRS states of the items that carry
evidence for that facet.

MVP approximation (documented deliberately, so a later model can replace it):

  * ``current_recall`` is the aggregate facet recall mean.
  * For each active supporting item (an active practice item whose evidence
    weight for the facet is > 0) that has an FSRS ``stability`` and a parseable
    ``last_attempt_at``, we form a *retention ratio* — the FSRS forgetting
    curve at the horizon divided by the curve at ``now`` — and take the
    evidence-weighted mean across items. ``projected_recall`` is
    ``current_recall`` scaled by that mean.
  * When no supporting item carries decay information, ``projected_recall`` is
    just ``current_recall``. This is *no decay information*, which is not the
    same as *no decay* — we simply cannot do better without an FSRS state, so we
    hold recall flat rather than inventing a curve.
  * When there is no aggregate recall state at all, both ``current_recall`` and
    ``projected_recall`` are ``None``.

``attempts_to_certify`` is the other forward projection here, and it answers a
narrower question than its name: how many fresh attempts close the *evidence
mass* gate. Two things it cannot see, both corrected in
:func:`_outstanding_attempts` so the mass arithmetic stays one honest thing:

  * whether the facet's contract can be observed at all. Certification credit is
    structural on the capability axis (spec_measurement_efficiency_v1 §5.4), so a
    required ``(facet, capability)`` cell with no instrument at that rung is not
    closed by *any* number of attempts. ``contract_reachability`` decides this
    statically; unreachable facets abstain (``None``) instead of quoting a number
    that would never certify anything. LOs with no authored contract have no
    cells and are untouched.
  * the attainment axis of ``at_risk``. A facet whose mass gate is clear but
    whose projection sits below ``target_recall`` (decay, or an open known gap)
    inverted to a flat ``0`` — "nothing outstanding" for a facet the same report
    calls at risk. It now reports a floor of 1, flagged as a lower bound. That is
    deliberately not a retention forecast; it is a refusal to claim zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from math import ceil
from statistics import median
from typing import Any, Callable, Mapping

from learnloop.clock import Clock, SystemClock, parse_utc
from learnloop.db.repositories import MasteryState, PracticeItemState, Repository
from learnloop.db.stores.facet_projection import FacetRecallState
from learnloop.numeric import clamp
from learnloop.learner.blueprint_projection import LoReadiness, project_lo_readiness
from learnloop.learner.contract_reachability import (
    ReachabilityVerdict,
    analyze_contract_reachability,
)
from learnloop.learner.facet_diagnostics import facet_state_label, scope_facets
from learnloop.learner.facet_state_reader import (
    facet_states_by_lo as read_facet_states_by_lo,
)
from learnloop.learner.facet_state_reader import facet_uncertainty_states_for_lo
from learnloop.params.fitted_params import resolve_fsrs_weights
from learnloop.scheduling.fsrs import retrievability
from learnloop.goals.goal_certification import facet_demonstration
from learnloop.learner.mastery import covering_learner_claim
from learnloop.learner.measurement_state import UNKNOWN as MEASUREMENT_UNKNOWN
from learnloop.learner.measurement_state import classify_measurement_state
from learnloop.learner.recall_coverage import expected_facet_mass_gain
from learnloop.scheduling.selection_rewards import predicted_facet_recall
from learnloop.vault.models import Goal, LoadedVault

# Attempts-to-certify inversion assumes fresh-ish practice: the familiarity
# discount for a distinct item starts at 1.0 and decays toward 0.20 when
# re-drilling; 0.75 is an honest middle for a short remediation run.
_ASSUMED_FRESH_DISCOUNT = 0.75

#: Reachability verdicts under which *no amount of practice on the current
#: instrument pool* can close a contract cell, so an attempt count for the facet
#: would be a fabrication (spec_measurement_efficiency_v1 §5.8.2):
#:
#: * ``NO_INSTRUMENT`` — nothing observes the facet at any capability;
#: * ``MISMATCH_BELOW`` — everything observing it sits lower on the ladder, and
#:   dominance only propagates downward.
#:
#: Deliberately NOT included: ``MISMATCH_ABOVE`` (the evidence exists one rung up
#: — the remedy is B1 downward-dominance propagation in the projection, not more
#: attempts, so calling the count unknowable would overstate the gap) and
#: ``INDETERMINATE`` (the contract names a capability outside the vocabulary; that
#: is ``doctor``'s ``blueprint:invalid_capability``, an authoring bug rather than
#: a statement about the instrument pool).
_UNSERVED_VERDICTS: frozenset[ReachabilityVerdict] = frozenset(
    {ReachabilityVerdict.NO_INSTRUMENT, ReachabilityVerdict.MISMATCH_BELOW}
)


@dataclass(frozen=True)
class FacetProjection:
    learning_object_id: str
    facet_id: str
    label: str                      # unexamined | uncertain | known_gap | solid
    current_recall: float | None    # aggregate recall_mean; None when no aggregate state
    projected_recall: float | None  # raw mean forward-projected to the horizon; None when no aggregate state
    on_track: bool                  # attainment axis: predicted_at_horizon >= target (and no known gap)
    predicted_current: float        # mastery-blended predicted recall now (predicted_facet_recall)
    predicted_at_horizon: float     # predicted_current x FSRS retention ratio at the horizon
    evidence_mass: float            # aggregate independent evidence mass
    certified: bool                 # coverage axis: label == "solid" (mass gate cleared, no open gap)
    attempts_to_certify: int | None  # ~fresh attempts to clear the mass gate; None = not knowable
    # Meas §5.8.2: can the current instrument pool close this facet's contract
    # cells at all? False when some required (facet, capability) cell of this LO
    # is NO_INSTRUMENT / MISMATCH_BELOW — practice cannot reach it, so
    # ``attempts_to_certify`` abstains rather than inverting a mass equation whose
    # answer would never certify anything. Always True for a legacy LO with no
    # authored contract: reachability has nothing to say there.
    certification_reachable: bool = True
    # True when ``attempts_to_certify`` is a floor rather than an estimate: the
    # mass inversion had nothing left to ask for, but the facet is still at risk
    # on the attainment axis (decayed below target, or an open known gap), so the
    # honest reading is "at least this many", not "done".
    attempts_is_lower_bound: bool = False
    # KM3 §9.5 dual-axis split (additive; the display rule — ambient leads Ready,
    # goal/cert surfaces lead Demonstrated, never blended — is KM3b's UI job).
    # ``predicted_at_horizon`` is the Ready value; these expose the Demonstrated
    # axis: capability-matched direct/embedded certification evidence.
    demonstrated: bool = False                     # every required capability capability-matched-certified
    required_capabilities: tuple[str, ...] = ()    # capabilities the facet is required at for this LO
    demonstrated_capabilities: tuple[str, ...] = ()  # of those, the ones with direct capability-matched credit
    demonstrated_from_legacy_default: bool = False  # capabilities resolved from a mode default, not blueprints
    decay_estimated: bool = False                    # at least one supporting item has FSRS state
    # Meas §B2/§E2 (plan 3.2): provenance of ``predicted_current`` /
    # ``predicted_at_horizon`` — measured | inferred | claimed | unknown, from
    # ``measurement_state.classify_measurement_state``. Display only: nothing
    # here or downstream branches a threshold or a certification on it
    # (``certified`` stays ``label == "solid"``). The default is the abstention
    # arm, so a projection built without the ingredients never claims more.
    measurement_state: str = MEASUREMENT_UNKNOWN

    @property
    def ready(self) -> float:
        """The Ready axis: predicted ability at the goal horizon (§9.6)."""

        return self.predicted_at_horizon

    @property
    def at_risk(self) -> bool:
        """Needs work for the goal: not attained OR not yet certified."""

        return not self.on_track or not self.certified


@dataclass(frozen=True)
class GoalReport:
    goal_id: str
    target_recall: float
    due_at: datetime | None
    horizon: datetime
    facets: list[FacetProjection]
    # KM3 §9.2/§9.6: blueprint expected-performance readiness per in-scope LO
    # (the ambient Ready number and the recipe-tree "why not ready" source).
    # Only populated for blueprint-bearing LOs under mvp-0.7; empty otherwise.
    blueprint_readiness_by_lo: dict[str, LoReadiness] = field(default_factory=dict)

    @property
    def on_track_count(self) -> int:
        return sum(1 for facet in self.facets if facet.on_track)

    @property
    def total(self) -> int:
        return len(self.facets)

    @property
    def certified_count(self) -> int:
        return sum(1 for facet in self.facets if facet.certified)

    @property
    def examined_count(self) -> int:
        return sum(1 for facet in self.facets if facet.label != "unexamined")

    @property
    def at_risk_count(self) -> int:
        return sum(1 for facet in self.facets if facet.at_risk)

    @property
    def attainment_fraction(self) -> float | None:
        """Mean per-facet progress toward target (clamped ratio), the headline %."""

        if not self.facets or self.target_recall <= 0:
            return None
        return sum(
            clamp(facet.predicted_at_horizon / self.target_recall) for facet in self.facets
        ) / len(self.facets)

    @property
    def predicted_recall_mean(self) -> float | None:
        if not self.facets:
            return None
        return sum(facet.predicted_at_horizon for facet in self.facets) / len(self.facets)

    @property
    def ready_current_mean(self) -> float | None:
        if not self.facets:
            return None
        return sum(facet.predicted_current for facet in self.facets) / len(self.facets)

    @property
    def demonstrated_count(self) -> int:
        return sum(1 for facet in self.facets if facet.demonstrated)

    @property
    def decay_estimated_count(self) -> int:
        return sum(1 for facet in self.facets if facet.decay_estimated)

    @property
    def held_flat_count(self) -> int:
        return sum(1 for facet in self.facets if not facet.decay_estimated)

    @property
    def attempts_remaining(self) -> int:
        return sum(
            facet.attempts_to_certify
            for facet in self.facets
            if facet.at_risk and facet.attempts_to_certify is not None
        )

    @property
    def attempts_remaining_is_partial(self) -> bool:
        """``attempts_remaining`` is an under-count, not the whole job.

        Two ways that happens, both meaning "at least this much": a facet whose
        count is unknowable (no supporting items, or a contract cell the current
        instrument pool cannot reach), and a facet whose count is a floor because
        the mass axis is satisfied while the attainment axis is not.
        """

        return any(
            facet.attempts_to_certify is None or facet.attempts_is_lower_bound
            for facet in self.facets
            if facet.at_risk
        )


@dataclass(frozen=True)
class FrontierEntry:
    facets: set[str]        # facet ids not on track for some active goal, for this LO
    goal_priority: float    # max priority among contributing active goals


@dataclass(frozen=True)
class GoalFrontier:
    by_lo: dict[str, FrontierEntry]
    active_goal_ids: list[str]   # active goals with a non-empty frontier
    quota_floor: float           # resolved queue-composition floor; 0.0 when no active goal has frontier


def resolve_goal_scope(
    vault: LoadedVault,
    goal: Goal,
    repository: Repository,
) -> dict[str, set[str]]:
    """``lo_id -> set of canonical facet ids`` in the goal's scope.

    An active LO whose concept is in ``goal.facet_scope.concepts`` contributes
    all of its (canonicalized) :func:`scope_facets`. Each explicit facet id in
    ``goal.facet_scope.facets`` is additionally attached to any active LO whose
    scope facets already contain it. LOs that end up with no facets are
    omitted.

    Scope reads ``scope_facets`` (blueprint ∪ measured), NOT ``required_facets``
    (measured only). A goal is normally set over the material the learner has
    not practiced yet — which is exactly the material with no authored items —
    so keying scope on authored items made the modal goal resolve to nothing and
    be created inert.
    """

    concept_scope = set(goal.facet_scope.concepts)
    explicit_facets = {vault.canonical_facet_id(str(facet)) for facet in goal.facet_scope.facets}
    scope: dict[str, set[str]] = {}
    for learning_object_id, learning_object in vault.learning_objects.items():
        if learning_object.status != "active":
            continue
        required = {
            vault.canonical_facet_id(str(facet))
            for facet in scope_facets(vault, learning_object_id, repository)
        }
        if not required:
            continue
        facets: set[str] = set()
        if learning_object.concept in concept_scope:
            facets |= required
        facets |= explicit_facets & required
        if facets:
            scope[learning_object_id] = facets
    return scope


def goal_material_gaps(
    vault: LoadedVault,
    goal: Goal,
    repository: Repository,
) -> list[dict[str, Any]]:
    """In-scope learning objects with no ACTIVE practice item to serve.

    Distinct from an uncovered concept: the learning object is real, active,
    blueprinted, and inside the goal's scope — there is simply nothing authored
    to practice on it yet. That makes it a *fillable gap* rather than a void,
    and it is the signal the wizard turns into a generate action (the named-LO,
    probe-gate-waived expansion path is the only one that works from zero).

    Returned in stable id order so a UI list does not reshuffle between polls.
    """

    scope = resolve_goal_scope(vault, goal, repository)
    item_states = repository.practice_item_states()
    active_counts: dict[str, int] = {}
    for item in vault.practice_items.values():
        # A diagnostic surface is not "something to practice": diagnostic_probe
        # items are single-use and reserved for diagnostic serving (never the
        # ordinary pool), and microprobes are ephemeral dialogue instances. An
        # LO whose only items are diagnostic still has a fillable practice gap.
        if item.practice_mode in ("diagnostic_probe", "diagnostic_microprobe"):
            continue
        state = item_states.get(item.id)
        if state is not None and not state.active:
            continue
        active_counts[item.learning_object_id] = (
            active_counts.get(item.learning_object_id, 0) + 1
        )
    gaps: list[dict[str, Any]] = []
    for learning_object_id in sorted(scope):
        if active_counts.get(learning_object_id):
            continue
        learning_object = vault.learning_objects.get(learning_object_id)
        if learning_object is None:
            continue
        gaps.append(
            {
                "learning_object_id": learning_object_id,
                "title": learning_object.title,
                "concept_id": learning_object.concept,
                "scope_facet_count": len(scope[learning_object_id]),
            }
        )
    return gaps


def _supporting_weight(vault: LoadedVault, item, facet_id: str) -> float:
    """The item's evidence weight for ``facet_id`` (0.0 when not a support)."""

    if item.evidence_weights:
        weights = {
            vault.canonical_facet_id(str(facet)): float(weight)
            for facet, weight in item.evidence_weights.items()
        }
    else:
        weights = {vault.canonical_facet_id(str(facet)): 1.0 for facet in item.evidence_facets}
    return max(weights.get(facet_id, 0.0), 0.0)


def _retention_ratio(
    vault: LoadedVault,
    learning_object_id: str,
    facet_id: str,
    *,
    now: datetime,
    horizon: datetime,
    item_states: dict[str, PracticeItemState],
    fsrs_weights: tuple[float, ...],
) -> tuple[float, bool]:
    """Evidence-weighted FSRS retention ratio (horizon vs now) for one facet.

    1.0 when no supporting item carries decay information — *no decay
    information*, which is not the same as *no decay*: we hold recall flat
    rather than inventing a curve.
    """

    numerator = 0.0
    weight_total = 0.0
    for item in vault.practice_items.values():
        if item.learning_object_id != learning_object_id:
            continue
        state = item_states.get(item.id)
        if state is not None and not state.active:
            continue
        weight = _supporting_weight(vault, item, facet_id)
        if weight <= 0.0:
            continue
        if state is None or state.stability is None:
            continue
        last_attempt = parse_utc(state.last_attempt_at)
        if last_attempt is None:
            continue
        horizon_days = (horizon - last_attempt).total_seconds() / 86400
        now_days = (now - last_attempt).total_seconds() / 86400
        baseline = max(retrievability(state.stability, now_days, fsrs_weights), 1e-6)
        retention_ratio = clamp(retrievability(state.stability, horizon_days, fsrs_weights) / baseline)
        numerator += weight * retention_ratio
        weight_total += weight
    if weight_total <= 0.0:
        return 1.0, False
    return numerator / weight_total, True


def _attempts_to_certify(
    facet_id: str,
    evidence_mass: float,
    mass_gain_by_facet: dict[str, list[float]],
    min_mass: float,
) -> int | None:
    """Invert the mass equation into a coarse fresh-attempt count (None = no items)."""

    gap = max(0.0, min_mass + 1e-6 - evidence_mass)
    if gap <= 0.0:
        return 0
    gains = mass_gain_by_facet.get(facet_id)
    if not gains:
        return None
    delta = _ASSUMED_FRESH_DISCOUNT * median(gains)
    if delta <= 0.0:
        return None
    return min(ceil(gap / delta), 99)


def unserved_contract_facets(vault: LoadedVault) -> dict[str, frozenset[str]]:
    """``lo_id -> facets whose contract the instrument pool cannot close``.

    Pure static analysis over vault content (:func:`analyze_contract_reachability`
    reads no attempts and no learner state), so it is safe to fold into a read
    model — but it walks every blueprint and compiles every rubric, so callers
    compute it **once per projection call** and pass it down rather than per LO.

    A facet appears here as soon as *one* of its required
    ``(facet, capability)`` cells on that LO is in :data:`_UNSERVED_VERDICTS`:
    the LO's hard components are conjunctive, so one uncloseable rung is enough
    to make "how many attempts until certified?" unanswerable.

    An LO with no authored contract contributes no cells and therefore never
    appears — legacy behaviour is unchanged byte-for-byte.
    """

    unserved: dict[str, set[str]] = {}
    for row in analyze_contract_reachability(vault).cells:
        if row.verdict not in _UNSERVED_VERDICTS:
            continue
        unserved.setdefault(row.cell.learning_object_id, set()).add(row.cell.facet_id)
    return {
        learning_object_id: frozenset(facets)
        for learning_object_id, facets in unserved.items()
    }


def _outstanding_attempts(
    facet_id: str,
    evidence_mass: float,
    mass_gain_by_facet: dict[str, list[float]],
    min_mass: float,
    *,
    at_risk: bool,
    certification_reachable: bool,
) -> tuple[int | None, bool]:
    """``(attempts_to_certify, is_lower_bound)`` for one facet.

    The raw inversion (:func:`_attempts_to_certify`) answers exactly one
    question — how much *evidence mass* is missing — and the goal surfaces render
    its answer as "the work outstanding". Two ways that reading is false, and
    both are corrected here rather than inside the inversion so the mass
    arithmetic stays a single honest thing:

    * the facet's contract cannot be reached by practice at all, so no number of
      attempts certifies it (``None``: unknowable, never a number);
    * the mass gate is already clear while the facet is still at risk on the
      attainment axis, where the inversion has nothing to say — a plain ``0``
      there reads as "done" for a facet that demonstrably is not, so report the
      floor (``1``) and flag the total as a lower bound.

    Facets that are not at risk are left exactly as the inversion found them:
    there is no outstanding work to describe.
    """

    attempts = _attempts_to_certify(facet_id, evidence_mass, mass_gain_by_facet, min_mass)
    if not at_risk:
        return attempts, False
    if not certification_reachable:
        return None, False
    if attempts == 0:
        return 1, True
    return attempts, False


def _lo_mass_gains(
    vault: LoadedVault,
    learning_object_id: str,
    item_states: dict[str, PracticeItemState],
) -> dict[str, list[float]]:
    """Per canonical facet id, the nominal mass gain of each active item covering it."""

    gains: dict[str, list[float]] = {}
    for item in vault.practice_items.values():
        if item.learning_object_id != learning_object_id:
            continue
        state = item_states.get(item.id)
        if state is not None and not state.active:
            continue
        gain_map = expected_facet_mass_gain(item, vault.rubric_for_item(item), vault.config.evidence)
        for facet, gain in gain_map.items():
            if gain <= 0.0:
                continue
            gains.setdefault(vault.canonical_facet_id(str(facet)), []).append(gain)
    return gains


def _facet_projections(
    vault: LoadedVault,
    repository: Repository,
    goal: Goal,
    *,
    now: datetime,
    horizon: datetime,
    item_states: dict[str, PracticeItemState],
    facet_states_by_lo: dict[str, list[FacetRecallState]],
    mastery_states: dict[str, MasteryState],
    fsrs_weights: tuple[float, ...],
    include_demonstration: bool = False,
    unserved_facets: Mapping[str, frozenset[str]] | None = None,
) -> list[FacetProjection]:
    scope = resolve_goal_scope(vault, goal, repository)
    # Static reachability is vault-wide and goal-independent; compute it at most
    # once per call (callers that project several goals hand the same map down).
    if unserved_facets is None:
        unserved_facets = unserved_contract_facets(vault)
    min_mass = vault.config.recall_coverage.min_facet_evidence_mass
    blend_count = vault.config.recall_coverage.facet_blend_evidence_count
    projections: list[FacetProjection] = []
    # §E2 claim coverage, memoized per LO and only consulted on the arm that can
    # reach ``claimed`` (nothing measured, nothing to pool) — a goal report spans
    # every in-scope LO and ``covering_learner_claim`` is a query apiece.
    claim_cache: dict[str, bool] = {}

    def _claim_present(learning_object_id: str) -> bool:
        cached = claim_cache.get(learning_object_id)
        if cached is None:
            cached = covering_learner_claim(vault, repository, learning_object_id) is not None
            claim_cache[learning_object_id] = cached
        return cached

    for learning_object_id in sorted(scope):
        # Keyed by canonical facet id; alias rows fold onto the canonical entry
        # (highest evidence mass wins, matching the aggregate's intent).
        recall_by_facet: dict[str, FacetRecallState] = {}
        for state in facet_states_by_lo.get(learning_object_id, []):
            if state.practice_item_id is not None:
                continue
            key = vault.canonical_facet_id(state.facet_id)
            existing = recall_by_facet.get(key)
            if existing is None or state.independent_evidence_mass > existing.independent_evidence_mass:
                recall_by_facet[key] = state
        uncertainty_by_facet = {
            vault.canonical_facet_id(state.facet_id): state
            for state in facet_uncertainty_states_for_lo(vault, repository, learning_object_id)
        }
        mastery = mastery_states.get(learning_object_id)
        mass_gain_by_facet = _lo_mass_gains(vault, learning_object_id, item_states)
        unserved_here = unserved_facets.get(learning_object_id, frozenset())
        for facet_id in sorted(scope[learning_object_id]):
            recall_state = recall_by_facet.get(facet_id)
            uncertainty_state = uncertainty_by_facet.get(facet_id)
            label = facet_state_label(facet_id, uncertainty_state, recall_state, min_mass)
            current_recall = recall_state.recall_mean if recall_state is not None else None
            evidence_mass = (
                max(recall_state.independent_evidence_mass, 0.0) if recall_state is not None else 0.0
            )
            retention, decay_estimated = _retention_ratio(
                vault,
                learning_object_id,
                facet_id,
                now=now,
                horizon=horizon,
                item_states=item_states,
                fsrs_weights=fsrs_weights,
            )
            projected_recall = current_recall * retention if current_recall is not None else None
            predicted_current = predicted_facet_recall(
                mastery.logit_mean if mastery is not None else None,
                mastery.evidence_count if mastery is not None else 0,
                current_recall,
                evidence_mass,
                blend_count,
            )
            predicted_at_horizon = clamp(predicted_current * retention)
            # Meas §B2: label the prediction that was already being rendered
            # unlabelled. Same ingredients as ``predicted_facet_recall`` above,
            # so the label cannot disagree with the number it qualifies.
            measurement_state = classify_measurement_state(
                evidence_mass=evidence_mass,
                min_evidence_mass=min_mass,
                mastery_evidence_count=mastery.evidence_count if mastery is not None else 0,
                claim_present=lambda: _claim_present(learning_object_id),  # noqa: B023  called within this iteration, before the loop rebinds it
            )
            certified = label == "solid"
            on_track = predicted_at_horizon >= goal.target_recall and label != "known_gap"
            certification_reachable = facet_id not in unserved_here
            attempts_to_certify, attempts_is_lower_bound = _outstanding_attempts(
                facet_id,
                evidence_mass,
                mass_gain_by_facet,
                min_mass,
                at_risk=not on_track or not certified,
                certification_reachable=certification_reachable,
            )
            learning_object = vault.learning_objects.get(learning_object_id)
            demonstration = (
                facet_demonstration(vault, repository, learning_object, facet_id)
                if include_demonstration and learning_object is not None
                else None
            )
            projections.append(
                FacetProjection(
                    learning_object_id=learning_object_id,
                    facet_id=facet_id,
                    label=label,
                    current_recall=current_recall,
                    projected_recall=projected_recall,
                    on_track=on_track,
                    predicted_current=predicted_current,
                    predicted_at_horizon=predicted_at_horizon,
                    evidence_mass=evidence_mass,
                    certified=certified,
                    attempts_to_certify=attempts_to_certify,
                    certification_reachable=certification_reachable,
                    attempts_is_lower_bound=attempts_is_lower_bound,
                    demonstrated=demonstration.demonstrated if demonstration else False,
                    required_capabilities=(
                        demonstration.required_capabilities if demonstration else ()
                    ),
                    demonstrated_capabilities=(
                        demonstration.demonstrated_capabilities if demonstration else ()
                    ),
                    demonstrated_from_legacy_default=(
                        demonstration.from_legacy_default if demonstration else False
                    ),
                    decay_estimated=decay_estimated,
                    measurement_state=measurement_state,
                )
            )
    return projections


def project_lo_blueprint_readiness(
    vault: LoadedVault,
    learning_object_id: str,
    facet_states: list[FacetRecallState],
    mastery: MasteryState | None,
    *,
    blend_count: float,
) -> LoReadiness | None:
    """Blueprint expected-performance readiness for one LO (§9.2), or None.

    The per-component predicted recall is the sanctioned mastery-blended
    ``predicted_facet_recall`` over the shared facet mean — capability-agnostic
    at launch (capability residuals ship off, §4.2/§18), so the LO EKF enters
    only as the prediction-only calibration residual, never as certification.
    """

    learning_object = vault.learning_objects.get(learning_object_id)
    if learning_object is None or not learning_object.blueprints:
        return None
    component_recall = blueprint_component_recall(vault, facet_states, mastery, blend_count=blend_count)
    slip = float(vault.config.evidence.blueprints.slip)
    return project_lo_readiness(learning_object, component_recall, slip=slip)


def blueprint_component_recall(
    vault: LoadedVault,
    facet_states: list[FacetRecallState],
    mastery: MasteryState | None,
    *,
    blend_count: float,
) -> Callable[[str, str], float]:
    """The per-component predicted recall a blueprint projection reads for one LO: the mastery-blended
    ``predicted_facet_recall`` over each facet's folded shared belief (``facet_state_reader``'s states for the LO).

    The one definition the goal screen's readiness and the exam-readiness report share, so they show one number
    for one blueprint."""

    recall_by_facet: dict[str, FacetRecallState] = {}
    for state in facet_states:
        if state.practice_item_id is not None:
            continue
        key = vault.canonical_facet_id(state.facet_id)
        existing = recall_by_facet.get(key)
        if existing is None or state.independent_evidence_mass > existing.independent_evidence_mass:
            recall_by_facet[key] = state

    def component_recall(facet: str, _capability: str) -> float:
        state = recall_by_facet.get(vault.canonical_facet_id(facet))
        facet_mean = state.recall_mean if state is not None else None
        facet_mass = max(state.independent_evidence_mass, 0.0) if state is not None else 0.0
        return predicted_facet_recall(
            mastery.logit_mean if mastery is not None else None,
            mastery.evidence_count if mastery is not None else 0,
            facet_mean,
            facet_mass,
            blend_count,
        )

    return component_recall


def _blueprint_readiness_by_lo(
    vault: LoadedVault,
    goal: Goal,
    repository: Repository,
    *,
    facet_states_by_lo: dict[str, list[FacetRecallState]],
    mastery_states: dict[str, MasteryState],
) -> dict[str, LoReadiness]:
    blend_count = vault.config.recall_coverage.facet_blend_evidence_count
    readiness: dict[str, LoReadiness] = {}
    for learning_object_id in sorted(resolve_goal_scope(vault, goal, repository)):
        lo_readiness = project_lo_blueprint_readiness(
            vault,
            learning_object_id,
            facet_states_by_lo.get(learning_object_id, []),
            mastery_states.get(learning_object_id),
            blend_count=blend_count,
        )
        if lo_readiness is not None:
            readiness[learning_object_id] = lo_readiness
    return readiness


def _horizon(vault: LoadedVault, goal: Goal, now: datetime) -> tuple[datetime | None, datetime]:
    due_at = parse_utc(goal.due_at)
    if due_at is not None:
        return due_at, due_at
    horizon = now + timedelta(days=vault.config.goals.default_projection_horizon_days)
    return None, horizon


def goal_report(
    vault: LoadedVault,
    repository: Repository,
    goal: Goal,
    *,
    clock: Clock | None = None,
) -> GoalReport:
    now = (clock or SystemClock()).now().astimezone(UTC)
    due_at, horizon = _horizon(vault, goal, now)
    item_states = repository.practice_item_states()
    facet_states_by_lo = read_facet_states_by_lo(vault, repository)
    mastery_states = repository.mastery_states()
    fsrs_weights = resolve_fsrs_weights(repository)
    facets = _facet_projections(
        vault,
        repository,
        goal,
        now=now,
        horizon=horizon,
        item_states=item_states,
        facet_states_by_lo=facet_states_by_lo,
        mastery_states=mastery_states,
        fsrs_weights=fsrs_weights,
        include_demonstration=True,
    )
    return GoalReport(
        goal_id=goal.id,
        target_recall=goal.target_recall,
        due_at=due_at,
        horizon=horizon,
        facets=facets,
        blueprint_readiness_by_lo=_blueprint_readiness_by_lo(
            vault,
            goal,
            repository,
            facet_states_by_lo=facet_states_by_lo,
            mastery_states=mastery_states,
        ),
    )


def facet_projections_at(
    vault: LoadedVault,
    repository: Repository,
    goal: Goal,
    at: datetime,
    *,
    clock: Clock | None = None,
    include_demonstration: bool = False,
) -> list[FacetProjection]:
    """Per-facet do-nothing projection to ``at`` (the horizon overridden).

    Shared read helper: ``projected_ready_mean_at`` and the F7 welcome-back /
    decay-pressure surfaces all need per-facet ``predicted_at_horizon`` at an
    arbitrary future instant, not just the goal's own horizon.
    """

    now = (clock or SystemClock()).now().astimezone(UTC)
    return _facet_projections(
        vault,
        repository,
        goal,
        now=now,
        horizon=at.astimezone(UTC),
        item_states=repository.practice_item_states(),
        facet_states_by_lo=read_facet_states_by_lo(vault, repository),
        mastery_states=repository.mastery_states(),
        fsrs_weights=resolve_fsrs_weights(repository),
        include_demonstration=include_demonstration,
    )


def projected_ready_mean_at(
    vault: LoadedVault,
    repository: Repository,
    goal: Goal,
    at: datetime,
    *,
    clock: Clock | None = None,
) -> tuple[float | None, int, int]:
    """Do-nothing Ready mean at ``at`` using only facets with FSRS support.

    Held-flat facets are disclosed in coverage but deliberately excluded from
    the curve: no decay information is not evidence of no decay.
    """

    facets = facet_projections_at(vault, repository, goal, at, clock=clock)
    estimated = [facet.predicted_at_horizon for facet in facets if facet.decay_estimated]
    return (
        sum(estimated) / len(estimated) if estimated else None,
        len(estimated),
        sum(1 for facet in facets if not facet.decay_estimated),
    )


def _quota_floor_for_goal(goal: Goal, config, now: datetime) -> float:
    scheduler = config.scheduler
    floor_min = scheduler.goal_quota_floor_min
    floor_max = scheduler.goal_quota_floor_max
    ramp_days = scheduler.goal_quota_ramp_days
    due_at = parse_utc(goal.due_at)
    if due_at is None:
        return floor_min
    remaining_days = (due_at - now).total_seconds() / 86400
    if remaining_days <= 0:
        return floor_max
    ramp = clamp((ramp_days - remaining_days) / ramp_days) if ramp_days else 1.0
    return floor_min + (floor_max - floor_min) * ramp


def build_goal_frontier(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None = None,
    item_states: dict[str, PracticeItemState] | None = None,
    facet_states_by_lo: dict[str, list[FacetRecallState]] | None = None,
    mastery_states: dict[str, MasteryState] | None = None,
) -> GoalFrontier:
    now = (clock or SystemClock()).now().astimezone(UTC)
    if item_states is None:
        item_states = repository.practice_item_states()
    if facet_states_by_lo is None:
        facet_states_by_lo = read_facet_states_by_lo(vault, repository)
    if mastery_states is None:
        mastery_states = repository.mastery_states()
    fsrs_weights = resolve_fsrs_weights(repository)
    # Goal-independent static analysis: one pass for every active goal below.
    unserved_facets = unserved_contract_facets(vault)

    by_lo: dict[str, FrontierEntry] = {}
    active_goal_ids: list[str] = []
    quota_floor = 0.0
    for goal in vault.goals:
        if goal.status != "active":
            continue
        _, horizon = _horizon(vault, goal, now)
        projections = _facet_projections(
            vault,
            repository,
            goal,
            now=now,
            horizon=horizon,
            item_states=item_states,
            facet_states_by_lo=facet_states_by_lo,
            mastery_states=mastery_states,
            fsrs_weights=fsrs_weights,
            unserved_facets=unserved_facets,
        )
        # Frontier keeps every facet needing work on either axis: unattained
        # (predicted below target) or unattained certification (mass gate) —
        # so the scheduler still drives certified-but-unattained and
        # attained-but-uncertified facets alike.
        at_risk = [projection for projection in projections if projection.at_risk]
        if not at_risk:
            continue
        active_goal_ids.append(goal.id)
        quota_floor = max(quota_floor, _quota_floor_for_goal(goal, vault.config, now))
        for projection in at_risk:
            existing = by_lo.get(projection.learning_object_id)
            if existing is None:
                by_lo[projection.learning_object_id] = FrontierEntry(
                    facets={projection.facet_id},
                    goal_priority=goal.priority,
                )
            else:
                by_lo[projection.learning_object_id] = FrontierEntry(
                    facets=existing.facets | {projection.facet_id},
                    goal_priority=max(existing.goal_priority, goal.priority),
                )
    return GoalFrontier(by_lo=by_lo, active_goal_ids=active_goal_ids, quota_floor=quota_floor)
