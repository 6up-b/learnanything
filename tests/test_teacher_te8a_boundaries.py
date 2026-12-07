"""Teacher v2 TE8a: who writes a partial receipt and when, and what the lesson does after it (the adversarial review's
findings, one test each; spec_teacher_v2 §8.3 D, §7.2).

* One writer, at a real boundary: a step after midnight inside one sitting writes nothing; only the desktop's origin,
  on a writable repository, writes.
* A check a partial receipt committed is never served cold after the same lesson went on to give it away: a generated
  question written after the lesson resumed is screened against all of it; one already ready is exposed; a vault item's
  check is exposed and its Check once retired.
* The allocation never gives a new node an item an earlier commitment of the lesson holds; no two lessons commit one
  pending item.
* The lesson's own published check does not end it; a resume card whose lesson closed is taken back.

Every model is a fake; no network.
"""

from __future__ import annotations

import pytest

from learnloop.clock import utc_now_iso
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import check_turn, close_turn, landed_turn, plan_turn
from tests.teacher_te1b_suggestions_helpers import shown  # noqa: F401 - the card's draw, shown (a fixture)
from tests.teacher_te6_helpers import KEY, answer_check, due_clock, serve_today
from tests.teacher_te8a_helpers import at_open, commitments, next_day, open_lesson, partials


# -- one writer, at a real boundary -----------------------------------------------------------------------------------


def test_a_step_after_midnight_inside_one_sitting_writes_no_partial_receipt(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)  # past midnight, still on the lesson: its next step arrives
    lesson.act("reply", {"text": "And then?"}, turns=[landed_turn("n2")])
    lesson.act("reply", {"text": "Go on."}, turns=[{"message": "Here is the next piece."}])
    assert partials(lesson) == [] and commitments(lesson) == []


def test_only_the_desktop_writes_a_partial_receipt(tmp_path, monkeypatch):
    from learnloop.db.repositories import Repository

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)
    # A phone or other remote request (no desktop origin), at the boundary and at the writer itself.
    assert at_open(lesson, origin=None) == []
    assert S.write_partial_receipt(lesson.vault(), lesson.repository, lesson.lesson_id, rule=OL.ended_at_open,
                                   origin="phone", clock=lesson.clock()) is False
    # A read-only repository.
    read_only = Repository.attach(lesson.repository.sqlite_path, read_only=True)
    assert S.partial_receipts_at_open(lesson.vault(), read_only, origin=OL.DESKTOP, clock=lesson.clock()) == []
    assert partials(lesson) == [] and commitments(lesson) == []
    assert at_open(lesson) == [lesson.lesson_id]


# -- a check the lesson gives away after its partial receipt ----------------------------------------------------------


def _committed_generated(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)
    at_open(lesson)
    return lesson


def test_a_question_written_after_the_resumed_lesson_showed_its_answer_is_screened_out(tmp_path, monkeypatch):
    lesson = _committed_generated(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Remind me?"}, turns=[{"message": f"Keep this one in mind: {KEY}."}])
    lesson.run_jobs()
    check = lesson.check("n1")
    # Written after the lesson moved on: the partial receipt's inputs never saw that turn, so nothing screens from them.
    assert LD.ADMITTED in check.events and LD.READY not in check.events
    lesson.act("reply", {"text": "OK."}, turns=[{"message": "Good."}])
    check = lesson.check("n1")
    assert LD.MISSING in check.events and LD.READY not in check.events
    assert check.events[LD.MISSING]["reason"] in ("answer_shown", "restates_lesson", "same_as_lesson_check")


def test_a_ready_question_the_resumed_lesson_teaches_again_is_exposed_and_never_served(tmp_path, monkeypatch):
    """Ready before the lesson resumed; the resumed lesson then checks the topic inline (it teaches it again). The
    lesson's own guard keeps the ready question's key out of its words, so what gives it away is the teaching itself:
    at its serve it is recorded exposed and never put in front of the learner cold."""

    lesson = _committed_generated(tmp_path, monkeypatch)
    lesson.run_jobs()
    check = lesson.check("n1")
    assert LD.READY in check.events
    lesson.act("reply", {"text": "Ask me one."}, turns=[check_turn("n1")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Right."}],
               right=True)
    serve_today(lesson, due_clock(check))
    check = lesson.check("n1")
    assert LD.SERVED not in check.events and LD.EXPOSED in check.events
    assert LD.current_state(lesson.repository, check, now=utc_now_iso(due_clock(check)))["state"] == LD.EXPOSED


def test_a_vault_check_whose_item_the_resumed_lesson_shows_is_exposed_and_retired(tmp_path, monkeypatch):
    from learnloop.curriculum import commitments as CM

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)
    at_open(lesson)
    [entry] = partials(lesson)[0]["receipt"]["delayed_checks"]
    prompt = lesson.vault().practice_items[entry["item_id"]].prompt
    lesson.act("reply", {"text": "Show me one."}, turns=[{"message": f"Try this one: {prompt}"}])
    check = lesson.check("n1")
    assert LD.EXPOSED in check.events and check.events[LD.EXPOSED]["source"] == LD.VAULT
    assert CM.resolve_disposition(lesson.repository, entry["commitment_id"]) != "one_check_pending"


# -- the allocation ---------------------------------------------------------------------------------------------------


def test_a_held_item_is_out_of_a_new_nodes_pick_even_when_its_node_is_not_among_the_nodes(tmp_path, monkeypatch):
    """A node landed by a right answer alone holds item X from its partial receipt; a later node's forecast lists only
    the nodes its retention forecasts landed, so the held node is not among them. X is still never picked."""

    from learnloop.learner_protection import withheld_items
    from learnloop.teacher import delayed as D

    lesson = open_lesson(tmp_path, monkeypatch)
    vault = lesson.vault()
    held, others = "pi_eig_1", ["pi_eig_2", "pi_eig_3"]
    picks = D.retention_picks(vault, lesson.repository, lesson_id=lesson.lesson_id,
                              nodes=[{"id": "n2", "lo_id": "lo_eigen"}], exclude=others,
                              withheld=withheld_items(vault, lesson.repository), attempted=set(), revealed=set(),
                              excluded_lineage=set(), fixed={"n1": held})
    assert [(node["id"], item.id if item is not None else None) for node, _lo, item, _receipt in picks] == [
        ("n2", None)]


def test_a_right_answer_landing_then_a_forecast_landing_never_commit_one_item_twice(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[check_turn("n1")])
    lesson.act("answer_check", {"answer": "The eigenvalues solve det(A - tI) = 0."}, turns=[{"message": "Right."}],
               right=True)
    next_day(lesson)
    at_open(lesson)
    [(key, first)] = commitments(lesson)
    assert key.endswith(":retention:n1")
    lesson.act("reply", {"text": "Back."}, turns=[landed_turn("n2")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    items = [item for key, item in commitments(lesson) if ":retention:" in key]
    assert items.count(first) == 1


def test_two_lessons_on_one_topic_never_commit_the_same_pending_item(tmp_path, monkeypatch):
    """Lesson A's partial receipt commits X; the other questions on the topic are answered, so X is the only unseen one.
    Lesson B, started on the same topic and closed, never commits X (its check is generated instead)."""

    from tests.teacher_fakes import TeacherFake, clients

    first = open_lesson(tmp_path, monkeypatch)
    first.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(first)
    at_open(first)
    [(_key, held)] = commitments(first)
    for item in ("pi_eig_1", "pi_eig_2", "pi_eig_3"):
        if item != held:
            answer_check(first, item, first.clock())
    fake = TeacherFake([plan_turn])
    second = S.open_lesson(first.vault(), first.repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                           clients=clients(fake), clock=first.clock())
    for turn in (landed_turn("n1"), close_turn()):
        fake.turns = [turn]
        S.take_turn(first.vault(), first.repository, lesson_id=second["lesson_id"], action="reply",
                    payload={"text": "Go on."}, clients=clients(fake), clock=first.clock())
    targets = [item for key, item in commitments(first) if key.startswith(f"lesson:{second['lesson_id']}:")]
    assert held not in targets


# -- the lesson's own check, and a stale resume -----------------------------------------------------------------------


def test_a_lesson_open_across_its_own_checks_publication_takes_its_next_step(tmp_path, monkeypatch):
    lesson = _committed_generated(tmp_path, monkeypatch)
    lesson.run_jobs()
    check = lesson.check("n1")
    serve_today(lesson, due_clock(check))
    assert LD.SERVED in lesson.check("n1").events  # published: held as an exam item is
    next_day(lesson, 10)
    view = lesson.act("reply", {"text": "I'm back."}, turns=[{"message": "Welcome back; next, the polynomial."}])
    assert lesson.rows("SELECT closed_at, close_reason FROM lessons WHERE id = ?", (lesson.lesson_id,)) == [
        (None, None)]
    assert view["lesson_id"] == lesson.lesson_id


def test_a_resume_cards_start_after_its_lesson_closed_is_taken_back(tmp_path, shown):
    from learnloop.daily_plan import lesson_suggestion as LSS
    from learnloop.router import lesson_suggestions as LS
    from tests.teacher_fakes import TeacherFake, clients
    from tests.teacher_te1b_suggestions_helpers import _clock, _suggestion, _vault
    from tests.ux_phase1_support import set_config

    paths, repository = _vault(tmp_path, goal=False)
    set_config(paths.root, {("router_objective", "enabled"): False})
    fake = TeacherFake([plan_turn])
    opened = S.open_lesson(load_vault(paths.root), repository, entry="learning_object",
                           learning_object_ids=["lo_eigen"], clients=clients(fake), clock=_clock())
    card = _suggestion(paths, repository, _clock(days=1))
    assert card["suggestion"]["reason"] == LS.RESUME
    S.take_turn(load_vault(paths.root), repository, lesson_id=opened["lesson_id"], action="close", payload={},
                clients=clients(fake), clock=_clock(days=1, hours=1))
    with pytest.raises(LSS.SuggestionError) as refused:
        LSS.respond(load_vault(paths.root), repository, decision_id=card["decision_id"], response="accepted",
                    clock=_clock(days=1, hours=2))
    assert refused.value.code == "not_found"
    with repository.connection() as connection:
        rows = [tuple(row) for row in connection.execute(
            "SELECT response, lesson_id FROM router_suggestion_responses WHERE decision_id = ?",
            (card["decision_id"],))]
    assert rows == [("expired", None)]


def test_the_boundary_entry_points_never_fail_their_caller(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    next_day(lesson)

    def broken(*args, **kwargs):
        raise RuntimeError("no")

    monkeypatch.setattr(S, "load_state", broken)
    assert S.partial_receipts_at_open(lesson.vault(), lesson.repository, origin=OL.DESKTOP,
                                      clock=lesson.clock()) == []
    assert S.partial_receipts_at_session_end(lesson.vault(), lesson.repository, origin=OL.DESKTOP, session_id="x",
                                             ended_at=utc_now_iso(lesson.clock()), clock=lesson.clock()) == []
