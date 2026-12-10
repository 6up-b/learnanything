"""The lesson lifecycle behind ``lesson.turn`` (spec_teacher_v1 §6, §7, §9, §17).

One lesson is one origin action: every model-calling step (open, a learner
reply, a prediction's answer, a check's answer, a stop) goes through
:func:`turn`, so a T1 grant on ``lesson.turn`` covers the whole lesson, and a
check's grading runs inline under the same grant.

**Each learner action** runs one teacher call (``TeacherTurnV1``). When that
turn asks for read actions, they run and their results go back in exactly one
further call; read actions that call asks for run too and their results ride
with the next learner action (a structural bound, no count to choose). A turn
that fails validation or a guard is refused back to the model as correctable;
three consecutive refusals close the lesson with ``teacher_contract_failure``
(``keep``: a contract guardrail, §18.4).

**Guards** (§9.3) run on every learner-facing field of a turn (the message
and its choices, a prediction, a check, plan statements, a close's recap), and
every displayed field is accounted as exposure (reveal rows, written with the
accepted turn by the strict writer: a failed write rolls the turn back).
**Protection** (ruling R1): the lesson records the vault's protection state when
its brief is built (:func:`learnloop.teacher.brief.protection_state`). Before
every teacher call, if that state changed (or a delivered passage is no longer
teachable, or protection cannot be read), nothing is redacted: the lesson ends
with ``protection_changed``, everything recorded stays, and the learner is
offered a fresh lesson with a fresh brief.

**State** is the lesson ledger itself (``lesson_turns`` and their payloads,
``lesson_plans``, ``lesson_checks``): a lesson resumes after a restart or after
the plan returns. An accepted turn, its delivered results and its reveal rows
are one transaction; each of its effects is marked with the turn in the
transaction that makes it, and a ``turn_executed`` marker ends them, so an
interrupted action is resumed idempotently (:func:`recover`, run by the next
action and by ``lesson.view``); closing (receipt, row, close entry) is one
transaction. ``resume`` runs the teacher's turn an outage interrupted.

**Spend** (§17): every physical metered request of a lesson action (the
teacher's, the inline grader's, a retrieval call's) is admitted by the lesson's
envelope (``ai.spend.MeteredRequestGate``) against what the lesson already
spent, its reservation committed to the ledger before it is sent (a reservation
no settlement replaced stands at its estimate after a restart) and settled into
a durable ``spend`` row; a refused request closes the lesson with ``budget``.
No lesson model request runs inside a ledger transaction, so a reservation is
committed when it is written.

**Code owns** what enters the model's context (the brief, the delivered
passages, the action results, all through the protection the brief uses), the
guards, grading (the blind grader), evidence and its weight, reveal accounting,
the delayed checks and their dates, caps and receipts. The teacher owns the
pedagogy.
"""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field, fields as dataclass_fields
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from learnloop.ai.structured_contracts import (
    ContractFailure, ContractRejected, Predicate, RecoveryAllowance, checked_structured_call,
)
from learnloop.ai.errors import ResultNotSaved
from learnloop.ai.transport import execute_structured_operation, render_structured_prompt
from learnloop.clock import Clock, FrozenClock, parse_utc as _parse_utc, utc_now_iso
from learnloop.db import writer_fence
from learnloop.db.stores import lessons as store
from learnloop.db.stores.model_calls import delete_checkpoint
from learnloop.ids import new_ulid
from learnloop.teacher import carried as CQ
from learnloop.teacher import checks as CK
from learnloop.teacher import compaction as C
from learnloop.teacher import boundary_debts as BD
from learnloop.teacher import delayed_generated as DG
from learnloop.teacher import displays as DS
from learnloop.teacher import episodes as E
from learnloop.teacher import exposure as X
from learnloop.teacher import guards as G
from learnloop.teacher import intake as I
from learnloop.teacher import inventory as IV
from learnloop.teacher import paid_work as PW
from learnloop.teacher import probes as PR
from learnloop.teacher import step_lock as SL
from learnloop.teacher import te2 as T2
from learnloop.teacher import topics as TP
from learnloop.teacher import visuals as V
from learnloop.teacher.brief import LessonRefused, SourceBook, build_brief, resolve_goal
from learnloop.teacher.contracts import (
    CreateGoalLo,
    Capabilities,
    READ_ACTIONS,
    TeacherTurnV2,
    capabilities,
    lesson_capabilities,
    parse_turn,
    RECEIPT_VERSION,
    TURN_VERSION,
    ActionRequestV1,
    CheckV1,
    TeacherTurnV1,
)
from learnloop.teacher.doctrines import DOCTRINE_VERSION, doctrine_identity, doctrine_text

LOG = logging.getLogger(__name__)

#: Consecutive refused turns that close a lesson (keep: a contract guardrail, spec §18.4).
MAX_CONTRACT_FAILURES = 3
TEACHER_PURPOSE = "teacher_turn"
LEARNER_ACTIONS = ("reply", "answer_prediction", "answer_check", "stop", "resume")
#: Teacher TE2 (rev 5 §11.3, §11.8): answer the open probe, "Teach it anyway" on one being prepared, and Today's
#: "Close it" (a close with no teacher call). Refused unless TE2 serves the lesson.
TE2_LEARNER_ACTIONS = ("answer_probe", "teach_anyway", "close")
#: The learner's steps whose words a ``propose_gap`` may name (``ref: t<seq>`` in a TE2 lesson's transcript).
LEARNER_TEXT_ACTIONS = ("learner_reply", "prediction_answer", "check_answer", PR.ANSWER)
#: "Library tN" pressed on a topic offer: a learner's action, not their words (never a gap's evidence).
LIBRARY_LOOKUP = "library_lookup"


class LessonError(ValueError):
    def __init__(self, code: str, message: str, *, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        #: What the screen needs to resume (``lesson_id`` once the lesson is saved).
        self.details: dict[str, Any] = dict(details or {})


def lessons_active(vault: Any) -> bool:
    """A lesson may open: ``teacher.enabled`` is on."""

    return bool(vault.config.teacher.enabled)


def require_active(vault: Any) -> None:
    if not vault.config.teacher.enabled:
        raise LessonError("teacher_disabled", "Lessons are off for this library. You can keep reading or open Practice.")


#: Lesson steps LS2 (§7.2): a step of another lesson, or of this one in another window or process, holds the lesson
#: lock past the admission wait. Nothing was written.
BUSY_MESSAGE = "The teacher is writing in another lesson or another LearnLoop window. You can send this when that's done."


def _busy_details(holder: SL.Holder | None) -> dict[str, Any]:
    """What a refused admission (or the read-only view) says of the holder: a step runs when an exclusive holder's words
    say so; otherwise short shared holders (the probe worker's report) keep the lock for a moment."""

    step = holder is not None and holder.mode == SL.EXCLUSIVE
    return {"step": {"running": step, "lesson_id": holder.lesson_id if step else None,
                     "kind": holder.kind if step else None}}


@contextmanager
def _step(repository: Any, *, kind: str, lesson_id: str | None, token: SL.StepToken | None,
          request_id: str | None = None) -> Iterator[SL.StepToken]:
    """Lesson steps LS2 (§7.1, §7.2): a lesson step holds the vault's lesson lock exclusively for its whole action,
    bounded by the admission wait, so no other step (another lesson, window or process) overlaps it, and the lesson's
    state, its spend (``_spent_usd``) included, is read under it. ``token``: the lock already held by the caller."""

    try:
        if token is not None:
            held = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=SL.ADMISSION_WAIT_S, kind=kind,
                              lesson_id=lesson_id, request_id=request_id, token=token)
        else:
            # Inside the admission lock, so every boundary debt committed by now is repaid before this step's first
            # write (``_repay_at_admission``).
            held = SL.acquire_admitted(repository, wait_s=SL.ADMISSION_WAIT_S, kind=kind, lesson_id=lesson_id,
                                       request_id=request_id)
    except SL.LessonBusy as busy:
        raise LessonError("lesson_busy", BUSY_MESSAGE, details=_busy_details(busy.holder)) from busy
    except SL.StepLockUnavailable as unavailable:
        raise LessonError("lessons_unavailable", SL.UNAVAILABLE_MESSAGE) from unavailable
    try:
        yield held
    finally:
        if held is not token:
            held.release()


def _repay_at_admission(vault: Any, repository: Any, clock: Clock | None) -> None:
    """Under the exclusive lock, after the step's item inventory and before its first write, what is owed to work that
    a step may not overlap: the boundary debts still outstanding are repaid (so no step overtakes a boundary that met
    an earlier one), then every due generated delayed check on the vault is screened and published on the step's own
    item snapshot (no lesson's journal can move meanwhile, so a check never waits behind a lesson the learner keeps
    working in). Neither ever refuses the step: a failed repayment rolled back whole and its debt stays for the waiter
    or the next boundary; a check that could not be published stays in its state for the next attempt."""

    from learnloop.teacher import delayed_drain as DD

    _repay_debts(vault, repository, clock)
    if DG.on(vault):
        DD.drain_due(vault, repository, clock=clock)


def _repay_debts(vault: Any, repository: Any, clock: Clock | None) -> None:
    """The outstanding boundary debts, repaid under the lock this caller holds exclusively (a step's admission, or a
    writing view's: its recovery may append to a journal too)."""

    try:
        BD.drain(vault, repository, by=BD.BY_ADMISSION, receipts=PARTIAL_RECEIPTS, clock=clock)
    except Exception as failure:  # noqa: BLE001 - the fence's refusal is a BaseException and is not caught
        LOG.warning("boundary debts not repaid under a lesson's exclusive lock: %s", type(failure).__name__)


def _step_vault(vault: Any) -> IV.StepVault:
    """The step's own vault: the host's vault for everything but items, read from the item files now, under the lesson
    lock, so the step's guards and reveal rows never miss an item another thread or process wrote since the host last
    adopted the vault. A file that keeps changing refuses the step before any model request or lesson effect."""

    try:
        return IV.admit(vault)
    except IV.InventoryUnsettled as unsettled:
        raise LessonError(IV.UNSETTLED_CODE, IV.UNSETTLED_MESSAGE, details={"files": unsettled.files}) from unsettled


def _accepted_topics(state: LessonState) -> list[str]:
    """The learning objects the lesson's accepted topic requests created."""

    return [str((row.get("payload") or {}).get("learning_object_id")) for row in state.turns
            if row["action"] == "topic_accepted" and (row.get("payload") or {}).get("learning_object_id")]


# -- LS3 (§5): the input's outbox -------------------------------------------------------------------------------------

#: An opening's failures that leave its input ``pending`` (an outage or a busy lock: the same id may be sent again);
#: every other refusal before the lesson row is written returns it (§5.3, ``open``).
_OPEN_STAYS_PENDING = frozenset({"plan_unavailable", "teacher_unavailable", "grading_unavailable", "provider_unavailable",
                                 "protection_changed", "lesson_busy", "lessons_unavailable"})
REUSED_MESSAGE = "This message's id was already used for other words. Send it again."
BINDING_MESSAGE = ("This couldn't be sent: it didn't say which part of the lesson it answers. Read the lesson, then send "
                   "it again.")
REPLACEMENT_MESSAGE = "These words can't take the place of the earlier ones. Send them as a new message."


def _acknowledge(repository: Any, state: "LessonState", row: Mapping[str, Any] | None, outcome: str = I.JOURNALED) -> None:
    """Inside the caller's transaction: this action's input reaches ``outcome``, naming ``row`` (§5.3). Nothing without
    a request id, or once this action has resolved it."""

    intake = state.intake
    if intake is None or intake.resolved is not None:
        return
    intake.acknowledge(repository.connection(), outcome, str(row["id"]) if row is not None else None)


def _refuse(repository: Any, state: "LessonState", disposition: str, message: str, *, code: str | None = None) -> None:
    """The input cannot be used: ``returned`` with ``disposition`` (its words kept, §5.4), then the refusal is raised.
    Without a request id only the refusal (``code``, else the disposition), as before LS3."""

    intake = state.intake
    details: dict[str, Any] = {}
    if intake is not None and intake.resolved is None:
        intake.refuse(repository, disposition)
        details = {"request_id": intake.request_id, "input": I.RETURNED, "disposition": disposition}
    raise LessonError(code or disposition, message, details=details)


def input_state(repository: Any, request_id: str) -> str | None:
    """LS3: the outbox state of a request id (None: never received)."""

    row = I.find(repository, request_id)
    return None if row is None else str(row["state"])


def _answered(result: dict[str, Any], repository: Any, request_id: str | None) -> dict[str, Any]:
    """The step's view, with what became of its input (§5.5: the screen clears only on its own id's terminal state)."""

    if request_id:
        row = I.find(repository, request_id)
        if row is not None:
            result["input"] = I.answer(row)
    return result


def _from_tombstone(vault: Any, repository: Any, row: Mapping[str, Any], *, locked: bool) -> dict[str, Any]:
    """A retry of an input already terminal is answered from its row, with no work and no model request (§5.4, §5.5):
    a returned one with its refusal, any other with the lesson as it stands."""

    if row["state"] == I.RETURNED:
        code, words = I.refusal(row)
        details = {"request_id": row["request_id"], "input": I.RETURNED, "disposition": row.get("disposition")}
        if row["action"] != "open":
            details["lesson_id"] = row["lesson_id"]
        raise LessonError(code, words, details=details)
    lesson_id = str(row["lesson_id"])
    if row["action"] == "open" and row["state"] == I.SETTLED:
        # A suggestion's Start whose lesson was already open: answered as it was (the screen reads that lesson).
        raise LessonError("lesson_exists", "That lesson is already open.",
                          details={"lesson_id": lesson_id, "request_id": row["request_id"], "input": I.SETTLED})
    out = view(vault, repository, lesson_id) if locked else view_lesson(vault, repository, lesson_id)
    out["input"] = I.answer(row)
    return out


def _closed_input(vault: Any, repository: Any, state: "LessonState", action: str) -> dict[str, Any]:
    """The lesson is closed (§5.3): Close is ``done`` naming its close row; any other action is ``returned``
    ``lesson_closed``. Without a request id, or once the close resolved the input, the lesson as it stands."""

    intake = state.intake
    if intake is None or intake.resolved is not None:
        return view(vault, repository, state.lesson_id)
    if action == "close":
        close = next((turn for turn in reversed(state.turns) if turn["action"] == "close"), None)
        with repository.atomic():
            _acknowledge(repository, state, close, I.DONE)
        return view(vault, repository, state.lesson_id)
    _refuse(repository, state, "lesson_closed", I.RETURNED_WORDS["lesson_closed"])
    raise AssertionError("unreachable")


#: The rows the screen shows as output (a teacher turn, a check result, a probe served, a close, and the rest of what the
#: feed carries that the learner did not write): a reply based on an older revision did not see them (§5.2).
_LEARNER_VISIBLE = frozenset({"pose_prediction", "pose_check", "check_result", "check_withdrawn", "topic_offer",
                              "topic_refused", "visual", "close", "goal_lo", PR.SERVED, PR.RESULT, PR.REFUSED})


def _newer_output(state: "LessonState", based_on_seq: int | None) -> bool:
    if based_on_seq is None:
        return False
    return any(int(turn["seq"]) > int(based_on_seq) and (
        turn["action"] in _LEARNER_VISIBLE or (turn["action"] == "teacher_turn" and turn["validation"] == "ok"))
        for turn in state.turns)


def _revision(repository: Any, lesson_id: str) -> int:
    with repository.connection() as connection:
        return int(store.next_seq(connection, lesson_id)) - 1


def working_lesson(repository: Any) -> str | None:
    """LS2: the lesson a step is running on now (the lock holder's words, read only after a failed non-blocking
    attempt), or None. No model call, nothing written."""

    holder = SL.running_step(repository.sqlite_path)
    return holder.lesson_id if holder is not None else None


@dataclass
class Clients:
    """The model clients one ``lesson.turn`` may use: the teacher's and the grader's (resolved lazily),
    and (Reader RW5d P4b) the host's figure builder for the teacher's visuals (None: the host builds no
    figure, so the lesson offers none and the teacher's prompt is TE1's)."""

    teacher: Callable[[], Any]
    grading: Callable[[], Any]
    grading_source: str = "ai"
    figures: V.Builder | None = None
    #: Teacher TE2: the typed goal's resolver client (None: C0b's route resolves its own).
    resolver: Callable[[], Any] | None = None


# =============================================================================
# State, read back from the ledger
# =============================================================================


@dataclass
class LessonState:
    lesson: dict[str, Any]
    brief: dict[str, Any]
    book: SourceBook
    turns: list[dict[str, Any]]
    checks: list[dict[str, Any]]
    plans: list[dict[str, Any]]
    open_check: dict[str, Any] | None = None
    open_prediction: dict[str, Any] | None = None
    pending_results: list[dict[str, Any]] = field(default_factory=list)
    failures: int = 0
    forecasts: dict[str, dict[str, Any]] = field(default_factory=dict)
    minted: dict[str, str] = field(default_factory=dict)
    landed: list[str] = field(default_factory=list)
    #: Accepted teacher turns whose effects all ran (a ``turn_executed`` marker), and per accepted
    #: turn the effects already recorded (``refs.effect``): recovery resumes the rest (§7, §18).
    executed: set[str] = field(default_factory=set)
    effects_done: dict[str, set[str]] = field(default_factory=dict)
    #: The last accepted teacher turn, when its effects did not all run (an interrupted action).
    unexecuted: dict[str, Any] | None = None
    #: The lesson's spend gate while an action runs (§17).
    gate: Any = None
    #: The protection state recorded when the brief was built (ruling R1; None: not recorded).
    protection: dict[str, Any] | None = None
    #: TE8a: the lesson's partial receipts, oldest first (none below the open-lessons tag).
    partials: list[dict[str, Any]] = field(default_factory=list)
    #: LS3 (§5.1): the turn that posed the open prediction (an answer names it as ``prediction_ref``).
    open_prediction_ref: str | None = None
    #: LS3 (§5.3): the outbox handle of the input this action works on (None: no request id), this action's alone.
    intake: Any = None

    @property
    def lesson_id(self) -> str:
        return str(self.lesson["id"])

    def partial_nodes(self) -> list[str]:
        """TE8a: the nodes the lesson's partial receipts recorded as landed, in the order they were recorded."""

        return list(dict.fromkeys(str(node["id"]) for partial in self.partials
                                  for node in (partial["receipt"].get("nodes") or ()) if node.get("id")))

    def partial_entries(self) -> list[dict[str, Any]]:
        """TE8a: every delayed check the partial receipts committed, each marked with its receipt's ``seq``."""

        return [{**entry, store.FROM_PARTIAL: int(partial["seq"])} for partial in self.partials
                for entry in (partial["receipt"].get("delayed_checks") or ())]

    def partial_checks(self) -> dict[str, dict[str, Any]]:
        """TE8a: per node a partial receipt committed, its retention entry there (``teacher.delayed``'s ``fixed``)."""

        return {str(entry["node_id"]): entry for entry in self.partial_entries()
                if entry.get("purpose") == "retention" and entry.get("node_id")}

    @property
    def capabilities(self) -> Capabilities:
        return lesson_capabilities(self.lesson, self.turns)

    @property
    def closed(self) -> bool:
        return self.lesson.get("closed_at") is not None

    @property
    def los(self) -> list[str]:
        los = [node["id"] for node in self.brief.get("nodes") or []]
        added = (row["payload"]["learning_object_id"] for row in self.turns if row["action"] == "topic_accepted")
        return list(dict.fromkeys([*los, *added]))

    def node_lo(self, node_id: str | None, *,
                outline: Sequence[Mapping[str, Any]] | None = None) -> str | None:
        """The node's LO: its ``lo_id`` in ``outline`` (default: the latest stored plan), else the node as a brief
        LO, else the goal's first LO (TE1's rule)."""

        if not node_id:
            return None
        plan = outline if outline is not None else (self.plans[-1]["outline"] if self.plans else [])
        for node in plan:
            if node.get("id") == node_id and node.get("lo_id"):
                return str(node["lo_id"])
        if node_id in self.los:
            return node_id
        goal = (self.brief.get("goal") or {}).get("learning_object_ids") or []
        return str(goal[0]) if goal else None


def load_state(repository: Any, lesson_id: str) -> LessonState:
    with repository.connection() as connection:
        lesson = store.lesson(connection, lesson_id)
        if lesson is None:
            raise LessonError("not_found", "Couldn’t find this lesson. Open one from Path.")
        turns = store.turns(connection, lesson_id)
        checks = store.checks(connection, lesson_id)
        plans = store.plans(connection, lesson_id)
        partials = store.partial_receipts(connection, lesson_id)
    opened = next((t for t in turns if t["action"] == "open"), None)
    payload = (opened or {}).get("payload") or {}
    state = LessonState(lesson=lesson, brief=payload.get("brief") or {}, book=DS.book(turns),
                        turns=turns, checks=checks, plans=plans, protection=payload.get("protection"),
                        partials=partials, minted=DS.minted(turns))
    ended = {check["check_ref"] for check in checks}
    last_accepted: dict[str, Any] | None = None
    for entry in turns:
        data = entry.get("payload") or {}
        action = entry["action"]
        refs = entry.get("refs") or {}
        if refs.get("turn") and refs.get("effect"):
            state.effects_done.setdefault(str(refs["turn"]), set()).add(str(refs["effect"]))
        if action == "turn_executed":
            state.executed.add(str(data.get("turn_id")))
        if entry["actor"] == "teacher" and action == "teacher_turn" and entry["validation"] == "ok":
            last_accepted = entry
        if action == "pose_check":
            state.open_check = None if data["check_ref"] in ended else data
        elif action in ("check_result", "check_withdrawn") and state.open_check is not None \
                and state.open_check.get("check_ref") == data.get("check_ref"):
            state.open_check = None
        elif action == "pose_prediction":
            state.open_prediction, state.open_prediction_ref = data, str(entry["id"])
        elif action == "prediction_answer":
            state.open_prediction, state.open_prediction_ref = None, None
        if action in READ_ACTIONS and data.get("deferred"):
            state.pending_results.append({"turn_id": entry["id"], "action": action,
                                          "result": _model_result(data.get("result"))})
        elif action == "results_delivered":
            delivered = set(data.get("turn_ids") or [])
            state.pending_results = [r for r in state.pending_results if r.get("turn_id") not in delivered]
        elif action == "forecast":
            state.forecasts[str(data.get("key"))] = data
            if data.get("kind") == "lesson_step_retained" and data.get("node"):
                state.landed.append(str(data["node"]))
        if entry["actor"] == "teacher" and action == "teacher_turn":
            state.failures = 0 if entry["validation"] == "ok" else state.failures + 1
    if last_accepted is not None and str(last_accepted["id"]) not in state.executed and not state.closed:
        state.unexecuted = last_accepted
    return state


# =============================================================================
# The transcript the teacher reads
# =============================================================================


def _model_result(result: Any) -> Any:
    """An action's result as the teacher reads it (the alias bookkeeping stays with code)."""

    if isinstance(result, Mapping):
        return {key: value for key, value in result.items() if key not in ("book_additions", "tool_call_id")}
    return result


def transcript(state: LessonState) -> list[dict[str, Any]]:
    """Every step so far, in order, as the teacher reads it (its own turns, the learner's words, results)."""

    out: list[dict[str, Any]] = []
    deferred: dict[str, dict[str, Any]] = {}
    # Teacher TE2: a TE2 lesson's transcript names the learner's turns (``ref``) and carries its probes, gaps and
    # added topics; any other lesson's is TE1's exactly.
    te2 = T2.lesson_te2(state)
    for entry in state.turns:
        data = entry.get("payload") or {}
        action = entry["action"]
        if te2:
            extra = _te2_transcript_entry(entry)
            if extra is not None:
                out.append(extra)
                continue
        if action in READ_ACTIONS and data.get("deferred"):
            # A deferred read's result enters the transcript where it was delivered (review F10):
            # before that it rides in the call's ``results``.
            deferred[str(entry["id"])] = {"by": "code", "result_of": action,
                                          "result": _model_result(data.get("result"))}
            continue
        if action == "results_delivered":
            out.extend(deferred.pop(str(turn_id)) for turn_id in data.get("turn_ids") or [] if str(turn_id) in deferred)
            continue
        if action == "teacher_turn":
            if entry["validation"] == "ok":
                out.append({"by": "teacher", "turn": data.get("turn")})
            else:
                out.append({"by": "code", "refused": data.get("reason"), "detail": data.get("detail")})
        elif action == "learner_reply":
            out.append({"by": "learner", "reply": data.get("text"), "during_open_check": bool(data.get("help"))})
        elif action == "prediction_answer":
            out.append({"by": "learner", "prediction_answer": data.get("answer")})
        elif action == "check_answer":
            out.append({"by": "learner", "check_answer": data.get("answer"), "your_thinking": data.get("thinking"),
                        "confidence_tap": data.get("tap"), "check_ref": data.get("check_ref")})
        elif action == "check_result":
            out.append({"by": "code", "check_result": {k: data.get(k) for k in (
                "check_ref", "correctness", "result", "grader_feedback", "hedge")}})
        elif action == "check_withdrawn":
            out.append({"by": "code", "check_withdrawn": data.get("check_ref"),
                        "why": "your reply gave the check's solution away; ask a fresh question"})
        elif action in READ_ACTIONS and not data.get("deferred"):
            out.append({"by": "code", "result_of": action, "result": _model_result(data.get("result"))})
        elif action == "write_plan":
            out.append({"by": "code", "plan_stored": data.get("version")})
        elif action == "forecast":
            out.append({"by": "code", "forecast_recorded": {k: data.get(k) for k in ("kind", "node", "p")}})
        elif action == "learner_stop":
            out.append({"by": "learner", "asked_to_stop": True})
        elif action == "visual":
            # Reader RW5d P4b: what the step's figure turned out to be (or why it isn't shown).
            out.append({"by": "code", "visual": {k: data.get(k) for k in ("node", "status", "figure", "reason")
                                                 if data.get(k) is not None}})
        elif action == "note_detour":
            # TE2-log: the detour was logged (none while teacher.episode_log is off: TE1's transcript).
            out.append({"by": "code", "detour_noted": {k: data.get(k) for k in ("node", "repair", "p")}})
        if te2 and action in LEARNER_TEXT_ACTIONS and out and out[-1].get("by") == "learner":
            out[-1]["ref"] = T2.learner_ref(entry)
    return out


def _te2_transcript_entry(entry: Mapping[str, Any]) -> dict[str, Any] | None:
    """A TE2 step as the teacher reads it (a probe's, a filed gap, an added topic), or None for TE1's steps."""

    data = entry.get("payload") or {}
    action = entry["action"]
    if action == PR.ANSWER:
        return {**PR.transcript_entry(entry), "ref": T2.learner_ref(entry)}  # type: ignore[dict-item]
    probe = PR.transcript_entry(entry)
    if probe is not None:
        return probe
    if action == "propose_gap":
        return {"by": "code", "gap_filed": {k: data.get(k) for k in ("ref", "gap_kind", "filed")}}
    if action == "topic_offer":
        return {"by": "code", "topic_offer": data}
    if action == "topic_refused":
        return {"by": "code", "topic_refused": data["reason"]}
    if action == "topic_declined":
        return {"by": "learner", "declined_topic": data["phrase"]}
    if action == LIBRARY_LOOKUP:
        return {"by": "learner", "asked_library_lookup": {"command": data.get("command"), "query": data.get("query")}}
    if action == "goal_lo":
        return {"by": "code", "topic_added": {k: data.get(k) for k in ("learning_object_id", "title", "phrase",
                                                                     "label")}}
    return None


#: Why a lesson ended on a protection change, as the learner reads it (ruling R1).
PROTECTION_CHANGED_NOTICE = "This lesson ended. Everything so far is saved; start a new lesson to continue."


def protection_changed(vault: Any, repository: Any, state: LessonState) -> bool:
    """Whether the lesson must end before its next teacher call (ruling R1): the vault's protection state
    differs from the one recorded when the brief was built, it cannot be read, or a passage the lesson
    delivered is no longer teachable (its reading left the library, or it became protected). Nothing the
    lesson saved is then resent, so nothing needs redacting."""

    from learnloop.source_retrieval.section_coverage import CoverageError, Library
    from learnloop.teacher.brief import protection_state, revoke_unteachable

    from learnloop.teacher.open_lessons import lesson_on

    recorded = state.protection
    if not recorded:
        return True
    # TE8a: a lesson that commits checks while open is not ended by its own checks' holds when they are published.
    now = protection_state(vault, repository, state.brief,
                           own_lesson_id=state.lesson_id if lesson_on(state.lesson) else None)
    if now is None or now != recorded:
        return True
    if not state.book.passages:
        return False
    try:
        return bool(revoke_unteachable(Library(vault, repository), state.book))
    except CoverageError:
        return True


def _end_for_protection(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None,
                        outcome: "_Outcome") -> None:
    _close(vault, repository, state, reason="protection_changed", recap=None, clock=clock, outcome=outcome)
    outcome.notices.append(PROTECTION_CHANGED_NOTICE)


def _prompt(state: LessonState, *, results: Sequence[Mapping[str, Any]], help_reply: bool,
            visuals: bool = False, episodes: bool = False, te2: bool = False,
            goal_topics: bool = False, history: list[dict[str, Any]] | None = None) -> str:
    # Sent only while the protection state is the brief's (:func:`protection_changed`, checked before
    # every call): what the lesson saved was safe when saved, and still is.
    context = {
        "brief": state.brief,
        "open_check": state.open_check and {k: state.open_check.get(k) for k in ("check_ref", "check")},
        "open_prediction": state.open_prediction,
        "plan": state.plans[-1]["outline"] if state.plans else None,
        "results": list(results),
        "help_reply": help_reply,
        "transcript": transcript(state) if history is None else history,
    }
    # Reader RW5d P4b: the visuals paragraph and its prompt version only while visuals are on; TE2-log: the
    # episode paragraph and its suffix only while teacher.episode_log is on (both off: TE1's prompt byte for byte).
    # Teacher TE2: its paragraph and suffix only while TE2 serves the lesson (off: TE1's and TE2-log's prompt).
    # The learner's carried questions: their paragraph and suffix only while the brief carries some.
    carried = CQ.in_brief(state.brief)
    return render_structured_prompt(
        "LearnLoop lesson: you are the teacher", CQ.prompt_version(_prompt_version(visuals, episodes, te2, goal_topics), carried),
        {"instructions": CQ.instructions(T2.instructions(E.instructions(V.instructions(doctrine_text(), visuals), episodes), te2, goal_topics), carried),
         "context": context},
        context_tail_fields=("transcript",))


def _prompt_version(visuals: bool, episodes: bool, te2: bool, goal_topics: bool = False) -> str:
    return T2.prompt_version(E.prompt_version(V.prompt_version(visuals), episodes), te2, goal_topics)


def _limited_prompt(vault: Any, repository: Any, state: LessonState, client: Any, limit: int,
                    fields: Mapping[str, Any]) -> tuple[str, C.Projection, int | None]:
    """The prompt to send, its projection, and the request gate's estimate of the prompt sent (recorded on its
    receipt for the next forecast)."""

    from learnloop.ai.execution import generation_ceiling
    from learnloop.ai.output_budget import output_budget

    history = transcript(state)
    previous = C.latest(repository, state.lesson_id)
    prompt = _prompt(state, history=previous.apply(history), **fields)

    def estimate(text: str) -> int:
        return state.gate.estimate_tokens(client, prompt=text, budget=0)

    cut = C.recent_start(history)
    if cut <= previous.prefix:
        return prompt, previous, (estimate(prompt) if state.gate is not None else None)
    current = estimate(prompt)
    output = generation_ceiling() or output_budget(vault.config, "teacher", provider=client.provider_name)
    facts = C.forecast(repository, state.lesson_id, client, prefix=previous.prefix, estimated_input=current,
                       output_budget=output, estimate=estimate)
    if facts["predicted_tokens"] < limit:
        return prompt, previous, current
    summary = C.summarize(repository, state)
    projection = C.Projection(cut, summary, C.decision(state, cut, summary, facts, limit, len(history)))
    shorter = _prompt(state, history=projection.apply(history), **fields)
    if len(shorter.encode()) >= len(prompt.encode()):
        return prompt, previous, current
    return shorter, projection, estimate(shorter)


def _te2_now(vault: Any, state: LessonState) -> bool:
    """TE2 serves this lesson now: it was opened under TE2 (its brief) and lessons are on now."""

    return T2.lesson_te2(state) and T2.on(vault)


# =============================================================================
# Writing the ledger
# =============================================================================


def _append(repository: Any, state: LessonState, *, actor: str, action: str, validation: str = "ok",
            refs: Mapping[str, Any] | None = None, payload: Any = None, clock: Clock | None) -> dict[str, Any]:
    if actor == "teacher" and action == "teacher_turn":
        state.failures = 0 if validation == "ok" else state.failures + 1
    with repository.atomic():
        row = store.append_turn(repository.connection(), lesson_id=state.lesson_id, actor=actor, action=action,
                                validation=validation, refs=refs, payload=payload, created_at=utc_now_iso(clock))
    entry = {"id": row["id"], "seq": row["seq"], "actor": actor, "action": action, "validation": validation,
             "refs": dict(refs or {}), "payload": payload, "created_at": utc_now_iso(clock)}
    state.turns.append(entry)
    return entry


def _effect_refs(turn_entry: Mapping[str, Any] | None, effect: str,
                 extra: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    """The refs marking one effect of an accepted teacher turn (recovery skips what is marked)."""

    refs = dict(extra or {})
    if turn_entry is not None:
        refs.update({"turn": str(turn_entry["id"]), "effect": effect})
    return refs or None


def _model_name(client: Any) -> str | None:
    return getattr(client, "model", None)


def _family_of(model: str | None, *, visuals: bool = False, episodes: bool = False, te2: bool = False,
               goal_topics: bool = False) -> str:
    """The forecaster of §12.2's pool: the doctrine version and the teacher model. A turn written under
    the visuals paragraph (Reader RW5d P4b), the episode paragraph (TE2-log) or TE2's paragraph is a new doctrine
    version, so its forecasts start their own posterior from the seeded prior (Codex review F3); TE1's family
    exactly when all are off."""

    doctrine = f"{DOCTRINE_VERSION}+{V.VISUALS_VERSION}" if visuals else DOCTRINE_VERSION
    return f"{T2.doctrine_family(E.doctrine_family(doctrine, episodes), te2, goal_topics)}:{model or 'unknown'}"


def _turn_flags(turn_entry: Mapping[str, Any] | None) -> dict[str, bool]:
    """The paragraphs a stored turn was written under (its family and prompt version follow them)."""

    payload = (turn_entry or {}).get("payload") or {}
    return {"visuals": bool(payload.get("visuals")), "episodes": bool(payload.get("episodes")),
            "te2": bool(payload.get("te2")), "goal_topics": bool(payload.get("goal_topics"))}


def wire_model(allowed: Capabilities) -> type[TeacherTurnV1]:
    """The provider schema whose identity the recorded lesson capabilities select."""
    return T2.turn_model(E.turn_model(V.turn_model("visuals" in allowed), "episodes" in allowed),
                         "probes" in allowed, "goal_topics" in allowed)


def _stored_turn(entry: Mapping[str, Any]) -> TeacherTurnV2:
    return DS.stored_turn(entry)


def _recovery_turn(entry: Mapping[str, Any]) -> TeacherTurnV2:
    # Validate the submitted fields with the capabilities that admitted this turn.
    parsed = _stored_turn(entry)
    if entry["payload"].get("goal_topics"):
        return parsed
    # The original recovery reader filled the defaults of its widest V1 model.
    # Those fields enter recovered read records and plans, including the next prompt.
    saved = T2.stored_turn(entry["payload"]["turn"])
    return parse_turn(saved.model_dump(), capabilities(visuals=True, episodes=True, probes=True))


def _family(client: Any) -> str:
    return _family_of(_model_name(client))


# =============================================================================
# Spend: one durable envelope per lesson (§17, T1 redesign D)
# =============================================================================


def _subscription(config: Any, client: Any) -> bool:
    from learnloop.ai.spend import is_subscription_transport

    if is_subscription_transport(client=client):
        return True
    profile = config.ai.providers.get(getattr(client, "provider_name", None) or "")
    return profile is not None and is_subscription_transport(profile=profile)


def _spent_usd(state: LessonState) -> float:
    """What the lesson's metered requests cost so far: each settled request's ``spend`` row, and each
    reservation no settlement replaced at its whole estimate (re-review F1: a request sent before the
    process died may have been charged, so its reservation stands, as for a request that reported nothing)."""

    settled = {str((entry.get("payload") or {}).get("reservation")) for entry in state.turns
               if entry["action"] == "spend" and (entry.get("payload") or {}).get("reservation")}
    total = 0.0
    for entry in state.turns:
        data = entry.get("payload") or {}
        if entry["action"] == "spend":
            total += float(data.get("usd") or 0.0)
        elif entry["action"] == "spend_reserved" and str(data.get("reservation")) not in settled:
            total += float(data.get("estimated_usd") or 0.0)
    return float(total)


def _lesson_tokens(state: LessonState, outcome: "_Outcome") -> dict[str, int]:
    """The whole lesson's teacher calls and tokens (every action's ``usage`` row, and this action's)."""

    totals = {"calls": 0, "input_tokens": 0, "output_tokens": 0}
    for entry in state.turns:
        usage = (entry.get("payload") or {}).get("usage") if entry["action"] == "usage" else None
        for key in totals:
            totals[key] += int((usage or {}).get(key) or 0)
    for key in totals:
        totals[key] += int(outcome.usage.get(key) or 0)
    return totals


def _spend_gate_class() -> type:
    from learnloop.ai.spend import MeteredRequestGate

    class LessonSpendGate(MeteredRequestGate):
        """The lesson's envelope: every physical metered request of a lesson action (the teacher's,
        the inline grader's, a retrieval call's) is reserved against what the lesson already spent
        before it is sent, and the reservation is committed to the ledger (a ``spend_reserved`` row)
        before the request leaves (re-review F1); each settled request is written as a ``spend`` row
        that replaces its reservation. The next action, and the next process, starts from the durable
        total, in which a reservation no settlement replaced stands at its whole estimate."""

        def __init__(self, repository: Any, state: LessonState, clock: Clock | None, *,
                     metered_ready: Callable[[Any], bool], **kwargs: Any) -> None:
            super().__init__(**kwargs)
            self._repository = repository
            self._state = state
            self._clock = clock
            self._metered_ready = metered_ready
            self._reservations: dict[int, tuple[str, str]] = {}

        def admit(self, client: Any, *, purpose: str, prompt: Any, budget: int | None) -> Any:
            from learnloop.ai.spend import SpendLimitExceeded

            # Every physical request of the lesson, on the route it actually takes (the grader's own, a
            # resolver's), meets the lesson's settings: a metered one with no price or no per-lesson cap is never
            # sent (the base gate would admit an unpriced request with no limit unmetered). A subscription route is
            # free here and still receipted by the transport's observer.
            if not self._is_subscription(client) and not self._metered_ready(client):
                self.refusal = {"reason": "metered_settings_missing", "purpose": purpose,
                                "provider": getattr(client, "provider_name", None)}
                raise SpendLimitExceeded(METERED_SETTINGS_LINE, rule="metered_settings_missing", scope="request_gate")
            admission = super().admit(client, purpose=purpose, prompt=prompt, budget=budget)
            if admission is None:
                return None
            reservation = f"rsv_{new_ulid().lower()}"
            try:
                _append(self._repository, self._state, actor="code", action="spend_reserved", payload={
                    "reservation": reservation, "estimated_usd": round(admission.estimated_usd, 10),
                    "purpose": purpose, "provider": admission.provider, "tokens": admission.tokens,
                }, clock=self._clock)
            except BaseException:
                # Not durable, so not sent: release the in-memory reservation and fail the request.
                super().settle(admission, {"cost": 0.0})
                raise
            self._reservations[admission.key] = (reservation, purpose)
            return admission

        def settle(self, admission: Any, usage: Mapping[str, Any]) -> None:
            if admission is None:
                return
            before = self.spent_usd
            super().settle(admission, usage)
            reservation, purpose = self._reservations.pop(admission.key, (None, None))
            _append(self._repository, self._state, actor="code", action="spend", payload={
                "usd": round(self.spent_usd - before, 10), "estimated_usd": round(admission.estimated_usd, 10),
                "reservation": reservation, "purpose": purpose, "provider": admission.provider,
                "input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens"),
            }, clock=self._clock)

    return LessonSpendGate


@contextmanager
def _lesson_spend(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None) -> Iterator[Any]:
    """Hold the lesson's spend gate over one action (every model request it makes)."""

    from learnloop.ai.execution import gate_model_requests
    from learnloop.ai.output_budget import output_budget

    config = vault.config.teacher
    price = config.metered_price_per_million
    gate = _spend_gate_class()(
        repository, state, clock, metered_ready=lambda client: _metered_ready(vault, client),
        limit_usd=None if config.max_lesson_cost_usd is None else float(config.max_lesson_cost_usd),
        price_per_token=lambda _provider: None if price is None else float(price) / 1_000_000.0,
        is_subscription=lambda client: _subscription(vault.config, client),
        default_output_tokens=int(output_budget(vault.config, "teacher")),
        spent_before_usd=_spent_usd(state))
    state.gate = gate
    try:
        with gate_model_requests(gate):
            yield gate
    finally:
        state.gate = None


def _refused_by_budget(state: LessonState, exc: BaseException) -> bool:
    from learnloop.ai.spend import SpendLimitExceeded

    seen: BaseException | None = exc
    while seen is not None:
        if isinstance(seen, SpendLimitExceeded):
            return True
        seen = seen.__cause__ or seen.__context__
    return state.gate is not None and state.gate.refusal is not None


def _budget_notice(state: LessonState, outcome: "_Outcome") -> None:
    """A lesson closed because a metered request had no spending limit to be held to says so in plain words."""

    refusal = getattr(state.gate, "refusal", None) if state.gate is not None else None
    if (refusal or {}).get("reason") == "metered_settings_missing" and METERED_SETTINGS_LINE not in outcome.notices:
        outcome.notices.append(METERED_SETTINGS_LINE)


def _record_budget_close(repository: Any, state: LessonState, exc: BaseException) -> None:
    """The refusal that closes the lesson with ``budget``, as a ``spend_admission`` record (refactor B8): the close
    receipt says only ``budget``, and the gate's refusal (which request, its estimate, the limit) was kept nowhere.
    Never raises; written before the close, outside its transaction."""

    from learnloop import refusal_records

    refusal = getattr(state.gate, "refusal", None) if state.gate is not None else None
    refusal_records.write(repository, refusal_records.SPEND_ADMISSION,
                          lambda: refusal_records.lesson_budget_record(lesson_id=state.lesson_id, exc=exc,
                                                                       refusal=refusal))


def _answer_turn(turns: Sequence[Mapping[str, Any]], action: str, key: str, ref: str,
                 answer: str | None = None) -> Mapping[str, Any] | None:
    """The learner's answer turn already recorded for one check (``check_ref``) or probe (``probe_ref``), or None;
    with ``answer``, only one recording that exact text (an edited answer is its own revision)."""

    return next((turn for turn in turns
                 if turn["action"] == action and str((turn.get("payload") or {}).get(key)) == str(ref)
                 and (answer is None or str((turn.get("payload") or {}).get("answer")) == answer)), None)


#: The checkpoint purpose of a submitted lesson answer awaiting its grade.
SUBMISSION_PURPOSE = I.SUBMISSION_PURPOSE


def _submission_key(state: LessonState, ref: str) -> str:
    return I.submission_key(state.lesson_id, ref)


def submission(repository: Any, state: LessonState, ref: str) -> dict[str, Any] | None:
    """The answer submitted to a check or probe that no grade has recorded yet (saved before its grader is called)."""

    saved = repository.model_checkpoint(_submission_key(state, ref))
    return dict(saved["result"]) if saved is not None else None


def _save_submission(repository: Any, state: LessonState, ref: str, record: Mapping[str, Any]) -> None:
    current = submission(repository, state, ref)
    if current == dict(record):
        return
    if current is None:
        repository.save_model_checkpoint(_submission_key(state, ref), purpose=SUBMISSION_PURPOSE, result=dict(record))
        return
    # An edited answer replaces the saved one in one transaction: never a moment with neither saved.
    repository.replace_model_checkpoint(_submission_key(state, ref), purpose=SUBMISSION_PURPOSE, result=dict(record))


def _shown_submission(repository: Any, state: LessonState, ref: str) -> dict[str, Any] | None:
    saved = submission(repository, state, ref)
    return None if saved is None else {k: saved.get(k) for k in ("answer", "thinking", "tap") if k in saved}


def _drop_submission(repository: Any, state: LessonState, ref: str) -> None:
    repository.discard_model_checkpoint(_submission_key(state, ref))


def _bound_attempt(repository: Any, state: LessonState, action: str, key: str, ref: str, answer: str) -> str:
    """The attempt id ``answer`` is graded under: a saved submission's or a stranded answer turn's of the same text
    whose attempt is not recorded yet, else a new one."""

    saved = submission(repository, state, ref)
    if saved is not None and saved.get("answer") == answer and saved.get("attempt_id") \
            and repository.fetch_practice_attempt(str(saved["attempt_id"])) is None:
        return str(saved["attempt_id"])
    stranded = _answer_turn(state.turns, action, key, ref, answer)
    attempt = str(((stranded or {}).get("refs") or {}).get("attempt") or "")
    return attempt if attempt and repository.fetch_practice_attempt(attempt) is None else new_ulid()


def _close_for_budget_keeping_answer(vault: Any, repository: Any, state: LessonState, exc: BaseException, *,
                                     action: str, key: str, ref: str, refs: Mapping[str, Any],
                                     answer: Mapping[str, Any], clock: Clock | None) -> dict[str, Any]:
    """The lesson's envelope refused the grader's request for an answer (§17): the lesson closes with ``budget`` and
    the learner's submitted text is kept, once per check or probe, as its answer turn marked unassessed, in the
    close's own transaction (the closed question cannot be answered again, so the text is kept nowhere else)."""

    outcome = _Outcome()
    _record_budget_close(repository, state, exc)
    with repository.atomic():
        # LS3: the answer's input is journaled, naming the unassessed answer row, in the close's transaction, and so is
        # every other pending input of the lesson holding this very submission for this question.
        kept = _keep_answer_unassessed(repository, state, action=action, key=key, ref=ref, refs=refs, answer=answer,
                                       because="budget", clock=clock)
        _acknowledge_answer(repository, state, kept, action=action, key=key, ref=ref,
                            submitted=_normalized_submission(answer, thinking=action == "check_answer"))
        _close(vault, repository, state, reason="budget", recap=None, clock=clock, outcome=outcome)
    _drop_submission(repository, state, ref)
    _budget_notice(state, outcome)
    return view(vault, repository, state.lesson_id, outcome=outcome)


def _keep_answer_unassessed(repository: Any, state: LessonState, *, action: str, key: str, ref: str,
                            refs: Mapping[str, Any], answer: Mapping[str, Any], because: str,
                            clock: Clock | None) -> Mapping[str, Any]:
    """Inside the caller's close transaction: the learner's submitted text for one check or probe kept as its answer
    turn marked unassessed (``assessed: false``; the view says *Saved. This answer wasn't graded.*), once: a turn
    already recording that exact text is that answer. No grade, no attempt, no evidence: the closed question cannot be
    answered again, so the text is kept nowhere else. Returns the answer turn (LS3: what its input is journaled as)."""

    with repository.connection() as connection:
        stored = store.turns(connection, state.lesson_id)
    existing = _answer_turn(stored, action, key, ref, str(answer.get("answer")))
    if existing is not None:
        return existing
    return _append(repository, state, actor="learner", action=action, refs=refs,
                   payload={key: ref, **answer, "assessed": False, "unassessed_because": because}, clock=clock)


def _keep_saved_answers_unassessed(repository: Any, state: LessonState, *, because: str,
                                   clock: Clock | None) -> list[str]:
    """UX-115: a lesson the learner closes while an answer to its open check or its open quick question is saved but
    ungraded (its grading failed, or never ran) keeps that answer in the transcript, unassessed, as the budget close
    does (:func:`_keep_answer_unassessed`), in the close's transaction. Returns the refs whose saved submission is to be
    dropped once the close commits. LS3 (§5.3, ``close``): the request that saved it is journaled, naming that row."""

    kept: list[str] = []
    check = state.open_check
    if check is not None:
        saved = submission(repository, state, str(check["check_ref"]))
        if saved is not None and str(saved.get("answer") or "").strip():
            row = _keep_answer_unassessed(repository, state, action="check_answer", key="check_ref",
                                          ref=str(check["check_ref"]), refs={"item": check["item_id"]},
                                          answer={k: saved.get(k) for k in ("answer", "thinking", "tap")},
                                          because=because, clock=clock)
            I.resolve_other(repository.connection(), saved.get("request_id"), I.JOURNALED, str(row["id"]), clock=clock)
            _acknowledge_answer(repository, state, row, action="check_answer", key="check_ref",
                                ref=str(check["check_ref"]), submitted=_normalized_submission(saved, thinking=True),
                                by_this_action=False)
            kept.append(str(check["check_ref"]))
    probe = PR.open_probe(state.turns)
    if probe is not None:
        saved = submission(repository, state, probe.ref)
        if saved is not None and str(saved.get("answer") or "").strip():
            row = _keep_answer_unassessed(repository, state, action=PR.ANSWER, key="probe_ref", ref=probe.ref,
                                          refs={"item": probe.item_id},
                                          answer={k: saved.get(k) for k in ("answer", "tap")}, because=because,
                                          clock=clock)
            I.resolve_other(repository.connection(), saved.get("request_id"), I.JOURNALED, str(row["id"]), clock=clock)
            _acknowledge_answer(repository, state, row, action=PR.ANSWER, key="probe_ref", ref=probe.ref,
                                submitted=_normalized_submission(saved, thinking=False), by_this_action=False)
            kept.append(probe.ref)
    return kept


#: Why a metered request of a lesson was not sent (T1 redesign D; Q7), as the learner reads it.
METERED_SETTINGS_LINE = ("Lessons through OpenRouter need a spending limit set first. You can keep studying in "
                         "Practice.")


def _metered_ready(vault: Any, client: Any) -> bool:
    """A metered client may be sent a lesson's request: the lesson's price and per-lesson cap are both set (a
    subscription client needs neither; the tests' doubles, provider type ``fake``, are exempt as before)."""

    if _subscription(vault.config, client) or getattr(client, "provider_type", None) == "fake":
        return True
    config = vault.config.teacher
    return config.metered_price_per_million is not None and config.max_lesson_cost_usd is not None


def _require_metered_settings(vault: Any, client: Any) -> None:
    """A metered (OpenRouter) lesson needs its price and its per-lesson cap first (T1 redesign D; Q7): the teacher's
    route is checked before its first call; every other request (the grader's) meets the same rule at the gate."""

    if not _metered_ready(vault, client):
        raise LessonError("plan_unavailable", METERED_SETTINGS_LINE)


# =============================================================================
# Opening
# =============================================================================


def _accepted_suggestion(repository: Any, decision_id: str | None, lesson_id: str | None) -> dict[str, Any]:
    """The learner's Start on a router suggestion (TE1b, spec §15.1): its recorded response names the
    lesson id and the LOs, so a lesson with origin ``router`` opens only on a response the learner gave."""

    from learnloop.db.stores import router_suggestions as suggestions

    if not decision_id or not lesson_id:
        raise LessonError("validation_error", "A suggested lesson needs its suggestion and lesson ids.")
    with repository.connection() as connection:
        if not suggestions.tables_present(connection):
            raise LessonError("not_found", "That suggestion isn't on record.")
        response = suggestions.response_for(connection, decision_id)
        if (response is None or response["response"] not in ("accepted", "chose_alternative")
                or response["lesson_id"] != lesson_id):
            raise LessonError("not_found", "That suggestion wasn't accepted.")
        if suggestions.release_for(connection, decision_id) is not None:
            # "Not now" on the pending card, or it could no longer open (landing ruling R2).
            raise LessonError("not_found", "That suggested lesson was set aside.")
        if suggestions.lesson_exists(connection, lesson_id):
            # Already open (a second Start, or a retry after the plan returned): the screen resumes it.
            raise LessonError("lesson_exists", "That lesson is already open.", details={"lesson_id": lesson_id})
    return {**response, "learning_object_ids": json.loads(response["learning_object_ids_json"] or "[]")}


def open_lesson(vault: Any, repository: Any, *, entry: str, learning_object_ids: Sequence[str] = (),
                selection: Mapping[str, Any] | None = None, goal_text: str | None = None,
                clients: Clients, driver: str = "desktop", clock: Clock | None = None,
                origin: str = "learner_pick", origin_ref: str | None = None,
                lesson_id: str | None = None, add_topics: Sequence[str] = (),
                subject_id: str | None = None, preference_id: str | None = None,
                probe_episode_id: str | None = None, token: SL.StepToken | None = None,
                request_id: str | None = None) -> dict[str, Any]:
    """An opening is a lesson step (LS2, §7.2): it holds the vault's lesson lock exclusively from before the typed
    goal's plan to the first turn's view (``lesson_busy`` while another step runs, nothing written). See
    :func:`_open_lesson` for what it does.

    LS3 (§5.3, ``open``): with the client's ``request_id`` the opening is written to the outbox under the lock before
    any work, with the lesson id minted for it at admission (a suggestion's own id), and journaled with its lesson row
    and open turn; refused before its lesson row it is returned with the refusal's code; an outage leaves it pending,
    found vault-wide (``intake.pending_inputs``) and resent under its id, which opens the lesson under the same minted
    id. A suggestion's lesson already open is settled (``lesson_exists``)."""

    require_active(vault)
    ref = {"entry": entry, "learning_object_ids": list(learning_object_ids), "selection": selection,
           "origin": origin, "origin_ref": origin_ref, "lesson_id": lesson_id, "add_topics": list(add_topics),
           "subject_id": subject_id, "preference_id": preference_id, "probe_episode_id": probe_episode_id}
    identity = dict(hash_lesson_id=lesson_id, action="open", ref=ref, based_on_seq=None,
                    payload={"goal_text": goal_text} if goal_text is not None else {})
    try:
        if request_id:
            terminal = I.reused_or_terminal(repository, request_id=request_id, **identity)
            if terminal is not None:
                return _from_tombstone(vault, repository, terminal, locked=False)
        with _step(repository, kind="lesson.turn", lesson_id=lesson_id, token=token, request_id=request_id):
            # Before the input is written: a refused inventory leaves no outbox row, so the same id may be sent again.
            vault = _step_vault(vault)
            _repay_at_admission(vault, repository, clock)
            intake = None
            minted = lesson_id if origin == "router" and lesson_id else f"les_{new_ulid().lower()}"
            if request_id:
                admitted = I.admit(repository, request_id=request_id, lesson_id=minted, replaces=None, clock=clock,
                                   **identity)
                if not isinstance(admitted, I.Intake):
                    return _from_tombstone(vault, repository, admitted, locked=True)
                intake = admitted
                minted = intake.lesson_id
            try:
                # LS4 (§8.3): every receipt of the opening names the lesson id minted for it, before its row exists.
                with PW.lesson_action(minted):
                    result = _open_lesson(
                        vault, repository, entry=entry, learning_object_ids=learning_object_ids, selection=selection,
                        goal_text=goal_text, clients=clients, driver=driver, clock=clock, origin=origin,
                        origin_ref=origin_ref, lesson_id=lesson_id, add_topics=add_topics, subject_id=subject_id,
                        preference_id=preference_id, probe_episode_id=probe_episode_id, intake=intake,
                        minted=minted)
            except ResultNotSaved as exc:
                raise _result_unsaved(repository, minted, PW.RESULT_UNSAVED_LINE) from exc
            except LessonError as exc:
                if intake is not None and intake.resolved is None:
                    _opening_refused(repository, intake, exc)
                raise
            return _answered(result, repository, request_id)
    except I.InputReused as exc:
        raise LessonError("request_reused", REUSED_MESSAGE, details={"request_id": request_id}) from exc
    except LessonError as exc:
        if request_id:
            exc.details.setdefault("request_id", request_id)
            exc.details.setdefault("input", input_state(repository, request_id))
        raise
    except writer_fence.WriterFenceRefusal as refusal:
        _describe_refusal(refusal, repository, None, request_id)
        raise


def _describe_refusal(refusal: BaseException, repository: Any, lesson_id: str | None, request_id: str | None) -> None:
    """Attach to a writer-fence refusal of a lesson step (``details``) its lesson and request id at once, then what
    became of its input (from the outbox, by request id: ``journaled`` words are in the lesson, ``pending`` ones are
    not) and, separately, what *Try again* does. A disposition that cannot be read is said to be unknown
    (``outcome: unknown``), so the screen reconciles the request id as uncertain and never treats the words as
    unjournaled; a retry advice that cannot be read is left out. Reads only."""

    details: dict[str, Any] = {"lesson_id": lesson_id, "request_id": request_id, "input": None}
    refusal.details = details  # type: ignore[attr-defined]
    if request_id:
        try:
            found = I.find(repository, request_id)
        except Exception:  # noqa: BLE001 - the refusal stands; its words' standing is unknown
            LOG.warning("could not read a fence-refused lesson step's input", exc_info=True)
            details["outcome"] = "unknown"
            found = None
        if found is not None:
            details["input"] = str(found["state"])
            details["lesson_id"] = details["lesson_id"] or str(found["lesson_id"])
    if details["lesson_id"] is not None:
        try:
            details["retry"] = retry_kind(repository, str(details["lesson_id"]))
        except Exception:  # noqa: BLE001 - advice only; the refusal and its input's standing stand
            LOG.warning("could not read what Try again does after a fence refusal", exc_info=True)


def _opening_refused(repository: Any, intake: I.Intake, exc: LessonError) -> None:
    """An opening that failed before its lesson row (§5.3, ``open``): a suggestion's lesson already open is settled,
    naming that lesson's open turn; an outage stays pending; any other refusal is returned with its code."""

    if exc.code == "lesson_exists":
        existing = str(exc.details.get("lesson_id") or "")
        with repository.connection() as connection:
            opened = next((turn for turn in store.turns(connection, existing) if turn["action"] == "open"), None)
        with repository.atomic():
            intake.settle(repository.connection(), str(opened["id"]) if opened is not None else None)
    elif exc.code not in _OPEN_STAYS_PENDING:
        intake.refuse(repository, exc.code)


def _open_lesson(vault: Any, repository: Any, *, entry: str, learning_object_ids: Sequence[str] = (),
                 selection: Mapping[str, Any] | None = None, goal_text: str | None = None,
                 clients: Clients, driver: str = "desktop", clock: Clock | None = None,
                 origin: str = "learner_pick", origin_ref: str | None = None,
                 lesson_id: str | None = None, add_topics: Sequence[str] = (),
                 subject_id: str | None = None, preference_id: str | None = None,
                 probe_episode_id: str | None = None, intake: I.Intake | None = None,
                 minted: str | None = None) -> dict[str, Any]:
    """Open a lesson the learner started (TE1: an LO's or a Reader selection's "Teach me this"; TE1b: the
    Start of a router suggestion, ``origin = 'router'`` with the decision id and the lesson id its
    response recorded), build its brief from the ledger and run the teacher's first turn. A failure
    after the lesson is saved carries its id (``LessonError.details``), so the screen resumes it instead
    of opening another.

    ``preference_id`` (instruct hand-off IH7, the owner's decision 2 of Nov 9): a topic's lesson the learner asked for
    through "Something else would help" ("learn this") names its preference, so the brief may read the latest diagnosed
    miss on its topics (:mod:`learnloop.teacher.diagnosed_sources`, behind IH7's switch). Only for a learner's own start
    on a topic: a Reader selection, a typed goal or a suggestion's Start ignores it.

    ``probe_episode_id``: a lesson the learner opened from a diagnostic check ("Teach me this" at its end, "Stop
    diagnosing and teach me" during it) names the check's episode, so the brief carries what the check found
    (:mod:`learnloop.teacher.from_check`) and the open turn names the episode. An episode that doesn't fit is ignored
    with the reason in the open turn's record, never refused; like ``preference_id``, only a learner's own start on a
    topic reads it."""

    require_active(vault)
    if origin not in ("learner_pick", "router"):
        raise LessonError("validation_error", f"unknown lesson origin {origin!r}")
    if origin == "router":
        accepted = _accepted_suggestion(repository, origin_ref, lesson_id)
        entry, learning_object_ids, selection = "learning_object", accepted["learning_object_ids"], None
    else:
        origin_ref, lesson_id = None, None
    if origin != "learner_pick" or entry != "learning_object" or selection:
        preference_id = None
        probe_episode_id = None
    # Teacher TE2 (§11.5): a typed goal resolves to topics before the brief is built.
    typed = None
    if entry == "typed_goal":
        lesson_id = minted or f"les_{new_ulid().lower()}"
        try:
            with PW.working_on(PW.opening_work(lesson_id)):
                typed = TP.plan_open(vault, repository, text=str(goal_text or ""), lesson_id=lesson_id,
                                     add_topics=add_topics, subject_id=subject_id,
                                     client=clients.resolver() if clients.resolver else None, clock=clock)
        except TP.TopicsRefused as exc:
            raise LessonError(exc.code, str(exc)) from exc
        if typed.created:
            # The created topics' own files, not a reload: the step's items stay its inventory's.
            vault = IV.with_learning_objects(vault, [entry["learning_object_id"] for entry in typed.created])
        # A typed goal's lesson is stored with entry 'learning_object' (lessons.entry has no 'typed_goal'; the
        # goal JSON's ``typed`` block says what it was).
        entry, los, how, selected = "learning_object", typed.learning_object_ids, typed.how, None
    else:
        try:
            los, how, selected = resolve_goal(vault, repository, entry=entry, learning_object_ids=learning_object_ids,
                                              selection=selection)
        except LessonRefused as exc:
            raise LessonError(exc.code, str(exc)) from exc
    if origin == "router":
        how = {lo: "the lesson LearnLoop suggested and you started" for lo in los}
    titles = [vault.learning_objects[lo].title for lo in los]
    text = (goal_text or "").strip() or ", ".join(titles)
    lesson_id = lesson_id or minted or f"les_{new_ulid().lower()}"
    constraints = {"max_lesson_cost_usd": vault.config.teacher.max_lesson_cost_usd,
                   "sources_tokens": vault.config.teacher.context.sources_tokens}
    from learnloop.teacher import diagnosed_sources as DS
    from learnloop.teacher.brief import protection_state
    from learnloop.teacher.notes import notes_still_deliverable, your_notes

    # The protection state the brief is built under (ruling R1): read before and after building it, so a
    # change while it is built never stands recorded as the brief's.
    before = protection_state(vault, repository)
    # IH7: filled only while its switch is on and the lesson is a suggestion's or an offer's (the open turn keeps it).
    follow_record: dict[str, Any] = {}
    check_entry, check_record = None, None
    if probe_episode_id:
        from learnloop.teacher.from_check import from_check

        check_entry, check_record = from_check(vault, repository, probe_episode_id=str(probe_episode_id),
                                               learning_object_ids=los)
    brief, book = build_brief(vault, repository, learning_object_ids=los, how=how, goal_text=text,
                              selection=selected, driver=driver, lesson_id=lesson_id, constraints=constraints,
                              notes_provider=your_notes, notes_check=notes_still_deliverable,
                              origin=origin, origin_ref=origin_ref, follow_record=follow_record,
                              preference_ref=preference_id or None,
                              opens_at=utc_now_iso(clock) if preference_id else None, from_check=check_entry)
    if typed is not None:
        brief["goal"]["typed"] = typed.goal
    # No word of the brief (a topic's statement, a misconception, a recap, the goal) quotes a question kept
    # for an exam, whatever topic it is about; the delivered passages keep exam material's own (span) protection.
    reserved = G.reserved_book(vault, repository)
    if reserved.unreadable:
        raise LessonError("protected", "The lesson couldn't start. Try again in a moment.")
    brief = G.screen_context(brief, reserved, skip=frozenset({"sources", "doctrine"}))
    protection = protection_state(vault, repository, brief)
    if before is None or protection is None:
        raise LessonError("protected", "The lesson couldn't start. Try again in a moment.")
    if before["vault"] != protection["vault"]:
        raise LessonError("protection_changed", "The lesson couldn't start. Try starting it again.")
    # The route is resolved before anything is written: a route that isn't ready leaves no lesson (the
    # desktop says nothing was saved; followups batch 5, C).
    client = clients.teacher()
    now = utc_now_iso(clock)
    with repository.atomic():
        connection = repository.connection()
        store.insert_lesson(connection, {
            "id": lesson_id, "driver": driver, "origin": origin, "origin_ref": origin_ref, "entry": entry,
            "goal_text": text, "goal": {**brief["goal"], "capabilities": sorted(capabilities(
                visuals=V.on(vault, clients.figures), episodes=E.on(vault), probes=T2.on(vault)) | {"goal_topics"})},
            "learning_object_ids": los,
            "doctrine_version": DOCTRINE_VERSION, "brief_version": brief["version"],
            "route": getattr(client, "provider_name", None), "model": _model_name(client),
            "algorithm_version": vault.config.algorithms.algorithm_version, "opened_at": now})
        # Review 3, m3: a "learn this" request opens one lesson; the open turn names the one it consumed.
        consumed = DS.consumed_preference(follow_record) if follow_record else None
        opened = store.append_turn(connection, lesson_id=lesson_id, actor="code", action="open", validation="ok",
                          refs={"selection": selected, **({"preference": consumed} if consumed else {}),
                                **({"probe_episode": str(probe_episode_id)} if check_entry is not None else {})},
                          payload={"brief": brief, "book": book.as_dict(), "protection": protection,
                                   **({"sources_follow": follow_record} if follow_record else {}),
                                   **({"from_check": check_record} if check_record is not None else {})},
                          created_at=now)
        if intake is not None:
            # LS3 (§5.3): the opening is journaled with its lesson row and open turn.
            intake.journaled(connection, str(opened["id"]))
    if typed is not None and typed.created:
        _record_goal_los(vault, repository, lesson_id, typed.created, clock=clock)
    state = load_state(repository, lesson_id)
    try:
        with _lesson_spend(vault, repository, state, clock=clock):
            return _teach(vault, repository, state, clients=clients, client=client, help_reply=False, clock=clock)
    except LessonError as exc:
        exc.details.setdefault("lesson_id", lesson_id)
        raise


def _record_goal_los(vault: Any, repository: Any, lesson_id: str, created: Sequence[Mapping[str, Any]], *,
                     clock: Clock | None) -> None:
    """TE2 (§11.5): one ``goal_lo`` ledger entry and one ``goal_lo`` episode row per topic the typed goal added."""

    lesson_state = load_state(repository, lesson_id)
    for topic in created:
        now = utc_now_iso(clock)
        with repository.atomic():
            entry = _append(repository, lesson_state, actor="code", action="goal_lo",
                            refs={"learning_object": topic["learning_object_id"]}, payload=dict(topic), clock=clock)
            if "episodes" in lesson_state.capabilities:
                E.open_episode(repository, lesson=lesson_state.lesson, brief=lesson_state.brief, kind="goal_lo",
                               opened_by=str(entry["id"]), opened_at=now, node_id=None,
                               learning_object_id=str(topic["learning_object_id"]),
                               refs={"created_lo_id": topic["learning_object_id"]})


# =============================================================================
# The learner's actions
# =============================================================================


def recover(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None = None,
            reads: bool = True, builder: V.Builder | None = None, resolver: Callable[[], Any] | None = None) -> "_Outcome | None":
    """Run what an interrupted action left of its last accepted teacher turn (review F9): each effect
    the ledger does not mark done, idempotently, with its reads' results riding with the next call.
    No teacher call. ``reads=False`` (``lesson.view``, which makes no model call at all) leaves the
    turn's read actions, which may retrieve, for the next action, under its spend envelope."""

    entry = state.unexecuted
    if entry is None or state.closed:
        return None
    data = entry.get("payload") or {}
    turn_obj = _recovery_turn(entry)
    outcome = _Outcome()
    done = state.effects_done.setdefault(str(entry["id"]), set())
    # A turn's visual builds a figure (a model call): like its reads, only on an action's own recovery,
    # never on ``lesson.view`` (Reader RW5d P4b).
    with PW.working_on(PW.turn_work(entry["id"])):
        _execute(vault, repository, state, turn_obj, turn_entry=entry, model=_turn_model(state, entry), deferred=True,
                 outcome=outcome, clock=clock, help_reply=bool(data.get("help_reply")), done=done, reads=reads,
                 builder=builder if reads else None, resolver=resolver)
    if str(entry["id"]) in state.executed:
        state.unexecuted = None
    return outcome


def _turn_model(state: LessonState, entry: Mapping[str, Any]) -> str | None:
    """The model that produced an accepted turn: recorded on the turn; a turn accepted
    before it names none, and its lesson's opening model stands in (the only identity it kept)."""

    recorded = (entry.get("payload") or {}).get("model")
    return str(recorded) if recorded else state.lesson.get("model")


#: The steps that wait for a teacher call (the learner's, or code's after a check). A step written as an
#: accepted turn's effect (``refs.turn``: a withdrawn check is one) is part of that turn's action, never a
#: boundary (TE1 F16, followups batch 5 D: resume after a completed help action made one more call).
_CALLS_TEACHER = ("open", "learner_reply", "prediction_answer", "check_result", "check_withdrawn", LIBRARY_LOOKUP)
#: Teacher TE2 (Codex review F4): a probe's result and the learner's "Teach it anyway" wait for the teacher too. A
#: probe retired otherwise (the lesson's close, an unservable item) owes no call: the lesson goes on at the
#: learner's next step. A question that could not be prepared waits for the teacher as well: the learner was told
#: "the lesson goes on without it" and nothing of theirs is pending, so without a teacher call the lesson would sit
#: silent until they typed.
_TE2_CALLS_TEACHER = (PR.RESULT, PR.REFUSED)
_TE2_RETIREMENTS_CALLING_TEACHER = ("teach_anyway",)


def _boundary(entry: Mapping[str, Any]) -> bool:
    """Whether a ledger step waits for a teacher call (it starts an action's calls)."""

    if (entry.get("refs") or {}).get("turn"):
        return False
    if entry["action"] in _TE2_CALLS_TEACHER:
        return True
    if entry["action"] == PR.RETIRED:
        return (entry.get("payload") or {}).get("reason") in _TE2_RETIREMENTS_CALLING_TEACHER
    return entry["action"] in _CALLS_TEACHER or entry["action"] == "learner_stop"


@dataclass
class _PendingCall:
    """The teacher call an interrupted action still owes (``resume`` runs it), with the mode it had."""

    closing: str | None = None
    help_reply: bool = False
    #: A read follow-up (re-review F14): the reads' results ride with it, and its own reads are deferred.
    followup: bool = False
    results: list[dict[str, Any]] = field(default_factory=list)


def _pending_call(state: LessonState) -> _PendingCall | None:
    """The call the ledger still waits for, read from the ledger itself (so it survives a restart and
    clears only when the consuming teacher turn commits): a learner's or code's step with no accepted
    teacher turn after it, with the help mode its reply recorded (re-review F15); or an accepted turn
    whose reads ran but whose follow-up call no accepted turn answered (re-review F14). None: nothing
    waits."""

    refused = False
    accepted: dict[str, Any] | None = None
    for entry in reversed(state.turns):
        action = entry["action"]
        if action == "teacher_turn":
            if entry["validation"] == "ok":
                accepted = entry
                break
            refused = True
        elif not _boundary(entry):
            continue
        elif action == "learner_stop":
            return _PendingCall(closing="learner_stop")
        else:
            data = entry.get("payload") or {}
            return _PendingCall(help_reply=action in ("learner_reply", LIBRARY_LOOKUP) and bool(data.get("help")))
    if accepted is None:
        return _PendingCall() if refused else None
    if _owes_followup(state, accepted):
        return _PendingCall(followup=True, results=[
            {"action": entry["action"], "result": _model_result((entry.get("payload") or {}).get("result"))}
            for entry in state.turns
            if entry["action"] in READ_ACTIONS and (entry.get("refs") or {}).get("turn") == str(accepted["id"])
            and not (entry.get("payload") or {}).get("deferred")])
    return _PendingCall() if refused else None


def _pending_work(state: LessonState) -> str | None:
    """The row that opened the call :func:`_pending_call` finds (LS4 §8.3, its work's key): the learner's or code's
    step, the accepted turn whose reads it follows up, or the first turn refused after the last accepted one. None:
    nothing waits."""

    refused: str | None = None
    for entry in reversed(state.turns):
        if entry["action"] == "teacher_turn":
            if entry["validation"] == "ok":
                return str(entry["id"]) if _owes_followup(state, entry) else refused
            refused = str(entry["id"])
        elif _boundary(entry):
            return str(entry["id"])
    return refused


def _unresolved_work(repository: Any, state: LessonState) -> list[str]:
    """The lesson's logical work no row has answered yet (§8.3), as the keys its receipts carry: the pending teacher
    call, an accepted turn's unexecuted effects, unfinished topic requests, a saved and ungraded answer. Read-only."""

    if state.closed:
        return []
    works: list[str] = []
    pending = _pending_work(state) if awaiting_teacher(state) else None
    if pending is not None:
        works.append(PW.turn_work(pending))
    if state.unexecuted is not None:
        works.append(PW.turn_work(state.unexecuted["id"]))
    finished = {row["refs"].get("offer") for row in state.turns if row["action"] in ("topic_accepted", "topic_refused")}
    works.extend(PW.turn_work(row["id"]) for row in state.turns
                 if row["action"] == "topic_requested" and row["refs"].get("offer") not in finished)
    if state.open_check is not None:
        saved = submission(repository, state, str(state.open_check["check_ref"]))
        if saved is not None and saved.get("attempt_id"):
            works.append(PW.answer_work(saved["attempt_id"]))
    probe = PR.open_probe(state.turns) if T2.lesson_te2(state) else None
    if probe is not None and submission(repository, state, probe.ref) is not None:
        works.append(PW.answer_work(probe.attempt_id))
    return list(dict.fromkeys(works))


def _pending_input_work(repository: Any, state: LessonState) -> list[str]:
    """The lesson's pending inputs as work (§8.3): a typed command's own retrieval or resolution starts before its row
    exists, so its receipts name the request (``input:<id>``). It counts only once a receipt names it, and ends when the
    input is journaled, replaced, discarded or returned by a close (the row is no longer pending). Read-only."""

    from learnloop.db.stores import lesson_inputs as inputs

    if state.closed:
        return []
    with repository.connection() as connection:
        if not inputs.tables_present(connection):
            return []
        return [PW.input_work(row["request_id"]) for row in inputs.pending_of_lesson(connection, state.lesson_id)]


def _owes_followup(state: LessonState, accepted: Mapping[str, Any]) -> bool:
    """Whether ``accepted`` is the first accepted turn of its action, asked for reads, and they ran: its
    reads' results are owed one further call (the structural bound of :func:`_teach_loop`)."""

    turn = _stored_turn(accepted)
    if not any(request.action in READ_ACTIONS for request in turn.requests):
        return False
    if not any(entry["action"] in READ_ACTIONS and (entry.get("refs") or {}).get("turn") == str(accepted["id"])
               for entry in state.turns):
        return False
    index = next(i for i, entry in enumerate(state.turns) if entry["id"] == accepted["id"])
    for entry in reversed(state.turns[:index]):
        if entry["action"] == "teacher_turn" and entry["validation"] == "ok":
            return False
        if _boundary(entry):
            return True
    return False


def view_lesson(vault: Any, repository: Any, lesson_id: str, *, clock: Clock | None = None) -> dict[str, Any]:
    """``lesson.view``: the lesson as the screen shows it, after recovering an interrupted action's
    remaining effects (no model call). Read whatever ``teacher.enabled`` says now: the switch decides
    whether a lesson may open, never whether saved work can be read.

    LS2 (§7.4): its writes (the recovery, a recorded answer's result, a quick question's first serve) are a step's: it
    takes the lesson lock exclusively without waiting, and without it shows the read-only view, which writes nothing."""

    try:
        held = SL.acquire_admitted(repository, wait_s=0, kind="lesson.view", lesson_id=lesson_id)
    except SL.LessonBusy as busy:
        # LS2 (§7.4): a step runs (here or in another process): the read-only view. No recovery, no recorded answer's
        # result, no quick question served; it says a step runs, and on which lesson.
        return view(vault, repository, lesson_id, clock=clock, writes=False,
                    step=_busy_details(busy.holder)["step"])
    except SL.StepLockUnavailable:
        # §7.6: the lock file cannot be opened: views are read-only, writers refused.
        return view(vault, repository, lesson_id, clock=clock, writes=False,
                    step={"running": False, "lesson_id": None, "kind": None, "unavailable": True})
    try:
        # A writing view holds the lock as a step does, so outstanding boundary debts are repaid before its writes. The
        # due-check drain is a step's (it reads the step's item snapshot); a view takes none.
        _repay_debts(vault, repository, clock)
        state = load_state(repository, lesson_id)
        if not state.closed and PR.reconcile_lock_failures(vault, repository, lesson_id, state.turns, clock=clock):
            state = load_state(repository, lesson_id)
        if _view_accounts(repository, state):
            try:
                vault = IV.admit(vault)
            except IV.InventoryUnsettled:
                # An item file is mid-save: this view's accounting could miss it, so it writes nothing.
                return view(vault, repository, lesson_id, clock=clock, writes=False,
                            step={"running": False, "lesson_id": None, "kind": None})
        outcome = recover(vault, repository, state, clock=clock, reads=False)
        return view(vault, repository, lesson_id, outcome=outcome, clock=clock)
    finally:
        held.release()


def _view_accounts(repository: Any, state: LessonState) -> bool:
    """Whether a writing view will write something that reads items for its guards or accounting: an interrupted turn's
    effects, a ready quick question's first serve, or a served one whose recorded answer's result is owed. A closed
    lesson, or one with nothing owed (a question still being prepared, a plain look), reads no items for accounting, so
    its view skips reading every item file."""

    if state.closed:
        return False
    if state.unexecuted is not None:
        return True
    for probe in PR.probes(state.turns):
        if probe.status == "ready":
            return True
        if probe.status == "served" and probe.attempt_id and repository.fetch_practice_attempt(probe.attempt_id):
            return True
    return False


def take_turn(vault: Any, repository: Any, *, lesson_id: str, action: str, payload: Mapping[str, Any],
              clients: Clients, clock: Clock | None = None, token: SL.StepToken | None = None,
              request_id: str | None = None, based_on_seq: int | None = None,
              replaces: str | None = None, after_refusal: str | None = None) -> dict[str, Any]:
    """One learner action on an open lesson (``reply``, ``answer_prediction``, ``answer_check``, ``stop``),
    or ``resume``: run the teacher's turn an outage interrupted (nothing new from the learner). ``close`` (no model
    call) works whatever ``teacher.enabled`` says (switching lessons off never strands an open lesson).

    LS2 (§7.2): every action, Close included, is a lesson step: it holds the vault's lesson lock exclusively, bounded by
    the admission wait (``lesson_busy``, nothing written, while another step runs), and reads the lesson's state, its
    spend included, under it.

    LS3 (§5): with the client's ``request_id`` the input is written to the outbox under the lock before any work, bound
    to its reference (``payload``'s ``check_ref``, ``probe_ref``, ``prediction_ref``) and its revision
    (``based_on_seq``), and its terminal state is written in the transaction of the row it names. The same id again is
    answered from that row once it is terminal (no work, no request); another input under it is ``request_reused``.
    ``replaces``: the returned input these words are sent again for. The view carries ``input`` (what became of it).

    ``after_refusal`` (with ``resume``): the screen going on by itself after a question that could not be prepared,
    naming the refusal's row. That continuation is claimed once, under the lock, in the outbox (its id derives from the
    row, whatever id the client sent), before the teacher is called: a refusal the lesson has moved past, or a
    continuation already claimed (sent, failed or unsaved, from any view or process), does no work, and only the
    learner's Continue goes on."""

    if action != "close":
        require_active(vault)
    if after_refusal is not None:
        if action != "resume":
            raise LessonError("validation_error", f"Unknown lesson action {action!r}.")
        request_id = auto_continue_request(after_refusal)
    if action not in LEARNER_ACTIONS and action not in TE2_LEARNER_ACTIONS:
        raise LessonError("validation_error", f"Unknown lesson action {action!r}.")
    ref, words = I.split(action, payload)
    if request_id and (unbound := I.missing_binding(action, ref, based_on_seq)) is not None:
        # §5.2: an input under a request id names exactly what it answers, so a resend can never attach elsewhere.
        raise LessonError("binding_required", BINDING_MESSAGE,
                          details={"request_id": request_id, "input": None, "missing": unbound, "lesson_id": lesson_id})
    identity = dict(hash_lesson_id=lesson_id, action=action, ref=ref, based_on_seq=based_on_seq, payload=words)
    try:
        if request_id:
            terminal = I.reused_or_terminal(repository, request_id=request_id, replaces=replaces, **identity)
            if terminal is not None:
                return _from_tombstone(vault, repository, terminal, locked=False)
        with _step(repository, kind="lesson.turn", lesson_id=lesson_id, token=token, request_id=request_id):
            # Before the input is written: a refused inventory leaves no outbox row, so the same id may be sent again.
            vault = _step_vault(vault)
            _repay_at_admission(vault, repository, clock)
            intake = None
            if after_refusal is not None and not _may_go_on_after(repository, lesson_id, after_refusal, request_id):
                return view(vault, repository, lesson_id)
            if request_id:
                admitted = I.admit(repository, request_id=request_id, lesson_id=lesson_id, replaces=replaces,
                                   clock=clock, **identity)
                if not isinstance(admitted, I.Intake):
                    return _from_tombstone(vault, repository, admitted, locked=True)
                intake = admitted
            result = _take_turn(vault, repository, lesson_id=lesson_id, action=action, payload=payload,
                                clients=clients, clock=clock, intake=intake, based_on_seq=based_on_seq)
            return _answered(result, repository, request_id)
    except I.InputReused as exc:
        raise LessonError("request_reused", REUSED_MESSAGE, details={"request_id": request_id}) from exc
    except I.ReplacementRefused as exc:
        raise LessonError("replacement_refused", REPLACEMENT_MESSAGE,
                          details={"request_id": request_id, "input": None, "replaces": replaces,
                                   "reason": str(exc)}) from exc
    except LessonError as exc:
        if exc.code in ("lesson_busy", "lessons_unavailable", IV.UNSETTLED_CODE):
            exc.details.setdefault("lesson_id", lesson_id)
            exc.details.setdefault("retry", "repeat")
        if request_id:
            exc.details.setdefault("request_id", request_id)
            exc.details.setdefault("input", input_state(repository, request_id))
        raise
    except writer_fence.WriterFenceRefusal as refusal:
        # LS4 (§8.1's second case): the refusal reaches the host as it is (it reloads the vault), carrying what the
        # screen needs to keep words the lesson already holds out of the composer.
        _describe_refusal(refusal, repository, lesson_id, request_id)
        raise


def _may_go_on_after(repository: Any, lesson_id: str, refusal_turn_id: str, request_id: str) -> bool:
    """Under the lesson lock: whether the automatic continuation after this refusal may run now: the refusal is still
    what the teacher owes a call for, and no view or process has claimed its continuation (an outbox row under its id
    in any state: a pending one is a send that failed or never finished, which only Continue repeats)."""

    if I.find(repository, request_id) is not None:
        return False
    try:
        state = load_state(repository, lesson_id)
    except LessonError:
        return False
    if state.closed or not awaiting_teacher(state):
        return False
    row = _refused_question_waiting(state)
    return row is not None and str(row["id"]) == refusal_turn_id


def _take_turn(vault: Any, repository: Any, *, lesson_id: str, action: str, payload: Mapping[str, Any],
               clients: Clients, clock: Clock | None, intake: I.Intake | None = None,
               based_on_seq: int | None = None) -> dict[str, Any]:
    """:func:`take_turn` under the lesson lock (``intake``: the input's outbox handle, LS3)."""

    state = load_state(repository, lesson_id)
    if not state.closed and PR.reconcile_lock_failures(vault, repository, lesson_id, state.turns, clock=clock):
        # LS2 review fix: a probe stranded while the lock file could not be opened gets its refusal now.
        state = load_state(repository, lesson_id)
    state.intake = intake
    if state.closed:
        return _closed_input(vault, repository, state, action)
    # Today's "Close it" (§11.8) lists every open lesson once TE2 serves, a TE1 lesson left open before the upgrade
    # too, so it closes any of them (Codex review, §11.8 row); the probe actions are a TE2 lesson's only.
    te2_ok = True if action == "close" else _te2_now(vault, state)
    if action in TE2_LEARNER_ACTIONS and not te2_ok:
        raise LessonError("validation_error", f"Unknown lesson action {action!r}.")
    if (T2.lesson_te2(state) and action in ("reply", "answer_prediction", "answer_check")
            and PR.open_probe(state.turns) is not None):
        # §9.1 cold_attempt: while the probe is open, the teacher is silent and nothing else is asked.
        _refuse(repository, state, "probe_open", I.RETURNED_WORDS["probe_open"])
    try:
        with _lesson_spend(vault, repository, state, clock=clock), PW.lesson_action(lesson_id):
            # Before any model call of this action (the teacher's, the grader's, and a recovered turn's
            # reads and visual: Reader RW5d P4b, Codex review F1): ruling R1. Changed, recovery runs only
            # what makes no model call, and the lesson ends.
            changed = protection_changed(vault, repository, state)
            # Close (no teacher call) settles an interrupted turn's optional reads, offers and figure without
            # running them: nothing a retrieval or a resolver can fail on stands between the learner and closing.
            ending = action == "close"
            try:
                recovered = recover(vault, repository, state, clock=clock, reads=not (changed or ending),
                                    builder=None if (changed or ending) else clients.figures, resolver=clients.resolver)
            except Exception as exc:
                if not _refused_by_budget(state, exc):
                    raise
                # The lesson's envelope refused a recovered request (a visual's figure author: Codex
                # review F4): the lesson closes with ``budget``, before the action, as in ``_teach``.
                outcome = _Outcome()
                _record_budget_close(repository, state, exc)
                _close(vault, repository, state, reason="budget", recap=None, clock=clock, outcome=outcome)
                _budget_notice(state, outcome)
                return view(vault, repository, lesson_id, outcome=outcome)
            if state.closed:
                return _closed_input(vault, repository, state, action)
            if changed or (recovered is not None and protection_changed(vault, repository, state)):
                outcome = _Outcome()
                _end_for_protection(vault, repository, state, clock=clock, outcome=outcome)
                return view(vault, repository, lesson_id, outcome=outcome)
            finished_topic = _finish_topic_requests(vault, repository, state, clock=clock, resolver=clients.resolver)
            if finished_topic:
                state.turns = load_state(repository, lesson_id).turns
                vault = IV.with_learning_objects(vault, _accepted_topics(state))
            try:
                result = _learner_action(vault, repository, state, action, payload, clients=clients, clock=clock,
                                         based_on_seq=based_on_seq)
            except _Settled:
                return view(vault, repository, lesson_id)
            if finished_topic:
                result["vault_changed"] = True
            return result
    except ResultNotSaved as exc:
        # LS4 (§8.2): a paid answer that could not be saved is named as it is, never as an outage.
        raise _result_unsaved(repository, lesson_id, PW.RESULT_UNSAVED_LINE) from exc
    except LessonError as exc:
        exc.details.setdefault("lesson_id", lesson_id)
        exc.details.setdefault("retry", retry_kind(repository, lesson_id))
        raise


def _result_unsaved(repository: Any, lesson_id: str, message: str) -> LessonError:
    """LS4 (§8.1, §8.2): the step ended ``result_unsaved``: the answer arrived and was paid for, its capture could not
    commit, its receipt stays ``started`` (so the lesson reads the work's outcome as unknown), and nothing was sent
    again. What *Try again* does is read as for any failure (a read only; a busy database reads as ``resume``)."""

    try:
        retry = retry_kind(repository, lesson_id)
    except Exception:  # noqa: BLE001 - the database that refused the capture may refuse this read too
        retry = "resume"
    return LessonError(PW.RESULT_UNSAVED, message, details={"lesson_id": lesson_id, "retry": retry})


def _reloaded(repository: Any, state: LessonState) -> LessonState:
    """The lesson read again from the ledger, keeping this action's input handle (LS3). The spend gate is not carried,
    as before (refactor ledger: a budget refusal after such a reload is not read as the budget's)."""

    fresh = load_state(repository, state.lesson_id)
    fresh.intake = state.intake
    return fresh


def _named_offer(turns: Sequence[Mapping[str, Any]], text: str) -> tuple[str, Mapping[str, Any]] | None:
    """A typed command (*Library t7*, *Add t7*, *Skip t7*) and the topic offer it names, whatever the offer's status (the
    writer's own rule, ``topics.offer_decision``, finds only offers that can be decided)."""

    words = text.casefold().split()
    if len(words) != 2 or words[0] not in ("library", "add", "skip"):
        return None
    return next(((words[0], entry) for entry in turns
                 if entry["action"] == "topic_offer" and words[1] == f"t{entry['seq']}"), None)


def _refused_question_waiting(state: LessonState) -> Mapping[str, Any] | None:
    """The refusal's row when the step the teacher owes a call for is a question that could not be prepared."""

    pending = _pending_work(state)
    row = next((entry for entry in state.turns if str(entry["id"]) == pending), None) if pending else None
    return row if row is not None and row["action"] == PR.REFUSED else None


#: The outbox id of the one automatic continuation a refused question may have, keyed by its refusal's row (unique in
#: the vault): whichever view or process asks first claims it, durably, before the teacher is called.
AUTO_CONTINUE_PREFIX = "auto_continue_"


def auto_continue_request(refusal_turn_id: str) -> str:
    return f"{AUTO_CONTINUE_PREFIX}{refusal_turn_id}"


def _refused_question_view(repository: Any, state: LessonState) -> dict[str, Any] | None:
    """What the screen needs to go on after a refused question by itself: the question's ref (which the screen saw
    being prepared), the refusal's row (the continuation's key), and whether that continuation was already claimed,
    in this view or any other (then only Continue goes on)."""

    row = _refused_question_waiting(state)
    if row is None:
        return None
    return {"probe_ref": str((row.get("payload") or {}).get("probe_ref") or ""), "turn": str(row["id"]),
            "claimed": I.find(repository, auto_continue_request(str(row["id"]))) is not None}


def awaiting_teacher(state: LessonState) -> bool:
    """A recorded step waits for the teacher (a reply, an answer's result, a read's follow-up): the lesson's
    ``resume`` answers it (Continue after a restart sends it, nothing is retyped)."""

    if state.closed or (T2.lesson_te2(state) and PR.open_probe(state.turns) is not None):
        return False
    return _pending_call(state) is not None


def retry_kind(repository: Any, lesson_id: str) -> str:
    """What *Try again* does after a failed action: ``resume`` when the lesson recorded a step that waits for
    the teacher (or an accepted turn whose effects did not all run), else ``repeat``: nothing of the failed action was
    recorded (an Add whose topic check failed before the learner's decision was written), so the same action is sent
    again."""

    try:
        state = load_state(repository, lesson_id)
    except LessonError:
        return "repeat"
    return "resume" if (state.unexecuted is not None or awaiting_teacher(state)) else "repeat"


def _learner_action(vault: Any, repository: Any, state: LessonState, action: str, payload: Mapping[str, Any], *,
                    clients: Clients, clock: Clock | None, based_on_seq: int | None = None) -> dict[str, Any]:
    if action == "resume":
        pending = _pending_call(state)
        if pending is None:
            # LS3 (§5.3): nothing waits: done, naming the lesson's last row.
            with repository.atomic():
                _acknowledge(repository, state, state.turns[-1] if state.turns else None, I.DONE)
            return view(vault, repository, state.lesson_id)
        return _teach(vault, repository, state, clients=clients, client=clients.teacher(),
                      help_reply=pending.help_reply, clock=clock, closing=pending.closing,
                      followup=pending.followup, results=pending.results)
    if action == "close":
        # TE2 (§11.8): Today's "Close it": the lesson closes as learner_stop, its delayed checks committed, with no
        # teacher call (no recap). LS3: its input is done in the close's own transaction (``_close``).
        _append(repository, state, actor="learner", action="learner_stop", payload={"from": "continue_card"},
                clock=clock)
        outcome = _Outcome()
        _close(vault, repository, state, reason="learner_stop", recap=None, clock=clock, outcome=outcome)
        return view(vault, repository, state.lesson_id, outcome=outcome)
    if action == "answer_probe":
        return _answer_probe(vault, repository, state, payload, clients=clients, clock=clock)
    if action == "teach_anyway":
        probe = PR.unanswered(state.turns)
        named = payload.get("probe_ref")
        if probe is None or probe.status == "served" or (named and str(named) != probe.ref):
            if state.intake is None and not named:
                raise LessonError("validation_error", "There is no question being prepared.")
            _refuse(repository, state, "stale_probe", I.RETURNED_WORDS["stale_probe"])
        PR.retire(vault, repository, state.lesson, state.turns, probe, reason="teach_anyway", clock=clock,
                  on_retired=lambda connection, row_id: _acknowledge(repository, state, {"id": row_id}, I.DONE))
        state = _reloaded(repository, state)
        return _teach(vault, repository, state, clients=clients, client=clients.teacher(), help_reply=False,
                      clock=clock)
    if action == "stop":
        with repository.atomic():
            _acknowledge(repository, state, _append(repository, state, actor="learner", action="learner_stop",
                                                    payload={}, clock=clock))
        client = clients.teacher()
        return _teach(vault, repository, state, clients=clients, client=client, help_reply=False, clock=clock,
                      closing="learner_stop")
    if action == "reply":
        text = str(payload.get("text") or "").strip()
        if not text:
            _refuse(repository, state, "empty", I.RETURNED_WORDS["empty"], code="validation_error")
        if _newer_output(state, based_on_seq):
            # §5.2: newer output exists past the revision the learner wrote against: they read it first.
            _refuse(repository, state, "stale_revision", I.RETURNED_WORDS["stale_revision"])
        named = _named_offer(state.turns, text)
        if named is not None and state.intake is not None and named[1]["payload"].get("status") != "pending":
            # §5.2: a command naming an offer that cannot be decided (the library matched it, or it was unavailable).
            _refuse(repository, state, "stale_offer", I.RETURNED_WORDS["stale_offer"])
        decision = TP.offer_decision(state.turns, text)
        if decision is not None:
            verb, offer = decision
            return _topic_decision(vault, repository, state, verb, offer, clients=clients, clock=clock, command=text)
        help_request = state.open_check is not None
        with repository.atomic():
            _acknowledge(repository, state, _append(repository, state, actor="learner", action="learner_reply",
                                                    payload={"text": text, "help": help_request}, clock=clock))
        if help_request:
            _record_help(repository, state, text, clock=clock)
        client = clients.teacher()
        return _teach(vault, repository, state, clients=clients, client=client, help_reply=help_request, clock=clock)
    if action == "answer_prediction":
        named = payload.get("prediction_ref")
        if state.open_prediction is None or (named and str(named) != state.open_prediction_ref):
            if state.intake is None and state.open_prediction is None:
                raise LessonError("validation_error", "There is no open prediction.")
            # §5.2: an answer typed against one prediction never attaches to another opened since.
            _refuse(repository, state, "stale_prediction", I.RETURNED_WORDS["stale_prediction"])
        with repository.atomic():
            _acknowledge(repository, state, _append(
                repository, state, actor="learner", action="prediction_answer",
                payload={"answer": str(payload.get("answer") or ""), "node": state.open_prediction.get("node")},
                clock=clock))
        state.open_prediction, state.open_prediction_ref = None, None
        client = clients.teacher()
        return _teach(vault, repository, state, clients=clients, client=client, help_reply=False, clock=clock)
    # answer_check
    return _answer_check(vault, repository, state, payload, clients=clients, clock=clock)


def _topic_decision(vault: Any, repository: Any, state: LessonState, verb: str, offer: Mapping[str, Any], *,
                    clients: Clients, clock: Clock | None, command: str = "") -> dict[str, Any]:

    refs = {"offer": offer["id"]}
    data = offer["payload"]
    def settled(current: LessonState) -> Mapping[str, Any] | None:
        return next((row for row in current.turns if row["action"] in ("topic_requested", "topic_declined",
                                                                         "topic_refused")
                     and row["refs"].get("offer") == offer["id"]), None)

    if settled(state) is not None:
        return _offer_settled(vault, repository, state, verb, settled(state))
    # LS4 (§8.3): a command's own retrieval or resolution runs before its row exists: its receipts name the request.
    work = PW.input_work(state.intake.request_id) if state.intake is not None else None
    if verb == "library":
        lookup = ActionRequestV1(action="find_sources", query=data["phrase"], intent="explain")
        with PW.working_on(work):
            result = _read_action(vault, repository, state, lookup, model=state.lesson.get("model"))
        with repository.atomic():
            # The learner pressed a command, not words of their own: the exact command and the offer it names
            # are journaled as an action. The query is the teacher's offered phrase (code data), never cited as the
            # learner's text (``LEARNER_TEXT_ACTIONS`` leaves this action out).
            looked_up = _append(
                repository, state, actor="learner", action=LIBRARY_LOOKUP, refs=refs,
                payload={"command": command, "query": data["phrase"], "help": bool(state.open_check)}, clock=clock)
            _acknowledge(repository, state, looked_up)
            _settle_matching_commands(repository, state, verb, offer["id"], looked_up)
            if state.open_check:
                _record_help(repository, state, command, clock=clock)
            entry = _append(repository, state, actor="code", action="find_sources", refs=refs,
                            payload={"request": lookup.model_dump(), "result": result, "deferred": True}, clock=clock)
        state.pending_results.append({"turn_id": entry["id"], "action": "find_sources", "result": _model_result(result)})
        return _teach(vault, repository, state, clients=clients, client=clients.teacher(),
                      help_reply=bool(state.open_check), clock=clock)
    if verb == "add":
        # C0b reuses its resolution when the catalog is unchanged. A topic added since the offer may now match.
        from learnloop.teacher.actions import resolve_offer

        request = CreateGoalLo(action="create_goal_lo", **{k: data[k] for k in ("phrase", "title", "statement", "anchors")})
        with PW.working_on(work):
            checked = resolve_offer(vault, repository, state, request,
                                    client=clients.resolver() if clients.resolver else None, clock=clock)
        if checked["status"] == "unavailable" and checked.get("reason") != "too_large":
            raise LessonError("plan_unavailable", "LearnLoop could not check the current topics. Try again.")
    with repository.atomic():
        current = load_state(repository, state.lesson_id)
        # Under the lesson lock nothing else decides the offer or closes the lesson meanwhile (LS2); were it to,
        # the input is settled or refused below, outside this transaction.
        late = current.closed or settled(current) is not None
        if not late and verb == "add" and checked != data:
            # LS3: the command was consumed (the resolution changed): journaled, naming the refusal.
            refused = _append(
                repository, current, actor="code", action="topic_refused", refs=refs,
                payload={"reason": checked.get("reason") or checked["status"],
                         "message": TP.TOO_LARGE_LINE if checked.get("reason") == "too_large" else
                         "The topic resolution changed. Ask the teacher to check the topic again."}, clock=clock)
            _acknowledge(repository, state, refused)
            _settle_matching_commands(repository, current, verb, offer["id"], refused)
            return view(vault, repository, state.lesson_id)
        if not late:
            decided = _append(
                repository, current, actor="learner", action="topic_declined" if verb == "skip" else "topic_requested",
                refs=refs, payload={"phrase": data["phrase"]}, clock=clock)
            _acknowledge(repository, state, decided)
            _settle_matching_commands(repository, current, verb, offer["id"], decided)
    if late:
        current = load_state(repository, state.lesson_id)
        current.intake = state.intake
        if current.closed:
            return _closed_input(vault, repository, current, "reply")
        return _offer_settled(vault, repository, current, verb, settled(current))
    outcome = _Outcome()
    if verb == "add":
        outcome.vault_changed = _finish_topic_requests(vault, repository, current, clock=clock, recheck=False)
    if outcome.vault_changed:
        vault = IV.with_learning_objects(vault, _accepted_topics(load_state(repository, state.lesson_id)))
    return view(vault, repository, state.lesson_id, outcome=outcome)


def _settle_matching_commands(repository: Any, state: LessonState, verb: str, offer_id: str,
                              row: Mapping[str, Any]) -> None:
    """Inside the transaction that journals a topic decision (LS4, the second review): every other pending input of
    the lesson that sends exactly this decision (the same command on the same offer, from another window, or an earlier
    request interrupted during its retrieval or resolution) is settled naming the row, as identical answers are
    journaled with the answer that records them, so its started work no longer reads unknown. The command is read
    against the lesson at its saved revision (``based_on_seq``): the offer must already have existed then; an input
    without a provable binding, other words, another offer and the opposite decision are left as they are."""

    from learnloop.db.stores import lesson_inputs as inputs

    connection = repository.connection()
    if not inputs.tables_present(connection):
        return
    own = state.intake.request_id if state.intake is not None else None
    for pending in inputs.pending_of_lesson(connection, state.lesson_id):
        if pending["request_id"] == own or pending["action"] != "reply" or pending.get("based_on_seq") is None:
            continue  # another input, or one whose binding to the lesson's revision cannot be proven
        # The command is resolved against the lesson as its words were written (its saved revision): an offer that did
        # not exist then is not what those words named.
        written_against = [turn for turn in state.turns if int(turn["seq"]) <= int(pending["based_on_seq"])]
        named = _named_offer(written_against, str((pending.get("payload") or {}).get("text") or ""))
        if named is not None and named[0] == verb and str(named[1]["id"]) == str(offer_id):
            I.resolve_other(connection, pending["request_id"], I.SETTLED, str(row["id"]))


def _offer_settled(vault: Any, repository: Any, state: LessonState, verb: str,
                   decision: Mapping[str, Any]) -> dict[str, Any]:
    """The offer a command names is already decided (§5.3): the same decision (an Add already requested or consumed, a
    Skip already declined; a Library lookup on any decided offer) is ``settled`` naming that row; another decision (Add
    after Skip, Skip after Add) is ``returned`` ``stale_offer``. Without a request id the lesson as it stands."""

    if state.intake is None:
        return view(vault, repository, state.lesson_id)
    same = verb == "library" or (verb == "skip") == (decision["action"] == "topic_declined")
    if not same:
        _refuse(repository, state, "stale_offer", I.RETURNED_WORDS["stale_offer"])
    with repository.atomic():
        _acknowledge(repository, state, decision, I.SETTLED)
    return view(vault, repository, state.lesson_id)


def _published(vault: Any, state: LessonState, offer: Mapping[str, Any]) -> bool:
    """Whether this request already wrote its topic (the writer records the lesson as its goal and the learner's
    phrase in the LO's provenance): finishing it only synchronizes; a request that wrote nothing must check the
    catalog again first."""

    phrase = " ".join(str(offer["payload"]["phrase"]).casefold().split())
    for learning_object in vault.learning_objects.values():
        provenance = getattr(learning_object, "provenance", None)
        fields = (provenance if isinstance(provenance, dict) else provenance.model_dump()
                  if hasattr(provenance, "model_dump") else {})
        if (learning_object.status == "active" and fields.get("goal_id") == state.lesson_id
                and " ".join(str(fields.get("learner_text") or "").casefold().split()) == phrase):
            return True
    return False


def _finish_topic_requests(vault: Any, repository: Any, state: LessonState, *, clock: Clock | None,
                           resolver: Callable[[], Any] | None = None, recheck: bool = True) -> bool:
    """Finish durable learner decisions. Retrying the same C0b request names the same vault object. A
    request interrupted before it published anything is checked against the catalog as it is now (``recheck``; the
    Add that recorded it a moment ago has just checked): a topic added meanwhile elsewhere refuses it, so recovery
    never creates a duplicate."""
    completed = {row["refs"]["offer"] for row in state.turns if row["action"] in ("topic_accepted", "topic_refused")}
    wanted = {row["refs"]["offer"] for row in state.turns if row["action"] == "topic_requested"} - completed
    if not wanted:
        return False
    changed = False
    for offer in list(state.turns):
        if offer["id"] not in wanted:
            continue
        refs = {"offer": offer["id"]}
        requested = next(row for row in state.turns if row["action"] == "topic_requested"
                         and row["refs"].get("offer") == offer["id"])
        with PW.working_on(PW.turn_work(requested["id"])):
            changed = _finish_topic_request(vault, repository, state, offer, refs, clock=clock, resolver=resolver,
                                            recheck=recheck) or changed
    return changed


def _finish_topic_request(vault: Any, repository: Any, state: LessonState, offer: Mapping[str, Any],
                          refs: Mapping[str, Any], *, clock: Clock | None, resolver: Callable[[], Any] | None,
                          recheck: bool) -> bool:
    """One learner decision of :func:`_finish_topic_requests`; whether it wrote its topic."""

    if recheck and not _published(vault, state, offer):
        from learnloop.teacher.actions import resolve_offer

        data = offer["payload"]
        checked = resolve_offer(vault, repository, state, CreateGoalLo(
            action="create_goal_lo", **{k: data[k] for k in ("phrase", "title", "statement", "anchors")}),
            client=resolver() if resolver else None, clock=clock)
        if checked["status"] == "unavailable" and checked.get("reason") != "too_large":
            return False  # an outage: the decision stands and is finished by a later action
        if checked != data:
            _append(repository, state, actor="code", action="topic_refused", refs=refs,
                    payload={"reason": checked.get("reason") or checked["status"],
                             "message": "Your library changed before this topic was added, so it wasn't added. "
                                        "Ask the teacher to check the topic again."}, clock=clock)
            return False
    try:
        topic = TP.create_offered_topic(vault, repository, state, offer, clock=clock)
    except TP.TopicsRefused as exc:
        _append(repository, state, actor="code", action="topic_refused", refs=refs,
                payload={"reason": exc.code, "message": str(exc)}, clock=clock)
        return False
    with repository.atomic():
        current = load_state(repository, state.lesson_id)
        if any(row["action"] == "topic_accepted" and row["refs"].get("offer") == offer["id"] for row in current.turns):
            return True
        _append(repository, current, actor="code", action="topic_accepted", refs=refs,
                payload={"learning_object_id": topic["learning_object_id"]}, clock=clock)
        if not any(row["action"] == "goal_lo" and row["payload"]["learning_object_id"] == topic["learning_object_id"]
                   for row in current.turns):
            _record_goal_los(vault, repository, current.lesson_id, [topic], clock=clock)
    return True


def _record_help(repository: Any, state: LessonState, text: str, *, clock: Clock | None) -> None:
    """Help while a check is open (§12): one ``help_assists`` row (surface ``tutor``); never evidence."""

    import hashlib

    from learnloop.db.stores.help_assists import insert_assist

    assert state.open_check is not None
    now = utc_now_iso(clock)
    with repository.atomic():
        insert_assist(repository.connection(), {
            "id": f"ha_{new_ulid().lower()}", "surface": "tutor", "assist_kind": "hint",
            "practice_item_id": state.open_check["item_id"], "chooser": "learner_pick", "shown": 1,
            "work_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(), "work_chars": len(text),
            "strategy": f"lesson:{state.lesson_id}", "requested_at": now, "shown_at": now,
        })


def _answer_check(vault: Any, repository: Any, state: LessonState, payload: Mapping[str, Any], *, clients: Clients,
                  clock: Clock | None) -> dict[str, Any]:

    open_check = state.open_check
    answer = str(payload.get("answer") or "").strip()
    named = payload.get("check_ref")
    if open_check is None or (named and str(named) != str(open_check["check_ref"])):
        if state.intake is None and open_check is None:
            raise LessonError("validation_error", "Reopen the lesson and answer the question it shows.")
        _answered_already(repository, state, "check_answer", "check_ref", named,
                          _normalized_submission(payload, thinking=True), "stale_check")
    if not answer:
        _refuse(repository, state, "empty", "Write an answer first.", code="validation_error")
    tap = payload.get("tap")
    tap = int(tap) if tap is not None and int(tap) in (1, 2, 3, 4, 5) else None
    thinking = str(payload.get("thinking") or "").strip() or None
    # Graded and applied against the items as read now, pinned: the feedback's boundary after grading refreshes the
    # step's view, and must not change the contract this answer is graded under.
    graded = IV.pinned(IV.at_boundary(vault))
    item = graded.practice_items.get(open_check["item_id"])
    if item is None:
        raise LessonError("not_found", "Couldn’t open the question. Reopen the lesson to try again.")
    # The learner's answer turn commits with its grade, below: a grade that fails leaves no
    # turn, so *Submit answer* again records one answer, not a second beside a stranded first. A turn an earlier
    # build wrote before grading (and left behind when the grade failed) is that one answer: the retry grades under
    # its attempt reference and appends none.
    # An answer is graded under one attempt id bound to its exact text. The submission is saved under the
    # check's identity before the grader is called (the reopened lesson shows it), and the grade under the answer's
    # (``CK.grade_answer``), so a crash before the answer's write costs no second grade of the same text. The same text
    # again reuses its attempt id (a saved submission's, or a stranded turn's that an earlier build wrote); edited text
    # is a new revision with its own attempt id, journaled beside the stranded one, so the transcript shows what was
    # graded.
    attempt_id = _bound_attempt(repository, state, "check_answer", "check_ref", open_check["check_ref"], answer)
    record = {"attempt_id": attempt_id, "answer": answer, "thinking": thinking, "tap": tap}
    saved_before = submission(repository, state, open_check["check_ref"])
    _save_submission(repository, state, open_check["check_ref"], {**record, **_submitted_by(state, saved_before, record)})
    # The answer's record at its acceptance, before grading (best effort; no decision reads it).
    from learnloop.attempts import evidence_capture

    record_id = evidence_capture.at_lesson_check(graded, repository, lesson_id=state.lesson_id,
                                                 check_ref=open_check["check_ref"], item=item, answer=answer,
                                                 clock=clock)
    # The blind grader sees the answer only: never the thinking note, the lesson or the learner's history.
    grading_client = clients.grading()
    try:
        with PW.working_on(PW.answer_work(attempt_id)):
            grade, run_id = CK.grade_answer(graded, repository, grading_client, item=item, attempt_id=attempt_id,
                                            answer=answer, clock=clock)
    except ResultNotSaved as exc:
        # LS4 (§8.2): before the broad handler below; the submission stays saved, its grade's outcome unknown.
        raise _result_unsaved(repository, state.lesson_id, PW.GRADE_UNSAVED_LINE) from exc
    except Exception as exc:  # noqa: BLE001 - the check stays open; the learner can submit again
        if _refused_by_budget(state, exc):
            return _close_for_budget_keeping_answer(
                vault, repository, state, exc, action="check_answer", key="check_ref", ref=open_check["check_ref"],
                refs={"item": item.id}, answer={"answer": answer, "thinking": thinking, "tap": tap}, clock=clock)
        raise LessonError("grading_unavailable", "Couldn’t check your answer. Select Submit answer again.") from exc
    max_points = max(int(getattr(graded.rubric_for_item(item), "max_points", 1) or 1), 1)
    correctness = max(0.0, min(1.0, float(grade.rubric_score) / max_points))
    hedges = [row.get("learner_confidence") for row in grade.evidence_rows
              if row.get("learner_confidence") in ("hedged", "confident")]
    hedge = None if not hedges else ("hedged" if "hedged" in hedges else "confident")
    node_id = str(open_check["check"]["node"])
    lo = str(item.learning_object_id)
    retained = _latest_forecast(state, "lesson_step_retained", node_id)
    # The pool's forecaster is the one that made the forecast being mixed in (its doctrine and model).
    family = str((retained or {}).get("family") or _family_of(state.lesson.get("model")))
    correct_forecast = _latest_forecast(state, "lesson_check_correct", open_check["check_ref"])
    prepared = CK.prepare_check_attempt(graded, repository, item=item, attempt_id=attempt_id, answer=answer,
                                        grade=grade, grading_source=clients.grading_source, grading_run_id=run_id,
                                        tap=tap, clock=clock, evidence_submission_id=record_id)
    # After the grader returned: one view for the feedback's screening, its accounting and the reference's candidates,
    # so an item written while the grader waited is accounted if the feedback states its answer.
    shown = IV.at_boundary(vault)
    # The inline grader's feedback is shown (and read by the teacher) only when it quotes no question kept for an
    # exam or held out (teacher exam-question guard); the grade stands either way. Read before the write lock.
    feedback = G.shown_feedback(grade.feedback_md, G.reserved_book(shown, repository))
    # The weighing, its recorded prior and the check's own application read one state: another
    # process's grade on this learning object commits wholly before the weighing or after the check is recorded.
    # The check's instant is read under the writer lock and is its attempt's too: an answer another process applied
    # while this one waited for the lock is before the check, by its stamp as by the state the check read.
    with repository.atomic():
        current = load_state(repository, state.lesson_id)
        if (current.closed or current.open_check != open_check
                or repository.fetch_practice_attempt(attempt_id) is not None):
            raise LessonError("stale_check", "This question closed. Reopen the lesson to see what’s next.")
        as_of = utc_now_iso(clock)
        recorded = _answer_turn(current.turns, "check_answer", "check_ref", open_check["check_ref"], answer)
        if recorded is None or str((recorded.get("refs") or {}).get("attempt") or "") != attempt_id:
            recorded = _append(repository, state, actor="learner", action="check_answer",
                               refs={"item": item.id, "attempt": attempt_id},
                               payload={"check_ref": open_check["check_ref"], "answer": answer, "thinking": thinking,
                                        "tap": tap}, clock=clock)
        # LS3 (§5.3): the answer row, in the grade's transaction (and the earlier request that saved this answer).
        _acknowledge_answer(repository, state, recorded, action="check_answer", key="check_ref",
                            ref=open_check["check_ref"], submitted=_normalized_submission(record, thinking=True))
        reference = None
        if retained is not None:
            # The node closed before this answer: its reference reads the draw committed when it closed (none for a
            # node closed below TE6's tag), never a draw taken now under a tag its forecast was not made at.
            committed = DG.check_of(repository, state.lesson_id, node_id)
            reference = CK.cold_reference(shown, repository, lo, lesson_id=state.lesson_id, node_id=node_id,
                                          exclude=_lesson_shown(shown, state),
                                          lesson_item_ids=[c["minted_item_id"] for c in state.checks
                                                           if c.get("minted_item_id")],
                                          prior_nodes=_landed_before(state, node_id),
                                          draw=(committed.draw or None) if committed is not None else None,
                                          fixed=_fixed_allocation(state))
        mass = CK.check_mass(graded, repository, learning_object_id=lo, tap=tap, hedge=hedge, correctness=correctness,
                             item=item, as_of=as_of, p_teacher_retained=(retained or {}).get("p"), family=family,
                             reference=reference)
        CK.record_answered_check(
            graded, repository, lesson_id=state.lesson_id, node_id=node_id, check_ref=open_check["check_ref"],
            item=item, prepared=prepared, tap=tap, mass=mass, created_at=as_of,
            forecast_correct_key=(correct_forecast or {}).get("key"),
            forecast_retained_key=(retained or {}).get("key"), clock=FrozenClock(_parse_utc(as_of)))
        # The result closes the check in the same transaction: a stop after the grade cannot leave the check open
        # for a second grade of the same answer.
        result = {"check_ref": open_check["check_ref"], "correctness": correctness,
                  "result": "right" if correctness >= 1.0 else ("wrong" if correctness <= 0.0 else "partly right"),
                  "grader_feedback": feedback, "hedge": hedge, "mass_applied": mass["mass_applied"],
                  "attempt_id": attempt_id, "unanchored": not bool(open_check["check"].get("anchors"))}
        account = _display_account(vault, repository, state, clock=clock)
        if account is not None:
            # TE8a: the feedback the feed shows beside the result is a display, accounted in this transaction.
            result[EXPOSURE_KEY] = account(feedback or "", vault_now=shown)
        _append(repository, state, actor="code", action="check_result", refs={"attempt": attempt_id, "item": item.id},
                payload=result, clock=clock)
        # The DERIVED weight tables are refreshed in the answer's own transaction, so no crash leaves an
        # answered check the tables do not describe (the rebuild's bound, the latest answered check, is this one).
        _update_weight_state(vault, repository)
    _drop_submission(repository, state, open_check["check_ref"])
    if "episodes" in state.capabilities:
        # TE2-log: a detour on this node closes at its re-check (its own savepoint; never blocks the answer).
        E.close_episodes(repository, state.lesson_id, closed_at=as_of, reason="rechecked", node_id=node_id,
                         kind="detour", outcome={"recheck_attempt_id": attempt_id, "outcome_correctness": correctness})
    state.open_check = None
    state.checks.append({"check_ref": result["check_ref"], "status": "answered", "minted_item_id": item.id})
    return _teach(vault, repository, state, clients=clients, client=clients.teacher(), help_reply=False, clock=clock)


def _answer_probe(vault: Any, repository: Any, state: LessonState, payload: Mapping[str, Any], *, clients: Clients,
                  clock: Clock | None) -> dict[str, Any]:
    """TE2 (§11.3): the learner's answer to the open probe, graded blind (the answer only), recorded as a
    ``diagnostic_probe`` attempt with the attempt id its forecast is bound to; then the teacher reads the result."""

    probe = PR.open_probe(state.turns)
    answer = str(payload.get("answer") or "").strip()
    named = payload.get("probe_ref")
    if probe is None or (named and str(named) != probe.ref):
        if state.intake is None and probe is None:
            raise LessonError("validation_error", "There is no open question.")
        _answered_already(repository, state, PR.ANSWER, "probe_ref", named,
                          _normalized_submission(payload, thinking=False), "stale_probe")
    if not answer:
        _refuse(repository, state, "empty", "Write an answer first (what you can is fine).", code="validation_error")
    tap = payload.get("tap")
    tap = int(tap) if tap is not None and int(tap) in (1, 2, 3, 4, 5) else None
    # Saved before the grader is called (the reopened lesson shows it); the grade is saved under the
    # answer's identity (``CK.grade_answer``), so a crash before the write costs no second grade of the same text.
    record = {"attempt_id": probe.attempt_id, "answer": answer, "tap": tap}
    saved_before = submission(repository, state, probe.ref)
    _save_submission(repository, state, probe.ref, {**record, **_submitted_by(state, saved_before, record)})
    try:
        # The learner's answer turn commits with the grade, inside ``record_answer``'s one transaction: a grade that
        # fails leaves no turn, and the retry records one. LS3: the input is journaled there, naming that turn.
        with PW.working_on(PW.answer_work(probe.attempt_id)):
            PR.record_answer(vault, repository, state.lesson, probe, answer=answer, tap=tap,
                             grading_client=clients.grading(), grading_source=clients.grading_source, clock=clock,
                             taught=_taught(state), account=_display_account(vault, repository, state, clock=clock),
                             on_answer=lambda _connection, row_id: _acknowledge_answer(
                                 repository, state, {"id": row_id}, action=PR.ANSWER, key="probe_ref", ref=probe.ref,
                                 submitted=_normalized_submission(record, thinking=False)))
    except ResultNotSaved as exc:
        # LS4 (§8.2): before the broad handler below; the submission stays saved, its grade's outcome unknown.
        raise _result_unsaved(repository, state.lesson_id, PW.GRADE_UNSAVED_LINE) from exc
    except PR.StaleProbe as exc:
        raise LessonError("stale_probe", str(exc)) from exc
    except LessonError:
        raise
    except Exception as exc:  # noqa: BLE001 - the probe stays open; the learner can submit again
        if _refused_by_budget(state, exc):
            return _close_for_budget_keeping_answer(
                vault, repository, state, exc, action=PR.ANSWER, key="probe_ref", ref=probe.ref,
                refs={"item": probe.item_id}, answer={"answer": answer, "tap": tap}, clock=clock)
        raise LessonError("grading_unavailable", "Couldn’t check your answer. Select Submit answer again.") from exc
    _drop_submission(repository, state, probe.ref)
    # No weight-state refresh: the DERIVED weight tables describe the ledgers through the latest answered lesson
    # check (TE1 as built), and a probe is no check; the next check's refresh and every rebuild read it as of then.
    state = _reloaded(repository, state)
    return _teach(vault, repository, state, clients=clients, client=clients.teacher(), help_reply=False, clock=clock)


def _submitted_by(state: LessonState, saved: Mapping[str, Any] | None, record: Mapping[str, Any]) -> dict[str, str]:
    """LS3 (§13.5): a saved, ungraded answer names the request that saved it, so the close that keeps it unassessed
    journals that request (§5.3, ``close``). A call without a request id that sends exactly the saved submission again
    keeps that request's ownership (an optional transport id never erases a durable one)."""

    if state.intake is not None:
        return {"request_id": state.intake.request_id}
    owner = _owner_of(saved, record)
    return {"request_id": owner} if owner else {}


def _owner_of(saved: Mapping[str, Any] | None, record: Mapping[str, Any]) -> str | None:
    """The request that saved ``saved``, when ``record`` is exactly that submission (attempt and request aside)."""

    if not saved or not saved.get("request_id"):
        return None
    fields = [k for k in record if k not in ("attempt_id", "request_id")]
    return str(saved["request_id"]) if all(saved.get(k) == record.get(k) for k in fields) else None


def _acknowledge_answer(repository: Any, state: LessonState, row: Mapping[str, Any], *, action: str, key: str,
                        ref: str, submitted: Mapping[str, Any], by_this_action: bool = True) -> None:
    """Inside the transaction that records an answer (its grade, or its keeping unassessed at a close): this action's
    input is journaled with the answer row, and so is every other pending input of the lesson that holds this very
    submission for this question (a request whose grading failed before, a second window's, the owner a call without an
    id sent again), so no owner of identical, recorded words is left pending or later returned as unused.
    ``by_this_action`` False (a close keeping a saved answer): this action's own input is not this answer's, unless it
    holds this very submission (then it is journaled with it like the others)."""

    from learnloop.db.stores import lesson_inputs as inputs

    if by_this_action:
        _acknowledge(repository, state, row)
    connection = repository.connection()
    if not inputs.tables_present(connection):
        return
    own = state.intake.request_id if state.intake is not None else None
    for pending in inputs.pending_of_lesson(connection, state.lesson_id):
        if (by_this_action and pending["request_id"] == own) or pending["action"] != _INPUT_ACTION[action]:
            continue
        if str((pending.get("ref") or {}).get(key)) != str(ref):
            continue
        if _normalized_submission(pending.get("payload") or {}, thinking="thinking" in submitted) == dict(submitted):
            I.resolve_other(connection, pending["request_id"], I.JOURNALED, str(row["id"]))
            if pending["request_id"] == own:
                state.intake.resolved = I.JOURNALED


#: The outbox action of each answer turn's action.
_INPUT_ACTION = {"check_answer": "answer_check", PR.ANSWER: "answer_probe"}


def _normalized_submission(payload: Mapping[str, Any], *, thinking: bool) -> dict[str, Any]:
    """A check's or probe's submission as it is recorded: the answer and the thinking stripped (empty thinking is none),
    the confidence tap 1 to 5 or none (a probe records no thinking)."""

    tap = payload.get("tap")
    try:
        tap = int(tap) if tap is not None and int(tap) in (1, 2, 3, 4, 5) else None
    except (TypeError, ValueError):
        tap = None
    out = {"answer": str(payload.get("answer") or "").strip(), "tap": tap}
    if thinking:
        out["thinking"] = str(payload.get("thinking") or "").strip() or None
    return out


def _same_submission(recorded: Mapping[str, Any], submitted: Mapping[str, Any]) -> bool:
    data = recorded.get("payload") or {}
    return all(_normalized_submission(data, thinking="thinking" in submitted).get(k) == v for k, v in submitted.items())


def _answered_already(repository: Any, state: LessonState, action: str, key: str, ref: Any,
                      submitted: Mapping[str, Any], stale: str) -> None:
    """A check or probe answer that names a question no longer open (§5.3): ``settled`` when that question was answered
    with exactly this submission (answer, thinking, confidence: its answer row, under its attempt), ``returned``
    ``stale`` otherwise, its words kept; raised either way (settled: :class:`_Settled`)."""

    answer = str(submitted.get("answer") or "")
    recorded = next((turn for turn in state.turns if turn["action"] == action
                     and str((turn.get("payload") or {}).get(key)) == str(ref)
                     and _same_submission(turn, submitted)), None) if ref and answer else None
    graded = recorded is not None and any(
        turn["action"] in ("check_result", PR.RESULT) and str((turn.get("payload") or {}).get(key)) == str(ref)
        for turn in state.turns)
    if state.intake is not None and graded:
        with repository.atomic():
            _acknowledge(repository, state, recorded, I.SETTLED)
        raise _Settled()
    _refuse(repository, state, stale, I.RETURNED_WORDS[stale])


class _Settled(Exception):
    """The input was settled (the lesson already holds it): the action answers with the lesson as it stands."""


def _latest_forecast(state: LessonState, kind: str, ref: str) -> dict[str, Any] | None:
    found = None
    for forecast in state.forecasts.values():
        if forecast.get("kind") == kind and str(forecast.get("node")) == str(ref):
            found = forecast
    return found


def _update_weight_state(vault: Any, repository: Any) -> None:
    """Refresh the DERIVED weight tables after a check (the replayer's own function and bound: through
    the latest answered check, so a rebuild reproduces them row for row)."""

    from learnloop.learner.lesson_weight import replay_state, tables_through, write_state

    with repository.atomic():
        write_state(repository, replay_state(vault, repository, through=tables_through(repository)))


# =============================================================================
# The teacher's turn
# =============================================================================


@dataclass
class _Outcome:
    shown: list[dict[str, Any]] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    vault_changed: bool = False
    #: A step found the protection state changed since the brief (Reader RW5d P4b, Codex review F1: its
    #: visual was not built); the action ends the lesson with ``protection_changed`` after the turn.
    protection_changed: bool = False
    usage: dict[str, int] = field(default_factory=lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0})
    #: TE2: a probe's generation job or a gap's text-gap job was queued (the host wakes its worker).
    probe_requested: bool = False


def _teach(vault: Any, repository: Any, state: LessonState, *, clients: Clients, client: Any, help_reply: bool,
           clock: Clock | None, closing: str | None = None, followup: bool = False,
           results: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    outcome = _Outcome()
    failure: BaseException | None = None
    try:
        try:
            _teach_loop(vault, repository, state, client=client, help_reply=help_reply, clock=clock, closing=closing,
                        outcome=outcome, followup=followup, followup_results=results, builder=clients.figures,
                        resolver=clients.resolver)
        except Exception as exc:
            if not _refused_by_budget(state, exc):
                raise
            # The lesson's envelope refused the next request (§17): the lesson closes with ``budget``.
            _record_budget_close(repository, state, exc)
            _close(vault, repository, state, reason="budget", recap=None, clock=clock, outcome=outcome)
            _budget_notice(state, outcome)
    except BaseException as exc:
        failure = exc  # what the learner is told; the usage row below never replaces it
        raise
    finally:
        if outcome.usage["calls"]:
            _append_usage(repository, state, outcome, clock=clock, failure=failure)
    return view(vault, repository, state.lesson_id, outcome=outcome, clock=clock)


def _append_usage(repository: Any, state: LessonState, outcome: "_Outcome", *, clock: Clock | None,
                  failure: BaseException | None) -> None:
    """The action's ``usage`` row. When the action is already failing (``failure``), a failure to record it (a busy
    database) is chained onto that failure as a note and logged, never raised in its place: the learner is told why the
    action failed, not that its bookkeeping did."""

    try:
        _append(repository, state, actor="code", action="usage", payload={"usage": dict(outcome.usage)}, clock=clock)
    except Exception as cleanup:
        if failure is None:
            raise
        LOG.warning("lesson %s: recording this action's usage failed after the action failed", state.lesson_id,
                    exc_info=cleanup)
        failure.add_note(f"recording this action's usage also failed: {type(cleanup).__name__}: {cleanup}")


def _teach_loop(vault: Any, repository: Any, state: LessonState, *, client: Any, help_reply: bool,
                clock: Clock | None, closing: str | None, outcome: "_Outcome", followup: bool = False,
                followup_results: Sequence[Mapping[str, Any]] = (), builder: V.Builder | None = None,
                resolver: Callable[[], Any] | None = None) -> None:
    # Deferred read results ride with this call; they are marked delivered only with the accepted
    # turn that consumed them (review F10), so an outage keeps them pending.
    results = list(state.pending_results)
    undelivered = [str(r.get("turn_id")) for r in results if r.get("turn_id")]
    # A resumed read follow-up (re-review F14) carries its reads' results, as the original call did.
    results.extend(dict(r) for r in followup_results)
    _require_metered_settings(vault, client)
    # Accepted turns this action: the first one's read requests get one follow-up call; later ones ride with
    # the next learner action (a refused turn does not count, so its correction never defers a read). A
    # resumed follow-up is the action's second call already, so its reads are deferred.
    accepted = 1 if followup else 0
    if closing:
        results = [*results, {"code": "the learner asked to stop: close the lesson now with a recap"}]
    while not state.closed:
        if protection_changed(vault, repository, state):
            # Before every teacher call, a read follow-up's included (ruling R1).
            _end_for_protection(vault, repository, state, clock=clock, outcome=outcome)
            break
        if T2.lesson_te2(state) and PR.open_probe(state.turns) is not None and not closing:
            # TE2 (§9.1 cold_attempt): a served probe is open, so the teacher is not called until its grade is back.
            break
        try:
            # LS4 (§8.3): the call's receipts name the obligation it answers (the row that opened it).
            with PW.working_on(PW.turn_work(_pending_work(state))):
                parsed = _call_teacher(vault, repository, state, client, results=results, help_reply=help_reply,
                                       outcome=outcome, clock=clock, deliver=undelivered,
                                       allowed=state.capabilities)
        except LessonError:
            raise
        except Exception as exc:  # noqa: BLE001 - the plan is down or the route refused: the lesson waits
            from learnloop.ai.errors import AIProviderUnavailable

            if _refused_by_budget(state, exc):
                raise
            unavailable = isinstance(exc, AIProviderUnavailable) or "unavailable" in type(exc).__name__.lower()
            if closing:
                _close(vault, repository, state, reason=closing, recap=None, clock=clock, outcome=outcome)
                break
            raise LessonError("plan_unavailable" if unavailable else "teacher_unavailable",
                              "The teacher is unavailable. Your lesson is saved. Select Try again to continue.") from exc
        if parsed is None:
            if state.failures >= MAX_CONTRACT_FAILURES:
                _close(vault, repository, state, reason="teacher_contract_failure", recap=None, clock=clock,
                       outcome=outcome)
                break
            continue
        undelivered = []
        turn_obj, turn_entry = parsed
        requested_reads = [request for request in turn_obj.requests if request.action in READ_ACTIONS]
        deferred = accepted >= 1
        accepted += 1
        with PW.working_on(PW.turn_work(turn_entry["id"])):
            new_results = _execute(vault, repository, state, turn_obj, turn_entry=turn_entry,
                                   model=_model_name(client), deferred=deferred, outcome=outcome, clock=clock,
                                   help_reply=help_reply, builder=builder, resolver=resolver)
        if state.closed:
            break
        if outcome.protection_changed:
            _end_for_protection(vault, repository, state, clock=clock, outcome=outcome)
            break
        if closing:
            _close(vault, repository, state, reason=closing, recap=None, clock=clock, outcome=outcome)
            break
        if requested_reads and not deferred:
            results = new_results
            help_reply = False
            continue
        break


def _record_usage(client: Any, outcome: _Outcome) -> None:
    usage = client.consume_usage() if hasattr(client, "consume_usage") else None
    outcome.usage["calls"] += 1
    if usage is not None:
        outcome.usage["input_tokens"] += int(getattr(usage, "input_tokens", 0) or 0)
        outcome.usage["output_tokens"] += int(getattr(usage, "output_tokens", 0) or 0)


def _displayed(turn_obj: TeacherTurnV1) -> list[tuple[str, str]]:
    """Every learner-facing text of a turn, by field (``teacher.displays.turn_texts``)."""

    return DS.turn_texts(turn_obj)


def _logged(state: LessonState, turn_obj: TeacherTurnV1) -> list[tuple[str, str]]:
    """The model's fields a log row, a receipt or a note's payload copies, never shown, by location, on every turn
    (TE1's included, with ``teacher.episode_log`` off): the plan nodes' ids and ``lo_id`` (they reach the lesson
    receipt's ``nodes`` and, on, the episode rows), the posed check's and prediction's node (a visual's record in the
    receipt), and each ``forecast``'s node and the LO its receipt will hold (landing rulings R1, R2); a ``note_detour``'s
    hypothesis and node exist only under the episode paragraph (Codex review F1; TE1's schema has no
    ``note_detour``)."""

    out = E.logged_fields(turn_obj)
    # TE2: a probe's readings and node, a gap's words and ref (absent from TE1's schema).
    out.extend(PR.logged_fields(turn_obj))
    if turn_obj.check is not None:
        out.append(("check.node", str(turn_obj.check.node or "")))
    if turn_obj.prediction is not None:
        out.append(("prediction.node", str(turn_obj.prediction.node or "")))
    for index, request in enumerate(turn_obj.requests):
        if isinstance(request, CreateGoalLo):
            out.extend((f"requests[{index}].{key}", getattr(request, key)) for key in ("phrase", "title", "statement"))
        if request.action == "forecast":
            out.append((f"requests[{index}].node", str(request.node or "")))
            out.append((f"requests[{index}].node's lo_id", str(_forecast_lo(state, turn_obj, index, request) or "")))
    return [(location, text) for location, text in out if text]


def _check_solution_fields(turn_obj: TeacherTurnV1) -> list[tuple[str, str]]:
    """The posed check's committed solution and rubric facts, by location (they become its vault item:
    ``checks.mint_check_item``)."""

    if turn_obj.check is None:
        return []
    out = [("check.committed_solution", str(turn_obj.check.committed_solution or ""))]
    out.extend((f"check.rubric[{index}].fact", str(criterion.fact or ""))
               for index, criterion in enumerate(turn_obj.check.rubric))
    return [(location, text) for location, text in out if text]


def _outline_at(state: LessonState, turn_obj: TeacherTurnV1, index: int) -> list[dict[str, Any]]:
    """The plan in force when request ``index`` runs: the last ``write_plan`` before it in the turn, else the latest
    stored plan (``_execute`` stores each plan before the next request runs)."""

    outline = state.plans[-1]["outline"] if state.plans else []
    for request in turn_obj.requests[:index]:
        if request.action == "write_plan":
            outline = [node.model_dump(exclude_unset=True) for node in request.plan]
    return list(outline)


def _check_outline(state: LessonState, turn_obj: TeacherTurnV1) -> list[dict[str, Any]]:
    """The plan a check this turn poses is read against: the turn's own last plan when it writes one (the
    plan the lesson holds once the turn has run, the one the close's delayed checks read), else the stored plan. The
    check is minted, forecast, graded and followed up on the one LO this names."""

    return _outline_at(state, turn_obj, len(turn_obj.requests))


def _copies_node(state: LessonState, turn_obj: TeacherTurnV1, request: ActionRequestV1) -> bool:
    """Whether :func:`_forecast` copies the request's node into its receipt's key and inputs: every forecast but a
    check forecast with a check open or posed in the turn (its receipt names the check's ref, code-made)."""

    return not (request.forecast_kind == "lesson_check_correct"
                and (state.open_check is not None or turn_obj.check is not None))


def _forecast_lo(state: LessonState, turn_obj: TeacherTurnV1, index: int, request: ActionRequestV1) -> str | None:
    """The LO :func:`_forecast` copies into request ``index``'s receipt (ruling R2: guarded before the turn is
    accepted): for a check forecast, the open check's (one this turn poses included), else the node's."""

    node = str(request.node or "")
    if request.forecast_kind == "lesson_check_correct":
        if state.open_check is not None:
            lo = state.open_check.get("learning_object_id")
        elif turn_obj.check is not None:
            lo = state.node_lo(turn_obj.check.node, outline=_check_outline(state, turn_obj))
        else:
            lo = None
        if lo:
            return str(lo)
    return state.node_lo(node, outline=_outline_at(state, turn_obj, index))


def _field_names(model: type[Any]) -> frozenset[str]:
    """Every field name of a turn schema and the models it nests (a schema refusal's location names these only)."""

    from typing import get_args

    from pydantic import BaseModel

    names: set[str] = set()
    stack: list[type[Any]] = [model]
    seen: set[type[Any]] = set()
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        for name, info in current.model_fields.items():
            names.add(name)
            pending: list[Any] = [info.annotation]
            while pending:
                annotation = pending.pop()
                if isinstance(annotation, type) and issubclass(annotation, BaseModel):
                    stack.append(annotation)
                pending.extend(get_args(annotation))
    return frozenset(names)


def _schema_detail(exc: BaseException, model: type[Any]) -> str:
    """A schema refusal as the teacher reads it (TE2-log landing, ruling R1 (b)): each failing field by its
    location (``requests[0].node``) and pydantic's message, never its input, so no untrusted text (an over-long
    node id carrying protected words) enters the transcript before the guards. A key the schema does not declare
    reads as ``?``; a failure that names no field reads as one fixed line."""

    from learnloop.ai.errors import AIOutputTruncated

    error: BaseException | None = exc
    for _ in range(8):
        if error is None or isinstance(error, ValidationError):
            break
        error = error.__cause__ or error.__context__
    if not isinstance(error, ValidationError):
        if isinstance(exc, AIOutputTruncated):
            return "your turn ran past its output budget; send a shorter turn"
        return "your turn did not match the turn's schema; send one turn object exactly as the schema describes"
    names = _field_names(model)

    def where(loc: Sequence[Any]) -> str:
        out = ""
        for part in loc:
            if isinstance(part, int):
                out += f"[{part}]"
            else:
                out += ("." if out else "") + (str(part) if str(part) in names else "?")
        return out or "the turn"

    lines = [f"{where(problem.get('loc') or ())}: {problem.get('msg')}"
             for problem in error.errors(include_url=False, include_input=False, include_context=False)]
    return "; ".join(lines)[:2000]


class _BlankTeacherTurn(Exception):
    """A rejected blank returns to the existing consecutive-failure policy."""


TEACHER_MESSAGE_CONTRACT = (Predicate(
    "blank_message", lambda turn: bool(turn.message.strip()),
    "Provide a non-blank learner-visible message in the message field.",
),)


def _teacher_contract_failure(info: ContractFailure) -> Exception:
    from learnloop.ai.errors import AIInterrupted, AIInvalidOutput, AITurnTimeout

    if info.reason == "deadline":
        return AITurnTimeout("The teacher request ran out of time.")
    if info.reason == "cancelled":
        return AIInterrupted("The teacher request was interrupted.")
    if info.predicate is None:
        # Schema failure retains the existing consecutive-failure policy.
        return AIInvalidOutput("The teacher turn did not match its schema.")
    return _BlankTeacherTurn()


#: The checkpoint purpose of a teacher's validated turn not yet recorded.
TURN_CHECKPOINT_PURPOSE = "lesson_teacher_turn"


def _turn_checkpoint(repository: Any, state: LessonState, client: Any, model: type, prompt: str) -> Any:
    """The slot a teacher's answer is saved in the moment it passes its contract, under the request's identity (the
    lesson, the producing model and the exact first prompt, whose prompt version names the schema), before the turn
    is guarded and recorded: a crash in between reuses it on resume, so one turn is bought once. A different prompt or
    model is another request; a saved answer the schema no longer reads is discarded on fetch."""

    from learnloop.ai.execution import ModelCheckpoint, content_key

    key = f"{TURN_CHECKPOINT_PURPOSE}:{state.lesson_id}:" + content_key({"model": _model_name(client),
                                                                          "prompt": prompt})
    return ModelCheckpoint(repository, key, TURN_CHECKPOINT_PURPOSE, model.model_validate)


def _refuse_turn(repository: Any, state: LessonState, checkpoint: Any, *, validation: str,
                 payload: Mapping[str, Any], clock: Clock | None) -> None:
    """A teacher's turn refused back to the model as correctable (its row), with its captured checkpoint discarded in
    the same transaction (LS4): a crash between the two can no longer serve the refused turn again on resume."""

    with repository.atomic():
        _append(repository, state, actor="teacher", action="teacher_turn", validation=validation, payload=payload,
                clock=clock)
        if checkpoint is not None:
            delete_checkpoint(repository.connection(), checkpoint.key)


def _request_teacher_turn(vault: Any, repository: Any, state: LessonState, client: Any, *, prompt: str,
                          model: type, outcome: _Outcome, clock: Clock | None,
                          sending: Callable[[str], None] | None = None, checkpoint: Any = None) -> Any:
    """``sending``: told each prompt actually sent (the first, then a correction's) at its request start, before its
    receipt opens. ``checkpoint``: the request's saved answer (:func:`_turn_checkpoint`), served with no send."""

    from learnloop.ai.errors import AIInvalidOutput
    from learnloop.ai.execution import active_request_gate
    from learnloop.db.stores.model_calls import capture_window

    # The configured provider timeout is the existing foreground allowance;
    # the correction receives only what remains, never a fresh timeout.
    profile = getattr(client, "profile", None)
    seconds = getattr(profile, "timeout_seconds", None) or vault.config.ai.timeout_seconds
    deadline = time.monotonic() + float(seconds)

    def send(attempt, check):
        if attempt.ordinal and protection_changed(vault, repository, state):
            _end_for_protection(vault, repository, state, clock=clock, outcome=outcome)
            raise _BlankTeacherTurn()
        if sending is not None:
            sending(attempt.prompt)
        # LS4 (§8.1): the turn that passes its contract (a correction's too, under the first request's key) is stored
        # in the transaction that finishes its receipt.
        capture = None if checkpoint is None else PW.turn_capture(
            repository, checkpoint.key, TURN_CHECKPOINT_PURPOSE, window_s=capture_window(seconds))
        try:
            answer = execute_structured_operation(
                client, purpose=TEACHER_PURPOSE, prompt=attempt.prompt, result_model=model, check=check,
                timeout_seconds=attempt.timeout_seconds if attempt.ordinal else None, capture=capture,
            )
        except ContractRejected:
            # Each blank consumes one of the loop's existing failure slots,
            # including the shared re-ask. Its answer stays on the failed receipt.
            _append(repository, state, actor="teacher", action="teacher_turn", validation="invalid",
                    payload={"reason": "contract", "detail": "the turn is empty"}, clock=clock)
            _record_usage(client, outcome)
            raise
        except (AIInvalidOutput, ResultNotSaved):
            # A capture that could not commit (LS4) was still a call: it is counted with the action's usage.
            _record_usage(client, outcome)
            raise
        _record_usage(client, outcome)
        return answer

    return checked_structured_call(
        first_prompt=prompt, contract=TEACHER_MESSAGE_CONTRACT, send=send,
        recovery=RecoveryAllowance(
            # _lesson_spend owns this gate. model_call reserves each physical
            # send against it, including a provider's schema repair.
            admit=lambda: (state.gate is not None and active_request_gate() is state.gate
                           and state.failures < MAX_CONTRACT_FAILURES),
            remaining_seconds=lambda: deadline - time.monotonic(), cancelled=lambda: state.closed,
        ),
        checkpoint=checkpoint, failure=_teacher_contract_failure, captured=checkpoint is not None,
    )


def _requested_turn(vault: Any, repository: Any, state: LessonState, client: Any, *, model: type,
                    fields: Mapping[str, Any], outcome: "_Outcome", clock: Clock | None) -> tuple[Any, Any]:
    """The teacher's answer to the prompt the lesson builds now (limited to the route's context when it has one), and
    the checkpoint it is kept under: the request's own saved answer, or a new request."""

    with ExitStack() as stack:
        limit = C.context_limit(vault.config, client)
        sending = None
        if limit is None:
            prompt = _prompt(state, **fields)
        else:
            prompt, projection, sent_estimate = _limited_prompt(vault, repository, state, client, limit, dict(fields))
            # Each receipt records the estimate of the prompt it sent: a correction re-send its own (FR3-18).
            estimates = {"sent": sent_estimate}
            if state.gate is not None:
                gate = state.gate

                def sending(text: str) -> None:
                    estimates["sent"] = gate.estimate_tokens(client, prompt=text, budget=0)
            stack.enter_context(C.record_requests(repository, state.lesson_id, projection,
                                                  lambda: estimates["sent"]))
        checkpoint = _turn_checkpoint(repository, state, client, model, prompt)
        raw = _request_teacher_turn(vault, repository, state, client, prompt=prompt, model=model,
                                    outcome=outcome, clock=clock, sending=sending, checkpoint=checkpoint)
    return checkpoint, raw


def _call_teacher(vault: Any, repository: Any, state: LessonState, client: Any, *, results: Sequence[Mapping[str, Any]],
                  help_reply: bool, outcome: _Outcome, clock: Clock | None,
                  allowed: Capabilities, deliver: Sequence[str] = ()) -> tuple[TeacherTurnV2, dict[str, Any]] | None:
    """One teacher call: validated, guarded, recorded. None when refused (a correctable error).
    ``visuals`` (Reader RW5d P4b): the visuals paragraph and the turn's ``visual`` field; ``episodes``
    (TE2-log): the episode paragraph, ``note_detour`` and ``p_held``; ``te2`` (TE2): its paragraph,
    ``serve_probe`` and ``propose_gap``; all off, TE1's prompt and schema exactly."""

    from learnloop.ai.errors import AIInvalidOutput

    visuals, episodes, te2 = "visuals" in allowed, "episodes" in allowed, "probes" in allowed
    fields = dict(results=results, help_reply=help_reply, visuals=visuals, episodes=episodes, te2=te2,
                  goal_topics="goal_topics" in allowed)
    model = wire_model(allowed)
    try:
        checkpoint, raw = _requested_turn(vault, repository, state, client, model=model, fields=fields,
                                          outcome=outcome, clock=clock)
    except _BlankTeacherTurn:
        # Both blanks were already counted; the loop may use any remaining slot.
        return None
    except AIInvalidOutput as exc:
        # The provider could not produce a valid TeacherTurnV1 even after its own repair (review F12):
        # a correctable contract refusal, counted toward the consecutive-failure rule.
        _refuse_turn(repository, state, None, validation="invalid",
                     payload={"reason": "schema", "detail": _schema_detail(exc, model)}, clock=clock)
        return None
    try:
        wire = raw if type(raw) is model else model.model_validate(
            raw.model_dump() if isinstance(raw, TeacherTurnV1) else raw)
        wire_data = wire.model_dump()
        turn_obj = parse_turn(wire_data, allowed)
    except ValidationError as exc:
        _refuse_turn(repository, state, checkpoint, validation="invalid",
                     payload={"reason": "schema", "detail": _schema_detail(exc, model)}, clock=clock)
        return None
    problem = _contract_problem(state, turn_obj, vault=vault if te2 else None)
    if problem is not None:
        _refuse_turn(repository, state, checkpoint, validation="invalid",
                     payload={"reason": "contract", "detail": problem, "turn": wire_data}, clock=clock)
        return None
    # A boundary: the answer's guards and the accepted turn's reveal rows read one view of the items, read from the files
    # after the answer returned, so an item written while the request was out is guarded and accounted.
    vault = IV.at_boundary(vault)
    exempt = list(state.minted.values())
    if te2:
        # TE2: a probe answered or retired is never served again, so the teacher may discuss its question.
        exempt.extend(probe.item_id for probe in PR.probes(state.turns) if probe.item_id and not probe.unanswered)
    keys, vault_keys, unreadable = G.key_sets(vault, repository, state.los, exempt)
    # The questions kept for an exam or held out (teacher exam-question guard): every guarded field below.
    reserved = G.reserved_book(vault, repository)
    displayed = _displayed(turn_obj)
    # The open check's solution guard also covers the check this turn poses: every displayed field but
    # the posed check's own (its options carry the right one by design) must not give the solution away.
    posing = turn_obj.check.model_dump() if turn_obj.check is not None else None
    for name, text in displayed:
        open_check = state.open_check and state.open_check.get("check")
        if open_check is None and posing is not None and name != "check":
            open_check = posing
        verdict = G.check_all(text, keys=keys, unreadable=unreadable, book=state.book,
                              open_check=open_check, help_reply=help_reply, reserved=reserved)
        if not verdict.ok:
            _refuse_turn(repository, state, checkpoint, validation="withheld",
                         payload={"reason": verdict.reason, "detail": f"{name}: {verdict.detail}",
                                  "turn": wire_data}, clock=clock)
            return None
    # The turn as the learner reads it (Codex review F2): a reserved question split across fields (its setup in the
    # message, its ask in the check), each half shorter than the matcher's span, is screened whole. The per-field
    # checks above name the field when one carries it.
    verdict = (G.reserved_guard("\n".join(text for _name, text in displayed), reserved) if displayed
               else G.GuardVerdict(True))
    if not verdict.ok:
        _refuse_turn(repository, state, checkpoint, validation="withheld",
                     payload={"reason": verdict.reason, "detail": f"turn: {verdict.detail}",
                              "turn": wire_data}, clock=clock)
        return None
    # The ids a row or a receipt copies (and, TE2-log, a detour's hypothesis) are never shown, but they pass the same
    # guards before they are stored (spec §11.9: exam or held-out material is never in a hypothesis), and the
    # identifier guard against every key the vault records (landing rulings R1, R2); a hit withholds the turn, named
    # by location.
    for name, text in _logged(state, turn_obj):
        verdict = G.check_all(text, keys=keys, unreadable=unreadable, book=state.book,
                              open_check=state.open_check and state.open_check.get("check"), help_reply=False,
                              reserved=reserved, vault_keys=vault_keys)
        if not verdict.ok:
            _refuse_turn(repository, state, checkpoint, validation="withheld",
                         payload={"reason": verdict.reason, "detail": f"{name}: {verdict.detail}",
                                  "turn": wire_data}, clock=clock)
            return None
    # The posed check's solution and rubric are shown by no field, but they become its vault item: the grader's
    # feedback after the answer reads them (and "LearnLoop's answer" quotes the solution), and an ordinary item's
    # words stop counting as reserved. They pass the reserved-question guard only (the solution answers its own
    # check by design).
    for name, text in _check_solution_fields(turn_obj):
        verdict = G.reserved_guard(text, reserved)
        if not verdict.ok:
            _refuse_turn(repository, state, checkpoint, validation="withheld",
                         payload={"reason": verdict.reason, "detail": f"{name}: {verdict.detail}",
                                  "turn": wire_data}, clock=clock)
            return None
    # One transaction: the delivered results, the accepted turn and its exposure (reveal rows from every
    # displayed field), so an interruption leaves all of it or none.
    with repository.atomic():
        if deliver:
            _append(repository, state, actor="code", action="results_delivered", payload={"turn_ids": list(deliver)},
                    clock=clock)
        payload = {"turn": wire_data, "turn_version": TURN_VERSION, "help_reply": bool(help_reply),
                   # The model that produced this turn; its recovered effects (a forecast's family) use it.
                   "model": _model_name(client)}
        if visuals:
            payload["visuals"] = V.VISUALS_VERSION
        if episodes:
            payload["episodes"] = E.EPISODES_VERSION
        if "goal_topics" in allowed:
            payload["goal_topics"] = T2.GOAL_VERSION
        if te2:
            payload["te2"] = T2.TE2_VERSION
        # Landing ruling R1: what this turn exposes, frozen on the turn's own record as it is shown.
        payload[EXPOSURE_KEY] = _record_reveals(vault, repository, state,
                                                "\n".join(text for _name, text in displayed), clock=clock)
        entry = _append(repository, state, actor="teacher", action="teacher_turn", validation="ok",
                        payload=payload, clock=clock)
        if state.intake is not None and state.intake.action == "resume":
            # LS3 (§5.3): a Continue is done with the accepted turn it produced, in that turn's transaction.
            _acknowledge(repository, state, entry, I.DONE)
        # LS4 (§8.1): the captured turn is published here, so its checkpoint goes in the same transaction.
        delete_checkpoint(repository.connection(), checkpoint.key)
    if deliver:
        delivered = set(deliver)
        state.pending_results = [r for r in state.pending_results if str(r.get("turn_id")) not in delivered]
    if turn_obj.message:
        outcome.shown.append({"kind": "message", "text": turn_obj.message, "choices": list(turn_obj.choices)})
    outcome.shown.extend({"kind": "notice", "text": TP.proposal_text(request), "_anchors": list(request.anchors)}
                         for request in turn_obj.requests if isinstance(request, CreateGoalLo))
    return turn_obj, entry


def located(field: str, indices: Sequence[int]) -> str:
    """``check.anchors[0], check.anchors[2]``: a refusal's fields by location (landing ruling R1 (b))."""

    return ", ".join(f"{field}[{index}]" for index in indices)


def _contract_problem(state: LessonState, turn_obj: TeacherTurnV1, *, vault: Any = None) -> str | None:
    """A correctable contract problem, or None. Every refusal names the offending field by its location (request,
    node and anchor index), never by its text (TE2-log landing, ruling R1 (b)): the detail enters the transcript the
    teacher reads next, before any guard has run on the model's ids. ``vault``: given for a TE2 turn (its probe and
    gap requests are checked against it)."""

    if vault is not None:
        for index, request in enumerate(turn_obj.requests):
            if request.action == PR.REQUEST:
                problem = PR.contract_problem(vault, state, turn_obj, index, request)
                if problem is not None:
                    return problem
            elif request.action == "propose_gap":
                problem = _gap_problem(state, index, request)
                if problem is not None:
                    return problem

    if turn_obj.check is not None and state.open_check is not None:
        return "a check is already open: wait for its answer before posing another"
    if turn_obj.check is not None and turn_obj.prediction is not None:
        return "pose a prediction or a check in one turn, not both"
    if turn_obj.check is not None:
        check = turn_obj.check
        if check.form == "choices" and len(check.choices) < 2:
            return "a choices check needs at least two options"
        unknown = [index for index, alias in enumerate(check.anchors) if not state.book.available(alias)]
        if unknown:
            return f"{located('check.anchors', unknown)}: never delivered to you; anchor only to the aliases you were given"
    for index, request in enumerate(turn_obj.requests):
        at = f"requests[{index}]"
        if isinstance(request, CreateGoalLo):
            if any(not text.strip() for text in (request.phrase, request.title, request.statement)):
                return f"{at}: a topic needs a phrase, title and statement"
            unknown = [k for k, alias in enumerate(request.anchors) if not state.book.available(alias)]
            if unknown:
                return f"{located(f'{at}.anchors', unknown)}: use delivered passage aliases"
        if request.action == "write_plan":
            for position, node in enumerate(request.plan):
                unknown = [k for k, alias in enumerate(node.anchors)
                           if not state.book.available(alias) and alias not in state.book.sections]
                if unknown:
                    return (f"{located(f'{at}.plan[{position}].anchors', unknown)}: these anchors don't resolve to a "
                            "passage or a section you were given")
        if request.action == "forecast" and (request.forecast_kind is None or request.p is None or not request.node):
            return f"{at}: a forecast needs forecast_kind, node and p"
        if request.action == "forecast" and _copies_node(state, turn_obj, request) \
                and not E.node_known(state, turn_obj, str(request.node)):
            # Landing ruling R2: TE1's forecast copies its node into its receipt, so it is resolved as a note's is.
            return f"{at}.node: not a node of your plan; name one of the plan's node ids"
        if request.action == "close" and request.close_reason is None:
            return f"{at}: close needs a close_reason"
        if request.action == "note_detour" and (not request.node or not getattr(request, "hypothesis", None)
                                                or getattr(request, "repair", None) is None or request.p is None):
            return f"{at}: note_detour needs node, hypothesis, repair and p"
        if request.action == "note_detour" and not E.node_known(state, turn_obj, str(request.node)):
            # Codex review F1: the node is resolved before a row holds it (never echoed back here).
            return f"{at}.node: not a node of your plan; name one of the plan's node ids"
    visual_problem = V.contract_problem(state, turn_obj)
    if visual_problem is not None:
        return visual_problem
    return None


#: Landing ruling R1: the payload key of a displayed record (an accepted ``teacher_turn``, a shown ``visual``, a
#: served probe's ``probe_served``) holding the frozen identities of the vault items it exposed
#: (:mod:`learnloop.teacher.exposure`).
EXPOSURE_KEY = X.EXPOSURE_KEY
_exposed_identities = X.exposed_identities


def _display_account(vault: Any, repository: Any, state: LessonState, *,
                     clock: Clock | None) -> Callable[..., list[dict[str, Any]]] | None:
    """TE8a: from the open-lessons tag (a lesson opened at it), the accounting a text the lesson's own code shows gets
    as it is shown (a check's or probe's grader feedback, a served probe's question): :func:`_record_reveals` on it, in
    the transaction that journals it, its frozen identities on that record (the lesson's committed vault items and its
    published, unanswered generated checks are among the items it judges, so a later answer to one whose answer the
    text gave is not cold). ``exclude`` names items the text belongs to (a served question is its own item's
    attempt, not a reveal of it) and ``attempt_id`` that attempt (its reveals are linked to it, so its own
    independence leaves them out); ``vault_now`` the vault as the caller holds it, when it reloaded. None below the
    tag."""

    from learnloop.algorithm_versions import open_lessons_on

    if not open_lessons_on(state.lesson.get("algorithm_version")):
        return None

    def account(text: str, *, exclude: Sequence[str] = (), vault_now: Any = None,
                attempt_id: str | None = None) -> list[dict[str, Any]]:
        # A caller that read its items at its own boundary passes that view, so what it shows and what it accounts are
        # one revision; otherwise this display is its own boundary.
        current = vault_now if vault_now is not None else IV.at_boundary(vault)
        return _record_reveals(current, repository, state, text, clock=clock, exclude=exclude, attempt_id=attempt_id)

    return account


def _record_reveals(vault: Any, repository: Any, state: LessonState, message: str, *,
                    clock: Clock | None, exclude: Sequence[str] = (),
                    attempt_id: str | None = None) -> list[dict[str, Any]]:
    """Teaching text and cited passages (§12): ``tutor_answer`` for each item on the lesson's LOs whose key
    the text overlaps (amount = overlap, as the tutor), ``source_review`` for what a cited passage exposes;
    basis ``lesson:<id>``. The lesson's own check items are the attempts themselves, not reveals, and so is each item
    in ``exclude`` (a served probe's own item, judged by its question's display). ``attempt_id``: the attempt the text
    belongs to (a served question's), linked on each row so that attempt's own independence leaves them out.

    The strict writer (re-review 2, F3; ruling R2): a failed write raises inside the accepted turn's
    transaction, so the turn and its exposure accounting commit or roll back together.

    Returns the frozen identities (:func:`_exposed_identities`) of what this display exposes, as the vault holds them
    NOW (landing ruling R1): each item it reveals, and each vault item the lesson's displayed text shows with
    ``message`` added (the close's rule, :func:`~learnloop.teacher.delayed.shown_vault_items`). The caller writes
    them on the displayed record, which it appends after this call in the same transaction, so a revision replaced
    before the close is still judged by the one the learner saw."""

    from learnloop.source_retrieval.display_accounting import record_lesson_display
    from learnloop.teacher import delayed as D
    from learnloop.tutor.tutor_qa import answer_leak_overlap, span_answer_overlap

    if not message:
        return []
    los = set(state.los)
    minted = set(state.minted.values()) | {str(item_id) for item_id in exclude}
    passages = [state.book.passages[alias]["text"] for alias in G.cited_aliases(message) if alias in state.book.passages]
    # Revisions the step's inventory no longer finds in a file are accounted too: a host that loaded them may still serve
    # them.
    items = [item for item in sorted([*vault.practice_items.values(), *IV.retained_items(vault)],
                                     key=lambda value: value.id)
             if item.learning_object_id in los and item.id not in minted and not CK.lesson_item(item)]
    exposed_items = record_lesson_display(repository, items, message, passages, basis=f"lesson:{state.lesson_id}",
                                          measure_answer=answer_leak_overlap, measure_span=span_answer_overlap,
                                          clock=clock, attempt_id=attempt_id)
    exposed_items.update(D.shown_vault_items(vault, displayed_texts(state, extra=[message])))
    return _exposed_identities(vault, sorted(exposed_items))


def _withdraw(vault: Any, repository: Any, state: LessonState, *, overlap: float, clock: Clock | None,
              outcome: _Outcome, turn_entry: Mapping[str, Any] | None = None) -> None:
    assert state.open_check is not None
    check = state.open_check
    loaded = vault if check["item_id"] in vault.practice_items else IV.at_boundary(vault)
    item = loaded.practice_items[check["item_id"]]
    with repository.atomic():
        CK.withdraw_check(repository, lesson_id=state.lesson_id, node_id=str(check["check"]["node"]),
                          check_ref=check["check_ref"], item=item, overlap=overlap, created_at=utc_now_iso(clock))
        _append(repository, state, actor="code", action="check_withdrawn",
                refs=_effect_refs(turn_entry, "withdraw", {"item": item.id}),
                payload={"check_ref": check["check_ref"], "overlap": overlap}, clock=clock)
    state.open_check = None
    outcome.notices.append("That reply gave the check's answer away, so the check was withdrawn; it doesn't count "
                           "either way.")


# =============================================================================
# The actions
# =============================================================================


def _execute(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV2, *,
             turn_entry: Mapping[str, Any], model: str | None, deferred: bool, outcome: _Outcome,
             clock: Clock | None, help_reply: bool, done: set[str] | frozenset[str] = frozenset(),
             reads: bool = True, builder: V.Builder | None = None, resolver: Callable[[], Any] | None = None) -> list[dict[str, Any]]:
    """An accepted turn's effects, in order, each marked with the turn and its name (``refs.effect``) in
    the transaction that makes it, then a ``turn_executed`` marker: recovery runs only what is unmarked
    (``done``), so an interrupted action resumes idempotently (review F9)."""

    results: list[dict[str, Any]] = []
    skipped = False
    if "withdraw" not in done and help_reply and state.open_check is not None:
        # K6-7: measured on every field the accepted turn shows (``_displayed``: its choices, a
        # prediction, a recap...), not the message alone; a solution in a choice gives the check away too.
        # A multiple-choice check's own options, listed again in full, tell the learner nothing new, so they
        # are left out; a turn that lists only some of them narrows the answer and is measured.
        own = [str(option) for option in state.open_check["check"].get("choices") or []]
        displayed = _displayed(turn_obj)
        relisted = bool(own) and set(own) <= {text for field, text in displayed if field == "choice"}
        shown = "\n".join(text for field, text in displayed
                          if not (relisted and field == "choice" and text in own))
        overlap = G.solution_overlap(shown, str(state.open_check["check"]["committed_solution"]))
        from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD

        if overlap >= AUTO_PRIME_REVEAL_THRESHOLD:
            _withdraw(vault, repository, state, overlap=overlap, clock=clock, outcome=outcome, turn_entry=turn_entry)
    if turn_obj.prediction is not None and "prediction" not in done:
        data = turn_obj.prediction.model_dump()
        _append(repository, state, actor="teacher", action="pose_prediction",
                refs=_effect_refs(turn_entry, "prediction"), payload=data, clock=clock)
        state.open_prediction = data
        outcome.shown.append({"kind": "prediction", **data})
    if turn_obj.check is not None and "check" not in done:
        _pose_check(vault, repository, state, turn_obj.check, outcome=outcome, clock=clock, turn_entry=turn_entry,
                    outline=_check_outline(state, turn_obj))
    if turn_obj.visual is not None and "visual" not in done:
        # Reader RW5d P4b: the step's figure, built by the host's figure service (a model call, outside
        # any ledger transaction). With no builder now (``lesson.view``), it waits for the next action.
        if not reads:
            skipped = True
        else:
            _visual(vault, repository, state, turn_obj, builder=builder, outcome=outcome, clock=clock,
                    turn_entry=turn_entry)
    for index, request in enumerate(turn_obj.requests):
        effect = f"request:{index}"
        if effect in done:
            continue
        if (request.action in READ_ACTIONS or isinstance(request, CreateGoalLo)) and not reads:
            skipped = True
            continue
        match request.action:
            case action if action in READ_ACTIONS:
                result = _record_read(vault, repository, state, request, model=model, clock=clock,
                                      turn_entry=turn_entry, effect=effect, deferred=deferred)
                if not deferred:
                    results.append(result)
            case "write_plan":
                _write_plan(vault, repository, state, turn_obj, request, model=model, clock=clock,
                            turn_entry=turn_entry, effect=effect)
            case "forecast":
                _forecast(vault, repository, state, request, model=model, clock=clock, turn_entry=turn_entry,
                          effect=effect)
            case "note_detour":
                _note_detour(vault, repository, state, turn_obj, request, turn_entry=turn_entry, effect=effect,
                             clock=clock)
            case "create_goal_lo":
                if protection_changed(vault, repository, state):
                    outcome.protection_changed = True
                    return results
                from learnloop.teacher.actions import resolve_offer

                offer = resolve_offer(vault, repository, state, request, client=resolver() if resolver else None,
                                         clock=clock)
                entry = _append(repository, state, actor="code", action="topic_offer", refs=_effect_refs(turn_entry, effect),
                                payload=offer, clock=clock)
                outcome.shown.append({"kind": "notice", "text": TP.offer_text(entry),
                                      "_anchors": list(offer.get("anchors") or [])})
            case PR.REQUEST:
                _serve_probe(vault, repository, state, turn_obj, request, turn_entry=turn_entry, effect=effect,
                             model=model, outcome=outcome, clock=clock)
            case "propose_gap":
                _propose_gap(vault, repository, state, request, turn_entry=turn_entry, effect=effect, clock=clock)
            case "close":
                _close(vault, repository, state, reason=str(request.close_reason), recap=request.recap, clock=clock,
                       outcome=outcome, turn_entry=turn_entry, effect=effect)
                break
    if skipped:
        return results
    _append(repository, state, actor="code", action="turn_executed", payload={"turn_id": str(turn_entry["id"])},
            clock=clock)
    state.executed.add(str(turn_entry["id"]))
    return results


def _record_read(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *, model: str | None,
                 clock: Clock | None, turn_entry: Mapping[str, Any], effect: str, deferred: bool) -> dict[str, Any]:
    result = _read_action(vault, repository, state, request, model=model)
    extra = {"tool_call": result.get("tool_call_id")} if result.get("tool_call_id") else None
    entry = _append(repository, state, actor="code", action=request.action, refs=_effect_refs(turn_entry, effect, extra),
                    payload={"request": request.model_dump(exclude_unset=True), "result": result, "deferred": deferred},
                    clock=clock)
    delivery = {"action": request.action, "result": _model_result(result)}
    if deferred:
        state.pending_results.append({"turn_id": entry["id"], **delivery})
    return delivery


def _write_plan(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV2, request: ActionRequestV1,
                *, model: str | None, clock: Clock | None, turn_entry: Mapping[str, Any], effect: str) -> None:
    outline = [node.model_dump(exclude_unset=True) for node in request.plan]
    previous = state.plans[-1]["outline"] if state.plans else None
    with repository.atomic():
        created_at = utc_now_iso(clock)
        version = store.insert_plan(repository.connection(), lesson_id=state.lesson_id, outline=outline,
                                    created_at=created_at)
        entry = _append(repository, state, actor="code", action="write_plan", refs=_effect_refs(turn_entry, effect),
                        payload={"version": version}, clock=clock)
        if _turn_flags(turn_entry)["episodes"]:
            _plan_episodes(vault, repository, state, turn_obj, outline, previous, version=version,
                           entry=entry, model=model, turn_entry=turn_entry, clock=clock)
    state.plans.append({"version": version, "outline": outline, "created_at": created_at})


def _note_detour(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, request: ActionRequestV1,
                 *, turn_entry: Mapping[str, Any] | None, effect: str, clock: Clock | None) -> None:
    """``note_detour`` (§11.7): the hypothesis in the turn's payload (a ``note_detour`` entry, marked as the turn's
    effect) and one ``detour`` episode row, its own savepoint (a refused row rolls back alone, with a warning).
    Logging only: no plan, evidence or schedule changes. The node was resolved at the contract check (a node of the
    plan, this turn's included, or a brief LO); its LO is a vault LO or none (Codex review F1)."""

    node = str(request.node)
    lo = E.node_lo(vault.learning_objects, state, turn_obj, node)
    now = utc_now_iso(clock)
    data = {"node": node, "hypothesis": str(getattr(request, "hypothesis", "") or ""),
            "repair": getattr(request, "repair", None), "p": float(request.p or 0.0), "learning_object_id": lo}
    with repository.atomic():
        entry = _append(repository, state, actor="teacher", action="note_detour",
                        refs=_effect_refs(turn_entry, effect), payload=data, clock=clock)
        E.open_episode(repository, lesson=state.lesson, brief=state.brief, kind="detour", opened_by=str(entry["id"]),
                       opened_at=now, node_id=node, learning_object_id=lo, hypotheses=[data["hypothesis"]],
                       hypothesis_payload_id=str(entry["id"]), repair_class=data["repair"], teacher_p=data["p"])


# =============================================================================
# Teacher TE2: probes and gaps (rev 5 §11.3, §11.7)
# =============================================================================


def _serve_probe(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, request: ActionRequestV1,
                 *, turn_entry: Mapping[str, Any] | None, effect: str, model: str | None, outcome: "_Outcome",
                 clock: Clock | None) -> None:
    """``serve_probe`` (§11.3): its ledger entry, the ``lesson_probe_correct`` receipt (before any serve), FG1's
    generation job and the probe's episode row, in one transaction marked as the turn's effect. The worker writes
    the question; the screen shows *Preparing a question on this…* meanwhile."""

    flags = _turn_flags(turn_entry)
    family = _family_of(model, **flags)
    prompt = _prompt_version(**flags)

    def append(*, actor: str, action: str, refs: Mapping[str, Any] | None, payload: Any) -> dict[str, Any]:
        return _append(repository, state, actor=actor, action=action, refs=refs, payload=payload, clock=clock)

    with repository.atomic():
        data = PR.request(vault, repository, state, turn_obj, request, append=append,
                          effect_refs=_effect_refs(turn_entry, effect), family=family, prompt=prompt,
                          doctrine=DOCTRINE_VERSION, model=model, clock=clock)
    outcome.probe_requested = True
    outcome.shown.append({"kind": "probe", "probe_ref": data["probe_ref"], "status": "preparing",
                          "label": PR.PREPARING})


def _learner_turn(state: LessonState, ref: str | None) -> dict[str, Any] | None:
    """The learner's turn a transcript ``ref`` (``t<seq>``) names, or None."""

    for entry in state.turns:
        if entry["action"] in LEARNER_TEXT_ACTIONS and T2.learner_ref(entry) == str(ref or ""):
            return entry
    return None


def _gap_problem(state: LessonState, index: int, request: ActionRequestV1) -> str | None:
    at = f"requests[{index}]"
    if not getattr(request, "ref", None) or getattr(request, "gap_kind", None) is None \
            or not str(getattr(request, "gap", None) or "").strip():
        return f"{at}: propose_gap needs ref, gap_kind and gap"
    if _learner_turn(state, request.ref) is None:  # type: ignore[attr-defined]
        return f"{at}.ref: not one of the learner's turns; name one as the transcript does (t…)"
    return None


def _gap_learning_object(state: LessonState, learner: Mapping[str, Any]) -> str | None:
    """The LO a gap is about: the check's, when the learner's words answered one; else the lesson's first topic."""

    data = learner.get("payload") or {}
    if learner["action"] == "check_answer" and data.get("check_ref"):
        for entry in state.turns:
            payload = entry.get("payload") or {}
            if entry["action"] == "pose_check" and payload.get("check_ref") == data["check_ref"]:
                return payload.get("learning_object_id")
    if learner["action"] == PR.ANSWER:
        probe = next((p for p in PR.probes(state.turns) if p.ref == data.get("probe_ref")), None)
        if probe is not None and probe.learning_object_id:
            return probe.learning_object_id
    goal = (state.brief.get("goal") or {}).get("learning_object_ids") or []
    return str(goal[0]) if goal else None


def _propose_gap(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *,
                 turn_entry: Mapping[str, Any] | None, effect: str, clock: Clock | None) -> None:
    """``propose_gap`` (§11.7): the learner's words to the text-gap pipeline with ``source_kind = 'lesson'`` (its
    ``propose_gap`` entry is the source; the pipeline reads the learner's turn it names, the teacher's words as the
    context model's reading) and one ``gap`` episode row. Not filed (``filed: false``) with the pipeline off."""

    from learnloop.diagnosis.text_gaps.jobs import enqueue_lesson_gap, pipeline_enabled

    learner = _learner_turn(state, getattr(request, "ref", None))
    if learner is None:
        return
    lo = _gap_learning_object(state, learner)
    flags = _turn_flags(turn_entry)
    data = {"ref": str(request.ref), "learner_turn_id": str(learner["id"]),
            "gap_kind": request.gap_kind, "gap": " ".join(str(request.gap).split()),
            "learning_object_id": lo, "filed": pipeline_enabled(vault),
            "prompt": _prompt_version(**flags)}
    now = utc_now_iso(clock)
    with repository.atomic():
        entry = _append(repository, state, actor="teacher", action="propose_gap",
                        refs=_effect_refs(turn_entry, effect), payload=data, clock=clock)
        job_id = enqueue_lesson_gap(vault, repository, str(entry["id"]), clock=clock)
        if "episodes" in state.capabilities:
            E.open_episode(repository, lesson=state.lesson, brief=state.brief, kind="gap", opened_by=str(entry["id"]),
                           opened_at=now, node_id=None, learning_object_id=lo, hypotheses=[data["gap"]],
                           hypothesis_payload_id=str(entry["id"]), repair_class=data["gap_kind"],
                           refs={"gap_job_id": job_id})


def _plan_episodes(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1,
                   outline: Sequence[Mapping[str, Any]], previous: Sequence[Mapping[str, Any]] | None, *,
                   version: int, entry: Mapping[str, Any], model: str | None,
                   turn_entry: Mapping[str, Any] | None, clock: Clock | None) -> None:
    """A stored plan's TE2-log rows: a ``lesson_node_held`` forecast receipt per node with ``p_held`` (§11.3; each
    receipt its own savepoint, so a refused one leaves its siblings: Codex review F2), and an ``unlogged`` detour
    when it inserts a node before ones the previous plan had and the turn has no ``note_detour`` (so coverage is
    measurable, §11.7). LOs are vault LOs or none (Codex review F1)."""

    from learnloop.scheduling.forecast_receipts import record_receipts

    flags = _turn_flags(turn_entry)
    now = utc_now_iso(clock)
    receipts = E.node_held_receipts(state, outline, learning_objects=vault.learning_objects, version=version,
                                    family=_family_of(model, **flags),
                                    prompt=_prompt_version(**flags), doctrine=DOCTRINE_VERSION,
                                    now=now)
    for receipt in receipts:
        record_receipts(repository, [receipt], vault=vault, clock=clock, created_at=now)
    inserted = E.inserted_nodes(previous, outline)
    if inserted and not any(request.action == "note_detour" for request in turn_obj.requests):
        lo = E.outline_lo(outline, inserted[0], vault.learning_objects)
        E.open_episode(repository, lesson=state.lesson, brief=state.brief, kind="detour", opened_by=str(entry["id"]),
                       opened_at=utc_now_iso(clock), node_id=inserted[0], learning_object_id=lo,
                       repair_class=E.UNLOGGED)


#: Why a built figure isn't shown, by the reserved-question guard's codes (the teacher reads it; an answer key's or the
#: open check's reads "the figure gave an answer away").
_FIGURE_WITHHELD = {
    "reserved_question": "the figure quoted a question kept for an exam, so it isn't shown",
    "protection_unreadable": "the questions kept for an exam couldn't be read, so the figure isn't shown",
}


def _visual(vault: Any, repository: Any, state: LessonState, turn_obj: TeacherTurnV1, *, builder: V.Builder | None,
            outcome: _Outcome, clock: Clock | None, turn_entry: Mapping[str, Any]) -> None:
    """Reader RW5d P4b: build the turn's visual and record it. A shown figure's words pass the lesson's
    guards (a vault item's key; the open check's solution, a check posed in this turn included) and are
    accounted as exposure (reveal rows, basis ``lesson:<id>``) with the record, in one transaction; a
    figure whose words fail a guard is recorded but not shown. Never evidence, never a help row: the
    check's grader sees its question only."""

    resolved = V.resolve(state, turn_obj)
    if resolved is None:
        return
    if protection_changed(vault, repository, state):
        # Before the figure author's call (Codex review F1): the saved goal may carry words of a delivered
        # passage other than the visual's anchors, now protected; nothing is sent, the lesson then ends.
        record = V.not_built_for_protection(resolved)
        outcome.protection_changed = True
    else:
        from learnloop.teacher.actions import caller_for

        record = V.build(vault, repository, state, resolved, builder, caller=caller_for(state))
    text = ""
    # A boundary, after the figure is built: its guards and its reveal rows read one view of the items, read from the
    # files now.
    vault = IV.at_boundary(vault)
    if record["status"] == V.SHOWN:
        row = V.figure_row(repository, str(record["figure_id"]))
        text = V.figure_text(row)
        keys, unreadable = G.lesson_keys(vault, repository, state.los, list(state.minted.values()))
        open_check = (state.open_check or {}).get("check")
        # The figure's words: an answer key, a question kept for an exam or held out (teacher exam-question
        # guard), the open check's solution.
        for verdict in (G.key_guard(text, keys, unreadable), G.reserved_guard(text, G.reserved_book(vault, repository)),
                        G.open_check_guard(text, open_check)):
            if not verdict.ok:
                record = {**record, "status": V.WITHHELD, "code": verdict.reason,
                          "reason": _FIGURE_WITHHELD.get(str(verdict.reason),
                                                         "the figure gave an answer away, so it isn't shown")}
                text = ""
                break
        else:
            record["figure"] = V.summary(row)
            # What the learner reads in it, kept with the record: the lesson's displayed text (the delayed
            # checks never pick a vault item the lesson showed, nor the receipt's exposure miss one).
            record["shown_text"] = text
    with repository.atomic():
        if text:
            # Landing ruling R1: what the figure exposes, frozen on its own record as it is shown.
            record[EXPOSURE_KEY] = _record_reveals(vault, repository, state, text, clock=clock)
        _append(repository, state, actor="code", action="visual",
                refs=_effect_refs(turn_entry, "visual", {"figure": record.get("figure_id")}), payload=record,
                clock=clock)
    outcome.shown.append(_figure_entry(vault, repository, record))


def _figure_entry(vault: Any, repository: Any, record: Mapping[str, Any], *, writes: bool = True) -> dict[str, Any]:
    """A lesson figure as the feed shows it (Reader RW5d P4b): its view NOW, with no predictions. ``writes`` False (LS2,
    the read-only view): nothing is verified again, so a sketch still owed its verification is withheld for now."""

    figure = None
    status = str(record.get("status") or V.FAILED)
    if status == V.SHOWN and record.get("figure_id"):
        figure = V.lesson_view(vault, repository, str(record["figure_id"]), reverify=writes)
        if figure is None:
            status = V.WITHHELD
    return {"kind": "figure", "node": record.get("node"), "goal": record.get("goal"), "status": status,
            "figure": figure}


def _pose_check(vault: Any, repository: Any, state: LessonState, check: CheckV1, *, outcome: _Outcome,
                clock: Clock | None, turn_entry: Mapping[str, Any] | None = None,
                outline: Sequence[Mapping[str, Any]] | None = None) -> None:
    lo = state.node_lo(check.node, outline=outline)
    if lo is None or lo not in vault.learning_objects:
        lo = (state.brief.get("goal") or {}).get("learning_object_ids", [None])[0]
    check_ref = f"c{len(state.minted) + 1}"
    # Idempotent: the item id is the lesson's and the check ref's (a recovered pose rewrites the same file).
    minted = CK.mint_check_item(Path(vault.root), lesson_id=state.lesson_id, check_ref=check_ref, check=check,
                                learning_object_id=str(lo), book=state.book, clock=clock, loaded_vault=vault)
    IV.add_item(vault, minted)
    item_id = minted.id
    data = {"check_ref": check_ref, "item_id": item_id, "learning_object_id": lo, "check": check.model_dump()}
    _append(repository, state, actor="teacher", action="pose_check",
            refs=_effect_refs(turn_entry, "check", {"item": item_id}), payload=data, clock=clock)
    state.minted[check_ref] = item_id
    state.open_check = data
    outcome.vault_changed = True
    outcome.shown.append({"kind": "check", "check_ref": check_ref, "node": check.node, "question": check.question,
                          "form": check.form, "choices": list(check.choices),
                          "unanchored": not bool(check.anchors)})


def _read_action(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *,
                 model: str | None) -> dict[str, Any]:
    from learnloop.teacher import actions as A

    try:
        return A.run_read(vault, repository, state, request, model=model)
    except A.ActionRefused as exc:
        return {"refused": exc.code, "message": str(exc)}


def _forecast(vault: Any, repository: Any, state: LessonState, request: ActionRequestV1, *, model: str | None,
              clock: Clock | None, turn_entry: Mapping[str, Any] | None = None, effect: str = "forecast") -> None:
    from learnloop.scheduling.forecast_receipts import (
        LESSON_CHECK_ATTEMPT,
        LESSON_COLD_OUTCOME,
        ForecastReceipt,
        record_receipts,
    )
    from learnloop.teacher.brief import lo_prediction

    kind = str(request.forecast_kind)
    node = str(request.node)
    flags = _turn_flags(turn_entry)
    family = _family_of(model, **flags)
    now = utc_now_iso(clock)
    if kind == "lesson_check_correct":
        ref = state.open_check["check_ref"] if state.open_check is not None else node
        lo = (state.open_check or {}).get("learning_object_id") or state.node_lo(node)
        inputs = {"lesson_id": state.lesson_id, "check_ref": ref, "learning_object_id": lo, "family": family}
        scope, binding, event = "lesson_check", LESSON_CHECK_ATTEMPT, "lesson_check_correct"
        node = ref
    else:
        lo = state.node_lo(node)
        p_a, recorded, reference = (lo_prediction(vault, repository, lo).get("p") if lo else None), None, None
        if lo and lo in vault.learning_objects:
            # p_A for the committed cold item at its horizon (§12.2; review F5), from the LO's state now;
            # the state rides with the receipt so the pool scores p_A for the item that resolves it.
            from learnloop.learner.lesson_weight import predicted_success

            # The allocation's own boundary: its exclusions and its candidates read one view of the items, read from
            # the files now (the accepted turn's view may be old by the time a recovery runs this effect).
            candidates = IV.at_boundary(vault)
            reference = CK.cold_reference(candidates, repository, lo, lesson_id=state.lesson_id, node_id=node,
                                          exclude=_lesson_shown(candidates, state),
                                          lesson_item_ids=[c["minted_item_id"] for c in state.checks
                                                           if c.get("minted_item_id")],
                                          prior_nodes=_landed_before(state, node), fixed=_fixed_allocation(state))
            row = repository.mastery_state(lo)
            if row is not None:
                recorded = {"mu": float(row.logit_mean), "variance": float(row.logit_variance),
                            "last_evidence_at": row.last_evidence_at}
                p_a = predicted_success(recorded["mu"], recorded["variance"], a=reference["a"], b=reference["b"],
                                        drift=float(vault.config.mastery.sigma2_drift), days=reference["days"])
        inputs = {"lesson_id": state.lesson_id, "node_id": node, "learning_object_id": lo, "family": family,
                  "p_a": p_a, "state": recorded, "reference": reference}
        scope, binding, event = "lesson_node", LESSON_COLD_OUTCOME, "cold_success"
    key = f"{kind}:{state.lesson_id}:{node}:{len(state.forecasts) + 1}"
    # One probability per forecast: the served distribution is built once from the teacher's p, and the
    # receipt's outcomes, its ``p``, its parameter and the journal all carry those exact values (no rounded copy).
    p = float(request.p)
    served = {"success": p, "failure": 1.0 - p}
    receipt = ForecastReceipt(
        receipt_key=key, kind=kind, forecaster="teacher", forecaster_version=family, scope=scope,
        decision_kind="lesson", binding_kind=binding, event=event,
        forecast={"emission_alphabet": ["success", "failure"],
                  "predicted_outcomes": dict(served)},
        inputs=inputs, parameters=[{"name": "p", "value": p, "provenance": "model"}],
        versions={"doctrine": DOCTRINE_VERSION,
                  # The prompt the forecasting turn was written under (Reader RW5d P4b: with the visuals paragraph;
                  # TE2-log: with the episode paragraph).
                  "prompt": _prompt_version(**flags),
                  **({"episodes": E.EPISODES_VERSION} if flags["episodes"] else {}),
                  **({"goal_topics": T2.GOAL_VERSION} if flags["goal_topics"] else {}),
                  **({"te2": T2.TE2_VERSION} if flags["te2"] else {})},
        inputs_as_of=now, p=served["success"],
        columns={"decision_ref": state.lesson_id, "learning_object_id": lo})
    data = {"key": key, "kind": kind, "node": node, "p": served["success"], "learning_object_id": lo,
            "family": family}
    with repository.atomic():
        written = record_receipts(repository, [receipt], vault=vault, clock=clock, created_at=now)
        data["written"] = bool(written)
        _append(repository, state, actor="code", action="forecast", refs=_effect_refs(turn_entry, effect),
                payload=data, clock=clock)
        draw = (inputs.get("reference") or {}).get("draw") if kind == "lesson_step_retained" else None
        if draw and lo:
            # TE6 (spec_teacher_v2 §7.2 step 1): the node's retention commitment is made as it lands, with the draw
            # its forecast just read; a generated question starts being written now.
            DG.commit_at_landing(vault, repository, lesson_id=state.lesson_id, node_id=node, learning_object_id=lo,
                                 draw=draw, clock=clock)
    state.forecasts[key] = data
    if kind == "lesson_step_retained":
        state.landed.append(str(request.node))


# =============================================================================
# Closing
# =============================================================================


def _close(vault: Any, repository: Any, state: LessonState, *, reason: str, recap: str | None, clock: Clock | None,
           outcome: _Outcome, turn_entry: Mapping[str, Any] | None = None, effect: str = "close") -> None:
    """Close the lesson: commit the delayed checks, write the receipt, close the row and append the close
    entry in one transaction (§7 step 7; review F9: never a closed row without its close entry)."""

    from learnloop.teacher import delayed as D

    if state.closed:
        return
    kept_answers: list[str] = []
    with repository.atomic():
        # Everything the close decides on is read under its own write lock: another process may have closed the
        # lesson, written a partial receipt or made a quick question ready since this action read the lesson.
        _reread_ledger(repository, state)
        if state.closed:
            return
        # A boundary: the close's shown items, check candidates and receipt read the items as the files hold them now.
        loaded = IV.at_boundary(vault)
        rows = state.checks
        landed = landed_nodes(state, rows)
        lesson_items_by_lo, forecast_items = _check_items(rows)
        shown = D.shown_vault_items(loaded, displayed_texts(state, extra=[recap] if recap else []))
        delayed_checks: list[dict[str, Any]] = []
        warnings: list[str] = []
        now = utc_now_iso(clock)
        # TE8a: the checks the lesson's partial receipts committed are its own already; the close re-lists them
        # (marked with their partial receipt) and commits only the nodes finished since, plus the lesson's one
        # transfer check.
        committed_before = state.partial_checks()
        # UX-115, and since LS3 for every close reason (budget, goal reached, protection, the learner's): an answer saved
        # but ungraded is kept, unassessed, before the close's checks and receipt (the budget close's order), and the
        # request that saved it is journaled with it; the lesson's other pending inputs are returned after.
        kept_answers = _keep_saved_answers_unassessed(repository, state, because=reason, clock=clock)
        if reason in ("goal_reached", "learner_stop", "budget", "teacher_contract_failure", "plan_unavailable",
                      "protection_changed"):
            delayed_checks, warnings = D.commit_checks(
                loaded, repository, lesson_id=state.lesson_id, landed=landed,
                goal_learning_object_ids=(state.brief.get("goal") or {}).get("learning_object_ids") or [],
                lesson_items_by_lo=lesson_items_by_lo, shown_items=[*state.minted.values(), *shown],
                taught_learning_objects=[node["lo_id"] for node in landed if node.get("lo_id")],
                forecast_items=forecast_items, draw_for=_draw_for(loaded, repository, state), clock=clock,
                fixed=committed_before)
            if DG.on(loaded):
                # TE6: each retention check's commitment and events; a generated question admitted already is
                # screened against everything the lesson displayed, the recap included.
                screen = _delayed_screen(loaded, state, recap, shown)
                exposure = DG.exposure_of(loaded, screen["texts"], screen["minted"], screen["shown"],
                                          unrecoverable=screen.get("unrecoverable") or ())
                warnings = [*warnings, *DG.at_close(loaded, repository, lesson_id=state.lesson_id,
                                                    entries=delayed_checks, exposure=exposure, clock=clock)]
            delayed_checks = [*_with_taught_again(state, rows), *delayed_checks]
        if T2.lesson_te2(state):
            # TE2: an unanswered probe is retired unused with its lesson (its job skipped, its item never served);
            # a gap's and an added topic's episodes close with their outcome.
            _close_te2(vault, repository, state, closed_at=now, clock=clock)
        if "episodes" in state.capabilities:
            # TE2-log: every episode still open closes with the lesson (its own savepoint).
            E.close_episodes(repository, state.lesson_id, closed_at=now, reason="lesson_closed")
        receipt = _receipt(loaded, repository, state, reason=reason, recap=recap, delayed_checks=delayed_checks,
                           warnings=warnings, landed=landed, rows=rows, usage=_lesson_tokens(state, outcome),
                           shown_items=shown, closed_at=now)
        connection = repository.connection()
        store.insert_receipt(connection, lesson_id=state.lesson_id, version=RECEIPT_VERSION, close_reason=reason,
                             receipt=receipt, created_at=now)
        store.close_lesson(connection, state.lesson_id, reason=reason, closed_at=now)
        closed = _append(repository, state, actor="code", action="close",
                         refs=_effect_refs(turn_entry, effect, {"commitments": [
                             c["commitment_id"] for c in delayed_checks if c.get("commitment_id")]}),
                         payload={"reason": reason, "recap": recap, "delayed_checks": delayed_checks}, clock=clock)
        _inputs_at_close(repository, state, closed, clock=clock)
    for ref in kept_answers:
        _drop_submission(repository, state, ref)
    state.lesson["closed_at"], state.lesson["close_reason"] = now, reason
    outcome.shown.append({"kind": "close", "reason": reason, "recap": recap,
                          "delayed_checks": [c for c in delayed_checks if c.get("commitment_id")]})


def _inputs_at_close(repository: Any, state: LessonState, closed: Mapping[str, Any], *, clock: Clock | None) -> None:
    """LS3 (§5.3, ``close``), in the close's transaction: a Close's (or a Continue's) own input is ``done`` naming the
    close row; every other pending input of the lesson is ``returned`` ``lesson_closed``, its words kept (the saved
    answer's request was journaled just before, with its unassessed row)."""

    from learnloop.db.stores import lesson_inputs as inputs

    connection = repository.connection()
    if state.intake is not None and state.intake.resolved is None and state.intake.action in ("close", "resume"):
        _acknowledge(repository, state, closed, I.DONE)
    if not inputs.tables_present(connection):
        return
    for row in inputs.pending_of_lesson(connection, state.lesson_id):
        I.resolve_other(connection, row["request_id"], I.RETURNED, None, disposition="lesson_closed", clock=clock)
        if state.intake is not None and row["request_id"] == state.intake.request_id:
            state.intake.resolved = I.RETURNED


def _reread_ledger(repository: Any, state: LessonState) -> None:
    """Refresh every part of ``state`` that is rebuilt from the ledger (the lesson row, brief and book, turns, checks,
    plans, partial receipts, the open check and prediction, forecasts, what landed or waits) from the ledger as it
    stands now, on the caller's connection (inside its transaction, the caller's own writes included). Only the spend
    gate and the input's outbox handle are this action's alone, and kept: every other field mirrors rows this or another
    process wrote."""

    fresh = load_state(repository, state.lesson_id)
    for name in (f.name for f in dataclass_fields(LessonState)):
        if name not in ("gate", "intake"):
            setattr(state, name, getattr(fresh, name))


def _with_taught_again(state: LessonState, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """TE8a: the partial receipts' entries as the close re-lists them, each with the fact ``taught_again_after_commitment``:
    how many of the lesson's own inline checks on the check's topic came after the sitting that committed it (a
    covariate for later analysis of the check's outcome; it decides nothing: only the content screen withdraws a
    check)."""

    ended = {int(partial["seq"]): str(partial["session_ended_at"]) for partial in state.partials}
    out = []
    for entry in state.partial_entries():
        after = ended.get(int(entry[store.FROM_PARTIAL]), "")
        count = sum(1 for row in rows if str(row["learning_object_id"]) == str(entry.get("learning_object_id"))
                    and str(row["created_at"]) > after)
        out.append({**entry, "taught_again_after_commitment": count})
    return out


def landed_nodes(state: LessonState, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The nodes the lesson landed so far, ``{"id", "lo_id"}`` in landing order: each node its retention forecast
    landed, then each node a check on it was answered fully right (the close's rule, and a partial receipt's)."""

    landed_ids = list(dict.fromkeys(state.landed))
    right_nodes = {row["node_id"] for row in rows if row["status"] == "answered" and (row["correctness"] or 0) >= 1.0}
    for node_id in right_nodes:
        if node_id not in landed_ids:
            landed_ids.append(node_id)
    return [{"id": node_id, "lo_id": state.node_lo(node_id)} for node_id in landed_ids]


def _check_items(rows: Sequence[Mapping[str, Any]]) -> tuple[dict[str, list[str]], dict[str, str]]:
    """The lesson's check items by LO, and per node the cold item its latest answered check weighed its mass against
    (its retention forecast's)."""

    lesson_items_by_lo: dict[str, list[str]] = {}
    forecast_items: dict[str, str] = {}
    for row in rows:
        lesson_items_by_lo.setdefault(row["learning_object_id"], []).append(row["minted_item_id"])
        named = (((row.get("weight_inputs") or {}).get("pool") or {}).get("reference") or {}).get("item_id")
        if row["status"] == "answered" and named:
            forecast_items[str(row["node_id"])] = str(named)
    return lesson_items_by_lo, forecast_items


def _close_delayed_checks(vault: Any, repository: Any, state: LessonState, data: Mapping[str, Any], *,
                          clock: Clock | None = None) -> list[dict[str, Any]]:
    """The close's delayed checks as the lesson view lists them. From TE6 each is read now from the one current
    lifecycle reader (a question written after the close appears, one still being written or missing says so, an
    exposure shows at once), never its question; below the tag, the committed checks as the close recorded them."""

    def title(lo: Any) -> str | None:
        learning_object = vault.learning_objects.get(str(lo or ""))
        return learning_object.title if learning_object is not None else None

    # A lesson sets one later check per step it landed, and one for the whole lesson: each says which step it is
    # for, or several listed together read as contradicting each other. The step's place and words are the plan's.
    outline = state.plans[-1]["outline"] if state.plans else []
    steps = {str(node["id"]): {"at": index + 1, "statement": node.get("statement")} for index, node in enumerate(outline)}

    def step(node_id: Any) -> dict[str, Any] | None:
        found = steps.get(str(node_id)) if node_id else None
        return dict(found) if found else None

    entries = data.get("delayed_checks") or []
    if not DG.on(vault):
        return [{"learning_object_id": c.get("learning_object_id"), "title": title(c.get("learning_object_id")),
                 "purpose": c.get("purpose"), "due": c.get("due"), "step": step(c.get("node_id"))}
                for c in entries if c.get("commitment_id")]
    from learnloop.clock import utc_now_iso
    from learnloop.scheduling import lesson_delayed as LD

    return [{"learning_object_id": c["learning_object_id"], "title": title(c["learning_object_id"]),
             "purpose": c["purpose"], "due": c["due"], "state": c["state"], "reason": c["reason"],
             "step": step(c.get("node_id"))}
            for c in LD.lifecycle(repository, state.lesson_id, entries, now=utc_now_iso(clock))]


def _delayed_screen(vault: Any, state: LessonState, recap: str | None, shown_items: Sequence[str]) -> dict[str, Any]:
    """TE6: what a generated delayed check is screened against (``teacher.displays.screen_inputs``)."""

    return DS.screen_inputs(vault, state.lesson, state.turns, state.book.passages, list(state.minted.values()), recap,
                            shown_items)


def _draw_for(vault: Any, repository: Any, state: LessonState) -> Any:
    """TE6: each landed node's vault-or-generated draw for the close: the one its landing committed, else (a node
    landed at the close, by a right check) the draw on the close's vault pick. None below the tag.

    A node whose landing forecast was written with no commitment landed below the tag (the vault was upgraded while
    the lesson was open): its allocation is its predecessor's, the one its forecast read, so it draws nothing (None)."""

    if not DG.on(vault):
        return None
    committed = {key[1]: check.draw for key, check in DG.checks(repository, state.lesson_id).items() if check.draw}
    landed_before = {str(data.get("node")) for data in state.forecasts.values()
                     if data.get("kind") == "lesson_step_retained"} - set(committed)

    def draw_for(node_id: str, item: Any | None) -> dict[str, Any] | None:
        if node_id in landed_before:
            return None
        return dict(committed.get(node_id) or DG.source_draw(state.lesson_id, node_id,
                                                             vault_item_id=item.id if item is not None else None))

    return draw_for


def _close_te2(vault: Any, repository: Any, state: LessonState, *, closed_at: str, clock: Clock | None) -> None:
    """At a TE2 lesson's close: every unanswered probe retired unused (reason ``lesson_closed``); each gap episode
    closed with the pipeline's result so far (``resolved`` with its action, else ``lesson_closed`` pending); each
    added topic's episode closed with its LO's undo state."""

    with repository.connection() as connection:
        turns = store.turns(connection, state.lesson_id)
    for probe in PR.probes(turns):
        if probe.unanswered:
            PR.retire(vault, repository, state.lesson, turns, probe, reason="lesson_closed", clock=clock)
    if "episodes" not in state.capabilities:
        return
    with repository.connection() as connection:
        rows = [row for row in store.episodes(connection, state.lesson_id) if row["closed_at"] is None
                and row["kind"] in ("gap", "goal_lo")] if store.episode_tables_present(connection) else []
        results = {}
        if rows and E.has_table(connection, "learner_text_gaps"):
            results = {str(r[0]): str(r[1]) for r in connection.execute(
                "SELECT source_id, action FROM learner_text_gaps WHERE source_kind = 'lesson'").fetchall()}
    for row in rows:
        if row["kind"] == "gap":
            action = results.get(str(row["opened_by"]))
            E.close_one(repository, state.lesson_id, str(row["opened_by"]), closed_at=closed_at,
                        reason="resolved" if action else "lesson_closed", outcome={"gap_result": action or "pending"})
        else:
            learning_object = _created_topic(vault, str(row.get("created_lo_id") or ""))
            E.close_one(repository, state.lesson_id, str(row["opened_by"]), closed_at=closed_at,
                        reason="lesson_closed",
                        outcome={"lo_undo_state": learning_object.status if learning_object else "missing"})


def _created_topic(vault: Any, learning_object_id: str) -> Any:
    """An added topic's learning object as its file holds it now (its undo may have changed it since the step began): a
    read of that one file, not of the vault."""

    from learnloop.vault.loader import load_learning_object_file

    path = IV.learning_object_file(vault.root, learning_object_id) if learning_object_id else None
    return load_learning_object_file(path, vault, issues=[]) if path is not None else None


def _receipt_te2_fields(repository: Any, state: LessonState) -> dict[str, Any]:
    """A TE2 lesson's receipt additions (§8.3): its probes (status, item, attempt, grade, independence, the
    refusal reason), its filed gaps and the topics it added (``gaps``, ``created_los``); {} for any other lesson."""

    if not T2.lesson_te2(state):
        return {}
    with repository.connection() as connection:
        turns = store.turns(connection, state.lesson_id)
        gap_jobs = {}
        if E.has_table(connection, "learner_text_gap_jobs"):
            gap_jobs = {str(r[0]): (str(r[1]), str(r[2])) for r in connection.execute(
                "SELECT source_id, id, state FROM learner_text_gap_jobs WHERE source_kind = 'lesson'").fetchall()}
    probes = [{"probe_ref": p.ref, "node": p.node, "learning_object_id": p.learning_object_id, "status": p.status,
               "item_id": p.item_id, "attempt_id": p.attempt_id if p.status == "answered" else None,
               "correctness": p.result.get("correctness"), "independent": p.result.get("independent"),
               "refusal_reason": p.reason if p.status == "refused" else None,
               "retired_because": p.reason if p.status == "retired" else None, "forecast_key": p.forecast_key}
              for p in PR.probes(turns)]
    gaps = []
    for entry in turns:
        if entry["action"] == "propose_gap":
            data = entry.get("payload") or {}
            job = gap_jobs.get(str(entry["id"]))
            gaps.append({"entry_id": str(entry["id"]), "gap_kind": data.get("gap_kind"),
                         "learning_object_id": data.get("learning_object_id"), "filed": bool(data.get("filed")),
                         "job_id": job[0] if job else None, "job_state": job[1] if job else None})
    created = [str((entry.get("payload") or {}).get("learning_object_id")) for entry in turns
               if entry["action"] == "goal_lo"]
    return {"probes": probes, "gaps": gaps, "created_los": created}


def _landed_before(state: Any, node_id: Any) -> list[dict[str, Any]]:
    """The nodes whose retention checks the commitment allocates before ``node_id``'s, as of now (FR3-15): the landed
    nodes in landing order (``_close``'s), up to this node, or all of them when it has not landed yet (it is then
    committed after them)."""

    landed = list(dict.fromkeys(str(node) for node in state.landed))
    before = landed[:landed.index(str(node_id))] if str(node_id) in landed else landed
    return [{"id": node, "lo_id": state.node_lo(node)} for node in before]


def _fixed_allocation(state: Any) -> dict[str, str | None]:
    """TE8a: the nodes the lesson's partial receipts committed, with the vault item each holds in the allocation
    (``teacher.delayed.held_item``); empty without partial receipts."""

    from learnloop.teacher import delayed as D

    return {node: D.held_item(entry) for node, entry in state.partial_checks().items()}


def _lesson_shown(vault: Any, state: LessonState) -> list[str]:
    """The lesson's own check items and the vault items its displayed text reproduced so far."""

    from learnloop.teacher import delayed as D

    return [*state.minted.values(), *D.shown_vault_items(vault, displayed_texts(state))]


def taught_texts(state: LessonState) -> list[str]:
    """What the lesson showed, its words and the passages they cited (TE6's screen reads a closed lesson's)."""

    return _taught(state)


def _taught(state: LessonState) -> list[str]:
    """What the lesson showed so far, its words and the passages they cited (``teacher.displays.taught``)."""

    return DS.taught(displayed_texts(state), state.book.passages)


def displayed_texts(state: LessonState, *, extra: Sequence[str] = ()) -> list[str]:
    """Everything the lesson displayed to the learner so far, and ``extra`` (``teacher.displays.displayed_texts``)."""

    return DS.displayed_texts(state.lesson, state.turns, extra=extra)


def _lesson_reveals(repository: Any, state: LessonState) -> list[Any]:
    """The lesson's reveal rows so far, ``(item, kind, amount)`` in the order they were written."""

    with repository.connection() as connection:
        return connection.execute(
            "SELECT practice_item_id, source_kind, amount FROM reveal_events WHERE basis = ? ORDER BY created_at, id",
            (f"lesson:{state.lesson_id}",)).fetchall()


def _receipt_exposure(vault: Any, state: LessonState, reveal_rows: Sequence[Any],
                      shown_items: Sequence[str]) -> dict[str, Any]:
    """A receipt's ``exposure``: what AD's guard judges the lesson by (the final receipt's, and from TE8a a partial
    receipt's, as of its session's end)."""

    return {"reveals": [{"item_id": r[0], "kind": r[1], "amount": r[2]} for r in reveal_rows],
            "passages": sorted(state.book.passages), "shown_items": list(shown_items),
            # Teacher TE3a (Codex review F1): each delivered passage's reading, ids only, so AD's guard can
            # judge the lesson against later protection (Option B, §14.3) without reading its payloads.
            "readings": _passage_readings(state.book),
            # Codex re-review F1, landing ruling R1: every exposed revision's frozen identity (each display's,
            # and the close's), so a revision protected after a public replacement, made before the close or
            # after it, still withholds the lesson in AD's guard.
            **_receipt_identities(vault, state, [r[0] for r in reveal_rows] + list(shown_items))}


def _receipt(vault: Any, repository: Any, state: LessonState, *, reason: str, recap: str | None,
             delayed_checks: Sequence[Mapping[str, Any]], warnings: Sequence[str], landed: Sequence[Mapping[str, Any]],
             rows: Sequence[Mapping[str, Any]], usage: Mapping[str, int],
             shown_items: Sequence[str] = (), closed_at: str | None = None) -> dict[str, Any]:
    """``LessonReceiptV1`` (§8.3). TE2-log adds ``episodes``, ``minutes`` and ``node_held_forecasts`` while
    ``teacher.episode_log`` is on (absent off: TE1's receipt)."""

    reveal_rows = _lesson_reveals(repository, state)
    landed_ids = {node["id"] for node in landed}
    nodes = []
    plan = state.plans[-1]["outline"] if state.plans else []
    for node in plan or [{"id": lo, "lo_id": lo, "anchors": []} for lo in state.brief.get("goal", {}).get(
            "learning_object_ids", [])]:
        node_checks = [{"attempt_id": row["attempt_id"], "status": row["status"], "correctness": row["correctness"]}
                       for row in rows if row["node_id"] == node["id"]]
        if node["id"] in landed_ids:
            status = "landed"
        elif node_checks:
            status = "taught"
        else:
            status = "uncertain"
        nodes.append({"id": node["id"], "lo_id": node.get("lo_id"), "status": status,
                      "anchors": node.get("anchors") or [], "checks": node_checks})
    weight_inputs = [{
        "check_ref": row["check_ref"], "attempt_id": row["attempt_id"], "tap": row["tap"], "hedge": row["hedge"],
        "predicted_success": row["predicted_success"], "predicted_source": row["predicted_source"],
        "mass_learned": row["mass_learned"], "mass_applied": row["mass_applied"],
        "rule": (row["weight_inputs"] or {}).get("rule"), "forecast_key": row["forecast_correct_key"],
    } for row in rows if row["status"] == "answered"]
    stability_inputs = _stability_inputs(repository, landed, rows, state)
    visuals = [{key: (entry.get("payload") or {}).get(key) for key in ("node", "figure_id", "status", "version")}
               for entry in state.turns if entry["action"] == "visual"]
    episode_fields = _receipt_episode_fields(vault, repository, state, closed_at=closed_at)
    if episode_fields.get("unrecorded"):
        warnings = [*warnings, f"{episode_fields.pop('unrecorded')} detour note(s) have no episode row (refused)"]
    episode_fields.pop("unrecorded", None)
    # TE2: the probes, the filed gaps and the added topics (absent, and gaps/created_los empty, otherwise).
    te2_fields = _receipt_te2_fields(repository, state)
    compacted = C.latest(repository, state.lesson_id)
    return {
        "version": RECEIPT_VERSION,
        **({"summary_version": compacted.summary["version"]} if compacted.summary else {}),
        "lesson_id": state.lesson_id,
        "driver": state.lesson["driver"],
        "model": state.lesson.get("model"),
        "route": state.lesson.get("route"),
        "doctrine": {**doctrine_identity(),
                     **({"goal_topics": T2.GOAL_VERSION} if "goal_topics" in state.capabilities else {})},
        "goal": state.brief.get("goal"),
        "learning_object_ids": state.lesson.get("learning_object_ids"),
        "close_reason": reason,
        "recap": recap,
        "plan_versions": state.plans,
        "nodes": nodes,
        "nodes_summary": [{"id": n["id"], "lo_id": n["lo_id"], "status": n["status"]} for n in nodes],
        "exposure": _receipt_exposure(vault, state, reveal_rows, shown_items),
        "gaps": te2_fields.pop("gaps", []),
        "created_los": te2_fields.pop("created_los", []),
        "delayed_checks": list(delayed_checks),
        "forecasts": sorted(state.forecasts),
        "weight_inputs": weight_inputs,
        "stability_inputs": stability_inputs,
        # ``learner_pick``, or the router decision id of an accepted suggestion (spec §8.3, TE1b).
        "origin": (state.lesson.get("origin_ref") if state.lesson.get("origin") == "router"
                   else state.lesson.get("origin")),
        # The whole lesson (every action's teacher calls; every metered request's settled cost).
        "cost": {**dict(usage), "route": state.lesson.get("route"), "metered_usd": round(_spent_usd(state), 10),
                 "cap_usd": vault.config.teacher.max_lesson_cost_usd},
        "warnings": list(warnings),
        # Reader RW5d P4b: the lesson's figures (absent when it had none: TE1's receipt).
        **({"visuals": visuals} if visuals else {}),
        # TE2-log: the episode ids by kind, the minutes and the placement forecasts (absent off: TE1's receipt).
        **episode_fields,
        **te2_fields,
        # TE6: what this lesson displayed, for every generated check (absent when it has none): a question still being
        # written is screened against it when it lands, and a job retried across the close reads the same inputs the
        # close's screen read, never an empty lesson. The job reads it here instead of the lesson's journal.
        **({"delayed_screen": _delayed_screen(vault, state, recap, shown_items)}
           if any(entry.get("source") == DG.GENERATED for entry in delayed_checks) else {}),
    }


def _passage_readings(book: SourceBook) -> list[dict[str, Any]]:
    """``exposure.readings``: ``{alias, extraction_id, span_id}`` per delivered passage, in alias order (no text)."""

    return [{"alias": alias, "extraction_id": passage.get("extraction_id"), "span_id": passage.get("span_id")}
            for alias, passage in sorted(book.passages.items()) if isinstance(passage, Mapping)]


def _receipt_identities(vault: Any, state: LessonState, item_ids: Sequence[Any]) -> dict[str, Any]:
    """``{"identities": ...}`` for the receipt's exposure (landing ruling R1): the union of the identities frozen on
    each displayed record when it was shown (:data:`EXPOSURE_KEY`: an accepted turn, a shown figure, a served probe's
    question) and the close's own (the recap; every item the close counts as exposed, as the vault holds it now),
    deduplicated, in id order; never the close-time one alone. ``{}`` when a displayed record carries no frozen
    identities (shown before this rule): the exposure cannot be told, so AD reads every exposed item as unidentified
    and withholds the receipt (fail closed)."""

    from learnloop.algorithm_versions import open_lessons_on

    feedback_shown = open_lessons_on(state.lesson.get("algorithm_version"))
    frozen: list[Any] = []
    for entry in state.turns:
        payload = entry.get("payload") or {}
        displayed = (entry["action"] == "teacher_turn" and entry["validation"] == "ok") or (
            entry["action"] == "visual" and payload.get("shown_text")) or entry["action"] == PR.SERVED or (
            # TE8a: a result's grader feedback, shown beside it from the open-lessons tag.
            feedback_shown and entry["action"] in ("check_result", PR.RESULT) and payload.get("grader_feedback"))
        if not displayed:
            continue
        if not isinstance(payload.get(EXPOSURE_KEY), list):
            return {}
        frozen.extend(payload[EXPOSURE_KEY])
    union: dict[str, dict[str, Any]] = {}
    for identity in [*frozen, *_exposed_identities(vault, item_ids)]:
        union.setdefault(json.dumps(identity, sort_keys=True), dict(identity))
    return {"identities": [union[key] for key in sorted(union, key=lambda key: (
        str(union[key].get("practice_item_id")), key))]}


def _receipt_episode_fields(vault: Any, repository: Any, state: LessonState, *,
                            closed_at: str | None) -> dict[str, Any]:
    """§8.3's ``episodes`` (the lesson's episode ids by kind) and ``minutes`` (active and elapsed, and their source;
    never blended), and the ``lesson_node_held`` receipt keys; ``{}`` while ``teacher.episode_log`` is off."""

    if "episodes" not in state.capabilities:
        return {}
    episodes = E.receipt_episodes(repository, state.lesson_id)
    with repository.connection() as connection:
        opened_by = {str(row[0]) for row in connection.execute(
            "SELECT opened_by FROM lesson_episodes WHERE lesson_id = ?", (state.lesson_id,)).fetchall()} \
            if store.episode_tables_present(connection) else set()
        held = [str(row[0]) for row in connection.execute(
            "SELECT receipt_key FROM forecast_receipts WHERE kind = 'lesson_node_held' AND decision_ref = ? "
            "ORDER BY created_at, receipt_key", (state.lesson_id,)).fetchall()] \
            if E.has_table(connection, "forecast_receipts") else []
    notes = [str(entry["id"]) for entry in state.turns if entry["action"] == "note_detour"]
    return {"episodes": episodes, "minutes": E.lesson_minutes(repository, state.lesson, closed_at=closed_at),
            "node_held_forecasts": held, "unrecorded": len([n for n in notes if n not in opened_by])}


def _stability_inputs(repository: Any, landed: Sequence[Mapping[str, Any]], rows: Sequence[Mapping[str, Any]],
                      state: LessonState) -> list[dict[str, Any]]:
    """Per landed node, the liquid-stability inputs ``u`` (§8.3; logged before the family activates)."""

    out = []
    for node in landed:
        lo = node.get("lo_id")
        if not lo:
            continue
        with repository.connection() as connection:
            last = connection.execute(
                "SELECT attempt_type, hints_used, primed, answer_confidence, correctness, id FROM practice_attempts "
                "WHERE learning_object_id = ? ORDER BY created_at DESC, id DESC LIMIT 1", (lo,)).fetchone()
            surprise = None
            if last is not None:
                row = connection.execute("SELECT predictive_surprise FROM attempt_surprise WHERE attempt_id = ?",
                                         (last[5],)).fetchone()
                surprise = row[0] if row else None
        tap = last[3] if last else None
        out.append({
            "node_id": node["id"], "learning_object_id": lo, "how_learned": f"lesson:{state.lesson_id}",
            "checks": [{"correctness": r["correctness"], "status": r["status"]} for r in rows if r["node_id"] == node["id"]],
            "hint_depth": last[1] if last else None, "last_attempt_type": last[0] if last else None,
            "last_tap": tap, "confident_miss": bool(tap is not None and tap >= 4 and last and (last[4] or 0) <= 0.0),
            "last_surprise": surprise,
        })
    return out


# =============================================================================
# The view the desktop shows
# =============================================================================


#: What the screen shows in place of saved words that quote material protected since they were written.
SHOWN_WITHHELD = "This part is now reserved for an exam."
#: ... and when what is protected cannot be read (fail closed).
SHOWN_UNCHECKED = "This part is hidden because LearnLoop couldn't check what's kept for your exams."
#: The feed entry fields that carry saved words (``choices`` is their list).
_SHOWN_FIELDS = ("text", "question", "prompt", "recap", "grader_feedback", "statement")


#: The teacher's passage markers ("[S3]", "[S3] [S4]") with the space before them: the citation guard checks them
#: against the passages the teacher was given, but on the screen they name nothing the learner can open.
_PASSAGE_MARKERS = re.compile(r"\s*\[S\d+\](?:\s*\[S\d+\])*")


def _unmarked(text: Any) -> Any:
    """Saved teacher words as the screen shows them, without the passage markers (the ledger keeps them)."""

    return _PASSAGE_MARKERS.sub("", text) if isinstance(text, str) else text


class _DisplayScreen:
    """Today's protection over a lesson's saved words as the screen shows them: a string that quotes a
    question kept for an exam or held out (``quotes_reserved``, the one predicate) or cites a delivered passage that
    is no longer teachable is replaced in plain words. The ledger keeps what was written (replay reads it); only the
    display changes. The learner's own words are shown back as typed."""

    def __init__(self, vault: Any, repository: Any, state: LessonState) -> None:
        self._vault, self._repository, self._state = vault, repository, state
        self._reserved = G.reserved_book(vault, repository)
        self.notice = SHOWN_UNCHECKED if self._reserved.unreadable else SHOWN_WITHHELD
        self._seen: dict[str, bool] = {}
        self._library: Any = None
        self._aliases: dict[str, bool] = {}

    def _alias_ok(self, alias: str) -> bool:
        from learnloop.source_retrieval.section_coverage import CoverageError, Library
        from learnloop.teacher.brief import passage_teachable

        if alias not in self._aliases:
            passage = self._state.book.passages.get(alias)
            try:
                if self._library is None:
                    self._library = Library(self._vault, self._repository)
                self._aliases[alias] = passage is not None and passage_teachable(
                    self._library, str(passage["extraction_id"]), str(passage["span_id"]))
            except CoverageError:
                self._aliases[alias] = False
        return self._aliases[alias]

    def withheld(self, text: Any) -> bool:
        if not isinstance(text, str) or not text:
            return False
        if text not in self._seen:
            self._seen[text] = (G.quotes_reserved(text, self._reserved)
                                or not all(self._alias_ok(alias) for alias in G.cited_aliases(text)))
        return self._seen[text]

    def text(self, text: Any) -> Any:
        return self.notice if self.withheld(text) else _unmarked(text)

    def entry(self, entry: Mapping[str, Any]) -> dict[str, Any]:
        """A feed entry with its saved words screened: a withheld question, prompt or message shows the notice and
        no choices; a withheld recap or feedback alone is replaced, the rest of its card stays."""

        out = dict(entry)
        # A topic proposal's passages (its anchors) are shown by no field, but the proposal is about them.
        anchors = [str(alias) for alias in out.pop("_anchors", None) or []]
        if out.get("kind") == "learner":
            return out
        choices = [str(choice) for choice in out.get("choices") or []]
        hit = (any(self.withheld(out.get(key)) for key in _SHOWN_FIELDS) or any(map(self.withheld, choices))
               or not all(self._alias_ok(alias) for alias in anchors))
        if not hit:
            # Choices keep their markers: a choice's text is also the answer the screen submits, saves, binds and has
            # graded, so only its rendered label drops them (on the desktop, which can tell apart two choices that
            # differ only in their markers).
            for key in _SHOWN_FIELDS:
                if key in out:
                    out[key] = _unmarked(out[key])
            return out
        for key in _SHOWN_FIELDS:
            if key in ("text", "question", "prompt") and key in out:
                out[key] = self.notice
            elif self.withheld(out.get(key)):
                out[key] = self.notice
        if "choices" in out:
            out["choices"] = []
        out["withheld"] = True
        return out


def _plan_positions(state: LessonState) -> list[tuple[Mapping[str, Any], str]]:
    """The latest plan's nodes, each ``current`` (its check is open), ``visited`` (checked or landed, or before a node
    that is) or ``upcoming``: where the lesson is, never what the learner has finished.

    A step the teacher taught by replies alone records no check and no landing, so it would read as not reached for
    the rest of the lesson; the plan is taught in order, so a later step's check or landing means it was passed."""

    plan = state.plans[-1]["outline"] if state.plans else []
    visited = {str(c.get("node_id")) for c in state.checks if c.get("node_id")}
    current = (state.open_check or {}).get("check", {}).get("node") if state.open_check else None
    reached = [index for index, node in enumerate(plan)
               if node["id"] == current or node["id"] in visited or node["id"] in state.landed]
    furthest = max(reached, default=-1)
    return [(node, "current" if node["id"] == current else (
                "visited" if index < furthest or node["id"] in visited or node["id"] in state.landed else "upcoming"))
            for index, node in enumerate(plan)]


def lesson_step(state: LessonState) -> dict[str, int] | None:
    """"Step k of n": the current node, else the first not yet reached, else the last; None before a plan. A position
    like the outline's, so a lesson whose every node was visited reads its last step, not "done"."""

    positions = [position for _node, position in _plan_positions(state)]
    if not positions:
        return None
    for wanted in ("current", "upcoming"):
        if wanted in positions:
            return {"at": positions.index(wanted) + 1, "of": len(positions)}
    return {"at": len(positions), "of": len(positions)}


def whereabouts(vault: Any, repository: Any, lesson_id: str, *, clock: Clock | None = None) -> dict[str, Any]:
    """Where a lesson is, for the lessons list and Today's line (no model call, nothing written): its newest turn's
    time, its step, and for a finished lesson the later cold checks its close set, each read as the lesson's own view
    reads it now (so the row says what the close card says)."""

    state = load_state(repository, lesson_id)
    last = max((str(turn.get("created_at") or "") for turn in state.turns), default="")
    later = None
    if state.closed:
        closing = next((turn for turn in reversed(state.turns) if turn["action"] == "close"), None)
        later = _close_delayed_checks(vault, repository, state, (closing or {}).get("payload") or {}, clock=clock)
        # The step's place only: the row shows no lesson text of its own (a protected topic's words stay out).
        later = [{**{key: check.get(key) for key in ("purpose", "due", "state", "reason")},
                  "step": {"at": check["step"]["at"]} if check.get("step") else None} for check in later]
    return {"last_active_at": last or state.lesson.get("opened_at"), "step": lesson_step(state), "later_checks": later}


def view(vault: Any, repository: Any, lesson_id: str, *, outcome: _Outcome | None = None,
         clock: Clock | None = None, writes: bool = True, step: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The lesson as the screen shows it: what was shown, in order, the plan map, the open check
    (never its solution), the open prediction, and the close card. Forecasts, receipts and routes
    stay in the inspector (``inspector``).

    ``writes=False`` (LS2 §7.4, the read-only view, without the lesson lock): no recorded answer's result is delivered
    and no quick question is served (a ready one reads *A quick question is waiting*); ``step`` says whether a step
    runs, and on which lesson."""

    state = load_state(repository, lesson_id)
    te2 = T2.lesson_te2(state)
    if writes and te2 and not state.closed and T2.on(vault) and PR.finish_recorded(
            vault, repository, state.lesson, state.turns, clock=clock,
            account=_display_account(vault, repository, state, clock=clock)):
        # Codex review F3: a recorded answer whose result an interrupted write never appended is delivered now.
        state = load_state(repository, lesson_id)
    # A quick question is shown in the feed where it was served once it was answered (or the lesson closed); an
    # unanswered one is the probe card's.
    answered = {str((entry.get("payload") or {}).get("probe_ref")) for entry in state.turns
                if entry["action"] in (PR.ANSWER, PR.RESULT)}
    feed: list[dict[str, Any]] = []
    visuals_shown = V.active(vault)
    decided_offers = {row["refs"]["offer"] for row in state.turns if row["action"] in ("topic_declined", "topic_requested", "topic_refused")}
    for entry in state.turns:
        data = entry.get("payload") or {}
        action = entry["action"]
        if te2 and action in _TE2_FEED:
            # One feed in recorded order: a probe's question, answer and result where they happened, never after the
            # rest of the lesson (its close card included).
            shown = _te2_feed_entry(vault, action, data, answered=answered, closed=state.closed)
            if shown is not None:
                feed.append(shown)
        elif action == "topic_offer":
            feed.append({"kind": "notice", "text": TP.offer_text(entry, active=not state.closed and
                                                              entry["id"] not in decided_offers),
                         "_anchors": list(data.get("anchors") or [])})
        elif action == "topic_refused":
            feed.append({"kind": "notice", "text": data["message"]})
        elif action == "topic_declined":
            feed.append({"kind": "notice", "text": "Topic declined."})
        elif action == "teacher_turn" and entry["validation"] == "ok":
            turn_data = data.get("turn") or {}
            if turn_data.get("message"):
                feed.append({"kind": "message", "text": turn_data["message"], "choices": turn_data.get("choices") or []})
            if data.get("goal_topics"):
                feed.extend({"kind": "notice", "text": TP.proposal_text(request), "_anchors": list(request.anchors)}
                            for request in _stored_turn(entry).requests if isinstance(request, CreateGoalLo))
        elif action == "pose_prediction":
            feed.append({"kind": "prediction", **{k: data.get(k) for k in ("node", "prompt", "choices")}})
        elif action == "pose_check":
            check = data.get("check") or {}
            feed.append({"kind": "check", "check_ref": data.get("check_ref"), "node": check.get("node"),
                         "question": check.get("question"), "form": check.get("form"),
                         "choices": check.get("choices") or [], "unanchored": not check.get("anchors")})
        elif action in ("learner_reply", "prediction_answer", "check_answer"):
            feed.append({"kind": "learner", "text": data.get("text") or data.get("answer"),
                         "check_ref": data.get("check_ref"), **_unassessed_note(data)})
        elif action == LIBRARY_LOOKUP:
            feed.append({"kind": "learner", "text": data.get("command"), "check_ref": None})
        elif action == "check_result":
            feed.append({"kind": "check_result", **{k: data.get(k) for k in (
                "check_ref", "result", "grader_feedback", "unanchored")},
                "answer_label": "LearnLoop's answer" if data.get("unanchored") else None})
        elif action == "check_withdrawn":
            feed.append({"kind": "notice", "text": "That reply gave the check's answer away, so the check was "
                                                   "withdrawn; it doesn't count either way."})
        elif action == "visual" and visuals_shown:
            # Reader RW5d P4b: the step's figure inline (none while visuals are off: TE1's view).
            feed.append(_figure_entry(vault, repository, data, writes=writes))
        elif action == "close":
            feed.append({"kind": "close", "reason": data.get("reason"), "recap": data.get("recap"),
                         "delayed_checks": _close_delayed_checks(vault, repository, state, data, clock=clock)})
    screen = _DisplayScreen(vault, repository, state)
    feed = [screen.entry(entry) for entry in feed]
    for entry in feed:
        for check in entry.get("delayed_checks") or []:
            check["title"] = screen.text(check.get("title"))
            if check.get("step"):
                check["step"]["statement"] = screen.text(check["step"].get("statement"))
    plan_map = [{"id": node["id"], "statement": screen.text(node.get("statement")), "position": position}
                for node, position in _plan_positions(state)]
    out = {
        "lesson_id": lesson_id,
        "goal": screen.text((state.brief.get("goal") or {}).get("text")),
        "learning_object_ids": state.lesson.get("learning_object_ids"),
        "closed": state.closed,
        "close_reason": state.lesson.get("close_reason"),
        "feed": feed,
        "plan": plan_map,
        "open_check": None if state.open_check is None else screen.entry({
            "check_ref": state.open_check["check_ref"], "question": state.open_check["check"]["question"],
            "form": state.open_check["check"]["form"], "choices": state.open_check["check"].get("choices") or [],
            # An answer submitted before an interruption, shown back so Submit grades the same text.
            "submitted": _shown_submission(repository, state, str(state.open_check["check_ref"]))}),
        # LS3 (§5.2): the prediction's own turn, which an answer names (``prediction_ref``).
        "open_prediction": state.open_prediction and screen.entry(
            {**{k: state.open_prediction.get(k) for k in ("node", "prompt", "choices")},
             "prediction_ref": state.open_prediction_ref}),
        "quick_check": {"learning_object_ids": (state.brief.get("goal") or {}).get("learning_object_ids") or []},
        "inspector": {"doctrine": state.lesson.get("doctrine_version"), "route": state.lesson.get("route"),
                      "model": state.lesson.get("model"), "forecasts": sorted(state.forecasts)},
    }
    if outcome is not None:
        out["shown_now"] = [screen.entry(entry) for entry in outcome.shown]
        out["notices"] = outcome.notices
        out["vault_changed"] = outcome.vault_changed
    # A reopened lesson whose recorded step still waits for the teacher (a restart after the reply was saved)
    # says so, and the screen's Continue answers it with ``resume``.
    out["awaiting_teacher"] = awaiting_teacher(state)
    # The question being prepared when the teacher's call is owed only because it could not be prepared: the screen
    # that watched it being prepared asks for that call itself (no learner action is waiting to be answered).
    out["goes_on_after_refused_question"] = _refused_question_view(repository, state) if out["awaiting_teacher"] else None
    out["step"] = dict(step) if step is not None else {"running": False, "lesson_id": None, "kind": None}
    # LS4 (§8.3): what Continue (or a resend) would meet for the lesson's unresolved work, read from its receipts; never
    # while a step works on it. Read-only.
    if out["step"].get("running"):
        out["continue_note"] = None
    else:
        works = _unresolved_work(repository, state)
        out["continue_note"] = PW.continue_note(repository, lesson_id, works,
                                                optional=_pending_input_work(repository, state))
    if "episodes" in state.capabilities:
        # TE2-log: the screen reports its activity intervals (lesson.activity) only while this is set (after the
        # close its last interval still arrives; the minutes clip every interval to the lesson's own span).
        out["activity_log"] = True
    if T2.lesson_te2(state):
        _view_te2(vault, repository, state, out, clock=clock, writes=writes)
    # LS3 (§5.2): the lesson's last row this view shows, which a reply is based on (``based_on_seq``). With the lock
    # (``writes``) no other process appends meanwhile, so the rows this view wrote (a quick question's serve) count.
    out["revision"] = (_revision(repository, lesson_id) if writes
                       else max((int(turn["seq"]) for turn in state.turns), default=0))
    return out


_TE2_FEED = frozenset({PR.SERVED, PR.ANSWER, PR.RESULT, PR.REFUSED, "goal_lo"})


#: Beside an answer kept unassessed (the lesson's spending limit refused its grader).
UNASSESSED_NOTE = "Saved. This answer wasn't graded."


def _unassessed_note(data: Mapping[str, Any]) -> dict[str, str]:
    return {"note": UNASSESSED_NOTE} if data.get("assessed") is False else {}


def _te2_feed_entry(vault: Any, action: str, data: Mapping[str, Any], *, answered: set[str],
                    closed: bool) -> dict[str, Any] | None:
    """A TE2 turn as the feed shows it, in place (the question as the item states it: nothing is generated again)."""

    if action == PR.SERVED:
        ref = str(data.get("probe_ref"))
        if not (closed or ref in answered):
            return None
        # The question as it was displayed when served (recorded on the row); a row written before that falls back to
        # the item, as it always did.
        question = data.get("question")
        if not question:
            item = (getattr(vault, "practice_items", {}) or {}).get(str(data.get("item_id") or ""))
            if item is None:
                return None
            question = item.prompt
        return {"kind": "probe_question", "probe_ref": ref, "question": question}
    if action == PR.ANSWER:
        return {"kind": "learner", "text": data.get("answer"), "check_ref": None, **_unassessed_note(data)}
    if action == PR.RESULT:
        return {"kind": "probe_result", "probe_ref": data.get("probe_ref"), "result": data.get("result"),
                "grader_feedback": data.get("grader_feedback")}
    if action == PR.REFUSED:
        return {"kind": "notice", "text": "I couldn't prepare that question, so the lesson goes on without it."}
    return {"kind": "notice", "text": f"Added a new topic: {data.get('title')} (from LearnLoop's model)."}


def _view_te2(vault: Any, repository: Any, state: LessonState, out: dict[str, Any], *, clock: Clock | None,
              writes: bool = True) -> None:
    """A TE2 lesson's view additions: the probe card (*Preparing a question on this…* with *Teach it anyway*, or the
    open question, served now through FG1's first-serve claim: the question only, never its key), its results in
    the feed, and the topics the lesson added. Nothing here once TE2 is switched off: an unanswered probe then waits,
    and the lesson's close retires it."""

    # The feed's TE2 entries are placed in recorded order by ``view`` (its loop); here only the probe card.
    out["te2"] = True
    out["probe"] = None
    if state.closed or not T2.on(vault):
        return
    probe = PR.unanswered(state.turns)
    if probe is None:
        return
    if probe.status == "preparing":
        out["probe"] = {"probe_ref": probe.ref, "status": "preparing", "label": PR.PREPARING, "teach_anyway": True}
        return
    if PR.serving_held():
        # A desk window: the question is asked on the lesson screen, so this read neither serves nor shows it.
        out["probe"] = {"probe_ref": probe.ref, "status": "waiting", "label": PR.WAITING, "teach_anyway": False}
        return
    if not writes:
        # LS2 (§7.4): a step holds the lesson lock: nothing is served (the first serve is a write); the question waits.
        # ``held_by`` tells it from a desk window's waiting: the screen reads the lesson again until a view with the lock
        # serves it (the holder may be a step, or a short shared holder such as the probe worker's report).
        out["probe"] = {"probe_ref": probe.ref, "status": "waiting", "label": PR.WAITING_FOR_STEP,
                        "teach_anyway": False, "held_by": "lesson_lock"}
        return
    served = PR.serve(vault, repository, state.lesson, state.turns, clock=clock,
                      account=_display_account(vault, repository, state, clock=clock))
    if served is not None:
        out["probe"] = {"probe_ref": served["probe_ref"], "status": "open", "label": "A quick question first",
                        "question": served["question"], "teach_anyway": False,
                        "submitted": _shown_submission(repository, state, str(served["probe_ref"]))}


def _partial_owed(repository: Any, lesson_id: str) -> bool:
    """Whether a partial receipt would record something now (a node landed that none recorded), read without a write
    transaction; the receipt reads it again under its own."""

    from learnloop.teacher import open_lessons as OL

    with repository.connection() as connection:
        if not OL.lesson_on(store.lesson(connection, lesson_id)) or OL.last_activity(connection, lesson_id) is None:
            return False
        rows = store.checks(connection, lesson_id)
    state = load_state(repository, lesson_id)
    recorded = set(state.partial_nodes())
    return any(str(node["id"]) not in recorded for node in landed_nodes(state, rows))


def write_partial_receipt(vault: Any, repository: Any, lesson_id: str, *, boundary: str, origin: str | None,
                          clock: Clock | None = None) -> bool:
    """TE8a (``teacher.open_lessons``): the lesson's partial receipt at a desktop ``boundary``, when a node landed that
    no partial receipt recorded yet (one short transaction). Its ``seq`` is the lesson's last turn and its end the
    lesson's last activity (``open_lessons.last_activity``), from which its checks are dated. It commits the new nodes'
    retention checks and screens nothing: a generated check is screened when it is served
    (``followup_run.lesson_delayed``). Authority is checked here, whoever calls (``open_lessons.may_write``). True when
    it was written here."""

    from learnloop.teacher import open_lessons as OL

    if not OL.may_write(vault, repository, origin):
        return False
    # The items are read before the write transaction, and only when there is something to write: parsing every item
    # file must not hold SQLite's writer. What decides the receipt is read again inside the transaction.
    if not _partial_owed(repository, lesson_id):
        return False
    loaded = IV.at_boundary(vault)
    with repository.atomic():
        return partial_receipt_in_transaction(vault, loaded, repository, lesson_id, boundary=boundary, clock=clock)


def partial_receipt_in_transaction(vault: Any, loaded: Any, repository: Any, lesson_id: str, *, boundary: str,
                                   clock: Clock | None = None) -> bool:
    """:func:`write_partial_receipt`'s writes, inside the caller's transaction, on ``loaded`` (the items read before
    it): what decides the receipt is read here, under the write lock. A boundary debt's drain writes every open
    lesson's receipt this way in the one transaction that marks the debt repaid. The caller has checked the writer's
    authority."""

    from learnloop.teacher import delayed as D
    from learnloop.teacher import open_lessons as OL

    now = utc_now_iso(clock)
    connection = repository.connection()
    if not OL.lesson_on(store.lesson(connection, lesson_id)):
        return False
    activity = OL.last_activity(connection, lesson_id)
    if activity is None:
        return False
    seq, ended_at = activity
    state = load_state(repository, lesson_id)
    rows = store.checks(connection, lesson_id)
    recorded = set(state.partial_nodes())
    landed = landed_nodes(state, rows)
    new = [node for node in landed if str(node["id"]) not in recorded]
    if not new:
        return False
    shown = D.shown_vault_items(loaded, displayed_texts(state))
    lesson_items_by_lo, forecast_items = _check_items(rows)
    entries, warnings = D.commit_checks(
        loaded, repository, lesson_id=lesson_id, landed=landed,
        goal_learning_object_ids=(state.brief.get("goal") or {}).get("learning_object_ids") or [],
        lesson_items_by_lo=lesson_items_by_lo, shown_items=[*state.minted.values(), *shown],
        taught_learning_objects=[node["lo_id"] for node in landed if node.get("lo_id")],
        forecast_items=forecast_items, draw_for=_draw_for(loaded, repository, state), clock=clock,
        fixed=state.partial_checks(), dated_from=ended_at, with_transfer=False)
    if DG.on(loaded):
        warnings = [*warnings, *DG.at_close(loaded, repository, lesson_id=lesson_id, entries=entries,
                                            exposure=None, clock=clock)]
    new_ids = {str(node["id"]) for node in new}
    nodes = [{"id": str(node["id"]), "lo_id": node.get("lo_id"), "status": "landed"} for node in new]
    receipt = {
        "version": OL.PARTIAL_RECEIPT_VERSION,
        "lesson_id": lesson_id,
        "seq": seq,
        "boundary": boundary,
        "ended_at": ended_at,
        "nodes": nodes,
        "nodes_summary": nodes,
        "delayed_checks": entries,
        "forecasts": sorted(key for key, data in state.forecasts.items()
                            if data.get("kind") == "lesson_step_retained" and str(data.get("node")) in new_ids),
        "exposure": _receipt_exposure(loaded, state, _lesson_reveals(repository, state), shown),
        "warnings": list(warnings),
    }
    return store.insert_partial_receipt(
        connection, lesson_id=lesson_id, seq=seq, version=OL.PARTIAL_RECEIPT_VERSION, session_ended_at=ended_at,
        receipt=receipt, algorithm_version=vault.config.algorithms.algorithm_version, created_at=now)


#: The partial receipt's writers, as a boundary debt's drain takes them (``teacher.boundary_debts``), each looked up
#: when it is called, so what this module holds then is what runs.
PARTIAL_RECEIPTS = BD.Receipts(
    owed=lambda *args, **kwargs: _partial_owed(*args, **kwargs),
    write=lambda *args, **kwargs: write_partial_receipt(*args, **kwargs),
    write_in_transaction=lambda *args, **kwargs: partial_receipt_in_transaction(*args, **kwargs))


def partial_receipts_at(vault: Any, repository: Any, *, boundary: str, origin: str | None,
                        clock: Clock | None = None, spawn: Callable[..., Any] | None = None) -> list[str]:
    """TE8a: a desktop boundary (``open_lessons.BOUNDARIES``): every open lesson opened at the tag that landed a node no
    partial receipt recorded writes one (``open_lessons.write_at_boundary``). Nothing without the writer's authority.

    Beside a running lesson step the boundary writes nothing and leaves a durable debt instead, repaid before any later
    step's first write or by a waiter when the step lets go (``teacher.boundary_debts``; ``spawn`` starts that waiter,
    a plain daemon thread by default)."""

    return BD.at_boundary(vault, repository, boundary=boundary, origin=origin, receipts=PARTIAL_RECEIPTS, clock=clock,
                          spawn=spawn)


def open_lessons(vault: Any, repository: Any) -> list[dict[str, Any]]:
    """Teacher TE2 (§11.8): Today's *Continue your lesson on X*, newest first: every open lesson with its topic in
    plain words. Nothing closes a lesson on a timer. Listed with lessons off too: an open lesson can still be
    read and closed (display only, no model call)."""

    out = []
    with repository.connection() as connection:
        rows = connection.execute("SELECT id FROM lessons WHERE closed_at IS NULL ORDER BY opened_at DESC, id DESC"
                                  ).fetchall()
        lessons = [store.lesson(connection, str(row[0])) for row in rows]
    reserved = G.reserved_book(vault, repository) if lessons else None
    # LS2: the lesson a step is running on says so (Today's line); read once, nothing written.
    working = working_lesson(repository) if lessons else None
    for lesson in lessons:
        if lesson is None:
            continue
        titles = [vault.learning_objects[lo].title for lo in lesson.get("learning_object_ids") or []
                  if lo in vault.learning_objects]
        # The saved goal words pass today's protection, as the lesson's own view shows them.
        goal = lesson.get("goal_text")
        if goal and G.quotes_reserved(str(goal), reserved):
            goal = SHOWN_UNCHECKED if reserved.unreadable else SHOWN_WITHHELD
        where = whereabouts(vault, repository, str(lesson["id"]))
        out.append({"lesson_id": str(lesson["id"]), "title": ", ".join(titles) or str(goal or ""),
                    "goal": goal, "opened_at": lesson.get("opened_at"),
                    "learning_object_ids": list(lesson.get("learning_object_ids") or []),
                    "last_active_at": where["last_active_at"], "step": where["step"],
                    "working": working is not None and working == str(lesson["id"])})
    return out


__all__ = [
    "Clients",
    "LEARNER_ACTIONS",
    "TE2_LEARNER_ACTIONS",
    "open_lessons",
    "LessonError",
    "MAX_CONTRACT_FAILURES",
    "lessons_active",
    "load_state",
    "open_lesson",
    "require_active",
    "transcript",
    "take_turn",
    "view",
]
