"""What a model was shown: the packet manifest and its read-back (evidence packets §7.3, step EP2; the audit's P1).

A model call that informs a decision gets one ``packet`` decision record (``learnloop.provenance``): per section of
what it was shown, the rows kept with each one's id and content hash, the rows the byte limit cut (by its rule) and
whether a source query stopped at its own limit; each rendering's bytes and hash; the builder's and the prompt's
versions; the cutoff it was built under; the three stages kept apart (offered to the builder, sent to the model,
answered before the decision). Ids, numbers and code constants only, as every decision record. It points at the bytes
through ``detail_table``/``detail_id``; **no payload store is added**: the bytes stay where LearnLoop already keeps
them (``router_decision_payloads`` for the router's two models; the diagnosis family's frozen capture,
``diagnosis_input_captures``, which D8 made that family's manifest, so it gets no second record).

:func:`as_recorded` reads a decision's manifests back with each payload in one of four states:

* ``exact``: the stored bytes hash to what the manifest recorded;
* ``pruned``: the retention window (``router.payload_retention_days``) has passed and the bytes are gone; the
  manifest's ids and hashes stay as long as the record's facts do (retention prunes those too after the same window:
  the owner's question Q7 is open, so today's retention is unchanged);
* ``missing``: the bytes are not there, or no longer match, inside the window, with the reason;
* ``not_sent``: the model was never asked.

Nothing replays a manifest; it is read by ``why``, the agreement report, prediction snapshots and offline
evaluation of routed decisions.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from learnloop import provenance
from learnloop.provenance import DecisionRecord

KIND = "packet"
MANIFEST_VERSION = "packet_manifest/1"

EXACT = "exact"
PRUNED = "pruned"
MISSING = "missing"
NOT_SENT = "not_sent"
STATES = (EXACT, PRUNED, MISSING, NOT_SENT)

#: Where the router's two models' payloads are kept, and the decision row they hang from.
ROUTER_PAYLOADS = "router_decision_payloads"
ROUTER_DECISIONS = "router_decisions"
CAPTURES = "diagnosis_input_captures"

#: The keys that name a shown row, in the order a row's id is taken from.
_ROW_IDS = ("evidence_id", "attempt_id", "hypothesis_id", "id", "learning_object_id", "ref")
#: The placeholder retention leaves in a pruned record's facts (``migrations/254``).
_PRUNED_FACTS = {"payload_pruned": True}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def payload_hash(content_json: Any, content_text: Any) -> str:
    """A stored router payload's ``content_hash`` (``router.plan_log``): the sha256 of ``{"json", "text"}``."""

    return sha256(canonical({"json": content_json, "text": content_text}))


def dispatched(payload: Mapping[str, Any]) -> str:
    """The bytes a router payload stands for: its text, else its JSON body, canonical."""

    text = payload.get("text")
    return text if isinstance(text, str) else canonical(payload.get("json"))


def _row_id(row: Any) -> str | None:
    if isinstance(row, Mapping):
        for key in _ROW_IDS:
            if row.get(key) not in (None, ""):
                return provenance.ref(row[key])
    return None


def sections(rows: Mapping[str, Sequence[Any]], *, cut_by_bytes: Mapping[str, int] | None = None,
             source_limited: Iterable[str] = (), rule: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Per section: how many rows were offered, kept and cut by the byte limit (with its rule), and whether a source
    query stopped at its own limit (rows it never returned: their number is not known, so it is a flag); and each
    kept row's id and the first 16 hex of its content hash."""

    cut = dict(cut_by_bytes or {})
    limited = set(source_limited)
    counts: dict[str, Any] = {}
    kept: dict[str, Any] = {}
    for name in sorted(set(rows) | set(cut) | limited):
        shown = [row for row in rows.get(name) or ()]
        dropped = int(cut.get(name) or 0)
        counts[provenance.ref(name) or "section"] = {
            "offered": len(shown) + dropped, "kept": len(shown), "cut_by_bytes": dropped,
            "source_limit_reached": name in limited, "rule": rule if dropped else None}
        kept[provenance.ref(name) or "section"] = [
            {"id": _row_id(row), "sha256": sha256(canonical(row))[:16]} for row in shown]
    return counts, kept


def card_rows(card: Mapping[str, Any]) -> dict[str, list[Any]]:
    """The Decider card's rows by section: every top-level list, and each list under ``evidence_sections``."""

    out: dict[str, list[Any]] = {}
    for key, value in card.items():
        if isinstance(value, list):
            out[str(key)] = list(value)
        elif key == "evidence_sections" and isinstance(value, Mapping):
            for name, entries in value.items():
                if isinstance(entries, list):
                    out[f"evidence_sections.{name}"] = list(entries)
    return out


def _rendering(text: str) -> dict[str, Any]:
    return {"bytes": len(text.encode("utf-8")), "sha256": sha256(text)}


def router_packet(name: str, *, answer: DecisionRecord, router: Mapping[str, Any],
                  cutoff: Mapping[str, Any]) -> DecisionRecord | None:
    """The ``packet`` record of one of the router's two model calls (``decider`` or ``llm``), a child of its
    ``model_answer``, from what the decision's record already holds: the request and response payloads, and the
    builder's account of what it kept and cut (the Decider's card and its truncation; the action model's card,
    ``packet_inputs``). None for a component that is not a model call."""

    if name not in ("decider", "llm"):
        return None
    payloads = router.get("payloads") or {}
    request = payloads.get(f"{name}_request")
    response = payloads.get(f"{name}_response")
    facts: dict[str, Any] = {"call": name, "manifest": MANIFEST_VERSION, "cutoff": dict(cutoff)}
    versions: dict[str, Any] = {"manifest": MANIFEST_VERSION}
    evidence_hash: str | None = None
    if name == "decider":
        card = router.get("card") if isinstance(router.get("card"), Mapping) else None
        if card is not None and isinstance(card.get("json"), Mapping):
            truncation = {str(key): int(value) for key, value in (card.get("truncation") or {}).items()
                          if isinstance(value, (int, float)) and not isinstance(value, bool)}
            counts, kept = sections(card_rows(card["json"]))
            facts.update(sections=counts, kept=kept, cuts=truncation,
                         renderings={"card_json": _rendering(canonical(card["json"])),
                                     "card_text": _rendering(str(card.get("text") or ""))})
            evidence_hash = provenance.ref(card.get("card_hash"))
            versions["builder"] = provenance.ref(card.get("card_version"))
            facts["card"] = {"kind": "card", "content_hash": evidence_hash}
    else:
        built = (router.get("packet_inputs") or {}).get("llm")
        if isinstance(built, Mapping):
            facts.update(sections=dict(built.get("sections") or {}), kept=dict(built.get("kept") or {}),
                         renderings={"card_state": {"bytes": built.get("bytes"), "sha256": built.get("sha256")}})
            evidence_hash = provenance.ref(built.get("sha256"))
            versions["builder"] = provenance.ref(built.get("card"))
    sent = isinstance(request, Mapping)
    facts["stages"] = {"offered": evidence_hash is not None, "sent": sent,
                       "answered": sent and answer.status == "chosen" and isinstance(response, Mapping)}
    for role, payload in (("request", request), ("response", response)):
        if isinstance(payload, Mapping):
            facts[role] = {"kind": f"{name}_{role}",
                           "content_hash": payload_hash(payload.get("json"), payload.get("text")),
                           **_rendering(dispatched(payload))}
            versions[f"{role}_sha256"] = facts[role]["sha256"]
    if isinstance(request, Mapping):
        versions["prompt"] = provenance.ref(request.get("format_version"))
    if evidence_hash is not None:
        versions["evidence_hash"] = evidence_hash
    return DecisionRecord(
        kind=KIND, status=answer.status, subject_kind=answer.subject_kind, subject_id=answer.subject_id,
        decided_by=answer.decided_by, rule=MANIFEST_VERSION, facts=facts, versions=versions,
        detail_table=answer.detail_table, detail_id=answer.detail_id, parent_id=answer.id,
        trace_id=answer.trace_id, created_at=answer.created_at)


def policy_card_inputs(state: Mapping[str, Any], *, card: Any) -> dict[str, Any]:
    """What the action model's card builder kept and cut (``daily_plan.objective_card.decision_card``'s frozen state),
    as the manifest records it: each history section's rows, the byte limit's cuts (``left_out``, oldest first) and
    the sections whose source query reached its row limit."""

    history = state.get("history") or {}
    left_out = {str(name): int((record or {}).get("entries") or 0) for name, record in (state.get("left_out") or {}).items()}
    counts, kept = sections({str(name): list(rows) for name, rows in history.items()}, cut_by_bytes=left_out,
                            source_limited=[str(name) for name in state.get("row_limits_reached") or ()],
                            rule="oldest_first_within_section")
    text = canonical(state)
    return {"sections": counts, "kept": kept, "bytes": len(text.encode("utf-8")), "sha256": sha256(text),
            "card": card}


# -- reading it back --------------------------------------------------------------------------------------------


def _decode(raw: Any, default: Any) -> Any:
    try:
        return json.loads(raw) if raw else default
    except (TypeError, ValueError):
        return default


def _records(connection: Any, decision_id: str) -> list[dict[str, Any]]:
    """The packet records of ``decision_id``: a packet record itself, the children of a record (a ``model_answer``),
    the grandchildren of a ``plan_block``, or every packet hanging from a router decision row."""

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


def _router_payload(connection: Any, decision: str | None, recorded: Mapping[str, Any] | None, *, sent: bool,
                    pruned: bool) -> dict[str, Any]:
    if not sent or recorded is None:
        return {"state": NOT_SENT}
    expected = recorded.get("content_hash")
    if not decision:
        return {"state": MISSING, "reason": "no_decision_row"}
    row = connection.execute(
        f"SELECT content_hash, content_json, content_text FROM {ROUTER_PAYLOADS} "
        "WHERE decision_id = ? AND kind = ? ORDER BY created_at, id LIMIT 1", (decision, recorded.get("kind")),
    ).fetchone()
    if row is None:
        return {"state": PRUNED} if pruned else {"state": MISSING, "reason": "not_stored"}
    # The card's hash (``router.card.build_card``) and the models' payload hash are the same function of the stored
    # JSON and text, so the bytes are checked, not only the stored hash column.
    actual = payload_hash(_decode(row[1], None) if row[1] is not None else None, row[2])
    if actual != expected or row[0] != expected:
        return {"state": MISSING, "reason": "hash_mismatch"}
    return {"state": EXACT}


def as_recorded(connection: Any, decision_id: str, *, retention_days: int | None = None,
                now: datetime | None = None) -> dict[str, Any]:
    """What a recorded decision was shown, with each payload's state (module docstring). ``decision_id``: a router
    decision row, a ``plan_block`` or ``model_answer`` record, a ``packet`` record, a diagnosis record (its captures
    through ``text_write_provenance``) or a capture id. ``retention_days``: ``router.payload_retention_days``, to tell
    a pruned payload from a missing one."""

    out: dict[str, Any] = {"decision": decision_id, "packets": [], "captures": []}
    for record in _records(connection, str(decision_id)):
        facts = _decode(record["facts_json"], {})
        versions = _decode(record["versions_json"], {})
        pruned_manifest = facts == _PRUNED_FACTS
        old = pruned_manifest or _older_than(record["created_at"], retention_days, now)
        stages = facts.get("stages") or {}
        decision = record["detail_id"] if record["detail_table"] == ROUTER_DECISIONS else None
        payloads = {role: _router_payload(connection, decision, facts.get(role), sent=bool(stages.get("sent")),
                                          pruned=old)
                    for role in ("request", "response")}
        if facts.get("card"):
            payloads["card"] = _router_payload(connection, decision, facts.get("card"), sent=True, pruned=old)
        if pruned_manifest:
            # The rows and stages went with the facts; the hashes in the versions stay.
            payloads = {role: {"state": PRUNED} for role in ("request", "response")}
        out["packets"].append({
            "record_id": record["id"], "parent_id": record["parent_id"], "status": record["status"],
            "decided_by": record["decided_by"], "created_at": record["created_at"],
            "manifest": PRUNED if pruned_manifest else EXACT, "facts": None if pruned_manifest else facts,
            "versions": versions, "detail_table": record["detail_table"], "detail_id": record["detail_id"],
            "payloads": payloads})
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
    "CAPTURES", "EXACT", "KIND", "MANIFEST_VERSION", "MISSING", "NOT_SENT", "PRUNED", "ROUTER_DECISIONS",
    "ROUTER_PAYLOADS", "STATES", "as_recorded", "canonical", "card_rows", "dispatched", "payload_hash",
    "policy_card_inputs", "router_packet", "sections", "sha256",
]
