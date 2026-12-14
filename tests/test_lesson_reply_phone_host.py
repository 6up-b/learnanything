"""The phone's two lesson-reply reads through the real phone host (allowlist, constraints, the worker, the sidecar's
handler under a phone origin): Today's open lessons carry only the title, ``held`` and ``newReply``, and never a
new-reply flag for a held lesson; the question screen's re-read (``practice.lesson_reply_line``) is allowed, read only
and retry safe, answers what the desktop's re-read answers, gives no answer and no sentence for today's randomized
check whatever session it is sent with, or while an inline check is open (the goal lens may hold the reply's lesson),
and writes nothing but the host's request log. Fakes only; no model call."""

from __future__ import annotations

import json

import pytest

from tests.lesson_replies_helpers import ITEM, LO, interval, lesson, turn

#: The host's own log of each request it answered, not learner state: the one table a read through the host writes.
HOST_REQUEST_LOG = "mobile_request_log"


@pytest.fixture
def host(tmp_path):
    pytest.importorskip("starlette")
    from starlette.testclient import TestClient

    from learnloop_mobile.host import create_app
    from tests.mobile_host_helpers import HOSTNAME, Phone, config_for, pair, seeded_vault

    paths, repository = seeded_vault(tmp_path / "vault")
    device = pair(repository)
    app = create_app(config_for(paths.root).model_copy(update={"page_cache_dir": tmp_path / "pages"}))
    with TestClient(app, base_url=f"https://{HOSTNAME}") as client:
        yield Phone(client, device), repository


def _hold(monkeypatch, *learning_object_ids: str) -> None:
    """The goal lens holds these topics (a begun check covers them), as ``protection_now`` would say."""

    from learnloop.curriculum import goal_lens as GL
    from learnloop_sidecar.handlers import goal_lens as goal_lens_handlers

    held = GL.Protection.of(list(learning_object_ids), ["the held topic"] * len(learning_object_ids))
    monkeypatch.setattr(goal_lens_handlers, "protection_now", lambda vault, repository: (held, None))


def test_no_new_reply_flag_for_a_held_lesson_through_the_phone_host(host, monkeypatch):
    phone, repository = host
    # Each lesson answered (a display turn) after it was last on the desktop's screen, except "les_opened".
    lesson(repository, "les_held", los=(LO,))
    turn(repository, "les_held", "teacher_turn", 10)
    lesson(repository, "les_new", los=("lo_unrelated",))
    turn(repository, "les_new", "teacher_turn", 10)
    lesson(repository, "les_opened", los=("lo_unrelated",))
    turn(repository, "les_opened", "teacher_turn", 10)
    interval(repository, "les_opened", 9, 12)
    # A lesson whose screen records no intervals: nothing can be known, so the phone is told nothing new.
    lesson(repository, "les_unjudged", los=("lo_unrelated",), episodes=False)
    turn(repository, "les_unjudged", "teacher_turn", 10)
    _hold(monkeypatch, LO)

    lessons = phone.rpc("lesson.open_lessons", {})["lessons"]
    assert len(lessons) == 4
    # Only what the phone's line shows: no lesson id, goal, topic, dates or step.
    assert all(set(row) == {"title", "held", "newReply"} for row in lessons)
    assert {"title": None, "held": True, "newReply": False} in lessons
    free = [row for row in lessons if not row["held"]]
    assert sorted(row["newReply"] for row in free) == [False, False, True]
    assert all(row["title"] for row in free)
    assert "les_" not in json.dumps(lessons)


def test_a_stray_new_reply_on_a_held_lesson_is_forced_off_before_it_reaches_the_phone(host, monkeypatch):
    """The held lesson's own reply is new, and nothing else is open: the flag still arrives false."""

    phone, repository = host
    lesson(repository, "les_held", los=(LO,))
    turn(repository, "les_held", "teacher_turn", 10)
    _hold(monkeypatch, LO)
    assert phone.rpc("lesson.open_lessons", {})["lessons"] == [{"title": None, "held": True, "newReply": False}]


def _contents(repository) -> dict[str, list[str]]:
    with repository.connection() as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE '%_fts%' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name")]
        return {name: sorted(json.dumps(list(row), default=str) for row in connection.execute(f'SELECT * FROM "{name}"'))
                for name in names if name != HOST_REQUEST_LOG}


def _lesson_reveal(repository, lesson_id: str, amount: float) -> None:
    repository.insert_reveal_event({"practice_item_id": ITEM, "learning_object_id": LO, "source_kind": "tutor_answer",
                                    "amount": amount, "basis": f"lesson:{lesson_id}"})


def test_the_question_screens_reread_through_the_phone_host_is_read_only_and_protected(host, monkeypatch):
    from learnloop_mobile.allowlist import ALLOWLIST
    from learnloop_sidecar import lesson_reply_line as LRL

    entry = ALLOWLIST["practice.lesson_reply_line"]
    # A read the phone may retry on its own: it serves, claims and writes nothing.
    assert entry.kind == "short" and entry.retry_safe

    phone, repository = host
    session = phone.rpc("start_session", {"availableMinutes": 15})
    # An unopened reply of a lesson whose screen records intervals, enough on its own to make the answer practice.
    lesson(repository, "les_a")
    _lesson_reveal(repository, "les_a", 0.4)
    before = _contents(repository)
    reply = phone.rpc("practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session["sessionId"]})
    assert reply["lessonReplyLine"] is True and reply["readFailed"] is False
    assert set(reply) >= {"lessonReplyLine", "practiceBanner", "withdrawnMessage", "readFailed"}
    # It names no lesson.
    assert "les_a" not in json.dumps(reply)
    assert _contents(repository) == before

    #: No answer, and no sentence: what the host says whenever it cannot or may not say whether the reply is new.
    no_answer = {"lessonReplyLine": False, "practiceBanner": None, "withdrawnMessage": None, "readFailed": True}

    # Today's randomized check, which a phone answers with no help and which carries no label: no answer, whether the
    # caller names its session, leaves it out, sends null or an empty one, or names a session that is not its own.
    import learnloop.daily_plan.engine as engine

    monkeypatch.setattr(engine, "open_randomized_check",
                        lambda env, item_id, presentation_id=None: item_id == ITEM)
    for params in ({"sessionId": session["sessionId"]}, {}, {"sessionId": None}, {"sessionId": ""},
                   {"sessionId": "ses_not_this_phones"}):
        cold = phone.rpc("practice.lesson_reply_line", {"practiceItemId": ITEM, **params})
        assert {key: cold[key] for key in no_answer} == no_answer, params
    monkeypatch.undo()

    # While an inline check is open (a real open administration) the goal lens may hold the reply's lesson: no answer.
    with repository.atomic():
        repository.connection().execute(
            "INSERT INTO check_administrations (administration_token, request_id, commitment_id, surface, session_id, "
            "practice_item_id, cold, state, protection_method, opened_at) VALUES "
            "('tok_1', 'req_1', 'cm_1', 'reader_inline', 'ses_1', 'pi_other', 1, 'open', 'mask', '2026-05-19T12:00:00Z')")
    assert LRL.a_check_is_open(repository)
    held = phone.rpc("practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session["sessionId"]})
    assert {key: held[key] for key in no_answer} == no_answer

    # A parameter naming a path is refused before any handler runs, as for every phone method.
    refused = phone.post("practice.lesson_reply_line", {"practiceItemId": ITEM, "vaultPath": "/elsewhere"})
    assert refused.status_code == 422
