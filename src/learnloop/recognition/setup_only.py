"""RE3 ``setup_only`` / First-Move Only micro-drill builder (WB3 DA6).

Extends RE3 recognition practice alongside ``spot_it`` with a pen-free 45–90s micro-drill
asking only for the problem setup, boundary conditions, or first symbolic move using
friendly numbers — reusable in Desktop System-1 Ignition and Mobile 2-Minute Waiting Room.
"""

from __future__ import annotations

from typing import Any, Literal

TEMPLATE_KIND = "setup_only"
SETUP_ONLY_FOCUSES: tuple[str, ...] = ("problem_setup", "boundary_conditions", "first_move")
DEFAULT_ESTIMATED_SECONDS = 60
MIN_ESTIMATED_SECONDS = 45
MAX_ESTIMATED_SECONDS = 90

_FOCUS_INSTRUCTIONS: dict[str, str] = {
    "problem_setup": (
        "State only the problem setup (knowns, unknowns, and governing equation) with friendly numbers. "
        "Do not carry out the full arithmetic."
    ),
    "boundary_conditions": (
        "Identify only the boundary/initial conditions, regime assumptions, and sign conventions needed before solving. "
        "Do not solve to a final number."
    ),
    "first_move": (
        "Write only the decisive first symbolic move (or substitution/decomposition) that unlocks this problem. "
        "Stop after the first step — no full calculation."
    ),
}

_FOCUS_RUBRIC: dict[str, list[str]] = {
    "problem_setup": [
        "Identifies the governing relationship or target quantity accurately.",
        "Assigns variables/inputs consistently without requiring full numerical evaluation.",
    ],
    "boundary_conditions": [
        "States the operative boundary/initial conditions or validity regime accurately.",
        "Notes any sign or normalization convention required for the setup.",
    ],
    "first_move": [
        "Names or writes a valid first symbolic transformation or method choice.",
        "Avoids fatal domain or sign errors in the opening step.",
    ],
}


def build_setup_only_prompt(
    *,
    practice_item_id: str,
    concept: str,
    source_problem: str,
    focus: Literal["problem_setup", "boundary_conditions", "first_move"] = "first_move",
    friendly_numbers: dict[str, int | float | str] | None = None,
    estimated_seconds: int = DEFAULT_ESTIMATED_SECONDS,
) -> dict[str, Any]:
    """Build a pen-free 45–90s ``RE3`` ``setup_only`` micro-drill prompt."""

    if focus not in SETUP_ONLY_FOCUSES:
        raise ValueError(f"Unsupported setup_only focus {focus!r}; expected one of {SETUP_ONLY_FOCUSES}")
    clean_problem = " ".join(str(source_problem or "").split())
    if not clean_problem:
        raise ValueError("source_problem must not be empty.")
    clamped_seconds = max(MIN_ESTIMATED_SECONDS, min(MAX_ESTIMATED_SECONDS, int(estimated_seconds)))
    instructions = _FOCUS_INSTRUCTIONS[focus]

    friendly_line = ""
    if friendly_numbers:
        pairs = ", ".join(f"{k} = {v}" for k, v in friendly_numbers.items())
        friendly_line = f" Use friendly values ({pairs})."

    prompt_md = (
        f"**Setup-Only ({clamped_seconds}s · pen-free)**\n\n"
        f"{clean_problem}\n\n"
        f"{instructions}{friendly_line}"
    )

    return {
        "practice_item_id": str(practice_item_id),
        "concept": str(concept),
        "template_kind": TEMPLATE_KIND,
        "focus": focus,
        "prompt": prompt_md,
        "instructions": instructions,
        "friendly_numbers": dict(friendly_numbers) if friendly_numbers else None,
        "estimated_seconds": clamped_seconds,
        "pen_free": True,
        "uncued": True,
        "rubric_criteria": list(_FOCUS_RUBRIC[focus]),
    }


def format_setup_only_grader_input(
    drill: dict[str, Any],
    learner_answer_md: str,
) -> dict[str, Any]:
    """Format a strictly blind-grader payload for a ``setup_only`` micro-drill.

    Carries ONLY the setup-only prompt, setup rubric scope, and learner answer — never
    learner history, reactions, hunches, or motivation anchors (L10 blindness).
    """

    answer = str(learner_answer_md or "").strip()
    return {
        "template_kind": TEMPLATE_KIND,
        "practice_item_id": str(drill["practice_item_id"]),
        "prompt_md": str(drill["prompt"]),
        "grading_scope": "setup_and_first_move_only",
        "penalize_missing_full_arithmetic": False,
        "rubric_criteria": list(drill.get("rubric_criteria") or _FOCUS_RUBRIC["first_move"]),
        "learner_answer_md": answer,
    }


__all__ = [
    "DEFAULT_ESTIMATED_SECONDS",
    "MAX_ESTIMATED_SECONDS",
    "MIN_ESTIMATED_SECONDS",
    "SETUP_ONLY_FOCUSES",
    "TEMPLATE_KIND",
    "build_setup_only_prompt",
    "format_setup_only_grader_input",
]
