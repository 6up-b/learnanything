"""The router card's ``recall_now`` reads the vault's fitted forgetting curve, as every other read does.

With a fitted FSRS set active the card's recall (and the bucket the router's retrieval context puts it in)
follows the fitted weights; with none the card reads the FSRS-6 defaults, exactly as before.
"""

from __future__ import annotations

from learnloop.clock import parse_utc
from learnloop.daily_plan.router_retrieval import context_text
from learnloop.params.fitted_params import FSRS_WEIGHTS_SCOPE
from learnloop.router.card import build_card
from learnloop.scheduling.fsrs import FSRS6_DEFAULT_WEIGHTS, retrievability

from tests.router_card_helpers import _card_world

# A much smaller decay than the default's flattens the curve: at the world's 22 days since the last review on
# a stability of 5 the default reads "middling" recall and this set "good", so the prompt's bucket moves too.
FITTED = (*FSRS6_DEFAULT_WEIGHTS[:20], 0.02)


def _decision(env):
    from learnloop.daily_plan.engine import _live_context, decide, get_or_create_today

    record = get_or_create_today(env)
    context, _built = _live_context(env, record)
    return decide(record, context, env.policy.projection())


def _expected_recall(env, item_ids, now_iso: str, weights) -> float:
    states = env.repository.practice_item_states()
    now = parse_utc(now_iso)
    recalls = []
    for item_id in item_ids:
        state = states[item_id]
        elapsed = max((now - parse_utc(state.last_attempt_at)).total_seconds() / 86400.0, 0.0)
        recalls.append(retrievability(float(state.stability), elapsed, weights))
    return round(sum(recalls) / len(recalls), 4)


def _card(env, now_iso: str):
    decision = _decision(env)
    gatherer = env.policy.chooser.card_builder
    inputs = gatherer.inputs(decision.state, decision.feasible, now_iso=now_iso)
    return inputs, build_card(inputs, token_budget=16_000)


def _recall_line(text: str, title: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"topic {title}:"))


def test_fitted_weights_set_the_cards_recall_and_the_prompts_bucket(tmp_path, monkeypatch):
    env = _card_world(tmp_path, monkeypatch)
    env.repository.insert_fitted_parameters(scope=FSRS_WEIGHTS_SCOPE, params={"weights": list(FITTED)},
                                            algorithm_version="v", training_rows_count=100)
    now_iso = "2026-10-12T09:00:00Z"
    inputs, card = _card(env, now_iso)

    row = inputs.learning_objects["lo_m1"]
    fitted = _expected_recall(env, ["pi_a"], now_iso, FITTED)
    default = _expected_recall(env, ["pi_a"], now_iso, FSRS6_DEFAULT_WEIGHTS)
    assert fitted != default
    assert row["recall_now"] == fitted
    assert card.json["learning_objects"]["lo_m1"]["recall_now"] == fitted
    assert f"recall now {fitted:.2f}" in card.text

    line = _recall_line(context_text(card.json), row["title"])
    assert line.endswith("; recall now good")
    assert default < 0.8  # the defaults would have put it a bucket lower


def test_without_a_fitted_set_the_card_reads_the_default_curve(tmp_path, monkeypatch):
    env = _card_world(tmp_path, monkeypatch)
    now_iso = "2026-10-12T09:00:00Z"
    inputs, card = _card(env, now_iso)

    default = _expected_recall(env, ["pi_a"], now_iso, FSRS6_DEFAULT_WEIGHTS)
    assert inputs.learning_objects["lo_m1"]["recall_now"] == default
    # The read the card made before it took the vault's weights (no weights passed), bit for bit.
    states = env.repository.practice_item_states()
    elapsed = (parse_utc(now_iso) - parse_utc(states["pi_a"].last_attempt_at)).total_seconds() / 86400.0
    assert default == round(retrievability(float(states["pi_a"].stability), elapsed), 4)
    assert _recall_line(context_text(card.json), inputs.learning_objects["lo_m1"]["title"]).endswith(
        "; recall now middling")
