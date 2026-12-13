"""Where a lesson is, for the Lessons place and Today's line: ``lesson.list`` and ``lesson.open_lessons`` say each
lesson's last use, its step (``{at, of}`` from the plan the lesson view shows, null before a plan) and, for a finished
lesson, its later cold checks as the close card reads them. Read only: no model call, no row written. A held row keeps
its neutral title. Every model is a fake; no network."""

from __future__ import annotations

import json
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
    # UX journey audit part 4, UX-135 (lesson-r4-base #114): each later check says which step it is for, so several
    # listed together no longer read as contradicting each other; the row carries the step's place, not its words.
    retention = [check for check in close_card["delayedChecks"] if check["purpose"] == "retention"]
    assert retention and all(check["step"]["at"] == 1 and check["step"]["statement"] == view["plan"][0]["statement"]
                             for check in retention)
    assert all(check["step"] is None for check in close_card["delayedChecks"] if check["purpose"] == "transfer")
    expected = [{**{key: check.get(key) for key in ("purpose", "due", "state", "reason")},
                 "step": {"at": check["step"]["at"]} if check["step"] else None}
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


def test_a_lesson_on_a_topic_a_begun_check_covers_names_nothing_on_the_phone_or_the_lessons_off_list(tmp_path):
    """A real check, begun inline, on the lesson's topic: ``lesson.open_lessons`` (the phone's line, and the desktop's
    list with lessons off) applies the same live protection as ``lesson.list``; the phone gets only what its line shows."""

    from datetime import UTC, datetime, timedelta

    from learnloop.curriculum import commitments as C
    from learnloop.curriculum import goal_lens as GL
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.handlers import lesson as H
    from learnloop_sidecar.request_origin import RequestOrigin
    from tests.workbench_help_fakes import call

    paths, repository, _fake_ctx = _ctx(tmp_path)
    lesson_id, _fake = _open_with_check(paths, repository)
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.post_attempt_worker.autostart = False
    title = load_vault(paths.root).learning_objects["lo_eigen"].title
    named = H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"]
    assert [row["title"] for row in named] == [title]
    yesterday = (datetime.now(UTC) - timedelta(days=1)).date().isoformat()
    C.create_commitment(repository, action="test_me_later", intent_text="check eigenvalues later",
                        provenance={"via": "reader"},
                        targets=[{"target_kind": "legacy_practice_item", "target_ref": "pi_eig_3", "role": "required"}],
                        depth_preset="keep_in_touch", client_idempotency_key="held-lesson", due_hint=yesterday)
    [check] = call(ctx, "checks.due_for", {})["checks"]
    call(ctx, "check.begin_inline", {"requestId": "r1", "handle": check["handle"], "visible": {}})
    (desk,) = H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"]
    assert desk["held"] is True and desk["title"] == GL.NEUTRAL_LO and desk["goal"] is None
    assert desk["lessonId"] == lesson_id
    assert title.lower() not in json.dumps(desk).lower()
    ctx.request_origin = RequestOrigin(device_id="dev_phone")
    phone = H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"]
    assert phone == [{"title": None, "held": True, "newReply": False}]
    ctx.close()


def test_the_phone_gets_only_the_title_of_a_lesson_nothing_holds(tmp_path):
    from learnloop_sidecar.handlers import lesson as H
    from learnloop_sidecar.request_origin import RequestOrigin

    paths, repository, ctx = _ctx(tmp_path)
    _open_with_check(paths, repository)
    ctx.request_origin = RequestOrigin(device_id="dev_phone")
    title = load_vault(paths.root).learning_objects["lo_eigen"].title
    [line] = H.lesson_open_lessons(ctx, H.LessonOpenLessonsInput())["lessons"]
    # The title, and whether a reply waits on the desktop: nothing else.
    assert {key: value for key, value in line.items() if key != "newReply"} == {"title": title, "held": False}
    assert isinstance(line["newReply"], bool)


def _planned_state(*, checked: tuple[str, ...] = (), current: str | None = None, closed_turns=()) -> S.LessonState:
    outline = [{"id": node, "statement": f"Step {node}"} for node in ("n1", "n2", "n3", "n4")]
    return S.LessonState(
        lesson={"id": "lesson_x"}, brief={}, book=None, turns=list(closed_turns),
        checks=[{"node_id": node} for node in checked], plans=[{"outline": outline}],
        open_check={"check": {"node": current}} if current else None)


def test_a_step_taught_by_a_reply_counts_as_reached_once_a_later_step_is_checked():
    # UX journey audit part 4, UX-134 (lesson-r4-base #15, #92-114): the first step was taught by a reply and never
    # checked, so "step 1 of 4" stayed through the close.
    assert S.lesson_step(_planned_state(checked=("n2",))) == {"at": 3, "of": 4}
    assert [position for _node, position in S._plan_positions(_planned_state(current="n3"))] == [
        "visited", "visited", "current", "upcoming"]
    assert S.lesson_step(_planned_state(checked=("n2", "n4"))) == {"at": 4, "of": 4}
    # Nothing reached yet: the first step, as before.
    assert S.lesson_step(_planned_state()) == {"at": 1, "of": 4}


def test_the_teachers_source_markers_are_not_shown_on_the_screen(tmp_path):
    # UX journey audit part 4, UX-166 (exam-r4 #211, beginner-r4 #158, lesson-r4-base #5): "[S8]" and "[S66] [S67]"
    # stood in the teacher's text. The ledger keeps them (the citation guard and replay read them); the screen does not.
    from learnloop_sidecar.handlers import lesson as H

    def cited(context):
        turn = plan_turn(context)
        alias = turn["requests"][0]["plan"][0]["anchors"][0]
        turn["message"] = f"An eigenvalue scales its eigenvector [{alias}]. The book's example shows it [{alias}] [{alias}]."
        return turn

    paths, repository, ctx = _ctx(tmp_path)
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(TeacherFake([cited])))
    shown = H.lesson_view(ctx, H.LessonViewInput(lesson_id=view["lesson_id"]))
    message = next(entry for entry in shown["feed"] if entry["kind"] == "message")
    assert message["text"] == "An eigenvalue scales its eigenvector. The book's example shows it."
    stored = S.load_state(repository, view["lesson_id"]).turns
    assert any("[S" in json.dumps(turn.get("payload")) for turn in stored)


def test_a_choice_keeps_its_markers_as_its_value_so_the_answer_and_the_graders_input_are_unchanged(tmp_path):
    # The first version of the marker change stripped them from the choices too, and a choice's text is the answer
    # the screen submits: "True [S8]" was saved, bound and graded as "True", and two choices differing only in their
    # markers became one. The markers leave only the rendered label (the desktop's), never the value.
    from learnloop_sidecar.handlers import lesson as H

    def check_with_cited_choices(context):
        alias = next(p["alias"] for s in context["brief"]["sources"].get("sections", []) for p in s.get("passages", []))
        turn = check_turn()
        turn["check"] = {**turn["check"], "form": "choices",
                         "choices": [f"The argument in [{alias}]", "Another argument"],
                         "committed_solution": f"The argument in [{alias}]"}
        return turn

    paths, repository, ctx = _ctx(tmp_path)
    fake = TeacherFake([plan_turn, check_with_cited_choices])
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake))
    S.take_turn(load_vault(paths.root), repository, lesson_id=view["lesson_id"], action="reply",
                payload={"text": "go"}, clients=clients(fake))
    shown = H.lesson_view(ctx, H.LessonViewInput(lesson_id=view["lesson_id"]))
    choices = shown["openCheck"]["choices"]
    assert choices[0].startswith("The argument in [S") and choices[0].endswith("]")
    S.take_turn(load_vault(paths.root), repository, lesson_id=view["lesson_id"], action="answer_check",
                payload={"answer": choices[0]}, clients=clients(fake))
    stored = S.load_state(repository, view["lesson_id"]).turns
    assert any(turn.get("payload", {}).get("answer") == choices[0] for turn in stored)
    assert fake.grading_contexts and choices[0] in json.dumps(
        [getattr(context, "__dict__", str(context)) for context in fake.grading_contexts], default=str)
