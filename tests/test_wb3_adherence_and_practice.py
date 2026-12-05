"""Tests for WB3 Workstream 5: Daily Adherence, Habit Architecture & Practice Craft (DA1–DA8)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

from learnloop.daily_plan.adherence.ambient import build_ambient_thread
from learnloop.daily_plan.adherence.cliffhangers import latest_cliffhanger, record_cliffhanger
from learnloop.daily_plan.adherence.deferrals import active_deferred_item_ids, defer_item
from learnloop.daily_plan.adherence.ignition import build_launch_surface
from learnloop.daily_plan.adherence.pause_days import active_pause_days, compute_humane_streak, set_pause_day
from learnloop.daily_plan.adherence.rings import compute_28d_trends, compute_daily_rings
from learnloop.daily_plan.adherence.wrap_up import build_wrap_up_summary
from learnloop.algorithm_versions import WB3_ALGORITHM_VERSION
from learnloop.companion.hunch import (
    format_question_with_hunch,
    get_motivation_anchor,
    validate_learner_hunch,
)
from learnloop.db.connection import connect
from learnloop.figures.overlay_step import AMBER_DASHED_STYLE, OverlayStepError, build_learner_step_overlay
from learnloop.attempts.reactions import (
    format_reactions_for_llm_context,
    reactions_for_attempt,
    record_attempt_reaction,
)
from learnloop.recognition.setup_only import (
    TEMPLATE_KIND,
    build_setup_only_prompt,
    format_setup_only_grader_input,
)

FIXTURE_HEAD = Path(__file__).resolve().parents[1] / "fixtures" / "migration_head" / "state.sqlite"


@pytest.fixture
def conn(tmp_path: Path) -> sqlite3.Connection:
    db_path = tmp_path / "state.sqlite"
    db_path.write_bytes(FIXTURE_HEAD.read_bytes())
    connection = sqlite3.connect(db_path)
    yield connection
    connection.close()


def _insert_attempt(
    conn: sqlite3.Connection,
    *,
    attempt_id: str,
    item_id: str,
    created_at: str,
    correctness: float = 0.9,
    hints_used: int = 0,
    primed: int = 0,
    session_id: str | None = None,
    learning_object_id: str = "lo_elbo",
    concept: str = "ELBO",
    attempt_type: str = "independent_attempt",
) -> None:
    conn.execute(
        "INSERT INTO practice_attempts ("
        "id, practice_item_id, learning_object_id, subject, concept, practice_mode, attempt_type, "
        "learner_answer_md, evidence_facets_json, evidence_weights_json, rubric_score, correctness, "
        "confidence, latency_seconds, hints_used, created_at, updated_at, session_id, primed"
        ") VALUES (?, ?, ?, 'ml', ?, 'recall', ?, 'ans', '[]', '{}', ?, ?, 4, 30, ?, ?, ?, ?, ?)",
        (
            attempt_id,
            item_id,
            learning_object_id,
            concept,
            attempt_type,
            correctness,
            correctness,
            hints_used,
            created_at,
            created_at,
            session_id,
            primed,
        ),
    )


def _insert_item_state(
    conn: sqlite3.Connection,
    *,
    item_id: str,
    stability: float = 12.0,
    difficulty: float = 5.0,
    retrievability: float = 0.92,
    due_at: str = "2026-11-26T00:00:00Z",
    last_attempt_at: str = "2026-11-24T12:00:00Z",
) -> None:
    conn.execute(
        "INSERT INTO practice_item_state ("
        "practice_item_id, difficulty, stability, retrievability, due_at, active, content_hash, "
        "last_attempt_at, updated_at"
        ") VALUES (?, ?, ?, ?, ?, 1, 'hash1', ?, ?)",
        (item_id, difficulty, stability, retrievability, due_at, last_attempt_at, last_attempt_at),
    )


# ---------------------------------------------------------------------------
# DA4: Pause Days, Humane Streak, 14-day rhythm, Fresh Start > 2d
# ---------------------------------------------------------------------------


def test_pause_days_preserve_streak_honestly_and_cancel_replays(conn: sqlite3.Connection) -> None:
    # Active Nov 20, 21, 23, 24; Nov 22 paused as rest day.
    _insert_attempt(conn, attempt_id="a1", item_id="i1", created_at="2026-11-20T10:00:00Z")
    _insert_attempt(conn, attempt_id="a2", item_id="i1", created_at="2026-11-21T10:00:00Z")
    _insert_attempt(conn, attempt_id="a3", item_id="i1", created_at="2026-11-23T10:00:00Z")
    _insert_attempt(conn, attempt_id="a4", item_id="i1", created_at="2026-11-24T10:00:00Z")
    set_pause_day(conn, "2026-11-22", action="pause", reason="travel", note="Flight day")

    streak = compute_humane_streak(conn, "2026-11-24")
    assert streak["streak_days"] == 4
    assert streak["paused_days_in_streak"] == 1
    assert streak["fresh_start_needed"] is False
    assert "4-day streak" in streak["label"]
    assert "1 rest day paused" in streak["label"]
    assert len(streak["14_day_rhythm"]) == 14
    dot_22 = next(d for d in streak["14_day_rhythm"] if d["day"] == "2026-11-22")
    assert dot_22["status"] == "paused" and dot_22["reason"] == "travel"

    # Append-only cancel event removes the pause without UPDATE/DELETE.
    set_pause_day(conn, "2026-11-22", action="cancel", reason="travel")
    assert "2026-11-22" not in active_pause_days(conn)
    after_cancel = compute_humane_streak(conn, "2026-11-24")
    assert after_cancel["streak_days"] == 2
    assert after_cancel["paused_days_in_streak"] == 0

    # Verify table is strictly append-only (trigger blocks UPDATE).
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE adherence_pause_days SET action = 'pause'")


def test_fresh_start_triggers_strictly_after_two_unpaused_gap_days(conn: sqlite3.Connection) -> None:
    _insert_attempt(conn, attempt_id="a_old", item_id="i1", created_at="2026-11-10T10:00:00Z")

    # 2 unpaused days later (Nov 12): gap == 2 -> not > 2 -> False.
    s_day2 = compute_humane_streak(conn, "2026-11-12")
    assert s_day2["unpaused_gap_days"] == 2
    assert s_day2["fresh_start_needed"] is False

    # 3 unpaused days later (Nov 13): gap == 3 > 2 -> True!
    s_day3 = compute_humane_streak(conn, "2026-11-13")
    assert s_day3["unpaused_gap_days"] == 3
    assert s_day3["fresh_start_needed"] is True

    # Marking Nov 11 as paused lowers unpaused gap to 2 -> Fresh Start suppressed honestly.
    set_pause_day(conn, "2026-11-11", action="pause", reason="rest")
    s_paused = compute_humane_streak(conn, "2026-11-13")
    assert s_paused["unpaused_gap_days"] == 2
    assert s_paused["fresh_start_needed"] is False


# ---------------------------------------------------------------------------
# DA4: 3-Arc Calm Daily Rings & 28-Day Tier-1 Capability Trends
# ---------------------------------------------------------------------------


def test_three_arc_rings_and_28d_tier1_trends(conn: sqlite3.Connection) -> None:
    # Prior 14d (Nov 1..Nov 11): lower cold correctness (0.6).
    _insert_attempt(conn, attempt_id="p1", item_id="i1", created_at="2026-11-05T10:00:00Z", correctness=0.6)
    _insert_attempt(conn, attempt_id="p2", item_id="i2", created_at="2026-11-08T10:00:00Z", correctness=0.6)
    # Recent 14d (Nov 12..Nov 25): higher cold correctness (0.9) + 3 reps today.
    _insert_attempt(conn, attempt_id="r1", item_id="i1", created_at="2026-11-25T09:00:00Z", correctness=0.9)
    _insert_attempt(conn, attempt_id="r2", item_id="i2", created_at="2026-11-25T09:10:00Z", correctness=0.95)
    _insert_attempt(conn, attempt_id="r3", item_id="i3", created_at="2026-11-25T09:20:00Z", correctness=0.85)
    # Add a learner pad write today to close the outer Reading & Synthesis ring.
    conn.execute(
        "INSERT INTO pads (pad_id, kind, title, kept, version, created_at, updated_at) "
        "VALUES ('pad1', 'running', 'Notes', 1, 1, '2026-11-25T09:30:00Z', '2026-11-25T09:30:00Z')"
    )
    conn.execute(
        "INSERT INTO pad_block_versions "
        "(version_id, block_id, pad_id, position_key, kind, body_md, payload_json, provenance, tombstone, created_at) "
        "VALUES ('v1', 'b1', 'pad1', 'a0', 'text', 'Jensen step insight', '{}', 'learner', 0, '2026-11-25T09:30:00Z')"
    )

    rings = compute_daily_rings(conn, "2026-11-25", planned_recall_target=3)
    assert rings["rings"]["show_up"]["closed"] is True
    assert rings["rings"]["active_recall"]["closed"] is True
    assert rings["rings"]["reading_synthesis"]["closed"] is True
    assert rings["all_closed"] is True

    trends = compute_28d_trends(conn, "2026-11-25")
    assert trends["cold_check_fluency"]["direction"] == "up"
    assert trends["cold_check_fluency"]["arrow"] == "↑"
    assert "↑" in trends["summary_line"]


# ---------------------------------------------------------------------------
# DA5: Exponential-Backoff Deferrals (1d -> 3d -> 7d), 3x Triage, Zero FSRS Penalty
# ---------------------------------------------------------------------------


def test_not_right_now_backoff_1_3_7_triage_and_zero_fsrs_mutation(conn: sqlite3.Connection) -> None:
    _insert_item_state(conn, item_id="item_sigh", stability=14.5, difficulty=4.2, retrievability=0.88)
    before_state = conn.execute(
        "SELECT difficulty, stability, retrievability, due_at, active, last_attempt_at "
        "FROM practice_item_state WHERE practice_item_id = 'item_sigh'"
    ).fetchone()

    d1 = defer_item(conn, "item_sigh", now="2026-11-20T10:00:00Z")
    assert d1["defer_count_in_run"] == 1
    assert d1["backoff_days"] == 1
    assert d1["backoff_until"] == "2026-11-21T10:00:00Z"
    assert d1["needs_triage"] is False
    assert d1["fsrs_penalty"] is False

    d2 = defer_item(conn, "item_sigh", now="2026-11-21T11:00:00Z")
    assert d2["defer_count_in_run"] == 2
    assert d2["backoff_days"] == 3
    assert d2["backoff_until"] == "2026-11-24T11:00:00Z"
    assert d2["needs_triage"] is False

    d3 = defer_item(conn, "item_sigh", now="2026-11-24T12:00:00Z")
    assert d3["defer_count_in_run"] == 3
    assert d3["backoff_days"] == 7
    assert d3["backoff_until"] == "2026-12-01T12:00:00Z"
    assert d3["needs_triage"] is True
    assert d3["triage_state"] == "pending"
    assert "rewrite" in (d3["triage_prompt"] or "").lower()

    # Item is suppressed during active backoff window.
    assert "item_sigh" in active_deferred_item_ids(conn, now="2026-11-26T00:00:00Z")
    assert "item_sigh" not in active_deferred_item_ids(conn, now="2026-12-02T00:00:00Z")

    # Zero FSRS mutation!
    after_state = conn.execute(
        "SELECT difficulty, stability, retrievability, due_at, active, last_attempt_at "
        "FROM practice_item_state WHERE practice_item_id = 'item_sigh'"
    ).fetchone()
    assert after_state == before_state

    # An intervening attempt resets the deferral run back to 1d.
    _insert_attempt(conn, attempt_id="att_reset", item_id="item_sigh", created_at="2026-12-02T10:00:00Z")
    d_after = defer_item(conn, "item_sigh", now="2026-12-03T10:00:00Z")
    assert d_after["defer_count_in_run"] == 1
    assert d_after["backoff_days"] == 1
    assert d_after["needs_triage"] is False


# ---------------------------------------------------------------------------
# DA7: attempt_reactions Blind-Grader & FSRS Isolation + Plain-Word Context
# ---------------------------------------------------------------------------


def test_attempt_reactions_isolation_return_bridge_and_plain_word_rendering(conn: sqlite3.Connection) -> None:
    _insert_item_state(conn, item_id="item_elbo", stability=9.0, difficulty=5.5, retrievability=0.9)
    _insert_attempt(conn, attempt_id="att_1", item_id="item_elbo", created_at="2026-11-25T10:00:00Z", correctness=0.95)
    conn.execute(
        "INSERT INTO desks (desk_id, title, position, version, created_at, updated_at, posture) "
        "VALUES ('desk_vi', 'Variational Inference', 0, 1, '2026-11-25T09:00:00Z', '2026-11-25T09:00:00Z', 'syllabus')"
    )
    conn.execute(
        "INSERT INTO question_event_spans (question_event_id, extraction_id, span_id, role, quality, learning_object_id) "
        "VALUES ('qe_1', 'ext_bishop', 'span_10_3', 'selection', 'exact_selection', 'lo_elbo')"
    )

    before_fsrs = conn.execute(
        "SELECT difficulty, stability, retrievability, due_at FROM practice_item_state WHERE practice_item_id = 'item_elbo'"
    ).fetchone()

    rec = record_attempt_reaction(conn, "att_1", "parroting")
    assert rec["reaction"] == "parroting"
    assert rec["affects_fsrs"] is False
    assert rec["affects_blind_grader"] is False
    assert rec["return_bridge"] is not None
    assert rec["return_bridge"]["extraction_id"] == "ext_bishop"
    assert rec["return_bridge"]["span_id"] == "span_10_3"
    assert rec["return_bridge"]["desk_id"] == "desk_vi"

    # already_solid does NOT trigger return bridge.
    rec_solid = record_attempt_reaction(conn, "att_1", "already_solid")
    assert rec_solid["return_bridge"] is None

    # FSRS untouched.
    after_fsrs = conn.execute(
        "SELECT difficulty, stability, retrievability, due_at FROM practice_item_state WHERE practice_item_id = 'item_elbo'"
    ).fetchone()
    assert after_fsrs == before_fsrs

    rows = reactions_for_attempt(conn, "att_1")
    assert [r["reaction"] for r in rows] == ["parroting", "already_solid"]

    plain = format_reactions_for_llm_context(rows, attempt_correctness=0.95)
    assert plain == "answered right, marked: parroting, already solid"
    assert format_reactions_for_llm_context(["fuzzy_why"], attempt_correctness=0.4) == "missed, marked: fuzzy why"

    # Verify blind grader modules do not import learnloop.attempts.reactions.
    blind_grader_path = Path(__file__).resolve().parents[1] / "src" / "learnloop" / "attempts" / "blind_grading.py"
    if blind_grader_path.exists():
        assert "attempt_reactions" not in blind_grader_path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# DA8: Motivation Anchors strictly post-answer & user-authored/goal-linked only
# ---------------------------------------------------------------------------


def test_motivation_anchor_hidden_pre_answer_and_strictly_scoped(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT INTO question_events "
        "(id, context, practice_item_id, question_md, answer_md, question_type, created_at, answer_status) "
        "VALUES ('qe_m1', 'reader', 'item_quest', 'Why does Jensen bound ELBO?', 'Because log is concave.', "
        "'mechanism', '2026-11-12T10:00:00Z', 'answered')"
    )
    conn.execute(
        "INSERT INTO companion_exchange_context "
        "(question_event_id, desk_id, surface, goal_id, origin, created_at, motivation_excerpt) "
        "VALUES ('qe_m1', 'desk_vi', 'desk', 'goal_vi_quest', 'live', '2026-11-12T10:00:00Z', "
        "'Debugging Exercise 5.14 in Variational Inference Quest')"
    )

    # Pre-answer (no answer recorded): MUST ALWAYS return None!
    assert get_motivation_anchor(conn, "item_quest", attempt_id=None, is_goal_linked=True) is None
    assert get_motivation_anchor(conn, "item_quest", attempt_id=None, is_user_authored=True) is None

    _insert_attempt(conn, attempt_id="att_quest", item_id="item_quest", created_at="2026-11-25T10:00:00Z")
    _insert_attempt(conn, attempt_id="att_generic", item_id="item_generic_system", created_at="2026-11-25T10:00:00Z")
    # Generic system item (neither user-authored nor goal-linked): MUST return None even post-answer!
    assert get_motivation_anchor(conn, "item_generic_system", attempt_id="att_generic") is None

    # Goal-linked item post-answer: returns collapsed autobiographical origin anchor.
    anchor = get_motivation_anchor(conn, "item_quest", attempt_id="att_quest")
    assert anchor is not None
    assert anchor["toggle_label"] == "why I saved this ▸"
    assert anchor["collapsed_by_default"] is True
    assert "Debugging Exercise 5.14" in anchor["origin_summary"]
    assert anchor["goal_id"] == "goal_vi_quest"


# ---------------------------------------------------------------------------
# DA6: RE3 setup_only micro-drill & blind grader input
# ---------------------------------------------------------------------------


def test_re3_setup_only_prompt_and_blind_grader_input() -> None:
    drill = build_setup_only_prompt(
        practice_item_id="item_ode",
        concept="Separation of variables",
        source_problem="Solve dy/dx = 2xy with y(0) = 1.",
        focus="first_move",
        friendly_numbers={"y(0)": 1, "k": 2},
        estimated_seconds=60,
    )
    assert drill["template_kind"] == TEMPLATE_KIND == "setup_only"
    assert drill["pen_free"] is True
    assert 45 <= drill["estimated_seconds"] <= 90
    assert "y(0) = 1" in drill["prompt"]
    assert "first symbolic move" in drill["prompt"].lower()

    grader_in = format_setup_only_grader_input(drill, "Divide by y and integrate both sides: dy/y = 2x dx.")
    assert grader_in["grading_scope"] == "setup_and_first_move_only"
    assert grader_in["penalize_missing_full_arithmetic"] is False
    assert "learner_hunch" not in grader_in
    assert "attempt_reactions" not in grader_in


# ---------------------------------------------------------------------------
# DA1, DA3, DA5: Launch Surface, Evergreen Revisit, Wrap-Up & Ambient Thread
# ---------------------------------------------------------------------------


def test_launch_surface_wrap_up_evergreen_and_ambient_no_debt_count(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT INTO desks (desk_id, title, position, version, created_at, updated_at, posture) "
        "VALUES ('desk_1', 'Bishop Ch. 10', 0, 1, '2026-11-20T10:00:00Z', '2026-11-24T10:00:00Z', 'syllabus')"
    )
    record_cliffhanger(conn, "Check sign of KL term in eq. (10.3)", desk_id="desk_1")
    assert latest_cliffhanger(conn)["text"] == "Check sign of KL term in eq. (10.3)"

    # Seed active library items (9 solid, 1 due/deferred) in a clean state table.
    conn.execute("DELETE FROM practice_item_state")
    for idx in range(10):
        _insert_item_state(
            conn,
            item_id=f"lib_{idx}",
            stability=30.0 if idx < 9 else 1.5,
            retrievability=0.95 if idx < 9 else 0.55,
            due_at="2026-11-25T00:00:00Z" if idx == 9 else "2026-12-20T00:00:00Z",
            last_attempt_at="2026-11-24T12:00:00Z",
        )
    # Defer lib_9 so Ignition skips it cleanly.
    defer_item(conn, "lib_9", now="2026-11-25T08:00:00Z")

    # Seed a 20-day-old Distilled pad block for Evergreen revisit.
    conn.execute(
        "INSERT INTO pads (pad_id, kind, title, kept, home_desk_id, version, created_at, updated_at) "
        "VALUES ('pad_ev', 'running', 'VI Notes', 1, 'desk_1', 1, '2026-11-01T10:00:00Z', '2026-11-01T10:00:00Z')"
    )
    conn.execute(
        "INSERT INTO pad_block_versions "
        "(version_id, block_id, pad_id, position_key, kind, body_md, payload_json, provenance, tombstone, created_at) "
        "VALUES ('v_ev', 'b_ev', 'pad_ev', 'a0', 'text', 'Mean-field drops posterior covariance.', '{}', "
        "'learner', 0, '2026-11-01T10:00:00Z')"
    )

    surface = build_launch_surface(
        conn,
        SimpleNamespace(algorithms=SimpleNamespace(algorithm_version=WB3_ALGORITHM_VERSION)),
        "2026-11-25",
    )
    assert surface["enabled"] is True
    assert surface["headline"] == "Check sign of KL term in eq. (10.3)"
    assert surface["headline_source"] == "cliffhanger"
    # The router picks the plan's first question when the step is pressed; the card names none.
    assert surface["ignition_step"]["kind"] == "plan_next"
    assert surface["ignition_step"]["practice_item_id"] is None
    assert surface["evergreen_revisit"] is not None
    assert surface["evergreen_revisit"]["age_days"] >= 14
    assert surface["evergreen_revisit"]["estimated_seconds"] == 90

    # Zero-Sigh wrap-up: display-only whole-library stability + Peak-End ● receipts.
    _insert_attempt(conn, attempt_id="today_1", item_id="lib_0", created_at="2026-11-25T14:00:00Z", correctness=0.92)
    wrap = build_wrap_up_summary(conn, "2026-11-25")
    assert wrap["display_only"] is True
    assert wrap["whole_library_solid_pct"] is not None and wrap["whole_library_solid_pct"] >= 80
    # A high score alone earns no ●: nothing it answered is certified (the receipts by certification are pinned in
    # tests/test_demonstrated_needs_certification_not_a_number.py).
    assert wrap["peak_receipts"] == []
    assert "remain solid" in wrap["context_line"]

    # Ambient thread rotates across cliffhanger / desk_thread / ignition and NEVER exposes debt counts!
    seen_kinds = set()
    for rot in range(3):
        amb = build_ambient_thread(conn, "2026-11-25", rotation_index=rot)
        seen_kinds.add(amb["kind"])
        serialized = json.dumps(amb).lower()
        assert "items due" not in serialized
        assert "overdue" not in serialized
        assert "due_count" not in serialized
    assert seen_kinds == {"cliffhanger", "desk_thread", "ignition"}


# ---------------------------------------------------------------------------
# DA8: Figure "Test My Step" Overlay
# ---------------------------------------------------------------------------


def test_figure_overlay_learner_step_expression_and_params() -> None:
    fig_spec = {
        "spec_version": "ifs-v1",
        "kind": "illustrative",
        "demonstrates": "Gaussian bell curve",
        "parameters": [
            {"name": "mu", "label": "mean", "min": -5.0, "max": 5.0, "step": 0.5, "default": 0.0},
            {"name": "sigma", "label": "std", "min": 0.2, "max": 3.0, "step": 0.1, "default": 1.0},
        ],
        "panels": [
            {
                "kind": "function_plot",
                "x": {"var": "x", "min": -4.0, "max": 4.0},
                "series": [{"expr": "exp(-0.5 * ((x - mu) / sigma)^2)", "label": "ground truth"}],
            }
        ],
    }

    expr_overlay = build_learner_step_overlay("exp(-0.5 * x^2) * 0.5", fig_spec, label="My step")
    assert expr_overlay["kind"] == "expression"
    assert expr_overlay["style"] == AMBER_DASHED_STYLE
    assert expr_overlay["help_only"] is True
    assert expr_overlay["certification_eligible"] is False
    assert len(expr_overlay["xs"]) == len(expr_overlay["ys"]) == 121
    assert expr_overlay["finite_count"] == 121

    param_overlay = build_learner_step_overlay({"mu": 1.5, "sigma": 0.5}, fig_spec)
    assert param_overlay["kind"] == "parameters"
    assert param_overlay["parameter_overrides"] == {"mu": 1.5, "sigma": 0.5}
    assert param_overlay["finite_count"] == 121

    # Invalid / unsafe syntax is cleanly rejected by the safe grammar parser.
    with pytest.raises(OverlayStepError):
        build_learner_step_overlay("__import__('os').system('echo hi')", fig_spec)


# ---------------------------------------------------------------------------
# DA2: Companion Ask learner_hunch persistence & prompt delivery + Adherence RPCs
# ---------------------------------------------------------------------------


def test_hunch_validation_and_formatting() -> None:
    assert validate_learner_hunch("   ") is None
    assert validate_learner_hunch("  Because log is concave  ") == "Because log is concave"
    formatted = format_question_with_hunch("Why does ELBO lower-bound log p(x)?", "Because log is concave")
    assert "Because log is concave" in formatted
    assert format_question_with_hunch("Plain Q?", None) == "Plain Q?"


def test_companion_ask_persists_hunch_pins_symbols_and_passes_hunch_to_prompt(tmp_path: Path, monkeypatch) -> None:
    from tests.companion_rd3a_helpers import HeldTutor, ask_params, seed_desk, wait_job, workbench_contexts
    from tests.reading_path_fixtures import call

    with workbench_contexts(tmp_path, monkeypatch) as make:
        tutor = HeldTutor(hold=False)
        _paths, ctx, repository, _spans = make(tutor)
        seed_desk(ctx)

        call(
            ctx,
            "companion.ask",
            ask_params(
                "req_hunch",
                surface="desk",
                deskId="d1",
                learnerHunch="I think Jensen's inequality flips the sign because log is concave.",
                pinnedSpanIds=["span_pin_1", "span_pin_2"],
                recentSymbolLookups=["L(q)", "KL(q||p)"],
            ),
        )
        done = wait_job(ctx, "req_hunch")
        assert done["status"] == "done"
        assert done["contextRecorded"] is True
        qid = done["questionEventId"]

        with closing(connect(repository.sqlite_path, read_only=True)) as c:
            row = c.execute(
                "SELECT learner_hunch, pinned_span_ids_json, recent_symbol_lookups_json "
                "FROM companion_exchange_context WHERE question_event_id = ?",
                (qid,),
            ).fetchone()
        assert row is not None
        assert row[0] == "I think Jensen's inequality flips the sign because log is concave."
        assert json.loads(row[1]) == ["span_pin_1", "span_pin_2"]
        assert json.loads(row[2]) == ["L(q)", "KL(q||p)"]

        # Companion prompt received the learner's pre-reveal hunch.
        assert any("Jensen's inequality flips the sign" in str(p) for p in tutor.prompts)


def test_adherence_sidecar_rpcs_registered_and_callable(tmp_path: Path, monkeypatch) -> None:
    import learnloop_sidecar.handlers.adherence as adherence_handler
    from learnloop_sidecar.registry import METHOD_REGISTRY
    from tests.companion_rd3a_helpers import HeldTutor, workbench_contexts
    from tests.reading_path_fixtures import call

    for rpc in adherence_handler.ADHERENCE_RPCS:
        assert rpc in METHOD_REGISTRY
    assert "figure.overlay_learner_step" not in adherence_handler.ADHERENCE_PHONE_RPCS
    assert "adherence.launch_surface" in adherence_handler.ADHERENCE_PHONE_RPCS

    with workbench_contexts(tmp_path, monkeypatch) as make:
        tutor = HeldTutor(hold=False)
        _paths, ctx, _repository, _spans = make(tutor)

        cliff = call(ctx, "adherence.set_cliffhanger", {"text": "Revisit eq. (10.3) sign"})
        assert cliff["cliffhanger"]["text"] == "Revisit eq. (10.3) sign"

        paused = call(ctx, "adherence.set_pause_day", {"day": "2026-11-24", "action": "pause", "reason": "rest"})
        assert paused["event"]["paused"] is True

        launch = call(ctx, "adherence.launch_surface", {"today": "2026-11-25"})
        assert launch["headline"] == "Revisit eq. (10.3) sign"
        assert "rings" in launch and "streak" in launch

        ambient = call(ctx, "adherence.ambient_thread", {"today": "2026-11-25", "rotationIndex": 0})
        assert ambient["kind"] == "cliffhanger"
        assert "items due" not in json.dumps(ambient).lower()

        wrap = call(ctx, "adherence.wrap_up_summary", {"today": "2026-11-25"})
        assert wrap["displayOnly"] is True

        d1 = call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_rpc_1"})
        assert d1["backoffDays"] == 1 and d1["needsTriage"] is False

        react = call(ctx, "practice.record_reaction", {"attemptId": "att_rpc_1", "reaction": "fuzzy_why"})
        assert react["reaction"] == "fuzzy_why" and react["affectsFsrs"] is False

        hidden = call(ctx, "practice.motivation_anchor", {"practiceItemId": "pi_rpc_1", "attemptId": "att_rpc_1", "isUserAuthored": True})
        assert hidden["visible"] is False and hidden["anchor"] is None

        with _repository.connection() as connection:
            _insert_attempt(connection, attempt_id="att_rpc_1", item_id="pi_rpc_1", created_at="2026-11-25T10:00:00Z")
            connection.commit()
        shown = call(ctx, "practice.motivation_anchor", {"practiceItemId": "pi_rpc_1", "attemptId": "att_rpc_1", "isUserAuthored": True})
        assert shown["visible"] is True and shown["anchor"]["toggleLabel"] == "why I saved this ▸"

        overlay = call(
            ctx,
            "figure.overlay_learner_step",
            {
                "expression": "x^2",
                "figureSpec": {
                    "spec_version": "ifs-v1",
                    "kind": "illustrative",
                    "demonstrates": "Parabola",
                    "panels": [
                        {
                            "kind": "function_plot",
                            "x": {"var": "x", "min": -2.0, "max": 2.0},
                            "series": [{"expr": "x^2 + 1", "label": "shifted"}],
                        }
                    ],
                },
            },
        )
        assert overlay["helpOnly"] is True and overlay["certificationEligible"] is False
        assert overlay["style"]["strokeDasharray"] == "6 4"
