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

Teacher TE2 (§11.5) and lesson steps LS1b (spec_lesson_steps_background_v1 §13.3): ``lesson.goal`` resolves a typed
goal off the serial loop. It answers at once with a polled job (``learnloop_sidecar.polled_jobs``) that runs C0b's
resolver (one plan call; none for words resolved before) on a thread the context owns; ``lesson.goal_job`` reads the
job's state at once and never waits. The id is the client's (``request_id``): a repeat with the same words answers the
same job, other words under it are ``request_reused``. The job writes what the synchronous call wrote (the resolution and
its ledger verdict), in the vault it started in: a vault switch interrupts it (its next model request is refused, its
result is not delivered), and a poll from another vault does not find it. No lesson row, no lock.

Lessons LS3 (spec_lesson_steps_background_v1 §5): ``lesson.turn`` takes the client's ``request_id`` (with a
prediction's ``prediction_ref``, a reply's ``based_on_seq`` and a resend's ``replaces``); the input goes into the lesson
outbox under the lesson lock before any work, its terminal state is written with the row it names, and the view
carries ``input``. A retry of a terminal id is answered from its row. ``lesson.pending_inputs`` lists the inputs whose
words are still the learner's (one lesson's, or the vault's) and the state of named ids; ``lesson.input_release`` is the
learner's discard. Both model-free. Without ``request_id`` (older callers, the tests) no outbox row is written.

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

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from learnloop.teacher import probes as PR
from learnloop.teacher.brief import PROTECTED_SELECTION
from learnloop.teacher import service as S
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
#: Lessons LS1b's RPC (desktop only; the blanket denial of tests/test_mobile_allowlist.py covers it): the typed goal's
#: resolution read back as a polled job.
LESSON_GOAL_JOB_RPCS: tuple[str, ...] = ("lesson.goal_job",)
#: Reader workbench RD9a's RPC (desktop only; pinned in tests/test_mobile_allowlist.py): the lessons a lesson window's
#: tab and the path view's Teacher lesson row name.
LESSON_WINDOW_RPCS: tuple[str, ...] = ("lesson.list",)
#: Lessons LS3's RPCs (desktop only; the blanket denial of tests/test_mobile_allowlist.py covers them): the outbox's
#: inputs whose words are still the learner's, and the learner's discard of them. Model-free.
LESSON_INPUT_RPCS: tuple[str, ...] = ("lesson.pending_inputs", "lesson.input_release")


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
    # Lessons LS3 (spec_lesson_steps_background_v1 §5): the client's id for this input, minted before it is sent and
    # reused on every resend of the same input; the prediction an answer names (the turn that posed it); the lesson's
    # last row the screen showed when a reply was written; the returned input these words are sent again for.
    request_id: str | None = Field(default=None, min_length=1, max_length=128)
    prediction_ref: str | None = Field(default=None, max_length=80)
    based_on_seq: int | None = Field(default=None, ge=0)
    replaces: str | None = Field(default=None, min_length=1, max_length=128)
    #: ``resume`` only: the screen going on by itself after a question that could not be prepared, naming the
    #: refusal's row (claimed once across every view; the service derives the request id from it).
    after_refusal: str | None = Field(default=None, min_length=1, max_length=80)


class LessonPendingInputsInput(ParamsModel):
    """LS3 (§5.5): one lesson's inputs (``lesson_id``) or the vault's (an opening that died before its lesson row), and
    the state of each request id named."""

    lesson_id: str | None = None
    request_ids: list[str] = Field(default_factory=list, max_length=50)


class LessonInputReleaseInput(ParamsModel):
    """LS3 (§5.4): the learner discards an input's words."""

    request_id: str = Field(min_length=1, max_length=128)


class LessonViewInput(ParamsModel):
    lesson_id: str
    #: Where it is shown: a desk window never serves a lesson's quick question (it is asked on the lesson screen).
    frame: Literal["screen", "window"] = "screen"


class LessonGoalInput(ParamsModel):
    """TE2 (§11.5): the typed goal to resolve (C0b's resolver; no lesson is written), as a polled job (LS1b)."""

    text: str = Field(min_length=1, max_length=6000)
    #: Client-minted: a repeat with the same id never resolves twice.
    request_id: str = Field(min_length=1, max_length=128)


class LessonGoalJobInput(ParamsModel):
    request_id: str = Field(min_length=1, max_length=128)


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
    # LS2: ``lesson_busy`` (another step holds the lesson lock) is retried when that step ends.
    # An item file mid-save (``vault_unsettled``) is likewise retried once the save is done; nothing was recorded.
    retryable = exc.code in ("plan_unavailable", "teacher_unavailable", "grading_unavailable", "lesson_busy",
                             "vault_unsettled")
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
    if params.action not in ("stop", "close"):
        # While an inline check is open a lesson waits (a new one, or another turn of one already open): it would teach
        # what the veils hold. Stopping or closing one still works.
        from learnloop_sidecar.check_hold import refuse_while_check_open

        refuse_while_check_open(repository)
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
                    lesson_id=params.lesson_id if suggested else None,
                    add_topics=params.add_topics, subject_id=params.subject_id,
                    preference_id=None if suggested else params.preference_id,
                    probe_episode_id=None if suggested else params.probe_episode_id,
                    request_id=params.request_id)
        else:
            if not params.lesson_id:
                raise SidecarError("validation_error", "Reopen the lesson and answer the question it shows.")
            if params.frame == "window" and params.action == "answer_probe":
                raise SidecarError("probe_on_lesson_screen", "Open the lesson to answer its quick question.")
            payload = {"text": params.text, "answer": params.answer, "check_ref": params.check_ref,
                       "tap": params.tap, "thinking": params.thinking, "probe_ref": params.probe_ref,
                       "prediction_ref": params.prediction_ref}
            with PR.held_serving(params.frame == "window"):
                result = S.take_turn(vault, repository, lesson_id=params.lesson_id, action=params.action,
                                     payload=payload, clients=clients, request_id=params.request_id,
                                     based_on_seq=params.based_on_seq, replaces=params.replaces,
                                     after_refusal=params.after_refusal)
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
        if params.request_id:
            # LS3: what became of the input (pending: Try again resends the same id).
            details.setdefault("request_id", params.request_id)
            details.setdefault("input", S.input_state(repository, params.request_id))
        raise SidecarError(exc.code, route_unavailable_message(exc.label, saved=saved), retryable=True,
                           details=details) from exc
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
    return versioned(result)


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


@method("lesson.pending_inputs", LessonPendingInputsInput)
def lesson_pending_inputs(ctx: SidecarContext, params: LessonPendingInputsInput) -> dict[str, Any]:
    """Lessons LS3 (spec §5.5): the inputs whose words are still the learner's to act on (``pending``: it never reached
    the lesson, sent again under its own id only on the learner's press; ``returned``: refused, with its code, its words
    kept until discarded or replaced), one lesson's or the vault's (an opening that died before its lesson row has none),
    each with whether a step works on it now; and each named request id's state (``null``: never received). Model-free,
    read-only, whatever ``teacher.enabled`` says."""

    from learnloop.teacher import intake as I

    _vault, repository = ctx.require_vault()
    return versioned(I.pending_inputs(repository, lesson_id=params.lesson_id, request_ids=params.request_ids))


@method("lesson.input_release", LessonInputReleaseInput)
def lesson_input_release(ctx: SidecarContext, params: LessonInputReleaseInput) -> dict[str, Any]:
    """Lessons LS3 (spec §5.4): the learner's *Discard*: a returned input's words are released; a pending one is
    returned ``discarded`` and released, so it is never sent again; a text-free row (a tombstone) is kept. Model-free;
    ``lesson_busy`` while a step holds the lesson lock past the admission wait."""

    from learnloop.teacher import intake as I
    from learnloop.teacher import step_lock as SL

    _vault, repository = ctx.require_vault()
    try:
        return versioned(I.release(repository, params.request_id))
    except SL.LessonBusy as exc:
        raise SidecarError("lesson_busy", S.BUSY_MESSAGE, retryable=True) from exc
    except SL.StepLockUnavailable as exc:
        raise SidecarError("lessons_unavailable", SL.UNAVAILABLE_MESSAGE) from exc


GOAL_KIND = "lesson.goal"
_GOAL_REGISTRY = "lesson_goal_jobs"
GOAL_NOT_FOUND_MESSAGE = "Finding these topics stopped (LearnLoop restarted or switched vaults). Select Find again."


def _goal_jobs(ctx: SidecarContext) -> Any:
    from learnloop_sidecar import polled_jobs as PJ

    return PJ.registry(ctx, _GOAL_REGISTRY, remember_ids=True)


def _goal_payload(request_id: str, status: str, *, finished: bool, result: dict[str, Any] | None,
                  error: SidecarError | None) -> dict[str, Any]:
    shown = None if error is None else {"code": error.code, "message": error.message, "retryable": error.retryable,
                                        "details": error.details}
    return versioned({"request_id": request_id, "status": status, "done": finished, "result": result,
                      "error": shown})


def _goal_job_payload(job: Any) -> dict[str, Any]:
    from learnloop.ai import plan_fallback
    from learnloop_sidecar import polled_jobs as PJ

    state = job.state()
    if state["finished"]:
        # A plan-first fallback offer the resolver's request made is relayed once, by the poll that finds it finished.
        plan_fallback.relay_job_offer(job)
    status = state["status"]
    return _goal_payload(job.job_id, status, finished=bool(state["finished"]),
                         result=state["result"] if status == PJ.DONE else None,
                         error=state["error"] if status == PJ.FAILED else None)


def _resolve_goal(vault: Any, repository: Any, text: str) -> dict[str, Any]:
    """The job's work: the resolution, in the vault the job started in (what the synchronous call returned)."""

    from learnloop.teacher import topics as TP

    try:
        return versioned(TP.resolve(vault, repository, text))
    except S.LessonError as exc:
        raise _error(exc) from exc
    except TP.TopicsRefused as exc:
        raise SidecarError(exc.code, str(exc)) from exc


@method("lesson.goal", LessonGoalInput)
def lesson_goal(ctx: SidecarContext, params: LessonGoalInput) -> dict[str, Any]:
    """Teacher TE2 (§11.5): a typed goal resolved by C0b's resolver (one plan call; none when the same words over
    the same topics were resolved before): the topics it needs, each with the phrase it answers, and what nothing
    matched with a proposed topic. Nothing is written but the resolution and its ledger verdict.

    LS1b (spec_lesson_steps_background_v1 §13.3): answers at once with the job (``{request_id, status, done, result,
    error}``); the resolution runs off the serial loop and ``lesson.goal_job`` reads it."""

    from learnloop_sidecar import polled_jobs as PJ

    vault, repository = ctx.require_vault()
    try:
        S.require_active(vault)
    except S.LessonError as exc:
        raise _error(exc) from exc
    jobs = _goal_jobs(ctx)
    key = PJ.vault_key(ctx)
    request_key = " ".join(params.text.split())
    known = jobs.known(key, params.request_id)
    if known is not None:
        if known.request_key != request_key:
            raise SidecarError("request_reused", "This request id was already used for other words. Select Find again.")
        if isinstance(known, PJ.PolledJob):
            return _goal_job_payload(known)
        return _goal_payload(params.request_id, PJ.CANCELLED if known.status == PJ.CANCELLED else PJ.EXPIRED,
                             finished=True, result=None, error=None)
    text = params.text
    job = jobs.start(ctx, kind=GOAL_KIND, job_id=params.request_id, request_key=request_key,
                     work=lambda _job: _resolve_goal(vault, repository, text))
    return _goal_job_payload(job)


@method("lesson.goal_job", LessonGoalJobInput)
def lesson_goal_job(ctx: SidecarContext, params: LessonGoalJobInput) -> dict[str, Any]:
    """LS1b: the typed goal's resolution job, read at once (never a wait on the request path): ``running``, ``done``
    with the resolution, ``failed`` with the error the synchronous call raised, or ``expired`` (its result dropped from
    memory). Only the vault open now is searched: after a vault switch or a restart the job is ``job_not_found``."""

    from learnloop_sidecar import polled_jobs as PJ

    ctx.require_vault()
    jobs = _goal_jobs(ctx)
    key = PJ.vault_key(ctx)
    job = jobs.get(key, params.request_id)
    if job is not None:
        return _goal_job_payload(job)
    receipt = jobs.receipt(key, params.request_id)
    if receipt is not None:
        return _goal_payload(params.request_id, PJ.CANCELLED if receipt.status == PJ.CANCELLED else PJ.EXPIRED,
                             finished=True, result=None, error=None)
    raise SidecarError("job_not_found", GOAL_NOT_FOUND_MESSAGE, details={"request_id": params.request_id})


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
    # LS2: the lesson a step is running on says so (the lessons place and the tabs); read once, nothing written.
    working = S.working_lesson(repository) if lessons else None
    for lesson in lessons:
        lesson["working"] = working is not None and working == lesson["lesson_id"]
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
