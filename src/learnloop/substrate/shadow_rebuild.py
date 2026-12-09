"""Evaluate a whole-vault rebuild without writing to the live database.

The shadow run uses SQLite's backup API to make a consistent scratch database,
applies candidate in-memory config overrides, and invokes the ordinary derived
state rebuild umbrella against that copy.  The live database is attached
read-only and the SHA-256 of the database and its ``-wal`` file is checked
before and after the operation.  Vault files and the live database are never
migrated or synchronized here.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from contextlib import closing
from copy import deepcopy
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from pydantic import ValidationError

from learnloop.algorithm_versions import OLDEST_SUPPORTED
from learnloop.config import LearnLoopConfig
from learnloop.config.retired import carry_retired_values
from learnloop.db.repositories import Repository
from learnloop.substrate.rebuild_orchestrator import (
    OrchestratedRebuildResult,
    rebuild_all_derived_state,
)
from learnloop.vault.models import LoadedVault
from learnloop.vault.paths import VaultPaths
from learnloop.version_floor import is_below_floor, is_unknown, may_open_below_floor


class ShadowRebuildError(RuntimeError):
    """Base error for a shadow rebuild that could not be evaluated safely."""


class ConfigOverrideError(ShadowRebuildError, ValueError):
    """A ``--set dotted.path=value`` assignment is malformed or invalid."""


class LiveDatabaseChangedError(ShadowRebuildError):
    """The live SQLite file changed while a shadow rebuild was running."""

    def __init__(self, before: str, after: str):
        self.before = before
        self.after = after
        super().__init__(
            "live database changed during shadow rebuild "
            f"(sha256 before={before}, after={after})"
        )


@dataclass(frozen=True, slots=True)
class ShadowRebuildResult:
    """Candidate replay result, semantic deltas, and live-isolation proof."""

    baseline_algorithm_version: str
    candidate_algorithm_version: str
    applied_overrides: Mapping[str, Any]
    learner_state_diff: Mapping[str, Any]
    rebuild: OrchestratedRebuildResult
    live_database_sha256_before: str
    live_database_sha256_after: str
    #: The schedule projections before and after (every row, unchanged ones included), for the
    #: serving report a caller composes (``learnloop.daily_plan.schedule_effects``, router objective
    #: RO1 §5.5). Not part of :meth:`as_dict`.
    schedule_before: Mapping[tuple[Any, ...], Mapping[str, Any]] = field(default_factory=dict)
    schedule_after: Mapping[tuple[Any, ...], Mapping[str, Any]] = field(default_factory=dict)
    #: What the caller's ``observe`` read of each side (the live database under the baseline config,
    #: the replayed copy under the candidate), or None without one. Router objective RO1 (codex
    #: review F2, F3): serving's own reads, which the substrate may not make itself (import contract
    #: L4/L5). Not part of :meth:`as_dict`.
    observed_before: Any = None
    observed_after: Any = None
    #: The follow-up gate's records on ``attempt_surprise`` (what the live gate queued, held back and read), compared
    #: by attempt: :func:`_gate_records_diff`. Replay carries them, never recomputes them.
    followup_gate_records: Mapping[str, Any] = field(default_factory=dict)
    #: Rows the replay added to a ledger or receipt table, by table (counts only): a replay should derive, never
    #: append history; the rebuild's own receipt (``derived_state_rebuilds``) and first-run backfills show here.
    ledger_rows_added: Mapping[str, int] = field(default_factory=dict)

    forecast_digests: Mapping[str, Any] = field(default_factory=dict)

    @property
    def live_database_unchanged(self) -> bool:
        return self.live_database_sha256_before == self.live_database_sha256_after

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": "shadow",
            "baseline_algorithm_version": self.baseline_algorithm_version,
            "candidate_algorithm_version": self.candidate_algorithm_version,
            "applied_overrides": dict(sorted(self.applied_overrides.items())),
            "live_database": {
                "sha256_before": self.live_database_sha256_before,
                "sha256_after": self.live_database_sha256_after,
                "unchanged": self.live_database_unchanged,
            },
            "rebuild": self.rebuild.as_dict(),
            "learner_state_diff": dict(self.learner_state_diff),
            "followup_gate_records": dict(self.followup_gate_records),
            "ledger_rows_added": dict(self.ledger_rows_added),
            "forecast_digests": dict(self.forecast_digests),
        }


@dataclass(frozen=True, slots=True)
class _ProjectionSpec:
    family: str
    table: str
    key_columns: tuple[str, ...]
    value_columns: tuple[str, ...]


# Semantic learner-facing projections.  Surrogate ids plus created_at and
# updated_at are deliberately absent: a replay may remint them without changing
# what the learner knows or what the scheduler will do.
_PROJECTION_SPECS: tuple[_ProjectionSpec, ...] = (
    _ProjectionSpec(
        "mastery",
        "learning_object_mastery",
        ("learning_object_id",),
        (
            "logit_mean",
            "logit_variance",
            "evidence_count",
            "last_evidence_at",
            "algorithm_version",
        ),
    ),
    _ProjectionSpec(
        "facet",
        "evidence_facet_recall_state",
        ("learning_object_id", "facet_id", "practice_item_id"),
        (
            "recall_alpha",
            "recall_beta",
            "recall_mean",
            "recall_variance",
            "independent_evidence_mass",
            "raw_coverage_mass",
            "last_attempt_at",
            "last_error_at",
            "consecutive_failures",
            "algorithm_version",
        ),
    ),
    _ProjectionSpec(
        "facet",
        "facet_recall_state",
        ("facet_id", "capability_key", "practice_item_id"),
        (
            "recall_alpha",
            "recall_beta",
            "recall_mean",
            "recall_variance",
            "independent_evidence_mass",
            "raw_coverage_mass",
            "last_observed_at",
            "last_error_at",
            "consecutive_failures",
            "algorithm_version",
        ),
    ),
    # Per-LO facet uncertainty: the legacy path's, and a canonical vault's from the
    # facet-belief successor (mvp-0.59); empty on a canonical vault below it.
    _ProjectionSpec(
        "facet",
        "facet_uncertainty",
        ("learning_object_id", "facet_id"),
        (
            "hypothesis_marginal",
            "uncertainty",
            "status",
            "opened_by_attempt_id",
            "opened_reason",
            "last_evidence_at",
            "algorithm_version",
        ),
    ),
    _ProjectionSpec(
        "schedule",
        "practice_item_state",
        ("practice_item_id",),
        (
            "difficulty",
            "stability",
            "retrievability",
            "due_at",
            "active",
            "content_hash",
            "last_attempt_at",
        ),
    ),
    _ProjectionSpec(
        "schedule",
        "activity_card_state",
        ("learner_id", "card_lineage_id", "scheduler_algorithm_version"),
        (
            "model_label",
            "difficulty",
            "stability",
            "retrievability",
            "due_at",
            "last_eligible_review_at",
            "lapse_episode_id",
            "active",
        ),
    ),
)


_CALIBRATION_SPECS = (
    _ProjectionSpec("lesson_weight", "lesson_weight_state", ("family",),
                    ("state_json", "updates", "through_at", "priors_version")),
    _ProjectionSpec("lesson_trace", "lesson_weight_trace", ("seq",),
                    ("kind", "lesson_check_id", "resolving_attempt_id", "learning_object_id", "at", "detail_json")),
    _ProjectionSpec("confidence_calibration", "confidence_calibration_state", ("family",),
                    ("state_json", "updates", "through_at", "priors_version")),
    # A capped estimate can stay put while its applied noise changes; dropping
    # that rebuild would leave the fit's application facts and answer details stale.
    _ProjectionSpec("answer_details", "attempt_debug_payloads", ("attempt_id",), ("payload_json",)),
    _ProjectionSpec("surprise", "attempt_surprise", ("attempt_id",),
                    ("predicted_score_dist_json", "predicted_error_type_dist_json", "observed_joint_bucket_json",
                     "predictive_surprise", "bayesian_surprise", "surprise_direction", "fsrs_interval_factor",
                     "posterior_delta_json", "algorithm_version")),
    _ProjectionSpec("adaptive_difficulty", "ad_state", ("view", "part"),
                    ("payload_json", "state_hash", "as_of", "versions_json")),
    _ProjectionSpec("adaptive_difficulty_trace", "ad_attempt_trace", ("attempt_id", "view"),
                    ("input_status", "category", "prior_mean", "prior_var", "post_mean", "post_var",
                     "p_categories_json", "information", "points_json", "detail_json")),
)


def build_candidate_config(
    config: LearnLoopConfig,
    assignments: Sequence[str] = (),
    *,
    vault_root: Path | None = None,
) -> tuple[LearnLoopConfig, dict[str, Any]]:
    """Return a validated config with repeated dotted assignments applied.

    Values accept JSON scalars/containers; an unquoted value that is not valid
    JSON is treated as a string, which keeps common CLI input such as
    ``plan.enabled=false`` ergonomic.  Unknown paths are
    rejected so a typo cannot silently turn a candidate experiment into the
    baseline configuration (``LearnLoopConfig`` intentionally allows legacy
    extra keys when loading vaults), and a forced ``algorithms.algorithm_version``
    below the oldest supported tag is refused.
    """

    payload = deepcopy(config.model_dump(mode="python"))
    requested_paths: list[tuple[str, tuple[str, ...]]] = []
    for assignment in assignments:
        path, separator, raw_value = str(assignment).partition("=")
        path = path.strip()
        if not separator or not path or not raw_value.strip():
            raise ConfigOverrideError(
                f"invalid config override {assignment!r}; expected dotted.path=value"
            )
        parts = tuple(part.strip() for part in path.split("."))
        if any(not part for part in parts):
            raise ConfigOverrideError(
                f"invalid config override path {path!r}; path segments cannot be empty"
            )
        cursor: Any = payload
        for part in parts[:-1]:
            if not isinstance(cursor, dict) or part not in cursor:
                raise ConfigOverrideError(f"unknown config path: {path}")
            cursor = cursor[part]
        leaf = parts[-1]
        if not isinstance(cursor, dict) or leaf not in cursor:
            raise ConfigOverrideError(f"unknown config path: {path}")
        cursor[leaf] = _parse_override_value(raw_value.strip())
        requested_paths.append((path, parts))

    try:
        candidate = type(config).model_validate(payload)
    except ValidationError as exc:
        raise ConfigOverrideError(f"candidate config is invalid: {exc}") from exc
    # The payload is a plain dump, which leaves retired fields out: the candidate takes the values the baseline's
    # config set them to, or every identity that puts them back would name another version than the vault's.
    carry_retired_values(config, candidate, replaced=tuple(parts for _path, parts in requested_paths))
    # A replay forced below the floor would run code no vault may be opened at any longer. Only a forced tag is
    # judged: the baseline's own tag was judged when the vault was opened.
    forced = any(parts == ("algorithms", "algorithm_version") for _path, parts in requested_paths)
    allowed = vault_root is not None and may_open_below_floor(vault_root)
    if forced and is_unknown(candidate.algorithms.algorithm_version):
        raise ConfigOverrideError(
            f"algorithms.algorithm_version={candidate.algorithms.algorithm_version} is a tag this LearnLoop does not "
            f"know; a shadow rebuild replays at {OLDEST_SUPPORTED} or later"
        )
    if forced and is_below_floor(candidate.algorithms.algorithm_version) and not allowed:
        raise ConfigOverrideError(
            f"algorithms.algorithm_version={candidate.algorithms.algorithm_version} is below "
            f"{OLDEST_SUPPORTED}, the oldest version this LearnLoop opens; a shadow rebuild replays at it or later"
        )

    normalized = candidate.model_dump(mode="json")
    applied: dict[str, Any] = {}
    for path, parts in requested_paths:
        cursor = normalized
        for part in parts:
            cursor = cursor[part]
        applied[path] = cursor
    return candidate, applied


def shadow_rebuild(
    vault: LoadedVault,
    *,
    assignments: Sequence[str] = (),
    observe: Callable[[LoadedVault, Repository], Any] | None = None,
) -> ShadowRebuildResult:
    """Replay all history on a scratch DB and compare learner projections.

    ``observe(vault, repository)``, when given, reads each side: the live database (attached
    read-only) under the baseline config, and the replayed copy under the candidate config. A
    failure in it fails the shadow run (``ShadowRebuildError``); the live database stays read-only.

    This entry point deliberately accepts a loaded vault rather than a writable
    repository.  It derives the existing live path from the *baseline* config,
    attaches that database read-only, and never calls migrations or state sync.
    A candidate ``storage.sqlite_path`` override therefore cannot redirect or
    mutate the source database.
    """

    live_path = VaultPaths(vault.root, vault.config).sqlite_path.resolve()
    if not live_path.is_file():
        raise ShadowRebuildError(f"live database does not exist: {live_path}")
    before_hash = _sha256_database(live_path)
    candidate_config: LearnLoopConfig | None = None
    applied: dict[str, Any] = {}
    baseline_snapshot: dict[str, dict[tuple[Any, ...], dict[str, Any]]] | None = None
    rebuild_result: OrchestratedRebuildResult | None = None
    candidate_snapshot: dict[str, dict[tuple[Any, ...], dict[str, Any]]] | None = None
    observed_before: Any = None
    observed_after: Any = None
    gate_before: dict[str, tuple[Any, ...]] = {}
    gate_after: dict[str, tuple[Any, ...]] = {}
    ledgers_before: dict[str, int] = {}
    ledgers_after: dict[str, int] = {}
    after_hash = before_hash
    try:
        live_repository = Repository.attach(live_path, read_only=True)
        baseline_snapshot = learner_state_snapshot(live_repository)
        forecasts_before = _forecast_digests(live_repository)
        gate_before = _gate_records(live_repository)
        ledgers_before = _ledger_counts(live_repository)
        if observe is not None:
            observed_before = _observed(observe, vault, live_repository, "the live database")
        candidate_config, applied = build_candidate_config(vault.config, assignments, vault_root=vault.root)
        candidate_vault = replace(vault, config=candidate_config)
        with tempfile.TemporaryDirectory(prefix="learnloop-shadow-rebuild-") as scratch:
            scratch_path = Path(scratch) / "state.sqlite"
            scratch_repository = Repository.attach(scratch_path, read_only=False)
            _backup_database(live_repository, scratch_repository)
            with scratch_repository.pinned():
                rebuild_result = rebuild_all_derived_state(
                    candidate_vault,
                    scratch_repository,
                )
                candidate_snapshot = learner_state_snapshot(scratch_repository)
                forecasts_after = _forecast_digests(scratch_repository)
                gate_after = _gate_records(scratch_repository)
                ledgers_after = _ledger_counts(scratch_repository)
                if observe is not None:
                    observed_after = _observed(observe, candidate_vault, scratch_repository, "the replayed copy")
    finally:
        # This check runs even if candidate validation/replay fails.  A mismatch
        # is elevated over the candidate error because isolation is the stronger
        # safety invariant.
        after_hash = _sha256_database(live_path)
        if after_hash != before_hash:
            raise LiveDatabaseChangedError(before_hash, after_hash)

    if (
        baseline_snapshot is None
        or candidate_config is None
        or rebuild_result is None
        or candidate_snapshot is None
    ):  # pragma: no cover
        raise ShadowRebuildError("shadow rebuild did not produce a candidate result")
    return ShadowRebuildResult(
        baseline_algorithm_version=vault.config.algorithms.algorithm_version,
        candidate_algorithm_version=candidate_config.algorithms.algorithm_version,
        applied_overrides=applied,
        learner_state_diff=semantic_diff(baseline_snapshot, candidate_snapshot),
        rebuild=rebuild_result,
        live_database_sha256_before=before_hash,
        live_database_sha256_after=after_hash,
        schedule_before=baseline_snapshot["schedule"],
        schedule_after=candidate_snapshot["schedule"],
        observed_before=observed_before,
        observed_after=observed_after,
        forecast_digests={"before": forecasts_before, "after": forecasts_after},
        followup_gate_records=_gate_records_diff(gate_before, gate_after),
        ledger_rows_added={name: ledgers_after.get(name, 0) - count for name, count in ledgers_before.items()
                           if ledgers_after.get(name, 0) != count},
    )


def _observed(
    observe: Callable[[LoadedVault, Repository], Any], vault: LoadedVault, repository: Repository, side: str
) -> Any:
    try:
        return observe(vault, repository)
    except ShadowRebuildError:
        raise
    except Exception as exc:  # noqa: BLE001 - named, as a shadow failure
        raise ShadowRebuildError(f"the shadow run's observer failed on {side}: {exc}") from exc



def _parse_override_value(raw_value: str) -> Any:
    try:
        return json.loads(raw_value)
    except json.JSONDecodeError:
        return raw_value


def _sha256_database(path: Path) -> str:
    """Digest of the main database file followed by its ``-wal``.

    In WAL mode committed pages can live in ``-wal`` until a checkpoint, so the
    main file alone does not identify the committed state.  A missing ``-wal``
    and an empty one digest the same: a read-only open creates an empty one.
    """

    digest = hashlib.sha256()
    wal_path = path.with_name(path.name + "-wal")
    for part in (path, wal_path):
        try:
            handle = part.open("rb")
        except FileNotFoundError:
            continue
        with handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):  # noqa: B023  called within this iteration, before the loop rebinds it
                digest.update(chunk)
    return digest.hexdigest()


def _backup_database(source: Repository, destination: Repository) -> None:
    """Make a transactionally consistent copy using the requested attach APIs."""

    with source.connection() as source_connection, destination.connection() as destination_connection:
        source_connection.backup(destination_connection)
        destination_connection.commit()


def learner_state_snapshot(
    repository: Repository, *, include_calibration_effects: bool = False,
) -> dict[str, dict[tuple[Any, ...], dict[str, Any]]]:
    """Read semantic rows for a shadow report or an atomic import's before/after report."""
    snapshot: dict[str, dict[tuple[Any, ...], dict[str, Any]]] = {
        "mastery": {},
        "facet": {},
        "schedule": {},
    }
    with closing(repository.connection()) as connection:
        specs = _PROJECTION_SPECS + (_CALIBRATION_SPECS if include_calibration_effects else ())
        for spec in specs:
            snapshot.setdefault(spec.family, {})
            columns = spec.key_columns + spec.value_columns
            rows = connection.execute(
                f'SELECT {", ".join(columns)} FROM "{spec.table}"'
            ).fetchall()
            for row in rows:
                # Prefix with the projection table because legacy and canonical
                # facet/schedule rows intentionally coexist.
                storage_key = (spec.table, *(row[column] for column in spec.key_columns))
                snapshot[spec.family][storage_key] = {
                    "projection": spec.table,
                    **{column: row[column] for column in spec.key_columns},
                    **{column: row[column] for column in spec.value_columns},
                }
    return snapshot


# Existing internal readers would otherwise lose their snapshot entry point.
_learner_state_snapshot = learner_state_snapshot


#: The follow-up gate's columns on ``attempt_surprise``: written live after the grade, carried by replay.
GATE_RECORD_COLUMNS = ("triggered_actions_json", "suppressed_actions_json", "gate_diagnostics_json")
_GATE_EMPTY = ((None, "[]"), (None, "[]"), (None, "null"))


def _gate_records(repository: Repository) -> dict[str, tuple[Any, ...]]:
    with closing(repository.connection()) as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'attempt_surprise'"
                              ).fetchone() is None:
            return {}
        return {str(row[0]): tuple(row[1:]) for row in connection.execute(
            f"SELECT attempt_id, {', '.join(GATE_RECORD_COLUMNS)} FROM attempt_surprise")}


def _forecast_digests(repository: Repository) -> dict[str, str]:
    """One digest per family, in stable identity order with JSON values decoded before hashing."""

    queries = (
        ("surprise", "attempt_surprise", "SELECT * FROM attempt_surprise ORDER BY attempt_id", ()),
        ("grade_receipts", "forecast_receipts", "SELECT * FROM forecast_receipts WHERE kind = ? ORDER BY receipt_key",
         ("item_unassisted_success_at_grade",)),
        ("subject_kl", "ad_attempt_trace", "SELECT attempt_id, json_extract(detail_json, '$.kl_observation') "
         "AS observation_json FROM ad_attempt_trace WHERE view = 'subject' ORDER BY attempt_id", ()),
    )
    digests = {}
    with closing(repository.connection()) as connection:
        present = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        for family, table, sql, args in queries:
            digest = hashlib.sha256()
            if table in present:
                for row in connection.execute(sql, args):
                    record = {key: json.loads(row[key]) if key.endswith("_json") and row[key] is not None else row[key]
                              for key in row.keys()}
                    digest.update(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
                    digest.update(b"\n")
            digests[family] = digest.hexdigest()
    return digests


def _ledger_counts(repository: Repository) -> dict[str, int]:
    """Rows per ledger and receipt table (``db.table_roles``), the tables a replay must not write history into."""

    from learnloop.db.table_roles import TABLE_ROLES, TableRole

    wanted = {name for name, role in TABLE_ROLES.items() if role in (TableRole.RAW_LEDGER, TableRole.RECEIPT)}
    with closing(repository.connection()) as connection:
        present = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        return {name: connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
                for name in sorted(wanted & present)}


def _gate_records_diff(before: Mapping[str, tuple[Any, ...]], after: Mapping[str, tuple[Any, ...]]) -> dict[str, Any]:
    """Counts only: rows on each side, rows the gate wrote something on before, and rows whose records changed."""

    def recorded(values: tuple[Any, ...]) -> bool:
        return any(value not in empty for value, empty in zip(values, _GATE_EMPTY, strict=True))

    common = set(before) & set(after)
    changed = sorted(key for key in common if before[key] != after[key])
    return {
        "rows_before": len(before), "rows_after": len(after),
        "recorded_before": sum(1 for values in before.values() if recorded(values)),
        "recorded_after": sum(1 for values in after.values() if recorded(values)),
        "changed": len(changed),
        "cleared": sum(1 for key in changed if recorded(before[key]) and not recorded(after[key])),
        "added": len(set(after) - set(before)), "removed": len(set(before) - set(after)),
    }


def semantic_diff(
    before: Mapping[str, Mapping[tuple[Any, ...], Mapping[str, Any]]],
    after: Mapping[str, Mapping[tuple[Any, ...], Mapping[str, Any]]],
) -> dict[str, Any]:
    """Compare the families selected by the snapshot, excluding write stamps and surrogate ids."""
    report: dict[str, Any] = {}
    for family in before:
        old = before[family]
        new = after[family]
        keys = sorted(
            set(old) | set(new),
            key=lambda value: json.dumps(value, sort_keys=True, default=str),
        )
        changes: list[dict[str, Any]] = []
        counts = {"added": 0, "removed": 0, "changed": 0, "unchanged": 0}
        for key in keys:
            old_row = old.get(key)
            new_row = new.get(key)
            if old_row is None:
                change = "added"
            elif new_row is None:
                change = "removed"
            elif old_row != new_row:
                change = "changed"
            else:
                counts["unchanged"] += 1
                continue
            counts[change] += 1
            key_fields = {
                field: value
                for field, value in (new_row or old_row or {}).items()
                if field == "projection" or field in _key_fields_for_projection(key[0])
            }
            entry: dict[str, Any] = {
                "change": change,
                "key": key_fields,
                "before": dict(old_row) if old_row is not None else None,
                "after": dict(new_row) if new_row is not None else None,
            }
            delta = _numeric_delta(old_row, new_row)
            if delta:
                entry["delta"] = delta
            changes.append(entry)
        report[family] = {"summary": counts, "changes": changes}
    report["summary"] = {
        family: sum(
            int(report[family]["summary"][kind])
            for kind in ("added", "removed", "changed")
        )
        for family in before
    }
    return report


def _key_fields_for_projection(projection: str) -> frozenset[str]:
    for spec in _PROJECTION_SPECS + _CALIBRATION_SPECS:
        if spec.table == projection:
            return frozenset(spec.key_columns)
    return frozenset()  # pragma: no cover - snapshots only use declared specs


def _numeric_delta(
    before: Mapping[str, Any] | None,
    after: Mapping[str, Any] | None,
) -> dict[str, int | float]:
    if before is None or after is None:
        return {}
    delta: dict[str, int | float] = {}
    for field in sorted(set(before) & set(after)):  # noqa: F402  a local loop variable; this function never calls dataclasses.field()
        old_value = before[field]
        new_value = after[field]
        if (
            isinstance(old_value, (int, float))
            and not isinstance(old_value, bool)
            and isinstance(new_value, (int, float))
            and not isinstance(new_value, bool)
            and old_value != new_value
        ):
            delta[field] = new_value - old_value
    return delta


__all__ = [
    "ConfigOverrideError",
    "LiveDatabaseChangedError",
    "ShadowRebuildError",
    "ShadowRebuildResult",
    "build_candidate_config",
    "shadow_rebuild",
    "learner_state_snapshot",
    "semantic_diff",
]
