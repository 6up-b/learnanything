"""What the submission records add to a vault, hidden the way production readers hide it, for the tests that compare a
vault's rows with rows recorded before those records existed (goldens) or across two runs of a path.

The records are shadow: nothing that decides reads them, so they are outside what those tests pin. Their tables are
left out, and the two columns added beside existing rows (each ordered table's place in the evidence order, and the
record a measured admission names) are dropped from each row, as ``evidence_order.hide`` and the admission store drop
them from what they return. A comparison of everything else stays exactly as it was."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from learnloop.db import evidence_order
from learnloop.db.stores import evidence_submissions as records

SHADOW_TABLES = frozenset({records.RECORDS, records.HELP, records.APPLICATIONS})
_ADDED_COLUMNS = {**{table: frozenset({evidence_order.COLUMN}) for table in evidence_order.ORDERED_TABLES},
                  "cold_submission_admissions": frozenset({"evidence_submission_id"})}


def hidden_columns(table: str) -> frozenset[str]:
    """The columns the records added to ``table`` (none for most tables)."""

    return _ADDED_COLUMNS.get(table, frozenset())


def shown(table: str, row: Mapping[str, Any]) -> dict[str, Any]:
    """``row`` of ``table`` without the columns the records added."""

    hidden = hidden_columns(table)
    return {key: value for key, value in row.items() if key not in hidden}
