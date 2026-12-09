from __future__ import annotations

from dataclasses import dataclass

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.repositories import PracticeItemState, Repository
from learnloop.goals.goal_projection import resolve_goal_scope
from learnloop.algorithm_versions import mastery_seed_on
from learnloop.learner.mastery import initial_mastery_state_for_learning_object
from learnloop.learner.mastery_seed import materialize_mastery
from learnloop.vault.hashes import practice_item_hash
from learnloop.vault.models import LoadedVault


@dataclass(frozen=True)
class StateSyncResult:
    practice_item_states_created: int = 0
    practice_item_states_updated: int = 0
    practice_item_states_deactivated: int = 0
    mastery_states_created: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "practice_item_states_created": self.practice_item_states_created,
            "practice_item_states_updated": self.practice_item_states_updated,
            "practice_item_states_deactivated": self.practice_item_states_deactivated,
            "mastery_states_created": self.mastery_states_created,
        }


def practice_item_activatable(
    item_id: str,
    item,
    *,
    review_parked: set[str],
    measurement_superseded: set[str],
    state=None,
    generated_probe_closed: frozenset[str] = frozenset(),
) -> bool:
    """The one lifecycle gate shared by full and incremental vault sync.

    ``state`` is the item's existing ``PracticeItemState`` row, when the caller
    holds one: an administered ``diagnostic_probe`` surface is single-use, so a
    sync must never force-reactivate it after attempt recording retired it.
    """

    if getattr(item, "status", "active") != "active":
        return False
    if (
        item.practice_mode == "diagnostic_probe"
        and state is not None
        and state.last_attempt_at is not None
    ):
        return False
    # FG1 §4.2: a generated probe the ledger closed is never reactivated, attempt or no
    # attempt, and it persists after a rollback.
    if item_id in generated_probe_closed:
        return False
    return (
        item_id not in review_parked
        and item_id not in measurement_superseded
        and item.practice_mode != "diagnostic_microprobe"
    )


def reconcile_practice_item_state(
    repository: Repository,
    item_id: str,
    item,
    *,
    state: PracticeItemState | None,
    review_parked: set[str],
    measurement_superseded: set[str],
    content_hash: str | None = None,
    generated_probe_closed: frozenset[str] | None = None,
    clock: Clock | None = None,
) -> tuple[str, bool]:
    """Bring one item's ``active`` flag and content hash in line with its YAML.

    Returns ``(outcome, active)``, where outcome is ``"created"``, ``"updated"``
    or ``"unchanged"``.

    Mobile PR-2: content sync writes ``active`` and ``content_hash`` and never
    the scheduling fields. ``state``, ``review_parked`` and
    ``measurement_superseded`` are the caller's snapshots, and another process
    (the desktop sidecar, the phone host, the TUI) can commit an attempt, a
    measurement correction or a review parking after they were read; writing
    the snapshot's difficulty, stability, retrievability, due date and
    last-attempt time back would erase an attempt.

    The snapshots only say whether a write may be needed. When one is, the
    decision is taken again inside one ``BEGIN IMMEDIATE`` transaction from the
    row and the lifecycle tables as they stand under the write lock, and
    written in that same transaction (Codex review F1/F2): nothing can commit
    between the reads the decision uses and the write, so a probe an attempt
    retired, a superseded original or a parked instance is never reactivated
    from stale inputs. A missing row is inserted, an existing one gets only the
    two content columns.
    """

    if content_hash is None:
        content_hash = practice_item_hash(item)
    if generated_probe_closed is None:
        from learnloop.followup_serve.identity import closed_probe_ids

        generated_probe_closed = closed_probe_ids(repository)
    active = practice_item_activatable(
        item_id,
        item,
        review_parked=review_parked,
        measurement_superseded=measurement_superseded,
        state=state,
        generated_probe_closed=generated_probe_closed,
    )
    if state is not None and state.active == active and state.content_hash == content_hash:
        # Nothing to write by the snapshot. A change committed since then is
        # its writer's to reconcile; skipping a write cannot reactivate anything.
        return "unchanged", active

    from learnloop.diagnosis.probe_instance_generation import pending_review_instance_ids
    from learnloop.followup_serve.identity import closed_probe_ids

    with repository.atomic():
        current = repository.practice_item_state(item_id)
        active = practice_item_activatable(
            item_id,
            item,
            review_parked=pending_review_instance_ids(repository),
            measurement_superseded=repository.superseded_measurement_item_ids(),
            state=current,
            generated_probe_closed=closed_probe_ids(repository),
        )
        if current is None:
            repository.initialize_practice_item_state(
                item_id, content_hash=content_hash, active=active, clock=clock
            )
            return "created", active
        if current.active == active and current.content_hash == content_hash:
            return "unchanged", active
        repository.update_practice_item_content_state(
            item_id, active=active, content_hash=content_hash, clock=clock
        )
        return "updated", active


def sync_vault_state(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None = None,
    practice_items: bool = True,
) -> StateSyncResult:
    """Reconcile YAML-owned entities with derived SQLite rows.

    The MVP policy for Practice Item content-hash changes is conservative:
    refresh the hash and reactivate the item, while preserving existing FSRS
    memory state until replay/content-event machinery exists. Preserving means
    not writing it at all (mobile PR-2): every write below touches only
    ``active`` and ``content_hash``, so an attempt that commits in another
    process while this sync runs keeps its scheduling fields.

    ``practice_items`` False reconciles only learning-object state: for a caller that wrote no item (a topic's
    creation), so its load, which may have caught an item file mid-save, never deactivates or rewrites an item.
    """

    created_items = 0
    updated_items = 0
    deactivated_items = 0
    created_mastery = 0

    item_states = repository.practice_item_states() if practice_items else {}
    now = utc_now_iso(clock)
    live_item_ids = set(vault.practice_items)
    # Generated probe instances parked behind instance review (§10) and
    # ephemeral dialogue-turn instances (§8.1) stay inactive; a routine sync
    # must not force-reactivate them into ordinary practice.
    from learnloop.diagnosis.probe_instance_generation import pending_review_instance_ids

    review_parked = pending_review_instance_ids(repository)
    measurement_superseded = repository.superseded_measurement_item_ids()

    for item_id, item in (vault.practice_items.items() if practice_items else ()):
        outcome, _active = reconcile_practice_item_state(
            repository,
            item_id,
            item,
            state=item_states.get(item_id),
            review_parked=review_parked,
            measurement_superseded=measurement_superseded,
            clock=clock,
        )
        if outcome == "created":
            created_items += 1
        elif outcome == "updated":
            updated_items += 1

    for item_id, state in item_states.items():
        if item_id in live_item_ids or not state.active:
            continue
        # The item left the vault: only the flag flips (mobile PR-2), so the
        # row keeps whatever scheduling state is on it now, not the snapshot's.
        repository.set_practice_item_active(item_id, active=False, clock=clock)
        deactivated_items += 1

    mastery_states = repository.mastery_states()
    record_seeds = mastery_seed_on(vault.config)
    for learning_object_id, learning_object in vault.learning_objects.items():
        if learning_object_id in mastery_states:
            continue
        if record_seeds:
            # mvp-0.67: the row and the claims its seed read, in one transaction.
            created_mastery += int(materialize_mastery(vault, repository, learning_object_id, now))
            continue
        repository.upsert_mastery_state(
            initial_mastery_state_for_learning_object(vault, repository, learning_object_id, now)
        )
        created_mastery += 1

    # Learner field F2 (mvp-0.11, kill switch placement.enabled): no opening
    # probe per new LO. New material starts as learning instead; diagnosis
    # opens only when a wrong answer leaves a real choice of repair.
    from learnloop.placement.state import initial_probes_enabled

    if initial_probes_enabled(vault):
        _enter_initial_probes(vault, repository, clock=clock)

    # §6.5 periodic re-probe: persistently high uncertainty after a completed
    # episode re-enters probing with trigger `stale_uncertainty`.
    from learnloop.diagnosis.probe_episodes import enter_stale_uncertainty_reprobes

    enter_stale_uncertainty_reprobes(vault, repository, clock=clock)

    # P4 §14.2 audit L4/D8: the composed-selector telemetry time-box only fires if
    # something checks it at runtime. State sync is the per-decision maintenance hook, so
    # any open horizon past its box is retired here (a no-op when none is open or expired).
    from learnloop.scheduling.shadow_components import retire_expired_telemetry

    retire_expired_telemetry(repository, clock=clock)

    # Slice 2 T1: the recurrence-group projection follows the EFFECTIVE config
    # from vault open on, so `recurrence.enabled = false` (or a version below
    # the successor) empties it here, not only at the next normalization. A
    # no-op when nothing changed (cheap fingerprint) or the vault is inactive.
    from learnloop.substrate.recurrence_groups import refresh_recurrence_groups

    refresh_recurrence_groups(vault, repository)

    return StateSyncResult(
        practice_item_states_created=created_items,
        practice_item_states_updated=updated_items,
        practice_item_states_deactivated=deactivated_items,
        mastery_states_created=created_mastery,
    )


def _enter_initial_probes(
    vault: LoadedVault,
    repository: Repository,
    *,
    clock: Clock | None,
) -> None:
    """Open initial diagnostic episodes (probe redesign §5/§10).

    Legacy `lo_probe_state` is read-only history (Checkpoint 0): an LO that
    already carries a legacy phase or any episode never re-enters here. A
    missing local instrument parks the episode in `pending_items` with ONE
    deduplicated generation need — repeated syncs create nothing new, and the
    pending episode never blocks ordinary practice on the LO.
    """

    from learnloop.diagnosis.probe_episodes import enter_episode

    mastery_states = repository.mastery_states()
    # Explicit goal scope (no concept-edge expansion): an LO is in scope when any
    # active goal's resolved facet scope names it. Computed once per sync.
    goal_scope_los: set[str] = set()
    for goal in vault.goals:
        if goal.status != "active":
            continue
        goal_scope_los |= set(resolve_goal_scope(vault, goal, repository))
    for learning_object_id, learning_object in vault.learning_objects.items():
        if learning_object.status != "active":
            continue
        if repository.probe_state(learning_object_id) is not None:
            continue
        if repository.probe_episodes_for_learning_object(learning_object_id):
            continue
        mastery = mastery_states.get(learning_object_id)
        if mastery is not None and mastery.last_evidence_at is not None:
            continue
        if _has_active_local_item(vault, repository, learning_object_id) or learning_object_id in goal_scope_los:
            enter_episode(vault, repository, learning_object_id, trigger="initial", clock=clock)


def _has_active_local_item(vault: LoadedVault, repository: Repository, learning_object_id: str) -> bool:
    item_states = repository.practice_item_states()
    for item in vault.practice_items.values():
        if item.learning_object_id != learning_object_id:
            continue
        state = item_states.get(item.id)
        if state is None or state.active:
            return True
    return False
