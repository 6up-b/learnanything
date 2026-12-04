"""Certification crossings as the sidecar's readers date them (the knowledge map, the wrap-up): a replay of the grading
ledger as it stood (``reader.recap.demonstrated_since``), injected into the domain projections that cannot import the
Reader's recap themselves."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any


def certified_since(vault: Any, repository: Any) -> Callable[[str, Iterable[str]], dict[str, dict[str, Any]]]:
    """Certification crossings as the knowledge map and the wrap-up read them: the LOs demonstrated now that were not
    at ``after``, each dated by its certifying attempt, from a replay of the grading ledger as it stood
    (``reader.recap.demonstrated_since``), never from a ledger cell's last update."""

    from learnloop.reader.recap import demonstrated_since

    def read(after: str, lo_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
        rows = demonstrated_since(vault, repository, list(lo_ids), after=after)
        return {str(row["learning_object_id"]): row for row in rows}

    return read
