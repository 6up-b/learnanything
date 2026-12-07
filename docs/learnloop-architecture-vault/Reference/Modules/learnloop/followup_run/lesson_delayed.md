---
title: "learnloop.followup_run.lesson_delayed"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/followup_run/lesson_delayed.py"
source_paths:
  - "src/learnloop/followup_run/lesson_delayed.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.followup_run"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.followup_run.lesson_delayed module"
  - "src/learnloop/followup_run/lesson_delayed.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-followup-run"
---

# `learnloop.followup_run.lesson_delayed`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.followup_run.lesson_delayed` exists within [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] to own the behavior summarized by its module contract: Teacher v2 TE6: a lesson's generated delayed check, written in FG1's worker slot (spec_teacher_v2 §7.2 step 2).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/followup_run/lesson_delayed.py](../../../../../../src/learnloop/followup_run/lesson_delayed.py) |
| Source lines | 324 |
| Owning package | [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class Parked(RuntimeError)` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 36) — The plan route is not ready: nothing was sent, and the job waits (``not_before``) without spending a run.
  - `__init__(self, reason: str, not_before: str) -> None` (line 39; internal)
- `class AuthorFailed(RuntimeError)` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 45) — The author's call failed.
  - `__init__(self, failure_kind: str) -> None` (line 50; internal)
- `run(vault: Any, repository: Any, job: Mapping[str, Any], *, author_client: Any, max_attempts: int, wait_seconds: float, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 149) — One ``lesson_delayed`` job: the admitted question (screened at once when its lesson has closed), a typed ``missing``, or :class:`Parked` while the plan route is down (before the check's date).

### Module constants

- `WAIT_REASON` ([src/learnloop/followup_run/lesson_delayed.py](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 33)

### Explicit exports

`__all__` declares:

- `AuthorFailed`
- `Parked`
- `WAIT_REASON`
- `run`

## Internal implementation anchors

- `_iso_after(clock: Clock | None, seconds: float) -> str` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 55)
- `_context(vault: Any, repository: Any, *, learning_object_id: str, card: Any, template: Any) -> tuple[Any, dict[str, str]]` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 61) — FG1's context with one reading, "no longer holds what was taught": the LO and its taught facets as the target.
- `_author(repository: Any, job: Mapping[str, Any], client: Any, context: Any, refs: Mapping[str, str], *, max_attempts: int) -> Any` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 98) — One logical authoring call under the shared contract step: an answer that parses but breaks a retryable rule (an empty question, a missing prediction...) is corrected once, when the job still has a physical run to spend (the correction spends it); otherwise the rejection is the…
- `_exposure(vault: Any, receipt: Any) -> Any` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 133) — The closed lesson's screen inputs, as its close kept them on the receipt (never re-read from its journal).
- `_closed_entry(repository: Any, lesson_id: str, node_id: str) -> tuple[Any, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 140) — The closed lesson's receipt and the node's retention entry, or (None, None) while the lesson is open.
- `_screen_at_serve(vault: Any, repository: Any, check: Any, entry: Mapping[str, Any], *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 260) — Teacher v2 TE8a: on or after its date (the serving build queued this run), the check a partial receipt committed is screened against its lesson's whole journal as it stands, in one write transaction: no turn is appended between the read and the verdict (``delayed_generated.scree…
- `_server_named(checked: Any, job_id: str) -> Any` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 282) — The authored question with server-assigned names: its criteria ``c1``, ``c2``...
- `_seal(vault: Any, repository: Any, gated: Any, *, lesson_id: str, node_id: str, learning_object_id: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/followup_run/lesson_delayed.py), line 307) — The question into the sealed store (the store's one writer): its payload and family link, and the hashes an author's reserved-question check compares against.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `Parked`, `module`; statically calls `run`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `single_request`, `withhold_receipt_text`; calls `single_request`, `withhold_receipt_text`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `is_subscription_transport`; calls `is_subscription_transport`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `ContractFailure`, `RecoveryAllowance`, `checked_structured_call`; calls `RecoveryAllowance`, `checked_structured_call`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `execute_structured_operation`; calls `execute_structured_operation`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/content/authoring/practice_leakage|learnloop.content.authoring.practice_leakage]] — imports `reserved_findings`, `sealed_digests_of`; calls `reserved_findings`, `sealed_digests_of`
- [[Reference/Modules/learnloop/db/stores/followup_serve|learnloop.db.stores.followup_serve]] — imports `module`; calls `spend_generation_attempt`
- [[Reference/Modules/learnloop/db/stores/lesson_delayed_sealed|learnloop.db.stores.lesson_delayed_sealed]] — imports `module`; calls `insert`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `lesson`
- [[Reference/Modules/learnloop/diagnosis/ai_contracts|learnloop.diagnosis.ai_contracts]] — imports `FollowupProbeAuthored`, `FollowupProbeContext`; calls `FollowupProbeContext`
- [[Reference/Modules/learnloop/diagnosis/probe_instance_generation|learnloop.diagnosis.probe_instance_generation]] — imports `family_measurement_intent`; calls `family_measurement_intent`
- [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]] — imports `module`; calls `_template_and_card`, `gated_item`
- [[Reference/Modules/learnloop/followup_run/authoring|learnloop.followup_run.authoring]] — imports `AuthoredProbe`, `admissible_item`, `module`, `protection_view`, `reserved_view`; calls `AuthoredProbe`, `AuthoringRejected`, `admissible_item`, `authoring_contract`, `check_output`, `followup_probe_prompt`, `protection_view`, `reserved_view`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `publish_claimed`; calls `publish_claimed`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `taught_facets`; calls `taught_facets`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; calls `check_of`, `exposure_of`, `lesson_receipt`, `parse_key`, `partial_commitment`, `past`, `receipt_entry`, `refuse`, `screen_and_commit`, `screen_at_serve`, `write_event`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `screen_exposure`; calls `screen_exposure`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `hashlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
  - `test_the_shared_model_context_withholding_covers_it_until_it_is_answered`

## Modification guidance

- Make changes here when the responsibility remains lesson delayed within learnloop.followup_run; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/followup_run/lesson_delayed.py](../../../../../../src/learnloop/followup_run/lesson_delayed.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
