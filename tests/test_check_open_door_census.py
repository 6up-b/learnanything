"""Census of the desktop's door while an inline check can still be answered cold (``learnloop_sidecar.check_door``).

* Every registered method is in exactly one explicit class: open, book (passages veiled), granted (a pad's
  structure and what an opening measured), compare (a table's cells), withheld (places and no words, never refused)
  or closed (refused). The expected set is the registry
  itself, never the classes' own default: a method added later fails here until someone classifies it (at runtime it
  answers as always).
* While a check is cold on the owning device, a closed method's handler never runs (a spy), and the door runs inside
  the held-item door.
* The methods that must stay usable while a check is cold (Today, practice on other items, drafts and submits,
  sessions, cancellation, polling) are open; a withheld read always answers (its handler runs).
* The reply sweep: with a check cold, no read the desks make returns a planted string from a give-away passage, a
  covered caption, a pad block, a compare cell or a Reader exchange.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from learnloop.intent import check_view as CV
from learnloop_sidecar import check_door as D
from learnloop_sidecar import handlers  # noqa: F401 - populates the registry
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.check_door_helpers import (BOOK, COVERED, HIDDEN, NOTE, PAD, PLAIN, VIDEO, WITHHELD_PLANTS, annotate,
                                      seed_chapter, seed_source_object, texts_of, veil_vault)

COLD = CV.CheckView(state=CV.COLD, administration_token="cad_census")
#: What must stay usable while a check is cold, on every device (the owner's rule: no extra strictness).
MUST_STAY_OPEN = (
    "get_daily_plan", "next_plan_item", "get_today_queue", "get_practice_item", "open_queue_item", "submit_attempt",
    "save_practice_draft", "recover_practice_submission", "submit_dont_know", "skip_practice_item",
    "practice.defer_not_now", "start_session", "adopt_session", "get_session", "update_session_checkpoint",
    "end_session", "load_vault", "get_settings", "cancel_ingest", "cancel_ingest_batch", "get_ingest_job",
    "companion.ask_cancel", "ink.transcribe_cancel", "reader.figure_job_cancel", "practice.cancel_hint",
    "workbench.cancel_help", "chapters.cancel", "reader.library_job_cancel", "passage.promoted_cancel",
    "check.begin_inline", "check.expose", "check.submit_inline", "check.abandon_inline", "check.open_inline",
    "checks.due_for", "desk.state", "desk.apply", "pad.apply", "ink.save",
    # Reads the client's own hold covers on screen, as before this door (the client rework moves them behind it), and
    # every job poll.
    "companion.history", "get_tutor_transcript", "lesson.view", "lesson.list",
    "notes.marks", "passage.union_range", "read_vault_file",
    "pad.list", "companion.ask_job", "ink.transcribe_job", "reader.figure_job",
    "reader.library_job",
)


def test_every_registered_method_is_in_exactly_one_explicit_class():
    classes = [set(D.OPEN), set(D.BOOK), set(D.GRANTED), set(D.COMPARE), set(D.WITHHELD), set(D.CLOSED)]
    for index, one in enumerate(classes):
        for other in classes[index + 1:]:
            assert one.isdisjoint(other), sorted(one & other)
    listed = set().union(*classes)
    assert sorted(set(METHOD_REGISTRY) - listed) == [], "classify each new method in check_door or check_door_open"
    assert sorted(listed - set(METHOD_REGISTRY)) == [], "a classified method is not registered"
    assert all(reason.strip() for reason in [*D.BOOK.values(), *D.GRANTED.values(), *D.COMPARE.values(),
                                             *D.WITHHELD.values(), *D.CLOSED.values()])


def test_what_must_stay_usable_while_a_check_is_cold_is_open():
    assert [name for name in MUST_STAY_OPEN if name not in D.OPEN] == []


def test_each_content_read_is_behind_the_door_and_an_unclassified_method_answers_as_always():
    for name, spec in METHOD_REGISTRY.items():
        door = getattr(spec.handler, "check_door", None)
        expected = ("book" if name in D.BOOK else "granted" if name in D.GRANTED else "compare" if name in D.COMPARE
                    else "withheld" if name in D.WITHHELD else "closed" if name in D.CLOSED else None)
        assert door == expected, name

    def handler(ctx, params):
        return {"ok": True}

    assert D.door("not.classified.anywhere", handler) is handler


def test_while_a_check_is_cold_a_closed_methods_handler_never_runs(monkeypatch):
    monkeypatch.setattr(D, "current_view", lambda ctx: COLD)
    ran: list[str] = []
    for name in D.CLOSED:
        def spy(ctx, params, name=name):
            ran.append(name)
            return {}

        with pytest.raises(SidecarError) as refused:
            D.door(name, spy)(SimpleNamespace(request_origin=None), SimpleNamespace())
        assert (refused.value.code, refused.value.details) == (
            D.CHECK_OPEN, {"administration_token": "cad_census", "closed": True}), name
    assert ran == []
    # Off the owning device the real view is no check at all: the same spy runs.
    monkeypatch.undo()
    spy_ran: list[str] = []
    D.door("pad.export_markdown", lambda ctx, params: spy_ran.append("ran") or {})(
        SimpleNamespace(request_origin=SimpleNamespace(device_id="dev_phone"), vault=object(), repository=object()), None)
    assert spy_ran == ["ran"]


def test_while_a_check_is_cold_a_withheld_read_always_answers(monkeypatch):
    """Never refused: a window keeps its place and a poll keeps settling (its handler runs and its reply is sent with
    no words)."""

    monkeypatch.setattr(D, "current_view", lambda ctx: COLD)
    ran: list[str] = []
    for name in D.WITHHELD:
        def spy(ctx, params, name=name):
            ran.append(name)
            return {"status": "done", "done": True}

        assert D.door(name, spy)(SimpleNamespace(request_origin=None), SimpleNamespace()) == {
            "status": "done", "done": True}, name
    assert ran == list(D.WITHHELD)


def test_with_no_check_open_or_once_released_the_door_does_nothing(monkeypatch):
    calls = []

    def handler(ctx, params):
        calls.append(params)
        return {"spanId": "s1", "markdown": "words", "extractionId": "e"}

    for view in (CV.NO_CHECK, CV.CheckView(state=CV.PRACTICE, administration_token="cad_census")):
        monkeypatch.setattr(D, "current_view", lambda ctx, view=view: view)
        assert D.door("pad.export_markdown", handler)(None, "p")["markdown"] == "words"
        assert D.door("reader.render_view", handler)(None, "p")["markdown"] == "words"
    assert calls == ["p"] * 4


def _answer(vault, method, params):
    """A content read's reply, or the error it raised for its own reasons (never the door's refusal)."""

    try:
        return vault.call(method, params)
    except SidecarError as error:
        assert error.code != D.CHECK_OPEN, method
        return {"error": error.code}


def test_the_reply_sweep_finds_no_planted_string_while_the_check_is_cold(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    seed_source_object(vault.repository)
    seed_chapter(vault.repository)
    annotate(vault, "s_plain", PLAIN, note=f"{NOTE} mine")
    annotate(vault, "s_cov", COVERED)
    token = vault.begin()
    replies = {
        "reader.render_view book": vault.call("reader.render_view", {"extractionId": BOOK}),
        "reader.follow_along": _answer(vault, "reader.follow_along", {"extractionId": VIDEO, "t": 1.0,
                                                                     "bookExtractionId": BOOK}),
        "reader.pdf_view": _answer(vault, "reader.pdf_view", {"extractionId": BOOK}),
        "search.everything": [vault.call("search.everything", {"query": word})["groups"] for word in HIDDEN],
        "reader.render_view video": vault.call("reader.render_view", {"extractionId": VIDEO}),
        "passage.content": vault.call("passage.content", {"extractionId": BOOK, "fromSpanId": "s_cov",
                                                          "toSpanId": "s_give"}),
        "passage.content video": vault.call("passage.content", {"extractionId": VIDEO, "fromSpanId": "c_cov",
                                                                "toSpanId": "c_plain"}),
        "pad.get": vault.call("pad.get", {"padId": PAD}),
        "reader.ask_history": vault.call("reader.ask_history", {"extractionId": BOOK}),
        "reader.source_objects": vault.call("reader.source_objects", {"sourceId": "src_book"}),
        "chapters.list": vault.call("chapters.list", {"extractionId": VIDEO}),
        "reader.source_annotations": vault.call("reader.source_annotations", {"sourceId": "src_book",
                                                                              "extractionId": BOOK}),
        "pad.apply": vault.call("pad.apply", {"clientId": "client_sweep", "seq": 1, "padId": PAD, "ops": [
            {"op": "insert_block", "blockId": "b_new", "kind": "text", "provenance": "learner", "positionKey": "a2",
             "bodyMd": "typed during the check", "payload": {}, "versionId": "v_new"}]}),
        "desk.state": vault.call("desk.state"),
        "get_source_library": vault.call("get_source_library"),
        "checks.due_for": vault.call("checks.due_for"),
        "check.open_inline": vault.call("check.open_inline"),
        "get_session": vault.call("get_session", {"sessionId": vault.session}),
        "get_settings": vault.call("get_settings"),
        "get_review_counts": vault.call("get_review_counts"),
    }
    leaks = {name: [planted for planted in (*HIDDEN, *WITHHELD_PLANTS) if planted in texts_of(reply)]
             for name, reply in replies.items()}
    assert {name: found for name, found in leaks.items() if found} == {}
    # The other direction: what the check does not hold reads.
    assert PLAIN in texts_of(replies["reader.render_view book"]) and PLAIN in texts_of(replies["passage.content video"])
    assert token
