from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
from math import ceil
from pathlib import Path
from typing import Any, Callable, Collection, Sequence

from pydantic import ValidationError

from learnloop.attempt_types import unsupported_attempt_types
from learnloop.ai.client import AIProviderClient
from learnloop.ai.execution import ModelCheckpoint, checkpointed, model_settings
from learnloop.clock import Clock, utc_now_iso
from learnloop.ai.errors import AIInvalidOutput, CodexInterrupted, CodexTurnTimeout, CodexUnavailable
from learnloop.ai.strict_schema import strict_output_schema
from learnloop.content.proposals.ai_contracts import (
    AUTHORING_PROMPT_VERSION,
    DIAGNOSTIC_AUTHORING_PROMPT,
    DIAGNOSTIC_AUTHORING_PROMPT_VERSION,
    AuthoringContext,
    AuthoringProposal,
    AuthoringProposalItem,
    SourceRef,
    authoring_prompt,
)
from learnloop.content.proposals.create_ids import reserve_vault_create_ids
from learnloop.content.authoring.practice_leakage import HeldQuestionsUnreadable, held_question_screen
from learnloop.ai.transport import execute_structured_operation
from learnloop.db.repositories import Repository
from learnloop.content.sources.exam_material import held_item, held_items
from learnloop.db.stores.learner_model import MisconceptionRecord
from learnloop.vault.repository import vault_repository
from learnloop.ai.runs import finish_agent_run
from learnloop.diagnosis.diagnostic_gate import GateResult, run_discrimination_gate
from learnloop.ids import new_ulid
from learnloop.ai.usage import consume_client_usage
from learnloop.content.proposals.patches import (
    PatchApplyResult,
    apply_accepted_items,
    refuse_while_an_apply_is_outstanding,
    refuse_while_an_apply_names_items,
    reject_applied_items,
)
from learnloop.ops.vault_lock import vault_mutation_lock
from learnloop.vault.loader import load_vault
from learnloop.vault.models import (
    CAPABILITY_VOCABULARY,
    LoadedVault,
    learning_object_facet_union,
)
from learnloop.vault.paths import VaultPaths
from learnloop.vault.required_method import (
    is_source_statement,
    learning_object_method_targets,
    method_targets,
    normalize_required_method,
    rewrites_decided_statement,
    same_statement,
)


def request_authoring_proposal(
    client: AIProviderClient,
    context: AuthoringContext,
) -> AuthoringProposal:
    """Run the feature-owned authoring operation on a structured provider."""

    with reserve_vault_create_ids(context.vault_root):
        return execute_structured_operation(
            client,
            purpose="authoring",
            prompt=authoring_prompt(context),
            result_model=AuthoringProposal,
            legacy_capability="authoring",
            legacy_context=context,
        )


class AuthoringRequestRefused(ValueError):
    """A guarded authoring request was refused before it was sent (adaptive difficulty's A8
    revalidation): a refusal, never an ordinary provider or repair failure. Its message is generic:
    what the request quoted (withheld ids, facets, families) stays in the guard's log and the
    chained cause, never in a persisted run's error message."""


REFUSED_MESSAGE = "the commissioned authoring request was refused by its protection guard"
#: Why generated questions were not kept when the questions held from the learner could not be read.
UNSCREENED_MESSAGE = "the generated questions were not kept: the questions held from the learner could not be read"


def context_sources(context: AuthoringContext) -> list[dict[str, str | None]]:
    """The source identities an authoring context quotes (fix rounds 11-12, F34/F40): each source
    ref's extraction and spans (``{"kind": "span", ...}``; the whole extraction when it names no
    span) and each note it includes (``{"kind": "note", "note_id": ...}``: a canonical note is a
    source's text). A commissioned request's guard revalidates every one at every dispatch."""

    out: list[dict[str, str | None]] = []
    for ref in context.source_refs or []:
        extraction = ref.get("extraction_id") if isinstance(ref, dict) else getattr(ref, "extraction_id", None)
        spans = (ref.get("span_ids") if isinstance(ref, dict) else getattr(ref, "span_ids", None)) or []
        if not extraction:
            continue
        for span in (spans or [None]):
            out.append({"kind": "span", "extraction_id": str(extraction),
                        "span_id": None if span is None else str(span)})
    for note in context.notes or []:
        note_id = note.get("id") if isinstance(note, dict) else getattr(note, "id", None)
        if note_id:
            out.append({"kind": "note", "note_id": str(note_id)})
    return out


def _check_request(request_guard: Callable[..., None], context: AuthoringContext) -> None:
    try:
        # The serialized request and the source identities it quotes (fix round 11, F34).
        request_guard(authoring_prompt(context), sources=context_sources(context))
    except Exception as exc:  # noqa: BLE001 - any guard failure refuses the request (fail closed)
        raise AuthoringRequestRefused(REFUSED_MESSAGE) from exc


def _authoring_checkpoint(
    repository: Repository, client: AIProviderClient, context: AuthoringContext,
) -> ModelCheckpoint[AuthoringProposal]:
    return checkpointed(
        repository, purpose="authoring", prompt=authoring_prompt(context),
        schema=strict_output_schema(AuthoringProposal), settings=model_settings(client),
        result_model=AuthoringProposal,
    )


def dispatch_authoring_request(
    client: AIProviderClient,
    context: AuthoringContext,
    *,
    request_guard: Callable[..., None] | None = None,
    commissioned: bool = False,
    checkpoints: Repository | None = None,
    checkpoint_attempt: str | None = None,
    screen_response: Callable[[AuthoringProposal], AuthoringProposal] | None = None,
) -> AuthoringProposal:
    """The one place an authoring request is sent (fix round 10, R5): the first request and every
    repair. A commissioned request (adaptive difficulty's) is revalidated by ``request_guard`` on
    the serialized request immediately before it goes out, with protection read afresh; one that
    quotes withheld material, or whose protection cannot be read, is refused
    (:class:`AuthoringRequestRefused`). A commissioned request without a guard is refused too. Every
    other path (``commissioned=False``, no guard) sends exactly as before."""

    if commissioned and request_guard is None:
        raise AuthoringRequestRefused("a commissioned authoring request has no protection guard")
    if request_guard is not None:
        _check_request(request_guard, context)
    screen = screen_response or (lambda proposal: proposal)
    if checkpoints is not None:
        saved = _authoring_checkpoint(checkpoints, client, context)
        if checkpoint_attempt:
            saved = replace(saved, key=saved.key + ":attempt:" + checkpoint_attempt)
        proposal, reused = saved.answer(lambda: screen(request_authoring_proposal(client, context)))
        return screen(proposal) if reused else proposal
    return screen(request_authoring_proposal(client, context))


def list_proposals(root: Path) -> list[dict]:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    batches = repository.proposal_batches()
    for batch in batches:
        batch["items"] = repository.proposal_items(batch["id"])
    return batches


def _excerpt(text: str, limit: int = 280) -> str:
    collapsed = " ".join(text.split())
    return collapsed[:limit]


def build_authoring_context(
    vault: LoadedVault,
    *,
    subjects: list[str] | None = None,
    note_ids: list[str] | None = None,
    source_refs: list[dict] | None = None,
    instructions: str | None = None,
    focus_concepts: list[str] | None = None,
    focus_facets: list[str] | None = None,
    note_filter: Callable[[str], bool] | None = None,
    held: Collection[str] = frozenset(),
) -> AuthoringContext:
    """Assemble a deterministic authoring context from selected vault sources.

    Pure and Codex-free: the same vault state and selection produce the same
    context. Notes are filtered by id or by subject membership, and only short
    excerpts/locators are included to avoid overloading the model.
    ``note_filter`` (default: every note in scope) is asked of each note's
    excerpt, as the context would carry it; a note it refuses is left out.
    ``held`` (the items an assessment holds, ``exam_material.held_items``) is left out of the existing items the
    author is shown: their questions never go to a model before their administration ends (an author echoing one
    is refused on its own).
    """

    selected_subjects = sorted(subjects) if subjects else sorted(vault.subjects)
    subject_set = set(selected_subjects)

    notes: list[dict] = []
    for note in vault.notes.values():
        if note_ids is not None:
            if note.id not in note_ids:
                continue
        elif subjects is not None and not (set(note.subjects) & subject_set):
            continue
        excerpt = _excerpt(note.body)
        if note_filter is not None and not note_filter(excerpt):
            continue
        notes.append(
            {
                "id": note.id,
                "path": note.path,
                "source_type": note.source_type,
                "excerpt": excerpt,
            }
        )
    notes.sort(key=lambda entry: entry["id"])

    def _in_scope(item_subjects: list[str]) -> bool:
        if subjects is None:
            return True
        return bool(set(item_subjects) & subject_set)

    facet_vocabulary = _vault_evidence_facet_unions(vault)
    surface_families = _vault_surface_family_unions(vault)

    def _learning_object_entry(lo: Any) -> dict[str, Any]:
        entry = {
            "id": lo.id,
            "title": lo.title,
            "concept": lo.concept,
            "subjects": lo.subjects,
            "existing_evidence_facets": facet_vocabulary.get(lo.id, []),
            "existing_surface_families": surface_families.get(lo.id, []),
        }
        # Method-explicit items (owner rule 2026-10-13): a learning object
        # whose target IS a method says so; only then may an item require it.
        # Absent otherwise, so other learning objects' context is unchanged.
        targets = learning_object_method_targets(vault, lo.id, facet_vocabulary.get(lo.id, []))
        if targets:
            entry["required_method_targets"] = targets
        return entry

    learning_objects = [
        _learning_object_entry(lo)
        for lo in sorted(vault.learning_objects.values(), key=lambda lo: lo.id)
        if _in_scope(lo.subjects)
    ]
    practice_items = [
        {"id": item.id, "learning_object_id": item.learning_object_id, "prompt": _excerpt(item.prompt, 120)}
        for item in sorted(vault.practice_items.values(), key=lambda item: item.id)
        if _in_scope(vault.subjects_for_item(item)) and item.id not in held
    ]
    concepts = [
        {"id": concept_id, "title": concept.title}
        for concept_id, concept in sorted(vault.concepts.items())
    ]
    goals = [
        {"id": goal.id, "title": goal.title, "concept_anchors": goal.facet_scope.concepts}
        for goal in vault.goals
        if goal.status == "active"
    ]

    resolved_refs = list(source_refs or [])
    source_ids = sorted({note["id"] for note in notes} | {str(ref.get("ref_id")) for ref in resolved_refs})

    return AuthoringContext(
        vault_root=str(vault.root),
        source_ids=source_ids,
        instructions=instructions,
        subjects=selected_subjects,
        source_refs=resolved_refs,
        concepts=concepts,
        notes=notes,
        learning_objects=learning_objects,
        practice_items=practice_items,
        goals=goals,
        focus_concepts=list(focus_concepts or []),
        focus_facets=list(focus_facets or []),
    )


def _vault_evidence_facet_unions(vault: LoadedVault) -> dict[str, list[str]]:
    """Per-LO union of canonical evidence facet ids across blueprints and items.

    Blueprints are the authoritative LO -> facet mapping. Including practice
    items as a legacy fallback preserves useful vocabulary for pre-blueprint
    vaults and includes retired items: a registered facet stays canonical even
    when its last item is retired.
    """

    unions: dict[str, set[str]] = {}
    for lo in vault.learning_objects.values():
        unions.setdefault(lo.id, set()).update(
            vault.canonical_facet_id(facet) for facet in learning_object_facet_union(lo)
        )
    for item in vault.practice_items.values():
        unions.setdefault(item.learning_object_id, set()).update(
            vault.canonical_facet_id(facet) for facet in item.evidence_facets
        )
    return {lo_id: sorted(facets) for lo_id, facets in unions.items() if facets}


def _vault_surface_family_unions(vault: LoadedVault) -> dict[str, list[str]]:
    unions: dict[str, set[str]] = {}
    for item in vault.practice_items.values():
        if item.surface_family:
            unions.setdefault(item.learning_object_id, set()).add(str(item.surface_family))
    return {lo_id: sorted(families) for lo_id, families in unions.items() if families}


def authoring_context_stats(context: AuthoringContext) -> dict[str, Any]:
    context_payload = asdict(context)
    context_json = json.dumps(context_payload, sort_keys=True, ensure_ascii=False)
    prompt = authoring_prompt(context)
    schema_json = json.dumps(strict_output_schema(AuthoringProposal), sort_keys=True, ensure_ascii=False)
    total_chars = len(prompt) + len(schema_json)
    sections = {
        "source_refs": context.source_refs,
        "concepts": context.concepts,
        "notes": context.notes,
        "learning_objects": context.learning_objects,
        "practice_items": context.practice_items,
        "goals": context.goals,
    }
    return {
        "counts": {
            "subjects": len(context.subjects),
            "source_refs": len(context.source_refs),
            "concepts": len(context.concepts),
            "notes": len(context.notes),
            "learning_objects": len(context.learning_objects),
            "practice_items": len(context.practice_items),
            "goals": len(context.goals),
        },
        "chars": {
            "context": len(context_json),
            "prompt": len(prompt),
            "output_schema": len(schema_json),
            "prompt_plus_schema": total_chars,
            "sections": {
                name: len(json.dumps(value, sort_keys=True, ensure_ascii=False))
                for name, value in sections.items()
            },
        },
        "approx_tokens": {
            "prompt_plus_schema": ceil(total_chars / 4),
        },
    }


def authoring_context_hash(context: AuthoringContext) -> str:
    payload = {
        "vault_root": context.vault_root,
        "source_ids": context.source_ids,
        "instructions": context.instructions,
        "subjects": context.subjects,
        "source_refs": context.source_refs,
        "concepts": context.concepts,
        "notes": context.notes,
        "learning_objects": context.learning_objects,
        "practice_items": context.practice_items,
        "goals": context.goals,
        "focus_concepts": context.focus_concepts,
        "focus_facets": context.focus_facets,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class DiagnosticTarget:
    """Relational review context for a diagnostic-authoring proposal (spec §5.3).

    Resolved from the intervention need at review time. ``demonstrated_facets`` and
    ``source_surface_family`` are read from the need's ``diagnostic_focus`` snapshot
    (taken at need-creation), never from live learner state, so a proposal validates
    identically regardless of when it is reviewed. ``implicated_facets`` (the union
    of the targeted beliefs' facets) backs the soft footprint warning.
    """

    need_id: str
    misconception_ids: list[str]
    misconception_statements: dict[str, str]
    source_practice_item_id: str | None
    source_surface_family: str | None
    demonstrated_facets: list[str]
    implicated_facets: list[str] = field(default_factory=list)


def diagnostic_target_from_need(need: dict[str, Any]) -> DiagnosticTarget:
    """Build a :class:`DiagnosticTarget` from an intervention need row (spec §5.3)."""

    focus = need.get("diagnostic_focus") if isinstance(need.get("diagnostic_focus"), dict) else {}
    focus = focus or {}
    return DiagnosticTarget(
        need_id=str(need["id"]),
        misconception_ids=[str(mc) for mc in (focus.get("misconception_ids") or [])],
        misconception_statements={
            str(k): str(v) for k, v in (focus.get("misconception_statements") or {}).items()
        },
        source_practice_item_id=focus.get("source_practice_item_id") or need.get("practice_item_id"),
        source_surface_family=focus.get("source_surface_family"),
        demonstrated_facets=[str(f) for f in (focus.get("demonstrated_facets") or [])],
        implicated_facets=[str(f) for f in (focus.get("implicated_facets") or [])],
    )


def _diagnostic_payload_fatal_misconception_ids(payload: dict[str, Any]) -> set[str]:
    rubric = payload.get("grading_rubric")
    if not isinstance(rubric, dict):
        return set()
    ids: set[str] = set()
    for fatal_error in rubric.get("fatal_errors", []) or []:
        if isinstance(fatal_error, dict) and fatal_error.get("misconception_id"):
            ids.add(str(fatal_error["misconception_id"]))
    return ids


def diagnostic_review_errors(item: AuthoringProposalItem, context: DiagnosticTarget | None) -> list[str]:
    """Hard §5.3 validation errors for a diagnostic-authoring item.

    A missing context on a diagnostic item is itself a hard error (the relational
    checks must not silently soften). With context: no fatal error keyed to one of
    the target misconception ids; missing ``misconception_consistent_answer``;
    ``surface_family`` equal to the source item's.
    """

    if context is None:
        return ["missing_diagnostic_target_context"]
    if item.item_type != "practice_item":
        return []
    payload = item.payload.model_dump(mode="json", exclude_none=True)
    errors: list[str] = []
    fatal_mc_ids = _diagnostic_payload_fatal_misconception_ids(payload)
    if not (fatal_mc_ids & set(context.misconception_ids)):
        errors.append("diagnostic_missing_keyed_fatal_error")
    if _missing(payload.get("misconception_consistent_answer")):
        errors.append("diagnostic_missing_misconception_consistent_answer")
    surface_family = payload.get("surface_family")
    if (
        surface_family is not None
        and context.source_surface_family is not None
        and surface_family == context.source_surface_family
    ):
        errors.append("diagnostic_surface_family_matches_source")
    return errors


def diagnostic_review_warnings(item: AuthoringProposalItem, context: DiagnosticTarget | None) -> list[str]:
    """Soft §5.3 warnings: footprint exceeds implicated set / hits demonstrated facets."""

    if context is None or item.item_type != "practice_item":
        return []
    payload = item.payload.model_dump(mode="json", exclude_none=True)
    evidence_facets = set(_string_list(payload.get("evidence_facets")))
    warnings: list[str] = []
    implicated = set(context.implicated_facets)
    if implicated and not evidence_facets <= implicated:
        warnings.append("diagnostic_footprint_exceeds_implicated_facets")
    intersecting = sorted(evidence_facets & set(context.demonstrated_facets))
    for facet in intersecting:
        warnings.append(f"diagnostic_footprint_hits_demonstrated_facet:{facet}")
    return warnings


def evaluate_review_policy(
    item: AuthoringProposalItem,
    vault: LoadedVault,
    *,
    source_refs: list[SourceRef] | None = None,
    context: DiagnosticTarget | None = None,
) -> str:
    """Resolve an item's effective review route under the auto-apply-low-risk policy.

    Returns one of ``auto_apply``, ``review_required``, or ``reject``. Auto-apply
    is only returned for direct, source-grounded creation of Learning Objects /
    Practice Items with resolvable source refs and no id collision.

    When ``context`` is supplied (a diagnostic-authoring item, spec §5.3) the
    relational checks run: any hard :func:`diagnostic_review_errors` route to
    ``reject``; otherwise a diagnostic item is never auto-applied — the sim gate
    (§6) is the only thing that can later promote it — so it is ``review_required``.
    ``context=None`` keeps today's behavior for ordinary authoring proposals.
    """

    if context is not None:
        if diagnostic_review_errors(item, context):
            return "reject"
        return "review_required"

    if item.review_route == "reject":
        return "reject"
    if source_refs is not None and _unresolved_source_ref_ids(vault, source_refs, item.source_ref_ids):
        return "reject"
    if item.operation != "create" or item.item_type not in {"learning_object", "practice_item", "concept_edge"}:
        return "review_required"
    if not item.source_ref_ids:
        return "review_required"
    if source_refs is not None and not _has_direct_grounding(source_refs, item.source_ref_ids):
        return "review_required"
    if _has_id_collision(item, vault):
        return "review_required"
    if _generated_practice_audit_error(item) is not None:
        return "review_required"
    if item.review_route == "auto_apply":
        return "auto_apply"
    return "review_required"


def _has_id_collision(item: AuthoringProposalItem, vault: LoadedVault) -> bool:
    candidate_id = item.proposed_entity_id or getattr(item.payload, "id", None)
    if candidate_id is None and item.item_type == "concept_edge":
        payload = item.payload.model_dump(mode="json", exclude_none=True)
        candidate_id = _default_edge_id(payload)
    if candidate_id is None:
        return False
    if item.item_type == "learning_object":
        return candidate_id in vault.learning_objects
    if item.item_type == "practice_item":
        return candidate_id in vault.practice_items
    if item.item_type == "concept_edge":
        return any(edge.id == candidate_id for edge in vault.edges)
    return False


def generate_authoring_proposal(
    root: Path,
    codex_client: AIProviderClient,
    *,
    subjects: list[str] | None = None,
    note_ids: list[str] | None = None,
    source_refs: list[dict[str, Any]] | None = None,
    instructions: str | None = None,
    focus_concepts: list[str] | None = None,
    focus_facets: list[str] | None = None,
    model: str | None = None,
    codex_revision: str | None = None,
    merge_context_source_refs: bool = False,
    row_transform: Callable[[list[dict[str, Any]]], None] | None = None,
    prompt_version: str | None = None,
    clock: Clock | None = None,
    vault_view: Callable[[LoadedVault, Any], LoadedVault] | None = None,
    request_guard: Callable[..., None] | None = None,
    part_requests: list[dict[str, Any]] | None = None,
    checkpoint_scope: str | None = None,
    progress: Callable[[int, int], None] | None = None,
    part_status: Callable[[list[dict[str, Any]]], None] | None = None,
    part_scopes: list[str] | None = None,
    applied_patch_ids: Sequence[str] = (),
    note_filter: Callable[[str], bool] | None = None,
) -> str:
    """Run authoring generation through a AIProviderClient and persist the result.

    The agent run is recorded before the call and completed/failed afterwards so
    every persisted proposal batch has agent-run lineage.

    ``row_transform`` is an optional, default-off seam (spec_tutor_promotion.md §3
    Step 3): it is invoked once on the final persisted rows AFTER validation/repair
    and BEFORE persist + ``auto_apply_rows``, so a caller can downgrade a row's
    ``_auto_apply`` flag or patch its payload (e.g. force review, add a tag)
    without the route ever leaking to auto-apply. It mutates the rows in place.

    ``vault_view`` and ``request_guard`` (default off): adaptive difficulty's commissioned path
    builds the context from the vault its material view sees, and revalidates the serialized
    request before anything is recorded or sent; a guard that raises refuses the request.

    ``part_requests`` overrides subjects/instructions per authoring call. A
    ``checkpoint_scope`` keeps their original contexts across retries and saves
    each answer, including repair, before use. Each part is validated, judged
    against applied rows, and applied before the next call. ``progress`` counts
    finished parts; ``part_status`` exposes their proposals and failures.

    ``part_scopes`` (one per part, in place of ``checkpoint_scope``) gives each
    part a scope of its own: its frozen request is ``<scope>:requests`` and its
    prepared proposal ``<scope>:part:0``, so neither depends on which other parts
    were asked with it. ``applied_patch_ids`` names earlier proposals whose
    applied rows every part is judged against, as it is against its own call's.
    ``note_filter`` decides which notes' excerpts the contexts carry
    (:func:`build_authoring_context`).
    """

    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    context_vault = vault_view(vault, repository) if vault_view is not None else vault
    held = frozenset(held_items(repository))
    context = build_authoring_context(
        context_vault,
        subjects=subjects,
        note_ids=note_ids,
        source_refs=source_refs,
        instructions=instructions,
        focus_concepts=focus_concepts,
        focus_facets=focus_facets,
        note_filter=note_filter,
        held=held,
    )
    contexts = [build_authoring_context(
        context_vault, note_ids=note_ids, source_refs=source_refs,
        focus_concepts=focus_concepts, focus_facets=focus_facets, note_filter=note_filter, held=held,
        **{key: value for key, value in part.items() if key != "topic_id"},
    ) for part in part_requests] if part_requests is not None else [context]
    checkpoints = repository if checkpoint_scope is not None or part_scopes is not None else None
    if part_scopes is not None:
        if part_requests is None or len(part_scopes) != len(contexts):
            raise ValueError("part_scopes needs one scope per part request")
        # Each part's request is frozen under its own scope, so a part asked
        # again in another company is the same request, already paid for.
        frozen = [ModelCheckpoint(repository, scope + ":requests", "authoring_requests", dict).answer(
            lambda part=part: {"context": asdict(context), "parts": [asdict(part)]})[0]
            for scope, part in zip(part_scopes, contexts, strict=True)]
        context = AuthoringContext(**frozen[0]["context"]) if frozen else context
        contexts = [AuthoringContext(**prepared["parts"][0]) for prepared in frozen]
    elif checkpoint_scope is not None:
        # Freeze the requests before paying: unrelated vault edits during a
        # retry must not turn already-saved topic answers into new requests.
        snapshot = ModelCheckpoint(repository, checkpoint_scope + ":requests", "authoring_requests", dict)
        prepared, _ = snapshot.answer(lambda: {
            "context": asdict(context), "parts": [asdict(part) for part in contexts],
        })
        context = AuthoringContext(**prepared["context"])
        contexts = [AuthoringContext(**part) for part in prepared["parts"]]
    if request_guard is not None:
        # Checked before the agent run is recorded, and again at dispatch with fresh protection.
        _check_request(request_guard, context)
    now = utc_now_iso(clock)
    provider_fields = _agent_provider_fields(codex_client, model=model, provider_revision=codex_revision)
    agent_run_id = repository.insert_agent_run(
        {
            "id": new_ulid(),
            "purpose": "authoring",
            **provider_fields,
            "prompt_template": "authoring",
            "prompt_version": prompt_version or AUTHORING_PROMPT_VERSION,
            "input_context_hash": authoring_context_hash(context),
            "output_schema": "AuthoringProposal",
            "started_at": now,
            "status": "running",
        }
    )
    try:
        if part_requests is not None and checkpoints is not None:
            receipts = ([f"{scope}:part:0" for scope in part_scopes] if part_scopes is not None
                        else [f"{checkpoint_scope}:part:{index}" for index in range(len(contexts))])
            return _apply_authoring_parts(
                root, codex_client, repository, contexts, part_requests, receipts,
                agent_run_id, provider_fields["provider"] or "codex", now,
                merge_context_source_refs, row_transform, progress, part_status, clock, request_guard,
                applied_patch_ids,
            )
        proposal = dispatch_authoring_request(
            codex_client, context, request_guard=request_guard,
            commissioned=request_guard is not None, checkpoints=checkpoints,
            screen_response=lambda proposal: held_question_batch_text(
                proposal, reproduces_held_question(load_vault(root), repository)),
        )
    except Exception as exc:
        finish_agent_run(
            repository, agent_run_id, codex_client,
            status="failed", error_message=str(exc), clock=clock,
        )
        raise
    finish_agent_run(repository, agent_run_id, codex_client, clock=clock)
    prepared = _prepare_authoring_part(
        root, codex_client, repository, context, proposal, agent_run_id,
        provider_fields["provider"] or "codex", now, merge_context_source_refs,
        row_transform, request_guard=request_guard, checkpoints=checkpoints,
    )
    patch_id = repository.persist_proposal_batch(prepared["batch"], prepared["rows"])
    auto_apply_rows(root, patch_id, prepared["rows"])
    return patch_id


#: Said on a batch whose author returned a question still held from the learner (no words of it).
HELD_QUESTION_LEFT_OUT = ("{count} generated question(s) left out: each repeated a question held for an exam or a "
                          "check.")


def reproduces_held_question(vault: LoadedVault, repository: Repository) -> Callable[[AuthoringProposalItem], bool]:
    """Whether a generated practice item reproduces a question still held from the learner (an exam item, a delayed
    check published or sealed, other exam material): ``practice_leakage.held_question_screen``. The author is not
    shown a held item, but nothing stops it returning one under a new id, so every generated practice payload is
    screened before it is repaired, gated by a model, or persisted where the learner sees it (the review queue,
    auto-apply)."""

    screen = None

    def reproduces(item: AuthoringProposalItem) -> bool:
        nonlocal screen
        if item.item_type != "practice_item":
            return False
        if screen is None:
            try:
                screen = held_question_screen(vault, repository)
            except HeldQuestionsUnreadable as exc:
                # Fail closed, as the request guard does: nothing is persisted, repaired or sent again.
                raise AuthoringRequestRefused(UNSCREENED_MESSAGE) from exc
        return bool(screen(item.payload.model_dump(mode="json", exclude_none=True)))

    return reproduces


def without_held_questions(proposal: AuthoringProposal, reproduces: Callable[[AuthoringProposalItem], bool]
                           ) -> AuthoringProposal:
    """``proposal`` without the practice items that reproduce a held question, saying how many were left out."""

    kept = [item for item in proposal.items if not reproduces(item)]
    left_out = len(proposal.items) - len(kept)
    if not left_out:
        return proposal
    note = HELD_QUESTION_LEFT_OUT.format(count=left_out)
    return _content_free_batch(proposal.model_copy(update={"items": kept}), note)


def _content_free_batch(proposal: AuthoringProposal, note: str) -> AuthoringProposal:
    # The validator reads "generated" in a rationale as an audit obligation; masking must retain that classification.
    return proposal.model_copy(update={
        "summary": note, "items": [item.model_copy(update={
            "rationale": note if _looks_source_linked_generated(item) else note.replace("generated ", ""),
        }) for item in proposal.items],
    })


def held_question_batch_text(proposal: AuthoringProposal, reproduces: Callable[[AuthoringProposalItem], bool]
                             ) -> AuthoringProposal:
    """Mask batch prose before a paid answer is checkpointed; the item filter still counts the removed rows."""

    count = sum(reproduces(item) for item in proposal.items)
    return _content_free_batch(proposal, HELD_QUESTION_LEFT_OUT.format(count=count)) if count else proposal


def _prepare_authoring_part(root, codex_client, repository, context, proposal, agent_run_id,
                            provider, now, merge_context_source_refs, row_transform, *,
                            request_guard=None, checkpoints=None, applied_rows=None):
    vault = load_vault(root)
    if merge_context_source_refs:
        proposal = _proposal_with_context_source_refs(proposal, context.source_refs)
    reproduces = reproduces_held_question(vault, repository)
    screened = without_held_questions(proposal, reproduces)
    all_filtered = bool(proposal.items) and not screened.items
    proposal = screened
    rows = [
        proposal_item_row(item, now, vault=vault, proposal=proposal, provider=provider)
        for item in proposal.items
    ]
    proposal, rows = _repair_invalid_proposal_items(
        codex_client,
        context,
        proposal,
        rows,
        vault=vault,
        provider=provider,
        now=now,
        request_guard=request_guard,
        checkpoints=checkpoints,
        reproduces=reproduces,
    )
    # Whole-call authoring already closed its run before repair, so add those
    # tokens. Streaming closes once at the end; draining here would erase its
    # accumulated usage when that close consumes the client's accumulator.
    if applied_rows is None:
        repository.add_agent_run_usage(agent_run_id, consume_client_usage(codex_client))
    if row_transform is not None:
        if applied_rows is None:
            row_transform(rows)
        else:
            row_transform(rows, applied_rows=applied_rows)
    proposal_payload = proposal.model_dump(mode="json", exclude_none=False)
    return {"batch": {
            "id": new_ulid(),
            "agent_run_id": agent_run_id,
            "purpose": "authoring",
            "source_refs": proposal_payload["source_refs"],
            "summary": proposal.summary,
            "created_at": now,
            "updated_at": now,
        }, "rows": rows, "all_questions_filtered": all_filtered}


def _authoring_part_receipt(repository, key):
    receipt = ModelCheckpoint(repository, key, "authoring_part", dict)
    saved = receipt.load()
    attempt = 0
    # Older empty receipts predate the explicit flag; replaying one can never produce a question to review.
    while saved and (saved.get("all_questions_filtered") or (
        not saved.get("rows") and "generated question(s) left out:" in saved.get("batch", {}).get("summary", "")
    )):
        attempt += 1
        receipt = ModelCheckpoint(repository, f"{key}:retry:{attempt}", "authoring_part", dict)
        saved = receipt.load()
    return receipt, saved, receipt.key if attempt else None


def _apply_authoring_parts(root, client, repository, contexts, parts, receipt_keys, agent_run_id,
                           provider, now, merge_refs, judge, progress, part_status, clock, request_guard,
                           applied_patch_ids=()):
    slots = [_authoring_part_receipt(repository, key) for key in receipt_keys]
    receipts, prepared, attempts = zip(*slots, strict=True)
    states = [{"topic_id": part["topic_id"], **({"patch_id": saved["batch"]["id"]} if saved else {})}
              for part, saved in zip(parts, prepared, strict=True)]
    completed = set()

    def describe(index):
        rows = repository.proposal_items(states[index]["patch_id"])
        pending = [row for row in rows if not row.get("applied_change_batch_id")]
        # A written, valid question held for review is finished writing: it waits in the
        # review queue, and asking the model again would write nothing new. Only a refused
        # (invalid) row, or an empty answer, fails the topic.
        if any(row.get("validation_status") == "invalid" for row in pending) or not rows:
            reasons = [error for row in pending for error in row.get("validation_errors", [])]
            states[index]["error"] = "; ".join(reasons) or "Questions need review before applying"
        else:
            states[index].pop("error", None)

    for index, saved in enumerate(prepared):
        if saved and repository.proposal_batch(saved["batch"]["id"]):
            pending = {row["id"] for row in repository.pending_proposal_items(saved["batch"]["id"])}
            if not any(row.get("_auto_apply") and row["id"] in pending for row in saved["rows"]):
                completed.add(index)
                describe(index)

    def report():
        if part_status is not None:
            part_status(states)
        if progress is not None:
            progress(sum(not states[index].get("error") for index in completed), len(contexts))

    report()
    failures = []
    for index, context in enumerate(contexts):
        if index in completed:
            continue
        saved = prepared[index]
        if saved is None:
            # When this topic's writing was asked for, for a waiting screen: which topic is being written, since
            # when, and (with ``written_at``) how long this library's topics take. Facts only; nothing reads them back.
            states[index]["started_at"] = utc_now_iso(clock)
            report()
            try:
                proposal = dispatch_authoring_request(
                    client, context, checkpoints=repository, request_guard=request_guard,
                    commissioned=request_guard is not None, checkpoint_attempt=attempts[index],
                    screen_response=lambda proposal: held_question_batch_text(
                        proposal, reproduces_held_question(load_vault(root), repository)),
                )
                earlier = [*applied_patch_ids, *(state["patch_id"] for state in states if state.get("patch_id"))]
                applied = [{**row, "payload": row.get("edited_payload") or row["payload"]}
                           for patch_id in dict.fromkeys(earlier)
                           for row in repository.proposal_items(patch_id)
                           if row.get("decision") == "accepted" and row.get("applied_change_batch_id")]
                saved = _prepare_authoring_part(
                    root, client, repository, context, proposal, agent_run_id, provider, now,
                    merge_refs, judge, checkpoints=repository, applied_rows=applied, request_guard=request_guard,
                )
            except CodexInterrupted:
                raise
            except (CodexUnavailable, TimeoutError) as exc:
                states[index]["error"] = str(exc)
                failures.append(exc)
                report()
                continue
            # Save the proposal AND its apply selection before either can have
            # effects. A crash after apply must resume these same row ids.
            receipts[index].save(saved)
        if saved.get("all_questions_filtered"):
            states[index] = {
                "topic_id": parts[index]["topic_id"], "status": "all_questions_filtered",
                "error": f"No new questions were written for {parts[index]['topic_id']} this time.",
            }
            report()
            continue
        patch_id = saved["batch"]["id"]
        started = states[index].get("started_at")
        states[index] = {"topic_id": parts[index]["topic_id"], "patch_id": patch_id,
                         **({"started_at": started} if started else {})}
        if repository.proposal_batch(patch_id) is None:
            repository.persist_proposal_batch(saved["batch"], saved["rows"])
        report()
        pending = {row["id"] for row in repository.pending_proposal_items(patch_id)}
        auto_apply_rows(root, patch_id, [row for row in saved["rows"] if row["id"] in pending])
        repository.bump_queue_revision(clock=clock)
        completed.add(index)
        describe(index)
        if started:
            states[index]["written_at"] = utc_now_iso(clock)
        report()
    if failures:
        # The runner gives this collection one automatic retry, with successful
        # parts skipped. No per-topic retry here multiplies that allowance.
        missing = ", ".join(state["topic_id"] for state in states if state.get("error"))
        raise AIInvalidOutput(f"Questions still needed for {missing}: {failures[-1]}") from failures[-1]
    refused = [state["topic_id"] for state in states if state.get("error") and state.get("status") != "all_questions_filtered"]
    empty = [state["error"] for state in states if state.get("status") == "all_questions_filtered"]
    if refused or empty:
        raise ValueError(" ".join([*empty, *(["Questions need review for " + ", ".join(refused)] if refused else [])]))
    finish_agent_run(repository, agent_run_id, client, clock=clock)
    return states[-1]["patch_id"]


def build_diagnostic_authoring_context(
    vault: LoadedVault,
    repository: Repository,
    need: dict[str, Any],
) -> AuthoringContext:
    """Package ⟨belief, learner answer, grader evidence, source item⟩ for authoring (spec §5.1).

    Reuses :class:`AuthoringContext` (least invasive): the §5.2 constraints plus a
    ``DIAGNOSTIC_TARGET`` JSON block ride in the ``instructions`` field, so the
    existing ``run_authoring_proposal`` path and fake clients work unchanged. The
    demonstrated facets come from the need's ``diagnostic_focus`` snapshot, not live
    state (§5.3).
    """

    target = diagnostic_target_from_need(need)
    learning_object_id = need.get("learning_object_id")
    records = [repository.misconception(mc_id) for mc_id in target.misconception_ids]
    misconception_blocks = [
        {"id": r.id, "statement": r.statement, "signature": r.signature, "facet_ids": r.facet_ids}
        for r in records
        if r is not None
    ]
    attempt = repository.fetch_practice_attempt(str(need.get("attempt_id") or "")) or {}
    learner_answer_md = attempt.get("learner_answer_md")
    grader_evidence: list[dict[str, Any]] = []
    for event in repository.error_events_for_attempt(str(need.get("attempt_id") or "")):
        event_mc = event.get("misconception_id")
        if event_mc is not None and event_mc not in target.misconception_ids:
            continue
        grader_evidence.append(
            {
                "misconception_id": event_mc,
                "statement": event.get("misconception_statement"),
                "misconception_consistent_answer": event.get("misconception_consistent_answer"),
                "repair_plan": event.get("repair_plan"),
            }
        )
    source_item = vault.practice_items.get(str(target.source_practice_item_id or ""))
    source_block = None
    # The block carries the source item's question and key to the author: not while an assessment holds it.
    if source_item is not None and held_item(repository, source_item.id) is None:
        expected = source_item.expected_answer
        source_block = {
            "id": source_item.id,
            "prompt": _excerpt(source_item.prompt, 400),
            "expected_answer": expected if isinstance(expected, str) else "(structured answer)",
            "surface_family": source_item.surface_family,
            "evidence_facets": list(source_item.evidence_facets),
        }
    target_payload = {
        "learning_object_id": learning_object_id,
        "misconceptions": misconception_blocks,
        "learner_answer_md": learner_answer_md,
        "grader_evidence": grader_evidence,
        "source_item": source_block,
        "demonstrated_facets": target.demonstrated_facets,
        "implicated_facets": target.implicated_facets,
    }
    instructions = (
        DIAGNOSTIC_AUTHORING_PROMPT
        + "\n\nDIAGNOSTIC_TARGET:\n"
        + json.dumps(target_payload, sort_keys=True, ensure_ascii=False)
    )
    learning_object = vault.learning_objects.get(str(learning_object_id or ""))
    subjects = list(learning_object.subjects) if learning_object is not None else None
    return build_authoring_context(vault, subjects=subjects, instructions=instructions,
                                   held=frozenset(held_items(repository)))


def _diagnostic_proposal_item_row(
    item: AuthoringProposalItem,
    now: str,
    *,
    vault: LoadedVault,
    proposal: AuthoringProposal,
    provider: str,
    context: DiagnosticTarget,
) -> dict[str, Any]:
    """Persisted row for a diagnostic-authoring item: base validation + §5.3 checks.

    Diagnostic items are never auto-applied (the sim gate is the only promoter);
    the relational §5.3 errors/warnings are surfaced exactly like the ordinary
    ``_validation_errors``/``_validation_warnings`` on the row.
    """

    row = proposal_item_row(item, now, vault=vault, proposal=proposal, provider=provider)
    row["_auto_apply"] = False
    if item.item_type != "practice_item":
        return row
    errors = _dedupe_preserve_order(
        _validation_errors(item, vault, proposal.source_refs, proposal=proposal)
        + diagnostic_review_errors(item, context)
    )
    warnings = _dedupe_preserve_order(
        _validation_warnings(item, vault, proposal=proposal) + diagnostic_review_warnings(item, context)
    )
    if errors:
        row["validation_status"] = "invalid"
        row["validation_errors"] = errors
    elif warnings:
        row["validation_status"] = "warning"
        row["validation_errors"] = warnings
    else:
        row["validation_status"] = "valid"
        row["validation_errors"] = []
    return row


def _gate_target_record(
    payload: dict[str, Any],
    target: DiagnosticTarget,
    records_by_id: dict[str, MisconceptionRecord],
) -> MisconceptionRecord | None:
    """The registry belief a generated item is gated against (its keyed fatal, else first)."""

    fatal_mc_ids = _diagnostic_payload_fatal_misconception_ids(payload)
    for mc_id in target.misconception_ids:
        if mc_id in fatal_mc_ids and mc_id in records_by_id:
            return records_by_id[mc_id]
    for mc_id in target.misconception_ids:
        if mc_id in records_by_id:
            return records_by_id[mc_id]
    return None


def _reopen_need_after_gate_failure(
    repository: Repository,
    *,
    need_id: str,
    patch_id: str,
    item_id: str | None,
    results: list[GateResult],
    need: dict[str, Any],
) -> None:
    """Reopen the need with the sim estimates attached (spec §6 reopen).

    Mirrors ``_reopen_diagnostic_needs_for_rejected_items``' blocked_reason
    convention (``diagnostic_proposal_rejected:<patch>:<item>``) and appends
    ``last_gate_result`` into ``diagnostic_focus`` so the next generation round
    sees the (sens, spec) estimates + failure reason.
    """

    blocked_reason = f"diagnostic_proposal_rejected:{patch_id}"
    if item_id:
        blocked_reason = f"{blocked_reason}:{item_id}"
    focus = dict(need.get("diagnostic_focus") or {})
    focus["last_gate_result"] = [result.as_dict() for result in results]
    repository.update_intervention_need_diagnostic_focus(need_id, focus)
    repository.update_intervention_need_status(need_id, status="pending", blocked_reason=blocked_reason)


def generate_diagnostic_proposal(
    root: Path,
    client: AIProviderClient,
    *,
    need_id: str,
    model: str | None = None,
    clock: Clock | None = None,
) -> str:
    """Author a discriminating diagnostic from a pending misconception need (spec §5/§6).

    Builds the §5.1 context, runs generation, validates each item against the
    §5.3 ``DiagnosticTarget``, persists (never auto-applying — review_required at
    most), links the need (``diagnostic_proposal_queued:<patch>[:<item>]``), then
    runs the §6 sim discrimination gate per generated item. Gate pass seeds the
    discrimination row and leaves the item for review; gate failure rejects the
    item and reopens the need with the estimates attached.
    """

    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    need = repository.intervention_need(need_id)
    if need is None:
        raise ValueError(f"Intervention need {need_id} not found")
    target = diagnostic_target_from_need(need)
    if not target.misconception_ids:
        raise ValueError(f"Intervention need {need_id} carries no misconception_ids for diagnostic authoring")
    records_by_id: dict[str, MisconceptionRecord] = {}
    for mc_id in target.misconception_ids:
        record = repository.misconception(mc_id)
        if record is not None:
            records_by_id[mc_id] = record

    context = build_diagnostic_authoring_context(vault, repository, need)
    now = utc_now_iso(clock)
    provider_fields = _agent_provider_fields(client, model=model, provider_revision=None)
    agent_run_id = repository.insert_agent_run(
        {
            "id": new_ulid(),
            "purpose": "diagnostic_authoring",
            **provider_fields,
            "prompt_template": "diagnostic_authoring",
            "prompt_version": DIAGNOSTIC_AUTHORING_PROMPT_VERSION,
            "input_context_hash": authoring_context_hash(context),
            "output_schema": "AuthoringProposal",
            "started_at": now,
            "status": "running",
        }
    )
    try:
        proposal = dispatch_authoring_request(client, context)
    except (CodexUnavailable, TimeoutError, ValueError) as exc:
        finish_agent_run(
            repository, agent_run_id, client,
            status="failed", error_message=str(exc), clock=clock,
        )
        raise
    finish_agent_run(repository, agent_run_id, client, clock=clock)

    provider = provider_fields["provider"] or "codex"
    # Before the rows and the discrimination gate (which grades each item with the model).
    screened = without_held_questions(proposal, reproduces_held_question(vault, repository))
    left_out = len(proposal.items) - len(screened.items)
    proposal = screened
    proposal_payload = proposal.model_dump(mode="json", exclude_none=False)
    rows = [
        _diagnostic_proposal_item_row(
            item, now, vault=vault, proposal=proposal, provider=provider, context=target
        )
        for item in proposal.items
    ]
    practice_rows = [
        (row, item) for row, item in zip(rows, proposal.items, strict=True) if item.item_type == "practice_item"
    ]
    primary_item_id = practice_rows[0][0]["payload"].get("id") if practice_rows else None
    patch_id = repository.persist_proposal_batch(
        {
            "id": new_ulid(),
            "agent_run_id": agent_run_id,
            "purpose": "diagnostic_authoring",
            "source_refs": proposal_payload["source_refs"],
            "summary": proposal.summary,
            "created_at": now,
            "updated_at": now,
        },
        rows,
    )

    if not practice_rows and left_out:
        # Every question it wrote repeated a held one: the need stays open, as after a gate rejection.
        repository.update_intervention_need_status(
            need_id, status="pending", blocked_reason=f"diagnostic_proposal_rejected:{patch_id}")
        return patch_id
    blocked_reason = f"diagnostic_proposal_queued:{patch_id}"
    if primary_item_id:
        blocked_reason = f"{blocked_reason}:{primary_item_id}"
    repository.update_intervention_need_status(need_id, status="fulfilled", blocked_reason=blocked_reason)

    # spec §6: sim discrimination gate, post-generation / pre-queue. Rejects any
    # item whose planted/clean simulation does not clear the lower-bound thresholds.
    failed_row_ids: list[str] = []
    failure_results: list[GateResult] = []
    failed_item_ids: list[str] = []
    for row, _item in practice_rows:
        payload = row["payload"]
        record = _gate_target_record(payload, target, records_by_id)
        if record is None:
            continue
        result = run_discrimination_gate(
            vault,
            repository,
            item=payload,
            misconception=record,
            grading_client=client,
            clock=clock,
        )
        if not result.accepted:
            failed_row_ids.append(row["id"])
            failure_results.append(result)
            failed_item_ids.append(str(payload.get("id") or ""))
    if failed_row_ids:
        repository.set_proposal_item_decision(patch_id, "rejected", failed_row_ids)
        _reopen_need_after_gate_failure(
            repository,
            need_id=need_id,
            patch_id=patch_id,
            item_id=failed_item_ids[0] if failed_item_ids else None,
            results=failure_results,
            need=need,
        )
    return patch_id


def _proposal_with_context_source_refs(
    proposal: AuthoringProposal,
    context_source_refs: list[dict[str, Any]],
) -> AuthoringProposal:
    if not context_source_refs:
        return proposal
    merged_by_id = {
        ref.ref_id: ref.model_dump(mode="json", exclude_none=True)
        for ref in proposal.source_refs
    }
    for raw_ref in context_source_refs:
        ref = SourceRef.model_validate(raw_ref)
        merged_by_id[ref.ref_id] = ref.model_dump(mode="json", exclude_none=True)
    return AuthoringProposal.model_validate(
        {
            "summary": proposal.summary,
            "source_refs": list(merged_by_id.values()),
            "items": [item.model_dump(mode="json", exclude_none=True) for item in proposal.items],
        }
    )


def persist_authoring_proposal(
    root: Path,
    proposal: AuthoringProposal,
    *,
    provider: str = "import",
    model: str | None = None,
    clock: Clock | None = None,
) -> str:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    now = utc_now_iso(clock)
    proposal = without_held_questions(proposal, reproduces_held_question(vault, repository))
    proposal_payload = proposal.model_dump(mode="json", exclude_none=False)
    context_hash = hashlib.sha256(
        json.dumps(proposal_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    agent_run_id = repository.insert_agent_run(
        {
            "id": new_ulid(),
            "purpose": "authoring",
            "model": model,
            "provider": provider,
            "prompt_template": "authoring",
            "prompt_version": AUTHORING_PROMPT_VERSION,
            "input_context_hash": context_hash,
            "output_schema": "AuthoringProposal",
            "started_at": now,
            "completed_at": now,
            "status": "completed",
        }
    )
    rows = [
        proposal_item_row(item, now, vault=vault, proposal=proposal, provider=provider)
        for item in proposal.items
    ]
    patch_id = repository.persist_proposal_batch(
        {
            "id": new_ulid(),
            "agent_run_id": agent_run_id,
            "purpose": "authoring",
            "source_refs": proposal_payload["source_refs"],
            "summary": proposal.summary,
            "created_at": now,
            "updated_at": now,
        },
        rows,
    )
    auto_apply_rows(root, patch_id, rows)
    return patch_id


def _agent_provider_fields(
    client: AIProviderClient,
    *,
    model: str | None,
    provider_revision: str | None,
) -> dict[str, str | None]:
    provider = getattr(client, "provider_name", None) or "codex"
    provider_type = getattr(client, "provider_type", None)
    resolved_model = model or getattr(client, "model", None)
    fields = {
        "model": resolved_model,
        "provider": provider,
        "provider_type": provider_type,
        "provider_revision": provider_revision,
    }
    if provider == "codex" or provider_type == "codex_sdk":
        fields["codex_revision"] = provider_revision
    return fields


def reject_items(root: Path, patch_id: str, item_ids: list[str] | None = None) -> int:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    diagnostic_reopen_candidates = _diagnostic_reopen_candidates(repository, patch_id, item_ids)
    # One lock over the undo and the pending decision: an apply that commits its
    # intent between them would find its items rejected under it.
    with vault_mutation_lock(vault.root, purpose="proposal_reject"):
        applied_count = reject_applied_items(root, patch_id, item_ids)
        pending_count = repository.set_proposal_item_decision(patch_id, "rejected", item_ids)
    if applied_count + pending_count:
        _reopen_diagnostic_needs_for_rejected_items(repository, patch_id, diagnostic_reopen_candidates)
    return applied_count + pending_count


def _diagnostic_reopen_candidates(
    repository: Repository,
    patch_id: str,
    item_ids: list[str] | None,
) -> list[dict[str, Any]]:
    selected = set(item_ids) if item_ids else None
    return [
        item
        for item in repository.proposal_items(patch_id)
        if item["decision"] in {"pending", "accepted"}
        and (selected is None or item["id"] in selected)
        and _is_diagnostic_probe_item(item)
    ]


def _is_diagnostic_probe_item(item: dict[str, Any]) -> bool:
    if item.get("item_type") != "practice_item" or item.get("operation") != "create":
        return False
    payloads = [item.get("payload")]
    if item.get("edited_payload") is not None:
        payloads.append(item.get("edited_payload"))
    for payload in payloads:
        if not isinstance(payload, dict):
            continue
        if payload.get("practice_mode") == "diagnostic_probe":
            return True
        attempt_types = payload.get("attempt_types_allowed")
        if isinstance(attempt_types, list) and "diagnostic_probe" in attempt_types:
            return True
    return False


def _normalize_diagnostic_probe_mode(
    vault: LoadedVault,
    repository: Repository,
    patch_id: str,
    diagnostic_items: list[dict[str, Any]],
    *,
    clock: Clock | None = None,
) -> None:
    """Stamp ``practice_mode: diagnostic_probe`` on accepted diagnostic items.

    The scheduler's freshness reserve (diagnostic surfaces are excluded from the
    ordinary practice pool and served only through diagnostic flows) keys on
    ``practice_mode`` alone. A generated payload can drift — declaring the
    ``diagnostic_probe`` attempt type without the mode — and would then land in
    the vault as an ordinary-pool item whose single-use freshness gets burned by
    routine practice. Normalized at ACCEPTANCE, before apply, so the applied
    YAML carries the marker; the edit is revalidated like any reviewer edit.
    """

    batch = repository.proposal_batch(patch_id)
    for item in diagnostic_items:
        payload = (
            item.get("edited_payload")
            if item.get("edited_payload") is not None
            else item.get("payload")
        )
        if not isinstance(payload, dict) or payload.get("practice_mode") == "diagnostic_probe":
            continue
        normalized = {**payload, "practice_mode": "diagnostic_probe"}
        validation_errors = _edited_payload_validation_errors(
            item,
            normalized,
            vault,
            batch_source_refs=batch.get("source_refs") if batch is not None else None,
            repository=repository,
        )
        if validation_errors:
            # Never trade a mode drift for an invalid (unacceptable) item; the
            # un-normalized payload stays and the freshness reserve simply does
            # not cover it.
            continue
        repository.update_proposal_item_edited_payload(
            item["id"],
            edited_payload=normalized,
            validation_status="valid",
            validation_errors=[],
            clock=clock,
        )
        item["edited_payload"] = normalized


def _reopen_diagnostic_needs_for_rejected_items(
    repository: Repository,
    patch_id: str,
    candidate_items: list[dict[str, Any]],
) -> None:
    if not candidate_items:
        return
    queued_needs = repository.intervention_needs_for_diagnostic_proposal(patch_id)
    if not queued_needs:
        return
    queued_by_id = {need["id"]: need for need in queued_needs}
    matched: dict[str, str | None] = {}
    unmatched_items: list[dict[str, Any]] = []
    for item in candidate_items:
        need_ids = _need_ids_for_diagnostic_item(item, queued_by_id, patch_id)
        if need_ids:
            for need_id in need_ids:
                matched.setdefault(need_id, item["id"])
        else:
            unmatched_items.append(item)

    remaining_patch_level_needs = [
        need
        for need in queued_needs
        if need["id"] not in matched
        and need.get("blocked_reason") == f"diagnostic_proposal_queued:{patch_id}"
    ]
    if len(unmatched_items) == 1 and len(remaining_patch_level_needs) == 1:
        matched[remaining_patch_level_needs[0]["id"]] = unmatched_items[0]["id"]

    for need_id, item_id in matched.items():
        blocked_reason = f"diagnostic_proposal_rejected:{patch_id}"
        if item_id:
            blocked_reason = f"{blocked_reason}:{item_id}"
        repository.update_intervention_need_status(
            need_id,
            status="pending",
            blocked_reason=blocked_reason,
        )


def _need_ids_for_diagnostic_item(
    item: dict[str, Any],
    queued_by_id: dict[str, dict[str, Any]],
    patch_id: str,
) -> list[str]:
    item_id = str(item["id"])
    item_specific_reason = f"diagnostic_proposal_queued:{patch_id}:{item_id}"
    item_specific = [
        need_id
        for need_id, need in queued_by_id.items()
        if need.get("blocked_reason") == item_specific_reason
    ]
    if item_specific:
        return item_specific

    source_ref_ids = {str(ref_id) for ref_id in item.get("source_ref_ids") or []}
    source_ref_matches = sorted(need_id for need_id in source_ref_ids if need_id in queued_by_id)
    if source_ref_matches:
        return source_ref_matches

    client_item_id = str(item.get("client_item_id") or "")
    return sorted(need_id for need_id in queued_by_id if need_id in client_item_id)


def edit_proposal_item(
    root: Path,
    patch_id: str,
    item_id: str,
    edited_payload: dict[str, Any],
    *,
    clock: Clock | None = None,
) -> dict[str, Any]:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    item = repository.proposal_item(item_id)
    if item is None or item["proposed_patch_id"] != patch_id:
        raise ValueError(f"Proposal item {item_id} was not found in proposal {patch_id}")
    if item["decision"] != "pending":
        raise ValueError(f"Proposal item {item_id} is already {item['decision']}")

    batch = repository.proposal_batch(patch_id)
    validation_errors = _edited_payload_validation_errors(
        item,
        edited_payload,
        vault,
        batch_source_refs=batch.get("source_refs") if batch is not None else None,
        repository=repository,
    )
    validation_status = "invalid" if validation_errors else "valid"
    with vault_mutation_lock(vault.root, purpose="proposal_edit"):
        refuse_while_an_apply_names_items(repository, patch_id, [item_id], action="edit")
        updated = repository.update_proposal_item_edited_payload(
            item_id,
            edited_payload=edited_payload,
            validation_status=validation_status,
            validation_errors=validation_errors,
            clock=clock,
        )
    if not updated:
        raise ValueError(f"Proposal item {item_id} could not be edited")
    refreshed = repository.proposal_item(item_id)
    if refreshed is None:
        raise ValueError(f"Proposal item {item_id} disappeared after edit")
    return refreshed


def refresh_proposal_item_validation(
    root: Path,
    patch_id: str,
    item_id: str,
    *,
    clock: Clock | None = None,
) -> dict[str, Any]:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    item = repository.proposal_item(item_id)
    if item is None or item["proposed_patch_id"] != patch_id:
        raise ValueError(f"Proposal item {item_id} was not found in proposal {patch_id}")
    if item["decision"] != "pending":
        raise ValueError(f"Proposal item {item_id} is already {item['decision']}")

    payload = item.get("edited_payload") if item.get("edited_payload") is not None else item.get("payload")
    payload = payload if isinstance(payload, dict) else {}
    batch = repository.proposal_batch(patch_id)
    validation_errors = _edited_payload_validation_errors(
        item,
        payload,
        vault,
        batch_source_refs=batch.get("source_refs") if batch is not None else None,
        repository=repository,
    )
    validation_status = "invalid" if validation_errors else "valid"
    with vault_mutation_lock(vault.root, purpose="proposal_refresh"):
        refuse_while_an_apply_names_items(repository, patch_id, [item_id], action="refresh")
        updated = repository.update_proposal_item_validation(
            item_id,
            validation_status=validation_status,
            validation_errors=validation_errors,
            clock=clock,
        )
    if not updated:
        raise ValueError(f"Proposal item {item_id} could not be refreshed")
    refreshed = repository.proposal_item(item_id)
    if refreshed is None:
        raise ValueError(f"Proposal item {item_id} disappeared after refresh")
    return refreshed


def delete_proposal_item(root: Path, patch_id: str, item_id: str) -> bool:
    """Permanently remove a single proposal item from the inbox.

    Hard delete (distinct from :func:`reject_items`, which keeps the row and is
    reversible). If the item was already applied to the vault, its change is
    reverted first via :func:`reject_applied_items` so the on-disk state never
    desyncs from a row that no longer exists.
    """

    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    item = repository.proposal_item(item_id)
    if item is None or item["proposed_patch_id"] != patch_id:
        raise ValueError(f"Proposal item {item_id} was not found in proposal {patch_id}")
    # Refused as an accept and an undo are, under the lock an apply holds: a
    # deleted pending item an outstanding intent names would be applied by
    # recovery with no inbox row left to undo it.
    with vault_mutation_lock(vault.root, purpose="proposal_delete"):
        refuse_while_an_apply_is_outstanding(repository, action="delete")
        if item.get("applied_change_batch_id") is not None:
            reject_applied_items(root, patch_id, [item_id])
        return repository.delete_proposal_item(item_id)


def accept_items(
    root: Path,
    patch_id: str,
    item_ids: list[str] | None = None,
    *,
    clock: Clock | None = None,
) -> PatchApplyResult:
    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    selected_items = repository.pending_proposal_items(patch_id, item_ids)
    diagnostic_items = [item for item in selected_items if _is_diagnostic_probe_item(item)]
    _normalize_diagnostic_probe_mode(
        vault, repository, patch_id, diagnostic_items, clock=clock
    )
    result = apply_accepted_items(root, patch_id, item_ids, clock=clock)
    if result.applied_count and diagnostic_items:
        _queue_accepted_diagnostic_followups_for_patch(repository, patch_id, diagnostic_items)
    if result.applied_count:
        # Causal §5.8 rule 4 / Aug A5: an item that declined to name canonical
        # facets is the authoring-side half of the missing-vocabulary signal.
        # Captured on ACCEPTANCE, not on generation: a reviewer who filled the
        # facets in has withdrawn the abstention, and a rejected proposal is not
        # evidence that the registry lacks a word.  Notes are content-addressed,
        # so re-reading the whole patch is idempotent rather than duplicating.
        from learnloop.diagnosis.missing_vocabulary import (
            record_authoring_facet_abstention_notes,
        )

        record_authoring_facet_abstention_notes(
            repository,
            [
                item
                for item in repository.proposal_items(patch_id)
                if item.get("decision") == "accepted"
            ],
            patch_id=patch_id,
            clock=clock,
        )
    return result


def queue_accepted_diagnostic_followups(
    repository: Repository,
    *,
    patch_id: str | None = None,
) -> int:
    """Backfill queued follow-up actions for accepted diagnostic proposals.

    New acceptances are queued by ``accept_items``. This reconciler handles
    already-accepted diagnostic probes from before that handoff existed, so the
    Today queue can still surface them as intervention follow-ups.
    """

    batches = [repository.proposal_batch(patch_id)] if patch_id else repository.proposal_batches()
    queued = 0
    for batch in batches:
        if batch is None:
            continue
        accepted_diagnostics = [
            item
            for item in repository.proposal_items(batch["id"])
            if item.get("decision") == "accepted" and _is_diagnostic_probe_item(item)
        ]
        queued += _queue_accepted_diagnostic_followups_for_patch(
            repository,
            batch["id"],
            accepted_diagnostics,
        )
    return queued


def _queue_accepted_diagnostic_followups_for_patch(
    repository: Repository,
    patch_id: str,
    diagnostic_items: list[dict[str, Any]],
) -> int:
    queued_needs = repository.intervention_needs_for_diagnostic_proposal(patch_id)
    if not queued_needs:
        return 0
    queued_by_id = {need["id"]: need for need in queued_needs}
    queued_count = 0
    for item in diagnostic_items:
        practice_item_id = _accepted_practice_item_id(item)
        if practice_item_id is None:
            continue
        for need_id in _need_ids_for_diagnostic_item(item, queued_by_id, patch_id):
            attempt_id = queued_by_id[need_id].get("attempt_id")
            if attempt_id and _append_intervention_queued_action(repository, str(attempt_id), practice_item_id):
                queued_count += 1
    return queued_count


def _accepted_practice_item_id(item: dict[str, Any]) -> str | None:
    payload = item.get("edited_payload") if item.get("edited_payload") is not None else item.get("payload")
    if not isinstance(payload, dict):
        return None
    entity_id = payload.get("id") or item.get("target_entity_id")
    return str(entity_id) if entity_id else None


def _append_intervention_queued_action(
    repository: Repository,
    attempt_id: str,
    practice_item_id: str,
) -> bool:
    surprise = repository.latest_attempt_surprise(attempt_id)
    if surprise is None:
        return False
    action = f"intervention_followup:queued:{practice_item_id}"
    triggered_actions = list(surprise.get("triggered_actions") or [])
    if action in triggered_actions:
        return False
    return repository.update_attempt_surprise_actions(
        attempt_id,
        triggered_actions=[*triggered_actions, action],
    )


def reset_items(
    root: Path,
    patch_id: str,
    item_ids: list[str] | None = None,
    *,
    clock: Clock | None = None,
) -> int:
    """Undo a decision: send rejected-but-never-applied items back to ``pending``.

    The repository enforces the safety scope (see
    :meth:`Repository.reset_proposal_item_decision`) — applied items are left alone,
    so undo can never desync the inbox from what was written to the vault.
    """

    vault = load_vault(root)
    repository = vault_repository(VaultPaths(vault.root, vault.config))
    return repository.reset_proposal_item_decision(patch_id, item_ids, clock=clock)


def proposal_item_row(
    item: AuthoringProposalItem,
    now: str,
    *,
    vault: LoadedVault,
    proposal: AuthoringProposal,
    provider: str,
) -> dict:
    if item.item_type == "practice_item" and _looks_source_linked_generated(item):
        # Mutate the model before dumping so the persisted payload and the validators
        # (which re-dump item.payload) agree on the backfilled maps.
        _backfill_practice_item_facet_weights(item, vault)
    payload = item.payload.model_dump(mode="json", exclude_none=True)
    if payload.get("id") is None and item.proposed_entity_id is not None:
        payload["id"] = item.proposed_entity_id
    if item.item_type == "practice_item":
        _hold_required_method_to_rule(payload, item, vault)
    selected_refs = _source_refs_for_item(proposal.source_refs, item.source_ref_ids)
    if item.item_type in {"learning_object", "practice_item"} and selected_refs:
        payload.setdefault("provenance", _provenance_for_refs(selected_refs, provider))

    validation_errors = _validation_errors(item, vault, proposal.source_refs, proposal=proposal)
    validation_warnings = _validation_warnings(item, vault, proposal=proposal)
    validation_status = "invalid" if validation_errors else ("warning" if validation_warnings else "valid")
    review_policy = evaluate_review_policy(item, vault, source_refs=proposal.source_refs)
    return {
        "id": new_ulid(),
        "client_item_id": item.client_item_id,
        "item_type": item.item_type,
        "operation": item.operation,
        "target_entity_type": item.target.entity_type if item.target else None,
        "target_entity_id": item.target.entity_id if item.target else None,
        "payload": payload,
        "source_ref_ids": list(item.source_ref_ids),
        "audit": item.audit.model_dump(mode="json", exclude_none=True) if item.audit is not None else None,
        "decision": "pending",
        "validation_status": validation_status,
        "validation_errors": validation_errors if validation_errors else validation_warnings,
        "created_at": now,
        "updated_at": now,
        "_auto_apply": validation_status == "valid" and review_policy == "auto_apply",
    }


def _hold_required_method_to_rule(payload: dict[str, Any], item: AuthoringProposalItem, vault: LoadedVault) -> list[str]:
    """Method-explicit items (owner rule 2026-10-13) on a generated practice item.

    A ``required_method`` is kept only on an item whose target is that method
    (``learnloop.vault.required_method.method_targets``: the learning object's
    concept is a procedure, or one of its facets a procedure_contract), linked
    to it, with its criteria in the rubric. Anything else drops it. The
    prompt is never read to decide and never written: the instruction ("Use
    {name} in your answer.") is rendered from the field wherever the item is
    shown or sent (round 3), so a generated prompt (or an update's revised
    prompt) is stored exactly as generated, whatever it quotes, and a field
    that is renamed or kept never edits it.

    A generated proposal never changes the required method of a
    source-authored item (a textbook statement is never rewritten; its
    requirement was decided once at import, and the owner changes it with
    ``learnloop grading required-method``): the key is dropped and the item
    keeps its field. Nor does it rewrite such an item's statement (review
    F15): the decision binds the statement it judged, so a prompt that
    differs only in whitespace is dropped (the verbatim statement stays) and
    any other is reported by validation
    (``required_method:source_statement_edited``) and refused at apply.
    Deterministic; the persisted payload is what is checked.
    """

    existing = vault.practice_items.get(str(payload.get("id") or (item.target.entity_id if item.target else "")))
    previous = existing.required_method if existing is not None else None
    if previous is not None and previous.statement == "source" and "prompt" in payload \
            and same_statement(payload["prompt"], existing.prompt):
        payload.pop("prompt")
    if existing is not None and "required_method" in payload and (
        is_source_statement(existing)
        or getattr(previous, "statement", "instruction") == "source"
    ):
        payload.pop("required_method", None)
        return ["required_method:source_statement_unchanged"]
    if not payload.get("required_method"):
        payload.pop("required_method", None)
        return []
    learning_object_id = payload.get("learning_object_id") or (existing.learning_object_id if existing else None)
    facets = payload.get("evidence_facets") or (list(existing.evidence_facets) if existing else [])
    capability = payload.get("capability") or (existing.capability if existing else None)
    targets = method_targets(vault, learning_object_id=learning_object_id, facet_ids=facets, capability=capability)
    view = dict(payload)
    rubric_ids = None
    if not isinstance(view.get("grading_rubric"), dict) and existing is not None:
        resolved = vault.rubric_for_item(existing)
        rubric_ids = [criterion.id for criterion in resolved.criteria] if resolved is not None else []
    notes = normalize_required_method(view, targets, rubric_criterion_ids=rubric_ids)
    if "required_method" in view:
        payload["required_method"] = view["required_method"]
    else:
        # A dropped field: the item (if any) keeps the one it has.
        payload.pop("required_method", None)
    return notes


def _repair_invalid_proposal_items(
    codex_client: AIProviderClient,
    context: AuthoringContext,
    proposal: AuthoringProposal,
    rows: list[dict[str, Any]],
    *,
    vault: LoadedVault,
    provider: str,
    now: str,
    request_guard: Callable[..., None] | None = None,
    checkpoints: Repository | None = None,
    reproduces: Callable[[AuthoringProposalItem], bool] | None = None,
) -> tuple[AuthoringProposal, list[dict[str, Any]]]:
    """One-shot self-repair for items that failed deterministic validation.

    ``request_guard``: the first request's guard; the repair is dispatched through the same
    guarded function with protection read afresh, and a refusal propagates as a refusal.

    Feeds the failing items and their error codes back to the provider once and
    merges corrected items by ``client_item_id``. Best-effort: any provider
    failure (or a fake client that can't take a second call) leaves the original
    proposal untouched, so callers never lose the first-pass result.
    """

    invalid_rows = [row for row in rows if row["validation_status"] == "invalid"]
    if not invalid_rows:
        return proposal, rows
    items_by_client_id = {item.client_item_id: item for item in proposal.items}
    failing = [
        {
            "client_item_id": row["client_item_id"],
            "validation_errors": row["validation_errors"],
            "item": items_by_client_id[row["client_item_id"]].model_dump(mode="json", exclude_none=True),
        }
        for row in invalid_rows
        if row["client_item_id"] in items_by_client_id
    ]
    if not failing:
        return proposal, rows
    instructions = (
        "REPAIR PASS: your previous authoring proposal contains items that failed "
        "LearnLoop's deterministic validation. Return a proposal whose items are "
        "ONLY corrected versions of the FAILING_ITEMS below. Keep each item's "
        "client_item_id, entity ids, source_ref_ids, and intent unchanged; change "
        "only what the validation error codes name. Reuse the original proposal's "
        "source_refs verbatim. FAILING_ITEMS: "
        + json.dumps(failing, sort_keys=True, ensure_ascii=False)
    )
    try:
        repaired = dispatch_authoring_request(
            codex_client,
            replace(context, instructions=instructions),
            request_guard=request_guard,
            commissioned=request_guard is not None,
            checkpoints=checkpoints,
            screen_response=(lambda result: held_question_batch_text(result, reproduces)) if reproduces else None,
        )
    except AuthoringRequestRefused:
        # A protection refusal is never a repair failure: the whole commissioned run stops.
        raise
    except (CodexInterrupted, CodexTurnTimeout):
        # Stops and deadlines are terminal control flow, not best-effort repair
        # failures. Let the durable runner finish the job before any first-pass
        # proposal can be persisted or auto-applied.
        raise
    except Exception:
        return proposal, rows
    failing_ids = {entry["client_item_id"] for entry in failing}
    if reproduces is not None:
        screened = without_held_questions(repaired, reproduces)
        if len(screened.items) != len(repaired.items):
            # The merged batch must not restore prose from the draft after its repair repeats a held question.
            proposal = _content_free_batch(proposal, screened.summary)
        repaired = screened
    # A repair that returns a held question keeps the item it would replace.
    repaired_by_id = {item.client_item_id: item for item in repaired.items if item.client_item_id in failing_ids}
    if not repaired_by_id:
        return proposal, rows
    merged = proposal.model_copy(
        update={
            "items": [
                repaired_by_id.get(item.client_item_id, item) for item in proposal.items
            ]
        }
    )
    merged_rows = [
        proposal_item_row(item, now, vault=vault, proposal=merged, provider=provider)
        for item in merged.items
    ]
    return merged, merged_rows


def auto_apply_rows(root: Path, patch_id: str, rows: list[dict[str, Any]]) -> None:
    auto_rows = [row for row in rows if row.get("_auto_apply")]
    if not auto_rows:
        return
    accept_items(root, patch_id, [row["id"] for row in auto_rows])


def _source_refs_for_item(source_refs: list[SourceRef], source_ref_ids: list[str]) -> list[dict[str, Any]]:
    by_id = {source.ref_id: source for source in source_refs}
    return [
        by_id[ref_id].model_dump(mode="json", exclude_none=True)
        for ref_id in source_ref_ids
        if ref_id in by_id
    ]


def _provenance_for_refs(source_refs: list[dict[str, Any]], provider: str) -> dict[str, Any]:
    origin = "codex_proposal"
    if provider == "import":
        origin = "import"
    if any(source.get("ref_type") == "canonical_source" for source in source_refs):
        origin = "canonical_extract"
    return {"origin": origin, "source_refs": source_refs}


def _backfill_practice_item_facet_weights(item: AuthoringProposalItem, vault: LoadedVault) -> None:
    """Derive only facet-weight links that are logically unambiguous.

    ``evidence_weights`` / ``criterion_facet_weights`` are optional in the authoring
    schema, so generated diagnostic probes routinely arrive without them and trip the
    ``metadata_review:missing_*`` review warnings. A missing distribution over multiple
    evidence facets cannot be recovered from the facet list, so it deliberately remains
    missing and is routed to measurement review. The only safe backfill is:

    - ``criterion_facet_weights``: when the item has a *single* evidence facet, every
      rubric criterion maps to it with weight ``1.0``. With multiple facets the
      criterion->facet assignment is not derivable, so it is left for human review.

    Mutates ``item.payload`` in place (only missing/empty maps are filled, so
    author-supplied weights are never overwritten) so the persisted payload and the
    re-dumping validators stay in agreement.
    """

    payload = item.payload
    evidence_facets = [str(facet) for facet in (getattr(payload, "evidence_facets", None) or []) if str(facet)]
    if not evidence_facets:
        return
    if not (getattr(payload, "criterion_facet_weights", None) or {}) and len(evidence_facets) == 1:
        facet = evidence_facets[0]
        dumped = payload.model_dump(mode="json", exclude_none=True)
        rubric = dumped.get("grading_rubric") or {}
        criteria = rubric.get("criteria") if isinstance(rubric, dict) else []
        criterion_ids = {
            str(criterion.get("id"))
            for criterion in criteria or []
            if isinstance(criterion, dict)
            and criterion.get("id")
            and criterion.get("measurement_status") not in {
                "item_local",
                "no_canonical_facet",
            }
        }
        if not criteria:
            criterion_ids = _rubric_criterion_ids(dumped, vault, None)
        if criterion_ids:
            payload.criterion_facet_weights = {
                criterion_id: {facet: 1.0} for criterion_id in sorted(criterion_ids)
            }


def _has_direct_grounding(source_refs: list[SourceRef], source_ref_ids: list[str]) -> bool:
    by_id = {source.ref_id: source for source in source_refs}
    selected = [by_id[ref_id] for ref_id in source_ref_ids if ref_id in by_id]
    return bool(selected) and all(source.ref_type in {"note", "canonical_source"} for source in selected)


def _validation_errors(
    item: AuthoringProposalItem,
    vault: LoadedVault,
    source_refs: list[SourceRef],
    *,
    proposal: AuthoringProposal | None = None,
) -> list[str]:
    errors: list[str] = []
    if item.review_route == "reject":
        errors.append("review_route=reject")
    for ref_id in _unresolved_source_ref_ids(vault, source_refs, item.source_ref_ids):
        errors.append(f"unresolved_source_ref:{ref_id}")
    if item.operation == "create" and _has_id_collision(item, vault):
        errors.append(f"duplicate_id:{item.proposed_entity_id or getattr(item.payload, 'id', None)}")
    if item.operation == "create":
        errors.extend(
            _required_create_payload_errors(
                item.item_type,
                item.payload.model_dump(mode="json", exclude_none=True),
                vault,
                proposal,
            )
        )
    if item.operation == "create" and item.item_type == "practice_item":
        practice_mode = getattr(item.payload, "practice_mode", None)
        # teach_back items always carry their own two-tier rubric: the default-rubric
        # fallback is not allowed for them.
        if getattr(item.payload, "grading_rubric", None) is None and (
            practice_mode == _TEACH_BACK_PRACTICE_MODE or practice_mode not in vault.default_rubrics
        ):
            errors.append(f"missing_rubric:{practice_mode or 'unknown_practice_mode'}")
        payload = item.payload.model_dump(mode="json", exclude_none=True)
        errors.extend(_attempt_type_validation_errors(payload))
        errors.extend(_practice_item_metadata_errors(payload, vault, proposal, generated=_looks_source_linked_generated(item)))
        audit_error = _generated_practice_audit_error(item)
        if audit_error is not None:
            errors.append(audit_error)
    if item.operation == "update" and item.item_type == "practice_item":
        payload = item.payload.model_dump(mode="json", exclude_none=True)
        errors.extend(_attempt_type_validation_errors(payload))
        errors.extend(_practice_item_metadata_errors(payload, vault, proposal, generated=False))
        errors.extend(_source_statement_edit_errors(
            vault, payload, payload.get("id") or (item.target.entity_id if item.target else None)))
    if item.item_type == "concept_edge":
        errors.extend(_concept_edge_validation_errors(item.payload.model_dump(mode="json", exclude_none=True), vault, proposal))
    return errors


def _source_statement_edit_errors(vault: LoadedVault, payload: dict[str, Any], entity_id: Any) -> list[str]:
    """An update that would rewrite a statement whose required method was
    decided on its wording (review F15; ``rewrites_decided_statement``)."""

    existing = vault.practice_items.get(str(entity_id or ""))
    if existing is None or not rewrites_decided_statement(existing, payload.get("prompt")):
        return []
    return ["required_method:source_statement_edited"]


def _validation_warnings(
    item: AuthoringProposalItem,
    vault: LoadedVault,
    *,
    proposal: AuthoringProposal | None = None,
) -> list[str]:
    if item.item_type != "practice_item":
        return []
    payload = item.payload.model_dump(mode="json", exclude_none=True)
    return _practice_item_metadata_warnings(
        payload,
        vault,
        proposal,
        generated=_looks_source_linked_generated(item),
    )


def _instrument_gate_errors(
    payload: dict[str, Any],
    vault: LoadedVault,
    repository: Repository | None = None,
) -> list[str]:
    """Report-only instrument-gate verdicts for the edit/refresh door.

    The generation door runs these gates through the InstrumentGateChain
    row_transform; before this helper the edit/refresh door ran none of them,
    so refreshing an unchanged failing payload cleared its gate errors — a
    validation bypass. Both doors now consult the same authorities
    (`selected_response_reasons`, `PersonaGate.judge`); this door only REPORTS
    and never remediates, because a human-edited payload is the human's to
    change. The contrast-pair gate is deliberately absent: pair validity is a
    joint property of two rows and cannot be judged from one edited payload.
    """

    from learnloop.content.authoring.authoring_gates import selected_response_reasons
    from learnloop.content.authoring.persona_gate import GateDecision, PersonaGate

    errors: list[str] = []
    if selected_response_reasons(payload):
        errors.append("selected_response_surface")
    outcome = PersonaGate(vault, repository).judge(payload)
    if outcome.decision is GateDecision.BLOCK:
        errors.append(f"persona_gate: {outcome.reason}")
    return errors


def _edited_payload_validation_errors(
    item: dict[str, Any],
    edited_payload: dict[str, Any],
    vault: LoadedVault,
    *,
    batch_source_refs: list[dict[str, Any]] | None = None,
    repository: Repository | None = None,
) -> list[str]:
    errors = [
        error
        for error in item.get("validation_errors", [])
        if str(error) == "review_route=reject"
    ]
    errors.extend(_payload_source_ref_validation_errors(edited_payload, vault, batch_source_refs))
    if item["operation"] == "create":
        entity_id = edited_payload.get("id") or item.get("target_entity_id")
        if item["item_type"] == "learning_object" and entity_id in vault.learning_objects:
            errors.append(f"duplicate_id:{entity_id}")
        elif item["item_type"] == "practice_item" and entity_id in vault.practice_items:
            errors.append(f"duplicate_id:{entity_id}")
        errors.extend(_required_create_payload_errors(item["item_type"], edited_payload, vault, None))
    if item["operation"] == "create" and item["item_type"] == "practice_item":
        practice_mode = edited_payload.get("practice_mode")
        if edited_payload.get("grading_rubric") is None and (
            practice_mode == _TEACH_BACK_PRACTICE_MODE or practice_mode not in vault.default_rubrics
        ):
            errors.append(f"missing_rubric:{practice_mode or 'unknown_practice_mode'}")
    if item["item_type"] == "practice_item":
        errors.extend(_attempt_type_validation_errors(edited_payload))
        errors.extend(_practice_item_metadata_errors(edited_payload, vault, None, generated=False))
        if item["operation"] == "update":
            errors.extend(_source_statement_edit_errors(
                vault, edited_payload, edited_payload.get("id") or item.get("target_entity_id")))
        if item["operation"] == "create":
            errors.extend(_instrument_gate_errors(edited_payload, vault, repository))
    if item["item_type"] == "concept_edge":
        errors.extend(_concept_edge_validation_errors(edited_payload, vault, None))
    return _dedupe_preserve_order(errors)


def _payload_source_ref_validation_errors(
    payload: dict[str, Any],
    vault: LoadedVault,
    batch_source_refs: list[dict[str, Any]] | None,
) -> list[str]:
    refs = _payload_source_ref_dicts(payload)
    if not refs:
        refs = batch_source_refs or []
    errors: list[str] = []
    for raw_ref in refs:
        if not isinstance(raw_ref, dict):
            errors.append("invalid_source_ref")
            continue
        try:
            source = SourceRef.model_validate(raw_ref)
        except ValidationError:
            errors.append(f"invalid_source_ref:{raw_ref.get('ref_id') or 'unknown'}")
            continue
        if not _source_ref_resolves(vault, source):
            errors.append(f"unresolved_source_ref:{source.ref_id}")
    return errors


def _payload_source_ref_dicts(payload: dict[str, Any]) -> list[dict[str, Any]]:
    provenance = payload.get("provenance")
    if not isinstance(provenance, dict):
        return []
    source_refs = provenance.get("source_refs")
    if not isinstance(source_refs, list):
        return []
    return [source for source in source_refs if isinstance(source, dict)]


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


def _required_create_payload_errors(
    item_type: str,
    payload: dict[str, Any],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
) -> list[str]:
    required_by_type = {
        "learning_object": ["title", "subjects", "concept_id", "knowledge_type", "summary"],
        "practice_item": ["learning_object_id", "practice_mode", "prompt", "expected_answer"],
        "concept": ["title"],
        "error_type": ["title"],
    }
    errors: list[str] = []
    for field in required_by_type.get(item_type, []):  # noqa: F402  a local loop variable; this function never calls dataclasses.field()
        if _missing(payload.get(field)):
            errors.append(f"missing_required:{field}")
    if item_type == "learning_object":
        concept_id = payload.get("concept_id") or payload.get("concept")
        if not _missing(concept_id) and concept_id not in _available_concept_ids(vault, proposal):
            errors.append(f"missing_required:concept_id:{concept_id}")
        subjects = payload.get("subjects") or []
        if subjects and subjects[0] not in vault.subjects:
            errors.append(f"missing_required:subject:{subjects[0]}")
    if item_type == "practice_item":
        learning_object_id = payload.get("learning_object_id")
        if not _missing(learning_object_id) and learning_object_id not in _available_learning_object_ids(vault, proposal):
            errors.append(f"missing_required:learning_object_id:{learning_object_id}")
    return errors


# Kept as a local literal
# (matches ``learnloop.tutor.teach_back.TEACH_BACK_PRACTICE_MODE``)
# so proposal validation stays import-light.
_TEACH_BACK_PRACTICE_MODE = "teach_back"
_RUBRIC_CRITERION_TIERS = {"core", "transfer"}
#: Meas §3.A1 observation roles. Deliberately NOT the blueprint component roles
#: (required / alternative / integration) — the two vocabularies are disjoint and
#: conflating them is the obvious authoring failure mode.
_CRITERION_TARGET_ROLES = {"primary", "supporting"}


def _missing(value: Any) -> bool:
    return value is None or value == "" or value == []


def _attempt_type_validation_errors(payload: dict[str, Any]) -> list[str]:
    return [
        f"unsupported_attempt_type:{attempt_type}"
        for attempt_type in unsupported_attempt_types(payload.get("attempt_types_allowed"))
    ]


def _practice_item_metadata_errors(
    payload: dict[str, Any],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
    *,
    generated: bool,
) -> list[str]:
    errors: list[str] = []
    evidence_facets = _string_list(payload.get("evidence_facets"))
    evidence_weights = _float_map(payload.get("evidence_weights"))
    criterion_facet_weights = _nested_float_map(payload.get("criterion_facet_weights"))
    rubric = payload.get("grading_rubric")
    criteria = rubric.get("criteria") if isinstance(rubric, dict) else []
    declared_noncanonical = bool(criteria) and all(
        isinstance(criterion, dict)
        and criterion.get("measurement_status")
        in {"item_local", "no_canonical_facet"}
        for criterion in criteria
    )
    if generated and not evidence_facets and not declared_noncanonical:
        errors.append("missing_evidence_facets")
    # A registry-backed vault has a closed canonical facet vocabulary. General
    # authoring proposals cannot create facet entities, so accepting an unknown
    # id here would leave the practice item pointing at belief state that does
    # not exist in facets.yaml. Legacy vaults without a registry retain their
    # historical ad-hoc facet behavior.
    if vault.evidence_facets:
        registry = set(vault.evidence_facets)
        for facet in evidence_facets:
            canonical = vault.canonical_facet_id(facet)
            if canonical not in registry:
                errors.append(f"unknown_evidence_facet:{facet}")
    unknown_weight_facets = sorted(set(evidence_weights) - set(evidence_facets))
    errors.extend(f"unknown_evidence_weight_facet:{facet}" for facet in unknown_weight_facets)
    if generated:
        errors.extend(_generated_practice_reward_metadata_errors(payload, evidence_facets, vault, proposal))
    weight_sum = sum(max(0.0, weight) for facet, weight in evidence_weights.items() if facet in evidence_facets)
    if generated and evidence_weights and weight_sum <= 0:
        errors.append("empty_evidence_weight_sum")
    errors.extend(_practice_item_rubric_errors(payload))
    criterion_ids = _rubric_criterion_ids(payload, vault, proposal)
    for criterion_id, facet_weights in criterion_facet_weights.items():
        if criterion_id not in criterion_ids:
            errors.append(f"unknown_criterion_facet_criterion:{criterion_id}")
        for facet in sorted(set(facet_weights) - set(evidence_facets)):
            errors.append(f"unknown_criterion_facet_facet:{facet}")
    for criterion in criteria or []:
        if not isinstance(criterion, dict) or not criterion.get("id"):
            continue
        criterion_id = str(criterion["id"])
        status = criterion.get("measurement_status")
        mapped = criterion_facet_weights.get(criterion_id) or {}
        if status in {"item_local", "no_canonical_facet"} and mapped:
            errors.append(f"noncanonical_criterion_has_facet_map:{criterion_id}")
        elif status in {"direct", "supporting", "composite"} and not mapped:
            errors.append(f"declared_measurement_missing_facet_map:{criterion_id}")
    if payload.get("practice_mode") == _TEACH_BACK_PRACTICE_MODE:
        errors.extend(_teach_back_rubric_errors(payload, evidence_facets, criterion_facet_weights))
    # A populated misconception_consistent_answer is a diagnostic claim, and a
    # diagnostic owes a detector: a rubric fatal error keyed to the canonical
    # misconception it catches. Enforced here (not as a raising pydantic
    # validator) deliberately — a validator raise fails the WHOLE proposal at
    # the wire before the row-level repair pass can fix one item, whereas this
    # error string reaches the repair pass, the gate-remediation pass, and the
    # edit/refresh door alike.
    if str(payload.get("misconception_consistent_answer") or "").strip():
        fatal_errors = (rubric.get("fatal_errors") if isinstance(rubric, dict) else None) or []
        if not any(
            isinstance(fatal, dict) and str(fatal.get("misconception_id") or "").strip()
            for fatal in fatal_errors
        ):
            errors.append("misconception_answer_requires_keyed_fatal_error")
    return errors


def _teach_back_rubric_errors(
    payload: dict[str, Any],
    evidence_facets: list[str],
    criterion_facet_weights: dict[str, dict[str, float]],
) -> list[str]:
    """Structural checks for teach_back rubrics beyond the generic rubric rules.

    Only asked criteria produce evidence at grade time, and follow-up planning
    walks criterion_facet_weights per tier, so every criterion must be facet
    mapped and every evidence facet must be reachable through a core-tier
    criterion. The missing-rubric case itself is reported by the create-path
    ``missing_rubric:teach_back`` error, not here.
    """

    rubric = payload.get("grading_rubric")
    if not isinstance(rubric, dict):
        return []
    criteria = rubric.get("criteria")
    if not isinstance(criteria, list):
        return []
    tier_by_criterion: dict[str, str] = {}
    for criterion in criteria:
        if not isinstance(criterion, dict) or not criterion.get("id"):
            continue
        tier_by_criterion[str(criterion["id"])] = str(criterion.get("tier") or "core")
    errors: list[str] = []
    for criterion_id in sorted(tier_by_criterion):
        if not criterion_facet_weights.get(criterion_id):
            errors.append(f"teach_back_unmapped_criterion:{criterion_id}")
    core_facets: set[str] = set()
    for criterion_id, facet_weights in criterion_facet_weights.items():
        if tier_by_criterion.get(criterion_id) == "core":
            core_facets.update(facet for facet, weight in facet_weights.items() if weight > 0)
    for facet in sorted(set(evidence_facets) - core_facets):
        errors.append(f"teach_back_missing_core_criterion:{facet}")
    return errors


def _criterion_target_errors(
    criterion: dict[str, Any],
    *,
    criterion_ids: set[str],
    single_criterion: bool,
) -> list[str]:
    """Structural checks on A1's authored criterion targets (Meas §3.A1).

    Facet *registration* is not checked here — that gate already exists at
    ``patches._reject_unregistered_facets`` and applies to targets too. These are
    the checks the vocabulary alone cannot make:

    * capability and role must be in the closed vocabularies (a bad value would
      otherwise file evidence into a cell nothing reads);
    * a criterion may own at most one ``primary`` target, because "the step this
      criterion owns" is singular by construction and two primaries would split
      full credit between cells that each claim to be the whole step;
    * a single-criterion item may not author ``supporting`` targets at all. With
      no other step to consume anything, a supporting target is the item's own
      facet restated at a 0.3 discount — free credit for the same observation,
      which is exactly the positive smearing guard 2 exists to bound;
    * ``depends_on`` must name criteria that exist in this rubric, or first-error
      localization silently treats the step as independent and one divergence is
      scored as failure at every later step.
    """

    errors: list[str] = []
    label = str(criterion.get("id") or "unknown")
    targets = criterion.get("targets")
    primaries = 0
    if isinstance(targets, list):
        for target in targets:
            if not isinstance(target, dict):
                errors.append(f"invalid_criterion_target:not_an_object:{label}")
                continue
            if not str(target.get("facet") or "").strip():
                errors.append(f"invalid_criterion_target:missing_facet:{label}")
            capability = target.get("capability")
            if capability is not None and str(capability) not in CAPABILITY_VOCABULARY:
                errors.append(f"invalid_criterion_target:capability:{label}:{capability}")
            role = str(target.get("role") or "primary")
            if role not in _CRITERION_TARGET_ROLES:
                errors.append(f"invalid_criterion_target:role:{label}:{role}")
            elif role == "primary":
                primaries += 1
            elif single_criterion:
                errors.append(f"invalid_criterion_target:supporting_on_single_criterion:{label}")
    if primaries > 1:
        errors.append(f"invalid_criterion_target:multiple_primary:{label}")
    depends_on = criterion.get("depends_on")
    if isinstance(depends_on, list):
        for dependency in depends_on:
            if str(dependency) not in criterion_ids:
                errors.append(f"invalid_criterion_depends_on:{label}:{dependency}")
    return errors


def _practice_item_rubric_errors(payload: dict[str, Any]) -> list[str]:
    rubric = payload.get("grading_rubric")
    if not isinstance(rubric, dict):
        return []

    errors: list[str] = []
    try:
        max_points = float(rubric.get("max_points", 4))
    except (TypeError, ValueError):
        return ["invalid_grading_rubric:max_points"]
    if max_points <= 0:
        errors.append("invalid_grading_rubric:max_points")

    total_points = 0.0
    criteria = rubric.get("criteria")
    criterion_ids = {
        str(criterion.get("id"))
        for criterion in (criteria or [])
        if isinstance(criterion, dict) and criterion.get("id")
    }
    single_criterion = len(criterion_ids) <= 1
    if isinstance(criteria, list):
        for criterion in criteria:
            if not isinstance(criterion, dict):
                continue
            try:
                points = float(criterion.get("points", 0))
            except (TypeError, ValueError):
                errors.append(f"invalid_grading_rubric:criterion_points:{criterion.get('id') or 'unknown'}")
                continue
            if points <= 0:
                errors.append(f"invalid_grading_rubric:criterion_points:{criterion.get('id') or 'unknown'}")
            tier = criterion.get("tier")
            if tier is not None and tier not in _RUBRIC_CRITERION_TIERS:
                errors.append(f"invalid_grading_rubric:criterion_tier:{criterion.get('id') or 'unknown'}")
            errors.extend(
                _criterion_target_errors(
                    criterion, criterion_ids=criterion_ids, single_criterion=single_criterion
                )
            )
            total_points += max(points, 0.0)
    # Criterion points are authoritative. Wire-model validation normalizes
    # ``max_points`` to this total before persistence; raw audit callers may
    # still carry a stale declared maximum, which is not a reason to reject an
    # otherwise coherent rubric.
    effective_max_points = total_points if criteria and total_points > 0 else max_points

    fatal_errors = rubric.get("fatal_errors")
    if isinstance(fatal_errors, list):
        for fatal_error in fatal_errors:
            if not isinstance(fatal_error, dict):
                continue
            try:
                max_grade = float(fatal_error.get("max_grade", 0))
            except (TypeError, ValueError):
                errors.append(f"invalid_grading_rubric:fatal_max_grade:{fatal_error.get('id') or 'unknown'}")
                continue
            if max_grade < 0 or max_grade > effective_max_points:
                errors.append(f"invalid_grading_rubric:fatal_max_grade:{fatal_error.get('id') or 'unknown'}")
    return errors


def _practice_item_metadata_warnings(
    payload: dict[str, Any],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
    *,
    generated: bool,
) -> list[str]:
    warnings: list[str] = []
    evidence_facets = _string_list(payload.get("evidence_facets"))
    evidence_weights = _float_map(payload.get("evidence_weights"))
    criterion_facet_weights = _nested_float_map(payload.get("criterion_facet_weights"))
    if not generated and not evidence_facets:
        warnings.append("metadata_review:missing_evidence_facets")
    if evidence_facets and not evidence_weights:
        warnings.append("metadata_review:missing_evidence_weights")
    rubric = payload.get("grading_rubric")
    criteria = rubric.get("criteria") if isinstance(rubric, dict) else []
    measurable_ids = {
        str(criterion.get("id"))
        for criterion in criteria or []
        if isinstance(criterion, dict)
        and criterion.get("id")
        and criterion.get("measurement_status") not in {
            "item_local",
            "no_canonical_facet",
        }
    }
    if generated and measurable_ids and not criterion_facet_weights:
        warnings.append("metadata_review:missing_criterion_facet_weights")
    nonempty_maps = [
        tuple(
            sorted(
                (facet, round(float(weight), 6))
                for facet, weight in weights.items()
                if weight > 0
            )
        )
        for weights in criterion_facet_weights.values()
        if weights
    ]
    if (
        len(nonempty_maps) > 1
        and len(nonempty_maps[0]) > 1
        and len(set(nonempty_maps)) == 1
    ):
        # Review warning, not auto-repair: a validator cannot infer which
        # criterion genuinely measures which facet.
        warnings.append("metadata_review:uniform_criterion_facet_smear")
    return warnings


def _generated_practice_reward_metadata_errors(
    payload: dict[str, Any],
    evidence_facets: list[str],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
) -> list[str]:
    errors: list[str] = []
    for field in ("retrieval_demand", "transfer_distance", "scaffold_level"):  # noqa: F402  a local loop variable; this function never calls dataclasses.field()
        if _missing(payload.get(field)):
            errors.append(f"missing_{field}")
            continue
        try:
            value = float(payload[field])
        except (TypeError, ValueError):
            errors.append(f"invalid_{field}")
            continue
        if value < 0.0 or value > 1.0:
            errors.append(f"invalid_{field}")
    if _missing(payload.get("surface_family")):
        errors.append("missing_surface_family")
    repair_targets = _string_list(payload.get("repair_targets"))
    criterion_ids = _rubric_criterion_ids(payload, vault, proposal)
    if not repair_targets and (evidence_facets or criterion_ids):
        errors.append("missing_repair_targets")
    else:
        allowed = (
            set(evidence_facets)
            | criterion_ids
            | _rubric_fatal_error_ids(payload, vault, proposal)
        )
        for target in sorted(set(repair_targets) - allowed):
            errors.append(f"unknown_repair_target:{target}")
    return errors


def _rubric_criterion_ids(
    payload: dict[str, Any],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
) -> set[str]:
    rubric = payload.get("grading_rubric")
    if isinstance(rubric, dict):
        return {
            str(criterion.get("id"))
            for criterion in rubric.get("criteria", [])
            if isinstance(criterion, dict) and criterion.get("id")
        }
    practice_mode = payload.get("practice_mode")
    default = vault.default_rubrics.get(str(practice_mode)) if practice_mode is not None else None
    if default is None:
        return set()
    return {criterion.id for criterion in default.criteria}


def _rubric_fatal_error_ids(
    payload: dict[str, Any],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
) -> set[str]:
    rubric = payload.get("grading_rubric")
    if isinstance(rubric, dict):
        return {
            str(error.get("id"))
            for error in rubric.get("fatal_errors", [])
            if isinstance(error, dict) and error.get("id")
        }
    practice_mode = payload.get("practice_mode")
    default = vault.default_rubrics.get(str(practice_mode)) if practice_mode is not None else None
    if default is None:
        return set()
    return {fatal.id for fatal in default.fatal_errors}


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item)]


def _float_map(value: Any) -> dict[str, float]:
    if not isinstance(value, dict):
        return {}
    result: dict[str, float] = {}
    for key, raw in value.items():
        try:
            result[str(key)] = float(raw)
        except (TypeError, ValueError):
            result[str(key)] = 0.0
    return result


def _nested_float_map(value: Any) -> dict[str, dict[str, float]]:
    if not isinstance(value, dict):
        return {}
    result: dict[str, dict[str, float]] = {}
    for key, raw in value.items():
        result[str(key)] = _float_map(raw)
    return result


def _generated_practice_audit_error(item: AuthoringProposalItem) -> str | None:
    if item.item_type != "practice_item" or item.operation != "create":
        return None
    if not _looks_source_linked_generated(item):
        return None
    audit = item.audit
    if audit is None:
        return "missing_generated_audit"
    if audit.status == "failed":
        return "generated_audit_failed"
    if audit.status == "not_applicable_with_trace" and _missing(audit.trace):
        return "missing_generated_audit_trace"
    return None


def _looks_source_linked_generated(item: AuthoringProposalItem) -> bool:
    if item.audit is not None:
        return True
    payload = item.payload.model_dump(mode="json", exclude_none=True)
    tags = {str(tag).lower() for tag in payload.get("tags", [])}
    if tags & {"generated", "source_linked_generated", "source-linked-generated"}:
        return True
    rationale = item.rationale.lower()
    cues = (
        "generated",
        "no direct source",
        "no direct exercise",
        "no source exercise",
        "no direct example",
        "no source example",
        "transfer prompt",
        "misconception check",
    )
    return any(cue in rationale for cue in cues)


def _available_concept_ids(vault: LoadedVault, proposal: AuthoringProposal | None) -> set[str]:
    concept_ids = set(vault.concepts)
    if proposal is None:
        return concept_ids
    for item in proposal.items:
        if item.item_type == "concept" and item.operation == "create":
            concept_id = item.proposed_entity_id or getattr(item.payload, "id", None)
            if concept_id:
                concept_ids.add(concept_id)
        if item.item_type == "learning_object" and item.operation == "create":
            concept_id = getattr(item.payload, "concept_id", None)
            if concept_id:
                concept_ids.add(concept_id)
    return concept_ids


def _available_learning_object_ids(vault: LoadedVault, proposal: AuthoringProposal | None) -> set[str]:
    learning_object_ids = set(vault.learning_objects)
    if proposal is None:
        return learning_object_ids
    for item in proposal.items:
        if item.item_type == "learning_object" and item.operation == "create":
            learning_object_id = item.proposed_entity_id or getattr(item.payload, "id", None)
            if learning_object_id:
                learning_object_ids.add(learning_object_id)
    return learning_object_ids


def _concept_edge_validation_errors(
    payload: dict[str, Any],
    vault: LoadedVault,
    proposal: AuthoringProposal | None,
) -> list[str]:
    source = payload.get("source") or payload.get("source_concept_id")
    target = payload.get("target") or payload.get("target_concept_id")
    available_concepts = set(vault.concepts)
    if proposal is not None:
        available_concepts |= {
            item.proposed_entity_id or getattr(item.payload, "id", None)
            for item in proposal.items
            if item.item_type == "concept" and item.operation == "create"
        }
        available_concepts |= {
            getattr(item.payload, "concept_id", None)
            for item in proposal.items
            if item.item_type == "learning_object" and item.operation == "create"
        }
        available_concepts.discard(None)
    errors: list[str] = []
    if source not in available_concepts:
        errors.append(f"invalid_concept_edge:missing_source:{source or 'unknown'}")
    if target not in available_concepts:
        errors.append(f"invalid_concept_edge:missing_target:{target or 'unknown'}")
    return errors


def _default_edge_id(payload: dict[str, Any]) -> str | None:
    source = payload.get("source") or payload.get("source_concept_id")
    target = payload.get("target") or payload.get("target_concept_id")
    relation_type = payload.get("relation_type")
    if source is None or target is None or relation_type is None:
        return None
    from learnloop.ids import snake_case

    return f"edge_{snake_case(str(source))}_{relation_type}_{snake_case(str(target))}"


def _unresolved_source_ref_ids(
    vault: LoadedVault,
    source_refs: list[SourceRef],
    source_ref_ids: list[str],
) -> list[str]:
    by_id = {source.ref_id: source for source in source_refs}
    unresolved: list[str] = []
    for ref_id in source_ref_ids:
        source = by_id.get(ref_id)
        if source is None or not _source_ref_resolves(vault, source):
            unresolved.append(ref_id)
    return unresolved


def _source_ref_resolves(vault: LoadedVault, source: SourceRef) -> bool:
    if source.ref_type == "manual_context":
        return True
    if source.ref_type == "session":
        return bool(source.ref_id)
    if source.ref_type == "note":
        note = vault.notes.get(source.ref_id)
        return note is not None and _path_matches(source.path, note.path)
    if source.ref_type == "canonical_source":
        note = vault.notes.get(source.ref_id)
        if note is not None:
            return note.source_type == "canonical_source" and _path_matches(source.path, note.path)
        if source.path is None:
            return False
        try:
            candidate = (vault.root / source.path).resolve()
            return vault.root.resolve() in (candidate, *candidate.parents) and candidate.is_file()
        except OSError:
            return False
    if source.ref_type == "existing_entity":
        return (
            source.ref_id in vault.learning_objects
            or source.ref_id in vault.practice_items
            or source.ref_id in vault.concepts
            or source.ref_id in vault.error_types
            or source.ref_id in vault.notes
            or source.ref_id in vault.subjects
            or any(edge.id == source.ref_id for edge in vault.edges)
        )
    return False


def _path_matches(source_path: str | None, note_path: str | None) -> bool:
    return source_path is None or note_path is None or source_path == note_path
