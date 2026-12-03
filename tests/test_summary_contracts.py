"""A teach-back summary with the learner's words owes a point or quote: asked once more, then saved as before."""

import json
from types import SimpleNamespace

import pytest

from learnloop.ai.errors import AIInterrupted, AIInvalidOutput, AIProviderUnavailable
from learnloop.ai.execution import report_call_usage
from learnloop.ai.structured_contracts import correction_prompt, recovery_note
from learnloop.daily_plan import router_teach_back as tb
from tests.router_r2c_teach_back_helpers import TRANSCRIPT
from tests.summary_contract_helpers import GOOD, answer, receipts, summary_case


@pytest.mark.parametrize("bad", [answer(), answer(learner_words=[" \t\n"])])
def test_empty_summary_is_corrected_before_saving(tmp_path, bad):
    env, runtime, fake, attempt, key = summary_case(tmp_path, bad, GOOD)
    result = tb.summarize(env.vault, env.repository, attempt, runtime=runtime)
    assert len(fake.requests) == 2
    assert result["learner_words"] == GOOD.learner_words
    assert env.repository.model_checkpoint(key)["result"] == result
    roots = [row for row in receipts(env) if row["parent_call_id"] is None]
    assert [row["status"] for row in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert roots[0]["output_text"] == bad.model_dump_json()
    assert fake.requests[1].prompt == correction_prompt(fake.requests[0].prompt, tb.summary_contract(TRANSCRIPT)[0])
    assert recovery_note(roots[1]["budget_json"]) == {
        "request_key": key, "failed": "summary_content", "ordinal": 1,
    }
    physical = [row for row in receipts(env) if row["parent_call_id"] is not None]
    assert len(physical) == 2
    assert all(row["status"] == "completed" and row["input_tokens"] == 100 and row["output_tokens"] == 20
               for row in physical)
    assert all(json.loads(row["budget_json"])["router_reserved_usd"] > 0 for row in physical)
    assert {row["owner_id"] for row in receipts(env)} == {attempt}
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
    assert len(fake.requests) == 2


def test_a_saved_empty_summary_is_reused_free(tmp_path):
    env, runtime, fake, attempt, key = summary_case(tmp_path, GOOD)
    env.repository.save_model_checkpoint(key, purpose=tb.PURPOSE, result=answer().model_dump())
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
    assert fake.requests == [] and receipts(env) == []
    assert env.repository.model_checkpoint(key)["result"] == answer().model_dump()


def empty_saved(env, key, result):
    assert all(result[name] == [] for name in tb.TeachBackSummary.model_fields)
    assert env.repository.model_checkpoint(key)["result"] == result


@pytest.mark.parametrize("field", list(tb.TeachBackSummary.model_fields))
def test_one_nonempty_list_is_valid_and_first_request_keeps_its_identity(tmp_path, field):
    good = answer(**{field: ["  no vector  is redundant  "]})
    env, runtime, fake, attempt, key = summary_case(tmp_path, good)
    result = tb.summarize(env.vault, env.repository, attempt, runtime=runtime)
    assert result[field] == ["no vector is redundant"]
    assert all(result[name] == [] for name in tb.TeachBackSummary.model_fields if name != field)
    [request] = fake.requests
    assert request.prompt == tb.summary_prompt(env.vault.learning_objects["lo_m1"].title, "partly correct", TRANSCRIPT)
    assert request.result_model is tb.TeachBackSummary
    assert request.timeout_seconds == tb.TIMEOUT_SECONDS and request.isolated is True
    assert request.workspace is None and request.images == ()
    assert all(row["status"] == "completed" and recovery_note(row["budget_json"]) is None for row in receipts(env))
    assert env.repository.model_checkpoint(key)["result"] == result


def test_two_empty_answers_save_the_clipped_empty_summary_without_a_third_send(tmp_path):
    bad = answer(learner_words=[" \t\n"])
    env, runtime, fake, attempt, key = summary_case(tmp_path, answer(), bad, GOOD)
    empty_saved(env, key, tb.summarize(env.vault, env.repository, attempt, runtime=runtime))
    assert len(fake.requests) == 2 and fake.answers == [GOOD]
    roots = [row for row in receipts(env) if row["parent_call_id"] is None]
    assert [row["error_type"] for row in roots] == ["ContractRejected", "ContractRejected"]
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
    assert len(fake.requests) == 2


def test_a_dialogue_without_the_learners_words_may_have_an_empty_summary(tmp_path):
    env, runtime, fake, attempt, key = summary_case(tmp_path, answer(), GOOD)
    silent = ("# Teach-back transcript\n\n## Opening explanation\n\n\n\n## Follow-up 1\n\n"
              "**Student asked:** Why?\n\n*(no answer recorded)*\n")
    assert not tb.learner_spoke(silent) and tb.learner_spoke(TRANSCRIPT)
    with env.repository.connection() as connection:
        connection.execute("UPDATE practice_attempts SET learner_answer_md=? WHERE id=?", (silent, attempt))
        connection.commit()
    empty_saved(env, key, tb.summarize(env.vault, env.repository, attempt, runtime=runtime))
    assert len(fake.requests) == 1
    assert all(row["status"] == "completed" for row in receipts(env))


def test_points_outside_the_display_limits_do_not_make_an_empty_summary_usable(tmp_path):
    bad = answer(explained_correctly=[""] * tb.MAX_POINTS + ["discarded point"], learner_words=[""] * 3 + ["discarded quote"])
    env, runtime, fake, attempt, _key = summary_case(tmp_path, bad, GOOD)
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime)["learner_words"] == GOOD.learner_words
    assert len(fake.requests) == 2


@pytest.mark.parametrize("error", [AIInvalidOutput("bad JSON"), AIProviderUnavailable("offline"), AIInterrupted("cancelled")])
def test_a_failed_correction_leaves_the_first_answer(tmp_path, error):
    # The correction was the only new request: its failure ends where the first answer did before it existed (saved,
    # clipped), except a cancellation, which is the caller's own stop.
    env, runtime, fake, attempt, key = summary_case(tmp_path, answer(), error, GOOD)
    result = tb.summarize(env.vault, env.repository, attempt, runtime=runtime)
    assert len(fake.requests) == 2 and fake.answers == [GOOD]
    if isinstance(error, AIInterrupted):
        assert result is None and env.repository.model_checkpoint(key) is None
    else:
        empty_saved(env, key, result)
    roots = [row for row in receipts(env) if row["parent_call_id"] is None]
    assert roots[-1]["error_type"] == type(error).__name__
    assert roots[-1]["status"] == ("interrupted" if isinstance(error, AIInterrupted) else "failed")


def test_daily_budget_refuses_correction_before_physical_send(tmp_path):
    env, runtime, fake, attempt, key = summary_case(
        tmp_path, answer(), GOOD, toml="[router]\nmax_daily_cost_usd = 0.0015\n",
        after_send=lambda: report_call_usage({"cost": 0.001}),
    )
    fake.estimated_cost = lambda tokens: 0.001
    empty_saved(env, key, tb.summarize(env.vault, env.repository, attempt, runtime=runtime))
    assert len(fake.requests) == 1 and fake.answers == [GOOD]
    physical = [row for row in receipts(env) if row["parent_call_id"] is not None]
    assert len(physical) == 1 and physical[0]["cost"] == 0.001
    roots = [row for row in receipts(env) if row["parent_call_id"] is None]
    assert [row["error_type"] for row in roots] == ["ContractRejected", "SpendRefused"]


@pytest.mark.parametrize("elapsed", [3, tb.TIMEOUT_SECONDS + 1])
def test_correction_uses_one_deadline(tmp_path, monkeypatch, elapsed):
    moment = [0.0]
    monkeypatch.setattr(tb, "time", SimpleNamespace(monotonic=lambda: moment[0]))
    env, runtime, fake, attempt, key = summary_case(
        tmp_path, answer(), GOOD, after_send=lambda: moment.__setitem__(0, elapsed),
    )
    result = tb.summarize(env.vault, env.repository, attempt, runtime=runtime)
    assert fake.requests[0].timeout_seconds == tb.TIMEOUT_SECONDS
    if elapsed < tb.TIMEOUT_SECONDS:
        assert result["learner_words"] == GOOD.learner_words
        assert fake.requests[1].timeout_seconds == tb.TIMEOUT_SECONDS - elapsed
    else:
        empty_saved(env, key, result)
        assert len(fake.requests) == 1


def test_regrade_between_requests_refuses_recovery(tmp_path):
    env, runtime, fake, attempt, key = summary_case(tmp_path, answer(), GOOD)

    def regrade():
        with env.repository.connection() as connection:
            connection.execute("UPDATE practice_attempts SET correctness=1.0 WHERE id=?", (attempt,))
            connection.commit()

    fake.after_send = regrade
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
    assert len(fake.requests) == 1 and env.repository.model_checkpoint(key) is None


def test_a_saved_empty_summary_enters_the_card_as_before(tmp_path):
    from learnloop.learner_protection import Withheld

    env, runtime, fake, attempt, key = summary_case(tmp_path, GOOD)
    saved = tb.summarize(env.vault, env.repository, attempt, runtime=runtime)
    env.repository.discard_model_checkpoint(key, result=saved)
    env.repository.save_model_checkpoint(key, purpose=tb.PURPOSE, result={**saved, **answer().model_dump()})
    with env.repository.connection() as connection:
        [shown] = tb.summaries_for(connection, ["lo_m1"], before="2026-10-12T00:00:00Z",
                                   withheld=Withheld(), titles={"lo_m1": "Bases"})
    assert shown["attempt_id"] == attempt
    assert len(fake.requests) == 1


def test_blank_transcript_owes_no_summary(tmp_path):
    env, runtime, fake, attempt, key = summary_case(tmp_path, GOOD)
    with env.repository.connection() as connection:
        connection.execute("UPDATE practice_attempts SET learner_answer_md=' ' WHERE id=?", (attempt,))
        connection.commit()
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
    assert fake.requests == [] and receipts(env) == [] and env.repository.model_checkpoint(key) is None


def test_correction_reservation_includes_the_suffix(tmp_path):
    env, runtime, fake, attempt, key = summary_case(
        tmp_path, answer(), GOOD, after_send=lambda: report_call_usage({"cost": 0.001}),
    )
    prompt = tb.summary_prompt(env.vault.learning_objects["lo_m1"].title, "partly correct", TRANSCRIPT)
    original_tokens = (len(prompt.encode()) + 3) // 4
    env.vault.config.router.max_daily_cost_usd = 0.001 + original_tokens / 1000
    estimates = []

    def estimate(tokens):
        estimates.append(tokens)
        return tokens / 1000

    fake.estimated_cost = estimate
    empty_saved(env, key, tb.summarize(env.vault, env.repository, attempt, runtime=runtime))
    assert estimates[0] == original_tokens and estimates[1] > original_tokens
    assert len(fake.requests) == 1


@pytest.mark.parametrize("cap,expected", [(5.0, 4), (0.025, 2)])
def test_schema_repairs_have_their_own_rule_inside_the_same_guard(tmp_path, monkeypatch, cap, expected):
    from learnloop.ai.providers.openrouter import OpenRouterProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai

    sdk = install_fake_openai(monkeypatch, "not json", answer().model_dump_json(),
                              "still not json", GOOD.model_dump_json(),
                              usages=[{"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.01}] * 4)
    monkeypatch.setenv("TEST_SUMMARY_KEY", "fake")
    client = OpenRouterProviderClient("fake", AIProviderConfig(
        type="openrouter", model="fake-model", api_key_env="TEST_SUMMARY_KEY"))
    client.estimated_cost = lambda tokens: 0.01
    env, runtime, _fake, attempt, key = summary_case(tmp_path, toml=f"[router]\nmax_daily_cost_usd = {cap}\n")
    runtime.models.llm = client
    result = tb.summarize(env.vault, env.repository, attempt, runtime=runtime)
    assert len(sdk.instances[0].requests) == expected
    if expected == 4:
        assert result["learner_words"] == GOOD.learner_words
        assert env.repository.model_checkpoint(key)["result"] == result
        assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
        assert len(sdk.instances[0].requests) == 4
    else:
        empty_saved(env, key, result)
    physical = [row for row in receipts(env) if row["parent_call_id"] is not None]
    assert len(physical) == expected
    assert all(row["status"] == "completed" and row["input_tokens"] == 10 and row["output_tokens"] == 5
               and row["cost"] == 0.01 for row in physical)
    assert all(json.loads(row["budget_json"])["router_reserved_usd"] == 0.01 for row in physical)
    roots = [row for row in receipts(env) if row["parent_call_id"] is None]
    assert roots[0]["error_type"] == "ContractRejected"
    assert recovery_note(roots[1]["budget_json"])["request_key"] == key


def test_protection_is_reread_before_correction(tmp_path, monkeypatch):
    from learnloop import learner_protection as protection

    withheld = [protection.Withheld()]
    monkeypatch.setattr(protection, "withheld_items", lambda vault, repository: withheld[0])
    env, runtime, fake, attempt, key = summary_case(
        tmp_path, answer(), GOOD,
        after_send=lambda: withheld.__setitem__(0, protection.Withheld(reasons={"pi_m1a": protection.WITHHELD_EXAM})),
    )
    assert tb.summarize(env.vault, env.repository, attempt, runtime=runtime) is None
    assert len(fake.requests) == 1 and env.repository.model_checkpoint(key) is None
