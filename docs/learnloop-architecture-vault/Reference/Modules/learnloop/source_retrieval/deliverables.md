---
title: "learnloop.source_retrieval.deliverables"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/source_retrieval/deliverables.py"
source_paths:
  - "src/learnloop/source_retrieval/deliverables.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.source_retrieval"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.source_retrieval.deliverables module"
  - "src/learnloop/source_retrieval/deliverables.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-source-retrieval"
---

# `learnloop.source_retrieval.deliverables`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.source_retrieval.deliverables` exists within [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] to own the behavior summarized by its module contract: The deliverable curriculum: the deliverable and its scope, in the learner's own words.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py) |
| Source lines | 1711 |
| Owning package | [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class DeliverableError(ValueError)` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 143) — A request the deliverable cannot answer (``code`` names it for the sidecar).
  - `__init__(self, code: str, message: str) -> None` (line 146; internal)
- `enabled(vault: Any) -> bool` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 151)
- `models_off() -> bool` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 155)
- `class RouteUnavailable(Exception)` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 168) — A route cannot run (``reason``: models_off | unrouted | unpriced | capped | unavailable | failed); ``message`` is the learner's line.
  - `__init__(self, reason: str, message: str) -> None` (line 172; internal)
- `daily_envelope(vault: Any, repository: Repository, *, clock: Clock | None=None) -> SharedDailyEnvelope` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 183) — The curriculum's one daily cap (``curriculum.max_daily_cost_usd``) over its routes (the coverage judge, the scope resolver, the path judge and the note link judge).
- `capped_message(vault: Any) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 193)
- `class ChatRoute` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 214) — One curriculum route's pinned plan for one call (the reading paths' ``JudgeRoute`` shape).
  - `__init__(self, vault: Any, repository: Repository, task: str, *, client: Any | None, envelope: Any | None, label: str, plan_only: bool=False, subscription_only: bool=False) -> None` (line 226; internal)
  - `_subscription_only_refusal(self) -> RouteUnavailable` (line 241; internal)
  - `plan_only_problem(self) -> RouteUnavailable | None` (line 245; public) — With ``plan_only``, why the planned route may not be asked (None: it may).
  - `subscription(self) -> bool` (line 255; public)
  - `problem(self) -> RouteUnavailable | None` (line 258; public)
  - `ask(self, prompt: str, result_model: type[WireModel], *, owner_id: str, prompt_version: str, guard: SC.CoverageGuard | None=None, validate: Callable[[Any], Any] | None=None, contract=None) -> Any` (line 276; public) — One call.
  - `model(self) -> str` (line 333; public)
- `admission_problem(vault: Any, repository: Repository, task: str, *, client: Any | None=None, clock: Clock | None=None) -> RouteUnavailable | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 339) — Whether a call on ``task`` would be refused now, before any call.
- `recover_publications(vault_root: Path | str, repository: Repository) -> bool` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 424) — Finish or drop every unfinished publication (see the journal above).
- `goal_of(vault: Any, goal_id: str) -> Any` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 522)
- `kind_of(goal: Any) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 531) — How the deliverable is shown (shown, never stored): an exam, a quest or a project.
- `create_deliverable(vault: Any, repository: Repository, sentence: str, *, due_at: str | None=None, exam: bool=False, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 540) — A new learner goal from the learner's sentence, and the sentence as its first scope input.
- `scope_for(vault: Any, repository: Repository, learning_object_ids: Sequence[str]) -> dict[str, list[str]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 580) — The goal's ``facet_scope`` for the resolved LOs.
- `write_facet_scope(vault: Any, repository: Repository, goal_id: str, learning_object_ids: Sequence[str], *, clock: Clock | None=None) -> dict[str, list[str]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 605) — The goal's ``facet_scope`` from the resolved LOs, under the vault mutation lock (no receipt; :func:`resolve` and :func:`decide_unmatched` publish with theirs).
- `scope_library(vault: Any, repository: Repository) -> SC.Library` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 653) — The library a scope input reads: the coverage's teaching library plus the readings of ``syllabus`` sources (``SCOPE_READABLE_ROLES``), with exam and held-out material, readings held back and every other non-teaching role left out exactly as the coverage leaves them.
- `syllabus_extractions(vault: Any, repository: Repository) -> frozenset[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 665) — The readings a ``syllabus`` member holds whole (whole-document scope inputs).
- `syllabus_documents(vault: Any, repository: Repository) -> list[dict[str, str]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 671) — The syllabi the learner may attach whole as a scope input: every reading a ``syllabus`` member holds whole that the scope library reads now (exam material, a reading held back or an unreadable predicate: none).
- `whole_document_spans(vault: Any, repository: Repository, extraction_id: str) -> list[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 692) — Every readable span of a syllabus, in reading order (a whole short document).
- `passage_texts(vault: Any, repository: Repository, extraction_id: str, span_ids: Sequence[str]) -> list[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 713) — A passage's text, read through the exam predicate now.
- `add_input(vault: Any, repository: Repository, goal_id: str, kind: str, *, text: str | None=None, extraction_id: str | None=None, span_ids: Sequence[str]=(), context: Mapping[str, Any] | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 742) — One scope input (append-only).
- `depth_of(repository: Repository, goal_id: str) -> str | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 770) — The deliverable's depth: its newest ``depth`` input (None: ask once).
- `class NeededTopic(WireModel)` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 784)
- `class UnmatchedPhrase(WireModel)` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 790)
- `class ScopeResolutionV1(WireModel)` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 796)
- `topic_records(vault: Any, *, statement_chars: int=STATEMENT_CHARS, withheld: Callable[[str], bool] | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 834) — The vault's active LOs as compact records: never their items.
- `catalog_screen(vault: Any, repository: Repository) -> Callable[[str], bool]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 865) — The topic catalog's screen: a record whose words reproduce a question kept for an exam or held out (``reserved_text.quotes_reserved``, the one predicate the lesson's guards and display read) never reaches the resolver, whichever topic the request is about.
- `class ScopePrompt` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 880)
- `exam_units_in_scope(vault: Any) -> bool` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 910) — The past papers' kill switch (``curriculum.exam_units_in_scope``): off, the resolver's prompt has no past papers.
- `deliverable_subjects(vault: Any, repository: Repository, goal_id: str, inputs: Sequence[Mapping[str, Any]]) -> frozenset[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 956) — The subjects a deliverable is about, from its own explicit context (the past-papers mapping is "of this subject"), first that names one: 1.
- `past_paper_groups(vault: Any, repository: Repository, among: Iterable[str] | None=None) -> list[tuple[str, list[str]]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 998) — With the deliverable's subject ambiguous, each active subject's past-papers ids (:func:`past_paper_learning_objects` for that subject alone, so a unit counts only for its own subject), empty groups left out, in subject-id order.
- `past_paper_learning_objects(vault: Any, repository: Repository, subjects: Iterable[str]) -> list[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1034) — The active LOs of ``subjects`` that practice-available exam and problem-set units of those subjects map to, by id.
- `build_scope_prompt(vault: Any, repository: Repository, goal: Any, inputs: Sequence[Mapping[str, Any]]) -> ScopePrompt` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1090)
- `validate_resolution(vault: Any, output: ScopeResolutionV1, *, sent: Collection[str] | None=None) -> tuple[list[dict[str, str]], list[dict[str, Any]]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1143) — ``(needs, unmatched)``: every id an active LO the catalog sent (``sent``), each once (first phrase kept); every unmatched phrase with a title and a statement, each once.
- `class ScopeResult` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1178)
- `latest_resolution(repository: Repository, goal_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1191)
- `needed_learning_objects(vault: Any, repository: Repository, goal_id: str) -> list[dict[str, str]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1198) — The deliverable's needed LOs with their phrases (the newest resolution), active ones only.
- `passage_guard(vault: Any, repository: Repository, inputs: Sequence[Mapping[str, Any]], *, live_vault: Callable[[], Any] | None=None, prompt: ScopePrompt | None=None) -> SC.CoverageGuard | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1209) — The coverage's :class:`SC.CoverageGuard` over the sections the passage inputs read: protection is read again, from the vault as it is now (``live_vault``, the sidecar's generation-bound provider; else its files), before every physical request and before the receipt.
- `resolve(vault: Any, repository: Repository, goal_id: str, *, client: Any | None=None, clock: Clock | None=None, live_vault: Callable[[], Any] | None=None) -> ScopeResult` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1267) — One resolver call over the inputs in order (none when this state was resolved), the resolution row and its ledger verdict, then the goal's facet scope.
- `decide_unmatched(vault: Any, repository: Repository, goal_id: str, phrase: str, decision: str, *, subject_id: str | None=None, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1348) — The learner's *add it* / *no* on an unmatched phrase.
- `also_about(vault: Any, repository: Repository, extraction_id: str, section_id: str, text: str, *, client: Any | None=None, clock: Clock | None=None, live_vault: Callable[[], Any] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1449) — Resolve the learner's words to one LO and write the coverage's ``is_about`` correction.
- `scope_view(vault: Any, repository: Repository, goal_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1514) — What the learner sees of the scope: one line per topic with the phrase it answers, the phrases not in the library yet with their state, and the receipt on demand.
- `deliverable_goals(vault: Any, repository: Repository) -> list[Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1558) — Active learner goals with a resolution (the deliverables), highest ``(priority, id)`` first.
- `learning_objects_of(entries: Iterable[Mapping[str, Any]]) -> list[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1570)
- `typed_goal_key(text: str) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1583)
- `resolve_typed_goal(vault: Any, repository: Repository, text: str, *, client: Any | None=None, clock: Clock | None=None) -> ScopeResult` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1587) — The scope resolver on a lesson's typed goal alone: one call returns the needed LOs, each with the phrase it answers, and the phrases it could not match with a proposed title and statement; ids are validated.
- `create_lesson_topic(vault: Any, repository: Repository, *, lesson_id: str, phrase: str, title: str, statement: str, subject_id: str, anchors: Sequence[Mapping[str, Any]]=(), clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1639) — A typed lesson goal's phrase the learner said *yes* to: ``create_goal_lo`` with ``mechanism = teacher_goal_v1`` (``origin = codex_proposal``, the anchors in ``source_refs``, none: unsourced), the lesson's id as its goal id; undoable; the daily cap shared with text-gap creations,…
- `typed_goal_subject(vault: Any, needs: Sequence[Mapping[str, Any]]) -> str | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1657) — The subject a typed goal's new topic joins (:func:`_subject_for`'s rule).

### Module constants

- `SCOPE_ROUTE` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 93)
- `PATH_ROUTE` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 94)
- `OWNER_KINDS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 97)
- `SCOPE_PROMPT_VERSION` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 98)
- `SCOPE_PAST_PAPERS_PROMPT_VERSION` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 101)
- `SCOPE_PAST_PAPERS_GROUPED_PROMPT_VERSION` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 106)
- `SCOPE_READABLE_ROLES` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 108)
- `PAST_PAPER_ROLES` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 112)
- `DECISION_VERSION` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 113)
- `SCOPE_LEDGER_TASK` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 114)
- `MODELS_ENV` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 117)
- `INPUT_KINDS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 119)
- `SCOPE_KINDS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 121)
- `DEPTHS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 122)
- `EXAM_REFUSAL` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 123)
- `INPUT_CHARS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 129)
- `PHRASE_CHARS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 131)
- `STATEMENT_CHARS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 133)
- `PROPOSAL_CHARS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 135)
- `_CHARS_PER_TOKEN` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 137)
- `_OVERHEAD_CHARS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 138)
- `_CAPS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 140)
- `ADMISSION_REASONS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 179)
- `PLAN_ONLY_REASON` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 200)
- `SUBSCRIPTION_ONLY_REASON` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 211)
- `_INSTRUCTIONS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 802)
- `_PAST_PAPERS` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 812)
- `_PAST_PAPERS_GROUPED` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 818)
- `_ALSO_ABOUT` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 826)
- `PROTECTION_UNAVAILABLE` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 861)
- `SUPERSEDED_MESSAGE` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1187)
- `TYPED_GOAL_PREFIX` ([src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1580)

### Explicit exports

`__all__` declares:

- `ADMISSION_REASONS`
- `ChatRoute`
- `DEPTHS`
- `DeliverableError`
- `EXAM_REFUSAL`
- `INPUT_KINDS`
- `MODELS_ENV`
- `OWNER_KINDS`
- `PAST_PAPER_ROLES`
- `PATH_ROUTE`
- `RouteUnavailable`
- `SCOPE_PAST_PAPERS_GROUPED_PROMPT_VERSION`
- `SCOPE_PAST_PAPERS_PROMPT_VERSION`
- `SCOPE_READABLE_ROLES`
- `SCOPE_ROUTE`
- `ScopeResolutionV1`
- `ScopeResult`
- `add_input`
- `admission_problem`
- `also_about`
- `build_scope_prompt`
- `catalog_screen`
- `create_deliverable`
- `decide_unmatched`
- `deliverable_goals`
- `deliverable_subjects`
- `depth_of`
- `exam_units_in_scope`
- `goal_of`
- `kind_of`
- `latest_resolution`
- `needed_learning_objects`
- `passage_guard`
- `passage_texts`
- `past_paper_groups`
- `past_paper_learning_objects`
- `recover_publications`
- `resolve`
- `scope_for`
- `scope_library`
- `scope_view`
- `syllabus_documents`
- `syllabus_extractions`
- `topic_records`
- `validate_resolution`
- `whole_document_spans`
- `write_facet_scope`

## Internal implementation anchors

- `_one_line(text: Any, limit: int=PHRASE_CHARS) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 159)
- `_is_plan_type(profile_type: Any) -> bool` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 203)
- `_write_goals(path: Path, data: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 353) — Publish ``goals.yaml`` whole (a temporary file, then an atomic replace).
- `_journal_dir(root: Path | str) -> Path` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 380)
- `_journal_write(root: Path | str, entry: Mapping[str, Any]) -> Path` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 384)
- `_goal_entry_update(vault_root: Path | str, goal_id: str, *, scope: Mapping[str, Any] | None=None, append: Mapping[str, Any] | None=None, now: str) -> None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 397) — goals.yaml: one goal's facet scope replaced, or a new goal appended (validated).
- `_goal_revision(vault_root: Path | str, goal_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 465) — The goal's facet scope and ``updated_at`` as goals.yaml has them now (None: no such goal).
- `_scope_key(scope: Any) -> dict[str, list[str]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 479) — A facet scope compared by content (key order and list order are not edits).
- `_finish_scope(vault_root: Path | str, entry: Mapping[str, Any], receipt: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 488) — Finish one stopped scope publication without overwriting a later learner edit.
- `_normalize_due(due_at: str) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 511)
- `_publish(vault: Any, repository: Repository, goal_id: str, row: dict[str, Any], ledger: Mapping[str, Any], *, now: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 619) — One resolution receipt and the goal's scope, journalled.
- `_input_row(goal_id: str, kind: str, text: str | None, *, now: str, extraction_id: str | None=None, span_ids: Sequence[str]=(), context: Mapping[str, Any] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 646)
- `_bounded_topics(vault: Any, budget_chars: int, withheld: Callable[[str], bool]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 897) — Every active LO's record within the prompt bound: statements are clipped, then dropped, before an LO is ever left out (an LO left out could not be chosen).
- `_source_of_extractions(repository: Repository, extraction_ids: Iterable[str]) -> dict[str, str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 916) — ``{extraction id: source id}`` for the readings named (unknown ones are absent).
- `_set_subjects_by_source(vault: Any) -> dict[str, set[str]]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 937) — ``{source id: the subjects of the source sets holding it}``.
- `_active_subjects(vault: Any, learning_object_ids: Iterable[str]) -> set[str]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 947)
- `_subject_name(vault: Any, subject_id: str) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 992)
- `_learning_object_refs(vault: Any, learning_object: Any) -> list[Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1019) — The LO's own source refs and its canonical facets' (the Reader's mapping, ``reader_progression.learning_objects_for_section``).
- `_superseded_ledger(goal_id: str, prompt: ScopePrompt, needs: Any, unmatched: Any, model: str, now: str, head: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1258)
- `_first_subject(vault: Any, title: str, *, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1416) — A library with no subject yet (no book's questions built so far) gets its first one when the learner says *add it*, named after the topic: there is nothing to choose between, and without it the refusal would leave *add it* doing nothing.
- `_subject_for(vault: Any, needs: Sequence[Mapping[str, Any]]) -> str | None` ([source](../../../../../../src/learnloop/source_retrieval/deliverables.py), line 1431) — The subject a new topic joins: the one most of the needed LOs share (ties by id); None when they name none (the learner then chooses).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/source_retrieval/deliverable_path|learnloop.source_retrieval.deliverable_path]] — imports `module`; statically calls `ChatRoute`, `DeliverableError`, `_is_plan_type`, `daily_envelope`, `deliverable_goals`, `depth_of`, `goal_of`, `kind_of`, `latest_resolution`, `needed_learning_objects`
- [[Reference/Modules/learnloop/source_retrieval/goal_lens_reads|learnloop.source_retrieval.goal_lens_reads]] — imports `module`; statically calls `depth_of`, `goal_of`, `kind_of`, `latest_resolution`
- [[Reference/Modules/learnloop/source_retrieval/note_links|learnloop.source_retrieval.note_links]] — imports `module`; statically calls `ChatRoute`, `daily_envelope`
- [[Reference/Modules/learnloop/teacher/actions|learnloop.teacher.actions]] — imports `typed_goal_subject`; statically calls `typed_goal_subject`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `module`; statically calls `enabled`, `latest_resolution`
- [[Reference/Modules/learnloop/teacher/topics|learnloop.teacher.topics]] — imports `module`; statically calls `create_lesson_topic`, `resolve_typed_goal`, `typed_goal_key`, `typed_goal_subject`
- [[Reference/Modules/learnloop_sidecar/handlers/companion_ask|learnloop_sidecar.handlers.companion_ask]] — imports `module`; statically calls `depth_of`
- [[Reference/Modules/learnloop_sidecar/handlers/deliverables|learnloop_sidecar.handlers.deliverables]] — imports `module`; statically calls `add_input`, `admission_problem`, `also_about`, `create_deliverable`, `decide_unmatched`, `deliverable_goals`, `depth_of`, `enabled`, `recover_publications`, `resolve`, `scope_view`
- [[Reference/Modules/learnloop_sidecar/handlers/goal_lens|learnloop_sidecar.handlers.goal_lens]] — imports `module`; statically calls `goal_of`
- [[Reference/Modules/learnloop_sidecar/handlers/notes|learnloop_sidecar.handlers.notes]] — imports `module`; statically calls `enabled`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInterrupted`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `call_labels`, `content_key`, `gate_model_requests`; calls `call_labels`, `content_key`, `gate_model_requests`
- [[Reference/Modules/learnloop/ai/model_use|learnloop.ai.model_use]] — imports `module`; calls `waiting`
- [[Reference/Modules/learnloop/ai/schemas|learnloop.ai.schemas]] — imports `WireModel`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `SpendBudget`, `SpendCaps`, `SpendLimitExceeded`, `is_subscription_transport`, `spend_envelopes`; calls `SpendBudget`, `SpendCaps`, `is_subscription_transport`, `spend_envelopes`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `render_structured_prompt`; calls `render_structured_prompt`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/config/schema|learnloop.config.schema]] — imports `CHATGPT_PLAN_PROFILE_TYPE`
- [[Reference/Modules/learnloop/content/authoring/reserved_text|learnloop.content.authoring.reserved_text]] — imports `quotes_reserved`, `reserved_book`; calls `quotes_reserved`, `reserved_book`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `module`; calls `exam_material`, `role_material`, `scope_only_material`, `source_ref_keys`
- [[Reference/Modules/learnloop/content/sources/role_authority|learnloop.content.sources.role_authority]] — imports `SCOPE_ONLY_ROLES`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/deliverables|learnloop.db.stores.deliverables]] — imports `module`; calls `inputs`, `insert_input`, `insert_resolution`, `latest_resolution`, `resolution`, `resolved_goals`, `resolver_state`, `tables_present`
- [[Reference/Modules/learnloop/db/stores/judgments|learnloop.db.stores.judgments]] — imports `append_judgment`; calls `append_judgment`
- [[Reference/Modules/learnloop/goals/goal_lo|learnloop.goals.goal_lo]] — imports `module`; calls `GoalLoRequest`, `create_goal_lo`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `kebab_case`, `new_ulid`; calls `kebab_case`, `new_ulid`
- [[Reference/Modules/learnloop/learner/facet_diagnostics|learnloop.learner.facet_diagnostics]] — imports `scope_facets`; calls `scope_facets`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `readmission`; calls `readmission`
- [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]] — imports `PaidCalls`, `PaidRoute`, `plan_route`, `resolve_client`; calls `PaidCalls`, `plan_route`, `resolve_client`
- [[Reference/Modules/learnloop/source_retrieval/section_coverage|learnloop.source_retrieval.section_coverage]] — imports `module`; calls `CoverageGuard`, `Library`, `correct`, `enabled`, `read_protection`
- [[Reference/Modules/learnloop/source_retrieval/service_spend|learnloop.source_retrieval.service_spend]] — imports `SharedDailyEnvelope`, `midnight`; calls `SharedDailyEnvelope`, `midnight`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `add_subject`, `load_vault`; calls `add_subject`, `load_vault`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `Goal`, `learning_object_facet_union`; calls `learning_object_facet_union`
- [[Reference/Modules/learnloop/vault/yaml_io|learnloop.vault.yaml_io]] — imports `read_yaml`, `yaml_to_string`; calls `read_yaml`, `yaml_to_string`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `vault_mutation_lock`; calls `vault_mutation_lock`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `datetime`, `json`, `os`, `pathlib`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/source_retrieval/deliverable_path|learnloop.source_retrieval.deliverable_path]], [[Reference/Modules/learnloop/source_retrieval/goal_lens_reads|learnloop.source_retrieval.goal_lens_reads]], [[Reference/Modules/learnloop/source_retrieval/note_links|learnloop.source_retrieval.note_links]], [[Reference/Modules/learnloop/teacher/actions|learnloop.teacher.actions]], [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] and 5 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/curriculum_c1_plan_follows_path_helpers.py](../../../../../../tests/curriculum_c1_plan_follows_path_helpers.py) — direct import
- [tests/curriculum_c3_exam_scoping_helpers.py](../../../../../../tests/curriculum_c3_exam_scoping_helpers.py) — direct import
- [tests/goal_lens_helpers.py](../../../../../../tests/goal_lens_helpers.py) — direct import
- [tests/path_contract_helpers.py](../../../../../../tests/path_contract_helpers.py) — direct import
- [tests/teacher_fakes.py](../../../../../../tests/teacher_fakes.py) — direct import
- [tests/test_curriculum_c0b_landing.py](../../../../../../tests/test_curriculum_c0b_landing.py) — direct import
  - `test_i_a_dismissal_and_an_also_about_on_one_section_coexist_through_path_rejudgments`
  - `test_ii_compare_scope_and_the_scope_resolver_are_separate_routes`
  - `test_ii_compare_scopes_cap_does_not_stop_the_resolver`
  - `test_ii_the_curriculum_cap_does_not_stop_compare_scope`
- [tests/test_curriculum_c1_plan_follows_path.py](../../../../../../tests/test_curriculum_c1_plan_follows_path.py) — direct import
  - `test_a_stale_path_is_not_followed_and_the_receipt_says_stale`
  - `test_the_nearest_deliverable_with_a_fresh_path_is_followed`
- [tests/test_curriculum_c1_round5_followups.py](../../../../../../tests/test_curriculum_c1_round5_followups.py) — direct import
  - `test_c1_r5_followup_a_a_metered_client_behind_a_plan_route_sends_nothing`
  - `test_c1_r5_followup_a_the_refresh_resolves_its_route_once_and_judge_sends_on_it`
- [tests/test_curriculum_c2b_past_papers.py](../../../../../../tests/test_curriculum_c2b_past_papers.py) — direct import
  - `test_a_group_held_out_meanwhile_refuses_the_request`
  - `test_a_known_subject_sends_only_its_own_ids_as_one_flat_list`
  - `test_ambiguous_subject_sends_the_ids_grouped_by_subject_name_and_the_resolver_picks_its_group`
  - `test_switched_off_the_prompt_is_c0bs_v1`
- [tests/test_curriculum_c3_codex_review.py](../../../../../../tests/test_curriculum_c3_codex_review.py) — direct import
  - `test_a_change_that_leaves_the_sent_ids_practice_available_publishes`
  - `test_a_held_out_unit_cited_by_a_facet_contributes_nothing`
  - `test_a_mapping_carried_by_a_canonical_facet_counts`
  - `test_a_mapping_held_out_before_the_request_is_never_sent`
  - `test_a_mapping_held_out_during_the_call_publishes_nothing`
  - `test_a_paused_second_subject_keeps_the_only_active_subject_s_past_papers`
  - `test_a_resolution_s_topics_name_the_subject_for_the_next_one`
  - `test_a_second_active_subject_without_topics_sends_linear_algebras_papers_as_its_own_group`
  - `test_a_syllabus_names_the_subject_and_another_subject_s_papers_stay_out`
  - `test_a_vault_without_a_syllabus_keeps_c0b_s_view`
  - `test_an_ambiguous_deliverable_reads_the_past_papers_grouped_by_subject`
  - `test_past_papers_are_read_per_subject_never_vault_wide`
  - `test_the_scope_view_offers_readable_syllabi_only`
- [tests/test_curriculum_c3_exam_scoping.py](../../../../../../tests/test_curriculum_c3_exam_scoping.py) — direct import
  - `test_a_syllabus_made_exam_during_the_call_keeps_nothing`
  - `test_a_syllabus_passage_is_a_scope_input_read_only_by_the_resolver`
  - `test_a_whole_short_syllabus_is_one_input_with_its_spans_recorded`
  - `test_an_unreadable_predicate_contributes_nothing`
  - `test_gc1_no_request_correspondent_path_row_or_slice_names_exam_material`
  - `test_gc1_note_link_judge_requests_carry_no_exam_material_from_sources`
  - `test_gc2_a_syllabus_made_exam_after_it_was_added_is_never_sent`
  - `test_gc2_a_syllabus_with_the_exam_role_is_refused_and_nothing_is_written`
  - `test_gc2_the_same_syllabus_given_the_exam_role_is_refused`
  - `test_gc3_readiness_checks_never_pick_exam_reserved_or_held_out_items`
  - `test_off_is_c0b_byte_for_byte`
  - `test_past_papers_contribute_their_lo_ids_only_and_held_out_units_nothing`
  - `test_the_scope_view_says_which_topics_your_past_papers_test`
- [tests/test_deliverable_codex_review.py](../../../../../../tests/test_deliverable_codex_review.py) — direct import
  - `test_f10_use_instead_refuses_a_section_that_only_mentions_the_topic`
  - `test_f14_the_time_row_counts_each_section_once_and_minutes_read_are_recorded`
  - `test_f15_a_publication_already_on_disk_is_recognized_and_not_written_again`
  - `test_f15_a_stop_before_goals_yaml_then_a_learner_edit_keeps_the_edit`
  - `test_f15_recovery_keeps_a_learner_scope_edit_made_after_the_publication`
  - `test_f1_reopened_a_superseded_answer_keeps_nothing_when_its_passage_was_protected_meanwhile`
  - `test_f1_the_resolver_keeps_nothing_when_its_passage_is_held_out_during_the_call`
  - `test_f2_a_resolution_overtaken_by_a_newer_input_is_kept_but_never_activated`
  - `test_f8_a_goal_whose_first_input_committed_is_recovered_by_the_next_rpc`
  - `test_f8_a_stop_after_the_receipt_is_finished_forward`
  - `test_f8_a_stop_before_the_receipt_publishes_nothing`
  - `test_f9_a_topic_added_since_the_judgment_has_a_line_until_the_next`
- [tests/test_deliverable_path.py](../../../../../../tests/test_deliverable_path.py) — direct import
  - `test_am_i_ready_creates_one_check_per_untested_lo_never_an_exam_reserved_item`
  - `test_ask_depth_and_no_scope_states`
  - `test_overrides_use_instead_skip_and_check_later`
- [tests/test_deliverable_rpcs.py](../../../../../../tests/test_deliverable_rpcs.py) — direct import
  - `test_no_deliverable_slice_is_none_and_also_about_corrects`
  - `test_the_reader_selection_action_scopes_from_the_selected_passage_only`
- [tests/test_deliverable_scope.py](../../../../../../tests/test_deliverable_scope.py) — direct import
  - `test_a_book_passage_is_read_through_the_predicate_when_resolved`
  - `test_a_correction_is_a_new_input_and_reresolves`
  - `test_a_deliverable_is_a_learner_goal_with_its_sentence_and_first_input`
  - `test_a_model_failure_is_unavailable_and_writes_nothing`
  - `test_add_it_creates_the_lo_through_create_goal_lo_and_joins_the_scope`
  - `test_also_about_is_resolved_by_the_same_resolver_and_kept_as_a_learner_row`
  - `test_gc1_no_exam_or_held_out_text_reaches_the_resolver`
  - `test_gc2_an_exam_passage_is_refused_as_a_scope_input_and_nothing_is_written`
  - `test_only_a_learner_goal_is_a_deliverable`
  - `test_resolution_writes_the_scope_through_the_lock_and_a_repeat_pays_nothing`
  - `test_scope_view_lists_topics_unmatched_and_the_receipt`
  - `test_the_depth_is_an_input_the_newest_standing`
  - `test_unmatched_phrases_never_create_an_lo_without_the_learners_yes`
  - `test_ux7_add_it_in_a_library_with_no_subject_yet_files_the_topic_under_a_first_subject`
  - `test_without_a_fake_the_models_are_off`
- [tests/test_deliverable_work_claim.py](../../../../../../tests/test_deliverable_work_claim.py) — direct import
- [tests/test_lesson_steps_ls1b.py](../../../../../../tests/test_lesson_steps_ls1b.py) — direct import
- [tests/test_lesson_steps_ls3_table.py](../../../../../../tests/test_lesson_steps_ls3_table.py) — direct import
- [tests/test_notes_as_learner_text.py](../../../../../../tests/test_notes_as_learner_text.py) — direct import
  - `test_gc1_exam_sentinels_never_reach_the_gap_model_via_a_notes_context`
- [tests/test_notes_vault_search.py](../../../../../../tests/test_notes_vault_search.py) — direct import
  - `test_c2b_r3_f4_several_named_subjects_send_the_grouped_form_for_those`
- [tests/test_reader_rd6a_goal_lens.py](../../../../../../tests/test_reader_rd6a_goal_lens.py) — direct import
  - `test_a_section_about_a_deeper_lo_is_later_and_a_depth_change_re_renders_it`
  - `test_the_empty_and_thin_states`
- [tests/test_teacher_te2_sidecar.py](../../../../../../tests/test_teacher_te2_sidecar.py) — direct import
  - `test_lesson_goal_and_open_lessons_through_the_handlers`
- [tests/test_teacher_te5_goal_topics.py](../../../../../../tests/test_teacher_te5_goal_topics.py) — direct import
  - `test_consent_rechecks_a_changed_catalog`
- [tests/test_teacher_te5_review_protection.py](../../../../../../tests/test_teacher_te5_review_protection.py) — direct import
  - `test_typed_goal_catalog_is_screened_and_fails_closed`
- [tests/test_teacher_te5_review_recovery.py](../../../../../../tests/test_teacher_te5_review_recovery.py) — direct import
  - `test_an_oversized_catalog_is_noted_and_close_always_works`
  - `test_consent_interrupted_before_publication_rechecks_the_catalog`

## Modification guidance

- Make changes here when the responsibility remains deliverables within learnloop.source_retrieval; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/source_retrieval/deliverables.py](../../../../../../src/learnloop/source_retrieval/deliverables.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
