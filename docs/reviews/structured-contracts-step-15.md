# Structured contracts, step 15: feature audits and teach-back summaries

Status: teach-back summary adopted in the working tree; feature audit stopped
before adoption with options below. No commit or index mutation. Starting and
final tip: `ac47806e5445918a2f435bc8585fdde1080fce39`.
The design and all earlier step records are retained unchanged.

## Read these decisions first

- This changes empty-summary acceptance and spend, not just implementation:
  a nonempty dialogue now owes at least one point that survives the existing
  clipping rules. One correction uses the router's existing daily guard and
  the remainder of the original timeout. Twice-empty or refused/failed recovery
  returns the existing no-summary outcome. No summary is saved on failure.
- Individual lists may still be empty. No positive assessment, particular quote,
  or prose in all three lists is required. A missing/blank transcript still
  sends nothing. This checks output completeness, not the truth of the summary.
- Invalid saved summaries are discarded by exact value on summarization; card
  reads filter unusable historical summaries without rewriting them. Valid
  summaries retain the original attempt/revision key and one-write reuse.
- Feature-audit nulls remain legal and unmodified. The design expressly reserves
  audit admissibility for a separate owner/version decision. SC-15 records the
  distinction between an all-null LLM response marked `ok` and the overall audit
  outcome, which is already `failed` when no dimensions were answered.
- Steps 16–22 are not started. This is a clean family boundary, with no partial
  changes to paid validators, hints, figures, grading or experiments.

## Declared predicate and request identity

`router_teach_back.SUMMARY_CONTRACT` declares `summary_content`: at least one
nonblank entry across `explained_correctly`, `missing_or_wrong`, and
`learner_words` **after** `_clip` applies the existing list and point limits.
An entry beyond the displayed list limit cannot make a blank card usable.
The fixed correction requirement is:

> Provide at least one nonblank point or learner quote within the requested list limits; individual lists may be empty, and every point must come from the dialogue.

Only the shared correction suffix carries this requirement. The first prompt
builder, wire model, route, isolation decision and first timeout are unchanged.
No rejected output, rubric, source answer or new learner context enters the
correction. The original summary key is supplied as recovery provenance, not
changed to include the correction prompt. No algorithm tag, migration, config
switch or numerical policy constant was added.

The design's live-route empty/default pattern motivated the synthetic cases.
No live-model observation was made here, and no claim is made that a live model
was observed returning each particular field combination.

## Admission, receipts, protection and failure

The checked call stays inside the original `RouterSpend.metered` context.
Every physical send, including a correction, provider schema repair or transport
retry, still gets the router's per-request estimate and atomic daily reservation
in its start receipt. The estimate sees the actual suffixed prompt. The recovery
callback does not supply money: the existing request gate admits the send.
Subscription routes retain the router's existing uncapped policy.

The existing `TIMEOUT_SECONDS` supplies one monotonic deadline from the original
start. First-request timeout is still exactly that value; the correction uses
its remainder. No fresh timeout or retry cap exists. Protection, held-grade
status and the grading revision are reread before recovery admission, including
provider repair admission. A newly protected or regraded dialogue sends nothing
further. There is no service-level cancellation callback to invent; existing
provider interruptions still take the logged no-summary path.

The contract runs inside `execute_structured_operation(check=...)`. A rejected
answer's root receipt is failed with `ContractRejected` and its raw output
retained; the corresponding physical receipt still records completed usage.
Correction has separate root/physical receipts, with the original key, predicate
and ordinal in `structured_recovery`. First-success receipts have no such note.
The fake SDK proves malformed → repaired-empty → malformed correction → valid
repair can make four independently admitted, receipted physical requests. A
daily cap that fits only the first two refuses the correction before a send.
Providers, transport code and their retry rules have no diff.

Two parsed rejections leave a queued third answer unused. Malformed correction
remains `AIInvalidOutput`; provider and interruption errors retain their types;
deadline exhaustion is `AITurnTimeout`. All use the existing service's logged
failure/None path. Spend refusal retains its existing daily-guard log/None path.
There is no empty success substituted for any of these failures.

## Reuse and its limits

Only a checked answer is clipped and saved as the existing summary envelope.
The original checkpoint key, metadata fields and revision association remain.
Calling summarize again after a correction returns None without another send,
as it does after a valid first answer. Unusable cached content no longer blocks
replacement; exact-value deletion retains the repository's concurrency behavior.
The card read applies the same completeness predicate to historical summaries.

This service has no receipt-to-answer replay path, and this change adds none.
Failed receipts cannot be read back as answers by it. A corrected summary that
was saved is reused; a crash after a successful receipt but before its summary
save retains the existing possibility of another explicit invocation paying
again. There is no new durable recovery claim or at-most-once protocol across
invocations/process crashes. The single correction bound is per invocation.
These are explicit limits, not a claim of complete crash recovery.

## Feature audit stopped with options

`adaptive_difficulty/feature_audit.py::llm_prompt` explicitly permits null when
the question does not let the model tell, and requires unrequested dimensions
to be null. `FeatureAuditV1` defaults every dimension to None. `_llm_fallback`
sets `llm_status=ok`, saves the raw response and records only values in the
requested dimension's vocabulary. `_audit` then reports `failed` if no dimension
was answered. The first answered judgment per dimension/version is canonical;
forcing a non-null answer or rejecting partial judgments changes persisted
admissibility. This is not merely missing display prose.

Proposed predicate, **not installed**: every requested dimension has an explicit
answer or permitted abstention, while unrequested dimensions remain nullable.
The schema/defaults currently do not give a uniform post-normalization omission
versus abstention distinction across providers. This source inspection is not a
new runtime or live-route proof for feature audits.

Options for the owner/orchestrator:

1. Keep audits unchanged in this identity-preserving series and proceed to step 16.
2. Specify omitted-dimension versus explicit cannot-tell semantics, partial audit
   acceptance and the failure status. Decide the persisted-meaning/version
   treatment separately under the algorithm-change playbook. If an explicit
   disposition requires a schema or first-prompt change, authorize that identity
   change separately before adopting the shared step.

No non-null predicate, schema change or pin adjustment was slipped into this step.

## Tests, assertion accounting and preservation evidence

`tests/summary_contract_helpers.py` uses the existing `AnswerSequence`, which
extends `StructuredClientFake`. It ignores prompt instructions, parses queued
wire answers and emits physical usage receipts. The real summary service,
transport, SQLite receipts and router daily gate execute. SDK composition uses
`tests/openai_fakes.py` with the real OpenRouter chat parser; no socket is opened.

Before source changes, the first three cases failed: empty and whitespace-only
answers were accepted/saved in one request instead of corrected; a saved empty
answer prevented a fresh request. Those assertions are unchanged and now pass.
SC-14 records both fresh and restored defects. All 21 new cases pass, covering
legitimate empty individual lists, displayed-list limits, blank transcript,
safe suffix/provenance, usage/reservation receipts, corrected checkpoint reuse,
invalid cache replacement, historical card filtering, double failure, provider
failure/interruption, daily refusal, suffix estimates, remaining/elapsed deadline,
regrade/protection refusal and independent provider schema repairs.

No pre-existing assertion, fixture, golden or pin was changed. No new assertion
was weakened or corrected to accommodate a failing implementation.

Preservation claims are narrow: full first-prompt equality, schema, timeout,
isolation and absent recovery provenance are asserted by three valid-first
controls. Identity pins pass unchanged. Existing teach-back card, held/regraded
summary, protected-work and full-dialogue/clipping tests pass without edits.
No blanket claim is made about unchanged timing, spend, historical empty-card
contents or empty-answer acceptance.

## Commands and result lines

Every Python/tool command used the following prefix after
`mkdir -p .codex-scratch/{home,codex,cfg,tmp}`:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`T` denotes that prefix followed by `python -m pytest -q -n 1 -p no:cacheprovider`.
Every pytest command ran alone with explicit files. No run was killed.

| Command after prefix | Result |
|---|---|
| T `tests/test_summary_contracts.py` before source edits | 3 failed in 2.32s (expected fail-first) |
| T `tests/test_summary_contracts.py tests/test_identity_pins.py` after adoption | 373 passed in 17.04s |
| T `tests/test_summary_contracts.py tests/test_router_r2c_teach_back.py tests/test_router_r2bc_landing.py` | 29 passed in 8.35s |
| T `tests/test_summary_contracts.py` with SDK/estimate/protection controls | 21 passed in 3.50s |
| T `tests/test_summary_contracts.py tests/test_router_r2c_teach_back.py tests/test_router_r2bc_landing.py tests/test_identity_pins.py tests/test_structured_contracts.py tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py tests/test_public_tip_guards.py` on final source | 483 passed in 64.12s (0:01:04) |
| `ruff check src/learnloop/daily_plan/router_teach_back.py tests/summary_contract_helpers.py tests/test_summary_contracts.py` | All checks passed! |
| `lint-imports --no-cache` | Contracts: 55 kept, 0 broken. |
| `python .codex-scratch/prospective.py` | Prospective structure ratchets passed, including both new Python files; index untouched. |
| `git diff --check` | exit 0, no output |
| `rg -n '/home/\|/tmp/'` using extended-regex alternatives over the changed source, new tests and this record | exit 1, no matches |

The normal structure scan sees tracked files. A separate checkout-local scratch
script adds both new Python files to its tracked-file list in memory and runs
the same ratchet comparison; it does not stage files or modify a golden.
Checkout-local scratch was removed with the prefixed venv Python after verifying
that it was a nonsymlink immediate child of the checkout: `Removed checkout-local
.codex-scratch.`

## Files, remaining work and limits

One logical step-15 group for the orchestrator:

- Changed source: `src/learnloop/daily_plan/router_teach_back.py`.
- New tests/helper: `tests/test_summary_contracts.py`, `tests/summary_contract_helpers.py`.
- New record: this file.
- Shared records: `docs/reviews/refactor-bug-ledger.md` (SC-14/15) and
  `docs/reviews/refactor-status.md` (step 15 and remaining boundary).

Steps 16, 17, 18, 19, 20, 21 and 22 remain not started. Step 7 stays skipped
for the owner's first-build/second-empty rule. Tutor reply and teach-back question
stay skipped under SC-1; the ungated generated-content calls stay skipped under
SC-4. Steps 9 and 10 stay stopped, step 11 scope stays stopped under SC-9, and
step 14 stays skipped for SC-13. Their source and records were not changed.

Not runnable here: live/paid routes, socket-backed plan-provider integration,
browser/GUI and bubblewrap-dependent tests; none was attempted. Real streaming
deadlines/cancellation, physical billing, process crashes, concurrent correction
claims, full-suite/landing/arc-close gates remain unverified. Feature audit is
source-inspected only. The required live-route walk remains the orchestrator's.

No network, private configuration, credential file, other checkout or owner
vault was accessed. No vault references were regenerated and CLAUDE.md was not
edited. Git add/commit were not attempted, as required by the linked-checkout
restriction; no post-source-commit identity run exists because no commit exists.
The final source was tested with identity pins. The orchestrator owns the commit
and `Co-Authored-By: Codex <noreply@openai.com>` trailer.

## Review fix round (Dec 1)

M5: the predicate owes a point or quote only when the transcript holds the learner's own words
(`learner_spoke`: a nonblank opening explanation or answered follow-up); every list is "up to" its limit. After
the correction, and when it is refused, out of time or fails, the clipped summary is saved as before, empty
included. B2: a saved summary (empty too) is reused, and old empty summaries reach the card, as before. The
admission's protection checks became `readmit`, which refuses the correction (no summary saved) when the grade is
held, regraded or newly protected. Replaced: every test in `test_summary_contracts` that expected an empty answer to
leave nothing saved, a saved empty summary to be bought again, or an old one to be hidden.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
