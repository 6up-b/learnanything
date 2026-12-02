# Structured contracts, step 8: generated questions and content

Status: implemented in the working tree on the four admitted paths below; ungated
paths explicitly skipped. No commit/index mutation. Base/tip remains
`a3831d1d48cdda461200654a6a709bb4de4c16dd`, branch `ai/structured-contracts-steps-8`.
The supplied untracked design is retained unchanged.

## Scope and declared predicates

| Path | Predicate, in order | Legitimate defaults retained |
|---|---|---|
| Prerequisite draft | Nonblank concept title, concept description, objective title, objective statement; nonblank edge rationale only when an asking objective was supplied | No asking objective means no owed edge rationale. No identity/score/judgment predicate added |
| Canonical-source exercise authoring with `admit` | At least one item; at least one item has a nonblank expected answer | Mixed batches still pass to the existing per-item guards. Source-owned statements, learning-object hints, facet/rubric fallbacks, honest skipped items and review policy are untouched |
| Admitted passage check | Nonblank question and expected answer; at least one citation from the supplied passage | Extra invalid citations still filter out downstream when a valid citation exists |
| Admitted selection check | Nonblank question; the existing `_expected_answer` must be able to derive the key | `next_step` and reconstruction use the book with an empty authored key; a verified source quote also supplies the key. Existing citation/following-span fallbacks remain |

These are output-completeness checks, not new evidence admissibility or automatic
content admission. Predicates use only parsed output and supplied request facts.
Fixed requirements use the shared correction format, never rejected output or
exception text. No rule requires `auto_apply`, a positive judgment, a non-null ID
where an existing fallback is valid, or prose for an unrequested edge.

The live-route design motivates empty/defaulted answers; this session captured only
synthetic failures, not new observations from a live model. No live-output claim is
made for an individual field.

## Admission, receipts and termination

Each adapter calls `checked_structured_call`. Its `send` enters the caller's existing
admission for each attempt, using the actual corrected prompt for its estimate.
The shared allowance owns no money: its permissive callback delegates the reservation
to `send`, and the enclosing physical request gate still runs before the send.

- Prerequisite drafts reuse the same `TextBudget`/`ReviewSpend`. `TextBudget.request`
  now forwards an optional `retry=False`; only the correction sets it true. The
  existing physical-request collector still admits and reconciles provider schema
  repairs and transport retries. A fake-SDK test reaches four requests (malformed,
  repaired-but-blank, malformed correction, valid repair), all charged within one
  budget; a two-call cap stops before the third request.
- Exercise imports re-enter the same admission closure. `correction_in_flight()`
  charges the correction as a retry; no candidate is charged again. Existing import,
  shared-envelope, output-limit and physical-gate checks remain in force. Metered
  calls still use `single_request`; subscription provider recovery retains its rule.
- Passage/selection checks reuse one `SpendBudget`, daily receipt counter and
  `TruncationRetry` across both attempts. Only the first send charges a candidate;
  every further admitted attempt charges one call and retry. Contract correction and
  truncation share the existing two-call/one-retry cap. The correction's suffix is
  included in its token/cost estimate. Atomic daily admission still happens in the
  root-receipt start transaction, counting failed answers too.
- Where the client has a configured profile timeout, the adapter captures one
  monotonic deadline. First request `timeout_seconds` remains None; the correction
  receives the remainder, and the existing plan-provider hook sees that same
  deadline. No timeout constant was invented for clients without a profile timeout.
  Tests prove elapsed-deadline refusal and remaining-time propagation, not real
  streaming interruption. This newly bounds contract recovery; it is not a claim
  that background timing behavior is unchanged.

The shared check runs inside each operation receipt. A bad parsed answer has a
failed root receipt (`ContractRejected`) retaining raw output, while its completed
physical receipt still records the request and usage. A correction has its own
root/physical receipts and shared recovery provenance. Reader provenance names the
existing owner ID; ephemeral draft/import calls have no invented checkpoint key.

Two contract failures terminate without consuming a queued third answer. A provider
outage on the correction propagates unchanged. A malformed correction remains
`AIInvalidOutput`, with the original parse failure as its cause, preserving the
provider-failure category. Budget refusal/cancellation takes
the existing caller failure path. Exercise failures remain `ExerciseAuthoringError`,
reader failures `ReaderQuickCheckError`/`PassageCheckRefused`; a draft contract failure
is `AIInvalidOutput`, which the existing pipeline records as `draft_failed` and
`unmatched_prerequisite`. Citation exhaustion keeps the reader error category but
uses fixed wording without the rejected citation list.

No transport/provider retry code changed. The metered reader/import providers still
have hidden repair disabled; the prerequisite's existing per-physical admission
allows independent schema repair. No nested contract loop or fresh retry budget was
introduced.

## Reuse and restored drafts

Reader checks save only after the contract succeeds. A second call reuses the saved
question with no send. Failed checks release their existing claim and save no
question/checkpoint. A new independent learner/job invocation retains its existing
lifecycle; this change adds no durable recovery-state protocol to these services.

The prerequisite pipeline saves fresh drafts only after the checked call returns.
A final audit also found that pre-existing `progress.created.draft` bypassed this
boundary: a fail-first test actually created a blank-titled concept from a saved
draft. Resume now reparses and checks that draft before further writes. Invalid
saved drafts use the existing unmatched/draft-failed outcome without another send.
They are not redrafted or deleted: a partially completed creation may already have
written entities under the recorded IDs. Existing raw progress/previously written
content is retained; this task does not repair historical content. Existing valid
partial-creation resume tests still pass.

This is a deliberate domain-checkpoint exception to automatic discard-and-redraft:
there is no recorded original recovery/deadline state at this old boundary, and
reauthoring could change the meaning of already written IDs. The choice needs review
first. No reusable model receipt is read on these paths, so failed receipts cannot
resurrect an answer.

## Skipped paths and stopping boundary

The following have no second-request admission at their call boundary and remain
unadopted (SC-4). Their timeout, question count or generation limit is not permission
for another request:

- `reader_requests.request_reader_preset_synthesis` (section presets) and `request_reading_quick_check`
  (section checks).
- `probe_dialogue.request_probe_dialogue_turn` and
  `probe_instance_generation.request_probe_instance_surfaces`.
- `teach_back.request_teach_back_authoring`.
- `request_exercise_authoring(..., admit=None)` (Reader's ungated import).

Admission was audited in source for these skipped paths; only ungated exercise
behavior received a new dynamic characterization here. Existing section-check,
preset, and related behavior tests were run unchanged. Probe family trials belong
to step 10, not this content adoption.

Step 7 remains skipped pending the owner's aggregate/second-empty-build decision.
Step 6's tutor reply and teach-back question remain skipped under SC-1. Step 9 is
stopped before production changes; its separate record lists the persisted-identity
and admission decisions. Steps 10–22 were not started.

## Tests first, preservation evidence and assertion accounting

`AnswerSequence` extends `tests/structured_ai.py::StructuredClientFake` in
`tests/generated_content_helpers.py`. It ignores prompt instructions, parses queued
answers through the requested model, emits physical receipts/usage, and records
requests. The real transport executes the check. The schema-repair composition uses
the real OpenAI chat provider over `tests/openai_fakes.py` at the SDK seam. Nothing
opens a socket or makes a model call.

Before production edits, the first ten cases failed in 2.12s: five blank draft fields
and an empty exercise list returned as accepted; three invalid passage checks and a
blank selection question got downstream errors instead of a correction. The later
saved-draft test failed in 2.17s with `created_prerequisite` instead of
`unmatched_prerequisite`. These are fail-first observations, not xfails left in the
suite.

Preservation claims are limited:

- First prompt builders and wire schemas are unchanged; all identity pins pass.
  Each new valid-first control compares the full sent prompt with its existing
  builder, model type, isolation and unset timeout; its persisted receipt completes
  without a recovery note.
- Existing reader source-key, citation fallback, exercise per-item validation,
  truncation, and valid prerequisite resume tests pass without edits.
- Mixed exercise batches and absent-edge rationale controls explicitly prove the
  legitimate defaults above. Ungated exercise import still sends once and returns
  its original empty result to the unchanged downstream failure path.
- Provider production code has no diff. The four-request repair test demonstrates
  independent schema repair inside the original budget; existing failure propagation
  and request-gate tests cover admission/cancellation.

No pre-existing test assertion or fixture changed; no pin/golden was regenerated.
During test construction, eight new receipt assertions initially read an outer
observer that the caller's observer replaced. They were changed to read the actual
SQLite receipts, retaining the required statuses, counts, raw output, usage and
provenance checks. The new edge-rationale rejection test now explicitly supplies an
asking objective; a separate test asserts blank rationale is accepted without one.
No behavioral assertion was loosened to make an incorrect implementation pass.

## Commands and results

Every Python/tool command used this prefix after creating the four scratch dirs:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`T` below means that prefix plus `python -m pytest -q -n 1 -p no:cacheprovider`.
Commands ran sequentially. No killed run was retried.

| Command after prefix | Result |
|---|---|
| T `tests/test_generated_content_contracts.py` before adoption | 10 failed in 2.12s (expected fail-first) |
| T `tests/test_generated_content_contracts.py tests/test_identity_pins.py` | 380 passed in 18.34s |
| T `tests/test_generated_content_contracts.py tests/test_reader_passage_check.py tests/test_reader_active_reading.py tests/test_rw1a_composition.py tests/test_exercise_authoring.py tests/test_learner_text_gaps.py tests/test_learner_text_gaps_flow.py` | 108 passed in 10.88s |
| T `tests/test_generated_content_contracts.py` with expanded receipt tests | 8 failed, 31 passed in 2.97s (test observer mistake above) |
| Same after reading persisted receipts | 39 passed in 3.23s |
| T `tests/test_generated_content_contracts.py tests/test_identity_pins.py tests/test_structure_ratchets.py tests/test_test_layout.py` | 423 passed in 42.09s |
| T `tests/test_generated_content_contracts.py tests/test_reader_requests.py tests/test_reader_quick_check.py tests/test_reader_quick_check_failed.py tests/test_learner_text_gaps_composition.py tests/test_learner_text_gaps_review.py tests/test_learner_text_gaps_rereview.py tests/test_diagnose_review_spend.py` | 147 passed in 12.03s |
| T `tests/test_identity_pins.py tests/test_architecture.py tests/test_public_tip_guards.py` | 402 passed in 39.51s |
| T `tests/test_generated_content_checkpoint.py` before resume guard | 1 failed in 2.17s (expected fail-first) |
| T `tests/test_generated_content_contracts.py tests/test_generated_content_checkpoint.py tests/test_learner_text_gaps_flow.py tests/test_learner_text_gaps_review.py tests/test_learner_text_gaps_rereview.py tests/test_identity_pins.py` after resume guard and conditional rationale | 489 passed in 25.23s |
| T `tests/test_architecture.py tests/test_test_layout.py` | 21 passed in 45.56s |
| T `tests/test_generated_content_contracts.py` with malformed-correction category checks, before fixing callbacks | 3 failed, 57 passed in 3.99s (SC-6; fixed in production, assertions unchanged) |
| T `tests/test_generated_content_contracts.py tests/test_generated_content_checkpoint.py tests/test_reader_passage_check.py tests/test_reader_active_reading.py tests/test_rw1a_composition.py tests/test_exercise_authoring.py tests/test_identity_pins.py` after the final production fix | 488 passed in 22.96s |
| `ruff check` on all five changed source files and all three new Python test/helper files listed below | All checks passed! |
| `lint-imports --no-cache` after the final source change | Contracts: 55 kept, 0 broken. |
| `python .codex-scratch/prospective.py` (supplies the three new Python files to the structure scanner without staging them) | Prospective structure ratchets passed, including all three new Python files; index untouched. |
| `git diff --check` | exit 0, no output |
| `rg -n '/home/\|/tmp/'` over the new step records and Python files (extended-regex alternatives in the executed command) | no matches |

The initial targeted Ruff run also passed. The first prospective scan, before the
saved-draft test existed, passed with both then-new Python files. Import linting
passed both before and after the final source changes (55 kept, 0 broken). Scratch
was removed after the final checks.

## Files and limits

Step 8 source: `content/authoring/exercise_authoring.py`,
`content/authoring/source_exercise_import.py`, `diagnosis/text_gaps/judges.py`,
`diagnosis/text_gaps/pipeline.py`, `reader/reader_quick_check.py` (all under
`src/learnloop`). Tests: `tests/generated_content_helpers.py`,
`tests/test_generated_content_contracts.py`, `tests/test_generated_content_checkpoint.py`.
Records: this file, `docs/reviews/refactor-bug-ledger.md` (SC-2–SC-6), and
`docs/reviews/refactor-status.md`. Step 9 has its own stopped record. The supplied
design remains an unchanged new file for the orchestrator to retain.

Not runnable here: live/paid routes, socket-backed plan-provider integration,
browser/GUI flows and bubblewrap-dependent import/verifier tests. These were not
attempted. Full-suite, landing and arc-close gates, actual streaming deadlines,
physical billing and real process-crash behavior were not verified. No algorithm
tag, migration, config switch, parameter constant, private note, vault reference,
CLAUDE.md, credential, other checkout or network was changed/accessed. Scratch files
are removed before handoff. Git add/commit were not attempted as instructed; the
orchestrator owns the commit and co-author trailer.

## Fix round (Dec 1): where exhaustion ends

Owner rule: after the one re-ask the call ends where it ended before the contract. Of this step's families only the
prerequisite draft was accepted as returned before (SC-2): after the spent correction `judges.draft_prerequisite` now
returns the last draft (`last_answer_or` / `LastAnswer`), so the pipeline goes on as it did. Exercise authoring
(empty batch, no expected answer: the same `ExerciseAuthoringError`s the old code raised) and the reader passage and
selection checks (downstream errors before) really failed before and keep failing. Test
`test_a_twice_blank_prerequisite_ends_where_it_ended_before_the_contract` (fail-first: it failed with the fix
reverted); `test_twice_bad_never_sends_the_queued_third_answer[prerequisite]` now expects the draft. Not changed: the
resume check of a saved draft (`pipeline.py`, unmatched_prerequisite for a blank saved draft), which is not an
exhaustion; a first run can now create from a blank last draft that a resume would refuse.

## Review fix round (Dec 1)

After the one correction each family ends where its answer did before the adoption (`last_answer_or`): the
prerequisite draft and the exercise batch go back to their callers (creation; the import's own error), a reader
check to its own `ReaderQuickCheckError`. A correction that is refused (the budget, today's count, the deadline) or
fails for the provider hands the first answer back the same way; a cancellation still stops. A saved prerequisite
draft resumes its creation as before (the resume guard is gone): a blank draft still creates a blank-titled concept,
the pre-existing defect now ledger SC-25 (owner decision). The exercise import reads the selection's exam material
again before a correction (`readmit`); reader checks read no protection at send, so none is read again. Replaced
assertions: every exhaustion, refusal, deadline and failed-correction case of `test_generated_content_contracts`
(they raised where the old code returned or raised its own error) and `test_generated_content_checkpoint` (a saved
draft refused). Fail-first on the pre-fix tree: 22 of those cases failed.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
