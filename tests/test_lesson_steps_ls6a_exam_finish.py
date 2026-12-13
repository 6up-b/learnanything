"""An exam answer saved at Next, on an item with a due cold retry whose answer a display showed between Next and Finish:
Finish applies each answer as an ``exam_attempt``, and submit's cold guard refuses it there, though an exam attempt
never answers a cold measurement. Ledger UX-186: whether exam attempts are exempt is undecided, so no eligibility
decision changes here."""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.attempts.attempts import AttemptValidationError
from learnloop.clock import FrozenClock
from learnloop.goals.exam_session import finish_exam, record_exam_answer
from tests.exam_session_helpers import LO_ID, _grade, _reserved_and_started
from tests.helpers import NOW


def _iso(moment):
    return moment.isoformat().replace("+00:00", "Z")


def _answered_with_a_cold_task_shown_before_finish(tmp_path):
    vault, repository, session = _reserved_and_started(tmp_path)
    session_id = session["session_id"]
    item = session["item_order"][0]
    task = repository.create_followup_task(
        kind="cold_retry", case_kind="misconception", case_ref="ep_exam", not_before=_iso(NOW - timedelta(hours=1)),
        expires_at=_iso(NOW + timedelta(days=30)), selected_item_id=item, clock=FrozenClock(NOW - timedelta(days=1)))
    for answered in session["item_order"]:
        record_exam_answer(vault, repository, session_id, answered, answer_md="An answer.", resolved_grade=_grade(4))
    # Between Next and Finish: a lesson's display shows the item's answer.
    repository.insert_reveal_event(
        {"practice_item_id": item, "learning_object_id": LO_ID, "source_kind": "tutor_answer", "amount": 1.0,
         "basis": "lesson:les_between"}, clock=FrozenClock(NOW - timedelta(minutes=5)))
    return vault, repository, session_id, item, task


def test_today_finish_raises_on_such_an_answer_every_time(tmp_path):
    vault, repository, session_id, _item, _task = _answered_with_a_cold_task_shown_before_finish(tmp_path)
    for _retry in range(2):
        with pytest.raises(AttemptValidationError, match="a cold retry must be unassisted and unprimed"):
            finish_exam(vault, repository, session_id, clock=FrozenClock(NOW))
    assert repository.exam_session(session_id)["status"] == "in_progress"


@pytest.mark.xfail(strict=True, raises=AttemptValidationError, reason=(
    "UX-186: Finish raises on an exam answer whose item has a due cold retry and whose answer a display showed between "
    "Next and Finish (submit's cold guard applies to exam attempts, which never answer a cold measurement); every "
    "retry raises until the task expires, so the sitting cannot complete. The exemption awaits the owner."))
def test_finish_applies_such_an_answer_primed_claims_no_task_and_completes_the_sitting(tmp_path):
    vault, repository, session_id, item, task = _answered_with_a_cold_task_shown_before_finish(tmp_path)
    finish_exam(vault, repository, session_id, clock=FrozenClock(NOW))
    assert repository.exam_session(session_id)["status"] == "completed"
    answer = next(answer for answer in repository.exam_answers(session_id) if answer["practice_item_id"] == item)
    assert repository.fetch_practice_attempt(answer["attempt_id"])["primed"]
    assert repository.followup_task(task["id"])["consumed_attempt_id"] is None
