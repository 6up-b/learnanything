"""From the exam strata retirement's tag a new exam reservation reads no difficulty label: its ties no longer prefer a
label stratum not yet represented, they go to a surface group not yet used in the reservation and then the item id,
and its rows record no stratum. Below the tag the predecessor's stratified reservation runs unchanged, and a
reservation recorded before the upgrade keeps its strata as written. The owner-copy comparison
(``scripts/exam_pool_strata_compare.py``) shows both pools for each goal on the same synthetic vault."""

from __future__ import annotations

import json
from collections import Counter
from contextlib import closing
from pathlib import Path

import pytest

from learnloop.algorithm_versions import (
    AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION as BEFORE,
    EXAM_STRATA_RETIRED_ALGORITHM_VERSION as TAG,
    SUCCESSOR_CHAIN,
)
from learnloop.clock import FrozenClock
from learnloop.db.connection import connect
from learnloop.db.copies import copy_tree_with_databases
from learnloop.db.repositories import Repository
from learnloop.goals.exam_pool import release_exam_pool, reserve_exam_pool
from learnloop.ops.upgrades import upgrade
from learnloop.vault.loader import load_vault
from learnloop.vault.yaml_io import read_yaml, write_yaml

from tests.difficulty_replay_helpers import file_digests, forbid_model_clients, load_script
from tests.exam_pool_helpers import _add_item
from tests.helpers import NOW, create_basic_vault, seed_due_item, set_algorithm_version
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")

#: Three never-attempted items, one per facet, beside the basic vault's own item (recall, label 0.55, no surface
#: family). Every pick covers one new facet, so the ties decide: below the tag the label strata (two low, one high,
#: the basic item mid), at it the surface groups not yet used and then the item id.
ITEMS = (("pi_strata_a", "apply", 0.1, "fam_a"), ("pi_strata_b", "derive", 0.2, "fam_b"),
         ("pi_strata_c", "prove", 0.9, "fam_c"))
STRATA = {"pi_strata_a": "low", "pi_strata_b": "low", "pi_strata_c": "high", "pi_svd_define_001": "mid"}
#: One fewer than the candidates, so the ties decide which item is left out.
COUNT = 3
#: The predecessor's pool: after the first low item, the high one and then the mid one (an unrepresented stratum
#: beats a new surface group), so the second low item is left out.
STRATIFIED = ["pi_strata_a", "pi_strata_c", "pi_svd_define_001"]
STRATIFIED_ROWS = {item: STRATA[item] for item in STRATIFIED}
#: At the tag: the three items with a surface group of their own, by id; the basic item has none.
UNSTRATIFIED = ["pi_strata_a", "pi_strata_b", "pi_strata_c"]


def _vault(root, version):
    paths = create_basic_vault(root)
    for item_id, facet, difficulty, family in ITEMS:
        _add_item(root, item_id, facets=[facet], difficulty=difficulty, surface_family=family)
    goals = read_yaml(paths.goals_path)
    for goal in goals["goals"]:
        goal.setdefault("exam", {})["item_count"] = COUNT
    write_yaml(paths.goals_path, goals)
    seed_due_item(paths)
    set_algorithm_version(paths, version)
    return load_vault(root), Repository(paths.sqlite_path)


def _rows(repository, goal_id):
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return {str(item): stratum for item, stratum in connection.execute(
            "SELECT practice_item_id, difficulty_stratum FROM exam_pool_items WHERE goal_id = ? "
            "AND released_at IS NULL", (goal_id,))}


def _reserve(vault, repository):
    return reserve_exam_pool(vault, repository, vault.goals[0], clock=FrozenClock(NOW))


def _spread(item_ids):
    return dict(sorted(Counter(STRATA[item] for item in item_ids).items()))


def test_the_tag_follows_the_ad_label_retirement():
    assert SUCCESSOR_CHAIN.index(TAG) == SUCCESSOR_CHAIN.index(BEFORE) + 1


def test_below_the_tag_ties_prefer_an_unrepresented_label_stratum(tmp_path):
    vault, repository = _vault(tmp_path / "vault", BEFORE)
    assert vault.goals[0].exam.item_count == COUNT
    report = _reserve(vault, repository)
    assert report.reserved_item_ids == STRATIFIED
    assert report.strata == {"low": 1, "high": 1, "mid": 1}
    assert _rows(repository, vault.goals[0].id) == STRATIFIED_ROWS


def test_at_the_tag_ties_go_to_a_new_surface_group_then_the_item_id(tmp_path):
    vault, repository = _vault(tmp_path / "vault", TAG)
    report = _reserve(vault, repository)
    assert report.reserved_item_ids == UNSTRATIFIED
    assert report.strata == {}
    assert _rows(repository, vault.goals[0].id) == dict.fromkeys(UNSTRATIFIED)
    # The idempotent re-call reports the rows as recorded: no stratum, so none counted.
    again = _reserve(load_vault(vault.root), repository)
    assert again.already_reserved and again.reserved_item_ids == UNSTRATIFIED and again.strata == {}


def test_a_reservation_recorded_before_the_upgrade_keeps_its_strata(tmp_path):
    vault, repository = _vault(tmp_path / "vault", BEFORE)
    _reserve(vault, repository)
    result = upgrade(vault.root, to=TAG, clock=FrozenClock(NOW))
    assert result.upgraded, result.problems
    upgraded = load_vault(vault.root)
    assert upgraded.config.algorithms.algorithm_version == TAG
    assert _rows(repository, upgraded.goals[0].id) == STRATIFIED_ROWS
    standing = _reserve(upgraded, repository)
    assert standing.already_reserved and standing.reserved_item_ids == STRATIFIED
    assert standing.strata == {"low": 1, "high": 1, "mid": 1}
    # Released and reserved afresh, the pool is the tag's.
    release_exam_pool(repository, upgraded.goals[0].id, clock=FrozenClock(NOW))
    fresh = _reserve(upgraded, repository)
    assert fresh.reserved_item_ids == UNSTRATIFIED and fresh.strata == {}


# -- the owner-copy comparison (scripts/exam_pool_strata_compare.py) on the same synthetic vault --------------------


@pytest.fixture
def script(monkeypatch):
    forbid_model_clients(monkeypatch)
    return load_script("exam_pool_strata_compare")


def test_the_comparison_shows_both_pools_for_each_goal_and_writes_nothing(script, tmp_path):
    vault, repository = _vault(tmp_path / "vault", BEFORE)
    before = file_digests(vault.root)
    report = script.compare(vault.root)
    assert file_digests(vault.root) == before and report["input_databases_unchanged"] is True
    assert report["active_goals"] == 1 and report["goals_differing"] == 1
    assert report["per_goal"] == [{
        "requested": COUNT, "candidates": len(STRATA), "standing_pool": 0,
        "with_strata": {"size": COUNT, "by_stratum": _spread(STRATIFIED)},
        "without_strata": {"size": COUNT, "by_stratum": _spread(UNSTRATIFIED)},
        "shared": 2, "differ": True,
    }]
    assert report["by_stratum"] == {"with_strata": {"high": 1, "low": 1, "mid": 1},
                                    "without_strata": {"high": 1, "low": 2}}
    # Its two arms are the pools reserve_exam_pool reserves below the tag and at it.
    assert _reserve(vault, repository).reserved_item_ids == STRATIFIED
    at_tag, at_repository = _vault(tmp_path / "at_tag", TAG)
    assert _reserve(at_tag, at_repository).reserved_item_ids == UNSTRATIFIED


def test_a_standing_pool_counts_as_the_goals_own_candidates(script, tmp_path):
    vault, repository = _vault(tmp_path / "vault", BEFORE)
    _reserve(vault, repository)
    (goal,) = script.compare(vault.root)["per_goal"]
    assert goal["standing_pool"] == COUNT and goal["candidates"] == len(STRATA) and goal["differ"] is True


def test_the_comparison_prints_counts_only_and_refuses_a_live_vault(script, tmp_path, capsys, monkeypatch):
    vault, _repository = _vault(tmp_path / "vault", BEFORE)
    assert script.main([str(vault.root), "--out", str(tmp_path / "private" / "pools.json")]) == 0
    printed = capsys.readouterr().out
    assert json.loads(printed) == json.loads((tmp_path / "private" / "pools.json").read_text(encoding="utf-8"))
    forbidden = set(vault.practice_items) | {goal.id for goal in vault.goals} | set(vault.learning_objects)
    assert not [token for token in forbidden if token in printed]
    with pytest.raises(SystemExit):
        script.main([str(vault.root), "--out", str(vault.root / "inside.json")])
    assert not (vault.root / "inside.json").exists()
    home = tmp_path / "home"
    live = home / "learnloop-vaults" / "v"
    copy_tree_with_databases(vault.root, live)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    with pytest.raises(SystemExit):
        script.compare(live)
