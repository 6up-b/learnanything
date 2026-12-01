# mvp-0.79: released holds and regrades feed the probe episode's belief

Refactor step K9.17, designed in `docs/reviews/refactor-k9.13-k9.17.md` ("K9.17 design and stop decision"); fixes
refactor bug ledger K9-3. One constant (`REVISED_PROBE_READING_ALGORITHM_VERSION` in `algorithm_versions.py`, read
through `revised_probe_readings_on`), one upgrade row (`ops/upgrades.py`: `revised_probe_beliefs_then_rebuild`), one
test row (`tests/test_upgrades.py`). No migration. No kill switch (owner rule, 2026-11-16). Below the tag every reading
and every stored byte is mvp-0.77's.

**The tag's name.** `mvp-0.79` is reserved for this step while `mvp-0.78` (the workbench v3 branch) lands first. This
branch builds it as the successor of `mvp-0.77`: at that merge `mvp-0.78` goes before it in `SUCCESSOR_CHAIN` (the
upgrade row's predecessor is read from the chain, so nothing else names it), and the chain-pinned tests and the goldens
that carry the tag move again with their writers.

## What changes for the learner

When the grader held a diagnostic probe answer for review, or a later regrade changed its grade, the diagnosis never
heard about it: a held answer stayed "answered, says nothing" after a regrade or an adjudication validated it, and a
regraded answer kept counting as the grade it first got. From the tag the diagnosis reads such an answer as the grade
that stands now, at the place the answer had in the probe sequence: what the diagnosis believes about the cause of a
miss, which probe it asks next, and when it stops asking can change. An answer still held for review, or one given
after the answer was shown to the learner, still says nothing. A released answer does not count toward the number of
probes the episode needs (it was not counted when it was given, and that count is kept as recorded).

## What changes at the tag

- **The reading** (`diagnosis/probe_episodes.py`, `revised_observation_row`, applied by
  `effective_episode_observations`, which every episode reader uses: the posterior's gather and fold, completion, the
  as-of reader). A presented answer's observation is replaced, in the effective view only, when its first grade was
  replaced by a later write (`grading_epochs.graded_more_than_once`) and the attempt's current epoch is that revision.
  The replacement is the observation the revision would have made: the outcome classified by the observation writer's
  own code (`_graded_outcome`: the attempt's current score over the item rubric's maximum, its current error events,
  the don't-know and empty-stuck rule, the §8.2 trace over the current evidence rows) through the presentation's frozen
  card and slot map, and the writer's own weight (`_evidence_weight`: the recorded contamination's damping, the task's
  committed evidence share, the trace's assessable mass). Both functions are extracted unchanged from
  `_record_presentation_observation`, which calls them, so a revision to the first grade's score reads exactly as the
  recorded observation. The row keeps its place in the episode, so later evidence folds against the revised running
  posterior (`fold_posterior` unchanged).
- **What contributes nothing**: an answer held now (the held-grade view already reads it inert); an answer exposed
  before it was given (its stored `answer_exposed`, or, for one held at writing, the exposure judged from persisted
  rows as of its writing); an observation that neither updated belief nor was held at writing.
- **Qualifying count, as recorded.** The revised row keeps `eligible_for_completion` as written: a released hold moves
  belief but completes nothing, and the serving gates' vault-wide and session counts (`effective_qualifying_total`)
  are unchanged. This is a judgment call (the design's step 1 speaks of the observation's contribution); a released
  hold counting toward completion would also move the onboarding ceiling and the session cap, which is quota policy,
  not belief.
- **The as-of reader** (`effective_posterior_as_of`, the router objective's miss-cause sensor and decision state)
  starts its fold at the first observation a revision published by its cutoff reads otherwise (an update where none
  was recorded, another outcome, another weight), and reads only a revision whose epoch was written by the cutoff.
- **Stored misconception marginals** (`learner_state_beliefs`, COMPAT, no reader in `src`; empty in the three owner
  copies at the table review of 2026-11-11). The regrade (`attempts/regrade.py`, in its transaction, after the replay
  re-mints the error events) and the CLI adjudication (`cli/grading.py`, in its transaction) persist the marginals of
  the revised answer's episode again (`persist_episode_beliefs`), through one attempts door
  (`attempts.reproject_revised_probe_beliefs`; `ops` and `cli` do not import `diagnosis`). Only when the episode is
  its learning object's latest: the rows are keyed by learning object, and a later episode never reads an earlier
  episode's answers, so persisting the earlier one would overwrite the later belief.

### Where the design was stale, and what the code decided

- **Storage stop (design step 3).** No new carrier and no migration: the revision's inputs are already on the
  append-only grading-evidence ledger, which every revision writer (the regrade, the adjudication) writes in one
  transaction with its next `grading_revision`, so a retry or a concurrent regrade leaves one current epoch and one
  reading per attempt. The reading is derived at read time and nothing is stored, so a rebuild reproduces it by
  construction.
- **Maximum points.** The design names the epoch's frozen contract; the code classifies against the item rubric's
  maximum, as the observation writer and the regrade's own probe-grade publication
  (`dual_write_regraded_probe_grade`) do. A different maximum in the revision would read a regrade to the first score
  differently from the observation.
- **An intermediate revision for a past cutoff.** Each revision re-mints the attempt's error events, so a revision a
  later one replaced cannot be classified again; an as-of cutoff before the current revision reads the receipt.
  Every caller reads at the present instant.
- **The adjudication's reprojection** sits in the CLI adapter, the only production caller of the grade adjudication:
  a lazy import from `attempts/grade_resolution.py` into the attempts door grew the largest import cycle from 86 to
  136 modules. A held presented answer cannot be adjudicated through the CLI anyway (ledger K9-62); in production a
  regrade releases it.
- **The writer fence.** No new fenced table: the marginals are persisted inside the revision's transaction, whose
  grading-evidence insert is fenced, so a writer bound to another tag is refused whole (test below).

## Rows whose meaning changes

None is rewritten. What reads differently: `probe_observations` rows of revised presented answers (their effective
reading, not their bytes), every episode posterior computed from them, `probe_observations.posterior_before` of
answers recorded after a revision (written from the revised posterior), and `learner_state_beliefs` rows of the
episodes holding one (persisted again). Kept as recorded: the observation rows, the selection-time posteriors on
`probe_presentations`, `probe_episodes.completion_*` and the repair receipts, the qualifying counts.

## The upgrade walk

`learnloop upgrade` from `mvp-0.77` runs one activation in one transaction: every attempt with an observation whose
first grade a later write replaced is collected, the marginals of each such answer's episode (its learning object's
latest) are persisted again under the tag, then a whole-vault rebuild under the tag, whose receipt is the completion
record. What a rebuild after the upgrade changes: nothing a rebuild derives (no rebuilt projection reads the episode
posterior; the shadow rebuild's mastery, facet and schedule deltas are zero on the seeded vault on both sides). What
the upgrade changes: the stored marginals of affected episodes (with the activation's clock as their write time), and
from then on every read of those episodes' posteriors.

## Tests

`tests/test_probe_held_release.py` (19), each tag-side test fail-first (with the implementation reverted on the tag
commit 8 failed, every predecessor side and the "contributes nothing" guards passed):

- the two the design names: `test_a_released_hold_moves_the_episode_posterior` and
  `test_a_regrade_of_a_probe_answer_moves_the_episode_posterior`, both sides, explicit posteriors (the discriminating
  card's full-score and low readings as literals, and a twin vault answering the revised score directly);
- a hold in force, a released hold that was exposed, and an exposed answer regraded contribute nothing;
- the latest revision is read once (two regrades to the same score, then a third; two adjudications);
- the recorded observation is never rewritten (both sides);
- a later answer's recorded `posterior_before` is the revised belief (both sides);
- the as-of reader sees a revision only from its publication, and names the observation's instant (both sides);
- the marginals are persisted again by a regrade that releases a hold (both sides);
- the upgrade on a seeded vault at `mvp-0.77` with a released hold and a regrade: the posterior and the marginals
  equal those of the same history lived at the tag, and no row of the ten raw tables the reading uses moves;
- live against rebuild, both sides: a shadow rebuild shows zero mastery, facet and schedule deltas, leaves the live
  database's hash unchanged, appends none of those raw tables and reads the same posterior and marginals; a real
  rebuild leaves the raw tables and the reading as they were;
- the writer fence: after the upgrade a regrade by a writer bound to `mvp-0.77` is refused whole, the marginals and
  raw tables unchanged.

## Owner-copy procedure

Run by the orchestrator, on backup-API copies only, printing counts and digests, never content.

1. Copy each owner vault with `learnloop.db.copies.copy_tree_with_databases` to a scratch directory under
   `fixtures-local/` (two siblings per vault: `pre` and `up`); record `sha256` of each live `state.sqlite` before and
   after.
2. On `pre`, at `mvp-0.77`, print counts only: presented answers (`probe_observations`), held at writing
   (`features_json` carrying `grade_held_for_review`), held now (`held_grades.held_attempt_ids`), revised
   (`grading_epochs.graded_more_than_once` over each attempt's grading evidence, superseded rows included), of those
   released (held at writing and not held now) and exposed (`contamination_json` carrying `answer_exposed`); episodes
   holding a revised answer; `learner_state_beliefs` rows. For each such episode print a digest: `sha256` of
   `json.dumps(episode_posterior(...).posterior, sort_keys=True)` with values rounded to 12 places.
3. `learnloop rebuild --shadow --json --vault <pre>`: print the summary counts.
4. On `up`: `learnloop upgrade --to mvp-0.79 --vault <up>`, then the same counts and digests; the digests of episodes
   without a revised answer must equal step 2's, and each changed digest must belong to an episode holding a revised,
   unexposed answer not held now. Print the number of `learner_state_beliefs` rows whose `algorithm_version` is
   `mvp-0.79`.
5. On `up`: `PRAGMA foreign_key_check` (expect no rows), `learnloop doctor --vault <up>`, then two rebuilds; the
   counts and digests after each must be identical, and `sha256` of the raw tables (`probe_observations`,
   `grading_evidence`, `raw_grade_events`, `grade_interpretations`, `error_events`, `blind_grade_records`) must equal
   the `pre` copy's.
6. Verify the live hashes of step 1 again; delete the copies.

G3 measured zero released or regraded probe answers on its November copy, so step 4 may change nothing; the seeded
test above is the positive control.

## Open

- K9-62 (queued): a released probe answer still has no probe grade, so the canonical projection banks no reliable
  mass for it; its own successor.
- Owner call: whether a released hold should also qualify toward completion and the serving gates (built: it does
  not).
