from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from learnloop.clock import SystemClock, parse_utc
from learnloop.db.scopes import pinned_repository_call
from learnloop.db.repositories import MasteryState, PracticeItemState, Repository
from learnloop.db.stores.attempts import GradingEvidenceRecord
from learnloop.curriculum.confusable_concepts import learner_observed_confusable_concepts
from learnloop.attempts.grading import resolved_rubric
from learnloop.attempts.lesson_priming import recorded_lesson_reply_primed
from learnloop.learner.mastery import display_mastery, sigmoid
from learnloop.learner.mastery_step_attribution import explain_mastery_step
from learnloop.scheduling.scheduler import (
    FOLLOWUP_REASONS,
    ScheduledItem,
    dominant_scheduler_reason,
    explain_practice_item,
)
from learnloop.content.sources.source_refs import source_ref_display_dto
from learnloop.reader.source_review import resolve_source_refs
from learnloop.vault.required_method import method_instruction
from learnloop.tutor.tutor_qa import hint_equivalents_for_attempt
from learnloop.vault.models import ErrorType, LoadedVault, PracticeItem, Rubric
from learnloop_sidecar.context import mastery_dto
from learnloop_sidecar.dto import to_camel, versioned
from learnloop_sidecar.errors import SidecarError


#: Reverse of the scheduler's follow-up reason table, used only as a fallback.
#: ``_insert_pending_followups`` routes three distinct ``action_type`` lanes onto
#: one ``intervention_followup`` component, and ``ScheduledItem.followup_kind``
#: carries the originating lane. ``ScheduledItem``s built without that field
#: (tests) recover the lane from the plain-English reason the scheduler puts
#: first. That matters: a certification cold probe is a held-out validity
#: check on something already certified, not a repair retry, and collapsing the
#: two makes the UI narrate a validity check as an intervention.
_FOLLOWUP_KIND_BY_REASON: dict[str, str] = {
    reason: kind for kind, reason in FOLLOWUP_REASONS.items()
}


def _followup_kind(scheduled: ScheduledItem) -> str:
    # Direct read: the scheduler stamps the lane it actually inserted under.
    if scheduled.followup_kind is not None:
        return scheduled.followup_kind
    for reason in scheduled.plain_english:
        kind = _FOLLOWUP_KIND_BY_REASON.get(reason)
        if kind is not None:
            return kind
    if scheduled.components.get("negative_surprise_followup", 0.0) > 0.0:
        return "negative_surprise_followup"
    return "intervention_followup"


@pinned_repository_call
def scheduled_item_dtos(
    vault: LoadedVault,
    repository: Repository,
    scheduled_items: list[ScheduledItem],
    *,
    now: datetime | None = None,
    item_states: Mapping[str, PracticeItemState] | None = None,
) -> list[dict[str, Any]]:
    """Serialize a queue with two bulk state reads, independent of its size.

    ``now`` pins the due/later split to one instant and ``item_states`` to one
    read of the item states (the router computes the offer's head with the same
    ones); by default each is read here.
    """

    if item_states is None:
        item_states = repository.practice_item_states()
    mastery_states = repository.mastery_states()
    return [
        _scheduled_item_dto(
            vault,
            scheduled,
            state=item_states.get(scheduled.practice_item_id),
            mastery=mastery_states.get(scheduled.learning_object_id),
            now=now,
        )
        for scheduled in scheduled_items
    ]


def scheduled_item_dto(
    vault: LoadedVault,
    repository: Repository,
    scheduled: ScheduledItem,
) -> dict[str, Any]:
    """Serialize one item; queue callers should use :func:`scheduled_item_dtos`."""

    return _scheduled_item_dto(
        vault,
        scheduled,
        state=repository.practice_item_state(scheduled.practice_item_id),
        mastery=repository.mastery_state(scheduled.learning_object_id),
    )


def _scheduled_item_dto(
    vault: LoadedVault,
    scheduled: ScheduledItem,
    *,
    state: PracticeItemState | None,
    mastery: MasteryState | None,
    now: datetime | None = None,
) -> dict[str, Any]:
    item = _require_item(vault, scheduled.practice_item_id)
    learning_object = vault.learning_objects.get(scheduled.learning_object_id)
    mastery_display = display_mastery(mastery) if mastery is not None else None
    is_followup = (
        scheduled.components.get("negative_surprise_followup", 0.0) > 0.0
        or scheduled.components.get("intervention_followup", 0.0) > 0.0
    )
    return to_camel(
        {
            "practice_item_id": scheduled.practice_item_id,
            "scheduler_slate_id": scheduled.scheduler_slate_id,
            "scheduler_candidate_id": scheduled.scheduler_candidate_id,
            "learning_object_id": scheduled.learning_object_id,
            "learning_object_title": learning_object.title if learning_object else scheduled.learning_object_id,
            "subject": _primary_subject(vault, item),
            "practice_mode": item.practice_mode,
            "selected_mode": scheduled.selected_mode,
            "priority": scheduled.priority,
            "components": scheduled.components,
            "readiness_factor": scheduled.readiness_factor,
            "plain_english": scheduled.plain_english,
            "dominant_reason": dominant_scheduler_reason(
                scheduled.components, vault.config
            ),
            "mastery": mastery_display.mastery_mean if mastery_display is not None else None,
            "mastery_variance": mastery_display.mastery_variance if mastery_display is not None else None,
            "due_at": state.due_at if state is not None else None,
            "due_status": _due_status(scheduled, state.due_at if state is not None else None, now=now),
            # A positive EIG marks a ranking-time candidate. Only the item with
            # a durable scheduler-backed presentation is a diagnostic probe.
            "is_probe": scheduled.components.get("probe_committed", 0.0) > 0.0,
            "is_followup": is_followup,
            # Which follow-up lane, so the surface can say what the item is FOR
            # instead of assuming every insertion is a repair.
            "followup_kind": _followup_kind(scheduled) if is_followup else None,
        }
    )


def scheduler_explanation_dto(scheduled: ScheduledItem) -> dict[str, Any]:
    return versioned(
        {
            "practice_item_id": scheduled.practice_item_id,
            "selected_mode": scheduled.selected_mode,
            "priority": scheduled.priority,
            "components": scheduled.components,
            "readiness_factor": scheduled.readiness_factor,
            "expected_information_gain": scheduled.components.get("probe_eig", 0.0),
            "plain_english": scheduled.plain_english,
        }
    )


def latest_scheduler_explanation_dto(record: dict[str, Any]) -> dict[str, Any]:
    return versioned(
        {
            "practice_item_id": record["practice_item_id"],
            "selected_mode": record["selected_mode"],
            "priority": record["priority"],
            "components": record["components"],
            "readiness_factor": record["readiness_factor"],
            "expected_information_gain": record.get("expected_information_gain", 0.0),
            "plain_english": record.get("plain_english") or [],
        }
    )


#: Kinds of block a serving surface may have to render. Closed on purpose: a new
#: instrument class whose stimulus lives on a new contract has to be added HERE,
#: which is the one edit that makes every consumer of :func:`item_presentation`
#: render it — instead of each surface growing its own private list of fields to
#: remember. Ordering within a served payload is the list's, not this tuple's.
PRESENTATION_BLOCK_KINDS = (
    "laddered_stem_stimulus",
    "prompt",
    "required_method_instruction",
    "error_hunt_worked_solution",
)


def item_presentation(item: PracticeItem) -> dict[str, Any]:
    """Everything the learner must SEE to answer ``item``, as ONE structure.

    Without it, two instrument classes (laddered stems and error hunts) could pass
    through the vault, wire, service and persistence layers with no renderer at all.

    WHY THIS IS A LIST OF TYPED BLOCKS AND NOT THREE MORE DTO FIELDS. The defect
    ``learnloop.substrate.instrument_serving`` exists to contain is a
    *presentation* gap:
    ``prompt`` was the only thing any surface carried, so an error hunt served
    its instruction ("repair the worked solution below") with no solution beneath
    it and a laddered-stem part served a question about a setup the learner never
    saw. Two independent renderers (practice and exams) each reading item fields
    they happened to know about is exactly how that happened, and adding
    ``workedSolutionMd`` beside ``prompt`` would reproduce it the next time an
    instrument class arrives. A surface that renders ``blocks`` in order cannot
    forget a member it has never heard of.

    NONBLANK, OR A TYPED REFUSAL. ``laddered_stem.stimulus_md`` is Optional on
    the model and ``worked_solution_md`` can be the empty string, so "renderable"
    is not implied by "present". An empty stimulus rendered as an empty div is
    the *silent* failure again — the learner cannot answer, the grader (which
    receives the solution through its own path) marks every planted error missed,
    and the projection banks negative facet mass for a repair nobody was shown
    the material to make. Refusing here is louder than that and strictly safer:
    the serve fails with a reason instead of manufacturing harmful evidence.

    The refusal is a data-level check and stays where rendering support exists: it
    is the arm ``instrument_serving.unservable_reason`` cannot make, because that
    predicate answers "can the app render this class at all", not "does this item
    carry the content".
    """

    blocks: list[dict[str, Any]] = []

    stem = getattr(item, "laddered_stem", None)
    if stem is not None:
        stimulus = (getattr(stem, "stimulus_md", None) or "").strip()
        if not stimulus:
            raise SidecarError(
                "item_stimulus_unrenderable",
                f"Practice Item {item.id} is one part of laddered stem "
                f"{stem.stem_id} but carries no stimulus, so the part cannot be "
                "answered. Author `laddered_stem.stimulus_md` on this part.",
                details={
                    "reason": "laddered_stem_stimulus_blank",
                    "practice_item_id": item.id,
                    "stem_id": stem.stem_id,
                },
            )
        blocks.append(
            {
                "kind": "laddered_stem_stimulus",
                "markdown": stem.stimulus_md,
                # Named as the SHARED setup so a learner meeting part 3 knows the
                # text is the same one parts 1-2 climbed, not a new scenario.
                "label": (
                    f"Shared setup · part {stem.part_index + 1} of {stem.part_count}"
                ),
                "stem_id": stem.stem_id,
            }
        )

    blocks.append({"kind": "prompt", "markdown": item.prompt, "label": None})

    # Method-explicit items: the instruction is rendered from the
    # item's required_method field as its own block after the statement,
    # never stored in, read from or removed from the statement, so nothing
    # the statement quotes stands for it. The assessment contract snapshotted
    # for this serve freezes the same field, and the grader is sent the same
    # sentence (``learnloop.vault.required_method.presented_prompt``).
    instruction = method_instruction(getattr(item, "required_method", None))
    if instruction is not None:
        blocks.append({"kind": "required_method_instruction", "markdown": instruction, "label": None})

    hunt = getattr(item, "error_hunt", None)
    if hunt is not None:
        solution = (getattr(hunt, "worked_solution_md", None) or "").strip()
        if not solution:
            raise SidecarError(
                "item_stimulus_unrenderable",
                f"Practice Item {item.id} is an error hunt with no worked "
                "solution, so the learner would be asked to repair work they "
                "cannot see. Author `error_hunt.worked_solution_md`.",
                details={
                    "reason": "error_hunt_worked_solution_blank",
                    "practice_item_id": item.id,
                },
            )
        blocks.append(
            {
                "kind": "error_hunt_worked_solution",
                "markdown": hunt.worked_solution_md,
                # Deliberately says nothing about how many errors are in it, or
                # whether there are any: the error-hunt contract forbids declaring the error count,
                # and the clean rotation ("a rotation that sometimes presents
                # correct work") is what kills the "there is always an error"
                # strategy. A label reading "find the mistakes" would leak both.
                # It is shown before the learner answers: "Worked solution" read as the answer given away.
                "label": "The work to check",
            }
        )

    return {"practice_item_id": item.id, "blocks": blocks}


def answered_presentation(item: PracticeItem, contract: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The presentation of the question a recorded answer was given,
    for a screen that reviews that answer.

    When the contract the answer was graded under governs (it froze a
    required method, or the item has one now:
    ``learnloop.vault.required_method.answered_prompt``), the item's
    presentation with its ``prompt`` block the contract's statement and its
    ``required_method_instruction`` block the contract's method (none when
    the contract froze none). None otherwise: the screen shows the item's
    own presentation.
    """

    current = getattr(item, "required_method", None)
    if contract is None or (current is None and method_instruction(contract.get("required_method")) is None):
        return None
    presentation = item_presentation(item)
    instruction = method_instruction(contract.get("required_method"))
    blocks: list[dict[str, Any]] = []
    for block in presentation["blocks"]:
        if block["kind"] == "required_method_instruction":
            continue
        if block["kind"] == "prompt":
            blocks.append({**block, "markdown": str(contract.get("prompt") or "")})
            if instruction is not None:
                blocks.append({"kind": "required_method_instruction", "markdown": instruction, "label": None})
            continue
        blocks.append(block)
    return {**presentation, "blocks": blocks}


@pinned_repository_call
def practice_item_detail(
    vault: LoadedVault, repository: Repository, practice_item_id: str, *, administer: bool = False, draft: Any = None
) -> dict[str, Any]:
    """An item's detail. ``administer``: this is a real serve (a session serve,
    behind the cold-check guard), and opens the cold administration of an
    active cold task. A read (feedback, the inspector, a
    sibling or primed-item preview) never opens one or writes its receipt.
    ``draft``: the serving session's (``reveal_ledger.serving_draft``), read by the administration's receipt."""

    item = _require_item(vault, practice_item_id)
    learning_object = vault.learning_object_for_item(item)
    if learning_object is None:
        raise SidecarError("not_found", f"{practice_item_id} references a missing Learning Object.")
    from learnloop.content.sources.exam_material import held_item

    hold = held_item(repository, item.id)
    scheduler = explain_practice_item(vault, repository, practice_item_id)
    rubric = _rubric_for_item(vault, item)
    max_points = rubric.max_points if rubric is not None else 4
    from learnloop.learner.assessment_contracts import snapshot_for_presentation

    # Grading evidence is stamped with the contract the learner was shown, so
    # the snapshot is taken when the item is served.
    assessment_contract_version_id = snapshot_for_presentation(repository, vault, item, rubric=rubric)
    active_cold_retry = repository.active_followup_task_for_item(
        item.id, kind="cold_retry"
    )
    if administer and active_cold_retry is not None:
        # Serving the detail for an item carrying an
        # active cold-retry task IS the administration open — record the
        # coldness snapshot (window state, surface eligibility, selection
        # basis, render-time exposure scan). Idempotent per task, and a
        # bookkeeping failure must never block the serve.
        try:
            from learnloop.attempts.coldness_receipt import (
                record_administration_snapshot,
            )

            record_administration_snapshot(
                vault, repository, task=active_cold_retry, draft=draft
            )
        except Exception:  # pragma: no cover - serve must not fail on receipts
            import logging

            logging.getLogger(__name__).warning(
                "coldness administration snapshot failed for %s",
                item.id,
                exc_info=True,
            )
    active_certification_probe = repository.active_followup_task_for_item(
        item.id, kind="certification_cold_probe"
    )
    if administer and active_certification_probe is not None:
        try:
            from learnloop.attempts.coldness_receipt import (
                record_certification_administration_snapshot,
            )

            record_certification_administration_snapshot(
                vault, repository, task=active_certification_probe, draft=draft
            )
        except Exception:  # pragma: no cover - serve must not fail on receipts
            import logging

            logging.getLogger(__name__).warning(
                "certification coldness administration snapshot failed for %s",
                item.id,
                exc_info=True,
            )
    return versioned(
        {
            "id": item.id,
            "learning_object_id": learning_object.id,
            "learning_object_title": learning_object.title,
            "subject": _primary_subject(vault, item),
            "subjects": vault.subjects_for_item(item),
            "practice_mode": item.practice_mode,
            "attempt_types_allowed": item.attempt_types_allowed,
            "teach_back_source": (
                item.teach_back_source.model_dump(mode="json")
                if item.teach_back_source is not None
                else None
            ),
            "evidence_facets": item.evidence_facets,
            "evidence_weights": item.evidence_weights,
            "prompt": item.prompt,
            # The shared instrument presentation payload. `prompt` above stays
            # for the surfaces that legitimately want only the question text
            # (the inspector's one-line preview, retire dialogs, card controls);
            # anything ASKING the learner to answer must render `presentation`,
            # which carries the prompt as one of its blocks.
            "presentation": item_presentation(item),
            # An item an assessment holds (an exam item, a lesson's delayed check until it is answered) carries no
            # key, rubric or hints, as the exam's own snapshot never did: it is graded, never self-graded, and its
            # screen offers no help (``assessment_hold`` says why).
            "assessment_hold": {"kind": hold} if hold is not None else None,
            "expected_answer": None if hold is not None else item.expected_answer,
            "hints": [] if hold is not None else item.hints,
            "hint_policy": {
                "max_useful_hints": item.hint_policy.max_useful_hints,
                "fsrs_rating_cap_by_hint": {str(k): v for k, v in item.hint_policy.fsrs_rating_cap_by_hint.items()},
                "mastery_alpha_dampening_by_hint": {
                    str(k): v for k, v in item.hint_policy.mastery_alpha_dampening_by_hint.items()
                },
            },
            "rubric": None if hold is not None else rubric_dto(rubric),
            "candidate_error_types": _candidate_error_types(vault, learning_object.concept),
            "tags": item.tags,
            "source_refs": [
                source_ref_display_dto(vault, repository, source_ref)
                for source_ref in item.provenance.source_refs
            ],
            "state": practice_item_state_dto(repository, item.id),
            "mastery": mastery_dto(repository, learning_object.id, vault),
            "scheduler": scheduler_explanation_dto(scheduler) if scheduler is not None else None,
            "attempts": practice_item_attempts(repository, item.id, max_points),
            "assessment_contract_version_id": assessment_contract_version_id,
            # Which delayed follow-up lane (if any) this item currently serves.
            # A `cold_retry` / `certification_cold_probe` must be answered
            # unassisted and unprimed (apply_attempt hard-rejects otherwise), so
            # the practice surface needs to WARN before the learner burns the
            # one measurement on a hint.
            "active_followup_kind": (
                active_cold_retry.get("kind")
                if active_cold_retry is not None
                else (
                    active_certification_probe.get("kind")
                    if active_certification_probe is not None
                    else None
                )
            ),
            # The practice screen offers "I know this" (a
            # routing preference, labelled as such) only while placement is on.
            "placement_active": _placement_active(vault),
            # A textbook exercise's provenance and its
            # answer key's honest label (absent for every other item).
            **_canonical_exercise_dto(repository, item),
        }
    )


def _canonical_exercise_dto(repository: Repository, item: Any) -> dict[str, Any]:
    canonical = getattr(item, "canonical_exercise", None)
    if canonical is None:
        return {}
    from contextlib import closing

    from learnloop.db.connection import connect
    from learnloop.db.stores.source_service import KEY_STATUS_LABELS, effective_key_status

    from learnloop.content.pipeline.add_source import learner_title

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        status = effective_key_status(connection, item)
        artifact = connection.execute("SELECT * FROM source_artifacts WHERE id=?",
                                      (canonical.source_id,)).fetchone()
        revision_id = canonical.revision_id or (artifact["current_revision_id"] if artifact is not None else None)
        revision = (connection.execute("SELECT * FROM source_revisions WHERE id=?", (revision_id,)).fetchone()
                    if revision_id else None)
    # The book's learner title (its file name in words when
    # it has no display title), as the Library names it.
    title = learner_title(dict(artifact), dict(revision) if revision is not None else None).strip() \
        if artifact is not None else ""
    return {"canonical_exercise": {
        **canonical.model_dump(mode="json"), "source_title": title or None,
        "key_status": status, "key_label": KEY_STATUS_LABELS.get(status, status),
        "authorship": "the statement is the book's; the answer key and rubric are LearnLoop's"}}


def _placement_active(vault: LoadedVault) -> bool:
    from learnloop.placement.state import placement_active

    return placement_active(vault)


def practice_item_attempts(
    repository: Repository, practice_item_id: str, max_points: int, limit: int = 10
) -> list[dict[str, Any]]:
    """Recent attempts on a Practice Item, newest first — the inspector's attempt-history table."""

    history: list[dict[str, Any]] = []
    for row in repository.list_recent_attempts_by_practice_item(practice_item_id, limit):
        surprise = repository.latest_attempt_surprise(row["id"]) or {}
        history.append(
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "attempt_type": row["attempt_type"],
                "rubric_score": row["rubric_score"],
                "max_points": max_points,
                "correctness": row["correctness"],
                "hints_used": row["hints_used"],
                "error_type": row["error_type"],
                "surprise_direction": surprise.get("surprise_direction"),
            }
        )
    return history


def learning_object_detail(vault: LoadedVault, repository: Repository, learning_object_id: str) -> dict[str, Any]:
    learning_object = vault.learning_objects.get(learning_object_id)
    if learning_object is None:
        raise SidecarError("not_found", f"Learning Object {learning_object_id} was not found.")
    prerequisite_concepts = [
        {**concept_reference_dto(vault, value), "source": "authored"}
        for value in learning_object.prerequisites
    ]
    confusable_concepts = _learning_object_confusable_concepts(vault, repository, learning_object_id)
    return to_camel(
        {
            "id": learning_object.id,
            "title": learning_object.title,
            "subjects": learning_object.subjects,
            "concept": learning_object.concept,
            "knowledge_type": learning_object.knowledge_type,
            "status": learning_object.status,
            "summary": learning_object.summary,
            "prerequisites": learning_object.prerequisites,
            "confusables": learning_object.confusables,
            "prerequisite_concepts": prerequisite_concepts,
            "confusable_concepts": confusable_concepts,
            "tags": learning_object.tags,
            "mastery": mastery_dto(repository, learning_object.id, vault),
            # Raw on-disk requirement recipes so the recipe-tree editor can
            # seed and round-trip the exact all_of/any_of/integration/modality
            # structure; to_camel camelCases the keys (all_of -> allOf).
            "blueprints": list(learning_object.blueprints),
            # "Assumed known (not tested)" and the self-report
            # and quick-check controls the inspector offers while placement is on.
            "placement": _learning_object_placement(vault, repository, learning_object.id),
        }
    )


def _learning_object_placement(vault: LoadedVault, repository: Repository, learning_object_id: str) -> dict[str, Any]:
    from learnloop_sidecar.handlers.placement import placement_payload

    payload = placement_payload(vault, repository, [learning_object_id])
    rows = payload.pop("learning_objects")
    return {**payload, **(rows[0] if rows else {"learning_object_id": learning_object_id, "assumed": False})}


def _learning_object_confusable_concepts(
    vault: LoadedVault,
    repository: Repository,
    learning_object_id: str,
) -> list[dict[str, Any]]:
    learning_object = vault.learning_objects[learning_object_id]
    rows = [
        {**concept_reference_dto(vault, value), "source": "authored"}
        for value in learning_object.confusables
    ]
    by_concept_id = {
        str(row["concept_id"]): row
        for row in rows
        if row["resolved"] and row["concept_id"] is not None
    }
    for observed in learner_observed_confusable_concepts(vault, repository, learning_object_id):
        metadata = {
            "probability": observed.probability,
            "prior_probability": observed.prior_probability,
            "evidence_count": observed.evidence_count,
            "last_observed_at": observed.last_observed_at,
        }
        existing = by_concept_id.get(observed.concept_id)
        if existing is not None:
            existing.update(metadata)
            existing["source"] = "authored_and_learner_observed"
            continue
        row = {
            **concept_reference_dto(vault, observed.concept_id),
            **metadata,
            "source": "learner_observed",
        }
        rows.append(row)
        by_concept_id[observed.concept_id] = row
    return rows


def resolve_concept_id(vault: LoadedVault, reference: str) -> str | None:
    """Resolve an exact concept id or an unambiguous title/alias reference."""

    if reference in vault.concepts:
        return reference
    needle = _normalize_concept_reference(reference)
    if not needle:
        return None
    matches: set[str] = set()
    for concept_id, concept in vault.concepts.items():
        values = [concept_id, concept.title, *concept.aliases]
        if any(_normalize_concept_reference(value) == needle for value in values):
            matches.add(concept_id)
    return next(iter(matches)) if len(matches) == 1 else None


def concept_reference_dto(vault: LoadedVault, reference: str) -> dict[str, Any]:
    concept_id = resolve_concept_id(vault, reference)
    concept = vault.concepts.get(concept_id) if concept_id is not None else None
    return {
        "reference": reference,
        "concept_id": concept_id,
        "title": concept.title if concept is not None else reference,
        "resolved": concept is not None,
    }


def concept_detail(vault: LoadedVault, concept_id: str) -> dict[str, Any]:
    concept = vault.concepts.get(concept_id)
    if concept is None:
        raise SidecarError("not_found", f"Concept {concept_id} was not found.")

    relations: list[dict[str, Any]] = []
    for edge in sorted(vault.edges, key=lambda item: (item.relation_type, item.id)):
        if edge.source != concept_id and edge.target != concept_id:
            continue
        other_id = edge.target if edge.source == concept_id else edge.source
        direction = "outgoing" if edge.source == concept_id else "incoming"
        relations.append(
            {
                "id": edge.id,
                "relation_type": edge.relation_type,
                "direction": direction,
                "concept": concept_reference_dto(vault, other_id),
                "strength": edge.strength,
                "rationale": edge.rationale,
            }
        )

    learning_objects = [
        {
            "id": learning_object.id,
            "title": learning_object.title,
            "knowledge_type": learning_object.knowledge_type,
            "status": learning_object.status,
        }
        for learning_object in sorted(vault.learning_objects.values(), key=lambda item: (item.title.lower(), item.id))
        if learning_object.concept == concept_id
    ]
    return to_camel(
        {
            "id": concept_id,
            "title": concept.title,
            "type": concept.type,
            "aliases": concept.aliases,
            "description": concept.description,
            "tags": concept.tags,
            "relations": relations,
            "learning_objects": learning_objects,
        }
    )


def _normalize_concept_reference(value: str) -> str:
    return " ".join(part for part in re.split(r"[^a-z0-9]+", value.lower()) if part)


def attempt_detail(vault: LoadedVault, repository: Repository, attempt_id: str) -> dict[str, Any]:
    attempt = repository.fetch_practice_attempt(attempt_id)
    if attempt is None:
        raise SidecarError("not_found", f"Attempt {attempt_id} was not found.")
    from learnloop.diagnosis.causal_attribution import causal_episode_for_attempt

    feedback = feedback_bundle(vault, repository, attempt_id)
    held = feedback.get("assessmentHold") is not None
    return versioned(
        {
            "id": attempt["id"],
            "practice_item_id": attempt["practice_item_id"],
            "learning_object_id": attempt["learning_object_id"],
            "subject": attempt["subject"],
            "concept": attempt["concept"],
            "practice_mode": attempt["practice_mode"],
            "attempt_type": attempt["attempt_type"],
            "learner_answer_md": attempt["learner_answer_md"],
            "rubric_score": attempt["rubric_score"],
            "correctness": attempt["correctness"],
            "confidence": attempt["confidence"],
            "latency_seconds": attempt["latency_seconds"],
            "hints_used": attempt["hints_used"],
            "error_type": attempt["error_type"],
            "grader_confidence": attempt["grader_confidence"],
            "manual_review": attempt["manual_review"],
            "manual_review_reason": attempt["manual_review_reason"],
            "session_id": attempt.get("session_id"),
            "scheduler_slate_id": attempt.get("scheduler_slate_id"),
            "scheduler_candidate_id": attempt.get("scheduler_candidate_id"),
            "created_at": attempt["created_at"],
            "feedback": feedback,
            # Debug-only causal audit surface. The learner-facing feedback bundle
            # receives the narrower claim-checked projection below. None while
            # the item is held: the episode quotes the diagnosis of the answer.
            "causal_episode": None if held else causal_episode_for_attempt(repository, attempt_id),
        }
    )


def _repair_claim_reason(receipt: dict[str, Any]) -> str | None:
    derived = receipt.get("derived") or {}
    if reason := derived.get("claim_downgraded_reason"):
        return reason
    dimensions = receipt.get("dimensions") or {}
    exposures = (dimensions.get("exposure_isolation") or {}).get("evidence") or {}
    for event in exposures.get("events") or []:
        if event.get("type") == "retrieval" and (reason := event.get("why")):
            return reason
    for name in ("retrieval_delay", "unassisted", "window_integrity"):
        dimension = dimensions.get(name) or {}
        if dimension.get("status") != "pass":
            evidence = dimension.get("evidence") or {}
            if reason := evidence.get("violation") or evidence.get("reason"):
                return reason
    return None


def _cold_check_result(
    vault: LoadedVault, repository: Repository, attempt: dict[str, Any]
) -> dict[str, Any] | None:
    """What the cold check this attempt just spent turned out to say.

    Non-null ONLY when the attempt consumed a ``cold_retry`` task — i.e. it was
    the single unassisted measurement an earlier assisted repair scheduled.
    Everything here is read back from records the submit path already wrote (the
    consumed task, the episode it closed, the ``causal_cold_outcomes`` row and
    the final coldness receipt). Re-opening feedback writes nothing.

    The verdict is deliberately reported in TWO parts. ``passed`` says whether
    the unassisted answer was right. ``claim`` says what the system is licensed
    to conclude from it. The learner verdict requires a cold retrieval in an
    intact window. The receipt separately records whether the repair effect
    can be attributed in isolation.
    """

    attempt_id = str(attempt["id"])
    try:
        task = repository.consumed_followup_task_for_attempt(
            attempt_id, kind="cold_retry"
        )
        if task is None:
            return None
        task_id = str(task["id"])
        context = task.get("context") or {}
        episode_id = str(task.get("remediation_episode_id") or "")
        episode = repository.remediation_episode(episode_id) if episode_id else None
        outcome_row = repository.causal_cold_outcome_for_task(task_id)
        outcome = str((outcome_row or {}).get("outcome") or "") or None
        receipt = repository.coldness_receipt_for_task_stage(task_id, "final")
        derived = (receipt or {}).get("derived") or {}
        passed = outcome == "cold_success"
        downgraded_reason = None
        if outcome in {"cold_success", "cold_failure"}:
            window = ((receipt or {}).get("dimensions") or {}).get("window_integrity") or {}
            # A repair that showed more of the answer than its budget keeps its
            # downgrade: otherwise assistance could buy a confirmation.
            if (
                derived.get("qualifies_as_cold_retrieval") is True
                and window.get("status") == "pass"
                and not derived.get("claim_downgraded_reason")
            ):
                claim = "repair_confirmed" if passed else "escalated_unrepaired"
            else:
                claim = "repair_effect_unestablished"
                downgraded_reason = _repair_claim_reason(receipt or {})
        else:
            # right_censored_expired, contaminated_or_assisted, missing_chain …
            # — the check happened but produced no verdict about the repair.
            claim = "unmeasured"
        case_kind = str(task.get("case_kind") or "")
        case_ref = str(task.get("case_ref") or "")
        summary = None
        if case_kind == "misconception" and case_ref:
            record = repository.misconception(case_ref)
            summary = getattr(record, "statement", None) if record is not None else None
        if not summary:
            learning_object = vault.learning_objects.get(
                str(attempt.get("learning_object_id") or "")
            )
            summary = (
                learning_object.title
                if learning_object is not None
                else (case_ref or "this idea")
            )
        return {
            "passed": passed,
            "outcome": outcome,
            "claim": claim,
            "claim_downgraded_reason": downgraded_reason,
            "case_kind": case_kind or None,
            "case_ref": case_ref or None,
            "case_summary": summary,
            "factor_id": (context.get("causal_factor_id") or None),
            "episode_id": episode_id or None,
            # The span the learner recognizes: the day the assisted repair
            # happened, and the day this check answered for it.
            "instructed_at": str(
                (episode or {}).get("created_at") or task.get("created_at") or ""
            )
            or None,
            "checked_at": str(
                (episode or {}).get("completed_at") or attempt.get("created_at") or ""
            )
            or None,
            "reveal_spend": context.get("reveal_spend"),
            "reveal_budget": context.get("reveal_budget"),
        }
    except Exception:  # pragma: no cover - feedback must never fail on a receipt
        import logging

        logging.getLogger(__name__).warning(
            "cold check result unavailable for attempt %s", attempt_id, exc_info=True
        )
        return None


@pinned_repository_call
def _displayed_repairs(vault: LoadedVault, repository: Repository, attempt_id: str, metadata: Mapping[str, Any]) -> list[dict[str, Any]]:
    from learnloop.diagnosis.recurrence.display import displayed_repair_suggestions

    return displayed_repair_suggestions(vault, repository, attempt_id, metadata.get("repair_suggestions"))


def feedback_bundle(
    vault: LoadedVault,
    repository: Repository,
    attempt_id: str,
) -> dict[str, Any]:
    attempt = repository.fetch_practice_attempt(attempt_id)
    if attempt is None:
        raise SidecarError("not_found", f"Attempt {attempt_id} was not found.")
    item = _require_item(vault, attempt["practice_item_id"])
    learning_object = vault.learning_objects.get(attempt["learning_object_id"])
    metadata = repository.fetch_attempt_feedback_metadata(attempt_id) or _legacy_feedback_metadata(repository, attempt_id)
    state = repository.practice_item_state(item.id)
    surprise = repository.latest_attempt_surprise(attempt_id) or {}
    mastery_after = mastery_dto(repository, attempt["learning_object_id"], vault)
    intervention_need = repository.intervention_need_for_attempt(attempt_id)
    gate_attempt_id = repository.followup_source_attempt(attempt_id)
    rating = repository.followup_rating(attempt_id)
    error_events = repository.error_events_for_attempt(attempt_id)
    from learnloop.diagnosis.causal_attribution import claim_checked_feedback
    from learnloop.diagnosis.guided_redo import guided_redo_available

    causal_feedback = claim_checked_feedback(vault, repository, attempt_id)
    matched_misconception = None
    for error_event in error_events:
        misconception_id = error_event.get("misconception_id")
        if not misconception_id:
            continue
        record = repository.misconception(str(misconception_id))
        if (
            record is not None
            and record.status in {"active", "resolving"}
            and record.correction_statement
        ):
            matched_misconception = {
                "id": record.id,
                "statement": record.statement,
                "correction_statement": record.correction_statement,
                "mechanism": record.mechanism,
                "target_facet": record.target_facet,
                "confused_with_facet": record.confused_with_facet,
                "status": record.status,
            }
            break
    # Regrade ledger fact: when this attempt's grading history carries a
    # persisted regrade (a grading epoch after the original), surface the
    # old→new receipt so the ledger card renders on a fresh load — not only
    # transiently after an in-screen trigger_regrade. Template-rendered fact.
    rubric = _rubric_for_item(vault, item)
    max_points = rubric.max_points if rubric is not None else 4
    # Auto-priming (reveal ledger): recorded on the attempt's debug payload at
    # submit time. Absent -- never zero -- when the ledger did not force it.
    debug_payload = repository.attempt_debug_payload(attempt_id) or {}
    raw_auto_primed = debug_payload.get("auto_primed_reveal_total")
    auto_primed_total = (
        float(raw_auto_primed) if isinstance(raw_auto_primed, (int, float)) else None
    )
    regrade_marker = repository.attempt_regrade_marker(attempt_id)
    # What the grade now stands on, and what the
    # grade it replaced stood on (see ``_epoch_grading_record``).
    grading_record, replaced_record = _grading_records(repository, attempt_id)
    regrade = None
    if regrade_marker is not None:
        old_score = float(regrade_marker["old_points"])
        new_score = float(regrade_marker["new_points"])
        if new_score < old_score:
            regrade_direction = "down"
        elif new_score > old_score:
            regrade_direction = "up"
        else:
            regrade_direction = "same"
        regrade = {
            "old_score": old_score,
            "new_score": new_score,
            "max_points": max_points,
            "regraded_at": regrade_marker["at"],
            "direction": regrade_direction,
            # The grade the regrade replaced was
            # held for review, so its score was the grader's provisional one
            # and the history never shows it.
            "old_held": _regrade_replaced_held(repository, attempt_id),
            # Each side out of its own grade's maximum:
            # the replaced grade's and the current one's, when recorded or the
            # item's is what it graded against; None when not known. Classic
            # keeps ``max_points`` (the item's) on both sides.
            "old_max_points": replaced_record["max_points"] if replaced_record is not None else None,
            "new_max_points": grading_record["max_points"],
        }
    from learnloop.attempts.attempts import attempt_graded_contract
    from learnloop.attempts.trace_evidence import learner_answer_part, volunteered_explanation
    from learnloop.held_grades import attempt_grade_held
    from learnloop.learner.assessment_contracts import contract_required_method

    trace_md = attempt.get("learner_answer_md")
    # The question as it was given: the contract the answer was presented and
    # first graded under. The key, criteria and maximum come from the grading
    # epoch the grade now stands on (``grading_record`` above).
    graded_contract = attempt_graded_contract(repository, attempt_id)
    contract = graded_contract.contract if graded_contract is not None else None
    bundle = {
            "attempt_id": attempt_id,
            "practice_item_id": item.id,
            "learning_object_id": attempt["learning_object_id"],
            "learning_object_title": learning_object.title if learning_object is not None else attempt["learning_object_id"],
            # Display only: a grade held for review (THE held
            # predicate, ``learnloop.held_grades``) is the grader's provisional
            # score, no evidence anywhere, so the surface says "held for
            # review" and never shows that score.
            "held_for_review": attempt_grade_held(repository, attempt_id),
            # The learner's own answer and volunteered line, apart, so feedback
            # can show "you wrote" beside a full answer.
            "learner_answer_md": learner_answer_part(trace_md),
            "learner_explanation_md": volunteered_explanation(trace_md),
            # The question as it was given, for the screen that shows it beside
            # the answers: a method-explicit answer's frozen statement and its
            # rendered instruction, or the frozen
            # statement of an item edited since; None when
            # the item's own presentation is the question it was given.
            "answered_presentation": _answered_presentation_or_none(
                item,
                {"prompt": contract.get("prompt"), "required_method": contract_required_method(contract)}
                if contract is not None
                else None,
            ),
            # The answer key, criteria and maximum the grade stands on: feedback shows "a full
            # answer", the criteria lines and the score out of these, never
            # today's key beside yesterday's grade, nor yesterday's key beside
            # a regrade that read today's. ``answered_source`` says where they
            # come from (``GRADING_RECORD_SOURCES``): the contract the grading
            # epoch cites (exact), or ``unrecorded``: no key or
            # criteria presented as graded, and only a maximum recorded with
            # the grade. Nothing is inferred from which versions were served.
            # Sent directly, so the screen never falls back to an item it
            # loaded before a regrade. The criteria are rows carrying their
            # id, never a map keyed by it: the bundle's camel-casing would
            # rename an id like ``criterion_correct_selection``.
            "answered_source": grading_record["source"],
            "answered_expected_answer": grading_record["expected_answer"],
            "answered_criteria": grading_record["criteria"],
            "answered_max_points": grading_record["max_points"],
            "rubric_score": attempt["rubric_score"] or 0,
            "max_points": max_points,
            "correctness": attempt["correctness"] or 0.0,
            "grader_confidence": attempt["grader_confidence"] or 0.0,
            "grading_source": metadata["grading_source"],
            "fallback_reason": metadata.get("fallback_reason"),
            "manual_review_reason": attempt["manual_review_reason"],
            "fsrs_rating": _rating_from_score(attempt["rubric_score"] or 0, _rubric_for_item(vault, item)),
            "next_due_at": state.due_at if state is not None else attempt["created_at"],
            "criterion_evidence": [
                criterion_evidence_dto(row, _rubric_for_item(vault, item))
                for row in _latest_evidence_per_criterion(repository.fetch_grading_evidence(attempt_id))
            ],
            "fatal_errors": metadata.get("fatal_errors") or [],
            "error_attributions": [
                error_event_dto(vault, row) for row in error_events
            ],
            "surprise": surprise_dto(surprise, vault.config.scheduler.followup.tau_followup_nats),
            "mastery_before": mastery_before_dto(surprise, mastery_after),
            "mastery_after": mastery_after,
            "mastery_step": mastery_step_dto(repository, attempt_id, attempt["correctness"]),
            "feedback_md": metadata.get("feedback_md"),
            "feedback_shown_count": metadata.get("shown_count", 0),
            "feedback_first_shown_at": metadata.get("first_shown_at"),
            "feedback_last_shown_at": metadata.get("last_shown_at"),
            # An escalated repair written at a recurrence group's
            # K-th answer leads (its eliciting question gets the response box).
            "repair_suggestions": _displayed_repairs(vault, repository, attempt_id, metadata),
            # Server truth for the "redo the part you missed" button: computed
            # with the same rule `start_guided_redo` enforces (the SELECTED
            # repair preserves a prefix), so a visible button cannot fail with
            # `guided_redo_unavailable`. Gating on "any suggestion has a
            # prefix" did exactly that whenever the selection differed.
            "guided_redo_available": guided_redo_available(repository, attempt_id),
            "intervention_need": intervention_need_dto(intervention_need),
            "primed": bool(attempt.get("primed")),
            # `primed` alone cannot tell the learner why: they submitted this as
            # an ordinary attempt and the reveal ledger reclassified it, because
            # tutor answers or repair displays had already covered part of the
            # solution. The total is the audit trail for that reclassification.
            "auto_primed": auto_primed_total is not None,
            "auto_primed_reveal_total": auto_primed_total,
            # Lesson replies the learner had not opened decided the priming (the fact recorded when the answer was
            # decided, never re-derived, so a reload says the same): the feedback says so instead of "shown".
            "lesson_reply_primed": _lesson_reply_primed_shown(repository, debug_payload),
            # Non-null only when this attempt WAS the unassisted check for an
            # earlier assisted repair. Announced after the grade, never before.
            "cold_check_result": _cold_check_result(vault, repository, attempt),
            # Canonical-source sections that spawned this item, for the
            # source-review panel (text section or video timestamp range).
            "source_refs": resolve_source_refs(vault, item, repository),
            # Non-null when this attempt is itself a follow-up: the rating
            # strip renders and rate_followup joins back to the gate decision.
            "followup_source": ({"gate_attempt_id": gate_attempt_id} if gate_attempt_id is not None else None),
            "followup_rating": (
                {"useful": rating["useful"], "rated_at": rating["rated_at"]} if rating is not None else None
            ),
            "followup_queued": any(
                isinstance(action, str)
                and (
                    action.startswith("negative_surprise_followup:")
                    or action.startswith("intervention_followup:queued:")
                )
                for action in surprise.get("triggered_actions", [])
            ),
            # Tutor questions that counted as hints on this attempt ("N
            # questions counted as hints" in the feedback UI).
            "question_hint_equivalents": hint_equivalents_for_attempt(repository, attempt),
            # The unresolved-cause diagnostic card: ambiguous localized
            # failures whose candidate causes imply different repairs. The UI
            # offers a one-tap "run a short diagnostic" targeting the cause set.
            "unresolved_causes": [
                {
                    "id": factor["id"],
                    "observation_id": factor["observation_id"],
                    "candidate_causes": factor["candidate_causes"],
                    "self_report": factor.get("self_report"),
                    "self_report_question": (
                        None
                        if factor.get("self_report") is not None
                        else {
                            "prompt": "What best describes what happened?",
                            "options": [
                                {"id": "slipped", "label": "I knew it and slipped"},
                                {"id": "believed_candidate", "label": "I believed one of these"},
                                {"id": "item_unclear", "label": "The item was unclear"},
                                {"id": "notation_confused", "label": "The notation confused me"},
                                {"id": "other_valid_approach", "label": "I used another valid approach"},
                                {"id": "diagnosis_wrong", "label": "The diagnosis is wrong"},
                            ],
                        }
                    ),
                }
                for factor in repository.unresolved_cause_factors_for_attempt(attempt_id)
            ],
            "matched_misconception": matched_misconception,
            # Receipt-checked, claim-typed overlay. The original feedback
            # generation remains unchanged; this is the authority/display gate.
            "causal_feedback": causal_feedback,
            # Persisted regrade ledger fact (None unless the attempt's grading
            # history carries a regrade). Renders the RegradeLedgerCard on load.
            "regrade": regrade,
            **_diagnosis_status_field(repository, attempt_id),
        }
    from learnloop.attempts import reveal_verdict_job

    if reveal_verdict_job.judged_here(vault):
        # What each tutor reply in this attempt's window was judged to show, per criterion with its quote (matched to
        # the graded criteria by id and wording); one that arrived after the submit says so (it did not change how
        # this answer was counted). What made the attempt practice with help (the verdict or the count) picks
        # feedback's words in place of the count's total; it is sent only where a judgment input was recorded.
        bundle.update(reveal_verdict_job.feedback_fields(repository, attempt, debug_payload=debug_payload,
                                                         graded_criteria=grading_record["criteria"]))
    from learnloop.content.sources.exam_material import held_item

    hold = held_item(repository, item.id)
    return versioned(held_attempt_projection(bundle, hold) if hold is not None else bundle)


#: What an attempt's feedback shows while its item is still held for an assessment (an exam answer recorded by its
#: sitting, the pool not yet released: an interrupted finish): the learner's own submission and its status. Every
#: other field is blanked to its empty value (the screens read the same shape): the key, the criteria, the question
#: (an exam's is shown only in its sitting), the grader's feedback and evidence, the diagnosis and its repairs, the
#: sources. A lesson's delayed check is never held here: its membership ends with its answer.
HELD_ATTEMPT_FIELDS = frozenset({
    "attempt_id", "practice_item_id", "learning_object_id", "learning_object_title", "held_for_review",
    "learner_answer_md", "learner_explanation_md", "rubric_score", "max_points", "correctness", "grader_confidence",
    "grading_source", "fallback_reason", "manual_review_reason", "fsrs_rating", "next_due_at", "surprise",
    "mastery_before", "mastery_after", "mastery_step", "feedback_shown_count", "feedback_first_shown_at",
    "feedback_last_shown_at", "primed", "auto_primed", "auto_primed_reveal_total", "followup_source",
    "followup_rating", "followup_queued", "question_hint_equivalents", "diagnosis_status",
})


def _lesson_reply_primed_shown(repository: Repository, debug_payload: Mapping[str, Any]) -> bool:
    """The recorded fact, as the learner may see it now. It says a lesson reply covered this answer, so it is not said
    while an inline check is being taken: the goal lens may hold that lesson's topic, and working out which lessons it
    holds is too costly for this line (a held exam answer's feedback blanks it too: it is not a retained field). The
    stored fact never changes."""

    if not recorded_lesson_reply_primed(debug_payload):
        return False
    from learnloop_sidecar.lesson_reply_line import a_check_is_open

    try:
        return not a_check_is_open(repository)
    except Exception:  # noqa: BLE001 - when it cannot be told, the feedback keeps today's words
        return False


def held_attempt_projection(bundle: Mapping[str, Any], kind: str) -> dict[str, Any]:
    """``bundle`` with only :data:`HELD_ATTEMPT_FIELDS` kept, the rest empty, and ``assessment_hold`` saying why."""

    def empty(value: Any) -> Any:
        if isinstance(value, bool):
            return False
        if isinstance(value, list):
            return []
        return None

    projected = {key: (value if key in HELD_ATTEMPT_FIELDS else empty(value)) for key, value in bundle.items()}
    projected["answered_source"] = "unrecorded"
    projected["assessment_hold"] = {"kind": kind}
    return projected


def _diagnosis_status_field(repository: Repository, attempt_id: str) -> dict[str, Any]:
    """``diagnosis_status`` when the attempt queued a diagnosis.

    Absent otherwise (joint vaults), so their bundle is unchanged and the
    feedback view never polls for a diagnosis that does not exist.
    """

    from learnloop.diagnosis.split.jobs import NOT_NEEDED, diagnosis_status

    status = diagnosis_status(repository, attempt_id)["status"]
    return {} if status == NOT_NEEDED else {"diagnosis_status": status}


def intervention_need_dto(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return to_camel(
        {
            "id": row["id"],
            "attempt_id": row.get("attempt_id"),
            "learning_object_id": row["learning_object_id"],
            "practice_item_id": row.get("practice_item_id"),
            "desired_intent": row["desired_intent"],
            "trigger_reason": row["trigger_reason"],
            "target_facets": row.get("target_facets") or [],
            "error_types": row.get("error_types") or [],
            "priority": row.get("priority"),
            "status": row["status"],
            "blocked_reason": row["blocked_reason"],
            "candidate_requirements": row.get("candidate_requirements") or {},
            "diagnostic_focus": row.get("diagnostic_focus"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
    )


def _answered_presentation_or_none(item: PracticeItem, contract: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """:func:`answered_presentation`, or None when the item cannot be rendered
    (the screen then falls back to the item's own presentation; feedback is
    never refused over the question's display).

    Feedback also shows the frozen statement of an item whose prompt was
    edited after the answer, so the question sits beside the
    answer key it was given with.
    """

    try:
        presented = answered_presentation(item, contract)
        if presented is not None or contract is None:
            return presented
        frozen = contract.get("prompt")
        if not isinstance(frozen, str) or frozen == item.prompt:
            return None
        presentation = item_presentation(item)
        return {
            **presentation,
            "blocks": [
                {**block, "markdown": frozen} if block["kind"] == "prompt" else block
                for block in presentation["blocks"]
            ],
        }
    except SidecarError:
        return None


#: Where the key, criteria and maximum a grade stands on come from. Nothing is
#: inferred about which version of the item an
#: epoch read:
#:
#: * ``contract``: the epoch cites the assessment contract it read (a first
#:   grade; from regrade contracts, mvp-0.26, every regrade and adjudication;
#:   below it a method-explicit regrade): exact;
#: * ``unrecorded``: every other epoch (an ordinary regrade made below
#:   mvp-0.26, an answer graded before contracts). Nothing recorded says what
#:   it read, so no key or criteria are presented as graded, and only a
#:   maximum recorded with the grade (a blind record's) is given. From
#:   mvp-0.26 no new epoch is unrecorded, and such an epoch that is an
#:   attempt's current grade is held for review.
GRADING_RECORD_SOURCES = ("contract", "unrecorded")


def _grading_epochs(repository: Repository, attempt_id: str) -> list[list[GradingEvidenceRecord]]:
    """The attempt's grading epochs in written order, the grade's current one last.

    One rule with replay (``learnloop.grading_epochs``): an epoch is a
    distinct ``grading_revision``, or a legacy row's ``created_at``; the
    current one is chosen among the live rows (from regrade contracts,
    mvp-0.26, every new epoch carries the attempt's next revision and
    supersedes every live row), never by a first-seen stamp; earlier epochs
    follow their last row's ``(created_at, revision, id)``, so a regrade
    stamped in its original's second still sorts after it.
    """

    from learnloop.grading_epochs import ordered_epochs

    return [
        list(epoch.rows)
        for epoch in ordered_epochs(repository.fetch_grading_evidence(attempt_id, include_superseded=True))
    ]


def _epoch_recorded_max_points(repository: Repository, attempt_id: str, epoch: list[GradingEvidenceRecord]) -> int | None:
    """The maximum written WITH this epoch's grade, or None.

    Only a blind grade record carries one (``max_points``, linked to the
    epoch's rows by their agent run). Evidence rows store the points awarded,
    never a criterion's maximum, and every replay rewrites the attempt's
    ``correctness``, so neither records what the epoch graded out of.
    """

    run_ids = sorted({row.agent_run_id for row in epoch if row.agent_run_id})
    if not run_ids:
        return None
    marks = ",".join("?" for _ in run_ids)
    with repository.connection() as connection:
        if connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'blind_grade_records'"
        ).fetchone() is None:
            return None
        found = connection.execute(
            f"SELECT record_json FROM blind_grade_records WHERE attempt_id = ? AND agent_run_id IN ({marks}) "
            "ORDER BY created_at DESC, id DESC LIMIT 1",
            (attempt_id, *run_ids),
        ).fetchone()
    if found is None:
        return None
    try:
        record = json.loads(found[0]) if isinstance(found[0], str) else (found[0] or {})
    except ValueError:
        return None
    value = record.get("max_points") if isinstance(record, dict) else None
    return int(value) if isinstance(value, (int, float)) and value > 0 else None


def _epoch_grading_record(
    repository: Repository,
    attempt_id: str,
    epoch: list[GradingEvidenceRecord],
) -> dict[str, Any]:
    """What one grading epoch stands on: its cited
    contract, exactly; else ``unrecorded`` (an epoch written before regrade
    contracts, mvp-0.26: every later grading cites its contract)."""

    version_id = next((row.assessment_contract_version_id for row in epoch if row.assessment_contract_version_id), None)
    if version_id is not None:
        stored = repository.fetch_assessment_contract_version(str(version_id))
        if stored is not None:
            contract = dict(stored.get("contract") or {})
            return {
                "source": "contract",
                "expected_answer": contract.get("expected_answer"),
                "criteria": _answered_criteria(contract),
                "max_points": _answered_max_points(contract),
            }
    return {
        "source": "unrecorded",
        "expected_answer": None,
        "criteria": None,
        "max_points": _epoch_recorded_max_points(repository, attempt_id, epoch),
    }


def _grading_records(
    repository: Repository, attempt_id: str
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """(the grading record of the grade's current epoch, that of the epoch it
    replaced or None)."""

    epochs = _grading_epochs(repository, attempt_id)
    if not epochs:
        return {"source": "unrecorded", "expected_answer": None, "criteria": None, "max_points": None}, None
    current = _epoch_grading_record(repository, attempt_id, epochs[-1])
    previous = _epoch_grading_record(repository, attempt_id, epochs[-2]) if len(epochs) > 1 else None
    return current, previous


def _answered_criteria(contract: Mapping[str, Any] | None) -> list[dict[str, Any]] | None:
    """``[{"criterion_id", "description", "points_possible"}]`` as the grading
    contract froze them, or None without one. Rows, not a
    map keyed by id: the id is data and survives camel-casing."""

    if contract is None:
        return None
    criteria: list[dict[str, Any]] = []
    for raw in contract.get("criteria") or []:
        if not isinstance(raw, Mapping) or not raw.get("id"):
            continue
        criteria.append(
            {
                "criterion_id": str(raw["id"]),
                "description": str(raw.get("description") or raw["id"]),
                "points_possible": float(raw.get("max_points") or 0.0),
            }
        )
    return criteria


def _answered_max_points(contract: Mapping[str, Any] | None) -> int | None:
    """The grading contract's maximum score, or None without one."""

    if contract is None:
        return None
    from learnloop.learner.assessment_contracts import rubric_from_contract

    try:
        return int(rubric_from_contract(dict(contract)).max_points)
    except (KeyError, TypeError, ValueError):
        return None


def _regrade_replaced_held(repository: Repository, attempt_id: str) -> bool:
    """Was the grade the latest regrade replaced held for review?

    THE held predicate evaluated on that grade: a blind record of the attempt
    held it (``held_grades.record_held_for_review``) and nothing in that
    grading epoch was assessed. Display only: the regrade history then says
    "held for review" where it would have shown the provisional score.
    """

    from learnloop.outcome_contract import grade_held_for_review, unassessed_evidence_row

    with repository.connection() as connection:
        if connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'blind_grade_records'"
        ).fetchone() is None:
            return False
        held_records = 0
        for (record_json,) in connection.execute(
            "SELECT record_json FROM blind_grade_records WHERE attempt_id = ?", (attempt_id,)
        ):
            try:
                record = json.loads(record_json) if isinstance(record_json, str) else (record_json or {})
            except ValueError:
                continue
            if isinstance(record, dict) and grade_held_for_review(record.get("grading_support")):
                held_records += 1
        if not held_records:
            return False
    # The epoch the current grade replaced, in the one epoch order replay
    # reads (``_grading_epochs``), never by its first row's stamp.
    epochs = _grading_epochs(repository, attempt_id)
    if len(epochs) < 2:
        return False
    return not any(not unassessed_evidence_row(row.attribution_json) for row in epochs[-2])


def _latest_evidence_per_criterion(rows: list[GradingEvidenceRecord]) -> list[GradingEvidenceRecord]:
    """One live row per criterion for display: the latest grading epoch's.

    A regrade of a model-graded attempt leaves the original model rows live
    beside its own (it supersedes the self-grade tier), and the feedback rubric
    would show every criterion twice. The attempt's
    grade, and every fold that reads "the latest epoch", is the regrade's, so
    the display shows that row. The ledger itself is untouched (display only).
    """

    latest: dict[str, GradingEvidenceRecord] = {}
    for row in rows:
        current = latest.get(row.criterion_id)
        if current is None or (
            (row.created_at, -1 if row.grading_revision is None else row.grading_revision, row.id)
            >= (current.created_at, -1 if current.grading_revision is None else current.grading_revision, current.id)
        ):
            latest[row.criterion_id] = row
    return [row for row in rows if latest.get(row.criterion_id) is row]


def criterion_evidence_dto(row: GradingEvidenceRecord, rubric: Rubric | None) -> dict[str, Any]:
    from learnloop.attempts.grading_support import UNASSESSED_CRITERION_LABEL
    from learnloop.substrate.canonical_projection import unassessed_evidence_row

    criterion = None
    if rubric is not None:
        criterion = next((candidate for candidate in rubric.criteria if candidate.id == row.criterion_id), None)
    # PF-c: an unverified criterion is not assessed (the learner took a
    # different route to a verified answer); it is shown as such, never as
    # lost points, and the grade excludes it.
    assessed = not unassessed_evidence_row(row.attribution_json)
    return to_camel(
        {
            "criterion_id": row.criterion_id,
            "criterion_description": criterion.description if criterion is not None else row.criterion_id,
            "points_awarded": row.points_awarded,
            "points_possible": criterion.points if criterion is not None else 0,
            "evidence": row.evidence,
            "notes": row.notes,
            "grader_tier": row.grader_tier,
            # Rubric tier ("core" | "transfer") — the feedback UI shows a pill
            # when a rubric actually distinguishes tiers (teach_back items).
            "tier": getattr(criterion, "tier", None) if criterion is not None else None,
            "assessed": assessed,
            "not_assessed_label": None if assessed else UNASSESSED_CRITERION_LABEL,
        }
    )


def error_event_dto(vault: LoadedVault, row: dict[str, Any]) -> dict[str, Any]:
    error_type = vault.error_types.get(row["error_type"])
    return to_camel(
        {
            "id": row["id"],
            "attempt_id": row["attempt_id"],
            "learning_object_id": row["learning_object_id"],
            "error_type": row["error_type"],
            "error_title": error_type.title if isinstance(error_type, ErrorType) else None,
            "severity": row["severity"],
            "is_misconception": row["is_misconception"],
            "repair_plan": row["repair_plan"],
            "status": row["status"],
            "created_at": row["created_at"],
        }
    )


def mastery_before_dto(
    surprise: dict[str, Any], mastery_after: dict[str, Any] | None
) -> dict[str, Any] | None:
    """Reconstruct the pre-attempt mastery posterior for the Belief-update panel.

    The attempt only persists the *current* (post-update) mastery state, but the
    surprise row records the logit-space prior/posterior in ``posterior_delta``
    (mu_before / P_before). We map ``mu_before``/``P_before`` back to display
    space with the same delta-method conversion as ``display_mastery`` so the
    frontend's before→after bars and surprise badge render. Returns ``None`` when
    no surprise was recorded (e.g. legacy attempts), matching the DTO contract.
    """

    delta = surprise.get("posterior_delta") or {}
    mu_before = delta.get("mu_before")
    var_before = delta.get("P_before")
    if mu_before is None or var_before is None:
        return None
    mean = sigmoid(mu_before)
    variance = (mean * (1 - mean)) ** 2 * var_before
    after_count = mastery_after.get("evidenceCount") if mastery_after else None
    evidence_count = max(0, after_count - 1) if isinstance(after_count, int) else 0
    return to_camel(
        {
            "mean": mean,
            "variance": variance,
            "evidence_count": evidence_count,
            "last_evidence_at": None,
        }
    )


def mastery_step_dto(
    repository: Repository, attempt_id: str, observed_correctness: float | None
) -> dict[str, Any] | None:
    """Why the posterior moved this far: the observation-weight factor chain.

    Derived from the attempt's persisted debug payload, so it renders for older
    attempts too. ``None`` when the payload is missing or carries no weight --
    the panel then simply omits the strip.
    """

    explanation = explain_mastery_step(
        repository.attempt_debug_payload(attempt_id),
        observed_correctness=observed_correctness,
    )
    if explanation is None:
        return None
    return to_camel(
        {
            "observation_weight": explanation.observation_weight,
            "factors": [
                {
                    "key": factor.key,
                    "label": factor.label,
                    "detail": factor.detail,
                    "multiplier": factor.multiplier,
                }
                for factor in explanation.factors
            ],
            "expected_correctness": explanation.expected_correctness,
            "observed_correctness": explanation.observed_correctness,
            "dominant_factor_key": explanation.dominant_factor_key,
            "at_weight_floor": explanation.at_weight_floor,
            "product_reconciles": explanation.product_reconciles,
        }
    )


def surprise_dto(row: dict[str, Any], followup_threshold_nats: float | None = None) -> dict[str, Any]:
    gate = row.get("gate_diagnostics") or {}
    return to_camel(
        {
            "predictive_surprise": row.get("predictive_surprise"),
            "bayesian_surprise": gate.get("bayesian_surprise", row.get("bayesian_surprise")),
            "surprise_direction": gate.get("surprise_direction", row.get("surprise_direction")),
            "fsrs_interval_factor": row.get("fsrs_interval_factor"),
            "followup_threshold_nats": gate.get("tau_followup_nats", followup_threshold_nats),
            "triggered_actions": row.get("triggered_actions") or [],
            "suppressed_actions": row.get("suppressed_actions") or [],
            # Per-attempt record of which trigger/threshold/gate decided the
            # follow-up outcome; the feedback screen renders its decisive signal.
            "gate_diagnostics": row.get("gate_diagnostics"),
        }
    )


def practice_item_state_dto(repository: Repository, practice_item_id: str) -> dict[str, Any] | None:
    state = repository.practice_item_state(practice_item_id)
    if state is None:
        return None
    return to_camel(
        {
            "difficulty": state.difficulty,
            "stability": state.stability,
            "retrievability": state.retrievability,
            "due_at": state.due_at,
            "last_attempt_at": state.last_attempt_at,
            "active": state.active,
        }
    )


def rubric_dto(rubric: Rubric | None) -> dict[str, Any] | None:
    """The resolved rubric, criteria dumped WHOLE.

    ``model_dump()`` already carries the authored observation contract —
    ``targets`` (facet/capability/role) and ``depends_on`` — and the frontend
    type is what was hiding them. Nothing is filtered here on purpose: a rubric
    the app cannot fully inspect is one whose authored measurement claims can
    only be checked by reading YAML.
    """

    if rubric is None:
        return None
    return to_camel(
        {
            "max_points": rubric.max_points,
            "criteria": [criterion.model_dump() for criterion in rubric.criteria],
            "fatal_errors": [fatal.model_dump() for fatal in rubric.fatal_errors],
        }
    )


def _candidate_error_types(vault: LoadedVault, concept: str | None) -> list[dict[str, Any]]:
    """Error taxonomy the self-grade form offers per under-credited criterion.

    Every vault error type is selectable, but those tied to this item's concept
    (via ``related_concepts``) are flagged ``relevant`` and sorted to the top so
    the picker leads with the most likely attributions (the rest follow, ordered
    by title). Keys stay snake_case; ``versioned`` camel-cases the whole bundle.
    """

    def _relevant(error_type: ErrorType) -> bool:
        return concept is not None and concept in error_type.related_concepts

    ordered = sorted(
        vault.error_types.values(),
        key=lambda error_type: (not _relevant(error_type), error_type.title.lower(), error_type.id),
    )
    return [
        {
            "id": error_type.id,
            "title": error_type.title,
            "is_misconception": error_type.is_misconception,
            "severity_default": error_type.severity_default,
            "relevant": _relevant(error_type),
        }
        for error_type in ordered
    ]


def _require_item(vault: LoadedVault, practice_item_id: str) -> PracticeItem:
    item = vault.practice_items.get(practice_item_id)
    if item is None:
        raise SidecarError("not_found", f"Practice Item {practice_item_id} was not found.")
    return item


def _rubric_for_item(vault: LoadedVault, item: PracticeItem) -> Rubric | None:
    try:
        return resolved_rubric(vault, item)
    except Exception:
        return vault.rubric_for_item(item)


def _primary_subject(vault: LoadedVault, item: PracticeItem) -> str | None:
    subjects = vault.subjects_for_item(item)
    return subjects[0] if subjects else None


def _due_status(scheduled: ScheduledItem, due_at: str | None, *, now: datetime | None = None) -> str:
    if (
        scheduled.components.get("negative_surprise_followup", 0.0) > 0.0
        or scheduled.components.get("intervention_followup", 0.0) > 0.0
    ):
        return "followup"
    if scheduled.components.get("probe_eig", 0.0) > 0.0:
        return "probe"
    parsed_due = parse_utc(due_at)
    if now is None:
        now = SystemClock().now().astimezone(UTC)
    if parsed_due is not None and parsed_due <= now:
        return "due"
    return "later"


def _legacy_feedback_metadata(repository: Repository, attempt_id: str) -> dict[str, Any]:
    evidence = repository.fetch_grading_evidence(attempt_id)
    source = "codex" if any(row.grader_tier >= 3 for row in evidence) else "self"
    return {
        "grading_source": source,
        "fallback_reason": None,
        "fatal_errors": [],
        "feedback_md": None,
        "repair_suggestions": [],
    }


def _rating_from_score(score: int, rubric: Rubric | None) -> str:
    max_points = rubric.max_points if rubric is not None else 4
    ratio = score / max(max_points, 1)
    if ratio <= 0.25:
        return "again"
    if ratio <= 0.5:
        return "hard"
    if ratio < 0.85:
        return "good"
    return "easy"
