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

**Item 8's disposition: a deferral past a check's window ends the check, recorded, never moved.** The existing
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
all (this round keeps the spec's hold, with the window rule above); the 15 pre-v3 class names that style nothing and
nothing reads (listed, frozen, to be removed when their files are next touched).
