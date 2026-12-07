# EP2: a manifest of what each model call was shown

Evidence packets spec (`docs/specs/spec_evidence_packets_v1.md`) §7.3, §7.5-§7.6, §7.7.3 item 3, §7.7.4, §8 EP2, §9,
§10; the Nov 16 audit's P1 (`docs/reviews/refactor-strategy-v3-audit-2026-11-16.md` §3). A structure step: no served
decision, prompt, stored value, seed or cache key changes; no migration, table, payload store, config key, algorithm
tag, kill switch or hand-set constant; no retention change.

- **Base:** EP1's record commit on `ep/ep1-ep2` (origin/main `cf8a42b4a1`, migration head 280).
- **New modules:** `src/learnloop/db/stores/packets.py` (the manifest builder for the router's two calls, the
  action model's card account, and `as_recorded`), `src/learnloop/scheduling/router_forecasts.py` (the
  trace adapter).
- **Changed:** `daily_plan/boundary_records.py` (a `packet` child under each routed model answer),
  `daily_plan/objective_chooser.py` (the action model's card account rides on the decision's record),
  `scheduling/prediction_snapshots.py` (`SnapshotParts.manifest`, written only when stated),
  `diagnosis/forecast_receipts.py` and `diagnosis/split/jobs.py` (the diagnoser's forecasts name its capture).

## 1. Judgment calls to read first

1. **No migration, no table.** The manifest is a decision record of kind `packet` (the audit: "a `kind` on the
   existing table"), written by the container in the block's own transaction with the plan block's other records,
   through `provenance.write` (never raises, its own savepoint, its own id stream: the router's decision id and seed
   do not move).
2. **The diagnosis family gets no packet row.** D8 made the frozen capture (`diagnosis_input_captures`) that
   family's manifest ("no second record of the same input", `input_captures.packet_detail`), and the capture already
   holds the cutoff, the fragments with their hashes and sizes, and the request's hash and size. `as_recorded` reads a
   capture id, or a diagnosis record (through `text_write_provenance`), with `packet_detail`; a pointer row would add
   nothing it cannot resolve and would add rows to every diagnosis journey.
3. **Which calls.** The Decider and the action model on every routed decision (the objective path, the R2 mixture
   and a follow-up's `plan_interrupt` share `component_records`), each when its builder offered something or its
   request was sent. The numeric policy and the staged rule are not model calls. Other model calls (grading, tutor,
   authoring) are not decisions the router logs; the capture covers grading where D8 captures it.
4. **The pointer.** `detail_table = router_decisions`, `detail_id` = the decision row; the payload rows are found by
   `(decision_id, kind)` and checked by recomputing their hash from the stored bytes. The payload row ids are minted
   at the decision write after the records are built, and pointing at them would have meant reordering that write.
5. **Retention unchanged (Q7 open).** Router payloads go after `router.payload_retention_days` (default 365) and the
   decision records' facts with them (migration 254). So under today's retention a manifest's row lists and stages
   are pruned with the payloads; its versions (builder, prompt, evidence hash, request and response hashes) stay for
   good, because the trigger keeps `versions_json`. `as_recorded` says `pruned` for both. Keeping manifests for good,
   as the spec's recommendation reads, is the owner's Q7.
6. **Sections and cuts, honestly.** The action model's card: each history section's offered, kept and byte-cut rows
   (`left_out`, rule `oldest_first_within_section`), and a flag where a source query reached its row limit (its
   unreturned rows were never counted, so the number is not recorded). The Decider's card: each section's kept rows
   and the builder's truncation counts by rule as they stand (`dropped_successes`, `dropped_excerpts`, ...); its
   trims are by kind and not all are per-section rows, so they are recorded as the builder reports them, not mapped.
7. **Snapshot reference, only when stated.** `versions_json.snapshot.manifest` appears only on receipts whose
   producer names a recorded input (today: the diagnoser's next-observation forecasts, naming its capture), so every
   other receipt keeps its bytes and EPp's pins do not move.
8. **The trace adapter scores one option.** One realized block resolves only the option taken (`scored: true`);
   the other options' forecasts are counterfactual. The forecasts stay apart from the choice probabilities, the
   mixture's propensities, the rollouts' values and the numeric `p_cold_7`, which keep their own trace fields. No
   resolver exists yet, so the target names it `router_option_forecast@unversioned` (the snapshot writer's
   convention for an unversioned field).

## 2. The manifest

`packet` record: parent = the `model_answer` it fed; status = that answer's; `decided_by` = `router_decider` or
`router_llm`; `rule` = `packet_manifest/1`; detail = the decision row. Facts (ids, numbers, codes only):

| Fact | What |
|---|---|
| `stages` | `offered` (the builder produced a card), `sent` (a request payload exists), `answered` (sent, answered in time, a response stored) |
| `sections` | per section: `offered`, `kept`, `cut_by_bytes`, `source_limit_reached`, the cutting `rule` |
| `kept` | per section, each kept row's id (its evidence, attempt, hypothesis or own id, `provenance.ref`) and the first 16 hex of its content's sha256 |
| `cuts` | the Decider card's truncation counts by rule |
| `renderings` | bytes and sha256 of the card's JSON and text (Decider) or the frozen state (action model) |
| `request`, `response`, `card` | the payload kind, its stored `content_hash`, and the bytes and sha256 of what was dispatched |
| `cutoff` | the preset (`current`, the router's read at the decision) and the sha256 of its serialization |

Versions: the manifest version, the builder (card version), the prompt (the request's format version), the evidence
hash and the request and response hashes.

`as_recorded(connection, decision_id, retention_days=, now=)` takes a router decision row, a plan block, a model
answer, a packet record, a diagnosis record or a capture id, and returns each packet with its manifest (`exact`, or
`pruned` once retention cleared its facts) and each payload `exact`, `pruned`, `missing` (with the reason:
`not_stored`, `hash_mismatch`, `no_decision_row`) or `not_sent`; and each capture's `packet_detail`.

## 3. The trace adapter

`scheduling.router_forecasts.option_forecasts(connection, decision_id)` (in `scheduling`, beside the snapshot
contract: in `router_objective` it would have closed a package cycle with `scheduling`): per option and lag (1, 7, 30 days),
the LLM's frozen forecast from the trace as a snapshot: cutoff (`current`, the trace and decision as its source),
target (the option's main topic, action `plan_option`, horizon in days after the block, anchored at the decision;
pinned `target_hash`), the binary distribution, provenance (forecaster, schema, model, whether it reached Q̄) and
the manifest reference (the decision row and the action model's packet record). Read only.

## 4. Proof of no behaviour change

- **No served value moves:** the records are written after the decision, in the block's transaction; the packet
  inputs ride on the decision's record dict, which the ledger stores by named fields; the action model's card
  account is computed from the frozen state after the request is built. Only a call that gets a packet takes its
  `model_answer`'s record id early, so every other record's id is drawn as before.
- **Identity pins:** unchanged; `tests/goldens/identities.toml` and `identity_shapes.toml` untouched, no `--write`.
  No registered identity gains the manifest reference: EPp's pinned snapshot inputs state none, and the key is
  written only when stated. No playbook step is needed.
- **Goldens:** one regenerated, `tests/fixtures/diagnosis_journey_golden.json`
  (`DIAGNOSIS_JOURNEY_WRITE_GOLDEN=1`): its diff is 12 added lines, three `"manifest": {"detail_id": "<id:N>",
  "detail_table": "diagnosis_input_captures"}` blocks in the diagnoser's receipts, each `<id:N>` an existing
  placeholder (the capture's), so no other placeholder was renumbered and nothing else changed. Every other golden
  test passes unchanged; no golden journey makes a routed decision with packet rows recorded.
- **Structure ratchets:** pass with no number raised (`golden_json_lines` absorbed the 12 lines within its
  golden).

## 5. Tests

`tests/test_ep2_packet_manifests.py` (8), on a routed plan journey (fakes; no model is called): each routed call
records what it was shown under the answer it fed, with sections that add up and dispatched bytes that match the
recorded hash; no manifest carries an item's or a learner's text; `as_recorded` reads every payload `exact` and is
unchanged by a regrade and a held grade, and reads the same from the plan block, a model answer or the packet;
pruned payloads read `pruned` after the window and `missing` (`not_stored`) inside it, and a manifest whose facts
retention cleared reads `pruned` with its versioned hashes; a model never asked reads `not_sent`; the trace's
forecasts read as snapshots linked to the action model's packet, with no receipt written; a diagnosis input reads
through its capture with no second record; a snapshot names its manifest only when stated.

Fail-first: with `boundary_records.py` and `prediction_snapshots.py` at EP1's commit (the new modules present), 4
failed (no packet records, no manifest key) and 4 passed; two of the four passed vacuously over no packets, and now
assert the packets exist.

## 6. Commands and results

All through the scratch wrapper; each pytest in a 5G memory scope at `-n 4` at most, behind the suite lock for the
long runs.

| Command | Result |
|---|---|
| `pytest tests/test_ep2_packet_manifests.py` with the two writers at EP1's commit | `4 failed, 4 passed` |
| the same at the tip | `8 passed` |
| `pytest` every `tests/*golden*.py`, `test_identity_pins`, `test_structure_ratchets`, `test_epp_prediction_snapshots`, `test_forecast_receipts`, `test_capture_payload_states` | `1 failed, 586 passed, 1 xfailed` (the diagnosis journey's `recurrence_judge` stage: the three manifest keys), then `23 passed` after the regeneration |
| `pytest` EP2 and EP1 tests, `test_identity_pins`, `test_retired_config_identities`, `test_effective_defaults_golden`, `test_cli_help_snapshot`, `test_structure_ratchets` | `450 passed` |
| `pytest tests/test_architecture.py` (alone) | first `1 failed, 17 passed` (a new function-local `diagnosis.forecast_receipts -> scheduling.prediction_snapshots` edge: made a module-level import beside the module's existing `scheduling` imports), then `18 passed` |
| `pytest tests/test_test_layout.py` (alone) | `3 passed` |
| `lint-imports --no-cache` | first 1 broken (`router_objective -> scheduling` closed a frozen package cycle: the adapter moved to `scheduling.router_forecasts`), then `Contracts: 56 kept, 0 broken.` |
| `ruff check` | `All checks passed!` |
| `scripts/affected_tests.py --base <EP1's record commit>`: 733 files, `-m "not arc_close"`, eight chunks behind the suite lock | `1868 passed, 7 skipped`; `1933 passed, 15 skipped, 4 xfailed`; `2248 passed`; `2060 passed, 14 skipped`; `1482 passed, 15 skipped`; `1676 passed, 2 xfailed`; `1816 passed, 12 skipped`; `1687 passed, 6 skipped`: 14,770 passed, 69 skipped, 6 xfailed (existing), 0 failed |
| `scripts/check_gate_partition.py` | `collected 37007: landing 36941 + arc_close 66` |

## 7. Not checked

- The landing and arc-close gates, the durability lane.
- `learnloop why` rendering the packet under its model answer (the records are its children; the view was not run).
- Owner data: no vault was opened.

## 8. Open

- **Q7** (retention of router payloads and decision facts, now that manifests point at them): open; today's
  retention is unchanged and `as_recorded` says `pruned`.
- EP2s (status events, a migration, after L2): not in scope.

## 9. What EP3a needs next

EP3a (the Decider reads `render_text(view)` with the objective question) builds `EvidenceView` over EP0's facts and
EP1's cards, renders the Decider's text from it, and records each call through this manifest (its sections become
the view's); it measures the Decider's latency and cost at the candidate size, which needs the owner's approval for
the calls. It is advice only (versions and pins move, no tag). Owner questions in its way: **Q1** (one view for both
router models: EP3a is its first half), **Q2** (the limit: today's through EP3a, the default set at EP3b from these
manifests' cut counts); Q3 (statements for the action model) waits for SR-1 and blocks EP3b, not EP3a; Q4/Q9 are
EP5a's, Q5 EP4's, Q6 EP0's ledger, Q7 this step's retention, Q8 EP2s'.
