"""Modelling-paper observations 15, 17, 18 and 19: misconception resolution, adjudicated certainty, schedule-refusal
receipts and the Bayesian surprise. Triage: ``docs/reviews/modelling-paper-findings-triage.md`` sections 15 to 19.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from math import log

import pytest

from learnloop.attempts import grader_calibration as gc
from learnloop.attempts.coldness_receipt import receipt_version, record_schedule_refusal_receipt
from learnloop.attempts.grade_resolution import append_adjudication
from learnloop.attempts.surprise import compute_surprise
from learnloop.config.schema import LearnLoopConfig
from learnloop.db.repositories import MasteryState, Repository
from learnloop.diagnosis.misconceptions import misconception_posterior
from learnloop.learner.mastery import MasteryObservation, predicted_logit_variance, update_mastery
from learnloop.vault.loader import load_vault

from tests.held_grade_evidence_helpers import T, _graded_apply, _held_apply, attempt_grade_held
from tests.helpers import create_basic_vault
from tests.modelling_findings_helpers import discriminating, registry_misconception
from tests.route_rules_in_grader_helpers import ITEM
from tests.split_live_helpers import split_vault


@pytest.mark.xfail(strict=True, reason=(
    "observation 15: misconception_posterior reads a held grade (no error event: a held grade writes none) as a "
    "clean answer on a discriminating item and multiplies the odds by (1-sens)/spec: severity 0.7 falls to 0.197"))
def test_15_a_held_grade_leaves_a_misconceptions_posterior_where_it_was(tmp_path):
    _paths, vault, repository = split_vault(tmp_path)
    learning_object_id = vault.practice_items[ITEM].learning_object_id
    concept = vault.learning_objects[learning_object_id].concept
    misconception_id = registry_misconception(repository, learning_object_id=learning_object_id, concept_id=concept,
                                              severity=0.7, at=T - timedelta(minutes=1))
    repository.upsert_item_misconception_discrimination(discriminating(misconception_id, ITEM))
    before = misconception_posterior(vault, repository, repository.misconception(misconception_id))
    result = _held_apply(vault, repository, ITEM, {"setup": 0.0, "result": 0.0}, attempt_id="att_held", when=T)
    assert attempt_grade_held(repository, result.attempt_id)  # no evidence anywhere (held_grades)
    after = misconception_posterior(vault, repository, repository.misconception(misconception_id))
    assert after == pytest.approx(before, abs=1e-12)


def test_17_an_adjudicated_lower_bound_never_exceeds_its_posteriors_certainty(tmp_path):
    """Observation 17: before landing 2 a bounded-trust clarification that disagrees with the grade stored a
    ``shared_certainty_lcb`` of 0.495 above its posterior's certainty 0.294 (the grade's own was 0.696)."""

    _paths, vault, repository = split_vault(tmp_path)
    graded = _graded_apply(vault, repository, ITEM, {"setup": 2.0, "result": 2.0}, attempt_id="att_graded", when=T)
    observation = repository.observation_by_attempt(graded.attempt_id)
    head = repository.active_interpretation_for_observation(observation["id"])
    posterior = json.loads(head["response_posterior_json"])
    least_likely = min(posterior, key=posterior.get)
    raw = repository.raw_grade_events_for_observation(observation["id"])
    append_adjudication(repository, observation_id=observation["id"],
                        administration_id=observation["administration_id"], reviewed_raw_event_ids=[raw[-1]["id"]],
                        adjudicator_source="learner_clarification", resolved_class=least_likely, vault=vault)
    adjudicated = repository.active_interpretation_for_observation(observation["id"])
    certainty = gc.certainty(json.loads(adjudicated["response_posterior_json"]))
    assert float(adjudicated["shared_certainty_lcb"]) <= certainty + 1e-12, (
        float(adjudicated["shared_certainty_lcb"]), certainty, gc.certainty(posterior))


def test_18_a_schedule_refusal_receipt_carries_the_version_its_vault_writes(tmp_path):
    """Observation 18: before the fix a refusal written at the head carried ``coldness_receipt_v4`` (the constant)
    where every other receipt carried ``receipt_version(vault)``, ``coldness_receipt_v5``."""

    paths = create_basic_vault(tmp_path / "vault")
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    receipt = record_schedule_refusal_receipt(
        repository, vault=vault, opportunity={"id": "mo_refused", "lane": "repair_cold_retry", "policy_version": "p"},
        decision="refused", reason="no_unseen_item")
    assert receipt is not None
    assert receipt["receipt_version"] == receipt_version(vault) == "coldness_receipt_v5"


@pytest.mark.xfail(strict=True, reason=(
    "observation 19: the Bayesian surprise is KL(posterior || undrifted prior) while the update ran from the drifted "
    "P_pred: a miss 100 days after the last evidence (mu 1.5, P 0.5) scores 1.2817 nats against 0.3443 from P_pred"))
def test_19_the_bayesian_surprise_is_the_mastery_updates_kl():
    config = LearnLoopConfig()
    observed = datetime(2026, 5, 16, 12, tzinfo=UTC)
    last = (observed - timedelta(days=100)).isoformat().replace("+00:00", "Z")
    prior = MasteryState(learning_object_id="lo", logit_mean=1.5, logit_variance=0.5, evidence_count=5,
                         last_evidence_at=last, algorithm_version="t", updated_at=last)
    observation = MasteryObservation(rubric_score=0, max_points=4, evidence_coverage=1.0, hint_dampening=1.0,
                                     grader_confidence=1.0, attempt_type="independent_attempt", observed_at=observed)
    posterior = update_mastery(prior, observation, config.mastery, "t", item_a=1.0, item_b=0.0)
    surprise = compute_surprise(prior=prior, posterior=posterior, observation=observation, observed_error_type=None,
                                prior_active_errors=[], config=config)
    p_pred = predicted_logit_variance(prior, observation, config.mastery)  # what the update started from
    q = posterior.logit_variance
    update_kl = 0.5 * (log(p_pred / q) + q / p_pred + (prior.logit_mean - posterior.logit_mean) ** 2 / p_pred - 1.0)
    assert surprise.bayesian_surprise == pytest.approx(update_kl, abs=1e-9)


_MC_ITEM = "pi_svd_mc_001"


def _with_choice_item(paths, repository):
    """A multiple-choice item whose correct option is C: an option-letter answer takes the deterministic grade."""

    from learnloop.substrate.state_sync import sync_vault_state
    from learnloop.vault.yaml_io import write_yaml

    from tests.diagnosis_split_helpers import _item

    payload = _item(_MC_ITEM, "lo_svd_compute",
                    "Which factor of A = U Sigma V^T is transposed?\nA. U\nB. Sigma\nC. V\nD. none",
                    "C", ["recall"], [("correct_selection", 4)], "svd_mc")
    payload["practice_mode"] = "multiple_choice"
    write_yaml(paths.practice_item_path("linear-algebra", _MC_ITEM), payload)
    vault = load_vault(paths.root)
    sync_vault_state(vault, repository)
    return vault


def test_d5_a_deterministic_grade_goes_through_the_calibration_channel(tmp_path):
    """D5 (MP-27), decided by the owner on 2026-12-08 ("dont exempt"): a deterministic option-letter grade is not
    exempt from the calibration-channel discount. Certification reads it through the heuristic channel (provider
    ``deterministic`` resolves to the global prior), so a correct pick banks 0.696 of its attempt mass, like any grade.
    Until the decision this test was a strict xfail asserting the whole mass (the exemption the old records claimed)."""

    from types import SimpleNamespace

    from learnloop.attempts.attempts import SelfGradeInput, complete_attempt_with_ai_fallback
    from learnloop.attempts.evidence import attempt_evidence_mass
    from learnloop.substrate.canonical_projection import p0_effective_evidence_mass

    from tests.stuck_prompt_helpers import _draft

    paths, _vault, repository = split_vault(tmp_path)
    vault = _with_choice_item(paths, repository)
    result = complete_attempt_with_ai_fallback(
        vault, repository, _draft("C", item_id=_MC_ITEM, stuck=False),
        SelfGradeInput(criterion_points={"correct_selection": 0}, confidence=2),
        runtime=SimpleNamespace(ready=False, status="codex_missing"), ai_client=None)
    assert (result.grading_source, result.rubric_score) == ("deterministic", 4)
    observation = repository.observation_by_attempt(result.attempt_id)
    head = repository.active_interpretation_for_observation(observation["id"])
    mass = attempt_evidence_mass("independent_attempt", vault.config.evidence)
    banked = p0_effective_evidence_mass(repository, interpretation=head, attempt_type_mass=mass)
    assert banked == pytest.approx(0.6957788023483953 * mass), (banked, mass)
    assert banked < mass


def test_c6_an_adjudications_certainty_discount_is_its_posteriors_certainty(tmp_path):
    """C6 (MP-34): before landing 2 the adjudicated row stored the trust-blended 0.495 as ``certainty_discount`` where
    every other interpretation stores its own posterior's certainty (0.294 here)."""

    _paths, vault, repository = split_vault(tmp_path)
    graded = _graded_apply(vault, repository, ITEM, {"setup": 2.0, "result": 2.0}, attempt_id="att_graded", when=T)
    observation = repository.observation_by_attempt(graded.attempt_id)
    head = repository.active_interpretation_for_observation(observation["id"])
    posterior = json.loads(head["response_posterior_json"])
    raw = repository.raw_grade_events_for_observation(observation["id"])
    append_adjudication(repository, observation_id=observation["id"],
                        administration_id=observation["administration_id"], reviewed_raw_event_ids=[raw[-1]["id"]],
                        adjudicator_source="learner_clarification", resolved_class=min(posterior, key=posterior.get),
                        vault=vault)
    adjudicated = repository.active_interpretation_for_observation(observation["id"])
    assert float(adjudicated["certainty_discount"]) == pytest.approx(
        gc.certainty(json.loads(adjudicated["response_posterior_json"])), abs=1e-9)


def test_17_the_invariant_moves_no_certification_mass(tmp_path):
    """Landing 2's write-time invariant changes only the stored columns of a new adjudicated row: the certification
    mass of that row equals the mass the old blended lower bound gave (``m·min(c, c_LCB)``, the epistemic factor
    clipped at 1), so no credit moves."""

    from learnloop.substrate.canonical_projection import p0_effective_evidence_mass

    _paths, vault, repository = split_vault(tmp_path)
    graded = _graded_apply(vault, repository, ITEM, {"setup": 2.0, "result": 2.0}, attempt_id="att_graded", when=T)
    observation = repository.observation_by_attempt(graded.attempt_id)
    head = repository.active_interpretation_for_observation(observation["id"])
    base = json.loads(head["response_posterior_json"])
    raw = repository.raw_grade_events_for_observation(observation["id"])
    append_adjudication(repository, observation_id=observation["id"],
                        administration_id=observation["administration_id"], reviewed_raw_event_ids=[raw[-1]["id"]],
                        adjudicator_source="learner_clarification", resolved_class=min(base, key=base.get),
                        vault=vault)
    new_row = dict(repository.active_interpretation_for_observation(observation["id"]))
    posterior = json.loads(new_row["response_posterior_json"])
    blended = 0.5 * gc.certainty(posterior) + 0.5 * gc.certainty(base)  # what the row stored before landing 2
    assert float(new_row["shared_certainty_lcb"]) == pytest.approx(gc.certainty(posterior), abs=1e-12)
    assert gc.certainty(posterior) < blended
    old_row = {**new_row, "shared_certainty_lcb": blended, "certainty_discount": blended}
    as_now = p0_effective_evidence_mass(repository, interpretation=new_row, attempt_type_mass=1.0)
    as_before = p0_effective_evidence_mass(repository, interpretation=old_row, attempt_type_mass=1.0)
    assert as_now == as_before == pytest.approx(gc.certainty(posterior))
