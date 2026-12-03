"""Daily Adherence, Habit Architecture & Practice Craft RPCs (WB3 DA1–DA8).

Registers:
- ``adherence.launch_surface``: zero-decision System-1 launch card + 60–90s Ignition + rings + 14d rhythm + 28d trends.
- ``adherence.set_pause_day``: append-only Pause/Rest Day event preserving streak honesty.
- ``adherence.set_cliffhanger``: append-only Zeigarnik "Handle for tomorrow?" cue.
- ``adherence.ambient_thread``: anti-habituation single-thread status (never a debt count).
- ``adherence.wrap_up_summary``: L4 display-only whole-library retention context & Peak-End receipts.
- ``practice.defer_not_now``: guilt-free exponential-backoff deferral (1d -> 3d -> 7d) + 3x triage prompt.
- ``practice.record_reaction``: append-only 1-tap metacognitive friction chip (never FSRS / blind grader).
- ``practice.motivation_anchor``: strictly post-answer (the vault's recorded answer) autobiographical origin anchor
  (user-authored / goal-linked only).
- ``figure.overlay_learner_step``: amber-dashed learner step overlay for Show Me / Marimo figures (help only).
"""

from __future__ import annotations

from contextlib import closing
from typing import Any, Literal

from pydantic import Field

from learnloop.daily_plan.adherence.ambient import build_ambient_thread
from learnloop.daily_plan.adherence.cliffhangers import MAX_CLIFFHANGER_CHARS, record_cliffhanger
from learnloop.daily_plan.adherence.deferrals import defer_item
from learnloop.daily_plan.adherence.ignition import build_launch_surface
from learnloop.daily_plan.adherence.pause_days import compute_humane_streak, set_pause_day
from learnloop.daily_plan.adherence.wrap_up import build_wrap_up_summary
from learnloop.clock import SystemClock
from learnloop.companion.hunch import get_motivation_anchor
from learnloop.db.connection import connect
from learnloop.figures.overlay_step import OverlayStepError, build_learner_step_overlay
from learnloop.attempts.reactions import record_attempt_reaction
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import method

ADHERENCE_RPCS: tuple[str, ...] = (
    "adherence.launch_surface",
    "adherence.set_pause_day",
    "adherence.set_cliffhanger",
    "adherence.ambient_thread",
    "adherence.wrap_up_summary",
    "practice.defer_not_now",
    "practice.record_reaction",
    "practice.motivation_anchor",
    "figure.overlay_learner_step",
)

ADHERENCE_PHONE_RPCS: tuple[str, ...] = (
    "adherence.launch_surface",
    "adherence.set_pause_day",
    "adherence.set_cliffhanger",
    "adherence.wrap_up_summary",
    "practice.defer_not_now",
    "practice.record_reaction",
    "practice.motivation_anchor",
)


def _today_iso(explicit: str | None) -> str:
    if explicit:
        return str(explicit).strip()[:10]
    return SystemClock().now().date().isoformat()


class LaunchSurfaceInput(ParamsModel):
    today: str | None = None
    planned_recall_target: int = Field(default=3, ge=1, le=50)


class SetPauseDayInput(ParamsModel):
    day: str = Field(min_length=10, max_length=10)
    action: Literal["pause", "cancel"] = "pause"
    reason: Literal["rest", "travel", "crunch", "other"] = "rest"
    note: str | None = Field(default=None, max_length=280)


class SetCliffhangerInput(ParamsModel):
    text: str = Field(min_length=1, max_length=MAX_CLIFFHANGER_CHARS)
    session_id: str | None = None
    desk_id: str | None = None
    goal_id: str | None = None


class AmbientThreadInput(ParamsModel):
    today: str | None = None
    rotation_index: int | None = None


class WrapUpSummaryInput(ParamsModel):
    today: str | None = None
    session_id: str | None = None


class DeferNotNowInput(ParamsModel):
    practice_item_id: str = Field(min_length=1, max_length=200)
    session_id: str | None = None
    triage_resolution: Literal["pending", "rewritten", "linked", "retired"] | None = None


class RecordReactionInput(ParamsModel):
    attempt_id: str = Field(min_length=1, max_length=200)
    reaction: Literal["parroting", "fuzzy_why", "wall_of_text", "already_solid"]


class MotivationAnchorInput(ParamsModel):
    practice_item_id: str = Field(min_length=1, max_length=200)
    # The attempt the learner's feedback shows: whether it answers this serving is read from the vault.
    attempt_id: str | None = Field(default=None, max_length=200)
    is_user_authored: bool | None = None
    is_goal_linked: bool | None = None


class OverlayLearnerStepInput(ParamsModel):
    figure_id: str | None = None
    figure_spec: dict[str, Any] | None = None
    expression: str | None = Field(default=None, max_length=2000)
    params: dict[str, float] | None = None
    label: str = Field(default="Your step", max_length=80)
    panel_index: int = Field(default=0, ge=0, le=3)


@method("adherence.launch_surface", LaunchSurfaceInput)
def adherence_launch_surface(ctx: SidecarContext, params: LaunchSurfaceInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    today = _today_iso(params.today)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        payload = build_launch_surface(
            connection,
            vault.config,
            today,
            planned_recall_target=params.planned_recall_target,
        )
    return versioned(payload)


@method("adherence.set_pause_day", SetPauseDayInput)
def adherence_set_pause_day(ctx: SidecarContext, params: SetPauseDayInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            event = set_pause_day(
                connection,
                params.day,
                action=params.action,
                reason=params.reason,
                note=params.note,
            )
            streak = compute_humane_streak(connection, params.day)
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"event": event, "streak": streak})


@method("adherence.set_cliffhanger", SetCliffhangerInput)
def adherence_set_cliffhanger(ctx: SidecarContext, params: SetCliffhangerInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            row = record_cliffhanger(
                connection,
                params.text,
                session_id=params.session_id,
                desk_id=params.desk_id,
                goal_id=params.goal_id,
            )
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"cliffhanger": row})


@method("adherence.ambient_thread", AmbientThreadInput)
def adherence_ambient_thread(ctx: SidecarContext, params: AmbientThreadInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    today = _today_iso(params.today)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        thread = build_ambient_thread(connection, today, rotation_index=params.rotation_index)
    return versioned(thread)


@method("adherence.wrap_up_summary", WrapUpSummaryInput)
def adherence_wrap_up_summary(ctx: SidecarContext, params: WrapUpSummaryInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    today = _today_iso(params.today)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        summary = build_wrap_up_summary(connection, today, session_id=params.session_id)
    return versioned(summary)


@method("practice.defer_not_now", DeferNotNowInput)
def practice_defer_not_now(ctx: SidecarContext, params: DeferNotNowInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            deferral = defer_item(
                connection,
                params.practice_item_id,
                session_id=params.session_id,
                triage_resolution=params.triage_resolution,
            )
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    if params.session_id:
        # The plan's open block lets go of the question it served, as its skip does, or Continue serves it again at
        # once ("Not right now" is the practice screen's one way past a question). From mvp-0.78 serving also
        # withholds the item for its backoff (serving_exclusions).
        from learnloop_sidecar.handlers.daily_plan import skip_deferred_in_plan

        skip_deferred_in_plan(ctx, params.session_id, params.practice_item_id)
    return versioned(deferral)


@method("practice.record_reaction", RecordReactionInput)
def practice_record_reaction(ctx: SidecarContext, params: RecordReactionInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        with repository.connection() as connection:
            recorded = record_attempt_reaction(connection, params.attempt_id, params.reaction)
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(recorded)


@method("practice.motivation_anchor", MotivationAnchorInput)
def practice_motivation_anchor(ctx: SidecarContext, params: MotivationAnchorInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        anchor = get_motivation_anchor(
            connection,
            params.practice_item_id,
            attempt_id=params.attempt_id,
            vault=vault,
            is_user_authored=params.is_user_authored,
            is_goal_linked=params.is_goal_linked,
        )
    return versioned({"anchor": anchor, "visible": anchor is not None})


@method("figure.overlay_learner_step", OverlayLearnerStepInput)
def figure_overlay_learner_step(ctx: SidecarContext, params: OverlayLearnerStepInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    spec_source: Any = params.figure_spec
    if spec_source is None and params.figure_id:
        with closing(connect(repository.sqlite_path, read_only=True)) as connection:
            row = connection.execute(
                "SELECT spec_json FROM reader_figures WHERE id = ?",
                (params.figure_id,),
            ).fetchone()
            if row is None:
                raise SidecarError("figure_not_found", f"No stored figure {params.figure_id!r}.")
            spec_source = row[0]
    if spec_source is None:
        raise SidecarError("validation_error", "Provide either figure_spec or figure_id.")

    expression_or_params: Any
    if params.expression and params.params:
        expression_or_params = {"expression": params.expression, "params": params.params}
    elif params.expression:
        expression_or_params = params.expression
    elif params.params:
        expression_or_params = params.params
    else:
        raise SidecarError("validation_error", "Provide either expression or params to plot.")

    try:
        overlay = build_learner_step_overlay(
            expression_or_params,
            spec_source,
            label=params.label,
            panel_index=params.panel_index,
        )
    except OverlayStepError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(overlay)


__all__ = [
    "ADHERENCE_PHONE_RPCS",
    "ADHERENCE_RPCS",
    "AmbientThreadInput",
    "DeferNotNowInput",
    "LaunchSurfaceInput",
    "MotivationAnchorInput",
    "OverlayLearnerStepInput",
    "RecordReactionInput",
    "SetCliffhangerInput",
    "SetPauseDayInput",
    "WrapUpSummaryInput",
]
