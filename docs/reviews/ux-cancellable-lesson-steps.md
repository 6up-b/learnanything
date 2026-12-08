# UX stage: cancellable lesson steps (record)

The later stage named by the record of "Lessons you can find" ([`ux-lessons-you-can-find.md`](ux-lessons-you-can-find.md))
and by the ledger's UX-110 and UX-97. Its design is
[`ux-cancellable-lesson-steps-design.md`](ux-cancellable-lesson-steps-design.md) (Phase 1), which is with an adversarial
reviewer: K1 to K5 are not built. By the orchestrator's ruling only K0 (UX-97) is built so far.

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
