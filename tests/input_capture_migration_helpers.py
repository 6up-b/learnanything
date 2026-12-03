"""Exact schema delta for immutable diagnosis context captures."""

INPUT_CAPTURE_ADDED_OBJECTS = frozenset({
    "diagnosis_input_captures",
    "sqlite_autoindex_diagnosis_input_captures_1",
    "sqlite_autoindex_diagnosis_input_captures_2",
    "diagnosis_input_captures_no_update",
    "diagnosis_input_captures_no_delete",
    "diagnosis_input_captures_no_replace",
    "idx_text_write_provenance_capture",
    "text_write_provenance_no_replace",
    "text_write_provenance_capture_reference",
    "text_write_provenance_capture_selection",
    *{f"writer_fence_{table}_insert" for table in (
        "diagnosis_input_captures", "text_write_provenance", "attempt_diagnoses",
        "learner_text_gaps", "misconception_candidates",
    )},
})
INPUT_CAPTURE_ALTERED_TABLES = frozenset({"text_write_provenance"})
