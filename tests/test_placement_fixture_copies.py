"""G9 on backup-API copies of the tracked working fixtures.

With ``placement.enabled = false`` an ``mvp-0.11`` vault opens the same initial
episodes and serves the same queue, in the same order, as its predecessors in the
chain, ``mvp-0.10`` and ``mvp-0.9``; so does ``placement.initial_probes = true``.
With placement on, sync opens no opening episode and the episodes these copies
already carry are kept (never rewritten or closed), but the unanswered ones are
ignored (owner decision 2026-10-12): their never-practised LOs start as learning.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from learnloop.algorithm_versions import (
    LATEST_ALGORITHM_VERSION,
    PHONE_PROBES_ALGORITHM_VERSION,
    SECTION_END_ALGORITHM_VERSION,
)
from learnloop.attempts.attempts import COLD_FOLLOWUP_TASK_KINDS
from learnloop.clock import FrozenClock
from learnloop.db.copies import copy_tree_with_databases
from learnloop.diagnosis.remediation import COLD_RETRIEVAL_DELAY
from learnloop.scheduling.scheduler import read_due_queue
from learnloop.scheduling.serving_exclusions import out_of_timing_serving_exclusions
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.vault.loader import load_vault
from learnloop.vault.repository import open_vault_repository

from tests.owner_vaults import owner_vault, working_vault_params
from tests.helpers import append_config_toml, set_algorithm_version

# The owner's working vaults: backup-API copies in the owner_vaults lane (S0).
WORKING_FIXTURES = working_vault_params()
MOMENT = FrozenClock(datetime(2026, 10, 12, 9, 30, tzinfo=UTC))


#: Placement's kill switch: the predecessor's serving (a vault below mvp-0.11 no longer opens).
PLACEMENT_OFF = "[placement]\nenabled = false\n"
#: The unevidenced return's kill switch (mvp-0.56): every tag below it served the placement hole, and its tag half is
#: gone, so a copy standing for an older tag turns it off.
HOLE_KEPT = "[placement]\nunevidenced_return = false\n"


def _copy(tmp_path, fixture, name, *, version, placement_toml=None, sync=True):
    root = tmp_path / name
    copy_tree_with_databases(owner_vault(fixture), root)
    paths = type("Paths", (), {"root": root})()
    set_algorithm_version(paths, version)
    if placement_toml:
        append_config_toml(root, placement_toml)
    vault = load_vault(root)
    repository = open_vault_repository(root, root / vault.config.storage.sqlite_path)
    if sync:
        sync_vault_state(vault, repository, clock=MOMENT)
    return vault, repository


def _fingerprint(vault, repository):
    episodes = sorted(
        (lo, episode.trigger, episode.status)
        for lo, episode in repository.open_probe_episodes().items()
    )
    queue = read_due_queue(vault, repository, clock=MOMENT)
    return episodes, [
        (s.practice_item_id, round(s.priority, 12), sorted((k, round(v, 9)) for k, v in s.components.items()))
        for s in queue
    ]


@pytest.mark.parametrize("fixture", WORKING_FIXTURES)
def test_kill_switch_matches_the_predecessor_on_fixture_copies(tmp_path, fixture):
    if not (owner_vault(fixture) / "state.sqlite").exists():
        pytest.skip(f"{fixture} fixture absent")
    # The predecessor: its tag with placement's switch off (the switch's off-branch is the predecessor's code).
    baseline = _fingerprint(*_copy(tmp_path, fixture, "baseline", version="mvp-0.9", placement_toml=PLACEMENT_OFF))
    # The split (mvp-0.10) changes grading, not serving: same queue.
    assert _fingerprint(*_copy(tmp_path, fixture, "split", version="mvp-0.10", placement_toml=PLACEMENT_OFF)) == baseline
    switched_off = _fingerprint(*_copy(tmp_path, fixture, "off", version="mvp-0.11", placement_toml=PLACEMENT_OFF))
    assert switched_off == baseline

    # The narrower switch (opening probes back, placement otherwise on) serves
    # the predecessor's opening episodes again, exactly.
    initial_probes = _fingerprint(*_copy(
        tmp_path, fixture, "initial_probes", version="mvp-0.11",
        placement_toml="[placement]\ninitial_probes = true\n",
    ))
    assert initial_probes == baseline


@pytest.mark.parametrize("fixture", WORKING_FIXTURES)
def test_placement_ignores_unanswered_opening_episodes_on_fixture_copies(tmp_path, fixture):
    """Owner decision 2026-10-12 (Phase 6 open question 1): the opening
    episodes earlier versions opened, all still unanswered on these copies, are
    kept as they are but ignored while placement serves, so the copies' never-
    practised LOs start as learning (new material) instead of waiting behind
    an opening probe."""

    if not (owner_vault(fixture) / "state.sqlite").exists():
        pytest.skip(f"{fixture} fixture absent")
    from learnloop.placement.state import ignored_opening_episode_ids

    baseline_vault, baseline_repository = _copy(tmp_path, fixture, "baseline", version="mvp-0.10",
                                                placement_toml=PLACEMENT_OFF)
    baseline_queue = read_due_queue(baseline_vault, baseline_repository, clock=MOMENT)
    on_vault, on_repository = _copy(tmp_path, fixture, "on", version="mvp-0.11", placement_toml=HOLE_KEPT, sync=False)
    before = {lo: (episode.id, episode.status) for lo, episode in on_repository.open_probe_episodes().items()}
    sync_vault_state(on_vault, on_repository, clock=MOMENT)
    # Nothing is rewritten or closed: the same episodes, in the same state.
    assert {lo: (e.id, e.status) for lo, e in on_repository.open_probe_episodes().items()} == before
    ignored = ignored_opening_episode_ids(on_vault, on_repository)
    assert ignored and ignored == {
        e.id for e in on_repository.open_probe_episodes().values() if e.trigger == "initial"
    }

    queue = read_due_queue(on_vault, on_repository, clock=MOMENT)
    mastery = on_repository.mastery_states()
    never_practised = {
        lo for lo, learning_object in on_vault.learning_objects.items()
        if learning_object.status == "active"
        and (mastery.get(lo) is None or mastery[lo].last_evidence_at is None)
    }
    # Every never-practised LO the predecessor served (behind its opening
    # episode) now starts as learning; nothing else is new material.
    # The copies are at the floor, where no LO is lost to the placement hole any more (below): the LO it held is
    # never practised, so the predecessor served it as new material too, and so does placement.
    known = STRANDED_BELOW_THE_SUCCESSOR.get(fixture, frozenset())
    served_before = ({s.learning_object_id for s in baseline_queue} & never_practised) - known
    new_material = {s.learning_object_id for s in queue if s.components.get("new_material")}
    assert served_before and new_material == served_before
    assert FORMERLY_STRANDED.get(fixture, frozenset()) <= new_material
    assert all(
        "new material: starts as learning, no opening probe" in s.plain_english
        for s in queue if s.components.get("new_material")
    )
    # The serving change is the opening probe's admission only: the same items.
    assert sorted(s.practice_item_id for s in queue) == sorted(
        s.practice_item_id for s in baseline_queue if s.learning_object_id not in known
    )


#: The placement hole (docs/reviews/placement-stranded.md): an LO whose only item has a self_report answer, no evidence
#: and no due time reached neither new material nor the routine queue, at every tag from mvp-0.11 to mvp-0.54. The
#: successor mvp-0.56 closes it; below it, and with its switch off, it stays (``tests/test_placement_unevidenced_return.py``
#: on a synthetic vault). These copies held one such LO while their history was derived below mvp-0.61
#: (``FORMERLY_STRANDED``): its item's only answer is a rung-variant request. From mvp-0.61 a request leaves the item's
#: clock as it was (the evidence reading fixes, ledger K5-8), and the upgrade to the floor re-derived the copies under
#: it, so the item reads as never answered and the LO as never practised: new material at every tag, so no copy at the
#: floor holds a hole case.
STRANDED_BELOW_THE_SUCCESSOR: dict[str, frozenset[str]] = {}
FORMERLY_STRANDED = {"arxiv_v2": frozenset({"lo_prepare_and_inspect_aligned_coordinate_tensors"})}


def _answered_without_a_due_time(vault, repository):
    """LOs with no evidence holding an answered item with no due time. A cold follow-up or a recent reveal holding the
    item is a wait, not a hole: the queue would take it back once that passes."""

    held = out_of_timing_serving_exclusions(
        vault, repository, cold_followup_kinds=COLD_FOLLOWUP_TASK_KINDS, reveal_window=COLD_RETRIEVAL_DELAY, clock=MOMENT,
    ).out_of_timing_item_ids
    mastery = repository.mastery_states()
    answered = set()
    for item in vault.practice_items.values():
        state = repository.practice_item_state(item.id)
        lo = item.learning_object_id
        if (item.status == "active" and state is not None and state.active and state.last_attempt_at
                and state.due_at is None and item.id not in held
                and (mastery.get(lo) is None or mastery[lo].last_evidence_at is None)):
            answered.add(lo)
    return answered


@pytest.mark.parametrize("fixture", WORKING_FIXTURES)
def test_no_lo_answered_without_a_due_time_leaves_the_queue_at_the_latest_tag(tmp_path, fixture):
    """No exception: every such LO is served, and the one the hole held returns as learning."""

    if not (owner_vault(fixture) / "state.sqlite").exists():
        pytest.skip(f"{fixture} fixture absent")
    vault, repository = _copy(tmp_path, fixture, "latest", version=LATEST_ALGORITHM_VERSION)
    answered = _answered_without_a_due_time(vault, repository)
    queue = read_due_queue(vault, repository, clock=MOMENT)
    assert not answered - {s.learning_object_id for s in queue}, "stranded at the latest tag"
    # The LO the hole held before the floor: its item reads as never answered (above), so it starts as learning.
    formerly = FORMERLY_STRANDED.get(fixture, frozenset())
    assert not formerly & answered
    assert formerly <= {s.learning_object_id for s in queue if s.components.get("new_material")}


#: The last tag whose due queue differs from the placement predecessor's only by the placement switch.
#: mvp-0.64 (the untaken repair episode) withholds a reserved cold question while its episode is open, which
#: changes the queue on its own; this test pins the placement hole, so it compares below that tag.
_BEFORE_UNTAKEN_EPISODE_END = SECTION_END_ALGORITHM_VERSION


@pytest.mark.parametrize("fixture", WORKING_FIXTURES)
def test_the_hole_stays_at_the_old_tag_and_with_the_switch_off(tmp_path, fixture):
    """The predecessor's behaviour, pinned: its queue (an older tag, served through the switch) is the switched-off
    successor's at the latest tag, row for row, and it does not hold the LO the successor returns."""

    if not (owner_vault(fixture) / "state.sqlite").exists():
        pytest.skip(f"{fixture} fixture absent")
    old = _copy(tmp_path, fixture, "old", version=PHONE_PROBES_ALGORITHM_VERSION, placement_toml=HOLE_KEPT)
    off = _copy(tmp_path, fixture, "off", version=_BEFORE_UNTAKEN_EPISODE_END, placement_toml=HOLE_KEPT)
    assert _fingerprint(*off) == _fingerprint(*old)
    answered = _answered_without_a_due_time(*old)
    served = {s.learning_object_id for s in read_due_queue(*old, clock=MOMENT)}
    assert answered - served == STRANDED_BELOW_THE_SUCCESSOR.get(fixture, frozenset())
    # The LO the hole held before the floor is served even there: its item reads as never answered.
    assert FORMERLY_STRANDED.get(fixture, frozenset()) <= served
    # And the switch back on takes in those LOs and nothing else.
    on = _copy(tmp_path, fixture, "on", version=_BEFORE_UNTAKEN_EPISODE_END)
    on_served = {s.learning_object_id for s in read_due_queue(*on, clock=MOMENT)}
    assert on_served - served == STRANDED_BELOW_THE_SUCCESSOR.get(fixture, frozenset())
    assert served <= on_served
