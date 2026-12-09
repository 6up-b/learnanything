"""The record of cold submissions and the boundary debts, at the edges: a successful check before the application never
stands for it; a resend is compared with what its first admission saw; a delayed check's overlap comes from its own
exposure rule; a failed receipt keeps its debt; a view never waits behind an admission; a failed disposition write
keeps the refusal; only live entry points record, and a submission not cold at its door never gains an admission; a
lock that cannot be opened proves nothing. Fakes only."""

from __future__ import annotations

import json
import pickle
import signal
import threading

import pytest

from learnloop.attempts import attempts as A
from learnloop.attempts import cold_outcomes as CO
from learnloop.attempts.attempts import AttemptDraft, AttemptValidationError, SelfGradeInput
from learnloop.db.stores import cold_submissions
from learnloop.teacher import boundary_debts as BD
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.teacher import step_lock as SL
from learnloop.teacher import cold_report
from tests.lesson_steps_ls2_helpers import wait_for_file
from tests.lesson_steps_ls6a_helpers import (
    WAIT, admissions, boundary, cold_item, debts, dispositions, partial_rows, start_child, submit,
)
from tests.teacher_fakes import landed_turn
from tests.teacher_te8a_helpers import open_lesson

GRADE = SelfGradeInput(criterion_points={"correctness": 4}, confidence=4)


def _draft(env, answer="U, Sigma and V transpose.", submission="sub_1"):
    return AttemptDraft(practice_item_id=env.item, learner_answer_md=answer, submission_id=submission,
                        entry_surface="desktop_practice")


def _reveal(env, *, item=None, basis="tutor_answer", amount=1.0, learning_object=None):
    return env.repository.insert_reveal_event(
        {"practice_item_id": item or env.item, "learning_object_id": learning_object or env.lo,
         "source_kind": "tutor_answer", "amount": amount, "basis": basis})


def _at_grade(monkeypatch, *actions):
    """Run each action in turn, one per grade computed (the self-grade's, after its door's successful check)."""

    real = A.calculate_rubric_score
    pending = list(actions)

    def grading(*args, **kwargs):
        if pending:
            pending.pop(0)()
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "calculate_rubric_score", grading)


def _raise(error):
    def act():
        raise error
    return act


# -- a successful check before the application never stands for it -----------------------------------------------------


def test_exposure_after_the_fallbacks_successful_check_is_the_refusal_at_application(tmp_path, monkeypatch):
    """The agent door admits, its grader unavailable; the self-grade door checks successfully; a lesson's display then
    commits before the application, which refuses: that refusal is the disposition, with its rows and its words."""

    env = cold_item(tmp_path)
    _at_grade(monkeypatch, lambda: _reveal(env, basis="lesson:les_after_check"))
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _draft(env))
    assert str(refused.value) == CO.LATE_LESSON_REFUSAL
    [disposition] = dispositions(env.repository)
    assert disposition["disposition"] == CO.REFUSED_AT_APPLICATION and disposition["late_decisive"] == 1
    assert len(json.loads(disposition["late_reveal_ids_json"])) == 1


# -- a resend is compared with what its first admission saw -------------------------------------------------------------


def test_a_resend_refused_at_its_door_resolves_the_admitted_submission(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    _at_grade(monkeypatch, _raise(RuntimeError("the grade could not be computed")))
    with pytest.raises(RuntimeError):
        submit(env, _draft(env))
    shown = _reveal(env, basis="lesson:les_between")  # a display between the crash and the resend
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _draft(env))
    assert refused.value.stage == "door" and str(refused.value) == CO.LATE_LESSON_REFUSAL
    [admission] = admissions(env.repository)
    assert admission["decision"] == CO.ADMITTED and json.loads(admission["seen_reveal_ids_json"]) == []
    [disposition] = dispositions(env.repository)
    assert (disposition["admission_id"], disposition["disposition"]) == (admission["id"], CO.REFUSED_ON_RESEND)
    assert json.loads(disposition["late_reveal_ids_json"]) == [shown] and disposition["late_decisive"] == 1


def test_a_resend_that_proceeds_is_measured_against_the_first_admissions_rows(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    _at_grade(monkeypatch, _raise(RuntimeError("the grade could not be computed")))
    with pytest.raises(RuntimeError):
        submit(env, _draft(env))
    small = _reveal(env, basis="lesson:les_small", amount=0.01)  # counted, not priming
    result = submit(env, _draft(env))
    [admission] = admissions(env.repository)
    assert small not in json.loads(admission["seen_reveal_ids_json"])
    [disposition] = dispositions(env.repository)
    assert disposition["attempt_id"] == result.attempt_id
    assert json.loads(disposition["late_reveal_ids_json"]) == [small] and disposition["late_decisive"] == 0


# -- a delayed check's overlap comes from its own rule ------------------------------------------------------------------


def _published_delayed_check(tmp_path, monkeypatch):
    """A generated check published by the serving build on its date (screened by its job), with no lesson display
    after its publication: cold at its door."""

    from learnloop.scheduling import lesson_delayed as LD
    from tests.teacher_te8a_helpers import jobs_on_its_date, serve_on_its_date

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    assert LD.SERVED in check.events
    return lesson, check


def test_a_delayed_checks_overlap_is_read_learning_object_wide_and_counted_decisive(tmp_path, monkeypatch):
    """A reveal on a sibling item of the check's learning object, committed while the answer is graded: the check's own
    rule counts it, so it is the late row, and the report counts the submission decisive."""

    from types import SimpleNamespace

    lesson, check = _published_delayed_check(tmp_path, monkeypatch)
    vault = lesson.vault()
    item = vault.practice_items[check.item_id]
    sibling = next(other for other in vault.practice_items.values()
                   if other.learning_object_id == item.learning_object_id and other.id != item.id)
    env = SimpleNamespace(vault=vault, repository=lesson.repository, item=item.id, lo=item.learning_object_id)
    criteria = vault.rubric_for_item(item).criteria
    row: list[str] = []

    from learnloop.ai.runtime import AIRuntimeReport
    from learnloop.attempts.ai_contracts import CriterionEvidence, GradingProposal
    from tests.structured_ai import JointGraderAlsoBlind, StructuredClientFake

    class SiblingShownWhileGrading(JointGraderAlsoBlind, StructuredClientFake):
        provider_name, provider_type, model = "deepseek_flash", "openai_chat", "deepseek-v4-flash"

        def run_grading_proposal(self, context):
            if not row:
                row.append(_reveal(env, item=sibling.id, basis="lesson:les_sibling"))
            return GradingProposal(
                attempt_id=context.attempt_id, practice_item_id=context.practice_item_id,
                rubric_score=int(sum(c.points for c in criteria)), grader_confidence=0.9,
                criterion_evidence=[CriterionEvidence(criterion_id=c.id, points_awarded=c.points, evidence="Fine.")
                                    for c in criteria])

    A.complete_attempt_with_ai_fallback(
        vault, lesson.repository, AttemptDraft(practice_item_id=item.id, learner_answer_md="Stretched by four.",
                                               submission_id="sub_delayed", entry_surface="desktop_practice"),
        GRADE, runtime=AIRuntimeReport(status="ready", active_provider="deepseek_flash", provider_type="openai_chat",
                                       model="deepseek-v4-flash"), ai_client=SiblingShownWhileGrading())
    [admission] = admissions(lesson.repository)
    assert admission["measurement_key"].startswith("lesson_delayed:") and admission["door_exposed"] == 0
    [disposition] = dispositions(lesson.repository)
    assert json.loads(disposition["late_reveal_ids_json"]) == row and disposition["late_decisive"] == 1
    [month] = cold_report.report(lesson.repository)["months"].values()
    assert month["late_decisive"] == 1 and month["with_late_rows"] == 1


# -- a failed receipt keeps its debt ------------------------------------------------------------------------------------


@pytest.fixture
def lesson(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    return lesson


def test_a_receipt_that_fails_after_the_claim_leaves_the_debt_outstanding(lesson):
    BD.record(lesson.repository, boundary=OL.AT_OPEN, origin=OL.DESKTOP, clock=lesson.clock())

    def broken(*args, **kwargs):
        raise RuntimeError("the receipt could not be written")

    failing = BD.Receipts(owed=S.PARTIAL_RECEIPTS.owed, write=S.PARTIAL_RECEIPTS.write, write_in_transaction=broken)
    with pytest.raises(RuntimeError):
        BD.drain(lesson.vault(), lesson.repository, by=BD.BY_WAITER, receipts=failing, clock=lesson.clock())
    [debt] = debts(lesson.repository)
    assert debt["drained_at"] is None and partial_rows(lesson.repository, lesson.lesson_id) == []
    assert BD.drain(lesson.vault(), lesson.repository, by=BD.BY_BOUNDARY, receipts=S.PARTIAL_RECEIPTS,
                    clock=lesson.clock()) == [lesson.lesson_id]


def test_a_process_killed_inside_the_drains_transaction_leaves_the_debt_and_writes_no_receipt(lesson, tmp_path):
    BD.record(lesson.repository, boundary=OL.AT_OPEN, origin=OL.DESKTOP, clock=lesson.clock())
    marker = tmp_path / "inside"
    child = start_child("drain_and_die", db=str(lesson.repository.sqlite_path), root=str(lesson.paths.root),
                        marker=str(marker), at=lesson.clock().now().isoformat())
    wait_for_file(marker, child)
    child.send_signal(signal.SIGKILL)
    child.communicate(timeout=WAIT)
    [debt] = debts(lesson.repository)
    assert debt["drained_at"] is None and partial_rows(lesson.repository, lesson.lesson_id) == []


# -- a view never waits behind an admission -----------------------------------------------------------------------------


def test_a_view_falls_back_to_the_read_only_view_at_once_while_the_admission_is_held(lesson, monkeypatch):
    holding, release = threading.Event(), threading.Event()

    def hold() -> None:
        with SL.admission(lesson.repository, wait_s=0) as held:
            assert held
            holding.set()
            release.wait(WAIT)

    holder = threading.Thread(target=hold)
    holder.start()
    assert holding.wait(WAIT)
    recovered: list[bool] = []
    real = S.recover
    monkeypatch.setattr(S, "recover", lambda *a, **k: recovered.append(True) or real(*a, **k))
    waits: list = []
    real_admission = SL.admission
    monkeypatch.setattr(SL, "admission", lambda repository, **k: waits.append(k.get("wait_s")) or
                        real_admission(repository, **k))
    try:
        S.view_lesson(lesson.vault(), lesson.repository, lesson.lesson_id, clock=lesson.clock())
        with pytest.raises(SL.LessonBusy):
            SL.acquire_admitted(lesson.repository, wait_s=0, kind="lesson.turn")
    finally:
        release.set()
        holder.join(WAIT)
    assert recovered == [] and waits == [0, 0]  # the read-only view: no recovery, and no wait of its own


# -- a failed disposition write keeps the refusal -----------------------------------------------------------------------


def test_a_disposition_that_cannot_be_written_never_replaces_the_refusal(tmp_path, monkeypatch, caplog):
    env = cold_item(tmp_path)
    _at_grade(monkeypatch, lambda: _reveal(env, basis="lesson:les_late"))

    def busy(*args, **kwargs):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(cold_submissions, "insert_disposition", busy)
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _draft(env, answer="Unmistakable words."))
    assert str(refused.value) == CO.LATE_LESSON_REFUSAL
    assert len(admissions(env.repository)) == 1 and dispositions(env.repository) == []  # unresolved
    assert "Unmistakable words." not in caplog.text


# -- only live entry points record; the first decision is latched -------------------------------------------------------


def test_a_shared_grading_function_outside_a_live_entry_point_records_nothing(tmp_path):
    """An observation import or a rung-variant self-report reaches the self-graded door directly."""

    env = cold_item(tmp_path)
    A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    assert admissions(env.repository) == [] and dispositions(env.repository) == []


def test_a_submission_not_cold_at_its_door_gains_no_admission_when_a_task_falls_due_while_it_is_graded(tmp_path,
                                                                                                       monkeypatch):
    env = cold_item(tmp_path)
    with env.repository.atomic(), env.repository.connection() as connection:
        connection.execute("UPDATE followup_tasks SET not_before = '2999-01-01T00:00:00Z' WHERE id = ?",
                           (env.task["id"],))

    def falls_due():
        with env.repository.atomic(), env.repository.connection() as connection:
            connection.execute("UPDATE followup_tasks SET not_before = '2000-01-01T00:00:00Z' WHERE id = ?",
                               (env.task["id"],))

    # After the live door's first decision and before the nested self-grade door's own (which runs after grading
    # began, on an agent door).
    real = A.held_item
    pending = [falls_due]

    def between(*args, **kwargs):
        if pending:
            pending.pop()()
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "held_item", between)
    submit(env, _draft(env, answer="Words."))
    assert admissions(env.repository) == []


# -- a lock that cannot be opened proves nothing ------------------------------------------------------------------------


def test_a_boundary_whose_lock_cannot_be_opened_keeps_a_debt_and_writes_no_receipt(lesson, monkeypatch):
    def unavailable(*args, **kwargs):
        raise SL.StepLockUnavailable(SL.UNAVAILABLE_MESSAGE)

    monkeypatch.setattr(SL, "acquire", unavailable)
    assert boundary(lesson, OL.AT_OPEN) == []
    [debt] = debts(lesson.repository)
    assert debt["drained_at"] is None and partial_rows(lesson.repository, lesson.lesson_id) == []


def test_the_screen_job_waits_when_the_lock_cannot_be_opened(tmp_path, monkeypatch):
    from learnloop.scheduling import lesson_delayed as LD
    from tests.teacher_te8a_helpers import jobs_on_its_date, serve_on_its_date

    lesson = open_lesson(tmp_path, monkeypatch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    serve_on_its_date(lesson)

    def unavailable(*args, **kwargs):
        raise SL.StepLockUnavailable(SL.UNAVAILABLE_MESSAGE)

    monkeypatch.setattr(SL, "acquire", unavailable)
    assert [outcome.state for outcome in jobs_on_its_date(lesson, hours=1)] == ["parked"]
    assert LD.READY not in lesson.check("n1").events


# -- the rest ---------------------------------------------------------------------------------------------------------


def test_a_refusal_survives_pickling(tmp_path):
    env = cold_item(tmp_path)
    _reveal(env)
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _draft(env))
    copy = pickle.loads(pickle.dumps(refused.value))
    assert isinstance(copy, AttemptValidationError) and str(copy) == str(refused.value)
    assert (copy.stage, copy.decision) == (refused.value.stage, refused.value.decision)


def test_a_regrade_writes_nothing(tmp_path):
    from learnloop.clock import FrozenClock
    from learnloop.attempts.regrade import regrade_attempt
    from tests.regrade_contract_replay_helpers import PointsGrader, ReadyRuntime

    env = cold_item(tmp_path)
    result = submit(env, _draft(env))
    before = (admissions(env.repository), dispositions(env.repository))
    from datetime import UTC, datetime

    regrade_attempt(env.vault, env.repository, env.repository.fetch_practice_attempt(result.attempt_id),
                    runtime=ReadyRuntime(), client=PointsGrader({"correctness": 1}), grading_source="ai",
                    clock=FrozenClock(datetime.now(UTC)))
    assert (admissions(env.repository), dispositions(env.repository)) == before


# -- the two counters of exposure from an unopened lesson reply ---------------------------------------------------------


def _expire_task(env):
    with env.repository.atomic(), env.repository.connection() as connection:
        connection.execute("UPDATE followup_tasks SET status = 'expired' WHERE id = ?", (env.task["id"],))


def test_the_report_counts_an_attempt_primed_by_an_unopened_lesson_reply(tmp_path):
    env = cold_item(tmp_path)
    _expire_task(env)
    _reveal(env, basis="lesson:les_unread")
    result = submit(env, _draft(env))
    assert env.repository.fetch_practice_attempt(result.attempt_id)["primed"]
    [month] = cold_report.report(env.repository)["months"].values()
    assert month["primed_by_an_unopened_lesson_reply"] == 1 and month["lessons"]["primed"] == ["les_unread"]


def test_an_attempt_primed_by_another_display_is_not_counted_as_a_lesson_replys(tmp_path):
    env = cold_item(tmp_path)
    _expire_task(env)
    _reveal(env, basis="tutor_answer")
    submit(env, _draft(env))
    assert all(month["primed_by_an_unopened_lesson_reply"] == 0
               for month in cold_report.report(env.repository)["months"].values())


def test_the_report_counts_a_cold_check_withdrawn_on_an_unopened_lesson_reply_before_any_attempt(tmp_path):
    from learnloop import serve_eligibility
    from learnloop.diagnosis.remediation import withdraw_cold_measurement

    env = cold_item(tmp_path)
    row = _reveal(env, basis="lesson:les_unread")
    withdraw_cold_measurement(env.vault, env.repository, env.task["id"], reason=serve_eligibility.COLD_CHECK_ANSWER_SHOWN,
                              reveal_event_ids=[row])
    [month] = cold_report.report(env.repository)["months"].values()
    assert month["checks_ended_by_an_unopened_lesson_reply"] == 1
    assert month["lessons"]["checks_ended"] == ["les_unread"]


def test_a_foreground_interval_after_the_reply_and_before_the_moment_means_opened():
    row = {"basis": "lesson:les_x", "created_at": "2026-12-09T10:00:00Z"}
    after = {"les_x": [("2026-12-09T10:01:00Z", "2026-12-09T10:05:00+00:00")]}
    before = {"les_x": [("2026-12-09T09:00:00Z", "2026-12-09T09:59:00Z")]}
    later = {"les_x": [("2026-12-09T11:00:00Z", "2026-12-09T11:05:00Z")]}
    assert cold_report._unopened(row, "2026-12-09T10:30:00Z", after) is None
    assert cold_report._unopened(row, "2026-12-09T10:30:00Z", before) == "les_x"
    assert cold_report._unopened(row, "2026-12-09T10:30:00Z", later) == "les_x"  # opened only after the moment
    assert cold_report._unopened({**row, "basis": "tutor_answer"}, "2026-12-09T10:30:00Z", {}) is None
