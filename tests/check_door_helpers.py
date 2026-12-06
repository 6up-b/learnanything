"""A vault with one inline check that can open cold, a book whose passages the check's view veils selectively, a pad,
a compare table and a Reader exchange, each carrying a planted string: for the sidecar's door while a check is open
(``learnloop_sidecar.check_door``, ``learnloop.intent.check_view``)."""
from __future__ import annotations

import itertools
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from learnloop.clock import FrozenClock
from learnloop.curriculum import commitments as C
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop_sidecar.context import SidecarContext
from tests.approach_map_fakes import EXPECTED, ITEM, LO
from tests.desk_helpers import Batches, seed_reader_exchange, seed_reading
from tests.hint_fakes import hint_vault
from tests.workbench_help_fakes import call

BOOK = "ext_book"
VIDEO = "ext_video"
PAD = "pad_veil"
#: Planted in a passage of the LO's covered section, the commitment's anchored passage, an ordinary passage (shown),
#: a video's covered caption, a pad's text block, a compare table's cell, a Reader exchange.
COVERED, GIVE, PLAIN, CAPTION = "PLANTCOVERED", "PLANTGIVE", "PLANTPLAIN", "PLANTCAPTION"
BLOCK, CELL, EXCHANGE = "PLANTBLOCK", "PLANTCELL", "PLANTEXCHANGE"
#: Planted in a source object's quote, content and citation (``seed_source_object``).
OBJECT_QUOTE, OBJECT_CONTENT, OBJECT_CITED = "PLANTOBJECTQUOTE", "PLANTOBJECTCONTENT", "PLANTOBJECTCITED"
#: Planted in a video chapter's title (``seed_chapter``).
CHAPTER = "PLANTCHAPTERTITLE"
#: Planted in a margin note's words (``annotate``).
NOTE = "PLANTNOTEWORDS"
#: Strings no reply may carry while the check is cold.
HIDDEN = (COVERED, GIVE, CAPTION, BLOCK, CELL, EXCHANGE)
#: What the surfaces seeded on demand plant (``seed_source_object``).
WITHHELD_PLANTS = (OBJECT_QUOTE, OBJECT_CONTENT, OBJECT_CITED, NOTE, CHAPTER)
#: A passage text sharing no word with the key (an opening of it costs nothing).
UNRELATED = "Meanwhile weather stayed mild all week."
_IDS = itertools.count(1)


@dataclass
class VeilVault:
    paths: Any
    ctx: SidecarContext
    session: str
    repository: Repository
    commitment: str
    pads: Batches

    def call(self, method: str, params: dict[str, Any] | None = None) -> Any:
        return call(self.ctx, method, params or {})

    def begin(self) -> str:
        from learnloop.db.stores import check_administrations as store
        from learnloop.intent.inline_checks import handle_of

        with self.repository.connection() as connection:
            count = store.administration_counts(connection).get(self.commitment, 0)
        card = self.call("check.begin_inline", {"requestId": f"req_{next(_IDS)}", "handle": handle_of(self.commitment, count),
                                                "sessionId": self.session})
        return card["administrationToken"]

    def open_ref(self, token: str, ref: dict[str, Any]) -> dict[str, Any]:
        return self.call("check.expose", {"administrationToken": token, "ref": ref, "kind": "opened_veil",
                                          "exposureId": f"open_{next(_IDS)}"})["protectionStatus"]

    def reveals(self) -> list[tuple]:
        with closing(connect(self.paths.sqlite_path)) as connection:
            return [tuple(row) for row in connection.execute(
                "SELECT practice_item_id, learning_object_id, source_kind, amount, basis FROM reveal_events "
                "ORDER BY id")]


def covered_sections(_vault: Any, _repository: Any):
    """The check's LO is judged treated by the book's first section only (``check_door.covered_for``'s shape)."""

    return lambda learning_object_ids: {LO: {(BOOK, "u_cov"), (VIDEO, "v_cov")}}


def veil_vault(tmp_path: Any, monkeypatch: Any, *, give_text: str | None = None, plain_text: str | None = None,
               sibling: bool = False, solution_span: str | None = None) -> VeilVault:
    """``sibling``: a second item on the same LO (``pi_svd_define_002``) and a check over the whole LO, so both are
    its candidates. ``solution_span``: an imported exercise's recorded book solution on that passage, for the item."""
    from learnloop_sidecar import check_door

    monkeypatch.setattr(check_door, "covered_for", covered_sections)
    paths = hint_vault(tmp_path)
    repository = Repository.attach(paths.sqlite_path)
    seed_reading(repository, source_id="src_book", revision_id="rev_book", extraction_id=BOOK,
                 spans=["s_cov", "s_plain", "s_give"],
                 texts={"s_cov": f"{COVERED} the distribution function is defined here.",
                        "s_plain": plain_text if plain_text is not None else f"{PLAIN} {UNRELATED}",
                        "s_give": give_text if give_text is not None else f"{GIVE} {EXPECTED}"},
                 sections=[("u_cov", ["s_cov"]), ("u_plain", ["s_plain", "s_give"])])
    seed_reading(repository, source_id="src_video", revision_id="rev_video", extraction_id=VIDEO,
                 spans=["c_cov", "c_plain"], texts={"c_cov": f"{CAPTION} {EXPECTED}", "c_plain": f"{PLAIN} later on"},
                 sections=[("v_cov", ["c_cov"]), ("v_plain", ["c_plain"])], timed=True)
    with closing(connect(paths.sqlite_path)) as connection:
        seed_reader_exchange(connection, question_event_id="qe_veil", extraction_id=BOOK, anchor="s_plain",
                             question_md="Why?", answer_md=f"{EXCHANGE} {UNRELATED}")
        connection.commit()
    pads = Batches(repository)
    pads.pad(PAD, {"op": "create_pad", "kind": "running", "title": "notes"})
    pads.pad(PAD, {"op": "insert_block", "block_id": "b_text", "kind": "text", "provenance": "learner",
                   "position_key": "a0", "body_md": f"{BLOCK} my words", "payload": {}, "version_id": "v_text"},
             {"op": "insert_block", "block_id": "b_table", "kind": "compare_table", "provenance": "learner",
              "position_key": "a1", "body_md": "", "version_id": "v_table",
              "payload": {"rows": [{"cells": [{"text": f"{CELL} quoted", "extraction_id": BOOK, "span_id": "s_cov"}]}]}})
    if sibling:
        from tests.helpers import add_followup_item

        add_followup_item(paths.root)
    if solution_span is not None:
        import json

        with closing(connect(paths.sqlite_path)) as connection:
            connection.execute(
                "INSERT INTO source_exercise_imports (id, extraction_id, span_ids_json, practice_item_id, key_status, "
                "verification_json, status, caller, created_at, updated_at) VALUES ('sei_veil', ?, '[]', ?, "
                "'book_solution', ?, 'written', 'reader', '2026-05-19T09:00:00Z', '2026-05-19T09:00:00Z')",
                (BOOK, ITEM, json.dumps({"book_solution": {"span_ids": [solution_span], "quote_found": True}})))
            connection.commit()
    yesterday = (datetime.now(UTC) - timedelta(days=1)).date().isoformat()
    commitment = C.create_commitment(
        repository, action="test_me_later", intent_text="check the CDF later",
        targets=[{"target_kind": "learning_object", "target_ref": LO, "role": "required"}] if sibling
        else [{"target_kind": "legacy_practice_item", "target_ref": ITEM, "role": "required"}],
        depth_preset="keep_in_touch", client_idempotency_key="veil", due_hint=yesterday,
        provenance={"extraction_id": BOOK, "anchor_span_ids": ["s_give"]},
        # Made the day before it falls due, as a real check is: an opening during it is after its creation.
        clock=FrozenClock(datetime.now(UTC) - timedelta(days=2))).id
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.post_attempt_worker.autostart = False
    session = call(ctx, "start_session", {"energy": "medium"})["sessionId"]
    return VeilVault(paths, ctx, session, repository, commitment, pads)


def seed_source_object(repository: Repository) -> str:
    """A source object on the book (a model's definition citing the covered passage), its words planted."""

    object_id = repository.create_source_object(source_id="src_book")
    repository.append_source_object_version(
        source_object_id=object_id,
        version={"revision_id": "rev_book", "object_type": "definition", "exact_text": f"{OBJECT_QUOTE} the CDF",
                 "content": {"content_md": f"{OBJECT_CONTENT} explained"}, "model_provenance": {"model": "fake"}},
        citations=[{"span_id": "s_cov", "exact_quote": f"{OBJECT_CITED} quoted"}])
    return object_id


def annotate(vault: VeilVault, span: str, quote: str, note: str | None = None) -> str:
    """A highlight on the book's passage, or with ``note`` a note (an interpretation) on it."""

    reply = vault.call("reader.create_annotation", {
        "sourceId": "src_book", "revisionId": "rev_book", "extractionId": BOOK,
        "annotationType": "interpretation" if note else "highlight", **({"learnerText": note} if note else {}),
        "rawSelection": {"nodes": [{"spanId": span, "quote": quote}]}})
    return reply.get("annotationId") or reply["annotation_id"]


def seed_chapter(repository: Repository) -> None:
    """A suggested chapter on the video, its title planted, on no learning object (a chapter on the check's LO is
    already neutral wherever a check is due on it: the goal lens's mask)."""

    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO video_chapters (chapter_id, extraction_id, source_id, t0, t1, title, lo_ids_json, state, "
            "judgment_ref, suggested_at) VALUES ('ch_veil', ?, 'src_video', 0, 5, ?, ?, 'suggested', 'jl_veil', "
            "'2026-11-23T09:00:00Z')", (VIDEO, f"{CHAPTER} the CDF", "[]"))
        connection.commit()


def texts_of(reply: Any) -> str:
    import json

    return json.dumps(reply, default=str)


__all__ = ["BLOCK", "BOOK", "CAPTION", "CELL", "CHAPTER", "COVERED", "EXCHANGE", "EXPECTED", "GIVE", "HIDDEN", "ITEM", "LO",
           "NOTE", "OBJECT_CITED", "OBJECT_CONTENT", "OBJECT_QUOTE", "PAD", "PLAIN", "UNRELATED", "VIDEO", "VeilVault",
           "WITHHELD_PLANTS", "annotate", "covered_sections", "seed_chapter", "seed_source_object", "texts_of", "veil_vault"]
