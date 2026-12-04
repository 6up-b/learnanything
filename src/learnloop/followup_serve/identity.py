"""The one durable single-use identity of a generated probe (spec §4.2).

A generated probe is served once and never again, and it never becomes a practice
item. One identity and retirement rule governs every door: not a naming convention, and
not the generic ``codex_proposal`` origin.

* **Reserved** for its workflow until served: a selected id or a precommitted
  presentation is not exclusive across devices, so the claim is what decides.
* **Burned at first serve** by an atomic claim keyed to the item's revision, the surface
  and the presentation. The claim blocks any new administration and keeps that
  presentation's one valid submission; the presentation itself stays open, since ending
  it would make the submission fail. Generation, queue listing, plan prefetch and
  presentation commit never burn. A response lost after the server burned counts as
  burned: a server cannot prove pixels were displayed, so this errs toward never repeating.
* **Retired while unused** if its hypotheses close first, or the learner takes
  *Continue without it*.
* **Kept for history**: the item stays in the vault so attempts and replays resolve.

The ledger is append-only and read by replay and state sync; it persists after a rollback.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import hashlib
import json
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.followup_serve import delayed_access
from learnloop.db.repositories import Repository
from learnloop.db.stores import followup_serve as store

#: Why a door refuses a generated probe. Serving-exclusion code and sidecar error alike.
GENERATED_PROBE_CLOSED = "generated_probe_closed"
GENERATED_PROBE_RESERVED = "generated_probe_reserved"

SERVED = "served"
RETIRED = "retired"
#: Teacher TE2 (migration 248): a lesson's probe, reserved for its lesson until served (no workflow owns it).
LESSON_SOURCE = "lesson"
#: Teacher TE6 (migration 279): a lesson's generated delayed retention check, given this identity when its serve
#: publishes it (until then it is sealed and no item exists). No door opens it but its own Check once, on or after its
#: date (``scheduling.lesson_delayed.serve_refusal``), which burns it at first open.
LESSON_DELAYED_SOURCE = delayed_access.SOURCE
#: The sources no workflow owns that a door never opens: each is served only by its own lesson's path.
LESSON_OWNED_SOURCES = (LESSON_SOURCE, LESSON_DELAYED_SOURCE)

#: Who a machine admission receipt, and a withdrawal, say moved the candidate.
MACHINE_REVIEWER = "system:followup_machine_admission_v1"


def item_revision(payload: Mapping[str, Any]) -> str:
    """The content revision a claim is keyed to: the question as authored."""

    canonical = json.dumps(
        {key: payload.get(key) for key in ("prompt", "expected_answer", "grading_rubric")},
        sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _present(connection: Any) -> bool:
    return store.present(connection, "generated_probe_items")


def register(
    repository: Repository,
    *,
    practice_item_id: str,
    revision: str,
    source: str,
    workflow_id: str | None = None,
    probe_episode_id: str | None = None,
    clock: Clock | None = None,
) -> bool:
    """Give an item the identity, once, committed before its file exists (no crash publishes
    a question without it)."""

    with repository.atomic(), repository.connection() as connection:
        return store.insert_generated_probe(
            connection, practice_item_id=practice_item_id, item_revision=revision, source=source,
            workflow_id=workflow_id, probe_episode_id=probe_episode_id, at=utc_now_iso(clock),
        )


def is_generated_probe(repository: Repository, practice_item_id: str) -> bool:
    if not practice_item_id:
        return False
    with repository.connection() as connection:
        return _present(connection) and store.generated_probe(connection, practice_item_id) is not None


def source_of(repository: Repository, practice_item_id: str) -> str | None:
    """The identity's source (``workflow``, ``lesson``, ``lesson_delayed``...), or None for an item with none."""

    if not practice_item_id:
        return None
    with repository.connection() as connection:
        identity = store.generated_probe(connection, practice_item_id) if _present(connection) else None
    return str(identity["source"]) if identity is not None else None


def ids_of_source(repository: Repository, source: str) -> frozenset[str]:
    with repository.connection() as connection:
        if not _present(connection):
            return frozenset()
        return frozenset(str(row[0]) for row in connection.execute(
            "SELECT practice_item_id FROM generated_probe_items WHERE source = ?", (source,)))


def generated_probe_ids(repository: Repository) -> frozenset[str]:
    with repository.connection() as connection:
        return store.generated_probe_ids(connection) if _present(connection) else frozenset()


def closed_probe_ids(repository: Repository) -> frozenset[str]:
    """Every generated probe with a burn or a retirement."""

    with repository.connection() as connection:
        return store.closed_generated_probe_ids(connection) if _present(connection) else frozenset()


def retired_probe_ids(repository: Repository) -> frozenset[str]:
    with repository.connection() as connection:
        if not _present(connection):
            return frozenset()
        return frozenset(
            str(row[0]) for row in connection.execute(
                "SELECT practice_item_id FROM generated_probe_burns WHERE kind = 'retired'")
        )


@dataclass(frozen=True)
class Claim:
    """A first-serve claim's verdict."""

    granted: bool
    #: This serve opened the one administration (False: a re-open of it).
    first: bool
    reason: str | None = None
    burn: Mapping[str, Any] | None = None


def claim_serve(
    repository: Repository,
    practice_item_id: str,
    *,
    surface: str,
    presentation_id: str | None,
    workflow_id: str | None = None,
    reason: str = "first_serve",
    clock: Clock | None = None,
) -> Claim:
    """The atomic first-serve burn; an item with no identity needs no claim.

    ``presentation_id`` is the item's open presentation as the door read it, None when it
    has none. A re-open by the same surface and that same open presentation is the same
    administration (a remount, a restored session), still with its one valid submission.
    A burn made before any presentation was committed binds to the one committed next, and
    no presentation is never a wildcard: once any of the item's presentations was answered
    or ended, that administration is over. Anything else after a burn or a retirement is
    refused.
    """

    with repository.atomic(), repository.connection() as connection:
        if not _present(connection):
            return Claim(True, False)
        identity = store.generated_probe(connection, practice_item_id)
        if identity is None:
            return Claim(True, False)
        burns = store.burns_for_item(connection, practice_item_id)
        if RETIRED in burns and SERVED not in burns:
            return Claim(False, False, GENERATED_PROBE_CLOSED, burns[RETIRED])
        if SERVED in burns:
            burn = burns[SERVED]
            stored = burn.get("presentation_id")
            if stored is None:
                # The first door opened it before its presentation was committed.
                current = not store.administration_ended(connection, practice_item_id)
            else:
                current = stored == presentation_id
            if burn.get("surface") == surface and current and RETIRED not in burns:
                return Claim(True, False, None, burn)
            return Claim(False, False, GENERATED_PROBE_CLOSED, burn)
        store.insert_burn(
            connection, practice_item_id=practice_item_id, kind=SERVED, item_revision=str(identity["item_revision"]),
            reason=reason, surface=surface, presentation_id=presentation_id,
            workflow_id=workflow_id or identity.get("workflow_id"), at=utc_now_iso(clock),
        )
        return Claim(True, True, None, store.burns_for_item(connection, practice_item_id)[SERVED])


def retire(
    repository: Repository,
    practice_item_id: str,
    *,
    reason: str,
    workflow_id: str | None = None,
    clock: Clock | None = None,
) -> bool:
    """Close a generated probe for any further administration, and keep it for history.

    A served one keeps its open presentation's one submission until that presentation
    ends; the state row goes inactive so no door lists it.
    """

    with repository.atomic(), repository.connection() as connection:
        if not _present(connection):
            return False
        identity = store.generated_probe(connection, practice_item_id)
        if identity is None:
            return False
        inserted = store.insert_burn(
            connection, practice_item_id=practice_item_id, kind=RETIRED, item_revision=str(identity["item_revision"]),
            reason=reason, workflow_id=workflow_id or identity.get("workflow_id"), at=utc_now_iso(clock),
        )
    repository.set_practice_item_active(practice_item_id, active=False, clock=clock)
    return inserted


def withdraw(
    repository: Repository,
    practice_item_id: str,
    *,
    reason: str,
    workflow_id: str | None = None,
    clock: Clock | None = None,
) -> bool:
    """Everything that could still serve a generated probe, closed in one commit: it retires,
    its open presentations end, and its candidate stops being one, since serving accepts any
    ``active`` candidate and a live one blocks its factor's next question
    (``duplicate_instrument_class``). A crash leaves all of it for the next recovery or none.
    What retired already is still finished, so this can be called again."""

    if not is_generated_probe(repository, practice_item_id):
        return False
    with repository.atomic():
        retired = retire(repository, practice_item_id, reason=reason, workflow_id=workflow_id, clock=clock)
        while (presentation := repository.active_probe_presentation_for_item(practice_item_id)) is not None:
            repository.end_probe_presentation(presentation.id, end_reason="abandoned", clock=clock)
        with repository.connection() as connection:
            candidates = store.live_candidates_of_item(connection, practice_item_id)
        for candidate_id in candidates:
            repository.update_causal_probe_candidate(
                candidate_id, status="rejected", reviewer=MACHINE_REVIEWER, review_reason=reason, clock=clock,
            )
    return retired


def retire_unbound(repository: Repository, workflow_id: str, *, reason: str = "publication_interrupted",
                   keep: str | None = None, clock: Clock | None = None) -> list[str]:
    """What an interrupted run of this workflow published and never bound is withdrawn, unused,
    before the retry writes its own question or the workflow ends. One commit, so a crash here
    leaves it selected. ``keep`` is a question that was answered, whatever its ledger says."""

    with repository.atomic(), repository.connection() as connection:
        if not _present(connection):
            return []
        items = [item_id for item_id in store.unclosed_probes_of_workflow(connection, workflow_id) if item_id != keep]
        for item_id in items:
            withdraw(repository, item_id, reason=reason, workflow_id=workflow_id, clock=clock)
    return items


def door_refusal(repository: Repository, practice_item_id: str, *, workflow_id: str | None = None) -> str | None:
    """Why a door may not open this generated probe now, or None. Reads only, never burns.

    ``workflow_id`` is the door's own claim to it: a probe stays reserved for its
    workflow until it is served.
    """

    with repository.connection() as connection:
        if not _present(connection):
            return None
        identity = store.generated_probe(connection, practice_item_id)
        if identity is None:
            return None
        burns = store.burns_for_item(connection, practice_item_id)
    if burns:
        return GENERATED_PROBE_CLOSED
    owner = identity.get("workflow_id")
    if owner is not None and workflow_id != owner:
        return GENERATED_PROBE_RESERVED
    if identity.get("source") in LESSON_OWNED_SOURCES:
        # Teacher TE2: reserved for its lesson, which serves it through its own ledger (never a door's). Teacher TE6:
        # a delayed check is reserved for its own Check once, which asks ``teacher.delayed_generated`` first.
        return GENERATED_PROBE_RESERVED
    return None


def served_surface(repository: Repository, practice_item_id: str) -> str | None:
    """The surface whose door burned this generated probe at its first serve, or None (unserved, or no identity).
    Mobile v2 V3: a probe served on one device is refused on the other (the claim keys the surface), so a door, a
    plan step or a list on the other device leaves it alone. Reads only."""

    with repository.connection() as connection:
        if not _present(connection) or store.generated_probe(connection, practice_item_id) is None:
            return None
        burn = store.burns_for_item(connection, practice_item_id).get(SERVED)
    return str(burn.get("surface")) if burn else None


def served_elsewhere(repository: Repository, practice_item_id: str, surface: str) -> bool:
    """Burned at its first serve by another surface's door: its one administration is that device's."""

    served = served_surface(repository, practice_item_id)
    return served is not None and served != surface


def door_sets(repository: Repository) -> tuple[frozenset[str], frozenset[str]]:
    """(closed, reserved): what every selector leaves out, read once.

    Reserved: unserved and owned by a workflow, which alone may open it, or a lesson's (teacher TE2), which only its
    lesson serves, or a lesson's delayed check (teacher TE6), which only its own due Check once serves.
    """

    with repository.connection() as connection:
        if not _present(connection):
            return frozenset(), frozenset()
        closed = store.closed_generated_probe_ids(connection)
        owned = frozenset(
            str(row[0]) for row in connection.execute(
                "SELECT practice_item_id FROM generated_probe_items WHERE workflow_id IS NOT NULL OR source IN (?, ?)",
                LESSON_OWNED_SOURCES)
        )
    return closed, owned - closed


def exclude_ids(repository: Repository, item_ids: Iterable[str]) -> set[str]:
    """The ones in ``item_ids`` that carry the identity."""

    known = generated_probe_ids(repository)
    return {str(value) for value in item_ids if str(value) in known}


def replay_inactive_ids(repository: Repository) -> frozenset[str]:
    """Rebuild replay: an item the ledger closed stays closed, attempt or no attempt."""

    return closed_probe_ids(repository)


__all__ = [
    "Claim", "GENERATED_PROBE_CLOSED", "GENERATED_PROBE_RESERVED", "LESSON_DELAYED_SOURCE", "LESSON_OWNED_SOURCES",
    "LESSON_SOURCE", "MACHINE_REVIEWER", "RETIRED", "SERVED",
    "claim_serve",
    "closed_probe_ids", "door_refusal", "door_sets", "exclude_ids", "generated_probe_ids", "is_generated_probe", "item_revision",
    "ids_of_source", "register", "replay_inactive_ids", "source_of", "retire", "retire_unbound", "retired_probe_ids", "served_elsewhere",
    "served_surface", "withdraw",
]
