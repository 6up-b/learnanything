# Teacher v2 · TE6: generated delayed retention checks

Branch `teacher/te6-generated-delayed-checks`, cut from `a3831d1d48` (head tag mvp-0.77, migration head 276). Algorithm
tag **mvp-0.80** (reserved; record `docs/reviews/algorithm-mvp-0.80.md`), migration **279** (renumbered in review
round 3: 278 is another branch's, landing first).

**Since review round 3 a generated question is sealed, not a parked item, until its serve** (section "Review round 3:
the sealed store" below). The sections before it describe the first design and its fix round; where they say the
question is persisted, parked or refused by a door before its serve, round 3's section replaces them. **Since round 5
a published, unanswered check is held as an exam item is** (one class, `exam_material.held_items`): where round 4's
section names TE6's own door machinery (`delayed_check_doors`, `content_withheld_ids`, `refuse_withheld_check`),
round 5's section replaces it. Round 6 closes the class's remaining readers and records the owner's D4b decision
(the plan keeps a published check's question preview).
Spec: `docs/specs/spec_teacher_v2.md` §7.2-§7.3 and §14's TE6 row. Retention only: the transfer commitment is TE6b,
RO5's own generated questions are RO5's, and the offer's learned `cold_completion_probability` is mvp-0.62's (§14 does
not put it in TE6; TE6 only pools its generated regime apart, below).

## Why

On the owner's arxiv_v2 every one of 24 delayed lesson checks was recorded `missing`: the picker found no unseen vault
item on the LOs lessons land. From mvp-0.80 a lesson's delayed retention check can be a generated question, reserved
from admission to its serve or expiry.

## What a learner sees

- During the lesson nothing changes on screen. When a step lands, its check is committed at once; if it is to be a
  new question, the question starts being written in the background (the plan route only).
- At the close, the lesson's record lists each check with its date. A generated one is "ready" when its question
  exists and passed its screen, or "being written" when it is still on its way (it is screened the moment it lands).
- On or after the date, the question appears in Today as an ordinary **Check once** (cold, the existing banner and
  help rule), answered like any check on your own. It is served once: opened on one device, the other refuses it.
- If it could not be written in time (the plan route was down until the date, the model's answer kept breaking the
  contract) or failed its screen, the record says **missing** with the reason; if what it asks was shown again (an
  answer on its topic, or the topic re-taught in another lesson) before it was asked, it is **exposed** and withdrawn.
  The next lesson's brief shows these states to the teacher in plain words.
- No desktop change was needed: the lesson view already lists committed checks, and Today already serves Check once.

## The flow (code)

| Step | Where | What |
|---|---|---|
| Draw | `teacher/delayed_draw.py` (a leaf) | `source_draw(lesson, node, vault_item_id)`: no vault candidate → generated (propensity 1); else a uniform from `seed_for(lesson, node)` (a persisted-id seed; pinned in tests through `tests/pinned_draws.py`), vault below 0.5 (owner Q2). |
| Landing | `teacher/service.py::_forecast` → `delayed_generated.commit_at_landing` | In the forecast's transaction: the `committed` event with the draw, and for a generated node the job `lesson_delayed:<lesson>:<node>:retention`. The forecast's reference (`checks.cold_reference`) reads the same draw (a generated reference names no item: the LO's own parameters). |
| Writing | `followup_run/lesson_delayed.py::run` (FG1's worker slot) | FG1's author with one reading ("no longer holds what was taught on <LO>") and the LO's taught facets as target; never the transcript, the lesson's checks or examples (the vault's admissible, unreserved prompts are the "don't repeat" list, the lesson's minted items left out). The shared contract step (`ai.structured_contracts.checked_structured_call`) corrects a retryable contract break once, spending the job's second physical run (`spend_generation_attempt`). FG1's `check_output` and `persist_item(source="lesson_delayed", practice_mode="short_answer", attempt_types=("independent_attempt",))` admit it; `admitted` event. Plan route only: no ready client or a metered one → `Parked` (requeued for an hour, never past the date, the run given back: `park_generation_job`); protection unreadable → parked too. |
| Close | `service._close` → `delayed.commit_checks(draw_for=...)` → `delayed_generated.at_close` | Vault-drawn nodes commit their item (`ready`); generated nodes get a dated receipt entry, and an admitted question is screened now (exposure: displayed text + cited passages + recap, the shown vault items' lineage, the lesson's own checks). When a question is still being written, the receipt keeps those screen inputs (`delayed_screen`, built inside `_receipt`, so a receipt rebuilt from the journal is byte-equal), and the job screens against them without reading the lesson's journal (which would make FG1's worker reach the notes' code through the lesson service). |
| Screen | `delayed_generated.screen` | 1 `restates_lesson`: `question_overlap` with everything displayed at the house exposure threshold (`AUTO_PRIME_REVEAL_THRESHOLD`, reused as `shown_vault_items` uses it) or shared lineage; 2 `same_as_lesson_check`: a lesson check's question reproduces it, or a lesson check's solution gives its answer away (`span_leaks_expected`); 3 `answer_shown`: its answer in what the lesson showed (`span_answer_overlap` at the tutor's leak threshold) — the **lexical stand-in** for the Decider's reveal judgment, recorded as `lexical_stand_in:span_answer_overlap`. Pass → `test_me_later` commitment (dated as the vault path), `ready`; fail → withdrawn, `missing` with the gate. |
| Serve | `scheduling/lesson_delayed.py` | `due_items(now)`: ready, on/after the date, unanswered, not exposed. The serving exclusions carry it as `lesson_delayed_due_ids`; the reachable set, the request gate and the frame's active-card constraint let it through only for a request; the sidecar/phone item door asks `serve_refusal` then takes FG1's claim. An exposure found at the door is recorded (`exposed`) and the question withdrawn. |
| Retire | FG1's burn at first serve | Closed for every door afterwards; never a practice item (parked, inactive), never a delayed-check candidate, never reminted. |

States a reader shows (`scheduling.lesson_delayed.state`): `being_written` (committed/admitted), `ready`, `answered`
(the question's first attempt after it became ready), `missing` (event, or still being written after its day), `exposed`.

## The amended rules (all three in this landing)

1. `delayed_checks.candidates`: the comment now says a generated question is never a *vault candidate*; a lesson's
   generated delayed check is its own check's only (its commitment names it). Behaviour unchanged (every generated
   identity is still excluded from the candidates).
2. `teacher/delayed.py`'s "the teacher never authors its own": the module docstring now says that below mvp-0.80 a
   missing item stays missing, and from it the check is drawn vault-or-generated and authored by FG1's operation,
   never by the teacher.
3. FG1 §4.2 (`docs/specs/spec_followup_generate_serve_v1.md`, amended Dec 1, 2026): the `lesson_delayed` origin's
   reservation rule — reserved for its check from admission to serve or expiry, refused by every other door — and
   `followup_serve.identity` (`LESSON_DELAYED_SOURCE`, `door_refusal`/`door_sets` reserve it, `source_of`).

## The doors

A ready question stays **parked** (inactive state, pending-review family link, so state sync never activates it) and
in `door_sets`' **reserved** set; the only door that opens it is its own Check once on or after its date. How each
door refuses it, and the test:

| Door (FG1 §4.2 table / G6 record) | Mechanism | Test (`tests/test_teacher_te6_delayed_doors.py` unless named) |
|---|---|---|
| Item door, desktop and phone (`learnloop_sidecar.serving.refuse_generated_probe_door`) | `serve_refusal` (reserved before the date; closed when missing/exposed), then FG1's claim keyed to the device | `test_before_its_date_every_door_refuses_it`, `test_on_its_date_only_its_own_check_opens_it_and_the_first_serve_burns_it` (other device refused) |
| Today's queue and plan pool (`serving_exclusions.routine_serving_exclusions`, `admission_reason`, `scheduler._reachable_items`, frame `active_status`) | reserved + inactive for everything; the due set passes only for a request | same two tests (`read_due_queue` before and on the date; `requested=False` refused on the date) |
| Check once's own gate (`CheckGate` / `check_candidate_refusal`) | the same request gate | on-date test (the item reaches the queue only through its check) |
| Delayed-check candidates (`delayed_checks.candidates`) | every generated identity excluded | before-date test |
| find_practice and dossiers (`practice_index.admission`) | `inactive_state` before, on and after the date | `test_the_practice_index_remint_and_the_lesson_never_show_it` |
| The lesson view, the teacher's prompts and brief | never in the transcript or brief; the brief shows only the state words | same test; `test_teacher_te6_delayed_generated.py::test_the_question_never_reaches_a_brief_and_the_key_never_leaves` |
| Teacher text after the question exists | the teacher's key guard refuses a turn stating its key | `test_teacher_te6_delayed_generated.py::test_teaching_after_the_question_exists_may_not_give_its_answer_away` |
| Probe episodes, AD's new material, exam pools | `door_sets` reserved / `generated_probe_ids` | `door_sets` asserted (generated test); exam pools by `generated_probe_ids` (after-answer test) |
| Remint | refuses a generated identity | `test_after_its_answer_it_is_closed_everywhere_and_stays_closed_after_sync_and_rebuild` |
| Rebuild replay, state sync | the burn closes it; parked stays parked | same test |
| Exposure since ready | reveal ledger's topic-wide check, or a lesson check on its LO since | `test_an_exposure_since_it_was_ready_withdraws_it_unserved` |

**Not proven by a test of its own** (judged by mechanism, listed for the reviewer): the MCP views (read-only, no
question text), cold-retry follow-up tasks (FG1 identity overrides), AD's slot pool (fed by the plan's admitted pool),
and the protection-surface matrix's other columns (`tests/test_protection_surface_matrix.py` pins exam/held-out
protection per fixture; no row was added for a generated question). Not exercised end to end: the desktop's submit
handler for a Check once on an inactive item (the attempts path takes it: `apply_attempt` in the after-answer test).

## Model calls, budget, protection

One structured call per generated check (two when the contract step corrects), FG1's envelope: every call recorded as
`followup_generation` under the job, the plan route only (a metered client is sent nothing), so the lesson's metered
cap is never touched. No live model call anywhere in the tests (`DelayedAuthor`, `TeacherFake`). The author's
context is FG1's: no reserved or held-out question, the LO summary dropped when it quotes one; `persist_item`'s
reserved-match check refuses a question echoing one. Realistic doubles: an empty question and key (corrected once),
a blank criterion id twice (missing, `not_admitted:criteria_contract_invalid`), the lesson's own worked example
(`restates_lesson`), an answer the lesson stated (`answer_shown`).

## The evidence

- δ_gen in `learner/lesson_weight.py` (algorithm record). Live and rebuild run the same replay; a second replay gives
  the same rows (`test_a_generated_answer_moves_the_difficulty_offset_the_way_it_points`).
- `check_delivery`: generated checks pooled in `GENERATED_REGIME`; the offer still prices the vault regime alone.
- AD: a generated check's answer is an ordinary cold `independent_attempt` (no change to AD).

## Both sides of the tag

Below mvp-0.80: no draw, no ledger row, no job, the receipt entry without `source`/`draw`/`state`, no offset row
(algorithm record lists the tests). At it: everything above.

## The upgrade walk

`learnloop upgrade` from mvp-0.77: migrations first (278 widens two CHECKs by rebuild, rows kept, and adds the empty
ledger), then `Link(mvp-0.80, idempotent_projection)` (the writer fence moves in the activation's transaction). Nothing
stored is reinterpreted; lessons landing after it draw. `tests/test_upgrades.py` runs the row. When mvp-0.78/0.79 land,
their rows go above this one in the three marked places, and migration 278 is re-applied on top of 277's head fixture.

## Owner-copy procedure (counts only)

Not run here (no owner copy was opened; no owner-lane test was edited). On a backup-API copy under
`fixtures-local/` (`learnloop.db.copies.copy_tree_with_databases`), upgraded to mvp-0.80 through the wrapper, print
counts only:

```
SELECT event, source, COUNT(*) FROM lesson_delayed_checks GROUP BY event, source;      -- expect 0 rows at upgrade
SELECT kind, state, COUNT(*) FROM followup_generation_jobs GROUP BY kind, state;
SELECT family, updates FROM lesson_weight_state;                                         -- no source_offset row
```

and a rebuild's diff of `lesson_weight_state` against the pre-upgrade copy (expected: none).

## Judgment calls (for the owner)

1. **Reveal judgment:** the Decider's shared reveal judgment is not built; its lexical stand-in decides gate 3, as §14
   allows, recorded on every screen receipt. When the reveal-adjudication step lands, gate 3 calls it.
2. **The comparator audit** (gate 2) is lexical, not FG1's structural manipulation diff: that diff checks a variant
   changes only declared axes against one source item, which says nothing about restating a lesson check. Gate 2
   refuses a question a lesson check reproduces or whose answer a lesson check's solution gives away.
3. **A failed screen is terminal** (`missing`, the question withdrawn), not regenerated within the attempt bound.
4. **A vault draw whose item was gone by the close is generated**, with `fallback: vault_item_gone` and the draw's
   propensity kept; δ_gen reads the realized source.
5. **Exposure after ready** = an answer shown on the item or its LO (the reveal ledger), or a lesson check on its LO
   since (re-taught). No other re-teaching signal exists today.
6. **δ_gen's likelihood** uses mastery's recorded application (prior state and item parameters as applied), not a
   joint fit with η: identified by the randomized draws, one-dimensional, and live = rebuild. It applies only to
   `lesson_delayed` questions; FG1's other generated probes keep their reading.
7. **Not priced by the offer yet:** the generated regime's delivery counts are recorded, but the lesson offer still
   reads the vault regime (an LO with no vault item still prices its check at the availability seed, 0). Pricing a
   generated check is a router change (owner's call; mvp-0.62's estimator was specified for it, §7.4).
8. **Parked, not activated:** the question stays inactive and the check path alone lets it through, so every door
   that relies on inactivity keeps refusing it; activating it would have needed new exclusions in the mode-keyed doors.
9. **The receipt keeps a still-written check's screen inputs** (`delayed_screen`: the lesson's displayed text, cited
   passages and recap, its check items and shown vault items). They were all shown, and the journal already holds
   them; the copy keeps the worker off the lesson service.
10. **Draw seed pinned in tests** (`tests/pinned_draws.py` gains `delayed_source`), so tests at the head do not flake
   on the coin; `tests/test_teacher_te1_lesson.py`'s whole-lesson test and `tests/test_teacher_te1_review_fixes.py`'s F5
   test pin the vault arm (their subject is the vault picker's reference).

## Open

- `tests/test_migrations.py::test_the_migration_files_are_contiguous_from_the_oldest_to_the_head` fails on this
  branch alone (277 absent); it passes once 277 lands. Not loosened.
- The brief's per-node `delayed_check` words still say whether a *vault* question exists (UNSEEN_NONE where TE6 will
  generate one); the teacher may under-promise a check. A brief version change, left for the owner.
- TE8a (partial receipts): a generated check of a lesson never closed has no date and keeps being written.

## Records and ledger

No bug found in existing code (no ledger row). Mechanical edits by script, each re-run under the tests: the chain-tail
and latest-tag pins in 44 test files (index −1, `"mvp-0.80"` appended), `TE6_ADDED_OBJECTS` subtracted in 13 earlier
migrations' "nothing else" diffs, the split of the first `delayed_generated` draft into three modules, and qualified
names in the job module. Golden regenerated with its writer by the tag alone: `tests/goldens/placement_stored_misses.json` (the report carries
the vault's tag). Assertions changed: `test_teacher_te2_migration.py::test_the_head_fixture_holds_248_in_rollback_mode`
expects 278's widened CHECK text (`'lesson', 'lesson_delayed'`); every other edited assertion only moved by the tag
or the new objects.

## The merge with origin/main (`a7810f08a6`: mvp-0.79, migration 277), 2026-12-02

- **The tag** follows mvp-0.79 in its three places (`SUCCESSOR_CHAIN`, `UPGRADES`, `tests/test_upgrades.py`'s
  `EXPECTED_ACTIVATIONS`, whose mvp-0.80 row is kept). The "below the tag" tests now run at mvp-0.79
  (`REVISED_PROBE_READING_ALGORITHM_VERSION`), the immediate predecessor.
- **Chain-pin tests:** main's side taken, then shifted for mvp-0.80 by a script (each `SUCCESSOR_CHAIN[-n…]` the
  branch had shifted moves one further; a latest-tag literal `"mvp-0.79"` becomes `"mvp-0.80"`; a version set or tail
  tuple ending at mvp-0.79 gains `"mvp-0.80"`; `TE6_ADDED_OBJECTS` joins main's `WB3_ADDED_OBJECTS` in the 13 earlier
  migrations' "nothing else" diffs, `TE6_ALTERED_TABLES` in `test_ad23_migration.py`). By hand:
  `test_probe_router_fixes_mvp077.py` and main's `test_probe_held_release.py` (the mvp-0.79 tag is no longer last),
  `test_teacher_te1_successor.py`'s tail tuple. Each still pins the same tags.
- **Migration 278** re-applied on origin/main's tracked 277 file (README section; the branch's 276-based binary
  discarded); `test_migrations.py`'s contiguity test passes now.
- **Goldens and pins that carry the tag**, regenerated with their writers: the same nine identity pins as before
  (`--write`), `placement_stored_misses.json` (`LEARNLOOP_WRITE_GOLDEN=1`), `tests/fixtures/diagnosis_journey_golden.json`
  (`DIAGNOSIS_JOURNEY_WRITE_GOLDEN=1`; the first TE6 commit left it at mvp-0.77: it is a `slow` test and was not in the
  targeted run), and by hand the `upgrade --to` default in `tests/cli_surface.json` and the `algorithm_version` line of
  `tests/goldens/effective_defaults.toml` (TE6-2: the snapshot's writer depends on the extras installed).

## Review fix round (2026-12-02)

The Codex Astra review (1 blocker, 10 majors) was read whole and each finding checked against the code: all eleven
hold and are fixed by class, each with a fail-first test (run failing before its fix), a ledger row (TE6-R1..R11) and
the fix. No migration was needed; what changes stored meaning stays inside mvp-0.80 (not landed): the screen's receipt
(`lesson_delayed_screen_v2`: `independence`, the `uncertain` verdict), the close entry's `realized`, the `exposed` event
written at an answer (`detail.at = "answer"`) or by the worker (`"worker"`).

| # | Finding | Class fix | Fail-first test |
|---|---|---|---|
| 1 | Read doors show a reserved/withdrawn check (blocker) | `followup_serve.delayed_access`: one decision (reserved, served and unanswered, answered, withdrawn), asked by the item door (`serving._delayed_check_refusal`), the inspector (detail through the sessionless door; suggestions skip the reserved and withheld), `learner_protection.withheld_items` (reason `reserved`: every model context, an author's existing prompts and `reserved_questions`, so an author's echo is refused); matrix rows `6.delayed-{reserved,served,answered,withdrawn}` | `test_teacher_te6_content_access.py` (7 failed first); matrix RF was `S` for the three unanswered rows before the reason became `reserved` |
| 2 | Answered check re-opens on the same device | the door reads the decision: an attempt closes it on every device | `test_an_answered_check_is_feedback_on_every_read_and_never_practice_again` |
| 3 | Close during authoring strands the question | admission + close read in one transaction (`followup_run.lesson_delayed._closed_entry`); a retry screens an admitted question without an author call | `test_teacher_te6_job_handoffs.py` (2) |
| 4 | Exposure gaps admit non-cold evidence | one rule, `attempts.delayed_check_exposure.topic_exposure`, from the commitment (other lessons' checks; the committing lesson's display is the screen's), read by the doors (`lesson_delayed.exposure_since`) and asked in `apply_attempt`'s transaction (`for_live_answer`): an exposed answer is recorded `primed`, `exposed` on the ledger with the attempt. It lives in the attempts package because scheduling imports attempts (the reverse edge was a new cycle); `attempts.py`'s line golden rises by 8 with its reason | `test_teacher_te6_coldness.py` (2) |
| 5 | Screen passes short keys and paraphrased examples | `uncertain` verdict (`screen_uncertain`): a key `tutor_qa.span_answer_measurable` says the stand-in cannot measure, or a bracketed numeric object the lesson displayed | `test_teacher_te6_screen.py` (3 failed first; a fresh question still passes) |
| 6 | Fallback propensity | draw immutable; `realized` on the entry; reader shows `assigned` and realized | `test_a_vault_draw_whose_item_is_gone_...` |
| 7 | Physical calls unbounded | each send under `single_request()` | `test_every_physical_request_...` (2 requests, 1 debited, before) |
| 8 | Upgrade changes landed nodes' allocation | `_draw_for` returns None for a node whose landing forecast has no commitment; `commit_checks`/`at_close` keep the predecessor's | `test_a_node_landed_before_the_upgrade_...` |
| 9 | Lifecycle not shown consistently; exposed stays pending | `lesson_delayed.lifecycle`/`current_state` (view, delivery); the worker's `record_exposures` | `test_teacher_te6_lifecycle.py` (2) |
| 10 | Second switch (`phone_probes`) | delayed branch independent of it; phone doors take the session pin | `test_the_phone_serves_a_due_check_without_the_probe_switch` |
| 11 | Evidence test compares replay with replay | live persisted rows vs a full rebuild, a vault item's check as control; TE6's ledgers untouched by the replay | `test_the_live_rows_are_what_a_rebuild_writes_...`; its first run surfaced TE6-R11b (pre-existing, both arms) |

**Judgment calls for the owner.**

1. **`uncertain` is terminal** (the check missing, the question withdrawn), not served as practice with a non-cold
   label: the stricter reading of "not usable as a cold measurement". Its two tests are not tuned numbers: the stand-in's
   own domain (a one-token key it cannot measure) and a shared bracketed numeric object. A conceptual paraphrase with
   no shared object still passes on word pairs; only the Decider's reveal judgment closes that.
2. **The withholding reason is `reserved for an assessment`**, not `a check waiting in the app`: the author-echo
   refusal (`reserved_questions`) reads only the exam and reserved reasons.
3. **The matrix's delayed rows pin today's answers** for the item columns: AD (`S`, as for a cold task: AD's
   protection set is exam and held-out; its slot pool reads the routine exclusions, `RT = W`), PK/SS/SE/CO/KY/DV/PF/EX/EH
   (`S`: each asks another question than this reservation; the item door and the inspector refuse it). An answered
   check reads `S` on LP/AP/LC/RF (feedback allowed).
4. **While the committing lesson is open, its own displays are the screen's**: reveals with basis `lesson:<id>` (the
   teacher's display accounting) and its own checks are left out of the exposure window; any other reveal on the item
   or the LO counts at the house exposure threshold (`AUTO_PRIME_REVEAL_THRESHOLD`, the auto-prime rule's, not a new
   number), and from the close on the reveal ledger's admissibility reads the rest
   (`test_the_committing_lessons_own_display_is_the_screens_not_an_exposure`: failed first against the window opened
   at the commitment with no such exception, which exposed every lesson whose teaching overlapped a vault key).
5. **The worker records exposures** on every pass (an authorized writer of this lifecycle); the plan and queue reads
   stay read-only.

**Not verified here:** the desktop's submit handler end to end (the attempts path is), MCP's `today` (no question
text; `learning_context` reads the shared withholding, matrix LC), a live plan transport (a double of its retry policy).

## Review round 3: the sealed store (2026-12-02)

The Codex Astra verify review (`d3e2ed78de`, "do not land") was read whole. Its blocker: tutor Q&A loads an arbitrary
delayed item and sends its question, key and rubric, and adaptive difficulty's background feature audit sends a
reserved item's content (its protection set omits delayed reservations); and the protection matrix's `S` cells for the
delayed rows are not proof (each asks a narrower question; they pass with the reservation removed). Adding a check at
each door had failed twice, so the orchestrator decided a redesign of that class; the rest got a normal fix.

### The design

- **Sealed, not persisted.** The author job (`followup_run.lesson_delayed`) runs FG1's checks without writing
  (`admission.gated_item`: reserved questions, the instance gate, never-before-seen, no repeat of a sealed check) and
  seals the question in `lesson_delayed_sealed` (migration 279, RAW_LEDGER, append-only, writer-fenced) in the
  transaction of its `admitted` event and the read of the lesson's close. A separate table, not the receipt: the
  receipt ledger is append-only per event and read by the lesson view, the brief and delivery; the content needs a
  store with exactly three readers and one row per check. Columns: the item id (fixed here), the check's key,
  the LO, the surface family, the identity revision, `digests_json` (hashes only) and `sealed_json` (the practice
  item's payload and its family link).
- **Three readers, by construction and by census.** `db.stores.lesson_delayed_sealed.sealed_content` is called by
  `teacher.delayed_generated._screen_and_commit` (the screen) and `scheduling.lesson_delayed_serve.publish_due` (the
  serve step); `insert` by `followup_run.lesson_delayed._seal` (the author). Everything else may call only `index`,
  `reserved_digests`, `any_sealed` and `present` (ids, the LO, the surface family, hashes). The census
  (`tests/test_lesson_delayed_sealed_census.py`) parses every module under `src/` and fails on a fourth call site (by
  module alias, imported name or `getattr`), and on SQL naming the table or the content column outside the store; its
  own self-test shows it finds a planted reader. AD's guard does not classify the table, so no AD operation may read it.
- **Materialised at serve.** On or after its date, the first serving build of Today (`scheduler._due_queue` with
  `serving=True`: the plan's build, the session queue, the TUI) publishes it before its reads: FG1's identity
  (`lesson_delayed`) and the parking family link in the transaction that records the ledger's new `served` event (the
  event first, so a racing build publishes nothing twice), then the item's file and its inactive state row with the
  content hash state sync stamps (`followup_serve.publish`, the order the mint always used: a crash leaves an
  identity with no file, which the next build repairs from the seal, never a file with no identity, which sync would
  activate). From then the existing rules for a served, unanswered cold item apply, and `followup_serve.delayed_access`
  still governs published-unopened (`reserved`), opened (`served_unanswered`), answered and withdrawn. A read build
  never publishes (it lists no sealed check). A check exposed since its commitment is recorded `exposed` at the serve
  and never published; a missing, uncertain or failed-screen check is never published, and its seal is read only by
  the screen that failed it (nothing returns its text; `index` is the inspection path).
- **Identity.** The item id is fixed when sealed: the `admitted`, `ready`, `served` and `exposed` events, the Check
  once commitment's target, the attempt and replay all name it, before and after it exists as a file. The landing's
  draw and forecast name no item for a generated check, as before.
- **Rebuild.** The seal is a raw input (a rebuild cannot recreate a model's question); a rebuild before the date
  writes no file, identity or state row (the walk's storage scan and
  `test_a_rebuild_neither_publishes_a_sealed_check_early_nor_loses_a_served_one`), and after the serve a rebuild and
  a sync reproduce the parked item's state row exactly. The rebuild writes nothing into the seal or the ledger
  (the evidence test's raw-row comparison now includes the seal).
- **Duplicates without text.** An author is refused an echo of a sealed question through the one shared apparatus:
  `practice_leakage.reserved_questions` carries `SealedDigests` (hashes of each waiting check's word shingles,
  distinctive numbers and whole stem, less what an ordinary item already shows), and `reserved_findings` hashes the
  candidate's own shingles, numbers and stem-length windows (findings name the candidate's words). The instance
  gate's repeat rule also refuses a sealed check's id, surface family or prompt hash (`admission._sealed_repeats`).
  Both read hashes, never the sealed text; the delayed author's own "existing prompts" never held it.
- **Receipts and export.** The author's model calls keep no prompt or answer text on their receipts
  (`ai.execution.withhold_receipt_text`; hashes, usage, status and budget kept). The dataset export leaves the table
  out of its rendered inventory (`CAPTURE_EXCLUDED_TABLES`); the export's snapshot and every backup carry it, as they
  carry the database.
- **FG1 §4.2** (the `lesson_delayed` origin) is amended to this lifecycle; the writer fence covers the seal's insert.
  No upgrade path from the old storage: the tag never landed.

### Why each door is safe by construction

Before its serve there is no item: no file in the vault, no `practice_item_state` row, no identity or family link, no
search, embedding or receipt row holding its words. Every reader that lists, searches, embeds, renders, exports or
prompts with items reads the vault's files or its tables, and neither holds the question; the only table that does
has three named readers. So the review's doors need no rule of their own: tutor Q&A (it loads `vault.practice_items`),
AD's feature audit and slot pool (vault items and the plan's pool), the inspector, `find_practice` and search, the
facet dossiers (what is embedded), the dataset export, the learning context, MCP's tools, the phone host and the
teacher's prompts have nothing to send. `tests/test_teacher_te6_sealed_walk.py` checks it end to end with a sentinel
in the stem, key and rubric: the sentinel is in no vault file and no table but the seal, and in nothing those readers
return or send to a model (each reader asserted to have answered, so a raising one proves nothing); once served and
answered, the inspector shows the key, so the walk is not blind. Its first run found two real copies the door design
had: the author's receipts and the export's JSONL of RAW_LEDGER tables (TE6-V2, TE6-V3), both fixed.

**The matrix's delayed rows.** `6.delayed-reserved` (ready, sealed) and `6.delayed-withdrawn` (failed its screen,
sealed for good) are now `-` in every column: there is no item for an item surface to ask about, and their safety is
the census and the walk, not a cell. A new row `6.delayed-published` (published by its serve, not opened) answers as
`6.delayed-served` does; `served` and `answered` keep their cells: from the serve on, the existing rules for a served
cold item apply (PK/SS/SE/CO/DV/PF/EX/EH ask their own questions, as for `6.cold-task`; KY is the serializer every
served item has; the item door and `delayed_access` keep the question closed until the answer).

### The remaining findings

| Finding | Verdict | Fix | Fail-first |
|---|---|---|---|
| R1 (blocker) | holds | the sealed store above (TE6-V1, V2, V3) | the walk failed on receipts and export before their fixes |
| R3 (retry screens again) | holds | `screen_and_commit` re-reads under the write lock and never screens a screened check; the receipt keeps the screen inputs for every generated check | 2 tests failed first |
| R4/N1 (own self-grade) | holds | the answer's retry key and trace exempt exactly its own disclosure; a reader with no answer leaves a disclosure on the check's own item to the answer's transaction (no worker withdrawal) | 2 tests failed first |
| N2 (per-row threshold) | holds | sum over the whole window against the house threshold, the committing lesson's own displays excluded | failed first; a one-small-reveal control |
| R5 (paraphrase) | holds, stopped | verified (`2t` is measurable, shares no bracketed object, overlaps nothing): the stand-in cannot decide paraphrase; no tuned number added, `uncertain` stays strict, every missing or uncertain check is visible (N3); ledger TE6-R5b | — |
| R8 (inline answer after upgrade) | holds | the answer's reference reads the landing's committed draw, none below the tag | failed first |
| N3 (UI promise) | holds | DTO with state, reason, nullable date; `LessonView` words every state in plain language | vitest (imports the new renderer) + a pytest on the view |
| N4 (unbounded answer read) | holds | `answer_after(until=…, known=…)`, the reading's instant and the ledger's availability rule | failed first (failure turned pending) |
| R11b | narrowed | raw/receipt rows explained (ledger TE6-R11b): `mastery_seed_inputs` is a harness artefact, `derived_state_rebuilds` the receipt, the activity catalogue a real pre-existing backfill; DERIVED rewrites not investigated | — |

### Judgment calls (for the owner)

1. **The serve is the first serving build of Today on or after the date**, not the item door's first open: Today is
   built from vault items, so a check must exist as one to be listed. The window from that build to the answer is a
   published, parked item under the existing served-cold rules (the item door's own-check rule, `delayed_access`,
   the burn at first open); a sessionless serving build (the TUI) publishes too. A read build never does.
2. **The `served` ledger event** marks the publish; FG1's `served` burn still marks the first open on a device.
3. **Duplicates by hashes**: exact stem containment, word shingles and distinctive numbers, the reserved apparatus's
   own rules over hashes (no new number). A paraphrase of a sealed question is not caught, as it was not before.
4. **The author's receipts keep no text** (a crash after the answer cannot be recovered from the receipt; the job's
   next run writes it again, on the plan route).
5. **A disclosure on the check's own item with no answer to judge it** is left to the answer: the worker and the
   doors never withdraw a check over its own pending self-grade.

### Not verified here

The desktop's submit handler end to end for a published check (the attempts path is tested); a live plan transport;
the phone host as a running process (its methods are the sidecar registry's, walked in-process with a phone origin).
The `test_migrations.py` contiguity test fails on this branch alone (278 absent) until 278 lands; the head fixture
must then be rebuilt once more on main's 278 file, with 279 re-applied.

## Review round 4: the published check (2026-12-03)

The Codex Astra verify review of round 3 (`88b7636f76`, "do not land", D1-D10) was read whole. The orchestrator's
rulings: the proportionate protection bar applies (block only on realistic learner-visible harm or wrong evidence);
D1, D2 and D7 are recorded, not fixed; D3-D6 and D8-D10 are fixed, each with a test that failed before its fix (the
log is kept beside the branch's scratch notes; each row below names its test). Ledger rows TE6-D1 to TE6-D10, and
TE6-D4b (open).

### Accepted under the proportionate bar (owner's calls)

- **D1, the Library's raw SQLite browser** (`sqlite_table`, `sqlite_exec`) reads the seal's content before the date.
  A learner who opens the raw database browser goes out of their way to spoil their own check, as every ordinary
  item's key is a readable vault file. The browser lists every table from `sqlite_master` (it is not a curated list),
  so leaving the seal out would need new machinery; nothing changed.
- **D2, the export's `snapshot.sqlite`** carries the seal as every backup carries the database (unpacking a snapshot
  is the same choice). The export's rendered files carry nothing; the walk scans them in all three states.
- **D7, the seal's open digests** are unsalted hashes, so a low-entropy key can be enumerated (brute-forcing a hash).

### D4: one decision at the doors of a published check (the blocker)

From its serve to its answer a check is an ordinary item file, so any door that loads an item by id can load it.
`followup_serve.delayed_access` (reserved, served-unanswered, withdrawn: content withheld; answered: shown) is asked
at three places, no door keeping a rule of its own:

- **Tutor Q&A** (`tutor_qa.refuse_withheld_check`): `ask_question` refuses a practice or feedback item, and a bound
  Reader ask's item, before anything is written or sent; `_build_context` asks again for every context it assembles
  (the opening, and any later builder).
- **AD's predicate** (`adaptive_difficulty.protection.protection`) adds `content_withheld_ids`, so the feature audit,
  the forecasters, serve inputs and history cards never read a withheld check. Its inputs are classified PREDICATE in
  AD's guard (`generated_probe_items`, `generated_probe_burns`, `lesson_delayed_checks`; their columns in
  `column_classes`), so the read is allowed inside an AD operation's predicate scope only. The matrix row's `AD=S`
  had asked the exam predicate alone; `6.delayed-published` and `6.delayed-served` are now `W` there.
- **Every sidecar method that takes an item id** (`practice_item_id`, `item_id`) is wrapped at registration
  (`registry.method`) to run `delayed_check_doors.refuse_withheld_delayed_check` before its handler: refused
  (`generated_probe_reserved`, or `generated_probe_closed` once withdrawn) unless it is reviewed open
  (`delayed_check_doors.DELAYED_CHECK_OPEN_METHODS`, each with why: the item door itself, the answer and its draft and
  self-grade record, scheduling steps, the learner's own threads and step sessions), or, once the check is opened,
  the learner's own step work beside it (`workbench.open`, `workbench.bind`; their Ask is tutor Q&A, which refuses).
  Every host dispatches through the registry (the desktop's loop and the phone host's workers), and a method added
  later starts refused. The census: `test_every_method_that_takes_an_item_is_refused_a_withheld_check_unless_reviewed`
  pins both open sets, checks every such method carries the wrap, and names the model doors among the refused.

Tests: `tests/test_teacher_te6_published_doors.py` (tutor, AD with a control that reaches its model, four RPCs
through the dispatcher, the census, and the answered state that shows it again) in the published and opened states.

**A door the decision does not cover (stopped, TE6-D4b).** The three-state walk found the daily plan's item rows
(`daily_plan.view._item_row`'s `prompt_preview`, desktop and phone; the TUI's Today builds the same) showing a
published, unopened check's question (not its key or rubric). It is a list reader, not an id door, so covering it is
one more per-reader condition: left for the orchestrator, recorded as a strict xfail.

### The other fixes

| Finding | Fix | Fail-first |
|---|---|---|
| D3 (labels leave the seal) | the job renames the authored criteria `c1`, `c2`... and the surface family after the job's hash before admission (`followup_run.lesson_delayed._server_named`); the `admitted` event keeps the count | `test_teacher_te6_opaque_metadata.py`: an author's `eigenvalue_is_four` was in `lesson_delayed_checks` and its family in the seal's index |
| D5 (own key lapses) | any reveal on the check's own item since the commitment exposes it, with no routine coverage lapse; only the exact frozen submission's own disclosure is exempt; a recorded `exposed` is terminal in the answer's transaction (`attempts.delayed_check_exposure`) | two tests in `test_teacher_te6_retry_and_exposure.py` (an edit sent two days on; a worker's recorded exposure then a lapsed display): both persisted the answer cold |
| D6 (publication races) | the claim reloads lifecycle, withdrawal and exposure in its transaction; the file step reloads them and writes holding the lock, from the snapshot it checked (`write_parked_file(from_snapshot=True)`) | three tests in `test_teacher_te6_publication.py`, the worker's exposure injected before the step's first or second transaction: published over it, or repaired a lost file after it |
| D8 (a removed LO breaks Today) | checked before the claim (`lesson_delayed_serve.unpublishable`); recorded `missing` with `content_gone` (withdrawn if already served), worded in the lesson view; one check's failure is logged by id and kind and never stops the build | two tests in `test_teacher_te6_publication.py`: the build raised `Unknown Learning Object`, and an injected failure aborted Today |
| D9 (tracebacks quote the draft) | the job raises `AuthorFailed(kind)` outside the handler (no chained error); the worker records the kind | `test_teacher_te6_author_failures.py`, log capture at DEBUG over every logger: the validator's error quoted the draft |
| D10 (the walk overstated) | `test_teacher_te6_delayed_check_walk.py` replaces the sealed walk: three states; each case per origin through the dispatcher, told answered, refused or reached-the-model; pinned must-answer cases; a control on each model path (AD's recording model is on the plan transport: the old walk's unpriced one was never sent anything, so its AD case was blind); MCP errors are not answers; the opened check shows its question on the desktop only | run against the source before D4: the tutor's and AD's prompts, and an assessment contract snapshot the tutor's question wrote, in the export |

**Also**: the retry test patches no private name (it hands the public `screen_and_commit` the check read before the
close); the round-3 test file is `test_teacher_te6_retry_and_exposure.py`; three comments no longer say a node
"landed"; the structure golden is main's again (2351, 184, 467), its reason lines removed. The census names the serve
step's reader `lesson_delayed_serve._publish` (it moved out of `publish_due`).

### Judgment calls (for the owner)

1. **D5's scope**: no lapse for reveals on the check's own item. A sibling's key shown on the LO keeps the house
   rule's coverage (about a day): removing it LO-wide would expose most checks of a learner who practises the topic
   in the wait. Say if the ruling meant LO-wide.
2. **The open methods**: workbench steps on an opened check are allowed (the Check once screen opens them; refusing
   would break Work in Steps on a check), as are the plan pick, skip and deferral (the plan serves through the door).
   Hints, the explanation, the printed copy, teach-back, figures, rung variants and the tutor are refused on a
   check until it is answered.
3. **`content_gone`** is one reason for a missing LO, subject or invalid item (the detail names which).

### Not verified here

A live plan transport; the desktop app; the phone host as a running process (walked in-process through the
dispatcher with a phone origin); concurrency between processes (the races are injected before each transaction in
one process). TE6-D4b is open.

## Round 5: delayed checks as exam items (2026-12-03)

Owner's decision (Dec 3): "Treat delayed checks as exam items, so all help is refused; revise the design screens
accordingly to be flexible across both usages." Four rounds had each found another door through which a check's key
or rubric reached the learner or a model, because TE6 guarded doors with its own predicate. The design is
`docs/reviews/teacher-te6-exam-class-design.md` (written before the code); this section records what was built.

### How membership works

- **One fact.** `exam_material.held_items(repository)` / `held_item(repository, id)`: an unreleased exam-pool row
  (`exam`) or a lesson's delayed check from its serve to its answer, for good once withdrawn unanswered (`check`). The exam
  pool through the repository's reservation reader, the checks through one SQL reading (`db.stores.assessment_hold`),
  raw rows only; `followup_serve.delayed_access` reads the check's
  lifecycle state from the same store for the item door. Nothing is stored to start or end membership: the
  attempt's row, written in `apply_attempt`'s transaction, ends it; the pool's release ends an exam item's. No exam
  stratum, sitting, score or stored exam attempt changes (a check is never an `exam_pool_items` row), so the design's
  stop condition did not apply.
- **The existing exam readers read it**: learner protection (a held check is withheld as exam material, so the
  authors' reserved questions refuse an echo of it), AD's predicate, the cold administration and its retrieval note
  (`instructional.policy.cold_administration_open`, `cold_notes`), figure prebuilds, compare methods, facet dossiers,
  the inspector's suggestions. Exam semantics (strata, reservations, ownership, the pick and the session serve) keep
  reading `reserved_exam_pool_item_ids()`.

### What was removed

`delayed_access.content_withheld_ids` and `may_show`; AD's extra line; learner protection's delayed block; the
inspector's own hidden set; the tutor's `DelayedCheckWithheld`/`refuse_withheld_check` (now the class's
`HeldForAssessment`/`refuse_held_item`). `learnloop_sidecar/delayed_check_doors.py` became the class's sidecar door,
`assessment_doors.py`: the same default-closed wrap at registration, asked of an exam item and a check alike, with one
reviewed list of administration methods (`submit_exam_answer` joined it; `record_self_grade_disclosure` and
`practice.record_hint_reveal` left it, since a held item is never self-graded and has no hint to reveal).

### Gaps of the class, closed in it (both kinds)

| Gap | Before | Now |
|---|---|---|
| Help by id on an exam item (hints, explanation, printed copy, figures, teach-back, rung variants, tutor) | an exam item was protected only by never being served outside its sitting | refused by the sidecar's door (`assessment_held`) |
| Tutor Q&A | an exam item went out "cold", stem, key and rubric included | refused before anything is written or sent |
| Approach map on open (round 4's finding) | built in the background on the check's sessioned serve | `map_builder` refuses a held item (and asks again under its claim) |
| Check my work, hint, bridge, example in steps (round 4's finding) | the job named the item through its session, past the id door | `workbench_help` refuses on every help job and at delivery; `workbench.check.run_check` and `hints.service.request_hint` refuse in the core |
| Item detail | key, rubric and hints in every served item's DTO | none for a held item (`assessmentHold` says why) |
| Self-grade | the key shown before the answer was recorded | refused; grader down: `grading_unavailable_held`, the answer kept in its draft |
| D4b (plan preview) | the question (no key) in the plan's rows | unchanged: an exam item is never in the plan, so the class has no rule to inherit; recorded as it is (strict xfail) |

The census, `tests/test_assessment_hold_census.py`: (1) every module under `src/` that reads an item's key or rubric
and renders or sends a model prompt is classified (asks the class itself, is reached only through a named function
that does, or is reviewed as never seeing a held item), with a self-test on planted modules; (2) every sidecar method
that takes an item id dispatches through the door, and exactly the reviewed administration methods are open, for an
exam item, a published check and an opened one.

### Screens

One component for both usages: `HeldNotice` (desktop `components/HeldNotice.tsx`, words in `copy/heldNotice.ts`, the
server's refusal text word for word, pinned by a test that reads `exam_material.py`). "This is a check: no hints,
tutor or worked help. Help comes back once you answer." / "This is an exam: ... once you finish it." The practice
screen shows it in place of the Check once banner and offers no Hint, Ask, book page or help ladder for a held item;
the exam screen's "no hints · no tutor" line is the same component; the phone shows the same words and no Hint.
Work in Steps stays open on an opened check (its help is refused by the server).

### The matrix

The delayed rows equal `6.exam-reserved` where the hold decides: LP, AP, AD, LC, RF (already), CO (S -> W), AS
(newly asked: R), KY (W; its adapter now reads the key and rubric themselves, not their field names). They differ
where each kind has its own administration (PK, SS: an exam item is refused by the pick and the session serve; FD: a
check opens only as its own Check once) and on the span columns a generated check has no answer for. The exam row
gained AS R and KY W (gaps closed).

### The round-4 regressions

- **Lock order** (`lesson_delayed_serve`): the file step takes the vault lock, then its database transaction, and
  still writes inside it (a test fails if another writer can get in while the file is written, or if the vault lock
  is not held then).
- **Transient snapshot**: `content_gone` only when a fresh reading under the vault lock, with no unreadable file,
  agrees; otherwise nothing is recorded, a served check keeps its administration, and the next build retries.

### D10 and D3

The walk's opened state asserts the check's own door shows its question and neither key nor rubric; a new case
serves it through a practice session (the approach map's background build) and works it in steps (Check my work and
help), beside an ordinary item whose same calls reach their models. D3's test records what the job hands the
admission gate and asserts each prediction names the renamed criterion.

### Fail-first

Each behaviour change ran failing first (logs kept beside the branch's scratch notes):
`test_assessment_hold.py` (35 failed: no class, tutor sent the exam item, the door refused an exam item nothing, the
detail carried the key, the approach map built, Check my work and self-grade ran); the three publication tests (no
vault lock at the file step; `missing` recorded from a moment's unreadable file, twice); the walk's sessioned case
(the served detail carried the key and the rubric); D3's test (with the prediction remapping removed); the desktop
practice screen and phone tests (no notice, the Check once banner shown), the exam screen test (its own line).

### Judgment calls (for the owner)

1. **The sidecar's per-method door stays, as the class's.** The exam class had no door for help by id; without it
   every help method would need a rule of its own (the per-door pattern four rounds failed with). It is now asked of
   exam items too, so an exam item's inspector detail and help by id are refused while its pool is reserved.
2. **A held item is never self-graded.** The self-grade shows the key before the answer is recorded; an exam answer
   waits for its grader, and so does a check now (`grading_unavailable_held`, retryable, the draft kept).
3. **A withdrawn check stays held for good** (`generated_probe_closed` at the door): it was never answered, and it is
   never served again.
4. **The owner's rubric-maintenance command** (`learnloop grading method-phrasing`) and the offline review harness
   read keys and prompt a model without asking the class: reviewed in the census as no learner door.
5. **`LessonView`'s `content_gone` words** no longer say "vault" (main's jargon sweep scans the lesson view).

### Not verified here

A live plan transport; the desktop app and the phone as running processes (the screens by vitest, the sidecar
in-process through its dispatcher); concurrency between processes (the lock order and the in-transaction write are
checked in one process, by the lock holder and a second connection's `BEGIN IMMEDIATE`).

## Round 6: the remaining readers of the assessment class (2026-12-03/04)

The last review confirmed round 5's blockers closed and found four readers that did not ask the class (the TUI and
core self-grade, `learnloop grading method-phrasing`, planted offline-review generation, the desktop/server/phone
retry when the grader is down). A Codex worker drafted the four fixes (`5627b49a16`, committed unreviewed); this
round reviewed that draft, corrected it, closed the gaps its census audit left open, made every remaining census
reason a test, and recorded the owner's D4b decision. Ledger rows TE6-R6-1 to TE6-R6-13 and TE6-D4b (decided).

### The draft: kept, changed, removed

| Draft fix | Kept | Changed |
|---|---|---|
| Core self-grade refuses a held item | yes | reads the class at module level; to keep `attempts.py` at its golden, the answer's exposure priming moved into `delayed_check_exposure.primed_if_exposed` (same behaviour) |
| TUI: no self-grade form, key or rubric for a held item; Try again runs the automatic grader | yes | **removed** the draft's reveal of the key after the answer commits: it showed the key under the empty-stuck caption ("you were stuck and sent nothing...") and wrote no reveal-ledger row; an ordinary model-graded item shows no key on this screen either (TE6-R6-8) |
| Method phrasing: excluded at selection, before each dispatch, and from the report | yes | the dispatch refusal now runs before the request is admitted (inside the spend context a refusal was counted as a failed paid call) |
| Planted generation: candidates read the live vault's holds; dispatch rechecks | yes | the recheck is `planted.refuse_held_candidates`, run before the paid context, and `request_planted_scenario` is back to (client, prompt) |
| Server: retryable `grading_unavailable_held` mid-call | yes | one refusal (`_grading_unavailable`) before and during the call, read from the hold the submit already holds; `submit_attempt_on` is back under 200 lines (the ratchet rose with the draft) |
| Desktop: held state never enters or sends a self-grade; readiness changes no longer rerun draft restoration | yes | the notice is the server's sentence word for word (`exam_material.HELD_GRADING_UNAVAILABLE`, pinned by `HeldNotice.test.tsx`) |
| Phone: the held code is surfaced at once, not retried as transport | yes | its test uses the server's sentence |
| (gate) | | the core refusal made two tests that self-graded a reserved exam item as setup fail; they now grade it through `apply_attempt` as a model grade, assertions unchanged. The class's readers import it at module level (the draft's function-local imports broke `test_architecture`'s frozen edges); method phrasing refuses with its own `HeldForAssessment`, not the tutor's |
| Draft tests | most | `test_method_dispatch_rechecks_membership_after_selection` patched private names (`exam_material.held_item`, `tutor_qa.held_item`): replaced by two tests where the hold begins mid-run through public seams (the run's `cancelled` poll; the Decider's answer before the writer). The KNOWN_GAPS characterisation and the eligibility-metadata probe test went with the gaps they described |

**The TUI stall.** The version of the expanded TUI test that stalled was not kept, and the draft's final test passes
in 2 s here, alone, in the interrupted batch (`-n 1` and serially), with each of its three stubs removed, and in a
network-less namespace; nothing in the product path hangs. Driving the screen's real door (its Try again button and
its worker) instead of calling `auto_submit_ai` directly exposed a real test defect, in the shared helper
`tests/tui_helpers.wait_for_feedback_result`: Textual drops a finished worker from the app's manager, so once a
grading worker ended **without** a result the helper found no worker and paused until its 60 s ceiling, every time
(every earlier user waited for a successful grade). It now keeps each worker it sees and takes a `started` predicate
for work that finished before it looked (TE6-R6-9). The TUI test drives the button and waits on that work, with no
private stubs.

### Gaps closed (fail-first for each)

- **Source exercise import** (TE6-R6-5): `_ladder_for_item` asks the class first. A held item's statement and key
  reach neither the solution matcher nor the key ladder; `verify_item_key` says `held_for_assessment`; a pending
  import check stays pending with its claim released, so a later recovery runs it once the hold ends.
- **Offline probes** (TE6-R6-6): membership, not grading metadata. The review's real targets exclude any item the
  live vault holds (which also keeps it from the grader, diagnoser and judge stages), and the probe stage selects
  through `probes.probe_items` and asks again before each probe. Fail-first: an exam hold on an item with model-graded
  attempts made it a target and a probe.
- **Readers the census never saw** (TE6-R6-10), found by turning blind_grading's "authorized" entry into a census of
  the grader's callers and by widening the key census to `execute_structured_operation` and `resolved_rubric`: the
  PF-c report and the valid-alternative suite (any reference-bearing vault item), ai-compare (its generation
  fallback and its attempts), the taxonomy and probe regrade checks, the planted diagnostic evaluation, the rung
  backfill (an item's question and key excerpt), and the authoring context (every existing item's question, shown
  to the author of new practice and of diagnostic follow-ups, and a diagnostic author's source item). Each now asks
  the class; a held item is left out of the existing items an author sees (an author echoing one is refused on its
  own, as before).

### The census (`tests/test_assessment_hold_census.py`)

Every reviewed reason now names a test in the file, and the census fails when it does not. Exercise authoring, the
teacher's rubric read, the discrimination backfill and the misconception veto are pinned by AST checks of the claim
(the reads are on the author's own output; the teacher reads only `max_points` after grading; the backfill's gate
runs with no grading client; the veto is a local bool). A second census classifies every module that builds the
grader's prompt from a vault item: it asks the class, or grades the learner's own answer in the item's
administration (regrade, the exam CLI and handler, the lesson's checks, teach-back; a reviewed listing), or never
reads the vault's items (the hard-case gold set). Both have self-tests on planted modules.

### D4b decided (owner, Dec 4): kept

The plan row keeps a published, unopened check's question preview. The strict xfail is now
`test_the_plan_previews_a_published_checks_question_and_never_its_key_rubric_or_hints`: the item row previews the
question and no plan row or Today card carries its key, rubric or a hint, on the desktop, the phone and the TUI.

### Judgment calls (for the owner)

1. **The TUI shows no key after a held item's answer** (as for any model-graded answer on that screen); the desktop's
   feedback screen still shows it, with its display rows.
2. **A held import check waits rather than being skipped**: verification of an imported key runs once the hold ends.
3. **Owner tools skip held items silently** (method phrasing, the regrade checks, the evaluation harnesses), counted
   as fewer items rather than as failures.
4. **Administration keeps the key** (the grader census's listing): the deferred regrade of a recorded answer, an
   exam answer in its sitting, a lesson's own check, a teach-back. Between an interrupted exam finish's answer and
   the pool's release these grade a still-held exam item's answer; that is its own administration.

### Validation

All on the final source (`bf74a0732c`, vault `a656b3bf46`), every pytest run in a 5 GB scope with explicit paths:

| Check | Result |
|---|---|
| `scripts/affected_tests.py` against `origin/main` (`bbecc8da7b`, not moved; the fixture, its README and migration 279 left out as inputs) plus the named list (TE6, the hold class and census, the sealed-store census, protection matrix and sets, exams, TUI, method phrasing, diagnose and offline review, source import, tutor Q&A, hints, workbench help, attempts and reveal ledger, migrations, upgrades, identity pins, structure ratchets, attempt-facts census): 1,681 files, 17 chunks at `-n 4` (`-m "not arc_close"`) | 35,786 passed, 133 skipped, 7 xfailed (pre-existing), 0 failed |
| `test_architecture`, `test_test_layout`, the writer-fence and RD0 fence files at `-n 2` | 105 passed |
| Desktop vitest (whole suite) / phone vitest (whole suite) | 450 files, 4,683 passed / 46 files, 475 passed |
| Desktop and phone `npm run typecheck`; `npm run frontend:build` | exit 0 |
| `ruff check`; `lint-imports --no-cache`; `scripts/check_gate_partition.py` | clean; 55 kept, 0 broken; 36,192 = 36,126 landing + 66 arc-close |
| Vault: `generate_all.py` after the last source commit, a second run | changes nothing; the four validators 0 (desktop: 470 files, entry-build 440, ACTIVE 476, unchanged hand counts) |

An earlier full run of the same chunks (before `bf74a0732c`) failed three tests, all from the draft: two tests that
self-graded a reserved exam item and `test_architecture`'s frozen function-local edges (TE6-R6-13). Identity pins did
not move; no migration, tag or ratchet golden changed.

### Not verified here

A live plan transport; the desktop app, the phone and the TUI as running processes (vitest in jsdom, the sidecar
in-process, the TUI headless); socket-dependent TUI tests ran here only as part of the listed files; concurrency
between processes.

## Round 7: the resumed review, generated duplicates and the attempt doors (2026-12-04)

The verification of round 6 (Codex Astra, "land after fixes": 2 blockers, 2 majors, 1 minor) found doors around the
class that each ran on state chosen before the hold began, or on an id other than the item's. Each finding was
checked in the code first; all six held. Ledger rows TE6-R7-1 to TE6-R7-8.

### What changed

| Finding | Before | Now |
|---|---|---|
| Resumed offline review (blocker) | a run interrupted after checkpointing a planted case, resumed after one of its items became held (an exam reservation or a check's serve changes no vault file, so the resume is accepted), graded, diagnosed and judged the held item from the saved case | every grading, diagnosis, judging, Decider and probe request asks the live hold immediately before its admission (`HeldSinceSelection`, raised before `ReviewRun.paid`: not sent, no paid-call receipt); a planted target carries its case's history items too; the target's remaining work is skipped and named in the run's notes (`held_targets`); the embedding preparation leaves held items' attempts out |
| Generated practice repeating a held question (blocker) | authors no longer saw a held item (round 6), but one returned under a new id was persisted for review or auto-applied | `practice_leakage.held_question_screen`, the follow-up admission's matcher (`reserved_payload_findings`: contiguous wording, distinctive numbers, a whole stem; withheld items and sealed checks, no held-out source text), screens every generated practice payload before repair, model gates and persistence: generic authoring (whole and per topic, and what a repair returns), an imported proposal, diagnostic authoring (its need stays open when nothing is left), source ingestion (both providers) and study-map synthesis. A repeating item is left out; the batch says how many, with no words of it |
| `ai compare --diagnosis-attempt` (major) | explicit selection checked existence only | explicit grading and diagnosis targets on a held item are refused (`held_for_assessment`); every call asks the hold again before its admission |
| Attempt-id doors (major) | between an exam answer's commit and its pool's release, `get_feedback`, `get_attempt`, the inspector and every method acting on the attempt showed or used the key, criteria and feedback | the shared projection (`serializers.held_attempt_projection`) keeps the submission and status fields only while the item is held (`assessmentHold` says why); `get_feedback` records no open and charges nothing then; the registry runs the class's door before every method that takes an attempt id, open only to `get_feedback`, `get_attempt`, `diagnosis_status` and the tutor transcript; an error event in the inspector asks the attempt's door |
| Test of a hold after selection (minor) | called `refuse_held_candidates` directly | drives the runner; the hold begins after the scenario prompt is built; no transport call, no paid-call receipt |
| Import check on an item held for good | a check withdrawn unanswered left its import pending for ever | the recovery ends it: `key_status` stays `model_answer` (not verified, never checked), `reason = not_verified_held_for_assessment`; a hold that ends still waits |

A lesson's delayed check is never held after its answer: its answered attempt's feedback shows its key and rubric,
tested beside the exam answer's. The TUI and MCP have no attempt-id door (the TUI's feedback screen is its own
answer's, round 6; MCP's answer traces carry no key); the desktop and the phone read the sidecar's projection.

### The census

`tests/test_assessment_hold_census.py` covers the attempt-id doors as it covers the item-id doors: every registered
method that takes an `attempt_id` dispatches through the door, exactly the reviewed methods are open to an attempt on
a held item, the feedback doors are named, and an answered check's attempt is refused by none.

### Judgment calls (for the owner)

1. **A held attempt keeps its score and status** (rubric score, maximum, correctness, schedule, mastery movement):
   they say how it went, not what the key was. The question is blanked with the key: an exam question is shown only
   in its sitting. The desktop shows the projection on its feedback screen as it is (no held notice there).
2. **A repeated question is left out, not held for review**: the review queue is learner-visible, and a repair or a
   gate would send it to a model again. The matcher is the follow-up admission's (exact and near-exact only; R5's
   paraphrase decision is not reopened, no threshold added); its numbers rule is the same one.
3. **The offline review's real targets read their history as live diagnosis does**: an earlier attempt on an item an
   exam now reserves still appears, by its question (never its key), in another target's history (TE6-R7-7, open).

### Validation

All on the final source (`3e0e7ff60b`, vault `4d85d1a1d7`), every pytest run in a 5 GB scope with explicit paths:

| Check | Result |
|---|---|
| `scripts/affected_tests.py` against `origin/main` (`bbecc8da7b`, not moved; the fixture, its README and migration 279 left out as inputs) plus the named list (TE6, the hold class, census and authoring tests, the sealed-store census, protection matrix and sets, exams, offline and diagnose review, ai compare, inspector and feedback, source import, proposals and practice generation, TUI, MCP, identity pins, structure ratchets, attempt-facts census): 1,593 files, 16 chunks at `-n 4` (`-m "not arc_close"`) | 34,296 passed, 113 skipped, 7 xfailed (pre-existing), 0 failed |
| `test_architecture`, `test_test_layout`, the writer-fence and RD0 fence files at `-n 2` | 105 passed |
| Identity pins, structure ratchets, retired-config identities, effective-defaults golden, CLI help snapshot, attempt-facts, sealed-store and hold censuses | 453 passed; no pin moved, no ratchet golden changed |
| `ruff check`; `lint-imports --no-cache`; `scripts/check_gate_partition.py` | clean; 55 kept, 0 broken; 36,214 = 36,148 landing + 66 arc-close |
| Vault: `generate_all.py` after the last source commit, a second run | changes nothing; the four validators 0 |

No frontend file changed, so no typecheck, vitest or frontend build was run. No migration, tag or identity pin moved.

### Not verified here

A live plan transport; the desktop app, the phone and the TUI as running processes; concurrency between processes
(each recheck is a read immediately before admission, so a hold that begins between that read and the request is
not seen). Practice written outside the proposal routes (the Reader's quick check escalation, probe re-minting,
PF publication, teach-back items) was not re-examined for the matcher (TE6-R7-8).

## Round 8: batch prose, generic matching and filtered-topic retries (2026-12-04)

Addresses the five findings in the verification of Round 7, without changing prompts, output schemas, algorithm tags,
migrations, identity pins or follow-up admission. Work is left uncommitted for the orchestrator.

### Changes and evidence

| Finding | Implementation | Route regression |
|---|---|---|
| B1 | A filtered proposal's summary and item rationales become trusted counted text. Generic answers and repairs mask this text before checkpointing; synthesis masks pass/shard/candidate summaries before persistence and later model use, and uses the filtered summary for epigraphs. Ingestion and imports use the shared proposal filter. | Original summary assertions fail across generic, import, diagnostic, ingestion and synthesis routes. Per-topic checkpoint contents and the sidecar's displayed rationale are checked. A repair request carrying the original rationale fails the added regression; three hold-state variants also fail when a rejected repair restores the draft summary. |
| M1 | Generic authoring gets separate operator-aware fingerprints. Numeric overlap alone cannot reject a question. The existing follow-up fingerprints and matcher are retained. | Against the original matcher, corrected fraction/decimal/operator route cases give 8 failures and 2 already-passing cases. Exact-duplicate coverage on the existing routes remains. |
| M2 | An all-filtered topic gets an explicit receipt and status, no persisted review batch, and “No new questions were written for … this time.” A retry advances only that part's receipt and answer checkpoint; successful parts retain their patch IDs. | Direct per-topic retry verifies three distinct answer checkpoint keys, unchanged retry request text and successful-part reuse. The Reader job regression checks its status, queue and retry through the actual job route. |
| Minor 1 | Synthesis reconstructs criterion targets from surviving normalized rows, resolving facet aliases from the normalizer's existing facet rows. | Before the rebuild, the missing-anchor route fails. An additional route keeps a surviving aliased retrieval anchor while reporting the removed schema-interpretation anchor. |
| Minor 2 | The held-feedback test snapshots open metadata and existing reveal rows; after release it verifies the first open, its 0.4 repair-display charge and no duplicate charge on reopen. | Removing the hold accounting guards makes the route fail on a recorded first open while still held; a separate debit-only mutation fails on its extra 0.4 ledger charge. The production guards were restored; no feedback production code is changed. |

The rationale replacement preserves the validator's existing generated-item classification: the word “generated”
otherwise creates an audit obligation on a previously ordinary surviving item. The desktop's rationale comes from
the batch summary, not a separately persisted item-rationale column.

### Judgment calls to read first

- Sealed questions gain an additive `authoring` hash object in their existing digest JSON. Existing hashes stay
  unchanged, no sealed text is read, and no migration or tag change is needed. Older sealed records use their
  existing exact-prompt hash in the generic screen; their punctuation-erased wording hashes cannot distinguish
  operators. Follow-up admission continues to read its original hashes for those records too.
- An all-filtered topic remains retryable failed work, with a plain no-new-questions message rather than a review
  claim. Its next paid attempt has a new local checkpoint identity, while the structured request bytes stay the same. Older all-filtered receipts lacking the explicit flag also advance on retry.
- No claim is made that generic screening is behavior-preserving: its numeric/operator decisions intentionally
  change. There is no semantic/paraphrase matcher or tuned threshold.
- The accounting fixture already has lesson exposure rows. Its test protects exact ledger equality while held,
  then checks exactly the newly added charge after release; it does not assume an empty unrelated ledger.

### Follow-up and identity proof

Source comparison against the starting HEAD found 15 shared follow-up matcher helpers byte-identical:
`_normalize_tokens`, `_shingles`, `_numeric_literals`, `inventory_for_texts`, `check_leakage`, `_payload_surfaces`,
`_sealed`, `_sealed_findings`, `reserved_questions`, `distinctive_words`, `_source_shows`, `reserved_findings`,
`reserved_payload_findings`, `learner_visible_text`, and `matching_phrases`. Both follow-up source directories have
no diff. Executing old and new `sealed_digests_of` over 12 fraction, decimal, operator and prose payloads produced
identical values for every pre-existing field; only the new generic-authoring hashes differ. Thus the follow-up
admission implementation and inputs it consumes are unchanged; the entire digest producer is not byte-identical.

No pre-existing behavioral assertion was loosened or removed. Shared authoring test builders moved to
`tests/held_authoring_helpers.py`; existing duplicate assertions remain. New assertions cover summary suppression,
repair input, checkpoints, empty-topic status/retry, alias-aware missing anchors, and accounting. During test
development, invalid assumptions about an append-only sealed table, a nonexistent rationale column, and an empty
fixture ledger were corrected to use sealed insertion, the real sidecar projection, and before/after ledger state.

### Validation commands

All Python, pytest, Ruff and import-linter commands use the requested isolated environment and prepared `.venv`.
The exact environment wrapper was:

    env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" <command>

The scratch directories were created before checks and removed after all checks completed.

Every pytest invocation uses `python -m pytest -q -n 1 -p no:cacheprovider` followed by explicit files.
The binding one-worker rule takes precedence over the later two-worker suggestion.

`python scripts/affected_tests.py --files src/learnloop/content/authoring/practice_leakage.py
src/learnloop/content/proposals/proposals.py src/learnloop/content/synthesis/normalize.py
src/learnloop/content/synthesis/source_set_synthesis.py` selected 772 possible files. The requested authoring,
proposals, practice-generation, follow-up-admission, ingestion and synthesis subset, including alias integration,
contains 54 explicit files, listed below with the final results. The initial selection conservatively included
the normalizer module; that module was subsequently restored byte-for-byte after snapshot validation showed the
extra bookkeeping fields were unnecessary. No golden or assertion was changed to accommodate them.

### Not verified here

The TUI reader test `test_tui_keeps_a_held_draft_and_retries_automatic_grading_without_showing_the_key` is not runnable
here: the combined regression command stalled at that case and was interrupted (exit 130, no final count). That
combined command was not rerun; subsequent checks used the narrower routes and reader selection `-k 'not tui'`.
No network, browser, GUI, live/paid models, other checkouts, private configuration or vaults were used. No frontend
file changed, so frontend typecheck/vitest were not required. Large-vault latency and concurrent hold changes were
not measured. The architecture vault references and CLAUDE.md were not edited.

### Affected-file command arguments

```text
tests/test_ad23_contract.py
tests/test_ad23_fix_r8.py
tests/test_ad_epoch.py
tests/test_append_split_passes.py
tests/test_assessment_hold_authoring.py
tests/test_authoring_context.py
tests/test_authoring_contract.py
tests/test_authoring_create_ids.py
tests/test_contract_commissioning.py
tests/test_contrast_pairs.py
tests/test_difficulty_band_guards.py
tests/test_difficulty_kinds_apart.py
tests/test_exercise_authoring.py
tests/test_facet_diagnostics_v03.py
tests/test_facet_identity_ingest.py
tests/test_family_proposals.py
tests/test_followup_authoring_retry.py
tests/test_followup_codex_review.py
tests/test_followup_generate_e2e.py
tests/test_followup_reserved_only.py
tests/test_goal_scope_material.py
tests/test_graph_edit_proposals.py
tests/test_held_authoring_regressions.py
tests/test_ingest_instrument_gates.py
tests/test_ingest_runner.py
tests/test_learner_pick_proposal.py
tests/test_lesson_delayed_sealed_census.py
tests/test_normalize_cases.py
tests/test_persona_gate.py
tests/test_practice_item_quality_gates.py
tests/test_practice_leakage.py
tests/test_practice_proposal_caller_columns.py
tests/test_proposal_impressions.py
tests/test_proposal_persistence.py
tests/test_proposal_review_policy.py
tests/test_reader_progression.py
tests/test_recall_coverage_interventions.py
tests/test_rerun_proposals.py
tests/test_section_question_parts.py
tests/test_source_append.py
tests/test_source_ingestion.py
tests/test_source_ingestion_adapters.py
tests/test_source_ingestion_v2lite.py
tests/test_source_set_synthesis.py
tests/test_synthesis_answer_reuse.py
tests/test_synthesis_criterion_dependencies.py
tests/test_synthesis_eval.py
tests/test_synthesis_identifiability.py
tests/test_synthesis_tail_golden.py
tests/test_teacher_exam_question_guard.py
tests/test_teacher_te6_content_access.py
tests/test_teacher_te6_opaque_metadata.py
tests/test_tutor_promotion_w2.py
tests/test_ux_phase2_error_type_proposals.py
```

### Validation results

The runs overlap; counts below are per command, not a sum of unique tests.

| Command after the isolated environment prefix | Result |
|---|---|
| pytest prefix above + the 54-file argument list | 1001 passed, 1 skipped, 1 xfailed, 5 warnings in 263.78s |
| pytest prefix + tests/test_assessment_hold.py tests/test_assessment_hold_census.py tests/test_assessment_hold_readers.py -k 'not tui' | 99 passed, 4 skipped in 47.79s |
| pytest prefix + tests/test_identity_pins.py tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py (before final repair refinement) | 394 passed in 62.18s |
| pytest prefix + tests/test_ad23_contract.py tests/test_normalize_cases.py tests/test_held_authoring_regressions.py tests/test_assessment_hold_authoring.py tests/test_synthesis_identifiability.py tests/test_facet_identity_ingest.py | 90 passed in 52.49s |
| Ruff on the seven changed/new Python files | All checks passed |
| lint-imports --no-cache | Contracts: 55 kept, 0 broken |
| git diff --check | exit 0 |

The 54-file run precedes the final repair-summary assertion and merge refinement; the final authoring/repair and
identity reruns are recorded below. The single affected-file skip is the existing goal-scope fixture without
blueprinted learning objects. The expected failure is the existing scalar-display/FSRS-scale case. The hold run's
four skips are inapplicable unopened-check cases.

Fail-first evidence: 13 original route summary checks; the repair-model rationale check; three repair-summary
hold variants; 8 numeric/operator cases (2 were already passing); the per-topic review-error case and legacy empty
receipt case; the missing-anchor case; and the held-accounting guard mutation. All failures named here were
behavioral assertions. Early test-fixture errors were corrected and are not counted as bug evidence.

The final repair-summary refinement passed this additional explicit-file command:

    python -m pytest -q -n 1 -p no:cacheprovider tests/test_assessment_hold_authoring.py tests/test_held_authoring_regressions.py tests/test_proposal_persistence.py tests/test_authoring_create_ids.py tests/test_section_question_parts.py tests/test_ad23_contract.py tests/test_diagnostic_generation.py tests/test_generated_content_checkpoint.py tests/test_generated_content_contracts.py tests/test_contract_readmission.py

Result: **213 passed in 127.69s**. This includes the new repair-summary assertions and the diagnostic/checkpoint/
readmission files beyond the 54-file selection.

The separate accounting mutation commands both used the pytest prefix with
tests/test_assessment_hold_readers.py -k pools_release: the open-guard mutation produced **1 failed in 2.92s**,
and the debit-only mutation produced **1 failed in 3.15s**. Both production mutations were restored exactly.

The first broad draft run returned **9 failed, 985 passed, 1 skipped, 1 xfailed**: one guarded-dispatch census failure
and eight normalization snapshot failures caused solely by two added bookkeeping fields. The named callback and
extra fields were removed; the original assertions and goldens remain unchanged.

Final source command:

    python -m pytest -q -n 1 -p no:cacheprovider tests/test_identity_pins.py tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py tests/test_assessment_hold.py tests/test_assessment_hold_census.py tests/test_assessment_hold_readers.py -k 'not tui'

Result: **493 passed, 4 skipped in 93.12s**. This includes all 370 identity pins; no pin moved and no ratchet was
raised. Final Ruff: **All checks passed**. Final import linter: **55 kept, 0 broken**. Final diff check: **exit 0**.

Tip remains **ef6062f042d366fe6e901398cd8efefe0233f2ed**. No git add or commit was attempted. No source-rule exception
was needed. The only unavailable test was the named TUI case; the one-worker binding rule was used throughout.


## Round 9: the duplicate screen removed

The owner ruled that the universal duplicate screen is the wrong tool after three reviews found further leaks,
false positives and formatting bypasses. It is removed, including its filters on generic whole-call and per-topic
proposals, imported proposals, diagnostic proposals, both ingestion providers and synthesis; trusted batch prose
replacement, all-filtered status/retry identities, filtered synthesis target rebuilding, screen-only refusals and
additive operator-aware authoring digests are removed with it. The three screen-specific test/helper files are deleted.

Verified by reading `git show origin/main:src/learnloop/content/proposals/proposals.py`: at main lines 241–245,
`build_authoring_context` lists every in-scope existing item (including exam-reserved items), sorted by id, as
`id`, `learning_object_id`, and `prompt: _excerpt(item.prompt, 120)`. `_excerpt` collapses whitespace and truncates
at the limit. No expected answer, rubric, hints, solution or criterion text is in that list. Diagnostic authoring
reuses it at main line 864. Its separate source block at main lines 837–847 carries `id`, a 400-character prompt
excerpt, a string expected answer (or the placeholder `(structured answer)`), surface family and evidence facets.
That source block is distinct from the do-not-duplicate list.

Both unreleased exam items and published, unanswered delayed checks again contribute their question excerpt and
identifiers to the do-not-duplicate list, with no key, rubric, hints, solution or criteria. The builder and ordinary
authoring route are exactly main's bytes. The diagnostic held-source guard from round 6 remains: its key-bearing
source block is absent while held, even though its question appears in the existing-item list.

The hold census now names `test_authors_see_held_questions_to_avoid_duplicates_but_never_their_keys_or_rubrics`:
exam, published and opened checks across whole-call, per-topic and diagnostic authoring. It checks the outgoing
prompt, question presence, key/rubric/hint absence, the exact three-field entry, and the missing diagnostic source
block; an ordinary diagnostic source still appears. This supersedes the two reader tests that asserted no held id
in any authoring context. Their key exclusion and ordinary-item checks remain covered; the id/question exclusion
is intentionally reversed by the owner's ruling. Screen-specific assertions disappear with the deleted screen.

Knowingly not covered: a **SEALED, not yet published delayed check is not an item**, so a general author is never
shown it and could write a similar question. This is accepted under the owner's proportionate-protection rule,
like the paraphrase case R5, and recorded as open TE6-R9-1. Follow-up admission still screens against sealed digests
as before round 7. No migration, tag, ratchet or identity golden changes are needed.

Diff audit against `2a7a6e8533` and `origin/main`:
- `practice_leakage.py`, `source_ingestion.py`, and `source_set_synthesis.py` are byte-identical to `2a7a6e8533`.
  Ingestion and synthesis are also byte-identical to main. Leakage retains only TE6's sealed digest generation,
  inventory loading and matching relative to main.
- `proposals.py` differs from `2a7a6e8533` only by removing the held exclusion parameter, its imports and call-site
  arguments to restore main's context. Relative to main, only the `held_item` import and diagnostic source guard remain.
- The shared hold helper loses screen-only fixtures but keeps `exam_answer_awaiting_release`; the readers lose only
  the two superseded authoring tests. Their resumed-review and feedback-accounting regressions remain intact.
- All other round 7/8 work remains: resumed offline review admission, `ai compare`, attempt-id doors and
  `held_attempt_projection`, terminal import-check state, and round 8's held-feedback accounting test.

Validation results are recorded below after the checkout-only runs. Tests use the prepared venv with isolated
HOME/config/tmp and `-n 1`, following the binding sandbox rule rather than the later request for `-n 2`.


### Round 9 validation commands

Every command below uses this environment prefix (all paths are relative to this checkout):

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`python scripts/affected_tests.py --files src/learnloop/content/authoring/practice_leakage.py
src/learnloop/content/proposals/proposals.py src/learnloop/content/pipeline/source_ingestion.py
src/learnloop/content/synthesis/source_set_synthesis.py` selected 772 candidates. A second selection used
`--depth 0 --files src/learnloop/content/authoring/practice_generation.py src/learnloop/followup_run/admission.py`
to include generation/admission callers through shared test helpers. The scoped union below includes the previous
round's surviving route files, affected authoring/proposal/diagnostic/AD23/ingestion/synthesis files, and checkpoint
and readmission coverage; it does not run the whole 772-file candidate set or the whole suite.

The attempted 105-file affected command is `python -m pytest -q -n 1 -p no:cacheprovider` with these explicit file arguments:

```text
tests/test_ad23_contract.py
tests/test_ad23_fix_r5.py
tests/test_ad23_fix_r6.py
tests/test_ad23_fix_r7.py
tests/test_ad23_fix_r8.py
tests/test_ad23_fix_r9.py
tests/test_ad23_fix_review.py
tests/test_ad23_owner_decisions.py
tests/test_ad23_successor.py
tests/test_ad2_serving.py
tests/test_ad_epoch.py
tests/test_ad_guard.py
tests/test_ad_guard_reachable_reads.py
tests/test_ad_projection.py
tests/test_affected_tests.py
tests/test_answered_revision_protection.py
tests/test_append_split_passes.py
tests/test_authoring_context.py
tests/test_authoring_contract.py
tests/test_authoring_create_ids.py
tests/test_build_study_map_routing.py
tests/test_cli_generate_practice.py
tests/test_contract_commissioning.py
tests/test_contract_readmission.py
tests/test_contrast_pairs.py
tests/test_daily_plan_reading.py
tests/test_daily_plan_rpc.py
tests/test_diagnostic_generation.py
tests/test_diagnostic_review_policy.py
tests/test_difficulty_band_guards.py
tests/test_difficulty_kinds_apart.py
tests/test_epp_prediction_snapshots.py
tests/test_epp_receipt_repairs.py
tests/test_epp_repeat_receipts.py
tests/test_exercise_authoring.py
tests/test_facet_diagnostics_v03.py
tests/test_facet_identity_ingest.py
tests/test_family_proposals.py
tests/test_followup_authoring_retry.py
tests/test_followup_codex_review.py
tests/test_followup_generate_e2e.py
tests/test_followup_reserved_only.py
tests/test_forced_withdrawal_records.py
tests/test_generated_content_checkpoint.py
tests/test_generated_content_contracts.py
tests/test_goal_scope_material.py
tests/test_graph_edit_proposals.py
tests/test_graph_nomination_ingest.py
tests/test_ih2_lessons_compete.py
tests/test_ih2_offer_ceiling_and_unseen.py
tests/test_ih2_one_open_offer.py
tests/test_ih3_phone_host.py
tests/test_ih4_preferences_inform_router.py
tests/test_ih6_workbench_open_item.py
tests/test_ih_numeric_seed.py
tests/test_ingest_decision_records.py
tests/test_ingest_eligibility_contract.py
tests/test_ingest_instrument_gates.py
tests/test_ingest_jobs.py
tests/test_ingest_latency_journey.py
tests/test_ingest_ownership.py
tests/test_ingest_runner.py
tests/test_ingest_transcripts.py
tests/test_ingestion_checkpoints.py
tests/test_k1_source_sets_gate.py
tests/test_learner_pick_proposal.py
tests/test_lesson_delayed_sealed_census.py
tests/test_mobile_v2_feedback.py
tests/test_mobile_v4_plan.py
tests/test_normalize_cases.py
tests/test_persona_gate.py
tests/test_practice_item_quality_gates.py
tests/test_practice_leakage.py
tests/test_practice_proposal_caller_columns.py
tests/test_prediction_target.py
tests/test_probe_records.py
tests/test_probe_router.py
tests/test_probe_router_authority.py
tests/test_probe_router_decision_integrity.py
tests/test_proposal_impressions.py
tests/test_proposal_persistence.py
tests/test_proposal_review_policy.py
tests/test_reader_progression.py
tests/test_recall_coverage_interventions.py
tests/test_rerun_proposals.py
tests/test_section_end.py
tests/test_section_question_parts.py
tests/test_source_append.py
tests/test_source_ingestion.py
tests/test_source_ingestion_adapters.py
tests/test_source_ingestion_v2lite.py
tests/test_source_set_synthesis.py
tests/test_sqlite_file_copies.py
tests/test_synthesis_answer_reuse.py
tests/test_synthesis_criterion_dependencies.py
tests/test_synthesis_eval.py
tests/test_synthesis_identifiability.py
tests/test_synthesis_tail_golden.py
tests/test_teacher_exam_question_guard.py
tests/test_teacher_te6_content_access.py
tests/test_teacher_te6_opaque_metadata.py
tests/test_tutor_promotion_w2.py
tests/test_ux_phase2_error_type_proposals.py
tests/test_why_cases.py
tests/test_why_reader.py
```


The 105-file batch was interrupted after it stopped progressing at
`test_ih3_phone_host.py::test_a_lesson_kept_at_a_finished_block_draws_nothing_through_its_reply`.
There is no final aggregate or traceback report for that run. Seven failure markers appeared earlier; inspection
found seven HTTP-server cases in `test_cli_generate_practice.py`, which are not runnable in this no-sockets sandbox.
Their attribution could not be confirmed from final tracebacks because the run did not finish. No socket workaround
or assertion changes were made. The stalled phone-host case and the TUI hold-reader case are not runnable here.

Two earlier batches were also interrupted: the initial unfiltered hold run (TUI case) and the 106-file selection
before test output, when `test_cli_ingest.py`'s HTTP server was noticed. None has a final aggregate. Subsequent
selections exclude those cases. The 105-file batch is not rerun; its remaining scoped files are run separately below.

The seven socket-dependent CLI-generation cases are:
- `test_generate_practice_runs_codex_http_and_persists_proposal`
- `test_generate_diagnostics_runs_codex_http_and_marks_need_fulfilled`
- `test_accepting_diagnostic_proposal_queues_today_followup`
- `test_rejecting_review_required_diagnostic_reopens_need_for_regeneration`
- `test_generate_diagnostics_resolves_diagnostic_need_source_refs`
- `test_populate_goal_generates_and_auto_accepts`
- `test_populate_goal_review_flag_leaves_proposal_pending`

`test_cli_ingest_runs_canonical_endpoint_and_reports_json` is also not runnable here (HTTP server). Its two
non-server companion tests run with the structural checks, deselecting that case explicitly.

One rule caveat: the auxiliary `test_affected_tests.py::test_a_rename_lists_the_old_path_too` internally runs Git
add/commit in its temporary fixture repository (two commits, creating then renaming a fixture module). This was an
unintended exception to the no-Git-write rule. No task source commit was made and this linked checkout's index/HEAD
were not written. Its temporary fixture directory is removed during cleanup.

The remaining 39-file command uses the same pytest prefix with these explicit arguments:

```text
tests/test_ingest_decision_records.py
tests/test_ingest_eligibility_contract.py
tests/test_ingest_instrument_gates.py
tests/test_ingest_jobs.py
tests/test_ingest_latency_journey.py
tests/test_ingest_ownership.py
tests/test_ingest_runner.py
tests/test_ingest_transcripts.py
tests/test_ingestion_checkpoints.py
tests/test_k1_source_sets_gate.py
tests/test_learner_pick_proposal.py
tests/test_lesson_delayed_sealed_census.py
tests/test_normalize_cases.py
tests/test_persona_gate.py
tests/test_practice_item_quality_gates.py
tests/test_practice_leakage.py
tests/test_practice_proposal_caller_columns.py
tests/test_proposal_impressions.py
tests/test_proposal_persistence.py
tests/test_proposal_review_policy.py
tests/test_reader_progression.py
tests/test_recall_coverage_interventions.py
tests/test_rerun_proposals.py
tests/test_section_question_parts.py
tests/test_source_append.py
tests/test_source_ingestion.py
tests/test_source_ingestion_adapters.py
tests/test_source_ingestion_v2lite.py
tests/test_source_set_synthesis.py
tests/test_synthesis_answer_reuse.py
tests/test_synthesis_criterion_dependencies.py
tests/test_synthesis_eval.py
tests/test_synthesis_identifiability.py
tests/test_synthesis_tail_golden.py
tests/test_teacher_exam_question_guard.py
tests/test_teacher_te6_content_access.py
tests/test_teacher_te6_opaque_metadata.py
tests/test_tutor_promotion_w2.py
tests/test_ux_phase2_error_type_proposals.py
```


### Round 9 results

All completed pytest commands use `python -m pytest -q -n 1 -p no:cacheprovider` after the isolated environment
prefix above. Counts below are per completed command; interrupted batches are not included in totals.

| Explicit arguments / command | Result |
| --- | --- |
| `tests/test_identity_pins.py` | 370 passed in 17.37s; no pin or golden changes |
| `tests/test_assessment_hold.py tests/test_assessment_hold_census.py tests/test_assessment_hold_readers.py -k 'not tui'` | 102 passed, 4 skipped in 36.00s; all nine new authoring-context variants pass |
| `tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py tests/test_cli_ingest.py -k 'not test_cli_ingest_runs_canonical_endpoint_and_reports_json'` | 26 passed in 56.43s |
| Remaining 39-file argument list above | 601 passed, 5 warnings in 164.51s; warnings are SQLite datetime-adapter deprecations in existing v2lite ingestion tests |
| `ruff check --no-cache` on the four changed production modules, `tests/assessment_hold_helpers.py`, `tests/test_assessment_hold_census.py`, and `tests/test_assessment_hold_readers.py` | All checks passed |
| `lint-imports --no-cache` | Contracts: 55 kept, 0 broken |
| `git diff --check` | exit 0 |

The 105-file run's earlier authoring, AD23 and follow-up cases have no completed aggregate; they were not rerun
after interruption. The seven failure markers from that run remain unconfirmed without its final tracebacks.
The 772-file candidate set and the full suite were not run. No live provider, browser or GUI verification was done.

Proof of retained behavior is scoped: byte comparisons against `2a7a6e8533` for leakage, ingestion and synthesis;
byte comparisons against main for ingestion and synthesis; function-source comparison against main for proposals
(all functions identical except the diagnostic held-source guard); and the completed tests above. There is no claim
that removing the universal screen preserves its behavior: accepting author responses again and showing held
question excerpts are intentional changes. No migrations, algorithm tags, identity goldens or ratchet limits changed.

Task HEAD remains `c7f811a350ddf40a4daf60c72af331286dda229b`; main was
`bbecc8da7b36e86e635a01c3ac596d70f1bff151`. No task commit was made. Generated architecture-vault notes already
dirty at entry were left alone. `.codex-scratch` and the interrupted batch's temporary fixture repository are removed
at cleanup; all task changes remain in the working tree for the orchestrator.
