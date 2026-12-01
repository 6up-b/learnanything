# Goals place v1: see every goal, change it and ask “Am I ready?”

**Status:** draft for owner decisions, 2026-12-01. Specification only; no implementation claimed. Checked against local code at `a45c878b27`, branch `docs/ux-stage-specs`. GP0–GP6 are proposed build steps.

**What this is.** P2's Goals place from `docs/reviews/ux-journey-audit.md`, carried through parts 2 and 3 and the “A Goals place (spec first)” row of `docs/reviews/refactor-status.md`. Every goal is findable, including paused and undated ones. The learner can change a deadline or scope, pause/resume and inspect readiness without opening the Reader. A saved goal reopens as an edit; correcting it no longer creates a second goal (F46).

**Sources.** All of `docs/reviews/ux-journey-audit.md`, `ux-journey-audit-2.md`, `ux-journey-audit-3.md` and `ux-journey-audit-criteria.md`; the “UX journey audit: fix stages” and “Second audit” sections of `docs/reviews/refactor-status.md`; `docs/algorithm-change-playbook.md`. House form: `spec_reader_workbench_v2.md`, `spec_teacher_v2.md`. Architecture route: `docs/learnloop-architecture-vault/Home.md` → `Maps/User Journey Map.md`, `Concepts/Goals and Certification.md`, `Workflows/Goals Exams and Certification Workflow.md`, `Examples/Goal and Exam Session.md`, `Concepts/Scheduling and Selection.md`, `Architecture/Content Pipeline.md` and relevant `Reference/Modules/learnloop/` notes for goals, daily planning and vault notes. Code, rather than the older walkthrough's placement instructions, determines what exists below.

**Dependencies and ownership.** `spec_course_setup_v1.md` owns course identity (CS1), the shared recoverable goal mutation writer (CS0), goal-first setup (CS2) and practice-exam setup (CS7). GP1's list can land before those; general writes use CS0, and course/add-reading integration waits only for CS1. Existing goal contracts, goal report/series, deliverable scope/path/readiness and cold-check services are reused. No Teacher v2, notebook runtime, Decider rollout or new load-allocation algorithm is a prerequisite for listing and editing goals. This spec does not move those tracks or mark an audit stage landed.

---

## 0. The design on one page

1. **All goals** on Today, **Goals** in the menu and palette commands for “goals”, “deadline”, “pause” and “readiness” lead to the same place. No need to remember the Reader, an internal id or a classic-shell setting.
2. Each row names the goal, course if any, date or **No date**, lifecycle state, and honest evidence wording. Active goals come first; paused and closed goals remain visible in named groups without badges or waiting counts.
3. Open a row to edit the existing goal in place. **Save** echoes the new date and scope; **Undo** is another version. Late background work cannot overwrite a newer edit.
4. **Pause** removes this goal's extra planning emphasis, not its history or all ordinary review. **Resume** returns it to the current plan at a safe boundary, without an accumulated debt.
5. **Am I ready?** shows what has been demonstrated, what is only forecast, what was worked with help, what is assumed and what is untested. Reading does not certify. The learner can request a cold check separately and see when it can happen.
6. A goal date is a planning date, never the end of LearnLoop. After it passes the goal stays active until the learner chooses otherwise.

## 1. Binding owner direction and scope

- Frictionless defaults, glass box on demand, no jargon on the learner path. No manual weights, margins, confidence cutoffs or readiness thresholds. Reuse the current evidence rules; any new statistical parameter must be learned from outcomes with a documented seeded prior.
- No new kill switch, no “advanced mode” required for edits, no persona picker. Expose reasons on request, without making the learner study the implementation.
- Keep **untested**, **assumed known**, **worked with help**, **demonstrated on your own** separate. A forecast is explicitly a forecast; it is never certainty or a blended evidence percentage.
- Use **companion**, **pad**, **saved question**, **cold check**. **Goal**, **course**, **topic**, **reading**, **date** and **practice exam** are learner words; deliverable, facet, LO, certification, route and receipt stay in engineering descriptions/details.
- Exam/held-out material remains protected. Scope, readiness and reasons may name safe topic metadata, never reserved prompts, key text, candidate previews or revealing source snippets.
- The desktop performs all work; phone views use the same sidecar registry and persisted state. No independent phone readiness model or scheduler.
- Scope: P2 plus the later audits' passed-date line, close and F46 editing. No goal deletion, evidence reset, course quota, “only this course today”, weekly-budget editor, new progress map or automatic topic merge. Course intake and exam setup are CS stages; load is its own audit stage.

## 2. Existing behavior versus required work

All paths are repository-relative; function names anchor the claims.

| Area | Already exists | Must be built |
|---|---|---|
| All goals | `src/learnloop_sidecar/handlers/goals.py:goals_list` returns every goal, all statuses, dates, scope, exam config and active reports. `apps/learnloop-tauri/src/api/client.ts:goalsList`. | The place and visible entries. Simple Today chooses one active goal in `apps/learnloop-tauri/src/screens/today/TodayPlace.tsx`; this is a presentation limit, not missing stored goals. |
| Navigation | `apps/learnloop-tauri/src/app/shell.ts:PLACES` has Today, Library, Reader and Progress; `components/ShellNav.tsx` and `app/App.tsx` own menu/palette integration. | Route to Goals without changing those existing numeric shortcuts. No free shortcut is assumed; inspect `app/keymap.ts` before adding any. |
| Date/scope | `src/learnloop/vault/models.py:Goal` has `due_at`, `facet_scope`, status and confirmed-contract mirror. `handlers/deliverables.py:curriculum.set_scope` already accepts text/topic-list/passage/correction. `handlers/intent.py:set_intent_deadline` moves a commitment-linked date. | A general goal-by-id date setter/clearer and one editable scope surface outside the Reader; concurrency/recovery and confirmed-contract integration. The commitment deadline method is not a general goal editor. |
| Pause/resume | `handlers/goals.py:update_goal_status` accepts active/paused/completed/expired. `components/GoalReviewCard.tsx` offers review actions in the classic Today. `daily_plan/objective_inputs.py:_goal_uses` and `goals/goal_projection.py:build_goal_frontier` ignore inactive goals. | Reachable pause/resume on all goals; precise consequence wording; safe next-boundary refresh; retain completed/expired goals and their evidence. |
| Intent/creation | `handlers/goals.py:update_goal_intent`, `create_goal`; `handlers/deliverables.py:curriculum.create_deliverable` creates/resolves an aim in words. `source_retrieval/deliverables.py` journals scope publication. | Shared create/edit identity across all entries. Neither a fresh form nor a title slug is an update protocol. |
| Confirmed contracts | `src/learnloop/goals/goal_contracts.py:append_successor`, `compute_change_class`, `append_authorized_depth_successor`, `detect_contract_drift`. | Existing general YAML writers do not invoke these for every edit. CS0/GP2 must synchronize editable fields and head publication while preserving consumer pins. |
| Readiness | `handlers/deliverables.py:curriculum.ready` is a read; `curriculum.ready_check` creates commitments. `source_retrieval/deliverable_path.py:readiness` distinguishes demonstrated/likely/untested and pending checks. The current workbench goal UI is `screens/desks/goal/GoalBand.tsx` / `GoalLayer.tsx`. | Entry outside the Reader, separate read from request-check, explicit assumed/helped labels. Ordinary wizard goals need a scope bridge: `deliverables.py:needed_learning_objects` returns only a latest deliverable resolution, and returns an empty list without one. |
| Reports and forecast | `handlers/goals.py:get_goal_report`, `get_goal_report_series`, `get_forecast_track_record`, `goal_feasibility`; `goals/goal_projection.py`, `goal_pace.py`, `goal_series.py`; `components/GoalBanner.tsx`/`GoalCard.tsx`. | Reuse these outputs with honest, plain summaries. Do not copy the report's certainty-sounding “on track” threshold labels onto new rows or promote forecasts to proof. |
| Continued habit | `_goal_uses` keeps undated density for active goals, including those with past dates; `daily_plan/admission.py` and `estimates.py` already handle load and duration. | Passed-date choices in the place; no automatic expiry or new course-budget calculation. Pausing a goal is not global cancellation of item memory or independent retention commitments. |
| Phone | `src/learnloop_mobile/allowlist.py` currently has no goal/readiness/exam methods; `apps/learnloop-mobile/src/progress/ProgressScreen.tsx` is a placeholder. | Explicit safe allowlisting and phone rendering if decision 6's default is adopted; existence of a desktop client method does not grant mobile access. |

## 3. What the learner sees, step by step

### 3.1 Find every goal (P2; seasoned-1/2)

1. Today's selected goal has **All goals**. Today with no goal offers **Set a goal** and **All goals**; a first goal no longer requires an existing goal's details.
2. Menu **Goals** and palette “goals” open the same route. Keep Today/Library/Reader/Progress shortcut meanings. Pointer and keyboard reach every row/action; use named buttons and links, not untabbable spans.
3. Show active goals first with their course and date, then paused and closed groups. Undated goals are full rows. Closed includes legacy completed and expired states, labelled **Closed** or **Closed earlier** with original status in details. Default ordering is deterministic: dated active goals by nearest date, then undated, with stable title/id ties; it is display order, not a new priority rule.
4. A row can say **No cold check yet**, **Worked with help · cold check still to come**, or **Demonstrated on your own on [date]** when supported. If a forecast exists, it is a separate sentence beginning **Forecast:** and qualified by its horizon/basis. Do not collapse the whole goal into a single evidence mark if topics have mixed states. Apply the current server-side goal-label/topic protection before returning row text, editors or details while an administration is open; raw `goals_list` sentences are not a masking bypass.
5. Open one row. It shows **What you're learning for**, **Date**, **Covers**, **Readings**, **Am I ready?**, and Pause/Resume; **Close goal** is secondary. Details holds model estimates, source of the scope, current revision, forecasts and technical receipts. Counts used to explain actual coverage may appear in details; no navigation badges or queue counts.
6. Loading holds the selected row and draft in place; a failing report says **Couldn't update this view · Try again** without hiding the goal or disabling local editing. Empty Goals says **What do you want to learn?** using CS2's shared entry.

### 3.2 Change a deadline or scope without making a second goal

1. Choose the date on the saved goal. Enter another date or **No date**. Echo it in readable words including the year when needed; use the existing date-to-UTC convention consistently rather than inventing a different phone conversion. Date-only input remains a date in the draft. Show its normalization in details.
2. **Save** sends the goal id, expected revision/head and mutation id. Show **Saving your date**, then **Date changed to Dec 16 · Undo** in that row. General date changes do not require AI. A failure leaves the old saved value and the unsaved draft clearly distinct.
3. **Change what it covers** preloads the learner's current aim, scope inputs and exclusions. Text correction goes through the existing scope resolver; topic selection/correction reuses supported topic identities. **Add reading** carries the chosen goal and course to CS1/CS2; it does not silently include every topic in a book.
4. While resolving, say **Connecting your goal to your materials** with the job's state and measured estimate when one exists; otherwise **This may take a few minutes**. Keep current saved scope visible, marked as such, and allow leaving. With no model, keep the text draft and the current scope; distinguish unavailable matching from missing material. Explicit selection of already known topics need not call a model.
5. Apply the changed scope with its source and undo. The same P17 states as CS2 distinguish source preparing, questions being written, ready to practise, ambiguous match, matching unavailable and material absent. A model output for a stale goal revision cannot publish. Do not silently rename or merge old topics when a better match appears.
6. Re-enter via Reader, Today or Goals and see the same saved goal. An existing goal opens Edit; **New goal** explicitly creates another. Retry/double click returns the first receipt and goal id.
7. If another frontend edited it first, say **This goal changed elsewhere. Your words are kept.** Show current vs draft and let the learner apply the intended fields against the new revision. Never resolve conflict by discarding the learner's draft or blindly replaying the full form.

### 3.3 Pause, resume and close (seasoned/returner)

1. **Pause** applies once, with **Paused · Undo**. In-place explanation: **This goal won't add extra practice to your plan. Things you chose to keep remembering may still come back. Your work is kept.** Under **What pausing does**, explain overlapping goals and independent retention commitments without suggesting total silence.
2. Preserve the goal's date, scope, course, contracts, forecasts and evidence. Do not release a held-out pool, abandon an open sitting, cancel independent cold checks or reclassify attempts merely because status changed.
3. **Resume** sets active with **Back in your plan · Undo**. Use current evidence, date and available time at the next safe boundary. No overdue debt, fixed catch-up size or attempt to replay missed days. A running answer remains untouched.
4. **Close goal** is an explicit organizational choice, offered without a readiness prerequisite. Say **Close this goal? Your work and ordinary review stay. You can reopen it.** Save `completed` by default; retain legacy `expired` history. Closing never means certified, and does not end the course or the LearnLoop habit.
5. An open practice exam remains separately resumable from the goal's details regardless of goal status. A new sitting for an inactive goal requires resume; existing protected reservations remain protected. Do not make pause an exposure/release loophole.

### 3.4 A date has passed (part 2's unwalked state)

1. The goal stays active. Its row quietly says **That date has passed. Keep learning with no date, or set another?** with **No date**, **Change date** and secondary Pause/Close. Leaving it alone changes nothing.
2. Default recommendation is continuing with no date, but clearing it is a learner action. Do not automatically extend, expire or complete the goal, and do not create another goal for “after the exam”.
3. No banner that repeats until answered, red warning, badge, countdown or presumption of failure. A saved choice persists across frontends and refreshes the plan at its next boundary.

### 3.5 “Am I ready?” outside the Reader

1. **Am I ready?** opens a read-only view of the saved goal. It creates no commitments, model calls, exam reservations or attempts just by opening the page. The heading echoes the goal and date/no date. **Back to this goal** preserves the prior row and scroll position.
2. Show a topic's evidence and forecast separately. **Demonstrated on your own** cites the qualifying independent evidence/date accepted by the existing certification service; call it a cold check only when its receipt says so. **Worked with help** cites supported assistance provenance and says whether independent demonstration is still missing; **Assumed known** stays a claim; **Untested** means no qualifying evidence, not “you don't know this”. Multiple facts can coexist; a later helped answer does not erase an earlier independent result. This surface neither strengthens nor relaxes the existing certification rules.
3. Where AD/goal projection supplies a forecast, use **Forecast: likely …**, with time/horizon and **why?** for the actual basis. Without sufficient model information say **No forecast yet**. Never turn the existing `likely` state into demonstrated or combine it with a proof percentage. A partial scope/coverage result cannot produce a whole-goal **Ready** verdict.
4. Pending cold checks show their existing due hint and state. No item name or hint revealing the held-out question. **Ask for a cold check** calls the shared check service for eligible topics only; it reports existing, created, not yet possible or waiting for a fresh question. It is an intentional write, separate from reading the readiness page.
5. A requested check follows the existing timing, eligibility and exposure rules. It is not promised “now”, guaranteed on the goal date or routed to a practice answer already seen. Help remains available with the existing consequence said first; reading or assistance is never retroactively certified.
6. A goal without a deliverable resolution uses its existing measurable scope (§4.2). If there is truly no scope, say **Your aim is saved; connect it to topics first** and open the shared scope editor. If sources are present but preparing, say that. An unavailable resolver does not become **Not in your materials**.
7. **Practice exam** opens CS7's setup/status or resumes a sitting. Readiness itself does not enable/reserve the exam. **Practise for this goal** uses the selected goal's actual scope; do not reuse Today's current “first positive goalFrontier item” search for every row, since that may belong to a different goal.

## 4. Data and RPC contracts

### 4.1 Goal edits and lifecycle

CS0 in `spec_course_setup_v1.md` owns the writer. Proposed `goal.update` accepts `{goal_id, mutation_id, expected_revision, expected_contract_head, patch}` and returns saved goal, new revision, changed-field summary and undo reference. Patch permits title/intent/date/status/exam configuration; scope publication uses the same writer after existing resolution/validation. Omitted fields stay unchanged; null date explicitly clears it. Field-level merge is never implicit.

`update_goal_status`, `update_goal_intent`, creation, `set_intent_deadline` and deliverable scope publication become adapters to that writer. A commitment-linked goal keeps its link; a direct goal-by-id date edit does not create or re-scope a commitment. Ordinary unconfirmed goals retain their editable projection; confirmed goals append the correctly classified contract successor, using the authorized-depth path when required. Consumer pins keep their original version. Save is the learner's explicit edit authorization; it does not bypass terminal-contract validation.

New goal mutation `RECEIPT` and recovery `WORKFLOW` state/migration are specified by CS0. Do not create a second revision/undo table in GP2. The writer explicitly publishes edited YAML draft fields as well as the head mirror: `goal_contracts._mirror_head_to_yaml` alone touches only two head fields today. Retain raw ledgers and original forecasts; new scope/date reports reference the new goal revision rather than rewriting old forecasts or exam predictions.

Status changes do not clear mastery/FSRS or delete retention commitments. Invalidate goal/path/report/queue caches and stale prefetched plan decisions after a changed revision; choose again at a reversible boundary. An active presentation and its grading contract are frozen. Every asynchronous scope job binds vault, epoch, goal revision, inputs and course context; recovery must not publish stale scope over a later edit.

### 4.2 One readiness read model, including older goals

Extend the domain readiness view shared by `curriculum.ready` and the new Goals UI; no second readiness formula. Scope source is explicit:

1. With a current deliverable resolution, reuse its needed topics and phrases.
2. Without one, use `goals/goal_projection.py:resolve_goal_scope` for the existing goal and the relevant confirmed contract. Do not generate a deliverable resolution, reinterpret all of a topic's facets or pretend empty when a wizard goal has scope.
3. If confirmed support and the editable draft disagree, show **Your changes need to be applied** with the saved/draft distinction. Do not silently evaluate one and label it as the other.

Return goal revision/contract binding, scope source, topic ids/titles, evidence facts with provenance/dates, optional explicitly typed forecast, pending-check metadata, and availability/recovery reasons. The current readiness DTO's `demonstrated|likely|untested` vocabulary cannot carry assumed and helped facts adequately; add separate evidence/claim/assistance fields, leaving forecast independent. Compute them from the existing evidence/claim/exposure authorities, never text heuristics or an “any helped answer ever” downgrade.

Use `src/learnloop/goals/goal_certification.py` through the existing reading-path status provider for demonstration, not a new “cold only” test invented in the UI. Reuse `src/learnloop_sidecar/handlers/goal_lens.py:protection_now` and the domain goal-label protection for every new output while an administration is open, including conflicting draft/current text and phone summaries. Topic masking follows the existing begin/end boundary; merely viewing a due-check list must not introduce new question cues.

Reading facts and creating a check remain separate operations. Extend `curriculum.ready_check` to accept the expected scope revision, use the same scope provider, deduplicate pending work and validate eligibility immediately before creation. The request binds a goal revision and topic; a later edit does not secretly retarget its frozen question or grade. Existing independent commitments remain their own; removed goal topics disappear from this readiness view without deleting evidence. New goal-specific check metadata must preserve enough origin to explain the original request.

This legacy-goal bridge changes the population eligible for a new cold-check request. GP4 must carry its successor even if GP3's new view is only a read. No display-only change can silently broaden scheduling.

### 4.3 Surface/adapter changes

| API or component | Work |
|---|---|
| `goals_list`, `get_goal_report`, series/track record | Reuse. Add revision/contract binding and typed state where absent. Do not run all series replays, issue forecasts or request exam status for every list row; detail reads are on demand. |
| Goals route and shared editor | New frontend modules under `apps/learnloop-tauri/src/`; wire into `app/App.tsx`, `app/shell.ts`, `components/ShellNav.tsx`, palette and existing goal cards/band. Extract shared editing rather than fork GoalWizard and Reader forms again. |
| `goal.update` | New handler/client/DTO/Rust passthrough, backed only by CS0. Status/intent compatibility methods remain adapters, not alternative authority. |
| `curriculum.scope`, `set_scope`, `scope_decide`, `set_depth` | Reuse, with revision-bound mutation requests/results. Explicit topic edits can avoid AI; text resolution uses existing jobs/guards and retains the draft if unavailable. |
| `curriculum.ready`, `ready_check` | Extend one shared domain view and eligible check action as §4.2; add safe typed evidence facts and scope provenance. Do not return reserved prompt or key data. |
| Selected-goal practice | Filter through the shared serving/eligibility service using that goal's resolved scope; expose an explicit goal id if the existing adapter cannot do it. Keep global scheduling policy unchanged; no frontend guessing by frontier value. |
| Course and exam entries | Consume CS1's memberships and CS7's non-reserving status/setup contracts. Add reading attaches to the chosen course and offers an explicit scope update. |

All methods are registered through `src/learnloop_sidecar/registry.py`; the desktop bridge includes `apps/learnloop-tauri/src/api/client.ts`, `dto.ts` and `apps/learnloop-tauri/src-tauri/src/commands.rs`. Use existing query invalidation and job infrastructure. No shell commands, direct frontend YAML writes or UI access to protected database content.

Phone default (decision 6): a Goals link from the existing Progress area, using the same safe list, readiness and edit handlers, with durable mutation ids and expected revisions. Review and add only the required entries to `src/learnloop_mobile/allowlist.py`; keep path rejection and protection. File-taking Add reading/graded work and practice-exam administration hand off to desktop per CS8. Offline shows the last saved date/state as such, preserves an unsent edit draft, and applies only after revision validation on reconnect. It never computes an independent readiness result or auto-replays a stale edit.

## 5. Persisted meaning and migration decision

The following distinctions are required by `docs/algorithm-change-playbook.md`. Tags/migration numbers are allocated at landing, not reserved by this draft. A new goal contract version is not itself a new algorithm version.

| Change | Algorithm tag? | Migration/rebuild? |
|---|---|---|
| GP0/GP1: list, navigation, display ordering and lazy detail reads | No. Existing facts, no serving/forecast writes. | None; course/revision metadata uses CS0/CS1 schema when present. |
| GP2: general date/intent/status edits through existing semantics | No for the checked writer/UI wrapper. Changing a goal is an explicit authored input, recorded as such. | Reuse CS0 receipts/recovery migration; contract successors as classified. Invalidate dependent views without rewriting evidence. |
| GP2: existing scope corrections through unchanged resolver | No new tag for exposing the action. | Existing append-only scope inputs/resolutions plus CS0 publication. CS2 owns any changed resolver semantics/prompt identity. |
| GP3: evidence/forecast presentation and fallback scope read | No if facts/underlying certification stay unchanged. | Additive DTO fields, no evidence migration. Do not persist a competing readiness score. |
| GP4: cold-check requests for goals without deliverable resolutions, revision-bound target population, or changed goal-practice admissions | Yes: immediate successor for changed future scheduling/admissibility. | Add origin/revision metadata where existing commitments cannot preserve it; classify new authoritative inputs `RAW_LEDGER`, creation/withdrawal receipts `RECEIPT`, live work `WORKFLOW`. Future-only activation; old commitments retain their original interpretation. |
| GP5: phone/frontend parity over the same contracts | No. A frontend is not an algorithm. | No separate phone evidence migration; local cache/outbox schema only if required by the frontend's draft persistence. |
| GP6: walks/records | No. | None. |

If implementation discovers a different pause/close policy is required—suppressing independent retention, cancelling cold checks, releasing exam pools, changing horizon behavior—stop treating it as a wrapper. Keep this spec's default and put that proposed semantic change through an owner decision and a separate successor. Current goal status already changes goal priority; this spec exposes it without inventing a new effect.

For GP4 and any other actual semantic change: append the immediate successor, its `ops/upgrades.py` activation and `EXPECTED_ACTIVATIONS`; update effective defaults/affected identity pins, writer fence and table roles; prove same-version rebuild and replay completeness; inspect shadow deltas on a synthetic copied vault; test predecessor activation/recovery, foreign keys, doctor and a second idempotent rebuild. If old history is reinterpreted, use a whole-vault rebuild; future-only admission uses the idempotent projection activation. No new kill switch.

Undo a learner edit with another checked goal/contract version. Never roll back a tag, rewrite raw answers or mutate a frozen exam/forecast contract. Revert a display landing normally; after semantic activation restore behavior through a successor or a pre-upgrade copy.

## 6. Build steps (one landing each)

| Step | Deliverable | Depends on | Landing proof |
|---|---|---|---|
| GP0 | Shared goal/readiness DTO contracts, all-status/scope-source fixtures and dependency boundary with CS0/CS1. | Existing APIs | Documented read/write distinction; legacy scoped goal fixture. |
| GP1 | Goals route, All goals/menu/palette entries, every status/date group and lazy details. | GP0 | First goal reachable; paused and undated goals visible; no list-read side effects. |
| GP2a | Shared saved editor, general date/clear/intent edits and conflict/undo. | CS0; GP1 | Same id after reopen/retry; confirmed-head and publication recovery. |
| GP2b | Existing scope corrections and course/Add reading integration in that editor. | GP2a; CS1 for course/Add reading only | Scope exclusions survive; late resolution cannot overwrite another edit. |
| GP2c | Pause/resume/close and the passed-date line using the same writer. | GP2a | No automatic expiry, review suppression or stranded open sitting. |
| GP3 | Read-only readiness outside Reader, separate evidence/claims/help/forecast facts and legacy-scope bridge. | GP1; CS0 revision binding | Same facts in Reader and Goals, no commitments/model calls on open. |
| GP4a | Explicit cold-check request across both scope sources, with revision binding and honest unavailable states. | GP3; admission successor | Repeated request creates no duplicate; stale revision and exposed item refused. |
| GP4b | Selected-goal practice using shared eligibility and scope, with an honest empty state. | GP3; its own admission version decision | Wrong course/protected item cannot be served; no change to global ranking. |
| GP5 | Shared-handler phone Goals/readiness/edit parity and course/exam desktop handoffs. | GP2–GP4; CS1/CS7 where linked | Cross-frontend conflict/offline draft tests; safe allowlist and no protected payloads. |
| GP6 | Originating walks, criteria scorecard and landing record. | GP5 | Seasoned/returner/exam/two-course membership walks; real passed-date fixture. |

GP2 and GP4 in dependency references mean their lettered landings. GP1 is useful without waiting for assessment setup. GP2's general edits can land before course-aware Add reading. Coordinate the shared editor with CS2 rather than build two forms. GP4a lands separately from presentation because it changes who can request a measurement. GP4b requires its own successor if it changes admissions; a wrapper preserving an existing explicit scoped-pick policy needs no tag. The list and edit stages need neither a new load forecast nor Teacher v2.

## 7. Tests and acceptance

This specification was checked by source reading only; no tests or runtime walks were run. Implementation uses synthetic fixtures and fake model responses, no learner data. Extend the relevant existing suites: `tests/test_sidecar_goals.py`, `tests/test_goal_contracts.py`, `tests/test_goal_scope_material.py`, `tests/test_goal_projection.py`, `tests/test_goal_frontier.py`, `tests/test_goal_series.py`, `tests/test_deliverable_scope.py`, `tests/test_deliverable_path.py`, `tests/test_deliverable_rpcs.py`, `tests/test_intent_goal_deadline.py`, `tests/test_mobile_allowlist.py`, upgrade/replay suites, and the owning frontend component tests.

- **Findability:** zero, one and several goals, including paused/undated/completed/expired and a legacy sourced goal. Each is reachable by visible pointer controls and keyboard. Existing numeric place keys keep their meanings; no duplicate binding. Opening list/details writes no forecast, check, reservation or evidence.
- **Edits:** date changed/cleared, invalid date, title/intent and explicit scope correction; existing goal id retained; two intentionally similar new goals allowed; retry/double click returns one result. Expected revision conflict, model unavailable and model response after another edit all preserve drafts and latest saved values. Date normalization agrees across frontends.
- **Publication:** crash before/after SQLite commit and YAML rename; confirmed/unconfirmed goals; authorized-depth/support/evaluation classification; an open exam remains pinned to its original contract after date/scope edits. Undo appends and rebuilds consistently. A later direct file edit is detected, not silently overwritten by recovery.
- **Pause/close:** active-goal contributions disappear/resume at a safe boundary while ordinary retention and overlapping active goals still work. No memory state reset, pool release, missed-day debt or automatic date-based expiry. Existing open exam can resume; inactive goal cannot silently start a new one. Completed never implies demonstrated.
- **Readiness:** known claim, no observations, only reading, only helped work, prior cold proof plus later help, thin/absent forecast, pending check, preparing source, missing material, unavailable matching, ambiguous scope, legacy wizard scope with no deliverable row, and confirmed/draft drift. Compare Reader and Goals against the same backend facts; no whole-goal certainty label from partial evidence.
- **Checks/practice:** opening readiness is read-only; explicit cold check is idempotent, respects current revision, unseen/exposure rules and pending checks; stale revision refuses without cancelling unrelated work. Selected-goal practice belongs to that goal rather than whichever row has a positive global frontier score. Due hints don't leak question content, and no failure promises a guaranteed cold check date.
- **Phone:** allowlist rejects arbitrary paths and unapproved methods; same mutation semantics, no separate score; edit on desktop while phone has an offline draft, reconnect conflict, retry acknowledgement, safe cached summary, and desktop handoff for files/exams. Protected stems/keys never appear in list, reasons, cached goal views or companion context.
- **UX/walks:** re-run seasoned (all goals, move date, pause/resume), returner with a date actually a week in the past, exam (readiness outside Reader; no pool), beginner (first goal without a file), and two-course membership (edit only the chosen goal). Score Discover/Understand/Recover/Flow against criteria J1/J3/J10, M2/M4/M6/M8, N-D/N-M, H3/H9 and O1–O10. Verify focus/draft stability and visible recovery with a slow or unavailable service in the packaged desktop. Phone uses the same saved goal. Do not claim the audit's unwalked past-date/exam states verified by fixtures alone.

## 8. OWNER DECISIONS (recommended defaults, not approvals already given)

1. **Is Goals another permanent top-level tab?** Recommended default: a dedicated route reached by Today's All goals, the menu and palette, as P2 proposed. Keep current four place shortcuts. Add a permanent tab only after the walks show these entries insufficient.
2. **What exactly does pause/close stop?** Recommended default: only this goal's planning contribution. Keep ordinary review, overlapping goals, independent retention/check commitments, evidence and held-out protection. Close maps to `completed` as organization, is reopenable and never certifies; no automatic `expired` writes.
3. **What happens after a date passes?** Recommended default: remain active; quietly offer continuing with No date or another date. No automatic extension, expiry or completion, and no end-of-learning screen.
4. **Does opening “Am I ready?” schedule checks?** Recommended default: no; open a read-only view, then an explicit Ask for a cold check action. Existing Reader entry should use the same inspect/request separation when wired into this surface.
5. **How do older non-deliverable goals get readiness?** Recommended default: use their existing resolved goal/contract scope through the shared readiness provider, without manufacturing a deliverable or auto-mapping new topics. Version the broadened future check admission in GP4 separately from the read.
6. **Phone scope for Goals v1?** Recommended default: safe list, readiness, date/scope/status edits through the same sidecar handlers; file intake and exam sitting stay desktop handoffs in this stage. Offline keeps a draft and last-saved summary, then validates revision on reconnect. No parallel backend or local forecast.
7. **Keep an unqualified “on track” on new rows?** Recommended default: evidence facts first, any prediction in a separate Forecast sentence with horizon and why. No new cutoff or blended readiness percentage. Existing report details can remain reachable while the wider jargon stage revises them.

## 9. Audit/code differences and verification limits

- F2's lack of a Goals place remains true, but `goals_list` already returns paused/closed/undated goals and `update_goal_status` already supports resuming. This is chiefly missing reachability, not missing storage or a new lifecycle model.
- The audit's broad “no scope client call” is contradicted by `curriculum.set_scope` in this checkout. A specific deadline setter exists too (`set_intent_deadline`), but is commitment-scoped and cannot replace the general goal editor requested here.
- Readiness is not universally reusable by just adding a button: current `needed_learning_objects` ignores ordinary goal scope without a deliverable resolution. GP3/GP4 explicitly bridge that gap and separate reading from creating checks.
- The architecture notes describe versioned contracts, but not every existing YAML edit appends one; CS0 must supply the shared publication and drift handling. `_mirror_head_to_yaml` does not update editable date/scope fields.
- The audits' Reader layout is historical; current workbench `GoalBand`/`GoalLayer` exist. The invariant is readiness reachable outside reading, using current shared services. The audit's passed-date walk was not actually a passed-date fixture, so this spec does not treat that behavior as already observed.

Only local source/document inspection supports these claims. No credentials, learner records, external notes, network access, model calls, tests or UI runs were used for this spec task.
