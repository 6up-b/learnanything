# Course setup v1: a goal, one course, graded work and a practice exam

**Status:** draft for owner decisions, 2026-12-01. Specification only; no implementation claimed. Code checked at `a45c878b27` on `docs/ux-stage-specs`. Stage names CS0–CS9 below are proposed landings, not completed work.

**What this is.** The spec-first fix stage named “Course setup, graded work and the practice exam” in `docs/reviews/refactor-status.md`. It closes P3, F8 and F22, including the later audits' P13, P16's course membership, P17 and F46. A learner can begin with an aim, gather a course's materials, enter previously graded work, and sit a stored paper. An existing goal can acquire a held-out exam. These are different uses of assessment material and must remain distinguishable.

**Sources and dependencies.** Read with all three `docs/reviews/ux-journey-audit*.md` parts, `docs/reviews/ux-journey-audit-criteria.md`, and the “UX journey audit: fix stages” and “Second audit” sections of `docs/reviews/refactor-status.md`. Architecture entry: `docs/learnloop-architecture-vault/Home.md`; relevant linked notes are `Concepts/Goals and Certification.md`, `Workflows/Goals Exams and Certification Workflow.md`, `Examples/Goal and Exam Session.md`, `Architecture/Content Pipeline.md`, `Workflows/Import Canonical Sources.md`, `Concepts/Scheduling and Selection.md`, and the module references for `goals/exam_seeding`, `daily_plan` and `source_retrieval/vault_notes` under that vault's `Reference/Modules/learnloop/`.

The house form is `spec_reader_workbench_v2.md` and `spec_teacher_v2.md`. `spec_goals_place_v1.md` owns the all-goals surface and general edits; this spec owns course identity and assessment intake. Existing goal contracts, source protection, durable ingest jobs, attempt application and replay are prerequisites, not replacement projects. Reserve actual migration numbers and immediate-successor algorithm tags at landing under `docs/algorithm-change-playbook.md`.

---

## 0. The design on one page

1. First run keeps Add and gains **What do you want to learn?** The same goal editor opens from Today, Goals and the Reader. A return to a saved goal edits its id instead of making another goal.
2. A course is the learner's grouping of materials and goals. New materials use its existing subject for authoring. Attaching older material preserves its original subject, source, reading and attempt identities.
3. **Add graded work** accepts a paper or homework, the date it was done, and per-question grades. The learner sees and can correct question-to-topic matches before results affect learning state. A total grade alone remains a saved record; it is not spread across invented question outcomes.
4. A stored paper offers **Sit it** and **Add solutions**. Its questions and solutions are kept out of ordinary reading, search previews, the companion, pads' model context and question generation. Only the selected question opens inside the sitting; solutions open after the learner finishes.
5. **Practice exam** from a goal uses the existing unseen-item pool. It offers setup even when the pool is absent, instead of disappearing. A stored paper already seen by the learner is practice, never a fresh held-out measurement.
6. A date helps plan learning. Passing it, finishing a paper or closing a goal does not end the LearnLoop habit or erase ordinary review.

## 1. Owner direction and limits

- Frictionless defaults; the workings under **why?** or **details**. No tokens, subject ids, weights, margins, matching cutoffs, evidence discounts or target-recall sliders on the learner path. New statistical parameters are learned, with documented seeded priors; no hand-set routing or readiness thresholds.
- No new kill switch. Revert display work; reverse activated semantic changes only through the playbook's successor or restore procedure.
- Forecasts say **forecast**. Reading, help, a reported grade and a model's judgment are never labelled demonstrated on your own. Keep untested, assumed known, worked with help and demonstrated on your own distinct.
- Use **companion**, **pad**, **saved question**, **cold check** in learner copy. Internal identifiers below are engineering contracts, not labels.
- The desktop sidecar does the work. A phone is an alternative frontend to the same registry, jobs and state. It does not run another ingest, matching, grading or scheduling pipeline.
- No persona selector, curriculum marketplace, project checklist, notes-folder/deck importer, course quota, daily-budget split or new forecast model here. Those exceed this stage; P5/F29's allocation belongs to the separate load stage. Single Markdown files and lecture transcripts remain existing source inputs. A pad is not silently a source or submitted work.

## 2. What exists, and what must be built

Paths below are repository-relative. Named functions are the citation anchors; audit line numbers describe older commits.

| Area | Exists today, sometimes hard to find | Missing in this stage |
|---|---|---|
| Goals | `src/learnloop_sidecar/handlers/goals.py`: `goals_list`, `create_goal`, `update_goal_status`, `update_goal_intent`; `apps/learnloop-tauri/src/components/GoalWizard.tsx`. `create_goal` normally refuses unresolved scope but explicitly permits stated intent with `allow_empty_scope`. | A goal-first front door; one editor with saved identity and recovery; course attachment. |
| Goal in words | `src/learnloop_sidecar/handlers/deliverables.py`: `curriculum.create_deliverable`, `curriculum.set_scope`, `curriculum.scope_decide`; `src/learnloop/source_retrieval/deliverables.py`: journalled creation, scope inputs and resolution. This route already creates a goal before measurable topics exist. | Use outside the Reader; distinguish “source preparing”, “matching unavailable”, “needs a match” and “material absent”; reconcile later book topics with learner-created ones. |
| Materials together | `src/learnloop/vault/models.py`: `SourceSet`/`SourceSetMember`; `src/learnloop_sidecar/handlers/ingest.py`: `list_source_sets`, `upsert_source_set`, `build_study_map`; existing collections own source revision, role and unit scope. | A learner course identity linking goals and materials. Collections and subjects exist; the audit's “no course” is about this usable grouping. |
| Ordinary Add | `src/learnloop/content/pipeline/add_source.py`: `AddSourceOptions`, `ensure_subject`, `auto_study_map`; Add chooses a subject from source identity/title and can create one. `apps/learnloop-tauri/src/components/AddSource.tsx`. | Carry explicit course/subject context through the durable job. The current `AddSourceOptions` has no course field. |
| Stored past paper | `AddSourceOptions.problem_set` disables the Reader and skips automatic study-map building in `add_source.py`; its Library notice exists. | This option alone does **not** mark a protected held-out exam, parse questions for a sitting, attach a key or offer Sit it. Reader-off is not a protection policy. |
| Historical grades | `src/learnloop/cli/app.py`: `ingest-exam`, `seed-exam-attempts`; `src/learnloop/content/pipeline/import_jobs.py`: `exam_ingest`; `src/learnloop/goals/exam_seeding.py`: parse, dry run, discounted `exam_evidence`, idempotent retry and rebuild. | Desktop entry; one-work identity rather than matching all `exam_q:<n>` items in a subject; mapping review, saved drafts, homework provenance and corrections. |
| Held-out exams | `src/learnloop/goals/exam_pool.py`: unseen/servable candidate filtering, reservation and withdrawal; `src/learnloop/goals/exam_session.py`: prediction freeze, resumable sitting, deferred effects and finish. `src/learnloop_sidecar/handlers/exams.py`, `apps/learnloop-tauri/src/screens/ExamScreen.tsx`. | Enable an exam on an existing goal; visible absent/insufficient states; stored-paper administration is a separate missing input path. |
| Protection | `src/learnloop/content/sources/exam_material.py`: shared assessment/held-out predicates, extraction-bound marks, fail-closed ambiguous readings and exposure exclusion. | Apply protection before any new assessment intake is eligible for ordinary retrieval or models; protect a separate solutions file too. |
| Plan and load | `src/learnloop/daily_plan/admission.py` estimates projected review load; `estimates.py` uses duration evidence; `objective_inputs.py:_goal_uses` reads active goals and keeps undated uses after a date passes. | Only consume/invalidate these existing views here. Course-aware allocation and steerable load remain another stage. |
| Notes | `src/learnloop/ingest/source_kinds.py` accepts individual text/Markdown files; `apps/learnloop-tauri/src/components/useSourceFileDrop.ts` uses file-only pickers. `src/learnloop/source_retrieval/vault_notes.py` reads vault annotations and captures with protection. | No folder, vault or flashcard importer is supplied by course setup. Do not promise one. |

## 3. What the learner sees, step by step

### 3.1 Start with an aim, with or without a file (P3; beginner-2, student-3)

1. Empty Today and Library show **What do you want to learn?** beside the existing drop/Add path. A learner with files can still start reading immediately.
2. Enter an aim in words. A date and **It's an exam** are optional, in place. Do not require a target percentage, item count or course name to continue.
3. Save the aim immediately with one stable goal id and mutation id. The date is echoed: **Midterm · Dec 9** or **No date**. Resolution runs as a recoverable job; leaving does not lose the aim or submit it again.
4. With no source, offer P3's two short, optional text prompts: **What have you worked on already?** and **What would you like to be able to do?** Omit a prompt already answered in the aim. These are context/claims, never test results. Continue without answering; do not add a survey or require the learner to protect the model.
5. Show what can be established: **Your aim is saved. Add your course materials to connect it to what you'll study.** If teaching is requested, use the existing Teacher entry; a question opens the companion. Do not invent book recommendations or claim a grounded course without sources.
6. Infer a provisional course name from the learner's words, editable with undo. A non-course aim can stay **No course**. Confirm the resulting name quietly, not in a second wizard.
7. Reopen from the saved card or Reader goal band: it carries the same goal id and current text/date. Explicit **New goal** is the only create action after saving. A similar title is not grounds for silently merging two intentional goals (F46).

### 3.2 Gather the student's materials in one course (P16's membership half)

1. **Add reading** on a goal or course carries that context. With one applicable course choose it; with several, show **Add to: Linear algebra ▾** with a sensible preselection and **No course / New course** alternatives. A library with one course still permits unrelated reading; do not silently attach every global Add forever.
2. Textbook, syllabus, lectures and individual notes join the course without renaming their sources. Intake offers **Reading**, **Practice paper**, **Graded work** where assessment use must be explicit. Do not infer that a file is safe to teach from just because it resembles a textbook.
3. New ordinary reading uses the course's default authoring subject. Existing sources attach by id, without copying bytes, moving files, merging subjects or replaying old attempts. Collections remain the authority for teaching/assessment roles and pinned unit scope.
4. The new source opens when readable. A queued import says **Waiting for another source to finish; your file is saved**. Reuse the existing queue/Activity states. Making short imports run beside long builds is UX-54's separate queue work, not a second runner here.
5. Goal topic rows distinguish **In your book · still getting ready**, **In your book · questions being written**, **Ready to practise**, **Match needs a look**, **Matching isn't available right now**, and **Not in your materials yet**. An absent resolution or unavailable embeddings is not proof of absent material (P17/F30).
6. An unmatched phrase first offers the existing-topic match when supported: **Same as “Covariance matrices”?** Default to that match when the resolver supports it, with undo and **Different topic**. If no supported match exists, retain the phrase and offer **Add a topic**. Never merge existing topic identities by string similarity or a new hand-set cutoff.
7. Attaching a reading does not automatically add all its topics to an exam goal. **Use this for my goal** resolves it against the learner's scope; exclusions such as “no proofs” remain visible and correctable. An assessment paper contributes only permitted assessment alignment, never its stems/solutions to teaching context.

### 3.3 Enter graded work (F8 and the owner's graded-work entry)

1. From the course or its goal choose **Add graded work**. Choose exam/homework, a file or existing stored work, and **When did you do it?** A date is necessary before evidence publication; save a draft if unknown. Do not silently use today's date.
2. LearnLoop prepares numbered questions and proposed topic matches through the existing exam ingest machinery, extended to this work's identity. It keeps the paper's wording and printed numbering. A failed parse keeps the source/draft and offers **Try again** or manual entry of a question; no fabricated questions.
3. A row shows the question, proposed topic, **Points earned / Out of**, and optional **Your answer**. Enter reported marks; never ask the learner to fill rubric weights or confidence machinery. A score fraction is stored exactly alongside the original marks. A missing outcome means unknown, not zero. Only an explicit zero is zero.
4. Matches auto-fill. **Change topic** is in the row and remembers the correction. The learner can inspect all matches before pressing **Use these results**; review is available without mandatory row-by-row approvals. A whole-paper total can be kept without per-question evidence, labelled **Overall grade only**.
5. Before publication say **These are results you brought in, not a cold check in LearnLoop.** If work text is supplied, explain the existing possibility of later AI regrading; score-only imports retain reported marks. No new model call is needed merely to record marks.
6. On **Use these results**, show **Saving your results**, then **Updating practice from your earlier work**. Publication is retry-safe and resumes a stopped rebuild. The result lists recorded, already recorded and unmapped rows in details; the main card says what happened and one next step.
7. Return to the saved work and correct a date, mark or mapping through a superseding record. Undo withdraws its effect through the same correction path and replay; it never deletes raw attempts or rewrites their original meaning. Do not send changed marks through the existing duplicate-skip path and claim they were updated.

### 3.4 Sit a stored paper (P13; exam-1)

1. A stored paper card says **Practice paper · Sit it · Add solutions**. No stem, solution snippet, automatic thumbnail OCR or “open in Reader” bypass. A previously unprotected stored import must be prepared and protected before Sit it becomes available.
2. Preparation creates a pinned, ordered set of questions for this paper and links any solutions as assessment-only content. It reports **Preparing your paper** with actual job state, saved partial work and **Try again** on failure. No arbitrary item cap; the paper's own questions define its length.
3. Before starting, say **Answers stay hidden until you finish. This is practice with a stored paper; it isn't a fresh cold check.** Seen status is kept; a claim of not having seen it does not erase recorded exposure. The default is ordinary practice, even when the paper looks new (decision 4).
4. A question opens in the sitting, with its figures and notation; an answer draft is saved. **Submit answer** freezes that answer. **Leave for now** preserves progress and returns to the exact originating card. Reopening resumes the same sitting, order and grading contracts.
5. No per-question feedback or solutions while sitting. Help remains possible as **Leave the sitting for help**: explain first that it becomes practice with help and save/close the sitting. Help uses ordinary teaching sources; it does not change an assessment source's role or send its paper/key to the companion. This is a deliberate transition, not a hidden exam help route.
6. **Finish paper** closes the sitting; unfinished rows are explicitly named as unanswered, not silently recorded as wrong. Default: allow finishing early, with a plain in-place confirmation of unanswered work. It reveals only this finished practice paper's solutions, never another active or held-out paper's material.
7. A separate solutions file is optional. With a ready grader, show a marked result after finish; when only model assessment is available, say **Marked by LearnLoop's model**. With no grader/key, keep answers and offer **Review when grading is available**; no invented score or self-grade promoted to held-out evidence. Results suggest ordinary practice or a lesson through existing entries, never automatic certification.

### 3.5 Set aside a held-out exam for an existing goal (P13)

1. A goal always has a **Practice exam** entry. Before setup it says **Set aside fresh questions** and explains that they will stay out of ordinary practice. Reuse existing default exam size; keep size details optional. This stage introduces no new selection weights or quota.
2. Enable the goal's exam through the shared goal edit writer (§5). Explicit reserve/start uses `reserve_exam_pool`; insufficient material says which coverage is missing without revealing candidate stems, ids, solutions or previews. Offer the existing goal-population job when it can help. A short available exam is labelled with its actual coverage; never imply it covered the whole goal.
3. Status is inspectable before choosing to start. Do not treat `get_exam_status` as a pure read: it currently lazily reserves. New all-goals cards must not call it in bulk and silently quarantine questions for every goal.
4. Start/resume, answer and finish use the existing exam services. Predictions freeze before answers; feedback/evidence effects wait for finish. Exposure withdrawal, duplicate submissions, pending grades and partial finish recovery retain existing semantics.
5. Ready, preparing, not enough fresh questions, grading unavailable, finished and interrupted each have their own line/action. The date window is advisory; early, open-ended and later opt-in remain allowed. Finishing the exam does not complete or expire the goal.

## 4. Protection and evidence contracts

Assessment registration must happen before generic auto-build or retrieval sees a new paper/key. A reader-disabled flag is insufficient. Use the shared predicates in `src/learnloop/content/sources/exam_material.py`, pinned source revision/extraction ids and the existing role authority. Re-extraction does not clear protection; ambiguous marks fail closed. New summaries and editors must also reuse `src/learnloop_sidecar/handlers/goal_lens.py:protection_now` and the domain goal-label protection while a cold administration is open: raw goal sentences or topic labels must not bypass the workbench's masks. Do not add pre-begin topic cues where the current protection policy intentionally shows none.

“Never exposed” means never leaked through ordinary surfaces or non-assessment model context. The selected prompt is administered only through an authorized sitting; its key goes only to the blind assessment grader and authorized finished review. Scope/mapping uses only the assessment alignment the current protection contract permits. Truly held-out source units cannot be turned into ordinary practice by this workflow. If they cannot legally be administered by the stored-paper path, show an unavailable state; do not weaken protection.

| Input or result | Meaning |
|---|---|
| Stated aim, background text, course membership | Intent/organization; no evidence. |
| Reading, pad text, companion help, topic match | Context or assistance; never certification. |
| Imported exam score | Existing discounted historical `exam_evidence`, with imported provenance; never labelled a fresh held-out sitting. |
| Homework grade | Reported outside work, assistance unknown unless recorded; no certification. New source-kind admission must be versioned before it affects projections. |
| Stored-paper sitting | Practice; assistance/exposure preserved. No `exam_attempt` merely because the screen says exam. |
| Goal's unseen held-out sitting | Existing `exam_attempt` admission and terminal-contract checks; only qualifying evidence contributes to Demonstrated. A high score alone is not a blanket ready verdict. |

## 5. Data, RPCs and write ownership

### 5.1 Shared goal mutation foundation (CS0)

CS0 supplies a domain writer reused by both specs. A request carries `mutation_id`, `goal_id` (absent only for explicit create), expected goal revision and confirmed-contract head, and an explicit field patch. Omitted fields stay; `due_at: null` clears the date. A stale revision returns current values and keeps the learner's draft, never silently overwrites them. Creation retries return the original id.

Keep `profile/goals.yaml` as the existing editable goal projection. Reuse the mutation lock and recoverable publication pattern in `source_retrieval/deliverables.py`; add a durable mutation receipt/journal that publishes SQLite and YAML consistently. On a confirmed goal, edits go through `goals/goal_contracts.py:append_successor` (or the authorized-depth path); classify support/evaluation/metadata in the service. Preserve old contract pins, predictions, attempts and assessment contracts. `_mirror_head_to_yaml` only mirrors head fields today: it does not synchronize edited draft fields. CS0 must publish those explicitly and test recovery. Never fill mirror ids by hand.

The writer records before/after goal revision, actor, request id and changed fields; undo is another checked mutation. Scope resolution/corrections, creation, status, intent and exam enabling must converge on this writer rather than leave competing YAML writers. New RPC names below are proposals, not existing endpoints.

CS2's optional background replies persist with the goal's versioned setup inputs and a `background` purpose, separate from scope inclusion/exclusion text. Include them as context in the course-conditioned resolver receipt; do not turn them into topic-creation instructions, placement results or a new mastery observation kind. Reopening setup restores those words. Adding this input to the resolver is part of CS2b's prompt identity and successor, not an unversioned extra model input.

### 5.2 New state

| State | Minimum content and authority | Rebuild role / migration |
|---|---|---|
| `courses`, `course_sources`, `course_goals` | Stable course id/title/default authoring subject; source and goal references with revision. No duplicate role, unit scope, weight or content authority. A goal has at most one primary course in v1; a source may be shared. | Authored `RAW_LEDGER` definitions (retain revisions; do not clear on rebuild); additive migration, no guessed legacy membership. |
| Goal mutation receipts | Idempotency key, expected and resulting revisions, before/after references, publication/recovery identity. | `RECEIPT`; journal/publication lifecycle `WORKFLOW`. Additive migration. |
| Graded-work draft and versions | Work id/kind/course/date, pinned input/key assets, question ids, explicit item-to-topic mapping and original marks/work, import id and supersession. | Draft lifecycle `WORKFLOW`; published immutable inputs/mappings `RAW_LEDGER`; publication/correction receipts `RECEIPT`. Additive migration. |
| Stored-paper sitting | Work revision, frozen question order and contracts, mode, exposure/assistance, answer drafts, immutable submitted answers, grading/finish state. | Sessions/drafts `WORKFLOW`; frozen submitted inputs `RAW_LEDGER`; completion `RECEIPT`. Reuse existing attempt/grade ledgers, not a second mastery store. |
| Homework/source-kind interpretation | Versioned admission provenance and any learned observation-kind offset. Seed from the existing historical-work prior family with a recorded basis; learn against later qualifying cold outcomes. | New persisted meaning: successor; model fit is `DERIVED` with exactly one rebuild owner, raw calibration outcomes retained. No hand-set homework discount. |

`exam_seeding.py:find_exam_items` currently matches question numbers globally or within a subject and refuses duplicates. Extend the domain API to accept an explicit work-scoped ordered item mapping, validated against the pinned work revision. Preserve old CLI behavior and the `(item, exam date)` import identity; do not create synthetic subjects to avoid collisions. Imported rows retain event date and `received_at`; past decisions must not learn of imports before receipt. A retry after partial publication replays affected objects even if every attempt already exists.

The existing seeder allocates a question's score fraction across its rubric criteria and rounds the resulting rubric score. Those are derived bookkeeping values, not the teacher's criterion marks. Retain/display original reported points separately; label any derived breakdown in details. CS4's equivalence gate must preserve that old exam behavior rather than quietly changing evidence precision.

### 5.3 RPC and adapter changes

| Contract | Reuse / change |
|---|---|
| Goal-first create/edit | Extend `curriculum.create_deliverable` with mutation identity and course context; `goal.update` uses CS0 for date/status/intent/exam metadata. Preserve existing compatibility entry points as adapters. |
| `courses.list`, `courses.save`, `courses.attach` | New sidecar handlers over course definitions; explicit source/goal ids and expected revision. Attachment alone does not expand goal scope. |
| Ordinary Add | Extend its options/job payload with course and resolved subject ids. Validate before enqueue and again before publishing; do not consult a changed “current course” midway through a job. |
| Scope | Reuse `curriculum.scope`, `set_scope`, `scope_decide`; add course context, revision binding and typed preparation/matching states. A model result for an older revision cannot publish over a later edit. |
| `graded_work.prepare`, `.view`, `.save`, `.publish`, `.correct` | New durable preparation/publication jobs. View includes proposed/corrected matches and exact marks; publish accepts the reviewed revision and returns a receipt; correction appends and rebuilds. No shelling out to the CLI from a handler. |
| `practice_paper.prepare`, `.start`, `.view`, `.answer`, `.finish` | New work-scoped administration adapters, with per-submission idempotency. Only start/view of the authorized sitting returns its permitted prompt; no key before finish. |
| Held-out goal exam | Reuse `start_exam`, `submit_exam_answer`, `finish_exam`; add explicit enable/reserve through CS0 and a genuinely non-reserving status read for cards. Preserve legacy `get_exam_status` side effects for existing callers until migrated. |

Every public method belongs to `src/learnloop_sidecar/registry.py` via a handler, with DTO/client entries in `apps/learnloop-tauri/src/api/` and Rust passthroughs in `apps/learnloop-tauri/src-tauri/src/commands.rs`. Long work uses the existing durable job host with vault/epoch binding, progress, retry and cancellation at supported boundaries. Invalidate goals, library, path and queue reads after publication; keep already frozen administrations bound to their original revision.

Phone default for this stage: show saved course/goal summaries and **Continue setup on the desktop**; intake and exam administration stay desktop-first (decision 7). Any added phone reads use the same handlers after explicit review of `src/learnloop_mobile/allowlist.py`, path-parameter rejection and response protection. Do not allowlist file-taking desktop methods or cache protected paper text on the phone. Full phone exam UI is not silently part of this build.

## 6. Persisted meaning, tags, migration and undo

An edited goal contract version is distinct from an algorithm tag. Using an existing action with unchanged meaning needs the former as appropriate, not automatically the latter. Changing how scope is resolved, what is protected, which attempts are admitted or what evidence means needs an immediate successor even if old replay looks unchanged.

| Landing | Meaning and version decision |
|---|---|
| CS0 | Idempotent writer/recovery over existing semantics: migration for receipts, no algorithm tag. Any new reinterpretation of existing confirmed-contract edits must be split into a successor before use. |
| CS1 | Course organization and attachment only: additive schema, no algorithm tag; never infer memberships by migrating topic identities. |
| CS2 | Goal-first UI reuses existing intent/claim semantics: no tag. Course-conditioned resolver, later reconciliation and new matching publication behavior: successor with new prompt/receipt identity, future resolutions only. Preserve old resolutions. |
| CS3 | Assessment/key intake protection and scoped question publication change serving/admissibility: successor plus additive work schema. Old reader-off files get no guessed safety marking; assessment preparation is explicit. |
| CS4 | Exam import UI plus explicit-work selector preserves existing selected-row evidence meaning: no tag for that wrapper; additive provenance schema. Golden equivalence with the old unambiguous CLI path is required. |
| CS5 | Homework admission and correction/retraction effects change persisted evidence meaning: successor plus provenance/correction migrations. Old raw imports remain unchanged; affected projections rebuild from immutable versions and correction records. |
| CS6 | Stored-paper practice administration is a new admission path: successor and sitting schema; it cannot claim the held-out exam type. |
| CS7 | Goal exam enabling, explicit reservation and honest availability copy reuse existing exam policy: contract revision/receipts as appropriate, no new algorithm tag or evidence migration. Pure status read needs no tag. |
| CS8–CS9 | Presentation, shared reads and parity: no tag unless their implementation changes admissions; then split that change out. |

For each successor follow the entire playbook: immediate successor in `algorithm_versions.py`, activation in `ops/upgrades.py`, `EXPECTED_ACTIVATIONS`, writer fence, effective-default and affected identity goldens, table roles, replay/rebuild equivalence, copied synthetic-vault shadow deltas, complete predecessor upgrade, recovery, foreign-key/doctor checks and second idempotent rebuild. Future-only behavior uses an idempotent-projection activation; changed historical derivation uses a whole-vault rebuild. No live learner vault is needed for development acceptance.

Undo an attachment with another membership revision; undo an edit with another checked goal version; correct imported evidence through supersession and replay. Never delete historical evidence, release protected content as a shortcut, downgrade an algorithm tag or reuse one. Before activation revert a semantic landing; after activation use a restoring successor or a pre-upgrade copy.

## 7. Build steps (one landing each)

| Step | Deliverable | Depends on | Landing proof |
|---|---|---|---|
| CS0a | Shared goal mutation writer, receipts, idempotent create and conflict/recovery with confirmed-head handling. | Existing contracts/publication journal | Retry/crash/concurrent edit and pinned-contract tests. |
| CS0b | Adapt existing goal, deliverable and commitment-deadline writers to that publication authority. | CS0a | Existing entry points preserve behavior and no writer bypasses revision checks. |
| CS1 | Course definitions, source/goal attachment and explicit authoring-subject routing, preserving legacy identities. | CS0 | One course/many inputs, shared source and no guessed backfill. |
| CS2a | Goal-first front door and shared saved editor with optional background prompts. | CS0–CS1; coordinate Goals GP1/GP2 | Beginner without a file; saved goal reopened once. |
| CS2b | Truthful scope/match states and course-aware resolution/reconciliation through the shared writer. | CS2a; resolver successor | Corrected match survives; late model reply rejected. |
| CS3 | Protected paper/key intake and work-scoped question/mapping preparation with resumable jobs. | CS1 | No ordinary retrieval/model leakage at any preparation state. |
| CS4 | Graded exam entry, mapping/marks review and idempotent publication over the existing seeder. | CS3 | Two papers both having question 1; event-time replay equivalence. |
| CS5a | Homework provenance and versioned non-certifying admission. | CS4; successor | Source kind/assistance preserved; no unknown mark becomes zero. |
| CS5b | Append-only corrections/undo for imported exams and homework, including recovery/replay. | CS5a; correction successor | Corrected date/mapping/marks and rebuild agree without raw edits. |
| CS6a | Work-scoped sitting service: frozen order/contracts, draft/answer storage, resumable finish and grading. | CS3, CS5 | Repeated start/answer/finish are safe; no mid-sitting key or held-out credit. |
| CS6b | Sit it UI, leave/resume/help transition, finish-only solutions and marked review. | CS6a | Interrupted paper walk returns to the same answer and honest result. |
| CS7 | Enable/reserve an exam for an existing goal; explicit states and side-effect-free status cards. | CS0; existing exam services | No-pool goal reaches setup; status browsing reserves nothing. |
| CS8 | Course/goal/Library entry points, plain result copy and phone summary/handoff through shared handlers. | CS2, CS4–CS7; Goals GP1 | Pointer/keyboard parity and protected phone responses. |
| CS9 | Re-run the originating walks and record discover/understand/recover/flow results. | CS8 | Student, beginner, exam, two-course membership and interrupted import/sitting walks. |

CS0, CS2, CS5 and CS6 in dependency references mean both of their lettered landings. CS5a and CS5b claim separate successors if they land separately with distinct semantic changes. CS4 and CS5 are separate so an exam wrapper can be reviewed without changing homework evidence. No stage declares the whole journey complete before its downstream acceptance proof exists. Course allocation is delivered later by the load stage; Goals GP1 can land before course setup is finished.

## 8. Tests and acceptance

Implementation tests use synthetic papers, notes, grades and dates only, with fake model/provider responses. This document task ran no tests, model calls or walks. Extend the owning suites at implementation, particularly `tests/test_exam_seeding.py`, `tests/test_exam_pool.py`, `tests/test_exam_session.py`, `tests/test_sidecar_exams.py`, `tests/test_exam_finish_doors.py`, `tests/test_exam_protection.py`, `tests/test_deliverable_scope.py`, `tests/test_deliverable_rpcs.py`, `tests/test_goal_contracts.py`, `tests/test_upgrades.py` and `tests/test_mobile_allowlist.py`.

- **Goal-first and course:** no file/no model still saves aim and date; replaying create returns one id; reopening edits it; explicit New goal permits similar titles; all sources use the chosen course, unrelated reading stays unassigned, attaching old material changes no attempt/subject identity, late matching results cannot overwrite a correction.
- **Mapping:** preparing/unavailable/unmatched states are distinct; unavailable embeddings do not imply absence; a corrected topic remains corrected on retry; attaching reading preserves scope exclusions; no total mark is distributed across invented outcomes.
- **Historical grades:** two exams and homework in the same course with repeated printed question numbers; selected work only; missing vs zero; exact original marks retained; unknown date stays draft; original exam timestamp and import receipt timestamp; crash between attempts and rebuild, duplicate import, correction after later practice, second correction and undo all rebuild deterministically. Score-only marks do not become AI-confirmed work.
- **Protection:** keys and held-out material never reach Library snippets, course rows, goal matching prompts beyond allowed alignment, companion, pad context, ordinary search, ordinary item DTOs or phone caches. Test separate key assets, partial parses, failed marking, a changed extraction, cross-work id substitution and a stale job. Protection failure withholds content and preserves drafts.
- **Sittings:** exact paper order/notation/figures; draft recovery; duplicate answer/finish; changed source/rubric during a sitting; grader unavailable/pending/refused; stop early; help transition announced first; no solution payload pre-finish; finished review cannot expose a different active pool; exposure withdrawal remains effective. A stored-paper result never becomes `exam_attempt` by relabelling.
- **Existing held-out path:** unseen candidate selection, thin pool, partial coverage, practiced/exposed exclusion, no reservation from list reads, resume from any date, frozen predictions and contracts, atomic finish effects and honest results. No automatic goal completion.
- **UX:** labelled native buttons, focus retained while jobs update, visible Back/Leave for now, drafts survive navigation, errors name one recovery action. Apply criteria J1/J3/J10, M2/M6/M10, N-D/N-F/N-K and O1–O10. Main-path copy has no jargon or hand-set model controls. Review through the current desktop workbench, not the older audit's retired Reader layout.

## 9. OWNER DECISIONS (recommended defaults, not approvals already given)

1. **What is a course internally?** Recommended default: a thin, stable grouping over existing subjects/source sets, with an explicit default authoring subject and source/goal memberships (§5.2). Do not globally rename subjects to courses or merge legacy maps. This costs a small additive schema and avoids changing old evidence identity.
2. **How much goal-first questioning?** Recommended default: the two optional P3 text prompts only when the aim has not answered them; save the goal first and let the learner continue immediately. No prerequisite survey or numeric self-rating.
3. **When an unmatched phrase resembles an existing topic?** Recommended default: reuse the resolver-supported match with visible undo; offer Different topic. Never auto-merge two persisted learning objects or use a new hand-set similarity cutoff.
4. **Can a stored paper be a held-out exam?** Recommended default: stored-paper sitting is ordinary practice with recorded exposure; the separate existing unseen-item pool supplies held-out measurements. A future promotion would need an explicit protection/admission design, not a checkbox claiming unseen.
5. **What does imported homework count for?** Recommended default: retain reported marks and work provenance, admit only as non-certifying historical work with a learned source-kind offset seeded from the historical-work family. Do not treat homework as a cold exam or invent criterion-level marks from a total. CS5 needs its successor before evidence publication.
6. **Finish a stored paper with unanswered questions?** Recommended default: allow Finish paper after an in-place explanation; record unanswered separately and reveal only the finished practice paper's solutions. Held-out goal exams keep their existing finish rules.
7. **Phone extent in v1?** Recommended default: shared safe course/goal summary reads and desktop setup handoff. File intake and sittings stay on the desktop for this stage; full phone administration is separately scoped. No second backend.
8. **Does the date or exam result end learning?** Recommended default: neither. Keep the goal active until an explicit pause/close, offer date/no-date edits in Goals, and retain ordinary review. Passing a date never creates an automatic expired state.

## 10. Audit/code differences and verification limits

- First audit §2.8's “no client call” for scope is too broad for this checkout: `curriculum.set_scope` already exists. General goal-by-id date editing remains missing, but `handlers/intent.py:set_intent_deadline` and `intent/deadline.py:set_deadline` already move a commitment-linked deadline. Do not build duplicate scope/deadline concepts.
- F22 is a failed journey, not absence of an exam engine. `handlers/exams.py` and `goals/exam_session.py` already administer held-out exams. `exam_availability`'s seven-day window is advisory, not an enforced restriction. Missing: an existing goal's enable/setup entry and stored-paper administration.
- “No course” does not mean no grouping primitives: subjects, source sets and collections exist. Reader-off past papers are not automatically protected exams; intake must establish that separately.
- The architecture workflow's broad claim that `profile/goals.yaml` edits preserve versioned contracts is not universal: current `handlers/goals.py` status/intent writes and `source_retrieval/deliverables.py` scope publication directly update YAML. CS0 must handle confirmed-contract drift explicitly. Also `get_exam_status` reserves lazily; it is not a harmless status-only read.
- The older audits' Reader-only placement and hidden lesson-resume observations are dated. This checkout includes `apps/learnloop-tauri/src/screens/desks/goal/GoalBand.tsx` and `GoalLayer.tsx`; this spec extends the current workbench rather than recreating removed rails. The course, graded-work UI and all-goals place are still missing.

Verified by local source inspection only. No learner records, credentials, external notes, network access or live model route were used; no runtime or visual behavior is claimed verified.
