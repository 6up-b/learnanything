"""One worker per lesson, and the learner's words first.

A lesson has at most one model-capable execution at a time (``learnloop.teacher.worker``): an opening reserves its lesson
id on the request, before its lesson is written, so a Continue or a resume while its first call runs is refused
(``lesson_busy``) and a view only reads (``working``, nothing written). An accepted turn's effect is rechecked inside
the transaction that writes it, so a stale execution never records it twice. The learner's input is kept on the request
before any recovery or model call (``keptInput``), journaled once, and shown again on return; a different answer to a
check is kept beside the earlier one until the check is graded. A cancelled opening names its lesson from the start,
and a failed route's fallback offer reaches the lesson's polls through the real response wrapper. Real threads; every
model is a fake; no network."""

from __future__ import annotations

import json
import threading
from typing import Any

import pytest

from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from learnloop_sidecar import polled_jobs as PJ
from learnloop_sidecar.errors import SidecarError
from tests.lesson_step_helpers import WAIT, call, opened, teacher_calls, wait_step, world  # noqa: F401
from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, clients, plan_turn


def _count(repository, sql: str, *args: Any) -> int:
    with repository.connection() as connection:
        return int(connection.execute(sql, args).fetchone()[0])


def _rows(repository) -> dict[str, int]:
    """Every table's row count: what a write would change."""

    with repository.connection() as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").fetchall()]
        return {name: int(connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]) for name in names}


def _teacher_turns(repository, lesson_id: str) -> int:
    return _count(repository, "SELECT COUNT(*) FROM lesson_turns WHERE lesson_id = ? AND action = 'teacher_turn'", lesson_id)


# -- one worker ------------------------------------------------------------------------------------------------------


def test_open_leave_and_continue_during_the_first_call_is_one_paid_call_and_one_teacher_turn(world):
    world.fake.hold = True
    started = call(world.ctx, "lesson.step", {"requestId": "o1", "action": "open", "entry": "learning_object",
                                              "learningObjectIds": ["lo_eigen"]})
    # The lesson is named at once: the id its opening reserved before writing it.
    lesson_id = started["lessonId"]
    assert lesson_id and lesson_id.startswith("les_")
    assert world.fake.entered.wait(WAIT)
    # The learner leaves, then Continue from the Lessons place: the view only reads, the resume is refused.
    before = _rows(world.repository)
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert view["working"] is True and _rows(world.repository) == before
    with pytest.raises(SidecarError) as busy:
        call(world.ctx, "lesson.step", {"requestId": "c1", "action": "resume", "lessonId": lesson_id})
    assert busy.value.code == "lesson_busy" and busy.value.retryable
    with pytest.raises(SidecarError) as busy_turn:
        call(world.ctx, "lesson.turn", {"action": "resume", "lessonId": lesson_id})
    assert busy_turn.value.code == "lesson_busy"
    world.fake.release.set()
    final = wait_step(world, "o1")
    assert final["status"] == "done" and final["lessonId"] == lesson_id
    assert teacher_calls(world.fake) == 1 and _teacher_turns(world.repository, lesson_id) == 1
    # Free again once the opening ended.
    assert call(world.ctx, "lesson.view", {"lessonId": lesson_id})["working"] is False


def test_a_view_while_a_turn_runs_writes_nothing_and_its_plan_is_applied_once(world):
    """The turn shows a visual and updates the plan; while the worker waits on the visual's figure, a view must not
    apply the pending plan update (the worker would then apply it again from its own state)."""

    from tests.figure_fixtures import AuthorFake
    from tests.reader_rw5d_p4b_teacher_visuals_helpers import GOAL, _aliases, _spec

    def visual_and_plan(context):
        return {**plan_turn(context), "message": "Here is a picture, and the map.",
                "visual": {"goal": GOAL, "anchors": _aliases(context)[:1], "planned_node": None}}

    entered, release = threading.Event(), threading.Event()

    class HeldAuthor(AuthorFake):
        """The figure's author, held inside its request until released (the worker waits on the visual)."""

        def complete(self, request):
            entered.set()
            assert release.wait(WAIT), "the held figure was never released"
            return super().complete(request)

    world.ctx.figure_author_client = HeldAuthor([_spec()])
    world.fake.turns = [{"message": "What do you know already?", "requests": []}, visual_and_plan]
    lesson_id = opened(world)
    plans = _count(world.repository, "SELECT COUNT(*) FROM lesson_plans WHERE lesson_id = ?", lesson_id)
    call(world.ctx, "lesson.step", {"requestId": "v1", "action": "reply", "lessonId": lesson_id, "text": "a little"})
    try:
        assert entered.wait(WAIT)
        before = _rows(world.repository)
        view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
        assert _rows(world.repository) == before, "a view during a running turn wrote something"
        assert view.get("working") is True
    finally:
        release.set()
    assert wait_step(world, "v1")["status"] == "done"
    assert _count(world.repository, "SELECT COUNT(*) FROM lesson_plans WHERE lesson_id = ?", lesson_id) == plans + 1
    assert _count(world.repository, "SELECT COUNT(*) FROM lesson_turns WHERE lesson_id = ? AND action = 'write_plan'",
                  lesson_id) == 1


def _interrupted_plan(tmp_path, monkeypatch):
    """A lesson whose accepted first turn's plan update did not run (an interrupted action)."""

    from learnloop.db.stores import lessons as lesson_store

    paths, repository = build_teacher_vault(tmp_path / "vault")
    real = lesson_store.insert_plan

    def interrupted(*_args, **_kwargs):
        raise RuntimeError("the process stopped before the plan was written")

    monkeypatch.setattr(lesson_store, "insert_plan", interrupted)
    with pytest.raises(Exception):
        S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                      clients=clients(TeacherFake([plan_turn])))
    monkeypatch.setattr(lesson_store, "insert_plan", real)
    with repository.connection() as connection:
        lesson_id = connection.execute("SELECT id FROM lessons ORDER BY opened_at DESC LIMIT 1").fetchone()[0]
    return paths, repository, str(lesson_id)


def test_a_plan_update_is_recorded_once_even_from_a_stale_state(tmp_path, monkeypatch):
    paths, repository, lesson_id = _interrupted_plan(tmp_path, monkeypatch)
    first, stale = S.load_state(repository, lesson_id), S.load_state(repository, lesson_id)
    assert first.unexecuted is not None and stale.unexecuted is not None
    S.recover(load_vault(paths.root), repository, first, reads=False)
    S.recover(load_vault(paths.root), repository, stale, reads=False)
    assert _count(repository, "SELECT COUNT(*) FROM lesson_plans WHERE lesson_id = ?", lesson_id) == 1
    assert _count(repository, "SELECT COUNT(*) FROM lesson_turns WHERE lesson_id = ? AND action = 'write_plan'",
                  lesson_id) == 1


def test_the_recheck_is_inside_the_write_transaction(tmp_path, monkeypatch):
    """With the fresh read of what is recorded taken away, the write's own transaction still refuses the repeat."""

    paths, repository, lesson_id = _interrupted_plan(tmp_path, monkeypatch)
    first, stale = S.load_state(repository, lesson_id), S.load_state(repository, lesson_id)
    S.recover(load_vault(paths.root), repository, first, reads=False)
    # The plan update's own write, run again from the stale state (what an execution that read before the first one
    # committed would do): its transaction finds the marker and rolls back whole, the plan row included.
    entry = stale.unexecuted
    turn = S._recovery_turn(entry)
    request = next(request for request in turn.requests if request.action == "write_plan")
    with pytest.raises(S._EffectDone):
        S._write_plan(load_vault(paths.root), repository, stale, turn, request, model=None, clock=None,
                      turn_entry=entry, effect=f"request:{turn.requests.index(request)}")
    assert _count(repository, "SELECT COUNT(*) FROM lesson_plans WHERE lesson_id = ?", lesson_id) == 1


# -- the learner's words first ---------------------------------------------------------------------------------------


def test_a_reply_is_kept_before_recovery_and_journaled_once(world, monkeypatch):
    """The step's recovery stops before anything is sent (a cancel refusing its first request): the reply is kept, the
    view shows it, and Continue journals it once and the teacher answers it once."""

    lesson_id = opened(world)
    reached, release = threading.Event(), threading.Event()
    real = S.recover

    def recovery_refused(*args, **kwargs):
        if threading.current_thread() is not threading.main_thread():
            reached.set()
            assert release.wait(WAIT)
            raise RuntimeError("the recovery's request was refused before it was sent")
        return real(*args, **kwargs)

    monkeypatch.setattr(S, "recover", recovery_refused)
    started = call(world.ctx, "lesson.step", {"requestId": "k1", "action": "reply", "lessonId": lesson_id,
                                              "text": "my own words"})
    assert reached.wait(WAIT)
    call(world.ctx, "lesson.step_cancel", {"requestId": "k1"})
    release.set()
    assert wait_step(world, "k1")["status"] == "cancelled"
    monkeypatch.setattr(S, "recover", real)
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert [entry.get("text") for entry in view["feed"] if entry["kind"] == "learner"][-1] == "my own words", \
        "the reply was lost"
    assert view["feed"][-1] == {"kind": "learner", "text": "my own words", "checkRef": None, "kept": True}
    assert view["awaitingTeacher"] is True and view["working"] is False
    assert started["keptInput"] is True
    before = teacher_calls(world.fake)
    call(world.ctx, "lesson.step", {"requestId": "k2", "action": "resume", "lessonId": lesson_id})
    assert wait_step(world, "k2")["view"]["awaitingTeacher"] is False
    call(world.ctx, "lesson.step", {"requestId": "k3", "action": "resume", "lessonId": lesson_id})
    wait_step(world, "k3")
    assert teacher_calls(world.fake) == before + 1
    texts = [json.loads(row[0]).get("text") for row in _journal(world.repository, lesson_id, "learner_reply")]
    assert texts.count("my own words") == 1


def _journal(repository, lesson_id: str, action: str) -> list[tuple[str]]:
    with repository.connection() as connection:
        return connection.execute(
            "SELECT p.payload_json FROM lesson_turns t JOIN lesson_turn_payloads p ON p.turn_id = t.id "
            "WHERE t.lesson_id = ? AND t.action = ? ORDER BY t.seq", (lesson_id, action)).fetchall()


def test_a_saved_answer_is_shown_again_and_a_different_one_keeps_the_earlier_until_graded(world):
    lesson_id = opened(world)
    call(world.ctx, "lesson.turn", {"action": "reply", "lessonId": lesson_id, "text": "go"})
    check_ref = call(world.ctx, "lesson.view", {"lessonId": lesson_id})["openCheck"]["checkRef"]
    world.route.hold_before = "grading"
    first = call(world.ctx, "lesson.step", {"requestId": "a1", "action": "answer_check", "lessonId": lesson_id,
                                            "checkRef": check_ref, "answer": "first words", "thinking": "a hunch", "tap": 2})
    assert world.route.reached.wait(WAIT)
    call(world.ctx, "lesson.step_cancel", {"requestId": "a1"})
    world.route.release.set()
    wait_step(world, "a1")
    shown = call(world.ctx, "lesson.view", {"lessonId": lesson_id})["openCheck"]["submitted"]
    assert shown == {"answer": "first words", "thinking": "a hunch", "tap": 2}
    # A different answer: the earlier words stay kept beside it until the check is graded.
    world.route.reached.clear()
    world.route.release.clear()
    call(world.ctx, "lesson.step", {"requestId": "a2", "action": "answer_check", "lessonId": lesson_id,
                                    "checkRef": check_ref, "answer": "second words"})
    assert world.route.reached.wait(WAIT)
    call(world.ctx, "lesson.step_cancel", {"requestId": "a2"})
    world.route.release.set()
    wait_step(world, "a2")
    shown = call(world.ctx, "lesson.view", {"lessonId": lesson_id})["openCheck"]["submitted"]
    assert shown["answer"] == "second words" and shown.get("earlier") == ["first words"], "the earlier words were lost"
    assert first["keptInput"] is True
    world.route.hold_before = None
    call(world.ctx, "lesson.step", {"requestId": "a3", "action": "answer_check", "lessonId": lesson_id,
                                    "checkRef": check_ref, "answer": "second words"})
    graded = wait_step(world, "a3")
    assert graded["status"] == "done" and graded["view"]["openCheck"] is None
    assert S.load_state(world.repository, lesson_id).incoming == []


# -- a cancelled opening, a cancelled grade ----------------------------------------------------------------------------


def test_a_cancelled_opening_names_the_lesson_it_saved(world, monkeypatch):
    """Cancelled after the lesson is written and before the teacher's request is admitted: the step names the lesson
    from its start and in its cancelled record, and the lesson is there to continue."""

    reached, release = threading.Event(), threading.Event()
    real = type(world.fake).complete

    def held_before_request(self, request):
        # The lesson is written; the teacher's request is not admitted yet.
        if request.purpose == "teacher_turn":
            reached.set()
            assert release.wait(WAIT)
        return real(self, request)

    monkeypatch.setattr(type(world.fake), "complete", held_before_request)
    started = call(world.ctx, "lesson.step", {"requestId": "oc", "action": "open", "entry": "learning_object",
                                              "learningObjectIds": ["lo_eigen"]})
    lesson_id = started["lessonId"]
    assert lesson_id
    assert reached.wait(WAIT)
    cancelled = call(world.ctx, "lesson.step_cancel", {"requestId": "oc"})
    assert cancelled["lessonId"] == lesson_id
    release.set()
    final = wait_step(world, "oc")
    assert (final["status"], final["sent"], final["lessonId"]) == ("cancelled", False, lesson_id)
    assert teacher_calls(world.fake) == 0  # refused before it was sent
    monkeypatch.setattr(type(world.fake), "complete", real)
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert view["closed"] is False and view["awaitingTeacher"] is True and view["working"] is False


def test_a_grade_that_finished_after_its_cancel_leaves_the_result_and_the_teachers_turn_owed(world, monkeypatch):
    """Cancel while the grader answers: the sent grade finishes and closes the check, the teacher's next request is
    refused. Once the step has ended the lesson shows the result, has nothing to submit again, and owes the teacher's
    turn (Continue resumes it, once)."""

    lesson_id = opened(world)
    call(world.ctx, "lesson.turn", {"action": "reply", "lessonId": lesson_id, "text": "go"})
    check_ref = call(world.ctx, "lesson.view", {"lessonId": lesson_id})["openCheck"]["checkRef"]
    from learnloop.ai.execution import model_call

    grading, release = threading.Event(), threading.Event()

    def held_grade(self, context):
        # Inside the grader's request: admitted and sent, then held until released.
        with model_call(self, purpose="blind_grading:fake_request", prompt=str(context.attempt_id)):
            grading.set()
            assert release.wait(WAIT)
            return TeacherFake.run_blind_grading_proposal(self, context)

    monkeypatch.setattr(type(world.fake), "run_blind_grading_proposal", held_grade)
    before = teacher_calls(world.fake)
    call(world.ctx, "lesson.step", {"requestId": "g1", "action": "answer_check", "lessonId": lesson_id,
                                    "checkRef": check_ref, "answer": "det(A - tI) = 0"})
    assert grading.wait(WAIT)
    call(world.ctx, "lesson.step_cancel", {"requestId": "g1"})
    release.set()
    final = wait_step(world, "g1")
    assert final["status"] == "cancelled" and final["sent"] is True
    assert teacher_calls(world.fake) == before  # the teacher's request after the grade was refused
    view = call(world.ctx, "lesson.view", {"lessonId": lesson_id})
    assert view["openCheck"] is None
    assert any(entry["kind"] == "check_result" for entry in view["feed"])
    assert view["awaitingTeacher"] is True and view["working"] is False
    world.fake.turns = [check_turn("n2")]
    call(world.ctx, "lesson.step", {"requestId": "g2", "action": "resume", "lessonId": lesson_id})
    assert wait_step(world, "g2")["view"]["awaitingTeacher"] is False
    assert teacher_calls(world.fake) == before + 1


# -- the outage fallback ---------------------------------------------------------------------------------------------


def test_a_lesson_poll_relays_the_failed_routes_fallback_offer_through_the_response_wrapper(tmp_path, monkeypatch):
    import tomlkit

    from learnloop.ai import plan_fallback
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.server import _handle
    from tests.openai_fakes import install_fake_openai
    from tests.plan_first_transport_offer_grants_helpers import Harness

    monkeypatch.setenv("LEARNLOOP_CONFIG_DIR", str(tmp_path / "config"))  # the plan is signed out
    for name in ("LEARNLOOP_AI_PROVIDER", "LEARNLOOP_AI_FALLBACK", "OPENAI_API_KEY", "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-never-sent")
    fake_openai = install_fake_openai(monkeypatch)
    plan_fallback.revoke_all()
    paths, _repository = build_teacher_vault(tmp_path / "vault")
    toml = paths.root / "learnloop.toml"
    document = tomlkit.parse(toml.read_text(encoding="utf-8"))
    for dotted in sorted(set(plan_fallback.METERED_PRICE_SETTINGS.values())):
        table: Any = document
        *parents, leaf = dotted.split(".")
        for part in parents:
            if part not in table:
                table[part] = tomlkit.table()
            table = table[part]
        table[leaf] = 1.0
    toml.write_text(tomlkit.dumps(document), encoding="utf-8")
    ctx = SidecarContext()
    ctx.load(paths.root, maintenance=False)
    try:
        def rpc(method: str, params: dict[str, Any]) -> dict[str, Any]:
            return _handle(ctx, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})

        started = rpc("lesson.step", {"requestId": "f1", "action": "open", "entry": "learning_object",
                                      "learningObjectIds": ["lo_eigen"]})
        assert "result" in started, started
        job = ctx.lesson_step_jobs.get(PJ.vault_key(ctx), "f1")
        assert job is not None and job.done.wait(WAIT)
        polled = rpc("lesson.step_job", {"requestId": "f1"})
        assert polled["result"]["status"] == "failed"
        assert Harness.hint(polled) is not None, polled
        # Relayed once: a later read of the same failed step brings no banner back.
        assert Harness.hint(rpc("lesson.step_job", {"requestId": "f1"})) is None
    finally:
        ctx.close()
        plan_fallback.revoke_all()
    assert all(instance.requests == [] for instance in fake_openai.instances)
