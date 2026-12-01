"""Tests for WB3 Workstream 1 (Reading Path v3 & Goal Posture) and Workstream 4 (Knowledge Map Transparency)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from learnloop.curriculum.path_v3 import (
    compute_pass2_eligibility,
    dependency_trace,
    get_pass_state,
    record_pass1_complete,
)
from learnloop.db.repositories import Repository
from learnloop.desks.posture import (
    assemble_for_intent,
    set_desk_posture,
    set_goal_posture,
)
from learnloop.curriculum.knowledge_map_transparency import (
    capability_receipts,
    delta_snapshot,
    dependency_cone,
    progress_summary,
)
from learnloop.vault.yaml_io import read_yaml, yaml_to_string
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers import knowledge_map_v3 as km_h
from learnloop_sidecar.handlers import path_v3 as path_h
from learnloop_sidecar.registry import METHOD_REGISTRY


def _make_vault_dir(tmp_path: Path) -> tuple[Path, Repository]:
    """Create a minimal vault directory with goals.yaml and a migrated SQLite database."""

    root = tmp_path / "vault"
    (root / "profile").mkdir(parents=True, exist_ok=True)
    goals_yaml = {
        "schema_version": 2,
        "goals": [
            {
                "id": "goal_vi",
                "title": "Variational Inference",
                "statement": "Understand ELBO and mean-field variational inference",
                "status": "active",
                "posture": "syllabus",
                "created_at": "2026-10-01T00:00:00Z",
                "updated_at": "2026-10-01T00:00:00Z",
            }
        ],
    }
    (root / "profile" / "goals.yaml").write_text(yaml_to_string(goals_yaml), encoding="utf-8")
    db_path = root / "state.sqlite"
    repo = Repository(db_path)
    return root, repo


def _fake_vault(root: Path) -> Any:
    """Lightweight vault stand-in with LOs, prereqs, concepts, and blueprints."""

    lo_kl = SimpleNamespace(
        id="lo_kl",
        title="KL Divergence",
        concept_id="c_kl",
        prerequisites=[],
        blueprints=[
            SimpleNamespace(
                recipes=[
                    SimpleNamespace(
                        all_of=[SimpleNamespace(facet="f_kl_def", capability="recall")],
                        any_of=[],
                        integration=None,
                    )
                ]
            )
        ],
    )
    lo_jensen = SimpleNamespace(
        id="lo_jensen",
        title="Jensen Inequality",
        concept_id="c_jensen",
        prerequisites=[],
        blueprints=[
            SimpleNamespace(
                recipes=[
                    SimpleNamespace(
                        all_of=[SimpleNamespace(facet="f_jensen", capability="recall")],
                        any_of=[],
                        integration=None,
                    )
                ]
            )
        ],
    )
    lo_elbo = SimpleNamespace(
        id="lo_elbo",
        title="ELBO Decomposition",
        concept_id="c_elbo",
        prerequisites=["c_kl", "c_jensen"],
        blueprints=[
            SimpleNamespace(
                recipes=[
                    SimpleNamespace(
                        all_of=[SimpleNamespace(facet="f_elbo", capability="derive")],
                        any_of=[],
                        integration=None,
                    )
                ]
            )
        ],
    )
    lo_cavi = SimpleNamespace(
        id="lo_cavi",
        title="Coordinate Ascent VI",
        concept_id="c_cavi",
        prerequisites=["c_elbo"],
        blueprints=[
            SimpleNamespace(
                recipes=[
                    SimpleNamespace(
                        all_of=[SimpleNamespace(facet="f_cavi", capability="apply")],
                        any_of=[],
                        integration=None,
                    )
                ]
            )
        ],
    )
    edges = [
        SimpleNamespace(from_concept_id="c_kl", to_concept_id="c_elbo", relation_type="prerequisite"),
        SimpleNamespace(from_concept_id="c_elbo", to_concept_id="c_cavi", relation_type="prerequisite"),
    ]
    facets = {
        "f_kl_def": SimpleNamespace(id="f_kl_def", title="KL Divergence Definition"),
        "f_jensen": SimpleNamespace(id="f_jensen", title="Jensen Inequality"),
        "f_elbo": SimpleNamespace(id="f_elbo", title="ELBO Identity"),
        "f_cavi": SimpleNamespace(id="f_cavi", title="CAVI Update"),
    }
    return SimpleNamespace(
        root=root,
        learning_objects={
            "lo_kl": lo_kl,
            "lo_jensen": lo_jensen,
            "lo_elbo": lo_elbo,
            "lo_cavi": lo_cavi,
        },
        concept_edges=edges,
        evidence_facets=facets,
        practice_items={},
        canonical_facet_id=lambda fid: str(fid),
    )


def _seed_ledger(connection: Any, ledger_id: str = "led_1") -> None:
    connection.execute(
        """
        INSERT OR IGNORE INTO judgment_ledger (
            id, created_at, task, left_kind, left_id, right_kind, right_id,
            judge, judge_model, prompt_version, input_hash, verdict, rationale
        ) VALUES (?, '2026-10-01T00:00:00Z', 'deliverable_path', 'goal', 'goal_vi',
                  'section', 'sec_1', 'llm', 'test-model', 'v1', 'sha256:seed', 'ok', 'seed')
        """,
        (ledger_id,),
    )


def _seed_path_sections(connection: Any) -> None:
    _seed_ledger(connection)
    rows = [
        ("dps_1", "goal_vi", "learn_to_use_it", "lo_kl", "ext_bishop", "sec_1_6", "prerequisite", 1, "KL prereq"),
        ("dps_2", "goal_vi", "learn_to_use_it", "lo_jensen", "ext_bishop", "sec_1_7", "prerequisite", 2, "Jensen prereq"),
        ("dps_3", "goal_vi", "learn_to_use_it", "lo_elbo", "ext_bishop", "sec_10_1", "core", 3, "ELBO core"),
        ("dps_4", "goal_vi", "learn_to_use_it", "lo_cavi", "ext_bishop", "sec_10_2", "core", 4, "CAVI core"),
    ]
    for rid, gid, depth, lo_id, ext_id, sec_id, label, ordinal, reason in rows:
        connection.execute(
            """
            INSERT INTO deliverable_path_sections (
                id, goal_id, depth, learning_object_id, extraction_id, section_id,
                label, ordinal, reason, state_key, ledger_id, model, prompt_version, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'sk_1', 'led_1', 'test', 'v1', '2026-10-01T00:00:00Z')
            """,
            (rid, gid, depth, lo_id, ext_id, sec_id, label, ordinal, reason),
        )


def _make_ctx(root: Path, repo: Repository) -> SidecarContext:
    vault = _fake_vault(root)
    ctx = SimpleNamespace(
        require_vault=lambda: (vault, repo),
        reload=lambda maintenance=False: None,
        repository=repo,
    )
    return ctx  # type: ignore[return-value]


# ---------------------------------------------------------------------------------------------------
# Workstream 1: Reading Path v3 & Goal Posture
# ---------------------------------------------------------------------------------------------------


def test_dependency_trace_returns_upstream_blockers_and_downstream_unlocks(tmp_path: Path) -> None:
    root, repo = _make_vault_dir(tmp_path)
    vault = _fake_vault(root)
    with repo.connection() as conn:
        _seed_path_sections(conn)
        # Mark lo_jensen as demonstrated cold; leave lo_kl undemonstrated.
        conn.execute(
            """
            INSERT INTO practice_attempts (
                id, practice_item_id, learning_object_id, practice_mode, attempt_type, correctness,
                hints_used, primed, created_at, updated_at
            ) VALUES ('att_j', 'item_j', 'lo_jensen', 'recall', 'independent_attempt', 0.95, 0, 0,
                      '2026-11-10T12:00:00Z', '2026-11-10T12:00:00Z')
            """
        )
        conn.commit()

        trace = dependency_trace(conn, "goal_vi", "lo_elbo", vault=vault)

    assert trace["goal_id"] == "goal_vi"
    assert trace["target_lo_id"] == "lo_elbo"
    blocker_ids = [b["learning_object_id"] for b in trace["upstream_blockers"]]
    assert blocker_ids == ["lo_kl"]
    assert trace["upstream_blockers"][0]["primary_section"]["section_id"] == "sec_1_6"
    assert "lo_jensen" in trace["upstream_satisfied"]
    unlock_ids = [u["learning_object_id"] for u in trace["downstream_unlocks"]]
    assert unlock_ids == ["lo_cavi"]


def test_timeful_pass1_and_pass2_eligibility(tmp_path: Path) -> None:
    _root, repo = _make_vault_dir(tmp_path)
    with repo.connection() as conn:
        initial = get_pass_state(conn, "ext_bishop", "sec_10_1", goal_id="goal_vi", now="2026-11-01T10:00:00Z")
        assert initial["current_pass"] == 1
        assert initial["pass2_eligible"] is False
        assert initial["pass2_reason"] == "pass1_incomplete"

        done = record_pass1_complete(
            conn,
            "ext_bishop",
            "sec_10_1",
            goal_id="goal_vi",
            pre_questions=["Why does KL >= 0 give a lower bound?"],
            completed_at="2026-11-01T10:00:00Z",
        )
        conn.commit()
        assert done["pass1"] is not None
        assert done["pre_questions"] == ["Why does KL >= 0 give a lower bound?"]
        assert done["next_pass_eligible_at"] == "2026-11-04T10:00:00Z"

        # 2 days later: still waiting cooldown.
        too_soon = compute_pass2_eligibility(
            conn, "ext_bishop", "sec_10_1", goal_id="goal_vi", now="2026-11-03T10:00:00Z"
        )
        assert too_soon["eligible"] is False
        assert too_soon["reason"] == "waiting_cooldown"

        # 4 days later, but no sibling/downstream section read yet.
        no_sibling = compute_pass2_eligibility(
            conn, "ext_bishop", "sec_10_1", goal_id="goal_vi", now="2026-11-05T10:00:00Z"
        )
        assert no_sibling["eligible"] is False
        assert no_sibling["reason"] == "needs_sibling_section"

        # Read a sibling section in reader_section_progress -> Pass 2 unlocks!
        conn.execute(
            """
            INSERT INTO reader_section_progress (
                extraction_id, section_id, spans_seen, span_count, completed_at, updated_at
            ) VALUES ('ext_bishop', 'sec_10_2', 5, 5, '2026-11-04T15:00:00Z', '2026-11-04T15:00:00Z')
            """
        )
        conn.commit()

        unlocked = get_pass_state(
            conn, "ext_bishop", "sec_10_1", goal_id="goal_vi", now="2026-11-05T10:00:00Z"
        )
        assert unlocked["pass2_eligible"] is True
        assert unlocked["current_pass"] == 2
        assert unlocked["pass2_reason"] == "eligible"
        assert len(unlocked["sibling_sections_read"]) == 1


def test_desk_and_goal_posture_and_assemble_for_intent(tmp_path: Path) -> None:
    root, repo = _make_vault_dir(tmp_path)

    # Goal posture persisted to profile/goals.yaml
    g_res = set_goal_posture(root, "goal_vi", "quest")
    assert g_res["posture"] == "quest"
    goals_doc = read_yaml(root / "profile" / "goals.yaml")
    assert goals_doc["goals"][0]["posture"] == "quest"

    with repo.connection() as conn:
        _seed_path_sections(conn)

        # Assemble in syllabus posture: [Source | Pad | reading_path]
        syl = assemble_for_intent(
            conn,
            "goal_lo",
            "lo_elbo",
            posture="syllabus",
            goal_id="goal_vi",
            include_reading_path=True,
        )
        conn.commit()
        assert syl["reused"] is False
        assert syl["posture"] == "syllabus"
        kinds = [w["kind"] for w in syl["windows"]]
        assert kinds == ["source", "pad_stack", "reading_path"]
        assert syl["focus_window_id"] == syl["windows"][0]["window_id"]

        # Toggle desk posture to quest
        p_res = set_desk_posture(conn, syl["desk_id"], "quest")
        conn.commit()
        assert p_res["posture"] == "quest"
        assert p_res["desk_version"] > syl["desk_version"]

        # Re-assemble for same goal -> reuses existing desk and reorders to [Pad (Work Artifact) | Blocking Source | reading_path]
        quest = assemble_for_intent(
            conn,
            "quest_milestone",
            "lo_elbo",
            posture="quest",
            goal_id="goal_vi",
            include_reading_path=True,
        )
        conn.commit()
        assert quest["reused"] is True
        assert quest["desk_id"] == syl["desk_id"]
        assert [w["kind"] for w in quest["windows"]] == ["pad_stack", "source", "reading_path"]
        assert quest["focus_window_id"] == quest["windows"][0]["window_id"]


def test_path_v3_sidecar_rpcs_registered_and_callable(tmp_path: Path) -> None:
    root, repo = _make_vault_dir(tmp_path)
    ctx = _make_ctx(root, repo)

    for rpc_name in path_h.PATH_V3_RPCS:
        assert rpc_name in METHOD_REGISTRY

    with repo.connection() as conn:
        _seed_path_sections(conn)
        conn.commit()

    assembled = path_h.desk_assemble_for_intent_handler(
        ctx,
        path_h.AssembleForIntentInput(
            intent_kind="goal_lo",
            ref_id="lo_elbo",
            goal_id="goal_vi",
            posture="syllabus",
            include_reading_path=True,
        ),
    )
    assert assembled["version"] == 1
    desk_id = assembled["deskId"]

    posture_out = path_h.desk_set_posture_handler(
        ctx, path_h.DeskSetPostureInput(desk_id=desk_id, posture="quest")
    )
    assert posture_out["posture"] == "quest"

    goal_out = path_h.goal_set_posture_handler(
        ctx, path_h.GoalSetPostureInput(goal_id="goal_vi", posture="quest")
    )
    assert goal_out["posture"] == "quest"

    trace_out = path_h.path_dependency_trace_handler(
        ctx, path_h.DependencyTraceInput(goal_id="goal_vi", target_lo_id="lo_elbo")
    )
    assert len(trace_out["upstreamBlockers"]) == 2
    assert len(trace_out["downstreamUnlocks"]) == 1

    pass_done = path_h.path_complete_pass1_handler(
        ctx,
        path_h.CompletePass1Input(
            extraction_id="ext_bishop",
            section_id="sec_10_1",
            goal_id="goal_vi",
            pre_questions=["Q1"],
            completed_at="2026-11-01T00:00:00Z",
        ),
    )
    assert pass_done["preQuestions"] == ["Q1"]

    pass_state = path_h.path_pass_state_handler(
        ctx, path_h.PassStateInput(extraction_id="ext_bishop", section_id="sec_10_1", goal_id="goal_vi")
    )
    assert pass_state["extractionId"] == "ext_bishop"

    with pytest.raises(SidecarError) as exc_info:
        path_h.desk_set_posture_handler(
            ctx, path_h.DeskSetPostureInput(desk_id="missing_desk", posture="quest")
        )
    assert exc_info.value.code == "desk_not_found"


# ---------------------------------------------------------------------------------------------------
# Workstream 4: Knowledge Map Transparency
# ---------------------------------------------------------------------------------------------------


def test_knowledge_map_transparency_projections_deterministic(tmp_path: Path) -> None:
    root, repo = _make_vault_dir(tmp_path)
    vault = _fake_vault(root)
    now_iso = "2026-11-25T12:00:00Z"

    with repo.connection() as conn:
        _seed_path_sections(conn)

        # Older attempt (14 days ago): worked with help on lo_elbo / f_elbo.
        conn.execute(
            """
            INSERT INTO practice_attempts (
                id, practice_item_id, learning_object_id, practice_mode, attempt_type,
                evidence_facets_json, correctness, hints_used, primed,
                entry_surface, created_at, updated_at
            ) VALUES (
                'att_old', 'item_elbo_1', 'lo_elbo', 'recall', 'hinted_attempt',
                '["f_elbo"]', 0.6, 2, 0, 'today',
                '2026-11-11T10:00:00Z', '2026-11-11T10:00:00Z'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO attempt_surprise (
                attempt_id, predicted_score_dist_json, observed_joint_bucket_json,
                predictive_surprise, bayesian_surprise, surprise_direction,
                fsrs_interval_factor, posterior_delta_json, triggered_actions_json,
                suppressed_actions_json, algorithm_version, created_at
            ) VALUES (
                'att_old', '{}', '{}', 0.1, 0.1, 'none', 1.0,
                '{"mu_after": -0.4}', '[]', '[]', 'mvp-0.78', '2026-11-11T10:00:00Z'
            )
            """
        )

        # Recent attempt (2 days ago): demonstrated cold on lo_elbo / f_elbo!
        conn.execute(
            """
            INSERT INTO practice_attempts (
                id, practice_item_id, learning_object_id, practice_mode, attempt_type,
                evidence_facets_json, correctness, hints_used, primed,
                entry_surface, created_at, updated_at
            ) VALUES (
                'att_cold', 'item_elbo_2', 'lo_elbo', 'recall', 'independent_attempt',
                '["f_elbo"]', 0.95, 0, 0, 'reader_inline',
                '2026-11-23T10:00:00Z', '2026-11-23T10:00:00Z'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO attempt_surprise (
                attempt_id, predicted_score_dist_json, observed_joint_bucket_json,
                predictive_surprise, bayesian_surprise, surprise_direction,
                fsrs_interval_factor, posterior_delta_json, triggered_actions_json,
                suppressed_actions_json, algorithm_version, created_at
            ) VALUES (
                'att_cold', '{}', '{}', 0.2, 0.2, 'positive', 1.2,
                '{"mu_after": 1.6}', '[]', '[]', 'mvp-0.78', '2026-11-23T10:00:00Z'
            )
            """
        )

        # Spoken teach-back pad block submission on lo_elbo (1 day ago).
        conn.execute(
            """
            INSERT INTO pads (pad_id, kind, title, kept, version, created_at, updated_at)
            VALUES ('pad_1', 'running', 'ELBO pad', 1, 1, '2026-11-24T09:00:00Z', '2026-11-24T09:00:00Z')
            """
        )
        conn.execute(
            """
            INSERT INTO pad_block_versions (
                version_id, block_id, pad_id, position_key, kind, body_md,
                payload_json, provenance, tombstone, created_at
            ) VALUES (
                'ver_1', 'blk_spoken_1', 'pad_1', '0001', 'spoken',
                'ELBO lower bounds log marginal likelihood via non-negativity of KL.',
                '{}', 'spoken_transcription', 0, '2026-11-24T09:00:00Z'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO practice_attempts (
                id, practice_item_id, learning_object_id, practice_mode, attempt_type,
                evidence_facets_json, correctness, hints_used, primed,
                entry_surface, created_at, updated_at
            ) VALUES (
                'att_tb', 'item_elbo_tb', 'lo_elbo', 'teach_back', 'teach_back',
                '["f_elbo"]', 0.9, 0, 0, 'pad',
                '2026-11-24T09:05:00Z', '2026-11-24T09:05:00Z'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO pad_block_submissions (
                submission_id, block_id, version_id, pad_id, submitted_as,
                practice_item_id, session_id, attempt_id, teach_back_id, request_hash, created_at
            ) VALUES (
                'sub_1', 'blk_spoken_1', 'ver_1', 'pad_1', 'teach_back',
                'item_elbo_tb', 'sess_1', 'att_tb', 'tb_1', 'hash_1', '2026-11-24T09:05:00Z'
            )
            """
        )

        # Certified facet & pending cold check task.
        conn.execute(
            """
            INSERT INTO facet_capability_evidence (
                facet_id, capability, direct_positive_mass, direct_negative_mass,
                embedded_positive_mass, embedded_negative_mass, certification_credit,
                independent_surface_groups_json, algorithm_version, created_at, updated_at
            ) VALUES (
                'f_elbo', 'derive', 2.0, 0.0, 0.0, 0.0, 1.0, '["s1"]',
                'mvp-0.78', '2026-11-23T10:00:00Z', '2026-11-23T10:00:00Z'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO followup_tasks (
                id, kind, case_kind, case_ref, not_before, expires_at,
                status, learning_object_id, created_at, updated_at
            ) VALUES (
                'ft_1', 'cold_retry', 'certification', 'lo_kl', '2026-11-24T00:00:00Z',
                '2026-12-01T00:00:00Z', 'pending', 'lo_kl',
                '2026-11-24T00:00:00Z', '2026-11-24T00:00:00Z'
            )
            """
        )
        conn.commit()

        # 1. progress_summary
        summary = progress_summary(conn, days=7, vault=vault, now=now_iso)
        assert summary["pending_cold_check_count"] == 1
        moved_ids = {item["id"] for item in summary["moved_to_demonstrated"]}
        assert "f_elbo" in moved_ids or "lo_elbo" in moved_ids

        # 2. delta_snapshot (7d window -> att_old is before cutoff, att_cold is after cutoff)
        delta_a = delta_snapshot(conn, window_days=7, vault=vault, now=now_iso)
        delta_b = delta_snapshot(conn, window_days=7, vault=vault, now=now_iso)
        assert json.dumps(delta_a, sort_keys=True) == json.dumps(delta_b, sort_keys=True)

        lo_elbo_delta = next(x for x in delta_a["learning_objects"] if x["id"] == "lo_elbo")
        assert lo_elbo_delta["before_depth"] < lo_elbo_delta["current_depth"]
        assert lo_elbo_delta["before_demonstrated"] is False
        assert lo_elbo_delta["current_demonstrated"] is True
        assert lo_elbo_delta["newly_demonstrated"] is True

        f_elbo_delta = next(x for x in delta_a["facets"] if x["id"] == "f_elbo")
        assert f_elbo_delta["newly_demonstrated"] is True
        assert f_elbo_delta["delta"] > 0

        # 3. capability_receipts (worked_with_help -> demonstrated_cold -> spoken teach-back with pad deep link)
        rcpts = capability_receipts(conn, "f_elbo", vault=vault)
        stages = [r["stage"] for r in rcpts["receipts"]]
        assert stages == ["worked_with_help", "demonstrated_cold", "teach_back"]
        assert rcpts["receipts"][1]["surface"] == "reader_inline"
        assert rcpts["receipts"][2]["spoken"] is True
        assert rcpts["receipts"][2]["deep_link"] == "learnloop://pad/pad_1/blk_spoken_1"
        assert rcpts["has_demonstrated_cold"] is True
        assert rcpts["has_teach_back"] is True

        # 4. dependency_cone
        cone = dependency_cone(conn, "lo_elbo", vault=vault)
        assert cone["upstream_lo_ids"] == ["lo_jensen", "lo_kl"]
        assert cone["downstream_lo_ids"] == ["lo_cavi"]
        assert cone["upstream_facet_ids"] == ["f_jensen", "f_kl_def"]
        assert cone["downstream_facet_ids"] == ["f_cavi"]


def test_knowledge_map_v3_sidecar_rpcs(tmp_path: Path) -> None:
    root, repo = _make_vault_dir(tmp_path)
    ctx = _make_ctx(root, repo)

    for rpc_name in km_h.KNOWLEDGE_MAP_V3_RPCS:
        assert rpc_name in METHOD_REGISTRY

    summary = km_h.knowledge_map_progress_summary_handler(ctx, km_h.ProgressSummaryInput(days=7))
    assert summary["version"] == 1
    assert summary["pendingColdCheckCount"] == 0

    delta = km_h.knowledge_map_delta_snapshot_handler(ctx, km_h.DeltaSnapshotInput(window_days=30))
    assert delta["windowDays"] == 30
    assert isinstance(delta["facets"], list)

    receipts = km_h.knowledge_map_capability_receipts_handler(
        ctx, km_h.CapabilityReceiptsInput(facet_or_lo_id="f_elbo")
    )
    assert receipts["targetId"] == "f_elbo"
    assert receipts["receipts"] == []

    cone = km_h.knowledge_map_dependency_cone_handler(ctx, km_h.DependencyConeInput(lo_id="lo_elbo"))
    assert cone["upstreamLoIds"] == ["lo_jensen", "lo_kl"]
    assert cone["downstreamLoIds"] == ["lo_cavi"]


@pytest.mark.parametrize("attempt_type", ["reconstruction_after_walkthrough", "guided_walkthrough", "self_report"])
def test_a_helped_attempt_is_never_shown_as_demonstrated_cold(tmp_path: Path, attempt_type: str) -> None:
    # A right answer right after a walkthrough, or a self-report, has no hint and no prime recorded, yet it is not an
    # unaided production: the path and the knowledge map must not call it demonstrated cold.
    root, repo = _make_vault_dir(tmp_path)
    vault = _fake_vault(root)
    now_iso = "2026-11-25T12:00:00Z"
    with repo.connection() as conn:
        _seed_path_sections(conn)
        conn.execute(
            """
            INSERT INTO practice_attempts (
                id, practice_item_id, learning_object_id, practice_mode, attempt_type,
                evidence_facets_json, correctness, hints_used, primed, entry_surface, created_at, updated_at
            ) VALUES ('att_helped', 'item_j', 'lo_jensen', 'recall', ?, '["f_jensen"]', 1.0, 0, 0, 'today',
                      '2026-11-24T10:00:00Z', '2026-11-24T10:00:00Z')
            """,
            (attempt_type,),
        )
        conn.commit()

        trace = dependency_trace(conn, "goal_vi", "lo_elbo", vault=vault)
        summary = progress_summary(conn, days=7, vault=vault, now=now_iso)
        delta = delta_snapshot(conn, window_days=7, vault=vault, now=now_iso)
        receipts = capability_receipts(conn, "f_jensen", vault=vault)

    assert "lo_jensen" not in trace["upstream_satisfied"]
    assert "lo_jensen" in [b["learning_object_id"] for b in trace["upstream_blockers"]]
    assert "lo_jensen" not in {item["id"] for item in summary["moved_to_demonstrated"]}
    jensen = next(x for x in delta["learning_objects"] if x["id"] == "lo_jensen")
    assert jensen["current_demonstrated"] is False
    assert "demonstrated_cold" not in [r["stage"] for r in receipts["receipts"]]
    assert receipts["has_demonstrated_cold"] is False
