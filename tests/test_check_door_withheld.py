"""The desktop's door over the surfaces that are not a book's own text (``learnloop_sidecar.check_door.WITHHELD``):
while a check can still be answered cold they always answer, with every id, place and status and no words; an opening
costs what it cost before (a named exchange is measured, and its measured words are then sent; a thread or a note is
unmeasured, which makes the answer practice and sends everything); the answer or "not now" sends everything; another
origin and a restarted desktop read as their device always did."""
from __future__ import annotations

import pytest

from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.request_origin import RequestOrigin
from tests.check_door_helpers import (BOOK, CHAPTER, COVERED, EXCHANGE, NOTE, OBJECT_CITED, OBJECT_CONTENT, OBJECT_QUOTE,
                                      PLAIN, VIDEO, annotate, seed_chapter, seed_source_object, texts_of, veil_vault)
from tests.workbench_help_fakes import call


@pytest.fixture(autouse=True)
def grader(monkeypatch):
    import learnloop_sidecar.handlers.practice as practice
    from tests.split_live_helpers import ReadyRuntime
    from tests.stuck_prompt_helpers import StuckFake

    monkeypatch.setattr(practice, "ready_grading_provider",
                        lambda vault, override=None: ("fake", ReadyRuntime(), StuckFake()))


def _context(paths, origin: RequestOrigin | None = None) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.post_attempt_worker.autostart = False
    ctx.request_origin = origin
    return ctx


def _thread(ctx) -> list[dict]:
    return call(ctx, "reader.ask_history", {"extractionId": BOOK})["exchanges"]


def test_while_cold_a_thread_keeps_its_exchanges_places_and_sends_no_words(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    before = _thread(vault.ctx)
    vault.begin()
    [exchange] = _thread(vault.ctx)
    assert exchange["checkHidden"] is True and EXCHANGE not in texts_of(exchange)
    assert (exchange["questionMd"], exchange["answerMd"], exchange["citations"]) == ("", "", [])
    # Its ids, its reading, its place and its status are what the thread's renderers need.
    kept = ("eventId", "parentExchangeId", "extractionId", "spanId", "createdAt", "answerMode", "questionEventId")
    assert {key: exchange.get(key) for key in kept} == {key: before[0].get(key) for key in kept}
    # Another origin, and the desktop after a restart with the check open.
    assert EXCHANGE in texts_of(_thread(_context(vault.paths, RequestOrigin(device_id="dev_phone"))))
    assert EXCHANGE not in texts_of(_thread(_context(vault.paths)))


def test_a_named_exchange_opened_shows_exactly_its_measured_words_and_costs_what_it_did(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "companion", "exchange_ids": ["qe_veil"]})
    # Measured as before: these words say nothing of the answer, so nothing is charged and the answer stays cold.
    assert status["measured"] is True and status["coldNow"] is True and vault.reveals() == []
    [exchange] = _thread(vault.ctx)
    assert "checkHidden" not in exchange and EXCHANGE in exchange["answerMd"]


def test_opening_a_thread_window_is_unmeasured_as_before_and_everything_returns(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "window", "window_id": "w_thread", "window_kind": "thread"})
    assert status["measured"] is False and status["coldNow"] is False
    assert [row[3] for row in vault.reveals()] == [AUTO_PRIME_REVEAL_THRESHOLD]
    assert EXCHANGE in texts_of(_thread(vault.ctx)) and "checkHidden" not in texts_of(_thread(vault.ctx))


def test_not_now_and_the_answer_send_everything(tmp_path, monkeypatch):
    from learnloop.intent import inline_administration as IA

    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    vault.call("check.abandon_inline", {"administrationToken": token})
    assert EXCHANGE in texts_of(_thread(vault.ctx)) and vault.reveals() == []
    token = vault.begin()
    assert EXCHANGE not in texts_of(_thread(vault.ctx))
    revision = IA.veils(vault.repository, token)["revision"]
    vault.call("check.submit_inline", {"administrationToken": token, "submissionId": "sub_withheld",
                                       "answerMd": "F(x) = x^2, so 1/4.", "veilsRevision": revision})
    assert EXCHANGE in texts_of(_thread(vault.ctx))



def _objects(ctx) -> list[dict]:
    return call(ctx, "reader.source_objects", {"sourceId": "src_book"})["sourceObjects"]


def test_while_cold_a_source_object_keeps_its_place_and_sends_no_quote_or_content(tmp_path, monkeypatch):
    import json

    vault = veil_vault(tmp_path, monkeypatch)
    object_id = seed_source_object(vault.repository)
    planted = (OBJECT_QUOTE, OBJECT_CONTENT, OBJECT_CITED)
    assert all(word in texts_of(_objects(vault.ctx)) for word in planted)
    token = vault.begin()
    [held] = _objects(vault.ctx)
    assert not [word for word in planted if word in texts_of(held)]
    # Its id, type, status and the passage it cites are kept; its content is JSON text that still parses.
    assert held["object"]["id"] == object_id and held["version"]["objectType"] == "definition"
    assert held["version"]["checkHidden"] is True and json.loads(held["version"]["contentJson"]) == {}
    assert [citation["spanId"] for citation in held["citations"]] == ["s_cov"]
    # Another origin and a restarted desktop.
    assert OBJECT_CONTENT in texts_of(_objects(_context(vault.paths, RequestOrigin(device_id="dev_phone"))))
    assert OBJECT_CONTENT not in texts_of(_objects(_context(vault.paths)))
    # The window's other parts opened: unmeasured, as before; everything returns.
    status = vault.open_ref(token, {"kind": "surface", "surface": "window", "group": "this window's other parts",
                                    "window_id": "w_book"})
    assert status["coldNow"] is False and all(word in texts_of(_objects(vault.ctx)) for word in planted)



def _annotations(ctx) -> list[dict]:
    return call(ctx, "reader.source_annotations", {"sourceId": "src_book", "extractionId": BOOK})["annotations"]


def test_while_cold_a_note_sends_no_words_and_a_highlight_no_held_quote(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    noted = annotate(vault, "s_plain", PLAIN, note=f"{NOTE} my thought")
    covered = annotate(vault, "s_cov", COVERED)
    plain = annotate(vault, "s_plain", PLAIN)
    before = {row["annotation"]["id"]: row for row in _annotations(vault.ctx)}
    assert NOTE in texts_of(before[noted]) and COVERED in texts_of(before[covered])
    token = vault.begin()
    rows = {row["annotation"]["id"]: row for row in _annotations(vault.ctx)}
    # Ids, kinds, anchors and placements are kept: a highlight still lands.
    assert set(rows) == set(before)
    for annotation_id, row in rows.items():
        assert row["version"]["annotationType"] == before[annotation_id]["version"]["annotationType"]
        assert [s["spanId"] for s in row["segments"]] == [s["spanId"] for s in before[annotation_id]["segments"]]
        assert row["placement"]["state"] == before[annotation_id]["placement"]["state"]
    # A note's words never; a held passage's quote never; a shown passage's quote as it was.
    assert NOTE not in texts_of(rows) and COVERED not in texts_of(rows)
    assert PLAIN in texts_of(rows[plain]["segments"])
    # Another origin and a restarted desktop.
    assert NOTE in texts_of(call(_context(vault.paths, RequestOrigin(device_id="dev_phone")), "reader.source_annotations",
                                 {"sourceId": "src_book", "extractionId": BOOK}))
    assert NOTE not in texts_of(_annotations(_context(vault.paths)))
    # Opening a note is unmeasured, as before: practice, and everything returns.
    status = vault.open_ref(token, {"kind": "note", "window_id": "w_book", "note_id": noted})
    assert status["measured"] is False and status["coldNow"] is False
    assert NOTE in texts_of(_annotations(vault.ctx)) and COVERED in texts_of(_annotations(vault.ctx))


def test_while_cold_an_original_with_a_held_passage_is_sent_without_its_file_name():
    """The host serves an original's pages by the file name this read sends, and by nothing else: a reading with a
    held passage (or none the server can place yet) is sent without it; a reading with nothing held keeps it."""

    from types import SimpleNamespace

    from learnloop_sidecar.check_door import close_original

    view = SimpleNamespace(passage_hidden=lambda extraction, span: (extraction, span) == (BOOK, "s_cov"))
    reply = {"available": True, "fileName": "sha256-ab", "extractionId": BOOK, "blocks": [],
             "pageSpans": [{"spanId": "s_plain", "page": 0}, {"spanId": "s_cov", "page": 1}]}
    assert close_original(view, reply) == {**reply, "fileName": None, "originalClosed": True}
    plain = {**reply, "pageSpans": [{"spanId": "s_plain", "page": 0}]}
    assert close_original(view, plain) == plain
    # A placeholder block the book veil made says the same; a book still being prepared names no reading.
    assert close_original(view, {**plain, "blocks": [{"spanId": "s_x", "checkHidden": True}]})["originalClosed"]
    assert close_original(view, {**plain, "extractionId": None})["fileName"] is None


def test_the_original_read_through_the_handler_closes_while_cold_and_opens_after(tmp_path, monkeypatch):
    from contextlib import closing

    from learnloop.db.connection import connect
    from learnloop.ingest.originals import canonical_source_raw_path

    vault = veil_vault(tmp_path, monkeypatch)
    digest = "sha256-" + "ab" * 32
    path = canonical_source_raw_path(vault.paths.root, digest)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.4\n%fixture\n")
    with closing(connect(vault.paths.sqlite_path)) as connection:
        connection.execute("UPDATE source_revisions SET asset_hash = ? WHERE id = 'rev_book'", (digest,))
        connection.commit()

    def original(ctx):
        return call(ctx, "reader.pdf_view", {"extractionId": BOOK})

    assert original(vault.ctx)["fileName"] == path.name
    token = vault.begin()
    closed = original(vault.ctx)
    assert (closed["fileName"], closed["originalClosed"], closed["available"]) == (None, True, True)
    assert original(_context(vault.paths, RequestOrigin(device_id="dev_phone")))["fileName"] == path.name
    assert original(_context(vault.paths))["fileName"] is None
    vault.call("check.abandon_inline", {"administrationToken": token})
    assert original(vault.ctx)["fileName"] == path.name and vault.reveals() == []


def test_while_cold_a_videos_chapters_keep_their_times_and_send_no_title(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    seed_chapter(vault.repository)

    def chapters(ctx):
        return call(ctx, "chapters.list", {"extractionId": VIDEO})["chapters"]

    assert CHAPTER in texts_of(chapters(vault.ctx))
    token = vault.begin()
    [held] = chapters(vault.ctx)
    assert (held["chapterId"], held["t0"], held["t1"], held["state"], held["title"], held["checkHidden"]) == (
        "ch_veil", 0, 5, "suggested", "", True)
    assert CHAPTER not in texts_of(held)
    assert CHAPTER in texts_of(chapters(_context(vault.paths, RequestOrigin(device_id="dev_phone"))))
    assert CHAPTER not in texts_of(chapters(_context(vault.paths)))
    vault.call("check.abandon_inline", {"administrationToken": token})
    assert CHAPTER in texts_of(chapters(vault.ctx))


def test_a_chapter_suggestions_poll_always_settles_and_sends_its_chapters_once_released():
    """A poll is never refused: its status is always sent; only its chapters' words wait."""

    from types import SimpleNamespace

    from learnloop_sidecar.check_door import withhold

    view = SimpleNamespace(grants=SimpleNamespace(exchanges=frozenset()), passage_hidden=lambda *_: False)
    done = {"jobId": "job_1", "status": "done", "done": True, "error": None,
            "result": {"status": "ready", "chapters": [{"chapterId": "c1", "title": f"{CHAPTER} x", "t0": 0, "t1": 5,
                                                         "state": "suggested", "learningObjects": [{"title": "LO"}]}]}}
    held = withhold("chapters.job", view, done)
    assert (held["status"], held["done"], held["result"]["status"]) == ("done", True, "ready")
    assert held["result"]["chapters"][0]["checkHidden"] and CHAPTER not in texts_of(held)


def _anchor_selection(row) -> dict:
    import json

    return json.loads(row["anchor"]["rawSelectionJson"]) if row["anchor"].get("rawSelectionJson") else {}


def test_while_cold_a_capture_whose_quote_was_not_found_sends_no_words_of_its_raw_selection(tmp_path, monkeypatch):
    """A capture whose quote cannot be located is kept as needs_reanchor with its raw selection and no resolved
    segment: the selection is judged on its own, so its words go only where its passage is known not to be held."""

    vault = veil_vault(tmp_path, monkeypatch)
    lost = annotate(vault, "s_cov", "PLANTLOSTQUOTE not in the passage")
    before = {row["annotation"]["id"]: row for row in _annotations(vault.ctx)}
    assert before[lost]["segments"] == [] and "PLANTLOSTQUOTE" in texts_of(before[lost])
    vault.begin()
    row = {row["annotation"]["id"]: row for row in _annotations(vault.ctx)}[lost]
    assert "PLANTLOSTQUOTE" not in texts_of(row)
    # Its place and status are kept: the node still names its passage, the anchor still says it needs re-anchoring.
    assert [node.get("spanId") or node.get("span_id") for node in _anchor_selection(row)["nodes"]] == ["s_cov"]
    assert row["anchor"]["status"] == before[lost]["anchor"]["status"]
    assert row["placement"] == before[lost]["placement"]


def test_while_cold_a_partly_resolved_capture_keeps_only_its_unheld_passages_words(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    reply = vault.call("reader.create_annotation", {
        "sourceId": "src_book", "revisionId": "rev_book", "extractionId": BOOK, "annotationType": "highlight",
        "rawSelection": {"nodes": [{"spanId": "s_plain", "quote": PLAIN},
                                   {"spanId": "s_cov", "quote": "PLANTUNFOUNDPART nowhere"},
                                   {"quote": "PLANTNOPLACE a node naming no passage"}]}})
    partial = reply.get("annotationId") or reply["annotation_id"]
    vault.begin()
    row = {row["annotation"]["id"]: row for row in _annotations(vault.ctx)}[partial]
    nodes = _anchor_selection(row)["nodes"]
    # The unheld passage's words are kept; the held passage's unresolved words and the unplaced node's are not.
    assert PLAIN in texts_of(nodes[0])
    assert "PLANTUNFOUNDPART" not in texts_of(row) and "PLANTNOPLACE" not in texts_of(row)
    assert [node.get("spanId") or node.get("span_id") for node in nodes] == ["s_plain", "s_cov", None]


def test_every_field_a_withheld_reply_empties_is_empty_while_cold(tmp_path, monkeypatch):
    """Each emptied field, named: an exchange's question, answer, citations, quotes and tutor view; a source object's
    quote, content, model record and citation quotes; a note's words and a held segment's quote, prefix and suffix; a
    chapter's title and its topics' titles."""

    import json

    vault = veil_vault(tmp_path, monkeypatch)
    seed_source_object(vault.repository)
    seed_chapter(vault.repository)
    annotate(vault, "s_cov", COVERED, note=f"{NOTE} and why")
    vault.begin()
    [exchange] = _thread(vault.ctx)
    assert (exchange["questionMd"], exchange["answerMd"], exchange["citations"]) == ("", "", [])
    assert "tutor" not in exchange and exchange.get("selectionQuoteMd") in (None, "")
    assert exchange.get("selectionSourceQuoteMd") in (None, "")
    [held] = _objects(vault.ctx)
    assert (held["version"]["exactText"], json.loads(held["version"]["contentJson"]), held["version"]["modelProvenanceJson"]) == (
        "", {}, None)
    assert [citation["exactQuote"] for citation in held["citations"]] == [""]
    [note] = _annotations(vault.ctx)
    assert note["version"]["learnerText"] == "" and note["version"]["checkHidden"] is True
    assert all(segment.get(key, "") == "" for segment in note["segments"] for key in ("exactQuote", "prefix", "suffix"))
    assert all(segment.get("exactQuote", "") == "" for segment in note["placement"]["segments"])
    [chapter] = call(vault.ctx, "chapters.list", {"extractionId": VIDEO})["chapters"]
    assert chapter["title"] == "" and all(topic["title"] == "" for topic in chapter.get("learningObjects") or ())
