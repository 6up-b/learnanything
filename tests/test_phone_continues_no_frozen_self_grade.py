"""A surface that cannot submit a frozen trace exactly never continues a frozen self-grade.

The desktop freezes a plain self-grade's trace (the answer and its volunteered line), shows the key, and locks both
fields, so it submits exactly the frozen trace. The phone has no volunteered-line field and no locked answer: when it
adopts a session whose draft carries a frozen self-grade, the draft becomes a fresh one there, the learner's whole
trace kept as its answer text, under a new retry key, the frozen self-grade settled as an abandoned draft's. So no
serve exempts the key's display for it, the display counts, and serve and submit agree: the due check is held until
the display's coverage ends (never served cold and refused, over and over), and the answer is ordinary practice.
"""

from __future__ import annotations

import pytest

from learnloop.algorithm_versions import OWN_DISCLOSURE_ALGORITHM_VERSION
from learnloop.attempts.trace_evidence import compose_learner_trace
from learnloop_sidecar.request_origin import RequestOrigin
from tests.not_right_now_helpers import at, call, freeze_and_display
from tests.own_disclosure_helpers import ANSWER, SELF_GRADE, repair_scenario

PHONE = RequestOrigin(device_id="dev_phone", phone_probes=True)


def _adopt_on_the_phone(ctx, repository, session_id: str) -> dict:
    generation = int(repository.fetch_session(session_id).get("owner_generation") or 0)
    with ctx.acting_as(PHONE):
        call(ctx, "adopt_session", {"sessionId": session_id, "expectedGeneration": generation})
        return call(ctx, "get_session", {"sessionId": session_id})["checkpoint"]


@pytest.mark.parametrize("explanation", ["because U and V are orthogonal", None])
def test_the_phone_resumes_a_frozen_self_grade_as_a_fresh_draft(tmp_path, monkeypatch, explanation):
    scenario = repair_scenario(tmp_path / "vault", OWN_DISCLOSURE_ALGORITHM_VERSION, lambda moment: at(monkeypatch, moment))
    ctx, repository, session_id, item_id = scenario.ctx, scenario.repository, scenario.session_id, scenario.item_id
    freeze_and_display(ctx, session_id, item_id=item_id, answer=ANSWER, explanation=explanation)
    due_at = repository.followup_task(scenario.task_id)["not_before"]

    restored = _adopt_on_the_phone(ctx, repository, session_id)

    # The learner's words are kept, whole; the frozen self-grade and its key are not carried.
    assert restored["currentPracticeItemId"] == item_id
    assert restored["currentAnswer"] == compose_learner_trace(ANSWER, explanation)
    assert restored["submissionId"] not in (None, "sub_1")
    assert restored.get("selfGradeDisclosure") is None
    with ctx.acting_as(PHONE):
        served = call(ctx, "get_practice_item", {"practiceItemId": item_id, "sessionId": session_id})
        # The display counts against this draft: the check is held until its coverage ends, not served cold.
        assert served["eligibility"]["verdict"] != "serve"
        result = call(ctx, "submit_attempt", {"sessionId": session_id, "practiceItemId": item_id,
                                              "answerMd": restored["currentAnswer"],
                                              "attemptType": "independent_attempt",
                                              "submissionId": restored["submissionId"], "latencySeconds": 60,
                                              "selfGrade": SELF_GRADE})

    task = repository.followup_task(scenario.task_id)
    assert task["not_before"] > due_at  # held (deferred, persisted), so the answer did not meet a due check
    assert task["status"] in ("pending", "served")
    administration = repository.coldness_receipt_for_task_stage(scenario.task_id, "administration")
    assert administration is None or administration["dimensions"]["answer_leakage"]["status"] != "pass"
    assert repository.coldness_receipt_for_task_stage(scenario.task_id, "final") is None
    # Submit judged it by the display as the serve did: practice, recorded primed.
    assert repository.fetch_practice_attempt(result["attemptId"])["primed"] == 1


def test_the_desktop_keeps_the_frozen_self_grade_and_its_exemption(tmp_path, monkeypatch):
    # Unchanged from the last round: the desktop restores and locks both fields and submits the frozen trace.
    scenario = repair_scenario(tmp_path / "vault", OWN_DISCLOSURE_ALGORITHM_VERSION, lambda moment: at(monkeypatch, moment))
    ctx, repository, session_id, item_id = scenario.ctx, scenario.repository, scenario.session_id, scenario.item_id
    freeze_and_display(ctx, session_id, item_id=item_id, answer=ANSWER, explanation="because U and V are orthogonal")

    checkpoint = call(ctx, "get_session", {"sessionId": session_id})["checkpoint"]
    assert checkpoint["submissionId"] == "sub_1" and checkpoint["selfGradeDisclosure"] is not None
    served = call(ctx, "get_practice_item", {"practiceItemId": item_id, "sessionId": session_id})
    assert "eligibility" not in served
    result = call(ctx, "submit_attempt", {"sessionId": session_id, "practiceItemId": item_id, "answerMd": ANSWER,
                                          "explanationMd": "because U and V are orthogonal",
                                          "attemptType": "independent_attempt", "submissionId": "sub_1",
                                          "latencySeconds": 60, "selfGrade": SELF_GRADE})

    assert repository.fetch_practice_attempt(result["attemptId"])["primed"] == 0
    final = repository.coldness_receipt_for_task_stage(scenario.task_id, "final")
    assert final["cold_attempt_id"] == result["attemptId"]
    assert final["dimensions"]["answer_leakage"]["status"] == "pass"


def test_a_missing_trace_is_no_submission_of_a_disclosure():
    # Strict: a disclosure row names a trace; an answer with no trace at all never matches it, not even the empty one.
    from learnloop.attempts.reveal_ledger import disclosure_basis
    from learnloop.serve_eligibility import is_own_disclosure, trace_hash

    row = {"source_kind": "answer_display", "basis": disclosure_basis("sub_1", trace_hash(""), "d1")}
    assert is_own_disclosure(row, "sub_1", "")
    assert not is_own_disclosure(row, "sub_1", None)
