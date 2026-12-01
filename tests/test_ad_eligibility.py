"""The predecessor's three eligibility answers, using only values."""

from dataclasses import replace

import pytest

from learnloop.adaptive_difficulty import outcomes as O
from learnloop.adaptive_difficulty.model import CENSORED


def inputs(**changes):
    return dict(attempt_type="independent_attempt", first_surface=True, held=False, unassessed=False,
                zero_mass=False, inputs_excluded=False, facts=O.AttemptFacts(1.0),
                bound_presentation=True) | changes


@pytest.mark.parametrize("changes,reason", [
    ({"attempt_type": "unassessable", "first_surface": False, "zero_mass": True}, "attempt_type"),
    ({"first_surface": False, "held": True}, "repeat_surface"),
    ({"held": True, "unassessed": True}, "held_for_review"),
    ({"unassessed": True, "zero_mass": True}, "unassessed"),
    ({"zero_mass": True, "inputs_excluded": True}, "zero_mass"),
    ({"inputs_excluded": True}, "inputs_excluded"),
])
def test_exclusions_keep_the_predecessors_precedence(changes, reason):
    result = O.eligibility(**inputs(**changes, facts=None))
    assert result.score == result.measure == result.learn == O.EligibilityAnswer(False, reason)
    assert result.category is None


@pytest.mark.parametrize("kind", sorted(O.ELIGIBLE_TYPES))
@pytest.mark.parametrize("facts,category,reason", [
    (O.AttemptFacts(1.0), 2, None),
    (O.AttemptFacts(0.5), 1, None),
    (O.AttemptFacts(0.1), 0, None),
    (O.AttemptFacts(1.0, hints_used=1, first_hint_progress=O.NO_DRAFT), 0, None),
    (O.AttemptFacts(1.0, hints_used=1, first_hint_progress=O.DRAFT_STARTED), 1, None),
    (O.AttemptFacts(1.0, hints_used=1), CENSORED, None),
    (O.AttemptFacts(1.0, primed=True, bound_presentation=True), CENSORED, None),
    (O.AttemptFacts(1.0, primed=True), None, "primed_unbound"),
    (O.AttemptFacts(1.0, pre_exposed=True, primed=True), None, "pre_exposed"),
    (O.AttemptFacts(None), None, "primed_unbound"),
    (O.AttemptFacts(None, stuck=True), 0, None),
])
def test_categories_and_reasons_at_predecessor_values(kind, facts, category, reason):
    result = O.eligibility(**inputs(attempt_type=kind, facts=facts))
    assert result.category == category
    assert result.score == result.measure == result.learn == O.EligibilityAnswer(reason is None, reason)


def test_an_unbound_attempt_can_measure_and_learn_but_cannot_score_a_receipt():
    result = O.eligibility(**inputs(bound_presentation=False))
    assert result.score == O.EligibilityAnswer(False, "no_bound_presentation")
    assert result.measure == result.learn == O.EligibilityAnswer(True, None)


def test_a_repeat_neither_measures_nor_learns_even_after_an_ineligible_first_surface():
    facts = inputs(held=True)
    assert not O.eligibility(**facts).learn.eligible
    result = O.eligibility(**(facts | {"held": False, "first_surface": False}))
    assert result.measure == result.learn == O.EligibilityAnswer(False, "repeat_surface")
    primed = O.eligibility(**(facts | {"first_surface": False, "facts": replace(facts["facts"], primed=True)}))
    assert primed.measure.reason == "repeat_surface"


def test_missing_facts_are_an_invalid_core_input_only_when_admitted():
    with pytest.raises(ValueError, match="outcome facts"):
        O.eligibility(**inputs(facts=None))
