"""What a model was shown: the packet manifest and its read-back (evidence packets §7.3, step EP2; the audit's P1).

A model call that informs a decision gets one ``packet`` decision record (``learnloop.provenance``), a child of the
record that holds the call's answer (a ``model_answer``, or a workflow follow-up's ``followup_gate``). Its **core**
says what the router layer saw, and no more:

* **operations**: each operation the router started for the call (a call into the provider: the provider may make
  any number of physical requests for it, repair its JSON internally, retry, or reject the input before sending; the
  router sees none of that). The state is ``not_attempted`` (refused before any operation started: the reachability
  probe, a route not ready; with the reason), ``attempted`` (with the last operation's outcome: ``answered``,
  ``rejected`` by the contract, ``failed``, or ``pending`` when the decision took its answers while it was still out)
  or ``unknown``. Each operation keeps its ordinal (0, or a contract correction's), what it corrected, its outcome and
  the sha256 and size of the prompt the router **prepared** for it; ``produced_by`` names the operation whose answer
  was kept. Whether the provider repaired or retried inside an operation is not observed (``provider_repair``);
* **inventory**: per section of what the model read, rows offered to the builder, kept, removed by the builder (with
  its own removal events, rows removed apart from excerpts stripped, a section removed whole still listed with kept
  0) and, where a source query stopped at its row limit, a flag (its unreturned rows were never counted); each kept
  row's id (a topic's mapping key where the row is keyed by it) and the first 16 hex of its content's sha256; the
  text blocks of the prepared state; or ``unavailable`` with the reason;
* the prepared request's and the kept response's hashes and sizes; the builder's and the prompt's versions; the
  cutoff it was built under.

The core is kept in the record's ``versions_json``, which retention never touches (migration 254 lets retention
replace only ``facts_json`` and ``alternatives_json``); ``facts_json`` carries a short summary. So under today's
retention (``router.payload_retention_days``; the owner's Q7 is open) only payload bytes go: the manifest stays.

Everything heavy (hashing, inventories) is computed after the decision has taken its answers and before the block's
write opens (:func:`call_inputs`, called where the decision's record is assembled, each call guarded whole); inside the
write the packet record is built from those inputs, validated and serialized. A packet's id is derived from its
parent's (``<answer id>:packet``; ``<gate id>:packet:<call>`` under a workflow's gate record), so it draws nothing from
the decision records' id stream and every other record keeps its id and order.

:func:`as_recorded` reads a decision's manifests back. The request is the operation's **prepared** prompt, never
claimed as the bytes that went over the wire: ``prepared`` (the stored bytes are the prepared prompt of the operation
whose answer was kept, or of the last operation when none answered), ``pruned``, ``missing`` (with the reason),
``not_sent`` (only for ``not_attempted``) or ``unknown``. The response: ``stored``, ``pruned``, ``missing`` or
``no_answer``. **No payload store is added**: the bytes stay in ``router_decision_payloads``; the diagnosis family's
frozen capture (``diagnosis_input_captures``) is that family's manifest (D8) and is read through
``input_captures.packet_detail``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

from learnloop import provenance
from learnloop.provenance import DecisionRecord

KIND = "packet"
MANIFEST_VERSION = "packet_manifest/3"

#: Read-back states of a payload.
STORED = "stored"
PREPARED = "prepared"
PRUNED = "pruned"
MISSING = "missing"
NOT_SENT = "not_sent"
UNKNOWN = "unknown"
NO_ANSWER = "no_answer"
STATES = (STORED, PREPARED, PRUNED, MISSING, NOT_SENT, UNKNOWN, NO_ANSWER)

#: What the router layer knows of a call.
NOT_ATTEMPTED = "not_attempted"
ATTEMPTED = "attempted"
OPERATION_STATES = (NOT_ATTEMPTED, ATTEMPTED, UNKNOWN)
#: Said of every operation: the router never sees the provider's own requests.
CAVEAT = "provider_may_repair_or_retry_internally"
NOT_OBSERVED = "not_observed"

ROUTER_PAYLOADS = "router_decision_payloads"
ROUTER_DECISIONS = "router_decisions"
CAPTURES = "diagnosis_input_captures"

#: The keys that name a shown row, in the order a row's id is taken from.
_ROW_IDS = ("evidence_id", "attempt_id", "hypothesis_id", "id", "learning_object_id", "ref")
#: The placeholder retention leaves in a pruned record's facts (``migrations/254``).
_PRUNED_FACTS = {"payload_pruned": True}
#: The Decider card's sections whose entries are keyed by topic (``{lo: [rows]}``): one section, every topic's rows.
_KEYED_LISTS = ("confidence_7d",)


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def payload_hash(content_json: Any, content_text: Any) -> str:
    """A stored router payload's ``content_hash`` (``router.plan_log``; the card's hash in ``router.card`` is the same
    function): the sha256 of ``{"json", "text"}``."""

    return sha256(canonical({"json": content_json, "text": content_text}))


def prepared_text(payload: Mapping[str, Any]) -> str:
    """The bytes a router payload stands for: its text, else its JSON body, canonical."""

    text = payload.get("text")
    return text if isinstance(text, str) else canonical(payload.get("json"))


def _digest(text: str) -> dict[str, Any]:
    return {"bytes": len(text.encode("utf-8")), "sha256": sha256(text)}


def _row_id(row: Any) -> str | None:
    if isinstance(row, Mapping):
        for key in _ROW_IDS:
            if row.get(key) not in (None, ""):
                return provenance.ref(row[key])
    return None


def _kept_rows(rows: Sequence[tuple[str | None, Any]]) -> list[dict[str, Any]]:
    return [{"id": provenance.ref(key) if key is not None else _row_id(row), "sha256": sha256(canonical(row))[:16]}
            for key, row in rows]


def _name(path: str) -> str:
    return provenance.ref(path) or "section"


# -- inventories ------------------------------------------------------------------------------------------------


def card_sections(card: Mapping[str, Any]) -> dict[str, list[tuple[str | None, Any]]]:
    """The Decider card's rows by section, each as ``(key, row)``: every top-level list (no key: the row names
    itself); the learning objects, keyed by their topic id (their rows carry none); each list under
    ``evidence_sections`` and each list one level inside a section that is a mapping (the Reader's); every topic's
    rows of a topic-keyed list (``confidence_7d``) as one section."""

    out: dict[str, list[tuple[str | None, Any]]] = {}
    for key, value in card.items():
        if isinstance(value, list):
            out[str(key)] = [(None, row) for row in value]
        elif key == "learning_objects" and isinstance(value, Mapping):
            out["learning_objects"] = [(str(name), value[name]) for name in sorted(value)]
        elif key in _KEYED_LISTS and isinstance(value, Mapping):
            out[str(key)] = [(None, row) for name in sorted(value) for row in (value[name] or ())]
        elif key == "evidence_sections" and isinstance(value, Mapping):
            for name, entries in value.items():
                if isinstance(entries, list):
                    out[f"evidence_sections.{name}"] = [(None, row) for row in entries]
                elif isinstance(entries, Mapping):
                    for inner, rows in entries.items():
                        if isinstance(rows, list):
                            out[f"evidence_sections.{name}.{inner}"] = [(None, row) for row in rows]
    return out


def card_inventory(offered: Mapping[str, int], kept: Mapping[str, Any], *,
                   events: Mapping[str, Any]) -> dict[str, Any]:
    """The Decider card builder's account (``router.card.build_card``): per section the rows offered to the builder
    (``offered``: :func:`card_sections` counts of its inputs before trimming), kept (``kept``: the card), removed
    (their difference) and whether the section was removed whole; the builder's own removal events by rule, with the
    excerpts it stripped (rows kept, their stem and answer cut) apart from rows removed. Counts only: computed while
    the card is built, before the models are asked, so it hashes nothing."""

    before = {str(path): int(count) for path, count in offered.items()}
    after = {path: len(rows) for path, rows in card_sections(kept).items()}
    sections = {}
    for path in sorted(set(before) | set(after)):
        offered_n = before.get(path, after.get(path, 0))
        kept_n = after.get(path, 0)
        sections[path] = {"offered": offered_n, "kept": kept_n, "rows_removed": max(offered_n - kept_n, 0),
                          "section_removed": path in before and path not in after and offered_n > 0}
    numbers = {str(key): int(value) for key, value in events.items()
               if isinstance(value, (int, float)) and not isinstance(value, bool)}
    return {"sections": sections, "events": numbers,
            "excerpts_stripped": {"recent_work": numbers.get("dropped_excerpts", 0)}}


def text_blocks(text: str) -> dict[str, int]:
    """The prepared state's text blocks: each ``# heading``'s non-empty lines, in order (a repeated heading is
    numbered)."""

    blocks: dict[str, int] = {}
    current = "head"
    blocks[current] = 0
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip() or "untitled"
            current = title if title not in blocks else f"{title} ({sum(1 for k in blocks if k.startswith(title))})"
            blocks[current] = 0
        elif line.strip():
            blocks[current] += 1
    return {provenance.ref(key) or "block": value for key, value in blocks.items() if key != "head" or value}


def _state_of(payload: Mapping[str, Any] | None) -> str | None:
    """The state text a request carried: the prompt itself, or the longest string in a JSON body (the Decider's body
    carries the state among its fields)."""

    if not isinstance(payload, Mapping):
        return None
    if isinstance(payload.get("text"), str):
        return payload["text"]
    found: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, Mapping):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)

    walk(payload.get("json"))
    return max(found, key=len) if found else None


def policy_card_inputs(state: Mapping[str, Any], *, card: Any) -> dict[str, Any]:
    """The action model's card on the objective block path (``daily_plan.objective_card.decision_card``'s frozen
    state): each history section's rows, the byte limit's cuts (``left_out``, oldest first within a section) and the
    sections whose source query reached its row limit."""

    history = state.get("history") or {}
    left_out = {str(name): int((record or {}).get("entries") or 0)
                for name, record in (state.get("left_out") or {}).items()}
    limited = {str(name) for name in state.get("row_limits_reached") or ()}
    sections: dict[str, Any] = {}
    kept: dict[str, Any] = {}
    for name in sorted({str(key) for key in history} | set(left_out) | limited):
        rows = list(history.get(name) or ())
        cut = left_out.get(name, 0)
        sections[_name(f"history.{name}")] = {
            "offered": len(rows) + cut, "kept": len(rows), "rows_removed": cut, "section_removed": cut > 0 and not rows,
            "rule": "oldest_first_within_section" if cut else None, "source_limit_reached": name in limited}
        kept[_name(f"history.{name}")] = _kept_rows([(None, row) for row in rows])
    return {"builder": provenance.ref(card), "sections": sections, "kept": kept, "state": _digest(canonical(state))}


def call_inputs(name: str, result: Any, *, card: Mapping[str, Any] | None, llm_card: Mapping[str, Any] | None = None,
                extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """What one routed model call's packet records, computed after the decision took its answers and before the block's
    write: its operations, its inventory and its payloads' hashes. ``card``: the Decider card's stored payload (its
    JSON, text and the builder's inventory), which every text state on the router's routes carries; ``llm_card``: the
    action model's own card on the objective block path (:func:`policy_card_inputs`), which replaces the card there;
    ``extra``: the counts a builder reports for what it added to the state (the learner's statements and the miss
    causes on a follow-up's request). It may raise: its caller guards each call whole."""

    request, response = getattr(result, "request_payload", None), getattr(result, "response_payload", None)
    inputs: dict[str, Any] = {"call": name, "operations": operations(result)}
    if isinstance(request, Mapping):
        inputs["request"] = {"kind": f"{name}_request", "content_hash": payload_hash(request.get("json"),
                                                                                     request.get("text")),
                             **_digest(prepared_text(request))}
        inputs["prompt"] = provenance.ref(request.get("format_version"))
    if isinstance(response, Mapping):
        inputs["response"] = {"kind": f"{name}_response", "content_hash": payload_hash(response.get("json"),
                                                                                       response.get("text")),
                              **_digest(prepared_text(response))}
    if name == "llm" and llm_card is not None:
        inputs["inventory"] = {"source": "objective_card", "builder": llm_card.get("builder"),
                               "sections": dict(llm_card.get("sections") or {}), "kept": dict(llm_card.get("kept") or {}),
                               "renderings": {"state": dict(llm_card.get("state") or {})}}
    elif card is not None and isinstance(card.get("json"), Mapping):
        built = card.get("inventory") if isinstance(card.get("inventory"), Mapping) else None
        rows = card_sections(card["json"])
        sections = dict((built or {}).get("sections") or {
            path: {"offered": len(entries), "kept": len(entries), "rows_removed": None, "section_removed": False}
            for path, entries in rows.items()})
        inventory: dict[str, Any] = {
            "source": "learner_state_card", "builder": provenance.ref(card.get("card_version")),
            "card_hash": provenance.ref(card.get("card_hash")),
            "sections": {_name(path): value for path, value in sections.items()},
            "kept": {_name(path): _kept_rows(entries) for path, entries in rows.items()},
            "events": dict((built or {}).get("events") or {}),
            "excerpts_stripped": dict((built or {}).get("excerpts_stripped") or {}),
            "renderings": {"card_json": _digest(canonical(card["json"])),
                           "card_text": _digest(str(card.get("text") or ""))},
            # A card whose builder did not keep its counts (built before this step): its kept rows only.
            **({} if built else {"removal_counts": "unavailable_not_kept_by_builder"}),
        }
        state = _state_of(request)
        if state is not None:
            inventory["state_blocks"] = text_blocks(state)
        if extra:
            inventory["added"] = {_name(key): dict(value) for key, value in extra.items()}
        inputs["inventory"] = inventory
    else:
        reason = (card or {}).get("error") or "no learner state card was built for this decision"
        inputs["inventory"] = {"unavailable": provenance.ref(str(reason)) or "card_missing"}
    return inputs


def operations(result: Any) -> dict[str, Any]:
    """What the router layer knows of a call, from its own operations (``ComponentResult.operations``): never what a
    provider sent. ``not_attempted`` only for a refusal before any operation started; ``unknown`` where nothing says
    either way (a call with no record of an operation and no refusal)."""

    entries = []
    for entry in list(getattr(result, "operations", None) or ()):
        prompt = entry.get("text") if isinstance(entry.get("text"), str) else canonical(entry.get("body"))
        entries.append({"ordinal": int(entry.get("ordinal") or 0),
                        "correcting": provenance.ref(entry.get("correcting")),
                        "outcome": provenance.ref(entry.get("outcome")), "refusal": provenance.ref(entry.get("refusal")),
                        "prepared": _digest(prompt)})
    outcomes = [entry["outcome"] for entry in entries]
    produced = next((index for index in range(len(entries) - 1, -1, -1) if outcomes[index] == "answered"), None)
    if produced is None and getattr(result, "response_payload", None) is not None:
        # A call that kept an answer its contract rejected (the correction failed): the latest rejected answer.
        produced = next((index for index in range(len(entries) - 1, -1, -1) if outcomes[index] == "rejected"), None)
    refused = getattr(result, "refused", None)
    if entries:
        state, reason, outcome = ATTEMPTED, None, outcomes[-1]
    elif refused:
        state, reason, outcome = NOT_ATTEMPTED, provenance.ref(refused), None
    else:
        state, reason, outcome = UNKNOWN, None, None
    return {"state": state, "reason": reason, "outcome": outcome, "operations": entries, "produced_by": produced,
            "caveat": CAVEAT, "provider_repair": NOT_OBSERVED}


# -- the record -------------------------------------------------------------------------------------------------


def packet_id(parent_id: str, call: str | None = None) -> str:
    """A packet's id, derived from its parent record's: ``<answer id>:packet`` under a model answer (one call each),
    ``<gate id>:packet:<call>`` under a record that holds both calls. No draw from the decision records' id stream."""

    return f"{parent_id}:packet" if call is None else f"{parent_id}:packet:{call}"


def router_packet(parent: DecisionRecord, router: Mapping[str, Any], *, cutoff: Mapping[str, Any],
                  call: str | None = None) -> DecisionRecord | None:
    """The ``packet`` record of one routed model call under its written parent (``parent.id`` set), from the call's
    inputs the decision's record carries (``packet_inputs``, :func:`call_inputs`). The call is the parent's
    ``component`` (a model answer) or ``call`` (a gate record, which holds both). None for a component that is not a
    model call or a record carrying no inputs for it."""

    name = call if call is not None else (parent.facts or {}).get("component")
    inputs = ((router.get("packet_inputs") or {}).get(name)) if name in ("decider", "llm") else None
    if not isinstance(inputs, Mapping) or not parent.id:
        return None
    known = dict(inputs.get("operations") or {})
    if call is None:
        # Under a model answer: whether the decision took the answer (an answer can come back after it did).
        known["answer_taken"] = parent.status == "chosen"
    core = {"call": name, "operations": known, "inventory": dict(inputs.get("inventory") or {}),
            "request": inputs.get("request"), "response": inputs.get("response"),
            "prompt": inputs.get("prompt"), "cutoff": dict(cutoff)}
    return DecisionRecord(
        kind=KIND, status=parent.status, subject_kind=parent.subject_kind, subject_id=parent.subject_id,
        decided_by="router_decider" if name == "decider" else "router_llm", rule=MANIFEST_VERSION,
        facts={"call": name, "operations": known.get("state"), "core": "versions"},
        versions={"manifest": MANIFEST_VERSION, "core": core},
        detail_table=parent.detail_table, detail_id=parent.detail_id, parent_id=parent.id,
        trace_id=parent.trace_id, created_at=parent.created_at, id=packet_id(parent.id, call))


@lru_cache(maxsize=1)
def _router_cutoff() -> tuple[tuple[str, str], ...]:
    from learnloop.db.evidence_cutoff import Cutoff

    current = Cutoff.current()
    return (("preset", current.preset), ("sha256", sha256(current.to_json())))


def router_cutoff() -> dict[str, Any]:
    """The cutoff the router's two models read under: the learner's evidence as it stands at the decision (spec §5.2,
    ``Cutoff.current()`` at the decision's commit version), named by its preset and its serialization's hash (the
    same for every decision, so computed once)."""

    return dict(_router_cutoff())


def _write_packet(connection: Any, parent: DecisionRecord, router: Mapping[str, Any], call: str | None) -> None:
    try:
        packet = router_packet(parent, router, cutoff=router_cutoff(), call=call)
    except Exception as exc:  # noqa: BLE001 - a manifest never changes the decision it describes
        provenance.LOG.warning("packet manifest not built (trace %s): %s", parent.trace_id, type(exc).__name__)
        return
    if packet is not None:
        provenance.write(connection, packet)


def _as_stored(connection: Any, record: DecisionRecord, record_id: str) -> DecisionRecord | None:
    """``record`` as ``provenance.write`` stored it: its id, and the trace and time the write completed it with. A
    record written with no trace of its own (no enclosing trace scope) got a fresh one from the records' stream; a
    packet built from the record as passed would draw another, shifting every later record's id, and carry a trace
    that is not its parent's. None when the row cannot be read back (it was not written)."""

    row = connection.execute("SELECT trace_id, created_at FROM decision_records WHERE id = ?", (record_id,)).fetchone()
    return None if row is None else replace(record, id=record_id, trace_id=row[0], created_at=row[1])


def write_with_packets(connection: Any, records: Iterable[DecisionRecord], router: Mapping[str, Any] | None) -> None:
    """Write ``records`` in order (each with the id it was given or the next of the stream, as before) and, after each
    routed model answer, its packet, built from the answer as stored (its trace and time). A packet that cannot be
    built or written is logged and dropped: it never changes a record or the learner's action."""

    for record in records:
        written = provenance.write(connection, record)
        if written is None or record.kind != "model_answer" or not router or not router.get("packet_inputs"):
            continue
        try:
            stored = _as_stored(connection, record, written)
        except Exception as exc:  # noqa: BLE001 - a manifest never changes the decision it describes
            provenance.LOG.warning("packet parent not read back (trace %s): %s", record.trace_id, type(exc).__name__)
            continue
        if stored is not None:
            _write_packet(connection, stored, router, None)


def write_under(connection: Any, parent: DecisionRecord, parent_id: str | None,
                router: Mapping[str, Any] | None) -> None:
    """Each routed call's packet under a written record that holds the decision's calls together (a workflow
    follow-up's ``followup_gate``, which writes no model answers), after it, built from the record as stored (its
    trace and time); logged and dropped on failure."""

    if not parent_id or not router or not router.get("packet_inputs"):
        return
    try:
        stored = _as_stored(connection, parent, parent_id)
    except Exception as exc:  # noqa: BLE001 - a manifest never changes the decision it describes
        provenance.LOG.warning("packet parent not read back (trace %s): %s", parent.trace_id, type(exc).__name__)
        return
    if stored is None:
        return
    for call in ("decider", "llm"):
        if (router.get("packet_inputs") or {}).get(call):
            _write_packet(connection, stored, router, call)


# -- reading it back --------------------------------------------------------------------------------------------


def _decode(raw: Any, default: Any) -> Any:
    try:
        return json.loads(raw) if raw else default
    except (TypeError, ValueError):
        return default


def _records(connection: Any, decision_id: str) -> list[dict[str, Any]]:
    """The packet records of ``decision_id``: a packet record itself, the children of a record (a ``model_answer`` or a
    gate record), the grandchildren of a ``plan_block`` or ``plan_interrupt``, or every packet hanging from a router
    decision row."""

    rows = connection.execute(
        """SELECT * FROM decision_records WHERE kind = ? AND (
                 id = ? OR parent_id = ? OR (detail_table = ? AND detail_id = ?)
                 OR parent_id IN (SELECT id FROM decision_records WHERE parent_id = ?))
            ORDER BY created_at, id""",
        (KIND, decision_id, decision_id, ROUTER_DECISIONS, decision_id, decision_id)).fetchall()
    names = [column[0] for column in connection.execute("SELECT * FROM decision_records LIMIT 0").description]
    return [dict(zip(names, row, strict=True)) for row in rows]


def _older_than(created_at: Any, retention_days: int | None, now: datetime | None) -> bool:
    if not retention_days or not created_at:
        return False
    try:
        created = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
    except ValueError:
        return False
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return created < (now or datetime.now(timezone.utc)) - timedelta(days=int(retention_days))


def _stored(connection: Any, decision: str | None, kind: str) -> tuple[Any, ...] | None:
    if not decision:
        return None
    return connection.execute(
        f"SELECT content_hash, content_json, content_text FROM {ROUTER_PAYLOADS} "
        "WHERE decision_id = ? AND kind = ? ORDER BY created_at, id LIMIT 1", (decision, kind)).fetchone()


def _bytes_state(connection: Any, decision: str | None, recorded: Mapping[str, Any], *, old: bool,
                 present: str) -> dict[str, Any]:
    """Whether the bytes a manifest names are still stored and are the ones it hashed (``present`` when they are)."""

    row = _stored(connection, decision, str(recorded.get("kind")))
    if row is None:
        return {"state": PRUNED} if old else {"state": MISSING, "reason": "not_stored" if decision else "no_decision_row"}
    # The bytes are checked, not only the stored hash column.
    actual = payload_hash(_decode(row[1], None) if row[1] is not None else None, row[2])
    if actual != recorded.get("content_hash") or row[0] != recorded.get("content_hash"):
        return {"state": MISSING, "reason": "hash_mismatch"}
    return {"state": present}


def _request_state(connection: Any, decision: str | None, core: Mapping[str, Any], *, old: bool) -> dict[str, Any]:
    known = core.get("operations") or {}
    request = core.get("request")
    prepared = (_bytes_state(connection, decision, request, old=old, present=PREPARED)
                if isinstance(request, Mapping) else None)
    if known.get("state") == NOT_ATTEMPTED:
        return {"state": NOT_SENT, "reason": known.get("reason"), "prepared": prepared}
    if known.get("state") != ATTEMPTED:
        return {"state": UNKNOWN, "prepared": prepared}
    entries = list(known.get("operations") or ())
    produced = known.get("produced_by")
    index = produced if isinstance(produced, int) and 0 <= produced < len(entries) else len(entries) - 1
    base = {"operation": index, "answered": produced is not None, "caveat": CAVEAT}
    if prepared is None:
        return {"state": MISSING, "reason": "not_recorded_at_decision", **base}
    if (entries[index].get("prepared") or {}).get("sha256") != request.get("sha256"):
        # The operation that matters was a correction, whose prepared prompt no store keeps; the stored request is the
        # first operation's.
        first = next((number for number, entry in enumerate(entries)
                      if (entry.get("prepared") or {}).get("sha256") == request.get("sha256")), None)
        return {"state": MISSING, "reason": "operation_prompt_not_retained", "retained_operation": first,
                "retained": prepared, **base}
    return {**prepared, **base}


def as_recorded(connection: Any, decision_id: str, *, retention_days: int | None = None,
                now: datetime | None = None) -> dict[str, Any]:
    """What a recorded decision was shown, with each payload's state (module docstring). ``decision_id``: a router
    decision row, a ``plan_block`` / ``plan_interrupt``, ``model_answer`` or gate record, a ``packet`` record, a
    diagnosis record (its captures through ``text_write_provenance``) or a capture id. ``retention_days``:
    ``router.payload_retention_days``, to tell a pruned payload from a missing one."""

    out: dict[str, Any] = {"decision": decision_id, "packets": [], "captures": []}
    for record in _records(connection, str(decision_id)):
        facts = _decode(record["facts_json"], {})
        versions = _decode(record["versions_json"], {})
        core = versions.get("core") or {}
        old = facts == _PRUNED_FACTS or _older_than(record["created_at"], retention_days, now)
        decision = record["detail_id"] if record["detail_table"] == ROUTER_DECISIONS else None
        known = core.get("operations") or {}
        response = core.get("response")
        answered = known.get("produced_by") is not None
        if isinstance(response, Mapping):
            response_state = _bytes_state(connection, decision, response, old=old, present=STORED)
        elif answered:
            response_state = {"state": MISSING, "reason": "no_response_recorded"}
        else:
            response_state = {"state": UNKNOWN if known.get("state") == UNKNOWN else NO_ANSWER}
        out["packets"].append({
            "record_id": record["id"], "parent_id": record["parent_id"], "status": record["status"],
            "decided_by": record["decided_by"], "created_at": record["created_at"],
            "summary": PRUNED if facts == _PRUNED_FACTS else STORED, "core": core, "manifest": versions.get("manifest"),
            "detail_table": record["detail_table"], "detail_id": record["detail_id"],
            "payloads": {"request": _request_state(connection, decision, core, old=old), "response": response_state}})
    for capture_id in _captures(connection, str(decision_id)):
        from learnloop.db.stores.input_captures import packet_detail

        out["captures"].append(packet_detail(connection, capture_id))
    return out


def _captures(connection: Any, decision_id: str) -> list[str]:
    """The diagnosis family's frozen captures of ``decision_id``: the id itself when it is one, else those the
    decision's text writes speak through (a diagnosis record's ``attempt_diagnoses`` row)."""

    tables = {str(row[0]) for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if CAPTURES not in tables:
        return []
    if connection.execute(f"SELECT 1 FROM {CAPTURES} WHERE id = ?", (decision_id,)).fetchone() is not None:
        return [decision_id]
    targets = {decision_id}
    row = connection.execute("SELECT detail_table, detail_id FROM decision_records WHERE id = ?",
                             (decision_id,)).fetchone()
    if row is not None and row[1]:
        targets.add(str(row[1]))
    if "text_write_provenance" not in tables:
        return []
    marks = ",".join("?" for _ in targets)
    found = connection.execute(
        f"SELECT capture_id FROM text_write_provenance WHERE record_id IN ({marks}) AND capture_id IS NOT NULL "
        "ORDER BY created_at, id", sorted(targets)).fetchall()
    return list(dict.fromkeys(str(value[0]) for value in found))


__all__ = [
    "ATTEMPTED", "CAPTURES", "CAVEAT", "KIND", "MANIFEST_VERSION", "MISSING", "NOT_ATTEMPTED", "NOT_OBSERVED",
    "NOT_SENT", "NO_ANSWER", "OPERATION_STATES", "PREPARED", "PRUNED", "ROUTER_DECISIONS", "ROUTER_PAYLOADS", "STATES",
    "STORED", "UNKNOWN", "as_recorded", "call_inputs", "canonical", "card_inventory", "card_sections", "operations",
    "packet_id", "payload_hash", "policy_card_inputs", "prepared_text", "router_cutoff", "router_packet", "sha256",
    "text_blocks", "write_under", "write_with_packets",
]
