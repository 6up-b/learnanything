"""The sidecar's door while an inline check is open and its answer can still be cold (``learnloop.intent.check_view``).

``registry.method`` runs :func:`door` around every registered method, inside the held-item door (an exam item or a
delayed check is refused as before, with its own words). Every method is in exactly one class:

* :data:`OPEN`: answers as always, with the reason it sends nothing a check's answer could be read from;
* :data:`BOOK`: a read that sends book passages; while the check is cold a passage in its give-away set is replaced by
  a placeholder that keeps its place (``checkHidden``) and sends no words, assets or math, unless it was opened;
* :data:`GRANTED`: a read of a closed surface whose openings are measured (a pad's text blocks); while the check is
  cold it sends the surface's structure (ids, kinds, order) and only the words an opening measured, or the learner
  wrote during the check;
* every other method is closed while the check is cold: refused, ``check_open``.

A method added later is in no class, so it is closed while a check is cold and ``tests/test_check_open_door_census.py``
fails until someone classifies it. When no administration is open, or its answer can no longer be cold, the door
does nothing: every method answers as always.
"""
from __future__ import annotations

import functools
from collections.abc import Callable, Mapping
from typing import Any

from learnloop_sidecar.errors import SidecarError

#: The refusal's code (the one the job doors already use, so a client has one word for it).
CHECK_OPEN = "check_open"
CLOSED_MESSAGE = "This is closed while you answer your check."

#: Methods that answer as always while a check is cold, each with why nothing in its reply gives an answer away.
OPEN: dict[str, str] = {
    # The check's own protocol (its card is the cold presentation; its veils are what this door also applies).
    "checks.due_for": "opaque handles only", "check.begin_inline": "the check's own protocol",
    "check.protect_more": "the check's own protocol", "check.expose": "the check's own protocol (an opening)",
    "check.submit_inline": "the check's own protocol", "check.abandon_inline": "the check's own protocol (not now)",
    "check.open_inline": "the check's own protocol (the restart read)",
    # The app's lifecycle, health and settings: no learning content.
    "initialize": "the app's lifecycle", "shutdown": "the app's lifecycle", "rpc.ping": "the app's lifecycle",
    "load_vault": "the app's lifecycle", "reload_vault": "the app's lifecycle",
    "refresh_vault_files": "the app's lifecycle", "get_runtime_health": "health", "get_config": "configuration",
    "get_review_counts": "counts", "get_queue_revision": "a revision number",
    "get_settings": "settings", "update_ai_settings": "settings", "update_ingest_settings": "settings",
    "detect_provider_capabilities": "settings", "update_provider_modalities": "settings",
    "set_transcription_api_key": "settings", "set_text_recognition_api_key": "settings",
    "set_openrouter_api_key": "settings", "update_animation_settings": "settings", "set_grading_provider": "settings",
    "chatgpt_plan_status": "the plan's sign-in", "chatgpt_plan_signin_start": "the plan's sign-in",
    "chatgpt_plan_signin_cancel": "the plan's sign-in", "chatgpt_plan_signout": "the plan's sign-in",
    "chatgpt_plan_acknowledge_welcome": "the plan's sign-in", "chatgpt_plan_resume": "the plan's sign-in",
    "ai_use_fallback": "the plan's sign-in",
    # The practice session's bookkeeping: ids, counts and times (the check's answer is recorded on one).
    "start_session": "session bookkeeping", "adopt_session": "session bookkeeping", "get_session": "session bookkeeping",
    "update_session_checkpoint": "session bookkeeping", "clear_session_checkpoint": "session bookkeeping",
    "end_session": "session bookkeeping", "record_ask_availability": "records the help panel's state",
    # "Not right now" on an item stays as it is: a deferral, with no content in its reply.
    "practice.defer_not_now": "a deferral",
    # The desks' layout: window kinds and heads (a window head shows a kind or a book's name; a learner-authored pad
    # title is the learner's own and accepted), the running pads' ids.
    "desk.state": "the desks' layout", "desk.apply": "the desks' layout",
    "desk.set_posture": "a posture setting", "goal.set_posture": "a posture setting",
    # The goal band and lens mask the begun check's learning object themselves (``goal_lens.masked_checks``).
    "goal.band": "masks the begun check itself", "goal.lens": "masks the begun check itself",
    "goal.choices": "masks the begun check itself",
    # The library's books by name (a source window's head shows its book's name).
    "get_source_library": "book names", "reader.saved_place": "a place (ids)",
    # Writes of the learner's own work: the reply echoes what was written.
    "pad.apply": "the learner's own words, as written", "ink.save": "the learner's own strokes",
    "ink.erase": "the learner's own strokes", "reader.log_activity": "records reading activity",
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
#: What a search row the check holds keeps: where it opens, never its words.
SEARCH_KEEP = ("ref", "target", "byMeaning", "kind", "noteKind", "noteKey", "noteRefKind", "padId", "blockId",
               "eventId", "questionEventId", "lessonId", "extractionId", "spanId", "sourceId", "sourceTitle", "page",
               "capturedOn", "deskId")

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


def current_view(ctx: Any) -> Any:
    """The check's view for this request (``check_view.NO_CHECK`` with no vault, no table or no open check)."""

    from learnloop.intent import check_view as CV

    vault, repository = getattr(ctx, "vault", None), getattr(ctx, "repository", None)
    if vault is None or repository is None:
        return CV.NO_CHECK
    admin = CV.open_administration(repository)
    if admin is None:
        return CV.NO_CHECK
    return CV.view(vault, repository, covered=covered_for(vault, repository), admin=admin)


def closed(view: Any) -> SidecarError:
    return SidecarError(CHECK_OPEN, CLOSED_MESSAGE, retryable=False,
                        details={"administration_token": view.administration_token, "closed": True})


def door(name: str, handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    """``handler`` behind the check's door (module docstring)."""

    if name in OPEN:
        return handler

    @functools.wraps(handler)
    def guarded(ctx: Any, params: Any) -> Any:
        view = current_view(ctx)
        if not view.cold:
            return handler(ctx, params)
        if name in BOOK:
            veil = veil_search if name.startswith("search.") else veil_passages
            return veil(view, handler(ctx, params))
        if name in GRANTED:
            return veil_granted(view, handler(ctx, params))
        raise closed(view)

    guarded.check_door = "book" if name in BOOK else "granted" if name in GRANTED else "closed"  # type: ignore[attr-defined]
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


def veil_search(view: Any, reply: Any) -> Any:
    """A search reply while the check is cold: in every group's ``rows``, a passage row as :func:`veil_passages`
    decides it, every other row (anything that is not a book's own passage) reduced to where it opens."""

    if isinstance(reply, Mapping):
        return {key: ([_search_row(view, row) for row in value] if key == "rows" and isinstance(value, list)
                      else veil_search(view, value)) for key, value in reply.items()}
    if isinstance(reply, list):
        return [veil_search(view, value) for value in reply]
    return reply


def _search_row(view: Any, row: Any) -> Any:
    if not isinstance(row, Mapping):
        return row
    learner = any(key in row for key in ("noteKey", "padId", "blockId", "eventId", "questionEventId", "lessonId",
                                         "exchangeId"))
    if row.get("spanId") and row.get("extractionId") and not learner:
        return veil_passages(view, row)
    return {**{key: row[key] for key in SEARCH_KEEP if key in row}, "snippet": "", "checkHidden": True}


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
            if view.block_shown(str(reply["blockId"]), reply.get("bodyMd"), reply.get("updatedAt")):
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


def classes() -> dict[str, str]:
    """Every registered method's class while a check is cold: ``open``, ``book``, ``granted`` or ``closed``."""

    from learnloop_sidecar.registry import METHOD_REGISTRY

    return {name: ("open" if name in OPEN else "book" if name in BOOK else "granted" if name in GRANTED else "closed")
            for name in METHOD_REGISTRY}


__all__ = ["BOOK", "CHECK_OPEN", "GRANTED", "OPEN", "classes", "closed", "covered_for", "current_view", "door",
           "veil_granted", "veil_passages"]
