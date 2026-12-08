"""Modelling-paper observations 7 and 9: AD's subject-view coordinate creation (``adaptive_difficulty.model.Bank``,
``adaptive_difficulty.relatedness.VaultStructure``). Both are reached only with ``learned_coupling`` on (off by default).
Triage: ``docs/reviews/modelling-paper-findings-triage.md`` sections 7 and 9.
"""

from __future__ import annotations

import numpy as np
import pytest

from learnloop.adaptive_difficulty import model as M
from learnloop.adaptive_difficulty import priors as P
from learnloop.adaptive_difficulty.relatedness import VaultStructure


def _two_partners_sharing_a_facet() -> tuple[M.Bank, VaultStructure]:
    """LO ``L`` (facet ``f``) names ``M1`` and ``M2``, which share facet ``g``: ``f``'s regression lists ``F:g``
    twice (once per partner), the ordinary shape when two related LOs exercise one facet."""

    structure = VaultStructure.fixed(
        facet_los={"f": ["L"], "g": ["M1", "M2"]}, lo_facets={"L": ["f"], "M1": ["g"], "M2": ["g"]},
        couplings={"L": {"M1": 1.0, "M2": 0.5}})
    bank = M.Bank(P.hyper_grid(), structure=structure)
    bank.ensure_facet("g")
    u = np.zeros(bank.d)
    u[bank.index["F:g"]] = 1.0
    for _ in range(3):
        bank.update(u, 2)  # three unassisted successes on g: its mean moves off zero
    return bank, structure


@pytest.mark.xfail(strict=True, reason=(
    "observation 7: Bank.virtual assigns duplicate regressor indices (last write wins) where Bank._regressed sums "
    "them; at the grid's most-coupled row the virtual F:f has mean 0.2033 and variance 0.6859, the created one "
    "0.6098 and 0.9703"))
def test_07_a_virtual_coordinate_predicts_what_the_created_one_holds():
    bank, structure = _two_partners_sharing_a_facet()
    regression = structure.facet_regression("f", bank.has)
    assert regression.regressors == ("F:g", "F:g")  # the duplicate the two paths read differently
    coef, mean, own = bank.virtual("F:f", regression)
    virtual_mean = np.einsum("bi,bi->b", coef, bank.mu) + mean
    virtual_var = np.einsum("bi,bij,bj->b", coef, bank.S, coef) + own
    created = bank.copy()
    index = created.ensure_facet("f")
    row = int(np.argmax(bank.coupling))
    assert (virtual_mean[row], virtual_var[row]) == pytest.approx(
        (created.mu[row, index], created.S[row, index, index]), abs=1e-9)


@pytest.mark.xfail(strict=True, reason=(
    "observation 9: per-LO top-3 truncation after symmetrizing makes coupling asymmetric (L keeps M1-M3, M4 keeps L), "
    "so the prior correlation of F:f and F:g4 is 0.375 when f is created first and 0.0 when g4 is"))
def test_09_the_prior_correlation_of_two_coupled_facets_does_not_depend_on_creation_order():
    structure = VaultStructure.fixed(
        facet_los={"f": ["L"], "g1": ["M1"], "g2": ["M2"], "g3": ["M3"], "g4": ["M4"]},
        lo_facets={"L": ["f"], "M1": ["g1"], "M2": ["g2"], "M3": ["g3"], "M4": ["g4"]},
        couplings={"M1": {"L": 1.0}, "M2": {"L": 1.0}, "M3": {"L": 1.0}, "M4": {"L": 0.5}})
    assert "M4" not in structure.coupling("L") and "L" in structure.coupling("M4")

    def correlation(order: list[str]) -> np.ndarray:
        bank = M.Bank(P.hyper_grid(), structure=structure)
        for facet in order:
            bank.ensure_facet(facet)
        return bank.corr0("F:f", "F:g4")

    np.testing.assert_allclose(correlation(["f", "g4"]), correlation(["g4", "f"]), atol=1e-12)
