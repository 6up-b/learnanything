"""Migration 283's new objects (lesson steps LS3, ``283_lesson_inputs.sql``): the upgrade diffs of earlier migrations
that run to the head leave them out, as they leave out every later migration's. The outbox is transport state behind no
writer fence, so it has no fence trigger."""

from __future__ import annotations

TABLE = "lesson_inputs"
LESSON_INPUTS_ADDED_OBJECTS = frozenset({
    TABLE, f"{TABLE}_lesson", f"{TABLE}_open", f"sqlite_autoindex_{TABLE}_1",
})
