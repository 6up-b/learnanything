"""Outside-assessment defects D3 and D4 (``docs/reviews/modelling-assessment-adjudication-2026-12-08.md``): two readers
of the FSRS history that count attempts the live schedule never reviewed.

The live review (``attempts.attempts``: ``reviewed = not held and not variant_request and
causal_activity.eligible_for_fsrs``) skips a primed attempt (a repair activity), a diagnostic administration and,
from the evidence reading fixes (mvp-0.61, K5-8), a request for an easier or harder variant. Triage:
``docs/reviews/modelling-paper-findings-triage.md``, "From the outside assessment".
"""

from __future__ import annotations

from contextlib import closing
from dataclasses import replace
from datetime import timedelta

import pytest

from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.params.fitted_params import resolve_fsrs_weights
from learnloop.scheduling.intent.recall_targets import load_anchors
from learnloop.scheduling.review_log import (
    ReviewLog,
    predicted_retrievability_by_attempt,
    reconstruct_review_log,
)
from learnloop.vault.loader import load_vault

from tests.helpers import NOW, create_basic_vault

ITEM = "pi_svd_define_001"
LO = "lo_svd_definition"


def _iso(days: float) -> str:
    return (NOW + timedelta(days=days)).isoformat().replace("+00:00", "Z")


def _attempt(repository: Repository, attempt_id: str, *, days: float, attempt_type: str = "independent_attempt",
             primed: bool = False, score: int = 4) -> None:
    repository.insert_practice_attempt({
        "id": attempt_id, "practice_item_id": ITEM, "learning_object_id": LO, "practice_mode": "short_answer",
        "attempt_type": attempt_type, "rubric_score": score, "correctness": score / 4.0, "primed": primed,
        "hints_used": 0, "created_at": _iso(days), "updated_at": _iso(days),
    })


def _vault(tmp_path):
    paths = create_basic_vault(tmp_path / "vault")
    return load_vault(paths.root), Repository(paths.sqlite_path)


@pytest.mark.xfail(strict=True, reason=(
    "D3: review_log_from_attempts marks only held grades applies_review = False; a primed attempt and a diagnostic "
    "administration, which the live schedule never reviews, are chained as reviews (applies_review True, True), so "
    "the FSRS fitter and the router's outcome replayer train on a state chain the schedule never had"))
def test_d3_the_review_log_applies_no_review_where_the_live_schedule_applied_none(tmp_path):
    vault, repository = _vault(tmp_path)
    _attempt(repository, "a1_review", days=0)
    _attempt(repository, "a2_primed", days=3, primed=True)
    _attempt(repository, "a3_probe", days=6, attempt_type="diagnostic_probe")
    _attempt(repository, "a4_review", days=12)
    log = reconstruct_review_log(vault, repository)
    applies = {observation.attempt_id: observation.applies_review for observation in log.sequences[ITEM]}
    assert applies == {"a1_review": True, "a2_primed": False, "a3_probe": False, "a4_review": True}


def test_d3_what_the_extra_reviews_do_to_the_chained_prediction(tmp_path):
    """Illustration for the triage: the retrievability the outcome replayer predicts at the last review, with the two
    unreviewed attempts chained (as built) and skipped (as the live schedule did)."""

    vault, repository = _vault(tmp_path)
    _attempt(repository, "a1_review", days=0)
    _attempt(repository, "a2_primed", days=3, primed=True)
    _attempt(repository, "a3_probe", days=6, attempt_type="diagnostic_probe")
    _attempt(repository, "a4_review", days=12)
    log = reconstruct_review_log(vault, repository)
    weights = resolve_fsrs_weights(repository)
    as_built = predicted_retrievability_by_attempt(log, weights)["a4_review"]
    live = ReviewLog(
        sequences={ITEM: [replace(o, applies_review=o.attempt_id in {"a1_review", "a4_review"})
                          for o in log.sequences[ITEM]]},
        total_reviews=log.total_reviews, data_through=log.data_through, skipped_attempts=log.skipped_attempts)
    as_live = predicted_retrievability_by_attempt(live, weights)["a4_review"]
    assert (round(as_built, 4), round(as_live, 4)) == (0.9852, 0.9207)


@pytest.mark.xfail(strict=True, reason=(
    "D4: anchors_from_attempts takes a K5-8 variant request (a self_report attempt a rung_variant_requests row names) "
    "as the item's FSRS anchor, though from mvp-0.61 the request leaves the forgetting clock and due date as they were"))
def test_d4_a_variant_request_is_not_the_items_anchor(tmp_path):
    _vault_unused, repository = _vault(tmp_path)
    _attempt(repository, "a1_review", days=0)
    _attempt(repository, "a2_variant_request", days=6, attempt_type="self_report", score=2)
    repository.insert_rung_variant_request({
        "source_practice_item_id": ITEM, "learning_object_id": LO, "direction": "easier",
        "source_waypoint_slug": "w1", "target_waypoint_slug": "w0", "target_rung_json": "{}",
        "attempt_id": "a2_variant_request",
    })
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        anchors = load_anchors(connection)
    assert anchors[ITEM] == (_iso(0), "a1_review")


@pytest.mark.xfail(strict=True, reason=(
    "C3 (plan review): review_log_from_attempts restarts the item's elapsed clock at a variant request, which from "
    "mvp-0.61 keeps last_attempt_at as it was; the next review is chained at 6 days instead of 12"))
def test_c3_a_variant_request_does_not_restart_the_elapsed_clock(tmp_path):
    vault, repository = _vault(tmp_path)
    _attempt(repository, "a1_review", days=0)
    _attempt(repository, "a2_variant_request", days=6, attempt_type="self_report", score=2)
    repository.insert_rung_variant_request({
        "source_practice_item_id": ITEM, "learning_object_id": LO, "direction": "easier",
        "source_waypoint_slug": "w1", "target_waypoint_slug": "w0", "target_rung_json": "{}",
        "attempt_id": "a2_variant_request",
    })
    _attempt(repository, "a3_review", days=12)
    log = reconstruct_review_log(vault, repository)
    elapsed = {observation.attempt_id: observation.elapsed_days for observation in log.sequences[ITEM]}
    assert elapsed["a3_review"] == pytest.approx(12.0)
