"""Import calibration and publish the history it reinterprets in one transaction."""

from __future__ import annotations

import json
from typing import Any, Mapping

from learnloop.attempts.grader_calibration import (
    GRADER_OUTPUT_SCHEMA_VERSION,
    GRADING_PROMPT_VERSION,
    model_content_hash,
    grader_identity_hash,
)
from learnloop.clock import Clock
from learnloop.db.repositories import Repository
from learnloop.substrate.activities import canonical_json
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from learnloop.substrate.shadow_rebuild import learner_state_snapshot, semantic_diff
from learnloop.vault.models import LoadedVault


class _UnchangedProjection(Exception):
    """Roll back a trial rebuild's writes while retaining the imported models."""


def import_calibration_bundle(
    vault: LoadedVault,
    repository: Repository,
    bundle: Mapping[str, Any],
    *,
    clock: Clock | None = None,
) -> dict[str, Any]:
    """Import and rebuild atomically; any failure rolls back the entire bundle.

    The existing orchestrator owns every dependent projection, including the
    lesson fit. A nested savepoint discards a rebuild that moves no projection,
    including its receipt and refreshed row identities.
    """
    with repository.atomic():
        before = learner_state_snapshot(repository, include_calibration_effects=True)
        imported = _insert_bundle(repository, bundle, clock=clock)
        diff = semantic_diff(before, before)
        replayed = 0
        rebuilt = False
        if imported:
            try:
                with repository.atomic():
                    result = rebuild_all_derived_state(vault, repository, clock=clock)
                    replayed = result.replayed_attempts
                    after = learner_state_snapshot(repository, include_calibration_effects=True)
                    diff = semantic_diff(before, after)
                    if not any(diff["summary"].values()):
                        raise _UnchangedProjection
                    rebuilt = True
            except _UnchangedProjection:
                pass
        summary = {
            "replayed_attempts": replayed,
            "rebuilt": rebuilt,
            "changed": any(diff["summary"].values()),
            "families": {
                family: {**rows["summary"],
                         "rows_before": len(before[family]),
                         "rows_after": len(before[family]) + rows["summary"]["added"] - rows["summary"]["removed"],
                         "largest_movement": _largest_movement(rows["changes"])}
                for family, rows in diff.items() if family != "summary"
            },
        }
        moved = diff["summary"]["mastery"]
        answers = "answer" if replayed == 1 else "answers"
        estimates = "estimate" if moved == 1 else "estimates"
        message = f"Importing this calibration re-read {replayed} past {answers}; {moved} {estimates} moved."
        if not summary["changed"]:
            message += " No estimates changed."
        return {"version": 1, "imported_model_ids": imported, "rebuild": summary, "message": message}


def _largest_movement(changes: list[dict[str, Any]]) -> dict[str, Any] | None:
    def numbers(row):
        values = {}

        def visit(value, path):
            if isinstance(value, dict):
                for key, child in value.items():
                    visit(child, f"{path}.{key}" if path else key)
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    visit(child, f"{path}[{index}]")
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                values[path] = value
            elif isinstance(value, str) and path.endswith("_json"):
                visit(json.loads(value), path.removesuffix("_json"))

        visit(row, "")
        return values

    movements = []
    for row in changes:
        old, new = numbers(row["before"]), numbers(row["after"])
        for field in sorted(old.keys() & new.keys()):
            if old[field] != new[field]:
                movements.append({"key": row["key"], "field": field, "before": old[field],
                                  "after": new[field], "delta": new[field] - old[field]})
    return max(movements, key=lambda entry: abs(entry["delta"]), default=None)


def _insert_bundle(
    repository: Repository,
    bundle: Mapping[str, Any],
    *,
    clock: Clock | None = None,
) -> list[str]:
    """Import a shipped grader-calibration bundle (warm priors for a grader's cold start).

    Grader reliability is a property of provider + model revision + prompt +
    schema — not of the vault — so a new vault should not relearn it from a
    concentration-2 heuristic prior. A bundle carries pre-fitted Dirichlet
    alphas per grader identity/scope with their evidence manifest; models
    import as ``simulation_validated`` (never ``live_calibrated`` — that
    promotion still requires this vault's adjudicated anchors). Idempotent via
    the same content-hash used by the heuristic seeds.
    """

    imported: list[str] = []
    for entry in bundle.get("models", []):
        schema_slug = str(entry.get("outcome_schema_slug") or "")
        version_row = repository.fetch_outcome_schema_version(slug=schema_slug)
        if version_row is None:
            raise ValueError(f"bundle references unknown outcome schema {schema_slug!r}")
        alphas = {str(k): dict(v) for k, v in (entry.get("alphas") or {}).items()}
        if not alphas:
            raise ValueError("bundle model entry has no alphas")
        identity = {
            "grader_provider": entry.get("grader_provider"),
            "grader_model_revision": entry.get("grader_model_revision"),
            "grading_prompt_version": entry.get("grading_prompt_version") or GRADING_PROMPT_VERSION,
            "grader_output_schema_version": (
                entry.get("grader_output_schema_version") or GRADER_OUTPUT_SCHEMA_VERSION
            ),
        }
        identity["grader_identity_hash"] = grader_identity_hash(
            provider=identity["grader_provider"],
            model_revision=identity["grader_model_revision"],
            prompt_version=identity["grading_prompt_version"],
            output_schema_version=identity["grader_output_schema_version"],
        )
        scope = {
            "scope_level": str(entry.get("scope_level") or "grader_identity"),
            "outcome_schema_id": version_row["schema_id"],
            "outcome_schema_version": int(version_row["version"]),
            "domain": entry.get("domain"),
            "length_bucket": entry.get("length_bucket"),
        }
        status = "simulation_validated"
        content_hash = model_content_hash(
            identity=identity, scope=scope, alphas=alphas, status=status
        )
        if repository.find_calibration_model_by_hash(content_hash) is not None:
            continue
        model_id = repository.insert_calibration_model(
            model={
                **identity,
                **scope,
                "semver": str(entry.get("semver") or "0.1.0"),
                "parent_model_id": None,
                "content_hash": content_hash,
                "backoff_chain_json": canonical_json([]),
                "status": status,
                "count_heuristic_prior": 0,
                "prior_concentration": float(entry.get("prior_concentration") or 0.0),
                "provenance_json": canonical_json(
                    {
                        "source": "calibration_bundle",
                        "bundle_name": bundle.get("name"),
                        "bundle_version": bundle.get("version"),
                        "evidence_manifest": entry.get("evidence_manifest") or {},
                    }
                ),
            },
            alphas=alphas,
            clock=clock,
        )
        imported.append(model_id)
    return imported
