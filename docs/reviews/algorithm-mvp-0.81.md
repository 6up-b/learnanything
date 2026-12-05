# mvp-0.81: "Not right now" lets go of the question

Built as mvp-0.80; teacher TE6 (delayed checks held as exam items) landed first under that tag
(`docs/reviews/algorithm-mvp-0.80.md`), so this tag became its successor, mvp-0.81, at the merge. Nothing below
changed meaning in the renumbering; "below the tag" now includes mvp-0.80.

The reader workbench v3 review fix round (`docs/reviews/reader-wb3-fix-round.md`, "Review fix round", item 1). One
constant (`NOT_RIGHT_NOW_ALGORITHM_VERSION` in `algorithm_versions.py`, read through `not_right_now_on`), one upgrade
row (`ops/upgrades.py`: `idempotent_projection`), one test row (`tests/test_upgrades.py`). No migration. No kill switch
(owner rule, 2026-11-16). This file is the one place in the docs that writes the tag: every other record names the
constant, so the tag can be renumbered at landing (another unlanded branch may claim the same number).

**Why a tag.** The fix round first shipped these changes under `mvp-0.78` (WB3), reasoning that nothing new is stored
that replay reads. The adversarial review refuted that (the playbook's 2026-10-17 rule): a change to which items are
served, and to what the plan records, changes future admissions and decision records even when replay is unchanged.
The same seed over a different support draws a different exploration pick and a different randomized check, and the
records of those draws on an mvp-0.78 or mvp-0.79 vault would promise the old support.

## What changes at the tag

- **Serving holds a deferred item** (`scheduling/serving_exclusions.py`, `learner_deferred_item_ids`, the routine gate
  `learner_deferred`): an item whose latest deferral is inside its backoff, with no attempt since, is left out of every
  routine selection (Today's list, the plan's pool, the quick check, the objective's candidates) before exploration
  and randomized-check eligibility. The follow-up door holds the item's other follow-ups for the backoff
  (`hold_deferred_followups`), never a cold measurement (below).
- **The open plan lets it go.** A deferral in a session writes the plan's own `item_skipped` event
  (`learnloop_sidecar/handlers/adherence.py`, `practice.defer_not_now` through `daily_plan.skip_deferred_in_plan`), so
  Continue serves something else; the practice screen shows "Not right now" in place of Skip (`notRightNow.letsGo`).
  A stored plan that still holds a put-off item (one built or served before the deferral, a deferral made below the
  tag and still in its backoff at the upgrade, a phone deferral that named no session) is reconciled the same way:
  `daily_plan.engine._reconcile_changes` appends `item_displaced` with reason `learner_deferred` before the item is
  served, and nothing the plan recorded earlier is rewritten. A learner pick made after the deferral is the learner's
  own choice and is kept. Only a measurement due now keeps a put-off item in the plan: a cold check due now that the
  one eligibility decision administers cold (`serve_eligibility.cold_check_due_now`, the read the refusal below makes;
  the deferral would have been refused). A cold check due later exempts nothing: the question is displaced for its
  backoff and the check is served through the follow-up door when it falls due. The item comes back in a later plan
  once its backoff ends.
- **The put-off draft goes with it.** The deferral clears the session's checkpoint under the draft's retry key, in
  the deferral's one transaction, so a restart never restores the question. A self-grade disclosure the draft showed
  is settled exactly as the skip that clears a checkpoint settles it (`sessions.clear_checkpoint`); a draft that
  showed none writes nothing to the reveal ledger. A newer draft's checkpoint (another window, a newer retry key) is
  left alone. The practice screen stops saving once "Not right now" is pressed and drains its queued saves before it
  asks for the deferral, so its own late save never brings the question back. The server refuses no draft save: no
  stored state names the retry key a deferral settled (the checkpoint is deleted, a submission intent is immutable and
  carries no status, a deferral row carries no key), so a refusal by time refused legitimate newer drafts too, and an
  identity-exact one would need a migration.

## A check with a deadline is never put off (from the tag)

A question that is a measurement with a deadline is not deferrable: a due cold retry or certification check the one
eligibility decision administers cold now, a due "Check once" taken cold (a lesson's delayed check is one), the
day's randomized check, and an item an assessment holds (the one held class, `exam_material.held_items`: reserved
for a goal's exam, or a lesson's delayed check from its serve to its answer) or one made from held-out material
(`learnloop_sidecar.deferral_view.deadline_check`). A held delayed check is stored as a generated probe but refused as
a check, with the check's sentence. The one predicate, `deferrals.deferral_refusal`, refuses it with
`not_deferrable`, as it refuses probes and teach-backs (`learnloop_sidecar.deferral_view.deferral_refusal_now`). It
is decided before anything is prepared (building the plan's environment prepares the queue: a "Check once" an attempt
answered is satisfied, measurement states settled, follow-ups queued, background work started), from a read of the
vault's state, and decided again inside the deferral's transaction (the check's `not_before`, its window and the
item's coldness now). Coldness is read as submit reads it: a plain self-grade frozen in the session's checkpoint for
this item passes its retry key and frozen trace, so the display of its own key is exempt here as at submit (without
them the display read as an exposure, the check as practice, and the deferral went through while the answer,
submitted, would have been taken cold). Every surface reads that predicate:
the practice serve offers no "Not right now" and says in one sentence why ("This is a check: answer it now, or leave
it and it stays due."), the `d` key and `^s` put nothing off, and the phone's waiting room never lists such an item
(a refusal arriving after the room was read is shown as that sentence). Nothing is written by a refusal. Leaving the
check without answering is what it was on origin/main: Skip stays on the screen, and an unanswered check keeps its
normal expiry accounting.

A check that falls due later is none of these: the deferral holds the ordinary question, and the follow-up door
never holds a cold check, so it is served when it falls due, inside its window, whatever the backoff.

This replaces the rule an earlier fix round shipped ("a deferral whose backoff outlasts a check's window ends the
check", recorded as a declined cold opportunity with `stage = "deferral"`). Ending a measurement on the learner's word
recorded a declined opportunity whether or not the learner had seen the question, and held checks could still lapse;
the withdrawal, its censoring, `checks_outlasted`, `endsCheckBy`/`endedChecks` and the "ends this check" wording are
gone. `remediation.withdraw_cold_measurement` is as on origin/main.

## Below the tag

Exactly as on origin/main: every deferral is accepted (origin/main refused none: not a probe, a teach-back or a check
with a deadline) and writes its `item_deferrals` row and nothing else. Those rows drive the backoff and the third
deferral's triage, so refusing one would change what an older vault's records mean: `deferral_refusal_now` returns
nothing below the tag, the practice serve's `notRightNow` says `offered` with no refusal, and the phone's waiting room
filters nothing by it. Serving reads nothing of the deferral (only the Ignition card's own pick does), the plan is not
touched (no `item_skipped`, no displacement, no advance: Continue serves the same question), the checkpoint stays
(with any self-grade disclosure in it unsettled: nothing is written to the reveal ledger), and a late draft save is
kept. The practice screen keeps Skip beside "Not right now", and `^s` skips. One difference from origin/main at every
tag: a deferral naming a session checks that this device owns it (`session_moved` otherwise), as every
session-scoped write does; a refusal of that kind writes nothing. The desktop practice screen also offers no
"Not right now" on an open probe presentation or a teach-back at any tag (a display choice: a probe's own skip
abandons it, a teach-back is left from its own screen); the RPC accepts those below the tag, as before.

Per refusal, what origin/main did and what applies now:

| Refusal | origin/main | Below the tag | From the tag |
|---|---|---|---|
| A due cold retry or certification check taken cold now | accepted, row written | accepted, row written | refused, nothing written |
| A due "Check once" taken cold | accepted, row written | accepted, row written | refused, nothing written |
| The day's randomized check | accepted, row written | accepted, row written | refused, nothing written |
| An exam-class item (reserved, or held-out material) | accepted, row written | accepted, row written | refused, nothing written |
| A delayed check an assessment holds (TE6, mvp-0.80) | accepted, row written | accepted, row written | refused as a check, nothing written |
| A generated probe, a microprobe, an open probe presentation | accepted, row written | accepted, row written | refused, nothing written |
| A teach-back | accepted, row written | accepted, row written | refused, nothing written |

## The upgrade

`idempotent_projection`: nothing stored is derived from the deferral rows. A deferral made shortly before the upgrade
and still inside its backoff holds its item from the upgrade on, in serving and in a stored plan (reconciled as
above): the learner's own recent "not right now", at most seven days old.

## Identity pins

Nine pins move, all by the default tag a new vault's config carries (`init_config`): `A1-A4.manifest_hash.init`,
`C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`,
`C3b.start_key_offer`, `C5.init`, `C6.init`. With `LATEST_ALGORITHM_VERSION` set back to the previous tag every pin
holds (370 passed), so nothing else in them moved. Regenerated with `tests/test_identity_pins.py --write`; the
effective defaults golden shows the new `algorithms.algorithm_version` line; `tests/goldens/placement_stored_misses.json`
records the vault's tag and moves with it. Chain-position pins in 48 test files shift one place (a scripted
exact-pattern change: negative indices and slices one further, latest pins name the constant).

At the renumbering to mvp-0.81 the same nine pins moved again, only by the tag string (with the latest tag's string
set back to mvp-0.80 and TE6's renamed, all 370 hold). The effective defaults, the stored-misses golden, the diagnosis
journey golden (each recorded row's `algorithm_version`) and the CLI surface's `upgrade --to` default show the new
tag. The chain-position pins of 35 test files shift one place further for TE6's mvp-0.80 (the same scripted
exact-pattern change; one tuple by hand), and the below-the-tag cases also run at mvp-0.80.
