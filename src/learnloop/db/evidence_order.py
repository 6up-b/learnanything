"""The one evidence order: a place for every exposure row a later decision compares with a submission.

A row of ``reveal_events``, ``reveal_judgment_inputs``, ``lesson_checks`` or ``source_exposure_events`` takes its place
(``evidence_seq``, migration 285) inside its own INSERT: one more than the largest place used so far. A writing
statement holds SQLite's write lock before it reads, so the subquery sees every committed row and places follow commit
order across connections and processes, on whatever connection a store is handed and inside a caller's transaction
or not; no counter table, no repair at open, nothing for a rebuild to restore (places are row data).

"Used so far" counts the recorded cutoffs (``evidence_submissions.exposure_cutoff``) and application positions
(``evidence_submission_applications.applied_position``) as well as the four ledgers' places: a source's exposure rows
are deleted with it, and a deleted row must never free a place at or below one a record has already seen. A place
above every record is harmless to use again.

Each of the six maxima is a separate lookup on a column that leads an index (the ledgers' partial unique indexes,
whose condition the lookup repeats so the planner may use them, and the records' and applications' own), combined by
SQLite's scalar ``MAX``: six index endpoint reads per insert, however many rows the ledgers hold, placed or not.

Nothing that decides reads a place yet: readers that select every column of an ordered table hide it (:func:`hide`),
so each returns exactly the keys it returned before the column existed.
"""

from __future__ import annotations

import sqlite3
from collections.abc import MutableMapping
from typing import Any, TypeVar

#: The column every ordered table carries.
COLUMN = "evidence_seq"
#: The ledgers whose rows take a place, in the order their maxima are read.
ORDERED_TABLES: tuple[str, ...] = ("reveal_events", "reveal_judgment_inputs", "lesson_checks", "source_exposure_events")

_LOOKUPS: tuple[str, ...] = (
    *(f"COALESCE((SELECT MAX({COLUMN}) FROM {table} WHERE {COLUMN} IS NOT NULL), 0)" for table in ORDERED_TABLES),
    "COALESCE((SELECT MAX(exposure_cutoff) FROM evidence_submissions), 0)",
    "COALESCE((SELECT MAX(applied_position) FROM evidence_submission_applications), 0)",
)
#: The largest place used so far (0 before any): a capture's cutoff and an application's position.
CUTOFF = f"MAX({', '.join(_LOOKUPS)})"
#: The place an inserted row takes, as a scalar subquery for its VALUES list.
NEXT = f"(SELECT {CUTOFF} + 1)"

Row = TypeVar("Row", bound=MutableMapping[str, Any])


def cutoff(connection: sqlite3.Connection) -> int:
    """The largest place used so far, read on ``connection`` (inside the caller's write transaction, so that nothing
    can take a place between this read and the caller's commit)."""

    return int(connection.execute(f"SELECT {CUTOFF}").fetchone()[0])


def hide(row: Row) -> Row:
    """``row`` without its place, for a reader that selects every column of an ordered table: what it returns stays
    exactly what it returned before the order existed."""

    row.pop(COLUMN, None)
    return row


__all__ = ["COLUMN", "CUTOFF", "NEXT", "ORDERED_TABLES", "cutoff", "hide"]
