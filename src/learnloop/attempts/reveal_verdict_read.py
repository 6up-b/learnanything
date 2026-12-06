"""What a stored reveal verdict does to "was this answer shown".

A display of help writes rows to the reveal ledger (``reveal_events``), each the word count's measure of how much of
the answer key its text shares. The Decider's verdict on the same display (``reveal_verdicts``, one row per display
and item) judges it against the question's rubric instead. This module says how the two combine for the one read
(:mod:`learnloop.serve_eligibility`) and its SQL twin, from plain rows:

* a display whose ``ok`` verdict is known by the reader's instant is read from the verdict. Its own ledger rows (the
  reply's ``tutor_answer`` row, and the chip and excerpt rows the judgment also saw) drop out, and when the verdict
  says the help gave the answer away, or fully revealed at least one rubric criterion, one stand-in row takes the
  display's place at the moment it was shown, with amount 0.0 (the verdict, not a number, says how much);
* a display with no verdict known by then, or one the Decider gave no answer on (any other status), counts by its
  rows exactly as before;
* a criterion judged only partly revealed is kept on the verdict (it can be quoted) and moves nothing here.

The strict question ("was any part of the answer shown") is then answered by the rows that remain, stand-ins
included. The sum question ("was the answer given") by the count's remaining rows summed against the reader's cutoff,
or by the verdicts in the window (:func:`given`): one display gave the answer away, or the criteria judged fully
revealed across the window's displays on an item together cover a rubric judged there.

Standard library only: serve_eligibility, which every serve path imports, reads it.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

#: The key (a mapping row) or attribute (a ``RevealRow``) that carries a verdict in a stream of ledger rows.
VERDICT = "reveal_verdict"
#: A verdict that judged its display; every other status is "no answer" and moves nothing.
OK = "ok"
#: The ledger kind a stand-in row takes (the judged displays are tutor replies).
STAND_IN_KIND = "tutor_answer"
#: A criterion's judgment that counts: fully revealed. ``partial`` and ``false`` move nothing.
REVEALED = "true"


@dataclass(frozen=True)
class Verdict:
    """One ``ok`` verdict, as the read uses it."""

    id: str
    display_id: str
    practice_item_id: str
    known_at: str
    gave_away: bool
    #: Every criterion the verdict judged, and those it judged fully revealed.
    criteria: tuple[str, ...] = ()
    revealed: tuple[str, ...] = ()

    @property
    def shows(self) -> bool:
        """Was any part of the answer shown, by this verdict."""

        return self.gave_away or bool(self.revealed)


def _column(row: Any, name: str) -> Any:
    return row.get(name) if isinstance(row, Mapping) else getattr(row, name, None)


def verdict_of(row: Any) -> Verdict | None:
    """The verdict a stream row stands in for, or None for a ledger row."""

    value = _column(row, VERDICT) if isinstance(row, Mapping) else getattr(row, "verdict", None)
    return value if isinstance(value, Verdict) else None


def _criteria(raw: Any) -> list[Mapping[str, Any]]:
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return []
    return [entry for entry in value or () if isinstance(entry, Mapping)]


def from_stored(row: Mapping[str, Any]) -> Verdict:
    """A stored ``reveal_verdicts`` row (``ok``) as the read uses it."""

    criteria = _criteria(row.get("criteria_json"))
    return Verdict(
        id=str(row["id"]), display_id=str(row["display_id"]), practice_item_id=str(row["practice_item_id"]),
        known_at=str(row["known_at"]), gave_away=bool(row.get("gave_away_answer")),
        criteria=tuple(str(entry.get("criterion_id")) for entry in criteria),
        revealed=tuple(str(entry.get("criterion_id")) for entry in criteria if entry.get("revealed") == REVEALED),
    )


def stream_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """A stored ``ok`` verdict as a row of the ledger's stream: the ledger's columns at the display's instant, amount
    0.0, carrying the verdict (:data:`VERDICT`). :func:`resolve` decides whether it stands in for its display."""

    return {
        "id": str(row["id"]), "practice_item_id": str(row["practice_item_id"]),
        "learning_object_id": row.get("learning_object_id"), "remediation_episode_id": None,
        "source_kind": STAND_IN_KIND, "amount": 0.0, "basis": row.get("basis"),
        "question_event_id": str(row["display_id"]), "attempt_id": row.get("attempt_id"),
        "created_at": str(row["displayed_at"]), VERDICT: from_stored(row),
    }


def resolve(rows: Iterable[Any], *, known_by: str | None) -> tuple[list[Any], tuple[Any, ...]]:
    """The stream as the read sees it at ``known_by`` (None: every verdict in the stream is known), and the rows of
    the verdicts applied (whether or not they show anything), for a record of what decided.

    A stream without verdict rows comes back as it was, in its order (a vault with no verdict reads exactly as the
    ledger alone). Otherwise the applied verdicts' displays lose their ledger rows, the verdicts that show stand in
    for them, and the rows are ordered by their instant (a stable sort: the ledger's own order kept among equals)."""

    rows = list(rows)
    marked = [(row, verdict) for row in rows if (verdict := verdict_of(row)) is not None]
    if not marked:
        return rows, ()
    applied = [(row, verdict) for row, verdict in marked if known_by is None or verdict.known_at <= known_by]
    judged = {(verdict.display_id, verdict.practice_item_id) for _row, verdict in applied}
    kept = [row for row in rows if verdict_of(row) is None and (
        str(_column(row, "question_event_id") or ""), str(_column(row, "practice_item_id") or "")) not in judged]
    kept.extend(row for row, verdict in applied if verdict.shows)
    kept.sort(key=lambda row: str(_column(row, "created_at") or ""))
    return kept, tuple(row for row, _verdict in applied)


def given(rows: Iterable[Any]) -> bool:
    """Was the answer given, by the verdicts among ``rows`` (the rows a reader counts): on some item, one display gave
    the answer away, or the criteria judged fully revealed across its displays cover a rubric judged there."""

    by_item: dict[str, list[Verdict]] = {}
    for row in rows:
        verdict = verdict_of(row)
        if verdict is not None:
            by_item.setdefault(verdict.practice_item_id, []).append(verdict)
    for verdicts in by_item.values():
        if any(verdict.gave_away for verdict in verdicts):
            return True
        revealed = {criterion for verdict in verdicts for criterion in verdict.revealed}
        if any(verdict.criteria and set(verdict.criteria) <= revealed for verdict in verdicts):
            return True
    return False


# -- the SQL twin's source ------------------------------------------------------------------------------------------


def any_judged(connection: Any) -> bool:
    """Whether the database holds an ``ok`` verdict. Without one the SQL twin reads ``reveal_events`` itself, the
    same statement it always ran (so a vault with no verdict keeps its query plans and its row order)."""

    try:
        return connection.execute("SELECT 1 FROM reveal_verdicts WHERE status = 'ok' LIMIT 1").fetchone() is not None
    except sqlite3.OperationalError as exc:
        # A copy older than the verdicts' table has none; anything else is a real failure.
        if "no such table" in str(exc):
            return False
        raise


def ledger_source(known_by: str | None) -> tuple[str, list[Any]]:
    """``FROM`` text (and its parameters, which come before the ``WHERE``'s) that reads the ledger as
    :func:`resolve` does, under the ledger's own name and columns, so every window clause applies unchanged."""

    known = " AND v.known_at <= ?" if known_by is not None else ""
    sql = (
        "(SELECT r.id, r.practice_item_id, r.learning_object_id, r.remediation_episode_id, r.source_kind, r.amount, "
        "r.basis, r.question_event_id, r.attempt_id, r.created_at FROM reveal_events r WHERE NOT EXISTS ("
        "SELECT 1 FROM reveal_verdicts v WHERE v.status = 'ok' AND v.display_id = r.question_event_id "
        f"AND v.practice_item_id = r.practice_item_id{known}) "
        "UNION ALL SELECT v.id, v.practice_item_id, v.learning_object_id, NULL, 'tutor_answer', 0.0, v.basis, "
        f"v.display_id, v.attempt_id, v.displayed_at FROM reveal_verdicts v WHERE v.status = 'ok' AND v.shows_any = 1"
        f"{known}) AS reveal_events"
    )
    return sql, ([known_by, known_by] if known_by is not None else [])


def given_items(connection: Any, source: str, source_parameters: list[Any], where: str,
                parameters: list[Any]) -> set[str]:
    """The items whose answer the verdicts in the window gave (:func:`given`, per item), ``where`` being the reader's
    window over ``source`` (:func:`ledger_source`)."""

    rows = connection.execute(
        "SELECT id, display_id, practice_item_id, known_at, gave_away_answer, criteria_json FROM reveal_verdicts "
        f"WHERE status = 'ok' AND id IN (SELECT id FROM {source}{where})", [*source_parameters, *parameters],
    ).fetchall()
    verdicts = [from_stored(dict(zip(("id", "display_id", "practice_item_id", "known_at", "gave_away_answer",
                                      "criteria_json"), row, strict=True))) for row in rows]
    return {verdict.practice_item_id for verdict in verdicts
            if given({VERDICT: other} for other in verdicts if other.practice_item_id == verdict.practice_item_id)}


def shown_before_sql(*, alias: str, item: str, before: str) -> str:
    """``EXISTS`` a counting row on the outer query's item strictly before its instant, verdicts known by then
    read as :func:`resolve` reads them (``item`` and ``before`` are the outer query's column expressions)."""

    return (f"(EXISTS (SELECT 1 FROM reveal_events {alias} WHERE {alias}.practice_item_id = {item} "
            f"AND {alias}.created_at < {before} AND NOT EXISTS (SELECT 1 FROM reveal_verdicts {alias}v "
            f"WHERE {alias}v.status = 'ok' AND {alias}v.display_id = {alias}.question_event_id "
            f"AND {alias}v.practice_item_id = {alias}.practice_item_id AND {alias}v.known_at < {before})) "
            f"OR EXISTS (SELECT 1 FROM reveal_verdicts {alias}s WHERE {alias}s.status = 'ok' AND {alias}s.shows_any = 1 "
            f"AND {alias}s.practice_item_id = {item} AND {alias}s.displayed_at < {before} "
            f"AND {alias}s.known_at < {before}))")


__all__ = [
    "OK",
    "REVEALED",
    "STAND_IN_KIND",
    "VERDICT",
    "Verdict",
    "any_judged",
    "from_stored",
    "given",
    "given_items",
    "ledger_source",
    "resolve",
    "shown_before_sql",
    "stream_row",
    "verdict_of",
]
