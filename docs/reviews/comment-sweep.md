# Comment sweep

Comments and docstrings in LearnLoop were meant to explain the code. Many instead recorded how it came to be written: the
spec section, the stage or step, the review round, the finding id, the reviewer, or the conversation that prompted a
change ("RW5d P2b (spec §8.5, Codex review F11): ..."). A reader of the code alone cannot use any of that, and it goes
stale as soon as the code moves. This sweep rewrites such comments to say why in terms of the code, or deletes them when
the code or its docstring already says it. Provenance stays where it belongs: in commit messages and in the review
records under `docs/reviews/`, this file included.

The sweep runs in waves (A, B, C and D so far). Each wave is comment-only and is proved so, package by package, one commit per package and a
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
