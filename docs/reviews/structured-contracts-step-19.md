# Structured contracts, step 19: explicit optional output

Status: **relatedness declares an empty additional contract; the other optional
no-op call adapters remain stopped/skipped**.

`RelatednessV1(items=[], learning_objects=[])` is an honest no-relation judgment.
`relatedness.propose_subject` passes `contract=()` through the existing guarded
AD sender to PaidCalls. No tautological predicate, forced relation, positive
judgment or new null restriction was introduced. Local filtering/admission of
any proposed connections remains authoritative.

This has no invalid-answer fail-first case: inventing one would contradict the
optional-output contract. The real service test proves one request, completed
receipt without recovery provenance, and reuse with no second send. Existing
AD relatedness safety/proposal tests pass. A new fixture expectation was corrected
from the invented status `proposed` to the existing status `ok`; production was
not changed for it. Prompt/schema code and identity pins remain unchanged.

Graph structuring and append may validly do nothing; promotion may cover nothing;
negative family/equivalence/contamination judgments may be correct. Their separate
adapters are not migrated here. Epigraph rejection stays best effort and has no
second-request admission at this boundary. Options: declare their exact existing
no-op obligations with adapter-specific preservation tests, or retain them as-is;
do not use nonempty/positive predicates to force content. Step 16's listwise
negative controls cover only callers of the shared listwise service.

Files: changed `src/learnloop/adaptive_difficulty/{sending,relatedness}.py`; new
`tests/test_optional_answer_contracts.py`; this record and shared status. No new
bug row for an output that is explicitly valid.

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

## Review fix round (Dec 1)

Unchanged: `contract=()` sends no correction, so there is nothing to end, reuse or readmit.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
