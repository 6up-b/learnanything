"""Synthetic retrieval passages; no local model, index process or owner data."""
from learnloop.source_retrieval import student_data as D
from tests.query_student_fakes import default_bank
from tests.source_retrieval_fakes import build_retrieval_vault, loaded


def generation_case(root, *, cancelled=lambda: False):
    paths, repo = build_retrieval_vault(root / "vault")
    vault = loaded(paths)
    vault.config.source_retrieval.llm_price_per_million = 1.0
    bank = default_bank(root, repo)
    rows = D.load_bank(bank)
    passages = D.passages(vault, repo, excluded=D.bank_supports(rows))
    _prompt, refs = D.call_prompt(passages)
    good = D.GeneratedQuestionsV1.model_validate({"passages": [
        {"passage_ref": ref, "questions": [{"text": "Explain the idea in this passage.",
          "intent": D.INTENTS[0], "shape": "plain", "supports": [next(iter(entry["blocks"]))],
          "selection_ref": None}]} for ref, entry in refs.items()]})
    bad = D.GeneratedQuestionsV1(passages=[])
    def run(client):
        return D.generate(vault, repo, space_id="synthetic", bank_path=bank, data_root=root / "data",
                          client=client, cancelled=cancelled)
    return repo, vault, bad, good, run
