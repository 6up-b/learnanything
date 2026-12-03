# Structured contracts, step 12: comparisons and workbench checks

Status: adopted in the working tree, uncommitted. Tip remains
`3f264e4404`; no index mutation. The design and all previous step records are
retained unchanged. Step 13's separate project runtime was inspected only;
steps 13–22 have no adoption or partial implementation in this change.

## Read these decisions first

- Empty or incomplete comparison/check answers now get one shared correction,
  then the existing failure outcome if the correction fails. This deliberately
  changes acceptance, spend and publication; it is not a behavior-neutral refactor.
- Completeness is separate from truth and safety. Explicit `unchecked`,
  `not_addressed`, negative method verdicts and no differences remain valid.
  Quote verification, leak replacement, symbolic validation, unknown-row filtering,
  reference protection and reveal bookkeeping stay local. Passing the contract
  never asserts that a quote, verdict or transformation is correct.
- Workbench's operation budget is limited to the session slots remaining when
  the call starts. Previously its retry loop could use all three operation slots
  even with only one session slot left. Schema repairs remain inside their
  existing operation and keep their separate allowance. This is not a new
  cross-process session reservation protocol; concurrent independent invocations
  retain the existing race. Ledger SC-11 records the scope.
- Existing published domain rows remain readable. Raw model checkpoints and
  completed model receipts are revalidated by the step-11 PaidCalls adapter;
  this change does not rewrite historical comparisons or shown checks.

## Declared predicates

| Call | Obligation | Legitimate outcomes retained |
|---|---|---|
| Source comparison, v1 | At least one nonblank contribution for each supplied source ref; every requested perspective appears in a supplied source's nonblank contribution or `missing_perspectives` | Empty relations; missing perspectives; quote rejection after the contract; extra/duplicate contributions still handled locally |
| Source comparison, v2 | Nonempty points, each with a nonblank label; each point covers every supplied source with an explicit `not_addressed` cell or a quoted cell with nonblank line; every requested perspective appears exactly as spelled | Every cell can be `not_addressed`; no positive claim or relation is required; quote/holder verification and local point dropping remain |
| Workbench check | Every supplied live step number has a response | All steps `unchecked`; blank reasons, absent map/transformation fields, unknown verdict fallback and extra/duplicate rows retain local handling |
| Method comparison | Explicit empty additional contract: the wire schema requires both boolean verdicts | Either value of either boolean and an empty differences list; invalid difference rows still filtered locally |

Coverage requires the supplied IDs to be present, not unique output rows. It does
not replace the existing duplicate/unknown-row behavior. Pairwise relation
completeness and substantive prose quality are not new predicates here.
These predicates repair the design's empty/default-output failure pattern using
the existing prompts' obligations; this sandbox run provides synthetic evidence,
not new observations of a live model for each field.

`source_retrieval/compare_contracts.py` and `workbench/answer_contracts.py`
hold declarations outside prompts and wire schemas. Requirements are fixed text.
Only the correction appends the shared suffix; no rejected output or hidden
context enters it. No schema, first-prompt builder, model setting, algorithm tag,
migration, config switch or numerical policy constant changes.

## Admission, receipts, reuse and termination

Both source-comparison variants use their existing PaidCalls instance: two
operations, one retry, the same candidate/pair limits, deadline, operation cost
cap and service daily envelope. Candidate/pair charges are first-attempt-only
in the existing adapter. In particular the bad→good service test succeeds while
the candidate cap equals the number of supplied sources; charging them again
would exceed it. The corrected prompt is included in token estimation.

Workbench CheckRoute passes the opt-in contract to that same adapter. Its existing
three-operation/two-retry caps are bounded further by the remaining session calls;
the daily envelope remains unchanged. No new recovery money exists. A session
refusal retains `session_capped`; daily refusal retains `capped`; check exhaustion
retains `unavailable/check_failed`; method-comparison failure keeps the reference
shown and releases its existing claim. Cancellation is consulted before a new
attempt. Configured timeout bounds the correction by the remaining time, while
the first request retains its unset timeout. No timeout is invented for clients
without a profile timeout.

The first implementation rechecked CheckRoute.problem inside the admission
callback. Inspection showed that this could count the current operation against
its own schema repair at a full session cap. Before handoff this was replaced by
the remaining-operation budget. Real chat parser/fake SDK tests prove one
operation can still make its schema repair at a one-operation session cap, and
two operations can make four schema/contract requests at a two-operation cap.
The providers and shared retry implementation have no diff. Existing transport
retries remain governed by their existing rule and the caller's budget.

The contract runs inside the operation receipt. A parsed rejection has a failed
root receipt with `ContractRejected` and retained output; its completed physical
receipt retains usage. Correction has its own root/physical receipts, original
request-key linkage and deterministic suffix hash. Only accepted output is
checkpointed under that original key. Two contract rejections do not consume
the queued third answer, even when CheckRoute's normal retry cap has room.
Malformed, provider-failed and interrupted corrections retain their existing
failure categories (`interrupted` is also the receipt status for cancellation).

The tests exercise accepted checkpoint reuse, invalid saved-answer and old
completed-receipt rejection, and reuse of a correction's receipt after removing
its accepted checkpoint to simulate a lost save. A source comparison reopens
without another comparison request. Workbench prompt identity includes its
request/assist ID; a distinct learner check is still a distinct invocation.
The shared adapter's allowance is per invocation, not a durable global claim.
No real process-kill or crash-proof at-most-once sending claim is made.

## Fail-first evidence and assertion accounting

Before production changes, the three real-service tests failed with `assert 1 == 2`:
v1/v2 source comparisons returned `ok` and the workbench check returned `ready`
after accepting an empty answer in one send. Those assertions remain in place.
SC-10 records the defect. `ComparisonSequence` extends the existing
`AnswerSequence`/`StructuredClientFake` in a helper with no `test_` prefix.
It returns queued schema-valid emptiness independently of the instructions;
the real transport checks it and writes receipts. No browser, socket or model
is involved. The schema-repair controls use the real OpenAI chat parser over
`tests/openai_fakes.py`, with a synthetic subscription billing classification.

No pre-existing test assertion, identity golden or pin was changed or weakened.
The shared source-service fake now explicitly returns `not_addressed` cells for
the remaining books in its invented-quote point and points for unfulfilled
requested perspectives. Its decoder reads the original JSON before a correction
suffix. The existing one-call, missing-perspective, quote-dropping and Keep
assertions remain unchanged and pass.

New-test development corrections: moved the source-reopen assertions back to
their source test after a misplaced insertion; passed a PracticeItem rather
than its string ID to `rubric_for_item`; corrected the new cancellation receipt
assertion from `failed` to the exact existing `interrupted` status; corrected
the new SDK test's config import. No production behavior was changed to satisfy
those fixture errors. Ruff found an omitted `zip(strict=...)` and the decoder's
now-unused import; the helper now requires equal-length fixture lists and the
unused import is removed.

Preservation evidence is narrow: unchanged prompt/schema code plus passing
identity pins; exact full first-prompt equality and no recovery note on the
valid-first workbench control; all-not-addressed source and all-unchecked
workbench controls; all four method-verdict combinations with no differences;
unchanged existing source quote/policy, workbench leak/symbolic and method reveal
tests. Near the session cap, the workbench's declared receipt cap is intentionally
smaller. This record does not claim receipt bytes or all behavior are unchanged.

## Verification commands

Every Python/tool command used the supplied environment prefix after
`mkdir -p .codex-scratch/{home,codex,cfg,tmp}`:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`T` below means that prefix plus `python -m pytest -q -n 1 -p no:cacheprovider`.
All pytest commands ran one at a time with explicit files; no run was killed.

| Command after prefix | Result |
|---|---|
| T `tests/test_compare_contracts.py` before production changes | 3 failed in 3.22s; all three accept empty in one send |
| T `tests/test_compare_contracts.py tests/test_identity_pins.py` after initial adoption | 373 passed in 18.36s |
| T `tests/test_compare_sources.py tests/test_reader_ca4_table_by_point.py tests/test_workbench_check.py tests/test_compare_methods.py` | 4 failed, 57 passed in 25.94s; incomplete old v2 fixtures and their suffix decoder, corrected as above |
| T `tests/test_compare_contracts.py` with expanded tests | 6 failed, 17 passed in 4.16s; new fixture/assertion mistakes listed above |
| T `tests/test_compare_contracts.py tests/test_compare_sources.py tests/test_reader_ca4_table_by_point.py tests/test_workbench_check.py tests/test_compare_methods.py` | 84 passed in 25.28s |
| T `tests/test_compare_contracts.py tests/test_identity_pins.py` with SDK controls | 2 failed, 394 passed in 18.69s; wrong new config import, corrected |
| T `tests/test_compare_contracts.py tests/test_compare_sources.py tests/test_reader_ca4_table_by_point.py tests/test_workbench_check.py tests/test_compare_methods.py tests/test_path_contracts.py tests/test_practice_index_paid.py tests/test_identity_pins.py` | 489 passed in 41.84s |
| T `tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py tests/test_public_tip_guards.py` | 38 passed in 55.73s |
| T `tests/test_compare_contracts.py tests/test_identity_pins.py` after final source/fixture cleanup and the explicit all-not-addressed control | 399 passed in 18.87s |
| `ruff check` on all eight changed/new Python files | Initial: 2 errors (fixture zip and unused import); final: All checks passed! |
| `lint-imports --no-cache` | Contracts: 55 kept, 0 broken. |
| `python .codex-scratch/prospective.py` | Prospective structure ratchets passed, including four new Python files; index untouched. |
| `git diff --check` | exit 0, no output |
| `rg -n` machine-path scan over all new source/test/record files | no matches |

The prospective scanner supplies the four new Python files to the existing
tracked-file scanner in memory, without staging or changing a golden.

## Files and stopping boundary

One logical commit group for the orchestrator, with its required
`Co-Authored-By: Codex <noreply@openai.com>` trailer:

- Source, changed: `src/learnloop/source_retrieval/compare.py`,
  `src/learnloop/workbench/check.py`, `src/learnloop/workbench/compare_methods.py`.
- Source, new: `src/learnloop/source_retrieval/compare_contracts.py`,
  `src/learnloop/workbench/answer_contracts.py`.
- Tests, changed: `tests/source_service_fakes.py`.
- Tests, new: `tests/compare_contract_helpers.py`, `tests/test_compare_contracts.py`.
- Records: this new file, changed `docs/reviews/refactor-bug-ledger.md` (SC-10/11)
  and `docs/reviews/refactor-status.md` (step 12 and remaining boundary).

Step 12 is complete. Step 7 remains skipped for the aggregate/second-empty-build
decision; the tutor reply and teach-back question remain skipped for SC-1.
Step 8's ungated presets/checks, probes, teach-back authoring and Reader exercise
authoring remain skipped for SC-4. Steps 9 and 10 remain stopped with their
existing options; step 11 scope remains stopped for SC-9. None was changed.
Steps 13–22 remain unadopted at this clean family boundary; the separate project
runtime in step 13 needs its own admission/stage-completion tests before edits.

Not runnable here: live/paid routes, socket-backed plan-provider tests, real
browser/GUI flows and actual bubblewrap-dependent integration tests. None was
attempted. Workbench symbolic regression tests use their existing fake runner or
no-sandbox path. Real streaming cancellation, billing, concurrent session-cap
reservation, process kills, full-suite/landing/arc-close gates remain unverified.
No network, live model, credentials, private configuration, other checkout or
owner vault was accessed. No vault reference was regenerated and CLAUDE.md was
not edited. Git add/commit were not attempted as instructed; there is no new
commit and no post-commit identity run to perform. Identity pins are run against
the final source instead. Scratch is removed before handoff.

## Fix round (Dec 1): after the correction, the pre-contract path

The landing gate found two e0 tests (`test_e0_review_round3.py::test_f20_*`) failing: before this step a comparison
whose answer had no lines was accepted (the ranking is the compared sources), and the contract made it
`compare_failed`. Owner rule: after the one re-ask the call ends where it ended before. Source comparison (both forms)
and the workbench checks now call `PaidCalls.call(..., incomplete="default")`: after the spent correction the last
answer takes the pre-contract handling (quote verification and publication; the check published), both receipts kept,
and a saved answer is reused without the contract. Tests: the two e0 tests pass unchanged;
`test_twice_empty_comparison_goes_on_as_before_the_contract`, `test_twice_omitted_steps_publish_the_check_as_before_the_contract`
and `test_workbench_saved_answer_is_reused_free_without_the_contract` replace the tests that pinned the failure. With
the fix reverted the e0 pair and the two workbench tests failed; the comparison test passed there too (its fixture's
empty answer is published either way), so the e0 pair is that family's fail-first.

## Review fix round (Dec 1)

Comparisons and workbench checks take `incomplete="default"`: after the correction, or when it is refused,
out of time or fails, the last answer is verified and published as before (status `ok` / `ready`), and saved, so a
rerun pays nothing. A saved workbench answer is reused free. Comparisons readmit protection before a correction;
the workbench check reads none at send (the learner's own item). The method comparison's empty contract is
unchanged. Replaced: the twice-empty, refused-envelope, session-cap, deadline and failed-correction cases of
`test_compare_contracts`, which reported failures the old code never had.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
