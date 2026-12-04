# mvp-0.80: "Not right now" lets go of the question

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
  and randomized-check eligibility. The follow-up door holds its open check too (`hold_deferred_followups`).
- **The open plan skips it** (`learnloop_sidecar/handlers/adherence.py`, `practice.defer_not_now` through
  `daily_plan.skip_deferred_in_plan`): a deferral in a session writes the plan's own `item_skipped` event, so Continue
  serves something else. The practice screen then shows "Not right now" in place of Skip (the server says so on the
  serve: `notRightNow.letsGo`).
- **A deferral never outlasts an open check's window silently** (`daily_plan.adherence.deferrals.checks_outlasted`):
  an open cold retry or certification check on the item whose window closes before the backoff ends is ended at the
  deferral with its disposition (`remediation.withdraw_cold_measurement(..., declined_by_learner=True)`: a cold retry
  records `right_censored_expired` with `stage = "deferral"`, a genuine opportunity not taken, as the expiry sweep
  records one; a certification check expires, which its rate reads as unmeasured). The control says so before it is
  pressed ("Not right now (d): ends this check"). A check with time left after the backoff is held and comes back in
  its window.

## Below the tag

Exactly as on origin/main: a deferral writes its `item_deferrals` row, serving reads nothing of it (only the Ignition
card's own pick does), the plan is not touched (no `item_skipped`, no advance: Continue serves the same question), and
no check is ended. The practice screen keeps Skip beside "Not right now", and `^s` skips.

Changes that apply at every tag, because they change no admission, decision record or measurement: the deferral
settles the put-off draft's checkpoint (a restart no longer restores the question into Practice; the screen already
dropped it locally at every tag), and the server refuses a deferral of a probe or a teach-back (main accepted one,
which held a generated probe instead of its own skip abandoning it).

## The upgrade

`idempotent_projection`: nothing stored is derived from the deferral rows. A deferral made shortly before the upgrade
and still inside its backoff holds its item from the upgrade on: the learner's own recent "not right now", at most
seven days old. Its checks are not re-examined (only a deferral made at the tag ends a check).

## Identity pins

Nine pins move, all by the default tag a new vault's config carries (`init_config`): `A1-A4.manifest_hash.init`,
`C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`,
`C3b.start_key_offer`, `C5.init`, `C6.init`. With `LATEST_ALGORITHM_VERSION` set back to the previous tag every pin
holds (370 passed), so nothing else in them moved. Regenerated with `tests/test_identity_pins.py --write`; the
effective defaults golden shows the new `algorithms.algorithm_version` line; `tests/goldens/placement_stored_misses.json`
records the vault's tag and moves with it. Chain-position pins in 48 test files shift one place (a scripted
exact-pattern change: negative indices and slices one further, latest pins name the constant).
