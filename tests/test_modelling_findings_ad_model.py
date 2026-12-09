"""Modelling-paper observations 7 and 9 and the plan review's C5: AD's subject-view coordinate creation
(``adaptive_difficulty.model.Bank``, ``adaptive_difficulty.relatedness.VaultStructure``,
``adaptive_difficulty.state.View.projection``). All are reached only with ``learned_coupling`` on (off by default and
in every vault, owner 2026-12-08). Triage: ``docs/reviews/modelling-paper-findings-triage.md`` sections 7 and 9, C5
and "Landing: AD coupling".
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from learnloop.adaptive_difficulty import model as M
from learnloop.adaptive_difficulty import priors as P
from learnloop.adaptive_difficulty.relatedness import VaultStructure
from learnloop.adaptive_difficulty.state import ItemSpec, View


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


def test_07_a_virtual_coordinate_predicts_what_the_created_one_holds():
    """Before the coupling landing ``Bank.virtual`` assigned a repeated regressor (last write wins) where creation
    summed it: at the grid's most-coupled row the virtual F:f had mean 0.2033 and variance 0.6859, the created one
    0.6098 and 0.9703."""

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


def _many_name_one() -> VaultStructure:
    """``L`` named by four LOs (three strongly, one moderately), each with its own facet."""

    return VaultStructure.fixed(
        facet_los={"f": ["L"], "g1": ["M1"], "g2": ["M2"], "g3": ["M3"], "g4": ["M4"]},
        lo_facets={"L": ["f"], "M1": ["g1"], "M2": ["g2"], "M3": ["g3"], "M4": ["g4"]},
        couplings={"M1": {"L": 1.0}, "M2": {"L": 1.0}, "M3": {"L": 1.0}, "M4": {"L": 0.5}})


def test_09_the_prior_correlation_of_two_coupled_facets_does_not_depend_on_creation_order():
    """Before the coupling landing each LO kept its own top three after symmetrizing (L kept M1-M3, M4 kept L), so
    the prior correlation of F:f and F:g4 was 0.375 when f was created first and 0.0 when g4 was."""

    structure = _many_name_one()
    assert ("M4" in structure.coupling("L")) == ("L" in structure.coupling("M4"))

    def correlation(order: list[str]) -> np.ndarray:
        bank = M.Bank(P.hyper_grid(), structure=structure)
        for facet in order:
            bank.ensure_facet(facet)
        return bank.corr0("F:f", "F:g4")

    np.testing.assert_allclose(correlation(["f", "g4"]), correlation(["g4", "f"]), atol=1e-12)


def test_09_the_matching_is_symmetric_and_capped_and_keeps_the_strongest_pairs():
    """The greedy symmetric b-matching: on random proposals every kept pair is kept on both sides at one strength,
    no LO keeps more than ``MAX_COUPLED``, and a dropped pair has an end that is full of pairs at least as strong."""

    rng = np.random.default_rng(9)
    los = [f"L{k:02d}" for k in range(12)]
    for _ in range(50):
        couplings = {lo: {str(o): float(rng.choice([0.25, 0.5, 1.0]))
                          for o in rng.choice([x for x in los if x != lo], size=P.MAX_COUPLED, replace=False)}
                     for lo in los}
        structure = VaultStructure.fixed(facet_los={}, lo_facets={}, couplings=couplings)
        kept = {lo: structure.coupling(lo) for lo in los}
        for lo in los:
            assert len(kept[lo]) <= P.MAX_COUPLED
            for other, value in kept[lo].items():
                assert kept[other][lo] == value
        for lo in los:
            for other in couplings[lo]:
                if other in kept[lo]:
                    continue
                value = 0.5 * (couplings[lo].get(other, 0.0) + couplings[other].get(lo, 0.0))
                full = [end for end in (lo, other) if len(kept[end]) == P.MAX_COUPLED
                        and min(kept[end].values()) >= value]
                assert full, (lo, other, value, kept[lo], kept[other])


def test_09_a_proposal_in_force_later_changes_the_matching_only_from_its_time():
    """The matching is computed per set of proposals in force (``at``), so a later run reaches only later creations."""

    from learnloop.adaptive_difficulty.relatedness import _UnitProposal

    structure = VaultStructure(facet_los={}, lo_facets={}, couplings={
        "A": [_UnitProposal(float("-inf"), {"B": 1.0}), _UnitProposal(5.0, {"C": 1.0})]})
    assert structure.coupling("A", at=1.0) == {"B": 1.0 * 0.5}
    assert structure.coupling("A", at=6.0) == {"C": 0.5}
    assert structure.coupling("B", at=6.0) == {}


def test_09_the_matching_cache_keeps_one_matching_whatever_the_proposal_history():
    """The review of the coupling landing: a cache keyed per proposal boundary kept one matching per boundary visited
    (1,000 for 1,000 proposals). Only the latest is kept; an earlier time recomputes, with the same result as a
    structure that never cached."""

    from learnloop.adaptive_difficulty.relatedness import _UnitProposal

    rng = np.random.default_rng(91)
    los = [f"L{k:02d}" for k in range(8)]

    def proposals() -> dict[str, list]:
        out: dict[str, list] = {lo: [] for lo in los}
        for k in range(400):
            lo = los[k % len(los)]
            others = [o for o in los if o != lo]
            out[lo].append(_UnitProposal(float(k), {str(o): float(rng.choice([0.25, 0.5, 1.0]))
                                                    for o in rng.choice(others, size=3, replace=False)}))
        return out

    history = proposals()
    cached = VaultStructure(facet_los={}, lo_facets={}, couplings=history)
    times = [*np.linspace(-1.0, 401.0, 600), 3.5, 250.0, -5.0, 399.0, 12.0]  # forward, then back and forth
    for at in times:
        fresh = VaultStructure(facet_los={}, lo_facets={}, couplings=history)
        assert {lo: cached.coupling(lo, at=float(at)) for lo in los} == {lo: fresh.coupling(lo, at=float(at))
                                                                         for lo in los}
        assert cached._kept is None or isinstance(cached._kept, tuple)
    assert isinstance(cached._kept, tuple) and len(cached._kept) == 2


def test_c5_two_new_coupled_facets_on_one_item_carry_their_mutual_covariance():
    """The plan review's C5: ``View.projection`` virtualized each new coordinate against the existing ones only, so an
    item on two new coupled facets was predicted as if their topic parts were independent, while answering it
    creates the second regressed on the first. The prediction must equal the one after the item's coordinates are
    created (exact for a Gaussian: creating a coordinate no observation touched changes no prediction)."""

    structure = VaultStructure.fixed(
        facet_los={"f": ["L"], "g": ["M"], "h": ["N"]}, lo_facets={"L": ["f"], "M": ["g"], "N": ["h"]},
        couplings={"L": {"M": 1.0, "N": 0.5}, "M": {"N": 1.0}})
    bank = M.Bank(P.hyper_grid(), structure=structure)
    view = View(bank, subject_view=True)
    seen = ItemSpec("i0", "N", "s", "retrieval", {"h": 1.0})
    for _ in range(3):
        view.observe(seen, 2, 0.0)  # an existing coupled facet, so the chain has an existing regressor too
    spec = ItemSpec("i1", "L", "s", "retrieval", {"f": 0.5, "g": 0.5})
    virtual = view.prediction(spec)
    created = View(bank.copy(), subject_view=True)
    created.ensure(spec, 0.0)
    after = created.prediction(spec)
    np.testing.assert_allclose(virtual[0], after[0], rtol=1e-9, atol=1e-12)
    np.testing.assert_allclose(virtual[1], after[1], rtol=1e-9, atol=1e-12)


def _count_reach(monkeypatch) -> dict[str, int]:
    """Counters on the three changed paths: pairs the matching keeps, regressions with coefficients, chained
    virtual coordinates."""

    reached = {"pairs": 0, "regressed": 0, "chained": 0}
    kept_pairs, terms, after = VaultStructure.kept_pairs, M.Bank._regression_terms, M.Bank.virtual_after

    def counting_pairs(self, at):
        out = kept_pairs(self, at)
        reached["pairs"] += sum(len(v) for v in out.values())
        return out

    def counting_terms(self, regression, variance):
        out = terms(self, regression, variance)
        reached["regressed"] += out[1] is not None
        return out

    def counting_after(self, name, regression, earlier):
        reached["chained"] += regression is not None and any(r in earlier for r in regression.regressors)
        return after(self, name, regression, earlier)

    monkeypatch.setattr(VaultStructure, "kept_pairs", counting_pairs)
    monkeypatch.setattr(M.Bank, "_regression_terms", counting_terms)
    monkeypatch.setattr(M.Bank, "virtual_after", counting_after)
    return reached


def test_with_learned_coupling_off_ad_computes_the_base_codes_bytes(monkeypatch):
    """The untagged claim as an equality: a fixed synthetic history replayed with coupling off (its structure coupled
    in every way the landing changed) gives every view's state hash, the serialized state rows and trace, and the
    float64 bytes of the projections and predictions of probes on missing multi-facet and partially existing
    coordinates, exactly as the code before the landing computed them (``tests/goldens/ad_coupling_off.json``, written
    by ``origin/main`` ``65837ad0f5``, rewritten label-free at the second floor; ``tests/ad_coupling_off_golden_helpers.py``). A one-ULP change to a predicted
    variance fails it (checked when it was written). None of the changed paths is reached."""

    from tests.ad_coupling_off_golden_helpers import GOLDEN, compute

    reached = _count_reach(monkeypatch)
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    computed = compute()
    assert sorted(computed) == sorted(golden)
    moved = sorted(key for key in golden if computed[key] != golden[key])
    assert not moved, moved
    assert reached == {"pairs": 0, "regressed": 0, "chained": 0}


def test_with_learned_coupling_off_the_coupling_landing_is_never_reached(tmp_path, monkeypatch):
    """Why the coupling landing needs no tag (owner 2026-12-08: ``learned_coupling`` is off in every vault): with it
    off the structure holds no coupling, so the matching keeps no pair, no coordinate is regressed and no virtual
    coordinate is chained, and AD's replay, rebuild and predictions are those of the code before it. The same vault
    with coupling on reaches the matching and the regression (the control). The equality with the base code's bytes
    is :func:`test_with_learned_coupling_off_ad_computes_the_base_codes_bytes`."""

    from learnloop.adaptive_difficulty import relatedness as R
    from learnloop.adaptive_difficulty import replay as RP
    from learnloop.daily_plan.engine import build_plan
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault

    from tests.ad23_fakes import COUPLED, ProposalLLM, env_for
    from tests.ad3_subject_view_helpers import MINE, OTHER, _serve_and_answer, _two_los

    paths = _two_los(tmp_path, ad=COUPLED)
    vault = load_vault(paths.root)
    repository = Repository(paths.sqlite_path)
    inputs = R.subject_inputs(vault, repository, "linear-algebra")
    los = [row["learning_object_id"] for row in inputs["payload"]["learning_objects"]]
    proposal = {"items": [], "learning_objects": [
        {"learning_object_id": lo, "related": [{"learning_object_id": other, "strength": "strong", "why": "related"}
                                               for other in los if other != lo]} for lo in los]}
    assert R.propose_subject(vault, repository, "linear-algebra", client=ProposalLLM(proposal)).status == "ok"
    assert R.adopt(repository, "linear-algebra", adopted_by="test")
    env, clock = env_for(paths, items=OTHER + MINE)
    build_plan(env, kind="normal", budget=20.0, remembered=20, minutes_source="chip")
    assert _serve_and_answer(paths, env, clock, correct=True, steps=6)

    reached = _count_reach(monkeypatch)

    def replay(on: bool) -> dict[str, int]:
        reached.update(pairs=0, regressed=0, chained=0)
        current = load_vault(paths.root)
        current.config.adaptive_difficulty.learned_coupling = on
        RP.clear_cache()
        RP.rebuild(current, repository)
        snap = RP.snapshot(current, repository)
        subject = snap.subject.bank
        probe = ItemSpec("probe", "lo_other", "linear-algebra", "retrieval", {"f_new": 0.5, "f_new2": 0.5})
        for view in [snap.subject, *snap.los.values()]:
            view.prediction(probe)
        assert subject.d > 0
        return dict(reached)

    assert replay(False) == {"pairs": 0, "regressed": 0, "chained": 0}
    control = replay(True)
    assert control["pairs"] > 0 and control["regressed"] > 0, control
