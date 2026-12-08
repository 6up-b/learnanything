"""Exam-readiness-by-task-family report (source-ingestion §15).

    declared blueprint distribution (exam profiles + blueprint weights)
      ×  facet-capability state (KM2 certification ledger + a KM §9.2 projection)
      per task family,
    with exam-calibration Brier overlays where practice-exam data exists.

The display rule (KM §9.6) is honoured: every row is labelled with a clear
Ready-vs-Demonstrated split — Ready is the projected success probability (predicted
performance), Demonstrated is the certification-ledger credit (evidence actually
banked). We never blend them into one number.

**ING M8 — fully calibrated.** On top of the M7 lightweight table this computes,
Monte-Carlo-free, a predicted SCORE DISTRIBUTION per blueprint family: modelling a
family as ``n`` independent Bernoulli tasks with success probability ``p`` gives an
analytic mean ``p`` and variance ``p(1-p)/n``; the whole-exam predicted score is the
weight-normalized aggregate ``S = Σ wᵢ·pᵢ`` with ``Var(S) = Σ wᵢ²·pᵢ(1-pᵢ)/nᵢ``. That
predicted distribution is overlaid — clearly labelled, never blended — with the
practice-exam Brier calibration from ``exam_calibration.py`` when data exists, so the
learner sees predicted-vs-demonstrated AND how well past predictions held up. Both
the LIGHTWEIGHT M7 table and the M8 distribution are deterministic and add zero
provider tokens (KM §12.9).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from math import sqrt
from typing import Any

from learnloop.goals.certification import is_demonstrated_credit
from learnloop.goals.goal_projection import blueprint_component_recall
from learnloop.learner.facet_state_reader import CanonicalFacetStateReader, facet_recall_states_for_lo

from learnloop.db.repositories import Repository
from learnloop.learner.blueprint_projection import project_blueprint
from learnloop.vault.models import LoadedVault

LOG = logging.getLogger(__name__)

# Ledger credit at/above which a (facet, capability) counts as Demonstrated.


@dataclass
class TaskFamilyReadiness:
    task_family: str
    weight: float
    normalized_weight: float
    learning_object_ids: list[str] = field(default_factory=list)
    ready: float | None = None            # projected P(success) — predicted performance
    demonstrated_fraction: float = 0.0    # ledger-certified share — evidence banked
    facet_capabilities: list[dict[str, Any]] = field(default_factory=list)
    calibration: dict[str, Any] | None = None
    # ING M8: analytic predicted score distribution for this family.
    predicted: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "task_family": self.task_family,
            "weight": self.weight,
            "normalized_weight": self.normalized_weight,
            "learning_object_ids": list(self.learning_object_ids),
            "ready": self.ready,
            "demonstrated_fraction": self.demonstrated_fraction,
            "facet_capabilities": list(self.facet_capabilities),
            "calibration": self.calibration,
            "predicted": self.predicted,
        }


@dataclass
class ExamReadinessReport:
    subject_id: str | None
    rows: list[TaskFamilyReadiness] = field(default_factory=list)
    has_calibration: bool = False
    # ING M8: whole-exam predicted score distribution (mean/variance/std) and the
    # weight-normalized demonstrated fraction, reported side by side (never blended).
    predicted_score: dict[str, Any] | None = None
    demonstrated_score: float | None = None
    #: The pooled practice-exam calibration (``brier``, ``sample``) when exam predictions were scored; each row carries
    #: the same dict (the rows' ``calibration`` is what the report's dict serializes).
    calibration: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "subject_id": self.subject_id,
            "display_rule": "ready_vs_demonstrated",
            "rows": [row.as_dict() for row in self.rows],
            "has_calibration": self.has_calibration,
            "predicted_score": self.predicted_score,
            "demonstrated_score": self.demonstrated_score,
        }


def _recipe_component_groups(blueprint) -> list[list[tuple[str, str]]]:
    """The blueprint's requirement slots, each as the cells that can fill it.

    ``all_of`` and ``integration`` are one-cell slots (conjunctive); an
    ``any_of`` list is ONE slot filled by any of its alternatives, matching the
    max-over-alternatives semantics ``project_blueprint`` projects the same
    blueprint with in this function. Counting alternatives as separate required
    slots would report a blueprint as less demonstrated than its own readiness
    model says it is.
    """

    groups: list[list[tuple[str, str]]] = []
    for recipe in blueprint.recipes or []:
        for comp in recipe.all_of or []:
            groups.append([(comp.facet, comp.capability)])
        alternatives = [(comp.facet, comp.capability) for comp in recipe.any_of or []]
        if alternatives:
            groups.append(alternatives)
        if recipe.integration is not None:
            groups.append([(recipe.integration.facet, recipe.integration.capability)])
    return groups


def exam_readiness_report(
    vault: LoadedVault,
    repository: Repository,
    *,
    subject_id: str | None = None,
    exam_profile: dict[str, Any] | None = None,
    total_exam_items: int | None = None,
) -> ExamReadinessReport:
    """Build the deterministic exam-readiness table + predicted score distribution (§15).

    No LLM. ``total_exam_items`` (optional) sizes each family's Bernoulli item count
    ``nᵢ = max(1, round(normalized_weightᵢ · total_exam_items))`` so the per-family
    variance ``p(1-p)/n`` tightens as the exam allots more items to a family; absent
    it, each family is one representative task (``n = 1``)."""

    # Certification ledger (Demonstrated) keyed by (facet, capability).
    ledger: dict[tuple[str, str], float] = {}
    for row in repository.facet_capability_evidence_all():
        ledger[(row.facet_id, row.capability)] = row.certification_credit

    # Ready reads each LO's facets as the goal screen does (``goal_projection.blueprint_component_recall``): the
    # shared reader's fold of a facet's capability rows (Beta pseudo-counts add, merges resolved), blended with the
    # LO's mastery, so one blueprint shows one Ready number on both screens.
    reader = CanonicalFacetStateReader(vault, repository)
    mastery_states = repository.mastery_states()
    blend_count = vault.config.recall_coverage.facet_blend_evidence_count

    slip = float(vault.config.evidence.blueprints.slip)
    # Representative task for LO/blueprint readiness is treated as constructed
    # response (KM §9.2): guess floor 0. Item-level projections pass a format floor.
    guess = 0.0

    profile_weights = (exam_profile or {}).get("task_families") if exam_profile else None

    rows: list[TaskFamilyReadiness] = []
    for lo_id, lo in sorted(vault.learning_objects.items()):
        if subject_id is not None and subject_id not in (lo.subjects or []):
            continue
        if not lo.blueprints:
            continue
        component_recall = blueprint_component_recall(
            vault, facet_recall_states_for_lo(vault, repository, lo_id, reader=reader), mastery_states.get(lo_id),
            blend_count=blend_count)
        for blueprint in lo.blueprints:
            projection = project_blueprint(blueprint, component_recall, slip=slip, guess=guess)
            groups = _recipe_component_groups(blueprint)
            facet_caps: list[dict[str, Any]] = []
            demonstrated = 0
            for group in groups:
                group_demonstrated = False
                for facet, capability in group:
                    credit = ledger.get((vault.canonical_facet_id(facet), capability), 0.0)
                    is_demo = is_demonstrated_credit(credit)
                    group_demonstrated = group_demonstrated or is_demo
                    facet_caps.append(
                        {
                            "facet": facet,
                            "capability": capability,
                            "demonstrated": is_demo,
                            "certification_credit": round(credit, 3),
                            "recall_mean": round(component_recall(facet, capability), 3),
                        }
                    )
                demonstrated += 1 if group_demonstrated else 0
            # task family: derive from the exam-profile weighting when present, else
            # the blueprint id (the blueprint IS the task family proxy in v2).
            task_family = blueprint.id
            weight = blueprint.weight
            if profile_weights:
                # blend the declared exam distribution in by matching lo/blueprint id.
                weight = float(profile_weights.get(blueprint.id, blueprint.weight))
            rows.append(
                TaskFamilyReadiness(
                    task_family=task_family,
                    weight=weight,
                    normalized_weight=0.0,
                    learning_object_ids=[lo_id],
                    ready=projection.success_probability,
                    demonstrated_fraction=(demonstrated / len(groups)) if groups else 0.0,
                    facet_capabilities=facet_caps,
                )
            )

    total_weight = sum(max(r.weight, 0.0) for r in rows)
    for row in rows:
        row.normalized_weight = (row.weight / total_weight) if total_weight > 0 else 0.0

    # ING M8: analytic predicted score distribution per family and aggregate.
    # Family score ~ mean p, variance p(1-p)/n (n independent Bernoulli tasks).
    agg_mean = 0.0
    agg_variance = 0.0
    demonstrated_score = 0.0
    for row in rows:
        p = row.ready if row.ready is not None else 0.0
        if total_exam_items is not None:
            n_items = max(1, round(row.normalized_weight * total_exam_items))
        else:
            n_items = 1
        variance = p * (1.0 - p) / n_items
        row.predicted = {
            "mean": round(p, 4),
            "variance": round(variance, 6),
            "std": round(sqrt(variance), 4),
            "n_items": n_items,
        }
        agg_mean += row.normalized_weight * p
        agg_variance += (row.normalized_weight ** 2) * variance
        demonstrated_score += row.normalized_weight * row.demonstrated_fraction

    report = ExamReadinessReport(subject_id=subject_id, rows=rows)
    if rows:
        report.predicted_score = {
            "mean": round(agg_mean, 4),
            "variance": round(agg_variance, 6),
            "std": round(sqrt(agg_variance), 4),
        }
        report.demonstrated_score = round(demonstrated_score, 4)

    # Calibration overlay where practice-exam data exists (Brier, exam_calibration). The item table counts its
    # pairs as ``n``. It is the whole vault's item calibration, pooled over every past exam prediction: the same
    # overlay on every row, never a per-family number.
    try:
        from learnloop.goals.exam_calibration import calibration_report

        calib = calibration_report(vault, repository)
        items = (calib or {}).get("items", {}) if calib else {}
        if items and int(items.get("n") or 0) > 0:
            report.has_calibration = True
            report.calibration = {"brier": items.get("brier"), "sample": int(items["n"])}
            for row in report.rows:
                row.calibration = dict(report.calibration)
    except Exception:  # an optional overlay: the table stands without it, and the log says why
        LOG.warning("exam readiness: the calibration overlay was not read", exc_info=True)

    return report
