# UX stage: cancellable lesson steps (record)

The later stage named by the record of "Lessons you can find" ([`ux-lessons-you-can-find.md`](ux-lessons-you-can-find.md))
and by the ledger's UX-110 and UX-97. Its design is
[`ux-cancellable-lesson-steps-design.md`](ux-cancellable-lesson-steps-design.md) (Phase 1), which is with an adversarial
reviewer: K1 to K5 are not built. Design v2 ([`ux-lesson-steps-in-background-design.md`](ux-lesson-steps-in-background-design.md))
was reviewed too (verdict "redesign"); the stage's scope is with the owner. By the orchestrator's rulings only K0
(UX-97) and K2 (UX-115) are built.

Branch `ux/cancellable-lesson-steps`, cut from `origin/main` `40f568c66e` (head tag `mvp-0.87`). No algorithm tag, no
migration.

## K0: a named lesson is never swapped (UX-97)

**The defect.** `learner_action.choose` took the option whose ref matched and, failing that, any option of the same
kind. Both "Something else would help" panels send the ref they showed, so after the plan's lesson candidate changed
(another answer, another boundary) a lesson the learner picked opened on another topic, silently.

**The change.**

- `src/learnloop/daily_plan/learner_action.py`: for `kind == "lesson"` with a ref, the option is the lesson whose topic
  the ref names (`lesson_offer:<lo>`, or a bare id); none offered, the choice is refused `no_longer_available`
  (`STALE_LESSON_MESSAGE`) before anything is written: no preference row, decision, block or lesson. A choice with no
  ref keeps the plan's lesson. Other kinds keep their substitution (the orchestrator's ruling on the design's question
  7: lesson refs only). The sidecar's mapping is unchanged: `invalid_request` with
  `details.reason = "no_longer_available"`, on the desktop and through the phone host.
- Desktop (`apps/learnloop-tauri/src/screens/today/SomethingElse.tsx`) and phone
  (`apps/learnloop-mobile/src/practice/SomethingElse.tsx`): on that refusal of a lesson choice the panel stays open,
  reads the options again (the waiting line it already has), says *That lesson is no longer offered. Here is what the
  plan can do now.* (`role="status"`, in the panel's dim line), keeps the note as typed, and forgets the act's key, so
  choosing again (the lesson offered now, or anything else) is a new act. Every other failure is reported as before. On
  the phone nothing says the lesson waits on the desktop, since nothing was kept.

**Nothing written for the router.** The refusal is raised after the options are computed and before the first write;
the test compares every `router_*`, `attention_*` and `daily_plan*` table row for row, and the `lessons` count, before
and after, on all five surfaces.

## Verification (K0)

Fail first, against `40f568c66e`:

- `tests/test_ux97_stale_lesson_ref.py`: 6 failed, 2 passed (the five surfaces' stale-ref cases and "never opens the
  plan's current lesson" failed with *DID NOT RAISE*; "a current ref still opens its own topic" and "no ref takes the
  plan's lesson" pass on both, as they should).
- Desktop panel test with main's component: 1 failed, 13 passed (the re-read case).
- Phone panel test with main's component: 1 failed, 9 passed (the re-read case).

After the change (memory-capped scope, `-n 3`):

- `tests/test_ux97_stale_lesson_ref.py`: 8 passed.
- The 21 files `scripts/affected_tests.py --base origin/main` selects (the new file included): 760 passed.
- `tests/test_test_layout.py` and `tests/test_identity_pins.py`: 379 passed.
- vitest, desktop `src/screens/today`: 12 files, 267 passed (4 workers); phone `src/practice`: 10 files, 140 passed.
- `tsc --noEmit`: desktop and phone clean. `ruff check` on the touched Python: clean. `lint-imports --no-cache`: 56
  kept, 0 broken.
- References: `_scripts/generate_all.py` after the code commit `41f1340fad` rewrote 12 notes (the new test's import
  lists, `learner_action`'s and `SomethingElse`'s notes, the provenance rows), committed in `5ad2fc39b0`; a second
  run on that tree changed nothing.

Not run: the full suite, the durability lane, the arc-close gate, `cargo check` (no Rust touched), the desk harness.

## K2: a close by the learner keeps a saved, ungraded answer (UX-115)

**The defect** (pre-existing on main; the second design review's blocker 9). An answer to a lesson's check or quick
question is saved before its grader is called. When the grade failed (an outage, not the cap), closing the lesson
(*Close it* on Today, *Close the lesson* on the Lessons tab, *Stop the lesson*) closed it with that answer kept nowhere
the transcript shows. Only the budget close kept such an answer.

**The change** (`src/learnloop/teacher/service.py`). The budget close's writer is extracted as
`_keep_answer_unassessed` (its payload is byte for byte what the budget close wrote); `_close` calls it, inside its
transaction and before its checks and receipt, when the learner ended the lesson (`_closed_by_learner`: the reason is
`learner_stop`, or the lesson journaled `learner_stop`, which covers a Stop whose recap turn closes with
`goal_reached`), for the open check's and the open quick question's saved submission; each becomes the answer turn
marked `assessed: false`, `unassessed_because` = the close's reason, once (a turn with the same text already is that
answer), and the submission is dropped after the close. The view already shows such a turn with *Saved. This answer
wasn't graded.* No app change. A close the teacher or the code makes without the learner (`goal_reached` with no
stop, protection, contract failure) is unchanged: the ruling named the learner's closes.

**Persisted meaning.** One more learner row of the kind the budget close already writes, and nothing else: the test
compares a close with and without the hook (every table's count; the turn sequence) and finds only that turn (its row
and its payload's row) and the dropped submission. A quick question still retires with its lesson (an answer row does
not change a probe's status; only its result does). No tag.

**Verification (K2).** Fail first, against `9edc2cb795`: `tests/test_lesson_close_keeps_saved_answer.py` 11 failed
(the 8 behavioural cases with no answer row; the 3 guard cases name the new helpers). After: 11 passed. The 654 files
`scripts/affected_tests.py --base HEAD` selects (`-m "not arc_close"`, `-n 3`, run in four memory-capped chunks after a
single 4 GB run was stopped by its cap at 64%): 12,824 passed, 45 skipped, 1 xfailed, 0 failed. `ruff check` on the
touched files clean; `lint-imports --no-cache` 56 kept, 0 broken. References regenerated after the code commit
`89013b25f1` (17 notes, committed in `d524e4b415`); a second run on that tree changed nothing.
