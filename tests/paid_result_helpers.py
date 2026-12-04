"""Shared helpers for the paid-result recovery tests (``learnloop.attempts.paid_results`` through its doors)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.diagnosis_input_provenance_helpers import ProvenanceFake


def fails_once(monkeypatch, module, name: str, message: str = "publication interrupted") -> dict:
    """``module.name`` raises once (inside the door's publication), then behaves as it did."""

    original = getattr(module, name)
    state = {"left": 1}

    def failing(*args, **kwargs):
        if state["left"]:
            state["left"] -= 1
            raise RuntimeError(message)
        return original(*args, **kwargs)

    monkeypatch.setattr(module, name, failing)
    return state


def paid_rows(sqlite_path, door: str) -> list[dict]:
    """Every paid result one door kept, oldest first."""

    with sqlite3.connect(sqlite_path) as connection:
        rows = connection.execute(
            "SELECT result_json FROM model_work_checkpoints WHERE purpose = 'paid_grading_result' "
            "ORDER BY created_at, cache_key").fetchall()
    return [stored for stored in (json.loads(row[0]) for row in rows) if stored["door"] == door]


def edit_criterion(root: Path, item_id: str, old: str, new: str) -> None:
    """Edit one rubric criterion's text in the item's file, keeping its id and points."""

    (path,) = list(Path(root).rglob(f"{item_id}.yaml"))
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def attempt_row(sqlite_path, attempt_id: str) -> dict:
    with sqlite3.connect(sqlite_path) as connection:
        connection.row_factory = sqlite3.Row
        return dict(connection.execute("SELECT * FROM practice_attempts WHERE id = ?", (attempt_id,)).fetchone())


def published_request(sqlite_path, attempt_id: str) -> str:
    """The request the attempt's newest published grade was paid for (its grading publication capture)."""

    with sqlite3.connect(sqlite_path) as connection:
        rows = connection.execute(
            "SELECT json_extract(cutoff_json, '$.request_id') FROM diagnosis_input_captures "
            "WHERE purpose = 'grading_publication' AND owner_id = ? ORDER BY rowid",
            (attempt_id,)).fetchall()
    return rows[-1][0]


def count(sqlite_path, table: str) -> int:
    with sqlite3.connect(sqlite_path) as connection:
        return connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


class RejectedThenValid(ProvenanceFake):
    """The first blind grade grades one criterion twice (schema-valid, refused by the grade's validation); later
    ones are the ordinary fake's."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.blind_grades = 0

    def _blind_grading(self, request, context):
        self.blind_grades += 1
        proposal = super()._blind_grading(request, context)
        if self.blind_grades > 1:
            return proposal
        twice = [*proposal.criterion_evidence, proposal.criterion_evidence[0]]
        return proposal.model_copy(update={"criterion_evidence": twice})
