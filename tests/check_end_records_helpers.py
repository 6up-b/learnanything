"""Shared by the check-end record tests: the records of what ended a check, a database that refuses to store them (a
real failing insert, not a patched builder), and every record's text for the no-text checks."""

from __future__ import annotations

from typing import Any

from learnloop import provenance
from learnloop.attempts import check_end_records as CE


def records(repository: Any, *, kind: str = CE.KIND) -> list[provenance.DecisionRecord]:
    with repository.connection() as connection:
        return list(provenance.read_kind(connection, kind))


def refuse_records(repository: Any) -> None:
    """Every later insert of an end's record fails in the database itself, as a constraint would: the statement is
    aborted and the transaction it runs in goes on."""

    with repository.atomic():
        repository.connection().execute(
            f"CREATE TRIGGER refuse_check_end BEFORE INSERT ON decision_records WHEN NEW.kind = '{CE.KIND}' "
            "BEGIN SELECT RAISE(ABORT, 'refused'); END")


def all_record_text(repository: Any) -> str:
    with repository.connection() as connection:
        return "\n".join(" ".join(str(value) for value in row) for row in connection.execute(
            "SELECT kind, rule, subject_id, facts_json, versions_json, alternatives_json FROM decision_records"))


__all__ = ["all_record_text", "records", "refuse_records"]
