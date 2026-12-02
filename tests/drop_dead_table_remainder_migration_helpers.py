"""Exact objects removed by the next dead-table family, shared by upgrade diffs."""

J3_DROPPED_TABLES = frozenset({
    "controller_outcome_windows",
    "familiarity_kernel_events",
    "familiarity_kernel_features",
    "shadow_component_events",
    "source_exam_profiles",
    "lapse_episodes",
})

J3_DROPPED_OBJECTS = J3_DROPPED_TABLES | frozenset({
    "idx_controller_outcome_windows_card",
    "idx_controller_outcome_windows_decision",
    "idx_controller_outcome_windows_status",
    "idx_familiarity_kernel_events_model",
    "idx_familiarity_kernel_features_self",
    "idx_familiarity_kernel_features_subject",
    "idx_lapse_lineage",
    "idx_shadow_component_events_component",
    "idx_source_exam_profiles_scope",
    "sqlite_autoindex_controller_outcome_windows_1",
    "sqlite_autoindex_familiarity_kernel_events_1",
    "sqlite_autoindex_familiarity_kernel_events_2",
    "sqlite_autoindex_familiarity_kernel_features_1",
    "sqlite_autoindex_familiarity_kernel_features_2",
    "sqlite_autoindex_lapse_episodes_1",
    "sqlite_autoindex_shadow_component_events_1",
    "sqlite_autoindex_shadow_component_events_2",
    "sqlite_autoindex_source_exam_profiles_1",
    "sqlite_autoindex_source_exam_profiles_2",
})
