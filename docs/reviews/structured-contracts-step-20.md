# Structured contracts, step 20: retrieval-question generation

Status: **owner-run retrieval training question generation adopted; PF roles
stopped, and explicit invalid-output-as-failed-case calls skipped**.

The generator already requests questions for every supplied passage. The predicate
requires at least one question per passage surviving the existing text/support/
deictic-selection validation. Partial valid batches, fewer questions than requested,
and extra locally filtered entries remain valid. Later bank-ngram filtering may
still remove every question: it is not a model-correction predicate and the bank
never enters the suffix. No training score or split rule changes.

Both attempts use the command's original SpendBudget/caps; the suffix is estimated,
candidates are charged once, and each send has root/physical receipts. Before
attempts, cancellation and permitted passage keys are reread. Refusal/cancellation
stops before send. Rejected raw answers are not checkpointed or marked as completed
passages. Twice-empty returns failed with no questions/progress; cancellation
returns cancelled. A successful correction is written and a resumed command pays
nothing for those passages. Historical completed passage files are not rewritten.

Fail-first: all three cases accepted empty output, wrote zero-question passage
progress and reported complete. Final tests cover correction, call/retry/candidate
accounting, failed receipts, double rejection, cancellation and resume. Synthetic
vaults and explicit checkout-local data roots are used; no local model/index
process is launched. Ruff required binding the loop's batch in the admission
closure; the snapshot is now an immutable tuple.

PF's separate wrapper uses role identities and `retry_invalid_output=False` for
intentional failed-case accounting. Those paths receive no contract recovery.
Other PF generation/verifier calls remain stopped: they require role-specific
predicates and checkpoint tests at that wrapper, with honest unsupported/tie/
negative controls. Options: migrate permitted PF roles within the existing shared
caps, respecting False as terminal, or leave them unchanged. No extra experiment
allowance was inferred. This is incomplete implementation, not a blanket lack of
authorization for every PF role.

Files: changed `src/learnloop/source_retrieval/student_data.py`; new
`tests/retrieval_generation_contract_helpers.py`, `tests/test_retrieval_generation_contracts.py`;
this record and shared status/ledger (SC-19).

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

The final metered control reports enough real first-request usage to exhaust the
existing dollar cap. The correction is refused before send: one failed root
receipt, status capped, zero questions and zero completed-passage writes.

## Review fix round (Dec 1)

M1: `incomplete="default"`; after the correction, or when the budget refuses it, the old filter writes the
covered passages' questions and every supplied passage's progress. The prompt asks for questions for each passage,
so the predicate stays. A raw checkpoint left before its progress write is reused free. A cancellation still
stops the batch with nothing written. Replaced: the exhaustion and refused-budget cases that expected no progress.

Summary and per-family table: [structured-contracts-review-2026-12-01.md](structured-contracts-review-2026-12-01.md).
