"""Which seed a learning object's mastery starts from (mvp-0.67, the mastery seed a topic started from is recorded and
replayed).

Below the tag nothing is recorded: replay seeds a practised learning object from the claims made before its first
attempt and an attempt-free one from the claims in force at rebuild time, as the predecessor did. At the tag:

* the writer that first persists a learning object's mastery records every claim its seed considered, in the same
  transaction (``captured_at_materialization``): vault sync (:func:`materialize_mastery`), an attempt applied to a
  learning object without a row (:func:`attempt_seed_capture`) and a live re-anchoring claim on one
  (``mastery._reanchor_in_transaction``);
* replay and the attempt-free rebuild seed from the record and then apply only the re-anchoring claims made after it,
  so a claim that does not re-anchor (a changed starting level, a manual claim) reaches no row materialized before it,
  live or rebuilt;
* a learning object without a record is seeded the predecessor's way. The mvp-0.67 upgrade froze that seeding for
  every learning object it found (``legacy_reconstructed``); the rows stay and are read as recorded, and the upgrade's
  own code left with the second version floor.

The seed itself stays pure (``mastery.seed_for_learning_object``): asking for a hypothetical prior records nothing.
"""

from __future__ import annotations


from learnloop.algorithm_versions import mastery_seed_on
from learnloop.db.mastery_seed_inputs import MasterySeedInputs
from learnloop.db.repositories import Repository
from learnloop.learner.mastery import (
    MasterySeed,
    live_seed_inputs,
    recorded_seed_state,
    seed_for_learning_object,
)
from learnloop.vault.models import LoadedVault

def recorded_seed_for_replay(vault: LoadedVault, repository: Repository, learning_object_id: str) -> MasterySeedInputs | None:
    """The seed recorded for a replayed learning object (None below the tag, or where none was recorded)."""

    if not mastery_seed_on(vault.config):
        return None
    return repository.mastery_seed_inputs(learning_object_id)


def materialize_mastery(vault: LoadedVault, repository: Repository, learning_object_id: str, now_iso: str) -> bool:
    """Vault sync's first persistence of a learning object's mastery at the tag; whether it wrote a row.

    One transaction re-reads the row (another process may have materialized it since the caller's snapshot), seeds,
    writes the row and records the seed, so a death between them leaves neither. A record already standing (its row
    lost: nothing live deletes one outside a rebuild's own transaction) is the seed, not a new reading."""

    with repository.atomic():
        if repository.mastery_state(learning_object_id) is not None:
            return False
        recorded = repository.mastery_seed_inputs(learning_object_id)
        if recorded is not None:
            repository.upsert_mastery_state(recorded_seed_state(vault, recorded, now_iso))
            return True
        seed = seed_for_learning_object(vault, repository, learning_object_id, now_iso)
        repository.upsert_mastery_state(seed.state)
        inputs = live_seed_inputs(vault, learning_object_id, seed, materialized_at=now_iso)
        if inputs is not None:
            repository.record_mastery_seed_inputs(inputs, recorded_at=now_iso)
        return True


def attempt_seed_capture(
    vault: LoadedVault, learning_object_id: str, seed: MasterySeed | None, *, replay: bool, now_iso: str
) -> MasterySeedInputs | None:
    """The seed record an attempt's own write carries: the seed its prior was built from when its learning object had
    no row (a live application at the tag); None otherwise. On replay nothing is recorded."""

    if seed is None or replay:
        return None
    return live_seed_inputs(vault, learning_object_id, seed, materialized_at=now_iso)


__all__ = [
    "attempt_seed_capture",
    "materialize_mastery",
    "recorded_seed_for_replay",
]
