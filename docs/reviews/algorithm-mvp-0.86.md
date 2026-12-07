# mvp-0.86: reveal adjudication, stage 1a (tutor help on practice items, backend)

Branch `decider/reveal-adjudication-stage1`, from `origin/main` `cf8a42b4a1` (`mvp-0.85`, migration head 280). Stage 1
of the [design](reveal-adjudication-design.md) without the feedback screens (the frontend is stage 1b; the sidecar's
feedback payload already carries what it needs, below). Built under the owner's answers of 2026-12-06 to the design's
questions 1 to 3, which replace its recommendations where they differ (design §6, marked there).

**In one paragraph.** After a tutor reply bound to a practice item is shown, a job asks the Decider whether it gave
part of the answer away: per rubric criterion of the question as presented, revealed, partly revealed or not, with the
shown passage that proves it, and whether it gave the answer away. The verdict is stored once (`reveal_verdicts`,
migration 281). Every reader of "was this answer shown" reads a display's verdict where one is known by its instant and
the word count's ledger rows where none is (pending, or the Decider gave no answer). A criterion judged only partly
revealed is recorded and quoted and decides nothing. A verdict that arrives after a submit changes nothing about that
attempt. The reply's own count now sees a stated short key (RA-DESIGN-1).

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
| `display_kind`, `display_id` | `tutor_answer` and the question event (the display identity that already existed) |
| `practice_item_id`, `learning_object_id`, `attempt_id`, `basis` | as the reply's `tutor_answer` ledger row carries them (so a stand-in row falls in every reader's window and rule exactly as that row would) |
| `contract_version_id` | the assessment contract the reply was pinned to (`question_events.assessment_contract_version_id`); NULL when it pinned none and the item as it is was judged |
| `shown_hash`, `input_hash` | the shown text's and the whole request's identity (`reveal-judgment-v1`) |
| `displayed_at` | when the help was shown: the reply's `tutor_answer` row's instant, else its `answered_at` (readers' windows place the verdict here) |
| `known_at` | when the verdict was stored (what a decision at an instant could have known) |
| `status` | `ok`, or a "no answer": `unavailable`, `refused`, `failed`, `invalid` (a tie or a broken response after the one re-ask), `no_rubric`, `too_many_criteria` |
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

**The job** (`attempts/reveal_verdict_job.py`, started by `learnloop_sidecar/reveal_judgments.py`): queued by
`ask_tutor_question` right after the reply is stored and returned, on the context's background jobs (never the reply's
path; a close cancels its request and joins it, bounded). Claimed once in `judgment_work_claims` (lease 900 s, a
guardrail longer than any request); a stored verdict is never asked again; a cancellation stores nothing and releases
the claim. Admission and receipts as every Decider call (`ask_decider`; receipts' owner kind `reveal_judgment`), at the
request's own timeout. The sweep at a vault's open judges displays never judged whose window is still open. A withheld
worked answer showed nothing and is never judged. Below the tag nothing is judged and the sweep finds nothing.

## What reads the verdict, and what each does

All through the one read (`serve_eligibility`): its "reveal verdicts" section turns stored verdicts into rows of the
ledger's stream; `answer_shown` applies those known by its `until` (none: a live read, every verdict); the SQL twin reads
a derived ledger with the verdicts known by the window's `until` (else `bound`) applied, and runs the statement it
always ran while the database holds no `ok` verdict. No reader changed except the three the brief names (AD's serve
inputs; the coldness receipt's hard or soft; the field signal).

| Decision (reader) | `ok` verdict known by the reader's instant | partly revealed only | pending / no answer |
|---|---|---|---|
| Priming at submit (`submit_exposure` via `auto_primed_draft`, `submit_decision`), a "Check once" with standing exposure, probe and quick-check offers | primed when a verdict in the window gave the answer away or the window's fully revealed criteria on the item cover a rubric judged there; the display's own rows no longer sum | the display's rows drop out; nothing primes from it | its rows sum against 0.35, as before |
| Cold check holds (`cold_task_holds`), the scheduler's deferral, "Not right now"'s refusal (`cold_check_due_now`) | a stand-in row at `displayed_at` holds for the cold delay when it gave the answer away or fully revealed a criterion; a verdict that showed nothing holds nothing | holds nothing | any row, as before |
| A delayed check's own item and topic (`topic_exposure`), independence of a production (`production_admissibility`), text-gap provenance, the tutor context's "revealed before", the routine serving exclusions, practice search, RO5, readiness checks, exam protection, serve-time exposure, the Reader follow-ups, the delayed-check pickers, the lesson-weight replay (`shown_before_sql`) | as the two rows above, by the reader's question (any shown, or given) | nothing | as before |
| Coldness receipt, `answer_leakage` (`read_answer_shown` rows) | fails on a stand-in (its event id is the verdict's) | passes for that display | any row |
| Coldness receipt, the tutor question on the cold item | hard when the verdict gave the answer away (`tutor_answer_gave_away_on_cold_item`), else soft | soft | the stored 0.8 flag |
| Field signal's leak flag | `gave_away_answer`, when known before the attempt the question is linked to (no linked attempt: when known) | no leak | the stored 0.8 flag |
| AD's serve inputs (`pre_exposed`) | read through AD's material view, known by the serve | as priming | as before |
| Feedback (`feedback_bundle.helpReveals`) | each verdict on a reply in the attempt's window, per criterion with its quote, `inForceAtSubmit` / `arrivedAfterSubmit` | listed, quoted | a no-answer verdict is listed with its status; a pending display is not listed |

**What decided an attempt.** At the tag, when verdicts were in force on submit's window, the attempt's debug payload
records `reveal_verdict_ids` and `reveal_primed_by` (`verdict`, `count`, or null when not primed); payloads with no
verdict are unchanged. `auto_primed_reveal_total` stays the count's total (0.0 when the verdict alone primed).

**Left reading the count** (stage 0's twelve "left" readers, unchanged): the router card's and the variant's display
counts, `question_events.reveal_state_json`, router outcomes, AD's warmth and receipts through its material view's raw
rows, AD's history card, an attempt's facts, recognition cues, the hint report, the lesson receipt, a repair episode's
spend, the scheduler's lookup by id; and the intervention outcomes (a report-class replay whose window is a rule with
no instant to bound what was known; it would need a per-answer cutoff: ledger RA-S1-1). Each still reads the ledger's rows, so a display
judged "not revealed" still warms its learning object and still counts as a display on the router card.

**Where I took the reading that keeps more answers cold** (the owner: where there is a choice, take it):

1. A display whose verdict found only partial criteria loses its count rows entirely (even when the count had seen the
   whole key verbatim): it neither primes nor holds nor fails a receipt.
2. A criterion judged partly revealed in one display and fully revealed in none never counts toward coverage; coverage
   needs every criterion of a judged rubric fully revealed somewhere in the window.
3. The coldness receipt's tutor question on the cold item is soft when the verdict says it did not give the answer away,
   even when the 0.8 flag is set; the field signal's leak flag likewise.
4. A display whose verdict says nothing was shown holds no cold check, though its count row would have.
5. A judged reply's chip and excerpt `source_review` rows drop with its `tutor_answer` row (the judgment saw them).

Readings that keep fewer answers cold, by the rules rather than by choice: RA-DESIGN-1's count (a stated short key now
writes a row while pending); a paraphrased solution the count missed now primes once judged.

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
    practice_attempts a WHERE a.practice_item_id = q.practice_item_id AND a.created_at > \
    COALESCE(q.answered_at, q.created_at))").fetchone()[0])'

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
judges, a paid call each, about $0.0002 at the listed price); the original's `sha256sum -c` line.

## Ledger

- **RA-DESIGN-1:** the tutor reply fixed here; the Teacher message stays open for stage 2.
- **RA-S0-1:** open, not in this path (fixing it moves a stage 0 pin below the tag); deadline before stage 2.
- **RA-S1-1** (new, open): the intervention outcomes read the count only (above); deadline stage 5.

## Not verified

- No live Decider call (every one in tests is the in-process double): latency, cost, the prompt's quality with the
  learner's prior work, and the agreement numbers are the orchestrator's live run and the owner's blind sample.
- The desktop and phone apps were not run; the sidecar is exercised through its handlers (`ask_tutor_question`,
  `feedback_bundle`, a context's load) in-process.
- The owner-copy procedure ran on a synthetic vault only.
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
- Not run: the arc-close gate, the durability lane, the owner-vault lane (no owner-lane test was edited; four edited
  files hold owner-lane tests beside the chain-tail pins that moved), vitest and cargo (no frontend change).
