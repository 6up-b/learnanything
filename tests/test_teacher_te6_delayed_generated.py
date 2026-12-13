"""Generated delayed checks: a lesson's delayed retention check, generated (mvp-0.80).

Every model is a fake (``TeacherFake`` for the teacher and the grader, ``DelayedAuthor`` for the follow-up author); no
network.
A landed node's retention check is committed as it lands, with a logged vault-or-generated draw; a generated question
is written from landing and sealed (no practice item holds it), screened against the whole lesson at its close,
published as an item only by the serving build on or after its date, burned at first serve, and missing (with its
reason) when it cannot be written or fails its screen.
"""

from __future__ import annotations

import pytest

from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import delayed_generated as DG
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import (
    KEY, QUESTION, DelayedAuthor, DelayedLesson, due_clock, force_arm, is_sealed, serve_today,
)


def _landed_lesson(tmp_path, monkeypatch, *, arm="generated", author=None):
    force_arm(monkeypatch, arm)
    lesson = DelayedLesson(tmp_path, [plan_turn], author=author)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    return lesson


def test_a_generated_check_is_committed_at_landing_written_screened_at_close_and_ready(tmp_path, monkeypatch):
    lesson = _landed_lesson(tmp_path, monkeypatch)
    check = lesson.check()
    # Committed as the node lands, with the draw and its propensity, before any question exists.
    assert check is not None and set(check.events) == {LD.COMMITTED}
    assert check.source == LD.GENERATED and check.draw["propensity"] == pytest.approx(0.5)
    assert check.draw["vault_candidate"] in {"pi_eig_1", "pi_eig_2", "pi_eig_3"}
    assert lesson.rows("SELECT kind, dedupe_key, state FROM followup_generation_jobs") == [
        ("lesson_delayed", f"lesson_delayed:{lesson.lesson_id}:n1:retention", "queued")]
    outcomes = lesson.run_jobs()
    assert [o.state for o in outcomes] == ["done"] and lesson.delayed_author.calls == 1
    # The author's target is the LO and its facets; never the lesson's transcript.
    context = lesson.delayed_author.contexts[0]
    assert "landed" not in str(context) and "Here is the map" not in str(context)
    check = lesson.check()
    item_id = check.item_id
    assert set(check.events) == {LD.COMMITTED, LD.ADMITTED} and item_id
    assert LD.state(lesson.repository, check)["state"] == LD.BEING_WRITTEN
    # Sealed from admission: no file, no identity, no state row; nothing an item reader queries holds it.
    assert is_sealed(lesson, item_id)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    check = lesson.check()
    assert LD.READY in check.events and check.commitment_id and check.due
    screen = check.events[LD.READY]["detail"]["screen"]
    assert screen["verdict"] == "passed" and screen["reveal"]["judge"] == DG.REVEAL_JUDGE
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    assert entry["source"] == "generated" and entry["state"] == LD.READY and entry["item_id"] == item_id
    assert entry["commitment_id"] == check.commitment_id and entry["draw"]["propensity"] == pytest.approx(0.5)
    # The Check once commitment targets the generated question on the date the vault path would have used.
    assert lesson.rows("SELECT created_action FROM commitments WHERE id = ?", (check.commitment_id,)) == [
        ("test_me_later",)]
    assert check.due == entry["due"]
    # Still sealed until the serving build on its date publishes it, with the follow-up workflow's identity, parked.
    assert is_sealed(lesson, item_id)
    serve_today(lesson, due_clock(check, -1))
    assert is_sealed(lesson, item_id)
    serve_today(lesson, due_clock(check))
    check = lesson.check()
    assert LD.SERVED in check.events and item_id in lesson.vault().practice_items
    assert lesson.rows("SELECT source, workflow_id FROM generated_probe_items WHERE practice_item_id = ?",
                       (item_id,)) == [("lesson_delayed", None)]
    assert not lesson.repository.practice_item_state(item_id).active


def test_a_vault_draw_commits_the_vault_item_and_records_it(tmp_path, monkeypatch):
    lesson = _landed_lesson(tmp_path, monkeypatch, arm="vault")
    assert lesson.rows("SELECT COUNT(*) FROM followup_generation_jobs") == [(0,)]
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    check = lesson.check()
    assert check.source == LD.VAULT and LD.READY in check.events
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    assert entry["item_id"] == check.item_id and entry["item_id"] in {"pi_eig_1", "pi_eig_2", "pi_eig_3"}
    assert entry["source"] == "vault" and entry["draw"]["propensity"] == pytest.approx(0.5)


def test_below_the_tag_nothing_is_drawn_and_the_receipt_is_the_predecessors(tmp_path, monkeypatch):
    from learnloop.algorithm_versions import REVISED_PROBE_READING_ALGORITHM_VERSION

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], version=REVISED_PROBE_READING_ALGORITHM_VERSION)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    assert lesson.rows("SELECT COUNT(*) FROM lesson_delayed_checks") == [(0,)]
    assert lesson.rows("SELECT COUNT(*) FROM followup_generation_jobs") == [(0,)]
    for entry in lesson.receipt_entries():
        assert "source" not in entry and "draw" not in entry and "state" not in entry
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    assert entry["item_id"] in {"pi_eig_1", "pi_eig_2", "pi_eig_3"} and entry["commitment_id"]


def test_a_question_written_after_the_close_is_screened_as_it_lands(tmp_path, monkeypatch):
    lesson = _landed_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    assert entry["state"] == LD.BEING_WRITTEN and entry["item_id"] is None and entry["due"]
    lesson.run_jobs()
    check = lesson.check()
    assert LD.READY in check.events and check.due == entry["due"]


@pytest.mark.parametrize(("shown", "answer", "gate"), [
    # The lesson's own worked example, restated (the author and the teacher reach for the same canonical case).
    ("Worked example: Find the eigenvalues of [[2,0],[0,5]] using the characteristic polynomial. They are 2 and 5.",
     {"prompt": "Find the eigenvalues of [[2,0],[0,5]] using the characteristic polynomial.",
      "key": "they are two and five"}, "restates_lesson"),
    # A fresh question whose answer the lesson already stated.
    ("Keep this one: eigenvalues solve det(A - tI) = 0.",
     {"prompt": "For a square matrix A, what equation do its eigenvalues t satisfy? State it.",
      "key": "eigenvalues solve det(A - tI) = 0"}, "answer_shown"),
])
def test_a_question_the_lesson_gave_away_is_refused_and_the_check_is_missing(tmp_path, monkeypatch, shown, answer,
                                                                            gate):
    lesson = _landed_lesson(tmp_path, monkeypatch, author=DelayedAuthor(answer))
    lesson.act("reply", {"text": "show me one"}, turns=[{"message": shown}])
    lesson.run_jobs()
    item_id = lesson.check().item_id
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.MISSING in check.events and check.events[LD.MISSING]["reason"] == gate
    assert LD.state(lesson.repository, check)["state"] == LD.MISSING
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    # Never published, even on and after its date: it stays sealed for good.
    assert is_sealed(lesson, item_id)
    serve_today(lesson, due_clock(LD.DelayedCheck(lesson.lesson_id, "n1", "retention", "lo_eigen", LD.GENERATED,
                                                  events={LD.READY: {"due": entry["due"]}}), 2))
    assert is_sealed(lesson, item_id) and LD.SERVED not in lesson.check().events
    assert entry["state"] == LD.MISSING and entry["reason"] == gate


def test_teaching_after_the_question_exists_may_not_give_its_answer_away(tmp_path, monkeypatch):
    """Once admitted, the question's key is a vault item's: the teacher's guard refuses a turn that states it, so the
    lesson cannot spoil its own delayed check after it was written."""

    lesson = _landed_lesson(tmp_path, monkeypatch)
    lesson.run_jobs()
    lesson.act("reply", {"text": "and?"}, turns=[{"message": f"By the way: {KEY}."}] * 3)
    assert KEY not in str(lesson.view)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    assert LD.READY in lesson.check().events


def test_an_empty_question_is_corrected_once_through_the_shared_contract_step(tmp_path, monkeypatch):
    author = DelayedAuthor({"prompt": "", "key": ""}, {})
    lesson = _landed_lesson(tmp_path, monkeypatch, author=author)
    lesson.run_jobs()
    assert author.calls == 2
    check = lesson.check()
    assert LD.ADMITTED in check.events
    # The correction spent the job's second physical run.
    assert lesson.rows("SELECT attempt_count FROM followup_generation_jobs") == [(2,)]


def test_a_blank_criterion_id_twice_leaves_the_check_missing_with_its_reason(tmp_path, monkeypatch):
    broken = {"criteria": [("", 2), ("names_factor", 2)]}
    author = DelayedAuthor(broken, broken)
    lesson = _landed_lesson(tmp_path, monkeypatch, author=author)
    lesson.run_jobs()
    check = lesson.check()
    assert LD.MISSING in check.events and "criteria_contract_invalid" in check.events[LD.MISSING]["reason"]
    assert author.calls == 2


def test_with_the_plan_route_down_the_job_waits_without_spending_a_run_until_the_date(tmp_path, monkeypatch):
    class Metered(DelayedAuthor):
        provider_type = "openrouter"

    lesson = _landed_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    metered = Metered()
    outcomes = lesson.run_jobs(metered)
    assert [o.state for o in outcomes] == ["parked"] and metered.calls == 0
    assert lesson.rows("SELECT state, attempt_count, last_error FROM followup_generation_jobs") == [
        ("queued", 0, "route_unavailable")]
    # Past its date: missing, with the reason it waited for.
    lesson.days = 30
    lesson.rows("UPDATE followup_generation_jobs SET not_before = NULL")
    lesson.run_jobs(metered)
    check = lesson.check()
    assert check.events[LD.MISSING]["reason"] == "route_unavailable" and metered.calls == 0
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    assert LD.state(lesson.repository, check, due=entry["due"])["state"] == LD.MISSING


def test_a_question_still_unwritten_after_its_date_reads_missing(tmp_path, monkeypatch):
    lesson = _landed_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    check = lesson.check()
    assert LD.state(lesson.repository, check, due=entry["due"], now="2026-11-06T16:00:00Z")["state"] == LD.BEING_WRITTEN
    late = LD.state(lesson.repository, check, due=entry["due"], now="2027-01-01T00:00:00Z")
    assert late["state"] == LD.MISSING and late["reason"] == LD.NOT_WRITTEN_BY_ITS_DATE


def test_the_question_never_reaches_a_brief_and_the_key_never_leaves(tmp_path, monkeypatch):
    lesson = _landed_lesson(tmp_path, monkeypatch)
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn()])
    view = lesson.look()
    assert KEY not in str(view) and QUESTION not in str(view)
    assert QUESTION not in lesson.fake.all_prompts()
