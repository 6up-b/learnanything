"""mvp-0.85: a cold answer's own key display is no exposure of it, in the coldness receipt and the intervention outcomes.

The review's scenario: a repair's cold retry falls due; the learner writes the answer, a plain self-grade freezes it
and shows the key; the session reopens the due check (its administration receipt) and submits the frozen answer
unchanged. Submit takes it cold (its own disclosure exempt, as always). At the tag the coldness receipt (both stages,
receipt v5) and the intervention outcome read it the same way: the receipt is clean and the outcome is a cold result.
Below the tag both read as the predecessor did: the display is a hard answer leak (receipt v4) and the outcome
contaminated. An answer changed after the display is no cold answer anywhere, and another reveal in the
window is still a leak, at the tag.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.algorithm_versions import EXAM_STRATA_RETIRED_ALGORITHM_VERSION, OWN_DISCLOSURE_ALGORITHM_VERSION
from learnloop.attempts.coldness_receipt import COLDNESS_RECEIPT_VERSION, OWN_DISCLOSURE_RECEIPT_VERSION
from learnloop.attempts.reveal_ledger import record_reveal
from learnloop.clock import FrozenClock
from learnloop.db.stores.source_service import outcomes
from learnloop.substrate.intervention_outcomes import rebuild_intervention_outcomes
from tests.helpers import NOW
from tests.not_right_now_helpers import at, call, freeze_and_display
from tests.own_disclosure_helpers import ANSWER, LO_ID, SELF_GRADE, repair_scenario

BELOW, AT_TAG = EXAM_STRATA_RETIRED_ALGORITHM_VERSION, OWN_DISCLOSURE_ALGORITHM_VERSION


def _repair(tmp_path, monkeypatch, version: str):
    scenario = repair_scenario(tmp_path / "vault", version, lambda moment: at(monkeypatch, moment))
    return (scenario.ctx, scenario.vault, scenario.repository, scenario.session_id, scenario.item_id,
            scenario.task_id, scenario.intervention_id)


def _answer(ctx, vault, repository, session_id, item_id, answer):
    served = call(ctx, "get_practice_item", {"practiceItemId": item_id, "sessionId": session_id})
    assert "eligibility" not in served  # served as the check (the serve names its draft)
    result = call(ctx, "submit_attempt", {"sessionId": session_id, "practiceItemId": item_id, "answerMd": answer,
                                          "attemptType": "independent_attempt", "submissionId": "sub_1",
                                          "latencySeconds": 60, "selfGrade": SELF_GRADE})
    rebuild_intervention_outcomes(vault, repository)
    return result["attemptId"]


def _read(repository, task_id, intervention_id):
    administration = repository.coldness_receipt_for_task_stage(task_id, "administration")
    final = repository.coldness_receipt_for_task_stage(task_id, "final")
    with repository.connection() as connection:
        outcome = outcomes(connection)[intervention_id]
    return administration, final, outcome


def _status(receipt, dimension: str) -> str:
    return receipt["dimensions"][dimension]["status"]


@pytest.mark.parametrize("version", [BELOW, AT_TAG])
def test_the_frozen_answer_submitted_after_its_own_key_display(tmp_path, monkeypatch, version):
    ctx, vault, repository, session_id, item_id, task_id, intervention_id = _repair(tmp_path, monkeypatch, version)
    freeze_and_display(ctx, session_id, item_id=item_id, answer=ANSWER)

    attempt_id = _answer(ctx, vault, repository, session_id, item_id, ANSWER)

    assert repository.fetch_practice_attempt(attempt_id)["primed"] == 0
    administration, final, outcome = _read(repository, task_id, intervention_id)
    assert final["cold_attempt_id"] == outcome["cold_attempt_id"] == attempt_id
    if version == AT_TAG:
        assert administration["receipt_version"] == final["receipt_version"] == OWN_DISCLOSURE_RECEIPT_VERSION
        assert [_status(receipt, "answer_leakage") for receipt in (administration, final)] == ["pass", "pass"]
        assert _status(final, "unassisted") == "pass"
        assert final["dimensions"]["answer_leakage"]["evidence"]["reveal_ledger_rows"] == []
        assert "hard_contamination" not in final["derived"]
        assert outcome["cold_outcome_state"] == "cold_success"
    else:
        # The predecessor's reading, exactly: the own display is a hard leak, the outcome contaminated.
        assert administration["receipt_version"] == final["receipt_version"] == COLDNESS_RECEIPT_VERSION
        assert [_status(receipt, "answer_leakage") for receipt in (administration, final)] == ["fail", "fail"]
        assert _status(final, "unassisted") == "fail"
        assert final["derived"]["hard_contamination"]
        assert outcome["cold_outcome_state"] == "contaminated_or_assisted"


def test_an_answer_changed_after_the_display_is_no_cold_answer_anywhere_at_the_tag(tmp_path, monkeypatch):
    # The draft is edited after its key was shown: it is not the trace the display came after. The serve holds the
    # check (no administration opens), submit records the answer primed, and the outcome reads the display as a leak.
    ctx, vault, repository, session_id, item_id, task_id, intervention_id = _repair(tmp_path, monkeypatch, AT_TAG)
    freeze_and_display(ctx, session_id, item_id=item_id, answer=ANSWER)
    edited = "U Sigma V transpose, as the key says."
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": item_id, "answerMd": edited,
                                      "submissionId": "sub_1"})
    served = call(ctx, "get_practice_item", {"practiceItemId": item_id, "sessionId": session_id})
    assert served["eligibility"]["verdict"] != "serve"

    result = call(ctx, "submit_attempt", {"sessionId": session_id, "practiceItemId": item_id, "answerMd": edited,
                                          "attemptType": "independent_attempt", "submissionId": "sub_1",
                                          "latencySeconds": 60, "selfGrade": SELF_GRADE})
    rebuild_intervention_outcomes(vault, repository)

    administration, final, outcome = _read(repository, task_id, intervention_id)
    assert administration is None and final is None
    assert repository.fetch_practice_attempt(result["attemptId"])["primed"] == 1
    assert outcome["cold_outcome_state"] == "contaminated_or_assisted"
    assert outcome["cold_attempt_id"] == result["attemptId"]


def test_another_reveal_in_the_window_is_still_a_leak_at_the_tag(tmp_path, monkeypatch):
    ctx, vault, repository, session_id, item_id, task_id, intervention_id = _repair(tmp_path, monkeypatch, AT_TAG)
    freeze_and_display(ctx, session_id, item_id=item_id, answer=ANSWER)
    # Shown after the primed attempt, too little to prime and long enough before the check that it no longer holds it.
    hint = record_reveal(repository, practice_item_id=item_id, source_kind="repair_display", amount=0.2,
                         learning_object_id=LO_ID, clock=FrozenClock(NOW + timedelta(minutes=30)))

    attempt_id = _answer(ctx, vault, repository, session_id, item_id, ANSWER)

    _administration, final, outcome = _read(repository, task_id, intervention_id)
    assert final["receipt_version"] == OWN_DISCLOSURE_RECEIPT_VERSION
    assert _status(final, "answer_leakage") == "fail"
    leaked = [row["event_id"] for row in final["dimensions"]["answer_leakage"]["evidence"]["reveal_ledger_rows"]]
    assert leaked == [hint]  # the reveal, never the answer's own display
    assert final["derived"]["hard_contamination"]
    assert outcome["cold_outcome_state"] == "contaminated_or_assisted"
    assert outcome["cold_attempt_id"] == attempt_id
