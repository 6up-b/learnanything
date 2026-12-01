# mvp-0.78: Reader Workbench v3 and daily adherence (WB3)

The successor of mvp-0.77 (the probe router's fix round 3) for the parts of Reader Workbench v3 and daily adherence
(`docs/specs/spec_reader_workbench_v3_and_daily_adherence.md`) that change what is emitted as evidence or served. One
constant (`WB3_ALGORITHM_VERSION` in `algorithm_versions.py`, read through `wb3_on`), one upgrade row (`ops/upgrades.py`:
an idempotent projection, since nothing already derived is reinterpreted and replay reads none of it), one test row
(`tests/test_upgrades.py`). Migration 277 adds the ten WB3 tables and the widened CHECKs; it is a schema change, not a
tag, and applies below the tag too.

The branch first named this tag mvp-0.77. Main's probe router fixes took mvp-0.77 before the branch landed, so the WB3
tag was renamed to mvp-0.78, main's successor, when the branch merged origin/main (2026-12-01; record
`docs/reviews/reader-wb3-landing.md`). No vault this repository tracks or tests against ever held the WB3 tag as
mvp-0.77; a vault that did (a developer copy upgraded from the branch before the merge) reads as main's mvp-0.77 and
must be moved to mvp-0.78 with `learnloop upgrade` (the activation is an idempotent projection).

The spec planned three tags (`PAD_V3_EMISSIONS`, `ADHERENCE_IGNITION`, `RE3_SETUP_AND_REACTIONS`); the build folded
them into this one.

## What changes at the tag

- Pad emission (`pads/emission.py`, `wb3_on(vault.config)` read once per settle): two more block kinds emit the
  learner's words into `learner_text_gaps` (`pad_text` jobs). A `spoken` block's `spoken_transcription` or
  `learner_correction` version emits its text and is marked `transcribed` (as `ink` is). A `compare_table` block of
  `learner` or `learnloop` provenance emits only its learner cells (`› you` columns) and the row prompts whose
  `prompt_provenance` is `learner`; source quotes and summaries never emit, and they join the quote check's quotes
  (`quotes_of`). Below the tag neither kind emits, exactly mvp-0.77's emission.
- The Today launch surface (`adherence.launch_surface`, `daily_plan/adherence/ignition.py`): `enabled` is true from the tag, and
  the desktop (`useAdherenceSurface`) and the phone (`PlanToday`) show the Ignition card only then. Below the tag the
  payload is still computed and returned with `enabled: false`, and neither client shows it.

## What does not change at the tag

The WB3 writes are not gated: a pause day, a cliffhanger, a deferral, a reaction chip, a compare table, a spoken
block, a synced block, a lens, a salience mark and the symbol, DAG and scaffold receipts are recorded on either side of
the tag once migration 277 has run. None of them is read by grading, FSRS, mastery, certification, the router or a
rebuild (the ten new tables are `RAW_LEDGER`, `RECEIPT` or `WORKFLOW`, none `DERIVED`), so a row written below the tag
means the same thing above it. Only `daily_plan/adherence/ignition.py` reads `item_deferrals` (to skip a deferred item when it
picks the Ignition step); the practice queue does not.

## Stored rows on each side

| Rows | Below mvp-0.78 | From mvp-0.78 |
| --- | --- | --- |
| `pad_block_versions` of kind `spoken` / `compare_table` | stored, never emitted | the learner's words emitted once per standing wording |
| `learner_text_gaps` jobs with `source_kind = 'pad_text'` | only `text`, `note`, `ink` sources | also `spoken` and `compare_table` sources |
| the ten migration-277 tables | written and read by their surfaces | the same |

An upgrade does not emit retroactively by itself: a `spoken` or `compare_table` wording standing at the upgrade is
emitted the next time its pad settles (`pads.emission.reconcile`, the same path as every other standing wording).

## Owner-copy procedure (counts only)

On a backup-API copy of a vault (`learnloop.db.copies.copy_tree_with_databases` into a gitignored
`fixtures-local/` directory; never the live vault), through the isolated wrapper, print counts and nothing else:

```python
import sqlite3, sys
db = sqlite3.connect(f"file:{sys.argv[1]}/state.sqlite?mode=ro", uri=True)
print("tag", db.execute("SELECT algorithm_version FROM writer_fence").fetchone())
for table in ("source_symbol_defs", "source_formula_dags", "source_section_scaffolds", "reading_path_section_passes",
              "pad_block_syncs", "pad_lenses", "adherence_pause_days", "session_cliffhangers", "item_deferrals",
              "attempt_reactions"):
    print(table, db.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
print("spoken/compare_table versions", db.execute(
    "SELECT kind, count(*) FROM pad_block_versions WHERE kind IN ('spoken', 'compare_table') GROUP BY kind").fetchall())
print("pad_text gap jobs", db.execute(
    "SELECT count(*) FROM learner_text_gap_jobs WHERE source_kind = 'pad_text'").fetchone()[0])
```

Then `learnloop upgrade --vault <copy>` and the same counts again: the ten tables and the versions do not move; the
`pad_text` jobs grow only after a settle, by at most the number of standing `spoken` and `compare_table` wordings. Check
the table and column names against the copy's schema before running (`learner_text_gap_jobs` is the gap pipeline's
job table at the time of writing).

## Fixed with the landing, not tag-gated

- A knowledge-map or path "demonstrated" label counted a helped attempt as cold (ledger WB3-1): see
  `docs/reviews/reader-wb3-landing.md`.
