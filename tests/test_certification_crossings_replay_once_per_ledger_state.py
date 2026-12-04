"""Certification crossings replay the grading ledger once per stretch between its late writes, and the sidecar's
readers share those replays until the database changes.

Before, every moment a crossing was dated at replayed the whole ledger as it stood then, and every request (the map's
strip, its delta, its receipts, the wrap-up) did all of it again: ledger size times moments, per request. The dates
and the answers are unchanged: the same crossings as a replay at every moment.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

import learnloop.reader.recap as recap
from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.goals.goal_certification import lo_certification
from learnloop.learner.facet_evidence_timeline import facet_evidence_timelines, vault_timeline_snapshot
from learnloop.substrate.canonical_projection import project_canonical_facet_state
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.vault.loader import load_vault
from learnloop.vault.models import learning_object_facet_union
from learnloop_sidecar.certification_crossings import certified_since
from tests.certain_grade_helpers import make_grade_certain
from tests.goal_certification_any_of_helpers import COMP_A, LO_ID, _component, build_vault
from tests.helpers import NOW
from tests.reader_recap_review_r2_helpers import _self_graded


def _iso(minutes: float) -> str:
    return (NOW + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _regrade(vault, repository, attempt_id: str, minutes: float, points: float) -> None:
    """A retire-and-restate on the ledger, written behind the attempt (a late write)."""

    evidence_id = f"regrade_{attempt_id}_{int(minutes)}"
    repository.supersede_self_grade_rows(attempt_id, superseded_by_evidence_id=evidence_id,
                                         clock=FrozenClock(NOW + timedelta(minutes=minutes)))
    repository.insert_grading_evidence(attempt_id, [{
        "id": evidence_id, "criterion_id": "c1", "points_awarded": float(points), "evidence": None,
        "notes": "regrade", "grader_tier": 1, "created_at": _iso(minutes),
    }])
    project_canonical_facet_state(vault, repository, clock=FrozenClock(NOW + timedelta(minutes=minutes)))


@pytest.fixture
def ledger(tmp_path):
    """Five answers on the one component, two of them regraded later (two late writes behind them)."""

    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "composition": "conjunctive",
                                              "all_of": [_component(COMP_A)], "any_of": []})
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    sync_vault_state(vault, repository, clock=FrozenClock(NOW))

    def certain(attempt: str, minutes: float, **kwargs) -> None:
        make_grade_certain(vault, repository, attempt, clock=FrozenClock(NOW + timedelta(minutes=minutes)), **kwargs)

    first = _self_graded(vault, repository, "pi_comp_a", 5, "c1", 1)
    passed = _self_graded(vault, repository, "pi_comp_a", 20, "c1", 4)
    certain(passed, 20)
    third = _self_graded(vault, repository, "pi_comp_a", 35, "c1", 2)
    _regrade(vault, repository, first, 50, 4)
    certain(first, 50, resolved_class="success")
    fourth = _self_graded(vault, repository, "pi_comp_a", 65, "c1", 4)
    certain(fourth, 65)
    _self_graded(vault, repository, "pi_comp_a", 80, "c1", 3)
    _regrade(vault, repository, third, 90, 0)
    assert lo_certification(vault, repository, vault.learning_objects[LO_ID]).demonstrated is True
    return vault, repository


def _every_moment(vault, repository, after: str) -> list[dict]:
    """The crossings as a replay of the ledger at every moment would date them (the reference)."""

    lo = vault.learning_objects[LO_ID]
    facets = sorted({vault.canonical_facet_id(str(f)) for f in learning_object_facet_union(lo)})
    snapshot = vault_timeline_snapshot(vault, repository)

    def certified(moment: str) -> bool:
        then = facet_evidence_timelines(vault, repository, facets, snapshot=snapshot, as_of=moment)
        return lo_certification(vault, repository, lo, demonstrated=lambda facet: recap._capabilities_at(
            then.get(vault.canonical_facet_id(facet)) or [], moment)).demonstrated

    if certified(after):
        return []
    curves = facet_evidence_timelines(vault, repository, facets, snapshot=snapshot)
    points = [p for facet in facets for p in curves.get(facet) or [] if p.t > after]
    was, dated = False, None
    for moment in sorted({p.t for p in points}):
        now = certified(moment)
        if now and not was:
            dated = moment
        was = now
    if dated is None or not was:
        return []
    first = sorted((p for p in points if p.t == dated), key=lambda p: (float(p.delta) <= 1e-9, p.attempt_id))[0]
    return [{"learning_object_id": LO_ID, "title": lo.title, "demonstrated_on": dated, "attempt_id": first.attempt_id}]


def _counting_replays(monkeypatch) -> list[int]:
    calls = [0]

    def counted(*args, **kwargs):
        calls[0] += 1
        return facet_evidence_timelines(*args, **kwargs)

    monkeypatch.setattr(recap, "facet_evidence_timelines", counted)
    return calls


@pytest.mark.parametrize("after", [_iso(0), _iso(10), _iso(30), _iso(55), _iso(70), _iso(100)])
def test_the_crossings_are_the_ones_a_replay_at_every_moment_dates(ledger, after):
    vault, repository = ledger

    assert recap.demonstrated_since(vault, repository, [LO_ID], after=after) == _every_moment(vault, repository, after)


def test_one_replay_per_stretch_between_late_writes_not_one_per_moment(ledger, monkeypatch):
    vault, repository = ledger
    replays = _counting_replays(monkeypatch)

    rows = recap.demonstrated_since(vault, repository, [LO_ID], after=_iso(0))

    assert rows
    # The ledger now and the stretches before each of the two late writes: three replays at most, whatever the moments.
    assert replays[0] <= 3


def test_the_map_and_the_wrap_up_share_the_replays_until_the_database_changes(ledger, monkeypatch):
    vault, repository = ledger
    replays = _counting_replays(monkeypatch)

    certified_since(vault, repository)(_iso(0), [LO_ID])
    first = replays[0]
    certified_since(vault, repository)(_iso(30), [LO_ID])
    certified_since(vault, repository)(_iso(60), [LO_ID])

    assert replays[0] == first
    _self_graded(vault, repository, "pi_comp_a", 120, "c1", 1)
    certified_since(vault, repository)(_iso(0), [LO_ID])
    assert replays[0] > first
