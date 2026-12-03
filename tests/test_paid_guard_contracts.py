"""The existing paid validators must reject inside receipts and correct only once."""
import json

import pytest

from learnloop.ai.structured_contracts import recovery_note
from tests.generated_content_helpers import AnswerSequence
from tests.paid_guard_contract_helpers import paid_guard_case
from tests.path_contract_helpers import receipts


@pytest.mark.parametrize("kind", ["dossier", "rewrite", "listwise"])
def test_existing_guard_corrects_inside_receipt(tmp_path, kind):
    repo, bad, good, run, purpose = paid_guard_case(tmp_path / "vault", kind)
    client = AnswerSequence(bad, good)
    result = run(client)
    assert len(client.requests) == 2
    report = result if kind == "dossier" else result.usage
    assert report["charged"]["calls"] == 2
    assert report["charged"]["retries"] == 1
    assert report["charged"]["candidates"] == 1
    assert client.requests[1].prompt.startswith(client.requests[0].prompt + "\n\nThe previous answer failed validation:")
    roots = [r for r in receipts(repo, purpose) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert recovery_note(roots[1]["budget_json"])["ordinal"] == 1
    assert json.loads(roots[0]["output_text"]) == bad.model_dump(mode="json")
    with repo.connection() as conn:
        physical = conn.execute("SELECT input_tokens FROM model_call_receipts WHERE parent_call_id IS NOT NULL").fetchall()
    assert len(physical) == 2
    assert all(r[0] == 100 for r in physical)
    run(client)
    assert len(client.requests) == 2


@pytest.mark.parametrize("kind", ["dossier", "rewrite", "listwise"])
def test_second_rejection_does_not_use_a_third_slot(tmp_path, kind):
    repo, bad, good, run, purpose = paid_guard_case(tmp_path / "vault", kind)
    client = AnswerSequence(bad, bad, good)
    run(client)
    assert len(client.requests) == 2
    roots = [r for r in receipts(repo, purpose) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "failed"]
    with repo.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM model_work_checkpoints").fetchone()[0] == 0


@pytest.mark.parametrize("kind", ["dossier", "rewrite", "listwise"])
def test_no_retry_admission_and_valid_first_control(tmp_path, kind):
    repo, bad, good, run, purpose = paid_guard_case(tmp_path / "vault", kind, retries=0)
    client = AnswerSequence(bad, good)
    run(client)
    assert len(client.requests) == 1
    roots = [r for r in receipts(repo, purpose) if r["parent_call_id"] is None]
    assert roots[0]["status"] == "failed"
    run(client)
    assert len(client.requests) == 2
    assert client.requests[0] == client.requests[1]
    roots = [r for r in receipts(repo, purpose) if r["parent_call_id"] is None]
    assert roots[-1]["status"] == "completed"
    assert recovery_note(roots[-1]["budget_json"]) is None


def test_subscription_correction_keeps_its_provider_schema_repair(tmp_path, monkeypatch):
    from learnloop.ai.providers.openrouter import OpenRouterProviderClient
    from learnloop.config import AIProviderConfig
    from tests.openai_fakes import install_fake_openai

    repo, bad, good, run, purpose = paid_guard_case(tmp_path / "vault", "dossier", retries=1)
    sdk = install_fake_openai(monkeypatch, "not json", bad.model_dump_json(), "still not json", good.model_dump_json())
    monkeypatch.setenv("TEST_CONTRACT_KEY", "fake")
    client = OpenRouterProviderClient("fake", AIProviderConfig(
        type="openrouter", model="fake", api_key_env="TEST_CONTRACT_KEY"))
    client.provider_type = "chatgpt_plan"
    result = run(client)
    assert result["generated"] == 1
    assert len(sdk.instances[0].requests) == 4
    assert result["charged"]["calls"] == 2
    assert result["charged"]["retries"] == 1
    with repo.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM model_call_receipts WHERE parent_call_id IS NOT NULL").fetchone()[0] == 4
