"""The router's four routes that send the learner's evidence to its models, each run once with both models
answering (fakes; no model is called): the objective block boundary, the R2 block boundary, the R2 follow-up's
restraint and the objective follow-up's ``plan_interrupt``. Shared by the packet manifest tests (evidence packets
EP2)."""

from __future__ import annotations

import json
from contextlib import closing
from typing import Any

from learnloop import provenance
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.daily_plan.engine import advance, build_plan
from learnloop.db.connection import connect

from tests.claim_card_helpers import digest
from tests.daily_plan_fakes import record_attempt
from tests.helpers import RANDOMIZED_CHECKS_OFF
from tests.ro4_objective_serving_helpers import policy_answer
from tests.router_g4_restraint_helpers import PAST_THE_FLOOR, _followup_env
from tests.router_mixture_helpers import B, mixture_env
from tests.router_model_fakes import FakeDecider, FakeLLM, fake_runtime, first_option, seed_with_first_uniform

ROUTES = ("objective_block", "r2_block", "r2_restraint", "objective_interrupt")


def runtime(*, llm_error: Exception | None = None, followup: bool = False):
    if followup:
        # The restraint tests' runtime: the block's first option and a first stage past every floor, so the plan's
        # first block keeps the room a follow-up needs.
        return fake_runtime(decider=FakeDecider(choice=first_option, p_yes=1.0),
                            llm=FakeLLM(answer=policy_answer, error=llm_error),
                            seed=seed_with_first_uniform(at_least=PAST_THE_FLOOR))
    return fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=policy_answer, error=llm_error))


def run_route(tmp_path, route: str, *, runtime_factory=runtime, traced: bool = True):
    """One route's journey; returns the env. ``traced=False``: no enclosing trace scope, so a record with no trace of
    its own draws one from the decision records' stream."""

    from contextlib import nullcontext

    with provenance.trace_scope(f"TRACE_{route.upper()}") if traced else nullcontext():
        if route in ("objective_block", "r2_block"):
            version = LATEST_ALGORITHM_VERSION if route == "objective_block" else B
            env = mixture_env(tmp_path, runtime_factory(), version=version)
            build_plan(env, kind="normal", budget=25.0, remembered=25, minutes_source="chip")
            for _ in range(3):
                _record, step = advance(env, serve=True)
                if step is None or step["kind"] != "item":
                    break
                env.clock.advance(2)
                record_attempt(env.repository, step["practice_item_id"], step["learning_object_id"],
                               env.clock.now(), session_id=env.session_id)
        else:
            version = B if route == "r2_restraint" else LATEST_ALGORITHM_VERSION
            # At the head a randomized check would take the first block, leaving no room for a follow-up.
            env = _followup_env(tmp_path, runtime_factory(followup=True), version=version,
                                toml=None if route == "r2_restraint" else RANDOMIZED_CHECKS_OFF)
            advance(env, serve=True)
    return env


def rows(env, sql: str, args: tuple = ()) -> list[dict[str, Any]]:
    with closing(connect(env.repository.sqlite_path)) as connection:
        cursor = connection.execute(sql, args)
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def request_bytes(env) -> list[dict[str, Any]]:
    """Every stored model payload and card of the journey, in order, as stored: what each model was sent. The stored
    hash is left out: it covers minted ids, whose values a process's earlier journeys shift (the digest replaces them
    by their order), and it is a function of the JSON and text pinned here."""

    return [{"kind": row["kind"], "json": json.loads(row["content_json"]) if row["content_json"] else None,
             "text": row["content_text"]}
            for row in rows(env, "SELECT p.kind, p.content_json, p.content_text "
                                 "FROM router_decision_payloads p JOIN router_decisions d ON d.id = p.decision_id "
                                 "ORDER BY d.created_at, d.id, p.kind")]


def payload_digest(env) -> str:
    return digest(request_bytes(env))


def packets(env) -> list[dict[str, Any]]:
    return rows(env, "SELECT * FROM decision_records WHERE kind = 'packet' ORDER BY created_at, id")


class SurrogateDecider(FakeDecider):
    """A Decider whose otherwise accepted answer carries an escaped lone surrogate in its optional ``id``: valid to the
    decision parser, unencodable as UTF-8 by anything that hashes it."""

    def _decide(self, *args, **kwargs):
        from dataclasses import replace

        result = super()._decide(*args, **kwargs)
        return replace(result, raw={**dict(result.raw), "id": "\ud800"})


def records_through_one_more(env) -> tuple[list[tuple], list[str]]:
    """Write one more existing record after a journey (its id and trace are the next of the records' stream), then
    every non-packet record's id, kind, parent and trace in order, and the packets whose trace differs from their
    parent's."""

    from learnloop.daily_plan import plan_records

    provenance.write_through(env.repository, plan_records.step_failure(
        "decision_failure", "after_the_journey", RuntimeError("planted")))
    listed = rows(env, "SELECT id, kind, parent_id, trace_id FROM decision_records ORDER BY rowid")
    traces = {row["id"]: row["trace_id"] for row in listed}
    kept = [(row["id"], row["kind"], row["parent_id"], row["trace_id"]) for row in listed if row["kind"] != "packet"]
    differ = [row["id"] for row in listed if row["kind"] == "packet" and traces.get(row["parent_id"]) != row["trace_id"]]
    return kept, differ


def workflow_journey(tmp_path, runtime_factory=None):
    """A workflow follow-up decided and persisted through ``followup_run.router``'s own route (``decide``, then
    ``record_decision``), both models answering. Returns ``(env, logged decision)``."""

    from types import SimpleNamespace

    from learnloop.followup_run import router

    from tests.followup_router_helpers import _env, _gate, _workflow

    factory = runtime_factory or (lambda: fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=policy_answer)))
    env, record = _env(tmp_path, factory())
    row = _workflow(env)
    real_context, real_refusal = router._plan_context, router.hard_refusal
    router._plan_context = lambda *_a, **_k: (env, record, _gate(env))
    router.hard_refusal = lambda *_a, **_k: None
    try:
        decision = router.decide(env.vault, env.repository, row, choice=SimpleNamespace(factor_id="f",
                                 hypothesis_ids=()), clients=None, clock=env.clock)
        logged = router.record_decision(env.vault, env.repository, row, decision, clock=env.clock)
    finally:
        router._plan_context, router.hard_refusal = real_context, real_refusal
    return env, logged
