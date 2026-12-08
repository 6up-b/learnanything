"""Lesson steps in the background, LS1 (spec_lesson_steps_background_v1 §13.2): the sidecar's pre-existing defects.

* LS1-1: a polled job whose thread cannot start leaves no job and no remembered id, and takes no running slot, for
  every polled-job user (the registry itself, and the companion's ask through the sidecar).
* LS1-2: replacing a saved lesson answer is one transaction: a failure between the old checkpoint's removal and the
  new one's save leaves the old answer, never none.
* LS1-3: the close reads what it decides on inside its own transaction: a partial receipt committed by another process
  while the teacher writes the recap is counted once (subprocess). Since LS2 (the lesson lock) a close, a lesson turn or
  a quick question's report from another process cannot commit during the recap at all: the other process's step is
  refused (``lesson_busy``, nothing written) and the worker's report waits for the step to end (it then finds the probe
  retired and writes nothing); those cases now pin that.
* LS1-4: when recording a failed action's usage also fails (a busy database), the learner gets the teacher's failure,
  not the bookkeeping's.

Fakes only; no model call, no network.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from learnloop.db.stores import lessons as store
from learnloop.db.stores import model_calls
from learnloop.teacher import service as S
from learnloop_sidecar import polled_jobs as PJ
from learnloop_sidecar.background_jobs import BackgroundJobs
from tests.companion_rd3a_helpers import HeldTutor, ask_params, job_of, wait_job, workbench_contexts
from tests.reading_path_fixtures import call
from tests.teacher_fakes import TeacherFake, check_turn, clients, close_turn, landed_turn
from tests.teacher_te2_probes_helpers import _Lesson, probe_turn
from tests.teacher_te8a_helpers import commitments, open_lesson, partials

REPO = Path(__file__).resolve().parents[1]


# -- LS1-1: a thread that cannot start ------------------------------------------------------------------------------


class _NoThreads(BackgroundJobs):
    """A context whose job threads cannot start (the platform refused a new thread)."""

    def spawn(self, target: Any, *, name: str, epoch: int | None = None) -> Any:
        raise RuntimeError("can't start new thread")


@pytest.fixture
def workbench(tmp_path, monkeypatch):
    with workbench_contexts(tmp_path, monkeypatch) as make:
        yield make


def test_ls1_1_a_job_whose_thread_cannot_start_is_not_registered(workbench):
    tutor = HeldTutor(hold=False)
    _paths, ctx, _repository, _spans = workbench(tutor)
    ctx.companion_ask_jobs = PJ.PolledJobs(running=1, remember_ids=True)
    working = ctx.background_jobs
    ctx.background_jobs = _NoThreads()
    try:
        with pytest.raises(Exception) as refused:
            call(ctx, "companion.ask", ask_params("req_1"))
        assert "thread" in str(refused.value) or getattr(refused.value, "code", None) == "internal"
        # No queued entry without a thread, and no remembered id.
        assert job_of(ctx, "req_1") is None
        assert ctx.companion_ask_jobs.known(PJ.vault_key(ctx), "req_1") is None
    finally:
        ctx.background_jobs = working
    # The one running slot was not consumed: a new ask runs ...
    call(ctx, "companion.ask", ask_params("req_2", question="what does a zero determinant mean?"))
    assert wait_job(ctx, "req_2")["status"] == "done"
    # ... and the same id asked again is a fresh request that runs (never "queued" for ever, never expired).
    call(ctx, "companion.ask", ask_params("req_1"))
    assert wait_job(ctx, "req_1")["status"] == "done"
    assert len(tutor.prompts) == 2


@pytest.mark.parametrize("remember_ids", [True, False])
def test_ls1_1_every_registry_rolls_back_a_start_whose_thread_failed(workbench, remember_ids):
    _paths, ctx, _repository, _spans = workbench(HeldTutor(hold=False))
    jobs = PJ.registry(ctx, "ls1_test_jobs", running=1, remember_ids=remember_ids)
    working = ctx.background_jobs
    ctx.background_jobs = _NoThreads()
    try:
        with pytest.raises(RuntimeError):
            jobs.start(ctx, kind="ls1", job_id="j1", work=lambda job: "never")
    finally:
        ctx.background_jobs = working
    assert jobs.known(PJ.vault_key(ctx), "j1") is None and jobs.kept_count() == 0
    started = jobs.start(ctx, kind="ls1", job_id="j1", work=lambda job: "ran")
    assert started.done.wait(20) and started.result == "ran"


# -- LS1-2: one transaction replaces a saved answer ---------------------------------------------------------------


ANSWER = {"answer": "det(A - tI) = 0", "thinking": "the characteristic polynomial", "tap": 4}
EDITED = {"answer": "the roots of det(A - tI) = 0", "thinking": "edited", "tap": 3}


def _saved_answer_lesson(tmp_path, monkeypatch):
    """A lesson with its check open and an answer saved whose grade failed (the grader is down)."""

    from learnloop.teacher import checks as CK

    def grade(*args, **kwargs):
        raise RuntimeError("the grader is unavailable")

    monkeypatch.setattr(CK, "grade_answer", grade)
    lesson = _Lesson(tmp_path, [check_turn()])
    lesson.act("reply", {"text": "and?"})
    check_ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError) as failed:
        lesson.act("answer_check", ANSWER)
    assert failed.value.code == "grading_unavailable"
    return lesson, check_ref


def _saved(lesson, check_ref):
    return S.submission(lesson.repository, S.load_state(lesson.repository, lesson.lesson_id), check_ref)


def test_ls1_2_a_failure_while_replacing_a_saved_answer_keeps_the_old_one(tmp_path, monkeypatch):
    lesson, check_ref = _saved_answer_lesson(tmp_path, monkeypatch)
    assert _saved(lesson, check_ref)["answer"] == ANSWER["answer"]
    real = model_calls.insert_checkpoint

    def crash(connection, cache_key, **kwargs):
        if cache_key.startswith(S.SUBMISSION_PURPOSE):
            raise sqlite3.OperationalError("disk I/O error")  # the process dies between the removal and the save
        return real(connection, cache_key, **kwargs)

    monkeypatch.setattr(model_calls, "insert_checkpoint", crash)
    with pytest.raises(sqlite3.OperationalError):
        lesson.act("answer_check", EDITED)
    kept = _saved(lesson, check_ref)
    assert kept is not None, "the old answer was removed and the new one never saved"
    assert {k: kept[k] for k in ANSWER} == ANSWER
    # Saved again with the save working: the edited answer replaces it (one row, the new text).
    monkeypatch.setattr(model_calls, "insert_checkpoint", real)
    with pytest.raises(S.LessonError):
        lesson.act("answer_check", EDITED)
    assert {k: _saved(lesson, check_ref)[k] for k in EDITED} == EDITED
    assert lesson.rows("SELECT COUNT(*) FROM model_work_checkpoints WHERE purpose = ?", (S.SUBMISSION_PURPOSE,)) == [
        (1,)]


# -- LS1-3: the close re-reads inside its transaction (another process commits while the teacher writes) -----------


_CHILD = r"""
import json, sys
from pathlib import Path
from datetime import datetime
from types import SimpleNamespace

import pytest

from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault

job = json.loads(sys.argv[1])
root, lesson_id, clock = job["root"], job["lesson_id"], FrozenClock(datetime.fromisoformat(job["at"]))
vault = load_vault(Path(root))
repository = Repository.attach(Path(job["db"]))
if job["op"] == "partial":
    from tests.teacher_te6_helpers import force_arm

    force_arm(pytest.MonkeyPatch(), "vault")  # the parent's arm: the draw is not this test's subject
    print(json.dumps(S.write_partial_receipt(vault, repository, lesson_id, boundary=OL.AT_SESSION_START,
                                             origin=OL.DESKTOP, clock=clock)))
elif job["op"] == "ready":
    from learnloop.followup_run.jobs import process_next_job
    from tests.teacher_te2_probes_helpers import ProbeAuthor

    class MarkedAuthor(ProbeAuthor):
        def run_followup_probe_authoring(self, context):
            done = super().run_followup_probe_authoring(context)
            Path(job["marker"]).write_text("authored", encoding="utf-8")
            return done

    outcome = process_next_job(vault, repository, owner="ls1-child", clients=SimpleNamespace(author=MarkedAuthor()),
                               clock=clock)
    print(json.dumps(outcome is not None))
elif job["op"] == "check_saved":
    # Another process's lesson turn poses a check; the learner answers it and the grade fails, so the answer is saved.
    from learnloop.teacher import checks as CK
    from tests.teacher_fakes import TeacherFake, check_turn, clients

    fake = TeacherFake([check_turn()])
    try:
        S.take_turn(vault, repository, lesson_id=lesson_id, action="reply", payload={"text": "and?"},
                    clients=clients(fake), clock=clock)
    except S.LessonError as busy:  # LS2: another process's step holds the lesson lock
        print(json.dumps(busy.code))
        raise SystemExit(0)

    def grader_down(*args, **kwargs):
        raise RuntimeError("the grader is unavailable")

    CK.grade_answer = grader_down
    try:
        S.take_turn(load_vault(Path(root)), repository, lesson_id=lesson_id, action="answer_check",
                    payload={"answer": "det(A - tI) = 0", "thinking": "the characteristic polynomial", "tap": 4},
                    clients=clients(fake), clock=clock)
    except S.LessonError as failed:
        assert failed.code == "grading_unavailable", failed.code
    print(json.dumps(True))
elif job["op"] == "close":
    from tests.teacher_fakes import TeacherFake, clients

    try:
        view = S.take_turn(vault, repository, lesson_id=lesson_id, action="close", payload={},
                           clients=clients(TeacherFake([])), clock=clock)
    except S.LessonError as busy:  # LS2: another process's step holds the lesson lock
        print(json.dumps(busy.code))
        raise SystemExit(0)
    print(json.dumps(view["closed"]))
"""


def _child_args(op: str, lesson: Any, at: str, **extra: Any) -> tuple[list[str], dict[str, str]]:
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join([str(REPO), str(REPO / "src"), environment.get("PYTHONPATH", "")])
    job = {"op": op, "root": str(lesson.paths.root), "db": str(lesson.repository.sqlite_path),
           "lesson_id": lesson.lesson_id, "at": at, **extra}
    return [sys.executable, "-c", _CHILD, json.dumps(job)], environment


def _in_another_process(op: str, lesson: Any, at: str) -> Any:
    """``op`` run by a second process on the same vault (its own connections, its own commit)."""

    args, environment = _child_args(op, lesson, at)
    done = subprocess.run(args, capture_output=True, text=True, env=environment, cwd=str(REPO), timeout=120)
    assert done.returncode == 0, done.stderr[-4000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


class _WhileTheTeacherWrites(TeacherFake):
    """The teacher's next turn, after ``meanwhile`` ran (another process commits while the recap is written)."""

    def __init__(self, turns: list[Any], meanwhile: Any) -> None:
        super().__init__(turns)
        self.meanwhile = meanwhile
        self.failure: BaseException | None = None

    def complete(self, request: Any) -> Any:
        if request.purpose == "teacher_turn" and self.meanwhile is not None:
            meanwhile, self.meanwhile = self.meanwhile, None
            try:
                meanwhile()
            except BaseException as exc:  # kept for the test: the lesson would read it as the teacher's outage
                self.failure = exc
                raise
        return super().complete(request)


def _stop_while(lesson: Any, meanwhile: Any) -> dict[str, Any]:
    fake = _WhileTheTeacherWrites([close_turn()], meanwhile)
    lesson.view = S.take_turn(lesson.vault(), lesson.repository, lesson_id=lesson.lesson_id, action="stop",
                              payload={}, clients=clients(fake), clock=lesson.clock())
    if fake.failure is not None:
        raise fake.failure
    return lesson.view


def test_ls1_3_a_partial_receipt_committed_during_the_recap_is_not_committed_again(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    at = lesson.clock().now().isoformat()
    written: list[Any] = []
    view = _stop_while(lesson, lambda: written.append(_in_another_process("partial", lesson, at)))
    assert written == [True] and view["closed"]
    assert [[node["id"] for node in p["receipt"]["nodes"]] for p in partials(lesson)] == [["n1"]]
    retention = [key for key, _item in commitments(lesson) if ":retention:" in key]
    assert retention == [f"lesson:{lesson.lesson_id}:retention:n1"], "the close committed n1's check a second time"
    # The final receipt re-lists the partial receipt's check as its own, marked with that receipt.
    receipt = lesson.rows("SELECT receipt_json FROM lesson_receipts WHERE lesson_id = ?", (lesson.lesson_id,))
    entries = [e for e in json.loads(receipt[0][0])["delayed_checks"] if e.get("purpose") == "retention"]
    assert len(entries) == 1 and entries[0].get(store.FROM_PARTIAL)


def test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once(tmp_path):
    """Since LS2 the worker's report waits for the lesson lock (§7.5): authored while the recap is written, it commits
    nothing until the close ends, then finds its probe retired by the close and writes nothing (no item served, ever)."""

    import time

    from learnloop.teacher import probes as PR

    lesson = _Lesson(tmp_path, [probe_turn])
    at = lesson.clock().now().isoformat()
    marker = tmp_path / "authored"
    args, environment = _child_args("ready", lesson, at, marker=str(marker))
    children: list[Any] = []

    def meanwhile() -> None:
        children.append(subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                         env=environment, cwd=str(REPO)))
        deadline = time.monotonic() + 120
        while not marker.exists():
            assert time.monotonic() < deadline and children[0].poll() is None, "the worker never authored"
            time.sleep(0.05)

    view = _stop_while(lesson, meanwhile)
    out, err = children[0].communicate(timeout=120)
    assert children[0].returncode == 0, err[-4000:]
    assert json.loads(out.strip().splitlines()[-1]) is True and view["closed"]
    with lesson.repository.connection() as connection:
        turns = store.turns(connection, lesson.lesson_id)
    (probe,) = PR.probes(turns)
    assert probe.status == "retired"
    assert [t["action"] for t in turns].count(PR.READY) == 0
    assert [t["action"] for t in turns].count(PR.RETIRED) == 1


def test_ls1_3_a_close_by_another_process_during_the_recap_is_not_closed_twice(tmp_path, monkeypatch):
    """Since LS2 the other process's Close is a step: it waits the admission bound for the lesson lock the recap holds,
    then is refused (``lesson_busy``) with nothing written. One close, one receipt, n1's check committed once."""

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    at = lesson.clock().now().isoformat()
    closed: list[Any] = []
    view = _stop_while(lesson, lambda: closed.append(_in_another_process("close", lesson, at)))
    assert closed == ["lesson_busy"] and view["closed"]
    assert lesson.rows("SELECT COUNT(*) FROM lesson_receipts WHERE lesson_id = ?", (lesson.lesson_id,)) == [(1,)]
    with lesson.repository.connection() as connection:
        actions = [t["action"] for t in store.turns(connection, lesson.lesson_id)]
    assert actions.count("close") == 1
    retention = [key for key, _item in commitments(lesson) if ":retention:" in key]
    assert retention == [f"lesson:{lesson.lesson_id}:retention:n1"]


def test_ls1_3_an_answer_saved_by_another_process_during_the_recap_is_kept_unassessed(tmp_path):
    """Before LS2 another process could pose a check and save its answer while the recap was written (the close then
    kept it unassessed, read inside its transaction). Since LS2 that process's turn is refused (``lesson_busy``) before
    it writes anything, so the close has nothing of it to keep: no check, no answer, one close, one receipt."""

    lesson = _Lesson(tmp_path, [{"message": "Shall we start?"}])
    at = lesson.clock().now().isoformat()
    saved: list[Any] = []
    view = _stop_while(lesson, lambda: saved.append(_in_another_process("check_saved", lesson, at)))
    assert saved == ["lesson_busy"] and view["closed"]
    with lesson.repository.connection() as connection:
        turns = store.turns(connection, lesson.lesson_id)
    actions = [t["action"] for t in turns]
    assert "pose_check" not in actions and "check_answer" not in actions and "learner_reply" not in actions
    assert actions.count("close") == 1
    assert lesson.rows("SELECT COUNT(*) FROM lesson_receipts WHERE lesson_id = ?", (lesson.lesson_id,)) == [(1,)]
    assert lesson.rows("SELECT COUNT(*) FROM model_work_checkpoints WHERE purpose = ?", (S.SUBMISSION_PURPOSE,)) == [
        (0,)]


# -- LS1-4: the usage append never replaces the teacher's failure ------------------------------------------------------


def test_ls1_4_a_busy_usage_append_raises_the_teachers_failure(tmp_path, monkeypatch):
    def down(_context):
        raise RuntimeError("the teacher is unavailable")

    lesson = _Lesson(tmp_path, [{"message": "Here we go."}])
    real = store.append_turn

    def busy(connection, **kwargs):
        if kwargs.get("action") == "usage":
            raise sqlite3.OperationalError("database is locked")
        return real(connection, **kwargs)

    monkeypatch.setattr(store, "append_turn", busy)
    # A blank turn (a paid call, counted), then the correction fails: the action fails with the teacher's error.
    with pytest.raises(S.LessonError) as failed:
        lesson.act("reply", {"text": "Go on."}, turns=[{"message": ""}, down])
    assert failed.value.code in ("teacher_unavailable", "plan_unavailable")
    assert "usage" in " ".join(getattr(failed.value, "__notes__", [])), "the cleanup failure is chained, not lost"
