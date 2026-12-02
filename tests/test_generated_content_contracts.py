"""Generated content must earn its correction inside the existing caller budget."""

import json
from types import SimpleNamespace

import pytest

from learnloop.ai.review_spend import ReviewSpend
from learnloop.ai.errors import AIInvalidOutput, AIOutputTruncated, AIProviderUnavailable
from learnloop.ai.spend import SpendCancelled, SpendCaps, SpendLimitExceeded
from learnloop.ai.structured_contracts import correction_prompt
from learnloop.content.authoring.ai_contracts import ExerciseAuthoring, ExerciseAuthoringContext
from learnloop.content.authoring.exercise_authoring import ExerciseAuthoringError, request_exercise_authoring
from learnloop.content.authoring.source_exercise_import import authoring_admission
from learnloop.diagnosis.text_gaps.judges import TextBudget, draft_prerequisite
from learnloop.reader import reader_quick_check as RQC
from learnloop.reader.ai_contracts import ReadingActiveCheck, ReadingQuickCheck
from tests.exercise_authoring_helpers import _item
from tests.generated_content_helpers import AnswerSequence, prerequisite_draft as draft
from tests.reader_guidance_helpers import _setup
from tests.reader_passage_check_helpers import _author, _receipts, _root, _spend


@pytest.mark.parametrize("field", ["concept_title", "concept_description", "learning_object_title",
                                 "learning_object_statement", "edge_rationale"])
def test_blank_prerequisite_is_corrected_before_creation(field):
    client = AnswerSequence(draft(**{field: " \n"}), draft())
    spend = ReviewSpend(SpendCaps(), price_per_million=1)
    context = {"named": "eigenvectors", "asking_learning_objective": {"title": "SVD", "statement": "Explain SVD."}}
    assert draft_prerequisite(TextBudget(spend), client, context) == draft()
    assert len(client.requests) == 2
    assert spend.budget.used.calls == 2 and spend.budget.used.retries == 1


def test_empty_exercise_batch_is_corrected_with_import_admission(tmp_path):
    vault, repo = _setup(tmp_path)
    vault.config.source_service.llm_price_per_million = 1
    good = ExerciseAuthoring(items=[_item()])
    client = AnswerSequence(ExerciseAuthoring(items=[]), good)
    result = request_exercise_authoring(client, ExerciseAuthoringContext(extraction_id="ext1"),
                                       admit=authoring_admission(vault, repo, client, owner_id="import1"))
    assert result == good
    assert len(client.requests) == 2


@pytest.mark.parametrize("bad", [ReadingQuickCheck(question_md=" ", expected_answer_md="A", span_ids=["s1"]),
                                 ReadingQuickCheck(question_md="Q", expected_answer_md=" ", span_ids=["s1"]),
                                 ReadingQuickCheck(question_md="Q", expected_answer_md="A", span_ids=["unknown"])])
def test_passage_check_corrects_bad_content_before_save(tmp_path, bad):
    vault, repo = _setup(tmp_path)
    good = ReadingQuickCheck(question_md="Why orthonormal?", expected_answer_md="Because of the SVD.", span_ids=["s1"])
    client = AnswerSequence(bad, good)
    root = _root(vault, repo)
    row = _author(repo, client, root, spend=_spend(price_per_million=1))
    assert row["question_md"] == good.question_md
    assert len(client.requests) == 2
    receipts = [r for r in _receipts(repo) if r["parent_call_id"] is None]
    assert [r["status"] for r in receipts] == ["failed", "completed"]
    assert receipts[0]["error_type"] == "ContractRejected"
    assert json.loads(receipts[1]["budget_json"])["structured_recovery"]["ordinal"] == 1
    assert _author(repo, client, root, spend=_spend(price_per_million=1))["id"] == row["id"]
    assert len(client.requests) == 2


def test_selection_corrects_blank_question_but_keeps_source_owned_key(tmp_path):
    _, repo = _setup(tmp_path)
    client = AnswerSequence(ReadingActiveCheck(question_md=" "), ReadingActiveCheck(question_md="What comes next?"))
    row = RQC.author_selection_question(repo, client, extraction_id="ext1", anchor_span_ids=["s1"],
                                       style="next_step", spend=_spend(price_per_million=1), owner="job")
    assert row["expected_answer_md"] == "The columns of U and V are orthonormal."
    assert row["answer_basis"] == "source"
    assert len(client.requests) == 2


@pytest.fixture(params=["prerequisite", "exercise", "passage", "selection"])
def content_call(request, tmp_path):
    from learnloop.content.authoring.exercise_authoring import EXERCISE_AUTHORING_CONTRACT
    from learnloop.content.authoring.ai_contracts import exercise_authoring_prompt
    from learnloop.diagnosis.text_gaps.judges import PREREQUISITE_DRAFT_CONTRACT, draft_prompt
    from learnloop.reader.ai_contracts import (
        ReadingActiveContext, ReadingQuickCheckContext, reading_active_prompt, reading_passage_check_prompt,
    )

    vault, repo = _setup(tmp_path)
    family = request.param
    if family == "prerequisite":
        budget = TextBudget(ReviewSpend(SpendCaps(), price_per_million=1))
        context = {"named": "eigenvectors"}
        def call(client):
            with budget.receipts(repo, "draft1"):
                return draft_prerequisite(budget, client, context)
        return SimpleNamespace(call=call, good=draft(), bad=draft(concept_title=" "),
                               error=AIInvalidOutput, prompt=draft_prompt(context),
                               predicate=PREREQUISITE_DRAFT_CONTRACT[0], repo=repo, family=family)
    if family == "exercise":
        vault.config.source_service.llm_price_per_million = 1
        context = ExerciseAuthoringContext(extraction_id="ext1")
        def call(client):
            return request_exercise_authoring(client, context,
                                             admit=authoring_admission(vault, repo, client, owner_id="import1"))
        return SimpleNamespace(call=call, good=ExerciseAuthoring(items=[_item()]), bad=ExerciseAuthoring(items=[]),
                               error=ExerciseAuthoringError, prompt=exercise_authoring_prompt(context),
                               predicate=EXERCISE_AUTHORING_CONTRACT[0], repo=repo, family=family)
    spend = _spend(price_per_million=1)
    if family == "passage":
        root = _root(vault, repo)
        view = RQC.passage_view(repo, extraction_id="ext1", anchor_span_ids=["s1"])
        context = ReadingQuickCheckContext(extraction_id="ext1", section=view)
        return SimpleNamespace(call=lambda client: _author(repo, client, root, spend=spend),
                               good=ReadingQuickCheck(question_md="Why?", expected_answer_md="SVD.", span_ids=["s1"]),
                               bad=ReadingQuickCheck(question_md="", expected_answer_md="SVD.", span_ids=["s1"]),
                               error=RQC.ReaderQuickCheckError, prompt=reading_passage_check_prompt(context),
                               predicate=RQC._passage_contract(view)[0], repo=repo, family=family)
    view = RQC.selection_view(repo, extraction_id="ext1", anchor_span_ids=["s1"], style="next_step")
    context = ReadingActiveContext(extraction_id="ext1", style="next_step", passage=view)
    return SimpleNamespace(
        call=lambda client: RQC.author_selection_question(repo, client, extraction_id="ext1", anchor_span_ids=["s1"],
                                                          style="next_step", spend=spend, owner="job"),
        good=ReadingActiveCheck(question_md="What comes next?"), bad=ReadingActiveCheck(question_md=" "),
        error=RQC.ReaderQuickCheckError, prompt=reading_active_prompt(context),
        predicate=RQC._active_contract(view)[0], repo=repo, family=family,
    )


def test_valid_first_request_and_receipt_stay_ordinary(content_call):
    case = content_call
    client = AnswerSequence(case.good)
    case.call(client)
    assert len(client.requests) == 1
    sent = client.requests[0]
    assert sent.prompt == case.prompt and sent.result_model is type(case.good)
    assert sent.timeout_seconds is None
    assert sent.isolated == (case.family != "exercise")
    (receipt,) = [row for row in call_receipts(case.repo, sent.purpose) if row["parent_call_id"] is None]
    assert receipt["status"] == "completed"
    assert "structured_recovery" not in json.loads(receipt["budget_json"])


def test_recovery_has_exact_safe_suffix_and_separate_persisted_receipts(content_call):
    case = content_call
    client = AnswerSequence(case.bad, case.good)
    case.call(client)
    assert len(client.requests) == 2
    assert client.requests[0].prompt == case.prompt
    assert client.requests[1].prompt == correction_prompt(case.prompt, case.predicate)
    receipts = call_receipts(case.repo, client.requests[0].purpose)
    roots = [row for row in receipts if row["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert json.loads(roots[0]["output_text"]) == case.bad.model_dump(mode="json")
    assert json.loads(roots[1]["budget_json"])["structured_recovery"]["failed"] == case.predicate.name
    with case.repo.connection() as connection:
        rows = [dict(row) for row in connection.execute(
            "SELECT * FROM model_call_receipts WHERE id IN (?, ?)", (roots[0]["id"], roots[1]["id"]))]
    assert len(rows) == 2
    physical = [row for row in receipts if row["parent_call_id"] is not None]
    assert len(physical) == 2
    assert all(event["status"] == "completed" and event["input_tokens"] == 100 for event in physical)


def call_receipts(repo, purpose):
    with repo.connection() as connection:
        return [dict(row) for row in connection.execute(
            "SELECT * FROM model_call_receipts WHERE purpose = ? ORDER BY rowid", (purpose,))]


def test_twice_bad_never_sends_the_queued_third_answer(content_call, request):
    case = content_call
    client = AnswerSequence(case.bad, case.bad, case.good)
    if request.node.callspec.params["content_call"] == "prerequisite":
        # Before the contract a prerequisite draft was accepted as returned: after the correction it still is.
        assert case.call(client) == case.bad
    else:
        with pytest.raises(case.error):
            case.call(client)
    assert len(client.requests) == 2 and client.answers == [case.good]
    with case.repo.connection() as connection:
        assert connection.execute("SELECT count(*) FROM model_work_checkpoints").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM reader_authored_questions").fetchone()[0] == 0


def test_failed_second_answer_propagates_without_a_third(content_call):
    case = content_call
    failure = AIProviderUnavailable("provider failed")
    client = AnswerSequence(case.bad, failure, case.good)
    with pytest.raises(AIProviderUnavailable) as raised:
        case.call(client)
    assert raised.value is failure
    assert len(client.requests) == 2


def test_malformed_correction_keeps_provider_failure_category(content_call):
    case = content_call
    failure = AIInvalidOutput("malformed response")
    client = AnswerSequence(case.bad, failure, case.good)
    with pytest.raises(AIInvalidOutput) as raised:
        case.call(client)
    assert raised.value.__cause__ is failure
    assert len(client.requests) == 2 and client.answers == [case.good]


def test_actual_usage_exhausts_original_budget_before_correction(content_call):
    case = content_call
    client = AnswerSequence(case.bad, case.good, input_tokens=10_000_000)
    with pytest.raises((SpendLimitExceeded, RQC.PassageCheckRefused)):
        case.call(client)
    assert len(client.requests) == 1 and client.answers == [case.good]


def test_expired_original_deadline_sends_no_correction(content_call, monkeypatch):
    import time

    case = content_call
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    client = AnswerSequence(case.bad, case.good, after_send=lambda: now.__setitem__(0, now[0] + 2))
    client.profile = SimpleNamespace(timeout_seconds=1)
    with pytest.raises(case.error):
        case.call(client)
    assert len(client.requests) == 1


def test_correction_receives_only_remaining_time(content_call, monkeypatch):
    import time

    case = content_call
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    client = AnswerSequence(case.bad, case.good, after_send=lambda: now.__setitem__(0, now[0] + 0.25))
    client.profile = SimpleNamespace(timeout_seconds=1)
    case.call(client)
    assert client.requests[0].timeout_seconds is None
    assert client.requests[1].timeout_seconds == 0.75


def test_enclosing_physical_gate_still_refuses_cancelled_correction(content_call):
    from learnloop.ai.execution import gate_model_requests
    from learnloop.ai.spend import MeteredRequestGate

    case = content_call
    cancelled = [False]
    client = AnswerSequence(case.bad, case.good, after_send=lambda: cancelled.__setitem__(0, True))
    gate = MeteredRequestGate(limit_usd=1, price_per_token=lambda _: 0.000001,
                              is_subscription=lambda _: False, cancelled=lambda: cancelled[0])
    with gate_model_requests(gate), pytest.raises(SpendCancelled):
        case.call(client)
    assert len(client.requests) == 1 and gate.admitted == 1


@pytest.mark.parametrize("first", ["bad", "truncated"])
def test_passage_truncation_and_contract_share_existing_two_call_cap(tmp_path, first):
    vault, repo = _setup(tmp_path)
    bad = ReadingQuickCheck(question_md="", expected_answer_md="A", span_ids=["s1"])
    cut = AIOutputTruncated("cut off")
    good = ReadingQuickCheck(question_md="Q", expected_answer_md="A", span_ids=["s1"])
    client = AnswerSequence(*([bad, cut] if first == "bad" else [cut, bad]), good)
    with pytest.raises((AIOutputTruncated, RQC.PassageCheckRefused)):
        _author(repo, client, _root(vault, repo), spend=_spend(price_per_million=1))
    assert len(client.requests) == 2 and client.answers == [good]


@pytest.mark.parametrize("limit", [1, 2])
def test_passage_daily_limit_counts_rejected_answers(tmp_path, limit):
    vault, repo = _setup(tmp_path)
    bad = ReadingQuickCheck(question_md="", expected_answer_md="A", span_ids=["s1"])
    good = ReadingQuickCheck(question_md="Q", expected_answer_md="A", span_ids=["s1"])
    client = AnswerSequence(bad, good)
    invoke = lambda: _author(repo, client, _root(vault, repo), clock=None,
                             spend=_spend(price_per_million=1, max_checks_per_day=limit))
    if limit == 1:
        with pytest.raises(RQC.PassageCheckRefused, match="Today's quick checks"):
            invoke()
    else:
        invoke()
    assert len(client.requests) == limit


def test_a_twice_blank_prerequisite_ends_where_it_ended_before_the_contract():
    """After the one correction the draft is returned as the model gave it, as before step 8 (no failure)."""

    blank = draft(concept_title=" \n")
    client = AnswerSequence(blank, blank, draft())
    spend = ReviewSpend(SpendCaps(), price_per_million=1)
    context = {"named": "eigenvectors", "asking_learning_objective": {"title": "SVD", "statement": "Explain SVD."}}
    assert draft_prerequisite(TextBudget(spend), client, context) == blank
    assert len(client.requests) == 2 and spend.budget.used.calls == 2


def test_prerequisite_retry_cap_refuses_second_request():
    spend = ReviewSpend(SpendCaps(max_retries=0), price_per_million=1)
    client = AnswerSequence(draft(concept_title=""), draft())
    with pytest.raises(SpendLimitExceeded) as raised:
        draft_prerequisite(TextBudget(spend), client, {"named": "eigenvectors"})
    assert raised.value.rule == "max_retries"
    assert len(client.requests) == 1


@pytest.mark.parametrize("cap, expected_requests", [(4, 4), (2, 2)])
def test_provider_schema_repairs_keep_their_own_rule_and_original_budget(monkeypatch, tmp_path, cap, expected_requests):
    from learnloop.ai.providers.openai_chat import OpenAIChatProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai

    bad = draft(concept_title=" ")
    sdk = install_fake_openai(monkeypatch, "not json", bad.model_dump_json(), "not json", draft().model_dump_json())
    monkeypatch.setenv("GENERATED_TEST_KEY", "test-double")
    client = OpenAIChatProviderClient("fake", AIProviderConfig(
        type="openai_chat", base_url="https://example.invalid", api_key_env="GENERATED_TEST_KEY",
        model="test", response_format="json_schema", timeout_seconds=40,
    ))
    spend = ReviewSpend(SpendCaps(max_calls=cap, max_retries=3, max_total_tokens=1_000_000), price_per_million=1)
    budget = TextBudget(spend)
    _, repo = _setup(tmp_path)
    with budget.receipts(repo, "draft1"):
        if cap == 4:
            assert draft_prerequisite(budget, client, {"named": "eigenvectors"}) == draft()
        else:
            with pytest.raises(SpendLimitExceeded):
                draft_prerequisite(budget, client, {"named": "eigenvectors"})
    assert len(sdk.instances[0].requests) == expected_requests
    assert spend.budget.used.calls == expected_requests
    assert spend.budget.used.retries == expected_requests - 1
    with repo.connection() as connection:
        physical = connection.execute("SELECT status FROM model_call_receipts WHERE parent_call_id IS NOT NULL").fetchall()
    assert len(physical) == expected_requests


@pytest.mark.parametrize("family", ["prerequisite", "passage"])
def test_cancellation_before_reask_sends_nothing_more(tmp_path, family):
    cancelled = [False]
    after = lambda: cancelled.__setitem__(0, True)
    if family == "prerequisite":
        client = AnswerSequence(draft(concept_title=""), draft(), after_send=after)
        budget = TextBudget(ReviewSpend(SpendCaps(), price_per_million=1, cancelled=lambda: cancelled[0]))
        invoke = lambda: draft_prerequisite(budget, client, {"named": "eigenvectors"})
    else:
        vault, repo = _setup(tmp_path)
        client = AnswerSequence(ReadingQuickCheck(question_md="", expected_answer_md="A", span_ids=["s1"]),
                                ReadingQuickCheck(question_md="Q", expected_answer_md="A", span_ids=["s1"]),
                                after_send=after)
        root = _root(vault, repo)
        invoke = lambda: _author(repo, client, root, spend=_spend(price_per_million=1, cancelled=lambda: cancelled[0]))
    with pytest.raises(SpendCancelled):
        invoke()
    assert len(client.requests) == 1


@pytest.mark.parametrize("partial", [False, True])
def test_exercises_keep_partial_batches_but_correct_all_blank_keys(tmp_path, partial):
    vault, repo = _setup(tmp_path)
    vault.config.source_service.llm_price_per_million = 1
    good = ExerciseAuthoring(items=[_item()])
    first = ExerciseAuthoring(items=[_item(expected_answer_md=" "), *([_item()] if partial else [])])
    client = AnswerSequence(first, good)
    result = request_exercise_authoring(client, ExerciseAuthoringContext(extraction_id="ext1"),
                                       admit=authoring_admission(vault, repo, client, owner_id="import1"))
    assert result == (first if partial else good)
    assert len(client.requests) == (1 if partial else 2)


def test_ungated_reader_exercise_import_remains_unadopted():
    bad = ExerciseAuthoring(items=[])
    client = AnswerSequence(bad, ExerciseAuthoring(items=[_item()]))
    assert request_exercise_authoring(client, ExerciseAuthoringContext(extraction_id="ext1")) == bad
    assert len(client.requests) == 1


def test_active_why_step_corrects_missing_answer(tmp_path):
    _, repo = _setup(tmp_path)
    client = AnswerSequence(ReadingActiveCheck(question_md="Why?"),
                            ReadingActiveCheck(question_md="Why?", expected_answer_md="Because of the SVD."))
    row = RQC.author_selection_question(repo, client, extraction_id="ext1", anchor_span_ids=["s1"],
                                       style="why_step", spend=_spend(price_per_million=1), owner="job")
    assert row["expected_answer_md"] == "Because of the SVD."
    assert row["answer_basis"] == "model" and len(client.requests) == 2


def test_prerequisite_without_asking_objective_does_not_owe_edge_prose():
    good = draft(edge_rationale="")
    client = AnswerSequence(good)
    budget = TextBudget(ReviewSpend(SpendCaps(), price_per_million=1))
    assert draft_prerequisite(budget, client, {"named": "eigenvectors", "asking_learning_objective": None}) == good
    assert len(client.requests) == 1
