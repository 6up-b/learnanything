"""The record of each cold submission: an admission at the door before grading (with the reveal rows its decision saw)
and one disposition (the attempt recorded, in its transaction; or the refusal at application, written after the
rollback, with the rows committed meanwhile and whether they decided it). No eligibility decision changes. Fakes only."""

from __future__ import annotations

import json
import signal

import pytest

from learnloop.attempts import attempts as A
from learnloop.attempts import cold_outcomes as CO
from learnloop.attempts.attempts import AttemptDraft, AttemptValidationError, SelfGradeInput
from tests.lesson_steps_ls2_helpers import wait_for_file
from tests.lesson_steps_ls6a_helpers import WAIT, admissions, child_result, cold_item, dispositions, start_child

GRADE = SelfGradeInput(criterion_points={"correctness": 4}, confidence=4)


def _draft(env, answer="U, Sigma and V transpose.", submission="sub_1"):
    return AttemptDraft(practice_item_id=env.item, learner_answer_md=answer, submission_id=submission,
                        entry_surface="desktop_practice")


def _reveal(env, *, item=None, basis="tutor_answer", amount=1.0):
    return env.repository.insert_reveal_event(
        {"practice_item_id": item or env.item, "learning_object_id": env.lo, "source_kind": "tutor_answer",
         "amount": amount, "basis": basis})


def _during_grading(monkeypatch, action):
    """Run ``action`` once between the door's decision and the attempt's application (as the grade is computed)."""

    real = A.calculate_rubric_score
    done: list[bool] = []

    def grading(*args, **kwargs):
        if not done:
            done.append(True)
            action()
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "calculate_rubric_score", grading)


def test_a_cold_submission_is_admitted_before_grading_with_the_rows_its_decision_saw(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    seen = _reveal(env, item="pi_other", basis="tutor_answer", amount=0.01)  # on its learning object, not priming
    at_grading: list = []
    _during_grading(monkeypatch, lambda: at_grading.append(admissions(env.repository)))
    result = A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    [[admitted]] = at_grading  # written before grading began
    assert admitted["decision"] == CO.ADMITTED and admitted["measurement_key"] == f"followup_task:{env.task['id']}"
    assert admitted["door"] == "desktop_practice" and admitted["submission_id"] == "sub_1"
    assert seen in json.loads(admitted["seen_reveal_ids_json"])
    [disposition] = dispositions(env.repository)
    assert disposition["admission_id"] == admitted["id"]
    assert (disposition["disposition"], disposition["attempt_id"]) == (CO.ATTEMPT_RECORDED, result.attempt_id)
    assert json.loads(disposition["late_reveal_ids_json"]) == [] and disposition["late_decisive"] == 0


def test_a_refusal_before_grading_writes_a_refused_admission_and_no_disposition(tmp_path):
    env = cold_item(tmp_path)
    shown = _reveal(env)
    with pytest.raises(A.EligibilityRefused) as refused:
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    assert refused.value.stage == "door" and "shown" in str(refused.value)  # today's words, unchanged
    [admission] = admissions(env.repository)
    assert admission["decision"] == CO.REFUSED_BEFORE_GRADING and admission["refusal_reason"] == "cold_check_primed"
    assert shown in json.loads(admission["seen_reveal_ids_json"])
    assert dispositions(env.repository) == []


def test_a_fault_that_rolls_the_attempt_back_leaves_no_disposition(tmp_path, monkeypatch):
    env = cold_item(tmp_path)

    from learnloop.goals import certification_cold_probe

    def broken(*args, **kwargs):
        raise RuntimeError("a fault after the disposition's write, inside the attempt's transaction")

    monkeypatch.setattr(certification_cold_probe, "record_certification_cold_probe_attempt", broken)
    with pytest.raises(RuntimeError):
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    with env.repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM practice_attempts").fetchone()[0] == 0
    assert len(admissions(env.repository)) == 1 and dispositions(env.repository) == []


def test_a_lesson_display_committed_while_the_answer_is_graded_is_a_refusal_at_application_recorded_after_the_rollback(
        tmp_path, monkeypatch):
    """The display commits in another process between the door's decision and the application."""

    env = cold_item(tmp_path)

    def another_process_displays():
        child = start_child("reveal", db=str(env.repository.sqlite_path), item=env.item, lo=env.lo,
                            basis="lesson:les_late")
        assert child_result(child) is True

    _during_grading(monkeypatch, another_process_displays)
    with pytest.raises(A.EligibilityRefused) as refused:
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    assert refused.value.stage == "application"
    assert str(refused.value) == CO.LATE_LESSON_REFUSAL and "shown" not in str(refused.value)
    with env.repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM practice_attempts").fetchone()[0] == 0
        late = [row[0] for row in connection.execute("SELECT id FROM reveal_events WHERE basis = 'lesson:les_late'")]
    [admission] = admissions(env.repository)
    [disposition] = dispositions(env.repository)
    assert disposition["admission_id"] == admission["id"]
    assert disposition["disposition"] == CO.REFUSED_AT_APPLICATION and disposition["attempt_id"] is None
    assert disposition["refusal_reason"] == "cold_check_primed"
    assert json.loads(disposition["late_reveal_ids_json"]) == late and disposition["late_decisive"] == 1


def test_a_late_refusal_by_a_display_that_is_not_a_lesson_keeps_todays_words(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    _during_grading(monkeypatch, lambda: _reveal(env, basis="tutor_answer"))
    with pytest.raises(AttemptValidationError) as refused:
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    assert str(refused.value).startswith("a cold retry must be unassisted and unprimed")
    assert dispositions(env.repository)[0]["late_decisive"] == 1


def test_a_resend_adds_no_admission_and_changed_words_are_a_new_one(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    failures = [RuntimeError("the grade could not be computed")] * 2
    real = A.calculate_rubric_score

    def flaky(*args, **kwargs):
        if failures:
            raise failures.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "calculate_rubric_score", flaky)
    for answer in ("first words", "other words"):
        with pytest.raises(RuntimeError):
            A.complete_self_graded_attempt(env.vault, env.repository, _draft(env, answer), GRADE)
    first, second = admissions(env.repository)
    assert first["payload_hash"] != second["payload_hash"] and dispositions(env.repository) == []
    result = A.complete_self_graded_attempt(env.vault, env.repository, _draft(env, "first words"), GRADE)
    assert len(admissions(env.repository)) == 2
    [disposition] = dispositions(env.repository)
    assert disposition["admission_id"] == first["id"] and disposition["attempt_id"] == result.attempt_id


def test_a_process_killed_between_admission_and_decision_leaves_an_unresolved_admission_a_resend_resolves(tmp_path):
    env = cold_item(tmp_path)
    marker = tmp_path / "grading"
    child = start_child("submit_and_hang", db=str(env.repository.sqlite_path), root=str(env.paths.root),
                        item=env.item, answer="U, Sigma and V transpose.", submission="sub_1", marker=str(marker))
    wait_for_file(marker, child)
    child.send_signal(signal.SIGKILL)
    child.communicate(timeout=WAIT)
    [admission] = admissions(env.repository)
    assert dispositions(env.repository) == []
    [month] = CO.report(env.repository)["months"].values()
    assert month["admitted"] == 1 and month["unresolved"] == 1
    result = A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    assert [row["id"] for row in admissions(env.repository)] == [admission["id"]]
    assert dispositions(env.repository)[0]["attempt_id"] == result.attempt_id
    [month] = CO.report(env.repository)["months"].values()
    assert month["unresolved"] == 0 and month["attempt_recorded"] == 1


def test_the_preflight_replay_and_a_rebuild_write_nothing(tmp_path):
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state

    env = cold_item(tmp_path)
    A.validate_attempt_draft(env.vault, env.repository, _draft(env))
    A.plan_grading_calls(env.vault, env.repository, _draft(env))
    assert admissions(env.repository) == []
    A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    before = (admissions(env.repository), dispositions(env.repository))
    rebuild_all_derived_state(env.vault, env.repository)
    assert (admissions(env.repository), dispositions(env.repository)) == before


def test_the_report_counts_each_disposition_over_admitted_cold_submissions(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    # Unresolved: the grade failed (no decision followed).
    monkeypatch.setattr(A, "calculate_rubric_score", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    with pytest.raises(RuntimeError):
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env, "words a", "sub_a"), GRADE)
    monkeypatch.undo()
    # Refused at application: a lesson display committed while it was graded.
    _during_grading(monkeypatch, lambda: _reveal(env, basis="lesson:les_r"))
    with pytest.raises(AttemptValidationError):
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env, "words b", "sub_b"), GRADE)
    monkeypatch.undo()
    # Refused before grading: that display is seen now.
    with pytest.raises(AttemptValidationError):
        A.complete_self_graded_attempt(env.vault, env.repository, _draft(env, "words c", "sub_c"), GRADE)
    [month] = CO.report(env.repository)["months"].values()
    assert month["admitted"] == 2 and month["unresolved"] == 1 and month["refused_at_application"] == 1
    assert month["attempt_recorded"] == 0 and month["with_late_rows"] == 1 and month["late_decisive"] == 1
    assert month["refused_before_grading_with_lesson_rows"] == 1
    assert month["lessons"] == {"late": ["les_r"], "decisive": ["les_r"], "refused_before_grading": ["les_r"]}


def test_a_door_outside_the_record_and_answers_off_a_cold_measurement_write_nothing(tmp_path):
    """An item with no cold measurement due: an ordinary submission, no admission."""

    env = cold_item(tmp_path)
    with env.repository.atomic(), env.repository.connection() as connection:
        connection.execute("UPDATE followup_tasks SET status = 'expired' WHERE id = ?", (env.task["id"],))
    A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    assert admissions(env.repository) == [] and dispositions(env.repository) == []


def test_the_agent_doors_fallback_meets_the_same_refusal_and_writes_no_second_disposition(tmp_path):
    """The grader's answer arrives after a lesson display committed: the application refuses; the door's self-grade
    fallback meets the same refusal at its own decision. One admission, one disposition (the first refusal), and the
    learner reads the late refusal's words."""

    from learnloop.ai.runtime import AIRuntimeReport
    from learnloop.attempts.ai_contracts import CriterionEvidence, GradingProposal
    from tests.structured_ai import JointGraderAlsoBlind, StructuredClientFake

    env = cold_item(tmp_path)

    class DisplayWhileGrading(JointGraderAlsoBlind, StructuredClientFake):
        provider_name, provider_type, model = "deepseek_flash", "openai_chat", "deepseek-v4-flash"

        def run_grading_proposal(self, context):
            _reveal(env, basis="lesson:les_during")
            return GradingProposal(attempt_id=context.attempt_id, practice_item_id=context.practice_item_id,
                                   rubric_score=4, grader_confidence=0.9, criterion_evidence=[
                                       CriterionEvidence(criterion_id="correctness", points_awarded=4,
                                                         evidence="Correct.")])

    runtime = AIRuntimeReport(status="ready", active_provider="deepseek_flash", provider_type="openai_chat",
                              model="deepseek-v4-flash")
    with pytest.raises(AttemptValidationError) as refused:
        A.complete_attempt_with_ai_fallback(env.vault, env.repository, _draft(env), GRADE, runtime=runtime,
                                            ai_client=DisplayWhileGrading())
    assert str(refused.value) == CO.LATE_LESSON_REFUSAL
    [admission] = admissions(env.repository)
    [disposition] = dispositions(env.repository)
    assert disposition["admission_id"] == admission["id"] and disposition["disposition"] == CO.REFUSED_AT_APPLICATION
    assert disposition["late_decisive"] == 1


def test_the_teacher_report_carries_the_counters(tmp_path):
    from learnloop.teacher.report import lesson_report

    env = cold_item(tmp_path)
    A.complete_self_graded_attempt(env.vault, env.repository, _draft(env), GRADE)
    out = lesson_report(env.vault, env.repository)
    [month] = out["cold_submissions"].values()
    assert month["admitted"] == 1 and month["attempt_recorded"] == 1
    assert any(line.startswith("cold submissions ") for line in out["lines"])
