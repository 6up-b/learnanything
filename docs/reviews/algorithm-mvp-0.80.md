# mvp-0.80: generated delayed retention checks (teacher v2 TE6)

The successor of mvp-0.79 for teacher v2 TE6 (spec `docs/specs/spec_teacher_v2.md` §7.2-§7.3; record
`docs/reviews/teacher-te6.md`). Built on mvp-0.77 under its reserved name while mvp-0.78 (WB3) and mvp-0.79 (K9.17)
landed first; merged onto them with one constant (`DELAYED_GENERATED_ALGORITHM_VERSION` in `algorithm_versions.py`,
read through `delayed_generated_on`) last in `SUCCESSOR_CHAIN`, one upgrade row (`ops/upgrades.py`: an idempotent
projection) after mvp-0.79's and one test row (`tests/test_upgrades.py`). Migration 279
(`279_teacher_te6_delayed_generated.sql`; 278 is another branch's). Below the tag every answer and every stored byte is mvp-0.79's.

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
- **The generated question** is authored by FG1's operation (job kind `lesson_delayed`) and **sealed**
  (`lesson_delayed_sealed`: no practice item, file or state row holds it), screened against the whole lesson from
  the seal, and published as an ordinary parked item with source `lesson_delayed` by the first serving build of
  Today on or after its date (ledger event `served`), then served only as its own Check once (record, "Review round
  3: the sealed store"). Stored meaning: the seal's rows, the `served` event, the receipt's `delayed_screen` for every
  generated check, and the author's model-call receipts without prompt or answer text.
- **Exposure** (`attempts.delayed_check_exposure.topic_exposure`): from the commitment; while the committing lesson
  is open, the other reveals on the item or the LO summed over the window against the house threshold; the answer's
  own self-grade disclosure (its exact frozen trace) never counts; a reading as of an instant sees only answers known
  by then. Any other reveal on the check's own item since the commitment exposes it, with no routine-display coverage
  lapse and no threshold; an `exposed` already recorded is terminal in the answer's transaction (review round 4,
  TE6-D5). A sealed check the vault can no longer hold at its serve is `missing` with `content_gone` (TE6-D8).
- **Stored names** (review round 4, TE6-D3): a generated check's criteria are `c1`, `c2`... in the author's order and
  its surface family `followup_<template>_delayed_<job hash>`; the `admitted` event's `criteria` is a count.
- **Held as an exam item is** (TE6-D4, review round 5; owner, 2026-12-03): from its serve to its answer (for good once
  withdrawn) a check is a member of the exam class, `exam_material.held_items`: no model context, AD input, help door,
  approach map, Check my work or key-bearing detail, and it is graded, never self-graded (`grading_unavailable_held`
  keeps the answer in its draft while the grader is down). Membership is derived from raw rows (the identity, its
  burns, the attempts, the delayed-check ledger, the exam pool), never stored, so nothing is written to start or end
  it and replay reads the same; no exam stratum, sitting, score or stored exam attempt changes. The same class now also
  refuses help on an exam item by id and keeps its key out of the item detail (it was never served outside its
  sitting, so no stored evidence changes). Round 6: every other reader asks the same fact. A held item's imported
  key is re-verified only once its hold ends (its import's check stays pending), and the owner's maintenance and
  evaluation tools leave held items out; neither writes or reinterprets stored evidence. Today's plan keeps a
  published check's question preview, never its key or rubric (TE6-D4b, owner, 2026-12-04). Round 7: an exam
  answer awaiting its pool's release shows only its submission and status by its attempt id (no open is recorded
  then); the import check of a check withdrawn unanswered ends not verified (`not_verified_held_for_assessment`). Nothing stored is
  reinterpreted, and the offline review and `ai compare` ask the hold before each request. Round 9 removes the
  general duplicate screen: authors see existing held items' question excerpts in the do-not-duplicate list,
  never their key, rubric, hints, solution or criteria. A diagnostic author's held source contributes no key-bearing
  source block. A sealed, unpublished check is not an item and is not shown to a general author; a similar question
  is an accepted possibility under the owner's proportionate-protection rule (like R5's paraphrase case).
  Follow-up admission still screens against sealed digests.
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

`Link(mvp-0.80, idempotent_projection)`: only lessons whose nodes land after the upgrade draw a generated check (an
inline check answered after the upgrade reads its node's landing draw, none for a node landed before it), and
δ_gen reads only a generated check's answer, which no vault below the tag has. No stored check, forecast, attempt or
receipt is reinterpreted, and the rebuild reproduces the same derived rows (the offset row is written only once a
generated answer exists). Migration 279 widens two CHECKs (rebuilds, rows kept) and adds two empty tables (the
ledger and the seal); it is applied by the vault's normal migration step before the activation.

## Both sides, tested

- `tests/test_teacher_te6_delayed_generated.py::test_below_the_tag_nothing_is_drawn_and_the_receipt_is_the_predecessors`:
  at mvp-0.79 a lesson that lands and closes writes no ledger row and no job, and its receipt entries carry none of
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
