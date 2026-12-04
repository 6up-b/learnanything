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


def _candidate(conn: sqlite3.Connection, candidate_id: str, item_id: str, created_at: str, *, chosen: str | None = None) -> None:
    conn.execute(
        "INSERT INTO scheduler_slate_candidates (id, slate_id, practice_item_id, rank, was_returned, chosen_attempt_id, "
        "selected_mode, priority, components_json, algorithm_version, created_at) "
        "VALUES (?, 'slate_x', ?, 1, 1, ?, 'recall', 1.0, '{}', 'mvp-0.79', ?)",
        (candidate_id, item_id, chosen, created_at),
    )


def _administration(conn: sqlite3.Connection, token: str, item_id: str, opened_at: str, *, state: str = "open",
                    attempt_id: str | None = None) -> None:
    conn.execute(
        "INSERT INTO check_administrations (administration_token, request_id, commitment_id, surface, session_id, "
        "practice_item_id, cold, state, protection_method, submission_id, attempt_id, opened_at, closed_at) "
        "VALUES (?, ?, 'cm_1', 'reader_inline', 'ps_1', ?, 1, ?, 'test', ?, ?, ?, ?)",
        (token, f"req_{token}", item_id, state, f"sub_{token}" if state == "submitted" else None, attempt_id, opened_at,
         None if state == "open" else opened_at),
    )


def test_a_queue_serving_since_the_answer_withholds_it(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    _candidate(conn, "cand_again", "item_quest", "2026-11-28T09:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None


def test_an_inline_administration_since_the_answer_withholds_it(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    _administration(conn, "adm_later", "item_quest", "2026-11-28T09:00:00Z", state="abandoned")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None


def test_an_open_protected_administration_of_the_item_withholds_it(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    _administration(conn, "adm_open", "item_quest", "2026-11-20T09:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None


def test_an_open_probe_presentation_of_the_item_withholds_it(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    conn.execute(
        "INSERT INTO probe_presentations (id, probe_episode_id, practice_item_id, state_segment_id, status, created_at, "
        "updated_at) VALUES ('pp_1', 'ep_1', 'item_quest', 'seg', 'served', '2026-11-20T09:00:00Z', '2026-11-20T09:00:00Z')"
    )

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None


def test_a_serving_in_the_same_second_that_is_not_the_answers_own_withholds_it(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    _served(conn, "item_quest", "2026-11-25T10:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None


def test_the_answers_own_serving_in_the_same_second_shows_it(conn: sqlite3.Connection) -> None:
    _served(conn, "item_quest", "2026-11-25T10:00:00Z")
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    conn.execute("UPDATE practice_attempts SET plan_presentation_id = 'pres_again' WHERE id = 'att_1'")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is not None


def test_a_newer_answer_in_the_same_second_withholds_the_older(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    _attempt(conn, "att_2", "item_quest", "2026-11-25T10:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None
    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_2") is not None


def test_a_direct_open_with_another_draft_in_progress_withholds_it(conn: sqlite3.Connection) -> None:
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    conn.execute("UPDATE practice_attempts SET submission_id = 'sub_answered' WHERE id = 'att_1'")
    conn.execute(
        "INSERT INTO session_checkpoints (session_id, current_practice_item_id, current_answer, focus_block_state_json, "
        "updated_at) VALUES ('ps_1', 'item_quest', '', ?, '2026-11-28T09:00:00Z')",
        ('{"practice": {"submissionId": "sub_new_serving"}}',),
    )

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is None
    conn.execute("UPDATE session_checkpoints SET focus_block_state_json = ? WHERE session_id = 'ps_1'",
                 ('{"practice": {"submissionId": "sub_answered"}}',))
    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is not None


def test_an_ended_sessions_leftover_draft_never_withholds_it(conn: sqlite3.Connection) -> None:
    # A draft left in a session that starting afresh ended: nobody can return to it, so it serves nothing.
    _attempt(conn, "att_1", "item_quest", "2026-11-25T10:00:00Z")
    conn.execute("UPDATE practice_attempts SET submission_id = 'sub_answered' WHERE id = 'att_1'")
    conn.execute("INSERT INTO sessions (id, started_at, ended_at) VALUES ('ps_old', '2026-11-24T09:00:00Z', "
                 "'2026-11-24T09:30:00Z')")
    conn.execute(
        "INSERT INTO session_checkpoints (session_id, current_practice_item_id, current_answer, focus_block_state_json, "
        "updated_at) VALUES ('ps_old', 'item_quest', '', ?, '2026-11-24T09:20:00Z')",
        ('{"practice": {"submissionId": "sub_left_behind"}}',),
    )

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_1") is not None


def test_the_newest_answer_is_the_ledgers_newest_not_the_last_row_written(conn: sqlite3.Connection) -> None:
    # An earlier answer written after a later one (an import, a copy): the ledger's order decides, not row numbers.
    _attempt(conn, "att_later", "item_quest", "2026-11-25T10:05:00Z")
    _attempt(conn, "att_earlier", "item_quest", "2026-11-25T10:00:00Z")

    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_later") is not None
    assert get_motivation_anchor(conn, "item_quest", attempt_id="att_earlier") is None
