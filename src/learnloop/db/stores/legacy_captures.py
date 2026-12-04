"""Historical text writes, frozen once by the capture tag's activation (and by nothing else).

Before the tag a writer recorded, after its model call, what it believed it had read: an inline record that a
later rename (F2) or a later regrade of a C4 child (F3) can make wrong while it still says complete. The activation
gives every such row one immutable capture (``owner_kind = 'legacy_text_write'``), keeping the row verbatim, and
certifies it only when what was actually sent proves it:

* a model write (a diagnosis, a drafted topic, a gap reader's belief) is linked to its call by its text: the call's
  output holds a string whose hash is the row's ``text_sha256``. Every linked call must have kept its prompt
  (``model_call_receipts.input_text``); that prompt must show each generated topic under the title the topic's own
  record certifies (by hash: today's title is evidence only when it is that title), and the statement of each
  contract revision the record claims (and the key, for an item whose solution it read);
* a grading row, written in the grading's own transaction with the contract pinned, needs no payload unless its
  answer's grader was shown history: an id-only C4 receipt never proves which revision a history answer had;
* any other row (a deterministic copy, a learner's own words) has no model input of its own: it is certified
  exactly when every origin it names is.

A row that fails any of these is frozen incomplete, labelled with each unproven part. No model is called and no
current row stands in for a historical one; release still applies today's protection to a certified text.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from learnloop.db.stores.input_captures import (
    REFERENCE_VERSION, Capture, canonical, digest, insert, legacy_for_write, resolve_references,
)
from learnloop.db.stores.write_provenance import WriteRecord, _decode

#: The writes a model produced: their text is in a model call's output.
MODEL_WRITES = frozenset({
    ("diagnosis", "diagnoser"),
    ("learning_object", "prerequisite_drafter"),
    ("candidate", "gap_reader"),
})
UNKNOWN_NAMES = "legacy_shown_names_unknown"
UNKNOWN_REVISIONS = "legacy_dependency_revision_unknown"
_QUOTED = re.compile(r"\"([^\"\n]+)\"|'([^'\n]+)'|`([^`\n]+)`")
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")


@dataclass
class _Verdict:
    record: WriteRecord
    certified: bool
    evidence: dict[str, Any] = field(default_factory=dict)


def _shown_segments(prompt: str) -> set[str]:
    """Hashes of the spans a prompt can show a name as: a line, what follows a label, a quoted span."""

    segments = set()
    for line in prompt.splitlines():
        stripped = _BULLET.sub("", line).strip()
        if not stripped:
            continue
        segments.add(stripped)
        for part in stripped.split(": "):
            if part.strip():
                segments.add(part.strip())
        for match in _QUOTED.finditer(line):
            segments.add(next(group for group in match.groups() if group))
    return {digest(segment) for segment in segments}


def _string_leaves(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for member in value.values():
            yield from _string_leaves(member)
    elif isinstance(value, list):
        for member in value:
            yield from _string_leaves(member)


class _Certifier:
    def __init__(self, connection: Any, titles: Mapping[str, str]) -> None:
        self.connection = connection
        self.titles = dict(titles)
        self.verdicts: dict[str, _Verdict] = {}
        self.open: set[str] = set()
        self._outputs: dict[str, list[tuple[str, str | None]]] | None = None
        self._segments: dict[str, set[str]] = {}

    # -- evidence lookups -------------------------------------------------------------------------------------

    def outputs(self) -> dict[str, list[tuple[str, str | None]]]:
        """Each output string's hash, to the calls whose output holds it (with the prompt each kept, or None)."""

        if self._outputs is None:
            index: dict[str, list[tuple[str, str | None]]] = {}
            for call_id, prompt, output in self.connection.execute(
                "SELECT id, input_text, output_text FROM model_call_receipts "
                "WHERE status = 'completed' AND output_text IS NOT NULL ORDER BY id"
            ):
                try:
                    leaves = set(_string_leaves(json.loads(output)))
                except (TypeError, ValueError):
                    leaves = set()
                leaves.add(output)
                for leaf in leaves:
                    index.setdefault(digest(leaf), []).append((str(call_id), prompt))
            self._outputs = index
        return self._outputs

    def segments(self, prompt: str) -> set[str]:
        key = digest(prompt)
        if key not in self._segments:
            self._segments[key] = _shown_segments(prompt)
        return self._segments[key]

    def rows(self, kind: str, record_id: str) -> list[dict[str, Any]]:
        cursor = self.connection.execute(
            "SELECT * FROM text_write_provenance WHERE kind = ? AND record_id = ? ORDER BY created_at, id",
            (kind, record_id),
        )
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row, strict=True)) for row in cursor]

    def c4_shown(self, attempt_id: str) -> bool:
        for (history,) in self.connection.execute(
            "SELECT c4_history_attempt_ids_json FROM diagnostic_augmentation_receipts WHERE attempt_id = ?",
            (attempt_id,),
        ):
            try:
                if json.loads(history):
                    return True
            except (TypeError, ValueError):
                return True
        return False

    def contract(self, contract_id: str) -> tuple[str | None, dict[str, Any]]:
        row = self.connection.execute(
            "SELECT practice_item_id, contract_json FROM assessment_contract_versions WHERE id = ?", (contract_id,),
        ).fetchone()
        if row is None:
            return None, {}
        try:
            payload = json.loads(row[1])
        except (TypeError, ValueError):
            payload = {}
        return str(row[0]), payload if isinstance(payload, dict) else {}

    # -- verdicts ---------------------------------------------------------------------------------------------

    def origin(self, kind: str, record_id: str) -> bool:
        rows = self.rows(kind, record_id)
        if not rows:
            return False
        for row in rows:
            if row["provenance_version"] == REFERENCE_VERSION:
                if not resolve_references(self.connection, row["capture_id"], row["capture_selection_json"]).complete:
                    return False
            elif not self.verdict(row).certified:
                return False
        return True

    def verdict(self, row: dict[str, Any]) -> _Verdict:
        row_id = str(row["id"])
        if row_id in self.verdicts:
            return self.verdicts[row_id]
        if row_id in self.open:
            # A cycle of origins proves nothing about where it started.
            return _Verdict(WriteRecord.incomplete("legacy_origin_cycle"), False)
        self.open.add(row_id)
        try:
            verdict = self._judge(row)
        finally:
            self.open.discard(row_id)
        self.verdicts[row_id] = verdict
        return verdict

    def _judge(self, row: dict[str, Any]) -> _Verdict:
        record = _decode(row)
        reasons: list[str] = []
        evidence: dict[str, Any] = {}
        if not record.complete:
            reasons.append("legacy_record_incomplete")
        for attempt in sorted(record.inputs.answers):
            if self.c4_shown(attempt):
                reasons.append(f"{UNKNOWN_REVISIONS}:c4:{attempt}")
        for kind, origin in record.derived_from:
            if (kind, origin) != (row["kind"], row["record_id"]) and not self.origin(kind, origin):
                reasons.append(f"legacy_origin_unproven:{kind}:{origin}")
        key = (str(row["kind"]), str(row["writer"]))
        if row["kind"] == "grading":
            for attempt, contracts in sorted(record.inputs.answers.items()):
                if not contracts or None in contracts:
                    reasons.append(f"legacy_revision_unproven:{attempt}")
            evidence = {"proof": "grading_transaction"}
        elif key in MODEL_WRITES:
            reasons.extend(self._payload(row, record, evidence))
        else:
            if not record.derived_from:
                reasons.append("legacy_copy_origin_unknown")
            evidence = {"proof": "origins"}
        if reasons:
            return _Verdict(record.join(*(WriteRecord.incomplete(reason) for reason in
                                          (UNKNOWN_NAMES, UNKNOWN_REVISIONS, *reasons))), False, evidence)
        return _Verdict(record, True, evidence)

    def _payload(self, row: dict[str, Any], record: WriteRecord, evidence: dict[str, Any]) -> list[str]:
        calls = self.outputs().get(str(row["text_sha256"] or ""), [])
        if not calls or any(prompt is None for _call, prompt in calls):
            # No call is known to have written this text, or one that may have did not keep what it was sent.
            return ["legacy_payload_missing"]
        reasons: list[str] = []
        for _call, prompt in calls:
            reasons.extend(self._proves(prompt, record))
        evidence.update(proof="retained_payload", receipt_ids=sorted({call for call, _prompt in calls}),
                        payload_sha256=sorted({digest(prompt) for _call, prompt in calls}))
        return sorted(set(reasons))

    def _proves(self, prompt: str, record: WriteRecord) -> list[str]:
        reasons = []
        for topic in sorted(record.inputs.topics):
            certified = [row["text_sha256"] for row in self.rows("learning_object", topic) if row["text_sha256"]]
            if not certified:
                continue  # an authored topic: its name is vault text, released by rule (a)
            name = certified[-1]
            current = self.titles.get(topic)
            shown = (current is not None and digest(current) == name and current in prompt) \
                or name in self.segments(prompt)
            if not shown:
                reasons.append(f"legacy_shown_name_unproven:{topic}")
        proven_items = set()
        for attempt, contracts in sorted(record.inputs.answers.items()):
            for contract_id in contracts:
                item, payload = self.contract(contract_id) if contract_id else (None, {})
                statement = payload.get("prompt")
                if not isinstance(statement, str) or not statement or statement not in prompt:
                    reasons.append(f"legacy_revision_unproven:{attempt}")
                    continue
                key = payload.get("expected_answer")
                if item in record.inputs.solution_items and isinstance(key, str) and key and key not in prompt:
                    reasons.append(f"legacy_revision_unproven:{attempt}")
                    continue
                proven_items.add(item)
        for item in sorted(record.inputs.items | record.inputs.solution_items):
            if item not in proven_items:
                reasons.append(f"legacy_item_revision_unproven:{item}")
        for question, contracts in sorted(record.inputs.questions.items()):
            row = self.connection.execute("SELECT question_md FROM question_events WHERE id = ?",
                                          (question,)).fetchone()
            if row is None or not row[0] or row[0] not in prompt or not contracts or None in contracts:
                reasons.append(f"legacy_question_unproven:{question}")
        if record.inputs.sources:
            reasons.append("legacy_source_payload_unproven")
        return reasons


def _payload_state(connection: Any, verdict: _Verdict) -> dict[str, Any]:
    """The request a certified write was sent, when exactly one retained prompt is its (EP2's ``exact``); else
    ``missing``: no historical request is rebuilt from today's content."""

    prompts = verdict.evidence.get("payload_sha256") or []
    if verdict.certified and len(prompts) == 1:
        (call,) = verdict.evidence["receipt_ids"][:1]
        (text,) = connection.execute("SELECT input_text FROM model_call_receipts WHERE id = ?", (call,)).fetchone()
        return {"payload_state": "exact", "sha256": prompts[0], "bytes": len(text.encode("utf-8"))}
    return {"payload_state": "missing", "sha256": None, "bytes": None}


def reconstruct_legacy(connection: Any, *, algorithm_version: str, recorded_at: str,
                       titles: Mapping[str, str] | None = None) -> int:
    """Activation only: freeze every historical text write once, certified or labelled (module doc), and record
    the attempts no context-bearing write names as an inventory. Returns the captures added; a second run adds none.

    ``titles``: the vault's topic titles now, used only where one is the very title a record certifies."""

    certifier = _Certifier(connection, titles or {})
    cursor = connection.execute("SELECT * FROM text_write_provenance ORDER BY created_at, id")
    columns = [column[0] for column in cursor.description]
    rows = [dict(zip(columns, row, strict=True)) for row in cursor]
    added = 0
    for row in rows:
        if row["provenance_version"] == REFERENCE_VERSION or legacy_for_write(connection, row["id"]):
            continue
        verdict = certifier.verdict(row)
        node = {"kind": "text_write_provenance", "id": row["id"],
                "identity": digest(canonical(["legacy_text_write", row["id"]])),
                "payload_hash": digest(canonical(row)), "original_evidence": row,
                "certification": {"certified": verdict.certified, **verdict.evidence},
                "shown_names": "proven" if verdict.certified else None,
                "transitive_revisions": "proven" if verdict.certified else None}
        capture = Capture.build(
            owner_kind="legacy_text_write", owner_id=row["id"], owner_revision="recorded", purpose=row["kind"],
            basis="legacy_reconstructed", algorithm_version=algorithm_version, builder_version="legacy_decoder_v2",
            prompt_version="unknown", cutoff={"basis": "unknown"}, fragments=[],
            dependencies={"nodes": [node], "edges": []}, record=verdict.record,
            rendering={"request": _payload_state(connection, verdict)},
        )
        insert(connection, capture, recorded_at=recorded_at)
        added += 1
    for (attempt_id,) in connection.execute(
        "SELECT id FROM practice_attempts AS a WHERE NOT EXISTS "
        "(SELECT 1 FROM text_write_provenance AS p WHERE (p.kind = 'grading' AND p.record_id = a.id) "
        "OR (p.kind = 'diagnosis' AND EXISTS (SELECT 1 FROM attempt_diagnoses AS d "
        "WHERE d.id = p.record_id AND d.attempt_id = a.id))) "
        "AND NOT EXISTS (SELECT 1 FROM diagnosis_input_captures AS c "
        "WHERE c.owner_kind = 'legacy_attempt' AND c.owner_id = a.id) ORDER BY id"
    ).fetchall():
        capture = Capture.build(
            owner_kind="legacy_attempt", owner_id=attempt_id, owner_revision="recorded", purpose="inventory",
            basis="no_context_recorded", algorithm_version=algorithm_version, builder_version="legacy_decoder_v2",
            prompt_version="unknown", cutoff={"basis": "unknown"}, fragments=[], dependencies={"nodes": [], "edges": []},
            record=WriteRecord.incomplete("no_context_recorded"),
            rendering={"request": {"payload_state": "missing", "sha256": None, "bytes": None}},
        )
        insert(connection, capture, recorded_at=recorded_at)
        added += 1
    return added
