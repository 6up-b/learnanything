"""WB3's "demonstrated" labels follow the vault's certification, never a hand-set number.

Before, the reading path called an LO demonstrated after one unaided attempt at correctness >= 0.8, or with no cold
pass at all when its mastery mean reached 0.85; the knowledge map's strip, delta and receipts used the same 0.8 (and
"worked with help" for any unaided answer >= 0.5); the wrap-up's "remain solid" was retrievability >= 0.85 and its ●
receipts any answer >= 0.8 without hint or prime. Demonstrated is now the canonical certification credit
(``goals.certification``), "worked with help" the canonical assisted test, and "solid" the scheduler's own "not
due yet".
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from learnloop.curriculum.knowledge_map_transparency import capability_receipts, delta_snapshot, progress_summary
from learnloop.curriculum.path_v3 import dependency_trace
from learnloop.daily_plan.adherence.wrap_up import build_wrap_up_summary
from tests.wb3_path_km_helpers import fake_vault, make_vault_dir, seed_path_sections

NOW = "2026-11-25T12:00:00Z"


def _attempt(conn: Any, attempt_id: str, lo_id: str, facet: str, correctness: float, *,
             attempt_type: str = "independent_attempt", hints: int = 0, created_at: str = "2026-11-24T10:00:00Z",
             session_id: str | None = None) -> None:
    conn.execute(
        "INSERT INTO practice_attempts (id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
        "evidence_facets_json, correctness, hints_used, primed, entry_surface, created_at, updated_at, session_id) "
        "VALUES (?, ?, ?, 'recall', ?, ?, ?, ?, 0, 'today', ?, ?, ?)",
        (attempt_id, f"item_{attempt_id}", lo_id, attempt_type, f'["{facet}"]', correctness, hints, created_at,
         created_at, session_id),
    )


def _certify(conn: Any, facet: str, at: str = "2026-11-24T10:05:00Z") -> None:
    conn.execute(
        "INSERT INTO facet_capability_evidence (facet_id, capability, direct_positive_mass, direct_negative_mass, "
        "embedded_positive_mass, embedded_negative_mass, certification_credit, independent_surface_groups_json, "
        "algorithm_version, created_at, updated_at) VALUES (?, 'derive', 2.0, 0.0, 0.0, 0.0, 1.0, '[\"s1\"]', "
        "'mvp-0.78', ?, ?)",
        (facet, at, at),
    )


def _mastery(conn: Any, lo_id: str, logit_mean: float) -> None:
    conn.execute(
        "INSERT INTO learning_object_mastery (learning_object_id, logit_mean, logit_variance, evidence_count, "
        "algorithm_version, "
        "updated_at) VALUES (?, ?, 0.1, 5, 'mvp-0.78', '2026-11-24T10:00:00Z')",
        (lo_id, logit_mean),
    )


def test_one_right_answer_on_your_own_is_not_demonstrated_without_certification(tmp_path: Path) -> None:
    root, repo = make_vault_dir(tmp_path)
    vault = fake_vault(root)
    with repo.connection() as conn:
        seed_path_sections(conn)
        _attempt(conn, "att_j", "lo_jensen", "f_jensen", 0.95)
        _mastery(conn, "lo_kl", 4.0)  # a mastery mean near 0.98, and no cold pass at all
        conn.commit()

        trace = dependency_trace(conn, "goal_vi", "lo_elbo", vault=vault)
        summary = progress_summary(conn, days=7, vault=vault, now=NOW)
        delta = delta_snapshot(conn, window_days=7, vault=vault, now=NOW)
        receipts = capability_receipts(conn, "f_jensen", vault=vault)

    assert trace["upstream_satisfied"] == []
    readiness = {b["learning_object_id"]: b["readiness"] for b in trace["upstream_blockers"]}
    assert readiness == {"lo_jensen": "in_progress", "lo_kl": "in_progress"}
    assert summary["moved_to_demonstrated"] == []
    jensen = next(x for x in delta["learning_objects"] if x["id"] == "lo_jensen")
    assert jensen["current_demonstrated"] is False
    assert [r["stage"] for r in receipts["receipts"]] == ["attempted"]
    assert receipts["has_demonstrated_cold"] is False


def test_a_certified_lo_is_demonstrated_everywhere(tmp_path: Path) -> None:
    root, repo = make_vault_dir(tmp_path)
    vault = fake_vault(root)
    with repo.connection() as conn:
        seed_path_sections(conn)
        _attempt(conn, "att_j", "lo_jensen", "f_jensen", 0.55)
        _certify(conn, "f_jensen")
        conn.commit()

        trace = dependency_trace(conn, "goal_vi", "lo_elbo", vault=vault)
        summary = progress_summary(conn, days=7, vault=vault, now=NOW)
        delta = delta_snapshot(conn, window_days=7, vault=vault, now=NOW)
        receipts = capability_receipts(conn, "f_jensen", vault=vault)

    assert trace["upstream_satisfied"] == ["lo_jensen"]
    assert {item["id"] for item in summary["moved_to_demonstrated"]} == {"f_jensen"}
    jensen = next(x for x in delta["learning_objects"] if x["id"] == "lo_jensen")
    assert jensen["current_demonstrated"] is True
    assert [r["stage"] for r in receipts["receipts"]] == ["attempted", "demonstrated_cold"]
    assert receipts["has_demonstrated_cold"] is True


def test_an_unhelped_wrong_answer_is_not_worked_with_help(tmp_path: Path) -> None:
    root, repo = make_vault_dir(tmp_path)
    vault = fake_vault(root)
    with repo.connection() as conn:
        _attempt(conn, "att_alone", "lo_jensen", "f_jensen", 0.6)
        _attempt(conn, "att_hint", "lo_jensen", "f_jensen", 0.2, hints=1, created_at="2026-11-24T11:00:00Z")
        conn.commit()

        receipts = capability_receipts(conn, "f_jensen", vault=vault)

    assert [r["stage"] for r in receipts["receipts"]] == ["attempted", "worked_with_help"]


def test_the_wrap_up_counts_solid_by_the_schedule_and_receipts_by_certification(tmp_path: Path) -> None:
    _root, repo = make_vault_dir(tmp_path)
    with repo.connection() as conn:
        conn.execute("DELETE FROM practice_item_state")
        for item, due in (("i_due", "2026-11-20T00:00:00Z"), ("i_later", "2026-12-20T00:00:00Z")):
            conn.execute(
                "INSERT INTO practice_item_state (practice_item_id, difficulty, stability, retrievability, due_at, "
                "active, content_hash, last_attempt_at, updated_at) VALUES (?, 5.0, 40.0, 0.99, ?, 1, 'h', "
                "'2026-11-25T08:00:00Z', '2026-11-25T08:00:00Z')",
                (item, due),
            )
        _attempt(conn, "att_cert", "lo_jensen", "f_jensen", 0.6, created_at="2026-11-25T09:00:00Z", session_id="s1")
        _attempt(conn, "att_high", "lo_kl", "f_kl_def", 0.95, created_at="2026-11-25T09:10:00Z", session_id="s1")
        _certify(conn, "f_jensen", at="2026-11-25T09:01:00Z")
        conn.commit()

        wrap = build_wrap_up_summary(conn, "2026-11-25", session_id="s1", now="2026-11-25T12:00:00Z")

    # One of two items is past its due date: the scheduler would ask it now.
    assert wrap["whole_library_solid_pct"] == 50
    assert [r["attempt_id"] for r in wrap["peak_receipts"]] == ["att_cert"]
    assert "sharp" not in wrap["context_line"]
