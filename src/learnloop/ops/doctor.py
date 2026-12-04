from __future__ import annotations

import os
import sqlite3
import tomllib
from dataclasses import dataclass, field
from difflib import get_close_matches
from pathlib import Path
from types import UnionType
from typing import Any, Literal, Union, get_args, get_origin

from pydantic import BaseModel, ValidationError

from learnloop.ai.routing import runtime_for_provider
from learnloop.ai.runtime import AIRuntimeReport
from learnloop.config import (
    CODEX_PROVIDER_NAMES,
    OPENROUTER_TRANSCRIPTION_PROVIDER,
    LearnLoopConfig,
    load_config,
)
from learnloop.content.facet_identity.actions import (
    interrupted_actions,
    interrupted_registry_saves,
    recover_interrupted_actions,
)
from learnloop.content.pipeline.exam_marking import MARK_LABEL, held_back_readings
from learnloop.content.pipeline.reread import (
    carry_owed,
    finish_carry_over,
    restore_readable_revision,
    unread_current_revisions,
)
from learnloop.content.sources.exam_material import protection_issues, serve_refusals
from learnloop.content.sources.span_aliases import CITATION_MADE_AT_SQL, CitationResolver, CurrentKeys, reading_source
from learnloop.db.checkpoint import checkpoint_wal
from learnloop.db.connection import (
    WAL_RESET_ADVISORY_URL,
    WAL_RESET_FIXED_VERSIONS_TEXT,
    linked_sqlite_version,
    wal_unavailable_reason,
)
from learnloop.db.migrate import applied_versions, discover_migrations
from learnloop.db.repositories import Repository
from learnloop.db.storage import DatabaseStorage, inspect_database_storage
from learnloop.migration_coordinator import migrate_vault
from learnloop.learner.calibration import difficulty_miscalibration_flags
from learnloop.learner.facet_state_reader import (
    DERIVED_WITH_BELIEF_FIXES_KEY,
    FACET_BELIEF_CORRECTION_VERSIONS,
    facet_belief_corrections_on,
)
from learnloop.substrate.instrument_serving import (
    UNSERVABLE_REMEDIES,
    unservable_reason,
)
from learnloop.diagnosis.error_taxonomy_map import map_legacy_error_type
from learnloop.substrate.projection_switches import (
    FACET_BELIEF_FIXES_SNAPSHOT_KEY,
    INTERVAL_FACTOR_SNAPSHOT_KEY,
    projection_switches,
)
from learnloop.attempts.attempts import GradeChannelUnrecoverable, recover_grade_channel
from learnloop.grading_epochs import graded_more_than_once
from learnloop.substrate.compat.activity_backfill import SITTING_ATTEMPT_TYPE, answers_without_grade_record
from learnloop.substrate.replay import replay_learning_object
from learnloop.substrate.state_sync import StateSyncResult, sync_vault_state
from learnloop.vault.loader import load_vault
from learnloop.vault.models import (
    ConceptGraph,
    ConceptsFile,
    DefaultRubric,
    DoctorIssue,
    EvidenceFacetsFile,
    ErrorTypesFile,
    GoalsFile,
    LearningObject,
    LoadedVault,
    PracticeItem,
    RelationsFile,
)
from learnloop.vault.copy_locators import copies_missing_locators, repair_copy_locators
from learnloop.vault.paths import VaultPaths
from learnloop.vault.yaml_io import read_yaml_data
from learnloop.version_floor import refuse_below_floor

Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class HealthIssue:
    severity: Severity
    code: str
    message: str
    path: str | None = None
    entity_id: str | None = None
    details: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "path": self.path,
            "entity_id": self.entity_id,
        }
        if self.details is not None:
            payload["details"] = self.details
        return payload


@dataclass(frozen=True)
class DoctorReport:
    root: Path
    issues: list[HealthIssue] = field(default_factory=list)
    state_sync: StateSyncResult | None = None
    codex_runtime: AIRuntimeReport | None = None
    ai_runtime: AIRuntimeReport | None = None
    deprecated_table_row_counts: dict[str, int] = field(default_factory=dict)
    #: Aggregate contract-cell reachability (spec_measurement_efficiency §5.8.2).
    #: Aggregates only — §5.8's argument is stated in proportions, and the
    #: per-cell commissioning queue is unbounded, so it lives behind
    #: ``learnloop contract-reachability`` instead of every ``doctor --json``.
    contract_reachability: dict[str, Any] | None = None
    #: Journal mode, ``-wal`` size and filesystem of the state database, read
    #: from the header, ``stat`` and the mount table without opening it.
    storage: DatabaseStorage | None = None
    #: Per model route (call purpose), its last completed call and the
    #: failures since (``learnloop.ops.model_routes``); None without receipts.
    model_routes: list[dict[str, Any]] | None = None

    @property
    def clean(self) -> bool:
        return not self.issues

    @property
    def error_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity == "warning")

    def as_dict(self) -> dict[str, object]:
        return {
            "version": 1,
            "root": str(self.root),
            "clean": self.clean,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "issues": [issue.as_dict() for issue in self.issues],
            "state_sync": self.state_sync.as_dict() if self.state_sync else None,
            "codex_runtime": self.codex_runtime.as_dict() if self.codex_runtime else None,
            "ai_runtime": self.ai_runtime.as_dict() if self.ai_runtime else None,
            "deprecated_table_row_counts": self.deprecated_table_row_counts,
            "contract_reachability": self.contract_reachability,
            "storage": self.storage.as_dict() if self.storage else None,
            "model_routes": self.model_routes,
        }


def run_doctor(root: Path, *, fix_state: bool = False, ai: bool = False, ai_provider: str | None = None) -> DoctorReport:
    vault_root = root.resolve()
    issues: list[HealthIssue] = []
    config = _load_config_for_doctor(vault_root, issues)
    if config is None:
        return DoctorReport(root=vault_root, issues=issues)
    # Before --fix-state migrates or recovers anything: load_vault below would refuse it only after those writes.
    refuse_below_floor(vault_root, config)
    _check_retired_config(vault_root, issues)
    _check_codex_pins(vault_root, config, issues)
    _check_chatgpt_plan_routes(vault_root, config, issues, machine_state=ai)
    codex_runtime, ai_runtime = _requested_ai_runtimes(vault_root, config, ai=ai, ai_provider=ai_provider)

    paths = VaultPaths(vault_root, config)
    parsed_yaml = _ParsedYamlFiles()
    _check_layout(paths, issues)
    _check_schema_versions(paths, issues, parsed_yaml)
    _check_unknown_yaml_keys(paths, issues, parsed_yaml)
    if fix_state:
        migrate_vault(paths.root, paths.sqlite_path)
        checkpoint_wal(paths.sqlite_path, reason="doctor --fix-state")
    storage = _check_storage(paths, issues)
    repository, database_tables = _attach_state_database(paths, issues, fix_state=fix_state)
    deprecated_table_row_counts: dict[str, int] = {}
    if repository is not None:
        deprecated_table_row_counts = _check_deprecated_tables(
            repository,
            database_tables,
            issues,
        )
        _check_retired_keep_local(repository, database_tables, issues)
    model_routes = (
        _check_model_routes(config, repository, issues)
        if repository is not None and "model_call_receipts" in database_tables else None
    )
    _recover_apply_intents(
        paths,
        repository,
        database_tables,
        issues,
        fix_state=fix_state,
    )
    _recover_facet_identity_actions(
        paths,
        repository,
        database_tables,
        issues,
        fix_state=fix_state,
    )

    if fix_state:
        # Apply-intent and facet-identity recovery may have rewritten vault
        # files since they were parsed.
        parsed_yaml.clear()
    try:
        vault = load_vault(vault_root, read_yaml_file=parsed_yaml.read)
    except Exception as exc:
        issues.append(_issue("error", "vault:load_failed", f"Vault could not be loaded: {exc}", vault_root))
        return DoctorReport(
            root=vault_root,
            issues=issues,
            codex_runtime=codex_runtime,
            ai_runtime=ai_runtime,
            deprecated_table_row_counts=deprecated_table_row_counts,
            storage=storage,
            model_routes=model_routes,
        )

    issues.extend(_from_loader_issue(issue) for issue in vault.issues)
    # An empty file loads with no issue of its own; every exam-material reader refuses it all the same.
    for reason in protection_issues(vault):
        issues.append(_issue(
            "error", "source_sets:unreadable",
            f"sources/source_sets.yaml: {reason}; protected exam material can't be told from teaching material "
            "until it is fixed, so what depends on that is stopped.",
            VaultPaths(vault.root, vault.config).source_sets_path))
    _check_references(vault, issues)
    _check_remint_locators(vault, repository, issues, fix_state=fix_state)

    _check_source_sets(vault, repository, database_tables, issues)
    state_sync_result = (
        sync_vault_state(vault, repository)
        if fix_state and repository is not None
        else None
    )
    if repository is not None:
        _check_database_state(vault, repository, database_tables, issues)
        if _has_tables(database_tables, "practice_attempts", "activity_administrations", "activity_observations",
                       "raw_grade_events"):
            _check_answers_without_grade_record(vault, repository, issues, fix_state=fix_state)
        if _has_tables(database_tables, "diagnosis_input_captures", "text_write_provenance"):
            _check_input_captures(vault, repository, issues)
        if _has_tables(database_tables, "source_artifacts", "source_revisions", "source_extraction_runs"):
            _check_reread_state(vault, repository, database_tables, issues, fix_state=fix_state)
    _check_criterion_facet_maps(vault, issues)
    _check_registered_facets(vault, issues)
    _check_facet_contract_completeness(vault, issues)
    _check_blueprints_and_criteria(vault, issues)
    _check_required_methods(vault, issues)
    # Slice 2 T5: a cosine column beside the lexical scores (stored vectors only).
    nominator = review_nominator(vault)
    _check_concept_merge_candidates(vault, issues, nominator)
    _check_facet_merge_candidates(vault, issues, nominator)
    _check_registry_near_duplicate_facets(vault, issues, nominator)
    _check_learning_object_merge_candidates(vault, issues)
    if repository is not None:
        _check_database_contracts(vault, repository, database_tables, issues, fix_state=fix_state)
    reachability = _check_contract_cell_reachability(vault, issues)

    return DoctorReport(
        root=vault_root,
        issues=_dedupe(issues),
        state_sync=state_sync_result,
        codex_runtime=codex_runtime,
        ai_runtime=ai_runtime,
        deprecated_table_row_counts=deprecated_table_row_counts,
        contract_reachability=reachability,
        storage=storage,
        model_routes=model_routes,
    )


def _check_remint_locators(vault: Any, repository: Repository | None, issues: list[HealthIssue], *,
                           fix_state: bool) -> None:
    """A "Keep as practice" copy made before copies kept their source's locators (``probe_remint``): the exam
    classifier cannot see the passage it was made from, so protecting that passage would not protect the copy. An
    error when the source is protected now (the copy is unprotected practice of it), a warning otherwise;
    ``--fix-state`` copies the locators in."""

    missing = copies_missing_locators(vault)
    if not missing:
        return
    if fix_state:
        repair_copy_locators(vault.root, vault)
        return
    for remint, source in missing:
        protected = (serve_refusals(vault, repository, [source], surface="session_serve").get(source.id)
                     if repository is not None else None)
        issues.append(_issue(
            "error" if protected else "warning", "remint:missing_source_locators",
            f"{remint.id} was kept as practice from {source.id} without the passage it was made from"
            + (", which is now protected exam material" if protected else "")
            + "; run `learnloop doctor --fix-state` to copy it in.",
            entity_id=remint.id, details={"source_practice_item_id": source.id, "protected": protected}))


def _check_model_routes(
    config: LearnLoopConfig, repository: Repository, issues: list[HealthIssue],
) -> list[dict[str, Any]]:
    """Each model route's last completed call and failures since, from receipts.

    A warning only for a route that failed since its provider/model last
    changed with nothing completed since (or never completed); the facts for
    every route go in the report (``model_routes``). Read-only.
    """

    from learnloop.ops.model_routes import FINDING_CODE, check_model_routes

    configured = {name: getattr(profile, "model", None) for name, profile in config.ai.providers.items()}
    routes = check_model_routes(repository, configured)
    for route in routes:
        if route.flagged:
            issues.append(_issue("warning", FINDING_CODE, route.message(), entity_id=route.purpose,
                                 details=route.as_dict()))
    return [route.as_dict() for route in routes]


def _check_codex_pins(root: Path, config: LearnLoopConfig, issues: list[HealthIssue]) -> None:
    """Plan-first transport T1: every learnloop.toml setting that still names a Codex profile.

    Such a route reads unavailable; ``learnloop doctor --fix`` rewrites it to the ChatGPT-plan profile of the
    same tier. Settings written in the file only (never a code default).
    """

    from learnloop.ops.plan_transport import (
        FINDING_CODE,
        METERED_FALLBACK_CODE,
        codex_pins,
        finding_message,
        metered_fallback_message,
    )

    path = root / "learnloop.toml"
    for pin in codex_pins(root, config):
        issues.append(_issue("warning", FINDING_CODE, finding_message(pin), path,
                             details={**pin.as_dict(), "fix": "doctor --fix"}))
    metered = metered_fallback_message(config)
    if metered is not None:
        issues.append(_issue("warning", METERED_FALLBACK_CODE, metered, path,
                             details={"setting": "ai.fallback_provider", "value": config.ai.fallback_provider}))


def _check_chatgpt_plan_routes(root: Path, config: LearnLoopConfig, issues: list[HealthIssue], *,
                               machine_state: bool = False) -> None:
    """Warn when a route uses a ``chatgpt_plan`` profile that cannot serve it.

    Reads the profile and the machine's sign-in status files only: no network,
    no token, no provider process. A profile no route uses is not checked.
    Configuration is always checked: a missing model, a disabled profile, and
    a model the signed-in account does not list (the list
    ``learnloop ai models chatgpt`` last fetched). The machine's sign-in and
    pause state is checked under ``doctor --ai`` (``machine_state``) only:
    since plan-first transport T1 every vault uses the plan, so a signed-out
    machine is not a problem of each vault (``learnloop ai status chatgpt``
    and the desktop's "Continue with ChatGPT" report it).
    """

    from learnloop.ai.chatgpt_plan.routes import plan_profiles
    from learnloop.ai.chatgpt_plan.session import PlanSession

    profiles = [entry for entry in plan_profiles(config) if entry["in_use"]]
    if not profiles:
        return
    session = PlanSession()
    status = session.status()
    try:
        listed = session.listed_models() if status.signed_in else None
    except Exception:  # noqa: BLE001 - an unreadable store lists nothing
        listed = None
    path = root / "learnloop.toml"
    for entry in profiles:
        uses = entry["routes"] + (["active_provider"] if entry["active_provider"] else []) + (
            ["fallback_provider"] if entry["fallback_provider"] else [])
        details = {"provider": entry["name"], "routes": uses}
        if not entry["model"]:
            issues.append(_issue("warning", "ai:chatgpt_plan_missing_model",
                                 f"ai.providers.{entry['name']} (chatgpt_plan) has no model; pick one from "
                                 "`learnloop ai models chatgpt`.", path, details=details))
            continue
        if not entry["enabled"]:
            issues.append(_issue("warning", "ai:chatgpt_plan_disabled",
                                 f"ai.providers.{entry['name']} is disabled (enabled = false) but "
                                 f"{', '.join(uses)} still name it; those routes fall back or stay unavailable.",
                                 path, details=details))
            continue
        if listed is not None and entry["model"] not in listed["slugs"]:
            shown = ", ".join(listed["slugs"][:12]) or "none"
            issues.append(_issue(
                "warning", "ai:chatgpt_plan_model_not_listed",
                f"ai.providers.{entry['name']} uses model {entry['model']!r}, which your ChatGPT account does not "
                f"list (it lists: {shown}; checked {listed.get('at')} by `learnloop ai models chatgpt`). "
                f"{', '.join(uses)} would be refused. Set the slug under [ai.providers.{entry['name']}] model "
                "(the chatgpt_low and chatgpt_medium tiers copy [ai.providers.chatgpt]).",
                path, details={**details, "model": entry["model"], "listed": listed["slugs"]}))
            continue
        if not machine_state:
            continue
        state, message = status.readiness(pause_minutes=entry["usage_limit_pause_minutes"])
        if state != "ready":
            issues.append(_issue("warning", f"ai:chatgpt_plan_{state}",
                                 f"{', '.join(uses)} use ai.providers.{entry['name']}: {message}",
                                 path, details={**details, "state": state}))


def _requested_ai_runtimes(
    vault_root: Path,
    config: LearnLoopConfig,
    *,
    ai: bool,
    ai_provider: str | None,
) -> tuple[AIRuntimeReport | None, AIRuntimeReport | None]:
    """``(codex_runtime, ai_runtime)`` for ``doctor --ai``; both None otherwise.

    Plain doctor never probes a provider or starts a provider process.
    """

    if not ai:
        return None, None
    selected_provider = (
        ai_provider
        or os.environ.get("LEARNLOOP_AI_PROVIDER")
        or config.ai.active_provider
    )
    ai_runtime = runtime_for_provider(vault_root, config, selected_provider)
    # ``codex_runtime`` is a field of the JSON contract that mirrors the one
    # explicitly requested diagnostic when it is a Codex provider.
    codex_runtime = ai_runtime if selected_provider in CODEX_PROVIDER_NAMES else None
    return codex_runtime, ai_runtime


def _attach_state_database(
    paths: VaultPaths,
    issues: list[HealthIssue],
    *,
    fix_state: bool,
) -> tuple[Repository | None, set[str]]:
    """The state database (read-only unless fixing) and its table names, or ``(None, set())``."""

    if not _check_sqlite(paths, issues):
        return None, set()
    try:
        repository = Repository.attach(
            paths.sqlite_path,
            read_only=not fix_state,
        )
        return repository, _database_tables(repository)
    except sqlite3.Error as exc:
        issues.append(
            _issue(
                "error",
                "sqlite:unreadable",
                f"SQLite state database could not be read: {exc}",
                paths.sqlite_path,
            )
        )
        return None, set()


def _check_database_state(
    vault: LoadedVault,
    repository: Repository,
    database_tables: set[str],
    issues: list[HealthIssue],
) -> None:
    """Checks of derived learner state; each runs only when its tables exist."""

    if _has_tables(
        database_tables,
        "practice_item_state",
        "learning_object_mastery",
        "error_events",
    ):
        _check_sql_state(vault, repository, issues)
    if _has_tables(database_tables, "practice_attempts", "derived_state_rebuilds"):
        _check_derived_state_rebuild_marker(vault, repository, issues)
        _check_projection_switches(vault, repository, issues)
    if "proposed_patch_items" in database_tables:
        _check_invalid_proposals(repository, issues)
    if _has_tables(database_tables, "practice_attempts", "attempt_surprise"):
        _check_difficulty_calibration(vault, repository, issues)
    if "practice_item_quality_state" in database_tables:
        _check_bad_item_suspicion(vault, repository, issues)
    if "post_attempt_jobs" in database_tables:
        _check_post_attempt_jobs(repository, issues)
    if _has_tables(database_tables, "source_block_fts", "source_document_blocks"):
        _check_source_block_fts(repository, issues)


def _check_input_captures(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    """A model-written text whose input capture is missing or broken (the capture tag's integrity rule): the text
    stays stored and held back, and only a live repair (a re-diagnosis or a re-reading, which captures anew)
    replaces it. Neither ``--fix-state`` nor a rebuild reconstructs one: what the model was shown is not on record."""

    from learnloop.db.stores.input_captures import integrity_problems
    from learnloop.ai.input_capture import enabled

    with repository.connection() as connection:
        problems = integrity_problems(connection, at_tag=enabled(vault))
    for problem in problems:
        issues.append(_issue(
            "error", "input_captures:integrity",
            f"{problem[:1].upper()}{problem[1:]}: what the model was shown is not on record, so the text is held "
            "back. Diagnose or read it again live to replace it; a rebuild never reconstructs it.",
            repository.sqlite_path))


def _check_answers_without_grade_record(
    vault: LoadedVault, repository: Repository, issues: list[HealthIssue], *, fix_state: bool
) -> None:
    """Answers saved without their grade record (the grade channel's write failed when they
    were saved). A rebuild derives and leaves them so; ``--fix-state`` is the explicit repair that records them,
    replaying their topics with those answers named."""

    missing = _with_recoverability(repository, answers_without_grade_record(vault, repository))
    if missing and fix_state:
        by_topic: dict[str, set[str]] = {}
        for entry in missing:
            if entry.get("unrecoverable"):
                continue  # the live grade's inputs are not on record: reported, never repaired with guessed ones
            by_topic.setdefault(str(entry["learning_object_id"]), set()).add(str(entry["attempt_id"]))
        for learning_object_id, attempt_ids in sorted(by_topic.items()):
            replay_learning_object(vault, repository, learning_object_id,
                                   repairing_grade_records=frozenset(attempt_ids))
        missing = _with_recoverability(repository, answers_without_grade_record(vault, repository))
    if not missing:
        return
    unknown = sum(1 for entry in missing if entry.get("provenance") == "unknown")
    unrecoverable = sum(1 for entry in missing if entry.get("unrecoverable"))
    issues.append(_issue(
        "warning",
        "answers:grade_record_missing",
        f"{len(missing)} answer{'s were' if len(missing) != 1 else ' was'} saved without a grade record (saving "
        "that record failed at the time); a rebuild leaves it as it is. Run `learnloop doctor --fix-state` to "
        "record it."
        + (f" For {unknown} of them LearnLoop can't tell whether saving failed or the answer is from before this "
           "kind of answer kept a grade record (none of its kind has one); they are marked `provenance: unknown`."
           if unknown else "")
        + (f" {unrecoverable} can't be recorded: what their grade was given with is no longer on record (marked "
           "`unrecoverable`), so they are left as they are." if unrecoverable else ""),
        repository.sqlite_path,
        details={"answers": missing},
    ))


def _with_recoverability(repository: Repository, missing: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each missing grade record with, where the repair cannot read back what its live grade was given with
    (``attempts.recover_grade_channel``), why (``unrecoverable``); an exam sitting's answer is written by the sitting
    alone, so the repair (which records through the practice channel) never records it."""

    out = []
    for entry in missing:
        attempt = repository.fetch_practice_attempt(str(entry["attempt_id"]))
        reason = None
        if attempt is None:
            reason = "answer_missing"
        elif str(attempt.get("attempt_type")) == SITTING_ATTEMPT_TYPE and not graded_more_than_once(
                repository.fetch_grading_evidence(str(entry["attempt_id"]), include_superseded=True)):
            reason = "exam_sitting_channel"
        else:
            try:
                recover_grade_channel(repository, attempt)
            except GradeChannelUnrecoverable as exc:
                reason = exc.reason
        out.append({**entry, "unrecoverable": reason} if reason else entry)
    return out


def _book_title(repository: Repository, source_id: str) -> str:
    artifact = repository.get_source_artifact(source_id) or {}
    return str(artifact.get("display_title") or artifact.get("canonical_uri") or source_id)


def _check_reread_state(
    vault: LoadedVault,
    repository: Repository,
    database_tables: set[str],
    issues: list[HealthIssue],
    *,
    fix_state: bool,
) -> None:
    """Re-read safety (docs/reviews/reread-safety.md): what reading a book
    again can leave behind.

    * an error when a book's current revision has no completed reading while
      an older one has (the E1 state: the book shows no reading), fixed by
      ``--fix-state`` (the card's "Open the reading you had" does the same);
    * a warning for source-object citations whose text on the book's current
      reading differs from the reading they cite (or whose reading is unknown);
    * a warning for links (and YAML source refs) pinned to a reading that is
      no longer current and that do not resolve to the same text on it;
    * a warning for a re-read whose carry-over (progress, study map, notes)
      failed or was interrupted (Codex review F7), finished by
      ``--fix-state`` (the card's "Finish moving them" does the same);
    * a warning naming each book whose reading is held back whole until the
      owner marks its exam material on it (``exam_material`` rule 4,
      protection redesign): only the owner can mark it (the card's "Mark exam
      material on this reading"), so ``--fix-state`` never does.
    The citation and link warnings read through the one alias authority
    (``span_aliases``)."""

    for state in unread_current_revisions(repository):
        if fix_state:
            restore_readable_revision(repository, state["source_id"])
            continue
        title = _book_title(repository, state["source_id"])
        issues.append(_issue(
            "error",
            "source:current_revision_unread",
            f"'{title}' shows no reading: its current revision has none while an earlier one does (a re-read "
            "of a file that had changed). Fix: `learnloop doctor --fix-state`, or 'Open the reading you had' "
            "on its card in the Library. Nothing is lost.",
            entity_id=state["source_id"],
            details={**state, "fix": "doctor --fix-state"},
        ))

    for artifact in repository.all_source_artifacts():
        source_id = str(artifact["id"])
        owed = carry_owed(repository, source_id)
        if owed is None:
            continue
        if fix_state:
            try:
                finish_carry_over(repository, source_id)
                continue
            except Exception as exc:  # noqa: BLE001 - still owed: reported below
                owed = {**owed, "error": f"{type(exc).__name__}: {exc}"}
        issues.append(_issue(
            "warning",
            "source:reread_carry_incomplete",
            f"'{_book_title(repository, source_id)}' was read again, but moving the learner's progress, study map "
            "and notes to the new reading didn't finish. Fix: `learnloop doctor --fix-state`, or 'Finish moving "
            "them' on its card in the Library. Nothing is lost: they are still on the earlier reading.",
            entity_id=source_id,
            details={**owed, "fix": "doctor --fix-state"},
        ))

    for held in held_back_readings(vault, repository):
        older = held["older"]
        ambiguous = set(held.get("ambiguous") or ())
        why = ("exam material was marked on it before LearnLoop recorded which reading it was marked on, so it "
               "can't tell where that material is" if ambiguous & {"scope", "selection"} else
               "LearnLoop found exam questions in it before it recorded which reading it found them on, so it "
               "can't tell where they are" if ambiguous else
               "exam material is marked on another reading of it and none on this one")
        issues.append(_issue(
            "warning",
            "source:reading_held_back",
            f"'{_book_title(repository, held['source_id'])}': its reading {held['extraction_id']} is held back "
            f"whole (no explanations, questions, search or Ask) because {why}. Fix: the owner taps "
            f"'{MARK_LABEL}' on its card in the Library."
            + (f" {len(older)} older reading(s) of it stay held back too." if older else ""),
            entity_id=held["source_id"],
            details={**held, "fix": "the card's mark_exam_material action (owner only)"},
        ))

    current = CurrentKeys(repository)
    if "source_object_citations" in database_tables:
        resolver = CitationResolver(repository)
        changed: dict[str, dict[str, int]] = {}
        with repository.connection() as connection:
            rows = [dict(row) for row in connection.execute(
                f"SELECT c.id, c.revision_id, c.span_id, c.block_content_hash, {CITATION_MADE_AT_SQL} AS created_at, "
                "r.source_id FROM source_object_citations c "
                "JOIN source_object_versions v ON v.id = c.source_object_version_id "
                "JOIN source_revisions r ON r.id = c.revision_id"
            ).fetchall()]
        for row in rows:
            resolution = resolver.resolve(row)
            status = "unknown_reading" if resolution is None else resolution.status
            if status == "current":
                continue
            changed.setdefault(str(row["source_id"]), {}).setdefault(status, 0)
            changed[str(row["source_id"])][status] += 1
        for source_id, counts in sorted(changed.items()):
            issues.append(_issue(
                "warning",
                "source:citation_text_changed",
                f"{sum(counts.values())} source-object citation(s) on '{_book_title(repository, source_id)}' name "
                "text that differs on its current reading (it was read again); the Reader shows them flagged "
                "until they are placed again.",
                entity_id=source_id,
                details={"by_status": counts},
            ))

    pinned: dict[str, dict[str, int]] = {}
    seen: set[tuple[str, str]] = set()

    def note(extraction_id: str, span_id: str) -> None:
        key = (extraction_id, span_id)
        if key in seen:
            return
        seen.add(key)
        reading = current.current_of(extraction_id)
        if reading is None or reading == extraction_id:
            return
        resolution = current.resolve(extraction_id, span_id)
        if resolution.exact:
            return
        source_id = reading_source(repository, extraction_id) or ""
        pinned.setdefault(source_id, {}).setdefault(resolution.status, 0)
        pinned[source_id][resolution.status] += 1

    from learnloop.ingest.locators import parse_block_span

    if "entity_source_links" in database_tables:
        with repository.connection() as connection:
            links = [dict(row) for row in connection.execute(
                "SELECT extraction_id, locator FROM entity_source_links "
                "WHERE extraction_id IS NOT NULL AND status IN ('current', 'needs_reanchor')"
            ).fetchall()]
        for link in links:
            parsed = parse_block_span(str(link.get("locator") or ""))
            if parsed is not None:
                note(parsed[0], parsed[1])
    entities = [*vault.learning_objects.values(), *vault.evidence_facets.values(), *vault.practice_items.values()]
    for entity in entities:
        for ref in getattr(getattr(entity, "provenance", None), "source_refs", None) or []:
            parsed = parse_block_span(str(getattr(ref, "locator", "") or ""))
            if parsed is not None and repository.get_extraction_run(parsed[0]) is not None:
                note(parsed[0], parsed[1])
    for source_id, counts in sorted(pinned.items()):
        issues.append(_issue(
            "warning",
            "source:links_on_old_reading",
            f"{sum(counts.values())} link(s) to '{_book_title(repository, source_id)}' are pinned to a reading "
            "that is no longer current and don't match the same text on the current one; the Reader shows them "
            "flagged (needs_reanchor) or not at all (stale) until they are placed again.",
            entity_id=source_id or None,
            details={"by_status": counts},
        ))


def _check_source_block_fts(repository: Repository, issues: list[HealthIssue]) -> None:
    """Slice 2 T6: the DERIVED keyword index matches the source blocks.

    The index is keyed by the blocks' implicit rowid; a table rebuild that
    renumbered rowids or dropped the triggers leaves stale or missing rows,
    which the source_block_fts replayer repairs.
    """

    from learnloop.db.stores.source_block_fts import fts_drift

    with repository.connection() as connection:
        drift = fts_drift(connection)
    if drift["stale"] or drift["missing"]:
        issues.append(
            _issue(
                "warning",
                "sql:source_block_fts_drift",
                f"The source keyword index (source_block_fts) has drifted from the source blocks: "
                f"{drift['stale']} stale and {drift['missing']} missing rows. Run "
                "`learnloop rebuild-derived-state` to rebuild it.",
                details=drift,
            )
        )


#: A queued diagnosis older than this is reported stale (the worker, a drain or
#: the next app start should have run it).
STALE_POST_ATTEMPT_JOB_HOURS = 24


def _check_post_attempt_jobs(repository: Repository, issues: list[HealthIssue]) -> None:
    """Slice 1 §11: failed and stale diagnosis/embedding jobs.

    A failed diagnosis leaves the grade intact; it is reported so the owner can
    retry it (``learnloop diagnose retry --attempt <id>``). A stale job is one
    still queued or leased long after its attempt.
    """

    from datetime import UTC, datetime, timedelta

    from learnloop.clock import parse_utc

    now = datetime.now(UTC)
    stale_before = now - timedelta(hours=STALE_POST_ATTEMPT_JOB_HOURS)
    for job in repository.post_attempt_jobs(states=("failed",)):
        issues.append(
            _issue(
                "warning",
                f"diagnosis:{job['kind']}_job_failed",
                f"Post-attempt {job['kind']} job failed for attempt {job['attempt_id']}: "
                f"{job.get('last_error') or 'unknown error'}. Retry with "
                f"`learnloop diagnose retry --attempt {job['attempt_id']}`.",
                entity_id=str(job["attempt_id"]),
                details={"job_id": job["id"], "attempt_count": job["attempt_count"]},
            )
        )
    for job in repository.post_attempt_jobs(states=("queued", "leased")):
        created = parse_utc(str(job.get("created_at") or ""))
        if created is None or created > stale_before:
            continue
        issues.append(
            _issue(
                "warning",
                f"diagnosis:{job['kind']}_job_stale",
                f"Post-attempt {job['kind']} job for attempt {job['attempt_id']} has been "
                f"{job['state']} since {job['created_at']}. Run `learnloop diagnose drain`.",
                entity_id=str(job["attempt_id"]),
                details={"job_id": job["id"], "last_error": job.get("last_error")},
            )
        )


def _check_database_contracts(
    vault: LoadedVault,
    repository: Repository,
    database_tables: set[str],
    issues: list[HealthIssue],
    *,
    fix_state: bool,
) -> None:
    """Checks of diagnostic proposals, goal-contract drift, canonical facet state and
    pre-practice identifiability; each runs only when its tables exist."""

    if _has_tables(database_tables, "proposed_patches", "proposed_patch_items"):
        _check_duplicate_diagnostic_proposals(vault, repository, issues)
    if _has_tables(database_tables, "goal_contract_heads", "goal_contract_versions"):
        _check_contract_drift(vault, repository, issues)
    if _has_tables(database_tables, "facet_merges", "facet_recall_state"):
        _check_mvp07_canonical_state(vault, repository, issues)
    if _has_tables(
        database_tables,
        "subject_identifiability_watermarks",
        "misconceptions",
    ):
        _check_pre_first_practice_identifiability(
            vault,
            repository,
            issues,
            fix_state=fix_state,
        )


def _load_config_for_doctor(root: Path, issues: list[HealthIssue]) -> LearnLoopConfig | None:
    path = root / "learnloop.toml"
    if not path.exists():
        issues.append(_issue("error", "config:missing", "learnloop.toml is missing", path))
        return None
    try:
        return load_config(path)
    except (OSError, ValueError, ValidationError) as exc:
        issues.append(_issue("error", "config:invalid", f"learnloop.toml is invalid: {exc}", path))
        return None


def _check_retired_config(root: Path, issues: list[HealthIssue]) -> None:
    """Migration warning for retired config blocks (knowledge-model §8.3/§15).

    ``[cross_lo_propagation]`` (and ``propagation_mean_floor_mass``) are retired:
    the LO-to-LO graph prior is now prerequisite-only, direction-respecting, and
    shadow-only, and the error gates were dormant. A vault TOML that still
    declares them parses (for back-compat) but the values are ignored, so warn.

    Parses the TOML (comments are ignored) so a documentation comment mentioning
    the retired block never false-positives.
    """

    path = root / "learnloop.toml"
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return

    if "codex" in data:
        issues.append(
            _issue(
                "warning",
                "config:legacy_codex_translated",
                "The deprecated [codex] table was translated in memory to "
                "[ai.providers.codex]; rewrite it using the canonical provider table.",
                path,
                details={
                    "from": "codex",
                    "to": "ai.providers.codex",
                    "action": "rewrite_config",
                },
            )
        )

    ingest = data.get("ingest")
    audio = ingest.get("audio") if isinstance(ingest, dict) else None
    if (
        isinstance(audio, dict)
        and str(audio.get("provider") or "").strip().lower() == "openrouter"
    ):
        issues.append(
            _issue(
                "warning",
                "config:legacy_audio_transcription_translated",
                "The legacy [ingest.audio] provider = \"openrouter\" setting was "
                "translated in memory to a dedicated AI profile and the "
                "transcription task route; rewrite it using canonical [ai] tables.",
                path,
                details={
                    "from": "ingest.audio.provider",
                    "to": f"ai.providers.{OPENROUTER_TRANSCRIPTION_PROVIDER}",
                    "route": "ai.routing.transcription",
                    "action": "rewrite_config",
                },
            )
        )

    ai = data.get("ai")
    routing = ai.get("routing") if isinstance(ai, dict) else None
    if isinstance(routing, dict):
        from learnloop.config.schema import RETIRED_ROUTES

        for route, reason in RETIRED_ROUTES.items():
            if route in routing:
                issues.append(
                    _issue(
                        "warning",
                        "config:retired_route",
                        f"learnloop.toml sets retired 'ai.routing.{route}'; the value is "
                        f"ignored and should be removed. {reason}",
                        path,
                        details={"setting": f"ai.routing.{route}", "action": "remove"},
                    )
                )

    retired_setting_paths = (
        ("forecasts",),
        ("probe", "episode", "self_graded_evidence_weight"),
        ("recall_coverage", "facet_recall_prior_pseudo_count"),
        ("probe", "dialogue", "max_turns"),
        ("recall_coverage", "coverage_epsilon"),
        ("ingest", "budgets", "evidence_span_input_tokens"),
        # Facet identity locks were removed (owner, 2026-10-12).
        ("locks",),
        ("facet_identity", "merge_locked_facets"),
    )
    for setting_path in retired_setting_paths:
        value: Any = data
        for segment in setting_path:
            if not isinstance(value, dict) or segment not in value:
                break
            value = value[segment]
        else:
            dotted = ".".join(setting_path)
            issues.append(
                _issue(
                    "warning",
                    "config:retired_setting",
                    f"learnloop.toml sets retired '{dotted}'; the value is ignored and should be removed.",
                    path,
                    details={"setting": dotted, "action": "remove"},
                )
            )

    legacy_codex = data.get("codex")
    auth_locations: list[str] = []
    if isinstance(legacy_codex, dict) and "auth_mode" in legacy_codex:
        auth_locations.append("codex.auth_mode")
    ai = data.get("ai")
    providers = ai.get("providers") if isinstance(ai, dict) else None
    if isinstance(providers, dict):
        auth_locations.extend(
            f"ai.providers.{name}.auth_mode"
            for name, profile in providers.items()
            if isinstance(profile, dict) and "auth_mode" in profile
        )
    for location in auth_locations:
        issues.append(
            _issue(
                "warning",
                "config:retired_auth_mode",
                f"learnloop.toml sets retired '{location}'; authentication is provider-native and this value is ignored.",
                path,
                details={"setting": location, "action": "remove"},
            )
        )

    retired = [
        name
        for name in ("cross_lo_propagation", "propagation_mean_floor_mass")
        if name in data
    ]
    for name in retired:
        issues.append(
            _issue(
                "warning",
                "config:retired_cross_lo_propagation",
                f"learnloop.toml sets retired '{name}' (knowledge-model §8.3): "
                "the value is ignored — remove the block. The graph prior is now "
                "prerequisite-only and shadow-only.",
                path,
            )
        )


def _check_retired_keep_local(repository: Repository, database_tables: set[str], issues: list[HealthIssue]) -> None:
    """The per-book "Keep this book on this computer" (spec ux_learnloop_v1
    §6.6, migration 198's ``source_artifacts.keep_local``) is retired (owner,
    2026-10-13: sending books to an AI is fine; the opt-out was not asked
    for). The column stays and nothing consults it (generic ``SELECT *``
    reads still fetch it; only this check looks at its value), so a book
    that still has it set is named: its passages may now be sent to the AI
    the learner connected, under the connection's one OK."""

    if "source_artifacts" not in database_tables:
        return
    try:
        kept = repository.sources_with_retired_keep_local()
    except sqlite3.Error:
        return
    if not kept:
        return
    issues.append(
        _issue(
            "warning",
            "source:retired_keep_local",
            f"{len(kept)} book(s) still carry the retired 'Keep this book on this computer' choice "
            "(source_artifacts.keep_local); it is ignored now, so their passages may be sent to the AI "
            "you connected, as for every other book.",
            details={"setting": "source_artifacts.keep_local", "source_ids": kept, "action": "none"},
        )
    )


def _check_layout(paths: VaultPaths, issues: list[HealthIssue]) -> None:
    for directory in [
        paths.root / "concepts",
        paths.root / "profile",
        paths.root / "subjects",
        paths.root / "rubrics",
        paths.root / "errors",
    ]:
        if not directory.is_dir():
            issues.append(_issue("error", "layout:missing_directory", f"Required directory is missing: {directory.relative_to(paths.root)}", directory))
    for file_path in [paths.concepts_path, paths.relations_path, paths.goals_path, paths.error_types_path, paths.facets_path]:
        if not file_path.exists():
            issues.append(_issue("error", "layout:missing_file", f"Required YAML file is missing: {file_path.relative_to(paths.root)}", file_path))


class _ParsedYamlFiles:
    """Each vault YAML file parsed once per doctor run.

    The schema-version check, the unknown-key check and ``load_vault`` read the
    same files. A parse failure is remembered and re-raised so every reader
    reports it exactly as a fresh parse would.
    """

    def __init__(self) -> None:
        self._results: dict[Path, dict[str, Any] | Exception] = {}

    def read(self, path: Path) -> dict[str, Any]:
        if path not in self._results:
            try:
                self._results[path] = read_yaml_data(path)
            except Exception as exc:
                self._results[path] = exc
        result = self._results[path]
        if isinstance(result, Exception):
            raise result
        return result

    def clear(self) -> None:
        self._results.clear()


def _check_schema_versions(paths: VaultPaths, issues: list[HealthIssue], parsed_yaml: _ParsedYamlFiles) -> None:
    for file_path in [paths.concepts_path, paths.relations_path, paths.error_types_path]:
        _check_yaml_schema(file_path, issues, parsed_yaml)
    # The canonical facet registry has a v2 semantic-contract format; legacy
    # v1 registries remain readable during migration.
    _check_yaml_schema(paths.facets_path, issues, parsed_yaml, supported={1, 2})
    # goals.yaml v1 (concept_anchors) still loads via the legacy converter.
    _check_yaml_schema(paths.goals_path, issues, parsed_yaml, supported={1, 2})
    for file_path in sorted((paths.root / "subjects").glob("*/concept-graph.yaml")):
        _check_yaml_schema(file_path, issues, parsed_yaml)
    for folder in ["learning-objects", "practice-items"]:
        for file_path in sorted((paths.root / "subjects").glob(f"*/{folder}/*.yaml")):
            _check_yaml_schema(file_path, issues, parsed_yaml)


def _check_yaml_schema(
    path: Path,
    issues: list[HealthIssue],
    parsed_yaml: _ParsedYamlFiles,
    supported: set[int] = frozenset({1}),
) -> None:
    if not path.exists():
        return
    try:
        data = parsed_yaml.read(path)
    except Exception as exc:
        issues.append(_issue("error", "yaml:invalid", f"{path.name} could not be parsed: {exc}", path))
        return
    schema_version = data.get("schema_version")
    if schema_version not in supported:
        issues.append(
            _issue(
                "error",
                "yaml:unsupported_schema_version",
                f"{path.name} has unsupported schema_version {schema_version!r}",
                path,
            )
        )


def _check_unknown_yaml_keys(paths: VaultPaths, issues: list[HealthIssue], parsed_yaml: _ParsedYamlFiles) -> None:
    yaml_models: list[tuple[Path, type[BaseModel]]] = [
        (paths.concepts_path, ConceptsFile),
        (paths.relations_path, RelationsFile),
        (paths.goals_path, GoalsFile),
        (paths.error_types_path, ErrorTypesFile),
        (paths.facets_path, EvidenceFacetsFile),
    ]
    yaml_models.extend(
        (file_path, ConceptGraph)
        for file_path in sorted((paths.root / "subjects").glob("*/concept-graph.yaml"))
    )
    yaml_models.extend(
        (file_path, LearningObject)
        for file_path in sorted((paths.root / "subjects").glob("*/learning-objects/*.yaml"))
    )
    yaml_models.extend(
        (file_path, PracticeItem)
        for file_path in sorted((paths.root / "subjects").glob("*/practice-items/*.yaml"))
    )
    yaml_models.extend(
        (file_path, DefaultRubric)
        for file_path in sorted((paths.root / "rubrics").glob("*.yaml"))
    )
    for file_path, model in yaml_models:
        _check_unknown_yaml_keys_for_file(file_path, model, issues, parsed_yaml)


def _check_unknown_yaml_keys_for_file(
    path: Path,
    model: type[BaseModel],
    issues: list[HealthIssue],
    parsed_yaml: _ParsedYamlFiles,
) -> None:
    if not path.exists():
        return
    try:
        data = parsed_yaml.read(path)
    except Exception:
        return
    if isinstance(data, dict):
        _check_unknown_mapping_keys(data, model, issues, path=path, location=path.name)


def _check_unknown_mapping_keys(
    data: dict[str, Any],
    model: type[BaseModel],
    issues: list[HealthIssue],
    *,
    path: Path,
    location: str,
) -> None:
    known = set(model.model_fields)
    for key, value in data.items():
        if key not in known:
            match = get_close_matches(str(key), known, n=1, cutoff=0.82)
            if match:
                issues.append(
                    _issue(
                        "warning",
                        "yaml:unknown_key_typo",
                        f"{location} has unknown key {key!r}; did you mean {match[0]!r}?",
                        path,
                    )
                )
            continue
        annotation = model.model_fields[key].annotation
        for child_location, child_model, child_data in _iter_model_children(value, annotation, f"{location}.{key}"):
            _check_unknown_mapping_keys(child_data, child_model, issues, path=path, location=child_location)


def _iter_model_children(
    value: Any,
    annotation: Any,
    location: str,
) -> list[tuple[str, type[BaseModel], dict[str, Any]]]:
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in {UnionType, Union}:
        children: list[tuple[str, type[BaseModel], dict[str, Any]]] = []
        for arg in args:
            children.extend(_iter_model_children(value, arg, location))
        return children
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return [(location, annotation, value)] if isinstance(value, dict) else []
    if origin in {list, tuple} and args:
        child_model = _model_from_annotation(args[0])
        if child_model is None or not isinstance(value, list):
            return []
        return [
            (f"{location}[{index}]", child_model, item)
            for index, item in enumerate(value)
            if isinstance(item, dict)
        ]
    if origin is dict and len(args) == 2:
        child_model = _model_from_annotation(args[1])
        if child_model is None or not isinstance(value, dict):
            return []
        return [
            (f"{location}.{key}", child_model, item)
            for key, item in value.items()
            if isinstance(item, dict)
        ]
    return []


def _model_from_annotation(annotation: Any) -> type[BaseModel] | None:
    origin = get_origin(annotation)
    if origin in {UnionType, Union}:
        for arg in get_args(annotation):
            model = _model_from_annotation(arg)
            if model is not None:
                return model
        return None
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    return None


# SQLite's automatic checkpoint keeps a healthy -wal near 4 MiB (1000 pages).
# A much larger one means a reader has held a snapshot open across many
# checkpoints, or a large write has not been checkpointed yet.
WAL_SIZE_WARNING_BYTES = 64 * 1024 * 1024


def _check_storage(paths: VaultPaths, issues: list[HealthIssue]) -> DatabaseStorage | None:
    """Warn about a SQLite without the WAL-reset fix, filesystems WAL cannot
    share memory on, and an oversized WAL."""

    if not paths.sqlite_path.exists():
        _check_wal_runtime(paths, None, issues)
        return None
    storage = inspect_database_storage(paths.sqlite_path)
    _check_wal_runtime(paths, storage, issues)
    if storage.mount is not None and storage.mount.network_or_fuse:
        issues.append(
            _issue(
                "warning",
                "storage:network_filesystem",
                (
                    f"The state database is on a {storage.mount.filesystem_type} mount "
                    f"({storage.mount.mount_point}). SQLite WAL needs a local filesystem "
                    "with shared memory; move the vault to a local disk."
                ),
                paths.sqlite_path,
                details=storage.as_dict(),
            )
        )
    if storage.wal_bytes > WAL_SIZE_WARNING_BYTES:
        issues.append(
            _issue(
                "warning",
                "sqlite:wal_large",
                (
                    f"The write-ahead log is {storage.wal_bytes} bytes. A long-lived reader "
                    "may be holding back checkpoints; close other LearnLoop windows and "
                    "run doctor --fix-state to checkpoint it."
                ),
                paths.sqlite_path,
                details=storage.as_dict(),
            )
        )
    return storage


def _check_wal_runtime(
    paths: VaultPaths,
    storage: DatabaseStorage | None,
    issues: list[HealthIssue],
) -> None:
    reason = wal_unavailable_reason()
    if reason is None:
        return
    linked = ".".join(str(part) for part in linked_sqlite_version())
    if storage is not None and storage.journal_mode == "wal":
        consequence = (
            "The database is already in WAL mode, so it is exposed to the bug whenever "
            "two connections write or checkpoint at once; switch interpreters before "
            "running the desktop app and the CLI together."
        )
    else:
        consequence = "The database stays in its rollback journal until the runtime is fixed."
    issues.append(
        _issue(
            "warning",
            "sqlite:wal_unavailable",
            f"WAL journal mode is not enabled: {reason}. {consequence}",
            paths.sqlite_path,
            details={
                "linked_sqlite_version": linked,
                "fixed_versions": WAL_RESET_FIXED_VERSIONS_TEXT,
                "advisory": WAL_RESET_ADVISORY_URL,
                "journal_mode": storage.journal_mode if storage is not None else None,
            },
        )
    )


def _check_sqlite(paths: VaultPaths, issues: list[HealthIssue]) -> bool:
    if not paths.sqlite_path.exists():
        issues.append(_issue("error", "sqlite:missing", "SQLite state database is missing", paths.sqlite_path))
        return False
    expected = {migration.version for migration in discover_migrations()}
    try:
        applied = applied_versions(paths.sqlite_path)
    except sqlite3.Error as exc:
        issues.append(
            _issue(
                "error",
                "sqlite:unreadable",
                f"SQLite state database could not be read: {exc}",
                paths.sqlite_path,
            )
        )
        return False
    missing = sorted(expected - applied)
    if missing:
        issues.append(
            _issue(
                "error",
                "sqlite:migrations_missing",
                f"SQLite is missing migration versions: {', '.join(str(version) for version in missing)}",
                paths.sqlite_path,
            )
        )
    return True


def _database_tables(repository: Repository) -> set[str]:
    with repository.connection() as connection:
        return {
            str(row["name"])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }


_DEPRECATED_STATE_TABLES = (
    "source_locator_schemes",
)


def _check_deprecated_tables(
    repository: Repository,
    database_tables: set[str],
    issues: list[HealthIssue],
) -> dict[str, int]:
    """Report read-only telemetry before deprecated state is detached.

    The abandonment hypothesis is only safe while these tables are empty.  A
    non-zero count is therefore a stop-and-escalate warning, not permission to
    delete or migrate the rows.
    """

    counts: dict[str, int] = {}
    try:
        with repository.connection() as connection:
            for table in _DEPRECATED_STATE_TABLES:
                if table not in database_tables:
                    continue
                row = connection.execute(
                    f'SELECT COUNT(*) AS row_count FROM "{table}"'
                ).fetchone()
                count = int(row["row_count"] if row is not None else 0)
                counts[table] = count
                if count:
                    issues.append(
                        _issue(
                            "warning",
                            "sqlite:deprecated_table_not_empty",
                            f"Deprecated table {table} contains {count} row(s); "
                            "stop deprecation work and escalate before detaching any code or schema.",
                            repository.sqlite_path,
                            entity_id=table,
                            details={
                                "table": table,
                                "row_count": count,
                                "action": "stop_and_escalate",
                            },
                        )
                    )
    except sqlite3.Error as exc:
        issues.append(
            _issue(
                "error",
                "sqlite:deprecated_table_check_failed",
                f"Deprecated-table row counts could not be read: {exc}",
                repository.sqlite_path,
            )
        )
    return counts


def _has_tables(available: set[str], *required: str) -> bool:
    return set(required).issubset(available)


def _recover_apply_intents(
    paths: VaultPaths,
    repository: Repository | None,
    database_tables: set[str],
    issues: list[HealthIssue],
    *,
    fix_state: bool,
) -> None:
    """Complete any write-ahead apply intent left mid-flight (§10.2 recovery), and report conflicted ones.

    A pending intent means a proposal acceptance crashed between the durable DB
    commit and the applied mark (the sidecar also recovers it at its next bind,
    K3.5). Under ``--fix-state`` it is completed idempotently while holding the
    vault mutation lock; otherwise it is reported so a plain ``doctor`` run
    never silently mutates the vault. A conflicted intent (its files changed
    after it was written, so recovery kept the newer files) is always reported
    as an error: accepts refuse until the owner settles it from Maintain.
    """

    if repository is None or "apply_intents" not in database_tables:
        return
    from learnloop.content.proposals.apply_protocol import recover_apply_intents
    from learnloop.ops.vault_lock import vault_mutation_lock

    pending = repository.pending_apply_intents()
    if pending and not fix_state:
        issues.append(
            _issue(
                "warning",
                "apply_intents:pending",
                f"{len(pending)} proposal apply intent(s) left mid-flight; run doctor --fix-state to recover "
                "(the app also recovers them when it opens the vault)",
                paths.sqlite_path,
            )
        )
    elif pending:
        try:
            with vault_mutation_lock(paths.root, purpose="doctor_recover_apply"):
                recovered = recover_apply_intents(paths.root, repository)
        except Exception as exc:  # pragma: no cover - defensive
            issues.append(
                _issue("error", "apply_intents:recovery_failed", f"Apply-intent recovery failed: {exc}", paths.sqlite_path)
            )
            return
        if recovered:
            issues.append(
                _issue(
                    "warning",
                    "apply_intents:recovered",
                    f"Recovered {len(recovered)} mid-flight proposal apply intent(s)",
                    paths.sqlite_path,
                )
            )
    for intent in repository.outstanding_apply_intents():
        if intent["status"] != "conflicted":
            continue
        changed = ", ".join(conflict["rel_path"] for conflict in intent.get("conflicts") or []) or "its files"
        issues.append(
            _issue(
                "error",
                "apply_intents:conflicted",
                f"Proposal apply intent {intent['id']} (proposal {intent['proposed_patch_id']}) stopped because "
                f"{changed} changed after it was written; the newer files were kept and nothing was written. "
                "Accepts and undos are refused until it is settled: in the app, Maintain > Keep the files as they "
                "are.",
                paths.sqlite_path,
                entity_id=intent["id"],
                details={"proposed_patch_id": intent["proposed_patch_id"], "conflicts": intent.get("conflicts") or []},
            )
        )


def _recover_facet_identity_actions(
    paths: VaultPaths,
    repository: Repository | None,
    database_tables: set[str],
    issues: list[HealthIssue],
    *,
    fix_state: bool,
) -> None:
    """Finish a facet merge, undo or Library save left mid-flight (facet identity, review F4).

    A row left ``applying`` or ``undoing``, or a Library save's intent left
    ``applying`` (Codex re-review 2, F7), is reconciled against facets.yaml
    under ``--fix-state`` (holding the vault mutation lock); a plain run only
    reports it.
    """

    if repository is None or "facet_identity_actions" not in database_tables:
        return
    pending = interrupted_actions(repository)
    saves = interrupted_registry_saves(repository)
    if not pending and not saves:
        return
    if not fix_state:
        left = [f"{len(pending)} facet merge/undo action(s)"] if pending else []
        if saves:
            left.append(f"{len(saves)} Library save(s)")
        issues.append(
            _issue(
                "warning",
                "facet_identity:interrupted",
                f"{' and '.join(left)} left mid-flight; run doctor --fix-state to finish them",
                paths.sqlite_path,
            )
        )
        return
    try:
        recovered = recover_interrupted_actions(paths.root, repository)
    except Exception as exc:  # pragma: no cover - defensive
        issues.append(
            _issue("error", "facet_identity:recovery_failed", f"Facet-identity recovery failed: {exc}",
                   paths.sqlite_path)
        )
        return
    for row in recovered:
        if row.get("problem"):
            issues.append(_issue("error", "facet_identity:needs_repair", str(row["problem"]), paths.facets_path))
    finished = [row for row in recovered if not row.get("problem")]
    if finished:
        issues.append(
            _issue(
                "warning",
                "facet_identity:recovered",
                "Finished " + ", ".join(
                    ("Library save " if row.get("kind") == "library_save" else "")
                    + f"{row['id']} ({row['from']} -> {row['to']}"
                    + (f"; refused by the meaning-authority check: {row['refused']}" if row.get("refused") else "")
                    + (f"; {len(row['withdrawn'])} owner verdict(s) withdrawn" if row.get("withdrawn") else "")
                    + ("; the reword waits for your confirm again" if row.get("to") == "proposed" else "")
                    + ")"
                    for row in finished
                ),
                paths.sqlite_path,
            )
        )


def _from_loader_issue(issue: DoctorIssue) -> HealthIssue:
    warning_codes = {
        "learning_object:folder_subject_mismatch",
        "rubric:unaligned_error_type",
    }
    severity: Severity = "warning" if issue.code in warning_codes else "error"
    return _issue(severity, issue.code, issue.message, issue.path)


def _check_references(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    concept_ids = set(vault.concepts)
    subject_ids = set(vault.subjects)
    learning_object_ids = set(vault.learning_objects)

    for goal in vault.goals:
        for concept_id in goal.facet_scope.concepts:
            if concept_id not in concept_ids:
                issues.append(_issue("error", "goal:missing_concept", f"{goal.id} references missing concept {concept_id}", entity_id=goal.id))
    for edge in vault.edges:
        if edge.source not in concept_ids:
            issues.append(_issue("error", "concept_edge:missing_source", f"{edge.id} references missing source concept {edge.source}", entity_id=edge.id))
        if edge.target not in concept_ids:
            issues.append(_issue("error", "concept_edge:missing_target", f"{edge.id} references missing target concept {edge.target}", entity_id=edge.id))
    for error_type in vault.error_types.values():
        for concept_id in error_type.related_concepts:
            if concept_id not in concept_ids:
                issues.append(_issue("warning", "error_type:missing_related_concept", f"{error_type.id} references missing related concept {concept_id}", entity_id=error_type.id))
    for item in vault.practice_items.values():
        for subject_id in vault.subjects_for_item(item):
            if subject_id not in subject_ids:
                issues.append(_issue("error", "practice_item:missing_subject", f"{item.id} references missing subject {subject_id}", entity_id=item.id))
        rubric = vault.rubric_for_item(item)
        if rubric is None:
            issues.append(_issue("warning", "practice_item:missing_rubric", f"{item.id} has no resolved grading rubric", entity_id=item.id))
    for note in vault.notes.values():
        for subject_id in note.subjects:
            if subject_id not in subject_ids:
                issues.append(_issue("error", "note:missing_subject", f"{note.id} references missing subject {subject_id}", entity_id=note.id))
        for learning_object_id in note.related_los:
            if learning_object_id not in learning_object_ids:
                issues.append(_issue("warning", "note:missing_learning_object", f"{note.id} references missing Learning Object {learning_object_id}", entity_id=note.id))
        for concept_id in note.related_concepts:
            if concept_id not in concept_ids:
                issues.append(_issue("warning", "note:missing_concept", f"{note.id} references missing concept {concept_id}", entity_id=note.id))


def _check_source_sets(
    vault: LoadedVault,
    repository: Repository | None,
    database_tables: set[str],
    issues: list[HealthIssue],
) -> None:
    """Validate source-set membership (spec_source_ingestion_v2 §4.3).

    Unknown roles are open strings → warnings; missing pins are errors;
    subject/source/revision/unit references must resolve. Membership owns
    role/scope/priority — the source note carries only hints."""

    from learnloop.content.sources.role_authority import KNOWN_ROLES

    subject_ids = set(vault.subjects)
    db_available = repository is not None and _has_tables(
        database_tables,
        "source_artifacts",
        "source_revisions",
    )
    for source_set in vault.source_sets:
        if source_set.subject_id not in subject_ids:
            issues.append(
                _issue("error", "source_set:missing_subject", f"{source_set.id} references missing subject {source_set.subject_id}", entity_id=source_set.id)
            )
        for member in source_set.members:
            if not (member.revision_id or "").strip():
                issues.append(
                    _issue("error", "source_set:missing_pin", f"{source_set.id} member {member.source_id} has no pinned revision_id", entity_id=source_set.id)
                )
            if member.default_role not in KNOWN_ROLES:
                issues.append(
                    _issue("warning", "source_set:unknown_role", f"{source_set.id} member {member.source_id} has unknown role '{member.default_role}' (fails closed for authority until confirmed)", entity_id=source_set.id)
                )
            if db_available:
                if member.source_id and repository.get_source_artifact(member.source_id) is None:
                    issues.append(
                        _issue("error", "source_set:missing_source", f"{source_set.id} references source {member.source_id} not in the library", entity_id=source_set.id)
                    )
                elif member.revision_id and repository.get_source_revision(member.revision_id) is None:
                    issues.append(
                        _issue("warning", "source_set:missing_revision", f"{source_set.id} pins revision {member.revision_id} not in the library", entity_id=source_set.id)
                    )
            for scope in member.scope:
                if scope.role_override is not None and scope.role_override not in KNOWN_ROLES:
                    issues.append(
                        _issue("warning", "source_set:unknown_role_override", f"{source_set.id} unit {scope.unit_id} has unknown role_override '{scope.role_override}'", entity_id=source_set.id)
                    )


def _check_sql_state(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    if not repository.sqlite_path.exists():
        return
    practice_item_states = repository.practice_item_states()
    mastery_states = repository.mastery_states()
    for item_id in vault.practice_items:
        if item_id not in practice_item_states:
            issues.append(_issue("error", "sql:missing_practice_item_state", f"Missing practice_item_state for {item_id}", entity_id=item_id))
    for item_id, state in practice_item_states.items():
        if item_id not in vault.practice_items and state.active:
            issues.append(_issue("warning", "sql:state_for_missing_practice_item", f"Active SQL state exists for missing Practice Item {item_id}", entity_id=item_id))
    for learning_object_id in vault.learning_objects:
        if learning_object_id not in mastery_states:
            issues.append(_issue("error", "sql:missing_learning_object_mastery", f"Missing learning_object_mastery for {learning_object_id}", entity_id=learning_object_id))
    for learning_object_id in mastery_states:
        if learning_object_id not in vault.learning_objects:
            issues.append(_issue("warning", "sql:mastery_for_missing_learning_object", f"SQL mastery exists for missing Learning Object {learning_object_id}", entity_id=learning_object_id))
    known_error_types = set(vault.error_types)
    rubric_signature_ids = {
        fatal_error.id
        for item in vault.practice_items.values()
        for fatal_error in (
            vault.rubric_for_item(item).fatal_errors
            if vault.rubric_for_item(item) is not None
            else ()
        )
    }
    for error in repository.active_error_events():
        canonical = map_legacy_error_type(error.error_type)
        if (
            error.error_type not in known_error_types
            and canonical not in known_error_types
            and error.error_type not in rubric_signature_ids
        ):
            issues.append(
                _issue(
                    "warning",
                    "errors:unaligned_error_type",
                    (
                        f"Active error event {error.id} uses unknown error_type "
                        f"{error.error_type}; it resolves to no registered causal "
                        "mechanism or rubric detector signature"
                    ),
                    entity_id=error.id,
                )
            )


def _check_derived_state_rebuild_marker(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    if not repository.sqlite_path.exists():
        return
    if not repository.learning_object_ids_with_attempts():
        return
    marker = repository.latest_derived_state_rebuild()
    expected_version = vault.config.algorithms.algorithm_version
    if marker is not None and marker.get("algorithm_version") == expected_version:
        return
    if marker is None:
        message = f"Derived state has not been rebuilt for algorithm_version {expected_version}"
    else:
        message = (
            "Derived state was last rebuilt for algorithm_version "
            f"{marker.get('algorithm_version')}; run rebuild-derived-state for {expected_version}"
        )
    issues.append(
        _issue(
            "warning",
            "sql:derived_state_rebuild_stale",
            message,
            repository.sqlite_path,
        )
    )


def _check_facet_belief_attempts(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    """The facet-belief successor's switch, attempt by attempt: the attempts derived under the other setting.

    The last whole-vault rebuild's record says how every attempt was derived only until the switch moves: one
    turned off and on again agrees with that record while the answers given in between were derived without the
    fixes (no uncertainty update, the predecessor's belief readings), so the next answer resumes from a stale
    posterior. Each attempt's payload says whether it was derived with them; a rebuild rewrites every payload."""

    version = vault.config.algorithms.algorithm_version
    if version not in FACET_BELIEF_CORRECTION_VERSIONS:
        return
    wanted = facet_belief_corrections_on(vault.config)
    tags = sorted(FACET_BELIEF_CORRECTION_VERSIONS)
    with repository.connection() as connection:
        (other,) = connection.execute(
            f"SELECT COUNT(*) FROM attempt_debug_payloads WHERE algorithm_version IN ({', '.join('?' for _ in tags)}) "
            "AND (COALESCE(json_extract(payload_json, ?), 0) != 0) != ?",
            (*tags, f"$.{DERIVED_WITH_BELIEF_FIXES_KEY}", int(wanted)),
        ).fetchone()
    if not other:
        return
    applied = "without" if wanted else "with"
    wanted_text = "with" if wanted else "without"
    issues.append(
        _issue(
            "warning",
            "sql:projection_switches_stale",
            (
                f"{other} attempt(s) were derived {applied} the facet-belief fixes, and the config now says "
                f"{wanted_text} them ([facet_diagnostic] canonical_belief_fixes at {version}); the facet uncertainty "
                "and later attempts' readings of facet belief follow them until rebuild-derived-state re-derives them"
            ),
            repository.sqlite_path,
            details={"attempts_derived_otherwise": other, "config": {DERIVED_WITH_BELIEF_FIXES_KEY: wanted}},
        )
    )


def _check_projection_switches(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    """Router objective RO1 (spec §5.5): persisted due dates were derived under a switch the config no longer says.

    A switch change on the schedule is a projection change: live reviews follow the config at once, but the
    stored due dates of every other item keep the setting of the last whole-vault rebuild, whose receipt
    records it. A vault whose rebuilds predate the record (or that never had one) is not compared."""

    if not repository.sqlite_path.exists() or not repository.learning_object_ids_with_attempts():
        return

    marker = repository.latest_whole_vault_rebuild()
    recorded = (marker or {}).get("projection_switches")
    if not isinstance(recorded, dict):
        _check_facet_belief_attempts(vault, repository, issues)
        return
    configured = projection_switches(vault.config)
    # The facet-belief successor's switch (mvp-0.59): recorded only by rebuilds at its tag, compared only there.
    if (
        FACET_BELIEF_FIXES_SNAPSHOT_KEY in recorded
        and FACET_BELIEF_FIXES_SNAPSHOT_KEY in configured
        and bool(recorded[FACET_BELIEF_FIXES_SNAPSHOT_KEY]) != configured[FACET_BELIEF_FIXES_SNAPSHOT_KEY]
    ):
        applied = "with" if recorded[FACET_BELIEF_FIXES_SNAPSHOT_KEY] else "without"
        wanted = "with" if configured[FACET_BELIEF_FIXES_SNAPSHOT_KEY] else "without"
        issues.append(
            _issue(
                "warning",
                "sql:projection_switches_stale",
                (
                    f"Stored facet uncertainty and attempt readings of facet belief were last derived {applied} "
                    f"the facet-belief fixes, and the config now says {wanted} them ([facet_diagnostic] "
                    f"canonical_belief_fixes at {vault.config.algorithms.algorithm_version}); run "
                    "rebuild-derived-state to re-derive them"
                ),
                repository.sqlite_path,
                details={"recorded": dict(recorded), "config": configured},
            )
        )
    else:
        _check_facet_belief_attempts(vault, repository, issues)
    if INTERVAL_FACTOR_SNAPSHOT_KEY not in recorded:
        return
    current = configured[INTERVAL_FACTOR_SNAPSHOT_KEY]
    if bool(recorded[INTERVAL_FACTOR_SNAPSHOT_KEY]) == current:
        return
    applied = "without" if recorded[INTERVAL_FACTOR_SNAPSHOT_KEY] else "with"
    wanted = "without" if current else "with"
    issues.append(
        _issue(
            "warning",
            "sql:projection_switches_stale",
            (
                f"Stored due dates were last derived {applied} the surprise interval factor, and the config now "
                f"says {wanted} it ([scheduler.surprise] remove_interval_factor at {vault.config.algorithms.algorithm_version}); "
                "run rebuild-derived-state to re-derive them"
            ),
            repository.sqlite_path,
            details={"recorded": dict(recorded), "config": projection_switches(vault.config)},
        )
    )


def _check_invalid_proposals(repository: Repository, issues: list[HealthIssue]) -> None:
    if not repository.sqlite_path.exists():
        return
    for item in repository.pending_invalid_proposal_items():
        issues.append(
            _issue(
                "warning",
                "proposal:invalid_pending_item",
                f"Pending proposal item {item['id']} is invalid",
                entity_id=item["id"],
            )
        )


def _check_difficulty_calibration(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    """Surface items whose IRT difficulty ``b`` looks miscalibrated (spec §7.4)."""

    if not repository.sqlite_path.exists():
        return
    for flag in difficulty_miscalibration_flags(vault, repository):
        issues.append(
            _issue("warning", "difficulty:miscalibrated", flag.message, entity_id=flag.practice_item_id)
        )


def _check_bad_item_suspicion(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    if not repository.sqlite_path.exists():
        return
    threshold = vault.config.recall_coverage.bad_item_suspicion_review_threshold
    min_evidence = vault.config.recall_coverage.bad_item_min_evidence
    for item_id in vault.practice_items:
        state = repository.practice_item_quality_state(item_id)
        if state is None:
            continue
        if state.evidence_count < min_evidence or state.bad_item_suspicion < threshold:
            continue
        issues.append(
            _issue(
                "warning",
                "practice_item:bad_item_suspicion",
                (
                    f"{item_id} may need author review: bad_item_suspicion="
                    f"{state.bad_item_suspicion:.2f} over {state.evidence_count} attempts"
                ),
                entity_id=item_id,
            )
        )


def _check_criterion_facet_maps(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    for item in vault.practice_items.values():
        rubric = vault.rubric_for_item(item)
        if rubric is None or not rubric.criteria:
            continue
        criteria = {criterion.id for criterion in rubric.criteria}
        facets = set(item.evidence_facets)
        mapped_facets: set[str] = set()
        for criterion_id, raw_map in item.criterion_facet_weights.items():
            if criterion_id not in criteria:
                issues.append(
                    _issue(
                        "error",
                        "practice_item:criterion_facet_map:blocking",
                        f"{item.id} maps unknown rubric criterion {criterion_id!r}",
                        entity_id=item.id,
                    )
                )
                continue
            weights = {facet: float(weight) for facet, weight in raw_map.items()}
            for facet in sorted(set(weights) - facets):
                issues.append(
                    _issue(
                        "error",
                        "practice_item:criterion_facet_map:blocking",
                        f"{item.id} criterion {criterion_id!r} maps unknown evidence facet {facet!r}",
                        entity_id=item.id,
                    )
                )
            valid_weights = [max(0.0, weight) for facet, weight in weights.items() if facet in facets]
            mapped_facets.update(facet for facet, weight in weights.items() if facet in facets and weight > 0)
            total = sum(valid_weights)
            if total <= 0:
                issues.append(
                    _issue(
                        "warning",
                        "practice_item:criterion_facet_map:needs_author_review",
                        f"{item.id} criterion {criterion_id!r} has no positive facet weight",
                        entity_id=item.id,
                    )
                )
            elif abs(total - 1.0) > 1e-6:
                normalized = {
                    facet: max(0.0, weight) / total
                    for facet, weight in sorted(weights.items())
                    if facet in facets and max(0.0, weight) > 0
                }
                issues.append(
                    _issue(
                        "warning",
                        "practice_item:criterion_facet_map:auto_normalizable",
                        f"{item.id} criterion {criterion_id!r} facet weights sum to {total:.3g}; normalize to 1.0",
                        entity_id=item.id,
                        details={
                            "practice_item_id": item.id,
                            "criterion_id": criterion_id,
                            "current_sum": total,
                            "proposed_criterion_facet_weights": {criterion_id: normalized},
                        },
                    )
                )
        # Criteria with authored targets need no weights map: compile_criterion_targets
        # uses authored targets verbatim and never consults criterion_facet_weights.
        targeted = {criterion.id for criterion in rubric.criteria if criterion.targets}
        if item.criterion_facet_weights or item.provenance.origin in {"codex_proposal", "canonical_extract"}:
            for criterion_id in sorted(criteria - set(item.criterion_facet_weights) - targeted):
                issues.append(
                    _issue(
                        "warning",
                        "practice_item:criterion_facet_map:needs_author_review",
                        f"{item.id} rubric criterion {criterion_id!r} has no criterion_facet_weights entry",
                        entity_id=item.id,
                    )
                )
        if item.criterion_facet_weights:
            for facet in sorted(facets - mapped_facets):
                issues.append(
                    _issue(
                        "warning",
                        "practice_item:criterion_facet_map:needs_author_review",
                        f"{item.id} evidence facet {facet!r} has no criterion path and will use whole-item fallback",
                        entity_id=item.id,
                    )
                )


def _check_mvp07_canonical_state(vault: LoadedVault, repository: Repository, issues: list[HealthIssue]) -> None:
    """Guard against mixed/inconsistent keying on an mvp-0.7 vault (KM §15).

    Canonical belief rows keyed on a facet that (after alias + merge resolution)
    is not registered signal a mixed or corrupted state: an error.
    """

    known = set(vault.evidence_facets)
    if not known:
        return
    try:
        merge_map = repository.facet_merge_map()
        states = repository.canonical_facet_recall_states()
    except Exception:
        return
    for state in states:
        resolved = repository.resolve_facet_merge(vault.canonical_facet_id(state.facet_id), merge_map)
        if resolved not in known:
            issues.append(
                _issue(
                    "error",
                    "facet_recall_state:unregistered_canonical_facet",
                    (
                        f"canonical belief row keys facet {state.facet_id!r} "
                        f"(resolves to {resolved!r}) which is not registered"
                    ),
                    entity_id=state.facet_id,
                    details={"facet_id": state.facet_id, "resolved_facet_id": resolved},
                )
            )


def _check_registered_facets(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    known = set(vault.evidence_facets)

    # Once any item declares evidence_facets, an empty registry is a real gap
    # (knowledge-model §3.2).
    if not known:
        facet_bearing = [item for item in vault.practice_items.values() if item.evidence_facets]
        if facet_bearing:
            issues.append(
                _issue(
                    "error",
                    "evidence_facet:empty_registry",
                    (
                        f"{len(facet_bearing)} practice item(s) declare evidence facets but "
                        "facets.yaml has no registry entries"
                    ),
                    entity_id=facet_bearing[0].id,
                    details={"facet_bearing_item_ids": sorted(item.id for item in facet_bearing)},
                )
            )
        return

    for item in vault.practice_items.values():
        for facet in item.evidence_facets:
            if facet not in known:
                issues.append(
                    _issue(
                        "error",
                        "evidence_facet:unregistered",
                        f"{item.id} uses evidence facet {facet!r} that is not registered in facets.yaml",
                        entity_id=item.id,
                        details={
                            "practice_item_id": item.id,
                            "facet_id": facet,
                            "suggested_facets_yaml_entry": {
                                "id": facet,
                                "title": facet.replace("_", " ").replace("-", " ").title(),
                                "aliases": [],
                                "description": None,
                                "tags": [],
                            },
                        },
                    )
                )


def _check_facet_contract_completeness(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    """Facet semantic-contract completeness (knowledge-model §3.2).

    Every registered facet must carry ``claim`` and ``kind``.
    """

    if not vault.evidence_facets:
        return
    for facet in vault.evidence_facets.values():
        missing = [field for field in ("claim", "kind") if not getattr(facet, field)]
        if missing:
            issues.append(
                _issue(
                    "error",
                    "evidence_facet:incomplete_contract",
                    f"facet {facet.id!r} is missing required contract field(s): {', '.join(missing)}",
                    entity_id=facet.id,
                    details={"facet_id": facet.id, "missing": missing},
                )
            )


def _check_blueprints_and_criteria(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    """Validate LO blueprints and rubric criterion targets (§5.1/§7.2).

    - blueprint recipe ids are unique within an LO;
    - blueprint/recipe facets are registered;
    - recipe/criterion capabilities are in the closed vocabulary;
    - criterion depends_on forms a DAG (a cycle is rejected).
    """

    from learnloop.learner.capability_mapping import is_valid_capability
    from learnloop.vault.models import learning_object_facet_union, recipe_components

    known = set(vault.evidence_facets)

    for lo in vault.learning_objects.values():
        if not lo.blueprints:
            continue
        recipe_ids: set[str] = set()
        for blueprint in lo.blueprints:
            for recipe in blueprint.recipes:
                if recipe.id in recipe_ids:
                    issues.append(
                        _issue(
                            "error",
                            "blueprint:duplicate_recipe_id",
                            f"{lo.id} declares recipe id {recipe.id!r} more than once",
                            entity_id=lo.id,
                        )
                    )
                recipe_ids.add(recipe.id)
                for component in recipe_components(recipe):
                    if not is_valid_capability(component.capability):
                        issues.append(
                            _issue(
                                "error",
                                "blueprint:invalid_capability",
                                (
                                    f"{lo.id} recipe {recipe.id!r} uses capability "
                                    f"{component.capability!r} outside the closed vocabulary"
                                ),
                                entity_id=lo.id,
                            )
                        )
        if known:
            for facet in learning_object_facet_union(lo):
                if facet not in known:
                    issues.append(
                        _issue(
                            "error",
                            "blueprint:unregistered_facet",
                            f"{lo.id} blueprint references unregistered facet {facet!r}",
                            entity_id=lo.id,
                            details={"learning_object_id": lo.id, "facet_id": facet},
                        )
                    )

    _check_criterion_target_dags(vault, issues)
    _check_instrument_contracts(vault, issues)


def _check_instrument_contracts(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    """Meas §3.A2-§3.A5 contracts, checked on the VAULT (plan item 6.4).

    Everything here is also enforced at authoring time by the §3.0 persona gate
    and the A4 pair gate — but those run on generated proposals, and a
    hand-edited YAML item never passes through either. The doctor is where a
    vault says whether its own content is coherent, so the same rules are asserted
    here against what actually shipped.

    Every check keys on a field only an A2-A5 item carries, so a vault authored
    before plan item 6.4 produces byte-identical doctor output.
    """

    from learnloop.learner.capability_mapping import is_valid_capability
    from learnloop.content.authoring.persona_gate import declares_error_count

    known = set(vault.evidence_facets)
    normalize = _instrument_normalizer()

    for item in vault.practice_items.values():
        # -- A4 contrast pairs: the binding must be resolvable and symmetric ----
        if item.contrast_of or item.differing_component is not None:
            counterpart = vault.practice_items.get(str(item.contrast_of or ""))
            if counterpart is None:
                issues.append(
                    _issue(
                        "error",
                        "contrast_pair:unresolved_counterpart",
                        f"{item.id} declares contrast_of {item.contrast_of!r}, which is not a practice item",
                        entity_id=item.id,
                    )
                )
            elif counterpart.contrast_of != item.id:
                # A one-directional pair is one item with a reference, and the
                # §3.0 joint rule ("fail exactly one member") cannot be asked of it.
                issues.append(
                    _issue(
                        "error",
                        "contrast_pair:asymmetric_binding",
                        f"{item.id} names {counterpart.id} as its pair, but {counterpart.id} does not name it back",
                        entity_id=item.id,
                    )
                )
            if item.differing_component is None:
                issues.append(
                    _issue(
                        "error",
                        "contrast_pair:missing_differing_component",
                        f"{item.id} is a contrast pair member with no differing_component; "
                        "the manipulation would have to be inferred from two prompts",
                        entity_id=item.id,
                    )
                )
            elif not is_valid_capability(item.differing_component.capability):
                issues.append(
                    _issue(
                        "error",
                        "contrast_pair:invalid_capability",
                        f"{item.id} differing_component uses capability "
                        f"{item.differing_component.capability!r} outside the closed vocabulary",
                        entity_id=item.id,
                    )
                )
            if (
                item.differing_component is not None
                and known
                and item.differing_component.facet not in known
            ):
                issues.append(
                    _issue(
                        "error",
                        "contrast_pair:unregistered_facet",
                        f"{item.id} differing_component names unregistered facet "
                        f"{item.differing_component.facet!r}",
                        entity_id=item.id,
                    )
                )

        # -- Servability: an authored instrument the surface cannot render ----
        # Keyed off whatever `unservable_reason` still answers, never off an
        # instrument class: the error-hunt and laddered-stem arms retired when
        # their renderer landed, so this warning is dormant and fires again only
        # if a future class ships ahead of its surface. That is when it matters —
        # without it the refusal is SILENT: the item exists, passes every gate,
        # and simply never appears, while `instrument-audit` reports
        # `0 attempt(s)` forever without saying why. A queue filter nobody can
        # see is indistinguishable from a bug.
        unservable = unservable_reason(item)
        if unservable is not None:
            issues.append(
                _issue(
                    "warning",
                    f"instrument_serving:{unservable}",
                    f"{item.id} is authored but not schedulable: "
                    f"{UNSERVABLE_REMEDIES[unservable]}",
                    entity_id=item.id,
                )
            )

        # -- A3 error hunts: registry-planted, repair-required, count-silent ----
        if item.error_hunt is not None:
            if declares_error_count(item.prompt):
                issues.append(
                    _issue(
                        "error",
                        "error_hunt:declares_error_count",
                        f"{item.id} states how many errors there are; that is a scavenger hunt, "
                        "not a repair task",
                        entity_id=item.id,
                    )
                )
            for plant in item.error_hunt.planted_errors:
                if not str(plant.required_repair or "").strip():
                    issues.append(
                        _issue(
                            "error",
                            "error_hunt:no_required_repair",
                            f"{item.id} plant {plant.id!r} requires no repair; flagging is recognition",
                            entity_id=item.id,
                        )
                    )
                if normalize(plant.error_signature) == normalize(plant.required_repair):
                    issues.append(
                        _issue(
                            "error",
                            "error_hunt:plant_matches_repair",
                            f"{item.id} plant {plant.id!r} is identical to its own repair; "
                            "nothing was planted",
                            entity_id=item.id,
                        )
                    )
                if plant.misconception_id is None and plant.facet_id is None:
                    issues.append(
                        _issue(
                            "error",
                            "error_hunt:unsourced_plant",
                            f"{item.id} plant {plant.id!r} names neither a registry belief nor a "
                            "facet; a freehand error is an untyped instrument",
                            entity_id=item.id,
                        )
                    )
                if known and plant.facet_id is not None and plant.facet_id not in known:
                    issues.append(
                        _issue(
                            "error",
                            "error_hunt:unregistered_facet",
                            f"{item.id} plant {plant.id!r} names unregistered facet {plant.facet_id!r}",
                            entity_id=item.id,
                        )
                    )

        # -- A5 discrimination profiles: distinct ids, and not blind ------------
        seen_profiles: set[str] = set()
        expected = normalize(_instrument_expected_text(item))
        for profile in item.discrimination_profiles:
            if profile.id in seen_profiles:
                issues.append(
                    _issue(
                        "error",
                        "discrimination_profile:duplicate_id",
                        f"{item.id} authors two profiles with id {profile.id!r}; a match record "
                        "could not say which one it meant",
                        entity_id=item.id,
                    )
                )
            seen_profiles.add(profile.id)
            if expected and normalize(profile.observable_signature) == expected:
                issues.append(
                    _issue(
                        "error",
                        "discrimination_profile:signature_is_the_answer_key",
                        f"{item.id} profile {profile.id!r} claims a belief whose holder writes the "
                        "answer key; the item is blind to it",
                        entity_id=item.id,
                    )
                )
            if known and profile.facet_id is not None and profile.facet_id not in known:
                issues.append(
                    _issue(
                        "error",
                        "discrimination_profile:unregistered_facet",
                        f"{item.id} profile {profile.id!r} names unregistered facet {profile.facet_id!r}",
                        entity_id=item.id,
                    )
                )

    _check_laddered_stems(vault, issues)


def _check_laddered_stems(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    """Meas §3.A2: a stem's parts must actually span the capability ladder.

    Scoped to items DECLARING ``laddered_stem``: ``shared_stimulus_id`` predates
    the instrument and is set by unrelated authoring paths, so keying on it here
    would emit findings about items that never claimed to be a ladder.

    The one-column case is a warning rather than an error because the vault is
    not wrong — it is just paying four items for roughly one observation, which
    the kinship rule will correctly enforce. That is exactly the failure mode
    that looks like success in an item count, so it has to be said out loud.
    """

    parts: dict[str, list[Any]] = {}
    for item in vault.practice_items.values():
        contract = item.laddered_stem
        if contract is None:
            continue
        parts.setdefault(str(contract.stem_id), []).append(item)
        shared = getattr(item.evidence_fingerprint, "shared_stimulus_id", None)
        if shared and str(shared) != str(contract.stem_id):
            issues.append(
                _issue(
                    "error",
                    "laddered_stem:fingerprint_mismatch",
                    f"{item.id} declares stem {contract.stem_id!r} but fingerprints stimulus "
                    f"{shared!r}; the kinship rule reads the fingerprint",
                    entity_id=item.id,
                )
            )
        if contract.part_index >= contract.part_count:
            issues.append(
                _issue(
                    "warning",
                    "laddered_stem:part_index_out_of_range",
                    f"{item.id} is part {contract.part_index} of a stem declaring "
                    f"{contract.part_count} part(s)",
                    entity_id=item.id,
                )
            )
    for stem_id, members in sorted(parts.items()):
        if len(members) < 2:
            continue
        capabilities = {str(part.capability) for part in members if part.capability}
        if len(capabilities) < 2:
            issues.append(
                _issue(
                    "warning",
                    "laddered_stem:single_column",
                    f"stem {stem_id!r} has {len(members)} parts spanning "
                    f"{len(capabilities)} capability column(s); parts in one column count as "
                    "roughly one observation",
                    entity_id=stem_id,
                )
            )


def _instrument_normalizer():
    from learnloop.diagnosis.diagnostic_gate import normalize_answer

    return normalize_answer


def _instrument_expected_text(item: Any) -> str:
    expected = getattr(item, "expected_answer", None)
    if isinstance(expected, dict):
        return " ".join(str(value) for value in expected.values())
    return str(expected or "")


def _check_required_methods(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    """Method-explicit items (owner rule 2026-10-13).

    Rubric criteria name the fact a step establishes; only an item whose
    target IS a method may require it (``required_method``). The field is the
    one authority (redesign 2026-10-14): doctor checks its structure and never
    decides anything from the prompt's phrasing, nor looks in the prompt for
    the instruction, which is rendered from the field wherever the item is
    shown or sent (round 3). Errors: a source statement with no recorded
    decision (``required_method:undecided``), and a required method naming a
    criterion its rubric lacks (``required_method:unknown_criterion``). Warnings: a
    required method on a target the metadata does not read as a method
    (``required_method:not_a_method_target``), and two ADVISORY flags of the
    conservative heuristic (``judge = heuristic``; no model call, no effect on
    grading): a prompt that may negate the method or leave it optional
    (``required_method:statement_may_disagree``) and a criterion phrased by
    method that is not the item's required method's
    (``criterion:method_phrased``). ``learnloop grading method-phrasing``
    reads every criterion with the Decider or an LLM judge and drafts repair
    proposals; ``learnloop grading required-method`` proposes the owner's
    change to an item's field.
    """

    from learnloop.vault.required_method import method_phrase, method_targets, required_method_problems

    judge = {"judge": "heuristic"}
    for mode, rubric in sorted(vault.default_rubrics.items()):
        for criterion in rubric.criteria:
            phrase = method_phrase(criterion.description)
            if phrase is None:
                continue
            issues.append(_issue(
                "warning", "criterion:method_phrased",
                f"rubric:{mode} criterion {criterion.id!r} is phrased by method ({phrase.text!r}); "
                "name the fact it establishes",
                entity_id=f"rubric:{mode}",
                details={**judge, "criterion_id": criterion.id, "method": phrase.method},
            ))
    for item in sorted(vault.practice_items.values(), key=lambda entry: entry.id):
        if item.status == "retired":
            continue  # never served again; its history keeps the rubric it had
        rubric = vault.rubric_for_item(item)
        own = item.grading_rubric is not None
        for problem in required_method_problems(item, rubric):
            if problem.code == "criterion:method_phrased" and not own:
                continue  # the default rubric's criteria are reported once, above
            issues.append(_issue(
                problem.severity, problem.code, problem.message, entity_id=item.id,
                details={
                    **({"judge": problem.judge} if problem.judge else {}),
                    "criterion_id": problem.criterion_id, "method": problem.method,
                },
            ))
        method = item.required_method
        if method is None:
            continue
        targets = method_targets(
            vault, learning_object_id=item.learning_object_id, facet_ids=item.evidence_facets,
            capability=item.capability,
        )
        if not any(target.matches(method.name) for target in targets):
            issues.append(_issue(
                "warning", "required_method:not_a_method_target",
                f"{item.id} requires {method.name!r}, but its target is not that method by its metadata "
                "(a learning object whose concept is a procedure, or a procedure_contract facet)",
                entity_id=item.id,
                details={"method": method.name, "targets": [target.as_context() for target in targets]},
            ))


def _check_criterion_target_dags(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    from learnloop.learner.capability_mapping import is_valid_capability

    known = set(vault.evidence_facets)
    rubrics: list[tuple[str, Any]] = [
        (f"rubric:{mode}", rubric) for mode, rubric in vault.default_rubrics.items()
    ]
    for item in vault.practice_items.values():
        if item.grading_rubric is not None:
            rubrics.append((item.id, item.grading_rubric))

    for owner_id, rubric in rubrics:
        criterion_ids = {criterion.id for criterion in rubric.criteria}
        graph: dict[str, list[str]] = {}
        for criterion in rubric.criteria:
            graph[criterion.id] = [dep for dep in criterion.depends_on if dep in criterion_ids]
            for dep in criterion.depends_on:
                if dep not in criterion_ids:
                    issues.append(
                        _issue(
                            "error",
                            "criterion:unknown_dependency",
                            f"{owner_id} criterion {criterion.id!r} depends_on unknown criterion {dep!r}",
                            entity_id=owner_id,
                        )
                    )
            for target in criterion.targets:
                if not is_valid_capability(target.capability):
                    issues.append(
                        _issue(
                            "error",
                            "criterion:invalid_capability",
                            (
                                f"{owner_id} criterion {criterion.id!r} target uses capability "
                                f"{target.capability!r} outside the closed vocabulary"
                            ),
                            entity_id=owner_id,
                        )
                    )
                if known and target.facet not in known:
                    issues.append(
                        _issue(
                            "error",
                            "criterion:unregistered_target_facet",
                            f"{owner_id} criterion {criterion.id!r} targets unregistered facet {target.facet!r}",
                            entity_id=owner_id,
                        )
                    )
        cycle = _first_dependency_cycle(graph)
        if cycle is not None:
            issues.append(
                _issue(
                    "error",
                    "criterion:dependency_cycle",
                    f"{owner_id} criterion depends_on graph has a cycle: {' -> '.join(cycle)}",
                    entity_id=owner_id,
                    details={"cycle": cycle},
                )
            )


def _first_dependency_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    """Return one cycle as an id path, or None if the graph is a DAG."""

    WHITE, GREY, BLACK = 0, 1, 2
    color = {node: WHITE for node in graph}

    def visit(node: str, stack: list[str]) -> list[str] | None:
        color[node] = GREY
        stack.append(node)
        for neighbor in graph.get(node, []):
            if color.get(neighbor) == GREY:
                index = stack.index(neighbor)
                return stack[index:] + [neighbor]
            if color.get(neighbor) == WHITE:
                found = visit(neighbor, stack)
                if found is not None:
                    return found
        stack.pop()
        color[node] = BLACK
        return None

    for node in graph:
        if color[node] == WHITE:
            found = visit(node, [])
            if found is not None:
                return found
    return None


def review_nominator(vault: LoadedVault) -> Any:
    """Slice 2 T5 stored-vector nominator for the doctor's cosine columns, or None."""

    from learnloop.content.synthesis.facet_doctor import review_nominator as _review

    return _review(vault)


def _cosine_column(nominator: Any, recipe: str, left: str, right: str) -> tuple[dict[str, Any], str]:
    """(details fields, message suffix) for the T5 cosine column; empty when off."""

    if nominator is None:
        return {}, ""
    column = nominator.cosine_column(recipe, left, right)
    suffix = f", cosine={column['cosine']:.2f}" if column.get("cosine") is not None else ""
    return column, suffix


def _check_facet_merge_candidates(vault: LoadedVault, issues: list[HealthIssue], nominator: Any = None) -> None:
    by_lo: dict[str, set[str]] = {}
    item_ids_by_lo_facet: dict[tuple[str, str], list[str]] = {}
    for item in vault.practice_items.values():
        by_lo.setdefault(item.learning_object_id, set()).update(item.evidence_facets)
        for facet in item.evidence_facets:
            item_ids_by_lo_facet.setdefault((item.learning_object_id, facet), []).append(item.id)
    for learning_object_id, facets in by_lo.items():
        ordered = sorted(facets)
        for index, left in enumerate(ordered):
            for right in ordered[index + 1 :]:
                score = _facet_similarity(left, right)
                if score < 0.68:
                    continue
                left_contract = vault.evidence_facets.get(left)
                right_contract = vault.evidence_facets.get(right)
                if (
                    left_contract is not None
                    and right_contract is not None
                    and left_contract.claim
                    and right_contract.claim
                    and _text_similarity(
                        left_contract.claim, right_contract.claim
                    )
                    < 0.35
                ):
                    # Similar ids can encode an intentional contrast (for
                    # example embedding_direction vs unembedding_direction).
                    # Once both semantic contracts exist, a lexical id overlap
                    # alone is not enough to recommend destructive coarsening.
                    continue
                code = "evidence_facet:merge_candidate:auto_propose" if score >= 0.82 else "evidence_facet:merge_candidate:needs_review"
                column, suffix = _cosine_column(nominator, "facet/definition", left, right)
                issues.append(
                    _issue(
                        "warning",
                        code,
                        (
                            f"{learning_object_id} has similar evidence facets {left!r} and {right!r} "
                            f"(similarity={score:.2f}{suffix})"
                        ),
                        entity_id=learning_object_id,
                        details={
                            **_facet_merge_details(
                                learning_object_id,
                                left,
                                right,
                                score,
                                item_ids_by_lo_facet=item_ids_by_lo_facet,
                            ),
                            **column,
                        },
                    )
                )


def _check_registry_near_duplicate_facets(vault: LoadedVault, issues: list[HealthIssue], nominator: Any = None) -> None:
    """Post-append near-duplicate facet pass over the whole registry (§14).

    Emits merge-REVIEW warnings (never auto-merges); the same detection runs on the
    append completion path so a fresh near-duplicate surfaces immediately."""

    from learnloop.content.synthesis.facet_doctor import near_duplicate_facet_review

    for proposal in near_duplicate_facet_review(vault, nominator=nominator):
        cosine = (proposal.cosine or {}).get("cosine")
        suffix = f", cosine {cosine:.2f}" if cosine is not None else ""
        issues.append(
            _issue(
                "warning",
                "evidence_facet:registry_near_duplicate",
                (
                    f"registry facets {proposal.left_facet_id!r} and {proposal.right_facet_id!r} "
                    f"are near-duplicates (jaccard {proposal.similarity:.2f}{suffix}); review as a merge"
                ),
                entity_id=proposal.left_facet_id,
                details=proposal.as_dict(),
            )
        )


def concept_merge_candidate_pairs(vault: LoadedVault) -> list[tuple[str, str, float, bool]]:
    """Doctor's lexical concept-duplicate pairs: (left, right, similarity, strong_alias)."""

    pairs: list[tuple[str, str, float, bool]] = []
    ordered = sorted(vault.concepts.items())
    for index, (left_id, left) in enumerate(ordered):
        for right_id, right in ordered[index + 1 :]:
            strong_alias = bool(_concept_surfaces(left_id, left) & _concept_surfaces(right_id, right))
            score = _concept_similarity(left_id, left, right_id, right)
            if not strong_alias and score < 0.72:
                continue
            pairs.append((left_id, right_id, score, strong_alias))
    return pairs


def _check_concept_merge_candidates(vault: LoadedVault, issues: list[HealthIssue], nominator: Any = None) -> None:
    for left_id, right_id, score, strong_alias in concept_merge_candidate_pairs(vault):
        canonical, duplicate = sorted([left_id, right_id], key=lambda value: (len(value), value))
        code = "concept:merge_candidate:strong_alias" if strong_alias else "concept:merge_candidate:needs_review"
        column, suffix = _cosine_column(nominator, "concept/definition", left_id, right_id)
        issues.append(
            _issue(
                "warning",
                code,
                f"Concepts {left_id!r} and {right_id!r} look duplicative (similarity={score:.2f}{suffix})",
                entity_id=canonical,
                details={
                    "canonical_concept_id": canonical,
                    "duplicate_concept_id": duplicate,
                    "similarity": round(score, 3),
                    "strong_alias": strong_alias,
                    "affected": _concept_merge_affected_refs(vault, canonical, duplicate),
                    "suggested_action": (
                        f"Review and run `learnloop merge-concepts {canonical} {duplicate}` "
                        "if these are the same concept."
                    ),
                    **column,
                },
            )
        )


def _concept_similarity(left_id: str, left: Any, right_id: str, right: Any) -> float:
    left_text = " ".join([left_id, left.title, *(left.aliases or []), left.description or ""])
    right_text = " ".join([right_id, right.title, *(right.aliases or []), right.description or ""])
    return max(
        _text_similarity(left.title, right.title),
        _text_similarity(left_id, right_id),
        _text_similarity(left_text, right_text),
    )


def _concept_surfaces(concept_id: str, concept: Any) -> set[str]:
    values = [concept_id, concept.title, *(concept.aliases or [])]
    return {_normalized_surface(value) for value in values if _normalized_surface(value)}


def _normalized_surface(value: str) -> str:
    return " ".join(sorted(_text_tokens(value)))


def _concept_merge_affected_refs(vault: LoadedVault, canonical_id: str, duplicate_id: str) -> dict[str, list[str]]:
    concept_ids = {canonical_id, duplicate_id}
    return {
        "learning_objects": sorted(
            learning_object.id
            for learning_object in vault.learning_objects.values()
            if learning_object.concept in concept_ids
            or bool(set(learning_object.prerequisites) & concept_ids)
            or bool(set(learning_object.confusables) & concept_ids)
        ),
        "concept_edges": sorted(
            edge.id for edge in vault.edges if edge.source in concept_ids or edge.target in concept_ids
        ),
        "goals": sorted(
            goal.id for goal in vault.goals if bool(set(goal.facet_scope.concepts) & concept_ids)
        ),
        "error_types": sorted(
            error_type.id
            for error_type in vault.error_types.values()
            if bool(set(error_type.related_concepts) & concept_ids)
        ),
        "notes": sorted(
            note.id for note in vault.notes.values() if bool(set(note.related_concepts) & concept_ids)
        ),
    }


def _facet_merge_details(
    learning_object_id: str,
    left: str,
    right: str,
    score: float,
    *,
    item_ids_by_lo_facet: dict[tuple[str, str], list[str]],
) -> dict[str, Any]:
    canonical, alias = sorted([left, right], key=lambda value: (len(value), value))
    affected = sorted(
        set(item_ids_by_lo_facet.get((learning_object_id, left), []))
        | set(item_ids_by_lo_facet.get((learning_object_id, right), []))
    )
    return {
        "learning_object_id": learning_object_id,
        "canonical_facet_id": canonical,
        "alias_facet_id": alias,
        "similarity": round(score, 3),
        "affected_practice_item_ids": affected,
        "suggested_facets_yaml_alias": {
            "id": canonical,
            "aliases": [alias],
        },
        "suggested_action": "Register the canonical facet in facets.yaml and put the duplicate id in aliases.",
    }


def _check_learning_object_merge_candidates(vault: LoadedVault, issues: list[HealthIssue]) -> None:
    ordered = sorted(vault.learning_objects.values(), key=lambda lo: lo.id)
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if left.concept != right.concept:
                continue
            if set(left.subjects) != set(right.subjects):
                continue
            score = max(_text_similarity(left.title, right.title), _text_similarity(left.summary, right.summary))
            if score < 0.82:
                continue
            canonical, duplicate = sorted([left.id, right.id], key=lambda value: (len(value), value))
            issues.append(
                _issue(
                    "warning",
                    "learning_object:merge_candidate:needs_review",
                    f"Learning Objects {left.id!r} and {right.id!r} look duplicative (similarity={score:.2f})",
                    entity_id=canonical,
                    details={
                        "canonical_learning_object_id": canonical,
                        "duplicate_learning_object_id": duplicate,
                        "shared_concept": left.concept,
                        "subjects": sorted(left.subjects),
                        "similarity": round(score, 3),
                        "suggested_action": "Review whether Practice Items should be moved to the canonical Learning Object and the duplicate deactivated.",
                    },
                )
            )


def _check_duplicate_diagnostic_proposals(
    vault: LoadedVault,
    repository: Repository,
    issues: list[HealthIssue],
) -> None:
    if not repository.sqlite_path.exists():
        return
    grouped: dict[tuple[str, tuple[str, ...]], list[dict[str, Any]]] = {}
    for batch in repository.proposal_batches():
        for item in repository.proposal_items(batch["id"]):
            if item.get("decision") != "pending" or item.get("item_type") != "practice_item":
                continue
            payload = item.get("edited_payload") or item.get("payload") or {}
            if not isinstance(payload, dict) or payload.get("practice_mode") != "diagnostic_probe":
                continue
            learning_object_id = str(payload.get("learning_object_id") or "")
            if not learning_object_id:
                continue
            raw_facets = payload.get("evidence_facets") or payload.get("repair_targets") or []
            facets = tuple(sorted({vault.canonical_facet_id(str(facet)) for facet in raw_facets if str(facet)}))
            grouped.setdefault((learning_object_id, facets), []).append(item)
    for (learning_object_id, facets), items in grouped.items():
        if len(items) < 2:
            continue
        proposal_item_ids = [str(item["id"]) for item in items]
        proposed_entity_ids = [
            str(item.get("target_entity_id") or item.get("payload", {}).get("id") or "")
            for item in items
            if str(item.get("target_entity_id") or item.get("payload", {}).get("id") or "")
        ]
        issues.append(
            _issue(
                "warning",
                "proposal:duplicate_diagnostic_practice:needs_review",
                (
                    f"{len(items)} pending diagnostic proposals target {learning_object_id} "
                    f"facets {list(facets)}"
                ),
                entity_id=learning_object_id,
                details={
                    "learning_object_id": learning_object_id,
                    "target_facets": list(facets),
                    "proposal_item_ids": proposal_item_ids,
                    "proposed_practice_item_ids": proposed_entity_ids,
                    "suggested_action": "Keep the best diagnostic item, reject duplicates, and add facet aliases if duplicated only by facet spelling.",
                },
            )
        )


def _facet_similarity(left: str, right: str) -> float:
    left_tokens = _facet_tokens(left)
    right_tokens = _facet_tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    jaccard = len(left_tokens & right_tokens) / len(left_tokens | right_tokens)
    # ``min`` and ``max`` both return the first argument on a key tie. The old
    # code therefore compared every pair of equal-length ids with *itself* and
    # assigned a bogus 0.85 containment score. Preserve both operands.
    if len(left) <= len(right):
        short, long = left, right
    else:
        short, long = right, left
    containment = 1.0 if short and short in long else 0.0
    return max(jaccard, containment * 0.85)


def _text_similarity(left: str | None, right: str | None) -> float:
    left_tokens = _text_tokens(left or "")
    right_tokens = _text_tokens(right or "")
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def _text_tokens(value: str) -> set[str]:
    stop = {"a", "an", "and", "for", "from", "in", "of", "the", "to", "with"}
    normalized = value.replace("_", " ").replace("-", " ").lower()
    return {token for token in normalized.split() if token and token not in stop}


def _facet_tokens(value: str) -> set[str]:
    stop = {"formula", "rule", "concept"}
    normalized = value.replace("_", "-").lower()
    return {token for token in normalized.split("-") if token and token not in stop}


def _check_pre_first_practice_identifiability(
    vault: LoadedVault, repository: Repository, issues: list[HealthIssue], *, fix_state: bool
) -> None:
    """Pre-first-practice identifiability doctor check (knowledge-model §11.3).

    Runs the seven-warning identifiability doctor over any subject whose registry
    changed since the last check (a persisted registry-hash watermark gates it),
    so non-identifiable distinctions are coarsened before evidence starts accruing
    against them. Findings surface as warnings (review severity, never a hard
    error that blocks a legacy vault); with ``fix_state`` a discriminating probe /
    coarsen need is scheduled per finding and the watermark advances.
    """

    from learnloop.learner.identifiability import (
        analyze_identifiability,
        build_registry_view,
        schedule_discriminating_probes,
    )
    from learnloop.learner.identifiability import calculate_registry_hash

    reader = getattr(repository, "misconceptions_for_learning_object", None)
    for subject_id in sorted(vault.subjects):
        scoped_los = {
            lo.id
            for lo in vault.learning_objects.values()
            if lo.subjects and subject_id in lo.subjects
        }
        records: list[Any] = []
        if reader is not None:
            for lo_id in sorted(scoped_los):
                records.extend(reader(lo_id))
        view = build_registry_view(vault, subject_id, misconception_records=records)
        registry_hash = calculate_registry_hash(view)
        watermark = repository.identifiability_watermark(subject_id)
        if watermark is not None and watermark["registry_hash"] == registry_hash:
            continue  # registry unchanged since the last check — already analyzed
        findings = analyze_identifiability(view)
        for finding in findings:
            issues.append(
                _issue(
                    "warning",
                    f"identifiability:{finding.detail}",
                    finding.message,
                    entity_id=finding.facet_ids[0] if finding.facet_ids else None,
                    details={
                        "subject_id": subject_id,
                        "check": finding.check,
                        "kind": finding.kind,
                        "target_key": finding.target_key,
                        "facet_ids": list(finding.facet_ids),
                        "suggested_action": finding.suggested_action,
                    },
                )
            )
        if fix_state:
            schedule_discriminating_probes(repository, subject_id, findings)
            repository.upsert_identifiability_watermark(
                subject_id=subject_id,
                registry_hash=registry_hash,
                finding_count=len(findings),
            )


#: Doctor code per non-reachable verdict (spec_measurement_efficiency §5.8.2).
_REACHABILITY_CODES: dict[str, str] = {
    "MISMATCH_ABOVE": "contract_cell:mismatch_above",
    "MISMATCH_BELOW": "contract_cell:mismatch_below",
    "NO_INSTRUMENT": "contract_cell:no_instrument",
    "INDETERMINATE": "contract_cell:indeterminate_capability",
}

_REACHABILITY_HEADLINE: dict[str, str] = {
    "MISMATCH_ABOVE": "observed only ABOVE the required capability",
    "MISMATCH_BELOW": "observed only BELOW the required capability",
    "NO_INSTRUMENT": "no item observes the facet at any capability",
    "INDETERMINATE": "required capability is outside the closed vocabulary",
}

_REACHABILITY_ACTION: dict[str, str] = {
    "MISMATCH_ABOVE": (
        "Deeper evidence already exists; propagate downward dominance rather than "
        "authoring a new item."
    ),
    "MISMATCH_BELOW": (
        "Author instruments AT the required capability (depth_rungs targets). "
        "Dominance only propagates downward, so lower-rung practice can never "
        "close these cells."
    ),
    "NO_INSTRUMENT": (
        "Author an instrument for this facet, or retire the requirement: a facet "
        "admitted with no authorable instrument is uninstrumented vocabulary."
    ),
    "INDETERMINATE": (
        "Repair the blueprint capability (see blueprint:invalid_capability); "
        "reachability abstains until the cell can be placed on the ladder."
    ),
}


def _check_contract_cell_reachability(
    vault: LoadedVault, issues: list[HealthIssue]
) -> dict[str, Any] | None:
    """Contract-cell reachability as a standing check (§5.8.2, plan item 3.1).

    Pure static analysis — no attempts, no learner state, no provider calls. It
    answers "can *any* authored item observe this contract cell at the capability
    the contract names?", which on ``fixtures/linear_algebra`` was false for 55 of
    64 cells and for *every* integration cell: certification was structurally
    impossible for 20 of 21 LOs, and 43 attempts were spent before anyone looked.

    Findings are **warnings**, one per (LO, verdict) group, matching the review
    severity the identifiability doctor already uses (§11.3): an unreachable cell
    is valid content carrying an authoring obligation, not malformed content, and
    `error` here would hard-fail every legacy and mid-authoring vault. The CLI
    still exits non-zero on any issue, so the finding is not silent — it is just
    not classified as a defect. The full per-cell commissioning queue (Stage 5.1's
    input) is deliberately NOT inlined here; ``learnloop contract-reachability
    --json`` reads the same function for that.

    Returns the aggregate summary for :class:`DoctorReport`, or ``None`` when the
    vault declares no contract cells at all (a legacy vault has nothing to
    certify; reporting a share for it would be a fake 100%).
    """

    from learnloop.learner.contract_reachability import analyze_contract_reachability

    report = analyze_contract_reachability(vault)
    if not report.cells:
        return None

    grouped: dict[tuple[str, str], list[Any]] = {}
    for row in report.commissioning_queue():
        grouped.setdefault((row.cell.learning_object_id, str(row.verdict)), []).append(row)
    for (learning_object_id, verdict), rows in sorted(grouped.items()):
        facets = sorted({row.cell.facet_id for row in rows})
        capabilities = sorted({row.cell.capability for row in rows})
        integration = sum(1 for row in rows if row.cell.integration)
        issues.append(
            _issue(
                "warning",
                _REACHABILITY_CODES[verdict],
                (
                    f"{learning_object_id} has {len(rows)} unreachable contract cell(s) "
                    f"({_REACHABILITY_HEADLINE[verdict]}): "
                    f"capabilities {capabilities} over facets {facets}"
                    + (f"; {integration} integration cell(s)" if integration else "")
                ),
                entity_id=learning_object_id,
                details={
                    "learning_object_id": learning_object_id,
                    "verdict": verdict,
                    "cell_count": len(rows),
                    "integration_cell_count": integration,
                    "cells": [row.as_dict() for row in rows],
                    "suggested_action": _REACHABILITY_ACTION[verdict],
                },
            )
        )
    return report.summary()


def _check_contract_drift(vault, repository, issues: list[HealthIssue]) -> None:
    """Surface goal terminal-contract drift (P0.4 §3): a confirmed goal whose live
    YAML draft fields diverge from the confirmed head. Never reconciles -- adoption
    requires an explicit ``contracts amend``."""

    from learnloop.goals.goal_contracts import detect_contract_drift

    for goal in vault.goals:
        try:
            report = detect_contract_drift(vault, repository, goal.id)
        except Exception:
            continue
        if report.drifted:
            issues.append(
                _issue(
                    "warning",
                    "goal:contract_drift",
                    f"{goal.id} YAML draft diverged from its confirmed terminal contract "
                    f"(would mint {report.would_be_change_class}); run `learnloop contracts amend`.",
                    entity_id=goal.id,
                    details={"field_diff": report.field_diff, "change_class": report.would_be_change_class},
                )
            )


def _issue(
    severity: Severity,
    code: str,
    message: str,
    path: Path | None = None,
    *,
    entity_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> HealthIssue:
    return HealthIssue(
        severity=severity,
        code=code,
        message=message,
        path=str(path) if path else None,
        entity_id=entity_id,
        details=details,
    )


def _dedupe(issues: list[HealthIssue]) -> list[HealthIssue]:
    seen: set[tuple[str, str, str]] = set()
    unique: list[HealthIssue] = []
    for issue in issues:
        key = (issue.severity, issue.code, issue.message)
        if key in seen:
            continue
        seen.add(key)
        unique.append(issue)
    return sorted(unique, key=lambda issue: (issue.severity != "error", issue.code, issue.entity_id or "", issue.path or ""))
