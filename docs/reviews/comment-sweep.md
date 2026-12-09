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
| figures | 36 (34 edited; `source_check_harness.py` and `display_format.py` left whole) | 550 | 471 | 1 | 78 | 0 |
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
