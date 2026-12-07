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

## 0d. Merging origin/main 034fb46dc7 (mvp-0.86): two route digests re-pinned

| What moved | Why | Proof |
|---|---|---|
| `test_ep2_route_requests.py`'s `objective_block` and `objective_interrupt` digests (`bf9d0fd9…e120c2` to `83214759…51ecf8`, `bed2901e…321e8b` to `e01c7409…536fc4`); the R2 routes' digests still match | The objective routes run at `LATEST_ALGORITHM_VERSION`, and every stored card records it in `decision.algorithm_version`. Reveal adjudication's tag moved it from `mvp-0.85` to `mvp-0.86`. That one field is the only byte that differs (once in `objective_block`, in its one card; twice in `objective_interrupt`, in each of its two cards). Both models' requests and answers are byte-identical, and no lesson option's display-only `why`/`reason` reaches a request or a stored payload. The R2 routes run at a pinned version, so they did not move. | The routes' normalized payloads were dumped at the pre-merge tip `cb4c5e1f10` (which gives the old digests), at the merged tip (the new ones) and on a `git archive` export of origin/main `034fb46dc7` with only the two test helpers this route harness needs added (`packet_route_helpers.py`, `claim_card_helpers.py`). Main alone gives the new digests; its dumps are byte-identical to the merged tip's. The pre-merge and merged dumps differ in those two or four lines only. |

## 0c. Third review (2026-12-07): packets built from their parent as stored

| Finding | Fix | Fail-first / proof |
|---|---|---|
| **Blocker:** a packet was built from its parent record as passed, not as `provenance.write` completed it. With no enclosing trace scope the parent got a fresh trace from the decision records' stream, and each packet drew another (`provenance.py:295`), shifting every later record's id and carrying a trace that was not its parent's. Found under the workflow follow-up's gate record (`followup_run/router.py`); the same held for the mid-block restraint's model answers (`plan_records.plan_interrupt` gives its records no trace), so both callers were affected | `packets.write_with_packets` (block and mid-block model answers) and `packets.write_under` (the workflow's gate record) read the stored row's `trace_id` and `created_at` back after the write and build each packet from them: a packet draws nothing from any stream and shares its parent's trace | `test_the_workflow_followups_packets_move_no_other_record` and `test_untraced_mid_block_packets_move_no_other_record` (untraced, through one more record written afterwards; ids and traces equal with packets off; every packet on its parent's trace): against the second round's code, 2 failed. The identity script now runs all seven journeys untraced and writes one more record after each: second round against base, the R2 restraint, the objective follow-up and the workflow moved 3, 3 and 1 record ids and traces (the last record's included) and 2 packets each sat on a trace not their parent's; this round against base, all seven **identical**, the last record's id and trace equal, every packet on its parent's trace |

## 0b. Second fix round (re-review 2026-12-07): the packet claims only what the router layer sees

The re-review (`ep12-verify2-astra-2026-12-07.md`) confirmed the id stream, the pre-trim counts and retention fixed and
found three blockers, one major and one minor; the coordinator ruled that N1/N2 are fixed by **narrowing what the
packet claims**, not by instrumenting the transports. This section supersedes §0 and the rest where they differ; the
manifest is now `packet_manifest/3`.

| Finding | Fix | Fail-first |
|---|---|---|
| **N1 (blocker):** a request still out at the decision read `not_sent` (the timeout's stand-in carried nothing) | The prefetch publishes each component's operations as each starts (`Prefetch.operations`, filled by `call_decider`/`call_llm` through the shared list), and the timeout's stand-in carries a snapshot of them: an operation started and not returned reads `attempted`, outcome `pending`. A call with no record of an operation and no refusal reads `unknown`, reported as unknown, never as `not_sent`. Only `not_attempted` reads `not_sent` | `test_a_call_still_out_at_the_decision_reads_attempted_and_pending_never_not_sent` (both models gated, a 0.2 s timeout) |
| **N2 (blocker):** attempts were operations, not physical requests (a chat provider's internal JSON repair, the Decider's input-limit rejection before HTTP), so `refused`/`exact` claims were wrong | The packet names **operations** (`operations.operations`: each a call into the provider, its ordinal, what a correction corrected, its outcome `answered` / `rejected` / `failed` / `pending`, `refusal: budget` when the daily guard refused inside it, and the sha256 and size of the prompt the router prepared for it). The state is `not_attempted` (refused before any operation: the reachability probe, a route not ready; with the reason), `attempted` (the last operation's outcome) or `unknown`. Every packet says `caveat: provider_may_repair_or_retry_internally` and `provider_repair: not_observed` (no provider result exposes a repair; no transport plumbing was added). The stored request reads `prepared` (the prompt the router handed the provider for the operation whose answer was kept), never `exact`; a correction's prompt is not retained (`missing`, `operation_prompt_not_retained`). The response reads `stored`. Ledger row EP2-1 records that physical dispatch and provider repairs are not observed, for EP3a to decide whether it needs them | `test_an_answered_call_claims_its_prepared_prompt_never_an_exact_one`, `test_a_chat_answer_the_provider_could_not_repair_claims_nothing_sent_or_exact`, `test_a_decider_input_limit_rejection_reads_attempted_and_failed_with_no_sent_claim`, `test_only_a_refusal_before_any_operation_reads_not_sent` |
| **N3 (blocker):** packet preparation sat outside the guard: an accepted Decider answer with an escaped lone surrogate in its `id` raised `UnicodeEncodeError` while hashing, sending the block's chooser to the rule's fallback and failing the mid-block restraint | `router_chooser._packet_inputs` guards each call's whole preparation (inventory, hashing, serialization): on any exception it logs and omits that call's packet; the chosen outcome and every other record stand | `test_an_unencodable_answer_drops_only_that_calls_packet[r2_restraint]`, `[objective_block]`: on the first round's code the block fell back (`chooser_error`) and the restraint raised; now the chooser's decision stands and only the Decider's packet is missing |
| **N4 (major):** the workflow follow-up's writer (`followup_run/router.py`) wrote only its `followup_gate` record | It writes no model answers today, so (per the ruling) none were added: the gate record is built and written exactly as before (`refusal_records.built` then `provenance.write`, what `write_on` did), and each routed call's packet hangs from it under `<gate id>:packet:<call>` (`packets.write_under`) | `test_the_workflow_followup_persists_its_packets_under_its_gate_record`; `test_the_workflow_followups_packets_move_no_other_record`; the identity script's new `workflow_followup` journey (below) |
| **N5 (minor):** learning-object inventory rows had `id: null` | `card_sections` returns `(key, row)` pairs; a learning object's row is named by its mapping key, its hash still over the row content unchanged | `test_a_learning_objects_inventory_row_carries_its_key` |

Run against the first fix round's code (committed first, `4924a9154b`): 9 failed, 1 passed (the workflow's
no-moved-record check, which held because that writer wrote no packet at all).

**Identity, again.** The frozen-clock script now has seven journeys (the six of §0 and a workflow follow-up decided and
persisted through `followup_run.router.decide` and `record_decision`). Base (`git archive cf8a42b4a1`) against the
first fix round and against this round: every journey **identical** (ids, kinds, parents, traces, statuses, subjects,
rules, details, order; the wall-clock `created_at` is no longer compared, being unfrozen by the harness); the workflow
journey writes 2 records on every tree, plus 2 packets on this round's (none on the first round's).

**In the write.** The in-transaction work is not only attaching ids: the packet record is built from the prepared
inputs, then `provenance.write` validates the core (the no-prose check walks it) and serializes it to JSON before the
insert. Measured on the four routes (wide vault, fakes, three runs each): median **0.12 ms** per packet (max 0.20, 42
packets); the record-time preparation outside the write: median 0.38 ms per decision (max 0.67).

## 0. Fix round after the review (2026-12-07)

The review (`ep12-astra-review-2026-12-07.md`, static) found one blocker and five majors; the coordinator ruled on
each. This section supersedes what it contradicts below (the manifest is now `packet_manifest/2`).

| Finding | Fix | Fail-first / proof |
|---|---|---|
| **Blocker: existing record identities moved.** Packets drew from the decision records' id stream and model answers took their ids early | The record builders are the base's again (`boundary_records.py` byte for byte as at `cf8a42b4a1`). A new writer (`packets.write_with_packets`, used by the plan block's and the follow-up's writers) writes every record in its former order with the id it always got and, after each routed model answer, its packet under the derived id `<answer id>:packet`: no draw from any stream | A frozen-clock script (counting id streams, `ad23_contract_helpers._deterministic`) dumps every decision record's id, kind, parent, trace and order for six journeys (objective block with both models answering, with the LLM failing, with a failure record allocated during construction; R2 block; R2 restraint; objective follow-up) on a `git archive` export of `cf8a42b4a1` and on the tree. Reviewed EP2 against base: ids moved in all six (7, 12, 11, 5, 5, 6 records). Fix against base: **0 ids moved, same order, in all six**; the only difference is the plan block's wall-clock `created_at` (the two runs ran at different times; it is not frozen by the harness). In-tree: `test_writing_packets_moves_no_other_records_id_or_order` |
| **Prepared requests reported as sent** | The call records what reached its transport: `ComponentResult.attempts` (each attempt's ordinal, what it corrects, the exact text, its outcome: `pending`, `refused` by the daily guard, `failed`, `rejected` by the contract, `answered`) and `refused` (the reachability probe). The packet's dispatch state is `prepared`, `refused` (with the reason), `dispatched`, `answered` or `answered_late` (answered, but the decision did not take it); `as_recorded` says `not_sent` for anything not dispatched and keeps the prepared request's state apart | `test_a_refused_call_reads_not_sent_and_keeps_its_prepared_request` (an unreachable Decider, a budget-refused LLM) |
| **Corrected answers paired with the wrong prompt** | The manifest lists every attempt actually sent with the sha256 and size of its text, and names the attempt whose answer was kept (`produced_by`: the last accepted, else the last rejected answer the call kept). A request is `exact` only when the stored bytes are that attempt's; otherwise `missing` with `producing_attempt_not_retained`, the producing attempt, and which attempt the stored bytes are (with their own state) | `test_a_corrected_answer_names_the_attempt_that_produced_it` (a schema-valid answer missing one option, then the correction) |
| **Inventories absent on R2 and follow-up routes** | Every route's record assembly (`router_chooser._packet_inputs`, called where `_payloads` is) inventories both calls: the card's rows (offered, kept, removed, each kept row's id and hash), the text state's blocks as dispatched, what a follow-up's LLM state added (the learner's statements and the miss causes, counted by their builders through an optional `report`); the action model's own card on the objective block path. A call with no card says `inventory: {"unavailable": <reason>}` | `tests/test_ep2_route_requests.py`: first committed (`1730f14708`) and run against the builders before any inventory existed (4 passed: the four routes' stored payloads and cards under a frozen clock); after the change the same digests hold and each route's two calls carry an inventory |
| **Decider section counts reported no cuts** | The card builder counts each section's rows before any trim (from the inputs it trims) and keeps its own removal events; the inventory carries offered, kept, rows removed, whether the section was removed whole (still listed, kept 0), and excerpts stripped apart from rows removed; topic-keyed and nested lists (`confidence_7d`, the Reader's section) included | `test_the_decider_cards_counts_are_taken_before_the_trim_with_its_removal_events` |
| **Retention destroyed row identities and hashes** | The whole core (dispatch, inventories with kept-row ids and hashes, request, response and attempt hashes, cutoff, builder and prompt versions) is written to the packet's `versions_json`, which retention never touches (migration 254's trigger keeps it); `facts_json` holds a three-key summary. Only payload bytes are pruned, and `pruned` is per payload (a call never sent stays `not_sent`). No migration | `test_retention_prunes_only_bytes_and_the_manifest_core_stays` |

**Serve path.** Nothing EP2 adds runs ahead of a request or waits on a deadline: the card builder only counts (no
copy, no hash) while it builds; the calls' attempts keep a reference to the text sent and hash nothing; the
inventories and hashes are computed where the decision's record is assembled, after the answers are taken and before
the block's write opens; the writer only builds the record from those inputs and writes it. Measured on the router's
four routes (wide vault, fakes, three runs each): the record-time inputs median 0.36 ms per decision (max 0.40), the
in-transaction packet build and write median 0.10 ms per call (max 0.16), the builder's counts 0.013 ms; both calls'
inputs on a 60-answer card with a 58 KB request: median 1.14 ms (max 1.35). **A packet that cannot be built is logged
and dropped** (`test_a_packet_that_cannot_be_built_never_fails_the_learners_action`).

## 1. Judgment calls to read first

1. **No migration, no table.** The manifest is a decision record of kind `packet` (the audit: "a `kind` on the
   existing table"), written by the container in the block's own transaction after the plan block's other records,
   through `provenance.write` (never raises, its own savepoint) under an id derived from its model answer's.
2. **The diagnosis family gets no packet row.** D8 made the frozen capture (`diagnosis_input_captures`) that
   family's manifest ("no second record of the same input", `input_captures.packet_detail`), and the capture already
   holds the cutoff, the fragments with their hashes and sizes, and the request's hash and size. `as_recorded` reads a
   capture id, or a diagnosis record (through `text_write_provenance`), with `packet_detail`; a pointer row would add
   nothing it cannot resolve and would add rows to every diagnosis journey.
3. **Which calls.** The Decider and the action model on every routed decision whose record carries packet inputs
   (the objective block, the R2 block, the R2 restraint and the objective follow-up: every route that asks a model),
   whatever came of the call (a call never sent gets a packet that says so). The numeric policy and the staged rule
   are not model calls. Other model calls (grading, tutor,
   authoring) are not decisions the router logs; the capture covers grading where D8 captures it.
4. **The pointer.** `detail_table = router_decisions`, `detail_id` = the decision row; the payload rows are found by
   `(decision_id, kind)` and checked by recomputing their hash from the stored bytes. The payload row ids are minted
   at the decision write after the records are built, and pointing at them would have meant reordering that write.
5. **Retention unchanged (Q7 open).** Router payloads go after `router.payload_retention_days` (default 365), and
   retention replaces the decision records' facts after the same window (migration 254). The manifest's core lives in
   `versions_json`, which the trigger keeps, so it outlives the window; only payload bytes are gone, and `as_recorded`
   says `pruned` for each payload that was sent. Whether payloads should be kept longer is the owner's Q7.
6. **Sections and cuts, honestly.** The action model's card: each history section's offered, kept and byte-cut rows
   (`left_out`, rule `oldest_first_within_section`), and a flag where a source query reached its row limit (its
   unreturned rows were never counted, so the number is not recorded). The Decider's card: offered before the trim,
   kept, rows removed, sections removed whole, excerpts stripped, and the builder's events by rule. The source
   queries' own limits before the builder (`LEARNING_OBJECT_LIMIT`, `OPEN_PROBLEM_LIMIT` in the card gatherer) are
   not counted: what they never returned was never offered to the builder.
7. **Snapshot reference, only when stated.** `versions_json.snapshot.manifest` appears only on receipts whose
   producer names a recorded input (today: the diagnoser's next-observation forecasts, naming its capture), so every
   other receipt keeps its bytes and EPp's pins do not move.
8. **The trace adapter scores one option.** One realized block resolves only the option taken (`scored: true`);
   the other options' forecasts are counterfactual. The forecasts stay apart from the choice probabilities, the
   mixture's propensities, the rollouts' values and the numeric `p_cold_7`, which keep their own trace fields. No
   resolver exists yet, so the target names it `router_option_forecast@unversioned` (the snapshot writer's
   convention for an unversioned field).

## 2. The manifest (`packet_manifest/3`)

`packet` record: id `<model answer id>:packet` (or `<gate id>:packet:<call>` under a workflow follow-up's gate
record); parent = the record holding the call's answer; status = the parent's; `decided_by` = `router_decider` or
`router_llm`; `rule` = the manifest version; detail = the parent's. Its `facts_json` is a summary (`call`, the
operations state, `core: versions`); its core is in `versions_json.core` (ids, numbers, codes only):

| Core | What |
|---|---|
| `operations` | `state` (`not_attempted`, `attempted`, `unknown`), `reason` (for `not_attempted`: `unreachable`, `not_ready`), `outcome` (the last operation's), `operations` (per operation the router started: `ordinal`, `correcting`, `outcome`, `refusal`, `prepared` bytes and sha256), `produced_by` (the operation whose answer was kept), `caveat`, `provider_repair: not_observed`, and under a model answer `answer_taken` |
| `inventory` | `source` (`learner_state_card` or `objective_card`), `builder`, `sections` (per section: `offered`, `kept`, `rows_removed`, `section_removed`, and on the action model's card the `rule` and `source_limit_reached`), `kept` (per section, each kept row's id and the first 16 hex of its content's sha256), the card builder's `events` and `excerpts_stripped`, `renderings` (bytes and sha256 of the card's JSON and text, or of the frozen state), `state_blocks` (each `# heading` block of the dispatched state, its line count), `added` (what a follow-up's LLM state added, with its builders' counts); or `unavailable` with the reason |
| `request`, `response` | the payload kind, its stored `content_hash`, and the bytes and sha256 of the prepared request / the kept answer |
| `prompt` | the request's format version |
| `cutoff` | the preset (`current`, the router's read at the decision) and the sha256 of its serialization |

`as_recorded(connection, decision_id, retention_days=, now=)` takes a router decision row, a plan block or follow-up
record, a model answer, a packet record, a diagnosis record or a capture id, and returns each packet's core with its
payloads. The request: `not_sent` only for `not_attempted` (with the reason and the prepared request's own state),
`unknown` for `unknown`; for `attempted`, `prepared` when the stored bytes are the prepared prompt of the operation
that produced the kept answer (or of the last operation when none answered), `missing` with
`operation_prompt_not_retained` when a correction produced it (and which operation's prompt is stored), `pruned` after
the window, `missing` (`not_stored`, `not_recorded_at_decision`, `hash_mismatch`, `no_decision_row`) inside it, each
with the caveat. The response: `stored`, `pruned`, `missing`, or `no_answer`. Each capture: its `packet_detail`.

## 3. The trace adapter

`scheduling.router_forecasts.option_forecasts(connection, decision_id)` (in `scheduling`, beside the snapshot
contract: in `router_objective` it would have closed a package cycle with `scheduling`): per option and lag (1, 7, 30 days),
the LLM's frozen forecast from the trace as a snapshot: cutoff (`current`, the trace and decision as its source),
target (the option's main topic, action `plan_option`, horizon in days after the block, anchored at the decision;
pinned `target_hash`), the binary distribution, provenance (forecaster, schema, model, whether it reached Q̄) and
the manifest reference (the decision row and the action model's packet record). Read only.

## 4. Proof of no behaviour change

- **No served value moves:** the records are written after the decision, in the block's transaction; the packet
  inputs ride on the decision's record dict, which the ledger stores by named fields; the card's inventory rides in
  its payload dict, of which the ledger stores only the JSON and text. Every request on the four evidence routes is
  byte for byte what it was (`tests/test_ep2_route_requests.py`), and every existing record keeps its id and order
  (section 0).
- **Identity pins:** unchanged; `tests/goldens/identities.toml` and `identity_shapes.toml` untouched, no `--write`.
  No registered identity gains the manifest reference: EPp's pinned snapshot inputs state none, and the key is
  written only when stated. No playbook step is needed.
- **Goldens:** two regenerated, each by its writer. `tests/fixtures/diagnosis_journey_golden.json`
  (`DIAGNOSIS_JOURNEY_WRITE_GOLDEN=1`): 12 added lines, three `"manifest": {"detail_id": "<id:N>",
  "detail_table": "diagnosis_input_captures"}` blocks in the diagnoser's receipts, each `<id:N>` an existing
  placeholder (the capture's), so no other placeholder was renumbered and nothing else changed.
  `tests/goldens/post_miss_choice.json` (`POST_MISS_CHOICE_WRITE_GOLDEN=1`, fix round): its six digest lines, because
  each case's digested decision record now carries `packet_inputs`; with that key left out the old golden passed
  unchanged, and the served tally is identical. Every other golden test passes unchanged; no golden journey records a
  routed decision's packet rows.
- **Structure ratchets:** pass with no number raised (`golden_json_lines` absorbed the 12 lines within its
  golden).

## 5. Tests

`tests/test_ep2_packet_manifests.py` (12, after the fix round), on router journeys (fakes; no model is called): each
routed call's packet sits under the answer it fed with the derived id and its core in `versions_json`, its dispatched
bytes matching the recorded attempt; the action model's own card inventoried with sections that add up; no manifest
carries an item's or a learner's text; the Decider card's counts before the trim with its removal events; a refused
call reads `not_sent` and keeps its prepared request; a corrected answer names its producing attempt and its request
reads `missing` (`producing_attempt_not_retained`); `as_recorded` is unchanged by a regrade and a held grade and reads
the same from the plan block, a model answer or the packet; retention prunes only bytes (pruned after the window,
`missing`/`not_stored` inside it, a never-sent call still `not_sent`, a pruned manifest keeping its whole core);
writing packets moves no other record's id or order; a packet that cannot be built never fails the learner's action;
the trace's forecasts read as snapshots linked to the action model's packet; a diagnosis input reads through its
capture; a snapshot names its manifest only when stated. `tests/test_ep2_route_requests.py` (4): the four routes'
request bytes as before, and both calls inventoried on each.

Fail-first, first round: with `boundary_records.py` and `prediction_snapshots.py` at EP1's commit, 4 failed and 4
passed. Fix round: the route characterization passed (4) on the builders before any inventory; the new tests against
the reviewed EP2 code: 12 failed, 4 passed; the identity comparison against base: ids moved on all six journeys before,
none after (section 0).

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
| **Fix round** | |
| `pytest tests/test_ep2_route_requests.py` on the builders before any inventory (committed first, `1730f14708`) | `4 passed` (at `-n 1` and `-n 4`; the digests leave out the stored hash, which covers minted ids a process's earlier journeys shift) |
| the new tests against the reviewed EP2 code | `12 failed, 4 passed` |
| the identity script on base / reviewed EP2 / the fix (six journeys each, frozen clock, counting id streams) | reviewed EP2: ids moved on all six; fix: 0 moved, same order, identical but for the plan block's wall-clock `created_at` |
| `pytest` EP2 and EP1 tests, `test_identity_pins`, `test_retired_config_identities`, `test_effective_defaults_golden`, `test_cli_help_snapshot`, `test_structure_ratchets`, every `tests/*golden*.py` | `1 failed, 614 passed` (`engine.py` +2 lines over its ratchet: a comment removed, then `3 passed`) |
| `pytest tests/test_architecture.py` (alone); `tests/test_test_layout.py` (alone) | `18 passed`; `3 passed` |
| `lint-imports --no-cache`; `ruff check` | `Contracts: 56 kept, 0 broken.`; `All checks passed!` |
| `scripts/affected_tests.py --base <EP1's record commit>`: 1,021 files, `-m "not arc_close"`, eleven chunks behind the suite lock | 19,230 passed, 78 skipped, 6 xfailed (existing), **1 failed**: `test_post_miss_choice.py::test_the_post_miss_choice_serves_and_records_as_the_golden_says`, whose golden digests each case's whole decision record, which now carries `packet_inputs`. With `packet_inputs` left out of the serialization the old golden passed unchanged; regenerated by its writer (`POST_MISS_CHOICE_WRITE_GOLDEN=1`): six digest lines changed, the served tally identical; the file then `6 passed` |
| `scripts/check_gate_partition.py` | `collected 37015: landing 36949 + arc_close 66` |
| packet cost, measured (record-time inputs, in-transaction build and write, the builder's counts) | see section 0 |
| **Second fix round** | |
| `pytest tests/test_ep2_packet_claims.py` against the first round's code (committed first, `4924a9154b`) | `9 failed, 1 passed` |
| the same at the tip; with `test_ep2_packet_manifests.py` and `test_ep2_route_requests.py` | `10 passed`; together `26 passed` (the route digests unchanged) |
| the identity script, seven journeys, on base, the first round and this round | identical on every journey for both rounds against base; the workflow journey's 2 packets on this round only |
| `test_post_miss_choice.py`, whose golden digests whole decision records | the narrowed `packet_inputs` moved the six digest lines again; with `packet_inputs` left out the pre-EP2 golden (`cf8a42b4a1`) passes unchanged; regenerated by its writer |
| EP1 and EP2 tests, pins, retired identities, effective defaults, CLI help, structure ratchets, every golden, the post-miss file | `631 passed` |
| `pytest tests/test_architecture.py`; `tests/test_test_layout.py` (each alone) | `18 passed`; `3 passed` |
| `lint-imports --no-cache`; `ruff check` | `Contracts: 56 kept, 0 broken.`; `All checks passed!` |
| `scripts/affected_tests.py --base <EP1's record commit>`: 1,022 files, eleven chunks behind the suite lock | 19,241 passed, 78 skipped, 6 xfailed (existing), 0 failed |
| `scripts/check_gate_partition.py` | `collected 37025: landing 36959 + arc_close 66` |
| the four vault validators after regenerating | all pass; a second regeneration changes nothing |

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
