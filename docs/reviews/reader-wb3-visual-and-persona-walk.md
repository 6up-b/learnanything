# Reader workbench v3: the visual comparison and a persona walk (2026-12-02)

Workbench v3 and daily adherence (`mvp-0.78`, record `docs/reviews/reader-wb3-landing.md`) landed without the two
checks every earlier Reader stage had: a comparison with the mockup reference and a persona walk. This record is
both, on branch `reader/wb3-visual-persona` (cut from main `4c844edfc7`). Two defects were fixed here (WB3V-1,
WB3V-3); the rest are listed for the owner or a later step.

## 1. Method

**Visual comparison.** The existing harness and private reference (`docs/reviews/reader-visual-reference.md` §2:
`scripts/desk_harness/visual_reference.py --stage all`, both viewports, every stage RD1 to RD10 and `pairs`), run
three times on fresh builds of the desk harness page, each into its own scratch directory outside the checkout:

| Run | Frontend built from | Why |
|---|---|---|
| A, before | `a45c878b27`, the origin/main the WB3 branch merged (its `apps/learnloop-tauri/src` checked out into this worktree for the build, then restored) | separates what WB3 and the highlight-colour work changed from what main changed since the last recorded baseline (§11 of the reference record, main `92a3331649`, Nov 24) |
| B, landed | main `4c844edfc7` | the state the task asks about |
| C, this branch | the tip of this branch | the fixes and the comparison's two corrections (§5) |

Runs A and C used this branch's comparison script; run B the script as on main (its counts are given as measured,
and again after the colour correction where that changes them). The desk harness's own checks
(`scripts/desk_harness/run.py`, the functional and display-math checks) ran on the same builds. Screenshots and
side-by-side images stay in the private reference's scratch copies (they show the mockup's book pages); none is
tracked.

**Persona walks.** The UX walk harness (`scripts/ux_walk/`, record `docs/reviews/ux-walk-harness.md`): the real
desktop frontend in browser mode, the real sidecar on a synthetic vault, every model route faked by the walk's own
endpoint (no live or paid call; the bridge refuses to start if a route would reach a live model). It drives headless
Chromium through chromedriver rather than Playwright: it is the harness the earlier persona walks used, with its
`walk` verbs, observations and analyst logs. Playwright was used only for measuring probes against the same running
app (an element's widths, the sheet's scroll position). One probe, opened while the student's walk was on its
desk, made that walk's desk show "the desk changed elsewhere · 1 change couldn't be saved" once (two clients on
one desk): my doing, not a finding. I walked each persona myself, step by step, reading the
screen text and screenshot as the persona does. Vaults from `scripts/ux_walk/make_vault.py` (built from
`tests/helpers.py`'s basic vault): `established` (a five-LO linear algebra course, four weeks of synthetic history,
a dated midterm), `fresh` (one sample web page).

| Persona | Vault | Steps |
|---|---|---|
| Exam student (midterm Dec 24) | `established`, today | 49 |
| Beginner (first evening) | `fresh` | 19 |
| Own notes (lecture notes in Markdown, synthetic, with display math) | `fresh` plus the notes uploaded through Add | 10 |
| Returner (24 days away, goal date passed) | `established` anchored on Nov 8 | 7 |

## 2. Per-stage comparison

Rows are the comparison's findings file rows (one per region, property and pair of values), as §10 of the reference
record counts them.

| Stage | §11 (Nov 24) | A, before WB3 | B, main as landed | C, this branch | Verdict (A → C) |
|---|---|---|---|---|---|
| pairs | 1 | 1 | 1 | 1 | same |
| RD1 desks | 36 | 36 | 36 | 36 | same |
| RD2 overview | 21 | 21 | 21 | 21 | same |
| RD3 companion, search | 7 | 7 | 8 | 8 | **worse** (+1): the docked thread's bubbles out of view at 1280 × 800 under WB3's hunch box (WB3V-6) |
| RD4 pads | 19 | 19 | 38 | 30 | **worse** (+11): 4 rows the owner's one paper (deliberate); 7 rows the merged tab with no fillets (WB3V-14, undocumented). B's other 8 were the comparison's `color(srgb)` misreading. Not measured but seen: the Working/Distilled row above the tabs (WB3V-2) |
| RD5 menus | 2 | 2 | 2 | 2 | same |
| RD6 goal lens | 7 | 7 | 7 | 7 | same (the band's new posture toggle is not a reference region; seen in the walks, WB3V-2) |
| RD7 inline checks | 26 | 2 (4 states unreachable) | 2 (4 states unreachable) | 26 | **same as §11**, once the drivers reach the states again (WB3V-12): the 26 rows are §11's, row for row (the card's width, the restarted card's height, the veil's padding and type, the docked companion's place) |
| RD8 pen | 3 | 3 | 8 | 5 | same in substance: the ink pad's two rows now name the new paper, and two `pad_tab_open` rows are the paper (deliberate); B's other 3 were the misreading |
| RD9 lesson | 4 | 4 | 11 | 8 | **better** in geometry (the lesson frame 5 px wider than the mockup's, was 23 px narrower), plus 4 rows of the new paper (deliberate) |
| RD10 video | 1 | 1 | 1 | 1 | same |

Run B's counts are as main's script prints them; with this branch's colour reading they would be RD4 30, RD8 5,
RD9 8 (C's rows are B's rows plus the RD7 states, minus the misread colours: the two fixes change no measured
region). The desk harness's own checks: A 239 passed, 0 failed; B 242 passed, 1 failed; C 242 passed, 1 failed (the
same one, WB3V-13). Every display-math check passed in all three.

## 3. What changed on purpose, and what regressed

Every row that differs between run A (before) and run B (landed), read against the side-by-side images:

| Stage | Rows that moved | Change | Verdict |
|---|---|---|---|
| RD4, RD8, RD9 | `pad_paper`, `pad_tab_open`, `ink_pad_paper`, `lesson_body` background `#fdfdfc` → `#f7f5f0` | One paper for the book and the pads (owner, 2026-11-24, in `desk.css`'s comment on `--desk-pad-paper`) | **Deliberate**: a departure from the mockup the owner chose |
| RD4, RD8, RD9 | `pad_tab`, `pad_tab_open` colours read as `color(srgb …)` | The tabs' colours are now `color-mix()` results; Chromium serializes them with 0..1 channels, and the comparison compared strings: `color(srgb 0.913725 0.901961 0.870588)` is `#e9e6de`, the mockup's own value | **Not a difference**: the comparison's (fixed here, §5) |
| RD4 | `pad_tab` in `tabs=distance,pad=2,padf=0.4`: background the paper, bottom border 0, lower radius 0 | The fillets are gone; the merged tab spans the paper | **Undocumented** (WB3V-14): from the highlight-colour build, not in the landing record or the spec |
| RD4 (not a measured row) | the pad stack's top | WB3's Working/Distilled row sits above the tabs and pushes the stack down; unstyled (WB3V-2) | **Regression in look**, a WB3 feature without a design |
| RD3 | `comp_bub_ai_who` absent in `dock=right` at 1280 × 800 | WB3's hunch box takes about 80 px of the docked companion; the thread's question and answer scroll out of view | **Regression** caused by a WB3 feature (WB3V-6) |
| RD9 | `lesson_body`, `lesson_frame` widths: 519 → 547 (reference 542), 493 → 521 (516) | The pad stack fills the slot now that the tab's insets went | **Better** (23 px narrower than the mockup before, 5 px wider now) |
| RD7 | none | Four states (`goal=check,rd7`, `goal=answered`, `goal=checkb`, `pen=veil`) were unreachable in both runs: the harness's drivers predate RD7-56 (b) (WB3V-12) | **Harness drift**, not WB3 |

The selection colour (the owner's salmon, `--desk-selection`) is not in any reference state, so the comparison does
not see it; it shows in the walks (own-notes step 9) as the owner described it. Nothing in RD1, RD2, RD5, RD6 or RD10
moved: the shell, the overview, the menus, the goal lens and the video window are as before WB3, although WB3 added
the posture toggle to the goal band (unmeasured: the reference has no such region).

## 4. Display math (the owner's rule, spec §13.4)

- **The book (a source window): clipped before this branch, fixed here (WB3V-1).** The own-notes walk showed two
  equations cut at the paper's right edge, and the student's book carried a horizontal scrollbar under the sheet; a
  probe measured the sheet's scroll width 668 px against its 589 px client width, the overflow coming from two
  `.katex-display`s (501 and 605 px in a 482 px column) that had no fit applied. The desk harness's §13.4 checks
  cover pads, hover cards, the companion's answers and lessons but not the book, which is why no earlier run saw it.
  After the fix (the same running app): fitted at 0.96 and 0.85, the widest scrolls inside its own box, the sheet
  does not scroll sideways.
- **Everywhere the harness measures** (pads at three widths, a pad's hover card, the companion's answer, the lesson):
  no clipping, on main and on this branch (the desk harness's display-math checks pass in runs B and C).
- **WB3's own containers holding math** (the FormulaDAG card, fluid peeks, compare-table cells, the sandbox's
  output) are not reachable in the fixture or in the walks with faked routes (they need extracted formulas or model
  output), so they were not measured. `FluidPeekCard` (a lemma's excerpt) and `PaperWeaverBridge` (a bridge header)
  render Markdown through `MarkdownMath` without `FitMath`, so a display equation there would not be fitted;
  `FormulaDagCard` and the symbol glosses render inline math only. Listed (WB3V-15), not fixed: nothing on screen
  shows it here, and both are unstyled surfaces waiting for WB3V-2's design.

## 5. Baselines and comparison changes

- **The comparison reads `color(srgb …)`** (committed `scripts/desk_harness/visual_reference.py`): a colour computed
  through `color-mix()` is converted to hex as `rgb()` is, and a transparent `color()` background is skipped when
  looking for the effective background, as `rgba(0, 0, 0, 0)` is. Before this, every pad tab's colour was a false row.
- **The RD7 drivers use the desk's check marker** (WB3V-12): `check_now_at_host` waits for `[data-check-marker]`
  anywhere, brings the host passage into view, and presses "check now", as `run.py`'s checks run does. The four
  states had been unreachable since RD7-56 (b); they are compared again (their rows in §2's run C).
- **The baseline itself** (the reference record's §11 counts) is not rewritten: run A reproduces it exactly for every
  stage but RD7 (the four unreachable states), so §11's numbers still describe main before WB3. This record's run C
  is the new per-stage baseline.
- The private reference was not recaptured: the mockup has not changed. If the owner wants the new paper treated as
  the reference, the reference's pad paper (`#fdfdfc`) would be recaptured or excused (§9, call 7).

## 6. WB3-2 to WB3-6

All five still reproduce on main (code read on `4c844edfc7`; WB3-3 also in the walk):

| Row | Still there | Evidence |
|---|---|---|
| WB3-2 | yes | `daily_plan/adherence/ignition.py` `_select_ignition_step` still orders `practice_item_state` itself; `TodayScreen.handleStartIgnition` opens the item with no scheduler candidate. Not reachable in the walks: the Ignition card is on the classic Today only (WB3V-5) |
| WB3-3 | yes, walked | The student pressed "Not right now (d)" on "State the spectral theorem…": Today's plan still led with "A step further · Symmetric matrices" and "Continue ↵" served the same question at once, with no word about the deferral. `active_deferred_item_ids` is read only by `ignition.py` |
| WB3-4 | yes | `veil_compare_table_for_check` has no caller |
| WB3-5 | yes | `pads/compare_table.py` still defaults a missing `prompt_provenance` to `learner` (`_normalize_rows`, `add_row`) |
| WB3-6 | yes | `companion/hunch.get_motivation_anchor` still takes the client's `answered` |

## 7. The walks

Step numbers are the walk's observation numbers. What every persona met first: the default shell's Today
(`TodayPlace`), which mounts none of WB3's daily adherence (WB3V-5), so the walks are of the desks, the companion,
practice and the knowledge field.

### 7.1 Exam student (midterm Dec 24, `established`)

1. Today: "About 25 minutes suggested today… a step further on SVD definition…", Begin, the goal card "Midterm:
   eigenvalues to variance · Dec 24 · on track". No rings, no Ignition card, no cliffhanger (WB3V-5).
2. Reader: an empty desk under the goal band. The band reads "READING SUGGESTIONS UNAVAILABLE · Find reading in your
   library for this goal" beside "NEXT FOR THE GOAL · No reading suggestions yet. Open Path or choose another goal."
   (faked routes; two columns saying the same thing). At the band's right, **"SyllabusQuest"**: two buttons drawn as
   one word, with no pressed state visible (WB3V-2).
3–4. "open a source beside" → the library's one book. It opens near the end of section 7.1 (scrolled 19,054 of
   20,240 px: the section was marked read in the vault's history), with no line saying why it is there or that the
   section is done. **The sheet has a horizontal scrollbar**: two display equations are wider than the 482 px column
   and push the whole sheet sideways (WB3V-1). The pads beside it show **"WorkingDistilled"** run together above the
   jot line (WB3V-2).
5–28. Scrolling up a page at a time moves a long sheet slowly (the walk's wheel steps); not a finding.
29. `p`: the goal's path opens as a dialog. "0 topics for your goal and 0 background topics" (the faked routes map no
   readings), "am I ready? … Due 24 Dec: about 0.05 attempts a day needed; you've averaged 3.71." (a number a student
   cannot use), tabs "Spine · DAG · Trace" and a "Side-Peek" button, unexplained.
30. **Side-Peek**: the path collapses into a few pixels at the very bottom of the window, its "Spine DAG Trace" and
   "Expand" written over the key footer, its "esc" hint over the top bar's "open beside" (WB3V-2). The persona
   cannot read the path in that mode; Escape closes it.
32. "Quest": pressed (by the screen reader's state only); nothing on the screen changes (WB3V-2).
33–36. Selecting "Determine whether the following statements are true or false", typing a question into "what do you
   want to do with this?": the AI consent dialog first (correct: nothing was sent before OK), then the companion with
   WB3's hunch box "Quick hunch before I answer? (press Enter to skip)". The hunch is kept beside the answer.
   The faked answer arrives with "Copy the reply to “running pad”"; the desk's pad is named "pad 1" (a name the
   learner never sees elsewhere).
37–38. A line jotted in the pad lands under "WED 2 DEC · TODAY" with "lift out" and a bare ⇄ glyph (named "Turn
   Into" for the screen reader only). With the pads focused the companion says "Open a book or video, or select a
   passage, then press C to ask." while a book is open on the desk and a question is already in its thread (WB3V-6).
40–42. Practice: "Define SVD." with WB3's "Not right now (d)" beside "Skip", and the keys "d not right now" beside
   "^d I'm stuck" (WB3V-8). After the answer, WB3's chips "Note: parroting · fuzzy why · wall of text · already
   solid" with no explanation of who parroted what (WB3V-7).
43–49. WB3-3 walked: "Not right now (d)" on the next question returns to Today, whose plan still leads with that
   topic; "Continue ↵" serves the same question again, and nothing says the deferral did anything (§6).

### 7.2 Beginner (first evening, `fresh`)

1. Today: "Nothing planned for today." above "Keep going ↵" (two lines that disagree for a first-day learner; the
   simple shell's, not WB3's). "Questions for “Wikipedia Elevator Paradox” are waiting for your OK."
2–4. Reader: an empty desk; the library's page opens with the pads beside it. "set a goal" in the top bar.
5–7. `s` (from the key help): skim mode, "SKIM · Definitions · Core Claims (2) · Assumptions · Limits · exit skim
   (s)"; the untagged prose dims. "Limits" sat as a near-black chip on the paper (WB3V-3, fixed). The words are
   jargon for this persona (WB3V-7).
8–17. Selecting "the basic analysis is simple" and pressing `a` (the clip key): nothing happens. Without a selection
   `a` says "Select text in a source window, then press a to stage a clip." Doing exactly that does nothing: while
   a selection shows, the intent box claims typed keys and only `c`, `shift+c` and `/` pass (WB3V-4).
18. `p` with no goal: the book's reading path, styled and clear ("How deep do you want to go?", sections in order,
   "Continue reading").

### 7.3 Own notes (synthetic lecture notes in Markdown, `fresh`)

1–3. Add → "Choose a file…" → the notes upload and open on a new desk at once ("new desk · Lecture 07 Spectral"),
   with the consent dialog; "Not now" leaves reading working.
4. **Display math cut off**: "(λ − μ) u · v = 0" ends at "u · v" at the paper's right edge, and the board's long sum
   ends at "+ ⋯ + λ"; the rest is under the sheet's edge and reachable only by scrolling the whole sheet sideways
   (WB3V-1). After the fix (this branch, measured in the same running app): the two wide equations are fitted (font
   1.164em and 1.023em against KaTeX's 1.21em) and the longest scrolls inside its own box at full size; the sheet no
   longer scrolls sideways (scroll width = client width, 589 px).
5–9. Selecting the notes' own question "Why does a complex eigenvalue rule out orthogonal diagonalization?" and `c`:
   the companion shows "◇ nothing asked on this desk yet · select a passage and press c" above "§ asking about “Why
   does a complex eigenvalue…”", and under it "Quick hunch before I answer?" before anything has been asked
   (WB3V-6). The window head names the section "Questions i still have" (the notes say "I"); the section title's
   case is changed somewhere in extraction (not WB3; WB3V-10).

### 7.4 Returner (24 days away, goal date passed)

1. Today: "Nothing planned for today. Today's list still has questions…", "1 question you answered comes back on 22
   January 2027.", and the goal "Midterm: eigenvalues to variance · Nov 29 · on track", three days after its date
   (known since the first UX audit: nothing asks about a passed goal). No "welcome back" and no fresh start (WB3's
   fresh-start landmarks are on the classic Today only, WB3V-5).
2–4. Reader: the band still says "your goal · due 29 Nov". The book reopens near the end of the read section with no
   recap of where the learner was (no recap card showed; why it did not, after 24 days, was not traced).
5–6. Progress → "knowledge field": WB3's strip "Since Nov 26 · Recently Moved to ●: none yet · 0 cold checks pending
   ◌ · Whole Library · Active Goal/Quest (disabled) · Delta: Off 7d 30d" over "Recipe topology does not support an
   honest 3D field yet; showing the flat graph." and an inspector with "evidence mass", "Ready variance 0.0043",
   "no BlueprintRecipe references this facet" (WB3V-7; the inspector's terms predate WB3).

### 7.5 Across the walks

- Every walk's first desk asked `pad.proposals` for a pad that did not exist yet (`pad_not_found`, once per walk,
  silent): the pad stack polls before the pad is created. Seen since RD4; nothing on screen (WB3V-11).
- No model call left the machine; every route was the walk's fake.

## 8. Findings

Severity as in the UX audits: S1 blocks or hides what the learner needs, S2 misleads or costs real effort, S3
friction or wording. Bugs have rows in `docs/reviews/refactor-bug-ledger.md` (section "Reader workbench v3 visual
comparison and persona walk").

| Id | Sev. | What | Reproduction | Status |
|---|---|---|---|---|
| WB3V-1 | S1 | A book passage's display math is never fitted in a source window: an equation wider than the column runs past the paper's edge and the whole sheet scrolls sideways (spec §13.4, an owner rule). Not a WB3 regression: the passages never used the fit, and the desk harness's math checks cover pads, cards, the companion and lessons, not the book | Own-notes walk step 4; student walk steps 4–28 (the sheet's horizontal bar); probe: `.ll-scroll` scroll width 668 against 589 | **Fixed** (`cfe290fcf3`): `FitPassageMath` fits the passage element on its text, keeping the book's centred equations; the scroll case gets the desks' visible bar. Fail-first: `ScopedSource.displayMath.test.tsx` |
| WB3V-2 | S1 | WB3's new desk surfaces are mostly unstyled: 97 class names WB3 introduced have no CSS rule anywhere (§9 lists them); a few components carry inline styles instead (the skim bar, the path toolbar's flex rows), the rest render with browser defaults. Seen: Syllabus/Quest and Working/Distilled render as one word each with no visible pressed state; the path's Side-Peek mode renders in the shell's flow between the stage and the footer, a few pixels high, over the key footer, its esc hint over "open beside"; Spine/DAG/Trace are bare buttons; the clip rail and the sandbox popover mount in the same place. The Quest posture changes nothing visible | Student walk steps 2, 4, 29–32; VR RD4 `tabs=distance` (the Working/Distilled row above the tabs) | **Fixed** in the fix round (`ffe3989a27`) |
| WB3V-3 | S3 | The source window's paper remapped every wash but the red one: skim mode's "Limits" chip and limit-tagged passages sat on the shell's `#241315` in `#e07e7e` | Beginner walk step 7 | **Fixed** (`ada478c29f`): `--wash-red` and `--red` remapped (the pen's strike red). The test reads COLOR's washes from `term.tsx`, so a later wash fails until mapped |
| WB3V-4 | S2 | The clip key `a` cannot act on a selection: with one shown the intent box claims typed keys and passes only `c`, `shift+c`, `/` (`keys/router.ts` `SELECTION_SHORTCUTS`); the key's own message tells the learner to do exactly that | Beginner walk steps 8–17 | **Fixed** in the fix round (`ac3f71f380`) |
| WB3V-5 | S1 | WB3's daily adherence on Today (rings, Ignition, wrap-up, pause days, fresh starts, cliffhangers) is mounted only in the classic Today (`TodayScreen.tsx`); the default shell's Today (`TodayPlace`) mounts none, so no persona saw any of it. The landing record does not say so | Every walk's step 1 | **Fixed** in the fix round (`f451ffb80d`) |
| WB3V-6 | S2 | The companion's hunch box is always on: it asks "Quick hunch before I answer?" when nothing is asked (beside "nothing asked on this desk yet · select a passage and press c" while a selection is already shown), and its ~80 px push the thread up: at 1280 × 800 the docked companion's question and answer are out of view (VR RD3 `dock=right`, laptop: the bubbles now absent) | Own-notes steps 5–9; student step 38; VR RD3 | **Fixed** in the fix round (`b1e7d582ec`) |
| WB3V-7 | S3 | WB3 words a learner meets without explanation: Syllabus/Quest, Working/Distilled, Spine/DAG/Trace, Side-Peek, Turn Into, SKIM's Definitions/Core Claims/Assumptions/Limits, the friction chips "parroting · fuzzy why · wall of text · already solid", the strip's "Recently Moved to ●", "Whole Library / Active Goal/Quest", "Delta" | Beginner 5–7, student 29–42, returner 6 | **Fixed** in the fix round (`b028411d0f`) |
| WB3V-8 | S3 | Practice shows "Skip" and "Not right now (d)" side by side with no difference said, and `d` (not right now) sits one modifier from `^d` (I'm stuck). With WB3-3 open, "not right now" also does nothing the learner can see | Student 40–49 | **Fixed** in the fix round (`b028411d0f`) |
| WB3V-9 | S3 | The closed companion tab clips its own label: "◇ companion · nothing asked ye…" (230 px tab, ellipsis). Pre-WB3 (RD3b) | Every walk | **Fixed** in the fix round (`d965a98991`) |
| WB3V-10 | S3 | A Markdown heading "Questions I still have" shows as "Questions i still have" in the window head. Not WB3 | Own-notes step 9 | **Fixed for display** in the fix round (`8bac270b50`); cause traced there |
| WB3V-11 | S3 | `pad.proposals` is asked for the first desk's pad before the pad exists (`pad_not_found`, silent). Pre-WB3 (RD4) | Every walk's analyst log | **Fixed** in the fix round (`e82d95bac6`) |
| WB3V-13 | S2 | The desk harness's "a quick check placed before a section shows in the book's window" fails on main and on this branch (the intent run: 242 passed, 1 failed; the pre-WB3 build: 239 passed, 0 failed). After the run's earlier steps leave a saved reading position in the book's first section (`learnloop.reader.position.fx_src_softmax` = `…_s1_4`), the book renders no `[data-quick-check]` at all; a fresh page with no saved position shows it. Either WB3's or the highlight-colour work's changes to `ScopedSource.tsx` changed when a section's before-reading check is offered, or they broke it; not isolated to a change | `run.py --only intent`; a probe of the page state before the step | **Fixed in the harness**: not a regression (fix round §4, `45e720f8df`) |
| WB3V-14 | S3 | The pad tabs lost their fillets: the merged tab now spans the paper's full width and merges by colour (`color-mix` on `--merge`); the mockup's tab at `padf=0.4` is still a separate tab (`#e9e6de`, 6 px radius all round, its bottom border). From the highlight-colour build, documented nowhere (not in the landing record, not in the spec, which still lists "distance fillets" for RD4). The desk harness's merge check still passes | VR RD4 `tabs=distance,pad=2,padf=0.4` | **Decided** by the owner (flat look kept); counted as decided (`9ed83800ac`) |
| WB3V-15 | S3 | `FluidPeekCard` and `PaperWeaverBridge` render Markdown without `FitMath` (spec §13.4 asks for the fit in every container) | Code read; not reachable with faked routes | **Fixed** in the fix round (`2866c753df`) |
| WB3V-12 | — | The comparison's RD7 states `goal=check,rd7`, `goal=answered`, `goal=checkb`, `pen=veil` were unreachable: their drivers looked for the check marker in the book's window, and RD7-56 (b) made it the desk's | VR on main | **Fixed in the harness** (this branch): the drivers use the desk's marker after bringing the host passage into view, as the desk harness does |

## 9. Open owner calls

**Answered (Dec 3):** "For workbench v3, please fix all that you listed. I like the flat look for now. For wording, I
think 'Not right now' is better." Every finding below was taken by the fix round
(`docs/reviews/reader-wb3-fix-round.md`); the calls are kept as they were asked.

1. **A design for WB3's desk surfaces (WB3V-2).** The workbench is the mockup recreated; the mockup has none of
   WB3's surfaces, so their look is undecided, and any style chosen here would be a design choice. Wanted: where the
   Side-Peek rail sits (the spec says a left-edge rail beside the active slot; built, it has no place at all), the
   segmented toggles (posture, Working/Distilled, Spine/DAG/Trace), the clip rail, the sandbox popover, the compare
   table, spoken blocks, stale pills, Turn Into, the lens palette, the stacked spines. What Quest should change on
   screen. The class names with no rule (at least 97; names built in template literals, such as
   `gb-posture-btn`, are not counted): `desk-spine`, `desk-spine-overflow`, `desk-stacked-spines`, `gb-posture`, `gp-cold-launch`, `gp-dag`, `gp-dag-btn`, `gp-dag-edge`, `gp-dag-glyph`, `gp-dag-kind`, `gp-dag-node`, `gp-dag-title`, `gp-dock-btn`, `gp-mode-actions`, `gp-mode-btn`, `gp-pass-act`, `gp-pass-label`, `gp-pass-preq`, `gp-pass-prompt`, `gp-pass-strip`, `gp-tabs`, `gp-toolbar`, `gp-trace-banner`, `gp-trace-btns`, `gp-trace-clear`, `gp-trace-view`, `spine-loc`, `spine-title`, `wb3-clip-actions`, `wb3-clip-bar`, `wb3-clip-chip`, `wb3-clip-chips`, `wb3-clip-rail`, `wb3-clip-rm`, `wb3-clip-snippet`, `wb3-clip-src`, `wb3-clip-toggle`, `wb3-compare-table`, `wb3-ct-actions`, `wb3-ct-add-book`, `wb3-ct-add-point`, `wb3-ct-cell-src`, `wb3-ct-cell-you`, `wb3-ct-col-point`, `wb3-ct-grid`, `wb3-ct-inline-form`, `wb3-ct-mark`, `wb3-ct-prompt`, `wb3-ct-quote`, `wb3-ct-quote-link`, `wb3-ct-refresh`, `wb3-ct-scroll`, `wb3-ct-summary`, `wb3-ct-title`, `wb3-ct-veil`, `wb3-ct-you-input`, `wb3-folded-line`, `wb3-lens-empty`, `wb3-lens-list`, `wb3-lens-origin`, `wb3-lens-palette`, `wb3-lens-search`, `wb3-lens-slug`, `wb3-lens-stages`, `wb3-lens-title`, `wb3-salience-head`, `wb3-salience-quote`, `wb3-salience-row`, `wb3-salience-section`, `wb3-sandbox-actions`, `wb3-sandbox-code`, `wb3-sandbox-err`, `wb3-sandbox-head`, `wb3-sandbox-hint`, `wb3-sandbox-popover`, `wb3-sandbox-repr`, `wb3-sandbox-stdout`, `wb3-sandbox-var`, `wb3-sandbox-vars`, `wb3-spoken-actions`, `wb3-spoken-badge`, `wb3-spoken-bar`, `wb3-spoken-block`, `wb3-spoken-dur`, `wb3-spoken-mark`, `wb3-spoken-submit`, `wb3-spoken-submitted`, `wb3-spoken-transcript`, `wb3-stale-pill`, `wb3-stale-popover`, `wb3-synced-badge`, `wb3-sync-mark`, `wb3-turn-into-btn`, `wb3-turn-into-menu`, `wb3-view-toggle`, `wb3-waveform`, `wrapups`.
2. **Where daily adherence lives (WB3V-5).** Mount the rings, Ignition card, wrap-up, pause days and fresh starts on
   the default shell's Today, or keep them on the classic Today. WB3-2 (the Ignition pick outside the router) has to
   be settled before the Ignition card reaches anyone.
3. **The clip key and the intent box (WB3V-4).** Let `a` through the intent box while a selection shows (the first
   letter typed into the box would then clip instead of typing), bind the clip to the selection's own actions
   (`tab actions`), or change the key.
4. **When the hunch box shows (WB3V-6).** Only once a question is typed (and not for a factual lookup), or always as
   now; and whether it may push the thread out of view on a laptop.
5. **Words (WB3V-7, WB3V-8).** For the naming pass: the posture, view, tab and chip names; Skip against Not right now.
6. **The WB3-2 to WB3-6 calls** from the landing record stand; none moved (§6).
7. **The pad paper and selection colour** (owner, 2026-11-24) are deliberate departures from the mockup; the
   comparison keeps reporting the paper as a colour difference (§3). Say if the reference should be recaptured with
   the new paper so these rows go.
8. **The pad tabs' fillets (WB3V-14).** Keep the highlight-colour build's flat merge (and correct spec §10 / RD4's
   "distance fillets"), or restore the mockup's fillets.
9. **For the orchestrator, not the owner: WB3V-13** needs a focused step to tell an intended change in when a
   section's before-reading check is offered from a regression; the desk harness fails on it until then.

## 10. Verified, and not

Run, on this branch's tip unless said:

- The visual comparison, all stages at both viewports, three times (A, B, C; §2), 133 comparisons each.
- The desk harness `run.py`, every runner: A 239/0, B 242/1, C 242/1 (WB3V-13; its single runner reproduced alone).
- The four persona walks (§7) on the walk harness with faked routes; `routes.json` showed no live route.
- vitest, desktop, `--maxWorkers=4`: 440 files, 4,629 tests passed; the two new tests failed before their fixes (WB3V-1: the passage's
  equation was not scaled, `NaN` font size; WB3V-3: `--wash-red` missing from the paper block).
- `npm run typecheck`, `npm run frontend:build`: clean.
- pytest (targeted, `-n 4`): `affected_tests.py` on this branch's diff selects `tests/test_rw5c_block_policy.py`;
  with identity pins, retired config identities, architecture, test layout, effective defaults, the CLI snapshot,
  structure ratchets, the walk harness and the public-tip guards: 530 passed, 1 skipped. `ruff check`,
  `lint-imports --no-cache` (55 kept), `check_gate_partition.py` (35,858 = 35,792 + 66), the four vault validators,
  the vault references regenerated (`5cda1be01b`) and a second run changing nothing.

Not verified:

- The packaged app (WebKitGTK): every run here is Chromium, as in the earlier stage reviews.
- WB3's surfaces that need extracted formulas, model output or a microphone (FormulaDAG, fluid peeks, PaperWeaver
  bridges, compare-table fills, spoken blocks): faked routes produce none of them.
- The phone (WB3's spoken blocks and waiting room there) and the classic shell's Today, where WB3's adherence lives.
- WB3V-13's cause; WB3V-10's cause.
- The other four personas (project-driven, open-ended retainer, expert, phone).
