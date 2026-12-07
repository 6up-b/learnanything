---
title: "learnloop.diagnosis.claims"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/claims.py"
source_paths:
  - "src/learnloop/diagnosis/claims.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.diagnosis.claims module"
  - "src/learnloop/diagnosis/claims.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis"
---

# `learnloop.diagnosis.claims`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.claims` exists within [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] to own the behavior summarized by its module contract: Claim cards: a hypothesis with its case file (evidence packets spec §4.2, step EP1).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py) |
| Source lines | 693 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class ClaimHead` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 84) — One hypothesis (or typed record) as a rendering selected it, with the fields that rendering shows today.
  - `from_open_row(cls, row: Mapping[str, Any]) -> ClaimHead` (line 109; public) — A row of ``db.stores.daily_plans.open_learner_state_hypotheses`` (the Decider's card, chat).
  - `from_record(cls, record: Any) -> ClaimHead` (line 119; public) — A typed history record (``diagnosis.split.history.HypothesisRecord``: the diagnoser, the research arm).
  - `from_stored(cls, row: Mapping[str, Any]) -> ClaimHead` (line 130; public) — A stored hypothesis as the repository returns it (``Repository.causal_hypothesis``: follow-up authoring).
- `class ClaimEvidence` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 145) — One observation on a claim, with the row it came from.
- `class SkillAttempt` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 159) — One attempt as the learner field derives it at read (``field.claim_attempts``): its facets and surface group under the field's own derivation, so an attempt made after the last rebuild is there.
- `class SinceEntry` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 180) — A later attempt that bears on the claim's skill: sharing a target facet, or its learning object where the claim names no facet.
- `class ClaimWeight` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 194) — What the diagnosis and the probes say, side by side and never folded: the diagnosis's prior weight (a normalized verbalized prior, never a measurement), a probe's stored posterior labelled as that, and the learner's latest mark beside them.
- `class RepairTried` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 210)
- `class ClaimLegacy` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 218) — The counts the old renderings show, labelled as such until EP4 replaces them: the diagnoser's evidence count and "last updated" (the newest version's creation), and chat's counts for and against, which count every cold check and every learner response on the episode whatever it…
- `class Claim` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 235)
  - `id(self) -> str` (line 258; public)
  - `statement(self) -> str` (line 262; public) — The stored statement.
  - `cause_class(self) -> str | None` (line 268; public)
  - `status(self) -> str | None` (line 272; public)
  - `untested(self) -> bool` (line 276; public)
- `class ClaimRows` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 284) — Every row the cards are built from, gathered by :func:`read_claim_rows`.
- `read_claim_rows(reader: Any, cutoff: Cutoff, heads: Sequence[ClaimHead], *, since: SkillAttemptSource | None=None, facts: bool=False) -> ClaimRows` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 326) — Every row the cards of ``heads`` are built from, in one read: the heads' episodes, the discriminating observations that pinned one of their bundles, the cold verifications that name them, the repairs on them, the learner's feedback on their answers and marks on them, their recur…
- `build_claims(heads: Sequence[ClaimHead], rows: ClaimRows, cutoff: Cutoff) -> list[Claim]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 475) — The cards of ``heads``, in their order, from ``rows`` alone (no read).
- `claim_cards(reader: Any, cutoff: Cutoff, heads: Iterable[ClaimHead], *, since: SkillAttemptSource | None=None, facts: bool=False) -> list[Claim]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 665) — The claim cards of ``heads`` as of ``cutoff``: one read (:func:`read_claim_rows`), then the pure build.
- `unread_claims(heads: Iterable[ClaimHead], cutoff: Cutoff) -> list[Claim]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 678) — Cards with no case file read (a store with no database: a planted learner's history).

### Module constants

- `SCHEMA` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 48)
- `_LOG` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 50)
- `CAUSAL` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 54)
- `FACTOR` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 55)
- `MISCONCEPTION` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 56)
- `OPEN_SET` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 59)
- `READ` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 62)
- `NOT_READ` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 63)
- `ABSENT` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 64)
- `NOT_APPLICABLE` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 65)
- `FAILED` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 68)
- `_DISCRIMINATING` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 73)
- `_CONFIRMING` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 76)
- `_DISPUTING` ([src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py), line 77)

### Explicit exports

`__all__` declares:

- `ABSENT`
- `CAUSAL`
- `FACTOR`
- `FAILED`
- `MISCONCEPTION`
- `NOT_APPLICABLE`
- `NOT_READ`
- `OPEN_SET`
- `READ`
- `SCHEMA`
- `Claim`
- `ClaimEvidence`
- `ClaimHead`
- `ClaimLegacy`
- `ClaimRows`
- `ClaimWeight`
- `RepairTried`
- `SinceEntry`
- `SkillAttempt`
- `SkillAttemptSource`
- `build_claims`
- `claim_cards`
- `read_claim_rows`
- `unread_claims`

## Internal implementation anchors

- `_marks(values: Sequence[Any]) -> str` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 301)
- `_loads(raw: Any, default: Any) -> Any` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 305)
- `_rows(reader: Any, table: str, sql: str, values: Sequence[Any]) -> tuple[dict[str, Any], ...]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 314)
- `_as_reader(reader: Any) -> Any` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 320) — A fact reader (``attempts.facts.FactReader``: a connection and its visibility), or a bare connection.
- `_later(heads: Sequence[ClaimHead], since: SkillAttemptSource | None) -> tuple[SkillAttempt, ...] | None` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 429)
- `_facts(reader: Any, cutoff: Cutoff, later: tuple[SkillAttempt, ...] | None, wanted: bool) -> dict[str, AttemptFacts]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 437)
- `_record_admitted(cutoff: Cutoff, written: Any) -> bool` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 447) — A record (an observation, a verification, a repair, a learner response) admitted by the read's cutoff: all of them now; written strictly before the target under ``history_v1``; otherwise by the preset's event rule.
- `_mark_admitted(cutoff: Cutoff, created_at: Any) -> bool` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 458)
- `_detail(**values: Any) -> tuple[tuple[str, Any], ...]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 464)
- `_float(value: Any) -> float | None` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 468)
- `_weight(hypothesis_id: str, evidence: Mapping[str, Any], posteriors: Sequence[Mapping[str, Any]], cutoff: Cutoff, mark: Mapping[str, Any] | None) -> ClaimWeight` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 610)
- `_since(head: ClaimHead, version_row: Mapping[str, Any], rows: ClaimRows, cutoff: Cutoff) -> tuple[SinceEntry, ...]` ([source](../../../../../../src/learnloop/diagnosis/claims.py), line 630)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/router_card|learnloop.daily_plan.router_card]] — imports `ClaimHead`, `claim_cards`; statically calls `claim_cards`
- [[Reference/Modules/learnloop/diagnosis/split/context|learnloop.diagnosis.split.context]] — imports `ClaimHead`, `claim_cards`, `unread_claims`; statically calls `claim_cards`, `unread_claims`
- [[Reference/Modules/learnloop/field/claim_attempts|learnloop.field.claim_attempts]] — imports `SkillAttempt`, `SkillAttemptSource`; statically calls `SkillAttempt`
- [[Reference/Modules/learnloop/field/probability_states|learnloop.field.probability_states]] — imports `ClaimHead`, `SkillAttempt`, `claim_cards`; statically calls `SkillAttempt`, `claim_cards`
- [[Reference/Modules/learnloop/followup_run/authoring|learnloop.followup_run.authoring]] — imports `ClaimHead`, `claim_cards`; statically calls `claim_cards`
- [[Reference/Modules/learnloop/learner_context|learnloop.learner_context]] — imports `ClaimHead`, `claim_cards`; statically calls `claim_cards`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/facts|learnloop.attempts.facts]] — imports `AttemptFacts`, `ConnectionReader`, `collect_facts`; calls `ConnectionReader`, `collect_facts`
- [[Reference/Modules/learnloop/db/evidence_cutoff|learnloop.db.evidence_cutoff]] — imports `CURRENT`, `Cutoff`, `HISTORY_V1`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `logging`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/router_card|learnloop.daily_plan.router_card]], [[Reference/Modules/learnloop/diagnosis/split/context|learnloop.diagnosis.split.context]], [[Reference/Modules/learnloop/field/claim_attempts|learnloop.field.claim_attempts]], [[Reference/Modules/learnloop/field/probability_states|learnloop.field.probability_states]], [[Reference/Modules/learnloop/followup_run/authoring|learnloop.followup_run.authoring]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_claim_cards.py](../../../../../../tests/test_claim_cards.py) — direct import
  - `test_a_part_only_the_card_reads_fails_alone`
  - `test_a_store_without_a_database_reads_nothing`
  - `test_since_lists_later_work_on_the_skill_including_after_the_last_rebuild`
  - `test_the_card_carries_its_episode_and_legacy_counts`
  - `test_the_read_is_a_fixed_handful_whatever_the_number_of_claims`

## Modification guidance

- Change claims policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/claims.py](../../../../../../src/learnloop/diagnosis/claims.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
