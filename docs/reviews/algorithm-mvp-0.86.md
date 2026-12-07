# mvp-0.86: reveal adjudication, stage 1a (tutor help on practice items, backend)

Branch `decider/reveal-adjudication-stage1`, from `origin/main` `cf8a42b4a1` (`mvp-0.85`, migration head 280). Stage 1
of the [design](reveal-adjudication-design.md) without the feedback screens (the frontend is stage 1b; the sidecar's
feedback payload already carries what it needs, below). Built under the owner's answers of 2026-12-06 to the design's
questions 1 to 3, which replace its recommendations where they differ (design §6, marked there).

**In one paragraph.** After a tutor reply bound to a practice item is shown, a job asks the Decider whether it gave
part of the answer away: per rubric criterion of the question as presented, revealed, partly revealed or not, with the
shown passage that proves it, and whether it gave the answer away. The verdict is stored once (`reveal_verdicts`,
migration 281). Every reader of "was this answer shown" reads a display's verdict where the read may know it and the
word count's ledger rows where it may not (pending, or the Decider gave no answer). What a read may know is ordered by
the verdicts' sequence, never by a clock: a live read knows every verdict, a read of a recorded decision (an attempt,
replayed or judged as of itself) those at or below the watermark the decision recorded, a read below the tag none (and
the verdicts' table is never named). A display whose shown text states the key exactly stays a reveal whatever the
verdict says, when that key is twelve characters or more. A criterion judged only partly revealed is recorded and quoted and decides nothing. A verdict that
arrives after a submit changes nothing about that attempt. The reply's own count now sees a stated short key
(RA-DESIGN-1).

**Review fix round (2026-12-07).** The adversarial review of `4063efdaf9` said do not land (five blockers, five
majors). Each is fixed below, under the orchestrator's rulings; the section "The review's findings" lists them with
their fail-first tests. Where this record's earlier text and that section disagree, that section holds.

**Second review (2026-12-07).** The re-review of `2a142f1dc2` confirmed most fixes and said do not land over five
items; the section "The second review's findings" lists their fixes. It narrows the exact-key floor to keys of twelve
characters or more and holds a display's call budget across restarts.

## The owner's answers, as built

- **Q1, partly revealed: recorded only.** It changes no decision: not cold holds, not a delayed check's own item, not
  coldness receipts, not independence, not priming. The strict readers ("was any part of the answer shown") count a
  display when its verdict says the help gave the answer away or at least one criterion is fully revealed. Priming
  happens when a verdict in the window gave the answer away, or the fully revealed criteria in the window together
  cover the rubric.
- **Q2, a verdict after the submit** changes nothing about that attempt (what was in force at submit stays; a rebuild
  is byte-equal); feedback carries the quote with the marker `arrivedAfterSubmit`. Open decisions after it (the next
  attempt, a cold hold) use it.
- **Q3, history:** nothing is judged at the upgrade; the ordinary job judges displays whose window is still open (no
  attempt on the item since the reply), including replies shown before the upgrade, at the next vault open.
- **RA-DESIGN-1** fixed here: the reply's count is measured with the span measure hints use.
- **Standing rules:** the count decides while a verdict is pending and when the Decider gives no answer; the quote is
  verified verbatim against the shown text; replay reads stored verdicts and never asks; the guards before text is
  shown stay lexical; no hand-set constant; no kill switch and no `[decider_routes]` entry (the judgment goes through
  `decider_judgments.ask_decider`, the count is its fallback); the one OK's words change, not its consent.

## The verdict, and where it is stored

`reveal_verdicts` (migration 281, role `RAW_LEDGER`: a model's answer that nothing stored can recompute, so a rebuild
never clears it, replay reads it and never re-asks; append-only by trigger; its INSERT behind the writer fence; AD
classifies it `PROTECTED`). One row per judged display and item (UNIQUE `display_kind, display_id, practice_item_id`):

| Column | Meaning |
|---|---|
| `seq` | the verdict's sequence: one more than the largest, assigned in the inserting statement under its transaction's write lock (the order verdicts committed in); what a decision knew is the largest `seq` it saw |
| `display_kind`, `display_id` | `tutor_answer` and the question event (the display identity that already existed) |
| `practice_item_id`, `learning_object_id`, `attempt_id`, `basis` | as the reply's `tutor_answer` ledger row carries them (so a stand-in row falls in every reader's window and rule exactly as that row would) |
| `contract_version_id` | the assessment contract the reply was pinned to (`question_events.assessment_contract_version_id`); NULL when it pinned none and the item as it is was judged |
| `shown_hash`, `input_hash` | the shown text's and the whole request's identity (`reveal-judgment-v1`) |
| `displayed_at` | when the help was shown: the reply's `tutor_answer` row's instant, else its `answered_at` (readers' windows place the verdict here) |
| `known_at` | when the verdict was stored, for reports only (a one-second stamp orders nothing) |
| `status` | `ok`, or a "no answer": `unavailable`, `failed`, `invalid` (a tie or a broken response after the one re-ask), `no_rubric`, `too_many_criteria`, `no_input` (no judgment input recorded at display time); `refused` is in the CHECK but a spend refusal now stores nothing (the display waits) |
| `key_stated` | the shown text states the item's key exactly and the learner's own work did not: the display stays a reveal by its ledger rows whatever the verdict says |
| `gave_away_answer`, `shows_any` | the overall answer (NULL unless `ok`); `shows_any` = `ok` and (gave away or any criterion revealed) |
| `criteria_json` | `[{criterion_id, revealed: "true"\|"partial"\|"false", quote, start, end}]`, offsets into the shown text |
| `judgment_ids_json`, `model`, `question_set_version`, `latency_ms` | the `judgment_ledger` rows (one per question, the whole distribution in `rationale`; one naming the status when the Decider was asked and gave no answer), the model, the question set, the request's own time |

**The judgment** (`attempts/reveal_judgment.py`): the experiment's form and prompt (`scripts/reveal_adjudication_stored.py`)
with one sentence added: the learner's own work before the help is sent as `learner_prior_work` and restating it is not
a reveal. What is sent: what was shown (the reply as displayed, a bound Reader answer's excerpt and bridge, each
citation's label and chip excerpt, never a passage's undisplayed rest), the stem, key and rubric criteria with ids from
the pinned contract, and the prior work (the learner's question; on the feedback screen, the attempt's answer; the
draft the Ask request carried, when the job runs from the request). Never the count, priming or history. Argmax per
question, a tie is no answer; a broken response is asked once more inside one admission (two calls at most), then
`invalid`. Registered with the identity pins (`RA1`: prompt, request, input hash).

**The input, recorded at display time** (`tutor/reveal_inputs.py`, `reveal_judgment_inputs`): right after the reply is
stored (at the tag, not withheld), the exact input above, the draft included, and `key_stated`. The immediate job and
the sweep judge that record, with the same input hash; a display without one (shown before the upgrade, or whose record
failed) gets `no_input` and the count decides.

**What each decision knew** (`reveal_watermarks`, `attempts/reveal_decisions.py`): a submission stamps the largest
verdict `seq` when it begins and decides with exactly the verdicts at or below it; the watermark and the verdicts
applied are written in the attempt's transaction (no row when no verdict existed yet: an attempt without one knows
none, as an attempt before the tag) and on its debug payload (`reveal_watermark`, `reveal_verdict_ids`,
`reveal_primed_by`, `reveal_given`), which a replay carries forward verbatim.

**The job** (`attempts/reveal_verdict_job.py`, started by `learnloop_sidecar/reveal_judgments.py`): queued by
`ask_tutor_question` right after the reply is stored and returned, on the context's background jobs (never the reply's
path; a close cancels its request and joins it, bounded). Each execution claims the display in `judgment_work_claims`
under an owner of its own (lease 900 s, a guardrail longer than any request), so a second execution while a lease lives
is refused; one sweep at a time per database in a sidecar process. A stored verdict is never asked again; a
cancellation stores nothing and releases the claim. Every request is admitted under the service's shared, durable
daily envelope (`source_retrieval.service_spend.daily_envelope`, the one every worker and process reserves in), handed
in by the sidecar's worker; when it refuses, nothing is stored, the claim is released and the sweep stops (the rest wait
for the next open). Receipts as every Decider call (`ask_decider`; owner kind `reveal_judgment`), at the request's own
timeout. The sweep at a vault's open judges displays never judged whose window is still open: no attempt on the item at
or after the display's instant (an attempt in the display's second took it into its own window, the read's `(since,
until]` convention). A withheld worked answer showed nothing and is never judged. Below the tag nothing is judged and
the sweep finds nothing.

## What reads the verdict, and what each does

All through the one read (`serve_eligibility`), which takes two bounds: the display window (`since`, `until`: times,
as before) and the knowledge (`Knowledge`: `NO_VERDICTS` below the tag, `LIVE`, or `through(watermark)`). No caller
passes a time as knowledge. The Python read loads only the verdict rows its knowledge admits; the SQL twin takes
knowledge as a required keyword (each caller passes `connection_knowledge`, the vault's tag by the writer binding, or an
attempt's) and runs the ledger-only statement when it reads none or the database holds no `ok` verdict;
`shown_before_sql` anchors each outer attempt to its own watermark. Reads as of an attempt (its own watermark):
`check_once_at_attempt`, the coldness receipt's final stage, `production_admissibility` given a `production_id` (field
memory, placement, probe observations), the lesson-weight replay, the tutor context's "revealed before", the field
signal's leak flag (the question's linked attempt; none linked, the 0.8 flag), the intervention outcomes. Live reads:
serving, submit (by the watermark it stamps), the delayed check's topic read (its display bound the lesson's end), AD's
serve inputs (recorded with the serve, never re-derived).

| Decision (reader) | `ok` verdict the read may know (a key-stated display aside: its rows decide) | partly revealed only | pending / no answer |
|---|---|---|---|
| Priming at submit (`submit_exposure` via `auto_primed_draft`, `submit_decision`), a "Check once" with standing exposure, probe and quick-check offers | primed when a verdict in the window gave the answer away or the window's fully revealed criteria on the item cover a rubric judged there; the display's own rows no longer sum | the display's rows drop out; nothing primes from it | its rows sum against 0.35, as before |
| Cold check holds (`cold_task_holds`), the scheduler's deferral, "Not right now"'s refusal (`cold_check_due_now`) | a stand-in row at `displayed_at` holds for the cold delay when it gave the answer away or fully revealed a criterion; a verdict that showed nothing holds nothing | holds nothing | any row, as before |
| A delayed check's own item and topic (`topic_exposure`), independence of a production (`production_admissibility`), text-gap provenance, the tutor context's "revealed before", the routine serving exclusions, practice search, RO5, readiness checks, exam protection, serve-time exposure, the Reader follow-ups, the delayed-check pickers, the lesson-weight replay (`shown_before_sql`) | as the two rows above, by the reader's question (any shown, or given) | nothing | as before |
| Coldness receipt, `answer_leakage` (`read_answer_shown` rows) | fails on a stand-in (its event id is the verdict's) | passes for that display | any row |
| Coldness receipt, the tutor question on the cold item | hard when the verdict gave the answer away (`tutor_answer_gave_away_on_cold_item`), else soft | soft | the stored 0.8 flag |
| Field signal's leak flag | `gave_away_answer`, when the attempt the question is linked to recorded knowing it | no leak | the stored 0.8 flag |
| Intervention outcomes (`exposure_evidence`, `outcome_for`) | as the strict readers, as of the answer | nothing | any row |
| AD's serve inputs (`pre_exposed`) | read through AD's material view, known by the serve | as priming | as before |
| Feedback (`feedback_bundle.helpReveals`) | each verdict on a reply in the attempt's window, per criterion with its quote, `inForceAtSubmit` / `arrivedAfterSubmit` | listed, quoted | a no-answer verdict is listed with its status; a pending display is not listed |

**What decided an attempt.** At the tag, when verdicts were in force on submit's window, the attempt's debug payload
records `reveal_verdict_ids` and `reveal_primed_by` (`verdict`, `count`, or null when not primed); payloads with no
verdict are unchanged. `auto_primed_reveal_total` stays the count's total (0.0 when the verdict alone primed).

**Left reading the count** (stage 0's twelve "left" readers, unchanged): the router card's and the variant's display
counts, `question_events.reveal_state_json`, router outcomes, AD's warmth and receipts through its material view's raw
rows, AD's history card, an attempt's facts, recognition cues, the hint report, the lesson receipt, a repair episode's
spend, the scheduler's lookup by id. Each still reads the ledger's rows, so a display
judged "not revealed" still warms its learning object and still counts as a display on the router card.

**Where I took the reading that keeps more answers cold** (the owner: where there is a choice, take it):

1. A display whose verdict found only partial criteria loses its count rows entirely: it neither primes nor holds nor
   fails a receipt. The exception (the review's third blocker, the orchestrator's ruling 2): a display whose shown text
   states the key exactly keeps its rows whatever the verdict says, unless the learner's own work before it stated the
   key (a restatement).
2. A criterion judged partly revealed in one display and fully revealed in none never counts toward coverage; coverage
   needs every criterion of a judged rubric fully revealed somewhere in the window.
3. The coldness receipt's tutor question on the cold item is soft when the verdict says it did not give the answer away,
   even when the 0.8 flag is set; the field signal's leak flag likewise (a key-stated display aside).
4. A display whose verdict says nothing was shown holds no cold check, though its count row would have.
5. A judged reply's chip and excerpt `source_review` rows drop with its `tutor_answer` row (the judgment saw them).

Readings that keep fewer answers cold, by the rules rather than by choice: RA-DESIGN-1's count (a stated short key now
writes a row while pending); a paraphrased solution the count missed now primes once judged.

## The review's findings (fix round of 2026-12-07)

Each fix's tests failed on the reviewed tip `4063efdaf9` (its `src` and `migrations` exported ahead of the worktree on
the path; 23 of the 55 tests then in the two files failed), except where said.

| Finding | Fix | Fail-first test(s) |
|---|---|---|
| B1: historical independence reads applied future verdicts (`production_admissibility` had no knowledge bound; field memory, placement) | knowledge is a bound of its own; a production that is an attempt is read as of its watermark | `test_a_historical_independence_read_never_uses_a_later_verdict` |
| B2: one-second stamps (and clock rollback) cannot order a submit and a verdict; lesson-weight's strict `<`; the sweep's same-second window | the verdicts' `seq` and each attempt's recorded watermark decide; no clock comparison decides knowledge; the sweep closes a window at an attempt in the display's second | `test_a_verdict_stored_in_the_submits_second_but_after_it_is_not_what_the_attempt_knew`, `..._before_it_decides_the_attempt`, `test_the_lesson_weight_read_applies_what_each_attempt_knew`, `test_the_sweep_counts_a_window_closed_by_an_attempt_in_the_displays_second` |
| B3: a partial or negative verdict erased an exact statement of the key | `key_stated` floor (`tutor_qa.states_key`: the normalized key of twelve characters or more as a substring; the short-key branch first built here was removed at the second review, below; the learner's own statement exempt); the design's §2.4 amended | `test_a_display_that_states_the_key_stays_a_reveal_whatever_the_verdict_says`, `test_the_learners_own_statement_of_the_key_restated_is_no_floor`; the old verbatim-key test replaced |
| B4: the sweep had no aggregate spend bound | the shared durable daily envelope handed in by the worker; a refusal stores nothing and stops the sweep | `test_the_sweep_stops_when_the_daily_envelope_refuses`, `test_a_spend_refusal_defers_the_display_and_stores_nothing` |
| B5: below the tag, readers named or read the verdicts (an unmigrated read-only database failed; a predecessor analysis read verdicts) | `Knowledge.reads` from the vault's tag (writer binding or config): below it the ledger-only SQL, the table never named | `test_below_the_tag_no_reader_reads_verdicts_on_a_migrated_copy`, `test_below_the_tag_an_unmigrated_read_only_database_reads_as_before` |
| M1: overlapping jobs in one sidecar paid twice (one shared claim owner) | one owner per execution; one sweep per database at a time | `test_an_overlapping_sweep_never_pays_twice_for_one_display`; `test_a_reload_during_a_sweep_starts_no_second_sweep` (passes on the reviewed tip as well: two contexts there had distinct owners) |
| M2: a rebuild dropped the verdict audit trail from the debug payload | the payload's reveal facts are read back and carried verbatim; the watermark also lives in `reveal_watermarks`, which a rebuild never clears | `test_a_rebuild_keeps_every_attempts_decision_facts_and_a_late_verdict_moves_no_table` (full payload equality; then every table compared before and after a late verdict and a rebuild, the paid call's own records aside) |
| M3: the delayed check's topic read used the lesson's end as its knowledge cutoff | the lesson's end bounds displays only; the read is live, and the answer's transaction records the watermark | `test_a_display_window_in_the_past_still_reads_a_verdict_known_now` |
| M4: the sweep judged without the learner's draft | the input recorded at display time; none recorded, `no_input` | `test_the_job_and_the_sweep_judge_the_same_recorded_input`, `test_a_display_without_a_recorded_input_is_never_judged_on_less` |
| M5: intervention outcomes ignored verdicts (RA-S1-1) | verdict-aware through the shared read, as of the answer's watermark | `test_intervention_outcomes_read_the_verdicts_the_answer_knew[count_yes_verdict_no]` and `[count_no_verdict_yes]` |

**Judgment calls of this round.** The display window stays a time window, as directed; the sweep's openness is therefore
the read's own window convention (`>=` at the display's instant), as no sequence is shared between attempt rows and
question events. Decisions whose stored record is itself the decision (a cold task's re-time or withdrawal, an
administration-stage receipt, AD's serve-input row) record their reveal rows (stand-ins carry the verdict's id) but no
watermark: none of them is re-derived. An attempt with watermark 0 writes no row (none known, the same reading as no
row). The field signal reads a verdict only through the question's linked attempt (a practice question's following
attempt); a feedback question is linked to the attempt before it, whose watermark predates the reply, so the 0.8 flag
decides there. The envelope is the service's daily one (`source_service.max_daily_cost_usd`), the one the Decider's
other paths reserve in.

## The second review's findings (2026-12-07)

Each test below failed on the re-reviewed tip `2a142f1dc2` (its `src` first on pytest's path, its `migrations` beside
it): 8 of the 10 tests run there failed; the two that passed are the floor's long-key and restatement tests, which hold
on both.

| Finding | Fix | Fail-first test(s) |
|---|---|---|
| N1: a deferral or crash after a paid call restarted the display's two-call budget | the calls already made for the display (its root receipts in `model_call_receipts`, owner `reveal_judgment` and the display, under the question set; each written before its request is sent) count against `CALL_BUDGET` = 2; a resumed judgment sends only what is left (the re-ask when one call was made); with none left, the verdict is `budget_spent` (a new status in 281), stored without a claim, and the count decides | `test_a_deferral_after_a_paid_call_resumes_with_what_is_left_of_the_budget`, `test_a_display_whose_calls_were_all_made_is_never_asked_again` |
| N2 + N3: the short-key floor missed `0` and `Paris` and floored incidental numbers ("take 10 seconds") | the floor is the unambiguous case only: the normalized key of twelve characters or more as a substring; the short-key branch is gone on both sides of the restatement exemption; a short key is the verdict's, with the count as fallback exactly as before the verdicts | `test_a_short_key_is_never_floored_and_its_verdict_decides[incidental]` and `[stated]` (key `10`, a non-revealing verdict: not a reveal); the long key stays floored (`test_a_display_that_states_the_key_stays_a_reveal_whatever_the_verdict_says`) |
| N4: a delayed check's answer decided by LIVE but recorded its draft's watermark | `answer_exposure`, `topic_exposure` and their `production_admissibility` read take the answer's `decision_knowledge(repository, attempt.draft)`; serving doors stay live | `test_a_verdict_arriving_while_a_delayed_check_answer_is_graded_does_not_prime_it` |
| N5: the intervention outcomes' collector probed and read the verdicts and watermarks below the tag | `exposure_evidence` takes the vault tag's knowledge (its two callers pass it; unset, the connection's) and skips the whole verdict branch below the tag, the table probe included | the two below-tag tests, extended to this collector on a migrated copy and on an unmigrated read-only database (every statement and parameter recorded; none names `reveal_verdicts` or `reveal_watermarks`) |
| Minor: the replacing-insert guard left out `seq` | `seq = NEW.seq` joins the guard | `test_a_replacing_insert_that_reuses_a_verdicts_sequence_is_refused` |
| Third review: a start receipt that failed to store (a busy database) was swallowed as telemetry, so its call went out uncounted and the budget could be exceeded | on the judgment's path only, the call's start receipt is stored before the request is sent; a failed write raises `StartReceiptUnstored` (an admission refusal), so nothing is sent and the display is deferred like a spend refusal; finish receipts and every other caller's receipts stay best-effort | `test_a_start_receipt_that_cannot_be_stored_sends_nothing_and_defers_the_display` (failing on `ca3b2fef4b`); `test_other_callers_still_send_when_a_receipt_cannot_be_stored` (passes on both) |
| Third review: another worker's sweep stored `budget_spent` while worker A's last request was in flight (both receipts written, A's claim live), so A's valid response could not publish | `budget_spent` is stored only after a recheck in its own write transaction: no verdict yet (an existing one is returned), the calls still all made, and no live claim of another execution (the caller's own claim aside, which it still holds while storing); otherwise nothing is stored and the display is left to its owner, or to a later sweep if that owner dies | `test_a_sweep_never_spends_the_budget_of_a_display_whose_last_request_is_in_flight` (failing on `ca3b2fef4b`) |

**A worker frozen across its lease, accepted (third review).** An execution suspended for its whole lease (900
seconds) can resume and send calls on the allowance it read before, after another execution took the display over: at
most the budget again, inside the shared daily envelope, with the verdict's publication still fenced by the claim. A
bounded, small spend inside the approved envelope that needs a process frozen for the whole lease; no per-receipt
admission check is added (ledger RA-V-9).

**A short literal answer while its judgment is pending, by decision.** A short key (fewer than twelve characters after
normalizing: `0`, `10`, `Paris`, `2/13`) shown in a tutor reply counts exactly as the count reads it while its
verdict is pending or deferred, and the verdict decides it once known: a single character or a word with no digit reads
0 there, as on main today. This is pre-existing and kept by decision: telling "the answer is 0" from "take 10 seconds"
is an explicit-answer judgment, the Decider's, and a stricter hand rule costs cold-check data on incidental numbers
(ledger RA-V-3).

**A crash between a response and its verdict.** The call stays spent: its receipt counts against the budget, so a
crash after a response arrives and before the verdict is stored loses that response, and the resumed judgment spends
what is left (at most the one re-ask). At most one call is repeated in that sense, never more than the budget; accepted.

**The two classes, swept across the other callers.**
- *A decision read using live knowledge where the decision records a watermark.* Only attempts record one
  (`record_attempt_knowledge` in `apply_attempt`). Checked: submit's priming (`auto_primed_draft`) and its eligibility
  and cold-task decision (`submit_eligibility_inputs`, `submit_decision`: the draft's knowledge); the delayed check
  (fixed, N4); the Teacher probe's independence (`teacher/probes.record_answer`): it read live under the same
  `BEGIN IMMEDIATE` as the attempt's stamp, so no verdict could land between them, and it now stamps the draft first and
  reads `decision_knowledge` by construction (an answer already stored reads what its attempt recorded); the
  attempt-anchored reads (`production_admissibility` with `production_id`, `check_once_at_attempt`, the coldness
  receipt, field outcomes, placement, probe observations, causal discrimination and attribution, learner context, the
  lesson weight) read the attempt's recorded watermark. The rest are serving or report reads with no recorded decision
  (`gather` in the scheduler, intent serving, quick check, probe eligibility, inline administration's offer; the item
  sets of practice index, objective inputs, source service, deliverable path, retrieval, reader follow-ups,
  instructional exposure, delayed-check candidates): live by design.
- *A collector touching the verdict tables before the version gate.* Every statement naming `reveal_verdicts`,
  `reveal_watermarks` or `reveal_judgment_inputs` outside the store: the SQL twin (`_source` asks `knowledge.reads`
  before `any_verdict_judged`), `shown_before_sql` (ledger-only text below the tag), `verdict_rows` and
  `gave_away_by_verdict` (return before reading), the field signals (gated by the vault tag first), AD's serve inputs
  (gated), `help_reveals` (the serializer asks `judged_here` first), the job and its sweep (`judged_here`), the
  intervention collector (fixed, N5), the store's knowledge helpers (`attempt_knowledge` reads nothing when `reads` is
  false; `current_watermark` only from `stamp_watermark`, after the tag check). The agreement script reads the verdicts
  by design (it is their report, on a copy).

## Tag, migration, upgrade

`mvp-0.86`, `REVEAL_VERDICT_ALGORITHM_VERSION`, `reveal_verdicts_judged`; upgrade row `idempotent_projection` (nothing
is judged at the activation, so nothing derived from history moves; on a synthetic copy the shadow rebuild after the
upgrade shows one mastery row changed, its `algorithm_version` stamp only, as every idempotent tag's does). Migration
281, the head fixture upgraded in place (README). Below the tag: no job, no verdict, the reply's count by
`answer_leak_overlap`, no `helpReveals`; every reader is the predecessor's (`tests/test_reveal_read_identity.py`'s pins
did not move).

## Proofs

- `tests/test_reveal_verdicts.py` (37) with the in-process Decider double `tests/reveal_verdict_fakes.py`: the design's
  fail-first list as the owner's answers adjust it (a paraphrased solution with no shared token primes once judged;
  shared vocabulary above 0.35 primes nothing and holds no cold check once judged not revealed; a stated short key
  writes a row at the tag and none below; pending and each no-answer status leave the count deciding; a broken
  response is asked once more, then `invalid`; a mended one is a verdict; a non-verbatim quote is refused; a verdict
  after the submit leaves the attempt, its payload and a shadow rebuild unchanged with a Decider that raises if asked,
  and shows in feedback marked; below the tag nothing is judged; grading's context is unchanged by a verdict;
  partly revealed criteria prime and hold nothing; two displays each partly revealing a different criterion prime
  nothing; two displays whose fully revealed criteria cover the rubric prime), plus the receipt, the field signal,
  AD's serve inputs, the twin, the bounded read, the job (judged once, cancellation, the sweep's open windows), the
  sidecar (the reply judged off the request, a withheld reply never judged, an open one judged at the next open), and
  "Not right now".
- **Fail-first:** against the base's readers with only the store, the job and the tag copied in (an export of
  `cf8a42b4a1`'s `src` and `migrations` plus those files, on the path ahead of the worktree), 21 of the 35 tests then
  in the file failed: the short key's row, the paraphrase, shared vocabulary, partly revealed (on the long key),
  coverage, one revealed criterion, pending, the four no-answer statuses, no routed Decider, the receipt (pending and
  gave away), the field signal, AD, the twin, the bounded read, both feedback tests, the sidecar. The 14 that passed
  there are the judgment's own contract and job tests and the partly-revealed cases the base's count could not see.
- `tests/test_reveal_verdicts_migration.py` (the delta and the guards), `tests/test_reveal_verdict_agreement.py` (the
  report on a copy: counts, nothing written, nothing private printed, its refusals).

## Pins and goldens moved

- `identities.toml`: the nine pins that hash the vault's tag (as at every tag), and `RA1.prompt`, `RA1.request`,
  `RA1.input_hash` added.
- `effective_defaults.toml`, `diagnosis_journey_golden.json`, `placement_stored_misses.json`: the tag only.
  `cli_surface.json`: `upgrade --to`'s default. `grade_application/history.json`: eleven lines, the hashes that include
  the tag (input captures, the grading request), by its writer, as at `mvp-0.85`.
- 51 test files' chain-tail pins by one (49 by a script, two by hand); 16 earlier migrations' "nothing else changed"
  diffs leave 281's objects out (a script), `test_input_capture_migration` by hand.
- No structure number rose; `reveal_read_identity_pins.json` did not move.
- The review fix: no pin or golden moved (`identities.toml`'s `RA1` pins, `cli_surface.json` and every golden as
  above). Migration 281 gained `reveal_verdicts.seq` and `key_stated`, the `no_input` status, and the tables
  `reveal_judgment_inputs` and `reveal_watermarks` with their guard and fence triggers (23 objects in the delta,
  `REVEAL_VERDICTS_ADDED_OBJECTS`); `fixtures/migration_head/state.sqlite` rebuilt from `cf8a42b4a1`'s 280 file
  (8,101,888 bytes, rollback mode, `integrity_check` ok); `reveal_read_identity_pins.json` still did not move; no
  structure number rose (`attempts.py` at 5,981 lines).

## Assertions changed, and why

- `tests/test_decider_landing.py`: with every Decider switch off the one OK named no Decider; at the tag the reveal
  judgment (which has no switch) is named whatever the switches say. The test now runs at `mvp-0.85` (unchanged
  assertion) and at the head (the new sentence); the Tier-1-off sentence gains "the help you were shown".
- `tests/test_input_capture_migration.py`: 280's added objects compared with 281's left out.

## What stage 1b (the screens) needs

`get_attempt_feedback` (and every reader of `feedback_bundle`) carries `helpReveals` at the tag: a list, one entry per
judged reply in the attempt's window, oldest first: `displayId`, `displayedAt`, `status`, `gaveAwayAnswer` (null unless
`ok`), `criteria` (`criterionId`, `revealed` = `true`/`partial`/`false`, and for the first two `quote`, `start`, `end`
into the shown text), `inForceAtSubmit`, `arrivedAfterSubmit`. A criterion's id matches the rubric criteria the bundle
already lists. An entry with `arrivedAfterSubmit` true gets the plain line that it did not change how this answer was
counted. Absent below the tag; blanked (`[]`) while the item is held for an assessment. The quote is the shown text's
own words (never model prose); the UX audit's P6 owns where it goes and its words.

## The agreement report

`scripts/reveal_verdict_agreement.py COPY [--json OUT]`, on a backup-API copy in rollback mode (step 3 below): counts
only (statuses and the no-answer share; the count against the verdict on both tiers and the 0.8 flag against
`gave_away_answer`; partly-revealed-only verdicts; display-to-verdict and request latency; late verdicts and how many
would have decided their attempt otherwise; the judgment's receipts, calls, tokens and cost). It writes nothing to the
copy and prints no id, text or quote. The owner's blind labelled sample is drawn from the copy separately (not built).

## The owner-copy procedure (for the orchestrator; read-only on backup-API copies; counts only)

Per vault, through the scratch wrapper (`env -i`, scratch `HOME`, `CODEX_HOME`, `LEARNLOOP_CONFIG_DIR`, `TMPDIR`), from
the repository root at this tip. `$BACKUP` is a backup of the vault at `mvp-0.85` with its database `state.sqlite` in
rollback mode; `$WORK` and `$PRIVATE` are outside every checkout and every live vault. No step calls a model: the
upgrade judges nothing, and nothing here starts the sidecar.

```sh
# 0. Three copies (backup API), and the original's hash.
uv run --no-sync python -c "import sys; from pathlib import Path; from learnloop.db.copies import copy_tree_with_databases as c; \
  [c(Path(sys.argv[1]), Path(d)) for d in sys.argv[2:]]" "$BACKUP" "$WORK/a" "$WORK/b" "$WORK/c"
sha256sum "$BACKUP"/state.sqlite > "$PRIVATE/original.sha256"
COUNTS='import sqlite3, sys; c = sqlite3.connect(f"file:{sys.argv[1]}/state.sqlite?mode=ro", uri=True); \
  t = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = \"table\"")}; \
  print("reveal rows by kind", dict(c.execute("SELECT source_kind, count(*) FROM reveal_events GROUP BY 1"))); \
  print("primed attempts", c.execute("SELECT count(*) FROM practice_attempts WHERE primed = 1").fetchone()[0]); \
  print("verdicts", c.execute("SELECT count(*) FROM reveal_verdicts").fetchone()[0] if "reveal_verdicts" in t else "no table"); \
  print("open displays", c.execute("SELECT count(*) FROM question_events q WHERE q.practice_item_id IS NOT NULL \
    AND q.answer_status = \"answered\" AND COALESCE(q.answer_md, \"\") != \"\" \
    AND json_extract(COALESCE(q.source_context_json, \"{}\"), \"$.withheld\") IS NULL AND NOT EXISTS (SELECT 1 FROM \
    practice_attempts a WHERE a.practice_item_id = q.practice_item_id AND a.created_at >= COALESCE((SELECT \
    MIN(r.created_at) FROM reveal_events r WHERE r.question_event_id = q.id AND r.source_kind = \"tutor_answer\"), \
    q.answered_at, q.created_at))").fetchone()[0])'

# 1. Copy a (mvp-0.85): the ledger, the primed attempts, and the displays the job would judge after the upgrade.
uv run --no-sync python -c "$COUNTS" "$WORK/a" > "$PRIVATE/counts_a.txt"

# 2. Copy b: the upgrade, the doctor, a shadow rebuild twice, the counts again (nothing judged, nothing moved).
uv run --no-sync learnloop upgrade --vault "$WORK/b" --to mvp-0.86
uv run --no-sync learnloop doctor --vault "$WORK/b" > "$PRIVATE/doctor_b.txt"
uv run --no-sync learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b1.json"
uv run --no-sync learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b2.json"
uv run --no-sync python -c "$COUNTS" "$WORK/b" > "$PRIVATE/counts_b.txt"

# 3. Copy c, upgraded and put in rollback mode: the agreement report (empty until the vault has verdicts; rerun it on a
#    fresh copy later, after the owner has used the tutor at the tag).
uv run --no-sync learnloop upgrade --vault "$WORK/c" --to mvp-0.86
uv run --no-sync python -c "import sqlite3, sys; c = sqlite3.connect(sys.argv[1]); print(c.execute('PRAGMA journal_mode=DELETE').fetchone()); c.close()" "$WORK/c/state.sqlite"
uv run --no-sync python scripts/reveal_verdict_agreement.py "$WORK/c" --json "$PRIVATE/agreement.json"
sha256sum -c "$PRIVATE/original.sha256"
```

**Checked here:** every command above, in order, on a synthetic backup at `mvp-0.85` (the basic test vault with one
answered and one open tutor reply on a practice item, rollback mode): both upgrades reported `mvp-0.85 -> mvp-0.86`, the
doctor found no issues, both shadow rebuilds reported `{facet: 0, mastery: 1, schedule: 0}` (the one mastery row's
`algorithm_version` stamp only; the same copy's shadow rebuild before the upgrade reports 0/0/0), `counts_a` and
`counts_b` were identical (verdicts 0 after the upgrade, one open display), the report printed zero counts, and the
original's `sha256sum -c` said OK. **What to report, counts only:** the upgrades' results; the doctor's issue counts by
code; `counts_a` against `counts_b` (identical but for the verdicts line, 0 after the upgrade); the shadow digests and
`schedule` 0, mastery changes only in the version stamp; the open displays (what the first open after the upgrade
marks: a reply shown before the upgrade has no recorded input, so it gets `no_input` and costs nothing); the original's `sha256sum -c` line.

## Ledger

- **RA-DESIGN-1:** the tutor reply fixed here; the Teacher message stays open for stage 2.
- **RA-S0-1:** open, not in this path (fixing it moves a stage 0 pin below the tag); deadline before stage 2.
- **RA-S1-1:** the intervention outcomes read the count only; fixed in the review fix round.
- **RA-R-1 to RA-R-9** (the review's other findings): fixed in the review fix round (the table above).
- **RA-V-1, RA-V-2, RA-V-4 to RA-V-8** (the second and third reviews'): fixed; **RA-V-3**, a short literal answer counting as the count reads it
  while its judgment is pending, and **RA-V-9**, a worker frozen across its whole lease, are accepted by decision.

## Not verified

- No live Decider call (every one in tests is the in-process double): latency, cost, the prompt's quality with the
  learner's prior work, and the agreement numbers are the orchestrator's live run and the owner's blind sample.
- The desktop and phone apps were not run; the sidecar is exercised through its handlers (`ask_tutor_question`,
  `feedback_bundle`, a context's load) in-process.
- The owner-copy procedure ran on a synthetic vault only.
- The call budget across restarts is proved with the in-process double's receipts; a real provider's retries inside one
  call (child receipts) are not counted, by design (only root receipts are calls).
- The Teacher probe's stamp-first change has no fail-first test: under its `BEGIN IMMEDIATE` the old live read and the
  stamp could not differ.
- RA-S0-1 (the tutor context's "revealed before" counts an attempt's own linked display) was not in this path and is
  left open with its row.

## The targeted gate

- `scripts/affected_tests.py --base cf8a42b4a1` answers `tests` (the migration and the head fixture are in the diff),
  so every test file ran: 1,738 files in 18 chunks of 100 at `-n 4`, `-m "not arc_close"`, memory-capped, behind the
  suite lock: 36,870 passed, 139 skipped, 6 xfailed, 4 failed. The four, each fixed in its own commit: the
  grade-application golden (the tag's hashes, by its writer), `test_hint_report` (it lifts
  `attempts.AUTO_PRIME_REVEAL_THRESHOLD`; `auto_primed_draft` reads that constant again), the module catalog (the
  vault references, regenerated), `test_reader_followups` (a stand-in connection answers `fetchall` only; the presence
  check uses it).
- After those fixes, the affected set of their two source files (`--base b1b64e944c~1`, 1,144 files, 12 chunks):
  28,694 passed, 82 skipped, 6 xfailed, 0 failed; then the four files above with the reveal tests, the reveal-read
  identity, the identity pins and the structure ratchets: 517 passed.
- `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken; `scripts/check_gate_partition.py` (37,085 collected:
  landing 37,019 + arc_close 66); the four vault validators pass; the vault references regenerated after the last
  source commit, and a second run changed nothing.
- The review fix, the same way: every test file again (1,739 files, 18 chunks): 36,825 passed, 139 skipped,
  6 xfailed, 69 failed in 13 files, fixed in their own commits: a borrowed read-only repository has no path (its
  knowledge comes from its connection), a stand-in vault without a config (the tag read through `getattr`), a
  `no_input` record no longer takes a claim (`test_learner_blindness_relax`), and `reveal_inputs` had joined the
  tutor's import cycle (its two tutor reads are handed in). Then those 13 files with the structural tests: all passed;
  then the affected set of the fixes' source files (1,559 files, 16 chunks): 24,939 passed, 100 skipped, 6 xfailed,
  0 failed. `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken; `scripts/check_gate_partition.py` (37,105
  collected: landing 37,039 + arc_close 66). The vault references regenerated after the last source commit; a second run changed nothing; the four
  validators pass.
- The second review's fixes: the migration and the head fixture changed, so every test file ran again (1,739 files,
  18 chunks of 100 at `-n 4`, `-m "not arc_close"`, memory-capped, behind the suite lock): 36,900 passed, 139 skipped,
  6 xfailed, 0 failed (the last four chunks rerun whole after the run was stopped from outside during chunk 14).
  `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken; `scripts/check_gate_partition.py` (37,111 collected:
  landing 37,045 + arc_close 66); the vault references regenerated after the last source commit, a second run changed
  nothing, and the four validators pass. No pin or golden moved; 281's text changed (the `budget_spent` status, `seq`
  in the replacing-insert guard) and the fixture was rebuilt (8,101,888 bytes, 1,978 pages, none free, rollback mode,
  `integrity_check` ok).
- Not run: the arc-close gate, the durability lane, the owner-vault lane (no owner-lane test was edited; four edited
  files hold owner-lane tests beside the chain-tail pins that moved), vitest and cargo (no frontend change).
