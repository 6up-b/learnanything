"""Real router admission and transport over instruction-ignoring model answers."""
from types import SimpleNamespace

from learnloop.daily_plan import router_runtime as RR
from learnloop.router import requests as rq
from tests.paid_guard_contract_helpers import paid_guard_case


def router_case(root, *, cap=None, request=None):
    repo, _bad, _good, _run, _purpose = paid_guard_case(root, "rewrite")
    from learnloop.vault.loader import load_vault
    vault = load_vault(root)
    if cap is not None:
        vault.config.router.max_daily_cost_usd = cap
    request = request or rq.BoundaryRequest(options=(rq.BlockOption("stop", "Stop"),), state="Synthetic session")
    good = rq.RouterLLMAnswerV1(choose_block=[rq.OptionProbability(id="stop", probability=1)], rationale="", evidence_ids=[])
    bad = rq.RouterLLMAnswerV1(choose_block=[], rationale="", evidence_ids=[])
    def run(client):
        runtime = SimpleNamespace(models=SimpleNamespace(client=lambda *args, **kwargs: client))
        with RR.RouterSpend().metered(repo, vault.config, owner_kind=RR.RECEIPT_OWNER, owner_id="contract"):
            return RR.call_llm(runtime, vault, repo, request, card_hash=None, budget=30)
    return repo, request, bad, good, run


def router_variants():
    option = rq.BlockOption("stop", "Stop")
    v1 = {"choose_block": [{"id": "stop", "probability": 1}], "rationale": "", "evidence_ids": []}
    choices = [
        (rq.BoundaryRequest((option,), "state"), v1, {**v1, "choose_block": []}),
        (rq.BoundaryRequest((option,), "state", sensors=(rq.SensorTopic("lo", "Topic"),)),
         {**v1, "teach_first": [{"topic_id": "lo", "probability": 0}], "will_pass_next": [{"topic_id": "lo", "probability": 1}]},
         {**v1, "teach_first": [{"topic_id": "unknown", "probability": .5}], "will_pass_next": []}),
        (rq.RestraintRequest("Topic", "state"), {"intervene_now": 0, "rationale": ""},
         {"intervene_now": 2, "rationale": ""}),
    ]
    forecasts = {"p_cold_1": .5, "p_cold_7": .5, "p_cold_30": .5}
    policy = {"options": [{"id": "stop", "probability": .5, **forecasts}],
              "reference": {"id": "ref", **forecasts}, "rationale": "", "evidence_ids": []}
    choices.extend([
        (rq.PolicyRequest((option,), rq.BlockOption("ref", "Reference"), "state"), policy, {**policy, "options": []}),
        (rq.PolicyRequest((option,), rq.BlockOption("ref", "Reference"), "state", restraint_topic="Topic"),
         {"intervene_now": .01, "rationale": "", "evidence_ids": []},
         {"intervene_now": 0, "rationale": "", "evidence_ids": []}),
    ])
    return [(request, rq.llm_result_model(request.llm_schema_version).model_validate(good),
             rq.llm_result_model(request.llm_schema_version).model_validate(bad)) for request, good, bad in choices]
