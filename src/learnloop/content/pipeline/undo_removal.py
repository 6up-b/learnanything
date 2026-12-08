"""What a book's Undo removes of the coverage an append applied by itself (KX4, the orchestrator's Undo ruling).

An append's new coverage applies without a tap (``source_append.new_coverage_plan``), and the book's one-tap Undo is
its net. Before this module the Undo made learning objects dormant and questions inactive and left the concepts,
facets and blueprints in place, where a later append matched them and built on them. Now an Undo of an append
deletes what that append applied by itself when deleting is safe, and keeps the rest (the earlier behaviour) with its
reason, which the book card says.

Safe means both:

* **No learner evidence names it.** Every learner act and its receipts are written to a raw-ledger, receipt or
  compatibility table (``db.table_roles``: derived tables are rebuilt from those, workflow tables hold no evidence),
  so a scan of those tables for the entity's id finds any answer, grade, reveal, forecast, check or note about it.
  Six of them name new content because it was created, not because the learner did anything
  (:data:`CREATION_RECORDS`); they are left out of the scan. A practice item's scheduling row also counts once an
  attempt touched it. A match errs towards keeping: the id appears as a whole JSON string or a whole column value.
* **Nothing outside the removed set refers to it**: no other vault entity (learning objects of any book, questions,
  edges, goals, subjects, notes, error types, facets, source sets), no change waiting for a look that this Undo does
  not itself reject, and no source passage attached by another proposal.

Scope: only items the append's own ``ingest_auto_apply`` records name as applied (``facts["applied"]``). An item of
the same proposal the learner accepted is the learner's and keeps the Undo's earlier behaviour. Bootstrap builds are
not touched here (a later step can extend the removal to them).
"""

from __future__ import annotations

import json
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.repositories import Repository
from learnloop.ids import new_ulid
from learnloop.vault.loader import load_vault
from learnloop.vault.models import LoadedVault

#: The decision record of what an Undo removed and what it kept, per proposal.
INGEST_UNDO_REMOVAL = "ingest_undo_removal"

#: Removal order: what refers comes before what it refers to.
REMOVAL_ORDER = ("practice_item", "task_blueprint", "learning_object", "concept_edge", "facet", "concept")

#: Ledger and receipt tables that name new content because it was created, each with why that is not evidence.
CREATION_RECORDS: Mapping[str, str] = {
    "content_events": "the content's own apply and revert history",
    "entity_source_links": "the content's own source passages (one from another proposal keeps it, below)",
    "mastery_seed_inputs": "the prior a new learning object is seeded with when it is created",
    "derived_state_rebuilds": "the recalibration marker stamped when the content applied",
    "decision_records": "ingest's records of why the content applied",
    "model_call_receipts": ("the model answers that proposed the content (a model call about a learner's answer "
                            "leaves its evidence in the attempt and grading ledgers, which are scanned)"),
}

#: Why an item was kept, in the card's words.
KEPT_WORDS: Mapping[str, str] = {
    "has_answers": "it has your answers",
    "used_elsewhere": "other material uses it",
    "waiting_change": "a change waiting for your look uses it",
    "linked_source": "another source is attached to it",
    "topic_kept": "its topic is kept",
}


@dataclass
class UndoRemoval:
    """One proposal's Undo removal: the items removed and the items kept, each kept one with its reason."""

    proposal_id: str
    removed: list[dict[str, str]] = field(default_factory=list)
    kept: list[dict[str, str]] = field(default_factory=list)

    @property
    def removed_item_ids(self) -> list[str]:
        return [entry["ref"] for entry in self.removed]


def auto_applied_item_ids(repository: Repository, proposal_id: str) -> set[str]:
    """The proposal's items its ``ingest_auto_apply`` records name as applied without a tap."""

    from learnloop import provenance
    from learnloop.content.synthesis.source_set_synthesis import INGEST_AUTO_APPLY

    with repository.connection() as connection:
        records = provenance.read_naming(connection, proposal_id, kind=INGEST_AUTO_APPLY, limit=100)
    return {str(item_id) for record in records if record.chosen_ref == proposal_id
            for item_id in (record.facts or {}).get("applied") or ()}


def plan_removal(vault: LoadedVault, repository: Repository, proposal_id: str, *,
                 rejected_by_undo: Collection[str]) -> UndoRemoval:
    """What the Undo removes of ``proposal_id``'s auto-applied coverage, and what it keeps and why (pure but for
    reads). ``rejected_by_undo``: pending items anywhere that this Undo rejects, so they do not keep anything."""

    auto = auto_applied_item_ids(repository, proposal_id)
    candidates: dict[tuple[str, str], dict[str, Any]] = {}
    for item in repository.proposal_items(proposal_id):
        kind = item.get("item_type")
        if item["id"] not in auto or item.get("decision") != "accepted" or item.get("operation") != "create":
            continue
        if kind not in REMOVAL_ORDER:
            continue
        entity_id = _entity_id(item)
        if entity_id and _exists(vault, kind, entity_id, item):
            candidates[(kind, entity_id)] = item
    removal = UndoRemoval(proposal_id)
    if not candidates:
        return removal

    kept: dict[tuple[str, str], str] = {}
    answered = _with_learner_evidence(repository, {entity_id for _kind, entity_id in candidates})
    for key in candidates:
        if key[1] in answered:
            kept[key] = "has_answers"
    linked = _linked_elsewhere(repository, proposal_id, {entity_id for _kind, entity_id in candidates})
    for key in candidates:
        if key not in kept and key[1] in linked:
            kept[key] = "linked_source"
    waiting = _pending_texts(repository, rejected_by_undo)
    for key in candidates:
        if key not in kept and any(_names(text, key[1]) for text in waiting):
            kept[key] = "waiting_change"

    owners = _vault_texts(vault)
    changed = True
    while changed:
        changed = False
        removing = {key for key in candidates if key not in kept}
        for key in sorted(removing):
            owner_lo = _owning_learning_object(candidates[key])
            referring = {owner for owner, text in owners
                         if owner not in removing and owner != key and _names(text, key[1])}
            if (owner_lo is not None and ("learning_object", owner_lo) in kept) or (referring & set(kept)):
                kept[key] = "topic_kept"
            elif referring:
                kept[key] = "used_elsewhere"
            else:
                continue
            changed = True

    for key, item in sorted(candidates.items(), key=lambda pair: (REMOVAL_ORDER.index(pair[0][0]), pair[0][1])):
        entry = {"ref": item["id"], "entity_type": key[0], "entity_id": key[1]}
        if key in kept:
            removal.kept.append({**entry, "reason": kept[key]})
        else:
            removal.removed.append(entry)
    return removal


def execute_removal(root: Path, repository: Repository, removal: UndoRemoval, *, clock: Clock | None) -> None:
    """Delete what :func:`plan_removal` let through, in :data:`REMOVAL_ORDER`, then mark each item rejected with a
    content event, its own source passages removed, and the learner state synced. The caller holds the vault
    mutation lock."""

    from learnloop.substrate.state_sync import sync_vault_state
    from learnloop.vault.writer import (
        delete_concept,
        delete_concept_edge,
        delete_facet,
        delete_learning_object,
        delete_practice_item,
    )

    if not removal.removed:
        return
    deleters = {
        "practice_item": delete_practice_item, "learning_object": delete_learning_object,
        "concept_edge": delete_concept_edge, "facet": delete_facet, "concept": delete_concept,
    }
    for entry in removal.removed:
        kind, entity_id = entry["entity_type"], entry["entity_id"]
        if kind == "task_blueprint":
            continue  # it lives in its learning object's file, removed with it (a kept one keeps it)
        deleters[kind](root, entity_id)
        if kind == "learning_object":
            repository.reset_learning_object_derived_state(entity_id)
    now = utc_now_iso(clock)
    removed_ids = {entry["entity_id"] for entry in removal.removed}
    with repository.connection() as connection:
        link_ids = [row["id"] for row in connection.execute(
            f"SELECT id FROM entity_source_links WHERE patch_id = ? AND status != 'removed' "
            f"AND entity_id IN ({','.join('?' for _ in removed_ids)})",
            (removal.proposal_id, *sorted(removed_ids)),
        ).fetchall()]
    for link_id in link_ids:
        repository.mark_entity_source_link_status(link_id, status="removed", clock=clock)
    for entry in removal.removed:
        repository.reject_applied_proposal_item(entry["ref"], clock=clock, content_event={
            "id": new_ulid(), "event_type": "deactivated", "entity_type": entry["entity_type"],
            "entity_id": entry["entity_id"], "origin": "learner", "review_status": "rejected",
            "summary": f"removed by the book's Undo: {entry['entity_type']} {entry['entity_id']}", "created_at": now,
        })
    sync_vault_state(load_vault(root), repository, clock=clock)


def removal_record(removal: UndoRemoval, *, source_id: str) -> Any:
    """The decision record of one proposal's Undo removal (pure): what it removed, and what it kept and why."""

    from learnloop import provenance

    return provenance.DecisionRecord(
        kind=INGEST_UNDO_REMOVAL,
        status="chosen" if removal.removed else "deferred",
        subject_kind="source",
        subject_id=source_id,
        chosen_ref=provenance.ref(removal.proposal_id),
        decided_by="book_undo",
        rule="remove_unused_auto_applied",
        alternatives=tuple({"ref": entry["ref"], "lost_by": entry["reason"]} for entry in removal.kept),
        facts={"removed": [dict(entry) for entry in removal.removed], "kept": [dict(entry) for entry in removal.kept]},
    )


def kept_after_undo(repository: Repository, proposal_ids: Iterable[str]) -> list[dict[str, str]]:
    """What the latest Undo removal of each proposal kept (for the book card)."""

    from learnloop import provenance

    kept: list[dict[str, str]] = []
    with repository.connection() as connection:
        for proposal_id in proposal_ids:
            records = [record for record in provenance.read_naming(connection, proposal_id, kind=INGEST_UNDO_REMOVAL)
                       if record.chosen_ref == proposal_id]
            if records:
                kept.extend(dict(entry) for entry in (records[0].facts or {}).get("kept") or ())
    return kept


# --- reads -----------------------------------------------------------------------------------------------------


def _entity_id(item: Mapping[str, Any]) -> str:
    payload = item.get("edited_payload") or item.get("payload") or {}
    return str(payload.get("id") or "")


def _owning_learning_object(item: Mapping[str, Any]) -> str | None:
    if item.get("item_type") not in {"practice_item", "task_blueprint"}:
        return None
    payload = item.get("edited_payload") or item.get("payload") or {}
    return str(payload.get("learning_object_id") or "") or None


def _exists(vault: LoadedVault, kind: str, entity_id: str, item: Mapping[str, Any]) -> bool:
    if kind == "concept":
        return entity_id in vault.concepts
    if kind == "facet":
        return entity_id in vault.evidence_facets
    if kind == "learning_object":
        return entity_id in vault.learning_objects
    if kind == "practice_item":
        return entity_id in vault.practice_items
    if kind == "concept_edge":
        return any(edge.id == entity_id for edge in vault.edges)
    owner = vault.learning_objects.get(_owning_learning_object(item) or "")
    return owner is not None and any(blueprint.id == entity_id for blueprint in owner.blueprints)


def kept_title(vault: LoadedVault, entry: Mapping[str, str]) -> str:
    """A kept item's title as the vault has it now (a kept item stays in the vault)."""

    entity = {"concept": vault.concepts, "facet": vault.evidence_facets,
              "learning_object": vault.learning_objects}.get(entry["entity_type"], {}).get(entry["entity_id"])
    return str(getattr(entity, "title", None) or entry["entity_id"])


def _names(text: str, entity_id: str) -> bool:
    return json.dumps(entity_id) in text


def _vault_texts(vault: LoadedVault) -> list[tuple[tuple[str, str], str]]:
    """Every vault entity that can refer to another, as ``((kind, id), its JSON)``. A learning object carries its
    blueprints, so a blueprint is one with its learning object."""

    def dump(entity: Any) -> str:
        data = entity.model_dump(mode="json") if hasattr(entity, "model_dump") else entity
        return json.dumps(data, sort_keys=True, default=str)

    texts: list[tuple[tuple[str, str], str]] = []
    collections: dict[str, Mapping[str, Any]] = {
        "concept": vault.concepts, "learning_object": vault.learning_objects, "practice_item": vault.practice_items,
        "facet": vault.evidence_facets, "error_type": vault.error_types, "note": vault.notes,
        "subject": vault.subjects, "activity_family": vault.activity_families, "rubric": vault.default_rubrics,
    }
    for kind, entities in collections.items():
        texts.extend(((kind, str(entity_id)), dump(entity)) for entity_id, entity in entities.items())
    texts.extend((("concept_edge", edge.id), dump(edge)) for edge in vault.edges)
    texts.extend((("goal", goal.id), dump(goal)) for goal in vault.goals)
    texts.extend((("source_set", source_set.id), dump(source_set)) for source_set in vault.source_sets)
    return texts


def _pending_texts(repository: Repository, rejected_by_undo: Collection[str]) -> list[str]:
    with repository.connection() as connection:
        rows = connection.execute(
            "SELECT id, payload_json, edited_payload_json FROM proposed_patch_items WHERE decision = 'pending'"
        ).fetchall()
    return [f"{row['payload_json'] or ''} {row['edited_payload_json'] or ''}" for row in rows
            if row["id"] not in set(rejected_by_undo)]


def _linked_elsewhere(repository: Repository, proposal_id: str, entity_ids: Collection[str]) -> set[str]:
    """Entities a source passage of another proposal (or of none) is attached to."""

    if not entity_ids:
        return set()
    with repository.connection() as connection:
        rows = connection.execute(
            f"SELECT DISTINCT entity_id FROM entity_source_links WHERE status != 'removed' "
            f"AND (patch_id IS NULL OR patch_id != ?) AND entity_id IN ({','.join('?' for _ in entity_ids)})",
            (proposal_id, *sorted(entity_ids)),
        ).fetchall()
    return {str(row["entity_id"]) for row in rows}


def _with_learner_evidence(repository: Repository, entity_ids: Collection[str]) -> set[str]:
    """The ids any learner evidence names (module docstring: what is scanned, and why that is complete)."""

    from learnloop.db.table_roles import TableRole, role_for_table, user_table_names

    ids = sorted(set(entity_ids))
    found: set[str] = set()
    if not ids:
        return found
    evidence_roles = {TableRole.RAW_LEDGER, TableRole.RECEIPT, TableRole.COMPAT}
    with repository.connection() as connection:
        for table in sorted(user_table_names(connection)):
            if table in CREATION_RECORDS:
                continue
            try:
                role = role_for_table(table)
            except KeyError:
                role = TableRole.RAW_LEDGER  # an unclassified table is scanned: it errs towards keeping
            if role not in evidence_roles:
                continue
            columns = [row["name"] for row in connection.execute(f'PRAGMA table_info("{table}")').fetchall()
                       if str(row["type"] or "").upper() in {"", "TEXT"}]
            for column in columns:
                left = [entity_id for entity_id in ids if entity_id not in found]
                if not left:
                    break
                quoted = [json.dumps(entity_id) for entity_id in left]
                where = " OR ".join([f'"{column}" IN ({",".join("?" for _ in left)})',
                                     *(f'instr("{column}", ?) > 0' for _ in quoted)])
                for (value,) in connection.execute(f'SELECT "{column}" FROM "{table}" WHERE {where}',
                                                   (*left, *quoted)):
                    found.update(entity_id for entity_id in left
                                 if value == entity_id or json.dumps(entity_id) in str(value))
                    if found.issuperset(left):
                        break
        state_rows = connection.execute(
            f"SELECT practice_item_id FROM practice_item_state WHERE last_attempt_at IS NOT NULL "
            f"AND practice_item_id IN ({','.join('?' for _ in ids)})", ids,
        ).fetchall()
    found.update(str(row["practice_item_id"]) for row in state_rows)
    return found
