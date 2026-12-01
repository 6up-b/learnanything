"""Exact schema additions and altered tables of WB3 migration 277 for cross-migration diff tests."""

from __future__ import annotations

WB3_TABLES = frozenset({
    "source_symbol_defs",
    "source_formula_dags",
    "source_section_scaffolds",
    "reading_path_section_passes",
    "pad_block_syncs",
    "pad_lenses",
    "adherence_pause_days",
    "session_cliffhangers",
    "item_deferrals",
    "attempt_reactions",
})

WB3_APPEND_ONLY = (
    "source_symbol_defs",
    "source_formula_dags",
    "source_section_scaffolds",
    "adherence_pause_days",
    "session_cliffhangers",
    "item_deferrals",
    "attempt_reactions",
)

WB3_INDEXES = frozenset({
    "idx_source_symbol_defs_section",
    "idx_source_symbol_defs_key",
    "idx_source_formula_dags_section",
    "idx_source_formula_dags_span",
    "idx_source_section_scaffolds_lookup",
    "idx_reading_path_section_passes_section",
    "idx_pad_block_syncs_canonical",
    "idx_pad_block_syncs_ref",
    "idx_pad_lenses_origin",
    "idx_adherence_pause_days_day",
    "idx_session_cliffhangers_created",
    "idx_item_deferrals_item",
    "idx_attempt_reactions_attempt",
})

WB3_TRIGGERS = frozenset(
    f"{table}_no_{verb}" for table in WB3_APPEND_ONLY for verb in ("update", "delete", "replace")
)

WB3_ADDED_OBJECTS = (
    WB3_TABLES
    | WB3_INDEXES
    | WB3_TRIGGERS
    | {f"sqlite_autoindex_{table}_1" for table in WB3_TABLES}
    | {"sqlite_autoindex_pad_lenses_2"}
)

WB3_ALTERED_TABLES = frozenset({
    "desks",
    "companion_exchange_context",
    "desk_windows",
    "pad_block_versions",
    "source_annotation_versions",
})

WB3_PRE_RD0_ALTERED_TABLES = frozenset({"source_annotation_versions"})
