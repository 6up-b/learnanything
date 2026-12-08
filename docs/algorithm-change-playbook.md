# Algorithm-change playbook

Use this process when scoring, scheduling, projection, or admissibility
semantics change. A code change is not complete merely because new attempts use
it; existing vault history must remain interpretable and reproducible.

1. Decide whether the change alters persisted meaning. If it does, add a new
   immediate-successor `algorithm_version` in
   `learnloop.algorithm_versions`. Never silently reuse an old tag.
2. Keep raw ledgers and append-only receipts immutable. Add a correction or
   reinterpretation event when history needs new meaning; do not update the
   original evidence.
3. Add the tag's row to the upgrade table, `UPGRADES` in
   `learnloop.ops.upgrades`: `Link(<tag>, idempotent_projection)` when only new
   events behave differently, `Link(<tag>, whole_vault_rebuild)` when what is
   derived from history moves, or an `Activation` of its own when neither fits.
   The table supplies what every link must do: it refuses jumps, prepares the
   candidate projection before the atomic config rename (the journal first,
   the publication last, then the commit), and leaves the prior version
   readable if preparation fails. It also sets the database's tag (the writer
   fence's one row, `learnloop.db.writer_fence`, migration 275) inside the
   activation's transaction, so a process still holding the predecessor's
   config cannot commit a tag-dependent write after the commit
   (`docs/reviews/refactor-writer-fence.md`). Add the row to `EXPECTED_ACTIVATIONS` in
   `tests/test_upgrades.py`; the table's tests then run over it. A new tag is
   one constant, one row and one test row.
4. Regenerate the effective defaults (`uv run python
   tests/test_effective_defaults_golden.py --write`) and commit
   `tests/goldens/effective_defaults.toml` with the change: the new tag shows as
   its `algorithms.algorithm_version` line and each new key as its own line. A
   changed default that changes persisted meaning without a version decision is
   a reproducibility bug; the golden line puts that decision in front of review.
   Regenerate `tests/goldens/identities.toml` (`uv run python
   tests/test_identity_pins.py --write`) only together with such a decision: a
   moved identity pin (a cache key, manifest or version hash, seed) with no
   version decision is the same bug.
5. Classify every new table in `learnloop.db.table_roles`. A new `DERIVED` table
   must have exactly one registered rebuild owner; a new `RAW_LEDGER` or
   `RECEIPT` table must never be cleared by replay.
6. Extend replay-completeness and rebuild-equivalence tests. The same-version
   rebuild on the golden fixture must reproduce the same semantic projection,
   ignoring only explicitly documented surrogate IDs and write timestamps.
7. Run a shadow rebuild against a copied database and inspect mastery, facet,
   and scheduling deltas before applying the version to a live vault. Verify the
   live database hash is unchanged.
8. Exercise the complete predecessor-to-successor upgrade path, foreign-key
   checks, doctor, and a second idempotent rebuild: `tests/test_upgrades.py`
   runs every row of the table on one small vault (activation, recovery after a
   death at each point, an idempotent re-run), and the shadow rebuild of step 7
   on copies shows what the activation changes. The upgrade below
   `OLDEST_SUPPORTED` is not in this code: it is the code of each floor's git
   tag (`pre-floor`, then `pre-floor-mvp-0.84`; ADR-019), so a fixture below
   the floor (`fixtures/migration_head` is at `mvp-0.6`) is opened only through
   the tests' allowance and never upgraded here. When the floor rises, its
   rows leave the table in the same commit and the orchestrator tags the
   commit before it `pre-floor-mvp-0.NN`; a test that still upgrades across a
   removed row puts the rows back for itself (`tests/below_floor_upgrades.py`).

New vaults start at `LATEST_ALGORITHM_VERSION` (owner decision 2026-10-12,
Slice 1 M2 open question 1). The successors form one linear chain,
`SUCCESSOR_CHAIN` in `learnloop.algorithm_versions`: a successor merge appends
its tag there (`LATEST_ALGORITHM_VERSION` and every set derived from the chain
follow). A successor's set (`successors_from(TAG)`) is needed only while a vault
can hold a tag below it, or where code compares a stored row's tag: once the
floor (ADR-019) reaches the tag, its gate is its kill switch alone, and the set
goes (refactor D6 left `PLACEMENT_VERSIONS`, `DECIDER_TIER1_VERSIONS` and
`FAILURE_SHARE_VERSIONS` for stored rows, `FACET_BELIEF_FIX_VERSIONS` above the
floor, and `FIGURE_WAIT_VERSIONS` in a parallel lane's module). Every tag's
effective defaults are the latest's apart from the label
(`tests/test_effective_defaults_golden.py`), so a new key is inert below its
own tag by its gate, not by a per-version default.

Recorded exception, not a rule: on 2026-10-12 the owner's placement decisions
amended `mvp-0.11` in place, hours after it merged and before any vault this
repository tracks had reached it (as the PF-c fix amended `mvp-0.10`). The
amendment is recorded beside the version and in
`docs/reviews/placement-owner-decisions.md`, with items 4 and 6-8 run for it.
Any other in-place amendment takes its own owner decision; by default a change
to persisted meaning mints a new tag.

Recorded exception, 2026-12-08 (owner: append auto-apply with no tag): KX4
auto-applies an append's new coverage under the current tag. It changes which
content is on the map and when, not which answers count or how: an
auto-applied question goes through the same accept path, eligibility checks
and serving rules as one the learner accepts with a tap, and the measurement
admission rules of `mvp-0.27` apply to it unchanged. Each proposal records the
admission rule that applied (`versions["policy"]`, `append_new_coverage/1`),
so a later change of the rule is visible per proposal without a tag
(`docs/reviews/refactor-kx4-append-auto-apply.md`, ledger KX4-3).

Recorded amendments of `mvp-0.59`, 2026-11-13 and 2026-11-14, made while the
owner's vault report showed every live vault at `mvp-0.58`: the corrections to
the facet-belief fixes, under the tag's own switch
(`docs/reviews/refactor-phase-1-fixes-successor.md`), and the robust
completion gate fixes (refactor bug ledger D-39), under their own switch
`probe.episode.robust_gate_fixes` (`docs/reviews/refactor-k9.0b.md`). Each is
gated by one predicate over one tag set, so if a vault reaches `mvp-0.59`
before an amendment lands, the amendment becomes `mvp-0.60` by changing that
set, with its own upgrade row; each record says which lines. The grade channel
fixes (refactor bug ledger D-36, D-52), built as such an amendment and held
for the owner while a vault reached `mvp-0.59`, became `mvp-0.60` that way
(owner decision 2026-11-17), without a kill switch by the 2026-11-16 rule
below (`docs/reviews/refactor-adfix3.md`, step d).

Recorded owner decision, 2026-10-13 (route-check-in-grader): mvp-0.17's
separate proofs route check was removed from serving. Its kill switch already
defined that state (`proof_check.enabled = false` grades new answers as
mvp-0.16), so an mvp-0.17 vault now serves that permitted state without a new
tag, while its records keep their meaning and replay exactly
(`fixtures/mvp017_route_check_replay`). The rules that replaced it change
grading for new answers, so they mint a successor (built as mvp-0.18, a
placeholder, and relabelled mvp-0.20 at its merge after the sources track;
mvp-0.18 and mvp-0.19 vaults also grade new answers without the check).
See `docs/reviews/route-check-in-grader.md`.

Recorded owner rule, 2026-10-13 (method-explicit items): rubric criteria name
the fact a step establishes, not the method; an item whose target IS a method
records it as `PracticeItem.required_method` and is presented with the
instruction "Use {method} in your answer." rendered from that field. The
grading side changes grading for new answers on required-method items (a
criterion tied to the required method is graded on use of that method,
`own-route-v2`), so it mints a successor, built as `mvp-0.22-placeholder` and
relabelled mvp-0.25 at its merge after router R2b + R2c (mvp-0.24), with the
kill switch `required_method.enabled` grading exactly as mvp-0.24. The
generation side
(criteria phrased by fact on every writer, the required method written only on
a method target) is a content change, and existing method-phrased criteria are
flagged (`criterion:method_phrased`) and repaired only through proposals the
owner confirms, never rewritten. An answer is graded under the required
method its assessment contract froze when the item was presented, never one
the item gained later (grading and regrading alike); while the rules are on, a
regrade of a required-method item also reads the statement and rubric from
that contract, and its rows cite it, so a content edit never changes how a
past answer's method is enforced. The field is the ONE authority (redesign,
2026-10-14): grading, regrading and replay never parse the prompt to decide
whether a method applies. The instruction is never stored in the statement
(round 3): it is rendered from the field as a separate block wherever the
item is shown, and into the grader's question from the frozen contract, so
no writer appends it, no validation looks for it and nothing edits a
statement to add or remove it. A textbook statement is judged once at import
by the Decider, else the LLM judge, ledgered; a PF variant's stem is judged
once before publication; a statement reader survives only as an advisory
doctor/report flag. A frozen regrade binds the key status of the content it
graded, not the item's current content, and a historical one whose inherited
default rubric cannot be recovered binds unverified. See
`docs/reviews/method-explicit-items.md` and
`docs/reviews/method-explicit-items-codex-review.md` ("Redesign").

Recorded rule, 2026-10-16 (regrade contracts, successor mvp-0.26): a grade is
replayed against the contract it was graded under, never against the item as it
is at replay time. Every writer of a grading epoch (a first grade, a regrade, an
adjudication's evidence revision) cites the assessment contract it graded
against on every row, in its own transaction, and stamps the attempt's next
`grading_revision`; a regrade or an adjudication supersedes every live row, so
an attempt has one current epoch. `learnloop.grading_epochs` is the one
definition of the epochs and of the current one (chosen among the live rows,
never by a first-seen stamp); replay, the projection, the facet timeline and
every reader that needs "the grade now" read it there. An epoch with no contract
on record is held for review rather than divided by today's maximum (and never
clamped). See `docs/reviews/regrade-contract-replay.md`.

Recorded rule, 2026-10-17 (one eligibility decision, successor mvp-0.27): a
change to which items are served as measurements, or to which new attempts are
primed, is a successor with a kill switch even when replay is unchanged, because
replay reading recorded flags says nothing about new admissions (the stage
shipped untagged; its Codex review F4). Below the tag, or with
`eligibility.enabled` off, every serve path and submit keep the predecessor's
code, not a re-derivation of it. A cold measurement its selected surface can no
longer give a cold reading is ended with a typed disposition when a serve sees
it, never re-timed into a check the practice answer would contaminate. See
`docs/reviews/serve-eligibility-decision-codex-review.md`.

Recorded rule, 2026-11-16 (owner; `docs/specs/refactor_strategy_v3.md` §2.20): a
new successor ships with its tag, its upgrade row and its test row, and with no
kill switch unless the owner asks for one to monitor it. The 2026-10-17 rule's
tag requirement stands; its "with a kill switch" no longer binds a new
successor. Without a switch there is no off path to keep or test. Undoing a
successor: before a vault is upgraded to its tag, revert the landing; after, a
follow-up successor that restores the old behaviour (a tag is never reused or
stepped back), or a restore of a copy taken before the upgrade. Existing
switches are not affected: they go by ADR-019's rule as the floor moves.

Recorded rule, 2026-11-04 (router objective RO1, successor mvp-0.46;
`docs/specs/spec_router_objective_v1.md` §5, `docs/reviews/router-ro1.md`): a
config switch that changes how a projection is derived is a projection change.
Live writes follow the config at once, but stored state written before the
switch keeps its old derivation until a whole-vault rebuild, so the rebuild's
receipt records the switches it derived under
(`derived_state_rebuilds.projection_switches_json`) and `doctor` warns while
the config and that record disagree. RO1's effect on `due_at`: the surprise
interval factor is no longer applied, so each reviewed item's stored interval
becomes `interval_for_retention(S)`, its old interval divided by the factor it
carried (a ratio within `[1/f_max, 1/f_min]`). The upgrade activates with a
whole-vault rebuild, and `learnloop rebuild --shadow --json` reports the due-date
shifts, the queue due now and admission's review load before and after
(`schedule_effects`) on a copy first.

Changes in `learnloop.substrate.compat` require a separate compatibility
decision and a fixture representing the historical vault shape. They are never
folded into an algorithm bump as incidental cleanup.
