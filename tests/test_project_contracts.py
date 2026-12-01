"""Project stages ask once more for an incomplete parsed answer, then end as they did before."""

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from learnloop.ai.errors import AIInterrupted, AIInvalidOutput, AIProviderUnavailable
from learnloop.ai.structured_contracts import correction_prompt, recovery_note
from learnloop.projects.ai_contracts import (
    ClosedBookAnswers, ClosedBookContext, ProbeCandidates, ProbeGrades, ProbeGradingContext,
    closed_book_prompt, probe_authoring_prompt, probe_grading_prompt,
)
from learnloop.projects.answer_contracts import candidate_contract, closed_book_contract, grade_contract
from learnloop.projects.capture import load_bundle
from learnloop.projects.probes import (
    GenerationError, authoring_context, grade_items, grade_responses, record_response,
)
from tests.project_contract_helpers import (
    ProjectSequence, answers, candidates, captured_project, generate, grades, paid_routes, roots,
)
from tests.project_support import clock_at


@pytest.mark.parametrize("stage,bad", [
    (0, ProbeCandidates()), (1, ClosedBookAnswers()), (2, ProbeGrades()),
])
def test_incomplete_stage_is_corrected_before_completion(tmp_path, stage, bad):
    captured = captured_project(tmp_path)
    sequence = [candidates(), answers(), grades()]
    sequence.insert(stage, bad)
    fake = ProjectSequence(*sequence)
    report, paid = generate(captured, fake)
    assert len(fake.requests) == 4
    assert report.status == "complete"
    assert captured[2].diff("diff")["probe_status"] == "generated"
    assert paid.summary()["candidates"] == 1
    assert paid.summary()["retries"] == 1
    receipts = roots(captured[2])
    assert [row["status"] for row in receipts] == [
        "failed" if index == stage else "completed" for index in range(4)
    ]
    assert receipts[stage]["error_type"] == "ContractRejected"
    assert receipts[stage]["output_text"] is not None
    predicate = [candidate_contract(1), closed_book_contract(["q0"]), grade_contract(["q0"])][stage][0]
    assert fake.requests[stage + 1].prompt == correction_prompt(fake.requests[stage].prompt, predicate)
    assert recovery_note(receipts[stage + 1]["budget_json"]) == {
        "request_key": None, "failed": predicate.name, "ordinal": 1,
    }
    assert json.loads(receipts[stage + 1]["disclosure_json"])["bytes_sent"] == len(
        fake.requests[stage + 1].prompt.encode())
    physical = [row for row in captured[2].receipts() if row["parent_call_id"] is not None]
    assert len(physical) == 4
    assert all(row["status"] == "completed" and row["input_tokens"] == 100 and row["output_tokens"] == 20
               for row in physical)


@pytest.mark.parametrize("stage,bad,pending", [
    (0, ProbeCandidates(), None), (1, ClosedBookAnswers(), "pending_closed_book"),
    (2, ProbeGrades(), "pending_closed_book_grade"),
])
def test_two_bad_answers_end_as_before_without_a_third_send(tmp_path, stage, bad, pending):
    # After the correction each stage ends as it did before contracts: an empty candidate batch settles the diff
    # under_probed; incomplete answers and grades fail with the stage's own error and stay pending.
    captured = captured_project(tmp_path)
    sequence = [candidates(), answers(), grades()]
    sequence[stage:stage] = [bad, bad]
    fake = ProjectSequence(*sequence)
    report, _paid = generate(captured, fake)
    assert len(fake.requests) == stage + 2
    assert fake.answers
    if stage == 0:
        assert_under_probed(report, captured)
    else:
        assert report.status == "partial"
        assert "GenerationError" in report.diffs[0]["error"]
        assert captured[2].diff("diff")["probe_status"] == "pending"
        assert {row["status"] for row in captured[2].probes_for_diff("diff")} == {pending}
    assert [row["status"] for row in roots(captured[2])][-2:] == ["failed", "failed"]


def assert_under_probed(report, captured):
    assert report.status == "complete"
    assert captured[2].diff("diff")["probe_status"] == "under_probed"
    assert captured[2].all_probes() == []


@pytest.mark.parametrize("subscription", [False, True])
@pytest.mark.parametrize("caps", [{"max_retries": 0}, {"max_calls": 1}])
def test_correction_needs_the_existing_call_and_retry_slots(tmp_path, subscription, caps):
    captured = captured_project(tmp_path)
    fake = ProjectSequence(ProbeCandidates(), candidates())
    report, paid = generate(captured, fake, subscription=subscription, **caps)
    # The refused correction leaves the empty batch, which settles as before.
    assert_under_probed(report, captured)
    assert len(fake.requests) == 1 and paid.summary()["retries"] == 0
    assert len(roots(captured[2])) == 1 and roots(captured[2])[0]["status"] == "failed"


@pytest.mark.parametrize("cap", ["max_total_tokens", "max_estimated_usd"])
def test_correction_estimate_includes_suffix_and_uses_remaining_money(tmp_path, cap):
    from learnloop.projects.capture import estimate_tokens

    captured = captured_project(tmp_path)
    root, config, _store, diff = captured
    prompt = probe_authoring_prompt(authoring_context(load_bundle(root, diff["bundle_hash"]),
                                                     repo_name="Synthetic", config=config))
    tokens = estimate_tokens(prompt) + 100
    # Two original prompts fit exactly; the corrective suffix must not fit.
    value = 2 * tokens if cap == "max_total_tokens" else 2 * tokens / 1_000_000
    fake = ProjectSequence(ProbeCandidates(), candidates())
    report, _paid = generate(captured, fake, **{cap: value})
    assert_under_probed(report, captured)
    assert len(fake.requests) == 1 and len(roots(captured[2])) == 1


def test_cancellation_prevents_correction(tmp_path):
    captured = captured_project(tmp_path)
    cancelled = [False]
    fake = ProjectSequence(ProbeCandidates(), candidates(), after_send=lambda: cancelled.__setitem__(0, True))
    report, _paid = generate(captured, fake, cancelled=lambda: cancelled[0])
    assert report.status == "cancelled" and len(fake.requests) == 1
    assert roots(captured[2])[0]["status"] == "failed"


@pytest.mark.parametrize("elapsed", [3, 11])
def test_correction_uses_remaining_configured_time(tmp_path, monkeypatch, elapsed):
    moment = [0]
    monkeypatch.setattr("learnloop.projects.ai_runtime.time", SimpleNamespace(monotonic=lambda: moment[0]))
    fake = ProjectSequence(ProbeCandidates(), candidates(), answers(), grades(),
                           after_send=lambda: moment.__setitem__(0, elapsed))
    fake.profile = SimpleNamespace(timeout_seconds=10)
    report, _paid = generate(captured_project(tmp_path), fake)
    assert fake.requests[0].timeout_seconds is None
    if elapsed > 10:
        assert report.status == "complete" and len(fake.requests) == 1
        assert report.diffs[0].get("error") is None
    else:
        assert report.status == "complete" and len(fake.requests) == 4
        assert fake.requests[1].timeout_seconds == 7


@pytest.mark.parametrize("error", [
    AIInvalidOutput("malformed correction"), AIProviderUnavailable("provider failed"), AIInterrupted("cancelled"),
])
def test_a_failed_correction_leaves_the_first_answer(tmp_path, error):
    # The correction was the only new request: its failure ends where the empty batch did before (under_probed),
    # except a cancellation, the caller's own stop.
    captured = captured_project(tmp_path)
    fake = ProjectSequence(ProbeCandidates(), error, candidates())
    report, _paid = generate(captured, fake)
    assert len(fake.requests) == 2
    if isinstance(error, AIInterrupted):
        assert report.status == "cancelled" and captured[2].all_probes() == []
    else:
        assert_under_probed(report, captured)


@pytest.mark.parametrize("stage", [0, 1, 2])
def test_completed_correction_stage_survives_resume_without_repayment(tmp_path, stage):
    captured = captured_project(tmp_path)
    sequence = [candidates(), answers(), grades()]
    sequence.insert(stage, [ProbeCandidates(), ClosedBookAnswers(), ProbeGrades()][stage])
    fake = ProjectSequence(*sequence)
    report, _paid = generate(captured, fake, max_calls=stage + 2)
    assert report.status == ("over_budget" if stage < 2 else "complete")
    before = captured[2].all_probes()
    resumed = ProjectSequence(*[candidates(), answers(), grades()][stage + 1:])
    report, _paid = generate(captured, resumed)
    assert report.status == "complete"
    assert len(resumed.requests) == 2 - stage
    assert [row["id"] for row in captured[2].all_probes()] == [row["id"] for row in before]


def test_valid_first_prompts_and_negative_results_are_preserved(tmp_path):
    captured = captured_project(tmp_path)
    root, config, store, diff = captured
    blank = answers().model_copy(update={"answers": [answers().answers[0].model_copy(update={"answer": ""})]})
    fake = ProjectSequence(candidates(), blank, grades())
    report, paid = generate(captured, fake)
    assert report.status == "complete" and paid.summary()["retries"] == 0
    probe = store.all_probes()[0]
    expected = [
        probe_authoring_prompt(authoring_context(load_bundle(root, diff["bundle_hash"]),
                                                repo_name="Synthetic", config=config)),
        closed_book_prompt(ClosedBookContext(questions=[{"id": "q0", "question": probe["question"]}])),
        probe_grading_prompt(ProbeGradingContext(items=[{
            "id": "q0", "question": probe["question"], "reference_answer": probe["reference_answer"],
            "evidence": [{k: v for k, v in json.loads(probe["citations_json"])[0].items() if k != "rationale"}],
            "answer": "",
        }])),
    ]
    assert [request.prompt for request in fake.requests] == expected
    assert [request.result_model for request in fake.requests] == [ProbeCandidates, ClosedBookAnswers, ProbeGrades]
    assert all(request.timeout_seconds is None and not request.isolated for request in fake.requests)
    assert all(row["status"] == "completed" and recovery_note(row["budget_json"]) is None for row in roots(store))
    assert probe["closed_book_answer"] == "" and probe["status"] == "survivor"


@pytest.mark.parametrize("field,value,validity", [
    ("question", " ", "empty"), ("reference_answer", "", "empty"), ("citations", [], "no_citation"),
])
def test_candidate_contract_does_not_override_local_validity(tmp_path, field, value, validity):
    captured = captured_project(tmp_path)
    bad = ProbeCandidates(candidates=[candidates().candidates[0].model_copy(update={field: value})])
    fake = ProjectSequence(bad)
    report, paid = generate(captured, fake)
    assert report.status == "complete" and paid.summary()["calls"] == 1
    assert captured[2].diff("diff")["probe_status"] == "under_probed"
    assert captured[2].all_probes()[0]["validity"] == validity


@pytest.mark.parametrize("stage", [1, 2])
@pytest.mark.parametrize("shape", ["duplicate", "unknown", "extra"])
def test_coverage_checks_duplicates_and_unknown_ids(tmp_path, stage, shape):
    captured = captured_project(tmp_path)
    good = answers() if stage == 1 else grades()
    field = "answers" if stage == 1 else "grades"
    row = getattr(good, field)[0]
    unknown = row.model_copy(update={"id": "unsupplied"})
    rows = {"duplicate": [row, row], "unknown": [unknown], "extra": [row, unknown]}[shape]
    sequence = [candidates(), answers(), grades()]
    sequence.insert(stage, good.model_copy(update={field: rows}))
    fake = ProjectSequence(*sequence)
    report, _paid = generate(captured, fake)
    assert report.status == "complete"
    if stage == 2 and shape == "extra":
        # The grade stage reads only the supplied ids, as before: an extra unique grade is no reason to ask again.
        assert len(fake.requests) == 3 and all(row["status"] == "completed" for row in roots(captured[2]))
    else:
        assert len(fake.requests) == 4
        assert roots(captured[2])[stage]["error_type"] == "ContractRejected"


def test_owner_answer_grading_corrects_without_losing_the_response(tmp_path):
    captured = captured_project(tmp_path)
    store = captured[2]
    generate(captured, ProjectSequence(candidates(), answers(), grades()))
    response = record_response(store, store.all_probes()[0]["id"], kind="answer", answer="Doubles x", clock=clock_at(8))
    good = ProbeGrades(grades=[grades().grades[0].model_copy(update={"id": "a1"})])
    fake = ProjectSequence(ProbeGrades(), good)
    paid, routes = paid_routes(store, fake)
    result = grade_responses(store, paid, routes["grading"], clock=clock_at(8))
    assert result[0]["status"] == "graded" and result[0]["score"] == 0
    assert store.response(response["id"])["answer"] == "Doubles x"
    assert len(fake.requests) == 2 and paid.summary()["candidates"] == 0
    assert grade_responses(store, paid, routes["grading"], clock=clock_at(8)) == []
    assert len(fake.requests) == 2


@pytest.mark.parametrize("subscription", [False, True])
@pytest.mark.parametrize("limit", [2, 4])
def test_schema_repair_remains_independent_and_receipted(tmp_path, monkeypatch, subscription, limit):
    from learnloop.ai.providers.openrouter import OpenRouterProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai

    sdk = install_fake_openai(monkeypatch, "not json", ProbeGrades().model_dump_json(),
                              "still not json", grades().model_dump_json(),
                              usages=[{"prompt_tokens": 10, "completion_tokens": 5}] * 4)
    monkeypatch.setenv("TEST_PROJECT_KEY", "fake")
    client = OpenRouterProviderClient("fake", AIProviderConfig(
        type="openrouter", model="fake-model", api_key_env="TEST_PROJECT_KEY"))
    store = captured_project(tmp_path)[2]
    paid, routes = paid_routes(store, client, subscription=subscription, max_calls=limit, max_retries=3)
    route = replace(routes["grading"], output_tokens=1000)
    items = [{"key": "q0", "question": "Question", "reference_answer": "Key", "citations": [], "answer": "No idea"}]
    if not subscription and limit == 2:
        # The refused correction leaves the empty grades to the stage's own check, as before.
        with pytest.raises(GenerationError, match="no grade for q0"):
            grade_items(paid, route, items, diff_id="diff", stage="closed_book_grading")
        assert len(sdk.instances[0].requests) == 2
    else:
        assert grade_items(paid, route, items, diff_id="diff", stage="closed_book_grading")["q0"].score == 0
        assert len(sdk.instances[0].requests) == 4
        assert paid.summary()["admitted_calls"] == (2 if subscription else 4)
        assert paid.summary()["retries"] == (1 if subscription else 3)
    physical = [row for row in store.receipts() if row["parent_call_id"] is not None]
    assert len(physical) == len(sdk.instances[0].requests)
    assert all(row["status"] == "completed" and row["input_tokens"] == 10 for row in physical)
