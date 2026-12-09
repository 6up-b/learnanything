# Lesson steps in the background, LS5: a complete inventory (step 0, then spec revision 5 drafted)

Branch `lessons/ls5`, from `origin/main` at `59f22d8715` (LS0, LS1, LS1b, LS2, LS3 and LS4 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 4): §9 (a complete
inventory), §13.7 (LS5), §7.2 and §7.3 (the lock's takers and order), §6.1 (what is not held), §19 ("could not
determine"). **Nothing was built.** The stage's step 0 is the inventory below: every item writer in `src/` and every
way a vault snapshot is adopted, with file and function. It found writers that cannot take the shared lesson lock in
the order §7.3 requires, writers on request threads inside flows §6.1 promises are not held, and a vault open that can
neither wait nor keep a previous snapshot. The brief says to stop there and report options, so this record ends with
them. No source file, test, migration, tag, identity pin or golden changed.

**Afterwards (same day).** The orchestrator declined option A as written (larger than LS4, and its refusals of a teach-back,
a calibration turn or a Reader question during a step go against two standing owner rules: protection proportionate to
realistic learner-visible harm, and no foreground action blocked for a background concern) and asked for a smaller LS5 as a
spec amendment. Revision 5 of the spec is that draft (§9, §13.7 rewritten; §4, §6.1, §6.3, §6.4, §7.2, §14, §15, §17, §18,
§19 touched). Its reasoning is in "Revision 5" at the end of this record; revision 4's §9 is kept verbatim after it. Still
nothing is built and no source or test changed.

## How the inventory was made

- **Static:** the LS2 census's call graph (`tests/test_lesson_steps_ls2_census.py`: calls and references resolved through
  imports, nested functions folded into their top-level function, a lexical flag for calls made inside `atomic()`, the
  vault mutation lock or the completion lock), walked up from each item-writing primitive to its roots. A scratch script
  reused the census's index; nothing was added to the tree.
- **By reading:** each direct caller of a primitive, the branches that guard it (configuration, algorithm tag, an
  `ai_client` being passed), whether it runs inside a transaction or a lock, and on which thread it runs.
- **Limits:** the static graph over-approximates (a branch that one configuration never takes still adds an edge) and
  under-approximates (instance methods, callbacks stored and called later add no edge). The counts below are the
  graph's; the classification is from reading.

**Item** here means a practice item: a YAML file under `subjects/<s>/practice-items/`, and the database rows that make
one servable (`practice_item_state`'s active flag and content hash, the follow-up identity, the generated delayed check's
lifecycle). A lesson's inventory is `vault.practice_items` filtered to its learning objects (the guards' key sets and the
reveal rows read it). Learning-object, concept and facet files are not items: they change no lesson's item set, except a
topic the step adds itself (its own write, by token).

## 1. Primitives: where an item is written

| # | Primitive | What it writes | Locks it holds itself |
|---|---|---|---|
| P1 | `vault/writer.py` `upsert_practice_item` | the item file (read, merge, validate, write) | the vault mutation lock, re-entrant |
| P2 | `substrate/families.py` `_write_atomic` (from `apply_family`, `attach_to_family`, `undo_family`, `_recover`) | family members' item files | inside `family_operation_lock` (the vault mutation lock) |
| P3 | `content/proposals/apply_protocol.py` `materialize_targets` | an accepted proposal's or a fix's target files, items among them | callers hold the vault mutation lock |
| P4 | `followup_serve/publish.py` `write_parked_file` (P1, then `upsert_practice_item_state`) | a generated question's file and its inactive state | from `lesson_delayed_serve._publish`: inside the vault mutation lock **and** a write transaction |
| P5 | `substrate/state_sync.py` `sync_vault_state`, `reconcile_practice_item_state` | the database's servable state for files already on disk (activation, content hash) | `resolve_apply_intent` calls it inside the vault mutation lock |
| P6 | `scheduling/lesson_delayed_serve.py` `publish_due` / `_publish` | a due generated check: lifecycle row, identity, then P4 | vault mutation lock, then a transaction around the file write |
| P7 | `followup_run/lesson_probe.py` `run`, `refuse` | a lesson's quick question's item (through `admission.persist_item`) | **already** the shared lesson lock, waiting (LS2, §7.5) |

LearnLoop never deletes or renames an item file (a search for `unlink`, `os.remove`, `rename`, `os.replace` over `src/`
finds none on item paths); retiring is a field change through P1.

## 2. Writers: who calls the primitives

The static walk finds **146 roots** above P1 alone, 10 above P2, 35 above P3, 33 above P6, 48 above P5. Most of the
146 reach P1 only through branches the default configuration never takes (below, §3 F1, F4). The writer functions, by
reading:

| Writer (file: function) | Primitive | Where it runs | Inside a lock or transaction | Model call before the write |
|---|---|---|---|---|
| `content/authoring/item_authoring.py`: `author_item` | P1 | sidecar request (`reader.reader_author_qa`, through `reader_authoring._adopt_into_practice`); CLI `card write` | no | Reader QA: yes |
| `item_authoring.py`: `edit_item`, `retire_item` | P1 | sidecar request (`item_authoring.edit_practice_item`, `retire_practice_item`, `split_practice_item`); CLI `card reword`, `card retire` | own vault mutation lock around P1 | no |
| `content/authoring/exercise_authoring.py`: `write_draft` | P1 | background authoring jobs (`handle_source_exercise_import`, `handle_reader_exercise_import`); CLI `sources exercises harvest` | no | yes |
| `content/proposals/patches.py`: `_compile_practice_item`, `_compile_rubric` (applied by `_apply_accepted_locked`, P3 and P5) | P1, P3, P5 | sidecar request (`proposals.accept_proposal_items`, `resolve_apply_intent`); synthesis and authoring jobs (background); CLI; doctor's apply-intent recovery | vault mutation lock (`proposal_accept`) around P1, P3, P5 | the proposal's, earlier |
| `content/proposals/apply_protocol.py`: `complete_apply_intent`, `resolve_apply_intent`, `recover_apply_intents` | P3, P5 | proposal accept; recovery at vault open and in doctor | vault mutation lock | no |
| `substrate/families.py`: `apply_family`, `attach_to_family`, `undo_family`, `recover_family_operations` | P2 | proposal accept of a family (request); recovery at open | `family_operation_lock` | no |
| `content/facet_identity/authority.py`: `write_registry_text` and the `actions.py` merges, rewords, undo, recover | P3, P5 | sidecar request (`facet_identity.*`), CLI `facets *` | vault mutation lock | no |
| `ops/content_fixes.py`: `fix_criterion_dependencies` | P3 | CLI `doctor --fix` | vault mutation lock | no |
| `vault/copy_locators.py`: `repair_copy_locators` | P1 | `ops/doctor.py` `run_doctor` | no | no |
| `ops/pf_publish.py`: `_publish_locked` | P1 | CLI `pf publish`; `ops/pf_generation._FamilyRun._publish` | vault mutation lock (`pf_publish`) | earlier |
| `curriculum/rung_backfill.py`: `backfill_item_rungs` | P1 | CLI `depth backfill-rungs` | no | yes |
| `attempts/measurement_corrections.py`: `create_measurement_correction` | P1, P5 | CLI `correct-measurement` | no | no |
| `tutor/teach_back.py`: `ensure_teach_back_item`, `_ensure_lo_wide_teach_back_item` | P1 | sidecar request (`teach_back.request_teach_back`) | no | **yes**: the authoring call, then the write |
| `reader/reader_quick_check.py`: `escalate` | P1 | sidecar request (`reader.reader_escalate_authored_question`) | no | no |
| `diagnosis/probe_dialogue.py`: `next_dialogue_turn` | P1 | sidecar request (`calibration.start_calibration`, `next_probe_dialogue_turn`, `end_probe_dialogue`) | no | the dialogue's, earlier |
| `diagnosis/probe_remint.py`: `remint_probe_as_practice_item` | P1 | sidecar request (`item_authoring.remint_diagnostic_probe`) | no | no |
| `diagnosis/probe_instance_generation.py`: `generate_instances_for_episode` | P1, P5 | the follow-up worker (default); a calibration session's start on the request (`calibration.start_calibration` → `calibration_sessions.start_calibration_session` with `generate_missing`; placement's quick check passes `generate_missing=False` and writes none); `enter_episode` when `followup.generate_and_serve` is off and `probe.generation.auto_generate_on_entry` on, which is reached from vault open (`sync_vault_state._enter_initial_probes`), from `apply_attempt`'s transaction (error hunt → misconception reprobe) and from the post-attempt pipeline's transaction under the completion lock (predictive-failure reprobe) | **in a transaction and under the completion lock** on the last two paths | the generator's |
| `probe_instance_generation.py`: `mint_single_use_probe_surface` | P1 | the due queue's read (`scheduler._due_queue` → `reconcile_empty_probe_pools`), only when the caller passes an `ai_client` and `generate_and_serve` is off: Today, the plan, the knowledge map, an item's detail, the inspector, *Why*, facet mastery, `check.begin_inline` | not lexically | yes |
| `followup_run/admission.py`: `persist_item` (P4 through `publish_parked`) | P4 | the follow-up worker (`followup_run/jobs.py`) | no | earlier |
| `scheduling/lesson_delayed_serve.py`: `publish_due` | P6, P4 | every serving build (`scheduler._due_queue`, request threads: Today, the plan, practice) | `_publish` writes the file inside a transaction; `publish_due` itself holds nothing | no |
| `teacher/checks.py`: `mint_check_item` | P1 | **only inside a lesson step** (`service.py`, the check's mint): passes by the step's token. No caller mints a lesson check outside a step | the step's exclusive lock | the teacher's |
| `followup_run/lesson_probe.py`: `run`, `refuse` | P7 | the probe worker | shared lesson lock (LS2) | earlier |
| `learner/recall_calibration.py`: `_fresh_calibration_vault` | P1, P5 | a harness on a vault it creates (never the learner's) | no | no |
| `curriculum/golden_path_fixture.py` | its own `write_yaml` | a fixture builder (a new vault) | no | no |
| `goals/goal_lo.py`, `diagnosis/text_gaps/actions.py`, `curriculum/concepts.merge_concepts`, `content/authoring/practice_generation.*`, `content/authoring/rung_variants.generate_rung_variant`, `content/authoring/jobs.handle_goal_population` | P5 (state sync after a learning-object, edge or proposal write) | request, CLI or job | some inside the vault mutation lock | some |

Doctor (`ops/doctor.py run_doctor`) reaches P1 (copy locators), P3 (apply-intent recovery, content fixes) and P5.
Rebuild (`substrate/rebuild_orchestrator._run_learning_state`) reaches P1 only through replay's `apply_attempt` →
reprobe → `enter_episode`, i.e. through F1's configuration; replay writes no item file at the default configuration
(not verified by running).

## 3. Adoption: how a context's snapshot takes up changed files

| # | Path (file: function) | Thread | Writes | What §9 asks |
|---|---|---|---|---|
| A1 | `learnloop_sidecar/context.py`: `refresh_vault_files` (the desktop watcher; incremental for item files, `reconcile_practice_item_state` per changed item; anything else `_full_refresh` → `reload(maintenance=False)` and `publish_watched_practice`) | the sidecar's request loop | P5, the queue revision | nonblocking try; during a step keep the snapshot, defer to a background adopter |
| A2 | `context.py`: `refresh_if_content_changed` → `load_secondary` (the phone host before each request, `learnloop_mobile/runtime.py` `_dispatch`) | the phone host's RPC and job workers | none (a secondary does no maintenance) | likewise |
| A3 | `context.py`: `load` (a primary open, with maintenance: `sync_vault_state`, family and apply-intent recovery, initial probes) and `reload` (after a handler's own write, the after-hooks of a step whose vault changed or a typed goal opened) | request loop (open, reload) | P2, P3, P5; P1 under F1's configuration | **not named by §9** |
| A4 | `learnloop/remote/runtime.py` `RemoteRuntime` (MCP): `settled_load_vault` again when the content fingerprint moves | MCP request | none (read-only runtime) | not named |
| A5 | `tui/state.py` `TuiState.refresh` | the TUI | P5 | not named |
| A6 | every CLI command and every background job (`background_jobs.spawn`, polled jobs, the post-attempt worker's jobs) loads the vault for itself | CLI, worker threads | per writer | not named |
| A7 | the lesson step's own reloads (§9 names them to be replaced): `service._open_lesson` after a typed goal created topics; `take_turn` after `_finish_topic_requests`; `_topic_decision`'s view when the vault changed; `_answer_check`, `_withdraw`, `_close`, `write_partial_receipt` when an item is missing; `_close_te2` (always loads); `teacher/topics.py` (after creating a topic); `teacher/displays.py` (two: the screen's missing items); `teacher/probes.py` `serve` and `record_answer` | inside the step (or a writing view) | none | replaced by explicit snapshot updates |

**The synchronous path's staleness test (§9 step 0).** The existing exact-enough candidate is
`vault/loader.py` `vault_content_fingerprint` (path, size and mtime of every file the loader reads) with
`settled_load_vault`. A secondary context records it (`content_fingerprint`); a **primary context does not**
(`context.py` sets it to None on a primary load), and A1's incremental refresh mutates the primary's snapshot in place, so
a fingerprint taken at load would not describe it afterwards. The fingerprint is not exact on a filesystem whose mtime
is coarse (a same-size rewrite within one tick). So on the synchronous path the cheapest exact choice today is the
fallback the spec names: a fresh settled load at every admission (not measured).

## 4. Step 0's two checks, and what they found

§9 ("Could it fail?") asks whether (1) every item writer can take the shared lock before its other locks and (2) every
way an item becomes servable goes through a writer or an adoption that takes it. Neither holds as written.

**F1. Writers inside a transaction or under the completion lock (check 1 fails).** With `followup.generate_and_serve`
off (FG1's kill switch, an existing owner setting) and `probe.generation.auto_generate_on_entry` on,
`enter_episode` → `generate_instances_for_episode` writes item files from inside `apply_attempt`'s transaction
(`attempts/attempts.py` `_apply_attempt_in_transaction` → `_record_error_hunt_outcome` → `misconceptions.promote_candidate`
→ `maybe_reprobe_for_misconception`) and from inside the post-attempt pipeline's transaction under the completion lock
(`attempts/post_attempt.py` `run_post_attempt_pipeline` → `evaluate_attempt_intervention_followup` →
`maybe_reprobe_for_predictive_failure`); the due queue's read mints through `mint_single_use_probe_surface` in the same
configuration. These cannot take the lesson lock before their transaction: their callers commit evidence in that
transaction, and `step_lock.check_order` refuses an acquire there. Waiting there would hold SQLite's writer (and the
completion lock) while a step needs the writer: the step fails at `busy_timeout`. At the default configuration these paths
enqueue work for the worker instead, so they write nothing; the code paths exist and are reachable by the setting.
§9 names exactly this as "the concrete exception" that would bring back the smallest registry.

**F2. Request-thread writers inside flows §6.1 says are not held.** Refusing a foreground item write during a step
(§9) refuses these flows for the step's length, although §6.1 lists "opening and typing into any question" and
"beginning an inline check" as not held: starting a teach-back (`request_teach_back` mints its item, **after** a paid
authoring call, so a refusal at the write discards paid work unless the lock is tried before the call); starting a
calibration session (generates its probe instances on the request); each turn of a calibration dialogue (mints the
turn's item); the Reader's author-a-question and escalate; a diagnostic probe's remint. Waiting instead is unacceptable on
the request thread (§9's own reason for nonblocking adoption). The spec does not say which of these the learner should
lose during a step.

**F3. A vault open cannot follow §9's adoption rule (check 2 fails as written).** A primary open (A3) adopts the disk as
it is and runs state sync and recovery (P2, P3, P5; P1 under F1's configuration) on the request thread. It cannot wait
(the open would block for a step's length), and it has no previous snapshot to keep. Likewise a CLI command, the TUI, a
background job and the MCP runtime each load the disk for themselves (A4 to A6). None of these is in §9's list; a
file saved by an outside editor during a step becomes servable to such a context during the step. (Answers to it are held
by LS6; its display in the step's reveal rows is missed either way, which is UX-116's remaining form.)

**F4. Scale, and what a census can see.** 146 static roots reach P1, most through branches gated by configuration
(F1), by an `ai_client` being passed, or by an algorithm tag. A census in LS2's static style would have to classify every
one of them, and could not tell the gated branches from the live ones. What would work is a runtime rule in the
primitives (P1 to P6 refuse to write unless the thread holds the lesson lock or a step's token), backed by a behavioural
census over a matrix of writers, plus a static walk that only checks the lexical order. That is a mechanism the spec does
not describe.

**F5. Threads and context variables.** The sidecar's `_handle` runs each request "under its trace" and starts its threads
in a **copied context** (`learnloop_sidecar/server.py`). An ambient "this is a request thread" marker, the natural way
to choose refuse (request) or wait (background) deep inside P1, would therefore be inherited by the polled jobs and
background work a request starts, which must wait, not refuse. Any such marker has to be cleared where a job begins.

**Facts that hold and make the rest smaller.** No caller mints a lesson check outside a step (`checks.mint_check_item` is
called only from `service.py` inside the step). The probe worker is already a waiting shared holder (P7). Every other
item-file write goes through P1, P2, P3 or P4, all of which sit inside the vault mutation lock, so the outermost holder
of that lock (or P1 itself when it is called bare) is the one place per writer where the shared lesson lock can go first.
The MCP runtime writes nothing.

## 5. Options (for the orchestrator and the owner; superseded by revision 5 below)

**Option A: build §9 with three decisions, no registry (recommended).**

1. *F1:* a writer that is inside a transaction or under the completion lock makes one **non-blocking** shared attempt (it
   never waits, so it cannot take part in a deadlock whatever the order); during a step it writes nothing and leaves its
   work durable (the episode stays `pending_items` with its generation need; the due queue's mint is skipped, as a
   serving build's publication is in §7.2). This needs `check_order` to allow a zero-wait shared attempt inside a
   transaction, an explicit and tested exception to LS2-5, or a separate primitive that says so.
2. *F2:* every request-thread writer tries the lock **before** its model call and its first write, and is refused at once
   with §9's words, its input kept (teach-back start, a calibration session's start and turns, Reader author and escalate,
   remint, plus the editors and proposal accept). §6.1's "not held" list gains an exception: "opening a question that
   writes a new item (a teach-back, a calibration session or turn, a Reader question) waits for the step", worded on
   those surfaces. The owner's Q2 ("foreground saves refused with words") is extended to these.
3. *F3:* a vault open, a CLI command, the TUI, a job and the MCP runtime read the disk as the step's own admission load
   does and are not gated; only A1 and A2 get the nonblocking rule and the deferred adopter §9 names. Recorded as part of
   UX-116's remaining form (an outside editor's save during a step), ledgered.

Mechanism: an ambient token so that a step's and a writing view's nested writes pass by token (`mint_check_item`, the
topics it adds, P4 from its own drain); the shared hold at each writer's outermost entry before the vault mutation lock
(P1 itself when called bare; `edit_item`, `retire_item`, proposal accept, families, apply-intent recovery, facet identity,
`content_fixes`, `pf_publish`, `publish_due`); refuse-or-wait chosen by an explicit argument at each request-facing
entry, not by an inherited context variable (F5); a runtime refusal in P1 to P6 when no hold is present (the
behavioural census), and the static census walking from P1 to P6 checking the lexical order only. Estimated size: about
30 writer functions in about 20 modules, the sidecar's and the phone host's refresh, the step's 13 reload sites, the
editors' and proposal screens' refusal states (LS5-5), and LS5-1 to LS5-9 (five of them subprocess). Larger than LS4.

**Option B: the spec's fallback for F1.** Keep §9's lock for every writer that can take it first, and give the F1
writers the "smallest registry" §9 allows (an item written in a transaction during a step is recorded and reconciled into
the next step's inventory). It brings back the registry and reconciliation that revision 3 removed; not recommended.

**Option C: narrow LS5 to the default configuration.** Treat `followup.generate_and_serve` off as unsupported for
lessons (refuse lesson steps on a vault with FG1 off, or document that LS5's guarantee does not hold there), and take
decisions A2 and A3. Smallest code, but it makes an owner setting change lesson behaviour.

Whichever is chosen, F2's learner-visible cost (a teach-back, a calibration session or turn, or a Reader question cannot start for up to a
minute while a lesson's teacher writes) is the owner's call.

## Small clarifications decided while reading (would apply to any option)

1. **Item** means the practice item file and the database rows that make it servable (above); learning objects,
   concepts and facets are not items for §9.
2. **Lesson check minting outside a step** (§9's list) does not exist in the code; nothing to do.
3. **The synchronous staleness test** is a fresh settled load per admission (§3); the primary context keeps no
   fingerprint that could stand in for it. (Superseded by revision 5: the content-hash refresh of §9.3 is the exact test, applied to
   a copy of the context's snapshot.)

## Not done, and why

Everything of §13.7 beyond the inventory: no lock taken by any writer, no adoption change, no admission order, no
snapshot updates, no tests, no frontend change. No ledger row was added: F1 to F5 are design findings for this stage, not
defects on main (main has no lock to violate). Not run: any test (nothing changed in code), the reference generators (no
source change; the generators' inputs are unchanged).

## Revision 5: reconciliation instead of exclusion

### The harm, established from the code

A step's key guard (`guards.key_sets` → `learner_context.key_book`) and its reveal rows (`service._record_reveals` →
`display_accounting.record_lesson_display`; `delayed.shown_vault_items` at the close and the partial receipt) read the
step's item snapshot. The database adds keys only for items already presented (`assessment_contract_versions`,
`practice_item_snapshots`). So an item missing from the snapshot, or in an older revision, is not guarded (a turn may
state its key) and not accounted (no `tutor_answer` row); when it is later served, `serve_eligibility.items_shown` finds no
reveal and the answer counts as cold, credited by AD, although the lesson gave the answer.

The synchronous `lesson.turn` reads the sidecar context's snapshot (`handlers/lesson.py`, `ctx.require_vault()`), which
lacks whatever a background thread of the same process or another process wrote since the watcher last ran; the watcher's
request (`refresh_vault_files`; a new item takes the full reload) waits behind the step on the serial loop.

Likelihood, one learner, default configuration: one realistic case. A practice miss queues a follow-up question (generate
and serve is on by default; generation takes tens of seconds) and the learner opens a lesson on the same learning object
(*Learn it with the tutor*). The question lands during or just before the lesson's first step, on the learning object being
taught. Everything else needs a coincidence of seconds. LS7 makes concurrent writes ordinary.

What depends on LS5: LS6's admission drain needs the admission snapshot complete (R5 M1); LS7 needs items written during a
step to reach the step's later displays. Neither needs writers excluded.

**The finding that changed the design.** Exclusion does not close the realistic case. A write held back by the lock lands
after the step, i.e. after every display of the step, which is the "written after a display" gap that remains under every
design (UX-116's remaining form). The follow-up question above would still have missed the opening turn. What removes the
harm is reading a current inventory at each display.

### Direction 3 (reconcile before each display): sound, with three conditions

The step records the SHA-256 of each practice-item file's bytes as it parses them, and before each guarded display re-reads
every item file, re-parsing only the changed or new ones from the bytes read; the display's guards and reveal rows use that
snapshot (spec §9.3). It is sound because:

- **Exact for everything written before the read.** Content, not mtime: no timestamp granularity; a byte-identical rewrite
  is correctly no change.
- **The gap left is the one that already exists.** A write that lands after a display's read (including the milliseconds
  before its commit, since file writes are not ordered by SQLite's lock) is accounted by later displays only, which is
  main's "written after a display", narrowed. Nothing is backfilled, so no reveal row is later than its display (R4 B2
  stays moot).
- **At least as complete as exclusion for every write.** Under exclusion a write during a step lands after all of the
  step's displays; under reconciliation it lands before some of them and is accounted there.

Conditions found while working it out (all in the spec):

1. **The step refreshes its own copy, never the context's snapshot.** The watcher's incremental refresh runs the database's
   state sync for an item only when the file differs from the context's item; a step writing newer items into the context
   would make the watcher skip that sync, and a new item would stay inactive until a full reload.
2. **A file caught mid-save at a mid-step refresh keeps its previous revision** (or, new, is treated as not yet written);
   never a refusal: the result is the same as a save finishing just after the display, and ending a step after its paid
   answer arrived buys nothing.
3. **A fresh admission load that stays unsettled is refused** (it has no previous revision to keep, and admission is before
   any model request, so the refusal costs one press). This is revision 4's LS5-7 kept for the fresh load only.

Cost: measured while drafting on synthetic files (1.5 to 4 KB, warm cache): read and hash of every item file about 2 ms for
500, 8 ms for 2,000, 44 ms for 10,000; a stat-only pass about a fifth of that but not exact. The build measures a cold
cache on a synthetic vault of the owner's size.

### Direction 2 (background writers take the lock or defer adoption): challenged, not kept

Once each display reconciles, a background writer's wait buys nothing for guards or reveal rows: its write held back lands
after the step, so after every display, which is the residual again, applied to more writes. Keeping it would cost the
follow-up worker, synthesis and import jobs waits of up to a step, and keep the deferred adopter machinery for adoption
paths whose effect the step's own refresh already sees (the step reads the disk itself). Revision 5 gates no writer. The
probe worker keeps LS2's shared hold for its **lesson rows** (§7.5), which is unrelated to the inventory. The background
writers revision 4 would have made wait were: the follow-up worker (`followup_run.admission.persist_item`; probe generation
`generate_instances_for_episode`), the authoring jobs (`exercise_authoring.write_draft`; proposal accept from synthesis
jobs), `pf_generation`'s publish, doctor's repairs (`repair_copy_locators`, apply-intent recovery, content fixes), the CLI
writers, the delayed-check publication of a serving build (`publish_due`), and the two adoption paths (the watcher, the
phone host's refresh). Q2 in the spec asks the owner to confirm.

### F1 and F3 under revision 5

- **F1** (writers inside a transaction or under the completion lock, only with `followup.generate_and_serve` off): covered
  by direction 3; their files are read by the next refresh like any other. Nothing to add, nothing unsupported.
- **F3** (vault opens, CLI, TUI, jobs, MCP): not gated, as proposed.

### Revised invariants (spec §13.7)

| Id | Revision 5 | Kind | Against revision 4 |
|---|---|---|---|
| LS5-1 | an item written by another process during a step, before a display's refresh, is in that display's guards and reveal rows | subprocess | replaces "a write during a step commits only after it" |
| LS5-2 | an item written by another process before the step, not yet adopted, is in the step's guards and reveal rows | subprocess | kept |
| LS5-3 | a known item edited by another process before or during the step is guarded and accounted by its new revision | subprocess | kept, extended to "during" |
| LS5-4 | a writing view's probe serve accounts another process's publication made before it | subprocess | kept |
| LS5-5 | no item writer waits for or is refused by a step (an edit, a follow-up publication, a serving build's publication) | default; pins an absence | replaces "a foreground save is refused with its content kept" (frontend case withdrawn) |
| LS5-6 | every guarded display and reveal writer reached from a step reads the snapshot after a refresh; nothing reached from a step calls `load_vault` | static | replaces the census of item writers |
| LS5-7 | a truncated file: a fresh admission load retries then refuses with its words kept; a mid-step refresh keeps the previous revision and does not refuse | default + frontend | narrowed to the fresh load; mid-step half new |
| LS5-8 | the refresh is exact (a same-size rewrite with its mtime restored is detected) and incremental (an unchanged file is not parsed) | default | replaces deferred adoption (withdrawn) |
| LS5-9 | a step that completes a topic or mints a check item never reloads the vault wholesale | default | kept |

### Size, against option A

| | Option A (revision 4 as written) | Revision 5 |
|---|---|---|
| Python | about 30 writer functions in about 20 modules (a hold at each outermost entry, an ambient token, a request/background choice at each entry, a runtime refusal in six primitives); the watcher and the phone host's deferred adopter; the step's 13 reload sites | one new module (the inventory: hashes, refresh, the unread-file rules); the loader records item hashes as it parses (`vault/loader.py`, one attribute on the loaded vault); about 20 sites in `teacher/service.py`, `probes.py`, `displays.py`, `topics.py` (13 reloads replaced, refreshes before 6 kinds of display, the step's own copy of the maps, explicit learning-object additions); the lesson handler's mapping of one admission refusal |
| Frontend | refusal states with kept content in the item editor, proposals, teach-back, calibration, Reader authoring and remint | one code added to LS2's *not sent* path with its words |
| Tests | 9 invariants, 5 subprocess, a census over 146 static roots | 9 invariants, 4 subprocess, a static check over the step's display sites |

Roughly a third of option A, and smaller than LS4.

### Owner decisions (spec §17)

1. **Q2:** no item writer, foreground or background, waits for or is refused by a step; the step refreshes before each
   display. Recommended yes. Cost: a refresh per guarded display, and the residual.
2. **Q6:** items written after a display's refresh are accounted only by later displays; ledger it. Recommended ledger.
   Closing it needs reveal rows written after their display (R4 B2) or a database-ordered item epoch every writer commits
   (a migration and a change to every writer, for a window of milliseconds).
3. **Q13:** a file caught mid-save during a step: carry on with its previous revision. Recommended carry on. The
   alternative, ending the step, costs a Continue for no accounting gain.
4. **Q14:** a fresh admission load that stays unsettled is refused with words. Recommended refuse. Costs one press; the
   alternative starts a step whose snapshot lacks an item other contexts may serve.

### Not done

No source or test changed. The cost figures are a drafting measurement on synthetic files (scratch script outside the
checkout), not the build's measurement. No ledger row: the residual is UX-116's existing remaining form (Q6), now narrowed.

## Appendix: revision 4's §9, verbatim

> ### 9. A complete inventory (LS5) — revision 4
> 
> **The rule.** While a step holds the exclusive lock, nothing that changes the vault's servable items may commit. Every item
> writer takes the lock **shared** for its commit (§7.2): authoring and edits (`vault/writer.py`'s `upsert_practice_item`,
> `content/authoring/item_authoring.py`), lesson check minting outside a step, follow-up and probe generation, synthesis,
> imports and ingestion, the delayed-check publisher, and the adoption of files changed outside LearnLoop. A background
> writer waits; a foreground authoring action is refused with *Saving this waits until the teacher finishes writing in your
> lesson*, its content kept. The step's own writes (minting its check items, the drain's publications, a topic it adds) pass
> by its token.
> 
> **Adoption on request threads is nonblocking.** The watcher's `refresh_vault_files` (`learnloop_sidecar/context.py:787`)
> and the phone host's refresh before each request (`learnloop_mobile/runtime.py:270`) try the shared lock without waiting.
> During a step they keep the previous snapshot, schedule a deferred adoption, and the request goes on. Only that background
> adopter waits on the shared lock. An operation that needs the new revision (editing or saving the changed item) is refused
> at once with *This question changed on disk; LearnLoop picks up the change when the teacher finishes writing.*
> 
> **The admission order.** (1) Take exclusivity (§10.2). (2) Obtain a **verified complete snapshot**: in LS7 the job's own
> vault load (§10.3); on the synchronous path `lesson.turn` loads it, or keeps the context's snapshot when an exact staleness
> test shows no item write since it was loaded (step 0 picks the cheapest exact test; a fresh load is the fallback). A load
> that reports an unreadable or unsettled file (`load_vault` returns issues and omits such items, `vault/loader.py:312`;
> `lesson_delayed_serve.unsettled`) is **not** complete: the admission retries the load within `admission_wait` and, if the
> inventory is still unsettled, releases the lock and refuses with *A file in your vault is being saved; try again in a
> moment.* (3) Drain boundary debts (§6.2) and screen and publish due checks (§6.3) **using that snapshot** (the screen's own
> reload of missing items, `teacher/displays.py:158`, is not used). (4) Add each publication, and later each item the step
> mints and each topic it adds, **to the snapshot explicitly**. The step's internal wholesale reloads are replaced by those
> updates: the reload after topic completion in `take_turn` (`S:1192-1196`), the missing-item reloads in `_answer_check`,
> `_close`, `write_partial_receipt` and `probes.serve`; an item absent from the snapshot that the step did not add is an
> error, never a reason to reload. Since no item write can commit until the step releases, the snapshot is complete for the
> whole step on every process: guards' key sets and every reveal row the step writes use it. A writing view (§7.4) holds the
> exclusive lock and obtains its snapshot the same way.
> 
> **What is not needed.** No registry, no bootstrap of existing items, no reconciliation and no reveal row written later
> than the display it accounts, so no new same-second ordering. LS5 changes no rule: the lesson's accounting already means
> "every item on its LOs"; LS5 makes the inventory that rule reads complete. **No migration, no algorithm tag, no fence
> triggers.**
> 
> **What remains, pre-existing and ledgered (main's behaviour):** an item written or edited between steps is in the next
> step's inventory, not in a display already written; so an item created or changed after a display is not accounted
> against it (UX-116's remaining form). A step's first reveal row can fall in the same second as an attempt committed just
> before the step took the lock, which historical inclusive-timestamp readers may count (main allows the same: an attempt,
> then a turn, in one second).
> 
> **Could it fail?** LS5's step 0 checks two things and keeps the smallest registry only for a case it finds: every item
> writer can take the shared lock before its other locks (an in-transaction writer would be the concrete exception), and
> every way an item becomes servable to a context goes through a writer or an adoption that takes it. None is known to fail
> at the base commit.
> 
> Cost: an item write waits up to the remainder of one step (a background job's commit lands after it; the post-attempt
> worker's other jobs queue behind a waiting one); a foreground save is refused during a step; an admission can be refused
> while a file is being saved; a vault load per step, measured.
> 

## Design review of revision 5 (2026-12-08: "build after these changes"), and how each finding was settled

The review endorsed reconciliation over writer exclusion and proposed a simpler form, adopted as written: one step-owned
inventory, read from the files at admission (never the sidecar context's snapshot, never written into the context or the
database), each entry holding path, digest, parsed item and status from the same bytes, refreshed once at each display and
accounting boundary and passed as one fixed view through that boundary's guards and reveal transaction. The spec's §9 and
§13.7 were rewritten again; §9.4 is the reviewer's boundary table, checked against the code.

| # | Finding | Settled by |
|---|---|---|
| 1 | Hashes must stay attached to the parsed revision (A→B→A: a context holding B with A's digest) | the cache is the step's own and starts from disk, so no other map mutation can pair a digest with another revision; parsing (the round-trip fallback included) reads the buffered text, and a settlement re-read returns its own digest with its own item (§9.3); the A→B→A case is a test (LS5-2) |
| 2 | Mid-save is not detectable by parse failure; admission completeness differed between fresh and copied snapshots | settlement per entry (`current`, `invalid` when two reads agree, `unsettled`), the same at every admission, an entry with no previous revision included; one bound for the whole admission (`admission_wait`); LearnLoop's item writes made atomic (`upsert_practice_item` → `write_yaml_atomic`; `write_yaml`'s other callers, learning objects, concepts, goals, source sets, configuration, are outside the inventory and unchanged); a valid prefix by an outside tool is outside the guarantee, ledgered UX-126 (§9.3, §9.8) |
| 3 | No inventory model; the duplicate claim was wrong | path-to-id ownership; the item map built in the loader's order so a duplicate id resolves to the last file, as `load_vault` does; retained revisions (deleted, id replaced, invalidated) guard and account but are never candidates; recovery restores them (§9.3); tests in LS5-8 |
| 4 | A served probe's changed question was redisplayed unaccounted | the smaller fix: `probe_served` records the question it displayed; a served probe shown again and the feed show it (legacy rows fall back to the item); "display" defined as a newly committed display event, redisplay accounts nothing (§9.2, §9.7) |
| 5 | The reload list was direct only | minting passes the step's vault and adds the minted item; topic creation keeps its writer's reads under the vault lock, returns what it created, and its state sync is scoped to learning objects; `_close_te2` reads the created topic's file; a refresh mutates neither the context nor `practice_item_state` (§9.6; LS5-8, LS5-9) |
| 6 | Exactness needs a per-file boundary; the mtime shortcut is not exact | exactness stated per file's observed revision, enumeration and read races in the residual, no mtime shortcut, no time bound promised (§9.3, §9.8) |
| 7 | The admission refusal's outbox outcome | `vault_unsettled`, no model request and no lesson effect; on the synchronous path the read precedes the outbox write, so no row and the same request id may be resent, the screen keeping the words in its not-sent store; in LS7 the row exists and becomes `returned(vault_unsettled)` with its words, resent under a new id (§9.3, LS5-7) |
| 8 | The harm overstated | §9.1 says the omission can yield false cold evidence where the other protections (the topic-wide reveal check, a probe's comparison with taught text) do not catch it; recorded snapshots are written by presentation, scheduling and the feature audit; `shown_vault_items` matches questions, not answers; LS5 adds no retrospective reveal mechanism |

Owner decisions, with the reviewer's qualified recommendations (spec §17): Q2 yes, phrased as no additional item-writer
exclusion, lesson-row locking kept; Q6 ledger, with enumeration and read-to-commit races included and no time bound; Q13
carry on after genuine read uncertainty, never treating a successful partial parse as completion; Q14 refuse an incomplete
admission, the same for every admission, bounded once, naming the file and keeping words and outbox state.

Added: `docs/reviews/measure-later.md` item 10 (the refresh's cost on a real vault); ledger UX-126.

## Built (revision 5 as amended), commit `a8083544d2`

| Piece | Where |
|---|---|
| The step-owned inventory: entries of path, digest, item and status parsed from one read (`read_yaml_text`, the loader's item parser with a reader over the buffered text); per-entry settlement; admission bounded once by the lesson lock's admission wait; refresh with the loader's own retry allowance; the item map in the loader's order; retained revisions; `StepVault` (the host's vault for everything but items, with copies of the maps the step changes) | `src/learnloop/teacher/inventory.py` (new); `vault/yaml_io.py` `read_yaml_text`; `vault/loader.py` `load_learning_object_file`, `load_concepts_file` |
| Admission: `take_turn` and `open_lesson` read the inventory under the lesson lock **before** the input is written; `vault_unsettled` (words *One of your files is being saved; try again in a moment.*, `details.files`, `retry: repeat`, retryable at the sidecar); a writing `lesson.view` that cannot settle shows the read-only view | `teacher/service.py` `_step_vault`, `take_turn`, `open_lesson`, `view_lesson`; `learnloop_sidecar/handlers/lesson.py` |
| Boundaries: `_call_teacher` (after the answer returns, before `key_sets`; one view through guards and the accepted turn's reveal rows), `_visual`, `_display_account` (feedback; a caller's own view when it passes one), `probes.serve` (first serve) and `probes.record_answer` (feedback, also from `finish_recorded`), `_close`, `write_partial_receipt`, `displays.screen_exposure` / `screen_inputs` | `teacher/service.py`, `probes.py`, `displays.py` |
| Retained revisions in the key guard and in reveal accounting, never in the item map | `teacher/guards.py` `key_sets`; `service._record_reveals` |
| The 13 direct reloads replaced (items from the inventory; created topics read from their own files; `_close_te2` reads the added topic's file) | `service.py`, `topics.py`, `displays.py`, `probes.py` |
| Indirect loads: minting passes the step's vault and returns the item it wrote (added to the inventory); `create_goal_lo`'s state sync reconciles learning objects only (`sync_vault_state(practice_items=False)`) | `teacher/checks.py`, `goals/goal_lo.py`, `substrate/state_sync.py` |
| Atomic item writes | `vault/writer.py` `upsert_practice_item` → `write_yaml_atomic` |
| A served probe's question recorded on `probe_served` (`question`); shown again, in the feed and in the generated-check screen from that row (older rows fall back to the item) | `probes.py` `serve`, `served_question`; `service._te2_feed_entry`; `displays.screen_inputs` |
| Desktop: `vault_unsettled` joins LS2's *not sent* path with its own words | `screens/LessonView.tsx`, `screens/lessonRecovery.ts` |

### Decisions while building (small clarifications)

1. On the synchronous path the inventory is read before the outbox write, so a refused admission leaves no row and the same request id may be sent again (the spec's §9.3 contract); the desktop keeps the words in its not-sent store.
2. Retained revisions feed the key guard and reveal accounting; question-match identities (`shown_vault_items`) and every candidate selection read the item map only.
3. `with_learning_objects` also re-reads `concepts.yaml`, since a topic's creation writes its concept beside its learning object.
4. Outside a step, `write_partial_receipt` and the screen keep main's rule of reading again only when an item they need is missing, now with an item-only read instead of a whole-vault load; inside a step they always refresh.
5. The refusal's words avoid "vault" (the desktop's plain-words list); the spec's §9.3 and Q14 carry the new words.
6. Probe grading still reads the item as the answer finds it (unchanged from main); only the displayed question is pinned.
7. One existing test changed meaning: `tests/test_teacher_te8a_serve_screen.py::test_a_served_probe_whose_item_cannot_be_read_back_fails_the_screen_closed` now runs for a legacy row (no recorded question: still fails closed) and a recorded one (screened on the recorded question: not unrecoverable).

### Invariants and their tests (`tests/test_lesson_steps_ls5.py`; helpers `tests/lesson_steps_ls5_helpers.py`)

"Mutation" is the mechanism removed in the finished tree, one at a time, by a script that restores each file byte for byte (the tree's diff hash compared after the runs).

| Invariant | Test | Kind | Seen failing under mutation |
|---|---|---|---|
| LS5-1 | `test_ls5_1_an_item_written_by_another_process_during_the_teachers_request_is_guarded_and_accounted` (a child process writes the item inside the teacher double's request; the turn stating its key is withheld, the next one's overlap writes its row) | subprocess | yes: `_call_teacher`'s boundary removed; also the step trusting the host map |
| LS5-2 | `test_ls5_2_an_item_written_before_the_step_and_not_adopted_by_the_host_is_guarded`; `test_ls5_2_a_host_map_holding_another_revision_than_the_file_does_not_leak_into_the_step` (A→B→A) | subprocess; default | yes: the step trusting the host map (admission and refresh disabled) fails both; the host's map mutated in place fails the first |
| LS5-3 | `test_ls5_3_an_item_edited_by_another_process_is_guarded_by_its_new_revision[before, during]`; `test_ls5_3_an_edited_items_old_key_stays_guarded_only_through_a_recorded_snapshot[recorded, not recorded]` | subprocess; default | yes for the first (host map trusted fails both; the answer boundary removed fails `during`); the old-key test pins what the key book already did (no LS5 mechanism; not mutated) |
| LS5-4 | `test_ls5_4_a_writing_views_first_serve_accounts_another_processs_item_written_before_it`; `test_ls5_4_a_served_probe_is_shown_again_and_in_the_feed_with_the_question_its_first_serve_displayed` | subprocess; default | yes: serve without its refresh and view without admission fails the first; the pin removed from `serve`, and separately from the feed, fails the second. The recovered-feedback case (`finish_recorded`) has no test of its own (its boundary is `record_answer`'s, shared with an answer) |
| LS5-5 | `test_ls5_5_an_item_write_does_not_depend_on_the_lesson_lock` (a real holder process; no `acquire` call; the write completes while the lock is held) | default (regression pin of an absent gate) | yes: a shared acquire added to the writer |
| LS5-6 | `test_ls5_6_every_guard_and_reveal_reader_reads_a_boundarys_view` (static); `test_ls5_6_each_teacher_answers_guards_and_reveal_rows_read_one_view_refreshed_after_it_returned` (behavioural: refresh, guard and reveal generations recorded) | static; default | yes: `_visual`'s boundary removed fails the static test; `_call_teacher`'s boundary removed fails both |
| LS5-7 | `test_ls5_7_an_item_file_that_keeps_changing_refuses_the_admission_with_nothing_written` (whole-database dump compared, no prompt, no outbox row); `test_ls5_7_a_stable_invalid_file_settles_and_the_step_goes_on`; `test_ls5_7_a_file_changing_during_the_step_keeps_its_previous_revision_guarded`; `test_ls5_7_a_file_changing_at_a_refresh_stays_current_in_its_previous_revision`; `test_ls5_7_learnloops_item_writes_replace_the_file_whole`; frontend: `LessonScreen.busy.test.tsx` "LS5: a reply refused because an item file was being saved…" | default + frontend | yes: no refusal; the inventory read moved after the outbox write; an unsettled entry dropped at refresh (fails the "stays current" test; the guarded test still passes through the retained set, by design); `write_yaml` instead of the atomic write; the desktop's `vault_unsettled` branch removed. The stable-invalid test pins settling (not mutated separately) |
| LS5-8 | `test_ls5_8_a_same_size_rewrite_with_its_mtime_restored_is_seen`; `…_a_settling_reread_records_its_own_digest_with_its_own_item`; `…_a_duplicate_id_resolves_as_the_loader_resolves_it`; `…_deleted_replaced_and_invalidated_items_are_retained_never_candidates_and_recover`; `…_a_retained_revision_is_accounted_by_a_later_display`; `…_a_refresh_changes_neither_the_hosts_map_nor_item_state` | default | yes: an mtime comparison for known files; parsing that re-opens the file; first duplicate wins; no retained set; retained keys left out of the guard; retained items left out of accounting; the host's map mutated in place. The item-state half pins behaviour (a refresh never synced state) |
| LS5-9 | `test_ls5_9_a_step_that_completes_a_topic_mints_a_check_and_closes_never_reloads_the_vault` (opening, reply, topic Add, check, answer and Close under `vault_loads_forbidden`, topic creation's own writer reads allowed); `test_ls5_9_a_topics_creation_reconciles_no_item_state` | default | yes: a load put back in `_close`; minting without the step's vault; topic creation's sync reconciling items |

21 Python mutations and one frontend mutation, each failing at least one named test; each file restored and the diff hash checked.

### Refresh cost, measured on synthetic vaults

A scratch script outside the checkout (`env -i`, an isolated home and config directory, fakes only): the teacher test vault plus N synthetic items (about 800 bytes each), five runs, medians.

| Item files | Bytes | Admission read (parse every item) | Refresh, nothing changed |
|---|---|---|---|
| 524 | 0.4 MB | 42 ms | 4 ms |
| 2,024 | 1.6 MB | 290 ms | 14 ms |
| 10,024 | 8.1 MB | 1,498 ms | 74 ms |

**Cold cache: not measured.** Dropping the page cache needs privileges; a per-file `posix_fadvise(DONTNEED)` before each pass changed nothing measurable (40 / 309 / 1,497 ms admission, 3 / 14 / 73 ms refresh), so either the eviction did not take effect on this filesystem or the disk is fast enough to hide it; directory metadata stayed cached either way. The admission cost is dominated by parsing every item; it is paid by every synchronous `lesson.turn`, every opening and every writing `lesson.view`. A content-addressed parse cache (an item parsed once per digest and facet-alias map, reused by later admissions in the process) would bring admission near the refresh's cost without trusting any host map; it is not built (the review asked for no incremental mechanism before a real-vault measurement) and is named in `docs/reviews/measure-later.md` item 10.

### Commands run, and counts

All Python runs in a 5 GB scope at `-n 2`, one run at a time, at most 30 files each; vitest at 2 workers in a 5 GB scope.

- `tests/test_lesson_steps_ls5.py` alone during building, then with the LS2 census: 34 passed in the default lane, 34 with `--durable-sqlite`, 34 with `--fresh-connections`.
- Every `tests/test_teacher_*.py` and `tests/test_lesson_*.py` file (82 files, three runs): 388 + 303 + 200 passed, 1 failed (the serve-screen case above, updated), then that file again: 22 passed.
- The structural and adjacent set (identity pins, structure ratchets, test layout, architecture, facet authority ×3, SQLite file copies, public-tip guards, state sync ×2, vault writer, YAML fast read, item authoring ×2, probe dialogue, probe remint, deliverable scope, path and RPCs, learner text gaps ×2, desktop RPC contract, mobile allowlist, label writers): 1,106 passed, 1 failed (architecture: a private loader import from the inventory; fixed with `load_concepts_file`), then architecture, LS5 and structure ratchets: 46 passed. Identity pins unchanged.
- Item writers' own tests (exercise authoring, measurement corrections, probe instance generation, Reader quick check ×2, teach-back ×3, follow-up generate e2e, journey, two Codex reviews, reserved-only, next matrix, batch-5 lesson): 355 passed.
- The mutation runs above.
- `uv run ruff check` clean; `uv run lint-imports --no-cache`: 56 kept, 0 broken; `npm run typecheck` clean; vitest: the 19 lesson and copy files, 557 passed; the source-scanning files (shell chrome, keymap, classic-is-base, inspector plain words, held notice), 34 passed.

Not run: the landing gate, the full vitest suite, `cargo check` (no Rust change), a real window, a cold-cache or real-vault measurement.

## Review and fix round (2026-12-08: "land after fixes", two blockers)

The review judged the step-owned inventory the right architecture and confirmed the design fixes, with the gaps below.
Each fix has a test seen failing first: by a mutation that puts the old behaviour back, run one at a time and restored
byte for byte, or (5, frontend) against the tip before the fix.

| # | Finding | Fix | Test (seen failing) |
|---|---|---|---|
| 1 (blocker) | Probe feedback was screened and accounted on the view read before the grader request; the inline check's screening ran before its accounting's refresh | Both feedback paths read one view **after** the grader returns (`shown`), used for screening, accounting and (checks) the reference's candidates. Grading and the attempt's application read `IV.pinned(...)`, a copy of the items read before grading, since `apply_attempt` resolves the item through the vault it is given | `test_ls5_1_an_item_published_while_the_check_grader_waits_is_accounted_by_the_feedback_stating_its_answer`, `…_probe_grader_waits…` (a child writes an item inside the grader; the feedback states its answer; its reveal row is required): yes, the feedback read on the graded view fails each. `test_ls5_7_an_answer_is_graded_and_applied_against_the_item_as_it_was_when_grading_began`: yes, without the pin |
| 2 (blocker) | A recorded probe question let the generated-check screen skip the probe's solution and lineage when its item was gone | `screen_inputs` marks a served probe whose item its caller's view cannot hold `unrecoverable` whether or not the question is recorded; the recorded question is still what its texts carry | `tests/test_teacher_te8a_serve_screen.py::test_a_served_probes_recorded_question_never_stands_in_for_its_solution_and_lineage[same_solution, shared_lineage]` (refused while the item is there; fail closed when it is gone) and `test_a_served_probe_whose_item_cannot_be_read_back_fails_the_screen_closed[True, False]` (the case the previous round had turned into a pass): yes, the bypass put back fails three of the four |
| 3 | Standalone receipts and screens trusted the host snapshot whenever the ids existed; `_forecast` and the post-grading allocation had no boundary | `covering` removed. `write_partial_receipt`, `screen_exposure` and `_close` call `IV.at_boundary` unconditionally (outside a step a fresh item-only read every time); `_forecast` refreshes once and passes that view through `_lesson_shown` and `cold_reference`; `_answer_check` uses its post-grading view; `screen_inputs` reads its caller's view and never reloads; `_visual` refreshes before its branch | `test_ls5_8_a_candidate_deleted_before_a_desktop_partial_receipt_is_not_committed` (the host still holds the deleted items): yes, the receipt reading the host. The static and behavioural boundary tests below: yes, for the receipt, the screen (static), the forecast and the close |
| 4 | The inventory's folders came from the subject map, which keeps one folder per subject id | `loader.subject_directories(root)`: every folder under `subjects/` with a valid `subject.md`, in the loader's order | `test_ls5_8_items_in_two_folders_declaring_one_subject_are_all_in_the_inventory` (equal to `load_vault`'s map, duplicate id across folders included): yes, folders from the subject map |
| 5 | A retry of an input the outbox holds pending, refused `vault_unsettled`, was shown as "not sent" and discarded locally only | The screen treats `lesson_busy`, `lessons_unavailable` and `vault_unsettled` as not sent only when the refusal reports `input: null`; a pending input takes the general path and keeps its durable Discard | `LessonScreen.inputs.test.tsx` "LS5: a pending reply whose retry meets a file being saved stays pending, and Discard lets the outbox row go": yes, without the `input == null` condition. Backend: `test_ls5_8_a_pending_inputs_retry_refused_unsettled_stays_pending_and_its_discard_releases_it` pins that the refusal reports `pending` and leaves the row and its words (it held before; no backend change) |
| (a) | Every view paid the admission read | `view_lesson` reads the lesson first and admits only when the view will account something (`_view_accounts`) | `test_ls5_9_views_that_account_nothing_skip_the_item_read`: yes, with every view admitting |
| (b) | The admission bound was checked only after a whole retry sweep | Checked before each pause and before each re-read; no pause after a first scan that used it up | `test_ls5_7_the_admission_bound_covers_the_whole_effort`: yes, with the old loop (one pause) |
| (c) | The atomic write could change an item file's mode | `write_yaml_atomic` gives the replacement the existing file's mode bits | `test_ls5_7_an_item_written_whole_keeps_its_files_mode`: yes, without the chmod |
| (d) | The static boundary test checked lexical presence only; the behavioural test covered teacher answers only | Static: every reader (and `_lesson_shown`) must be dominated by an unconditional `at_boundary` in the same function, and each feedback's accounting must read a view assigned from a refresh after `grade_answer`. Behavioural (`test_ls5_6_every_boundary_reads_a_view_refreshed_on_its_own_path_after_the_last_answer`): every guard and reveal read of a teacher answer, a check's feedback and allocation, a close after the teacher, a probe's serve and feedback, and a desktop partial receipt must read a step or item-only view whose latest boundary came after the last model answer and was made by the innermost boundary owner on the read's own call path | the mutations of 1 and 3 and a close without its boundary each fail at least one of them; the screen's boundary is checked statically only |
| (e) | Stage and revision ids in new comments and docstrings | Removed from the new tests' section labels and docstrings and from the serve-screen test; test function names keep the invariant ids | (wording) |

**Which requests still pay the admission read:** every `lesson.turn` action (Close included) and every opening, once
each, plus one refresh at each boundary they cross; a writing `lesson.view` only when it will account something (an
interrupted turn's effects, a ready question's first serve, a served question whose recorded answer's result is owed).
Not: a closed lesson's view, a view with nothing owed (a question still being prepared, a plain look), a view refused the
lock (read-only), the lesson lists. Outside a step every desktop partial receipt and every generated-check screen pays an
item-only read (no parse cache yet; measure-later item 10).

Decision 4 of "Decisions while building" (outside a step, read again only when a needed item is missing) is withdrawn by
fix 3. The spec's §9.3 (folders), §9.4 (the feedback, allocation, receipt/screen and writing-view rows) and §9.7 (the
screen still needs the item) were corrected where the table was wrong.

**Counts.** In a 5 GB scope at `-n 2`, one run at a time: the LS5 file with the serve-screen file, the census, structure
ratchets, SQLite file copies, identity pins, architecture and test layout: 469 passed; the LS5 file alone with
`--durable-sqlite` and with `--fresh-connections`: 35 and 35; all 82 teacher and lesson files in three runs: 398 + 303 +
204 passed; the structural and adjacent set (20 files): 1,064 passed, 2 failed (a new private-attribute patch site and a
`shutil` copy in the new tests, both removed; then those files again: 39 passed); 12 round mutations (backend) and 1 frontend
mutation, and the earlier mutations re-run where the tests changed. `ruff` clean, `lint-imports` 56 kept, `npm run typecheck` clean, vitest over the 19
lesson and copy files: 558 passed. Not run: the landing gate, the full vitest suite, `cargo check`, a real window.

## Second review and fix round (2026-12-08: "land after two fixes"), commit `872a16057a`

The verification review confirmed the five implementation findings fixed and found no grading-pin or selection defect.
Two consequences of the first fix round, and four small notes, were fixed. Each test was seen failing by a mutation
that puts the old behaviour back (one at a time, files restored and the diff hash checked).

| # | Finding | Fix | Test (seen failing) |
|---|---|---|---|
| 1 | Failing closed on a served probe's missing item recorded terminal `exposed` at serve or `missing` at close, for every generated candidate of that lesson, and restoring the item did not revive them | An unrecoverable screen decides nothing: no screen row (the rows are one per turn and append-only, so an unrecoverable row would block a later passing one at the same turn), no exposure, no missing check. At serve the check stays unserved and every serving build on or after its date queues its screen again. At the close, or when its job screens a closed lesson's written question, the question stays written and undecided; the serving build re-queues its job (`lesson_delayed_serve._undecided_closed_due`, lessons opened at the open-lessons tag) and the job screens a written question even after its date, reading the close's recorded screen inputs against the items as they are then (an id the close could not read counts as unrecoverable only while it still cannot be read) | `tests/test_teacher_te8a_serve_screen.py::test_a_served_probe_whose_item_cannot_be_read_back_leaves_the_check_unserved_and_screened_again[False, True]` (deletion: nothing recorded; restoration: passes), `test_a_check_the_probes_solution_gives_away_is_still_refused_once_the_probes_item_is_back`, `test_a_closed_lessons_check_its_close_could_not_compare_is_screened_again_at_serve[on its date, three days after]`: yes, the terminal outcome put back fails all; the close's frozen unrecoverable list kept, the serving build not re-queuing, and the past-date refusal kept each fail the close test |
| 2 | Standalone boundary reads held SQLite's writer while parsing every item file (a desktop partial receipt in Today's first plan request; the generated-check screen in its worker) | `write_partial_receipt` checks whether a receipt is owed without a write transaction, reads the items, then re-reads everything that decides the receipt inside its transaction; the screen job reads the items before its transaction and hands them to `screen_exposure`, which no longer reads files; the closed lesson's job also reads before its screen's transaction | `tests/test_lesson_steps_ls5.py::test_ls5_7_standalone_boundary_reads_happen_outside_the_write_transaction` (every item read records whether the repository is inside `atomic()`): yes, with either read moved back inside |
| note | The admission bound's description; no test of expiry between retry entries | The docstring states the bound exactly (checked before each pause and each re-read; the first scan always completes and a read is never interrupted, so the effort can exceed the bound by one scan and one file read) | `test_ls5_7_the_admission_bound_is_checked_between_retry_entries`: yes, without the per-entry check |
| note | The mode test could pass under a restrictive umask | It sets umask `022` itself | `test_ls5_7_an_item_written_whole_keeps_its_files_mode`: yes, without the chmod |
| note | The behavioural boundary test did not observe the views given to `reserved_book` and `cold_reference` | It does now (the returned view's redisplay screen, which shows committed text and accounts nothing, is excepted); and a reserved question published while the grader waits must suppress the feedback quoting it | `test_ls5_1_a_reserved_question_published_while_the_grader_waits_suppresses_the_feedback_quoting_it`: yes, with the feedback screened on the graded view |

**What this can still cost in cold checks, and when.** Only generated delayed checks of a lesson that served a quick
question, and only while that question's item file cannot be read:

- Temporarily (an outside editor's save, a sync client mid-copy): the check waits for the next serving build on or after
  its date, or its next queued job; nothing is lost.
- Deleted for good: every generated cold check of that lesson stays unserved for good, and each serving build re-queues
  their screen jobs (an item-only read each). Vault-item checks of the same lesson are unaffected (they are never screened
  this way), as are lessons that served no quick question. Ledgered as UX-127; how often it happens is measure-later item
  11. Below the open-lessons tag nothing changed (a written question whose job runs after its date is still missing).

**What used the memory.** Measured one file at a time in a single process, largest resident set: the LS5 file 169 MB,
the serve-screen file 156 MB, `test_lesson_steps_ls4_faults.py` 896 MB, `test_identity_pins.py` 813 MB,
`test_lesson_steps_ls2_census.py` 1,238 MB and `test_architecture.py` 1,570 MB. The last two build whole-source
import or call graphs (both existed before this stage). When `-n 2` placed them in one run, each worker could reach
about 2.5 GB. In this round the census and the architecture test each ran alone, and the LS5 tests stay small (their
static check parses only the teacher modules).

**Counts.** In a 5 GB scope, `-n 2`, one run at a time:
- the LS5 file and the 22 delayed-check files (te6, te8a, sealed census, rebuild, partial-receipt migration): 191 passed;
- the other teacher and lesson files in three runs: 391, 306 and 29 passed, the census included in the last;
- `test_architecture.py` alone: 18 passed;
- the structural and adjacent set (identity pins, structure ratchets, test layout, SQLite copies, public-tip guards,
  state sync, vault writer, YAML, deliverable scope, desktop RPC contract, mobile allowlist, follow-up journey and e2e,
  probe dialogue, item authoring, teach-back): 993 passed;
- the LS5 and serve-screen files with `--durable-sqlite` and with `--fresh-connections`: 65 and 65.

A first run failed once: `test_teacher_carried_questions.py::test_the_router_reaches_no_carried_question_through_any_import`
caught a scheduling module importing the teacher package. The check now lives in `scheduling.lesson_delayed_serve`,
and that file passes. Nine mutations were run this round. `ruff` is clean and `lint-imports` keeps 56 contracts. No
frontend change this round. Not run: the landing gate, the full vitest suite, `cargo check`.
