"""An explicitly empty contract must not manufacture a positive judgment."""
from learnloop.adaptive_difficulty import relatedness as R
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault
from tests.ad23_fakes import COUPLED, ad23_vault
from tests.generated_content_helpers import AnswerSequence
from tests.path_contract_helpers import receipts


def test_relatedness_accepts_no_relations_and_reuses_them(tmp_path):
    paths = ad23_vault(tmp_path, ad=COUPLED)
    repo, vault = Repository(paths.sqlite_path), load_vault(paths.root)
    client = AnswerSequence(R.RelatednessV1(items=[], learning_objects=[]))
    client.provider_type = "chatgpt_plan"
    result = R.propose_subject(vault, repo, "linear-algebra", client=client)
    assert result.status == "ok"
    assert len(client.requests) == 1
    R.propose_subject(vault, repo, "linear-algebra", client=client)
    assert len(client.requests) == 1
    roots = [r for r in receipts(repo, R.TASK) if r["parent_call_id"] is None]
    assert roots[0]["status"] == "completed"
    assert "structured_recovery" not in (roots[0]["budget_json"] or "")
