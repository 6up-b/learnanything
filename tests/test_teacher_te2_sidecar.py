"""Teacher TE2's RPCs (desktop only): ``lesson.goal`` (a typed goal through C0b's resolver), ``lesson.open_lessons``
(Today's "Continue your lesson"), ``lesson.turn``'s new actions and its worker wake-up, and the config key the desktop
reads (``teacher.te2``). Every model is a fake; no network."""

from __future__ import annotations


from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import TeacherFake, build_teacher_vault, clients, plan_turn


def test_the_rpcs_are_registered_desktop_only():
    from learnloop_mobile.allowlist import ALLOWLIST
    from learnloop_sidecar import handlers  # noqa: F401 - populates the registry
    from learnloop_sidecar.handlers import lesson as H
    from learnloop_sidecar.registry import METHOD_REGISTRY

    assert H.LESSON_TE2_RPCS == ("lesson.goal", "lesson.open_lessons")
    for name in H.LESSON_TE2_RPCS:
        assert name in METHOD_REGISTRY
    # The typed goal stays the desktop's; the open lessons are a read the phone's Today shows too (the owner's Q5 of
    # Dec 6: "continue it on your desktop"), as a short, retry-safe read with no constraint.
    assert "lesson.goal" not in ALLOWLIST
    # LS1b: the typed goal's resolution is read back as a polled job, desktop only too.
    assert H.LESSON_GOAL_JOB_RPCS == ("lesson.goal_job",) and "lesson.goal_job" in METHOD_REGISTRY
    assert "lesson.goal_job" not in ALLOWLIST
    assert ALLOWLIST["lesson.open_lessons"].kind == "short" and ALLOWLIST["lesson.open_lessons"].retry_safe
    assert not set(H.LESSON_TE2_RPCS) & (set(H.LESSON_RPCS) | set(H.LESSON_ACTIVITY_RPCS))
    turn = H.LessonTurnInput.model_validate({"action": "answer_probe", "lessonId": "l", "probeRef": "p1", "answer": "x"})
    assert turn.probe_ref == "p1"
    opened = H.LessonTurnInput.model_validate({"action": "open", "entry": "typed_goal", "goalText": "g",
                                               "addTopics": ["a"], "subjectId": "s"})
    assert opened.add_topics == ["a"] and opened.subject_id == "s"


def _ctx(tmp_path, version=LATEST_ALGORITHM_VERSION):
    from tests.teacher_te1_successor_helpers import _Ctx

    paths, repository = build_teacher_vault(tmp_path / "vault", version=version)
    return paths, repository, _Ctx(paths, repository)


def test_lesson_goal_and_open_lessons_through_the_handlers(tmp_path, monkeypatch):
    from learnloop.source_retrieval import deliverables as DL
    from learnloop_sidecar.handlers import lesson as H
    from tests.deliverable_fixtures import DeliverableFake

    paths, repository, ctx = _ctx(tmp_path)
    fake = DeliverableFake(unmatched=("when diagonalization fails",))
    original = DL.resolve_typed_goal
    monkeypatch.setattr(DL, "resolve_typed_goal", lambda *a, **k: original(*a, **{**k, "client": fake}))
    started = H.lesson_goal(ctx, H.LessonGoalInput.model_validate({"text": "eigenvalues, and when diagonalization fails",
                                                                   "requestId": "goal_1"}))
    # LS1b: a polled job (off the serial loop); the poll reads what the synchronous call returned.
    assert ctx.lesson_goal_jobs.get("", "goal_1").done.wait(20)
    polled = H.lesson_goal_job(ctx, H.LessonGoalJobInput.model_validate({"requestId": started["requestId"]}))
    assert polled["status"] == "done"
    found = polled["result"]
    assert found["status"] == "ready" and found["unmatched"][0]["phrase"] == "when diagonalization fails"
    assert H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"] == []
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(TeacherFake([plan_turn])))
    listed = H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"]
    assert [entry.get("lessonId", entry.get("lesson_id")) for entry in listed] == [view["lesson_id"]]


def test_the_config_carries_the_te2_key_with_lessons(tmp_path):
    from learnloop_sidecar.context import config_dto

    on, _r, _c = _ctx(tmp_path / "on")
    assert config_dto(load_vault(on.root))["teacher"]["te2"] is True
