# Structured contracts, step 21: offline probe drafts

Status: **valid-alternative and synthetic-error drafts adopted; paraphrases
explicitly empty-valid. Planted-scenario and judge adapters remain stopped**.

Valid alternatives require nonblank derivation and final answer. Synthetic-error
drafts require nonblank answer prose. No new correctness, criterion, evidence,
final-answer equivalence or positive-verdict requirement was added: the existing
verification/exclusion and blind grading remain downstream. Paraphrasing an empty
learner answer can honestly remain empty, so its additional contract is empty.

`ReviewRun.paid` now forwards `retry` to the existing ReviewSpend. The shared send
enters it separately for each attempt, estimating the actual suffixed prompt.
Metered physical schema repair/transport admission remains with the collector;
subscription repair keeps its existing rule. The profile's original deadline
bounds recovery when present. No arbitrary timeout or extra cap exists.

The operation rejects before its receipt closes and before the `drafted` row is
written. A failed correction records generation_failed with no reusable draft;
spend refusal still propagates to over_budget. Saved drafts are schema- and
contract-checked before reuse. An invalid saved draft is replaced only through the
normal generation path, with a new probe ID; a valid draft keeps its original ID
and is never regenerated. This intentionally changes stale-invalid-draft reuse.
The existing explicit-command resume policy is retained; no cross-command durable
recovery claim or receipt-to-draft replay was added.

Fail-first: four cases accepted or reused blank drafts. Tests now prove correction,
review and model receipts, two calls/one retry, zero-retry refusal, double-failure
without a saved draft, valid draft reuse and invalid saved draft rejection. Existing
offline review and ReviewSpend tests pass unchanged, including grading-failed draft
resume, excluded alternatives and negative judgments. No old assertions changed.
The prospective structure scan found a new import-cycle member; predicate declarations
were moved beside the probe models while the recovery helper stays dependency-light.
No structure golden was raised.

Planted scenarios already rotate learning objects and permit two drafts per wanted
case. A generic inner correction would multiply that outer allocation and alter
which requests the experiment runs. Options: implement an adapter consuming the
existing draft slot with an explicit rotation/terminal policy and bounded tests,
or leave planted generation unchanged. Judge verdict schemas need explicit
negative/abstention declarations and coverage tests; no positive requirement was
added. These subfamilies are unadopted, not silently declared complete.

Files: changed `src/learnloop/diagnosis/offline_review/{runner,probes}.py`; new
`src/learnloop/diagnosis/offline_review/draft_contracts.py`,
`tests/offline_draft_contract_helpers.py`, `tests/test_offline_draft_contracts.py`;
this record and shared status/ledger (SC-20).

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

M4: after the correction (or when the cap refuses it) the last draft is saved as `drafted` under its probe id
and goes to the verifier or the exclusion checks, a settled outcome as before. B2: a saved draft is reused as it is,
its probe id kept. Offline review reads no protection, so nothing is read again. Replaced: the saved-blank and
exhaustion cases of `test_offline_draft_contracts`.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
