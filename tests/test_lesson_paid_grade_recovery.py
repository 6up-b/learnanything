"""A lesson check's and a lesson probe's paid grade outlive a failed recording, through the lesson's own doors.

The answer is graded (paid once) and its recording fails; the learner submits the same answer again later. The grade
the first try paid for is recorded, without a second paid call, and everything the recording dates is the retry's:
the attempt and its evidence are stamped at the retry's instant, as a first answer at that moment would be.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from learnloop.attempts import paid_results
from learnloop.clock import FrozenClock, utc_now_iso
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault

from tests.helpers import NOW
from tests.paid_result_helpers import fails_once, paid_rows
from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, clients, close_turn, plan_turn
from tests.teacher_te2_probes_helpers import T0
from tests.teacher_te2_review_fixes_helpers import _served


def _dated(repository, attempt_id):
    with repository.connection() as connection:
        created = connection.execute("SELECT created_at FROM practice_attempts WHERE id = ?",
                                     (attempt_id,)).fetchone()[0]
        evidence = {row[0] for row in connection.execute(
            "SELECT created_at FROM grading_evidence WHERE attempt_id = ?", (attempt_id,))}
    return created, evidence


def test_a_lesson_check_retried_after_its_recording_failed_records_the_paid_grade_at_the_retry(tmp_path, monkeypatch):
    paths, repository = build_teacher_vault(tmp_path / "vault", version=TAG)
    fake = TeacherFake([plan_turn, check_turn()])
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake), clock=FrozenClock(NOW))
    lesson_id = view["lesson_id"]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="reply", payload={"text": "and?"},
                clients=clients(fake), clock=FrozenClock(NOW + timedelta(minutes=1)))
    answer = {"answer": "det(A - tI) = 0", "tap": 5}
    fails_once(monkeypatch, paid_results, "published", "recording interrupted")
    with pytest.raises(RuntimeError, match="recording interrupted"):
        S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check", payload=answer,
                    clients=clients(fake), clock=FrozenClock(NOW + timedelta(minutes=2)))
    (kept,) = paid_rows(paths.sqlite_path, "lesson_check")
    assert kept["state"] == "validated"
    retry = FrozenClock(NOW + timedelta(minutes=30))
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check", payload=answer,
                clients=clients(fake), clock=retry)
    (published,) = paid_rows(paths.sqlite_path, "lesson_check")
    assert published["state"] == "published" and published["paid_id"] == kept["paid_id"]
    attempt_id = published["operation"]
    assert _dated(repository, attempt_id) == (utc_now_iso(retry), {utc_now_iso(retry)})


def test_a_lesson_probe_retried_after_its_recording_failed_records_the_paid_grade_at_the_retry(tmp_path, monkeypatch):
    lesson, probe = _served(tmp_path, version=TAG)
    fails_once(monkeypatch, paid_results, "published", "recording interrupted")
    with pytest.raises(S.LessonError) as failed:  # the lesson answers "submit again", the recording's error its cause
        lesson.act("answer_probe", {"answer": "(1, 0) by three"}, turns=[close_turn()])
    assert "recording interrupted" in str(failed.value.__cause__ or failed.value.__context__)
    (kept,) = paid_rows(lesson.paths.sqlite_path, "lesson_check")
    assert kept["state"] == "validated" and kept["operation"] == probe.attempt_id
    lesson.minute += 30  # the learner comes back later
    lesson.act("answer_probe", {"answer": "(1, 0) by three"}, turns=[close_turn()])
    retry = utc_now_iso(FrozenClock(T0 + timedelta(minutes=lesson.minute)))
    (published,) = paid_rows(lesson.paths.sqlite_path, "lesson_check")
    assert published["state"] == "published" and published["paid_id"] == kept["paid_id"]
    assert _dated(lesson.repository, probe.attempt_id) == (retry, {retry})
