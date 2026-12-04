"""Immutable context evidence. SQL lives here; renderers never write their own ledger.

Payload hashes describe bytes that existed at capture time. They do not imply
that those bytes remain available in an optional model receipt.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Mapping

from learnloop.db.stores.provenance_records import (
    CaptureIntegrityError, WriteRecord, refuse_provenance_write_in_replay,
)
from learnloop.db.writer_fence import require_current

CAPTURE_VERSION = "diagnosis_input_capture_v1"
REFERENCE_VERSION = "write_provenance_capture_v1"
BASES = frozenset({"captured_at_context_build", "legacy_reconstructed", "no_context_recorded"})


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Capture:
    id: str
    owner_kind: str
    owner_id: str
    owner_revision: str
    purpose: str
    basis: str
    algorithm_version: str
    capture_version: str
    builder_version: str
    prompt_version: str
    cutoff_json: str
    fragments_json: str
    dependencies_json: str
    record_json: str
    rendering_json: str
    semantic_hash: str

    @classmethod
    def build(
        cls, *, owner_kind: str, owner_id: str, owner_revision: str, purpose: str, basis: str,
        algorithm_version: str, builder_version: str, prompt_version: str,
        cutoff: Mapping[str, Any], fragments: list[dict[str, Any]], dependencies: Mapping[str, Any],
        record: WriteRecord, rendering: Mapping[str, Any],
    ) -> Capture:
        if basis not in BASES:
            raise ValueError(f"unknown capture basis: {basis}")
        if not all((owner_kind, owner_id, owner_revision, purpose, algorithm_version, builder_version)):
            raise ValueError("capture owner and policy identities must be nonempty")
        # Dependency traversal order is not presentation order and cannot mint another retry identity.
        dependencies = dict(dependencies)
        for key in ("nodes", "edges"):
            members = {canonical(member): member for member in dependencies.get(key, [])}
            dependencies[key] = [members[value] for value in sorted(members)]
        values = dict(
            owner_kind=owner_kind, owner_id=owner_id, owner_revision=owner_revision, purpose=purpose, basis=basis,
            algorithm_version=algorithm_version, capture_version=CAPTURE_VERSION,
            builder_version=builder_version, prompt_version=prompt_version, cutoff_json=canonical(cutoff),
            fragments_json=canonical(fragments), dependencies_json=canonical(dependencies),
            record_json=canonical(record.as_json()), rendering_json=canonical(rendering),
        )
        semantic_hash = digest(canonical(values))
        identity = digest(canonical([CAPTURE_VERSION, owner_kind, owner_id, owner_revision, purpose, semantic_hash]))
        return cls(id=identity, semantic_hash=semantic_hash, **values)

    def validate(self) -> None:
        if self.capture_version != CAPTURE_VERSION:
            raise CaptureIntegrityError("unsupported capture version; live repair required")
        values = asdict(self)
        values.pop("id")
        values.pop("semantic_hash")
        identity = digest(canonical([
            self.capture_version, self.owner_kind, self.owner_id, self.owner_revision, self.purpose,
            self.semantic_hash,
        ]))
        if digest(canonical(values)) != self.semantic_hash or identity != self.id:
            raise CaptureIntegrityError("capture identity conflicts with its bytes; live repair required")

    @property
    def record(self) -> WriteRecord:
        return WriteRecord.from_json(json.loads(self.record_json))

    @property
    def capture_bytes(self) -> int:
        return len(canonical(asdict(self)).encode("utf-8"))


_COLUMNS = tuple(Capture.__dataclass_fields__)


def get(connection: Any, capture_id: str) -> Capture | None:
    row = connection.execute(
        f"SELECT {', '.join(_COLUMNS)} FROM diagnosis_input_captures WHERE id = ?", (capture_id,),
    ).fetchone()
    if row is None:
        return None
    capture = Capture(**dict(zip(_COLUMNS, row, strict=True)))
    capture.validate()
    return capture


def require(connection: Any, capture_id: str) -> Capture:
    capture = get(connection, capture_id)
    if capture is None:
        raise CaptureIntegrityError(f"missing mandatory capture {capture_id}; live repair required")
    return capture


def insert(connection: Any, capture: Capture, *, recorded_at: str) -> str:
    """Caller owns the transaction, including its job ownership check."""
    refuse_provenance_write_in_replay("a model input capture")
    require_current(connection)
    capture.validate()
    existing = get(connection, capture.id)
    if existing is not None:
        if existing != capture:
            raise CaptureIntegrityError("conflicting capture bytes; live repair required")
        return capture.id
    columns = (*_COLUMNS, "recorded_at")
    connection.execute(
        f"INSERT INTO diagnosis_input_captures ({', '.join(columns)}) "
        f"VALUES ({', '.join('?' for _ in columns)})",
        (*[getattr(capture, column) for column in _COLUMNS], recorded_at),
    )
    return capture.id


def resolve(connection: Any, capture_id: str, selection: list[str] | None = None) -> WriteRecord:
    """Resolve only frozen entries, never current content or grading heads."""
    capture = require(connection, capture_id)
    if selection is None:
        return capture.record
    fragments = {fragment["id"]: fragment for fragment in json.loads(capture.fragments_json)}
    if not selection:
        return WriteRecord.incomplete("capture_selection_empty")
    record = WriteRecord()
    for fragment_id in selection:
        if fragment_id not in fragments:
            raise CaptureIntegrityError("capture selection names an absent fragment; live repair required")
        record = record.join(WriteRecord.from_json(fragments[fragment_id].get("record")))
    return record


def resolve_references(connection: Any, capture_id: str | None, selection_json: str | None) -> WriteRecord:
    record = resolve(connection, capture_id) if capture_id else WriteRecord()
    try:
        selections = json.loads(selection_json or "[]")
    except (ValueError, TypeError) as error:
        raise CaptureIntegrityError("unreadable capture selection; live repair required") from error
    if not isinstance(selections, list) or (not capture_id and not selections):
        raise CaptureIntegrityError("missing mandatory capture reference; live repair required")
    for selection in selections:
        if not isinstance(selection, dict) or set(selection) != {"capture_id", "fragments"}:
            raise CaptureIntegrityError("invalid capture selection; live repair required")
        fragments = selection["fragments"]
        if not isinstance(fragments, list) or not all(isinstance(value, str) for value in fragments):
            raise CaptureIntegrityError("invalid fragment selection; live repair required")
        record = record.join(resolve(connection, selection["capture_id"], fragments))
    return record


def legacy_for_write(connection: Any, row_id: str) -> Capture | None:
    row = connection.execute(
        "SELECT id FROM diagnosis_input_captures WHERE owner_kind = 'legacy_text_write' AND owner_id = ?",
        (row_id,),
    ).fetchone()
    return require(connection, row[0]) if row else None


def origin_selections(connection: Any, kind: str, record_id: str) -> list[dict[str, Any]] | None:
    """Every frozen record one text speaks through, as selections of whole captures: an at-tag row's own capture
    and selections, a historical row's activation capture (its labelled uncertainty with it). None when the text
    has no row or a row has neither: a copy of it then has nothing frozen to carry.

    The one resolver every copy of a text uses (a deterministic copy, a same-text version): reading only explicit
    references would treat certified history as uncaptured, and reading the historical row itself would re-judge
    it against today's rows."""

    rows = connection.execute(
        "SELECT id, provenance_version, capture_id, capture_selection_json FROM text_write_provenance "
        "WHERE kind = ? AND record_id = ? ORDER BY created_at, id", (kind, record_id),
    ).fetchall()
    if not rows:
        return None

    def whole(capture_id: str) -> dict[str, Any]:
        frozen = require(connection, capture_id)
        return {"capture_id": capture_id,
                "fragments": [fragment["id"] for fragment in json.loads(frozen.fragments_json)]}

    selections: list[dict[str, Any]] = []
    for row_id, version, capture_id, selection_json in rows:
        if version == REFERENCE_VERSION:
            if capture_id:
                selections.append(whole(capture_id))
            selections.extend(json.loads(selection_json or "[]"))
            continue
        legacy = legacy_for_write(connection, row_id)
        if legacy is None:
            return None
        selections.append(whole(legacy.id))
    return selections


def validate_references(connection: Any) -> None:
    """Read-only rebuild/doctor guard: missing successor inputs require a live repair.

    Run before projection writes. This guard never reconstructs or appends a raw row.
    """
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'diagnosis_input_captures'"
    ).fetchone() is None:
        return
    for capture_id, selection in connection.execute(
        "SELECT capture_id, capture_selection_json FROM text_write_provenance WHERE provenance_version = ?",
        (REFERENCE_VERSION,),
    ):
        resolve_references(connection, capture_id, selection)


#: The producers the capture boundary accounts for: from the tag each one captures before it calls the model and
#: publishes its text with that capture. One of their rows without a capture (and with none the activation froze
#: for it) is a mandatory capture gone missing; another writer's inline row is an unaccounted producer's, held back.
MANDATORY_WRITERS = frozenset({
    ("diagnosis", "diagnoser"),
    ("grading", "blind_grader"),
    ("grading", "regrade"),
    ("learning_object", "prerequisite_drafter"),
    ("candidate", "gap_reader"),
})


def integrity_problems(connection: Any, *, at_tag: bool) -> list[str]:
    """What doctor reports and a rebuild warns of (read-only; nothing here reconstructs a capture): a capture
    reference that no longer resolves, and, at the tag, a mandatory producer's text recorded without its capture.
    Either needs a live repair (the text re-diagnosed or re-read), which records a new capture of its own."""

    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'diagnosis_input_captures'"
    ).fetchone() is None:
        return []
    problems = []
    for kind, record_id, capture_id, selection in connection.execute(
        "SELECT kind, record_id, capture_id, capture_selection_json FROM text_write_provenance "
        "WHERE provenance_version = ? ORDER BY created_at, id", (REFERENCE_VERSION,),
    ).fetchall():
        try:
            resolve_references(connection, capture_id, selection)
        except CaptureIntegrityError as error:
            problems.append(f"the {kind} text {record_id}: {error}")
    if at_tag:
        for row_id, kind, record_id, writer in connection.execute(
            "SELECT p.id, p.kind, p.record_id, p.writer FROM text_write_provenance AS p "
            "WHERE p.provenance_version != ? AND NOT EXISTS (SELECT 1 FROM diagnosis_input_captures AS c "
            "WHERE c.owner_kind = 'legacy_text_write' AND c.owner_id = p.id) ORDER BY p.created_at, p.id",
            (REFERENCE_VERSION,),
        ).fetchall():
            if (str(kind), str(writer)) in MANDATORY_WRITERS:
                problems.append(f"the {kind} text {record_id} ({writer}, record {row_id}) has no input capture; "
                                "live repair required")
    return problems


def payload_report(capture: Capture, payload: str | None) -> dict[str, Any]:
    """Compare retained receipt bytes; absent/mismatched payloads stay missing."""
    expected = json.loads(capture.rendering_json).get("request", {})
    exact = payload is not None and digest(payload) == expected.get("sha256") \
        and len(payload.encode("utf-8")) == expected.get("bytes")
    return {"capture_id": capture.id, "state": "exact" if exact else "missing",
            "sha256": expected.get("sha256"), "bytes": expected.get("bytes")}


def packet_detail(connection: Any, capture_id: str) -> dict[str, Any]:
    """What an evidence packet (EP2) reads for one model input: this capture is its detail row, with no second
    record of the same input. The packet's cutoff, counts and sizes are the capture's own; the request's bytes are
    ``exact`` only when a kept model-call receipt holds bytes with the captured hash and length, else ``missing``
    (a nested or withheld call keeps none). An exported snapshot entry is always ``missing``: the workspace it was
    read from is temporary, and its bytes are never rebuilt from today's content. Nothing is cut to a limit."""

    capture = require(connection, capture_id)
    request = json.loads(capture.rendering_json).get("request", {})
    payload = None
    if request.get("sha256") and isinstance(request.get("bytes"), int):
        for (text,) in connection.execute(
            "SELECT input_text FROM model_call_receipts WHERE input_text IS NOT NULL "
            "AND length(CAST(input_text AS BLOB)) = ? ORDER BY started_at, id", (request["bytes"],),
        ):
            if digest(text) == request["sha256"]:
                payload = text
                break
    fragments = json.loads(capture.fragments_json)
    record = capture.record
    return {
        "detail_table": "diagnosis_input_captures", "detail_id": capture.id, "basis": capture.basis,
        "purpose": capture.purpose, "cutoff": json.loads(capture.cutoff_json),
        "complete": record.complete, "missing": list(record.missing),
        "request": payload_report(capture, payload),
        "fragments": len(fragments), "fragment_bytes": sum(int(fragment.get("bytes") or 0) for fragment in fragments),
        "capture_bytes": capture.capture_bytes,
        "exports": [{"entry": fragment["id"], "sha256": fragment.get("sha256"), "bytes": fragment.get("bytes"),
                     "state": "missing"}
                    for fragment in fragments if fragment.get("source_kind") == "snapshot_entry"],
    }


def dependency_graph(connection: Any, original: WriteRecord) -> tuple[WriteRecord, dict[str, Any]]:
    """Expand legacy edges without replacing an unknown revision by today's head.

    Capture-backed origins contribute their frozen graph directly. A legacy
    receipt proves an edge, but never the child's grading revision. Traversal
    keeps cycle edges while visiting each immutable node identity only once.
    """
    from learnloop.db.stores.provenance_records import Inputs, _decode

    record = original
    pending = [("grading", key) for key in original.inputs.answers]
    pending += list(original.derived_from)
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    while pending:
        kind, source_id = pending.pop()
        cursor = connection.execute(
            "SELECT * FROM text_write_provenance WHERE kind = ? AND record_id = ? ORDER BY created_at, id",
            (kind, source_id),
        )
        columns = [column[0] for column in cursor.description]
        rows = [dict(zip(columns, row, strict=True)) for row in cursor]
        node = {"kind": kind, "id": source_id, "contracts": list(record.inputs.answers.get(source_id, (None,)))
                if kind == "grading" else None, "provenance_row_ids": [row["id"] for row in rows],
                "payload_hash": digest(canonical(rows)) if rows else None,
                "basis": "recorded_claim" if rows else "unknown"}
        key = digest(canonical(node))
        if key in visited:
            continue
        visited.add(key)
        nodes[key] = {"identity": key, **node}
        for row in rows:
            if row["provenance_version"] == REFERENCE_VERSION:
                part = resolve_references(connection, row["capture_id"], row["capture_selection_json"])
                record = record.join(part)
                capture_ids = ([row["capture_id"]] if row["capture_id"] else []) + [
                    selection["capture_id"] for selection in json.loads(row["capture_selection_json"] or "[]")]
                for capture_id in capture_ids:
                    edge = {"from_kind": kind, "from_id": source_id, "to_id": capture_id, "kind": "capture"}
                    edges[canonical(edge)] = edge
                    capture = require(connection, capture_id)
                    graph = json.loads(capture.dependencies_json)
                    for frozen_node in graph.get("nodes", []):
                        nodes[frozen_node.get("identity") or digest(canonical(frozen_node))] = frozen_node
                    for frozen_edge in graph.get("edges", []):
                        edges[canonical(frozen_edge)] = frozen_edge
            else:
                frozen = legacy_for_write(connection, row["id"])
                if frozen is not None:
                    # The activation froze this row: certified from its retained payload, or labelled with
                    # what stays unproven. Either way that verdict, never the row re-read against today.
                    part = frozen.record
                    record = record.join(part)
                    edge = {"from_kind": kind, "from_id": source_id, "to_id": frozen.id, "kind": "legacy_capture"}
                    edges[canonical(edge)] = edge
                else:
                    part = _decode(row)
                    record = record.join(part, WriteRecord.incomplete("legacy_dependency_revision_unknown"))
                for dependency in part.derived_from:
                    edge = {"from_kind": kind, "from_id": source_id, "to_kind": dependency[0],
                            "to_id": dependency[1], "kind": "derived_text"}
                    edges[canonical(edge)] = edge
                    pending.append(dependency)
                pending.extend(("grading", answer) for answer in part.inputs.answers)
        if kind != "grading":
            if not rows:
                record = record.join(WriteRecord.incomplete(f"dependency_missing:{kind}:{source_id}"))
            continue
        # Exact captures already describe their C4 edges, and a certified historical grading had none to describe.
        # Old id-only receipts must remain labelled unknown.
        if rows and all(row["provenance_version"] == REFERENCE_VERSION
                        or ((frozen := legacy_for_write(connection, row["id"])) is not None and frozen.record.complete)
                        for row in rows):
            continue
        receipts = connection.execute(
            "SELECT id, c4_history_attempt_ids_json FROM diagnostic_augmentation_receipts WHERE attempt_id = ? "
            "ORDER BY created_at, id", (source_id,),
        ).fetchall()
        for receipt_id, history_json in receipts:
            record = record.join(WriteRecord.incomplete("legacy_dependency_revision_unknown"))
            try:
                history = json.loads(history_json)
                if not isinstance(history, list) or not all(isinstance(value, str) for value in history):
                    raise ValueError("invalid C4 ids")
            except (ValueError, TypeError):
                record = record.join(WriteRecord.incomplete("legacy_dependency_receipt_unreadable"))
                continue
            for child in history:
                if child not in record.inputs.answers:
                    record = record.with_inputs(Inputs.of(answers={child: None}))
                edge = {"from_kind": kind, "from_id": source_id, "to_kind": "grading", "to_id": child,
                        "kind": "c4", "receipt_id": receipt_id, "revision": None}
                edges[canonical(edge)] = edge
                pending.append(("grading", child))
    return record, {"nodes": [nodes[key] for key in sorted(nodes)], "edges": [edges[key] for key in sorted(edges)]}


def pinned_payloads(connection: Any, record: WriteRecord) -> list[dict[str, Any]]:
    """Inventory retained immutable payloads using explicit pins, never a current head.

    A rendered item subset does not identify its assessment contract. Keep both
    identities so a request hash cannot stand in for the contract revision.
    """
    nodes = []

    def add(kind, source_id, revision, payload, table, row_id, column, **extra):
        node = {"kind": kind, "id": source_id, "revision": revision,
                "payload_hash": digest(payload) if payload is not None else None, "basis": "pinned_payload",
                "payload_ref": {"table": table, "id": row_id, "column": column}, **extra}
        nodes.append({"identity": digest(canonical(node)), **node})

    contracts = {revision for pins in (*record.inputs.answers.values(), *record.inputs.questions.values())
                 for revision in pins if revision is not None}
    for revision in sorted(contracts):
        row = connection.execute(
            "SELECT practice_item_id, contract_json FROM assessment_contract_versions WHERE id = ?", (revision,),
        ).fetchone()
        if row:
            add("practice_item", row[0], revision, row[1], "assessment_contract_versions", revision, "contract_json")
    for question, pins in sorted(record.inputs.questions.items()):
        row = connection.execute(
            "SELECT question_md, assessment_contract_version_id FROM question_events WHERE id = ?", (question,),
        ).fetchone()
        if row and row[1] in pins and row[1] is not None:
            add("question", question, row[1], row[0], "question_events", question, "question_md")
    for source in record.inputs.sources:
        extraction = source.get("extraction_id")
        spans = source.get("span_ids") or ()
        if not extraction or not spans:
            continue
        origin = connection.execute(
            "SELECT r.source_id, r.id FROM source_extraction_runs e JOIN source_revisions r ON r.id = e.revision_id "
            "WHERE e.id = ?", (extraction,),
        ).fetchone()
        if not origin or (source.get("revision_id") and source["revision_id"] != origin[1]):
            continue
        source_id = str(source.get("source_id") or source.get("ref_id") or "unknown")
        if origin[0] != source_id:
            continue
        for span in spans:
            row = connection.execute(
                "SELECT text FROM source_document_blocks WHERE extraction_id = ? AND span_id = ?", (extraction, span),
            ).fetchone()
            add("source", source_id, origin[1], row[0] if row else None,
                "source_document_blocks", [extraction, span], "text", extraction_id=extraction, span_id=span)
    return nodes
