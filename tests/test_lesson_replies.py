"""Whether the learner has had a lesson's reply in front of them (``learnloop.db.lesson_replies``): the opened-through read,
its precision, which lessons are judged, Today's new-reply flag on the desktop and the phone, and the list of the turns
that are displays. Fakes only; no model call."""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

from learnloop.db import lesson_replies as LR
from tests.lesson_replies_helpers import basic, interval, iso, lesson, ms, turn

SRC = Path(__file__).resolve().parents[1] / "src" / "learnloop"


def _fg(start: str, end: str, foreground: bool = True) -> dict:
    return {"started_at": start, "ended_at": end, "foreground": foreground}


# -- the pure definition ----------------------------------------------------------------------------------------------


def test_an_interval_ending_inside_the_replys_second_counts_as_opened():
    # The reply was saved at 12:00:05 (its whole second); the screen was in front of the learner until 12:00:05.300.
    opened = LR.opened_through([_fg(ms(0), ms(5.3))], iso(60))
    assert not LR.not_opened(iso(5), opened, iso(60))
    # Even an interval ending at the very start of that second counts: a tie in the display's own second is opened.
    assert not LR.not_opened(iso(5), LR.opened_through([_fg(ms(0), ms(5))], iso(60)), iso(60))


def test_an_interval_ending_just_before_the_replys_second_does_not():
    opened = LR.opened_through([_fg(ms(0), ms(4.999))], iso(60))
    assert LR.not_opened(iso(5), opened, iso(60))


def test_an_idle_or_hidden_interval_never_opens_a_lesson():
    intervals = [_fg(ms(0), ms(4)), _fg(ms(6), ms(50), foreground=False)]
    assert LR.opened_through(intervals, iso(60)) == LR.instant(ms(4))
    assert LR.not_opened(iso(5), LR.opened_through(intervals, iso(60)), iso(60))


def test_an_interval_starting_after_the_moment_proves_nothing():
    # Asked as of 12:00:10, an interval that started at 12:00:20 says nothing about then.
    assert LR.opened_through([_fg(ms(20), ms(30))], iso(10)) is None
    assert LR.not_opened(iso(5), LR.opened_through([_fg(ms(20), ms(30))], iso(10)), iso(10))
    # One that started before the moment counts only up to it.
    assert LR.opened_through([_fg(ms(8), ms(30))], ms(10.5)) == LR.instant(ms(10.5))
    # A display after the moment is not called unopened as of the moment.
    assert not LR.not_opened(iso(20), None, iso(10))


def test_stamps_are_compared_as_instants_not_as_text():
    # As text, "…:05.300Z" sorts before "…:05Z"; as instants it is after the start of that second.
    assert ms(5.3) < iso(5)
    opened = LR.opened_through([_fg(ms(0), ms(5.3))], iso(60))
    assert opened is not None and opened > LR.instant(iso(5))
    assert not LR.not_opened(iso(5), opened, iso(60))
    # A stamp in another ISO form (an offset, no Z) is the same instant.
    assert LR.instant("2026-05-19T14:00:05+02:00") == LR.instant(iso(5))
    # A whole-second moment asked about stands for any moment in its second: an interval begun in it counts.
    assert LR.opened_through([_fg(ms(10.2), ms(10.6))], iso(10)) == LR.instant(ms(10.6))


def test_a_whole_second_moment_ends_before_the_next_second_and_a_precise_one_at_itself():
    # Asked as of 12:00:10 (a whole second): an interval starting at exactly 12:00:11.000 is not within it, nor is a
    # display stamped 12:00:11.
    assert LR.opened_through([_fg(ms(11), ms(20))], iso(10)) is None
    assert not LR.not_opened(iso(11), None, iso(10))
    # 12:00:10.999 is within it.
    assert LR.opened_through([_fg(ms(10.999), ms(20))], iso(10)) is not None
    # A stamp written with its fraction is that exact instant: 12:00:10.000 includes itself and nothing after.
    assert LR.opened_through([_fg(ms(10), ms(20))], ms(10)) == LR.instant(ms(10))
    assert LR.opened_through([_fg(ms(10.5), ms(20))], ms(10)) is None
    assert LR.not_opened(iso(10), None, ms(10))


# -- which lessons are judged -----------------------------------------------------------------------------------------


def test_an_older_lesson_is_judged_through_its_accepted_turns_capabilities(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_old", saved=False)
    turn(env.repository, "les_old", "teacher_turn", 0, validation="invalid", payload={"episodes": False})
    turn(env.repository, "les_old", "teacher_turn", 1, payload={"episodes": True})
    lesson(env.repository, "les_old_no", saved=False)
    turn(env.repository, "les_old_no", "teacher_turn", 1, payload={"episodes": False})
    with env.repository.connection() as connection:
        found = LR.opening(connection, ["les_old", "les_old_no"], iso(60))
    assert found["les_old"].judged and not found["les_old_no"].judged
    # The teacher's contracts read the same predicate.
    from learnloop.teacher.contracts import lesson_capabilities

    with env.repository.connection() as connection:
        from learnloop.db.stores import lessons as store

        row, turns = store.lesson(connection, "les_old"), store.turns(connection, "les_old")
    assert "episodes" in lesson_capabilities(row, turns) == LR.lesson_capabilities(row, turns)


def test_a_lesson_without_episodes_is_not_judged(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_plain", episodes=False)
    interval(env.repository, "les_plain", 0, 50)
    turn(env.repository, "les_plain", "teacher_turn", 10)
    with env.repository.connection() as connection:
        assert LR.opening(connection, ["les_plain", "les_missing"], iso(60)) == {
            "les_plain": LR.NOT_JUDGED, "les_missing": LR.NOT_JUDGED}
        assert LR.new_reply(connection, "les_plain", iso(60)) is None
        # An unopened check says nothing of a lesson that is not judged.
        assert not LR.NOT_JUDGED.unopened(iso(10), iso(60))


# -- the new reply ----------------------------------------------------------------------------------------------------


def test_the_latest_display_decides_a_new_reply_and_bookkeeping_turns_do_not(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    turn(env.repository, "les_a", "teacher_turn", 10)
    interval(env.repository, "les_a", 0, 20)
    # Bookkeeping after the opening (a usage row, a rejected turn) is no reply.
    turn(env.repository, "les_a", "usage", 30, actor="code")
    turn(env.repository, "les_a", "teacher_turn", 31, validation="invalid")
    with env.repository.connection() as connection:
        assert LR.new_reply(connection, "les_a", iso(60)) is False
    turn(env.repository, "les_a", "check_result", 40, actor="code")
    with env.repository.connection() as connection:
        assert LR.new_reply(connection, "les_a", iso(60)) is True
    interval(env.repository, "les_a", 45, 46)
    with env.repository.connection() as connection:
        assert LR.new_reply(connection, "les_a", iso(60)) is False


def _ctx(env, origin=None):
    return SimpleNamespace(require_vault=lambda: (env.vault, env.repository), request_origin=origin)


def test_a_held_lesson_never_reports_a_new_reply_to_the_desktop_or_the_phone(tmp_path, monkeypatch):
    from learnloop.curriculum import goal_lens as GL
    from learnloop_sidecar.handlers import goal_lens as goal_lens_handlers
    from learnloop_sidecar.handlers.lesson import LessonOpenLessonsInput, lesson_open_lessons

    env = basic(tmp_path)
    lesson(env.repository, "les_held", los=("lo_svd_definition",))
    turn(env.repository, "les_held", "teacher_turn", 10)
    lesson(env.repository, "les_free", los=("lo_unrelated",))
    turn(env.repository, "les_free", "teacher_turn", 10)
    lesson(env.repository, "les_unjudged", los=("lo_unrelated",), episodes=False)
    turn(env.repository, "les_unjudged", "teacher_turn", 10)
    held = GL.Protection.of(["lo_svd_definition"], ["SVD definition"])
    monkeypatch.setattr(goal_lens_handlers, "protection_now", lambda vault, repository: (held, None))
    desktop = {row["lessonId"]: row for row in lesson_open_lessons(_ctx(env), LessonOpenLessonsInput())["lessons"]}
    assert desktop["les_held"]["held"] is True and desktop["les_held"]["newReply"] is False
    assert desktop["les_free"]["newReply"] is True
    assert desktop["les_unjudged"]["newReply"] is None
    phone = lesson_open_lessons(_ctx(env, origin="phone"), LessonOpenLessonsInput())["lessons"]
    assert {"title": None, "held": True, "newReply": False} in phone
    assert sorted(row["newReply"] for row in phone if not row["held"]) == [False, True]
    assert all(set(row) == {"title", "held", "newReply"} for row in phone)


def test_a_failing_new_reply_read_leaves_todays_cards(tmp_path, monkeypatch):
    from learnloop_sidecar.handlers.lesson import LessonOpenLessonsInput, lesson_open_lessons

    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    turn(env.repository, "les_a", "teacher_turn", 10)

    def broken(*args, **kwargs):
        raise RuntimeError("the intervals could not be read")

    monkeypatch.setattr(LR, "new_reply", broken)
    [card] = lesson_open_lessons(_ctx(env), LessonOpenLessonsInput())["lessons"]
    assert card["lessonId"] == "les_a" and card["newReply"] is None
    [line] = lesson_open_lessons(_ctx(env, origin="phone"), LessonOpenLessonsInput())["lessons"]
    assert line["newReply"] is False


# -- which turns are displays -----------------------------------------------------------------------------------------

#: Every lesson turn that is not a display: what the learner wrote, what code records for itself, the model's reads.
NOT_DISPLAYS = frozenset({
    "open", "spend", "spend_reserved", "usage", "turn_executed", "results_delivered", "write_plan", "forecast",
    "note_detour", "propose_gap", "serve_probe", "probe_ready", "probe_retired", "read_source", "find_sources",
    "find_practice", "read_history", "read_note", "library_lookup", "topic_requested", "topic_declined",
    "topic_accepted", "learner_reply", "learner_stop", "prediction_answer", "check_answer", "probe_answer",
})


def _written_actions() -> set[str]:
    """Every action a lesson-turn writer passes: string literals, the probe module's named actions, and the dynamic
    families (the model's read actions, the learner's text actions)."""

    from learnloop.teacher import probes as PR
    from learnloop.teacher.contracts import READ_ACTIONS
    from learnloop.teacher.service import LEARNER_TEXT_ACTIONS, LIBRARY_LOOKUP

    named = {"READY": PR.READY, "REFUSED": PR.REFUSED, "SERVED": PR.SERVED, "ANSWER": PR.ANSWER,
             "RESULT": PR.RESULT, "RETIRED": PR.RETIRED, "REQUEST": PR.REQUEST, "LIBRARY_LOOKUP": LIBRARY_LOOKUP}
    found: set[str] = {*READ_ACTIONS, *LEARNER_TEXT_ACTIONS}
    unclassified: list[str] = []
    for path in sorted((SRC / "teacher").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "attr", None) or getattr(node.func, "id", None)
            if name not in ("_append", "append_turn", "append"):
                continue
            for keyword in node.keywords:
                if keyword.arg != "action":
                    continue
                value = keyword.value
                if isinstance(value, ast.Name | ast.Attribute):
                    key = value.id if isinstance(value, ast.Name) else value.attr
                    if key in named:
                        found.add(named[key])
                    elif ast.unparse(value) not in ("action", "request.action"):
                        unclassified.append(f"{path.name}:{node.lineno}: {ast.unparse(value)}")
                    continue
                # A literal, or a choice between literals (never the condition's own words).
                choices = [value.body, value.orelse] if isinstance(value, ast.IfExp) else [value]
                for choice in choices:
                    if isinstance(choice, ast.Constant) and isinstance(choice.value, str):
                        found.add(choice.value)
                    else:
                        unclassified.append(f"{path.name}:{node.lineno}: {ast.unparse(value)}")
    assert not unclassified, unclassified
    return found


def test_every_lesson_turn_action_is_classified_as_a_display_or_not():
    displays = {*LR.DISPLAY_ACTIONS, LR.TEACHER_TURN}
    written = _written_actions()
    assert not displays & NOT_DISPLAYS
    unclassified = written - displays - NOT_DISPLAYS
    assert not unclassified, f"classify these lesson turn actions in lesson_replies or this test: {sorted(unclassified)}"
    # Nothing listed is stale: every classified action is still written.
    assert (displays | NOT_DISPLAYS) - written == set()


@pytest.mark.parametrize("validation", ["invalid", "refused", "withheld"])
def test_a_teacher_turn_that_was_not_accepted_is_no_display(validation):
    assert LR.is_display({"action": "teacher_turn", "validation": "ok"})
    assert not LR.is_display({"action": "teacher_turn", "validation": validation})
