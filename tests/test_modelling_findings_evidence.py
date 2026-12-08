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


@pytest.mark.xfail(strict=True, reason=(
    "observation 17: a bounded-trust clarification that disagrees with the grade stores a shared_certainty_lcb above "
    "the certainty of the posterior it stores (0.495 against 0.294; the grade's own certainty was 0.696), so the "
    "epistemic factor lcb/certainty clips to 1"))
def test_17_an_adjudicated_lower_bound_never_exceeds_its_posteriors_certainty(tmp_path):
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


@pytest.mark.xfail(strict=True, reason=(
    "observation 18: record_schedule_refusal_receipt stamps COLDNESS_RECEIPT_VERSION (coldness_receipt_v4) where "
    "every other receipt written at the head carries receipt_version(vault) (coldness_receipt_v5)"))
def test_18_a_schedule_refusal_receipt_carries_the_version_its_vault_writes(tmp_path):
    paths = create_basic_vault(tmp_path / "vault")
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    receipt = record_schedule_refusal_receipt(
        repository, opportunity={"id": "mo_refused", "lane": "repair_cold_retry", "policy_version": "p"},
        decision="refused", reason="no_unseen_item")
    assert receipt is not None
    assert receipt["receipt_version"] == receipt_version(vault)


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
