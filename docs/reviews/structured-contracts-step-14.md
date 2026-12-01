# Structured contracts, step 14: curriculum authoring

Status: skipped before adoption; neither call has an admission for a second
request. No production or test change for this family.

The bounded source audit followed both public service calls to their CLI doors:

- `curriculum/rung_backfill.py::backfill_item_rungs` batches unstamped items and
  calls `request_rung_backfill`, which directly executes the structured request.
  `cli/depth.py::depth_backfill_rungs` resolves a provider and calls that service
  without a spend/retry envelope. Batch size and dry-run are not admission.
- `curriculum/depth_edge_authoring.py::author_edge_instances` calls
  `request_depth_edge_instances` directly. `cli/depth.py::depth_edges_author`
  supplies a count but no recovery budget. Deterministic admission of a returned
  edge and owner confirmation before pinning do not authorize model spend.

Empty classifications leave targets unclassified; empty edge batches produce no
candidate rows. SC-13 records the missing recovery admission and empty-output
gap. Proposed predicates, not installed: nonempty classifications for a nonempty
requested batch; nonempty depth candidates when a positive count and reviewed
templates were supplied. These must not force a valid classification or an
admitted edge: vocabulary, task-feature, citation and per-edge gates remain the
authority. Nullable/fallback edge IDs alone are not contract failures.

Options: keep these paths unchanged in this series, or separately authorize a
caller-owned call/retry envelope and failure policy at their CLI/service doors,
then add bounded admission and fail-first service tests before adopting them.
No allowance, algorithm tag, migration, configuration switch or identity change
was invented. This is source inspection only, not runtime verification.

Files for this step: this record, SC-13 in `refactor-bug-ledger.md`, and the step
14 row in `refactor-status.md`. Step 13 is the completed production family in
this handoff; steps 15–22 remain unadopted, with no partial implementation.
