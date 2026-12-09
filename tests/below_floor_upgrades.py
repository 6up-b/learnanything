"""The upgrade rows the second floor removed (mvp-0.59 to mvp-0.84), for the tests that still exercise them.

``learnloop.ops.upgrades.UPGRADES`` starts at the floor (ADR-019), so no vault this code opens can take these rows:
production's route from below the floor is the code tagged ``pre-floor-mvp-0.84``. Tests that build a vault below
the floor on purpose (through ``tests/helpers.py``'s allowance) and upgrade it across one of these tags, to show a
predecessor's path or a row's activation, put the rows back for that test with the ``below_floor_upgrades`` fixture
(or :func:`install` in a process a test spawns). Each test that uses this module goes with the gate it exercises
(``docs/reviews/refactor-floor-2-design.md`` §5), and this module goes with the last of them.

Five activations of their own (mvp-0.65 application order, mvp-0.66 lifecycle inputs, mvp-0.67 mastery seeds,
mvp-0.72 frozen grade curves, mvp-0.79 revised probe beliefs) left ``ops/upgrades`` with the floor's upgrade-only
code. Their rows here take the plain activation each ended with (a whole-vault rebuild) and record nothing of what
the real one froze: a test crossing one of those tags tests the gate it names, never that activation. The capture
tag's activation (mvp-0.82) is still production's, kept for the migration-head fixture's walk to the head.
"""

from __future__ import annotations

import pytest

from learnloop.algorithm_versions import (
    AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION,
    APPLICATION_ORDER_ALGORITHM_VERSION,
    COMMITTED_CHECK_DELIVERY_ALGORITHM_VERSION,
    DELAYED_GENERATED_ALGORITHM_VERSION,
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION,
    EVIDENCE_READING_FIX_ALGORITHM_VERSION,
    EXAM_STRATA_RETIRED_ALGORITHM_VERSION,
    FACET_BELIEF_FIX_ALGORITHM_VERSION,
    FORECAST_SCORING_ALGORITHM_VERSION,
    GRADE_CHANNEL_FIX_ALGORITHM_VERSION,
    INLINE_CHECK_ALGORITHM_VERSION,
    LABEL_RETIRED_ALGORITHM_VERSION,
    LESSON_WEIGHT_CURVES_ALGORITHM_VERSION,
    LESSON_WEIGHT_FACTS_ALGORITHM_VERSION,
    LIFECYCLE_INPUTS_ALGORITHM_VERSION,
    MASTERY_SEED_ALGORITHM_VERSION,
    NOT_RIGHT_NOW_ALGORITHM_VERSION,
    OUTCOME_FIXES_ALGORITHM_VERSION,
    PAD_TEXT_ALGORITHM_VERSION,
    PROBE_ROUTER_ALGORITHM_VERSION,
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION,
    REVISED_PROBE_READING_ALGORITHM_VERSION,
    SECTION_END_ALGORITHM_VERSION,
    SELECTED_FORECAST_ALGORITHM_VERSION,
    UNTAKEN_EPISODE_END_ALGORITHM_VERSION,
    WB3_ALGORITHM_VERSION,
)
from learnloop.ops import upgrades
from learnloop.ops.upgrades import (
    Link,
    idempotent_projection,
    legacy_diagnosis_inputs_then_projection,
    whole_vault_rebuild,
)

#: The removed rows, oldest first, each with the activation it had in the table (``git show`` the floor move's
#: parent, ``src/learnloop/ops/upgrades.py``, for each row's reason), the five above excepted.
BELOW_FLOOR_UPGRADES: tuple[Link, ...] = (
    Link(FACET_BELIEF_FIX_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(GRADE_CHANNEL_FIX_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(EVIDENCE_READING_FIX_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(COMMITTED_CHECK_DELIVERY_ALGORITHM_VERSION, idempotent_projection),
    Link(SECTION_END_ALGORITHM_VERSION, idempotent_projection),
    Link(UNTAKEN_EPISODE_END_ALGORITHM_VERSION, idempotent_projection),
    Link(APPLICATION_ORDER_ALGORITHM_VERSION, whole_vault_rebuild),  # its own activation: gone (above)
    Link(LIFECYCLE_INPUTS_ALGORITHM_VERSION, whole_vault_rebuild),  # its own activation: gone (above)
    Link(MASTERY_SEED_ALGORITHM_VERSION, whole_vault_rebuild),  # its own activation: gone (above)
    Link(PAD_TEXT_ALGORITHM_VERSION, idempotent_projection),
    Link(INLINE_CHECK_ALGORITHM_VERSION, idempotent_projection),
    Link(PROBE_ROUTER_ALGORITHM_VERSION, idempotent_projection),
    Link(LABEL_RETIRED_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(LESSON_WEIGHT_CURVES_ALGORITHM_VERSION, whole_vault_rebuild),  # its own activation: gone (above)
    Link(FORECAST_SCORING_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(SELECTED_FORECAST_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(LESSON_WEIGHT_FACTS_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(OUTCOME_FIXES_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(PROBE_ROUTER_FIXES_ALGORITHM_VERSION, idempotent_projection),
    Link(WB3_ALGORITHM_VERSION, idempotent_projection),
    Link(REVISED_PROBE_READING_ALGORITHM_VERSION, whole_vault_rebuild),  # its own activation: gone (above)
    Link(DELAYED_GENERATED_ALGORITHM_VERSION, idempotent_projection),
    Link(NOT_RIGHT_NOW_ALGORITHM_VERSION, idempotent_projection),
    Link(DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION, legacy_diagnosis_inputs_then_projection),
    Link(AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION, whole_vault_rebuild),
    Link(EXAM_STRATA_RETIRED_ALGORITHM_VERSION, idempotent_projection),
)

#: The table as it stood before the floor moved: the removed rows, then production's.
ALL_UPGRADES: tuple[Link, ...] = (*BELOW_FLOOR_UPGRADES, *upgrades.UPGRADES)


def link_for(tag: str) -> Link:
    """The row for ``tag`` in :data:`ALL_UPGRADES`."""

    return next(link for link in ALL_UPGRADES if link.tag == tag)


def install(vault_root: str | None = None) -> None:
    """Put the removed rows back in this process (a process a test spawns; a test uses the fixture), and let the
    test's vault at ``vault_root`` open below the floor here too (the suite's allowance is per process)."""

    upgrades.UPGRADES = ALL_UPGRADES
    if vault_root is not None:
        from pathlib import Path

        from tests.helpers import allow_below_floor

        allow_below_floor(Path(vault_root))


@pytest.fixture()
def below_floor_upgrades(monkeypatch):
    """The removed rows back in ``upgrades.UPGRADES`` for one test."""

    monkeypatch.setattr(upgrades, "UPGRADES", ALL_UPGRADES)
    return ALL_UPGRADES
