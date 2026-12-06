"""Migration 281's new objects (reveal adjudication, ``281_reveal_verdicts.sql``): the upgrade diffs of earlier
migrations that run to the head leave them out, as they leave out every later migration's. Its writer-fence trigger
is in ``WRITER_FENCE_OBJECTS`` already (built from ``writer_fence.GUARDED``)."""

from __future__ import annotations

TABLE = "reveal_verdicts"
REVEAL_VERDICTS_ADDED_OBJECTS = frozenset({
    TABLE, f"sqlite_autoindex_{TABLE}_1", f"sqlite_autoindex_{TABLE}_2",
    f"idx_{TABLE}_item", f"idx_{TABLE}_learning_object",
    f"{TABLE}_no_update", f"{TABLE}_no_delete", f"{TABLE}_no_replace",
})
