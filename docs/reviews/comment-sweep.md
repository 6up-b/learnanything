# Comment sweep

Comments and docstrings in LearnLoop were meant to explain the code. Many instead recorded how it came to be written: the
spec section, the stage or step, the review round, the finding id, the reviewer, or the conversation that prompted a
change ("RW5d P2b (spec §8.5, Codex review F11): ..."). A reader of the code alone cannot use any of that, and it goes
stale as soon as the code moves. This sweep rewrites such comments to say why in terms of the code, or deletes them when
the code or its docstring already says it. Provenance stays where it belongs: in commit messages and in the review
records under `docs/reviews/`, this file included.

The sweep ran in waves A to L over every file under `src/learnloop/`, in wave M over `src/learnloop_sidecar`,
`src/learnloop_mcp` and `src/learnloop_mobile`, in wave N over the tracked files under `scripts/`, and from wave O over
`tests/` (wave O: the root modules and the first helper modules; wave P: the rest of the modules without the `test_`
prefix), and from wave Q over `apps/` (the phone app, the desktop shell's Rust, and the desktop frontend directory by
directory). Each wave is comment-only and is proved so, package by package, one commit per package and a separate commit
for the regenerated vault notes (line numbers move).

## What counts as leakage, and what is kept

Rewritten or deleted:

- stage, step and slice ids used as provenance (`RW5d P2b`, `AD1`, `K5-8`, `TE1`, `CA2`, `LS2`), review and fix rounds,
  finding ids (`F3`, `V1`, `R5`, `G-SM29`, `G23f`), reviewer names (Codex, Astra, Sol, "the orchestrator"), "owner
  decision", "ruling", dated decisions, "follow-ups batch 6 (D)", "learner data-relax 2";
- spec citations (`spec_reader_workbench_v1 §8.5`, bare `§10b.2`, "LP §3.0") and question or option ids from a spec
  (`Q4`, "option B");
- history phrased relative to a stage: "exactly P2's", "as before RW7b", "the predecessor's byte for byte". Where such a
  phrase carried a real invariant (a feature that is off leaves the reuse key, prompt or payload byte for byte what it is
  without the feature, so stored figures keep their keys), the rewrite states the invariant in those terms.

Kept:

- directives (`# noqa`, `# type: ignore`, `# pragma`, `# fmt:`, ...), untouched;
- version labels the code's behaviour depends on (`prefetch_decision_v2`, the author contract's `V1`/`V2`/`V3`, the
  verifier report version history `v3`..`v5`, `CERTIFICATION_VERSION`'s numbered changes, an algorithm tag beside the
  version it starts) and migration numbers that state a schema fact ("a vault before migration 237 reads as empty");
- `ADR-017` and other ADR references: they point at durable design records in the architecture vault, not at history;
- references to tests, contracts and files by name (`test_rw5c_katex_tree.py`, `evidence-never-reads-figures`), and
  measurements with their machine (`carson`);
- the domain words that collide with the patterns: a figure "spec", an `owner_kind`/`owner_id`, FSRS "reviews", RK4.

Not touched at all: docstrings the program reads. Pydantic reads the docstrings of models, dataclasses, enums and
TypedDicts into JSON schema `description`s, and some of those schemas go to a provider or into identity pins; Typer
reads command docstrings into CLI help; a few files are hashed by their text. Those are listed per package below.

## Method

Detection is a regex over comment and docstring text only, found with Python's `tokenize` (COMMENT tokens) and `ast`
(the first bare string of each module, class and function body), so string literals and code never match. The patterns,
started broad and refined while reading what they returned:

- ids: `\b[A-Z]{1,4}\d{1,3}[a-z]?(?:\.\d+)*\b`, `\b[A-Z]{1,4}-\d{1,3}\b`, `\b[A-Z]\d+-\d+\b`;
- words: `fix(?:es|ed)? round`, `\bround \d`, `\breview(?:er|ed|s)?\b`, `\bfinding\b`, reviewer and model names
  (`Codex|Astra|Opus|Gemini|Sonnet|Haiku|Claude|GPT`), `owner('s)? (decision|call|said|asked|request|chose|rule)`,
  `\bowner\b`, `\bpilot\b`, `\blanding\b`, `\blanded\b`, `\bwave\b`, `\b[Ss]lice \d`, `\brulings?\b`, `orchestrator`,
  `follow-?ups?\b`, `data-relax`, `\bbatch \d`, `predecessor`, `\brev \d`;
- citations: `§`, `\bspec_\w+`, `\bPhase \d`, `\bStage \d`, `\bstep \d`, `\bmvp-\d`, `\barc [A-Z]\b`, `\bADR-\d+`;
- dates: `\b(?:Nov|Oct|Sep|Dec|Aug|Jul) \d{1,2}[a-z]?\b`, `\b20\d\d-\d\d-\d\d\b`;
- ignored before matching: `UTF-8`, `SHA-256`, `RFC-…`, `BM25`, `L1`/`L2`, `E2E`, `PDF`, and similar.

The regex over-counts by design (directives such as `# noqa: BLE001`, domain words, ADRs); every flagged block (a run of
comment lines, a trailing comment, or a whole docstring) was read with the code around it and given a verdict: rewrite,
delete or keep. Other comments next to a flagged one were judged by the same standard. A first pass on `figures` showed
that phrases such as "learner data-relax 2", "follow-ups Nov 2" and "the predecessor's" slipped through, so those
patterns were added and the package scanned again.

The tally counts flagged blocks at the base commit: a block is "kept" when its exact text is still in the file after the
change, otherwise it was rewritten or deleted.

### The proof that a commit is comment-only

A script outside the repository compares, for every changed `.py` file, the base commit's text with the working text:

1. `ast.dump(..., include_attributes=False)` of both modules after stripping docstrings (the first statement of each
   module, class and function body, when it is a bare `str` constant) must be identical;
2. the token streams without COMMENT, NL and docstring STRING tokens (and the NEWLINE ending a docstring statement) must
   be identical as `(type, string)` pairs, so no code token changed;
3. the code lines (each physical line holding a non-comment, non-docstring token, with a trailing comment cut and
   right-stripped) must be identical and in the same order, so no code line was reformatted.

Any file failing it would be reverted. In addition, before each commit:

- every pydantic `BaseModel` subclass defined in `learnloop`, `learnloop_sidecar`, `learnloop_mcp` and
  `learnloop_mobile` (all modules imported, `__main__` skipped) has its `model_json_schema()` dumped in both modes, and
  the dump must be byte-identical to the base commit's (2,184 schemas), so no docstring change reached a schema;
- `tests/test_identity_pins.py`, `tests/test_cli_help_snapshot.py`, `tests/test_structure_ratchets.py`,
  `tests/test_test_layout.py` and `tests/test_architecture.py` pass, as do the tests that read the touched package's
  source text or fixtures; `ruff check` and `lint-imports --no-cache` pass;
- after the commit, the vault notes are regenerated (`_scripts/generate_all.py`), committed separately, and the four
  vault validators pass.

## Wave A

Scope: Python under `src/learnloop/` in packages with no work in flight. Excluded: every file touched by
`refactor/floor-f2` or `lessons/ls5` relative to `origin/main`; the packages `teacher`, `vault`, `goals`, `learner`,
`attempts`, `placement`, `adaptive_difficulty`, `scheduling`, `config`, `ops`, `params`, `db`, `substrate`,
`diagnosis`, `daily_plan`; `algorithm_versions.py`; everything outside `src/learnloop/`.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Factual errors |
|---|---|---|---|---|---|---|
| figures | 36 (34 edited; `source_check_harness.py` and `display_format.py` left whole) | 550 | 471 | 1 | 78 | 2 |
| ingest | 23 (13 edited) | 69 | 46 | 0 | 23 | 0 |
| reader | 36 (27 edited) | 471 | 417 | 0 | 54 | 4 stale claims |

### figures

Keeps: 49 `# noqa` directives (each already says why the broad catch is safe); ADR-017 references; the author
contract's `V1`/`V2`/`V3` and `prefetch_decision_v1`/`v2` with its `mvp-0.58` tag; `owner_kind`/`owner_id` wording; a
pointer to `docs/reviews/reader-rw5c-p1-katex-codex-review.md` that lists the plain-text fallback kinds; dates in a
worked example of the report's date logic.

Left alone because the program reads them:

- `source_check_harness.py` and `display_format.py`, whole files: their text is hashed into `HARNESS_SHA256`, which every
  source check row records and which is part of each check's `input_hash`, so editing a comment would change persisted
  check identities;
- the class docstrings of `routes.FigureAuthorOutputV2`, `routes.FigureAuthorOutputV3` and `rich.FigureManimOutputV1`
  (provider wire models: their docstrings are the JSON schema descriptions the figure author is sent) and
  `sketch.Claim` (a pydantic model).

Stale claims fixed in comments: `labels.py` said the source-verification claim may not be made "until RW5c draws it";
the source check exists, so the comment now says only the source check's own label may claim it. Several docstrings
described the source match as a later stage ("RW5a has no verifier route: the source match is RW5c's, which adds what
it needs"); they now name `source_check` as where it happens.

Stale text outside the sweep's reach (a string, not a comment): `view.RECONSTRUCTION_REASON` is shown to the learner as
"the book check comes in a later version", though the book check (the source check) now exists.

### ingest

Keeps: `# noqa` and `# pragma` directives (one, `# pragma: no cover - best effort per §2.2`, still cites a section, but
directives are not touched); pointers to `docs/reviews/glm-ocr-quality.md` where it is the source of measured numbers
(tokens per page, which regions the service never returns); the GPL note on Marker.

Left alone because the program reads them: the class docstrings of the IR's pydantic models in `ir.py`
(`DocumentBlock`, `DocumentUnit`, `DocumentAsset`, `PageHealth`, `ExtractionHealth`, `DocumentIR`), which still carry
`§2.x` references.

A comment that only cited a policy ("No money cap of its own (owner policy)") now says the absence is deliberate.

### reader

Keeps: `section_end.py` whole (its `mvp-0.63` references state which rule applies at which vault tag, and its
`docs/reviews/algorithm-mvp-0.63.md` pointer is the algorithm-change record); `# noqa` directives, including two
`# noqa: B905` lines that still cite `refactor-a5.md`; the domain words that match the patterns ("owner-placed"
questions, "owner-reviewed" placements, a request's "landing", a "follow-up" question, review inboxes); a pointer to
`docs/reviews/astra-batch1-fixes.md`, where the as-printed view's one open question is recorded.

Many reader comments used stage ids as names of features ("RW1b's active reading", "RW3b's discovered cues", "DL2's
Check once", "RW7a's reading paths", "C0a's coverage"); they now name the feature. The comments that said a key, view
or report "is as before" or "is P2's" now say what it lacks (for example "with the switch off the report has no such
block").

Stale claims fixed:

- `reader_intent.py`, module docstring: said the reading-path action ("what matters here?") was absent because its phase
  had not landed; it exists, gated on `reading_paths.enabled`, and "how do my other books treat this?" (gated on
  `reader_compare.scope_enabled`) was not mentioned. The docstring now lists every gate.
- `reader_observations.py`, module docstring: said the reconnect's *still unclear* was "the only tier-2 row on main" and
  that the active-reading and figure-prediction reads "read nothing until the phases write rows"; both phases write
  rows. It also implied the `check_questionable`, `hint_taken`, `doesnt_connect` and `discriminate_answer` kinds are
  produced from `help_assists`; nothing in the module produces them. Both now say what is read and what is only
  declared.
- `active_reading.py`: "the daily loop's Check once (DL2, when it lands)"; Check once exists.
- `recap.py`, `session_summary`: the comment on `"highest_help_level": None` said the ladder's levels "arrive with
  RW2b"; they exist (`help_assists`), but the summary still always writes None. The comment now says so. This looks
  like a gap in the code rather than only in the comment: `daily_plan/router_reader.py` and `router/card.py` read
  `highest_help_level` from these summaries and will only ever see None.

### Where wave A stopped

Wave A covered `figures`, `ingest` and `reader`, and stopped before `source_retrieval`, the next package in order: a
pre-scan flags about 1,200 comment and docstring lines there (`deliverable_path.py`, `deliverables.py`,
`section_coverage.py` and `library_ask.py` alone hold about 380), which is as much as `figures` again. Its comments use
stage ids as feature names throughout ("DL2's test_me_later", "C0a's standing coverage", "RW6b's valuation"), so
each needs the feature's real name, not a deletion. Still to do, in order: `source_retrieval`, `notebook_runtime`,
`notebook_authoring`, `hints`, `tutor`, `why`, `workbench`, `pads`, `desks`, `matching`, `intent`, `recognition`,
`followup_run`, `followup_serve`, `router`, `router_objective`, then the other non-excluded packages.

Before editing `source_retrieval`, check whether any of its files are read by text: `query_student.py` and
`student_encoder.py` run `student_trainer`/`student_server` as scripts by path, so confirm their text is not hashed
into a manifest before touching their comments.

## Wave B

Scope: as wave A's, starting at `source_retrieval`, with the in-flight branch `ux/round4-defects-a` in place of wave
A's (its files outside `src/learnloop/` and in the excluded `attempts` package; none in a swept package). The method,
regexes and proofs are wave A's, with three changes:

- the schema base is dumped again at the wave's base commit (wave A's dump predates the merge it was taken before);
- the source-text tests are found by search, not by hand: every test file that reads a source file's text
  (`inspect.getsource`, `__file__` reads, `"src"`/`src/learnloop` paths) or walks the source tree (`rglob`,
  `walk_packages`) and either names the package or walks all of it, about 60 files, run with the four core tests
  after each package (`~/.cache/learnloop-csweep/b/runtests.sh`);
- a `# noqa` reason is a directive comment and is left as it is even when it cites a stage (`# noqa: BLE001 - the plan
  never fails on a path; RW7b decides`); the first pass of `deliverable_path.py` rewrote one and it was put back.
  Wave A's rule already said so; this is the reminder that the reason text after the code counts as the directive.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Factual errors / stale claims |
|---|---|---|---|---|---|---|
| source_retrieval | 50 (48 edited) | 744 | 646 | 0 | 98 | 1 stale claim |
| notebook_runtime | 10 (3 edited) | 27 | 4 | 0 | 23 | 0 |
| notebook_authoring | 20 (5 edited) | 18 | 8 | 0 | 10 | 0 |
| hints | 19 (19 edited) | 349 | 312 | 0 | 37 | 1 stale claim, 1 missing module |
| why | 4 (3 edited) | 12 | 5 | 0 | 7 | 0 |
| desks | 5 (5 edited) | 9 | 8 | 0 | 1 | 0 |
| matching | 5 (5 edited) | 10 | 8 | 0 | 2 | 0 |
| recognition | 5 (5 edited) | 10 | 8 | 0 | 2 | 0 |
| **total** | 118 (93 edited) | 1,179 | 999 | 0 | 180 | 2 stale claims, 1 omission |

Vault regeneration took about 7 minutes on this machine (02:28 to 02:35), not 25, so the notes are regenerated after
each commit group rather than every second package; the first regeneration covered `source_retrieval`,
`notebook_runtime` and `notebook_authoring` together because those three were committed before it was measured.

### source_retrieval

The package used stage ids as the names of its features throughout. Each was checked against the code before it was
renamed: `C0a` is the standing section coverage (`section_coverage`), `C0b` the deliverable path, `C1` the daily
plan following that path, `C2`/`C2b` the note links (Pocket Notes snapshots, then the vault's own notes), `C3` exam
scoping from a syllabus and past papers, `C5` the note gap reading, `DL1` the daily plan (its pace and budget),
`DL2` Check once (`test_me_later` commitments) and the intent control, `RW1c` the Reader's "that didn't help",
`RW3a`/`RW3b` the Guide's margin cues and discovered cues, `RW4a` the library ask, `RW4d` kept comparisons,
`RW4e` role proposals, `RW5b` "make this explorable", `RW6a` the session recap, `RW6b` the reader follow-ups and
session narrative, `RW7a` the per-book reading paths, `RW7b` the plan following a book's reading path, `CA3`-`CA6`
the Reader compare (doors, by-point, peek, side by side), `T6` the tutor-span retrieval (kept only where it names the
report: its version strings are `t6-eval-v*`), `P0`-`P2` the local contextual retrieval stages (the query student),
"Local contextual retrieval P1" the delivery log (`feedback.deliver`). The phrase "the predecessor's order" in the
reading-path code turned out to mean the plan's plain reading order (`next_reading_target` without a path filter).
"The owner-run batch" became "the CLI batch" where the batch is `learnloop curriculum cover` or
`learnloop reader label-roles`; "owner" stays where it names the vault owner's role (the query student's adoption is
the owner's, by `owner_choice`), as does experiment `E0`/`E1`, which labels committed measurements.

Wave A's open question: `query_student.py` and `student_encoder.py` launch `student_trainer` and `student_server`
by path, but those scripts live in `learnloop.local_embeddings`, not here, and nothing hashes a `source_retrieval`
file's text (searched: `__file__` reads, `getsource`, `__doc__`, hashes of source bytes), so the package was safe to
edit. Check `local_embeddings` itself before sweeping it (`student_server.py` resolves `student_trainer.py` by path).

Kept: 98 blocks, mostly `# noqa` reasons, "Codex" as a transport, "owner" as a role, migration numbers and E1 names.

Stale claim fixed: `feedback.py` listed the `anchored` signal as arriving "when the teacher lands"; the teacher exists
and nothing writes `anchored` (it is only declared in `fusion.SIGNAL_TYPES` and the store's event lists). The
docstring now says it is declared and unwritten.

Left alone (the program reads it): `compare.SourceComparisonV2`'s class docstring ("Reader CA4: ...") is a provider
wire model's JSON-schema description.

Code gap noticed: the `anchored` retrieval signal has no producer (above).

### notebook_runtime and notebook_authoring

Few real hits: "review", "landed" and "owner" are domain words here. `settings.py` cited "owner decision N" for
defaults of questions still open; it now points at the list of those questions in `docs/reviews/notebook-na0.2.md`.
`catalog.py`'s module docstring is left alone: argparse prints it as the script's help.

### hints

`H0`/`H1`/`H2a`/`H2b`/`H3` became the authored-hint telemetry, the approach maps (map builder), the hint service,
the adaptive rows and outcome placement, and the workbench surface. Stale claim fixed: `report.py`'s module docstring
said "doesn't connect" and the expertise-reversal split "need H2-H5's rows and are not computed here"; both are in
the report (`doesnt_connect`, `expertise_reversal`), and only the off-policy estimates are missing
(`not_yet_measured`). `__init__.py` listed every module but the workbench surface; it now names it. Left alone:
`workbench.WorkbenchHintWriterOutputV1`'s class docstring (a provider wire model). `PF`/`PF-c` stay: they name code
(`pfc_unverified_attempt_ids`).

### why, desks, matching, recognition

These four were taken out of order, after `hints`, because `tutor` (224 flagged blocks, `tutor_qa.py` alone 108)
would not fit in what was left of the session and these were small and independent. `why` keeps its ADR-017
references; `reconstructed.py` said decisions before migration 253 "and boundaries B2-B8 had not reached yet" have
no record, now "or at a boundary that did not write records yet". `matching` used Slice 1/2 ids (`R1`, `R4`, `T1`,
§9.2-§9.6) as the reasons for its rules; the rules now stand on their own (the structured filter runs before ranking
so the top k are all eligible; retrieval switches models only once the new backfill is complete). `recognition` drops
`RE0`/`RE3`/`RO5` (RO5 is the router objective's randomized daily checks). Left alone: the class docstring of
`desks.workspace.EnsureRunningPad` (a pydantic op model; it cites "spec §10.5").

### Program-read text left alone in wave B

- `source_retrieval/compare.py`: `SourceComparisonV2` class docstring (provider wire model).
- `hints/workbench.py`: `WorkbenchHintWriterOutputV1` class docstring (provider wire model).
- `desks/workspace.py`: `EnsureRunningPad` class docstring (pydantic model).
- `notebook_authoring/catalog.py`: module docstring (argparse `description=__doc__`).
- `source_retrieval/query_student.py`: the `LABEL_ACQUISITION` string still says "owed by P0: spec §9.1"; it is a
  string constant the evaluation report writes, not a comment.

### Code gaps and stale strings noticed (for a later fix)

- `source_retrieval/feedback.py`: the `anchored` retrieval signal is declared (`fusion.SIGNAL_TYPES`,
  `retrieval_spaces.SIGNAL_EVENTS`) but nothing writes it, though the teacher it was meant for exists.
- `hints/workbench.py`: the comment above `CLAIM_STATEMENT_CHARS` also describes `CLAIM_LABELS`, the constant after
  it; moving it would change a code line's position, so it stays for a code commit to fix.
- `pads/*.py` (not swept yet) has wire-model class docstrings citing spec sections (`KeepBoth`, `PointerMeta`): they
  reach provider schemas, so they need a deliberate schema change, not a comment sweep.

### Where wave B stopped

Done: `source_retrieval`, `notebook_runtime`, `notebook_authoring`, `hints`, then `why`, `desks`, `matching`,
`recognition`. Still to do, in order: `tutor` (224 flagged blocks; `ai_contracts.py` holds wire models whose class
docstrings must stay), `workbench` (103), `pads` (37, wire models in `blocks.py` and `ink.py`), `intent` (40),
`followup_run` (121), `followup_serve` (49), `router` (157), `router_objective` (366), then the other non-excluded
packages. The tooling for wave B is in `~/.cache/learnloop-csweep/b/` (edit files per module, the schema base for
`347c55e324`, `runtests.sh`).

### Where a rewrite may have lost nuance

The riskiest rewrites are the ones that replaced a stage-relative invariant with a stated one. To spot-check them,
read the diff for these phrases: "byte for byte the one without" (`library_ask.py`, `deliverables.py`, `search.py`,
`chooser.py`, `writer.py`, `state.py`), "the plan's plain reading order" (`reading_paths.py`, from "the
predecessor's order"), "each book's reading path" (`deliverable_path.py`, from "RW7b's"), and
`display_accounting.py`'s "unbound citations are debited here as ``source_review``" (from "With retrieval disabled,
keep its predecessor's debit", whose meaning could not be confirmed, so the comment now states only what the code
does).

## Wave C

Scope: as wave B's, starting at `tutor`, with `ux/round4-defects-b` as the in-flight branch: its files in a swept
package, `tutor/question_queue.py` and `router/why.py`, were skipped (recomputed before each package). The method,
regexes and proofs are wave B's, with these changes:

- the schema base was dumped again at the wave's base commit `2d72fa0651` (2,184 schemas), and every commit's dump
  compared byte for byte with it;
- the regex misses history phrased without an id, so each package was also searched for "today's", "as before",
  "exactly as", "the predecessor's", "the spec's", "not built yet", "when it lands" and stage-relative "until V3";
  those hits were judged like the flagged blocks (they are not in the flagged counts);
- `test_architecture.py` is picked up by the source-text search; it was left out of the per-package runs and run
  alone once for the group, as the brief says;
- `workbench`, `pads` and `intent` shared one test run (core four, wave B's broad source readers, and the three
  packages' own source readers): the three changes are independent comment edits, each proved on its own before its
  commit. The tutor run was its own.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| tutor | 10 (8 edited; `question_queue.py` skipped, in flight) | 220 | 186 | 0 | 34 | 0 |
| workbench | 10 (9 edited) | 103 | 95 | 0 | 8 | 0 |
| pads | 19 (19 edited) | 37 | 26 | 0 | 11 | 0 |
| intent | 8 (7 edited) | 40 | 32 | 0 | 8 | 2 |
| followup_run | 12 (11 edited) | 121 | 113 | 0 | 8 | 1 |
| followup_serve | 8 (8 edited) | 49 | 48 | 0 | 1 | 1 |
| **total** | 67 (62 edited) | 570 | 500 | 0 | 70 | 4 |

### tutor

Stage ids served as feature names throughout; each was checked against the code before it was renamed. `RW1c` is
the Reader tutor that looks things up (``reader_tutor.retrieval_enabled``: its own retrieval, three answer modes,
abstention) and its offers (``offers_enabled``); `RW1a` the Reader branches; `RW4a` the library ask's "ask the tutor
about these"; `RW5b` the figure offers ("make this explorable", the `explorable` judgment); `RW5d P1` show me (the
tutor's optional `figure_goal`); `S4` the tutor's tool requests (``source_service.tutor_tools``) and `S0` the tutor
without them; `T6` the source retrieval injected into the tutor; `CA2` the Ask panel (``ask.panel_enabled``) with the
help style as answer mode, `K5` its per-attempt keys, `K9` the withheld worked help, `K10` the one help rule, `K11`
the excerpt before the explanation; `B3` the per-attempt practice thread; `TE0` the learner's confidence events;
`RO0` the objective receipts; `Q10` the item contract a question is asked about; `AD1` adaptive difficulty's reading
of the answer mode. `durable_promotion.py` cited `spec_causal_attribution_v1` §5.6 for its four promotion arms; the
arms stay as (a)-(d), the spec reference goes, and `A6` became the belief withdrawal of `learner.surfaced_beliefs`
(the system saying it was wrong). In `context_delivery.py` and `tutor_qa.py`, "the predecessor's window/cuts"
(`tutor_qa.expanded_delivery = false`) became "the short window/cuts": the code names (`predecessor_window`,
`PREDECESSOR_RADIUS`) stay. "None keeps today's prompt, byte for byte" became "None leaves the prompt byte for byte
the one without X", which states the invariant the identity pins check.

Kept: `# noqa` reasons, "owner"/"Codex" as roles and transports, the `mvp-0.3` prompt tag, and the program-read
docstrings below.

### workbench

`RW2a` is the scratchpad (`reader.workbench`), `RW2b` the checks and the help ladder's Reader side, `RW2c` the
passage draw, the method comparison, the help outcomes and the worked example. `S3` is the source service's
`worked_example` intent (`s3_available` keeps its name), `S5` the retrieval intervention outcomes
(`substrate.intervention_outcomes`; the module's `S5_*`/`_s5_*` names stay and the docstring now says what they
are), `RW6a` the evidence timeline's as-of read, `RW6b` the reader follow-ups. The "PF-b sandbox" is now the sandbox
(`pf_sandbox`). `check.py`'s "Every route, Codex included" paragraph cited an owner decision and a spec target; it now
states the rule (Codex on the subscription, cost estimated from tokens) and the 10 s median as a reported target.
"Fix round 13: the switch read NOW" and the like keep the fact (the switch is read again right before verification)
without the round.

### pads

The module docstrings cited `spec §10.x` and `WB3 WCn`; the citations go. `WB3` stays only where it names code
(`wb3_on`, `WB3_EMITTED`); `emission.py` now says the extra kinds come from mvp-0.78, which is `wb3_on`'s tag.
`ink_transcribe.py` quoted the owner's decision to pass GLM-OCR's text straight through; it now states that as the
design. Kept: the three wire-model class docstrings below, "owner" as an ink owner, and `# noqa` reasons.

### intent

`DL2` is Check once and the intent control; `D42`, `D46`, `F3`, `F15` and the owner's rulings of 2026-11-23 were the
provenance of rules the docstrings now state directly (the cold banner, the hidden locators, practice when the answer
was shown, the measured duty, notes opened during a check count as practice). Kept: `mvp-0.69` tags, the
`check_view.py` docstring (its one hit is a domain word), `# noqa` reasons.

### followup_run and followup_serve

"Follow-up" is a domain word here, so most regex hits on it were not provenance; the real ones were spec sections
(`§4`-`§10`), `FG1` (follow-up generate and serve, the packages themselves), `FG1c`/`FG1d` (the learner's marks and
the feedback bundle's claim-checked causes), `TE2`/`TE6`/`TE8a` (lesson probes, lesson delayed checks, their
screening at serve), `LS2` (the shared lesson lock), `IH2` (the lesson offer that can beat a follow-up), `RO0`/`RO5`
(objective receipts, the objective's two-policy mix), `EP2` (evidence packets), mobile `V2`/`V3`, and `R`/`F` ids.
"The predecessor's chooser/insertion/path" is the ordinary follow-up chooser
(`diagnosis.followups.evaluate_attempt_intervention_followup`), now named. "The orchestrator" stays: it is the
diagnosis orchestrator, a component. Version tags (`mvp-0.44`/`mvp-0.45` beside `generate_and_serve`) and migration
numbers (248, 279) stay. A few docstrings this wave lengthened past 120 columns were rewrapped (docstring text only,
proved like the rest).

### Stale claims fixed in wave C

- `intent/inline_checks.py`, module docstring: "The administration protocol (`check.begin_inline` and the rest) is
  not built yet." It is built: `intent/inline_administration.py`, with the sidecar's `check.begin_inline`,
  `check.protect_more`, `check.expose` and the rest (`learnloop_sidecar/handlers/inline_checks.py`). The docstring now
  points there.
- `intent/control.py`, module docstring: the control would also sit on "a capture" from a later stage; `Scope.kind`
  is only `learning_object | practice_item | subject | source`, so the docstring now lists those.
- `followup_run/serving.py` and `followup_serve/gates.py`: "the phone serves no generated question until V3" and
  "every phone door refuses a generated probe until V3". The phone serves probes when `phone_probes` is on at its tag
  (`learnloop_sidecar/handlers/followup.py` passes `phone=` only otherwise); the comments now state that condition.

### Program-read text left alone in wave C

- `tutor/ai_contracts.py`: the class docstrings of `TutorAnswerWithTools`, `ReaderExcerpt`, `ReaderTutorAnswer`,
  `ReaderTutorAnswerWithTools`, `ExplorableCitation`, `ReaderTutorExplorableAnswer` and `ReaderTutorShowMeAnswer`
  (provider wire models; they cite `RW1c`, `RW5b`, `RW5d P1`, `S4`, spec §4.6/§10.3).
- `pads/blocks.py`: `KeepBoth` ("spec §3.5"), `TransformBlock` ("WB3 WC5") and `SetTableCell`'s "as before the base
  was sent" (pydantic op models).
- `pads/ink.py`: `PointerMeta` ("spec §10.10").

### Code gaps and stale strings noticed (for a later fix)

- `practice_index/paid.py` (not a wave C package): `PaidCalls.call`'s docstring explains `incomplete="default"` as
  "as before the contract" / "as before contracts"; `workbench/check.py` had copied that wording into a comment, which
  now says what happens (the last answer goes to the check's own validation).
- Outside this wave's scope, the same kinds of leak remain in docstrings the sweep is not allowed to touch yet:
  `learner/mastery.claim_fixes_live` ("LP-min (a)", "the predecessor's exactly"), `algorithm_versions.wb3_on` ("WB3
  ... RE3"), and the sidecar's `handlers/followup.py` ("FG1 §10 as amended by mobile v2 V3 (D3)").
- No code gap was found in these packages; the stale claims above were in comments only.

### Where wave C stopped

Done, one commit per package: `tutor`, `workbench`, `pads`, `intent`, `followup_run`, `followup_serve`, then one vault
regeneration for the group (`test_architecture.py` run alone once for the group: 18 passed). Stopped before `router`
(157 flagged blocks, of which `why.py`'s 16 are in a file `ux/round4-defects-b` touches; `plan_log.py` 40, `card.py`
33), so that the record could be written with what was left of the session. Still to do, in order: `router`,
`router_objective` (366), then the other non-excluded packages (check `local_embeddings` for scripts run by path or
hashed by text first, as wave B noted). The wave's tooling is in `~/.cache/learnloop-csweep/c/` (per-file edit files,
the schema base for `2d72fa0651`, `srtests.sh` that finds a package's source-text tests, `reflow.py` for rewrapping a
docstring paragraph, `runtests.sh`).

A tooling note for the next wave: a wait loop written as `until ! pgrep -f "<pattern>"` matches its own shell's
command line and never ends (earlier waves left such loops running; this wave's were stopped). Write the pattern as
`[c]sweep/...` or wait on the task itself.

### Where a rewrite may have lost nuance

The rewrites most likely to have lost something are the ones that turned a stage-relative statement into a stated
invariant or a named feature:

- "byte for byte the one without ..." (`tutor_qa.py`, `ai_contracts.py`, from "None keeps S0's tutor / today's prompt /
  RW1c's request byte for byte"): the claim is that the off path renders the same prompt and context, which the
  identity pins check; read `ask_question`'s docstring and `tutor_qa_prompt`'s comments.
- "the short window / the short cuts" (`context_delivery.py`, `tutor_qa._reader_source_spans`,
  `_predecessor_reader_delivery`), from "the predecessor's": the code names still say predecessor.
- `reader_modes.BoundAsk`: "rounds 1-4 hung all three off the retrieval request" became the reason in present terms
  (the retrieval request is None with retrieval off, so anything hung off it would be lost).
- `check.py`'s "Every route, Codex included" paragraph (an owner decision and a spec target), and its new comment on
  `incomplete="default"`.
- `passage_draw.py` / `help_outcomes._s5_links`: what the sources spec "may" do with the propensity and seed became
  "a record could carry them in its reserved fields" (the columns exist in migration 193 and are NULL).
- `intent/inline_administration.py`: "the owner's rulings (2026-11-23)" became "The rules:", and "the owner's ruling on
  uncertain protection" became "where protection is uncertain, veil".
- `followup_run/router.py`: "the predecessor-safe arm" became "the safe arm" (no intervention).

## Wave D

Scope: as wave C's, starting at `router`, at base `cad5b393e5`. The only local branch newer than `origin/main` was
`ux/round4-phone`; its one file in `src/learnloop/`, `db/repositories.py`, is in an excluded package, so nothing was
skipped as in flight. The method, regexes and proofs are wave C's, with these changes:

- the schema base was dumped again at `cad5b393e5` (2,186 schemas), and every commit's dump compared byte for byte;
- **a comment the program reads**: `params.parameter_registry.tagged_decision_constants` reads every line holding
  `# decision parameter` in the modules of its inventory (56 such lines, none in the packages swept so far). Treat
  that breadcrumb like a directive and leave the whole line alone;
- tests that read docstrings, found by searching `getdoc`/`__doc__`: `test_ro5_landing.py` requires the words "hold"
  and "regrade" in `router_objective.checks.Closure`'s docstring (kept), `test_ih4_preferences_inform_router.py`
  requires that the words `learner_preference` and `preferences` never appear in seven `router_objective` files and
  two staged-policy files (no rewrite added them), and `test_kill_switches.py` reads the double-backticked config
  paths in `algorithm_versions.py`, `router_objective_switches.py` and three other modules (a rewrite may drop a path,
  never add an untabled one);
- the id-free history search (wave C's phrases) was run on every file, and also for "the follow-up batch", "router
  speed", "item N", "landing ruling" and "fix round", which the regex misses and which this part of the code uses
  for its stages;
- a rewrite that lengthened a docstring or comment paragraph past 120 columns was rewrapped as a paragraph
  (`~/.cache/learnloop-csweep/d/autoreflow.py`: only paragraphs holding a changed line over 120, never a table or a
  fenced block), proved like the rest.

| Package | Files scanned | Flagged blocks | Rewritten or deleted | Kept | Stale claims |
|---|---|---|---|---|---|
| router | 12 (12 edited) | 156 | 146 | 10 | 3 |
| router_objective | 45 (45 edited) | 366 | 331 | 35 | 1 |
| top-level modules (`src/learnloop/*.py` but `algorithm_versions.py`) | 38 (29 edited; 33 flagged) | 227 | 158 | 69 | 0 |
| passage_union | 5 (5 edited) | 11 | 9 | 2 | 0 |
| companion | 5 (5 edited) | 9 | 9 | 0 | 0 |
| **total** | 105 (96 edited) | 769 | 653 | 116 | 4 |

No block was deleted outright; where a comment only cited its provenance ("(Codex review F3)", "(§8.4)") the citation
went and the sentence stayed. Most kept blocks are `# noqa` reasons (about 50 in these packages); the rest are domain
words (FSRS "review", "follow-up", "owner" as the vault owner or a unit's owner, "predecessor"/"successor" for an
upgrade's two tags in `activation_journal.py`), version tags, ADR references and a book citation (`numeric.py`'s
Numerical Recipes §6.4).

### router and router_objective: the stage ids and what they name

Each was checked against the code before it was renamed. In `router`: `R1` the decision log (`plan_block` rows,
outcomes), `R2a` the staged chooser and the learner-state card, `R2b` the logged model mixture (the Decider, the LLM
and the staged rule), `R2c` the logged-only sensors, similar decisions and the mid-block restraint decision
(`plan_interrupt`), `DL1` the daily plan, `TE0` the confidence events, `TE1b` the lesson suggestions, `TE3b` the
lesson offers, `IH2`-`IH7` a lesson offer competing with follow-ups, the learner's own picks ("Something else would
help"), the preference sensor, the failure rule (`failure_share_to_other_policy`), the open workbench as an open
item and the lesson sources that follow the diagnosis, `FG1` generated follow-ups. In `router_objective`: `RO0` the
objective's receipts (question state, Ask availability, exposures, sessions, the decision-time snapshot, cold timing,
goal lifecycle, trajectory links; "row N" of its spec named those), `RO2` adaptive difficulty's history resolver,
`RO4` the objective, its rollouts and the two-policy mix, `RO5` the calibration arms (the stop coin, the randomized
cold checks, the open misconception picks), `RO6` the learned tail, `SG1`/`SG2` the miss-cause sensor and its use in
the value (slip or gap), `TE3a` AD's lesson curve, `G2` the probe-pricing design (`diagnostic_payload`,
`diagnostic_value`, the probe coin). The mvp-0.50 batch's "items" and "landing rulings" are its switches:
`consistent_review_draw` (R1), `monotone_combiner` (R6), `ad_predictive_link` (R9, with R10 the latent posterior and
R11 the stable logit), the generator-payload and prefetch-key switch sets (R8, R12), `merged_sessions` (item 3),
`carried_in_prefetch` (item 4), `scope_extension` (item 5), and "router speed" item 1 `held_ad_link`. Where a
docstring said the code behaves "as mvp-0.49's" the version tag stays: that is the fact a reader needs.

Not touched (the program reads them): the class docstrings of `router.requests.RouterLLMAnswerV2` ("(R2c)") and
`RouterLLMRestraintV3` (provider wire models). No `router_objective` source text feeds a stored hash or a golden:
the identity pins hash values, not source, and the only tests that read its text are the four named above.

`diagnostic_payload.OwnerDecisions` names open design decisions in code, so "the owner's open decisions" stays where
it names that class; "the G2 design" became "the probe-pricing design", and its pointer to
`docs/reviews/refactor-g2-design.md` stays as the record of those decisions.

### Top-level modules

`router_objective_switches.py` (30 blocks) and `serve_eligibility.py` (28) held most of the leaks. The serve
eligibility module docstring told its history ("Before this module every serve path asked its own question...");
it now states the invariant that history taught (every serve path and submit read the reveal ledger the same way)
and the failure that breaks without it. `learner_context.py` explained an off-by-default switch by "the final verify
reopened two High findings"; it now says the release path is not yet trusted and points at the review record that
lists the findings. `figure_admission.py`'s "five review rounds kept finding the next unnamed one" became the reason
in present terms (checks at named sites miss the unnamed ones). Question ids (`Q10`, `Q13`, `Q16`, `Q33`), round
numbers and the "orchestrator ruling R2" went everywhere; `trace.py` quoted the owner's requirement for the trace and
now states it as the trace's purpose.

### Stale claims fixed in wave D

- `router/__init__.py`: "R1 (this package so far) logs decisions ... it chooses nothing", and it "imports only the
  clock, ids, the outcome contract and the database layer". The package also builds the card, the models' requests,
  the mixture draw and the "why", and imports `plan_refs`, `provenance`, the AI question types and more; the
  docstring now lists what it holds and names the import contract (`router-log-is-a-leaf`) for what it may not import.
- `router/first_delayed_success.py`: "Lessons' durations join with TE3." They are not joined; the report's own note
  says so ("lessons' durations are not joined yet"), and the docstring now says the same.
- `router_objective/__init__.py`: listed only the receipts modules as if they were the package; it now names the
  objective, the mix, the calibration arms, the learned tail, the trace and the reports, then the receipts.
- `router/lesson_suggestions.py` said a later stage "adds the continuation term" for resume
  cards; no such term exists (`TERMS` has none), so the comment now says resume cards move only the shared effects.

### Program-read text left alone in wave D

- `router/requests.py`: `RouterLLMAnswerV2` and `RouterLLMRestraintV3` class docstrings (provider wire models).
- `params/parameter_registry.py` reads `# decision parameter` lines (none in the swept files).
- `config/schema.py` (excluded package) holds the field comments and class docstrings of the `router_objective`
  switches, which still say "the predecessor" and name stages; they reach JSON schemas.

### Code gaps and stale strings noticed (for a later fix)

- `router/first_delayed_success.py`: the report's note string says "lessons' durations are not joined yet"; the
  module joins none, so the "yet" is a promise nothing in the code keeps.
- `router_objective/price.py`: `grid_posterior` has no caller but its export; the stop coin's own posterior serves
  `κ0`. The docstring now says it serves no decision.
- `learner_context.py`: a comment promised the claim cards' legacy counts would last "until EP4 renders the case
  file"; nothing renders a case file yet, so the comment now states only what the counts are.

### Where wave D stopped

Done, one commit per package: `router`, `router_objective`, the top-level modules (one commit), `passage_union`,
`companion`, then one vault regeneration. Not started: `experiments` (530 flagged lines), `cli` (449, mostly Typer
command docstrings, which are CLI help: sweep only comments and non-command docstrings there), `curriculum` (385),
`instructional` (333), `ai` (288; many wire models and prompts), `field` (171), `local_embeddings` (140; check its
scripts run by path for hashed text first, as wave B said), `evsi_calibration` (137), `sim` (78), `practice_index`
(78), `projects` (73), `tui`, `remote`, `capture`, `data_capture`, `content` (16), `algorithm_versions.py` (500 lines,
read by `test_kill_switches.py`), and the previously excluded packages. Wave D's tooling is in
`~/.cache/learnloop-csweep/d/` (edit files per module, `phrases.py` for the id-free history search, `autoreflow.py`,
`schemacheck.sh`, `runtests.sh`, the schema base for `cad5b393e5`).

### Where a rewrite may have lost nuance

- `router/card.py`: every "the predecessor's card" became "the card without <section>" or "the v1 card"; the budget
  invariant is that each added section is trimmed first, so the card fits whenever the card without it would. Read
  `build_card`'s trimming comments.
- `router_objective/rollouts.py` and `tail_data.py`: the switch names replaced the batch's item and ruling numbers;
  check that each named switch is the one its code reads (`self.merged`, `self.held`, `self.consistent`, `self.link`).
- `router_objective/miss_cause.py`: "the owner's default of Nov 9" for `γ_slip`'s prior centred at 0 became "no prior
  claim that a lesson helps a slip", which is what a zero centre means, not a quoted reason.
- `router_objective/checks.py`: "the reason's name is kept from RO5's first build" became "the name stays as stored
  rows carry it"; and `chooser_items` "none from the engine since Codex re-review F2" became "the engine passes none:
  checks are placed before the decision" (confirmed: `daily_plan/engine.py` passes `chooser_items=()`).
- `serve_eligibility.py`: the module docstring's history became an invariant; and `COLD_CHECK_ASSISTED`'s comment now
  names `COLD_CHECK_HELP_TAKEN` as the one help rule's reason.
- `reader_learner_state.py`: the ruling that keeps stored model answers out is now stated as its reason (low-value
  context against the risk of exam-derived text), without the ruling's id.

## Wave E

Scope: as wave D's, starting at `experiments`, at base `5a6e8c6e49`. The only local branches newer than the base were
`ux/round4-reader` (no file under `src/learnloop/`) and the older `refactor/h3-followup-c` (four files in the excluded
`adaptive_difficulty` and `db` packages), so nothing in the swept packages was skipped as in flight. The method,
regexes and proofs are wave D's, with these changes:

- the schema base was dumped again at `5a6e8c6e49` (2,186 schemas), and every commit's dump compared byte for byte;
- **CLI help is found from the running app, not from decorators.** Typer reads a command or group callback's
  docstring as its help, and several commands are registered by call (`eval_app.command("families")(families_eval)`),
  so a decorator search misses them. `~/.cache/learnloop-csweep/e/cli_callbacks.py` walks `typer.main.get_command(app)`
  and lists every callback function (295); the reviewer skips their docstrings and `cli_docguard.py` fails a diff that
  changes one. It caught one edit (`field_classification.classify_questions`, registered by call), which was reverted
  before the commit. `tests/test_cli_help_snapshot.py` pins parameters, not help prose, so it cannot catch this;
- the reviewer also skips the class docstrings of classes whose bases name a model, `TypedDict`, `Enum` or schema
  (`~/.cache/learnloop-csweep/e/review2.py`), so a wire model's description is never even proposed for editing; the
  schema comparison remains the proof;
- `test_kill_switches.py` joined the per-package core set, as the brief asks;
- two packages may share one test run when they are independent comment edits, each proved on its own and committed
  on its own (curriculum and instructional did);
- two docstrings in `ai` (`structured_contracts`, `transport`) were rewritten after the package's full run; they
  were proved and rerun with the core set and the transport tests before the commit, not the whole broad set;
- one slip to record: a command chain that failed early ran the proof script's read-only `git diff` from the main
  checkout instead of the worktree; nothing was written there, and the proof was rerun in the worktree.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| experiments | 36 (31 edited) | 263 | 182 | 0 | 81 | 4 |
| cli | 60 (26 edited) | 333 | 92 | 0 | 241 (139 are command help) | 0 |
| curriculum | 24 (19 edited) | 214 | 185 | 0 | 29 | 2 |
| instructional | 18 (18 edited) | 208 | 184 | 0 | 24 | 1 |
| ai | 44 (22 edited) | 204 | 137 | 0 | 67 | 2 |
| **total** | 182 (116 edited) | 1,222 | 780 | 0 | 442 | 9 |

No block was deleted outright; where a comment only cited its provenance the citation went and the sentence stayed.

### experiments

The package is the contextual-embeddings experiment (E0 hosted, E1 local). Its arm and rule names (`D0`-`D3`,
`R0`-`R5`, `S1`-`S4`, `E0`/`E1`) are code identifiers and stay. What went: "fix round 4, High 8", "Codex review F17",
"paid-run round 2", "pre-paid verify L4", "re-plan 2026-10-22", "orchestrator ruling", "owner 2026-10-22" and the
spec sections. One pointer to the protocol (`docs/specs/spec_contextual_source_embeddings_experiments_v1.md`) stays
in the package docstring, as the pre-registered design the code implements, and the dated readings of external
provider pages stay (they say which version of an API the contract was pinned from). E1's supervising process was
called "the orchestrator", a word this codebase also uses for the agent that runs the work; it is now "the app
process", which `e1/local.py` already called it. `tests/test_e0_isolation.py` requires that no experiment file's text
contain `INSERT INTO`, `DELETE FROM`, `REPLACE INTO` or `CREATE TABLE`, and that `system_arms.py` hold `UPDATE `
exactly once; no rewrite touched those words.

Stale claims fixed:

- the cap: `budget.py`, `plan.py`, `runner.py`, `__init__.py` and `cli/experiments.py` said "$25"; `pins.E0_CAP_USD`
  is 40 (raised for a new authorization). They now name the cap, not a number;
- `live.py`: "never executed in the harness stage"; the paid run has run (the pins record paid run 3's spend);
- `pins.py`: the `system_verifier` route's slug and price were "PENDING orchestrator verification"; its
  `price_verified` record is filled (2026-10-22);
- `pins.py`, module docstring: "This stage ran offline. Every external fact ... is flagged
  `contract_verified=False`"; the Qwen pin, which goes through the production adapter, is flagged verified.

### cli

Only comments and non-command docstrings changed (above for how commands were found). Stage ids used as feature
names now name the feature: the success head's pre-registered replay (T8), the family memory arms (PF-a), the
problem-family generation (PF-b, "Phase 5a"), the practice index's retrieval evaluation (Phase 5b), the router's
decision log, card, mixture and judgment-route readiness (R1, R2a, R2b, R2c, R0), the calibration arms and learned
tail (RO5, RO6), the lesson offers (TE3b), the reading-path row (RW7b), the figure prefetch block (RW5d P5), the
note links (C2), recurrence groups (Slice 2 T1/M3).

### curriculum

The golden-path, commitment and depth modules cited the substrate's phases and spec sections on nearly every
docstring. The mapping: P0.4 is the goal contract (`goal_contracts`), P1 the shared substrate (commitments, depth
policy and envelope, the one-edge transition), P2 the narrow golden path, P3 the reader integration (commitment
arcs), P4 a global controller, U-018 the live depth-activation gate (`depth_transition.LIVE_ACTIVATION_ENABLED`),
U-034 the artifacts-not-API-calls shape, D3 the integration admission criterion (`integration_backfill`), C4-C6 the
confirmation's identity, edge-match and projected-milestone rules, A.3 "milestone and transition events append only
an event, no version bump". The transition service's "Step 1" to "Step 7" labels were the spec's numbering in an
order the code does not follow (2, 1, 3, 5, 4, 6, 7); they are gone, and the cross-references between them ("the
step-7 events") name the events. `integration_backfill.py` quoted the admission criterion from its spec; the quotes
stay as the rule's wording, the attributions, plan items and line numbers go, and the measured counts ("zero of 55
items observe `coordination`") are kept as measurements.

Stale claims fixed:

- `depth_rungs.select_rung_target`: "no signal at all starts at `recognize`"; the first waypoint is `recall`
  (`recognize` is a retired target, mapped to `recall` by `_RETIRED_WAYPOINT_SLUGS`);
- `depth_rungs.waypoint_slug_for_capability`: pointed a coordination instrument at "an A1 conjunctive capstone";
  `integration_backfill` records such capstones as owed, not built. It now says "author a conjunctive whole-task
  capstone".

### instructional

The canonical sources service: S1 is the source-exercise arm, S2a the discriminating valuer, S2b source-first
needs, S3 the remediation passages, S4 the typed tools, S5 the intervention outcomes; the spec's constraint and gate
ids (SC1, SC2, SC12, G2, G16, G35 ...) went and the rules they labelled stay. The Reader's follow-ups (RW6b), session
recap (RW6a), session narrative (RW6b part 2) and kept comparisons (RW4d) are named. "W1, tier 2", "W13", "W14's
words", "D36", "restored RS3" and the round and finding ids went.

Stale claim fixed: `valuation.recent_assisted_success` said a held grade is skipped "as main's readers skip it" (a
branch name); it now says every other reader skips it.

### ai

Stage ids in the route table (`routing.py`, 70 comments) now name the feature each route serves; the plan-first
transport (T1), its rounds and rulings, and the "owner decision 2026-10-21" quotes went, with the rules kept (ask,
never fall back silently; the offer is the grant). RFC and OpenID Connect section citations, Codex 0.161 behaviour
notes, and the dated readings of OpenAI's and Perplexity's documentation (with their review-record pointers) stay:
they are external facts and their evidence.

Stale claims fixed:

- `review_spend.py`, module docstring: "This mirrors the subscription rule the Slice A integration adds to
  `ai/spend.py` ... (it is not on this branch's base); M2 should switch to the shared `SpendBudget(subscription=...)`
  once both land." `spend.py` has that rule; `ReviewSpend` still builds `SpendBudget(caps)` and applies its own. The
  docstring now says so (a duplicate, recorded below as a code gap);
- `transport.StructuredRequest`: `purpose` was "currently used by the Codex SDK", which is retired
  (`agent_harness`); receipts, input capture and the chat transport's log label read it.

### Program-read text left alone in wave E

- `cli`: 139 flagged command and group docstrings (CLI help), for example `reader.label-roles` "(RW4e)", `ad`'s
  "The spec's §3.3 tables", `registry`'s "U-022 v2" and "§9.6", `field_classification.classify_questions` "T8's
  success-head paid steps"; and help strings: `contamination` ("Slice 2 T4"), `teacher` ("teacher TE1"),
  `experiments e1` ("(spec §8)"), `embeddings local`/`student` ("P2: ...", "owner-run").
- `curriculum/ai_contracts.py`: `DepthEdgeInstancePayload` ("spec v2 §depth").
- `instructional`: the wire models in `exposure.py`, `screen.py` and `reader_digest.py`
  (`ReaderDigestNarrativeV1`).
- `experiments`: the pydantic models in `anthropic_api.py` and `callers.py`; the `price_source` strings in
  `pins.py` ("orchestrator-verified 2026-10-21") are data, not comments.
- `ai`: every wire model and schema class.

### Code gaps and stale strings noticed (for a later fix)

- `ai/review_spend.py`: implements the subscription billing rule itself although `SpendBudget(subscription=...)`
  in `ai/spend.py` implements the same rule; one of the two can go.
- `experiments/contextual_embeddings/pins.py`: `price_source` strings still say "orchestrator-verified"; the
  experiment's help string in `cli/experiments.py` still cites "(spec §8)".
- CLI help: the leaks listed above are learner- and owner-facing text; changing them is a help-text commit, not a
  comment sweep.

### Where wave E stopped

Done, one commit per package: `experiments`, `cli`, `curriculum`, `instructional`, `ai`, then one vault
regeneration for the group (`54e97e954e`; the four validators pass) and `test_architecture.py` run alone once for
the group (18 passed). Not started, in the brief's
order: `field` (171 flagged lines), `local_embeddings` (140; check its scripts run by path for hashed text first),
`evsi_calibration` (137), `sim` (78), `practice_index` (78; `paid.py`'s "as before contracts" in `PaidCalls.call`),
`projects` (73), `tui` (38), `remote` (32), `capture` (29), `data_capture` (25), and `content`: wave D counted 16
lines for it, but that was its top level only; with its subpackages it has 98 files and 1,812 flagged lines, as
large as everything else here together. Then the previously excluded packages, smallest first: `placement` (147),
`goals` (196), `config` (276; schema text off limits), `params` (284; `# decision parameter` lines),
`ops` (326), `learner` (421), `substrate` (432), `scheduling` (736), `attempts` (788), `db` (1,056),
`adaptive_difficulty` (1,075), `daily_plan` (1,553), `diagnosis` (2,152), and `algorithm_versions.py`. Wave E's
tooling is in `~/.cache/learnloop-csweep/e/` (`review2.py`, `cli_callbacks.py` and its output, `cli_docguard.py`,
`applyall.sh` with per-package edit files, `runtests.sh` with `test_kill_switches.py` in the core set,
`schemacheck.sh`, the schema base for `5a6e8c6e49`, `counts.py` for per-package flagged counts).

### Where a rewrite may have lost nuance

- `experiments/contextual_embeddings/bank.py`, the relevance rubric v2 comment: the owner's quote and the spec's
  instruction went; the claim that the revision read only the development slice's disagreements (no arm outcome, no
  logged question) stays, now with its reason (so the revision cannot fit the arms).
- `experiments/contextual_embeddings/pins.py`, `ALLOCATION_USD`: "labels 24.60 -> 33.00, answers 14.30 -> 5.90"
  became the allocation as it stands ("33.00 against 5.90 for answers"); the earlier split is in the history.
- `experiments/contextual_embeddings/system_arms.probe_plan`: "Paid run 3's probability backfill was refused
  because the old probe ..." became the reason in present terms (a head-only probe refuses a whole backfill on a
  short heading permitted text also holds, and misses a leaked tail).
- `curriculum/curriculum_locks.py`: "It is not a facet lock and the owner's decision did not cover it" became "It is
  not a facet lock: a rewrite under history would change what recorded attempts were answers to", an inference from
  the arm's definition (a blueprint or assessment-contract rewrite while the LO has recorded attempts).
- `curriculum/depth_transition.py`: the step labels removed (above); read `commit_one_edge`'s comments in order.
- `instructional/reader_followups.py`, module docstring: "(its kill switch went once every vault was past the tag)"
  became "so they start at that tag (with no kill switch: every supported vault is past it)".
- `ai/output_budget.py`: "on the T6 rerun Claude Haiku 5.5 was truncated on 28 of 36 ..." became "in one measured
  retrieval run"; the numbers stay as the evidence for the policy.
- `ai/plan_fallback.py`: the owner's Q1-Q2 answers are now stated as the rules they are.

## Wave F

Scope: as wave E's, starting at `field`, at base `c182d3fde1`. The local branches not merged into `origin/main` were
checked before each package (`git diff --name-only origin/main...<branch>` for the ten most recent): only
`refactor/h3-followup-c` touches `src/learnloop/` (four files in the excluded `adaptive_difficulty` and `db`
packages), so nothing in the swept packages was skipped as in flight. The method, regexes and proofs are wave E's,
with these changes:

- the schema base was dumped again at `c182d3fde1` (2,186 schemas), and every commit's dump compared byte for byte;
  the CLI callback list was taken again from the running app (295 callbacks, the same as wave E's);
- **the regex misses ids with a letter suffix** (`PF-a`, `PF-b`, `PF-c`): `field` used them as feature names in about
  twenty places the scan did not flag. `~/.cache/learnloop-csweep/f/phrases2.py` adds them to wave D's id-free
  phrase search, with `spec` used as a document, `landed`, `Tier N` and `successor`; its hits are judged like the
  flagged blocks but, as in waves C to E, are not in the flagged counts;
- two packages may share one test run when they are independent comment edits, each proved and committed on its own
  (`evsi_calibration` with `sim`, as in wave E);
- in `sim` and `evsi_calibration`, ids that name pre-registered things are code-level names and stay: the gate ids
  (`G-AD2-18`, `G-AD3-7`: the seeds are spelled `"g-ad2-18"`), the claim ids of the multi-family study (`C1b`,
  `C2a`, `S4`, `A4`: arguments of `paired_claim`), the policy names (`voi_successor`, "the successor" for that arm),
  and pointers into the pre-registration records (`docs/reviews/adaptive-difficulty-ad23.md` §1.5-1.9 and its
  amendments `A4`-`A19`, `docs/reviews/slice-2-t8.md`): those records are what the gates and claims are judged
  against. Spec section citations went.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| field | 19 (18 edited) | 101 | 80 | 0 | 21 | 0 |
| local_embeddings | 13 (13 edited) | 83 | 59 | 0 | 24 | 1 |
| evsi_calibration | 17 (12 edited) | 82 | 55 | 0 | 27 | 1 |
| sim | 14 (8 edited) | 65 | 34 | 0 | 31 | 0 |
| practice_index | 15 (10 edited) | 67 | 60 | 0 | 7 | 0 |
| projects | 11 (9 edited) | 45 | 31 | 0 | 14 | 2 |
| tui | 11 (7 edited) | 32 | 25 | 0 | 7 | 0 |
| remote | 7 (7 edited) | 23 | 14 | 0 | 9 | 0 |
| capture | 8 (6 edited) | 17 | 17 | 0 | 0 | 0 |
| data_capture | 4 (3 edited; `gates.py` skipped) | 14 | 5 | 0 | 9 (3 in the skipped file) | 0 |
| **total** | 119 (93 edited) | 529 | 380 | 0 | 149 | 4 |

Wave E's "flagged lines" per package (171 for `field`, ...) count lines; the table counts blocks, so the numbers are
smaller. No block was deleted outright: where a comment only cited its provenance the citation went and the sentence
stayed. Most kept blocks are version tags (`mvp-0.13`, `v2`..`v6` histories), `# noqa` reasons, the "owner" as the
vault's owner, Codex as a billing transport, FSRS "reviews", experiment and arm names (`E0`/`E1`, `R0`, `V1`-`V3`)
and the pre-registered ids above.

### field

Stage ids used as feature names, each checked against the code: `PF-a` is the family memory arms (and the families
report), `PF-b` problem-family generation (its skeletons and solver-panel difficulty), `PF-c` the unverified
criteria the valid-alternative gate records, `T8` the learner success head and its pre-registered report
(`make_t8_analysis` and `docs/reviews/slice-2-t8.md` keep the name), `RW2d` the workbench signals
(`WORKBENCH_FIELD_SIGNALS_ALGORITHM_VERSION`), `DL1` the daily plan, `R1` the router decision log, `G11` the rule
that only a calibrated predictor may be active (`validate_active_predictor`), "the learner-text gap successor" the
algorithm version `LEARNER_TEXT_GAP_ALGORITHM_VERSION` with its sooner-check switch. The success head's
pre-registration history keeps its dates (they establish that each version came before any run on owner data) and
loses who decided and "amended in review". `confusion_blocks_fast_track` said it "does not mutate F2 routing"; it now
names where live fast-track routing is (`placement.rules`).

### local_embeddings

Checked first, as waves A and B asked: nothing hashes this package's source text. `worker.py`, `student_trainer.py`
and `student_server.py` are run by path with `-I` in the separate environment (`launcher.scope_command`,
`student_server`, `source_retrieval.query_student`), and only executed; `identity.space_id` hashes pinned values (the
model files' digests), not these files; `params.parameter_registry` reads `pins.py`, `fusion.py`, `student_pins.py`
and `student_decision.py` by path, for numeric constants (by AST) and `# decision parameter` lines (there are none);
nothing reads a `__doc__`. `tests/test_local_index.py` parses `worker.py`'s AST for its imports.

`P0`/`P1a` (the local document space: true-token profiling, setup) and `P2` (the query student) now name what they
are; `keep` labels stay (they mark guardrails, by the module docstrings' own convention), their spec sections go.
E1 stays where it names the experiment whose measurements and frozen record these values come from. "A crashed
orchestrator" in the GPU meter is the caller (the module's own word), "the orchestrator's preflight" the app's.

Stale claim fixed: `pins.py` said `tests/test_local_embeddings_pins.py` pins every moved value equal to E1's; no such
file exists. The check is `tests/test_local_index.py::test_the_moved_pins_equal_e1s`, now named.

### evsi_calibration and sim

Research harnesses, so most of their ids are names of pre-registered things and stay (see the method changes above).
What went: review findings in every version history (the versions stay), "owner-approved" and "owner decision"
dates, the stages `evsi-single-family-unbounded` and `evsi-multisim` as provenance, spec sections, `FG1`, `KM2`,
`TE1`/`TE2`/`TE3a`, `U-014`, `Q33` and a UX round. "Today's" hand-set vocabulary, incumbent and serving became "the
live" one: the code reads the live constants (`probe_families.CONTRAST_CONFUSABLE_DEFAULT_ROWS`), so the claim is
about the code, not the day. Router stage ids in the live report now name the router decision log (`R1`) and the
plan presentation receipt (`R2a`); "the value-of-information successor" outside the study's arm names is the
value-of-information stopping (mvp-0.21).

Stale claim fixed: `evsi_calibration/__init__.py` opened "Value of information is about to become the only limit on
probes and follow-ups"; the value-of-information stopping is built (its four sites are joined in `live_report`), so
it now says value of information decides when probes and follow-ups stop.

### practice_index and projects

`Slice 2 §5.9` was the practice index itself, `Phase 5a` problem-family generation, `Phase 5b` the rerank and its
receipts, `T6` the tutor's span retrieval and rerank, canonical sources `S0`/`S1`/`S4` the caller context, the
source-exercise arm and the typed tools, `RW5b` the explorable judgment, `RW6b` the Reader's follow-ups and session
narrative, `method-explicit-3` the presented prompt with its required method. Four comments recorded that a fixed
output cap "is retired, owner 2026-10-12"; they now say the route's policy budget applies, not a fixed cap.
`PaidCalls.call`'s "as before the contract" / "as before contracts" (wave C's open item) now says what happens: a
saved answer is reused through `validate` alone; an incomplete answer goes back to the caller's own handling. The
receipt docstring (`PracticeConstraints.as_dict`) kept its invariant in present terms: the later fields are left out
at their defaults, so a plain relevance request writes only the base fields.

In `projects`, `M1`/`M2` (milestones), gates `G1`-`G6`, principles `P1`-`P6`, decision `D6`, `M1b`, review findings
and spec sections went; the rules stay (questions never render before they are due, the grader is blind, an
unsupported reason is never a key, probe answers are practice only). Stale claims fixed:

- `projects/__init__.py` and `experiment_store.py` said "M2 imports the store into the vault" and "M2's
  `import-experiment` reads it"; nothing implements an import (the word appears only in that docstring). Both now
  say nothing imports the store yet.
- `capture._excluded_reason` called `project.min_diff_lines` "the spec's M1b randomization threshold (§5.1), not an M1
  probing filter"; nothing reads it but the report's configuration listing, and the docstring now says so.

### tui, remote, capture, data_capture

`DL0`/`DL1`/"daily-loop P2" are the minutes-only Start, the daily plan and Next opening the queue's head; probe
redesign sections, `UX Phase 4 round N`, `round 3` (the required method) and the dated owner decisions went from the
TUI. In `remote`, `spec_mcp_frontend_c1` sections, `C1`/`C2`, `MCP-7`, `Q12`/`Q13`, `WF-R12`, `LP-min (a)` and
"learner data-relax 2, owner principle 2026-11-01" went; the rules stay (the URL is the credential; viewing changes
nothing; the learner's questions are not private, so the bounded arguments are kept). "Mobile M2 can attach the same
way later" now says another remote frontend could. In `capture`, mobile spec sections, `M1`/`M2`/`M2a`, `V3`/`V4`,
`R2`/`R7` and "orchestrator ruling" went; `devices.py`'s note that the owner's request kept scopes and exchange
"even though the later on-disk spec removes them" now says only that pairing keeps them on purpose. In
`data_capture`, `A1`-`A4`, `A12`, `G-AD1-11`, "landing ruling R1"/"ruling R6" and "Codex re-review F1" went.

### Program-read text left alone in wave F

- Every pydantic model, TypedDict and Enum class docstring in the ten packages (the reviewer skips them; the schema
  dump, 2,186 schemas, was byte-identical after every commit). `practice_index/contracts.py` has two.
- No CLI command docstring is in these packages; the guard found none changed.
- `local_embeddings`: the files the parameter registry reads keep every numeric constant line as it was (code lines
  are proved equal anyway).
- `test_answer_signal_arms.py` (files naming `answer_signals`), `test_ux_phase4_feedback.py` (files naming
  `config.ui`) and `test_e0_isolation.py`'s SQL words: no rewrite added any of them.

### Code gaps and stale strings noticed (for a later fix)

- `field/item_content.py`: the coverage report's string says "unavailable: no item/skeleton recipe (PF-b not
  landed)", and `field/evaluation.py`'s "unavailable: PF-b skeleton measurements not present"; problem-family
  generation exists, so the first string's reason is stale. `success_head_analysis.py`'s report string cites
  "(Slice 2 §11)".
- `projects`: nothing imports the project store into the vault, though the store mirrors vault tables for it;
  `project.min_diff_lines` is configured and reported but read by nothing.
- `evsi_calibration` and `sim` keep the word "successor" for the `voi_successor` arm; a reader meeting it outside
  the study should read it as the value-of-information stopping (mvp-0.21).
- `pins.py`'s pointer to a test file that did not exist was a doc defect only; the test itself exists.

### Files skipped as in flight

- `data_capture/gates.py`: touched by the local branch `refactor/d6-part2-wip-orig` (last commit 2026-11-14, not
  merged), so it was left whole although the branch is old. Its three flagged blocks ("RO0's receipts", "(A4)", "its
  kill switch went once every vault was past the tag") remain.

### Where wave F stopped

Done, one commit per package: `field`, `local_embeddings`, `evsi_calibration`, `sim`, `practice_index`, `projects`,
`tui`, `remote`, `capture`, `data_capture` (all of the never-excluded packages but `content`), then one vault
regeneration for the group (`7ed6f4f642`; the four validators pass) and `test_architecture.py` run alone once (18 passed). `content` was not started: with its six
subpackages it holds about 1,800 flagged lines (`authoring` 470, `synthesis` 382, `pipeline` 357, `facet_identity`
247, `proposals` 216, `sources` 140), and the session's remaining capacity went to the record instead of a partial
subpackage. Start with `content/sources` (16 files, 83 flagged blocks; `exam_material.py` 31 and
`role_authority.py` 14 hold most of them; nothing in it reads a `__doc__` or hashes its own text), then one
subpackage per commit. `data_capture/gates.py` waits for `refactor/d6-part2-wip-orig` to land or be dropped. Then
the previously excluded packages, smallest first, as wave E listed them.

Wave F's tooling is in `~/.cache/learnloop-csweep/f/`: the per-package edit files and maps (`edits/`), `phrases2.py`
(the id-free and letter-suffix search), `mkmaps.sh` (maps plus a dry run of every edit file on a scratch copy),
`schemacheck.sh` and the schema base for `c182d3fde1`, `cli_callbacks.txt`, the per-group test logs and `.extra`
lists, and `notes.txt`.

### Where a rewrite may have lost nuance

- `field/outcomes.py`, the debug-payload comparison: "PF-c attempts stay outside this comparison, as they were in M2,
  so the validation counts keep their meaning" became "so the counts mean the same for every stored payload: older
  debug payloads scored such a criterion, while the derivation (like the live debug outcome) leaves it unassessed".
  The "older payloads scored it" part is an inference from "since the decision the live debug outcome leaves it
  unassessed too, so the two now agree"; read the loop over `unverified_attempts` in `data_check`.
- `field/signals.py`: `interaction-signals-v1`'s 0.3 mass, "D12 does not specify a number", became "a chosen cap, not
  a measured one".
- `field/workbench_signals.py`: "the owner's ruling for an empty stuck answer" became "no more than an empty stuck
  answer does"; the stuck answer's own row, "the predecessor's", is now the stuck-answer derivation's.
- `local_embeddings/pins.py`, the module docstring: "Moved from E1 ... pins every moved value equal" is now stated as
  copies kept equal by a named test, because the production package may not import the experiment.
- `evsi_calibration/__init__.py`: "about to become the only limit" became "decides when probes and follow-ups stop";
  check against `scheduling.voi_stopping` if "only" mattered.
- `evsi_calibration/live_report.py`, `_staged_attempt`: "the error review F6 fixed for follow-ups" became "which
  mis-binds a follow-up whose offer another decision produced", taken from `_followup_attempt`'s docstring.
- `evsi_calibration/compare.py`: the stage's purpose ("the multi-family review found such a bound binding") became
  the reason the bound matters (it censors exactly the episodes a value rule is judged on), as `policies.py` states.
- `practice_index/retrieval.py`, `PracticeConstraints.as_dict`: "writes the receipt Phase 5b wrote" became "writes
  only the base fields, as receipts written before those fields existed did"; the invariant (receipts stay
  comparable) is kept, the stage name is not.
- `capture/devices.py`: the reason pairing keeps scopes and exchange (the owner asked for it over a later spec
  revision) went with its provenance; only "on purpose (revision 2 pairing)" remains.
- `projects/probes.py`, two comments: "fails with the stage's own error, as before contracts" became "..., not a
  contract error".

## Wave G

Scope: `src/learnloop/content/` (six subpackages), then `src/learnloop/data_capture/gates.py`, at base `120eeae7bb`.
The method, regexes and proofs are wave F's (tooling copied to `~/.cache/learnloop-csweep/g/`), with these changes:

- the schema base was dumped again at `120eeae7bb` (2,186 schemas) and every commit's dump compared byte for byte;
- `blocks.py` prints every flagged block whole (scan regex or wave F's `phrases2.py` regex), and marks a class
  docstring with its bases, so a `WireModel`, `BaseModel` or `StrEnum` docstring is seen as possibly schema text
  before it is judged;
- `content` holds model prompts and structured-output schemas. Before each package: no file in it reads a
  `__doc__` or its own source, nothing hashes its text, and `tests/identity_pins_helpers.py` pins function outputs,
  prompt versions and dumped models, not docstrings. The parameter registry reads the source of
  `block_health.py`, `laddered_stems.py`, `conjunctive_items.py`, `concept_animation.py` and `practice_leakage.py`
  for numeric constants and `# decision parameter` breadcrumbs; every changed file keeps its breadcrumb count and
  every code line (the proof), and `tests/test_registry_audit.py` passes;
- independent packages shared a test run (`facet_identity` with `pipeline`, `synthesis` with `authoring`), each
  proved and committed on its own; the test list per run was the core and broad scanner set of earlier waves plus
  every test file that imports a changed module directly or names its path (`affected_tests.py` returns nearly the
  whole suite for these modules: `exam_material` and the pipeline are imported everywhere), at most 25 files per
  pytest run, `-n 2`, in a 5 GB scope; `test_identity_pins.py`, `test_lesson_steps_ls2_census.py` and
  `test_architecture.py` ran alone after each.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| content/sources | 16 (14 edited) | 83 | 66 | 0 | 17 | 3 |
| content/proposals | 11 (9 edited) | 136 | 97 | 0 | 39 | 0 |
| content/facet_identity | 9 (8 edited) | 133 | 79 | 0 | 54 | 0 |
| content/pipeline | 17 (14 edited) | 259 | 200 | 0 | 59 | 1 |
| content/synthesis | 24 (20 edited) | 242 | 185 | 0 | 57 | 2 |
| content/authoring | 21 (19 edited) | 300 | 252 | 0 | 48 | 3 |
| data_capture (`gates.py`) | 1 (1 edited) | 3 | 3 | 0 | 0 | 0 |
| **total** | 99 (85 edited) | 1,156 | 882 | 0 | 274 | 9 |

Blocks, not lines (wave F's "about 1,800 flagged lines" for `content` are lines). As in wave F no block was deleted
outright. Most kept blocks are `# noqa` reasons; "owner" as the vault's owner (`SourceMarks.owner`, `judge = owner`,
"the owner's mark", `OwnerEdit`); the provider wire models' class docstrings (below); migration numbers that state a
schema fact (065, 175, 196-198, 204, 218); algorithm and prompt version tags (`mvp-0.11`, `mvp-0.36`, `mvp-0.61`,
`mvp-0.63`, the prompt versions' `-v2`/`mvp-0.x` histories); Codex as a provider and billing route; the Tier-1
Decider (a config key); measurements with their data (43 attempts on `fixtures/linear_algebra`, 72 % / 28 %, 6 of 55
items, 18 of 19 integration components, the GLM-OCR check's 7/7 and 13/13, the Haiku 5.5 token counts); pointers to
`docs/reviews/exam-protection.md`, `docs/reviews/reread-safety.md` and `docs/reviews/refactor-bug-ledger.md`; and
domain words the patterns catch ("review" of a proposal or a source object, a "later stage" of the pipeline).

### content/sources

`exam_material.py` (31 blocks) lost its stage name and dates ("exam-protection stage, 2026-10-13", "protection
redesign, 2026-10-15; extraction identity, the same day's fourth round"), "Owner rule", "Codex review F1"-"F6",
"identity review F2", "DL1's order", "the predecessor's" (the kill switch's off arm now says no selection applies the
rules), and "PF's parent quotes" (a problem-family context's). `exercise_statements.py`'s "S1" is the exercise
import. `role_authority.py`'s `§4.2`, "Curriculum C3" and "Codex verification of F6" went. The "owner's mark" stays:
it is the vault owner's action and the code's own vocabulary.

Stale claims fixed: `role_authority`'s docstring said the synthesis span protocol and append policy would read it "in
later milestones"; they do, and it now lists its readers. `source_outline` called the inventory markers "an M4 seam,
empty/false for now"; they are read from the cached inventories. Its authors helper said "M4/M6 populate it";
nothing does, and it now says the list is always empty.

### content/proposals

`method_phrasing.py` carried eleven review findings (F3-F7, F11, F14) and an "owner rule 2026-10-13"; the measured
token under-run keeps its numbers and loses its date and finding id. `apply_protocol.py`'s `K3.5`, `D-11` and
`§10.2`, `patches.py`'s `K3.5`, `D-10`, crash windows `W2-W6`, "facet locks removed (owner, 2026-10-12)" (now: a facet
carries no identity lock) and the "Meas §3.A1/A3-A5" channel comments (now named: criterion targets, error hunts,
contrast pairs, discrimination profiles) went. `proposals.py` lost the diagnostic spec's section numbers, "fix
rounds 10-12" and "sends exactly as before" (now: sends the request unguarded).

### content/facet_identity

`actions.py` and `authority.py` held most of the 133 blocks: "Codex review F1"-"F12", "Codex re-review 2, F7",
"owner, 2026-10-12/13", "handoff §4" and "ingestion §4.2". The kill switch's `EXPLANATORY_ONLY` rule was "the
predecessor rule"; it is now "the stricter rule" throughout. `judge.py`'s "Slice 2 T1", "router R0", "router spec
§6" and "Slice A" became the module or concept they named (`learnloop.matching`, the router's judgment labels, the
shared spend controls); `plan.py`'s `T5` and `D2` are the embedding nomination and the mint gate. Kept: the dates on
`KNOWN_PRICES_PER_MILLION` ("listings checked 2026-10-12", "2026-11-09"): they date a price, not a decision.

### content/pipeline

`add_source.py` (89 blocks) lost "UX Phase 1", the UX spec's `Q3`-`Q7`, "usability round 1/2" and "U4/U7/U8",
"finishing pass, F8/F9", "reading-hardening verify", "T1 redesign D" and the money section's "owner's 2026-10-13
caps direction"; where a usability finding was the reason, the reason stays in present tense ("so a paper is never
'Getting this book ready'"). `reread.py`'s module docstring narrated the incident ("broke a studied book today",
`E1`/`E2`); it now states the two failure modes it guards against, and its section headers name them.
`import_jobs.py` lost "GLM-OCR second/third review F2-F14"; `runner.py` and `jobs.py` "§6.2", "mobile PR-3",
"RW1a/RW1b", "round 5, Medium 2" and "Codex verify F11".

Stale claim fixed: `build_plan` called the cached-inventory markers an "M4 seam: all False"; they are read.

### content/synthesis

`facet_mint_gate.py`'s module docstring quoted "D2" of the measurement spec verbatim ("WHAT D2 SAYS, VERBATIM",
"THE ONE PLACE THIS DEPARTS FROM A LITERAL READING"); it now states the criterion, why the persona harness is the
test, and why an untested candidate is minted `proposed` rather than aliased, with no spec ids. `graph_nomination.py`
and the files that call it lost "Slice 2 T5", "R1", "R4" and "Phase 1"; the data keys `d2` and `d2_cosines` stay
(they are names the record stores). `source_append.py`'s "§10.3's lane" is the routine-link lane, "owner, KX4" and
"refactor bug K2-6" went. "Pre-T5 request" and "pre-change scope" became the invariant they meant (a switched-off
nomination or facet identity leaves the request or scope without its entry, byte-identical).

Stale claims fixed: `synthesis_gates` said the identifiability hook awaited "KM5's doctor ... until then" the
degenerate check runs; bootstrap synthesis fills the hook. `source_coverage` said curriculum linkage "becomes
available when `entity_source_links` lands in M5/M6"; the table exists, the preview does not read it.

### content/authoring

`persona_gate.py` (44 blocks) and `practice_generation.py` (62) carried the measurement spec's ids (`§3.0`,
`A1`-`A5`, `B1`-`B3`, `§5.8.2`, "Stage 5.1/5.3/6/7", "plan item 5.3/6.1/6.4") and adaptive difficulty's "A8", "fix
round 9-12", "Codex verify F21/F37"; the instruments are now named (error hunts, contrast pairs, discrimination
profiles, laddered stems, the blinded realism matcher, the generator-family identity). The persona gate's "WHY THE
LIVE PATH BYPASSED IT" became "WHY IT RUNS AS A ROW TRANSFORM" (the same facts in present tense, checked:
`proposals.generate_diagnostic_proposal` still has no production caller). `laddered_stems.py` and
`contract_commissioning.py` keep their hypotheses, revert criteria and measured numbers without the spec's section
numbers and "Step 0". `concept_animation.py`'s "Reader RW5d P2b" and "Codex review F1/F3/F12" went; its `keep:`
markers stay (the constant-audit convention).

Stale claims fixed: `persona_gate.InstrumentClass` said error hunts, contrast pairs and discrimination profiles were
"not authorable yet"; the proposal schema has `error_hunt`, `contrast_of`/`differing_component` and
`discrimination_profiles`. `PERSONA_GATE_VERSION`'s comment expected the semantics to change "when B2 lands"; the
realism-licensed promotion is in (`v2`). `gate_precision` called the realism matcher a "future producer"; it exists
(`persona_realism`), and the docstring now says what each producer would supply.

### data_capture/gates.py

The file wave F skipped for `refactor/d6-part2-wip-orig` (unmerged, last commit 2026-11-14) was done, as the
orchestrator asked: "RO0's receipts" is the router objective's, "(A4)" went, and "its kill switch went once every
vault was past the tag" now says every supported vault (`OLDEST_SUPPORTED`, `mvp-0.84`) is past `mvp-0.44`. The
branch's three-line change to this file will conflict on rebase.

### Program-read text left alone in wave G

- Every `WireModel` class docstring in `content/proposals/ai_contracts.py` and `content/synthesis/ai_contracts.py`
  (provider schema descriptions, some dumped into identity pins): they keep `§3.A1`, `§3.A5`, `A1`-`A4`,
  `knowledge-model §3.2/§7.2`, `§8.5`, `§10.2`, `T5`, "owner rule 2026-10-13", "Codex review of the reword confirm,
  F5", "Codex re-review F6", "owner, 2026-10-12". `AppendFacetWording` and `AppendRestructure` also narrate the
  removed facet locks. `StrEnum` docstrings were edited only where the schema dump stayed identical (it did).
- Field `description=` texts in `content/proposals/ai_contracts.py` ("Meas A2"-"Meas A5"), and the model prompts in
  `content/synthesis/ai_contracts.py` ("spec §7", "spec §8", "spec §8.5", "spec §10"): prompt and schema bytes.
- Messages and persisted strings: `persona_gate.py`'s precision remedy ("B2's realism matcher and B1's planted side"),
  `facet_identity/actions.py`'s `UNDO_LIMITS` ("A5 notes": the missing-vocabulary notes) and manual-authority
  rationale ("ingestion §4.2", twice), `patches.py`'s refusal ("§4.2"), `facet_candidates.py`'s report note
  ("knowledge-model §3.3"), `source_append.py`'s diagnostics ("§4.2", twice).
- `source_coverage.CURRICULUM_LINKAGE_SEAM = "entity_source_links_m5_m6"`: a value two tests assert.

### Follow-ups

- A non-comment change for the strings above: the stage ids in prompts, schema descriptions and learner- or
  reviewer-facing messages (a prompt or schema change bumps its version and the identity pins, under the algorithm
  change playbook); `UNDO_LIMITS`' "A5 notes" is the one a learner can read.
- `source_coverage` never reads `entity_source_links`, so its curriculum-linkage axis is always `unlinked`.
- `source_outline._derive_authors` always returns `[]`.

### Where a rewrite may have lost nuance

- `facet_mint_gate.py`, `laddered_stems.py`, `contract_commissioning.py` and `persona_gate.py` no longer quote the
  measurement spec; a reader who wants the original wording of a hypothesis or revert criterion finds it in
  `spec_measurement_efficiency_v1.md` by searching the instrument's name.
- `reread.py`'s docstring no longer says the failure modes were found on the owner's books with the GLM-OCR live
  check; `docs/reviews/reread-safety.md` is still named as where they are recorded.
- `source_append.normalize_facet_restructure`: "It used to be dropped because exam units never reach the model as
  text" became "An uncited reword may be exam-driven (exam units never reach the model as text)", the reason the
  confirm shows that it cites nothing.

### Where wave G stopped

`content` is done (all six subpackages) and `data_capture/gates.py`. Next: the previously excluded packages,
smallest first, as wave E listed them.

## Wave H

Scope: the first seven of the packages earlier waves excluded because they hold persisted meaning, in order `goals`,
`placement`, `params`, `config`, `learner`, `substrate`, `ops`, at base `e9feda852b`. No local branch newer than
`origin/main` touched them (checked before the first package). The method, regexes and proofs are wave G's (tooling
copied to `~/.cache/learnloop-csweep/h/`), with these changes:

- the schema base was dumped again at `e9feda852b` (2,186 schemas) and every commit's dump compared byte for byte;
- **pure citations are removed by a script, then read.** `autocite.py` deletes a parenthetical that holds a `§` and
  nothing but citation tokens (`(§5.2)`, `(knowledge-model §9.2)`, `(§5.4 q.3/q.4)`, `(KM §9.6)`) from comments and
  from module and function docstrings, never from class docstrings (they can be schema text). Every such deletion is in
  the diff and was read with the rest; a citation inside a sentence, or one that carried meaning, was rewritten by hand;
- `strict.py` is `blocks.py` with a narrower regex (ids, sections, specs, dates, findings, owner decisions, history
  words) for the large files, where the broad regex mostly returns domain words ("review", "follow-up", "owner",
  "Codex" as a route);
- **the config package's model docstrings are schema text.** Every `BaseModel` in `config/schema.py` reaches
  `model_json_schema()`, so no class docstring there was edited; only `#`/`#:` comments changed. A first pass edited
  `config.retired.KeepsRetiredFields`'s docstring (it cites "arc C"); the schema comparison failed on exactly that
  class and the edit was reverted;
- `params`: the parameter registry reads `# decision parameter` lines from the modules of its inventory, and its
  rationale strings are mirrored into each vault's `parameter_registry` rows. Only comments changed; the breadcrumb
  count of every changed file is unchanged (`fitted_params.py` 1, `parameter_registry.py` 3) and
  `tests/test_registry_audit.py` joined the core set;
- test runs: the core set (CLI help snapshot, structure ratchets, test layout, kill switches, registry audit), the
  broad and scanner sets of waves B to G, every test that imports a changed module directly or names its path, and the
  package's source-text readers (`srtests.sh`); at most 20 files per pytest run, `-n 2`, one run at a time in a 4 GB
  scope. `test_identity_pins.py`, `test_lesson_steps_ls2_census.py` and `test_architecture.py` ran alone after each
  group. `placement`, `params` and `config` shared one run (independent comment edits, each proved and committed on
  its own), as did `learner`, `substrate` and `ops`.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| goals | 19 (14 edited) | 147 | 132 | 0 | 15 | 0 |
| placement | 9 (9 edited) | 78 | 57 | 0 | 21 | 0 |
| params | 4 (3 edited) | 190 | 187 | 0 | 3 | 0 |
| config | 8 (4 edited) | 164 | 45 | 0 | 119 (55 are model class docstrings) | 0 |
| learner | 28 (25 edited) | 261 | 210 | 0 | 51 | 2 |
| substrate | 26 (22 edited) | 268 | 223 | 0 | 45 | 1 |
| ops | 31 (27 edited) | 218 | 167 | 0 | 51 | 1 |
| **total** | 125 (104 edited) | 1,326 | 1,021 | 0 | 305 | 4 |

Blocks, not lines, counted at the base by the broad regex (`scan.RX`); "kept" means the block's exact text is still in
the file. The id-free and strict searches found more, which were judged the same way but are not in the counts.

### What was kept, and why

- **"Successor" and "predecessor" naming a tagged algorithm version.** `facet_state_reader.py`, `mastery.py`,
  `replay.py`, `learner_profile.py`, `upgrades.py`, `kill_switches.py` and `template.py` use them for the two sides of
  a tag (`SUCCESSOR_CHAIN`, "the facet-belief successor (mvp-0.59)", "the claim-fixes successor", a `Link`'s
  predecessor): that is the code's vocabulary, and the tag beside it is the fact. Where "the predecessor's" meant
  "as before this feature" with no tag (most `config/schema.py` switch comments), it now says what the off path is
  ("the prompt without the learner's state, byte for byte").
- **Version histories.** `CANONICAL_PROJECTION_VERSION`'s v1 to v8 notes keep their "Before vN ..." sentences (they
  say what each version changed in derived state); only the stage names beside them went ("pre-P2", "stabilization
  A3", "pipeline audit"). `COLD_PROBE_POLICY_VERSION` v1/v2, `item_fingerprints` v2 and `pf_generation` v2 likewise.
- **Measurements with their data**: 55 of 64 contract cells and 0 of 19 integration cells reachable on
  `fixtures/linear_algebra`, 43 attempts spent, 25 of 39 facets uninstrumented, `14/39 = 0.36`, "about 17x".
- **Code-level names**: `goal_contracts`' "Check 1" to "Check 5" (the function's five checks), the `b2` suite, the
  Tier-1 Decider (a config key), `P0` where it names `p0_effective_evidence_mass`'s masses, `pfc_*` functions and
  `PFC_*` constants (prose around them now says "unverified criteria"), `predecessor_blocking` and
  `blocking_with_predecessor` in placement (the derivation without workbench rows, now said in words), the
  "Layer-5" contract shape, migration numbers stating schema facts (065, 078, 124, 132, 139, 141, 170, 174, 198, 214,
  220, 234, 246, 262), `ADR-017`/`ADR-019`, and pointers to `docs/reviews/` records (`refactor-floor-2-design.md`,
  `followups-oct31.md`, `decider-v1-2.md`, `evsi-calibration.md`, `learner-blindness-relax.md`,
  `adaptive-difficulty-ad23.md` §1.2 as the pre-registration).
- `# noqa` reasons, untouched.

### Stage ids and what they name

`PF-c` is the valid-alternative gate's unverified criteria, `PF-b` problem-family generation, `A6` the belief
withdrawal in `surfaced_beliefs`/`independence_audit`/`hypothesis_claims` but the opportunistic trace observations in
`canonical_projection`/`facet_evidence_timeline` (the measurement spec's §3.A6), `A1` guard 1/2 the supporting-credit
license and the embedded-credit cap, `A2`/`A3`/`A5` laddered stems, error hunts and discrimination profiles, `B1`/`B3`
capability dominance and prerequisite entailment, `D1`/`D2` the collapse candidates and the facet mint gate, `§5.7`
the delayed cold probe, `§5.8.2` the reachability measurement, `KM2`/`KM3` the canonical projection and the dual-axis
split, `RW2d` the workbench signals, `RW6a` the session recap's "Since last time", `RO0`/`RO1`/`RO4`/`RO5`/`RO6` the
router objective's receipts, its surprise-factor switches, the objective and use weights, the calibration arms and
the learned tail, `S1` the exercise import, `S5` the retrieval intervention outcomes, `T4`/`T5`/`T6` (Slice 2) the
contamination scan, the stored-vector nominator and the keyword index, `T8` the success head, `C0a`/`C0b`/`C2`/`C3`/`C5`
section coverage, the deliverable path, note links, exam scoping and notes as learner text, `LP-min (a)` the claim
fixes, `P1 step N` the substrate's modules by name, "today's rule" in placement the default rule (any miss returns
the LO to learning).

### Stale claims fixed

- `learner/capability_mapping.py`, module docstring: the allocation's consumer, "the mvp-0.7 write path", "lands with
  KM2"; it exists, and the docstring now says the allocation's consumer is that write path.
- `learner/recall_calibration.py`: "`learnloop init` now writes the P0.5 default (mvp-0.8)"; init writes the latest
  algorithm version, which is why the scaffold vault is pinned. The comment now says so.
- `substrate/p0_projection.py`, module docstring: "The default projection version is NOT flipped here; that cutover is
  P0.5's job"; the vault's algorithm version decides the default, and the docstring now says that.
- `ops/settings_store.py`, module docstring: its two write paths were "both new to the codebase (config was previously
  read-only)"; `ops.upgrades.rewrite_algorithm_version`, which the same docstring names as the pattern it mirrors, also
  writes the config. It now says only "Two write paths".

### Program-read text left alone in wave H

- `config/schema.py`: every model class docstring (55 flagged by the broad regex, 43 by the strict one). They are the
  JSON schema descriptions of the config models and still use "the successor" (51 times), "the predecessor" (39),
  `TE1b`, `TE3b`, `§12.1`, `§12.2`, for example `FacetDiagnosticConfig`, `DiagnosisConfig`, `RouterObjectiveConfig`,
  `TeacherConfig`, `AdaptiveDifficultyConfig`. Field `description=` texts are data too and were not read for edits.
- `config/retired.py`: `KeepsRetiredFields`' class docstring ("arc C retired", a schema description: the one edit the
  schema comparison caught), and the step labels in `RETIRED_FIELDS` rows (`D7`, `K10.16`, `G2-R33`, `H6`, `F2`,
  `ink-glm-ocr`), which are row data.
- `config/template.py`: the decision-only template is a string written into every new vault's `learnloop.toml`; it
  names `PF-b` in a comment of that TOML.
- `params/parameter_registry.py`: about 99 rationale strings carry stage ids, review findings or owner decisions
  ("FG1 spec §8: the structural bound ...", "keep (Codex re-review F8): ...", "keep: owner decision, clarified in step
  5: ...", "kill switch for RO1's successor mvp-0.46 ..."). They are mirrored into each vault's `parameter_registry`
  rows (the file's own "Kept byte for byte" comments say so), so a rewording changes persisted rows.
- `placement/report.py`: three report notes ("Slice 1 E1 measures ...", two naming `PF-c`).
- `ops`: `plan_transport`'s message ("plan-first transport, owner decision ..."), `pf_generation`'s refusal ("the PF-b
  kill switch"), `capture_report`'s section label ("router objective RO5 §9 item 6"), and the upgrade table's rows and
  tag names in `upgrades.py` (only its comments and docstrings changed).
- No CLI command docstring lives in these packages (the callback list from the running app names none); none changed.

### Follow-ups

- One data-string change for the text above, under the algorithm-change playbook where it reaches persisted state:
  the registry rationales (a refresh rewrites every vault's `parameter_registry` rows), the config model docstrings
  (they move the config JSON schemas), the template's TOML comment (new vaults only), and the report and refusal
  strings (no persistence).
- Seams documented as empty, now said plainly: `instrument_serving.unservable_reason` has no arms and returns None;
  `facet_diagnostics.INFERRED_CELL_COVERAGE_DISCOUNT` has no producer of inferred cells; `CertifiedCell.basis` is
  always `direct` (no substitution rule exists).
- The remaining excluded packages, a later wave: `scheduling`, `attempts`, `db`, `adaptive_difficulty`, `daily_plan`,
  `diagnosis`, and `algorithm_versions.py`.

### Where a rewrite may have lost nuance

- `learner/independence_audit.py`, module docstring: "What went wrong" (the old promotion rule, "until now") became a
  description of the stored beliefs the audit judges: beliefs promoted by counting authored `surface_family` strings.
  That is still a statement about history, kept because it is a fact about rows the audit reads.
- `substrate/canonical_projection.py`, `_adjudicated_score_fraction`: "Under ruling A (2026-07-27) ... post-ruling
  adjudications ... BEFORE the ruling" became "such adjudications" and "older adjudications that wrote no revision";
  the date that separated them is gone, so a reader no longer knows when.
- `goals/goal_contracts.py`, check 3: "(H2 fail-open fix)" became "(checking only those would fail open)".
- `placement`: "today's rule" became "the default rule" throughout (any miss returns the LO to learning), and `PF-c`
  became the valid-alternative gate's unverified criteria while the `pfc_*` names stay.
- `config/schema.py`: "off, the predecessor" became what the off path is; for the learned tail and the mvp-0.50 parts,
  where the off path is a whole earlier behaviour, it now says "as below mvp-0.49" / "as below mvp-0.50". The probe
  coin's "by the owner's decision of 2026-11-23 that the share derives from an existing arm's rate" became "the share
  derives from an existing arm's rate rather than a price of its own" (the reason is an inference).
- `learner/facet_state_reader.py`, `facet_belief_corrections_on`: "were a vault already at the successor as first
  landed, a new tag and switch would gate them here alone" became "giving them a tag and switch of their own would be
  a change here alone"; the claim that no vault held the uncorrected successor is kept as stated.
- `params/parameter_registry.py`: "Meas §3.A2-§3.A5" is now "the four instrument classes (discrimination profiles,
  error hunts, contrast pairs, laddered stems)", taken from the module inventory beneath it; "the first evening, step
  4" is "questions from the part of a section read".
- `learner/contract_reachability.py` and `ops/doctor.py`: "Step 0 measured" became "a measurement on
  `fixtures/linear_algebra` found"; the numbers stay.
- `A6` meant two things: the belief withdrawal (learner package) and the trace observations (canonical projection,
  facet evidence timeline). Each was renamed from its code, not from the id.

### Where wave H stopped

Done, one commit per package: `goals`, `placement`, `params`, `config`, `learner`, `substrate`, `ops`, then one vault
regeneration for the group. Test runs, all passing: `goals` alone (143 files), `placement` with `params` and `config`
(271 files), `learner` with `substrate` and `ops` (570 files), each set split into runs of at most 20 files; the three
lone tests after each group (`test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py` 9, `test_architecture.py`
18 passed). Still excluded, for a later wave: `scheduling`, `attempts`, `db`, `adaptive_difficulty`, `daily_plan`,
`diagnosis` and `algorithm_versions.py`. Wave H's tooling is in `~/.cache/learnloop-csweep/h/`: the per-package edit
files (`edits/`), `autocite.py`, `strict.py`, `importers.sh`, `ap.sh`, `runtests.sh` (20 files per run, 4 GB),
`alone.sh`, `schemacheck.sh` and the schema base for `e9feda852b`, and the test logs.

## Wave I

Scope: `algorithm_versions.py`, `scheduling`, `attempts` and `adaptive_difficulty` under `src/learnloop/`, at base
`22a59b911b`, one commit per package. `daily_plan` was in the wave's scope and is not done: it moves to the next wave
with `db` and `diagnosis`. Of the local branches newer than `origin/main`, two touch these packages
(`refactor/d6-part2-wip-orig`, a WIP commit marked not for landing, and `refactor/h3-followup-c`, three
`adaptive_difficulty` files); `lessons/ls6` has no diff here (its `attempts/attempts.py` text is on main and was
not re-churned where it already complied). The method and proofs are wave H's (tooling copied to
`~/.cache/learnloop-csweep/i/`), with these changes:

- edits are line-range replacements (`lr.py`: `@@ A-B` and the new lines, applied bottom-up, all or nothing),
  checked after every file by the comment-only proof, a `decision parameter`/`keep:` count per file, a check for
  hunks whose line counts changed and for duplicated added lines (`chk.sh`), and a residual scan (`resid.py`, the
  strict regex without the domain words);
- `autoprov.py` (new) removes, from comments and module/function docstrings only, a parenthetical segment made of
  nothing but provenance tokens (`(Codex verify F19)`, `(fix round 9, R2)`, `(round 8 follow-up)`,
  `(FR3-5)`, `; the AD23 redesign round 5`); a parenthetical with other content keeps it. For
  `adaptive_difficulty` it and `autocite.py` leave claim ids (`A8`, `A12`, ...) and gate ids (`G-AD1-9`) alone.
  Every such deletion is in the diff and was read;
- the schema base was dumped again at `22a59b911b` (2,186 schemas) and every commit's dump compared byte for byte.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| algorithm_versions.py | 1 | 110 | 86 | 0 | 24 | 0 |
| scheduling | 44 (42 edited) | 468 | 394 | 0 | 74 | 1 |
| attempts | 46 (35 edited) | 536 | 411 | 0 | 125 (15 of them in the three files that hold provider wire models) | 0 |
| adaptive_difficulty | 52 (52 edited) | 696 | 568 | 0 | 128 | 0 |

Blocks, not lines, counted at the base by the broad regex (`scan.RX`); "kept" means the block's exact text is still
in the file. "Deleted" counts whole blocks removed; none was: every flagged block had something worth keeping once
its provenance went.

### algorithm_versions.py

Each tag's comment keeps what the tag means: the behaviour it switches, what replay reads, its kill switch or the
absence of one, and the facts a reader needs about history it reads (records before a rule replay as written).
Dropped: spec sections, stage ids (`Slice 1 M2`, `DL1`, `R2a`, `RO4`, `TE3a`, ...), review findings, owner
decisions and their dates, "orchestrator decision", "ruling R4", and every renumbering story ("the branch built it
as mvp-0.15 (a placeholder) and it was relabelled mvp-0.18 when it merged after ..."), "New vaults started here
until mvp-0.X merged", "Expected mvp-0.53 at landing". "Its kill switch went once every vault was past the tag"
became "It has no kill switch"; "No kill switch (owner rule 2026-11-16)" became "No kill switch"; "the 2026-10-17
eligibility rule" became the playbook's eligibility rule, stated once where it first applies (mvp-0.27): a change
to which items are served as measurements, or which new attempts are primed, takes a tag even when replay is
unchanged. "One constant: renumbering the tag is this line" is kept (it says where the tag lives). The tags with
two meanings of "predecessor" keep the word only for the tag's own predecessor.

The route check (mvp-0.17) is described in the past tense now that its separate check is not served at any tag
("The separate check is not served at any tag: its protective core is in the grader's prompt (mvp-0.20)"); before,
the note narrated the owner decision that removed it. `tests/test_kill_switches.py` reads this file's
double-backticked config paths; no path was added, and the ones that stay are the switches each tag names.

### scheduling

Stage ids that named features became the features: `P4` the staged controller, `DL2` intent, `R1` the router's
logging and seeded exploration, `FG1` generated probes, `TE6` generated delayed checks, `TE8a` open lessons, mobile
`V3`/`V4` the host's `phone_probes`/`phone_reader` switches, `PR-6` the device filter. The spec's `U-0NN`
uncertainty ids and "invariant N" went; "the U-018 gate" is the depth-activation gate. "Step 1-7" in
`grade_resolution` stays elsewhere (it is that module's own numbered pipeline); in scheduling, "P4 step N" headers
went.

### attempts

`PF-c` is named for what it is, the valid-alternative gate (its unverified criteria are unassessed); `P1` is "marked
down only on a located error"; `S1` and "C4 history" are learner history; the `A3`/`A5`/`A6`/`A8` measurement
instruments are error hunts, discrimination profiles, trace observations and the clarification channel;
`RW2a`/`RW2b`/`H2a`/`H2b`/`H0` in `hint_fold` are the client-side workbench count, the workbench server assists, the
adaptive-hints fold, the workbench window and the hint service's attach. "Ruling A (2026-07-27)" in
`grade_resolution` is the adjudicated-direction rule. "Principle 8" in `clarification` is "machine effort first".

### adaptive_difficulty

The per-table labels in `protected_tables` and `column_classes` ("Curriculum C0b (migration 228): ...", "Teacher
TE3a: ...", "Router objective RO2 (rung H3 ...)", "Reader RW5d P5", "Main's RW5a (the compose round)") now name the
feature and keep the migration number: deliverable paths, section coverage, linked notes, lessons, open lessons,
generated delayed checks, the lesson episode log, the history card (rungs `H0`-`H3` are the card's own names and
stay), figures, figure prefetch, the figure source check, reading cues, reading-path labels, decision records. "Round
8, Option B" is the reading rule (a row of a reading the withheld material touches is withheld, whatever block it
names). "The AD23 redesign" as a provenance label went; pointers to `docs/reviews/adaptive-difficulty-ad23.md` (the
pre-registration, its §1.1/§1.3/§1.4) stay. "Main's read", "main e9ceaf8d44's map" in `reading`/`reading_cache`
are "the plain read" and "the per-map memo". Spec sections of the AD model (`§5.3`, `§5.6 step 3`, `§5.10`) went
from comments and docstrings; where a step number carried the update order it is "update step 3".

### Stale claims fixed

- `scheduling/staged_policy.py`, module docstring: "For all of P4 steps 1-2 the policy runs in shadow mode ...
  Making it live for P2 runs is the §14.2 cutover (a later step)". The policy has a `live` mode (with commitment
  ownership, `controller_ownership`); the docstring now says shadow is the default and what live mode does.

### What was kept, and why

- Claim ids (`A2`, `A4`, `A5`, `A6`, `A7`, `A8`, `A12`), pre-registration and gate ids (`G-AD1-6`, `G-AD1-9`,
  `G-AD3-13`, `G-C4`), amendment ids (`A17`, `A19`), the history card's rungs `H0`-`H3`, field question versions
  (`V1`, `V3`, `llm_v3`), prompt identities (`mvp-2.0`, `mvp-2.1`, `+own-route-v1`), and tags beside the version
  they start: names the code or the pre-registration uses.
- "Step N" in `attempts/grade_resolution.py`: the module's own nine-step pipeline, listed in its docstring.
- `# pragma: no cover - defensive, mirrors the A6 writer` and every other directive.
- "Codex grading"/"a Codex grader's per-error note" in `attempts.py` and `grading.py`: the grader route's name.
- "owner-run backfill", "the owner's `adopt` command", "says the owner read it": the vault's owner, a product word.
- Measurements with their data (`reading_cache`: 11 ms a call, 3,794 calls a week; `slate_record`: 4.4-8.5 KB a
  row), with the copy they were measured on no longer named by date.

### Program-read text left alone in wave I

- Provider wire models' class docstrings (schema text): `attempts/ai_contracts.py` (`ExercisedFacetObservation`
  "Meas §3.A6", `ClarificationRequest` "§3.A8", `DiscriminationProfileMatch` "§3.A5 ... causal §1 principle 4",
  `ReportedError`/`ErrorHuntReport` "A3", "§11"), `attempts/blind_grading.py` (`BlindRepairedTrace` "§4.2 'G' rows",
  `BlindGradingProposal` "§4.2 output ... §4.3"), `attempts/grading_support.py`
  (`ReferencePolicyBlindGradingProposal` "mvp-2.1 wire model: PF-c fields"), and in `adaptive_difficulty` the
  `WireModel`s of `history_forecast`, `feature_audit`, `outside` and `relatedness`.
- Data strings (no edit; stale ones marked):
  `scheduling/open_world_gate.py` cites `"spec_p4_controller_and_scale.md §14.1"` in its report (stale as a
  pointer: a spec section, not something the reader can act on);
  `attempts/coldness_receipt.py` receipt evidence text "the C4 diagnostic history" (stale: stage name);
  `adaptive_difficulty/dose_report.py` report line "RO4's lesson interface: AD's prior gamma x the lesson-check ..."
  and `adaptive_difficulty/scoring.py` note "comes from RO5's ..." (stale: stage ids in learner-visible report
  text); log messages "AD1 in-process forecaster %s skipped for %s" (`forecasters.py`) and "AD1 serve receipts for
  presentation %s not recorded" (`serve.py`) (stage id in a log line).
- `decision parameter` breadcrumbs (`scheduling` 11, `attempts` 27) and `keep:` markers: counts unchanged per file.
- No CLI command docstring lives in these packages; the CLI help snapshot test passed.

### Follow-ups

- `daily_plan` (55 files, about 800 flagged blocks by the strict regex) is the next package; then `db` and
  `diagnosis`.
- One data-string change for the strings above (report and log text; no persistence), and the wire-model
  docstrings (they move provider schemas and identity pins, under the algorithm-change playbook).

### Where a rewrite may have lost nuance

- `algorithm_versions.py`: the renumbering history (which tag each feature was built as) is gone from the file; the
  commit history and `docs/reviews/algorithm-*.md` keep it. mvp-0.11's in-place amendment keeps that it was made
  before any vault ran the tag, without the date.
- `attempts/grading_support.py`: "Owner decision 2026-10-12: an unverified criterion is UNASSESSED" is now a plain
  statement of the rule; the per-record interpretation stamp still tells old records from new.
- `adaptive_difficulty/selection.py`: the calibrate threshold's "lowered by the owner on 2026-10-19 after the
  gates" is "lowered after the gates, amendment A17".
- `scheduling/device_eligibility.py`: "until voice teach-back (M3)" became "so a teach-back stays the desktop's".

### Where wave I stopped

Done, one commit per package: `algorithm_versions.py`, `scheduling`, `attempts`, `adaptive_difficulty`, then one
vault regeneration for the group (the four vault validators pass). Not done: `daily_plan`. Test runs (at most 20
files a run, `-n 2`, one at a time in a 4 GB scope): `algorithm_versions`, `scheduling` and `attempts` together (the
core set, the broad and scanner sets, every test importing a changed module or naming its path, the packages'
source-text readers and the version tests: 569 files, 19,908 passed); `adaptive_difficulty` (192 files, 13,151
passed, 5 failed). The five failures are `tests/test_ad23_sim.py::test_hyperparameters_learned_on_synthetic_vaults`
parametrizations, an `arc_close` pre-registered simulation the landing gate does not run (it entered through the
source-reader set); the same parametrization fails with the same numbers against the base commit's source
(`half_mass_80pct`, mean mass 0.6053, 0.64 of seeds), so it is not this wave's. The three lone tests passed after
each group (`test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py` 9, `test_architecture.py` 18). A first
attempt at the group run broke when a file was edited while it ran; the whole group was run again on committed
code, with no edit during any run. Wave I's tooling is in `~/.cache/learnloop-csweep/i/` (`lr.py`, `autoprov.py`,
`autocite_ad.py`, `resid.py`/`resid_ad.py`, `ctx.py`, `chk.sh`, `pf.sh`, the edit specs in `edits/`, the logs).

## Wave J

Scope: `daily_plan` and `db` (Python only) under `src/learnloop/`, at base `b6663a910f`, one commit per package.
`migrations/*.sql` and every SQL text inside Python strings were not touched (tokenize COMMENT tokens and AST
docstrings only, so an SQL comment inside an executed string is never matched). `diagnosis` is its own wave. The
method and proofs are wave I's (tooling copied to `~/.cache/learnloop-csweep/j/`), with these changes:

- `autoprov.py` keeps `ADR-NNN` references (wave I's token rule took `ADR-017` for a stage id) and was reviewed
  removal by removal. Two kinds of its removals were wrong and were repaired by hand: `(FTS5 BM25)` in
  `db/stores/source_block_fts.py` (a real index kind, not an id) was put back, and a parenthetical that ended a line
  or started one left a stray `.`, `,` or `:` at the start of the next line, sometimes with the indentation's last
  space gone (`lanes.py`, `records.py`, `adherence/rings.py`, and in `db`
  `stores/source_service.py`, `stores/learner_gaps.py`, `stores/held_out_signals.py`, `repositories.py`,
  `stores/activity.py`, `stores/content.py`, `stores/remediation.py`): every line that came out starting with
  punctuation was found by a scan (or by `indent.py`) and rewritten;
- `rep.py` (exact old/new block replacement) and `sub.py` (a substring replacement that must hit exactly one comment
  or docstring line) joined `lr.py`. A first `lr.py` pass on `learner_action.py` used line numbers from before an
  earlier call in the same file and replaced a `def` line; the comment-only proof refused the file (a syntax error)
  and it was repaired from the base text before anything else ran. After that, every second call in a file used
  freshly printed numbers or `rep.py`;
- `indent.py` (new) compares the indentation of each rewritten comment line with the line it replaced; it found
  comment lines indented one level off in `daily_plan/engine.py` and `db/repositories.py` (fixed), and the
  punctuation remnants above; `wrapc.py` rewrapped full-line comments a rewrite had pushed past 120 characters;
- `extra.py` (new) adds phrases the strict regex missed and that this wave's packages use: "the follow-up batch",
  "Router speed stage 2", "landing ruling", `main e9ceaf8d44`, "item N", "row N", "Mobile v2", "UX Phase",
  "Refactor B3", "evidence packets", "as before", "the predecessor's";
- while the `daily_plan` tests ran, `db` was swept in a copy outside the checkout
  (`~/.cache/learnloop-csweep/j/dbwork/db`) and copied back once the run had finished, so no file under test was
  edited during a run;
- the schema base was dumped again at `b6663a910f` (2,186 schemas) and every commit's dump compared byte for byte.

| Package | Files scanned | Flagged blocks | Rewritten | Deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| daily_plan | 55 (52 edited) | 946 | 766 | 0 | 180 | 3 |
| db | 113 (89 edited) | 792 | 661 | 0 | 131 | 2 |

Blocks counted at the base by the broad regex (`scan.RX`), as in wave I; "kept" means the block's exact text is
still in the file (most kept blocks are false positives of the broad regex: "spec" as a figure spec, an owner of a
lease, FSRS reviews, "today's").

### daily_plan

The stage ids were the features' names, so each became the feature: `DL1` the lane plan (its pair `legacy_lanes_v1`
and `lane_quota_v1`, its book order, its recency rule), `DL2` the intent (its gate, its "Check once", its
`reading_allowed`), `U4` the furthest-read order, `RW7b` the reading path (the per-book path), `C1` the deliverable
path (`C0b`/`C0a`/`C2` the deliverable curriculum), `R1` the router's decision log, `R2a` the staged frame and the
router's card, `R2b`/`R2c` the mixture, its models and the restraint gate, `P4` the staged controller (its ladder and
constraint engine), `RO0` the decision state and receipts ("rows 9 and 13" the state and the VOI verdict, "row 7"
the stop-override receipt, "row 10" the check-delay receipt), `RO1` availability time, `RO2` the history card's
rungs, `RO4` the router objective, `RO5` the randomized checks and the stop coin, `RO6` the learned tail, `TE1b` the
lesson suggestions, `TE3a` the lesson curve, `TE3b` lesson offers, `TE6` generated delayed checks, `TE8a` open
lessons, `IH2` the follow-up contest (lessons and follow-ups in one decision), `IH3` "Something else would help",
`IH4` the preference models, `IH6` the open-workbench hold, `FG1` generated follow-up probes, `FG1c` possible-cause
lists, `SG1`/`SG2` the miss-cause sensor and slopes, "the follow-up batch" the mvp-0.50 switches (`merged_sessions`,
`carried_in_prefetch`, `pooled_connections`, ...), "data capture A1/A2" the prefilter and the decision measurements,
mobile `V3`/`V4`/`J5`/`J6` the phone host and its reader. "The predecessor's" became what it names (the order
without the path, the boundary without offers, the card without the section); where it carried a byte-for-byte
invariant the invariant stays ("a card with none keeps the version and bytes it has without the section").
`objective_seeds.numeric_seed`'s "the draws are main's (with both off, main's exactly)" now says the draws are the
same whatever the seed-neutral switches are, and the same as for a snapshot without them.

### db

`table_roles.py`'s per-table comments ("Adaptive difficulty AD2+AD3 (migration 214; spec §5.6, §11.2)", "Router
objective RO4 (migration 246; spec_router_objective_v1 §8.8)", "Reader RW5d P5 (migration 237; ...)", "WB3
(migration 277)") now name the feature and keep the migration number (adaptive difficulty, router objective traces,
figure prefetch, daily adherence). The registry entries and role names are untouched. The `P0`/`P1`/`P2`/`P3` and
"step N" section headers in `stores/activity.py`, `stores/goals.py`, `stores/task_blueprints.py` and
`repositories.py` became the subject and the migration ("Capability aliases, task features, activity patterns
(migration 073)"). The method-explicit history in `stores/source_service.py` keeps what persisted data needs (a
method revision's hash once left the method out, the *legacy identity*, and checks and contracts written before the
identity was recorded are read under compatibility rules) and drops the branch narration. `writer_fence.py` keeps
"predecessor" and "successor": they are its activation's from-tag and to-tag, and `advance` takes a `predecessor`
argument.

### Stale claims fixed

- `daily_plan/types.py`, `IntentView`: "DL1 has no intent control (DL2 builds it), so every LO is uncommitted:
  today's behaviour". Intent control exists; the docstring says that with no intent control every LO is uncommitted.
- `daily_plan/learner_action.py`, module docstring: "Its use in a model is IH4's, not this stage's." The choice and
  acceptance models read the preference through what `offered_json` freezes (`_frozen_inputs`); the docstring says so.
- `daily_plan/router_chooser.py`: "Data capture A5 (mvp-0.44): no model is set up ..." on a branch that no tag gates;
  the tag is gone from the comment. `objective_chooser.py`'s "The older `llm` chooser and its limited card are no
  longer served" was narration and was deleted.
- `db/table_roles.py`, `ad_reading_opportunities`: "Nothing reads them until the AD2+AD3 firewall carve-out". AD's
  reading, replay and history card read them through the salience firewall's carve-out; the comment says so.
- `db/stores/source_service.py`: "Only vaults that ran this unmerged branch have either: main has no required
  method", "every check on main", "every item on main". Required methods are on main; the docstrings now say which
  vaults hold legacy-identity checks and contracts (those frozen before the identity was recorded).

### What was kept, and why

- `ADR-017` (the decision-record ADR) in `daily_plan/boundary_records.py`, `plan_records.py` and `db/table_roles.py`.
- Gate ids a test or the pre-registration names: `G-C4` (`tests/test_curriculum_c1_plan_follows_path.py`), `G-H10`,
  `G-H17`; AD's claim ids `A8` (protection) and `A2` in `daily_plan/ad_slot.py`, `estimates.py` and
  `db/stores/ad_serving.py`, as wave I kept them.
- The module's own numbered steps and phases: the AD slot's phases 1-4 and checks 0-4 (`ad_slot.py`,
  `slot_facts.py`), the split's step 4 (`split.py`), the golden path's steps 1-5 (`repositories.py`).
- Version labels and tags the code keys on: `daily_plan_v1`, `lane_quota_v1`, `staged_frame_v1`,
  `reading_path_plan_v1`/`v2`, `router_llm_choice_v3`, card `v2`/`v3`, the history card's `H0`-`H3`, `mvp-0.21`,
  `mvp-0.44`, `mvp-0.50`, `mvp-0.55`, `mvp-0.56`, `mvp-0.80` beside the behaviour they start; migration numbers that
  state schema facts.
- "Slip or gap" (the miss-cause feature's name), "Codex grading"/"Codex on the ChatGPT plan" (route names), the
  owner of a lease, a reservation or a receipt (`owner_kind`), "landed" for a landed commission.
- `writer_fence.py`'s pointer to `docs/reviews/refactor-writer-fence.md`, its design note.
- `# decision parameter` breadcrumbs and `keep:` markers: counts unchanged in every file.

### Program-read text left alone in wave J

- No pydantic model, wire model or Typer command docstring changed: the schema dump is byte-identical after each
  package, and the CLI help snapshot test passed.
- Data strings (no edit; stale ones marked):
  - `daily_plan/learner_probe.py` `OWNER_DECISIONS` status `"decided by the owner 2026-11-20 (option f)"` (stale: a
    date and an option id in a stored status);
  - log messages with stage ids: `engine.py` `"IH2: the lesson offer of a follow-up's decision was not built"`,
    `"router objective RO5: the day's checks were not drawn"`, `"router objective RO5: the day's check was not
    placed"`, `"teacher TE3b: the boundary's lesson offer was not built"`; `objective_chooser.py` `"router objective
    RO5: the session's minutes were not read for the stop coin"`; `objective_inputs.py` `"router objective RO5: the
    combiner's checks were not read"`, `"router objective RO5: the check's sensors for %s were not read"` (stale:
    stage ids in log lines);
  - trace and receipt text with stage ids: `lesson_offer.py` `"TE1b's acceptance model's posterior predictive,
    moment-matched to a Beta"`, `objective_chooser.py` `"no randomized checks exist before RO5, so no score forms and
    w stays at its prior"` and `"RO0's receipts are off: ..."`, `objective_inputs.py` `"adaptive_difficulty subject
    view (fitted posterior moments; RO5 §9 item 7)"`, `"RO4's placeholder plus the curve's learned shift from its
    prior"`, `"... (no return model before RO5: ...)"`, `"; with LOs holding a pending lesson delayed check (teacher
    TE3b)"`, and the stop-coin estimand note `"... (realized treatment: Codex review F3; the observational form is
    rejected, T9)"` (all stale: stage ids, a spec section and a review finding in stored or displayed text);
  - `db/stores/router.py` mechanism descriptions: `"randomization_layer epsilon tie-break (P4 §9.3, persisted before
    selection)"`, `"router objective RO4's learned mix of the LLM policy and the numeric policy ..."`, `"teacher
    TE1b's day draw over instruct(lesson) candidates: ..."` (stale: stage ids and a spec section).

### Follow-ups

- One data-string change for the strings above (log, trace and receipt text). The stored ones (the mechanism
  descriptions, `OWNER_DECISIONS`' status, the trace source labels) need the algorithm-change playbook's check that
  nothing compares or hashes them before they change.
- `diagnosis` (2,152 broad-regex blocks at wave E's count) is the next wave.

### Where a rewrite may have lost nuance

- `daily_plan/learner_probe.py`: "at the owner's decisions of 2026-11-20 (option f: decision 1 ..., decision 2 ...,
  decision 3 ...)" is now the three settings themselves, named by `OWNER_DECISIONS`; which option of the design they
  were is in the commit history.
- `daily_plan/objective_job.py` `pooled` and the `held_ad_link` docstring in `objective_chooser.py`: "off, main
  e9ceaf8d44's job, at its time per build" and "the batch's landing code (... at the landing's time per draw)" are
  now "the job at its unpooled time per build" and "the link computed at each draw"; the commit they were measured
  against is gone from the files.
- `db/stores/source_service.py`: the legacy-matching comment kept the reason (an amount and a second-resolution time
  could match another request's receipt) and dropped the verify run's id.

### Where wave J stopped

Done, one commit per package (`dc8a17e1c9` daily_plan, `b3396d9aa8` db), then one vault regeneration for the
group (`f0253f6d83`; the four vault validators pass). Test runs, each at most 20 files, `-n 2`, `-m "not arc_close"`
(and `tests/test_ad23_sim.py` left out), one at a time in a 4 GB scope, on committed code with no edit during any
run:

- `daily_plan`: the core set, the broad and scanner sets, every test importing a changed module or naming its path,
  and the package's source-text readers: 315 files, 14,972 passed, 14 skipped, 3 xfailed, no failure;
- `db`: `db` sits under nearly every test (1,242 files import `Repository` or `connect`), so the run took the
  same core, broad and scanner sets, the importers of every changed module other than `repositories`,
  `connection`, `migrate`, `copies`, `records`, `scopes` and `table_roles`, the tests importing those directly, the
  tests named for the database, stores, migrations, table roles, the writer fence, connections, copies, SQLite,
  durability and WAL, and the package's source-text readers: 452 files, 16,833 passed, 59 skipped, 6 xfailed, no
  failure. A change proved comment-only by the AST, token-stream and code-line checks cannot change behaviour, so
  the run looks for readers of the text; the orchestrator's landing gate runs the rest;
- the three lone tests after each package: `test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py` 9,
  `test_architecture.py` 18, all passed; `ruff check` on the changed files and `lint-imports --no-cache` (56
  contracts kept) passed; the schema dump was byte-identical after each package.

Not done in this wave: `diagnosis`. The tooling (`lr.py`, `rep.py`, `sub.py`, `autoprov.py`, `tr_fix.py` for
`table_roles`, `resid.py`, `extra.py`, `indent.py`, `wrapc.py`, `datastr.py`, `pf.sh`, `runtests.sh`, the logs and
the test lists) is in `~/.cache/learnloop-csweep/j/`.

## Wave K

Scope: `src/learnloop/diagnosis/` (127 files, about 76,000 lines), at base `8c86db7475`, one commit per group of
related modules. The method and proofs are wave J's (tooling copied to `~/.cache/learnloop-csweep/k/`), with these
changes:

- `autoprov.py` also strips the diagnosis package's augmentation and claim ids (`A1`, `A2`, `A5`, ...) from
  provenance-only parentheticals; wave I's exception for `A\d` was for adaptive difficulty's claim ids, which this
  package does not use. Every removal was read in the diff; the ones that left punctuation at a line start (`#.`,
  `#;`, a docstring line starting with `,`, `.` or `:`) were found by the group check and rewritten;
- `grp.sh` (new) runs, per group, the comment-only proof with the breadcrumb and `keep:` counts, the residual scan,
  the extra-phrase scan, the indentation check, the duplicate and long-line check and a punctuation-remnant check
  (`grep -P`, so `:class:`/`:func:` roles at a line start do not count);
- `lost.py` (new) lists, per diff hunk, the content words removed and not re-added (provenance words ignored), and
  `dupadj.py` (new) lists adjacent identical lines in the working file. Together they catch the slip wave J warned
  about from the other side: a line range that ended one line short or long. Seven such slips happened in this
  wave (a docstring line lost in `recurrence/benchmarks.py`; a line duplicated or left half-replaced in
  `calibration_sessions.py`, `diagnosis_adjudication.py` (twice), `split/provenance.py`, `probe_hard_stops.py` and
  `remediation.py`); each was found by these checks or by reading the edited block and repaired before its group
  was committed. The indentation check caught one comment line indented a level off (`probe_targeting.py`);
- `final.py` and `more.py` (new) are tight scans for this package's own provenance vocabulary: `Slice N`, `Meas`,
  `Aug`, `P0`-`P4`, `T1`, `M1`-`M3`, `S1.4a`, `S3`-`S6`, `G10`-`G15`, `C2`-`C5`, `B1`-`B5`, `RW`/`TE`/`FG`/`IH`/`RO`
  ids, `PF-c`, `ER-2`, `G3-1`, "standing constraint N", "principle N", "Checkpoint N", "landing step 0", "Fable's
  take", "break N";
- while a group's tests ran, the next groups were swept in a copy of the package outside the checkout
  (`~/.cache/learnloop-csweep/k/work/`, with `GIT_DIR`/`GIT_WORK_TREE` pointed at it for the proof and the diffs,
  and `GIT_OPTIONAL_LOCKS=0`), and copied back only after the run had finished;
- the schema base was dumped again at `8c86db7475` (2,186 schemas) and every commit's dump compared byte for byte.

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| causal (`causal_*`) | 11 | 11 | 169 | 144 | 25 | 2 |
| remediation and follow-ups (`followups`, `remediation`, `guided_redo`, `repair_splice`, `contrast_pairs`, `robust_composition`, `quick_check`, `learner_probe_proposal`) | 8 | 6 | 132 | 103 | 29 | 0 |
| probes and misconceptions (`probe_*`, `probes`, `misconceptions`, `discrimination_profiles`, `diagnostic_*`) | 28 | 28 | 423 | 353 | 70 | 0 |
| `offline_review` | 11 | 10 | 49 | 30 | 19 | 0 |
| `recurrence` | 10 | 10 | 66 | 51 | 15 | 2 |
| `split` | 21 | 20 | 190 | 163 | 27 | 0 |
| `text_gaps` | 14 | 14 | 172 | 150 | 22 | 2 |
| the rest (`scoreboard`, `voi_*`, `error_hunt`, `diagnosis_adjudication`, `claims`, `chain_records`, `grading_hardcases`, ...) | 24 | 19 | 186 | 150 | 36 | 3 |

Blocks counted at the base by the broad regex (`scan.RX`), as in waves I and J; "kept" means the block's exact
text is still in the file (mostly false positives: "orchestrator" as `causal_orchestrator`, the vault's owner,
"review" as a review ladder, `today's`, `mvp-` tags beside their behaviour).

### What the ids named

The causal modules' phases are gone: "P2 causal repair decisions" is causal repair decisions, a "P1 cause set" is a
hypothesis-backed cause set, a "pre-P1"/"P0-era" row a legacy one, "P4 trains on these receipts" a reader that
trains on them. The augmentation items became what they do: `A1` the structural (deterministic-first) repair
ordering, `A2` the repair-equivalence grouping key, `A4` the adjudication store, `A5` missing-vocabulary notes,
`C2` the verifier observations, `C3` k independent diagnosis samples (its field `c3_sample_count` keeps its name),
`B1`/`B2`/`B3` in `diagnostic_augmentation` the planted evaluation, the realism check and cross-model separation.
The gap ids `G10`/`G12`/`G14`/`G15` became the factor rules they introduced (ordinary failed attempts with a
nontrivial error open a factor; the durable-misconception receipt; the factor-less mapping gate; both factor
families exit the deferral). "Standing constraint 4" is "deterministic quantities outrank model-reported ones",
"standing constraint 2" "every enum keeps its abstention arm", "principle 8" "machine effort first". `FG1` is
generate-and-serve or the follow-up workflow, `FG1c` the learner's marks on possible causes, `RO1` availability
time, `RO5` the randomized open pick, `TE0` the confidence event, `TE2` lessons, `RW1b` missed active-reading
answers, `RW2b` workbench text, `RW5a`/`RW5d` figure predictions and show-me figures, `H2b` adaptive hints,
`Curriculum C5`/`C2b` linked notes and their link model, `PF-c` the valid-alternative gate, `T1` the recurrence
step and its shared matcher (`learnloop.matching`), `M1` the offline review, `M2` the live split and its async
worker, `S1.4a`/`S1.4b` the registry shortlist and the hybrid attempt index, `S4` the citation-validity rule, `S6`
the exact fallback, "Phase 5a" the `learnloop embeddings compare` harness, `DL1`'s pseudo-observations the lane
plan's. Spec sections of the probe redesign, the causal-attribution spec, the measurement-efficiency spec and the
misconception spec went from comments and docstrings; where a section name carried meaning it became the rule
("§5.4 exposure rule" the exposure rule, "§10.3 arms" the promotion arms, "§6.2 arm B" arm B, "§9.5 coverage"
coverage). "Below the tag ... as before" narration became the invariant it carried: with a switch off or below a
tag, a context, payload or SQL is "byte for byte" what it is without the feature.

### Stale claims fixed

- `causal_probe_commissioning.py`, module docstring: "**none of them had a production caller** ... One producer
  lights the whole chain", and "only an ACTIVE candidate is servable (`causal_orchestrator` line ~1276)": the
  docstring now says the module is the production caller and what a factor nothing commissioned lacks; the line
  number (which no longer pointed at the read) is gone.
- `recurrence/benchmarks.py`, module docstring and a section header: "Phase 5a's harness is not on this branch's
  base. Until it merges, `run_bench` is a small local runner ... At merge, the composition root ... calls
  `register_suites`". The harness is in the tree and `cli/embeddings.py` registers the suites; the docstring says
  so, and that `run_bench` (`learnloop recurrence bench`) is a local runner with the same contract.
- `text_gaps/capture.py`, module docstring: "The successor is not admitted by the upgrade chain yet." The capture
  tag (`mvp-0.82`) is in the successor chain with its activation; the docstring says the adapter is active from
  the capture tag (`input_capture.enabled`) and the gap reader keeps its uncaptured path below it.
- `text_gaps/contract.py`, the source-kind comment: "`workbench_text` is admitted by the schema (migration 208) for
  RW2b, which builds its adapter; until then a queued one is skipped as having nothing to read". The adapter
  (`sources.workbench_text`) exists and the same comment's next paragraph said so; the comment now names each
  kind's adapter.
- `scoreboard.py`: "Until 4.2 lands the metric reports `no_producer`" (the cold-probe producer,
  `goals.certification_cold_probe`, exists), "planted side is Stage 7" and the `no_producer` remedy "land the
  producer (Stage 7's planted side, item 4.2's cold probe)" (the planted side is `planted_ground_truth`, the licensed
  planted evaluation), and "EXPECT A ZERO NUMERATOR TODAY ... current vaults have no rows at all" (now stated as the
  rule: an empty denominator is `no_data`, not a zero rate).
- `diagnosis/claims.py` (`ClaimLegacy`): "labelled as such until EP4 replaces them" claimed a replacement nothing
  schedules; the docstring says only what the counts are. The module docstring's "the new fields are not rendered
  until EP3/EP4" is now "no rendering shows the case-file fields" (checked: nothing outside `claims.py` reads them).

### What was kept, and why

- Wire models' class docstrings (provider schema text): `split/contract.py` `RegistryMatch` ("§5.3, §7.3"),
  `DiagnosisRepairSuggestion` ("§4.2"), `PatternClaim` ("shadow in S1 (§8)"). The schema dump is byte-identical
  after every group.
- `# decision parameter` breadcrumbs, whole: `robust_composition.py` `LAMBDA_TIME` ("U-023") and the
  `diagnostic_pack.py` cap-band block ("the §5.2 visible-administration cap band ... P0 decision-parameter registry
  (design §E)"); counts unchanged in every file. Directives untouched, including `# pragma: no cover - only if 4.2
  is reverted` in `scoreboard.py`.
- Names the code or its output keys on: the B5 board (`B5_ORDER`), the recurrence benchmarks `B1`/`B3` (suites
  `"b1"`/`"b3"`), the offline review's metrics `E1`-`E7` (report headings), `learnloop diagnose m2-report` and
  `pfc-report` (CLI commands; "PF-c" stays in `split/pfc_report.py`), `c3_sample_count`, arms (a)-(e), (b'), (b0),
  arm B/C (`arm_b_noiseless_partition`, `arm_c_structural`), Tier 1/tier 2 (`text_gaps/tier1.py`), version labels
  (`v1`/`v2`/`v3` of the repair policy, bundles and commissioning, scoreboard v2, harness v4), tags beside their
  behaviour (`mvp-0.8`, `mvp-0.12`, `mvp-0.21`, `mvp-0.27`, `mvp-0.34`, `mvp-0.38`, `mvp-0.44`, `mvp-0.46`,
  `mvp-0.61`, `mvp-0.64`, `mvp-0.77`, `mvp-0.79`), migration numbers, prompt suffixes (`+workbench-v1`,
  `+figures-v1`, `+prior-analysis-v1`), and "Reader workbench v2" (the import contracts' own name for the feature).
- `ADR-017` in `chain_records.py`; `docs/reviews/evsi-multisim.md` in `voi_stopping.py` (the study the three
  switches and their restore values come from, without its section and rank numbers).
- The vault's owner (spot-check screens, owner verdicts, `owner` as a judge, "owner only" reports), Codex as a
  route name, "successor" as an algorithm successor, "re-review" as reviewing a text again (`text_gaps/tier1.py`),
  measured numbers with their fixture (`fixtures/linear_algebra`: 43 attempts, ~1.5-3 s per cutoff;
  `tau_followup_nats` re-tuned 6x after the EKF migration).

### Program-read text left alone in wave K

- No pydantic model or Typer command docstring changed: the schema dump is byte-identical after each group, and
  the CLI help snapshot test passed. `diagnosis` holds no `__doc__` or `getsource` reader; the identity pins
  (`tests/identity_pins_helpers.py`'s diagnosis rows) hash values, not source text, and passed after each group.
- Data strings (no edit; stale ones marked):
  - model prompts in `ai_contracts.py`: the dialogue microprobe prompt "(spec §8.1)" and the planted-learner
    role-play prompt "(spec §9.6)" (stale: spec sections inside prompt text; changing them changes prompts and
    prompt versions);
  - error and reason strings: `causal_orchestrator.py` "pre-P1 cause set has no repair-class mapping ...",
    `causal_probe_coherence.py` "factor has no concrete P1 causal hypotheses", `probe_targeting.py` "legacy pre-P1
    cause set spans distinct facets", "legacy pre-P1 cause set has no facet-level divergence", "P1 hypotheses
    without a resolvable repair class: ", `diagnostic_pack.py` "(§5.1)" in three refusal messages,
    `probe_families.py` " (§9.3)" in a validation error, `grading_hardcases.py` "P2 requires cells 3-4 from real
    traces ... not P2" and "(C2/C3 need --ablations)" (stale: phase and spec ids in learner- or author-visible
    text);
  - report text: `offline_review/report.py` heading "# Slice 1 M1 offline review report", `split/reports.py`
    "# Slice 1 M2 report (E5, E7, learner signals)", "## Learner signals (§12.3)", "none in Slice 1 (O10); ...",
    "T1 reads these as evaluation data", `recurrence/report.py` "# Slice 2 T1: M3 signals", `recurrence/benchmarks.py`
    "sets T1's blocking cutoff", `split/jobs.py` "Slice 2 T1 inside each diagnose job ...", `scoreboard.py` notes
    "requires the §5.8.1 prefix replay ...", "(Meas §5.7)", "Aug §3 B5: ...", "plan item 4.2 owns this producer
    (delayed cold probe, Meas §5.7); not present in this build ...", "composed from item 4.2's producer", "the
    planted side has no Stage-7 B1 producer run", "migration 130's writer became reachable only at Stage 2.1",
    `diagnostic_augmentation.py` license reasons "B2 has not licensed this generator family", "B2/B3 passed, but
    ...", `voi_stopping.py` "docs/reviews/evsi-multisim.md §6.1" (stale: stage, slice, spec and plan ids in report
    and receipt text);
  - stored text: `offline_review/spot_check.py` adjudication rationale "Slice 1 M1 spot-check (arm a: stored joint
    diagnosis)" (stale, and stored in `diagnosis_adjudications`);
  - identifiers, not stale as such but named for their slice: `slice1-m1-review-v1`, `slice1-m1-report-v1`,
    `slice1-m2-report-v1`, `slice2-t1-m3-report-v1`, `m1-link-import-v1`, `b1-misconception-hypothesis-v1`.

### Follow-ups

- One data-string change for the strings above. The prompts (`ai_contracts.py`) change prompt text, so they go
  under the algorithm-change playbook with their prompt versions; the stored rationale and the version ids need the
  playbook's check that nothing compares or hashes them; the report and error text can change freely.
- `diagnosis/split/contract.py`'s three wire-model docstrings: a provider-schema change, under the playbook.

### Where a rewrite may have lost nuance

- `causal_attribution.py`: the v1/v2 repair-policy comment keeps what v1 did ("ranked on the self-reports while
  calling itself structural") as the version label's meaning; which spec item demoted the self-reports is in the
  commit history.
- `voi_stopping.py`: the study's ranks 1-3 are now the three switches by name; "rank 4 ... wired at the merge onto
  main" is now "sits behind `evsi.measured_loss_enabled` (off)".
- `misconceptions.py` and `probe_completion.py`: the quoted augmentation rule ("six errors on six near-clones of one
  item are one observation") is kept as the rule, without its source.
- `text_gaps/judges.py`: "ledger SC-25 records the blank concept ... as its own defect" is now "the blank concept
  that can leave is a known defect of its own"; the ledger entry is in `docs/reviews/refactor-bug-ledger.md`.

### Where wave K stopped

Done: the whole package, every file of `src/learnloop/diagnosis/`; nothing remains. Commits: `2f3af13626` causal,
`f8a30cd46e` remediation and follow-ups, `74db48e217` probes and misconceptions, `25f34d44c8` (a spec section left
in `remediation.py` and checkpoint ids left in `probe_audit.py` and `probe_episodes.py` after those two commits),
`23a62a7ff8` offline_review, `cb8e2c7999` recurrence, `1b9756251f` split, `c043905e6c` text_gaps, `dcbc0438bc` the
rest, then one vault regeneration for the wave (`c1a387f15d`; the four vault validators pass).

Test runs, each at most 20 files, `-n 2`, `-m "not arc_close"` (and `tests/test_ad23_sim.py` left out), one at a time
in a 4 GB scope, on committed code with no edit during any run (later groups were swept in a copy outside the
checkout meanwhile):

- causal: the core, broad and scanner sets, every test importing a changed module or naming its path, and the
  package's source-text readers: 164 files, 12,973 passed, 8 skipped, 2 xfailed. (A first launch passed the list
  by a relative path the runner did not resolve, so only the core, broad and scanner sets ran; the run was
  repeated with the full list.)
- remediation and follow-ups with probes and misconceptions, together: 245 files, 13,741 passed, 24 skipped,
  3 xfailed;
- offline_review, recurrence, split, text_gaps, the rest and the follow-up commit, together: 396 files, 16,945
  passed, 26 skipped, 3 xfailed;
- no failure in any run. The three lone tests after each run: `test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py`
  9, `test_architecture.py` 18, all passed; `ruff check` on the changed files and `lint-imports --no-cache` (56
  contracts kept) passed; the schema dump (2,186 schemas) was byte-identical before each commit.

The tooling (`autoprov.py`, `lr.py`, `rep.py`, `sub.py`, `grp.sh`, `lost.py`, `dupadj.py`, `final.py`, `more.py`,
`runtests.sh`, `runseq.sh`, the block listings, the test lists and the logs) is in `~/.cache/learnloop-csweep/k/`.

## Wave L

Scope: the last two packages under `src/learnloop/`, `teacher` (34 files, about 15,000 lines) and `vault` (16 files,
about 5,000 lines), at base `c2af235499`, one commit per group of related modules; then a check of every package and
top-level module against the per-wave tables, and the one leftover file that check found. The method and proofs are
wave K's (tooling copied to `~/.cache/learnloop-csweep/l/`, base moved to `c2af235499`), with these changes:

- every edit went through `rep.py` (exact old text, which must occur once, and its replacement), anchored on text,
  never on line ranges; the one line that occurs twice in `service.py` (the same comment above two broad handlers) was
  replaced by a two-occurrence replacement checked by its count;
- `flow.py` (new) re-wraps a rewritten docstring or comment line longer than 120 characters by carrying the overflow
  onto the next line of the same paragraph, cascading, so a rewrite leaves no long line;
- `sentchk.py` (new) lists diff hunks whose rewrite has fewer sentence ends than the original. It exists because of
  this wave's one slip: removing "(review F1)." at the start of a docstring line in `vault/loader.py` took the
  sentence's period with it ("... read one cause of a failure as two Duplicates authored ..."); reading the edited
  block caught it before the group was checked, and every hunk the scan then listed was read (each a sentence removed
  or merged on purpose). `lost.py`, `dupadj.py`, `indent.py` and the punctuation scan found nothing in this wave;
- while a group's tests ran, later groups were swept in a copy outside the checkout
  (`~/.cache/learnloop-csweep/l/work/`, proofs with `GIT_DIR`/`GIT_WORK_TREE` pointed at it) and copied back only
  after the run had finished;
- the schema base was dumped again at `c2af235499` (2,186 schemas) and every commit's dump compared byte for byte.

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| teacher/lesson steps (`step_lock`, `intake`, `paid_work`, `inventory`, `boundary_debts`, `delayed_drain`, `cold_report`) | 7 | 4 | 38 | 29 | 9 | 0 |
| teacher/delayed checks and probes (`delayed`, `delayed_draw`, `delayed_generated`, `from_check`, `checks`, `diagnosed_sources`, `probes`) | 7 | 7 | 65 | 54 | 11 | 2 |
| teacher/brief and prompt (`brief`, `contracts`, `doctrines`, `te2`, `episodes`, `visuals`, `topics`, `displays`, `carried`, `notes`, `exposure`, `summaries`, `compaction`, `guards`, `actions`, `open_lessons`, `report`, `legacy_turns`, `__init__`) | 19 | 18 | 118 | 86 | 32 | 0 |
| teacher/service | 1 | 1 | 223 | 195 | 28 | 0 |
| vault | 16 | 12 | 98 | 74 | 24 | 1 |
| leftover: `tutor/question_queue.py` | 1 | 1 | 6 | 2 | 4 | 0 |

Blocks counted at the base by the broad regex plus the narration phrases (`blocks.py`'s rule), as in waves I to K;
"kept" means the block's exact text is still in the file: mostly false positives ("landed node", the vault's owner,
"predecessor" as a lesson's earlier lesson or an algorithm predecessor, `mvp-` tags beside their behaviour), the
directives, the wire-model and `VaultModel` class docstrings, and the TE1/TE2 shape names below.

### What the ids named

The teacher package's comments were written against two specs and the lesson-steps stages, so most leaks were
section numbers (`§5.3`, `§7.4`, `§8.3`, `§11.3`, `§12.2`) and stage labels used as prefixes ("LS3 (§5.3): ...",
"TE8a: ...", "Teacher TE2 (rev 5 §11.8): ..."), which went with nothing to replace them. Where an id named a
feature, the feature is named: `FG1` is follow-up generation (its authoring operation, single-use identity,
first-serve claim, burn ledger), `TE2-log` the episode log, `TE6` the generated delayed checks (mvp-0.80,
`delayed_generated.on`), `TE8a` the open-lessons tag's partial receipts, `TE1b` the lesson suggestion, `IH2` the
`plan_interrupt` offer, `IH3` the learner's "learn this" choice, `IH7` the diagnosed-sources switch, `RO5` the
router's randomized checks, `RW5d P4b` the teacher's manipulatives (visuals), `C0b` the typed-goal resolver and
`goals.goal_lo.create_goal_lo`, `C4`/`C2b` the deliverable in play and the linked notes, "a T1 grant" one OpenRouter
grant (`ai.plan_fallback`), "§12.2's pool" the forecast pool, "§8.3" the lesson receipt. In `vault`, the `Meas §3.A2`
to `§3.A5` instrument contracts became the laddered stem, error hunt, contrast pair and discrimination profiles, `A4
commissioning` contrast-pair commissioning, `PF-b` problem-family generation (`ops.pf_generation`), `Slice 2 T4`'s
record kinds the contamination check's (`cli.contamination`). Rulings ("landing ruling R1", "ruling R2 (b)"),
review findings ("Codex review F3", "re-review F14", "review 3 M1", "K6-7", "FR3-18", "UX-115", "refactor B8") and
dated owner decisions went, keeping the rule they introduced where the sentence carried one. "As before" narration
became the invariant: "Off, the brief is byte for byte what it is without diagnosed sources", "a lesson opened below
the tag gets no partial receipt", "a node closed below the tag keeps its vault-only check".

### Stale claims fixed

- `teacher/delayed_generated.py`, module docstring and `REVEAL_JUDGE`'s comment: "That last is the Decider's shared
  reveal judgment in the spec; that judgment is not built yet, so its lexical stand-in decides", and "(an owner's call
  until the Decider's reveal judgment replaces the stand-in)". The judgment exists (`attempts.reveal_judgment`); this
  screen does not call it. The comments now say the screen uses a lexical stand-in for it.
- `teacher/delayed.py`, module docstring: "RW6b's valuation replaces this picker when it lands (one producer)": no
  valuation replaces or is scheduled to replace the picker (`delayed_checks.pick_with_receipt` is the one producer);
  the sentence went. "The transfer check stays this picker's (TE6b)" and, in `delayed_generated.py`, "(TE6b generates
  them)" promised generated transfer checks nothing builds; both now say the transfer check is always the picker's.
- `vault/required_method.py`, `CRITERIA_BY_FACT_RULE_VERSION`'s comment: "v2: the model no longer writes the
  instruction; LearnLoop appends it", against the module's own rule that no writer appends it; it now says LearnLoop
  renders it from the field.

### What was kept, and why

- `TE1` and `TE2` where they name the two lesson shapes the code branches on: `teacher/te2.py`, `lesson_te2`,
  `TE2_VERSION = "teacher_te2_v1"`, the `doctrine/te2/` paragraph, `brief`'s `lesson_brief_v1`/`v2`, "TE1's prompt
  byte for byte". They are version labels the behaviour depends on, as wave A kept the author contract's `V1`-`V3`.
- `# keep: a contract guardrail, spec §18.4` on `service.MAX_CONTRACT_FAILURES` (a `keep:` marker, whole); the
  `(``keep``: ...)` classification in `legacy_turns.DETOUR_REPAIRS` and in `service`'s module docstring; directives,
  including `step_lock.py`'s `# pragma: no cover - non-POSIX degradation (§7.6)`.
- `PF-c` in top-level modules (`outcome_contract.py`, `held_grades.py`): the valid-alternative gate's name in code
  (`PFC_REVIEW_REASON`, `pfc_assessment`), as wave K kept it in `split/pfc_report.py`; "PF variant" in
  `required_method.py` (`ops.pf_publish`).
- The vault's owner ("owner-authored families", "decided by the owner", "the owner's live working vaults"), "landed
  node" and "landing order" (a lesson's node lands), an algorithm "successor"/"predecessor", "exam protection by
  extraction identity" (a feature name), migration numbers, `mvp-0.73`/`mvp-0.80` beside their rules.
- `doctrine/*.md` (model prompt text the doctrine hash covers) was not opened for edits.
- `test_lesson_steps_ls2_census.py` reads `service.view_lesson`'s source segment and checks `SL.acquire` comes before
  `recover(`: no rewrite in that function adds either string. The census passed after every group.

### Program-read text left alone in wave L

- No pydantic model or Typer command docstring changed: the schema dump is byte-identical after each group, the CLI
  help snapshot test passed, and `test_identity_pins.py` (which dumps `teacher.service.wire_model(...)`'s schema and
  the teacher prompt) passed after each run.
- Wire-model class docstrings (provider schema text, identity-pinned through `wire_model`): `teacher/legacy_turns.py`
  `CriterionV1` ("owner rule 2026-10-13"), `PredictionV1` ("§10 item 7"), `CheckV1` ("§8.2"), `ActionRequestV1`
  ("§9"), `TeacherTurnV1` ("§8.2"), `PlannedVisualV1` ("spec §10.4"), `TeacherVisualV1` ("spec §6.5"),
  `ActionRequestEpisodesV1` ("§11.7") (stale: spec sections and a dated rule in schema text).
- `VaultModel` class docstrings in `vault/models.py` (JSON schema descriptions of the vault's file models):
  `SourceSetScope`, `SourceSetMember` ("§4.3", "2026-10-15"), `SourceSet`, `CriterionTarget` ("knowledge-model
  §5.1"), `RecipeComponent`, `BlueprintRecipe`, `Blueprint` ("§7.2"), `EvidenceFingerprint` ("knowledge-model §6"),
  `DiscriminationProfile` ("Meas §3.A5", "A4's commissioning", "§3.0's planted-persona gate", "Causal §0 root cause
  8", "Today"), `DifferingComponent` ("an A4 contrast pair", "Meas §3.A4"), `PlantedError` ("an A3 worked solution",
  "§11", "the §3.0 gate"), `ErrorHuntContract` ("§3.A3", "§10"), `LadderedStemContract` ("Meas §3.A2", "Standing
  constraint 8", "§5.8.2", "augmentation §8"), `RequiredMethod` ("owner rule, 2026-10-13", "redesign, 2026-10-14",
  "round 3"), `CanonicalExercise` ("canonical sources S1, §7.4", "PF-b variant"), `FacetProvenance` and
  `EvidenceFacet` ("§3.2") (all stale as provenance; a change moves the vault models' schemas).
- Data strings (no edit; stale ones marked): `teacher/report.py`'s report line "placement forecasts against RO5's
  randomized checks" (stale: a stage id in report text). The learner copy (`intake.RETURNED_WORDS`, `probes.WAITING`,
  `paid_work.RESULT_UNSAVED_LINE`, `service.BUSY_MESSAGE`, `topics.PROTECTED_LINE`), the delayed-check `DECISION`
  note sent to the author, the vault's seeded error types and templates: none carries provenance.

### Every package under `src/learnloop/`, and the wave that swept it

| Wave | Packages |
|---|---|
| A | `figures`, `ingest`, `reader` |
| B | `source_retrieval`, `notebook_runtime`, `notebook_authoring`, `hints`, `why`, `desks`, `matching`, `recognition` |
| C | `tutor` (but `question_queue.py`, done in L), `workbench`, `pads`, `intent`, `followup_run`, `followup_serve` |
| D | `router`, `router_objective`, `passage_union`, `companion`, the top-level modules but `algorithm_versions.py` |
| E | `experiments`, `cli`, `curriculum`, `instructional`, `ai` |
| F | `field`, `local_embeddings`, `evsi_calibration`, `sim`, `practice_index`, `projects`, `tui`, `remote`, `capture`, `data_capture` (but `gates.py`, done in G) |
| G | `content` (`sources`, `proposals`, `facet_identity`, `pipeline`, `synthesis`, `authoring`), `data_capture/gates.py` |
| H | `goals`, `placement`, `params`, `config`, `learner`, `substrate`, `ops` |
| I | `algorithm_versions.py`, `scheduling`, `attempts`, `adaptive_difficulty` |
| J | `daily_plan`, `db` |
| K | `diagnosis` |
| L | `teacher`, `vault`, `tutor/question_queue.py` |

All 52 packages and every top-level module are covered. Wave C's other skipped file, `router/why.py`, was swept with
`router` in wave D. A residual scan of the whole tree (`final.py`) still lists hits in swept packages; they are what
earlier waves kept on purpose (CLI command help in `cli/app.py`, wire models in the `ai_contracts.py` files,
`figures/source_check_harness.py`'s hashed text, the recurrence benchmarks' suite names, `PF-c`, a Numerical Recipes
section in `numeric.py`, a dated example inside a reason string in `router_objective_switches.py`).

### What remains outside `src/learnloop/`

Not swept by any wave: `src/learnloop_sidecar` (the sidecar; its handlers carry the same kinds of leak, for example
`handlers/chatgpt_plan.py`'s "plan-first transport T1 ... redesign D", `handlers/ingest.py`'s "Round 5, Medium 3 (T1
redesign D)", `context.py`'s "(review F4)", `handlers/followup.py`'s "FG1 §10 as amended by mobile v2 V3 (D3)"),
`src/learnloop_mcp` and `src/learnloop_mobile`, `tests/` (about 1,400 files: test docstrings name stages throughout,
and several tests key on their own names, such as `test_lesson_steps_ls2_census.py`), `scripts/`, and the apps
(`apps/learnloop-tauri`: TypeScript and Rust comments, for example `api/dto.ts`'s "IH7 (the owner's decision 2)").
Each needs its own proofs: the TypeScript and Rust have no AST proof in this tooling, and a test's file name is
part of its identity (`scripts/affected_tests.py`, the gate partition, the censuses that name each other), so test
files can have their comments swept but not their names changed.

### Data strings to change in one follow-up (all waves)

Every wave left text the program reads; changing it is a deliberate data change, not a comment sweep. Consolidated,
with the wave whose section lists the strings:

- Provider wire-model class docstrings and field `description=` texts (schema bytes, some in identity pins): B
  (`SourceComparisonV2`, `WorkbenchHintWriterOutputV1`), C (`tutor/ai_contracts.py`, `pads` op models), D
  (`router/requests.py`), E (`curriculum`, `instructional`, `ai`), G (`content/proposals` and `content/synthesis`
  `ai_contracts.py`), I (`attempts` contracts, `adaptive_difficulty` wire models), K (`diagnosis/split/contract.py`),
  L (`teacher/legacy_turns.py`). Under the algorithm-change playbook: a schema change bumps its version and the pins.
- Pydantic and config model docstrings: H (`config/schema.py`'s 55 model docstrings, `config/retired.py`), L
  (`vault/models.py`'s `VaultModel`s), M (the sidecar's RPC parameter models in `handlers/daily_plan.py`,
  `figures.py`, `lesson.py`, `library_ask.py`, `passage_union.py`, `practice.py` and `workbench.py`). They move the
  config, vault and sidecar parameter JSON schemas.
- Model prompts: G (`content/synthesis/ai_contracts.py`), K (`diagnosis/ai_contracts.py`). They change prompt text
  and prompt versions.
- Persisted text: H (`params/parameter_registry.py`'s rationale strings, mirrored into every vault's
  `parameter_registry` rows; `config/template.py`'s TOML comment, new vaults only), J (`OWNER_DECISIONS`' status,
  `db/stores/router.py`'s mechanism descriptions, trace sources), K (`offline_review/spot_check.py`'s adjudication
  rationale, the slice-named version ids). They need the playbook's check that nothing compares or hashes them.
- CLI help (command docstrings and help strings): E (`cli`, 139 docstrings; `contamination`, `teacher`,
  `experiments e1`, `embeddings`), M (`learnloop_mobile/cli.py`'s `report` command), N (the `scripts/` module
  docstrings argparse reads, whole or their first line or paragraph). A help-text change updates
  `tests/cli_surface.json` only if a parameter changes (no script is in it).
- Identifiers named for a stage, not stale as such: K (the slice-named version ids), M (the mobile allowlist's
  `milestone` values `"M2"`, `"IH0"`, `"IH3"`), N (`visual_reference.py`'s `--stage rd1`..`rd10`, `vault_report.py`'s
  `C3_KEYS`/`C4_KEYS` and "C3 keys set" labels, `rebuild_against_base.py`'s `_x1_history`).
- Report, receipt, refusal and log text, free to change: B (`query_student.LABEL_ACQUISITION`), D
  (`router/first_delayed_success.py`'s "not joined yet"), E (`experiments/contextual_embeddings/pins.py`'s
  `price_source`), F (`field/item_content.py`, `field/evaluation.py`, `success_head_analysis.py`), G (`persona_gate.py`,
  `facet_identity/actions.py`'s `UNDO_LIMITS`, `patches.py`, `facet_candidates.py`, `source_append.py`), H
  (`placement/report.py`, `ops` messages), I (`scheduling/open_world_gate.py`, `attempts/coldness_receipt.py`,
  `adaptive_difficulty` report and log lines), J (`daily_plan` log, trace and receipt text), K (`diagnosis` error,
  reason and report text), L (`teacher/report.py`'s "RO5's randomized checks"), N (the desk harness's check labels,
  `visual_reference.py`'s `Decided` reasons and state notes, `probe_router_report.py`, `refactor_measures.py` and
  `adm0_simulation_report.py` report text).

### Where wave L stopped

Done: every file of `src/learnloop/teacher/` and `src/learnloop/vault/`, and `tutor/question_queue.py`; nothing
remains under `src/learnloop/`. Commits: `d178bda25d` lesson steps, `d1ea4a07ab` delayed checks and probes,
`3e3d0aa202` brief and prompt, `d6a52005fc` service, `75770360eb` vault, `ad532c4c7d` `tutor/question_queue.py`,
then one vault regeneration for the wave (`c80e186922`; the four vault validators pass).

Test runs, each at most 20 files, `-n 2`, `-m "not arc_close"` (and `tests/test_ad23_sim.py` left out), one at a time
in a 4 GB scope, on committed code with no edit during any run (later groups were swept in the copy meanwhile); each
list is the core and scanner sets (wave B's `broad.txt` and `scanners.txt`), every test importing a changed module or
naming its path, and the package's source-text readers:

- lesson steps: 84 files, 11,094 passed, 2 skipped;
- delayed checks and probes with brief and prompt, together: 165 files, 12,355 passed, 2 skipped, 4 xfailed;
- service, vault and `tutor/question_queue.py`, together: 286 files, 15,281 passed, 47 skipped, 4 xfailed. For
  `vault`, the importers of `loader.py`, `paths.py` and `writer.py` (about 1,050 test files: nearly every test loads
  a vault) were not all run; the list took the importers of the other changed vault modules, the tests named for
  the loader, writer, paths, secondary attach, coordinated migrations, required method and lifecycle, and the
  source-text readers that name `learnloop/vault/`;
- no failure in any run. The three lone tests after each run: `test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py`
  9, `test_architecture.py` 18, all passed; `ruff check` on the changed files and `lint-imports --no-cache` (56
  contracts kept) passed before each commit; the schema dump (2,186 schemas) was byte-identical before each commit.

The tooling (`rep.py`, `flow.py`, `sentchk.py`, `tally.py`, `strscan.py`, the wave K scans, `runtests.sh`, `runseq.sh`,
the test lists and the logs) is in `~/.cache/learnloop-csweep/l/`.

## Wave M

Scope: the Python outside `src/learnloop/` that the sweep had not reached: `src/learnloop_sidecar` (117 files, about
47,000 lines), `src/learnloop_mcp` (6 files) and `src/learnloop_mobile` (11 files), at base `26f7f97835`, one commit
per group of related modules. `scripts/` was not swept (see "Where wave M stopped"). The method and proofs are wave
L's (tooling copied to `~/.cache/learnloop-csweep/m/`, base moved to `26f7f97835`), with these changes:

- before any docstring was edited, every way these packages could read one at runtime was looked for. The sidecar's
  method registry (`registry.method`) stores the handler and its parameter model and reads no docstring; the MCP
  tools are registered with an explicit `description=` each, so the SDK never falls back to a function's docstring;
  the mobile host's allowlist and `client_contract` render from data, not from docstrings. What is read: the
  docstrings of the pydantic parameter and output models (their JSON schema `description`s), the Typer command
  docstrings of `learnloop_mobile/cli.py` (CLI help) and the module docstring of `learnloop_mcp/__main__.py`
  (argparse help). Those were left alone and are listed below;
- a second byte-for-byte check beside the schema dump (2,186 schemas, unchanged): `manifest.py` (new) dumps, offline
  and with no vault, model or network, the sidecar's method registry (each method's name, parameter model, handler,
  its held-item and held-attempt doors and the parameter schema: 561 methods), the mobile allowlist and the MCP tool
  listing (each tool's name, title, description, input and output schema and annotations, and the server's
  instructions: 6 tools). It was identical to the base before every commit. Set ordering in the allowlist is sorted
  and `PYTHONHASHSEED` fixed, so two runs of the base dump compare equal;
- `autoprov.py` was used as in waves K and L, and every hunk it produced was read. It left two new kinds of remnant
  besides the punctuation the group check catches: a parenthetical alone on a comment line left `#:` (an
  attribute-comment marker) at the start of a plain comment (`practice.py`, twice), and a parenthetical at the start
  of a docstring line left a line opening with `,` or `:`. Both were found by reading the diff and the punctuation
  scan, and rewritten;
- `extra2.py` (new) is a case-insensitive scan for phrases the earlier scans miss because they are capitalised or
  plural: "Round 5, Medium 3", "Fix rounds 4 and 5", "rounds 5, 6", "redesign D". It found five such comments in
  files already committed (`server.py`, `source_identity.py`, `first_run.py`, `workbench.py`, `daily_plan.py`); they
  went into the leftovers commit;
- `repn.py` (new) replaces a comment that occurs exactly N times, checked by its count: the same provenance line is
  repeated above several handlers ("Reader CA6b fix round 5: the passages named are this reading's" eleven times in
  `reader.py`; "Reader follow-ups Nov 1: the passages as `extraction:span` keys" three times there, twice in
  `reader_intent.py`, `figures.py` and `workbench.py`);
- later groups were swept in a copy outside the checkout while a group's tests ran, as in waves K and L, and copied
  back only after the run had finished; `commit.sh` (new) copies one group's files back, then runs the proof, ruff,
  `lint-imports`, the schema dump and the manifest before the commit.

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept | Stale claims |
|---|---|---|---|---|---|---|
| sidecar core (the 27 top-level modules: `context`, `server`, `serving`, `request_origin`, `phone_reader`, `post_attempt_worker`, `prefetch_runtime`, `polled_jobs`, `background_jobs`, the doors, ...) | 27 | 16 | 189 | 134 | 55 | 1 |
| Reader handlers (`reader`, `reader_cue_discovery`, `reader_followups`, `reader_intent`, `reader_tutor`, `reading_paths`, `as_printed`, `compare_scope`, `goal_lens`, `kept_comparisons`, `passage_union`, `search`, `side_by_side`, `source_flow`, `source_service`) | 15 | 15 | 253 | 210 | 43 | 0 |
| library, desk and notes handlers (`library_ask`, `library_exercises`, `library`, `companion`, `companion_ask`, `correspondents`, `deliverables`, `desks`, `ink`, `inline_checks`, `notes`) | 11 | 11 | 144 | 116 | 28 | 0 |
| practice and session handlers (`practice`, `feedback`, `queue`, `sessions`, `serializers`, `hints`, `remediation`, `followup`, `diagnosis_card`, `learner_gaps`) | 10 | 10 | 326 | 277 | 49 | 1 |
| plan, goal and measurement handlers (`daily_plan`, `adaptive_difficulty`, `adherence`, `calibration`, `exams`, `facet_detail`, `facet_identity`, `facets`, `first_run`, `goals`, `knowledge_map`, `knowledge_map_v3`, `knowledge_model`, `measurement`, `placement`, `recap`, `router_objective`) | 17 | 17 | 163 | 136 | 27 | 0 |
| figure, workbench and pad handlers (`figures`, `workbench`, `workbench_help`, `workbench_rw2c`, `pads`, `pads_v3`, `path_v3`, `notebooks`, `animation`, `video`) | 10 | 10 | 221 | 182 | 39 | 0 |
| lesson and tutor handlers (`lesson`, `tutor_qa`, `teach_back`) | 3 | 3 | 99 | 83 | 16 | 0 |
| the other handlers (`ingest`, `chatgpt_plan`, `adjudication`, `proposals`, `item_authoring`, ...), with five leftovers in files already swept | 24 | 15 | 96 | 74 | 22 | 0 |
| `learnloop_mcp` and `learnloop_mobile` | 17 | 14 | 133 | 116 | 17 | 0 |

Blocks counted at the base by `blocks.py`'s rule, as in waves I to L; "kept" means the block's exact text is still in
the file: mostly `# noqa` directives, ADR-017, the vault's owner ("the owner's backfill", "a mark the owner makes"),
an algorithm predecessor or successor, `mvp-` tags beside their behaviour, Codex as a provider or route, and the
model docstrings listed below. Each row was counted when its group was committed, so the five leftovers count as
kept in the core, plan and figure rows, where they were fixed only by the eighth commit.

### What the ids named

The sidecar's handlers were written against the Reader workbench, mobile, follow-up and teacher specs, so most leaks
were stage prefixes and section numbers on each handler and parameter. Where an id named a feature, the feature is
named: `RW1a` the Reader's inquiry (its branches and visits), `RW1b` the intent box and active reading, `RW1c` the
tutor that looks things up, `RW2a`/`RW2b`/`RW2c` the workbench, its help ladder and its example, passage and
compare-method switches, `RW3a`/`RW3b` the Guide's margin cues and discovered cues, `RW4a` the library answer,
`RW4b` exercises from my sources, `RW4d` kept comparisons, `RW5a`/`RW5b` explorable figures and their offers,
`RW5c` a figure's recheck and rebuild, `RW5d` show-me figures (`P2` the sketch engine, `P2b` the rich tiers, `P3`
figures inside attempts, `P4b` the teacher's visuals, `P5` the figure prefetch), `RW6a` the recap, `RW6b` the
Reader's cold follow-ups, `RW7a` reading paths, `RD4`-`RD10` the pad backend, the split menu, the goal lens, the
lesson windows and follow-along; `CA1` *as printed*, `CA2` the one Ask panel, `CA3` the comparison scope, `CA4` a
comparison by point, `CA5`/`CA5a` *also in your books* and *find this section*, `CA6` side by side, `CA6b` the
passage-identity guard; `FG1` the follow-up workflow and its generated probes, `FG1c` the marks panel; `H0`-`H2b`
hint telemetry, adaptive hints and approach maps; `AD1`-`AD3` adaptive difficulty; `TE1`, `TE1b`, `TE2`, `TE2-log`,
`TE8a` lessons, lesson suggestions, typed-goal lessons, the episode log and the open-lessons boundaries; `LS1b`-`LS3`
the polled typed goal and the lesson outbox; `IH3`/`IH7` "Something else would help" and the learner's "learn this";
`DL0`-`DL2` the daily loop's Start, finite plan and Check once; `R1`/`R2a`/`R2b` the router's logged decision,
staged frame and mixture; `RO0` rows the router objective's logged facts; `T1` the plan-first transport and its
OpenRouter offer; mobile `PR-1`-`PR-7`, `V2`-`V4`, `M2a` and `J`-numbers the phone host's secondary attach, request
origin, session ownership, device eligibility, plan, probes and Reader (phone states once named for a stage, "the
phone is V2's", now say what the phone does: "the phone serves no probes", "the phone has no Reader"); `S0`-`S5` of
the canonical-sources service its practice request, exercise import, passage lookup, tool requests and intervention
record; `C0a`-`C5` of the deliverable curriculum section coverage, deliverables, the daily re-judgment, linked notes
and the gap-reading opt-in; `Slice 1 M2`/`Slice 2 T6`/`T7` the asynchronous diagnosis, nearest-LO suggestions and
item-text neighbours. Review findings ("Codex review F3", "re-review F14", "Astra batch review", "orchestrator fix
F1/F15", "fix round 6", "final verify F2"), rulings ("landing ruling R1", "ruling R1") and dated owner decisions went,
keeping the rule each introduced where the sentence carried one. "As before" narration became the invariant: "with it
off the snapshot has no workbench key", "the Reader is byte for byte what it is without this module", "off, the
compare job delivers its result as finished" (that comment had named a commit hash). Plans went with the stage that
promised them: `check_door.py`'s "until the client rework moves them behind this door". In `practice.py`, "exactly
what main records" named the main branch; it now names the answer box.

### Stale claims fixed

- `handlers/hints.py`, module docstring: "no frontend calls them until H2b's panel, so the practice screen is
  unchanged either way". The desktop's practice screen calls `practice.request_hint` (its adaptive hint panel); the
  docstring now says the panel calls them while adaptive hints are on.
- `request_origin.py`, `host_mutation`'s docstring: "A long job with no RPC of its own (M2b's transcription) calls
  `bump_for_host` when it completes." No such job exists (the mobile allowlist says the answer transcription "has no
  field"; nothing calls `bump_for_host` but the decorator and the context's owed-bump repayment). It now says such a
  job would call it and that none exists.


### What was kept, and why

- `# noqa` and `# type: ignore` directives with their reasons, untouched; ADR-017.
- Names the code keys on: `PAD_RD4_RPCS`, `LESSON_TE2_RPCS`, `OPTIONAL_SINCE_RE0`, the mobile allowlist's groups
  (`_V2`, `_V3`, `_V4`, `_IH0`, `_IH3`, `_LF`, `_wb3_short`) and their `milestone` values (`"M2"`, `"IH0"`, `"IH3"`),
  `PF-c` (the valid-alternative gate, as in waves K and L), the B5 board, arm (c)/(d) of durable promotion, `TE1`/`TE2`
  where the shape name is a key (`te2`), `mvp-` tags beside their rule, migration numbers, and "Reader workbench v2"/
  "v3" as the features' names.
- Pointers to measurements: `docs/reviews/router-ro0-logging.md` and `router-ro0-codex-review.md` in `queue.py`,
  the source of the measured cost of reading the decision state.
- Codex as a provider or route ("the Codex runtime probe", "Codex-authored items"), the vault's owner, an algorithm
  "predecessor" or "successor", and `tests/...` file names.
- `handlers/companion.py` says searching history by meaning is "the companion's job, not built yet"; whether that
  is still true was not checked, and it is not provenance, so it was left.

### Program-read text left alone in wave M

- No pydantic model, Typer command or argparse docstring changed: the schema dump and the manifest were identical
  before every commit, and the CLI help snapshot test passed.
- Parameter-model docstrings that carry provenance (JSON schema descriptions of RPC parameters; the dump would move
  if they changed): `handlers/daily_plan.py` `PlanSomethingElseInput` ("IH3"); `handlers/figures.py` `HostRefInput`
  ("spec §7.1", "P1", "P3's and P4's"), `FigureRequestV1Input` ("spec §7.1"); `handlers/lesson.py`
  `LessonPendingInputsInput` ("LS3 (§5.5)"), `LessonInputReleaseInput` ("LS3 (§5.4)"), `LessonGoalInput` ("TE2
  (§11.5)", "C0b's resolver", "LS1b"), `LessonListInput` ("RD9a (spec §11.1, §12.5)"), `LessonActivityInterval`
  ("TE2-log, spec §11.6"); `handlers/library_ask.py` `_PinnedCompareInput` ("RW4a/RW4d's", "CA3 off = today"),
  `LibraryCompareInput` ("Reader CA3, K12; §4.1", "today's exactly"), `_PinnedTutorInput` ("Today's request"),
  `LibraryAskTutorInput` ("Reader CA3", "Codex re-review F10", "Codex final verify F10"); `handlers/passage_union.py`
  `MenuObjectInput` ("§9.1"); `handlers/practice.py` `SelfGradeDisclosureInput` ("UX Phase 4 (Codex review F1)"),
  `HintRevealInput` ("Adaptive hints H0"); `handlers/workbench.py` `WorkbenchExercisePickInput` ("Reader RW4b").
- CLI help: `learnloop_mobile/cli.py`'s `report` command ("The M2 usage report (spec §9, §10) ... (v2 §4.5)").
- Identifiers named for stages: the mobile allowlist's `milestone` values above.
- MCP tool descriptions and server instructions carry no provenance; they were not touched.

The strings above are added, by kind, to the consolidated list in wave L's section ("Data strings to change in one
follow-up (all waves)").

### Slips, and how they were caught

- Punctuation left at a line start, every one found by the group check's punctuation scan or by reading the diff and
  rewritten before its group was committed: from `autoprov.py`, `#.` in `reader_cue_discovery.py` and `practice.py`,
  a docstring line opening with `:` in `reader_tutor.py`, with `;` in `deliverables.py`, with `,` in `workbench.py`
  and `#,` in `chatgpt_plan.py`, `context.py` and `figures.py`, and the two `#:` remnants in `practice.py` named
  above; from hand edits that removed a parenthetical without joining its sentence, a line opening with `.` in
  `figures.py` and with `,` in `practice.py`, a dangling `(` in `sessions.py` and a line opening with `:` in
  `workbench.py`.
- A lost sentence end: removing "(Reader RW4b fix round 4, R1)." from `_admit`'s first line in `workbench.py` took
  the period with it; `sentchk.py` listed the hunk and it was repaired.
- Rewraps that left one- or two-word lines (`serving.py`, `context.py`): seen in the diff and rewrapped as whole
  paragraphs.
- The group commit helper first ran its checks in pipelines without `pipefail`, so a failing proof would not have
  stopped it. Noticed after the third commit; the proof was run again over every file of the first three commits
  (53 files, all comment-only) and `pipefail` set before the rest.
- Case-sensitive scans missed "Round 5, Medium 3", "Round 6", "Fix rounds 4 and 5", "rounds 5, 6" and "redesign D"
  in five files already committed; `extra2.py` found them and they went into the eighth commit.
- No code or data string changed in any commit: the proof, the schema dump and the manifest held each time.

### Where wave M stopped

Done: every file of `src/learnloop_sidecar`, `src/learnloop_mcp` and `src/learnloop_mobile`. Commits: `2700d08ac6`
sidecar core, `f278e8cad7` Reader handlers, `ab0401d4f7` library, desk and notes handlers, `d266b2484c` practice
and session handlers, `c186aa1996` plan, goal and measurement handlers, `1f6ffb682f` figure, workbench and pad
handlers, `1446c5883a` lesson and tutor handlers, `af469454ab` the other handlers and the five leftovers,
`f41e63571f` MCP and mobile, then one vault regeneration for the wave (`d805e5dffc`; the four vault validators pass).

Not done: `scripts/` (38 files, about 19,000 lines, about 170 flagged blocks). Many of its module docstrings are the
scripts' argparse help (whole, or the first line or paragraph), and several scripts are tools for one stage whose
id is their subject (`s0_landing.py`, `refactor_measures.py`, `probe_router_report.py`, the desk harness's `--stage
rd1`..`rd10`), so each block needs the same reading as a package's; it was left for its own wave rather than done in
a hurry. Still outside every wave: `scripts/`, `tests/` and the apps (see wave L's "What remains outside
`src/learnloop/`").

Test runs, each at most 20 files, `-n 2`, `-m "not arc_close"` (and `tests/test_ad23_sim.py` left out), one at a time
in a 4 GB scope, on committed code with no edit during any run; each list is the core and scanner sets (wave B's
`broad.txt` and `scanners.txt`), the tests that import a changed module directly, the tests that read source text
and name a changed module, and the tests that walk the sidecar's source:

- sidecar core: 163 files, 13,088 passed, 13 skipped;
- the Reader, library, practice, plan and figure handlers together: 255 files, 15,976 passed, 16 skipped;
- the lesson and tutor handlers, the other handlers with the leftovers, and MCP and mobile together: 322 files,
  15,961 passed, 25 skipped, 4 xfailed;
- no failure in any run. The three lone tests after each run: `test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py`
  9, `test_architecture.py` 18, all passed; `ruff check` on the changed files and `lint-imports --no-cache` (56
  contracts kept) passed before each commit; the schema dump (2,186 schemas) and the manifest (561 methods, 6 tools)
  were byte-identical before each commit.

The tooling (`manifest.py`, `mancheck.sh`, `extra2.py`, `repn.py`, `commit.sh`, the wave L scans, `runtests.sh`,
`runseq.sh`, the block listings, the test lists and the logs) is in `~/.cache/learnloop-csweep/m/`.

## Wave N

Scope: the tracked files under `scripts/` (47 files: 38 Python files, about 19,000 lines; six `.mjs` files and a
JSON file under `rd_retire/`; `ux_walk/README.md` and `ux_walk/fake_answers.json`), at base `a9b8e914e3`, one commit
per group of related scripts. The method and proofs are wave M's (tooling copied to `~/.cache/learnloop-csweep/n/`,
base moved to `a9b8e914e3`), with these changes for scripts:

- a script's module docstring is often its `--help`. Before any edit, every place a script reads its own text was
  listed: `argparse.ArgumentParser(description=__doc__)` reads the whole docstring in nine scripts
  (`ad_surprise_kl`, `benchmark_sqlite_concurrency`, `check_credit_report`, `desk_harness/notebook`,
  `desk_harness/visual_reference`, `offline_policy_readiness`, `reveal_adjudication_stored`, `s0_landing`,
  `sanitize_migration_head_fixture`), its first line in six (`benchmark_chatgpt_plan_latency`, `desk_harness/run`,
  `probe_router_report`, `rebuild_against_base`, `reveal_verdict_agreement`, `voi_cap_report`) and its first paragraph
  in thirteen (`affected_tests`, `check_gate_partition`, `probe_router_copy_counts`, `refactor_measures`,
  `table_review`, `vault_report`, and `ux_walk`'s `bridge`, `driver`, `make_vault`, `phone_proxy`, `replay`, `start`,
  `stop`); `ux_walk/walk_client.py` raises its docstring as the `walk` command's help (and
  `tests/test_ux_walk_harness.py` asserts "walk select" is in it), `ux_walk/route_check.py` prints its docstring on a
  usage error, and `offline_policy_readiness.py` writes the sha256 of its own bytes into its report
  (`script_sha256`), so any edit to that file changes a recorded value. No function docstring is read. None of these
  read parts was changed; `helpcheck.py` (new) compares, per touched file, the part each `__doc__` use reads at the
  base and in the commit;
- `tests/cli_surface.json` names no script, and no test compares a script's comment or docstring beyond the
  `walk_client` assertion above. `tests/test_sqlite_file_copies.py` counts copy calls in non-comment lines of
  `scripts/`; no rewrite names a copy call;
- there is no pydantic schema dump or sidecar manifest for `scripts/` (no script defines a model a schema reaches);
  the proof (`proof.py`, unchanged) and `helpcheck.py` stand in for them;
- `reflow.py` (new) rewraps one comment or docstring paragraph to 120 columns, keeping its indent, comment marker and
  closing quotes. Its first use took line numbers read before earlier rewraps had shortened the file above them and
  rewrapped code into a docstring in the work tree; the file was restored from git, the edits applied again, and every
  reflow since runs bottom-up with each paragraph's line looked up just before it. Nothing of that reached a commit
  (the proof would have refused it);
- `commit.sh` (new) runs with `set -euo pipefail`: the proof and `ruff check` on the group's files, then commits only
  those files.

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| desk harness (`desk_harness/run.py`, `visual_reference.py`, `notebook.py`) | 3 | 2 | 75 | 39 | 36 |
| refactor tools (`refactor_measures`, `affected_tests`, `table_review`, `vault_report`, `owner_copy_io`, `rebuild_against_base`, `check_gate_partition`) | 7 | 6 | 30 | 16 | 14 |
| reports, benchmarks and storage (`probe_router_report`, `probe_router_copy_counts`, `check_credit_report`, `voi_cap_report`, the two benchmarks, `s0_landing`, the two head-fixture scripts, the reveal scripts, `offline_policy_readiness`, `ad_surprise_kl`, `adm0_simulation_report`) | 15 | 4 | 40 | 14 | 26 |
| `ux_walk` (13 Python files) | 13 | 0 | 23 | 0 | 23 |
| all Python files | 38 | 12 | 168 | 69 | 99 |

Blocks counted at the base by `blocks.py`'s rule, as in waves I to M; "kept" means the block's exact text is still in
the file. A block counts as rewritten when any line of it changed, so a whole module docstring whose argparse-read
first line was kept and whose later paragraph lost a citation counts once, as rewritten. Most kept blocks are
argparse-read docstrings, `# noqa` directives, the vault's owner, and the stage vocabulary listed below. The six
`.mjs` files, the README and the two JSON files were read and not changed.

### What the ids named

In the desk harness the runs were named for the stages that built them: `RD2` is now the overview run (`--only
overview`), `RD4` the pads' run, `RD6` the goal run, `RD7` the checks' run, the display-math run is `--only latex`,
and "the RD3/RD4/RD6 deep links' equivalents" became the equivalents of the mockup's companion, pad and goal-lens deep
links. `RD5`, `RD9a`, `RD10` and `RW2` headings say what the run shows (the context menu, Teacher lessons as windows,
video and following along, the workbench on a problem pad). Spec section numbers (`spec §13.4 rule 5`, `§21.1
"Workbench (RW2a–d)"`, `§4.3's menu placement`, `spec §12.6.1 and P3 invariant 10`) went, the last as its reason ("a
cold check names nothing that could cue the answer"); review finding ids (`VR-1`, `VR-3`..`VR-5`, `RD7-56 (b)`,
`WB3V-14`) and dated owner decisions ("owner, 2026-11-24", "owner decision 2026-11-23", "the owner's decision on
RD7-56", "the owner deferred the frame budget": now "no frame budget is set") went, keeping the rule. In the refactor
tools, "step A6's two gates" are the two gates, "S0 and Z2" the refactor's opening and closing measurements, "K9.5b's
static counts" static counts, "the A5+A6 landing gate's JUnit" a landing gate's JUnit at the same commit; "Empty since
C6: C2 and C5 (the two J1 ran beside) have landed" says the list is empty while nothing that deletes modules is in
flight; `owner_copy_io.py` lost its paragraph on where it was moved from; "the WB3T-X1 serve" in
`rebuild_against_base.py` names the function that builds it (`_x1_history`); "design §2.1/§2.5", "test-suite audit
§7", "the map's §1 sweep" and "(A2)" went. In the reports, `probe_router_report.py` lost "§5; G2 step 5", "design
§2a/§2c/§4" and "G1 §2", and "the recorded journeys G1 timed" became "the recorded diagnosis journeys";
`s0_landing.py` lost "Codex review F1/F2", "Codex re-review F8" (twice), "F7" and "S0 landing rehearsal";
`benchmark_chatgpt_plan_latency.py` lost a note on a comparison removed with the Codex transport; and
`sanitized_head_transcript.py` now says why the text exists (the tracked fixture holds no third-party text) instead
of which stage replaced the old one.

### Stale claims fixed

- `desk_harness/run.py`, the companion run: "Pad marks' hover cards arrive with pads; this is the hover there is
  now." Pads exist (the pads' run drives them); the plan sentence was deleted. Whether pad marks have hover cards was
  not checked.
- `desk_harness/visual_reference.py`, the lesson tab state: "ours the lesson itself (RD9b brings the notebook)". The
  notebook in the lesson frame exists and `desk_harness/notebook.py` compares it with the same mockup state; the
  comment now says the notebook in the frame is `notebook.py`'s to compare.
- `desk_harness/run.py`, the checks step: "before WB3 the reading's guide that `p` pinned ... pushed the saved place
  on to section 2 as a side effect, and this step depended on it" now gives the reason the step sets the saved place
  itself.

### What was kept, and why

- Every program-read docstring part listed above, untouched (`helpcheck.py`: "same" for all 12 touched files).
- `# noqa` and `# type: ignore` directives; ADR-007, ADR-014 and ADR-019; `mvp-` tags beside their behaviour
  (`check_credit_report.py`'s "mvp-0.62 or later" and "pre-mvp-0.50 review draw", `voi_cap_report.py`'s "mvp-0.21");
  migration and floor terms.
- The vault's owner ("the owner's vaults", "owner vaults stay unreachable", the owner's Tailscale login and book
  text); the causal orchestrator (`diagnosis/causal_orchestrator.py`, a module); the algorithm predecessor and
  successor that `probe_router_report.py` compares.
- Stage vocabulary the code keys on: `visual_reference.py`'s `--stage rd1`..`rd10` and the `(RDn)` labels on its
  region groups, which map to those values; `notebook.py`'s "the rd9 stage"; `vault_report.py`'s C3, C4 and D7 (the
  `C3_KEYS`/`C4_KEYS` constants and the report's "C3 keys set" lines); "the behaviour step" in
  `probe_router_report.py`, the step the report is for; "S0" in `s0_landing.py`, the storage stage the tool lands.
- `refactor_measures.py`'s `STAGE_COMMENT` and `STAGE_TEST_NAME` comments: they describe what the matchers count,
  and their ids ("review F3", `_fix_round4`) are the patterns' examples.
- Pointers to records and measurements: `affected_tests.py`'s commit `0a67c832e3` (the tree measured), the
  `docs/reviews/...` file names, `table_review.py`'s example output path.
- Dates that are examples (`ux_walk/driver.py`, `walk_client.py`, `make_vault.py`) or a fixture's "today"
  (`desk_harness/run.py`'s 2026-11-23).
- `ux_walk/make_vault.py`'s "Not built yet: a captured note and a finished lesson" (a coverage statement; not checked).
- `rd_retire/*.mjs`: tools for one step of the Reader's retirement whose stage is their subject ("The proof of phase
  2 step 1", "A record of the port, run once"); their template strings are text written into generated files. Not
  changed.
- `ux_walk/README.md`: documentation for the walk's user; its "owner" is that user and "landing gate" a gate's name.
  Not changed.

### Data strings left for the follow-up

Module docstrings a program reads (argparse help unless noted), with the provenance they carry:

- `scripts/affected_tests.py:1` and `scripts/check_gate_partition.py:1`: "(refactor step A6)".
- `scripts/table_review.py:1`: "(refactor strategy v3 §2.5, step J1)".
- `scripts/vault_report.py:1`: "(refactor strategy v3 §2.6 D1; steps C3, C4, D7)".
- `scripts/refactor_measures.py:1`: "(docs/specs/refactor_strategy_v3.md §6)".
- `scripts/probe_router_report.py:1`: "The report the owner reads before G2's behaviour step" (argparse reads this
  first physical line only, which ends mid-sentence).
- `scripts/probe_router_copy_counts.py:1-2`: "The probe router's landing on copies ... "What the orchestrator must run
  on owner copies"".
- `scripts/desk_harness/run.py:1`: "(docs/specs/spec_reader_workbench_v2.md §18.3)".
- `scripts/desk_harness/visual_reference.py:1-26` (whole): "§4", "§4.2", "for each landed stage".
- `scripts/desk_harness/notebook.py:1` (whole docstring read): the review file name `notebook-frame-b4-b5.md`.
- `scripts/s0_landing.py:1-61` (whole): "`docs/specs/spec_storage_sync_v1.md` §7.1 step 6", "§7.1 step 4", "§7.1
  step 5", "S1's `learnloop vault move`".
- `scripts/sanitize_migration_head_fixture.py:1` (whole docstring read): "(storage S0, spec_storage_sync_v1 §7.2)";
  line 21: "(the stage record lists the exact commands)".
- `scripts/ux_walk/replay.py:1`: "(for example the same persona after the UX overhaul)".

Strings the scripts print or write:

- `scripts/desk_harness/run.py`: check labels citing `§13.4` (lines 898, 910, 1099, 1620) and `§10.3` (979); line
  1574, "a reply is one lesson.turn, as on main; no Cancel on the wait in this stage".
- `scripts/desk_harness/visual_reference.py`: the `Decided` reasons "(owner, 2026-11-24)" (80) and "(owner,
  2026-12-03)" (84), written into the findings; the state notes "the check itself is RD7's" (1223), "(RD9b)" (1228,
  the stale claim above, in the note's copy), "(spec §7.9)" (1234), "(§12.6.1)" (1246).
- `scripts/probe_router_report.py:214`: "(owner decision 3)".
- `scripts/refactor_measures.py:996` "Time to locate (§6)" and 1007 "On a scratch branch at Z2, make each §6 sample
  change ... the strategy's §6".
- `scripts/adm0_simulation_report.py:276`: "For the spec owner: correct §4.2's sign wording to match §4.4; ...".

Hashed: `scripts/offline_policy_readiness.py` as a whole (its report records the sha256 of its bytes); it carries no
provenance in its comments.

### Tools for one stage

Their names and purposes name the stage they serve; no file or function was renamed and none deleted. Listed so the
owner can decide which are still wanted:

- `adm0_simulation_report.py` (the ADM0 simulation's report);
- `refactor_measures.py` (the refactor's before and after measures; `tests/test_structure_ratchets.py` and
  `tests/test_ad_memory_fold.py` import it, so it is still used);
- `table_review.py` (the refactor's table review list);
- `vault_report.py` (what the owner's vaults hold that the refactor's removal steps C3, C4 and D7 and the version
  floor touch);
- `probe_router_report.py` and `probe_router_copy_counts.py` (the probe router's comparison before its behaviour step,
  and its counts on owner copies);
- `check_credit_report.py` (the check-credit activation audit);
- `voi_cap_report.py` (the former count caps against value of information);
- `rebuild_against_base.py` (a base export's rebuild against this checkout's on two recorded scenarios);
- `reveal_verdict_agreement.py`, `reveal_adjudication_stored.py`, `reveal_stored_collect.py` (the reveal
  adjudication's measurements);
- `offline_policy_readiness.py`, `ad_surprise_kl.py` and their shared `owner_copy_io.py` (owner-copy experiments);
- `benchmark_chatgpt_plan_latency.py`, `benchmark_sqlite_concurrency.py` (benchmarks behind the transport and the
  WAL decision);
- `s0_landing.py` (storage S0's owner-run landing); `sanitize_migration_head_fixture.py` and
  `sanitized_head_transcript.py` (still the way the head fixture is rebuilt, per `CLAUDE.md`);
- `rd_retire/*.mjs` and `standalone_only_cases.json` (the Reader screen's extraction into the scoped source, its
  proof, the test port and the snapshot check);
- `desk_harness/visual_reference.py`'s `--stage rd1`..`rd10` (the stages it compares against the mockup).

### Slips, and how they were caught

- The first `reflow.py` batch used stale line numbers (above); the file was restored from git before anything was
  committed, and the proof passed on every file of every commit.
- A rewrap left "(a" alone at a line end in `visual_reference.py`; seen in the diff and rewrapped narrower.
- One rewritten comment in `run.py` was 122 characters; the length check on added lines caught it and it was
  shortened. No line over 120 characters was added.
- No code or data string changed in any commit: the proof and `helpcheck.py` held each time.

### Where wave N stopped

Done: every tracked file under `scripts/`. Commits: `50f5ca3f0d` desk harness, `5be7cf5af5` refactor tools,
`ed0bf0494c` reports, benchmarks and storage, then this record. No vault note was regenerated (the landing does that).

Proof (`python3 proof.py a9b8e914e3` over every changed file, after the third commit):

    proof: 12/12 files comment/docstring-only vs a9b8e914e3

The only files changed are those twelve `.py` files (`git diff --name-only a9b8e914e3 HEAD`: no non-Python file),
so there is no non-Python proof to give. `helpcheck.py a9b8e914e3` over the same files: "same" for each (the part
argparse reads is unchanged in all ten files that read one; `owner_copy_io.py` and `sanitized_head_transcript.py`
read none).

Tests, each run at most 20 files, `-n 2`, `-m "not arc_close"`, in a 4 GB scope, one at a time, on committed code
with no edit during any run. The list is `scripts/affected_tests.py --base a9b8e914e3` (run under `env -i` with an
empty home and config dir), plus the tests that import or load a touched script through another
(`test_ad_memory_fold.py`, `test_probe_router_copy_counts.py`, `test_check_credit_report.py`,
`test_check_credit_activation.py`, `test_ad_surprise_kl_script.py`, `test_offline_policy_readiness_script.py`,
`test_reveal_adjudication_stored_script.py`), the tests that scan `scripts/` source (`test_coordinated_migrations.py`,
`test_version_floor.py`, `test_sqlite_file_copies.py`), `test_cli_help_snapshot.py`, `test_public_tip_guards.py` and
`test_ux_walk_harness.py`:

- `test_affected_tests.py`, `test_probe_router_report.py`, `test_reader_dialogue.py`, `test_refactor_measures.py`,
  `test_s0_landing.py`, `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_table_review.py`,
  `test_test_layout.py`, `test_vault_report.py`, `test_ad_memory_fold.py`, `test_probe_router_copy_counts.py`,
  `test_check_credit_report.py`, `test_check_credit_activation.py`, `test_ad_surprise_kl_script.py`,
  `test_offline_policy_readiness_script.py`, `test_reveal_adjudication_stored_script.py`,
  `test_cli_help_snapshot.py`, `test_public_tip_guards.py`, `test_coordinated_migrations.py`: "284 passed in 95.47s
  (0:01:35)";
- `test_version_floor.py`, `test_ux_walk_harness.py`: "121 passed, 2 skipped in 10.26s";
- `ruff check` on each group's files: "All checks passed!"; `lint-imports --no-cache`: "Contracts: 56 kept, 0
  broken."

The tooling (`helpcheck.py`, `reflow.py`, `commit.sh`, `tally.py`, the edit specs, the block listings and the test
logs) is in `~/.cache/learnloop-csweep/n/`.

## Wave O

Scope: the first batch of `tests/`, at base `6a6069e386`: the suite's root modules (`conftest.py`, `helpers.py`)
and then the shared helper modules (`*_helpers.py`) in alphabetical order, from `active_errors_overlay_helpers.py`
to `hint_outcome_helpers.py` (172 files, every one read; 153 edited). No `test_*.py` file was reached. One commit
per group of modules. The method and proofs are wave N's (tooling copied to `~/.cache/learnloop-csweep/o/`, base
moved to `6a6069e386`), with these changes for tests:

- no name changed: test files, helper modules, functions, fixtures, classes, markers and parametrize ids keep their
  names even when they carry a stage id (`ad1_fix_round4_helpers.py`, `_protect_r11`, `_f2_belief_from_a_renamed_topic`,
  the `fg1_*` journey cases), because node ids seed pinned draws and ledgers and docs cite them. Only comments and
  docstrings changed;
- before any edit, every way a test reads another file's text was looked for. `conftest.py` registers the helper
  modules for assert rewriting by file name only; `tests/test_notes_never_read.py` reads every `tests/*.py` for two
  tokens (`install_fake_tend`, `LEARNLOOP_NOTES_TEND`), which no rewrite names; `tests/test_sqlite_file_copies.py`
  counts copy calls in code lines; the structure ratchets' stage-comment count (`scripts/refactor_measures.py`) reads
  `src/` only, and `tests/test_test_layout.py` reads imports. No other test or script names a touched helper by
  path, hashes one or counts its lines. `show.py` (new) flagged any file using `__file__`, `getsource`, `__doc__`,
  `BaseModel`, `TypedDict` or `model_json_schema`; the four hits (`ad_coupling_off_golden_helpers`,
  `difficulty_replay_helpers`, `facet_authority_helpers`, `figure_label_wording_helpers`) are path lookups, and no
  touched helper defines a model whose docstring reaches a schema;
- data strings were scanned separately (`strscan.py`, `strscan2.py`: string literals that are not docstrings, for
  round, review, verify, ruling, spec and stage-id patterns); none in the 172 files carries provenance;
- there is no schema dump or sidecar manifest to compare for `tests/`; the proof (`proof.py`, unchanged) stands in.

### The whole directory, scanned

At the base, by `blocks.py`'s rule (as in waves I to N; `scanall.py`, new), over every tracked Python file under
`tests/`:

| | Files | Files flagged | Flagged blocks |
|---|---|---|---|
| modules without the `test_` prefix (helpers, fakes, fixtures, `conftest.py`) | 553 | 500 | 1,062 |
| `test_*.py` | 1,792 | 1,582 | 9,244 |
| all | 2,345 | 2,082 | 10,306 |

Most helper modules carry one boilerplate block: their module docstring ends "kept here because a test file never
imports another (``tests/test_test_layout.py``; refactor step T1)". 374 files named the step at the base (372
modules without the `test_` prefix, 2 test files whose comments name it differently); this wave removed it from the
134 handled modules that carried it, so 238 modules beyond the stop point and the two test files still name it. Here
it was one mechanical replacement, done inside each file's own reading.

### Files touched

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `conftest.py`, `helpers.py` | 2 | 2 | 58 | 35 | 23 |
| helpers `active_errors_overlay` to `exercise_authoring` | 108 | 92 | 215 | 176 | 39 |
| helpers `facet_authority` to `hint_outcome` | 62 | 59 | 100 | 73 | 27 |
| all | 172 | 153 | 373 | 284 | 89 |

Of those, `ad23_contract_helpers.py` alone had 62 flagged blocks (55 rewritten or deleted, 7 kept). "Kept" means the
block's exact text is still in the file. Most kept blocks are `# noqa` directives, version tags beside their
behaviour, the vault's owner and the algorithm predecessor and successor. The 19 files read and not edited:
`ad_interface`, `assessment_hold`, `attempt_application_order_migration`, `attempt_facts`,
`attempt_lifecycle_inputs_migration`, `attempt_predicate`, `boundary_debts_migration`, `check_credit`,
`check_credit_report`, `check_door`, `compare_contract`, `diagnosis_identity`, `display_accounting`,
`drop_dead_table_remainder_migration`, `evidence_order_migration`, `evidence_shadow`, `generated_content`,
`grade_application_golden` and `grade_curves_migration` (each `*_helpers.py`).

### What the ids named

In `conftest.py` the model-route switches were headed by the stage that added each route ("Adaptive hints H1",
"Reader workbench RW2b", "Deliverable curriculum C0a", "Local retrieval P2", "Reader RW5d P5", "Router R2b (mvp-0.24,
the template's version)", "Tier 1 (mvp-0.22, ...)"); they now name the feature alone. "router speed stage 2's
landing ruling R4" became the reason it carried (a PRAGMA with an argument run during a checkout closes a pooled
connection at release); "(Codex review of S0, F6)", "(refactor C4)" and "F8 of the coordinated-migration verify"
went; "the AD3 reading test" is `test_ad3_reading.py`. In `helpers.py`, "(FR3-23)" (twice), "(KM2)", "(D6 part 2)",
"Plan-first transport T1", "Probe redesign §9" and "(§6.4)" went; "so D2b/D7 can find it when that tag's code goes"
is "so a search finds it"; "(D7 removes it with its off-branch)" says the test goes with the switch; the old basic
vault's docstring says what the old tag is (an empty facet registry, from before an item's evidence facets had to be
registry entries) instead of which step moved it; "RO5's randomized cold check ... serves the predecessor exactly" is
"serves the plan as it is without the arm"; the "Learner field F2 (Slice A Phase 6)" banner names the placement vault.

`ad23_contract_helpers.py`, the AD differential contract, named each builder for the fix round or review round that
asked for it ("Fix round 11's protected material (the classes the round-10 verify named)", "Review round 3's", "Fix
round 14's", ...) and cited verify findings (`F20` to `F47`), rulings (`R2`), "Option B (round 8)" and "the AD23
redesign, E2". Each builder's docstring now says what material it adds (the exposure, reveal, selection and
grounding classes; a tutor exchange's recorded context and a dose draw's origin; material only an answer's frozen
contract names; answers to a revision nothing saved; a canonical note, the daily passage slot and a reading tie), and
"Option B" became what it is: a reading that holds withheld blocks is absent for AD. "(round 9's recorded boundary,
kept by the round-10 verify's judgment (c) and the round-11 ruling R2)", "(arc B fix 3)" and "(refactor B8)" went;
the "fail-before run" branch is "a commit without the view's reader". "The owner's defaults ... (decided
2026-10-18)" are the defaults.

Elsewhere: `ad_coupling_off_golden_helpers.py` lost "the plan review's C5", "(owner 2026-12-08)" and the modelling
paper's observation numbers, and says "the code from before coupling" where it said "before the landing" (the base
commits stay: they are the trees the golden was computed on); `canonical_facet_helpers.py` lost "KM2b" twice and its
"used to seed" became why a test cannot seed the legacy table; `causal_p2_acceptance_helpers.py` lost §4.3, §5.6 and
§10, and its "used to have exactly one writer ... now persists it" comment states the invariant under test;
`certain_grade_helpers.py` lost "(refactor D5)"; `claim_card_helpers.py` "EP1" and "the Slice 1 diagnosis vault";
`companion_rd3a_helpers.py` and `desk_helpers.py` spec sections; `curriculum_c1_plan_follows_path_helpers.py` "DL1
§6.10", "RW7b's own path" (the reading guide's) and "C0a's coverage and C0b's judge" (the coverage judge and the
deliverable path judge); `curriculum_c2b_past_papers_helpers.py` "C3's exam-scope vault" (now
`build_exam_scope_vault`); `daily_plan_build_helpers.py` and `facet_identity_actions_helpers.py` dated owner
decisions (facet locks: "facets carry no locks"); `data_capture_a2_measurement_helpers.py` "R2b" and "RO4";
`diagnosis_input_provenance_helpers.py` "The final verify's two reopened findings: F2 ..., F3 ..." and "F2's/F3's
reproduction" (now the two inputs a capture can miss), "Q10" and "The M1 fake"; `diagnosis_journey_helpers.py` "G2"
and "FG1's hard refusals" (the follow-up door's); `difficulty_replay_helpers.py` "H2", "H3" and "router R2a";
`drop_dead_tables_migration_helpers.py` "refactor step J2"; `due_queue_helpers.py` "DL2's intent vault" and "FG1
§4.2"; `epp_receipt_repairs_helpers.py` "pre-SR-3" and two Codex review F2 references; `epp_repeat_helpers.py` and
`epp_snapshot_helpers.py` "EPp, its second part" and "this part"; `exam_protection_review_helpers.py` "owner decision
C3" and "D2a"; `facet_identity_ingest_helpers.py` "Review F2's strict lock policy"; `figure_build_golden_helpers.py`
"strategy K10.4" and "a structure step" (a restructuring); `figure_offers_helpers.py` "RW4e"/"RW4a" and "Codex
review F3"; `followup_*_helpers.py` "step 5", "FG1", "FG1c" and "RO1's successor" (the interval factor's tag);
`followups_nov2_help_fold_helpers.py` "Codex review F1"; `forecast_receipts_helpers.py` "router R2a";
`goal_lens_helpers.py` "RD6" and "curriculum C0b"; `held_grade_evidence_helpers.py` "review F1's supersession";
`help_assist_figures_migration_helpers.py` "Codex review F7/F9"; `hint_h2b_review_helpers.py` "ruling R1";
`ad1_migration_helpers.py` "(Codex review F4)" and "(fix round 4, V5)"; `apply_intents_conflicted_migration_helpers.py`
"refactor K3.5's"; `apply_write_ahead_helpers.py` "(KM2)"; `active_errors_overlay_helpers.py` "The M1 fake".

### Stale claims fixed

- `canonical_facet_helpers.py`: tests "used to seed the legacy per-LO table directly; on a head vault ... the KM2b
  guard refuses the write" now says a test cannot seed that table on a head vault, and why.
- `facet_identity_actions_helpers.py`: "probe episodes from the first sync, which used to lock them; facet locks were
  removed (owner, 2026-10-12)" now says facets carry no locks. The comment on the surface groups that "used to lock
  SHARED (knowledge model §3.4)" now says what the test holds: history a merge must not refuse.

### What was kept, and why

- `# noqa` directives; ADR-017 and ADR-019; version tags beside their behaviour (`mvp-0.59`, `mvp-0.65`, `mvp-0.66`,
  `mvp-0.67`, `mvp-0.7`, `mvp-0.17`, `mvp-0.18`, `mvp-0.42`, `mvp-0.72`, `mvp-0.74/0.75`, `mvp-0.83`), migration
  numbers stating a schema fact (204, 232, 255) and floor terms ("the second version floor rewrote it once").
- The vault's owner ("the owner's source-set edit", "a textbook chapter the owner split", "the owner's confirm",
  "the owner's point adjudication", "an owner's history", "one owner's vault"); the algorithm predecessor and
  successor (the tags a test is built at).
- `diagnosis_journey_helpers.py:46-49`: "(tests/test_config_digests_are_provenance.py; ledger H6-2)", a ledger row
  pointer beside the test that holds it; ledger ids are live pointers the ledgers' own tests check.
- `diagnosis_input_provenance_helpers.py`: "C4 receipt", "C4 child" and "C4 history": the product's own name for
  that receipt (`db/stores/write_provenance.py`'s `GRADING_UNRECORDED` says "no C4 receipt"), not provenance here.
- Pointers to records and trees: `conftest.py`'s `docs/reviews/test-suite-audit.md`, the golden's base commits
  `65837ad0f5` and `a57dfd0cf7`, the placement oracle's `f44283f88e`.
- `figure_offers_helpers.py:17` "ext_prob's §5.4": a section of the fixture's own source text.
- `attempt_predicate_helpers.py`'s "verbatim copies of the readers' expressions before they moved": the copies are
  the subject (an AST identity against the moved kernels).
- `difficulty_replay_helpers.py`: the module is named for a replay retired with the label; its docstring says so,
  since the name would otherwise mislead.
- `test_*.py` files and helper modules named for a stage (`ad1_fix_round4_helpers.py`, `followups_batch6_*`,
  `hint_h2a_review_round2_helpers.py`, ...) and the module docstrings that cite them by file name.

### Data strings left for the follow-up

None in the 172 files handled: `strscan.py` and `strscan2.py` found only domain strings (an SQL column `spec_version`,
a `verify` value, a book section `§1`, "the incumbent's FSRS review" and `review` statuses).

### Where wave O stopped

Last file fully handled: `tests/hint_outcome_helpers.py` (line 172 of `~/.cache/learnloop-csweep/o/order.list`).
The next wave resumes at `tests/hint_service_helpers.py`. Left: 381 more modules without the `test_` prefix (the
rest of `*_helpers.py`, then `*_fakes.py`, then the other modules; `order.list` lists `test_e0_paid_fakes.py` among
the fakes by its suffix, but it is a test file) with 343 flagged files and 694 flagged blocks, and then every
`test_*.py` (1,582 flagged files, 9,244 flagged blocks). Commits: `7feda7ce11` conftest and helpers, `ef00d767dc`
helpers a to e, `4a33b1ceb0` helpers f to h, then this record. No vault note was regenerated (the landing does that).

Proof (`python3 proof.py 6a6069e386` over every changed file, after the third commit):

    proof: 153/153 files comment/docstring-only vs 6a6069e386

The only files changed are those 153 `.py` files (`git diff --name-only 6a6069e386 HEAD` lists no other file before
this record).

Tests, each run at most 20 files, `-n 2`, `-m "not arc_close"`, in a 4 GB scope (`MemoryMax=4G`,
`MemorySwapMax=1G`), one at a time (`runseq.sh`), on committed code with no edit during any run. No `test_*.py` was
edited, so there is no sample of edited test files; the runs are the tests that read other files' text, the three
tests run alone, and the two largest consumers (by lines) of each edited helper module (`consumers.list`, 209 files;
`conftest.py` reaches every test, so any of them exercises it):

- `test_test_layout.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_sqlite_file_copies.py`,
  `test_notes_never_read.py`, `test_affected_tests.py`, `test_cli_help_snapshot.py`,
  `test_config_digests_are_provenance.py`: "74 passed in 73.87s (0:01:13)";
- `test_architecture.py` alone: "18 passed in 27.11s"; `test_identity_pins.py` alone: "376 passed in 17.48s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 24.56s";
- the consumers, in eleven runs of at most 20 files: "386 passed in 85.17s (0:01:25)"; "385 passed, 16 warnings in
  96.54s (0:01:36)" (the warnings are `multiprocessing`'s fork-with-threads `DeprecationWarning` in
  `test_apply_recovery.py`); "296 passed, 3 skipped, 1 xfailed in 75.92s (0:01:15)"; "546 passed, 1 xfailed in
  117.71s (0:01:57)"; "585 passed, 3 skipped in 90.95s (0:01:30)"; "476 passed in 92.10s (0:01:32)"; "421 passed, 6
  skipped in 62.69s (0:01:02)"; "395 passed in 99.00s (0:01:39)"; "609 passed in 105.18s (0:01:45)"; "556 passed, 5
  skipped in 86.34s (0:01:26)"; "349 passed in 32.03s";
- in all, 5,481 passed, 17 skipped, 2 xfailed, nothing failed; `ruff check`: "All checks passed!"; `lint-imports
  --no-cache`: "Contracts: 56 kept, 0 broken."

### Slips, and how they were caught

- The first commit's message file was given by a relative path that `commit.sh` (which changes directory) could not
  read; the commit failed after the proof and ruff had passed and the two files were staged, and was made again with
  an absolute path. Nothing else was staged.
- A rewrite in `conftest.py` and one in `ad23_contract_helpers.py` left lines over 120 characters; the length check
  on added lines caught them and they were rewrapped before the proof ran. A rewrap in
  `ad_coupling_off_golden_helpers.py` split the `--write` command across two lines; seen in the output and put back
  on one line.
- While setting up the run lists, a command began with `rm -f *` in what was meant to be a new, empty directory of
  the cache; the harness's safety check refused it and nothing was removed (the directory did not yet exist). The
  lists were made without it.
- No code or data string changed in any commit: the proof held each time.

The tooling (`scanall.py`, `show.py`, `pre.py`, `extra.py`, `strscan.py`, the batch edit scripts under `specs/`,
`commit.sh`, `tally.py`, `runseq.sh`, the run lists and logs) is in `~/.cache/learnloop-csweep/o/`.

## Wave P

Scope: the rest of the modules without the `test_` prefix under `tests/`, at base `eff9435992` (wave O's record, on
the same branch): first the step id every helper module's docstring carried, removed everywhere in one mechanical
commit, then the modules from `hint_service_helpers.py` to the end of the non-test list (`order.list` lines 173 to
554 less `test_e0_paid_fakes.py`, which is a test file: 381 files, every one read; 320 edited, 143 of them beyond the
boilerplate). No `test_*.py` was swept beyond the boilerplate's wording in two of them. The method, the proofs and
the decisions are wave O's (tooling copied to `~/.cache/learnloop-csweep/p/`, base moved to `eff9435992`):

- no name changed (files, functions, fixtures, classes, markers, constants such as `M2_ALLOWED`, `V3_ALLOWED`,
  `WB3_ALLOWED`, `RD7A_ADDED_OBJECTS`, `MAIN_FEATURE_TASKS`, `serve_pre_tier1`, `stage_1a_fields`, `pre_fix`);
- before the edits, every touched file's name was looked up in `tests/`, `scripts/` and the desktop's test sources.
  The references are imports, `pytest_plugins`/conftest wiring, path lookups, `scripts/affected_tests.py`'s list of
  files that select every test (`connection_reuse.py`), `test_sqlite_file_copies.py`'s audited copy calls (code
  lines), the base-sequence scripts that two tests copy into a base tree and run (their docstrings and comments do
  not affect the run), and the generated corpora (`figure*Corpus.json`, `sketch*Corpus.json`), which hold data
  strings these commits did not touch. No test or script hashes a touched module's text or counts its comment lines;
  `test_connection_reuse.py` reads `src/` files only;
- data strings were scanned again (`strscan.py`, `strscan2.py`); the ones that carry provenance are listed below and
  left.

### The boilerplate

`a9d4361527`: 235 helper modules ended their docstring "...(``tests/test_test_layout.py``; refactor step T1)"; the
clause went and the parenthesis stays. Five places worded it differently: the section-completion migration helpers
(wrapped onto a second line), the two rw2b base-sequence scripts' fallback import ("from before refactor step T1" is
now what the base tree holds: StuckFake still in `test_stuck_prompt`), `test_affected_tests.py` ("both through helper
modules since refactor step T1": both reach it through helper modules) and `test_test_layout.py` (its own "(refactor
step T1)" and "before T1": "when test files still imported one another"). 240 files, 248 lines.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=eff9435992`):

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| helpers `hint_service` to `quick_check` | 116 | 87 | 199 | 137 | 62 |
| helpers `re0_capture` to `writer_fence_migration` | 192 | 179 | 292 | 244 | 48 |
| fakes (`ad23_fakes` to `workbench_help_fakes`) | 33 | 20 | 86 | 62 | 24 |
| the other modules (`ad_reachable_reads` to `voi_restore_scenarios`) | 40 | 34 | 112 | 71 | 41 |
| all | 381 | 320 | 689 | 514 | 175 |

"Edited" counts the boilerplate commit too: 177 files changed only there, 143 in the sweep commits. Of the 689
flagged blocks, 236 were the boilerplate; of the 453 left, 53 are `# noqa` directives. The 61 files read and not
edited are listed in `~/.cache/learnloop-csweep/p/unedited.list` (among them `chatgpt_plan_fakes`, `e1_fakes`,
`facet_identity_fakes`, `below_floor_upgrades`, `session_tmp`, `tui_helpers`, `part_read_helpers`,
`modelling_findings_helpers`, `next_practice_helpers` and the probe router helpers): their flagged blocks are
directives, version tags, the owner's vaults and copies, record pointers, measurements or reasons already.

### What the ids named

- Stage ids that stood for a feature now name it: FG1 (the follow-up workflow, the follow-up author, the follow-up
  serve identity), RW4a/RW4b/RW4e (the library ask, the exercise finder's job RPCs, the roles request), RW5a-RW5d
  (the figure grammar, the panels, the book math, the sketch and rich tiers), RW1a (the inquiry event envelope),
  RW2c (the help switches, `SWITCHES`), RW7a (reading paths), RW6a (the Reader recap), H1/H2a (the approach-map
  builders, the adaptive hint writer), DL1/DL2 (the daily plan, the intent control), AD1/AD2/AD3 (the adaptive
  difficulty tests), C0a/C0b/C1/C2/C3 (the coverage vault, the deliverable vault, the curriculum's refresh, the
  linked notes, the exam-scope vault), T6 (the source-retrieval vault), TE1/TE1b/TE2/TE6/TE8a (the teacher vault,
  lesson suggestions, older lesson briefs, generated delayed checks, open lessons), RO0-RO6 (migrations by number,
  the randomized checks, the stop coin, the router mixture), KM3 (the projection readers), PF-c (the final-answer
  check), UX-11 (the earlier web reader, `html` version 2), "Tier 1" (mvp-0.22, the Decider's authority), "M1 fake"
  (`ReviewFakeClient`, as wave O named it).
- Migration helpers name the migration by number and file (`279_...`, `282_...`, `283_...`, 243, 244, 246, and
  271, "the follow-on fix", whose migration is named `reader_workbench_inline_checks_fix`).
- Review, verify and fix-round references went (F1 to F18, "F4 round 3", "the verify's item 4", "finding 10",
  "Astra, finding 1", "review 3, m5", rulings R1, R2, R4, R8, R14), as did spec sections (the Reader workbench
  tables' section, the lesson input table's, the deliverable curriculum's, the show-me figures spec's), gate ids
  (G1 to G51, G-SM9 to G-SM13, G-C1 to G-C3, the project-understanding G2/G3, which are now stated as the
  guarantees), dated owner decisions, "re-plan 2026-10-22", "the Nov 8 trace", "Oct 27 flake" (now the measured
  reason: ~900 jobs at load ~17 outlast a 60 s join), "the orchestrator" and the refactor steps and arcs (K0, K10.4,
  K10.11, T3, C4, D2a, D3, D4-D7, A6, "arc C close", "router speed stage 2").
- The rule-code banners in `why_cases_helpers.py` cite the rule itself (a core returns its record) for "refactor rule
  L6"; `rospeed_ad_link_helpers.py`'s "the landing's link" is the link "as at 516db1d862", the tree its old code is
  copied from.

### Stale claims fixed

- `simulation_helpers.py`: "`learnloop init` now defaults new vaults to mvp-0.8" (the init tag has long moved on) now
  says from mvp-0.8, and so at the tag init writes, the certainty is recomputed fresh.
- `sketch_fixtures.py`: "The sidecar used to send -0.0 as "-0.0"" is now the hazard the program tests: were the
  sidecar to send it so while the desktop sends 0, the hosts would draw different radii.
- `successor_switches.py`: "D7 removes these switches" and "refactor D4-D6 removed the tag halves" now say the gates
  have no tag half, and what happens to a test when one of these switches is removed.
- `owner_vaults.py`: "Storage S0 took the owner's vaults out" and "S3's synthetic builders bring ... back" now state
  the arrangement (the vaults are not in the repository; synthetic builders give the default-lane coverage).

### What was kept, and why

- `# noqa` directives (53 blocks), including the explanation after one: `library_ask_fixtures.py:38` "re-exported for
  the RW4a tests" is part of a directive and left.
- Identity pin site ids (`C3`, `C3b`, `C3m`, `C4`, `C5`, `A20`): the pins' registry names them;
  `identity_pins_helpers.py` keeps "the sweep's schema-keyed sites (A20)".
- Names the code itself uses: the E0 and E1 experiments, the M1 review run (`write_m1_run`), the `b1_writer` route,
  "C4 history", "C2 verifier observations" and the Phase-C receipt (`db/stores/grading.py`), the exam-material rule
  numbers (`exam_material` rule 4), the `PF` command, rung `H3`, "Codex" as a provider route.
- Ledger row pointers (`G6-P8`, `D-19`, `D-13`) and record pointers under `docs/reviews/` (`refactor-k0.md`,
  `refactor-t3.md`, `refactor-a6.md`, `refactor-d4.md`, `refactor-floor-2-design.md` §5, `test-suite-audit.md`,
  `phone-v2-v2-today-plan.md`, the modelling-paper triage).
- Commit hashes that identify a tree a pin, golden or script runs against (`1a33bb5db3`, `516db1d862`, `a12ba5ba9`,
  `22023ab4`, `1b094b73`, `7d4c5f4ce`, `7e7bdff1b`).
- The access dates beside external API docs (`chatgpt_plan_fakes.py`: "re-read 2026-10-12", "2026-10-15";
  `e0_fakes.py`: "read 2026-10-23"): they date the external contract the fake copies, not a change here.
- Version tags beside their behaviour, the floor terms, the algorithm predecessor and successor, the vault's owner
  and the owner lane, a book's own section (`§5.4`), and `why_real_cases_helpers.py`'s "case 1 happened on Nov 7,
  cases 2-4 on Nov 8" (when the copied events end, which a copy must reach past).

### Where I was unsure

- `packet_route_helpers.py`: "the R2 block boundary, the R2 follow-up's restraint" is kept: the router code logs its
  generations as "router R2a/R2c", so R2 reads as the product's name for that router; a follow-up may name it
  otherwise.
- `split_live_helpers.py:112` "(S4-valid)" is kept: no S4 in the diagnosis code or the module said what it meant.
- `reader_rw6b_p2_landing_helpers.py`: "(so part 1 leaves it)" was dropped from the digest row's docstring; the
  row's role ("planned with no checks", waiting for its narrative) stays.
- `teacher_te1b_migration_helpers.py`: "one that allows RO0's fill (landing ruling R1)" is now "one that allows its
  own fill" (243's).
- `connection_reuse.py`: "due at each refactor arc's close" is now "which is not part of every gate"; the cadence is
  the owner's to restate if wanted.
- `ro6_landing_helpers.py` has no consumer in `tests/` (only its boilerplate changed).

### Data strings left for the follow-up

- `identity_pins_helpers.py`: the registry's site ids and reasons `"TE5"` (1385), `"RO6 generator key ..."` (1823),
  `"an RO6 generator change point ..."` (1827), `"EP0t"` and "(evidence packets EP0t, §7.7.4)" (1870), "(evidence
  packets EPp, §7.7.2)" (1878), "(evidence packets EPp, §7.7.3 item 1)" (1887), `"RD8a"` (1900), `"RD10"` (1906),
  "(sweep §1A A13-A15 ...)" (2243), "(sweep §1D)" (2269, 2287, 2312, 2317). Site ids name goldens; changing one
  moves `tests/goldens/identities.toml`.
- `teacher_te1b_suggestions_helpers.py:64`: the assertion message "TE1b made a network call".
- `figure_property_corpus.py:220`: the corpus note "... The parity contract (fix round 3)." (written into
  `figurePropertyCorpus.json`).
- `sketch_parity_corpus.py:84` and `sketch_scene_corpus.py:86`: the corpus notes "RW5d P2 parity corpus (G-SM9) ..."
  and "RW5d P2 shared validator corpus ..." (written into the two sketch corpora).
- `owner_vaults.py:52`: the skip reason "... (spec_storage_sync_v1 §7.2)".
- `ro2_history_protection_helpers.py:12`: the sentinel `SENTINEL-HELD-OUT-RO2` (a planted value; harmless).

### Proof and tests

Proof (`python3 proof.py eff9435992` over every changed file, after the fifth commit):

    proof: 322/322 files comment/docstring-only vs eff9435992

The only files changed are those 322 `.py` files (240 in the boilerplate commit, 143 in the sweep commits, 61 in
both). Tests, each run at most 20 files, `-n 2`, `-m "not arc_close"`, in a 4 GB scope (`MemoryMax=4G`,
`MemorySwapMax=1G`), one at a time (`runseq.sh`), on committed code with no edit during any run. The consumers are a
greedy cover of the 320 edited modules without the `test_` prefix (`cover.py`: the test file that imports the most
uncovered modules, the larger first; 137 files), plus the tests that run or read a module without importing it (the
base-sequence scripts, the figure and sketch corpora, `katex_meaning.py`, `sketch_fixtures.py`): 142 files in eight
runs (`consumers.list`). `conftest.py` reaches every test, so any run exercises `thread_guard.py`,
`background_owners.py`, `connection_reuse.py`, `pinned_draws.py` and `session_tmp.py`; `ro6_landing_helpers.py` has no
consumer.

- `test_test_layout.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_sqlite_file_copies.py`,
  `test_notes_never_read.py`, `test_affected_tests.py`, `test_cli_help_snapshot.py`,
  `test_config_digests_are_provenance.py`: "74 passed in 72.91s (0:01:12)";
- `test_architecture.py` alone: "18 passed in 27.20s"; `test_identity_pins.py` alone: "376 passed in 17.40s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 23.80s";
- the consumers: "541 passed, 5 skipped, 1 warning in 170.07s (0:02:50)"; "485 passed, 1 skipped, 2 warnings in
  137.58s (0:02:17)"; "385 passed in 65.32s (0:01:05)"; "738 passed in 119.51s (0:01:59)"; "1061 passed in 163.33s
  (0:02:43)"; "381 passed, 1 skipped in 160.69s (0:02:40)"; "210 passed, 1 skipped in 50.83s"; "271 passed, 1
  skipped in 52.95s" (the warnings are `multiprocessing`'s and `os.fork`'s fork-with-threads `DeprecationWarning`);
- in all, 4,549 passed, 9 skipped, nothing failed; `ruff check`: "All checks passed!"; `lint-imports --no-cache`:
  "Contracts: 56 kept, 0 broken."

### Slips, and how they were caught

- A reflow in `voi_restore_scenarios.py` was given a range one line too long and pulled the module docstring's
  closing quotes onto its last text line; the proof passes such a change (it is docstring text), so it was caught
  by reading the reflow's output and put back, and a check over the whole diff for a closing-quote line removed or
  added found no other.
- Several rewrites went past 120 characters (in `ih2_lessons_compete_helpers.py`, `sim_probe_validation_helpers.py`,
  `teacher_te6_helpers.py`, `background_owners.py`, `exam_scope_fixtures.py` and others); the length check on added
  lines caught them and they were rewrapped before the proof ran.
- The first message of the fifth commit credited it with the access-dated API docs, which are in the fakes; the
  message was amended before anything else was committed.
- No code or data string changed in any commit: the proof held each time.

### Where wave P stopped

All 381 modules without the `test_` prefix are handled: the last file is `tests/voi_restore_scenarios.py` (line 554
of `~/.cache/learnloop-csweep/o/order.list`). Left: every `test_*.py` (1,582 flagged files, 9,244 flagged blocks at
wave O's count; the boilerplate commit changed two of them), and `test_e0_paid_fakes.py` among them. Commits:
`a9d4361527` the boilerplate, `e5a153de73` helpers h to p, `d4dfce28c4` helpers r to w, `1abdaae392` the fakes,
`8677d28d58` the other modules, then this record. No vault note was regenerated (the landing does that).

The tooling (`cover.py`, `kept.py`, the batch edit scripts under `specs/`, `commit.sh`, `tally.py` with `BASE`,
`runseq.sh`, the run lists and logs) is in `~/.cache/learnloop-csweep/p/`.

## Wave Q

Scope: the first batch of `apps/`, at base `6fdd5f05b0`, in the order set for it: the phone app
`apps/learnloop-mobile/` whole (its tests included), then the desktop shell's Rust (`apps/learnloop-tauri/src-tauri/`),
then the desktop frontend's non-test files directory by directory: `src/` itself, `src/api/` (its four tests too, a
trivially few), and `src/app/`. 173 files read, 136 edited. The Python tooling of the earlier waves does not read
TypeScript, Rust or CSS, so wave Q has its own (`~/.cache/learnloop-csweep/q/`):

- `tscomments.cjs` finds every comment of a `.ts`/`.tsx`/`.js`/`.mjs` file with the TypeScript compiler the desktop
  app pins (5.9.3, from `apps/learnloop-tauri/node_modules`): the leading and trailing comment ranges of every token,
  JSX text skipped, so a `//` inside JSX text or a string never counts. Cross-checked: every line that starts with
  `//` or `/*` in the 1,078 files lies inside a found comment. `other.py` does the same for Rust (`//`, `///`, `//!`,
  nested `/* */`, outside string, raw-string, byte-string and char literals), CSS (`/* */` outside strings) and HTML
  (`<!-- -->`).
- `scan.py` groups comments into blocks (a `/* */` comment, a trailing `//` comment, or a run of whole-line `//`
  comments on adjacent lines) and flags them with the earlier waves' patterns plus `owner bug`, `ux_*_v1` spec names
  and every month name. `hard.py` shows the blocks whose matches are not only soft words (follow-up, owner, review,
  ledger, `§` alone); `soft.py` shows blocks with history words (used to, no longer, stage, walk, audit, fix, round,
  landing, now) for a second read.
- `auto.py` proposed the two mechanical shapes only (a parenthetical made of provenance alone, deleted; a leading
  provenance label before a colon, deleted and the next letter capitalised unless it is code), as a spec that
  `apply.py` applies all or nothing; every proposed hunk was read in the diff, and everything else was written by
  hand. `apply.py` refuses a replacement that does not match exactly once and an added line over 120 characters (100
  in Rust) unless the line it replaces was already longer.

### The whole of `apps/`, scanned

At the base, every tracked source file under `apps/` (`.ts`, `.tsx`, `.rs`, `.js`, `.mjs`, `.css`, `.html`; "test" is
`*.test.ts(x)`; `tauri/other` is the desktop app's configs, harness, sketch frame and sketch-engine scripts):

| app | kind | files | files flagged | comment blocks | flagged blocks |
|---|---|---|---|---|---|
| mobile | css | 1 | 1 | 31 | 1 |
| mobile | html | 1 | 0 | 0 | 0 |
| mobile | js | 1 | 1 | 10 | 5 |
| mobile | mjs | 2 | 1 | 3 | 2 |
| mobile | test | 50 | 42 | 219 | 99 |
| mobile | ts | 25 | 20 | 209 | 112 |
| mobile | tsx | 30 | 30 | 363 | 172 |
| tauri/other | html | 3 | 1 | 1 | 1 |
| tauri/other | js | 2 | 0 | 0 | 0 |
| tauri/other | mjs | 5 | 3 | 9 | 3 |
| tauri/other | ts | 7 | 0 | 12 | 0 |
| tauri/src | css | 10 | 8 | 196 | 55 |
| tauri/src | html | 4 | 0 | 8 | 0 |
| tauri/src | test | 476 | 409 | 3,088 | 997 |
| tauri/src | ts | 218 | 185 | 5,022 | 1,640 |
| tauri/src | tsx | 262 | 232 | 4,798 | 1,776 |
| tauri/src-tauri | rs | 7 | 5 | 159 | 82 |
| all | | 1,104 | 938 | 14,128 | 4,945 |

Not counted: `sketch-engine/sketch_engine.c` and `sketch-engine/build.py` (other kinds; neither wave N nor this one
reached them), `katex.min.js` and `sketch-engine/markdown/page-markdown.js` (a vendored and a built bundle: 0 comments
found, nothing to touch).

### Files touched

At the base, by the tally's rule (a block is kept when its exact text is still in the file):

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| the phone app (whole, tests included) | 110 | 90 | 391 | 369 | 22 |
| the desktop shell's Rust | 7 | 4 | 82 | 78 | 4 |
| desktop `src/` root files and `src/api/` | 18 | 10 | 689 | 636 | 53 |
| desktop `src/app/` (non-test) | 38 | 32 | 267 | 249 | 18 |
| all | 173 | 136 | 1,429 | 1,332 | 97 |

`dto.ts` alone had 565 flagged blocks (12,051 lines; 518 rewritten or deleted), `client.ts` 106 (102). Read and not
edited: the phone's `index.html`, `styles.css` (its one flagged block is the voices' `§` glyph; its `/* theme:… */ …
/* end */` markers are read by `theme.test.ts`), `phoneMethods.ts` (generated) and 17 files whose comments carry no
provenance (`vitest.config.mjs`, `test/nodeShims.d.ts`, `test/setup.ts`, `util/attemptType.ts`, `util/ulid.ts`,
`util/useVisibleInterval.ts` and 11 tests, some of them with provenance in their test names only); `build.rs`,
`errors.rs` and `vault_watcher.rs`; `main.tsx`, `queueEvents.ts`,
`capture.ts`, `queryTags.ts`, `readGeneration.ts`, `sourceKinds.ts` (generated) and two api tests; six `src/app` files
(`aiOk`, `checkHandoff`, `keyboard`, `nextPractice`, `recentVaults`, `ScreenErrorBoundary`).

### What the ids named

- The phone's stages and decisions: M2a (the phone's practice, "the queue" for Today's list with the plan off), V1 to
  V4 and D1 to D6 (the shell, the shared plan, probes on the phone, the phone Reader), J1 to J16 (the plan, the reveal,
  the held feedback, the router's reasons, the stop offer, the randomized check, an item's own hint), A4 (coming back
  to a grade), F1 to F19 and "UX fix stage 4" (review and audit findings: deleted, or the comment now states the rule
  the finding asked for), UX-2 to UX-162 and the `phone-2`/`phone-r4b` walk numbers, "the owner's case 1/2/3" (the
  waits: Today to the question, Submit to the feedback, a model writing).
- Feature stages everywhere: RW1a to RW7a and RD3 to RD10 (the Reader workbench's inquiry, intent box, cues,
  scratchpad, help, exercise finder, comparisons, figures, recap, cold follow-ups, reading paths; v2's blocks,
  companion, goal band, inline checks, ink, video), CA1 to CA6 (as printed, the Ask panel, compare from anywhere, the
  table by point, also in your books, side by side), RW5d P1 to P5 (show me, the sketch compartment, rich figures,
  figures as help), TE1 to TE3b and LS1b/LS3 (the teacher and lessons), C0a to C5 (the curriculum and linked notes),
  H0 to H3 (adaptive hints), AD1 to AD3 (adaptive difficulty), DL0 to DL2 (the daily loop), FG1/FG1c (the follow-up
  workflow and its marks), IH1 to IH6 (the instruct hand-off), RO0/RO4/RE0 (router objective rows, the active clock),
  KM3/KM3b and B5 (the knowledge model's projections and provenance UI), the measurement spec's A1 to A8 and B2/E2,
  "ING M3" to "M8" (ingestion), "P3 slice 1" to "slice 3" (the Reader's render views, palette and authoring), Slice 1
  and 2 (the asynchronous diagnosis, recurrence), "Plan-first transport T1" and "redesign D" (the OpenRouter offer),
  P1/P2 (the causal overlay and repair orchestration), PF-c (the final-answer check), "Journey B", WB3/WC3 (daily
  adherence, the waiting room).
- Review and process: Codex and re-review findings, "final verify F13", "whole-stage verify <job id>", "orchestrator
  scoped verify, Sol job <id>", fix rounds, rulings (R1, R2, R5, "TE2 landing ruling R2"), "landing (F7)", the
  owner's dated calls ("owner, 2026-12-03", "the owner's Q5 of Dec 6", "owner decision P6"), usability rounds, UX
  phases 1 to 4, spec citations (`spec_*`, `docs/specs/ux_learnloop_v1.md §…`, bare `§x.y`, "Reader §9.3 item 10",
  "router objective §4 row 6") and gate ids (G1, G3, G-SM14, "gate G3").

### Stale claims fixed

- `commands.rs`: the `practice.as_printed` group said "no phone RPC in v1"; the phone's allowlist has the method, so
  the comment says the phone asks the host for it too.
- The phone's `FeedbackParts.tsx`: "The question itself is the desktop's until V3 (D3)"; the phone answers probes now
  (`App.tsx`'s `feedbackNext`), so it says the question opens through Next, or waits for the desktop on a host that
  serves the phone no probes.
- `src/app/shell.ts` and `App.tsx`: "Phase 3 merges the two" and "unchanged until Phase 5 reshapes it" went; the
  comments say what `tabForPlace` does.
- `dto.ts`: "RD7's frontend half" (the desks' check card exists) went; "Facet identity locks were removed" and "(facet
  locks were removed)" now say facets carry no locks, as wave O worded it.
- `useQueueRevisionPoll.ts`: "It replaces Today's own poll" and "Main's only poller was the classic Today" now say
  Today has no poll of its own and the simple shell's Today and Start poll on purpose; "M2a settled whether a phone
  needs R2's hold widened: it does not" is the rule ("a phone needs no wider hold than Today's list"), its record
  pointer kept.
- History that carried a reason became the reason: the query cache exists because screens unmount on every tab
  switch; the item presentation exists because `prompt` alone would serve an error hunt with no work to repair; the
  causal-repair union exists because a raw RemediationError's only form would be a wrong toast; the chrome root
  isolates every control because fixing one menu at a time leaves the rest open.

### What was kept, and why

- Version tags beside their behaviour (`mvp-0.11`, `mvp-0.13`, `mvp-0.14`, `mvp-0.55`, `mvp-0.63` with its record
  `docs/reviews/algorithm-mvp-0.63.md`, `mvp-0.69`), the cache names' `v1`/`v2` (`learnloop-pages-v2`), `Reading Path
  v3` (the desk mode's own label).
- Record pointers under `docs/reviews/` (`ux-waiting.md`, `mobile-m2a.md`, `reader-rw5d-p2-sketch-compartment.md` and
  its `-codex-review.md`, `reader-rw5d-g-sm14-probe.md`, `ux-first-questions-today.md` "step 0", `ux31-…`, `ux43-…`,
  `ux-first-questions-progress.md`, `first-evening-step-4.md`).
- Domain words: the vault's owner and a session's owner, the causal orchestrator, a judge's finding, the Codex SDK and
  a Codex `error_attribution` (a provider route), Tailscale's Serve, "§ the book" (the voices' glyph), a book's
  section in example copy ("finish §5.4 Mixtures").
- `dto.ts:10702` "Set on a TE2 lesson.": the field is named `te2`, so the doc names it as the code does.
- Directives (`eslint-disable-next-line …`, `/// <reference …>`), untouched; the proof compares them.
- Everything in the files whose text something else reads, where an edit would move what it reads: no such case
  arose (see below).

### What reads these files' text

Looked for before editing, and run after: the phone's `contract.test.ts` (method names passed to `call`/`runLong`/
`rpcOnce` in `phone.ts`, also `tests/test_mobile_phone_contract.py`), `plainWords.test.ts` and the desktop's
`learnerText` scans (string literals and JSX text, comments blanked), `desktopImports.test.ts` (import specifiers),
`theme.test.ts` (`styles.css` theme markers and the desktop's palette rules), `sw.test.ts` and `ScreenFrame.test.tsx`
(`sw.js` run as code; the build marker `const BUILD = "dev";` must occur once, so its comment's `"dev"` was left
as it is), `tests/test_mobile_v3_codex_review.py` (`http.ts`'s capability lines); for the desktop,
`tests/test_desktop_rpc_contract.py` and `tests/test_ux_walk_harness.py` (`call(` names in `client.ts`, the handler
list in `main.rs`, `pub async fn` and `passthrough!` in `commands.rs`), `tests/test_figure_view_label_codes.py` and
`windowKinds.test.ts` (unions in `dto.ts`), `tests/test_causal_repair_sidecar_rpcs.py`,
`tests/test_notes_never_read.py`,
`tests/test_architecture.py`'s TS scan, `keymap.test.ts` and `shellChrome.test.ts` (whole lines of every source
file), `retryWiring.test.tsx`, and `classicIsBase.test.ts`, which requires `components/CommandPalette.tsx`'s classic
palette to equal base's text comments included and some classic snippets to stay verbatim (none of those files was
reached). The architecture vault's desktop notes are generated from these sources by the landing script; none was
regenerated here.

### The proof

For every changed `.ts`/`.tsx`/`.js`/`.mjs` file, `tscomments.cjs proof BASE FILE…` parses the base text (`git show`)
and the working text and fails unless (1) `ts.createPrinter({removeComments: true})` prints both identically (JSX
text is code to the printer), (2) both have the same number of parse diagnostics, (3) the code lines (the text with
every comment range cut, right-stripped, blank lines dropped) are identical and in order, so nothing was reformatted,
and (4) the directive keywords in comments (`eslint-*` with their rules, `@ts-*`, `v8`/`c8`/`istanbul ignore`,
`prettier-ignore`, `@vitest-environment`, triple-slash references, `@vite-ignore`) are the same sequence. For
`.rs`, `other.py proof` requires the whitespace-normalised token text with comments stripped, the non-blank code
lines and every `#[...]`/`#![...]` attribute to be identical; for `.css`/`.html`, the content with comments stripped.
Each fails with exit 1. Mutation checks before use: a changed comment passed; a changed directive, JSX text, a string
in Rust and a moved line break each failed. `commit.sh` runs the proof against `HEAD` before every commit, and over
the whole wave against the base at the end:

    proof-ts: 132/132 files comment-only vs 6fdd5f05b0
    proof-other: 4/4 files comment-only vs 6fdd5f05b0

No other file changed before this record (`git diff --name-only 6fdd5f05b0 HEAD` lists the 136 source files only).

### Data strings left for the follow-up

None in the desktop files handled. In the phone app's tests, 120 test names (`describe`/`it` strings) carry spec
sections, stage, decision, finding, review and UX ids or walk names; they are data and stay (paths under
`apps/learnloop-mobile/src/`, lines):
`api/contract.test.ts` 294; `api/http.test.ts` 30, 60, 72, 108, 153; `api/timing.test.ts` 25, 62;
`capture/Capture.test.tsx` 16, 40, 56, 81, 106, 154; `pair/pairPage.test.ts` 25, 42, 56, 78, 93, 104;
`practice/Feedback.diagnosis.test.tsx` 102; `practice/Feedback.parity.test.tsx` 26, 63, 84, 108;
`practice/Feedback.reviewReason.test.tsx` 44; `practice/Probe.v3.test.tsx` 33, 52, 79; `practice/Question.test.tsx` 33;
`practice/Recovery.test.tsx` 40, 72, 116, 219, 381, 486, 530, 552, 635, 699; `read/PhoneMarkdown.test.tsx` 28;
`read/Reader.test.tsx` 55, 130, 140, 160, 173, 211; `read/SelectionSheet.test.tsx` 21;
`read/displayEnvironments.test.tsx` 31; `read/readerCache.test.ts` 28, 48; `read/readerModel.test.ts` 26, 27, 34, 54;
`read/sectionEnd.test.tsx` 175, 187, 188, 204; `read/sectionWords.test.tsx` 14; `read/selectionQuote.test.tsx` 22;
`read/sourceMacros.test.tsx` 47; `read/webPageMath.test.tsx` 44; `shell/Handoff.test.tsx` 10;
`shell/ScreenFrame.test.tsx` 38; `shell/Shell.test.tsx` 82, 143, 157, 190, 216, 259, 297, 362, 407;
`shell/a11y.test.tsx` 41, 73, 131; `shell/navigation.test.ts` 4, 28; `store/displayCache.test.ts` 61, 74, 124;
`store/outbox.test.ts` 37, 132, 152, 167, 182, 211, 224, 279, 291; `sw.test.ts` 54, 102, 137, 148;
`today/Today.plan.test.tsx` 99, 204, 330, 348, 395, 413, 444, 474, 484, 514, 529, 643, 665, 770, 804, 893, 900, 942,
985, 1223, 1267, 1295; `today/Today.queue.test.tsx` 11, 27; `today/planWords.test.ts` 19.
Also `src/api/phoneMethods.ts`'s "(spec §5.2)" and "(§6.3)", written by its generator
(`src/learnloop_mobile/client_contract.py`): the generator's template is the place to change them. Fixture dates in
the tests (`"2026-11-06"` and the like) are data, not provenance.

### Generated and untouched

`apps/learnloop-mobile/src/api/phoneMethods.ts` and `apps/learnloop-mobile/contract/*.json` (the allowlist's client
files, compared by `tests/test_mobile_phone_contract.py` and `contract.test.ts`), `apps/learnloop-tauri/src/api/
sourceKinds.ts`, the `__snapshots__/*.snap` and `*.html` snapshots, both `package-lock.json`, `katex.min.js`,
`page-markdown.js`.

### Where I was unsure

- `src/app/intentCheck.ts`: "Opening at an inquiry branch is RW6b's" is now "the cold follow-ups'" (RW6b is the cold
  follow-ups everywhere else in the app).
- `dto.ts`: "What §5.6 arm (d) actually did to belief state" is now "What the adjudication's belief arm actually did";
  `client.ts`'s "the belief effect arm (d) actually applied" is "the belief effect its arm actually applied".
- `dto.ts:10702` "Set on a TE2 lesson." kept beside the field `te2`; a follow-up may name the lesson kind.
- `useQueueRevisionPoll.ts`: the M2a record's conclusion was restated as a rule; the record pointer stays.
- The phone's `PlanToday.tsx` "First questions arrive (P11)" is now "While the first questions arrive"; `ProgressScreen`
  "arrive in stage V7" is now "are not on the phone yet".
- `App.tsx`'s and `notices.ts`'s "as before" in the classic shell became "as base does"/"as base has it": the classic
  shell is defined as base's (`classicIsBase.test.ts`).

### Where wave Q stopped

Last directory fully handled: `apps/learnloop-tauri/src/app/` (non-test files; last file `wrapUpOffer.ts`). Every
file before it in the order is handled: the phone app whole, `src-tauri/`, `src/` root files, `src/api/` with its
tests. The next wave resumes at `apps/learnloop-tauri/src/components/` (66 flagged non-test files there; mind
`CommandPalette.tsx`'s classic palette, which `classicIsBase.test.ts` compares with base comments included). Left, at
the base: the desktop's non-test files from `src/components/` to `src/screens/workbench/` (438 files, 386 flagged,
2,518 flagged blocks), its tests (476 test files and snapshots, 406 flagged, 994 flagged blocks; `src/app`'s tests
among them), and `tauri/other` (17 files, 4 flagged blocks: `sketch-frame.html`, `vite.config.mjs`,
`vite.browser.config.mjs`, `sketch-engine/markdown/build.mjs`), plus `sketch_engine.c` and `sketch-engine/build.py`.
Commits: `2dd0c83c0c` the phone app, `9c89fb70ec` the Rust, `84ca89f2a1` `src/` root and `src/api/`, `f2a58bfc65`
`src/app/`, then this record. No vault note was regenerated (the landing does that).

### Checks

Each in a 4 GB scope (`MemoryMax=4G`, `MemorySwapMax=1G`), one at a time, on committed code:

- `npm ci` once in `apps/learnloop-tauri/` and once in `apps/learnloop-mobile/` (the phone's checks need its own
  modules; neither changed a tracked file).
- The phone app, `npm run typecheck`: exit 0; `npx vitest run --maxWorkers=2` (every phone test file, all edited or in
  edited directories): "Test Files  50 passed (50)", "Tests  548 passed (548)".
- `cargo check -j 2 --manifest-path src-tauri/Cargo.toml`: "Finished `dev` profile [unoptimized + debuginfo]
  target(s) in 52.07s".
- The desktop, `npx vitest run src/app src/api` plus the tests that read edited sources (`retryWiring.test.tsx`,
  `copy/denyList.workbench.test.ts`, `screens/desks/workbenchNouns.test.ts`, `components/HeldNotice.test.tsx`,
  `components/InspectorLearnerParts.plainWords.test.tsx`, `screens/desks/checks/windowKinds.test.ts`),
  `--maxWorkers=2`: "Test Files  54 passed (54)", "Tests  536 passed (536)"; `npm run typecheck`: exit 0, no error.
- Python, `-n 2 -m "not arc_close"`, one run of 11 files (`test_desktop_rpc_contract.py`,
  `test_causal_repair_sidecar_rpcs.py`, `test_ux_walk_harness.py`, `test_figure_view_label_codes.py`,
  `test_mobile_phone_contract.py`, `test_mobile_v3_codex_review.py`, `test_notes_never_read.py`,
  `test_public_tip_guards.py`, `test_architecture.py`, `test_identity_pins.py`, `test_mobile_allowlist.py`):
  "897 passed, 2 skipped in 147.36s (0:02:27)".

### Slips, and how they were caught

- The parenthetical rule in `auto.py` deleted a `(review F2)` or `(fix round 6)` that began a continuation line and
  left its colon or full stop at the start of the line (`*: the answer box's …` in `dto.ts`; `//.`, `//:` in
  `App.tsx`, `todayCause.ts` and `useQueueRevisionPoll.ts`). A grep for comment lines starting with punctuation found
  all four; each was joined to the line before by hand.
- The label rule capitalised a config key (`Reader_inquiry.enabled`); a check for capitalised words holding `_`, `.`,
  brackets or camel case found it alone, it was put back, and `auto.py` stopped capitalising such words.
- The first comment finder used only `getLeadingCommentRanges`, which collects nothing on the same line as the token
  before; a mutation test on a JSX comment caught it, and trailing ranges were added before any edit.
- One rewrite turned "a real math keyboard is later" into "there is no math keyboard"; read back, it changed the
  claim, and the original wording was restored.
- No code or data string changed in any commit: the proof held each time.

The tooling (`tscomments.cjs`, `other.py`, `scan.py`, `view.py`, `hard.py`, `soft.py`, `auto.py`, `apply.py`,
`strscan.cjs`, `commit.sh`, the specs under `specs/`, the logs and the base comment lists) is in
`~/.cache/learnloop-csweep/q/`.

## Wave R

Scope: the next batch of the desktop frontend's non-test files, at base `8b80947cc9` (wave Q committed, not yet
landed), in wave Q's order: `src/components/` (with its subdirectories), `src/copy/`, `src/errors.ts`,
`src/fixtures/`, `src/main.tsx`, `src/queueEvents.ts`, `src/render/`, the top-level files of `src/screens/`, and
`src/screens/desks/` from `DeskShell.tsx` through `overview/` (`notebook/notebook.css` included). 213 files read,
171 edited. Wave Q's tooling was reused unchanged (`tscomments.cjs`, `other.py`, `scan.py`, `view.py`, `hard.py`,
`soft.py`, `auto.py`, `apply.py`, `strscan.cjs`); `auto.py` was used only on `DeskShell.tsx` and the desks'
`goal/` to `model/`, where most blocks carried a bare "(spec §x.y)", and every proposed hunk was read in the diff.
Everything else was written by hand. The working files (`order.list`, the specs, `tally.py`, the logs, the base
texts) are in `~/.cache/learnloop-csweep/r/`; `commit.sh` there is wave Q's with its proof log moved.

### Files touched

At the base, by the tally's rule (a block is kept when its text, each line stripped of indentation, is still in
the file):

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `src/components/` (all subdirectories) | 98 | 70 | 299 | 268 | 31 |
| `src/copy/`, `errors.ts`, `src/fixtures/`, `main.tsx`, `queueEvents.ts`, `src/render/` | 36 | 26 | 57 | 55 | 2 |
| `src/screens/*.tsx`, `attemptClock.ts` (top level) | 26 | 25 | 415 | 382 | 33 |
| `src/screens/desks/` `DeskShell.tsx` to `overview/miniature.ts`, `notebook/notebook.css` | 53 | 50 | 249 | 233 | 16 |
| all | 213 | 171 | 1,020 | 938 | 82 |

`PracticeScreen.tsx` alone had 160 flagged blocks (159 rewritten or deleted), `DeskShell.tsx` 86, `FeedbackScreen.tsx`
75, `AskOverlay.tsx` 59, `LessonView.tsx` 56. Read and not edited (no provenance in their comments, or only domain
words): `AsciiLoadingBar`, `CapturePhoto`, `ClaimSurface`, `CommandOverlayFrame`, `ConceptAnimationSection`,
`GoalReviewCard` (a weekly "review"), `HeldNotice`, `highlight`, `IngestActivity`, `NativeMediaSettings`,
`NewSubjectControl`, `NewVaultWizard` (its "step 1" to "step 5" are the wizard's own steps), `PageRangeSelector`,
`pdfDocumentCache`, `ProvenancePanel`, `quickAddConsent`, `RectUnionOverlay`, `RepairTrace`, `scrollWithin`,
`sourceTail`, `graphedit/*` (five files), `pdfSelection/tokens.ts` and `pdfSelection/testing/*` (two); `errors.ts`,
`fixtures/deskShellStub.tsx`, `fixtures/settings.ts`, `main.tsx`, `queueEvents.ts`, five files of `render/`;
`screens/KnowledgeTerrainView.tsx`; the desks' `checks/holdContext.ts`, `companion/answerPreview.ts` and
`companion/DiffProposal.tsx`. `GoalWizard.tsx` was edited, but its "step 1" to "step 4" headers are the wizard's.

### What the ids named

- Reader stages: RW1a/RW1b (the inquiry and its intent box), RW1c (the tutor that looks things up), RW2/RW2a/RW2b/RW2c
  (the workbench, "Work in steps", its help, compare methods), RW3a (margin marks and their spacing), RW4a (the
  library ask), RW5a (explorable figures and regions), RW5c/RW5d P2b to P4b (the page's math, Show me, figures in the
  Ask panel and in lessons), RW6a/RW6b (the recap, the cold follow-ups), RW7a (reading paths); CA1 to CA3 (as
  printed, the Ask panel, compare from anywhere) with the compare-ask spec's K, Q, X and D ids; RD3a to RD10 (the
  companion's jobs, pads, the menu, the goal lens, the inline checks, pen and ink, lessons as windows and the
  notebook frame, follow-along and chapters), "the Reader's retirement, phase 2 step 2", "the v1 Reader's second pane"
  (side by side), "the RD-spike" (the durable outbox store, still to be chosen).
- WB3's catalogue ids (DA1 to DA8, FI1, FI5, RP1 to RP5, "WB3 KM"): the daily rings, the hunch box, the friction chips
  and motivation anchor, the pin strip and symbol lookups, the path view's rail, trace and passes, the knowledge
  map's transparency controls. `WB3` stays where it names the code (`useWb3Desk`, `Wb3DeskApi`).
- Teacher and lessons: TE1 (lessons), TE1b (Today's suggestion card), TE2 (the quick question and the typed goal),
  TE2-log (activity intervals), LS1b (the typed goal's job), LS2 (the lesson lock), LS3 (the lesson's outbox), LS4
  (an upgrade while the teacher writes), IH3/IH7 (the instruct hand-off, "learn this").
- Elsewhere: DL0 to DL2 and "Daily-loop P2" (the daily plan, the intent control, checks on your own), AD1 to AD3
  (adaptive difficulty), H0/H2b (adaptive hints), RO0 rows and RE0 (the router objective, the active clock), R2a/R2b
  (the plan presentation, the block decided off the hot path), FG1/FG1c (the follow-up workflow and marks), KM3/KM3b
  (the knowledge model's projections and provenance UI), P0/P1/P2 (typed errors, the causal overlay, the causal
  repair hold), the measurement spec's A1 to A8, B2, B5, D1 and E2, "ING M3" to "M8" (ingestion), "Slice 1" and
  "Slice 2 T1/T6" (asynchronous diagnosis, recurrence, nearest-LO suggestions), M2a (the session moved to a phone),
  "Plan-first transport T1" (the OpenRouter offer), "Learner field F2" (placement), "Fix 3" (the guided redo),
  "Journey B" (one fix for every cause), PF-c (the final-answer check), F5/F7 (the overconfidence list, the welcome-back
  diff), "Curriculum C3", "Canonical sources S0 to S4", "Mobile M2a".
- Review and process: Codex, re-review and "Astra batch" findings, "final verification" and "final verify" ids, fix
  rounds (numbered, "major 12", "minor 25", "blocker 1"), usability rounds and their ids (M-b, M-e, M-h, m8, m12),
  UX phases 1 to 4 and "UX fix stage 3", UX ledger and audit ids (UX-3, UX-5, UX-112, "audit student-1 #33",
  "seasoned-1 #74-81", "UX audit P6"), walk cases ("the owner's case 1/2/3", "harness walk", "found in the Phase 4
  harness walk"), rulings R1/R2, decision ids (D1, D8, D9, D15, D42, D46, "owner decision 11"), the owner's dated calls
  and captures ("owner, 2026-10-12", "Owner capture 2026-10-25 (B1)", "owner bug (Dec 7)"), "Daily-loop audit
  2026-10-11", gate ids (G2-R26, G-H1, G54, G61), "ledger R4-G1", "K3.5", and spec citations (`spec_*`,
  `docs/specs/ux_learnloop_v1.md §…`, bare `§x.y`, "Meas §3.A6", "glossary §9", "spec K5").

### Stale claims and history turned into reasons

- `readerIntentContract.ts`: "Used by the Reader's RW1b and RW4a tests" is now "Used by the Reader's and the desks'
  tests", checked with a grep (nine test files import it, desks tests among them).
- `DiagnosisCard.tsx`: "UX Phase 4's feedback surface" is "the simple feedback surface", checked:
  `FeedbackScreen.tsx` polls the diagnosis only when `simple`.
- `MaintenanceScreen.tsx`: "which shipped as `learnloop instrument-audit` and nowhere else" is "which `learnloop
  instrument-audit` also prints", checked (`src/learnloop/cli/app.py`, `instrument-audit`). "A threshold the spec
  does not name" is "a threshold no one has set".
- `IngestScreen.tsx`: "Exam seeding still rides the legacy one-shot pipeline (`start_ingest`)" kept after checking it
  (`api.startIngest({ … mode: "exam" … })`).
- History that carried a reason became the reason: the receipt's group tier "used to render" in the panel tier's
  style (now: it would make the diff read as its peer); the stat tile's parts "previously inherited" the body size;
  a causal hold raised as an error "would be an `invalid_request` toast"; a fused splice "would read as the learner's
  own writing"; the calibration duel above Submit "would move Submit down under the pointer"; the frame focus says why
  the frame body takes no focus; "Fix round 4 generalized this menu's own Enter/Space stop" is "the Enter/Space stop
  is the whole chrome's, not this menu's alone"; ItemPresentation's "That habit is what shipped two whole instrument
  classes with no stimulus" says what the habit does; "facet locks were removed" says facets carry no identity locks.
- Plans dropped with their stage: `LibraryPlace.tsx` "(… move fully under the hood in Phase 2)", `lesson/model.ts`
  "redo and extend are not shown until RD9c" (now "are not shown"), `lesson/host.ts` "the owner's interim until RD7's
  administration guard" (now only "a quick question is never answered in a window"), `outbox.ts` "chosen by the
  RD-spike" (now "still to be chosen").

### What was kept, and why

- Version tags beside their behaviour (`mvp-0.12` with "Recurrence" in `DiagnosisCard.tsx`, `mvp-0.13` "I'm stuck" in
  `DialogueProbe.tsx` and `PracticeScreen.tsx`), record pointers under `docs/reviews/` (`ux-waiting.md`,
  `ux-phase2.md`, `reader-pdf-selection`, `reader-rd5a.md`, `reader-rd5b.md`, `reader-rd-retire.md`,
  `notebook-runtime-b1-b3.md`, `notebook-cells-b6.md`), migration 150 in `RepairScreen.tsx`.
- Domain words: the vault's owner ("the owner's one-tap confirm", "the owner's grade review", "the owner's
  instrument panel"), a component that owns a selection or a notebook, the causal orchestrator, a judge's finding,
  Codex as a provider route ("Codex error attributions", "the Codex authoring proposal flow"), the forecast and
  reveal ledgers, FSRS reviews, F6 (a key), the "veil walk" (a desk-harness run), measured waits (now "when
  measured", their numbers kept), `[S3]` passage markers, the `keep:` markers beside fixed values.
- `CommandPalette.tsx`: the classic palette (`function ClassicCommandPalette({` up to `function readHistory()`),
  which `classicIsBase.test.ts` compares with base's text comments included, untouched; no flagged block lay in it.
  The other tests that read these files' text were looked for and run (see Checks): `attentionBudget.test.tsx`
  (Reader components, `PdfReaderPane.tsx` raw, for `animation:`/`transition:`), `paperPalette.test.ts`
  (`term.tsx`), `windowKinds.test.ts` (`DeskShell.tsx`'s `KIND_GLYPH` and `paneBody`), `wb3Words.test.ts`
  (`GoalBand.tsx`, `PathView.tsx` raw), `deskClassRules.test.ts` (desks components raw), `keymap.test.ts`,
  `shellChrome.test.ts` and `retryWiring.test.tsx` (whole lines of every source file), `HeldNotice.test.tsx`,
  `InspectorLearnerParts.plainWords.test.tsx`, `denyList.workbench.test.ts` and `workbenchNouns.test.ts` (string
  literals and JSX text only).

### Data strings left for the follow-up

Learner- or owner-visible text carrying stage, spec or measurement ids (paths under `apps/learnloop-tauri/src/`,
lines at HEAD): `components/CausalAttribution.tsx` 954 ("No P1 diagnosis receipt …"); `components/InspectorOverlay.tsx`
890 ("P0 attribution axes"); `screens/MaintenanceScreen.tsx` 262 ("the reviewed D3 coordination backfill"), 657 ("B1
dominance"), 660 ("B3 hard entailment"), 678 ("certification §5.7"), 694 ("pre-B2 gate verdicts"), 701 ("D2 facet
mint gate"), 726 ("D3 integration backfill"), 805 ("A6 … §3.A6 revert criterion"), 833 ("A1 guard 1"), 865
("§3.A2–§3.A5"), 898 ("A3 error hunts"), 931 ("A2 laddered stems"), 963 ("A5 discrimination profiles"), 1017 ("A8
clarification rate · §3.A8 …"); `screens/ProposalsScreen.tsx` 897 ("review policy · spec §7"). Fixture dates in
`fixtures/desks/*` are data, not provenance. No generated or vendored file lies in this range.

### Where I was unsure

- `components/SourceLibrarySidebar.tsx`: "Mirrors RecentIngestRow's header strip …" (and "Row — mirrors
  RecentIngestRow" further down) names a component that no longer exists in `IngestScreen.tsx`; the history around it
  went, the pointer was left and is listed here.
- `screens/RepairScreen.tsx`: "(and, later, Feedback's "repair this" and Today cards)": Feedback's exists now,
  Today's does not; left as it was.
- `components/pdfSelection/PdfSelectionLayer.tsx`: "(the owner's Firefox salmon)" kept: it may be a design reference
  rather than provenance.
- `components/term.tsx`: "Promoted Card (§1.4 — ends the triplication across ui.tsx / IngestScreen / IngestActivity)"
  is now "Shared Card, in place of a copy per screen (…)"; whether all three use it was not checked.
- `components/RepairAffordances.tsx`: "Extracted verbatim from FeedbackScreen so …" is "One shared copy, so …"; the
  clause on FeedbackScreen's local constants was kept unverified.
- `screens/desks/keys/router.ts`: the `later` field's comment ("The stage that builds what it does") is now "The
  feature it waits for while that is not built yet"; its values were not inspected.
- `screens/desks/notebook/NotebookFrame.tsx`: `RETRY`'s "keep: the spec's values." is "keep: designed values, not
  parameters." (the values themselves now in the sentence).
- `screens/UnderTheHoodScreen.tsx`: "with the same props it always had" is "with its usual props".
- `fixtures/desks/fakeCore.ts`: "(the Reader's retirement, phase 2 step 2; the veil walk holds it whole)" kept only
  "the veil walk holds it whole" (a harness run in `scripts/desk_harness/run.py`).

### Where wave R stopped

Last file fully handled: `apps/learnloop-tauri/src/screens/desks/overview/miniature.ts` (with
`screens/desks/notebook/notebook.css`). Everything before it in the order is handled: `src/components/` whole,
`src/copy/`, `errors.ts`, `src/fixtures/`, `main.tsx`, `queueEvents.ts`, `src/render/`, the top level of
`src/screens/`, and `src/screens/desks/` from `DeskShell.tsx` through `overview/`. The next wave resumes at
`src/screens/desks/pads/ClipAccumulatorRail.tsx`. Left, at the base: 221 non-test TS/TSX files from there to
`src/screens/workbench/` (204 flagged, 1,446 flagged blocks; `desks/source/ScopedSource.tsx` alone has 190, and
`deskClassRules.test.ts`, `wb3Words.test.ts`, `attentionBudget.test.tsx` and `ScopedSource.discoveredCues.test.tsx`
read files there), `desks/pen/pen.css` (2) and `src/styles/*.css` (8 files, 50 flagged blocks; `app.css` is read by
`InboxStrip.test.tsx`, `navBar.test.ts`, `shellClip.test.ts` and `attentionBudget.test.tsx`, `desk.css` by
`paperPalette.test.ts`); then the tests and `tauri/other` as wave Q listed them. Commits: `e296029a4d` components,
`e46f4e4b48` copy, fixtures and render, `8cc9bbef8b` the top-level screens, `7b94930ae2` the desks' first half, then
this record. No vault note was regenerated.

### The proof

`commit.sh` ran the proof against `HEAD` before each commit, and over the whole wave against the base at the end:

    proof-ts: 170/170 files comment-only vs 8b80947cc9
    proof-other: 1/1 files comment-only vs 8b80947cc9

`git diff --name-only 8b80947cc9 HEAD` lists the 171 source files only (before this record).

### Checks

Each in a 4 GB scope (`MemoryMax=4G`, `MemorySwapMax=1G`), one at a time, on committed code, in
`apps/learnloop-tauri/`:

- `npx vitest run … --maxWorkers=2`, run 1 (every test in `src/components`, `src/copy`, `src/fixtures`, `src/render`,
  plus `app/classicIsBase.test.ts`, `app/keymap.test.ts`, `app/shellChrome.test.ts`): "Test Files  78 passed (78)",
  "Tests  898 passed (898)".
- Run 2 (the top-level tests of `src/screens` and `src/screens/desks`, the tests of the desks' `checks`,
  `companion`, `goal`, `keys`, `lesson`, `menu`, `model`, `notebook` and `overview`, and
  `styles/deskClassRules.test.ts`): "Test Files  122 passed (122)", "Tests  1218 passed (1218)".
- `npm run typecheck`: exit 0, no error.
- Python, `-n 2 -m "not arc_close"`, one run of 9 files (`test_desktop_rpc_contract.py`, `test_ux_walk_harness.py`,
  `test_figure_view_label_codes.py`, `test_notes_never_read.py`, `test_public_tip_guards.py`,
  `test_causal_repair_sidecar_rpcs.py`, `test_reader_pdf_selection.py`, `test_reader_rd1_model_parity.py`,
  `test_workbench_text_gaps.py`): "118 passed, 2 skipped in 8.44s"; `test_architecture.py` alone: "18 passed in
  23.09s".

### Slips, and how they were caught

- `apply.py`'s whole-line mode takes the indentation of the first old line: a one-line entry for a JSDoc continuation
  written with its own leading space came out one space too deep (`AskOverlay.tsx`); read in the diff and put back.
- A spec entry named the wrong file for two `lesson/host.ts` lines and a `lifecycle.tsx` line; `apply.py` refused the
  whole spec (all or nothing), and the entries were moved to their files.
- One commit subject ran past 100 characters and one commit message had a garbled clause from a `sed` on the message
  file; both were amended before anything else was committed (message only, no tree change).
- The tally's first version compared a block's joined text with the file, which misses an untouched indented run of
  `//` lines; it now compares lines stripped of indentation (the table above uses that).
- No code or data string changed in any commit: the proof held each time.

## Wave S

Scope: the rest of the desktop frontend's non-test files, at base `c90218062e` (waves A to R landed), in wave Q's
order: `src/screens/desks/` from `pads/ClipAccumulatorRail.tsx` to the end (`source/ScopedSource.tsx`, the store,
`useWb3Desk.ts`, `video/`, `whispers.ts`, `windows/`), `src/screens/feedback/`, `knowledgeMap/`,
`knowledgeNeighbors.ts`, `lessonActivity.ts`, `lessonRecovery.ts`, `lessons/`, `practice/`, `reader/` (with
`figures/` and `figures/sketch/`), `scrollZoom.ts`, `startBackdrops/`, `today/`, `underhood/`, `useAttemptClock.ts`,
`wire3d.ts`, `workbench/`, `testNodeShims.d.ts` and `vite-env.d.ts`; then the stylesheets (`desks/pen/pen.css` and
`src/styles/*.css`); then `sketch-engine/sketch_engine.c` and `sketch-engine/build.py`, which no earlier wave
covered. 232 files read, 208 edited. Wave Q's tooling was reused unchanged (`tscomments.cjs`, `other.py`, `scan.py`,
`view.py`, `hard.py`, `soft.py`, `apply.py`, `strscan.cjs`); `auto.py` was not used. Every replacement was written by
hand as an `apply.py` spec and read in the diff. New this wave, in `~/.cache/learnloop-csweep/s/`: `cproof.py` (the C
proof, below), `secscan.py` (every `§` followed by a number in a comment: `hard.py` counts a bare `§` as a soft word,
so a lone "(spec §13.1)" or "(UX §4.12)" never reached its output), `softonly.py` (blocks flagged by soft words alone,
for a second read), and `commit.sh`, wave R's with its proof log moved.

### Files touched

At the base, by the tally's rule (a block is kept when its text, each line stripped of indentation, is still in
the file):

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `src/screens/desks/` `pads/` to `windows/` (with `ScopedSource.tsx`) | 48 | 47 | 315 | 294 | 21 |
| `feedback/`, `knowledgeMap/`, `lessons/`, `practice/`, three lesson and map modules (1) | 22 | 20 | 65 | 57 | 8 |
| `reader/` components (`ActiveReadingCard.tsx` to `YouTubeWatchPanel.tsx`) | 43 | 42 | 317 | 302 | 15 |
| `reader/` other modules and hooks | 43 | 40 | 416 | 383 | 33 |
| `reader/figures/` (with `sketch/`) | 23 | 23 | 145 | 138 | 7 |
| `today/`, `underhood/`, `workbench/`, `startBackdrops/`, five other files (2) | 42 | 27 | 188 | 179 | 9 |
| `desks/pen/pen.css`, `src/styles/*.css` | 9 | 7 | 52 | 49 | 3 |
| `sketch-engine/sketch_engine.c`, `sketch-engine/build.py` (blocks counted by hand) | 2 | 2 | 3 | 3 | 0 |
| all | 232 | 208 | 1,501 | 1,405 | 96 |

(1) `knowledgeNeighbors.ts`, `lessonActivity.ts`, `lessonRecovery.ts`. (2) `scrollZoom.ts`, `useAttemptClock.ts`,
`wire3d.ts`, `testNodeShims.d.ts`, `vite-env.d.ts`.

`ScopedSource.tsx` alone had 190 flagged blocks (187 rewritten; kept: two naming the F6 key, one a domain "finding"),
`useReaderInquiry.ts` 72, `useLibraryAsk.ts` 69, `useReadingProgress.ts` 51, `useFigures.ts` 45, `Workbench.tsx` 38,
`TodayPlace.tsx` 31. Read and not edited (no provenance in their comments, or only domain words): `pen/live.ts`,
`lessons/LessonsPage.tsx` and `lessons/lessonWords.ts` (their "step 2 of 3" and "Dec 1" are example copy),
`reader/bookCardWatch.ts`, `reader/readerCache.ts`, `reader/ReadingPathMap.tsx`, `reader/useReaderRequests.ts`,
`scrollZoom.ts`, the eight files of `startBackdrops/` ("RK4" and "FNV-1a" are the methods), `today/offerWords.tsx`,
`useAttemptClock.ts`, `wire3d.ts`, `workbench/BookPassage.tsx`, `testNodeShims.d.ts`, `vite-env.d.ts`,
`styles/lessonScreen.css` and `styles/palettes.css`.

### What the ids named

- Reader stages: RW1a to RW1c (the inquiry, the intent box and active reading, the tutor that looks things up),
  RW2a to RW2c (the working posture and its scratchpad, checks and the help ladder, compare methods and worked
  examples), RW3a/RW3b (margin cues, discovered cues), RW4a to RW4e (ask your library, textbook exercises, kept
  comparisons, passage roles), RW5a to RW5c (explorable figures, the advanced panels, checked labels), RW5d P1 to P5
  (show me, the sketch tier, rich figures, lesson figures, figures following the section, figures built ahead of
  need), RW6a/RW6b ("Last time here" and Wrap up, "Coming up" and the session narrative), RW7a (the reading path);
  CA1 to CA6b (as printed, the Ask panel, compare from anywhere, the table by point, "also in your books" and the
  find list, side by side and its second pane); RD6 to RD10 (the goal lens, the inline checks, pen and ink, video
  and chapters); "the Reader's retirement, phase 2"; P3 slice 1 and slice 3.
- WB3's catalogue ids FI1 to FI6, WC1 to WC7, RP1 to RP5, DA1 to DA8 (the flow instruments, the clip rail, sandbox,
  lens palette and whispers, the path view's rail and spines, the daily rings, launch card and wrap-up, the friction
  chips and motivation anchor). `WB3` stays where it names the code (`useWb3Desk`, `Wb3DeskApi`, its RPCs, the
  `wb3-*` classes).
- Elsewhere: the curriculum's C0a to C5 and C2b, DL1 and DL3 (the daily loop), TE1 to TE3b and LS0/LS3/LS8 (lessons
  and their outbox), IH1 to IH7 (the instruct hand-off), RO0/RO4 (router objective rows), R2b, RE0 (the active
  clock), H2a/H2b (adaptive hints), AD1 to AD3 (adaptive difficulty), FG1/FG1c (the follow-up workflow), Slice 1 and
  Slice 2 T7/R2, M2a, "mobile v2 V4", L0, "followups-nov1c C/D", "Follow-ups Nov 1".
- Review and process: Codex review, re-review, verify and final-verify findings (F1 to F28, N1, V2 to V4, A1, A2),
  "the independent sandbox review" and its findings, "Sol verify", "Astra round 2", fix rounds 1 to 13 with their
  rulings (R1 to R6, "landing ruling R1/R2", "orchestrator rulings"), "ledger R4-G1", usability rounds and their
  U-ids (U2 to U13), UX phases 1 to 4 and "UX fix stage 3", UX ledger and audit ids (UX-4, UX-6, UX-7, UX-97,
  "audit student-1 #44", "audit beginner-1 #54", "UX audit P6"), "UX finishing pass, re-test #2/#4", the owner's
  dated decisions and captures ("owner decision 2026-11-23", "owner, Dec 7", "Owner capture 2026-10-25 (B1)", "owner
  decision 11", "Owner decision P6", "the owner's decision 2"), "daily-loop audit 2026-10-11", gate, wireframe, key,
  slot and question ids (G1 to G63, G-H3, G-H12, G-H15, G-AD1-10, G-SM14, SM10, W1 to W15, S1 to S15, K7 to K16, X1
  to X9, O1, O12, Q10, Q14, Q18, D5 to D46), the specs by name and section (`spec_reader_workbench_v2`,
  `ux_reader_compare_ask_v1`, `spec_reader_show_me_figures_v1`, `spec_reader_rw5c_checked_labels_v1`,
  `spec_adaptive_hints_v1`, `spec_adaptive_difficulty_v1`, `spec_teacher_v1`, `spec_lesson_steps_background_v1`,
  `spec_instruct_handoff_v1`, `spec_daily_loop_v1`, `spec_followup_generate_serve_v1`, `spec_router_objective_v1`,
  `spec_deliverable_curriculum_v1`, `docs/specs/ux_learnloop_v1.md`, bare `§x.y`), and a branch and commit the Ask
  threads were ported from.

### Stale claims and history turned into reasons

- `reader/FindSection.tsx`: "its one-line entry is CA5's, not built yet" (twice more in the file as "CA5's one-line
  entry (not built yet)") is now "its one-line entry is "also in your books"", checked: `AlsoInBooks.tsx` renders
  that line for judged coverage. `reader/AlsoInBooks.tsx`: the side-by-side prop's "absent until CA6 wires it" is
  "absent: `s` does nothing and is not offered", checked: `ScopedSource.tsx` passes `onSideBySide` when side by side
  is on.
- `ScopedSource.tsx`: "the scoped source alone ... stays as it was" is "says none of it", checked (`bookCard` is
  null unless `windowed`). `practice/useAdaptiveHints.ts`: "client-counted as before" is "client-counted as authored
  hints are" (the header's own description of the authored reveal). `underhood/tools.tsx`: "Settings holds them until
  Phase 6 gives this a page" is "Settings holds them, so this opens Settings with its details shown", checked against
  the tool's own note. `workbench/StepHints.tsx`: "RW2b's bridge peeks exactly as before" is "any other bridge peeks
  in the open book", checked (`onPeek(bridge.spanId)` with no target). `workbench/RouteExample.tsx`: "(examples on, S3
  present, a Reader problem)" is "(examples on, and the server says it can search: `examplesAvailable`)", checked
  (`setAvailable(state.examplesAvailable === true)`). `figures/figureSpec.ts`: "G22's extension pins the pair" names
  `test_rw5c_display_twins.py` and `figureDisplayCorpus.test.ts`, checked: both read `derived_bounds`.
  `workbench/helpModel.ts`: "G62's table test" and "G-H12's lint" name `tests/test_workbench_text_gaps.py` and
  `HelpLadder.test.tsx`; `practice/hintCopy.ts` and `reader/cues.ts` name their own test files the same way.
- History that carried a reason became the reason: `reader/bareAlt.ts` ("Clearing used to happen on Alt keydown":
  a keydown clear would drop the capture before a chord's second key); `reader/checkOffer.ts` ("Codex found, five
  times, one more path": a path that decides alone can offer a check on a resume); `ScopedSource.tsx`'s quote split
  ("the old single-anchor capture silently failed"); `today/LessonOfferPage.tsx` ("Before this the step fell through
  to Today": on Today the offer would be one card among others); `reader/useReadingProgress.ts` (a paper asked about
  its Introduction before a word was read, a resume centring a block on a page not drawn yet, a paused video counted
  as watched, a transcript click carrying watching past an unread section: each now says what the code prevents; the
  book named in two walk notes went with them); `reader/useReaderInquiry.ts` (an answer arriving below the fold);
  `app.css` (the inbox strip's buttons, the key hint's "[Alt+S]"); `useReaderCues.ts`'s "Codex review
  (reader-hook-rw3a): F1 ..." list is now "What the controller guarantees".
- Plans dropped with their stage: `windows/PanelWindow.tsx` "hosted ... until their replacements land",
  `today/ContinueLessonCard.tsx` "LS8 restyles", `app.css` "ten tabs until Phase 2's four places" and "while the
  ten-tab bar lasts (Phase 2)" (now "however many tabs the bar holds").

### What was kept, and why

- Version tags beside their behaviour (`mvp-0.63` in `GuideRail.tsx`, `readerShared.ts`, `readingReports.ts` and
  three places in `useReadingProgress.ts`), record pointers under `docs/reviews/` (`reader-rd-retire.md`,
  `ux-phase4-feedback-codex-review.md` §9 for the exposure invariant, `adaptive-hints-H2a.md` §9 for the hint RPCs,
  `reader-workbench-RW4b.md`, `reader-rw5d-g-sm14-probe.md`, now also given where the sketch compartment explains why
  a URL-loaded Worker had to go).
- Domain words: a key (F6), the methods (RK4, FNV-1a), the workbench's "step 1" and example copy ("step 3 has changed",
  "§5.4 Mixtures", "Axler §5.A", "Book A §3.4", "Dec 1"), a notebook's or a poll's owner, `owner kind "source"`, the
  vault owner's terminal voice, "the owner's Firefox theme" as the selection colour's design reference (as wave R kept
  it), "Codex by default" and "the Codex turn timeout" (a provider route and its limit), the landing of an answer or a
  seek, the reveal and hypothesis ledgers, "reviewed" placements, the mockup's values and selectors.
- `WhyThisItem.tsx`: "below the successor, `selection` off, a predecessor serve" names the algorithm versions the
  draw needs, and stays.
- `build.py`'s first docstring paragraph ("Build the sketch engine (Reader RW5d P2): ..."): the script reads it as its
  argparse description (`__doc__.split("\n\n")[0]`), so it is CLI help, a data string (listed below).
- Directives (`eslint-disable-next-line`), untouched; the proof compares them.

### What reads these files' text

Looked for before editing, and run after (see Checks): `attentionBudget.test.tsx` (`ScopedSource.tsx`,
`PdfReaderPane.tsx`, `reader/*.tsx`, `reader/figures/*.tsx`, `workbench/*.tsx` raw, for `animation:`/`transition:` and
the waiting mark; `app.css`'s Reader rules split on `}`), `scrollStaysInReader.test.tsx` (the Reader's modules raw, for
`scrollIntoView`), `voices.test.tsx` (`ScopedSource.tsx` and `reader/*.tsx` raw: a model field's line needs
`<ModelVoice` within three lines above, and `<Faint>` text), `cues.test.ts` (`MarginMark.tsx`, `ReaderCueSettings.tsx`,
`useReaderCues.ts` string literals with a space, comments included; `app.css`'s cue-mark rules), `hintCopy.test.ts`
(the same over `HintPanel.tsx`, `useAdaptiveHints.ts`, `hintCopy.ts`), `figureGrammar.test.ts` (the figure files raw,
for `eval` and the like), `wb3Words.test.ts` and `deskClassRules.test.ts` (desk components raw, `className=`
expressions; stylesheets with comments stripped), `paletteContrast.test.ts`, `ScopedSource.discoveredCues.test.tsx`,
`InboxStrip.test.tsx`, `navBar.test.ts`, `shellClip.test.ts` (`app.css` selectors and rule bodies anchored at a line
start), `paperPalette.test.ts` (`desk.css`'s source-window block), `keymap.test.ts`, `shellChrome.test.ts`,
`retryWiring.test.tsx`, `HeldNotice.test.tsx`, `InspectorLearnerParts.plainWords.test.tsx`,
`denyList.workbench.test.ts`, `workbenchNouns.test.ts`; in Python, `tests/test_figure_label_wording.py` (the entry
lines of `FIGURE_FRAME`, `SKETCH_FRAME`, `RICH_FRAME`), `tests/test_figures_fix_round4.py` (`MAX_EXPANDED_DEPTH`'s code
line), `tests/test_workbench_text_gaps.py` (`WHERE_THIS_GOES`'s entries), `tests/test_notes_never_read.py` (every
source file, for the retired notes names). The sketch engine: the wasm artifacts are pinned to their own digests
(`engine.lock.json`'s `output.sha256`, which `build.py --check` rebuilds and compares), nothing hashes the harness's
text, and the harness has no `__LINE__`; its two edits stay inside comments on their own lines. The engine was not
rebuilt.

### The proof

`commit.sh` ran the proof against `HEAD` before each TypeScript and stylesheet commit; the C and Python commit ran
`cproof.py` and `~/.cache/learnloop-csweep/proof.py` the same way. `cproof.py` requires the text with every comment
removed (`/* */` and `//`, outside string and character literals) to be identical after whitespace normalisation, and
the line count to be unchanged; mutation checks before use: a changed number in a `#define`, an added line and a
changed string each failed, a changed comment passed. Over the whole wave against the base at the end:

    proof-ts: 199/199 files comment-only vs c90218062e
    proof-other: 7/7 files comment-only vs c90218062e
    proof-c: 1/1 files comment-only vs c90218062e
    proof: 1/1 files comment/docstring-only vs c90218062e

`git diff --name-only c90218062e HEAD` lists the 208 source files only (before this record).

### Data strings left for the follow-up

None of this range's string literals or JSX text carries a stage, spec or review id (`strscan.cjs` found the F6 key,
"fixed-step RK4" in a figure's copy, SVG path data and quoting glyphs). One outside it: `sketch-engine/build.py`'s
first docstring paragraph, "Build the sketch engine (Reader RW5d P2): QuickJS-ng compiled to WebAssembly.", which
`--help` prints. No generated or vendored file lies in this range (`katex.min.js` and `markdown/page-markdown.js`
beside the engine were not touched).

### Where I was unsure

- `desks/source/types.ts`: "The reading `spanId` was found on (UX Phase 3 fix round 1, F3: Today's threads)" is
  "(as Today's threads give it)", read from the original's parenthesis, not checked in Today's code.
- `reader/useLibraryAsk.ts`: "the same find_practice call as DL3's box" is "the same find_practice call the other
  practice offers make": DL3's box was not identified; `SourceOffers.tsx` and `TutorOffers.tsx` were checked to call
  `findPractice`.
- `reader/activity.ts` and `useReaderVisit.ts`: "RO0 row 4", "RO0 rows 3 and 4" are "Recorded for the router's
  objective" / "For the router's objective"; which reader of the router objective uses them was not traced.
- `reader/useReaderInquiry.ts`: "that is the ported branch's contract (its retry test, G1)" is "that is the
  clarification threads' contract"; the retry test was not identified.
- `reader/TutorAnswer.tsx`: "an exchange from before RW1c" is "an exchange saved without a tutor view".
- `desks/pen/recognizer.ts`: "the spec's recognizer geometry (§10.10's table), taken from the mockup's recognizer with
  the details the table leaves out" is "the mockup recognizer's geometry, with every detail spelled out".
- `desks/sideBySide/pairs.ts`: "Records: follow_along_moved (salience only), as the second pane recorded it" lost its
  last clause; whether the v1 second pane still records it was not checked.
- `reader/figures/FigureInline.tsx`: two `FIGURE_FRAME` doc comments that were only a stage id ("RW5c (§6.6).", "RW5d
  P1.") now say what their entry is for (`rebuild`, `fromYourBooks`), read from `useFigures.ts`'s and the file's own
  docs.
- `today/CalmDailyRings.tsx`: "The owner-approved reading minutes" is "The sidecar's reading minutes to close".
- `sketch_engine.c`: the tick budget's "(measured, review file)" is "(measured)"; the review file was not named, so no
  pointer was lost that a reader could follow.

### Where wave S stopped

The whole scope is handled: last file `apps/learnloop-tauri/sketch-engine/build.py`. Every non-test TS/TSX file of
`apps/learnloop-tauri/src/` from `screens/desks/pads/ClipAccumulatorRail.tsx` on, the stylesheets, `sketch_engine.c`
and `build.py`. With wave Q and R this finishes the desktop frontend's non-test source. Left: the desktop's tests (476
test files and snapshots at wave Q's count, 406 flagged, 994 flagged blocks; their provenance is mostly in test names,
which are data), `tauri/other` (`sketch-frame.html`, `vite.config.mjs`, `vite.browser.config.mjs`,
`sketch-engine/markdown/build.mjs`: 4 flagged blocks), and the data-string follow-ups of waves Q to S. Commits:
`6892785bef` the desks' second half, `f856654071` feedback, lessons and practice, `5e8cccc0fa` the Reader's components,
`8e764f8e82` a lint fix in `ScopedSource.tsx`, `566ff3210a` the Reader's smaller modules, `59e38d6952` its largest
hooks, `107f08fc9e` its figures (with the bare section citations of ten earlier Reader modules), `aba0aa28c2` Today,
Under the hood and the workbench, `551f455388` a lint fix in `RichFigure.tsx`, `c5dba57a11` the stylesheets,
`549dcd6ad2` the sketch engine's sources, then this record. No vault note was regenerated.

### Checks

Each in a 4 GB scope (`MemoryMax=4G`, `MemorySwapMax=1G`), one at a time, on committed code, in
`apps/learnloop-tauri/`:

- `npx vitest run … --maxWorkers=2`, run 1 (every test in `src/screens/desks` and `src/styles`, plus
  `components/InboxStrip.test.tsx`, `app/keymap.test.ts`, `app/shellChrome.test.ts`, `copy/denyList.workbench.test.ts`,
  `components/HeldNotice.test.tsx`, `components/InspectorLearnerParts.plainWords.test.tsx`,
  `screens/attentionBudget.test.tsx`, `screens/retryWiring.test.tsx`): "Test Files  135 passed (135)", "Tests  1164
  passed (1164)".
- Run 2 (every test in `src/screens/reader`, `feedback`, `knowledgeMap`, `lessons`, `practice`): "Test Files  172
  passed (172)", "Tests  1937 passed (1937)".
- Run 3 (every test in `src/screens/today` and `workbench`, and the top-level tests of `src/screens`): "Test Files  92
  passed (92)", "Tests  993 passed (993)".
- `npm run typecheck`: exit 0, no error.
- Python, `-n 2 -m "not arc_close"`, one run of 20 files (`test_desktop_rpc_contract.py`, `test_ux_walk_harness.py`,
  `test_figure_view_label_codes.py`, `test_notes_never_read.py`, `test_public_tip_guards.py`,
  `test_reader_pdf_selection.py`, `test_reader_rd1_model_parity.py`, `test_workbench_text_gaps.py`,
  `test_figure_label_wording.py`, `test_figures_fix_round4.py`, `test_figures_scope_redesign.py`,
  `test_reader_intentions.py`, `test_reader_rw1c_review.py`, `test_rw5c_display_twins.py`, `test_rw5c_katex_tree.py`,
  `test_sketch_engine.py`, `test_sketch_sandbox_review.py`, `test_sketch_hostile.py`, `test_ux_phase4_feedback.py`,
  `test_causal_repair_sidecar_rpcs.py`): "1086 passed, 2 skipped in 66.76s (0:01:06)"; `test_architecture.py` alone:
  "18 passed in 23.37s".

### Slips, and how they were caught

- Twice a removed parenthesis left a comment reading as a CSS declaration: "with no animation (K14): the jump" in
  `ScopedSource.tsx` and "on an animation (spec §8.5): the note" in `RichFigure.tsx` became "animation: ...", which
  `attentionBudget.test.tsx`'s lint reads as a style. The test runs caught both; each was reworded in a commit of its
  own (`8e764f8e82`, `551f455388`), and every commit was then searched for `animation`/`transition` followed by a
  colon in a comment of the Reader's files.
- `hard.py` counts a bare `§` as a soft word, so blocks whose only provenance was "(spec §13.1)" or "(UX §4.12)" were
  not in its output; `secscan.py` found 25 across the Reader's files (13 of them in modules already committed), all
  fixed in the figures commit, and every later group was scanned with it before its commit.
- A partial-line `apply.py` entry that joins two lines, or whose new text runs longer than the old, can put a line
  past 120 characters: about ten did (`pads/model.ts`, `reader/activity.ts`, `reader/useSidePane.ts`,
  `reader/DoseOffer.tsx`, two in `reader/useReaderInquiry.ts` and others); the long-line check after every spec caught
  each, and the paragraph was reflowed by hand.
- An entry deleting a parenthesis at the start of a continuation line ("(Codex review F2): Keep leaves ...") would
  leave the line starting with ":" or ";"; about fifteen such entries were rewritten to span the line before, before
  their spec was applied (the punctuation check after every spec found none left).
- `view.py`'s output was filtered with `grep -v "0 flagged)"`, which also drops the headers of files with 10, 20 or 30
  flagged blocks (their blocks still showed); the file of each block was confirmed by path in the spec.
- The figures commit's message said "nine" earlier modules where the change touched ten; the message was amended
  before anything else was committed (message only, no tree change).
- Vitest run 2 covered 172 test files, past the roughly 150 the run was to stay under; it passed in 75 s with no
  memory trouble, but the split should have put `practice` and `feedback` in run 3.
- No code or data string changed in any commit: the proof held each time.

## Wave T

Scope: the first batch of `test_*.py` files, at base `1d282203cc` (origin/main), in the order of
`~/.cache/learnloop-csweep/t/order.list`: from `tests/test_action_kinds_complete.py` to `tests/test_commitments.py`
(212 files, every one read; 155 edited). The method, the proofs and the decisions are waves O's and P's (tooling
copied to `~/.cache/learnloop-csweep/t/`, base moved to `1d282203cc`), with these points for test files:

- no name changed: files, functions, fixtures, classes, markers and parametrize ids keep their names even when they
  carry a stage id (`test_ad1_fix_round4.py`, `test_ad23_fix_r8.py`, `test_f4_every_seeded_solution_needs_exactly_one_route`,
  the `m1_`/`r1_`/`u1_`/`c1_` tests of `test_approach_maps.py`), because node ids seed pinned draws and ledgers and
  docs cite them. No string literal that is data changed (assert messages, parametrize ids, `match=` patterns,
  fixture text, expected outputs, the scripts some tests write into a temporary file);
- before any edit, every way a test or script reads another test file's text was looked for. `show.py` flagged 25
  of the 212 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`; every hit reads
  `src/`, `scripts/`, `pyproject.toml` or a fixture under `tests/fixtures/` (`test_ad23_inversion.py` and
  `test_codex_output_schema.py` call `inspect.getsource` on `src/` modules and functions; the latter's models are
  `src/`'s), never a test file's own text. Across `tests/` and `scripts/`: `test_notes_never_read.py` reads every
  `tests/*.py` for two tokens no rewrite names; `test_test_layout.py` reads imports; `test_sqlite_file_copies.py`
  counts copy calls in code lines (comment lines skipped); `scripts/affected_tests.py` traces imports;
  `test_structure_ratchets.py`, `test_cli_help_snapshot.py` and `test_identity_pins.py` read `__doc__` or argv only
  for their own `--write` mains. One reader is behaviour of a kind: conftest's `basic_vault_template` builds the
  session's vault template only when some selected test file's lowercased text contains "vault"; a rewrite that
  removed the word from a file naming no vault otherwise could only make that session slower, never change a
  result (the fixture's own comment says a wrong guess is only slower). No test hashes a test file or counts its
  comment lines;
- the regression files written for a review (the adaptive difficulty `fix_round`/`fix_r`/`codex_review` files,
  `test_approach_maps.py`'s later sections, `test_ad_guard.py`, `test_ad23_contract.py`, `test_ai_compare.py`, the
  ChatGPT plan files) lose the finding ids, fix rounds, verify job ids, rulings and the commit a test "failed on";
  each docstring keeps the defect it guards against, introduced as "The defect:" where the text is a past-tense
  account of what went wrong, and "(failed before: ...)" is kept where it states the wrong value. The module
  docstrings name what the file pins and keep the pointer to the review record under `docs/reviews/`.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`):

| Group (commit) | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_action_kinds_complete` to `test_ad3_relatedness` (`4797b3fc2c`) | 44 | 43 | 432 | 370 | 62 |
| `test_ad3_subject_view` to `test_approach_maps` (`65734f4e34`) | 43 | 32 | 261 | 205 | 56 |
| `test_approach_maps_schema` to `test_causal_p2_acceptance` (`b8671af831`) | 63 | 36 | 246 | 179 | 67 |
| `test_causal_probe_commissioning` to `test_commitments` (`8789080af5`) | 62 | 44 | 210 | 127 | 83 |
| all | 212 | 155 | 1,149 | 881 | 268 |

Of the 268 kept blocks, 64 are `# noqa` directives. 39 blocks were deleted outright: the gate-id banners
(`# -- G-AD2-1 ---`, `# -- G-AD1-4 ---`, `# -- G-AD3-12 ---`, ...) in `test_ad2_model.py`, `test_ad2_serving.py`,
`test_ad3_dose_arm.py`, `test_ad3_subject_view.py` and `test_adaptive_difficulty_ad1.py`, which said nothing but the
spec's gate number (each test's name and docstring say what it pins). The 57 files read and not edited are listed in
`~/.cache/learnloop-csweep/t/unedited.list`; their flagged blocks are directives, version tags, ledger rows, the
vault's owner, the predecessor and successor, and domain words (FSRS "review", "landing" as a transcription
landing, "today's rule").

### Kinds of rewrite

- Stage ids that stood for a feature now name it: AD1/AD2/AD3/AD23 (adaptive difficulty, its migrations by number),
  DL1/DL2 (the daily plan, the intent control), H0/H1/H2a (adaptive hints, approach maps, the adaptive hint writer),
  T1 (the plan-first transport), T6 (source retrieval), CA2 (the Reader's one-ask successor, `ONE_ASK_ALGORITHM_VERSION`),
  RW5d (show me figures), mobile PR-4 (the attempt-content successor, mvp-0.37), KM4 (the mechanism vocabulary),
  RO5 (the randomized check arm, the stop coin), IH5 (the failed policies' share), TE1/TE3a/TE6 (the Teacher), C2
  (the k-sample diagnostician's cost in `test_agent_run_tokens.py`), "Slice 1 M2" (blind grading and diagnosis),
  PF-b (PF generation). In `test_architecture.py` the writer-table groups keep their feature and migration number:
  "Reader workbench RW3b: passage_links ... (migration 215)" is "Reader workbench: passage_links ... (migration 215)".
- Spec sections, gate ids outside the pre-registered simulations, decision ids (`D8`, `D18`, `D20`), question ids
  (`Q1`, `Q4`), amendments where the reason is stated (`amendment A10: the band-mode criterion needs answers on A`
  keeps its reason), "Option B", "E2", "the AD23 redesign, round 2", "Phase 2"/"P0.x"/"P1 step 3" headers, and
  dated owner decisions went.
- Examples:
  - `test_ad1_fix_round4.py`: `"""V1: the job's guard kept the vault object ...` is `"""The defect: the job's guard
    kept the vault object ...`; the module's "the whole-stage Codex verify's findings V1-V3 and V5, fix round 4
    (orchestrator)" names what the four groups pin.
  - `test_ad23_migration.py`: "Since curriculum C0a's 222 the head is 222: such a vault holds 215-222 without 214",
    beside an assertion that the vault reached 248, is "Such a vault holds every migration through 248 but 214".
  - `test_ad23_successor.py`, `test_attempt_content_state_successor.py`, `test_batch3_landing.py`,
    `test_cold_retry_reschedule.py`: the lists of later successors ending "(the latest)" at mvp-0.37, mvp-0.40 or
    mvp-0.43, beside assertions that the latest is mvp-0.87, now say that the later tags keep the successor.
  - `test_activity_substrate.py`: "Before the fix (no UNIQUE index, plain SELECT-then-INSERT) two racers each passed
    the SELECT and inserted" is "Without the UNIQUE index (a plain SELECT-then-INSERT), two racers would each pass
    the SELECT and insert".
  - `test_ai_config.py`: "P0.5 cutover: new vaults default to the current tag (spec §7.2). Since the owner's
    2026-10-12 decision that is LATEST_ALGORITHM_VERSION (mvp-0.12: ...)" is "New vaults default to the current
    tag, LATEST_ALGORITHM_VERSION."
  - `test_characterization_*.py`: "Characterization tests (P0.0, spec_p0_measurement_correctness.md §2): ... When
    P0.x intentionally changes behavior, ..." is "Characterization tests: ... When a change intentionally changes
    behavior, ...".
  - `test_approach_maps.py`: the banners "Codex review of H1 (job 20261018-...)" and "Fix round 2 (orchestrator,
    after Codex job ...)" to "Fix round 6" name what each section tests ("answer leaks, routes, revisions and the
    durable claim", ..., "symbol case, stated values and decimals"); the quantity table's row notes "round 4:
    mismatch" are "was mismatch", as the next table's notes already read.
  - The legacy Codex lockdown note in four CLI test files and two capture files loses "(hardening round 2, H3)".
- Two comments named the owner's vault by name and with its numbers (`test_ad_guard_reachable_reads.py`: "The
  owner's probability vault failed ``upgrade --to mvp-0.35``"; `test_causal_p2_acceptance.py`:
  "``fixtures/linear_algebra`` carries 22 attempts and ZERO ``derived_state_rebuilds`` rows"); both now say "a vault"
  and keep the reason.

### Stale claims fixed

- `test_ad3_dose_arm.py`: the Reader's fixed map is `tests.ad1_reading_opportunities_helpers.FakeMap`, not
  `tests.test_ad1_reading_opportunities.FakeMap` (the import already reads the helper).
- `test_ad23_migration.py`: the head after 214's absence is 248, not 222 (above); the head fixture "holds 214 with
  main's 215-220" now holds 214 among the later migrations.
- `test_ad23_successor.py` and the other successor chains: "(the latest)" beside an older tag (above).
- `test_ad_epoch.py`: "the pre-redesign tree (fail-before)" and "the round-1 tree (96c23b28a), so each fails there"
  now say the cases use only entry points the code had before the epoch.

### What was kept, and why

- `# noqa` directives (64 blocks).
- The pre-registered simulation gates' ids (`G-AD2-7` to `G-AD3-15` in `test_ad23_sim.py`, `G-AD3-6` in
  `test_ad3_6_registered_truth.py` and `test_ad3_subject_view.py`'s replay part, the `-- AD2 --`/`-- AD3 --`
  banners of the sim file): they name the gates of the pre-registration record
  (`docs/reviews/adaptive-difficulty-ad23.md` §1.5-1.9) whose figures the strict xfails and the registered-truth
  pins compare, and the smoke file's parametrize ids (`AD2-7`, ...) are data.
- Ledger row pointers (`D-2`, `D-7`, `D-10`, `D-11`, `D-12`, `D-16`, `H3-R7`, `H3-R24`, `H3-R25`, `H3-R26`, `H3-R29`),
  checked against `docs/reviews/refactor-bug-ledger.md`.
- Record pointers under `docs/reviews/` (the AD1 and AD23 review records, `ad-denial-log.md`,
  `k2-ingestion-strategy-2026-11-11.md` §3.1 with its crash windows `W2`-`W6`, `refactor-k3.5.md`,
  `cold-retry-after-assist.md`, `mobile-pr2-content-sync.md`, `reader-rw6b-p2-digest-card.md`,
  `fix-codex-sandbox*.md`, `followups-oct31.md`, `algorithm-mvp-0.62.md`).
- Names the code uses: `PF-c` (`outcome_contract.py`), the mint gate `D2` (the CLI's own output), the E0 experiment,
  the M1 review run, the `C4` history, the `G2` evaluator where it is called the successor evaluator, the run names
  `R1`/`R2` of `test_ad23_contract.py`, the plan's phases 2 to 4 in `test_ad23_inversion.py`, the steps of the
  causal acceptance walk ("step 8b"), the causal test files' `p0`/`p1`/`p2` names, version labels (`v3` to `v8` of
  the canonical projection, `mvp-*` tags), migration numbers stating a schema fact, the commit `88607cb3fe` the
  Codex config's expected values were taken at.
- Dates inside a test's own fixture timeline (`test_check_delivery.py`'s "moved to Nov 12").
- The vault's owner (the owner's CLI, an owner verdict in the ledger, "until the owner adopts a coupling version"),
  the predecessor and successor, and "Codex" as a provider or transport.
- `test_authoring_contract.py`'s incident id (`01KYH9F2...`): it identifies the payload the fixture is a scrubbed
  copy of.

### Where I was unsure

- `test_ad1_fix_round6.py`: "On c6dd14a29 the guard confirmed before the outer gate, and nothing confirmed after the
  receipt" is now "A guard that confirmed before the outer gate, with nothing confirming after the receipt, would
  miss a reload between": the consequence is inferred from the test's own description, not run.
- `test_ad_guard.py` (the referencing child's non-key column): "On SQLite 3.53.1 the statement was refused before
  too, but only by the foreign-key check's own read ..." is stated in the present ("the foreign-key check's own
  read refuses the statement anyway, but SQLite authorizes that read after the subquery's SELECT"); not re-run on
  another SQLite.
- `test_architecture.py`: "Slice A Phase 5a (PF-b)" is "PF generation" (the tables are `pf_candidates`,
  skeletons and fingerprints); "Slice 2 T1" and "Slice 2 T6" now name the tables only.
- `test_causal_activity_policy.py`: "the deliberate divergence from spec §7" is "a deliberate divergence from the
  causal spec"; which spec the section was in is my reading.
- `test_agent_run_tokens.py`: "C3" (the augmentation's k-sample diagnostician) is named by what it does; the k=3
  default is the test's own.
- `test_ad_z_panel_rates.py`: "every item since H6" is "no writer labels a new item", from
  `docs/reviews/algorithm-mvp-0.84.md`'s account of H6 (the label writers removed).

### Data strings left for the follow-up

- `test_ad23_contract.py:222` "learned coupling is off by default (owner decision)" and `:281` "a late uptake
  callback writes nothing (F36)" (assert messages).
- `test_ad23_migration.py:98` "214 alters only the AD1 receipts it stamps" (assert message).
- `test_ad_guard_reachable_reads.py:156` "... (CARVE_OUTS: AD1's mastery_ekf comparator, ...)".
- `test_causal_p2_acceptance.py:330` "the cold retry must fire the §6.2 verification".
- `test_ad3_relatedness.py:28` the sentinel `SENTINEL-AD3-4-ZQX` (a planted value; harmless).
- `test_codex_transport_retired.py:89`: the expected refusal text "... (plan-first transport, owner decision
  2026-10-21) ..." is `src/`'s message, matched here; it changes with `src/`.
- `test_ad23_sim_smoke.py:19-33`: the parametrize ids `AD2-7` to `AD3-15` (node ids; gate ids, kept above).

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every changed file, after the fourth commit):

    proof: 155/155 files comment/docstring-only vs 1d282203cc

The only files changed are those 155 `test_*.py` files (`git diff --name-only 1d282203cc HEAD` lists no other file
before this record); `ruff check` on them: "All checks passed!" at each commit (`commit.sh`). Each added line was
checked for the 120-character limit and for a closing-quote line added or removed; one reflow in
`test_ad23_contract.py` was given a range that had moved by a line and wrapped `_contract`'s `def` line into its
docstring (the proof would have refused it); it was caught on reading the output and rewritten by hand before
anything was committed. After that no reflow helper was used: long lines were rewrapped in the edit itself.

Tests: the edited files themselves, at most 20 per run, `-n 2`, `-m "not arc_close"`, in a 4 GB scope
(`MemoryMax=4G`, `MemorySwapMax=1G`), one run at a time (`runseq.sh`), on committed code with no edit to a file
while a run including it was going; `test_architecture.py` alone.

- group 1 (75 edited files, four runs): "191 passed, 6 skipped in 17.87s"; "344 passed, 3 skipped in 69.38s";
  "396 passed in 136.56s"; "431 passed, 19 warnings in 43.80s";
- group 2 (80 edited files): `test_architecture.py` alone "18 passed in 27.53s"; then "228 passed, 4 skipped in
  44.94s"; "314 passed in 33.69s"; "237 passed in 24.13s"; "546 passed, 2 skipped in 27.82s";
- the tests that read test files' text or imports (`test_test_layout.py`, `test_notes_never_read.py`,
  `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`,
  `test_affected_tests.py`): "42 passed in 41.63s";
- in all, 2,747 passed, 15 skipped, nothing failed. `test_identity_pins.py` and `test_lesson_steps_ls2_census.py`
  were not run: neither is in this wave's files nor reads them.

### Where wave T stopped

All 212 files of `~/.cache/learnloop-csweep/t/order.list` are handled; the last is `tests/test_commitments.py`.
Commits: `4797b3fc2c`, `65734f4e34`, `b8671af831`, `8789080af5`, then this record. No vault note was regenerated
(the landing does that). The tooling (`commit.sh` with `BASE=1d282203cc`, `show.py`, `tally.py`, `strscan*.py`,
`chk.sh`, the edit scripts under `specs/`, `runseq.sh`, the run lists and logs) is in
`~/.cache/learnloop-csweep/t/`.

## Wave U

Scope: the next batch of `test_*.py` files under `tests/`, at base `1d282203cc` (waves A to S landed), in the order of
`~/.cache/learnloop-csweep/u/order.list`: from `tests/test_common_repair_delivery.py` to
`tests/test_facet_authority_review.py` (213 files, every one read; 181 edited; 1,160 flagged blocks). One commit per
group of files, then this record. The method, the proofs and the decisions are waves O and P's (tooling copied to
`~/.cache/learnloop-csweep/u/`: `commit.sh`, `scanall.py`, `show.py`, `strscan.py`, `strscan2.py`, `reflow.py`,
`tally.py`, `runseq.sh`, with the worktree path and `BASE=1d282203cc`; `proof.py` unchanged). New this wave: `chk.sh`
(added lines over 120 characters, and closing-quote lines removed or added, in the working diff), `fixlong.py`
(rewraps a full-line comment run that holds a line over 120 characters and prints it before and after),
`specs/hdr.py` (replaces `# -- <id> ----` section headers by a title, keeping each line's length), `extra.py` (a
second scan per group for words the tally's regex misses: "verify", "reopened", "findings", "landing", "on main",
"stage", bare step ids) and `kept.py` (the kept blocks that are not directives, for a second read). Every replacement
was written by hand as a `rep()` spec under `specs/` (`u01.py` to `u29.py`) and read in the diff.

- No name changed: test files, functions, fixtures, classes, markers and parametrize ids keep their names even when
  they carry a stage id (`test_curriculum_c1_fix_round2.py`, `test_e0_review_round4.py`, `test_f1_*`, `test_h2_*`,
  `test_m10_*`, `test_k5_12_*`, `test_gc1_*`, `test_dl2_rw4b_keyed_pick_check.py`), because node ids seed pinned draws
  and ledgers and docs cite them. No data string changed (assert messages, skip and xfail reasons, expected report
  headings); the ones that carry provenance are listed below.
- Before any edit, every way a test or script reads another test file's text was looked for. `show.py` flagged 32 of
  the 213 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`: every `__file__` is a path
  lookup (goldens, fixtures, `src/`, migrations, review artifacts), `getsource` in `test_e0_review_round8.py` reads
  two `src/` modules, and the two `BaseModel` subclasses (`test_diagnose_review_spend.py`'s `Answer`,
  `test_connection_reuse.py`'s local models) carry no docstring that changed. No file in the batch reads its own or
  another file's `__doc__`, and the one with a `--write` main (`test_effective_defaults_golden.py`) checks
  `sys.argv` only. Every file's name was looked up in `tests/`, `scripts/`, `src/` and the desktop's sources: the
  references are imports, `tests/goldens/structure.toml`'s list of stage-named test files (names), the evidence-cutoff
  census's `proof` rows (function names, read by AST), `test_sqlite_file_copies.py`'s audited copy calls (code lines)
  and `scripts/refactor_measures.py`, whose test plumbing matches code lines (`T4_DYNAMIC_PATCHES`) and whose
  head-fixture count reads lines naming the current head fixture (no touched comment names it). The stage-comment
  ratchet reads `src/` only. No test or script hashes a touched file or counts its comments.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`; a block is kept when its exact text is still in
the file):

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_common_repair_delivery` to `test_daily_plan_reentry` | 60 | 54 | 370 | 296 | 74 |
| `test_daily_plan_review_regressions` to `test_diagnostic_probe_value` | 58 | 52 | 320 | 259 | 61 |
| `test_diagnostic_review_policy` to `test_e1_worker` | 42 | 34 | 196 | 136 | 60 |
| `test_e2e_codex_mock` to `test_facet_authority_review` | 53 | 41 | 274 | 191 | 83 |
| all | 213 | 181 | 1,160 | 882 | 278 |

Of the 278 kept blocks, 71 are `# noqa` directives. The 32 files read and not edited: `test_concept_animation_service`,
`test_concept_animation_store`, `test_concept_animation_validator`, `test_concepts`, `test_confusable_concepts`,
`test_contract_readmission`, `test_data_capture_migration`, `test_data_capture_report`, `test_data_capture_successor`,
`test_debug_advance`, `test_deliverable_work_claim`, `test_diagnosis_journey_golden`, `test_display_accounting`,
`test_doctor`, `test_due_queue_golden`, `test_due_queue_stages`, `test_e1_gpu_meter`, `test_e1_harness`,
`test_e1_supplement`, `test_e1_worker`, `test_e2e_tui`, `test_episode_posterior_fold`, `test_evaluation`,
`test_evidence_config`, `test_evidence_cutoff_census`, `test_evidence_cutoff`, `test_evidence_cutoff_readers`,
`test_evidence_order_migration`, `test_exam_calibration`, `test_exam_pool`, `test_exam_pool_strata_retired` and
`test_exercise_authoring` (each `.py`): their flagged blocks are directives, version tags, the predecessor, domain
words ("follow-up", "review" as FSRS, "no longer" in a state), measurements or record pointers.

### What the ids named

- Review files whose docstring listed findings ("F1: ... was released", "Final verify F12: ...", "Identity review
  F3: ...", "Review round 4, R4-S11 (FR3-3's residue): ...", "Medium 3 (K0 to K1): ...") now state the case each test
  holds; where the finding was phrased as the defect ("a cache hit re-anchored the signal onto y1 and bound the
  inventory to B, which then counted as marked"), the rewrite says what would happen without the guard ("a cache hit
  that re-anchored the signal onto y1 ... would count B as marked"). Section headers that named only an id (`-- F7
  --`, `-- High 3: ...`, `-- Medium 10: ...`, `-- M1 --`, `-- L4 --`, `-- N2: ...`, `-- Codex review fixes --`,
  `-- fix round 5 (orchestrator rulings; Codex verify of fix round 4, F1-F4) --`) name what their tests hold:
  `test_e0_review_round1.py`'s eighteen headers, for example, became "protected text never reaches a service copy or
  a batch", "a metered request is sent and reserved at its output budget", ... "vector stores: torn appends, cached
  queries, concurrent writers"; `test_compare_sources_keep.py`'s round headers became "a keep reached through another
  ask or the tutor; source objects on every read" and so on.
- Stage ids that stood for a feature name it, as wave P did: C0a/C0b/C1/C2/C2b/C3 (the coverage judge, the
  deliverable's scope and path, the curriculum's path in the plan, the linked notes, the vault's notes, the syllabus
  scoping), RW7a/RW7b (the reading paths, the reading guide), CA3/CA4/CA5a/CA6 (the compare scope, the table by
  point, the correspondence, side by side), RW4a/RW4b/RW4d (the library compare and its keep), RW5d P2 (the sketch
  tier), RW6b (the Reader's automatic follow-ups), DL0/DL1/DL2 (the start, the daily plan, the intent control), RO5's
  check arm (the randomized check arm), A1/A6 in the measurement tests (conjunctive items, trace observations), A4/A5
  (contrast pairs, discrimination profiles), §3.0 (the persona gate), A6 in the diagnosis tests (a surfaced belief's
  withdrawal), C1a (the narrow rule), T6 (the source-retrieval tutor), U4's rule (`from_furthest`, the
  furthest-reading order), Slice 2 T5/T7/R3, Phase 1/5a/5b and Slice 1 M2 in the embedding tests (the concept and
  repair recipes, the neighbours, fields per kind, the facet/item recipes, the skeleton recipe, the dossier fields,
  the diagnosis split's database-backed kinds), M2/M2a (the phone), S1.4a (embeddings on). Gate ids (G2, G3, G9-G13,
  G18, G43, G-C1 to G-C4) became the guarantee: "finite", "learner picks win", "no origin, no filter", "no keep, no
  write", "no request names exam material".
- Spec sections, plan items, option and question ids, ledgers of a review ("§5.8.2", "§3.A4", "plan item 6.4",
  "spec_p4 §6, §16.3", "design §A.2", "invariant 11", "Q10, option a", "owner Q7", "the review's T61-4", "U-028",
  "(ING §2.2)"), refactor steps and arcs ("refactor step J3", "refactor C4", "Arc B close fix round", "D2a",
  "refactor B1"), reviewer names ("Codex review F5", "Sol verify V2 (ruling R3)", "the orchestrator verified"), and
  dated owner decisions ("owner 2026-10-23", "(owner, 2026-10-13)", "Owner decision P6", "Re-plan 2026-10-22") went;
  where a sentence quoted the spec, the quote became a plain statement.
- History phrased against a fix ("Before the fix ...", "Pre-fix ...", "used to ...", "as before", "today's",
  "landed on main") states the invariant: `test_effective_observation.py`'s "Before the fix ``certainty_lcb`` only
  averaged Dirichlet DRAWS ..." is "Were ``certainty_lcb`` to average only Dirichlet DRAWS ... a uniform
  interpretation would leak positive certification mass"; `test_daily_loop_reentry_cap.py`'s "Daily-loop audit
  2026-10-11: the welcome-back "N refreshers" did not limit the queue" is "The welcome-back "N refreshers" limits the
  queue"; `test_evidence_reading_successor.py`'s "mvp-0.60, today: replay read 0.0 as missing ..." is "mvp-0.60:
  replay reads 0.0 as missing ...".

### Stale claims fixed

- `test_daily_plan_kill_switch.py`: "``router.enabled`` does not exist on this base (router R0/R2 are unmerged), so the
  router rows plug a fake router chooser into the §6.8 seam exactly as R2 will" (the file tests `router_on` itself) now
  says the fake chooser plugs into the plan's policy seam where the router's own chooser plugs in.
- `test_e0_review_round4_followup.py`: the docstring's "the paid run refuses to start unless the Codex tool lockdown
  ... and E0's Codex roles run through its locked-down turn" (its own test builds no Codex client) and the comment
  "only the system arms' OpenRouter Haiku route is pending verification" (the next assertion finds no unverified
  price) now say what holds; `test_e0_review_round5.py`'s "(price pending verification)" and "two different
  labellers" likewise (both label passes are Sonnet 5.5, independent requests).
- `test_e0_budget.py`: "$25 across every paid call" (the cap the test asserts is 40) is "one cap across every paid
  call".
- `test_diagnostic_probe_value.py`: "the successor's pure probe evaluator (G2 step 4, unserved)" (the probe router's
  learner lane serves it, as the same file's import pin says) lost "unserved".
- `test_diagnosis_input_provenance_landing.py`: "the follow-up ("one context capture point") fixes" now names the
  capture tag the next paragraph already called it.

### What was kept, and why

- `# noqa` directives (71 blocks); version tags and the floor terms; the algorithm predecessor and successor; the
  vault's owner, the owner lane and the owner's vaults; "follow-up" and FSRS "review" as domain words.
- Ledger row pointers (`ledger H6-2`, `D-4`, `D-5`, `D-8`, `D-17`, `RDX-8`, and the evidence-reading file's `G3-1`,
  `ER-2`, `K5-3`, `K5-8`, `K5-11`, `K5-12` beside the tests named for them), record pointers under `docs/reviews/`
  (`exam-protection-identity.md`, `exam-protection-codex-review.md`, `curriculum-c0b-scope-path.md`,
  `diagnosis-input-provenance.md`, `refactor-g2-design.md` §4, `refactor-dfb.md` §0, `refactor-h1.md`) and the tree
  hashes a golden or a reproduction runs on (`3988cf778`, `808dc9c01`, `bbe340ce9`, `e8d261405`, `883b8da11`,
  `bfdf35d21`, `499bd3ebd`, `34d6b8abe`, `f948926d`, `a60fd8ead7`, `d154f85e`).
- Names the code itself uses: U-018 (the depth transition's structural gate, named in `cli/depth.py` and the
  parameter registry), E5/E7 (the diagnosis report's sections), Tier 1 (`tier1_decider`), router R1/R2, P1 hypotheses
  and P2 golden-path commitments, the E0/E1 experiments and their arms and rules (D0-D3, R0-R5, S1-S4, S3g), the T8
  report and its pre-registration, the M1 review run, the C3 rung, the `E4_*` anchors, C4 receipts and the
  `exam_material` rule numbers, K0/K1 as state labels in the curriculum tests.
- Access and check dates of external contracts (`test_e0_review_round7.py`'s "read 2026-10-23" for the Perplexity
  reference, the verified prices' `2026-10-21`/`2026-10-22`), the measured incidents a test reproduces (the paid run
  that failed its Perplexity canaries, plan `e0_a47534fecc49ded5`; the paid run whose backfill left 177 of 337
  records unembedded) and the owner's desktop GPU set dated 2026-10-23 in `test_e1_worker.py` (a measurement).
- `test_decider_agreement.py:39` "A T1 / text-gap executor's rendered distribution": T1 is not explained in the file
  or in `decider_judgments`, so it was left rather than guessed.

### Where I was unsure

Rewrites whose wording rests on an inference from the test body or the source rather than a line that states it
(line numbers at the fourth commit):

- `test_compare_keep_switch_off.py:61-81`: the feature names for RW7a, RW5a, C2b, CA3, CA4, CA5a and CA6 are read off
  the `set_config` key under each comment.
- `test_compare_methods.py:200`: the section header is made from the test names below it.
- `test_contract_commissioning.py:5-9` (the mechanism sentence) and `test_contract_reachability.py:3-4` ("a
  measurement found 43 such attempts").
- `test_contrast_pairs.py:352`: "D1 has proposed retiring this distinction" became "Coarsening proposes retiring it",
  from `DEFER_COARSENING` on the next line.
- `test_curriculum_c3_exam_scoping.py:8-11, 327`: G-C1 and G-C3 named from the `test_gc1_*`/`test_gc3_*` tests; what
  G-C2 was is not in the file.
- `test_daily_plan_rpc.py:65, 133` and `test_daily_plan_reentry.py:79`: "# D1 on a fresh vault", "# D3" and "# D11"
  became "the default on a fresh vault", "keep going's default" and "the re-entry's item cap", from the asserted
  values and the module docstrings.
- `test_curriculum_c1_plan_follows_path.py:212`, `test_exam_protection_landing.py:1, 5, 68` and
  `test_exam_protection_identity.py:1139`: "U4's rule/reading step/order" as `from_furthest` and the furthest-reading
  step, from `_step(c1, from_furthest=False)`.
- `test_depth_transition.py:245`: "step-7 events" as milestone/transition events, from the comment above it.
- `test_diagnosis_adjudication.py:511`: "The join key B4 compares" became "an evaluation compares".
- `test_diagnosis_embeddings.py:117` and `test_diagnosis_reports.py:193`: "S1.4a on" as embeddings on (the reports
  vault calls `enable_embeddings`; the embeddings test's vault was not traced further).
- `test_diagnostic_augmentation.py:193`: "the shipped C3 rung" became "the default C3 rung"; the clause about an
  unwound promotion went.
- `test_diagnostic_pack.py:90`: "(U-028 provenance)" became "(provenance)"; U-028 is in no source file.
- `test_e0_budget.py:39`: "# owner raised the cap, 2026-10-22" became "# the pinned cap, above the $25 envelope".
- `test_demonstrated_needs_certification_not_a_number.py:1`: "WB3's labels" as the desks' labels (the reading path,
  the knowledge map and the wrap-up named below it).

### Data strings left for the follow-up

- `test_compare_keep_switch_off.py:119`: the skip reason "RW4d's RPCs do not exist on the base tree".
- `test_daily_plan_kill_switch.py:135`: the strict xfail reason "D2b2 finding (ledger D-17): RO5's randomized check is
  gated on [router_objective] alone ... DL1's pair never had".
- `test_diagnosis_input_provenance_landing.py:210, 212`: `F2_REASON` and `F3_REASON`, "final verify F2 (reopened):
  ..." and "final verify F3 (reopened): ..." (strict xfail reasons).
- `test_data_capture_landing_review.py:197`: the assertion message "past the sweep's window (R6)".
- `test_diagnose_review.py:292`: the expected heading "# Slice 1 M1 offline review report", which is
  `diagnosis/offline_review/report.py:959`'s output (and `diagnosis/split/reports.py:300` writes "# Slice 1 M2
  report"): a source change first.
- Test names carrying stage or finding ids are names, kept by rule (`test_f20_*`, `test_h1_*`, `test_m14_*`,
  `test_k5_12_*`, `test_every_metered_pin_carries_exactly_the_orchestrator_verified_price`, ...).

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every changed file, after the fourth commit):

    proof: 181/181 files comment/docstring-only vs 1d282203cc

The only files changed are those 181 `test_*.py` files. `commit.sh` ran the proof and `uv run --no-sync ruff check` on
each group's files before its commit ("All checks passed!" each time). Tests, each run at most 20 files, `-n 2`,
`-m "not arc_close"`, in a 4 GB scope (`MemoryMax=4G`, `MemorySwapMax=1G`), one at a time (`runseq.sh`), on committed
code with no edit to a file while a run that included it was going. The runs are every edited file itself (181),
then the tests that read other files' text, then the three tests run alone:

- first group (54 files, three runs): "484 passed in 78.24s (0:01:18)"; "173 passed in 72.82s (0:01:12)"; "155
  passed, 9 skipped, 1 xfailed in 50.85s";
- second group (52 files, three runs): "337 passed in 45.43s"; "338 passed in 76.12s (0:01:16)"; "215 passed, 2
  xfailed in 34.36s";
- third group (34 files, two runs): "237 passed in 22.70s"; "233 passed in 31.19s";
- fourth group (41 files, three runs): "202 passed, 1 xfailed in 56.11s"; "357 passed in 58.46s"; "114 passed in
  14.82s";
- `test_test_layout.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_sqlite_file_copies.py`,
  `test_notes_never_read.py`, `test_affected_tests.py`, `test_cli_help_snapshot.py`,
  `test_config_digests_are_provenance.py`, `test_evidence_cutoff_census.py`: "79 passed in 76.61s (0:01:16)";
- `test_architecture.py` alone: "18 passed in 27.59s"; `test_identity_pins.py` alone: "376 passed in 17.50s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 24.09s";
- in all, 3,327 passed, 9 skipped, 4 xfailed (the strict xfails the files declare), nothing failed.

### Slips, and how they were caught

- Several rewrites ran past 120 characters (`test_contrast_pairs.py`, `test_coverage_rollup.py`, the curriculum
  landing and follow-up files, `test_daily_plan_build.py`, `test_daily_plan_kill_switch.py`, the review regressions,
  `test_deferred_regrade.py`, `test_exam_protection_identity.py` and others, mostly where "RO5's check arm" became "The
  randomized check arm"); `chk.sh` after every spec caught each, and the paragraph was rewrapped (`fixlong.py` for
  comment runs, `reflow.py` or by hand for docstrings) and read.
- One `reflow.py` call on `test_daily_loop_start_minutes.py` pulled a docstring's closing quotes onto its last text
  line; `chk.sh`'s closing-quote count showed it at once and it was put back before the commit. No other closing-quote
  line moved.
- A spec entry in `u27.py` replaced a line with itself and matched nothing; `rep()` refused the whole file before
  writing, and the entry was removed.
- The `(E0 admission refuses unverified prices; fix round 4)` line was first fixed in a few E0 files only; a grep over
  `tests/` found it in two more before the third commit.
- The tally's regex misses "verify", "reopened", "findings", "landing", "on main" and "stage <name>"; `extra.py` run
  over each group before its commit found about a dozen more blocks (in `test_diagnosis_input_provenance*.py`,
  `test_dual_authority_administration.py`'s test docstrings, `test_data_capture_a4_delayed_completion.py`,
  `test_e0_review_round3.py`, `test_evsi_multisim.py` and others), rewritten in the same commits.
- The fourth commit's message first named U-018, which is in the second group; it was amended before anything else was
  committed (message only).
- No code or data string changed in any commit: the proof held each time.

### Where wave U stopped

All 213 files of `~/.cache/learnloop-csweep/u/order.list` are handled: the last file is
`tests/test_facet_authority_review.py`. Commits: `0f94530cb4` (test_common_repair_delivery to test_daily_plan_reentry),
`47f5cf9d2d` (test_daily_plan_review_regressions to test_diagnostic_probe_value), `b04294bab9`
(test_diagnostic_review_policy to test_e1_worker), `8da1465310` (test_e2e_codex_mock to test_facet_authority_review),
then this record. No vault note was regenerated (the landing does that).

The tooling (`chk.sh`, `fixlong.py`, `extra.py`, `kept.py`, the specs under `specs/`, `commit.sh`, `tally.py`,
`runseq.sh`, the run lists and logs) is in `~/.cache/learnloop-csweep/u/`.

## Wave V

Scope: the second batch of `test_*.py` files, at base `1d282203cc` (origin/main; the branch is stacked on wave T's
record, `14643ffff8`, and none of these files changed in between), in the order of
`~/.cache/learnloop-csweep/v/order.list`: from `tests/test_facet_belief_successor_derivation.py` to
`tests/test_ih5_successor.py` (224 files, every one read; 192 edited). The method, the proofs and the decisions are
waves O's, P's and T's (tooling copied to `~/.cache/learnloop-csweep/v/`, base `1d282203cc`), with T's points for test
files: no name changed (files, functions, fixtures, classes, markers and parametrize ids keep their stage ids:
`test_followup_fg1c_codex_review.py`, `test_hint_h2a_review_round3.py`, `test_ih2_lessons_compete.py`,
`test_r2_f1_...`, `test_cr_f3_...`, `test_f5_...`), and no string literal that is data changed.

### What was checked before editing

`show.py` flagged 26 of the 224 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`.
Every hit reads `src/`, `migrations/`, `apps/learnloop-tauri/src/api/dto.ts` or a golden under `tests/fixtures/` or
`tests/goldens/` (`test_field_boundaries.py`, `test_figures_migration.py`, `test_figure_requests_migration.py` and
`test_followup_fg1c_r1_exposure_independence.py` call `inspect.getsource` on `src/` modules;
`test_first_questions_arrive.py` defines a one-field pydantic model with no docstring), never a test file's own text.
`test_identity_pins.py` reads only `sys.argv` for its `--write` main, not `__doc__`. Across `tests/` and `scripts/`
the readers of test files are the ones wave T listed (`test_notes_never_read.py` for two tokens no rewrite names,
`test_test_layout.py` for imports, `test_sqlite_file_copies.py` for code lines, `scripts/affected_tests.py` for
imports, conftest's "vault" guess); none reads a docstring or a comment as data.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`):

| Group (commit) | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_facet_belief_successor_derivation` to `test_figure_rich_review_fixes` (`1b9f532c5f`) | 55 | 48 | 273 | 193 | 80 |
| `test_figure_rich_rpc` to `test_followup_journey` (`4c6dc728af`) | 40 | 35 | 226 | 189 | 37 |
| `test_followup_live_shape` to `test_goal_series` (`6d6d48c84c`) | 55 | 43 | 188 | 137 | 51 |
| `test_golden_path_assessment` to `test_hint_evidence` (`507c9b2d1c`) | 36 | 31 | 221 | 173 | 48 |
| `test_hint_feedback_texts` to `test_ih5_successor` (`0071fcece5`) | 38 | 35 | 250 | 180 | 70 |
| all | 224 | 192 | 1,158 | 872 | 286 |

Of the 286 kept blocks, 91 are `# noqa` directives. No block was deleted outright: the pure-id banners
(`# --- F13 ---`, `# -- R10 ---`, `# --- §9.4 line 1 ---`, `# -- Codex review (2026-10-15): F1-F4 ---`) were given
the name of what their section tests instead (`"different kind" is its own input`, `a draft that echoes a reserved
question gets one retry`, `a draft cannot pin; confirm mints v1 once`, `another facet, no contract, cold outcomes, no
administration`). A banner keeps its original width (the helper pads or trims the dashes); a few in the instruct
hand-off files were 121 to 123 characters at the base and stay so. The 32 files read and not edited are listed in
`~/.cache/learnloop-csweep/v/unedited.list`; their flagged blocks are directives, version tags, ledger rows, the
predecessor and successor, "review" as registry review, and "today's" as the current day.

### Kinds of rewrite

- The review-regression files (the figure files `*_codex_review.py`, `*_fix_round*.py`, `*_review_fixes.py`,
  `*_rereview_fixes.py`; the follow-up batch files; `test_hint_h2a_review*.py`, `test_hint_h2b_*.py`,
  `test_hint_telemetry.py`'s later sections; `test_held_grade_evidence.py`; `test_ih2_offer_ceiling_and_unseen.py`;
  `test_ih3_phone_host.py`) lose the finding ids (`F1`-`F18`, `V1`-`V4`, `W1`-`W5`, `M3`-`M6`, `R2-m4`, `S1`-`S6`), the
  fix rounds, the verify job ids, the rulings and "Codex's reproduction". Each docstring keeps the defect it guards
  against, introduced as "The defect:" where the text was a past-tense account of what went wrong ("F9: before the fix
  the pending line vanished with no explanation" is "The defect: the pending line vanished with no explanation"). The
  module docstrings name what the file pins and keep the pointer to the review record under `docs/reviews/`.
- Stage ids name the feature: RW5a/RW5b/RW5d (the Reader's figures, offers and panels, Show me), P1/P2b/P3/P4b/P5 of
  Show me (figure requests, the rich tiers, figures as help, the Teacher's visuals, the prefetch), RW1c (the Reader
  tutor), RW4a/RW4d/RW7a/RW7b (the organizer, kept comparisons, reading paths), FG1/FG1c/FG1d (the follow-up
  generation, the hypothesis marks), H0/H1/H2a/H2b (the hint telemetry, the approach maps, adaptive hints), IH2-IH7
  (lessons compete, learner preferences, the failure share), TE1/TE1b (the Teacher, the lesson suggestions), Slice 2
  T1/T5 (the matching package, graph nominations), Slice 1 M2 (blind grading with a separate diagnosis), C2b/C5 (the
  vault's notes, note gaps), KM4 (the mechanism vocabulary), RO §8.1 (the router objective's probe interface), PR-7
  (the host's queue revision). Migration numbers stay, without "landed as", "renumbered" or "at landing".
- Spec sections (`§16`, `§9.4 line 3`, `§12.3.1`), gate ids (`G-SM1` to `G-SM30`, `G-H1` to `G-H17`, `G21`, `G41`),
  decision and question ids (`D9`, `Q21`, `A.4`, `U-033`), "owner decision 2026-10-12" and the other dated owner
  decisions, "P0.2"/"P0.4"/"P1 step 6"/"P2 step 3" headers, and "follow-ups batch 6 (C)"/"Nov 2 (b)" labels went.
- Examples:
  - `test_facet_identity_actions.py`: `"""Facet locks no longer block merges (owner, 2026-10-12).` is `"""Facet
    locks do not block merges: there are none.`; "(two lock arms that refused this merge under the strict policy)" is
    "(two arms a strict lock policy would refuse this merge on)".
  - `test_facet_state_write_on_change.py`: "It used to DELETE both facet tables and re-INSERT every row, so a reload
    with nothing new rewrote ``updated_at`` everywhere" is "Deleting both facet tables and re-inserting every row would
    make a reload with nothing new rewrite ``updated_at`` everywhere".
  - `test_figures_codex_review.py` and the three `test_figures_fix_round*.py`: the paragraph "The source-check (spec
    §8.3 step 3) and admission tests these rounds added were removed with that machinery by the owner's scope decision
    of 2026-10-21" is "The source-check and admission tests that stood here went with that machinery"; the finding
    lists ("F1 a context neighbour held out after authoring ...") are bullet lists.
  - `test_figure_wait_estimate.py`: "Found in refactor B4 (...step 0): the figure pre-builder meant to leave its own
    background calls out of W ... Owner decision: "W from pressed builds with a prior; cost from foreground minutes
    only"" is "The figure pre-builder must leave its own background calls out of W ... Filtering by ... removes
    nothing, since no figure receipt's owner kind starts with ``prefetch`` (docs/reviews/refactor-b4.md). So: W from
    pressed builds with a prior; cost from foreground minutes only."
  - `test_first_questions_arrive.py`: "UX-13 ... The walks on the live route ... wrote answers a little over the size
    ... Each was refused after it was paid for" is "On the live route ... a model writes answers a little over the
    size ... Refusing each after it was paid for, with nothing retried on its own, would leave the book without
    questions."
  - `test_goal_contracts.py`: `"""M5 (§2.5): a plain successor ...  Before the fix the guard only fired ...` is
    `"""A plain successor ... The defect: the guard only fired ...`.
  - `test_ih2_lessons_compete.py`: "The owner's decision of Nov 8: "lessons should compete with follow ups whenever a
    lesson is available"" and "Replays the Nov 7-8 trace's shape" are "a lesson offer and a follow-up compete in one
    logged decision wherever a lesson is available" and "Replays a real trace's shape".
- Comments naming the owner's vaults, books or machine say "a vault", "real books" or nothing:
  `test_followup_live_shape.py` ("a real copy of the owner's vault"), `test_goal_decay_projection.py` (the working
  vault's fixture path), `test_figure_author_predictions.py` ("arxiv_v2, Nov 8 2026"), `test_glm_ocr.py` ("the owner's
  books (2026-10-14)", "Receipts 2026-10-14"), `test_grading_echo.py` (the audit walk's id), `test_grading_cli.py`
  ("a RAM-backed tmpfs on the owner's machine"), `test_followups_batch5_recap_dependencies.py` (a textbook author's
  name before the fixture's section id).

### Stale claims fixed

- `test_figure_prefetch_migration.py`: "The head fixture is at 240" is "The head fixture holds them" (the test reads
  the objects, not the number; the head is 285).
- `test_help_assist_work_md_migration.py`: "The head is 235 (... rebuilt from TE1's 234 head with only 235 applied)"
  is "The head is past 233".
- `test_help_fold_attach_successor.py` and `test_field_workbench_signals.py`: "(the latest)" beside mvp-0.43 and
  mvp-0.37, where the test asserts the latest is mvp-0.87, now say the later tags keep the successor.
- `test_host_queue_revision.py`: "The M2 host does not exist yet ... which the host will call" (the phone host exists;
  `request_origin.host_mutation` is called from the shared handlers).
- `test_help_assists_schema.py`: "so no later phase (H1-H5, RW2b, RW2c) rebuilds it": migrations 230 and 232 alter and
  rebuild `help_assists` since; the rewrite says neither the hints nor the workbench has to rebuild it for its own
  needs.
- `test_ih5_successor.py`: "on the same unreleased tag" is "on the same tag".
- `test_followups_batch5_c5_ledger.py`: "C5 added no ledger writer of its own (``git show`` of its commits ...)" was
  first rewritten as "Notes have no ledger writer of their own", which `source_retrieval/note_links.py`'s
  `append_judgment` contradicts; it reads "Reading a note as learner text has no ledger writer of its own".

### What was kept, and why

- `# noqa` directives (91 blocks).
- Ledger row pointers, checked against `docs/reviews/refactor-bug-ledger.md`: `D-1`, `D-3`, `D-5`, `D-6`, `D-14`,
  `D-52`, `K10-1`, `K10-3`, `FR3-23`, `G2-R25`, `SC-25`. (`FR3-6`, which is not a ledger row, went, as in wave T.)
- Names the code uses: `PF-a` (the CLI's report title), `PF-b`, `PF-c`, the `D2` mint gate, `U-018` and `U-022 v2`
  (the parameter registry's and the registry CLI's own wording), the author contract's `V1`/`V2`/`V3`, `own-route-v2`,
  the `mvp-2.0` blind prompt, `P5_ADDED_OBJECTS`, `VERIFIED_RW5C`, `map2`, `s5` (help outcomes' module names, which
  is also why "S5" stays in `test_help_outcomes.py`'s comments), the rung `H1` of `llm_history_v1`'s card.
- Version tags and migration numbers, the predecessor and successor, record pointers under `docs/reviews/`
  (with a section name where the record has one: "Fix round 2 (orchestrator)", "Owner scope decision and redesign"),
  and the commits goldens were recorded on or a reproduction stood at (`e14b4e4ff`, `536963aa30`, `5b2efaf24`,
  `2153658bc`, `1f23ee970`, `f528311a5`).
- Dates inside a test's own fixture timeline (`test_help_outcomes.py`'s "Oct 19, 11:30").
- The vault's owner (the owner's confirm, verdict, Library edit, server), `owner_kind`, "Codex" as a provider or
  transport, "review" as registry review, and "today's" as the current day.

### Where I was unsure

- `test_figure_property.py`: "The SymPy comparison of fix rounds 3-5 went with the source check (...; RW5c brings it
  back with its design)" is "A SymPy comparison is not part of it: that belongs to the source check."
- `test_figures_scope_redesign.py`: Class A now says no code path stores or renders "verified" or "checked" "outside
  code-owned constants", and the static test's docstring says the claim "exists only through an element's closed
  role"; both read the old "(RW5c brought the claim back ...)" note, not the source check's code.
- `test_host_queue_revision.py`: "which the phone's host runs": the shared handlers call `host_mutation`; that the
  phone host reaches them was not traced.
- `test_ih4_preferences_inform_router.py`: "Off, or below the tag, as IH3 left it" is "Off, or below the tag,
  preferences inform none of this."
- `test_identity_pins.py`: "(C3's numeric seed, C6's lesson seed)" is "(the numeric policy's seed, the lessons'
  seed)".
- `test_followup_contract_baseline.py`: "captured before the step 5 adoption" is "captured before it adopted the
  structured contracts" (the file imports `checked_structured_call`).
- `test_followups_batch6_power_probe_cache.py`: "30 process starts in the RW5d P5 landing smoke" is "30 process starts
  in one short smoke run".
- `test_figures_show_me.py`: "P3/P4 hosts are refused" is "attempt and lesson hosts are refused".
- `test_figure_rich_contract.py`: "in the spec's order" is "in a fixed order".
- `test_hint_outcome.py`: "H1's background registry" is "the approach maps' background registry" (wave T's reading
  of H1).

### Data strings left for the follow-up

- `test_followups_batch6_router_report.py:115`: the expected CLI line "Lesson suggestions (teacher TE1b): 3
  decisions" (`src/`'s output, matched here).
- `test_ih2_lessons_compete.py:666`, `test_ih3_learner_preferences.py:381`, `test_ih4_preferences_inform_router.py:145`,
  `test_ih5_successor.py:60`: `"IH2"` ... `"IH5"` asserted in the parameter registry's rationale text (`src/`'s).
- `test_held_grade_evidence.py:786`, `:855`: the fixture ids `adj-review-f1`, `adj-review-f2` (harmless).
- The test names that carry finding ids (`test_f1_...`, `test_r2_f5_...`, `test_r3_f10_...`, `test_cr_f1_...`,
  `test_f7_verify_...`, `test_t5_...`) and the file names (`*_codex_review.py`, `*_fix_round*.py`,
  `test_followups_nov2_*.py`, `test_followups_batch*_*.py`): node ids, kept.

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every file changed since wave T's record, after the fifth commit):

    proof: 192/192 files comment/docstring-only vs 1d282203cc

The only files changed since `14643ffff8` are those 192 `test_*.py` files, all from the order list; `ruff check` on
each commit's files: "All checks passed!" (`commit.sh`). Each added line was checked for the 120-character limit and
for a closing-quote line added or removed (`chk.sh`); the edits were exact replacements read back after each batch,
and the one paragraph helper used (`specs/para.py`) reflowed a single docstring paragraph and was read after each run
(it stopped at a line holding the opening quotes, which left two paragraphs to rewrap by hand). A first rewrite
joined two docstring lines in `test_figure_author_predictions.py`, `test_ih2_one_open_offer.py`,
`test_ih3_phone_host.py` and `test_ih4_preferences_inform_router.py` into one long line; each was caught by `chk.sh`
and rewrapped before its commit, and `test_ih3_phone_host.py`'s record pointer, first written without its `.md`,
was corrected.

Tests: the edited files themselves, at most 18 per run, `-n 2`, `-m "not arc_close"`, in a 4 GB scope
(`MemoryMax=4G`, `MemorySwapMax=1G`), one run at a time (`runseq.sh`), on committed code with no edit to a file
while a run including it was going; `test_identity_pins.py` alone.

- group 1 (48 edited files, three runs): "261 passed in 29.12s"; "475 passed, 3 skipped in 64.41s"; "205 passed in
  54.41s";
- group 2 (35): "267 passed in 69.06s"; "421 passed in 112.33s";
- group 3 (43): "220 passed in 153.88s"; "158 passed in 51.71s"; "312 passed, 2 skipped in 23.00s";
- groups 4 and 5 (65 without `test_identity_pins.py`): "225 passed, 5 skipped in 20.83s"; "205 passed in 25.23s";
  "273 passed, 1 skipped in 69.14s"; "262 passed in 227.90s";
- `test_identity_pins.py` alone: "376 passed in 17.36s";
- the tests that read test files' text or imports (`test_test_layout.py`, `test_notes_never_read.py`,
  `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`,
  `test_affected_tests.py`): "42 passed in 41.53s";
- after the follow-up commit `b82d24585a`, `test_facet_reword_confirm.py` again: "42 passed in 5.29s";
- in all, 3,744 passed, 11 skipped, nothing failed. `test_architecture.py` and `test_lesson_steps_ls2_census.py` were
  not run: neither is in this wave's files nor reads them.

### Where wave V stopped

All 224 files of `~/.cache/learnloop-csweep/v/order.list` are handled; the last is `tests/test_ih5_successor.py`.
Commits: `1b9f532c5f`, `4c6dc728af`, `6d6d48c84c`, `507c9b2d1c`, `0071fcece5`, `b82d24585a` (a follow-up to the first
group: `test_facet_reword_confirm.py`'s module docstring first said the chokepoint confirms a reword "when some source
of it cites no explanatory span", more than the file's rule 1 says; it reads "a change that lacks explanatory
support"), then this record. No vault note was
regenerated (the landing does that). The tooling (`commit.sh` with `BASE=1d282203cc`, `show.py`, `tally.py`,
`strscan*.py`, `chk.sh`, `kept.py`, the edit scripts under `specs/`, `runseq.sh`, the run lists and logs) is in
`~/.cache/learnloop-csweep/v/`.


## Wave W

Scope: the third batch of `test_*.py` files, at base `1d282203cc` (origin/main; the branch is stacked on wave V's
record, `16f329e6ed`, and none of these files changed in between), in the order of
`~/.cache/learnloop-csweep/w/order.list`: from `tests/test_ih6_workbench_open_item.py` to
`tests/test_mobile_v4_codex_review.py` (221 files, every one read; 166 edited). The method, the proofs and the
decisions are waves O's, P's, T's and V's (tooling copied to `~/.cache/learnloop-csweep/w/`, base `1d282203cc`): no
name changed (files, functions, fixtures, classes, markers and parametrize ids keep their stage ids:
`test_intent_fix_round4.py`, `test_mcp_c1a_review.py`, `test_lesson_steps_ls2.py`, `test_ls2_8_...`,
`test_rr_f4_...`, `test_t1_...`, `test_r2_verify_f7_...`, `test_rw4b_defines_no_second_service_function`), and no
string literal that is data changed.

### What was checked before editing

`show.py` flagged 35 of the 221 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`.
Every hit reads `src/`, `scripts/`, `migrations/`, `apps/learnloop-mobile/` (the phone contract, `retryPolicy.json`,
`http.ts`), a golden under `tests/goldens/` or a review record under `docs/reviews/` (`test_lesson_weight_fit_*.py`
read `algorithm-mvp-0.72.md`), never a test file's own text: the `getsource` calls in
`test_ih_lesson_candidate_after_cold_miss.py`, `test_intent_orchestrator_rulings.py`,
`test_learner_blindness_relax_codex_review.py`, `test_mcp_c1a_landing.py` and `test_mcp_c1a_narrow.py` read `src/`
modules; `test_kill_switches.py` and `test_learner_read_model_pinning.py` walk config and read-model classes, and
`test_mcp_c1a_narrow.py`'s `model_json_schema` is `ContextOut`'s (`src/`). Only `test_local_index.py` has a
`__main__`-like word, and it is an import name in a list (`"argparse"`), not a main. Across `tests/` and `scripts/` the
readers of test files are the ones waves T and V listed, plus one: `test_architecture.py`'s
`test_legacy_codex_namespace_is_not_referenced` reads every line under `tests/` for the dotted names of the retired
codex and services packages, so no rewrite may write them (none does). `test_notes_never_read.py` greps test files for
the retired notes adapter's identifiers; no rewrite names one.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`):

| Group (commit) | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_ih6_workbench_open_item` to `test_inventory_runner_mailbox` (`b2cef786f7`) | 59 | 40 | 233 | 182 | 51 |
| `test_irt_difficulty` to `test_lesson_answer_turns` (`49c2a782a9`) | 51 | 39 | 253 | 201 | 52 |
| `test_lesson_close_keeps_saved_answer` to `test_longform_trace` (`a01c130d7b`, and `e0e25f4805`) | 43 | 30 | 220 | 164 | 56 |
| `test_lp_claim_fixes` to `test_missing_vocabulary_notes` (`e182301547`, and `e0e25f4805`) | 38 | 31 | 194 | 166 | 28 |
| `test_mobile_allowlist` to `test_mobile_v4_codex_review` (`a125d6618c`) | 30 | 26 | 252 | 194 | 58 |
| all | 221 | 166 | 1,152 | 907 | 245 |

Of the 245 kept blocks, 71 are `# noqa` directives. One block was deleted outright: an orphan
`#: The predecessor: the newest tag below the intent successor on this branch.` in `test_intent_codex_rereview.py`,
which named no constant (none follows it). The bare-id banners (`# -- F1 ---`, `# -- R1 (F6) ---`, `# -- LS2-3: ...`,
`# -- G3: the allowlist ---`, `# -- Codex review (2026-10-27): ... ---`) were given the name of what their section tests
(`malformed protection metadata fails closed`, `a phone write revalidates the session it pinned`, `a view while another
process holds the lock`, `the allowlist`). A banner keeps its original width; a few were 121 or 122 characters at the
base and stay so. The 55 files read and not edited are listed in `~/.cache/learnloop-csweep/w/unedited.list`: 34 had no
flagged block, and the rest hold only directives, bug-ledger rows (`K1-1`, `K1-3`, `K1-4`, `K1-6`, `K1-9`, `D-46`),
the successor and predecessor, version tags, the vault's owner, "review" as an FSRS or registry review, and "Today's"
as the screen.

### Kinds of rewrite

- The review-regression files (`test_intent_codex_review.py`, `test_intent_codex_rereview.py`, the four
  `test_intent_fix_round*.py`, `test_intent_orchestrator_rulings.py`, `test_learner_text_gaps_review.py` and
  `_rereview.py`, `test_lp_claim_fixes_review.py` and `_rereview.py`, `test_library_ask_review.py`,
  `test_library_exercises.py`, `test_mcp_c1a_review.py` and `_narrow.py`, `test_manim_*`, the `test_mobile_v2_*` and
  `test_mobile_v3_*` review files and `test_mobile_v4_codex_review.py`) lose the finding ids (`F1`-`F22`), the
  orchestrator's ruling ids (`R1`-`R5`), the verify, review and landing labels, the Codex job ids, the fix rounds,
  "Sol's reproduction" and "Codex's reproduction". Each docstring keeps the defect it guards against, introduced as
  "The defect:" where the text was a past-tense account, and the rule that fixed it as "The rule:" where an
  orchestrator ruling stated it. The module docstrings keep the pointer to the review record under `docs/reviews/`
  (with its section name: "Re-review", "Final verify", "Open items", "Review fix round") and the commits the
  reproductions ran against (`a220306fb`, `bbb0b05d3`, `8e0ca1875`, `1a8128254`, `1846cef39`, `b08eea05a`,
  `32040fcbc`, `34527fa13`, `4493140a2`, `f6c6c73b8`, `223d27ef2`, `26dc3da33..e0fdfef36`).
- Stage ids name the feature: IH0-IH7 (the instruct hand-off's prefetch, the lesson contest, the learner's options,
  the open workbench, the diagnosis-led lesson sources), Daily-loop DL2 (intent), KM2-KM5 (the canonical facet state,
  the blueprint projections, the mechanism taxonomy, the shadow gates), LP-min (a) (the claim fixes), RW1a-RW7a, RW5d
  P1-P5, CA1-CA6 and RD3-RD10 (the Reader workbench's inquiry, cues, scratchpad, library ask, exercises, kept
  comparisons, reading paths, figures, Show me, the desks), C0a-C5 (the deliverable curriculum, the learner's notes),
  TE1-TE8a (the Teacher), LS1-LS4 (lesson steps in the background: the step lists in the module docstrings lose their
  `LS2-1:` labels, which the test names keep), C1a and R2a/R2c (the chat frontend's read model, the router's card, the
  teach-back summaries), Mobile M2a and "mobile v2 stage V1-V4" (the phone host), A1/B2/Meas §3.A2 (structural repair
  selection, transition events, laddered stems), router R0/R1/RO5, Slice 2 T1/T6/T7 and Plan-first transport T1.
- Spec sections (`§7.5`, `§10.2`, `§5.8.3`), gate ids (`G2`-`G61`, `G-SM26`, `G-H13`), decision, question and
  journey ids (`D3`, `D20`, `Q12`-`Q16`, `J1`-`J16`), plan items ("plan item 6.4"), standing-constraint numbers, "owner
  decision 2026-10-14", "Owner rule 2026-10-13", "owner principle 2026-11-01", "followups-nov1c C (C2 ruling R5)",
  "Follow-ups Nov 2 (c)", the UX audit's walk references ("UX journey audit part 4, UX-135 (lesson-r4-base #114)")
  and "(spec D20)" went.
- Examples:
  - `test_ih_lesson_candidate_after_cold_miss.py`: the module quoted the owner's decision verbatim ("cold_failing can
    be from 1 severe bayesian surprise ... This is something for the action router/diagnosis/teacher ensemble to
    decide"); it now says: "One cold retrieval failure with a severe surprise, two with a mild one, or none at all
    when the failures were trivial arithmetic: which of these makes a topic need a lesson is for the router, the
    diagnosis and the teacher to decide, not a fixed rule."
  - `test_intent_fix_round4.py`: "F13 (High): an assisted reconstruction ... satisfied a "Check once". R1:
    ``on_your_own`` is the activity policy's canonical assistance classification." is "An assisted reconstruction
    ... satisfied a "Check once". The rule: ``on_your_own`` is the activity policy's canonical assistance
    classification."
  - `test_instrument_servability_journeys.py` and `test_instrument_serving.py`: "WHAT THESE USED TO ASSERT, AND WHY
    THEY NOW ASSERT THE OPPOSITE ... The renderer landed" (with the Stage 6 review and plan item 6.4) is a present-tense
    account: serving an error hunt or a laddered-stem part without its stimulus is a silent failure, the presentation
    carries the stimulus, so the predicate has no arm for either class and every route must deliver them; "the
    pairing the Stage 6 review found half-done" is "a refusal applied at some boundaries and not others lets the class
    through the rest".
  - `test_inventory_output_allowance.py`: "UX-1 ... Two persona walks added the sample chapter as a web page and got
    ..." is "A sample chapter added as a web page could end in ...", and "The rule now ... Since UX-13 a window is
    kept up to its ceiling" is "The rule: ... A window is kept up to its ceiling".
  - `test_lesson_list_positions.py`: "The first version of the marker change stripped them from the choices too ...
    "True [S8]" was saved, bound and graded as "True"" is "Stripping the markers from the choices too would change
    answers ...: "True [S8]" would be saved, bound and graded as "True"".
  - `test_judge_routes.py`: "Every judge (and a task from each writer) main had written through 174: M2's split, T4's
    leak/reveal flags, T5's same_concept, 5a's PF roles, the Phase 3 families, T8's zero-data arm ..." is checked
    against the tuple below it and reads "... written through migration 174: same_cause's diagnoser and learner card,
    the leak and reveal flags, same_concept, the PF roles, the families, the zero-data probability arm, the practice
    index and placement."
  - `test_migrations.py`: "F6 regression: migration 092 rebuilt source_exposure_events ... but had omitted the two
    indexes ...; 092 now recreates them and 097 backfills already-migrated vaults" is "Migration 092 rebuilds
    source_exposure_events via temp-then-rename and recreates the two indexes 049/052/058 create; 097 backfills vaults
    migrated through 092 before it recreated them" (`migrations/097_*.sql`'s header says so).
  - `test_mobile_allowlist.py`: each group's banner comment ("Reader workbench RW4b (spec_reader_workbench_v1 §7.4):
    ... (fix round 4, R1) ... R2"; "Reader CA1 ... (no phone RPC in v1, D20; showing the crop on the phone is CA7, an
    owner decision)") names the feature and what it adds; the constants keep their names (`READER_RW4B_RPCS`,
    `ROUTER_R0_SETTINGS_RPCS`), and a comment that pointed at another group by stage now names its constant ("pinned
    in READER_RD7_RPCS below").
- Comments naming the owner's vaults or machine say "a vault" or "a real vault": `test_intent_recall_targets.py`
  ("arxiv_v2 at the floor"; "The owner's working vaults"), `test_mobile_v4_codex_review.py` ("Found by the landing's
  smoke on the owner's arxiv_v2 copy"), `test_learner_read_model_pinning.py` ("since S0") and
  `test_lp_claim_fixes.py` ("the landing's owner lane" is "as an owner vault's does").

### Stale claims fixed

- `test_intent_codex_rereview.py` (two chains), `test_learner_report_superseded.py`, `test_lp_claim_fixes.py`:
  "(the latest)" beside mvp-0.37 and mvp-0.40, where each test asserts the latest is mvp-0.87, now say every later tag
  up to the latest keeps it; `test_mobile_v3_successor.py`'s list up to mvp-0.57 likewise.
- `test_learner_notes_vault_origin_migration.py`: "The head is teacher TE1's 234 (rebuilt from this 233 head with only
  234 applied)" is "The head fixture is past 233 and holds it" (the test asserts 233 is applied, not the number).
- `test_mcp_tools.py`: "R2a's LearnerStateCardV1 (not on main yet) can adopt this read model" (the card is
  `daily_plan.router_card`'s) is "The router's LearnerStateCardV1 could adopt this read model".
- `test_mcp_c1a_narrow.py`: "(the hook for the "diagnosis input provenance" stage; nothing records one yet)":
  `learner_context.default_provenance` reads the recorded ones, so it is "(the hook through which recorded provenance
  releases a text)".
- `test_intent_fix_round5.py`: the module described its round's behaviour ("a refused check stays in the pool, so the
  frame refuses it and names the refusal on the ``plan_block`` row"), which the next round replaced with the one check
  gate before selection (the file's own later docstring says so); it now describes the gate and the
  `refused_candidates` record the tests assert.
- `test_lesson_steps_ls2_census.py`: "a writer whose hold a later stage adds, with that stage named" is "a writer in
  ``LATER``, with what will add its hold" (`LATER` is empty).
- `test_intent_recall_targets.py`: the pointer `docs/reviews/refactor-floor-2-design.md §8` keeps the record and drops
  the section, which that record does not have (it ends at §6).
- `test_kill_switches.py`: `refactor-floor-2-design.md §2.5, step F4` names the section ("Kill switches at or below the
  new floor") and drops the step.

### What was kept, and why

- `# noqa` directives (71 blocks).
- Ledger row pointers, checked against `docs/reviews/refactor-bug-ledger.md`: `D-15`, `D-17`, `D-46`, `MP-26`, `K5-8`,
  `K1-1`, `K1-3`, `K1-4`, `K1-6`, `K1-9`, `K6-2`, `K6-5`, `FR3-4`, `FR3-17`, `FR3-22`, `FR3-23`, `R4-S1`, `R4-S8`,
  `G2-R37`, `WF-R11`, `UX-122`, `UX-123`, `UX-124`, `UX-186`, and `L42-R5` to `L42-R26`; a docstring that began
  "Review round 3, FR3-22 (class 4, atomic doors; ...)" keeps "ledger FR3-22".
- Names the code uses: the phone allowlist's milestone labels `M2`, `V2`, `V3`, `V4`, `IH0`, `IH3`, `LF`, `WB3`
  (`MobileMethod.milestone`; `test_mobile_rpc.py` asserts the set), `B1` and `B3` (the precheck's report lines),
  `DL1` (`READING_RULE_DL1`, the `dl1_pair` policy), `Tier 1` (`DECIDER_TIER1_*`), `E1` (the
  `experiments/contextual_embeddings/e1` package), `PF-a`, `A9` and `A19` (identity pin ids), the rung `H3`, the
  `C4 history` (the joint grader's earlier answers, as `tests/joint_grading_helpers.py` names it), the constants
  named after stages (`READER_RW4A_RPCS`, `*_ADDED_OBJECTS`, `TE1_ADDED_OBJECTS`, `M2A_ADDED_OBJECTS`), and the
  "owner-copy procedure" (a section of `algorithm-mvp-0.72.md`).
- Version tags and migration numbers, the predecessor and successor, record pointers under `docs/reviews/`, the
  playbook's named "2026-10-17 rule" (`docs/algorithm-change-playbook.md`, "Recorded rule, 2026-10-17"), ADR-017 and
  ADR-019, and the commits a reproduction stood at.
- Dates that are a test's own data (`test_ih_lesson_candidate_after_cold_miss.py`'s "On Nov 8, a check on it wasn't
  fully right." as the expected reason format).
- The vault's owner (the owner's verdict, edit, switches, write), `owner_kind`, "Codex" as a provider, "review" as an
  FSRS or registry review, "today's" as the current day or the screen, "no longer" for a state change inside a test,
  and "exactly as" for an invariant.

### Where I was unsure

- `test_learner_blindness_relax_codex_review.py` (module, and line 231's trailing comment): "both RW1c switches off" is
  "both Reader tutor switches off"; which two switches the helper leaves off was not traced.
- `test_lessons_teach_me_and_reason.py`: "keeps IH3's shape" is "keeps its shape"; "or IH7 reads" is "or a lesson's
  diagnosis-led sources read".
- `test_integration_daily_loop_field.py`: "F1 changed the outcome view and the map's untested state" is "The outcome
  view and the map's untested state show such a card without taking it as evidence" (read from the test's own comment
  on the map, not from the outcome view's code).
- `test_learner_text_gaps_composition.py`: "composed with what merged before them" is "composed with the features
  around them".
- `test_menu_elsewhere_and_proposals.py`: "the pad proposals RD4 deferred" is "the pad proposals beyond passage links".
- `test_mcp_c1a_landing.py`: "R2c's summaries" is "the teach-back summaries" (the file imports the teach-back module and
  its docstring describes a teach-back summary).
- `test_minimal_repair_selection_a1.py`: "Before v2 the rank was ..." is "The v1 rank was ...", reading v1 and v2 as the
  selection's own version labels.
- `test_mobile_allowlist.py`: "the E1 line" and "the E1 repair" are "the line for a current revision with no completed
  reading" and "the repair for" that state, from `docs/reviews/reread-safety.md`'s item 1.
- `test_lp_claim_fixes.py`: "(the stage record runs them with the fixes forced off)" names the record,
  `docs/reviews/lp-min-claim-fixes.md` (its "Fail-first run" paragraph says so).
- `test_mobile_v2_landing_fixes.py`, `test_mobile_v2_review_fixes.py`, `test_mobile_v2_rereview_fixes.py`,
  `test_mobile_v3_codex_review.py`, `test_mcp_c1a_review.py`: the bare-id banners' new names are taken from the
  module docstrings' bullets for the same id, not from each section's tests one by one.

### Data strings left for the follow-up

- `test_ih6_workbench_open_item.py:605`, `test_ih7_lesson_sources_follow_diagnosis.py:726`: `"IH6"`, `"IH7"` asserted
  in the parameter registry's rationale text (`src/`'s).
- `test_kill_switches.py:28`, `:113`, `:121`: reasons in the kept-because table ("went in D7", "D7's removal batches
  shrink this list", "retired with its gates in the floor's F4 step, after the owner's vault report").
- `test_lesson_steps_ls2_census.py:55`-`57`, `:84`: the census tables' reasons ("§7.5", "§5.4", "LS6's census").
- `test_intent_recall_targets.py`: the strict xfail's reason ("MP-26: at the floor the copies are re-derived under
  K5-8, ..."; ledger ids, harmless).
- The test names and file names that carry stage, finding and round ids (listed above): node ids, kept.

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every file changed since wave V's record, after the last group's commit and
its follow-up):

    proof: 166/166 files comment/docstring-only vs 1d282203cc

The only files changed since `16f329e6ed` are those 166 `test_*.py` files, all from the order list; `ruff check` on
each commit's files: "All checks passed!" (`commit.sh`). Each added line was checked for the 120-character limit and
for a closing-quote line added or removed (`chk.sh`). The edits were exact replacements read back after each batch;
the one paragraph helper (`specs/rw.py`, rewritten from wave V's `para.py`) pulled a module docstring's closing quotes
onto its last text line on its first use (`test_lesson_steps_ls4.py`); `chk.sh` caught it, the quotes went back on
their own line and the helper was changed to stop before a closing-quote line. A replacement that ended mid-line
joined two docstring lines in `test_learner_report_superseded.py` and `test_learner_text_gaps_rereview.py`; both were
caught by `chk.sh` and rewrapped before the commit. In `test_mobile_rpc.py` and `test_mobile_phone_contract.py` a
first rewrite dropped the allowlist's milestone labels `LF`, `WB3` and `IH3`; they went back before the commit when the
string scan showed them as the code's values.

Tests: the edited files themselves, at most 20 per run, `-n 2`, `-m "not arc_close"`, in a 4 GB scope
(`MemoryMax=4G`, `MemorySwapMax=1G`), one run at a time (`runseq.sh`), on committed code;
`test_lesson_steps_ls2_census.py`, `test_architecture.py` and `test_identity_pins.py` alone.

- group 1 (40 edited files, two runs): "379 passed in 92.50s"; "343 passed, 3 skipped in 69.78s";
- group 2 (39): "241 passed in 28.59s"; "261 passed, 11 skipped, 2 warnings in 44.36s" (the warnings are
  multiprocessing's fork-in-a-threaded-process notice);
- group 3 (30, `test_lesson_steps_ls2_census.py` alone): "228 passed, 1 xfailed, 1 warning in 94.94s"; "191 passed in
  177.37s"; the census alone: "9 passed in 24.21s";
- group 4 (31): "275 passed, 3 skipped in 36.98s"; "243 passed, 2 skipped in 30.19s";
- group 5 (26): "693 passed in 151.52s"; "110 passed in 159.55s";
- the tests that read test files' text or imports (`test_test_layout.py`, `test_notes_never_read.py`,
  `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`,
  `test_affected_tests.py`): "42 passed in 43.31s"; `test_architecture.py` alone: "18 passed in 28.17s";
  `test_identity_pins.py` alone: "376 passed in 17.88s";
- after the follow-up commit, its four files again: "121 passed in 37.20s";
- in all, 3,530 passed, 1 xfailed (strict, expected), 19 skipped, nothing failed.

### Where wave W stopped

All 221 files of `~/.cache/learnloop-csweep/w/order.list` are handled; the last is
`tests/test_mobile_v4_codex_review.py`. Commits: `b2cef786f7`, `49c2a782a9`, `a01c130d7b`, `e182301547`,
`a125d6618c`, `e0e25f4805` (a follow-up: a banner in `test_library_exercises.py` the third group missed,
`test_mcp_c1a_review.py`'s "C4 history" restored after the fourth group had made it "a nested history", and the
module titles of `test_learner_blindness_relax_codex_review.py` ("Codex review fixes") and
`test_mobile_v2_landing_fixes.py` ("the last check before landing"), found by scanning the rewritten blocks that still
matched the patterns), then this
record. No vault note was regenerated (the landing does that). The tooling (`commit.sh` with `BASE=1d282203cc`,
`show.py`, `tally.py`, `strscan*.py`, `chk.sh`, `kept.py`, the edit scripts under `specs/`, `runseq.sh`, the run lists
and logs) is in `~/.cache/learnloop-csweep/w/`.


## Wave X

Scope: the fifth batch of `test_*.py` files, at base `1d282203cc` (origin/main; the branch is stacked on wave W's
record, `de33b24084`, and none of these files changed in between), in the order of
`~/.cache/learnloop-csweep/x/order.list`: from `tests/test_mobile_v4_eligibility.py` to
`tests/test_reader_ca2_codex_review.py` (249 files, every one read; 172 edited). The method, the proofs and the
decisions are waves O's, P's, T's, V's and W's (tooling copied to `~/.cache/learnloop-csweep/x/`, base `1d282203cc`):
no name changed (files, functions, fixtures, classes, markers and parametrize ids keep their stage ids:
`test_notes_c2b_review5.py`, `test_plan_first_transport_offer_grants_r5.py`, `test_probe_router_fixes_mvp077.py`,
`test_pr4_superseded_claims_landing.py`, `test_reader_ca1_astra_*.py`, `test_11_...`, `test_fix2_...`, `test_f2_...`,
`test_step0_...`, `test_landing_the_coverage_guard_...`, `test_..._phase_5b_s`, `test_..._before_re0`), and no string
literal that is data changed.

### What was checked before editing

`show.py` flagged 32 of the 249 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`.
Every hit reads `src/`, `scripts/`, `apps/`, `fixtures/`, `fixtures-local/` or a golden under `tests/goldens/`, never
a test file's docstring or comment, with one reader of another test file: `test_protection_surface_sets.py` parses
`test_protection_surface_matrix.py` with `ast` and reads only the values of `EXPECTED_TABLE` and `NOT_DRIVEN`, which
no comment or docstring touches (both files are in this wave; the matrix's one change is a comment, and the sets test
ran after it). Across `tests/` and `scripts/` the other readers of test files are the ones waves T, V and W listed:
`test_notes_never_read.py` (in this wave) greps every `tests/*.py` for `install_fake_tend` and `LEARNLOOP_NOTES_TEND`,
which no rewrite names; `test_architecture.py` scans every line under `tests/` for the retired codex and services
packages' dotted names, which no rewrite writes; `test_public_tip_guards.py` (in this wave) sweeps every tracked file
for windows of the replaced transcript, which no rewrite quotes; `test_test_layout.py` and `scripts/affected_tests.py`
read imports; `test_sqlite_file_copies.py` counts copy calls in code lines; `scripts/refactor_measures.py` names
monkeypatch code lines in four test files, none in this wave. No test reads `__doc__` of a file in this wave.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`):

| Group (commit) | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_mobile_v4_eligibility` to `test_objective_decision_record` (`37156b1a7e`) | 55 | 30 | 200 | 139 | 61 |
| `test_objective_refinement` to `test_pf_sandbox` (`282bce8931`) | 50 | 29 | 183 | 118 | 65 |
| `test_pf_verify_extraction_parity` to `test_prefetch_contracts` (`e267734035`) | 45 | 34 | 260 | 158 | 102 |
| `test_prescription_passages` to `test_project_atomicity` (`8ff953bb5b`) | 50 | 38 | 208 | 152 | 56 |
| `test_project_blindness` to `test_reader_ca2_codex_review` (`c128056b13`) | 49 | 41 | 300 | 180 | 120 |
| all | 249 | 172 | 1,151 | 747 | 404 |

Of the 404 kept blocks, 137 are `# noqa` directives. One block was deleted outright: the trailing `# F14` on an
assertion in `test_query_student.py`, which said nothing but the finding id. The 77 files read and not edited are
listed in `~/.cache/learnloop-csweep/x/unedited.list`: 51 had no flagged block, and the rest hold only directives,
"Codex" as a provider, version tags, the predecessor and successor, ledger rows, the vault's owner, "review" as an
FSRS or registry review, "landed" as an event landing, and "follow-up" as the product's word.

### Kinds of rewrite

- The review-regression files (`test_notes_c2b_review5.py`, `test_pfc_unassessed_readers.py`,
  `test_placement_diagnosis_decides.py`, `test_placement_opening_probes.py`, `test_plan_determinism.py`,
  `test_plan_first_transport*.py`, `test_practice_index_*.py`, `test_probability_cli.py`, `test_probability_prep.py`,
  `test_query_student.py`, `test_quick_check.py`, `test_pf_generation.py`, `test_pf_reports.py`, the
  `test_reader_ca1_*` and `test_reader_ca2_*` review files, `test_model_route_health.py`) lose the finding ids
  (`F1`-`F20`), the re-review, final-verify and fix-round labels, the Codex job ids, the orchestrator's and Sol's
  rulings and the reviewer names (Astra, Sol, Codex as reviewer). Each docstring keeps the defect it guards against,
  as "The defect:" where the text was a past-tense account, and the rule where a ruling stated one. Bare-id banners
  (`# -- F1: ...`, `# -- Codex review fixes (2026-10-12) ---`, `# -- Fix round 2 (Codex verify ...) ---`,
  `# -- Re-review (2026-10-23)`) keep or gain the name of what their section tests ("a wait with a deadline, decided
  once", "keys across sessions, hints already counted, the fallback's version", "status reads, priced canonical
  ingest and the stop control", "the cutoff, other facets and the budget"). A banner keeps its width.
- The modelling-findings files lose "Modelling-paper observation N", "plan-review C5", "outside-assessment D1" and
  "before landing 2" from their titles and docstrings; each keeps the triage record pointer with its sections
  (`docs/reviews/modelling-paper-findings-triage.md` sections 7 and 9, C5 and "Landing: AD coupling"), and a past-tense
  "before landing 2 ..." is "The defect: ...". The owner's dated decisions (2026-12-08, "dont exempt") go; the ledger
  rows they cite (`MP-27`, `MP-30`, `MP-34`) stay.
- Stage ids name the feature: mobile v2 V4 and PR-2/PR-3/PR-4/PR-6 (the phone's media, its plan's reading blocks, the
  phone Reader, the attempt-content successor), curriculum C0a-C5 (the curriculum's model calls, the refresh's gate,
  the linked notes, the vault-native notes, the exam-scope fixture, the notes headers, notes as learner text), FG1
  (the follow-up workflow), RW1a/RW1b/RW3b/RW5a/RW5b/RW5d/RW7b (the inquiry events, active reading, discovered links,
  the figure author, the figure panel, show-me figures, the plan that follows a path), CA1/CA2 (the problem as printed,
  the one Ask), T1 (the plan-first transport), T6 (source retrieval), P2 (local retrieval), RE0/RE2 (recognition and
  effort's capture, the one retrievability function), refactor B1/B5-B8 (the decision record, the refusals', the
  attempt chain's and the curriculum path's records), E2 (a core returns its record), G2 as a title (the probe
  router), Slice 1/Slice A, P0.x-P4.x and "Phase 5a/5b".
- Spec sections and test numbers (`spec_probe_eig_redesign.md` §5.7 to §16 and its "test 34", "tests 3/4/5/..."),
  checkpoints ("Checkpoint 0", "Checkpoint 4.7"), gate ids outside the pre-registered simulations (`G1`-`G51`, the
  project-understanding gates G1-G7, now stated as the guarantees: "secrets never reach a model", "sealing"), UX and
  plan ids (`K15`, `C10`, `Q10`, `Q12`, `U-024`, "plan item 5.3", "Meas §3.A4", "field §5.2", "ING M8", "KM §12.9"),
  "D7" ("Goes with that switch in D7" is "It goes when that switch does"), "D2a:", "K9.3", "K9.17", "Batch landing
  (2026-10-26)", "Follow-ups batch 6 (A)", "followups-nov1c C", "owner Q1-Q3", "redesign D" and dated owner
  decisions went.
- Examples:
  - `test_modelling_findings_monitoring.py`: "Observation 8: the confidence sequence tuned the normal mixture's ρ ...
    Since A19 ρ lies on a fixed grid" is "A confidence sequence that tunes the normal mixture's ρ from the realized
    half-ranges loses its time-uniform coverage when the ranges drift (...). So ρ lies on a fixed grid"; "The review
    of the withdrawn A18 (its items 1 to 3)" is "Cases a betting sequence (a withdrawn alternative) got wrong".
  - `test_placement_split_grades.py`: three copies of "# Owner decision (2026-10-12): an unassessed answer at the
    first review keeps the topic" keep the rule and drop the decision.
  - `test_persona_gate.py`: "The audit these tests were written against: "exists but its only ship/no-ship caller is
    test-only ..."" is "A gate whose only ship/no-ship caller is test-only, with the live `generate-diagnostics`
    route never touching it, guards nothing."
  - `test_reader_ca1_astra_fixes.py`: the owner's quoted words ("i would hope that crop excludes the solution") are
    "Viewing the original page is fine, to check the transcription for errors, but the crop must exclude the
    solution."
  - `test_reader_ca1_astra_redesign.py`: "The closed checklist of the reopened final verify (Codex job ...): * F2
    (High): ..." is "The rules: * A required input graph ..."; "Sol verify ruling:" is "The overlap rule:".
  - `test_p0_projection_cutover.py`: "Ruling A (2026-07-27), replacing the §7.2 "grading_evidence is a cache"
    reading" is "The NON-SUPERSEDED grading_evidence revisions are the single directional authority, not a cache";
    "the ruling's exhibit inverted — before it, adjudicating DOWN raised the banked credit" is "Were the ledger a
    cache, adjudicating DOWN would raise the banked credit".
  - `test_practice_item_quality_gates.py`: "Generation used to enter every cold Learning Object at a ``response:
    recognize`` waypoint ... that produced whole batches" is "Entering every cold Learning Object at a ``response:
    recognize`` waypoint ... would give a goal like ... whole batches".
  - `test_probe_*.py`: the identical three-line note "From mvp-0.45 (FG1 §4.3) the model writes ... Goes with that
    switch in D7." (eight copies) is "From mvp-0.45 (the follow-up workflow) the model writes ... It goes when that
    switch does."
- Comments naming the owner's vaults or machine say "a vault" or "real working vaults":
  `test_mvp017_route_check_replay.py` ("as the owner's vaults hold such history"), `test_placement_fixture_copies.py`
  ("The owner's working vaults"), `test_placement_unevidenced_return.py` ("The owner's own case"),
  `test_owner_capture_1025.py` ("The owner's vault routes no Decider"), `test_question_queue.py` ("a file:/// address
  on the owner's machine") and `test_public_tip_guards.py`.

### Stale claims fixed

- `test_plan_follows_path.py`: "... and mobile PR-4 (mvp-0.37, the latest) landed after it and keep it", beside an
  assertion that the latest is mvp-0.87, now says the later tags keep it, up to every tag after mvp-0.37.
- `test_notes_never_read.py`: "the teacher's item minting is not built; TE1 will live beside them", while `NEVER`
  lists `learnloop.teacher.checks` as the teacher's item minting, now names the minting among the modules that never
  read a note.
- `test_placement_fixture_copies.py`: "G9 on backup-API copies of the tracked working fixtures" (the copies are of the
  owner lane's vaults, which the tip no longer tracks) is "on backup-API copies of real working vaults".
- `test_public_tip_guards.py`: "until S3 turns them into text dumps" is "until they are turned into text dumps", and
  "at migration head 220 they are 6,696,960 and 5,976,064 bytes" is "were".
- `test_plan_first_transport_paid_roles.py`: "a task a later stage adds" is "a task added later".
- `test_mvp017_route_check_replay.py`: "Those successors' gates are gone (refactor D4 ...)" is "Those successors have no
  gates"; "the copy keeps every serving gate D5 and D6 have not yet removed" is "every serving gate that remains".

### What was kept, and why

- `# noqa` directives (137 blocks).
- Ledger row pointers, checked against `docs/reviews/refactor-bug-ledger.md`: `D-5`, `D-13`, `D-21`, `FR3-7`,
  `FR3-8`, `FR3-13`, `FR3-23`, `FR3-25`, `L42-R17`, `R4-S5`, `R4-S8`, `RE2-1`, `MP-27`, `MP-30`, `MP-34`, `K5-8`,
  `K6-4`, `K6-5`, `K9-9`, `G3-1`, `T61-1` to `T61-3`, `G2-R8` to `G2-R36`, `G6-P1` to `G6-P7`, `UX-142`, `UX-166`; a
  docstring that began "Review round 3, FR3-13:" keeps "Ledger FR3-13:".
- Names the code uses: `PF-a`, `PF-b`, `PF-c` (`outcome_contract.py`, `cli/pf.py`), the router's `R1`, `R2`, `R2b`,
  `R2c` (`cli/router.py`, the randomization layer's label), `DL1`, `M1`/`M1b` (the project probe report), `M2` (the
  live split), `B1`/`B2`/`B3` (the realism matcher), the persona gate's `A3`/`A4`/`A5` arms, `A6`, the data-capture
  labels `A5` and `A8`, the `V1`-`V3` probability arms, `E0` and `E1`, the `P0`-`P4` condition keys of the open-world
  gate, `Report 3`, "today's rule" (placement's report says it), `Tier 1` and `P1_SHARDS`.
- The pre-registered simulation gate `G-AD3-9` (`test_ad23_sim.py` names it), the identity pin site `EP0t`, record
  pointers under `docs/reviews/` with their sections (the triage's sections, "Landing onto main", "Adversarial review
  and fix round", `refactor-g2-design.md` §1, §2c, §2d, §3 and §8, `astra-batch1-fixes.md` (Redesign)), amendment A19
  of `adaptive-difficulty-ad23.md`, "playbook item 6", and the commits a golden or reproduction stands at
  (`65837ad0f5`, `e238fa07a`, `6dabbc33c`, `b5d8e0f01`, `6c8962ce95`).
- Version tags, the predecessor and successor, migration numbers, ADR-017, the vault's owner (the owner's default,
  mark, adjudication, price, fallback, adopt and revoke, the owner-copy counts, "owner-side"), "Codex" as a provider
  or transport, "review" as an FSRS, adjudication or registry review, "landed" as an event landing, "today's" as the
  current day or Today's screen, and "no longer" for a state change inside a test.

### Where I was unsure

- `test_mobile_v4_eligibility.py`: "Off, the reasons are PR-6's exactly" is "Off, the reasons are exactly those of a
  host that serves no media" (read from the module's own description, not from the reasons' code).
- `test_modelling_findings_reveal_screen.py`: "(observation 6's stand-in)" is "(a lexical stand-in too)".
- `test_modelling_findings_monitoring.py:122`: "the withdrawn A18" is "a betting sequence (a withdrawn alternative)".
- `test_notes_never_read.py`: "before, grimp did not graph it" is generalized to "grimp does not graph a namespace
  package".
- `test_notes_linked.py:708`: "(its origin part was blank)" is "(it has no origin path to show)".
- `test_output_budget.py:145`: "The Slice 1 review allowances" is "The blind-grading review allowances".
- `test_pf_generation.py:591`: "F10's production twin" is "The production twin of the sandbox's negative controls
  (``tests/test_pf_sandbox.py``)", matched by the tests' names (`degenerate_check`), not by the record; line 857's
  "the C3 gate" is "the exam-scope gate" (wave P's reading of C3).
- `test_persona_gate.py:248`: "A pre-B2 verdict" is "A verdict B2 has not yet confirmed".
- `test_plan_determinism.py`: "the owner's standing ruling for serving changes replay never reads" is "a serving
  change replay never reads needs no tag".
- `test_plan_first_transport_offer_grants.py:380`: "RW5b on the merged tree" is "The figure panel's offer button".
- `test_query_student.py:604`: "nothing adopted: P1's behaviour" is "nothing adopted: the base encoder serves".
- `test_reader_ca1_astra_*.py`: "main's figure rule" is "the legacy figure rule", and "the residual is an owner
  question" is "the residual is left open".
- `test_prescription_passages.py`: "today's choice" (the facet's first linked span) is "the unranked choice".
- `test_probe_block_end.py:94`: "the current P1 receipt" is kept: no `P1` receipt is named in `src/`, and the file does
  not say what it is.
- `test_pr4_superseded_claims_landing.py`: "Interaction (i)" and "(iii)" are kept as the record's own numbering.

### Data strings left for the follow-up

- The modelling-findings files' strict xfail reasons begin with the triage's ids: "observation 1:"
  (`test_modelling_findings_lesson_weight.py:21`, `:36`), "observation 15:", "observation 19:" (`..._evidence.py:31`,
  `:82`), "observation 20:" and "D6:" (`..._prefetch.py:27`, `:52`), "observation 22(d):" (`..._probe_admission.py:48`),
  "observation 16:" and "C1 (plan review):" (`..._reveal_screen.py:29`, `:36`, `:49`, `:59`), "observation 11:" and
  "D2:" (`..._router.py:53`, `:172`), "D3:", "D4:" and "C3 (plan review):" (`..._review_log.py:54`, `:89`, `:106`),
  "observation 14:" and "C4 (plan review):" (`..._exam_readiness.py:117`, `:139`).
- `test_p0_projection_cutover.py:336`: the assertion message "... must be superseding INSERTs (ruling A)".
- `test_open_world_gate.py:48`: the asserted `spec_ref` prefix `"§14.1"` (the gate's own data, from `src/`).
- `test_probability_cli.py:148`: "no consumer until router R2" (the router's name; harmless).
- `test_notes_as_learner_text.py`: the planted sentinel `PASSAGE-SENTINEL-c5-L0` (harmless).
- The test names and file names that carry stage, finding and round ids (listed above): node ids, kept.

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every file changed since wave W's record, after the last group's commit):

    proof: 172/172 files comment/docstring-only vs 1d282203cc

The only files changed since `de33b24084` are those 172 `test_*.py` files, all from the order list; `ruff check` on
each commit's files: "All checks passed!" (`commit.sh`). Each added line was checked for the 120-character limit and
for a closing-quote line added or removed (`chk.sh`). The edits were exact replacements (`specs/s01.py` to
`specs/s09.py`), read back after each batch. Slips caught before a commit: replacements that ended mid-line left
lines over 120 characters in about twenty docstrings, rewrapped (`specs/rw.py`, or `specs/wrap.py` for a bounded
range, which refuses a range ending on a closing-quote line or holding a code line); the first banner edit in
`test_probe_longform_families.py` removed "§9.5 coverage: the" and "§10 generation: pending" whole, dropping words
of the section names, which went back ("coverage: the integrative gap clears", "generation: a pending procedure
episode yields ..."); a trailing comment in `test_one_retrievability.py` went to 143 characters and was shortened.
No reflow joined a closing quote or a code line, and no code or data string changed (the proof held each time).

Tests: the edited files themselves, at most 20 per run, `-n 2`, `-m "not arc_close"`, in a 4 GB scope
(`MemoryMax=4G`, `MemorySwapMax=1G`), one run at a time (`runseq.sh`), on committed code with no edit to a file in a
running selection; the text-reading tests together after the last group, and `test_architecture.py`,
`test_identity_pins.py` and `test_lesson_steps_ls2_census.py` alone.

- group 1 (29 files; `test_notes_never_read.py` ran with the readers): "79 passed, 16 xfailed in 70.43s"; "186
  passed, 2 xfailed in 51.67s" (the xfails are the modelling findings' strict xfails, expected);
- group 2 (29): "179 passed in 79.22s"; "486 passed in 106.65s";
- group 3 (34): "251 passed, 12 skipped in 154.66s"; "141 passed, 3 skipped in 27.00s";
- group 4 (38): "170 passed in 20.75s"; "215 passed, 2 skipped in 58.16s";
- group 5 (40; `test_public_tip_guards.py` ran with the readers): "486 passed, 9 skipped in 66.99s"; "369 passed in
  24.99s";
- the tests that read test files' text or imports (`test_test_layout.py`, `test_notes_never_read.py`,
  `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_affected_tests.py`,
  `test_protection_surface_sets.py`, `test_cli_help_snapshot.py`): "179 passed in 62.25s"; `test_architecture.py`
  alone: "18 passed in 28.27s"; `test_identity_pins.py` alone: "376 passed in 17.93s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 24.68s";
- in all, 3,144 passed, 18 xfailed (strict, expected), 26 skipped, nothing failed.

### Where wave X stopped

All 249 files of `~/.cache/learnloop-csweep/x/order.list` are handled; the last is
`tests/test_reader_ca2_codex_review.py`. Commits: `37156b1a7e`, `282bce8931`, `e267734035`, `8ff953bb5b`,
`c128056b13`, then this record. No vault note was regenerated (the landing does that). The tooling (`commit.sh` with
`BASE=1d282203cc`, `show.py`, `tally.py`, `kept.py`, `strscan*.py`, `chk.sh`, the edit scripts under `specs/`,
`runseq.sh`, the run lists and logs, `unedited.list`, `newflag.out`) is in `~/.cache/learnloop-csweep/x/`.


## Wave Y

Scope: the next batch of `test_*.py` files under `tests/`, at base `1d282203cc` (the branch sits on origin/main
`03338adc9f`, waves T and U merged; none of these files changed in between), in the order of
`~/.cache/learnloop-csweep/y/order.list`: from `tests/test_reader_ca2_fix_orchestrator.py` to
`tests/test_rerun_proposals.py` (198 files, every one read; 181 edited; 1,150 flagged blocks). One commit per group of
about 50 files, one small follow-up commit, then this record. The method, the proofs and the decisions are waves O's,
P's and U's (tooling copied to `~/.cache/learnloop-csweep/y/` from `u/` and `w/`: `commit.sh`, `show.py`, `strscan.py`,
`strscan2.py`, `reflow.py`, `fixlong.py`, `extra.py`, `kept.py`, `tally.py`, `runseq.sh`, `chk.sh` and
`specs/lib.py`/`hdr.py`, with the worktree path `learnanything-csweep2` and `BASE=1d282203cc`; `proof.py` unchanged).
New this wave: `specs/lines.py`, a line-addressed edit (each old text must occur once in its line) and a header
rewriter that takes both `# -- X --` and `# --- X ---` banners and keeps each line's length. Every replacement was
written by hand in a spec under `specs/` (`y01.py` to `y20.py`) and read in the diff.

- No name changed: test files, functions, fixtures, classes, markers and parametrize ids keep their stage ids
  (`test_reader_ca2_fix_orchestrator.py`, `test_reader_rw2b_fix10.py`, `test_required_method_round3_rereview.py`,
  `test_f16_*`, `test_rd7_61_*`, `test_round4_f2_*`, `test_rereview_f10_*`, the `pre_fix` and `gated_successor`
  fixtures, constants such as `RW2B_KEYS`, `RW3B_OFF`, `NOT_LANDED`, `RW4A_ACTIONS`, `TE1_SCHEMA_SHA256`), because node
  ids seed pinned draws and ledgers, docs and the desktop's tests cite them. No data string changed.

### What was checked before editing

`show.py` flagged 23 of the 198 files for `__file__` or `getsource`. Every `__file__` is a path lookup (goldens and
fixtures under `tests/fixtures/`, `src/`, `migrations/`, `pyproject.toml`, the desktop's `opParity.json` and
`readerBoundOffersOnlyAsk.json`, a `git archive` of `fab576ac1` for the base `ask_history`), and every `getsource`
reads a `src/` module (`reader_followups`, `followup_gate`, `with_digest`). No file in the batch reads its own or
another file's `__doc__`, and none has a `--write` main. Every file's name was looked up in `tests/`, `scripts/`, `src/`
and the desktop's sources: the references are imports and helper modules' docstrings, `tests/goldens/structure.toml`'s
list of stage-named test files (names), `test_test_layout.py`'s base-run fallbacks (names),
`test_sqlite_file_copies.py`'s audited copy calls (code lines), `scripts/refactor_measures.py`'s
`T4_DYNAMIC_PATCHES` (code lines of `test_reader_rw4b_fix6.py` and `test_reading_hardening_verify_fixes.py`), the two
rw2b base-sequence scripts that `test_reader_rw2b_fix10.py`/`fix11.py` run against `7d4c5f4ce` (their own text is not
in this batch), and prose pointers in `src/` and the desktop tests. `test_architecture.py`'s scan of every line under
`tests/` for the retired codex and services packages' dotted names: no rewrite writes them. No test hashes a touched
file or counts its comments.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`; a block is kept when its exact text is still in
the file):

| Group | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_reader_ca2_fix_orchestrator` to `test_reader_rd0_guards_migration` | 50 | 48 | 253 | 224 | 29 |
| `test_reader_rd0_migration` to `test_reader_rw1b_final_verify` | 50 | 45 | 123 | 97 | 26 |
| `test_reader_rw1b_fix_round4` to `test_reading_request_sweep` | 50 | 48 | 392 | 334 | 58 |
| `test_reading_step_switch` to `test_rerun_proposals` | 48 | 40 | 382 | 253 | 129 |
| all | 198 | 181 | 1,150 | 908 | 242 |

Of the 242 kept blocks, 72 are `# noqa` directives. The 17 files read and not edited: `test_reader_progression`,
`test_reader_rd0_guards_migration`, `test_reader_rd10_migration`, `test_reader_rd6_fix_freshness`,
`test_reader_rd6_fix_reads`, `test_reader_rd7a_migration`, `test_reader_rd8a_migration`,
`test_reader_seen_spans_migration`, `test_reader_topic_question_work_migration`, `test_recall_calibration`,
`test_regrade_paid_recovery`, `test_rejected_grade_retry`, `test_repair_splice`, `test_replay_keeps_diagnosis_ids`,
`test_repositories`, `test_repository_scopes` and `test_rerun_proposals` (each `.py`): their flagged blocks, where they
have any, are directives, "no longer" as a state ("no longer name the quote"), a "wave" of requests, "spec" as
specificity, ledger rows (`D-16`, `D-24`) or reasons already.

### What the ids named

- Stage ids that stood for a feature now name it, as earlier waves did: CA2 (one Ask, the one help rule), CA3 (compare
  from anywhere, the compare scope), CA4 (the table by point), CA5 (also in your books), CA5a (find this section in
  my other books, its peek), CA6 (side by side), CA6b (the passage-identity guard), RW1a (the inquiry, the reconnect),
  RW1b (the intentions, the intent box, active reading), RW1c (the Reader tutor), RW2a (the workbench), RW2b + H3
  (workbench help), RW2c (the help switches), RW2d (the field signals), RW3a (margin cues), RW3b (discovered cues),
  RW4a/RW4b/RW4d/RW4e (the library compare, the exercise finder, the compare keep, the roles request), RW5a/RW5d
  (figures, show me, figures in lessons), RW6a (the Reader recap), RW6b (Reader follow-ups and the digest's
  narrative), RW7a/RW7b (reading paths, the reading guide), RD0-RD10 (the Reader workbench v2: its fences, reads,
  ink, goal lens, inline checks, lesson windows, video), C0a/C0b/C1/C2b (the coverage judge, the deliverable path, the
  curriculum's plan, the vault's own notes), DL1/DL2 (the daily plan, the intent control), T6 (the source-retrieval
  tutor), KM2/KM4 (from mvp-0.7, the canonical projection and the mechanism vocabulary), Slice 2 T1 (recurrence
  groups), PR-2/PR-5/M2 (the phone's full sync, request origin, the phone host), PF-c (the final-answer check), B5
  phase 2 (the receipt itemization), B6 (remediation episodes), B8 (decision records). Migration comments name the
  migration by number and file: "TE1's 234 and TE1b's 236" is "234 and 236 (teacher lessons, lesson suggestions)",
  "Reader RW5a's 216 and RW7a's 217" is "216 (interactive figures) and 217 (reading paths)", migration 271 by its file
  `reader_workbench_inline_checks_fix`.
- Review files whose docstring listed findings now state the case each test holds: the eighteen-round Reader tutor
  file (`test_reader_rw1c_review.py`: "R1 (F8, the verify's reproduction): ... the old 2,000-character cut turned the
  gap into "... 2/13"" is "Key 2/13 ... a plain 2,000-character cut would turn the gap into "... 2/13""; its fifteen
  section headers, "Fix round 3 (orchestrator)" to "Fix round 12 (orchestrator rulings)", became "the replacement row
  must count where the bound question would", ..., "canonical is a fixed point; the guard reads only delivered
  text"), the follow-up rounds (`test_reader_followups_round3.py`'s "Round 2 retired a live check ... Round 3 removes
  retirement by reconciliation" is "Retiring a live check whenever a resumed search stopped selecting it would lose
  checks ... So nothing is retired by reconciliation"), the workbench help fix rounds 3 to 15, the method-explicit
  series (`test_required_method_reopened.py`: "The verify found five ways the text ... could still drift" is "ways
  the text, the ledger or the certification status could drift from the ``required_method`` field", each finding
  stated as what must not happen and what holds instead), and the re-read safety, reading hardening and
  rebuild-equivalence reviews. Section headers that named only an id (`-- F15: ...`, `-- Codex review (job ...)`,
  `-- orchestrator fix round (whole-stage verify ...)`, `== Re-review (Codex, job ...)`) name what their tests hold.
- Spec sections, gate, note and question ids, UX state ids and owner decisions went ("(spec §12.6.1, decision D15)",
  "(G47; orchestrator note 2)", "W14 states", "K5: ... (owner 2026-10-26: B3's rule)", "Owner decision 2026-07-20",
  "owner ruling Q1", "redesign 2026-10-14", "Owner rule 2026-10-13", "UX audit part 4, UX-144"); where a sentence
  quoted the owner ("this should get passed to glm-ocr then passed as text directly") it became the plain statement.
- History phrased against a fix ("Before the fix ...", "used to ...", "as before", "today's", "landed after this
  golden", "now") states the invariant or the hazard: `test_reader_dialogue.py`'s "L3 (regression): ... Before the fix
  only caller-declared ids were burned" is "... so burning is not left to caller-declared ids";
  `test_reading_hardening_review_fixes.py`'s "When the settle failed ... the cancel still went through" is "Were a
  cancel and the settling of the book's reading request two commits, a failed settle ... would let the cancel go
  through"; the switch-off pins' "(landed after this golden was recorded)" is "(newer than this golden)".
- The Codex job paths under the home directory (`~/.cache/codex-agent/jobs/...`) in the reading-hardening and
  reading-request docstrings went: they named a machine path in a tracked file.

### Stale claims fixed

- Version chains: `test_reader_ca2_one_ask.py`, `test_reader_followups_successor.py`,
  `test_rebuild_equivalence_review.py`, `test_reading_step_switch.py` and `test_recurrence_commands.py` called
  mvp-0.38, mvp-0.40, mvp-0.22, mvp-0.24 or mvp-0.42 "the latest" (the assertion beside each says mvp-0.87); they
  now say every later tag follows, up to the latest. `test_reader_dialogue.py` and `test_reader_rw1c_review.py` put
  the one help rule at mvp-0.34 (it is mvp-0.35, `ONE_ASK_ALGORITHM_VERSION`).
- `test_reader_observation_records.py`: "Today's only source is RW1a's reconnect ...; the builders ... read nothing
  until those phases write rows" (``formative_answer_observations`` and ``prediction_observations`` read their rows,
  and `test_reader_formative_texts.py` gets records from the first) now lists the three sources.
- `test_reader_formative_texts.py`: "workbench_text ... nothing reads it yet" (``learner_text`` dispatches it to
  ``workbench_text``) now says an id with no such text reads as nothing.
- `test_reader_recap.py`: "no ladder before RW2b" is the recap's own rule (its summary sets ``highest_help_level``
  to None: it does not read the help ladder); "RW5a has not landed" is "no figure prediction in this vault".
- `test_reader_intentions.py`: "orient, until RW4a and RW7a land" and "Actions ... for phases that have not landed
  (RW4b, RW4d, RW7a, DL3)" now describe the switched actions and the ids the catalogue does not hold.
- `test_reader_tutor_offers.py`: ""Make this explorable" waits for RW5b, which is not on main" (the Reader projects
  figure offers) now says the figures' offers are not tested there.
- `test_reader_rw2b_fix3.py`: the docstring's "A name resolves only to a definition an earlier step ... writes" and
  the header "Names: a definition written earlier resolves" (the tests below them say no name resolves) now say a
  name never resolves.
- `test_reader_rw3b_migration.py` and `test_reader_rw7a_migration.py`: "The 213 -> 215 upgrade (AD2+AD3 holds 214 on
  its own branch ...)" (the test upgrades from 214) and the like now state the upgrade the test runs.
- `test_rebuild_orchestrator.py`: "Teacher TE1 (migration 230)" is migration 234 (`234_teacher_lessons.sql` creates
  `lesson_weight_state`).
- `test_recurrence_benchmarks.py`: "Phase 5a's ``learnloop embeddings compare`` ... is not on this branch ... Once 5a
  merges, the real harness test below runs instead of skipping" (`ops/embedding_compare.py` exists and the next test
  imports it) now describes the contract copy and the real-harness test.
- `test_required_method_round3_final_verify.py`: "Every case exists only in a vault that ran this unmerged branch:
  main has no ``required_method``" now names the vaults that froze method contracts before key identities.
- `test_remediation_cold_retry.py`: "the §4.3 sweep" is ``sweep_expired_cold_retries``, the call below it.

### What was kept, and why

- `# noqa` directives (72 blocks); version tags beside their behaviour; the floor terms; the algorithm predecessor
  and successor; the owner lane and its copies; the owner (the vault's owner) and FSRS or grading "review" as domain
  words; "today's spend" and "Today's plan" (the day's, and the Today screen).
- Names the code itself uses: router R0/R1/R2a/R2b/R2c, the M1 review run, the M3 report, B1/B3 (the benchmark suite
  names), P6 (named in `recurrence/benchmarks.py`'s report), U-021 and U-022 (named in the parameter registry and its
  CLI), `te2` (the module `learnloop.teacher.te2`), the `TE1_*` pins, PF (the PF sandbox's and pipeline's own name).
- Ledger row pointers present in `docs/reviews/refactor-bug-ledger.md` (`K6-6`, `K6-14`, `D-1`, `D-6`, `D-16`,
  `D-24`, `D-35`, `D-36`, `D-52`, `D-53`) and the architecture map's row ids (`S11`, `S13`, `S14`, `B2`, from
  `docs/reviews/architecture-map-2026-11-08.md`), cited as the map's; record pointers under `docs/reviews/` (now
  marked "record:"); the tree hashes a golden, a fixture or a base run is recorded on (`7d4c5f4ce`, `c9ad9cce1`,
  `fab576ac1`, `3988cf778`, `a76c8358a`, `09c9f8d3`, `50f502ac0`, `e96075e94`, `9b933cc21`).
- Fixture labels that look like ids: the rubrics R, R1, R2, the sessions and readings A, B, B1, B2, the passages S1,
  S2, the questions Q1, Q2, the deletes D1, D2, the fixture book's "Lay §5.2".
- `test_recurrence_live.py:133` "R1: shortlisted by embedding, rejected by the judge" and
  `test_required_method_grading.py:111` "(P1)": neither the file nor the code it tests says what R1 or P1 is, so
  both were left rather than guessed.

### Where I was unsure

Rewrites whose wording rests on an inference from the test body or the source rather than a line that states it
(line numbers at the group commits):

- Section headers made from the test names below them: `test_reader_rw1c_review.py` (fifteen headers),
  `test_reader_rd7a_inline_checks.py:578, 896`, `test_reader_workbench_rw2a.py:785, 966, 1055`,
  `test_reader_rw2b_review.py:554`, `test_reader_rw2b_fix3.py:63`, `test_reader_rw2b_fix6.py:32`,
  `test_reader_rw5d_p4b_teacher_visuals.py:437`, `test_reader_passage_check.py:324`, `test_reading_paths.py:784,
  1059`, `test_reread_safety.py:712, 1028`.
- `test_reader_ca2_one_ask.py:339`: "(the subscription is not metered per request)" for "(Codex review F8, kept by the
  owner 2026-10-26)", from the asserted ``remaining`` of None on the default route.
- `test_reader_rw2b_fix4.py:11`: item 5, "(Codex for ``workbench_check``: rejected, no code change)", became "(no
  rule: the check's route is unchanged)".
- `test_reader_rw2b_fix14.py:5`: "(rejected as a defect)" became "(by design, not a defect)".
- `test_reader_rw6b_p2_landing.py`: "C1" read as the curriculum's plan (wave U's naming); the fixture variable `c1`
  stays.
- `test_reading_paths.py:109`: "before data capture A5 gave that branch its floor" became "before that branch had its
  floor".
- `test_regrade_contract_successor.py:804`: "(pre-existing; see the review's open questions)" became "(as it did
  before contracts)".
- `test_recall_coverage_interventions.py:443`: "not facet uncertainty as D2a read it: placement (mvp-0.11) no longer
  opens that episode, and ``placement.initial_probes`` keeps it, as D2a's group C ports do" became "... placement
  (mvp-0.11) opens that episode only with ``placement.initial_probes``, which this test turns on".
- `test_rebuild_writes_no_grade_record.py:1`: the first line, "Review round 3, FR3-6 (class 3: a rebuild writes raw
  evidence), by the owner's decision (option b)", became a summary of the docstring's own rule.
- `test_reader_digest_narrative.py`: "part 1" is kept where it names the digest's follow-up plan, as the test names do.

### Data strings left for the follow-up

None of the batch's data strings carries provenance that a reader would trip on: a scan of every non-docstring
string for finding, round, stage, gate, spec and date patterns found fixture times, SQL and the reading-path labels
("Next: read §1 Eigenvalues ..."). Names kept by rule: the golden-writing environment variables
`RW1C_WRITE_GOLDEN` and `LEARNLOOP_WRITE_RW3B_PIN`, and `test_recall_calibration.py`'s skip reason "ledger D-24:
..." (a ledger pointer).

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over the 181 files this wave changed, after the follow-up commit):

    proof: 181/181 files comment/docstring-only vs 1d282203cc

The only files changed are those 181 `test_*.py` files (the record aside). `commit.sh` ran the proof and `uv run
--no-sync ruff check` on each group's files before its commit ("All checks passed!" each time). Tests, each run at most
20 files, `-n 2`, `-m "not arc_close"`, in a 4 GB scope (`MemoryMax=4G`, `MemorySwapMax=1G`), one at a time
(`runseq.sh`), on committed code with no edit to a file while a run that included it, or a run of the text-reading
tests, was going:

- first group (48 files, three runs): "208 passed in 48.87s"; "201 passed in 15.56s"; "209 passed in 11.90s";
- second group (45 files, three runs): "189 passed in 34.18s"; "306 passed in 15.59s"; "134 passed in 13.32s";
- third group (48 files and the three group 1 files of its commit, three runs): "493 passed in 80.23s (0:01:20)";
  "165 passed in 44.42s"; "268 passed in 83.56s (0:01:23)";
- fourth group (40 files, two runs): "271 passed, 2 skipped in 58.31s"; "562 passed in 79.43s (0:01:19)";
- `test_test_layout.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_sqlite_file_copies.py`,
  `test_notes_never_read.py`, `test_affected_tests.py`, `test_cli_help_snapshot.py`,
  `test_config_digests_are_provenance.py`, `test_evidence_cutoff_census.py`: "79 passed in 78.07s (0:01:18)";
- `test_architecture.py` alone: "18 passed in 27.79s"; `test_identity_pins.py` alone: "376 passed in 17.79s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 24.36s";
- the follow-up commit's file, `test_reader_rd4_emission.py`: "21 passed in 2.72s";
- in all, 3,509 passed, 2 skipped, nothing failed.

### Slips, and how they were caught

- A `reflow.py` range on `test_reader_tutor_switch_off.py` was one line too long (an earlier replacement had shortened
  the paragraph) and pulled the docstring's closing quotes onto its last text line; `chk.sh`'s closing-quote count
  showed it at once and it was put back before the commit. No other closing-quote line moved.
- A replacement in `test_remaining_decision_records.py` split a bullet's first line but left the rest of the old
  second line on the new one (158 characters); `chk.sh` caught it and the bullet was rewrapped by hand.
- Several rewrites ran past 120 characters (`test_reader_rd0_protocol.py`, `test_reader_rd4_migration.py`,
  `test_reader_rd7_fix_migration.py`, `test_reader_rd7b_cold_followup_parity.py`, `test_reader_rd8a_render.py`,
  `test_reader_rw3b_migration.py`, `test_reader_rw5d_p4b_teacher_visuals.py`, `test_reader_tutor_switch_off.py`,
  `test_reading_hardening_landing.py`, `test_rebuild_closed_row_answer.py`, `test_receipt_exactness.py`); each was
  rewrapped and read. `test_reading_paths.py:64` is a code line with a trailing comment that was 217 characters at the
  base and is 156 now.
- The tally's regex misses "verify", "Round N" and "on main"; `extra.py` and a wider scan over all 198 files before the
  third commit found about thirty-five more (the "The verify's reproduction" comments in the workbench help and
  method-explicit files, `test_reading_paths.py`'s "Ruling 1 (verify High 1)", the "Round 3:" comments in the
  method-explicit items file, and three "Round N" comments in group 1's follow-up files, which went into the third
  commit with a line in its message).
- The third commit's message first credited it with the teacher migration's number (a group 4 file) and then with
  "the latest tag"; it was amended twice, message only, before anything else was committed.
- One rewrite was found too strong after its commit: `test_reader_rd4_emission.py:53`'s "pad text only names gaps"
  claimed more than the assertion under it (``pad_text`` is a non-serving source kind); it was corrected in its own
  commit (`cf5bfa6c42`, "pad text is a non-serving source") and that file run again.
- No code or data string changed in any commit: the proof held each time.

### Where wave Y stopped

All 198 files of `~/.cache/learnloop-csweep/y/order.list` are handled: the last file is `tests/test_rerun_proposals.py`.
Commits: `da019dd6d4` (test_reader_ca2_fix_orchestrator to test_reader_rd0_guards_migration), `739c58feec`
(test_reader_rd0_migration to test_reader_rw1b_final_verify), `5341842fd9` (test_reader_rw1b_fix_round4 to
test_reading_request_sweep, with three group 1 files), `d5d8641c12` (test_reading_step_switch to
test_rerun_proposals), `cf5bfa6c42` (the follow-up on `test_reader_rd4_emission.py`), then this record. No vault
note was regenerated (the landing does that).

The tooling (`specs/` with `lines.py`, `chk.sh`, `fixlong.py`, `extra.py`, `kept.py`, `commit.sh`, `tally.py`,
`runseq.sh`, the run lists and logs) is in `~/.cache/learnloop-csweep/y/`.

## Wave Z

Scope: the next batch of `test_*.py` files, at base `1d282203cc` (origin/main; the branch is stacked on wave X's
record, `d52551905f`, and none of these files changed in between), in the order of
`~/.cache/learnloop-csweep/z/order.list`: from `tests/test_residual_diagnostics.py` to
`tests/test_source_retrieval_rereview_cost.py` (245 files, every one read; 208 edited). The method, the proofs and
the decisions are waves O's, P's, T's, V's, W's and X's (tooling copied to `~/.cache/learnloop-csweep/z/`, base
`1d282203cc`): no name changed (files, functions, fixtures, classes, markers and parametrize ids keep their stage
ids: `test_ro0_codex_review.py`, `test_ro5_landing.py`, `test_rw2c_fix_round2.py`, `test_rw7b_fix_round2.py`,
`test_sketch_sandbox_review.py`, `test_router_g4_restraint.py`, `test_f1_...`, `test_r5_3_...`, the `ro4`/`ro5`
ids), and no string literal that is data changed.

### What was checked before editing

`show.py` flagged 28 of the 245 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`.
Every hit reads `src/`, `migrations/`, `fixtures/`, the desktop's corpora under `apps/`, a pin or golden file beside
the test (`reveal_read_identity_pins.json`, `sidecar_serializer_snapshot.json`, the roles switch-off goldens), or a
base tree extracted with `git archive` (`test_rw2c_fix_round2.py`, `test_rw2c_switch_off.py`, the roles switch-off
tests); none reads a test file's docstring or comment. `test_reveal_read_identity.py` has a capture entry point
that reads no `__doc__`. Two tests copy a helper script into a base tree and run it (`tests/rw2c_base_sequence.py`,
`tests/rw2c_state_parity.py`); neither helper is in this wave. Across `tests/` and `scripts/` the readers of test
files are the ones waves T to X listed: `test_notes_never_read.py` (greps for `install_fake_tend` and
`LEARNLOOP_NOTES_TEND`, which no rewrite names), `test_architecture.py` (the retired codex and services packages'
dotted names, which no rewrite writes), `test_public_tip_guards.py` (windows of the replaced transcript, which no
rewrite quotes), `test_test_layout.py` and `scripts/affected_tests.py` (imports), `test_sqlite_file_copies.py`
(copy calls in code lines) and `scripts/refactor_measures.py` (monkeypatch code lines in four test files, none in
this wave). The helper modules that name a wave Z file (`tests/ro*_helpers.py`, `tests/rw*_helpers.py`,
`tests/sidecar_*_helpers.py`, `test_affected_tests.py`) name it in prose or an import only.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`):

| Group (commit) | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_residual_diagnostics` to `test_ro4_trace_report` (`ee1b7b1858`) | 50 | 41 | 181 | 137 | 44 |
| `test_ro4_traces_migration` to `test_router_failure_records` (`e602fd5323`) | 50 | 48 | 295 | 236 | 59 |
| `test_router_g1_feasibility` to `test_scheduler_requested_floor` (`73e625e1fd`) | 50 | 47 | 290 | 206 | 84 |
| `test_scoreboard` to `test_sidecar_registry` (`c49adcfbbf`) | 50 | 37 | 212 | 153 | 59 |
| `test_sidecar_remediation_surfaces` to `test_source_retrieval_rereview_cost` (`ce7894a5ac`) | 45 | 35 | 175 | 144 | 31 |
| all | 245 | 208 | 1,153 | 876 | 277 |

Of the 277 kept blocks, 57 are `# noqa` directives. No block was deleted outright: every one held a reason beside
its id. The 37 files read and not edited are listed in `~/.cache/learnloop-csweep/z/unedited.list`: 21 had no
flagged block, and the rest hold only directives, version tags, the predecessor and successor, "Codex" as a
provider, "review" as an FSRS review or a held-for-review grade, "follow-up" as the product's word, or "today's" as
the current day.

### Kinds of rewrite

- The review-regression files (`test_ro0_codex_review.py`, `test_ro0_codex_verify.py`, `test_ro4_codex_review.py`,
  `test_ro5_codex_review.py`, `test_ro5_codex_rereview.py`, `test_ro5_landing.py`, `test_ro6_codex_review.py`,
  `test_ro6_codex_rereview.py`, `test_ro6_landing.py`, the `test_rofu_*.py` follow-up files, `test_rospeed*.py`,
  `test_rw2c_fix_round2.py`, `test_rw2c_fix_round3.py`, `test_rw7b_codex_review_fixes.py`,
  `test_rw7b_fix_round2.py`, `test_serve_eligibility_review.py`, `test_section_coverage_review.py`,
  `test_secondary_attach.py`, `test_session_ownership.py`, `test_sketch_*.py`, `test_source_retrieval_guards.py`,
  `test_source_retrieval_rereview_cost.py`, `test_source_exercise_*.py`, `test_source_first_needs.py`,
  `test_router_*`) lose the finding ids (`F1`-`F20`, `N1`-`N3`, `M1`, `L4`-`L8`, `A1`-`A5`, `V1`), the severities
  ("(High)", "(Medium)", "one Medium and four Low"), the landing rulings (`R1`-`R14` of the router objective's
  stages and its follow-up batch), the re-review, final-verify, scoped-verify and fix-round labels, the Codex job
  ids, the orchestrator's decisions and the reviewer names (Codex as reviewer, Astra, Sol). Each docstring keeps
  the defect it guards against, as "The defect:" or "The reproduction:" where the text was a past-tense account,
  and "Before the fix" where a number before and after is the point. Bare-id banners (`# -- F1 ---`,
  `# -- R2 (F11) ---`, `# -- Codex review F1, F6, F8 ---`, `# -- G1 / G2 / G9 ---`) gain the name of what their
  section tests ("a slow LLM never suppresses the numeric answer", "the return slope's integration adapts to the
  posterior", "an inserted follow-up's answer, displacement, kept room", "feasibility, irreversible blocks, learner
  picks"). A banner keeps its width.
- Stage ids name the feature: RO0 (the router objective's receipts; the receipt rows keep their numbers, which the
  report's row keys use: `1_disclosure_state` to `12_trajectory`), RO1 (availability, the availability tag
  mvp-0.46), RO2 (the history forecaster; its rungs `H0`-`H3` are the code's), RO4 (the router objective, its value
  estimator), RO5 (the randomized checks, the stop coin and its return model), RO6 (the learned tail), the
  follow-up batch's rulings by their switches (the consistent review draw, the monotone combiner, the AD link, the
  latent start, the stable logit), RW2c (the workbench's help outcomes, worked examples, compared methods and drawn
  passages), RW2d (the workbench's signals), RW3b (discovered cues), RW4a/RW4b/RW4d/RW4e (the library ask, the
  library's exercises, syntopic reading, role proposals), RW5c (checked labels), RW5d P2 (show-me figures' sketch
  tier), RW7a/RW7b (reading paths), C0a (the curriculum's section coverage), CA2/CA3/CA4 (the Ask panel, the
  compare scope and by-point switches), T1 (the plan-first transport), T6 (source retrieval), S5 (retrieval
  interventions, as `retrieval_intervention_outcomes` holds them), SG1/SG2 (slip or gap's sensor and value), TE1,
  TE3a, TE8a (the teacher), mobile PR-1 and PR-4 (the phone host's secondary attach, session ownership), FG1 (the
  follow-up workflow), refactor B2 and B6 (a router failure's and the slate's decision records, beside ADR-017),
  ING M3-M8, KM3b, KM4, P0.3, P0.5, P2, P3, "slice 2", "Slice 2 T6", "Stage 7" (a planted-truth simulation),
  checkpoint 3 and 4.
- Spec, plan and design sections went (`spec_router_objective_v1` §4 to §10, `spec_reader_workbench_v1`,
  `spec_mobile_tailnet_v1`, `spec_source_ingestion_v2` §1 to §15 and its "§14 rows", `spec_probe_eig_redesign.md`,
  `spec_slip_vs_gap_v1.md`, `spec_deliverable_curriculum_v1`, `spec_irt_difficulty.md` §12, "Meas §3.A6", "plan §9
  R2a, item 3", "implementation_plan_v1.md items 4.1/4.3/4.4", "design §C.3", "regression test 37"), as did gate
  ids outside the pre-registered simulations (`G1`-`G9` of the router, `G5`, `G10`, `G12`, `G20`, `G22`-`G25`,
  `G45`, `G47`, `G-C1`, `G-SM9` to `G-SM19`, `G-AD3-13`), now stated as the guarantees ("no leakage", "replay",
  "learner picks", "the kill switch"), UX and plan ids (`U-021`, `U-022`, `U-025`, `U-033`, `Q1`, `Q7`, `Q33`,
  `D11`, `D12`, `D2`, "owner Q7"), audit ids ("Audit L9", "Audit L6/D10", "the map's S1"-"S15", "UX audit F32") and
  dated owner decisions.
- Examples:
  - `test_ro6_landing.py`: "Router objective RO6's landing onto main: the orchestrator's rulings, each reproduced by
    a test (Codex's final verify, job 20261105-152054-h2C3A5, for R1-R3; ...)" is "Router objective, the learned
    tail's estimator and serving rules: each reproduced by a test that fails on the source before its fix"; its
    bullets "**R1** (F1 reopened)", "**R2** (F8)", "**R3** (F9)", "**R4**" are "**Missing terms**", "**The
    objective's hash**", "**Off the serving path**", "**Intent to treat**".
  - `test_rofu_ad_latent.py`: "The follow-up batch's landing ruling R10: ... R9 first took the point inverse
    ``F⁻¹(p̄)`` and then added the decision's variance when drawing ``η``, applying the uncertainty twice (Codex's
    N1). Now the rollouts read ..." is "Taking the point inverse ``F⁻¹(p̄)`` and then adding the decision's variance
    when drawing ``η`` would apply the uncertainty twice. So the rollouts read ...".
  - `test_sg_slip_vs_gap.py`: the owner's quoted words and date ("cold_failing can be from 1 severe bayesian
    surprise ..." (owner, Nov 9)) are the rule: "A cold failure can come from one severe surprise, from two mild
    ones, or from none, when the misses were trivial arithmetic: the router, diagnosis and teacher decide which
    through the algorithm, not a fixed rule."
  - `test_router_r2a_landing.py`: "R2a was built before exam protection landed, so its learner-state card read
    main's corpus predicate ..." is "A learner-state card that matched only an item's provenance refs by extraction
    and span id would miss exam material."
  - `test_source_append.py`: "Plan item 5.4 / Meas D2 moved the *mint* gate upstream ... D2 also says Phase D's
    review loop is "otherwise unchanged", and it is — §14's near-duplicate doctor ..." is "The *mint* gate runs on
    the append path too ... ("alias-not-mint"). The review loop is otherwise unchanged: the near-duplicate doctor
    ...", and the later "D2" and "§14" are "alias-not-mint" and "the doctor".
  - `test_rw2c_fix_round3.py`: "Reader workbench RW2c, fix round 3 (orchestrator verify of a1027ed04): one Medium and
    four Low." with items `M1.`, `L4.`, `L8.`, `L6.` is "The Reader workbench's worked examples and compared methods:
    four rules." with bullets; the banner "M1: the reviewer's probe" is "a reworded valid step is no progress".
  - `test_ro0_codex_verify.py`: "RO0's Codex verify (job ...) reopened F1 and F7; the landing's rulings R1 and R2
    fix them." is "Two rules for the router objective's receipts, each with the reproduction it answers."; the
    rules keep their labels `R1` and `R2`, which the docstring defines and the section banners use.
- Comments naming the owner's vaults, books, machine or checkout say "a vault", "real working vaults" or "a
  checkout": `test_rofu_speed.py` and `test_rospeed_ad_link.py` ("arxiv_v2's 22 topics", "the arxiv_v2-shaped
  decision"), `test_router_r2a_serving.py` and `test_router_r2b_serving.py` ("the owner's working vaults"),
  `test_retired_config_identities.py` ("The owner's vaults set none of them"), `test_rw5c_plain_words.py` ("the
  owner's books"), `test_s0_landing.py` ("The owner's checkout holds a cloned repository").

### Stale claims fixed

- The successor tests' "RO5 (mvp-0.48), RO6 (mvp-0.49), the follow-up batch (mvp-0.50) and teacher TE2 (mvp-0.51)
  landed after it and keep it" (`test_ro1_successor.py`, `test_ro4_successor.py`, `test_ro5_successor.py`,
  `test_ro6_successor.py`, `test_rofu_successor.py`, `test_sg_successor.py`, `test_section_end.py`) now count the
  later tags, read from the assertion beside each (`SUCCESSOR_CHAIN[-42]` is "Forty-one later tags follow it in the
  chain, up to the latest").
- `test_route_rules_in_grader.py`: "router R2a's staged frame (mvp-0.23, the latest)", beside an assertion that the
  latest is mvp-0.87, is "Every later tag, from value-of-information stopping (mvp-0.21) on".
- `test_serve_eligibility_review.py`: "A new vault starts at the latest successor (mvp-0.40 since curriculum C1, ...
  the intent successor mvp-0.29)", beside `== "mvp-0.87"`, is "A new vault starts at the latest successor".
- `test_rw2d_receipts_migration.py`: "Reader CA2's 221 adds earlier_opened_at" is "223 adds earlier_opened_at"
  (`migrations/223_workbench_earlier_opened.sql`; 221 is the learner-claim application point).
- `test_rw5c_migration.py`: "The head fixture is at 240" is "past 238", as the test's name says.
- `test_session_ownership.py`: "The phone host does not exist yet (M2), so the other device here is a second
  ``Repository`` acting as one" is "The other device here is a second ``Repository`` acting as the phone host".
- `test_scoreboard.py`: "Migration 130's writer only became reachable when Stage 2.1 landed a probe-candidate
  producer, so current vaults have no rows at all" is "Migration 130's writer is reachable only through a
  probe-candidate producer, so a vault can have no rows at all".
- `test_scheduler_probe_eig.py` and `test_sidecar_contract.py`: "until D7 removes that switch" and "goes with them
  in D7" are "while that switch exists" and "this goes when those switches do".

### What was kept, and why

- `# noqa` directives (57 blocks).
- Names the code uses: the router's `R1`, `R2a`, `R2b`, `R2c` and `DL1` (the CLI's help text says "daily-loop
  DL1"), the history rungs `H0`-`H3` (`history_card.RUNGS`, `H3_permuted`), the receipt rows' numbers (the report's
  row keys), `PF-c`, the data-capture label `A5`, "the landing code" in the router speed files (the tests'
  `_landing_code` and `landing=`), "main" and "the branch" in `test_rospeed2_connections.py` (`_MAIN_SWITCHES`,
  `mains()`, `branch=`), `Tier 1`, `RO0_ADDED_OBJECTS` and the other added-object sets.
- Ledger rows, checked against `docs/reviews/refactor-bug-ledger.md`: `D-9`, `D-39`, `G2-R33`, `H3-R24`, `H3-R25`,
  `H3-R28`, `FR3-11`, `UX-166` (a "UX journey audit part 4, UX-166 (returner-r4 #97)" is "UX-166").
- Record pointers under `docs/reviews/` with their sections (`arcC-review-fixes.md` §3, `router-ro0-codex-review.md`
  "Codex verify", `router-ro5.md` "Landing onto main", `router-r2bc.md` "Landing onto main",
  `router-followups-nov5.md` item 7, `refactor-k9.0.md` §2.1 and §3(c), `refactor-k9.0b.md`,
  `algorithm-mvp-0.63.md`, `algorithm-mvp-0.85.md`, `reader-rw6b-p2-digest-card.md`,
  `serve-eligibility-decision*.md`, `test-thread-leak-codex-review.md`,
  `curriculum-c0a-section-coverage-codex-review.md`) and the commits a golden, a copied base or a reproduction
  stands at (`88607cb3fe`, `b4c8fbad98`, `a12ba5ba9`, `7e7bdff1b`, `8a19c2698b`, `516db1d862`, `e9ceaf8d44`,
  `5919b5a08c`, `059cc15325`, `5f02be6eb2`, `02a3ee8563`).
- Version tags, the predecessor and successor, migration numbers, ADR-017 and ADR-019, the vault's owner (the owner
  marks held-out material, sets a switch, runs a harvest; `owner_device_id`), "Codex" as a provider or transport,
  "review" as an FSRS review or a grade held for review, and "no longer" for a state change inside a test.

### Where I was unsure

- `test_rospeed2_section_map.py:680`: "(Codex deactivated its LO; the operation's projected vault shares the
  references, not the status)" is "(not its LO deactivated: ...)", read as why the test drops the citation instead
  of deactivating the LO.
- `test_section_question_parts.py:384`: "The section job of before" is "The whole section's job" (the comparison
  runs `jobs_for` on an identical vault).
- `test_source_first_needs.py:224`: "F15: the need step used to inject the arm and the valuer itself" is "The need
  step does not inject the arm and the valuer itself, so each switch reaches it", read from the test's name
  (`test_a_phase_switch_turns_the_need_step_off`).
- `test_scoreboard.py:77`, `:554` and `test_sidecar_adjudication.py:226`: "A6" is read as the diagnosis disposition
  lifecycle ("the disposition lifecycle", "the lifecycle"), from the `misconception_disposition_events` it names.
- `test_ro4_trace_report.py:156`: "κ0's fallback to the tail's average marginal gain stands until RO5" is "κ0 can
  fall back to the tail's average marginal gain" (the report counts the posterior's days apart).
- `test_rw1a_composition.py`: "the T6 follow-up's policy" is "the source retrieval's policy" (wave X's reading of
  T6).
- `test_sketch_service.py:7`, `:130`: "RW5b's byte for byte" and "P1's prompt ... the same reuse key as before P2"
  are "the sketch-free panel's" and "the sketch-free prompt ... the reuse key a vault without sketches has".
- `test_section_coverage_review.py:2`: "(F8 is in test_section_coverage_rpcs.py)" is "(one more is in ...)".
- Left as they were, their meaning not shown in the file: `test_router_r1_composition.py:114` ("L3:"),
  `test_sidecar_contract.py:2644` ("# F2 label"), `test_route_rules_in_grader.py:14` ("(P1)"),
  `test_scoreboard.py:907` ("C1's revert criterion"), `test_sidecar_trace_and_clarification.py:11` ("rule 4"),
  `test_router_r2bc_landing.py:105` ("at B") and `test_sidecar_contract.py:52` ("the current P0 namespace").

### Data strings left for the follow-up

- `test_ro0_codex_verify.py:66`: the trigger's message "an RO0 column in the insert"; `:292`: the assertion message
  "a new writer must follow R1 and join the store-level tests above".
- `test_ro1_availability_reads.py:222`, `:226`: two reasons in `OCCURRENCE_TIME_READS`, "review round 3 (FR3-1):
  ..." and "router objective RO4 (§8.6): ... (RO0's clock, ...)".
- `test_ro2_ad_raw_document_reads.py:63`: the reason "RO4's reading LOs with adaptive_difficulty.enabled false".
- `test_ro2_history_resolve.py:401`: the printed label "RO2 serve cost: freeze ".
- `test_rw4d_rw3b_composition.py:159`: the assertion message "cues could surface a passage RW4d withholds: ".
- `test_router_offer_log.py:490` ("router R1") and `test_router_presentations.py:93` ("R1 logs every plan block
  decision"): the router's name; harmless.
- The test names, file names and parametrize ids that carry stage, finding and round ids (listed above): node ids,
  kept.

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every file changed since wave X's record, after the last group's commit):

    proof: 208/208 files comment/docstring-only vs 1d282203cc

The only files changed since `d52551905f` are those 208 `test_*.py` files, all from the order list; `ruff check` on
each commit's files: "All checks passed!" (`commit.sh`). Each added line was checked for the 120-character limit
and for a closing-quote line added or removed (`chk.sh`); a few banners keep their earlier width of 121 or 122. The
edits were exact replacements (`specs/s01.py` to `specs/s19.py`), read back after each batch, and long paragraphs
were rewrapped by `specs/para.py`, which finds the paragraph around a line (bounded by blank lines, bullets,
quotes and code) and refuses a code line. Slips caught before a commit: a replacement that left a lone "." line in
a `test_ro2_history_protection.py` docstring (joined back); a banner edit in `test_section_coverage_review.py` that
removed "protection" with "F1: " (restored); `test_rospeed2_connections.py`'s replacement that joined two docstring
lines into one of 200 characters (rewrapped); a wrong sentence in `test_router_failure_records.py` ("without the
record the crash left no record") reworded. No reflow joined a closing quote or a code line, and no code or data
string changed (the proof held each time).

Tests: the edited files themselves, at most 20 per run, `-n 2`, `-m "not arc_close"`, in a 4 GB scope
(`MemoryMax=4G`, `MemorySwapMax=1G`), one run at a time (`runseq.sh`), on committed code with no edit to a file in a
running selection; then the tests that read test files' text or imports together, and `test_architecture.py`,
`test_identity_pins.py` and `test_lesson_steps_ls2_census.py` alone.

- group 1 (41 files): "259 passed in 29.93s"; "207 passed in 65.60s"; "7 passed in 13.07s";
- group 2 (48): "203 passed in 120.12s"; "180 passed, 1 skipped in 131.83s"; "154 passed in 58.79s";
- group 3 (47): "219 passed, 6 skipped in 38.38s"; "872 passed in 63.37s"; "9136 passed in 21.15s" (the salience
  firewall's parametrized kinds);
- group 4 (37): "756 passed in 125.79s"; "192 passed, 5 skipped in 22.77s";
- group 5 (35): "275 passed in 69.63s"; "165 passed in 16.57s";
- the tests that read test files' text or imports (`test_test_layout.py`, `test_notes_never_read.py`,
  `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_affected_tests.py`,
  `test_cli_help_snapshot.py`, `test_protection_surface_sets.py`): "179 passed in 79.92s"; `test_architecture.py`
  alone: "18 passed in 28.44s"; `test_identity_pins.py` alone: "376 passed in 17.65s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 24.82s";
- in all, 13,207 passed, 12 skipped, nothing failed.

### Where wave Z stopped

All 245 files of `~/.cache/learnloop-csweep/z/order.list` are handled; the last is
`tests/test_source_retrieval_rereview_cost.py`. Commits: `ee1b7b1858`, `e602fd5323`, `73e625e1fd`, `c49adcfbbf`,
`ce7894a5ac`, then this record. No vault note was regenerated (the landing does that). The tooling (`commit.sh`
with `BASE=1d282203cc`, `show.py`, `tally.py`, `kept.py`, `strscan*.py`, `chk.sh`, the edit scripts and
`para.py` under `specs/`, `runseq.sh`, the run lists and logs, `unedited.list`, `kept.out`, `strscan.out`) is in
`~/.cache/learnloop-csweep/z/`.


## Wave AA

Scope: the last batch of `test_*.py` files, at base `1d282203cc` (origin/main; the branch is stacked on wave Z's
record, `a9153f10ef`, and none of these files changed in between), in the order of
`~/.cache/learnloop-csweep/aa/order.list`: from `tests/test_source_retrieval_rereview.py` to
`tests/test_yaml_fast_read.py` (230 files, every one read; 197 edited). The method, the proofs and the decisions are
waves O's, P's, T's, V's, W's, X's and Z's (tooling copied to `~/.cache/learnloop-csweep/aa/`, base `1d282203cc`): no
name changed (files, functions, fixtures, classes, markers and parametrize ids keep their stage ids:
`test_te3b_codex_review.py`, `test_teacher_te1b_landing_r2.py`, `test_teacher_te2_landing_r1.py`,
`test_teacher_te0_fix_round2.py`, `test_ux_phase1_round2_rereview.py`, `test_t6_followup_review.py`, the `test_f1_...`,
`test_r3_f4_...` and `test_f2_rereview_...` functions, `test_one_edge_discipline_and_u018_gate_off`), and no string
literal that is data changed.

### What was checked before editing

`show.py` flagged 30 of the 230 files for `__file__`, `getsource`, `__doc__`, `BaseModel` or `model_json_schema`.
Every hit reads `src/`, `migrations/`, `fixtures/`, `samples/`, `pyproject.toml`, a script under `scripts/`, the
desktop's sources under `apps/`, a golden beside the test (`goldens/structure.toml`, `goldens/synthesis_tail/`), a
record under `docs/reviews/` (`test_teacher_te5_grade_curves.py` reads `algorithm-mvp-0.72.md`), or a pydantic model
the test defines or builds; none reads a test file's docstring or comment. Two module docstrings are read as data:
`test_structure_ratchets.py` prints its own `__doc__` as usage (`raise SystemExit(__doc__)`), and was left whole (it
had no flagged block); `test_ux_walk_harness.py` reads the walk client's `__doc__`, not its own. Across `tests/` and
`scripts/` the readers of test files are the ones waves T to Z listed: `test_notes_never_read.py`,
`test_architecture.py` (the retired codex and services packages' dotted names, which no rewrite writes),
`test_public_tip_guards.py`, `test_test_layout.py` and `scripts/affected_tests.py` (imports),
`test_sqlite_file_copies.py` (copy calls in code lines) and `scripts/refactor_measures.py` (monkeypatch code lines,
one of them in `test_teacher_te2_review_fixes.py`, untouched; its stage-comment count reads comments, and can only
fall). The helper modules that name a wave AA file name it in prose or an import only.

### Files touched

At the base, by the tally's rule (`tally.py` with `BASE=1d282203cc`):

| Group (commit) | Files | Edited | Flagged blocks | Rewritten or deleted | Kept |
|---|---|---|---|---|---|
| `test_source_retrieval_rereview` to `test_synthesis_answer_reuse` (`81d3cf6e3d`) | 46 | 36 | 242 | 173 | 69 |
| `test_synthesis_criterion_dependencies` to `test_teacher_te1_successor` (`11a7bf97dc`) | 46 | 43 | 223 | 173 | 50 |
| `test_teacher_te1_weight` to `test_today_surfaces` (`3a1bb3736c`) | 46 | 43 | 154 | 110 | 44 |
| `test_tool_dispatch_policy` to `test_value_candidates` (`08cb4be060`) | 46 | 37 | 292 | 199 | 93 |
| `test_vault_epigraphs` to `test_yaml_fast_read` (`149f76d4a9`) | 46 | 38 | 258 | 158 | 100 |
| all | 230 | 197 | 1,169 | 813 | 356 |

Of the 356 kept blocks, 62 are `# noqa` directives. No block was deleted outright: every one held a reason beside
its id. The 33 files read and not edited are listed in `~/.cache/learnloop-csweep/aa/unedited.list`: 16 had no
flagged block, and the rest hold only directives, ADR-015 and ADR-019, measurements with their date, ledger rows
(`D-31`), version tags, the predecessor and successor, "Codex" as a provider, "review" as an FSRS review, a review
item or a grade held for review, the vault's owner, "today's" as the current day, and UX ledger rows (`UX-11`,
`UX-2`).

### Kinds of rewrite

- The review-regression files (`test_source_retrieval_rereview.py`, `test_source_service_spend_*`,
  `test_source_space_resolver.py`, `test_state_sync_scheduling_race.py`, `test_stuck_prompt*.py`,
  `test_te3b_codex_review.py`, the `test_teacher_te0_*`, `te1_*`, `te1b_*`, `te2_*`, `te2log_*` review, landing and
  fix-round files, `test_t6_followup_*.py`, `test_tier1_decider.py`, `test_tool_*.py`, `test_tutor_delivery_fixes.py`,
  the `test_ux_phase1_*` and `test_ux_phase4_*` files, `test_voi_*.py`, `test_whole_comparison_*.py`,
  `test_why_*.py`, `test_workbench_*.py`, `test_writer_fence*.py`) lose the finding ids (`F1`-`F20`, `R2-1`, `R2-2`,
  `I4`-`I6`, `U1`-`U10`, `R4`, `M-b`, `m13`, `B1`-`B5`), the severities ("[High]", "[Medium]", "two Mediums"), the
  landing rulings (`R1`-`R4`, "Ruling R1 (a)"), the re-review, final-verify, third-pass and fix-round labels, the
  Codex job ids, the orchestrator's rulings, "the reviewer's probe" and the reviewer names. Each docstring keeps the
  defect it guards against, as "The reproduction:" or "The defect:", or as a conditional ("would admit", "would
  erase") where the text was a past-tense account. Bare-id banners (`# --- F1 ---`, `# -- F7 (re-review) ---`,
  `# == Round 3 (...) ==`) gain the name of what their section tests ("spans linked to the bound item", "a blind
  probe grade keeps the blind calibration identity", "one invariant"); a record pointer in a banner stays, with its
  section. A banner keeps its width (the `ux_phase4_feedback` record banners are within a few characters of it).
- Stage ids name the feature: Slice 2 T6 and the T6 follow-up (source retrieval), S0-S5 and S2a (the source
  service's tools and retrieval interventions), RW2a-RW2c, RW4d and RW4e (the Reader workbench, its help, syntopic
  reading, instructional roles), CA6b, P0-P4 steps (the staged policy, task blueprints, surface minting), ING M4-M8,
  KM2-KM4, LP-min, J1, C0b and C4 (the curriculum's goal resolver, the deliverable curriculum), TE0 (confidence
  events), TE1 (the teacher's lessons), TE1b (lesson suggestions), TE2 where it is not the code's (lesson probes),
  TE2-log (the episode log), TE3a (AD's lesson opportunity), TE3b (lesson offers), TE5 (the lesson review rows),
  TE6 (generated delayed checks), TE8a (open lessons), FG1 (the follow-up workflow), RO4 (the objective's
  placeholder), RO5 (the stop coin, the randomized check arm), RO6 (the learned tail), R6/R9/R10 (the monotone
  combiner, the AD link, the latent posterior), LS1b and LS4 (the lesson steps), H2a/H2b/H3 (adaptive hints), mobile
  PR-2/PR-3 and Phone V2/V3, refactor B3-B9, C7a, K10.11, D2a, the UX phases 1-4, "storage S0", hardening round 2's
  H3, Tier 1's "Decider landing" and "Plan-first transport T1".
- Spec, plan and design sections went (`spec_reader_workbench_v1` §5.x with its `G`, `G-H` and `W` gate ids,
  `spec_teacher_v1`/`v2` §§ and "§24 row" references, `spec_source_ingestion_v2` §§ and "§14 row 2",
  `spec_mobile_tailnet_v1`, `spec_tutor_promotion.md` §3 W2/W3/G2/G3, `spec_p4`, `spec_diagnostic_augmentation_v1.md`
  §2 A6, `implementation_plan_v1.md` 1.4, `ux_learnloop_v1.md` §§ and its questions `Q1`-`Q17`, "Slice A §5 rule 6",
  "refactor strategy v3 §2.6 D1", "strategy §3.6", "design §F", "Audit M2/F4", "Option B", the WB3 workstream and
  `DA`/`WC`/`FI` item ids), as did dated owner decisions ("owner decision 2026-10-13", "the owner's Q5 of Dec 6",
  "owner capture 2026-11-07"), now stated as the rule itself.
- Examples:
  - `test_source_service_spend_accounting.py`: "Codex's verification of ee3115d5 left two findings in the shared
    daily cap ...: * F2 (reopened): a receipt that names its reservation was left out of the total ... * F14: after
    the upgrade, a request ... was counted twice" is "Two ways the shared daily cap ... could miscount: * A receipt
    that names its reservation left out of the total ... * After the upgrade, a request ... counted twice"; the
    banner "Codex review of this stage, F1, and its verify (20261013-125339-TBEVSp): a legacy row covers no receipt"
    is "a legacy row covers no receipt".
  - `test_teacher_te2_landing_r1.py`: "Teacher TE2 landing ruling R1: a regrade publishes ... Codex's final verify
    (job ...) reopened F7 on regrades: ... Its two reproductions are the first two tests here" is "A lesson probe's
    regrade publishes the replacement grade's own calibration identity. ... The first two tests reproduce that"; "R1's
    check on an ordinary, non-probe regrade ... (passes on the pre-fix source)" is "An ordinary, non-probe regrade: no
    such defect", and its pointer to `docs/reviews/teacher-te2.md` ("Landing onto main") stays.
  - `test_te3a_lesson_opportunity.py`: "#: The router follow-up batch's switches ... (landing at TE3a's merge): R9's AD
    link with R10's latent posterior, R6's monotone combiner prior" is "#: The router follow-up batch's switches as
    the objective's inputs see them: the AD link with the latent posterior, the monotone combiner prior"; "(Before the
    fix the curve stood in for the placeholder centred on `γ`'s *prior*, and the lesson won.)" is "(A curve standing
    in for the placeholder centred on `γ`'s *prior* would make the lesson win.)".
  - `test_ux_phase1_landing.py`: "UX Phase 1 landing on main: the composition checks main's tracks ask of it. *
    Exams (main's facet-locks landing: ...) ... * Spend (the owner's 2026-10-13 caps direction) ... * RW1a's
    passage-scoped quick check: the landing refused it for a book kept on this computer (UX review F1). That per-book
    choice is retired (owner, 2026-10-13; reading-hardening part 3)" is "The Add flow composed with the exam, spend
    and quick-check rules. ... * The passage-scoped quick check: the per-book "keep on this computer" choice is
    retired, so the two tests below pin that a book still carrying it gets its check like any other".
  - `test_writer_fence_recovery.py`: "the recovery's reload used to sync the new object (a second fenced write), the
    refusal escaped the handler and `serve` closed. Now the reload compares ..." is "a recovery reload that synced the
    new object would make a second fenced write, the refusal would escape the handler and `serve` would close. So the
    reload compares ..."; the ledger rows `R4-F1` to `R4-F5` stay.
  - `test_surfaced_belief_corrections.py`: "A6: the system must be able to say it was wrong.
    ``spec_diagnostic_augmentation_v1.md`` §2 A6 / ``implementation_plan_v1.md`` 1.4." is "The system must be able to
    say it was wrong."; "A6 quotes what the learner read" is "the retraction quotes what the learner read".
- Comments naming the owner's vaults, checkout or settings say "working vaults", "a working vault" or "developer
  settings": `test_tracked_fixture_databases.py` and `test_yaml_fast_read.py` ("the owner's vaults left the tip in
  S0"), `test_writer_fence_recovery.py` ("the owner's live vaults ... they were at mvp-0.61 on 2026-11-25", "the walk
  the owner's vaults take"), `test_table_review.py` ("refuses the owner's live directories"), `test_spend_controls.py`
  ("owner settings"). `test_why_real_cases.py` keeps `arxiv_v2`: it is the fixture name `owner_vault("arxiv_v2")`
  reads.

### Stale claims fixed

- The successor tests' "Teacher TE3b's router successor (mvp-0.53) landed after it and keeps it", "Phone V3's
  successor (mvp-0.54) follows it", "Teacher TE3a's AD successor (mvp-0.52) landed after it" and "Follow-ups Nov 2's
  mvp-0.42 and teacher TE1b's mvp-0.43 (the latest) follow it" (`test_te3a_successor.py`, `test_te3b_successor.py`,
  `test_teacher_te2_successor.py`, `test_teacher_te1_successor.py`) now count the later tags, read from the assertion
  beside each (`SUCCESSOR_CHAIN[-36]` is "Thirty-five later tags follow it in the chain, up to the latest"; the
  `[-48:]` slice is "Forty-six later tags"). `test_teacher_te2_successor.py`'s "Built as mvp-0.50 on mvp-0.49 and
  renumbered at landing" went.
- `test_teacher_te1_migration.py` and `test_teacher_te1b_migration.py`: "The head fixture is at 234" and "is at 236"
  are "past 234" and "past 236" (the tests check that the fixture holds the objects, not its number).
- `test_teacher_te1_review_fixes.py` and `test_teacher_te5_grade_curves.py`: "the table stays until arc J drops it"
  is "the table is still in the schema" (no migration drops `item_parameter_state`).
- `test_state_sync.py` and `test_teach_back.py`: "Goes with that switch in D7" is "This goes when that switch does".
- `test_subject_registry.py`, `test_source_set_synthesis.py` and `test_ux_phase1_usability_round1.py`: the facet
  locks "were removed (owner, 2026-10-12)" is "there are no facet locks".
- `test_ux_phase1_round2_rereview.py`: "The worker's retries used to run out after three; reading-hardening (part 1)
  replaced them with the reading sweep's backoff" is "The reading sweep's backoff never gives a request up, unlike a
  fixed count of worker retries".

### What was kept, and why

- `# noqa` directives (62 blocks).
- Names the code uses: `TE2` where it is the code's (`teacher/te2.py`, the TE2 paragraph, `teacher.te2`,
  `LESSON_TE2_RPCS`), `Tier 1` (`tier1_decider`), `WB3` (`WB3_ALGORITHM_VERSION`), `T8` (the success head's
  pre-registered names), router `R0`, `R1`, `R2a` and `R2b` (the CLI help and log messages say "router R1"), `DL1`,
  EVSI calibration "Part B" and "Part C" (`voi_forecasts`, `voi_stopping`), `PF-b` and `PF-c`, `U-018` (the depth
  gate's rationale and `test_one_edge_discipline_and_u018_gate_off`), "the landing code" in `test_te3b_value.py`
  (`_landing_code`), "landed" as a lesson node's status, and the success head's `v2`-`v4` pre-registration hashes
  with their history.
- Ledger rows, checked against `docs/reviews/refactor-bug-ledger.md`: `D-2`, `D-3`, `D-5`, `D-6`, `D-9`, `D-13`,
  `D-31`, `FR3-5`, `FR3-10`, `FR3-16`, `FR3-18`, `FR3-23`, `R4-S6`, `K6-3`, `K6-4`, `K6-7`, `K6-9`, `L42-R2`,
  `L42-R12`, `L42-R13`, `L42-R24`, `TE5-R1` to `TE5-R18`, `TE6-D4b`, `TE6-R11b`, `R4-F1` to `R4-F5`, `WF-R1` to
  `WF-R12`, `UX-2`, `UX-11`, `UX-57`, `UX-97`, `UX-129`, `UX-132` (a "UX journey audit part 4, UX-132 (exam-r4 #174,
  ...)" is "UX-132").
- Record pointers under `docs/reviews/` with their sections (`sources-spend-accounting.md` as a path,
  `router-te3b-codex-review.md`, `teacher-te0-codex-review.md`, `teacher-te1b-router-suggestions*.md`,
  `teacher-te1-first-lesson-codex-review.md` "Re-review", `teacher-te2.md` "Landing onto main",
  `teacher-te2-codex-review.md`, `teacher-exam-question-guard.md`, `tutor-delivery-fixes.md`,
  `ux-phase1-codex-review.md`, `ux-phase1-finish.md`, `ux-phase1-round2-codex-review.md` "Re-review",
  `ux-phase1.md` "Usability round 1"/"Usability round 2 fixes"/"Landing onto main", `ux-phase3.md`,
  `ux-phase4-feedback-codex-review.md` §7 to §14, `evsi-multisim.md` §6.1 and §6.2, `voi-v2.md`,
  `voi-v2-codex-review.md`, `reader-workbench-RW4d.md`, `reader-rd10.md`, `refactor-writer-fence.md` "Round 4" and
  "Review fix round") and the commits a reference or pin stands at (`e9d4de1aa`, `4cf54a295`, `67ece2c7`,
  `1b094b73`, `a17cba6132`, `88607cb3fe`).
- Version tags, the predecessor and successor, migration numbers, ADR-015, ADR-017 and ADR-019, the vault's owner
  (the owner's adjudication, merge, marks and point adjudication; the owner lane), the dates a fixture or a real case
  stands at (`test_wb3_adherence_and_practice.py`'s Nov 11-25 streak days, `test_why_*`'s Nov 7-8 cases, a
  measurement "Measured 2026-09-23"), "Codex" as a provider or route, "review" as an FSRS review, a review item or a
  grade held for review, and "no longer" for a state change inside a test.

### Where I was unsure

- `test_source_roles.py:244`: "The P3 review read hides them too (RW4d's hidden_source_objects)" is "The proposal
  review read hides them too (`hidden_source_objects`)".
- `test_te3b_clock.py:40`: "(RO5's realized cost)" is "(a realized cost)".
- `test_teacher_te8a_serve_screen.py:1`: "``teacher.delayed_generated``'s TE8a paragraph" is "the open-lessons rules
  of ``teacher.delayed_generated``".
- `test_teacher_te8a_boundaries.py:252`: "its check is priced as before" is "its check is priced from the record".
- `test_ux_phase4_feedback.py:1265`: "the canonical-state path F5 uses" is "the canonical-state path the
  graded-contract tests use"; its round banners (§7 to §14) are named from what each section's tests check.
- `test_teacher_te1_review_fixes.py:374`: "exactly §12.1's mass" is "exactly the check's mass".
- `test_teacher_te2log_episodes.py:4` and `test_teacher_te2log_report.py:6`: "item 5's fields" is "its fields" and
  "the episode fields".
- `test_t6_followup_composition.py`: "owner batch 2's B1" is read as the recurrence bench, from the file's own "B1's
  local runner (``learnloop recurrence bench``)".
- `test_workbench_route_example.py:10`: "without the sources spec's S3" is "without the source service's search"
  (the test switches `[source_service] enabled` off).
- `test_success_head.py:209`: "the six-item cutoff that review F2 removed" is "the six-item cutoff the final v3
  dropped".
- Banners named from the tests they head, not from the removed id: `test_te3b_codex_review.py` (F1-F3),
  `test_teacher_te2_review_fixes.py` (F1-F7), `test_tier1_decider.py` ("review fixes"),
  `test_ux_phase1_review_fixes.py:612` ("Codex re-review (be3ad518..3784487c): F1, F2, F3 reopened; F13 new"),
  `test_voi_v2.py:913`.
- Left as they were, their meaning not shown in the file: `test_teacher_exam_question_guard.py:581` ("data capture
  A6") and `test_voi_v2.py:496` ("value off: today's gate").

### Data strings left for the follow-up

- `test_teacher_te2log_report.py:58`: the report text asserted, "against RO5's randomized checks (randomized): none
  scored yet".
- `test_tracked_fixture_databases.py:30`: the assertion message "expected tracked fixture databases under fixtures/
  (S3 turns them into text dumps)".
- `test_te3a_successor.py:41` and `test_teacher_te2_successor.py:48`: the parameter registry's rationale is asserted
  to contain "TE3a" and "TE2" (the source's text; `TE2` is also the code's).
- `test_teacher_te5_compaction.py:322`: the message "the last prompt's estimate is on its receipt (L42-R24)" (a
  ledger row; harmless).
- `test_voi_v2.py:857`: the reason "docs/reviews/evsi-multisim.md §6.1 rank 3 (...)" (a record pointer; harmless).
- The test names, file names and parametrize ids that carry stage, finding and round ids (listed above): node ids,
  kept.

### Proof and tests

Proof (`python3 proof.py 1d282203cc` over every file changed since wave Z's record, after the last group's commit):

    proof: 197/197 files comment/docstring-only vs 1d282203cc

The only files changed since `a9153f10ef` are those 197 `test_*.py` files, all from the order list; `ruff check` on
each commit's files: "All checks passed!" (`commit.sh`). Each added line was checked for the 120-character limit and
for a closing-quote line added or removed (`chk.sh`). The edits were exact replacements (`specs/s01.py` to
`specs/s14.py`), read back after each batch, and long paragraphs were rewrapped by `specs/para.py`. Slips caught
before a commit: replacements whose old text ended mid-line and so joined the rest of that line onto the new text
(`test_source_service_spend_accounting.py`, `test_why_cases.py`; rewrapped), a replacement spanning two comments with
an `assert` between them (`test_workbench_help_kill_switch.py`; the replacement refused, as all-or-nothing, and was
split), an unverified phrase added to `test_ux_phase3_today.py` ("for the shell"; removed), and a docstring in
`test_ux_phase1_usability_round2.py` that said an Ingest-added book gets "more than its file name" where the test
checks "the title it carries" (corrected after the group's commit, `72bd9eb49c`). No reflow joined a closing quote
or a code line, and no code or data string changed (the proof held each time).

Tests: the edited files themselves, at most 20 per run, `-n 2`, `-m "not arc_close"`, in a 4 GB scope
(`MemoryMax=4G`, `MemorySwapMax=1G`), one run at a time (`runseq.sh`), on committed code with no edit to a file in a
running selection; then the tests that read test files' text or imports together, and `test_architecture.py`,
`test_identity_pins.py` and `test_lesson_steps_ls2_census.py` alone.

- group 1 (36 files): "323 passed in 27.63s"; "317 passed in 47.30s";
- group 2 (43): "121 passed in 14.93s"; "110 passed in 23.65s"; "191 passed in 25.32s";
- group 3 (43): "150 passed in 23.29s"; "84 passed in 21.14s"; "190 passed, 3 skipped in 24.72s";
- group 4 (37): "138 passed in 14.02s"; "147 passed in 60.54s"; "302 passed, 2 skipped in 46.27s";
- group 5 (38): "265 passed in 35.40s"; "140 passed, 6 skipped in 27.55s"; "207 passed in 68.83s";
- the follow-up fix: `test_ux_phase1_usability_round2.py`, "17 passed in 11.36s";
- the tests that read test files' text or imports (`test_test_layout.py`, `test_notes_never_read.py`,
  `test_sqlite_file_copies.py`, `test_structure_ratchets.py`, `test_public_tip_guards.py`, `test_affected_tests.py`,
  `test_cli_help_snapshot.py`, `test_protection_surface_sets.py`): "179 passed in 80.50s"; `test_architecture.py`
  alone: "18 passed in 27.57s"; `test_identity_pins.py` alone: "376 passed in 17.56s";
  `test_lesson_steps_ls2_census.py` alone: "9 passed in 24.33s";
- in all, 3,284 passed, 11 skipped (optional extras), nothing failed.

### Where wave AA stopped

All 230 files of `~/.cache/learnloop-csweep/aa/order.list` are handled; the last is `tests/test_yaml_fast_read.py`.
Commits: `81d3cf6e3d`, `11a7bf97dc`, `3a1bb3736c`,
`08cb4be060`, `149f76d4a9`, `72bd9eb49c`, then this record. No vault note was regenerated (the landing does that).
The tooling (`commit.sh` with `BASE=1d282203cc`, `show.py`, `tally.py`, `kept.py`, `strscan*.py`, `chk.sh`, the edit
scripts and `para.py` under `specs/`, `runseq.sh`, the run lists and logs, `unedited.list`, `kept.out`,
`strscan.out`) is in `~/.cache/learnloop-csweep/aa/`.
