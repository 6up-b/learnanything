"""A lesson step as a polled job: ``lesson.step`` runs ``lesson.turn``'s work on a thread the context owns and answers at
once; ``lesson.step_job`` polls it; ``lesson.step_cancel`` stops waiting for it.

What a cancel does: a request not yet sent is refused before it is sent (no receipt), the learner's step stays journalled
and the lesson waits as an outage leaves it (``awaiting_teacher``; Continue's ``resume`` answers it); a request already
sent finishes, its turn is recorded and paid inside the lesson's envelope, and Continue shows it. Nothing closes and
nothing is written for the cancel. One step per lesson at a time; the check-open refusal and lessons-off come back on the
request; a vault switch interrupts. An answer to a lesson check is saved before its grading request, so a cancel there
loses nothing. Every model is a fake; no network."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

import pytest

from learnloop_sidecar import polled_jobs as PJ
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers import lesson as H
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, plan_turn

WAIT = 20.0
READY = SimpleNamespace(ready=True)


class HeldTeacher(TeacherFake):
    """The fake teacher and grader. Each request is one physical model request through the context's request gate,
    as a provider's is (so a lesson's envelope admits it, or refuses it before it is sent); a teacher turn can be
    held inside that request until released."""

    def __init__(self, turns: list[Any]) -> None:
        super().__init__(turns)
        self.hold = False
        self.entered = threading.Event()
        self.release = threading.Event()

    def complete(self, request: Any) -> Any:
        from learnloop.ai.execution import model_call

        with model_call(self, purpose=f"{request.purpose}:fake_request", prompt=request.prompt):
            if self.hold and request.purpose == "teacher_turn":
                self.entered.set()
                assert self.release.wait(WAIT), "the held teacher turn was never released"
            return super().complete(request)

    def run_blind_grading_proposal(self, context: Any) -> Any:
        from learnloop.ai.execution import model_call

        with model_call(self, purpose="blind_grading:fake_request", prompt=str(context.attempt_id)):
            return super().run_blind_grading_proposal(context)


class Route:
    """The teacher's and the grader's routes: ready or down, and optionally held before the request (on the step's
    thread, before anything is sent)."""

    def __init__(self, fake: TeacherFake) -> None:
        self.fake = fake
        self.ready = True
        self.hold_before: str | None = None
        self.reached = threading.Event()
        self.release = threading.Event()

    def _resolve(self, task: str) -> Any:
        if self.hold_before == task:
            self.reached.set()
            assert self.release.wait(WAIT), "the held route was never released"
        return self.fake

    def teacher(self, _root: Any, _config: Any, task: str) -> Any:
        assert task == "teacher"
        client = self._resolve("teacher")
        return ("fake_teacher", READY if self.ready else SimpleNamespace(ready=False), client if self.ready else None)

    def grading(self, _vault: Any, override: Any = None) -> Any:
        return ("fake_teacher", READY, self._resolve("grading"))


@pytest.fixture
def world(tmp_path, monkeypatch):
    import learnloop.ai.routing as routing

    paths, repository = build_teacher_vault(tmp_path / "vault")
    fake = HeldTeacher([plan_turn, check_turn()])
    route = Route(fake)
    monkeypatch.setattr(routing, "ready_client_for_task", route.teacher)
    monkeypatch.setattr(H, "ready_grading_provider", route.grading)
    ctx = SidecarContext()
    ctx.load(paths.root)
    try:
        yield SimpleNamespace(paths=paths, repository=repository, ctx=ctx, fake=fake, route=route)
    finally:
        fake.release.set()
        route.release.set()
        ctx.close()
        registry = getattr(ctx, "lesson_step_jobs", None)
        for job in list(registry._jobs.values()) if registry is not None else []:
            if job.thread is not None:
                job.thread.join(WAIT)
                assert not job.thread.is_alive(), f"step {job.job_id} outlived its test"


def call(ctx: SidecarContext, name: str, params: dict[str, Any]) -> dict[str, Any]:
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(dict(params)))


def opened(world) -> str:
    """A lesson opened the old way (one request), planned, its first check posed after one reply."""

    view = call(world.ctx, "lesson.turn", {"action": "open", "entry": "learning_object", "learningObjectIds": ["lo_eigen"]})
    return str(view["lessonId"])


def wait_step(world, request_id: str) -> dict[str, Any]:
    """Wait on the step itself (a poll never waits), then poll it once."""

    job = world.ctx.lesson_step_jobs.get(PJ.vault_key(world.ctx), request_id)
    assert job is not None and job.done.wait(WAIT), f"step {request_id} did not finish"
    if job.thread is not None:
        job.thread.join(WAIT)
    return call(world.ctx, "lesson.step_job", {"requestId": request_id})


def receipts(world, request_id: str) -> int:
    """The step's physical model requests on record (an operation that sent none keeps only its own failed row)."""

    with world.repository.connection() as connection:
        return int(connection.execute("SELECT COUNT(*) FROM model_call_receipts WHERE owner_id = ? AND purpose LIKE ?",
                                      (f"{H.STEP_KIND}:{request_id}", "%:fake_request")).fetchone()[0])


def teacher_calls(fake: TeacherFake) -> int:
    return sum(1 for purpose, _prompt in fake.prompts if purpose == "teacher_turn")


def test_the_rpcs_are_registered_desktop_only():
    from learnloop_mobile.allowlist import ALLOWLIST

    assert H.LESSON_STEP_RPCS == ("lesson.step", "lesson.step_job", "lesson.step_cancel")
    for name in H.LESSON_STEP_RPCS:
        assert name in METHOD_REGISTRY and name not in ALLOWLIST


def test_a_step_answers_at_once_and_other_requests_are_answered_while_the_teacher_writes(world):
    lesson_id = opened(world)
    world.fake.hold = True
    started = call(world.ctx, "lesson.step", {"requestId": "s1", "action": "reply", "lessonId": lesson_id, "text": "go"})
    assert started["status"] in ("queued", "running") and started["done"] is False
    assert world.fake.entered.wait(WAIT)
    # The teacher's request is in flight: a read of the lesson is answered now, the learner's words already in it.
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert view["awaitingTeacher"] is True and any(entry["kind"] == "learner" and entry["text"] == "go" for entry in view["feed"])
    polled = call(world.ctx, "lesson.step_job", {"requestId": "s1"})
    assert (polled["status"], polled["done"], polled["sent"]) == ("running", False, True)
    world.fake.release.set()
    final = wait_step(world, "s1")
    assert (final["status"], final["done"], final["lessonId"]) == ("done", True, lesson_id)
    assert final["view"]["lessonId"] == lesson_id and final["view"]["awaitingTeacher"] is False
    assert receipts(world, "s1") >= 1


def test_cancel_before_the_request_is_sent_sends_nothing_and_continue_answers_the_kept_step(world):
    lesson_id = opened(world)
    before = teacher_calls(world.fake)
    world.route.hold_before = "teacher"
    call(world.ctx, "lesson.step", {"requestId": "s_early", "action": "reply", "lessonId": lesson_id, "text": "why?"})
    assert world.route.reached.wait(WAIT)
    cancelled = call(world.ctx, "lesson.step_cancel", {"requestId": "s_early"})
    assert cancelled["status"] == "cancelled" and cancelled["done"] is False  # its thread is still running
    world.route.release.set()
    final = wait_step(world, "s_early")
    assert (final["status"], final["done"], final["sent"], final["kept"], final["view"]) == (
        "cancelled", True, False, False, None)
    assert teacher_calls(world.fake) == before and receipts(world, "s_early") == 0
    # The reply is kept and the lesson waits for the teacher, exactly as an outage leaves it.
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert view["closed"] is False and view["awaitingTeacher"] is True
    assert [entry["text"] for entry in view["feed"] if entry["kind"] == "learner"][-1] == "why?"
    world.route.hold_before = None
    resumed = call(world.ctx, "lesson.step", {"requestId": "s_continue", "action": "resume", "lessonId": lesson_id})
    assert resumed["status"] in ("queued", "running", "done")
    final = wait_step(world, "s_continue")
    assert final["status"] == "done" and final["view"]["awaitingTeacher"] is False
    assert teacher_calls(world.fake) == before + 1


def test_cancel_after_the_request_was_sent_keeps_the_turn_and_its_receipt(world):
    lesson_id = opened(world)
    before = teacher_calls(world.fake)
    world.fake.hold = True
    call(world.ctx, "lesson.step", {"requestId": "s_late", "action": "reply", "lessonId": lesson_id, "text": "go on"})
    assert world.fake.entered.wait(WAIT)
    assert call(world.ctx, "lesson.step_cancel", {"requestId": "s_late"})["status"] == "cancelled"
    world.fake.release.set()
    final = wait_step(world, "s_late")
    assert (final["status"], final["done"], final["sent"], final["kept"], final["view"]) == (
        "cancelled", True, True, True, None)
    assert teacher_calls(world.fake) == before + 1 and receipts(world, "s_late") >= 1
    # The turn the sent request wrote is the lesson's: Continue shows it (nothing waits for the teacher any more).
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert view["awaitingTeacher"] is False and view["closed"] is False
    assert view["feed"][-1]["kind"] in ("message", "check")
    # Cancelling a finished step changes nothing.
    assert call(world.ctx, "lesson.step_cancel", {"requestId": "s_late"}) == final


def test_one_step_per_lesson_and_a_repeated_id_answers_the_same_step(world):
    lesson_id = opened(world)
    world.fake.hold = True
    params = {"requestId": "s_one", "action": "reply", "lessonId": lesson_id, "text": "first"}
    call(world.ctx, "lesson.step", params)
    assert world.fake.entered.wait(WAIT)
    with pytest.raises(SidecarError) as busy:
        call(world.ctx, "lesson.step", {"requestId": "s_two", "action": "reply", "lessonId": lesson_id, "text": "second"})
    assert busy.value.code == "lesson_busy" and busy.value.retryable
    again = call(world.ctx, "lesson.step", params)
    assert again["requestId"] == "s_one" and again["status"] == "running"
    with pytest.raises(SidecarError) as reused:
        call(world.ctx, "lesson.step", {**params, "text": "other words"})
    assert reused.value.code == "request_reused"
    world.fake.release.set()
    assert wait_step(world, "s_one")["status"] == "done"


def test_refusals_come_back_on_the_request_and_start_no_step(world, monkeypatch):
    import learnloop_sidecar.check_hold as check_hold
    from tests.ux_phase1_support import set_config

    lesson_id = opened(world)

    def check_open(_repository: Any) -> None:
        raise SidecarError("check_open", "Finish the check first.")

    monkeypatch.setattr(check_hold, "refuse_while_check_open", check_open)
    with pytest.raises(SidecarError) as refused:
        call(world.ctx, "lesson.step", {"requestId": "s_held", "action": "reply", "lessonId": lesson_id, "text": "x"})
    assert refused.value.code == "check_open"
    assert world.ctx.lesson_step_jobs.known(PJ.vault_key(world.ctx), "s_held") is None
    monkeypatch.undo()
    set_config(world.paths.root, {("teacher", "enabled"): False})
    world.ctx.load(world.paths.root)
    with pytest.raises(SidecarError):
        call(world.ctx, "lesson.step", {"requestId": "s_off", "action": "reply", "lessonId": lesson_id, "text": "x"})
    assert world.ctx.lesson_step_jobs.known(PJ.vault_key(world.ctx), "s_off") is None


def test_an_outage_keeps_the_step_and_resume_answers_it(world):
    lesson_id = opened(world)
    world.route.ready = False
    call(world.ctx, "lesson.step", {"requestId": "s_down", "action": "reply", "lessonId": lesson_id, "text": "hello?"})
    final = wait_step(world, "s_down")
    assert final["status"] == "failed" and final["error"]["code"] == "plan_unavailable" and final["error"]["retryable"]
    assert final["error"]["details"]["retry"] == "resume" and final["lessonId"] == lesson_id
    assert call(world.ctx, "lesson.view", {"lessonId": lesson_id})["awaitingTeacher"] is True
    world.route.ready = True
    call(world.ctx, "lesson.step", {"requestId": "s_back", "action": "resume", "lessonId": lesson_id})
    assert wait_step(world, "s_back")["view"]["awaitingTeacher"] is False


def test_a_vault_switch_interrupts_a_step_before_its_request(world):
    lesson_id = opened(world)
    world.route.hold_before = "teacher"
    before = teacher_calls(world.fake)
    call(world.ctx, "lesson.step", {"requestId": "s_switch", "action": "reply", "lessonId": lesson_id, "text": "x"})
    assert world.route.reached.wait(WAIT)
    PJ.interrupt_vault(world.ctx, world.ctx.vault_root)
    world.route.release.set()
    final = wait_step(world, "s_switch")
    assert final["status"] == "failed" and final["error"]["code"] == "interrupted" and final["error"]["retryable"]
    assert teacher_calls(world.fake) == before and receipts(world, "s_switch") == 0


def test_an_answer_to_a_lesson_check_is_saved_before_its_grading_request_so_a_cancel_there_loses_nothing(world):
    lesson_id = opened(world)
    call(world.ctx, "lesson.turn", {"action": "reply", "lessonId": lesson_id, "text": "go"})
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    check_ref = view["openCheck"]["checkRef"]
    world.route.hold_before = "grading"
    call(world.ctx, "lesson.step", {"requestId": "s_check", "action": "answer_check", "lessonId": lesson_id,
                                    "checkRef": check_ref, "answer": "det(A - tI) = 0"})
    assert world.route.reached.wait(WAIT)
    # Before the grader is asked, the answer is already saved: the reopened lesson shows it back.
    assert call(world.ctx, "lesson.view", {"lessonId": lesson_id})["openCheck"]["submitted"]["answer"] == "det(A - tI) = 0"
    call(world.ctx, "lesson.step_cancel", {"requestId": "s_check"})
    world.route.release.set()
    final = wait_step(world, "s_check")
    assert final["status"] == "cancelled" and final["sent"] is False
    after = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert after["openCheck"]["checkRef"] == check_ref and after["openCheck"]["submitted"]["answer"] == "det(A - tI) = 0"
    assert after["closed"] is False
    # Submitting it again grades that same answer.
    world.route.hold_before = None
    call(world.ctx, "lesson.step", {"requestId": "s_check_again", "action": "answer_check", "lessonId": lesson_id,
                                    "checkRef": check_ref, "answer": "det(A - tI) = 0"})
    graded = wait_step(world, "s_check_again")
    assert graded["status"] == "done"
    assert any(entry["kind"] == "check_result" for entry in graded["view"]["feed"])


def test_lesson_turn_still_answers_its_callers_in_one_request(world):
    lesson_id = opened(world)
    view = call(world.ctx, "lesson.turn", {"action": "reply", "lessonId": lesson_id, "text": "go"})
    assert view["lessonId"] == lesson_id and view["awaitingTeacher"] is False
    # No job: the old call is its own request, as before.
    assert getattr(world.ctx, "lesson_step_jobs", None) is None


def test_closing_the_context_interrupts_a_step_before_its_request(world):
    """Inside a lesson its spend gate stands in for the job's gates, so the step's own control carries the close."""

    lesson_id = opened(world)
    world.route.hold_before = "teacher"
    before = teacher_calls(world.fake)
    call(world.ctx, "lesson.step", {"requestId": "s_close", "action": "reply", "lessonId": lesson_id, "text": "x"})
    assert world.route.reached.wait(WAIT)
    world.ctx.background_jobs.cancel()  # a close ends the epoch the step started in
    world.route.release.set()
    final = wait_step(world, "s_close")
    assert final["status"] == "failed" and final["error"]["code"] == "interrupted" and final["error"]["retryable"]
    assert teacher_calls(world.fake) == before and receipts(world, "s_close") == 0
