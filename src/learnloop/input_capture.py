"""Render and freeze one request from fragments carrying their read identities.

Adapters supply the selected fragments and the final request renderer. The short
transaction ends before dispatch; only the returned request may be sent. File
names come from those same fragments, never a later content reload.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from contextlib import contextmanager
import json
from typing import Any, Callable, Mapping

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION, successors_from
from learnloop.db.stores.input_captures import Capture, canonical, dependency_graph, digest, insert
from learnloop.db.stores.write_provenance import WriteRecord, fold_topic_records, grading_marks


def enabled(vault: Any) -> bool:
    """The vault is at the capture tag or later. A vault with no readable tag is not (a caller with no vault, a
    reader handed a bare config): it keeps the predecessor's paths, which capture and release nothing new."""

    tag = getattr(getattr(getattr(vault, "config", None), "algorithms", None), "algorithm_version", None)
    return tag in successors_from(DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION)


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
    names: tuple[tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class NamedFragment(Fragment):
    record: WriteRecord = field(default_factory=WriteRecord)
    topic_id: str = ""
    name_role: str = "title"

    def __post_init__(self):
        if not self.topic_id or not self.name_role:
            raise ValueError("a shown name requires its topic and role")


@dataclass(frozen=True)
class CapturedFragment(Fragment):
    """A copied input whose closure must never be expanded against newer heads."""
    capture_id: str = ""
    selection: tuple[str, ...] | None = None


@dataclass(frozen=True)
class IdentityFragment(Fragment):
    """A newly published identity, not a request to read its prior text origins."""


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
        supplied = {}
        for fragment in fragments:
            for topic, _role, name in fragment.names:
                supplied.setdefault(("learning_object", topic), []).append({
                    "kind": "learning_object", "id": topic, "revision": digest(name),
                    "payload_hash": digest(name), "basis": "retained_fragment",
                })
            kind, source_id, revision = fragment.source_kind, fragment.source_id, fragment.source_revision
            if isinstance(fragment, NamedFragment):
                kind, source_id = "learning_object", fragment.topic_id
                revision = revision or digest(fragment.text)
            if kind and source_id:
                supplied.setdefault((kind, source_id), []).append({
                    "kind": kind, "id": source_id, "revision": revision,
                    "payload_hash": digest(fragment.text), "basis": "retained_fragment",
                })
        for fragment in fragments:
            names = {}
            for topic, _role, name in fragment.names:
                names.setdefault(topic, []).append(name)
            if isinstance(fragment, NamedFragment):
                names.setdefault(fragment.topic_id, []).append(fragment.text)
            if isinstance(fragment, CapturedFragment):
                from learnloop.db.stores.input_captures import resolve

                original = require(connection, fragment.capture_id)
                record = resolve(connection, original.id,
                                 list(fragment.selection) if fragment.selection is not None else None)
                graph = json.loads(original.dependencies_json)
            elif isinstance(fragment, IdentityFragment):
                record, graph = fragment.record, {"nodes": [], "edges": []}
            else:
                from learnloop.db.stores.input_captures import pinned_payloads

                record = fold_topic_records(connection, fragment.record, titles=names)
                record, graph = dependency_graph(connection, record)
                pinned = pinned_payloads(connection, record)
                graph["nodes"].extend(pinned)
                graph["edges"].extend({"from_fragment": fragment.id, "to": node["identity"], "kind": "pinned_payload"}
                                      for node in pinned)
            for node in graph["nodes"]:
                nodes[node["identity"]] = node
                if node.get("basis") == "pinned_payload" and node.get("payload_hash") is None:
                    record = record.join(WriteRecord.incomplete(
                        f"dependency_payload_unknown:{node['kind']}:{node['id']}:{node.get('span_id', '')}"))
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
            dependencies = [("practice_item", item) for item in sorted(record.inputs.items | record.inputs.solution_items)]
            dependencies += [("learning_object", topic) for topic in sorted(record.inputs.topics)]
            dependencies += [("question", question) for question in sorted(record.inputs.questions)]
            dependencies += [("source", str(source.get("source_id") or source.get("ref_id") or "unknown"))
                             for source in record.inputs.sources]
            inherited = {(node.get("kind"), node.get("id")) for node in graph["nodes"]
                         if node.get("revision") is not None}
            for kind, source_id in dependencies:
                if (kind, source_id) in inherited and (kind, source_id) not in supplied:
                    continue
                pinned = []
                if kind == "question":
                    pinned = [{"kind": kind, "id": source_id, "revision": contract,
                               "payload_hash": None, "basis": "recorded_claim"}
                              for contract in record.inputs.questions[source_id]]
                elif kind == "source":
                    pinned = [{"kind": kind, "id": source_id, "revision": source.get("revision_id"),
                               "payload_hash": source.get("span_hash") or source.get("quote_hash") or (
                                   digest(source["quote"]) if source.get("quote") else None),
                               "basis": "recorded_source_reference"}
                              for source in record.inputs.sources
                              if str(source.get("source_id") or source.get("ref_id") or "unknown") == source_id]
                identities = supplied.get((kind, source_id)) or pinned or [{
                    "kind": kind, "id": source_id, "revision": None, "payload_hash": None, "basis": "unknown",
                }]
                for node in identities:
                    key = digest(canonical(node))
                    nodes[key] = {"identity": key, **node}
                    refs.append(key)
                    edges.append({"from_fragment": fragment.id, "to": key, "kind": "reads"})
                    if node["revision"] is None:
                        record = record.join(WriteRecord.incomplete(f"dependency_revision_unknown:{kind}:{source_id}"))
                    if node["payload_hash"] is None:
                        record = record.join(WriteRecord.incomplete(f"dependency_payload_unknown:{kind}:{source_id}"))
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
            if isinstance(fragment, CapturedFragment):
                fragment_row["capture_id"] = fragment.capture_id
                fragment_row["selection"] = fragment.selection
            if isinstance(fragment, NamedFragment):
                fragment_row.update(topic_id=fragment.topic_id, name_role=fragment.name_role,
                                    shown_name=fragment.text, shown_name_sha256=digest(fragment.text))
            if fragment.names:
                fragment_row["names"] = [
                    {"topic_id": topic, "name_role": role, "shown_name": name, "shown_name_sha256": digest(name)}
                    for topic, role, name in fragment.names
                ]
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


@dataclass
class DispatchCapture:
    capture_id: str


@contextmanager
def capture_requests(repository, prepared, *, owner_guard, recorded_at):
    """Capture transport envelopes and every correction without reopening old inputs."""
    from learnloop.ai.execution import capture_model_inputs
    from learnloop.db.stores.input_captures import require

    dispatch = DispatchCapture(prepared.capture_id)

    def capture(*, purpose, prompt, schema, wrapper):
        with repository.connection() as connection:
            parent = require(connection, dispatch.capture_id)
        text = prompt if isinstance(prompt, str) else canonical(prompt)
        if wrapper and digest(text) == json.loads(parent.rendering_json)["request"]["sha256"]:
            return
        child = capture_context(
            repository, owner_kind=parent.owner_kind, owner_id=parent.owner_id, owner_revision=parent.owner_revision,
            purpose=parent.purpose, algorithm_version=parent.algorithm_version, builder_version="transport_capture_v1",
            prompt_version=parent.prompt_version,
            cutoff={"transport_purpose": purpose, "schema_sha256": digest(canonical(schema)),
                    "stage": "operation" if wrapper else "physical", "prompt_encoding": "text" if isinstance(prompt, str) else "canonical_json"},
            read=lambda connection: (CapturedFragment(id="request", text=text, capture_id=parent.id),),
            render=lambda values: values[0], owner_guard=lambda connection: owner_guard(),
            recorded_at=recorded_at, parent_capture_id=parent.id,
        )
        dispatch.capture_id = child.capture_id

    with capture_model_inputs(capture):
        yield dispatch
