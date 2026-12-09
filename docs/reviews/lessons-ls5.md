# Lesson steps in the background, LS5: a complete inventory (step 0 only, stopped)

Branch `lessons/ls5`, from `origin/main` at `59f22d8715` (LS0, LS1, LS1b, LS2, LS3 and LS4 landed). The design is
[spec_lesson_steps_background_v1.md](../specs/spec_lesson_steps_background_v1.md) (revision 4): §9 (a complete
inventory), §13.7 (LS5), §7.2 and §7.3 (the lock's takers and order), §6.1 (what is not held), §19 ("could not
determine"). **Nothing was built.** The stage's step 0 is the inventory below: every item writer in `src/` and every
way a vault snapshot is adopted, with file and function. It found writers that cannot take the shared lesson lock in
the order §7.3 requires, writers on request threads inside flows §6.1 promises are not held, and a vault open that can
neither wait nor keep a previous snapshot. The brief says to stop there and report options, so this record ends with
them. No source file, test, migration, tag, identity pin or golden changed.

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

## 5. Options (for the orchestrator and the owner)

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
   fingerprint that could stand in for it.

## Not done, and why

Everything of §13.7 beyond the inventory: no lock taken by any writer, no adoption change, no admission order, no
snapshot updates, no tests, no frontend change. No ledger row was added: F1 to F5 are design findings for this stage, not
defects on main (main has no lock to violate). Not run: any test (nothing changed in code), the reference generators (no
source change; the generators' inputs are unchanged).
