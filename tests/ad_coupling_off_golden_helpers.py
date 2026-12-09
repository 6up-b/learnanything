"""The coupling-off golden of the AD coupling landing (modelling paper observations 7 and 9, the plan review's C5).

``learned_coupling`` is off in every vault (owner 2026-12-08), so that landing carries no tag on the claim that with
coupling off AD computes exactly what it computed before. :func:`compute` replays a fixed synthetic history through
``replay.run`` with ``coupling=False`` and digests the float64 bytes of what AD outputs: every view's state hash, the
serialized state rows and trace, and the projections and predictions of probe items on missing multi-facet
coordinates and on partially existing ones. The structure handed to the replay is coupled in every way the landing
changed (an LO named by more than three, two partners sharing a facet, items on two coupled facets), so it would
show if the off path ever read it.

``tests/goldens/ad_coupling_off.json`` was written by the code before the landing (``origin/main`` ``65837ad0f5``,
run with that commit's ``src`` first on the path): the digests are the base's own arithmetic, not this code's. The
second version floor rewrote it once: default replay settings lost the label signal (AD reads no label since
mvp-0.83), so the default banks hold no ``alpha:z_llm``; the rewritten digests are the ones ``origin/main``
``a57dfd0cf7`` computes with ``label_signal=False`` (checked when rewritten), and that code with its default still
reproduces the original file. Rewrite
it only for a deliberate change to coupling-off AD, under ``docs/algorithm-change-playbook.md``:
``python -m tests.ad_coupling_off_golden_helpers --write``.

Only APIs present before the landing are used, so the same module runs against both codes.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from learnloop.adaptive_difficulty import replay as RP
from learnloop.adaptive_difficulty.relatedness import VaultStructure
from learnloop.adaptive_difficulty.state import ItemSpec

GOLDEN = Path(__file__).resolve().parent / "goldens" / "ad_coupling_off.json"
SUBJECT = "s"
FEATURES = {"complexity": 1, "transfer": "near", "scaffolding": "none", "span": "single_step",
            "response": "short_constructed", "tools": ["closed_book"]}

#: LO -> its facets. ``g`` is shared by L3 and L4 (a repeated regressor with coupling on: observation 7).
LO_FACETS = {"L1": ["f1"], "L2": ["f2"], "L3": ["g"], "L4": ["g", "h4"], "L5": ["h5"], "L6": ["h6"]}


def structure() -> VaultStructure:
    facet_los: dict[str, list[str]] = {}
    for lo, facets in LO_FACETS.items():
        for facet in facets:
            facet_los.setdefault(facet, []).append(lo)
    # Every LO names L1 (L1 has five partners after symmetrizing: observation 9), and L1 names three.
    couplings = {lo: {"L1": 1.0} for lo in LO_FACETS if lo != "L1"}
    couplings["L1"] = {"L2": 1.0, "L3": 0.5, "L4": 0.25}
    couplings["L2"]["L3"] = 1.0
    return VaultStructure.fixed(facet_los=facet_los, lo_facets=LO_FACETS, couplings=couplings,
                                loadings={"rev:i2": {"h5": 0.5}})


def _spec(item: str, lo: str, weights: dict[str, float], *, capability: str = "retrieval",
          loadings: dict[str, float] | None = None) -> ItemSpec:
    return ItemSpec(item, lo, SUBJECT, capability, weights, features=FEATURES, loadings=loadings or {})


def _stamp(day: float) -> str:
    return f"2026-10-{12 + int(day):02d}T{int(day % 1 * 24):02d}:00:00Z"


def events() -> RP.Events:
    plan = [  # (day, item, LO, weights, category, loadings)
        (0.0, "i1", "L1", {"f1": 1.0}, 2, None),
        (0.25, "i2", "L2", {"f2": 0.6, "f1": 0.4}, 1, {"h5": 0.5}),  # two facets of coupled LOs, one new
        (0.5, "i3", "L3", {"g": 1.0}, 0, None),
        (1.0, "i4", "L4", {"g": 0.5, "h4": 0.5}, 2, None),
        (1.5, "i1", "L1", {"f1": 1.0}, 1, None),
        (2.0, "i5", "L5", {"h5": 0.7, "h6": 0.3}, 2, None),  # two new facets of two LOs coupled to L1
        (2.5, "i3", "L3", {"g": 1.0}, 2, None),
    ]
    attempts = []
    for n, (day, item, lo, weights, category, loadings) in enumerate(plan):
        attempts.append(RP.AttemptEvent(
            attempt_id=f"att{n:02d}", created_at=_stamp(day), at=day, learning_object_id=lo, practice_item_id=item,
            subject=SUBJECT, attempt_type="independent_attempt", eligible=True, reason=None, input_status="frozen",
            spec=_spec(item, lo, weights, loadings=loadings), category=category, warmth=0.0,
            served_at=_stamp(day), plan_presentation_id=f"pp{n:02d}", content_hash=f"rev:{item}", closes=()))
    claims = [RP.ClaimEvent("claim0", _stamp(0.0), -0.5, "global", (), 0.6)]
    opportunities = [RP.OpportunityEvent("opp0", _stamp(1.25), 1.25, "reading", "section", "L1", SUBJECT,
                                         {"f1": 1.0})]
    return RP.Events(attempts=attempts, claims=claims, opportunities=opportunities, structure=structure(),
                     lo_subject={lo: SUBJECT for lo in LO_FACETS}, lo_facets={k: list(v) for k, v in LO_FACETS.items()})


def probes() -> list[ItemSpec]:
    return [
        _spec("p_all_new", "L6", {"h6": 0.5, "n1": 0.3, "n2": 0.2}),  # missing multi-facet (h6 not answered on L6)
        _spec("p_partial", "L1", {"f1": 0.4, "f2": 0.3, "n1": 0.3}, loadings={"h4": 0.5}),  # existing and missing
        _spec("p_new_cell", "L2", {"f2": 0.5, "g": 0.5}, capability="explanation"),  # facets exist, cells do not
        _spec("p_coupled_new", "L5", {"h6": 0.5, "n3": 0.5}),
        _spec("p_seen", "L3", {"g": 1.0}),  # every coordinate exists
    ]


def _digest(*arrays: Any) -> str:
    digest = hashlib.sha256()
    for array in arrays:
        digest.update(np.ascontiguousarray(np.asarray(array, dtype=np.float64)).tobytes())
    return digest.hexdigest()


def _text(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=repr).encode()).hexdigest()


def compute() -> dict[str, str]:
    snap = RP.run(events(), RP.ReplaySettings(coupling=False))
    views = {"subject": snap.subject, **{f"lo:{lo}": view for lo, view in sorted(snap.los.items())}}
    out = {f"state:{name}": view.bank.state_hash() for name, view in views.items()}
    out["state_rows"] = _text(RP.state_rows(snap, as_of="2026-10-20T00:00:00Z"))
    out["trace"] = _text(snap.trace)
    for name, view in views.items():
        for spec in probes():
            u, extra_mean, extra_var = view.projection(spec, 0.0)
            m, v = view.prediction(spec)
            out[f"projection:{name}:{spec.item_id}"] = _digest(u, extra_mean, extra_var)
            out[f"prediction:{name}:{spec.item_id}"] = _digest(m, v)
    return out


if __name__ == "__main__":
    if "--write" in sys.argv:
        GOLDEN.write_text(json.dumps(compute(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    else:
        print(json.dumps(compute(), indent=1, sort_keys=True))
