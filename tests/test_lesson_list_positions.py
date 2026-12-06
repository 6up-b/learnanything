"""Where a lesson is, for the Lessons place and Today's line: ``lesson.list`` and ``lesson.open_lessons`` say each
lesson's last use, its step (``{at, of}`` from the plan the lesson view shows, null before a plan) and, for a finished
lesson, its later cold checks as the close card reads them. Read only: no model call, no row written. A held row keeps
its neutral title. Every model is a fake; no network."""

from __future__ import annotations

from types import SimpleNamespace

from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, clients, close_turn, plan_turn


def _ctx(tmp_path):
    from tests.teacher_te1_successor_helpers import _Ctx

    paths, repository = build_teacher_vault(tmp_path / "vault")
    return paths, repository, _Ctx(paths, repository)


def _row_counts(repository) -> dict[str, int]:
    with repository.connection() as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").fetchall()]
        return {name: int(connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]) for name in names}


def _open_with_check(paths, repository):
    """An open lesson planned in two steps, its first step's check open."""

    fake = TeacherFake([plan_turn, check_turn()])
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake))
    S.take_turn(load_vault(paths.root), repository, lesson_id=view["lesson_id"], action="reply",
                payload={"text": "go"}, clients=clients(fake))
    return view["lesson_id"], fake


def test_an_open_lesson_says_its_step_and_last_use(tmp_path):
    from learnloop_sidecar.handlers import lesson as H

    paths, repository, ctx = _ctx(tmp_path)
    lesson_id, _fake = _open_with_check(paths, repository)
    before = _row_counts(repository)
    listed = H.lesson_list(ctx, H.LessonListInput())["lessons"]
    today = H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"]
    assert _row_counts(repository) == before
    (row,) = listed
    # The first node's check is open: step 1 of the plan's 2, as the outline marks it current.
    assert row["step"] == {"at": 1, "of": 2}
    assert row["laterChecks"] is None
    with repository.connection() as connection:
        newest = connection.execute("SELECT MAX(created_at) FROM lesson_turns WHERE lesson_id = ?",
                                    (lesson_id,)).fetchone()[0]
    assert row["lastActiveAt"] == newest and row["lastActiveAt"] >= row["openedAt"]
    (line,) = today
    assert line["step"] == {"at": 1, "of": 2} and line["lastActiveAt"] == newest
    view = H.lesson_view(ctx, H.LessonViewInput(lesson_id=lesson_id))
    assert [node["position"] for node in view["plan"]] == ["current", "upcoming"]


def test_a_lesson_before_its_plan_has_no_step(tmp_path):
    from learnloop_sidecar.handlers import lesson as H

    paths, repository, ctx = _ctx(tmp_path)
    no_plan = {"message": "What do you already know about eigenvalues?", "requests": []}
    S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                  clients=clients(TeacherFake([no_plan])))
    (row,) = H.lesson_list(ctx, H.LessonListInput())["lessons"]
    assert row["step"] is None and row["lastActiveAt"]


def test_a_finished_lesson_lists_its_later_checks_as_its_close_card_reads_them(tmp_path):
    from learnloop_sidecar.handlers import lesson as H

    paths, repository, ctx = _ctx(tmp_path)
    lesson_id, fake = _open_with_check(paths, repository)
    fake.turns = [close_turn()]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                payload={"answer": "det(A - tI) = 0"}, clients=clients(fake))
    closed = S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="stop", payload={},
                         clients=clients(fake))
    assert closed["closed"]
    view = H.lesson_view(ctx, H.LessonViewInput(lesson_id=lesson_id))
    close_card = next(entry for entry in view["feed"] if entry["kind"] == "close")
    before = _row_counts(repository)
    (row,) = H.lesson_list(ctx, H.LessonListInput())["lessons"]
    assert _row_counts(repository) == before
    assert row["closed"] is True
    expected = [{key: check.get(key) for key in ("purpose", "due", "state", "reason")}
                for check in close_card["delayedChecks"]]
    assert expected and row["laterChecks"] == expected
    # The row names no topic of its own; the step is where the lesson stopped.
    assert all("title" not in check for check in row["laterChecks"])
    assert row["step"]["of"] == 2
    assert H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"] == []


def test_a_held_row_keeps_its_neutral_title_with_the_new_fields(tmp_path, monkeypatch):
    from learnloop.curriculum import goal_lens as GL
    from learnloop_sidecar.handlers import goal_lens as GLH
    from learnloop_sidecar.handlers import lesson as H

    paths, repository, ctx = _ctx(tmp_path)
    _open_with_check(paths, repository)
    held = SimpleNamespace(active=True, lo_masked=lambda lo: lo == "lo_eigen", names_held=lambda _text: False)
    monkeypatch.setattr(GLH, "protection_now", lambda _vault, _repository: (held, None))
    (row,) = H.lesson_list(ctx, H.LessonListInput())["lessons"]
    assert row["held"] is True and row["title"] == GL.NEUTRAL_LO and row["goal"] is None
    assert row["step"] == {"at": 1, "of": 2}
