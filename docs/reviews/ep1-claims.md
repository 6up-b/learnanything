# EP1: claim cards, one read for every rendering of a hypothesis

Evidence packets spec (`docs/specs/spec_evidence_packets_v1.md`) §4, §8 EP1, §9, §10. A structure step: no rendered
byte, stored value, prompt, cache key, seed or identity changes; no migration, table, config key, algorithm tag,
kill switch or hand-set constant.

- **Base:** `cf8a42b4a1` (origin/main, `mvp-0.85`, migration head 280). **Branch:** `ep/ep1-ep2`.
- **New modules:** `src/learnloop/diagnosis/claims.py` (the card, its read and its pure build),
  `src/learnloop/field/claim_attempts.py` (later work on the skill as the learner field derives it at read).
- **Changed:** the six renderings (section 3); `field/outcomes.py` gains `load_rows` (attempt and facet rows in one
  pass, the rebuilt cache's derivation, a public name for `_load` without the memory-arm fields).

## 1. Judgment calls to read first

1. **Selection stays with each rendering; the card is the content.** The spec's signature is
   `claim_cards(reader, cutoff, topics)`. The renderings select differently on purpose: the Decider's card and chat
   take the daily plan's resolution predicate (`open_learner_state_hypotheses`), the diagnoser and the research arm
   take the history store's as-of view (three typed kinds, a causal hypothesis's latest version before the cutoff),
   authoring takes the probe's hypothesis set. Unifying them would change what each shows, so each passes the heads it
   selected (`ClaimHead.from_open_row`, `from_record`, `from_stored`) and `claim_cards(reader, cutoff, heads)` adds the
   case file. A topics-only selector is EP3/EP4's, when a rendering's selection is allowed to move.
2. **The action model's card reads nothing.** It shows no hypothesis today (spec §4.1: cause-class probabilities from
   the slip-or-gap sensor, per latest miss, never a statement); a read with nothing rendered would only add cost to
   the Next path. Its first claim rendering is EP3b under Q3. Its miss-cause entries stay the sensor's.
3. **A sixth rendering the spec's table does not list:** the diagnoser's snapshot export
   (`diagnosis/split/snapshot.py`, one file per hypothesis for the snapshot history mode). It renders the same typed
   record as the diagnoser's context, so it reads the card too (`split.context.hypothesis_claims`, shared).
4. **Statements are withheld by the rendering.** The card carries the stored statement and the episode's answers
   (`Claim.episode_attempts`); each rendering keeps its own leakage rule (the card's `statement_text`, chat's
   `TextGuard`, the research arm's excerpt). `diagnosis` may not import `learner_protection` (it would close a sibling
   cycle), and moving the rules is not this step.
5. **No row bound.** The spec's "up to a stated number of rows per list" would be a hand-set constant; every list is
   complete and a bound is a rendering's, under its byte limit (EP3), recorded by EP2's manifest.
6. **Later work (`since`) is injected and off on every live path.** The field derives facets and surface groups at
   read (`field.claim_attempts.skill_attempt_source`); `diagnosis` may not import the field. Its cost grows with the
   attempt table (section 4), and no rendering shows `since` yet, so the Decider's card, chat, authoring and the
   diagnoser read cards without it (coverage `since: not_read`). The research arm passes the attempts it already
   verified as the source, at no extra cost.
7. **Discriminating outcomes.** An admitted observation that pinned a bundle of this version supports it when it
   matched it (`matched_single`, or `matched_multiple` with it among the matches: the outcome is kept on the entry),
   and is against it when it matched a rival or the open set (`no_bundle_matched`). `all_bundles_matched`,
   `cohort_mismatch`, `unparsed_features` and every unadmitted observation tested nothing: context.
8. **Parts only the card reads fail alone.** Observations, marks and posteriors are read in a guard: an SQLite error
   there is logged and the card says `failed` for that part, so a rendering that read none of them before cannot be
   broken by them. The parts chat already read (episodes, verifications, repairs, feedback, recurrence) are unguarded,
   as they were. The diagnoser's read goes through the store's repository; a store with none (a planted learner)
   gets cards with nothing read (`unread_claims`).
9. **Weights are labelled, never folded.** The prior is the diagnosis's normalized verbalized prior
   (`evidence_json.prior_weight`, never a measurement); the posterior is the latest stored probe posterior that names
   the version (`probe_completion` or `probe_observation`), read without the evidence-reading fix's effective
   reader (the router's miss-cause sensor passes one); the learner's latest mark sits beside them.

## 2. The card

`Claim`: `ref` (H1, H2 in the rendering's order), `head`, `cutoff`, `episode_key`, `version`, `episode_attempts`,
`raised_at` / `raised_attempt_id` (the episode's first version), `status_since_at_least` (no status history until
EP2s), `weight`, `supported_by`, `against`, `last_tested` (newest date in the two), `context` (the raising version,
unadmitted or non-discriminating observations, repair cold results with a zero diagnosis delta, recurrence, repairs,
the learner's feedback and marks), `since` (date, outcome, relation to the raising item: `same_item`, `same_family`,
`another_family`; shares `facet` or `learning_object`; the attempt's facts, EP0's `AttemptFacts`, when asked),
`legacy` (the diagnoser's evidence count and "last updated"; chat's counts for and against, which count every cold
check and response on the episode whatever it tested; repairs tried), `coverage`. Each evidence entry names its
source table, row id and the claim or grade revision it was read at.

**Cutoff.** Every record is admitted by the read's `Cutoff`: all of them under `current` (the Decider's card, chat,
authoring), written strictly before the target under `history_v1` (the diagnoser and the research arm, via the
store's own `cutoff`), marks by `history_v1`'s mark rule, later attempts by `Cutoff.admits`. The legacy counts are
what the old renderings show now, whatever the cutoff (tested).

## 3. Before and after

| Rendering | Before | After |
|---|---|---|
| Decider's card (`daily_plan/router_card.py::CardGatherer._open_problems`) | the open rows' fields | `claim_cards(connection, Cutoff.current(), heads)`; the entry from `claim.head` |
| Chat (`learner_context._diagnosed_causes`) | its own reads: heads, feedback, recurrence groups, every verification, repairs | the card's one read; counts from `claim.legacy` (the same SQL, the same refs, the same order) |
| Follow-up authoring (`followup_run/authoring.build_context`) | the passed hypotheses, refs `H{n}` | the cards of the passed hypotheses; refs are the cards' `ref` |
| Diagnoser's context (`diagnosis/split/context.py`) | `_render_hypothesis(record)` | `_render_hypothesis(claim)` over `hypothesis_claims(store, before, records)` |
| Diagnoser's snapshot export (`diagnosis/split/snapshot.py`) | `_render_hypothesis(record)` | the same over the cards |
| Research arm (`field/probability_states.StateRenderer._hypotheses`) | the store's records | the cards at the store's cutoff with its verified attempts as `since`; its for/against adapter unchanged |

## 4. The read's cost

On a synthetic vault (the Slice 1 diagnosis vault with graded attempts added through the real attempt path, extra
open hypotheses copied in), outside pytest (production pragmas), median of seven runs (three for `since`); script in
the session's cache, not tracked.

| | 207 attempts, 24 open hypotheses | 1,007 attempts, 104 open hypotheses |
|---|---|---|
| `open_learner_state_hypotheses` (the card's existing read) | 0.09 ms | 0.35 ms |
| `claim_cards`, no `since` (what the Decider's card and chat now read) | 0.42 ms, 10 SELECTs | 1.15 ms, 10 SELECTs |
| `claim_cards` with `since` (the field's derivation at read) | 12.5 ms | 112 ms |
| the same with each later attempt's facts | 16.6 ms | 147 ms |
| the whole Decider card gather, for scale | 799 ms | 2,877 ms |

The count of queries is fixed whatever the number of claims (tested: 10 for one head and for four). `since` grows
with the attempt table, as the field's derivation does: about 0.11 ms per attempt here. At EP3 the choice is between
paying that on the Next path, deriving it off the path, or the DERIVED projection with one replayer the spec names;
nothing here decides it, and no cache was added (§7.5).

## 5. Proof that old renderings are unchanged

- **Characterized before the move.** `tests/test_claim_renderings.py` was committed first (`f1ef6568d7`) and run
  against the renderings reading their own rows: 3 passed (the Decider's card, chat and authoring on one fixed vault;
  the diagnoser's context; the research arm's states), each pinned as a sha256 of its output (minted ids replaced by
  their order of first appearance; the diagnoser's context hash covers those ids, so it is checked as reproducible and
  its bytes are pinned instead). The snapshot export's digest was taken with the pre-move `context.py` and
  `snapshot.py` checked out from the base, then the moved code restored: the same digest
  (`17d4715a…c367`). After the move all four tests pass with the digests unchanged.
- **Identity pins.** `tests/test_identity_pins.py` passes; `tests/goldens/identities.toml` and
  `identity_shapes.toml` are untouched. No card reaches a hash, seed, manifest or prompt (renderings take scalar
  fields from it).
- **Goldens.** The diagnosis journey, due-queue and grade-application goldens are in the affected run (section 7).
- **Shadow rebuild.** Nothing replayed reads a card (spec §9); the rebuild and shadow-rebuild tests are in the
  affected run.

## 6. Tests

`tests/test_claim_cards.py` (9): support only from what tested this version (an observation that pinned two bundles
supports the matched one and is against the rival; open-set evidence is against both; a negative delta is against, a
positive one support; an episode's earlier version is untested); an unmeasured rival gets nothing from a check on its
topic; a repair that worked with a zero delta is context, as is an unadmitted observation; the episode and legacy
counts; the cutoff admits records by its own rule; the read is ten queries for one head and for four; a failing part
only the card reads fails alone; a store without a database reads nothing; `since` lists later work on the skill,
including an answer the rebuilt cache does not hold (its rows deleted from `facet_outcome_observations` after the
rebuild), with facts and the relation to the raising item. Shared world: `tests/claim_card_helpers.py`.

Fail-first: the characterization above. The behaviour tests were written after `claims.py`; one expectation was
corrected after its first run (the open-set observation is against h2 as well as its rival: the test was wrong).

## 7. Commands and results

All through the scratch wrapper; each pytest in a 5G memory scope, `-n 4` at most, behind the suite lock for the
long runs.

| Command | Result |
|---|---|
| `uv sync --extra dev --extra mobile --extra tui --extra notebook`; `uv pip install --offline pypdfium2==5.14.0` | installed |
| `pytest tests/test_claim_renderings.py` before the move | `3 passed` (digests pinned), the export's digest from the base code |
| `pytest tests/test_claim_cards.py tests/test_claim_renderings.py` after | `13 passed` |
| `pytest` claim tests, `test_identity_pins`, `test_retired_config_identities`, `test_effective_defaults_golden`, `test_cli_help_snapshot`, `test_structure_ratchets` | `442 passed` |
| `pytest tests/test_architecture.py` (alone) | `18 passed` |
| `pytest tests/test_test_layout.py` (alone) | `3 passed` |
| `ruff check` | `All checks passed!` |
| `lint-imports --no-cache` | `Contracts: 56 kept, 0 broken.` |
| `scripts/affected_tests.py --base cf8a42b4a1`: 498 files, `-m "not arc_close"`, five chunks of 100 at `-n 4` behind the suite lock, on EP1's tree | `2033 passed, 10 skipped, 4 xfailed`; `2256 passed, 6 skipped`; `1932 passed, 3 skipped`; `1585 passed`; `2568 passed, 7 skipped`: 10,374 passed, 26 skipped, 4 xfailed (existing strict xfails), 0 failed |
| `scripts/check_gate_partition.py` | `collected 36999: landing 36933 + arc_close 66` |

The first chunk ran on EP1's commit before EP2's edits began; the other four on a clean checkout of the same commit
(EP2 was committed on a side branch meanwhile).

## 8. Not checked

- The landing and arc-close gates, the durability lane (the orchestrator's).
- Owner data: no vault was opened, so the read's cost on a real vault and how many stored hypotheses have tested
  evidence are not known; the measurement is synthetic.
- The effective-posterior reading (section 1 item 9) on episodes the evidence-reading fix rereads.

## 9. What EP3a and EP4 get

EP3a renders `supported_by`, `against`, `last_tested`, `context`, `weight` and (after deciding where it is derived)
`since` in the Decider's text view; EP4 moves the diagnoser, chat and authoring onto the new fields under the
playbook and retires `legacy`.
