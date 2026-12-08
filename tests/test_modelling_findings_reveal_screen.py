"""Modelling-paper observation 16: the lexical reveal stand-in's token list/set and measurability mismatches
(``tutor.tutor_qa``), and what they do to the generated delayed check's screen (``teacher.delayed_generated.screen``,
observation 6's stand-in). Triage: ``docs/reviews/modelling-paper-findings-triage.md`` section 16.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from learnloop.teacher.delayed_generated import Exposure, screen
from learnloop.tutor.tutor_qa import span_leaks_expected


def _generated(answer: str) -> SimpleNamespace:
    """A generated delayed check as the screen reads it (no family, pair, stimulus or exercise lineage)."""

    return SimpleNamespace(id="gen_check", prompt="Which property lets this matrix be written as P D P^-1?",
                           expected_answer=answer, family_id=None, contrast_of=None, evidence_fingerprint=None,
                           canonical_exercise=None)


def _lesson(*texts: str) -> Exposure:
    return Exposure(texts=texts, lineage=frozenset(), check_prompts=(), check_solutions=())


@pytest.mark.xfail(strict=True, reason=(
    "observation 16: span_answer_overlap counts a short key's content tokens as a list (3 for 'True False False') "
    "and defers to answer_leak_overlap, which counts a set (2 < 3) and scores 0: a span stating the key is no leak"))
def test_16_a_span_that_states_a_short_repeated_token_key_leaks_it():
    assert span_leaks_expected("Checking the three claims: true, false, false.", "True False False")


@pytest.mark.xfail(strict=True, reason=(
    "observation 16: span_answer_measurable calls a one-word key of 12+ letters unmeasurable although "
    "span_answer_overlap measures it by substring, so the screen withdraws a generated check the lesson never "
    "answered ('uncertain' where it should pass)"))
def test_16_a_long_one_word_key_the_lesson_never_showed_passes_the_screen():
    # The stand-in does measure this key: a lesson that shows it is refused for showing it.
    shown_gate, _ = screen(_generated("diagonalizable"), _lesson("So this matrix is diagonalizable."))
    assert shown_gate == "answer_shown"
    gate, receipt = screen(_generated("diagonalizable"),
                           _lesson("We found the eigenvalues of a 2x2 matrix from its characteristic polynomial."))
    assert receipt["verdict"] == "passed", (gate, receipt["independence"])


@pytest.mark.xfail(strict=True, reason=(
    "observation 16: through the same list/set mismatch the screen passes a generated check whose short key the "
    "lesson displayed verbatim ('true, false, false'), so its answer is served as a cold measurement"))
def test_16_the_screen_refuses_a_check_whose_short_key_the_lesson_displayed():
    item = _generated("True False False")
    item.prompt = "Mark each of the three claims about eigenvectors as true or false."
    gate, receipt = screen(item, _lesson("Checking the three claims: true, false, false."))
    assert gate == "answer_shown", receipt


@pytest.mark.xfail(strict=True, reason=(
    "C1 (plan review): tutor_qa._normalize turns punctuation into spaces without collapsing runs, so a 16-character "
    "key 'True False False' is not a substring of 'true, false, false' ('true  false  false') and states_key says the "
    "text does not state it"))
def test_c1_a_key_shown_with_different_punctuation_is_stated():
    from learnloop.tutor.tutor_qa import states_key

    assert states_key("Checking the three claims: true, false, false.", "True False False")
