import pytest

from learnloop.daily_plan import router_runtime as RR
from tests.generated_content_helpers import AnswerSequence
from tests.path_contract_helpers import receipts
from tests.router_contract_helpers import router_case


def test_incomplete_router_answer_is_corrected_inside_daily_guard(tmp_path):
    repo, request, bad, good, run = router_case(tmp_path / "vault")
    client = AnswerSequence(bad, good)
    result, answer = run(client)
    assert answer == good
    assert result.status == RR.ANSWERED
    assert len(client.requests) == 2
    assert client.requests[0].prompt == request.llm_prompt()
    assert client.requests[1].prompt.startswith(request.llm_prompt() + "\n\nThe previous answer failed validation:")
    roots = [r for r in receipts(repo, client.requests[0].purpose) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]


@pytest.mark.parametrize("second", ["bad", "good"])
def test_router_budget_refuses_correction_or_exhaustion_falls_back(tmp_path, second):
    repo, request, bad, good, run = router_case(tmp_path / "vault")
    client = AnswerSequence(bad, bad, good)
    if second == "good":
        # Settled usage from the first answer exhausts the daily guard.
        client.input_tokens = 10**12
    result, answer = run(client)
    assert answer is None
    assert result.status == (RR.SPEND if second == "good" else RR.INVALID)
    assert len(client.requests) == (1 if second == "good" else 2)


@pytest.mark.parametrize("variant", range(5))
@pytest.mark.parametrize("correct", [False, True])
def test_every_router_selector_retains_its_existing_parser_and_negative_controls(tmp_path, variant, correct):
    from learnloop.ai.structured_contracts import recovery_note
    from tests.router_contract_helpers import router_variants
    request, good, bad = router_variants()[variant]
    repo, _request, _bad, _good, run = router_case(tmp_path / "vault", request=request)
    client = AnswerSequence(*([bad, good] if correct else [good]))
    result, answer = run(client)
    assert result.status == RR.ANSWERED and answer == good
    assert len(client.requests) == 1 + int(correct)
    assert client.requests[0].prompt == request.llm_prompt()
    assert client.requests[0].result_model is type(good)
    roots = [r for r in receipts(repo, client.requests[0].purpose) if r["parent_call_id"] is None]
    assert roots[-1]["status"] == "completed"
    assert (recovery_note(roots[-1]["budget_json"]) is not None) == correct


def test_router_missing_optional_sensor_rows_stay_valid(tmp_path):
    from tests.router_contract_helpers import router_variants
    request, good, _bad = router_variants()[1]
    answer = good.model_copy(update={"teach_first": [], "will_pass_next": []})
    _repo, _request, _bad, _good, run = router_case(tmp_path / "vault", request=request)
    client = AnswerSequence(answer)
    result, accepted = run(client)
    assert result.status == RR.ANSWERED and accepted == answer
    assert len(client.requests) == 1
