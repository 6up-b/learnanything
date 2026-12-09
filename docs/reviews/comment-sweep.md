# Comment sweep

Comments and docstrings in LearnLoop were meant to explain the code. Many instead recorded how it came to be written: the
spec section, the stage or step, the review round, the finding id, the reviewer, or the conversation that prompted a
change ("RW5d P2b (spec §8.5, Codex review F11): ..."). A reader of the code alone cannot use any of that, and it goes
stale as soon as the code moves. This sweep rewrites such comments to say why in terms of the code, or deletes them when
the code or its docstring already says it. Provenance stays where it belongs: in commit messages and in the review
records under `docs/reviews/`, this file included.

The sweep runs in waves. Each wave is comment-only and is proved so, package by package, one commit per package and a
separate commit for the regenerated vault notes (line numbers move).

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
