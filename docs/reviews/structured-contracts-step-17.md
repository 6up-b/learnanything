# Structured contracts, step 17: prefetch recovery

Status: **section/gap prefetch judges adopted; maps, hint writers/outcomes and
figure/rich authoring stopped without partial changes**.

Section predicate is the existing validator: at most the requested number of
supplied block IDs, no duplicates, probabilities in [0,1]. No selected block and
blank section goals are valid. Gap predicate is the existing nonblank goal and
probability range. No positivity or rendering success is demanded.

The former prefetch two-round loop is replaced by one PaidCalls checked call.
`FigureRoute.ask_checked` uses the existing route budget; MAX_JUDGE_ATTEMPTS still
bounds total operations. Its former second attempt is now represented as a retry,
not extra money. Protection is reread before admission, including recovery.
The first prompt remains `prompt([])`; only a correction gets the fixed suffix.
Rejected output is no longer a successful reusable raw checkpoint (SC-17).

The optional `PaidCalls.call(retry_failures=False)` retains this caller's former
terminal provider/truncation-failure policy. Its default preserves all other
PaidCalls callers. It is an internal call policy, not a configuration switch.
Provider-internal transport retries and schema repair retain their existing rules.
A double rejection sends exactly MAX_JUDGE_ATTEMPTS; failed providers send once.
The prefetch result's judge_calls counts admitted operations including correction.

Fail-first: both new receipt tests failed on completed rejected receipts. Final
prefetch service/boundary/protection regressions pass. The new empty-selection
control succeeds once and reuses the saved domain judgment. Existing protection
change tests verify the second request is withheld. An initial implementation
attempted to assign the read-only SpendBudget.caps property; fixed by declaring
its existing recovery slot when the route is built, without replacing the budget.

Assertion change: the old test of `problems_with_the_last_answer` inside the
second JSON context now asserts the shared fixed correction suffix beginning with
the byte-identical first prompt. The two-request and final-decision assertions
remain. Figure test decoding strips that suffix; no other assertion changed.

Remaining families need adapters for their existing render/downgrade/lease loops,
not nested PaidCalls retries. Map and outcome loops currently checkpoint raw
answers before validation (SC-23), and their feedback includes previous output.
Options: migrate each loop separately with its existing attempt accounting,
lease/protection rereads and terminal unsupported/unknown outcomes, or leave it
unchanged until that proof is ready. No new owner authorization is asserted needed.

Files: changed `src/learnloop/figures/{routes,prefetch}.py`,
`src/learnloop/practice_index/paid.py` (`retry_failures` only),
`tests/figure_fixtures.py`, `tests/test_figures_prefetch.py`; new
`tests/test_prefetch_contracts.py`; this record and shared status/ledger (SC-17/23).

## Shared limits and handoff

Starting/tip commit: `0c888ae45fe518cd3a180a4702a8fde78fb51580`. Changes are
uncommitted; the orchestrator owns one logical commit per group and the
`Co-Authored-By: Codex <noreply@openai.com>` trailer. No index mutation was attempted.
The supplied design and all earlier step records are retained unchanged.

These are synthetic fail-first observations using `StructuredClientFake` through
`tests/generated_content_helpers.py::AnswerSequence`, with actual transport
checks and SQLite receipts. They establish no new live-model observation.
Acceptance, recovery and receipts deliberately change; there is no blanket
no-behavior-change claim. Prompt builders, wire schemas and identity goldens have
no diff. Identity pins pass without regeneration. Existing local truth, safety,
scoring and filtering rules still run after completeness checks.

The shared recovery is bounded per invocation. PaidCalls revalidates saved raw
answers and completed receipts, links corrections to the original key and saves
accepted corrections there. A separate explicit invocation retains the existing
retry lifecycle; no new durable at-most-once correction claim is promised. The
router has no answer checkpoint. Offline probes reuse their domain draft rows,
not model receipts. Real process-crash recovery was not exercised.

Not runnable here: live/paid routes, socket-backed plan-provider integration,
browser/GUI flows and bubblewrap-dependent checks. They were not attempted.
Physical billing, live streaming interruption, complete landing/arc-close gates,
and the design's exhaustive all-entry-point registration remain unverified.
No network, credential/config file, other checkout or owner vault was accessed.
No algorithm tag, migration, config switch, new numerical policy constant,
vault-reference regeneration or CLAUDE.md edit was made. Scratch was removed
before handoff. See step 22 for the complete command/result log for this run.

Final review kept malformed corrections in AIInvalidOutput rather than translating
them into JudgeUnavailable: only failures caused by ContractRejected use the
existing invalid_output judge outcome. The added control sends exactly twice and
asserts that provider-failure category. The fake-SDK prefetch control also reaches
four physical requests (both schema repairs) inside two operations.

## Review fix round (Dec 1)

The judges read the old two rounds' saved answers free (`PaidCalls.saved_answer`): a valid first answer,
else a valid second-round answer; a failing first answer with no second one owes only the correction
(`PaidCalls.call(owed=...)`), never the first prompt again. Protection is still read per attempt (`revalidate`). The
prefetch test whose double turned valid when its queue ran dry is scripted.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
