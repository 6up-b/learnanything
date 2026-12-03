"""Render and freeze one request from fragments carrying their read identities.

Adapters supply the selected fragments and the final request renderer. The short
transaction ends before dispatch; only the returned request may be sent. File
names come from those same fragments, never a later content reload.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from learnloop.db.stores.input_captures import Capture, canonical, dependency_graph, digest, insert
from learnloop.db.stores.write_provenance import WriteRecord, fold_topic_records, grading_marks


@dataclass(frozen=True)
class Fragment:
    id: str
    text: str
    record: WriteRecord = field(default_factory=lambda: WriteRecord.incomplete("fragment_inputs_unaccounted"))
    source_kind: str | None = None
    source_id: str | None = None
    source_revision: str | None = None
    prior_read: bool = False
    grading_stamps: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class NamedFragment(Fragment):
    record: WriteRecord = field(default_factory=WriteRecord)
    topic_id: str = ""
    name_role: str = "title"

    def __post_init__(self):
        if not self.topic_id or not self.name_role:
            raise ValueError("a shown name requires its topic and role")


@dataclass(frozen=True)
class CapturedContext:
    request: str
    capture_id: str


def capture_context(
    repository: Any, *, owner_kind: str, owner_id: str, owner_revision: str, purpose: str,
    algorithm_version: str, builder_version: str, prompt_version: str, cutoff: Mapping[str, Any],
    read: Callable[[Any], tuple[Fragment, ...]], render: Callable[[tuple[str, ...]], str],
    owner_guard: Callable[[Any], None], recorded_at: str,
    parent_capture_id: str | None = None,
) -> CapturedContext:
    """Freeze the selected fragments and wrapper bytes under the writer's lease.

    ``read`` runs in the capture transaction. An adapter carrying earlier reads
    sets ``prior_read`` and provides stamps for the entire expanded closure.
    Those claims stay recorded even when the current head has changed.
    """
    from learnloop.db.stores.input_captures import require

    with repository.atomic(), repository.connection() as connection:
        owner_guard(connection)
        if parent_capture_id:
            require(connection, parent_capture_id)
        fragments = read(connection)
        if len({fragment.id for fragment in fragments}) != len(fragments):
            raise ValueError("capture fragment ids must be unique")
        frozen = []
        joined = WriteRecord()
        nodes: dict[str, dict[str, Any]] = {}
        edges = []
        for fragment in fragments:
            names = {fragment.topic_id: [fragment.text]} if isinstance(fragment, NamedFragment) else {}
            record = fold_topic_records(connection, fragment.record, titles=names)
            record, graph = dependency_graph(connection, record)
            for node in graph["nodes"]:
                nodes[node["identity"]] = node
            edges.extend(graph["edges"])
            stamps = dict(fragment.grading_stamps)
            if fragment.prior_read:
                current = grading_marks(connection, record.inputs.answers)
                for attempt in sorted(record.inputs.answers):
                    if attempt not in stamps:
                        record = record.join(WriteRecord.incomplete(f"dependency_revision_unstamped:{attempt}"))
                    elif stamps[attempt] != current.get(attempt):
                        record = record.join(WriteRecord.incomplete(f"dependency_revision_changed:{attempt}"))
            refs = []
            for attempt, contracts in sorted(record.inputs.answers.items()):
                node = {"kind": "answer", "id": attempt, "contracts": list(contracts),
                        "grading_mark": stamps.get(attempt), "basis": "recorded_claim",
                        "payload_hash": None, "provenance_row_ids": []}
                key = digest(canonical(node))
                nodes[key] = {"identity": key, **node}
                refs.append(key)
                edges.append({"from_fragment": fragment.id, "to": key, "kind": "reads"})
            fragment_row = {
                "id": fragment.id, "source_kind": fragment.source_kind, "source_id": fragment.source_id,
                "source_revision": fragment.source_revision, "sha256": digest(fragment.text),
                "bytes": len(fragment.text.encode("utf-8")), "dependencies": refs, "record": record.as_json(),
            }
            if isinstance(fragment, NamedFragment):
                fragment_row.update(topic_id=fragment.topic_id, name_role=fragment.name_role,
                                    shown_name=fragment.text, shown_name_sha256=digest(fragment.text))
            frozen.append(fragment_row)
            joined = joined.join(record)
        request = render(tuple(fragment.text for fragment in fragments))
        if not isinstance(request, str):
            raise TypeError("the request renderer must return UTF-8 text")
        capture = Capture.build(
            owner_kind=owner_kind, owner_id=owner_id, owner_revision=owner_revision, purpose=purpose,
            basis="captured_at_context_build", algorithm_version=algorithm_version, builder_version=builder_version,
            prompt_version=prompt_version, cutoff=cutoff, fragments=frozen,
            dependencies={"nodes": [nodes[key] for key in sorted(nodes)], "edges": edges}, record=joined,
            rendering={"renderer": builder_version, "parent_capture_id": parent_capture_id,
                       "context": {"sha256": digest(canonical([fragment.text for fragment in fragments])),
                                   "bytes": sum(len(fragment.text.encode("utf-8")) for fragment in fragments)},
                       "request": {"sha256": digest(request), "bytes": len(request.encode("utf-8")),
                                   "payload_state": "missing"}, "kept_fragments": len(frozen)},
        )
        insert(connection, capture, recorded_at=recorded_at)
    return CapturedContext(request=request, capture_id=capture.id)
