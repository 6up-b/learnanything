"""The one content-access decision for a lesson's generated delayed check (teacher TE6; FG1 §4.2's ``lesson_delayed``
row; spec_teacher_v2 §7.2).

A delayed retention check is a cold measurement only while nobody has seen its question or key outside its own
administration. Every door that serves, lists, inspects, serializes or puts an item's text into a model's prompt asks
this module, never its own reading of the ledger:

* :data:`RESERVED`: published by its serve (``scheduling.lesson_delayed_serve``) and not opened yet. Only its own
  Check once opens it; nothing shows its question or key. Before its serve it is sealed: no item, no identity, and
  nothing for this decision to answer (None).
* :data:`SERVED`: served once (a ``served`` burn) and not answered: open on the device that took it; nothing else
  shows it.
* :data:`ANSWERED`: an attempt exists. Its feedback may show the question and key; it is never served again, on any
  device (an attempt, not only a probe presentation, ends the administration).
* :data:`WITHDRAWN`: retired, or recorded missing or exposed (a failed screen, never written by its date, an answer
  shown since it became ready). Never shown, never served.

Read from the identity, its burns, the attempt ledger and the delayed-check ledger only, so it is the same answer on
every device and after a rebuild (none of them is derived).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

#: The identity source this decision is about (``followup_serve.identity.LESSON_DELAYED_SOURCE``).
SOURCE = "lesson_delayed"
RESERVED, SERVED, ANSWERED, WITHDRAWN = "reserved", "served_unanswered", "answered", "withdrawn"
#: The states whose question and key no door shows.
CONTENT_WITHHELD = frozenset({RESERVED, SERVED, WITHDRAWN})


def _present(connection: Any, table: str) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone() is not None


def _decide(connection: Any, item_ids: Iterable[str] | None) -> dict[str, str]:
    if not _present(connection, "generated_probe_items"):
        return {}
    params: list[Any] = [SOURCE]
    where = "source = ?"
    if item_ids is not None:
        wanted = sorted({str(item_id) for item_id in item_ids if item_id})
        if not wanted:
            return {}
        where += f" AND practice_item_id IN ({','.join('?' for _ in wanted)})"
        params.extend(wanted)
    ids = [str(row[0]) for row in connection.execute(
        f"SELECT practice_item_id FROM generated_probe_items WHERE {where}", params)]
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    answered = {str(row[0]) for row in connection.execute(
        f"SELECT DISTINCT practice_item_id FROM practice_attempts WHERE practice_item_id IN ({marks})", ids)}
    burns: dict[str, set[str]] = {}
    for item_id, kind in connection.execute(
            f"SELECT practice_item_id, kind FROM generated_probe_burns WHERE practice_item_id IN ({marks})", ids):
        burns.setdefault(str(item_id), set()).add(str(kind))
    ended: set[str] = set()
    if _present(connection, "lesson_delayed_checks"):
        ended = {str(row[0]) for row in connection.execute(
            f"SELECT DISTINCT item_id FROM lesson_delayed_checks WHERE item_id IN ({marks}) "
            "AND event IN ('missing', 'exposed')", ids)}
    out: dict[str, str] = {}
    for item_id in ids:
        kinds = burns.get(item_id, set())
        if item_id in answered:
            out[item_id] = ANSWERED
        elif "retired" in kinds or item_id in ended:
            out[item_id] = WITHDRAWN
        elif "served" in kinds:
            out[item_id] = SERVED
        else:
            out[item_id] = RESERVED
    return out


def access(repository: Any, item_id: str) -> str | None:
    """The item's state under this decision, or None when it is not a lesson's delayed check."""

    with repository.connection() as connection:
        return _decide(connection, [item_id]).get(str(item_id))


def accesses(repository: Any) -> dict[str, str]:
    """Every lesson delayed check's state, read once (a door that filters many items)."""

    with repository.connection() as connection:
        return _decide(connection, None)


def content_withheld_ids(repository: Any) -> frozenset[str]:
    """The delayed checks whose question and key no door shows (everything but an answered one)."""

    return frozenset(item_id for item_id, state in accesses(repository).items() if state in CONTENT_WITHHELD)


def may_show(repository: Any, item_id: str) -> bool:
    """Whether a door may show the item's question and key, as far as this decision goes (an item that is not a
    delayed check: yes; other protection still applies)."""

    return access(repository, item_id) not in CONTENT_WITHHELD


__all__ = ["ANSWERED", "CONTENT_WITHHELD", "RESERVED", "SERVED", "SOURCE", "WITHDRAWN", "access", "accesses",
           "content_withheld_ids", "may_show"]
