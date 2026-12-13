"""Omitted comparison content and step judgments get one admitted correction."""

import json
from types import SimpleNamespace

import pytest

from learnloop.ai.errors import AIInterrupted, AIInvalidOutput, AIProviderUnavailable
from learnloop.ai.execution import content_key
from learnloop.ai.structured_contracts import correction_prompt, first_failure, recovery_note
from learnloop.practice_index.paid import estimated_call_tokens
from learnloop.source_retrieval import compare as SC
from learnloop.source_retrieval.compare_contracts import comparison_contract
from learnloop.workbench import check as WC
from learnloop.workbench import compare_methods as CM
from learnloop.workbench.answer_contracts import METHOD_COMPARISON_CONTRACT, check_contract

from tests.compare_contract_helpers import ComparisonSequence, check_case, comparison_case
from tests.generated_content_helpers import AnswerSequence
from tests.path_contract_helpers import receipts
from tests.structured_ai import _request_context
from tests.workbench_help_fakes import ITEM


@pytest.mark.parametrize("by_point", [False, True])
def test_empty_comparison_is_corrected_before_publication(tmp_path, by_point):
    _vault, repository, empty, run = comparison_case(tmp_path / "vault", by_point)
    client = ComparisonSequence(empty, "good")
    result = run(client)
    assert result.status == "ok"
    assert len(client.requests) == 2
    roots = [r for r in receipts(repository, "source_compare") if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert run(client).reused
    assert len(client.requests) == 2


@pytest.mark.parametrize("by_point", [False, True])
def test_twice_empty_comparison_is_published_as_before(tmp_path, by_point):
    # After the correction the last answer goes through quote verification and publication, as every answer did
    # before the correction existed; it is saved, so a rerun pays nothing.
    _vault, repository, empty, run = comparison_case(tmp_path / "vault", by_point)
    client = ComparisonSequence(empty, empty, "good")
    result = run(client)
    assert result.status == "ok" and result.comparison_id is not None
    assert len(client.requests) == 2 and len(client.answers) == 1
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM source_comparisons").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM model_work_checkpoints WHERE purpose='source_compare'").fetchone()[0] == 1
    assert all(r["status"] == "failed" for r in receipts(repository, "source_compare")
               if r["parent_call_id"] is None)


def test_twice_omitted_steps_publish_the_check_as_before_without_a_third_slot(tmp_path):
    _vault, repository, _session, _steps, empty, good, run = check_case(tmp_path)
    client = AnswerSequence(empty, empty, good)
    result = run(client)
    assert result.status == "ready"
    assert len(client.requests) == 2 and len(client.answers) == 1
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM help_assists WHERE assist_kind='check'").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM model_work_checkpoints WHERE purpose='workbench_check'").fetchone()[0] == 1


def test_workbench_correction_cannot_exceed_session_cap(tmp_path):
    vault, repository, session, _steps, empty, good, run = check_case(tmp_path)
    vault.config.workbench.max_calls_per_session = 1
    client = AnswerSequence(empty, good)
    result = run(client)
    # The cap refuses the correction; the first answer is the check, as if no correction had been asked.
    assert result.status == "ready"
    assert len(client.requests) == WC.session_calls(repository, session) == 1
    assert len(receipts(repository, "workbench_check")) == 2


def test_a_workbench_check_at_its_session_cap_sends_nothing(tmp_path):
    """A session already at its cap: the first request is refused before it is sent, the learner gets the existing
    capped outcome, and no receipt names a request that was never sent."""

    vault, repository, session, _steps, _empty, good, run = check_case(tmp_path)
    first = AnswerSequence(good)
    vault.config.workbench.max_calls_per_session = 1
    assert run(first).status == "ready" and WC.session_calls(repository, session) == 1
    before = len(receipts(repository, "workbench_check"))

    client = AnswerSequence(good)
    result = run(client)
    assert (result.status, result.reason) == ("unavailable", "session_capped")
    assert client.requests == [] and WC.session_calls(repository, session) == 1
    assert len(receipts(repository, "workbench_check")) == before


@pytest.mark.parametrize("kind", ["source", "point", "check"])
def test_daily_envelope_refuses_correction_but_keeps_first_spend(tmp_path, kind):
    if kind == "check":
        vault, repository, _session, _steps, empty, good, run = check_case(tmp_path)
        vault.config.workbench.max_daily_cost_usd = 0.03
        client = AnswerSequence(empty, good, input_tokens=25_000)
        purpose = "workbench_check"
    else:
        vault, repository, empty, run = comparison_case(tmp_path / "vault", kind == "point")
        vault.config.source_service.max_daily_cost_usd = 0.03
        client = ComparisonSequence(empty, "good", input_tokens=25_000)
        purpose = "source_compare"
    result = run(client)
    assert len(client.requests) == 1
    # The refused correction leaves the first answer, published as if no correction had been asked.
    assert result.status == ("ready" if kind == "check" else "ok")
    rows = receipts(repository, purpose)
    root = next(r for r in rows if r["parent_call_id"] is None)
    physical = next(r for r in rows if r["parent_call_id"] is not None)
    assert root["status"] == "failed" and physical["input_tokens"] == 25_000
    assert "envelope_reservations" in json.loads(root["budget_json"])


def test_workbench_cancellation_before_correction_sends_nothing_more(tmp_path):
    _vault, repository, _session, _steps, empty, good, run = check_case(tmp_path)
    cancelled = [False]
    client = AnswerSequence(empty, good, after_send=lambda: cancelled.__setitem__(0, True))
    result = run(client, cancelled=lambda: cancelled[0])
    assert (result.status, result.reason) == ("unavailable", "cancelled")
    assert len(client.requests) == 1
    assert len(receipts(repository, "workbench_check")) == 2


@pytest.mark.parametrize("failure", [AIInvalidOutput("malformed"), AIProviderUnavailable("offline"),
                                    AIInterrupted("cancelled")])
def test_a_failed_source_correction_leaves_the_first_answer(tmp_path, failure):
    # The correction was the only new request: its failure ends where the first answer did before (published),
    # except a cancellation, the caller's own stop.
    _vault, repository, empty, run = comparison_case(tmp_path / "vault")
    client = ComparisonSequence(empty, failure, "good")
    result = run(client)
    if isinstance(failure, AIInterrupted):
        assert result.status == "cancelled" and result.comparison_id is None
    else:
        assert result.status == "ok" and result.comparison_id is not None
    assert len(client.requests) == 2
    roots = [r for r in receipts(repository, "source_compare") if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "interrupted" if isinstance(failure, AIInterrupted) else "failed"]


def test_workbench_accounting_identity_and_receipt_recovery(tmp_path):
    vault, repository, session, steps, empty, good, _run = check_case(tmp_path)
    client = AnswerSequence(empty, good)
    prompt = WC.build_prompt(vault.practice_items[ITEM], vault.rubric_for_item(vault.practice_items[ITEM]), steps, None,
                             request_id="stable-request")
    contract = check_contract(steps)

    def route():
        return WC.CheckRoute(vault, repository, client=client, envelope=WC.daily_envelope(vault, repository),
                             workbench_session_id=session)

    first = route()
    kwargs = dict(assist_id="stable-request", contract=contract)
    assert first.ask(prompt, **kwargs) == good
    assert first.calls.budget.used.calls == 2 and first.calls.budget.used.retries == 1
    assert first.calls.budget.used.total_tokens == sum(
        estimated_call_tokens(r.prompt, r.result_model, first.route.output_tokens) for r in client.requests)
    assert client.requests[0].prompt == prompt and client.requests[0].timeout_seconds is None
    assert client.requests[1].prompt == correction_prompt(prompt, contract[0])
    assert all(r.result_model is WC.WorkbenchCheckOutputV1 and not r.isolated for r in client.requests)
    rows = receipts(repository, "workbench_check")
    roots = [r for r in rows if r["parent_call_id"] is None]
    physical = [r for r in rows if r["parent_call_id"] is not None]
    assert len(physical) == len(roots) == 2
    assert all(r["status"] == "completed" and r["input_tokens"] == 100 for r in physical)
    assert recovery_note(roots[0]["budget_json"]) is None
    note = recovery_note(roots[1]["budget_json"])
    assert note["failed"] == "requested_steps" and note["ordinal"] == 1
    key = note["request_key"]
    saved = repository.model_checkpoint(key)
    assert saved["result"]["answer"] == good.model_dump(mode="json")
    resumed = route()
    assert resumed.ask(prompt, **kwargs) == good and resumed.calls.budget.used.calls == 0
    repository.discard_model_checkpoint(key, result=saved["result"])
    resumed = route()
    assert resumed.ask(prompt, **kwargs) == good
    assert resumed.calls.totals.recovered_from_receipts == 1
    assert resumed.calls.budget.used.calls == 0 and len(client.requests) == 2


def test_a_saved_workbench_answer_the_contract_rejects_is_reused_free(tmp_path):
    vault, repository, session, steps, empty, good, _run = check_case(tmp_path)
    client = AnswerSequence(empty, good)
    kwargs = dict(assist_id="stable-request")

    def route():
        return WC.CheckRoute(vault, repository, client=client, envelope=WC.daily_envelope(vault, repository),
                             workbench_session_id=session)

    assert route().ask("Read supplied steps 1 and 2.", **kwargs) == empty
    resumed = route()
    assert resumed.ask("Read supplied steps 1 and 2.", **kwargs, contract=check_contract(steps)) == empty
    assert resumed.calls.totals.recovered == 1
    assert len(client.requests) == 1


@pytest.mark.parametrize("by_point", [False, True])
def test_source_correction_receipt_identity_and_no_recharged_candidates(tmp_path, by_point):
    _vault, repository, empty, run = comparison_case(tmp_path / "vault", by_point)
    client = ComparisonSequence(empty, "good")
    assert run(client).status == "ok"
    first, second = client.requests
    context = _request_context(first.prompt, first.purpose)
    contract = comparison_contract([s["ref"] for s in context["sources"]], [], by_point=by_point)
    assert second.prompt == correction_prompt(first.prompt, contract[0])
    roots = [r for r in receipts(repository, "source_compare") if r["parent_call_id"] is None]
    key = recovery_note(roots[1]["budget_json"])["request_key"]
    assert recovery_note(roots[0]["budget_json"]) is None
    assert all(json.loads(r["budget_json"])["practice_index"]["request_key"] == key for r in roots)
    assert roots[1]["prompt_hash"] == content_key(second.prompt)
    assert repository.model_checkpoint(key)["result"]["answer"] != empty.model_dump(mode="json")
    physical = [r for r in receipts(repository, "source_compare") if r["parent_call_id"] is not None]
    assert len(physical) == 2 and all(r["input_tokens"] == 100 for r in physical)


def test_coverage_checks_preserve_honest_negative_answers_and_local_filtering():
    refs = ["s1", "s2"]
    point = SC.ComparisonPoint(label="proof", perspective="proof", relations=[], cells=[
        SC.PointCell(source_ref=ref, status="not_addressed", quote="", line="") for ref in refs])
    contract = comparison_contract(refs, ["proof"], by_point=True)
    assert first_failure(contract, SC.SourceComparisonV2(points=[point])) is None
    assert first_failure(contract, SC.SourceComparisonV2(points=[point.model_copy(update={"cells": point.cells[:1]})])).name == "point_source_coverage"
    assert first_failure(contract, SC.SourceComparisonV2(points=[point.model_copy(update={"perspective": ""})])).name == "requested_perspectives"
    assert first_failure(contract, SC.SourceComparisonV2(points=[point.model_copy(update={"label": " "})])).name == "comparison_points"
    quoted = point.model_copy(update={"cells": [cell.model_copy(update={"status": "quoted", "line": " "})
                                               for cell in point.cells]})
    assert first_failure(contract, SC.SourceComparisonV2(points=[quoted])).name == "point_source_coverage"
    answer = SC.SourceComparison(contributions=[SC.Contribution(source_ref=ref, contribution="Its reading",
                                                                perspective="own view", quote="invented quote here")
                                               for ref in refs], relations=[], missing_perspectives=["proof"])
    assert first_failure(comparison_contract(refs, ["proof"], by_point=False), answer) is None
    assert first_failure(comparison_contract(refs, [], by_point=False), answer.model_copy(update={
        "contributions": [row.model_copy(update={"contribution": " "}) for row in answer.contributions]})).name == "source_contributions"
    # Unknown extra rows still reach the existing local filter; they cannot cover a missing requested step.
    contract = check_contract([SimpleNamespace(number=1), SimpleNamespace(number=2)])
    assert first_failure(contract, SimpleNamespace(steps=[SimpleNamespace(step=i) for i in (1, 2, 99)])) is None
    assert first_failure(contract, SimpleNamespace(steps=[SimpleNamespace(step=i) for i in (1, 99)])).name == "requested_steps"


@pytest.mark.parametrize("valid,same", [(True, True), (True, False), (False, False), (False, True)])
def test_method_comparison_has_no_invented_difference_obligation(tmp_path, valid, same):
    from learnloop.db.repositories import Repository
    from tests.compare_methods_helpers import _submitted
    from tests.source_service_fakes import loaded

    paths, _ctx, _session = _submitted(tmp_path)
    repository = Repository(paths.sqlite_path)
    vault = loaded(paths)
    vault.config.workbench.price_per_million = 1.0
    opened = CM.open_comparison(vault, repository, "att_wb")
    good = CM.CompareMethodsOutputV1(learner_route_valid=valid, same_method=same, differences=[])
    assert first_failure(METHOD_COMPARISON_CONTRACT, good) is None
    client = AnswerSequence(good)
    result = CM.compare_lines(vault, repository, opened["assist_id"], client=client)
    assert result["status"] == "ready" and result["lines"]["differences"] == []
    assert (result["lines"]["learner_route_valid"], result["lines"]["same_method"]) == (valid, same)
    assert len(client.requests) == 1
    root = next(r for r in receipts(repository, "workbench_check") if r["parent_call_id"] is None)
    assert root["status"] == "completed" and recovery_note(root["budget_json"]) is None


def test_omitted_workbench_steps_are_corrected_before_publication(tmp_path):
    _vault, repository, _session, _steps, empty, good, run = check_case(tmp_path)
    client = AnswerSequence(empty, good)
    result = run(client)
    assert result.status == "ready"
    assert len(client.requests) == 2
    roots = [r for r in receipts(repository, "workbench_check") if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"


@pytest.mark.parametrize("correcting", [False, True])
def test_subscription_schema_repair_keeps_its_own_slot_at_session_cap(tmp_path, monkeypatch, correcting):
    from learnloop.ai.providers.openrouter import OpenRouterProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai

    vault, repository, session, steps, empty, good, _run = check_case(tmp_path)
    vault.config.workbench.max_calls_per_session = 2 if correcting else 1
    answers = ["not json", empty.model_dump_json(), "still not json", good.model_dump_json()] if correcting else [
        "not json", good.model_dump_json()]
    sdk = install_fake_openai(monkeypatch, *answers)
    monkeypatch.setenv("TEST_COMPARE_KEY", "fake")
    client = OpenRouterProviderClient("fake", AIProviderConfig(
        type="openrouter", model="fake-model", api_key_env="TEST_COMPARE_KEY"))
    # The real chat parser's repair rule, under the existing subscription accounting mode.
    client.provider_type = "chatgpt_plan"
    route = WC.CheckRoute(vault, repository, client=client, envelope=WC.daily_envelope(vault, repository),
                          workbench_session_id=session)
    assert route.ask("Read supplied steps 1 and 2.", assist_id="repair", contract=check_contract(steps)) == good
    assert len(sdk.instances[0].requests) == (4 if correcting else 2)
    assert route.calls.budget.used.calls == (2 if correcting else 1)
    assert route.calls.budget.used.retries == int(correcting)
    with repository.connection() as connection:
        physical = connection.execute("SELECT COUNT(*) FROM model_call_receipts WHERE owner_kind='workbench_check' "
                                      "AND parent_call_id IS NOT NULL").fetchone()[0]
    assert physical == len(sdk.instances[0].requests)


def test_explicit_unchecked_first_answer_keeps_prompt_and_receipt(tmp_path):
    vault, repository, _session, steps, _empty, good, run = check_case(tmp_path)
    client = AnswerSequence(good)
    result = run(client)
    assert result.status == "ready" and len(client.requests) == 1
    expected = WC.build_prompt(vault.practice_items[ITEM], vault.rubric_for_item(vault.practice_items[ITEM]),
                               steps, None, request_id=result.assist_id)
    assert client.requests[0].prompt == expected and client.requests[0].timeout_seconds is None
    assert {v["verdict"] for v in json.loads(result.row["step_verdicts_json"])} == {"unchecked"}
    root = next(r for r in receipts(repository, "workbench_check") if r["parent_call_id"] is None)
    assert root["status"] == "completed" and recovery_note(root["budget_json"]) is None


@pytest.mark.parametrize("elapsed", [3, 11])
def test_check_correction_uses_remaining_configured_deadline(tmp_path, monkeypatch, elapsed):
    _vault, repository, _session, _steps, empty, good, run = check_case(tmp_path)
    moment = [0]
    monkeypatch.setattr("learnloop.practice_index.paid.time", SimpleNamespace(monotonic=lambda: moment[0]))
    client = AnswerSequence(empty, good, after_send=lambda: moment.__setitem__(0, elapsed))
    client.profile = SimpleNamespace(timeout_seconds=10)
    result = run(client)
    assert client.requests[0].timeout_seconds is None
    if elapsed > 10:
        assert result.status == "ready"
        assert len(client.requests) == 1
        assert len(receipts(repository, "workbench_check")) == 2
    else:
        assert result.status == "ready" and len(client.requests) == 2
        assert client.requests[1].timeout_seconds == 7


def test_a_requested_point_no_book_addresses_is_an_honest_first_answer(tmp_path):
    _vault, repository, _empty, run = comparison_case(tmp_path / "vault", True,
                                                    requested_perspectives=["proof"])
    answer = SC.SourceComparisonV2(points=[SC.ComparisonPoint(
        label="proof", perspective="proof", relations=[], cells=[
            SC.PointCell(source_ref=ref, status="not_addressed", quote="", line="") for ref in ("s1", "s2")])])
    client = AnswerSequence(answer)
    result = run(client)
    assert result.status == "ok" and result.missing_perspectives == ["proof"]
    assert len(client.requests) == 1
    assert all(cell["status"] == "not_addressed" for point in result.points for cell in point["cells"])
    root = next(r for r in receipts(repository, "source_compare") if r["parent_call_id"] is None)
    assert root["status"] == "completed" and recovery_note(root["budget_json"]) is None
