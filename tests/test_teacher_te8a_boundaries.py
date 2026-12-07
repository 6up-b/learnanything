"""Teacher v2 TE8a: who writes a partial receipt and when, and what the lesson does after it (spec_teacher_v2 §8.3 D,
§7.2).

* One writer, at a desktop boundary: a step (after midnight or otherwise) writes nothing; only the desktop's origin, on
  a writable repository, writes; a boundary while the learner is still in the lesson writes a harmless receipt.
* The allocation never gives a new node an item an earlier commitment of the lesson holds; no two lessons commit one
  pending item; availability and the dry minutes leave out the items other checks wait on.
* The lesson's own published check does not end it; a resume card whose lesson closed is taken back.

Every model is a fake; no network.
"""

from __future__ import annotations

import pytest

from learnloop.clock import utc_now_iso
from learnloop.db.stores import lessons as store
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import check_turn, close_turn, landed_turn, plan_turn
from tests.teacher_te1b_suggestions_helpers import shown  # noqa: F401 - the card's draw, shown (a fixture)
from tests.teacher_te6_helpers import answer_check
from tests.teacher_te8a_helpers import (
    BEFORE, boundary, commitments, final_receipt, jobs_on_its_date, next_day, open_lesson, partials, serve_on_its_date,
)


# -- one writer, at a desktop boundary --------------------------------------------------------------------------------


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
    # A phone or other remote request (no desktop origin), at the boundary and at the writer itself.
    assert boundary(lesson, origin=None) == []
    assert S.write_partial_receipt(lesson.vault(), lesson.repository, lesson.lesson_id, boundary=OL.AT_OPEN,
                                   origin="phone", clock=lesson.clock()) is False
    # A read-only repository.
    read_only = Repository.attach(lesson.repository.sqlite_path, read_only=True)
    assert S.partial_receipts_at(lesson.vault(), read_only, boundary=OL.AT_OPEN, origin=OL.DESKTOP,
                                 clock=lesson.clock()) == []
    assert partials(lesson) == [] and commitments(lesson) == []
    assert boundary(lesson) == [lesson.lesson_id]


def test_a_receipt_while_the_learner_is_still_in_the_lesson_is_harmless(tmp_path, monkeypatch):
    """A boundary in the middle of a sitting (the learner goes on): the next receipt and the close commit only the nodes
    landed since, so each node has one commitment and readers count each check once."""

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    assert boundary(lesson, OL.AT_SESSION_START) == [lesson.lesson_id]
    lesson.act("reply", {"text": "Go on."}, turns=[landed_turn("n2")])
    assert boundary(lesson, OL.AT_NEW_DAY) == [lesson.lesson_id]
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    assert [[n["id"] for n in p["receipt"]["nodes"]] for p in partials(lesson)] == [["n1"], ["n2"]]
    keys = [key for key, _item in commitments(lesson) if ":retention:" in key]
    assert sorted(keys) == sorted(f"lesson:{lesson.lesson_id}:retention:{node}" for node in ("n1", "n2"))
    retention = [e for e in final_receipt(lesson)["delayed_checks"] if e["purpose"] == "retention"]
    assert all(e.get(store.FROM_PARTIAL) for e in retention)


def test_the_writer_fence_stops_a_boundary_at_once(tmp_path, monkeypatch):
    """Two open lessons; the fence refuses the first write: the boundary writes nothing more (the refusal is not an
    ordinary failure to log and step past)."""

    from learnloop.db import writer_fence
    from tests.teacher_fakes import TeacherFake, clients

    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    S.open_lesson(lesson.vault(), lesson.repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                  clients=clients(TeacherFake([plan_turn])), clock=lesson.clock())
    calls = []

    def refused(*args, **kwargs):
        calls.append(args[2])
        raise writer_fence.WriterFenceRefusal("upgraded")

    monkeypatch.setattr(S, "write_partial_receipt", refused)
    with pytest.raises(writer_fence.WriterFenceRefusal):
        boundary(lesson)
    assert len(calls) == 1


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
    boundary(lesson)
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
    boundary(first)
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
    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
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


# -- availability ------------------------------------------------------------------------------------------------------


def _only_item_held(tmp_path, monkeypatch, version=None):
    lesson = open_lesson(tmp_path, monkeypatch, version=version)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    if version is None:
        boundary(lesson)
    else:
        lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    [(_key, held)] = [(key, item) for key, item in commitments(lesson) if ":retention:" in key]
    for item in ("pi_eig_1", "pi_eig_2", "pi_eig_3"):
        if item != held:
            answer_check(lesson, item, lesson.clock())
    return lesson, held


def test_availability_and_the_dry_minutes_leave_out_an_item_another_check_waits_on(tmp_path, monkeypatch):
    from learnloop.daily_plan import check_inputs as CI

    lesson, held = _only_item_held(tmp_path, monkeypatch)
    vault, now = lesson.vault(), utc_now_iso(lesson.clock())
    assert CI.eligible_now(vault, lesson.repository, "lo_eigen") is False
    minutes = CI.dry_check_minutes(vault, lesson.repository, "lo_eigen", as_of=now)
    assert minutes.item_id is None and minutes.basis == CI.UNKNOWN_ITEM_ESTIMATE
    sensors = CI.check_sensors(vault, lesson.repository, "lo_eigen", purpose="retention", ordinal=0, now_iso=now,
                               trials=None)
    assert sensors["generated"] == {"would_generate": True, "priced": False}


def test_below_the_tag_availability_reads_as_before(tmp_path, monkeypatch):
    from learnloop.daily_plan import check_inputs as CI

    lesson, held = _only_item_held(tmp_path, monkeypatch, version=BEFORE)
    vault = lesson.vault()
    assert CI.eligible_now(vault, lesson.repository, "lo_eigen") is True
    sensors = CI.check_sensors(vault, lesson.repository, "lo_eigen", purpose="retention", ordinal=0,
                               now_iso=utc_now_iso(lesson.clock()), trials=None)
    assert "generated" not in sensors


def test_a_reserved_only_offer_prices_no_check_and_keeps_its_delivery_statistics(tmp_path, monkeypatch):
    """The only vault item on the topic is held by another lesson's check, and the delivery record has a past success:
    availability is false and generated checks are not priced, so the offer prices no check at all (not one at the
    historical delivery rate); the statistics stay on the record. Below the tag the record has no such field and its
    check is priced as before."""

    from types import SimpleNamespace

    from learnloop.daily_plan import check_inputs as CI
    from learnloop.daily_plan import lesson_offer as LO

    lesson, _held = _only_item_held(tmp_path, monkeypatch)
    sensors = CI.check_sensors(lesson.vault(), lesson.repository, "lo_eigen", purpose="retention", ordinal=0,
                               now_iso=utc_now_iso(lesson.clock()), trials=None)
    sensors["delivery"].update(alpha=1.0, beta=1.0)  # one historical success: a positive delivery posterior
    record = {"learning_object_id": "lo_eigen", "checks": [{**sensors, "lo": "lo_eigen", "days": 3.0}]}
    candidate = SimpleNamespace(annotations={"lesson_offer": record}, learning_object_ids=("lo_eigen",),
                                est_minutes=10.0)
    inputs = LO.action_inputs(candidate)
    assert inputs["typed_checks"] == () and inputs["checks"] == ()
    assert LO.card(candidate)["checks"][0]["delivery"]["alpha"] == 1.0
    below = {**record, "checks": [{k: v for k, v in record["checks"][0].items() if k != "generated"}]}
    priced = LO.action_inputs(SimpleNamespace(annotations={"lesson_offer": below}, learning_object_ids=("lo_eigen",),
                                              est_minutes=10.0))
    assert len(priced["typed_checks"]) == 1
