"""Migration 282's new objects (teacher v2 TE8a, ``282_lesson_partial_receipts.sql``): the upgrade diffs of earlier
migrations that run to the head leave them out, as they leave out every later migration's. Its writer-fence triggers
are in ``WRITER_FENCE_OBJECTS`` already (built from ``writer_fence.GUARDED``)."""

from __future__ import annotations

TABLE = "lesson_partial_receipts"
#: Its second table: each screen at serve of a partial receipt's generated check.
SCREENS = "lesson_delayed_screens"
PARTIAL_RECEIPTS_ADDED_OBJECTS = frozenset({
    TABLE, f"{TABLE}_written", f"{TABLE}_no_update", f"{TABLE}_no_delete",
    f"sqlite_autoindex_{TABLE}_1", f"sqlite_autoindex_{TABLE}_2",
    SCREENS, f"{SCREENS}_no_update", f"{SCREENS}_no_delete",
    f"sqlite_autoindex_{SCREENS}_1", f"sqlite_autoindex_{SCREENS}_2",
})
#: Its writer-fence triggers, for a diff that does not leave out ``WRITER_FENCE_OBJECTS`` as a whole.
PARTIAL_RECEIPTS_FENCE = frozenset({f"writer_fence_{TABLE}_insert", f"writer_fence_{SCREENS}_insert"})
