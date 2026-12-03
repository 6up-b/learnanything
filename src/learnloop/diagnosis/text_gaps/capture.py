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

from learnloop import algorithm_versions
from learnloop.clock import utc_now_iso
from learnloop.db.stores.input_captures import CaptureIntegrityError, canonical, dependency_graph, digest, require
from learnloop.db.stores.write_provenance import WriteRecord, grading_marks
from learnloop.diagnosis.input_capture import CapturedContext, Fragment, NamedFragment, capture_context


def enabled(vault: Any) -> bool:
    tag = algorithm_versions.DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION
    return tag in algorithm_versions.SUCCESSOR_CHAIN and vault.config.algorithms.algorithm_version in (
        algorithm_versions.successors_from(tag)
    )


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

    fragments = text.capture_fragments or _fragments(
        text, WriteRecord.incomplete("reader_source_revision_unrecorded"),
    )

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
        read=lambda connection: fragments, render=render, owner_guard=lambda connection: owner.guard(),
        recorded_at=utc_now_iso(owner.clock),
    )


def validate_reference(connection, capture_id, *, owner_id, algorithm_version):
    frozen = require(connection, capture_id)
    if frozen.owner_kind != "learner_text_gap_job" or frozen.owner_id != owner_id \
            or frozen.purpose != "learner_gap_reading":
        raise CaptureIntegrityError("reading capture belongs to another job; live repair required")
    if frozen.algorithm_version != algorithm_version:
        raise CaptureIntegrityError("reading capture predates the loaded algorithm; live repair required")


def validate_reading(reading):
    owner = _owner.get()
    if owner is not None and reading is not None and reading.capture_id:
        with owner.repository.connection() as connection:
            validate_reference(connection, reading.capture_id, owner_id=owner.owner_id,
                               algorithm_version=owner.algorithm_version)
