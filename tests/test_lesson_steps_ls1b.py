"""Lesson steps in the background, LS1b (spec_lesson_steps_background_v1 §13.3): ``lesson.goal`` off the serial loop.

* LS1b-1: through the stdio loop itself (``server.serve``), ``rpc.ping`` and a Today read answer while the typed goal's
  resolver is blocked; the goal box's poll (``lesson.goal_job``) then reads the resolution, which is what the
  synchronous call returned and wrote.
* The review's focus, a vault switch during the job: the job stays its vault's (a poll from the other vault does not
  find it, nothing is written there, and its result is not delivered when its vault is opened again).
* A repeat of the same request id answers the same job (one resolution), other words under it are ``request_reused``.

Fakes only (C0b's resolver over ``DeliverableFake``); no model call, no network.
"""

from __future__ import annotations

import json
import threading
import time
from contextlib import closing
from typing import Any

import pytest

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.db.connection import connect
from tests.teacher_fakes import build_teacher_vault

WAIT = 20.0
GOAL_TEXT = "eigenvalues, and when diagonalization fails"


class _HeldResolver:
    """C0b's typed-goal resolver with ``DeliverableFake`` as its model, held until released (each call counted)."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, *, hold: bool = True) -> None:
        from learnloop.source_retrieval import deliverables as DL
        from tests.deliverable_fixtures import DeliverableFake

        self.reached = threading.Event()
        self.release = threading.Event()
        if not hold:
            self.release.set()
        self.timed_out = False
        self.calls = 0
        original = DL.resolve_typed_goal
        fake = DeliverableFake(unmatched=("when diagonalization fails",))

        def held(*args: Any, **kwargs: Any) -> Any:
            self.calls += 1
            self.reached.set()
            # Bounded, so the synchronous handler (before LS1b) fails the test instead of hanging the loop for ever.
            if not self.release.wait(5.0):
                self.timed_out = True
            return original(*args, **{**kwargs, "client": fake})

        monkeypatch.setattr(DL, "resolve_typed_goal", held)


class _Out:
    def __init__(self) -> None:
        self.responses: list[dict[str, Any]] = []

    def write(self, text: str) -> None:
        for line in text.splitlines():
            if line.strip():
                self.responses.append(json.loads(line))

    def flush(self) -> None:
        pass

    def by_id(self, request_id: int) -> dict[str, Any] | None:
        return next((response for response in self.responses if response.get("id") == request_id), None)


def _request(request_id: int, method: str, params: dict[str, Any] | None = None) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}) + "\n"


def _resolutions(db_path: Any) -> int:
    with closing(connect(db_path, read_only=True)) as connection:
        return int(connection.execute("SELECT COUNT(*) FROM deliverable_scope_resolutions WHERE goal_id LIKE 'lesson_goal:%'"
                                      ).fetchone()[0])


def _poll_until_done(out: _Out, next_id: list[int], request_id: str):
    """Lines that poll the goal job until it reports done (each poll answered before the next line is read)."""

    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        next_id[0] += 1
        yield _request(next_id[0], "lesson.goal_job", {"requestId": request_id})
        polled = out.by_id(next_id[0])
        if polled is not None and "result" in polled and polled["result"]["done"]:
            return
        time.sleep(0.02)
    raise AssertionError("the goal job never finished")


def test_ls1b_1_ping_and_a_today_read_answer_while_the_resolver_is_blocked(tmp_path, monkeypatch):
    from learnloop_sidecar.server import serve

    paths, repository = build_teacher_vault(tmp_path / "vault", version=LATEST_ALGORITHM_VERSION)
    resolver = _HeldResolver(monkeypatch)
    out = _Out()
    answered_while_held: list[bool] = []
    next_id = [10]

    def lines():
        yield _request(1, "initialize", {"vaultPath": str(paths.root)})
        yield _request(2, "lesson.goal", {"text": GOAL_TEXT, "requestId": "goal_1"})
        assert resolver.reached.wait(WAIT), "the resolver was never called"
        yield _request(3, "rpc.ping")
        yield _request(4, "lesson.open_lessons")
        # Read only after the loop asked for this line, so 3 and 4 were both answered by now.
        answered_while_held.append(not resolver.release.is_set() and out.by_id(3) is not None
                                   and out.by_id(4) is not None)
        resolver.release.set()
        yield from _poll_until_done(out, next_id, "goal_1")

    serve(lines(), out)  # type: ignore[arg-type]
    assert not resolver.timed_out, "the loop waited for the resolver: lesson.goal ran on the serial loop"
    assert answered_while_held == [True]
    started = out.by_id(2)["result"]
    assert started["requestId"] == "goal_1" and started["done"] is False
    assert "result" in out.by_id(3) and out.by_id(4)["result"]["lessons"] == []
    done = out.by_id(next_id[0])["result"]
    assert done["status"] == "done" and done["error"] is None
    found = done["result"]
    assert found["status"] == "ready" and found["unmatched"][0]["phrase"] == "when diagonalization fails"
    assert [topic["learningObjectId"] for topic in found["topics"]]
    # It writes what the synchronous call wrote: the resolution's ledger verdict, once (no lesson row).
    assert resolver.calls == 1 and _resolutions(repository.sqlite_path) == 1
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 0


def test_ls1b_a_vault_switch_during_the_job_keeps_the_job_its_own_vaults(tmp_path, monkeypatch):
    """The review's focus. The job reads and writes only the vault it started in: polled from the vault opened next it
    is not found and nothing is written there; when its own vault is opened again it reads ``failed``
    (``interrupted``): its result is never delivered after the switch."""

    from learnloop_sidecar.server import serve

    first, first_repository = build_teacher_vault(tmp_path / "first", version=LATEST_ALGORITHM_VERSION)
    second, second_repository = build_teacher_vault(tmp_path / "second", version=LATEST_ALGORITHM_VERSION)
    resolver = _HeldResolver(monkeypatch)
    out = _Out()

    def lines():
        yield _request(1, "initialize", {"vaultPath": str(first.root)})
        yield _request(2, "lesson.goal", {"text": GOAL_TEXT, "requestId": "goal_1"})
        assert resolver.reached.wait(WAIT)
        yield _request(3, "initialize", {"vaultPath": str(second.root)})
        yield _request(4, "lesson.goal_job", {"requestId": "goal_1"})
        resolver.release.set()
        # The job's thread ends (its work outlived its vault's turn); then its own vault is opened again.
        deadline = time.monotonic() + WAIT
        while _resolutions(first_repository.sqlite_path) == 0 and time.monotonic() < deadline:
            time.sleep(0.02)
        yield _request(5, "lesson.goal_job", {"requestId": "goal_1"})
        yield _request(6, "initialize", {"vaultPath": str(first.root)})
        deadline = time.monotonic() + WAIT
        polled = None
        index = 6
        while time.monotonic() < deadline:
            index += 1
            yield _request(index, "lesson.goal_job", {"requestId": "goal_1"})
            polled = out.by_id(index)
            if polled is not None and polled.get("result", {}).get("done"):
                break
            time.sleep(0.02)

    serve(lines(), out)  # type: ignore[arg-type]
    assert not resolver.timed_out
    for other_vault in (4, 5):
        error = out.by_id(other_vault)["error"]
        assert error["data"]["code"] == "job_not_found", error
    final = out.responses[-1]["result"]
    assert final["status"] == "failed" and final["result"] is None
    assert final["error"]["code"] == "interrupted"
    # What the resolver wrote is in its own vault only.
    assert _resolutions(second_repository.sqlite_path) == 0
    assert _resolutions(first_repository.sqlite_path) == 1


def test_ls1b_the_same_request_id_answers_the_same_job_and_other_words_are_refused(tmp_path, monkeypatch):
    from learnloop_sidecar.errors import SidecarError
    from learnloop_sidecar.handlers import lesson as H
    from tests.teacher_te1_successor_helpers import _Ctx

    paths, repository = build_teacher_vault(tmp_path / "vault", version=LATEST_ALGORITHM_VERSION)
    ctx = _Ctx(paths, repository)
    resolver = _HeldResolver(monkeypatch)
    first = H.lesson_goal(ctx, H.LessonGoalInput.model_validate({"text": GOAL_TEXT, "requestId": "goal_1"}))
    assert first["done"] is False
    assert resolver.reached.wait(WAIT)
    again = H.lesson_goal(ctx, H.LessonGoalInput.model_validate({"text": GOAL_TEXT, "requestId": "goal_1"}))
    assert again["requestId"] == "goal_1" and again["done"] is False
    with pytest.raises(SidecarError) as reused:
        H.lesson_goal(ctx, H.LessonGoalInput.model_validate({"text": "something else", "requestId": "goal_1"}))
    assert reused.value.code == "request_reused"
    resolver.release.set()
    job = ctx.lesson_goal_jobs.get("", "goal_1")
    assert job is not None and job.done.wait(WAIT)
    done = H.lesson_goal_job(ctx, H.LessonGoalJobInput.model_validate({"requestId": "goal_1"}))
    assert done["status"] == "done" and done["result"]["status"] == "ready"
    assert H.lesson_goal(ctx, H.LessonGoalInput.model_validate({"text": GOAL_TEXT, "requestId": "goal_1"}))["done"]
    assert resolver.calls == 1
    with pytest.raises(SidecarError) as unknown:
        H.lesson_goal_job(ctx, H.LessonGoalJobInput.model_validate({"requestId": "goal_never"}))
    assert unknown.value.code == "job_not_found"


def test_ls1b_a_refusal_before_any_call_is_the_jobs_failure_with_its_words(tmp_path, monkeypatch):
    """Words that reproduce a question kept for an exam are refused before any call, as before; now the job says so."""

    from learnloop_sidecar.handlers import lesson as H
    from tests.teacher_fakes import RESERVED_SENTINEL
    from tests.teacher_te1_successor_helpers import _Ctx

    paths, repository = build_teacher_vault(tmp_path / "vault", version=LATEST_ALGORITHM_VERSION)
    ctx = _Ctx(paths, repository)
    resolver = _HeldResolver(monkeypatch, hold=False)
    H.lesson_goal(ctx, H.LessonGoalInput.model_validate({"text": f"{RESERVED_SENTINEL}: compute it.",
                                                         "requestId": "goal_x"}))
    job = ctx.lesson_goal_jobs.get("", "goal_x")
    assert job is not None and job.done.wait(WAIT)
    failed = H.lesson_goal_job(ctx, H.LessonGoalJobInput.model_validate({"requestId": "goal_x"}))
    assert failed["status"] == "failed" and failed["error"]["code"] == "protected"
    assert resolver.calls == 0
