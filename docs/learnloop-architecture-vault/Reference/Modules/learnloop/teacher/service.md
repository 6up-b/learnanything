---
title: "learnloop.teacher.service"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/service.py"
source_paths:
  - "src/learnloop/teacher/service.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.teacher.service module"
  - "src/learnloop/teacher/service.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.service`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.service` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: The lesson lifecycle behind ``lesson.turn`` (spec_teacher_v1 §6, §7, §9, §17).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py) |
| Source lines | 4708 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class LessonError(ValueError)` ([source](../../../../../../src/learnloop/teacher/service.py), line 125)
  - `__init__(self, code: str, message: str, *, details: Mapping[str, Any] | None=None) -> None` (line 126; internal)
- `lessons_active(vault: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 133) — A lesson may open: ``teacher.enabled`` is on.
- `require_active(vault: Any) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 139)
- `input_state(repository: Any, request_id: str) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 262) — LS3: the outbox state of a request id (None: never received).
- `working_lesson(repository: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 334) — LS2: the lesson a step is running on now (the lock holder's words, read only after a failed non-blocking attempt), or None.
- `class Clients` ([source](../../../../../../src/learnloop/teacher/service.py), line 343) — The model clients one ``lesson.turn`` may use: the teacher's and the grader's (resolved lazily), and (Reader RW5d P4b) the host's figure builder for the teacher's visuals (None: the host builds no figure, so the lesson offers none and the teacher's prompt is TE1's).
- `class LessonState` ([source](../../../../../../src/learnloop/teacher/service.py), line 362)
  - `lesson_id(self) -> str` (line 394; public)
  - `partial_nodes(self) -> list[str]` (line 397; public) — TE8a: the nodes the lesson's partial receipts recorded as landed, in the order they were recorded.
  - `partial_entries(self) -> list[dict[str, Any]]` (line 403; public) — TE8a: every delayed check the partial receipts committed, each marked with its receipt's ``seq``.
  - `partial_checks(self) -> dict[str, dict[str, Any]]` (line 409; public) — TE8a: per node a partial receipt committed, its retention entry there (``teacher.delayed``'s ``fixed``).
  - `capabilities(self) -> Capabilities` (line 416; public)
  - `closed(self) -> bool` (line 420; public)
  - `los(self) -> list[str]` (line 424; public)
  - `node_lo(self, node_id: str | None, *, outline: Sequence[Mapping[str, Any]] | None=None) -> str | None` (line 429; public) — The node's LO: its ``lo_id`` in ``outline`` (default: the latest stored plan), else the node as a brief LO, else the goal's first LO (TE1's rule).
- `load_state(repository: Any, lesson_id: str) -> LessonState` ([source](../../../../../../src/learnloop/teacher/service.py), line 446)
- `transcript(state: LessonState) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 511) — Every step so far, in order, as the teacher reads it (its own turns, the learner's words, results).
- `protection_changed(vault: Any, repository: Any, state: LessonState) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 604) — Whether the lesson must end before its next teacher call (ruling R1): the vault's protection state differs from the one recorded when the brief was built, it cannot be read, or a passage the lesson delivered is no longer teachable (its reading left the library, or it became prot…
- `wire_model(allowed: Capabilities) -> type[TeacherTurnV1]` ([source](../../../../../../src/learnloop/teacher/service.py), line 756) — The provider schema whose identity the recorded lesson capabilities select.
- `submission(repository: Any, state: LessonState, ref: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 961) — The answer submitted to a check or probe that no grade has recorded yet (saved before its grader is called).
- `open_lesson(vault: Any, repository: Any, *, entry: str, learning_object_ids: Sequence[str]=(), selection: Mapping[str, Any] | None=None, goal_text: str | None=None, clients: Clients, driver: str='desktop', clock: Clock | None=None, origin: str='learner_pick', origin_ref: str | None=None, lesson_id: str | None=None, add_topics: Sequence[str]=(), subject_id: str | None=None, preference_id: str | None=None, probe_episode_id: str | None=None, token: SL.StepToken | None=None, request_id: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1128) — An opening is a lesson step (LS2, §7.2): it holds the vault's lesson lock exclusively from before the typed goal's plan to the first turn's view (``lesson_busy`` while another step runs, nothing written).
- `recover(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None=None, reads: bool=True, builder: V.Builder | None=None, resolver: Callable[[], Any] | None=None) -> '_Outcome | None'` ([source](../../../../../../src/learnloop/teacher/service.py), line 1397) — Run what an interrupted action left of its last accepted teacher turn (review F9): each effect the ledger does not mark done, idempotently, with its reads' results riding with the next call.
- `view_lesson(vault: Any, repository: Any, lesson_id: str, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1575) — ``lesson.view``: the lesson as the screen shows it, after recovering an interrupted action's remaining effects (no model call).
- `take_turn(vault: Any, repository: Any, *, lesson_id: str, action: str, payload: Mapping[str, Any], clients: Clients, clock: Clock | None=None, token: SL.StepToken | None=None, request_id: str | None=None, based_on_seq: int | None=None, replaces: str | None=None, after_refusal: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1632) — One learner action on an open lesson (``reply``, ``answer_prediction``, ``answer_check``, ``stop``), or ``resume``: run the teacher's turn an outage interrupted (nothing new from the learner).
- `auto_continue_request(refusal_turn_id: str) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 1844)
- `awaiting_teacher(state: LessonState) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 1860) — A recorded step waits for the teacher (a reply, an answer's result, a read's follow-up): the lesson's ``resume`` answers it (Continue after a restart sends it, nothing is retyped).
- `retry_kind(repository: Any, lesson_id: str) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 1869) — What *Try again* does after a failed action: ``resume`` when the lesson recorded a step that waits for the teacher (or an accepted turn whose effects did not all run), else ``repeat``: nothing of the failed action was recorded (an Add whose topic check failed before the learner'…
- `located(field: str, indices: Sequence[int]) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 3048) — ``check.anchors[0], check.anchors[2]``: a refusal's fields by location (landing ruling R1 (b)).
- `landed_nodes(state: LessonState, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3795) — The nodes the lesson landed so far, ``{"id", "lo_id"}`` in landing order: each node its retention forecast landed, then each node a check on it was answered fully right (the close's rule, and a partial receipt's).
- `taught_texts(state: LessonState) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3982) — What the lesson showed, its words and the passages they cited (TE6's screen reads a closed lesson's).
- `displayed_texts(state: LessonState, *, extra: Sequence[str]=()) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3994) — Everything the lesson displayed to the learner so far, and ``extra`` (``teacher.displays.displayed_texts``).
- `lesson_step(state: LessonState) -> dict[str, int] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 4307) — "Step k of n": the current node, else the first not yet reached, else the last; None before a plan.
- `whereabouts(vault: Any, repository: Any, lesson_id: str, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4320) — Where a lesson is, for the lessons list and Today's line (no model call, nothing written): its newest turn's time, its step, and for a finished lesson the later cold checks its close set, each read as the lesson's own view reads it now (so the row says what the close card says).
- `view(vault: Any, repository: Any, lesson_id: str, *, outcome: _Outcome | None=None, clock: Clock | None=None, writes: bool=True, step: Mapping[str, Any] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4337) — The lesson as the screen shows it: what was shown, in order, the plan map, the open check (never its solution), the open prediction, and the close card.
- `write_partial_receipt(vault: Any, repository: Any, lesson_id: str, *, boundary: str, origin: str | None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 4562) — TE8a (``teacher.open_lessons``): the lesson's partial receipt at a desktop ``boundary``, when a node landed that no partial receipt recorded yet (one short transaction).
- `partial_receipt_in_transaction(vault: Any, loaded: Any, repository: Any, lesson_id: str, *, boundary: str, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 4584) — :func:`write_partial_receipt`'s writes, inside the caller's transaction, on ``loaded`` (the items read before it): what decides the receipt is read here, under the write lock.
- `partial_receipts_at(vault: Any, repository: Any, *, boundary: str, origin: str | None, clock: Clock | None=None, spawn: Callable[..., Any] | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4650) — TE8a: a desktop boundary (``open_lessons.BOUNDARIES``): every open lesson opened at the tag that landed a node no partial receipt recorded writes one (``open_lessons.write_at_boundary``).
- `open_lessons(vault: Any, repository: Any) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4663) — Teacher TE2 (§11.8): Today's *Continue your lesson on X*, newest first: every open lesson with its topic in plain words.

### Module constants

- `LOG` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 110)
- `MAX_CONTRACT_FAILURES` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 113)
- `TEACHER_PURPOSE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 114)
- `LEARNER_ACTIONS` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 115)
- `TE2_LEARNER_ACTIONS` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 118)
- `LEARNER_TEXT_ACTIONS` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 120)
- `LIBRARY_LOOKUP` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 122)
- `BUSY_MESSAGE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 146)
- `_OPEN_STAYS_PENDING` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 232)
- `REUSED_MESSAGE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 234)
- `BINDING_MESSAGE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 235)
- `REPLACEMENT_MESSAGE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 237)
- `_LEARNER_VISIBLE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 317)
- `PROTECTION_CHANGED_NOTICE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 601)
- `SUBMISSION_PURPOSE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 954)
- `METERED_SETTINGS_LINE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 1077)
- `_CALLS_TEACHER` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 1433)
- `_TE2_CALLS_TEACHER` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 1439)
- `_TE2_RETIREMENTS_CALLING_TEACHER` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 1440)
- `AUTO_CONTINUE_PREFIX` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 1841)
- `_INPUT_ACTION` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 2423)
- `TEACHER_MESSAGE_CONTRACT` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 2779)
- `TURN_CHECKPOINT_PURPOSE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 2799)
- `EXPOSURE_KEY` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 3120)
- `_FIGURE_WITHHELD` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 3475)
- `SHOWN_WITHHELD` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4200)
- `SHOWN_UNCHECKED` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4202)
- `_SHOWN_FIELDS` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4204)
- `_PASSAGE_MARKERS` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4209)
- `_TE2_FEED` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4472)
- `UNASSESSED_NOTE` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4476)
- `PARTIAL_RECEIPTS` ([src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py), line 4644)

### Explicit exports

`__all__` declares:

- `Clients`
- `LEARNER_ACTIONS`
- `TE2_LEARNER_ACTIONS`
- `open_lessons`
- `LessonError`
- `MAX_CONTRACT_FAILURES`
- `lessons_active`
- `load_state`
- `open_lesson`
- `require_active`
- `transcript`
- `take_turn`
- `view`

## Internal implementation anchors

- `_busy_details(holder: SL.Holder | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 149) — What a refused admission (or the read-only view) says of the holder: a step runs when an exclusive holder's words say so; otherwise short shared holders (the probe worker's report) keep the lock for a moment.
- `_step(repository: Any, *, kind: str, lesson_id: str | None, token: SL.StepToken | None, request_id: str | None=None) -> Iterator[SL.StepToken]` ([source](../../../../../../src/learnloop/teacher/service.py), line 159) — Lesson steps LS2 (§7.1, §7.2): a lesson step holds the vault's lesson lock exclusively for its whole action, bounded by the admission wait, so no other step (another lesson, window or process) overlaps it, and the lesson's state, its spend (``_spent_usd``) included, is read unde…
- `_repay_at_admission(vault: Any, repository: Any, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 185) — Under the exclusive lock, after the step's item inventory and before its first write, what is owed to work that a step may not overlap: the boundary debts still outstanding are repaid (so no step overtakes a boundary that met an earlier one), then every due generated delayed che…
- `_repay_debts(vault: Any, repository: Any, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 200) — The outstanding boundary debts, repaid under the lock this caller holds exclusively (a step's admission, or a writing view's: its recovery may append to a journal too).
- `_step_vault(vault: Any) -> IV.StepVault` ([source](../../../../../../src/learnloop/teacher/service.py), line 210) — The step's own vault: the host's vault for everything but items, read from the item files now, under the lesson lock, so the step's guards and reveal rows never miss an item another thread or process wrote since the host last adopted the vault.
- `_accepted_topics(state: LessonState) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 221) — The learning objects the lesson's accepted topic requests created.
- `_acknowledge(repository: Any, state: 'LessonState', row: Mapping[str, Any] | None, outcome: str=I.JOURNALED) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 240) — Inside the caller's transaction: this action's input reaches ``outcome``, naming ``row`` (§5.3).
- `_refuse(repository: Any, state: 'LessonState', disposition: str, message: str, *, code: str | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 250) — The input cannot be used: ``returned`` with ``disposition`` (its words kept, §5.4), then the refusal is raised.
- `_answered(result: dict[str, Any], repository: Any, request_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 269) — The step's view, with what became of its input (§5.5: the screen clears only on its own id's terminal state).
- `_from_tombstone(vault: Any, repository: Any, row: Mapping[str, Any], *, locked: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 279) — A retry of an input already terminal is answered from its row, with no work and no model request (§5.4, §5.5): a returned one with its refusal, any other with the lesson as it stands.
- `_closed_input(vault: Any, repository: Any, state: 'LessonState', action: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 299) — The lesson is closed (§5.3): Close is ``done`` naming its close row; any other action is ``returned`` ``lesson_closed``.
- `_newer_output(state: 'LessonState', based_on_seq: int | None) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 321)
- `_revision(repository: Any, lesson_id: str) -> int` ([source](../../../../../../src/learnloop/teacher/service.py), line 329)
- `_model_result(result: Any) -> Any` ([source](../../../../../../src/learnloop/teacher/service.py), line 503) — An action's result as the teacher reads it (the alias bookkeeping stays with code).
- `_te2_transcript_entry(entry: Mapping[str, Any]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 574) — A TE2 step as the teacher reads it (a probe's, a filed gap, an added topic), or None for TE1's steps.
- `_end_for_protection(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None, outcome: '_Outcome') -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 631)
- `_prompt(state: LessonState, *, results: Sequence[Mapping[str, Any]], help_reply: bool, visuals: bool=False, episodes: bool=False, te2: bool=False, goal_topics: bool=False, history: list[dict[str, Any]] | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 637)
- `_prompt_version(visuals: bool, episodes: bool, te2: bool, goal_topics: bool=False) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 663)
- `_limited_prompt(vault: Any, repository: Any, state: LessonState, client: Any, limit: int, fields: Mapping[str, Any]) -> tuple[str, C.Projection, int | None]` ([source](../../../../../../src/learnloop/teacher/service.py), line 667) — The prompt to send, its projection, and the request gate's estimate of the prompt sent (recorded on its receipt for the next forecast).
- `_te2_now(vault: Any, state: LessonState) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 699) — TE2 serves this lesson now: it was opened under TE2 (its brief) and lessons are on now.
- `_append(repository: Any, state: LessonState, *, actor: str, action: str, validation: str='ok', refs: Mapping[str, Any] | None=None, payload: Any=None, clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 710)
- `_effect_refs(turn_entry: Mapping[str, Any] | None, effect: str, extra: Mapping[str, Any] | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 723) — The refs marking one effect of an accepted teacher turn (recovery skips what is marked).
- `_model_name(client: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 733)
- `_family_of(model: str | None, *, visuals: bool=False, episodes: bool=False, te2: bool=False, goal_topics: bool=False) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 737) — The forecaster of §12.2's pool: the doctrine version and the teacher model.
- `_turn_flags(turn_entry: Mapping[str, Any] | None) -> dict[str, bool]` ([source](../../../../../../src/learnloop/teacher/service.py), line 748) — The paragraphs a stored turn was written under (its family and prompt version follow them).
- `_stored_turn(entry: Mapping[str, Any]) -> TeacherTurnV2` ([source](../../../../../../src/learnloop/teacher/service.py), line 762)
- `_recovery_turn(entry: Mapping[str, Any]) -> TeacherTurnV2` ([source](../../../../../../src/learnloop/teacher/service.py), line 766)
- `_family(client: Any) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 777)
- `_subscription(config: Any, client: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 786)
- `_spent_usd(state: LessonState) -> float` ([source](../../../../../../src/learnloop/teacher/service.py), line 795) — What the lesson's metered requests cost so far: each settled request's ``spend`` row, and each reservation no settlement replaced at its whole estimate (re-review F1: a request sent before the process died may have been charged, so its reservation stands, as for a request that r…
- `_lesson_tokens(state: LessonState, outcome: '_Outcome') -> dict[str, int]` ([source](../../../../../../src/learnloop/teacher/service.py), line 812) — The whole lesson's teacher calls and tokens (every action's ``usage`` row, and this action's).
- `_spend_gate_class() -> type` ([source](../../../../../../src/learnloop/teacher/service.py), line 825)
- `_lesson_spend(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None) -> Iterator[Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 888) — Hold the lesson's spend gate over one action (every model request it makes).
- `_refused_by_budget(state: LessonState, exc: BaseException) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 911)
- `_budget_notice(state: LessonState, outcome: '_Outcome') -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 922) — A lesson closed because a metered request had no spending limit to be held to says so in plain words.
- `_record_budget_close(repository: Any, state: LessonState, exc: BaseException) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 930) — The refusal that closes the lesson with ``budget``, as a ``spend_admission`` record (refactor B8): the close receipt says only ``budget``, and the gate's refusal (which request, its estimate, the limit) was kept nowhere.
- `_answer_turn(turns: Sequence[Mapping[str, Any]], action: str, key: str, ref: str, answer: str | None=None) -> Mapping[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 943) — The learner's answer turn already recorded for one check (``check_ref``) or probe (``probe_ref``), or None; with ``answer``, only one recording that exact text (an edited answer is its own revision).
- `_submission_key(state: LessonState, ref: str) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 957)
- `_save_submission(repository: Any, state: LessonState, ref: str, record: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 968)
- `_shown_submission(repository: Any, state: LessonState, ref: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 979)
- `_drop_submission(repository: Any, state: LessonState, ref: str) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 984)
- `_bound_attempt(repository: Any, state: LessonState, action: str, key: str, ref: str, answer: str) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 988) — The attempt id ``answer`` is graded under: a saved submission's or a stranded answer turn's of the same text whose attempt is not recorded yet, else a new one.
- `_close_for_budget_keeping_answer(vault: Any, repository: Any, state: LessonState, exc: BaseException, *, action: str, key: str, ref: str, refs: Mapping[str, Any], answer: Mapping[str, Any], clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1001) — The lesson's envelope refused the grader's request for an answer (§17): the lesson closes with ``budget`` and the learner's submitted text is kept, once per check or probe, as its answer turn marked unassessed, in the close's own transaction (the closed question cannot be answer…
- `_keep_answer_unassessed(repository: Any, state: LessonState, *, action: str, key: str, ref: str, refs: Mapping[str, Any], answer: Mapping[str, Any], because: str, clock: Clock | None) -> Mapping[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1023) — Inside the caller's close transaction: the learner's submitted text for one check or probe kept as its answer turn marked unassessed (``assessed: false``; the view says *Saved.
- `_keep_saved_answers_unassessed(repository: Any, state: LessonState, *, because: str, clock: Clock | None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1040) — UX-115: a lesson the learner closes while an answer to its open check or its open quick question is saved but ungraded (its grading failed, or never ran) keeps that answer in the transcript, unassessed, as the budget close does (:func:`_keep_answer_unassessed`), in the close's t…
- `_metered_ready(vault: Any, client: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 1081) — A metered client may be sent a lesson's request: the lesson's price and per-lesson cap are both set (a subscription client needs neither; the tests' doubles, provider type ``fake``, are exempt as before).
- `_require_metered_settings(vault: Any, client: Any) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1091) — A metered (OpenRouter) lesson needs its price and its per-lesson cap first (T1 redesign D; Q7): the teacher's route is checked before its first call; every other request (the grader's) meets the same rule at the gate.
- `_accepted_suggestion(repository: Any, decision_id: str | None, lesson_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1104) — The learner's Start on a router suggestion (TE1b, spec §15.1): its recorded response names the lesson id and the LOs, so a lesson with origin ``router`` opens only on a response the learner gave.
- `_describe_refusal(refusal: BaseException, repository: Any, lesson_id: str | None, request_id: str | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1198) — Attach to a writer-fence refusal of a lesson step (``details``) its lesson and request id at once, then what became of its input (from the outbox, by request id: ``journaled`` words are in the lesson, ``pending`` ones are not) and, separately, what *Try again* does.
- `_opening_refused(repository: Any, intake: I.Intake, exc: LessonError) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1224) — An opening that failed before its lesson row (§5.3, ``open``): a suggestion's lesson already open is settled, naming that lesson's open turn; an outage stays pending; any other refusal is returned with its code.
- `_open_lesson(vault: Any, repository: Any, *, entry: str, learning_object_ids: Sequence[str]=(), selection: Mapping[str, Any] | None=None, goal_text: str | None=None, clients: Clients, driver: str='desktop', clock: Clock | None=None, origin: str='learner_pick', origin_ref: str | None=None, lesson_id: str | None=None, add_topics: Sequence[str]=(), subject_id: str | None=None, preference_id: str | None=None, probe_episode_id: str | None=None, intake: I.Intake | None=None, minted: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1238) — Open a lesson the learner started (TE1: an LO's or a Reader selection's "Teach me this"; TE1b: the Start of a router suggestion, ``origin = 'router'`` with the decision id and the lesson id its response recorded), build its brief from the ledger and run the teacher's first turn.
- `_record_goal_los(vault: Any, repository: Any, lesson_id: str, created: Sequence[Mapping[str, Any]], *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1375) — TE2 (§11.5): one ``goal_lo`` ledger entry and one ``goal_lo`` episode row per topic the typed goal added.
- `_turn_model(state: LessonState, entry: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1422) — The model that produced an accepted turn: recorded on the turn; a turn accepted before it names none, and its lesson's opening model stands in (the only identity it kept).
- `_boundary(entry: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 1443) — Whether a ledger step waits for a teacher call (it starts an action's calls).
- `class _PendingCall` ([source](../../../../../../src/learnloop/teacher/service.py), line 1456) — The teacher call an interrupted action still owes (``resume`` runs it), with the mode it had.
- `_pending_call(state: LessonState) -> _PendingCall | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1466) — The call the ledger still waits for, read from the ledger itself (so it survives a restart and clears only when the consuming teacher turn commits): a learner's or code's step with no accepted teacher turn after it, with the help mode its reply recorded (re-review F15); or an ac…
- `_pending_work(state: LessonState) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1500) — The row that opened the call :func:`_pending_call` finds (LS4 §8.3, its work's key): the learner's or code's step, the accepted turn whose reads it follows up, or the first turn refused after the last accepted one.
- `_unresolved_work(repository: Any, state: LessonState) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1516) — The lesson's logical work no row has answered yet (§8.3), as the keys its receipts carry: the pending teacher call, an accepted turn's unexecuted effects, unfinished topic requests, a saved and ungraded answer.
- `_pending_input_work(repository: Any, state: LessonState) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1541) — The lesson's pending inputs as work (§8.3): a typed command's own retrieval or resolution starts before its row exists, so its receipts name the request (``input:<id>``).
- `_owes_followup(state: LessonState, accepted: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 1556) — Whether ``accepted`` is the first accepted turn of its action, asked for reads, and they ran: its reads' results are owed one further call (the structural bound of :func:`_teach_loop`).
- `_view_accounts(repository: Any, state: LessonState) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 1614) — Whether a writing view will write something that reads items for its guards or accounting: an interrupted turn's effects, a ready quick question's first serve, or a served one whose recorded answer's result is owed.
- `_may_go_on_after(repository: Any, lesson_id: str, refusal_turn_id: str, request_id: str) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 1712) — Under the lesson lock: whether the automatic continuation after this refusal may run now: the refusal is still what the teacher owes a call for, and no view or process has claimed its continuation (an outbox row under its id in any state: a pending one is a send that failed or n…
- `_take_turn(vault: Any, repository: Any, *, lesson_id: str, action: str, payload: Mapping[str, Any], clients: Clients, clock: Clock | None, intake: I.Intake | None=None, based_on_seq: int | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1729) — :func:`take_turn` under the lesson lock (``intake``: the input's outbox handle, LS3).
- `_result_unsaved(repository: Any, lesson_id: str, message: str) -> LessonError` ([source](../../../../../../src/learnloop/teacher/service.py), line 1799) — LS4 (§8.1, §8.2): the step ended ``result_unsaved``: the answer arrived and was paid for, its capture could not commit, its receipt stays ``started`` (so the lesson reads the work's outcome as unknown), and nothing was sent again.
- `_reloaded(repository: Any, state: LessonState) -> LessonState` ([source](../../../../../../src/learnloop/teacher/service.py), line 1811) — The lesson read again from the ledger, keeping this action's input handle (LS3).
- `_named_offer(turns: Sequence[Mapping[str, Any]], text: str) -> tuple[str, Mapping[str, Any]] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1820) — A typed command (*Library t7*, *Add t7*, *Skip t7*) and the topic offer it names, whatever the offer's status (the writer's own rule, ``topics.offer_decision``, finds only offers that can be decided).
- `_refused_question_waiting(state: LessonState) -> Mapping[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1831) — The refusal's row when the step the teacher owes a call for is a question that could not be prepared.
- `_refused_question_view(repository: Any, state: LessonState) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 1848) — What the screen needs to go on after a refused question by itself: the question's ref (which the screen saw being prepared), the refusal's row (the continuation's key), and whether that continuation was already claimed, in this view or any other (then only Continue goes on).
- `_learner_action(vault: Any, repository: Any, state: LessonState, action: str, payload: Mapping[str, Any], *, clients: Clients, clock: Clock | None, based_on_seq: int | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1882)
- `_topic_decision(vault: Any, repository: Any, state: LessonState, verb: str, offer: Mapping[str, Any], *, clients: Clients, clock: Clock | None, command: str='') -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 1965)
- `_settle_matching_commands(repository: Any, state: LessonState, verb: str, offer_id: str, row: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2044) — Inside the transaction that journals a topic decision (LS4, the second review): every other pending input of the lesson that sends exactly this decision (the same command on the same offer, from another window, or an earlier request interrupted during its retrieval or resolution…
- `_offer_settled(vault: Any, repository: Any, state: LessonState, verb: str, decision: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2070) — The offer a command names is already decided (§5.3): the same decision (an Add already requested or consumed, a Skip already declined; a Library lookup on any decided offer) is ``settled`` naming that row; another decision (Add after Skip, Skip after Add) is ``returned`` ``stale…
- `_published(vault: Any, state: LessonState, offer: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 2086) — Whether this request already wrote its topic (the writer records the lesson as its goal and the learner's phrase in the LO's provenance): finishing it only synchronizes; a request that wrote nothing must check the catalog again first.
- `_finish_topic_requests(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None, resolver: Callable[[], Any] | None=None, recheck: bool=True) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 2102) — Finish durable learner decisions.
- `_finish_topic_request(vault: Any, repository: Any, state: LessonState, offer: Mapping[str, Any], refs: Mapping[str, Any], *, clock: Clock | None, resolver: Callable[[], Any] | None, recheck: bool) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 2125) — One learner decision of :func:`_finish_topic_requests`; whether it wrote its topic.
- `_record_help(repository: Any, state: LessonState, text: str, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2163) — Help while a check is open (§12): one ``help_assists`` row (surface ``tutor``); never evidence.
- `_answer_check(vault: Any, repository: Any, state: LessonState, payload: Mapping[str, Any], *, clients: Clients, clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2181)
- `_answer_probe(vault: Any, repository: Any, state: LessonState, payload: Mapping[str, Any], *, clients: Clients, clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2322) — TE2 (§11.3): the learner's answer to the open probe, graded blind (the answer only), recorded as a ``diagnostic_probe`` attempt with the attempt id its forecast is bound to; then the teacher reads the result.
- `_submitted_by(state: LessonState, saved: Mapping[str, Any] | None, record: Mapping[str, Any]) -> dict[str, str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2374) — LS3 (§13.5): a saved, ungraded answer names the request that saved it, so the close that keeps it unassessed journals that request (§5.3, ``close``).
- `_owner_of(saved: Mapping[str, Any] | None, record: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2385) — The request that saved ``saved``, when ``record`` is exactly that submission (attempt and request aside).
- `_acknowledge_answer(repository: Any, state: LessonState, row: Mapping[str, Any], *, action: str, key: str, ref: str, submitted: Mapping[str, Any], by_this_action: bool=True) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2394) — Inside the transaction that records an answer (its grade, or its keeping unassessed at a close): this action's input is journaled with the answer row, and so is every other pending input of the lesson that holds this very submission for this question (a request whose grading fai…
- `_normalized_submission(payload: Mapping[str, Any], *, thinking: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2426) — A check's or probe's submission as it is recorded: the answer and the thinking stripped (empty thinking is none), the confidence tap 1 to 5 or none (a probe records no thinking).
- `_same_submission(recorded: Mapping[str, Any], submitted: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 2441)
- `_answered_already(repository: Any, state: LessonState, action: str, key: str, ref: Any, submitted: Mapping[str, Any], stale: str) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2446) — A check or probe answer that names a question no longer open (§5.3): ``settled`` when that question was answered with exactly this submission (answer, thinking, confidence: its answer row, under its attempt), ``returned`` ``stale`` otherwise, its words kept; raised either way (s…
- `class _Settled(Exception)` ([source](../../../../../../src/learnloop/teacher/service.py), line 2466) — The input was settled (the lesson already holds it): the action answers with the lesson as it stands.
- `_latest_forecast(state: LessonState, kind: str, ref: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2470)
- `_update_weight_state(vault: Any, repository: Any) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2478) — Refresh the DERIVED weight tables after a check (the replayer's own function and bound: through the latest answered check, so a rebuild reproduces them row for row).
- `class _Outcome` ([source](../../../../../../src/learnloop/teacher/service.py), line 2494)
- `_teach(vault: Any, repository: Any, state: LessonState, *, clients: Clients, client: Any, help_reply: bool, clock: Clock | None, closing: str | None=None, followup: bool=False, results: Sequence[Mapping[str, Any]]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2506)
- `_append_usage(repository: Any, state: LessonState, outcome: '_Outcome', *, clock: Clock | None, failure: BaseException | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2532) — The action's ``usage`` row.
- `_teach_loop(vault: Any, repository: Any, state: LessonState, *, client: Any, help_reply: bool, clock: Clock | None, closing: str | None, outcome: '_Outcome', followup: bool=False, followup_results: Sequence[Mapping[str, Any]]=(), builder: V.Builder | None=None, resolver: Callable[[], Any] | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2548)
- `_record_usage(client: Any, outcome: _Outcome) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2622)
- `_displayed(turn_obj: TeacherTurnV1) -> list[tuple[str, str]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2630) — Every learner-facing text of a turn, by field (``teacher.displays.turn_texts``).
- `_logged(state: LessonState, turn_obj: TeacherTurnV1) -> list[tuple[str, str]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2636) — The model's fields a log row, a receipt or a note's payload copies, never shown, by location, on every turn (TE1's included, with ``teacher.episode_log`` off): the plan nodes' ids and ``lo_id`` (they reach the lesson receipt's ``nodes`` and, on, the episode rows), the posed chec…
- `_check_solution_fields(turn_obj: TeacherTurnV1) -> list[tuple[str, str]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2660) — The posed check's committed solution and rubric facts, by location (they become its vault item: ``checks.mint_check_item``).
- `_outline_at(state: LessonState, turn_obj: TeacherTurnV1, index: int) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2672) — The plan in force when request ``index`` runs: the last ``write_plan`` before it in the turn, else the latest stored plan (``_execute`` stores each plan before the next request runs).
- `_check_outline(state: LessonState, turn_obj: TeacherTurnV1) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2683) — The plan a check this turn poses is read against: the turn's own last plan when it writes one (the plan the lesson holds once the turn has run, the one the close's delayed checks read), else the stored plan.
- `_copies_node(state: LessonState, turn_obj: TeacherTurnV1, request: ActionRequestV1) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 2691) — Whether :func:`_forecast` copies the request's node into its receipt's key and inputs: every forecast but a check forecast with a check open or posed in the turn (its receipt names the check's ref, code-made).
- `_forecast_lo(state: LessonState, turn_obj: TeacherTurnV1, index: int, request: ActionRequestV1) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2699) — The LO :func:`_forecast` copies into request ``index``'s receipt (ruling R2: guarded before the turn is accepted): for a check forecast, the open check's (one this turn poses included), else the node's.
- `_field_names(model: type[Any]) -> frozenset[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2716) — Every field name of a turn schema and the models it nests (a schema refusal's location names these only).
- `_schema_detail(exc: BaseException, model: type[Any]) -> str` ([source](../../../../../../src/learnloop/teacher/service.py), line 2742) — A schema refusal as the teacher reads it (TE2-log landing, ruling R1 (b)): each failing field by its location (``requests[0].node``) and pydantic's message, never its input, so no untrusted text (an over-long node id carrying protected words) enters the transcript before the gua…
- `class _BlankTeacherTurn(Exception)` ([source](../../../../../../src/learnloop/teacher/service.py), line 2775) — A rejected blank returns to the existing consecutive-failure policy.
- `_teacher_contract_failure(info: ContractFailure) -> Exception` ([source](../../../../../../src/learnloop/teacher/service.py), line 2785)
- `_turn_checkpoint(repository: Any, state: LessonState, client: Any, model: type, prompt: str) -> Any` ([source](../../../../../../src/learnloop/teacher/service.py), line 2802) — The slot a teacher's answer is saved in the moment it passes its contract, under the request's identity (the lesson, the producing model and the exact first prompt, whose prompt version names the schema), before the turn is guarded and recorded: a crash in between reuses it on r…
- `_refuse_turn(repository: Any, state: LessonState, checkpoint: Any, *, validation: str, payload: Mapping[str, Any], clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2815) — A teacher's turn refused back to the model as correctable (its row), with its captured checkpoint discarded in the same transaction (LS4): a crash between the two can no longer serve the refused turn again on resume.
- `_request_teacher_turn(vault: Any, repository: Any, state: LessonState, client: Any, *, prompt: str, model: type, outcome: _Outcome, clock: Clock | None, sending: Callable[[str], None] | None=None, checkpoint: Any=None) -> Any` ([source](../../../../../../src/learnloop/teacher/service.py), line 2827) — ``sending``: told each prompt actually sent (the first, then a correction's) at its request start, before its receipt opens.
- `_requested_turn(vault: Any, repository: Any, state: LessonState, client: Any, *, model: type, fields: Mapping[str, Any], outcome: '_Outcome', clock: Clock | None) -> tuple[Any, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 2885) — The teacher's answer to the prompt the lesson builds now (limited to the route's context when it has one), and the checkpoint it is kept under: the request's own saved answer, or a new request.
- `_call_teacher(vault: Any, repository: Any, state: LessonState, client: Any, *, results: Sequence[Mapping[str, Any]], help_reply: bool, outcome: _Outcome, clock: Clock | None, allowed: Capabilities, deliver: Sequence[str]=()) -> tuple[TeacherTurnV2, dict[str, Any]] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 2912) — One teacher call: validated, guarded, recorded.
- `_contract_problem(state: LessonState, turn_obj: TeacherTurnV1, *, vault: Any=None) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3054) — A correctable contract problem, or None.
- `_display_account(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None) -> Callable[..., list[dict[str, Any]]] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3124) — TE8a: from the open-lessons tag (a lesson opened at it), the accounting a text the lesson's own code shows gets as it is shown (a check's or probe's grader feedback, a served probe's question): :func:`_record_reveals` on it, in the transaction that journals it, its frozen identi…
- `_record_reveals(vault: Any, repository: Any, state: LessonState, message: str, *, clock: Clock | None, exclude: Sequence[str]=(), attempt_id: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3150) — Teaching text and cited passages (§12): ``tutor_answer`` for each item on the lesson's LOs whose key the text overlaps (amount = overlap, as the tutor), ``source_review`` for what a cited passage exposes; basis ``lesson:<id>``.
- `_withdraw(vault: Any, repository: Any, state: LessonState, *, overlap: float, clock: Clock | None, outcome: _Outcome, turn_entry: Mapping[str, Any] | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3189)
- `_execute(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV2, *, turn_entry: Mapping[str, Any], model: str | None, deferred: bool, outcome: _Outcome, clock: Clock | None, help_reply: bool, done: set[str] | frozenset[str]=frozenset(), reads: bool=True, builder: V.Builder | None=None, resolver: Callable[[], Any] | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3211) — An accepted turn's effects, in order, each marked with the turn and its name (``refs.effect``) in the transaction that makes it, then a ``turn_executed`` marker: recovery runs only what is unmarked (``done``), so an interrupted action resumes idempotently (review F9).
- `_record_read(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *, model: str | None, clock: Clock | None, turn_entry: Mapping[str, Any], effect: str, deferred: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3304)
- `_write_plan(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV2, request: ActionRequestV1, *, model: str | None, clock: Clock | None, turn_entry: Mapping[str, Any], effect: str) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3317)
- `_note_detour(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, request: ActionRequestV1, *, turn_entry: Mapping[str, Any] | None, effect: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3333) — ``note_detour`` (§11.7): the hypothesis in the turn's payload (a ``note_detour`` entry, marked as the turn's effect) and one ``detour`` episode row, its own savepoint (a refused row rolls back alone, with a warning).
- `_serve_probe(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, request: ActionRequestV1, *, turn_entry: Mapping[str, Any] | None, effect: str, model: str | None, outcome: '_Outcome', clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3358) — ``serve_probe`` (§11.3): its ledger entry, the ``lesson_probe_correct`` receipt (before any serve), FG1's generation job and the probe's episode row, in one transaction marked as the turn's effect.
- `_learner_turn(state: LessonState, ref: str | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3381) — The learner's turn a transcript ``ref`` (``t<seq>``) names, or None.
- `_gap_problem(state: LessonState, index: int, request: ActionRequestV1) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3390)
- `_gap_learning_object(state: LessonState, learner: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3400) — The LO a gap is about: the check's, when the learner's words answered one; else the lesson's first topic.
- `_propose_gap(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *, turn_entry: Mapping[str, Any] | None, effect: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3417) — ``propose_gap`` (§11.7): the learner's words to the text-gap pipeline with ``source_kind = 'lesson'`` (its ``propose_gap`` entry is the source; the pipeline reads the learner's turn it names, the teacher's words as the context model's reading) and one ``gap`` episode row.
- `_plan_episodes(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, outline: Sequence[Mapping[str, Any]], previous: Sequence[Mapping[str, Any]] | None, *, version: int, entry: Mapping[str, Any], model: str | None, turn_entry: Mapping[str, Any] | None, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3446) — A stored plan's TE2-log rows: a ``lesson_node_held`` forecast receipt per node with ``p_held`` (§11.3; each receipt its own savepoint, so a refused one leaves its siblings: Codex review F2), and an ``unlogged`` detour when it inserts a node before ones the previous plan had and…
- `_visual(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, *, builder: V.Builder | None, outcome: _Outcome, clock: Clock | None, turn_entry: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3481) — Reader RW5d P4b: build the turn's visual and record it.
- `_figure_entry(vault: Any, repository: Any, record: Mapping[str, Any], *, writes: bool=True) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3535) — A lesson figure as the feed shows it (Reader RW5d P4b): its view NOW, with no predictions.
- `_pose_check(vault: Any, repository: Any, state: LessonState, check: CheckV1, *, outcome: _Outcome, clock: Clock | None, turn_entry: Mapping[str, Any] | None=None, outline: Sequence[Mapping[str, Any]] | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3549)
- `_read_action(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *, model: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3572)
- `_forecast(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *, model: str | None, clock: Clock | None, turn_entry: Mapping[str, Any] | None=None, effect: str='forecast') -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3582)
- `_close(vault: Any, repository: Any, state: LessonState, *, reason: str, recap: str | None, clock: Clock | None, outcome: _Outcome, turn_entry: Mapping[str, Any] | None=None, effect: str='close') -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3671) — Close the lesson: commit the delayed checks, write the receipt, close the row and append the close entry in one transaction (§7 step 7; review F9: never a closed row without its close entry).
- `_inputs_at_close(repository: Any, state: LessonState, closed: Mapping[str, Any], *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3748) — LS3 (§5.3, ``close``), in the close's transaction: a Close's (or a Continue's) own input is ``done`` naming the close row; every other pending input of the lesson is ``returned`` ``lesson_closed``, its words kept (the saved answer's request was journaled just before, with its un…
- `_reread_ledger(repository: Any, state: LessonState) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3766) — Refresh every part of ``state`` that is rebuilt from the ledger (the lesson row, brief and book, turns, checks, plans, partial receipts, the open check and prediction, forecasts, what landed or waits) from the ledger as it stands now, on the caller's connection (inside its trans…
- `_with_taught_again(state: LessonState, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3779) — TE8a: the partial receipts' entries as the close re-lists them, each with the fact ``taught_again_after_commitment``: how many of the lesson's own inline checks on the check's topic came after the sitting that committed it (a covariate for later analysis of the check's outcome;…
- `_check_items(rows: Sequence[Mapping[str, Any]]) -> tuple[dict[str, list[str]], dict[str, str]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3807) — The lesson's check items by LO, and per node the cold item its latest answered check weighed its mass against (its retention forecast's).
- `_close_delayed_checks(vault: Any, repository: Any, state: LessonState, data: Mapping[str, Any], *, clock: Clock | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3821) — The close's delayed checks as the lesson view lists them.
- `_delayed_screen(vault: Any, state: LessonState, recap: str | None, shown_items: Sequence[str]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3854) — TE6: what a generated delayed check is screened against (``teacher.displays.screen_inputs``).
- `_draw_for(vault: Any, repository: Any, state: LessonState) -> Any` ([source](../../../../../../src/learnloop/teacher/service.py), line 3861) — TE6: each landed node's vault-or-generated draw for the close: the one its landing committed, else (a node landed at the close, by a right check) the draw on the close's vault pick.
- `_close_te2(vault: Any, repository: Any, state: LessonState, *, closed_at: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 3883) — At a TE2 lesson's close: every unanswered probe retired unused (reason ``lesson_closed``); each gap episode closed with the pipeline's result so far (``resolved`` with its action, else ``lesson_closed`` pending); each added topic's episode closed with its LO's undo state.
- `_created_topic(vault: Any, learning_object_id: str) -> Any` ([source](../../../../../../src/learnloop/teacher/service.py), line 3914) — An added topic's learning object as its file holds it now (its undo may have changed it since the step began): a read of that one file, not of the vault.
- `_receipt_te2_fields(repository: Any, state: LessonState) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3924) — A TE2 lesson's receipt additions (§8.3): its probes (status, item, attempt, grade, independence, the refusal reason), its filed gaps and the topics it added (``gaps``, ``created_los``); {} for any other lesson.
- `_landed_before(state: Any, node_id: Any) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3955) — The nodes whose retention checks the commitment allocates before ``node_id``'s, as of now (FR3-15): the landed nodes in landing order (``_close``'s), up to this node, or all of them when it has not landed yet (it is then committed after them).
- `_fixed_allocation(state: Any) -> dict[str, str | None]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3965) — TE8a: the nodes the lesson's partial receipts committed, with the vault item each holds in the allocation (``teacher.delayed.held_item``); empty without partial receipts.
- `_lesson_shown(vault: Any, state: LessonState) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3974) — The lesson's own check items and the vault items its displayed text reproduced so far.
- `_taught(state: LessonState) -> list[str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 3988) — What the lesson showed so far, its words and the passages they cited (``teacher.displays.taught``).
- `_lesson_reveals(repository: Any, state: LessonState) -> list[Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4000) — The lesson's reveal rows so far, ``(item, kind, amount)`` in the order they were written.
- `_receipt_exposure(vault: Any, state: LessonState, reveal_rows: Sequence[Any], shown_items: Sequence[str]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4009) — A receipt's ``exposure``: what AD's guard judges the lesson by (the final receipt's, and from TE8a a partial receipt's, as of its session's end).
- `_receipt(vault: Any, repository: Any, state: LessonState, *, reason: str, recap: str | None, delayed_checks: Sequence[Mapping[str, Any]], warnings: Sequence[str], landed: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]], usage: Mapping[str, int], shown_items: Sequence[str]=(), closed_at: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4025) — ``LessonReceiptV1`` (§8.3).
- `_passage_readings(book: SourceBook) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4107) — ``exposure.readings``: ``{alias, extraction_id, span_id}`` per delivered passage, in alias order (no text).
- `_receipt_identities(vault: Any, state: LessonState, item_ids: Sequence[Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4114) — ``{"identities": ...}`` for the receipt's exposure (landing ruling R1): the union of the identities frozen on each displayed record when it was shown (:data:`EXPOSURE_KEY`: an accepted turn, a shown figure, a served probe's question) and the close's own (the recap; every item th…
- `_receipt_episode_fields(vault: Any, repository: Any, state: LessonState, *, closed_at: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4144) — §8.3's ``episodes`` (the lesson's episode ids by kind) and ``minutes`` (active and elapsed, and their source; never blended), and the ``lesson_node_held`` receipt keys; ``{}`` while ``teacher.episode_log`` is off.
- `_stability_inputs(repository: Any, landed: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]], state: LessonState) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4165) — Per landed node, the liquid-stability inputs ``u`` (§8.3; logged before the family activates).
- `_unmarked(text: Any) -> Any` ([source](../../../../../../src/learnloop/teacher/service.py), line 4212) — Saved teacher words as the screen shows them, without the passage markers (the ledger keeps them).
- `class _DisplayScreen` ([source](../../../../../../src/learnloop/teacher/service.py), line 4218) — Today's protection over a lesson's saved words as the screen shows them: a string that quotes a question kept for an exam or held out (``quotes_reserved``, the one predicate) or cites a delivered passage that is no longer teachable is replaced in plain words.
- `_plan_positions(state: LessonState) -> list[tuple[Mapping[str, Any], str]]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4289) — The latest plan's nodes, each ``current`` (its check is open), ``visited`` (checked or landed, or before a node that is) or ``upcoming``: where the lesson is, never what the learner has finished.
- `_unassessed_note(data: Mapping[str, Any]) -> dict[str, str]` ([source](../../../../../../src/learnloop/teacher/service.py), line 4479)
- `_te2_feed_entry(vault: Any, action: str, data: Mapping[str, Any], *, answered: set[str], closed: bool) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/service.py), line 4483) — A TE2 turn as the feed shows it, in place (the question as the item states it: nothing is generated again).
- `_view_te2(vault: Any, repository: Any, state: LessonState, out: dict[str, Any], *, clock: Clock | None, writes: bool=True) -> None` ([source](../../../../../../src/learnloop/teacher/service.py), line 4510) — A TE2 lesson's view additions: the probe card (*Preparing a question on this…* with *Teach it anyway*, or the open question, served now through FG1's first-serve claim: the question only, never its key), its results in the feed, and the topics the lesson added.
- `_partial_owed(repository: Any, lesson_id: str) -> bool` ([source](../../../../../../src/learnloop/teacher/service.py), line 4547) — Whether a partial receipt would record something now (a node landed that none recorded), read without a write transaction; the receipt reads it again under its own.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/figures/prefetch|learnloop.figures.prefetch]] — imports `load_state`; statically calls `load_state`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `lessons_active`; statically calls `lessons_active`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `module`; statically calls `Clients`, `input_state`, `lessons_active`, `open_lesson`, `open_lessons`, `require_active`, `retry_kind`, `take_turn`, `view_lesson`, `whereabouts`, `working_lesson`
- [[Reference/Modules/learnloop_sidecar/lesson_boundaries|learnloop_sidecar.lesson_boundaries]] — imports `module`; statically calls `partial_receipts_at`

### Repository tooling consumers

- [scripts/reveal_stored_collect.py](../../../../../../scripts/reveal_stored_collect.py); calls `_displayed`, `_stored_turn`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInterrupted`, `AIInvalidOutput`, `AIOutputTruncated`, `AIProviderUnavailable`, `AITurnTimeout`, `ResultNotSaved`; calls `AIInterrupted`, `AIInvalidOutput`, `AITurnTimeout`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `ModelCheckpoint`, `active_request_gate`, `content_key`, `gate_model_requests`, `generation_ceiling`; calls `ModelCheckpoint`, `active_request_gate`, `content_key`, `gate_model_requests`, `generation_ceiling`
- [[Reference/Modules/learnloop/ai/output_budget|learnloop.ai.output_budget]] — imports `output_budget`; calls `output_budget`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `MeteredRequestGate`, `SpendLimitExceeded`, `is_subscription_transport`; calls `SpendLimitExceeded`, `is_subscription_transport`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `ContractFailure`, `ContractRejected`, `Predicate`, `RecoveryAllowance`, `checked_structured_call`; calls `Predicate`, `RecoveryAllowance`, `checked_structured_call`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `execute_structured_operation`, `render_structured_prompt`; calls `execute_structured_operation`, `render_structured_prompt`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `open_lessons_on`; calls `open_lessons_on`
- [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]] — imports `module`; calls `at_lesson_check`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `FrozenClock`, `parse_utc`, `utc_now_iso`; calls `FrozenClock`, `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/help_assists|learnloop.db.stores.help_assists]] — imports `insert_assist`; calls `insert_assist`
- [[Reference/Modules/learnloop/db/stores/lesson_inputs|learnloop.db.stores.lesson_inputs]] — imports `module`; calls `get`, `pending_of_lesson`, `tables_present`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `append_turn`, `checks`, `close_lesson`, `episode_tables_present`, `episodes`, `insert_lesson`, `insert_partial_receipt`, `insert_plan`, `insert_receipt`, `lesson`, `next_seq`, `partial_receipts`, `plans`, `turns`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `capture_window`, `delete_checkpoint`; calls `capture_window`, `delete_checkpoint`
- [[Reference/Modules/learnloop/db/stores/router_suggestions|learnloop.db.stores.router_suggestions]] — imports `module`; calls `lesson_exists`, `release_for`, `response_for`, `tables_present`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/jobs|learnloop.diagnosis.text_gaps.jobs]] — imports `enqueue_lesson_gap`, `pipeline_enabled`; calls `enqueue_lesson_gap`, `pipeline_enabled`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/learner/lesson_weight|learnloop.learner.lesson_weight]] — imports `predicted_success`, `replay_state`, `tables_through`, `write_state`; calls `predicted_success`, `replay_state`, `tables_through`, `write_state`
- [[Reference/Modules/learnloop/refusal_records|learnloop.refusal_records]] — imports `module`; calls `lesson_budget_record`, `write`
- [[Reference/Modules/learnloop/scheduling/forecast_receipts|learnloop.scheduling.forecast_receipts]] — imports `ForecastReceipt`, `LESSON_CHECK_ATTEMPT`, `LESSON_COLD_OUTCOME`, `record_receipts`; calls `ForecastReceipt`, `record_receipts`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; calls `lifecycle`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop/source_retrieval/display_accounting|learnloop.source_retrieval.display_accounting]] — imports `record_lesson_display`; calls `record_lesson_display`
- [[Reference/Modules/learnloop/source_retrieval/section_coverage|learnloop.source_retrieval.section_coverage]] — imports `CoverageError`, `Library`; calls `Library`
- [[Reference/Modules/learnloop/teacher/actions|learnloop.teacher.actions]] — imports `caller_for`, `module`, `resolve_offer`; calls `caller_for`, `resolve_offer`, `run_read`
- [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]] — imports `module`; calls `Receipts`, `at_boundary`, `drain`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `LessonRefused`, `SourceBook`, `build_brief`, `lo_prediction`, `passage_teachable`, `protection_state`, `resolve_goal`, `revoke_unteachable`; calls `build_brief`, `lo_prediction`, `passage_teachable`, `protection_state`, `resolve_goal`, `revoke_unteachable`
- [[Reference/Modules/learnloop/teacher/carried|learnloop.teacher.carried]] — imports `module`; calls `in_brief`, `instructions`, `prompt_version`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; calls `check_mass`, `cold_reference`, `grade_answer`, `lesson_item`, `mint_check_item`, `prepare_check_attempt`, `record_answered_check`, `withdraw_check`
- [[Reference/Modules/learnloop/teacher/compaction|learnloop.teacher.compaction]] — imports `module`; calls `Projection`, `context_limit`, `decision`, `forecast`, `latest`, `recent_start`, `record_requests`, `summarize`
- [[Reference/Modules/learnloop/teacher/contracts|learnloop.teacher.contracts]] — imports `ActionRequestV1`, `Capabilities`, `CheckV1`, `CreateGoalLo`, `READ_ACTIONS`, `RECEIPT_VERSION`, `TURN_VERSION`, `TeacherTurnV1`, `TeacherTurnV2`, `capabilities`, `lesson_capabilities`, `parse_turn`; calls `ActionRequestV1`, `CreateGoalLo`, `capabilities`, `lesson_capabilities`, `parse_turn`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `module`; calls `commit_checks`, `held_item`, `shown_vault_items`
- [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]] — imports `module`; calls `drain_due`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; calls `at_close`, `check_of`, `checks`, `commit_at_landing`, `exposure_of`, `on`, `source_draw`
- [[Reference/Modules/learnloop/teacher/diagnosed_sources|learnloop.teacher.diagnosed_sources]] — imports `module`; calls `book`, `consumed_preference`, `displayed_texts`, `minted`, `screen_inputs`, `stored_turn`, `taught`, `turn_texts`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `module`
- [[Reference/Modules/learnloop/teacher/doctrines|learnloop.teacher.doctrines]] — imports `DOCTRINE_VERSION`, `doctrine_identity`, `doctrine_text`; calls `doctrine_identity`, `doctrine_text`
- [[Reference/Modules/learnloop/teacher/episodes|learnloop.teacher.episodes]] — imports `module`; calls `close_episodes`, `close_one`, `doctrine_family`, `has_table`, `inserted_nodes`, `instructions`, `lesson_minutes`, `logged_fields`, `node_held_receipts`, `node_known`, `node_lo`, `on`, `open_episode`, `outline_lo`, `prompt_version`, `receipt_episodes`, `turn_model`
- [[Reference/Modules/learnloop/teacher/exposure|learnloop.teacher.exposure]] — imports `module`
- [[Reference/Modules/learnloop/teacher/from_check|learnloop.teacher.from_check]] — imports `from_check`; calls `from_check`
- [[Reference/Modules/learnloop/teacher/guards|learnloop.teacher.guards]] — imports `module`; calls `GuardVerdict`, `check_all`, `cited_aliases`, `key_guard`, `key_sets`, `lesson_keys`, `open_check_guard`, `quotes_reserved`, `reserved_book`, `reserved_guard`, `screen_context`, `shown_feedback`, `solution_overlap`
- [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]] — imports `module`; calls `admit`, `answer`, `find`, `missing_binding`, `refusal`, `resolve_other`, `reused_or_terminal`, `split`, `submission_key`
- [[Reference/Modules/learnloop/teacher/inventory|learnloop.teacher.inventory]] — imports `module`; calls `add_item`, `admit`, `at_boundary`, `learning_object_file`, `pinned`, `retained_items`, `with_learning_objects`
- [[Reference/Modules/learnloop/teacher/notes|learnloop.teacher.notes]] — imports `notes_still_deliverable`, `your_notes`
- [[Reference/Modules/learnloop/teacher/open_lessons|learnloop.teacher.open_lessons]] — imports `lesson_on`, `module`; calls `last_activity`, `lesson_on`, `may_write`
- [[Reference/Modules/learnloop/teacher/paid_work|learnloop.teacher.paid_work]] — imports `module`; calls `answer_work`, `continue_note`, `input_work`, `lesson_action`, `opening_work`, `turn_capture`, `turn_work`, `working_on`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; calls `contract_problem`, `finish_recorded`, `logged_fields`, `open_probe`, `probes`, `reconcile_lock_failures`, `record_answer`, `request`, `retire`, `serve`, `serving_held`, `transcript_entry`, `unanswered`
- [[Reference/Modules/learnloop/teacher/step_lock|learnloop.teacher.step_lock]] — imports `module`; calls `acquire`, `acquire_admitted`, `running_step`
- [[Reference/Modules/learnloop/teacher/te2|learnloop.teacher.te2]] — imports `module`; calls `doctrine_family`, `instructions`, `learner_ref`, `lesson_te2`, `on`, `prompt_version`, `stored_turn`, `turn_model`
- [[Reference/Modules/learnloop/teacher/topics|learnloop.teacher.topics]] — imports `module`; calls `create_offered_topic`, `offer_decision`, `offer_text`, `plan_open`, `proposal_text`
- [[Reference/Modules/learnloop/teacher/visuals|learnloop.teacher.visuals]] — imports `module`; calls `active`, `build`, `contract_problem`, `figure_row`, `figure_text`, `instructions`, `lesson_view`, `not_built_for_protection`, `on`, `prompt_version`, `resolve`, `summary`, `turn_model`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `answer_leak_overlap`, `span_answer_overlap`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_learning_object_file`; calls `load_learning_object_file`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `hashlib`, `json`, `logging`, `pathlib`, `re`, `time`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/figures/prefetch|learnloop.figures.prefetch]], [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]], [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]], [[Reference/Modules/learnloop_sidecar/lesson_boundaries|learnloop_sidecar.lesson_boundaries]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/display_accounting_helpers.py](../../../../../../tests/display_accounting_helpers.py) — direct import
- [tests/figures_prefetch_review_fixes_helpers.py](../../../../../../tests/figures_prefetch_review_fixes_helpers.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/lesson_steps_ls3_helpers.py](../../../../../../tests/lesson_steps_ls3_helpers.py) — direct import
- [tests/lesson_steps_ls4_helpers.py](../../../../../../tests/lesson_steps_ls4_helpers.py) — direct import
- [tests/lesson_steps_ls6a_helpers.py](../../../../../../tests/lesson_steps_ls6a_helpers.py) — direct import
- [tests/lesson_steps_ls6b_helpers.py](../../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/live_dialogue_contract_helpers.py](../../../../../../tests/live_dialogue_contract_helpers.py) — direct import
- [tests/reader_rw5d_p4b_teacher_visuals_helpers.py](../../../../../../tests/reader_rw5d_p4b_teacher_visuals_helpers.py) — direct import
- [tests/teacher_fakes.py](../../../../../../tests/teacher_fakes.py) — direct import
- [tests/teacher_te1_lesson_helpers.py](../../../../../../tests/teacher_te1_lesson_helpers.py) — direct import
- [tests/teacher_te1_review_fixes_helpers.py](../../../../../../tests/teacher_te1_review_fixes_helpers.py) — direct import
- [tests/teacher_te2_probes_helpers.py](../../../../../../tests/teacher_te2_probes_helpers.py) — direct import
- [tests/teacher_te2log_receipt_helpers.py](../../../../../../tests/teacher_te2log_receipt_helpers.py) — direct import
- [tests/teacher_te8a_helpers.py](../../../../../../tests/teacher_te8a_helpers.py) — direct import
- [tests/test_data_capture_a6_delayed_pick.py](../../../../../../tests/test_data_capture_a6_delayed_pick.py) — direct import
  - `test_a_nodes_forecast_is_allocated_after_the_nodes_landed_before_it`
- [tests/test_figure_build_golden.py](../../../../../../tests/test_figure_build_golden.py) — direct import
- [tests/test_figures_prefetch.py](../../../../../../tests/test_figures_prefetch.py) — direct import
  - `test_lesson_trigger_builds_the_planned_visuals_of_nodes_not_yet_reached`
- [tests/test_figures_prefetch_review_fixes.py](../../../../../../tests/test_figures_prefetch_review_fixes.py) — direct import
  - `test_f8_a_te1_lesson_plan_has_no_planned_visual_so_nothing_is_prebuilt`
  - `test_r5_a_planned_visual_is_prebuilt_and_the_lesson_step_reuses_it_with_no_author_call`
  - `test_r5_a_planned_visual_on_a_held_out_passage_is_not_a_candidate`
- [tests/test_followups_batch5_lesson.py](../../../../../../tests/test_followups_batch5_lesson.py) — direct import
  - `test_c_a_step_of_a_saved_lesson_whose_route_is_down_says_it_is_saved`
  - `test_c_an_opening_whose_teacher_call_fails_after_the_save_says_it_is_saved_and_carries_its_id`
  - `test_d_resume_after_a_help_action_with_a_read_follow_up_makes_no_call`
  - `test_e_the_figures_daily_budget_refusing_a_visual_leaves_the_lesson_open`
  - `test_e_the_lesson_envelope_refusing_a_visual_still_closes_the_lesson_with_budget`
- [tests/test_followups_batch5_recap_dependencies.py](../../../../../../tests/test_followups_batch5_recap_dependencies.py) — direct import
  - `test_f1_a_recap_inherited_through_last_lessons_is_left_out_with_its_source`
  - `test_f1_the_inherited_recap_stays_while_its_source_is_teachable`
  - `test_f2_a_recap_after_a_your_notes_header_is_left_out_too`
  - `test_f2_a_recap_after_read_note_is_left_out_once_only_the_note_s_source_is_protected`
  - `test_f2_the_recap_stays_when_protection_moved_elsewhere`
- [tests/test_followups_batch5_recap_protection.py](../../../../../../tests/test_followups_batch5_recap_protection.py) — direct import
  - `test_an_item_the_earlier_lesson_was_shown_now_reserved_for_an_exam_drops_its_recap`
- [tests/test_followups_batch6_review_fixes.py](../../../../../../tests/test_followups_batch6_review_fixes.py) — direct import
  - `test_f3_the_cli_labels_the_r_cold_comparison_with_observed_cold_outcomes`
- [tests/test_followups_batch6_router_report.py](../../../../../../tests/test_followups_batch6_router_report.py) — direct import
  - `test_router_report_prints_the_split_from_the_ledgers_read_only`
- [tests/test_followups_batch7_prefetch_capped_resume.py](../../../../../../tests/test_followups_batch7_prefetch_capped_resume.py) — direct import
  - `test_a_resumed_planned_visual_is_the_lesson_steps_own_request`
- [tests/test_followups_nov2_figure_provenance.py](../../../../../../tests/test_followups_nov2_figure_provenance.py) — direct import
  - `test_a_lesson_figure_keeps_its_record_and_is_rechecked_by_its_learner_inputs`
- [tests/test_ih7_lesson_sources_follow_diagnosis.py](../../../../../../tests/test_ih7_lesson_sources_follow_diagnosis.py) — direct import
  - `test_a_lesson_the_learner_started_is_unchanged`
  - `test_a_reader_selection_or_a_typed_topic_ignores_a_preference`
  - `test_a_request_not_on_record_consumes_nothing`
  - `test_a_request_opens_one_lesson_and_a_second_opening_is_ignored_and_recorded`
  - `test_over_budget_the_added_section_falls_to_the_outline_and_the_linked_one_stays_whole`
  - `test_switch_off_and_below_the_tag_a_learner_asked_lesson_is_byte_identical`
  - `test_the_learner_asked_lesson_keeps_its_record_in_the_open_turn`
- [tests/test_ih_lesson_candidate_after_cold_miss.py](../../../../../../tests/test_ih_lesson_candidate_after_cold_miss.py) — direct import
  - `test_only_a_miss_since_the_last_lesson_counts`
- [tests/test_lesson_answer_turns.py](../../../../../../tests/test_lesson_answer_turns.py) — direct import
  - `test_a_budget_refused_check_answer_is_saved_unassessed_with_the_close`
  - `test_a_lesson_check_answer_turn_commits_with_its_grade`
  - `test_a_lesson_probe_answer_turn_commits_with_its_grade`
  - `test_a_retry_of_a_stranded_check_answer_turn_appends_no_second`
- [tests/test_lesson_close_keeps_saved_answer.py](../../../../../../tests/test_lesson_close_keeps_saved_answer.py) — direct import
  - `test_a_saved_probe_answer_is_kept_unassessed_and_the_probe_retires_as_with_the_budget_close`
  - `test_close_it_keeps_a_saved_ungraded_check_answer_unassessed`
  - `test_stop_keeps_a_saved_probe_answer`
  - `test_the_answer_is_kept_once`
- [tests/test_lesson_grade_forecast.py](../../../../../../tests/test_lesson_grade_forecast.py) — direct import
  - `test_lesson_forecast_is_prepared_once_outside_the_writer`
  - `test_withdrawal_during_preparation_discards_the_losing_grade`
- [tests/test_lesson_list_positions.py](../../../../../../tests/test_lesson_list_positions.py) — direct import
  - `test_a_choice_keeps_its_markers_as_its_value_so_the_answer_and_the_graders_input_are_unchanged`
  - `test_a_finished_lesson_lists_its_later_checks_as_its_close_card_reads_them`
  - `test_a_lesson_before_its_plan_has_no_step`
  - `test_a_step_taught_by_a_reply_counts_as_reached_once_a_later_step_is_checked`
  - `test_the_teachers_source_markers_are_not_shown_on_the_screen`
- [tests/test_lesson_paid_grade_recovery.py](../../../../../../tests/test_lesson_paid_grade_recovery.py) — direct import
  - `test_a_lesson_check_retried_after_its_recording_failed_records_the_paid_grade_at_the_retry`
  - `test_a_lesson_probe_retried_after_its_recording_failed_records_the_paid_grade_at_the_retry`
- [tests/test_lesson_steps_ls1.py](../../../../../../tests/test_lesson_steps_ls1.py) — direct import
  - `test_ls1_2_a_failure_while_replacing_a_saved_answer_keeps_the_old_one`
  - `test_ls1_3_an_answer_saved_by_another_process_during_the_recap_is_kept_unassessed`
  - `test_ls1_4_a_busy_usage_append_raises_the_teachers_failure`
- [tests/test_lesson_steps_ls2.py](../../../../../../tests/test_lesson_steps_ls2.py) — direct import
  - `test_ls2_1_two_sidecars_resuming_one_pending_turn_send_one_request`
  - `test_ls2_3_a_read_only_view_never_verifies_an_old_sketch_again_and_the_next_holder_does_once`
  - `test_ls2_3_a_view_while_another_process_holds_the_lock_writes_nothing_and_the_next_holder_writes_once`
  - `test_ls2_4_a_probe_generated_while_a_step_runs_commits_after_the_step_once`
  - `test_ls2_7_an_unopenable_lock_file_refuses_writers_and_held_requests`
- [tests/test_lesson_steps_ls2_census.py](../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_outbox_write_happens_while_the_lesson_lock_is_held`
  - `test_ls2_8_every_outbox_write_of_probe_answers_teach_anyway_and_topic_commands_holds_the_lock`
- [tests/test_lesson_steps_ls3.py](../../../../../../tests/test_lesson_steps_ls3.py) — direct import
  - `test_ls3_1_the_input_is_in_the_outbox_before_any_model_request_of_its_action`
  - `test_ls3_3_another_input_under_the_same_id_is_request_reused_and_writes_nothing`
  - `test_ls3_4_a_reply_based_on_an_old_revision_is_returned_stale_revision`
  - `test_ls3_4_an_answer_to_p1_from_a_second_window_after_p2_opened_is_returned_stale_prediction`
  - `test_ls3_6_an_opening_killed_during_its_resolution_is_listed_vault_wide_and_resent_under_its_id`
  - `test_ls3_7_a_journaled_replacement_releases_the_words_it_replaces_and_a_returned_one_does_not`
  - `test_ls3_7_discarding_a_pending_input_returns_it_without_words`
  - `test_ls3_7_returned_words_survive_a_crash_and_reads_and_are_released_only_by_a_discard`
  - `test_ls3_8_a_budget_close_journals_the_answer_it_keeps_in_the_same_transaction`
  - `test_ls3_8_the_three_resolutions_commit_with_the_close_or_not_at_all`
- [tests/test_lesson_steps_ls3_bindings.py](../../../../../../tests/test_lesson_steps_ls3_bindings.py) — direct import
  - `test_a_call_without_an_id_that_sends_a_saved_answer_again_journals_the_request_that_saved_it`
  - `test_a_probe_answer_with_another_confidence_is_returned`
  - `test_a_protection_close_keeps_a_saved_probe_answer_with_no_attempt_grade_or_evidence`
  - `test_a_resend_of_an_unbound_prediction_can_never_attach_to_a_newer_one`
  - `test_a_teacher_close_keeps_an_earlier_saved_answer_unassessed_and_journals_its_request`
  - `test_an_answer_with_the_same_text_but_other_thinking_is_returned_with_its_words_never_settled`
  - `test_an_input_under_a_request_id_without_its_binding_is_refused_and_nothing_is_written`
  - `test_discarding_a_pending_answer_drops_its_saved_submission_only_while_it_is_still_that_requests`
  - `test_replaces_naming_another_lessons_input_is_refused_and_its_words_are_kept`
  - `test_replaces_naming_another_question_or_a_used_input_is_refused`
  - `test_the_replacement_relationship_is_part_of_the_requests_identity`
- [tests/test_lesson_steps_ls3_table.py](../../../../../../tests/test_lesson_steps_ls3_table.py) — direct import
  - `test_ls3_2_a_check_whose_grading_failed_stays_pending_with_its_submission_and_the_same_id_journals_it`
  - `test_ls3_2_a_continue_whose_teacher_is_down_stays_pending_text_free`
  - `test_ls3_2_a_crash_at_the_named_rows_commit`
  - `test_ls3_2_a_probe_answer_whose_grading_failed_stays_pending`
  - `test_ls3_2_an_add_whose_resolver_is_down_stays_pending`
  - `test_ls3_2_an_opening_whose_route_is_down_stays_pending_and_opens_under_its_minted_id`
- [tests/test_lesson_steps_ls4.py](../../../../../../tests/test_lesson_steps_ls4.py) — direct import
  - `test_ls4_1_a_busy_capture_is_retried_within_its_window_and_only_then_reported_unsaved`
  - `test_ls4_2_the_fences_refusal_rolls_back_the_receipt_and_the_capture_together`
  - `test_ls4_5_a_capture_failure_during_stop_leaves_the_lesson_open_and_the_error_typed`
  - `test_ls4_5_a_grade_whose_capture_fails_is_not_reported_as_grading_unavailable`
  - `test_ls4_6_a_started_receipt_makes_its_unresolved_work_unknown_until_continue_resolves_it`
  - `test_ls4_6_a_transport_failure_reads_may_be_paid_again_and_later_steps_resolve_unknown_work`
  - `test_ls4_6_the_note_is_read_only_and_absent_while_a_step_holds_the_lock`
  - `test_ls4_7_a_result_captured_before_an_activation_is_reused_after_it`
  - `test_ls4_7_a_result_returning_after_an_activation_is_refused_at_capture_and_leaves_the_work_unknown`
  - `test_ls4_8_an_opening_killed_in_its_first_request_has_its_receipt_linked_to_the_minted_lesson`
  - `test_ls4_a_command_written_before_its_offer_existed_is_not_settled_by_the_same_words_later`
  - `test_ls4_a_fence_refusal_whose_retry_advice_cannot_be_read_keeps_its_input_state`
  - `test_ls4_a_process_killed_between_capture_and_publication_is_resumed_without_a_second_request`
  - `test_ls4_a_schema_repairs_answer_is_captured_with_its_operation`
  - `test_ls4_characterization_a_capture_that_tips_the_compaction_forecast_is_bought_again`
  - `test_ls4_characterization_a_corrections_captured_answer_is_bought_again_by_continue`
  - `test_ls4_each_sqlite_wait_of_a_capture_is_capped_by_what_remains_of_its_window`
- [tests/test_lesson_steps_ls4_faults.py](../../../../../../tests/test_lesson_steps_ls4_faults.py) — direct import
  - `test_ls4_3_no_teacher_or_grader_receipt_completes_without_its_envelope_under_a_fault_at_every_write`
- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
  - `test_ls5_1_a_reserved_question_published_while_the_grader_waits_suppresses_the_feedback_quoting_it`
  - `test_ls5_1_an_item_published_while_the_check_grader_waits_is_accounted_by_the_feedback_stating_its_answer`
  - `test_ls5_4_a_writing_views_first_serve_accounts_another_processs_item_written_before_it`
  - `test_ls5_6_every_boundary_reads_a_view_refreshed_on_its_own_path_after_the_last_answer`
  - `test_ls5_7_an_answer_is_graded_and_applied_against_the_item_as_it_was_when_grading_began`
  - `test_ls5_7_an_item_file_that_keeps_changing_refuses_the_admission_with_nothing_written`
  - `test_ls5_8_a_candidate_deleted_before_a_desktop_partial_receipt_is_not_committed`
  - `test_ls5_8_a_pending_inputs_retry_refused_unsettled_stays_pending_and_its_discard_releases_it`
  - `test_ls5_8_a_retained_revision_is_accounted_by_a_later_display`
  - `test_ls5_9_a_step_that_completes_a_topic_mints_a_check_and_closes_never_reloads_the_vault`
- [tests/test_lesson_steps_ls6a_census.py](../../../../../../tests/test_lesson_steps_ls6a_census.py) — direct import
  - `test_a_lessons_own_answer_from_a_second_window_while_a_step_runs_is_lesson_busy`
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_a_drain_whose_marks_change_no_row_writes_nothing`
  - `test_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt`
- [tests/test_lesson_steps_ls6a_drain.py](../../../../../../tests/test_lesson_steps_ls6a_drain.py) — direct import
  - `test_another_lessons_admission_drains_the_check`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_lesson_whose_receipt_keeps_failing_keeps_its_debt_while_the_others_receipts_commit`
  - `test_a_receipt_that_fails_after_the_claim_leaves_the_debt_outstanding`
  - `test_a_view_falls_back_to_the_read_only_view_at_once_while_the_admission_is_held`
  - `test_another_lessons_check_on_the_learning_object_is_the_re_teaching_it_names`
- [tests/test_lesson_weight_facts.py](../../../../../../tests/test_lesson_weight_facts.py) — direct import
  - `test_a_check_is_stamped_under_the_writer_lock`
- [tests/test_lessons_teach_me_and_reason.py](../../../../../../tests/test_lessons_teach_me_and_reason.py) — direct import
  - `test_teach_me_this_opens_the_lesson_and_writes_no_router_row`
- [tests/test_live_dialogue_contract_baseline.py](../../../../../../tests/test_live_dialogue_contract_baseline.py) — direct import
  - `test_initial_deadline_and_cancellation`
- [tests/test_notebook_lessons.py](../../../../../../tests/test_notebook_lessons.py) — direct import
- [tests/test_reader_rd10_fix_sweep.py](../../../../../../tests/test_reader_rd10_fix_sweep.py) — direct import
  - `test_a_lesson_on_a_topic_whose_check_is_due_names_nothing_in_its_tab`
- [tests/test_reader_rd9a_fix.py](../../../../../../tests/test_reader_rd9a_fix.py) — direct import
  - `test_a_quick_question_is_never_served_or_answered_in_a_desk_window`
- [tests/test_reader_rd9a_lesson_windows.py](../../../../../../tests/test_reader_rd9a_lesson_windows.py) — direct import
  - `test_lesson_list_names_each_lesson_with_its_additions_pad`
  - `test_review_replays_a_finished_lesson_with_no_model_call_and_no_write`
- [tests/test_reader_rw5d_p4b_teacher_visuals.py](../../../../../../tests/test_reader_rw5d_p4b_teacher_visuals.py) — direct import
  - `test_a_lesson_figure_never_spawns_a_rich_job`
  - `test_a_planned_visual_is_the_identical_request_and_hits_the_same_figure`
  - `test_a_shown_figure_held_out_since_is_no_longer_shown`
  - `test_a_shown_figures_words_count_as_the_lessons_displayed_text`
  - `test_a_visual_turn_builds_a_teacher_figure_shown_inline_with_its_predictions_suppressed`
  - `test_held_out_inputs_are_refused_before_any_call`
  - `test_lesson_turn_builds_the_visual_through_the_figure_service`
  - `test_lesson_view_never_builds_a_pending_figure`
  - `test_review_f1_a_recovered_visual_is_never_built_after_protection_changed`
  - `test_review_f1_a_visual_after_protection_changed_mid_action_is_not_built`
  - `test_review_f2_a_suppressed_prediction_is_never_counted_as_shown`
  - `test_review_f3_a_visuals_lesson_forecasts_under_its_own_family`
  - `test_review_f4_a_budget_refusal_while_recovering_a_visual_closes_the_lesson`
  - `test_switching_visuals_off_hides_a_lessons_figures_and_stops_a_pending_one`
  - `test_the_figure_never_reaches_the_grader_and_is_never_a_help_row`
- [tests/test_te3a_lesson_opportunity.py](../../../../../../tests/test_te3a_lesson_opportunity.py) — direct import
  - `test_codex_f1_the_teachers_close_records_each_delivered_passages_reading`
  - `test_landing_r1_a_probe_lesson_freezes_every_display_and_its_receipt_is_judged_not_failed_closed`
  - `test_landing_r1_an_item_replaced_before_the_close_is_judged_by_the_revision_the_lesson_revealed`
  - `test_landing_r1_the_receipt_unions_frozen_identities_and_a_display_without_them_fails_closed`
- [tests/test_teacher_carried_questions.py](../../../../../../tests/test_teacher_carried_questions.py) — direct import
- [tests/test_teacher_exam_question_guard.py](../../../../../../tests/test_teacher_exam_question_guard.py) — direct import
  - `test_a_lesson_with_no_reserved_text_is_byte_identical_with_the_guard_off`
  - `test_unreadable_protection_fails_closed`
- [tests/test_teacher_from_check.py](../../../../../../tests/test_teacher_from_check.py) — direct import
- [tests/test_teacher_structured_contracts.py](../../../../../../tests/test_teacher_structured_contracts.py) — direct import
  - `test_all_eight_turn_variants_check_inside_receipt`
  - `test_stop_between_blank_and_correction_sends_nothing`
  - `test_three_blanks_close_and_resume_never_resends`
  - `test_two_failed_turns_leave_the_existing_third_slot`
- [tests/test_teacher_te1_curriculum_c4.py](../../../../../../tests/test_teacher_te1_curriculum_c4.py) — direct import
  - `test_a_note_never_reaches_the_grader`
  - `test_the_brief_reads_the_deliverable_its_path_and_the_learners_notes`
  - `test_with_c4_off_the_brief_has_no_deliverable_no_notes_and_read_note_refuses`
- [tests/test_teacher_te1_lesson.py](../../../../../../tests/test_teacher_te1_lesson.py) — direct import
  - `test_a_reader_selection_of_protected_material_is_refused_in_one_line`
  - `test_a_reader_selection_opens_on_its_sections_topics`
  - `test_a_whole_lesson_opens_teaches_checks_and_closes_with_delayed_checks`
  - `test_exam_and_held_out_sentinels_never_reach_the_teacher_or_a_screen`
  - `test_forecasts_are_receipts_with_their_bindings`
  - `test_help_that_gives_the_solution_away_in_a_choice_withdraws_the_check`
  - `test_help_that_gives_the_solution_away_withdraws_the_check_with_no_attempt`
  - `test_help_that_lists_a_multiple_choice_checks_own_options_again_keeps_the_check`
  - `test_read_source_find_sources_find_practice_and_read_history_return_safe_results`
  - `test_switched_off_no_lesson_opens`
  - `test_the_minted_check_item_is_held_to_its_lesson`
  - `test_while_a_check_is_open_its_solution_is_never_shown`
- [tests/test_teacher_te1_review_fixes.py](../../../../../../tests/test_teacher_te1_review_fixes.py) — direct import
  - `test_f10_deferred_read_results_are_kept_until_a_turn_consumes_them`
  - `test_f11_an_opening_failure_carries_the_saved_lesson_and_resume_runs_it`
  - `test_f11_the_sidecar_error_carries_the_lesson_id`
  - `test_f9_an_accepted_check_turn_interrupted_before_its_effects_recovers_on_reload`
  - `test_f9_an_interrupted_turns_reads_run_with_the_next_action_never_in_lesson_view`
  - `test_f9_closing_is_one_transaction_and_an_interrupted_close_recovers`
  - `test_r3_f4_a_lesson_whose_protection_changed_ends_without_another_call`
  - `test_r3_f4_an_item_held_out_after_its_history_was_read_ends_the_lesson`
  - `test_rr_f14_resume_runs_a_read_follow_up_an_outage_interrupted`
  - `test_rr_f15_resume_keeps_the_pending_help_mode`
  - `test_rr_f1_a_reservation_is_durable_before_the_request_and_outlives_a_crash`
  - `test_rr_f1_a_settled_request_replaces_its_reservation`
- [tests/test_teacher_te1_successor.py](../../../../../../tests/test_teacher_te1_successor.py) — direct import
  - `test_a_metered_lesson_turn_needs_its_price_and_cap`
- [tests/test_teacher_te1_weight.py](../../../../../../tests/test_teacher_te1_weight.py) — direct import
- [tests/test_teacher_te1b_landing_r2.py](../../../../../../tests/test_teacher_te1b_landing_r2.py) — direct import
  - `test_an_overnight_reservation_whose_lo_is_gone_is_set_aside_and_the_day_draws`
  - `test_not_now_on_a_pending_card_releases_the_reservation`
  - `test_release_needs_a_pending_lesson`
- [tests/test_teacher_te1b_rereview_fixes.py](../../../../../../tests/test_teacher_te1b_rereview_fixes.py) — direct import
  - `test_a_reserved_lesson_is_dropped_once_teach_me_opened_one_on_it`
  - `test_a_start_left_unopened_overnight_is_offered_the_next_day`
- [tests/test_teacher_te1b_review_fixes.py](../../../../../../tests/test_teacher_te1b_review_fixes.py) — direct import
  - `test_a_provider_failure_before_the_lesson_is_saved_leaves_an_idempotent_open`
  - `test_a_start_interrupted_before_its_lesson_opened_stays_on_the_card`
- [tests/test_teacher_te1b_suggestions.py](../../../../../../tests/test_teacher_te1b_suggestions.py) — direct import
  - `test_a_closed_suggested_lessons_receipt_names_the_decision`
  - `test_responses_move_the_acceptance_model`
  - `test_the_candidate_reasons`
  - `test_the_shell_reads_lessons_and_room_to_learn_as_the_teacher_does`
- [tests/test_teacher_te2_lessons.py](../../../../../../tests/test_teacher_te2_lessons.py) — direct import
  - `test_no_to_every_leftover_teaches_the_rest_and_a_protected_goal_is_refused`
  - `test_on_the_brief_is_v2_and_the_turn_carries_te2s_actions`
  - `test_the_next_lesson_on_the_same_topics_starts_where_the_last_left_off`
  - `test_today_lists_open_lessons_and_close_it_closes_with_no_teacher_call`
  - `test_yes_to_a_leftover_creates_the_topic_with_teacher_goal_v1_and_one_goal_lo_episode`
- [tests/test_teacher_te2_probes.py](../../../../../../tests/test_teacher_te2_probes.py) — direct import
  - `test_a_probe_is_generated_once_served_cold_and_never_again`
  - `test_the_continuation_after_a_refused_question_is_claimed_once_across_views_even_when_it_fails`
- [tests/test_teacher_te2_review_fixes.py](../../../../../../tests/test_teacher_te2_review_fixes.py) — direct import
  - `test_f3_a_fault_after_the_attempt_rolls_everything_back_and_the_answer_can_be_sent_again`
  - `test_f3_a_second_submit_of_an_answered_probe_returns_its_result`
  - `test_f4_resume_after_a_probe_result_whose_teacher_call_never_ran`
  - `test_f4_resume_after_teach_it_anyway_whose_teacher_call_never_ran`
  - `test_f5_a_metered_typed_goal_resolver_is_sent_nothing`
  - `test_f6_today_can_close_a_te1_lesson_left_open_before_te2`
- [tests/test_teacher_te2_sidecar.py](../../../../../../tests/test_teacher_te2_sidecar.py) — direct import
  - `test_lesson_goal_and_open_lessons_through_the_handlers`
- [tests/test_teacher_te2log_activity.py](../../../../../../tests/test_teacher_te2log_activity.py) — direct import
  - `test_an_episodes_minutes_come_from_the_screens_intervals`
- [tests/test_teacher_te2log_episodes.py](../../../../../../tests/test_teacher_te2log_episodes.py) — direct import
  - `test_a_detour_is_one_row_with_item_5s_fields_closed_once_at_its_recheck`
  - `test_a_plan_node_carrying_another_los_reserved_key_is_withheld_by_location`
  - `test_switch_off_keeps_the_lesson_without_the_episode_paragraph`
  - `test_switch_on_offers_the_paragraph_the_schema_and_its_own_forecaster`
  - `test_te1s_forecast_node_is_resolved_and_guarded_with_the_switch_off`
- [tests/test_teacher_te2log_node_held.py](../../../../../../tests/test_teacher_te2log_node_held.py) — direct import
  - `test_each_p_held_is_a_lesson_node_held_forecast_on_its_lo`
- [tests/test_teacher_te2log_report.py](../../../../../../tests/test_teacher_te2log_report.py) — direct import
  - `test_the_pool_weights_trajectory_per_forecaster`
- [tests/test_teacher_te5_compaction.py](../../../../../../tests/test_teacher_te5_compaction.py) — direct import
  - `test_a_correction_receipt_records_its_own_prompt_estimate`
  - `test_a_long_current_reply_after_short_nested_sends_is_forecast`
  - `test_an_accepted_topic_survives_compaction`
  - `test_compacted_correction_records_one_boundary`
  - `test_decision_write_failure_retries_before_any_compacted_send`
  - `test_growth_spread_and_cold_start_are_lesson_local`
  - `test_interrupted_compaction_preserves_evidence_and_replays_receipt`
  - `test_live_boundary_and_predecessor_bytes`
- [tests/test_teacher_te5_contracts.py](../../../../../../tests/test_teacher_te5_contracts.py) — direct import
  - `test_a_lesson_uses_the_capabilities_recorded_at_open`
  - `test_predecessor_prompt_bytes`
  - `test_recovery_keeps_the_predecessors_plan_and_read_payloads`
  - `test_wire_and_union_admit_the_same_inputs`
- [tests/test_teacher_te5_goal_topics.py](../../../../../../tests/test_teacher_te5_goal_topics.py) — direct import
  - `test_consent_rechecks_a_changed_catalog`
  - `test_decline_then_stale_consent_never_creates`
  - `test_guard_precedes_resolver`
  - `test_lookup_consent_replay_and_receipt`
  - `test_pre_offer_schema_and_executor_refuse_new_action`
  - `test_resume_after_yaml_publication_finishes_consent_once`
- [tests/test_teacher_te5_review_evidence.py](../../../../../../tests/test_teacher_te5_review_evidence.py) — direct import
  - `test_a_check_on_a_newly_added_topic_credits_that_topic`
  - `test_a_forecast_carries_one_probability_everywhere`
  - `test_a_withdrawn_only_check_writes_no_weight_rows_live_or_rebuilt`
  - `test_teaching_on_an_itemless_topic_makes_a_generated_probe_on_it_dependent`
  - `test_the_live_weight_refresh_commits_with_the_answer`
- [tests/test_teacher_te5_review_protection.py](../../../../../../tests/test_teacher_te5_review_protection.py) — direct import
  - `test_a_passage_protected_after_the_turn_is_withheld_from_every_view`
  - `test_a_question_reserved_after_the_turn_is_withheld_in_the_closing_response`
  - `test_catalog_never_sends_another_topics_protected_summary`
- [tests/test_teacher_te5_review_recovery.py](../../../../../../tests/test_teacher_te5_review_recovery.py) — direct import
  - `test_a_graded_answer_survives_a_crash_and_is_graded_once`
  - `test_a_library_lookup_is_journaled_as_an_action_and_cannot_be_cited_as_learner_text`
  - `test_a_recovered_forecast_names_the_model_that_produced_its_turn`
  - `test_a_teacher_turn_returned_before_a_crash_is_not_bought_again`
  - `test_an_answer_edited_after_a_stranded_one_is_graded_as_its_own_revision`
  - `test_an_edited_answer_refused_by_the_budget_is_saved_as_typed`
  - `test_an_open_lesson_is_read_listed_and_closed_with_lessons_off`
  - `test_an_oversized_catalog_is_noted_and_close_always_works`
  - `test_consent_interrupted_before_publication_rechecks_the_catalog`
  - `test_continue_after_a_restart_answers_a_saved_reply`
  - `test_try_again_after_an_interrupted_add_repeats_the_add`
- [tests/test_teacher_te5_review_spend.py](../../../../../../tests/test_teacher_te5_review_spend.py) — direct import
  - `test_a_budget_refused_answer_says_it_was_saved_and_not_graded`
  - `test_a_metered_grader_with_the_settings_is_reserved_and_settled_into_the_close`
  - `test_a_metered_grader_without_the_lessons_settings_is_never_sent`
- [tests/test_teacher_te8a_boundaries.py](../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_a_resume_cards_start_after_its_lesson_closed_is_taken_back`
  - `test_only_the_desktop_writes_a_partial_receipt`
  - `test_the_writer_fence_stops_a_boundary_at_once`
  - `test_two_lessons_on_one_topic_never_commit_the_same_pending_item`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_resume_cards_start_picks_up_the_open_lesson_and_opens_no_other`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_below_the_tag_a_served_question_writes_no_reveal_and_freezes_only_its_own_item`
  - `test_phone_only_use_past_its_date_is_screened_and_served_without_a_receipt_or_boundary`
- [tests/test_teacher_te8a_sidecar_boundaries.py](../../../../../../tests/test_teacher_te8a_sidecar_boundaries.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains service within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/service.py](../../../../../../src/learnloop/teacher/service.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
