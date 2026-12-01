"""Path services exercised with parsed answers that ignore their instructions."""

from types import SimpleNamespace

from learnloop.ai.spend import SpendBudget, SpendCaps
from learnloop.practice_index.paid import PaidCalls, PaidRoute
from learnloop.source_retrieval import deliverable_path as DP
from learnloop.source_retrieval import deliverables as DL
from learnloop.source_retrieval import reading_paths as RP
from learnloop.source_retrieval.path_contracts import reading_contract
from learnloop.vault.loader import load_vault
from tests.deliverable_fixtures import DeliverableFake, build_deliverable_vault, cover_all
from tests.reading_path_fixtures import EXT, build_path_vault


def path_case(root, kind, *, cap=None):
    if kind == "reading":
        paths, repository, _ = build_path_vault(root)
        vault = load_vault(paths.root)
        vault.config.source_retrieval.llm_price_per_million = 1.0
        if cap is not None:
            vault.config.reading_paths.max_daily_cost_usd = cap
        inputs = RP.path_inputs(vault, repository, EXT)
        good = RP.ReadingPathOutputV1(sections=[
            RP.SectionVerdict(section_id=s.section_id, label="enrichment", reason="Optional background.")
            for s in inputs.sections
        ])
        return (repository, good, RP.ReadingPathOutputV1(sections=[]),
                lambda client: RP.judge(vault, repository, EXT, "get_the_idea", client=client),
                RP.build_prompt(inputs, "get_the_idea"), RP.ROUTE_TASK)
    paths, repository = build_deliverable_vault(root)
    cover_all(paths, repository, "lo_eigen")
    vault = load_vault(paths.root)
    goal = DL.create_deliverable(vault, repository, "eigenvalues for my midterm")["goal_id"]
    DL.resolve(load_vault(paths.root), repository, goal, client=DeliverableFake())
    DL.add_input(load_vault(paths.root), repository, goal, "depth", text="learn_to_use_it")
    vault = load_vault(paths.root)
    vault.config.source_retrieval.llm_price_per_million = 1.0
    if cap is not None:
        vault.config.curriculum.max_daily_cost_usd = cap
    inputs = DP.path_inputs(vault, repository, goal)
    good = DP.DeliverablePathOutputV1(entries=[
        DP.PathEntry(learning_object_id=lo.learning_object_id,
                     primary=next(t.ref for t in lo.treatments if t.primary_eligible),
                     reason="Introduces the needed topic.")
        for lo in inputs.los if any(t.primary_eligible for t in lo.treatments)
    ])
    return (repository, good, DP.DeliverablePathOutputV1(entries=[]),
            lambda client: DP.judge(vault, repository, goal, client=client),
            DP.bounded_prompt(vault, inputs), "deliverable_path_judge")


def receipts(repository, purpose):
    with repository.connection() as connection:
        return [dict(row) for row in connection.execute(
            "SELECT * FROM model_call_receipts WHERE purpose=? ORDER BY started_at, id", (purpose,))]


def paid_case(repository, client, *, caps=None, deadline=None, admit=None):
    route = PaidRoute("reading_path_judge", client.provider_name, client.provider_type,
                      client.model, "subscription" if client.provider_type == "chatgpt_plan" else "metered")
    caps = caps or SpendCaps(max_calls=5, max_retries=4, max_candidates=1, max_pairs=1,
                            max_total_tokens=1_000_000, max_estimated_usd=1)
    calls = PaidCalls(route=route, budget=SpendBudget(caps), price_per_million=1,
                      repository=repository, owner_kind="path_contract", owner_id="one", admit=admit)
    contract = reading_contract(SimpleNamespace(sections=[SimpleNamespace(section_id="one")]))
    kwargs = dict(purpose="reading_path_judge", prompt="Label supplied section one.",
                  result_model=RP.ReadingPathOutputV1, output_tokens=100, metadata={},
                  contract=contract, candidates=1, pairs=1, deadline=deadline)
    return calls, kwargs


def one_section(label="enrichment"):
    return RP.ReadingPathOutputV1(sections=[RP.SectionVerdict(section_id="one", label=label, reason="Optional.")])
