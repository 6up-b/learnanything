# KX4: an append's new coverage applies by itself

Owner's decision, 2026-12-07 ("i agree with your reccomendation"), on the ingestion strategy's §5 item 1
([k2-ingestion-strategy-2026-11-11.md](k2-ingestion-strategy-2026-11-11.md)). Branch `ingest/append-auto-apply`:
step A, then one fix round after an adversarial review that found six blockers and one major (Dec 7).

## The rule

One function, `source_append.new_coverage_plan`, run in the append's apply step (`_apply_routine_items`) after the
proposal is persisted, because it reads what the instrument gates and the stored dependencies say. Its principle,
from the review round: **an auto-apply only adds what nothing existing depends on; when in doubt an item waits.**

A create of a concept, facet, learning object, task blueprint, practice item or concept edge applies by itself when
none of these holds. The first that holds is the item's reason in the run's `ingest_auto_apply` record:

| Reason | Why it waits |
|---|---|
| `changes_existing:<kind>` | Any update or deactivate: restructures, facet rewords, aliases and absorbs into a registered facet (merges). |
| `revision_refresh` | The append is a revision refresh (`source_revision_changed`); the book's Undo does not take its proposal back. |
| `collides_with_existing` | A create whose id the vault already holds (blueprints included). Read again under the vault lock: a create whose id another writer took meanwhile waits too. |
| `review_only:<kind>` | A question or blueprint whose learning object this proposal does not create (or that exists); a concept edge whose effect reaches an existing concept: a prerequisite edge into one, or any other relation touching one. |
| `changes_existing_prerequisites` | A learning object on an existing concept that an existing learning object names as a prerequisite (directly or through a prerequisite edge): that learning object would gain it. |
| `possible_duplicate` | A facet D2 minted `proposed` (it could not test it against a neighbour: the identity judge was unavailable or out of budget, or the payload too thin), or one the near-duplicate gate pairs with a registered facet or with another facet of the proposal. |
| `conflicts_with_existing` | Named by one of the proposal's source conflicts. |
| `invalid` | Held by an instrument gate. |
| `depends_on_waiting` | Something it depends on waits or was rejected. Its dependencies are the recorded ones plus every id of another item of the proposal its payload names, so a blueprint or question naming its learning object by id alone waits with it. |
| `apply_refused` | The acceptance refused the new coverage; the routine links then apply alone. |

Notation mappings and conflicts keep `review_only:notation_mapping` and `review_only:source_conflict`; provenance
links keep their §10.3 lane. Bootstrap's apply is unchanged.

The apply plans twice: once to decide whether anything applies, and again under the vault mutation lock with the
vault reloaded there (`apply_accepted_items(..., admit=)`); the record holds the second plan. The append's gate
context now carries the registered facets' texts, so the near-duplicate gate compares an append's new facets with
the map (bootstrap's context is unchanged; an update row is never compared with its own registered facet).

Every append's record names its admission rule: `versions["policy"] = "append_new_coverage/1"`
(`APPEND_COVERAGE_POLICY`); the record's other fields keep their meaning.

## Persisted meaning: the owner's call

The playbook's recorded rule of 2026-10-17 (mvp-0.27) versions "a change to which items are served as measurements
... even when replay is unchanged". This policy admits an append's new learning objects and questions into serving
without a tap. Which way it goes is the owner's decision; both paragraphs are written so the record needs only the
choice:

- **If it takes the next tag.** "KX4's admission rule (`append_new_coverage/1`) is a successor: below it an append
  applies only its §10.3 routine links, as before; at and above it new coverage applies by `new_coverage_plan`. The
  upgrade row is an `idempotent_projection` link (only new appends behave differently; nothing derived from history
  moves), and the append's apply step reads the vault's tag before planning new coverage."
- **If it is a recorded exception.** "KX4 changes which content is on the map and when, not which answers count or
  how: an auto-applied question goes through the same accept path, eligibility checks and serving rules as one the
  learner accepts with a tap, and the measurement admission rules of mvp-0.27 apply to it unchanged. Each proposal
  records the admission rule that applied (`versions["policy"]`), so a later change of the rule is visible per
  proposal without a tag. Recorded as an exception by the owner on <date>."

No tag number was taken and no migration was needed.

## Tests

`tests/test_append_new_coverage_auto_apply.py`, on the real append path with the house fakes (no model calls). Step
A's seven (6 red on the base), the refusal fallback, and the review round's seven (each red on step A's source,
`854355d626`): a blueprint and question onto an existing learning object (they applied there) or onto a waiting one
(the acceptance refused the whole coverage); a create whose id another writer took during generation (applied over
it); a possible duplicate facet (applied); an edge into an existing concept (applied); a revision refresh (applied);
the policy version (absent). Each review-round test also checks that every existing learning object (with its
blueprints), concept and facet is unchanged, that no existing learning object's effective prerequisites
(`placement.state.prerequisite_learning_objects`) changed, and that no evidence row changed or went away.

## Undo of an append (the orchestrator's ruling on review blocker 6)

The book's one-tap Undo (`add_source.undo_source_questions`) now removes what an append applied by itself, when that
is safe (`content/pipeline/undo_removal.py`). No tag, no migration and no new lifecycle value.

- **Scope.** Only items an append's own `ingest_auto_apply` records name as applied: each append record now carries
  `facts["applied"]` (bootstrap's record keeps its earlier shape, so the append goldens move by that field and by
  `versions["policy"]`). An item of the same proposal the learner accepted with a tap is the learner's and keeps the
  earlier Undo: a learning object goes dormant, a question inactive, a link between ideas is removed, and a concept,
  facet or blueprint stays.
- **What is checked before deleting** a concept, facet, learning object (with its blueprints), question or link
  between ideas:
  - *No learner evidence names it.* Every raw-ledger, receipt and compatibility table (`db.table_roles`) is scanned
    for the id as a whole column value or a whole JSON string; an unclassified table is scanned too. Learner acts
    and their receipts (attempts, grading evidence, reveals, forecasts, checks, notes, judgments) are written to
    those tables, and derived tables are rebuilt from them, so the scan is complete for evidence. Six tables are
    left out because they name new content for having created it: `content_events`, `entity_source_links` (checked
    separately below), `mastery_seed_inputs` (the seed written when a learning object is created),
    `derived_state_rebuilds` (the recalibration marker of the apply), `decision_records` (ingest's own records) and
    `model_call_receipts` (the model answers that proposed it; a model call about an answer leaves its evidence in
    the attempt and grading ledgers). A question's scheduling row with an attempt time also counts. A match keeps
    the item.
  - *Nothing outside the removed set refers to it*: no other vault entity (learning objects and questions of any
    book, links between ideas, goals, subjects, notes, error types, facets, rubrics, activity families, source
    sets), no change waiting for a look that this Undo does not itself reject, and no source passage another
    proposal attached. Worked to a fixed point: keeping one item keeps what it refers to.
- **What it does.** Deletes in dependency order (questions, learning objects with their blueprints, links between
  ideas, facets, concepts) under the Undo's vault mutation lock; clears a removed learning object's derived state
  (`reset_learning_object_derived_state`); marks the removed items' own source passages `removed`; rejects each
  removed proposal item with a content event; syncs state. A question's scheduling row stays, inactive, as for any
  item that leaves the vault; the history rows (content events, the creation seed, the recalibration marker) keep
  naming the removed id as history.
- **What it keeps, and says.** Anything not safe to delete keeps the earlier behaviour (a learning object dormant,
  a question inactive, a concept or facet valid for whatever refers to it) and is named on the book card's details,
  in plain words: "Kept: the topic “…” (it has your answers); the idea “…” (its topic is kept)". Reasons: it has
  your answers; other material uses it; a change waiting for your look uses it; another source is attached to it;
  its topic is kept. Each proposal's removal is the decision record `ingest_undo_removal`.
- **A later append** never matches or builds on removed content (it is gone) or on a dormant learning object: the
  append neighbourhood skips dormant learning objects and their blueprints (matching only, no hash).
- **Content another book built on undone content**: that book's learning object refers to the concept, so the
  concept is kept and named ("other material uses it"); nothing is left dangling. A same-book later chapter is
  undone by the same tap (Undo takes every build of the book).
- **Bootstrap Undo is unchanged** in this step; the same removal can be extended to it later.
- **Not changed (ledger KX4-4):** the contract frontier and its version (`facet_diagnostics.contract_frontier`,
  `coverage_denominator_version`) still count a dormant learning object's blueprints, as bootstrap Undo's dormant
  topics do today. Changing it moves the coverage hash for vaults with earlier Undos, so it is a later, tagged step.

Tests (real path): Undo removes the evidence-free concept, facet and learning object an append applied, with no
dangling passage, a whole-vault rebuild and doctor afterwards; a later append after Undo is shown neither the removed
nor the dormant content; the neighbourhood skips a dormant learning object; a learning object the learner answered
stays dormant, its concept kept, both named on the card; a concept another book's learning object uses is kept and
named, that learning object unchanged; a facet a waiting change uses is kept and named; existing objects and evidence
rows unchanged; a second Undo changes nothing. Seven of them red on the fix-round source (`ac72a0fdb4`); the second
Undo is a control.

## Open

- **The tag decision** (ledger KX4-3).
- **A learner's accept of a waiting create whose id the vault now holds** overwrites the existing entity silently
  (ledger KX4-1); the auto-apply refuses it, the accept path is unchanged.
- **The coverage frontier counts dormant learning objects** (ledger KX4-4), pre-existing.
- K2-6, narrowed (ledger).
