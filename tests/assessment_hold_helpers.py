"""Shared by the tests of items held for an assessment: an exam item in its reserved pool, and a lesson's delayed check
published by its serve (opened on the desktop, or not), in one lesson vault beside an ordinary item."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from learnloop.followup_serve import identity
from tests.teacher_fakes import RESERVED_ITEM, RESERVED_SENTINEL, close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedAuthor, DelayedLesson, due_clock, force_arm, serve_today

#: Text only the delayed check's key carries.
SENTINEL = "ZQHELDKEY"
#: An item no assessment holds.
ORDINARY = "pi_eig_1"
STATES = ("exam", "published", "opened")


class KeyAuthor(DelayedAuthor):
    def run_followup_probe_authoring(self, context: Any) -> Any:
        authored = super().run_followup_probe_authoring(context)
        authored = authored.model_copy(update={"expected_answer_md": f"{SENTINEL} {authored.expected_answer_md}"})
        self.authored = [*getattr(self, "authored", []), authored]
        return authored


class Stopped(Exception):
    pass


class RecordingModel:
    """Every structured role on the plan's transport: records the prompt and stops the request there."""

    provider_name = "chatgpt_plan"
    provider_type = "chatgpt_plan"
    model = "hold-recording"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def supports(self, capability: str) -> bool:
        return True

    def complete(self, request: Any) -> Any:
        self.prompts.append(str(getattr(request, "prompt", request)))
        raise Stopped


@dataclass
class Held:
    lesson: DelayedLesson
    item_id: str
    #: Text only the held item's key carries.
    key: str
    #: The class's kind: ``exam`` or ``check``.
    kind: str
    state: str
    clock: Any


def make_held(state: str, tmp_path: Any, monkeypatch: Any) -> Held:
    """The lesson vault with the held item in ``state``: ``exam`` (its reserved exam item), ``published`` (a delayed
    check published by Today's serve, not opened) or ``opened`` (taken on the desktop, not answered)."""

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=KeyAuthor())
    if state == "exam":
        return Held(lesson, RESERVED_ITEM, RESERVED_SENTINEL, "exam", "exam", lesson.clock())
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    due = due_clock(check)
    serve_today(lesson, due)
    assert check.item_id in lesson.vault().practice_items
    if state == "opened":
        assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                    clock=due).granted
    return Held(lesson, check.item_id, SENTINEL, "check", state, due)


#: The states of a question held from the learner that a generated question may not repeat: an exam item, a delayed
#: check sealed (no item yet: only its digests are kept) and published.
QUESTION_STATES = ("exam", "sealed", "published")


@dataclass
class HeldQuestion:
    lesson: DelayedLesson
    #: Its learning object, its question and its key as the learner would see them.
    learning_object_id: str
    prompt: str
    key: str


def held_question(state: str, tmp_path: Any, monkeypatch: Any) -> HeldQuestion:
    """The lesson vault with a question in ``state`` (:data:`QUESTION_STATES`)."""

    if state != "sealed":
        held = make_held(state, tmp_path, monkeypatch)
        item = held.lesson.vault().practice_items[held.item_id]
        return HeldQuestion(held.lesson, item.learning_object_id, item.prompt, str(item.expected_answer))
    force_arm(monkeypatch, "generated")
    author = KeyAuthor()
    lesson = DelayedLesson(tmp_path, [plan_turn], author=author)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert check.item_id not in lesson.vault().practice_items
    [authored] = author.authored
    return HeldQuestion(lesson, "lo_eigen", authored.prompt_md, authored.expected_answer_md)


def exam_answer_awaiting_release(held: Held) -> str:
    """An exam item's answer recorded by its sitting while the pool is still reserved (an interrupted finish): the
    item stays held."""

    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.ids import new_ulid
    from tests.exam_session_helpers import _grade

    assert held.kind == "exam"
    return apply_attempt(held.lesson.vault(), held.lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=held.item_id, learner_answer_md="My exam answer.",
                           attempt_type="independent_attempt", evidence_origin="human"),
        attempt_id=new_ulid(), grade=_grade(2), grading_source="ai"), clock=held.clock).attempt_id


def sidecar(lesson: DelayedLesson) -> Any:
    from learnloop_sidecar.context import SidecarContext

    ctx = SidecarContext()
    ctx.load(lesson.paths.root, maintenance=False)
    return ctx


def rpc(ctx: Any, name: str, params: dict[str, Any]) -> dict[str, Any]:
    from learnloop_sidecar.server import _handle

    return _handle(ctx, {"jsonrpc": "2.0", "id": 1, "method": name, "params": params})


def code(response: dict[str, Any]) -> str | None:
    if "error" not in response:
        return None
    return (response["error"].get("data") or {}).get("code") or str(response["error"].get("code"))
