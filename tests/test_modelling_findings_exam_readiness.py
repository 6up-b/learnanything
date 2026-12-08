"""Modelling-paper observations 12, 13 and 14: exam readiness and the blueprint projection.
Triage: ``docs/reviews/modelling-paper-findings-triage.md`` sections 12 to 14.
"""

from __future__ import annotations

import io
import json

import pytest
from typer.testing import CliRunner

from learnloop.cli import app
from learnloop.db.repositories import Repository
from learnloop.goals.exam_calibration import calibration_report
from learnloop.goals.exam_readiness import exam_readiness_report
from learnloop.goals.goal_projection import project_lo_blueprint_readiness
from learnloop.learner.blueprint_projection import project_recipe
from learnloop.learner.facet_state_reader import facet_recall_states_for_lo
from learnloop.vault.loader import load_vault
from learnloop.vault.models import BlueprintRecipe, RecipeComponent
from learnloop_sidecar.server import serve

from tests.canonical_facet_helpers import seed_canonical_facet_recall
from tests.goal_certification_any_of_helpers import ALT_X, ALT_Y, CELLS, COMP_A, LO_ID, build_vault
from tests.modelling_findings_helpers import insert_completed_exam_session, insert_exam_pair


def _scored_exam_vault(tmp_path):
    """A vault whose one LO has one blueprint, with four scored practice-exam predictions (Brier 0.025)."""

    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "all_of": [
        {"facet": COMP_A, "capability": CELLS[COMP_A][0], "modality": "hard"}]})
    repository = Repository(paths.sqlite_path)
    pairs = [(0.9, 1.0), (0.8, 1.0), (0.2, 0.0), (0.1, 0.0)]
    insert_completed_exam_session(repository, "sess1", [f"pi_sess1_{i}" for i in range(len(pairs))])
    for index, (predicted, outcome) in enumerate(pairs):
        insert_exam_pair(repository, learning_object_id=LO_ID, session_id="sess1", index=index,
                         predicted=predicted, outcome=outcome)
    return paths, load_vault(paths.root), repository


def test_12_the_calibration_overlay_attaches_when_exam_predictions_were_scored(tmp_path):
    """Observation 12: the overlay read ``items["count"]``, the item table counts its pairs as ``n``; before the fix
    ``has_calibration`` stayed False and no row carried the overlay."""

    _paths, vault, repository = _scored_exam_vault(tmp_path)
    calibration = calibration_report(vault, repository)["items"]
    assert calibration["n"] == 4 and calibration["brier"] == pytest.approx(0.025)  # the data the overlay reads
    report = exam_readiness_report(vault, repository)
    assert len(report.rows) == 1  # the LO's one blueprint is one task family
    assert report.has_calibration
    assert report.calibration == {"brier": pytest.approx(0.025), "sample": 4}
    assert all(row.calibration == {"brier": pytest.approx(0.025), "sample": 4} for row in report.rows)
    assert report.as_dict()["rows"][0]["calibration"] == {"brier": pytest.approx(0.025), "sample": 4}


def test_12_with_no_scored_exam_there_is_no_overlay(tmp_path):
    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "all_of": [
        {"facet": COMP_A, "capability": CELLS[COMP_A][0], "modality": "hard"}]})
    report = exam_readiness_report(load_vault(paths.root), Repository(paths.sqlite_path))
    assert not report.has_calibration and report.calibration is None
    assert [row.calibration for row in report.rows] == [None]


def test_12_the_cli_prints_the_overlay(tmp_path):
    """Before the fix the CLI printed nothing about calibration (the overlay never attached)."""

    paths, _vault, _repository = _scored_exam_vault(tmp_path)
    result = CliRunner().invoke(app, ["exam-readiness", "--vault", str(paths.root)])
    assert result.exit_code == 0, result.output
    assert ("Calibration overlay (every past practice-exam prediction, pooled): Brier 0.025 over 4 predictions"
            in result.output), result.output


def test_12_the_sidecar_report_carries_the_overlay(tmp_path):
    """The desktop reads ``hasCalibration`` and each row's ``calibration`` from the sidecar's ``exam_readiness``."""

    paths, _vault, _repository = _scored_exam_vault(tmp_path)
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"vaultPath": str(paths.root)}},
                {"jsonrpc": "2.0", "id": 2, "method": "exam_readiness", "params": {}}]
    stdout = io.StringIO()
    serve(io.StringIO("".join(json.dumps(m) + "\n" for m in messages)), stdout)
    report = [json.loads(line) for line in stdout.getvalue().splitlines()][1]["result"]["report"]
    assert report["hasCalibration"] is True
    assert report["rows"][0]["calibration"] == {"brier": pytest.approx(0.025), "sample": 4}


def test_13_exam_readiness_and_the_goal_projection_read_one_facet_belief(tmp_path):
    """Observation 13: exam readiness took the largest recall mean over a facet's capability slices (0.9) where the
    goal projection folds them (Beta pseudo-counts add: 0.556). Before the fix one blueprint showed Ready 0.855 on the
    exam table and 0.528 on the goal screen (slip 0.05); now both show 0.528."""

    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "all_of": [
        {"facet": COMP_A, "capability": CELLS[COMP_A][0], "modality": "hard"}]})
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    # The facet observed at two capabilities: strong at one, weak at the one the blueprint names.
    seed_canonical_facet_recall(repository, facet_id=COMP_A, mean=0.2, capability=CELLS[COMP_A][0])
    seed_canonical_facet_recall(repository, facet_id=COMP_A, mean=0.9, capability="schema_interpretation")
    [row] = exam_readiness_report(vault, repository).rows
    goal = project_lo_blueprint_readiness(
        vault, LO_ID, facet_recall_states_for_lo(vault, repository, LO_ID), repository.mastery_states().get(LO_ID),
        blend_count=vault.config.recall_coverage.facet_blend_evidence_count)
    assert goal is not None
    assert row.ready == pytest.approx(goal.readiness, abs=1e-9)
    assert row.ready == pytest.approx(0.95 * 10.0 / 18.0, abs=1e-9)  # (1 - slip) x the folded mean 10/(10+8)
    [component] = row.facet_capabilities
    assert component["recall_mean"] == pytest.approx(0.556, abs=1e-3)


def _component(facet: str, modality: str) -> RecipeComponent:
    return RecipeComponent(facet=facet, capability=CELLS[facet][0], modality=modality)


@pytest.mark.xfail(strict=True, reason=(
    "observation 14: project_recipe filters all_of and integration to hard/path_specific but lets a facilitating "
    "any_of alternative into the max: recall 0.2 on the hard alternative and 0.95 on the facilitating one projects "
    "0.9025 where the hard alternative alone projects 0.19 (slip 0.05); certification ignores the facilitating one"))
def test_14_a_facilitating_alternative_moves_the_projection_no_more_than_a_facilitating_conjunct():
    recall = {ALT_X: 0.2, ALT_Y: 0.95, COMP_A: 0.6}

    def component_recall(facet: str, _capability: str) -> float:
        return recall[facet]

    def success(**fields) -> float:
        return project_recipe(BlueprintRecipe(id="r", **fields), component_recall, slip=0.05,
                              guess=0.0).success_probability

    # The all_of rule (knowledge-model 8.2): a facilitating conjunct does not move the likelihood.
    assert success(all_of=[_component(COMP_A, "hard"), _component(ALT_Y, "facilitating")]) == pytest.approx(
        success(all_of=[_component(COMP_A, "hard")]))
    # The any_of side reads every modality.
    assert success(any_of=[_component(ALT_X, "hard"), _component(ALT_Y, "facilitating")]) == pytest.approx(
        success(any_of=[_component(ALT_X, "hard")]))


@pytest.mark.xfail(strict=True, reason=(
    "C4 (plan review): goal_certification.required_capabilities_for_facet reads every recipe component, so a "
    "facilitating component makes its capability required for facet_demonstration although certification "
    "(CONTRACT_MODALITIES) and the commissioning queue never ask for it"))
def test_c4_a_facilitating_component_requires_no_capability(tmp_path):
    from learnloop.goals.goal_certification import required_capabilities_for_facet

    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "all_of": [
        {"facet": COMP_A, "capability": CELLS[COMP_A][0], "modality": "hard"},
        {"facet": ALT_Y, "capability": CELLS[ALT_Y][0], "modality": "facilitating"}]})
    vault = load_vault(paths.root)
    required, _from_legacy = required_capabilities_for_facet(vault, vault.learning_objects[LO_ID], ALT_Y)
    assert CELLS[ALT_Y][0] not in required, required
