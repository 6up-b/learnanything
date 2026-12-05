# Reader workbench v3: the fix round (2026-12-03)

The owner's decision (Dec 3): "For workbench v3, please fix all that you listed. I like the flat look for now. For
wording, I think 'Not right now' is better." This step takes every open finding of the two v3 records: the landing
review's WB3-2 to WB3-6 and its hand-set thresholds (`docs/reviews/reader-wb3-landing.md` §6), and the visual
comparison and persona walk's WB3V-2 to WB3V-15 (`docs/reviews/reader-wb3-visual-and-persona-walk.md`). Branch
`reader/wb3-fixes`, cut from origin/main `bbecc8da7b`.

## 1. Outcomes

No fix needs an algorithm tag: none stores anything new that replay reads, and none changes how stored data is
interpreted (§3). The branch has no "needs tag" series.

| Id | Outcome | Commit | Fail-first test |
|---|---|---|---|
| WB3-2 | **Fixed.** The Ignition step names no question (`kind: plan_next`, no item, no prompt): pressing it runs the plan's own Continue/Begin, so the router picks and records the question and the exposure is the attempt's own; with no practice it resumes the last desk. The setup-only drill the step named was never what got graded; it is gone from the card (the template stays in `recognition/setup_only.py`). The phone's Ignition and waiting room no longer carry an item from it | `0ae6765aa9` | `tests/test_ignition_step_is_the_plans_own_next_step.py` (2 failed: kind `re3_setup_only`, an item named); `AdherenceWiring.test.tsx` (the CTA opened `pi_elbo_1` by id) |
| WB3-3 | **Fixed.** From mvp-0.78 (the tag that already promised deferral filtering in serving, spec §8) the routine gate withholds a deferred item (`learner_deferred`, in `ServingExclusions`, so Today's list, the plan's pool, the quick check and the objective's candidates all honour it) until its backoff ends or the learner attempts it; the follow-up door holds a deferred check (the task stays pending within its expiry). A deferral made in a session skips the question in today's open plan, as the plan's skip link does (at every tag: "Not right now" is now the screen's way past a question, WB3V-8) | `da69844ee0`, `b028411d0f`, `ad4331994e` | `tests/test_not_right_now_is_honoured_by_serving.py` (2 failed: Continue served `pi_svd_define_001` again; the deferred head stayed in the list) |
| WB3-4 | **Fixed** by wiring, not deletion: `pad.get` and the four compare-table RPCs (the refreshed cell too) return a table through `veiled_for_open_check`, which veils the cells the open administration's veil sets cover. The desk's default hold stays as a second line | `e0034e1f9a` | `tests/test_compare_table_quotes_and_provenance.py` (the quote returned during a check; the refreshed cell unveiled) |
| WB3-5 | **Fixed.** A missing or unknown `prompt_provenance` is stored as `unknown` (create, `add_row`, the RPC's default); only `learner` is emitted | `e0034e1f9a` | same file (stored as `learner` and emitted) |
| WB3-6 | **Fixed.** `practice.motivation_anchor` takes the attempt the feedback shows; the anchor appears only when that attempt is this item's newest (not a skip) and the plan has not served the item since. The `answered` flag is gone from the RPC, the desktop and the phone wrapper (its recorded contract follows) | `2d2b1ee646` | `tests/test_motivation_anchor_waits_for_a_recorded_answer.py` (4 failed) |
| Thresholds | **Fixed** for every 0.8 / 0.85 the record names (§2) | `ef4f2f6903` | `tests/test_demonstrated_needs_certification_not_a_number.py` (4 failed) |
| WB3V-13 | **Fixed in the harness; not a regression** (§4) | `45e720f8df` | the harness's own check (failed on main) |
| WB3V-2 | **Fixed.** Every WB3 class styled from the workbench's own tokens and patterns; the path rail placed at the stage's left edge, off the shell's grid; the spines' non-token fallbacks replaced | `ffe3989a27` | `apps/learnloop-tauri/src/styles/deskClassRules.test.ts` (106 names without a rule before) |
| WB3V-5 | **Fixed.** The simple Today mounts the rings, before a session the launch card whose step is the plan's Begin, and the wrap-up once the day is done; nothing below the tag | `f451ffb80d` | `TodayPlace.test.tsx` "WB3 daily adherence on the simple Today" |
| WB3V-4 | **Fixed** as the spec says: `a` passes the intent box's claim like `c`, `shift+c` and `/` (focus on the page; typing in the box still takes every key) | `ac3f71f380` | `keys/router.test.ts` (the claim test) |
| WB3V-6 | **Fixed.** The hunch box shows only while a question is typed (still not for a factual lookup), compact, and never with nothing asked | `b1e7d582ec` | `useWb3Desk.test.tsx` (the hunch test) |
| WB3V-7 | **Fixed** (§5) | `b028411d0f` | `screens/desks/wb3Words.test.ts` |
| WB3V-8 | **Fixed.** "Not right now (d)" replaces "Skip" where the deferral is offered (simple screen; a probe and a teach-back keep their skip); `^s` puts the question off too; the key bar lists `d not right now` in place of `^s skip`. `d` and `^d` stay the spec's keys (§6) | `b028411d0f` | `AdherenceWiring.test.tsx` (deferral wiring: Skip shown before) |
| WB3V-9 | **Fixed.** The closed tab reads "◇ companion · nothing asked c" (29 characters; 31 fit its 230 px) | `d965a98991` | `DeskShell.test.tsx` (the tab's label) |
| WB3V-10 | **Fixed for display.** The cause: a Markdown file's sections are stored under their headings' slugs (`ingest/extractors/normalizers.py`, `section_titles` off for the text extractor), so the case is gone before any label is made, and `sectionWords` rebuilt "Questions i still have". A one-letter `i` reads `I` again. Keeping the heading's own words is left: it changes the text extractor's output and so its cache keys, and wants a versioned extractor | `8bac270b50` | `sectionWords.test.tsx` (WB3V-10) |
| WB3V-11 | **Fixed.** With writes still queued the stack sends them first (`store.settled`) and asks `pad.proposals` after | `e82d95bac6` | `PadStackWindow.test.tsx` (asked before `applyPad`) |
| WB3V-14 | **Decided** (owner: the flat look stays). The comparison counts the seven fillet rows as decided, not as findings | `9ed83800ac` | — |
| Pad paper | **Recorded as deliberate** (owner, 2026-11-24) and counted as decided by the same mechanism. The private reference was not recaptured (§7) | `9ed83800ac` | — |
| WB3V-15 | **Fixed.** `FluidPeekCard` and `PaperWeaverBridge` wrap their Markdown in `FitMath` | `2866c753df` | `flowCardsFitMath.test.tsx` (2 failed) |

One new row, found here and left: **WB3F-1**, the phone's waiting room opens a plan block's item by id with no
scheduler candidate (the same shape as WB3-2, for items the plan already placed). Ledger row added; it belongs to
the next phone step.

## 2. The hand-set thresholds

The owner's rule is no made-up constants. Every "demonstrated" on a WB3 surface is now the canonical certification
credit (`goals.certification.DEMONSTRATED_CREDIT`, the one threshold every Demonstrated projection shares), read
through `knowledge_map_transparency.certified_facets`; an LO is demonstrated once every facet its blueprints name
is. "With help" is the canonical assisted test (`substrate.intervention_outcomes.is_assisted`, which WB3-1 moved
two readers to).

| Where | Before | Now |
|---|---|---|
| `curriculum/path_v3.py` `_lo_readiness_map` | demonstrated after one unaided answer at correctness ≥ 0.8; or with a mastery mean ≥ 0.85 and no cold pass at all; or whenever the path labelled the section "already shown" (which also covers assumed and check-pending LOs) | demonstrated = certified; any attempt or mastery evidence = in progress; the "already shown" label is shown on the blocker's section, never read as demonstrated |
| `curriculum/knowledge_map_transparency.py` `progress_summary` | an LO moved to ● after one unaided answer ≥ 0.8 | only certification moves anything to ● (facets certified in the window) |
| same, `delta_snapshot` | LO and facet "demonstrated" from any unaided answer ≥ 0.8 | certification only; an LO when all its facets are |
| same, `capability_receipts` | "demonstrated cold" for an unaided answer ≥ 0.8; "worked with help" for any unhelped answer ≥ 0.5 | an attempt is "worked with help" (assisted) or "attempted"; "demonstrated cold" is the target's certification, a receipt of its own at its time |
| `daily_plan/adherence/wrap_up.py` | "remain solid" = retrievability ≥ 0.85 (with the default weights); ● receipts for any answer ≥ 0.8 with no hint or prime (any attempt type); "sharp" = correctness ≥ 0.8 | "solid" = the scheduler's own "not due yet"; a ● receipt = an unaided answer on a facet certified at or after it; "sharp" is dropped (no canonical classification fits it) |

Left as they are, with the reason: the spec's own product rules (`deferrals.py` 1/3/7 days and the triage count 3,
spec §6.5; `ignition.py`'s 14-day and every-3-active-days evergreen cadence, spec §6.5; `pause_days.py`'s 2-day
fresh start, spec §6.4) are the specification's numbers, not hidden thresholds; `rings.py`'s
`TREND_DELTA_THRESHOLD = 0.04` and `_beta_depth`'s 1.2 shape display arrows and a smoothing weight, label nothing
"demonstrated", and have no canonical classification to replace them with: listed for the owner.

## 3. Persisted meaning: no tag

| Fix | Stores | Replay | Verdict |
|---|---|---|---|
| WB3-2 | nothing (the launch surface is a read; the serve is the plan's own, recorded as any) | — | no tag |
| WB3-3 | nothing new: the plan skip writes the existing `item_skipped` event; the gate's reason is a new code in offer traces (`learner_deferred`, added to the slot-facts vocabulary) | serving is a live selection; no replayer reads deferrals | no tag; the serving gate is behind mvp-0.78, which already promised it (spec §8) |
| WB3-4 | nothing (a read's view) | — | no tag |
| WB3-5 | new rows say `unknown` where they said `learner` | stored rows keep their meaning; emission of an existing row is unchanged | no tag |
| WB3-6 | nothing | — | no tag |
| Thresholds | nothing (display projections) | — | no tag |

Identity pins did not move (`tests/test_identity_pins.py` passes).

## 4. WB3V-13: the harness, not the rule

Probed on the pre-WB3 build (`a45c878b27`'s frontend, built outside the checkout) and on this branch, with the book's
saved place set by hand: in both, a check placed before a section is offered at once on a first visit (no saved
place), and with a saved place only after the learner reads past it in this visit. The rule did not change. What
changed is the place the step inherited: before WB3, the intent run's `p` pinned the reading's guide over the
window's top, and the saved place moved on to section 2 as a side effect (traced: `fx_ext_softmax_s2_2`); WB3's `p`
opens the path map over the desk and leaves the place in section 1 (`s1_4`), where nothing is left behind, and the
step then scrolled up from there. The step now sets the place it needs (past section 1) instead of depending on an
earlier step's side effect.

## 5. Words (WB3V-7)

| Was | Now |
|---|---|
| Syllabus / Quest (the desk's posture) | in order / problems first |
| Working / Distilled (the pads) | all notes / summary |
| Spine / Dependencies / Trace (the path) | path / what needs what / read so far |
| Side-Peek · Expand · Dock as slot | keep beside · expand · open as a window |
| Turn Into · "Turn into compare_table" | turn into another kind · "as a comparison table" (and the other kinds in words) |
| ↻ upstream changed · "Upstream changed (b1, b2)" | ↻ changed above · "A block this one draws on changed." |
| SKIM: Core Claims · Limits | Main points · Where it fails |
| parroting · fuzzy why · wall of text · already solid | I repeated it · not sure why · too much text · knew it already |
| Whole Library · Active Goal/Quest · "N cold checks pending" | everything · your goal · "N checks on your own waiting" |
| Answer cold check here | answer it here |

## 6. Keys (WB3V-8)

The spec's key table keeps `d` for "not right now" and `^d` for "I'm stuck"; the owner's word made "Not right now"
the one way past a question where it is offered, so `^s` (the old skip key) defers too and the key bar names one
control. `d` beside `^d` is the spec's; moving either key is a spec change left to the owner.

## 7. Harness, comparison and walks

**Desk harness** (`scripts/desk_harness/run.py`, every runner, a fresh build of the harness page): **243 passed,
0 failed**, against 242 passed, 1 failed on main (WB3V-13) and 239/0 before WB3. The display-math checks all pass.

**Visual comparison: not rerun.** The private reference's location is the orchestrator's to give (the reference
record, §1) and was not in this step's brief, so `visual_reference.py` did not run against it. What changed in the
comparison was checked offline instead: the new `DECIDED` rules applied to the walk record's run C findings file
(`findings__tip.json`) move RD4 from 30 rows to **19** (the §11 baseline's own 19: 7 fillet rows and 4 paper rows
decided), RD8 from 5 to **1** (4 paper rows), RD9 from 8 to **4** (4 paper rows); every other stage is unchanged
(no other rule matches). The styling of WB3's surfaces adds no measured region (the reference has none of them), so
it cannot move a row; the hunch box's fix should give RD3 back its `comp_bub_ai_who` row at the laptop size (one
row), not measured. The rerun with the reference is left for the orchestrator.

**Persona walks** (`scripts/ux_walk`, faked routes, `routes.json` `live: []` in both; walk directories deleted
afterwards). Short walks aimed at the record's findings, not the full 49 and 19 steps:

| Persona | Steps | Findings of the walk record checked | Still there | New, found here |
|---|---|---|---|---|
| Exam student (`established`) | 21 | WB3-3, WB3V-2 (posture, pad view, path rail), WB3V-5, WB3V-6, WB3V-7, WB3V-8, WB3V-9, WB3V-11 (`pad_not_found` 0, was 1) | none | 3, fixed in `98b9d8fed8`: the clip rail's buttons drew the app's light button on the dark and said "compare_table"; the band's tools ran past the window at 1380 px; the rings' trend said "cold-check fluency" |
| Beginner (`fresh`) | 9 | WB3V-4 (`a` staged the clip with the intent box shown), WB3V-7 (skim: "Main points", "Where it fails"), WB3V-9, WB3V-11 (`pad_not_found` 0) | none of WB3's; the simple shell's own "Nothing planned for today." above "Keep going ↵" (not WB3, as recorded) | 1, fixed in `89a8c3c8a7`: an empty first evening showed "Session Wrap-Up · Clean pause point" before anything was done |

Walked: the student's Today shows the rings and the launch card with no stem; "Start 60s Ignition" opened the
plan's first question ("Find the eigenvalues of [[2, 0], [0, 3]]") with "Not right now (d)" and no Skip; "Not right
now" went back to Today, and Continue served a different question ("Write the characteristic equation of a 2×2
matrix A.", where main served the same one again); the band's toggle reads "in order | problems first" with the
pressed one outlined; the pads read "all notes | summary"; the companion opened over a selection with no hunch box
until a question was typed; `p` then "keep beside" put the path at the stage's left edge under the band, clear of
the footer.

## 8. Checks

- Desktop: `npm run typecheck` clean; vitest, the whole suite once at the end, `--maxWorkers=4`: **449 files, 4,679
  tests passed**; `npm run frontend:build` clean. The deny-list scans (`copy/denyList.test.tsx` and the learner-text
  scans) ran in that suite.
- Phone (touched: the Ignition DTO, the waiting room, the anchor wrapper, its recorded contract): `npm run
  typecheck` clean; vitest **45 files, 472 tests passed**; `npm run build` clean. The contract JSON was rewritten
  with `LEARNLOOP_UPDATE_PHONE_CONTRACT=1` for `practice.motivation_anchor` only.
- Python, targeted: `scripts/affected_tests.py --base bbecc8da7b` selected 1,481 files (the scheduler and serving
  exclusions reach most of the suite); with identity pins, structure ratchets, retired config identities,
  architecture, test layout, effective defaults, the CLI snapshot, the attempt-facts census and the protection
  matrix, 1,485 files ran in 15 chunks of 100 at `-n 4 -m "not arc_close"` behind the suite lock: **23,809 passed,
  94 skipped, 7 xfailed, 3 failed** (the structure ratchet: `rank_due` over 200 lines, `engine.py` and
  `scheduler.py` longer; the census: `_is_cold_pass` gone, two new `is_assisted` readers). Fixed in `ad4331994e`
  without raising a golden (the hold moved into `serving_exclusions`, the plan skip through the plan's own skip);
  the three, the serving and plan tests, the scheduler tests and the phone contract rerun after it: 496 + 229
  passed.
- `ruff check` clean; `lint-imports --no-cache` 55 kept; `check_gate_partition.py` 35,975 = 35,909 + 66.
- Vault references regenerated (`15e65a2579`), a second run changing nothing; the four validators pass (desktop:
  468/468 TypeScript files, ACTIVE=474, hand counts unchanged: no new non-test module).
- Identity pins: none moved. Goldens moved: none (`tests/goldens/structure.toml` untouched). Fixture rewritten:
  `apps/learnloop-mobile/contract/practice.motivation_anchor.json`; census rows in
  `tests/fixtures/attempt_facts_census.toml`.

## 9. Not verified, and left

- The visual comparison against the private reference (§7): not run; the recount from run C's findings file stands
  in for the decided rows only.
- The full persona walks: two short walks aimed at the findings, not the record's full 49 and 19 steps; the own-notes
  and returner personas were not walked again.
- The full suite and the durability lane (the landing gate's); the arc-close gate.
- The packaged app (WebKitGTK); every run here is Chromium.
- WB3's surfaces that need model output or a microphone (the compare table filled, spoken blocks, FormulaDAG, fluid
  peeks) are styled but were not seen on screen: faked routes produce none of them.
- Left for the owner or a later step: the spec's numbers and the two display constants of §2; the `d` / `^d` keys
  (§6); keeping a Markdown heading's own words (WB3V-10, an extractor version); WB3F-1 (the phone's waiting room
  opens a placed item by id); the landing record's items 7 (the tag gates less than the spec says) and 8 (the
  sandbox is not one). Also noted, not changed: `ignition.py`'s evergreen revisit reads `carried_questions` with
  SQL from inside `daily_plan`, which the import contract "carried questions are the Teacher's context only" cannot
  see; it only shows a card, but the contract's intent says the plan never reads them.
- Source and test edits were mostly made with exact-pattern Python replacements (each asserting its match count)
  rather than the Edit tool; the diff is the record of what changed.

## 10. Review fix round (2026-12-03 to 12-04)

The adversarial review of this round (verdict: land after fixes; 6 blockers, 4 majors, 1 minor) refuted §1's and
§3's "no tag" claim. Each finding was read in the code first; none was wrong. Ledger rows WB3R-1 to WB3R-11 (and
WB3F-1, closed). Fail-first evidence: each new or changed test was run against this branch's tip before the round
(`716289ab35`, its `src` and `tests` extracted outside the worktree and run with the worktree's environment; for the
frontend, the tip's version of the changed source files put in place for one vitest run and restored), and failed
there on the behaviour (a refused keyword at the tip was replaced by a run without it where the tip had no such
parameter, so the failure shows the tip's behaviour, not a signature).

| # | Finding | Outcome | Commit | Fail-first |
|---|---|---|---|---|
| 1 | Serving semantics changed under existing tags | **Fixed.** The successor `NOT_RIGHT_NOW_ALGORITHM_VERSION` (its record is the `algorithm-*.md` for that tag, the one doc that writes the tag): serving's hold (`serving_exclusions._learner_deferred`, the routine gate and the follow-up door) and the plan's skip on a deferral read it; below it (mvp-0.77, mvp-0.78, mvp-0.79 tested) a deferral writes its row and nothing else, as on origin/main: no `item_skipped`, Continue serves the same question, Today's list keeps it, and the practice screen keeps Skip beside "Not right now" (`^s` skips) | `64271ea725`, `71ba1a4288` | `test_not_right_now_is_honoured_by_serving.py`: 3 failed below the tag (the plan skipped) |
| 2 | A veiled table overwrote its source | **Fixed.** A "you" cell is its own pad op (`set_table_cell`), patched onto the stored table (only a learner column); an `edit_block`/`transform_block` payload carrying a veil is refused; the desks read every pad holding a table again when protection changes (a check opens, veils more, lifts) | `f15bf65f1f` | `test_compare_table_quotes_and_provenance.py` (3 failed: the op unknown, the veiled write-back accepted); `PadStackWindow.test.tsx`, `pads/model.test.ts` (3 failed), `checks/deskChecks.test.tsx` (1 failed: no read after the check) |
| 3 | Export bypassed the veil | **Fixed.** `pad.export_markdown` (Markdown and Org) reads a table through `veiled_for_open_check` | `f15bf65f1f` | same file (export, both formats: the veiled summary exported) |
| 4 | The anchor proved "answered sometime" | **Fixed.** `answered_this_serving` binds to the attempt's own serving identities (plan presentation, queue offer, probe presentation, inline administration, retry key); any other serving of the item at or after the answer (a tie counts) withholds it, as does an open protected administration (inline check, probe presentation selected or served), a direct open drafting the item under another key, or a newer attempt by insertion order | `355c256352` | `test_motivation_anchor_waits_for_a_recorded_answer.py` (7 failed) |
| 5 | Phone waiting room (WB3F-1) | **Fixed.** `adherence.launch_surface` carries `waitingRoom`: today's open planned questions of a micro-drill kind (by practice mode; no default kind), at most 90 s, not put off, named by id, title, kind and estimate, never the stem. The phone lists those and opens one through `plan_learner_pick` (recorded, a randomized check served cold as any plan serve); the phone's contract file for the pick is new | `a7455c759c` | `test_waiting_room_offers_planned_drills_without_stems.py` (3 failed); `Today.plan.test.tsx` (1 failed: the stem shown, no pick) |
| 6 | Deferred question restored after restart | **Fixed** at every tag (it changes no admission, record or measurement; the screen already dropped the draft locally at every tag): the deferral clears this item's checkpoint under its retry key, the session owner checked, in the deferral's one transaction with the plan's skip and the checks it ends | `71ba1a4288` | `test_not_right_now_settles_its_question.py` (checkpoint kept) |
| 7 | "Canonical certification" predicate | **Fixed.** `demonstrated_learning_objects` is `goal_certification.lo_certification` over the ledger (capabilities, one alternative per `any_of`, contract modalities); the path's blockers and the map read it; a facet is demonstrated in the map's delta when a demonstrated LO names it | `70d5276594` | `test_demonstrated_needs_certification_not_a_number.py` (derive cleared on recall; the alternative did not clear) |
| 8 | Deferred follow-ups expiring | **Fixed** (disposition below) | `71ba1a4288` | `test_not_right_now_settles_its_question.py` (2 failed) |
| 9 | Probes accepting deferral | **Fixed.** One predicate, `deferrals.deferral_refusal` (a teach-back, a generated probe, a microprobe, an item with a probe presentation selected or served): the RPC refuses with it (`not_deferrable`, at every tag: a refusal changes no admission), `get_practice_item` carries it as `notRightNow`, and the practice screen's every control (the button, `d`, `^s`) and `deferNotNow` read one `canDefer` | `71ba1a4288` | `test_not_right_now_settles_its_question.py` (2 failed); `AdherenceWiring.test.tsx` (5 failed) |
| 10 | Wrap-up receipts | **Fixed.** A ● is a certification crossing inside the window (the session's start to end), from the grading ledger replayed as it stood (`reader.recap.demonstrated_since`, injected by the sidecar as `certified_since`); it names the attempt only when the certifying attempt is the window's, and is the learning object's own receipt otherwise. The map's strip, delta and receipts date certification the same way (never a ledger cell's `updated_at`) | `70d5276594` | `test_demonstrated_needs_certification_not_a_number.py` (4 failed); `test_wrap_up_receipts_follow_certification_crossings.py` (end to end through the real replay: the session's unproven answer labelled at the tip) |
| 11 | CSS test overclaimed | **Fixed.** Conditional literals read (a compared value or a glued fragment is not a class); a class counts as a rule's subject or its parent marker (never inside `:not`/`:has`, never a rule without declarations); two WB3 classes it now saw had no rule (the table's column headers, styled); the pre-v3 exemptions are 20 (five conditional ones were never seen), each with its files and its use, a claimed hook checked | `3c00f9b0e5` | `deskClassRules.test.ts` with the tip's stylesheet (the two header classes) |
| 12 | Weak tests | **Strengthened.** Below the tag the plan's events and Continue are checked, not only the queue (item 1); the anchor tests cover queue, inline, probe, direct and same-second servings (item 4); Ignition's test counts every table's rows around reading the card (nothing written) and pressing it (one presentation) | `71ba1a4288`, `355c256352`, `569ea80c63` | — |

**Item 8's disposition (withdrawn in §11: a check with a deadline is not deferrable): a deferral past a check's window ends the check, recorded, never moved.** The existing
accounting for a skipped randomized check resolves it as skipped and counts it in noncompletion; the playbook's
2026-10-17 rule ends a cold measurement that can no longer be taken with a typed disposition rather than re-timing
it. So at the tag a deferral whose backoff would outlast an open cold retry's or certification check's window ends
that check at once through `remediation.withdraw_cold_measurement(..., declined_by_learner=True)`: a cold retry
records `right_censored_expired` (a genuine opportunity not taken, the outcome the expiry sweep writes, now with
`stage = "deferral"` and the reason) and its final receipt, and releases its reservation; a certification check
expires, which its rate reads as unmeasured. Both are counted where expiries already are. The learner is told before
pressing: the control reads "Not right now (d): ends this check" when it would end one (`notRightNow.endsCheckBy`),
and the reply lists `endedChecks`. A check with time left after the backoff is held and comes back inside its
window. "Stays pending" is gone: `hold_deferred_followups` says the task keeps the status the due read gave it.

**The tag.** `NOT_RIGHT_NOW_ALGORITHM_VERSION`, the next free on this checkout; written in docs only in its own
algorithm record (another unlanded branch may claim the same number: renumbering is the constant, that record's
name and the goldens). Upgrade row `idempotent_projection` (a deferral still in its backoff at the upgrade holds
its item from then on). No migration, no kill switch.

**Pins moved.** Nine identity pins, each only by the default tag a new vault's config carries: `A1-A4.manifest_hash.init`,
`C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`,
`C3b.start_key_offer`, `C5.init`, `C6.init` (with `LATEST_ALGORITHM_VERSION` set back one tag, all 370 hold);
regenerated with `--write`. Goldens: `effective_defaults.toml` (the tag line), `placement_stored_misses.json` (the
vault's tag in its report). The chain-position pins of 48 test files shift one place.

**Edits made by script** (exact-pattern replacements, each asserting its match count, then the diff read): the
chain-position shift over 48 test files; the fake vault's recipe ids and modalities; several test and frontend
rewrites in this round (`deskClassRules.test.ts` among them). Source edits were otherwise made with the editor.

**Desk harness** (`scripts/desk_harness/run.py`, every runner, a fresh build of the harness page): **243 passed,
0 failed**, as before this round.

**Visual comparison: not run.** What is missing is the one input the harness's documented command needs:
`visual_reference.py --ref <the private reference directory>`. The reference is untracked by design (built from the
owner's vaults, it shows book text; `reader-visual-reference.md` §1: "Ask the orchestrator for its location"), and
neither the tracked records nor this round's brief name its path; the filesystem was not searched for it. No count
is derived here. What this round changes on screen that the comparison measures: the comparison table's column
headers (two rules), the practice screen's controls (Skip beside "Not right now" below the tag, the "ends this check"
wording) and the phone's waiting room (no stem); the reference has no region for any of them.

**Persona walks** (`scripts/ux_walk`, faked routes, `routes.json` `live: []` in both; walk directories deleted
afterwards):

| Persona | Steps | Checked | Found |
|---|---|---|---|
| Exam student (`established`, at the new tag) | 9 | "Start 60s Ignition" served the plan's question with "Not right now (d)" and no Skip; a draft typed, then "Not right now": back on Today the plan no longer lists that question; the vault holds the deferral and one `item_skipped`, and no session checkpoint (item 6); Begin served another question; Today's full list leaves the deferred question out (items 1, 6, 9) | nothing new |
| Beginner (`fresh`) | 8 | the empty first evening shows the rings and no launch card or wrap-up; after the AI OK the walk's fake model found no topics, so no question was reached (as in the earlier walk) | nothing new |

**Checks of the review fix round.**

- Desktop: `npm run typecheck` clean; the whole vitest suite once at the end, `--maxWorkers=4`: **449 files, 4,688
  tests passed** (the deny-list and learner-text scans among them); `npm run frontend:build` clean.
- Phone: `npm run typecheck` clean; vitest **45 files, 473 tests passed**; `npm run build` clean. Contract file added:
  `apps/learnloop-mobile/contract/plan_learner_pick.json` (rewritten with `LEARNLOOP_UPDATE_PHONE_CONTRACT=1`).
- Python, targeted: every touched test file and the upgrade, identity-pin, effective-defaults, golden, structure,
  attempt-facts census, protection matrix, architecture, test-layout, CLI snapshot, scheduler, serving, plan,
  adherence, pads, companion and phone-contract tests (94 files): 2,572 passed, 3 failed, all fixed in `dddf290fde`
  (the census row for the wrap-up's `is_assisted`, gone with the receipts' new source; the CLI snapshot's
  `upgrade --to` default, the tag; `modules_in_an_import_cycle` 225 against 221: the veil test and two sidecar
  helpers moved into modules of their own, back to 221, the golden untouched). `scripts/affected_tests.py --base
  origin/main` selected 1,516 files, run in 16 chunks of 100 at `-n 4 -m "not arc_close"` behind the suite lock:
  **32,470 passed, 108 skipped, 7 xfailed, 39 failed**, all three causes fixed and rerun (the diagnosis journey
  golden's recorded tag, `fe0ca2bc07`; `test_ih2_one_open_offer.py` calling the renamed skip; the module catalog,
  regenerated in `c28bba4f2e`): 59 + 438 passed.
- `ruff check` clean; `lint-imports --no-cache` 55 kept; `check_gate_partition.py` 36,058 = 35,992 + 66.
- Vault references regenerated after the last source commit (`c28bba4f2e`), a second run changing nothing; the four
  validators pass (desktop: 468/468, ACTIVE=474, hand counts unchanged: no TypeScript module added).

**Not verified, and left.** The full suite, the durability lane and the arc-close gate (the landing gate's); a
shadow rebuild of an owner vault (playbook step 7; the upgrade derives nothing, `idempotent_projection`); the
visual comparison (its input is missing, above); a phone walk of the waiting room (its journey test runs the real
phone app against the fake host); the packaged app. The harness ran with the real `HOME` (Playwright's browsers
live there); it reads no LearnLoop config. Left for the owner: whether a deferral should hold a follow-up check at
all (this round keeps the spec's hold, with the window rule above); the 18 pre-v3 class names that style nothing and
nothing reads (listed, frozen, to be removed when their files are next touched).

## 11. Second review fix round (2026-12-04)

The scoped verification of §10 (verdict: land after fixes; N1–N3 blockers, N4–N8 majors, N9 minor, and two extras:
`answered_this_serving`'s row order and the pad cache's lost refresh). Each finding was read in the code first; none
was wrong. Ledger rows WB3S-1 to WB3S-9, WB3S-X1 to WB3S-X3 (X3 found while fixing X2); WB3R-8 is marked superseded.
Fail-first as in §10: the tip before this round (`0b9297cdce`), its `src`, `tests`, `fixtures` and `migrations`
extracted outside the worktree, run with the worktree's environment and the new tests copied in; for the frontend,
the tip's six changed source files put in place for one vitest run and restored. Where the tip has no such keyword
(`expected_body_md`) the test was also run without it, so the failure shows the tip's behaviour.

**The rule withdrawn.** §10 item 8's disposition ("a deferral whose backoff outlasts a check's window ends the
check") produced N3, N5 and part of N1. It is replaced by: **a question that is a measurement with a deadline is
not deferrable** (`docs/reviews/algorithm-*.md` for `NOT_RIGHT_NOW_ALGORITHM_VERSION`, "A check with a deadline is
never put off"). Removed with it: `remediation.withdraw_cold_measurement`'s `declined_by_learner` (the file is
origin/main's again), the `stage = "deferral"` censoring, `deferrals.checks_outlasted` and `next_backoff_until`,
`notRightNow.endsCheckBy`, the reply's `ended_checks`, and "Not right now (d): ends this check". The follow-up door
now never holds a cold check behind a deferral (`hold_deferred_followups`): a check falling due in the backoff is
served when it falls due.

| # | Finding | Outcome | Commit | Fail-first |
|---|---|---|---|---|
| N1 | Checkpoint clearing not measurement-neutral below the tag | **Fixed.** Below the tag a deferral writes its `item_deferrals` row and nothing else (no checkpoint change, no `settle_self_grade_disclosure`): `adherence.py` `practice_defer_not_now`, `draft_cleared` only when `lets_go`. At the tag the clearing is `sessions.clear_checkpoint`, the skip RPC's: it writes a reveal only when the checkpoint holds a disclosure for that item and retry key, settled exactly as skip settles it. Tag-gated because settling a disclosure primes later attempts, a measurement effect an older vault's records do not promise | `e058abdbd9` | `test_not_right_now_settles_its_question.py`: below the tag (mvp-0.77, mvp-0.79) the checkpoint was cleared (2 failed) |
| N2 | Same-cell lost update | **Fixed.** `SetTableCell.expected_body_md` (`pads/blocks.py`): a write whose cell has changed since (and not to these words) keeps the newer words and puts these in a text block right after the table marked with the cell they were meant for (`keep_both`, which the desk store stamps on every cell write as it does on edits), or is a conflict without `keep_both`; other cells merge. The client model, the fixture server and the store's kept-both count follow | `db9030a01d` | `test_compare_table_quotes_and_provenance.py` (2; without the keyword at the tip: B's words overwrote A's), `pads/model.test.ts` (2), `PadStackWindow.test.tsx` (the cell's prior text sent) |
| N3 | Wrong cold-opportunity evidence | **Fixed** by the withdrawal: no deferral ends or records a check. The refusal is decided inside the deferral's transaction (`deferral_view.deferral_refusal_now`): a cold check counts when due (`not_before` passed, window open) and the one eligibility decision administers it cold now (an item whose answer was shown is practice, and may be put off) | `e058abdbd9` | `test_not_right_now_refuses_a_deadline_check.py` (cold retry and certification check: the deferral was accepted) |
| N4 | Upgrade does not hold an already planned item | **Fixed.** `daily_plan.put_off` read in `engine._reconcile_changes`: at the tag an open planned item put off and still in its backoff is displaced (`item_displaced`, reason `learner_deferred`) before it is served, whether planned or served before the deferral, deferred below the tag, or deferred from the phone with no session; earlier plan events are untouched; a learner pick made after the deferral is kept; a cold check is never displaced this way. It returns in a later plan when its backoff ends | `e058abdbd9` | `test_not_right_now_is_honoured_by_serving.py` (upgrade during the backoff; sessionless deferral: both served the item) |
| N5 | Phone silently ends checks | **Fixed** by the withdrawal: nothing ends a check. The waiting room lists no item the deferral would refuse (`adherence.launch_surface` filters by the same predicate), and a refusal arriving after the room was read is shown as its sentence, the item dropped | `e058abdbd9`, `e8accc23c6` | waiting-room test (the check was listed); `Today.plan.test.tsx` (the refusal shown as an error) |
| N6 | Anchor hidden forever by an ended session's checkpoint | **Fixed.** `_drafting_elsewhere` reads checkpoints of open sessions only (an ended session's is ignored; a checkpoint with no session row is still read) | `1d1945f9b6` | `test_motivation_anchor_waits_for_a_recorded_answer.py` (withheld) |
| N7 | Deferred draft can return after restart | **Fixed.** The practice screen sets a deferral freeze (kept through the triage prompt; lifted on a refusal or another item), waits for its queued saves, then defers; the server refuses a save whose retry key was first saved in the session at or before a deferral of the item there (`save_practice_draft` → `{"ok": false, "status": "put_off"}`, from the tag) | `e058abdbd9`, `e8accc23c6` | `AdherenceWiring.test.tsx` (the deferral went before the save landed); `test_not_right_now_settles_its_question.py` (the late save recreated the checkpoint) |
| N8 | Whole-ledger replay per moment | **Fixed.** `reader.recap.CertificationCrossings`: one replay per stretch between late writes (a grading row written or superseded after its attempt was applied), not per moment; the sidecar keeps one per vault and database commit version (`PRAGMA data_version` of a read-only watcher, its `total_changes`, the file's identity: the rule `canonical_projection_rollout` uses; no migration, so no stored counter), shared by the map's three reads and the wrap-up. Same answers as a replay at every moment (tested over six cutoffs on a ledger with two regrades) | `6810b5f166` | `test_certification_crossings_replay_once_per_ledger_state.py` (replays per moment; nothing shared) |
| N9 | Weak "held and comes back" test | **Replaced.** The put-off question is not served by Continue or Today's list during the backoff and is in the list after it; a check falling due during the backoff is served when due; a check with a deadline is refused on the practice serve (no control, the sentence), by the RPC with and without a session (every table's row count unchanged), by `d` and `^s`, and in the phone's room | `e058abdbd9`, `e8accc23c6` | as N3, N5 |
| X1 | `answered_this_serving` by `rowid` | **Fixed.** "A newer attempt" is any attempt after the answer in the vault's attempt order (`attempt_order_for(vault.config).before_sql`) | `1d1945f9b6` | anchor test (an earlier answer written later counted as newer) |
| X2 | Pad cache's stale veil | **Fixed.** A whole-payload pad write (fold, turn into, "Mark still valid") goes through `writeWhole`: a refusal for a veiled copy (the client model now refuses one, as the server does) re-reads the pad and builds the write once more from it | `db9030a01d` | `PadStackWindow.test.tsx` (the veiled copy was written back) |
| X3 | "Mark still valid" on a table refused client-side | **Fixed.** The client's editable kinds lack `compare_table` (the server's include it); a table's own marks (an edit with no words) are written as the server takes them | `db9030a01d` | as X2 |

**The tests pin the day's randomized check off.** The deferral tests' vaults (and the waiting room's) drew the
day's RO5 check as the first planned question; it is now refused, so those vaults use `NO_CHECKS` (`check_rate =
"off"`), as tests whose subject is not the draw do.

**N8 measured.** A synthetic vault (`tests/goal_certification_any_of_helpers.build_vault`: one LO, one component;
2,500 self-graded answers ten minutes apart, every twentieth pass made certain, then eight regrades), the map's three
reads and the wrap-up's (receipts since ever, the strip's 7 days, the delta's 30 days, a wrap-up window), asked twice
as two map loads would, through `certified_since`; replays counted at `facet_evidence_timelines`. Run with the tip's
`src` and with this round's, on the same database, each while the affected-test chunks ran beside it:

| Ledger | Tip (`0b9297cdce`) | This round |
|---|---|---|
| 2,500 answers, 8 regrades | 538.2 s, 10,048 replays (each of the four reads 130–138 s when it reaches the whole history; the second load as slow as the first) | 2.32 s, 9 replays (one per stretch between late writes, all in the first read; every later read 0.00 s, 0 replays) |
| 240 answers, 3 regrades | 14.0 s, 1,474 replays | 0.12 s, 4 replays |

Both give the same crossings for every read (1, 0, 1, 0 and 1, 1, 1, 0).

**Pins and goldens.** None moved: the nine tag pins of §10 stand (`tests/test_identity_pins.py` passes unchanged), the
effective-defaults golden and every other golden are unchanged, and no structure ratchet rose (the plan's new read
is `daily_plan/put_off.py`, so `engine.py` keeps its line count).

**Assertions changed.** `CompareTableBlock.test.tsx`: `onEditYouCell` is called with the cell's prior text as a fourth
argument (the contract N2 needs). The §10 tests of the withdrawn rule ("a check whose window closes first is ended
and the control says so", "a check with time left … is held and comes back") are replaced by the refusal tests above.

**Checks of the second review fix round** (on the final source unless said).

- Fail-first, Python, at the tip with the new tests copied in: 18 failed, 44 passed across the seven touched files;
  keyword-free variants (no `expected_body_md`; a vault whose first planned question is the day's randomized check):
  3 failed (B's words overwrote A's; the randomized check was put off). Frontend, the tip's six source files in
  place: desktop 7 failed of 67, phone 1 failed of 69. Logs kept in the round's scratch area.
- Desktop: `npm run typecheck` clean; the whole vitest suite, `--maxWorkers=4`: **449 files, 4,693 tests passed**
  (the deny-list and learner-text scans among them); `npm run frontend:build` clean; the harness page built.
- Phone: `npm run typecheck` clean; vitest **45 files, 474 tests passed**; `npm run build` clean. No phone contract
  changed (`practice.defer_not_now`'s reads are unchanged; a refusal is an error).
- Python, targeted (106 files: every touched test file, deferral, adherence, plan, scheduler, serving, remediation,
  pads, companion, recap and crossings, phone contract, upgrade, identity pins, defaults, goldens, structure,
  attempt-facts census, protection matrix and sets, architecture, test layout, CLI snapshot): 2,885 passed,
  12 skipped, 1 xfailed, 1 failed (the structure ratchet: `engine.py` +30 lines; the plan's read moved into
  `daily_plan/put_off.py`, the count back to the golden, nothing raised). `scripts/affected_tests.py --base
  origin/main`: 1,518 files in 16 chunks of 100 at `-n 4 -m "not arc_close"` behind the suite lock: **32,534 passed,
  108 skipped, 7 xfailed, 1 failed** (the module catalog had no note for `daily_plan/put_off.py`; regenerated in
  `97cf911690`); then the catalog, structure, identity-pin, effective-defaults, architecture, test-layout, CLI
  snapshot, retired-config and upgrade tests again: 1,295 passed.
- `ruff check` clean; `lint-imports --no-cache` 55 kept; `check_gate_partition.py` 36,084 = 36,018 + 66.
- Vault references regenerated after the last source commit (`97cf911690`), a second run changing nothing; the
  four validators pass (desktop 468/468).
- Desk harness (`scripts/desk_harness/run.py`, every runner, the harness page rebuilt): **243 passed, 0 failed**.

**Not verified, and left.** The full suite, the durability lane and the arc-close gate (the landing gate's); the
visual comparison against the private mockup reference (not part of this round; its location was not given, and no
count is derived); persona walks (not rerun this round); a shadow rebuild of an owner vault (the upgrade derives
nothing); the packaged app; a live two-window or two-device run of the table cell (the keep-both is tested through
the store, the fixture server and the real sidecar op, not in two real windows). The N8 cache is in-process: the
first map read after any commit replays again (once per stretch between late writes). `deadline_check` reads
`held_out_items` and the day's plan on every session serve of a practice item; not timed on a large vault. The
harness ran with the real `HOME` (Playwright's browsers live there); it reads no LearnLoop config.

## 12. Third review fix round (2026-12-04)

The second scoped verification of the fix rounds (verdict: land after fixes; R1–R4 blockers, R5–R6 majors, R7
minor; `deadline_check` lacking the draft's identity noted beside R7). Each finding was read in the code first; none
was wrong. Three reviews in a row had found new defects in machinery the round before added, so this round removes
two pieces instead of fixing them again, and makes narrow fixes for the rest. Ledger rows WB3T-1 to WB3T-7 and
WB3T-X1 (found, not fixed here); WB3S-2, WB3S-4, WB3S-7 and WB3R-9 are marked superseded or narrowed. Fail-first as
in §11: for each change, the tip before it (`a8b4dae254` for the cells, then each commit's parent) put back in place
for the source files it touched, one run of the new or changed tests, the files restored; where the tip lacks a
keyword the test needs (`frozen_self_grade`), a copy of the test without it was run and deleted.

**Removed: keep-both on a same-cell conflict (R2, R3).** Gone: `pads/blocks.py` `_keep_cell_beside` and
`SetTableCell.keep_both` (the file −32/+8 lines), the client model's `keepCellBeside` (`pads/model.ts` −22/+3), the
store stamping `keepBoth` on a cell write and its `keptBothCount` (back to origin/main's `redirects.size`, −8/+3), the
fixture server's cell branch (back to origin/main's), and `keepBoth` on the `set_table_cell` DTO. The editor that
replaces them adds `CompareTableBlock.tsx` +68/−13 and `PadStackWindow.writeCell` +25/−8. Now `set_table_cell` carries the cell's words as they read
when the learner began typing (`expectedBodyMd`); when the stored cell differs (and is not already these words), the
server stores nothing and answers a conflict whose `current.body_md` is the cell's words now. The cell editor
(`CompareTableBlock`) keeps a base captured on focus, never moved by a read arriving while typing; on a refused save
it keeps the learner's words in the editor and shows the other window's beside them with one sentence ("This cell
changed in another window. Yours is kept here until you save again."); a save after that names the shown words as its
base. One save at a time (a second blur while one is on its way sends nothing). The outcome comes from the pad as the
store holds it once the server has answered (`PadStackWindow.writeCell`: `store.settled()`, then the stored cell read);
the client's own model refuses a write whose base its copy already contradicts, before sending. Different cells still
merge. With no block beside the table there is no ancestry, quote or veil question (R3).

**Removed: the draft-save backstop (R4).** No stored state names the retry key a deferral settled: the checkpoint is
deleted, a submission intent is immutable and carries no status, and a deferral row carries no key. An identity-exact
refusal would need a migration, so the option taken is the second: the refusal is removed entirely (`practice.py`
`_put_off_draft` and its call, −25 lines). The practice screen's freeze (no autosave once "Not right now" is pressed,
through the triage prompt) and drain (queued saves land before the deferral) remain and are what keep the deferring
window's own late save from bringing the question back; a save from another window, or arriving later from anywhere,
is kept as any draft is. No client handled `put_off`, so no client code changes; `save_practice_draft` now refuses
only as before the round (`session_moved` and the like, errors both clients already surface).

| # | Finding | Outcome | Commit | Fail-first |
|---|---|---|---|---|
| R1 | Below the tag a due check's deferral wrote no `item_deferrals` row | **Fixed.** `deferral_refusal_now` returns nothing below `NOT_RIGHT_NOW_ALGORITHM_VERSION`: every refusal is tag-gated. origin/main refused no deferral at all (`practice_defer_not_now` was `defer_item` alone), so the probe and teach-back refusals are tag-gated too (per refusal: `algorithm-*.md` for the tag, "Below the tag"). Below the tag the practice serve offers the control on each, and the waiting room filters nothing by it | `34f43c6935` | `test_not_right_now_refuses_a_deadline_check.py` below-tag test, mvp-0.77 and mvp-0.79: both failed (the due check refused) |
| R2 | A kept cell draft sent a later render's words as its base | **Fixed** by the removal above | `59c2826af4` | `PadStackWindow.test.tsx` (2 of 2 failed at the tip: the sentence never shown, B's words beside the table), `pads/model.test.ts` (1 failed: no words in the conflict), `test_compare_table_quotes_and_provenance.py` (1 failed: no words in the conflict) |
| R3 | The conflict block lost the table's source context | **Fixed** by the removal: no block is made beside the table | `59c2826af4` | as R2 (the "no block beside" assertions) |
| R4 | The time-based save refusal refused legitimate drafts | **Fixed** by the removal above | `87cf1264db` | `test_not_right_now_settles_its_question.py` (2 failed: B's newer key refused after A's deferral; a new key's second save in the same second refused) |
| R5 | Queue preparation before the refusal | **Fixed.** `practice_defer_not_now` reads the refusal first (`deferral_refusal_now`, reads only), before `plan_env_for_write` (whose `_require` runs `refresh_for_plan` and `prepare_queue_build`), and decides it again inside the transaction | `34f43c6935` | `test_a_refused_deferral_prepares_no_queue_settles_nothing_and_starts_no_job` (failed: `queue_state` updated in place and a "Check once" satisfied in `commitment_events`) |
| R6 | A check due later exempted a put-off planned item | **Fixed.** `put_off.deferrals` leaves out only an item that is a cold check due now (`serve_eligibility.cold_check_due_now`, the read `deadline_check` now makes); `put_off.reason` lost its `cold_items` argument | `bb1f1fdb44` | `test_not_right_now_is_honoured_by_serving.py` (failed: Continue served the put-off question) |
| R7 | Weak tests | **Strengthened.** The protected-check keyboard test asserts `^s` runs Skip (the RPC with the item) and goes back; "nothing written" compares every stored value (`tests/not_right_now_helpers.stored_rows`: the refusal tests, the below-tag test, Ignition's card read); the reopened draft saves twice in the deferral's second and a restart shows the latest words | `261ac3799f`, `34f43c6935` | `AdherenceWiring.test.tsx` with `^s → skip()` removed: 3 failed (this test among them) |
| R7 note | `deadline_check` without the draft's identity | **Fixed.** `deadline_check` takes `submission_id` and `learner_answer_md`; the RPC and the practice serve pass the frozen self-grade read from the session checkpoint (`deferral_view.frozen_self_grade`, the handler reading the checkpoint: the session handlers import this module). Tested as an equivalence with submit's decision (`submit_eligibility_inputs` + `decide(SUBMIT)`) for the frozen trace and a changed one, and through the RPC | `34f43c6935`, `bb1f1fdb44` | a copy of the test without the new import: the deferral was accepted at the tip ("DID NOT RAISE") |

**Found, not fixed (WB3T-X1).** A session serve (`get_practice_item`) of an item after its frozen self-grade's own key
display re-times a due cold check past the display's coverage (in the test vault, past the check's window): the
serve's cold-check hold reads the display without the draft's exemption, while submit takes the frozen answer cold.
The serve path is origin/main's and outside this round; the ledger row asks the orchestrator to schedule it before
the arc closes. The equivalence test serves the item before the draft, as the screen does.

**Judgment calls.** (1) The idempotence exemption is kept on both sides: a stale base whose stored words already equal
the write's is accepted (a retried save, or both windows typing the same words), so a resend never turns into a
conflict. (2) A server-refused cell write also reaches the desk's general notice ("the desk changed elsewhere · 1
change couldn't be saved") beside the editor's own sentence: left, rather than adding a filter for one op kind. (3) A
deferral naming a session checks the device owns it at every tag (origin/main did not check); a refusal of that kind
writes nothing. (4) The desktop practice screen still offers no "Not right now" on an open probe presentation or a
teach-back at any tag (a display choice; the RPC accepts them below the tag). (5) A save outcome is read from the
store after `settled()`: if the pad cannot be read again after a conflict (the read itself fails), the store keeps its
optimistic copy and the editor would take the save as stored; the next read shows the other window's words.

**Edits made by script** (exact-pattern replacements, each asserting its match count, then the diff read): most of
this round's source and test edits (the Edit tool was used for the rest).

**Pins, goldens, ratchets.** No identity pin moved (`tests/test_identity_pins.py` unchanged, the nine tag pins of §10
stand); no golden changed; no ratchet rose (`modules_in_an_import_cycle` rose to 222 when `deferral_view` read the
checkpoint through the session handlers; the handlers now read it and pass it in, back to 221). No new tag, no
migration.

**Checks of the third review fix round** (on the final source).

- Desktop: `npm run typecheck` clean; the whole vitest suite, `--maxWorkers=4`: **449 files, 4,694 tests passed** (the
  deny-list and learner-text scans and the desks' class rules among them); `npm run frontend:build` clean; the harness
  page built.
- Phone: `npm run typecheck` clean; vitest **45 files, 474 tests passed**; `npm run build` clean. No phone contract
  changed.
- Python, targeted (126 files: every touched test file, deferral, adherence, plan, scheduler, serving, remediation,
  pads, compare table, companion, sessions, drafts, phone contract, upgrade, identity pins, defaults, goldens,
  structure, attempt-facts census, protection, architecture, test layout, CLI snapshot, retired config, Ignition):
  **3,424 passed, 12 skipped, 1 xfailed**. `scripts/affected_tests.py --base origin/main`: 1,519 files in 16 chunks
  of 100 at `-n 4 -m "not arc_close"` behind the suite lock: **32,550 passed, 108 skipped, 7 xfailed, 0 failed**.
- `ruff check` clean; `lint-imports --no-cache` 55 kept; `check_gate_partition.py` 36,090 = 36,024 + 66.
- Vault references regenerated after the last source commit (`34dc94c2b4`), a second run changing nothing; the four
  validators pass (desktop 468/468).
- Desk harness (`scripts/desk_harness/run.py`, every runner, the harness page rebuilt): **243 passed, 0 failed**.

**Not verified, and left.** The full suite, the durability lane and the arc-close gate (the landing gate's); the visual
comparison and persona walks (not rerun); a live two-window or two-device run of the table cell (tested through the
fixture server, the store, the client model and the real sidecar op, not two real windows); the packaged app;
WB3T-X1 (found, open). The merge with origin/main: it had not moved when the round began (`bbecc8da7b`); by its end
it had (85 commits to `0470fe6aa7`, TE6, which claims mvp-0.80 and migration 279). Not merged here: the merge
conflicts in `algorithm_versions.py`, `ops/upgrades.py`, `serving_exclusions.py`, this tag's algorithm record and
several tests, and needs this branch's tag renumbered (the constant, its record's name, the nine pins, the goldens
and the chain-position pins), a step of its own. The harness ran with the real
`HOME` (Playwright's browsers live there); it reads no LearnLoop config.

## 13. Merge with origin/main and the tag renumbered (2026-12-04)

origin/main (`0470fe6aa7`) merged in (`1c320a3015`). TE6 (delayed checks held as exam items) keeps mvp-0.80 and
migration 279 untouched in meaning; "Not right now" becomes its successor, **mvp-0.81** (no migration).

**Conflicts and their resolution.** `algorithm_versions.py`: both constants, TE6's first in the chain, this
branch's at mvp-0.81. `ops/upgrades.py`: both rows, each `idempotent_projection` (a vault at mvp-0.80 upgrades to
mvp-0.81 with no rebuild). `serving_exclusions.py`: both fields (`learner_deferred_item_ids`,
`lesson_delayed_due_ids`) and both readers kept; the routine gate takes TE6's `own_check` signature with the
deferral gate after the generated-probe gates. `docs/reviews/algorithm-mvp-0.80.md`: main's kept as is; this
branch's record is now `algorithm-mvp-0.81.md`. The ledger: this branch's WB3 rows and main's TE6 sections both kept.
Tests: the chain-position pins took this branch's symbolic latest, `tests/test_upgrades.py` both rows. Generated
vault notes took main's and were regenerated.

**The renumbering** (`c3455bbe45`). The chain-position pins of 35 test files moved one place further (a scripted
exact-pattern change over negative indices, slices and literal chain tails; one tuple by hand). The below-the-tag
deferral cases also run at mvp-0.80, and the upgrade-with-a-stored-deferral case starts there. Identity pins: the
same nine as at the tag's introduction move, only by the default tag a new vault carries (with the latest tag's
string set back to mvp-0.80 all 370 hold); regenerated with `--write`. The effective defaults, the stored-misses
golden, the diagnosis journey golden and the CLI surface's `upgrade --to` default show the new tag (the CLI
snapshot's one line by hand: `--write` also added main's compatible `notebook check --scope run`, left out).

**The held class** (`121af5fa77`, ledger WB3M-1). TE6 made a published, unanswered delayed check a held item
(`exam_material.held_items`). At the tag the deferral already refused it, but as a generated probe, with the
diagnosis probe's sentence, and `deadline_check` asked the exam pool's reservations rather than the class.
`deadline_check` now asks the held class first (an exam reservation or a held delayed check), then held-out
material; a held delayed check is refused as a check, with the check's sentence. Fail-first: the new test failed
with refusal `probe` for a published and an opened check. Both censuses (assessment hold, evidence cutoff) pass with
no new rows: `deferral_view` reads no key, rubric or prompt and cuts no evidence by time.

**Structure.** The merge summed main's TE6 serve (+6) and the follow-up hold (+1) in `scheduling/scheduler.py`,
one over its ratchet; the intent gate's follow-up filter is now two lines (`53e9202eb0`), the golden down to 4472.

**Checks.** `scripts/affected_tests.py --base origin/main` (1,538 files) with the upgrade, identity, structure,
census, architecture, layout, defaults, CLI and retired-config tests: 1,540 files in 16 chunks of 100 at `-n 4 -m
"not arc_close"` behind the suite lock, **32,807 passed, 112 skipped, 7 xfailed, 0 failed**. `ruff check` clean;
`lint-imports --no-cache` 55 kept; `check_gate_partition.py` 36,340 = 36,274 + 66; the four vault validators pass
(desktop 470/470); desktop `npm run typecheck` clean, vitest `--maxWorkers=4` **453 files, 4,709 tests passed**. Vault references regenerated after
the last source commit, a second run changing nothing. Not run: the full suite, the durability lane, the arc-close
gate, the phone app's checks (no phone file changed in the merge's resolution), the desk harness.

## 14. The table cell editor: its own receipt, and words that outlive the window (2026-12-04)

The third scoped verification found two ways typed words were lost in the comparison table's `› you` cell editor,
and two unpinned guarantees. Frontend only (`da18e749bc`); ledger WB3U-1 to WB3U-3, fixed.

- **N2, a refused save reported saved.** `PadStackWindow.writeCell` decided "saved" from the outbox draining plus
  the client's copy matching the words. A write the server refused leaves the outbox too, and when the read after
  the refusal failed (a sidecar restart) the copy still held the refused words: the editor dropped its draft, and
  the next good read showed only the other window's words. Now the outbox hands each reply to the store
  (`DeskOutbox.onReply`), the store keeps each cell write's own result by its version id, and `writeCell` returns
  that: saved only on its `ok`, a conflict with the words the refusal carries (`bodyMd`, camel-cased by the
  sidecar), never a re-read. With no answer (offline, rejected) it stays unsaved and the draft stays.
- **N1, refused words lost on unmount.** The unresolved edit (the learner's words, the base it names, the other
  window's words) lived only in `CompareTableBlock`'s state. The desk store now holds a table's unresolved cell edits
  by pad, block and cell for the session; the editor reads them as it mounts and writes them as they change. An edit
  that is stored, or reverted to its base (the server's words after a refusal), leaves. Nothing is sent or written
  for them, and the conflicting cell is never overwritten.
- **N3, tests.** Focus, then a read, then the first keystroke: the write names the focused words and is refused.
  A held-back reply with refocus, typing and blur: one cell write committed, no conflict shown, the later words kept
  for the next save. N1: closed and brought back, the words and the notice are there; after a save lands, neither.
  N2: refused, the read-back fails, the words and notice stay, the other window's words come from the refusal, and
  a later good read does not replace them.

**Fail-first.** Each new test fails with its fix removed and only it: the old inference fails the N2 test, no held
drafts fails the N1 test, no base capture on focus fails the focus test, no in-flight guard fails the one-write
test (5 of 6 table-cell tests pass in each case).

**Checks.** Desktop `npm run typecheck` clean; vitest `--maxWorkers=4` **453 files, 4,713 tests passed**; `npm run
frontend:build` clean. Vault references regenerated (the desktop notes read these modules), the four validators
pass. No Python changed. Not run: the desk harness (it drives a browser), the phone app (untouched), a live
two-window run.
