"""Historical text writes, frozen once by the capture tag's activation (and by nothing else).

Before the tag a writer recorded, after its model call, what it believed it had read: an inline record that a
later rename or a later regrade of a history child can make wrong while it still says complete. The activation
gives every such row one immutable capture (``owner_kind = 'legacy_text_write'``), keeping the row verbatim, and
certifies it only from evidence bound to the field it proves. When in doubt the write stays incomplete:

* a model write (a diagnosis, a drafted topic, a gap reader's belief) is linked to exactly one retained root call of
  its own producer: the receipt's purpose and owner are the producer's, its owner is the one the write's own row
  names (the diagnosed attempt, the learner text the gap was read from), and the output field the writer took its
  text from holds that text. No call, two calls, or a call that kept no prompt leaves it incomplete. The prompt is
  read as that producer's structure, never searched as text: each generated topic must be shown in its title field
  under a title its own (certified) record wrote (an authored topic's shown title is bound to no retained revision,
  so a write naming one stays incomplete), and each claimed contract revision must be shown whole by its own
  answer's one rendered object: the question as presented (with the required method's exact instruction), the key
  and every rubric criterion's id, points and text; a field the object does not show establishes nothing. A list of
  titles names no topic, so it binds only a write that names one topic. A snapshot diagnosis read files no prompt
  keeps; a source or a tutor question is never proven by a payload;
* a grading row is written in the grading's own transaction: it is certified when its grade's own evidence rows pin
  exactly the contract it claims and its grader was shown no other answer (an id-only history receipt never proves which
  revision a history answer had). No grader prompt names a topic, so it proves no name and needs none;
* a deterministic copy is certified when every origin it names is and its text is an origin's own stored text;
  words found elsewhere in a producing call's output are bound to no field the copy was taken from;
* a learner's own words carry what they were written beside, which no retained payload shows: incomplete.

A row that fails any of these is frozen incomplete, labelled with each unproven part. No model is called and no
current row stands in for a historical one; release still applies today's protection to a certified text.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from learnloop.db.stores.input_captures import (
    REFERENCE_VERSION, Capture, canonical, digest, insert, legacy_for_write, resolve_references,
)
from learnloop.db.stores.write_provenance import WriteRecord, _decode

UNKNOWN_NAMES = "legacy_shown_names_unknown"
UNKNOWN_REVISIONS = "legacy_dependency_revision_unknown"
#: The instruction every structured prompt of these producers ends its header with (``ai.transport`` and the
#: diagnosis prompt); the producer's JSON follows it.
_BODY_MARK = "Markdown fences or explanatory prose.\n\n"
#: The gap pipeline's receipt owners before the tag: a live text's and a command's (``db.stores.learner_gaps``).
_GAP_OWNERS = frozenset({"learner_text_gap", "learner_text_gap_command"})


def _envelope(prompt: str, title: str) -> tuple[list[str], dict[str, Any]] | None:
    """The producer's header lines and JSON body, or None when the prompt is not that producer's structure."""

    head, mark, body = prompt.partition(_BODY_MARK)
    lines = head.splitlines()
    if not mark or not lines or lines[0] != title:
        return None
    try:
        payload = json.loads(body)
    except ValueError:
        return None
    return (lines, payload) if isinstance(payload, dict) else None


def _context(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    value = payload.get("context")
    return value if isinstance(value, Mapping) else {}


def _dicts(value: Any):
    if isinstance(value, Mapping):
        yield value
        for member in value.values():
            yield from _dicts(member)
    elif isinstance(value, list):
        for member in value:
            yield from _dicts(member)


def _one_title(record: WriteRecord, title: Any) -> dict[str, set[str]]:
    """A title field with no id beside it: it names the write's topic only when the write names exactly one."""

    if len(record.inputs.topics) != 1 or not isinstance(title, str):
        return {}
    (topic,) = record.inputs.topics
    return {topic: {title}}


def _one_question(record: WriteRecord, question: Any) -> dict[str, list[Mapping[str, Any]]]:
    """A question field with no attempt beside it: it is the question of the write's answer only when it read one.
    It shows the question alone (no key, no rubric), so it never establishes a contract revision on its own."""

    if len(record.inputs.answers) != 1 or not isinstance(question, str):
        return {}
    (attempt,) = record.inputs.answers
    return {attempt: [{"item_prompt": question}]}


# -- the three model producers' structures, as they were sent before the tag ------------------------------------


def _diagnosis_names(payload: Mapping[str, Any], record: WriteRecord) -> dict[str, set[str]]:
    # The neighbourhood block is where the diagnosis prompt names a topic, each entry by its id and title.
    names: dict[str, set[str]] = {}
    neighborhood = _context(payload).get("neighborhood")
    for entry in (neighborhood.get("learning_objects") if isinstance(neighborhood, Mapping) else None) or []:
        if isinstance(entry, Mapping) and isinstance(entry.get("learning_object_id"), str) \
                and isinstance(entry.get("title"), str):
            names.setdefault(entry["learning_object_id"], set()).add(entry["title"])
    return names


def _diagnosis_questions(payload: Mapping[str, Any], record: WriteRecord) -> dict[str, list[Mapping[str, Any]]]:
    # Every rendered attempt (the current one, each history row) is its own object, with its id beside its question;
    # the current one also shows the key and the rubric it was graded under.
    found: dict[str, list[Mapping[str, Any]]] = {}
    for entry in _dicts(_context(payload)):
        attempt, question = entry.get("attempt_id"), entry.get("item_prompt")
        if isinstance(attempt, str) and isinstance(question, str):
            found.setdefault(attempt, []).append(entry)
    return found


def _reader_names(payload: Mapping[str, Any], record: WriteRecord) -> dict[str, set[str]]:
    shown = _context(payload).get("learning_objects")
    return _one_title(record, shown[0]) if isinstance(shown, list) and len(shown) == 1 else {}


def _reader_questions(payload: Mapping[str, Any], record: WriteRecord) -> dict[str, list[Mapping[str, Any]]]:
    return _one_question(record, _context(payload).get("item_prompt"))


def _draft_names(payload: Mapping[str, Any], record: WriteRecord) -> dict[str, set[str]]:
    asking = _context(payload).get("asking_learning_objective")
    return _one_title(record, asking.get("title")) if isinstance(asking, Mapping) else {}


def _draft_questions(payload: Mapping[str, Any], record: WriteRecord) -> dict[str, list[Mapping[str, Any]]]:
    about = _context(payload).get("about")
    return _one_question(record, about.get("item_prompt")) if isinstance(about, Mapping) else {}


def _diagnosis_owners(connection: Any, record_id: str) -> tuple[set[str], list[str]]:
    owners, reasons = set(), []
    for attempt, mode in connection.execute(
        "SELECT attempt_id, history_mode FROM attempt_diagnoses WHERE id = ?", (record_id,),
    ):
        owners.add(str(attempt))
        if mode == "snapshot":
            reasons.append("legacy_snapshot_workspace_unretained")
    return owners, reasons


def _gap_owners(column: str) -> Callable[[Any, str], tuple[set[str], list[str]]]:
    def owners(connection: Any, record_id: str) -> tuple[set[str], list[str]]:
        # The gap pipeline owned its calls by the learner text it read (``LearnerText.subject_key``).
        return {f"{kind}:{source}" for kind, source in connection.execute(
            f"SELECT source_kind, source_id FROM learner_text_gaps WHERE {column}", (record_id,))}, []

    return owners


def _space_collapsed(value: str) -> str:
    return " ".join(value.split())[:500]  # the gap reader's ``_clean``


@dataclass(frozen=True)
class _Producer:
    #: The first line of its prompt, which names the structure the rest is read as.
    title: str
    purposes: frozenset[str]
    owner_kinds: frozenset[str]
    owners: Callable[[Any, str], tuple[set[str], list[str]]]
    #: The output field the writer took its text from, and what the writer did to it before storing it.
    output_field: str
    stored: Callable[[str], str]
    names: Callable[[Mapping[str, Any], WriteRecord], dict[str, set[str]]]
    questions: Callable[[Mapping[str, Any], WriteRecord], dict[str, list[Mapping[str, Any]]]]


_PRODUCERS: dict[tuple[str, str], _Producer] = {
    ("diagnosis", "diagnoser"): _Producer(
        "learnloop diagnosis proposal", frozenset({"diagnosis"}), frozenset({"attempt_diagnosis"}),
        _diagnosis_owners, "analysis_md", str, _diagnosis_names, _diagnosis_questions),
    ("candidate", "gap_reader"): _Producer(
        "learnloop learner gap reader", frozenset({"learner_gap_reading"}), _GAP_OWNERS,
        _gap_owners("target_kind = 'candidate' AND target_id = ?"), "belief_statement", _space_collapsed,
        _reader_names, _reader_questions),
    ("learning_object", "prerequisite_drafter"): _Producer(
        "learnloop missing prerequisite draft", frozenset({"learner_gap_prerequisite_draft"}), _GAP_OWNERS,
        _gap_owners("created_learning_object_id = ?"), "learning_object_title", lambda value: value.strip()[:200],
        _draft_names, _draft_questions),
}
#: The writes a model produced: their text is in a model call's output.
MODEL_WRITES = frozenset(_PRODUCERS)


@dataclass
class _Verdict:
    record: WriteRecord
    certified: bool
    evidence: dict[str, Any] = field(default_factory=dict)


def _output(text: Any) -> Any:
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


class _Certifier:
    def __init__(self, connection: Any, presented: Callable[[str, Any], str] | None = None) -> None:
        self.connection = connection
        #: The question as a contract presented it (``vault.required_method.presented_prompt``): the statement, then
        #: the required method's exact instruction. Without it no contract with a required method is established.
        self.presented = presented
        self.verdicts: dict[str, _Verdict] = {}
        self.open: set[str] = set()
        self._calls: dict[_Producer, list[tuple[str, str, str | None, Any]]] = {}

    # -- evidence lookups -------------------------------------------------------------------------------------

    def calls(self, producer: _Producer) -> list[tuple[str, str, str | None, Any]]:
        """The producer's completed root calls: ``(id, owner, prompt or None, parsed output)``."""

        if producer not in self._calls:
            purposes, kinds = sorted(producer.purposes), sorted(producer.owner_kinds)
            self._calls[producer] = [
                (str(call), str(owner), prompt, _output(output)) for call, owner, prompt, output in self.connection.execute(
                    "SELECT id, owner_id, input_text, output_text FROM model_call_receipts "
                    f"WHERE status = 'completed' AND parent_call_id IS NULL AND output_text IS NOT NULL "
                    f"AND purpose IN ({','.join('?' * len(purposes))}) "
                    f"AND owner_kind IN ({','.join('?' * len(kinds))}) ORDER BY started_at, id",
                    (*purposes, *kinds))]
        return self._calls[producer]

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

    def origin(self, kind: str, record_id: str) -> list[dict[str, Any]] | None:
        """The rows of an origin when every one is proven, else None."""

        rows = self.rows(kind, record_id)
        if not rows:
            return None
        for row in rows:
            if row["provenance_version"] == REFERENCE_VERSION:
                if not resolve_references(self.connection, row["capture_id"], row["capture_selection_json"]).complete:
                    return None
            elif not self.verdict(row).certified:
                return None
        return rows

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
        if record.inputs.sources:
            reasons.append("legacy_source_payload_unproven")
        for question in sorted(record.inputs.questions):
            # No producer's prompt binds a question event to its words: a tutor question is never proven.
            reasons.append(f"legacy_question_unproven:{question}")
        origins: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for kind, origin in record.derived_from:
            if (kind, origin) == (row["kind"], row["record_id"]):
                continue
            proven = self.origin(kind, origin)
            if proven is None:
                reasons.append(f"legacy_origin_unproven:{kind}:{origin}")
            else:
                origins[(kind, origin)] = proven
        key = (str(row["kind"]), str(row["writer"]))
        if row["kind"] == "grading":
            reasons.extend(self._grading(row, record, evidence))
        elif key in _PRODUCERS:
            reasons.extend(self._payload(_PRODUCERS[key], row, record, evidence))
        elif row["kind"] == "learner_text_gap":
            # The learner's words carry what they were written beside; no retained payload shows that.
            reasons.append("legacy_learner_text_context_unproven")
        else:
            reasons.extend(self._copy(row, record, origins, evidence))
        if reasons:
            return _Verdict(record.join(*(WriteRecord.incomplete(reason) for reason in
                                          (UNKNOWN_NAMES, UNKNOWN_REVISIONS, *reasons))), False, evidence)
        return _Verdict(record, True, evidence)

    def _grading(self, row: dict[str, Any], record: WriteRecord, evidence: dict[str, Any]) -> list[str]:
        attempt = str(row["record_id"])
        reasons = []
        if set(record.inputs.answers) - {attempt}:
            # The grader was shown other answers: which revision each had then is what no receipt keeps.
            reasons.append(f"{UNKNOWN_REVISIONS}:history:{attempt}")
        pinned = {str(value) for (value,) in self.connection.execute(
            "SELECT DISTINCT assessment_contract_version_id FROM grading_evidence WHERE attempt_id = ? "
            "AND assessment_contract_version_id IS NOT NULL", (attempt,))}
        contracts = record.inputs.answers.get(attempt) or (None,)
        for contract_id in contracts:
            item, _payload = self.contract(contract_id) if contract_id else (None, {})
            # The attempt's evidence must pin this contract and no other: with two (a regrade under another
            # revision), which grading this row records is not established by the pins.
            if contract_id is None or pinned != {contract_id} or item not in record.inputs.items:
                reasons.append(f"legacy_revision_unproven:{attempt}")
        evidence.update(proof="grading_transaction", pinned_contracts=sorted(pinned))
        return reasons

    def _copy(self, row: dict[str, Any], record: WriteRecord, origins: Mapping[tuple[str, str], list[dict[str, Any]]],
              evidence: dict[str, Any]) -> list[str]:
        if not record.derived_from:
            return ["legacy_copy_origin_unknown"]
        text = row["text_sha256"]
        bound = None
        # The copy's text is bound only to an origin's own stored text (its certified text field). Words found
        # anywhere in a producing call's output are not bound to the field this copy was taken from.
        for (kind, origin), rows in sorted(origins.items()):
            if text is not None and any(origin_row["text_sha256"] == text for origin_row in rows):
                bound = {"proof": "origin_text", "origin": [kind, origin]}
                break
        if bound is None:
            return ["legacy_copy_text_unbound"]
        evidence.update(bound)
        return []

    def _payload(self, producer: _Producer, row: dict[str, Any], record: WriteRecord,
                 evidence: dict[str, Any]) -> list[str]:
        owners, reasons = producer.owners(self.connection, str(row["record_id"]))
        text = str(row["text_sha256"] or "")
        calls = [(call, prompt) for call, owner, prompt, output in self.calls(producer)
                 if owner in owners and isinstance(output, Mapping)
                 and isinstance(output.get(producer.output_field), str)
                 and digest(producer.stored(output[producer.output_field])) == text]
        if not calls:
            return [*reasons, "legacy_payload_missing"]
        if len(calls) > 1:
            # Which call wrote it is not known, and their prompts are each other's alternatives.
            return [*reasons, "legacy_producing_call_ambiguous"]
        ((call, prompt),) = calls
        if prompt is None:
            return [*reasons, "legacy_payload_missing"]
        parsed = _envelope(prompt, producer.title)
        if parsed is None:
            return [*reasons, "legacy_payload_unparsed"]
        _lines, payload = parsed
        reasons.extend(self._proves(producer, payload, record))
        evidence.update(proof="retained_payload", receipt_ids=[call], payload_sha256=[digest(prompt)])
        return sorted(set(reasons))

    def _proves(self, producer: _Producer, payload: Mapping[str, Any], record: WriteRecord) -> list[str]:
        reasons = []
        names = producer.names(payload, record)
        for topic in sorted(record.inputs.topics):
            written = self.rows("learning_object", topic)
            if not written:
                # An authored topic: which of its titles was shown is in no retained record (vault text keeps no
                # history), so a title field cannot be bound to a revision of it.
                reasons.append(f"legacy_shown_name_unproven:{topic}")
                continue
            certified = {origin["text_sha256"] for origin in written if origin["text_sha256"]
                         and (origin["provenance_version"] == REFERENCE_VERSION or self.verdict(origin).certified)}
            if not names.get(topic) or not {digest(title) for title in names[topic]} <= certified:
                reasons.append(f"legacy_shown_name_unproven:{topic}")
        questions = producer.questions(payload, record)
        proven_items = set()
        for attempt, contracts in sorted(record.inputs.answers.items()):
            for contract_id in contracts:
                item, contract = self.contract(contract_id) if contract_id else (None, {})
                if not self._shows_revision(contract, questions.get(attempt, ())):
                    reasons.append(f"legacy_revision_unproven:{attempt}")
                    continue
                proven_items.add(item)
        for item in sorted(record.inputs.items | record.inputs.solution_items):
            if item not in proven_items:
                reasons.append(f"legacy_item_revision_unproven:{item}")
        return reasons

    def _shows_revision(self, contract: Mapping[str, Any], shown: Any) -> bool:
        """Whether the attempt's one rendered object shows exactly this revision: every contract-bearing field it
        retains, compared whole. The question as presented (the statement, then the required method's exact
        instruction), the key, and each rubric criterion's id, points and text; a revision with fatal errors is
        never established (no producer's prompt shows them). Two objects for one attempt, or a field the object
        does not show, establish nothing."""

        statement, key = contract.get("prompt"), contract.get("expected_answer")
        if not isinstance(statement, str) or not statement or not isinstance(key, str) or contract.get("fatal_errors"):
            return False
        method = contract.get("required_method")
        if method and self.presented is None:
            return False
        question = self.presented(statement, method) if method else statement
        criteria = [(criterion.get("id"), criterion.get("max_points"), criterion.get("description"))
                    for criterion in contract.get("criteria") or () if isinstance(criterion, Mapping)]
        if len(shown) != 1:
            return False
        (rendered,) = shown
        rubric = rendered.get("rubric")
        return (rendered.get("item_prompt") == question and rendered.get("reference_solution") == key
                and isinstance(rubric, list) and len(rubric) == len(criteria)
                and [(row.get("id"), row.get("points"), row.get("description")) if isinstance(row, Mapping) else None
                     for row in rubric] == criteria)


def _payload_state(connection: Any, verdict: _Verdict) -> dict[str, Any]:
    """The request a certified write was sent, from its one producing call's kept prompt (the manifest's ``exact``); else
    ``missing``: no historical request is rebuilt from today's content."""

    prompts = verdict.evidence.get("payload_sha256") or []
    if verdict.certified and len(prompts) == 1:
        (call,) = verdict.evidence["receipt_ids"]
        (text,) = connection.execute("SELECT input_text FROM model_call_receipts WHERE id = ?", (call,)).fetchone()
        return {"payload_state": "exact", "sha256": prompts[0], "bytes": len(text.encode("utf-8"))}
    return {"payload_state": "missing", "sha256": None, "bytes": None}


def _proven_dependencies(verdict: _Verdict, evidence: str) -> list[dict[str, Any]]:
    """For a certified write, one node per item and topic it read, whose revision is the certified row itself: a
    copy of it inherits those revisions as it inherits an at-tag capture's (``input_capture.capture_context``).
    An uncertified write names none, so every copy of it stays as unproven as it is."""

    if not verdict.certified:
        return []
    inputs = verdict.record.inputs
    nodes = []
    for kind, ids in (("practice_item", inputs.items | inputs.solution_items), ("learning_object", inputs.topics)):
        for dependency in sorted(ids):
            value = {"kind": kind, "id": dependency, "revision": evidence, "payload_hash": evidence,
                     "basis": "legacy_certified"}
            nodes.append({"identity": digest(canonical(value)), **value})
    return nodes


def reconstruct_legacy(connection: Any, *, algorithm_version: str, recorded_at: str,
                       presented: Callable[[str, Any], str] | None = None) -> int:
    """Activation only: freeze every historical text write once, certified or labelled (module doc), and record
    the attempts no context-bearing write names as an inventory. Returns the captures added; a second run adds none.
    Today's titles are never read: a name is proven only by the retained prompt that showed it. ``presented``
    renders a contract's question with its required method (the activation passes the vault's renderer)."""

    certifier = _Certifier(connection, presented)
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
        original = canonical(row)
        # One fragment holding the frozen verdict, so a copy of this text selects it as it selects any capture's
        # fragments (``input_captures.origin_selections``): an empty selection proves nothing.
        fragment = {"id": "legacy_record", "source_kind": "text_write_provenance", "source_id": row["id"],
                    "source_revision": None, "sha256": digest(original), "bytes": len(original.encode("utf-8")),
                    "dependencies": [node["identity"]], "record": verdict.record.as_json()}
        capture = Capture.build(
            owner_kind="legacy_text_write", owner_id=row["id"], owner_revision="recorded", purpose=row["kind"],
            basis="legacy_reconstructed", algorithm_version=algorithm_version, builder_version="legacy_decoder_v2",
            prompt_version="unknown", cutoff={"basis": "unknown"}, fragments=[fragment],
            dependencies={"nodes": [node, *_proven_dependencies(verdict, node["payload_hash"])], "edges": []},
            record=verdict.record,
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
