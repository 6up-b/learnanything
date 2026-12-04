"""What a check's veil leaves in a comparison table's view (WB3 WC1): the placeholder a veiled cell shows, and the
test for a payload carrying it. The pad ops refuse such a payload (a view, never a table to store) and the table's
own module writes the veil; both read it here, so neither imports the other."""

from __future__ import annotations

from typing import Any

VEILED_PLACEHOLDER = "veiled during cold check"


def carries_veil(payload: Any) -> bool:
    """A payload with a check's veil in it: what a reader was shown during an open check, never a table to store
    (storing it would put the placeholder over the source quotes for good)."""

    for row in (payload.get("rows") or []) if isinstance(payload, dict) else []:
        if not isinstance(row, dict):
            continue
        cells = row.get("cells") if isinstance(row.get("cells"), dict) else {}
        if row.get("veiled") is True or any(
            isinstance(cell, dict) and (cell.get("veiled") is True or cell.get("summary") == VEILED_PLACEHOLDER)
            for cell in cells.values()
        ):
            return True
    return False


__all__ = ["VEILED_PLACEHOLDER", "carries_veil"]
