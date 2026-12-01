# Reader Workbench v3, In-Text Flow Instruments, Knowledge Map Transparency & Daily Adherence (`WB3`)

**Status:** draft v1, 2026-11-25 (rebased onto `origin/main` `3953686be9`). Grounded at migration head `276` → `277_wb3_reader_workbench_v3_and_adherence.sql` and `LATEST_ALGORITHM_VERSION` `mvp-0.77` (main's probe router fixes) → `WB3_ALGORITHM_VERSION = "mvp-0.78"`. Built on `spec_reader_workbench_v2.md`, `spec_daily_loop_v1.md`, `spec_deliverable_curriculum_v1.md`, `spec_recognition_and_effort_v1.md`, `spec_learner_input_after_miss_v1.md`, `spec_reader_show_me_figures_v1.md`, and `docs/brainstorming/Reader Workbench, HMWL & Daily Adherence UX Sweep 2026-11-25.md` (Rounds 1–7).

**What this is.** The unified build specification for all features synthesized and approved across Rounds 1–7 of `docs/brainstorming/Reader Workbench, HMWL & Daily Adherence UX Sweep 2026-11-25.md`. It builds directly on top of the landed Reader Workbench v2 (`spec_reader_workbench_v2.md`, migrations `262–272`), Daily Loop v1 (`spec_daily_loop_v1.md`), Deliverable Curriculum (`spec_deliverable_curriculum_v1.md`), Recognition & Effort (`spec_recognition_and_effort_v1.md`), Learner Input After Miss (`spec_learner_input_after_miss_v1.md`), Show Me Figures (`spec_reader_show_me_figures_v1.md`), and Mobile Frontend v2 (`spec_mobile_frontend_v2.md`).

**Citation convention.** Python paths are relative to `src/` (`learnloop/…`), sidecar handlers to `src/learnloop_sidecar/handlers/` (written `H:`), desktop frontend paths to `apps/learnloop-tauri/src/` (written `F:`), and phone frontend paths to `apps/learnloop-mobile/src/` (written `M:`).

---

## 0. The Design on One Page

Five cohesive workstreams upgrade LearnLoop across the Reader Workbench, Knowledge Map, and Daily Loop without breaking any standing evidence, blindness, or calm-attention invariants:

1. **Reading Path De-Modalization & Goal Posture (`RP` — §2):**
   - Convert `PathView` and `ReadingPathMap` from full-viewport modal dialogs (`role="dialog"`) into a **dockable non-modal Side-Peek rail / niri slot** (`p`) with 1-key full expand (`shift+p`), live scroll sync, and **direct inline masked cold-check launch** (never punting to `Today`).
   - Add **Matuschak stacked vertical detour spines** when branching into prerequisites, **Marimo asymmetric upstream/downstream dependency tracing** (*"What blocks this?"* / *"What does this unlock?"*), ***Timeful* multi-pass Reading Paths** (Pass 1 pre-questions → Pass 2 contrast/transfer), **user-chosen Desk/Goal posture** (`Syllabus · Source-first` vs. `Quest · Work-first / Fiery`), and **One-Key "Assemble for This Intention" Desks**.

2. **In-Text Flow Instruments & `FormulaDAG` (`FI` — §3):**
   - Eliminate technical reading breaks inside `ScopedSource.tsx` and Marimo lessons: ***ScholarPhi* position-sensitive symbol/notation hover glosses** escalating on click into a **`wigglystuff` / Marimo-style interactive `FormulaDAG`** equation dependency graph; ***Fluid Documents* inline interline lemma peeks**; ***CiteSee* inline `○ / ◌ / ●` personal provenance badges**; ***PaperWeaver* `"Bridge to what you already know (●)"`** section headers; ***Scim* faceted structural skim mode (`s`)** for `sup`/`optional` sections; ***LiquidText* same-book pin strip**; ***Elastic* prose ↔ Show Me / Marimo figure coupling**; and an optional 1-sentence **Checkpoint Synthesis** gate at the end of core sections.

3. **Accumulating Scratchpads & Workbench Craft (`WC` — §4):**
   - Turn Desk Scratchpads (`PadStackWindow.tsx`) into living, accumulating knowledge instruments: first-class **`compare_table` blocks** (`Move to pad ⇄`, `+ book`, `+ point`, per-cell `↻`, `pad_block_anchors` sync + cold-check veiling); per-pad **`Working | Distilled` toggle** + portable Markdown/Org export with `learnloop://` deep links; Marimo-style **`depends_on_block_ids` stale downstream gutter cues** (`↻ upstream changed`); 1-tap **`spoken` Explain-Back blocks** (Desktop + Mobile, feeding `pad_text` + optional explicit `teach_back` submission); zero-typing **Salience Clicker (`*`)** pre-funneling into `carried_questions` / Desk Drain; **Atomic `Turn Into`** block polymorphism; **Synced / Transcluded blocks** across Desks; **Ephemeral Marimo Sandbox popover (`alt+shift+x`)** + **`alt+f` derivation/code folding**; **Cross-Source Clip Accumulator rail (`a`)**; **Thinking Move `/lens` journeys** (*ThinkFlow* — `/dissect-proof`, `/paper-to-code`, learned personal sequences); and **Scott Jenson Just-in-Time Mechanic Whispers**.

4. **Transparent Progress Over the Knowledge Map (`KM` — §5):**
   - Augment `KnowledgeMapScreen.tsx` (`Terrain`, `Well`, `Strata`) with a calm **`Recently Moved to ●` top strip**, **`Whole Library | Active Goal/Quest` & `Delta (7d | 30d)` before-depth ghost rings**, **`FacetInspector` Capability Receipts** timeline with deep links back to the originating pad/attempt/teach-back, **`Strata` `●` graduation & `◈` teach-back/spoken ticks**, and **Marimo asymmetric upstream/downstream highlight**.

5. **Daily Adherence, Habit Architecture & Practice Craft (`DA` — §6):**
   - Invert the Dual-Process trap (`Q0` / `Q15`): **Zero-decision System-1 launch** straight into yesterday’s **Zeigarnik Cliffhanger Handle** + a **60–90s `Ignition Step`** warm-up (honest Minimum Viable Day); **gentle System-2 Cognitive Forcing Function (CFF)** inside Companion `c` (optional 1-line pre-reveal hunch); **event-based contextual cues** + **Desktop/Wayland single-thread ambient indicator** + **Mobile `2-Minute Waiting Room` mode**; **Apple-style 3-arc Calm Daily Rings + Explicit `Pause / Rest Day` mode + 28-day Trend Arrows + 14-day rolling rhythm + Fresh-Start landmarks** (preserving `Q15`/`P5` streak); **"Zero-Sigh" whole-library retention wrap-up** + **`"not right now"` (`d`) exponential-backoff 3× prompt-triage valve** + **Peak-End bookends**; periodic **90s Spaced Evergreen `Distilled` pad revisits**; **`RE3 Setup-Only / First-Move Only`** micro-drill template; **1-tap Metacognitive Friction Chips** (`attempt_reactions`: `parroting · fuzzy_why · wall_of_text · already_solid`); **Companion `"Test My Step"` overlay** in Show Me / Marimo figures; and optional post-answer autobiographical **`Motivation Anchors`** (user-authored / goal-linked only).

---

## 1. Standing Rules & Non-Negotiable Invariants

Every stage in this spec obeys the standing rules from `spec_reader_workbench_v2.md` §1.1, `spec_daily_loop_v1.md` §2, and `CLAUDE.md`:

1. **Four-Tier Evidence & Salience Firewall (§7):**
   - **Tier 1 (Certification / Mastery / FSRS / Readiness):** ONLY cold check administrations (`Today` or `surface: reader_inline`), explicit submitted pad blocks (`pad_block_submissions`), and formal practice attempts.
   - **Tier 2 (`learner_text_gaps` — `READABLE_SOURCE_KINDS` & `NON_SERVING_SOURCE_KINDS`):** Learner-authored words (`pad_text`, `spoken` transcripts, `compare_table` `› you` cells, Pass-2 contrast notes, Companion pre-reveal hunches) name hypotheses, prerequisites, and misconceptions for Companion, Teacher, and routing context. **Never** bring checks forward, count for placement, or certify.
   - **Tier 2b (`carried_questions` / `router_learner_preferences`, `propensity_kind='none'`):** Explicit learner intent (salience promotions, Zeigarnik cliffhangers, synced cross-desk links) steers offers without polluting evidence.
   - **Tier 3 (Interaction & Proposal Telemetry):** Hovers, FormulaDAG clicks, Fluid peeks, Scim skims, pin pairs, mechanic whispers, and `"not right now"` deferrals stay strictly behind the **salience firewall** (`interaction_events` / `proposal_labels`).
2. **Only the Grader Is Blind (`L10`):** Companion pre-reveal hunches, `attempt_reactions` friction chips, `Motivation Anchors`, pad blocks, and flow telemetry **never** enter the grader prompt or grading path.
3. **Calm Attention Budget:** No numeric debt counters as badges, no pulsing animations, no modal nag walls. Ambient surfaces show **one active thread**, never `"N items due"`.
4. **Replay Determinism (`L5`):** Rebuild and replay make **zero** model, audio-transcription, or embedding calls. Extracted symbol definitions, FormulaDAG graphs, Scim structural facets, PaperWeaver bridges, and spoken transcripts are persisted inputs (`RAW_LEDGER` / `RECEIPT` / `WORKFLOW`).
5. **Spend Controls (`L7`):** Every paid LLM step uses `learnloop/ai/spend.py` (caps, `--dry-run`, resumable jobs, `judgment_ledger` receipts).
6. **Algorithm Successors Only When Persisted Serving/Emission Meaning Changes:** Display-only and pure-UX workbench stages require **no** algorithm tag or kill switch (owner rule, Nov 16). Only the 3 stages that alter persisted emission or serving semantics (`WB3-4`, `WB3-7`, `WB3-8`) register successor tags under `docs/algorithm-change-playbook.md` (with `tests/test_upgrades.py` and `tests/test_identity_pins.py` updated in the same landing commit).
7. **Sidecar Mutex & <100ms Perceived Latency:** Because `src-tauri/src/sidecar.rs:43-45` serializes JSON-RPC behind one response mutex, all LLM-backed computations (FormulaDAG extraction, PaperWeaver bridges, Scim tagging, compare-table cell fills, spoken transcription) run as background polled jobs (`learnloop_sidecar/polled_jobs.py`) or cached reads; local UI actions (rail toggle, pin strip, symbol gloss cache hit, pad edits, `Turn Into`, folding) render optimistically in **<100ms**.
8. **Public Repo Hygiene (`S0`):** Zero personal vault data, book pages, or audio recordings in tracked fixtures. Every tracked migration head update follows `CLAUDE.md`’s backup-API procedure (`fixtures/migration_head/state.sqlite` in rollback mode).

---

## 2. Workstream 1 — Reading Path De-Modalization & Goal Posture (`RP`)

### 2.1 Non-Modal Side-Peek Rail & Inline Check Launch (`RP1`)
**Current code:** `F:screens/desks/goal/PathView.tsx:87` and `F:screens/reader/ReadingPathMap.tsx:53` render as full-viewport `role="dialog" className="ovl gpath"` overlays; `PathView.tsx:173` tells learners `"Open Today to answer on your own"` on due cold checks.

**Specification:**
- **Dockable Left Rail (`p`):** Pressing `p` in `READING` scope toggles a non-modal left-edge Side-Peek rail (`width: clamp(280px, 28vw, 380px)`) beside the active niri slot (or inserts a pinnable `kind: "reading_path"` window into the desk strip when the learner clicks `Dock as slot`). Pressing `shift+p` expands the rail to the full 2-column overview layout (`PathView` / `ReadingPathMap` full view) and back.
- **Live Scroll Sync:** As `ScopedSource.tsx` updates the active `span_id`, the docked rail highlights the corresponding LO/section (`aria-current="location"`) and softly scrolls it into view without stealing focus.
- **Direct Inline Cold-Check Launch:** Replace `"Open Today to answer on your own"` in `PathView.tsx:173` with an interactive button **`Answer cold check here`** that navigates/scrolls to the LO’s anchored passage (or opens it beside if not visible) and immediately invokes the existing `check.start` inline masked check flow (`H:inline_checks.py`, `mvp-0.69`), sharing the exact administration lock with `Today`.
- **View Mode Switcher inside the Rail:** Three compact tabs at the top of the rail (persisted in `desk_windows.view_json`):
  1. `Spine` (default): ordered LOs / sections (existing list, compact for rail width).
  2. `DAG`: topological prerequisite-to-goal graph (mini vertical DAG).
  3. `Trace`: chronological trail of sections/excerpts the learner actually traversed (*Wistful* reading trace, derived from `interaction_events` + `reader_seen_spans`).

### 2.2 Matuschak Stacked Detour Spines (`RP2`)
- When the learner clicks a `Background` / prerequisite link or `Open beside` from a source/path, the parent source slot may optionally compress into a **36px vertical paper spine** pinned to the left edge of the viewport (showing rotated book/section title, `○ / ◌ / ●` dot, and current page/¶).
- Clicking any stacked spine (or pressing `alt+h`) smoothly slides focus back to that parent at its exact scroll anchor (`desk_windows.view_json`), preserving spatial lineage up to 4 stacked spines deep (older ones fold into the existing shelf strip).

### 2.3 Marimo Asymmetric Path Tracing (`RP3`)
- Hovering with `Alt` or clicking the compact `↑ / ↓` trace toggle on any LO row in `PathView` activates **asymmetric dependency highlighting** (reusing the prerequisite graph from `deliverable_scope_*` and `lo_prerequisites`):
  - **Upstream (`↑ What blocks this?`):** dims unrelated rows to 30% opacity and highlights only the undemonstrated (`○` / `◌`) upstream prerequisite LOs and their primary unread sections.
  - **Downstream (`↓ What does this unlock?`):** highlights all downstream goal LOs, exercises, and Quest milestones that depend on this LO.
- Pressing `Esc` or clicking the active row clears the filter immediately.

### 2.4 *Timeful* Multi-Pass Reading Paths (`RP4`)
- Each Reading Path section tracks its pass state in `reading_path_section_passes` (derived/workflow, §8):
  - **Pass 1 (First Contact):** Optional 2–3 lightweight **pre-questions** (`Daily Loop Open Questions.md` `Q5`, never treated as taught mastery; answers emit `reader_formative` only) + *PaperWeaver* bridge (§3.3) + optional 1-sentence Checkpoint Synthesis (§3.6).
  - **Pass 2 (Contrast & Transfer — unlocked ≥3 days after Pass 1 *and* after ≥1 downstream/sibling section is read):** Returning to the section renders a quiet paper strip: `Pass 2 · Connect with §<later section>` with one generated cross-section contrast prompt and the learner’s own Pass-1 highlights/pad lines subtly dimmed as recall cues. Answering appends to the desk pad (`provenance: 'learner'`, emitting `pad_text`).

### 2.5 User-Chosen Desk & Goal Posture (`Syllabus` vs. `Quest`) + "Assemble for This Intention" (`RP5`)
- **Posture Field:** Add `posture TEXT NOT NULL DEFAULT 'syllabus' CHECK (posture IN ('syllabus', 'quest'))` to `goals` (via goal metadata / table extension) and `desks`. User-selectable when creating a Goal/Desk or toggled in `GoalBand` header (`Syllabus · Source-first` | `Quest · Work-first`).
- **`Syllabus` Posture (default):** Existing book-first choreography (`[Primary Source | Running Pad]`, chapter pace in `GoalBand`, forward-ordered `PathView`).
- **`Quest` Posture (Fiery / Work-first):**
  - **Slot 0 (Primary Left):** Live Work Artifact (`notebook` / Marimo file, derivation/problem pad, or repo-linked pad).
  - **Slot 1 (Secondary Right):** Collapsed until triggered, or holds the exact blocking theorem, paper figure, or `compare_table`.
  - **`GoalBand`:** Renders **Milestone & Blocker Readiness** (`5 ● · 2 ◌ · 1 ○`) instead of chapter reading pace.
  - **`PathView` (`p`):** Defaults to **Upstream Blocker Lens** indexed from the active blocker/LO in the work artifact (*"Blocking this step: §5.4 (unread) · §2.7 (● demonstrated, skip)"*).
  - **Companion (`c`):** Reads active notebook cells / pad steps alongside library sources, proposes diff-style edits, and attaches organic Quest-origin links for optional `Motivation Anchors` (§6.8).
- **One-Key "Assemble for This Intention" Desk (`desk.assemble_for_intent`):** Clicking any Goal LO, Today reading block, or Quest milestone auto-materializes a ready Desk strip `[Primary Source at exact ¶ | Running Pad pre-seeded with open thread]` (or `[Work Artifact | Blocking Source]` in `Quest` posture) in one action, reusing an existing Desk for that Goal if one exists.

---

## 3. Workstream 2 — In-Text Flow Instruments & `FormulaDAG` (`FI`)

All instruments render inside `F:screens/desks/source/ScopedSource.tsx` (and inside Marimo/Teacher lessons where applicable) using LearnLoop’s paper tokens and three-voice typography.

### 3.1 *ScholarPhi* Symbol Glosses + `wigglystuff` / Marimo `FormulaDAG` (`FI1`)
**Motivation:** Technical derivations break flow over notational amnesia (e.g., forgetting whether $\mathcal{L}(q)$ is $+ \text{ELBO}$ or $-\text{free energy}$ in a chapter) and opaque multi-step equation dependencies.

**Backend Extraction & Caching (`learnloop/reader/formula_dag.py`):**
- **Per-Source Symbol & Equation Graph (`source_symbol_defs` & `source_formula_dags`, persisted inputs):**
  - Lazily extracted per section/chapter (or on first open via background polled job `source.flow.ensure_symbols`) using a hybrid pass: deterministic KaTeX/LaTeX AST symbol tokenizer + LLM structured pass (`spend.py` controlled, cached by `(extraction_id, section_id, content_hash)`).
  - Each `source_symbol_defs` row records: `symbol_latex`, `normalized_key`, `short_gloss` (≤14 words), `sign_or_convention?` (e.g., `sign: +ELBO`), `defining_span_id`, `defining_eq_label` (e.g., `eq. (10.3)`), `scope_start_span_id`, `scope_end_span_id`, and optional linked `learning_object_id`.
  - Each `source_formula_dags` row stores a JSON DAG of equation/sub-expression nodes for multi-step equations:
    ```json
    {
      "root_span_id": "span_10_14",
      "nodes": [
        {"id": "n_logp", "latex": "\\ln p(X)", "label": "log marginal likelihood", "row": 0, "defining_span_id": "span_10_1", "lo_id": "lo_marginal"},
        {"id": "n_elbo", "latex": "\\mathcal{L}(q)", "label": "ELBO (+sign)", "row": 1, "defining_span_id": "span_10_3", "lo_id": "lo_elbo"},
        {"id": "n_kl", "latex": "\\mathrm{KL}(q \\| p)", "label": "KL divergence", "row": 1, "defining_span_id": "span_10_4", "lo_id": "lo_kl"},
        {"id": "n_eq", "latex": "\\ln p(X) = \\mathcal{L}(q) + \\mathrm{KL}(q \\| p)", "label": "ELBO decomposition", "row": 2, "defining_span_id": "span_10_2", "lo_id": "lo_elbo"}
      ],
      "edges": [
        {"from": "n_logp", "to": "n_eq", "role": "lhs"},
        {"from": "n_elbo", "to": "n_eq", "role": "term"},
        {"from": "n_kl", "to": "n_eq", "role": "term"}
      ]
    }
    ```
  - **Cold-check protection:** While an inline cold check veil (`check_veil_sets`) is open on a span or LO, symbol glosses and FormulaDAG nodes whose `defining_span_id` or `lo_id` overlaps the veiled set are **veiled in place** (`veiled during cold check`)—zero leakage.

**Frontend Two-Level Interaction (`F:screens/desks/source/FormulaDagCard.tsx` & `SymbolGlossPopover.tsx`):**
- **Level 1 — Hover Gloss (<100ms from cached section index):** Hovering any indexed KaTeX symbol (or focusing via keyboard) opens a compact, paper-styled floating pill anchored to the token:
  > `ℒ(q)` · **ELBO** (`sign: +ELBO`) · defined `eq. (10.3)` · `● demonstrated` · `[FormulaDAG ▾]` `[jump]`
- **Level 2 — Interactive `FormulaDAG` Expansion (inspired by `wigglystuff.FormulaDAG`):**
  - Clicking `[FormulaDAG ▾]` (or clicking an equation’s quiet `◇` margin icon) smoothly slides open an inline **FormulaDAG** SVG/KaTeX card directly beneath the equation (never a blocking modal).
  - **Layout:** Mirrors `wigglystuff.FormulaDAG`’s clean topological row layout—base formulas/definitions sit on `row 0` at the top, dependent formulas cascade downward by depth (`row 1, 2, …`), connected by curved learnloop-style edges (`spec_reader_workbench_v2.md` O8).
  - **Interactive affordances:**
    - Hovering/clicking any node highlights its **upstream ancestors** (amber) and **downstream dependents** (ink), displays its 1-line meaning + `○ / ◌ / ●` readiness dot, and offers `Peek definition` (*Fluid* inline) or `Ask c about this link`.
    - Inside **Marimo Teacher lessons & pad cells**, `FormulaDAG` optionally binds live Python variable values from the active Marimo kernel beside each node (e.g., `KL(q||p) = 0.142` updating live as a `mo.ui.slider` moves).
- **Emissions / Data:** Logs `symbol_gloss_lookup` and `formula_dag_node_inspect` in `interaction_events` (Tier 3, behind salience firewall) AND attaches the last 3 looked-up symbols/DAG nodes within 120s to `companion_exchange_context` when `c` is invoked—allowing the Companion and `learner_text_gaps` to accurately separate `wording_or_notation` friction from conceptual `misconception` / `missing_prerequisite`.

### 3.2 *Fluid Documents* In-Place Interline Lemma Peeks & *CiteSee* Provenance Badges (`FI2`)
- ***CiteSee* Inline Provenance Badges:** Every resolved cross-reference (`Theorem 2.4`, `§2.7`, `[Bishop 2006]`) rendered in `ScopedSource.tsx` displays a quiet inline personal dot + status tooltip derived from existing `lo_certification` and `reader_seen_spans`:
  - `●` demonstrated · `◌` in progress / check due · `○` unread prerequisite (muted ink, zero badge counts).
- ***Fluid* Interline Peek:** Clicking a cross-reference (or `Why this section?` in `ReadingPathMap`) **splits the block flow smoothly below the current paragraph** and reveals a compact, paper-tinted inset card containing the cited theorem/definition/rationale (with `[Open beside]` and `[Ask c]` actions). Pressing `Esc` collapses the inset cleanly.
- **Veiling:** Protected/veiled spans never expand during an open cold check.
- **Telemetry:** Logs `fluid_peek_open` / `fluid_peek_outcome` (`self_resolved` vs. `escalated_to_companion` vs. `opened_beside`) in `interaction_events`.

### 3.3 *PaperWeaver* "Bridge to What You Already Know" Headers (`FI3`)
- At the top of an unread or in-progress Reading Path section, display a collapsible 1–2 line muted card generated lazily (`source.flow.section_bridge`, cached by `(extraction_id, section_id, demonstrated_lo_fingerprint)`):
  > **Bridge from what you know:** Uses the same Jensen-inequality step as your `●` EM derivation (Bishop §9.4, Nov 14), replacing the exact posterior with a factorized $q(Z)$. Only §10.1.2’s coordinate update is new.
- Clicking any cited `●` concept opens a *Fluid* peek to refresh it (logged as `bridge_prereq_recheck` in `interaction_events` for Companion context, never penalizing mastery).

### 3.4 *Scim* Faceted Structural Skimming (`s`) (`FI4`)
- Pressing `s` in `READING` scope (or clicking `Skim` in the section header, especially offered on `sup` / `optional` sections) toggles **Scim Faceted Skim Mode**.
- Lazily cached structural span tags (`source_skim_facets`: `definition | core_claim | assumption | limit_or_counterexample`, generated once per section via background job) softly tint matching sentences with 4 muted editorial underlines/margin bars while dimming surrounding prose to ~45% opacity.
- Legend chips at the top allow toggling individual facets on/off.
- **Telemetry:** Marks reading dwell during active skim mode with `reading_mode: "skim"` in `interaction_events` so AD’s discrete reading events distinguish structural skimming from deep study.

### 3.5 *LiquidText* Same-Book Pin Strip & *Elastic* Prose-to-Figure Coupling (`FI5`)
- **Same-Book Pin Strip:** Selecting any span/equation and choosing `Pin to top` (split right-click or hover pill) docks a compact frozen strip (up to 2 pinned excerpts, collapsible, max 140px height) at the top of that source window. Stored in `desk_windows.view_json.pinned_spans`.
  - **Context gain:** When `c` is summoned while a pin strip is active, `companion_exchange_context` records `pinned_span_ids` alongside the active selection so the Companion sees both ends of a long proof.
- **Elastic Prose ↔ Show Me / Marimo Coupling:**
  - When a `Show Me` figure or Marimo window is open beside a source or pad, hovering a tagged mathematical regime/parameter in prose sends a transient window-bus highlight event (`deskEventBus.emit("elastic:highlight", { symbol, regime })`) that emphasizes the corresponding curve/region in the adjacent figure; scrubbing a Marimo slider updates bound inline readouts (`{{var}}`) inside linked pad blocks.

### 3.6 Optional 1-Sentence "Checkpoint Synthesis" Gate (`FI6`)
- At the end of a `core` Reading Path section (never forced, dismissible with `Esc` or scrolling past), render a whisper-clean single-line prompt inline:
  > *One sentence (~15 words) capturing the core move here?* `[________________]` · `↵ save to pad` · `mic` · `skip`
- Submitting appends a `kind: "text"`, `provenance: "learner"` block (with `payload.checkpoint_section_id`) straight into the desk’s running pad, emitting high-precision `pad_text` into `learner_text_gaps` (strictly Tier-2, never graded).

---

## 4. Workstream 3 — Accumulating Scratchpads & Workbench Craft (`WC`)

Extends `src/learnloop/pads/blocks.py`, `src/learnloop/pads/emission.py`, `F:screens/desks/pads/PadStackWindow.tsx`, and `spec_reader_workbench_v2.md` §10.

### 4.1 Living `compare_table` Pad Block & `Working | Distilled` View (`WC1`)
- **New `BlockKind`: `"compare_table"`** (added to `pads/blocks.py` `BlockKind`, `EDITABLE_KINDS`, and `pad_block_versions.kind` CHECK).
- **Entry points:** `Move to pad ⇄` from `CompareWindow` (`CA4` / `ComparePointTable.tsx`), `/compare` slash command inside a pad, Clip Accumulator `Drop all as table` (§4.6), or Companion `Save comparison to pad`.
- **Payload Schema (`payload_json`):**
  ```json
  {
    "columns": [
      {"col_id": "src_1", "kind": "source", "extraction_id": "ext_1", "title": "Bishop §10.1"},
      {"col_id": "src_2", "kind": "source", "extraction_id": "ext_2", "title": "Murphy §21.2"},
      {"col_id": "you", "kind": "learner", "title": "you"}
    ],
    "rows": [
      {
        "row_id": "r1",
        "prompt": "Factorization assumption",
        "prompt_provenance": "learner",
        "cells": {
          "src_1": {"quote": "…", "summary": "…", "span_id": "s12", "anchor": {}, "refreshed_at": "…"},
          "src_2": {"quote": "…", "summary": "…", "span_id": "s88", "anchor": {}, "refreshed_at": "…"},
          "you": {"body_md": "Both drop posterior covariance; Murphy flags multimodality explicitly."}
        }
      }
    ]
  }
  ```
- **Living Operations (append-only `pad_block_versions`):**
  - `+ book`: appends a new source column asynchronously via polled job (`pad.compare_table.add_source`) without mutating existing columns or `› you` cells.
  - `+ point`: appends a new row query; populates only the new row (`pad.compare_table.add_row`).
  - Per-cell refresh (`↻`): regenerates only `(row_id, col_id)` (`pad.compare_table.refresh_cell`).
  - **Anchor sync & Veiling:** Every source cell writes a `pad_block_anchors` row (`action: 'link'`) for `(extraction_id, span_id)` so books show `⇄` margin links back to the accumulated table and inline cold checks (§12.6) **automatically veil matching cells/rows**.
- **Emission (`pads/emission.py`):** Only `› you` cell text and learner-authored row prompts (`prompt_provenance == 'learner'`) emit into `learner_text_gaps` (`pad_text`). Source quotes and model summaries never emit.
- **`Working | Distilled` Per-Pad Toggle + Portable Export:**
  - Display-only toggle in the pad header (`desk_windows.view_json.pad_view_mode = "working" | "distilled"`). In `Distilled` mode, tombstones, superseded draft notes flagged `scratch`, unresolved `◇` proposals, and unpinned ephemeral noise fold away—showing a clean study sheet of headings, `Distilled` notes, folded `✓` claims, and `compare_table`s.
  - **`Export Distilled` (`pad.export_markdown`):** Exports clean Markdown / Org with clickable `learnloop://source/<extraction_id>/<span_id>` and `learnloop://pad/<pad_id>/<block_id>` deep links (registered as custom URL scheme in Tauri `tauri.conf.json`).

### 4.2 Marimo-Style Stale Downstream Block Cues (`WC2`)
- **Backend:** Extend `pad_block_versions.payload_json` with optional `depends_on_block_ids: string[]` (explicitly linked via `@block`, derived from `compare_table` source blocks, or auto-captured when a Marimo/figure/synthesis block references an earlier block in the pad).
- **Computation (zero model calls):** When `pad.apply` appends a new `version_id` for `block_id` `B`, `pad.get` cheaply marks any downstream block `D` whose `depends_on_block_ids` contains `B` and whose own `created_at < B.head.created_at` with `stale_upstream: [{ block_id: B, updated_at }]`.
- **UI:** Quiet gutter pill `↻ upstream changed` on `D`. Clicking it highlights `B`, offers `Mark still valid` (records `acknowledged_upstream_versions` in `payload_json`), or `Re-check / Refresh` (for Marimo cells or `compare_table` rows). **Never** auto-mutates learner prose.

### 4.3 1-Tap `spoken` Explain-Back Blocks (Desktop + Mobile) (`WC3`)
- **New `BlockKind`: `"spoken"`** (editable transcription, `provenance: "spoken_transcription" | "learner_correction"`, mirroring `ink`’s exact contract in `pads/emission.py`).
- **UX:** Pressing `v` (Desktop `READING` scope) or tapping the mic pill (Checkpoint Synthesis, Pad footer, or Mobile Waiting Room) records a 15–90s voice explanation.
- **Local-First Transcription Pipeline (`learnloop/pads/speech.py`):**
  - Transcribes locally (configurable local Whisper / whisper.cpp runner, or configured speech route under `spend.py`), persists the transcript in `pad_block_versions.body_md` (and optional local audio ref in vault media dir, excluded from git/S0), marks provenance `spoken_transcription`.
  - **Dual Exit (Strict Separation):**
    1. *Passive default:* Emits as `pad_text` (marked transcribed, just like `ink_transcription`) into Tier-2 `learner_text_gaps`—never graded.
    2. *Explicit submission:* One button **`Submit as teach-back`** invokes the existing `pads/submission.py` → `start_teach_back` / `submit_teach_back_turn` path (`pad_block_submissions.submitted_as = 'teach_back'`), feeding Tier-1 teach-back evaluation identically to typed teach-back.

### 4.4 Zero-Typing Salience Clicker (`*`) Pre-Funnel (`WC4`)
- **Do NOT create a second debt queue.** Pressing `*` (or pen double-tap) in `READING` or `media` scope drops a quiet `salience` annotation (`reader/annotations.py`, `kind: 'salience'`) on the current span, video timestamp, or Companion line—no popup, no typing, subtle margin star `✦`.
- **Drain Integration (`DrainPanel.tsx` / `alt+shift+q`):** Unprocessed salience marks from the current session appear at the bottom of Desk Drain with 1-key promotion:
  - `[c]` promote to `carried_questions` (prompts a quick 1-line edit or uses auto-phrased question stem),
  - `[p]` lift excerpt into the desk pad,
  - `[space]` leave quiet.
- Ignored marks decay silently after the session with **zero** badge count or carry-over debt.

### 4.5 Atomic Block `Turn Into` & Synced Concept Blocks Across Desks (`WC5`)
- **Atomic `Turn Into` (`pad.apply` op `transform_block`):**
  - Gutter menu or `/turn` transforms any editable block in place: `text/note ↔ carried_question ↔ compare_table row ↔ practice prompt draft ↔ marimo cell`.
  - Implemented as an append-only `pad_block_versions` row superseding the previous head (`supersedes_id`), preserving `block_id` and every `pad_block_anchors` link—giving complete causal lineage from initial confusion to sharpened question/card.
- **Synced / Transcluded Concept Blocks (`pad_block_syncs` + `BlockKind: "synced_ref"`):**
  - Typing `@sync` (or `/turn → Share across desks`) creates a `synced_ref` block pointing to a canonical `target_block_id` in another pad/desk.
  - Editing the block from *either* Desk appends a new version onto the canonical `target_block_id` chain (`expected_version` optimistic lock prevents silent overwrite; conflict falls back to existing `KeepBoth` in `pads/blocks.py:82`).
  - Gutter shows `☍ synced · N desks`.
  - **Emission / Data:** Records cross-desk `(source_desk_id, target_desk_id, target_block_id)` transfer links so Companion/Teacher gain live awareness of which Quest/project uses an abstract concept.

### 4.6 Ephemeral Marimo Sandbox (`alt+shift+x`), `alt+f` Folding, Clip Accumulator (`a`) & Thinking Move `/lens` (`WC6`)
- **Ephemeral Marimo Sandbox Popover (`alt+shift+x`):**
  - Opens a lightweight floating paper-styled Marimo Python/SymPy/NumPy cell anchored near the cursor (`ALT_TYPING` scope), reusing the existing lazy Marimo kernel (`spec_reader_workbench_v2.md` §1.2 item 9).
  - Pressing `Esc` discards the transient cell cleanly (zero pad clutter). Pressing `alt+p` or clicking **`Keep in pad`** promotes it into a permanent `kind: "cell"` block in the active pad with optional `depends_on_block_ids` + `pad_block_anchors` to the current passage.
- **Derivation & Code Folding (`alt+f`):**
  - Note: uses `alt+f` (plus click chevron) rather than `Cmd+H` to avoid macOS OS-level Hide Window conflicts.
  - Any `cell`, `text`, or `note` block can store `payload_json.folded: boolean` and `payload_json.fold_summary: string` (e.g., `✓ Verified numerically n=2..50 · correlated keys break 1/√d` or `Proof of Lemma 3.1 (6 lines)`). When folded, renders as a single clean essay line expandable in <16ms.
- **Cross-Source Clip Accumulator Rail (`a`):**
  - Pressing `a` on a selected span, equation, or figure in `READING` scope appends a compact chip to a desk-scoped collapsible bottom rail (`N clips staged`, client-held + persisted in `desks.accumulator_json`).
  - One-click actions on the rail: **`Drop as compare_table`** (creates a `compare_table` pre-populated with each distinct source as a column), **`Drop as quotes`** (appends `source_quote` blocks with `pad_block_anchors`), or **`Clear`**.
- **Thinking Move `/lens` Journeys (*ThinkFlow*):**
  - Typing `/` inside a pad offers built-in lightweight study lenses (`pad_lenses` registry):
    - `/dissect-proof`: inserts 3 skippable micro-cells anchored to the current span (*1. Assumptions & Regime → 2. Smallest Concrete Case / Marimo sanity check → 3. Core Move in 1 sentence*).
    - `/paper-to-code`: seeds a 4-stage Quest scaffold (*Inputs/Shapes → Equations → Numerical Sanity Check → Known Failure Modes*); `c` Companion reads the active stage and routes proposals into the matching section.
  - **Pattern Extraction (*ThinkFlow*):** A lightweight offline detector (`learnloop/pads/lenses.py`, zero model calls for sequence detection) notices when a learner repeats the same 3+ heading/block sequence across ≥3 pads and offers **once** in Desk Drain (`alt+shift+q`): *"You often use [Notation → Assumptions → Edge Case]. Save as `/my-proof-check`?"*

### 4.7 Scott Jenson Just-in-Time Mechanic Whispers (`WC7`)
- Client-side behavior detector (`F:screens/desks/whispers.ts`) backed by a compact `seen_whispers` set in local UI preferences (`ui_mechanic_whispers`):
  - Rapid slot ping-pong (≥4 alternating `alt+h`/`alt+l` switches between the same 2 windows in 30s) → 1-line footer whisper: `"Tip: alt+, stacks two windows in one slot."`
  - Repeated scroll-back (scrolling ≥3 viewports up to the same equation twice in 90s) → `"Tip: select an equation and click Pin to keep it at the top."`
  - Repeated notation asks in Companion (≥2 `wording_or_notation` asks in one session) → `"Tip: hover any symbol for an inline gloss & FormulaDAG."`
- Rules: **max 1 whisper per session**, never modal, auto-dismisses after 10s or on click, never repeats once dismissed or used. Logs `whisper_shown` / `whisper_adopted` in `interaction_events`.

---

## 5. Workstream 4 — Transparent Progress Over the Knowledge Map (`KM`)

Extends `F:screens/KnowledgeMapScreen.tsx`, `KnowledgeTerrainView.tsx`, `KnowledgeWellView.tsx`, `KnowledgeStrataView.tsx`, and `H:knowledge_map.py`. Strictly display-only (zero algorithm successor needed).

1. **Calm Top Strip (`Recently Moved to ●`):**
   - Single-line summary above the map (`Since <date> · demonstrated on your own ●: <up to 4 titles> · <k> cold checks pending ◌`). Clicking any item centers and latches that facet in `FacetInspector`.
2. **Scope & Delta Filters (`Whole Library | Active Goal/Quest` + `Off | Last 7d | Last 30d`):**
   - **Goal/Quest Scope:** Softly dims non-goal facets so active goal readiness reads immediately (`5 ● · 2 ◌ · 1 ○`).
   - **Delta Ghost Rings:** Queries historical projection snapshots (`knowledge_map.delta_snapshot`, computed deterministically from existing replayable attempt/check timestamps with zero model calls) and renders a **faint before-depth ghost ring** (reusing `KnowledgeWellView`’s `readyGhost` grammar) showing where basins sat 7d/30d ago vs. today, plus a crisp double ring on newly flipped `◌ → ●` anchor beads.
3. **`FacetInspector` Capability Receipts:**
   - Top timeline showing *when and how* mastery moved:
     > `Nov 18 ◌ worked with help (Exercise 5.14)` → `Nov 24 ● demonstrated cold (inline check, Bishop §10.1)`
   - Each milestone carries a direct deep link back to its originating pad block, attempt receipt, spoken explain-back / teach-back, or Quest anchor.
4. **`KnowledgeStrataView` Graduation & Explain-Back Ticks:**
   - Subtle row markers for `●` cold-check graduations and `◈` teach-back / spoken explain-back completions alongside existing amber frontier crossings.
5. **Marimo Asymmetric Dependency Highlight Over the Map:**
   - Clicking `↑ Prereqs` or `↓ Unlocks` inside `FacetInspector` highlights the exact upstream prerequisite cone vs. downstream unlocked cone across `Terrain` / `Well` / `Strata`.

---

## 6. Workstream 5 — Daily Adherence, Habit Architecture & Practice Craft (`DA`)

Addresses `Q0` ("what stops you from opening LearnLoop?") and `Q15` (humane streak continuity) across `F:screens/TodayScreen.tsx`, `M:App.tsx`, `H:daily_plan.py`, `src/learnloop/daily_plan/`, and `src/learnloop/recognition/`.

### 6.1 Zero-Decision System-1 Launch & 60–90s `Ignition Step` (`DA1`)
- **Launch Surface (`TodayScreen` & Mobile `PlanToday`):**
  - When no session is open yet, remove all upfront sliders/forms (`Q14` already narrowed to remembered minutes) and present **one calm launch card**:
    1. **Welcome Headline:** Yesterday’s **Zeigarnik Cliffhanger Handle** (§6.5) if present, else the active Goal/Desk thread title.
    2. **Primary Action (`Enter`):** **`Start 60s Ignition`** — serves either (a) one pen-free 45–90s RE3 `"Spot it"` / Setup-Only warm-up check (`DA6`), or (b) instant 1-click jump straight into the learner’s exact last Desk slot & paragraph if no warm-up check is due.
    3. **Secondary Link (quiet):** `Open full plan (~N min)` or `Adjust minutes`.
- **Minimum Viable Day:** Completing the 60–90s Ignition Step immediately closes the inner *Show Up* ring, satisfies the daily streak honestly (`session_day_streak`), and offers **`Keep going (next block)`** or **`Done for today`**. Stopping after 60–90s is celebrated cleanly with zero guilt.

### 6.2 Gentle System-2 CFF: Optional 1-Line Pre-Reveal Hunch in Companion (`DA2`)
- **UI (`F:screens/desks/companion/`):** When the learner summons `c` on a passage or derivation and submits an explanatory/help question (e.g., *"Why does this inequality hold?"*), Companion optionally shows a tiny 1-line inline input while preparing (or as a 1-step micro-gate toggleable per desk, default on for conceptual asks, skipped automatically for factual lookup):
  > *Quick hunch before I answer? (press `Enter` to skip)* `[________________]`
- **Backend (`H:companion_ask.py`):** Add optional `learner_hunch: str | None = Field(default=None, max_length=600)` to `CompanionAskInput`.
  - Passed directly to the Companion answer prompt so the tutor addresses the learner’s *actual prior belief* instead of lecturing generically.
  - Persisted on `companion_exchange_context.learner_hunch` (`RAW_LEDGER`) and emitted cleanly into `learner_text_gaps` (`source_kind='tutor_question'`, tagged `has_pre_reveal_hunch=true`)—giving the diagnoser/Decider uncontaminated prior-belief text. **Never** reaches the blind grader.

### 6.3 Event-Based Contextual Cues & Ambient Peripheral Continuity (`DA3`)
- **Learner-Named Event Anchor (`adherence_preferences`):** Optional 1-line setting (`"When do you like to open LearnLoop?"` e.g., *"Right after morning coffee"* / *"When closing a paper PDF"*), displayed calmly on the launch card & tray—no time-based nag alarms.
- **Desktop / Wayland Single-Thread Indicator (`learnloop ambient-status --json` + Tauri system tray):**
  - Exposes a lightweight CLI/RPC endpoint (`adherence.ambient_thread`) returning **one rotating active thread** (anti-habituation: cycles calmly between yesterday’s cliffhanger, active Desk section, or a 60s Ignition prompt—**never** `"N due"`).
  - Supports native Waybar / Polybar / Tauri tray integration with 1-click launch straight to that thread.
- **Mobile `2-Minute Waiting Room` Mode (`M:today/WaitingRoom.tsx`):**
  - One-tap mode on the phone app (`apps/learnloop-mobile`) filtering `PlanStepFilter` (`H:daily_plan.py`) strictly to **pen-free, <90s items**: RE3 `"Spot it"` / Setup-Only drills, 1-sentence spoken Explain-Back prompts, and light Pass-2 contrast checks.

### 6.4 Apple-Style 3-Arc Calm Daily Rings, Explicit Pause Days, 14-Day Rhythm & Fresh Starts (`DA4`)
- **Honoring `Q15` / `P5`:** Keeps the daily streak while eliminating brittle streak cliffs:
  - **3-Arc Calm Daily Ring (`TodayScreen` + Mobile + Tray):**
    1. *Inner Arc — Show Up:* closes on 1 Ignition Step / 60s session (satisfies streak).
    2. *Middle Arc — Active Recall:* closes when planned recall/cold checks finish (or ≥3 reps).
    3. *Outer Arc — Reading / Synthesis:* closes on a Checkpoint Synthesis, pad emission, spoken explain-back, or Reading Path section.
  - **Explicit `Pause / Rest Day` (`adherence_pause_days` table):** Learner can mark specific dates or a date range (`travel`, `rest`, `crunch`) ahead of time or retroactively on return. Paused days are visually rendered as soft dashed dots in the **14-day rolling rhythm dot strip** and **preserve `session_day_streak` continuity honestly** (with an honest label: `"12-day streak · 2 rest days paused"`).
  - **28-Day Rolling Trend Arrows:** Quiet directional indicators (`cold-check fluency ↑ · active goals steady`) derived strictly from Tier-1 attempt history.
  - **Automatic Fresh-Start Landmarks:** After any unpaused gap >2 days (lowering the current 7-day threshold in `reentry_summary.py` for soft Fresh-Start framing while keeping `reentry_gap_days` configurable), display a calm **Fresh Start** card serving 1 small Ignition win and hiding backlog debt.

### 6.5 "Zero-Sigh" Wrap-Up, `"Not Right Now"` Backoff Valve & Zeigarnik Cliffhangers (`DA5`)
- **Whole-Library Retention Context at Wrap-Up (`adherence.wrap_up_summary`):**
  - Computes estimated whole-library stability from current FSRS states (`practice_item_state`)—strictly display-only (`L4`, never writes evidence)—and displays:
    > *Today focused on your hardest 8% (6/10 sharp). Across your active library, ~91% of concepts remain solid.*
- **Peak-End Bookends:** Finite daily plan closes with either a fast consolidation win or newly earned `●` Capability Receipts from the session before showing the wrap-up card.
- **Guilt-Free `"Not Right Now"` Exponential-Backoff Valve (`d` key on practice items):**
  - Distinct from failing or retiring (`item_deferrals` table, `RAW_LEDGER`): defers the item with exponential backoff (`1d → 3d → 7d`, without penalizing FSRS stability/mastery).
  - On the **3rd deferral** without an intervening attempt, surfaces a calm inline maintenance prompt: *"Deferred 3× — rewrite prompt, attach to a passage/goal, or retire?"*—systematically weeding out sigh-inducing orphan cards.
- **Zeigarnik Cliffhanger Handle & Spaced Evergreen Pad Revisits:**
  - Wrap-up includes an optional 1-line input: **`Handle for tomorrow?`** (saved to `session_cliffhangers` and mirrored as a `propensity_kind='none'` cue). Displayed as tomorrow’s System-1 launch headline.
  - Up to once every 3 active days, Today’s finite plan may include one optional **90s Evergreen Revisit** card pointing to a ≥14-day-old `Distilled` pad block or open `carried_question` (*"Still believe this? Edit or keep"*). Editing appends a `pad_block_versions` revision and emits updated `pad_text`.

### 6.6 `RE3 Setup-Only / First-Move Only` Micro-Drills (`DA6`)
- Extends `spec_recognition_and_effort_v1.md` (`src/learnloop/recognition/cue.py`) with a **second prompt template** (`template_kind: "setup_only"`) alongside RE3’s existing `"spot_it"`:
  - Prompt asks only for the **problem setup, boundary conditions, or first symbolic move using friendly numbers**—doable mentally in 45–90s on desktop Ignition or Mobile Waiting Room without full calculation.
  - Reuses RE3’s uncued serving, surplus exercise supply, and dose curve.

### 6.7 1-Tap Metacognitive Friction Chips (`attempt_reactions`) (`DA7`)
- **Clean separation from numeric calibration (`src/learnloop/confidence_events.py`):**
  - Keep existing `1–5` `answer_confidence` and FSRS math **100% untouched**.
  - After grading (on both passes and misses, extending `spec_learner_input_after_miss_v1.md` which only fires on `< 0.8`), show optional 1-tap chips:
    `parroting` · `fuzzy why` · `wall of text` · `already solid`
  - Stored in append-only `attempt_reactions` (`RAW_LEDGER`, §8).
  - **Uses:**
    1. Rendered in plain words into `TE0` / `EP` / Companion LLM context (*"answered right, marked: `parroting`"*).
    2. Selecting `parroting` or `fuzzy why` immediately offers a **1-click return bridge** opening the item’s anchored source passage + `c` Companion on the active Desk.
    3. **Never** mutates FSRS grades, mastery, or blind grader inputs.

### 6.8 Companion `"Test My Step"` in Show Me / Marimo Figures & Optional `Motivation Anchors` (`DA8`)
- **Companion `"Test My Step"` Overlay (`H:figures.py` + `F:screens/desks/notebook/`):**
  - When a learner writes an expression or parameter estimate in a scratchpad beside an open `Show Me` / Marimo figure, a gutter action **`Plot my step`** sends the learner’s expression to the figure sandbox and overlays the learner’s curve/points in amber dashed style directly over the ground-truth curve—visually exposing boundary/sign mistakes before text hints. Strictly help, never certification (`spec_reader_workbench_v2.md` §1.1).
- **Optional Post-Answer Autobiographical `Motivation Anchors`:**
  - Scoped strictly to **user-authored items or goal/Quest-linked items**.
  - **Pre-answer:** completely hidden (preserving cold blindness).
  - **Post-answer:** collapsed toggle `why I saved this ▸` pulling the originating 1-line anchor from `companion_exchange_context` or `pad_block_anchors` (*"Origin: you asked this on Nov 12 while debugging Exercise 5.14 in your Variational Inference Quest"*).

---

## 7. Evidence, Emission & Salience Firewall Matrix (Extending `spec_reader_workbench_v2.md` §14)

| Surface / Artifact | Classification | May Feed | Never Feeds |
|---|---|---|---|
| *ScholarPhi* gloss lookups, `FormulaDAG` node inspects, *Fluid* peeks, *Scim* skims, *LiquidText* pins | Tier 3 (`interaction_events` + `companion_exchange_context`) | Companion/Teacher live context (e.g., notation vs. concept disambiguation), AD discrete reading mode, offline eval | Mastery, readiness, FSRS, certification, blind grader (salience firewall) |
| *PaperWeaver* bridge clicks, mechanic whispers, `"not right now"` deferrals | Tier 3 (`interaction_events` / `proposal_labels` / `item_deferrals`) | Prompt quality triage (3× defer), Companion context, UX ergonomics telemetry | Mastery, FSRS penalties, certification |
| Checkpoint Synthesis, `compare_table` `› you` cells & learner row prompts, Pass-2 contrast answers, `spoken` transcripts, `Distilled` edits, promoted sandbox claims | Tier 2 (`pad_text` in `learner_text_gaps`, `NON_SERVING_SOURCE_KINDS`) | Hypotheses, prerequisites, misconceptions, Companion/Teacher/router context | Blind grader, certification, check pull-forward, placement |
| Companion pre-reveal 1-line hunches (`learner_hunch`) | Tier 2 (`tutor_question` in `learner_text_gaps`) | Companion immediate belief-targeted answer, `learner_text_gaps` misconception reading | Blind grader, certification, FSRS |
| `attempt_reactions` (`parroting · fuzzy_why · wall_of_text · already_solid`) | Tier 2 (`attempt_reactions`, `RAW_LEDGER`) | `TE0`/Teacher/Companion context in plain words; 1-click return bridge to anchored passage | FSRS numeric math, mastery, certification, blind grader |
| Salience marks (`*`), Zeigarnik cliffhangers, synced cross-desk block links | Tier 2b (`carried_questions` / `router_learner_preferences`, `propensity_kind='none'`) | Desk Drain promotion, System-1 launch headline, Companion cross-desk analogies, router offers | Evidence, mastery, certification |
| Inline cold checks launched from `PathView`, explicit `spoken` / pad submissions (`pad_block_submissions`), `RE3 Setup-Only` attempts | **Tier 1** (existing attempt / check / teach-back pipelines) | Readiness, certification, FSRS, Knowledge Map Capability Receipts | — (grader remains strictly blind) |
| Whole-library retention summary, Pause/Rest Days, 3-arc Calm Rings, 28d Trend Arrows | Display / Adherence Workflow | Today/Mobile UI, streak honesty, re-entry sizing | Mastery, certification, FSRS |

---

## 8. Data Model, Migrations & `table_roles.py` Classifications

All new tables use the next sequential migration numbers starting at **`273+`** (building on head `272`), register explicitly in `src/learnloop/db/table_roles.py`, register replayers in `src/learnloop/substrate/rebuild_orchestrator.py` for any `DERIVED` table, and upgrade `fixtures/migration_head/state.sqlite` via `learnloop.db.copies.backup_database` per `CLAUDE.md`.

### 8.1 New Tables

| Table | `TableRole` | Essential Columns | Stage |
|---|---|---|---|
| `source_symbol_defs` | `RECEIPT` (append-only or versioned by `content_hash`) | `def_id`, `extraction_id`, `section_id`, `content_hash`, `symbol_latex`, `normalized_key`, `short_gloss`, `convention_note?`, `defining_span_id`, `defining_eq_label?`, `scope_start_span_id?`, `scope_end_span_id?`, `learning_object_id?`, `judgment_ref?`, `created_at` | `WB3-2` |
| `source_formula_dags` | `RECEIPT` | `dag_id`, `extraction_id`, `section_id`, `root_span_id`, `content_hash`, `dag_json`, `judgment_ref?`, `created_at` | `WB3-2` |
| `source_section_scaffolds` | `RECEIPT` | `scaffold_id`, `extraction_id`, `section_id`, `kind` (`skim_facets \| paperweaver_bridge \| pass2_prompt`), `fingerprint`, `payload_json`, `judgment_ref?`, `created_at` | `WB3-3` |
| `reading_path_section_passes` | `WORKFLOW` | `pass_id`, `extraction_id`, `section_id`, `goal_id?`, `pass_number`, `pre_questions_json?`, `completed_at?`, `next_pass_eligible_at?`, `created_at` | `WB3-1` |
| `pad_block_syncs` | `WORKFLOW` | `sync_id`, `canonical_block_id`, `ref_block_id`, `ref_pad_id`, `ref_desk_id?`, `created_at`, `unlinked_at?` | `WB3-5` |
| `pad_lenses` | `WORKFLOW` | `lens_id`, `slug`, `title`, `origin` (`builtin \| extracted \| learner`), `stages_json`, `created_at`, `archived_at?` | `WB3-5` |
| `adherence_pause_days` | `RAW_LEDGER` (append-only; cancellation writes a `cancelled` row) | `event_id`, `day` (`YYYY-MM-DD`), `action` (`pause \| cancel`), `reason` (`rest \| travel \| crunch \| other`), `created_at` | `WB3-7` |
| `session_cliffhangers` | `RAW_LEDGER` (append-only) | `cliffhanger_id`, `session_id?`, `desk_id?`, `goal_id?`, `text`, `consumed_at?`, `created_at` | `WB3-7` |
| `item_deferrals` | `RAW_LEDGER` (append-only by trigger) | `deferral_id`, `practice_item_id`, `session_id?`, `defer_count_in_run`, `backoff_until`, `triage_state?` (`pending \| rewritten \| linked \| retired`), `created_at` | `WB3-7` |
| `attempt_reactions` | `RAW_LEDGER` (append-only by trigger) | `reaction_id`, `attempt_id`, `reaction` (`parroting \| fuzzy_why \| wall_of_text \| already_solid`), `created_at` | `WB3-8` |

### 8.2 Schema Extensions to Existing Tables
- **`desks` & `goals`:** Add `posture TEXT NOT NULL DEFAULT 'syllabus' CHECK (posture IN ('syllabus', 'quest'))`; add `desks.accumulator_json TEXT` (nullable JSON array of staged clip refs).
- **`pad_block_versions`:** Widen `kind` CHECK (temp-then-rename pattern of migration `266`) to add `'compare_table'`, `'spoken'`, `'synced_ref'`; widen `provenance` CHECK to add `'spoken_transcription'`. (Stale cues `depends_on_block_ids`, folding `folded`/`fold_summary`, and `checkpoint_section_id` live inside existing `payload_json`—zero extra column churn!)
- **`companion_exchange_context`:** Add nullable `learner_hunch TEXT`, `pinned_span_ids_json TEXT`, `recent_symbol_lookups_json TEXT`, and `motivation_excerpt TEXT`.
- **`reader_annotations`:** Widen `kind` CHECK to include `'salience'` (for `*` clicker pre-funnel).
- **Algorithm Successor Tags (`src/learnloop/algorithm_versions.py`):**
  1. `PAD_V3_EMISSIONS_ALGORITHM_VERSION` (`WB3-4`): gates `compare_table` (`› you`) and `spoken` block emission into `learner_text_gaps` (`pad_text`). Below it, those block kinds do not emit.
  2. `ADHERENCE_IGNITION_ALGORITHM_VERSION` (`WB3-7`): gates System-1 Ignition step serving, `"not right now"` exponential-backoff deferral filtering, Evergreen revisit slot admission, and Pause-Day streak calculation.
  3. `RE3_SETUP_AND_REACTIONS_ALGORITHM_VERSION` (`WB3-8`): gates `RE3` `setup_only` template serving and `attempt_reactions` inclusion in `TE0`/Companion prompt contexts.
  *(All pure display/navigation/craft stages — `WB3-0`, `WB3-1`, `WB3-2`, `WB3-3`, `WB3-5`, `WB3-6`, `WB3-9` — require NO algorithm tag!)*

---

## 9. Sidecar RPC Surface & Mobile Allowlist

Every new RPC gets a Python handler (`H:`), Rust passthrough (`src-tauri/src/commands.rs`), TS client/DTO (`F:api/client.ts`, `F:api/dto.ts`), and explicit entry in `learnloop_mobile/allowlist.py` (`tests/test_mobile_allowlist.py`).

| Namespace / Method | Purpose | Mobile Allowed? | Stage |
|---|---|---|---|
| `desk.set_posture` / `goal.set_posture` | Toggle `syllabus \| quest` posture | No | `WB3-1` |
| `desk.assemble_for_intent` | Auto-materialize desk slots for a Goal LO / Quest milestone / Today reading block | No | `WB3-1` |
| `path.dependency_trace` | Return upstream undemonstrated blockers + downstream unlocked LOs for a target LO | No | `WB3-1` |
| `path.pass_state` / `path.complete_pass1` | Manage Pass-1 pre-questions & Pass-2 contrast prompt eligibility | No | `WB3-1` |
| `source.flow.ensure_symbols` / `source.flow.symbol_job` | Polled job extracting/caching `source_symbol_defs` + `source_formula_dags` for a section | No | `WB3-2` |
| `source.flow.get_symbols` | Instant cached read (<20ms) of symbols, glosses & FormulaDAGs for active section | No | `WB3-2` |
| `source.flow.section_bridge` / `source.flow.skim_facets` | Cached *PaperWeaver* bridge & *Scim* structural facet spans (background polled job on miss) | No | `WB3-3` |
| `pad.compare_table.{create_from_compare,add_source,add_row,refresh_cell}` | Living `compare_table` block mutations + async cell-fill jobs | No | `WB3-4` |
| `pad.spoken.transcribe` / `pad.spoken.job` | Local audio transcription → append `spoken` block version | **Yes** | `WB3-4` |
| `pad.export_markdown` | Export `Distilled` pad as Markdown/Org with `learnloop://` deep links | No | `WB3-4` |
| `pad.sync.create` / `pad.sync.unlink` | Manage synced/transcluded blocks across Desks | No | `WB3-5` |
| `pad.lens.list` / `pad.lens.save` / `pad.lens.detect_patterns` | Built-in & *ThinkFlow*-extracted `/lens` workflows | No | `WB3-5` |
| `notebook.sandbox.eval` | Transient Marimo kernel execution for `alt+shift+x` ephemeral sandbox | No | `WB3-5` |
| `knowledge_map.progress_summary` / `knowledge_map.delta_snapshot` / `knowledge_map.capability_receipts` | `Recently Moved to ●` strip, 7d/30d ghost-ring deltas, `FacetInspector` receipts, asymmetric cones | No | `WB3-6` |
| `adherence.launch_surface` | Single-call payload for System-1 launch (cliffhanger + 60s Ignition step + 3-arc rings + 14d rhythm + 28d trends) | **Yes** | `WB3-7` |
| `adherence.set_pause_day` / `adherence.set_cliffhanger` / `adherence.ambient_thread` / `adherence.wrap_up_summary` | Pause/Rest Days, Zeigarnik cliffhangers, Wayland/tray single thread, whole-library retention wrap-up | **Yes** (except tray-only if unused) | `WB3-7` |
| `practice.defer_not_now` | Exponential-backoff deferral (`d`) + 3× prompt triage status | **Yes** | `WB3-7` |
| `practice.record_reaction` | Append 1-tap `attempt_reactions` chip (`parroting \| fuzzy_why \| wall_of_text \| already_solid`) | **Yes** | `WB3-8` |
| `figure.overlay_learner_step` | Overlay learner pad expression/parameters onto `Show Me` / Marimo figure | No | `WB3-8` |
| `companion.ask` *(extended)* | Adds optional `learner_hunch`, `pinned_span_ids`, `recent_symbol_lookups` | No | `WB3-8` |

---

## 10. Keymap Additions & Scope Precedence (`F:screens/desks/keys/router.ts`)

Verified against existing `DESK_BINDINGS` (`router.ts:88-151`) and shell bindings (`app/keymap.ts:84-107`) for zero collisions (checked automatically by `keymap.test.ts` and `router.test.ts`):

| Chord | Action | Scope | Notes |
|---|---|---|---|
| `p` *(updated)* | Toggle docked Reading Path Side-Peek rail | `READING` | Non-modal; replaces modal overlay |
| `shift+p` | Expand/collapse Reading Path rail to full 2-column overview | `READING` | — |
| `s` | Toggle *Scim* faceted skim mode on active source | `READING` | Does not collide with `Alt+S` (Settings) |
| `a` | Add selected span/equation to Desk Clip Accumulator rail | `READING` | Does not collide with `Alt+A` (Arrange pads) |
| `*` (`Shift+8`) | Drop zero-typing Salience Clicker mark (`✦`) | `READING`, `media` | Pre-funnels into Desk Drain / `carried_questions` |
| `v` | Start/stop 1-tap `spoken` Explain-Back recording | `READING` | — |
| `alt+shift+x` | Open Ephemeral Marimo Sandbox popover at cursor | `ALT_TYPING` | `Esc` discards; `alt+p` promotes to pad |
| `alt+f` | Fold/unfold derivation or code cell behind 1-line summary | `typing`, `READING` | Avoids macOS system `Cmd+H` collision |
| `d` *(Practice screen)* | `"Not right now"` exponential-backoff defer | Practice item view | Distinct from miss/retire |

---

## 11. Staged Implementation Plan (`WB3-0` through `WB3-9`)

Each stage is independently reviewable, shippable, and revertible without breaking earlier stages.

| Stage | Scope & Deliverables | Migrations / Algo Tag | Verification Gate |
|---|---|---|---|
| **`WB3-0` Foundations & Deep Links** | Register `learnloop://` URL scheme in Tauri; add `deskEventBus` for elastic cross-window highlighting; add `DESK_BINDINGS` placeholders (`later` gated) & collision tests. | None / No tag | `vitest` (`keymap.test.ts`, `router.test.ts`), `cargo check` |
| **`WB3-1` Non-Modal Reading Path & Quest Posture (`RP1–RP5`)** | Dockable Side-Peek rail in `DeskShell.tsx`, `PathView.tsx`, `ReadingPathMap.tsx`; direct `check.start` inline cold-check launch from path; `Spine \| DAG \| Trace` tabs; Matuschak stacked detour spines; Marimo asymmetric `↑/↓` path tracing; *Timeful* Pass 1/Pass 2; `Syllabus \| Quest` posture + `desk.assemble_for_intent`. | `273_reading_path_v3_and_posture.sql` (`reading_path_section_passes`, `goals.posture`, `desks.posture`) / No tag | `test_migrations.py`, `GoalDesk.test.tsx`, `PathView` rail & inline check tests |
| **`WB3-2` *ScholarPhi* Glosses & `FormulaDAG` (`FI1`)** | `learnloop/reader/formula_dag.py` extractor + polled job + cold-check veil filter; `SymbolGlossPopover.tsx` + `FormulaDagCard.tsx` (topological row layout + Marimo live binding); wire recent symbol/DAG lookups into `companion_exchange_context`. | `274_source_symbol_defs_and_formula_dag.sql` (`source_symbol_defs`, `source_formula_dags`, `companion_exchange_context` cols) / No tag | `test_migrations.py`, unit tests on DAG extraction & veil protection, `ScopedSource` vitest |
| **`WB3-3` In-Text Flow Suite (`FI2–FI6`)** | *CiteSee* inline `○/◌/●` badges; *Fluid* interline lemma peeks; *PaperWeaver* section bridges; *Scim* faceted skim (`s`); *LiquidText* same-book pin strip + `pinned_span_ids` context; *Elastic* prose ↔ figure coupling; optional 1-sentence Checkpoint Synthesis gate. | `275_source_section_scaffolds.sql` (`source_section_scaffolds`) / No tag | `ScopedSource` vitest suite, veil-leak tests, `affected_tests.py` |
| **`WB3-4` Accumulating Pads: `compare_table`, `Distilled`, Stale Cues & `spoken` (`WC1–WC3`)** | `compare_table` block kind + live `+ book` / `+ point` / `↻` + anchor sync & veiling; `Working \| Distilled` toggle + Markdown/Org export; `depends_on_block_ids` `↻ upstream changed` gutter cue; `spoken` block kind + local transcription + explicit `teach_back` exit; `*` Salience Clicker pre-funnel in `DrainPanel.tsx`. | `276_pads_v3_blocks_and_salience.sql` (widen `pad_block_versions`, `reader_annotations`) / **`PAD_V3_EMISSIONS_ALGORITHM_VERSION`** | `test_upgrades.py`, `test_identity_pins.py`, `PadStackWindow.test.tsx`, emission firewall tests |
| **`WB3-5` Workbench Craft (`WC5–WC7`)** | `transform_block` (`Turn Into`); `pad_block_syncs` + `synced_ref` cross-desk blocks; `alt+shift+x` Ephemeral Marimo Sandbox + `alt+f` folding; `a` Cross-Source Clip Accumulator rail; Thinking Move `/lens` (`/dissect-proof`, `/paper-to-code`, *ThinkFlow* pattern extractor); Scott Jenson Just-in-Time Mechanic Whispers. | `277_pad_syncs_lenses_accumulator.sql` (`pad_block_syncs`, `pad_lenses`, `desks.accumulator_json`) / No tag | `PadStackWindow.test.tsx`, `DeskShell.test.tsx`, `KeepBoth` sync conflict tests |
| **`WB3-6` Knowledge Map Transparency (`KM`)** | `Recently Moved to ●` top strip; `Goal/Quest` & `7d/30d` ghost-ring Delta overlays; `FacetInspector` Capability Receipts timeline; `Strata` `●`/`◈` ticks; asymmetric upstream/downstream map cone highlight. | None / No tag | `H:knowledge_map.py` replay-determinism tests, `KnowledgeMapScreen` vitest |
| **`WB3-7` System-1 Habit Loop, Calm Rings & Zero-Sigh Valves (`DA1, DA3–DA5`)** | Zero-decision launch card + 60–90s Ignition Step; Zeigarnik cliffhanger handle + 90s Evergreen `Distilled` pad revisits; Apple-style 3-arc Calm Daily Rings + explicit `Pause / Rest Day` + 28d Trend Arrows + 14d rhythm + Fresh-Start landmarks; `"Zero-Sigh"` whole-library retention wrap-up; `"not right now"` (`d`) 3× backoff valve; Desktop/Wayland `adherence.ambient_thread` + Tauri tray; Mobile `2-Minute Waiting Room`. | `278_daily_adherence_v2.sql` (`adherence_pause_days`, `session_cliffhangers`, `item_deferrals`) / **`ADHERENCE_IGNITION_ALGORITHM_VERSION`** | `test_mobile_allowlist.py`, `test_upgrades.py`, `reentry` & streak pause tests, `apps/learnloop-mobile` vitest |
| **`WB3-8` Practice Craft: Companion CFF, `RE3 Setup-Only`, Friction Chips, `"Test My Step"` & `Motivation Anchors` (`DA2, DA6–DA8`)** | Companion optional 1-line pre-reveal `learner_hunch` (strictly blind-grader isolated); `RE3` `setup_only` template; 1-tap `attempt_reactions` chips + return bridge + `TE0`/Companion wording; Companion `"Test My Step"` overlay in `Show Me`/Marimo figures; optional collapsed post-answer `Motivation Anchors`. | `279_practice_craft_reactions.sql` (`attempt_reactions`) / **`RE3_SETUP_AND_REACTIONS_ALGORITHM_VERSION`** | Blind-grader firewall tests, `RE3` serving tests, `companion_ask` & `figures` tests |
| **`WB3-9` Polish, Docs & Reference Regeneration** | End-to-end keyboard/touchpad/latency (<100ms) audit; regenerate architecture vault (`_scripts/generate_all.py`) & DB reference (`db_validate_reference.py`); run full landing gate (`pytest -n 8 --dist worksteal -m "not arc_close"`, `lint-imports`, `ruff`, `npm run typecheck && npm test && npm run frontend:build`, `cargo check`). | Fixture head check | Full landing gate + `arc_close` gate green |

---

## 12. Non-Blocking Defaults (Owner May Override at Stage Checkpoints)

Every choice below has a concrete default so implementation proceeds without stalling:
1. **Companion pre-reveal hunch (`DA2`):** On by default for conceptual questions (`Enter` skips immediately in 1 keystroke); off for definition lookups.
2. **Fresh-Start gap threshold (`DA4`):** Soft Fresh-Start framing triggers after **>2 unpaused days** away; full queue-cap re-entry keeps existing `reentry_gap_days = 7`.
3. **Local speech transcription (`WC3`):** Uses local `whisper.cpp` / `faster-whisper` when installed, falling back gracefully to configured speech provider under `spend.py` (never blocks text/pad workflows if unconfigured).
4. **Spaced Evergreen pad revisit cadence (`DA5`):** At most **1 slot every 3 active days**, targeting `Distilled` blocks ≥14 days old; 1-tap `Not now` skips with zero penalty.
5. **FormulaDAG extraction trigger (`FI1`):** Lazy on first section open (cached forever per `content_hash`) rather than eager at book ingest, keeping ingest fast and LLM spend strictly proportional to sections actually read.
