"""Grade-time curve capture on a replacement grade, and measured difficulty off at the curves tag. The freeze the
mvp-0.72 upgrade ran before its refit left with the second floor's upgrade-only code (its tests with it)."""

from datetime import UTC, datetime, timedelta


from learnloop.algorithm_versions import LESSON_WEIGHT_CURVES_ALGORITHM_VERSION as TAG
from learnloop.db.stores.grade_curves import current_curve
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.vault.loader import load_vault
from learnloop.vault.writer import upsert_practice_item
from tests.regrade_contract_replay_helpers import ITEM, _regrade, _self_graded_apply
from tests.regrade_contract_successor_helpers import _vault
from tests.teacher_fakes import build_teacher_vault
from tests.teacher_te1_review_fixes_helpers import _cold, _rows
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

