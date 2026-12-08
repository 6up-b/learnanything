"""Lesson steps in the background, LS2 (spec_lesson_steps_background_v1 §7, §13.4): ownership, the lesson lock.

* LS2-1 (subprocess): two sidecars resuming one pending turn send one request, write one turn and one reservation;
  the second either waits for the first and finds nothing pending, or is refused (``lesson_busy``) with nothing written.
* LS2-2 (subprocess): SIGKILL of the holder frees the lock at once (a real kill, never a context drop).
* LS2-3 (subprocess): a view while another process holds the lock writes nothing (the read-only view, which says a step
  runs and where; ``working`` on the lesson lists), and the next holder writes the owed result (a quick question's
  first serve) once.
* LS2-4 (subprocess): a probe generated while a step runs commits its item, ``probe_ready`` and the job's terminal state
  after the step, once; and (default) ``probe_ready`` and the terminal state commit in one transaction.
* LS2-5: the acquire refuses inside a transaction, the vault mutation lock or the completion lock, and again on a thread
  that holds it without its token.
* LS2-6 (simulated): without ``fcntl`` the background capability is off and the lock is in-process only.
* LS2-7: an unopenable lock file refuses lesson writers and shared holders (the probe worker); views are read-only.

The census (LS2-8, static) is in ``tests/test_lesson_steps_ls2_census.py``. Fakes only; no model call, no network.
"""

from __future__ import annotations

import os
import signal
import threading
import time
from types import SimpleNamespace

import pytest

from learnloop.db.stores import lessons as store
from learnloop.teacher import probes as PR
from learnloop.teacher import service as S
from learnloop.teacher import step_lock as SL
from learnloop.vault.loader import load_vault
from tests.lesson_steps_ls2_helpers import child_result, dump, rows, start_child, wait_for_file
from tests.teacher_fakes import TeacherFake, build_teacher_vault, clients, plan_turn
from tests.teacher_te1_review_fixes_helpers import MeteredTeacher
from tests.teacher_te2_probes_helpers import _Lesson, probe_turn
from tests.ux_phase1_support import set_config


def _actions(repository, lesson_id):
    with repository.connection() as connection:
        return [turn["action"] for turn in store.turns(connection, lesson_id)]


# -- LS2-1: two sidecars, one pending turn ------------------------------------------------------------------------


def _pending_lesson(tmp_path):
    """A metered lesson whose reply was recorded and whose teacher call failed: one step waits for the teacher."""

    paths, repository = build_teacher_vault(tmp_path / "vault")
    set_config(paths.root, {("teacher", "metered_price_per_million"): 1.0, ("teacher", "max_lesson_cost_usd"): 5.0})

    def down(_context):
        raise RuntimeError("the teacher is unavailable")

    teacher = MeteredTeacher([plan_turn, down])
    lesson_id = S.open_lesson(load_vault(paths.root), repository, entry="learning_object",
                              learning_object_ids=["lo_eigen"], clients=clients(teacher))["lesson_id"]
    with pytest.raises(S.LessonError):
        S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="reply",
                    payload={"text": "Go on."}, clients=clients(teacher))
    assert S.awaiting_teacher(S.load_state(repository, lesson_id))
    return paths, repository, lesson_id


@pytest.mark.slow
@pytest.mark.parametrize("second", ["waits", "refused"])
def test_ls2_1_two_sidecars_resuming_one_pending_turn_send_one_request(tmp_path, second):
    paths, repository, lesson_id = _pending_lesson(tmp_path)
    accepted_before = rows(repository, "SELECT COUNT(*) FROM lesson_turns WHERE lesson_id = ? AND action = 'teacher_turn'"
                                       " AND validation = 'ok'", (lesson_id,))[0][0]
    reserved_before = _actions(repository, lesson_id).count("spend_reserved")
    log, release = tmp_path / "requests.log", tmp_path / "release"
    job = {"root": str(paths.root), "db": str(repository.sqlite_path), "lesson_id": lesson_id, "log": str(log),
           "release": str(release)}
    first = start_child("resume", name="A", marker=str(tmp_path / "A"), **job)
    wait_for_file(tmp_path / "A", first)
    other = start_child("resume", name="B", marker=str(tmp_path / "B"), **job)
    if second == "waits":
        # B is admitted only once A's step ends (within the admission wait): it then reads the lesson under the lock.
        time.sleep(0.5)
        release.touch()
        assert child_result(first) == {"awaiting": False}
        assert child_result(other) == {"awaiting": False}
    else:
        # A keeps the lock past B's admission wait: B is refused, nothing written; then A finishes.
        assert child_result(other) == {"code": "lesson_busy"}
        release.touch()
        assert child_result(first) == {"awaiting": False}
    assert log.read_text(encoding="utf-8").splitlines() == ["A"], "the pending turn was requested twice"
    accepted = rows(repository, "SELECT COUNT(*) FROM lesson_turns WHERE lesson_id = ? AND action = 'teacher_turn'"
                                " AND validation = 'ok'", (lesson_id,))[0][0]
    assert accepted == accepted_before + 1
    assert _actions(repository, lesson_id).count("spend_reserved") == reserved_before + 1
    assert not S.awaiting_teacher(S.load_state(repository, lesson_id))


# -- LS2-2: a killed holder frees the lock at once ----------------------------------------------------------------


def test_ls2_2_sigkill_of_the_holder_frees_the_lock_at_once(tmp_path):
    paths, repository = build_teacher_vault(tmp_path / "vault")
    marker = tmp_path / "held"
    holder = start_child("hold", db=str(repository.sqlite_path), marker=str(marker), lesson_id="les_held")
    try:
        wait_for_file(marker, holder)
        seen = SL.running_step(repository.sqlite_path)
        assert seen is not None and seen.pid == holder.pid and seen.lesson_id == "les_held" and seen.mode == SL.EXCLUSIVE
        with pytest.raises(SL.LessonBusy):
            SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind="test")
        os.kill(holder.pid, signal.SIGKILL)
        holder.wait(timeout=30)
    finally:
        if holder.poll() is None:
            holder.kill()
        holder.communicate()  # reaps it and closes its pipes
    assert holder.returncode == -signal.SIGKILL
    # At once: one non-blocking attempt, no wait, no timer.
    token = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test", lesson_id="les_next")
    try:
        assert SL.running_step(repository.sqlite_path) is not None  # this process's own step now
    finally:
        token.release()
    assert SL.running_step(repository.sqlite_path) is None


# -- LS2-3: a view while another process holds the lock -----------------------------------------------------------


def _ready_probe_lesson(tmp_path):
    lesson = _Lesson(tmp_path, [probe_turn])
    lesson.generate()
    with lesson.repository.connection() as connection:
        (probe,) = PR.probes(store.turns(connection, lesson.lesson_id))
    assert probe.status == "ready"
    return lesson


def test_ls2_3_a_view_while_another_process_holds_the_lock_writes_nothing_and_the_next_holder_writes_once(tmp_path):
    from learnloop_sidecar.handlers import lesson as H
    from tests.teacher_te1_successor_helpers import _Ctx

    lesson = _ready_probe_lesson(tmp_path)
    marker, release = tmp_path / "held", tmp_path / "release"
    holder = start_child("hold", db=str(lesson.repository.sqlite_path), marker=str(marker), release=str(release),
                         lesson_id=lesson.lesson_id)
    try:
        wait_for_file(marker, holder)
        before = dump(lesson.repository)
        shown = S.view_lesson(lesson.vault(), lesson.repository, lesson.lesson_id, clock=lesson.clock())
        assert dump(lesson.repository) == before, "the read-only view wrote"
        assert shown["step"] == {"running": True, "lesson_id": lesson.lesson_id, "kind": "lesson.turn"}
        assert shown["probe"]["status"] == "waiting" and shown["probe"]["label"] == PR.WAITING_FOR_STEP
        assert "question" not in shown["probe"]
        # Today's line and the lessons place say which lesson the teacher is writing in (nothing written either).
        assert [entry["working"] for entry in S.open_lessons(lesson.vault(), lesson.repository)] == [True]
        listed = H.lesson_list(_Ctx(lesson.paths, lesson.repository), H.LessonListInput())["lessons"]
        assert [entry["working"] for entry in listed] == [True]
        assert dump(lesson.repository) == before
    finally:
        release.touch()
        child_result(holder)
    assert [entry["working"] for entry in S.open_lessons(lesson.vault(), lesson.repository)] == [False]
    # The next holder (this view, the lock free) writes the owed first serve, once.
    shown = lesson.look()
    assert shown["step"]["running"] is False
    assert shown["probe"]["status"] == "open" and shown["probe"]["question"]
    lesson.look()
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.SERVED) == 1


# -- LS2-4: the probe worker as a waiting shared holder -----------------------------------------------------------


class _WhileTheTeacherWrites(TeacherFake):
    def __init__(self, turns, meanwhile):
        super().__init__(turns)
        self.meanwhile = meanwhile

    def complete(self, request):
        if request.purpose == "teacher_turn" and self.meanwhile is not None:
            meanwhile, self.meanwhile = self.meanwhile, None
            meanwhile()
        return super().complete(request)


def _probe_jobs(repository):
    return rows(repository, "SELECT state FROM followup_generation_jobs WHERE kind = 'lesson'")


@pytest.mark.slow
def test_ls2_4_a_probe_generated_while_a_step_runs_commits_after_the_step_once(tmp_path):
    lesson = _Lesson(tmp_path, [probe_turn])
    assert _probe_jobs(lesson.repository) == [("queued",)]
    items_before = len(lesson.vault().practice_items)
    marker = tmp_path / "authored"
    children = []
    during: dict[str, object] = {}

    def meanwhile():
        children.append(start_child("worker", root=str(lesson.paths.root), db=str(lesson.repository.sqlite_path),
                                    marker=str(marker), at=lesson.clock().now().isoformat()))
        wait_for_file(marker, children[0])
        time.sleep(1.0)  # the worker is past its generation, waiting for the lesson lock
        during["ready"] = _actions(lesson.repository, lesson.lesson_id).count(PR.READY)
        during["jobs"] = _probe_jobs(lesson.repository)
        during["items"] = len(lesson.vault().practice_items)
        during["alive"] = children[0].poll() is None

    fake = _WhileTheTeacherWrites([{"message": "Take your time with the question."}], meanwhile)
    S.take_turn(lesson.vault(), lesson.repository, lesson_id=lesson.lesson_id, action="reply",
                payload={"text": "ok"}, clients=clients(fake), clock=lesson.clock())
    assert during == {"ready": 0, "jobs": [("leased",)], "items": items_before, "alive": True}, during
    assert child_result(children[0]) == "done"
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.READY) == 1
    assert _probe_jobs(lesson.repository) == [("done",)]
    with lesson.repository.connection() as connection:
        (probe,) = PR.probes(store.turns(connection, lesson.lesson_id))
    assert probe.status == "ready" and probe.item_id
    assert len(lesson.vault().practice_items) == items_before + 1
    assert lesson.generate() == []  # nothing left to run: once


def test_ls2_4_probe_ready_and_the_jobs_terminal_state_commit_in_one_transaction(tmp_path, monkeypatch):
    from learnloop.db.stores import followup_serve as jobs_store

    lesson = _Lesson(tmp_path, [probe_turn])
    real = jobs_store.finish_generation_job

    def broken(connection, job, *, state, **kwargs):
        if state == "done":
            raise RuntimeError("the terminal write failed")
        return real(connection, job, state=state, **kwargs)

    monkeypatch.setattr(jobs_store, "finish_generation_job", broken)
    lesson.generate()
    # The failure rolled back probe_ready with it: no READY without a terminal job, nothing served.
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.READY) == 0
    assert _probe_jobs(lesson.repository) != [("done",)]


# -- LS2-5: the order -----------------------------------------------------------------------------------------------


def test_ls2_5_the_acquire_refuses_inside_a_transaction_the_vault_lock_or_the_completion_lock(tmp_path):
    from learnloop.attempts.completion_lock import attempt_completion_lock
    from learnloop.vault_lock import vault_mutation_lock

    paths, repository = build_teacher_vault(tmp_path / "vault")
    with repository.atomic():
        with pytest.raises(SL.LockOrderViolation):
            SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test")
    with repository.pinned():
        repository.connection().execute("BEGIN IMMEDIATE")
        with pytest.raises(SL.LockOrderViolation):
            SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind="test")
        repository.connection().rollback()
    with vault_mutation_lock(paths.root, purpose="test"):
        with pytest.raises(SL.LockOrderViolation):
            SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test")
    with attempt_completion_lock(repository.sqlite_path):
        with pytest.raises(SL.LockOrderViolation):
            SL.acquire(repository, mode=SL.SHARED, wait_s=None, kind="test")
    # The right order passes: the lesson lock first, then the completion lock, the vault lock and a transaction.
    with SL.hold(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test") as token:
        with attempt_completion_lock(repository.sqlite_path), vault_mutation_lock(paths.root, purpose="test"):
            with repository.atomic():
                pass
        # Again on this thread: the token is re-entry; without it the acquire refuses instead of waiting on itself.
        assert SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind="test", token=token) is token
        with pytest.raises(SL.LockOrderViolation):
            SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind="test")
    with SL.hold(repository, mode=SL.SHARED, wait_s=0, kind="test") as shared:
        with pytest.raises(SL.LockOrderViolation):  # a shared token never stands for an exclusive step
            SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test", token=shared)


def test_ls2_5_a_lesson_step_inside_a_transaction_is_refused_before_it_writes(tmp_path):
    lesson = _Lesson(tmp_path, [{"message": "Shall we start?"}])
    before = dump(lesson.repository)
    with lesson.repository.atomic():
        with pytest.raises(SL.LockOrderViolation):
            lesson.act("reply", {"text": "go"})
    assert dump(lesson.repository) == before


# -- LS2-6: without fcntl -------------------------------------------------------------------------------------------


def test_ls2_6_without_fcntl_background_is_off_and_the_lock_is_in_process_only(tmp_path, monkeypatch):
    monkeypatch.setattr(SL, "fcntl", None)
    assert SL.background_capable() is False
    paths, repository = build_teacher_vault(tmp_path / "vault")
    token = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.turn", lesson_id="les_mem")
    refused: list[BaseException] = []

    def other_thread():
        try:
            SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind="test")
        except BaseException as exc:  # noqa: BLE001 - the test reads it
            refused.append(exc)

    worker = threading.Thread(target=other_thread)
    worker.start()
    worker.join(10)
    assert refused and isinstance(refused[0], SL.LessonBusy)
    assert SL.running_step(repository.sqlite_path).lesson_id == "les_mem"
    assert not SL.lock_path(repository.sqlite_path).exists()  # nothing on disk: no cross-process claim is made
    token.release()
    assert SL.running_step(repository.sqlite_path) is None
    # Lessons still run there (synchronously, in-process exclusion only).
    lesson = _Lesson(tmp_path / "l", [{"message": "Shall we start?"}])
    assert lesson.act("reply", {"text": "go"}, turns=[{"message": "Good."}])["step"]["running"] is False


# -- LS2-7: an unopenable lock file ---------------------------------------------------------------------------------


def test_ls2_7_an_unopenable_lock_file_refuses_writers_and_held_requests(tmp_path):
    lesson = _Lesson(tmp_path, [probe_turn])
    assert _probe_jobs(lesson.repository) == [("queued",)]
    lock = SL.lock_path(lesson.repository.sqlite_path)
    lock.unlink(missing_ok=True)
    lock.mkdir()  # cannot be opened as a file
    before = dump(lesson.repository)
    for action, payload in (("reply", {"text": "go"}), ("close", {})):
        with pytest.raises(S.LessonError) as refused:
            lesson.act(action, payload)
        assert refused.value.code == "lessons_unavailable" and str(refused.value) == SL.UNAVAILABLE_MESSAGE
    with pytest.raises(S.LessonError) as refused:
        S.open_lesson(lesson.vault(), lesson.repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                      clients=clients(TeacherFake([plan_turn])))
    assert refused.value.code == "lessons_unavailable"
    shown = S.view_lesson(lesson.vault(), lesson.repository, lesson.lesson_id)
    assert shown["step"].get("unavailable") is True
    assert dump(lesson.repository) == before
    with pytest.raises(SL.StepLockUnavailable):
        SL.acquire(lesson.repository, mode=SL.SHARED, wait_s=None, kind="test")
    # The probe worker (a shared holder) writes nothing into the lesson; its job ends failed, not retried for ever.
    outcomes = lesson.generate()
    assert [(outcome.state, outcome.error) for outcome in outcomes] == [("failed", "lesson_lock_unavailable")]
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.READY) == 0
    assert _probe_jobs(lesson.repository) == [("failed",)]
    assert S.working_lesson(lesson.repository) is None


def test_ls2_3_a_read_only_view_never_verifies_an_old_sketch_again_and_the_next_holder_does_once(tmp_path):
    """Review fix 3: a lesson figure made under an older sketch engine is verified again before it is shown, and that
    verdict is a ledger write. The read-only view withholds the figure for now (never its stale check lines) and writes
    nothing; the next view holding the lock verifies it, records the verdict once, and shows it."""

    from learnloop.figures import view as FV
    from tests.figure_fixtures import AuthorFake
    from tests import sketch_fixtures as F
    from tests.reader_rw5d_p4b_teacher_visuals_helpers import _open, visual_turn

    paths, repository, _fake, _author, view, _build = _open(
        tmp_path, [lambda context: visual_turn(context, prediction=False)],
        author=AuthorFake([("sketch", F.walk(), "the grammar has no random process with state")]))
    (figure,) = [entry for entry in view["feed"] if entry["kind"] == "figure"]
    assert figure["status"] == "shown" and figure["figure"]["tier"] == "sketch"
    figure_id = figure["figure"]["figure_id"]
    with repository.connection() as connection:
        connection.execute("UPDATE interactive_figures SET engine_sha256 = 'an-older-engine' WHERE id = ?", (figure_id,))
        connection.commit()
    FV._RECHECKED.clear()
    verdicts = "SELECT COUNT(*) FROM judgment_ledger WHERE task = 'figure_verified' AND left_id = ?"
    before_verdicts = rows(repository, verdicts, (figure_id,))[0][0]
    marker, release = tmp_path / "held", tmp_path / "release"
    holder = start_child("hold", db=str(repository.sqlite_path), marker=str(marker), release=str(release),
                         lesson_id="les_other")
    try:
        wait_for_file(marker, holder)
        before = dump(repository)
        shown = S.view_lesson(load_vault(paths.root), repository, view["lesson_id"])
        assert dump(repository) == before, "the read-only view wrote (the sketch's verification)"
        (held_figure,) = [entry for entry in shown["feed"] if entry["kind"] == "figure"]
        assert held_figure["figure"] is None  # withheld for now, never its stale check lines
    finally:
        release.touch()
        child_result(holder)
    shown = S.view_lesson(load_vault(paths.root), repository, view["lesson_id"])
    (figure,) = [entry for entry in shown["feed"] if entry["kind"] == "figure"]
    assert figure["status"] == "shown" and figure["figure"] is not None
    S.view_lesson(load_vault(paths.root), repository, view["lesson_id"])
    assert rows(repository, verdicts, (figure_id,))[0][0] == before_verdicts + 1


def test_ls2_7_a_probe_stranded_while_the_lock_was_unavailable_is_refused_once_the_lock_is_back(tmp_path):
    """Review fix 4: the probe's job ended failed with the lock unavailable, so the probe stayed preparing. Once the lock
    file can be opened again, the next writing view records its refusal; nothing is generated again."""

    lesson = _Lesson(tmp_path, [probe_turn])
    lock = SL.lock_path(lesson.repository.sqlite_path)
    lock.unlink(missing_ok=True)
    lock.mkdir()
    assert [(o.state, o.error) for o in lesson.generate()] == [("failed", "lesson_lock_unavailable")]
    calls = lesson.author.calls
    lock.rmdir()  # the lock file can be opened again
    shown = lesson.look()
    with lesson.repository.connection() as connection:
        (probe,) = PR.probes(store.turns(connection, lesson.lesson_id))
    assert probe.status == "refused"
    assert shown["probe"] is None
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.REFUSED) == 1
    lesson.look()
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.REFUSED) == 1
    assert lesson.generate() == [] and lesson.author.calls == calls
    assert _probe_jobs(lesson.repository) == [("failed",)]


def test_ls2_5_a_stop_while_the_final_refusal_waits_for_the_lock_ends_the_wait_and_writes_nothing(tmp_path):
    """Review fix 5: a lesson probe on its last attempt fails while another process holds the lesson lock; its refusal
    waits for the lock. Stopping the worker ends that wait (the job stays leased, nothing is written into the lesson)."""

    from learnloop.followup_run.jobs import MAX_GENERATION_ATTEMPTS, process_next_job

    lesson = _Lesson(tmp_path, [probe_turn])
    with lesson.repository.connection() as connection:  # the last attempt: this lease uses it up
        connection.execute("UPDATE followup_generation_jobs SET attempt_count = ? WHERE kind = 'lesson'",
                           (MAX_GENERATION_ATTEMPTS - 1,))
        connection.commit()
    lesson.author.error = RuntimeError("the author failed")
    marker, release = tmp_path / "held", tmp_path / "release"
    holder = start_child("hold", db=str(lesson.repository.sqlite_path), marker=str(marker), release=str(release),
                         lesson_id="les_other")
    stop = threading.Event()
    outcomes: list = []
    try:
        wait_for_file(marker, holder)
        worker = threading.Thread(target=lambda: outcomes.append(process_next_job(
            lesson.vault(), lesson.repository, owner="test", clients=SimpleNamespace(author=lesson.author),
            cancelled=stop.is_set, clock=lesson.clock())))
        worker.start()
        deadline = time.monotonic() + 30
        while lesson.author.calls == 0 and time.monotonic() < deadline:
            time.sleep(0.02)
        time.sleep(0.3)  # the refusal is waiting for the lock now
        assert worker.is_alive()
        stop.set()
        worker.join(10)
        assert not worker.is_alive(), "the final refusal kept waiting after the worker was stopped"
    finally:
        release.touch()
        child_result(holder)
    assert outcomes and outcomes[0].state == "interrupted"
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.REFUSED) == 0
    assert _probe_jobs(lesson.repository) == [("leased",)]


def test_ls2_5_a_stop_is_honoured_before_any_attempt_even_with_the_lock_free(tmp_path):
    _paths, repository = build_teacher_vault(tmp_path / "vault")
    with pytest.raises(SL.StepWaitCancelled):
        SL.acquire(repository, mode=SL.SHARED, wait_s=None, kind="test", cancelled=lambda: True)
    assert SL.running_step(repository.sqlite_path) is None
    SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test").release()  # nothing was left held


def test_ls2_5_a_token_handed_to_another_thread_and_released_there_frees_the_acquiring_thread(tmp_path):
    """Review fix 6: the admitting request acquires, hands the token to its work on another thread, and that thread
    releases it. The acquiring thread is then free to acquire again, and the lock is free for everyone."""

    _paths, repository = build_teacher_vault(tmp_path / "vault")
    token = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.step", lesson_id="les1")
    assert SL.held_here(repository.sqlite_path)
    seen_there: list[bool] = []

    def work() -> None:
        seen_there.append(SL.held_here(repository.sqlite_path))  # the work's thread did not acquire it
        token.release()

    worker = threading.Thread(target=work)
    worker.start()
    worker.join(10)
    assert seen_there == [False] and not token.held
    assert not SL.held_here(repository.sqlite_path)
    assert SL.running_step(repository.sqlite_path) is None
    again = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.turn")
    again.release()


def test_ls2_5_a_forked_child_releasing_a_token_leaves_the_parents_lock_held(tmp_path):
    """Review limit (fork): no fork caller exists, but a child that releases an inherited token only drops it."""

    _paths, repository = build_teacher_vault(tmp_path / "vault")
    token = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.turn", lesson_id="les1")
    try:
        pid = os.fork()
        if pid == 0:  # the child: release, then exit without running any test machinery
            token.release()
            os._exit(0)
        os.waitpid(pid, 0)
        assert token.held
        # Still held: another open of the lock file is refused, and the words still name the parent's step.
        with pytest.raises(SL.LessonBusy):
            _separate_open_refused(repository)
        assert SL.running_step(repository.sqlite_path).lesson_id == "les1"
    finally:
        token.release()


def _separate_open_refused(repository) -> None:
    """Try the lock from another thread (a separate open): raises LessonBusy when it is held."""

    caught: list[BaseException] = []

    def other() -> None:
        try:
            SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind="test").release()
        except BaseException as exc:  # noqa: BLE001 - re-raised on the test's thread
            caught.append(exc)

    thread = threading.Thread(target=other)
    thread.start()
    thread.join(10)
    if caught:
        raise caught[0]


def test_ls2_4_a_report_whose_lease_was_taken_over_publishes_once_and_the_job_still_ends(tmp_path):
    """Review: a worker whose lease expired and was taken over (the epoch moved) still writes its probe_ready under the
    lock; its terminal write matches no row (``finish_generation_job`` is fenced on the epoch) and is ignored. The new
    lease then finds the probe ready, generates nothing and ends the job: one question, one item, the job done."""

    lesson = _Lesson(tmp_path, [probe_turn])
    author = lesson.author
    real = author.run_followup_probe_authoring

    def taken_over(context):
        authored = real(context)
        with lesson.repository.connection() as connection:  # another worker leased it meanwhile
            connection.execute("UPDATE followup_generation_jobs SET lease_epoch = lease_epoch + 1 WHERE kind = 'lesson'")
            connection.commit()
        return authored

    author.run_followup_probe_authoring = taken_over
    items_before = len(lesson.vault().practice_items)
    lesson.generate()
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.READY) == 1
    assert _probe_jobs(lesson.repository) == [("leased",)]  # the old lease's terminal write matched nothing
    with lesson.repository.connection() as connection:  # the new lease expires too: the job is leased again
        connection.execute("UPDATE followup_generation_jobs SET lease_expires_at = '2000-01-01T00:00:00Z'")
        connection.commit()
    lesson.generate()
    assert _actions(lesson.repository, lesson.lesson_id).count(PR.READY) == 1
    assert _probe_jobs(lesson.repository) == [("done",)]
    assert author.calls == 1 and len(lesson.vault().practice_items) == items_before + 1
