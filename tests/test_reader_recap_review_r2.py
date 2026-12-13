"""The Reader recap: the grading state at the cutoff, and capped embedded credit
(record: docs/reviews/reader-rw6a-codex-review.md).

* "As of the previous session's end" reads the grading state
  effective then: a later regrade does not rewrite, through the
  novelty discount, the credit an earlier attempt banked before the cutoff.
* Only credit that banks after the embedded-share cap answers
  a claim needing an independent check; uncapped embedded credit does not.

Everything runs through the production ledger writes, extraction, fold,
certification and recap; no timeline is mocked. Fakes only; no model call.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.attempts.attempts import (
    ApplyAttemptInput,
    AttemptDraft,
    ResolvedGrade,
    apply_attempt,
    assessed_rubric_score,
)
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.attempts.grading import resolved_rubric
from learnloop.attempts.grading_support import UNVERIFIED_REVIEW_REASON
from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.goals.goal_certification import lo_certification
from learnloop.ids import new_ulid
from learnloop.learner.facet_evidence_timeline import facet_evidence_timelines
from learnloop.reader import recap as RC
from learnloop.substrate.canonical_projection import project_canonical_facet_state, unassessed_evidence_row
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.vault.loader import load_vault
from tests.certain_grade_helpers import make_grade_certain
from tests.helpers import NOW, set_algorithm_version
from tests.recap_fixtures import at, iso
from tests.goal_certification_any_of_helpers import COMP_A, LO_ID, _component, build_vault
from tests.reader_recap_review_r2_helpers import (
    EMBEDDED_ITEM,
    RECALL_ITEM,
    _assisted_session,
    _claimed,
    _embedded_world,
    _self_graded,
)


def _stamp(minutes: float) -> str:
    return (NOW + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def _unassessed(vault, repository, item_id: str, minutes: float) -> str:
    """An attempt whose one criterion the grade left unassessed, through
    the shared attempt step as the live door hands it."""

    clock = FrozenClock(NOW + timedelta(minutes=minutes))
    rubric = resolved_rubric(vault, vault.practice_items[item_id])
    attempt_id = new_ulid()
    apply_attempt(
        vault, repository,
        ApplyAttemptInput(
            draft=AttemptDraft(practice_item_id=item_id, learner_answer_md="Another route.",
                               attempt_type="independent_attempt"),
            attempt_id=attempt_id,
            grade=ResolvedGrade(
                rubric_score=assessed_rubric_score(rubric, {"c1": 0.0}, [], unassessed_criterion_ids=("c1",)),
                criterion_points={"c1": 0.0},
                evidence_rows=[{
                    "id": new_ulid(), "criterion_id": "c1", "points_awarded": 0.0, "evidence": "unverified",
                    "notes": None, "local_grader_id": "test", "grader_tier": 1, "created_at": _stamp(minutes),
                }],
                error_attributions=[], grader_confidence=0.9, confidence=3,
                manual_review_reason=UNVERIFIED_REVIEW_REASON, feedback_md="", repair_suggestions=[],
            ),
            unverified_criterion_ids=("c1",),
        ),
        clock=clock,
    )
    return attempt_id


def _regrade(vault, repository, attempt_id: str, minutes: float, criterion: str, points: float) -> None:
    """A real retire-and-restate on the immutable ledger: the attempt's live
    rows are superseded and a later epoch restates the criterion, then the
    canonical projection is rebuilt from the ledger."""

    evidence_id = f"regrade_{attempt_id}_{int(minutes)}"
    repository.supersede_self_grade_rows(attempt_id, superseded_by_evidence_id=evidence_id,
                                         clock=FrozenClock(NOW + timedelta(minutes=minutes)))
    repository.insert_grading_evidence(attempt_id, [{
        "id": evidence_id, "criterion_id": criterion, "points_awarded": float(points), "evidence": None,
        "notes": "regrade", "grader_tier": 1, "created_at": _stamp(minutes),
    }])
    project_canonical_facet_state(vault, repository, clock=FrozenClock(NOW + timedelta(minutes=minutes)))


# -- the cutoff reads the grading state effective at the cutoff ------------------------------------


def test_f1_r2_a_later_regrade_does_not_rewrite_the_credit_banked_before_the_cutoff(tmp_path):
    """A is unassessed; B, on the same surface, certifies the LO before the
    previous session ends (minute 60); A is regraded at minute 120. At minute
    60 the LO was demonstrated, so A's regrade is not a gain since then."""

    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "composition": "conjunctive",
                                              "all_of": [_component(COMP_A)], "any_of": []})
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    sync_vault_state(vault, repository, clock=FrozenClock(NOW))
    lo = vault.learning_objects[LO_ID]

    attempt_a = _unassessed(vault, repository, "pi_comp_a", 5)
    assert all(unassessed_evidence_row(row.attribution_json) for row in repository.fetch_grading_evidence(attempt_a))
    attempt_b = _self_graded(vault, repository, "pi_comp_a", 10, "c1", 4)
    # One uncertain self-grade certifies nothing (``tests/certain_grade_helpers.py``).
    make_grade_certain(vault, repository, attempt_b, clock=FrozenClock(NOW + timedelta(minutes=10)))
    assert lo_certification(vault, repository, lo).demonstrated is True
    as_it_stood = facet_evidence_timelines(vault, repository, [COMP_A])[COMP_A]
    [b_then] = [point for point in as_it_stood if point.attempt_id == attempt_b]
    assert b_then.delta == pytest.approx(1.0)

    _regrade(vault, repository, attempt_a, 120, "c1", 4)
    make_grade_certain(vault, repository, attempt_a, clock=FrozenClock(NOW + timedelta(minutes=120)),
                       resolved_class="success")
    assert lo_certification(vault, repository, lo).demonstrated is True
    # The current curve (default path, unchanged): A's latest grading now holds
    # the surface's novelty, so B's credit is the repeat-discounted share.
    now_curve = facet_evidence_timelines(vault, repository, [COMP_A])[COMP_A]
    [b_now] = [point for point in now_curve if point.attempt_id == attempt_b]
    assert b_now.delta < 1.0

    # As of the session's end the LO was already demonstrated: nothing new.
    assert RC.demonstrated_since(vault, repository, [LO_ID], after=_stamp(60)) == []
    # Before B it was not: B's certification is the gain, dated by B.
    gains = RC.demonstrated_since(vault, repository, [LO_ID], after=_stamp(7))
    assert [(row["learning_object_id"], row["demonstrated_on"], row["attempt_id"]) for row in gains] == [
        (LO_ID, _stamp(10), attempt_b),
    ]


@pytest.mark.parametrize("version", ["mvp-0.7", LATEST_ALGORITHM_VERSION])
def test_f1_r2_the_as_of_curve_ignores_gradings_recorded_after_the_cutoff(tmp_path, version):
    """The timeline read as of a moment: an epoch written later is absent and a
    row superseded later still stands, so the curve ends where it stood (at
    the latest tag too, where the current epoch is chosen among live rows)."""

    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "composition": "conjunctive",
                                              "all_of": [_component(COMP_A)], "any_of": []})
    set_algorithm_version(paths, version)
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    sync_vault_state(vault, repository, clock=FrozenClock(NOW))

    attempt_a = _unassessed(vault, repository, "pi_comp_a", 5)
    attempt_b = _self_graded(vault, repository, "pi_comp_a", 10, "c1", 4)
    before = facet_evidence_timelines(vault, repository, [COMP_A])[COMP_A]
    _regrade(vault, repository, attempt_a, 120, "c1", 4)
    _regrade(vault, repository, attempt_b, 130, "c1", 0)

    as_of = facet_evidence_timelines(vault, repository, [COMP_A], as_of=_stamp(60))[COMP_A]
    assert [point.as_dict() for point in as_of] == [point.as_dict() for point in before]
    now = facet_evidence_timelines(vault, repository, [COMP_A])[COMP_A]
    assert [point.kind for point in now] == ["observation", "observation", "correction", "correction"]
    # Now B's credit is gone and A's regrade holds the surface: not the old curve.
    assert [point.as_dict() for point in now[:2]] != [point.as_dict() for point in before]


# -- uncredited embedded evidence answers no claim -------------------------------------------------

def test_f3_r2_embedded_only_credit_under_the_default_cap_leaves_the_claim_open(tmp_path):
    vault, repo = _embedded_world(tmp_path)
    share = vault.config.evidence.certification.max_embedded_credit_share
    assert share == 0.5  # the production default, read from the vault's own config
    session = _assisted_session(vault, repo)
    facet = vault.canonical_facet_id("recall")
    assert _claimed(vault, repo, session) == [facet]

    # Unassisted, full marks, and the trace shows recall exercised: recall gets
    # embedded credit only, which the default cap banks as nothing.
    own = _self_graded(vault, repo, EMBEDDED_ITEM, 200, "c1", 4)
    repo.insert_trace_exercised_facets(own, [{"facet_id": "recall", "observation_scope": "opportunistic",
                                              "evidence": "the trace shows it"}], clock=at(200))
    [point] = [p for p in facet_evidence_timelines(vault, repo, [facet])[facet] if p.attempt_id == own]
    assert point.attempt_credit > 0.0          # the uncapped contribution
    assert dict(point.capability_credit).get("recall", 0.0) == 0.0 and point.delta == 0.0
    assert _claimed(vault, repo, session) == [facet]


def test_f3_r2_embedded_credit_that_banks_answers_the_claim(tmp_path):
    """Control: with the cap off (share 1.0) the same embedded credit banks,
    so it is an unassisted success on the facet."""

    from tests.helpers import append_config_toml

    vault, repo = _embedded_world(tmp_path)
    append_config_toml(vault.root, """
    [evidence.certification]
    max_embedded_credit_share = 1.0
    """)
    vault = load_vault(vault.root)
    session = _assisted_session(vault, repo)
    vault.canonical_facet_id("recall")
    own = _self_graded(vault, repo, EMBEDDED_ITEM, 200, "c1", 4)
    repo.insert_trace_exercised_facets(own, [{"facet_id": "recall", "observation_scope": "opportunistic",
                                              "evidence": "the trace shows it"}], clock=at(200))
    assert _claimed(vault, repo, session) == []


@pytest.mark.parametrize("history, answered", [
    ("revoked", False),        # a success regraded to nothing
    ("standing", True),        # a success that stands
    ("regraded_up", True),     # a failure regraded to a success
    ("before_session", False), # a success made before the session, regraded after it
])
def test_f3_a_success_regraded_to_nothing_leaves_the_claim_open(tmp_path, history, answered):
    """A success regraded to nothing, through the real ledger (no timeline
    mocked with synthetic events): assisted work, then an unassisted
    attempt on the facet whose effective (latest) grading decides whether it
    answers the claim."""

    vault, repo = _embedded_world(tmp_path)
    if history == "before_session":
        old = _self_graded(vault, repo, RECALL_ITEM, -10, "c1", 4)
    session = _assisted_session(vault, repo)
    facet = vault.canonical_facet_id("recall")
    if history == "revoked":
        own = _self_graded(vault, repo, RECALL_ITEM, 200, "c1", 4)
        _regrade_rows(repo, own, 260, "c1", 0)
    elif history == "standing":
        _self_graded(vault, repo, RECALL_ITEM, 200, "c1", 4)
    elif history == "regraded_up":
        own = _self_graded(vault, repo, RECALL_ITEM, 200, "c1", 0)
        _regrade_rows(repo, own, 260, "c1", 4)
    else:
        _regrade_rows(repo, old, 250, "c1", 4)
    assert _claimed(vault, repo, session) == ([] if answered else [facet]), history


def _regrade_rows(repo, attempt_id: str, minutes: float, criterion: str, points: float) -> None:
    evidence_id = f"regrade_{attempt_id}_{int(minutes)}"
    repo.supersede_self_grade_rows(attempt_id, superseded_by_evidence_id=evidence_id, clock=at(minutes))
    repo.insert_grading_evidence(attempt_id, [{
        "id": evidence_id, "criterion_id": criterion, "points_awarded": float(points), "evidence": None,
        "notes": "regrade", "grader_tier": 1, "created_at": iso(minutes),
    }])
