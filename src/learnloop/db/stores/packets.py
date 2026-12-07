"""What a model was shown: the packet manifest and its read-back (evidence packets §7.3, step EP2; the audit's P1).

A model call that informs a decision gets one ``packet`` decision record (``learnloop.provenance``), a child of the
``model_answer`` it fed. Its **core** says:

* **dispatch**: what reached the transport, as the call itself recorded it (``router_runtime.ComponentResult``): the
  state (``prepared``: a request was built and never sent; ``refused``: the reachability probe or the daily guard
  stopped it before sending; ``dispatched``: sent, no answer; ``answered``; ``answered_late``: answered, but after
  the decision took its answers), the reason of a refusal, every attempt actually sent (its ordinal, what a
  correction corrected, the sha256 and size of the exact text sent, its outcome) and which attempt produced the
  retained response;
* **inventory**: per section of what the model read, rows offered to the builder, kept, removed by the builder (with
  its own removal events, rows removed apart from excerpts stripped, a section removed whole still listed with kept
  0) and, where a source query stopped at its row limit, a flag (its unreturned rows were never counted); each kept
  row's id and the first 16 hex of its content's sha256; the text blocks of the dispatched state; or
  ``unavailable`` with the reason;
* the prepared request's, the dispatched attempts' and the response's hashes and sizes; the builder's and the prompt's
  versions; the cutoff it was built under.

The core is kept in the record's ``versions_json``, which retention never touches (migration 254 lets retention
replace only ``facts_json`` and ``alternatives_json``); ``facts_json`` carries a short summary. So under today's
retention (``router.payload_retention_days``; the owner's Q7 is open) only payload bytes go: the manifest stays.

Everything heavy (hashing, inventories) is computed after the decision has taken its answers and before the block's
write opens (:func:`call_inputs`, called where the decision's record is assembled); the writer only attaches ids. A
packet's id is derived from its model answer's (``<answer id>:packet``), so it draws nothing from the decision records'
id stream and every other record keeps its id and order.

:func:`as_recorded` reads a decision's manifests back with each payload ``exact``, ``pruned``, ``missing`` (with the
reason) or ``not_sent``. **No payload store is added**: the bytes stay in ``router_decision_payloads``; the diagnosis
family's frozen capture (``diagnosis_input_captures``) is that family's manifest (D8) and is read through
``input_captures.packet_detail``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

from learnloop import provenance
from learnloop.provenance import DecisionRecord

KIND = "packet"
MANIFEST_VERSION = "packet_manifest/2"

EXACT = "exact"
PRUNED = "pruned"
MISSING = "missing"
NOT_SENT = "not_sent"
STATES = (EXACT, PRUNED, MISSING, NOT_SENT)

PREPARED = "prepared"
REFUSED = "refused"
DISPATCHED = "dispatched"
ANSWERED = "answered"
ANSWERED_LATE = "answered_late"
UNKNOWN = "unknown"
DISPATCH_STATES = (PREPARED, REFUSED, DISPATCHED, ANSWERED, ANSWERED_LATE, UNKNOWN)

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


def dispatched(payload: Mapping[str, Any]) -> str:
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


def _kept_rows(rows: Sequence[Any]) -> list[dict[str, Any]]:
    return [{"id": _row_id(row), "sha256": sha256(canonical(row))[:16]} for row in rows]


def _name(path: str) -> str:
    return provenance.ref(path) or "section"


# -- inventories ------------------------------------------------------------------------------------------------


def card_sections(card: Mapping[str, Any]) -> dict[str, list[Any]]:
    """The Decider card's rows by section: every top-level list; the learning objects (keyed by topic); each list
    under ``evidence_sections`` and each list one level inside a section that is a mapping (the Reader's); every
    topic's rows of a topic-keyed list (``confidence_7d``) as one section."""

    out: dict[str, list[Any]] = {}
    for key, value in card.items():
        if isinstance(value, list):
            out[str(key)] = list(value)
        elif key == "learning_objects" and isinstance(value, Mapping):
            out["learning_objects"] = [value[name] for name in sorted(value)]
        elif key in _KEYED_LISTS and isinstance(value, Mapping):
            out[str(key)] = [row for name in sorted(value) for row in (value[name] or ())]
        elif key == "evidence_sections" and isinstance(value, Mapping):
            for name, entries in value.items():
                if isinstance(entries, list):
                    out[f"evidence_sections.{name}"] = list(entries)
                elif isinstance(entries, Mapping):
                    for inner, rows in entries.items():
                        if isinstance(rows, list):
                            out[f"evidence_sections.{name}.{inner}"] = list(rows)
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
    """The dispatched state's text blocks: each ``# heading``'s non-empty lines, in order (a repeated heading is
    numbered). What the model read, as sent."""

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
        kept[_name(f"history.{name}")] = _kept_rows(rows)
    return {"builder": provenance.ref(card), "sections": sections, "kept": kept, "state": _digest(canonical(state))}


def call_inputs(name: str, result: Any, *, card: Mapping[str, Any] | None, llm_card: Mapping[str, Any] | None = None,
                extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """What one routed model call's packet records, computed after the decision took its answers and before the block's
    write: its dispatch, its inventory and its payloads' hashes. ``card``: the Decider card's stored payload (its JSON,
    text and the builder's inventory), which every text state on the router's routes carries; ``llm_card``: the
    action model's own card on the objective block path (:func:`policy_card_inputs`), which replaces the card there;
    ``extra``: the counts a builder reports for what it added to the state (the learner's statements and the miss
    causes on a follow-up's request)."""

    request, response = getattr(result, "request_payload", None), getattr(result, "response_payload", None)
    inputs: dict[str, Any] = {"call": name, "dispatch": dispatch(result)}
    if isinstance(request, Mapping):
        inputs["request"] = {"kind": f"{name}_request", "content_hash": payload_hash(request.get("json"),
                                                                                     request.get("text")),
                             **_digest(dispatched(request))}
        inputs["prompt"] = provenance.ref(request.get("format_version"))
    if isinstance(response, Mapping):
        inputs["response"] = {"kind": f"{name}_response", "content_hash": payload_hash(response.get("json"),
                                                                                       response.get("text")),
                              **_digest(dispatched(response))}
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


def dispatch(result: Any) -> dict[str, Any]:
    """What reached the transport, from the call's own attempts (``ComponentResult.attempts``): never inferred from a
    prepared request. The answered/late split is the writer's (it knows whether the decision took the answer)."""

    attempts = []
    for entry in getattr(result, "attempts", None) or ():
        sent = entry.get("text") if isinstance(entry.get("text"), str) else canonical(entry.get("body"))
        attempts.append({"ordinal": int(entry.get("ordinal") or 0), "correcting": provenance.ref(entry.get("correcting")),
                         "state": provenance.ref(entry.get("state")), **_digest(sent)})
    states = [entry["state"] for entry in attempts]
    produced = next((index for index in range(len(attempts) - 1, -1, -1) if states[index] == "answered"), None)
    if produced is None and getattr(result, "response_payload", None) is not None:
        # A call that kept an answer its contract rejected (the correction failed): the latest rejected answer.
        produced = next((index for index in range(len(attempts) - 1, -1, -1) if states[index] == "rejected"), None)
    if not attempts:
        refused = getattr(result, "refused", None)
        state = REFUSED if refused else (PREPARED if getattr(result, "request_payload", None) is not None else UNKNOWN)
        reason = provenance.ref(refused) if refused else None
    elif all(value == "refused" for value in states):
        state, reason = REFUSED, "budget"
    elif produced is not None:
        state, reason = ANSWERED, None
    else:
        state, reason = DISPATCHED, None
    return {"state": state, "reason": reason, "attempts": attempts, "produced_by": produced}


# -- the record -------------------------------------------------------------------------------------------------


def packet_id(answer_id: str) -> str:
    """A packet's id, derived from its model answer's: no draw from the decision records' id stream."""

    return f"{answer_id}:packet"


def router_packet(answer: DecisionRecord, router: Mapping[str, Any], *, cutoff: Mapping[str, Any]) -> DecisionRecord | None:
    """The ``packet`` record under one written ``model_answer`` (``answer.id`` set), from the call's inputs the
    decision's record carries (``packet_inputs``, :func:`call_inputs`). None for a component that is not a model call
    or a decision whose record carries none (a record from before this step)."""

    name = (answer.facts or {}).get("component")
    inputs = ((router.get("packet_inputs") or {}).get(name)) if name in ("decider", "llm") else None
    if not isinstance(inputs, Mapping) or not answer.id:
        return None
    sent = dict(inputs.get("dispatch") or {})
    if sent.get("state") == ANSWERED and answer.status != "chosen":
        # The model answered, but the decision had already taken its answers (or discarded them).
        sent["state"] = ANSWERED_LATE
    core = {"call": name, "dispatch": sent, "inventory": dict(inputs.get("inventory") or {}),
            "request": inputs.get("request"), "response": inputs.get("response"),
            "prompt": inputs.get("prompt"), "cutoff": dict(cutoff)}
    return DecisionRecord(
        kind=KIND, status=answer.status, subject_kind=answer.subject_kind, subject_id=answer.subject_id,
        decided_by=answer.decided_by, rule=MANIFEST_VERSION,
        facts={"call": name, "dispatch": sent.get("state"), "core": "versions"},
        versions={"manifest": MANIFEST_VERSION, "core": core},
        detail_table=answer.detail_table, detail_id=answer.detail_id, parent_id=answer.id,
        trace_id=answer.trace_id, created_at=answer.created_at, id=packet_id(answer.id))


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


def write_with_packets(connection: Any, records: Iterable[DecisionRecord], router: Mapping[str, Any] | None, *,
                       cutoff: Mapping[str, Any] | None = None) -> None:
    """Write ``records`` in order (each with the id it was given or the next of the stream, as before) and, after each
    routed model answer, its packet. A packet that cannot be built or written is logged and dropped: it never changes
    a record or the learner's action."""

    named = cutoff
    for record in records:
        written = provenance.write(connection, record)
        if written is None or record.kind != "model_answer" or not router or not router.get("packet_inputs"):
            continue
        try:
            named = named if named is not None else router_cutoff()
            packet = router_packet(_with_id(record, written), router, cutoff=named)
        except Exception as exc:  # noqa: BLE001 - a manifest never changes the decision it describes
            provenance.LOG.warning("packet manifest not built (trace %s): %s", record.trace_id, type(exc).__name__)
            continue
        if packet is not None:
            provenance.write(connection, packet)


def _with_id(record: DecisionRecord, record_id: str) -> DecisionRecord:
    from dataclasses import replace

    return replace(record, id=record_id)


# -- reading it back --------------------------------------------------------------------------------------------


def _decode(raw: Any, default: Any) -> Any:
    try:
        return json.loads(raw) if raw else default
    except (TypeError, ValueError):
        return default


def _records(connection: Any, decision_id: str) -> list[dict[str, Any]]:
    """The packet records of ``decision_id``: a packet record itself, the children of a record (a ``model_answer``),
    the grandchildren of a ``plan_block`` or ``plan_interrupt``, or every packet hanging from a router decision row."""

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


def _bytes_state(connection: Any, decision: str | None, recorded: Mapping[str, Any], *, old: bool) -> dict[str, Any]:
    """Whether the bytes a manifest names are still stored and are the ones it hashed."""

    row = _stored(connection, decision, str(recorded.get("kind")))
    if row is None:
        return {"state": PRUNED} if old else {"state": MISSING, "reason": "not_stored" if decision else "no_decision_row"}
    # The bytes are checked, not only the stored hash column.
    actual = payload_hash(_decode(row[1], None) if row[1] is not None else None, row[2])
    if actual != recorded.get("content_hash") or row[0] != recorded.get("content_hash"):
        return {"state": MISSING, "reason": "hash_mismatch"}
    return {"state": EXACT}


def _request_state(connection: Any, decision: str | None, core: Mapping[str, Any], *, old: bool) -> dict[str, Any]:
    sent = core.get("dispatch") or {}
    request = core.get("request")
    prepared = _bytes_state(connection, decision, request, old=old) if isinstance(request, Mapping) else None
    if sent.get("state") not in (DISPATCHED, ANSWERED, ANSWERED_LATE):
        return {"state": NOT_SENT, "dispatch": sent.get("state"), "reason": sent.get("reason"), "prepared": prepared}
    attempts = list(sent.get("attempts") or ())
    produced = sent.get("produced_by")
    target = attempts[produced] if isinstance(produced, int) and 0 <= produced < len(attempts) else (
        attempts[-1] if attempts else None)
    if prepared is None or target is None:
        return {"state": MISSING, "reason": "no_request_recorded", "attempt": produced}
    if target.get("sha256") != request.get("sha256"):
        # The answer came from a correction whose text no store kept; the stored request is the first attempt's.
        first = next((index for index, entry in enumerate(attempts) if entry.get("sha256") == request.get("sha256")),
                     None)
        return {"state": MISSING, "reason": "producing_attempt_not_retained", "attempt": produced,
                "retained_attempt": first, "retained": prepared}
    return {**prepared, "attempt": produced}


def as_recorded(connection: Any, decision_id: str, *, retention_days: int | None = None,
                now: datetime | None = None) -> dict[str, Any]:
    """What a recorded decision was shown, with each payload's state (module docstring). ``decision_id``: a router
    decision row, a ``plan_block`` / ``plan_interrupt`` or ``model_answer`` record, a ``packet`` record, a diagnosis
    record (its captures through ``text_write_provenance``) or a capture id. ``retention_days``:
    ``router.payload_retention_days``, to tell a pruned payload from a missing one."""

    out: dict[str, Any] = {"decision": decision_id, "packets": [], "captures": []}
    for record in _records(connection, str(decision_id)):
        facts = _decode(record["facts_json"], {})
        versions = _decode(record["versions_json"], {})
        core = versions.get("core") or {}
        old = facts == _PRUNED_FACTS or _older_than(record["created_at"], retention_days, now)
        decision = record["detail_id"] if record["detail_table"] == ROUTER_DECISIONS else None
        sent = core.get("dispatch") or {}
        response = core.get("response")
        payloads = {
            "request": _request_state(connection, decision, core, old=old),
            "response": (_bytes_state(connection, decision, response, old=old) if isinstance(response, Mapping)
                         else {"state": NOT_SENT if sent.get("state") not in (ANSWERED, ANSWERED_LATE) else MISSING,
                               **({"reason": "no_response_recorded"}
                                  if sent.get("state") in (ANSWERED, ANSWERED_LATE) else {})}),
        }
        out["packets"].append({
            "record_id": record["id"], "parent_id": record["parent_id"], "status": record["status"],
            "decided_by": record["decided_by"], "created_at": record["created_at"],
            "summary": PRUNED if facts == _PRUNED_FACTS else EXACT, "core": core, "manifest": versions.get("manifest"),
            "detail_table": record["detail_table"], "detail_id": record["detail_id"], "payloads": payloads})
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
    "ANSWERED", "ANSWERED_LATE", "CAPTURES", "DISPATCHED", "DISPATCH_STATES", "EXACT", "KIND", "MANIFEST_VERSION",
    "MISSING", "NOT_SENT", "PREPARED", "PRUNED", "REFUSED", "ROUTER_DECISIONS", "ROUTER_PAYLOADS", "STATES", "UNKNOWN",
    "as_recorded", "call_inputs", "canonical", "card_inventory", "card_sections", "dispatch", "dispatched",
    "packet_id", "payload_hash", "policy_card_inputs", "router_cutoff", "router_packet", "sha256", "text_blocks",
    "write_with_packets",
]
