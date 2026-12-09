"""Immutable inputs of the lesson-weight fit. All writes use the caller's transaction."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import asdict, dataclass

from learnloop.grading_epochs import GradingEpoch, current_epoch


@dataclass(frozen=True)
class GradeCurve:
    attempt_id: str
    epoch_key: str
    grading_revision: int | None
    item_a: float | None
    item_b: float | None
    algorithm_version: str | None
    provenance: str

    def trace(self) -> dict:
        return asdict(self)


def _epochs(connection: sqlite3.Connection, attempt_id: str) -> list[dict]:
    return [dict(row) for row in connection.execute(
        "SELECT id, created_at, grading_revision, superseded_at FROM grading_evidence WHERE attempt_id = ?",
        (attempt_id,))]


def _key(epoch: GradingEpoch | None) -> tuple[str, int | None]:
    # An attempt without criterion evidence has no grading revision to attribute to it.
    return (epoch.key, epoch.revision) if epoch else ("no_evidence", None)


def current_curve(connection: sqlite3.Connection, attempt_id: str) -> GradeCurve:
    key, revision = _key(current_epoch(_epochs(connection, attempt_id)))
    row = connection.execute(
        "SELECT item_a, item_b, algorithm_version, provenance FROM attempt_grade_curves "
        "WHERE attempt_id = ? AND epoch_key = ?", (attempt_id, key)).fetchone()
    if row is None:
        return GradeCurve(attempt_id, key, revision, None, None, None, "missing_capture")
    return GradeCurve(attempt_id, key, revision, *row)


def _insert(connection: sqlite3.Connection, attempt_id: str, key: str, revision: int | None,
            a: float | None, b: float | None, version: str, provenance: str) -> None:
    connection.execute(
        "INSERT INTO attempt_grade_curves(attempt_id, epoch_key, grading_revision, item_a, item_b, "
        "algorithm_version, provenance) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (attempt_id, key, revision, a, b, version, provenance))


def capture_grade_curve(connection: sqlite3.Connection, attempt_id: str,
                        prediction: Mapping[str, float], version: str) -> None:
    """The curve the current epoch's grade was applied with. An epoch keeps the curve it was first applied with: a
    later application of the same epoch (a held grade released without a new revision, a code path below the grading
    revisions' tag) records nothing new."""

    key, revision = _key(current_epoch(_epochs(connection, attempt_id)))
    if connection.execute("SELECT 1 FROM attempt_grade_curves WHERE attempt_id = ? AND epoch_key = ?",
                          (attempt_id, key)).fetchone() is not None:
        return
    _insert(connection, attempt_id, key, revision, prediction["a"], prediction["b"], version, "graded")
