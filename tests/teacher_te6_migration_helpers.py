"""Migration 278's new objects (teacher TE6, ``278_teacher_te6_delayed_generated.sql``): the upgrade diffs of earlier
migrations that run to the head leave them out, as they leave out every later migration's. Its writer-fence trigger
is in ``WRITER_FENCE_OBJECTS`` already (built from ``writer_fence.GUARDED``)."""

from __future__ import annotations

TABLE = "lesson_delayed_checks"
TE6_ADDED_OBJECTS = frozenset({
    TABLE, f"{TABLE}_item", f"{TABLE}_no_update", f"{TABLE}_no_delete",
    f"sqlite_autoindex_{TABLE}_1", f"sqlite_autoindex_{TABLE}_2",
})

#: The two tables 278 rebuilt to widen a CHECK.
TE6_REBUILT = ("followup_generation_jobs", "generated_probe_items")


def undo_278(connection) -> None:
    """Take a head copy back to before 278: its new table dropped and the two rebuilt tables' CHECKs as 248 left them
    (rows, indexes and triggers kept), so an earlier migration's own downgrade can start from 276's schema. The caller
    removes 278's ``schema_migrations`` row with its own, when it means to."""

    connection.execute("PRAGMA foreign_keys = OFF")
    connection.execute(f"DROP TABLE IF EXISTS {TABLE}")
    for table in TE6_REBUILT:
        sql = connection.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
                                 (table,)).fetchone()[0]
        old = sql.replace(", 'lesson_delayed')", ")")
        assert old != sql, table
        dependents = [row[0] for row in connection.execute(
            "SELECT sql FROM sqlite_master WHERE tbl_name = ? AND type IN ('index', 'trigger') AND sql IS NOT NULL",
            (table,))]
        # The migration's own order (new table, copy, drop, rename the new one): renaming the old table away would
        # rewrite the foreign keys that name it.
        connection.execute(old.replace(f'CREATE TABLE "{table}"', f"CREATE TABLE {table}__undo", 1))
        connection.execute(f"INSERT INTO {table}__undo SELECT * FROM {table}")
        connection.execute(f"DROP TABLE {table}")
        connection.execute(f"ALTER TABLE {table}__undo RENAME TO {table}")
        for statement in dependents:
            connection.execute(statement)
