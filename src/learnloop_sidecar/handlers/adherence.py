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
from learnloop.algorithm_versions import not_right_now_on
from learnloop.daily_plan.adherence.deferrals import (
    NOT_DEFERRABLE,
    active_deferred_item_ids,
    checks_outlasted,
    defer_item,
    deferral_refusal,
    next_backoff_until,
)
from learnloop.daily_plan.adherence.ignition import build_launch_surface
from learnloop.daily_plan.adherence.pause_days import compute_humane_streak, set_pause_day
from learnloop.daily_plan.adherence.waiting_room import waiting_room_entries
from learnloop.daily_plan.adherence.wrap_up import build_wrap_up_summary
from learnloop.clock import SystemClock, utc_now_iso
from learnloop.companion.hunch import get_motivation_anchor
from learnloop.db.connection import connect
from learnloop.diagnosis.remediation import withdraw_cold_measurement
from learnloop.figures.overlay_step import OverlayStepError, build_learner_step_overlay
from learnloop.attempts.reactions import record_attempt_reaction
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers.daily_plan import skip_deferred_in_plan, todays_planned_items
from learnloop_sidecar.handlers.sessions import clear_checkpoint, require_owned_session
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
    # The draft's retry key on the practice screen: the session's checkpoint is settled only while it still holds
    # this item's draft under this key (a newer item's draft is never cleared).
    submission_id: str | None = Field(default=None, max_length=200)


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
        deferred = active_deferred_item_ids(connection)
    # The phone's waiting room: today's planned micro-drills, named without their stems (opened through the plan).
    titles = {lo_id: lo.title for lo_id, lo in vault.learning_objects.items()}
    payload["waiting_room"] = waiting_room_entries(todays_planned_items(ctx), vault.practice_items, titles, deferred)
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
    vault, repository = ctx.require_vault()
    today = _today_iso(params.today)
    from learnloop_sidecar.handlers.knowledge_map_v3 import certified_since

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        summary = build_wrap_up_summary(connection, today, session_id=params.session_id,
                                        certified_since=certified_since(vault, repository))
    return versioned(summary)


def deferral_view(vault: Any, repository: Any, practice_item_id: str) -> dict[str, Any]:
    """What "Not right now" does for this item now, for the practice screen to offer it by: ``offered`` (the server's
    own refusal predicate), ``lets_go`` (the deferral passes the question: the plan skips it and serving holds it,
    from the tag; below it the screen keeps Skip beside it), ``ends_check_by`` (the earliest window of an open check
    the deferral would end, so the control says so before it is pressed)."""

    from learnloop.followup_serve.identity import is_generated_probe

    item = vault.practice_items.get(practice_item_id)
    lets_go = not_right_now_on(vault.config)
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        refusal = None if item is None else deferral_refusal(
            connection, item, generated_probe=is_generated_probe(repository, practice_item_id))
        ended = checks_outlasted(connection, practice_item_id, backoff_until=next_backoff_until(
            connection, practice_item_id), now_iso=utc_now_iso()) if lets_go and refusal is None else []
    return {"offered": item is not None and refusal is None, "refusal": refusal, "lets_go": lets_go,
            "ends_check_by": ended[0]["expires_at"] if ended else None}


def _settle_deferred_checkpoint(repository: Any, session_id: str, practice_item_id: str,
                                submission_id: str | None) -> bool:
    # The put-off question's draft goes with it: left in the checkpoint, a restart restores the question straight into
    # Practice. Only this item's draft under this retry key: a newer item's draft saved meanwhile stays.
    checkpoint = repository.fetch_session_checkpoint(session_id)
    if checkpoint is None or checkpoint.get("current_practice_item_id") != practice_item_id:
        return False
    focus = checkpoint.get("focus_block_state")
    practice = focus.get("practice") if isinstance(focus, dict) else None
    saved = (practice.get("submissionId") or practice.get("submission_id")) if isinstance(practice, dict) else None
    if submission_id is not None and saved is not None and saved != submission_id:
        return False
    return clear_checkpoint(repository, session_id)


@method("practice.defer_not_now", DeferNotNowInput)
def practice_defer_not_now(ctx: SidecarContext, params: DeferNotNowInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    item_id = params.practice_item_id
    view = deferral_view(vault, repository, item_id)
    if view["refusal"] is not None:
        raise SidecarError("not_deferrable", NOT_DEFERRABLE[view["refusal"]], details={"reason": view["refusal"]})
    plan_env = None
    if view["lets_go"] and params.session_id:
        from learnloop_sidecar.handlers.daily_plan import plan_env_for_write

        plan_env = plan_env_for_write(ctx, params.session_id)
    ended: list[dict[str, Any]] = []
    try:
        # One transaction: the deferral, the checks it ends, the plan's skip and the draft's checkpoint commit
        # together or not at all, under the session owner checked inside it.
        with repository.atomic():
            if params.session_id:
                require_owned_session(ctx, repository, params.session_id)
            with repository.connection() as connection:
                deferral = defer_item(connection, item_id, session_id=params.session_id,
                                      triage_resolution=params.triage_resolution)
                outlasted = (checks_outlasted(connection, item_id, backoff_until=deferral["backoff_until"],
                                              now_iso=deferral["created_at"]) if view["lets_go"] else [])
            for task in outlasted:
                if withdraw_cold_measurement(vault, repository, task["id"], reason="learner_deferred_past_window",
                                             stage="deferral", declined_by_learner=True) is not None:
                    ended.append({"kind": task["kind"], "due_by": task["expires_at"]})
            deferral["plan_skipped"] = (skip_deferred_in_plan(plan_env, item_id) if plan_env is not None else False)
            deferral["draft_cleared"] = (
                _settle_deferred_checkpoint(repository, params.session_id, item_id, params.submission_id)
                if params.session_id else False)
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    deferral["lets_go"] = view["lets_go"]
    deferral["ended_checks"] = ended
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
