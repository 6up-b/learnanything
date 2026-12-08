"""Modelling-paper observation 22(d): the probe-family admission gate measures separation on the authored rows.

``diagnosis.probe_families.run_family_admission_gate`` rejects a card whose hypotheses "answer similarly" (pairwise
total variation below ``minimum_pair_separation``) on ``instrument.rows``; every live use (EIG, selection, updates)
reads ``instrument_conditionals``, the rows composed with the grader channel, whose separations are smaller. Triage:
``docs/reviews/modelling-paper-findings-triage.md`` section 22.
"""

from __future__ import annotations

from itertools import combinations

import pytest

from learnloop.diagnosis.probe_families import (
    CONTRAST_CONFUSABLE_DEFAULT_ROWS,
    CONTRAST_CONFUSABLE_V1,
    InstrumentCard,
    PlantedTrial,
    instrument_conditionals,
    run_family_admission_gate,
    validate_and_compile_card,
)

SEPARATION = 0.25


def _card() -> InstrumentCard:
    """The default card with one word moved: ``other_or_unknown`` makes other systematic errors ``rare``, which
    brings it to total variation 0.262 from ``unfamiliar`` on the authored rows."""

    rows = {slot: dict(row) for slot, row in CONTRAST_CONFUSABLE_DEFAULT_ROWS.items()}
    rows["other_or_unknown"]["other_systematic_error"] = "rare"
    return InstrumentCard(
        id="card_near", version=1, family_template_id=CONTRAST_CONFUSABLE_V1.id,
        family_template_version=CONTRAST_CONFUSABLE_V1.version, learning_object_id="lo_svd_definition",
        target_decision="x", bindings={}, hypotheses=CONTRAST_CONFUSABLE_V1.hypothesis_slots,
        conditional_observations=rows, signature_error_types={"confusable_signature": ["conceptual_slip"]})


def _smallest_separation(rows) -> float:
    alphabet = CONTRAST_CONFUSABLE_V1.observation_alphabet
    return min(0.5 * sum(abs(rows[a][o] - rows[b][o]) for o in alphabet)
               for a, b in combinations(CONTRAST_CONFUSABLE_V1.hypothesis_slots, 2))


@pytest.mark.xfail(strict=True, reason=(
    "observation 22(d): the gate admits a card at authored separation 0.262 whose grader-composed separation, the "
    "one every live update reads, is 0.231 < 0.25"))
def test_22d_an_admitted_family_separates_its_hypotheses_as_the_live_updates_see_them():
    card = _card()
    trials = [PlantedTrial("robust_initial_grasp", "correct_target_reason"),
              PlantedTrial("robust_initial_grasp", "correct_target_reason"),
              PlantedTrial("confuses_with_neighbor", "confusable_signature"),
              PlantedTrial("confuses_with_neighbor", "confusable_signature"),
              PlantedTrial("unfamiliar", "unanswered")]
    result = run_family_admission_gate(card, CONTRAST_CONFUSABLE_V1, trials, minimum_pair_separation=SEPARATION)
    instrument = validate_and_compile_card(card, CONTRAST_CONFUSABLE_V1)
    assert _smallest_separation(instrument.rows) >= SEPARATION  # the authored rows pass, as the gate says
    assert result.accepted, result.reasons
    assert _smallest_separation(instrument_conditionals(instrument)) >= SEPARATION
