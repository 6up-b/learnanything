-- Refactor J3: the next approved dead-table family (docs/reviews/refactor-j3.md).
-- 278 and 279 are reserved by a branch landing first; the orchestrator renumbers if needed.
-- No serving/replay reader or writer remains after the unreached APIs are removed.
-- No migration seeds these tables, no incoming foreign key, view or trigger names them.
-- progression_policy_versions stays: activity_family_authoring still references it.
-- No algorithm tag or configuration change. DROP also removes each table's own indexes.
-- J2's pre-write guard refuses the entire upgrade if any of these tables holds a row.
-- refuse-upgrade-if-rows: controller_outcome_windows
-- refuse-upgrade-if-rows: familiarity_kernel_events
-- refuse-upgrade-if-rows: familiarity_kernel_features
-- refuse-upgrade-if-rows: shadow_component_events
-- refuse-upgrade-if-rows: source_exam_profiles
-- refuse-upgrade-if-rows: lapse_episodes
DROP TABLE controller_outcome_windows;
DROP TABLE familiarity_kernel_events;
DROP TABLE familiarity_kernel_features;
DROP TABLE shadow_component_events;
DROP TABLE source_exam_profiles;
DROP TABLE lapse_episodes;
