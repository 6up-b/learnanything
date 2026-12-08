"""Deterministic synthesis quality gates (source-ingestion §8.7).

Before a synthesis proposal is persisted or presented, it runs the §8.7 table of
deterministic checks. Every gate returns a TYPED diagnostic — ``{gate, severity,
entity_refs, message, suggested_action}`` — never a generic "synthesis failed".
Severity is ``hard_fail`` (the proposal cannot be persisted) or ``review`` (it is
downgraded from any auto-apply lane to human review).

These are pure functions over a :class:`GateProposal` and a :class:`GateContext`;
M6 calls :func:`run_synthesis_gates` from the synthesis pipeline. The authority
rules follow the single normative §4.2 authority matrix.

The identifiability gate is a SEAM: KM5's full identifiability doctor
(knowledge-model §11.3) fills :attr:`GateContext.identifiability_hook`. Until then
it runs the degenerate duplicate-target-signature check.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from learnloop.content.sources.role_authority import (
    ASSESSMENT_ONLY_ROLES,
    EXAM_UNCORROBORATED,
    EXPLANATORY,
    support_verdict,
)

# §4.2 authority matrix: roles that may independently support a semantic claim
# (``role_authority`` decides; kept for the readers that list them).
SEMANTIC_AUTHORITY_ROLES: frozenset[str] = frozenset(
    {"primary_textbook", "lecture", "paper", "reference", "alternate_explanation"}
)

_SEMANTIC_ITEM_TYPES: frozenset[str] = frozenset({"facet", "learning_object", "concept"})
_TOKEN_RE = re.compile(r"[a-z0-9]+")

Severity = str  # "hard_fail" | "review"


@dataclass(frozen=True)
class GateDiagnostic:
    gate: str
    severity: Severity
    entity_refs: tuple[str, ...]
    message: str
    suggested_action: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate": self.gate,
            "severity": self.severity,
            "entity_refs": list(self.entity_refs),
            "message": self.message,
            "suggested_action": self.suggested_action,
        }


@dataclass
class ProvenanceRef:
    """A source span backing a proposed entity (§4.2/§8.5)."""

    extraction_id: str | None = None
    revision_id: str | None = None
    unit_id: str | None = None
    span_id: str | None = None
    relation: str = "support"
    role: str = "reference"
    manual_authority: bool = False
    held_out: bool = False
    # Why the citation did not resolve in the selected scope (span outside its
    # unit, unit not selected, ...). Such a ref supports nothing: its role is
    # ``unresolved`` and it is never recorded (Codex verification of F6).
    problem: str | None = None


@dataclass
class GateItem:
    client_item_id: str
    item_type: str
    operation: str = "create"
    entity_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)
    provenance: list[ProvenanceRef] = field(default_factory=list)
    # Overrides; when None the value is inferred from item_type/operation.
    establishes_semantic: bool | None = None
    destructive: bool | None = None
    # Held-out leakage: a teaching/generated-practice payload that embeds spans.
    is_teaching_or_practice: bool = False
    embedded_span_ids: list[str] = field(default_factory=list)
    # Explicit human/manual authority override for an otherwise-exam-only claim.
    manual_authority: bool = False
    # Test/enforcement seam for the lock guard when no vault/repository is wired.
    lock_reason: str | None = None
    # Append vocabulary (§10.2): the §10.2 intent this item maps to. On an append
    # proposal the gate uses this to enforce that any update/deactivate is a
    # `restructure_unlocked` item and that additive item types stay create-only.
    reconciliation_intent: str | None = None

    def is_semantic(self) -> bool:
        if self.establishes_semantic is not None:
            return self.establishes_semantic
        return self.item_type in _SEMANTIC_ITEM_TYPES and self.operation in {"create", "update"}

    def is_destructive(self) -> bool:
        if self.destructive is not None:
            return self.destructive
        return self.operation in {"update", "deactivate"}

    def refs(self) -> tuple[str, ...]:
        return (self.entity_id or self.client_item_id,)


@dataclass
class GateProposal:
    items: list[GateItem] = field(default_factory=list)
    # Conflict candidates the model flagged; each needs a source_conflict item or
    # an explicit non-conflict disposition (§8.7 conflict-disposition gate).
    conflict_candidates: list[str] = field(default_factory=list)
    non_conflict_dispositions: set[str] = field(default_factory=set)


@dataclass
class GateContext:
    registered_facet_ids: set[str] = field(default_factory=set)
    # Existing registry concepts — legal endpoints for proposed concept edges.
    registered_concept_ids: set[str] = field(default_factory=set)
    registered_capabilities: set[str] | None = None  # None = accept any capability
    selected_revision_ids: set[str] = field(default_factory=set)
    # extraction_id -> valid unit ids / span ids for that extraction run.
    extraction_units: dict[str, set[str]] = field(default_factory=dict)
    extraction_spans: dict[str, set[str]] = field(default_factory=dict)
    held_out_span_ids: set[str] = field(default_factory=set)
    token_budget: int | None = None
    token_estimate: int | None = None
    truncated: bool = False
    # Lexical near-duplicate threshold (Jaccard over claim/title tokens).
    near_duplicate_threshold: float = 0.85
    # Append mode (§10.2): when True, the append-vocabulary gate runs — any
    # update/deactivate outside a `restructure_unlocked` item hard-fails, and the
    # specialized additive item types must be create-only.
    append_mode: bool = False
    registered_facet_texts: dict[str, str] = field(default_factory=dict)
    # Slice 2 T5 cosine column: (proposed payload | registered id) x 2 -> the
    # definition-embedding cosine, or None. Display only: it never adds,
    # removes or re-grades a near-duplicate diagnostic.
    facet_cosine: Callable[[Any, Any], float | None] | None = None
    # Lock guard: when both are present, gates delegate to can_apply (only its
    # learning-object arm remains); otherwise they fall back to each item's
    # `lock_reason` field (pure unit tests).
    vault: Any = None
    repository: Any = None
    # Identifiability SEAM (KM5 doctor fills this; default = degenerate check).
    identifiability_hook: Callable[["GateProposal", "GateContext"], list[GateDiagnostic]] | None = None


@dataclass
class GateReport:
    diagnostics: list[GateDiagnostic] = field(default_factory=list)

    @property
    def hard_fails(self) -> list[GateDiagnostic]:
        return [d for d in self.diagnostics if d.severity == "hard_fail"]

    @property
    def reviews(self) -> list[GateDiagnostic]:
        return [d for d in self.diagnostics if d.severity == "review"]

    @property
    def blocked(self) -> bool:
        """True when any hard_fail is present — the proposal cannot be persisted."""

        return bool(self.hard_fails)

    @property
    def requires_review(self) -> bool:
        return bool(self.reviews)

    def gates_fired(self) -> set[str]:
        return {d.gate for d in self.diagnostics}


def run_synthesis_gates(proposal: GateProposal, ctx: GateContext) -> GateReport:
    """Run every §8.7 gate and collect typed diagnostics."""

    diagnostics: list[GateDiagnostic] = []
    for gate in _GATES:
        diagnostics.extend(gate(proposal, ctx))
    hook = ctx.identifiability_hook or _default_identifiability
    diagnostics.extend(hook(proposal, ctx))
    return GateReport(diagnostics=diagnostics)


# --- individual gates -------------------------------------------------------


def _gate_span_resolution(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        for ref in item.provenance:
            if ref.span_id is None or ref.extraction_id is None:
                continue
            valid = ctx.extraction_spans.get(ref.extraction_id, set())
            if ref.span_id not in valid:
                out.append(
                    GateDiagnostic(
                        gate="span_resolution",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=(
                            f"span {ref.span_id} does not resolve in extraction "
                            f"run {ref.extraction_id}"
                        ),
                        suggested_action="re-extract or drop the unresolved citation",
                    )
                )
    return out


def _gate_scope(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    if not ctx.selected_revision_ids:
        return []
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        for ref in item.provenance:
            if ref.revision_id is not None and ref.revision_id not in ctx.selected_revision_ids:
                out.append(
                    GateDiagnostic(
                        gate="scope",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=f"entity cites revision {ref.revision_id} outside selected scope",
                        suggested_action="restrict citations to the selected revisions",
                    )
                )
    return out


def _gate_unit_id_validity(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    if not ctx.extraction_units:
        return []
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        for ref in item.provenance:
            if ref.unit_id is None or ref.extraction_id is None:
                continue
            valid = ctx.extraction_units.get(ref.extraction_id, set())
            if ref.unit_id not in valid:
                out.append(
                    GateDiagnostic(
                        gate="unit_id_validity",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=(
                            f"unit {ref.unit_id} is not valid for extraction run "
                            f"{ref.extraction_id}"
                        ),
                        suggested_action="cite a unit id present in the extraction run",
                    )
                )
    return out


def _gate_citation_scope(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    """A citation outside the selected scope supports nothing (Codex verification of F6).

    The producer resolves each citation against the source set: the span must
    lie in the unit it is cited with, and that unit must be selected. One that
    does not is dropped from the entity's recorded provenance and counts as no
    support, so the provenance gates judge the entity without it. This review
    names it; the span/scope/unit gates above still hard-fail a citation that
    does not resolve at all.
    """

    out: list[GateDiagnostic] = []
    for item in proposal.items:
        for ref in item.provenance:
            if not ref.problem or _hard_failed_citation(ref, ctx):
                continue
            out.append(
                GateDiagnostic(
                    gate="citation_scope",
                    severity="review",
                    entity_refs=item.refs(),
                    message=f"citation {ref.extraction_id}:{ref.span_id} supports nothing: {ref.problem}",
                    suggested_action="cite a span from the selected units, in the unit that contains it",
                )
            )
    return out


def _hard_failed_citation(ref: ProvenanceRef, ctx: GateContext) -> bool:
    """Whether the span/scope/unit gates already fail this citation."""

    if ref.span_id is not None and ref.extraction_id is not None:
        if ref.span_id not in ctx.extraction_spans.get(ref.extraction_id, set()):
            return True
    if ctx.selected_revision_ids and ref.revision_id is not None and ref.revision_id not in ctx.selected_revision_ids:
        return True
    if ctx.extraction_units and ref.unit_id is not None and ref.extraction_id is not None:
        if ref.unit_id not in ctx.extraction_units.get(ref.extraction_id, set()):
            return True
    return False


def _gate_conflict_disposition(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    covered: set[str] = set(proposal.non_conflict_dispositions)
    for item in proposal.items:
        if item.item_type == "source_conflict":
            candidate = item.payload.get("candidate_id") or item.payload.get("conflict_candidate_id")
            if candidate is not None:
                covered.add(str(candidate))
    out: list[GateDiagnostic] = []
    for candidate in proposal.conflict_candidates:
        if candidate not in covered:
            out.append(
                GateDiagnostic(
                    gate="conflict_disposition",
                    severity="hard_fail",
                    entity_refs=(candidate,),
                    message=f"declared conflict candidate {candidate} has no disposition",
                    suggested_action="emit a source_conflict item or an explicit non-conflict disposition",
                )
            )
    return out


def _gate_lock_guard(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        if not item.is_destructive():
            continue
        reason = _lock_reason_for(item, ctx)
        if reason is not None:
            out.append(
                GateDiagnostic(
                    gate="lock_guard",
                    severity="hard_fail",
                    entity_refs=item.refs(),
                    message=f"destructive op on locked identity bypassed the lock guard: {reason}",
                    suggested_action="add to the learning object instead of restructuring it, or drop the destructive op",
                )
            )
    return out


def _lock_reason_for(item: GateItem, ctx: GateContext) -> str | None:
    """Delegate to can_apply when a vault/repository is wired, else use the
    item's injected lock_reason. Never a second enumerated lock list.

    Facet identity locks were removed (owner, 2026-10-12), so a facet update
    never fails here: applying one that rewords an existing facet writes a
    facet version with an undo. Only the learning-object arm (an LO, or a
    practice item of an LO, with recorded attempts) can still refuse."""

    if ctx.vault is not None and ctx.repository is not None and item.entity_id is not None:
        from learnloop.curriculum.curriculum_locks import Operation, can_apply

        entity_type = item.item_type if item.item_type in {"facet", "learning_object", "practice_item", "concept"} else "learning_object"
        op_type = "deactivate" if item.operation == "deactivate" else "blueprint_identity_change"
        result = can_apply(
            ctx.vault,
            ctx.repository,
            Operation(op_type=op_type, entity_type=entity_type, entity_id=item.entity_id),
        )
        if not result.legal:
            return "; ".join(r.detail for r in result.lock_reasons) or "identity is locked"
        return None
    return item.lock_reason


def _gate_adequate_provenance(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        if not item.is_semantic():
            continue
        if _has_semantic_authority(item):
            continue
        out.append(
            GateDiagnostic(
                gate="adequate_provenance",
                severity="review",
                entity_refs=item.refs(),
                message=(
                    "created/updated semantic contract lacks an in-scope span from a "
                    "role allowed semantic authority"
                ),
                suggested_action="attach an authoritative in-scope span or mark human/manual context",
            )
        )
    return out


def _has_semantic_authority(item: GateItem) -> bool:
    if item.manual_authority or any(ref.manual_authority for ref in item.provenance):
        return True
    return support_verdict((ref.role, ref.relation) for ref in item.provenance) == EXPLANATORY


def _known_facet_references(proposal: GateProposal, ctx: GateContext) -> set[str]:
    """Facet ids a reference may name: registered, proposed, or an alias of either.

    An alias resolves to its facet at load (``vault.facet_aliases``); facet
    identity keeps a merged candidate's id as the survivor's alias. Aliases
    count only while facet identity is on: off, the gate is today's.
    """

    known = set(ctx.registered_facet_ids) | {
        item.entity_id or item.client_item_id for item in proposal.items if item.item_type == "facet"
    }
    vault = getattr(ctx, "vault", None)
    settings = getattr(getattr(vault, "config", None), "facet_identity", None)
    if settings is not None and not getattr(settings, "enabled", True):
        return known
    if vault is not None:
        known |= set(getattr(vault, "facet_aliases", {}) or {})
    for item in proposal.items:
        if item.item_type == "facet" and isinstance(item.payload, dict):
            known |= {str(alias) for alias in item.payload.get("aliases") or [] if alias}
    return known


def _gate_criterion_targets_dag(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    known_facets = _known_facet_references(proposal, ctx)
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        criteria = _criteria_of(item)
        if not criteria:
            continue
        for criterion in criteria:
            for target in criterion.get("targets", []) or []:
                facet = target.get("facet")
                if facet is not None and str(facet) not in known_facets:
                    out.append(
                        GateDiagnostic(
                            gate="criterion_target",
                            severity="hard_fail",
                            entity_refs=item.refs(),
                            message=f"criterion target facet {facet} is not registered or proposed",
                            suggested_action="target a registered/proposed facet",
                        )
                    )
                capability = target.get("capability")
                if (
                    capability is not None
                    and ctx.registered_capabilities is not None
                    and str(capability) not in ctx.registered_capabilities
                ):
                    out.append(
                        GateDiagnostic(
                            gate="criterion_target",
                            severity="hard_fail",
                            entity_refs=item.refs(),
                            message=f"criterion target capability {capability} is unknown",
                            suggested_action="target a known capability",
                        )
                    )
        cycle = _first_cycle({str(c.get("id")): [str(d) for d in (c.get("depends_on") or [])] for c in criteria if c.get("id") is not None})
        if cycle is not None:
            out.append(
                GateDiagnostic(
                    gate="criterion_dag",
                    severity="hard_fail",
                    entity_refs=item.refs(),
                    message=f"criterion dependency DAG has a cycle: {' -> '.join(cycle)}",
                    suggested_action="break the criterion dependency cycle",
                )
            )
    return out


def _gate_recipe_validity(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    known_facets = _known_facet_references(proposal, ctx)
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        blueprints = _blueprints_of(item)
        if not blueprints:
            continue
        for blueprint in blueprints:
            recipes = blueprint.get("recipes") or []
            if not recipes:
                out.append(
                    GateDiagnostic(
                        gate="recipe_validity",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=f"blueprint {blueprint.get('id')} has no valid recipe",
                        suggested_action="add at least one AND/OR recipe to the blueprint",
                    )
                )
                continue
            for recipe in recipes:
                all_of = recipe.get("all_of") or []
                any_of = recipe.get("any_of") or []
                integration = recipe.get("integration")
                # A recipe with zero components in all three slots is vacuous.
                # `recipe_gaps` refuses to certify one (its `satisfied` requires
                # at least one contract component), so admitting it here would
                # author an LO that is permanently uncertifiable with no
                # diagnostic naming why. Mirror the authority at mint time.
                if (
                    not all_of
                    and not any_of
                    and not integration
                    # A recipe shape that predates the slot split carries only
                    # `facets`; judge those on that field rather than on slots
                    # it never declared.
                    and not (recipe.get("facets") or [])
                ):
                    out.append(
                        GateDiagnostic(
                            gate="recipe_validity",
                            severity="hard_fail",
                            entity_refs=item.refs(),
                            message=(
                                f"recipe {recipe.get('id') or '<unnamed>'} has no components "
                                "in any slot (all_of/any_of/integration): it can never be "
                                "demonstrated or certified"
                            ),
                            suggested_action="author at least one real component, or drop the recipe",
                        )
                    )
                    continue
                # A single-alternative `any_of` behaves exactly like `all_of`
                # under certification (>=1 alternative must be demonstrated, and
                # there is only one) while reading as optional to every human
                # reviewer — a required component mis-slotted. Review, not
                # hard-fail: the semantics are coherent, only the shape misleads.
                if not all_of and len(any_of) == 1:
                    out.append(
                        GateDiagnostic(
                            gate="recipe_validity",
                            severity="review",
                            entity_refs=item.refs(),
                            message=(
                                f"recipe {recipe.get('id') or '<unnamed>'} has a single-alternative "
                                "any_of and no all_of: the alternative is effectively required"
                            ),
                            suggested_action=(
                                "move the component to all_of, or author a second genuine substitute"
                            ),
                        )
                    )
                for facet in recipe.get("facets") or []:
                    if str(facet) not in known_facets:
                        out.append(
                            GateDiagnostic(
                                gate="recipe_validity",
                                severity="hard_fail",
                                entity_refs=item.refs(),
                                message=f"recipe references unresolved facet {facet}",
                                suggested_action="reference a registered/proposed facet in the recipe",
                            )
                        )
    return out


def _gate_dependency_closure(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    ids = {item.client_item_id for item in proposal.items}
    graph: dict[str, list[str]] = {}
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        graph[item.client_item_id] = list(item.depends_on)
        for dep in item.depends_on:
            if dep not in ids:
                out.append(
                    GateDiagnostic(
                        gate="dependency_closure",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=f"item depends on {dep} which is not in the proposal (dangling requirement)",
                        suggested_action="include the required item or remove the dependency",
                    )
                )
    cycle = _first_cycle(graph)
    if cycle is not None:
        out.append(
            GateDiagnostic(
                gate="dependency_closure",
                severity="hard_fail",
                entity_refs=tuple(cycle),
                message=f"proposal dependency graph has a cycle: {' -> '.join(cycle)}",
                suggested_action="break the dependency cycle so a closure exists",
            )
        )
    return out


def _gate_exam_authority(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        if not item.is_semantic():
            continue
        if item.manual_authority or any(ref.manual_authority for ref in item.provenance):
            continue
        # One rule (``role_authority.support_verdict``): exam material with no
        # explanatory citation beside it fails, whatever else is cited. A
        # notes, problem-set or unresolved citation never corroborates it
        # (Codex verification of F6).
        if support_verdict((ref.role, ref.relation) for ref in item.provenance) == EXAM_UNCORROBORATED:
            out.append(
                GateDiagnostic(
                    gate="exam_authority",
                    severity="hard_fail",
                    entity_refs=item.refs(),
                    message="exam-only evidence attempts to establish a canonical claim/equivalence/prerequisite",
                    suggested_action="corroborate with an explanatory source span or grant explicit manual authority",
                )
            )
    return out


def _gate_held_out_leakage(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    if not ctx.held_out_span_ids:
        return []
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        if not item.is_teaching_or_practice:
            continue
        leaked = sorted(set(item.embedded_span_ids) & ctx.held_out_span_ids)
        if leaked:
            out.append(
                GateDiagnostic(
                    gate="held_out_leakage",
                    severity="hard_fail",
                    entity_refs=item.refs(),
                    message=f"held-out exam span(s) {leaked} appear in a teaching/generated-practice payload",
                    suggested_action="regenerate a fresh surface that does not reproduce held-out content",
                )
            )
    return out


def _gate_token_truncation(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    over_budget = (
        ctx.token_budget is not None
        and ctx.token_estimate is not None
        and ctx.token_estimate > ctx.token_budget
    )
    if over_budget or ctx.truncated:
        out.append(
            GateDiagnostic(
                gate="token_truncation",
                severity="hard_fail",
                entity_refs=(),
                message=(
                    f"token/context budget exceeded or content truncated "
                    f"(estimate={ctx.token_estimate}, budget={ctx.token_budget}, truncated={ctx.truncated})"
                ),
                suggested_action="shard the synthesis into dependency-closed bundles or narrow scope",
            )
        )
    return out


def _gate_practice_exam_only(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        if item.item_type != "practice_item":
            continue
        if not item.provenance:
            continue
        roles = {ref.role for ref in item.provenance}
        if roles and roles <= ASSESSMENT_ONLY_ROLES:
            out.append(
                GateDiagnostic(
                    gate="practice_exam_only",
                    severity="review",
                    entity_refs=item.refs(),
                    message="practice item relies solely on an exam-role source",
                    suggested_action="ground the practice item in an explanatory/practice source or review",
                )
            )
    return out


def _gate_duplicate_ids_dangling(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    out: list[GateDiagnostic] = []
    seen: dict[str, str] = {}
    for item in proposal.items:
        key = item.entity_id
        if key is None:
            continue
        if key in seen and seen[key] != item.client_item_id:
            out.append(
                GateDiagnostic(
                    gate="duplicate_ids",
                    severity="hard_fail",
                    entity_refs=(key,),
                    message=f"duplicate entity id {key} across proposal items",
                    suggested_action="assign a unique id or merge the duplicate items",
                )
            )
        seen.setdefault(key, item.client_item_id)
    # Dangling concept_edge endpoints.
    concept_ids = (
        {
            item.entity_id or item.client_item_id
            for item in proposal.items
            if item.item_type == "concept"
        }
        | ctx.registered_concept_ids
        | ctx.registered_facet_ids  # legacy tolerance for facet-registry endpoints
    )
    for item in proposal.items:
        if item.item_type != "concept_edge":
            continue
        for endpoint_key in ("source", "target"):
            endpoint = item.payload.get(endpoint_key)
            if endpoint is not None and str(endpoint) not in concept_ids and not _endpoint_known(str(endpoint), proposal):
                out.append(
                    GateDiagnostic(
                        gate="dangling_edge",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=f"concept edge {endpoint_key} {endpoint} does not resolve",
                        suggested_action="create the endpoint or drop the edge",
                    )
                )
    return out


def _endpoint_known(endpoint: str, proposal: GateProposal) -> bool:
    for item in proposal.items:
        if item.item_type == "concept" and (item.entity_id == endpoint or item.client_item_id == endpoint):
            return True
    return False


def _cosine_note(ctx: GateContext, left: Any, right: Any) -> str:
    """``", cosine 0.91"`` beside the Jaccard, when T5 vectors exist (display only)."""

    if ctx.facet_cosine is None:
        return ""
    try:
        cosine = ctx.facet_cosine(left, right)
    except Exception:  # noqa: BLE001 - a display column never fails a gate
        return ""
    return "" if cosine is None else f", cosine {cosine:.2f}"


def _gate_near_duplicate_facets(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    facets = [item for item in proposal.items if item.item_type == "facet"]
    out: list[GateDiagnostic] = []
    texts: list[tuple[str, set[str]]] = []
    for item in facets:
        texts.append((item.entity_id or item.client_item_id, _facet_tokens(item.payload)))
    # Proposed-vs-proposed.
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            sim = _jaccard(texts[i][1], texts[j][1])
            if sim >= ctx.near_duplicate_threshold:
                cosine = _cosine_note(ctx, facets[i].payload, facets[j].payload)
                out.append(
                    GateDiagnostic(
                        gate="near_duplicate_facet",
                        severity="review",
                        entity_refs=(texts[i][0], texts[j][0]),
                        message=f"proposed facets {texts[i][0]} and {texts[j][0]} are near-duplicates (jaccard {sim:.2f}{cosine})",
                        suggested_action="review as a merge proposal; never auto-merge",
                    )
                )
    # Proposed-vs-registered.
    registered = {fid: _text_tokens(text) for fid, text in ctx.registered_facet_texts.items()}
    for index, (fid, tokens) in enumerate(texts):
        for rid, rtokens in registered.items():
            if rid == fid:
                continue  # an update row of a registered facet is that facet, not a duplicate of it
            sim = _jaccard(tokens, rtokens)
            if sim >= ctx.near_duplicate_threshold:
                cosine = _cosine_note(ctx, facets[index].payload, rid)
                out.append(
                    GateDiagnostic(
                        gate="near_duplicate_facet",
                        severity="review",
                        entity_refs=(fid, rid),
                        message=f"proposed facet {fid} is a near-duplicate of registered {rid} (jaccard {sim:.2f}{cosine})",
                        suggested_action="review as a merge proposal; never auto-merge",
                    )
                )
    return out


_ADDITIVE_ITEM_TYPES: frozenset[str] = frozenset(
    {"provenance_link", "notation_mapping", "source_conflict"}
)


def _gate_append_vocabulary(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    """Append vocabulary gate (§10.2/§10.3).

    On an append proposal, pure additivity is VERIFIED from item type + payload,
    never trusted from an intent label. Any update/deactivate that is not an
    explicit `restructure_unlocked` item hard-fails; the specialized additive item
    types (`provenance_link`/`notation_mapping`/`source_conflict`) must be
    create-only — a `provenance_link` whose operation would mutate an entity is
    rejected here."""

    if not ctx.append_mode:
        return []
    out: list[GateDiagnostic] = []
    for item in proposal.items:
        if item.item_type in _ADDITIVE_ITEM_TYPES:
            if item.operation != "create":
                out.append(
                    GateDiagnostic(
                        gate="append_vocabulary",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=(
                            f"additive item type {item.item_type} must be operation=create, "
                            f"not {item.operation} (specialized handlers never mutate an entity)"
                        ),
                        suggested_action="emit the additive item as a create, or route a real change through restructure_unlocked",
                    )
                )
            continue
        if item.operation in {"update", "deactivate"}:
            if _is_alias_only_facet_append(item, ctx):
                continue
            if item.reconciliation_intent != "restructure_unlocked":
                out.append(
                    GateDiagnostic(
                        gate="append_vocabulary",
                        severity="hard_fail",
                        entity_refs=item.refs(),
                        message=(
                            f"unexpected {item.operation} on {item.item_type} outside a "
                            f"restructure_unlocked item (intent={item.reconciliation_intent!r})"
                        ),
                        suggested_action="use a provenance_link/notation_mapping/source_conflict item, or mark restructure_unlocked",
                    )
                )
    return out


#: Facet proposal payload keys that are bookkeeping, never facet content
#: (mirrors ``facet_identity.authority.PROPOSAL_ONLY_KEYS``).
_PROPOSAL_ONLY_KEYS = ("expected_target_hash", "meaning_support")

#: Facet fields a facet-identity absorb may grow on a registered facet (an
#: append-legal, provably additive update: entries are only appended). Only
#: worked examples: a precondition narrows the facet's contract, so it is never
#: added through this alias-only path (review F2).
ATTACH_GROWABLE_FIELDS = ("positive_examples",)


def _is_alias_only_facet_append(item: GateItem, ctx: GateContext) -> bool:
    """Is this a D2 alias registration — provably additive, so append-legal?

    The D2 mint gate (Meas D2, ``learnloop.content.synthesis.facet_mint_gate``)
    refuses to mint a
    candidate facet that collapses into an existing one and instead appends the
    candidate id to that facet's ``aliases``. On the append path that arrives as a
    ``facet`` ``update``, which this gate would otherwise reject.

    Verified, never trusted from an intent label (this gate's own discipline): the
    payload must touch ``aliases`` and nothing else, and the new alias list must be
    a strict superset of the target's current one. An update that renames, retires,
    or edits any part of the semantic contract fails all three checks and still
    hard-fails, so §10.2's additivity invariant is unchanged — a facet's claim,
    repairs and status remain untouchable on an append.
    """

    if item.item_type != "facet" or item.operation != "update":
        return False
    # Proposal bookkeeping (the target hash, the citations that support a
    # grown example) is never written to the facet.
    if set(item.payload) - {"id", "aliases", *ATTACH_GROWABLE_FIELDS, *_PROPOSAL_ONLY_KEYS}:
        return False
    proposed = {str(alias) for alias in (item.payload.get("aliases") or [])}
    if not proposed:
        return False
    vault = ctx.vault
    facets = getattr(vault, "evidence_facets", None) if vault is not None else None
    existing_facet = facets.get(item.entity_id) if isinstance(facets, dict) else None
    existing = (
        {str(alias) for alias in (getattr(existing_facet, "aliases", None) or [])}
        if existing_facet is not None
        else set()
    )
    # Facet identity's absorb (handoff §4) may also grow the worked examples;
    # every current entry must stay, in order (growth only).
    for field_name in ATTACH_GROWABLE_FIELDS:
        if field_name not in item.payload:
            continue
        current = [str(value) for value in (getattr(existing_facet, field_name, None) or [])]
        grown = [str(value) for value in (item.payload.get(field_name) or [])]
        if grown[: len(current)] != current or len(grown) <= len(current):
            return False
    return existing < proposed


def _default_identifiability(proposal: GateProposal, ctx: GateContext) -> list[GateDiagnostic]:
    """Degenerate identifiability check (SEAM for KM5's §11.3 doctor).

    Two proposed facets with an identical discriminating signature and identical
    instructional repairs cannot be told apart by any assessment: emit a
    generate-discriminator need, coarsening only when repairs are identical.
    """

    facets = [item for item in proposal.items if item.item_type == "facet"]
    by_signature: dict[tuple[str, ...], list[GateItem]] = {}
    for item in facets:
        by_signature.setdefault(_facet_signature(item.payload), []).append(item)
    out: list[GateDiagnostic] = []
    for signature, group in by_signature.items():
        if len(group) < 2 or signature == ():
            continue
        refs = tuple(item.entity_id or item.client_item_id for item in group)
        repairs = {tuple(sorted(str(r) for r in (item.payload.get("instructional_repairs") or []))) for item in group}
        if len(repairs) == 1:
            out.append(
                GateDiagnostic(
                    gate="identifiability",
                    severity="review",
                    entity_refs=refs,
                    message="facets share a discriminating signature and identical repairs; no assessment can distinguish them",
                    suggested_action="coarsen to one facet (identical repairs) or author a distinguishing discriminator",
                )
            )
        else:
            out.append(
                GateDiagnostic(
                    gate="identifiability",
                    severity="review",
                    entity_refs=refs,
                    message="facets share a discriminating signature; no distinguishing assessment exists",
                    suggested_action="generate a discriminator (anchor/contrast probe or item)",
                )
            )
    return out


_GATES: tuple[Callable[[GateProposal, GateContext], list[GateDiagnostic]], ...] = (
    _gate_span_resolution,
    _gate_scope,
    _gate_unit_id_validity,
    _gate_citation_scope,
    _gate_conflict_disposition,
    _gate_lock_guard,
    _gate_adequate_provenance,
    _gate_criterion_targets_dag,
    _gate_recipe_validity,
    _gate_dependency_closure,
    _gate_exam_authority,
    _gate_held_out_leakage,
    _gate_token_truncation,
    _gate_practice_exam_only,
    _gate_duplicate_ids_dangling,
    _gate_near_duplicate_facets,
    _gate_append_vocabulary,
)


# --- helpers ----------------------------------------------------------------


def _criteria_of(item: GateItem) -> list[dict[str, Any]]:
    criteria = item.payload.get("criteria")
    if isinstance(criteria, list):
        return [c for c in criteria if isinstance(c, dict)]
    rubric = item.payload.get("grading_rubric")
    if isinstance(rubric, dict) and isinstance(rubric.get("criteria"), list):
        return [c for c in rubric["criteria"] if isinstance(c, dict)]
    return []


def _blueprints_of(item: GateItem) -> list[dict[str, Any]]:
    blueprints = item.payload.get("blueprints")
    if isinstance(blueprints, list):
        return [b for b in blueprints if isinstance(b, dict)]
    return []


def _facet_tokens(payload: dict[str, Any]) -> set[str]:
    parts = [payload.get("title") or "", payload.get("claim") or "", payload.get("description") or ""]
    return _text_tokens(" ".join(str(p) for p in parts))


def _facet_signature(payload: dict[str, Any]) -> tuple[str, ...]:
    claim = str(payload.get("claim") or payload.get("title") or "").strip().lower()
    error_sigs = tuple(sorted(str(s).strip().lower() for s in (payload.get("error_signatures") or [])))
    if not claim and not error_sigs:
        return ()
    return (claim, *error_sigs)


def _text_tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left and not right:
        return 0.0
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


#: Public aliases. The D2 mint gate
#: (``learnloop.content.synthesis.facet_mint_gate``) discovers its
#: "nearest existing neighbours" with the SAME lexical hint the §8.7
#: near-duplicate review surface above uses, so the review queue and the mint gate
#: can never disagree about which facets are neighbours. The hint only *proposes* a
#: pair; the admission decision is §3.0's harness — Meas D1: "the existing lexical
#: MinHash review ... stays as a hint for the review surface and is never promoted
#: to a merge criterion."
facet_tokens = _facet_tokens
jaccard = _jaccard


def _first_cycle(graph: dict[str, Iterable[str]]) -> list[str] | None:
    color: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        color[node] = 1
        stack.append(node)
        for neighbor in graph.get(node, []):
            neighbor = str(neighbor)
            if neighbor not in graph:
                continue
            state = color.get(neighbor, 0)
            if state == 1:
                idx = stack.index(neighbor)
                return [*stack[idx:], neighbor]
            if state == 0:
                found = visit(neighbor)
                if found is not None:
                    return found
        stack.pop()
        color[node] = 2
        return None

    for node in graph:
        if color.get(node, 0) == 0:
            found = visit(node)
            if found is not None:
                return found
    return None
