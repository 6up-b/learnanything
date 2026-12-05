"""Calibration import publishes the same state as replay, or publishes nothing."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest
from typer.testing import CliRunner

from learnloop.attempts import grader_calibration as gc
from learnloop.attempts.attempts import (
    ApplyAttemptInput,
    AttemptDraft,
    ResolvedGrade,
    apply_attempt,
    calculate_rubric_score,
)
from learnloop.attempts.grading import resolved_rubric
from learnloop.cli import app
from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.ops.calibration import import_calibration_bundle
from learnloop.substrate import rebuild_orchestrator as rebuild
from learnloop.substrate.shadow_rebuild import learner_state_snapshot
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.vault.loader import load_vault
from tests.helpers import NOW, create_basic_vault
from tests.teacher_fakes import NOW as TEACHER_NOW
from tests.teacher_fakes import build_teacher_vault
from tests.teacher_te1_review_fixes_helpers import _lesson_with_check


def _snapshot(repository):
    return learner_state_snapshot(repository, include_calibration_effects=True)


def _rows(repository):
    with repository.connection() as connection:
        tables = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {table: sorted((tuple(row) for row in connection.execute(f'SELECT * FROM "{table}"')), key=repr)
                for table in tables}


def _bundle(repository, *, matching=True):
    with repository.connection() as connection:
        rows = connection.execute(
            "SELECT DISTINCT s.slug, v.true_classes_json, v.observed_classes_json "
            "FROM outcome_schema_versions v JOIN outcome_schemas s ON s.id = v.schema_id "
            "JOIN grader_calibration_models m ON m.outcome_schema_id = v.schema_id "
            "AND m.outcome_schema_version = v.version ORDER BY s.slug"
        ).fetchall()
    return {"name": "test calibration", "models": [
        {"outcome_schema_slug": row["slug"], "scope_level": "global" if matching else "domain",
         "domain": None if matching else "a different subject",
         "alphas": gc.heuristic_alphas(true_classes=json.loads(row["true_classes_json"]),
                                       observed_classes=json.loads(row["observed_classes_json"]),
                                       reliability=0.55, concentration=100)}
        for row in rows]}


def _answer(paths, repository, item_id, when, *, points=4, primed=False):
    """Apply a local model-grade fixture through the real persistence step, without a model call."""
    vault = load_vault(paths.root)
    rubric = resolved_rubric(vault, vault.practice_items[item_id])
    criterion = {"correctness": float(points)}
    attempt_id = f"calibration_{item_id}_{points}"
    stamp = when.isoformat().replace("+00:00", "Z")
    return apply_attempt(vault, repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=item_id, learner_answer_md="an answer",
                           attempt_type="independent_attempt", primed=primed),
        attempt_id=attempt_id,
        grade=ResolvedGrade(
            rubric_score=calculate_rubric_score(rubric, criterion, []), criterion_points=criterion,
            evidence_rows=[{"id": f"ge_{attempt_id}", "criterion_id": "correctness",
                            "points_awarded": float(points), "evidence": "local fixture", "notes": None,
                            "local_grader_id": "ai", "grader_tier": 1, "created_at": stamp}],
            error_attributions=[], grader_confidence=1.0, confidence=3, manual_review_reason=None,
            feedback_md="local fixture"),
        grading_source="ai"), clock=FrozenClock(when))


@pytest.fixture
def history(tmp_path):
    paths = create_basic_vault(tmp_path / "vault")
    repository = Repository(paths.sqlite_path)
    vault = load_vault(paths.root)
    sync_vault_state(vault, repository, clock=FrozenClock(NOW))
    _answer(paths, repository, "pi_svd_define_001", NOW)
    rebuild.rebuild_all_derived_state(vault, repository)
    return paths, repository


def _import(paths, repository, bundle, door, *, plain=False):
    if door == "ops":
        return import_calibration_bundle(load_vault(paths.root), repository, bundle)
    path = paths.root / "calibration.json"
    path.write_text(json.dumps(bundle))
    result = CliRunner().invoke(app, ["calibration", "import-bundle", str(path), "--vault", str(paths.root),
                                    *([] if plain else ["--json"])])
    assert result.exit_code == 0, (result.output, result.exception)
    return result.output if plain else json.loads(result.output)


def _assert_report(before, after, report):
    for family, old in before.items():
        new = after[family]
        actual = report["rebuild"]["families"][family]
        assert actual["rows_before"] == len(old)
        assert actual["rows_after"] == len(new)
        assert actual["added"] == len(new.keys() - old.keys())
        assert actual["removed"] == len(old.keys() - new.keys())
        assert actual["changed"] == sum(old[key] != new[key] for key in old.keys() & new.keys())
        assert actual["unchanged"] == sum(old[key] == new[key] for key in old.keys() & new.keys())
    movement = report["rebuild"]["families"]["mastery"]["largest_movement"]
    if movement:
        key = (movement["key"]["projection"], movement["key"]["learning_object_id"])
        assert movement["before"] == before["mastery"][key][movement["field"]]
        assert movement["after"] == after["mastery"][key][movement["field"]]
        deltas = [abs(new[field] - before["mastery"][key][field])
                  for key, new in after["mastery"].items() for field in ("logit_mean", "logit_variance")]
        assert abs(movement["delta"]) == max(deltas)


@pytest.mark.parametrize("door", ["cli", "ops"])
def test_import_leaves_history_equal_to_a_second_rebuild_and_reports_stored_rows(history, door):
    paths, repository = history
    before = _snapshot(repository)
    report = _import(paths, repository, _bundle(repository), door)
    after = _snapshot(repository)
    assert report["imported_model_ids"]
    assert report["rebuild"]["rebuilt"]
    assert report["rebuild"]["replayed_attempts"] == len(repository.list_all_attempts())
    assert after["mastery"] != before["mastery"]
    _assert_report(before, after, report)
    assert report["message"] == "Importing this calibration re-read 1 past answer; 1 estimate moved."
    rebuild.rebuild_all_derived_state(load_vault(paths.root), repository)
    assert _snapshot(repository) == after


@pytest.mark.parametrize("door", ["cli", "ops"])
def test_late_rebuild_failure_rolls_back_models_and_every_stored_row(history, monkeypatch, door):
    paths, repository = history
    before = _rows(repository)

    def fail(spec, context):
        assert _snapshot(context.repository)["mastery"] != _snapshot_before["mastery"]
        raise RuntimeError("failed after mastery")

    _snapshot_before = _snapshot(repository)
    monkeypatch.setitem(rebuild._RUNNERS, "lesson_weight", fail)
    if door == "ops":
        with pytest.raises(RuntimeError, match="failed after mastery"):
            _import(paths, repository, _bundle(repository), door)
    else:
        path = paths.root / "calibration.json"
        path.write_text(json.dumps(_bundle(repository)))
        result = CliRunner().invoke(app, ["calibration", "import-bundle", str(path), "--vault", str(paths.root), "--json"])
        assert result.exit_code != 0
        assert isinstance(result.exception, RuntimeError)
        assert str(result.exception) == "failed after mastery"
    assert _rows(repository) == before


@pytest.mark.parametrize("door", ["cli", "ops"])
def test_duplicate_and_nonmatching_imports_report_no_change_and_preserve_rows(history, door):
    paths, repository = history
    before = _rows(repository)
    bundle = _bundle(repository, matching=False)
    report = _import(paths, repository, bundle, door)
    after = _rows(repository)
    assert report["imported_model_ids"]
    assert not report["rebuild"]["changed"]
    assert not report["rebuild"]["rebuilt"]
    assert "No estimates changed." in report["message"]
    assert {table for table in before if before[table] != after[table]} == {
        "grader_calibration_models", "grader_calibration_alphas"}
    duplicate = _import(paths, repository, bundle, door)
    assert duplicate["imported_model_ids"] == []
    assert duplicate["rebuild"]["replayed_attempts"] == 0
    assert not duplicate["rebuild"]["changed"]
    assert _rows(repository) == after


def test_plain_cli_reports_the_move(history):
    paths, repository = history
    output = _import(paths, repository, _bundle(repository), "cli", plain=True)
    assert "Importing this calibration re-read 1 past answer; 1 estimate moved." in output


def test_bundle_validation_failure_rolls_back_earlier_models(history):
    paths, repository = history
    before = _rows(repository)
    bundle = _bundle(repository)
    bundle["models"].append({"outcome_schema_slug": "unknown"})
    with pytest.raises(ValueError, match="unknown outcome schema"):
        _import(paths, repository, bundle, "ops")
    assert _rows(repository) == before


def test_import_with_a_lesson_on_record_moves_mastery_and_reports_the_fit_unmoved(tmp_path):
    paths, repository = build_teacher_vault(tmp_path / "vault")
    at = datetime.fromisoformat(TEACHER_NOW)
    _lesson_with_check(paths, repository, at=at)
    _answer(paths, repository, "pi_eig_1", at + timedelta(days=1), points=2, primed=True)
    _answer(paths, repository, "pi_eig_2", at + timedelta(days=2), points=4)
    vault = load_vault(paths.root)
    rebuild.rebuild_all_derived_state(vault, repository)
    before = _snapshot(repository)
    report = _import(paths, repository, _bundle(repository), "cli")
    after = _snapshot(repository)
    # The lesson weight's fit reads the curve each grade was applied with (mvp-0.72), so an import moves mastery
    # and leaves the fit where it was: the report must say exactly that, family by family.
    assert before["mastery"] != after["mastery"]
    assert before["lesson_weight"] == after["lesson_weight"]
    assert before["lesson_trace"] == after["lesson_trace"]
    _assert_report(before, after, report)
    assert report["rebuild"]["families"]["mastery"]["largest_movement"] is not None
    assert report["rebuild"]["families"]["lesson_weight"]["changed"] == 0
    rebuild.rebuild_all_derived_state(vault, repository)
    assert _snapshot(repository) == after
