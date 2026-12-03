# Structured contracts, step 22: E0/E1 and diagnostic commands

Status: **audited through step 22; E0/E1 stopped without production changes;
classifier and latency commands skipped for zero recovery admission**.

`experiments/contextual_embeddings/callers.py::LiveRoleCaller.call` uses a file
checkpoint claim, ledger reservations and two transports: direct `client.structured`
(Messages) and common structured transport. `_from_checkpoint` and `_recover`
currently validate schema only. Empty generation/coverage may therefore remain a
usable result (SC-24, source inspection only). Ambiguous prior admissions block
resend unless a settled answer can be recovered. That rule must not be bypassed by
a generic new try/except or by changing the prompt-key identity.

No partial E0 wrapper was installed. Remaining implementation options: build a
role-specific adapter around the existing claim with durable owed/spent recovery
state, admit both transports through the same ledger, check before each receipt
finishes, validate old and corrected outputs and prove ambiguous crashes still
block; or retain the current harness until those tests exist. This is unfinished
adapter work, not an assertion that all E0 calls lack budgets or need new owner
permission. No benchmark predicate or extra experiment spend was invented.

The field classifier explicitly uses max_retries=0. Empty mappings are legitimate
uncertainty, and unknown mappings are recorded but not cached. The latency command
also has max_retries=0: each timed run is one measurement, and it already checks
`ok` and the requested ordinal. Neither command's run count authorizes another
request. They remain unchanged. A future adoption requires an owner-authorized
recovery envelope if correction is desired rather than a separate measurement.

This step has source inspection only, no new fail-first test or completed adoption.
The full all-entry-point coverage declaration test from the design is not delivered,
because multiple subfamilies remain unadopted. No registration claiming otherwise
was added. Step 7 remains skipped for the second-empty-build/aggregate rule; tutor
reply and teach-back question remain skipped under SC-1. Steps 9/10/14 and all
previous stopped records are untouched.

Files: this record, shared `refactor-status.md` and `refactor-bug-ledger.md` (SC-24).

## Commands and results for this run

Every Python/tool command used the prepared venv with the following prefix after
creating `.codex-scratch/{home,codex,cfg,tmp}`:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`T` below means that prefix plus `python -m pytest -q -n 1 -p no:cacheprovider`.
Tests ran one command at a time, explicit files only; no run was killed.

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

## Exact verification selections

These aliases expand only to the explicit file lists below; no full-suite or
name-filtered pytest command ran. Every T invocation used the prefix above.

- `P` = `tests/test_paid_guard_contracts.py`
- `F` = `tests/test_prefetch_contracts.py`
- `R` = `tests/test_router_answer_contracts.py`
- `O` = `tests/test_optional_answer_contracts.py`
- `Q` = `tests/test_retrieval_generation_contracts.py`
- `D` = `tests/test_offline_draft_contracts.py`
- `I` = `tests/test_identity_pins.py`
- `A` = `tests/test_practice_index_paid.py tests/test_path_contracts.py tests/test_compare_contracts.py`
- `G` = `tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py tests/test_public_tip_guards.py`
- `B` = `tests/test_practice_index_dossiers.py tests/test_practice_index_find.py tests/test_source_retrieval_search.py tests/test_figures_prefetch.py tests/test_figures_prefetch_review_fixes.py tests/test_figures_prefetch_boundary.py tests/test_router_r2b_requests.py tests/test_router_r2b_agreement.py tests/test_ad3_relatedness.py tests/test_diagnose_review.py tests/test_diagnose_review_spend.py`

| Command | Result line | Context |
|---|---|---|
| T `P` | `9 failed in 2.78s` | Initial fixture errors plus fail-first rewrite defects |
| T `P` | `9 failed in 2.80s` | Listwise fixture corrected; dossier still missing required fields |
| T `P I` | `3 failed, 376 passed in 17.46s` | Dossier fixture errors; pins pass |
| T `P` | `3 failed, 6 passed in 2.83s` | Dossier original HEAD file restored temporarily, with corrected fixture; then this run’s edits restored |
| T `P tests/test_practice_index_paid.py tests/test_practice_index_dossiers.py tests/test_practice_index_find.py tests/test_source_retrieval_search.py tests/test_path_contracts.py I` | `5 failed, 456 passed in 26.50s` | New usage-column mistake and old suffix decoders |
| T `F` | `2 failed in 2.73s` | Expected fail-first completed rejected receipts |
| T `P F tests/test_practice_index_paid.py tests/test_practice_index_dossiers.py tests/test_practice_index_find.py I` | `2 failed, 419 passed in 24.27s` | Read-only caps assignment fixed |
| T `F tests/test_figures_prefetch.py tests/test_figures_prefetch_review_fixes.py tests/test_figures_prefetch_boundary.py I` | `452 passed in 53.87s` | Prefetch/protection regressions |
| T `R` | `3 failed in 2.63s` | Expected fail-first empty router answers |
| T `R tests/test_router_r2b_requests.py tests/test_router_r2b_agreement.py I` | `388 passed in 18.46s` | Router correction/fallback |
| T `O tests/test_ad3_relatedness.py I` | `1 failed, 377 passed in 18.24s` | New fixture expected proposed instead of existing ok |
| T `Q` | `3 failed in 2.66s` | Expected fail-first empty generation/progress |
| T `Q O I` | `374 passed in 17.47s` | Generation and optional-output controls |
| T `D` | `4 failed in 3.42s` | Expected fail-first blank fresh/saved drafts |
| T `D tests/test_diagnose_review.py tests/test_diagnose_review_spend.py I` | `414 passed in 33.23s` | Offline draft regression controls |
| T `P` | `1 failed, 9 passed in 2.97s` | Expected fail-first subscription schema repair suppression |
| T `P F R O Q D A I` | `454 passed in 24.60s` | Combined tests after repair fix |
| T `G` | `38 passed in 57.74s` | Architecture/layout/ratchets |
| T `R D tests/test_diagnose_review.py I` | `1 failed, 419 passed in 34.26s` | New v2 fixture incorrectly treated omitted sensors as invalid |
| T `P F R O Q D A I` | `465 passed in 25.14s` | All router selectors and empty-sensor control |
| T `P F R O Q D A I` | `468 passed in 23.53s` | Final combined run, including dollar refusal and prefetch schema repairs |
| T `B G` | `230 passed in 113.45s (0:01:53)` | Final source regressions and guards |

Other checks:

- `ruff check` on all changed/new Python files (and existing contract test modules):
  initial two B023 errors from the loop batch capture; final `All checks passed!`.
- `lint-imports --no-cache`: initial `Contracts: 54 kept, 1 broken.` (router leaf
  boundary); final `Contracts: 55 kept, 0 broken.` after relocating the helper.
- `python .codex-scratch/prospective.py`: initial failure from the new offline
  helper joining an import cycle; final `Prospective structure ratchets passed,
  including 12 new Python files; index untouched.` after removing its back-import.
- `git diff --check`: exit 0. Machine-path scan of the changed/new tracked-target
  source, tests and records: no machine paths. Supplied design/previous records,
  CLAUDE.md, schemas, first-prompt builders and identity goldens were not edited.

No pre-existing assertion changed beyond the dossier retry count (2→1, owner's
contract limit) and prefetch correction-format assertion (old JSON feedback→fixed
shared suffix). New fixture/assertion corrections are itemized in steps 16–19.
No behavioral assertion was relaxed to accept a defective production result.
