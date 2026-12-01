"""Reading Path v3 & Goal Posture RPCs (spec §2, §9, WB3-1).

Desktop only: workflow & display helpers, zero model calls, zero mastery/FSRS/evidence writes.
Registers:
- ``desk.set_posture``
- ``goal.set_posture``
- ``desk.assemble_for_intent``
- ``path.dependency_trace``
- ``path.pass_state``
- ``path.complete_pass1``
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from learnloop.curriculum.path_v3 import (
    dependency_trace,
    get_pass_state,
    record_pass1_complete,
)
from learnloop.desks.posture import (
    assemble_for_intent,
    set_desk_posture,
    set_goal_posture,
)
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, Verbatim, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import method

#: Every RPC this module registers.
PATH_V3_RPCS: tuple[str, ...] = (
    "desk.set_posture",
    "goal.set_posture",
    "desk.assemble_for_intent",
    "path.dependency_trace",
    "path.pass_state",
    "path.complete_pass1",
)


class DeskSetPostureInput(ParamsModel):
    desk_id: str = Field(min_length=1)
    posture: Literal["syllabus", "quest"]


class GoalSetPostureInput(ParamsModel):
    goal_id: str = Field(min_length=1)
    posture: Literal["syllabus", "quest"]


class AssembleForIntentInput(ParamsModel):
    intent_kind: str = Field(min_length=1)
    ref_id: str = Field(min_length=1)
    posture: Literal["syllabus", "quest"] | None = None
    goal_id: str | None = None
    extraction_id: str | None = None
    source_id: str | None = None
    span_id: str | None = None
    title: str | None = None
    include_reading_path: bool = False


class DependencyTraceInput(ParamsModel):
    goal_id: str = Field(min_length=1)
    target_lo_id: str = Field(min_length=1)


class PassStateInput(ParamsModel):
    extraction_id: str = Field(min_length=1)
    section_id: str = Field(min_length=1)
    goal_id: str | None = None


class CompletePass1Input(ParamsModel):
    extraction_id: str = Field(min_length=1)
    section_id: str = Field(min_length=1)
    goal_id: str | None = None
    pre_questions: list[Any] | None = None
    completed_at: str | None = None


@method("desk.set_posture", DeskSetPostureInput)
def desk_set_posture_handler(ctx: SidecarContext, params: DeskSetPostureInput) -> dict[str, Any]:
    """Toggle a desk's workbench posture ('syllabus' | 'quest')."""

    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            result = set_desk_posture(connection, params.desk_id, params.posture)
            connection.commit()
    except KeyError as exc:
        raise SidecarError("desk_not_found", str(exc)) from exc
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


@method("goal.set_posture", GoalSetPostureInput)
def goal_set_posture_handler(ctx: SidecarContext, params: GoalSetPostureInput) -> dict[str, Any]:
    """Persist a goal's workbench posture ('syllabus' | 'quest') in ``goals.yaml`` and reload."""

    vault, _repository = ctx.require_vault()
    try:
        result = set_goal_posture(vault.root, params.goal_id, params.posture)
    except KeyError as exc:
        raise SidecarError("goal_not_found", str(exc)) from exc
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    ctx.reload(maintenance=False)
    return versioned(result)


@method("desk.assemble_for_intent", AssembleForIntentInput)
def desk_assemble_for_intent_handler(ctx: SidecarContext, params: AssembleForIntentInput) -> dict[str, Any]:
    """Auto-materialize or focus a Desk strip for a Goal LO, Quest milestone, or Today reading block."""

    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            result = assemble_for_intent(
                connection,
                params.intent_kind,
                params.ref_id,
                posture=params.posture,
                goal_id=params.goal_id,
                extraction_id=params.extraction_id,
                source_id=params.source_id,
                span_id=params.span_id,
                title=params.title,
                include_reading_path=params.include_reading_path,
            )
            connection.commit()
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    for win in result.get("windows", []):
        if isinstance(win.get("view"), dict):
            win["view"] = Verbatim(win["view"])
    return versioned(result)


@method("path.dependency_trace", DependencyTraceInput)
def path_dependency_trace_handler(ctx: SidecarContext, params: DependencyTraceInput) -> dict[str, Any]:
    """Return Marimo asymmetric upstream blockers and downstream unlocks for a target LO."""

    vault, repository = ctx.require_vault()
    with repository.connection() as connection:
        result = dependency_trace(connection, params.goal_id, params.target_lo_id, vault=vault)
    return versioned(result)


@method("path.pass_state", PassStateInput)
def path_pass_state_handler(ctx: SidecarContext, params: PassStateInput) -> dict[str, Any]:
    """Read Timeful Pass-1 / Pass-2 state and Pass-2 eligibility for a section."""

    _vault, repository = ctx.require_vault()
    with repository.connection() as connection:
        result = get_pass_state(connection, params.extraction_id, params.section_id, goal_id=params.goal_id)
    return versioned(result)


@method("path.complete_pass1", CompletePass1Input)
def path_complete_pass1_handler(ctx: SidecarContext, params: CompletePass1Input) -> dict[str, Any]:
    """Record Pass-1 completion and optional pre-questions for a section."""

    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            result = record_pass1_complete(
                connection,
                params.extraction_id,
                params.section_id,
                goal_id=params.goal_id,
                pre_questions=params.pre_questions,
                completed_at=params.completed_at,
            )
            connection.commit()
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)
