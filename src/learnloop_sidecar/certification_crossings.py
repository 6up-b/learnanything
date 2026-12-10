"""Certification crossings as the sidecar's readers date them (the knowledge map, the wrap-up): a replay of the grading
ledger as it stood (``reader.recap.CertificationCrossings``), injected into the domain projections that cannot import
the Reader's recap themselves.

**One replay per ledger state, shared.** The map's strip, its delta, its receipts and the wrap-up each ask for
crossings; replaying the whole ledger for every request and every moment it asks about would repeat the same work, so
the replays are kept in one :class:`~learnloop.reader.recap.CertificationCrossings` per vault and database state, shared
by every request until the database changes. The state is the database's commit version: ``PRAGMA data_version`` of a
read-only watcher connection kept open on the vault database (it moves whenever any connection commits, in this
process or another) with the watcher's own ``total_changes`` and the file's identity, the rule
``substrate.canonical_projection_rollout`` and ``daily_plan.objective_inputs`` already use. Any committed write
anywhere drops the replays, so no table the replay reads can be missed; a database that cannot be watched is never
cached. The loaded vault is the same object (a reload is a new one)."""

from __future__ import annotations

import os
import sqlite3
import threading
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any


class _Shared:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.watcher: tuple[str, tuple[int, int], sqlite3.Connection] | None = None
        self.key: tuple[Any, ...] | None = None
        self.vault: Any = None
        self.crossings: Any = None


_SHARED = _Shared()


def _identity(database: str) -> tuple[int, int] | None:
    try:
        status = os.stat(database)
    except OSError:
        return None
    return (status.st_dev, status.st_ino)


def _commit_version(database: str) -> tuple[Any, ...] | None:
    """(path, file identity, ``data_version``, the watcher's ``total_changes``), or None when it cannot be watched.
    Called under the lock."""

    identity = _identity(database)
    if identity is None:
        return None
    try:
        if _SHARED.watcher is None or _SHARED.watcher[:2] != (database, identity):
            if _SHARED.watcher is not None:
                _SHARED.watcher[2].close()
            _SHARED.watcher = (database, identity, sqlite3.connect(
                f"{Path(database).as_uri()}?mode=ro", uri=True, check_same_thread=False))
        watcher = _SHARED.watcher[2]
        version = int(watcher.execute("PRAGMA data_version").fetchone()[0])
        changes = int(watcher.total_changes)
    except sqlite3.Error:
        _SHARED.watcher = None
        return None
    if _identity(database) != identity:  # replaced while it was read: never trusted
        return None
    return (database, identity, version, changes)


def shared_crossings(vault: Any, repository: Any) -> Any:
    """The crossings over the vault's ledger as it stands now: the one kept for this vault and database state, or a
    new one (kept for the next request when the database can be watched)."""

    from learnloop.reader.recap import CertificationCrossings

    path = getattr(repository, "sqlite_path", None)
    database = str(Path(path).resolve()) if path is not None else None
    with _SHARED.lock:
        key = _commit_version(database) if database is not None else None
        if key is not None and key == _SHARED.key and _SHARED.vault is vault and _SHARED.crossings is not None:
            return _SHARED.crossings
        crossings = CertificationCrossings(vault, repository)
        if key is not None:
            _SHARED.key, _SHARED.vault, _SHARED.crossings = key, vault, crossings
        return crossings


def certified_since(vault: Any, repository: Any) -> Callable[[str, Iterable[str]], dict[str, dict[str, Any]]]:
    """Certification crossings as the knowledge map and the wrap-up read them: the LOs demonstrated now that were not
    at ``after``, each dated by its certifying attempt, from a replay of the grading ledger as it stood
    (``reader.recap.CertificationCrossings``), never from a ledger cell's last update."""

    def read(after: str, lo_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
        with _SHARED.lock:
            rows = shared_crossings(vault, repository).since(list(lo_ids), after=after)
        return {str(row["learning_object_id"]): row for row in rows}

    return read
