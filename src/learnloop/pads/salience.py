"""Zero-typing Salience Clicker (``*``) pre-funnel (WB3 WC4, spec §4.4).

Pressing ``*`` drops a quiet ``source_annotation_versions`` row with ``annotation_type='salience'``
(zero popup, zero typing, zero badge debt). Unprocessed marks from the current session surface in
Desk Drain (``DrainPanel.tsx``) with 1-key promotion into ``carried_questions`` or the desk pad,
or silent dismissal with zero carry-over debt.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from learnloop.clock import utc_now_iso
from learnloop.db.stores import pad_reads as reads
from learnloop.db.stores import pads as store
from learnloop.desks.protocol import OpRefused
from learnloop.ids import new_ulid
from learnloop.pads import carried as carried_core
from learnloop.pads.blocks import key_between


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _next_position_key(connection: Any, pad_id: str) -> str:
    standing = [str(h["position_key"]) for h in reads.heads(connection, pad_id) if not h["tombstone"]]
    return key_between(max(standing) if standing else None, None)


def _lookup_span_quote(repository: Any, extraction_id: str, span_id: str, fallback_quote: str) -> tuple[str, str]:
    quote = str(fallback_quote or "").strip()
    block_hash = ""
    try:
        ir = repository.load_document_ir(extraction_id)
    except Exception:  # noqa: BLE001 - minimal fixtures may have no IR on disk
        ir = None
    if ir is not None:
        block = ir.block_by_span(span_id)
        if block is not None:
            if not quote:
                quote = str(getattr(block, "text", "") or "").strip()
            block_hash = str(getattr(block, "content_hash", "") or "")
    if not block_hash:
        block_hash = _sha256(quote or span_id)
    return quote, block_hash


def drop_salience_mark(
    repository: Any,
    *,
    source_id: str,
    extraction_id: str,
    span_id: str,
    revision_id: str = "",
    quote: str = "",
    desk_id: str | None = None,
    session_id: str | None = None,
    video_timestamp: float | None = None,
    client_idempotency_key: str | None = None,
    clock: Any = None,
) -> dict[str, Any]:
    """Drop a quiet ``annotation_type='salience'`` mark (idempotent when ``client_idempotency_key`` is given)."""

    if client_idempotency_key:
        with repository.connection() as connection:
            existing = connection.execute(
                "SELECT v.annotation_id, v.created_at FROM source_annotation_versions AS v "
                "WHERE v.client_idempotency_key = ? AND v.annotation_type = 'salience' LIMIT 1",
                (client_idempotency_key,),
            ).fetchone()
            if existing is not None:
                return {
                    "annotation_id": str(existing[0]),
                    "source_id": source_id,
                    "extraction_id": extraction_id,
                    "span_id": span_id,
                    "quote": quote,
                    "desk_id": desk_id,
                    "session_id": session_id,
                    "video_timestamp": video_timestamp,
                    "created_at": str(existing[1]),
                    "created": False,
                }

    resolved_quote, block_hash = _lookup_span_quote(repository, extraction_id, span_id, quote)
    annotation_id = repository.create_annotation(source_id=source_id, clock=clock)
    now = utc_now_iso(clock)
    version = {
        "annotation_type": "salience",
        "learner_text": "",
        "what_i_think_is_going_on": None,
        "privacy_locality": "local_private",
        "authorship": "learner",
        "client_idempotency_key": client_idempotency_key,
    }
    anchor = {
        "source_id": source_id,
        "revision_id": revision_id or "rev_salience",
        "extraction_id": extraction_id,
        "render_view_id": None,
        "status": "exact",
        "algo_version": "anchor-v1",
        "confidence": 1.0,
        "raw_selection": None,
        "segments": [
            {
                "span_id": span_id,
                "block_content_hash": block_hash,
                "codepoint_start": 0,
                "codepoint_end": len(resolved_quote),
                "exact_quote": resolved_quote,
                "prefix": "",
                "suffix": "",
                "geometry": None,
                "section_path": [],
                "neighbor_hashes": [],
                "selection_text_hash": _sha256(resolved_quote or span_id),
            }
        ],
    }
    written = repository.append_annotation_version(
        annotation_id=annotation_id,
        version=version,
        anchor=anchor,
        event_type="create",
        event_payload={
            "annotation_type": "salience",
            "desk_id": desk_id,
            "session_id": session_id,
            "video_timestamp": video_timestamp,
        },
        clock=clock,
    )
    return {
        "annotation_id": annotation_id,
        "version_id": written["version_id"],
        "source_id": source_id,
        "extraction_id": extraction_id,
        "span_id": span_id,
        "quote": resolved_quote,
        "desk_id": desk_id,
        "session_id": session_id,
        "video_timestamp": video_timestamp,
        "created_at": now,
        "created": True,
    }


def list_session_salience_marks(
    repository: Any,
    *,
    desk_id: str | None = None,
    session_id: str | None = None,
    since: str | None = None,
    include_resolved: bool = False,
) -> list[dict[str, Any]]:
    """List unprocessed ``salience`` marks for the current desk/session (no cross-session debt queue)."""

    with repository.connection() as connection:
        rows = connection.execute(
            """
            SELECT a.id, a.source_id, a.created_at,
                   av.extraction_id, av.revision_id,
                   seg.span_id, seg.exact_quote
            FROM source_annotations AS a
            JOIN source_annotation_versions AS v
              ON v.annotation_id = a.id
             AND v.version_ordinal = (
                 SELECT MAX(v2.version_ordinal) FROM source_annotation_versions AS v2
                 WHERE v2.annotation_id = a.id
             )
            JOIN source_annotation_anchor_versions AS av
              ON av.annotation_id = a.id AND av.version_ordinal = v.version_ordinal
            LEFT JOIN source_annotation_anchor_segments AS seg
              ON seg.anchor_version_id = av.id AND seg.segment_ordinal = 0
            WHERE v.annotation_type = 'salience'
            ORDER BY a.created_at ASC, a.id ASC
            """
        ).fetchall()

        marks: list[dict[str, Any]] = []
        for row in rows:
            ann_id = str(row[0])
            created_at = str(row[2])
            if since is not None and created_at < since:
                continue
            events = connection.execute(
                "SELECT event_type, payload_json, created_at FROM source_annotation_events "
                "WHERE annotation_id = ? ORDER BY created_at, id",
                (ann_id,),
            ).fetchall()
            create_meta: dict[str, Any] = {}
            resolution: dict[str, Any] | None = None
            deleted = False
            for etype, pjson, eat in events:
                payload = json.loads(pjson or "{}")
                if etype == "create":
                    create_meta = payload
                elif etype == "delete_intent":
                    deleted = True
                elif etype == "disposition":
                    resolution = {**payload, "at": str(eat)}
            if deleted:
                continue
            if not include_resolved and resolution is not None:
                continue
            mark_desk = create_meta.get("desk_id")
            mark_session = create_meta.get("session_id")
            if desk_id is not None and mark_desk != desk_id:
                continue
            if session_id is not None and mark_session != session_id:
                continue
            marks.append({
                "annotation_id": ann_id,
                "source_id": str(row[1]),
                "extraction_id": str(row[3]),
                "revision_id": str(row[4]),
                "span_id": str(row[5] or ""),
                "quote": str(row[6] or ""),
                "desk_id": mark_desk,
                "session_id": mark_session,
                "video_timestamp": create_meta.get("video_timestamp"),
                "created_at": created_at,
                "resolution": resolution,
            })
    return marks


def _load_salience_anchor(repository: Any, annotation_id: str) -> dict[str, Any]:
    head = repository.annotation_head(annotation_id)
    if head is None or head.get("version") is None:
        raise OpRefused("salience_not_found", "Couldn’t find that salience mark.")
    if head["version"].get("annotation_type") != "salience":
        raise OpRefused("not_salience_mark", "That annotation is not a salience mark.")
    anchor = head.get("anchor") or {}
    segments = head.get("segments") or []
    seg = segments[0] if segments else {}
    return {
        "annotation_id": annotation_id,
        "source_id": str(anchor.get("source_id") or ""),
        "extraction_id": str(anchor.get("extraction_id") or ""),
        "span_id": str(seg.get("span_id") or ""),
        "quote": str(seg.get("exact_quote") or ""),
    }


def promote_salience_to_carried(
    repository: Any,
    *,
    annotation_id: str,
    text: str | None = None,
    carried_id: str | None = None,
    desk_id: str | None = None,
    clock: Any = None,
) -> dict[str, Any]:
    """Promote a ``*`` salience mark into ``carried_questions`` (``[c] carry`` in Desk Drain)."""

    info = _load_salience_anchor(repository, annotation_id)
    quote = info["quote"]
    question = str(text or "").strip()
    if not question:
        stem = quote[:120].strip() if quote else f"passage {info['span_id']}"
        question = stem if stem.endswith("?") else f"Revisit: {stem}?"
    anchor_payload = (
        {"extraction_id": info["extraction_id"], "span_id": info["span_id"], "anchor": {"quote": quote}}
        if info["extraction_id"] and info["span_id"]
        else None
    )
    carried_row = carried_core.carry(
        repository,
        carried_id=carried_id or new_ulid(),
        text=question,
        origin_kind="selection" if anchor_payload else "drain",
        origin_ref=annotation_id,
        anchor=anchor_payload,
        desk_id=desk_id,
        clock=clock,
    )
    created = bool(carried_row.pop("created", True))
    repository.append_annotation_event(
        annotation_id=annotation_id,
        event_type="disposition",
        payload={"action": "promoted_to_carried", "carried_id": carried_row["carried_id"]},
        clock=clock,
    )
    return {"annotation_id": annotation_id, "carried": carried_row, "created": created}


def promote_salience_to_pad(
    repository: Any,
    *,
    annotation_id: str,
    pad_id: str,
    block_id: str | None = None,
    position_key: str | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """Lift a ``*`` salience mark's excerpt into a desk pad as an anchored ``source_quote`` (``[p] lift``)."""

    info = _load_salience_anchor(repository, annotation_id)
    now = utc_now_iso(clock)
    bid = block_id or new_ulid()
    vid = new_ulid()
    with repository.atomic():
        connection = repository.connection()
        pad = reads.pad(connection, pad_id)
        if pad is None:
            raise OpRefused("pad_not_found", "Couldn’t find this pad.")
        if pad["archived_at"] is not None:
            raise OpRefused("pad_archived", "This pad is archived.")
        if reads.head(connection, bid) is not None:
            raise OpRefused("block_exists", "This block id already exists.")
        pos = position_key or _next_position_key(connection, pad_id)
        payload = {
            "extraction_id": info["extraction_id"],
            "span_id": info["span_id"],
            "source_id": info["source_id"],
            "salience_annotation_id": annotation_id,
        }
        store.insert_version(connection, {
            "version_id": vid,
            "block_id": bid,
            "supersedes_id": None,
            "pad_id": pad_id,
            "position_key": pos,
            "day": now[:10] if pad["kind"] == "running" else None,
            "kind": "source_quote",
            "body_md": info["quote"],
            "payload": payload,
            "provenance": "source",
            "tombstone": False,
            "client_id": client_id,
            "created_at": now,
        })
        if info["extraction_id"] and info["span_id"]:
            store.insert_anchor_event(
                connection,
                event_id=new_ulid(),
                block_id=bid,
                extraction_id=info["extraction_id"],
                span_id=info["span_id"],
                anchor={"quote": info["quote"]},
                annotation_id=annotation_id,
                action="link",
                now=now,
            )
        store.touch_pad(connection, pad_id, now)

    repository.append_annotation_event(
        annotation_id=annotation_id,
        event_type="disposition",
        payload={"action": "promoted_to_pad", "pad_id": pad_id, "block_id": bid},
        clock=clock,
    )
    return {"annotation_id": annotation_id, "pad_id": pad_id, "block_id": bid, "version_id": vid}


def dismiss_salience_mark(
    repository: Any,
    *,
    annotation_id: str,
    clock: Any = None,
) -> dict[str, Any]:
    """Leave a ``*`` salience mark quiet (``[space] leave`` in Desk Drain); zero debt."""

    _load_salience_anchor(repository, annotation_id)
    event_id = repository.append_annotation_event(
        annotation_id=annotation_id,
        event_type="disposition",
        payload={"action": "left_quiet"},
        clock=clock,
    )
    return {"annotation_id": annotation_id, "event_id": event_id, "action": "left_quiet"}


__all__ = [
    "dismiss_salience_mark",
    "drop_salience_mark",
    "list_session_salience_marks",
    "promote_salience_to_carried",
    "promote_salience_to_pad",
]
