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
from tests.wb3_path_km_helpers import fake_vault, ledger_crossings, make_vault_dir, seed_path_sections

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


def _certify(conn: Any, facet: str, at: str = "2026-11-24T10:05:00Z", *, capability: str = "recall") -> None:
    conn.execute(
        "INSERT INTO facet_capability_evidence (facet_id, capability, direct_positive_mass, direct_negative_mass, "
        "embedded_positive_mass, embedded_negative_mass, certification_credit, independent_surface_groups_json, "
        "algorithm_version, created_at, updated_at) VALUES (?, ?, 2.0, 0.0, 0.0, 0.0, 1.0, '[\"s1\"]', "
        "'mvp-0.78', ?, ?)",
        (facet, capability, at, at),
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

        crossed = ledger_crossings(lo_jensen=("2026-11-24T10:05:00Z", "att_j"))
        trace = dependency_trace(conn, "goal_vi", "lo_elbo", vault=vault)
        summary = progress_summary(conn, days=7, vault=vault, now=NOW, certified_since=crossed)
        delta = delta_snapshot(conn, window_days=7, vault=vault, now=NOW, certified_since=crossed)
        receipts = capability_receipts(conn, "f_jensen", vault=vault, certified_since=crossed)

    assert trace["upstream_satisfied"] == ["lo_jensen"]
    assert {item["id"] for item in summary["moved_to_demonstrated"]} == {"lo_jensen"}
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
        conn.commit()

        wrap = build_wrap_up_summary(conn, "2026-11-25", session_id="s1", now="2026-11-25T12:00:00Z",
                                     certified_since=ledger_crossings(lo_jensen=("2026-11-25T09:00:00Z", "att_cert")))

    # One of two items is past its due date: the scheduler would ask it now.
    assert wrap["whole_library_solid_pct"] == 50
    assert [(r["attempt_id"], r["kind"]) for r in wrap["peak_receipts"]] == [("att_cert", "demonstrated_cold")]
    assert "sharp" not in wrap["context_line"]


def _session(conn: Any, session_id: str, started: str, ended: str) -> None:
    conn.execute("INSERT INTO sessions (id, started_at, ended_at) VALUES (?, ?, ?)", (session_id, started, ended))


def test_a_failed_answer_is_never_labelled_by_a_later_certification(tmp_path: Path) -> None:
    # The facet was missed in s1, then certified by another item in s2: s1's wrap-up names no demonstration.
    _root, repo = make_vault_dir(tmp_path)
    with repo.connection() as conn:
        _session(conn, "s1", "2026-11-25T09:00:00Z", "2026-11-25T09:30:00Z")
        _session(conn, "s2", "2026-11-26T09:00:00Z", "2026-11-26T09:30:00Z")
        _attempt(conn, "att_miss", "lo_jensen", "f_jensen", 0.1, created_at="2026-11-25T09:05:00Z", session_id="s1")
        _attempt(conn, "att_pass", "lo_jensen", "f_jensen", 1.0, created_at="2026-11-26T09:05:00Z", session_id="s2")
        _certify(conn, "f_jensen", at="2026-11-26T09:06:00Z")
        conn.commit()
        crossed = ledger_crossings(lo_jensen=("2026-11-26T09:05:00Z", "att_pass"))

        first = build_wrap_up_summary(conn, "2026-11-25", session_id="s1", now="2026-11-27T12:00:00Z",
                                      certified_since=crossed)
        second = build_wrap_up_summary(conn, "2026-11-26", session_id="s2", now="2026-11-27T12:00:00Z",
                                       certified_since=crossed)

    assert first["peak_receipts"] == []
    assert [(r["attempt_id"], r["kind"]) for r in second["peak_receipts"]] == [("att_pass", "demonstrated_cold")]


def test_a_crossing_made_outside_the_sessions_answers_is_the_learning_objects_own_receipt(tmp_path: Path) -> None:
    _root, repo = make_vault_dir(tmp_path)
    with repo.connection() as conn:
        _session(conn, "s1", "2026-11-25T09:00:00Z", "2026-11-25T10:00:00Z")
        _attempt(conn, "att_miss", "lo_jensen", "f_jensen", 0.1, created_at="2026-11-25T09:05:00Z", session_id="s1")
        conn.commit()

        # A regrade of an earlier answer landed in the session's window and certified the LO.
        wrap = build_wrap_up_summary(conn, "2026-11-25", session_id="s1", now="2026-11-25T12:00:00Z",
                                     certified_since=ledger_crossings(lo_jensen=("2026-11-25T09:40:00Z", "att_older")))

    assert [(r["attempt_id"], r["kind"], r["learning_object_id"]) for r in wrap["peak_receipts"]] == [
        (None, "certified", "lo_jensen")]


def test_a_derivation_prerequisite_does_not_clear_on_recall_alone(tmp_path: Path) -> None:
    root, repo = make_vault_dir(tmp_path)
    vault = fake_vault(root)
    with repo.connection() as conn:
        seed_path_sections(conn)
        _attempt(conn, "att_e", "lo_elbo", "f_elbo", 1.0)
        _certify(conn, "f_elbo", capability="recall")  # the recipe asks for derive
        conn.commit()

        trace = dependency_trace(conn, "goal_vi", "lo_cavi", vault=vault)

    assert "lo_elbo" not in trace["upstream_satisfied"]
    assert "lo_elbo" in {b["learning_object_id"] for b in trace["upstream_blockers"]}


def test_one_alternative_of_an_any_of_group_clears_the_blocker(tmp_path: Path) -> None:
    from types import SimpleNamespace

    root, repo = make_vault_dir(tmp_path)
    vault = fake_vault(root)
    vault.learning_objects["lo_jensen"].blueprints[0].recipes[0] = SimpleNamespace(
        id="r_1", all_of=[], integration=None,
        any_of=[SimpleNamespace(facet="f_jensen", capability="recall", modality="hard"),
                SimpleNamespace(facet="f_jensen_alt", capability="recall", modality="hard")],
    )
    with repo.connection() as conn:
        seed_path_sections(conn)
        _certify(conn, "f_jensen_alt")
        conn.commit()

        trace = dependency_trace(conn, "goal_vi", "lo_elbo", vault=vault)

    assert "lo_jensen" in trace["upstream_satisfied"]
