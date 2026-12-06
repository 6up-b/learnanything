"""The desktop's door while an inline check is open on it and its answer can still be cold
(``learnloop.intent.check_view``).

An inline check is begun only on the desktop (its RPCs are desktop-only), and only the desktop's desks held content
before this door existed. So the door acts only on requests with no remote origin (the desktop sidecar). The phone
host and any other remote origin answer exactly as before. The CLI, the TUI and MCP do not dispatch through the
sidecar's registry and are not covered.

On the desktop it acts on the surfaces below; the client's own hold keeps covering every other one on screen, as it
did:

* :data:`BOOK`: the reads that send book or transcript passages: a passage in the give-away set is a placeholder that
  keeps its place (``checkHidden``) and sends no words, assets or math, unless opened; search rows of the learner's
  own keep every field and send no words unless an opening measured them;
* :data:`GRANTED`: ``pad.get``: words that were already in a pad when the check began are held (a move or a copy of
  them too), and so are new words the learner did not write (a transcription or a copied reply landing after the
  begin), unless an opening measured exactly them; words the learner wrote since show;
* :data:`COMPARE`: the comparison-table RPCs: a cell quoting a held passage is veiled by the check's give-away set,
  whatever the desks reported;
* :data:`WITHHELD`: reads of what is not a book's own text (threads, notes, what a model drew out of a book, a
  video's chapters): always answered, ids, places and statuses kept, no words unless an opening measured exactly
  them; the desks read them again when the read epoch moves;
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
    # Each block's geometry rides with its extraction text. The pages themselves come from the host's original-file
    # protocol, by the file name this read sends: a reading with a held passage is sent without it.
    "reader.pdf_view": "an original's blocks (geometry and extraction text) and its file name",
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

#: Reads of what is not a book's own text: the learner's exchanges and notes, what a model drew out of a book, a
#: video's chapters. While the check is cold they always answer, every id, kind, place and status kept, and send no
#: words: never refused, so a window keeps its place and a poll keeps settling. The desks read them again when an
#: opening or the answer moves the read epoch. Opening one costs what it cost before this door (a thread, a note or a
#: window's other parts are unmeasured; a named exchange is measured, and its measured words are then sent).
WITHHELD: dict[str, str] = {
    "reader.ask_history": "Reader exchanges: a thread window, a book's rail of questions",
    "reader.source_objects": "what a model drew out of a book: quotes and synthesized content",
    "reader.source_annotations": "notes on a book (their words) and highlights (a held passage's quote)",
    "chapters.list": "a video's chapters (their titles and topics)",
    "chapters.job": "a chapter suggestion's chapters (its status is always sent)",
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


def kind_of(name: str) -> str | None:
    """The door's class of a method (None: answers as always)."""

    return ("book" if name in BOOK else "granted" if name in GRANTED else "compare" if name in COMPARE
            else "withheld" if name in WITHHELD else "closed" if name in CLOSED else None)


def closed(view: Any) -> SidecarError:
    return SidecarError(CHECK_OPEN, CLOSED_MESSAGE, retryable=False,
                        details={"administration_token": view.administration_token, "closed": True})


def door(name: str, handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    """``handler`` behind the check's door (module docstring)."""

    kind = kind_of(name)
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
            if name.startswith("search."):
                return veil_search(view, reply, repository)
            veiled = veil_passages(view, reply)
            if name == "reader.follow_along":
                return _each(veiled, _is_chapter, _chapter)
            return close_original(view, veiled, repository) if name == "reader.pdf_view" else veiled
        if kind == "withheld":
            return withhold(name, view, handler(ctx, params), repository, getattr(params, "extraction_id", None))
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


def close_original(view: Any, reply: Any, repository: Any = None) -> Any:
    """``reader.pdf_view`` while cold: the original's file name is the only way to its pages (the host serves an
    original by that content-addressed name alone), so a reading with a held passage anywhere (its pages show it, with
    page geometry or without), or one the server cannot place yet, is sent without it (``originalClosed``): its pages
    are not served until the check releases them. A reading with nothing held keeps it."""

    if not isinstance(reply, Mapping) or not reply.get("fileName"):
        return reply
    extraction = str(reply.get("extractionId") or "")
    spans = {str(entry["spanId"]) for key in ("blocks", "pageSpans") for entry in reply.get(key) or ()
             if isinstance(entry, Mapping) and entry.get("spanId")}
    placeholder = any(isinstance(entry, Mapping) and entry.get("checkHidden") for entry in reply.get("blocks") or ())
    if extraction and repository is not None:
        spans.update(str(span) for span in repository.block_content_hashes(extraction))
    held = not extraction or placeholder or any(view.passage_hidden(extraction, span) for span in sorted(spans))
    return {**dict(reply), "fileName": None, "originalClosed": True} if held else reply


def withhold(name: str, view: Any, reply: Any, repository: Any = None, extraction_id: str | None = None) -> Any:
    """A :data:`WITHHELD` read's reply while the check is cold (``extraction_id``: the reading it was asked about)."""

    if name == "reader.ask_history":
        granted = _granted_exchanges(view, repository)
        return _each(reply, lambda node: "eventId" in node and "answerMd" in node,
                     lambda node: _exchange(node, granted))
    if name == "reader.source_objects":
        return _each(reply, lambda node: "object" in node and "version" in node, _source_object)
    if name in ("chapters.list", "chapters.job"):
        return _each(reply, _is_chapter, _chapter)
    if name == "reader.source_annotations":
        return _each(reply, lambda node: "annotation" in node and "segments" in node,
                     lambda node: _annotation(view, node, extraction_id))
    return reply


def _each(reply: Any, match: Callable[[Mapping[str, Any]], bool],
          project: Callable[[Mapping[str, Any]], Any]) -> Any:
    """``reply`` with every mapping ``match`` names replaced by ``project`` of it (no deeper look inside one)."""

    if isinstance(reply, Mapping):
        if match(reply):
            return project(reply)
        return {key: _each(value, match, project) for key, value in reply.items()}
    if isinstance(reply, list):
        return [_each(value, match, project) for value in reply]
    return reply


def _granted_exchanges(view: Any, repository: Any) -> set[str]:
    """The exchanges (question event ids) whose stored words an opening measured exactly as they are now."""

    if repository is None or not view.grants.exchanges:
        return set()
    from learnloop.intent.check_view import digest, exchange_text

    ids = sorted({event_id for event_id, _digest in view.grants.exchanges})
    marks = ",".join("?" for _ in ids)
    with repository.connection() as connection:
        rows = connection.execute(f"SELECT id, question_md, answer_md FROM question_events WHERE id IN ({marks})",
                                  ids).fetchall()
    return {str(row[0]) for row in rows if (str(row[0]), digest(exchange_text(row[1], row[2]))) in view.grants.exchanges}


def _exchange(node: Mapping[str, Any], granted: set[str]) -> dict[str, Any]:
    """A Reader exchange: its words only when an opening measured exactly them (the companion's named exchanges);
    else its place in the thread and its ids, so the thread keeps its shape."""

    if str(node.get("questionEventId") or "") in granted or str(node.get("eventId") or "") in granted:
        return dict(node)
    out = {key: value for key, value in node.items() if key != "tutor"}
    out.update(questionMd="", answerMd="", citations=[], checkHidden=True)
    for key in ("selectionQuoteMd", "selectionSourceQuoteMd"):
        if out.get(key):
            out[key] = ""
    return out


def _is_chapter(node: Mapping[str, Any]) -> bool:
    return "chapterId" in node and "title" in node


def _chapter(node: Mapping[str, Any]) -> dict[str, Any]:
    """A video's chapter: its id, times and state (the track's ticks and the minimap); no title, and its topics by id
    only (a model's words about what the video says)."""

    topics = [{**dict(topic), "title": ""} if isinstance(topic, Mapping) else topic
              for topic in node.get("learningObjects") or ()]
    return {**dict(node), "title": "", **({"learningObjects": topics} if "learningObjects" in node else {}),
            "checkHidden": True}


def _source_object(node: Mapping[str, Any]) -> dict[str, Any]:
    """A source object: its id, type, status and the passages it cites; no quote, content or model record (its
    content is JSON text, sent as an empty object so a reader of it still parses)."""

    version = node.get("version")
    out = dict(node)
    if isinstance(version, Mapping):
        out["version"] = {**dict(version), "exactText": "", "contentJson": "{}", "modelProvenanceJson": None,
                          "checkHidden": True}
    out["citations"] = [{**dict(citation), "exactQuote": ""} if isinstance(citation, Mapping) else citation
                        for citation in node.get("citations") or ()]
    return out


#: An annotation segment's words: the passage it quotes and the words around it.
SEGMENT_TEXT_KEYS = ("exactQuote", "prefix", "suffix")


def _annotation(view: Any, node: Mapping[str, Any], extraction_id: str | None) -> dict[str, Any]:
    """A note or highlight on a book: its id, kind, anchor and placement kept (a highlight still lands); the note's
    words never sent (a note is closed while cold, as the owner ruled for notes); a segment's quote only when the
    passage it quotes is not held (the book veil's own rule); the raw selection judged on its own (``_quiet_selection``),
    since a capture whose quote was not found keeps it with no resolved segment at all."""

    anchor = node.get("anchor") if isinstance(node.get("anchor"), Mapping) else {}
    readings = {str(anchor.get("extractionId") or ""), str(extraction_id or "")} - {""}

    def held(segment: Any) -> bool:
        span = str(segment.get("spanId") or "") if isinstance(segment, Mapping) else ""
        return bool(span) and any(view.passage_hidden(reading, span) for reading in readings)

    def quiet(segment: Any) -> Any:
        if not held(segment):
            return segment
        return {**dict(segment), **{key: "" for key in SEGMENT_TEXT_KEYS if key in segment}}

    out = dict(node)
    version = node.get("version")
    if isinstance(version, Mapping):
        out["version"] = {**dict(version), **{key: "" for key in ("learnerText", "whatIThinkIsGoingOn")
                                              if version.get(key)}, "checkHidden": True}
    segments = list(node.get("segments") or ())
    out["segments"] = [quiet(segment) for segment in segments]
    if anchor and anchor.get("rawSelectionJson"):
        out["anchor"] = {**dict(anchor), "rawSelectionJson": _quiet_selection(view, anchor["rawSelectionJson"], readings)}
    placement = node.get("placement")
    if isinstance(placement, Mapping) and isinstance(placement.get("segments"), list):
        out["placement"] = {**dict(placement), "segments": [quiet(segment) for segment in placement["segments"]]}
    return out


#: A raw selection node's keys that carry no words (where it is, never what it says).
SELECTION_PLACE_KEYS = ("spanId", "span_id", "extractionId", "extraction_id", "kind")


def _quiet_selection(view: Any, raw: Any, readings: set[str]) -> str:
    """An annotation's raw selection (JSON text, as the learner's selection sent it) with words kept only where the
    passage they come from is positively established as not held: a node naming its passage, in a known reading, that
    the check's view does not hold. A node with no passage, no known reading or a held passage keeps its place and no
    words; the selection's own words (outside its nodes) are kept only when every node's are. Unreadable: an empty
    object (a reader of it still parses)."""

    import json

    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return "{}"
    if not isinstance(data, Mapping):
        return "{}"
    top = str(data.get("extractionId") or data.get("extraction_id") or "")
    nodes = [node for node in data.get("nodes") or () if isinstance(node, Mapping)] \
        if isinstance(data.get("nodes"), list) else []

    def shown(node: Mapping[str, Any]) -> bool:
        span = str(node.get("spanId") or node.get("span_id") or "")
        reading = str(node.get("extractionId") or node.get("extraction_id") or top or "")
        places = {reading} if reading else set(readings)
        return bool(span) and bool(places) and not any(view.passage_hidden(place, span) for place in places)

    def quiet(node: Mapping[str, Any]) -> dict[str, Any]:
        return {key: ("" if isinstance(value, str) and key not in SELECTION_PLACE_KEYS else value)
                for key, value in node.items()}

    every = bool(nodes) and all(shown(node) for node in nodes)
    out = {key: (value if every or not isinstance(value, str) or key in SELECTION_PLACE_KEYS else "")
           for key, value in data.items() if key != "nodes"}
    if "nodes" in data:
        out["nodes"] = [dict(node) if shown(node) else quiet(node) for node in nodes]
    return json.dumps(out)


def _anchors_of(reply: Any, hidden: set[str]) -> Any:
    if isinstance(reply, Mapping):
        if "anchor" in reply and str(reply.get("blockId") or "") in hidden:
            return {**dict(reply), "anchor": {}}
        return {key: _anchors_of(value, hidden) for key, value in reply.items()}
    if isinstance(reply, list):
        return [_anchors_of(value, hidden) for value in reply]
    return reply


__all__ = ["BOOK", "CHECK_OPEN", "CLOSED", "COMPARE", "GRANTED", "OPEN", "WITHHELD", "close_original", "closed",
           "covered_for", "current_view", "door", "kind_of", "owning", "veil_compare", "veil_granted", "veil_passages",
           "veil_search", "withhold"]
