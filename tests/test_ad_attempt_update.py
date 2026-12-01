"""One AD update returns its existing record without a database or a clock."""

from dataclasses import replace

import numpy as np
import pytest

from learnloop.adaptive_difficulty import model as M
from learnloop.adaptive_difficulty import replay as RP
from tests.ad_interface_helpers import attempt, view


@pytest.mark.parametrize("subject", [False, True])
@pytest.mark.parametrize("category", [0, 1, 2, M.CENSORED])
@pytest.mark.parametrize("joint", [False, True])
def test_update_returns_the_observation_and_exact_trace_values(subject, category, joint):
    event = attempt(category=category, rating="hard" if joint else None,
                    log_latency_ratio=0.2 if joint else None)
    target, reference = view(subject=subject, joint=joint), view(subject=subject, joint=joint)
    spec = event.spec if subject else replace(event.spec, loadings={})
    expected = reference.observe(spec, category, event.at, warmth=event.warmth,
                                 rating=event.rating, log_latency_ratio=event.log_latency_ratio)
    result = RP.update_attempt(target, event, RP.ReplaySettings(kl_measure=True))
    assert result.view is target
    assert target.bank.state_hash() == reference.bank.state_hash()
    np.testing.assert_array_equal(result.observation.log_z, expected.log_z)
    np.testing.assert_array_equal(result.observation.prior_mean, expected.prior_mean)
    np.testing.assert_array_equal(result.observation.post_mean, expected.post_mean)
    row = result.record
    weights = reference.bank.weights()[0]
    assert row["attempt_id"] == "a" and row["category"] == category and row["input_status"] == "frozen"
    assert row["view"] == ("subject" if subject else "lo:lo")
    assert row["post_mean"] == float(weights @ expected.post_mean)
    assert row["p_categories"] == [round(float(p), 12) for p in weights @ expected.category_probabilities]
    assert row["detail"]["warmth"] == 0.5 and row["detail"]["cell"] == ["f", "retrieval"]
    if subject:
        assert row["detail"]["served_at"] == event.served_at
        assert len(row["points"]) == len(reference.bank.points)
        if joint and category != M.CENSORED:
            assert row["detail"]["kl_observation"] == {"unsupported": "joint_update"}
        else:
            assert set(row["detail"]["kl_observation"]) == {"total", "weights", "states"}
            assert row["detail"]["kl_observation"]["total"] >= 0
    else:
        assert row["points"] is None
        assert set(row["detail"]) == {"warmth", "cell"}


@pytest.mark.parametrize("changes", [{"eligible": False}, {"spec": None}, {"category": None}])
def test_ineligible_input_leaves_state_untouched(changes):
    target = view(subject=True)
    before = target.bank.state_hash()
    result = RP.update_attempt(target, attempt(**changes))
    assert target.bank.state_hash() == before
    assert result.observation is None and result.record is None


def test_no_updates_and_no_trace_are_distinct():
    target = view(subject=True)
    before = target.bank.state_hash()
    disabled = RP.update_attempt(target, attempt(), RP.ReplaySettings(updates=False))
    assert target.bank.state_hash() == before
    assert disabled.observation is None and disabled.record is None
    updated = RP.update_attempt(target, attempt(), trace=False)
    assert target.bank.state_hash() != before
    assert updated.observation is not None and updated.record is None


def test_exclusion_returns_the_existing_subject_row_even_when_updates_are_off():
    target = view(subject=True)
    before = target.bank.state_hash()
    event = attempt(eligible=False, reason="repeat_surface", category=None)
    result = RP.update_attempt(target, event, RP.ReplaySettings(updates=False))
    assert target.bank.state_hash() == before and result.observation is None
    assert result.record == {"attempt_id": "a", "view": "subject", "input_status": "frozen",
                             "category": None, "points": None, "detail": {"excluded": "repeat_surface"}}
    assert RP.update_attempt(view(subject=False), event).record is None
    assert RP.update_attempt(target, event, trace=False).record is None


@pytest.mark.parametrize("subject", [False, True])
def test_in_passage_learning_keeps_the_subject_and_lo_rules(subject):
    target, reference = view(subject=subject, reading=True), view(subject=subject, reading=True)
    event = attempt(in_passage_kind="in_passage_question")
    spec = event.spec if subject else replace(event.spec, loadings={})
    reference.observe(spec, event.category, event.at, warmth=event.warmth,
                      in_passage_kind=event.in_passage_kind if subject else None)
    result = RP.update_attempt(target, event)
    assert result.view.bank.state_hash() == reference.bank.state_hash()
    assert result.view.windows.keys() == reference.windows.keys()
    for key in reference.windows:
        np.testing.assert_array_equal(result.view.windows[key], reference.windows[key])
