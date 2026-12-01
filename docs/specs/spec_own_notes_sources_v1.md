# Own notes as sources v1: a folder or deck, in the learner's words

**Status:** draft v1, 2026-12-01. Spec only; no implementation or owner decisions claimed. Code read at `a45c878b27` on `docs/ux-stage-specs`. Migration numbers and any immediate-successor tags are assigned at landing.

**What this is.** The build spec for “Own notes as sources” in `docs/reviews/refactor-status.md` §“UX journey audit: fix stages”: F27/P18, one notes folder or deck as one source, links between notes and the learner's wording kept. The supported notes journey must include Org, Markdown, Obsidian vaults, flashcard decks and lecture notes. Outside edits, question provenance and a way out are part of F27, not optional follow-up polish.

**Sources read:** all of `docs/reviews/ux-journey-audit.md`, `docs/reviews/ux-journey-audit-2.md`, `docs/reviews/ux-journey-audit-3.md`, `docs/reviews/ux-journey-audit-criteria.md`; `docs/reviews/refactor-status.md` §“UX journey audit: fix stages”, §“Second audit” and §“The first evening, finished”; `docs/algorithm-change-playbook.md`; house form in `spec_reader_workbench_v2.md` and `spec_teacher_v2.md`. Architecture route: `docs/learnloop-architecture-vault/Home.md` → `Maps/User Journey Map.md`, `Workflows/Import Canonical Sources.md`, `Architecture/Content Pipeline.md`, `Workflows/Goals Exams and Certification Workflow.md`, `Concepts/Goals and Certification.md`, `Concepts/Scheduling and Selection.md`. Repository-relative code paths below are the authority for what exists.

---

## 0. The design on one page

1. **Add → Your notes** accepts a folder, an Obsidian vault, a deck or a lecture note. One folder/deck is one Library source, with individual notes/cards inside it, not a shelf full of accidental “books”.
2. Files remain where they are. LearnLoop retains immutable imported revisions, preserving wording and links, and follows later edits through new revisions. It does not become the editor or write corrections back.
3. Importing is enough to read and search. Practice uses the normal source-to-question path. Importing cards is an explicit request to keep front/back structure, with the original front and answer separately preserved. Importing either kind manufactures no evidence of knowing it.
4. A question says **From your notes** or **From your deck**, names its note/card and opens the exact revision/passage that supplied it. Reading/help and a later cold check remain distinct.
5. A possible contradiction is a quiet, attributed cue with exact quotes from both sources. It never edits the note, certifies correctness or promises all errors have been found.
6. The desktop owns ingestion, watching and work. The phone reads the same registered source/provenance services and ordinary practice; it does not crawl the learner's folders or run its own importer.

## 1. Binding owner direction and boundaries

Frictionless defaults, glass box on demand, no jargon in learner-facing text; use **companion**, **pad**, **saved question** and **cold check**. Distinguish learner wording, source quotations and model suggestions visually. A learner's unusual wording is not an invitation to rewrite it. Corrections remain suggestions with their provenance.

No hand-set semantic weights, confidence cutoffs, similarity margins or mastery discounts for “personal notes”. Reuse existing learned judgments and authoring gates; any new predictive parameter must have a documented seeded prior and learning source. Link identity uses syntax and stable IDs, not a guessed fuzzy-match threshold. No new kill switch.

Exam and held-out material is never exposed by import preview, link traversal, search, cue, model context, export of generated help or phone caching. Apply the existing central protection rules at every boundary; a local link is no permission to reveal its target. Reading a note, importing a deck, retaining its review history or accepting a correction never certifies knowledge. Keep evidence states separate. Learning continues after any course or goal date.

**In scope:** one grouped source; Org/Markdown/Obsidian links; preserved note/deck wording; ordinary practice entry and exact provenance; safe outside-edit following; contradiction cues; portable export and disconnect/remove. **Outside:** a general note editor, bidirectional sync, modifying the original files, importing a whole machine, executing Org blocks or Obsidian plugins, inventing a second spaced-repetition scheduler, automatic mastery from another app's ratings, or a universal truth-checking service.

## 2. What exists today, and what must be built

| Area | Exists in this checkout | Missing work |
|---|---|---|
| File input | `apps/learnloop-tauri/src/components/useSourceFileDrop.ts:pickSourceFile` and `pickSourceFiles` use `directory: false`; a multi-file Add makes separate sources. `src/learnloop/ingest/source_kinds.py:SOURCE_KINDS` includes Markdown/text, caption files, PDFs, audio and images. | Folder/vault and deck entries; Org as a recognized structured input; one logical source instead of one card per file. |
| Text fallback | `src/learnloop/ingest/resolution.py:resolve_source` can classify an existing non-binary file of an unlisted suffix as `textfile`. `src/learnloop/content/pipeline/import_jobs.py:default_extract` otherwise sends text through `markdown_to_ir`. | A raw Org/CSV file may already enter through a supplied path, but that is not Org structure, working note links or deck import. The picker does not advertise those formats. |
| Structure and snapshots | `src/learnloop/ingest/extractors/normalizers.py:markdown_to_ir` creates paragraph blocks and heading units; it recognizes Markdown headings, not Org headings. `src/learnloop/content/pipeline/import_jobs.py:handle_import` and `src/learnloop/content/pipeline/runner.py` supply durable revision/extraction jobs. | Group manifests, member identity, Org parsing, link resolution and card structure. Do not concatenate the folder into an anonymous Markdown paragraph. |
| Lecture material | `src/learnloop/content/pipeline/import_jobs.py:default_extract` detects standalone caption formats and uses `src/learnloop/ingest/transcripts.py` plus `transcript_to_ir`; normal PDF/image/audio routes already exist. | Present a lecture note/transcript as notes with its attribution. Reuse these routes, timing and upload rules; no new transcription system. |
| “Your notes” today | `src/learnloop/source_retrieval/vault_notes.py` searches Reader annotations with learner text and capture-inbox items. `src/learnloop/source_retrieval/note_links.py` and `src/learnloop_sidecar/handlers/notes.py` link them to passages/topics, with hide/undo and protection. | This is an existing, partly hidden linking feature, **not external folder ingestion**. It must remain separate from a learner deliberately adding a source. |
| Note semantics | `tests/test_notes_never_read.py` fences linked-note tables from source/generation/evidence readers, with named Teacher and opt-in learner-text-gap exceptions. `src/learnloop/source_retrieval/note_gaps.py` owns that latter path. | Do not turn `learner_notes` into a canonical generation corpus, or treat an entire imported note as a new learner answer/emission. |
| Source provenance | Source artifacts/revisions/extractions/blocks already exist; `src/learnloop/content/sources/span_aliases.py` resolves citations across readings, with stale/unresolved states. `src/learnloop/ingest/reanchor.py` never silently resolves ambiguous anchors. `apps/learnloop-tauri/src/components/OpenInSource.tsx` already opens cited spans and records exposure; `PracticeScreen.tsx` uses it for the original page, and `FeedbackScreen.tsx:SourceRefCard` offers open source. | Extend existing provenance/opening to member/card identity and make “From your notes/deck” discoverable. Do not build a second source viewer or claim general open-source support is absent. |
| File changes | `src/learnloop/content/pipeline/add_source.py` has changed/missing-original and changed-after-read card states. Its asset-hash reuse also detects duplicate file contents across locations. | Following a folder's member edits, new/deleted/renamed files and re-importing a deck as a coherent source; portable export and explicit disconnect. A changed-file warning is not sync. |
| Protection | `src/learnloop/content/sources/exam_material.py` centralizes exam/held-out predicates; `src/learnloop/source_retrieval/section_coverage.py:CoverageGuard` rechecks at request/publication boundaries. | Propagate those identities and marks through group manifests, member links, revised readings and all new preview/export paths. |

### 2.1 Where the audit needs qualification

The first audit's “single .md files only” is narrower than the actual text/caption/PDF support. The backend's non-binary fallback can accept an unlisted text suffix, including an Org file supplied by path, but does not understand Org. No folder, Obsidian link graph or structured deck capability was found in the source-kind table, picker, classifier or extraction dispatch. F27 therefore remains a real missing journey, not just a hidden folder button.

The historical inventory also calls personal notes “allowlisted”; current `vault_notes.py` explicitly reads vault annotations/captures, not external folders. Historical snapshots remain history, not a live external note index. The third audit's “as-you-read only after a finished section” is also historical: `refactor-status.md` records first-evening step 4's seen-passage topic trigger. This spec must use the current source practice path rather than reinstating the older completion gate.

## 3. Dependencies and ownership

- **Course setup stage:** owns course identity and source membership. With one current course, default to it; with more than one, show **Add to …**; leave unrelated notes as Other learning. The grouped source contract does not equate course with subject or source set. Build parsing/group storage independently, but course-facing completion waits for that shared contract.
- **Reader workbench v2:** owns source windows, unified search, exact return, the companion, pads, saved questions and passage cues. Add imported members and link targets to its source adapter/search, not a separate notes workbench. Basic import/read/practice/provenance can land before contradiction cues; mark the latter pending until that cue interface exists in code.
- **Source pipeline:** keep its lease fencing, immutable revisions, paid checkpoints, consent and normal authoring/proposal gates. Long work uses durable jobs. No modal must wait for a whole folder's questions.
- **Existing notes linking:** retain its current corpus and exclusions. An explicit imported source has its own artifact identity; do not broaden the linked-note tables' readers as a shortcut.
- **Load steering:** generated or imported practice contributes through the normal practice population and duration estimator once eligible. No independent deck budget or scheduler. The two specs share course IDs but neither depends on the other to parse/read material.

## 4. What the learner sees, step by step

### 4.1 Bring in a folder, vault or lecture notes

1. Open **Add → Your notes**. Visible choices: **Choose a notes folder**, **Choose a deck**, **Choose a file**. A folder drop uses the same flow. Cancellation leaves the Library unchanged.
2. Choose the root once. Show **“Your notes stay where they are. LearnLoop keeps a copy for reading and follows changes.”** Name the source from the folder; allow rename without changing identity. Default the course using §3. A collapsed **What's included** lists recognized notes, unsupported entries and any issues; no pipeline settings, weights or token budgets.
3. Begin the import immediately with safe defaults. One Library card says **“Getting your notes ready · You can keep using LearnLoop.”** Open the first readable note without waiting for all question work, using the ordinary source opening behavior. A local outline/read needs no model; generation/search by meaning uses the existing consent and connection path. No repeated new AI permission invented here.
4. Open the source. Its contents list note titles/headings in the folder's recognizable relative organization; an Org file keeps heading hierarchy, math, lists and source blocks as text. A lecture note keeps the original paragraph wording; timed captions keep their timing. **“Your words”** marks learner-authored content. Models' prose is separately labelled.
5. Follow a note link. It opens the target note/heading beside the origin, or in the phone's existing source reader with one-step Back to the exact origin. Ambiguous and missing targets say **“Choose which note”** or **“This linked note wasn't included.”** No silent best guess and no automatic import outside the chosen root.
6. Read/search straight away. Questions arrive through the existing source path as supported passages are seen and topics become ready. Today says what is being written, ready, held or failed; “Imported” must not mean “practice is ready”. Closing the import view does not cancel durable work.
7. In practice, the question has **“From your notes · {note title}”**, with **Open source**. The action opens the cited revision/span, retains the draft and provides a return. On a cold check, show the existing “opening help makes this practice with help” choice **before** revealing a note that contains the answer. Never open a protected target at all. Answer alone later through ordinary cold-check eligibility; merely reading the note cannot certify it.

### 4.2 Bring in a deck without flattening it

1. Choose a deck, or add a file with an unambiguous front/back structure. Show the detected form in place: **“These look like flashcards. Kept as cards · Read as text instead”**. Keeping cards is the recommended default; the alternative is reversible before publication. Ambiguous columns/structure get one small mapping choice, not guessed answer boundaries.
2. One source opens with card fronts. Answers remain separate, behind **Show answer** in the source viewer. Card wording, math, field order, tags and stable source-card IDs survive import. An imported answer is labelled **“Answer from your deck”**; a model's explanation never replaces it silently.
3. Keeping as cards requests ordinary practice from those fronts/backs through the existing item authoring/validation path. Preserve exact front/back content and provenance even if validation must hold a card for review. Any proposed rubric or explanation is explicitly model-authored. Do not split, paraphrase, reverse or generate siblings merely because cards were imported.
4. Today offers eligible questions from the deck in the same plan as other material. Reading/revealing a back records exposure through the shared path. A previously seen or revealed card is not called a fresh cold measurement. A question must meet ordinary admissibility before it can ever be a cold check; a new delayed surface may be needed.
5. If the file contains review history, say **“Past reviews kept with the import; they don't count as checks here.”** Default to retaining it as provenance/export data only (decision 3). Never convert repetitions, ease, intervals or another app's “known” label into LearnLoop certification, FSRS state or backdated answers.

### 4.3 A possible mistake in a note

1. When the Reader's existing cue/judgment path finds an apparent conflict in available sources, a quiet margin marker appears. No notification count or mandatory correction flow.
2. Open it: **“These sources may disagree”**, followed by the exact note quote and exact other-source quote, their titles/revisions and **“LearnLoop's model connected these.”** Keep the learner's own text first. Quotes must resolve to those revisions; unsupported paraphrases are not quotes.
3. **Open beside**, **Ask the companion**, **Not a disagreement**, and **Dismiss** use existing source/companion/cue mechanics. **Teach me this** opens a Teacher lesson. Dismissal/undo is remembered for this pair of versions. No action changes the original note. A correction the learner wants to keep goes into a pad or is made in their own editor.
4. An apparent contradiction is not a verdict about knowledge or the source's truth. Do not silently change a card key or publish a disputed assertion as a checked answer. Route affected proposed question content through the existing review/authoring gate until resolved; ordinary unrelated content continues. No fixed disagreement score or “verified note” badge.
5. With no model or no matching source, show no claim that errors have been checked. The planted-error walk becomes a test for a **specific detected pair**, not a promise that every imported error will be caught.

### 4.4 Outside edits and the way out

1. Source details show **“Following changes from this folder”**, **Check for changes**, **Stop following**, and **Export**. The location is a runtime local binding, never a tracked example or machine path in repository documents.
2. A changed file creates a new revision, updates its readable head when publication succeeds and shows **“Updated from your files · Previous version”** quietly. No changes to files on disk. New work uses the new revision only after its ordinary content gates; existing answers/contracts/citations remain bound to the old one.
3. Deleted or moved notes are not silently erased. Say **“No longer in your folder; the imported copy is kept.”** New work stops using the removed member; old citations still open their retained revision when permitted. A uniquely identifiable rename keeps identity; ambiguity stays unresolved. Do not schedule all cards again after a filename change.
4. If the root is missing, unreadable or disconnected: **“Couldn't check for changes. Your imported notes still open · Locate folder / Try again.”** A partial read failure keeps the previous published version, reports which member failed under details and retries just that work. Unsupported files stay excluded with a reason.
5. Stop following only detaches the local binding and keeps the source/history. **Remove from Library** is separate: stop future source use and associated new work, retain historical provenance/evidence, offer Undo. Never delete the learner's original folder/deck.
6. Export a portable copy of the selected imported revision: original Org/Markdown/lecture-note bytes or deck front/back data, attachments actually imported, and a manifest of relative paths, stable IDs, revisions and unresolved links. Separately identify model-authored additions if included. This is not a table dump or a promise to reconstruct another app's private database. Protected content is withheld; export cannot bypass exam marks or cold-check help rules. If an original container cannot be exported without protected parts, refuse that container rather than returning its raw bytes. A request that cannot export safely says why, without a target excerpt.

## 5. Content, identity and links

### 5.1 One source, many addressable members

Use the existing artifact → immutable revision → extraction → unit/span chain. Add a **group manifest** over member artifacts/revisions rather than treating a source set as the group: source sets already pin pedagogical role/scope, and changing that meaning would affect exam protection.

The Library's logical source points to a manifest revision. Each manifest entry has member identity, relative logical location, authored title/format, asset/revision/extraction IDs, inclusion/tombstone status and recognized link targets. Every citation carries group/member/revision/extraction/span (or deck card/field) identity. No bare “line 12 in the latest file” reference. Existing aliases may resolve old spans; ambiguous changes preserve the old reading with a plain changed-text message.

Prefer an authored stable note/card ID when present and unique; otherwise allocate a stable import member ID. Keep filename and content hash separate from identity: renames and duplicate contents are not the same question. Do not merge equal short notes/cards by content alone. A manifest fingerprint plus operation ID makes a retried import idempotent; re-importing the same bound root updates the existing source. Identical standalone-file reuse in `add_source.py` is useful precedent, not authority to collapse distinct cards.

Retain exact bytes separately from rendered text. Parsers may map syntax into display blocks, but must preserve original wording, math, links and source offsets. Extraction identity includes parser/link-resolver versions; old readings are never overwritten when a parser improves. An unrecognized Org construct displays verbatim with a plain limitation; do not summarize it away.

### 5.2 Initial link contract

Resolve these **inside the selected group** (decision 2):

- Markdown relative note links and heading fragments;
- Obsidian `[[note]]`, `[[note#heading|label]]`, aliases and block targets where the imported note supplies that block ID;
- Org `[[file:note.org::*Heading][label]]`, relative file links, `id:` links and custom-ID targets defined in included notes.

Preserve the authored label and raw target alongside resolved identity. Resolve exact explicit ID/path first. A title/alias-only link with multiple valid targets asks once and records the choice for that link/revision. Broken links stay visible. Inline embeds may display the same protected target through the existing source renderer; they must not create an untracked copy of target text. Executable blocks, scripts, transclusions outside the group and plugins never run. External web links remain links; no recursive fetch by following them.

Reading a link list, showing a thumbnail or indexing a note must not record the target as read or reveal a card back. Actual viewing/revealing uses the existing exposure/seen-passage machinery. Retain origin position and draft while opening targets; pad references remain references, not an implicit submission.

### 5.3 Local following and publication

Bind only the selected root or deck on the desktop. Enumerate recognized content, without reading excluded configuration, environment, credential or plugin files. Skip hidden application metadata and links that escape the root. No recursive expansion through symlinks, Org includes or note links. Store host-local roots in local binding state; portable manifests/exports contain relative logical locations, not machine-specific roots.

Default: follow changes while the desktop host runs, reconcile at host startup/source open, and provide explicit Check for changes (decision 4). Use content hashes and existing durable jobs so unchanged members are not reparsed or regenerated. Coalesce notifications; watching is not a new polling service on the phone. A file changed while being read retries against a stable snapshot; it cannot publish mixed bytes as one revision.

Publish a coherent manifest head atomically after changed members and link metadata are ready. Readable completed members may be previewed during import, but partial failure must not relabel the whole group as current. Fence old jobs against the manifest head and job lease. Re-check protection at final model admission, indexing, preview, publication and export. A newer mark or source revision makes a stale result ineligible for publication. Existing paid-call receipts remain immutable.

### 5.4 Protection and evidence

`src/learnloop/content/sources/exam_material.py` remains the authority. Preserve member-level revision/extraction identity and scope marks; a group or deck wrapper cannot launder a protected child into an unmarked ordinary source. Uncertain protection fails closed, including aliases and cached link previews. No held-out question, answer, quote, cue or embedding is emitted through the new services. A notes source is not a way to attach exam solutions as ordinary teaching material.

Exam pools and sessions remain `src/learnloop/goals/exam_pool.py` / `exam_session.py`. Imported **graded work** stays the course-setup stage's flow over `src/learnloop/goals/exam_seeding.py`; deck review logs are not exam outcomes. Do not call `seed_exam_attempts` to manufacture a card's prior mastery. Reading and import write source/exposure records as appropriate, never attempt/evidence rows. Practice answers use the normal frozen assessment contract, grade, projection and scheduling pipeline. A revision cannot change what an older answer was graded against.

## 6. Data and RPC changes

All new names here are **proposed**, to be reconciled with the source API at implementation.

| Data | Role and essential meaning |
|---|---|
| Group manifest revisions | RAW_LEDGER: immutable group/member/revision membership, stable IDs, authored names, relative logical locations, formats, tombstones and parser versions; raw bytes use existing source storage. |
| Manifest publication events | RAW_LEDGER: selected coherent head, prior head, operation ID and publication time. The active group/member index is DERIVED, with one rebuild owner. |
| Local bindings | WORKFLOW: host-local root/deck binding, group ID, follow/detached state and last scan outcome. Not exported, not part of content identity and not evidence. |
| Link syntax and resolutions | Syntax comes from immutable extraction/manifest content. Exact resolutions are DERIVED with one rebuild owner; learner disambiguations are append-only RAW_LEDGER events. Record unresolved/ambiguous/withheld separately. |
| Deck mappings | RAW_LEDGER import mapping: stable source-card ID, front/back field spans and proposed/published practice item IDs. Answer/rubric provenance and content versions remain in the normal authoring contracts. No imported review modifies memory state. |
| Operation receipts | RECEIPT keyed by operation ID/request hash. Retried add, detach, remove, undo or mapping choice returns the original outcome; changed payload under the same ID is refused. |
| Contradiction cues | Reuse the Reader's cue/judgment storage with both cited revisions, exact quote anchors, judgment/prompt version and learner dismissal/undo. Add a relation type only if absent; do not create a parallel truth ledger. |

**RPC surfaces:**

- `notes_source.add`: desktop-only folder/file/deck binding and optional course; returns a group handle and durable job immediately. Reuse source-kind capability discovery, not suffix lists copied into each frontend.
- `notes_source.view`: one source's members/cards, inclusion/link/change states and safe provenance, through existing paginated source reads. No desktop root in a phone reply.
- `notes_source.refresh`, `notes_source.detach`, `notes_source.remove`, `notes_source.undo`: durable/idempotent mutations with expected manifest head and operation identity. Remove has no delete-originals parameter.
- `notes_source.resolve_link`: source/link/revision handles to safe target or explicit missing/ambiguous/withheld state. Learner resolution is a separate idempotent write with expected revision; it does not auto-follow a filesystem path.
- `notes_source.export`: desktop-only request by group/revision handle, producing a portable artifact through existing safe export/file-save handling. Long export uses a job; no arbitrary read path from phone parameters.
- Extend **normal practice/source DTOs** with exact source handles, authorship and an Open source action whose eligibility is checked at reveal time. Keep protected text out of initial DTOs. Reuse the ordinary help-conversion/exposure service when opening a source during a cold check, rather than marking it assisted only afterwards.

Register in `src/learnloop_sidecar/registry.py`; add desktop passthroughs/types in `apps/learnloop-tauri/src-tauri/src/commands.rs`, `apps/learnloop-tauri/src/api/client.ts` and `dto.ts`. Phone access is explicitly allowlisted in `src/learnloop_mobile/allowlist.py`: safe handle-only read/link/provenance actions and ordinary practice, with the same host protection. Folder binding, file-save/export paths and scanning stay on desktop. The phone says **“Add or reconnect your notes on the desktop”** when that action is needed; it keeps ordinary cached permitted reading when offline.

Do not change existing `notes.search` to mean both linked personal emissions and imported canonical sources. Unified workbench search can present both with honest authorship/kind labels and their own provenance.

## 7. Persisted meaning, migrations and undo

Follow `docs/algorithm-change-playbook.md`. New storage is not by itself a reason to reinterpret evidence; new admissibility/answer semantics is.

| Slice | Meaning decision | Migration/tag |
|---|---|---|
| ON0–ON2 grouping, parsers, links and read/export | New content identities/reader capabilities, no mastery or old-source reinterpretation. Original files and prior extractions remain unchanged. | Schema migrations for manifests, binding, publication/resolution/operation records; explicit roles/rebuild owners. New parser/resolver identity pins. No global algorithm successor for reading new content alone. |
| ON3 follow edits | New revisions, current-head publication and invalidation; existing evidence stays bound to its original contracts. | Storage as above; no successor if publication merely follows existing source revision semantics. Any change to old marks/anchors or historical item admissibility must be separately reviewed/tagged. |
| ON4 card practice and source reveal | Preserving cards introduces a new item publication path; the cold-check source-opening action may change assistance/exposure admissions. Content-only card creation under exactly the existing contracts is not a scoring change. | Immediate-successor activation for any new serving/assistance/admissibility behavior; migrate mapping/provenance fields. Pin authoring prompts/identities. Prove parity if the implementation claims the existing reveal path covers it with no semantic change. Do not silently reuse a tag. |
| ON5 disagreement cue | A displayed hypothesis with citations is display-only. Holding newly proposed disputed question content uses authoring review, not retrospective grade correction. | Cue storage/prompt version as needed, no scoring tag for display. If it changes ongoing item eligibility, existing key meaning, or diagnosis inputs, split that behavior into its own immediate successor before shipping it. |
| Review-history import | Default: provenance/export only, not events consumed by learning. | No learning tag for inert retention. Feeding it into evidence/memory is explicitly outside v1 and needs a separate versioned channel/rebuild design. |

Allocate migrations at landing; preserve every existing constraint, index and trigger. Classify all new tables in `src/learnloop/db/table_roles.py`; one rebuild owner per DERIVED table. Immutable ledger/receipt rows must survive replay. Each needed successor gets the algorithm chain constant, `ops.upgrades.UPGRADES` activation and writer fence, `EXPECTED_ACTIVATIONS`, effective-default golden review and deliberate identity-pin update. Use copied synthetic databases for shadow deltas, replay completeness, rebuild equivalence, foreign keys, doctor, interrupted activation recovery and a second idempotent rebuild. Do not read or upgrade a learner vault to validate this spec.

No kill switch. Before activation, a landing can be reverted. After a meaning change has activated, restoring old behavior takes a successor or pre-upgrade copy, never a tag rollback. Disconnect/remove/undo are content workflow events; they do not erase answers, old citations, exposures or imported bytes needed to interpret history.

## 8. Build steps, one landing each

| Step | Delivers | Depends on | Acceptance |
|---|---|---|---|
| **ON0 — grouped source foundation** | Immutable manifests/member identity, local bindings, publication/receipt contracts and host-only add/refresh jobs; no UI dependency. | Existing source pipeline | Retry writes one group/revision; partial failure keeps coherent head; old leases cannot publish. |
| **ON1 — notes folder and Org reading** | Add entry/folder picker; Org and Markdown parsing, one Library card/contents tree, lecture-route reuse, authorship/wording preservation. | ON0; course contract for course assignment | Folder/vault becomes one source; first note reads before questions finish; unsupported forms remain visible as limitations. |
| **ON2 — links, search and portable exit** | In-group Org/Markdown/Obsidian resolution, safe open/return, workbench source search, export/detach/remove/undo. | ON1; workbench source/search interface | Broken/ambiguous/protected links have honest states; export preserves wording/relative links; originals never change. |
| **ON3 — follow outside edits** | Host watcher/startup reconciliation, per-member incremental revision jobs, deleted/renamed states and coherent publication. | ON0–ON2 | Unchanged members do no work; outside edits update reading without changing historical attempts; reconnect/detach work. |
| **ON4a — structured deck import** | Front/back parsing/mapping, separate answer display, raw card/history preservation and ordinary authoring proposals. | ON0–ON1; decision 1 | One deck source; no flattening, paraphrase or mastery import; invalid cards held with a reason. |
| **ON4b — practice and exact provenance** | Publish eligible deck items through existing gates; From notes/deck and Open source in ordinary practice on desktop/phone; cold reveal handling and any required successor. | ON2, ON4a; course contract | A question opens the exact cited revision, retains the draft and says before help converts a cold check; no protected content leaks. |
| **ON5 — possible disagreement cues** | Two exact source quotes through Reader cues, remembered disagreement/dismissal/undo, no writeback. | ON2–ON3; Reader cue contract | Synthetic planted conflict yields an attributed possible-conflict cue; model outage never becomes a “checked” verdict. |

Each landing records what is built, dependencies still pending and the relevant walk results in `docs/reviews/`. ON0–ON3 may proceed independently of deck-format implementation; ON5 is not silently claimed complete before the Reader's cue dependency is satisfied.

## 9. Tests and walk acceptance for the build

Use project-authored synthetic fixtures only: a small Org/Markdown folder, Obsidian-style linked notes, lecture text/captions and front/back deck, with no learner material. Implementer tests extend the current source-kind/import, notes-boundary, reanchor, protection and frontend suites; no tests are run by this documents-only task.

- `tests/test_source_kinds.py` and source-ingestion tests: capability table/picker agreement; Org headings/links/IDs/math/source blocks; Markdown headings; transcript timing; group/member identity; supported and unsupported deck mappings. Compare retained original bytes and exact front/back wording, not just generated summaries.
- Import/retry/publication tests: one operation retried, changed payload under ID, interrupted worker, changed file mid-read, startup reconciliation, unchanged member reuse, added/deleted members, unique and ambiguous renames, duplicate short notes/cards and cross-root links. No configuration/credential/plugin contents enter manifests or prompts; originals stay byte-identical.
- Link tests: relative/ID/alias/heading/block targets, duplicate aliases, missing target, external link, embed, symlink escape and a target whose protection changes mid-request. No link preview marks its target seen. Back restores origin/selection/draft on both frontends.
- Protection/exposure tests: exam/held-out sentinels never appear in preview/search/cue/export/model payload/phone cache, including old revisions and alternate links. Reimport cannot drop protection. During a cold check, Open source warns first, conversion and exposure happen exactly once through the shared service, and the cold duty is not falsely satisfied.
- Preserve `tests/test_notes_never_read.py` and `tests/test_notes_vault_search.py` boundaries: old linked annotations/captures still behave as before. Importing a source writes no attempt/claim/mastery/certification row; imported deck review history remains inert. Actual card answers use existing assessment contracts and replay equivalently.
- Provenance tests: a question cites a note/card field; edit/rename/delete that member; the old attempt still opens its original permitted revision and uses its original answer contract. Missing/unresolved anchors never point silently to “latest”. A held card's model rubric is not represented as learner wording.
- Cue tests use fake judgments: exact paired quotations, stale pair ignored, no source available, no model, contradictory card proposal held for review, dismissal/undo scoped to versions. A model suggestion never edits a note/card key or claims certification.
- Rebuild/upgrade tests cover every new table role, one derived owner, same-version equivalence and successor activation if required; repeat on synthetic copied databases. `tests/test_mobile_allowlist.py` proves phone methods accept only safe handles, not host paths.
- Re-run **notes-1** (audit part 2 §2.7): import one linked folder plus deck and lecture; find/practise; open the exact source; notice a possible planted conflict; edit externally and reconnect; export; disconnect/remove/undo. Also run **retainer** for preserving/locating one's words, and a two-course/phone handoff for shared identity. Check no-model, missing-root and partial-failure states. Criteria: N-D, M1/M4/M9, J3/J10, I2/I12, O1/O2/O3/O5/O6/O9/O10.

## 10. OWNER DECISIONS (recommended defaults; unanswered)

1. **Which deck formats land first?** Recommended: explicit UTF-8 CSV/TSV front/back exports and unambiguous text front/back decks from the audit; an ambiguous layout asks for field mapping. Unsupported package/binary decks say how to export a supported form. Native Anki packages, custom templates, cloze and media-heavy formats need a separately named parser contract before being promised; the audit does not choose them.
2. **How far do note links reach?** Recommended: resolve relative paths, explicit IDs, headings, aliases and supplied block IDs inside the chosen group, preserving raw syntax. No out-of-root include/fetch; missing or ambiguous links remain inspectable. This covers Org, Markdown and Obsidian without importing an entire note application.
3. **What does deck review history mean?** Recommended: preserve it for provenance/export, never feed it into mastery, intervals, certification or `seed_exam_attempts`. A later evidence channel needs its own learned calibration and persisted-meaning review.
4. **How are outside edits followed?** Recommended: automatic while the desktop host runs, reconcile on startup/source open, plus Check for changes. Originals stay untouched. Stop following retains the last snapshot; no two-way sync or phone folder access.
5. **What happens when notes disagree?** Recommended: an attributed possible-disagreement cue with both exact quotes; keep the note/card wording unchanged, remember dismissal and route disputed proposed answer content through existing authoring review. No automatic correction or universal error-check guarantee.
6. **What is “a way out”?** Recommended: portable export of imported original formats/card fields and a relative manifest; detach following separately from remove-from-Library, both preserving historical provenance. No deletion of original files and no promise to recreate another app's full database.
7. **Can notes be edited inside LearnLoop?** Recommended: imported source text is read-only in v1; learner additions/corrections go in a pad or their original editor. This preserves authorship and avoids a second sync authority while satisfying the audit's wording requirement.

## 11. Checked, and not checked

Checked statically: file-picker capabilities, source-kind registry and unlisted-text fallback; text/transcript extraction; durable import/revision boundaries; linked-note corpus and its generation/evidence fences; changed-file/dedup card handling; span alias/reanchor behavior; exam-protection and phone path restrictions. Architecture notes guided the trace; historical inventory wording was compared with current code. No network, model, learner data, original note/deck, implementation change, test run or live walk was used. Format coverage beyond decision 1 and the future course/cue contracts is explicitly unbuilt.
