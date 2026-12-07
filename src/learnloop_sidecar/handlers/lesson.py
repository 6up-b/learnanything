"""Teacher TE1 RPCs: a lesson (spec_teacher_v1 §6, §17, §19).

Desktop only (pinned in tests/test_mobile_allowlist.py).

* ``lesson.turn``: every model-calling step of a lesson, ONE origin action (T1
  redesign D): ``open`` (an LO's or a Reader selection's "Teach me this"),
  ``reply``, ``answer_prediction``, ``answer_check`` (graded inline by the blind
  grader, under the same grant), ``stop`` and ``resume`` (run the teacher's turn an
  outage interrupted; an error after the lesson is saved carries its ``lesson_id``). With the ChatGPT plan down the
  error carries T1's standard offer; "Use OpenRouter instead" grants
  ``lesson.turn`` for this session and vault, so it covers the whole lesson (and
  no offer is made until ``teacher.metered_price_per_million`` is set).
* ``lesson.view``: the lesson as the screen shows it (no model call; it first runs
  what an interrupted action left of its last accepted teacher turn).
* ``lesson.step``, ``lesson.step_job``, ``lesson.step_cancel``: ``lesson.turn``'s work as a polled job keyed by
  the client's ``request_id`` (:mod:`learnloop_sidecar.polled_jobs`). The check-open, lessons-off and one-step-per-
  lesson (``lesson_busy``) refusals come back on the request; the step's model calls run on a thread the context
  owns, so the sidecar answers other requests while the teacher writes. A cancel refuses the step's next model
  request before it is sent (the lesson's own gate consults it: ``teacher.service.StepControl``); the learner's
  step was journalled before any call, so the lesson waits as an outage leaves it and ``resume`` answers it. A
  request already sent finishes, its turn is recorded and paid in the lesson's envelope, and the poll says the
  work was kept. Nothing is written for the cancel itself. ``lesson.turn`` stays for its callers.

Kill switch ``teacher.enabled`` (and the vault below the teacher's successor):
both RPCs refuse, no lesson opens, nothing is written.

Teacher TE1b (spec_teacher_v1 §15.1, §19; ``learnloop.daily_plan.lesson_suggestion``):

* ``lesson.suggestion``: Today's suggestion card (no model call). The day's
  first call draws the day's decision and writes it; later calls read it back.
  ``null`` when there is no card (none today, already answered, or switched
  off: the router, its decision log or lessons off; then nothing is written).
* ``lesson.suggestion_respond``: Start (``accepted``), an alternative
  (``chose_alternative``) or "Not now" (``declined``), appended once to
  ``router_suggestion_responses``. Start returns the lesson to open:
  ``lesson.turn`` ``open`` with ``origin = "router_suggestion"``, the decision id
  and the lesson id the response recorded.
  On a pending card (a Start whose lesson never opened) "Not now" is
  ``released``: the reservation is let go, the Start staying recorded.

Teacher TE2-log (spec_teacher_v1 §11.6): ``lesson.activity`` appends the lesson
screen's activity intervals (start and end on the client's clock, foreground with
input or not, the client's ``occurred_at`` and the sidecar's ``received_at``) to
``lesson_activity_intervals``; a resent interval writes nothing. No model call; with
``teacher.episode_log`` off it writes nothing. The view carries ``activity_log: true``
only while the switch is on, so the screen sends nothing otherwise.

Reader RW5d P4b: a teacher turn's ``visual`` is built inside ``lesson.turn`` by the
figure service (``learnloop.figures.build.build_figure``, origin ``teacher``,
the author route and live configuration the Reader's builds use), grammar and
sketch tiers only (no rich job is spawned from a lesson), so the lesson's grant
covers it and the lesson's spend envelope admits its requests.
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from learnloop.teacher import probes as PR
from learnloop.teacher.brief import PROTECTED_SELECTION
from learnloop.ids import new_ulid
from learnloop.teacher import service as S
from learnloop.teacher import worker as W
from learnloop_sidecar import polled_jobs as PJ
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers.ai_providers import (
    MANUAL_PROVIDER,
    grading_source_for_provider,
    provider_label,
    ready_grading_provider,
)
from learnloop_sidecar.registry import method
from learnloop_sidecar.workbench_protection import block_places, reading_places, refuse_protected

#: Every TE1/TE1b RPC this module registers (pinned desktop-only in tests/test_mobile_allowlist.py).
LESSON_RPCS: tuple[str, ...] = ("lesson.turn", "lesson.view", "lesson.suggestion", "lesson.suggestion_respond")
#: Teacher TE2-log's RPC (desktop only; pinned in tests/test_teacher_te2log_activity.py; the blanket denial of
#: tests/test_mobile_allowlist.py covers it).
LESSON_ACTIVITY_RPCS: tuple[str, ...] = ("lesson.activity",)
#: Teacher TE2's RPCs (desktop only; pinned in tests/test_teacher_te2_sidecar.py; the blanket denial of
#: tests/test_mobile_allowlist.py covers them): the typed goal's resolution, and Today's open lessons.
LESSON_TE2_RPCS: tuple[str, ...] = ("lesson.goal", "lesson.open_lessons")
#: Reader workbench RD9a's RPC (desktop only; pinned in tests/test_mobile_allowlist.py): the lessons a lesson window's
#: tab and the path view's Teacher lesson row name.
LESSON_WINDOW_RPCS: tuple[str, ...] = ("lesson.list",)
#: A lesson step as a polled job (desktop only; the blanket denial of tests/test_mobile_allowlist.py covers them).
LESSON_STEP_RPCS: tuple[str, ...] = ("lesson.step", "lesson.step_job", "lesson.step_cancel")
STEP_KIND = "lesson.step"
_STEP_REGISTRY = "lesson_step_jobs"
#: Steps running at once across lessons (one per lesson; each holds a thread and a model request).
MAX_RUNNING_STEPS = 4
LESSON_BUSY_MESSAGE = W.LESSON_BUSY_MESSAGE
STEP_NOT_FOUND_MESSAGE = ("This step isn't running any more (LearnLoop restarted since). Your lesson is saved: open it "
                          "to continue.")


class LessonSelection(ParamsModel):
    block_ids: list[str] = Field(default_factory=list)
    extraction_id: str
    span_ids: list[str]


class LessonTurnInput(ParamsModel):
    # TE2: answer_probe (the open question), teach_anyway (one being prepared), close (Today's "Close it").
    action: Literal["open", "reply", "answer_prediction", "answer_check", "stop", "resume", "answer_probe",
                    "teach_anyway", "close"]
    lesson_id: str | None = None
    # open (TE2: typed_goal, its accepted new topics' phrases and their subject)
    entry: Literal["learning_object", "reader_selection", "new_topic", "typed_goal"] | None = None
    learning_object_ids: list[str] = []
    selection: LessonSelection | None = None
    goal_text: str | None = None
    add_topics: list[str] = Field(default_factory=list, max_length=12)
    subject_id: str | None = None
    probe_ref: str | None = None
    #: Where the lesson is shown (``lesson.view``'s): a window's step serves no quick question, and answers none.
    frame: Literal["screen", "window"] = "screen"
    # TE1b: a router suggestion's Start (the decision; ``lesson_id`` is the id its response recorded)
    origin: Literal["learner_pick", "router_suggestion"] = "learner_pick"
    suggestion_decision_id: str | None = None
    # IH7 (the owner's decision 2, Nov 9): a topic's lesson the learner asked for with "learn this" names its preference
    preference_id: str | None = Field(default=None, max_length=80)
    # A lesson opened from a diagnostic check names its episode (learnloop.teacher.from_check)
    probe_episode_id: str | None = Field(default=None, max_length=80)
    # reply / answers
    text: str | None = None
    answer: str | None = None
    check_ref: str | None = None
    tap: int | None = None
    thinking: str | None = None


class LessonStepInput(LessonTurnInput):
    """``lesson.turn``'s input and the client's own id for the step: the same id again answers the same step."""

    request_id: str = Field(min_length=1, max_length=100)


class LessonStepJobInput(ParamsModel):
    request_id: str = Field(min_length=1, max_length=100)


class LessonViewInput(ParamsModel):
    lesson_id: str
    #: Where it is shown: a desk window never serves a lesson's quick question (it is asked on the lesson screen).
    frame: Literal["screen", "window"] = "screen"


class LessonGoalInput(ParamsModel):
    """TE2 (§11.5): the typed goal to resolve (C0b's resolver; no lesson is written)."""

    text: str = Field(min_length=1, max_length=6000)


class LessonOpenLessonsInput(ParamsModel):
    pass


class LessonListInput(ParamsModel):
    """RD9a (spec §11.1, §12.5): the lessons named, or those on any of the LOs named, or all of them."""

    lesson_ids: list[str] | None = Field(default=None, max_length=200)
    learning_object_ids: list[str] | None = Field(default=None, max_length=500)


class LessonActivityInterval(ParamsModel):
    """One interval of the lesson screen (TE2-log, spec §11.6): on the client's clock, foreground with input or not."""

    screen_session: str = Field(min_length=1, max_length=80)
    seq: int = Field(ge=1)
    started_at: str
    ended_at: str
    foreground: bool


class LessonActivityInput(ParamsModel):
    lesson_id: str
    intervals: list[LessonActivityInterval] = Field(default_factory=list, max_length=500)
    #: When the client sent the batch (RO0 row 5's occurred_at; received_at is the sidecar's).
    occurred_at: str | None = None


@dataclass
class _RouteUnavailable(SidecarError):
    """The teacher's route is not ready; :func:`lesson_turn` words it by whether the lesson exists yet."""

    label: str = ""


def route_unavailable_message(label: str, *, saved: bool) -> str:
    """The unavailable route's line, true to what exists (followups batch 5, C: an opening that failed
    before its lesson was saved said "your lesson is saved")."""

    if saved:
        return f"{label} is unavailable. Your lesson is saved. Select Try again to continue."
    return f"{label} is unavailable. The lesson didn’t start, and nothing was saved. Select Try again to start it."


class LessonSuggestionInput(ParamsModel):
    session_id: str | None = None


class LessonSuggestionRespondInput(ParamsModel):
    decision_id: str
    # ``released``: "Not now" on a pending card (a Start whose lesson never opened; landing ruling R2)
    response: Literal["accepted", "chose_alternative", "declined", "released"]
    candidate_ref: str | None = None
    session_id: str | None = None


def _error(exc: S.LessonError) -> SidecarError:
    retryable = exc.code in ("plan_unavailable", "teacher_unavailable", "grading_unavailable", "lesson_busy")
    # ``lesson_id`` once the lesson is saved (review F11): the screen resumes it, never opens another.
    return SidecarError(exc.code, str(exc), retryable=retryable, details=dict(exc.details))


def _figure_builder(ctx: SidecarContext, vault: Any, repository: Any) -> Any:
    """Reader RW5d P4b: how a lesson builds its teacher's visual (inline: the turn waits on it)."""

    def build(request: Any) -> Any:
        from learnloop.figures import build as FB

        # Every request is admitted against the vault loaded NOW (the build's FiguresGate); no rich
        # spawner: a lesson host is grammar and sketch only (``figures.request.LESSON_TIERS``).
        return FB.build_figure(vault, repository, request, author_client=getattr(ctx, "figure_author_client", None),
                               live_vault=getattr(ctx, "loaded_vault", None),
                               find=getattr(ctx, "figure_find_sources", None),
                               spawn_rich=None)

    return build


def _clients(ctx: SidecarContext, vault: Any) -> S.Clients:
    from learnloop.ai.routing import ready_client_for_task

    def teacher() -> Any:
        provider_name, runtime, client = ready_client_for_task(vault.root, vault.config, "teacher")
        if not runtime.ready or client is None:
            label = provider_label(provider_name)
            raise _RouteUnavailable("plan_unavailable", f"{label} is unavailable for lessons.", retryable=True,
                                    label=label)
        return client

    clients: S.Clients

    def grading() -> Any:
        if ctx.grading_provider_override == MANUAL_PROVIDER:
            raise SidecarError("provider_unavailable", "Lesson questions need automatic grading. Turn it on in Settings, then try again.")
        provider_name, runtime, client = ready_grading_provider(vault, override=ctx.grading_provider_override)
        if not runtime.ready or client is None:
            raise SidecarError("provider_unavailable", f"{provider_label(provider_name)} is unavailable for grading.",
                               retryable=True)
        clients.grading_source = grading_source_for_provider(provider_name)
        return client

    clients = S.Clients(teacher=teacher, grading=grading)
    return clients


@method("lesson.turn", LessonTurnInput)
def lesson_turn(ctx: SidecarContext, params: LessonTurnInput) -> dict[str, Any]:
    """One step of a lesson; see the module docstring."""

    vault, repository = ctx.require_vault()
    _refuse_while_check_open(repository, params)
    result = _turn(ctx, vault, repository, params)
    _after_turn(ctx, params, result)
    return versioned(result)


def _refuse_while_check_open(repository: Any, params: LessonTurnInput) -> None:
    if params.action not in ("stop", "close"):
        # While an inline check is open a lesson waits (a new one, or another turn of one already open): it would teach
        # what the veils hold. Stopping or closing one still works.
        from learnloop_sidecar.check_hold import refuse_while_check_open

        refuse_while_check_open(repository)


def _turn(ctx: SidecarContext, vault: Any, repository: Any, params: LessonTurnInput) -> dict[str, Any]:
    """The step's work (the teacher's and the grader's calls): on the request for ``lesson.turn``, on a thread the
    context owns for ``lesson.step``. It changes nothing of the context; ``_after_turn`` does that on the request loop."""

    try:
        if params.action != "close":
            # Close (no model call) works with lessons switched off, so no open lesson is stranded.
            S.require_active(vault)
        if params.action == "open" and params.selection:
            selection = params.selection
            places = reading_places(selection.extraction_id, selection.span_ids)
            places.extend(block_places(vault, repository, selection.block_ids))
            # The lesson's own refusal of protected material (``protected``, the brief's words) stays the contract.
            refuse_protected(vault, repository, places, code="protected", message=PROTECTED_SELECTION)
        clients = _clients(ctx, vault)
        if clients.figures is None:
            # Reader RW5d P4b: the teacher's visuals are built here, inline.
            clients.figures = _figure_builder(ctx, vault, repository)
        if params.action == "open":
            if params.entry is None:
                raise SidecarError("validation_error", "Choose a topic or passage to start a lesson.")
            suggested = params.origin == "router_suggestion"
            with PR.held_serving(params.frame == "window"):
                result = S.open_lesson(
                    vault, repository, entry=params.entry, learning_object_ids=params.learning_object_ids,
                    selection=params.selection.model_dump(exclude={"block_ids"}) if params.selection is not None else None,
                    goal_text=params.goal_text, clients=clients,
                    origin="router" if suggested else "learner_pick",
                    origin_ref=params.suggestion_decision_id if suggested else None,
                    # A learner's own start uses it only when this step reserved it (``lesson.step``).
                    lesson_id=params.lesson_id,
                    add_topics=params.add_topics, subject_id=params.subject_id,
                    preference_id=None if suggested else params.preference_id,
                    probe_episode_id=None if suggested else params.probe_episode_id)
        else:
            if not params.lesson_id:
                raise SidecarError("validation_error", "Reopen the lesson and answer the question it shows.")
            if params.frame == "window" and params.action == "answer_probe":
                raise SidecarError("probe_on_lesson_screen", "Open the lesson to answer its quick question.")
            payload = {"text": params.text, "answer": params.answer, "check_ref": params.check_ref,
                       "tap": params.tap, "thinking": params.thinking, "probe_ref": params.probe_ref}
            with PR.held_serving(params.frame == "window"):
                result = S.take_turn(vault, repository, lesson_id=params.lesson_id, action=params.action,
                                     payload=payload, clients=clients)
    except S.LessonError as exc:
        raise _error(exc) from exc
    except _RouteUnavailable as exc:
        # Saved: a step of an existing lesson, or an opening that failed after its lesson was written (its
        # error carries the id). An opening resolves its route before writing anything.
        saved = params.action != "open" or bool(exc.details.get("lesson_id"))
        details = dict(exc.details)
        if params.action != "open" and params.lesson_id:
            # Try again resumes a recorded step, or repeats an action that recorded nothing.
            details.setdefault("retry", S.retry_kind(repository, params.lesson_id))
        raise SidecarError(exc.code, route_unavailable_message(exc.label, saved=saved), retryable=True,
                           details=details) from exc
    return result


def _after_turn(ctx: SidecarContext, params: LessonTurnInput, result: dict[str, Any]) -> None:
    """What a finished step asks of the context (a reload, the worker, figure prefetch): on the request loop only."""

    if result.get("vault_changed") or (params.action == "open" and params.entry == "typed_goal"):
        ctx.reload(maintenance=False)
    if result.get("te2"):
        # TE2: a probe's generation or a gap's reading may have been queued: the worker drains it now.
        worker = getattr(ctx, "post_attempt_worker", None)
        if worker is not None:
            worker.notify()
    lesson_id = result.get("lesson_id") or params.lesson_id
    if lesson_id and result.get("plan"):
        # RW5d P5 (spec §10b.2, §10.4): the plan's nodes not yet reached, and
        # the open gaps on the lesson's topics, ahead of need (quiet, not the
        # lesson's grant; a no-op with figures.prefetch_enabled off).
        from learnloop_sidecar.prefetch_runtime import notify

        notify(ctx, "lesson", str(lesson_id), learner_activity=True)
        notify(ctx, "gap", f"lesson:{lesson_id}", learner_activity=True)


# -- a lesson step as a polled job ---------------------------------------------------------------------------------


def _steps(ctx: SidecarContext) -> PJ.PolledJobs:
    return PJ.registry(ctx, _STEP_REGISTRY, running=MAX_RUNNING_STEPS, remember_ids=True)


def _step_payload(ctx: SidecarContext, known: PJ.PolledJob | PJ.Receipt) -> dict[str, Any]:
    if isinstance(known, PJ.Receipt):
        state = {"status": PJ.CANCELLED if known.status == PJ.CANCELLED else PJ.EXPIRED, "finished": True,
                 "result": None, "error": None, "notes": known.notes, "requests_sent": known.requests_sent}
    else:
        state = known.state()
        claim = known.attachments.get("claim")
        if state["finished"] and claim is not None:
            # The work releases it; a job that ended before its work could (a failed start) is released here.
            claim.release()
        if state["finished"]:
            # A failed route's "use the metered route instead" offer reaches this response, as any polled job's does.
            from learnloop.ai import plan_fallback

            plan_fallback.relay_job_offer(known)
        if state["status"] == PJ.DONE and known.live() and not known.attachments.get("after_turn_done"):
            # What the finished step asks of the context runs here, on the request loop, once.
            known.attachments["after_turn_done"] = True
            _after_turn(ctx, known.attachments["params"], state["result"])
    status, notes, result = state["status"], state["notes"], state["result"]
    error = state["error"] if status == PJ.FAILED else None
    lesson_id = (notes.get("lesson_id") or (result or {}).get("lesson_id")
                 or (error.details.get("lesson_id") if error is not None else None)
                 or (known.attachments.get("lesson_id") if isinstance(known, PJ.PolledJob) else None))
    return versioned({
        "request_id": known.job_id,
        "status": status,
        "done": bool(state["finished"]) or status == PJ.EXPIRED,
        # A model request of this step went out: a cancel after that cannot unsend it, and what it returns is kept.
        "sent": int(state.get("requests_sent") or 0) > 0,
        "lesson_id": lesson_id,
        # The step's view once it is done; a cancelled step delivers none (its recorded turn shows on Continue).
        "view": result if status == PJ.DONE else None,
        "kept": status == PJ.CANCELLED and bool(notes.get("finished")),
        # The step's input (a reply, an answer) was kept on the request before anything else ran: the screen may say so.
        "kept_input": bool(known.attachments.get("kept_input")) if isinstance(known, PJ.PolledJob) else bool(
            notes.get("kept_input")),
        "error": None if error is None else {"code": error.code, "message": error.message,
                                             "retryable": error.retryable, "details": error.details},
    })


@method("lesson.step", LessonStepInput)
def lesson_step(ctx: SidecarContext, params: LessonStepInput) -> dict[str, Any]:
    """``lesson.turn``'s work as a polled job (see the module docstring): refusals that need no model come back at
    once; the step's model calls run on a thread the context owns, so the sidecar answers other requests meanwhile."""

    vault, repository = ctx.require_vault()
    jobs = _steps(ctx)
    key = params.model_dump(mode="json")
    vault_key = PJ.vault_key(ctx)
    known = jobs.known(vault_key, params.request_id)
    if known is not None:
        if known.request_key != key:
            raise SidecarError("request_reused", "That request id was already used for another step.",
                               details={"request_id": params.request_id})
        return _step_payload(ctx, known)
    _refuse_while_check_open(repository, params)
    if params.action != "close":
        try:
            S.require_active(vault)
        except S.LessonError as exc:
            raise _error(exc) from exc
    # The lesson's one worker (:mod:`learnloop.teacher.worker`), claimed here on the request, before the job starts:
    # an opening reserves the id its lesson will be written under, so a Continue or a view during its first call
    # finds the lesson owned. The job releases it when its work ends, whatever the outcome.
    opening = params.action == "open"
    lesson_id = (params.lesson_id if params.origin == "router_suggestion" else None) if opening else params.lesson_id
    lesson_id = lesson_id or (f"les_{new_ulid().lower()}" if opening else None)
    claim = None
    if lesson_id:
        try:
            claim = W.reserve(repository, lesson_id)
        except W.LessonBusy as exc:
            raise SidecarError("lesson_busy", LESSON_BUSY_MESSAGE, retryable=True,
                               details={"lesson_id": lesson_id}) from exc
    turn = LessonTurnInput.model_validate({**params.model_dump(exclude={"request_id"}),
                                           **({"lesson_id": lesson_id} if lesson_id else {})})
    kept = False
    if claim is not None and not opening:
        # The learner's words first: kept now, on the request, so this reply can say so (``keptInput``).
        payload = {"text": params.text, "answer": params.answer, "check_ref": params.check_ref, "tap": params.tap,
                   "thinking": params.thinking, "probe_ref": params.probe_ref}
        try:
            kept = S.keep_step_input(repository, lesson_id, params.action, payload)
        except S.LessonError as exc:
            claim.release()
            raise _error(exc) from exc
        except BaseException:
            claim.release()
            raise

    def work(job: PJ.PolledJob) -> dict[str, Any]:
        def sent() -> None:
            with job.lock:
                job.requests_sent += 1

        # Inside the lesson its own spend gate stands in for the job's gates (the cancel and the context's closing gate),
        # so the step's control carries both: the learner's cancel, and a vault switch or close (``live``).
        control = S.StepControl(cancelled=lambda: job.cancelled or not job.live(), sent=sent)
        try:
            with S.step_control(control), W.working_on(claim) if claim is not None else nullcontext():
                result = _turn(ctx, vault, repository, turn)
        except SidecarError as exc:
            if not job.live() and not job.cancelled:
                # Its vault was switched away from: the teacher's "unavailable" is the refusal of that, said as it was.
                raise SidecarError("interrupted", PJ.INTERRUPTED_MESSAGE, retryable=True,
                                   details={key: value for key, value in exc.details.items() if key == "lesson_id"}) from exc
            raise
        finally:
            if claim is not None:
                claim.release()
        job.note(finished=True, lesson_id=result.get("lesson_id") or lesson_id)
        return result

    try:
        job = jobs.start(ctx, kind=STEP_KIND, job_id=params.request_id, work=work, request_key=key,
                         foreground_kind="lesson", attachments={"params": turn, "lesson_id": lesson_id, "claim": claim,
                                                             "kept_input": kept})
    except BaseException:
        if claim is not None:
            claim.release()
        raise
    if lesson_id:
        # Published at once: a cancelled opening still names the lesson it saved (kept in its receipt's notes).
        job.note(lesson_id=lesson_id, kept_input=kept)
    return _step_payload(ctx, job)


def _known_step(ctx: SidecarContext, request_id: str) -> PJ.PolledJob | PJ.Receipt:
    ctx.require_vault()
    known = _steps(ctx).known(PJ.vault_key(ctx), request_id)
    if known is None:
        raise SidecarError("job_not_found", STEP_NOT_FOUND_MESSAGE, details={"request_id": request_id})
    return known


@method("lesson.step_job", LessonStepJobInput)
def lesson_step_job(ctx: SidecarContext, params: LessonStepJobInput) -> dict[str, Any]:
    """A step's state, at once (never waits)."""

    return _step_payload(ctx, _known_step(ctx, params.request_id))


@method("lesson.step_cancel", LessonStepJobInput)
def lesson_step_cancel(ctx: SidecarContext, params: LessonStepJobInput) -> dict[str, Any]:
    """Stop waiting for a step: its next model request is refused before it is sent; one already sent finishes and
    its turn is recorded. The lesson stays open, and nothing is written for the cancel."""

    known = _known_step(ctx, params.request_id)
    if isinstance(known, PJ.PolledJob):
        _steps(ctx).cancel(PJ.vault_key(ctx), params.request_id)
    return _step_payload(ctx, known)


@method("lesson.view", LessonViewInput)
def lesson_view(ctx: SidecarContext, params: LessonViewInput) -> dict[str, Any]:
    """The lesson as the screen shows it (no model call)."""

    from learnloop.notebook_runtime.lessons import lesson_notebook_path

    vault, repository = ctx.require_vault()
    try:
        # A saved lesson is read whatever teacher.enabled says now.
        with PR.held_serving(params.frame == "window"):
            view = S.view_lesson(vault, repository, params.lesson_id)
    except S.LessonError as exc:
        raise _error(exc) from exc
    # Reader workbench RD9b (spec §11.2): a lesson whose notebook is in the vault is shown as that notebook.
    notebook = lesson_notebook_path(Path(vault.root), params.lesson_id)
    if notebook is not None:
        view = {**view, "medium": "notebook", "notebook_path": notebook}
    return versioned(view)


@method("lesson.goal", LessonGoalInput)
def lesson_goal(ctx: SidecarContext, params: LessonGoalInput) -> dict[str, Any]:
    """Teacher TE2 (§11.5): a typed goal resolved by C0b's resolver (one plan call; none when the same words over
    the same topics were resolved before): the topics it needs, each with the phrase it answers, and what nothing
    matched with a proposed topic. Nothing is written but the resolution and its ledger verdict."""

    from learnloop.teacher import topics as TP

    vault, repository = ctx.require_vault()
    try:
        S.require_active(vault)
        return versioned(TP.resolve(vault, repository, params.text))
    except S.LessonError as exc:
        raise _error(exc) from exc
    except TP.TopicsRefused as exc:
        raise SidecarError(exc.code, str(exc)) from exc


@method("lesson.open_lessons", LessonOpenLessonsInput)
def lesson_open_lessons(ctx: SidecarContext, params: LessonOpenLessonsInput) -> dict[str, Any]:
    """Teacher TE2 (§11.8): Today's *Continue your lesson on X* (no model call; empty unless TE2 serves). Under the same
    live protection as ``lesson.list``: a lesson on a topic a begun check covers names nothing (``held``). The phone
    gets only what its one line shows (the title, none when held), never the goal, topic ids, dates or step."""

    vault, repository = ctx.require_vault()
    lessons = _protected(vault, repository, S.open_lessons(vault, repository))
    if ctx.request_origin is not None:
        lessons = [{"title": None, "held": True} if lesson.get("held") else {"title": lesson["title"], "held": False}
                   for lesson in lessons]
    return versioned({"lessons": lessons})


def _protected(vault: Any, repository: Any, lessons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The lessons as the goal lens's protection lets them be named now (D15)."""

    from learnloop.curriculum import goal_lens as GL
    from learnloop_sidecar.handlers.goal_lens import protection_now

    protection, _next_due = protection_now(vault, repository)
    return GL.protect_lessons(lessons, protection)


@method("lesson.list", LessonListInput)
def lesson_list(ctx: SidecarContext, params: LessonListInput) -> dict[str, Any]:
    """Reader workbench RD9a: lesson summaries for the lesson windows' tabs, the path view and the Lessons place (no
    model call, nothing written), each with where it is and its additions pad when one exists. Empty with lessons off,
    as Today's open lessons are."""

    from learnloop.db.stores import pad_reads
    from learnloop.teacher.summaries import lesson_summaries

    vault, repository = ctx.require_vault()
    if not S.lessons_active(vault):
        return versioned({"lessons": []})
    # Each with where it is (the Lessons place): its last use, its step and a finished lesson's later cold checks. Read
    # here, not in the summaries, which reach no teacher service (the notes' import fence).
    lessons = [{**lesson, **S.whereabouts(vault, repository, lesson["lesson_id"])}
               for lesson in lesson_summaries(vault, repository, lesson_ids=params.lesson_ids,
                                              learning_object_ids=params.learning_object_ids)]
    with repository.connection() as connection:
        pads = pad_reads.lesson_additions_pads(connection, [lesson["lesson_id"] for lesson in lessons])
    for lesson in lessons:
        found = pads.get(lesson["lesson_id"]) or []
        lesson["additions_pad_id"] = found[0] if found else None
        lesson["additions_pad_ids"] = found
    # A tab names nothing a begun check covers (the goal lens's protection, D15).
    return versioned({"lessons": _protected(vault, repository, lessons)})


@method("lesson.activity", LessonActivityInput)
def lesson_activity(ctx: SidecarContext, params: LessonActivityInput) -> dict[str, Any]:
    """Teacher TE2-log (spec §11.6): append the lesson screen's activity intervals (no model call, never evidence,
    never a decision). ``teacher.episode_log`` off: nothing is written (``enabled: false``)."""

    from learnloop.clock import utc_now_iso
    from learnloop.teacher import episodes as E

    vault, repository = ctx.require_vault()
    try:
        return versioned(E.record_intervals(
            vault, repository, lesson_id=params.lesson_id,
            intervals=[interval.model_dump() for interval in params.intervals], occurred_at=params.occurred_at,
            received_at=utc_now_iso()))
    except E.ActivityRefused as exc:
        raise SidecarError(exc.code, str(exc)) from exc


@method("lesson.suggestion", LessonSuggestionInput)
def lesson_suggestion(ctx: SidecarContext, params: LessonSuggestionInput) -> dict[str, Any]:
    """Today's suggestion card, or ``null`` (TE1b; no model call)."""

    from learnloop.daily_plan.lesson_suggestion import today_suggestion

    vault, repository = ctx.require_vault()
    return versioned({"suggestion": today_suggestion(vault, repository, session_id=params.session_id)})


@method("lesson.suggestion_respond", LessonSuggestionRespondInput)
def lesson_suggestion_respond(ctx: SidecarContext, params: LessonSuggestionRespondInput) -> dict[str, Any]:
    """The learner's one response to the card (TE1b); a Start returns the lesson to open."""

    from learnloop.daily_plan.lesson_suggestion import SuggestionError, respond

    vault, repository = ctx.require_vault()
    # Mobile v2 §5.6: a response bound to a session another device now holds is refused.
    from learnloop_sidecar.handlers.sessions import refuse_moved_session

    refuse_moved_session(ctx, repository, params.session_id)
    try:
        result = respond(vault, repository, decision_id=params.decision_id, response=params.response,
                         candidate_ref=params.candidate_ref, session_id=params.session_id)
    except SuggestionError as exc:
        raise SidecarError(exc.code, str(exc)) from exc
    return versioned(result)
