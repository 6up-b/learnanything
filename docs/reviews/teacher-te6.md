# Teacher v2 · TE6: generated delayed retention checks

Branch `teacher/te6-generated-delayed-checks`, cut from `a3831d1d48` (head tag mvp-0.77, migration head 276). Algorithm
tag **mvp-0.80** (reserved; record `docs/reviews/algorithm-mvp-0.80.md`), migration **279** (renumbered in review
round 3: 278 is another branch's, landing first).

**Since review round 3 a generated question is sealed, not a parked item, until its serve** (section "Review round 3:
the sealed store" below). The sections before it describe the first design and its fix round; where they say the
question is persisted, parked or refused by a door before its serve, round 3's section replaces them. **Since round 5
a published, unanswered check is held as an exam item is** (one class, `exam_material.held_items`): where round 4's
section names TE6's own door machinery (`delayed_check_doors`, `content_withheld_ids`, `refuse_withheld_check`),
round 5's section replaces it.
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

## Round 6: four remaining readers of the assessment class (2026-12-03)

All four requested production paths now consult the existing assessment class. No new membership predicate,
identity pin, migration, algorithm tag or ratchet was introduced. Changes remain in the working tree; the worker
cannot write this linked checkout's index. Base/tip: `1fe5325c4c0d799ba00e96ddf5680652c8a249aa`.

### Changes and judgment calls

1. **TUI and core administration.** `complete_self_graded_attempt` refuses a held nonempty answer before writing.
   Empty declared-stuck answers retain the existing deterministic-zero path. The TUI constructs no held self-grade
   form and no pre-commit worked answer, retains its draft, and retries the required automatic grader. Feedback
   reveals the key only after the attempt is recorded. The direct synchronous self-grade entry refuses too.
2. **Method phrasing.** `candidate_items` excludes membership, including explicitly requested item ids. Both judge
   dispatches, and the Decider's optional LLM writer, revalidate with `refuse_held_item`. Final report and proposal
   inputs are filtered again; dry-run and heuristic selection use the same exclusion. Prompts for admitted items
   retain their existing construction (identity pins pass).
3. **Planted generation.** Candidate selection and plantable-LO selection exclude membership. `ReviewRun.open`
   attaches the source repository read-only, also on resume; generation reads that source, not the scratch copy's
   potentially stale reservations. Dispatch rechecks every selected id. A changed hold refuses the request rather
   than sending its already-built prompt. Manifest candidate validation also uses the class.
4. **Desktop, server, phone.** Desktop derives effective fallback and self-grade visibility from the item DTO's
   hold, so initial unavailability and restored state cannot send a self-grade. A failed held submit offers
   “Try again” for automatic grading and retains the draft and key. Grader availability updates no longer rerun
   draft restoration: a false-to-true readiness change had erased the answer. The server rechecks membership on mid-call
   unavailability and returns retryable `grading_unavailable_held`. The phone already had no self-grade payload;
   its HTTP retry policy now surfaces this code immediately, just like ordinary grading unavailability, rather
   than delaying the learner behind transport retries. Its question screen needs no change.

The four requested fixes do **not** close every census reader. Re-examination proved one more reachable path,
recorded below and in ledger TE6-R6-5. It remains open because this task explicitly limits production fixes to
four paths. `KNOWN_GAPS` records it honestly; its tests assert the observed reachability, not protection.

### Every former exemption re-examined

| Former entry | Outcome / evidence |
|---|---|
| `attempts/blind_grading.py` | Authorized answer administration, not a claim of unreachability: this grader must receive the key. Existing held-answer tests and the server's automatic retry test cover the boundary. |
| `content/authoring/exercise_authoring.py` | AST false positive at module granularity: `author_exercises` reads `ExerciseAuthoredItem.grading_rubric` from the new author response to construct a new item. It does not put an existing practice item's key/rubric into that author prompt. |
| `content/authoring/source_exercise_import.py` | **Open gap.** New authoring was not the only path: `_ladder_for_item` re-verifies existing items and supplies the held key to `run_key_ladder`. Characterization covers all three hold states; no real model invoked. |
| `content/proposals/method_phrasing.py` | Moved to `CONSULTS`; selection/report/proposal and both dispatch routes have behavioural coverage. |
| `diagnosis/offline_review/planted.py` | Moved to `CONSULTS`; live candidate/prompt filtering and dispatch revalidation have behavioural coverage. |
| `diagnosis/offline_review/probes.py` | Behavioural coverage and exact eligibility reason: `stage_probes` selects model-graded real attempts from `eligible_attempts`. A check's recorded attempt ends its hold; exam reservation requires zero prior attempts. The new test interrupts actual `finish_exam` after its attempt commits but before pool release: that attempt's current feedback metadata says `self`, so the `ai`/`codex` filter excludes it. An earlier helper-created `ai` practice attempt did not represent exam finish and was replaced by this production-path test. This is a fragile eligibility dependency, not a new assessment-class guard. |
| `practice_index/retrieval.py` | Behavioural coverage: `admissible_corpus` excludes exam reservations and parked checks in all three states, while retaining the ordinary item, before candidate context/reranking. |
| `source_retrieval/compare.py` | Behavioural coverage: `caller_for` reads `cold_notes`; the derived cold policy refuses before comparison or a model call. Its key reads perform local span-overlap exclusions. |
| `source_retrieval/find_sources.py` | Behavioural coverage: the server-derived cold policy returns before lookup/verification in all three states. Its key reads perform local span-overlap exclusions. |
| `teacher/service.py` | The sole rubric read is the maximum score in `_answer_check`, after `CK.grade_answer`, to compute correctness for that administered answer. It is not an item's rubric in a teacher prompt. Teacher context uses the guarded SourceBook and `shown_feedback`; sealed delayed checks never enter a lesson. |
| `tui/screens/feedback.py` | Moved to `CONSULTS`. Corrected “hold ended”: grading takes place on this screen, so it must suppress disclosure until commit. Initial headless regression passed; expanded retry coverage has the limitation below. |

### Fail-first evidence and validation

Every Python command used the prepared venv, without uv or network, with this prefix from the checkout root:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

The scratch directories were created before testing and removed afterwards. All pytest commands below used
`python -m pytest -q -n 1 -p no:cacheprovider` and explicit files. Result counts are per invocation, not a sum of
unique tests.

| Command suffix / invocation | Result |
|---|---|
| `tests/test_assessment_hold_readers.py` before fixes | **16 failed**: 3 core self-grade, 9 method selection, 3 planted selection, 1 server timeout code |
| `tests/test_assessment_hold_readers.py -k tui` before TUI fix | **1 failed**: expected-answer widget existed before commit |
| Desktop `npm test -- src/screens/PracticeScreen.heldNotice.test.tsx` before fix | **2 failed, 3 passed**: initially down grader made no automatic submit; timeout offered no automatic retry |
| `tests/test_assessment_hold_readers.py tests/test_method_phrasing_report.py tests/test_identity_pins.py` after fixes, before expanding retry coverage | **418 passed** |
| Desktop held-notice test after fix | **5 passed** |
| Desktop held-notice test strengthened to rerender `gradingReady=false` as true | **1 failed, 4 passed** before separating availability from draft restoration: the answer became empty |
| `tests/test_assessment_hold_readers.py tests/test_diagnose_review.py` after expanding retry coverage | **Interrupted (exit 130)** after 12 passing dots; stalled in the expanded headless TUI success path. This batch and its stalled TUI test were not rerun. No result for the diagnosis-review file. |
| `tests/test_assessment_hold_readers.py -k 'dispatch or mid_call'` | **10 passed**: newly added dispatch revalidation and server retry cases, which the interrupted batch had not reached |
| Phone `npm test -- src/practice/Held.test.tsx` before HTTP handling fix | **1 failed, 2 passed**: held error remained behind transport retries |
| Phone `npm test -- src/practice/Held.test.tsx src/api/http.test.ts` | **21 passed** |
| `tests/test_assessment_hold_census.py tests/test_assessment_hold.py` | **3 failed, 50 passed, 4 skipped**: new source-retrieval tests initially used an incorrect test keyword; corrected to the existing rerank/rewrite clients |
| `tests/test_assessment_hold_census.py tests/test_assessment_hold.py tests/test_identity_pins.py` | **423 passed, 4 skipped** (existing opened-check-only skips); identity pins unchanged |
| `tests/test_assessment_hold_census.py` after replacing the helper-created exam attempt with actual interrupted `finish_exam` | **15 passed** |
| Desktop `npm test -- src/screens/PracticeScreen.heldNotice.test.tsx src/screens/PracticeScreen.phase4.test.tsx src/screens/PracticeScreen.refusals.test.tsx` | **33 passed**, also after the readiness-rerender correction |
| `npm run typecheck` in both desktop and mobile | Both exit 0 |
| `lint-imports --no-cache` under the isolated prefix | **55 kept, 0 broken** |
| `ruff check --no-cache` on the six changed Python source files and two test files | **All checks passed!** |
| `git diff --check` | Exit 0 |

No existing behavioural assertion was weakened. The census's classification assertion now includes explicit
`KNOWN_GAPS`; this is an accounting change, not a claim those paths are safe. Existing reviewed reasons were
replaced by exact data flow or behavioural evidence. New tests assert filtering, no prompt dispatch, no self-grade,
unchanged retry keys/answers, committed attempts, and the additional reachable gap. The new probe audit assertion
was corrected to test exclusion through actual interrupted `finish_exam`, rather than inclusion of a helper-created
`ai` practice attempt; it also pins the held membership and actual feedback metadata that explain the exclusion.

**Verification limits.** No live/paid model, network, socket server, browser, GUI or bubblewrap was used. Vitest ran
in jsdom. Socket-dependent TUI HTTP tests are not runnable here and were not attempted. The initial TUI disclosure
regression passed; the expanded TUI timeout/success test was interrupted and is not verified. Its unrelated
post-attempt recommendation work is now stubbed, and its submission-id check reads the persisted attempt, but
these test corrections were not rerun. No claim is made that the full offline diagnosis suite passed.
