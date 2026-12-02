# Teacher v2 · TE6: generated delayed retention checks

Branch `teacher/te6-generated-delayed-checks`, cut from `a3831d1d48` (head tag mvp-0.77, migration head 276). Algorithm
tag **mvp-0.80** (reserved; record `docs/reviews/algorithm-mvp-0.80.md`), migration **278** (277 is another branch's).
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
