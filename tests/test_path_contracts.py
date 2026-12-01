"""Coverage is checked before a paid path answer becomes reusable."""

import json
from types import SimpleNamespace

import pytest

from learnloop.ai.errors import AIInterrupted, AIInvalidOutput, AIProviderUnavailable, AITurnTimeout
from learnloop.ai.execution import content_key
from learnloop.ai.spend import SpendCaps, SpendLimitExceeded
from learnloop.ai.structured_contracts import correction_prompt, first_failure, recovery_note
from learnloop.db.repositories import Repository
from learnloop.practice_index.paid import estimated_call_tokens
from learnloop.source_retrieval import deliverable_path as DP
from learnloop.source_retrieval import reading_paths as RP
from learnloop.source_retrieval.path_contracts import deliverable_contract

from tests.generated_content_helpers import AnswerSequence
from tests.helpers import create_basic_vault
from tests.path_contract_helpers import one_section, paid_case, path_case, receipts


@pytest.fixture
def repository(tmp_path):
    return Repository(create_basic_vault(tmp_path / "vault").sqlite_path)


@pytest.mark.parametrize("kind", ["reading", "deliverable"])
def test_empty_path_is_corrected_before_saving(tmp_path, kind):
    repository, good, empty, judge, prompt, purpose = path_case(tmp_path / "vault", kind)
    client = AnswerSequence(empty, good)
    result = judge(client)
    assert result.status == "ready"
    assert len(client.requests) == 2

    assert client.requests[0].prompt == prompt
    roots = [r for r in receipts(repository, purpose) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert type(empty).model_validate_json(roots[0]["output_text"]) == empty
    assert type(good).model_validate_json(roots[1]["output_text"]) == good
    assert judge(client).status == "fresh"
    assert len(client.requests) == 2


def test_valid_first_and_correction_are_charged_under_original_key(repository):
    good, empty = one_section(), RP.ReadingPathOutputV1(sections=[])
    client = AnswerSequence(empty, good)
    calls, kwargs = paid_case(repository, client)
    assert calls.call(client, **kwargs) == good
    first, correction = client.requests
    assert first.prompt == kwargs["prompt"]
    assert first.timeout_seconds is None and first.isolated is False
    assert correction.prompt == correction_prompt(first.prompt, kwargs["contract"][0])
    assert correction.result_model is first.result_model is RP.ReadingPathOutputV1
    assert calls.budget.used.calls == 2 and calls.budget.used.retries == 1
    assert calls.budget.used.candidates == calls.budget.used.pairs == 1
    assert calls.budget.used.total_tokens == sum(
        estimated_call_tokens(r.prompt, r.result_model, 100) for r in client.requests)
    rows = receipts(repository, kwargs["purpose"])
    roots = [r for r in rows if r["parent_call_id"] is None]
    physical = [r for r in rows if r["parent_call_id"] is not None]
    assert len(roots) == len(physical) == 2
    assert all(r["status"] == "completed" and r["input_tokens"] == 100 for r in physical)
    key = calls.checkpoint_key(**{k: kwargs[k] for k in ("purpose", "prompt", "result_model", "output_tokens")})
    assert recovery_note(roots[0]["budget_json"]) is None
    assert recovery_note(roots[1]["budget_json"]) == {
        "request_key": key, "failed": "section_coverage", "ordinal": 1}
    assert all(json.loads(r["budget_json"])["practice_index"]["request_key"] == key for r in roots)
    assert roots[1]["prompt_hash"] == content_key(correction.prompt)
    assert repository.model_checkpoint(key)["result"]["answer"] == good.model_dump(mode="json")
    resumed, _ = paid_case(repository, client)
    assert resumed.call(client, **kwargs) == good
    assert resumed.budget.used.calls == 0 and len(client.requests) == 2


def test_valid_first_has_no_recovery_provenance(repository):
    client = AnswerSequence(one_section())
    calls, kwargs = paid_case(repository, client)
    assert calls.call(client, **kwargs) == one_section()
    assert len(client.requests) == 1 and client.requests[0].prompt == kwargs["prompt"]
    assert calls.budget.used.retries == 0
    roots = [r for r in receipts(repository, kwargs["purpose"]) if r["parent_call_id"] is None]
    assert roots[0]["status"] == "completed" and recovery_note(roots[0]["budget_json"]) is None


@pytest.mark.parametrize("bad", [
    RP.ReadingPathOutputV1(sections=[]),
    RP.ReadingPathOutputV1(sections=[RP.SectionVerdict(section_id="unknown", label="core", reason="")]),
])
def test_twice_incomplete_never_reaches_a_third_answer_or_checkpoint(repository, bad):
    client = AnswerSequence(bad, bad, one_section())
    calls, kwargs = paid_case(repository, client)
    with pytest.raises(AIInvalidOutput):
        calls.call(client, **kwargs)
    assert len(client.requests) == 2 and len(client.answers) == 1
    assert calls.budget.used.calls == 2 and calls.budget.used.retries == 1
    roots = [r for r in receipts(repository, kwargs["purpose"]) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "failed"]
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM model_work_checkpoints WHERE purpose=?",
                                  (kwargs["purpose"],)).fetchone()[0] == 0


@pytest.mark.parametrize("calls_cap,retries_cap", [(1, 1), (2, 0)])
def test_refused_correction_uses_no_new_budget(repository, calls_cap, retries_cap):
    client = AnswerSequence(RP.ReadingPathOutputV1(sections=[]), one_section())
    caps = SpendCaps(max_calls=calls_cap, max_retries=retries_cap, max_candidates=1, max_pairs=1,
                     max_total_tokens=1_000_000, max_estimated_usd=1)
    calls, kwargs = paid_case(repository, client, caps=caps)
    with pytest.raises((SpendLimitExceeded, AIInvalidOutput)):
        calls.call(client, **kwargs)
    assert len(client.requests) == calls.budget.used.calls == 1
    assert len(receipts(repository, kwargs["purpose"])) == 2


@pytest.mark.parametrize("failure", [AIProviderUnavailable("offline"), AIInvalidOutput("malformed"),
                                    AIInterrupted("cancelled")])
def test_failed_correction_preserves_failure_and_existing_retry_cap(repository, failure):
    client = AnswerSequence(RP.ReadingPathOutputV1(sections=[]), failure, one_section())
    caps = SpendCaps(max_calls=2, max_retries=1, max_candidates=1, max_pairs=1,
                     max_total_tokens=1_000_000, max_estimated_usd=1)
    calls, kwargs = paid_case(repository, client, caps=caps)
    with pytest.raises(type(failure)):
        calls.call(client, **kwargs)
    assert len(client.requests) == 2


@pytest.mark.parametrize("elapsed", [3, 11])
def test_one_deadline_bounds_correction(repository, monkeypatch, elapsed):
    moment = [0]
    monkeypatch.setattr("learnloop.practice_index.paid.time", SimpleNamespace(monotonic=lambda: moment[0]))
    client = AnswerSequence(RP.ReadingPathOutputV1(sections=[]), one_section(),
                            after_send=lambda: moment.__setitem__(0, elapsed))
    calls, kwargs = paid_case(repository, client, deadline=10)
    if elapsed > 10:
        with pytest.raises(AITurnTimeout):
            calls.call(client, **kwargs)
        assert len(client.requests) == 1
    else:
        assert calls.call(client, **kwargs) == one_section()
        assert [r.timeout_seconds for r in client.requests] == [10, 7]


@pytest.mark.parametrize("saved", ["checkpoint", "receipt"])
def test_a_saved_answer_the_contract_rejects_is_reused_free(repository, saved):
    # Reuse goes through the caller's own validate alone: an answer already paid for never becomes a request.
    empty = RP.ReadingPathOutputV1(sections=[])
    client = AnswerSequence(empty, one_section())
    calls, kwargs = paid_case(repository, client)
    assert calls.call(client, **{**kwargs, "contract": None}) == empty
    if saved == "receipt":
        key = calls.checkpoint_key(purpose=kwargs["purpose"], prompt=kwargs["prompt"],
                                   result_model=kwargs["result_model"], output_tokens=kwargs["output_tokens"])
        repository.discard_model_checkpoint(key, result=repository.model_checkpoint(key)["result"])
    resumed, _ = paid_case(repository, client)
    assert resumed.call(client, **kwargs) == empty
    assert len(client.requests) == 1 and resumed.budget.used.calls == 0
    assert resumed.totals.recovered == 1
    assert resumed.totals.recovered_from_receipts == (saved == "receipt")


def test_correction_receipt_recovers_after_checkpoint_write_failure(repository, monkeypatch):
    empty = RP.ReadingPathOutputV1(sections=[])
    client = AnswerSequence(empty, one_section())
    calls, kwargs = paid_case(repository, client)
    save = repository.save_model_checkpoint

    def crash(*args, **kwargs):
        raise RuntimeError("checkpoint write failed")

    monkeypatch.setattr(repository, "save_model_checkpoint", crash)
    with pytest.raises(RuntimeError, match="checkpoint write failed"):
        calls.call(client, **kwargs)
    monkeypatch.setattr(repository, "save_model_checkpoint", save)
    resumed, _ = paid_case(repository, client)
    assert resumed.call(client, **kwargs) == one_section()
    assert resumed.totals.recovered_from_receipts == 1
    assert resumed.budget.used.calls == 0 and len(client.requests) == 2


def test_no_primary_is_owed_for_a_topic_without_eligible_sections():
    inputs = SimpleNamespace(los=[
        SimpleNamespace(learning_object_id="eligible", treatments=[SimpleNamespace(primary_eligible=True)]),
        SimpleNamespace(learning_object_id="mentions_only", treatments=[SimpleNamespace(primary_eligible=False)]),
        SimpleNamespace(learning_object_id="not_sent", treatments=[]),
    ])
    answer = DP.DeliverablePathOutputV1(entries=[
        DP.PathEntry(learning_object_id="eligible", primary="unknown", reason="")])
    assert first_failure(deliverable_contract(inputs), answer) is None
    assert first_failure(deliverable_contract(inputs), DP.DeliverablePathOutputV1(entries=[])) is not None
    # An extra id is the validator's to drop, never a reason to ask again.
    unsent = DP.PathEntry(learning_object_id="not_sent", primary="unknown", reason="")
    assert first_failure(deliverable_contract(inputs),
                         DP.DeliverablePathOutputV1(entries=[*answer.entries, unsent, *answer.entries])) is None


@pytest.mark.parametrize("kind", ["reading", "deliverable"])
def test_twice_incomplete_publishes_the_validators_defaulted_path(tmp_path, kind):
    """After the one correction the path is published as the validator defaults it (a left-out section core, a
    missing topic appended), as before contracts; both requests keep their receipts and nothing asks a third time."""

    repository, good, empty, judge, _prompt, purpose = path_case(tmp_path / "vault", kind)
    client = AnswerSequence(empty, empty, good)
    result = judge(client)
    assert result.status == "ready"
    assert len(client.requests) == 2
    with repository.connection() as connection:
        table = "reader_path_sections" if kind == "reading" else "deliverable_path_sections"
        assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] > 0
    roots = [r for r in receipts(repository, purpose) if r["parent_call_id"] is None]
    assert [r["error_type"] for r in roots] == ["ContractRejected", "ContractRejected"]
    # Reused as published: no further request.
    assert judge(client).status == "fresh" and len(client.requests) == 2


@pytest.mark.parametrize("extra", [
    RP.SectionVerdict(section_id="unknown", label="core", reason=""),
    RP.SectionVerdict(section_id="one", label="core", reason="Twice."),
])
def test_an_extra_or_duplicate_id_never_asks_again(repository, extra):
    answer = RP.ReadingPathOutputV1(sections=[*one_section().sections, extra])
    client = AnswerSequence(answer, one_section())
    calls, kwargs = paid_case(repository, client)
    assert calls.call(client, **kwargs, incomplete="default") == answer
    assert len(client.requests) == 1 and calls.budget.used.retries == 0


def test_a_saved_answer_is_reused_free_without_the_contract(repository):
    """An answer paid for before its caller declared a contract (its checkpoint, else its receipt) is reused as it
    is, and the validator defaults it; only a fresh answer is checked."""

    empty = RP.ReadingPathOutputV1(sections=[])
    client = AnswerSequence(empty, one_section())
    calls, kwargs = paid_case(repository, client)
    assert calls.call(client, **{**kwargs, "contract": None}) == empty
    resumed, _ = paid_case(repository, client)
    assert resumed.call(client, **kwargs, incomplete="default") == empty
    assert len(client.requests) == 1 and resumed.budget.used.calls == 0 and resumed.totals.recovered == 1

    with repository.connection() as connection:
        connection.execute("DELETE FROM model_work_checkpoints")
        connection.commit()
    from_receipt, _ = paid_case(repository, client)
    assert from_receipt.call(client, **kwargs, incomplete="default") == empty
    assert len(client.requests) == 1 and from_receipt.totals.recovered_from_receipts == 1


@pytest.mark.parametrize("kind", ["reading", "deliverable"])
def test_daily_envelope_refuses_correction_and_keeps_first_usage(tmp_path, kind):
    # The refused correction leaves the first answer, defaulted and published, as before the correction existed.
    repository, good, empty, judge, _prompt, purpose = path_case(tmp_path / "vault", kind, cap=0.03)
    client = AnswerSequence(empty, good, input_tokens=25_000)
    result = judge(client)
    assert result.status == "ready"
    assert len(client.requests) == 1
    rows = receipts(repository, purpose)
    assert len(rows) == 2
    physical = next(r for r in rows if r["parent_call_id"] is not None)
    assert physical["input_tokens"] == 25_000
    root = next(r for r in rows if r["parent_call_id"] is None)
    assert root["status"] == "failed"
    assert "envelope_reservations" in json.loads(root["budget_json"])


def test_admission_is_reread_before_correction(repository):
    empty = RP.ReadingPathOutputV1(sections=[])
    closed = [False]
    client = AnswerSequence(empty, one_section(), after_send=lambda: closed.__setitem__(0, True))

    def admit(_estimate):
        if closed[0]:
            raise AIInterrupted("no longer wanted")

    calls, kwargs = paid_case(repository, client, admit=admit)
    with pytest.raises(AIInterrupted, match="no longer wanted"):
        calls.call(client, **kwargs)
    assert len(client.requests) == 1


def test_provider_schema_repairs_remain_separate_on_subscription(repository, monkeypatch):
    from dataclasses import replace

    from learnloop.ai.providers.openrouter import OpenRouterProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai

    empty = RP.ReadingPathOutputV1(sections=[])
    sdk = install_fake_openai(monkeypatch, "not json", empty.model_dump_json(),
                              "not json either", one_section().model_dump_json())
    monkeypatch.setenv("TEST_PATH_KEY", "fake")
    client = OpenRouterProviderClient("fake", AIProviderConfig(
        type="openrouter", model="fake-model", api_key_env="TEST_PATH_KEY"))
    calls, kwargs = paid_case(repository, client)
    # Exercise the real parser's repair rule with the subscription admission mode.
    calls.route = replace(calls.route, billing="subscription")
    assert calls.call(client, **kwargs) == one_section()
    assert len(sdk.instances[0].requests) == 4
    assert calls.budget.used.calls == 2 and calls.budget.used.retries == 1
    roots = [r for r in receipts(repository, kwargs["purpose"]) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM model_call_receipts WHERE parent_call_id IS NOT NULL "
                                  "AND owner_kind='path_contract'").fetchone()[0] == 4
