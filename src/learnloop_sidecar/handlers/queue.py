from __future__ import annotations

from dataclasses import replace

import logging
from collections.abc import Callable, Mapping
from contextlib import nullcontext
from datetime import UTC, datetime

import json
from typing import Any

from learnloop.clock import SystemClock, utc_now_iso
from learnloop.substrate.instrument_serving import (
    UNSERVABLE_ERROR_CODE,
    unservable_refusal,
)
from learnloop.content.proposals.proposals import queue_accepted_diagnostic_followups
from learnloop.daily_plan.engine import plan_active
from learnloop.daily_plan import measurement as objectives
from learnloop.intent.checks import settle_answered_checks
from learnloop.projects.capture import auto_sweep
from learnloop.scheduling.reentry_summary import reentry_session_cap
from learnloop.algorithm_versions import probe_router_fixes_on
from learnloop.router.decisions import (
    OfferHeadMismatch,
    build_today_offer_decision,
    logging_enabled,
    record_decision,
)
from learnloop.scheduling.scheduler import (
    SELECTION_POLICY,
    OfferTrace,
    ScheduledItem,
    SchedulerSession,
    serve_due_queue,
    deferred_cold_followups,
    explain_practice_item,
)
from learnloop_sidecar.context import SidecarContext
from learnloop.content.pipeline.job_types import applying_job_types
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers.goals import _nearest_active_goal
from learnloop_sidecar.handlers.reader_followups import prepare_followups
from learnloop_sidecar.handlers.serializers import (
    _due_status,
    latest_scheduler_explanation_dto,
    practice_item_detail,
    scheduled_item_dtos,
    scheduler_explanation_dto,
)
from learnloop_sidecar.handlers.teach_back import (
    TEACH_BACK_PRACTICE_MODE,
    filter_unready_teach_back_items,
    teach_back_offerable,
)
from learnloop_sidecar.logging import log_event
from learnloop_sidecar.registry import method
from learnloop_sidecar.request_origin import offer_surface, phone_probes_on
from learnloop_sidecar.serving import (
    device_filter,
    device_policy,
    refuse_device_ineligible_item,
    refuse_generated_probe_door,
    refuse_held_out_item,
    refuse_unservable_item,
)


class QueueInput(ParamsModel):
    session_id: str | None = None
    available_minutes: int | None = None
    energy: str | None = None
    limit: int | None = None


class PracticeItemInput(ParamsModel):
    practice_item_id: str


#: Job types whose completion must invalidate the sidecar's in-memory vault: the
#: rows of ``pipeline.job_types`` that apply vault content. Derived, not restated:
#: a job that applies items but is missing here leaves them where the Today queue
#: cannot see them, because ``get_today_queue`` reads the cached snapshot.
_QUEUE_RELOAD_JOB_TYPES = frozenset(applying_job_types())
#: How many recent batches each poll looks through for a job to reload after.
_RELOAD_BATCH_WINDOW = 8


class QueueRevisionInput(ParamsModel):
    # Mobile PR-7, ruling R2: the desktop reads the token on every screen and reloads
    # only where Today's poll ran. While it holds, a completed job stays owed for the
    # first read without this, which reloads and answers ``reloaded``.
    hold_reload: bool = False


@method("get_queue_revision", QueueRevisionInput)
def get_queue_revision(ctx: SidecarContext, params: QueueRevisionInput) -> dict[str, Any]:
    """Cheap durable high-water mark for asynchronous Today invalidation."""

    # A promotion job can write vault YAML between UI ticks. Reload exactly
    # once when its durable job completes so the subsequent Today refetch sees
    # the new item, rather than the pre-authoring in-memory vault snapshot.
    completed = (
        []
        if params.hold_reload
        else ctx.ingest_jobs.completed_jobs_awaiting_reload(_QUEUE_RELOAD_JOB_TYPES, limit=_RELOAD_BATCH_WINDOW)
    )
    if completed:
        ctx.reload(maintenance=False)
        for job_id in completed:
            ctx.ingest_jobs.mark_reloaded(job_id)
    _vault, repository = ctx.require_vault()
    # ``reloaded`` (mobile PR-7): this read moved the vault, so what the client
    # has is stale even though the revision did not change. Absent otherwise.
    return versioned({**repository.queue_revision(), **({"reloaded": True} if completed else {})})


def prepare_queue_build(ctx: SidecarContext, vault: Any, repository: Any, session_id: str | None) -> None:
    """What every Today queue build does first (``get_today_queue`` and the plan)."""

    # Project understanding M1 (spec §3.2): the plan-build capture sweep. Git
    # only, throttled, never raises, and a no-op when no repo is enrolled.
    auto_sweep(
        vault.root,
        vault.config,
        trigger="plan_build",
        min_interval_minutes=vault.config.project.plan_sweep_min_interval_minutes,
        busy_timeout_ms=250,
    )
    # One connection for the whole backfill: it makes two small repository
    # calls per proposal batch, and opening a connection per call dominated
    # the Today refresh.
    with repository.pinned():
        queue_accepted_diagnostic_followups(repository)
    # Daily-loop DL2: a "Check once" an attempt answered is satisfied (the
    # commitment's own disposition; serving already reads it so). A no-op
    # without commitments.
    settle_answered_checks(vault, repository)
    # Data capture A2: a measurement's due, offered, answered and unavailable states; it never
    # blocks the queue.
    try:
        objectives.settle(vault, repository)
    except Exception:  # noqa: BLE001 - a record of states never fails the queue
        logging.getLogger(__name__).warning("data capture: measurement states were not settled", exc_info=True)
    # Reader RW6b: re-value the pending cold follow-ups before the day's plan
    # (no model call) and plan any ended reader session in the background.
    prepare_followups(ctx, vault, repository)
    _wait_for_session_diagnoses(ctx, vault, repository, session_id)


@method("get_today_queue", QueueInput)
def get_today_queue(ctx: SidecarContext, params: QueueInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    prepare_queue_build(ctx, vault, repository, params.session_id)
    # Owner decision P6: after a break the session is the welcome-back panel's
    # "N refreshers" -- the scheduler's top N picks, never more (a smaller
    # requested limit still wins). The panel reads the cap back from this reply.
    # Daily-loop DL1 (daily_plan_v1): while the finite plan serves, re-entry is
    # the plan's own small automatic session (§7), so this full list -- one key
    # away from the plan -- is never capped (L3: picks from it are honoured).
    reentry_cap = (
        None
        if plan_active(vault)
        else reentry_session_cap(vault, repository, _nearest_active_goal(vault))
    )
    limit = params.limit
    if reentry_cap is not None:
        limit = reentry_cap if limit is None else min(limit, reentry_cap)
    trace = offer_trace_for(vault, params.session_id)
    held_for_device = device_filter(ctx.request_origin, vault, repository, params.session_id)
    queue = serve_due_queue(
        vault,
        repository,
        session=SchedulerSession(
            session_id=params.session_id,
            available_minutes=params.available_minutes,
            energy=params.energy,
        ),
        limit=limit,
        offer_trace=trace,
        device_filter=held_for_device,
    )
    queue = _with_followup_head(ctx, vault, repository, queue)
    queue, dtos = publish_offer(
        ctx, vault, repository, queue, trace=trace, surface=offer_surface(ctx.request_origin)
    )
    slate = repository.latest_scheduler_slate_by_session(params.session_id) if params.session_id else None
    log_event(
        "scheduler_slate",
        session_id=params.session_id,
        scheduler_slate_id=slate["id"] if slate is not None else None,
        candidate_count=slate["candidate_count"] if slate is not None else len(queue),
        returned_count=slate["returned_count"] if slate is not None else len(queue),
        chosen_policy=slate["selection_policy"] if slate is not None else "selection_reward_v1",
        candidates=[
            {
                "practice_item_id": item.practice_item_id,
                "learning_object_id": item.learning_object_id,
                "priority": item.priority,
                "selection_reward": item.components.get("selection_reward"),
                "predicted_correctness": item.components.get("predicted_correctness"),
                "expected_information_gain": item.components.get("probe_eig"),
            }
            for item in queue
        ],
    )
    # Cold checks the scheduler is withholding because their answer was shown
    # since they were scheduled. They are NOT queue items — they were removed
    # before ranking — so they ride alongside the sections rather than in them,
    # and the surface reports them as waiting rather than offering them.
    deferrals = [
        {
            **row,
            "learning_object_title": (
                learning_object.title
                if (
                    learning_object := vault.learning_objects.get(
                        str(row.get("learning_object_id") or "")
                    )
                )
                is not None
                else row.get("learning_object_id")
            ),
        }
        for row in deferred_cold_followups(vault, repository, session_id=params.session_id)
    ]
    return versioned(
        {
            "generated_at": utc_now_iso(),
            "session_id": params.session_id,
            "sections": _sections(dtos),
            "total_items": len(dtos),
            "deferred_cold_checks": deferrals,
            "reentry_refresher_cap": reentry_cap,
            # Mobile PR-6 (§6.4, D6): "N items waiting for the desktop". Absent
            # for the desktop, whose reply stays byte-identical (G9).
            **(
                {}
                if ctx.request_origin is None
                else {"device_deferred_count": (len(held_for_device.deferred) if held_for_device else 0)
                      + _desktop_followups(ctx, vault, repository)}
            ),
        }
    )


def _with_followup_head(ctx: SidecarContext, vault: Any, repository: Any, queue: list[ScheduledItem]) -> list[ScheduledItem]:
    """FG1 §5.1: with no plan, a ready generated probe goes to the head of the queue, and the
    offer that lists it is the logged decision. On the desktop, and from mobile v2 V3 (D3, with
    ``phone_probes``) on the phone too, each listing only a question it can open: none already
    served on the other device, and on the phone none it can't show."""

    from learnloop.daily_plan.engine import plan_active
    from learnloop.followup_serve.gates import PHONE_SURFACE, SERVING_SURFACE, generate_and_serve_on

    phone = ctx.request_origin is not None
    if (phone and not phone_probes_on(ctx.request_origin)) or not generate_and_serve_on(vault.config) \
            or plan_active(vault):
        return queue
    from learnloop.followup_serve import identity
    from learnloop.followup_serve import workflow as followup_workflow
    from learnloop.scheduling.scheduler import followup_head_item
    from learnloop_sidecar.serving import origin_ineligibility

    surface = PHONE_SURFACE if phone else SERVING_SURFACE
    heads = []
    for row in followup_workflow.session_rows(repository, ""):
        item = vault.practice_items.get(str(row.get("practice_item_id") or ""))
        if (row["state"] == followup_workflow.READY and item is not None
                and not identity.served_elsewhere(repository, item.id, surface)
                and origin_ineligibility(ctx.request_origin, vault, item) is None):
            head = followup_head_item(vault, item, priority=max((entry.priority for entry in queue), default=0.0) + 1.0)
            if head is not None:
                # In the offer's slate, with no candidate of its own: its pin is its measurement.
                heads.append(replace(head, scheduler_slate_id=queue[0].scheduler_slate_id if queue else None))
    return [*heads, *queue] if heads else queue


def _desktop_followups(ctx: SidecarContext, vault: Any, repository: Any) -> int:
    """FG1 §10: a pending generated probe is the desktop's; it joins the phone's "waiting" line. From mobile v2 V3
    (D3, with ``phone_probes``) only one the phone can't open waits there: served on the desktop, or one it can't
    show."""

    from learnloop.followup_serve.workflow import desktop_waiting_count, session_rows

    if not phone_probes_on(ctx.request_origin):
        return desktop_waiting_count(repository)
    from learnloop.followup_serve import identity
    from learnloop.followup_serve.gates import PHONE_SURFACE
    from learnloop_sidecar.serving import origin_ineligibility

    waiting = 0
    for row in session_rows(repository, ""):
        item = vault.practice_items.get(str(row.get("practice_item_id") or ""))
        if item is not None and (identity.served_elsewhere(repository, item.id, PHONE_SURFACE)
                                 or origin_ineligibility(ctx.request_origin, vault, item) is not None):
            waiting += 1
    return waiting


def _wait_for_session_diagnoses(ctx: SidecarContext, vault: Any, repository: Any, session_id: str | None) -> None:
    """Slice 1 §11: a bounded wait so a fast click still gets the diagnosis.

    When this session has a live diagnosis queued or running, the next-item
    queue build waits up to ``diagnosis.next_item_wait_seconds`` for the
    worker to settle it, then proceeds regardless. The wait is remembered
    for the session; whether the diagnosis was there is recorded when an
    item is actually SERVED (:func:`record_diagnosis_serve`), because a queue
    refresh serves nothing (review F10).
    """

    if not session_id:
        return
    pending = repository.pending_live_diagnoses_for_session(session_id)
    if not pending:
        return
    timeout = float(getattr(getattr(vault.config, "diagnosis", None), "next_item_wait_seconds", 10.0))
    ctx.resume_post_attempt_jobs()
    _remaining, waited = ctx.post_attempt_worker.wait_for(
        lambda: repository.pending_live_diagnoses_for_session(session_id), timeout
    )
    ctx.post_attempt_worker.note_wait(session_id, waited)


def record_diagnosis_serve(ctx: SidecarContext, repository: Any, session_id: str) -> None:
    """E7: one receipt per serve that follows a diagnosis-bearing answer.

    The population is every item served in a session after an attempt whose
    live diagnosis is required, so a serve whose diagnosis already landed (no
    wait at all) counts as served WITH it. ``served_without_diagnosis`` is
    set, and those attempts named, when any required diagnosis is not in
    force at the serve: still queued or running, failed, or skipped for
    budget (review F13). An attempt a regrade left with nothing to explain
    (``not_needed``) is outside the population. Telemetry: a failure here
    never fails the serve.
    """

    try:
        from learnloop.diagnosis.split.jobs import session_diagnosis_availability

        required, unavailable = session_diagnosis_availability(repository, session_id)
        if not required:
            return
        repository.insert_diagnosis_wait_receipt(
            session_id=session_id,
            pending_attempt_ids=unavailable,
            waited_seconds=ctx.post_attempt_worker.take_wait(session_id),
            served_without_diagnosis=bool(unavailable),
        )
    except Exception:  # pragma: no cover - telemetry boundary
        logging.getLogger(__name__).warning("failed to record the E7 serve receipt", exc_info=True)


@method("explain_practice_item", PracticeItemInput)
def explain_practice_item_handler(ctx: SidecarContext, params: PracticeItemInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    scheduled = explain_practice_item(vault, repository, params.practice_item_id)
    if scheduled is not None:
        return scheduler_explanation_dto(scheduled)
    latest = repository.latest_scheduler_explanation(params.practice_item_id)
    if latest is None:
        raise SidecarError("not_found", f"No scheduler explanation for {params.practice_item_id}.")
    return latest_scheduler_explanation_dto(latest)


@method("open_queue_item", PracticeItemInput)
def open_queue_item(ctx: SidecarContext, params: PracticeItemInput) -> dict[str, Any]:
    """Open one item by id, or refuse with the reason it cannot be rendered.

    Meas §3.A2/§3.A3. ``serve_due_queue`` keeps unrenderable instruments out of
    the queue, but this method takes an id, not a queue position: a deep link, a
    restored session, an inspector jump or a stale client all reach an item the
    queue would never have offered. Without the guard the learner gets the
    error-hunt prompt ("correct the worked solution below") with no solution
    under it, answers blind, and the grader — which DOES receive the solution —
    marks every plant missed.

    Refusing with ``not_found`` would be a lie the learner cannot act on: the
    item exists, passed every authoring gate, and is in their vault. So this is a
    distinct typed code carrying the arm and its remedy, and the item id, so the
    surface can say what is missing and the learner can stop looking for a
    mistake they did not make.
    """

    vault, repository = ctx.require_vault()
    item = vault.practice_items.get(params.practice_item_id)
    if item is not None and item.status != "active":
        raise SidecarError(
            "item_retired",
            f"{params.practice_item_id} has been retired and cannot be opened for practice.",
            details={"practice_item_id": params.practice_item_id},
        )
    if item is not None:
        refuse_device_ineligible_item(ctx.request_origin, vault, item)
        refuse_unservable_item(vault, item)
        refuse_held_out_item(vault, repository, item)
        from learnloop_sidecar.handlers.sessions import phone_claim_owner

        phone_probes = phone_probes_on(ctx.request_origin)
        # Sessionless: the phone's burn pins the open session. A lesson's delayed check burns on a phone whatever
        # ``phone_probes`` says, so the pin is taken for every phone (it runs only inside a claim).
        refuse_generated_probe_door(ctx.request_origin, repository, item, serve=True, phone_probes=phone_probes,
                                    owned=phone_claim_owner(ctx, repository, None, phone_probes=True))
        eligibility = revalidate_cold_check(vault, repository, item.id)
    else:
        eligibility = None
    refusal = unservable_refusal(item) if item is not None else None
    if refusal is not None:
        raise SidecarError(
            UNSERVABLE_ERROR_CODE,
            f"{params.practice_item_id} cannot be opened yet: {refusal['remedy']}.",
            details=refusal,
        )
    # An unknown id still belongs to `practice_item_detail`'s typed not_found;
    # only a KNOWN-but-unrenderable item takes the branch above.
    # A serve: the cold administration opens here, behind the guard (round 6).
    detail = practice_item_detail(vault, repository, params.practice_item_id, administer=True)
    if eligibility is not None:
        detail["eligibility"] = eligibility_dto(eligibility)
    return detail


def revalidate_cold_check(vault, repository, practice_item_id: str, *, draft=None):
    """A serve revalidates a cold check (UX Phase 4 rounds 5 and 6; the one
    eligibility decision, ``scheduler.cold_check_serve_decision``). A due cold
    task whose hold time clears (a routine display, a reveal since it was
    scheduled) is deferred until it lifts; one the item can no longer take
    cold (submit primes it with no lapse, or it was practised since the check
    was set) is withdrawn with its typed disposition. Both persisted, so the
    serve opens no cold administration and the answer is an ordinary one,
    accepted. Nothing is refused. Returns the decision when it is not a plain
    serve, else None. ``draft``: the serving session's (``reveal_ledger.serving_draft``); a sessionless open
    (``open_queue_item``) starts a fresh draft, which submit would judge by every display, so it names none."""

    from learnloop import serve_eligibility
    from learnloop.scheduling.scheduler import cold_check_serve_decision

    decision = cold_check_serve_decision(vault, repository, practice_item_id, draft=draft)
    return None if decision.verdict == serve_eligibility.SERVE else decision


def eligibility_dto(decision) -> dict[str, Any] | None:
    """The served item's honest label, when its cold check could not be taken."""

    if decision is None:
        return None
    return {
        "verdict": decision.verdict,
        "reason": decision.reason,
        "message": decision.message,
        "checkDueAt": decision.until,
    }


#: Today's sections in display order. Today focuses (and "Next" opens) the
#: first item of the first non-empty one, which is the offer's served head.
_SECTION_SPECS: tuple[tuple[str, frozenset[str]], ...] = (
    ("Due now", frozenset({"due", "followup"})),
    ("Probe queue", frozenset({"probe"})),
    ("Later today", frozenset({"later"})),
)


def _sections(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sections = []
    for title, statuses in _SECTION_SPECS:
        grouped = [item for item in items if item["dueStatus"] in statuses]
        if grouped:
            sections.append({"title": title, "items": grouped})
    return sections


def _served_head(dtos: list[dict[str, Any]]) -> str | None:
    for section in _sections(dtos):
        if section["items"]:
            return section["items"][0]["practiceItemId"]
    return None


# -- Router R1: every published Today offer is a logged decision ---------------


def offer_trace_for(vault: Any, session_id: str | None) -> OfferTrace | None:
    """A trace to fill when this build's offer will be logged, else None.

    An offer without a session records no slate (nothing can be served from it
    under an offer id), so it is not a logged decision.
    """

    if session_id is None or not logging_enabled(vault.config):
        return None
    return OfferTrace()


def today_head_served(vault: Any) -> bool:
    """Whether Today serves the queue's head (router R1's chosen candidate).

    While the legacy queue is Today (below mvp-0.14, or ``plan.enabled =
    false``), Today focuses (and "Next" opens) the first item of its first
    non-empty section: that head is served. While daily-loop DL1's finite plan
    serves Today, this list is the full list one key away from the plan (picks
    from it go through ``plan_learner_pick``), so its builds are logged with no
    chosen candidate (``not_served``) and every bind from it is a learner pick
    (R1 review F3, wired when R1 merged after DL1).
    """

    return not plan_active(vault)


class _TeachBackReadiness:
    """One teach-back readiness probe per published offer, run only if needed.

    The served list's filter and the head rule's counterfactual offers share
    it, so they never disagree and the AI clients are resolved once.
    """

    def __init__(self, ctx: SidecarContext, vault: Any) -> None:
        self._ctx = ctx
        self._vault = vault
        self.value: bool | None = None

    def __call__(self) -> bool:
        if self.value is None:
            self.value = teach_back_offerable(
                self._vault, grading_provider_override=self._ctx.grading_provider_override
            )
        return self.value


class _OfferHeadRule:
    """Which item an offer shows first, for any composed order of the build.

    The same steps that turn a build into the published list: ``limit`` (inside
    the build's composed order), the teach-back readiness filter, the caller's
    removals (a skipped item), then the sections. One ``now``, one read of the
    item states and one readiness probe, shared with the published list.
    """

    def __init__(
        self,
        vault: Any,
        *,
        limit: int | None,
        removed_ids: frozenset[str],
        now: datetime,
        states: Mapping[str, Any],
        teach_back_ready: Callable[[], bool],
    ) -> None:
        self._vault = vault
        self._limit = limit
        self._removed = removed_ids
        self._now = now
        self._states = states
        self._teach_back_ready = teach_back_ready

    def _is_teach_back(self, scheduled: ScheduledItem) -> bool:
        item = self._vault.practice_items.get(scheduled.practice_item_id)
        return item is not None and item.practice_mode == TEACH_BACK_PRACTICE_MODE

    def probe_readiness(self, orders: Any) -> None:
        """Probe readiness once if any of ``orders`` would show a teach-back."""

        for composed in orders:
            items = list(composed)[: self._limit] if self._limit is not None else list(composed)
            if any(self._is_teach_back(item) for item in items):
                self._teach_back_ready()
                return

    def offered(self, composed: Any) -> list[ScheduledItem]:
        items = list(composed)
        if self._limit is not None:
            items = items[: self._limit]
        if any(self._is_teach_back(item) for item in items) and not self._teach_back_ready():
            items = [item for item in items if not self._is_teach_back(item)]
        return [item for item in items if item.practice_item_id not in self._removed]

    def section(self, scheduled: ScheduledItem) -> str:
        state = self._states.get(scheduled.practice_item_id)
        return _due_status(scheduled, state.due_at if state is not None else None, now=self._now)

    def head(self, composed: Any) -> str | None:
        items = self.offered(composed)
        for _title, statuses in _SECTION_SPECS:
            for item in items:
                if self.section(item) in statuses:
                    return item.practice_item_id
        return None


def _in_progress_draft(repository: Any, session_id: str | None) -> dict[str, Any] | None:
    """The session's saved, unsubmitted draft, if any (router R1's "continue")."""

    if session_id is None:
        return None
    checkpoint = repository.fetch_session_checkpoint(session_id)
    if not checkpoint:
        return None
    item_id = checkpoint.get("current_practice_item_id")
    if not item_id or not str(checkpoint.get("current_answer") or "").strip():
        return None
    practice = (checkpoint.get("focus_block_state") or {}).get("practice") or {}
    submission_id = practice.get("submissionId") if isinstance(practice, dict) else None
    if submission_id and repository.practice_attempt_by_submission_id(str(submission_id)) is not None:
        return None
    return {"source": "draft", "practice_item_id": str(item_id), "submission_id": submission_id}


def publish_offer(
    ctx: SidecarContext,
    vault: Any,
    repository: Any,
    queue: list[ScheduledItem],
    *,
    trace: OfferTrace | None,
    surface: str,
    removed_ids: frozenset[str] = frozenset(),
    alongside: Callable[[], None] | None = None,
) -> tuple[list[ScheduledItem], list[dict[str, Any]]]:
    """Filter, serialize and publish one Today offer; returns (items, dtos).

    ``alongside`` (mobile PR-4, Codex review F1): session writes that commit
    in one transaction with the offer. It runs first in that transaction, so
    raising refuses the offer too (a skip re-checks the session's owner there
    and clears its checkpoint). Everything slow (the build, the readiness
    probe, the decision) runs before the transaction opens.

    Teach-back items dead-end without their AI provider, so they are dropped
    from the offered queue while it is down; ``removed_ids`` are dropped too (a
    skipped item). The resulting list is what ``finalize_scheduler_offer``
    records as offered, and router R1's decision row commits with that receipt.
    An item a phone cannot answer never gets here: its build held it back
    (mobile PR-6, ``serving.device_filter``).
    The list, its DTOs and the decision's head rule read the item states once
    and probe teach-back readiness at most once, so the logged decision
    describes exactly the list that was published.
    """

    slate_id = queue[0].scheduler_slate_id if queue else None
    built = list(queue)
    teach_back_ready = _TeachBackReadiness(ctx, vault)
    queue = filter_unready_teach_back_items(vault, queue, offerable=teach_back_ready)
    kept = {item.practice_item_id for item in queue}
    unready = [item.practice_item_id for item in built if item.practice_item_id not in kept]
    if removed_ids:
        queue = [item for item in queue if item.practice_item_id not in removed_ids]
    now = SystemClock().now().astimezone(UTC)
    states = repository.practice_item_states()
    dtos = scheduled_item_dtos(vault, repository, queue, now=now, item_states=states)
    decision = None
    unlogged: BaseException | None = None
    if trace is not None and trace.slate_id is not None:
        try:
            # M2a (open item 3): a phone has no plan. It shows this list and "Next" opens its
            # head, so its head is served under any plan, and a bind to another row is a pick.
            head_served = ctx.request_origin is not None or today_head_served(vault)
            head_rule = _OfferHeadRule(
                vault, limit=trace.limit, removed_ids=removed_ids, now=now, states=states,
                teach_back_ready=teach_back_ready,
            )
            # Readiness is a decision input: probe it now if any order the
            # exploration could compose would show a teach-back.
            head_rule.probe_readiness([outcome.composed for outcome in trace.outcomes])
            decision = build_today_offer_decision(
                trace,
                offered=queue,
                head_of=head_rule.head,
                section_of=head_rule.section,
                served_head=_served_head(dtos),
                surface=surface if head_served else "full_list",
                policy=SELECTION_POLICY,
                in_progress=_in_progress_draft(repository, trace.session_id),
                removed={
                    "teach_back_provider_unready": unready,
                    "skipped_by_learner": sorted(removed_ids),
                },
                inputs={
                    "teach_back_ready": teach_back_ready.value,
                    **({} if ctx.request_origin is None else {"device_policy": device_policy(vault, ctx.request_origin)}),
                },
                head_served=head_served,
            )
        except Exception as exc:  # logging never fails the offer
            logging.getLogger(__name__).warning(
                "router R1: offer decision for slate %s not logged", trace.slate_id, exc_info=True
            )
            decision = None
            unlogged = exc
    if isinstance(unlogged, OfferHeadMismatch) and probe_router_fixes_on(vault.config.algorithms.algorithm_version):
        # mvp-0.77: a logged propensity is exactly the served distribution, so an offer whose recomposition
        # does not reproduce the head it would show is refused, never published without its decision; the record
        # names both heads. Below the tag it was published unlogged (mvp-0.76's).
        _record_unlogged_offer(repository, unlogged, slate_id=trace.slate_id if trace else None,
                               surface=offer_surface(ctx.request_origin))
        raise SidecarError("offer_not_decided", "Today's list could not be put together. Please try again.",
                           retryable=True)
    receipt = _offer_prefilter(vault, repository, decision, trace, queue) if decision is not None else None
    with repository.atomic() if alongside is not None else nullcontext():
        if alongside is not None:
            alongside()
        if unlogged is not None:
            _record_unlogged_offer(repository, unlogged, slate_id=trace.slate_id if trace else None,
                                   surface=offer_surface(ctx.request_origin))
        if slate_id is not None:
            repository.finalize_scheduler_offer(
                slate_id,
                [item.scheduler_candidate_id for item in queue if item.scheduler_candidate_id],
                entry_surface=offer_surface(ctx.request_origin),
                router_decision=decision,
                decision_receipt=receipt,
            )
        elif decision is not None:
            # Nothing was published (an empty offer): the stop is still a decision.
            try:
                record_decision(repository, decision, alongside=receipt)
            except Exception:  # pragma: no cover - logging never fails the offer
                logging.getLogger(__name__).warning(
                    "router R1: empty-offer decision for slate %s not logged", trace.slate_id if trace else None,
                    exc_info=True,
                )
    return queue, dtos


def _record_unlogged_offer(repository: Any, exc: BaseException, *, slate_id: str | None, surface: Any) -> None:
    """Refactor B3 (the map's S12): a Today offer published without its router decision leaves a ``today_offer``
    record, ``failed``: a head mismatch names both heads, any other failure its type and where; its parent is the
    build's ``slate`` record. In the offer's transaction when it has one; never raises."""

    from learnloop import provenance
    from learnloop.db.stores.provenance import write_decision
    from learnloop.router.decisions import offer_failure_record

    try:
        with repository.connection() as connection:
            slates = provenance.read(connection, f"slate:{slate_id}", kind="slate") if slate_id else []
        record = offer_failure_record(exc, slate_id=slate_id, surface=surface,
                                      parent_id=slates[-1].id if slates else None)
    except Exception as failure:  # noqa: BLE001 - a record never changes the offer it describes
        logging.getLogger(__name__).warning("today_offer decision record not built (trace %s): %s",
                                            provenance.current_trace(), type(failure).__name__)
        return
    write_decision(repository, record)


def _offer_prefilter(vault: Any, repository: Any, decision: Mapping[str, Any], trace: Any, queue: Any) -> Callable[[Any], Any] | None:
    """Data capture A1: the build's prefilter, ready to link in the transaction that commits the offer's
    decision (Codex review F8: apart from it, a crash between the two left the decision no receipt, and the
    build's trace is in memory only). Built before that transaction opens; never the offer's failure."""

    from learnloop.data_capture import prefilter
    from learnloop.data_capture.gates import receipts_on
    from learnloop.diagnosis.voi_stopping import FORECAST_VERSION
    from learnloop.router_objective import decision_state

    # RO0 rows 9 and 13, read here as well, before the offer's transaction opens.
    state = _offer_state(vault, repository, decision, trace)
    material = None
    if receipts_on(vault.config):
        try:
            material = prefilter.today_offer_material(
                trace, offered=[item.practice_item_id for item in queue],
                versions={"voi_forecast": FORECAST_VERSION, "selection_policy": SELECTION_POLICY},
            )
        except Exception:  # noqa: BLE001 - a receipt never fails the offer
            logging.getLogger(__name__).warning("data capture: the offer's prefilter was not built", exc_info=True)
    if material is None and state is None:
        return None

    def link(connection: Any) -> None:
        prefilter.record(connection, decision_id=str(decision["id"]), decision_kind="today_offer", material=material,
                         config=vault.config, at=str(decision["created_at"]))
        decision_state.record(connection, decision_id=str(decision["id"]), decision_kind="today_offer", material=state,
                              config=vault.config, at=str(decision["created_at"]))

    return link


def _offer_state(vault: Any, repository: Any, decision: Mapping[str, Any], trace: Any) -> Any:
    """The offer's belief, with each item's authored minutes (an offer keeps no estimator of its own, and says so)."""

    from learnloop.adaptive_difficulty.readiness import decision_state_fields
    from learnloop.data_capture.gates import objective_receipts_on
    from learnloop.router_objective import decision_state
    from learnloop.scheduling.fsrs import retrievability

    if not objective_receipts_on(vault.config):
        return None
    candidates = json.loads(decision.get("candidates_json") or "[]")
    if decision.get("propensity_kind") == "not_served":
        # The daily plan serves Today, so this list served no head and nothing was decided among its candidates: a
        # pick from it is a plan decision with its own state. The session's numbers, not the belief in the whole list:
        # that would cost Today a read of adaptive difficulty per LO and tens of kilobytes at every open (measured:
        # docs/reviews/router-ro0-logging.md).
        return decision_state.prepare(
            vault, repository, candidates=[], session_id=decision.get("session_id") or getattr(trace, "session_id", None),
            retrievability=retrievability, omitted={"candidates": len(candidates), "reason": "offer_not_served"})
    items, _los = decision_state.candidate_ids(vault, candidates)
    minutes: dict[str, dict[str, Any]] = {}
    for item_id in items:
        item = vault.practice_items.get(item_id)
        expected = getattr(item, "expected_minutes", None)
        minutes[item_id] = ({"minutes": float(expected), "minutes_source": "expected_minutes"} if expected
                            else {"minutes_source": "missing"})
    # This offer served its head, so it is a decision and keeps the belief it was made on: replay can't give that back,
    # since field's ``as_of`` keeps the latest grading epoch (Codex review F3). Only with the plan off does Today come here,
    # so the read's cost falls on that configuration (measured: docs/reviews/router-ro0-codex-review.md).
    return decision_state.prepare(
        vault, repository, candidates=candidates, session_id=decision.get("session_id") or getattr(trace, "session_id", None),
        retrievability=retrievability,
        ad_fields=lambda los: decision_state_fields(vault, repository, list(los)),
        item_minutes=minutes, voi=[dict(row) for row in getattr(trace, "voi_decisions", ()) or ()],
    )
