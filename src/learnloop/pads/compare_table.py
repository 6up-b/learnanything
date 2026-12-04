"""Living ``compare_table`` scratchpad blocks (WB3 WC1, spec §4.1).

A ``compare_table`` block lives in the pad's append-only ``pad_block_versions`` chain:
- ``create_from_compare`` initializes a table from CompareWindow / Clip Accumulator / slash command,
  ensuring a learner ``› you`` column exists and syncing every source cell's ``pad_block_anchors``.
- ``add_source`` appends a new source column without mutating existing columns or ``› you`` cells.
- ``add_row`` appends a new comparison point row and populates only the new row.
- ``refresh_cell`` regenerates a single ``(row_id, col_id)`` source cell without disturbing others.
- ``sync_cell_anchors`` keeps ``pad_block_anchors`` in sync with all source cells' ``(extraction_id, span_id)`` pairs.
- ``veil_compare_table_for_check`` veils any source cell overlapping an active inline cold check's veiled spans.

Emission firewall: only learner ``› you`` cells and learner-authored row prompts emit via ``pads.emission``;
source quotes and model summaries never emit.
"""
from __future__ import annotations

import copy
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from learnloop.clock import utc_now_iso
from learnloop.db.stores import check_administrations as check_store
from learnloop.db.stores import pad_reads as reads
from learnloop.db.stores import pads as store
from learnloop.desks.protocol import OpConflict, OpRefused
from learnloop.ids import new_ulid
from learnloop.pads.blocks import key_between
from learnloop.pads.veil_marks import VEILED_PLACEHOLDER

CellFiller = Callable[[str, str, str], dict[str, Any]]
#: Who wrote a row's prompt. ``unknown`` is what a row that does not say gets: only ``learner`` is emitted as the
#: learner's own words, so a missing value must never become ``learner``.
PROMPT_PROVENANCES: tuple[str, ...] = ("learner", "model", "source", "unknown")


def _prompt_provenance(value: Any) -> str:
    text = str(value or "")
    return text if text in PROMPT_PROVENANCES else "unknown"


def _next_position_key(connection: Any, pad_id: str) -> str:
    standing = [str(h["position_key"]) for h in reads.heads(connection, pad_id) if not h["tombstone"]]
    return key_between(max(standing) if standing else None, None)


def _ensure_you_column(columns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    has_learner = False
    for idx, col in enumerate(columns):
        kind = str(col.get("kind") or "source")
        col_id = str(col.get("col_id") or ("you" if kind == "learner" else f"src_{idx + 1}"))
        entry: dict[str, Any] = {
            "col_id": col_id,
            "kind": kind,
            "title": str(col.get("title") or ("you" if kind == "learner" else col_id)),
        }
        if kind == "source":
            if col.get("extraction_id"):
                entry["extraction_id"] = str(col["extraction_id"])
            if col.get("source_id"):
                entry["source_id"] = str(col["source_id"])
        else:
            has_learner = True
        normalized.append(entry)
    if not has_learner:
        normalized.append({"col_id": "you", "kind": "learner", "title": "you"})
    return normalized


def _normalize_rows(rows: list[Mapping[str, Any]], columns: list[dict[str, Any]], now: str) -> list[dict[str, Any]]:
    learner_cols = [c["col_id"] for c in columns if c["kind"] == "learner"]
    out: list[dict[str, Any]] = []
    for idx, raw in enumerate(rows):
        row_id = str(raw.get("row_id") or f"r{idx + 1}_{new_ulid()[:6]}")
        prompt = str(raw.get("prompt") or "")
        provenance = _prompt_provenance(raw.get("prompt_provenance"))
        cells: dict[str, dict[str, Any]] = {}
        raw_cells = raw.get("cells") or {}
        if isinstance(raw_cells, Mapping):
            for col_id, cell in raw_cells.items():
                if isinstance(cell, Mapping):
                    c = dict(cell)
                    if col_id not in learner_cols and "refreshed_at" not in c:
                        c["refreshed_at"] = now
                    cells[str(col_id)] = c
        for col_id in learner_cols:
            cells.setdefault(col_id, {"body_md": ""})
        out.append({
            "row_id": row_id,
            "prompt": prompt,
            "prompt_provenance": provenance,
            "cells": cells,
        })
    return out


def _default_cell_filler(prompt: str, extraction_id: str, title: str) -> dict[str, Any]:
    return {
        "quote": "",
        "summary": f"Pending comparison for “{prompt}” in {title or extraction_id}.",
        "span_id": None,
        "extraction_id": extraction_id,
        "anchor": {},
    }


def _collect_source_anchors(payload: Mapping[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    """Collect every ``(extraction_id, span_id) -> anchor`` referenced by source cells."""

    col_extractions: dict[str, str] = {}
    learner_cols: set[str] = set()
    for col in payload.get("columns") or []:
        if not isinstance(col, Mapping):
            continue
        col_id = str(col.get("col_id") or "")
        if col.get("kind") == "learner":
            learner_cols.add(col_id)
        elif col_id and col.get("extraction_id"):
            col_extractions[col_id] = str(col["extraction_id"])

    wanted: dict[tuple[str, str], dict[str, Any]] = {}
    for row in payload.get("rows") or []:
        if not isinstance(row, Mapping):
            continue
        cells = row.get("cells") or {}
        if not isinstance(cells, Mapping):
            continue
        for col_id, cell in cells.items():
            if col_id in learner_cols or not isinstance(cell, Mapping):
                continue
            extraction_id = str(cell.get("extraction_id") or col_extractions.get(str(col_id), "") or "")
            span_id = str(cell.get("span_id") or "")
            if extraction_id and span_id:
                anchor = cell.get("anchor")
                wanted[(extraction_id, span_id)] = dict(anchor) if isinstance(anchor, Mapping) else {}
    return wanted


def sync_cell_anchors(connection: Any, *, block_id: str, payload: Mapping[str, Any], now: str) -> dict[str, Any]:
    """Synchronize ``pad_block_anchors`` with every source cell's ``(extraction_id, span_id)``."""

    desired = _collect_source_anchors(payload)
    standing = {
        (str(a["extraction_id"]), str(a["span_id"])): a
        for a in reads.standing_anchors_for_blocks(connection, [block_id])
    }
    linked: list[list[str]] = []
    unlinked: list[list[str]] = []
    for key, anchor in desired.items():
        if key not in standing:
            store.insert_anchor_event(
                connection, event_id=new_ulid(), block_id=block_id, extraction_id=key[0], span_id=key[1],
                anchor=anchor, annotation_id=None, action="link", now=now,
            )
            linked.append([key[0], key[1]])
    for key in standing:
        if key not in desired:
            store.insert_anchor_event(
                connection, event_id=new_ulid(), block_id=block_id, extraction_id=key[0], span_id=key[1],
                anchor={}, annotation_id=None, action="unlink", now=now,
            )
            unlinked.append([key[0], key[1]])
    return {"linked": linked, "unlinked": unlinked}


def _require_compare_table_head(connection: Any, pad_id: str, block_id: str, expected_head: str | None) -> dict[str, Any]:
    head = reads.head(connection, block_id)
    if head is None or head["tombstone"]:
        raise OpRefused("block_not_found", "Couldn’t find this compare table block.")
    if head["pad_id"] != pad_id:
        raise OpRefused("block_not_in_pad", "Open the pad containing this compare table and try again.")
    if head["kind"] != "compare_table":
        raise OpRefused("wrong_block_kind", "That block is not a compare table.")
    if expected_head is not None and head["version_id"] != expected_head:
        raise OpConflict({"block_id": block_id, "head_version_id": head["version_id"]})
    return head


def _append_table_version(connection: Any, head: Mapping[str, Any], payload: dict[str, Any], *,
                          client_id: str, now: str, version_id: str | None = None) -> dict[str, Any]:
    vid = version_id or new_ulid()
    row = {
        "version_id": vid,
        "block_id": head["block_id"],
        "supersedes_id": head["version_id"],
        "pad_id": head["pad_id"],
        "position_key": head["position_key"],
        "day": head["day"],
        "kind": "compare_table",
        "body_md": head["body_md"],
        "payload": payload,
        "provenance": head["provenance"],
        "tombstone": False,
        "client_id": client_id,
        "created_at": now,
    }
    store.insert_version(connection, row)
    anchors_synced = sync_cell_anchors(connection, block_id=str(head["block_id"]), payload=payload, now=now)
    store.touch_pad(connection, str(head["pad_id"]), now)
    return {"block_id": str(head["block_id"]), "version_id": vid, "payload": payload, "anchors_synced": anchors_synced}


def create_from_compare(
    repository: Any,
    *,
    pad_id: str,
    columns: list[dict[str, Any]],
    rows: list[Mapping[str, Any]],
    block_id: str | None = None,
    version_id: str | None = None,
    position_key: str | None = None,
    title: str = "",
    provenance: str = "learner",
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """Create a living ``compare_table`` block from a comparison or staged clips."""

    now = utc_now_iso(clock)
    bid = block_id or new_ulid()
    vid = version_id or new_ulid()
    norm_columns = _ensure_you_column(list(columns))
    norm_rows = _normalize_rows(list(rows), norm_columns, now)
    payload: dict[str, Any] = {"columns": norm_columns, "rows": norm_rows}
    if title:
        payload["title"] = title
    with repository.atomic():
        connection = repository.connection()
        pad = reads.pad(connection, pad_id)
        if pad is None:
            raise OpRefused("pad_not_found", "Couldn’t find this pad.")
        if pad["archived_at"] is not None:
            raise OpRefused("pad_archived", "This pad is archived.")
        if reads.head(connection, bid) is not None:
            raise OpRefused("block_exists", "This compare table block already exists.")
        pos = position_key or _next_position_key(connection, pad_id)
        store.insert_version(connection, {
            "version_id": vid,
            "block_id": bid,
            "supersedes_id": None,
            "pad_id": pad_id,
            "position_key": pos,
            "day": now[:10] if pad["kind"] == "running" else None,
            "kind": "compare_table",
            "body_md": title,
            "payload": payload,
            "provenance": provenance if provenance in ("learner", "learnloop") else "learner",
            "tombstone": False,
            "client_id": client_id,
            "created_at": now,
        })
        anchors_synced = sync_cell_anchors(connection, block_id=bid, payload=payload, now=now)
        store.touch_pad(connection, pad_id, now)
    return {"pad_id": pad_id, "block_id": bid, "version_id": vid, "payload": payload, "anchors_synced": anchors_synced}


def add_source(
    repository: Any,
    *,
    pad_id: str,
    block_id: str,
    expected_head: str | None,
    extraction_id: str,
    title: str,
    col_id: str | None = None,
    source_id: str | None = None,
    cells_by_row: Mapping[str, Mapping[str, Any]] | None = None,
    cell_filler: CellFiller | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """``+ book``: append a new source column without mutating existing columns or ``› you`` cells."""

    now = utc_now_iso(clock)
    filler = cell_filler or _default_cell_filler
    with repository.atomic():
        connection = repository.connection()
        head = _require_compare_table_head(connection, pad_id, block_id, expected_head)
        payload = copy.deepcopy(head["payload"] or {"columns": [], "rows": []})
        columns = _ensure_you_column(list(payload.get("columns") or []))
        existing_ids = {c["col_id"] for c in columns}
        new_col_id = col_id or f"src_{len(columns)}_{new_ulid()[:6]}"
        if new_col_id in existing_ids:
            raise OpRefused("column_exists", f"Column {new_col_id!r} already exists in this table.")
        new_col: dict[str, Any] = {
            "col_id": new_col_id,
            "kind": "source",
            "extraction_id": extraction_id,
            "title": title,
        }
        if source_id:
            new_col["source_id"] = source_id
        # Insert before the trailing learner column(s) so `› you` stays rightmost.
        insert_at = next((i for i, c in enumerate(columns) if c["kind"] == "learner"), len(columns))
        columns.insert(insert_at, new_col)
        payload["columns"] = columns
        for row in payload.get("rows") or []:
            row_id = str(row.get("row_id") or "")
            if cells_by_row and row_id in cells_by_row:
                cell = dict(cells_by_row[row_id])
            else:
                cell = dict(filler(str(row.get("prompt") or ""), extraction_id, title))
            cell.setdefault("extraction_id", extraction_id)
            cell["refreshed_at"] = now
            row.setdefault("cells", {})[new_col_id] = cell
        result = _append_table_version(connection, head, payload, client_id=client_id, now=now)
    return {**result, "col_id": new_col_id}


def add_row(
    repository: Any,
    *,
    pad_id: str,
    block_id: str,
    expected_head: str | None,
    prompt: str,
    prompt_provenance: str = "unknown",
    row_id: str | None = None,
    cells: Mapping[str, Mapping[str, Any]] | None = None,
    cell_filler: CellFiller | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """``+ point``: append a new comparison row and populate only that row."""

    clean_prompt = str(prompt or "").strip()
    if not clean_prompt:
        raise OpRefused("empty_prompt", "Write a comparison point before adding a row.")
    now = utc_now_iso(clock)
    filler = cell_filler or _default_cell_filler
    with repository.atomic():
        connection = repository.connection()
        head = _require_compare_table_head(connection, pad_id, block_id, expected_head)
        payload = copy.deepcopy(head["payload"] or {"columns": [], "rows": []})
        columns = _ensure_you_column(list(payload.get("columns") or []))
        payload["columns"] = columns
        rows = list(payload.get("rows") or [])
        new_row_id = row_id or f"r{len(rows) + 1}_{new_ulid()[:6]}"
        if any(str(r.get("row_id")) == new_row_id for r in rows):
            raise OpRefused("row_exists", f"Row {new_row_id!r} already exists in this table.")
        row_cells: dict[str, dict[str, Any]] = {}
        for col in columns:
            cid = col["col_id"]
            if col["kind"] == "learner":
                provided = (cells or {}).get(cid)
                row_cells[cid] = {"body_md": str(provided.get("body_md") or "")} if isinstance(provided, Mapping) else {"body_md": ""}
            else:
                if cells and cid in cells:
                    cell = dict(cells[cid])
                else:
                    cell = dict(filler(clean_prompt, str(col.get("extraction_id") or ""), str(col.get("title") or cid)))
                if col.get("extraction_id"):
                    cell.setdefault("extraction_id", str(col["extraction_id"]))
                cell["refreshed_at"] = now
                row_cells[cid] = cell
        rows.append({
            "row_id": new_row_id,
            "prompt": clean_prompt,
            "prompt_provenance": _prompt_provenance(prompt_provenance),
            "cells": row_cells,
        })
        payload["rows"] = rows
        result = _append_table_version(connection, head, payload, client_id=client_id, now=now)
    return {**result, "row_id": new_row_id}


def refresh_cell(
    repository: Any,
    *,
    pad_id: str,
    block_id: str,
    expected_head: str | None,
    row_id: str,
    col_id: str,
    cell_data: Mapping[str, Any] | None = None,
    cell_filler: CellFiller | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """``↻``: regenerate only ``(row_id, col_id)``; never mutates other cells or ``› you`` columns."""

    now = utc_now_iso(clock)
    filler = cell_filler or _default_cell_filler
    with repository.atomic():
        connection = repository.connection()
        head = _require_compare_table_head(connection, pad_id, block_id, expected_head)
        payload = copy.deepcopy(head["payload"] or {"columns": [], "rows": []})
        columns = list(payload.get("columns") or [])
        col = next((c for c in columns if str(c.get("col_id")) == col_id), None)
        if col is None:
            raise OpRefused("column_not_found", f"Column {col_id!r} not found.")
        if col.get("kind") == "learner":
            raise OpRefused("cannot_refresh_learner_cell", "Your own › you cell is never overwritten by refresh.")
        rows = list(payload.get("rows") or [])
        row = next((r for r in rows if str(r.get("row_id")) == row_id), None)
        if row is None:
            raise OpRefused("row_not_found", f"Row {row_id!r} not found.")
        if cell_data is not None:
            updated = dict(cell_data)
        else:
            updated = dict(filler(str(row.get("prompt") or ""), str(col.get("extraction_id") or ""),
                                  str(col.get("title") or col_id)))
        if col.get("extraction_id"):
            updated.setdefault("extraction_id", str(col["extraction_id"]))
        updated["refreshed_at"] = now
        row.setdefault("cells", {})[col_id] = updated
        result = _append_table_version(connection, head, payload, client_id=client_id, now=now)
    return {**result, "row_id": row_id, "col_id": col_id, "cell": updated}


def active_veiled_spans(connection: Any) -> tuple[set[tuple[str, str]], set[str]]:
    """Read any open inline cold check's veiled ``(extraction_id, span_id)`` pairs and whole-extraction veils."""

    if not check_store.table_present(connection):
        return set(), set()
    open_admin = check_store.open_administration(connection)
    if open_admin is None:
        return set(), set()
    spans: set[tuple[str, str]] = set()
    extractions: set[str] = set()
    for vset in check_store.veil_sets(connection, str(open_admin["administration_token"])):
        for entry in vset.get("veiled") or ():
            if not isinstance(entry, Mapping):
                continue
            ext = str(entry.get("extraction_id") or "")
            span = str(entry.get("span_id") or "")
            if ext and span:
                spans.add((ext, span))
            elif ext:
                extractions.add(ext)
    return spans, extractions


def veil_compare_table_for_check(
    payload: Mapping[str, Any],
    veiled_spans: Iterable[tuple[str, str]] | Iterable[Mapping[str, Any]],
    *,
    veiled_extractions: Iterable[str] = (),
) -> dict[str, Any]:
    """Return a copy of ``payload`` with any source cell overlapping ``veiled_spans`` (or ``veiled_extractions``)
    veiled in place during an open cold check. Zero leakage of veiled quotes or summaries."""

    span_set: set[tuple[str, str]] = set()
    ext_set: set[str] = {str(e) for e in veiled_extractions if e}
    for item in veiled_spans:
        if isinstance(item, Mapping):
            ext = str(item.get("extraction_id") or "")
            span = str(item.get("span_id") or "")
            if ext and span:
                span_set.add((ext, span))
            elif ext:
                ext_set.add(ext)
        elif isinstance(item, (tuple, list)) and len(item) >= 2:
            span_set.add((str(item[0]), str(item[1])))

    out = copy.deepcopy(dict(payload))
    col_extractions: dict[str, str] = {}
    source_cols: list[str] = []
    for col in out.get("columns") or []:
        if not isinstance(col, Mapping):
            continue
        cid = str(col.get("col_id") or "")
        if col.get("kind") == "source":
            source_cols.append(cid)
            if col.get("extraction_id"):
                col_extractions[cid] = str(col["extraction_id"])

    for row in out.get("rows") or []:
        if not isinstance(row, dict):
            continue
        cells = row.get("cells")
        if not isinstance(cells, dict):
            continue
        veiled_count = 0
        present_sources = 0
        for cid in source_cols:
            cell = cells.get(cid)
            if not isinstance(cell, dict):
                continue
            present_sources += 1
            ext = str(cell.get("extraction_id") or col_extractions.get(cid, "") or "")
            span = str(cell.get("span_id") or "")
            if (ext and ext in ext_set) or (ext and span and (ext, span) in span_set):
                veiled_count += 1
                cells[cid] = {
                    "veiled": True,
                    "quote": "",
                    "summary": VEILED_PLACEHOLDER,
                    "span_id": None,
                }
        if present_sources > 0 and veiled_count == present_sources:
            row["veiled"] = True
    return out


def veiled_for_open_check(connection: Any, payload: Mapping[str, Any]) -> Mapping[str, Any]:
    """``payload`` as a reader may see it now: with an inline check open, every source cell its veil sets cover is
    veiled (:func:`veil_compare_table_for_check`); with none open, unchanged. Every read that returns a table's
    payload passes through here, so a quote is held by the check's own rule, not only by the desk hiding the pad."""

    spans, extractions = active_veiled_spans(connection)
    if not spans and not extractions:
        return payload
    return veil_compare_table_for_check(payload, spans, veiled_extractions=extractions)


__all__ = [
    "PROMPT_PROVENANCES",
    "VEILED_PLACEHOLDER",
    "active_veiled_spans",
    "add_row",
    "add_source",
    "create_from_compare",
    "refresh_cell",
    "sync_cell_anchors",
    "veil_compare_table_for_check",
    "veiled_for_open_check",
]
