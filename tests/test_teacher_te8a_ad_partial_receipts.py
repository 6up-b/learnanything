"""Teacher v2 TE8a: AD reads an open lesson's partial receipts (spec_teacher_v2 §8.3 D, §8.4: "a resumed lesson's
partial receipt is never double-counted by AD").

One lesson opportunity per node and LO, from the first receipt that names it: a node a partial receipt recorded is
not listed again from a later partial receipt or the lesson's final receipt, and its source time is the partial
receipt's (when the node became known). The live sweep, a fresh replay of the recorded rows and the rebuild agree.
Synthetic vaults (the TE3a fixtures); no model call.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from typing import Any

from learnloop.adaptive_difficulty import replay as RP
from learnloop.adaptive_difficulty.reading import sweep
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault

from tests.ad23_fakes import LO, ad23_vault

ITEMS = ("pi_l1", "pi_l2", "pi_l3")
OPENED = "2026-10-10T09:40:00.000000Z"
PARTIAL_1 = "2026-10-10T20:00:00.000000Z"
PARTIAL_2 = "2026-10-11T08:00:00.000000Z"
CLOSED = "2026-10-11T10:00:00.000000Z"


def _vault(tmp_path) -> Any:
    return ad23_vault(tmp_path, items=ITEMS, version=LATEST_ALGORITHM_VERSION, ad="selection = false\n",
                      config="[router]\nenabled = false\n")


def _record(lesson_id: str, nodes: list[tuple[str, str]], **extra: Any) -> str:
    return json.dumps({"lesson_id": lesson_id, "nodes": [
        {"id": node, "lo_id": LO, "status": status, "anchors": [], "checks": []} for node, status in nodes],
        "exposure": {"reveals": [], "passages": [], "readings": [], "shown_items": []}, **extra})


def _open(paths: Any, lesson_id: str) -> None:
    with closing(sqlite3.connect(paths.sqlite_path)) as connection:
        connection.execute(
            "INSERT INTO lessons(id, driver, origin, entry, goal_text, goal_json, learning_object_ids_json, "
            "doctrine_version, brief_version, algorithm_version, opened_at) "
            "VALUES (?, 'desktop', 'learner_pick', 'learning_object', 'teach me', ?, ?, 'd', 'b', ?, ?)",
            (lesson_id, json.dumps({"learning_object_ids": [LO]}), json.dumps([LO]), LATEST_ALGORITHM_VERSION,
             OPENED))
        connection.commit()


def _partial(paths: Any, lesson_id: str, seq: int, nodes: list[tuple[str, str]], at: str) -> None:
    with closing(sqlite3.connect(paths.sqlite_path)) as connection:
        connection.execute(
            "INSERT INTO lesson_partial_receipts(id, lesson_id, seq, receipt_version, session_ended_at, receipt_json, "
            "algorithm_version, created_at) VALUES (?, ?, ?, 'lesson_partial_receipt_v1', ?, ?, ?, ?)",
            (f"lpr_{lesson_id}_{seq}", lesson_id, seq, at, _record(lesson_id, nodes, seq=seq),
             LATEST_ALGORITHM_VERSION, at))
        connection.commit()


def _close(paths: Any, lesson_id: str, nodes: list[tuple[str, str]]) -> None:
    with closing(sqlite3.connect(paths.sqlite_path)) as connection:
        connection.execute("UPDATE lessons SET closed_at = ?, close_reason = 'goal_reached' WHERE id = ?",
                           (CLOSED, lesson_id))
        connection.execute("INSERT INTO lesson_receipts(lesson_id, receipt_version, close_reason, receipt_json, "
                           "created_at) VALUES (?, 'lesson_receipt_v1', 'goal_reached', ?, ?)",
                           (lesson_id, _record(lesson_id, nodes), CLOSED))
        connection.commit()


def _opportunities(paths: Any) -> list[tuple[str, str, str, str]]:
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        return [(row["source_table"], row["source_id"], row["subkind"], row["source_written_at"])
                for row in connection.execute(
                    "SELECT * FROM ad_reading_opportunities WHERE kind = 'lesson' ORDER BY source_id")]


def _sweep(paths: Any) -> Any:
    return sweep(load_vault(paths.root), Repository(paths.sqlite_path), as_of="2026-11-06T12:00:00Z",
                 sweep_kind="backfill")


def test_a_resumed_and_finished_lesson_gives_ad_one_opportunity_per_node(tmp_path):
    paths = _vault(tmp_path)
    _open(paths, "les_a")
    _partial(paths, "les_a", 4, [("n1", "landed")], PARTIAL_1)
    _sweep(paths)
    assert _opportunities(paths) == [("lesson_partial_receipts", "les_a/n1", "landed", PARTIAL_1)]
    _partial(paths, "les_a", 9, [("n2", "landed")], PARTIAL_2)
    # The final receipt lists every node again, n1 and n2 with them; n3 was taught after the last session end.
    _close(paths, "les_a", [("n1", "landed"), ("n2", "landed"), ("n3", "taught"), ("n4", "uncertain")])
    _sweep(paths)
    assert _opportunities(paths) == [
        ("lesson_partial_receipts", "les_a/n1", "landed", PARTIAL_1),
        ("lesson_partial_receipts", "les_a/n2", "landed", PARTIAL_2),
        ("lesson_receipts", "les_a/n3", "taught", CLOSED),
    ]
    assert _sweep(paths).written == 0  # idempotent


def test_noticed_only_after_the_close_a_partial_receipt_still_gives_the_node_once(tmp_path):
    """The sweep first runs when both receipts exist: the partial receipt's node is listed once, from it."""

    paths = _vault(tmp_path)
    _open(paths, "les_a")
    _partial(paths, "les_a", 4, [("n1", "landed")], PARTIAL_1)
    _close(paths, "les_a", [("n1", "landed"), ("n2", "landed")])
    _sweep(paths)
    assert [(table, source) for table, source, _subkind, _at in _opportunities(paths)] == [
        ("lesson_partial_receipts", "les_a/n1"), ("lesson_receipts", "les_a/n2")]


def test_replay_of_the_recorded_partial_receipts_equals_the_live_and_rebuilt_state(tmp_path):
    paths = _vault(tmp_path)
    _open(paths, "les_a")
    _partial(paths, "les_a", 4, [("n1", "landed")], PARTIAL_1)
    _close(paths, "les_a", [("n1", "landed"), ("n2", "landed")])
    _sweep(paths)
    vault, repository = load_vault(paths.root), Repository(paths.sqlite_path)
    RP.clear_cache()
    settings = RP.ReplaySettings.from_config(vault.config)
    live = RP.snapshot(vault, repository, settings=settings)
    assert sum(1 for event in live.events.opportunities if event.kind == "lesson") == 2
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        events = RP.load_events(connection, vault, repository, settings=settings)
    fresh = RP.run(events, settings)
    assert live.state_hash() == fresh.state_hash() == RP.run(events, settings).state_hash()
    RP.rebuild(vault, repository)
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        stored = connection.execute("SELECT state_hash FROM ad_state WHERE view = ? AND part = 'summary'",
                                    (RP.VIEW_SUBJECT,)).fetchone()
    assert stored[0] == fresh.subject.bank.state_hash()


def test_without_partial_receipts_the_reading_is_te3as(tmp_path):
    paths = _vault(tmp_path)
    _open(paths, "les_a")
    _close(paths, "les_a", [("n1", "landed"), ("n2", "taught")])
    _sweep(paths)
    assert _opportunities(paths) == [("lesson_receipts", "les_a/n1", "landed", CLOSED),
                                     ("lesson_receipts", "les_a/n2", "taught", CLOSED)]
