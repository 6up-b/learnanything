# KX4: an append's new coverage applies by itself

Owner's decision, 2026-12-07 ("i agree with your reccomendation"), on the ingestion strategy's §5 item 1
([k2-ingestion-strategy-2026-11-11.md](k2-ingestion-strategy-2026-11-11.md)). Branch `ingest/append-auto-apply`:
step A; a fix round after an adversarial review (six blockers, one major, Dec 7); an Undo removal built on the
orchestrator's ruling, then withdrawn after a second review (Dec 8) found it unsafe; and three fixes to the locked
admission from that second review.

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
| `collides_with_existing` | A create whose id the vault already holds (blueprints included), or a facet or concept create whose aliases name an existing facet's (concept's) id or alias, or another new facet's (concept's) id or alias in the proposal: a facet alias is how existing questions and recipes resolve, and the later facet would win it (`vault.loader._facet_aliases`). Read again under the vault lock: a create whose id another writer took meanwhile waits too. Learning objects carry no aliases; concept aliases are not resolved when the vault loads (only when a later synthesis reads references), so a concept alias collision is held for the same reason, more cautiously than strictly needed. |
| `review_only:<kind>` | A question or blueprint whose learning object this proposal does not create (or that exists); a concept edge whose effect reaches an existing concept: a prerequisite edge into one, or any other relation touching one. |
| `changes_existing_prerequisites` | A learning object on an existing concept that an existing learning object names as a prerequisite (directly or through a prerequisite edge): that learning object would gain it. |
| `possible_duplicate` | A facet D2 minted `proposed` (it could not test it against a neighbour: the identity judge was unavailable or out of budget, or the payload too thin), or one the near-duplicate gate pairs with a registered facet or with another facet of the proposal. |
| `conflicts_with_existing` | Named by one of the proposal's source conflicts. |
| `invalid` | Held by an instrument gate. |
| `depends_on_waiting` | Something it depends on waits or was rejected. Its dependencies are the recorded ones plus every id of another item of the proposal its payload names, so a blueprint or question naming its learning object by id alone waits with it. |
| `apply_refused` | The acceptance refused the new coverage; the routine links then apply alone. |

Notation mappings and conflicts keep `review_only:notation_mapping` and `review_only:source_conflict`; provenance
links keep their §10.3 lane. Bootstrap's apply is unchanged.

The apply plans twice: once to decide whether anything applies, and again under the vault mutation lock
(`apply_accepted_items(..., admit=)`), on one snapshot read there: the vault and the proposal's pending rows. An edit
of a pending row takes the same lock, so the rows judged are the rows compiled: a learner's edit giving a waiting
create an existing id while the append waited is refused for the automatic lane and waits. Under the lock the build's
gate is read again first (an Undo or a switch may have closed it since; the routine-link fallback asks it too), and
a refusal applies nothing and is recorded. When the facet registry changed since synthesis, every new facet waits as
`possible_duplicate` with its dependants: its duplicate and mint verdicts were read against a registry that is no
longer the one it would join. The fingerprint, taken from the vault the run's checks read and compared with the
locked one, covers per facet id what those checks read: D2's neighbour nomination and mint-versus-alias verdict
(`facet_mint_gate`: `id`, `title`, `claim` and `description` through `facet_tokens`, `error_signatures`,
`instructional_repairs`), the near-duplicate gate's registered texts (`title`, `claim`), alias resolution
(`aliases`), and every meaning field and `status`. The record's counts (`applied_count`, `waiting_count`) are what
the apply returned as accepted (`PatchApplyResult.applied_item_ids`), not the plan; the record stores the counts and
each waiting item with its reason, not a list of the applied ids. The append's gate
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

**Decided 2026-12-08: a recorded exception, no tag** (the owner: "apend auto apply with no tag"). The paragraph above
is in `docs/algorithm-change-playbook.md` with that date.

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

Second review (Dec 8), the locked admission: `test_a_learner_edit_made_while_the_append_waited_is_judged_as_compiled`
(on the earlier source the edited create was written over the existing concept), `test_an_undo_while_the_append_waited_for_the_lock_keeps_everything_out`
and `test_an_undo_before_the_routine_link_fallback_keeps_the_links_out_too` (the gate was read once, before the lock),
`test_a_facet_registered_by_another_build_meanwhile_holds_the_new_facets` (the facet applied), and
`test_the_record_names_what_the_apply_accepted_not_the_plan` (red on the earlier source only through the hook's new
signature: the earlier code recorded the plan). Each checks that no existing object or evidence row changed.

Third review (Dec 8): `test_a_new_facet_or_concept_never_takes_an_existing_alias` (on the earlier source the facet
applied and would have taken the alias an existing question resolves through), `test_two_new_facets_claiming_one_name_both_wait`,
and `test_a_neighbour_gaining_a_repair_during_synthesis_holds_the_new_facets` (the fingerprint missed the repair).

## Undo

Undo of an append behaves exactly as Undo of a first build does on main today, for the same kinds: a learning object
the append applied by itself goes dormant, a question goes inactive, a link between ideas is removed, and the
concepts, facets and question recipes it applied stay registered. What waited for a look still waits.
`test_undo_treats_an_appends_auto_applied_coverage_as_it_treats_a_first_builds` pins that the outcome per kind equals
the first build's, that every learning object the append applied goes dormant, and that nothing outside the book's
builds changes.

The honest consequence, the same as after a bootstrap Undo today: the concepts and facets an undone book leaves
behind stay registered, and its dormant topics stay matchable, so a later book can attach to a concept or facet an
undone book left behind, or be shown a dormant topic, and build on it. Fixing that needs a withdrawn state that
matching and coverage both honour (ledger KX4-2, with KX4-4), a later step for both paths.

One window is not closed, for an append and a first build alike (ledger KX4-5): the proposal reaches the build's
job row only when the job finishes, after its apply and the work that follows (the facet doctor, epigraphs). An Undo
pressed in between cannot find the proposal: the applied topics stay active, though the build is cancelled.

An Undo that removed what an append applied (built on the orchestrator's ruling, Dec 8) was withdrawn after the second
review: its reference scan missed references inside text and learner workflow records, a kept blueprint's file could
still be deleted with its learning object, the deletion was neither journaled nor resumable, its ownership came from
a best-effort record, and hiding dormant topics let a later book mint a replacement for one with the learner's
answers. Reverted in `4ff0f96cbd` and `a3b55413a7`.

## Open

- **Undo leaves concepts and facets registered and dormant topics matchable** (ledger KX4-2, with KX4-4), for an
  append and a first build alike.
- **A learner's accept of a waiting create whose id the vault now holds** overwrites the existing entity silently
  (ledger KX4-1); the auto-apply refuses it, the accept path is unchanged.
- The tag decision (ledger KX4-3) is closed: a recorded exception, 2026-12-08.
- **The coverage frontier counts dormant topics** (ledger KX4-4), pre-existing.
- **An Undo pressed after the apply and before the job saved its result misses the build** (ledger KX4-5), both paths.
- K2-6, narrowed (ledger).
