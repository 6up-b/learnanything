"""Teacher lesson persistence (migration 234).

The lesson ledger (``lessons``, ``lesson_turns``, ``lesson_plans``: append-only,
a lesson closes once), the raw turn text (``lesson_turn_payloads``), and the
check and lesson receipts (``lesson_checks``, ``lesson_receipts``: append-only).
The callers own the transaction. The DERIVED weight tables are written only by
``learner.lesson_weight``.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any

from learnloop.db import evidence_order
from learnloop.ids import new_ulid


def _dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def _row(cursor: sqlite3.Cursor, row: Sequence[Any]) -> dict[str, Any]:
    return {description[0]: value for description, value in zip(cursor.description, row, strict=True)}


def payload_hash(payload: Any) -> str:
    return hashlib.sha256(_dumps(payload).encode("utf-8")).hexdigest()


def insert_lesson(connection: sqlite3.Connection, row: Mapping[str, Any]) -> str:
    lesson_id = str(row.get("id") or f"les_{new_ulid().lower()}")
    connection.execute(
        "INSERT INTO lessons(id, driver, origin, origin_ref, entry, goal_text, goal_json, learning_object_ids_json, "
        "doctrine_version, brief_version, route, model, algorithm_version, opened_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (lesson_id, row["driver"], row["origin"], row.get("origin_ref"), row["entry"], row["goal_text"],
         _dumps(row["goal"]), _dumps(list(row["learning_object_ids"])), row["doctrine_version"],
         row["brief_version"], row.get("route"), row.get("model"), row["algorithm_version"], row["opened_at"]))
    return lesson_id


def close_lesson(connection: sqlite3.Connection, lesson_id: str, *, reason: str, closed_at: str) -> bool:
    cursor = connection.execute(
        "UPDATE lessons SET closed_at = ?, close_reason = ? WHERE id = ? AND closed_at IS NULL",
        (closed_at, reason, lesson_id))
    return cursor.rowcount == 1


def lesson(connection: sqlite3.Connection, lesson_id: str) -> dict[str, Any] | None:
    cursor = connection.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,))
    row = cursor.fetchone()
    if row is None:
        return None
    out = _row(cursor, row)
    out["goal"] = json.loads(out.pop("goal_json") or "{}")
    out["learning_object_ids"] = json.loads(out.pop("learning_object_ids_json") or "[]")
    return out


def lessons_on(connection: sqlite3.Connection, learning_object_ids: Sequence[str], *, closed_only: bool = True,
               exclude: str | None = None) -> list[dict[str, Any]]:
    """Lessons whose LOs meet ``learning_object_ids``, newest first."""

    wanted = set(learning_object_ids)
    cursor = connection.execute("SELECT * FROM lessons ORDER BY opened_at DESC, id DESC")
    out = []
    for row in cursor.fetchall():
        data = _row(cursor, row)
        if exclude is not None and data["id"] == exclude:
            continue
        if closed_only and data["closed_at"] is None:
            continue
        los = json.loads(data["learning_object_ids_json"] or "[]")
        if wanted & set(los):
            data["learning_object_ids"] = los
            data["goal"] = json.loads(data["goal_json"] or "{}")
            out.append(data)
    return out


def next_seq(connection: sqlite3.Connection, lesson_id: str) -> int:
    row = connection.execute("SELECT COALESCE(MAX(seq), 0) FROM lesson_turns WHERE lesson_id = ?", (lesson_id,)).fetchone()
    return int(row[0]) + 1


def append_turn(connection: sqlite3.Connection, *, lesson_id: str, actor: str, action: str, validation: str,
                refs: Mapping[str, Any] | None, payload: Any, created_at: str) -> dict[str, Any]:
    turn_id = f"lt_{new_ulid().lower()}"
    seq = next_seq(connection, lesson_id)
    digest = payload_hash(payload) if payload is not None else None
    connection.execute(
        "INSERT INTO lesson_turns(id, lesson_id, seq, actor, action, validation, refs_json, payload_hash, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (turn_id, lesson_id, seq, actor, action, validation, _dumps(dict(refs or {})), digest, created_at))
    if payload is not None:
        connection.execute(
            "INSERT INTO lesson_turn_payloads(turn_id, lesson_id, payload_json, created_at) VALUES (?, ?, ?, ?)",
            (turn_id, lesson_id, _dumps(payload), created_at))
    return {"id": turn_id, "seq": seq}


def turns(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]:
    cursor = connection.execute(
        "SELECT t.id, t.seq, t.actor, t.action, t.validation, t.refs_json, t.created_at, p.payload_json "
        "FROM lesson_turns t LEFT JOIN lesson_turn_payloads p ON p.turn_id = t.id "
        "WHERE t.lesson_id = ? ORDER BY t.seq", (lesson_id,))
    out = []
    for row in cursor.fetchall():
        data = _row(cursor, row)
        data["refs"] = json.loads(data.pop("refs_json") or "{}")
        payload = data.pop("payload_json")
        data["payload"] = json.loads(payload) if payload else None
        out.append(data)
    return out


def insert_plan(connection: sqlite3.Connection, *, lesson_id: str, outline: Any, created_at: str) -> int:
    row = connection.execute("SELECT COALESCE(MAX(version), 0) FROM lesson_plans WHERE lesson_id = ?",
                             (lesson_id,)).fetchone()
    version = int(row[0]) + 1
    connection.execute(
        "INSERT INTO lesson_plans(id, lesson_id, version, outline_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (f"lp_{new_ulid().lower()}", lesson_id, version, _dumps(outline), created_at))
    return version


def plans(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT version, outline_json, created_at FROM lesson_plans WHERE lesson_id = ? ORDER BY version",
        (lesson_id,)).fetchall()
    return [{"version": int(row[0]), "outline": json.loads(row[1]), "created_at": row[2]} for row in rows]


def insert_check(connection: sqlite3.Connection, row: Mapping[str, Any]) -> str:
    check_id = str(row.get("id") or f"lc_{new_ulid().lower()}")
    connection.execute(
        "INSERT INTO lesson_checks(id, lesson_id, node_id, check_ref, learning_object_id, minted_item_id, status, "
        "attempt_id, correctness, tap, hedge, predicted_success, predicted_source, mass_learned, mass_applied, "
        "forecast_correct_key, forecast_retained_key, weight_inputs_json, created_at, evidence_seq) "
        f"VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, {evidence_order.NEXT})",
        (check_id, row["lesson_id"], row["node_id"], row["check_ref"], row["learning_object_id"],
         row["minted_item_id"], row["status"], row.get("attempt_id"), row.get("correctness"), row.get("tap"),
         row.get("hedge"), row.get("predicted_success"), row.get("predicted_source"), row.get("mass_learned"),
         row.get("mass_applied"), row.get("forecast_correct_key"), row.get("forecast_retained_key"),
         _dumps(dict(row.get("weight_inputs") or {})), row["created_at"]))
    return check_id


def checks(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]:
    cursor = connection.execute("SELECT * FROM lesson_checks WHERE lesson_id = ? ORDER BY created_at, id", (lesson_id,))
    out = []
    for row in cursor.fetchall():
        data = evidence_order.hide(_row(cursor, row))
        data["weight_inputs"] = json.loads(data.pop("weight_inputs_json") or "{}")
        out.append(data)
    return out


def insert_receipt(connection: sqlite3.Connection, *, lesson_id: str, version: str, close_reason: str,
                   receipt: Mapping[str, Any], created_at: str) -> None:
    connection.execute(
        "INSERT INTO lesson_receipts(lesson_id, receipt_version, close_reason, receipt_json, created_at) "
        "VALUES (?, ?, ?, ?, ?)", (lesson_id, version, close_reason, _dumps(dict(receipt)), created_at))


def receipt(connection: sqlite3.Connection, lesson_id: str) -> dict[str, Any] | None:
    row = connection.execute("SELECT receipt_json FROM lesson_receipts WHERE lesson_id = ?", (lesson_id,)).fetchone()
    return json.loads(row[0]) if row is not None else None


# --- open lessons (migration 282): an open lesson's partial receipts -------------------------------------------------

#: A final receipt's ``delayed_checks`` entry that re-lists a check a partial receipt committed carries the partial
#: receipt's ``seq`` under this key: the check was committed then, and every reader takes it from the partial receipt.
FROM_PARTIAL = "partial_receipt"


def partial_present(connection: sqlite3.Connection) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_partial_receipts'"
                              ).fetchone() is not None


def insert_partial_receipt(connection: sqlite3.Connection, *, lesson_id: str, seq: int, version: str,
                           session_ended_at: str, receipt: Mapping[str, Any], algorithm_version: str,
                           created_at: str) -> bool:
    """One boundary's partial receipt; False when the lesson's receipt for that ``seq`` exists (another boundary at
    the same turn wrote it first: the table's UNIQUE key)."""

    cursor = connection.execute(
        "INSERT OR IGNORE INTO lesson_partial_receipts(id, lesson_id, seq, receipt_version, session_ended_at, "
        "receipt_json, algorithm_version, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (f"lpr_{new_ulid().lower()}", lesson_id, int(seq), version, session_ended_at, _dumps(dict(receipt)),
         algorithm_version, created_at))
    return cursor.rowcount == 1


def partial_receipts(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]:
    """A lesson's partial receipts, oldest first, each with ``receipt`` parsed; [] before migration 282."""

    if not partial_present(connection):
        return []
    cursor = connection.execute(
        "SELECT id, lesson_id, seq, receipt_version, session_ended_at, receipt_json, algorithm_version, created_at "
        "FROM lesson_partial_receipts WHERE lesson_id = ? ORDER BY seq", (lesson_id,))
    out = []
    for raw in cursor.fetchall():
        row = _row(cursor, raw)
        row["receipt"] = json.loads(row.pop("receipt_json") or "{}")
        out.append(row)
    return out


def partial_retention_dues(connection: sqlite3.Connection) -> dict[tuple[str, str], str]:
    """Every retention check a partial receipt committed, ``(lesson id, node id) -> due`` ({} before migration 282):
    the checks screened when they are served (``scheduling.lesson_delayed_serve``)."""

    if not partial_present(connection):
        return {}
    out: dict[tuple[str, str], str] = {}
    for lesson_id, raw in connection.execute("SELECT lesson_id, receipt_json FROM lesson_partial_receipts ORDER BY seq"):
        for entry in json.loads(raw or "{}").get("delayed_checks") or ():
            if entry.get("purpose") == "retention" and entry.get("node_id") and entry.get("due"):
                out.setdefault((str(lesson_id), str(entry["node_id"])), str(entry["due"]))
    return out


#: A screen at serve that let its check through (``lesson_delayed_screens.verdict``); any other verdict is its gate.
SCREEN_PASSED = "passed"


def insert_delayed_screen(connection: sqlite3.Connection, *, lesson_id: str, node_id: str, item_id: str, turn: int,
                          verdict: str, screen: Mapping[str, Any], algorithm_version: str, created_at: str) -> bool:
    """One screen at serve of a partial receipt's generated check; False when that check has one at that turn."""

    cursor = connection.execute(
        "INSERT OR IGNORE INTO lesson_delayed_screens(id, lesson_id, node_id, purpose, item_id, turn_seq, verdict, "
        "screen_json, algorithm_version, created_at) VALUES (?, ?, ?, 'retention', ?, ?, ?, ?, ?, ?)",
        (f"lds_{new_ulid().lower()}", lesson_id, node_id, item_id, int(turn), verdict, _dumps(dict(screen)),
         algorithm_version, created_at))
    return cursor.rowcount == 1


def latest_passing_screen(connection: sqlite3.Connection, lesson_id: str, node_id: str) -> int | None:
    """The lesson turn its latest passing screen at serve read, for a partial receipt's generated check; None when it
    has none (or before migration 282)."""

    if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_delayed_screens'"
                          ).fetchone() is None:
        return None
    row = connection.execute("SELECT MAX(turn_seq) FROM lesson_delayed_screens WHERE lesson_id = ? AND node_id = ? "
                             "AND purpose = 'retention' AND verdict = ?", (lesson_id, node_id, SCREEN_PASSED)).fetchone()
    return None if row is None or row[0] is None else int(row[0])


def receipt_check_entries(connection: sqlite3.Connection, *, until: str) -> list[tuple[str, str, list[dict[str, Any]]]]:
    """Every receipt written by ``until`` that commits delayed checks, oldest first: ``(lesson id, after, entries)``,
    ``after`` the instant from which an attempt on an entry's item answers it (the lesson's close for a final
    receipt, its write for a partial one). A final receipt's entry re-listing a partial receipt's check
    (:data:`FROM_PARTIAL`) is left out: its partial receipt gives it, once. Without partial receipts (below the
    open-lessons tag) the final receipts as they were always read."""

    def checks_of(raw: Any) -> list[dict[str, Any]]:
        # An unreadable receipt commits nothing a reader can name (the delivery reader's rule since mvp-0.62).
        try:
            return list(json.loads(raw or "{}").get("delayed_checks") or ())
        except ValueError:
            return []

    rows: list[tuple[str, str, str, list[dict[str, Any]]]] = []
    for lesson_id, raw, written, closed in connection.execute(
            "SELECT r.lesson_id, r.receipt_json, r.created_at, l.closed_at FROM lesson_receipts r "
            "JOIN lessons l ON l.id = r.lesson_id WHERE r.created_at <= ? ORDER BY r.created_at, r.lesson_id",
            (until,)):
        entries = [entry for entry in checks_of(raw) if FROM_PARTIAL not in entry]
        rows.append((str(written), str(lesson_id), str(closed or written), entries))
    if partial_present(connection):
        for lesson_id, raw, written in connection.execute(
                "SELECT lesson_id, receipt_json, created_at FROM lesson_partial_receipts WHERE created_at <= ? "
                "ORDER BY created_at, lesson_id, seq", (until,)):
            rows.append((str(written), str(lesson_id), str(written), checks_of(raw)))
        rows.sort(key=lambda row: (row[0], row[1]))
    return [(lesson_id, after, entries) for _written, lesson_id, after, entries in rows]


def pending_delayed_checks(connection: sqlite3.Connection, *, at: str, config: Any = None) -> list[dict[str, Any]]:
    """Teacher TE3b (spec_teacher_v1 rev 5 §15.1a, owner decision 5): every lesson delayed check committed by a
    receipt written by ``at`` and not yet answered as of ``at`` (no attempt on its item after the lesson closed, known
    at or before ``at``: the availability predicate, a decision-time read), oldest receipt first: ``{lesson_id,
    learning_object_id, item_id, purpose, due}``. None before migration 234. Ids, dates and purposes only. At the open-lessons tag a
    lesson's partial receipts commit checks too (:func:`receipt_check_entries`)."""

    from learnloop.db.attempt_availability import attempt_time_sql

    if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_receipts'"
                          ).fetchone() is None:
        return []
    known = attempt_time_sql(config)
    out: list[dict[str, Any]] = []
    for lesson_id, after, entries in receipt_check_entries(connection, until=at):
        for entry in entries:
            if entry.get("source") == "generated":
                # A generated check: its question was written after the receipt; it is pending once the ledger says
                # ready
                # (by ``at``), and never while it is still being written, missing or exposed.
                entry = {**entry, **_generated_ready(connection, str(lesson_id), entry, at)}
            item = entry.get("item_id")
            lo = entry.get("learning_object_id")
            if not entry.get("commitment_id") or not item or not lo:
                continue
            answered = connection.execute(
                f"SELECT 1 FROM practice_attempts WHERE practice_item_id = ? AND created_at > ? AND {known} <= ? "
                "LIMIT 1", (item, after, at)).fetchone()
            if answered is None:
                out.append({"lesson_id": str(lesson_id), "learning_object_id": str(lo), "item_id": str(item),
                            "purpose": entry.get("purpose"), "due": entry.get("due")})
    return out


def _generated_ready(connection: sqlite3.Connection, lesson_id: str, entry: Mapping[str, Any],
                     at: str) -> dict[str, Any]:
    """A generated check's question, commitment and date when it is ready by ``at`` and not missing or exposed by
    then; else no question (so it is not pending)."""

    none = {"item_id": None, "commitment_id": None}
    if not delayed_present(connection):
        return none
    rows = {str(row[0]): row for row in connection.execute(
        "SELECT event, item_id, commitment_id, due FROM lesson_delayed_checks WHERE lesson_id = ? AND node_id = ? "
        "AND purpose = ? AND created_at <= ?", (lesson_id, str(entry.get("node_id")), str(entry.get("purpose")), at))}
    if "ready" not in rows or "missing" in rows or "exposed" in rows:
        return none
    ready = rows["ready"]
    return {"item_id": ready[1], "commitment_id": ready[2], "due": ready[3]}


# --- the teacher's episode log (migration 247): the episode log and the lesson screen's intervals -------------------

#: An episode's columns set at its opening (everything but the closing fields).
EPISODE_OPEN_COLUMNS: tuple[str, ...] = (
    "id", "lesson_id", "kind", "opened_by", "node_id", "learning_object_id", "opened_at", "hypothesis_count",
    "hypothesis_hash", "hypothesis_payload_id", "repair_class", "teacher_p", "teacher_forecast_receipt_id",
    "predicted_success", "predicted_low", "predicted_high", "predicted_source", "mastery_mean", "mastery_variance",
    "open_misconceptions", "open_hypotheses", "open_ids_json", "origin", "origin_decision_id", "objective_trace_id",
    "generation_job_id", "generated_item_id", "gap_job_id", "created_lo_id", "experiment_assignment_ids_json",
    "episode_version", "created_at",
)
#: The closing fields, set once (the table's close-once trigger).
EPISODE_CLOSE_COLUMNS: tuple[str, ...] = (
    "closed_at", "close_reason", "active_seconds", "elapsed_seconds", "unreported_seconds", "missing_intervals",
    "minutes_source", "outcome_attempt_id", "outcome_correctness", "recheck_attempt_id", "gap_result", "lo_undo_state",
    # Migration 248: a probe's refusal reason, and its generated item (unknown at the opening; set
    # once with the close, from NULL only).
    "refusal_reason", "generated_item_id",
)


def episode_tables_present(connection: sqlite3.Connection) -> bool:
    rows = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name IN "
                              "('lesson_episodes', 'lesson_activity_intervals')").fetchall()
    return len(rows) == 2


def insert_episode(connection: sqlite3.Connection, row: Mapping[str, Any]) -> bool:
    """One episode at its opening; False when its opening action already has one (a recovered action)."""

    values = {**{column: None for column in EPISODE_OPEN_COLUMNS}, **{k: v for k, v in row.items()
                                                                      if k in EPISODE_OPEN_COLUMNS}}
    values["open_ids_json"] = _dumps(dict(row.get("open_ids") or {}))
    values["experiment_assignment_ids_json"] = _dumps(list(row.get("experiment_assignment_ids") or []))
    marks = ", ".join("?" for _ in EPISODE_OPEN_COLUMNS)
    cursor = connection.execute(
        f"INSERT OR IGNORE INTO lesson_episodes({', '.join(EPISODE_OPEN_COLUMNS)}) VALUES ({marks})",
        [values[column] for column in EPISODE_OPEN_COLUMNS])
    return cursor.rowcount == 1


def close_episode(connection: sqlite3.Connection, episode_id: str, fields: Mapping[str, Any]) -> bool:
    """Set an open episode's closing fields once; False when it was already closed."""

    columns = [column for column in EPISODE_CLOSE_COLUMNS if column in fields]
    if "closed_at" not in columns or "close_reason" not in columns:
        raise ValueError("an episode closes with closed_at and close_reason")
    cursor = connection.execute(
        f"UPDATE lesson_episodes SET {', '.join(f'{column} = ?' for column in columns)} "
        "WHERE id = ? AND closed_at IS NULL", [*[fields[column] for column in columns], episode_id])
    return cursor.rowcount == 1


def episodes(connection: sqlite3.Connection, lesson_id: str | None = None) -> list[dict[str, Any]]:
    where, params = ("WHERE lesson_id = ? ", (lesson_id,)) if lesson_id is not None else ("", ())
    cursor = connection.execute(f"SELECT * FROM lesson_episodes {where}ORDER BY opened_at, id", params)
    out = []
    for row in cursor.fetchall():
        data = _row(cursor, row)
        data["open_ids"] = json.loads(data.pop("open_ids_json") or "{}")
        data["experiment_assignment_ids"] = json.loads(data.pop("experiment_assignment_ids_json") or "[]")
        out.append(data)
    return out


def insert_interval(connection: sqlite3.Connection, row: Mapping[str, Any]) -> bool:
    """One activity interval; False when its (lesson, screen session, seq) is already recorded (a resend)."""

    cursor = connection.execute(
        "INSERT OR IGNORE INTO lesson_activity_intervals(id, lesson_id, screen_session, seq, started_at, ended_at, "
        "seconds, foreground, occurred_at, received_at, receipt_version) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (str(row.get("id") or f"lai_{new_ulid().lower()}"), row["lesson_id"], row["screen_session"], int(row["seq"]),
         row["started_at"], row["ended_at"], float(row["seconds"]), 1 if row["foreground"] else 0,
         row["occurred_at"], row["received_at"], row["receipt_version"]))
    return cursor.rowcount == 1


def intervals(connection: sqlite3.Connection, lesson_id: str | None = None) -> list[dict[str, Any]]:
    where, params = ("WHERE lesson_id = ? ", (lesson_id,)) if lesson_id is not None else ("", ())
    cursor = connection.execute(
        f"SELECT * FROM lesson_activity_intervals {where}ORDER BY started_at, screen_session, seq", params)
    return [_row(cursor, row) for row in cursor.fetchall()]


# --- generated delayed checks (migration 279): a delayed check's commitment and what became of it --------------------

#: The columns of one event row, in insert order.
DELAYED_COLUMNS: tuple[str, ...] = (
    "id", "lesson_id", "node_id", "purpose", "learning_object_id", "event", "source", "item_id", "commitment_id",
    "generation_job_id", "due", "reason", "detail_json", "algorithm_version", "created_at",
)


def delayed_present(connection: sqlite3.Connection) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_delayed_checks'"
                              ).fetchone() is not None


def insert_delayed_event(connection: sqlite3.Connection, row: Mapping[str, Any]) -> bool:
    """One event of a check, at most once per kind (the table's UNIQUE key): a retried write is a no-op, False."""

    values = {**row, "id": row.get("id") or new_ulid(), "detail_json": _dumps(row.get("detail") or {})}
    cursor = connection.execute(
        f"INSERT OR IGNORE INTO lesson_delayed_checks ({', '.join(DELAYED_COLUMNS)}) "
        f"VALUES ({', '.join('?' for _ in DELAYED_COLUMNS)})", [values.get(column) for column in DELAYED_COLUMNS])
    return cursor.rowcount > 0


def delayed_events(connection: sqlite3.Connection, *, lesson_id: str | None = None, item_id: str | None = None,
                   until: str | None = None) -> list[dict[str, Any]]:
    """Events in the order they were written (``created_at``, then id), with ``detail`` parsed; [] before 279."""

    if not delayed_present(connection):
        return []
    clauses, values = [], []
    if lesson_id is not None:
        clauses.append("lesson_id = ?")
        values.append(lesson_id)
    if item_id is not None:
        clauses.append("lesson_id IN (SELECT lesson_id FROM lesson_delayed_checks WHERE item_id = ?)")
        values.append(item_id)
    if until is not None:
        clauses.append("created_at <= ?")
        values.append(until)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    cursor = connection.execute(f"SELECT * FROM lesson_delayed_checks{where} ORDER BY created_at, id", values)
    out = []
    for raw in cursor.fetchall():
        row = _row(cursor, raw)
        row["detail"] = json.loads(row.pop("detail_json") or "{}")
        out.append(row)
    return out


__all__ = [
    "DELAYED_COLUMNS",
    "delayed_events",
    "delayed_present",
    "insert_delayed_event",
    "EPISODE_CLOSE_COLUMNS",
    "EPISODE_OPEN_COLUMNS",
    "append_turn",
    "checks",
    "close_episode",
    "close_lesson",
    "episode_tables_present",
    "episodes",
    "insert_episode",
    "insert_interval",
    "intervals",
    "insert_check",
    "insert_lesson",
    "insert_plan",
    "insert_receipt",
    "lesson",
    "lessons_on",
    "pending_delayed_checks",
    "payload_hash",
    "plans",
    "receipt",
    "turns",
]
