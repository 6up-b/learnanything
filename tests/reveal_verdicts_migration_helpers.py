"""Migration 281's new objects (reveal adjudication, ``281_reveal_verdicts.sql``): the upgrade diffs of earlier
migrations that run to the head leave them out, as they leave out every later migration's. Its writer-fence trigger
is in ``WRITER_FENCE_OBJECTS`` already (built from ``writer_fence.GUARDED``)."""

from __future__ import annotations

TABLE = "reveal_verdicts"
INPUTS = "reveal_judgment_inputs"
WATERMARKS = "reveal_watermarks"
REVEAL_VERDICTS_ADDED_OBJECTS = frozenset({
    TABLE, f"sqlite_autoindex_{TABLE}_1", f"sqlite_autoindex_{TABLE}_2", f"sqlite_autoindex_{TABLE}_3",
    f"idx_{TABLE}_item", f"idx_{TABLE}_learning_object",
    INPUTS, f"sqlite_autoindex_{INPUTS}_1", f"sqlite_autoindex_{INPUTS}_2",
    WATERMARKS, f"sqlite_autoindex_{WATERMARKS}_1",
    *{f"{table}_no_{event}" for table in (TABLE, INPUTS, WATERMARKS) for event in ("update", "delete", "replace")},
})
#: Their writer-fence triggers (also in ``WRITER_FENCE_OBJECTS``, built from ``writer_fence.GUARDED``).
REVEAL_VERDICTS_FENCE_TRIGGERS = frozenset(f"writer_fence_{table}_insert" for table in (TABLE, INPUTS, WATERMARKS))
