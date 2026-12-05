"""A teach-back grade outlives a failed recording at the capture tag, at both of its grading doors.

The finish of one conversation is one operation (its conversation id, stable across finishes); what is graded (the
transcript, the asked criteria's texts and points, the rubric) is in the request's hash. Its validated grade is kept
before the attempt is recorded, so the conversation's retried finish with an unchanged request records that grade
under the same attempt and run instead of paying again (timed and dated by the retry, as any finish). A regrade of
the teach-back attempt goes through the vault door (no blind record, never diagnosed) and is kept the same way under
the attempt's grading epoch. Below the tag nothing is kept, as before.
"""

from __future__ import annotations

import pytest

from learnloop.attempts.ai_contracts import GradingProposal
from learnloop.clock import FrozenClock
from learnloop.tutor.ai_contracts import TeachBackQuestion
from learnloop.tutor.teach_back import begin_teach_back, finish_teach_back, next_question, record_answer
from tests.helpers import NOW
from tests.split_live_helpers import ReadyRuntime
from tests.structured_ai import JointGraderAlsoBlind, StructuredClientFake
from tests.paid_result_helpers import edit_criterion, paid_rows
from tests.teach_back_helpers import TEACH_ITEM_ID, _setup


class TeachBackGrader(JointGraderAlsoBlind, StructuredClientFake):
    """Canned naive-student questions and full-points grades; counts its grading calls."""

    provider_name = "fake_teach_back"
    provider_type = "fake"
    model = "fake-model"

    def __init__(self):
        self.grades = 0

    def run_teach_back_question(self, context) -> TeachBackQuestion:
        return TeachBackQuestion(question_md=f"Wait, what about {context.criterion_id}?")

    def run_grading_proposal(self, context) -> GradingProposal:
        self.grades += 1
        criteria = context.rubric["criteria"]
        return GradingProposal.model_validate({
            "attempt_id": context.attempt_id, "practice_item_id": context.practice_item_id,
            "rubric_score": max(0, min(4, int(round(sum(float(row["points"]) for row in criteria))))),
            "criterion_evidence": [{"criterion_id": row["id"], "points_awarded": float(row["points"]),
                                    "evidence": f"Covers {row['id']}."} for row in criteria],
            "fatal_errors": [], "error_attributions": [], "grader_confidence": 0.9,
        })


def _fails_once(monkeypatch, module, name):
    original = getattr(module, name)
    state = {"left": 1}

    def failing(*args, **kwargs):
        if state["left"]:
            state["left"] -= 1
            raise RuntimeError("recording interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(module, name, failing)


def _conversation(tmp_path):
    _root, vault, repository = _setup(tmp_path)
    client = TeachBackGrader()
    state = begin_teach_back(vault, repository, vault.practice_items[TEACH_ITEM_ID],
                             opening_md="SVD factors any matrix into rotate, scale, rotate.", clock=FrozenClock(NOW))
    for answer in ("It rotates first.", "Then it scales."):
        state, question = next_question(vault, state, client)
        assert question is not None
        record_answer(state, answer)
    return vault, repository, client, state


def _attempts(repository) -> int:
    with repository.connection() as connection:
        return connection.execute("SELECT count(*) FROM practice_attempts").fetchone()[0]


def test_a_retried_teach_back_finish_records_the_grade_its_first_finish_paid_for_at_its_own_moment(
        tmp_path, monkeypatch):
    from datetime import timedelta

    from learnloop.ai.input_capture import enabled
    from learnloop.clock import utc_now_iso
    from learnloop.tutor import teach_back

    vault, repository, client, state = _conversation(tmp_path)
    assert enabled(vault)
    _fails_once(monkeypatch, teach_back, "apply_attempt")
    with pytest.raises(RuntimeError, match="recording interrupted"):
        finish_teach_back(vault, repository, state, client, conversation_id="conv-1", latency_seconds=30,
                          clock=FrozenClock(NOW))
    assert client.grades == 1 and _attempts(repository) == 0
    later = FrozenClock(NOW + timedelta(minutes=5))
    result = finish_teach_back(vault, repository, state, client, conversation_id="conv-1", latency_seconds=45,
                               clock=later)
    assert client.grades == 1 and _attempts(repository) == 1
    row = repository.fetch_practice_attempt(result.attempt.attempt_id)
    # The retry's own timing and instant, as a first finish at that moment would record them.
    assert row["attempt_type"] == "teach_back" and row["latency_seconds"] == 45
    assert row["created_at"] == utc_now_iso(later)
    assert [stored["state"] for stored in paid_rows(repository.sqlite_path, "teach_back_finish")] == ["published"]


def test_a_teach_back_finish_retried_after_its_criteria_text_changed_never_records_the_old_grade(
        tmp_path, monkeypatch):
    """The same criterion ids and points, other text: another request. The old grade is not recorded; the new one
    is paid for once and kept, so a second failed recording recovers it without a third payment."""

    from learnloop.tutor import teach_back
    from learnloop.vault.loader import load_vault

    vault, repository, client, state = _conversation(tmp_path)
    _fails_once(monkeypatch, teach_back, "apply_attempt")
    with pytest.raises(RuntimeError, match="recording interrupted"):
        finish_teach_back(vault, repository, state, client, conversation_id="conv-3", clock=FrozenClock(NOW))
    for old in ("States what U, Sigma, V are.", "Explains the rotate-scale-rotate geometry.",
                "Explains what is and is not unique."):
        edit_criterion(vault.root, TEACH_ITEM_ID, old, old[:-1] + ", with an example.")
    vault = load_vault(vault.root)
    _fails_once(monkeypatch, teach_back, "apply_attempt")
    with pytest.raises(RuntimeError, match="recording interrupted"):
        finish_teach_back(vault, repository, state, client, conversation_id="conv-3", clock=FrozenClock(NOW))
    assert client.grades == 2
    old_row, new_row = paid_rows(repository.sqlite_path, "teach_back_finish")
    assert (old_row["state"], new_row["state"]) == ("superseded", "validated")
    result = finish_teach_back(vault, repository, state, client, conversation_id="conv-3", clock=FrozenClock(NOW))
    assert client.grades == 2 and _attempts(repository) == 1
    assert result.attempt.attempt_id == new_row["binding"]["attempt_id"] != old_row["binding"]["attempt_id"]
    assert [stored["state"] for stored in paid_rows(repository.sqlite_path, "teach_back_finish")] == [
        "superseded", "published"]


def test_a_retried_teach_back_regrade_publishes_the_proposal_it_paid_for(tmp_path, monkeypatch):
    from learnloop.attempts import input_capture
    from learnloop.attempts.regrade import regrade_attempt

    vault, repository, client, state = _conversation(tmp_path)
    finished = finish_teach_back(vault, repository, state, client, conversation_id="conv-2", clock=FrozenClock(NOW))
    attempt_id = finished.attempt.attempt_id
    assert repository.latest_blind_grade_record(attempt_id) is None  # the vault door, not the practice door
    graded = client.grades
    _fails_once(monkeypatch, input_capture, "publish")

    def regrade_once():
        return regrade_attempt(vault, repository, repository.fetch_practice_attempt(attempt_id),
                               runtime=ReadyRuntime(), client=client, grading_source="ai", clock=FrozenClock(NOW))

    with pytest.raises(RuntimeError, match="recording interrupted"):
        regrade_once()
    assert client.grades == graded + 1
    before = _evidence_rows(repository, attempt_id)
    regrade_once()
    assert client.grades == graded + 1
    # The paid proposal was published: new evidence rows supersede the finish's.
    assert _evidence_rows(repository, attempt_id) > before
    assert [stored["state"] for stored in paid_rows(repository.sqlite_path, "regrade_vault")] == ["published"]


def _evidence_rows(repository, attempt_id) -> int:
    with repository.connection() as connection:
        return connection.execute("SELECT count(*) FROM grading_evidence WHERE attempt_id = ?",
                                  (attempt_id,)).fetchone()[0]
