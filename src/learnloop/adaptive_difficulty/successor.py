"""The AD2+AD3 successor's gate and its five switches (spec_adaptive_difficulty_v1 §11.1).

One successor (``mvp-0.30``), five switches under ``[adaptive_difficulty]``,
each restoring its part of the predecessor exactly, and composing (the
generation contract, where the prompt names a feature point with no band, has
no switch of its own: it runs under the master switch):

* ``selection``: the serve and commission draws, substitution, deferrals;
* ``promoted_predictor``: live decisions and readiness read the subject view
  (off: each LO's own view, and no AD readiness numbers); off makes
  ``learned_coupling``, ``reading_opportunities`` and ``reading_self_check``
  moot for live decisions (the subject view still computes its receipts);
* ``learned_coupling``: loadings, couplings and their proposal (off: the
  subject view at its uniform-sharing points, no proposal call);
* ``reading_opportunities``: reading transitions (off makes
  ``reading_self_check`` moot);
* ``reading_self_check``: the verdict term (D22).

The master switch ``adaptive_difficulty.enabled`` turns everything off.

Outside the successor: ``reading_dose_offers`` (D21), which acts at every
version (it changes what the Reader may offer, not any persisted meaning).
"""

from __future__ import annotations

from typing import Any

from learnloop.algorithm_versions import ADAPTIVE_DIFFICULTY_ALGORITHM_VERSION

from learnloop.adaptive_difficulty.switches import ad_enabled

SUCCESSOR = ADAPTIVE_DIFFICULTY_ALGORITHM_VERSION
SWITCHES = ("selection", "promoted_predictor", "learned_coupling", "reading_opportunities", "reading_self_check")
DOSE_SWITCH = "reading_dose_offers"


def _section(config: Any) -> Any:
    return getattr(config, "adaptive_difficulty", None)


def successor_active(config: Any) -> bool:
    """The master switch on."""

    return ad_enabled(config)


def switch_on(config: Any, name: str) -> bool:
    """One of the five switches, under the master switch."""

    if name not in SWITCHES:
        raise ValueError(f"unknown AD2+AD3 switch {name!r}")
    return successor_active(config) and bool(getattr(_section(config), name, False))


def selection_on(config: Any) -> bool:
    return switch_on(config, "selection")


def subject_view_live(config: Any) -> bool:
    """Live decisions read the subject view (``promoted_predictor``)."""

    return switch_on(config, "promoted_predictor")


def coupling_on(config: Any) -> bool:
    return switch_on(config, "learned_coupling")


def reading_on(config: Any) -> bool:
    return switch_on(config, "reading_opportunities")


def verdicts_on(config: Any) -> bool:
    return reading_on(config) and switch_on(config, "reading_self_check")


LESSON_SWITCH = "lesson_opportunities"


def lesson_opportunities_on(config: Any) -> bool:
    """Teacher TE3a (spec_teacher_v1 rev 5 §14.2): lesson opportunities are swept, applied by the subject view and read
    by the objective's lesson interface. ``adaptive_difficulty.lesson_opportunities`` (its successor mvp-0.52's switch),
    under the master switch; off, AD is its predecessor exactly and the objective keeps RO4's placeholder."""

    return successor_active(config) and bool(getattr(_section(config), LESSON_SWITCH, False))


def dose_offers_on(config: Any) -> bool:
    """The Reader's dose arm (outside the successor; every version)."""

    return ad_enabled(config) and bool(getattr(_section(config), DOSE_SWITCH, False))


def label_signal_read(config: Any) -> bool:
    """AD reads the difficulty label as the signal ``z_llm``: below the AD label retirement's tag only (no switch)."""

    from learnloop.algorithm_versions import ad_label_signal_retired

    algorithms = getattr(config, "algorithms", None)
    return not ad_label_signal_retired(getattr(algorithms, "algorithm_version", None))


HISTORY_FALLBACKS = ("exclude", "current_content")


def history_fallback(config: Any) -> str:
    """How AD reads a historical attempt whose exact item revision was not saved
    (``adaptive_difficulty.history_fallback``; owner decision 2026-10-19): ``"current_content"``
    (the default) reads it against today's item text, ``"exclude"`` leaves it out. AD's own
    setting, passed to field's revision resolution for AD's reads only; ``field.legacy_fallback``,
    which the field harness and its projections read, is unchanged."""

    value = str(getattr(_section(config), "history_fallback", "current_content") or "current_content")
    if value not in HISTORY_FALLBACKS:
        raise ValueError("adaptive_difficulty.history_fallback must be exclude or current_content")
    return value


def settings(config: Any) -> dict[str, bool]:
    return {
        "successor": successor_active(config),
        **{name: switch_on(config, name) if name in SWITCHES else False for name in SWITCHES},
        "subject_view_live": subject_view_live(config),
        "reading_dose_offers": dose_offers_on(config),
        **({LESSON_SWITCH: True} if lesson_opportunities_on(config) else {}),
    }


__all__ = [
    "DOSE_SWITCH",
    "HISTORY_FALLBACKS",
    "LESSON_SWITCH",
    "SUCCESSOR",
    "SWITCHES",
    "coupling_on",
    "dose_offers_on",
    "history_fallback",
    "lesson_opportunities_on",
    "reading_on",
    "selection_on",
    "settings",
    "subject_view_live",
    "successor_active",
    "switch_on",
    "verdicts_on",
]
