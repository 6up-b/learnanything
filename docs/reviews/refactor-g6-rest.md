# G6 remaining surfaces and display accounting

Working-tree handoff on `refactor/g6-remaining-surfaces`, based on
`a45c878b270a1960442f80c32d7f31e69380529d` (mvp-0.77). No commits were made:
the worker was instructed not to attempt writes to this linked checkout's index.
The orchestrator should commit the logical groups below separately.

## Read these decisions first

- All five formerly inferred columns now execute their production boundaries on
  the existing matrix world. The only new protection defect demonstrated was
  G6-P4; its fresh and kept dose regressions failed before the fix.
- The phone's destination reads **E**. AD and desktop continue to read **H+ER**.
  Rejected fresh offers roll back their draw; existing draws are not rewritten.
- G6-P8 was already implemented at the starting tip. Its ten existing controls
  pass; no second fix or policy change was made.
- Display accounting is one structural extraction. Its deterministic writer
  payload/output snapshot is byte-identical before and after. This is not a
  delivery-acknowledgement change or a claim that all G6 landing gates passed.
- The requested location, `source_retrieval/display_accounting.py`, introduces
  a package-level tutor-to-source-retrieval edge. `pyproject.toml` explicitly
  allows that single edge in the frozen sibling-cycle contract. The new leaf
  does not import the tutor: overlap functions are injected. Import contracts
  and structure checks pass; the exception is a reviewable architecture decision.
- K6-12's equivalent paid work is now claimed in the existing database workflow
  table. The automatic refresh's **local day** retry policy remains as before.
  K6-10, K6-11 and K6-13 remain open for the reasons below. No algorithm tag,
  migration, identity golden or old evidence row was changed.

## Design checked against this tip

The whole G6 design, G6.2–3 and its G6.1/fixes/P8 records, the matrix and its
helpers, the G6/K6 ledger entries and the status row were read before editing.
The November design is not the implementation baseline:

| Design statement | Current implementation and treatment |
|---|---|
| G6-P1/P2/P3/P5/P6/P7 are open | Their fixes are present at the starting tip. The old ledger's “not yet landed” wording is historical. Existing regression tests remain unchanged. |
| TJ has no completed-result admission | `deliver_tutor` is wired into the job's delivery callback and checks current stored provenance. The previously inferred TJ S cells were stale; the new adapter exercises the existing refusal, including a second read. |
| Five columns are not driven | BS, DO, TJ, CM and FB now have adapters, with metadata read/SQL faults included. No column remains in `NOT_DRIVEN`. |
| G6-P8 is future work | The shared `has_item_bound_lead` check already covers the five specified exits. Existing practice and library controls are retained. |
| §6's dose witness uses an answered question | Current `open_questions` excludes answered questions. The reachable witness is an **unanswered** authored inquiry question with valid section/LO mapping and a real seeded draw. A kept draw must also carry the current protection epoch. |
| Remediation before a cold task is admitted by routine serving | The current matrix already pins `6.remediation × RT = W` after G2. It was not changed back to the design's S. |
| Held result/grade and feedback are exam-set questions | RD7's check veil and server guards remain separate. FB drives a real held workflow and its masked bundle, not E/H. No RD7 hold-class decision was made. |
| Teacher accounting is only an overlap loop | TE5 now requires the strict reveal writer, accepted-turn transaction and frozen exposed identities. The extraction preserves those, including `shown_vault_items` and the identity return in Teacher. |
| Synthetic setup may write through ordinary connections freely | The writer fence is active. New fixtures use repository APIs/atomic transactions; narrow SQL is confined to synthetic stored evidence, dependency corruption and lease-expiry tests. No writer fence was disabled. |

Other distinctions in the matrix (H versus E, item U versus AD's H+ER,
whole-reference versus located spans, intentional raw reading, and workflow
visibility) remain as the current code and existing matrix specify. In
particular, signal-heading neighbours are not incorrectly classified by finding
the same marker text in a different span.

## 1. Five production surfaces

The set names are the G6.2 table's names; the declarations already existed except
for DO's intentional destination-policy change.

| Matrix column | Declared surface/set | What the adapter observes |
|---|---|---|
| BS | `book_solution`: E | Real search/solution-region construction and the candidate refs at the matching-model boundary; no live judge. A solution lead is added only in this surface's fixture copy. |
| DO | `phone_dose_offer`: E (formerly H); upstream AD stays H+ER | Real phone handler, real deterministic selection and stored draw, real authored question; only the fixture's reading-to-LO map is supplied. |
| TJ | `library_result`: E | Actual completed-tutor delivery check over stored question/provenance, two reads, and unchanged stored result object. Existing job-wiring regressions also still run. |
| CM | `compare`: E plus caller policy | Actual comparison with a pinned target, verification-pool keys and final source keys, using the existing fake service model. |
| FB | `followup_feedback`: no exam set | Actual held workflow/view and `held_bundle`, both key and feedback masked, verdict retained. |

The clean controls must show their target (FB's applicable cell is instead the
held-workflow row). Source-set and SQL-read failures use the same faults as the
existing adapters. BS/CM record S if the target reached their model boundary even
when a later stage raises; a later refusal cannot hide an earlier exposure.
The first corrected run of the five columns, before the dose
fix, was `5 passed in 6.66s`; its DO baseline still showed the defect.

### Every changed existing assertion

There are exactly 27 changed matrix cells:

- DO S → W: `1.paper`, `2.exam`, `2.split-exam`. These are the demonstrated
  destination leak and its equivalent E-only cases, now refused.
- TJ S → R: `1.paper`, `2.exam`, `2.split-exam`, `3.held`, `3.unresolved`,
  `3.camel`, `4.unmarked`, `4.legacy`, `5.signal`, `5.unknown`,
  `6.1canonical`, `6.1block`, `6.2canonical`, `6.2block`, `6.3canonical`,
  `6.3block`, `6.4canonical`, `6.4block`, `6.5canonical`, `6.5block`,
  `7.reader-import`, `8.invalid`, `8.empty`, `9.switch-off`. These correct
  unexecuted expectations to the already-fixed production guard.

`test_protection_surface_sets.py` now compares the newly driven span surfaces to
their declared sets. FB is excluded only from that **span** comparison because
its sole applicable cell is a workflow hold. Added assertions explicitly pin its
`NO_EXAM_SET` declaration and held-feedback W cell. Fault expectations were added
for all five new columns: BS R/R, DO W/W, TJ R/R, CM R/R, FB W/W.
No other existing behavior assertion, identity pin or golden was loosened.

## 2. G6-P4 / G6.10: phone dose

The seeded E-only witness failed first in both forms: fresh and kept. The clean
control passed. The fixture finds a seed whose actual uniform draw falls inside
the `extra_question` floor interval; it does not stub `decide`, eligibility or
the protection view. The kept witness stores the current AD protection epoch.
The design's answered-question recipe was adjusted because it could not reach
the current eligibility path.

`reader_dose_offer` now passes destination identity to `_dose_offer`.
Immediately before serializing the selected question, phone admission reads E
over its extraction, anchors and cited span keys. The read is outside AD's
narrower projection via `suspended()`, **inside the existing savepoint**. Bad
JSON, non-list dependencies, malformed values and protected cross-reading keys
fail closed. Refusal raises through the savepoint, then returns an empty offer
with `reason=withheld` and no draw ID. A fresh unseen draw is rolled back; a kept
draw's complete row set stays identical. No new event or budget charge is made.

Tests assert prompt/key absence, identical pre/post dose rows, the same question
and key still offered on desktop, and a clean question still offered on phone.
This is a destination behavior fix, not an algorithm or stored-draw
reinterpretation. The phone host integration tests were written but not run in
this sandbox; exact node IDs are below.

## 3. G6-P8

No production edit was needed. `test_g6_p8_practice_leads` exercises reference/
linked fallback, Reader guard, pinned tutor, comparison and retrieved pool, with
practice and unbound-library controls. All ten pass as part of the matrix.
The separate upstream Reader verification finding G6-P9 remains open: final
answer refusal is not proof that the earlier verification model did not see it.

## 4. One display-accounting extraction

New `source_retrieval/display_accounting.py` owns the existing comparison,
retrieval, source-exposure, tutor and lesson writer logic. Existing call sites
retain admission, response construction, event IDs, and call timing. Library
keeps using `instructional.interventions.record_shown_spans`, now a re-export
of the moved writer. Tutor/Teacher pass their existing overlap functions, so
short-answer behavior is intentionally unchanged. Teacher still uses the strict
writer within its transaction and retains its exposed-identity collection.

Before moving source, `tests/display_accounting_helpers.py` captured the actual
writer-boundary payloads and selected public return fields on the matrix's real
fixtures. Only generated IDs and the clock are fixed. It exercises comparison,
primary/fallback retrieval's common writer (including empty retrieval), stable
span de-duplication, Teacher and an actual tutor call with a fake model. The
before and after canonical JSON files were **2,642 bytes, byte-identical**:

`SHA256 f75108176555e9095da8eef25d8e35142a916fe2b14dda0ac338f12b9750d63e`

The before snapshot is retained as a new file for review in
`tests/goldens/display_accounting.json`; `test_display_accounting.py` compares
the post-extraction bytes to it. This is writer payload and selected return
equivalence, not a whole-database or P-shadow/P-draw proof. Existing compare,
retrieval, library, Teacher TE1/TE5, tutor-chip and identity tests supplement it.
Strict-writer versus ordinary-writer failure policies were not unified.

Semantic follow-ons are **not included** in this extraction:

| Finding | What it would change | Boundary |
|---|---|---|
| K5-5 | Record terminal/inspector/key-giving hint displays that currently leave no reveal | Priming successor; explicitly out of scope, including `apps/`. |
| K5-6 | Short-key-aware tutor/Teacher answer overlap and Reader display exposure | Priming successor; amounts and coldness would change. |
| K5-7 | Include canonical exercises/book solutions and cross-LO same-family reveals in cold evidence | Cold-disposition successor. |
| K6-1 / DJ1 | Stable display identity, acknowledgement before display-dependent effects, idempotent acknowledgements | Persisted meaning/priming successor; generation is still not delivery. |
| G6-P9 | Filter a practice solution lead before Reader Find Sources verification, not only at the final tutor guard | Separate tag-free admission fix with fail-first model-context proof; remains open, not folded into the byte-identical extraction. |

## 5. K6-10 through K6-13

**K6-12: local coalescing fix.** `deliverable_path.judge` rechecks freshness and
claims equivalent goal/depth/state/bounded-prompt work atomically before the
provider. It reuses `judgment_work_claims` (already WORKFLOW), with owner/epoch,
600-second lease, existing heartbeat, and completion fencing. Another worker
returns `coalesced`; an expired worker cannot publish. Success is represented by
the existing path rows. Failure/cancellation releases work; an unreleased lease
expires. No new table, schema, algorithm or judgment identity is introduced.

The concurrency test blocks the first fake at the provider boundary and uses a
second independent Repository connection. It failed before the fix because the
second call returned `ready`. Afterward there is one paid fake call; a new
connection sees `fresh`. Transient failure, cancellation and expiry each permit
a subsequent retry, while the expired worker writes no path rows. A separate
automatic-refresh test pins the pre-existing policy: a transient failure uses
that context's local-day attempt; a new context may retry that same day.
Cross-process work coalescing does not turn that local mark into a durable daily
budget. The ledger explicitly leaves this policy distinction visible.

**K6-10 remains open.** Coverage's outer key still uses LO/candidate hashes, and
deliverable freshness still precedes bounded-prompt selection. Fixing the whole
row requires a deliberately versioned cache identity and rules for old evidence,
as the design says. Cache invalidation alone need not have an algorithm tag, but
it is not part of a byte-preserving extraction and the task's identity-pin stop
rule forbids quietly accepting moved pins. Options: authorize a versioned
bounded-input/ref-map cache identity with deliberate pin updates, or retain the
old identity with a separately versioned admission/freshness record. No partial
hash fix or golden regeneration was made.

**K6-11 remains open.** Existing logical judgment IDs and reuse bind durable
left/right ownership to request identity. Changing ownership requires the
design's persisted-meaning/version decision. Options: successor-owned logical
association rows over an independently reusable paid response, or an explicit
new judgment identity/version with immutable old rows. Neither is a local
coalescing fix; no migration or history rewrite was attempted.

**K6-13 remains open.** The counters are not one scope: Reader/note limits count
answered questions (pending/failure do not count); rolling cue limits count
durable root model-call receipts, including failed requests/retries; per-open
cue counts live in local session state. A correct fix needs reservation ownership,
scope identity, settlement and expiry/recovery at each physical admission. No
existing shared count-reservation abstraction spans those scopes. Reusing work
claims may avoid a migration, but work de-duplication alone does not reserve a
last count slot, and a common “consume on start” rule would change policy.
Options: specify per-scope reservations over the existing WORKFLOW table and
prove failed/cancelled/expired settlement, or approve a dedicated workflow schema
and migration. This is not asserted to inherently need an algorithm tag; it was
left open rather than introducing a new persisted counter interpretation.

## File groups for the orchestrator

1. Matrix: modify `tests/test_protection_surface_matrix.py` and
   `tests/test_protection_surface_sets.py`; add `tests/protection_remaining_helpers.py`.
   The same group contains DO's final expectation; if split before the phone fix,
   retain its three baseline S cells until the next group.
2. Phone fix: modify `src/learnloop/content/sources/exam_material.py` and
   `src/learnloop_sidecar/handlers/adaptive_difficulty.py`; add
   `tests/test_phone_dose_protection.py` and `tests/test_mobile_dose_protection.py`.
3. Display extraction: add `src/learnloop/source_retrieval/display_accounting.py`,
   `tests/display_accounting_helpers.py`, `tests/test_display_accounting.py`,
   `tests/goldens/display_accounting.json`; modify `pyproject.toml`,
   `src/learnloop/instructional/interventions.py`,
   `src/learnloop/source_retrieval/compare.py`,
   `src/learnloop/source_retrieval/find_sources.py`,
   `src/learnloop/tutor/tutor_qa.py`, `src/learnloop/teacher/service.py`.
4. K6-12: modify `src/learnloop/source_retrieval/deliverable_path.py`; add
   `tests/test_deliverable_work_claim.py`.
5. Records: this new file; modify `docs/reviews/refactor-bug-ledger.md` and
   `docs/reviews/refactor-status.md`.

## Verification and limits

All Python/lint/test commands used the prepared venv and this environment wrapper:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" <command>
```

Every pytest command used `python -m pytest -q -n 1 -p no:cacheprovider` followed
by explicit files/node IDs; never a whole-suite invocation. The table abbreviates
only that common prefix. No test was killed. Intermediate fixture/dependency
failures were corrected without weakening behavioral assertions.

| Targets / command | Result |
|---|---|
| `tests/test_protection_surface_matrix.py -k 'surface_answers and (BS or DO or TJ or CM or FB)'`, corrected before phone fix | `5 passed in 6.66s` |
| `tests/test_phone_dose_protection.py`, before fix | `2 failed, 1 passed in 4.01s`: fresh and kept exam-only offers leaked |
| Same file plus `tests/test_identity_pins.py`, after fix | `373 passed in 18.53s` |
| `tests/test_display_accounting.py tests/test_phone_dose_protection.py tests/test_compare_sources.py tests/test_source_retrieval_guards.py tests/test_library_ask_review.py tests/test_teacher_te1_lesson.py tests/test_teacher_te5_review_recovery.py tests/test_identity_pins.py` | `454 passed in 53.68s` |
| `tests/test_deliverable_work_claim.py`, initial two tests before fix | `1 failed, 1 passed in 3.15s`: second worker bought another judgment |
| Same file plus `tests/test_deliverable_path.py tests/test_identity_pins.py`, after fix | `389 passed in 20.85s` |
| `tests/test_protection_surface_matrix.py tests/test_protection_surface_sets.py tests/test_display_accounting.py tests/test_phone_dose_protection.py tests/test_deliverable_work_claim.py tests/test_identity_pins.py tests/test_architecture.py tests/test_structure_ratchets.py tests/test_test_layout.py` | `693 passed in 117.08s` |
| `tests/test_protection_surface_matrix.py tests/test_protection_surface_sets.py tests/test_display_accounting.py tests/test_phone_dose_protection.py tests/test_deliverable_work_claim.py tests/test_deliverable_rpcs.py tests/test_deliverable_codex_review.py tests/test_identity_pins.py tests/test_tutor_delivery_fixes.py::test_a_cited_fallback_passage_is_debited_as_a_source_review tests/test_tutor_delivery_fixes.py::test_a_citations_tail_the_chip_never_shows_is_not_debited` | `713 passed in 89.60s` |
| `tests/test_deliverable_work_claim.py tests/test_curriculum_c1_plan_follows_path.py tests/test_curriculum_c1_fix_round5.py tests/test_curriculum_c1_round5_followups.py` | `42 passed in 22.38s` |
| `tests/test_protection_surface_matrix.py::test_surface_answers_every_fixture_as_pinned[DO] tests/test_phone_dose_protection.py tests/test_display_accounting.py tests/test_deliverable_work_claim.py tests/test_identity_pins.py tests/test_architecture.py tests/test_test_layout.py`, after final fixture/import cleanup | `407 passed in 57.32s` |
| `tests/test_ad3_dose_arm.py` | `12 passed in 44.88s` |
| `tests/test_protection_surface_matrix.py -k '(surface_answers or exam_predicate_raising) and (BS or CM)'`, after retaining observed exposure across later exceptions | `4 passed in 5.28s` |
| `ruff check` | `All checks passed!` |
| `lint-imports --no-cache` | `Contracts: 55 kept, 0 broken.` |
| `python docs/learnloop-architecture-vault/_scripts/validate_vault.py` | Exit 0: `Vault validation passed: 2585 notes, 66683 WikiLinks/fragments, 8860 source paths, 2583/2583 non-template notes reachable from Home.` |
| `python docs/learnloop-architecture-vault/_scripts/module_validate.py` | Exit 1: `FAILED with 2 issue(s)`; missing reference note for the new display-accounting module, source coverage 1413/1414. |
| `python docs/learnloop-architecture-vault/_scripts/desktop_validate.py` | Exit 1: `Desktop catalog validation failed with 4 error(s)`; TypeScript source count 438 versus 437, activation count 411 versus 410, ACTIVE count 444 versus 443, and stale `Reference/_generated.md`. |
| `python docs/learnloop-architecture-vault/_scripts/db_validate_reference.py` | Exit 1: 11 reported errors: nine stale config source-line citations and two prose leaf counts (1151 versus 1150). |
| `git diff --check` | Exit 0, no whitespace errors. |

The failed documentation checks were left visible: regenerating vault references
was explicitly prohibited. The nine config citation errors name
`tutor_qa.max_questions_library/feedback/reader/practice`,
`source_service.interventions`, `plan.default_minutes`,
`curriculum.max_prompt_tokens`, `reader_tutor.offers_enabled` and
`ask.panel_enabled`. The two prose counts are in `Configuration.md` and
`Database.md`. The desktop validator invokes its generator with `--check` only;
it wrote no references. No `apps/` files were edited.

Earlier setup iterations exposed an absent dose protection epoch, a comparison
marker shared by a heading and target, and malformed spacing in the edited table;
these were fixture/parser mistakes, not new product findings. The first
architecture run rejected importing tutor's private overlap function into the
new leaf (1 failed, 27 passed); callback injection removed that import. The first
import-contract run reported the new package cycle (54 kept, 1 broken); the
explicit single-edge decision above makes it 55 kept, 0 broken. All 370 identity
tests passed unchanged in the combined runs.

**Not runnable here:** the new socket-host tests
`tests/test_mobile_dose_protection.py::test_phone_host_dose_destination[1.paper]`
and `tests/test_mobile_dose_protection.py::test_phone_host_dose_destination[0.control]`.
Run both outside this sandbox. No other phone-host TestClient or MCP/socket suite
was run. Pure handler/fake-client tests are not host integration proof.

No P-shadow/P-draw, full-suite, durability, arc-close, browser, live/paid-model or
owner-vault validation was performed. Those broader landing proofs remain for
the orchestrator. No desktop `apps/`, RD7 hold-class policy, algorithm versions,
migrations, vault references, CLAUDE.md or credentials were touched. The scratch
environment is removed after verification. There are no commits to test “after
each source commit”; identity tests were instead run after each source group and
in the final combined checks. No sandbox exception or Git-index workaround was
attempted.
