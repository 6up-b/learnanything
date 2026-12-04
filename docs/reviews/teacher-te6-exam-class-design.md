# TE6: delayed checks as exam items (design, before code)

Owner's decision (Dec 3, 2026): "Treat delayed checks as exam items, so all help is refused; revise the design screens
accordingly to be flexible across both usages." Four review rounds of TE6 each found another door through which a
delayed lesson check's key or rubric reached the learner or a model before the answer, because TE6 guarded doors with
its own predicate (`followup_serve.delayed_access` and `learnloop_sidecar/delayed_check_doors.py`). This note says how
exam protection is represented today, how a published, unanswered delayed check becomes a member of that class, what
of TE6's machinery goes, and which doors the class itself did not cover (closed in the class, for both usages).

## 1. Exam protection today

There are two exam facts, and only one is about an item as such.

1. **Exam material** (spans, units, readings): `content.sources.exam_material` ("THE predicate"). An item is exam
   material when its own source lies in it (`item_exam_status`, `held_out_items`). Read by the source-side surfaces
   (teaching, retrieval, figures, the Reader, the leakage gate, imports). A delayed check has no source of its own (a
   generated short answer), so this fact never applies to it and is not touched here.
2. **An item held for a goal's exam**: an unreleased `exam_pool_items` row (`repository.reserved_exam_pool_item_ids()`,
   `exam_material.exam_reserved`). It is set when the goal's exam pool is reserved and ends when the pool is released
   (`release_exam_pool`, in `finish_exam`'s completion, or a withdrawal of shown items before the sitting). This is
   the fact the delayed check joins.

Who reads fact 2 today, and for what:

| Reader | What it does with an exam item | Kind |
|---|---|---|
| `learner_protection.withheld_items` (router card, chat read model, `reserved_questions`) | question and answers never in a model context; an author echoing it is refused (`WITHHELD_EXAM`) | model context |
| `adaptive_difficulty.protection` | not audited, forecast, given serve inputs or shown in history cards | model context (AD) |
| `instructional.policy.cold_administration_open` / `cold_notes` | the tutor grounds in nothing (`cold`), retrieval policy refuses (`exam_reserved` note), kept comparisons and figure offers skip it | help (partly) |
| `figures.protection` (prebuild ids) | no figure prebuilt from it | help |
| `workbench.compare_methods` | no compare-methods lines | help |
| `exam_material.serve_refusals`, `instructional.practice.refuse_protected_pick`, `serving_exclusions` | never served or picked outside its sitting | serving |
| `goals.exam_pool`, `controller_ownership`, `handlers.goals`, `dossiers` | exam pool semantics (strata, reservations, ownership, find_practice) | exam semantics |

**How an exam item is answered.** Only in a sitting (`start_exam` → `submit_exam_answer` → `finish_exam`). The exam
screen (`ExamScreen.tsx`) shows each item's presentation only (`exams._session_snapshot`: prompt, presentation, mode;
no key, rubric or hints), offers no hint, tutor or Ask ("no hints · no tutor · answers are final"), and the answers are
graded by the grader model (never self-graded). The key and rubric come back in the exam report after the finish; the
pool is released in the finish's completion, which is when membership ends and help reopens.

**What the class does not cover today.** An exam item is protected from help mainly because it is never *served*
outside its sitting: the help doors themselves (hints and the approach map, workbench help and "Check my work", the
explanation, the printed copy, teach-back, figures by id, rung variants, the inspector, the tutor's practice context)
do not ask fact 2 when called with an exam item's id. The tutor answers an exam item "cold" (no grounding) but still
puts its stem, key and rubric in its prompt. These are gaps of the class (section 5), not of TE6.

## 2. Can a single item outside a sitting be a member?

Yes, without touching persisted exam semantics: membership is a *derived* fact read from two ledgers, never a row in
`exam_pool_items`. No exam stratum, sitting, exam score or stored exam attempt changes; `reserved_exam_pool_item_ids()`
keeps its meaning (the exam pool's own reservations) for the exam-semantic readers. A delayed check is administered
alone, from Today, as "Check once": its administration is its own serve and answer, as a sitting is an exam item's.

## 3. The mapping (membership)

The class is **held for an assessment**: an item whose question an assessment holds until its administration ends.

| Item | Member | Ends |
|---|---|---|
| exam item: unreleased `exam_pool_items` row | yes (`exam`) | at the pool's release (unchanged) |
| delayed check, sealed (before its serve) | no item exists: nothing to hold (the sealed store's census) | — |
| delayed check, published, unopened (`reserved`) | yes (`check`) | at the answer |
| delayed check, opened, unanswered (`served_unanswered`) | yes (`check`) | at the answer |
| delayed check, answered | no: its feedback shows key and rubric | — |
| delayed check, withdrawn after its serve (exposed, missing `content_gone`, retired) | yes, for good: it is never served again and was never answered, so nothing reopens it | never |
| delayed check missing or exposed before its serve | no item exists | — |

**One fact.** `exam_material.held_items(repository)` reads the exam pool through the repository's own reservation
reader and the checks through `db.stores.assessment_hold` (SQL over `generated_probe_items`, `generated_probe_burns`,
`practice_attempts`, `lesson_delayed_checks`); `exam_material.held_items(repository)` and
`exam_material.held_item(repository, item_id)` are the class's predicate, beside `exam_reserved`.
`followup_serve.delayed_access` keeps the lifecycle states the item door needs (reserved, served, answered, withdrawn)
and reads them from the same store, so membership and the door's state cannot disagree.

**Ending at the answer.** A delayed check leaves the class when a `practice_attempts` row names it. That row is written
in `apply_attempt`'s transaction, so membership ends in the answer's own transaction: a reader that sees the attempt
sees the item released, one that does not sees it held. Nothing is written to end it.

## 4. What of TE6 goes, and what stays

Goes (the class covers it):

- `followup_serve.delayed_access.content_withheld_ids` and `may_show`, and their readers: AD's extra line in
  `adaptive_difficulty.protection`, `learner_protection`'s delayed block (held items are withheld as exam material),
  the inspector's own hidden set, the tutor's `DelayedCheckWithheld`/`refuse_withheld_check`.
- `learnloop_sidecar/delayed_check_doors.py` as TE6's module: the per-method refusal becomes the class's sidecar door
  (section 5), asked of an exam item and a delayed check alike, with one reviewed list of the methods that administer a
  held item.

Stays (TE6's own, not doors):

- the sealed store before publication and its census (there is no item to hold before the serve);
- the exposure rule at the answer (`attempts.delayed_check_exposure`) and the screen (`delayed_generated.screen`);
- the item door's own-check rule (`serving._delayed_check_refusal`: a delayed check opens only as its own Check once,
  once per device), as the exam handler's own rule opens an exam item only in its sitting.

## 5. The gaps, closed in the class (both usages)

1. **Help doors by id.** The sidecar door (`learnloop_sidecar/assessment_doors.py`, run by `registry.method` before
   every method whose parameters name an item) refuses a held item (`assessment_held`) unless the method administers
   it: the item doors, the answer and its draft and recovery, scheduling records, the exam's own answer
   (`submit_exam_answer`), and, once a delayed check is opened on the device, the learner's own step work beside it.
   Refused for both: hints, the explanation, the printed copy, teach-back, figure steps, rung variants, the tutor,
   discriminating answers, the inspector, edits. A method added later starts refused. The self-grade disclosure is no
   longer open: a held item is never self-graded (section 6).
2. **Model paths that name no item id.** Asked at the model boundary, in the core:
   - the approach map (`hints.map_builder.build_map` and `schedule_build_on_serve`): the background job on open
     (round 4's finding) never builds for a held item; a build already running asks again before it sends;
   - workbench help (`handlers.workbench_help._require`, every job: Check my work, hint, bridge, example; round 4's
     finding) and its delivery revalidation;
   - the tutor's context builder (`tutor_qa._build_context`, `ask_question`): a held item's practice or bound Reader
     question is refused before anything is written or sent (`HeldForAssessment`), for an exam item too (it used to go
     out "cold" with its key and rubric).
3. **The item DTO.** `serializers.practice_item_detail` carries no key, rubric criteria, fatal errors or hints for a
   held item (as the exam snapshot never did), and says why (`assessment_hold`).
4. **Model context and AD** need no new code: they read the class (section 4).

The census (`tests/test_assessment_hold_census.py`) fails when a module under `src/` that sends a model request reads a
practice item's key or rubric (`expected_answer`, `grading_rubric`, `rubric_for_item`, `resolved_rubric`) without
consulting the class, outside a reviewed list whose every reason names a test that checks it; when a module builds
the grader's prompt from a vault item without consulting the class, outside the reviewed administration paths; and
it pins the sidecar door's reviewed open list (round 6).

**D4b (Today's plan preview).** The class does not hide exam stems in the plan: an exam item is never in it. The
preview of a published check's question (never its key or rubric) stays: decided by the owner on 2026-12-04
(TE6-D4b, pinned by a behaviour test on the desktop, the phone and the TUI).

## 6. Answering a held item

- Graded by the grader model only, never self-graded: the key is never shown before the answer is recorded. When
  grading is unavailable the submit is refused (`grading_unavailable_held`, retryable) and the answer stays in its
  draft, as an exam answer waits for its grader. This removes the self-grade disclosure path for delayed checks
  (`record_self_grade_disclosure` leaves the open list); the own-disclosure exemption stays for other items.
- The attempt is recorded by the ordinary path (`apply_attempt`), as before; membership ends with it.

## 7. Screens: one no-help presentation

One component, `HeldNotice` (desktop `components/HeldNotice.tsx`; the phone's twin in its practice screen), one plain
sentence, chosen by the hold's kind, shown where the help controls would be:

- a check: "This is a check: no hints, tutor or worked help. Help comes back once you answer.";
- an exam: "This is an exam: no hints, tutor or worked help. Help comes back once you finish it.".

Components:

- `PracticeScreen.tsx`: with `item.assessmentHold`, no hint button or ladder, no Ask/tutor, no "as printed" page, no
  figure offer, no explain or teach-back hand-off, no self-grade; the Check once banner gives way to `HeldNotice`;
  Work in Steps stays (its help is refused by the door).
- `ExamScreen.tsx`: its "no hints · no tutor · answers are final" line becomes `HeldNotice` with the exam kind
  (answers are final stays as its own words).
- Phone `practice/QuestionScreen.tsx`: no Hint with a hold; the notice line; the refusal code joins the codes that
  return the learner to Today.
- `api/dto.ts` (desktop) and the phone's DTO: `assessmentHold: { kind: "check" | "exam" } | null`.

The wording passes the learner-text deny-list (`src/fixtures/learnerText.ts`).

## 8. The protection matrix

The delayed rows should equal `6.exam-reserved` wherever membership applies (the model-context, help and DTO columns:
LP, AP, AD, LC, CO, RF, KY) and differ where each usage has its own administration (RT/OT/PK/SS/FD: an exam item is
served only in its sitting, a delayed check only as its own Check once), and where a column asks about source material
or a vault-wide reading a delayed check does not have (its `-` cells).
