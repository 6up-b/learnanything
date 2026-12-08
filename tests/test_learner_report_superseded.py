"""Successor mvp-0.36: a replaced learner claim is kept, so replay applies it at its own time.

The Medium recorded at the rebuild-equivalence landing
(``docs/reviews/lp-learner-report-superseded.md``): a second learner report on
one LO (a too_easy/too_hard retirement or a rung-variant request) replaced the
LO's earlier claim of that source by DELETING it (the replace seam), though the
earlier claim's live re-anchor had already moved mastery. Replay cannot apply a
claim that is gone, so a rebuild disagreed with live (Δmean -0.269 on
``lo_diag`` with one attempt and two too_easy retirements). From the tag on the
seam keeps the replaced row, marked ``superseded_by``: every live reader reads
the claims in force, and replay applies each claim at its own point, reading a
replaced claim only until the claim that replaced it was made.

The predecessors' pin (strict xfail at mvp-0.33 to mvp-0.35) is in
``tests/test_rebuild_equivalence.py``; here: the seam, the readers, the
property test (random attempts and learner reports rebuild to live, 0/0/0) and
the chain with its journalled activation.
"""
from __future__ import annotations

import multiprocessing
import random
import sqlite3
from contextlib import closing

import pytest

from learnloop.algorithm_versions import NOT_RIGHT_NOW_ALGORITHM_VERSION
from learnloop.algorithm_versions import (
    LATEST_ALGORITHM_VERSION,
    LIFECYCLE_INPUTS_ALGORITHM_VERSION,
    MASTERY_SEED_ALGORITHM_VERSION,
    ONE_ASK_ALGORITHM_VERSION,
    SUCCESSOR_CHAIN,
)
from learnloop.content.authoring.item_authoring import retire_item
from learnloop.content.authoring.rung_variants import RungVariantError, request_rung_variant
from learnloop.db.repositories import Repository
from learnloop.learner.learner_profile import seed_global_learner_claim
from learnloop.learner.mastery import covering_learner_claim
from learnloop.ops.upgrades import upgrade
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.vault.loader import load_vault

from tests.helpers import add_followup_item, create_placement_vault
from tests.rebuild_equivalence_helpers import (
    GAPS,
    ITEMS,
    KINDS,
    LOS,
    ZERO,
    _answer,
    _at,
    _live_reanchoring_claim,
    _mastery,
    _shadow_summary,
)
from tests.learner_report_superseded_helpers import TAG, _vault
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")

PREDECESSOR = ONE_ASK_ALGORITHM_VERSION


def _rows(repository):
    with closing(sqlite3.connect(repository.sqlite_path)) as connection:
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute(
            "SELECT id, source, scope_type, scope_id, claimed_level, superseded_by FROM learner_claims "
            "ORDER BY created_at, id")]


# -- the seam ---------------------------------------------------------------------------------------


def test_the_tag_is_one_constant_after_mvp035_and_the_latest():

    # Mobile PR-4's mvp-0.37, the cold-retry reschedule's mvp-0.38, Reader RW6b's mvp-0.39 and curriculum C1's mvp-0.40 (the latest)
    # follow it (and keep it).
    assert SUCCESSOR_CHAIN[-53:] == ("mvp-0.35", "mvp-0.36", "mvp-0.37", "mvp-0.38", "mvp-0.39", "mvp-0.40", "mvp-0.41", "mvp-0.42", "mvp-0.43", "mvp-0.44", "mvp-0.45", "mvp-0.46", "mvp-0.47", "mvp-0.48", "mvp-0.49", "mvp-0.50", "mvp-0.51", "mvp-0.52", "mvp-0.53", "mvp-0.54", "mvp-0.55", "mvp-0.56", "mvp-0.57", "mvp-0.58", "mvp-0.59", "mvp-0.60", "mvp-0.61", "mvp-0.62", "mvp-0.63", "mvp-0.64", "mvp-0.65", "mvp-0.66", "mvp-0.67", "mvp-0.68", "mvp-0.69", "mvp-0.70", "mvp-0.71", "mvp-0.72", "mvp-0.73", "mvp-0.74", "mvp-0.75", "mvp-0.76", "mvp-0.77", "mvp-0.78", "mvp-0.79", "mvp-0.80", NOT_RIGHT_NOW_ALGORITHM_VERSION, "mvp-0.82", "mvp-0.83", "mvp-0.84", "mvp-0.85", "mvp-0.86", "mvp-0.87")
    assert TAG == "mvp-0.36" == SUCCESSOR_CHAIN[-52] and LATEST_ALGORITHM_VERSION == "mvp-0.87"
    assert PREDECESSOR == "mvp-0.35"


def test_a_second_too_easy_report_keeps_the_first_as_a_replaced_row_that_no_live_reader_reads(tmp_path):
    paths, vault, repository = _vault(tmp_path)
    _answer(vault, repository, "pi_diag_easy", minutes=1, points=1.0)
    retire_item(paths.root, repository, practice_item_id="pi_diag_easy", reason="too_easy", clock=_at(2))
    retire_item(paths.root, repository, practice_item_id="pi_diag_mid", reason="too_easy", clock=_at(4))

    reports = [row for row in _rows(repository) if row["source"] == "learner_report"]
    assert [row["scope_id"] for row in reports] == ["lo_diag", "lo_diag"]
    first, second = reports
    assert first["superseded_by"] == second["id"] and second["superseded_by"] is None
    # The live readers: the claims in force, exactly what the predecessor's delete left.
    in_force = [claim["id"] for claim in repository.learner_claims() if claim["source"] == "learner_report"]
    assert in_force == [second["id"]]
    assert covering_learner_claim(load_vault(paths.root), repository, "lo_diag")["id"] == second["id"]
    assert {claim["id"] for claim in repository.learner_claims(include_superseded=True)} >= {first["id"], second["id"]}


def test_a_rung_variant_request_replaces_only_its_own_source_on_its_own_lo(tmp_path):
    paths, vault, repository = _vault(tmp_path)
    _answer(vault, repository, "pi_diag_easy", minutes=1, points=4.0)
    retire_item(paths.root, repository, practice_item_id="pi_eig_easy", reason="too_easy", clock=_at(2))
    vault = load_vault(paths.root)
    request_rung_variant(vault, repository, practice_item_id="pi_diag_easy", direction="harder", clock=_at(3))
    request_rung_variant(vault, repository, practice_item_id="pi_diag_mid", direction="easier", clock=_at(5))

    rows = _rows(repository)
    rung = [row for row in rows if row["source"] == "rung_variant_request"]
    assert [row["superseded_by"] for row in rung] == [rung[1]["id"], None]
    # The other LO's learner report is untouched.
    assert [row["superseded_by"] for row in rows if row["source"] == "learner_report"] == [None]
    assert _shadow_summary(paths)["summary"] == ZERO


def test_a_new_starting_level_keeps_the_old_one_for_an_lo_first_practised_under_it(tmp_path):
    """The init-wizard seam (global). The starting level set when the vault was
    made seeded every LO at its first sync; a later change replaces it. An LO
    first practised before the change rebuilds to live: replay seeds it from the
    claim in force at its first attempt, the replaced one (below the tag that
    claim was deleted and the LO rebuilt from the cold start)."""

    paths = create_placement_vault(tmp_path / "vault")
    add_followup_item(paths.root)
    repository = Repository(paths.sqlite_path)
    seed_global_learner_claim(repository, "comfortable", clock=_at(-10))
    vault = load_vault(paths.root)
    sync_vault_state(vault, repository, clock=_at(0))
    _answer(vault, repository, "pi_svd_define_001", minutes=2, points=2.0)
    seed_global_learner_claim(repository, "new_to_this", clock=_at(3))
    wizard = [row for row in _rows(repository) if row["source"] == "init_wizard"]
    assert len(wizard) == 2 and wizard[0]["superseded_by"] == wizard[1]["id"]
    live = _mastery(repository)

    changed = {change["key"].get("learning_object_id") for change in _shadow_summary(paths)["mastery"]["changes"]}
    assert "lo_svd_definition" not in changed
    rebuild_all_derived_state(load_vault(paths.root), repository)
    assert _mastery(repository)["lo_svd_definition"] == live["lo_svd_definition"]


@pytest.mark.parametrize("version", [PREDECESSOR, TAG])
def test_below_mvp067_a_global_claim_made_after_materialization_rebuilds_to_other_mastery(tmp_path, version):
    """A separate class found by this stage (not its subject), kept as characterization below the tag that fixes
    it: a claim that never re-anchors (an init-wizard starting level, a manual claim) made after an LO's row was
    materialized (every LO is at the vault's first sync) leaves the live row as it was, while replay seeds the LO
    from the claims in force at its first attempt, and an attempt-free LO from the claims in force at rebuild time.
    From mvp-0.67 the seed is recorded where the row was first persisted and replayed (the test below,
    ``tests/test_mastery_seed_replay.py``)."""

    paths, vault, repository = _vault(tmp_path, version=version)
    seed_global_learner_claim(repository, "some_exposure", clock=_at(1))
    _answer(vault, repository, "pi_svd_define_001", minutes=2, points=2.0)
    changed = {change["key"].get("learning_object_id") for change in _shadow_summary(paths)["mastery"]["changes"]}
    assert "lo_svd_definition" in changed


@pytest.mark.parametrize("born", [True, False], ids=["born-at-mvp-0.67", "activated-from-mvp-0.66"])
def test_a_global_claim_made_after_materialization_rebuilds_to_live(tmp_path, born):
    """The same history on a vault at mvp-0.67: one made there, and one made at mvp-0.66 and upgraded before it."""

    paths, vault, repository = _vault(tmp_path, version=MASTERY_SEED_ALGORITHM_VERSION if born else (
        LIFECYCLE_INPUTS_ALGORITHM_VERSION))
    if not born:
        assert upgrade(paths.root, to=MASTERY_SEED_ALGORITHM_VERSION).upgraded
        vault = load_vault(paths.root)
        # The writer fence: a repository writes under the vault it was opened for, so the reload opens it again.
        repository = Repository(paths.sqlite_path)
    seed_global_learner_claim(repository, "some_exposure", clock=_at(1))
    _answer(vault, repository, "pi_svd_define_001", minutes=2, points=2.0)
    assert _shadow_summary(paths)["summary"] == ZERO


def test_two_rung_requests_on_a_cold_lo_then_an_attempt_rebuild_to_live(tmp_path):
    """A rung request replaced by a second one on an LO never answered before.
    Each request also writes a self-report attempt (so the second claim lands
    after an attempt, not on a zero-evidence row; review F3's correction): the
    attempt-free case, two retirement reports and no attempt at all, is
    ``test_two_retirements_on_an_lo_without_attempts_rebuild_to_the_variance_the_replaced_one_left``."""

    paths, vault, repository = _vault(tmp_path)
    request_rung_variant(vault, repository, practice_item_id="pi_diag_hard", direction="easier", clock=_at(1))
    request_rung_variant(vault, repository, practice_item_id="pi_diag_mid", direction="harder", clock=_at(2))
    rung = [row for row in _rows(repository) if row["source"] == "rung_variant_request"]
    assert rung[0]["superseded_by"] == rung[1]["id"] and rung[0]["claimed_level"] != rung[1]["claimed_level"]
    _answer(vault, repository, "pi_diag_easy", minutes=3, points=3.0)
    live = _mastery(repository)

    assert _shadow_summary(paths)["summary"] == ZERO
    rebuild_all_derived_state(vault, repository)
    assert _mastery(repository) == live


def test_the_field_priors_read_only_the_claims_in_force(tmp_path):
    """``field.priors`` reads the table raw: a replaced row changes nothing it
    derives (the same result as with the row deleted, as the predecessor did)."""

    from types import SimpleNamespace

    from learnloop.field.priors import load_frozen_priors

    paths, vault, repository = _vault(tmp_path)
    retire_item(paths.root, repository, practice_item_id="pi_diag_easy", reason="too_easy", clock=_at(1))
    retire_item(paths.root, repository, practice_item_id="pi_diag_mid", reason="too_easy", clock=_at(2))
    attempts = [SimpleNamespace(observed_at="2030-01-01T00:00:00Z", lo_id="lo_diag",
                                features=SimpleNamespace(subject_id="linear-algebra"))]

    def priors():
        with closing(sqlite3.connect(repository.sqlite_path)) as connection:
            connection.row_factory = sqlite3.Row
            return load_frozen_priors(connection, attempts, vault.config)

    kept = priors()
    with closing(sqlite3.connect(repository.sqlite_path)) as connection:
        assert connection.execute("DELETE FROM learner_claims WHERE superseded_by IS NOT NULL").rowcount == 1
        connection.commit()
    assert kept == priors()


# -- the predecessors' xfail, now passing; the property ---------------------------------------------


def _report(paths, repository, rng, minutes, active, focus):
    """One learner report on an active item: a too_easy retirement or a rung-variant request (easier or harder).

    Mostly on an item of the history's ``focus`` LO, so a report replaces an earlier one of its source."""

    focused = sorted(item for item in active if item.startswith(focus))
    item_id = rng.choice(focused if focused and rng.random() < 0.7 else sorted(active))
    if rng.random() < 0.5 and len(active) > 3:
        retire_item(paths.root, repository, practice_item_id=item_id, reason="too_easy", clock=_at(minutes))
        active.discard(item_id)
        return
    try:
        request_rung_variant(load_vault(paths.root), repository, practice_item_id=item_id,
                             direction=rng.choice(("easier", "harder")), clock=_at(minutes))
    except RungVariantError:
        pass  # one pending variant per item: the request is refused, nothing written


def _replaced(repository) -> bool:
    return any(row["superseded_by"] for row in _rows(repository)
               if row["source"] in ("learner_report", "rung_variant_request"))


@pytest.mark.parametrize("seed", range(24))
def test_random_attempts_and_learner_reports_rebuild_to_live(tmp_path, seed):
    """Random interleavings of attempts, too_easy retirements,
    rung-variant requests in either direction (each a learner report that replaces the LO's earlier
    one of its source) and tutor gap declarations, then a primary load: the shadow rebuild reports 0/0/0 and an applied rebuild
    (twice) leaves mastery exactly as live."""

    rng = random.Random(7000 + seed)
    paths, vault, repository = _vault(tmp_path)
    active = set(ITEMS)
    minutes = 0.0
    focus = rng.choice(("pi_diag_", "pi_eig_", "pi_svd_"))
    for _ in range(rng.randint(8, 18)):
        minutes += rng.choice(GAPS)
        roll = rng.random()
        if roll < 0.45:
            _answer(load_vault(paths.root), repository, rng.choice(sorted(active)), minutes=minutes,
                    points=float(rng.randint(0, 4)), kind=rng.choice(KINDS))
        elif roll < 0.85:
            _report(paths, repository, rng, minutes, active, focus)
        else:
            _live_reanchoring_claim(load_vault(paths.root), repository, rng.choice(LOS), minutes=minutes,
                                    level=round(rng.uniform(0.1, 0.95), 3))
    if not _replaced(repository):
        # Close with a replacement, so no seed is vacuous: a too_easy report on
        # an LO that has one already (or two on one LO), each after an attempt.
        reported = {row["scope_id"] for row in _rows(repository) if row["source"] == "learner_report"}
        by_lo: dict[str, list[str]] = {}
        for item_id in sorted(active):
            by_lo.setdefault(load_vault(paths.root).practice_items[item_id].learning_object_id, []).append(item_id)
        lo_id = next((lo for lo in sorted(by_lo) if lo in reported),
                     next(lo for lo in sorted(by_lo) if len(by_lo[lo]) >= 2))
        for item_id in by_lo[lo_id][: 1 if lo_id in reported else 2]:
            minutes += rng.choice(GAPS)
            _answer(load_vault(paths.root), repository, item_id, minutes=minutes, points=float(rng.randint(0, 4)))
            minutes += 1
            retire_item(paths.root, repository, practice_item_id=item_id, reason="too_easy", clock=_at(minutes))
    # Not vacuous: every seed replaces at least one learner report or rung-variant claim.
    assert any(row["superseded_by"] for row in _rows(repository)
               if row["source"] in ("learner_report", "rung_variant_request"))
    vault = load_vault(paths.root)
    sync_vault_state(vault, repository, clock=_at(minutes + 1))
    live = _mastery(repository)

    diff = _shadow_summary(paths)
    assert diff["summary"] == ZERO, {family: diff[family]["changes"][:3] for family in ZERO}
    rebuild_all_derived_state(vault, repository)
    assert _mastery(repository) == live
    rebuild_all_derived_state(vault, repository)
    assert _mastery(repository) == live


# -- the chain and its journalled activation ----------------------------------------------------------


# -- Codex review (2026-10-27): one transaction per report, supersession order, attempt-free history --


def _attempt_count(repository) -> int:
    with closing(sqlite3.connect(repository.sqlite_path)) as connection:
        return int(connection.execute("SELECT COUNT(*) FROM practice_attempts").fetchone()[0])


def _rebuilds_to_live(paths, repository):
    live = _mastery(repository)
    diff = _shadow_summary(paths)
    assert diff["summary"] == ZERO, {family: diff[family]["changes"][:3] for family in ZERO}
    for _ in range(2):
        rebuild_all_derived_state(load_vault(paths.root), repository)
        assert _mastery(repository) == live
    return live


def test_two_writers_on_one_warm_lo_apply_their_reports_in_the_order_replay_reads(tmp_path, monkeypatch):
    """Review F1. Writer A commits its replacement claim and pauses before its
    re-anchor; writer B reports on the same LO meanwhile. The replacement, its
    application position and its re-anchor are one transaction, so B waits for
    A's whole report: live applies A then B, as replay does (before the fix B's
    claim and re-anchor landed between A's, and the precision-weighted merges
    ran in an order replay cannot see)."""

    import threading

    from learnloop.learner import mastery

    paths, vault, repository = _vault(tmp_path)
    _answer(vault, repository, "pi_diag_easy", minutes=1, points=1.0)
    paused, release = threading.Event(), threading.Event()
    original = mastery.reanchor_mastery_from_claim

    def pausing(*args, **kwargs):
        if threading.current_thread().name == "writer-a":
            paused.set()
            assert release.wait(10)
        return original(*args, **kwargs)

    monkeypatch.setattr(mastery, "reanchor_mastery_from_claim", pausing)
    failures: list[BaseException] = []
    _set_report_config(paths, 0.25)  # A's report and B's differ, so the order of their merges shows

    def writer(item_id, reason, minutes):
        try:
            retire_item(paths.root, Repository(paths.sqlite_path), practice_item_id=item_id, reason=reason,
                        clock=_at(minutes))
        except BaseException as failure:  # pragma: no cover - surfaced below
            failures.append(failure)

    a = threading.Thread(target=writer, args=("pi_diag_mid", "too_easy", 2), name="writer-a")
    b = threading.Thread(target=writer, args=("pi_diag_hard", "too_easy", 3), name="writer-b")
    a.start()
    assert paused.wait(10)
    _set_report_config(paths, 2.0, level=0.9)
    b.start()
    b.join(2)  # well inside the 5 s busy timeout: B is held at its transaction while A is open
    held = b.is_alive()
    release.set()
    a.join(10)
    b.join(10)
    assert not failures and not a.is_alive() and not b.is_alive()
    assert held, "writer B's report landed between writer A's replacement and its re-anchor"
    reports = [row for row in _rows(repository) if row["source"] == "learner_report"]
    assert len(reports) == 2 and reports[0]["superseded_by"] == reports[1]["id"]
    _rebuilds_to_live(paths, repository)


def test_a_failure_between_the_replacement_and_its_re_anchor_leaves_the_earlier_report_in_force(
    tmp_path, monkeypatch
):
    """Review F1, fault injection: the re-anchor fails after the replacement was
    written. Nothing of the report commits: the earlier report is still the one
    in force (no ``superseded_by``), no new claim is on record, and the vault
    still rebuilds to live."""

    from learnloop.learner import mastery

    paths, vault, repository = _vault(tmp_path)
    _answer(vault, repository, "pi_diag_easy", minutes=1, points=1.0)
    retire_item(paths.root, repository, practice_item_id="pi_diag_mid", reason="too_easy", clock=_at(2))
    before = _rows(repository)

    def failing(*args, **kwargs):
        raise RuntimeError("injected: the re-anchor fails")

    monkeypatch.setattr(mastery, "reanchor_mastery_from_claim", failing)
    with pytest.raises(RuntimeError, match="injected"):
        retire_item(paths.root, repository, practice_item_id="pi_diag_hard", reason="too_easy", clock=_at(3))
    monkeypatch.undo()
    assert _rows(repository) == before
    _rebuilds_to_live(paths, repository)


def _report_in_child(root, sqlite_path, item_id, reason, minutes, claim_id, conn):
    """A second process's report whose claim id sorts BEFORE the first process's (review F2):
    ULIDs are monotonic only within one process."""

    try:
        insert = Repository.insert_learner_claim

        def with_this_process_id(self, claim, **kwargs):
            return insert(self, {**claim, "id": claim_id}, **kwargs)

        Repository.insert_learner_claim = with_this_process_id  # the forked child only
        retire_item(root, Repository(sqlite_path), practice_item_id=item_id, reason=reason,
                    clock=_at(minutes))
        conn.send(None)
    except BaseException as failure:  # pragma: no cover - surfaced in the parent
        conn.send(repr(failure))
    finally:
        conn.close()


@pytest.mark.parametrize("warm", [True, False], ids=["warm", "attempt-free"])
def test_a_replacement_from_another_process_whose_id_sorts_first_replays_after_the_claim_it_replaced(
    tmp_path, warm
):
    """Review F2. Two reports on one LO in the same second at the same attempt
    count, the second written by another process whose claim id sorts before
    the first's. Replay places the replacing claim after the claim it replaced
    (the supersession edge), whatever the ids say: on a warm LO the two
    precision-weighted merges run in live's order; on an attempt-free LO the
    replaced report's seed (variance 4) is read at its own point, before its
    replacement."""

    paths, vault, repository = _vault(tmp_path)
    if warm:
        _answer(vault, repository, "pi_diag_easy", minutes=1, points=1.0)
    _set_report_config(paths, 0.25)
    retire_item(paths.root, repository, practice_item_id="pi_diag_mid", reason="too_easy", clock=_at(2))
    _set_report_config(paths, 2.0, level=0.9)
    (first,) = [row for row in _rows(repository) if row["source"] == "learner_report"]
    inverted = "0" * 26  # a valid id that sorts before every ULID
    assert inverted < first["id"]
    context = multiprocessing.get_context("fork")
    parent, child = context.Pipe(duplex=False)
    process = context.Process(target=_report_in_child,
                              args=(paths.root, paths.sqlite_path, "pi_diag_hard", "too_easy", 2, inverted, child))
    process.start()
    child.close()
    outcome = parent.recv()
    process.join(30)
    assert outcome is None, outcome
    reports = [row for row in _rows(repository) if row["source"] == "learner_report"]
    by_id = {row["id"]: row for row in reports}
    assert set(by_id) == {first["id"], inverted} and by_id[first["id"]]["superseded_by"] == inverted
    with closing(sqlite3.connect(repository.sqlite_path)) as connection:
        stamps = dict(connection.execute(
            "SELECT id, created_at || '/' || applied_after_attempts FROM learner_claims WHERE source = 'learner_report'"))
    assert stamps[first["id"]] == stamps[inverted]  # the tie only the edge can break
    live = _rebuilds_to_live(paths, repository)
    if not warm:
        assert _attempt_count(repository) == 0 and live["lo_diag"][1] == pytest.approx(4.0)


def _set_report_config(paths, pseudo_count, level=0.70):
    """The vault's ``[rung_variants]`` report settings (a too_easy report claims ``harder_claim_level``)."""

    path = paths.root / "learnloop.toml"
    marker = "\n[rung_variants]\n"
    head = path.read_text().split(marker)[0]
    path.write_text(f"{head}{marker}claim_pseudo_count = {pseudo_count}\nharder_claim_level = {level}\n")


def test_two_retirements_on_an_lo_without_attempts_rebuild_to_the_variance_the_replaced_one_left(tmp_path):
    """Review F3. No attempt at all on the LO (retirements write none; rung
    requests would). The first retirement report at pseudo-count 0.25 seeds the
    row at variance 4; the second, after the setting moves to 2, replaces it.
    Live keeps 4 (a re-anchor never lowers a zero-evidence row's variance); the
    attempt-free rebuild reads the replaced claim's seed too, so it keeps 4 and
    does not manufacture certainty from no evidence."""

    paths, vault, repository = _vault(tmp_path)
    _set_report_config(paths, 0.25)
    retire_item(paths.root, repository, practice_item_id="pi_diag_mid", reason="too_easy", clock=_at(1))
    _set_report_config(paths, 2.0)
    retire_item(paths.root, repository, practice_item_id="pi_diag_hard", reason="too_easy", clock=_at(2))
    assert _attempt_count(repository) == 0
    reports = [row for row in _rows(repository) if row["source"] == "learner_report"]
    assert len(reports) == 2 and reports[0]["superseded_by"] == reports[1]["id"]
    live = _rebuilds_to_live(paths, repository)
    assert live["lo_diag"][1] == pytest.approx(4.0) and live["lo_diag"][2] == 0


def test_after_what_they_replaced_moves_only_a_replacement_that_would_sort_first():
    """The ordering rule on its own (review F2): a replacing claim whose key ties
    or sorts before the claim it replaced is placed just after it (chains
    included); every other key, and every key without a supersession edge, is
    unchanged."""

    from learnloop.learner.mastery import after_what_they_replaced

    claims = [
        {"id": "c", "superseded_by": "b"},  # c replaced by b, b replaced by a
        {"id": "b", "superseded_by": "a"},
        {"id": "a", "superseded_by": None},
        {"id": "x", "superseded_by": None},
        {"id": "u", "superseded_by": "v"},  # u unordered: nothing to place v after
        {"id": "v", "superseded_by": None},
    ]
    keys = {"c": (1, 5.0, "c"), "b": (1, 5.0, "b"), "a": (1, 5.0, "a"), "x": (1, 5.0, "d"),
            "u": None, "v": (0, 1.0, "v")}
    order = after_what_they_replaced(claims, keys)
    assert order["c"] == keys["c"] and order["b"] == (1, 5.0, "c", 1) and order["a"] == (1, 5.0, "c", 1, 1)
    assert order["c"] < order["b"] < order["a"] < keys["x"] and order["x"] == keys["x"]
    assert order["u"] is None and order["v"] == keys["v"]
    no_edges = [{"id": claim_id, "superseded_by": None} for claim_id in keys]
    assert after_what_they_replaced(no_edges, keys) == keys


#: Re-review F4: a chain longer than Python's default recursion limit (1000).
_LONG_CHAIN = 1_100


def test_after_what_they_replaced_handles_a_chain_longer_than_the_recursion_limit():
    """Re-review F4, the ordering rule on its own: a replacement chain longer
    than the default recursion limit, both already in order (keys unchanged)
    and fully inverted (each replacing claim's key sorts before what it
    replaced, so each is lifted just after its predecessor). Resolved
    iteratively: no ``RecursionError``, and the same keys as the rule states."""

    import sys

    from learnloop.learner.mastery import after_what_they_replaced

    length = max(_LONG_CHAIN, sys.getrecursionlimit() + 100)
    ids = [f"c{index:05d}" for index in range(length)]  # ids[i] replaced by ids[i + 1]
    claims = [{"id": claim_id, "superseded_by": ids[index + 1] if index + 1 < length else None}
              for index, claim_id in enumerate(ids)]
    # Newest first, as ``Repository.learner_claims`` returns them (``created_at DESC``):
    # each claim is resolved before the one it replaced is.
    newest_first = list(reversed(ids))
    ordered = {claim_id: (1, 5.0, claim_id) for claim_id in newest_first}
    assert after_what_they_replaced(claims, ordered) == ordered
    inverted = {claim_id: (1, 5.0, ids[length - 1 - ids.index(claim_id)]) for claim_id in newest_first}
    order = after_what_they_replaced(claims, inverted)
    assert order[ids[0]] == inverted[ids[0]]
    assert all(order[ids[index]] == (*order[ids[index - 1]], 1) for index in range(1, length))
    assert all(order[ids[index - 1]] < order[ids[index]] for index in range(1, length))


def test_a_report_chain_longer_than_the_recursion_limit_replays_and_seeds(tmp_path):
    """Re-review F4 through the production seam: more sequential reports on one
    warm LO than the default recursion limit, each replacing the last
    (``replace_claim_and_reanchor``). The claim stream opens over the chain and
    the attempt-free seed reads it (before the fix both raised
    ``RecursionError``), and the vault rebuilds to live."""

    from learnloop.learner.mastery import initial_mastery_state_for_learning_object, replace_claim_and_reanchor
    from learnloop.substrate.replay import _ClaimStream

    paths, vault, repository = _vault(tmp_path)
    _answer(vault, repository, "pi_diag_easy", minutes=1, points=1.0)
    item = vault.practice_items["pi_diag_mid"]
    for index in range(_LONG_CHAIN):
        replace_claim_and_reanchor(vault, repository, {
            "claim_type": "self_rating", "scope_type": "learning_object", "scope_id": item.learning_object_id,
            "evidence_family": "recall", "claimed_level": 0.7 if index % 2 else 0.4,
            "prior_pseudo_count": 0.5, "source": "learner_report",
        }, clock=_at(2 + index / 60))  # one second apart: the repository reads them newest first
    reports = [row for row in _rows(repository) if row["source"] == "learner_report"]
    assert len(reports) == _LONG_CHAIN and sum(row["superseded_by"] is None for row in reports) == 1
    attempts = repository.list_attempts_by_learning_object(item.learning_object_id)
    assert _ClaimStream.open(vault, repository, item.learning_object_id, attempts) is not None
    initial_mastery_state_for_learning_object(vault, repository, item.learning_object_id, "2026-01-01T00:00:00Z")
    _rebuilds_to_live(paths, repository)
