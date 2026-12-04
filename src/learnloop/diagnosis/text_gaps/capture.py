"""Gap-reader adapter for the common input boundary.

The successor is not admitted by the upgrade chain yet. Its adapter can be
exercised independently while the remaining producers are being integrated.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from typing import Any, Callable

from learnloop import input_capture
from learnloop.clock import utc_now_iso
from learnloop.db.stores.input_captures import CaptureIntegrityError, canonical, dependency_graph, digest, require
from learnloop.db.stores.write_provenance import WriteRecord, grading_marks
from learnloop.input_capture import CapturedContext, Fragment, NamedFragment, capture_context


def enabled(vault: Any) -> bool:
    return input_capture.enabled(vault)


@dataclass(frozen=True)
class ReaderOwner:
    repository: Any
    algorithm_version: str
    owner_id: str
    owner_revision: str
    guard: Callable[[], None]
    clock: Any


_owner: ContextVar[ReaderOwner | None] = ContextVar("gap_reader_capture_owner", default=None)


@contextmanager
def scope(repository, vault, text, *, owner_guard, owner_id, owner_revision, clock):
    owner = ReaderOwner(
        repository, vault.config.algorithms.algorithm_version, owner_id or text.subject_key,
        owner_revision, owner_guard or (lambda: None), clock,
    ) if enabled(vault) else None
    token = _owner.set(owner)
    try:
        yield
    finally:
        _owner.reset(token)


def reader_fragments(connection: Any, text: Any) -> tuple[Fragment, ...]:
    """Read identities alongside the source payload, before the source snapshot closes."""
    from learnloop.diagnosis.text_gaps.provenance import text_record

    record, _ = dependency_graph(connection, text_record(connection, text))
    for attempt, contracts in record.inputs.answers.items():
        if not contracts or None in contracts:
            record = record.join(WriteRecord.incomplete(f"answer_contract_unknown:{attempt}"))
    stamps = tuple(sorted(grading_marks(connection, record.inputs.answers).items()))
    return _fragments(text, record, stamps)


def _fragments(text, record, stamps=()):
    common = dict(record=record, source_kind=text.source_kind, source_id=text.source_id,
                  prior_read=True, grading_stamps=stamps)
    answer = {**common, "source_kind": "answer", "source_id": text.attempt_id} if text.attempt_id else common
    fragments = [Fragment(id="learner_text", text=text.text, source_revision=digest(text.text), **answer)]
    for key, value in text.context.items():
        if key == "learning_objects" and isinstance(value, list):
            for index, name in enumerate(value):
                topic = text.anchor_learning_object_ids[index] if index < len(text.anchor_learning_object_ids) else None
                if topic is not None and isinstance(name, str):
                    fragments.append(NamedFragment(
                        id=canonical([key, index]), text=name, topic_id=topic, name_role="title",
                        source_revision=digest(name),
                        **{**common, "source_kind": "learning_object", "source_id": topic},
                    ))
                else:
                    fragments.append(Fragment(
                        id=canonical([key, index]), text=canonical(name),
                        record=record.join(WriteRecord.incomplete("shown_topic_identity_unknown")),
                    ))
        else:
            origin = ({**common, "source_kind": "practice_item", "source_id": text.practice_item_id}
                      if key == "item_prompt" else common)
            fragments.append(Fragment(id=canonical([key]), text=canonical(value),
                                      source_revision=digest(canonical(value)), **origin))
    return tuple(fragments)


def reader_request(text: Any) -> CapturedContext | None:
    owner = _owner.get()
    if owner is None:
        return None
    from learnloop.diagnosis.text_gaps.judges import reader_prompt, reader_version

    # The fragment layout the prompt renders from; a source with no prepared capture (anything but a stuck answer)
    # is read inside the capture's snapshot, keeping every input its record names, labelled unverified.
    fragments = text.capture_fragments or _fragments(text, WriteRecord())

    def read(connection):
        if text.capture_fragments:
            return text.capture_fragments
        from learnloop.diagnosis.text_gaps.provenance import text_record

        return _fragments(text, text_record(connection, text).join(
            WriteRecord.incomplete("reader_source_revision_unrecorded")))

    def render(values):
        context = {}
        for fragment, value in zip(fragments[1:], values[1:], strict=True):
            path = json.loads(fragment.id)
            if len(path) == 2:
                context.setdefault(path[0], []).append(value if isinstance(fragment, NamedFragment) else json.loads(value))
            else:
                context[path[0]] = json.loads(value)
        # Empty lists still belong to the rendered view.
        if text.context.get("learning_objects") == []:
            context["learning_objects"] = []
        return reader_prompt(replace(text, text=values[0], context=context))

    return capture_context(
        owner.repository, owner_kind="learner_text_gap_job", owner_id=owner.owner_id,
        owner_revision=owner.owner_revision, purpose="learner_gap_reading", algorithm_version=owner.algorithm_version,
        builder_version="gap_reader_capture_v1", prompt_version=reader_version(text), cutoff={},
        read=read, render=render, owner_guard=lambda connection: owner.guard(),
        recorded_at=utc_now_iso(owner.clock),
    )


def validate_reference(connection, capture_id, *, owner_id, algorithm_version, purpose="learner_gap_reading"):
    frozen = require(connection, capture_id)
    if frozen.owner_kind != "learner_text_gap_job" or frozen.owner_id != owner_id \
            or frozen.purpose != purpose:
        raise CaptureIntegrityError("reading capture belongs to another job; live repair required")
    if frozen.algorithm_version != algorithm_version:
        raise CaptureIntegrityError("reading capture predates the loaded algorithm; live repair required")


def validate_reading(reading):
    owner = _owner.get()
    if owner is not None and reading is not None and reading.capture_id:
        with owner.repository.connection() as connection:
            validate_reference(connection, reading.capture_id, owner_id=owner.owner_id,
                               algorithm_version=owner.algorithm_version)


def repair_checkpoint(vault, text, state, checkpoint):
    """A refused old reading is superseded by a fresh live read, never recertified."""
    owner = _owner.get()
    if owner is None:
        return
    from learnloop.db.stores.input_captures import get

    reading = (state.get("decided") or {}).get("reading") or state.get("reading")
    if not reading:
        # A creation checkpointed with no reading (saved by an earlier attempt, before the tag or before its reading
        # was kept) still owes its publication: a draft without this tag's capture is retained and labelled, never
        # published as if its inputs were known, and never refused for good.
        draft = state.get("created") or {}
        if draft.get("draft") and not _draft_capture_current(draft.get("capture_id"), owner):
            _repair_partial_publication(vault, state, checkpoint, owner)
        return
    if text.context_judge != "gap_reader":
        return
    ref = reading.get("capture_id")
    with owner.repository.connection() as connection:
        frozen = get(connection, ref) if ref else None
        if frozen is not None:
            if frozen.owner_kind != "learner_text_gap_job" or frozen.owner_id != owner.owner_id:
                raise CaptureIntegrityError("reading capture belongs to another job; live repair required")
            if frozen.algorithm_version == owner.algorithm_version:
                validate_reference(connection, ref, owner_id=owner.owner_id, algorithm_version=owner.algorithm_version)
                created = state.get("created") or {}
                if not created.get("draft"):
                    return
                from learnloop.diagnosis.text_gaps.contract import DRAFT_PURPOSE

                ref = created.get("capture_id")
                frozen = get(connection, ref) if ref else None
                if frozen is not None:
                    if (frozen.owner_kind, frozen.owner_id, frozen.purpose) != (
                        "learner_text_gap_job", owner.owner_id, DRAFT_PURPOSE,
                    ):
                        raise CaptureIntegrityError("draft capture belongs to another job; live repair required")
                    if frozen.algorithm_version == owner.algorithm_version:
                        return
    created = state.get("created") or {}
    if (created.get("learning_object_id") in vault.learning_objects
            or created.get("concept_id") in vault.concepts or (state.get("edge") or {}).get("edge_id")):
        _repair_partial_publication(vault, state, checkpoint, owner)
        return
    repairs = [*(state.get("capture_repairs") or []), {
        "replaced_capture_id": ref, "algorithm_version": owner.algorithm_version,
        "reason": "stale_algorithm" if frozen else "capture_missing", "recorded_at": utc_now_iso(owner.clock),
    }]
    checkpoint(reading=None, decided=None, created=None, capture_repairs=repairs)


def _draft_capture_current(ref, owner):
    from learnloop.db.stores.input_captures import get
    from learnloop.diagnosis.text_gaps.contract import DRAFT_PURPOSE

    with owner.repository.connection() as connection:
        frozen = get(connection, ref) if ref else None
    if frozen is None:
        return False
    if (frozen.owner_kind, frozen.owner_id, frozen.purpose) != ("learner_text_gap_job", owner.owner_id, DRAFT_PURPOSE):
        raise CaptureIntegrityError("draft capture belongs to another job; live repair required")
    return frozen.algorithm_version == owner.algorithm_version


def _repair_partial_publication(vault, state, checkpoint, owner):
    """Finish the recorded output ids, retaining uncertainty about their old inputs."""
    from learnloop.db.stores.input_captures import get
    from learnloop.diagnosis.text_gaps.contract import DRAFT_PURPOSE
    from learnloop.input_capture import IdentityFragment
    from learnloop.vault_lock import vault_mutation_lock

    reading = dict((state.get("decided") or {}).get("reading") or state.get("reading") or {})
    created = dict(state.get("created") or {})
    repairs = list(state.get("capture_repairs") or [])
    with vault_mutation_lock(vault.root, purpose="captured_prerequisite_repair"):
        for saved, purpose in ((reading, "learner_gap_reading"), (created, DRAFT_PURPOSE)):
            if not saved:
                continue
            ref = saved.get("capture_id")
            with owner.repository.connection() as connection:
                frozen = get(connection, ref) if ref else None
            if frozen is not None:
                if (frozen.owner_kind, frozen.owner_id, frozen.purpose) != (
                    "learner_text_gap_job", owner.owner_id, purpose,
                ):
                    raise CaptureIntegrityError("partial publication belongs to another job; live repair required")
                if frozen.algorithm_version == owner.algorithm_version:
                    continue
            repair = {"replaced_capture_id": ref, "reason": "stale_algorithm" if frozen else "capture_missing",
                      "algorithm_version": owner.algorithm_version, "recorded_at": utc_now_iso(owner.clock),
                      "action": "retain_partial_publication", "purpose": purpose}
            record = (frozen.record if frozen else WriteRecord.from_json(saved.get("provenance"))).join(
                WriteRecord.incomplete("partial_draft_original_inputs_unverified"))
            # A live repair records the old checkpoint; it cannot certify a past model input from today's files.
            repaired = capture_context(
                owner.repository, owner_kind="learner_text_gap_job", owner_id=owner.owner_id,
                owner_revision=owner.owner_revision, purpose=purpose, algorithm_version=owner.algorithm_version,
                builder_version="partial_publication_repair_v1", prompt_version="none", cutoff=repair,
                read=lambda connection, saved=saved, record=record: (
                    IdentityFragment(id="retained_checkpoint", text=canonical(saved), record=record),),
                render=lambda values: "", owner_guard=lambda connection: owner.guard(),
                recorded_at=utc_now_iso(owner.clock), parent_capture_id=frozen.id if frozen else None,
            )
            saved["capture_id"] = repaired.capture_id
            repair["replacement_capture_id"] = repaired.capture_id
            repairs.append(repair)
        decided = state.get("decided")
        if decided:
            decided = {**decided, "reading": reading}
        checkpoint(reading=reading, decided=decided, created=created, capture_repairs=repairs)


@contextmanager
def dispatch_requests(prepared):
    owner = _owner.get()
    if owner is None or prepared is None:
        yield prepared
        return
    from learnloop.input_capture import capture_requests

    with capture_requests(owner.repository, prepared, owner_guard=owner.guard,
                          recorded_at=utc_now_iso(owner.clock)) as dispatch:
        yield dispatch


def draft_request(vault, text, reading, context, provenance):
    owner = _owner.get()
    if owner is None:
        return None
    from learnloop.diagnosis.text_gaps.contract import DRAFT_PROMPT_VERSION, DRAFT_PURPOSE
    from learnloop.diagnosis.text_gaps.judges import draft_prompt

    def read(connection):
        record = provenance
        stamps = dict(stamp for fragment in text.capture_fragments for stamp in fragment.grading_stamps)
        if reading.capture_id:
            validate_reference(connection, reading.capture_id, owner_id=owner.owner_id,
                               algorithm_version=owner.algorithm_version)
            parent = require(connection, reading.capture_id)
            record = record.join(parent.record)
            for node in json.loads(parent.dependencies_json)["nodes"]:
                if node.get("kind") == "answer" and node.get("grading_mark"):
                    if node["id"] in stamps and stamps[node["id"]] != node["grading_mark"]:
                        record = record.join(WriteRecord.incomplete(f"dependency_revision_changed:{node['id']}"))
                    stamps[node["id"]] = node["grading_mark"]
        else:
            record = record.join(WriteRecord.incomplete("drafter_reading_capture_unrecorded"))
        fragments = [Fragment(id="context", text=canonical(context), record=record,
                              source_kind=text.source_kind, source_id=text.source_id,
                              prior_read=True, grading_stamps=tuple(sorted(stamps.items())))]
        names = []
        if text.anchor and context["asking_learning_objective"]:
            names.append((text.anchor, "title", context["asking_learning_objective"]["title"]))
        if reading.prerequisite_refs and reading.prerequisite_name:
            names.append((reading.prerequisite_refs[0], "prerequisite", reading.prerequisite_name))
        for lo in vault.learning_objects.values():
            concept = vault.concepts.get(lo.concept)
            if concept and concept.title in context["concepts_in_subject"]:
                names.append((lo.id, "concept", concept.title))
        fragments.extend(NamedFragment(id=f"name:{index}", text=name, topic_id=topic, name_role=role,
                                       record=record, source_kind="learning_object", source_id=topic,
                                       source_revision=digest(name), prior_read=True,
                                       grading_stamps=tuple(sorted(stamps.items())))
                         for index, (topic, role, name) in enumerate(names))
        return tuple(fragments)

    return capture_context(
        owner.repository, owner_kind="learner_text_gap_job", owner_id=owner.owner_id,
        owner_revision=owner.owner_revision, purpose=DRAFT_PURPOSE, algorithm_version=owner.algorithm_version,
        builder_version="gap_drafter_capture_v1", prompt_version=DRAFT_PROMPT_VERSION, cutoff={}, read=read,
        render=lambda values: draft_prompt(json.loads(values[0])), owner_guard=lambda connection: owner.guard(),
        recorded_at=utc_now_iso(owner.clock), parent_capture_id=reading.capture_id,
    )


@contextmanager
def draft_publication(created, *, root):
    """Keep the lease stable while publishing the checkpoint's files."""
    owner = _owner.get()
    if owner is None:
        yield
        return
    from learnloop.diagnosis.text_gaps.contract import DRAFT_PURPOSE
    from learnloop.vault_lock import vault_mutation_lock

    # Other vault writers lock files before syncing SQLite; reversing that order deadlocks competing publishers.
    with vault_mutation_lock(root, purpose="captured_prerequisite_publication"), \
            owner.repository.atomic(), owner.repository.connection() as connection:
        owner.guard()
        if not created.get("capture_id"):
            raise CaptureIntegrityError("draft capture missing; live repair required")
        validate_reference(connection, created["capture_id"], owner_id=owner.owner_id,
                           algorithm_version=owner.algorithm_version, purpose=DRAFT_PURPOSE)
        yield
