# Structured contracts, step 13: project candidates and stage answers

Status: adopted in the working tree, uncommitted. Starting and final tip:
`f3b7bc1d6a435899baa514659278ee30306cbf85`. No index mutation or commit.
The design and previous step records are retained unchanged.

## Read these decisions first

- Empty candidate batches now get one correction instead of immediately
  finishing as `under_probed`. Incomplete closed-book answers and grades now
  fail their model receipt and get one correction before stage completion.
  This changes acceptance, spend and failure behavior; it is not a
  behavior-neutral refactor. SC-12 records the defect.
- Grading coverage is exact, as specified in step 13. In addition to the
  existing missing/duplicate checks, an extra unknown grade ID now triggers
  correction. Closed-book coverage was already exact. Neither contract
  changes score, verdict, clamping, generic-question rejection or evidence
  interpretation for a complete answer.
- Candidate completeness means a nonempty batch, not a requirement that
  every candidate be valid. Blank questions/keys, bad citations and other
  invalid candidates still receive local invalidity verdicts. A batch whose
  candidates all fail those checks still legitimately ends `under_probed`.
- Recovery credit is per logical call within one command. Accepted results
  resume through the existing persisted stage rows. Failed stages remain
  pending and retain the existing explicit-command retry/failure-attempt
  lifecycle. There is no new durable correction claim, raw-answer checkpoint,
  or corrected-receipt replay mechanism. No claim of at-most-once sending
  across crashes or independent commands is made.
- Step 14 was audited next and skipped for missing recovery admission; its
  separate record gives options. Steps 15–22 have no partial implementation.

## Declared predicates

`projects/answer_contracts.py` keeps declarations separate from wire schemas
and prompt builders. All three production calls in `projects/probes.py` pass
a contract to the project runtime (which is distinct from practice PaidCalls).

| Call | Predicate | Legitimate defaults retained |
|---|---|---|
| Authoring | `candidate_batch`: at least one candidate when the request count is positive | Fewer than requested; per-item invalid candidates; local evidence and citation checks; no forced admission |
| Closed book | `closed_book_coverage`: exactly one answer per supplied question ID, no duplicate/unknown ID | Explicit blank answers and inability-to-know prose still reach the existing grader |
| Grades, both closed-book and owner responses | `grade_coverage`: exactly one grade per supplied item ID, no duplicate/unknown ID | Incorrect/partial/correct verdicts, zero scores and blank feedback; existing score clamp |

Requirements are fixed model-safe lines appended only by `correction_prompt`.
No rejected output, provenance label, learner history or new hidden context is
included. The closed-book correction still contains only its original
questions and the coverage requirement; the grader retains the original
blind item payload. No predicate forces positive judgments or non-null IDs
where an existing fallback is valid.

The live-route design motivates these schema-valid empty/default patterns.
This session used synthetic responses and made no new live-model observation.

## Admission, receipts, failures and reuse

`projects/ai_runtime.py::PaidCalls.call` now has an opt-in contract and
feature-owned failure mapping. The previous admitted operation is extracted
into `_send`; each shared attempt enters it separately. A contract-free call
still uses that one operation. No provider or transport implementation changed.

Each correction estimates its actual suffixed prompt, charges one call and
one retry to the same command budgets, and charges zero new candidates.
The existing physical-request observer still admits metered schema repairs
and transient retries separately. Subscription schema repairs retain their
existing physical-request exception; logical contract corrections still use
the command's call/retry caps. There is no fresh envelope, cap, constant or
configuration switch. The allowance's `admit` delegates reservation to `_send`;
the provider's existing observer remains the authority for physical repair.

The configured client timeout, when present, supplies one monotonic deadline
for the logical call. The first request keeps `timeout_seconds=None`; the
correction receives the remainder. Clients without that timeout get no
invented deadline. Cancellation is checked by the existing SpendBudgets
before sending. Metered estimates include the correction suffix; tests
refuse a cap that fits two original prompts but cannot fit the correction.

The shared check runs inside the operation receipt, after raw output is
recorded. A rejected parsed answer has `status=failed` and
`error_type=ContractRejected`; its physical receipt honestly records completed
usage. A correction has a separate operation/physical receipt and the shared
predicate/ordinal provenance. Its request key is null because this runtime
has no reusable raw-model request key. `diff_id`, owner and stage disclosure
still identify the work. Correction disclosure records its actual byte count;
successful-first disclosure is unchanged.

Contract exhaustion becomes `GenerationError` with fixed, output-free wording
that the answer is incomplete and the stage stays pending. This preserves
the existing generation failure category and lifecycle, not the old detailed
missing-ID error text. Deadline exhaustion is `AITurnTimeout`; a malformed
correction is `AIInvalidOutput`, preserving its cause; provider and interruption
exceptions propagate. Spend refusal retains `over_budget`; cancellation retains
`cancelled`. A second contract failure bypasses provider outage retries and
leaves a queued third answer unused.

Candidate/verifier rows, closed-book answers and grades still commit through
their existing stage transactions, only after an accepted result. Resume
tests stop at the next stage's budget admission, reopen generation and prove
the corrected completed stage is not paid again. Owner-response grading
similarly preserves the submitted answer and reuses its completed grade.
Failed receipts are never read as answers by this runtime. Historical stage
rows and already completed diffs are not rewritten or invalidated.

## Fail-first and preservation evidence

`ProjectSequence` in `tests/project_contract_helpers.py` extends the existing
`AnswerSequence`/`StructuredClientFake`. It ignores instructions, reparses
queued answers through the requested wire model, and emits physical receipts
with usage. The helper inserts an already-captured synthetic diff and bundle;
it invokes no Git command and reads no external repository or user vault.

Before production edits, all three service tests failed: authoring stopped
after one request rather than the expected four-stage/correction sequence;
closed book stopped after two; grading stopped after three. Authoring silently
accepted empty candidates as `under_probed`; the other two rejected downstream
after successful operation receipts, without recovery. These assertions remain
unchanged and now pass. The extra-grade-ID defect was found by source audit;
the added unknown/extra/duplicate cases demonstrate its final rejection.

All 36 new cases pass. They cover all three corrections and double failures,
call/retry/token/dollar refusal, cancellation, remaining/elapsed deadline,
failure categories, exact suffix/provenance/disclosure, retained raw output,
physical usage, stage resume, owner-response grading, explicit blank answers,
zero/negative judgments, invalid-candidate handling and exact first prompts.
The real OpenAI chat parser over the fake SDK demonstrates four requests:
malformed → repaired-but-empty → malformed correction → valid repair.
Metered accounting charges four calls/three retries; subscription accounting
charges two operations/one retry. A two-call metered cap refuses the correction
after the first schema repair. All sent requests have physical receipts.

Preservation claims are narrow: prompt builders, wire schemas, model settings
and identity material have no diff, and all identity pins pass unchanged.
The valid-first service control compares all three full sent prompts, models,
initial timeout and isolation flag, and requires completed receipts with no
recovery note. Explicit blank closed-book output, incorrect zero-score grades
and local invalid-candidate controls pass. Providers and transport have no diff;
schema-repair composition is tested at the fake SDK seam. No blanket equality
claim is made for behavior, timing or newly rejected outputs.

No pre-existing assertion, fixture, pin or golden changed. No new assertion
was loosened. Ruff initially found one unused test import; it was removed
without changing assertions or production behavior.

## Commands and result lines

All Python/tool commands used this prefix after creating scratch directories:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`T` below means that prefix plus `python -m pytest -q -n 1 -p no:cacheprovider`.
Each pytest command ran alone, with explicit files. No run was killed.

| Command after prefix | Result |
|---|---|
| T `tests/test_project_contracts.py` before adoption | 3 failed in 1.28s (expected fail-first) |
| T `tests/test_project_contracts.py tests/test_identity_pins.py` after adoption | 373 passed in 18.10s |
| T `tests/test_project_contracts.py` expanded controls | 36 passed in 1.64s |
| T `tests/test_project_contracts.py tests/test_identity_pins.py tests/test_structured_contracts.py tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py tests/test_public_tip_guards.py` | 486 passed in 59.13s |
| `ruff check src/learnloop/projects/ai_runtime.py src/learnloop/projects/probes.py src/learnloop/projects/answer_contracts.py tests/project_contract_helpers.py tests/test_project_contracts.py` | Initial: 1 unused import; final: All checks passed! |
| `lint-imports --no-cache` | Contracts: 55 kept, 0 broken. |
| `python .codex-scratch/prospective.py` | Prospective structure ratchets passed, including three new Python files; index untouched. |
| `git diff --check` | exit 0, no output |
| `rg -n '/home/\|/tmp/'` (extended-regex alternatives) over new Python files and step records | exit 1, no matches |

The prospective structure check adds all three new Python files to the existing
scanner's tracked-file list in memory, without staging or changing a golden.
Checkout-local scratch is removed with the venv Python after checks; the script
asserts it is a nonsymlink immediate child of the checkout before deleting it.

## Files and limits

One production-family commit group for the orchestrator:

- Changed source: `src/learnloop/projects/ai_runtime.py`,
  `src/learnloop/projects/probes.py`.
- New source: `src/learnloop/projects/answer_contracts.py`.
- New tests/helper: `tests/test_project_contracts.py`,
  `tests/project_contract_helpers.py`.
- New record: this file. Shared records: SC-12 in `refactor-bug-ledger.md`
  and step 13 in `refactor-status.md`.

Step 14's separate documentation group is listed in its record. Step 7 remains
skipped for the owner's aggregate/second-empty-build rule; tutor reply and
teach-back question remain skipped under SC-1. Step 8's ungated calls remain
skipped under SC-4. Steps 9 and 10 remain stopped with their recorded options;
step 11 scope remains stopped under SC-9. No changes were made to them.

Not runnable here: socket-backed plan-provider integration, browser/GUI flows,
actual bubblewrap isolation and live/paid routes. Existing Git-backed project
test files were not run: their fixtures invoke `git add`/`git commit` in new
repositories, contrary to this task's checkout-only Git restrictions. The new
project service tests use synthetic stored captures without Git. Real process
kills, streaming interruption, physical billing, full-suite/landing/arc-close
gates and those existing project regression files remain unverified.

No network, live model, credential, private configuration, other checkout or
owner vault was accessed. No vault reference was regenerated or CLAUDE.md
edited. No algorithm tag, migration, config switch or numerical policy constant
was added. Git add/commit were not attempted; the orchestrator owns commits and
the required co-author trailer. Identity pins were run on the final source;
there was no source commit requiring a post-commit run.

## Review fix round (Dec 1)

M2: the grade predicate checks missing and duplicate ids only, the stage's own two checks; an extra unique id
is no longer re-asked (closed-book answers keep rejecting unknown ids, as before). M3: the authoring stage takes
`last_answer_or`, so an empty batch settles `under_probed` after the correction, and also when the correction is
refused by the caps or the money, runs out of time or fails. Projects read no protection at send (the bundle's
redaction is fixed at capture), so nothing is read again. Replaced: the empty-authoring, extra-grade, refused,
deadline, schema-repair and failed-correction cases of `test_project_contracts`.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
