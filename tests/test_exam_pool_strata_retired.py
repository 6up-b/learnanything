"""A goal's held-out exam pool reads no difficulty label (the exam strata retirement, mvp-0.84; since the second version
floor there is no other path): a reservation's ties go to a surface group not yet used in the reservation and then the
item id, and its rows record no stratum. A reservation recorded before the retirement keeps its strata as written. The
predecessor's stratified reservation and its owner-copy comparison script left with the code."""

from __future__ import annotations

from collections import Counter
from contextlib import closing

from learnloop.algorithm_versions import (
    AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION as BEFORE,
    EXAM_STRATA_RETIRED_ALGORITHM_VERSION as TAG,
    SUCCESSOR_CHAIN,
)
from learnloop.clock import FrozenClock
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.goals.exam_pool import release_exam_pool, reserve_exam_pool
from learnloop.vault.loader import load_vault
from learnloop.vault.yaml_io import read_yaml, write_yaml

from tests.exam_pool_helpers import _add_item
from tests.helpers import NOW, create_basic_vault, seed_due_item, set_algorithm_version

#: Three never-attempted items, one per facet, beside the basic vault's own item (recall, label 0.55, no surface
#: family). Every pick covers one new facet, so the ties decide: the surface groups not yet used and then the item id.
ITEMS = (("pi_strata_a", "apply", 0.1, "fam_a"), ("pi_strata_b", "derive", 0.2, "fam_b"),
         ("pi_strata_c", "prove", 0.9, "fam_c"))
#: The strata the predecessor recorded for these items (by their labels), for a reservation recorded before.
STRATA = {"pi_strata_a": "low", "pi_strata_b": "low", "pi_strata_c": "high", "pi_svd_define_001": "mid"}
#: One fewer than the candidates, so the ties decide which item is left out.
COUNT = 3
#: The three items with a surface group of their own, by id; the basic item has none.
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


def test_the_tag_follows_the_ad_label_retirement():
    assert SUCCESSOR_CHAIN.index(TAG) == SUCCESSOR_CHAIN.index(BEFORE) + 1


def test_ties_go_to_a_new_surface_group_then_the_item_id(tmp_path):
    vault, repository = _vault(tmp_path / "vault", TAG)
    report = _reserve(vault, repository)
    assert report.reserved_item_ids == UNSTRATIFIED
    assert report.strata == {}
    assert _rows(repository, vault.goals[0].id) == dict.fromkeys(UNSTRATIFIED)
    # The idempotent re-call reports the rows as recorded: no stratum, so none counted.
    again = _reserve(load_vault(vault.root), repository)
    assert again.already_reserved and again.reserved_item_ids == UNSTRATIFIED and again.strata == {}


def test_a_reservation_recorded_with_strata_keeps_them_and_a_fresh_one_records_none(tmp_path):
    vault, repository = _vault(tmp_path / "vault", TAG)
    _reserve(vault, repository)
    # A standing pool reserved below the retirement recorded each row's label stratum.
    with closing(connect(repository.sqlite_path)) as connection:
        for item in UNSTRATIFIED:
            connection.execute("UPDATE exam_pool_items SET difficulty_stratum = ? WHERE practice_item_id = ?",
                               (STRATA[item], item))
        connection.commit()
    standing = _reserve(load_vault(vault.root), repository)
    assert standing.already_reserved and standing.reserved_item_ids == UNSTRATIFIED
    assert standing.strata == dict(Counter(STRATA[item] for item in UNSTRATIFIED))
    # Released and reserved afresh, the pool records no stratum.
    release_exam_pool(repository, vault.goals[0].id, clock=FrozenClock(NOW))
    fresh = _reserve(load_vault(vault.root), repository)
    assert fresh.reserved_item_ids == UNSTRATIFIED and fresh.strata == {}
