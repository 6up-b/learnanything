# mvp-0.80: generated delayed retention checks (teacher v2 TE6)

The successor of mvp-0.77 for teacher v2 TE6 (spec `docs/specs/spec_teacher_v2.md` §7.2-§7.3; record
`docs/reviews/teacher-te6.md`). The tag was reserved for this branch while mvp-0.78 and mvp-0.79 land first on other
branches: one constant (`DELAYED_GENERATED_ALGORITHM_VERSION` in `algorithm_versions.py`, read through
`delayed_generated_on`), one upgrade row (`ops/upgrades.py`: an idempotent projection) and one test row
(`tests/test_upgrades.py`), each marked as the merge point where the two earlier tags go above it. Migration 278
(`278_teacher_te6_delayed_generated.sql`; 277 is the other branch's). Below the tag every answer and every stored byte
is mvp-0.77's.

## What changes at the tag

- **A landed node's retention check is a commitment made as the node lands**, recorded in `lesson_delayed_checks`
  (`committed`), with its source drawn: where the delayed picker has a vault item for the node, a fair coin (owner
  Q2, `teacher.delayed_draw.VAULT_SHARE = 0.5`) between that item and a generated question, its seed, draw and
  propensity on the commitment; where it has none, generated with propensity 1. The node's retention forecast
  (`teacher.checks.cold_reference`) and its check's mass read the same draw: a generated reference names no item and
  uses the LO's own item parameters. Stored meaning: the forecast receipts' `reference` and the lesson checks'
  `weight_inputs.pool.reference` carry the draw; a generated node's reference has `item_id: null`.
- **The close commits each node by its draw** (`teacher.delayed.commit_checks(draw_for=...)`): a vault-drawn node
  as before; a generated one commits no vault item (its would-be pick is not given to another node, so the allocation
  stays the one each forecast read), and its receipt entry carries `source: generated`, its date, its draw and its
  state at the close. A vault draw whose item was gone by the close is generated (`draw.fallback = vault_item_gone`).
  The transfer check is unchanged (TE6b).
- **The generated question** is authored by FG1's operation (job kind `lesson_delayed`), admitted with source
  `lesson_delayed`, screened against the whole lesson, and served only as its own Check once on or after its date
  (record, "The doors").
- **The lesson-weight fit learns δ_gen**, the generated checks' difficulty offset (prior N(0, 0.5²) on the logit
  scale, basis simulation, centred on no difference; an 81-point grid over ±4 prior sds, numerical resolution). A
  generated check's cold answer is read with δ̂_gen (the posterior mean before it, prequential) added to its
  difficulty when it resolves a lesson check or forecast (`difficulty_offset` on the trace detail), and then moves
  δ_gen by its own likelihood: the mastery model's prediction as mastery applied it (the recorded prior, item
  parameters and instant), with the difficulty moved by δ. The state row `source_offset:generated` exists only once
  a generated answer was read, so a vault without one keeps every row it had. An answer with no recorded application
  moves nothing and says so.
- **The delivery reader pools generated checks apart** (`daily_plan.check_delivery.GENERATED_REGIME`): a generated
  entry's question and commitment are read from the ledger as of the decision; never written by its date, failed
  screen or exposed is a failure, still being written is censored. `statistics` (what the offer prices) reads the
  vault regime alone, as before: a generated trial never enters it.
- **The router's population** (`lesson_store.pending_delayed_checks`) sees a generated check once the ledger says it
  is ready, and never while it is being written, missing or exposed. The brief's `last_lessons` reads a generated
  check's state from the ledger.

## The upgrade

`Link(mvp-0.80, idempotent_projection)`: only lessons whose nodes land after the upgrade draw a generated check, and
δ_gen reads only a generated check's answer, which no vault below the tag has. No stored check, forecast, attempt or
receipt is reinterpreted, and the rebuild reproduces the same derived rows (the offset row is written only once a
generated answer exists). Migration 278 widens two CHECKs (rebuilds, rows kept) and adds one empty table; it is
applied by the vault's normal migration step before the activation.

## Both sides, tested

- `tests/test_teacher_te6_delayed_generated.py::test_below_the_tag_nothing_is_drawn_and_the_receipt_is_the_predecessors`:
  at mvp-0.77 a lesson that lands and closes writes no ledger row and no job, and its receipt entries carry none of
  `source`, `draw`, `state`.
- `tests/test_teacher_te6_delayed_evidence.py::test_below_the_tag_a_generated_answer_moves_nothing` and
  `::test_a_vault_without_a_generated_answer_writes_no_offset_row`.
- `tests/test_upgrades.py` runs the row (activation, recovery after a death at each point, an idempotent re-run).

## Identities

The nine identity pins whose input carries the init config's tag moved with it, as with every tag
(`A1-A4.manifest_hash.init`, `C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`,
`C3b.start_key`, `C3b.start_key_offer`, `C5.init`, `C6.init`); regenerated with `tests/test_identity_pins.py --write`.
No other pin moved. `tests/goldens/effective_defaults.toml` shows the new `algorithm_version` line;
`tests/cli_surface.json` the new `upgrade --to` default.
