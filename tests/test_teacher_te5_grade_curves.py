"""Grade-time curve capture on a replacement grade, measured difficulty off at the curves tag, and the lesson fit
reading the curves the mvp-0.72 upgrade froze in a vault upgraded through it."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.algorithm_versions import LESSON_WEIGHT_CURVES_ALGORITHM_VERSION as TAG
from learnloop.clock import FrozenClock
from learnloop.db.stores.grade_curves import current_curve
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.vault.loader import load_vault
from learnloop.vault.writer import upsert_practice_item
from tests.regrade_contract_replay_helpers import ITEM, _regrade, _self_graded_apply
from tests.regrade_contract_successor_helpers import _vault
from tests.teacher_fakes import build_teacher_vault
from tests.teacher_te1_review_fixes_helpers import _cold, _lesson_with_check, _rows
from tests.ux_phase1_support import set_config

T = datetime(2026, 11, 1, 9, tzinfo=UTC)
CURVES = "SELECT * FROM attempt_grade_curves ORDER BY attempt_id, epoch_key"


def test_regrade_adds_a_curve_for_only_the_new_epoch(tmp_path):
    paths, vault, repository = _vault(tmp_path, version=TAG)
    seeded = set(_rows(repository, CURVES))
    for i in range(2):
        _self_graded_apply(vault, repository, ITEM, {"setup": 1, "result": 1}, attempt_id=f"att_{i}",
                           when=T + timedelta(days=i))
    initial = _rows(repository, CURVES)
    added = sorted(set(initial) - seeded)
    assert [(row[0], row[1], row[2]) for row in added] == [("att_0", "revision:0", 0), ("att_1", "revision:0", 0)]
    data = vault.practice_items[ITEM].model_dump(mode="json")
    data["difficulty"] = 0.97
    upsert_practice_item(paths.root, data)
    vault = load_vault(paths.root)
    _regrade(vault, repository, "att_0", {"setup": 2, "result": 2}, when=T + timedelta(days=2))
    after = _rows(repository, CURVES)
    assert len(after) == len(initial) + 1 and set(initial) < set(after)
    with repository.connection() as connection:
        curve = current_curve(connection, "att_0")
    assert (curve.epoch_key, curve.grading_revision, curve.provenance, curve.algorithm_version) == (
        "revision:1", 1, "graded", TAG)
    dist = repository.latest_attempt_surprise("att_0")["predicted_score_dist"]
    assert (curve.item_a, curve.item_b) == (dist["a"], dist["b"])
    # From the label's retirement the pair has no item term: the authored edit leaves the new epoch's curve as it was.
    assert (curve.item_a, curve.item_b) == added[0][3:5]
    rebuild_all_derived_state(vault, repository)
    assert _rows(repository, CURVES) == after


def _owner_copy_snapshot_query() -> str:
    """The expected-snapshot query of the record's owner-copy procedure, as the owner runs it on the predecessor."""

    from pathlib import Path

    record = (Path(__file__).resolve().parents[1] / "docs/reviews/algorithm-mvp-0.72.md").read_text()
    start = record.index('sqlite3 -readonly -json "$PRED_DB" <<\'SQL\' | sha256sum\n')
    body = record[record.index("\n", start) + 1:]
    return body[:body.index("\nSQL\n")]


def _measured_difficulty_rows(repository, item_id: str) -> int:
    """Rows of the retired empirical-Bayes difficulty for an item (the table stays until arc J drops it)."""

    with repository.connection() as connection:
        return connection.execute("SELECT COUNT(*) FROM item_parameter_state WHERE practice_item_id = ?",
                                  (item_id,)).fetchone()[0]


def test_measured_difficulty_stays_off_at_the_curves_tag_and_an_edit_moves_no_curve(tmp_path):
    """L42-R13, superseded by the label's retirement (mvp-0.71) and since the second floor by the code's removal:
    measured difficulty never runs (its key, still set here, is retired), so nothing reseeds it; an authored edit and a
    rebuild leave the next grade's captured curve as before."""

    paths, repository = build_teacher_vault(tmp_path / "vault")
    set_config(paths.root, {("mastery", "irt", "eb_difficulty_enabled"): True})
    first = _cold(paths, repository, "pi_eig_2", T, points=4)
    assert _measured_difficulty_rows(repository, "pi_eig_2") == 0
    vault = load_vault(paths.root)
    data = vault.practice_items["pi_eig_2"].model_dump(mode="json")
    data["difficulty"] = 0.93
    upsert_practice_item(paths.root, data)
    rebuild_all_derived_state(load_vault(paths.root), repository)
    assert _measured_difficulty_rows(repository, "pi_eig_2") == 0
    second = _cold(paths, repository, "pi_eig_2", T + timedelta(days=1), points=4)
    with repository.connection() as connection:
        curves = [current_curve(connection, attempt.attempt_id) for attempt in (first, second)]
    assert (curves[0].item_a, curves[0].item_b) == (curves[1].item_a, curves[1].item_b)



# -- curves the upgrade froze ----------------------------------------------------------------------------------------


def _projection(repository):
    return (
        _rows(repository, "SELECT * FROM lesson_weight_state ORDER BY family"),
        _rows(repository, "SELECT seq, kind, lesson_check_id, resolving_attempt_id, learning_object_id, at, detail_json "
                          "FROM lesson_weight_trace ORDER BY seq"),
    )


def _as_frozen_at_the_upgrade(repository, *, missing: set[str], shifted: str) -> None:
    """Every curve row as the mvp-0.72 upgrade froze a history graded before curves were recorded: a reconstructed
    pair, or none where the history held no usable pair (``missing``). ``shifted``'s pair is moved off today's seam,
    as a pair graded under the difficulty label was, so a reader that re-derived it instead would be seen."""

    from tests.grade_curves_migration_helpers import forget_captures

    graded = _rows(repository, "SELECT attempt_id, epoch_key, grading_revision, item_a, item_b, algorithm_version "
                               "FROM attempt_grade_curves")
    forget_captures(repository)
    with repository.connection() as connection:
        for attempt_id, key, revision, item_a, item_b, version in graded:
            if attempt_id in missing:
                pair, provenance = (None, None), "missing_at_upgrade"
            else:
                pair = (item_a, item_b + 0.4) if attempt_id == shifted else (item_a, item_b)
                provenance = "reconstructed_at_upgrade"
            connection.execute(
                "INSERT INTO attempt_grade_curves(attempt_id, epoch_key, grading_revision, item_a, item_b, "
                "algorithm_version, provenance) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (attempt_id, key, revision, *pair, version, provenance))
        connection.commit()


@pytest.mark.parametrize("missing", [False, True], ids=["reconstructed", "missing"])
def test_the_lesson_fit_reads_the_curves_the_upgrade_froze(tmp_path, missing):
    # A vault upgraded through mvp-0.72 keeps the curves that upgrade froze. The lesson-weight fit reads each frozen
    # pair as recorded (never today's seam), falls back where the upgrade recorded none, and no rebuild touches them.
    paths, repository = build_teacher_vault(tmp_path / "vault", version=LATEST_ALGORITHM_VERSION)
    _lesson_with_check(paths, repository, at=T, retained=0.8)
    middle = _cold(paths, repository, "pi_eig_1", T + timedelta(days=1), primed=True)
    outcome = _cold(paths, repository, "pi_eig_2", T + timedelta(days=2))
    _lesson_with_check(paths, repository, at=T + timedelta(days=3))
    _as_frozen_at_the_upgrade(repository, missing={middle.attempt_id, outcome.attempt_id} if missing else set(),
                              shifted=outcome.attempt_id)
    frozen = _rows(repository, CURVES)
    vault = load_vault(paths.root)
    rebuild_all_derived_state(vault, repository, clock=FrozenClock(T + timedelta(days=5)))
    expected = _projection(repository)

    details = {r[1]: json.loads(r[-1]) for r in expected[1] if r[3] == outcome.attempt_id}
    weight, pool = details["weight_update"], details["pool_update"]
    assert weight["trajectory_inputs"][-1]["attempt_id"] == middle.attempt_id
    if missing:
        assert weight["likelihood"] == "first_order" and weight["resolving_fallback"] == "check_sensitivity"
        assert weight["trajectory_inputs"][-1]["provenance"] == "missing_at_upgrade"
        assert pool["resolving_fallback"] == "forecast_p_a" and pool["p_a"] == pool["p_a_at_forecast"]
        assert pool["resolving_input"]["provenance"] == "missing_at_upgrade"
    else:
        assert weight["likelihood"] == "recorded_trajectory"
        assert all(c["provenance"] == "reconstructed_at_upgrade" for c in weight["trajectory_inputs"])
        endpoint = next(r for r in frozen if r[0] == outcome.attempt_id)
        assert (pool["resolving_input"]["item_a"], pool["resolving_input"]["item_b"]) == endpoint[3:5]
    for _ in range(2):
        rebuild_all_derived_state(vault, repository, clock=FrozenClock(T + timedelta(days=5)))
        assert _projection(repository) == expected
        assert _rows(repository, CURVES) == frozen
