import pytest

from learnloop.ai.spend import SpendLimitExceeded
from learnloop.diagnosis.offline_review import probes as P
from tests.generated_content_helpers import AnswerSequence
from tests.offline_draft_contract_helpers import draft_case
from tests.path_contract_helpers import receipts

BAD = P.ValidAlternativeDraft(method_note="", derivation_md=" ", final_answer="")
GOOD = P.ValidAlternativeDraft(method_note="Arithmetic", derivation_md="1 + 1 = 2", final_answer="2")


def test_blank_offline_draft_is_corrected_before_it_becomes_a_stage_checkpoint(tmp_path):
    client = AnswerSequence(BAD, GOOD)
    run, draft = draft_case(tmp_path, client)
    answer, probe_id = draft()
    assert answer == GOOD
    assert len(client.requests) == 2
    assert run.spend.budget.used.calls == 2
    assert run.spend.budget.used.retries == 1
    roots = [r for r in receipts(run.repository, "diagnosis_valid_alternative") if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    saved = run._rows("review_probes")[0]
    assert draft(saved) == (GOOD, probe_id)
    assert len(client.requests) == 2


def test_saved_blank_draft_is_not_reused(tmp_path):
    client = AnswerSequence(GOOD)
    run, draft = draft_case(tmp_path, client)
    saved = {"status": "drafted", "detail": {"draft": BAD.model_dump(), "probe_attempt_id": "old"}}
    answer, probe_id = draft(saved)
    assert answer == GOOD
    assert probe_id != "old"
    assert len(client.requests) == 1


@pytest.mark.parametrize("retries", [0, 1])
def test_offline_draft_recovery_uses_existing_cap_and_never_saves_bad_output(tmp_path, retries):
    client = AnswerSequence(BAD, BAD, GOOD)
    run, draft = draft_case(tmp_path, client, retries=retries)
    if retries:
        assert draft() is None
        saved = run._rows("review_probes")[0]
        assert saved["status"] == "generation_failed"
        assert "draft" not in saved["detail"]
    else:
        with pytest.raises(SpendLimitExceeded):
            draft()
        assert run._rows("review_probes") == []
    assert len(client.requests) == retries + 1
