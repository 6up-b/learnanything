"""The desktop's door while an inline check is open on it and its answer can still be cold
(``learnloop.intent.check_view``).

An inline check is begun only on the desktop (its RPCs are desktop-only), and only the desktop's desks held content
before this door existed. So the door acts only on requests with no remote origin (the desktop sidecar). The phone
host and any other remote origin answer exactly as before. The CLI, the TUI and MCP do not dispatch through the
sidecar's registry and are not covered.

On the desktop it acts on four surfaces only; the client's own hold keeps covering every other one on screen, as it
did, until the client rework moves them behind this door:

* :data:`BOOK`: the reads that send book or transcript passages: a passage in the give-away set is a placeholder that
  keeps its place (``checkHidden``) and sends no words, assets or math, unless opened; search rows of the learner's
  own keep every field and send no words unless an opening measured them;
* :data:`GRANTED`: ``pad.get``: words that were already in a pad when the check began are held (a move or a copy of
  them too), and so are new words the learner did not write (a transcription or a copied reply landing after the
  begin), unless an opening measured exactly them; words the learner wrote since show;
* :data:`COMPARE`: the comparison-table RPCs: a cell quoting a held passage is veiled by the check's give-away set,
  whatever the desks reported;
* :data:`CLOSED`: ``pad.export_markdown`` (a pad's words and its tables' cells at once; no client calls it):
  refused, ``check_open``.

Every other method (:data:`OPEN`, ``check_door_open``) answers as always. Every method is classified explicitly: a
method in no class answers as always at runtime, and ``tests/test_check_open_door_census.py`` fails until it is
classified. Once the administration is released (``check_view``), the door does nothing.
"""
from __future__ import annotations

import functools
from collections.abc import Callable, Mapping
from typing import Any

from learnloop_sidecar.check_door_open import OPEN
from learnloop_sidecar.errors import SidecarError

#: The refusal's code (the one the job doors already use, so a client has one word for it).
CHECK_OPEN = "check_open"
CLOSED_MESSAGE = "This is closed while you answer your check."

#: The one read refused while the check is cold: an export carries a pad's words and its tables' cells together.
CLOSED: dict[str, str] = {"pad.export_markdown": "a pad's words and its comparison cells, exported"}

#: The comparison-table RPCs: their replies carry the table's payload, whose source cells quote passages.
COMPARE: dict[str, str] = {
    "pad.compare_table.create_from_compare": "a comparison table's cells",
    "pad.compare_table.add_source": "a comparison table's cells",
    "pad.compare_table.add_row": "a comparison table's cells",
    "pad.compare_table.refresh_cell": "a comparison table's cells",
}

#: Reads that send book passages: veiled per passage while the check is cold.
BOOK: dict[str, str] = {
    "reader.render_view": "a reading's passages (a source or video window)",
    "passage.content": "a range of a reading's passages",
    "reader.follow_along": "the book passage a video follows",
    # Each block's geometry rides with its extraction text; the page images themselves come from the host's
    # original-file protocol, not the sidecar.
    "reader.pdf_view": "an original's blocks: geometry and extraction text",
    # A row naming a passage is veiled as the passage is; every other row (a pad, a note, an exchange, a lesson) keeps
    # where it opens and sends no words, so opening it is measured as before (the owner's lean: not stricter).
    "search.everything": "search rows", "search.job": "search rows",
}
#: The search groups that list a book's own rows: a book by name (as sent), a passage (veiled as the passage is).
#: Every other group lists the learner's own (notes, gaps, pads, threads, exchanges, lessons).
BOOK_GROUPS = ("sources", "passages")
#: String fields a held learner row keeps (where it opens and what kind it is); every other string is sent empty, and
#: every non-string field is kept, so the row still renders and opens.
ROW_STRUCTURE = ("noteKey", "surface", "where", "origin", "createdAt", "capturedOn", "kind", "status", "day", "date")

#: Reads of a closed surface whose openings are measured: structure only, plus what an opening measured.
GRANTED: dict[str, str] = {
    "pad.get": "a pad's blocks (text blocks are measured openings)",
}

#: Keys that carry a passage's words, math or media in a reply (camelCase, as the replies are sent).
PASSAGE_TEXT_KEYS = ("markdown", "text", "html", "snippet", "caption", "plainText", "quote", "bodyMd")
PASSAGE_LIST_KEYS = ("katexNodes", "assets", "figures")

def covered_for(vault: Any, repository: Any) -> Callable[[Any], Any]:
    """The sections that treat the check's LOs (judged coverage, as the goal lens reads it), or None when coverage
    cannot be read (every reading is then held whole)."""

    from learnloop.source_retrieval import section_coverage as SC

    def covered(learning_object_ids: Any) -> dict[str, set[tuple[str, str]]] | None:
        try:
            library = SC.Library(vault, repository)
            out: dict[str, set[tuple[str, str]]] = {}
            for lo_id, entries in SC.standing(vault, repository, library, list(learning_object_ids)).items():
                for (extraction_id, section_id), entry in entries.items():
                    if entry.treatment is None or entry.treatment in SC.ABOUT:
                        out.setdefault(str(lo_id), set()).add((str(extraction_id), str(section_id)))
            return out
        except SC.CoverageError:
            return None

    return covered


def owning(ctx: Any) -> bool:
    """Whether this request comes from the device that owns an inline administration: the desktop sidecar, the only
    host the check's RPCs are open to (a remote origin is the phone host or another device)."""

    return getattr(ctx, "request_origin", None) is None


def current_view(ctx: Any) -> Any:
    """The check's view for this request (``check_view.NO_CHECK`` off the owning device, with no vault, no table or
    no open check)."""

    from learnloop.intent import check_view as CV

    vault, repository = getattr(ctx, "vault", None), getattr(ctx, "repository", None)
    if not owning(ctx) or vault is None or repository is None:
        return CV.NO_CHECK
    admin = CV.open_administration(repository)
    if admin is None:
        return CV.NO_CHECK
    from learnloop.intent.inline_administration import host_places, mark_released

    view = CV.view(vault, repository, covered=covered_for(vault, repository), host_places=host_places, admin=admin)
    if view.state == CV.PRACTICE:
        # The first time it is found no longer cold, whatever the cause, the release is written: it never locks again.
        mark_released(vault, repository, admin)
    return view


def closed(view: Any) -> SidecarError:
    return SidecarError(CHECK_OPEN, CLOSED_MESSAGE, retryable=False,
                        details={"administration_token": view.administration_token, "closed": True})


def door(name: str, handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    """``handler`` behind the check's door (module docstring)."""

    kind = ("book" if name in BOOK else "granted" if name in GRANTED else "compare" if name in COMPARE
            else "closed" if name in CLOSED else None)
    if kind is None:
        return handler

    @functools.wraps(handler)
    def guarded(ctx: Any, params: Any) -> Any:
        view = current_view(ctx)
        if not view.cold:
            return handler(ctx, params)
        repository = getattr(ctx, "repository", None)
        if kind == "book":
            reply = handler(ctx, params)
            return veil_search(view, reply, repository) if name.startswith("search.") else veil_passages(view, reply)
        if kind == "granted":
            return veil_granted(view, handler(ctx, params), repository)
        if kind == "compare":
            return veil_compare(view, handler(ctx, params))
        raise closed(view)

    guarded.check_door = kind  # type: ignore[attr-defined]
    return guarded


# -- what a cold check's replies send ---------------------------------------------------------------------------

def _blank_passage(node: Mapping[str, Any]) -> dict[str, Any]:
    out = dict(node)
    for key in PASSAGE_TEXT_KEYS:
        if key in out:
            out[key] = ""
    for key in PASSAGE_LIST_KEYS:
        if key in out:
            out[key] = []
    out["checkHidden"] = True
    return out


def veil_passages(view: Any, reply: Any, extraction_id: str | None = None) -> Any:
    """``reply`` with every passage the check's view hides replaced by its placeholder: a mapping naming a ``spanId``
    and carrying words keeps its place and its ids, and sends no words, math or media. The reading is the nearest
    ``extractionId`` above it."""

    if isinstance(reply, Mapping):
        extraction = str(reply.get("extractionId") or reply.get("bookExtractionId") or extraction_id or "")
        span_id = reply.get("spanId")
        carries = any(key in reply for key in (*PASSAGE_TEXT_KEYS, *PASSAGE_LIST_KEYS))
        if span_id and carries and view.passage_hidden(extraction, str(span_id)):
            return _blank_passage(reply)
        return {key: veil_passages(view, value, extraction) for key, value in reply.items()}
    if isinstance(reply, list):
        return [veil_passages(view, value, extraction_id) for value in reply]
    return reply


def veil_search(view: Any, reply: Any, repository: Any = None) -> Any:
    """A search reply while the check is cold: a book's row as sent, a passage row as :func:`veil_passages` decides
    it, and a row of the learner's own (a note, a gap, a pad block, a thread, an exchange, a lesson) with its words
    empty unless an opening measured exactly them."""

    if isinstance(reply, Mapping):
        if isinstance(reply.get("rows"), list):
            group = str(reply.get("group") or "")
            return {**{key: veil_search(view, value, repository) for key, value in reply.items() if key != "rows"},
                    "rows": [_search_row(view, row, repository, group) for row in reply["rows"]]}
        return {key: veil_search(view, value, repository) for key, value in reply.items()}
    if isinstance(reply, list):
        return [veil_search(view, value, repository) for value in reply]
    return reply


def _search_row(view: Any, row: Any, repository: Any, group: str) -> Any:
    if not isinstance(row, Mapping):
        return row
    if group in BOOK_GROUPS:
        return veil_passages(view, row)
    if _granted_row(view, row, repository):
        return dict(row)
    return {**{key: ("" if isinstance(value, str) and not _structural(key) else value) for key, value in row.items()},
            "checkHidden": True}


def _structural(key: str) -> bool:
    return key.endswith("Id") or key.endswith("Kind") or key in ROW_STRUCTURE


def _granted_row(view: Any, row: Mapping[str, Any], repository: Any) -> bool:
    """A learner's row whose words an opening measured: its pad block's current body or its exchange's question and
    answer, compared by digest with the grant."""

    if repository is None:
        return False
    from learnloop.db.stores import pad_reads
    from learnloop.intent.check_view import digest, earlier_bodies, exchange_text

    with repository.connection() as connection:
        if row.get("blockId"):
            head = pad_reads.head(connection, str(row["blockId"]))
            if head is None:
                return False
            body = str(head.get("body_md") or "")
            return view.block_shown(str(row["blockId"]), body,
                                    earlier_bodies(repository, view.pad_versions_through, [body]),
                                    str(head.get("provenance") or "") or None)
        event_id = row.get("questionEventId")
        if event_id:
            found = connection.execute("SELECT question_md, answer_md FROM question_events WHERE id = ?",
                                       (str(event_id),)).fetchone()
            return found is not None and (str(event_id), digest(exchange_text(found[0], found[1]))) \
                in view.grants.exchanges
    return False


def veil_granted(view: Any, reply: Any, repository: Any = None) -> Any:
    """``reply`` with every pad block the check's view does not show reduced to its place: it keeps its id, kind and
    position (no words, payload or provenance; an anchor drawn on it loses its stored JSON, which may quote what it
    was drawn on). A block's words are held when they were already in a pad when the check began."""

    from learnloop.intent.check_view import earlier_bodies

    bodies = _bodies(reply)
    earlier = earlier_bodies(repository, view.pad_versions_through, bodies) if repository is not None else set(bodies)
    hidden: set[str] = set()
    out = _veil_granted(view, reply, hidden, earlier, _provenances(repository, reply))
    return _anchors_of(out, hidden) if hidden else out


def _bodies(reply: Any) -> list[str]:
    if isinstance(reply, Mapping):
        if "blockId" in reply and "bodyMd" in reply:
            return [str(reply.get("bodyMd") or "")]
        return [body for value in reply.values() for body in _bodies(value)]
    if isinstance(reply, list):
        return [body for value in reply for body in _bodies(value)]
    return []


def _provenances(repository: Any, reply: Any) -> dict[str, str]:
    """Who wrote each version whose words a ``pad.get`` reply sends (``pad_block_versions.provenance``, by version
    id; a synced copy's is its canonical block's head)."""

    versions = sorted(set(_head_versions(reply)))
    if repository is None or not versions:
        return {}
    marks = ",".join("?" for _ in versions)
    with repository.connection() as connection:
        rows = connection.execute(f"SELECT version_id, provenance FROM pad_block_versions WHERE version_id IN ({marks})",
                                  versions).fetchall()
    return {str(row[0]): str(row[1] or "") for row in rows}


def _body_version(block: Mapping[str, Any]) -> str:
    """The version whose words a ``pad.get`` block sends: a synced copy sends its canonical block's head (``pad_view``
    substitutes them), so it is judged by that version's writer, as the canonical block itself is."""

    payload = block.get("payload") if isinstance(block.get("payload"), Mapping) else {}
    return str(payload.get("canonical_head_version_id") or block.get("headVersionId") or "")


def _head_versions(reply: Any) -> list[str]:
    if isinstance(reply, Mapping):
        if "blockId" in reply and "bodyMd" in reply:
            return [_body_version(reply)] if _body_version(reply) else []
        return [version for value in reply.values() for version in _head_versions(value)]
    if isinstance(reply, list):
        return [version for value in reply for version in _head_versions(value)]
    return []


def _veil_granted(view: Any, reply: Any, hidden: set[str], earlier: set[str], provenances: Mapping[str, str]) -> Any:
    if isinstance(reply, Mapping):
        if "blockId" in reply and "bodyMd" in reply:
            provenance = provenances.get(_body_version(reply)) or None
            if view.block_shown(str(reply["blockId"]), reply.get("bodyMd"), earlier, provenance):
                return dict(reply)
            hidden.add(str(reply["blockId"]))
            kept = {key: value for key, value in reply.items()
                    if key in ("blockId", "headVersionId", "kind", "positionKey", "day", "createdAt", "updatedAt")}
            return {**kept, "bodyMd": "", "payload": {}, "checkHidden": True}
        return {key: _veil_granted(view, value, hidden, earlier, provenances) for key, value in reply.items()}
    if isinstance(reply, list):
        return [_veil_granted(view, value, hidden, earlier, provenances) for value in reply]
    return reply


def veil_compare(view: Any, reply: Any) -> Any:
    """``reply`` with every comparison table's payload veiled for the passages the check's view holds (the table's
    own rule, ``compare_table.veil_compare_table_for_check``, given the held passages its cells name)."""

    from learnloop.pads.compare_table import veil_compare_table_for_check

    if isinstance(reply, Mapping):
        if isinstance(reply.get("columns"), list):
            held = [place for place in _places(reply) if view.passage_hidden(*place)]
            return veil_compare_table_for_check(reply, held) if held else dict(reply)
        return {key: veil_compare(view, value) for key, value in reply.items()}
    if isinstance(reply, list):
        return [veil_compare(view, value) for value in reply]
    return reply


def _places(payload: Mapping[str, Any]) -> set[tuple[str, str]]:
    """Every (reading, passage) a table's source cells quote: a cell's own reading, else its column's (a table's
    payload is sent as stored, with snake_case keys)."""

    columns = {str(col.get("col_id") or ""): str(col.get("extraction_id") or "")
               for col in payload.get("columns") or () if isinstance(col, Mapping)}
    found: set[tuple[str, str]] = set()
    for row in payload.get("rows") or ():
        cells = row.get("cells") if isinstance(row, Mapping) else None
        for col_id, cell in (cells.items() if isinstance(cells, Mapping) else ()):
            if isinstance(cell, Mapping) and cell.get("span_id"):
                extraction = str(cell.get("extraction_id") or columns.get(str(col_id), "") or "")
                if extraction:
                    found.add((extraction, str(cell["span_id"])))
    return found


def _anchors_of(reply: Any, hidden: set[str]) -> Any:
    if isinstance(reply, Mapping):
        if "anchor" in reply and str(reply.get("blockId") or "") in hidden:
            return {**dict(reply), "anchor": {}}
        return {key: _anchors_of(value, hidden) for key, value in reply.items()}
    if isinstance(reply, list):
        return [_anchors_of(value, hidden) for value in reply]
    return reply


__all__ = ["BOOK", "CHECK_OPEN", "CLOSED", "COMPARE", "GRANTED", "OPEN", "closed", "covered_for", "current_view", "door",
           "owning", "veil_compare", "veil_granted", "veil_passages", "veil_search"]
