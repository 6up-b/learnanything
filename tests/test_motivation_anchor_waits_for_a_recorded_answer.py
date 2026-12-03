"""The motivation anchor ("why I saved this") shows only after the vault holds the learner's answer to this serving.

Before, ``practice.motivation_anchor`` took the client's ``answered`` flag: any caller saying ``answered: true`` got
the anchor (a quote of the question's origin) before an answer existed, breaking the question's cold blindness.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from learnloop.companion.hunch import get_motivation_anchor

FIXTURE_HEAD = Path(__file__).resolve().parents[1] / "fixtures" / "migration_head" / "state.sqlite"


@pytest.fixture
def conn(tmp_path: Path) -> sqlite3.Connection:
    db_path = tmp_path / "state.sqlite"
    db_path.write_bytes(FIXTURE_HEAD.read_bytes())
    connection = sqlite3.connect(db_path)
    connection.execute(
        "INSERT INTO question_events (id, context, practice_item_id, question_md, answer_md, question_type, created_at, "
        "answer_status) VALUES ('qe_m1', 'reader', 'item_quest', 'Why does Jensen bound ELBO?', 'Because log is "
        "concave.', 'mechanism', '2026-11-12T10:00:00Z', 'answered')"
    )
    connection.execute(
        "INSERT INTO companion_exchange_context (question_event_id, desk_id, surface, goal_id, origin, created_at, "
        "motivation_excerpt) VALUES ('qe_m1', 'desk_vi', 'desk', 'goal_vi', 'live', '2026-11-12T10:00:00Z', "
        "'Debugging Exercise 5.14')"
    )
    yield connection
    connection.close()


def _attempt(conn: sqlite3.Connection, attempt_id: str, item_id: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO practice_attempts (id, practice_item_id, learning_object_id, subject, concept, practice_mode, "
        "attempt_type, learner_answer_md, evidence_facets_json, evidence_weights_json, rubric_score, correctness, "
        "confidence, latency_seconds, hints_used, created_at, updated_at, primed) VALUES (?, ?, 'lo_elbo', 'ml', "
        "'ELBO', 'recall', 'independent_attempt', 'ans', '[]', '{}', 1, 1, 4, 30, 0, ?, ?, 0)",
        (attempt_id, item_id, created_at, created_at),
    )


def _served(conn: sqlite3.Connection, item_id: str, served_at: str) -> None:
    conn.execute(
        "INSERT INTO plan_presentations (id, block_id, practice_item_id, origin, served_at) "
        "VALUES ('pres_again', 'blk_2', ?, 'chooser', ?)",
        (item_id, served_at),
    )


def test_no_recorded_answer_no_anchor(conn: sqlite3.Connection) -> None:
    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_claimed") is None
    assert get_motivation_anchor(conn, "item_quest", attempt_id=None) is None


def test_the_answer_to_this_serving_shows_the_anchor(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")

    anchor = get_motivation_anchor(conn, "item_quest", attempt_id="att_1")

    assert anchor is not None and "Debugging Exercise 5.14" in anchor["origin_summary"]


def test_an_answer_to_another_question_does_not_count(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_other", "item_other", "2026-11-25T10:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_other") is None


def test_served_again_since_the_answer_the_anchor_waits_for_the_new_one(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    _served(conn, "item_quest", "2026-11-28T09:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None
    _attempt(conn, "att_2", "item_quest", "2026-11-28T09:05:00Z")
    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None
    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_2") is not None
