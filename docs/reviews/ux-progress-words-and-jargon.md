# UX stage: progress in words and the jargon sweep

The not-started row "Progress in words and the jargon sweep" of the UX stages (`refactor-status.md`). Its definition is stage 8 of the third part's re-ranked table (`ux-journey-audit-3.md`): P10, F5, F6, F16, F18, F32, F38 (with "knowledge field", "goal overlay", "open error events", the feedback's third person, "bootstrap_synthesis"), UX-12, and F33 if the owner agrees; the status row adds F28. History: stage 9 of the second part, stage 8 of the first. WB3V-7 and WB3V-8 (`reader-wb3-visual-and-persona-walk.md`) were added by the orchestrator: plain jargon only, the Skip against "Not right now" naming is the owner's. Judged against `ux-journey-audit-criteria.md` (O3: no jargon on a learner surface without opening details).

Branch `ux/progress-words-jargon`, cut from main `c2ddfc224e`. Desktop simple shell, the phone app, and two small sidecar copy additions. No algorithm tag, no migration, no new threshold: every sentence reads a classification the sidecar already computes, and nothing persisted changes.

| Commit | What |
|---|---|
| `1b7e42f6c6` | F6: the goal report in plain words; the sidecar's at-risk rows carry the skill's title |
| `43653ca508` | P10, F5, F28: Progress opens in words; the map's machinery behind details |
| `29eab239e5` | F32: why?'s details in words; the chance, references and receipt one step further |
| `7575bf4a5b` | F38: "next block", "stuck prompt" |
| `2319d477ed` | F16: "Mistake history" named for what it is |
| `fe98164a0f` | WB3V-7 and the deny-list on the workbench (desks, lessons, the practice workbench) |
| `b3bd49ef66` | The deny-list on the inspector's learner parts; the starting point's lane word |
| `93203b6473` | The deny-list on the phone app |
| `4bfabd2b02` | F6: whole days and one-decimal rates |
| `3573e4dee8` | F18: "arXiv id" |

Several commits change many exact strings in one or more files with a short Python script of exact old/new pairs (each asserting its pattern occurs the expected number of times) instead of one Edit call per string; the diffs are the record of what changed.

## Outcome per finding

| Finding | Outcome |
|---|---|
| P10, F5 (Progress does not say how I am doing) | **Fixed**: words above the map (below) |
| F6 (the goal report contradicts itself, speaks the model's language) | **Fixed**: the card's standing, the pace as a sentence, skills by title, whole days |
| F16 ("Mistake history" is not a history of mistakes) | **Fixed in words**: the tool is named "Changes to LearnLoop's picture of you". P10's "Your misses and what came after" is a new surface: **left**, owner call |
| F18 (words the people did not know) | **Fixed**: "arXiv id", "knowledge field" and "receipt" off the default surfaces, "held-out coverage". **Already fixed**: "Ingested" and "per-source setting" are no longer in the code. **Left**: "vault" in "Subjects & topics"' "facet registry" and "authoring batches" are under the hood (the glossary's place for them); "token" and "Shortcut" are the host's pairing page (stage 4b); "Router", "push", "floor" are the router line (F33, the owner's); "your deliverable": no agreed plain word (owner naming call) |
| F28 ("I know this" behind an id) | **Fixed**: each topic on Progress says "I know this · Check what I already know ▸" and opens its card; the palette's hint now matches |
| F32 (why? shows raw ids and a terminal command) | **Fixed**: details in words; workings one step further, under "more ▸" |
| F33 (the router line on learner screens) | **Left**: the owner's call (first part F14) |
| F38: "1 day" bare | **Already fixed** by `c6fff920f7` (Nov 21): "1 day in a row" |
| F38: "stuck prompt" | **Fixed**: the status is announced as "what you're stuck on" |
| F38: "next block" | **Fixed**: "next in today's plan" |
| F38: the lesson's "doctrine … / route …" | **Already fixed**: under "How this lesson was made" in the lesson view (glass box) |
| F38: "knowledge field", "goal overlay", "open error events" | **Fixed**: behind Progress's details, "open error events" now "mistakes not yet resolved" there |
| F38: "bootstrap_synthesis", "authoring batches" | **Left**: Under the hood → Imports & builds (the glossary keeps stage names there) |
| F38: the feedback's third person ("The current trace…", "blind-graded failure", "The learner…"); a lesson figure's goal ("…while the learner rotates…") | **Left**: model-written text. Changing it is a prompt change, and those prompts are identity-pinned; owner call |
| UX-12 (a source's macros in model-written text outside the Reader) | **Left**: not a wording fix. It carries the source's macro table through every reply that carries text written from that source (the question, feedback, the lesson, the practice exam) on two clients, under the Reader's protection rule; a step of its own. Ledger deadline moved |
| UX-20, the why (both smallest hint levels failed the hint writer's own checks) | **Left**: finding why needs the hint writer on the walk's real route; no model call is allowed here. Ledger deadline moved |
| UX-48b (a repair suggestion's rationale shown to the learner) | **Left**: the ledger's own note, a design call for the owner on the glass box |
| WB3V-7 | **Fixed, plain jargon only**: "DAG"/"FormulaDAG" (now on the deny-list), "Recently Moved to ●", "Delta", and the deny-list hits on the desks. **Left** (the naming pass): Syllabus/Quest, Working/Distilled, Spine/Trace, Side-Peek, Turn Into, SKIM's labels, the friction chips, "Whole Library / Active Goal/Quest" |
| WB3V-8 | **Left**: the Skip against "Not right now" naming is the owner's; no plain-jargon term in it |

## P10, F5, F28: Progress opens in words

**What the learner saw** (seasoned-1 #3-10, student-1 #122-129, beginner-1 #21-30, retainer-1 #30; every first-day persona of the third part). Progress opened on the concept-graph editor: "concept map · knowledge field", "concept-graph linear_algebra", "goal overlay", a panel headed "Learning objects · mastery estimates" with `lo_…` ids and "0.62", "practice items 4 · open error events 1", "edge types: prereq · confusable · related · part_of", "3 concepts · 2 edges · 1 misconception". "I know this" was reachable only through a topic's id.

**What they see now.** Above the map, `components/ProgressWords.tsx` shows the lines `app/progressWords.ts` builds from four reads the sidecar already answers, each kept to its own classification:

| Line | Read | Its classification (unchanged) |
|---|---|---|
| On your own this week: … | `knowledge_map.progress_summary` (7 days) | a topic answered right without help or prime at the summary's own pass mark, or a skill shown on your own; a row titled only by its id is counted, never named |
| Fading: … It is now below what LearnLoop aims for you to recall. | `get_decay_pressure` (no goal) | skills whose projected recall is below the configured aim now (`crossesInDays` 0) |
| Next to fade: X, in about N days. | the same | the first skill that crosses later, with the read's own day count |
| <goal> · due …: <standing>. <pace sentence> | `goals_list`, the goal Today leads with | the banner's standing rule and the report's pace (`app/goalWords.ts`) |
| A recent answer showed a gap in: … | `get_goal_report` | rows labelled `known_gap` |
| Not tried yet for this goal: … | the same | rows labelled `unexamined` |
| Not enough answers yet to say what is solid or fading. … | — | shown when no line above says anything and the decay read has no history |

Examples, from `app/progressWords.test.ts`:

- Before: nothing (the map only). After: "On your own this week: Symmetric matrices, Eigenvalues, Change of basis and 1 more."
- After: "Fading: Dot product. It is now below what LearnLoop aims for you to recall."
- After: "Next to fade: Projections, in about 4 days."
- After: "Linear algebra midterm · due in 22 days: getting there. About 8 more answers on your own would get you there: at your recent pace on this goal of 2 a day, that's about 4 days, and 22 days are left before the due date. On pace."
- After: "A recent answer showed a gap in: Eigenvectors." · "Not tried yet for this goal: Diagonalising and Trace."
- A new library: "Not enough answers yet to say what is solid or fading. Answer a few questions on your own and this fills in."

In the simple shell the map names ideas and topics by title ("How your topics connect", "Connections", "comes first · confused with · related · part of", no subject ids), a misconception is a "mix-up", other kinds are not shown, and each topic offers "I know this · Check what I already know ▸", which opens the topic's card where those controls are (F28). The knowledge field, edit mode, the goal overlay (now "mark my goal's topics"), ids, decimals, "questions" and "mistakes not yet resolved" counts and the legend's counts wait behind a "details ▸" in the view row. The classic shell keeps its map with all its machinery open, under the same words, with the plainer labels ("connections", the relation names, "mark my goal's topics", "questions", "mistakes not yet resolved"); Under the hood's graph editor is the same component without the simple shell's details gate.

**Not said, and why** (owner calls):
- A single "Next: X" topic. Nothing short of the router picks one, and a line that named a topic the plan then did not serve would be false. Progress says what is not tried yet for the goal and what fades next instead.
- "Fading soon" for skills that cross within some days: that is a new threshold. Only the read's own "below now" and its first crossing are said.
- A whole-library "you can do N things on your own": the only counts are per goal (`certifiedCount`, in the goal line's pace) or the well's display threshold (`DEMO_THRESHOLD`, a drawing constant); the summary's window ("this week") is what is said.

**Tests**: `app/progressWords.test.ts` (5) and `screens/ProgressPlace.plainWords.test.tsx` (5: the sentences lead; the default view passes the deny-list with no id, decimal, field, overlay, "open error events" or "edges"; a topic opens its card with "I know this · Check what I already know ▸"; details brings the machinery back; classic keeps its map). **Fail-first**: with `GraphScreen.tsx` and `App.tsx` at the base and the two new modules absent, the five render tests failed (`Unable to find an element with the text: On your own this week…`) and the words module's test file could not load.

## F6: the goal report in plain words

The report behind the goal card's details (and the classic Today's banner).

| Before | After |
|---|---|
| ON TRACK / CLOSING IN / BEHIND / NOT STARTED (the card said "on track / getting there / needs more practice") | on track / getting there / needs more practice / not started (one rule, `standingOf`) |
| predicted recall 71% · target 80% | likely to recall 71% now · aiming for 80% |
| ▲ +2 certified this week · ▲ +3pp this week | ▲ 2 more on your own this week · ▲ 3 points this week |
| 4 certified · 2 examined · 3 untouched | 4 on your own · 2 tried · 3 not tried yet |
| 41 attempts · 6/9 facets examined · 4 certified · last exam 70% | 41 answers · 6 of 9 skills tried · 4 on your own · last practice exam 70% |
| ≈ 12 qualifying attempts outstanding, at least — at your recent goal pace of 3/day that's roughly 4 days; the due date allows 22 days. On pace. | At least 12 more answers on your own would get you there: at your recent pace on this goal of 3 a day, that's about 4 days, and 22 days are left before the due date. On pace. |
| … the due date allows 20.42 days … 1.43/day | … 20 days are left … 1.4 a day |
| all facets certified — hold the line until the due date. | Every skill in this goal is shown on your own: keep it fresh until the due date. |
| 1 facet cannot yet be certified at the capability the goal requires; 1 facet have no usable practice items yet — create practice so they can count; … evidence mass … | 1 skill can't be shown on your own yet with the kind of question this goal needs; 1 skill has no questions yet, so they can't count until some are written; 1 skill has been answered enough but is still below the aim. |
| to do: 3 facets need work · `eigen_char_poly` · demonstrated · measured ready 42% · ≈3 att. · needs items · probe / repair / review | to do: 3 skills need work · The characteristic polynomial · on your own / not yet on your own · likely to recall 42% (estimated from related answers / from what you said you know, not checked / a guess: nothing answered yet) · about 3 answers · no questions yet · a quick question / fix it / review |
| exam not ready — 1 reservable item; no held-out coverage yet for: eigen_char_poly, diag_basis | practice exam not ready: 1 question could be kept aside; none kept aside yet for 2 skills (the ids in the hover) |
| practice at-risk facets ↵ | practise what needs work ↵ |
| trajectory · demonstrated + ready lanes; DEMONSTRATED / READY (predicted recall); tgt 80%; do-nothing decay … facets held flat | over time · on your own, and likely to recall; ON YOUR OWN / LIKELY TO RECALL; aim 80%; with no more practice … skills have too little history |
| due in 5d / 3d OVERDUE / open-ended | due in 5 days / 3 days past due / no due date |
| your intent / derived | your words / LearnLoop's summary |
| your scenario … saved to your forecast ledger | your what-if … not LearnLoop's forecast · saved |

The skill's title comes from a small sidecar addition: `get_goal_report`'s at-risk rows carry `facet_title` (the registered title, or null; `handlers/goals.py` `_facet_title`). A skill with no title shows no name, never its id.

The pace sentence is also the text the "plan around my week" what-if presents to the forecast ledger as its claim (`claimText`, `claimVersion` "goal-pace-1"). Its wording changes with the screen's, as the claim is what the learner saw; the forecast it refers to is unchanged, so the claim version is not bumped. Say if it should be.

**Tests**: `components/GoalBanner.plainWords.test.tsx` (6); `components/GoalBanner.emptyGoal.test.tsx` (its "unchanged" case now asserts the new sentence, standing and button: a deliberate wording change); `tests/test_sidecar_goals.py::test_goal_report_names_each_skill_by_its_title_not_its_id`. **Fail-first**: with the banner, card, chart and DTO at the base, the first five failed (the rounding case was added with its fix in `4bfabd2b02`); the sidecar test failed with `KeyError: 'facetTitle'`.

## F32: why?'s details

**Before** (returner-1 #4, twocourses-1 #20), under Today's why? → details ▸: "LearnLoop's two models and the plan's usual rule were weighed. … This pick had a 47% chance. Based on attempt:01M7V…; Receipt: learnloop router log --decision 01M7V…".

**After.** `router/why.py` splits the line: `mixture_details(summary)` keeps the plain reasons (who drew, a model that did not answer, the answers cited by name); `mixture_workings(summary, propensity, decision_ref)` holds the pick's chance, the answers cited by reference (an evidence label with no space is a stored reference: the objective chooser logs refs, the mixture chooser logs words) and the CLI receipt. `daily_plan/view.py` puts both on the plan's block row (`why_details`, new `why_workings`). Today shows the workings under a "more ▸" inside the details; the classic plan view shows both in its details as before; the phone shows the details only. Nothing stored changes (the details are built when the plan is read; the stored why and its version are untouched). The hidden-rationale line says "The model's own words weren't shown; LearnLoop keeps them with this pick." instead of "…kept with the receipt."

**Tests**: `tests/test_router_why_copy.py::test_the_details_carry_no_reference_or_command_and_the_workings_carry_them` (new); `tests/test_router_r2b_serving.py` (three call sites follow the new signature; the drawn-LLM case now reads the plan's row through `plan_view` and asserts the receipt is in the workings, not the details); `screens/today/TodayPlace.test.tsx` "why?'s details carry no id or command; the workings are one step further, under more" (new; the fixture's `whyDetails`, which held only a receipt, now holds the plain line, and the receipt moved to `whyWorkings`). **Fail-first**: the TodayPlace case failed at the base (`Unable to find … today-why-workings`).

## F38, F16, F18: small words

| Before | After | Where | Test |
|---|---|---|---|
| next block | next in today's plan | `app/dailyPlan.ts` (the key bar under the plan) | `app/dailyPlan.test.tsx`, `screens/FeedbackScreen.plan.test.tsx` |
| status "stuck prompt" | "what you're stuck on" | `PracticeScreen.tsx`, `DialogueProbe.tsx` | `PracticeScreen.test.tsx`, `DialogueProbe.test.tsx` (the role queries follow the name) |
| Mistake history · open mistake history | Changes to LearnLoop's picture of you · open the changes ("mistake history" stays a palette keyword) | `app/shell.ts`, `underhood/tools.tsx` | `app/shell.test.ts`, `UnderTheHoodScreen.test.tsx`, `App.shell.test.tsx`, `App.fixRound4.test.tsx` |
| https://… or an arXiv id | https://… or an arXiv number like 2401.01234 (also the quick-add and new-library placeholders) | `components/AddSource.tsx`, `QuickAddDialog.tsx`, `NewVaultWizard.tsx` | `components/AddSource.test.tsx` "says what an arXiv paper's number looks like" |

Each listed test failed with the new words before the change (the assertions were moved to the new words first).

## The deny-list, extended

| Surface | How | Hits fixed |
|---|---|---|
| Progress (default view) | rendered (`screens/ProgressPlace.plainWords.test.tsx`) | the machinery behind details (above) |
| The goal report | rendered, every line filled (`components/GoalBanner.plainWords.test.tsx`) | above |
| The inspector's learner parts (a topic's starting point in nine states, its controls, the intent control) | rendered and scanned (`components/InspectorLearnerParts.plainWords.test.tsx`) | "in maintenance, the rest of its new items are skipped" → "now it only comes back for review, and its other new questions are skipped"; "learning: practice is the placement" → "being learned: your answers show where you stand"; "in maintenance; waiting for…" → "it only comes back for review; waiting for…" |
| The workbench: the desks, the lesson view, the practice workbench | static scan of every learner string (`copy/denyList.workbench.test.ts`) | "checks here arrive with the next update of your vault" (library); "toggle faceted skim mode", "Scim faceted skim mode" (skim highlights); "ll proposal" (AI-written); "extracted text →", "extracted text unreliable — view original →/region" (the text →; the text may be misread here — view the original →/see the original page); "sidecar unreachable — keeping your steps here…" (LearnLoop's background service isn't answering — …); "the vault was not switched" (library); "DAG" tab (Dependencies); "FormulaDAG" (formula map) |
| The phone app | static scan through `@desktop` (`apps/learnloop-mobile/src/plainWords.test.ts`) | none found |

The static scan is the workbench nouns test's, moved to `src/fixtures/learnerText.ts` so both tests share it without importing each other, and taught to skip a snake_case key, a CSS selector, a comparison or optional chain between expressions, and a type's `>;` running on into the next comment (an apostrophe in JSX text can hide a comment from its blanking). The nouns test passes unchanged.

Allowed with reasons (named in the test): "cold check" on the desks and in the lesson view (the owner's naming decision of 2026-11-23); "synthesis" on the desks (the reader's own one-sentence summary of a section, not the question writer); "marker" in the practice workbench (its step marks, not the Marker engine); the handwriting line naming Settings → Ingestion and a local GLM-OCR server (a fix action, where the glossary allows engine names). "DAG" joined the deny-list (`copy/denyList.ts`). The knowledge map's strip (shown under Progress's details and Under the hood) says "Lately shown on your own ●" and "Change:" for "Recently Moved to ●" and "Delta:" (`TransparencyStrip.test.tsx`).

**Fail-first**: the workbench scan listed the ten deny-list hits above, then the seven "DAG" hits once "DAG" joined the list; the inspector test failed on "learning: practice is the placement" and the review sentence; the strip test on "Lately shown on your own ●".

## The phone

The phone's Progress tab is a placeholder until mobile v2's stage V7 ("Your goals and past answers are coming to the phone in a later update"), and no goal read is on the phone's allowlist (`learnloop_mobile/allowlist.py`, pinned by `tests/test_mobile_allowlist.py`). So Progress in words is not on the phone: `app/progressWords.ts` and `app/goalWords.ts` are pure modules the phone can import through `@desktop` when V7 builds the tab. The phone shows the plan's why details, which are now the plain line (F32). Its strings pass the deny-list.

## Open owner calls

1. F33: the router line on learner screens (unchanged).
2. WB3V-8: Skip against "Not right now".
3. WB3V-7's naming pass: Syllabus/Quest, Working/Distilled, Spine/Trace, Side-Peek, Turn Into, SKIM's labels, the friction chips "parroting · fuzzy why · wall of text · already solid", "Whole Library / Active Goal/Quest".
4. "Deliverable" in the Reader ("your deliverable ▸"): there is no agreed plain word.
5. P10's "Your misses and what came after" (a wrong answer, its follow-ups and the later check): a new surface.
6. Progress: whether to show the plan's next pick as "Next: X"; whether "fading soon" (a crossing within some days) should be said, which needs a number the owner sets; whether a whole-library "on your own" count should be said, and from which classification.
7. Model-written third person in feedback and a lesson figure's goal: a prompt change, identity-pinned.
8. UX-48b's glass-box design call (unchanged).
9. Whether the goal-pace claim's version should move with its wording (above).

## Checks

Listed in the step's report: typecheck, the touched and deny-list vitest files, the whole desktop vitest suite once, the phone suite, the frontend build, the affected pytest files, `ruff check`, `lint-imports --no-cache`, the vault's references regenerated with a second run changing nothing and the four validators.
