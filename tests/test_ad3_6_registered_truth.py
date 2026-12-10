"""G-AD3-6's synthetic learners stay the ones its registered figures were drawn from.

The gate itself (``tests/test_ad23_sim.py``, the arc-close gate) asserts per-point figures pinned to one realization of
its seeds. That realization depends on the truth bank's coordinates: the truth is one block of normals per learner, so
a coordinate added, removed or reordered redraws every learner and every later draw, while the gate's model is
unchanged. These checks run in the landing gate and pin a small part of that realization (the first two learners at
``1.5/0/0`` and the generator's next draw), recorded from the code the figures were drawn with, so such a change fails
here with what moved instead of later as a pass-set failure in the arc-close gate.
"""

from __future__ import annotations

import numpy as np
import pytest

from learnloop.adaptive_difficulty import priors as P
from learnloop.sim import ad_synthetic as A

POINT = "1.5/0/0"

#: The truth bank's coordinates at ``POINT``, in creation order: the registered ones less ``alpha:z_llm``
#: (:data:`learnloop.sim.ad_synthetic.REGISTERED_TRUTH_EXTRA`), whose column is still drawn and dropped.
REGISTERED_NAMES = (
    "beta:complexity:1", "beta:complexity:2", "beta:complexity:3", "beta:complexity:4", "beta:transfer:near",
    "beta:transfer:far", "beta:transfer:novel_combination", "beta:scaffolding:none", "beta:scaffolding:partial",
    "beta:scaffolding:worked", "beta:span:single_step", "beta:span:multi_step", "beta:span:whole_task",
    "beta:response:recognize", "beta:response:long_constructed", "beta:response:structured_steps",
    "beta:response:performance", "beta:tools:open", "alpha:z_panel", "alpha:z_origin", "gamma", "zeta", "G:s",
    "F:f_A1", "E:f_A1:retrieval", "F:f_B1", "E:f_B1:retrieval", "F:f_C1", "E:f_C1:retrieval",
    "F:f_A2", "E:f_A2:retrieval", "F:f_B2", "E:f_B2:retrieval", "F:f_C2", "E:f_C2:retrieval",
    "F:f_A3", "E:f_A3:retrieval", "F:f_B3", "E:f_B3:retrieval", "F:f_C3", "E:f_C3:retrieval",
    "F:f_A4", "E:f_A4:retrieval", "F:f_B4", "E:f_B4:retrieval", "F:f_C4", "E:f_C4:retrieval",
)

#: The first two learners' true values at a few coordinates and the generator's next ``integers(0, 2**30)``, as the
#: code the registered figures came from drew them (the bank still holding ``alpha:z_llm``; seed ``g-ad3-6:1.5/0/0``).
REGISTERED_DRAWS = {
    "beta:complexity:1": (0.5285126635740603, 0.36308669252260806),
    "alpha:z_panel": (0.2294252401454504, 1.2595795437970583),
    "gamma": (0.07954618268180985, 0.03765168988512943),
    "E:f_C4:retrieval": (0.21445227180722182, -1.1955746404417782),
}
REGISTERED_NEXT_DRAW = 347720213


def _point() -> P.HyperPoint:
    return next(p for p in P.hyper_grid() if p.key() == POINT)


def _what_moved(found: list[str]) -> str:
    expected = list(REGISTERED_NAMES)
    added = [name for name in found if name not in expected]
    removed = [name for name in expected if name not in found]
    first = next((i for i, (a, b) in enumerate(zip(found, expected, strict=False)) if a != b), None)
    return (f"G-AD3-6's truth bank changed its coordinates (added {added}, removed {removed}, first difference in order "
            f"at index {first}): the truth is drawn as one block per learner, so this redraws the registered learners. "
            f"Keep the registered realization (as ad_synthetic.registered_truth_normals does for alpha:z_llm) or "
            f"re-record the gate under docs/reviews/adaptive-difficulty-ad23.md")


def test_the_truth_bank_has_the_registered_coordinates_in_order():
    truth = A.hyperparameter_truth(_point(), seeds=2)
    assert truth.bank.names == list(REGISTERED_NAMES), _what_moved(truth.bank.names)


def test_the_first_learners_and_the_next_draw_are_the_registered_ones():
    truth = A.hyperparameter_truth(_point(), seeds=2)
    names = truth.bank.names
    found = {name: tuple(float(x) for x in truth.draws[:, names.index(name)]) for name in REGISTERED_DRAWS}
    moved = {name: (found[name], REGISTERED_DRAWS[name]) for name in REGISTERED_DRAWS
             if not np.allclose(found[name], REGISTERED_DRAWS[name], rtol=0.0, atol=1e-9)}
    assert not moved, (f"G-AD3-6's synthetic learners were redrawn (found, registered): {moved}; the gate's pinned "
                       f"figures belong to the registered draws")
    next_draw = int(truth.rng.integers(0, 1 << 30))
    assert next_draw == REGISTERED_NEXT_DRAW, (
        f"the generator after G-AD3-6's truth draw is not where the registered figures left it ({next_draw} against "
        f"{REGISTERED_NEXT_DRAW}): the answer order, served points and outcomes would all be redrawn")


def test_a_bank_that_no_longer_starts_as_registered_is_refused():
    rng = A.rng_for("g-ad3-6:refusal")
    with pytest.raises(AssertionError, match="registered learners cannot be drawn"):
        A.registered_truth_normals(rng, 2, list(REGISTERED_NAMES[1:]))
    where = REGISTERED_NAMES.index("alpha:z_panel")  # the retired weight sat just before it
    with pytest.raises(AssertionError, match="registered learners cannot be drawn"):
        A.registered_truth_normals(rng, 2, [*REGISTERED_NAMES[:where], A.REGISTERED_TRUTH_EXTRA,
                                            *REGISTERED_NAMES[where:]])
