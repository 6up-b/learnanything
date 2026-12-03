# UX stage: Settings cleared

The not-started row "Settings cleared" of the UX stages (`refactor-status.md`): F17 and the owner's Nov 8 item. Its definition:

- **F17** (`ux-journey-audit.md` §8, S3): "Settings is an engine room. Seasoned-1 #140-149, retainer-1 #37-41. Model routes, 'Embeddings', 'Decision models', token budgets; no daily amount; the signed-in account shown in full. Fails J7, O3; the owner's Nov 8 item. Also: the Add dialog lists no close control."
- **The owner's Nov 8 item**, identified from tracked files: the criteria page's J7 row cites "the owner, Nov 8: clear the settings page of deprecated utilities", and the audit's inventory (§2.14) lists them: "Older utilities still in Settings (owner, Nov 8: clear them): embeddings backfill, decision models, animation quality, token budgets, per-route model slugs, PDF engine. None is marked retired."
- **Restatements.** The first part's stage 9 ("retired utilities out; a daily amount and spend caps visible; switches the learner can find"), the second part's stage 12 (the same, "the daily amount and spend caps visible (with stage 7)"; seasoned-2 #75-78 "Settings as an engine room", and #94-99: no switches for pictures or step working), the third part's stage 11 ("F17, the owner's Nov 8 item, the daily amount with stage 3"; retainer-3 #54: "model names and technical paragraphs").

Judged against `ux-journey-audit-criteria.md` (J7: settings are a cost, and so is their absence; O3: no jargon on a learner surface without opening details) and the design in `docs/specs/ux_learnloop_v1.md` §7.8 and §8.4 (five learner settings first, everything else under a collapsed *Advanced*).

Branch `ux/settings-cleared`, cut from main `e35c6e3d21`. The desktop's Settings overlay and the Add panel, one read-only field added to the sidecar's `get_settings`, and the wording of one book-card action. **The phone has no Settings screen** (nothing under `apps/learnloop-mobile/src` reads or shows settings), so nothing changed there. No algorithm tag, no migration, no changed default, no removed or renamed config field, no new threshold, no new setting. The ChatGPT sign-in and the OpenRouter stand-in keep their behaviour exactly; only their words changed.

| Commit | What |
|---|---|
| `7b6542ed62` | Status: the progress-words stage's row set to landed (`e35c6e3d21`) |
| `69a335e3be` | `get_settings` carries `[ingest.cost_pause]` read-only; the paused book's action is "See the limit" |
| `2891d2d348` | Settings: the learner's own choices first, the machinery behind details; refusals said in place; explainer video choices hidden while switched off |
| `c6bdf09119` | The Add panel names its own way to close |

Two commits change several exact strings with a short Python script of exact old/new pairs (each asserting its pattern occurs once): `2891d2d348` for the ChatGPT block's wording, the five Reader/notes/hints refusals and the regrouping of `SettingsScreen.tsx` by line ranges (each range asserted by its first line); the diffs are the record of what changed.

## Outcome per finding

| Finding | Outcome |
|---|---|
| F17: model routes, "Embeddings", "Decision models", token budgets on the page | **Fixed**: behind *details* in the simple shell (below); the classic shell keeps everything open |
| F17: no daily amount | **Left**: there is no daily-amount setting to show. Adding one is a new setting; it is the load-steering stage's (`spec_load_steering_v1.md`, LS0 to LS5, owner decisions pending) |
| F17: the signed-in account shown in full | **Fixed in part**: named once (it was in the status line and the account row), on the account row beside *sign out*, where it says which account signs out. Still in full: owner call (below) |
| F17: the Add dialog lists no close control | **Fixed**: "esc ✕" (named Close) at the panel's top right |
| The owner's Nov 8 item: clear Settings of the older utilities | **Fixed as hiding, not removal**: each utility the audit named still has an effect, so none is retired (below); all are behind *details*. Explainer video choices, which change nothing while `[animation] enabled = false`, are hidden then, with a line that says so |
| Stage 9/12: spend caps visible | **Fixed for the daily guard, read-only**: "daily spending limit · $5.00 a day" with what it does and when a book asks first. Settable: **left**, a new control (owner call). The other caps (the hint maps' `max_daily_cost_usd`, figures' and lessons' budgets) are not shown: **left**, the stage named the book card's limit |
| Inventory 2.14: "Raise it" on a paused book opens Settings, which has no cap | **Fixed**: the action is "See the limit" and Settings shows the limit (ledger UX-93) |
| Stage 9/12: switches the learner can find (pictures, step working; seasoned-2 #94-99); Keyboard & help's `shell = "classic"` | **Left**: each is a new setting; owner call |
| retainer-3 #54: "model names and technical paragraphs" | **Fixed**: none on the default view (the deny-list scan below) |
| §7.8's other learner settings (daily time, reading font and size, Today's backdrop, animate the map, library location, search in Advanced, *Grade my answers: with AI · myself* as its own control, *What leaves this computer*) | **Left**: new settings or new controls, outside this stage's limits |

## Each control and its fate

The simple shell's default view, top to bottom, then what *details* opens. "Kept" means unchanged behaviour.

| Control or line | What it does | Fate |
|---|---|---|
| **AI** | | |
| Environment override banner | says `LEARNLOOP_AI_PROVIDER` overrides the AI choices | kept, reworded |
| "You're grading your own answers…" | states the runtime manual-grading choice (it was visible only as "manual" in the grading route's select) | new state line, shown only while grading is manual |
| ChatGPT plan: state line | signed in / not, plan usage granted, usage limit, not eligible | kept, reworded; the account is no longer in it |
| Continue with ChatGPT · waiting for the browser… · cancel · sign out | the sign-in | kept, behaviour unchanged |
| Account row | which account; where the sign-in is kept | kept, reworded |
| Usage limit reached: Manage usage · try again now | | kept |
| in use: Using ChatGPT plan · Manage usage | | kept |
| OpenRouter stand-in: Stop using OpenRouter | ends the session's "Use OpenRouter instead" | kept; the granted task ids moved behind details |
| The plan's profiles (name, model, routes) | | **hidden under details** |
| The plan's note | one sign-in per computer; what counts toward the plan | kept, reworded; the `learnloop.toml` / CLI sentence moved behind details |
| "You're using your ChatGPT plan" · Got it | one-time confirmation | kept, reworded |
| OpenRouter key: state, key box, save, clear | the key the OpenRouter choices pay with (masked as before) | kept; two rows made one ("OpenRouter key"); the `settings.env` path moved behind details; refusal said in place |
| Daily spending limit | `[ingest.cost_pause] daily_cap_usd` and `threshold_usd`, read-only | new read-only line (the field existed; nothing about it changed); the config words behind details |
| **Files you add** | | |
| Text recognition key: state, key box, save | the z.ai key for scans and page images | kept, moved here from Ingestion; "GLM-OCR" behind details; refusal said in place |
| **Reader** | | |
| margin marks: off · fewer · normal · more | the Reader's cue density | kept; refusal said in place |
| also in your books: show again | brings back what was hidden from the line | kept; refusal said in place |
| hidden notes: show again | brings back a hidden note link | kept; refusal said in place |
| your notes: let my linked notes steer suggestions | the notes-gaps opt-in | kept; refusal said in place |
| **Hints** | | |
| help style: let me struggle · balanced · guide me | which hint is offered first | kept; refusal said in place |
| **Appearance** | | |
| color palette | the app's colours, on this computer | kept; a line says what it changes |
| **details ▸** | opens everything below | new (simple shell only; the classic shell shows it all) |
| **Behind details** | | |
| Which AI does each job (was "AI models"): grading, diagnosis, ingest / synthesis, tutor, animation; provider, OpenRouter slug, apply; the `learnloop.toml` note | the per-use-case routes | **hidden under details**; refusal said beside its row |
| Embeddings: status, backfill, model, dimensions, map neighbours, disclosure (read-only) | | **hidden under details** |
| Decision models (read-only) | | **hidden under details** |
| How files are read (was "Ingestion"): PDF engine, native fallback, audio, model capabilities (detect, refresh, apply detected, modality boxes), transcription provider / model / URL / apply, transcription key | | **hidden under details**; refusals said at the section's head (the media rows) or beside their row (transcription) |
| Explainer videos (was "Animation"): renderer, video model, storyboard shots, render quality, target length | | **hidden under details**; hidden altogether, with a line, while `[animation] enabled = false` |
| Build limits (was "Token budgets"): five ceilings, provider limits, apply | | **hidden under details**; refusal said in place |
| Footer "vault + machine preferences" | | reworded: "choices for this library and this computer" |

**Removed:** nothing. **Candidates for retirement:** none. The audit's "older utilities" were checked against the code: `animation.quality` is read by `figures/rich.py` and `content/authoring/concept_animation.py`; the ingest budgets by the build plan, `cli/app.py` and `cli/data.py`; the per-route slugs by every routed call; the PDF engine and native fallback by the import pipeline; `embedding.backfill_enabled` and `map_neighbors_enabled` are live switches shown read-only; the decision models' rows are the router's disclosure (spec §6.2). A field that later proves dead goes through `config/retired.py` and the identity pins, not this stage.

**Entry points.** Ctrl+, / Alt+S, the ⋯ menu, the palette and "Grading isn't working · Fix" open the learner's view (signing in or a key fixes grading; both are on it). A book card's "Set it up" (text recognition) lands on the key, now on the default view. Connect's "Other (advanced) ▸" and Under the hood's Spend & AI routes open Settings with details shown (`App.tsx`, `openDetails`). A book card's "Fix it" ("Maths may look rough in the text view") opens the default view; the PDF engine is under details, which names "how files are read".

## Before and after

| Before | After |
|---|---|
| (footer) vault + machine preferences | choices for this library and this computer |
| AI models | AI (the learner's), and "Which AI does each job" under details |
| LEARNLOOP_AI_PROVIDER=x is set in the environment and overrides every route below. | An environment setting chooses the AI for everything here (LEARNLOOP_AI_PROVIDER=x); the AI choices on this page change nothing while it is set. |
| (nothing while grading is manual, but "manual" in a route select) | You're grading your own answers: LearnLoop's AI doesn't grade them for now. To have it grade again, choose an AI for grading in "Which AI does each job", under details. |
| status · use your ChatGPT plan for routed AI requests | ChatGPT plan · lets LearnLoop's AI work count toward your ChatGPT plan |
| signed in as learner@example.com · plan usage enabled | signed in · LearnLoop can use your plan |
| signed in as … · plan usage not granted | signed in · plan usage not granted: continue with ChatGPT to allow it |
| learner@example.com · saved in a private file / the OS keyring | learner@example.com · sign-in kept in a private file on this computer / your system's keyring |
| OpenRouter is standing in for ChatGPT for the rest of this session (tutor_qa); it charges your OpenRouter account. | the same without "(tutor_qa)"; the ids return under details |
| Signs in once for this computer; the sign-in stays in your LearnLoop config folder, never in a vault. Route a task to a chatgpt_plan profile in learnloop.toml (see …). This is separate from any LearnLoop charges: requests on a chatgpt_plan route count toward your ChatGPT plan. | You sign in once on this computer; the sign-in stays in LearnLoop's settings here, never in your library. What LearnLoop asks ChatGPT counts toward your ChatGPT plan, not toward any LearnLoop charge. (The `learnloop.toml` sentence under details.) |
| AI requests that LearnLoop routes to a chatgpt_plan profile use your ChatGPT plan. | LearnLoop's AI work that is set to use ChatGPT now counts toward your ChatGPT plan. |
| OpenRouter API key · status (/…/settings.env) · set key | OpenRouter key · pays for AI work with your own OpenRouter account (the path under details) |
| openrouter key saved (ready) / (missing_key) · openrouter key removed | OpenRouter key saved / OpenRouter key saved, but LearnLoop can't use it yet · OpenRouter key removed |
| (no spending limit anywhere) | daily spending limit · $5.00 a day · when AI paid per use (an OpenRouter or z.ai key) has cost this much today, getting books ready pauses until tomorrow; your ChatGPT plan never pauses it · a book that would cost more than $1.00 to get ready asks you first |
| text recognition key · z.ai · reads scans, page images and maths (GLM-OCR); asks once before a whole file is sent | text recognition key · z.ai reads scans, page images and maths in what you add; LearnLoop asks once before a whole file is sent |
| reading scans and page images with your own GLM-OCR server | your own text recognition server reads scans and page images |
| color palette | color palette · the app's colors, kept on this computer |
| Ingestion / Animation / Token budgets | How files are read / Explainer videos / Build limits (under details) |
| (animation off: every control shown) | Explainer videos are switched off in this library ([animation] enabled = false in learnloop.toml), so their renderer, quality, length and video model change nothing. |
| loading settings… (for ever, after a failed read) | Settings couldn't be read: {the reason} |
| (book card) Paused — today's AI budget is used · Raise it · Or wait until tomorrow. | Paused — today's AI budget is used · See the limit · It starts again tomorrow. |
| (Under the hood, Spend & AI routes) spend caps, per-route models and provider limits live in Settings for now. | Settings shows the daily spending limit (read-only; set in learnloop.toml) and, under its details, per-route models and provider limits; this opens it with details shown. |
| (Add panel) no close control | esc ✕ (Close) |

## Refusals said in place

Before, a refused save in Settings went to the shell: in the simple shell to the newest notice at the top of the overlay, in the classic shell to its toast; the Reader, notes and hints rows sent their refusal through the success notice (`onToast`). On a page of eight screens the top is out of sight of the control. Now each refusal is a red line (`role="alert"`, `PlainParts.RefusalLine`) under the row or block that was refused, cleared when that control is used again. The ChatGPT sign-in keeps its reporting (wording only there). Success notices are unchanged.

## The deny-list, extended

`screens/SettingsScreen.plainWords.test.tsx` renders the simple shell's default view with every part filled (a signed-in plan with a profile and a granted task, the environment override, manual grading, both keys saved, a hidden book and note, the notes opt-in, adaptive hints) and scans its text with `findJargon`, plus a list of machinery the deny-list does not hold: `learnloop.toml`, the key file's path, model names, profile and route ids, "Embeddings", "Decision models", "Token budgets", "dimensions", `[ingest`, "codex", "GLM-OCR", "profile", "slug", "model capabilities", "storyboard", "manim", "apply", "route" as a word. The overlay's frame (its footer) is scanned too. Behind details, the glossary's exception applies: machinery and engine names are allowed there (spec §9, "in Settings and details only").

**Fail-first.** At the base the scan found ten deny-list terms on the default view: "vault", "ingest", "inventory", "synthesis", "shard", "token", "misconception", "codex", "marker", "OCR"; every other case of the file failed (no details control, no spending limit, no in-place refusal, the failed read still "loading settings…", the Add panel's "Close" missing). `tests/test_settings_sidecar.py::test_get_settings_reports_the_daily_spending_limit_read_only` failed with a `KeyError` on `costPause`; the three "Raise it" assertions of `tests/test_ux_phase1_review_fixes.py`, moved to "See the limit" first, failed.

## Tests

| File | Cases | What |
|---|---|---|
| `screens/SettingsScreen.plainWords.test.tsx` (new) | 15 | the default view in plain words; the spending limit (set, and none); details brings the machinery back; opened for the advanced choices; classic keeps everything open; explainer videos off; a refused key beside the key; a failed read said; the footer; five Reader/notes/hints refusals beside their control |
| `screens/SettingsScreen.test.tsx` | 4 | unchanged assertions; now opened with details (where the embeddings, decision models and routes are), and the route selectors are taken from "Which AI does each job" (the palette's select now comes first on the page) |
| `screens/reader/hiddenNotesSettings.test.tsx` | 1 changed | "a failed show-again says why and keeps the row": the reason is now an alert beside the list, not a notice (`onToast` not called): a deliberate change of where the refusal is said |
| `components/AddSource.test.tsx` | 1 new | the Add panel's Close |
| `copy/denyList.test.tsx` | fixture | the paused card's action label |
| `tests/test_settings_sidecar.py` | 1 new | `get_settings` reports the daily spending limit |
| `tests/test_ux_phase1_review_fixes.py` | 3 changed | the paused card's action is "See the limit" (a deliberate wording change) |

`fixtures/settings.ts` (new) holds a filled Settings payload for the screen's tests.

## Open owner calls

1. The signed-in account's address: named once now; show it masked (or only on hover), or keep it in full?
2. The daily spending limit: make it settable in Settings (a new control over an existing field), or keep it read-only with the `learnloop.toml` route under details?
3. Switches a learner can find: pictures (figures) and step working, and the classic shell (Keyboard & help still says to edit `[ui] shell`). Each is a new setting.
4. §7.8's other learner settings (daily time with load steering; reading font and size; Today's backdrop; animate the map; library location; search inside details; "Grade my answers: with AI · myself" as its own control; "What leaves this computer").
5. Whether the read-only Embeddings and Decision models belong in Settings' details at all, or under Under the hood (they are disclosures, not choices).
6. A book card's "Fix it" for rough maths opens Settings with details closed; the PDF engine is under details. Open details for that one action, or say the fix on the card?

## Checks

- `npm run typecheck` (desktop) clean; the phone's `npm run typecheck` clean (it reads the shared `api/dto.ts`, which gained an optional field).
- The whole desktop vitest suite once: 446 files, 4668 tests passed. `npm run frontend:build` built.
- `scripts/affected_tests.py --base e35c6e3d21` (762 files) with the gate's named files, 768 in all, in eight chunks at `-n 4`: 15,090 passed, 47 skipped, 5 xfailed, none failed.
- `ruff check` clean; `lint-imports --no-cache`: 55 contracts kept; `scripts/check_gate_partition.py`: 35,956 collected (landing 35,890 + arc_close 66).
- The vault's references regenerated after the last source commit; a second run changed nothing; the four validators exit 0.

The phone's vitest suite was not run: nothing under `apps/learnloop-mobile` changed, and its scan does not read the files touched here.
