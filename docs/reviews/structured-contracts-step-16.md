# Structured contracts, step 16: existing paid guards

Status: **adopted for dossiers, source query rewrite and the shared listwise
judge; the remaining paid guards are stopped at a clean boundary**.

Predicates reuse existing pure validators: dossier rendering needs a nonblank
covers entry and move; rewriting needs a passage or keyword; shared listwise
judging needs every supplied candidate represented. Negative judgments, no picks,
blank rationales, duplicates/extra rows accepted by existing coverage, and optional
dossier fields remain legal. Custom capture/transform validators still run locally;
they are not invoked as pure predicates. Their extra validation is not claimed
as migrated. No review_required/auto_apply predicate was added.

`paid_contracts.validator_contract` converts only AIInvalidOutput to a failed
predicate. Fixed requirements do not contain exception text or rejected output.
The PaidCalls adapter already supplied the budget, deadline, checkpoint and receipt
mechanism. Corrections charge one call/retry, never candidates again. Two bad
answers terminate even with a third slot available; zero retries sends once.
Dossier receipt planning also recognizes corrected receipts under the original key.

A fake-SDK test found a pre-existing shared-adapter defect: at the last operation
retry, a subscription correction lost its independent provider schema repair.
PaidCalls now distinguishes admission inside an existing subscription send from
admission for a new operation. Existing caller admission is rechecked with a
zero-operation estimate; physical request gates and deadline remain active.
Metered single-request behavior is unchanged. Malformed → repaired blank → malformed
correction → valid repair now uses four physical receipts, two operations, one
contract retry. This fix also applies to earlier PaidCalls adopters (SC-21).

Fail-first: after correcting invalid new fixture fields, the rewrite/listwise
checks failed on identical retry prompts, completed rejected receipts and a third
send. The dossier baseline was rerun against that file's original HEAD content,
then this run's edits restored: 3 failed, 6 passed. The schema-repair test failed
with zero generated dossiers before the fix. No other checkout was used.

Assertion changes: the existing dossier test's retries expectation changed from
2 to 1 because the owner permits only one contract re-ask; all failed-facet and
successful-facet assertions remain. The fake decoder strips only the new suffix.
A new receipt usage assertion was corrected to read the input_tokens column,
not the nullable usage_json field; it still requires 100 tokens per physical send.
New fixtures were corrected to use required dossier fields and `not_relevant`.

Stopped: direct legacy rerank/evaluation validators, instruction screens, reader
digest and AD forecasts have not been migrated. Digest/forecast checks can still
reject after a successful raw checkpoint (SC-22). Options: retain current behavior
until each adapter has fail-first and reuse tests, then migrate its existing
validator; do not add a blanket nonempty rule. This is unfinished implementation,
not a claim that those admitted callers need new owner permission.

Files: changed `src/learnloop/practice_index/{paid_contracts,dossiers,listwise,paid}.py`,
`src/learnloop/source_retrieval/queries.py`, `tests/practice_index_fakes.py`,
`tests/test_practice_index_dossiers.py`; new `tests/paid_guard_contract_helpers.py`,
`tests/test_paid_guard_contracts.py`; this record and shared status/ledger (SC-16/21).
The `retry_failures` argument in paid.py belongs to step 17's commit group.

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

Dossiers, query rewrite and listwise coverage keep their old ending (the validator's failure: facet failed,
the retrieval fallback, unjudged); their predicates equal the validators every caller already ran, checked caller by
caller for listwise. Reuse is free through `validate` alone. Dossiers and listwise read protection again before a
correction (`readmission`; a change fails the call as an unavailable model: `provider_failed`, `failed`); the
rewrite sends only the learner's question.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
