# Structured contracts, step 18: router guards

Status: **admitted router answers adopted for all five selectors; practice
joint/blind grading and split diagnosis remain unadopted**.

The existing parsers are the predicates: v1/v2 choice distributions and optional
sensor ID/range validation, v1 restraint probability, v3 per-option/reference forecasts and
v3 restraint. Existing probability domains, normalization and missing-v1-option
zero filling remain. Negative restraint, blank rationale and empty evidence lists
remain valid; a zero score is never reclassified as a failure.

Only calls with an active request gate adopt recovery. The router's normal
RouterSpend context supplies it, admits each physical request and records its
reservation. An ungated direct call has no new second-request authority. Both
attempts share the original elapsed-time budget and one TruncationRetry instance.
Checks run inside operation receipts before ANSWERED; a twice-invalid response
returns INVALID with no answer, preserving component fallback. Provider/schema
failure retains FAILED, timeout TIMEOUT and daily refusal SPEND. No router request
or reusable domain identity changed. No new hidden context enters corrections.

Fail-first: three tests showed empty choices returned as ANSWERED instead of
corrected/fallback. The adopted tests cover all five selected schemas, first
prompt/model equality, negative/default controls, bad→good, bad→bad, and daily
refusal based on settled usage. Existing request-parser and mixture fallback
regressions pass unchanged. There is no new reusable response or crash protocol.

Joint/blind grading admission is optional (`attempts/grading_admission.py`):
ungated doors remain skipped. Admitted per-sample grading and split-diagnosis
validation require their own adapters/baselines and are stopped, not implicitly
adopted by the router work. Options: finish those with exact blind-payload equality
and per-sample receipts, or retain the existing guards. No new criterion/score
semantics or schema wording were installed. An initial helper location under
`router` violated its leaf import boundary; it was moved to `daily_plan`, with
no golden/architecture waiver.

Files: changed `src/learnloop/daily_plan/router_runtime.py`; new
`src/learnloop/daily_plan/router_answer_contracts.py`,
`tests/router_contract_helpers.py`, `tests/test_router_answer_contracts.py`;
this record and shared status/ledger (SC-18).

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

Selector-test correction: the existing v2 sensor parser permits omitted sensor
rows. The new negative fixture initially treated empty sensor lists as invalid;
it now uses an unknown topic ID, which the existing parser rejects. A separate
control explicitly keeps empty sensor lists valid in one send. No parser or
production predicate was tightened to satisfy that mistaken fixture.

## Review fix round (Dec 1)

B1: on an admitted call `call_llm` reads `router_answer_contracts.readmission` (protection over the card's
shown attempts) before the first request and again before a correction; a change fails the component (`FAILED`)
with nothing resent. A spent, refused or failed correction returns the last answer, which the caller parses into
`INVALID` as before. Decision-level tests over five options (`test_router_contract_decisions.py`): late
correction, exhaustion, failed correction and protection change, each asserting the served block, the logged LLM
distribution and the replay of block and propensity from the log. Also found by this round's gate (ledger SC-27):
the predicate parsed with the schema's default parser, which reads the request's options; the follow-up gate's
request has none, so every LLM answer there failed the component (`test_ro5_landing` R5.1 failed since step 18).
`call_llm(parse=...)` now takes the caller's own parser as the predicate. Replaced: `test_router_answer_contracts`' refused
or spent correction case, which expected no answer and `SPEND`.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
