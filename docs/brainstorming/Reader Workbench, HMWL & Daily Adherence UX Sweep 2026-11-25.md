# Reader Workbench, HMWL & Daily Adherence UX Sweep (2026-11-24 – 2026-11-25)

**Date:** 2026-11-24 to 2026-11-25  
**Scope:** Synthesis of HCI/UX research (UIST, CHI, arXiv, Scott Jenson, Notion, Apple HIG/Fluid Interfaces, Marimo, Ink & Switch, and Andy Matuschak’s *How Might We Learn?* + Patreon research notes) grounded against LearnLoop’s current Reader Workbench v1/v2 (`Desks`, `GoalBand`, `PathView`, `ReadingPathMap`), Daily Loop (`TodayScreen`, `apps/learnloop-mobile`), Recognition/Effort (`RE`), Teacher (`TE`), and Knowledge Map (`Terrain`, `Well`, `Strata`), together with owner feedback and finalized directions.

**Repo references consulted during this session:**
- `docs/specs/ux_reader_workbench_v1.md`
- `docs/specs/spec_reader_workbench_v2.md`
- `docs/specs/spec_daily_loop_v1.md`
- `docs/specs/spec_deliverable_curriculum_v1.md`
- `docs/specs/spec_recognition_and_effort_v1.md`
- `docs/specs/spec_learner_input_after_miss_v1.md`
- `docs/specs/spec_project_understanding_v1.md`
- `docs/specs/spec_teacher_v2.md`
- `docs/specs/spec_andymatusnotes.md`
- `docs/ux/research_notes.md`
- `docs/brainstorming/Improving Reader's design.md`
- `docs/brainstorming/Daily Loop Open Questions.md`
- `apps/learnloop-tauri/src/screens/desks/DeskShell.tsx`, `goal/GoalBand.tsx`, `goal/PathView.tsx`
- `apps/learnloop-tauri/src/screens/reader/ReadingPathCard.tsx`, `ReadingPathMap.tsx`, `ComparePointTable.tsx`, `CompareKeep.tsx`
- `apps/learnloop-tauri/src/screens/TodayScreen.tsx`, `KnowledgeMapScreen.tsx`, `KnowledgeWellView.tsx`, `KnowledgeTerrainView.tsx`, `KnowledgeStrataView.tsx`
- `apps/learnloop-mobile/src/App.tsx`
- `src/learnloop/confidence_events.py`, `src/learnloop/field/types.py`

---

## Round 1 — External HCI/UX Research Sweep & Workbench / Adherence Directions

### User Prompt (2026-11-24)
> Conduct some research on UIST, CHI, how Notion approaches there UI/UX, Scott Jensen's Ui/UX desktop interfaces, Apple interface UX research, Marimo, and any other product development/UI UX/human centered interface insight on arxiv that we could leverage to help make Learnloop feel like a better product, specifically across the reader workbench with the Reading Path (but not limited to), how do we increase adherence and daily habit formation for more daily usage, etc. Brainstorm then directions we could augment or change about Learnloop's experience from this research.

### Agent Synthesis & Brainstorm

LearnLoop already has strong foundations (niri-strip desks, continuous overview zoom, inline masked cold checks, a 5-rung help ladder, two-way highlight-to-pad links, and a finite daily plan). Inspecting the current Reader Workbench and Daily Loop surfaces against HCI, product UX, and arXiv research points to **three high-leverage seams**:
1. Making the **Reading Path** reactive and structurally coupled to reading/scratchpad state (rather than a separate static map overlay).
2. Fixing the **"opening LearnLoop" bottleneck** (`Q0` in `Daily Loop Open Questions.md`) using low-friction micro-momentum and ambient entry points without breaking LearnLoop’s calm attention budget.
3. Turning **cross-source sensemaking and AI friction** into structural cognitive scaffolds rather than passive reading aids.

#### 1. Research Synthesis

##### A. UIST / CHI / arXiv: Active Reading, Sensemaking & AI Friction
- **Reading Paths as Argument & Trace Graphs (*Syrup*, *Wistful*, *Sensecape*):**
  - *Syrup* frames reading as aligning an author’s argument, an AI’s interpretation, and the reader’s understanding via a Reading Path over a concept-role graph.
  - *Wistful* captures a reader’s actual traversal across texts as replayable **creative reading traces**, rather than forcing everyone down a pre-baked outline.
  - *Sensecape* (UIST) and *CanvasConvo* (2026) highlight **multilevel semantic zoom** and seamless transitions between *foraging* (scanning across sources) and *sensemaking* (structuring claims).
- **Inline Personalized Provenance (*CiteSee* [CHI], *PaperPlain* [CHI/TOCHI], *Lignin* [UIST 2026]):**
  - *CiteSee* augments inline document references with the reader’s own history (visited, saved, familiar vs. unfamiliar) so prioritization happens *in the margin of the text* rather than in a separate map.
  - *Lignin* replaces flat chat/summaries for multi-document synthesis with **AI-enabled live tables** featuring configurable query columns and per-cell source traceability.
- **Desirable Friction & the AI Assistance Dilemma (*Constrained Highlighting* [CHI], *Self-Regulated Reading* [arXiv Feb 2026], *CSCW 2025*):**
  - *Self-Regulated Reading with AI Support* found students gravitate toward **"reading *through* AI rather than *with* it"**—letting summaries filter what they skip, widening the intention–behavior gap.
  - *Constrained Highlighting* (CHI) showed that putting a small structural constraint on micro-interactions (e.g., capping highlight length) forces deeper comprehension.
  - *StoryEnsemble* (UIST 2025) introduces **forward and backward propagation** across linked stages so updating an understanding downstream propagates constraints back upstream.

##### B. Scott Jenson: Escaping the "2D Windowing Prison" & Designing for Flow
- **Activity-Assembled Workspaces (*Are we really going to use the same Desktop UX forever?*):** Rather than forcing users to manually curate windows and layouts, workspaces should auto-assemble around an *intention*—grouping the relevant sources, clipboard/scratchpad state, and focus targets together, and scaling elements by focus/relevance.
- **Data as Portable "Nouns" (*The Future Needs Files*):** Keep artifacts independent of one screen or workflow so they act as a universal currency across tools and contexts.
- **"Boring is Good" / Paper-Cut Elimination (*Design for Flow*):** Flow breaks from tiny transitional frictions (re-orienting where you left off, switching modes, hunting for the next item), not lack of features.

##### C. Notion: Universal Primitives, Decoupled Views & Video-Game Progression
- **Decoupling Data from Views:** One underlying object model (blocks/databases) rendered simultaneously as a linear outline, a dependency/Kanban board, a table, or a time-blocked calendar (*Notion Calendar*).
- **Progressive Disclosure & Video-Game Progression:** Start on a calm, warm-paper canvas (`#FFFFFF` avoidance, humanist typography, desaturated chrome); reveal power only through contextual triggers (`/` commands, hover handles, `@` links) as user competence grows.

##### D. Apple Interface UX Research: Fluidity & Ambient Attention
- **Fluid Interfaces (WWDC 2018):** 1:1 direct tracking, spring physics, and **interruptibility**—the user can reverse or redirect a gesture mid-transition without waiting for modal animations or state locks.
- **Ambient Attention & Glanceability (*Live Activities / Dynamic Island* & *Liquid Glass* HIG):** Keep ongoing state (progress, next micro-action, active session context) visible at the *periphery* in compact/expanded forms without stealing focus, firing modal alerts, or nagging.

##### E. Marimo: Spreadsheet Reactivity & Stale-State Honesty
- **DAG-Driven Reactivity (Visual Order ≠ Execution Order):** State updates deterministically along dependency edges; you can rearrange blocks visually without creating hidden stale state.
- **Explicit Stale Flags (Lazy Mode):** When an upstream assumption changes, downstream dependent cells visibly flag as *stale* rather than silently becoming wrong or forcing heavy recomputation.
- **Notebook-to-App Continuum:** Seamlessly toggle between full exploratory scaffolding and a clean, distilled presentation artifact.

##### F. CHI / UIST / arXiv: Habit Formation & Daily Adherence
- **Habit Stacking & Micro-Waiting (*Wait-Learning* [Cai et al., CHI '15], *FeedLearn* [Kovacs, CHI]):** Piggybacking 30–90 second learning interactions onto existing high-frequency loops or natural dead-time yielded up to **4× higher exercise completion** than standalone app reminders.
- **Momentum Chaining (*Chain Reactions* [Cai et al., CHI '16]):** Microtask order strongly predicts continuation. Starting a session with an easy, low-friction "warm-up" win creates behavioral momentum into harder cognitive work.
- **Implementation Intentions, Fresh Starts & Lapse Recovery:**
  - *"If [concrete cue/time], then [tiny action]"* beats abstract daily minute goals.
  - **Lapse cascades** happen when a broken streak or daunting backlog triggers guilt ("what-the-hell effect"). Framing returns as clean **Fresh Starts** with tiny re-entry wins preserves long-term adherence.

#### 2. Initial Brainstorm Directions

##### Direction 1: Make the Reading Path a Reactive, Multi-View Instrument
1. **Multi-View Path Switching (Notion Views):** Toggle `PathView` / `ReadingPathMap` between **Spine View**, **Dependency / DAG View** (Marimo + *Syrup*), and **Trace / Timeline View** (*Wistful*).
2. **Marimo-Style "Stale Path" Propagation (*StoryEnsemble* + *Marimo*):** Flag downstream sections when a cold check fails or pad emission names a gap; collapse/dim newly redundant downstream sections when an LO flips `●`.
3. **In-Text *CiteSee* Badges Instead of Switching to the Path:** Quiet inline `○ / ◌ / ●` personal provenance indicators beside cross-references inside passages (`"Theorem 2.4 · ● demonstrated"` vs. `"§2.7 · ○ unread · prerequisite"`).
4. **Constrained "Checkpoint Synthesis" Gate:** Optional 1-sentence / ~15-word ungraded micro-synthesis at the end of *core* Reading Path sections saved straight to the desk’s running pad.

##### Direction 2: Activity-Assembled Desks & Fluid Transitions (Jenson + Apple HIG)
1. **One-Key "Assemble for This Intention" Desks:** Clicking a goal LO or Today reading block auto-materializes `[Primary Section at exact ¶] | [Running Pad pre-seeded with open thread]`; pivoting *Understand → Apply* smoothly morphs the strip.
2. **Interruptible Peek & Detour Stack:** Spring-animated / reversible peek drawers instead of hard context jumps.
3. **Marimo `Working | Distilled` Toggle on Scratchpads:** Hide intermediate noise/drafts to view a clean study sheet.

##### Direction 3: *Lignin*-Style Cross-Source Comparison Tables
- Custom query columns, per-cell regeneration, span provenance back to desk slots, and **persisting live comparison tables as first-class blocks inside Desk Scratchpads**.

##### Direction 4: Solving Daily Adherence & Habit Formation (`Q0`) Without Gamified Clutter
1. **Lower Activation Energy via "Chain Reactions" Warm-Ups:** 60–90 second **Ignition Step** at the start of Today or Desk re-entry (stopping after 90s still counts as an honest micro-session).
2. **Ambient "Live Activity" / Peripheral Continuity:** Wayland/desktop bar showing **one concrete active thread** (never a debt count) + Mobile **"2-Minute Waiting Room"** mode serving only pen-free checks/predictions.
3. **Implementation Intentions & "Next-Session Bookmarking":** Optional one-line *"Handle for Tomorrow"* in the session wrap-up.
4. **Reframe Streaks into "Fresh Starts" + Momentum Windows:** **"Minimum Viable Day"** (1 Ignition Step) + automatic **Fresh-Start Landmarks** after gaps >2 days + **14-day rolling rhythm dot strip**.

---

## Round 2 — Deepening from Andy Matuschak’s *How Might We Learn?* (HMWL)

### User Prompt (2026-11-24)
> Additionally look into Andy Matuchak's How Might we Learn, which was the main inspiration behind the companion design for the workbench and see what we can understand and augment and further glean from it

### Agent Analysis & Additional Directions

LearnLoop’s Reader Workbench v2 (`spec_reader_workbench_v2.md`) already captures the **surface choreography** of HMWL remarkably well: two-pane niri-strip Desks (`source | scratchpad`), floating `c` Companion with diff-style *"View sample implementation"* pad proposals (§8.4), goal-conditioned section callouts and three depth tracks (§12.4–12.5), inline masked cold checks (§12.6), and passive scratchpad emissions (§10.11).

Deeper gaps surfaced by `andymatuschak.org/hmwl/` and `docs/specs/spec_andymatusnotes.md`:

1. **"Fiery Learning" vs. "Syllabus Learning" (Work-First vs. Book-First):**
   - In *Alex’s user journey* (`spec_andymatusnotes.md`), Matuschak contrasts **Syllabus Learning** (finishing a textbook/course) with **Fiery Learning** (a live project that *demands* understanding—like Sam’s BCI pipeline in HMWL).
   - Direction: **Project-Anchored ("Work-First") Desks**, where a live notebook/derivation/project owns the primary slot and `PathView` / Companion pull textbook sections in *backward* on demand when a blocker hits.
2. **"Practice Systems, Not Memory Systems" — Idea-Centric Progression Over Time:**
   - Synthesizing Yeo & Fazio, O’Day, and Sweller (`spec_andymatusnotes.md`): avoid cognitive overload on full problems and rote drills by supporting a **"gentle slope"** with varied surface features—including **Setup-Only / First-Move Only micro-drills with friendly numbers** doable mentally on mobile.
3. **"Motivation Notes" — Autobiographical Anchoring Against *"Who Cares?"*:**
   - Post-answer / recap one-line origin anchors pulled from `companion_exchange_context` or `pad_block_anchors` (*"Origin: you asked about this on Nov 12 while stuck on Exercise 5.14"*), keeping pre-answer cold checks completely blind.
4. ***Incomplete Absorption* vs. *Forgetting* (and Talk-Aloud Friction Reactions):**
   - **1-Tap Metacognitive Friction Chips** after checks (`parroting · fuzzy why · wall of text · already solid`) so hollow passes route directly back to the anchored passage + `c` Companion rather than blindly rescheduling flashcards.
5. **Companion-Backed "Plot / Test *My* Step" Inside Dynamic Media:**
   - Extending §8.4 / §13.1: overlay the learner’s scratchpad expression/parameters onto the ground-truth Show Me / Marimo curve to expose mistakes visually before text hints.
6. **One-Key "Salience Clicker" (`*`) While Reading or Discussing:**
   - Single keystroke (`*` or pen double-tap) capturing *"this felt surprising / important / confusing"* without stopping to write a question or card, surfaced as a tiny shortlist at wrap-up.
7. **Anti-Habituation Dynamic Peripheral Widget:**
   - Rotating peripheral cues (*"unchanging peripheral vision desensitizes"*, `research_notes.md` #L125) rather than static `"N items due"` counters.

---

## Round 3 — Owner Triage, Design Questions, Accumulation Spec & Collated Changes

### User Reactions & Questions (2026-11-25)
- **Approved / Liked:**
  - 90-Second "Ignition Step" Warm-Up: *"This is a great idea."*
  - In-Text *CiteSee* Badges: *"I also like this idea"*
  - Constrained "Checkpoint Synthesis" Gate: *"this one"*
  - One-Key "Assemble for This Intention" Desks: *"this one"*
  - Ambient "Live Activity" / Peripheral Continuity (OS Tray + Mobile Waiting Room): *"this one"*
  - Humane Streaks ("Minimum Viable Day" + Fresh-Start Landmarks + 14-day rhythm): *"this one"*
  - Companion "Test My Step" in Dynamic Media: *"this is also a great idea."*
- **Approved with Specific Questions / Constraints:**
  - Persisting live comparison tables as first-class blocks in Desk Scratchpads: *"and this kernel of the idea of accumulation isntead of vanishing into history traces. Can we finalize a spec for this?"*
  - "Setup / First-Move Only" micro-drills: *"I think this was discussed in some way/specd out by the teacherv2 spec or similar earlier with recognition first steps."*
  - 1-Tap Metacognitive Friction Chips: *"this could also be better granularity than confidense to pass to LLMs as opposed to ordinal 1-5 conf levels, although how that should feed numerically is a bit more messy."*
  - One-Key Salience Clicker (`*`): *"is this better than the saved question/carried question we already have in reader workbenches? Could you help make a collated list of all the changes"*
  - Autobiographical "Why You Cared" Motivation Anchors: *"this should be good for user authored cards or cards connected to a goal, but definitely keep it optional"*

### Agent Answers, Accumulation Spec & Collated Roadmap

#### 1. Answers Grounded in Current Specs & Code
- **Q1 (*Setup / First-Move Only* vs. existing specs):**
  - `docs/specs/spec_recognition_and_effort_v1.md` already specs **RE3 ("Spot it")** (1-minute uncued reps: *"The key idea, and what in the problem points to it"* + near-miss variants) and **RE4 ("the cue map")**.
  - *Setup / First-Move Only* goes one operational step further (writing boundary conditions / setup / first symbolic line with friendly numbers without solving). Best implemented as a **second prompt template inside RE3**, reusing RE3’s uncued serving, surplus exercise supply, and dose curve.
- **Q2 (*Metacognitive Friction Chips* vs. `1–5` Confidence & `LI`):**
  - Currently in `src/learnloop/confidence_events.py` (`TE0`) and `src/learnloop/field/types.py`, `answer_confidence` (`1–5`) feeds numeric calibration (`ANSWER_CONFIDENCE_PROBABILITY`) and is rendered as plain-text events for LLMs. `spec_learner_input_after_miss_v1.md` (`LI`) fires only on misses (`< 0.8`).
  - **Clean separation (no messy numeric hacks):** Keep FSRS/numeric math untouched; store discrete chips (`parroting | fuzzy_why | wall_of_text | already_solid`) as tier-2 `attempt_reactions` alongside `LI`’s `learner_stated_reasons`; feed them in words to `TE0`/`EP` LLM contexts (e.g., *"answered right, marked: `parroting`"*) and use `parroting`/`fuzzy_why` in the UI to open a 1-click return bridge to the anchored passage + `c` Companion.
- **Q3 (*Salience Clicker (`*`)* vs. `carried_questions`):**
  - `spec_reader_workbench_v2.md` §10.12 already has `carried_questions` (requires an articulated question ending in `?` or menu action `Carry`, surfaces beside related passages via `◌`, informs router as `propensity_kind='none'`).
  - Do **not** build a second competing queue. Make `*` (or pen double-tap) a **zero-typing pre-funnel into `carried_questions` and Scratchpads**: `*` logs a quiet `salience` annotation on the span/timestamp/exchange line, which appears in Desk Drain (`alt+shift+q`) / Wrap-Up as 1-key promotion (`[c] carry as question` / `[p] lift to pad` / `[space] leave quiet`). Ignored marks decay silently with zero debt.
- **Q4 (*Autobiographical "Why You Cared" Anchors*):**
  - Scoped strictly to **learner-authored cards or goal-linked items**, **post-answer only** (preserving pre-answer cold blindness), and **optional** (toggled/collapsed via `why I saved this ▸`).

#### 2. Draft Spec: Accumulating Knowledge Artifacts in Scratchpads (`compare_table` & `Working | Distilled`)
Extends `spec_reader_workbench_v2.md` (§10.4, §10.7, §10.11, §15.1) and unifies `ComparePointTable.tsx` (`CA4`) + `CompareKeep.tsx` (`RW4d`):
- **New Pad Block Kind `compare_table`:**
  - **Entry points:** `Move to pad ⇄` from `CompareWindow`, `/Insert comparison table` in a pad, or Companion `Save comparison to pad`.
  - **Gutter & three-voice provenance:** Gutter `⇄` (amber edge when learner-edited). Row headers (`◇`/`›`), source columns (`§` verbatim quote + `ContentRef`/`span_id` + 1-line model reading), and editable learner column (`› you` via `LiveMarkdownEditor`, append-only `pad_block_versions` via `supersedes_id`).
- **Living Accumulation Across Weeks:**
  - `+ book`: append a new source column to an existing `compare_table` block without overwriting prior columns or learner takes.
  - `+ point`: add a new query row; populates only the new row asynchronously.
  - Per-cell refresh (`↻`): regenerates only that `(point, source)` cell.
  - Anchor sync (`pad_block_anchors`): writes rows for every cited `(extraction_id, span_id)` so books show `⇄` margin links back to the accumulated table and **cold checks (§12.6) automatically veil relevant cells**.
- **Evidence & Emission (§10.11 / §14):** Only learner-authored `› you` cells and learner row prompts (`provenance: 'learner'`) emit to `learner_text_gaps` (`pad_text`). Never grades or certifies.
- **Per-Pad `Working | Distilled` Toggle:** Display-only toggle hiding superseded drafts, `◇` proposals, and scratch noise in `Distilled` mode so accumulated pads double as clean synthesis sheets.

#### 3. Collated Change List (12 Initial Items)
- **Workstream A (Daily Adherence / Q0):**
  1. 90-second "Ignition Step" warm-up
  2. Ambient peripheral continuity (Desktop/Wayland bar showing 1 active thread + Mobile "2-Minute Waiting Room" mode)
  3. Humane streaks ("Minimum Viable Day" + Fresh-Start landmarks + 14-day rolling rhythm dot strip)
- **Workstream B (Reading Path & Desk Fluidity):**
  4. In-text *CiteSee* provenance badges (`○ / ◌ / ●` beside cross-references)
  5. One-key "Assemble for This Intention" Desks
  6. Optional 1-sentence "Checkpoint Synthesis" gate
  7. Accumulating Scratchpads (`compare_table` block + `Working | Distilled` view)
  8. Zero-typing Salience Clicker (`*`) feeding `carried_questions` / Desk Drain
- **Workstream C (Practice, Diagnostics & Companion):**
  9. "Setup / First-Move Only" micro-drills (extending RE3)
  10. 1-tap Metacognitive Friction Chips (`parroting · fuzzy_why · wall_of_text · already_solid`)
  11. Companion "Test My Step" overlay in Show Me / Marimo figures
  12. Optional post-answer autobiographical "Why You Cared" anchors (goal-linked / user-authored only)

---

## Round 4 — User-Chosen Desk Posture: Syllabus vs. Quest (`Work-first` / Fiery Learning)

### User Note (2026-11-25)
> [On "Fiery Learning vs. Syllabus Learning (Work-First vs. Book-First)"]
> I think this can be a user decided preference. Fiery learning sounds more like how the quest conditioned workbench should look/feel like

### Agent Design Alignment
- `spec_deliverable_curriculum_v1.md` currently turns *every* deliverable (`Goal.intent_sentence`, including Quests) into a **book-first curated reading path**.
- Making posture a **user-chosen preference per Goal or per Desk**—**Syllabus (`Source-first`)** vs. **Quest (`Work-first` / Fiery)**—keeps structured textbook progression intact when wanted while enabling true HMWL project-driven work:
  - **Primary Slot (Left):** Live Work Artifact (Marimo implementation notebook, derivation/problem pad, reproduction checklist, or repo-linked pad).
  - **Secondary Slot (Right):** Collapsed until triggered, or holds the exact blocking theorem, paper figure, or `compare_table`.
  - **`GoalBand`:** Blocker & Milestone tracker (`○ / ◌ / ●` capabilities) instead of chapter reading pace.
  - **`PathView` (`p`):** **Backward / pull-based dependency lens** indexed from the active blocker in the work artifact (*"Blocking this step: §5.4 (unread) · §2.7 (● demonstrated, skip)"*).
  - **Companion (`c`):** HMWL *"Guidance in Action"* reading active notebook cells / pad steps alongside the library, proposing diffs, and generating organic Quest-origin *Motivation Anchors*.

---

## Round 5 — High-ROI Additions, Thinking Move Journeys & Transparent Concept Map Progress

### Agent High-ROI Proposals (from remaining research context)
1. **1-Tap Spoken "Explain-Back" Blocks (Desktop + Mobile)** — 30–60s voice explanation transcribed locally into a `spoken` learner block; zero-typing evening/mobile Checkpoint Synthesis + optional explicit submission as `teach_back`.
2. **Marimo-Style "Stale Downstream Block" Cues Inside Pads** — `↻ upstream changed` gutter cue on blocks/figures/`compare_table`s referencing an edited upstream `pad_block_versions` block.
3. **Personal "Thinking Move" Lenses / Workflows (*ThinkFlow*, CHI 2026)** — Lightweight `/` study lenses and learned personal investigation sequences.
4. **Portable Export of `Distilled` Pads with `learnloop://` Deep Links** — Clean Markdown/Org export back into the user’s open-file ecosystem (Jenson’s *The Future Needs Files* + Matuschak’s *OS-Level Memory Systems*), complementing `tend` ingestion.
5. **Intrinsic Progress Proof: "Unlocked Capabilities" Ledger** — Showing `◌ → ●` flips and concrete unassisted capabilities gained rather than vanity counts.

### User Feedback & Focus Requests (2026-11-25)
- **Spoken "Explain-Back" Blocks:** *"Love this idea. This could be in addition to teach-back items too."*
- **Marimo-Style "Stale Downstream Block" Cues:** *"This is a good backend format thats good too."*
- **Personal "Thinking Move" Lenses (*ThinkFlow*):** *"this is interesting and should be thought about more deeply on what user journeys would be and feel like."*
- **Unlocked Capabilities / Transparent Progress:** *"this is an excellent idea we should look into more--making progress feel transparent. perhaps something similar over the concpet map also would feel nice."*

### Deep Dive 1 — User Journeys & Feel for "Thinking Move" Lenses (*ThinkFlow*)
To avoid turning thinking into rigid Notion-form filling, lenses adapt to the object in front of you and emerge from repeated behavior:
- **Journey A — Mid-Proof Invocation (`/dissect-proof`):** Drops 3 lightweight, skippable sequential micro-cells anchored to the theorem span (*1. Assumptions & Regime → 2. Smallest Concrete Case / $n=2$ Marimo sanity check → 3. Core Move in one sentence*), compiling cleanly into `Distilled` mode.
- **Journey B — *ThinkFlow* Pattern Extraction:** LearnLoop notices a repeated 3-step sequence across 4 proofs (*Notation map → Compare assumptions → Boundary check*) and quietly offers once in Desk Wrap-Up (`alt+shift+q`): *"Save this sequence as `/my-proof-check`?"*
- **Journey C — Quest Lens (`/paper-to-code`):** Seeds a minimal 4-stage Quest scaffold (`Inputs/Shapes → Equations → Numerical Sanity Check → Known Failure Modes`); `c` Companion knows which stage is active and lands answers straight into the matching section.

### Deep Dive 2 — Transparent Progress & Capabilities Over the Knowledge Map
Building on `KnowledgeMapScreen.tsx`’s three existing views (`KnowledgeTerrainView`, `KnowledgeWellView`, `KnowledgeStrataView`) while keeping all graph-honesty invariants intact:
1. **Calm Top Strip ("What Moved to `●` Recently"):**
   - Single-line summary above the map (`Since Mon Nov 18 · moved to ● on your own: piecewise CDF, Bayes factorization, Nyquist bound · 2 pending cold checks ◌`); clicking any item latches and centers that facet on the map.
2. **Scope & Delta Filters (`Whole Library | Active Goal/Quest` + `Last 7d | Last 30d`):**
   - Scope dims non-goal facets so a Quest/Syllabus goal reads clearly (`5 ● · 2 ◌ · 1 ○`).
   - Delta renders a **faint before-depth ghost ring** (reusing `KnowledgeWellView`’s `readyGhost` visual grammar) showing where basins sat 7/30 days ago vs. today, plus a crisp double ring on newly flipped `◌ → ●` anchor beads.
3. **"Capability Receipts" in `FacetInspector`:**
   - Top timeline showing *how and when* the node was earned (*"Nov 18 `◌` worked with help on Exercise 5.14 → Nov 24 `●` demonstrated cold"*) with clickable deep links straight back to the originating pad/attempt/teach-back and Quest question.
4. **Milestone Ticks on `KnowledgeStrataView`:**
   - Subtle markers on LO rows for `●` cold-check graduations and `◈` teach-back / spoken explain-back completions alongside existing amber frontier crossings.

### Alignment Notes on Spoken Explain-Back & Stale Block Backend
- **Spoken Explain-Back + `teach_back`:** One `spoken` recording pipeline serves both passive `pad_text` synthesis and explicit §10.9 submission as `teach_back` (`start_teach_back` / `submit_teach_back_turn`), keeping unsubmitted voice notes strictly tier-2.
- **Stale Downstream Blocks:** Optional `depends_on_block_ids` / extracted anchor refs inside `pad_block_versions.payload_json` enable cheap, deterministic `↻ upstream changed` gutter cues on append-only writes with zero automatic mutation.

---

## Round 6 — Deepened HCI/UX & Habit Science Sweep (UIST/CHI/arXiv, Matuschak Working Notes, Scott Jenson, Notion, Apple HIG/ML-HCI, Marimo)

### User Prompt (2026-11-25)
> Conduct some research on UIST, CHI, how Notion approaches there UI/UX, Scott Jensen's Ui/UX desktop interfaces, Andy Matuchak's notes, Apple interface UX research, Marimo, and any other product development/UI UX/human centered interface insight on arxiv that we could leverage to help make Learnloop feel like a better product, specifically across the reader workbench with the Reading Path (but not limited to), how do we increase adherence and daily habit formation for more daily usage, etc. Brainstorm then directions we could augment or change about Learnloop's experience from this research.

### Grounding Observation From Current Reading Path Code
Inspecting `PathView.tsx` and `ReadingPathMap.tsx` alongside `spec_reader_workbench_v2.md` and `spec_daily_loop_v1.md` exposes three concrete structural seams not yet addressed in Rounds 1–5:
1. **Modal trapping of the Reading Path:** Both `PathView` (`p`) and `ReadingPathMap` (`p`) are currently full-viewport modal dialogs (`role="dialog" className="ovl gpath"`). A learner cannot see the path and the text/pad simultaneously, and due cold checks inside `PathView` currently punt the user out with `"Open Today to answer on your own"` instead of launching the inline masked check in place.
2. **Per-passage reading friction in technical sources:** Navigating dense math/ML books and papers still breaks flow over *notational amnesia* (forgetting what a symbol introduced 30 pages ago means), jumping away for prerequisite lemmas, comparing two distant parts of the *same* source without burning the second desk slot, and skimming `sup`/`optional` sections.
3. **The inverted Dual-Process trap in daily adherence (`Q0` / `Q15`):** Most study apps accidentally put heavy System-2 friction at the *door* (deciding what to study, configuring session params, confronting due counts or low in-session FSRS accuracy) while letting System-1 cruise passively *inside* reading and AI chat.

---

### 1. Additional Research Findings (Extending Rounds 1–5)

#### A. UIST / CHI / arXiv: Reading Instruments, Spatial Coupling & Cognitive Forcing
- **Just-in-Time Reading Scaffolds (*ScholarPhi* [CHI], *Fluid Documents* [Zellweger et al., CHI/UIST], *Scim* [CHI]):**
  - *ScholarPhi* (AI2 Semantic Reader) eliminates notational lookup breaks by surfacing **position-sensitive symbol and term definitions** right at the cursor, resolved to where the symbol was defined earlier in the document.
  - *Fluid Documents* pioneered **in-place interline glosses**: expanding a prerequisite definition, rationale, or proof lemma inline by gently reflowing surrounding text instead of forcing a modal dialog or page jump.
  - *Scim* uses **faceted structural highlighting** (definitions, main claims, key assumptions, limitations, results) so readers can intelligently skim secondary sections in under a minute instead of either slogging linearly or skipping blindly.
- **Same-Document Squeezing & Prose-to-Data Coupling (*LiquidText* [Tashman & Edwards, CHI], *Elastic Documents* [Badam et al., TVCG], *Information Collage* [arXiv 2026]):**
  - *LiquidText* lets readers **pinch/collapse intervening irrelevant paragraphs** so two distant parts of the *same* document (e.g., Theorem 2.4 and its proof step 35 pages later) sit adjacent in one pane, plus spatial excerpt pulling with live provenance ("InkLinks").
  - *Elastic Documents* tightly couples prose references to adjacent data visualizations/tables: hovering or selecting a mathematical regime or claim dynamically highlights/filters the linked curve or cell.
- **Library-Grounded Contextualization & Cross-Domain Bridging (*PaperWeaver* [CHI 2024], *Synergi* [UIST], *Threddy* [UIST], *DiscipLink* [UIST], *LitPivot* [UIST 2026], *AVTALER* [arXiv]):**
  - *PaperWeaver* contextualizes new unread texts explicitly **against what the user already knows in their personal library**, cutting cold-start orientation time.
  - *DiscipLink* scaffolds cross-disciplinary reading by translating unfamiliar terminology and assumptions back to the reader’s home domain.
  - *LitPivot* dynamically positions and critiques a reader’s own emerging idea against the surrounding literature landscape; *Threddy* / *Synergi* organize cross-paper clips into persistent thematic threads; *AVTALER* aligns parallel text corpora into comparable columns.
- **Metacognitive Overhead & Cognitive Forcing (*Tankelevitch et al.* [CHI 2024], *Buçinca et al.* [CSCW], *Irec* [arXiv 2025/2026]):**
  - *Tankelevitch et al.* (*"The Metacognitive Demands and Opportunities of Generative AI"*, CHI 2024) distinguish **procedural metacognitive tax** (deciding *when* to ask AI, *how* to prompt it, and *how* to steer tools) from productive **epistemic metacognition** (checking whether you actually understand). Good AI UX minimizes procedural prompting tax while preserving epistemic checking.
  - *Buçinca et al.* show that **Cognitive Forcing Functions (CFFs)**—such as asking for a brief human hypothesis/prediction *before* displaying an AI explanation, or gating explanations behind explicit on-demand pulls—substantially reduce System-1 overreliance on AI where passive explanations fail.

#### B. Andy Matuschak’s Working Notes (`notes.andymatuschak.org`) — Beyond HMWL
- **Timeful Texts (`andymatuschak.org`):** Traditional texts are "stuck on the page"—a one-shot encounter. *Timeful texts* carry an **authored time dimension** across days and weeks: returning to a section doesn’t just repeat the first read, it unfolds deeper contrast/transfer questions conditioned on what you read *since* then.
- **Stacked Sliding Panes (`?stackedNotes`):** As you follow links or prerequisite detours, parent notes compress into vertical titled spines along the left edge so spatial lineage stays visible and reversible with zero modal amnesia.
- **"Ruthlessly Minimize Elements Which Provoke a Sigh" (`zPiRwRHQxGfF9Zej765PB8M`, `z7eDbmw9aUV7FCYYVstUQz4`):**
  - *SRS makes memory feel worse than it is:* because spaced repetition concentrates items right at the forgetting cliff, **in-session accuracy is far lower than true ~95% library mastery**, subtly conditioning dread before opening the app.
  - *Structural remedies from his notes:*
    1. **Exponential-backoff "Not right now" skip valve (`zCajfeVzLxpqtCzvF7jXVVy`, `zJ5Yzvba2729XKXivBBZ91J`):** Recasts pruning/deferring as low-stakes `"not right now"` rather than guilt-ridden failure or permanent deletion.
    2. **Micro-6-second prompts & "welcome exhalation" sets (`zCfJ4TfWWa24aKoRS7dpNc5`, `zK3NFrSoD22JaVYdBe5CbmE`):** Weighty prompts create a pre-decision tax ("should I even attempt this?"); light review bookends keep sessions feeling brisk.
    3. **No orphan prompts (`z3uFvLFRt8ognrjd6ADZMJc`) & Trusted inbox draining (`zGKqPvetpYbvbXmPmuuvfx8`):** Users trust a capture/reading queue that gracefully drops or expires 90% of noise as long as the vital 10% surface cleanly.
- **Programming Attention Over Evergreen Notes (`zB92WZZ5baBHKZPPbWMbYEv`):** Make one coarse daily commitment ("give the system 10 minutes") and let algorithmic scheduling direct attention not only to flashcards, but to **spaced revisiting and sharpening of your own Evergreen/Distilled notes and open questions**.

#### C. Scott Jenson: Spatial Edge-Widgets, Accumulators & Game-Loop Onboarding
- **Dynamic Edge-Shrunk Widgets (Spatial Desktop Prototypes):** Out-of-focus windows dynamically scale down into live, glanceable edge widgets instead of disappearing behind opaque slivers or modal switches—keeping spatial memory intact.
- **Staging / Clipboard Accumulators & Just-in-Time Controls:** Persistent lightweight accumulators let you collect fragments while foraging across multiple documents before assembling them into a synthesis artifact, avoiding static toolbar clutter.
- **Game-Loop Onboarding & "Fast AI Requires Slow Thinking" (`jenson.org/games/`, `jenson.org`):**
  - Apps dump their whole toolbox on day one and assume constant user skill; games say **"Start here first"** and reveal one mechanic only at the exact moment it solves an active problem.
  - Avoid the *"Timmy Trap"* (flashy chat overlays that create administrative chores); AI should quietly do boring background infrastructure (linking symbols, staging comparisons, checking steps) to buy *human* slow-thinking room.

#### D. Notion: Side Peek Ergonomics, Atomic "Turn Into", Synced Blocks & Tactile Speed
- **Side Peek vs. Center Peek vs. Full-Page Promotion:** Side Peek opens a linked item smoothly beside its parent outline/database so navigation never destroys parent spatial context.
- **Atomic Block Polymorphism ("Turn Into") & Synced Blocks:** Any block mutates in place (`note → question → compare_table row → practice prompt → marimo test`) without copy-paste friction, and canonical blocks can be **transcluded/synced** across multiple workspaces so edits propagate cleanly.
- **Zero-Chrome Hover Affordances & Optimistic Paper Speed:** Controls remain invisible until pointer/focus proximity; instant optimistic local rendering makes thinking feel physically coupled to the canvas.

#### E. Apple Interface UX Research & HIG: Modality Discipline, Calming Rings & Intent Perception
- **Strict Modality Discipline (Apple HIG — Modality):** Modality is reserved strictly for self-contained, critical decisions—**never for navigation or reference lookup**. A modal Reading Path (`PathView` / `ReadingPathMap`) violates modality discipline by blocking the very text it is supposed to guide.
- **Apple Health / Fitness Habit Craft (Calm Rings, Pause Days & Rolling Trends):**
  - **Multi-Arc Daily Balance (Move / Exercise / Stand):** Instead of one brittle binary counter, three calm arcs reward showing up *and* balanced effort.
  - **Non-Punitive "Pause Rings" (watchOS 11 / iOS 18):** Explicitly accommodates travel, rest days, or crunch weeks without shattering continuity—directly reconciling `Q15` (keeping the streak while eliminating the "what-the-hell" drop-off).
  - **Long-Horizon Trend Arrows (28d / 90d):** Celebrates upward trajectory rather than punishing a single missed day.
- **In-Place Intelligence & Active Intent Perception (Apple Intelligence Writing Tools; Apple ML-HCI *UI-JEPA*, *Misty* [CHI]):** AI acts as a low-latency, in-place transformation grounded in onscreen activity rather than a separate chatbot destination.

#### F. Marimo: Asymmetric Dataflow Minimap, Reactive Prose-Widgets, Ephemeral Scratchpad & Code Folding
- **Asymmetric Upstream/Downstream Minimap Tracing:** Clicking any cell highlights *upstream* (exact prerequisites feeding it) separately from *downstream* (everything affected or unlocked by it)—turning a flat linear list into a live dependency compass.
- **Reactive UI Controls Coupled to Live Markdown (`mo.ui.slider`, `mo.ui.table`):** Scrubbing a parameter updates both the visualization *and* live numeric/symbolic statements embedded in explanatory prose.
- **Ephemeral Probing & Visual-Order Independence:** Because execution follows the DAG rather than vertical layout, key conclusions can sit at the top while derivations fold underneath (`Cmd+H` code hiding: *"read the intuition, inspect the machinery on demand"*), and quick experiments don't pollute committed notes.

#### G. Behavioral HCI & Habit Architecture (*Stawarz et al.* CHI '15, *Pinder et al.* TOCHI '18)
- **Beyond Self-Tracking & Time Reminders (*Stawarz et al.*, CHI 2015):** Time-based push notifications and self-tracking counters build *reminder-dependence*, not automatic habits—when notifications stop or get muted, adherence collapses. Lasting habits attach to **stable event/contextual cues** (*"after morning coffee"*, *"when closing a paper PDF"*, *"first laptop unlock"*).
- **Dual-Process Habit Alteration (*Pinder et al.*, TOCHI 2018):**
  - **System 1 (Automaticity)** should govern *initiation* (zero choices at the door, instant cue → 60s Ignition Step).
  - **System 2 (Deliberation)** should govern *deep engagement inside the session* via light Cognitive Forcing Functions.

---

### 2. New Brainstorm Directions for LearnLoop (Augmenting Rounds 1–5)

#### Cluster A — Making the Reading Path & Reader Workbench Feel Effortless and Alive

1. **De-Modalize the Reading Path into a Dockable Side-Peek Rail + Matuschak Stacked Detour Spines (Apple HIG Modality + Notion Side Peek + Matuschak `?stackedNotes`)**
   - **Problem today:** `PathView.tsx` and `ReadingPathMap.tsx` open as full-screen modal dialogs (`role="dialog"`), hiding your active book/pad, and due cold checks inside `PathView` tell you *"Open Today to answer on your own"*.
   - **Direction:**
     - Make `p` toggle a **dockable left-edge Reading Path rail / niri slot** (with a one-key expand to full-width overview) that tracks your live scroll position and highlights the current LO/section without blocking the text.
     - Clicking a due cold check inside the Reading Path **launches the inline masked check right on the active desk**—never punting you to `TodayScreen`.
     - When taking a prerequisite detour (`Open beside` / clicking a `Background` row), compress the parent source into a **Matuschak stacked vertical spine** along the left edge (showing book/section title + `●/◌/○` dot) so one click or `alt+h` snaps you straight back with zero lost spatial context.

2. **Asymmetric Reading Path Tracing: "What Blocks This?" vs. "What Does This Unlock?" (Marimo Dataflow Minimap)**
   - Clicking or holding a modifier on any LO row in `PathView` toggles Marimo-style asymmetric dependency highlighting:
     - **Upstream ("Blocking this"):** dims unrelated rows and isolates only the 2–3 undemonstrated prerequisite sections needed right now.
     - **Downstream ("Unlocked by this"):** illuminates every goal LO, exercise, and Quest milestone that opens up once this node flips `●`.
   - Turns the Reading Path from a passive syllabus checklist into a live strategic compass (especially powerful in Round 4’s **Quest / Work-First** posture).

3. ***ScholarPhi* Position-Sensitive Symbol Glosses + *Fluid Documents* In-Place Interline Peek**
   - **Symbol/Notation Hover:** Hovering or pressing a quick key on any symbol ($\Sigma$, $D_{\text{KL}}$, $\nabla_\theta J$) or technical term shows a tiny, position-sensitive gloss pulled from where it was first defined earlier in the *same* book or your library—paired with your personal readiness dot (`○/◌/●`).
   - **Fluid In-Place Expansion:** Instead of forcing a detour or hiding `"Why this section?"` inside `<details>` in `ReadingPathMap`, allow expanding a cited lemma, prerequisite definition, or rationale **inline between paragraphs** (gently reflowing the prose) and collapsing it back with `Esc`.

4. ***PaperWeaver* "Bridge to What You Already Know" Headers + *Scim* Faceted Skimming Overlay**
   - **Personalized Entry Bridge:** At the top of a newly opened Reading Path section, display a calm 1–2 line bridge grounded in your own demonstrated `●` LOs (*"Same variational trick as Bishop §10.1 (`●` Nov 11), minus the mean-field assumption; only §4.2 introduces a new step"*).
   - ***Scim* Faceted Skim Toggle (`s` on `sup`/`optional` sections):** Softly tints only *Definitions*, *Main Claims*, *Key Assumptions*, and *Limitations/Counterexamples* so a reader can harvest a supplementary or alternate explanation in 45 seconds without linear reading fatigue.

5. ***LiquidText* Same-Source "Pin Excerpt / Fold Gap" + *Elastic* Prose-to-Figure Coupling**
   - **Same-Book Pin Strip:** While reading a long proof that refers back to Theorem 2.1 or Equation (14) six pages earlier, let the learner **pin a frozen excerpt strip** (or collapse intervening paragraphs) at the top of the source pane—solving same-source comparison without consuming the second desk slot.
   - **Elastic Prose ↔ Figure / Marimo Coupling:** Hovering a mathematical condition or regime in a source or pad highlights the matching region/curve in the adjacent `Show Me` / Marimo window; scrubbing a Marimo slider updates live inline numeric readouts in the pad prose.

6. **Timeful Reading Paths (Matuschak *Timeful Texts* + `Q5` Pre-Questions)**
   - Give Reading Path sections an explicit **multi-pass temporal arc** rather than treating them as static once marked `Read`:
     - **Pass 1 (Pre-Read / First Contact):** Optional 2–3 lightweight pre-questions (`Daily Loop Open Questions.md` `Q5`) + *PaperWeaver* bridge + optional 1-sentence Checkpoint Synthesis.
     - **Pass 2 (Days/Weeks Later on Re-Entry):** Surfaces **contrast & transfer prompts** linking the section to material you read *after* it, with your own earlier highlights/pad blocks dimmed as retrieval cues.

7. **Atomic "Turn Into", Synced Concept Blocks & Ephemeral Marimo Scratchpad Cell (Notion + Marimo)**
   - **In-Place Polymorphism (`Turn Into`):** Any pad block transforms in place (`quote → carried_question → compare_table row → practice prompt → marimo test cell`) without copy-paste or screen switching.
   - **Synced / Transcluded Blocks:** Reference a canonical `Distilled` definition or derivation block across multiple Desks (e.g., Linear Algebra desk + ML Quest desk) with single-source-of-truth updates and clear provenance.
   - **Ephemeral Sandbox Cell (`alt+shift+x`):** A transient Marimo/math scratch popover for 30-second sanity checks (`n=2` test, gradient check, algebra verification) that vanishes cleanly unless explicitly promoted (`[p] keep in pad`), plus **Marimo-style `Cmd+H` block folding** (collapse long derivations/code into a 1-line claim with a `✓ verified` badge).

---

#### Cluster B — Daily Adherence, Habit Architecture & "Zero-Sigh" Psychology (`Q0` & `Q15`)

8. **Invert the Dual-Process Trap: System-1 Initiation, System-2 Depth (*Pinder et al.* + *Buçinca et al.*)**
   - **At the Door (System 1 — Zero-Decision Launch):** Opening LearnLoop lands directly on a single, pre-warmed **Resume / Ignition Surface** (either your last active Desk thread or today’s 60-second Ignition Step). Eliminate every upfront administrative choice (no sliders, no queue-triage wall, no backlog numbers).
   - **Inside the Work (System 2 — Gentle Cognitive Forcing Functions):** Before the Companion (`c`) reveals an explanation or hint rung, optionally invite a 1-line hunch (*"Your quick prediction before I show it? · Enter to skip"*); keep masked cold checks strictly blind; preserve Checkpoint Synthesis.

9. **Event-Based Contextual Habit Cues Instead of Time Alarms (*Stawarz et al.*, CHI '15)**
   - Replace naggy time-of-day reminders with **event-anchored cues** tied to routines the learner already performs:
     - **Workflow Transition Hooks (Desktop / OS Tray):** Quietly offer a 1-click micro-prompt when closing a PDF reader/browser paper tab or ending a coding block (*"Drop a 1-line takeaway from this paper or run a 60s check?"*).
     - **Learner-Named Ritual Cue:** Let the user write one concrete anchor (*"Right after morning coffee"* / *"Before shutting the laptop"*), reflected calmly in the desktop/mobile ambient widget rather than a nagging push notification.

10. **The "Zero-Sigh" Session Audit & True-Retention Framing (Matuschak `zPiRwRHQxGfF9Zej765PB8M` & `z7eDbmw9aUV7FCYYVstUQz4`)**
    - Counteract the psychological trap where FSRS’s edge-of-forgetting selection makes daily sessions *feel* like constant failure:
      1. **Whole-Library Retention Context at Wrap-Up:** Pair today’s session with honest macro stability (*"Today targeted your hardest 9% — across your active library, ~92% of concepts remain solid"*).
      2. **Guilt-Free `"Not Right Now"` Exponential-Backoff Valve:** One-key defer distinct from miss/retire; any prompt deferred 3× automatically surfaces a quiet maintenance offer (*"Skipped 3× — rewrite, attach to a Goal/Passage, or retire?"*) to eliminate sigh-inducing orphan prompts.
      3. **Peak-End "Welcome Exhalation" Bookends:** Open with a 60s Ignition win and close with a crisp, fast consolidation or newly flipped `●` capability receipt so the emotional memory of closing LearnLoop is light and energizing.

11. **Apple-Style "Calm Daily Rings" + Explicit Streak Pause + Rolling Trends (Humane `Q15` / `P5`)**
    - Honors the owner’s decision to **keep the streak** (`Q15` / `P5`) while removing streak brittleness:
      - **3-Arc Calm Daily Ring** on Today / Tray: *Show Up (Ignition)* · *Active Recall* · *Reading / Synthesis*. Closing the inner *Show Up* arc (even 60–90s) honestly counts for the streak.
      - **Explicit "Pause / Rest Day" Mode (Apple watchOS 11 pattern):** Mark travel, deadlines, or rest days without shattering momentum or fabricating fake streak freezes.
      - **28-Day Rolling Trend Arrows:** Quiet directional indicators (*unassisted cold checks ↑ · active goals steady*) rewarding multi-week compounding over perfection.

12. **Ethical Zeigarnik "Cliffhanger Handles" + Spaced Attention Over Evergreen Pads (Matuschak `zB92WZZ5baBHKZPPbWMbYEv`)**
    - **Curiosity Handle at Session End:** One optional line (*"Tomorrow’s cliffhanger: check why the Hessian loses PSD when $\lambda < 0$"*) rendered as the welcoming headline on tomorrow’s launch—using the Zeigarnik effect as curiosity pull instead of backlog guilt.
    - **Programmed Attention Beyond Flashcards:** Occasionally weave a 90-second *"Revisit & sharpen"* block on a 2-week-old `Distilled` pad block or open `carried_question` into Today’s finite plan so your workbench feels like a living research partner that remembers your evolving thoughts.

---

#### Cluster C — Product Craft, Progressive Discovery & Cognitive Calm

13. **Video-Game Progressive Discovery & Lowering Procedural AI Tax (Scott Jenson `jenson.org/games/` + *Tankelevitch et al.* CHI '24)**
    - **Just-in-Time Mechanic Whispers:** Instead of exposing every v2 shortcut (`alt+h/l/j/k/o/,/.`, `c`, `p`, `*`, ink gestures) on day one, surface a single non-blocking footer whisper *only when behavior signals the need* (e.g., panning back and forth between two windows 3× → `"Tip: alt+, pairs two windows in one slot"`; asking the Companion about notation twice → `"Tip: hover any symbol for an inline definition"`).
    - **Situation-Specific Cognitive Verbs in Split Right-Click:** Cut procedural prompting overhead by filling the top promoted rows of the split right-click with concrete epistemic moves tailored to the selected span (*"Test $n=1$ edge case"*, *"Compare assumptions with Theorem 2.3"*, *"First-move setup only"*).

14. **Cross-Source Staging / Clip Accumulator Rail (Scott Jenson + *Information Collage* + *Threddy*)**
    - A lightweight transient clip tray along the desk edge lets a learner collect spans, equations, and figures across 3–4 sources in a single pass and drop the whole batch directly into a `compare_table` or synthesis pad—eliminating repetitive slot-to-slot ping-pong during literature foraging.

15. **Perceived-Latency & Optimistic Tactility Budget (Notion Craft + Apple Fluid Interfaces)**
    - Treat **<100ms perceived latency** on desk pans, path rail toggles, symbol gloss lookups, and pad edits as an adherence invariant: render local structure and cached annotations optimistically while AI/sidecar enrichments settle softly in the gutter—eliminating the micro-sighs that quietly kill daily opening habits.

---

## Round 7 — Deep Dive: UI Choreography, User Journeys, `FormulaDAG` & Learner Emission Contracts

### User Note (2026-11-25)
> [On *ScholarPhi* symbol/notation hover glosses (`L(q) → defined eq. (10.3), sign: +ELBO`)]
> this could be like Marimo/wigglystuff's FormulaDAG. Append this deep dive into the brainstorm. I love every feature, so draft a spec where we can get all of these features and changes implemented.

### Architectural Invariant Across All Clusters
Passive reading telemetry (hovers, peeks, skims, pins, FormulaDAG expansions) stays strictly behind the **salience firewall** (`interaction_events` / `proposal_labels`—never certification, readiness, or FSRS). The emission breakthrough comes from two mechanisms working together:
1. **Isolating friction types** (e.g., notation amnesia vs. true prerequisite gap vs. prompt quality) for Companion, Teacher, and diagnostic context.
2. **Naturally eliciting short, uncopied learner-authored words** (1-line pre-reveal hunches, cliffhanger handles, Pass-2 contrast syntheses, `Turn Into` questions, `Distilled` revisions) that feed `learner_text_gaps` (`READABLE_SOURCE_KINDS` / `NON_SERVING_SOURCE_KINDS` in `diagnosis/text_gaps/contract.py`) with far cleaner signal than highlights or blank chat boxes.

---

### 1. In-Text Flow Instruments (+ Marimo / `wigglystuff` `FormulaDAG`)

#### What It Looks & Feels Like
Everything stays anchored inside the source pane on paper tokens—no modal popups, no tab switching:
- ***ScholarPhi* Symbol Glosses + `FormulaDAG` Interactive Equation Lineage (`wigglystuff` / Marimo):**
  - **Level 1 (Hover — 0-click gloss):** Hovering a KaTeX symbol like $\mathcal{L}(q)$ or $\Sigma_k$ flashes a whisper-small marginal pill: `L(q) · ELBO (sign: +ELBO) · defined eq. (10.3) · ● demonstrated · [expand DAG] [jump]`.
  - **Level 2 (Click / `expand DAG` — `FormulaDAG` view):** Opens an interactive, paper-styled **FormulaDAG** card inline beneath the equation (inspired by Vincent Warmerdam’s `wigglystuff.FormulaDAG` in Marimo): base formulas sit at the top row and dependent expressions cascade downward by depth, linking $\mathcal{L}(q) \leftarrow \mathbb{E}_q[\ln p(X, Z)] - \mathbb{E}_q[\ln q(Z)] \leftarrow \text{eq. (10.3)} \leftarrow \text{KL}(q \| p)$ with each node tagged by its source equation anchor and personal readiness dot (`○ / ◌ / ●`). Clicking any node highlights its upstream dependencies, previews its definition inline, or jumps straight to its defining span. Inside Marimo notebooks and Teacher lessons, the same `FormulaDAG` widget can render live reactive variable bindings alongside the symbolic DAG.
- ***Fluid Documents* Inline Lemma Peeks:** Clicking an inline cross-reference (`by Lemma 4.2` or `Why this section?`) gently splits the line below the current paragraph and slides open a paper-tinted inset card showing the theorem statement or prerequisite summary (with `○ / ◌ / ●`). Pressing `Esc` collapses the paragraph back seamlessly.
- ***PaperWeaver* "Bridge to What You Already Know" Header:** At the top of an unread Reading Path section sits a calm, 2-line banner grounded in demonstrated `●` history (*"Builds on your `●` SVD decomposition (Strang §7.1, Nov 12) and `●` Lagrange multipliers. Only the nuclear-norm relaxation in §3.2 is new."*).
- ***Scim* Faceted Skim Mode (`s`):** On `sup` / `optional` sections, pressing `s` softly tints only four structural layers—**Definitions**, **Core Claims**, **Assumptions**, and **Limits/Counterexamples**—dimming narrative glue to ~45% opacity.
- ***LiquidText* Same-Book Pin Strip:** Selecting Theorem 2.4 or Eq. (14) and clicking `Pin to top` docks a compact 3–4 line frozen strip at the top of the *same* source window (consuming zero extra desk slots) while scrolling 8 pages ahead through its proof.
- ***Timeful* Multi-Pass Reading Paths:** Pass 1 shows optional pre-questions (`Q5`) + *PaperWeaver* bridge; revisiting days later switches the quiet header to **Pass 2 (Contrast & Transfer)**, surfacing a cross-section prompt tying this chapter to what you read *after* it, with earlier pad lines subtly dimmed as retrieval cues.

#### Example User Journey (*Bishop §10.1 Variational Inference*)
1. Open §10.1 → ***PaperWeaver* bridge** orients you in 8 seconds against your demonstrated `●` EM derivation.
2. Page 3 hits $\mathcal{L}(q)$. Hover shows `defined eq. (10.3), sign: +ELBO`. Clicking `[expand DAG]` unfolds a compact ***FormulaDAG*** showing how $\ln p(X) = \mathcal{L}(q) + \mathrm{KL}(q \| p)$ decomposes into the entropy and expected joint terms—every node clickable to its source equation and readiness state.
3. Pin Eq. (10.3) to the top of the source pane (***LiquidText* strip**) and scroll through the coordinate-ascent proof.
4. Click `Appendix B Lemma` → ***Fluid* inline peek** unfolds 4 lines right under the paragraph; press `c` with the peek in context to ask one sharp question; press `Esc` to collapse.
5. Tap `s` (***Scim* skim**) on an optional application section to audit its 3 assumptions in 30 seconds.
6. Four days later (after reading §10.2), returning to §10.1 surfaces a ***Timeful* Pass-2** contrast prompt connecting §10.1’s mean-field assumption to §10.2’s overlapping Gaussian components.

#### Learner Experience & Emission Contract

| Instrument | Experience Gain | Emissions & Data (Respecting §14 Salience Firewall) |
|---|---|---|
| ***ScholarPhi* Gloss + `FormulaDAG`** | Kills notational amnesia; reveals multi-step equation lineage without scrolling or losing context. | Logs `symbol_gloss_lookup` & `formula_dag_node_inspect` (`interaction_events` + `companion_exchange_context`). When `c` follows a symbol/DAG lookup, Companion & `learner_text_gaps` cleanly separate `wording_or_notation` friction from conceptual `misconception` or `missing_prerequisite`. |
| ***Fluid* Inline Peeks** | Eliminates modal detour whiplash for prerequisite lemmas. | Distinguishes self-resolved lookup (peeked briefly → closed) from blocking gap (peeked → summoned Companion / opened full source) in `interaction_events` / `proposal_labels`. |
| ***PaperWeaver* Bridge** | Anchors new sections onto demonstrated `●` models. | Clicking a cited `●` bridge concept logs a soft *fragile-prerequisite* check cue for Companion/Teacher context (never a cold-check penalty). |
| ***Scim* Faceted Skim** | Replaces guilt-ridden skipping or slow linear slogging on `sup` sections. | Separates `skim_mode` traversal from deep reading in AD’s discrete reading events (`interaction_events`). |
| ***LiquidText* Pin Strip** | Verifies long proofs against earlier equations without losing the second desk slot. | Records co-attention pairs `(pinned_span_id, active_span_id)` in `companion_exchange_context` so `c` sees both ends of the proof. |
| ***Timeful* Pass 2** | Turns static books into spaced cross-chapter synthesis. | Learner Pass-2 contrast responses emit high-order cross-section `pad_text` / `reader_formative` (`learner_text_gaps`), surfacing transfer misconceptions invisible on Pass 1. |

---

### 2. Inverting the Dual-Process Habit Trap (`Q0` / `Q15`)

#### What It Looks & Feels Like
Flips the usual study-app failure mode (System-2 friction at the door, System-1 drift inside):
- **Zero-Decision System-1 Launch (60s Ignition):** Opening LearnLoop lands on one calm paper card showing yesterday’s **Zeigarnik cliffhanger** and a single `Enter` action (**Start 60s warm-up**: RE3 micro-check or instant resume to exact Desk paragraph). Zero forms, zero queue walls, zero backlog counts.
- **Gentle System-2 CFF Inside Companion:** Summoning `c` on a stuck step offers a 1-line optional pre-reveal hunch box (*"Quick hunch first? · Enter to skip"*), turning passive reading into active hypothesis testing.
- **Event-Based Contextual Cues:** Learner names a real anchor (*"Right after morning coffee"* / *"When closing a paper PDF"*); desktop tray whispers one active thread on workflow transitions instead of time-based alarms.
- **Apple-Style 3-Arc Calm Daily Rings + Explicit Pause/Rest Day + 28d Trends:** Three calm arcs (*Show Up · Active Recall · Reading/Synthesis*) beside the kept streak (`Q15`/`P5`). Explicit **Pause / Rest Day** mode honors travel/crunch/rest honestly without streak-cliff guilt; quiet 28-day directional arrows celebrate compounding.
- **"Zero-Sigh" Wrap-Up & `"Not Right Now"` Backoff Valve:** One-key `d` (*not right now*) defers with exponential backoff (distinct from miss/retire) and auto-flags prompts skipped 3× for rewrite/linking/retirement. Wrap-up pairs hard-edge session accuracy with honest **whole-library stability** (*"Today targeted your hardest 8% — across your active library, ~91% of concepts remain solid"*), a 1-line **Cliffhanger Handle**, and periodic 90s **Evergreen Pad Revisits**.

#### Learner Experience & Emission Contract

| Mechanism | Experience Gain | Emissions & Data |
|---|---|---|
| **Companion CFF 1-Line Hunch** | Shifts AI from passive lecture to active belief-testing (*Buçinca et al.*). | **High-purity prior-belief emissions** into `learner_text_gaps` (`tutor_question` / `pad_text`): replaces vague *"explain eq 10.4"* queries with explicit learner beliefs so the context model + Decider diagnose exact `misconception`s on turn 1. |
| **Zero-Decision System-1 Launch + Event Cues** | Breaks `Q0` opening friction; converts weekend cramming into daily micro-attendance. | Produces denser, lower-variance FSRS spacing data and `attempt_duration` calibrations; logs cue-to-start conversion (`interaction_events`). |
| **`"Not Right Now"` 3× Backoff Valve** | Removes sigh-inducing prompts without punitive fail grades. | Cleanly separates **Tier-1 forgetting** from **prompt-quality / orphan defects** (`proposal_labels` / item maintenance queue). |
| **Explicit Pause / Rest Days** | Preserves streak continuity (`Q15`) without the "what-the-hell" drop-off. | Separates intentional hiatus from silent friction churn in adherence metrics and `reentry_summary.py`. |
| **Zeigarnik Cliffhanger + Evergreen Revisit** | Curiosity pull on return; living Distilled notes. | Cliffhangers emit learner intent (`carried_questions` / `router_learner_preferences`, `propensity_kind='none'`); revising 2-week-old `Distilled` blocks emits longitudinal belief-revision diffs (`pad_block_versions.supersedes_id`). |

---

### 3. Workbench Craft

#### What It Looks & Feels Like
- **Atomic Block `Turn Into`:** Gutter or `/turn` mutates any block in place (`rough note → carried_question → compare_table row → practice prompt → marimo test cell`), preserving `pad_block_anchors` and `supersedes_id`.
- **Synced / Transcluded Concept Blocks Across Desks:** `@sync` embeds a live reference (`☍ synced · 2 desks`) to a canonical `Distilled` block across Desks with append-only version history and zero copy-paste drift.
- **Ephemeral Marimo Sandbox Popover (`alt+shift+x`) + `Cmd+H` Derivation Folding:** Transient local Python/SymPy/NumPy check beside the cursor that vanishes on `Esc` unless promoted (`p` *Keep in pad*); `Cmd+H` folds long derivations/code behind a 1-line claim (`✓ verified numerically for n=2..50`).
- **Cross-Source Clip Accumulator Rail (`a`):** Thin collapsible edge tray collecting spans/equations across multiple desk slots (`3 clips staged`) for 1-click drop into a `compare_table` or synthesis pad.
- **Just-in-Time Mechanic Whispers:** One-time, non-blocking footer whispers triggered only when behavior signals friction (e.g., rapid slot oscillation → `"Tip: alt+, pairs two windows in one slot"`).

#### Learner Experience & Emission Contract

| Craft Element | Experience Gain | Emissions & Data |
|---|---|---|
| **Atomic `Turn Into`** | Zero copy-paste friction as raw confusion sharpens into a question or practice item. | Preserves full causal lineage (`pad_block_versions.supersedes_id` + `pad_block_anchors`) from raw `pad_text` → `carried_question` → learner-authored card → `●` mastery. |
| **Synced Concept Blocks** | One evolving mental model across Desks. | Reveals **cross-domain transfer edges** (e.g., Probability theorem synced into an RL Quest Desk), enriching Companion/Teacher analogies with the learner’s real projects. |
| **Ephemeral Sandbox + `Cmd+H` Folding** | Encourages quick empirical sanity checks while keeping pads essay-clean. | Promoted checks emit `pad_text` + concrete parameter regimes/counterexamples Companion & Teacher can cite later. |
| **Clip Accumulator Rail** | Eliminates slot-juggling fatigue across 3–4 papers. | Produces explicit learner-curated multi-source comparison groups (`pad_block_anchors` sharing one `compare_table`), far higher precision than raw embedding pairs. |
| **Just-in-Time Whispers** | Effortless progressive mastery of v2 shortcuts. | Logs UI friction hotspots & whisper adoption (`interaction_events` / `proposal_labels`) to validate ergonomic improvements empirically. |

---

## Formal Implementation Spec
All features across Rounds 1–7 are unified and specified for staged implementation in `docs/specs/spec_reader_workbench_v3_and_daily_adherence.md`.

## Next Candidate Specs (When Ready to Formalize)
1. **Unified Implementation Spec (Drafted):** `docs/specs/spec_reader_workbench_v3_and_daily_adherence.md` — consolidates Workbench v3 (`PathView` de-modalization, `FormulaDAG` + In-Text Flow Instruments, `compare_table` + `Working | Distilled`, `Syllabus vs. Quest`, `spoken` explain-back, stale cues, `/lens` journeys, `Turn Into`/synced blocks/sandbox/accumulator), Knowledge Map Transparency, and Daily Adherence (`Q0`/`Q15` System-1 Ignition, CFF hunches, Calm Daily Rings + Pause Days, Zero-Sigh valves, `RE3 Setup-Only`, `attempt_reactions`, `Motivation Anchors`).
