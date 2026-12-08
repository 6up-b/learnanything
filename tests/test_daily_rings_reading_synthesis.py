"""Reading & Synthesis, the Calm Daily Rings' outer arc, counts what the learner wrote, marked or read today (owner,
2026-12-07): a pad write, their own ink, a Reader note or highlight, a teach-back or spoken explain-back, five minutes
of active reading, or a Reading Path section pass. Each kind is named in the ring's ``sources``; the ring stays
display-only (computed on read) with its target 1, and a vault without a kind's table still answers."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

from learnloop.clock import FrozenClock
from learnloop.daily_plan.adherence.rings import (
    READING_MINUTES_TO_CLOSE,
    SYNTHESIS_SOURCES,
    compute_daily_rings,
    synthesis_counts,
)
from learnloop.db.connection import connect
from learnloop.reader.reader_inquiry import record_activity
from tests.ink_helpers import STROKES, ink_pad
from tests.reader_rd4_helpers import PAD, insert, pad_vault

DAY = "2026-12-07"
AT = f"{DAY}T10:00:00Z"


def _ring(repository, day: str) -> dict:
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return compute_daily_rings(connection, day)["rings"]


def _day_of(repository, sql: str) -> str:
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return str(connection.execute(sql).fetchone()[0])[:10]


def _raw(repository) -> sqlite3.Connection:
    """A plain connection without foreign keys, for rows whose real writer needs a whole session around it."""

    return sqlite3.connect(repository.sqlite_path)


def test_nothing_today_leaves_the_ring_open_with_no_sources(tmp_path):
    _paths, repository, _batches = pad_vault(tmp_path)
    ring = _ring(repository, DAY)["reading_synthesis"]
    assert ring["closed"] is False and ring["progress"] == 0.0 and ring["sources"] == []
    assert ring["target"] == 1 and ring["reading_minutes"] == 0.0
    assert ring["reading_minutes_to_close"] == READING_MINUTES_TO_CLOSE == 5


def test_the_learners_ink_in_a_pad_closes_it_but_not_the_empty_ink_line_itself(tmp_path):
    _paths, repository, _batches, client = ink_pad(tmp_path)
    # The fresh ink line is an ``ink_transcription`` block (the model's reading's place): not the learner's writing.
    day = _day_of(repository, "SELECT created_at FROM pad_block_versions WHERE block_id = 'b1'")
    assert _ring(repository, day)["reading_synthesis"]["sources"] == []
    client.save("ink_1", STROKES, block_id="b1")
    day = _day_of(repository, "SELECT created_at FROM ink_strokes WHERE ink_id = 'ink_1'")
    ring = _ring(repository, day)["reading_synthesis"]
    assert ring["closed"] is True and ring["sources"] == ["ink"]


def test_an_erase_is_not_ink_written(tmp_path):
    _paths, repository, batches, client = ink_pad(tmp_path)
    client.save("ink_1", STROKES[:1], block_id="b1")
    batches.pad(PAD, {"op": "erase_ink", "block_id": "b1", "stroke_ids": ["s1"], "erase_id": "er_1"})
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        day = str(connection.execute("SELECT created_at FROM ink_strokes WHERE ink_id = 'er_1'").fetchone()[0])[:10]
        assert synthesis_counts(connection, day)["ink"] == 1


def test_a_learner_pad_write_still_closes_it_as_pad(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    batches.pad(PAD, {"op": "create_pad", "kind": "running", "title": "notes"})
    batches.pad(PAD, insert("t1", "the kernel is a subspace"))
    day = _day_of(repository, "SELECT created_at FROM pad_block_versions WHERE block_id = 't1'")
    assert _ring(repository, day)["reading_synthesis"]["sources"] == ["pad"]


def test_a_reader_note_or_highlight_the_learner_made_closes_it_and_a_models_does_not(tmp_path):
    _paths, repository, _batches = pad_vault(tmp_path)
    with closing(_raw(repository)) as connection:
        for annotation_id, authorship, ordinal, created in [
            ("ann_ai", "ai", 1, AT),                          # the model's mark
            ("ann_old", "learner", 1, "2026-12-01T09:00:00Z"),  # an older note...
            ("ann_old", "learner", 2, AT),                    # ...edited today is not a new one
        ]:
            connection.execute("INSERT OR IGNORE INTO source_annotations (id, source_id, created_at) VALUES (?, 'src', ?)",
                               (annotation_id, created))
            connection.execute(
                "INSERT INTO source_annotation_versions (id, annotation_id, version_ordinal, annotation_type, "
                "learner_text, authorship, created_at) VALUES (?, ?, ?, 'highlight', 'x', ?, ?)",
                (f"{annotation_id}_v{ordinal}", annotation_id, ordinal, authorship, created))
        connection.commit()
    assert _ring(repository, DAY)["reading_synthesis"]["sources"] == []
    with closing(_raw(repository)) as connection:
        connection.execute("INSERT INTO source_annotations (id, source_id, created_at) VALUES ('ann_1', 'src', ?)", (AT,))
        connection.execute(
            "INSERT INTO source_annotation_versions (id, annotation_id, version_ordinal, annotation_type, learner_text, "
            "authorship, created_at) VALUES ('ann_1_v1', 'ann_1', 1, 'question', 'why rank?', 'learner', ?)", (AT,))
        connection.commit()
    ring = _ring(repository, DAY)["reading_synthesis"]
    assert ring["closed"] is True and ring["sources"] == ["note"] and ring["current"] == 1


def test_a_teach_back_attempt_closes_it(tmp_path):
    _paths, repository, _batches = pad_vault(tmp_path)
    with closing(_raw(repository)) as connection:
        connection.execute(
            "INSERT INTO practice_attempts (id, practice_item_id, learning_object_id, subject, concept, practice_mode, "
            "attempt_type, learner_answer_md, evidence_facets_json, evidence_weights_json, rubric_score, correctness, "
            "confidence, latency_seconds, hints_used, created_at, updated_at) VALUES ('att_tb', 'pi', 'lo', 'la', "
            "'SVD', 'recall', 'teach_back', 'transcript', '[]', '{}', 0.8, 0.8, 4, 60, 0, ?, ?)", (AT, AT))
        connection.commit()
    ring = _ring(repository, DAY)["reading_synthesis"]
    assert ring["closed"] is True and ring["sources"] == ["teach_back"]


def test_a_spoken_explain_back_counts_as_a_teach_back_not_a_pad_write(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    batches.pad(PAD, {"op": "create_pad", "kind": "running", "title": "notes"})
    batches.pad(PAD, insert("sp1", "so the kernel is", kind="spoken", provenance="spoken_transcription"))
    day = _day_of(repository, "SELECT created_at FROM pad_block_versions WHERE block_id = 'sp1'")
    assert _ring(repository, day)["reading_synthesis"]["sources"] == ["teach_back"]


def test_five_minutes_of_active_reading_closes_it_and_four_do_not(tmp_path):
    _paths, repository, _batches = pad_vault(tmp_path)
    at = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)

    def visit(visit_id: str, active: int, when: datetime) -> None:
        record_activity(repository, [
            {"kind": "reader_view_opened", "payload": {"visit_id": visit_id, "extraction_id": "ext"}},
            {"kind": "reader_view_closed",
             "payload": {"visit_id": visit_id, "extraction_id": "ext", "activeSeconds": active, "idle_seconds": 900}},
        ], clock=FrozenClock(when))

    visit("v1", 4 * 60, at)
    visit("v_yesterday", 30 * 60, at - timedelta(days=1))
    rings = _ring(repository, DAY)
    assert rings["reading_synthesis"]["reading_minutes"] == 4.0
    assert rings["reading_synthesis"]["sources"] == [] and rings["show_up"]["closed"] is False
    visit("v2", 60, at + timedelta(minutes=30))
    rings = _ring(repository, DAY)
    ring = rings["reading_synthesis"]
    assert ring["reading_minutes"] == 5.0 and ring["sources"] == ["reading_time"] and ring["closed"] is True
    assert ring["current"] == 1 and ring["progress"] == 1.0
    assert rings["show_up"]["closed"] is True  # five minutes reading is showing up


def test_a_section_pass_still_closes_it_and_sources_keep_their_order(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    batches.pad(PAD, {"op": "create_pad", "kind": "running", "title": "notes"})
    batches.pad(PAD, insert("t1", "a line"))
    day = _day_of(repository, "SELECT created_at FROM pad_block_versions WHERE block_id = 't1'")
    with closing(_raw(repository)) as connection:
        connection.execute(
            "INSERT INTO reading_path_section_passes (pass_id, extraction_id, section_id, completed_at, created_at, "
            "updated_at) VALUES ('pass_1', 'ext', 'sec', ?, ?, ?)", (f"{day}T11:00:00Z", AT, AT))
        connection.commit()
    ring = _ring(repository, day)["reading_synthesis"]
    assert ring["sources"] == ["pad", "section"]
    assert list(SYNTHESIS_SOURCES) == ["pad", "ink", "note", "teach_back", "reading_time", "section"]
    assert ring["target"] == 1 and ring["progress"] == 1.0


def test_a_vault_without_any_of_the_tables_still_answers():
    connection = sqlite3.connect(":memory:")
    try:
        counts = synthesis_counts(connection, DAY)
        assert counts == dict.fromkeys(SYNTHESIS_SOURCES, 0)
        ring = compute_daily_rings(connection, DAY)["rings"]["reading_synthesis"]
        assert ring["sources"] == [] and ring["closed"] is False and ring["reading_minutes"] == 0.0
    finally:
        connection.close()
