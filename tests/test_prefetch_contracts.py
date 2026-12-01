"""Prefetch validation must happen before a reusable paid answer is saved."""
import pytest

from learnloop.ai.structured_contracts import recovery_note
from learnloop.figures import prefetch as PF
from tests.figure_fixtures import EXTRACTION
from tests.figures_prefetch_helpers import env_for, make_vault
from tests.generated_content_helpers import AnswerSequence
from tests.path_contract_helpers import receipts


def test_invalid_prefetch_answer_is_corrected_and_receipted(tmp_path):
    _paths, repo, vault = make_vault(tmp_path)
    bad = PF.PrefetchSectionOutputV1(blocks=[PF.PrefetchBlockV1(block="unknown", goal="", p_open=.5)])
    good = PF.PrefetchSectionOutputV1(blocks=[])
    client = AnswerSequence(bad, good)
    client.provider_type = "chatgpt_plan"
    env = env_for(vault, repo, judge=client)
    assert PF.judge_section(env, EXTRACTION, "u54") == []
    assert len(client.requests) == 2
    roots = [r for r in receipts(repo, PF.JUDGE_TASK) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert recovery_note(roots[1]["budget_json"])["ordinal"] == 1
    assert client.requests[1].prompt.startswith(client.requests[0].prompt + "\n\nThe previous answer failed validation:")
    assert PF.judge_section(env, EXTRACTION, "u54") == []
    assert len(client.requests) == 2


def test_twice_invalid_prefetch_keeps_the_existing_attempt_bound(tmp_path):
    _paths, repo, vault = make_vault(tmp_path)
    bad = PF.PrefetchSectionOutputV1(blocks=[PF.PrefetchBlockV1(block="unknown", goal="", p_open=.5)])
    client = AnswerSequence(bad, bad, PF.PrefetchSectionOutputV1(blocks=[]))
    client.provider_type = "chatgpt_plan"
    with pytest.raises(PF.JudgeUnavailable, match="usable answer"):
        PF.judge_section(env_for(vault, repo, judge=client), EXTRACTION, "u54")
    assert len(client.requests) == PF.MAX_JUDGE_ATTEMPTS
    roots = [r for r in receipts(repo, PF.JUDGE_TASK) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "failed"]


def test_prefetch_provider_failure_does_not_gain_an_outer_retry(tmp_path):
    from learnloop.ai.errors import AIProviderUnavailable
    _paths, repo, vault = make_vault(tmp_path)
    client = AnswerSequence(AIProviderUnavailable("offline"), PF.PrefetchSectionOutputV1(blocks=[]))
    client.provider_type = "chatgpt_plan"
    with pytest.raises(AIProviderUnavailable, match="offline"):
        PF.judge_section(env_for(vault, repo, judge=client), EXTRACTION, "u54")
    assert len(client.requests) == 1


def test_prefetch_empty_selection_is_valid_first_and_cached(tmp_path):
    _paths, repo, vault = make_vault(tmp_path)
    client = AnswerSequence(PF.PrefetchSectionOutputV1(blocks=[]))
    client.provider_type = "chatgpt_plan"
    env = env_for(vault, repo, judge=client)
    assert PF.judge_section(env, EXTRACTION, "u54") == []
    assert PF.judge_section(env, EXTRACTION, "u54") == []
    assert len(client.requests) == 1
    roots = [r for r in receipts(repo, PF.JUDGE_TASK) if r["parent_call_id"] is None]
    assert roots[0]["status"] == "completed"
    assert recovery_note(roots[0]["budget_json"]) is None


def test_prefetch_malformed_correction_retains_provider_failure_category(tmp_path):
    from learnloop.ai.errors import AIInvalidOutput
    _paths, repo, vault = make_vault(tmp_path)
    bad = PF.PrefetchSectionOutputV1(blocks=[PF.PrefetchBlockV1(block="unknown", goal="", p_open=.5)])
    client = AnswerSequence(bad, AIInvalidOutput("malformed"), PF.PrefetchSectionOutputV1(blocks=[]))
    client.provider_type = "chatgpt_plan"
    with pytest.raises(AIInvalidOutput):
        PF.judge_section(env_for(vault, repo, judge=client), EXTRACTION, "u54")
    assert len(client.requests) == 2


def test_prefetch_keeps_both_provider_schema_repairs_inside_two_operations(tmp_path, monkeypatch):
    from learnloop.ai.providers.openrouter import OpenRouterProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai
    _paths, repo, vault = make_vault(tmp_path)
    bad = PF.PrefetchSectionOutputV1(blocks=[PF.PrefetchBlockV1(block="unknown", goal="", p_open=.5)])
    good = PF.PrefetchSectionOutputV1(blocks=[])
    sdk = install_fake_openai(monkeypatch, "not json", bad.model_dump_json(), "still not json", good.model_dump_json())
    monkeypatch.setenv("TEST_PREFETCH_KEY", "fake")
    client = OpenRouterProviderClient("fake", AIProviderConfig(
        type="openrouter", model="fake", api_key_env="TEST_PREFETCH_KEY"))
    client.provider_type = "chatgpt_plan"
    assert PF.judge_section(env_for(vault, repo, judge=client), EXTRACTION, "u54") == []
    assert len(sdk.instances[0].requests) == 4
    roots = [r for r in receipts(repo, PF.JUDGE_TASK) if r["parent_call_id"] is None]
    assert len(roots) == 2
    with repo.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM model_call_receipts WHERE parent_call_id IS NOT NULL").fetchone()[0] == 4


def test_a_saved_first_answer_from_before_the_correction_owes_only_the_correction(tmp_path):
    # The old two rounds saved the first round's answer whatever it was: a rerun reads it free and, since it fails,
    # owes one request in the second round's slot, the correction, never the first prompt again.
    from learnloop.ai.errors import AIProviderUnavailable
    from learnloop.figures import routes as R

    _paths, repo, vault = make_vault(tmp_path)
    probe = AnswerSequence(AIProviderUnavailable("offline"))
    probe.provider_type = "chatgpt_plan"
    with pytest.raises(AIProviderUnavailable):
        PF.judge_section(env_for(vault, repo, judge=probe), EXTRACTION, "u54")
    [first] = [request.prompt for request in probe.requests]
    bad = PF.PrefetchSectionOutputV1(blocks=[PF.PrefetchBlockV1(block="unknown", goal="", p_open=.5)])
    old = AnswerSequence(bad)
    old.provider_type = "chatgpt_plan"
    old_route = R.FigureRoute(vault, repo, PF.JUDGE_TASK, client=old, envelope=None, owner_id="before", max_calls=1)
    assert old_route.ask(first, PF.PrefetchSectionOutputV1) == bad
    client = AnswerSequence(PF.PrefetchSectionOutputV1(blocks=[]), PF.PrefetchSectionOutputV1(blocks=[]))
    client.provider_type = "chatgpt_plan"
    assert PF.judge_section(env_for(vault, repo, judge=client), EXTRACTION, "u54") == []
    [sent] = client.requests
    assert sent.prompt.startswith(first + "\n\nThe previous answer failed validation: prefetch_answer.")
