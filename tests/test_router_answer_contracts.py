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
def test_a_refused_or_spent_correction_leaves_the_last_answer_to_the_parser(tmp_path, second):
    # As before the correction existed: the caller parses the answer and records the component INVALID.
    from learnloop.router import requests as rq

    repo, request, bad, good, run = router_case(tmp_path / "vault")
    client = AnswerSequence(bad, bad, good)
    if second == "good":
        # Settled usage from the first answer exhausts the daily guard.
        client.input_tokens = 10**12
    result, answer = run(client)
    assert answer == bad and result.status == RR.ANSWERED
    assert result.response_payload["json"] == bad.model_dump()
    with pytest.raises(rq.RouterResponseInvalid):
        rq.parse_llm_choice(answer, request)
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


def test_the_contract_is_the_callers_own_parser():
    # The follow-up gate's request carries no options (only its caller's parser can read the answer): the predicate
    # is that parser, never the schema's default, which would fail the component on the missing options.
    from types import SimpleNamespace

    from learnloop.ai.structured_contracts import first_failure
    from learnloop.daily_plan.router_answer_contracts import answer_contract
    from learnloop.router import requests as rq
    from tests.router_contract_helpers import router_variants

    request, good, bad = router_variants()[4]
    bare = SimpleNamespace(llm_schema_version=request.llm_schema_version, llm_prompt=request.llm_prompt)
    contract = answer_contract(bare, lambda raw, _request: rq.parse_llm_policy_restraint(raw))
    assert first_failure(contract, good) is None
    assert first_failure(contract, bad) is not None
