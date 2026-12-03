import pytest

from learnloop.diagnosis.offline_review import probes as P
from learnloop.diagnosis.offline_review.runner import PROBE_SETTLED_STATUSES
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


def test_a_saved_blank_draft_keeps_its_id_and_is_reused_free(tmp_path):
    client = AnswerSequence(GOOD)
    run, draft = draft_case(tmp_path, client)
    saved = {"status": "drafted", "detail": {"draft": BAD.model_dump(), "probe_attempt_id": "old"}}
    assert draft(saved) == (BAD, "old")
    assert client.requests == [] and run.spend.budget.used.calls == 0


@pytest.mark.parametrize("retries", [0, 1])
def test_a_still_blank_draft_is_saved_under_its_id_as_before(tmp_path, retries):
    # After the correction (or when the cap refuses it) the blank draft is drafted as every draft was before the
    # correction existed: saved once under a stable probe id, never generated again.
    client = AnswerSequence(BAD, BAD, GOOD)
    run, draft = draft_case(tmp_path, client, retries=retries)
    answer, probe_id = draft()
    assert answer == BAD and len(client.requests) == retries + 1
    saved = run._rows("review_probes")[0]
    assert saved["status"] == "drafted" and saved["detail"]["probe_attempt_id"] == probe_id
    assert draft(saved) == (BAD, probe_id)
    assert len(client.requests) == retries + 1


def test_a_still_blank_alternative_settles_unverified(tmp_path):
    # The verifier's settled outcome, as for a blank draft before the correction: stage_probes never retries it.
    client = AnswerSequence(BAD, BAD, GOOD)
    run, _draft = draft_case(tmp_path, client)
    run._probe_valid_alternative(run.contract_item)
    [row] = run._rows("review_probes")
    assert row["status"] == "unverified" and row["status"] in PROBE_SETTLED_STATUSES
    assert row["detail"]["draft"] == BAD.model_dump(mode="json") and row["detail"]["probe_attempt_id"]
    assert len(client.requests) == 2
