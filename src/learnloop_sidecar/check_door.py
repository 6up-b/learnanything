"""The desktop's door while an inline check is open on it and its answer can still be cold
(``learnloop.intent.check_view``).

An inline check is begun only on the desktop (its RPCs are desktop-only), and only the desktop's desks hid content
before this door existed. So the door acts only on the device that owns the open administration: a request with no
remote origin (the desktop sidecar). The phone host and any other remote origin answer exactly as they did: only
the check's own conflict rules for its candidate items apply there. The CLI, the TUI and MCP do not dispatch through
the sidecar's registry and are not covered.

On the owning device, ``registry.method`` runs :func:`door` around every registered method, inside the held-item door
(a held item is refused in its own words first). Every method is classified explicitly, and only reads of desk content
are acted on:

* :data:`BOOK`: a read that sends book or transcript passages; a passage in the check's give-away set is replaced by a
  placeholder that keeps its place (``checkHidden``) and sends no words, assets or math, unless it was opened; search
  rows that are not a book's passages keep every field and send no words unless an opening measured them;
* :data:`GRANTED`: ``pad.get``: the pad's structure, and words only for a block an opening measured or one the
  learner wrote through ``pad.apply`` during this check;
* :data:`CLOSED`: every other read of desk content (threads, the companion's exchanges, notes, compare tables, lesson
  content, figures' text, ink transcriptions, other books' passages): refused, ``check_open``;
* :data:`OPEN` (``check_door_open``): everything else (Today, practice, drafts and submits, sessions, settings,
  ingestion, jobs, polling, cancellation, the app's lifecycle) answers as always.

A method in no class answers as always at runtime; ``tests/test_check_open_door_census.py`` fails until it is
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

#: Reads of desk content the owning device refuses while the check is cold, each with what it would send.
CLOSED: dict[str, str] = {
    # Pads' words outside ``pad.get``: lists with first lines, gutter proposals, the drain, carried questions,
    # comparison tables, exports, lenses and salience.
    "pad.list": "each pad's first line", "pad.proposals": "proposals built from a pad's words",
    "pad.drain": "what each pad holds", "carried.list": "carried questions",
    "pad.compare_table.create_from_compare": "a comparison table's cells",
    "pad.compare_table.add_source": "a comparison table's cells", "pad.compare_table.add_row": "a comparison table's cells",
    "pad.compare_table.refresh_cell": "a comparison table's cells", "pad.export_markdown": "a pad's words",
    "pad.lens.list": "a pad's words through a lens", "pad.lens.detect_patterns": "a pad's words through a lens",
    "pad.salience.list": "a pad's salient lines",
    # Threads and the companion's exchanges.
    "companion.history": "tutor exchanges", "companion.ask_job": "a tutor answer as it arrives",
    "reader.ask_history": "tutor exchanges", "get_tutor_transcript": "tutor exchanges",
    "list_question_queue": "questions and answers",
    # Notes.
    "reader.source_annotations": "margin notes", "reader.annotation_history": "margin notes",
    "notes.path": "notes", "notes.marks": "notes beside passages", "notes.passages": "notes' passages",
    "notes.search": "notes", "notes.hidden": "notes", "read_vault_file": "a vault file (notes included)",
    "passage.union_range": "everything tied to a passage (notes, exchanges, pad lines)",
    "passage.knows": "everything tied to a passage", "passage.promoted": "other books' passages",
    "passage.promoted_job": "other books' passages",
    # Book passages outside the veiled reads.
    "get_span_view": "a passage and its neighbours", "reader.block_original_region": "a passage as printed",
    "reader.side_by_side_section": "another section's passages", "reader.search_sources": "passage snippets",
    "find_sources": "passage snippets", "compare_sources": "passages compared",
    "reader.correspondents": "other books' treatment", "reader.correspondent_peek": "another book's passage",
    "source.flow.get_symbols": "a reading's symbols", "source.flow.symbol_job": "a reading's symbols",
    "source.flow.section_bridge": "a section's bridge", "source.flow.fluid_peek": "a passage peeked",
    "source.flow.skim_facets": "a section skimmed", "chapters.list": "a video's chapters",
    "chapters.job": "a video's chapters", "reader.recap": "what was read", "reader.wrap_up": "what was read",
    # Answers built from the library's passages.
    "reader.library_job": "a library answer", "reader.library_ask": "a library answer",
    "reader.library_ask_notes": "a library answer", "reader.library_ask_tutor": "a library answer",
    "reader.library_compare": "a library comparison", "reader.kept_comparisons": "kept comparisons",
    "reader.library_compare_reopen": "a kept comparison",
    # Lesson content and figures' text.
    "lesson.view": "a lesson", "lesson.list": "lessons", "lesson.activity": "a lesson's activity",
    "lesson.open_lessons": "open lessons", "reader.figures": "figures and their explanations",
    "reader.figure_job": "a figure and its explanation", "reader.figure_explain": "a figure's explanation",
    "figure.open": "a figure",
    # Ink: the strokes' transcriptions.
    "ink.list": "ink and its transcriptions", "ink.transcribe_job": "a transcription",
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
    from learnloop.intent.inline_administration import host_places

    return CV.view(vault, repository, covered=covered_for(vault, repository), host_places=host_places, admin=admin)


def closed(view: Any) -> SidecarError:
    return SidecarError(CHECK_OPEN, CLOSED_MESSAGE, retryable=False,
                        details={"administration_token": view.administration_token, "closed": True})


def door(name: str, handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    """``handler`` behind the check's door (module docstring)."""

    if name == "pad.apply":
        return _authoring(handler)
    if name not in BOOK and name not in GRANTED and name not in CLOSED:
        return handler

    @functools.wraps(handler)
    def guarded(ctx: Any, params: Any) -> Any:
        view = current_view(ctx)
        if not view.cold:
            return handler(ctx, params)
        if name in BOOK:
            if name.startswith("search."):
                return veil_search(view, handler(ctx, params), getattr(ctx, "repository", None))
            return veil_passages(view, handler(ctx, params))
        if name in GRANTED:
            return veil_granted(view, handler(ctx, params))
        raise closed(view)

    guarded.check_door = "book" if name in BOOK else "granted" if name in GRANTED else "closed"  # type: ignore[attr-defined]
    return guarded


def _authoring(handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    """``pad.apply`` answers as always; on the owning device while a check is cold, the versions it wrote with the
    learner's own words (an inserted or edited text body) are recorded on the administration, so ``pad.get`` shows
    them. Nothing else counts as the learner's words now: a move, an inherited payload, a transcription or any write
    of LearnLoop's own."""

    @functools.wraps(handler)
    def authoring(ctx: Any, params: Any) -> Any:
        reply = handler(ctx, params)
        view = current_view(ctx)
        if view.cold:
            written = _written_versions(params, reply)
            if written:
                from learnloop.intent.inline_administration import note_authored

                note_authored(ctx.repository, token=str(view.administration_token), versions=written)
        return reply

    authoring.check_door = "authoring"  # type: ignore[attr-defined]
    return authoring


def _written_versions(params: Any, reply: Any) -> list[list[str]]:
    """The (block, version) pairs this batch wrote with words the learner typed: an accepted insert or edit of a
    text body (``body_md`` given)."""

    results = list((reply or {}).get("results") or ())
    out: list[list[str]] = []
    for index, op in enumerate(getattr(params, "ops", None) or ()):
        if getattr(op, "op", None) not in ("insert_block", "edit_block") or getattr(op, "body_md", None) is None:
            continue
        result = results[index] if index < len(results) and isinstance(results[index], Mapping) else {}
        if result.get("status") != "ok":
            continue
        version = result.get("headVersionId") or result.get("head_version_id") or getattr(op, "version_id", None)
        if version:
            out.append([str(op.block_id), str(version)])
    return out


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
    from learnloop.intent.check_view import digest, exchange_text

    with repository.connection() as connection:
        if row.get("blockId"):
            head = pad_reads.head(connection, str(row["blockId"]))
            return head is not None and view.block_shown(str(row["blockId"]), str(head.get("version_id") or ""),
                                                         head.get("body_md"))
        event_id = row.get("questionEventId")
        if event_id:
            found = connection.execute("SELECT question_md, answer_md FROM question_events WHERE id = ?",
                                       (str(event_id),)).fetchone()
            return found is not None and (str(event_id), digest(exchange_text(found[0], found[1]))) \
                in view.grants.exchanges
    return False


def veil_granted(view: Any, reply: Any) -> Any:
    """``reply`` with every pad block the check's view does not show reduced to its place: it keeps its id, kind and
    position (no words, payload or provenance; an anchor drawn on it loses its stored JSON, which may quote what it
    was drawn on)."""

    hidden: set[str] = set()
    out = _veil_granted(view, reply, hidden)
    return _anchors_of(out, hidden) if hidden else out


def _veil_granted(view: Any, reply: Any, hidden: set[str]) -> Any:
    if isinstance(reply, Mapping):
        if "blockId" in reply and "bodyMd" in reply:
            if view.block_shown(str(reply["blockId"]), str(reply.get("headVersionId") or ""), reply.get("bodyMd")):
                return dict(reply)
            hidden.add(str(reply["blockId"]))
            kept = {key: value for key, value in reply.items()
                    if key in ("blockId", "headVersionId", "kind", "positionKey", "day", "createdAt", "updatedAt")}
            return {**kept, "bodyMd": "", "payload": {}, "checkHidden": True}
        return {key: _veil_granted(view, value, hidden) for key, value in reply.items()}
    if isinstance(reply, list):
        return [_veil_granted(view, value, hidden) for value in reply]
    return reply


def _anchors_of(reply: Any, hidden: set[str]) -> Any:
    if isinstance(reply, Mapping):
        if "anchor" in reply and str(reply.get("blockId") or "") in hidden:
            return {**dict(reply), "anchor": {}}
        return {key: _anchors_of(value, hidden) for key, value in reply.items()}
    if isinstance(reply, list):
        return [_anchors_of(value, hidden) for value in reply]
    return reply


__all__ = ["BOOK", "CHECK_OPEN", "CLOSED", "GRANTED", "OPEN", "closed", "owning", "covered_for", "current_view", "door",
           "veil_granted", "veil_passages"]
