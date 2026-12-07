"""What the lesson step test files share: the held fake teacher and grader, the routes, the world fixture, and the calls
(``tests/test_lesson_step_jobs.py``, ``tests/test_lesson_one_worker.py``). Every model is a fake; no network."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

import pytest

from learnloop_sidecar import polled_jobs as PJ
from learnloop_sidecar.context import SidecarContext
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
