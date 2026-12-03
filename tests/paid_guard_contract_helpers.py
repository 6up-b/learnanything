"""Real paid services with instruction-ignoring, receipted structured answers."""
from learnloop.ai.spend import SpendBudget, SpendCaps
from learnloop.db.repositories import Repository
from learnloop.practice_index.contracts import CandidateJudgment, FacetDossierDraft, PracticeRerank
from learnloop.practice_index.dossiers import generate_dossiers
from learnloop.practice_index.listwise import ListwiseTask, judge_listwise
from learnloop.source_retrieval.contracts import QueryRewrite
from learnloop.source_retrieval.queries import rewrite_query
from learnloop.vault.loader import load_vault
from learnloop.vault.repository import open_vault_repository
from tests.practice_index_fakes import build_practice_vault, enable_practice_index


def paid_guard_case(root, kind, *, retries=2):
    paths = build_practice_vault(root)
    enable_practice_index(paths, embeddings=False)
    open_vault_repository(paths.root, paths.sqlite_path)
    vault, repo = load_vault(paths.root), Repository(paths.sqlite_path)
    vault.config.source_retrieval.llm_price_per_million = 1.0
    caps = SpendCaps(max_candidates=1, max_pairs=1, max_calls=3, max_retries=retries,
                     max_total_tokens=1_000_000, max_estimated_usd=1.0)
    if kind == "dossier":
        good = FacetDossierDraft(covers=["Eigenvalues"], moves=["Solve the characteristic equation"], excludes=[], errors=[], contrast=[])
        bad = FacetDossierDraft(covers=[], moves=[], excludes=[], errors=[], contrast=[])
        def run(client):
            return generate_dossiers(vault, caps=caps, client=client, price_per_million=1.0,
                                     facet_ids=["facet_eigen"])
        return repo, bad, good, run, "practice_dossier"
    if kind == "rewrite":
        good, bad = QueryRewrite(passage="", keywords=["eigenvalue"]), QueryRewrite(passage="", keywords=[])
        def run(client):
            return rewrite_query(vault, repo, "Why do eigenvalues matter?", client=client,
                                 budget=SpendBudget(caps))
        return repo, bad, good, run, "source_query_rewrite"
    task = ListwiseTask(route_task="practice_rerank", ledger_task="practice_relevance", left_kind="query",
                        right_kind="practice_item", id_prefix="guard_", prompt_version="test", output_tokens=100,
                        result_model=PracticeRerank, verdict_field="relevance", scores={"not_relevant": 0},
                        price_setting="practice_index.rerank_price_per_million")
    good = PracticeRerank(judgments=[CandidateJudgment(ref="c1", relevance="not_relevant", rationale="")], picks=[])
    bad = PracticeRerank(judgments=[], picks=[])
    def run(client):
        return judge_listwise(vault, repo, task, prompt="Judge c1; no picks is valid.", refs={"c1": "pi_eigen"},
                              left_id="query", right_id=str, id_parts=lambda key: [key], pick_at_most=1,
                              caps=caps, price=1.0, owner_id="guard", client=client)
    return repo, bad, good, run, "practice_rerank"
