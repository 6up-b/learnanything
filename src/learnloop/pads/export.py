"""Portable ``Distilled`` pad export with ``learnloop://`` deep links (WB3 WC1, spec §4.1).

``export_distilled_pad(connection, pad_id, format="markdown"|"org")`` strips tombstones, scratch blocks,
unresolved proposals, and lifted stubs, emitting clean Markdown or Org-mode with clickable
``learnloop://source/<extraction_id>/<span_id>`` and ``learnloop://pad/<pad_id>/<block_id>`` links.
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import nullcontext
from typing import Any

from learnloop.db.stores import pad_reads as reads
from learnloop.pads.blocks import PadNotFound
from learnloop.pads.compare_table import veiled_for_open_check


def is_distilled_block(head: Mapping[str, Any]) -> bool:
    """Whether ``head`` belongs in the pad's ``Distilled`` view / export (strips scratch, tombstones, proposals)."""

    if head.get("tombstone"):
        return False
    kind = str(head.get("kind") or "")
    if kind == "lifted":
        return False
    payload = head.get("payload") or {}
    if isinstance(payload, Mapping):
        if payload.get("scratch") is True or payload.get("status") == "scratch":
            return False
        if payload.get("unresolved_proposal") is True or payload.get("ephemeral") is True:
            return False
        if payload.get("proposal_state") == "unresolved":
            return False
    if kind == "compare_table":
        rows = (payload.get("rows") or []) if isinstance(payload, Mapping) else []
        return bool(rows)
    if kind in ("sketch", "figure"):
        return True
    if kind == "synced_ref":
        return True
    return bool(str(head.get("body_md") or "").strip())


def source_deep_link(extraction_id: str, span_id: str) -> str:
    return f"learnloop://source/{extraction_id}/{span_id}"


def pad_deep_link(pad_id: str, block_id: str | None = None) -> str:
    return f"learnloop://pad/{pad_id}/{block_id}" if block_id else f"learnloop://pad/{pad_id}"


def _format_link(url: str, label: str, fmt: str) -> str:
    if fmt == "org":
        return f"[[{url}][{label}]]"
    return f"[{label}]({url})"


def _escape_table_cell(text: str) -> str:
    return " ".join(str(text or "").replace("|", "\\|").splitlines()).strip()


def _resolve_synced_body(connection: Any, head: Mapping[str, Any]) -> tuple[str, str | None, str | None]:
    payload = head.get("payload") or {}
    canonical_id = payload.get("canonical_block_id") if isinstance(payload, Mapping) else None
    present = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'pad_block_syncs'"
    ).fetchone()
    if present is not None:
        row = connection.execute(
            "SELECT canonical_block_id FROM pad_block_syncs WHERE ref_block_id = ? AND unlinked_at IS NULL "
            "ORDER BY created_at DESC LIMIT 1",
            (str(head["block_id"]),),
        ).fetchone()
        if row is not None and row[0]:
            canonical_id = str(row[0])
    if canonical_id:
        canonical = reads.head(connection, str(canonical_id))
        if canonical is not None and not canonical["tombstone"]:
            return str(canonical["body_md"] or ""), str(canonical["pad_id"]), str(canonical["block_id"])
    return str(head.get("body_md") or ""), None, None


def _render_compare_table(
    payload: Mapping[str, Any],
    fmt: str,
    links: list[str],
) -> str:
    columns = [c for c in (payload.get("columns") or []) if isinstance(c, Mapping)]
    rows = [r for r in (payload.get("rows") or []) if isinstance(r, Mapping)]
    if not columns:
        return ""
    header_cells = ["Point", *[str(c.get("title") or c.get("col_id") or "") for c in columns]]
    lines: list[str] = []
    if fmt == "org":
        lines.append("| " + " | ".join(_escape_table_cell(h) for h in header_cells) + " |")
        lines.append("|-" + "+-".join("-" * max(3, len(h)) for h in header_cells) + "-|")
    else:
        lines.append("| " + " | ".join(_escape_table_cell(h) for h in header_cells) + " |")
        lines.append("| " + " | ".join("---" for _ in header_cells) + " |")

    for row in rows:
        cells = row.get("cells") or {}
        row_out = [_escape_table_cell(str(row.get("prompt") or ""))]
        for col in columns:
            cid = str(col.get("col_id") or "")
            cell = cells.get(cid) if isinstance(cells, Mapping) else None
            if col.get("kind") == "learner":
                val = _escape_table_cell(str((cell or {}).get("body_md") or ""))
                row_out.append(val)
            else:
                if not isinstance(cell, Mapping):
                    row_out.append("")
                    continue
                summary = str(cell.get("summary") or "").strip()
                quote = str(cell.get("quote") or "").strip()
                text_part = summary or quote
                ext = str(cell.get("extraction_id") or col.get("extraction_id") or "")
                span = str(cell.get("span_id") or "")
                if ext and span:
                    url = source_deep_link(ext, span)
                    links.append(url)
                    link_str = _format_link(url, "§", fmt)
                    cell_text = f"{_escape_table_cell(text_part)} {link_str}".strip()
                else:
                    cell_text = _escape_table_cell(text_part)
                row_out.append(cell_text)
        lines.append("| " + " | ".join(row_out) + " |")
    return "\n".join(lines)


def _export_on_connection(connection: Any, pad_id: str, fmt: str) -> dict[str, Any]:
    pad = reads.pad(connection, pad_id)
    if pad is None:
        raise PadNotFound(pad_id)
    all_heads = reads.heads(connection, pad_id)
    standing_anchors = reads.standing_anchors_for_blocks(
        connection, [str(h["block_id"]) for h in all_heads]
    )
    anchors_by_block: dict[str, list[dict[str, Any]]] = {}
    for anchor in standing_anchors:
        anchors_by_block.setdefault(str(anchor["block_id"]), []).append(anchor)

    title = str(pad.get("title") or "").strip() or (
        "Running Pad" if pad.get("kind") == "running" else f"Pad {pad_id}"
    )
    links: list[str] = []
    pad_url = pad_deep_link(pad_id)
    links.append(pad_url)

    sections: list[str] = []
    if fmt == "org":
        sections.append(f"#+TITLE: {title}\n#+LINK: {_format_link(pad_url, 'Open in LearnLoop', fmt)}")
    else:
        sections.append(f"# {title}\n\n{_format_link(pad_url, 'Open pad in LearnLoop', fmt)}")

    included = 0
    stripped = 0
    for head in all_heads:
        if not is_distilled_block(head):
            stripped += 1
            continue
        included += 1
        bid = str(head["block_id"])
        kind = str(head["kind"])
        payload = head.get("payload") or {}
        block_url = pad_deep_link(pad_id, bid)
        links.append(block_url)

        block_anchors = anchors_by_block.get(bid, [])
        source_links: list[str] = []
        seen_src: set[str] = set()
        for a in block_anchors:
            s_url = source_deep_link(str(a["extraction_id"]), str(a["span_id"]))
            if s_url not in seen_src:
                seen_src.add(s_url)
                links.append(s_url)
                source_links.append(_format_link(s_url, f"§ {a['span_id']}", fmt))
        # Also pick up payload extraction_id/span_id if not already anchored
        if isinstance(payload, Mapping) and payload.get("extraction_id") and payload.get("span_id"):
            s_url = source_deep_link(str(payload["extraction_id"]), str(payload["span_id"]))
            if s_url not in seen_src:
                seen_src.add(s_url)
                links.append(s_url)
                source_links.append(_format_link(s_url, f"§ {payload['span_id']}", fmt))

        meta_links = [_format_link(block_url, "block", fmt), *source_links]
        meta_line = " · ".join(meta_links)

        if kind == "compare_table":
            # An export is a way to read the table too: while a check is open it shows what pad.get shows, the cells
            # the check's veil sets cover held back, in either format.
            payload = veiled_for_open_check(connection, payload)
            table_str = _render_compare_table(payload, fmt, links)
            table_title = str(payload.get("title") or head.get("body_md") or "").strip()
            heading = (f"** {table_title}\n" if fmt == "org" else f"## {table_title}\n\n") if table_title else ""
            sections.append(f"{heading}{table_str}\n\n{meta_line}")
        elif kind in ("source_quote", "source_piece"):
            body = str(head.get("body_md") or "").strip()
            if fmt == "org":
                sections.append(f"#+BEGIN_QUOTE\n{body}\n#+END_QUOTE\n{meta_line}")
            else:
                quoted = "\n".join(f"> {line}" for line in body.splitlines())
                sections.append(f"{quoted}\n\n{meta_line}")
        elif kind == "cell":
            code = str(head.get("body_md") or "").rstrip()
            summary = str(payload.get("fold_summary") or "").strip() if isinstance(payload, Mapping) else ""
            prefix = f"{summary}\n\n" if summary else ""
            if fmt == "org":
                sections.append(f"{prefix}#+BEGIN_SRC python\n{code}\n#+END_SRC\n{meta_line}")
            else:
                sections.append(f"{prefix}```python\n{code}\n```\n\n{meta_line}")
        elif kind == "synced_ref":
            body, can_pad, can_block = _resolve_synced_body(connection, head)
            if can_pad and can_block:
                can_url = pad_deep_link(can_pad, can_block)
                links.append(can_url)
                meta_line = f"{meta_line} · {_format_link(can_url, '☍ canonical', fmt)}"
            sections.append(f"{body.strip()}\n\n{meta_line}")
        else:
            body = str(head.get("body_md") or "").strip()
            summary = str(payload.get("fold_summary") or "").strip() if isinstance(payload, Mapping) else ""
            if summary and isinstance(payload, Mapping) and payload.get("folded"):
                rendered = f"**{summary}**\n\n{body}" if fmt == "markdown" else f"*{summary}*\n\n{body}"
            else:
                rendered = body
            sections.append(f"{rendered}\n\n{meta_line}")

    return {
        "pad_id": pad_id,
        "title": title,
        "format": fmt,
        "content": "\n\n".join(sections).strip() + "\n",
        "block_count": included,
        "stripped_count": stripped,
        "links": list(dict.fromkeys(links)),
    }


def export_distilled_pad(connection: Any, pad_id: str, format: str = "markdown") -> dict[str, Any]:
    """Export a pad in ``Distilled`` form as Markdown or Org-mode with clickable ``learnloop://`` links.

    Accepts either a ``sqlite3.Connection`` or a ``Repository``.
    """

    fmt = str(format or "markdown").lower()
    if fmt not in ("markdown", "org"):
        raise ValueError(f"Unsupported export format {format!r}; expected 'markdown' or 'org'.")
    ctx = connection.connection() if hasattr(connection, "connection") else nullcontext(connection)
    with ctx as conn:
        return _export_on_connection(conn, pad_id, fmt)


__all__ = [
    "export_distilled_pad",
    "is_distilled_block",
    "pad_deep_link",
    "source_deep_link",
]
