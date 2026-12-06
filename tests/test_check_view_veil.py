"""What the sidecar sends while an inline check is open (``learnloop.intent.check_view``, ``learnloop_sidecar.check_door``):
the book veiled per passage, every other surface closed, openings measured by the server on what it then sends, and
everything back once no candidate can be answered cold."""
from __future__ import annotations

import pytest

from learnloop.intent import inline_administration as IA
from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD
from learnloop_sidecar.errors import SidecarError
from tests.check_door_helpers import (BLOCK, BOOK, CAPTION, CELL, COVERED, EXCHANGE, EXPECTED, GIVE, HIDDEN, PAD, PLAIN,
                                      UNRELATED, VIDEO, texts_of, veil_vault)


@pytest.fixture(autouse=True)
def grader(monkeypatch):
    import learnloop_sidecar.handlers.practice as practice
    from tests.split_live_helpers import ReadyRuntime
    from tests.stuck_prompt_helpers import StuckFake

    client = StuckFake()
    monkeypatch.setattr(practice, "ready_grading_provider", lambda vault, override=None: ("fake", ReadyRuntime(), client))
    return client


def _render(vault, extraction_id):
    return vault.call("reader.render_view", {"extractionId": extraction_id})


def _blocks(reply):
    return {block["spanId"]: block for block in reply["blocks"]}


def _answers(vault, method, params) -> bool:
    """The read answered, or failed for its own reasons: never the check's door."""

    try:
        vault.call(method, params)
    except SidecarError as error:
        return error.code != "check_open"
    return True


def _refused(vault, method, params):
    with pytest.raises(SidecarError) as refused:
        vault.call(method, params)
    return refused.value


def test_before_a_check_opens_every_read_answers_as_always(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    text = texts_of([_render(vault, BOOK), vault.call("pad.get", {"padId": PAD}),
                     vault.call("reader.ask_history", {"extractionId": BOOK})])
    assert all(planted in text for planted in (COVERED, GIVE, PLAIN, BLOCK, CELL, EXCHANGE))
    found = texts_of([vault.call("search.everything", {"query": word})["groups"] for word in (COVERED, BLOCK)])
    assert COVERED in found and BLOCK in found


def test_while_cold_the_book_is_veiled_per_passage_and_keeps_its_place(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    vault.begin()
    blocks = _blocks(_render(vault, BOOK))
    # The covered section's passage and the commitment's anchored one are placeholders; the ordinary one reads.
    assert list(blocks) == ["s_cov", "s_plain", "s_give"]
    assert blocks["s_cov"]["checkHidden"] and blocks["s_cov"]["markdown"] == "" and blocks["s_cov"]["assets"] == []
    assert blocks["s_give"]["checkHidden"] and GIVE not in texts_of(blocks["s_give"])
    assert PLAIN in blocks["s_plain"]["markdown"] and "checkHidden" not in blocks["s_plain"]
    # A video's covered caption is the same veil.
    captions = _blocks(_render(vault, VIDEO))
    assert captions["c_cov"]["checkHidden"] and CAPTION not in texts_of(captions)
    content = vault.call("passage.content", {"extractionId": BOOK, "fromSpanId": "s_cov", "toSpanId": "s_give"})
    assert COVERED not in texts_of(content) and GIVE not in texts_of(content) and PLAIN in texts_of(content)


def test_while_cold_pads_send_structure_the_export_is_refused_and_every_other_read_answers_as_before(
        tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    pad = vault.call("pad.get", {"padId": PAD})
    # The pad keeps its blocks' ids, kinds and order, and no words, payload or compare cell.
    assert [(block["blockId"], block["kind"], block.get("checkHidden")) for block in pad["blocks"]] == [
        ("b_text", "text", True), ("b_table", "compare_table", True)]
    assert BLOCK not in texts_of(pad) and CELL not in texts_of(pad)
    refused = _refused(vault, "pad.export_markdown", {"padId": PAD})
    assert (refused.code, refused.details["closed"], refused.details["administration_token"]) == (
        "check_open", True, token)
    # Threads answer with their places and no words (test_check_door_withheld.py); the companion's history, notes, the
    # union read, pad lists, lessons and chapters answer (the client's own hold keeps covering them on screen).
    [exchange] = vault.call("reader.ask_history", {"extractionId": BOOK})["exchanges"]
    assert exchange["checkHidden"] and exchange["eventId"] and EXCHANGE not in texts_of(exchange)
    for method, params in (("companion.history", {}), ("reader.source_annotations", {"sourceId": "src_book"}),
                           ("passage.union_range", {"extractionId": BOOK, "fromSpanId": "s_cov", "toSpanId": "s_give"}),
                           ("pad.list", {}), ("lesson.list", {}), ("chapters.list", {"extractionId": VIDEO})):
        assert _answers(vault, method, params), method
    # Search answers: a passage row as the book veil decides it, every other row where it opens and no words (so
    # opening a row is measured, as before).
    # (The reply echoes the query; only its rows are read here.)
    replies = [vault.call("search.everything", {"query": word})["groups"] for word in (COVERED, BLOCK, GIVE, PLAIN)]
    found = texts_of(replies)
    assert not [planted for planted in HIDDEN if planted in found] and PLAIN in found
    # A held row keeps every field it had (the renderers read them), its words empty.
    pad_rows = [row for groups in replies for group in groups if group.get("group") == "pads" for row in group["rows"]]
    assert pad_rows and all(row["checkHidden"] and row["snippet"] == "" and "padTitle" in row and row["blockId"]
                            for row in pad_rows)


def test_a_measured_opening_that_shows_nothing_of_the_answer_costs_nothing_and_shows_only_what_was_measured(
        tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch, give_text=f"{GIVE} {UNRELATED}")
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_give"})
    assert status["coldNow"] is True and status["measured"] is True and vault.reveals() == []
    blocks = _blocks(_render(vault, BOOK))
    # The opened passage reads now; the rest of the veil stays (the answer is still cold).
    assert GIVE in blocks["s_give"]["markdown"] and blocks["s_cov"]["checkHidden"]
    # A pad text block opened by name: its measured words show, the compare table stays held.
    vault.open_ref(token, {"kind": "window", "window_id": "w_pad", "window_kind": "pad", "pad_block_ids": ["b_text"]})
    pad = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}
    assert BLOCK in pad["b_text"]["bodyMd"] and pad["b_table"]["checkHidden"]
    assert vault.reveals() == [] and _refused(vault, "pad.export_markdown", {"padId": PAD}).code == "check_open"
    # A named companion exchange opened: measured as before (its words are the client's thread, already shown); the
    # threads' reads answer as before this door.
    status = vault.open_ref(token, {"kind": "companion", "exchange_ids": ["qe_veil"]})
    assert status["measured"] is True and status["coldNow"] is True and vault.reveals() == []
    assert _answers(vault, "reader.ask_history", {"extractionId": BOOK})


def test_a_measured_opening_at_the_cutoff_makes_the_answer_practice_and_everything_returns(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_give"})
    # Today's rule, unchanged: the whole key stated counts in full, on the check's candidate.
    assert status["coldNow"] is False and status["measured"] is True
    assert [row[3] for row in vault.reveals()] == [1.0]
    text = texts_of([_render(vault, BOOK), _render(vault, VIDEO), vault.call("pad.get", {"padId": PAD}),
                     vault.call("reader.ask_history", {"extractionId": BOOK})])
    assert all(planted in text for planted in (COVERED, GIVE, CAPTION, BLOCK, CELL, EXCHANGE))
    assert "checkHidden" not in text
    vault.call("search.everything", {"query": "PLANT"})


def test_a_measured_opening_below_the_cutoff_puts_the_check_on_its_hold_and_everything_returns(tmp_path, monkeypatch):
    # Some words of the key, not the whole: a positive amount under the cutoff. Today's rule holds the check (its
    # answer settles nothing now and the check comes back cold after one cold delay), so nothing is left to protect.
    partial = f"{GIVE} {UNRELATED} Therefore walkers came."
    key = EXPECTED
    amount = IA.revealed(partial, key)
    assert 0 < amount < AUTO_PRIME_REVEAL_THRESHOLD
    vault = veil_vault(tmp_path, monkeypatch, give_text=partial)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_give"})
    assert status["coldNow"] is False and [row[3] for row in vault.reveals()] == [amount]
    assert COVERED in texts_of(_render(vault, BOOK))


def test_an_unmeasured_opening_makes_the_answer_practice_and_everything_returns(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    status = vault.open_ref(token, {"kind": "note", "window_id": "w_src", "note_id": "note_1"})
    assert status["coldNow"] is False and status["measured"] is False
    assert [(row[3], row[4]) for row in vault.reveals()] == [(AUTO_PRIME_REVEAL_THRESHOLD, IA.UNMEASURED_BASIS)]
    assert COVERED in texts_of(_render(vault, BOOK)) and BLOCK in texts_of(vault.call("pad.get", {"padId": PAD}))


def _apply(vault, seq, *ops):
    return vault.call("pad.apply", {"clientId": "client_typed", "seq": seq, "padId": PAD, "ops": list(ops)})


def test_while_cold_a_pad_shows_words_written_since_the_check_began_and_holds_words_that_were_already_there(
        tmp_path, monkeypatch):
    """By content against a row number recorded when the check began, never a time, and by who wrote the version: new
    words the learner wrote show; new words a transcription (or a copied reply) wrote are held until opened, as words
    already there are; a move, a kept copy or a duplicate of words that were already there is held; a granted block
    shows what was measured, and an edit after the grant is new words."""

    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    # New words, typed at once (no wait: no clock is compared) and written by another path (a transcription landing).
    _apply(vault, 1, {"op": "insert_block", "blockId": "b_new", "kind": "text", "provenance": "learner",
                      "positionKey": "a2", "bodyMd": "typed during the check", "payload": {}, "versionId": "v_new"})
    vault.pads.pad(PAD, {"op": "insert_block", "block_id": "b_late", "kind": "text", "provenance": "ink_transcription",
                         "position_key": "a4", "body_md": "a transcription that landed late", "payload": {},
                         "version_id": "v_late_ink"})
    # Words that were already there: moved, and copied into a new block.
    head = vault.call("pad.get", {"padId": PAD})["blocks"][0]["headVersionId"]
    _apply(vault, 2, {"op": "move_block", "blockId": "b_text", "expectedHead": head, "positionKey": "a9",
                      "versionId": "v_moved"})
    _apply(vault, 3, {"op": "insert_block", "blockId": "b_copy", "kind": "text", "provenance": "learner",
                      "positionKey": "a5", "bodyMd": f"{BLOCK} my words", "payload": {}, "versionId": "v_copy"})
    pad = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}
    assert pad["b_new"]["bodyMd"] == "typed during the check"
    assert pad["b_late"]["checkHidden"] and "landed late" not in texts_of(pad)
    assert pad["b_text"]["checkHidden"] and pad["b_copy"]["checkHidden"] and BLOCK not in texts_of(pad)
    # Opened (measured): exactly those words show, the copy too (same words); then edited: new words, shown.
    vault.open_ref(token, {"kind": "window", "window_id": "w_pad", "window_kind": "pad", "pad_block_ids": ["b_text"]})
    pad = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}
    assert BLOCK in pad["b_text"]["bodyMd"]
    _apply(vault, 4, {"op": "edit_block", "blockId": "b_text", "expectedHead": pad["b_text"]["headVersionId"],
                      "bodyMd": "rewritten in the check", "versionId": "v_rewritten"})
    pad = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}
    assert pad["b_text"]["bodyMd"] == "rewritten in the check"
    # The late transcription opened by name: measured as any text block is (these words say nothing of the answer),
    # so it shows and the answer stays cold.
    status = vault.open_ref(token, {"kind": "window", "window_id": "w_pad", "window_kind": "pad",
                                    "pad_block_ids": ["b_late"]})
    assert status["measured"] is True and status["coldNow"] is True
    pad = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}
    assert pad["b_late"]["bodyMd"] == "a transcription that landed late"
    assert vault.reveals() == []


def test_a_book_solution_outside_the_held_set_reads_as_it_did_before_this_door(tmp_path, monkeypatch):
    """The held set is the inline check's own (anchors, covered and host sections, unplaced passages): an imported
    exercise's recorded book solution elsewhere reads in full while the check is cold and writes nothing."""

    vault = veil_vault(tmp_path, monkeypatch, plain_text=f"{PLAIN} {EXPECTED}", solution_span="s_plain")
    vault.begin()
    blocks = _blocks(_render(vault, BOOK))
    assert PLAIN in blocks["s_plain"]["markdown"] and "checkHidden" not in blocks["s_plain"]
    assert blocks["s_cov"]["checkHidden"] and vault.reveals() == []


def test_not_now_closes_the_view_and_every_read_returns(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    assert _blocks(_render(vault, BOOK))["s_cov"].get("checkHidden")
    vault.call("check.abandon_inline", {"administrationToken": token})
    # "Not now" is as it was: the duty stays pending, nothing was opened, so nothing was charged.
    assert vault.reveals() == [] and COVERED in texts_of(_render(vault, BOOK))
    assert BLOCK in texts_of(vault.call("pad.get", {"padId": PAD}))


def test_an_answer_closes_the_view(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()
    revision = IA.veils(vault.repository, token)["revision"]
    reply = vault.call("check.submit_inline", {"administrationToken": token, "submissionId": "sub_veil",
                                               "answerMd": "F(x) = x^2, so 1/4.", "veilsRevision": revision})
    assert (reply["cold"], reply["reason"]) == (True, "on_your_own")
    assert COVERED in texts_of(_render(vault, BOOK))


def test_the_door_runs_inside_the_held_item_door(tmp_path, monkeypatch):
    """A held item (an exam item, a lesson's delayed check) is refused in its own words, as before, while a check is
    cold: the held door runs first."""

    from learnloop_sidecar import assessment_doors
    from learnloop_sidecar.registry import METHOD_REGISTRY

    vault = veil_vault(tmp_path, monkeypatch)
    vault.begin()
    monkeypatch.setattr(assessment_doors, "held_refusal",
                        lambda repository, method, params: (assessment_doors.ASSESSMENT_HELD, "held"))
    spec = METHOD_REGISTRY["practice.request_hint"]
    with pytest.raises(SidecarError) as refused:
        spec.handler(vault.ctx, spec.params_model.model_construct(practice_item_id="pi_cdf_1"))
    assert refused.value.code == assessment_doors.ASSESSMENT_HELD


def test_what_an_opening_writes_is_todays_measure_of_the_stored_text_and_a_rebuild_changes_nothing(tmp_path, monkeypatch):
    """Where the measuring happens moved, not what it writes: each reveal row is ``revealed`` (the tutor's overlap rule
    and the whole-key rule, the existing cutoff) of the passage's stored text against the frozen key, as before. The
    rows are raw events written live; replay reads them and never measures again, so a whole-vault rebuild leaves the
    ledger and everything derived from it as they were."""

    from contextlib import closing

    from learnloop.db.connection import connect
    from learnloop.substrate.replay import rebuild_derived_state
    from learnloop.vault.loader import load_vault

    partial = f"{GIVE} {UNRELATED} Therefore walkers came."
    vault = veil_vault(tmp_path, monkeypatch, give_text=partial)
    token = vault.begin()
    vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_plain"})
    vault.open_ref(token, {"kind": "span", "extraction_id": BOOK, "span_id": "s_give"})
    stored = vault.repository.document_blocks(BOOK, ["s_give"])[0].text
    assert [row[3] for row in vault.reveals()] == [IA.revealed(stored, EXPECTED)]
    revision = IA.veils(vault.repository, token)["revision"]
    vault.call("check.submit_inline", {"administrationToken": token, "submissionId": "sub_replay",
                                       "answerMd": "F(x) = x^2, so 1/4.", "veilsRevision": revision})

    def projection():
        with closing(connect(vault.paths.sqlite_path)) as connection:
            rows = {table: [tuple(row) for row in connection.execute(sql)] for table, sql in (
                ("reveals", "SELECT id, practice_item_id, learning_object_id, source_kind, amount, basis FROM reveal_events "
                            "ORDER BY id"),
                ("attempts", "SELECT id, primed, hints_used, rubric_score FROM practice_attempts ORDER BY id"),
                ("schedule", "SELECT * FROM practice_item_state ORDER BY practice_item_id"),
                ("dispositions", "SELECT commitment_id, kind, detail_json FROM commitment_events ORDER BY rowid"))}
        rows["mastery"] = {lo: (round(state.logit_mean, 9), round(state.logit_variance, 9), state.evidence_count)
                           for lo, state in vault.repository.mastery_states().items()}
        return rows

    live = projection()
    rebuild_derived_state(load_vault(vault.paths.root), vault.repository)
    assert projection() == live


def test_a_measured_opening_of_a_search_row_restores_exactly_its_words(tmp_path, monkeypatch):
    vault = veil_vault(tmp_path, monkeypatch)
    token = vault.begin()

    def pad_rows():
        groups = vault.call("search.everything", {"query": BLOCK})["groups"]
        return [row for group in groups if group.get("group") == "pads" for row in group["rows"]]

    assert pad_rows()[0]["checkHidden"] and BLOCK not in texts_of(pad_rows())
    status = vault.open_ref(token, {"kind": "search_row", "row_kind": "pad", "ref_id": "b_text"})
    assert status["measured"] is True and status["coldNow"] is True and vault.reveals() == []
    [row] = pad_rows()
    assert "checkHidden" not in row and BLOCK in row["snippet"]
    # Its words change: new words, shown as they now are.
    head = vault.call("pad.get", {"padId": PAD})["blocks"][0]["headVersionId"]
    vault.pads.pad(PAD, {"op": "edit_block", "block_id": "b_text", "expected_head": head,
                         "body_md": f"{BLOCK} changed", "version_id": "v_changed"})
    assert f"{BLOCK} changed" in pad_rows()[0]["snippet"]


def test_while_cold_a_copied_reply_landing_after_the_begin_is_held_in_the_pad_and_in_search(tmp_path, monkeypatch):
    """A queued "copy the reply" insertion carries the tutor's provenance: new words, but not the learner's, so they
    are held as words already there are (the pad's own text typed meanwhile shows)."""

    vault = veil_vault(tmp_path, monkeypatch)
    vault.begin()
    _apply(vault, 1, {"op": "insert_block", "blockId": "b_reply", "kind": "tutor_quote", "provenance": "tutor",
                      "positionKey": "a3", "bodyMd": "PLANTREPLY the tutor's answer", "payload": {},
                      "versionId": "v_reply"},
           {"op": "insert_block", "blockId": "b_mine", "kind": "text", "provenance": "learner", "positionKey": "a4",
            "bodyMd": "PLANTMINE my own line", "payload": {}, "versionId": "v_mine"})
    pad = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}
    assert pad["b_reply"]["checkHidden"] and "PLANTREPLY" not in texts_of(pad)
    assert pad["b_mine"]["bodyMd"] == "PLANTMINE my own line"
    groups = vault.call("search.everything", {"query": "PLANTREPLY"})["groups"]
    [row] = [row for group in groups if group.get("group") == "pads" for row in group["rows"]]
    assert row["checkHidden"] and row["blockId"] == "b_reply" and "PLANTREPLY" not in texts_of(row)


def test_while_cold_a_synced_copy_is_judged_by_its_canonical_blocks_writer(tmp_path, monkeypatch):
    """A synced copy sends its canonical block's words; its own head version is LearnLoop's (the link). The learner
    editing the canonical block from another surface during the check shows in both, the copy's routing payload
    kept."""

    vault = veil_vault(tmp_path, monkeypatch)
    vault.pads.pad("pad_other", {"op": "create_pad", "kind": "running", "title": "elsewhere"})
    synced = vault.call("pad.sync.create", {"canonicalBlockId": "b_text", "targetPadId": "pad_other"})
    vault.begin()
    head = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}["b_text"]["headVersionId"]
    _apply(vault, 1, {"op": "edit_block", "blockId": "b_text", "expectedHead": head,
                      "bodyMd": "PLANTSYNCED rewritten in the check", "versionId": "v_synced_edit"})
    canonical = {block["blockId"]: block for block in vault.call("pad.get", {"padId": PAD})["blocks"]}["b_text"]
    [copy] = [block for block in vault.call("pad.get", {"padId": "pad_other"})["blocks"] if block["kind"] == "synced_ref"]
    assert canonical["bodyMd"] == copy["bodyMd"] == "PLANTSYNCED rewritten in the check"
    assert "checkHidden" not in copy and copy["payload"].get("canonical_block_id") == "b_text"
    assert synced
