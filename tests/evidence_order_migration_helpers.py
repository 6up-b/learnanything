"""Migration 285's new objects and the existing tables whose definitions it changes
(``285_evidence_order_and_submissions.sql``): the upgrade diffs of earlier migrations that run to the head leave them
out, as they leave out every later migration's. The records and their applications carry the writer fence's insert
trigger (how a decision reads a record is fixed by the tag it was captured under); the help rows do not."""

from __future__ import annotations

RECORDS = "evidence_submissions"
HELP = "evidence_submission_help"
APPLICATIONS = "evidence_submission_applications"
ORDERED_TABLES = ("reveal_events", "reveal_judgment_inputs", "lesson_checks", "source_exposure_events")
EVIDENCE_ORDER_ADDED_OBJECTS = frozenset({
    *(f"idx_{table}_evidence_seq" for table in ORDERED_TABLES), *(f"{table}_place_given_once" for table in ORDERED_TABLES),
    RECORDS, f"sqlite_autoindex_{RECORDS}_1", f"sqlite_autoindex_{RECORDS}_2", f"idx_{RECORDS}_cutoff",
    f"idx_{RECORDS}_item", f"idx_{RECORDS}_measurement", f"{RECORDS}_no_update", f"{RECORDS}_no_delete",
    f"{RECORDS}_no_replace", f"writer_fence_{RECORDS}_insert",
    HELP, f"sqlite_autoindex_{HELP}_1", f"sqlite_autoindex_{HELP}_2", f"idx_{HELP}_row", f"{HELP}_no_update", f"{HELP}_no_delete",
    f"{HELP}_no_replace", f"{HELP}_closed",
    APPLICATIONS, f"sqlite_autoindex_{APPLICATIONS}_1", f"idx_{APPLICATIONS}_position", f"idx_{APPLICATIONS}_item",
    f"idx_{APPLICATIONS}_record", f"{APPLICATIONS}_no_update", f"{APPLICATIONS}_no_delete", f"{APPLICATIONS}_no_replace",
    f"{APPLICATIONS}_own_record", f"writer_fence_{APPLICATIONS}_insert",
})
#: The columns it adds to existing tables: each ordered table's place, and the record a measured admission names.
EVIDENCE_ORDER_ADDED_COLUMNS = frozenset({"evidence_seq", "evidence_submission_id"})
#: Each gains one nullable column (its definition in ``sqlite_master`` changes; its rows do not).
EVIDENCE_ORDER_ALTERED_TABLES = frozenset({*ORDERED_TABLES, "cold_submission_admissions"})
#: The same, less ``source_exposure_events``: an earlier migration on the way from 219 to the head already changes that
#: table's definition, and the upgrade diffs from there name it among their own altered tables.
EVIDENCE_ORDER_ALTERED_BESIDE_EARLIER = EVIDENCE_ORDER_ALTERED_TABLES - {"source_exposure_events"}
