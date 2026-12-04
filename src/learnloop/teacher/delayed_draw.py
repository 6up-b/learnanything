"""Teacher TE6's vault-or-generated draw for a landed node's retention check (spec_teacher_v2 §7.2; owner Q2).

A leaf: the node's retention forecast (``teacher.checks.cold_reference``), its check's mass and the lesson's close
read the same draw, and none of them may reach the lesson service. A single-use generated question is never
calibrated, so if generated questions ran easier or harder than the vault's, that offset would be absorbed into the
lesson weight with no way to separate them; where a vault question exists the source is therefore a randomized draw,
its propensity logged on the commitment, and the lesson weight learns the generated questions' difficulty offset from
the draws (``learner.lesson_weight``). Where none exists the check is generated (propensity 1).
"""

from __future__ import annotations

import hashlib
from typing import Any

#: The draw's rule (a changed rule is a new version).
DRAW_VERSION = "delayed_source_draw_v1"
#: Owner, 2026-11-20 (Q2): where a vault question exists, vault and generated are drawn 50/50.
VAULT_SHARE = 0.5
VAULT, GENERATED = "vault", "generated"


def _uniform(seed: str) -> float:
    """A uniform in [0, 1) from the seed (53 bits of a SHA-256, as the delayed picker's tie draws)."""

    digest = hashlib.sha256(f"{seed}:delayed_source".encode("utf-8")).digest()
    return (int.from_bytes(digest[:8], "big") >> 11) / float(1 << 53)


def seed_for(lesson_id: str, node_id: str) -> str:
    """The draw's seed: a function of the lesson and the node alone (both persisted ids), recorded on the commitment."""

    return hashlib.sha256(f"{DRAW_VERSION}|lesson:{lesson_id}:node:{node_id}".encode("utf-8")).hexdigest()


def source_draw(lesson_id: str, node_id: str, *, vault_item_id: str | None) -> dict[str, Any]:
    """The node's check source and what was decided: with no vault candidate, generated with propensity 1; otherwise a
    uniform from a seed naming the lesson and the node (never the candidates, so the forecast at landing and the close
    agree), vault below :data:`VAULT_SHARE`."""

    base = {"version": DRAW_VERSION, "vault_share": VAULT_SHARE, "vault_candidate": vault_item_id}
    if vault_item_id is None:
        return {**base, "source": GENERATED, "propensity": 1.0, "seed": None, "draw": None}
    seed = seed_for(lesson_id, node_id)
    draw = _uniform(seed)
    source = VAULT if draw < VAULT_SHARE else GENERATED
    return {**base, "source": source, "propensity": VAULT_SHARE if source == VAULT else 1.0 - VAULT_SHARE,
            "seed": seed, "draw": draw}


__all__ = ["DRAW_VERSION", "GENERATED", "VAULT", "VAULT_SHARE", "seed_for", "source_draw"]
