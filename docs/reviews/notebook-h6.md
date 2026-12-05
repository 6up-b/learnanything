# Notebook authoring H6: the layout lint (layer 1 of §11.5)

- **Base:** `ffe95eac68` (origin/main); branch `notebook/h6-visual-qa`. Date 2026-12-04.
- **Scope:** track H's H6, layer 1 of `spec_notebook_activities_v1.md` §11.5 (per-cell layout lint on every
  reveal state the run records), with the owner's decisions of 2026-12-03: Playwright joins the `notebook` extra; the
  two presentation values are owner-set and not invented; every check has a self-test break and keys on the run
  record's cell names and states; widget exceptions are declarative; clipped display math fails. Owner-side path
  only: the packaged app, the runtime package and the theme are untouched; no algorithm tag, no migration.
- **No model call, no vault, no owner notebook.** The notebooks measured are the tracked synthetic and lesson
  notebooks in `tests/notebook_runtime_helpers.py`, the desk harness's synthetic lesson, the broken fixture in
  `tests/notebook_layout_helpers.py`, and the 100 demo notebooks the H3 catalog indexes from the pinned marimo and
  wigglystuff (their tutorials and API-doc examples).

## Read first: what was built and the judgment calls

`learnloop notebook check PATH --scope layout --out DIR` runs a revision as `--scope run` does (the sandbox, two
locked passes in fresh sessions, the released state), but each session's frame is a headless Chromium page, and once
a state has settled every cell is scrolled into view and measured. It writes `layout.json` and `layout.txt`: the run
record and its findings, the layout record, the layout findings, the candidates a registered exception covered, and
every cell's placement numbers. Exit 0 when neither the run nor the layout has a finding, 1 for findings, 2 for a
refusal (no browser, no sandbox, a bad path, an output that exists; a missing browser is said before any sandbox
starts). Every report says `review_status: incomplete`, `accepted: false`.

| File | Lines | What |
|---|---|---|
| `src/learnloop/notebook_authoring/layout_probe.py` | 464 | The page script (what is measured), the viewport, and `marimo_page_problems()` (the page facts it keys on, checked on the pinned marimo) |
| `src/learnloop/notebook_authoring/layout_record.py` | 300 | The layout record (keyed by the run record's states and cell names), the checks in `LAYOUT_CHECKS`, `LAYOUT_EXCEPTIONS`, `PRESENTATION_SETTINGS`, the rendering tolerance |
| `src/learnloop/notebook_authoring/layout_check.py` | 90 | The report: run and layout findings, placements and their distributions |
| `src/learnloop/cli/notebook_browser.py` | 284 | The browser as the frame: isolation, finding Chromium, the page's WebSocket messages handed to the runner, settling, measuring |
| `src/learnloop/cli/notebook_headless.py` | +119 / -54 | The runner's frame is pluggable (`Frame`, `socket_frame`); unchanged behaviour for `--scope run` |
| `src/learnloop/cli/notebook.py` | +39 | `--scope layout` |
| `src/learnloop/notebook_authoring/run_record.py`, `run_check.py` | +18 / -5, +9 / -2 | NBH-13 and NBH-16 (below); `run_and_record` |
| tests | `notebook_layout_helpers.py` 98, `test_notebook_layout.py` 300, `test_notebook_layout_browser.py` 128, `test_notebook_layout_sandbox.py` 101; `test_notebook_run.py` +42 | below |

Judgment calls, for the diff reader:

1. **The browser is the session's frame, not a second viewer.** The first draft kept H5's WebSocket client as the
   frame and joined a browser page as marimo's read-only kiosk viewer after each state. The release that followed was
   refused (403): the frame proxy routes the sidecar's kernel requests to whichever connection joined last, so the
   viewer took the routing and marimo refused the release as read-only. Changing the proxy would change the packaged
   app, so instead the runner's frame became pluggable (`run_headless(open_frame=…)`): `socket_frame` is H5's frame
   unchanged, and the layout check's frame is a page that loads the frame URL through the proxy exactly as the
   workbench's frame does (it instantiates the notebook itself; Playwright hands every WebSocket message it receives
   to the runner, so the run record is built the same way). This is also the learner's own path: the main consumer,
   marimo's app view, the paper theme served by the proxy.
2. **Where the code sits.** As in H5: the pure part (record, checks, report) and the page script are the harness's
   (`notebook_authoring`); the module that starts a browser is beside the CLI adapter and joins the import contract
   that keeps production code from the harness (`pyproject.toml`). The harness passes the script to the driver, so
   what is measured lives in one place and the driver reads none of it.
3. **The cell container.** Confirmed on the pinned marimo 0.25.2 before anything keys on it: the app view marks each
   cell's container `data-cell-name` (with `data-cell-id`), outputs sit in `.output-area`, and Markdown math is KaTeX
   (`.katex-display`). `layout_probe.marimo_page_problems()` checks the installed frontend still writes all three
   (a pin bump that moves one fails `tests/test_notebook_layout.py`), and the sandbox test finds every cell by it.
   Cells are matched by position, not name: every anonymous cell is `_`. marimo marks a cell that defines one function
   or class with a `*` round its name and strips it in its own lookups; the record does the same.
4. **Which states are measured.** The first session's: `locked#0` and `released#0` (every held cell released). The
   second locked pass exists so the run check can compare outputs across fresh sessions; measuring its page would
   repeat every finding (`MEASURED_PASSES`). Per-gate states (correct, mutants, junk, free text), every disclosure
   and tab, control extremes, pivotal values, phone width and other palettes are the interaction script of §11.5,
   which needs NA2's commit path and the H8 manifest: not here.
5. **The viewport** is the workbench's notebook frame, 516 x 518 CSS px at one device pixel per CSS pixel (the
   mockup's Teacher lesson state, `scripts/desk_harness/notebook.py` `FRAME_BOX`): where notebooks render, not a
   judgment. Light colour scheme, UTC, en-US.
6. **The only number in the pass/fail checks** is `RENDER_TOLERANCE_PX = 1.0`: `scrollWidth` and `clientWidth` are
   whole pixels rounded separately from the fractional layout, and touching inline fragments can share a fraction of
   a pixel. A candidate fails when it is past its box by more than that.

## How a cell is measured

After the run's state has settled (H5's rule), the page waits until no request has been in flight for the runner's
settle time (0.5 s; a request counts as done once its answer arrived, because marimo's page holds its health check's
body open), its fonts are loaded, its finite animations have finished and two frames are drawn. Then, cell by cell:
scroll it into view (marimo renders lazily inside its own scroll container), wait for quiet again, and run the probe.
Measuring a state may take as long as running it (120 s), enforced on the host side; every wait inside it is bounded
on the host side too. A cell measured on a page that was not quiet, or a measurement that ran out of time, is a
`layout_incomplete` finding (review fix round, below).

The probe walks the cell's flat tree (open shadow roots and slots included: marimo's UI elements and anywidgets
render in shadow DOM) and reports, per cell, candidates past the tolerance with their boxes, never their text:

| Check | Kind | What fails |
|---|---|---|
| `overlap` | `text_overlap` | Two text line fragments (one `Range.getClientRects` rect per line of a text node) of different layout groups intersect on both axes. A fragment is trimmed to its line box when the line height is smaller than the font's box (the half-leading CSS puts outside the line box). A group is the nearest box that is not inline, or is positioned or transformed: text the same inline layout placed is not compared with itself; absolutely placed labels, SVG `text` elements and each KaTeX formula are groups of their own |
| `clipped_text` | `text_clipped` | A text fragment lies past a box that clips its overflow (`hidden`, `clip`), or past the page's top or left edge. A positioned element escapes the boxes between it and its containing block, as CSS has it |
| `overflow` | `content_overflow` | The output area shows text or painted boxes past its edges (each counted only as far as the scrolling or clipping boxes inside the output let it show), or a box inside it that clips holds more than it shows (`scrollWidth > clientWidth`, or the heights) |
| `svg_text` | `svg_text_outside` | SVG text past its `viewBox` (mapped to the screen by the SVG's CTM), or past the SVG's own box |
| `katex_display` | `display_math_cut_off` | A KaTeX display whose ink (glyphs, SVG pieces, rules; not KaTeX's empty struts) is not wholly visible: past its own box across, or past any box round it that scrolls or clips. Math a reader has to scroll to finish counts as cut off (owner rule) |
| `palette` | `off_palette` | An opaque background inside the output whose colour is not one of the page's own: every colour-valued custom property on the page's root and the page background, compared as the engine paints them (8-bit sRGB on a canvas, so `oklch()`, `hsl()` and hex compare alike) |
| `placement` | `narrow_output`, `off_center` | Only once the owner sets the values (below); until then nothing fails and every cell's numbers are reported |
| `measured` | `layout_incomplete` | A completed state was not measured, the page showed other cells than the revision, or a cell had no box |
| `bound` | `stale_layout` | The layout record is of other bytes, pins or schema, or was measured by another probe (its SHA-256 is in the record) |

Text nobody sees is skipped: hidden by `checkVisibility` (display, visibility, opacity, content-visibility) or inside
a clipping box with no area (KaTeX's MathML copy, a collapsed panel). Content inside canvases, images and iframes is
opaque to the DOM and left to layer 2 (the spec's own split).

**Registered exceptions** (`LAYOUT_EXCEPTIONS`, one declarative entry each, like `TOOL_NOTES`: a selector matched
against the candidate's element and every box round it, the checks it covers, and why). A covered candidate is not a
finding; it is listed in the report's `excepted`.

| Entry | Selector | Checks |
|---|---|---|
| `collapsed-details` | `details:not([open]) > :not(summary)` | all but placement |
| `FormulaAnimation-off-stage-steps` | `.formula-animation__slot:not([style*="opacity: 1"])` (the widget writes each step's opacity inline; the current step is 1 and stays checked) | overlap, clipped text, overflow, display math |

In Chromium a closed `<details>` lays out nothing, so its entry never had to cover a candidate here; it is kept
because the spec lists it and another engine or a future marimo may differ.

## The self-test breaks

Every check has two (`tests/test_notebook_layout.py` fails the build when one is missing):

- **A record break** (`SELF_TEST_BREAKS`, like H5's): a measurement with the defect, which the check must fail.
- **A broken cell** in the fixture notebook (`tests/notebook_layout_helpers.py`, `BREAKS`), which the probe must
  measure and the check must fail, in a real browser on a static page shaped like marimo's app view
  (`tests/test_notebook_layout_browser.py`, no sandbox) and end to end through the sandbox and the CLI in both
  measured states (`tests/test_notebook_layout_sandbox.py`).

| Check | Broken cell |
|---|---|
| overlap | two absolutely placed labels on top of each other |
| clipped_text | a long line in a 120 px box with `overflow: hidden` |
| overflow | a 400 px box in a 120 px clipping box; a 40-column table wider than the cell |
| svg_text | a label placed past the right edge of its `viewBox`; a label inside a letterboxed SVG's box but past its viewBox (fix round) |
| katex_display | a 40-term display formula (`mo.md("$$…$$")`); an 8-term one that fits its own 600 px display but not the 200 px scrolling box round it (fix round) |
| palette | a box painted `rgb(255, 0, 255)` |
| placement | an 80 px box, judged only under values the test sets |
| measured, bound | record breaks only (they are about the record) |

The fixture's clean cells (prose, display math that fits, a centred line, a code block wider than the cell in a box
of its own that scrolls, plain HTML, a held reveal) must pass every check, and the FormulaAnimation-shaped cell must
be covered by its exception. One clean cell and the demo sweep caught two harness bugs before landing (below).

## Findings on existing notebooks

Run through `--scope layout` at the measured viewport: the three tracked notebooks, the fixture, and every demo the
H3 catalog indexes (100: marimo's 15 tutorials and 85 wigglystuff API-doc examples; median 9.8 s each, at most
29.8 s). Counts are cells in `locked#0`; the released states repeat them where a notebook has held cells.

| Notebook(s) | Check | What the lint found | Cause | Where it goes |
|---|---|---|---|---|
| Tracked lesson (`LESSON_NOTEBOOK`) | all | clean | | |
| Tracked synthetic notebook, the desk harness's lesson, 8 of marimo's tutorials, the `Hint` example (16 cells) | palette | `mo.ui.slider` paints its track `rgb(226,232,240)` and its range `rgb(43,127,255)` | marimo's slider uses Tailwind's slate-200 and blue-500 as literal colours, which the paper theme's variables (owner decision 13) cannot reach | NBH-14 (open) |
| 18 wigglystuff examples: AnnotationWidget, ColorPicker, CubeWidget, FramePlayer, GamepadWidget, GridDraw, HoverSlider, MidiButton, Paint, Pip, PlaySlider, Slider2D, StateViewer, TangleFunction, TextCompare, ThreeWidget, WebcamCapture, WebkitSpeechToTextWidget | palette | near-white and grey surfaces (`#f9fafb`, `#f3f4f6`, `#f8fafc`, `#e5e7eb`, `#fafafb`, …) and their own blues on the paper page | each widget's stylesheet sets literal colours; the generated theme maps none of the widgets' `--*` hooks (§5.2b) | NBH-14 (open) |
| marimo's `fileformat` tutorial | palette | the code view's active-line gutter `rgb(226,242,255)` | CodeMirror's literal colour | NBH-14 (open) |
| marimo's `layout` tutorial (2 cells) | palette | boxes the notebook paints `orange` itself | the author's own literal colour: the check doing its job | none (an author finding) |
| EsmWidget, ManimWeb examples | palette | the widget's own error panel (`rgb(254,226,226)`) | the widget could not load its code: below | NBH-15 (open) |
| FormulaAnimation, FormulaDAG, ManimWeb, EsmWidget, Excalidraw examples | (record) | requests refused to `cdn.jsdelivr.net` and `esm.sh` | these widgets import KaTeX, Manim or Excalidraw from a CDN at render time; the frame's CSP (and the check's own router) refuse it, so in LearnLoop's frame their math or drawing never renders, and the display-math check has nothing to measure in them | NBH-15 (open) |
| EdgeDraw, ThreeWidget, Treemap examples | overflow | 600 px of widget in a 509 px output area | the widgets' default width is wider than the workbench frame | an author finding (§11.5's presentation default: give widgets a width that fits the cell) |
| Paint example | overflow | a 400 px canvas in a 398 px clipping box | the widget's own box is 2 px narrower than its canvas | upstream widget; recorded |
| marimo's `ui` tutorial (2 cells) | overflow | a `div.relative.overflow-hidden` inside a marimo control holds 28 px of content in 20 px | a marimo control's inner box clips 8 px of its own content; which control was not identified (layer 2's screenshot would show it) | recorded |
| Knob example | overlap | two SVG labels overlap by 2.7 x 1.2 px | the knob's tick labels' glyph boxes touch | recorded (small, real by the definition; layer 2 decides whether it reads) |

No display math was cut off, no SVG text lay past its viewBox and no text was clipped in any of the 100 demos;
marimo's own Markdown math (the `markdown` tutorial) fits the frame. The broken fixture's findings are exactly its
broken cells in both measured states, and its clean cells are clean.

The sweep also ran the run checks on the demos (marimo's tutorials raise on purpose to teach errors): 26 of the
`cell_not_run` findings were the same errors counted again, which is NBH-16, fixed; a recheck of the `dataflow`
tutorial after the fix reports its 10 errors and nothing else.

No generator or kit fix was small enough to make here: the palette findings sit in the theme (the runtime package,
used by the packaged app, which this step leaves alone) or in marimo's and wigglystuff's own stylesheets, and the CDN
imports in wigglystuff's widgets. Both are ledgered with the choice they need.

## The two unset values

`PRESENTATION_SETTINGS` registers both as `keep` values with `value: None`: `narrow_output_px` (an output this many
px or more narrower than its cell is "much narrower") and `off_center_px` (an output whose centre is this many px or
more from the cell's centre is "off-center"). Both are CSS px against the cell's output area at the measured
viewport. Unset, the placement check fails nothing; every report lists each cell's numbers (`placements`) and their
spread (`placement_summary`, split into prose-only cells and the rest), and `layout.txt` prints the spread. Setting a
value is editing its entry; the record names the values it was judged by (`presentation`).

How they are measured: the output's extent is the union of what it shows (text line boxes, painted or bordered boxes,
images, canvases, SVGs, controls, each only as far as the boxes inside the output let it show).
`narrower_by` = output-area width minus that extent's width; `off_center` = half of (left gap minus right gap),
negative when the output sits left.

What they measured, `locked#0`, 240 non-empty cells of the 100 demos (every output area 509 px wide):

| Cells | n | `narrower_by` p10 / p25 / median / p75 / p90 (min, max) | `|off_center|` p10 / p25 / median / p75 / p90 (max) |
|---|---|---|---|
| prose only (Markdown) | 112 | 31 / 36 / 50 / 208 / 358 (29, 469) | 1 / 4 / 10 / 69 / 149 (220) |
| everything else | 128 | 29 / 29 / 29 / 311 / 454 (-91, 502) | 0 / 0 / 0 / 135 / 213 (237) |

What helps the choice:

- **29 px is the floor, not narrowness.** marimo's output area pads its content by about 14.4 px a side, so an output
  that fills the cell measures `narrower_by` 29 (66 of the 128 non-prose cells sit exactly there) and `off_center` 0.
  A value for "much narrower" is read on top of that floor.
- **Narrow outputs are left-aligned outputs.** 128 of the 240 cells sit more than 5 px left of centre and 5 sit right:
  a narrow output in marimo starts at the left edge, so `narrower_by` and `off_center` move together (`off_center` is
  about half of `narrower_by` minus the floor). The tracked notebooks show it: the synthetic notebook's slider is
  379 px narrower and 175 px left; the lesson's commit cell 311 and 141; the desk harness lesson's full-width prose 29
  and 0.
- **Prose is a separate population.** A short Markdown line is "narrow" and left-aligned by nature (median 50, p90
  358). Whether the owner's values apply to prose-only cells, or only to widgets, charts and tables, is part of the
  choice; the report keeps them apart (`prose_only`).
- Negative `narrower_by` is content wider than the cell, already an `overflow` finding.

## How the gate gets a browser

Playwright 1.65.2 is in the `notebook` extra (the pin the desk harness and the NA0.2 gate already used), in
`uv.lock` with its one new dependency (greenlet 3.5.6), in `LICENSES.txt`, and in the notebook pins, so the H3
pin-bump test admits it like marimo and wigglystuff (the lock entry and the licence notice must match). Run records
and layout records now name it among their pins.

Chromium is a separate download. The check looks in `PLAYWRIGHT_BROWSERS_PATH` when set, otherwise in the account's
own Playwright cache (`~/.cache/ms-playwright` of the account in the password database, not `$HOME`'s, because checks
and tests run with an empty HOME). On this machine the cache already held the build Playwright 1.65.2 wants
(`chromium-1255` and `chromium_headless_shell-1255`, Chrome 159.0.8154.6), so nothing was downloaded. Where it is
missing, `--scope layout` exits 2 with the command to install it (`PLAYWRIGHT_BROWSERS_PATH=<dir> uv run --extra
notebook playwright install chromium`), and the browser tests **fail** with the same text rather than skip; without
the extra they skip like every notebook test.

The browser never runs with the account's HOME: each run gets a scratch directory (removed afterwards) holding its
HOME, XDG directories, TMPDIR and profile; the tests use their own temporary directories. The pinned headless shell is
launched by its path, so nothing is written into the browser cache (review fix round). Every HTTP request to another
origin than the session's is aborted and its origin recorded (`refused_origins`), the frame's own CSP refuses the
rest, and WebRTC is removed from every frame (review fix round, which says what that does not cover).

## Found on the way

- **NBH-13 (fixed): the run check called every Markdown-only cell `cell_not_run`.** marimo's kernel renders a cell
  that is only Markdown when the notebook is instantiated and never runs it, so its output arrives with no run
  before it. The first layout run of the fixture reported its prose and math cells as not run, and `--scope run` on
  the same notebook did too (H5's tracked notebooks had no such cell). Receipts now say `rendered`; the due-cells
  check accepts it, and the reproducibility check compares rendered outputs as well. Test in
  `tests/test_notebook_run.py`.
- **Two harness bugs the demo sweep and a clean cell caught before landing.** Cells were first found by name, so
  in a notebook of anonymous cells every `_` was measured as the first one; and wide content in a box of its own
  that scrolls was counted as reaching past the output. Both fixed, each with a test (a page of three `_` cells with
  only the second broken; the clean scrolling code block, which failed before the fix).
- **Playwright's driver left artifacts directories behind** in the test runs' temporary directory (eight, from runs
  I stopped). The driver now starts with the run's own temporary directory, which the run removes; a guard test checks
  a clean run leaves nothing in the caller's. (A clean run did not leak before either, so the guard is not fail-first.)
- **NBH-16 (fixed): errors counted twice.** marimo does not run what reads a cell that raised, and refuses to run a
  cell with an error of its own (a name defined twice, a cycle); the due-cells check reported each such cell as
  `cell_not_run` beside its error. Receipts say `behind_error`, and both cases are left to the errors check.
- **NBH-14 (open): marimo's and wigglystuff's literal colours are off the paper palette** (the table above). The
  owner's choice: map them in the theme (per-component rules, against decision 13's variables-only theme, or the
  widgets' own `--*` hooks where they have them), or register them as layout exceptions. Deadline: before any
  notebook publishes beyond the owner-side path (§11.5's acceptance matrix needs layer 1 clean).
- **NBH-15 (open): five wigglystuff widgets load code from a CDN** (FormulaAnimation, FormulaDAG and ManimWeb from
  `cdn.jsdelivr.net`, EsmWidget's example likewise, Excalidraw from `esm.sh`); in LearnLoop's frame those requests are
  refused, so FormulaAnimation shows no math and the others an error. Fix: serve those modules from the frame's own
  origin (as the theme's fonts are) or keep the widgets out of the authoring roster; their cards should say so until
  then. Deadline: before an authored notebook uses one of them.

## Review fix round (2026-12-05)

An adversarial review (Codex, static reading of the 11 commits) asked for fixes before landing: three blockers, three
majors, one minor. The branch was first merged with origin/main `27164f16ad` (generated vault notes taken from main and
regenerated afterwards). Each fix has fail-first or mutation evidence: a deliberate break of the branch the fix added
(`mutate.py` in the session's scratch: apply one exact change, run the one test, restore), each failing exactly that
test.

| Finding | What was done | Evidence |
|---|---|---|
| **B1** WebRTC is egress the HTTP router never sees | Not a network sandbox: the notebook runtime's sandbox has no network at all and the frame proxy is on host loopback, so putting Chromium in it is not a small change. Instead, enforceably: an init script removes every `RTC*` and `webkitRTC*` global from every frame's document before its own scripts run (`NO_WEBRTC_JS`; top document, `srcdoc`, `data:`, `blob:` and `about:blank` frames all checked), the browser runs behind a dead loopback proxy (`http://127.0.0.1:9`, loopback bypassed), and with `--force-webrtc-ip-handling-policy=disable_non_proxied_udp` | Before: ICE gathering against a STUN and a TURN-over-TCP listener on loopback produced two host candidates and reached both listeners. After: no constructor in any frame, nothing received (`test_no_frame_of_the_page_can_start_webrtc_and_nothing_reaches_a_loopback_listener`, local only). Mutation (init script emptied): the test fails |
| **B2** unsettled measurements passed | Each cell carries its own post-scroll readiness (`settled`: no request in flight for the settle time after the scroll, which rechecks the network that lazy rendering starts, then fonts, finite animations, two frames). A cell measured on a page that was not quiet, or a state whose page never settled, is `layout_incomplete` | Mutation (the new condition disabled): `test_a_cell_or_state_measured_on_a_page_that_was_not_quiet_is_a_layout_gap` fails. In the browser, a page whose font never arrives is measured within its budget and reports `layout_incomplete` |
| **B3** the cap could drop a real finding | The probe gets each exception's selector and checks, and sets covered candidates aside (counted, listed as `excepted`) before its cap of 20; only colours off the page's palette are background candidates | `test_a_real_finding_behind_more_covered_candidates_than_the_cap_is_still_found`: 25 covered FormulaAnimation-step overlaps then one real overlap, and 25 in-palette colours then one off-palette box. Mutations (exception filter off; palette filter off): the test fails for each |
| **M1** no enforced timeout | `settle` is bounded on the host (`asyncio.wait_for`) as well as in the page (a font that never loads held `document.fonts.ready` forever); the whole observation is bounded (`measure_within`, the state budget), a timeout is a measurement error (`layout_incomplete`). Closing the context and stopping the driver are bounded by the runtime's stop timeout (10 s), and on expiry `kill_browser_processes` SIGKILLs this process's descendants whose program is the browser or the driver | `test_a_page_that_never_settles_is_measured_as_unsettled_within_its_budget` and `test_a_measurement_that_never_returns_is_an_error_within_the_hosts_deadline` (a probe that never answers, 2 s deadline). Mutations (host bounds removed from `settle`, from `measure_within`): each test hangs until killed at 120 s. The kill fallback itself was not exercised by a test |
| **M2** launch could write into the account's browser cache | The pinned headless shell is launched by its path (resolved from Playwright's `browsers.json` revision; Linux x86-64), which skips Playwright's host validation, the step that writes `DEPENDENCIES_VALIDATED` when it is missing or over 30 days old. Full Chrome was tried first and rejected: it keeps a singleton socket in TMPDIR, whose path a test's deep temporary directory overflows | One-off check on hard-linked copies of the cache under scratch (the copy's marker unlinked, or replaced by an unlinked 40-day-old file, so nothing could reach the real cache's files): the previous launch added `chromium_headless_shell-1255/DEPENDENCIES_VALIDATED` with the marker absent; the new launch changed no name, size or mtime in the copy with the marker absent or expired. The real cache's marker was unchanged throughout (link count 1, Nov 21). Not a test: it needs the cache on the test's filesystem |
| **M3** breaks that survived removal of their branch | Two breaks that depend on their own branch, in the static page and in the real marimo notebook: `svg_letterbox_break` (a label inside a letterboxed SVG's box but past its viewBox) and `katex_ancestor_break` (display math inside a 600 px display, within a 200 px scrolling box) | Mutations: the viewBox mapping removed, `svg_letterbox_break` is lost while `svg_text_break` is still caught; ancestor scrollports removed, `katex_ancestor_break` is lost (static page and the sandbox's real marimo render) while `katex_display_break` is still caught |
| Minor: the contract protected the wrong direction | A forbidden contract over every LearnLoop root package names `learnloop.cli.notebook_browser`, with `learnloop.cli.notebook -> learnloop.cli.notebook_browser` as its one exception | Mutation: a sidecar handler importing the driver breaks it |

**What B1 does not cover.** The init script is what the regression rests on. It runs in every document Chromium creates
for these pages (all frame kinds tried); a document where Playwright's init scripts do not run would get WebRTC back.
The second layers were measured too and are partial: with the init script removed, this headless build still sent
STUN to a loopback server under the UDP policy flag, and the dead proxy bypasses loopback. External STUN and TURN were
not tried (no real network). The browser can still reach other loopback ports where the frame's CSP allows it (it
allows only the session's own). A network namespace would cover all of it and is the follow-up if the owner wants
one: ledger NBH-17.

### Fix-round verification

Same wrapper, scope and lock as the first round, after merging origin/main `27164f16ad`.

| Command | Result |
|---|---|
| Every `tests/test_notebook_*.py` (17 files, sandbox ones included) with the identity pins, retired config identities, architecture, test layout, effective defaults golden, CLI help snapshot, structure ratchets, `test_plan_first_transport.py` and the public-tip guards, `-n 4` | 854 passed |
| `scripts/affected_tests.py` on the source and test diff against origin/main (195 files; `pyproject.toml`, `uv.lock` and docs left out as in the first round: `pyproject.toml` alone selects the full suite, and its one change here is the import contract, checked by `lint-imports`), two chunks at `-n 4` behind the shared lock | 2167 passed, 3 skipped, 1 xfailed; 3000 passed, 10 skipped, 2 xfailed |
| `ruff check` | All checks passed |
| `lint-imports --no-cache` | 56 kept, 0 broken |
| `scripts/check_gate_partition.py` | landing 36335 + arc_close 66 |
| The four vault validators, after the regeneration | all four exit 0; a second `generate_all.py` run changes nothing |

**Existing assertions changed:** two fixture shapes, not behaviour: the record test's measured cell carries
`settled: True` (a measurement now says whether the page was quiet), and the exceptions test compares
`probe_args()` with the selectors and checks it now passes (the probe applies exceptions itself).

**Rule notes:** exact-pattern multi-line edits were again made with short scripts (the browser module's launch and
wait block, the probe's cap and palette, the helpers' breaks, the record section, the ledger rows), each checked to
match once. The merge's three conflicted generated vault notes were taken from main, then regenerated. The M2
check created and removed hard-linked copies of the browser cache under the worktree's scratch cache directory
(`~/.cache/learnloop-nbh6-tmp`), never writing through a link.

## Not done, not verified

- Layers 2 and 3 (screenshots, the Decider battery, the teaching review) and the interaction script (per-gate
  states, disclosures, tabs, extremes, pivotal values, phone width, other palettes): later H steps and NA2.
- Text against graphics (an edge label on an arrowhead) and anything drawn in a canvas or an image: layer 2, as the
  spec's Nov 20 run found.
- The H8 manifest's `layout` rounds, and the catalog's `render: pending` for example slices, are not filled from a
  layout report yet (H8).
- The demo sweep ran before NBH-16's fix and the last driver change (its layout findings are unaffected: the probe
  did not change after it); only the `dataflow` tutorial was rerun after the fix. The sweep's script is not tracked.
- A browser other than Playwright's Chromium (the app's WebKitGTK) was not measured; layouts can differ by engine.
- The packaged app, the runtime, the proxy and the theme are untouched.

## Verification

Commands ran in the worktree's venv (`uv sync --extra dev --extra mobile --extra tui --extra notebook`), pytest in a
5 GiB scope at `-n 4`, every other Python through an `env -i` wrapper (empty HOME, CODEX_HOME, LEARNLOOP_CONFIG_DIR),
with `DBUS_SESSION_BUS_ADDRESS` and `XDG_RUNTIME_DIR` passed so the sandbox can start its scopes. The browser ran
from Playwright's existing cache with its own scratch HOME and profile; nothing was downloaded.

| Command | Result |
|---|---|
| Every `tests/test_notebook_*.py` (17 files, sandbox ones included) with the identity pins, retired config identities, architecture, test layout, effective defaults golden, CLI help snapshot, structure ratchets, `test_plan_first_transport.py` and the public-tip guards, `-n 4` | 846 passed |
| `scripts/affected_tests.py` on the source and test diff (194 files; `pyproject.toml` and `uv.lock` alone select the full suite, so they were left out of the selection: the lock and the extra are checked by `test_notebook_catalog.py`'s pin-bump test, the import contract by `lint-imports`), two chunks at `-n 4` behind the shared lock | 2162 passed, 3 skipped, 1 xfailed; 2988 passed, 10 skipped, 2 xfailed |
| The three layout files and `test_notebook_run.py` again after the last driver change | 67 passed |
| `ruff check` | All checks passed |
| `lint-imports --no-cache` | 55 kept, 0 broken |
| `scripts/check_gate_partition.py` | landing 36318 + arc_close 66 |
| The four vault validators, after the regeneration | all four exit 0; a second `generate_all.py` run changes nothing |

**Existing assertions changed:** none. `run_record.check_due_cells_ran` now leaves two cases to the errors check and
accepts a rendered Markdown cell (NBH-13, NBH-16); each case has its test, and the H5 break for a due cell that never
ran still fails it. The structure ratchet held (the new modules form no import cycle).

**Fail-first evidence:** NBH-13, the first layout run and `--scope run` on the fixture (`cell_not_run` on its prose
and math cells); NBH-16, the demo sweep (26 findings) and the `dataflow` tutorial before and after; the scrolling
code block, `test_clean_cells_pass_every_check` failing before the extent fix; cells by position, the sweep's
`markdown` tutorial (twenty `_` cells reported with the first one's numbers). The duplicate-name and function-mark
tests were written after their fixes.

**Rule notes:** a few multi-line exact replacements in one file at a time were made with a short script rather than
the Edit tool (the runner's frame threading, the probe's position lookup, the ledger rows), each an exact-pattern
substitution checked to match once. One read-only `git stash list` was run in the worktree while checking state (no
stash was made). Two `Monitor` waits were started and stopped early; one of them would have matched its own command
line with `pgrep -f`, so it was replaced before it decided anything.
