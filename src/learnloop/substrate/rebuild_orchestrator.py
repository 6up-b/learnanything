"""R2 umbrella for rebuilding every declared derived-state family.

Each replayer stays independently callable from its own startup, upgrade,
and maintenance sites.  This module only composes them for an explicit
whole-vault rebuild.  Replayers are ordered, declare their table
ownership, and are checked against :mod:`learnloop.db.table_roles` before the
first write.

Every table classified as ``DERIVED`` is cleared and reconstructed by exactly
one owner.  Captured calibration artifacts and mixed authoritative/projection
rows are deliberately classified outside ``DERIVED`` in
:mod:`learnloop.db.table_roles`; preservation is never disguised as replay.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.checkpoint import checkpoint_wal
from learnloop.db.repositories import REBUILD_STAMPED_TABLES, Repository
from learnloop.db.scopes import atomic_repository_call
from learnloop.db.table_roles import TableRole, tables_for_role
from learnloop.learner.facet_diagnostics import coverage_denominator_version
from learnloop.learner.identifiability import graph_identifiability_report
from learnloop.learner.lesson_weight import rebuild_lesson_weight_state
from learnloop.algorithm_versions import (
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION, mastery_seed_on, successors_from,
)
from learnloop.learner.mastery import (
    initial_mastery_state_for_learning_object,
    live_seed_inputs,
    recorded_seed_state,
    seed_for_learning_object,
)
from learnloop.learner.mastery_seed import note_rebuilt_seed, recorded_seed_for_replay
from learnloop.vault.models import LoadedVault


@dataclass(frozen=True, slots=True)
class DerivedStateReplayer:
    """One ordered replay unit and the derived tables it exclusively owns."""

    name: str
    owned_tables: frozenset[str]
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ReplayerResult:
    """Observable accounting from one replay unit."""

    name: str
    owned_tables: tuple[str, ...]
    rows_processed: int = 0
    accounted_attempt_ids: tuple[str, ...] = ()
    details: Mapping[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "owned_tables": list(self.owned_tables),
            "rows_processed": self.rows_processed,
            "accounted_attempt_ids": list(self.accounted_attempt_ids),
            "details": dict(self.details),
        }


@dataclass(frozen=True, slots=True)
class OrchestratedRebuildResult:
    """Whole-vault rebuild result plus the R3 completeness evidence."""

    algorithm_version: str
    rebuilt_learning_objects: int
    replayed_attempts: int
    learning_object_ids: list[str]
    raw_attempts: int
    accounted_attempt_ids: list[str]
    unaccounted_attempt_ids: list[str]
    replayers: tuple[ReplayerResult, ...]
    marker_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "algorithm_version": self.algorithm_version,
            "rebuilt_learning_objects": self.rebuilt_learning_objects,
            "replayed_attempts": self.replayed_attempts,
            "learning_object_ids": list(self.learning_object_ids),
            "raw_attempts": self.raw_attempts,
            "accounted_attempt_ids": list(self.accounted_attempt_ids),
            "unaccounted_attempt_ids": list(self.unaccounted_attempt_ids),
            "replayers": [result.as_dict() for result in self.replayers],
        }
        if self.marker_id is not None:
            payload["marker_id"] = self.marker_id
        return payload


class ReplayerRegistryError(ValueError):
    """The declarative replayer registry is incomplete or ambiguous."""


class ReplayCompletenessError(RuntimeError):
    """At least one raw attempt was not observed by any registered replayer."""

    def __init__(self, attempt_ids: Sequence[str]):
        self.attempt_ids = tuple(sorted(str(value) for value in attempt_ids))
        super().__init__(
            "raw attempts not accounted for by rebuild replayers: "
            + ", ".join(self.attempt_ids)
        )


#: The stamp of a zero-attempt LO's cold mastery row after a full clear: no
#: event exists from which a meaningful observation time could be derived.
COLD_MASTERY_BASELINE_AT = "1970-01-01T00:00:00Z"


# Dependency order is intentionally explicit.  Attempt-derived state is folded
# first, canonical state is projected once over the resulting whole-vault
# ledger, and identifiability consumes that projection.
DERIVED_STATE_REPLAYERS: tuple[DerivedStateReplayer, ...] = (
    # The compatibility backfill materializes missing authoritative activity
    # ledger rows.  It is an ordered rebuild prerequisite but intentionally
    # claims no DERIVED table: the resulting observations are replay inputs.
    DerivedStateReplayer("activity_substrate", frozenset()),
    # Slice 2 T1: recurrence groups read only raw ledgers (hypotheses,
    # diagnoses, verdicts, card taps), and learner replay's normalization
    # reads the groups, so they are rebuilt before it.
    DerivedStateReplayer(
        "recurrence_groups",
        frozenset(
            {
                "hypothesis_recurrence_groups",
                "hypothesis_recurrence_review",
                "hypothesis_recurrence_state",
            }
        ),
        ("activity_substrate",),
    ),
    DerivedStateReplayer(
        "learning_state",
        frozenset(
            {
                "ability_transition_events",
                "attempt_surprise",
                "facet_uncertainty",
                "item_parameter_state",
                "learning_object_mastery",
                "learning_outcome_labels",
                "practice_item_quality_state",
            }
        ),
        ("activity_substrate",),
    ),
    DerivedStateReplayer(
        "canonical_projection",
        frozenset(
            {
                "capability_residual_state",
                "facet_capability_evidence",
                "facet_recall_state",
            }
        ),
        ("learning_state",),
    ),
    DerivedStateReplayer(
        "identifiability",
        frozenset({"subject_identifiability_watermarks"}),
        ("canonical_projection",),
    ),
    DerivedStateReplayer(
        "field_outcomes",
        frozenset({"facet_outcome_observations"}),
        ("learning_state",),
    ),
    # Reads the same canonical outcome view as field_outcomes, so it is
    # ordered with it; it writes only the shadow family FSRS projection.
    DerivedStateReplayer(
        "family_memory", frozenset({"family_memory_state"}), ("learning_state",),
    ),
    # PF-b symbolic fingerprints of family members: vault content plus persisted
    # skeletons and sandbox outputs; never a model call or a generator run.
    DerivedStateReplayer("item_fingerprints", frozenset({"item_fingerprints"})),
    # Slice 2 T6: the FTS5 keyword index over source blocks, recomputed from the
    # block ledger alone (no model, no embedding, no learner state).
    DerivedStateReplayer("source_block_fts", frozenset({"source_block_fts"})),
    # Router R1: R_next / R_cold / S per logged decision, from router_decisions,
    # the attempt and reveal ledgers, PF-c states, session ends and the vault's
    # servable items per learning object (raw inputs and content only), with
    # each outcome's coldness covariates (owner decision D12: exposures from
    # the attempt, reveal, tutor-question and source-exposure ledgers, and the
    # FSRS fold of the attempt ledger under the fitted weights).
    DerivedStateReplayer("router_outcomes", frozenset({"router_outcomes"})),
    # Canonical sources S5: what retrieval showed or served, joined to the
    # attempts that followed (persisted rows only; no model call).
    DerivedStateReplayer(
        "retrieval_intervention_outcomes", frozenset({"retrieval_intervention_outcomes"}), ("learning_state",),
    ),
    # Adaptive difficulty AD2+AD3 (migration 214; spec §5.6, §11.3): AD's
    # posterior in both views and its per-attempt trace, from the attempt
    # ledger, AD's receipts (the reading receipt through the firewall's
    # carve-out), the audit and relatedness ledger rows and the claims; zero
    # model calls. It writes only these two tables (A2).
    DerivedStateReplayer("adaptive_difficulty", frozenset({"ad_state", "ad_attempt_trace"})),
    # Spec §8.3: each item forecast receipt joined to its bound attempt and
    # scored, with §5.3's event read as the AD replayer reads it.
    DerivedStateReplayer("item_forecast_scores", frozenset({"item_forecast_scores"})),
    # Local contextual retrieval P1a (migration 220): the fusion posterior per
    # context, refitted from the append-only retrieval_feedback receipts in
    # order (deterministic: no random step, fitted_at from the inputs). It
    # reads receipts only, never learner state, and changes no evidence.
    DerivedStateReplayer("retrieval_fusion_posteriors", frozenset({"retrieval_fusion_posteriors"})),
    # Teacher TE1 (migration 234; spec_teacher_v1 §12.1, §12.2, §18.1): the
    # learned lesson-check weight, the forecast pool and the tap/hedge
    # recalibration, recomputed in order from the lesson receipts, the
    # forecast receipts and the attempt ledger (zero model calls). Mastery
    # replay reads each check's recorded mass, never this state, so the order
    # after learning_state is for the report, not for correctness.
    DerivedStateReplayer(
        "lesson_weight",
        frozenset({"lesson_weight_state", "lesson_weight_trace", "confidence_calibration_state"}),
        ("learning_state",),
    ),
    # Reader workbench v2 (migration 262; spec §7.6): the passages each tutor exchange and each
    # read learner text are tied to, from the exchanges' recorded Reader events, the gap ledger and
    # their sources (authored questions, workbench sessions, note links, items' source passages), with
    # each row's anchor quality. Zero model calls; display and protection only, never evidence.
    DerivedStateReplayer("question_event_spans", frozenset({"question_event_spans"})),
    DerivedStateReplayer("learner_text_gap_spans", frozenset({"learner_text_gap_spans"})),
)

# A shorter public alias is useful to introspection/CI without obscuring the
# more descriptive canonical name.
REPLAYER_REGISTRY = DERIVED_STATE_REPLAYERS


def derived_table_owners(
    replayers: Sequence[DerivedStateReplayer] = DERIVED_STATE_REPLAYERS,
) -> dict[str, tuple[str, ...]]:
    """Return all declared owners, retaining duplicates for validation."""

    owners: dict[str, list[str]] = {}
    for replayer in replayers:
        for table in replayer.owned_tables:
            owners.setdefault(table, []).append(replayer.name)
    return {table: tuple(names) for table, names in sorted(owners.items())}


def validate_replayer_registry(
    replayers: Sequence[DerivedStateReplayer] = DERIVED_STATE_REPLAYERS,
) -> None:
    """Require exact, unique DERIVED ownership and valid dependency order."""

    names = [replayer.name for replayer in replayers]
    duplicate_names = sorted({name for name in names if names.count(name) > 1})
    if duplicate_names:
        raise ReplayerRegistryError(
            "duplicate replayer names: " + ", ".join(duplicate_names)
        )

    owners = derived_table_owners(replayers)
    derived = set(tables_for_role(TableRole.DERIVED))
    declared = set(owners)
    missing = sorted(derived - declared)
    unexpected = sorted(declared - derived)
    duplicate_tables = sorted(
        table for table, table_owners in owners.items() if len(table_owners) != 1
    )
    problems: list[str] = []
    if missing:
        problems.append("unowned DERIVED tables: " + ", ".join(missing))
    if unexpected:
        problems.append("non-DERIVED tables claimed: " + ", ".join(unexpected))
    if duplicate_tables:
        problems.append("multiply owned tables: " + ", ".join(duplicate_tables))

    positions = {name: index for index, name in enumerate(names)}
    for index, replayer in enumerate(replayers):
        for dependency in replayer.depends_on:
            if dependency not in positions:
                problems.append(
                    f"{replayer.name} has unknown dependency {dependency}"
                )
            elif positions[dependency] >= index:
                problems.append(
                    f"{replayer.name} must follow dependency {dependency}"
                )
    if problems:
        raise ReplayerRegistryError("; ".join(problems))


@dataclass(slots=True)
class _ReplayContext:
    vault: LoadedVault
    repository: Repository
    learning_object_ids: list[str] | None
    clock: Clock | None
    learning_result: Any = None


def _rows_in(repository: Repository, table_names: Sequence[str]) -> int:
    with repository.connection() as connection:
        return sum(
            int(connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
            for table in table_names
        )


def _clear_tables(
    repository: Repository, table_names: Sequence[str]
) -> dict[str, int]:
    """Delete a replayer's whole declared projection family atomically."""

    return repository.clear_derived_projection_tables(table_names)


def _run_activity_substrate(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    """Backfill the authoritative activity ledger before learner replay."""

    from learnloop.substrate.compat.activity_backfill import (
        answers_without_grade_record,
        backfill_activity_substrate,
    )

    report = backfill_activity_substrate(
        context.vault, context.repository, clock=context.clock
    )
    # What the rebuild left unrecorded, by name; `learnloop doctor` reports it and its repair records it.
    unrecorded = answers_without_grade_record(context.vault, context.repository)
    if unrecorded:
        logging.getLogger(__name__).warning(
            "%d answers were saved without their grade record; a rebuild does not create one "
            "(run `learnloop doctor --fix-state`): %s",
            len(unrecorded),
            ", ".join(entry["attempt_id"] for entry in unrecorded),
        )
    attempts = context.repository.list_all_attempts()
    accounted = tuple(
        sorted(
            str(attempt["id"])
            for attempt in attempts
            if context.repository.observation_by_attempt(str(attempt["id"])) is not None
        )
    )
    return ReplayerResult(
        spec.name,
        (),
        rows_processed=int(report.attempts_replayed),
        accounted_attempt_ids=accounted,
        details={**report.as_dict(), "answers_without_grade_record": unrecorded},
    )


def _run_recurrence_groups(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    """Clear and recompute the recurrence-group projection (no model call).

    Groups are vault-wide, so a learning-object-scoped rebuild recomputes
    them whole. Empty unless the vault is at a recurrence-group successor
    with ``recurrence.enabled`` on.
    """

    from learnloop.substrate.recurrence_groups import refresh_recurrence_groups

    cleared = _clear_tables(context.repository, tuple(spec.owned_tables))
    report = refresh_recurrence_groups(context.vault, context.repository, force=True)
    return ReplayerResult(
        spec.name,
        tuple(sorted(spec.owned_tables)),
        rows_processed=int(report.get("member_count") or 0),
        details={"cleared_rows_by_table": cleared, **report},
    )


def _run_learning_state(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    cleared: dict[str, int] = {}
    gate_records = None
    if context.learning_object_ids is None:
        # The follow-up gate's records on the surprise rows are live decisions the replay never re-makes: read
        # them before the clear, and the per-LO replay puts each back on its attempt's replayed row.
        gate_records = context.repository.attempt_surprise_gate_records()
        # A whole-vault rebuild must remove rows whose source attempt/content no
        # longer exists.  The per-LO replay below also performs its own scoped
        # resets; those are harmless after this family-level clear.
        cleared = _clear_tables(context.repository, tuple(spec.owned_tables))

    from learnloop.substrate.replay import rebuild_derived_state

    result = rebuild_derived_state(
        context.vault,
        context.repository,
        learning_object_ids=context.learning_object_ids,
        clock=context.clock,
        record_receipt=False,
        project_canonical_state=False,
        gate_records=gate_records,
    )
    context.learning_result = result

    # Bootstrap normally creates a cold mastery row for every authored LO.  A
    # full clear must reproduce those zero-attempt projections as well as the
    # attempt-backed rows.  Use a stable baseline timestamp: no event exists
    # from which a meaningful observation time could be derived.
    cold_mastery_rows = 0
    if context.learning_object_ids is None:
        existing = set(context.repository.mastery_states())
        for learning_object_id in sorted(set(context.vault.learning_objects) - existing):
            if mastery_seed_on(context.vault.config):
                _seed_attempt_free(context, learning_object_id)
            else:
                state = initial_mastery_state_for_learning_object(
                    context.vault,
                    context.repository,
                    learning_object_id,
                    COLD_MASTERY_BASELINE_AT,
                )
                context.repository.upsert_mastery_state(state)
            cold_mastery_rows += 1

    rebuilt = set(result.learning_object_ids)
    accounted = tuple(
        sorted(
            str(attempt["id"])
            for attempt in context.repository.list_all_attempts()
            if str(attempt.get("learning_object_id")) in rebuilt
        )
    )
    return ReplayerResult(
        spec.name,
        tuple(sorted(spec.owned_tables)),
        rows_processed=result.replayed_attempts,
        accounted_attempt_ids=accounted,
        details={
            "cleared_rows_by_table": cleared,
            "cold_mastery_rows": cold_mastery_rows,
            "rebuilt_learning_objects": result.rebuilt_learning_objects,
            "learning_object_ids": list(result.learning_object_ids),
        },
    )


def _seed_attempt_free(context: _ReplayContext, learning_object_id: str) -> None:
    """An attempt-free learning object's row at mvp-0.67: the seed recorded where it was first persisted, then every
    re-anchoring claim made after it at its own point, as live applied them (the same claim stream the attempts'
    replay opens). A learning object no writer ever materialized is materialized here, and its seed recorded as
    sync would record it; inside the upgrade's observation pass it is handed to the observer instead."""

    from learnloop.substrate.replay import _ClaimStream

    vault, repository = context.vault, context.repository
    recorded = recorded_seed_for_replay(vault, repository, learning_object_id)
    if recorded is None:
        seed = seed_for_learning_object(vault, repository, learning_object_id, COLD_MASTERY_BASELINE_AT)
        repository.upsert_mastery_state(seed.state)
        if not note_rebuilt_seed(learning_object_id, seed):
            now = utc_now_iso(context.clock)
            inputs = live_seed_inputs(vault, learning_object_id, seed, materialized_at=now)
            if inputs is not None:
                repository.record_mastery_seed_inputs(inputs, recorded_at=now)
        return
    repository.upsert_mastery_state(recorded_seed_state(vault, recorded, COLD_MASTERY_BASELINE_AT))
    stream = _ClaimStream.open(vault, repository, learning_object_id, [], seeded_with=recorded.claim_ids)
    if stream is not None:
        stream.finish()


def _run_canonical_projection(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    # The projector replaces these tables; they are cleared here as well, at
    # their owner boundary, like every replayer's.
    cleared = _clear_tables(context.repository, tuple(spec.owned_tables))
    from learnloop.substrate.canonical_projection import project_canonical_facet_state

    project_canonical_facet_state(
        context.vault, context.repository, clock=context.clock
    )
    rows = _rows_in(context.repository, tuple(spec.owned_tables))
    return ReplayerResult(
        spec.name,
        tuple(sorted(spec.owned_tables)),
        rows_processed=rows,
        details={"cleared_rows_by_table": cleared},
    )


def _run_identifiability(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    cleared = _clear_tables(context.repository, tuple(spec.owned_tables))
    report = graph_identifiability_report(
        context.vault,
        context.repository,
        schedule_probes=False,
        clock=context.clock,
    )
    written = 0
    for subject in report["subjects"]:
        subject_id = subject.get("subject_id")
        if subject_id is None:
            continue
        context.repository.upsert_identifiability_watermark(
            subject_id=str(subject_id),
            registry_hash=str(subject["registry_hash"]),
            finding_count=int(subject["counts"]["findings"]),
            clock=context.clock,
        )
        written += 1
    return ReplayerResult(
        spec.name,
        tuple(sorted(spec.owned_tables)),
        rows_processed=written,
        details={"cleared_rows_by_table": cleared},
    )


def _run_field_outcomes(spec, context):
    from learnloop.field.outcomes import rebuild_outcome_view

    with context.repository.connection() as connection:
        written = rebuild_outcome_view(connection, context.vault)
    return ReplayerResult(
        spec.name, tuple(sorted(spec.owned_tables)), rows_processed=written,
    )


def _run_family_memory(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.field.outcomes import load_effective_replay_rows
    from learnloop.substrate.family_memory import (
        PROJECTION_LEGACY_FALLBACK,
        rebuild_family_memory,
    )

    def load_rows():
        # The canonical outcome view with the complete coldness derivation
        # (interaction signals included): the rows evaluation replays.
        with context.repository.connection() as connection:
            # RW2d: a rebuild never reads the workbench tables (RW2a's W1);
            # the attempt rows it folds do not depend on them.
            return load_effective_replay_rows(
                connection, context.vault, legacy_fallback=PROJECTION_LEGACY_FALLBACK,
                include_workbench=False,
            )[0]

    # Group membership can cross the requested LO subset; rebuild the small
    # whole-family projection so removals and undo cannot leave stale state.
    report = rebuild_family_memory(context.vault, context.repository, load_rows)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)),
                          rows_processed=report["reviews"], details=report)


def _run_item_fingerprints(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.substrate.item_fingerprints import rebuild_item_fingerprints

    # Whole-vault: a family member's keys never depend on the requested LO subset.
    report = rebuild_item_fingerprints(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)),
                          rows_processed=report["written"], details=report)


def _run_source_block_fts(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.db.stores.source_block_fts import rebuild_source_block_fts

    # Whole-vault: the index covers every extraction, whatever LO subset was asked.
    with context.repository.connection() as connection:
        report = rebuild_source_block_fts(connection)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)),
                          rows_processed=report["written"], details=report)


def _run_router_outcomes(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.data_capture import reading_exposures
    from learnloop.field.outcomes import fsrs_predicted_retrievability
    from learnloop.router.outcomes import (
        outcome_version_for,
        rebuild_router_outcomes,
        servable_items_by_learning_object,
    )
    from learnloop.substrate.canonical_projection import held_for_review_attempts, pfc_assessments

    # Whole-vault: a decision's outcome can come from any later attempt on its
    # learning object, so the requested LO subset never narrows it.
    with context.repository.connection() as connection:
        logged = connection.execute("SELECT 1 FROM router_decisions LIMIT 1").fetchone()
        attempt_ids = (
            [row[0] for row in connection.execute("SELECT id FROM practice_attempts")]
            if logged
            else []
        )
        # mvp-0.17: grades the proofs route check holds for review are no
        # outcome, and apply no review in the covariate's fold (as live).
        held = held_for_review_attempts(connection) if logged else frozenset()
        # Owner decision D12: each outcome attempt's FSRS-predicted
        # retrievability, the fitting job's chain of the attempt ledger under
        # the vault's current FSRS weights (ungraded answers skipped).
        retrievability = (
            fsrs_predicted_retrievability(connection, context.vault, context.repository, held_attempt_ids=held)
            if logged
            else {}
        )
        version = outcome_version_for(context.vault.config)
        written = rebuild_router_outcomes(
            connection,
            pfc_states=pfc_assessments(connection, attempt_ids),
            servable_items_by_lo=servable_items_by_learning_object(context.vault),
            retrievability_by_attempt=retrievability,
            held_attempt_ids=held,
            outcome_version=version,
            # A rebuild reads what the live derivation reads, so it can't bring back a false cold label (R1).
            reader_exposures=(
                reading_exposures.for_version(connection, context.vault, context.repository, version) if logged else []
            ),
        )
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)), rows_processed=written)


def _run_retrieval_intervention_outcomes(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.substrate.intervention_outcomes import rebuild_intervention_outcomes

    report = rebuild_intervention_outcomes(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)),
                          rows_processed=report["written"], details=report)


def _run_adaptive_difficulty(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.adaptive_difficulty.replay import rebuild as rebuild_ad_state

    report = rebuild_ad_state(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)), rows_processed=report.get("written", 0),
                          details={key: value for key, value in report.items() if key != "accounted_attempt_ids"})


def _run_item_forecast_scores(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.adaptive_difficulty.scoring import rebuild as rebuild_scores

    report = rebuild_scores(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)), rows_processed=report.get("written", 0),
                          details=report)


def _run_retrieval_fusion_posteriors(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.local_embeddings.fusion import refit_posteriors

    # Whole-vault: one learner's signals are pooled across every context.
    report = refit_posteriors(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)),
                          rows_processed=report["written"], details=report)


def _run_lesson_weight(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    report = rebuild_lesson_weight_state(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)), rows_processed=report.get("rows", 0),
                          details=report)


def _run_question_event_spans(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.substrate.passage_spans import rebuild_question_event_spans

    # Whole-vault: an exchange's passages never depend on the requested LO subset.
    report = rebuild_question_event_spans(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)), rows_processed=report["written"],
                          details=report)


def _run_learner_text_gap_spans(
    spec: DerivedStateReplayer, context: _ReplayContext
) -> ReplayerResult:
    from learnloop.substrate.passage_spans import rebuild_learner_text_gap_spans

    report = rebuild_learner_text_gap_spans(context.vault, context.repository)
    return ReplayerResult(spec.name, tuple(sorted(spec.owned_tables)), rows_processed=report["written"],
                          details=report)


_RUNNERS = {
    "activity_substrate": _run_activity_substrate,
    "recurrence_groups": _run_recurrence_groups,
    "learning_state": _run_learning_state,
    "canonical_projection": _run_canonical_projection,
    "identifiability": _run_identifiability,
    "field_outcomes": _run_field_outcomes,
    "family_memory": _run_family_memory,
    "item_fingerprints": _run_item_fingerprints,
    "source_block_fts": _run_source_block_fts,
    "router_outcomes": _run_router_outcomes,
    "retrieval_intervention_outcomes": _run_retrieval_intervention_outcomes,
    "adaptive_difficulty": _run_adaptive_difficulty,
    "item_forecast_scores": _run_item_forecast_scores,
    "retrieval_fusion_posteriors": _run_retrieval_fusion_posteriors,
    "lesson_weight": _run_lesson_weight,
    "question_event_spans": _run_question_event_spans,
    "learner_text_gap_spans": _run_learner_text_gap_spans,
}


#: Guardrail (keep): at most this many replayer passes per rebuild when the
#: recurrence group map learner replay read changes under it (rebuild-
#: equivalence Codex review F3). A changed map re-runs the passes; one more
#: change after the last pass still restamps the projection on its inputs.
#: Not a model parameter: it bounds rebuild cost, and a group map that moves
#: three times in one rebuild is a builder defect, not a learner state.
MAX_RECURRENCE_RECONCILIATION_PASSES = 3


def _run_replayers(context: _ReplayContext) -> list[ReplayerResult]:
    return [_RUNNERS[spec.name](spec, context) for spec in DERIVED_STATE_REPLAYERS]


def _reconcile_recurrence_groups(context: _ReplayContext) -> bool:
    """Refresh the recurrence projection on the inputs learner replay left.

    A no-op (a few counter queries) when the input fingerprint is unchanged.
    Returns whether the group map in force changed, i.e. whether learner
    replay read a map that is no longer the vault's.
    """

    from learnloop.substrate.recurrence_groups import active_group_map, refresh_recurrence_groups

    repository = context.repository
    group_map = active_group_map(context.vault, repository)
    report = refresh_recurrence_groups(context.vault, repository)
    if not report.get("rebuilt"):
        return False
    return active_group_map(context.vault, repository) != group_map


@atomic_repository_call
def rebuild_all_derived_state(
    vault: LoadedVault,
    repository: Repository,
    *,
    learning_object_ids: list[str] | None = None,
    clock: Clock | None = None,
    require_complete_attempt_coverage: bool = True,
) -> OrchestratedRebuildResult:
    """Run all registered replayers and append exactly one rebuild receipt.

    Registry validation happens before any write.  Attempt completeness is the
    union of explicit accounting returned by every replay unit.  A completeness
    failure is raised before the receipt is written. Every nested write and the
    receipt publish in one transaction; failed replay leaves live state intact.
    BEGIN IMMEDIATE prevents concurrent evidence writers during the replay.
    In WAL mode readers keep reading the last committed snapshot throughout;
    they are held only for the brief moment the commit publishes to the WAL
    index.
    """

    validate_replayer_registry()
    from learnloop.db.stores.input_captures import integrity_problems, validate_references
    from learnloop.db.stores.write_provenance import no_provenance_writes

    captured = vault.config.algorithms.algorithm_version in successors_from(DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION)
    # A projection cannot repair missing model input. Validate before any replay writer can append raw evidence.
    with repository.connection() as connection:
        validate_references(connection)
        for problem in integrity_problems(connection, at_tag=captured):
            logging.getLogger(__name__).warning("%s (run `learnloop doctor`)", problem)
    # From the capture tag on replay reproduces what live recorded: a text-write record or an input capture it
    # would append is refused (the integrity error names the live repair), never backfilled from today's rows.
    with no_provenance_writes(captured):
        return _rebuild_all_derived_state(vault, repository, learning_object_ids=learning_object_ids, clock=clock,
                                          require_complete_attempt_coverage=require_complete_attempt_coverage)


def _rebuild_all_derived_state(
    vault: LoadedVault,
    repository: Repository,
    *,
    learning_object_ids: list[str] | None,
    clock: Clock | None,
    require_complete_attempt_coverage: bool,
) -> OrchestratedRebuildResult:
    raw_attempts = repository.list_all_attempts()
    requested = set(learning_object_ids or ())
    raw_attempt_ids = {
        str(attempt["id"])
        for attempt in raw_attempts
        if not requested or str(attempt.get("learning_object_id")) in requested
    }
    context = _ReplayContext(vault, repository, learning_object_ids, clock)
    # The replayers clear these tables and learner replay walks the canonical
    # cache through earlier states, so every cell is rewritten; a cell that
    # ends as it was keeps the stamps it had (a stamp says when a value last
    # changed). Stale rows still go with the clears.
    stamps = repository.rebuild_stamp_snapshot(REBUILD_STAMPED_TABLES)
    results = _run_replayers(context)
    # Rebuild-equivalence Codex review F3: the recurrence groups are rebuilt
    # before learner replay (its normalization reads them), but learner replay
    # can append causal-hypothesis versions, which are recurrence inputs. The
    # rebuild finishes that reconciliation itself, so the rebuild right after
    # it changes nothing: the projection is refreshed when its inputs moved,
    # and the passes run again only when the group map learner replay read
    # changed with it.
    for _ in range(1, MAX_RECURRENCE_RECONCILIATION_PASSES):
        if not _reconcile_recurrence_groups(context):
            break
        results = _run_replayers(context)
    else:
        _reconcile_recurrence_groups(context)
    repository.keep_unchanged_rebuild_stamps(stamps)

    accounted = {
        attempt_id
        for result in results
        for attempt_id in result.accounted_attempt_ids
    }
    unaccounted = sorted(raw_attempt_ids - accounted)
    if require_complete_attempt_coverage and unaccounted:
        raise ReplayCompletenessError(unaccounted)

    learning = context.learning_result
    if learning is None:  # pragma: no cover - registry validation/order guards this
        raise ReplayerRegistryError("learning_state replayer did not produce a result")

    # Receipt ownership stays centralized here.  The LO replay run from this
    # umbrella suppresses its own marker; direct callers of
    # ``rebuild_derived_state`` still record one.
    from learnloop.substrate.projection_switches import projection_switches
    from learnloop.substrate.canonical_projection import CANONICAL_PROJECTION_VERSION
    scope = "learning_object" if learning_object_ids else "all"
    marker_id = repository.record_derived_state_rebuild(
        scope=scope,
        learning_object_ids=list(learning.learning_object_ids),
        algorithm_version=vault.config.algorithms.algorithm_version,
        rebuilt_learning_objects=learning.rebuilt_learning_objects,
        replayed_attempts=learning.replayed_attempts,
        canonical_projection_version=CANONICAL_PROJECTION_VERSION,
        coverage_denominator_version=coverage_denominator_version(vault, repository),
        # Router objective RO1 (spec §5.5): the switches this replay derived
        # persisted state under, the projection's defaults snapshot doctor reads.
        projection_switches=projection_switches(vault.config),
        clock=clock,
    )
    return OrchestratedRebuildResult(
        algorithm_version=vault.config.algorithms.algorithm_version,
        rebuilt_learning_objects=learning.rebuilt_learning_objects,
        replayed_attempts=learning.replayed_attempts,
        learning_object_ids=list(learning.learning_object_ids),
        raw_attempts=len(raw_attempt_ids),
        accounted_attempt_ids=sorted(accounted & raw_attempt_ids),
        unaccounted_attempt_ids=unaccounted,
        replayers=tuple(results),
        marker_id=marker_id,
    )


def rebuild_live_derived_state(
    vault: LoadedVault,
    repository: Repository,
    *,
    learning_object_ids: list[str] | None = None,
    clock: Clock | None = None,
) -> OrchestratedRebuildResult:
    """Rebuild a vault's live database, then truncate the WAL it grew.

    A whole-vault rebuild rewrites every derived table in one transaction, so
    its ``-wal`` grows to roughly the size of those tables.  The checkpoint runs
    after the rebuild has committed and is best effort (see
    :mod:`learnloop.db.checkpoint`).
    """

    result = rebuild_all_derived_state(
        vault,
        repository,
        learning_object_ids=learning_object_ids,
        clock=clock,
    )
    checkpoint_wal(repository.sqlite_path, reason="live_rebuild")
    return result


# The proposal and CLI call this concept "rebuild-derived-state".  Keep a
# concise domain alias while retaining the explicit name above in Python APIs.
rebuild_derived_state_umbrella = rebuild_all_derived_state


__all__ = [
    "DERIVED_STATE_REPLAYERS",
    "REPLAYER_REGISTRY",
    "DerivedStateReplayer",
    "OrchestratedRebuildResult",
    "ReplayCompletenessError",
    "ReplayerRegistryError",
    "ReplayerResult",
    "derived_table_owners",
    "rebuild_all_derived_state",
    "rebuild_derived_state_umbrella",
    "rebuild_live_derived_state",
    "validate_replayer_registry",
]
