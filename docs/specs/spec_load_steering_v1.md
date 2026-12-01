# Load steering v1: tomorrow, the week and one budget across courses

**Status:** draft v1, 2026-12-01. Spec only; no implementation or owner decisions claimed. Code read at `a45c878b27` on `docs/ux-stage-specs`. Tags and migration numbers are assigned at landing, against the then-current head.

**What this is.** The build spec for “Load you can see and steer, for one or two courses” in `docs/reviews/refactor-status.md` §“UX journey audit: fix stages”. It closes P5/F4 and F29/P16, including F9/F31's conflicting sizes, the 20-minute choice and the phone's 5-minute choice. It extends the first-evening stage's dated next-practice line (P21/F40); it does not rebuild it.

**Sources read:** `docs/reviews/ux-journey-audit.md`, `docs/reviews/ux-journey-audit-2.md`, `docs/reviews/ux-journey-audit-3.md`, `docs/reviews/ux-journey-audit-criteria.md`; `docs/reviews/refactor-status.md` §“UX journey audit: fix stages”, §“Second audit” and §“The first evening, finished”; `docs/algorithm-change-playbook.md`; the house form in `spec_reader_workbench_v2.md` and `spec_teacher_v2.md`. Architecture entry: `docs/learnloop-architecture-vault/Home.md`, through `Maps/User Journey Map.md`, `Workflows/Goals Exams and Certification Workflow.md`, `Concepts/Goals and Certification.md`, `Concepts/Scheduling and Selection.md` and `Concepts/Router Objective.md`. Code references below are repository-relative and describe this checkout, not the audits' historical commits.

---

## 0. The design on one page

1. Today always lets the learner change their daily amount, including after finishing. The same amount is remembered on desktop and phone.
2. Beside it, one quiet line names tomorrow's currently scheduled work and an explicitly approximate next-week review load. A forecast is never a promise, a readiness verdict or an invoice for missed work.
3. **Less / More** opens the existing minute choices in place, with an exact-minute entry. Applying changes the remembered amount and future choices, shows the result there, and offers Undo. It never rewrites past answers or silently moves a cold check's day.
4. With two courses, the amount is shared once. The plan shows its estimated split and each row names its course. “Algebra first today” and “Only probability today” are explicit choices, not numeric course weights.
5. The desktop sidecar owns calculation, persistence and serving. The phone is another frontend over the same method registry, calendar and session ownership rules.
6. Learning continues after an exam date. Changing time, selecting one course or finishing a goal never ends the permanent daily habit.

## 1. Binding owner direction and scope

Frictionless defaults; a glass box on demand; learner-facing words contain no machinery. Use **companion**, **pad**, **saved question**, **cold check** when these nouns arise. The companion may explain the controls; an explanation alone must not claim to have changed them.

No new hand-set weights, safety margins, learning thresholds, course quotas or percentage multipliers. New predictive parameters, if needed, are learned with documented seeded priors. Learner-selected minutes are an explicit time preference, not a model parameter. Minute presets and a seven-day display window are interaction choices, not scoring constants. Existing estimator/admission constants are documented as legacy behavior below, not adopted as new tuning recommendations.

No new kill switch. Reading, help, a selected budget and a forecast provide no certification. Exam and held-out text, keys and reserved questions are never available through a forecast or a course filter. Keep “untested”, “assumed known”, “worked with help” and “demonstrated on your own” separate wherever evidence is mentioned.

**In scope:** visible daily amount; tomorrow and week; less/more with undo; truthful duration labels; course attribution, automatic shared split, first-course and one-course-day steering. **Outside:** a new course-management system, goal editor, readiness redesign, arbitrary weekly calendars, new memory algorithm, replacing the router objective, a general companion action executor, or a new phone planner. Those are not remedies specified by P5/F29.

## 2. What exists today, and what must be built

| Area | Exists in this checkout | Missing work |
|---|---|---|
| Daily amount | `src/learnloop/daily_plan/engine.py:remembered_minutes` carries the latest plan's amount, then the last session's, then `plan.default_minutes`. `set_minutes` remembers it and replans the remainder. `src/learnloop_sidecar/handlers/daily_plan.py:set_plan_minutes` exposes it. | Keep the control visible when done; make its persistent meaning explicit; add exact entry and undo. This is partly hard to find, not a missing backend setting. |
| Choices | `src/learnloop/config/schema.py:PlanConfig` supplies 10/15/25/40/60 and a fresh-vault default of 25. `src/learnloop/daily_plan/view.py:minute_choices` includes an off-preset remembered amount. `apps/learnloop-tauri/src/screens/today/TodayPlace.tsx` hides chips when done or in the full list. The phone has `chooseMinutes` in `apps/learnloop-mobile/src/today/PlanToday.tsx`. | Add 20 and phone 5 to the shared advertised choices, without a frontend-only default; keep custom values selectable. |
| Dated next practice | `src/learnloop/daily_plan/next_practice.py:next_practice` groups effective due reviews and later cold checks by the host's local date; lists writing/waiting/held work separately; uses a read-only database attach. It avoids double counting selected check items and omits unsupported minutes. `apps/learnloop-tauri/src/app/nextPractice.ts` renders it on Today and session finish; `apps/learnloop-mobile/src/today/PlanToday.tsx` imports that same desktop wording module through `@desktop/app/nextPractice`. | Full week view and steering are new. The dated line already exists. It is a schedule summary, **not a future-outcome forecast**. |
| Projected load | `src/learnloop/daily_plan/admission.py:projected_review_load` estimates mean review minutes over a requested horizon from intervals and due dates. `src/learnloop/daily_plan/engine.py:review_population` gathers the serving population, including effective intent dates. `src/learnloop/daily_plan/view.py:plan_view` returns admission load. | A learner-facing week estimate with named scope, uncertainty/limitations and supported duration inputs. The admission scalar alone is not seven daily predictions. |
| Durations and stop | `src/learnloop/daily_plan/estimates.py:Estimator` combines own durations and authored estimates. `src/learnloop/daily_plan/objective_inputs.py` feeds remembered minutes to `src/learnloop/router_objective/price.py`'s attention price. The objective can offer stopping; minutes are not a guaranteed session length. | Distinguish preferred daily amount, estimated planned work and actual session time; explain a short catch-up/stop without three competing headline numbers (F31). |
| Courses | `src/learnloop/vault/models.py` has subjects, pinned source sets and goals, not a course entity. A source set is explicitly scheduling-neutral. Goal scope is versioned through `src/learnloop/goals/goal_contracts.py`. | Reuse the **future course identity owned by the course-setup stage**. No parallel “course = subject” shortcut or new priority field here. |
| Existing requests | `src/learnloop/daily_plan/learner_action.py` and `src/learnloop_sidecar/handlers/daily_plan.py:plan_something_else` record an explicit next-action choice and optional note. | Typed course-day steering; text entered as a note does not currently implement a course filter. |

The forecasts in `src/learnloop/goals/goal_projection.py` and the goal report are forecasts of performance, not daily workload. `src/learnloop/goals/exam_pool.py` and `exam_session.py` already own held-out reservation and administration. `src/learnloop/goals/exam_seeding.py:seed_exam_attempts` imports backdated outcomes and replays affected state; those later imports can change a **new** load estimate, never what an older forecast knew. None of these needs a second implementation here.

### 2.1 What the audits no longer describe literally

F4/F40's “no tomorrow anywhere” predates `next_practice` and the first-evening step 7. The full forecast remains missing. F4's “no daily amount” is a discoverability failure: the remembered amount already persists. F29's lack of a course identity is still borne out by the model; subjects and collections do not supply its one-budget semantics. Preserve these distinctions in the landing review.

## 3. Dependencies and landing boundaries

- **LS0–LS3, single course or uncategorized library:** can land without a course entity. Reuse the existing daily-plan and next-practice APIs.
- **LS4–LS5, course attribution and serving:** depend on the course-setup/graded-work/practice-exam stage defining stable course IDs and source/goal membership, including shared topics and unassigned material. This spec consumes that contract; it does not invent its storage. If it has not landed, ship the single-budget work and leave these steps explicitly pending.
- **First-evening step 7:** already implemented here. Extend its summary, calendar and refreshing, rather than layering a contradictory tomorrow line over it.
- **Settings-cleared stage:** consumes this same daily-amount action. Today must not depend on Settings being finished.
- **Progress by course:** F29 includes it, but the progress stage owns the view. Supply course IDs and accounting here; do not build a second Progress surface.

## 4. What the learner sees, step by step

### 4.1 One course, including the end of a day

1. Open Today. Above Begin: **“About 20 minutes a day”** with **Less**, **More** and **why?**. It starts with the remembered value without a setup question. Existing 25 remains the fresh-vault default unless the owner changes decision 1.
2. Beneath the current plan: **“Tomorrow: about … minutes of reviews currently scheduled. Next 7 days: roughly … minutes a day of reviews.”** Values come from §5, not illustrative fixed amounts. If minutes are unsupported, name the dated work and say **“Time estimate not available yet.”** Do not substitute zero.
3. Open Less or More. Show the same minute choices and **“Minutes a day”** exact entry in a small in-place panel, biased visually toward lower or higher choices respectively. Selecting an amount applies once; no confirmation dialog. Validate against the existing RPC's 1–600 minute range, with an in-place error rather than silent clamping. This avoids inventing a hidden reduction percentage (decision 2).
4. Show **“Daily amount changed to … minutes · Undo”** and refresh the plan/forecast from one host snapshot. Lowering the amount affects what is offered next and how much new work can be taken on. Existing reviews remain visible as scheduled work. If the old work is larger: **“More reviews are currently scheduled than this amount. This sets a shorter daily aim; the rest stays scheduled.”** A date-specific cold check remains available from its actual date; the UI does not claim it was rescheduled.
5. Increasing time adds room, not material. An empty library still says what is needed to make practice available. More never fabricates a question, promises a longer session, or automatically exposes a held question.
6. Finish. Keep the amount controls and forecast visible. Use one actual-session duration source for the finish headline, keeping estimated review minutes clearly labelled separately. “Done for today” is an invitation to return. Keep going remains a separate one-session extension; it does not silently replace the remembered daily amount.
7. Return tomorrow or after a gap. The same amount is selected. Re-entry may offer a smaller catch-up: **“A short catch-up today. Your usual amount is … minutes.”** The catch-up is the headline; its explanation holds the usual amount and optional lesson duration. Nothing describes missed days as debt.

### 4.2 Two courses, one budget

1. Once courses exist, Today says **“… minutes a day, shared across Algebra and Probability.”** Under the plan sentence: **“Planned so far: about … minutes Algebra, … Probability.”** Unallocated time is allowed. This is an estimate of the current plan, not a guaranteed division of the entire budget.
2. Each plan row and question header carries a quiet course name. A switch of course is visible before the next question, with no interstitial confirmation. A shared question says **“Algebra · also helps Probability”** but its minutes are charged once (§6).
3. Under **Change today's mix**, offer **Algebra first today**, **Probability first today**, **Only Algebra today**, **Only Probability today**, and **Both courses**. Do not ask for percentages or numeric priority. Automatic allocation is the default.
4. Selecting a course-first preference makes the next eligible ordinary block belong to that course. Selecting Only limits future ordinary work that day to that course. An answer already being written stays open and intact. A locked check/continuation is finished or explicitly left through its existing exit before a new scope applies; never cancel or substitute it invisibly.
5. The result names the choice and offers Undo. Tomorrow defaults to both courses again, while the daily amount persists. Other courses' work remains scheduled and visible in the forecast. Neither their due dates nor evidence is erased.
6. If nothing is eligible for the selected course, say **“Nothing ready for Probability right now”** with its cause and **Use both courses**. Never silently serve Algebra, and never treat the optional text under Something else as an applied instruction. A typed request may lead to these explicit controls; it must not claim success before the typed action has a receipt.
7. Goal dates influence the existing objective's valued uses. The plan may explain **“Algebra comes first because of your exam date”** only when that is the recorded reason. After the exam, no amount becomes zero and no course auto-completes.

### 4.3 On-demand explanation and failure states

- **why?** names which work is already scheduled, which estimate assumes repeating today's review intervals, how minutes are estimated, and why the current course split was chosen, in plain words. IDs, algorithm tags and technical records are one level deeper under **details**.
- A forecast read says **“Reading the week's estimate…”** without blocking Begin. Failure: **“Couldn't read the week's estimate · Try again”**; keep the last estimate labelled as older, or show none. A failed change keeps the previous amount and says **“The daily amount wasn't changed · Try again.”**
- No model connection is required for a due summary, minute choice or interval-based load estimate. Lack of duration evidence is distinct from lack of a model. No eligible work, writing in progress, waiting for the desktop, and a failed read have distinct states.
- Pointer and keyboard reach every control with a visible name. Use the existing keymap; no new global shortcut is required. Refresh in place without focus theft, red urgency, backlog badges or automatic navigation.

## 5. Forecast contract: dates, estimates and their limits

Use one read-only host snapshot of the active vault, clock, calendar, effective due population, durations and course membership. A read never builds/serves a plan, reserves items, logs an exposure, advances a follow-up or starts a model. `next_practice` already uses a read-only attach precisely because ordinary repository reads can have lazy writes.

Return two distinct quantities:

1. **Scheduled work:** the existing `next_practice` dated reviews/checks for tomorrow through the next seven local calendar dates. These are what is currently due/available, not what will definitely be served. Checks stay distinct, and selected check items are counted only once. Work without a concrete date stays undated. Writing, waiting and held work is described separately, with no assigned date or invented time.
2. **Approximate review load:** reuse `review_population`, `Estimator` and `projected_review_load` on the same snapshot with a seven-day horizon. This estimates repeated reviews using current intervals; it does not simulate future grades or predict new questions. Do not divide the stored 14-day admission scalar and call it a seven-day forecast. Due-day buckets and the scalar need not agree: the latter includes repeat reviews. Explain this under why?. Return a method/version label and basis for details, with supported minutes nullable.

The initial forecast excludes ungenerated work, future reading/lessons and unknown-duration checks. Say **“Reviews only; new reading and lessons can add time.”** where needed. Do not show a partial sum as the whole daily effort. For unsupported duration components, show the known scheduled work plus an incomplete-estimate state. Do not manufacture confidence bands or a claim that “about” is calibrated uncertainty. A more ambitious simulation is an owner decision (decision 3), not an implicit requirement.

**Less does not necessarily lower tomorrow's existing review load.** Update the preferred amount and proposed plan immediately, leaving scheduled load honest. The example in P5 is an illustration of a possible outcome, not authority to multiply workload by the budget ratio. Existing admission and the objective use the amount; any future reduction from admitting less material must come from those computations. No new fixed review multiplier, admission margin or course-balancing threshold is introduced.

The desktop's calendar owns day boundaries and daylight-saving changes. Both frontends render the returned date keys, not their own timezone's reinterpretation. Refresh after an answer, an applied minute/mix change, a source/goal/grade-import change, a vault switch and host midnight. Late replies from another vault or preference revision are discarded. Retrying a read has no semantic effects.

## 6. Shared budget and course accounting

The course-setup contract must supply stable membership for sources, goals and learning objects. Source sets and subjects must not acquire scheduling meaning incidentally. Preserve uncategorized work as **Other learning**, rather than silently attaching it to the nearest exam.

The existing objective ranks eligible actions across both courses using existing learned value/attention models. Do not run two independent full-budget plans and add them. The displayed split is the sum of the current plan's estimated work assigned to each course, with remaining budget shown only when useful. It is neither a quota nor a promised seven-day timetable.

For shared work, retain all benefiting course IDs, but choose one accounting course: the explicit day selection if eligible, otherwise the membership selected by the course contract's stable attribution rule. Freeze that assignment on the planned/served block. The same review appears once in total load; course allocations plus Other learning equal that total. If the course contract lacks such a rule, resolve decision 4 before LS4; do not invent a goal-priority weight to decide it.

A course-only day filters future **ordinary** candidates before selection, consistently across the staged/numeric/model policies and their fallbacks. Apply it again at serving. A generated recommendation outside that scope cannot bypass it. Keep reserved exams and existing cold-check admissibility above every preference; neither “only” nor “more” can make a quarantined item ordinary practice. Pending duties from another course remain pending, with a plain explanation; a later legitimate cold attempt still uses the shared eligibility rule.

A first-course preference affects the next eligible block only, then automatic allocation resumes; the “Only” scope persists to host midnight unless changed. Store these scopes explicitly and show them. Do not overload `Goal.priority`, source-set priority, lane shares, or a free-text note.

## 7. Data and RPC changes

Names below are **proposed**, except `get_daily_plan` and `set_plan_minutes`, which exist.

| Surface/data | Contract |
|---|---|
| `get_plan_load` | Read-only versioned response: snapshot/as-of, host calendar, preference revision, course-membership revision if present, remembered minutes, scheduled date groups, nullable approximate review minutes, estimate basis/limitations, separate writing/waiting/held state. Return safe course/topic labels only; no question stems, answers, reserved-item IDs or held-out excerpts. Keep the richer internal next-practice IDs internal to its existing uses. |
| `set_plan_minutes` extension | Keep its current absolute-minute input usable. Add mutation identity and expected preference revision for retry-safe application/undo. Return authoritative amount, new revision and standing plan; a load read may follow without starting a session. Existing re-entry/extension behavior remains explicit. |
| `set_plan_course_day` | Typed course scope and optional first-course ID, local date, mutation ID and expected revision. Return applied scope or stale/conflicting state with no silent fallback. Check session/device ownership on writes. |
| Preference events | New append-only RAW_LEDGER of amount/day-scope changes, their previous value/revision, date, source surface, operation ID and optional undo-of. Unique operation ID plus request hash makes retries return the same RECEIPT; a changed payload under that ID is refused. Undo appends a new event and checks the current revision so it cannot overwrite a newer phone change. |
| Current preference head | Rebuildable DERIVED projection with one registered owner from preference events. Baseline existing vaults from the exact `remembered_minutes` precedence, once at activation; never guess past day-scope choices. Freeze effective preference and membership revisions in new plan/decision records. |
| Forecast storage | No persisted forecast cache is required in v1. Reads carry as-of/method/input revisions. If cached later, it is DERIVED with an invalidation key, not evidence; do not mutate old decision records to attach today's forecast. |

Register handlers through `src/learnloop_sidecar/registry.py`; desktop bridge changes go through `apps/learnloop-tauri/src-tauri/src/commands.rs`, `apps/learnloop-tauri/src/api/client.ts` and `dto.ts`. The phone uses the same registry through `src/learnloop_mobile/allowlist.py` with retry-safe read and idempotent writes, its existing DTO/client and ownership controls. No phone-specific solver or path-taking method. Session handoff must not double-apply a change.

## 8. Persisted meaning, migration and undo

Follow `docs/algorithm-change-playbook.md`; no fixed successor number is claimed here.

| Slice | Meaning decision | Migration/tag |
|---|---|---|
| LS0 visible choices and LS1 read-only forecast | No new scoring, scheduling or admissibility meaning. Preset 20/5 and labels are UI choices. A read does not change history. | No algorithm tag; no schema migration. Method/version the forecast explanation; no new identity pin unless extraction of shared code actually moves one. |
| LS2 versioned preferences and undo | Adds durable preference authority and retry semantics. Preserve serving equivalence for an unchanged amount. | Schema migration for ledger, receipt and head; classify roles and rebuild owner. No tag **only if** equivalence with the existing amount path is demonstrated. If precedence/activation changes choices, use an immediate successor and document the difference. |
| LS3 clearer duration/stop labels | Display only, reusing actual sources and existing stop behavior. | No tag/migration. Do not change the duration estimator under a copy fix. |
| LS4 course labels/accounting | Display-only attribution over the course contract; no evidence rewriting. | Add plan attribution storage if not already supplied; no tag for labels alone. Preserve old plans as unattributed rather than inferring historical intent. |
| LS5 course-day steering | Changes what can be selected/served and first-block ordering, even though replay of old answers is unchanged. | Immediate-successor algorithm tag and activation; migration for any remaining preference/decision fields. No kill switch. |

A persisted-meaning successor gets `algorithm_versions` constant/chain entry, `ops.upgrades.UPGRADES` activation, `EXPECTED_ACTIVATIONS`, effective-default golden decision and identity-pin review. Prepare the candidate projection and writer fence atomically; keep raw events/receipts immutable. Use copied synthetic databases for shadow/rebuild equivalence and predecessor-to-successor/recovery/idempotence checks. Choose an idempotent projection when only new decisions change; a whole-vault rebuild only if old derived history changes. Record the choice in the landing review.

Before activation, revert the landing. After activation, restore behavior with a successor or a pre-upgrade copy; never step a tag backward. Undo is a new preference event and cannot undo time spent, grades, exposures, or past selections.

## 9. Build steps, one landing each

| Step | Delivers | Depends on | Acceptance |
|---|---|---|---|
| **LS0 — amount always visible** | Keep current minute control after done; add 20/phone 5 and exact entry, clear daily-persistence copy. | Existing minute RPC | A fresh, finished, empty and re-entry Today can change/retain an amount on both frontends without a session starting. |
| **LS1 — read-only week estimate** | `get_plan_load`, shared due-summary reuse, seven-day approximation with supported/unknown states, Today and finish line. | LS0 | No database/model/serving side effect; same date/total on phone and desktop. |
| **LS2 — retry-safe changes and undo** | Preference ledger/head/receipts, absolute-minute action and revision-aware Undo on both clients. | LS0; LS1 for refreshed result | Retry and handoff apply once; stale undo preserves newer choice; unchanged amount serves equivalently. |
| **LS3 — one set of duration words** | Budget/plan/actual labels, short catch-up and lesson-offer sizing, forecast errors and refresh. | LS1–LS2 | F31's three example screens read coherently; less never pretends due work vanished. |
| **LS4 — course attribution** | Consume course membership; one accounting allocation; course labels and estimated split; no per-course planner. | LS3 and course-setup contract | Shared work counted once, Other learning retained; totals agree. |
| **LS5 — steer today's courses** | Typed first-course/only-course actions, common policy and serve filtering, decision revision binding, successor activation. | LS2, LS4 | The second course never appears after an applied Only choice; pending/open work is handled explicitly; tomorrow restores both. |

Each landing records changed behavior, remaining dependencies and relevant audit walk checks in `docs/reviews/`. No requirement here to run live models or use learner vaults; this drafting task runs no implementation tests.

## 10. Tests and walk acceptance for the build

Extend the relevant existing suites, not a duplicate planner test harness: `tests/test_next_practice.py`, `tests/test_daily_plan_admission.py`, `tests/test_daily_plan_rpc.py`, `tests/test_daily_plan_replay.py`, `tests/test_daily_plan_reentry.py`, `tests/test_mobile_allowlist.py`, `apps/learnloop-tauri/src/app/nextPractice.test.ts` and `apps/learnloop-tauri/src/screens/today/TodayPlace.test.tsx`.

- Freeze the clock across midnight, daylight-saving changes and differing frontend zones. Tomorrow/week date groups and seven-day basis match the host. Reads leave all rows and raw evidence unchanged, including lazily updated follow-up state.
- Show unknown durations, all-known durations, overdue effective dates, no reviews, checks without generated questions, held work and writing-in-progress. Repeated reviews affect the approximation, not the dated bucket counts. Protected stems/keys/sentinel IDs appear in neither load DTOs nor explanations.
- Compare identical inputs before/after exposing existing minute controls. Test an amount below completed work, a finished plan, a learner-stopped plan, re-entry and keep-going; changing a preference never resumes a learner-stopped session automatically.
- Exercise duplicate operation IDs, changed payload under an ID, crash after commit before reply, restart, stale forecast, stale undo and concurrent desktop/phone writes. Rebuild the preference head from its ledger, retaining receipts.
- Two-course fixtures cover disjoint, overlapping and unassigned work; automatic/first/only choices across all policy fallbacks; mandatory continuations; expired day scope; paused goals and a passed exam date. The total budget is never duplicated and no new course weights are introduced.
- Frontend component/accessibility checks cover pointer/keyboard, amount after done, a custom 20-minute choice, phone 5, refresh without losing focus, no-model/host-offline and recovery. Run the repository's applicable frontend/backend checks at implementation, with fake providers only.
- Re-walk **retainer**, **seasoned**, **returner** and **twocourses** over two simulated evenings (audit part 3 §8). Can each discover the amount, say what tomorrow's estimate includes, change it once, undo, and predict the next course? Repeat with a phone handoff. Use synthetic material only. Criteria: I2/I11, M2/M4, J3/J7/J10, O1/O2/O3/O5/O9 and H1/H4.

## 11. OWNER DECISIONS (recommended defaults; unanswered)

1. **Fresh-vault daily amount?** Recommended: retain the existing 25-minute default and remember explicit choices. The audit establishes a missing control, not evidence for a new universal duration. Learners can choose 5, 10, 20 or any valid amount without setup.
2. **What do Less and More do?** Recommended: open the existing amount picker in place, showing the current value and lower/higher choices plus exact entry; choosing applies with Undo. Do not invent a percentage reduction or train a new preference model merely for the buttons.
3. **How strong is the week forecast?** Recommended: scheduled-date summary plus the existing interval-based seven-day review approximation, labelled with its limits. No simulated future grades, automatic new-material counts or confidence bands in v1. A predictive rollout is a separate meaning review if requested.
4. **How should shared course work be accounted?** Recommended: one accounting course per planned/served block, with other benefiting courses labelled; explicit day scope wins, otherwise use the course-setup contract's stable attribution rule. Do not split a question's time twice or introduce numeric priorities. Settle that rule with the course owner before LS4.
5. **How long do course choices last?** Recommended: Only lasts for the current host-local day; First affects the next eligible block, then automatic allocation resumes. Daily minutes persist across days. Both are visible and undoable.
6. **Does a daily amount force an exact stop?** Recommended: retain the existing soft amount and voluntary stop/keep-going behavior. Say “about”, including when due work is larger. A hard time cap would change serving/continuation semantics and needs its own successor decision; it is not silently implied by “less”.

## 12. Checked, and not checked

Checked statically: the remembered-minute precedence/setter, minute visibility and presets, current due-summary contract and display, review-load formula/population, duration inputs, objective's remembered-minute input, course absence in current models, exam quarantine/import boundaries, sidecar registry and phone allowlist. Historical audits are read as historical observations; architecture notes are navigation, code is the authority for §2. No network, model, learner data, implementation change, test run or live walk was used for this spec.
