"""The wrap-up's ● receipts come from certification crossings replayed from the grading ledger, through the sidecar's
own reader: an answer that certified nothing in one session is never labelled by a certification made later.

Before, a ● went to any unaided answer on a facet whose ledger cell's ``updated_at`` was at or after it, so a failed
answer took the credit of a later pass on another item (and of any later ledger update).
"""

from __future__ import annotations

from contextlib import closing
from datetime import timedelta

from learnloop.attempts.attempts import (
    ApplyAttemptInput, AttemptDraft, ResolvedGrade, apply_attempt, assessed_rubric_score,
)
from learnloop.attempts.grading import resolved_rubric
from learnloop.attempts.grading_support import UNVERIFIED_REVIEW_REASON
from learnloop.clock import FrozenClock
from learnloop.ids import new_ulid
from learnloop.daily_plan.adherence.wrap_up import build_wrap_up_summary
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.goals.goal_certification import lo_certification
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.vault.loader import load_vault
from learnloop_sidecar.handlers.knowledge_map_v3 import certified_since
from tests.certain_grade_helpers import make_grade_certain
from tests.goal_certification_any_of_helpers import COMP_A, LO_ID, _component, build_vault
from tests.helpers import NOW
from tests.reader_recap_review_r2_helpers import _self_graded


def _iso(minutes: float) -> str:
    return (NOW + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _unproven(vault, repository, item_id: str, minutes: float) -> str:
    """An unaided answer in the session that certified nothing (its one criterion left unassessed)."""

    rubric = resolved_rubric(vault, vault.practice_items[item_id])
    attempt_id = new_ulid()
    apply_attempt(vault, repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=item_id, learner_answer_md="Another route.", attempt_type="independent_attempt"),
        attempt_id=attempt_id,
        grade=ResolvedGrade(
            rubric_score=assessed_rubric_score(rubric, {"c1": 0.0}, [], unassessed_criterion_ids=("c1",)),
            criterion_points={"c1": 0.0},
            evidence_rows=[{"id": new_ulid(), "criterion_id": "c1", "points_awarded": 0.0, "evidence": "unverified",
                            "notes": None, "local_grader_id": "test", "grader_tier": 1, "created_at": _iso(minutes)}],
            error_attributions=[], grader_confidence=0.9, confidence=3,
            manual_review_reason=UNVERIFIED_REVIEW_REASON, feedback_md="", repair_suggestions=[],
        ),
        unverified_criterion_ids=("c1",),
    ), clock=FrozenClock(NOW + timedelta(minutes=minutes)))
    return attempt_id


def test_an_answer_takes_no_credit_from_a_certification_made_in_a_later_session(tmp_path):
    paths = build_vault(tmp_path / "vault", {"id": "recipe_main", "composition": "conjunctive",
                                              "all_of": [_component(COMP_A)], "any_of": []})
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    sync_vault_state(vault, repository, clock=FrozenClock(NOW))
    missed = _unproven(vault, repository, "pi_comp_a", 5)
    passed = _self_graded(vault, repository, "pi_comp_a", 65, "c1", 4)
    make_grade_certain(vault, repository, passed, clock=FrozenClock(NOW + timedelta(minutes=65)))
    assert lo_certification(vault, repository, vault.learning_objects[LO_ID]).demonstrated is True
    passes = [passed]
    with repository.connection() as connection:
        connection.execute("INSERT INTO sessions (id, started_at, ended_at) VALUES ('s1', ?, ?)", (_iso(0), _iso(30)))
        connection.execute("INSERT INTO sessions (id, started_at, ended_at) VALUES ('s2', ?, ?)", (_iso(60), _iso(90)))
        connection.execute("UPDATE practice_attempts SET session_id = 's1' WHERE id = ?", (missed,))
        for each in passes:
            connection.execute("UPDATE practice_attempts SET session_id = 's2' WHERE id = ?", (each,))
        connection.commit()
    read = certified_since(vault, repository)

    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        first = build_wrap_up_summary(connection, _iso(0)[:10], session_id="s1", now=_iso(120), certified_since=read)
        second = build_wrap_up_summary(connection, _iso(60)[:10], session_id="s2", now=_iso(120), certified_since=read)

    assert first["peak_receipts"] == []
    assert [(r["attempt_id"], r["kind"]) for r in second["peak_receipts"]] == [(passed, "demonstrated_cold")]
