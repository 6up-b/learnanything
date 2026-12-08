from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from learnloop.clock import Clock, utc_now_iso
from learnloop.content.facet_identity import authority
from learnloop.db.repositories import Repository
from learnloop.vault.repository import vault_repository
from learnloop.ids import new_ulid, snake_case
from learnloop.substrate.state_sync import sync_vault_state
from learnloop.ops.vault_lock import vault_mutation_lock
from learnloop.vault.loader import load_vault
from learnloop.vault.models import EvidenceFacet, LoadedVault
from learnloop.vault.paths import VaultPaths
from learnloop.vault.required_method import rewrites_decided_statement
from learnloop.vault.writer import (
    delete_concept,
    delete_concept_edge,
    upsert_concept,
    upsert_concept_edge,
    upsert_error_type,
    upsert_facet,
    upsert_learning_object,
    upsert_practice_item,
)

class PatchApplicationError(ValueError):
    pass


class OutstandingApplyIntentError(PatchApplicationError):
    """An earlier apply is pending or conflicted, so no accept or undo may
    build on the vault (K3.5; D-10 for undo).

    ``intents`` holds ``{id, status, proposed_patch_id, paths}`` per outstanding
    intent (``paths``: the conflicted files, empty for a pending one).
    ``action`` names what was refused in the message ("accept", "undo").
    """

    def __init__(self, intents: list[dict[str, Any]], *, action: str = "accept") -> None:
        self.intents = [
            {
                "id": intent["id"],
                "status": intent["status"],
                "proposed_patch_id": intent["proposed_patch_id"],
                "paths": [conflict["rel_path"] for conflict in intent.get("conflicts") or []],
            }
            for intent in intents
        ]
        first = self.intents[0]
        if first["status"] == "conflicted":
            advice = (
                f"stopped because {', '.join(first['paths']) or 'its files'} changed since; settle it from "
                "Maintain (Keep the files as they are)"
            )
        else:
            advice = "is still mid-flight; reopen the vault or run `learnloop doctor --fix-state` to finish it"
        super().__init__(f"Refusing to {action}: an earlier apply (intent {first['id']}) {advice}")


def refuse_while_an_apply_is_outstanding(repository: Repository, *, action: str) -> None:
    """Raise :class:`OutstandingApplyIntentError` while an intent is pending or conflicted."""

    outstanding = repository.outstanding_apply_intents()
    if outstanding:
        raise OutstandingApplyIntentError(outstanding, action=action)


def refuse_while_an_apply_names_items(
    repository: Repository, patch_id: str, item_ids: list[str] | None, *, action: str
) -> None:
    """Raise :class:`OutstandingApplyIntentError` when an outstanding intent
    names any of ``item_ids`` (every item of ``patch_id`` when ``None``).

    A pending item an intent names is applied by recovery from the intent's
    frozen plan, so changing the item underneath it (edit, validation refresh)
    would leave the inbox showing something other than what was written.
    """

    named = [
        intent
        for intent in repository.outstanding_apply_intents()
        if intent["proposed_patch_id"] == patch_id
        and (item_ids is None or set(item_ids) & set(intent["item_ids"]))
    ]
    if named:
        raise OutstandingApplyIntentError(named, action=action)


@dataclass(frozen=True)
class CompiledPatch:
    proposal_item_id: str
    entity_type: str
    entity_id: str
    subject: str | None
    event_type: str
    summary: str
    apply: Callable[[Path, Clock | None], Path | None]
    # Specialized additive item types (§10.2 provenance_link / notation_mapping /
    # source_conflict) write a DB table row, NOT the target LO YAML. ``apply`` is a
    # no-op for them; the write-ahead protocol carries this side effect in the
    # durable intent and performs it idempotently at apply/recovery time.
    db_side_effect: dict[str, Any] | None = None
    # The payload whose ``provenance.source_refs`` become entity_source_links
    # rows, when it is not the proposal payload itself (a facet write records
    # the refs the meaning-authority check validated, not the raw payload's).
    link_payload: dict[str, Any] | None = None


@dataclass(frozen=True)
class PatchApplyResult:
    applied_count: int
    change_batch_ids: list[str]
    #: The proposal items this apply accepted, in apply order.
    applied_item_ids: list[str] = field(default_factory=list)


def apply_accepted_items(
    root: Path,
    patch_id: str,
    item_ids: list[str] | None = None,
    *,
    clock: Clock | None = None,
    admit: Callable[[LoadedVault, list[dict[str, Any]]], list[str]] | None = None,
) -> PatchApplyResult:
    """Accept a dependency-closed set of proposal items as one logical transaction.

    Runs under the cross-process vault mutation lock (§8.2), which serializes the
    accept-time lock/target recheck, YAML mutation, derived-state sync, and
    proposal decision. Application itself uses the write-ahead protocol
    (``learnloop.content.proposals.apply_protocol``, §10.2): a durable intent
    commits to SQLite first,
    YAML is staged/fsynced/atomically renamed, then the intent is marked applied —
    so a crash mid-flight is completed by recovery at the next sidecar bind or
    ``doctor --fix-state``. While an earlier intent is pending or conflicted it
    refuses with :class:`OutstandingApplyIntentError` (K3.5).

    ``admit`` (an apply nobody tapped: an append's new coverage) decides again
    under the lock, on one snapshot: the vault and the proposal's pending rows,
    both read there (an edit of a pending row takes the same lock, so the rows
    it judges are the rows compiled). It returns the ids to apply, a subset of
    ``item_ids`` (none: nothing applies), and the apply stages exactly those
    rows against that vault. A create whose id another writer took since it was
    planned, or that a learner's edit gave an existing id, is left out there,
    never staged over the existing entity. The result names what applied.
    """

    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    # The span-support check's Decider requests go out before the lock
    # (review F1): no network call holds the lock other writers wait for.
    span_verdicts = _ask_span_support(vault, repository, patch_id, item_ids, clock)
    with vault_mutation_lock(vault.root, purpose="proposal_accept"):
        requested = None
        if admit is not None:
            vault = load_vault(root)
            snapshot = repository.pending_proposal_items(patch_id, None)
            allowed = set(item_ids or ())
            admitted = set(admit(vault, snapshot)) & allowed
            requested = [row for row in snapshot if row["id"] in admitted]
            if not requested:
                return PatchApplyResult(applied_count=0, change_batch_ids=[])
            item_ids = [row["id"] for row in requested]
        return _apply_accepted_locked(vault, repository, patch_id, item_ids, clock, span_verdicts=span_verdicts,
                                      requested=requested)


def _ask_span_support(
    vault: LoadedVault, repository: Repository, patch_id: str, item_ids: list[str] | None, clock: Clock | None,
) -> dict[str, dict[str, Any]]:
    """Each facet item's span-support verdict, asked before the vault lock, by input hash (review F1).

    A dry staging of the acceptance (no lock held; it writes nothing but the
    checks' own ``judgment_ledger`` rows) asks the Decider each check the
    compile would ask. Under the lock the compile only looks the verdicts up:
    a check whose input changed meanwhile, or one this pass never reached,
    finds none and its reword waits for the owner's confirm. A refusal here
    is left to the locked apply, which raises it again.
    """

    from learnloop.ai.errors import AIInterrupted
    from learnloop.decider_judgments import enabled

    asked: dict[str, dict[str, Any]] = {}
    if not (enabled(vault.config, "facet_span_support") and authority.meaning_policy(vault.config).hold_unsupported):
        return asked
    requested = repository.pending_proposal_items(patch_id, item_ids)
    if not any(item.get("item_type") == "facet" for item in requested):
        return asked
    if any(item["validation_status"] == "invalid" for item in requested):
        return asked
    from learnloop.content.proposals.apply_protocol import compute_dependency_closure, stage_target_contents

    try:
        ordered_ids, _blocked = compute_dependency_closure(repository, requested)
        by_id = {item["id"]: item for item in requested}
        ordered = [by_id[item_id] for item_id in ordered_ids]
        if not any(item.get("item_type") == "facet" for item in ordered):
            return asked
        _accept_time_rechecks(vault, repository, ordered)
        stage_target_contents(
            vault.root, vault, ordered, _proposal_origin(repository, patch_id), patch_id, clock=clock,
            facet_authority=authority.ProposalAuthority.for_proposal(vault, repository, patch_id, record=asked),
        )
    except AIInterrupted:
        raise  # a cancellation stops the acceptance
    except Exception:  # noqa: BLE001 - the locked apply raises the same refusal itself
        pass
    return asked


def _apply_accepted_locked(
    vault: LoadedVault,
    repository: Repository,
    patch_id: str,
    item_ids: list[str] | None,
    clock: Clock | None,
    *,
    span_verdicts: Mapping[str, Mapping[str, Any]] | None = None,
    requested: list[dict[str, Any]] | None = None,
) -> PatchApplyResult:
    """``requested``: the pending rows to apply, already read under this lock (an ``admit`` snapshot); otherwise
    they are read here."""

    from learnloop.content.proposals.apply_protocol import (
        ApplyTargetConflict,
        compute_dependency_closure,
        materialize_targets,
        perform_db_effects,
        stage_target_contents,
    )

    # An earlier apply left pending (mid-flight) or conflicted means the vault
    # may be half-applied: nothing builds on it until that intent is settled
    # (K3.5; the sidecar recovers pending intents at every bind).
    refuse_while_an_apply_is_outstanding(repository, action="accept")

    if requested is None:
        requested = repository.pending_proposal_items(patch_id, item_ids)
    for item in requested:
        if item["validation_status"] == "invalid":
            raise PatchApplicationError(f"Proposal item {item['id']} is invalid and cannot be accepted")

    origin = _proposal_origin(repository, patch_id)
    ordered_ids, blocked = compute_dependency_closure(repository, requested)

    # A dependent with a rejected/unaccepted prerequisite is blocked, never
    # partially applied (§10.2). Applyable items are marked ready.
    for item_id, reason in blocked.items():
        repository.set_proposal_item_dependency_status(
            item_id, dependency_status="blocked", block_reason=reason
        )
    for item_id in ordered_ids:
        repository.set_proposal_item_dependency_status(item_id, dependency_status="ready")

    requested_by_id = {item["id"]: item for item in requested}
    ordered_items = [requested_by_id[item_id] for item_id in ordered_ids]

    # Accept-time refusal: an update/deactivate whose target changed after
    # synthesis, or whose learning object gained attempts since (the one lock
    # left after facet locks were removed), is refused while holding the
    # mutation lock (§8.2 enforcement 3).
    _accept_time_rechecks(vault, repository, ordered_items)

    if not ordered_items:
        return PatchApplyResult(applied_count=0, change_batch_ids=[])

    # Facet meaning is checked once, at the chokepoint (Codex verification of
    # F6): each facet item's compile judges its citations, resolved in the
    # proposal's own source set, and the staged registry may change no facet's
    # meaning that a checked item did not write.
    # Under the lock the span-support check only looks up the verdicts asked
    # before it (review F1): it never sends a request here.
    facet_authority = authority.ProposalAuthority.for_proposal(
        vault, repository, patch_id, asked=span_verdicts if span_verdicts is not None else {},
    )
    targets, db_plan = stage_target_contents(
        vault.root, vault, ordered_items, origin, patch_id, clock=clock, facet_authority=facet_authority,
    )
    try:
        authority.verify_registry_transition(
            VaultPaths(vault.root, vault.config), targets, checked=facet_authority.checked,
        )
    except authority.FacetAuthorityError as exc:
        raise PatchApplicationError(f"Refusing to apply proposal {patch_id}: {exc}") from exc
    # 1. Durable intent commits FIRST (closure + target contents/hashes + DB plan).
    intent_id = repository.insert_apply_intent(
        proposed_patch_id=patch_id,
        item_ids=ordered_ids,
        targets=targets,
        db_plan=db_plan,
        clock=clock,
    )
    # 2. Stage/fsync/atomic-rename the YAML into place. Every target still holds
    # the pre-image staging read (both ran under this lock); a writer that
    # bypassed the lock is caught before any file is written, and the intent,
    # having written nothing, is rolled back (K3.5).
    try:
        materialize_targets(vault.root, targets)
    except ApplyTargetConflict as exc:
        repository.mark_apply_intent_rolled_back(intent_id, clock=clock)
        raise PatchApplicationError(
            f"Refusing to apply proposal {patch_id}: a file {exc}; nothing was written, try again"
        ) from exc
    # 3. Derived-state sync + DB side effects + the content recalibration, then
    # mark the intent applied last, so recovery redoes everything after a crash
    # anywhere before the mark (crash windows W2-W6).
    vault_after = load_vault(vault.root)
    sync_vault_state(vault_after, repository, clock=clock)
    change_batch_ids = perform_db_effects(repository, db_plan, clock=clock)
    recalibrate_applied_content(vault_after, repository, ordered_items, clock=clock)
    repository.mark_apply_intent_applied(intent_id, clock=clock)
    return PatchApplyResult(applied_count=len(ordered_items), change_batch_ids=change_batch_ids,
                            applied_item_ids=list(ordered_ids))


def applied_content_learning_object_ids(items: list[dict[str, Any]]) -> list[str]:
    """The learning objects whose LO or blueprint content an applied closure changed."""

    return sorted(
        {
            str(
                item.get("target_entity_id")
                or (item.get("payload") or {}).get("learning_object_id")
                or (item.get("payload") or {}).get("id")
                or ""
            )
            for item in items
            if item.get("item_type") in {"learning_object", "task_blueprint"}
        }
        - {""}
    )


def recalibrate_applied_content(
    vault_after: LoadedVault, repository: Repository, items: list[dict[str, Any]], *, clock: Clock | None
) -> None:
    """Stamp the recalibration boundary at an apply that changed LO or blueprint content.

    Applying LO/blueprint content moves the vault-wide contract frontier, and
    the coverage-denominator boundary must be stamped AT the change (one
    marker, correct time, correct attribution) rather than armed for the next
    unrelated rebuild to narrate. Content-addressed version: an apply that
    changes no frontier cells re-stamps the same value and emits nothing. The
    apply and its recovery (``apply_protocol.complete_apply_intent``) both run
    this before marking the intent applied, so a crash between the two is
    recovered whole (crash window W6, K3.5).
    """

    content_lo_ids = applied_content_learning_object_ids(items)
    if not content_lo_ids:
        return
    from learnloop.substrate.replay import record_content_recalibration

    record_content_recalibration(
        vault_after,
        repository,
        affected_learning_object_ids=content_lo_ids,
        clock=clock,
    )


def compute_target_hash(vault: LoadedVault, item_type: str, entity_id: str) -> str | None:
    """Content hash of the current on-vault target entity (§8.2 expected_target_hash).

    Synthesis stamps this on every update/deactivate item; acceptance refuses if
    the live target no longer matches — the target changed after synthesis even if
    lock state did not. Returns ``None`` when the entity does not exist (create) or
    the type is not hash-checked.
    """

    entity: Any = None
    if item_type == "learning_object":
        entity = vault.learning_objects.get(entity_id)
    elif item_type == "practice_item":
        entity = vault.practice_items.get(entity_id)
    elif item_type == "concept":
        entity = vault.concepts.get(entity_id)
    elif item_type == "error_type":
        entity = vault.error_types.get(entity_id)
    elif item_type == "facet":
        entity = vault.evidence_facets.get(entity_id)
    elif item_type == "rubric":
        item = vault.practice_items.get(entity_id)
        entity = item.grading_rubric if item is not None else None
    if entity is None:
        return None
    payload = entity.model_dump(mode="json", exclude_none=False)
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return "sha256:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _accept_time_rechecks(
    vault: LoadedVault, repository: Repository, ordered_items: list[dict[str, Any]]
) -> None:
    from learnloop.curriculum.curriculum_locks import Operation, can_apply

    lock_entity_types = {"learning_object", "practice_item", "concept", "rubric"}
    for item in ordered_items:
        payload = item["edited_payload"] if item.get("edited_payload") is not None else item["payload"]
        expected = payload.get("expected_target_hash") if isinstance(payload, dict) else None
        if expected is None:
            continue  # legacy item: no v2 accept-time recheck
        if item["operation"] not in {"update", "deactivate"}:
            continue
        item_type = item["item_type"]
        entity_id = _entity_id(item, payload)
        current = compute_target_hash(vault, item_type, entity_id)
        if current is not None and current != expected:
            raise PatchApplicationError(
                f"Refusing to apply {item_type} {entity_id}: target changed after "
                f"synthesis (expected {expected}, found {current})"
            )
        if item_type in lock_entity_types:
            entity_type = "practice_item" if item_type == "rubric" else item_type
            op_type = "deactivate" if item["operation"] == "deactivate" else "blueprint_identity_change"
            result = can_apply(
                vault,
                repository,
                Operation(op_type=op_type, entity_type=entity_type, entity_id=entity_id),
            )
            if not result.legal:
                detail = "; ".join(reason.detail for reason in result.lock_reasons)
                raise PatchApplicationError(
                    f"Refusing to apply {item_type} {entity_id}: identity is locked "
                    f"({detail})"
                )


def reject_applied_items(
    root: Path,
    patch_id: str,
    item_ids: list[str] | None = None,
    *,
    clock: Clock | None = None,
) -> int:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    origin = _proposal_origin(repository, patch_id)
    requested = set(item_ids or [])
    items = [
        item
        for item in repository.proposal_items(patch_id)
        if item["decision"] == "accepted"
        and item.get("applied_change_batch_id")
        and (not requested or item["id"] in requested)
    ]
    rejected = 0
    # Reverting an applied item mutates the vault, so it takes the same
    # accept-time critical-section lock as acceptance (§8.2), and is refused
    # as an accept is while an earlier apply may have left the vault
    # half-applied: a revert would write over files that intent still owns.
    with vault_mutation_lock(vault.root, purpose="proposal_reject"):
        refuse_while_an_apply_is_outstanding(repository, action="undo")
        for item in items:
            event = _apply_reject_side_effect(vault, repository, item, origin=origin, clock=clock)
            if event is None:
                raise PatchApplicationError(
                    f"Cannot revert proposal item {item['id']} ({item['item_type']} {item['operation']})"
                )
            if repository.reject_applied_proposal_item(item["id"], content_event=event, clock=clock):
                rejected += 1
                vault = load_vault(root)
    return rejected


def compile_proposal_item(
    vault: LoadedVault, item: dict[str, Any], *, facet_authority: authority.ProposalAuthority | None = None,
) -> CompiledPatch:
    """Compile one proposal item against ``vault`` (the staging vault at apply).

    A facet item needs ``facet_authority``: its meaning write is judged there,
    and without it the compile refuses (``_compile_facet``)."""

    payload = item["edited_payload"] if item.get("edited_payload") is not None else item["payload"]
    operation = item["operation"]
    item_type = item["item_type"]
    if operation == "deactivate":
        return _compile_deactivate(vault, item, payload)
    if operation not in {"create", "update"}:
        raise PatchApplicationError(f"Unsupported proposal operation {operation}")
    if item_type == "concept":
        return _compile_concept(vault, item, payload)
    if item_type == "concept_edge":
        return _compile_concept_edge(vault, item, payload)
    if item_type == "learning_object":
        return _compile_learning_object(vault, item, payload)
    if item_type == "practice_item":
        return _compile_practice_item(vault, item, payload)
    if item_type == "rubric":
        return _compile_rubric(vault, item, payload)
    if item_type == "error_type":
        return _compile_error_type(vault, item, payload)
    if item_type == "facet":
        return _compile_facet(vault, item, payload, facet_authority=facet_authority)
    if item_type == "task_blueprint":
        return _compile_task_blueprint(vault, item, payload)
    if item_type == "provenance_link":
        return _compile_provenance_link(vault, item, payload)
    if item_type == "notation_mapping":
        return _compile_notation_mapping(vault, item, payload)
    if item_type == "source_conflict":
        return _compile_source_conflict(vault, item, payload)
    raise PatchApplicationError(f"Unsupported proposal item type {item_type}")


# --- specialized additive apply handlers (§10.2/§10.3) ----------------------

_LINK_RELATIONS = frozenset({"primary", "support", "alternate", "exercise", "assessment_alignment"})


def _noop_apply(root: Path, clock: Clock | None) -> None:
    return None


def _compile_provenance_link(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    """`provenance_link` create: insert a supporting entity_source_links row (§10.3).

    Purely additive — it attaches an existing entity to a new span and NEVER
    rewrites the target YAML. `assessment_alignment` may only target task/blueprint
    metadata or provenance, never a facet semantic contract (§4.2 authority)."""

    if item["operation"] != "create":
        raise PatchApplicationError("provenance_link items must be operation=create")
    target_type = str(payload.get("target_entity_type") or "")
    target_id = str(payload.get("target_entity_id") or "")
    relation = str(payload.get("relation") or "support")
    locator = str(payload.get("locator") or "")
    if not target_type or not target_id:
        raise PatchApplicationError(f"provenance_link {item['id']} requires a target entity")
    if not locator:
        raise PatchApplicationError(f"provenance_link {item['id']} requires a span locator")
    if relation not in _LINK_RELATIONS:
        raise PatchApplicationError(f"provenance_link {item['id']} has invalid relation {relation}")
    if relation == "assessment_alignment" and target_type == "facet":
        raise PatchApplicationError(
            "assessment_alignment may not attach to a facet semantic contract (§4.2)"
        )
    link_id = str(payload.get("link_id") or new_ulid())
    side_effect = {
        "kind": "provenance_link",
        "row": {
            "id": link_id,
            "entity_type": target_type,
            "entity_id": target_id,
            "source_id": payload.get("source_id"),
            "revision_id": payload.get("revision_id"),
            "locator": locator,
            "locator_scheme": payload.get("locator_scheme"),
            "relation": relation,
            "extraction_id": payload.get("extraction_id"),
            "asset_hash": payload.get("asset_hash"),
            "span_hash": payload.get("span_hash"),
            "status": "current",
        },
    }
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="provenance_link",
        entity_id=link_id,
        subject=payload.get("subject_id"),
        event_type="created",
        summary=f"attach {relation} span to {target_type} {target_id}",
        apply=_noop_apply,
        db_side_effect=side_effect,
    )


def _compile_notation_mapping(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    """`notation_mapping` create: append a contextual notation equivalence (§10.2)."""

    if item["operation"] != "create":
        raise PatchApplicationError("notation_mapping items must be operation=create")
    entity_type = str(payload.get("target_entity_type") or payload.get("entity_type") or "")
    entity_id = str(payload.get("target_entity_id") or payload.get("entity_id") or "")
    canonical = str(payload.get("canonical_notation") or "")
    alternate = str(payload.get("alternate_notation") or "")
    if not entity_type or not entity_id:
        raise PatchApplicationError(f"notation_mapping {item['id']} requires a target entity")
    if not canonical or not alternate:
        raise PatchApplicationError(f"notation_mapping {item['id']} requires both notations")
    mapping_id = str(payload.get("mapping_id") or new_ulid())
    side_effect = {
        "kind": "notation_mapping",
        "row": {
            "id": mapping_id,
            "subject_id": payload.get("subject_id"),
            "entity_type": entity_type,
            "entity_id": entity_id,
            "canonical_notation": canonical,
            "alternate_notation": alternate,
            "context": payload.get("context"),
            "source_id": payload.get("source_id"),
            "revision_id": payload.get("revision_id"),
            "locator": payload.get("locator"),
            "status": "active",
        },
    }
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="notation_mapping",
        entity_id=mapping_id,
        subject=payload.get("subject_id"),
        event_type="created",
        summary=f"notation mapping {alternate} == {canonical} on {entity_type} {entity_id}",
        apply=_noop_apply,
        db_side_effect=side_effect,
    )


def _compile_source_conflict(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    """`source_conflict` create: persist an OPEN two-sided conflict (§10.2).

    Accepting acknowledges/persists the conflict; it never applies either competing
    side. Resolution is a separate later action with its own audit."""

    if item["operation"] != "create":
        raise PatchApplicationError("source_conflict items must be operation=create")
    entity_type = str(payload.get("entity_type") or "")
    entity_id = str(payload.get("entity_id") or "")
    statement = str(payload.get("statement") or "")
    if not entity_type or not entity_id or not statement:
        raise PatchApplicationError(f"source_conflict {item['id']} requires entity + statement")
    conflict_id = str(payload.get("conflict_id") or new_ulid())
    left = payload.get("left") or {}
    right = payload.get("right") or {}
    side_effect = {
        "kind": "source_conflict",
        "row": {
            "id": conflict_id,
            "subject_id": payload.get("subject_id"),
            "entity_type": entity_type,
            "entity_id": entity_id,
            "left_source_id": left.get("source_id"),
            "left_revision_id": left.get("revision_id"),
            "left_locator": left.get("locator"),
            "right_source_id": right.get("source_id"),
            "right_revision_id": right.get("revision_id"),
            "right_locator": right.get("locator"),
            "statement": statement,
            "status": "open",
        },
    }
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="source_conflict",
        entity_id=conflict_id,
        subject=payload.get("subject_id"),
        event_type="created",
        summary=f"open conflict on {entity_type} {entity_id}: {statement[:60]}",
        apply=_noop_apply,
        db_side_effect=side_effect,
    )


def _compile_facet(
    vault: LoadedVault,
    item: dict[str, Any],
    payload: dict[str, Any],
    *,
    facet_authority: authority.ProposalAuthority | None = None,
) -> CompiledPatch:
    """A facet create or update, through the meaning-authority chokepoint.

    Whatever produced the item (bootstrap, append, a consolidation, an edited
    payload, a create that carries a registered facet's id), the write is
    judged here by ``authority.check_meaning_write`` from the citations in its
    ``meaning_support``, reconciled with the block-span refs it adds (a ref no
    declared contribution cites is judged as one more contribution; malformed
    bookkeeping is refused), resolved in the proposal's source set: a
    registered facet's meaning changes only with an explanatory citation in
    every contribution, and no facet takes meaning that only exam material
    supports. The refs it records are the ones that were validated
    (``authority.written_provenance``); one that was not never becomes a
    source link (``authority.added_provenance``).

    A change to a registered facet's meaning with no explanatory support that
    is not exam-only (``verdict.confirmable``) is not written: the item is
    accepted and the change is held as a pending "confirm this reword" for the
    owner (owner, 2026-10-13; :func:`_held_for_confirm`). A change to a
    registered facet's title or worked examples needs no explanatory citation
    and is recorded on the facet's history with its sources. Both follow the
    vault's ``facet_identity.reword_confirm`` (``authority.meaning_policy``);
    its kill switch restores the predecessor rule (refused, never held).
    """

    entity_id = _entity_id(item, payload)
    if facet_authority is None:
        raise PatchApplicationError(
            f"Refusing to compile facet {entity_id}: a facet write is checked by the meaning-authority "
            "chokepoint (content.facet_identity.authority), and no authority context was given"
        )
    if item["operation"] == "update" and entity_id not in vault.evidence_facets:
        # An update (an append restructure, an attach) whose facet was merged
        # away or removed since synthesis: refuse rather than mint it again.
        raise PatchApplicationError(f"Cannot update missing facet {entity_id}")
    data = {key: value for key, value in payload.items() if key not in authority.PROPOSAL_ONLY_KEYS}
    data["id"] = entity_id
    concept_id = data.get("concept_id")
    if concept_id is not None and concept_id not in vault.concepts:
        raise PatchApplicationError(f"Facet {entity_id} references missing concept {concept_id}")
    existing = vault.evidence_facets.get(entity_id)
    before = existing.model_dump(mode="json", exclude_none=False) if existing is not None else None
    after = authority.overlay(before, data)
    try:
        contributed = authority.write_contributions(payload, before=before, after=after,
                                                    resolver=facet_authority.resolver)
    except authority.FacetAuthorityError as exc:  # malformed meaning_support: refused, never "no support"
        raise PatchApplicationError(f"Refusing to apply facet {entity_id}: {exc}") from exc
    verdict = authority.check_meaning_write(
        entity_id, before=before, after=after, registered=existing is not None,
        contributions=contributed, resolver=facet_authority.resolver,
        policy=authority.meaning_policy(vault.config),
    )
    if verdict.confirmable:
        return _held_for_confirm(item, entity_id, before, data, payload, verdict, contributed, facet_authority)
    if not verdict.allowed:
        raise PatchApplicationError(f"Refusing to apply facet {entity_id}: {verdict.message}")
    data["provenance"] = authority.written_provenance(
        before, after, verdict, facet_authority.resolver, record_support="provenance" in payload,
    )
    data, side_effect = _facet_version(
        vault, item, entity_id, data, sources=authority.source_views(verdict, facet_authority.resolver),
        span_support=verdict.span_support,
    )
    facet_authority.record(entity_id, authority.overlay(before, data))
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="facet",
        entity_id=entity_id,
        subject=None,
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} facet {entity_id}"
        + (f" (version {data['version']})" if side_effect is not None else ""),
        apply=lambda root, clock: upsert_facet(root, data, clock=clock),
        db_side_effect=side_effect,
        link_payload=authority.added_provenance(before, data),
    )


def _held_for_confirm(
    item: dict[str, Any],
    entity_id: str,
    before: dict[str, Any] | None,
    data: dict[str, Any],
    payload: dict[str, Any],
    verdict: authority.MeaningVerdict,
    contributed: tuple[authority.Contribution, ...],
    facet_authority: authority.ProposalAuthority,
) -> CompiledPatch:
    """A reword with no explanatory support, held for the owner's one-tap confirm (owner, 2026-10-13).

    Nothing is written to facets.yaml and no source link is added: the item is
    accepted, and the apply records a pending ``reword`` action (status
    ``proposed``) with the wording it would replace and write, the fields it
    changes, its validated sources (no span text: an excerpt is read when the
    confirm is shown, with that moment's roles, never for exam material) and
    the contributions the confirm judges again (``actions.confirm_reword``).
    Only the owner's confirm, an audited owner edit, writes it, and installs
    its source links then; keeping the current wording closes it. Later items
    of this acceptance see the facet as it is.
    """

    held = dict(data)
    held["provenance"] = authority.written_provenance(
        before, authority.overlay(before, data), verdict, facet_authority.resolver,
        record_support="provenance" in payload,
    )
    after = authority.overlay(before, held)
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="facet",
        entity_id=entity_id,
        subject=None,
        event_type=_event_type(item["operation"] if item["operation"] in {"create", "update"} else "update"),
        summary=f"facet {entity_id}: reword ({', '.join(verdict.fields)}) waits for the owner's confirm",
        apply=_noop_apply,
        db_side_effect={
            "kind": "facet_reword_confirm",
            "row": {
                "id": new_ulid(),
                "facet_id": entity_id,
                "before": before,
                "after": after,
                "fields": list(verdict.fields),
                "sources": authority.source_views(verdict, facet_authority.resolver),
                "unresolved": list(verdict.problems),
                "meaning_support": authority.support_entries(contributed),
                "message": verdict.message,
                "span_support": verdict.span_support,
                "proposal_item_id": item["id"],
            },
        },
        # The facet is not changed now, so nothing links to it now.
        link_payload={"provenance": {"source_refs": []}},
    )


def _facet_version(
    vault: LoadedVault, item: dict[str, Any], entity_id: str, data: dict[str, Any], *,
    sources: list[dict[str, Any]] | None = None, span_support: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """A write that changes an existing facet's meaning becomes a facet version.

    Facet identity locks used to refuse rewording a locked facet (knowledge
    model §3.4). They were removed (owner, 2026-10-12): instead, when this
    write changes one of ``MEANING_FIELDS`` of a facet already in the
    registry, the facet's ``version`` goes up by one and the apply records a
    ``reword`` action keeping the entry it replaced, with a one-tap undo
    (``learnloop facets undo``). Growth-only writes (aliases, examples) and
    new facets are unchanged. ``vault`` is the staging vault, so ``before`` is
    the entry as the earlier items of this acceptance left it.

    ``version`` is server-managed for an existing facet (review F5): a
    payload's own ``version``, stale or oversized, is ignored. The facet keeps
    its version when its meaning is unchanged and gets exactly one more when
    it changes, so no write lowers or skips a version, and an earlier reword's
    recorded after-state stays what the file shows until the facet really
    changes again.

    A change to a registered facet's title or worked examples only
    (``authority.PRESENTATION_FIELDS``) is not a version, but it is recorded on
    the facet's history with its ``sources`` (owner, 2026-10-13): a ``reword``
    row marked ``presentation``, with the same undo. ``span_support``: the
    span-support check that let a cited reword apply, kept on the row so the
    owner's undo labels it.
    """

    from learnloop.content.facet_identity.actions import meaning_changes

    existing = vault.evidence_facets.get(entity_id)
    if existing is None:
        return data, None
    before = existing.model_dump(mode="json", exclude_none=False)
    current = int(before.get("version") or 1)

    def merged(values: dict[str, Any]) -> dict[str, Any]:
        # The same overlay ``upsert_facet`` writes: the payload over the entry.
        return EvidenceFacet.model_validate({**before, **values}).model_dump(mode="json", exclude_none=False)

    fields = meaning_changes(before, merged(data))
    data = {**data, "version": current + 1 if fields else current}
    presentation = [] if fields else [
        name for name in authority.authority_changes(before, merged(data)) if name in authority.PRESENTATION_FIELDS
    ]
    if not fields and not presentation:
        return data, None
    return data, {
        "kind": "facet_version",
        "row": {
            "id": new_ulid(),
            "facet_id": entity_id,
            "before": before,
            "after": merged(data),
            "proposal_item_id": item["id"],
            "sources": list(sources or []),
            "presentation": bool(presentation),
            "fields": fields or presentation,
            **({"span_support": dict(span_support)} if span_support else {}),
        },
    }


def _compile_task_blueprint(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    blueprint_id = str(payload.get("id") or "")
    if not blueprint_id:
        raise PatchApplicationError(f"Proposal item {item['id']} task_blueprint requires an id")
    learning_object_id = payload.get("learning_object_id") or item.get("target_entity_id")
    existing = vault.learning_objects.get(str(learning_object_id))
    if existing is None:
        raise PatchApplicationError(
            f"task_blueprint {blueprint_id} references missing Learning Object {learning_object_id}"
        )
    data = existing.model_dump(mode="json", exclude_none=False)
    blueprint = {
        "id": blueprint_id,
        "weight": payload.get("weight", 1.0),
        "recipes": payload.get("recipes") or [],
    }
    blueprints = [dict(bp) for bp in (data.get("blueprints") or []) if bp.get("id") != blueprint_id]
    blueprints.append(blueprint)
    data["blueprints"] = blueprints
    subject = existing.subjects[0]
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="task_blueprint",
        entity_id=blueprint_id,
        subject=subject,
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} task blueprint {blueprint_id} on {learning_object_id}",
        apply=lambda root, clock: upsert_learning_object(root, data, clock=clock),
    )


def _proposal_apply_order(item: dict[str, Any]) -> tuple[int, int, str]:
    operation_order = {"create": 0, "update": 1, "deactivate": 2}
    type_order = {
        "concept": 0,
        "error_type": 1,
        "facet": 2,
        "learning_object": 3,
        "task_blueprint": 4,
        "practice_item": 5,
        "rubric": 6,
        "concept_edge": 7,
        # Additive append items apply after the curriculum they annotate.
        "provenance_link": 8,
        "notation_mapping": 8,
        "source_conflict": 8,
    }
    return (
        operation_order.get(str(item.get("operation")), 9),
        type_order.get(str(item.get("item_type")), 9),
        str(item.get("client_item_id") or item.get("id") or ""),
    )


def _proposal_origin(repository: Repository, patch_id: str) -> str:
    batch = repository.proposal_batch(patch_id)
    if batch is None:
        return "codex"
    run = repository.agent_run(batch["agent_run_id"])
    provider = (run or {}).get("provider")
    if provider == "codex":
        return "codex"
    if provider == "import":
        return "system"
    return "ai"


def _compile_concept(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    entity_id = _entity_id(item, payload)
    if item["operation"] == "update" and entity_id not in vault.concepts:
        raise PatchApplicationError(f"Cannot update missing concept {entity_id}")
    data = {**payload, "id": entity_id}
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="concept",
        entity_id=entity_id,
        subject=None,
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} concept {entity_id}",
        apply=lambda root, clock: upsert_concept(root, entity_id, data, clock=clock),
    )


def _compile_concept_edge(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    edge_id = _entity_id(
        item,
        payload,
        default=_default_edge_id(payload),
    )
    existing = _edge_by_id(vault, edge_id)
    if item["operation"] == "update" and existing is None:
        raise PatchApplicationError(f"Cannot update missing concept edge {edge_id}")
    source = payload.get("source") or payload.get("source_concept_id") or (existing.source if existing else None)
    target = payload.get("target") or payload.get("target_concept_id") or (existing.target if existing else None)
    if source not in vault.concepts:
        raise PatchApplicationError(f"Concept edge source does not exist: {source}")
    if target not in vault.concepts:
        raise PatchApplicationError(f"Concept edge target does not exist: {target}")
    relation_type = payload.get("relation_type") or (existing.relation_type if existing else None)
    data = {
        "id": edge_id,
        "source": source,
        "target": target,
        "relation_type": relation_type,
        "strength": payload.get("strength", existing.strength if existing else 1.0),
        "rationale": payload.get("rationale", existing.rationale if existing else None),
    }
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="concept_edge",
        entity_id=edge_id,
        subject=None,
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} concept edge {edge_id}",
        apply=lambda root, clock: upsert_concept_edge(root, data, clock=clock),
    )


#: The model-estimated difficulty label's keys. A generated proposal stored before the authoring schemas lost them
#: can still carry them, and applying it would write a label no writer sets any more; an existing entity keeps its
#: own value as written (whole-entity dumps and the content hash read it).
_LABEL_KEYS = frozenset({"difficulty", "difficulty_prior", "difficulty_source"})


def _applied_fields(item: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """The payload's fields an apply writes: a generated payload without the label's keys; the owner's
    ``edited_payload`` exactly as given (a value or an explicit null the owner set is theirs, like a YAML edit)."""

    if item.get("edited_payload") is not None:
        return dict(payload)
    return {key: value for key, value in payload.items() if key not in _LABEL_KEYS}


def _compile_learning_object(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    entity_id = _entity_id(item, payload)
    existing = vault.learning_objects.get(entity_id)
    if item["operation"] == "update" and existing is None:
        raise PatchApplicationError(f"Cannot update missing Learning Object {entity_id}")
    data = existing.model_dump(mode="json", exclude_none=False) if existing is not None else {}
    data.update(_applied_fields(item, payload))
    data["id"] = entity_id
    if "concept_id" in data:
        data["concept"] = data.pop("concept_id")
    subjects = data.get("subjects") or (existing.subjects if existing else None)
    concept = data.get("concept") or (existing.concept if existing else None)
    if not subjects:
        raise PatchApplicationError(f"Learning Object {entity_id} requires subjects")
    if subjects[0] not in vault.subjects:
        raise PatchApplicationError(f"Learning Object {entity_id} references missing subject {subjects[0]}")
    auto_concept = concept not in vault.concepts
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="learning_object",
        entity_id=entity_id,
        subject=subjects[0],
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} Learning Object {entity_id}",
        apply=lambda root, clock: _upsert_learning_object_with_concept(
            root,
            data,
            auto_create_concept=auto_concept,
            clock=clock,
        ),
    )


def _upsert_learning_object_with_concept(
    root: Path,
    data: dict[str, Any],
    *,
    auto_create_concept: bool,
    clock: Clock | None,
) -> Path:
    if auto_create_concept:
        concept_id = str(data["concept"])
        upsert_concept(root, concept_id, _concept_from_learning_object(data), clock=clock)
    return upsert_learning_object(root, data, clock=clock)


def _concept_from_learning_object(data: dict[str, Any]) -> dict[str, Any]:
    knowledge_type = str(data.get("knowledge_type") or "").lower()
    if "skill" in knowledge_type:
        concept_type = "skill"
    elif "procedure" in knowledge_type:
        concept_type = "procedure"
    else:
        concept_type = "concept"
    tags: list[str] = []
    for value in [*(data.get("subjects") or []), *(data.get("tags") or [])]:
        if value not in tags:
            tags.append(value)
    return {
        "title": data.get("title") or str(data["concept"]),
        "type": concept_type,
        "aliases": [],
        "description": data.get("summary"),
        "tags": tags,
    }


def _compile_practice_item(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    entity_id = _entity_id(item, payload)
    existing = vault.practice_items.get(entity_id)
    if item["operation"] == "update" and existing is None:
        raise PatchApplicationError(f"Cannot update missing Practice Item {entity_id}")
    data = existing.model_dump(mode="json", exclude_none=False) if existing is not None else {}
    # The §8.2 staleness hash (``expected_target_hash``) is checked at accept
    # time and is no field of the item: never written into its YAML.
    data.update({key: value for key, value in _applied_fields(item, payload).items()
                 if key not in authority.PROPOSAL_ONLY_KEYS})
    data["id"] = entity_id
    if existing is not None and rewrites_decided_statement(existing, data.get("prompt")):
        # Review F15: a required method decided on a source statement's
        # wording binds that statement; it is never kept for a new one.
        raise PatchApplicationError(
            f"Refusing to rewrite Practice Item {entity_id}'s source statement: its required method "
            f"{existing.required_method.name!r} was decided on that wording (clear it first with "
            "`learnloop grading required-method --clear`)"
        )
    learning_object_id = data.get("learning_object_id") or (existing.learning_object_id if existing else None)
    if learning_object_id not in vault.learning_objects:
        raise PatchApplicationError(f"Practice Item {entity_id} references missing Learning Object {learning_object_id}")
    learning_object = vault.learning_objects[learning_object_id]
    subjects = data.get("subjects")
    primary_subject = (subjects or learning_object.subjects)[0]
    if primary_subject not in vault.subjects:
        raise PatchApplicationError(f"Practice Item {entity_id} references missing subject {primary_subject}")
    if data.get("grading_rubric") is not None:
        data["grading_rubric"] = _normalize_rubric_payload(data["grading_rubric"])
    _reject_unregistered_facets(vault, entity_id, data)
    side_effect = None
    if item["operation"] == "update" and existing is not None:
        from learnloop.content.proposals.required_method_override import (
            is_override_item,
            owner_verdict_side_effect,
        )

        if is_override_item(item):
            # Review F16: the owner's accepted override is their verdict, and
            # every owner verdict appends to judgment_ledger (handoffs §0
            # rule 6), write-ahead in this item's acceptance plan.
            side_effect = owner_verdict_side_effect(item["id"], existing, data)
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="practice_item",
        entity_id=entity_id,
        subject=primary_subject,
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} Practice Item {entity_id}",
        apply=lambda root, clock: upsert_practice_item(root, data, clock=clock),
        db_side_effect=side_effect,
    )


def _reject_unregistered_facets(vault: LoadedVault, entity_id: str, data: dict[str, Any]) -> None:
    """Generated-item facet gate (knowledge-model §3.2, mirrors the probe gate).

    A newly generated item MUST reference registered canonical facets; an
    unregistered facet id is rejected.
    """

    if not vault.evidence_facets:
        return
    from learnloop.learner.capability_mapping import unregistered_facet_errors

    facet_ids = [vault.canonical_facet_id(str(facet)) for facet in data.get("evidence_facets") or []]
    # Meas §3.A1: authored criterion targets are a second facet-reference channel
    # on the same item, and a `supporting` target names a facet that is by design
    # NOT in `evidence_facets` (it is what the step consumes, not what the item
    # is about). Leaving it out of this gate would let the one channel that can
    # credit a facet the item never declares reference an unregistered id.
    for criterion in (data.get("grading_rubric") or {}).get("criteria") or []:
        if not isinstance(criterion, dict):
            continue
        for target in criterion.get("targets") or []:
            if isinstance(target, dict) and target.get("facet"):
                facet_ids.append(vault.canonical_facet_id(str(target["facet"])))
    # Meas §3.A3/§3.A4/§3.A5: three more channels on the same item that name a
    # facet the item's `evidence_facets` need not contain — a plant's facet, the
    # requirement a contrast pair differs on, and the facet a discrimination
    # profile's hypothesis contradicts. Each is read by a downstream consumer
    # (the persona gate's plant resolution, A4's structural analysis, A4's
    # commissioning), so an unregistered id here fails silently rather than
    # loudly: the consumer simply finds nothing and abstains.
    for profile in data.get("discrimination_profiles") or []:
        if isinstance(profile, dict) and profile.get("facet_id"):
            facet_ids.append(vault.canonical_facet_id(str(profile["facet_id"])))
    for plant in (data.get("error_hunt") or {}).get("planted_errors") or []:
        if isinstance(plant, dict) and plant.get("facet_id"):
            facet_ids.append(vault.canonical_facet_id(str(plant["facet_id"])))
    differing = data.get("differing_component")
    if isinstance(differing, dict) and differing.get("facet"):
        facet_ids.append(vault.canonical_facet_id(str(differing["facet"])))
    errors = unregistered_facet_errors(set(vault.evidence_facets), facet_ids)
    if errors:
        raise PatchApplicationError(
            f"Practice Item {entity_id} references {'; '.join(errors)}"
        )


def _compile_rubric(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    practice_item_id = payload.get("target_practice_item_id") or item.get("target_entity_id")
    if practice_item_id not in vault.practice_items:
        raise PatchApplicationError(f"Rubric target Practice Item does not exist: {practice_item_id}")
    practice_item = vault.practice_items[practice_item_id]
    data = practice_item.model_dump(mode="json", exclude_none=False)
    data["grading_rubric"] = _normalize_rubric_payload(payload)
    subject = vault.subjects_for_item(practice_item)[0]
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="rubric",
        entity_id=practice_item_id,
        subject=subject,
        event_type="updated",
        summary=f"update rubric for Practice Item {practice_item_id}",
        apply=lambda root, clock: upsert_practice_item(root, data, clock=clock),
    )


def _compile_error_type(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    entity_id = _entity_id(item, payload)
    if item["operation"] == "update" and entity_id not in vault.error_types:
        raise PatchApplicationError(f"Cannot update missing error type {entity_id}")
    for concept_id in payload.get("related_concepts") or []:
        if concept_id not in vault.concepts:
            raise PatchApplicationError(f"Error type {entity_id} references missing concept {concept_id}")
    data = {**payload, "id": entity_id}
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="error_type",
        entity_id=entity_id,
        subject=None,
        event_type=_event_type(item["operation"]),
        summary=f"{item['operation']} error type {entity_id}",
        apply=lambda root, clock: upsert_error_type(root, data, clock=clock),
    )


def _compile_deactivate(vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]) -> CompiledPatch:
    if item["item_type"] == "concept_edge":
        return _compile_concept_edge_deactivate(vault, item, payload)
    entity_id = _entity_id(item, payload)
    if item["item_type"] != "learning_object":
        raise PatchApplicationError(f"Deactivate is only supported for Learning Objects and concept edges in this slice, not {item['item_type']}")
    existing = vault.learning_objects.get(entity_id)
    if existing is None:
        raise PatchApplicationError(f"Cannot deactivate missing Learning Object {entity_id}")
    data = existing.model_dump(mode="json", exclude_none=False)
    data["status"] = "dormant"
    subject = existing.subjects[0]
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="learning_object",
        entity_id=entity_id,
        subject=subject,
        event_type="deactivated",
        summary=f"deactivate Learning Object {entity_id}",
        apply=lambda root, clock: upsert_learning_object(root, data, clock=clock),
    )


def _compile_concept_edge_deactivate(
    vault: LoadedVault, item: dict[str, Any], payload: dict[str, Any]
) -> CompiledPatch:
    """Retire a concept edge: accepting removes it from relations.yaml.

    Reverting a rejected-after-apply deactivate restores the edge from the
    pre-apply snapshot the filing flow stamped into the payload (see
    ``_apply_reject_side_effect``)."""

    edge_id = _entity_id(item, payload, default=_default_edge_id(payload))
    existing = _edge_by_id(vault, edge_id)
    if existing is None:
        raise PatchApplicationError(f"Cannot deactivate missing concept edge {edge_id}")
    return CompiledPatch(
        proposal_item_id=item["id"],
        entity_type="concept_edge",
        entity_id=edge_id,
        subject=None,
        event_type="deactivated",
        summary=f"deactivate concept edge {edge_id}",
        apply=lambda root, clock: delete_concept_edge(root, edge_id),
    )


def _apply_reject_side_effect(
    vault: LoadedVault,
    repository: Repository,
    item: dict[str, Any],
    *,
    origin: str,
    clock: Clock | None,
) -> dict[str, Any] | None:
    payload = item["edited_payload"] if item.get("edited_payload") is not None else item["payload"]
    entity_id = _entity_id(item, payload, default=_default_edge_id(payload) if item["item_type"] == "concept_edge" else None)
    now = utc_now_iso(clock)
    if item["operation"] == "deactivate":
        return _revert_deactivate_side_effect(
            vault, repository, item, payload, entity_id, origin=origin, now=now, clock=clock
        )
    if item["operation"] != "create":
        return None
    if item["item_type"] == "learning_object":
        existing = vault.learning_objects.get(entity_id)
        if existing is None:
            return None
        data = existing.model_dump(mode="json", exclude_none=False)
        data["status"] = "dormant"
        upsert_learning_object(vault.root, data, clock=clock)
        sync_vault_state(load_vault(vault.root), repository, clock=clock)
        subject = existing.subjects[0] if existing.subjects else None
        summary = f"reject auto-applied Learning Object {entity_id}"
        entity_type = "learning_object"
    elif item["item_type"] == "practice_item":
        existing = vault.practice_items.get(entity_id)
        if existing is None:
            return None
        state = repository.practice_item_state(entity_id)
        repository.upsert_practice_item_state(
            entity_id,
            difficulty=state.difficulty if state else None,
            stability=state.stability if state else None,
            retrievability=state.retrievability if state else None,
            due_at=state.due_at if state else None,
            active=False,
            content_hash=state.content_hash if state else None,
            last_attempt_at=state.last_attempt_at if state else None,
            clock=clock,
        )
        subject = vault.subjects_for_item(existing)[0] if vault.subjects_for_item(existing) else None
        summary = f"reject auto-applied Practice Item {entity_id}"
        entity_type = "practice_item"
    elif item["item_type"] == "concept":
        existing = vault.concepts.get(entity_id)
        if existing is None:
            return None
        blockers = _concept_revert_blockers(vault, entity_id)
        if blockers:
            joined = ", ".join(blockers[:8])
            suffix = "" if len(blockers) <= 8 else f", and {len(blockers) - 8} more"
            raise PatchApplicationError(
                f"Cannot revert created concept {entity_id}; it is still referenced by {joined}{suffix}."
            )
        delete_concept(vault.root, entity_id)
        sync_vault_state(load_vault(vault.root), repository, clock=clock)
        subject = None
        summary = f"reject created concept {entity_id}"
        entity_type = "concept"
    elif item["item_type"] == "concept_edge":
        existing = _edge_by_id(vault, entity_id)
        if existing is None:
            return None
        delete_concept_edge(vault.root, entity_id)
        sync_vault_state(load_vault(vault.root), repository, clock=clock)
        subject = None
        summary = f"reject created concept edge {entity_id}"
        entity_type = "concept_edge"
    else:
        return None
    return {
        "id": new_ulid(),
        "event_type": "deactivated",
        "subject": subject,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "origin": origin,
        "review_status": "rejected",
        "summary": summary,
        "created_at": now,
    }


def _revert_deactivate_side_effect(
    vault: LoadedVault,
    repository: Repository,
    item: dict[str, Any],
    payload: dict[str, Any],
    entity_id: str,
    *,
    origin: str,
    now: str,
    clock: Clock | None,
) -> dict[str, Any] | None:
    """Revert an applied ``deactivate``. Only concept_edge is revertible in this
    slice: the edge was removed from relations.yaml at apply time, so restore it
    from the pre-apply snapshot stamped into the payload at filing time."""

    if item["item_type"] != "concept_edge":
        return None
    source = payload.get("source") or payload.get("source_concept_id")
    target = payload.get("target") or payload.get("target_concept_id")
    relation_type = payload.get("relation_type")
    if not source or not target or not relation_type:
        return None
    data: dict[str, Any] = {
        "id": entity_id,
        "source": source,
        "target": target,
        "relation_type": relation_type,
    }
    if payload.get("strength") is not None:
        data["strength"] = payload["strength"]
    if payload.get("rationale") is not None:
        data["rationale"] = payload["rationale"]
    upsert_concept_edge(vault.root, data, clock=clock)
    sync_vault_state(load_vault(vault.root), repository, clock=clock)
    return {
        "id": new_ulid(),
        "event_type": "created",
        "subject": None,
        "entity_type": "concept_edge",
        "entity_id": entity_id,
        "origin": origin,
        "review_status": "rejected",
        "summary": f"reject deactivated concept edge {entity_id} (restored)",
        "created_at": now,
    }


def _concept_revert_blockers(vault: LoadedVault, concept_id: str) -> list[str]:
    blockers: list[str] = []
    for learning_object in vault.learning_objects.values():
        if learning_object.concept == concept_id:
            blockers.append(f"learning_object:{learning_object.id}.concept")
        if concept_id in learning_object.prerequisites:
            blockers.append(f"learning_object:{learning_object.id}.prerequisites")
        if concept_id in learning_object.confusables:
            blockers.append(f"learning_object:{learning_object.id}.confusables")
    for edge in vault.edges:
        if edge.source == concept_id or edge.target == concept_id:
            blockers.append(f"concept_edge:{edge.id}")
    for goal in vault.goals:
        if concept_id in goal.facet_scope.concepts:
            blockers.append(f"goal:{goal.id}.facet_scope.concepts")
    for error_type in vault.error_types.values():
        if concept_id in error_type.related_concepts:
            blockers.append(f"error_type:{error_type.id}.related_concepts")
    for note in vault.notes.values():
        if concept_id in note.related_concepts:
            blockers.append(f"note:{note.id}.related_concepts")
    for subject in vault.subjects.values():
        graph = subject.graph
        if concept_id in graph.additional_concepts_in_scope:
            blockers.append(f"subject:{subject.metadata.id}.additional_concepts_in_scope")
        if concept_id in graph.exclude_concepts:
            blockers.append(f"subject:{subject.metadata.id}.exclude_concepts")
        if concept_id in graph.subject_ordering_hints:
            blockers.append(f"subject:{subject.metadata.id}.subject_ordering_hints")
    return sorted(blockers)


def _normalize_rubric_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "max_points": payload.get("max_points", 4),
        "criteria": payload.get("criteria", []),
        "fatal_errors": payload.get("fatal_errors", []),
    }


def _entity_id(item: dict[str, Any], payload: dict[str, Any], default: str | None = None) -> str:
    entity_id = payload.get("id") or item.get("target_entity_id") or default
    if not entity_id:
        raise PatchApplicationError(f"Proposal item {item['id']} does not identify a target entity")
    return str(entity_id)


def _default_edge_id(payload: dict[str, Any]) -> str | None:
    source = payload.get("source") or payload.get("source_concept_id")
    target = payload.get("target") or payload.get("target_concept_id")
    relation_type = payload.get("relation_type")
    if source is None or target is None or relation_type is None:
        return None
    return f"edge_{snake_case(str(source))}_{relation_type}_{snake_case(str(target))}"


def _edge_by_id(vault: LoadedVault, edge_id: str) -> Any | None:
    for edge in vault.edges:
        if edge.id == edge_id:
            return edge
    return None


def _event_type(operation: str) -> str:
    return {"create": "created", "update": "updated", "deactivate": "deactivated"}[operation]
