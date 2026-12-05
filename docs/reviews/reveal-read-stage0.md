# Reveal adjudication, stage 0: one read of "was this answer shown"

Branch `refactor/reveal-read-stage0`, from `37cf005a55` (`origin/main` at `mvp-0.84`, migration head 280, plus the
[design](reveal-adjudication-design.md)). Stage 0 of the design (§4): every reader of the reveal ledger asks one
function. A pure refactor: no tag, no migration, no config key, no new constant, no verdict parameter. Every reader
answers as before, byte for byte (below). The Decider, `reveal_verdicts` and stages 1 and later are not built.

## The one read

In `src/learnloop/serve_eligibility.py` (the leaf every serve path already imports; it still imports nothing of
LearnLoop but `reveal_coverage`, so `lint-imports` stays at 56 kept, 0 broken):

```python
@dataclass(frozen=True)
class AnswerShown:
    rows: tuple[Any, ...] = ()       # the rows that count, in the order read (oldest first)
    total: float = 0.0               # math.fsum of their amounts
    any_shown: bool                  # property: was any part of the answer shown (any row)
    def reaches(self, cutoff: float) -> bool   # was the answer given (total >= the reader's cutoff)

def answer_shown(reveals, *, practice_item_id=None, learning_object_id=None,
                 since=None, until=None, rule=None) -> AnswerShown
def read_answer_shown(repository, *, practice_item_id, learning_object_id=None,
                      since=None, until=None, rule=None) -> AnswerShown

# the SQL twin
def answer_shown_where(*, items=None, basis=None, since=None, since_inclusive=False, until=None,
                       linked_attempt_id=None, linked_kinds=(), routine_from=None,
                       routine_by_coverage_only=False, bound=None, unlinked_kinds=(), exclude_ids=())
    -> tuple[str, list]
def items_shown(connection, *, cutoff=None, **window) -> set[str]
def shown_exists(connection, **window) -> bool                # LIMIT 1: whether any row counts
def rows_shown(connection, columns, *, distinct=False, order=None, **window) -> list[Row]
def total_shown(connection, **window) -> float
def shown_before_sql(*, alias, item, before) -> str          # EXISTS for a correlated subquery
```

The two questions of the design's §2.4 are `AnswerShown.any_shown` (the strict readers: any positive amount, in
fact any row) and `AnswerShown.reaches(cutoff)` (the sum readers). Scope is an item OR its learning object (either,
or neither for every row); the window is the ledger's convention, `(since, until]`; whatever else a reader's window
is (a routine display's coverage, its own self-grade disclosure, a display linked to an attempt, the lesson's own
displays) is the reader's `rule`, kept as it was. The cutoffs are passed from where they are defined
(`AUTO_PRIME_REVEAL_THRESHOLD`, still named so); none is added.

**Room for stage 1.** Readers reach rows only through `gather` / `check_once_at_attempt` (whose
`EligibilityInputs` feed `submit_exposure` and `cold_task_holds`), `read_answer_shown`, or the SQL twin. Stage 1 can
add the verdicts there (a verdict read beside the rows in `read_answer_shown` and `gather`, a join in
`answer_shown_where`) and let `AnswerShown` carry them, so `any_shown` and `reaches` answer from the verdict where one
is known and from the rows where none is, without touching a reader. One exception: adaptive difficulty's
`serve_inputs` builds its `EligibilityInputs` from its material view's rows itself (it must, to leave out withheld
items), so stage 1 hands it the verdicts there.

`Repository.total_reveal_amount` (no source caller; one test) is gone: its test
(`test_submit_exposure_is_the_sql_total_row_for_row`) now pins `submit_exposure` against `total_shown` with submit's
window (`routine_by_coverage_only`, `bound`), on the same random ledgers, with the same assertions.

## Census

Every source file that reads `reveal_events` rows or amounts, at `37cf005a55`. The design counted 27; there are 30:
17 now call the one read, 2 already reached it through `gather` and `submit_exposure` (unchanged), 11 are left (and
one more read in `scheduler.py`, a lookup by id, is left). Besides those: 3 files whose reads are a writer's own
idempotency check, the store itself
(`db/stores/questions.py`), one file that records the decision's row ids without reading the ledger
(`daily_plan/plan_records.py`), and three files of table metadata (`db/table_roles.py`,
`adaptive_difficulty/protected_tables.py`, `adaptive_difficulty/column_classes.py`). Classes: **live** (a decision
or a record taken now), **replay** (a derived value rebuilt from history), **report** (read for display or
analysis). Readers that call a moved reader (the five callers of `production_admissibility`,
`attempts.reveal_total_for_submission`, `auto_primed_draft`, the serving doors of `topic_exposure`, the daily
plan's and the teacher's callers of `revealed_items`, `serving_exclusions` of `items_revealed_between`,
`probe_presentations`/`probe_offer`, `inline_administration` and every `decide` path) ask through it and are not
listed again.

### Moved: they call the one read

| Reader (base line) | Class | The question today | Now |
|---|---|---|---|
| `serve_eligibility.submit_exposure` (`:505`) | live: priming at submit, a "Check once", probe and quick-check offers, a cold check's standing exposure | the item; since its last attempt (exclusive), plus an `answer_display` linked to that attempt in its own second; a routine display by its coverage (stamped from `at` − 25 h, whatever attempts came between); nothing after `window_until`; the submission's own self-grade disclosure exempt; every kind; **sum ≥ 0.35** | `answer_shown(..., rule=...)`, `reaches(AUTO_PRIME_REVEAL_THRESHOLD)` |
| `serve_eligibility.cold_task_holds` (`:590`) | live: cold check serve and re-time | the item OR its LO; a non-routine row after the task's creation, for one cold delay; a routine display covering now; nothing after `window_until`; own disclosure exempt; **any row** | `answer_shown(..., until=window_until, rule=not exempt)` |
| `diagnosis/quick_check.py:200` | live: quick-check offers | reads every row once and passes each item's to `gather` (`reveal_rows`) | through `gather` (unchanged file) |
| `adaptive_difficulty/serve_inputs.py:110` | live: AD's incumbent record | `submit_exposure` over the material view's rows | through `submit_exposure` (unchanged file) |
| `scheduling/scheduler.py:2052` `_cold_task_reveals` | live: `deferred_cold_followups` (what the queue says is held back) | the item OR its LO; a non-routine row in (task created, now] with a readable stamp; a routine display covering now; **any row** | `read_answer_shown(..., rule=release(row) is not None)` |
| `attempts/reveal_ledger.py:258` `production_admissibility` | live and replay: probe, lesson-probe, placement and field independence; a closed lesson's delayed check | the item OR its LO in (since, produced_at]; a routine display by its coverage (also before `since`, and stamped after the reader's clock); minus a lapsed routine display, the production's own disclosure, the excluded attempt's linked rows, the caller's exemptions; **any row** (reports the first row and the plain sum) | `read_answer_shown(..., rule=counts)`; the reported amount is still the plain sum in row order |
| `attempts/delayed_check_exposure.py:26` `topic_exposure` | live: the serving doors and the answer's transaction | own item in (since, now], not the check's own disclosure: **any row**; item OR LO in (since, lesson end], not the lesson's own displays (`lesson:<id>`), not own: **sum ≥ 0.35** | two `read_answer_shown` calls, `any_shown` and `reaches(AUTO_PRIME_REVEAL_THRESHOLD)` |
| `attempts/coldness_receipt.py:702` | live: the coldness receipt (stored) | item OR LO in (interval start, end]; **any row** fails `answer_leakage`; each row then classed hard or soft by item and surface group | `read_answer_shown(...).rows` |
| `substrate/intervention_outcomes.py:172` | replay: intervention outcomes (derived) | item OR LO in (answer − 1 day, answer]; **any row** | `answer_shown(...).any_shown` |
| `delayed_checks.py:31` `revealed_items` | live: the delayed-check and readiness pickers | basis `lesson:<id>`, ever: **any row**; every row ever on the item: **sum ≥ 0.35** | `items_shown(basis=...)`, `items_shown(cutoff=AUTO_PRIME_REVEAL_THRESHOLD)` |
| `db/stores/practice_index.py:340` `items_revealed_between` | live: routine serving exclusions | (since, until], or a routine display from since − 1 h; AD's withheld rows skipped; **any row** | `items_shown(since, until, routine_from, exclude_ids)` |
| `practice_index/retrieval.py:319` `filter_context` | live: practice search's exact filter | at or after now − 1 day, or a routine display from an hour before; **any row** | `items_shown(since_inclusive=True, routine_from=...)` |
| `daily_plan/objective_inputs.py:498` | live: RO5 check eligibility | ever; **any row** | `items_shown()` |
| `source_retrieval/deliverable_path.py:1020` `check_item` | live: a readiness check's item | the LO's items, ever; **any row** | `items_shown(items=...)` |
| `db/stores/source_service.py:222` `shown_items` | live: exam protection | the items, ever, but not an `answer_display` linked to an attempt; **any row** | `items_shown(items=..., unlinked_kinds=...)` |
| `db/stores/source_service.py:779` `serve_time_exposure` | live: an independent check at serve | the item's family, at or after since, or a routine display from an hour before; **any row**, ids recorded | `rows_shown(...)`, the same SQL text, so the same ids in the same order |
| `instructional/exposure.py:174` `independent_check_eligibility` | live | as `serve_time_exposure` | as `serve_time_exposure` |
| `diagnosis/text_gaps/provenance.py:76` | live: a learner question's write record | the item, at or before the question; **any row** | `shown_exists(items=[item], until=at)` |
| `learner/lesson_weight.py:1207` `qualifying_outcomes` | replay: lesson-check outcomes and the lesson-weight fit | the item, strictly before the attempt; **any row** (correlated `NOT EXISTS`) | `NOT {shown_before_sql(...)}`, the same SQL text |
| `instructional/reader_followups.py:379` `revealed_families` | live: a Reader session's follow-up candidates | every row, then those inside the session; **any row** | `rows_shown(distinct, order=created_at)`, the session filter kept |
| `learner_context.py:1385` | live: the tutor's and the MCP read model's "revealed before" | the item, at or before the attempt; a count only ever compared with zero, so **any row** | `shown_exists(items=[item], until=...)` |

### Left: a question that is not one of the two

| Reader (base line) | Class | Its question | Why left; what stage 1 must decide |
|---|---|---|---|
| `daily_plan/router_card.py:603` | report: the router card's signals | how many rows in [since, now) | a count of displays; whether a display judged "not revealed" still counts as "answers revealed" on the card |
| `router_objective/picks.py:120` | report: a variant's instruction count | how many rows on the LO in (report, observation) | a count; as above |
| `router_objective/question_state.py:72` | live record: `question_events.reveal_state_json` (`reveal_state_v1`) | count and sum per kind on the item, ever | a per-kind tally written into a versioned record; a verdict-aware state is a new state version, its own decision |
| `router/outcomes.py:361,431` | replay: router outcomes (derived) | every row as an exposure time (item and LO) and the LO's summed amount between attempts (`reveal_amount`, a feature) | a batch index of times and a feature value, not a cutoff; verdicts would move derived outcomes, which needs a tag and a rebuild |
| `adaptive_difficulty/material_view.py:1511` and its readers (`history_resolve`, `repeat_receipts`, `serving`, `report`, `replay`) | replay and report: warmth, receipts, the dose report | when the LO or item was last exposed | a time, not whether; whether a judged "not revealed" display still warms its LO |
| `adaptive_difficulty/history_card.py:225` | report: AD's history card | the rows themselves | a listing |
| `attempts/facts.py:400` | record: an attempt's facts (evidence packets EP0) | the rows between the previous attempt and this one | a listing; the evidence packet spec adds the verdict beside the rows (design §5) |
| `recognition/ledger.py:45` | replay: recognition cues | each LO row as an exposure time | a time; as AD's warmth |
| `hints/report.py:765` | report: the hint report | each positive row's position against an attempt's window (inside, ambiguous, outside) | a third question (where a row falls); stage 1 decides whether judged rows are listed |
| `teacher/service.py:2943` | report: the lesson receipt | the lesson's own rows | a listing (stage 2 owns the lesson) |
| `diagnosis/remediation.py:126` | report: a repair episode's spend | the sum of the rows stamped with the episode | a spend, not an exposure: it stays the count's record |
| `scheduling/scheduler.py:2233` | live record: a deferral's rows | the rows whose ids the decision returned | a lookup by id |

Writer idempotency, not a reader: `attempts/reveal_ledger.py:466,519,657` (a display already recorded),
`diagnosis/split/card.py:391,450` (a repair already charged), `learnloop_sidecar/handlers/figures.py:1357` (a
figure's reveal already written). Not the ledger: `field/signals.py:271` and the coldness receipt's hard or soft
tutor question read `question_events.leak_suspected` (the 0.8 flag; stage 1's `gave_away_answer`); the
contamination report's floor (`ops/contamination/detectors.py:359-385`) reads one display's
`question_events.leak_overlap` against 0.35 (stage 6).

## Proof of identity

`tests/test_reveal_read_identity.py` calls each moved reader's public entry point on two vaults and compares the
result with `tests/reveal_read_identity_pins.json` (floats by `repr`, so a last-bit change fails; generated ids under
an alias):

- the migration head fixture, brought to the latest tag (`head_vault_at_latest`): its ledger is empty;
- a synthetic vault: one row per source kind, a routine feedback display, two self-grade disclosures (the asking
  submission's own and another's), a lesson display (`lesson:L1`) and a closed lesson's, an `answer_display` linked
  to an attempt in its own second, a zero amount, an item whose rows sum just under 0.35 (0.3 + 0.0499999), one row
  of exactly 0.35 and two of 0.175, a routine display at exactly its coverage's edge, a row at exactly one cold
  delay, a row after the probes' "now", two unattempted items (one revealed), two cold tasks, two lessons, two
  questions; each reader asked at six instants, bounded and live, with and without a submission.

**How the before-values were captured.** The test and its pins were committed (`765e881f01`) on top of the base with
no source change, the pins written by the capture mode on that tree. The tutor context's case was added after the
move; its pins, and all the others again, were captured against an export of the base commit's source
(`git archive 37cf005a55` of `src/`, `tests/`, `migrations/`, the head fixture), and every pin already committed came
out identical (`6ef7d00843`). In the review's fix round the capture mode became `--capture --base-export DIR`: it
refuses a directory with `.git` or without `src/learnloop`, puts the export's `src` and root first on the path, and
refuses to write unless `learnloop` and `tests.helpers` were imported from the export; it writes the pins into the
export, to be copied over only after every earlier pin is checked unchanged. Three cases were added that way: the
coldness receipt (`evaluate_final_coldness` for each open cold task, with and without the cold attempt, at six
instants), intervention outcomes (`outcome_for`: an intervention two days before an unaided attempt on each item at
each instant, against the ledger's exposure evidence) and the SQL twin's sum (`total_shown`, below); every earlier pin
came out identical again. The pins were never rewritten after a source change.

**The twin's sum against the removed method.** The `total_shown` case asks, for each item, four `since`, four `until`,
with and without a linked attempt and with and without routine coverage, what the base's
`Repository.total_reveal_amount` returned (on the base the case calls it; now it calls `total_shown`, with the base's
`until` as `bound` when routine coverage is on, and as both `until` and `bound` when it is not). Fail-first: before the
fix round's change, the twin let a display linked to the attempt through after `until`; the case failed on
`pi_svd_define_001|attempt_minus_1h|attempt_minus_30m|True|False`, `until` 1.0 against the base's 0.0. `until` now
bounds the linked branch too (routine coverage unchanged).

**Exact equality.** The pins compare floats by `repr`. `test_submit_exposure_is_the_sql_total_row_for_row` now
asserts `exposure.total == max(sql, 0.0)` exactly (it used `approx(abs=1e-12)`): `math.fsum` is correctly rounded and
SQLite's compensated `SUM` gives the same double on those ledgers. Exactness across the two forms is not guaranteed in
general (a compensated sum is not always correctly rounded), which is why each reader is pinned against its own base
form, Python against Python and SQL against SQL, never across.

One reading difference exists only on corrupt data: the intervention check used to parse every row's stamp until the
first match, it now parses only the rows on the item or its LO (a stamp is written by `utc_now_iso`, so none is
unreadable).

## Ledger

- **RA-S0-1** (new, open). The tutor context's `revealed_before` (`learner_context.py:1385`) counts any row on the
  item stamped at or before the attempt, so an attempt's own feedback display (`answer_display` linked to it,
  written after it in the same second) marks it "revealed before": the pinned synthetic case shows it
  (`learner_context.learning_context.revealed_before`, the attempt on A, whose only earlier-or-equal row is its own
  linked display). Every other reader leaves a linked post-attempt row out (`POST_ATTEMPT_REVEAL_KINDS`). Shown to
  the tutor and the MCP read model only; no stored value. Not fixed here (stage 0 changes nothing).
- **RA-DESIGN-1** stays open for stage 1's tag, as the brief says.
- Text-gap provenance and the tutor context ask existence with `shown_exists` (`LIMIT 1`): provenance had `LIMIT 1`
  on the base and the first round read every matching row (the review's minor); same booleans.

## Not done here, for stage 1

- The verdicts themselves, `reveal_verdicts`, the job, and `AnswerShown` reading them (the design's §2.4).
- AD's `serve_inputs` builds its own inputs: stage 1 gives it the verdicts there.
- The twelve readers left above, each with the decision named in its row.
- `production_admissibility` reports a plain sum in row order and every other reader a correctly rounded one: kept,
  since the amount is reported; stage 1 can pick one when the amount stops deciding.

## Gate

See the report of this step (test counts there). Identity pins, the protection surface matrix and the goldens did
not move; the structure ratchet's `scheduler.py` line count went down (4472 to 4468) and was lowered by hand.

The RO1 availability scan (`tests/test_ro1_availability_reads.py`) read one literal at a time. Once the reveal
subquery's text moved into `shown_before_sql`, it no longer saw `lesson_weight.qualifying_outcomes`, whose real
attempt cutoff (`AND a.created_at <= ?` when `until` is given) sits in a variable, `bound`, spliced into the query.
The first round removed the entry; the review found that this hid a real bounded read. The fix round makes the scan
read an f-string whole: a spliced local name as every literal it is given in the function, a spliced call of a
module-level helper that returns literal SQL (`shown_before_sql`) as that text. The entry is back, and
`test_a_cutoff_assembled_from_fragments_is_discovered` asserts the function is found (a strict xfail first, at
`b6f941cf4e`). No other function newly surfaced.
