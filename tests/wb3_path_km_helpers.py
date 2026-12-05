"""The WB3 path and knowledge-map fixtures: a minimal vault directory, a stand-in vault with four LOs, and a
goal's deliverable path sections."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from learnloop.db.repositories import Repository
from learnloop.vault.yaml_io import yaml_to_string


def make_vault_dir(tmp_path: Path) -> tuple[Path, Repository]:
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


def fake_vault(root: Path) -> Any:
    """Lightweight vault stand-in with LOs, prereqs, concepts, and blueprints."""

    lo_kl = SimpleNamespace(
        id="lo_kl",
        title="KL Divergence",
        concept_id="c_kl",
        prerequisites=[],
        blueprints=[
            SimpleNamespace(
                id="bp_1",
                recipes=[
                    SimpleNamespace(
                        id="r_1",
                        all_of=[SimpleNamespace(facet="f_kl_def", capability="recall", modality="hard")],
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
                id="bp_1",
                recipes=[
                    SimpleNamespace(
                        id="r_1",
                        all_of=[SimpleNamespace(facet="f_jensen", capability="recall", modality="hard")],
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
                id="bp_1",
                recipes=[
                    SimpleNamespace(
                        id="r_1",
                        all_of=[SimpleNamespace(facet="f_elbo", capability="derive", modality="hard")],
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
                id="bp_1",
                recipes=[
                    SimpleNamespace(
                        id="r_1",
                        all_of=[SimpleNamespace(facet="f_cavi", capability="apply", modality="hard")],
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


def seed_ledger(connection: Any, ledger_id: str = "led_1") -> None:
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


def seed_path_sections(connection: Any) -> None:
    seed_ledger(connection)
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


def ledger_crossings(**crossed: tuple[str, str]) -> Any:
    """Stands in for the sidecar's ledger replay (``reader.recap.demonstrated_since``, the knowledge map's and the
    wrap-up's ``certified_since``): ``lo_id=(demonstrated_on, attempt_id)``, reported for an ``after`` before it."""

    def read(after: str, lo_ids: Any) -> dict[str, dict[str, Any]]:
        wanted = set(lo_ids)
        return {lo: {"learning_object_id": lo, "demonstrated_on": when, "attempt_id": attempt, "title": lo}
                for lo, (when, attempt) in crossed.items() if lo in wanted and when > after}

    return read
