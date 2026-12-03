"""The router LLM's one correction, seen where it matters: the block a decision serves.

Each case is one block decision of the mixture router over the wide vault's options, with the mix's whole weight on
the LLM and no uniform floor, so what the LLM's component ends as decides the block: an answered distribution serves
its favourite, a failed component hands its weight to the staged rule. The LLM double answers from a fixed script and
never reads the correction's instruction.
"""

from __future__ import annotations

import pytest

from learnloop import learner_protection as protection
from learnloop.ai.errors import AIProviderUnavailable
from learnloop.daily_plan.engine import advance
from learnloop.router import mixture as mx

from tests.router_mixture_helpers import B, mixture_env, rows
from tests.router_model_fakes import FakeLLM, fake_runtime, options_in

ONLY_THE_LLM = """
[router]
epsilon_min = 0.0
sensors = false
similar_decisions = false

[router.weights]
staged = 0.0
decider = 0.0
llm = 1.0
"""

#: An answer the parser refuses: no option has any probability.
BAD = "bad"
#: All the probability on the last option listed (never the staged rule's pick, which leads the options).
LAST = "last"
#: The provider fails this request.
DOWN = "down"


class ScriptedLLM(FakeLLM):
    """The router LLM answering ``script`` in order, whatever the prompt asks; ``after_first`` runs once the first
    request is sent."""

    def __init__(self, *script: str, after_first=None) -> None:
        super().__init__(answer=self.scripted)
        self.script = list(script)
        self.after_first = after_first

    def scripted(self, request):
        kind = self.script.pop(0)
        if self.after_first is not None and len(self.requests) == 1:
            self.after_first()
        if kind == DOWN:
            raise AIProviderUnavailable("the provider is down")
        if kind == BAD:
            return {"choose_block": [], "rationale": "", "evidence_ids": []}
        refs = options_in(request.prompt)
        return {"choose_block": [{"id": ref, "probability": float(ref == refs[-1])} for ref in refs],
                "rationale": "", "evidence_ids": []}


def decide(tmp_path, llm):
    env = mixture_env(tmp_path, fake_runtime(llm=llm), toml=ONLY_THE_LLM, version=B)
    advance(env, serve=True)
    [row] = [row for row in rows(env) if row["policy"] == mx.POLICY][:1]
    return env, row


def replayed(row):
    """The served block and its propensity again, from the decision's own log: no model is asked."""

    mixture = row["detail_json"]["mixture"]
    support = list(mixture["support"])
    distributions = {name: value for name, value in (row["model_distributions_json"] or {}).items() if value}
    components = mx.component_distributions(support, str(mixture["staged_ref"]), distributions)
    drawn = mx.draw_with_uniforms(support, components, mixture["effective_weights"], float(mixture["epsilon"]),
                                  mixture["u1"], mixture["u2"])
    recomputed = mx.recompute({"support": support, "staged_ref": mixture["staged_ref"], "chosen": drawn.chosen,
                               "epsilon": mixture["epsilon"], "effective_weights": mixture["effective_weights"],
                               "distributions": distributions})
    return drawn.chosen, recomputed


def llm_status(row):
    return row["detail_json"]["mixture"]["models"]["llm"]["status"]


def test_a_late_correction_serves_the_llms_block_and_replays(tmp_path):
    llm = ScriptedLLM(BAD, LAST)
    _env, row = decide(tmp_path, llm)
    mixture = row["detail_json"]["mixture"]
    support = mixture["support"]
    assert len(support) >= 2 and len(llm.requests) == 2
    assert row["chosen_ref"] == support[-1] != mixture["staged_ref"]
    assert row["model_distributions_json"]["llm"] == {ref: float(ref == support[-1]) for ref in support}
    assert mixture["drawn_component"] == "llm" and llm_status(row) == "answered"
    assert replayed(row) == (row["chosen_ref"], row["propensity"])


@pytest.mark.parametrize("second", [BAD, DOWN])
def test_a_still_unusable_answer_falls_back_as_before_and_replays(tmp_path, second):
    # A second unusable answer, or a correction that fails, leaves the first answer to the parser.
    llm = ScriptedLLM(BAD, second, LAST)
    _env, row = decide(tmp_path, llm)
    mixture = row["detail_json"]["mixture"]
    assert len(llm.requests) == 2 and llm.script == [LAST]
    assert row["chosen_ref"] == mixture["staged_ref"]
    assert row["model_distributions_json"]["llm"] is None
    # The parser's own refusal of the last answer, as for every unusable answer before the correction.
    assert llm_status(row) == "invalid" and row["detail_json"]["router"]["fallback_reasons"]["llm"] == "invalid"
    assert mixture["effective_weights"] == {"decider": 0.0, "llm": 0.0, "staged": 1.0}
    assert replayed(row) == (row["chosen_ref"], row["propensity"])


def test_a_protection_change_sends_no_correction_and_falls_back(tmp_path, monkeypatch):
    real = protection.withheld_items
    changed = []

    def withheld(vault, repository):
        found = real(vault, repository)
        if not changed:
            return found
        return protection.Withheld(reasons={**found.reasons, "newly_reserved": protection.WITHHELD_RESERVED},
                                   known_items=found.known_items, exam=found.exam)

    monkeypatch.setattr(protection, "withheld_items", withheld)
    llm = ScriptedLLM(BAD, LAST, after_first=lambda: changed.append(True))
    _env, row = decide(tmp_path, llm)
    mixture = row["detail_json"]["mixture"]
    assert len(llm.requests) == 1 and llm.script == [LAST]
    assert row["chosen_ref"] == mixture["staged_ref"]
    assert row["model_distributions_json"]["llm"] is None
    assert llm_status(row) == "failed" and row["detail_json"]["router"]["fallback_reasons"]["llm"] == "failed"
    assert replayed(row) == (row["chosen_ref"], row["propensity"])


def test_a_valid_first_answer_is_served_with_one_request(tmp_path):
    llm = ScriptedLLM(LAST)
    _env, row = decide(tmp_path, llm)
    assert len(llm.requests) == 1 and row["chosen_ref"] == row["detail_json"]["mixture"]["support"][-1]
    assert replayed(row) == (row["chosen_ref"], row["propensity"])
