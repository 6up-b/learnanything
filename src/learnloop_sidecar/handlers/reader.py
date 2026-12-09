"""P2 reader-dialogue sidecar RPC (spec §7.6, U-033; design B.11).

The Python layer of the five-layer recipe for the minimal bidirectional reader
dialogue: the learner->AI Ask, the per-ask answer-mode toggle, owner-placed
reading questions (present/submit/skip), the four-disposition picker, source
restoration, and the replay-derived routing-prior projection. Handlers compose
``learnloop.reader.reader_dialogue`` (+ ``learnloop.tutor.tutor_qa``) and never
touch SQL directly.

Method names are dotted (``reader.*``) so the Tauri client maps them 1:1. The
reader ships enabled by default (``tutor_qa.reader_enabled``, owner-flippable), with
a per-source opt-out chosen at ingest (migration 104); the golden path still
completes without ever invoking these (spec §12.3.2).

L8 gating (single-owner threat model): every mutating/answering ``reader.*`` RPC
is gated server-side on ``reader_enabled`` -- ``reader.prompt_contract`` is the sole
exception, because it REPORTS the flag (so a UI can discover the reader is off). Even
in the single-owner local deployment this gate matters: the flag is the one place the
owner turns the reader off, and a client that ignores it (a stale build, a scripted
call) must not be able to open reader exchanges the owner disabled. The service is the
authority; the handler enforces it rather than trusting the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from pydantic import Field, model_validator

from learnloop.router_objective import exposure
from learnloop.ai.errors import CodexUnavailable
from learnloop.content.sources.exam_material import HELD_BACK_REFUSAL, HELD_OUT_REFUSAL, reading_held_back
from learnloop.reader import reader_dialogue as RD
from learnloop.reader import reader_guidance as RG
from learnloop.source_retrieval.suggest import suggested_learning_objects
from learnloop.tutor.tutor_qa import QuestionLimitReached, TutorQAError
from learnloop.vault.required_method import fit_presented_prompt
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.source_identity import require_identity
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.errors import SidecarError, require_ai_ok
from learnloop_sidecar.handlers.ai_providers import (
    provider_label,
    ready_canonical_ingest_provider,
    ready_tutor_qa_provider,
)
from learnloop_sidecar.handlers.learner_gaps import queue_tutor_question_gap
from learnloop_sidecar.registry import method
from learnloop_sidecar.workbench_protection import check_selection, reading_places, refuse_protected


def _require_reader(ctx: SidecarContext):
    """Require an open vault AND the reader enabled (L8). Every mutating/answering
    ``reader.*`` RPC gates on this; only ``reader.prompt_contract`` (which REPORTS the
    flag) is exempt."""

    vault, repository = ctx.require_vault()
    if not RD.reader_enabled(vault):
        raise SidecarError(
            "reader_disabled",
            "The reader dialogue is disabled (tutor_qa.reader_enabled=False).",
        )
    return vault, repository


def _require_source_reader(repository, source_id: str) -> dict[str, Any]:
    """Per-source reader gate (owner ingest-time choice, migration 104): a source
    opted out of the reader loop (e.g. a practice exam) refuses reader surfaces."""

    artifact = repository.get_source_artifact(source_id)
    if artifact is None:
        raise SidecarError("source_not_found", f"Unknown source {source_id!r}.")
    if not artifact.get("reader_enabled", 1):
        raise SidecarError(
            "reader_disabled_for_source",
            f"Source {source_id!r} was ingested with the reader off (per-source setting).",
        )
    return artifact


def _source_id_for_extraction(repository, extraction_id: str) -> str | None:
    run = repository.get_extraction_run(extraction_id)
    if run is None:
        return None
    revision = repository.get_source_revision(run["revision_id"])
    return revision["source_id"] if revision else None


# ---------------------------------------------------------------------------
# reader.ask (learner -> AI)
# ---------------------------------------------------------------------------

class ReaderAskInput(ParamsModel):
    extraction_id: str
    span_id: str
    question: str
    # Reader CA2 (§7.4, Q5): omitted, the help style's mode while
    # ``ask.panel_enabled`` (one vocabulary), else the Reader's launch default.
    answer_mode: str | None = None
    target_key: str | None = None
    revealed_surface_ids: list[str] = []
    # Full capture selection: span_id stays the primary grounding block; these
    # widen the tutor's citable context to every selected block + exact quote.
    selection_span_ids: list[str] = []
    selection_quote: str | None = None
    # RW1a branches: the parent's ``readerAnswerEventId``; omitted or null
    # starts a new root. Refused while reader_inquiry.enabled is off.
    parent_exchange_id: str | None = None
    # RW1a: the source's own wording when the learner edited the capture
    # (selection_quote is then theirs). Ignored while reader_inquiry is off.
    selection_source_quote: str | None = None
    cold_active: bool = False
    cold_attempt_id: str | None = None
    # RW1c (reader_tutor.retrieval_enabled): "another way" (alternative) and
    # "that didn't help" (remediate) follow the answer they are under; the
    # personalized toggle (None: library_ask.personalized_default); the
    # workbench session the Ask comes from (its item gives assisted_practice).
    retrieval_intent: Literal["explain", "alternative", "remediate"] = "explain"
    personalized: bool | None = None
    workbench_session_id: str | None = None
    #: Reader follow-ups Nov 1: the passages as ``extraction:span`` keys, formed where
    #: they were taken; each must name this request's reading (None: not sent).
    span_keys: list[str] | None = Field(default=None, max_length=200)


def _reader_answer_mode(vault: Any, requested: str | None) -> str:
    """The Reader Ask's mode: the learner's one-question change, else (Reader
    CA2, Q5: the per-source select retires into the help style) the help
    style's while ``ask.panel_enabled``, else the launch default."""

    if requested is not None:
        return requested
    from learnloop.tutor.tutor_qa import ask_panel_enabled, help_style_answer_mode

    if ask_panel_enabled(vault):
        return help_style_answer_mode(vault.config.hints.help_style)
    return RD.READER_ANSWER_MODE_DEFAULT


@dataclass(frozen=True)
class ReaderAskCall:
    """One Reader Ask, gated and with its context built. ``reader.ask`` runs the three steps on the request;
    ``companion.ask`` runs the model call and the reply on a job thread, off the serial loop (one core)."""

    vault: Any
    repository: Any
    params: ReaderAskInput
    provider_name: str
    client: Any
    restricted: Any
    binding: Any
    lookup: Any
    tools_allowed: bool
    learner_state: Any
    destination: Any
    #: The request came from the phone: read on the request, since the context's origin is the request's.
    phone: bool


def prepare_reader_ask(ctx: SidecarContext, params: ReaderAskInput) -> ReaderAskCall:
    """Gate one Reader Ask and build its context, before any model call (refusals raise here)."""

    vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id,
                     span_ids=[params.span_id, *(params.selection_span_ids or [])], exchange_id=params.parent_exchange_id,
                     reading_span_keys=params.span_keys)
    ask_source_id = _source_id_for_extraction(repository, params.extraction_id)
    if ask_source_id is not None:
        _require_source_reader(repository, ask_source_id)
    # Mobile v2 V4: a phone's Ask on protected material, or during one of its checks on your
    # own (J8, the server's own state), is refused before any model call.
    from learnloop_sidecar import phone_reader as PR

    PR.refuse_if_withheld(ctx, vault, repository, params.extraction_id,
                          [params.span_id, *(params.selection_span_ids or [])])
    if ctx.request_origin is not None and PR.cold_check_open(ctx, vault, repository):
        raise SidecarError(PR.COLD_CHECK_CODE, PR.COLD_CHECK_MESSAGE)
    require_ai_ok(vault.root)  # the desktop's and the phone's Ask: nothing is sent or stored before the OK
    provider_name, runtime, client = ready_tutor_qa_provider(vault)
    if not runtime.ready or client is None:
        raise SidecarError(
            "provider_unavailable",
            f"{provider_label(provider_name)} is unavailable for reader Ask.",
            retryable=True,
        )
    from learnloop_sidecar.handlers import reader_tutor as RTU

    # RW1c: the question's restriction, derived on the server whatever the
    # retrieval switch (Codex re-review F2), and the tutor that looks things
    # up (None while the retrieval switch is off).
    restricted = RTU.restriction(vault, repository, params)
    # The workbench binding (its item, guards and accounting) is its own
    # value, whatever the retrieval switch (fix round 5, R1).
    binding = RTU.bound_ask(vault, repository, params, restricted)
    lookup = RTU.build_request(ctx, vault, repository, params, restricted, binding)
    # A question a workbench session binds to an item reads under
    # assisted_practice; its tools would read wider, so it writes none there.
    # During a cold administration -- the client's flag or the server's own
    # derivation -- every tool is refused (G48, Codex review F2).
    tools_allowed = not RTU.tools_refused(restricted)
    # Learner-blindness relax: the learner's state on the passage's learning
    # objects (None while reader_tutor.learner_state_enabled is off).
    learner_state = RTU.learner_state(vault, repository, params, restricted)
    # K6-4: the phone's predicate covers the whole request, not only the selection.
    destination = PR.destination_material(ctx, vault, repository)
    return ReaderAskCall(vault=vault, repository=repository, params=params, provider_name=provider_name,
                         client=client, restricted=restricted, binding=binding, lookup=lookup,
                         tools_allowed=tools_allowed, learner_state=learner_state, destination=destination,
                         phone=ctx.request_origin is not None)


def generate_reader_answer(call: ReaderAskCall, *, on_question_recorded: Any = None, goal_in_view: Any = None) -> dict:
    """The model call and the exchange it records (``reader_dialogue.ask``), its failures as sidecar errors."""
    vault, params, lookup, binding = call.vault, call.params, call.lookup, call.binding
    restricted, learner_state, destination = call.restricted, call.learner_state, call.destination
    try:
        return RD.ask(
            vault,
            call.repository,
            call.client,
            extraction_id=params.extraction_id,
            span_id=params.span_id,
            question_md=params.question,
            answer_mode=_reader_answer_mode(vault, params.answer_mode),
            target_key=params.target_key,
            revealed_surface_ids=params.revealed_surface_ids,
            selection_span_ids=params.selection_span_ids,
            selection_quote_md=params.selection_quote,
            parent_exchange_id=params.parent_exchange_id,
            selection_source_quote_md=params.selection_source_quote,
            cold_active=params.cold_active,
            cold_attempt_id=params.cold_attempt_id,
            # Slice 2 T6: a labelled nearest-LO suggestion for an unmapped span.
            learning_object_suggester=suggested_learning_objects,
            # Canonical sources S4: typed tool requests (the Reader spec renders them).
            # None during a cold administration: every tool is refused then (G2).
            tool_request_handler=_reader_tool_handler(vault) if call.tools_allowed else None,
            **({"reader_tutor": lookup} if lookup is not None else {}),
            **({"reader_binding": binding} if binding is not None else {}),
            # Stored with the question, so nothing rebuilt from it reads wider.
            **({"reader_caller": restricted.stored()} if restricted.stored() else {}),
            **({"learner_state": learner_state} if learner_state is not None else {}),
            **({"context_withheld": destination} if destination is not None else {}),
            **({"on_question_recorded": on_question_recorded} if on_question_recorded is not None else {}),
            **({"goal_in_view": goal_in_view} if goal_in_view is not None else {}),
        )
    except QuestionLimitReached as exc:
        raise SidecarError(
            "question_limit_reached",
            str(exc),
            details={"limit": exc.limit, "used": exc.used, "context": exc.context},
        ) from exc
    except (RD.ReaderDialogueError, TutorQAError) as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    except (CodexUnavailable, TimeoutError) as exc:
        raise SidecarError(
            "provider_unavailable",
            f"{provider_label(call.provider_name)} is unavailable for reader Ask.",
            retryable=True,
        ) from exc


def reader_ask_reply(ctx: SidecarContext, call: ReaderAskCall, result: dict[str, Any], *, live: Any = None) -> dict:
    """The Ask's reply (before ``versioned``). ``live`` false (a job whose context closed or switched vaults)
    wakes nothing of the context: the gap reading is queued in the question's vault, no prefetch is queued."""
    from learnloop_sidecar import phone_reader as PR
    from learnloop_sidecar.handlers import reader_tutor as RTU
    vault, repository, params, tools_allowed, restricted = call.vault, call.repository, call.params, call.tools_allowed, call.restricted
    awake = live is None or bool(live())
    if call.phone and not _phone_ask_history(
            vault, repository, params.extraction_id, [{"event_id": str(result["reader_answer_event_id"])}]):
        # Mobile v2 V4 landing (ruling R1): the answer as the Ask stored it (its citations, excerpt and what the
        # tutor retrieved, which the model chose) is judged as its history will judge it, before anything of it
        # is sent; one naming material withheld from the phone is not sent (the desktop still has it).
        raise SidecarError(PR.HELD_OUT_CODE, PR.ANSWER_WITHHELD_MESSAGE)
    response = {
        "event_id": result["event_id"],
        "reader_answer_event_id": result["reader_answer_event_id"],
    }
    if "parent_exchange_id" in result:
        # RW1a branches (absent with reader_inquiry off, so the wire is unchanged),
        # and the answering model for the reader report's per-route funnel.
        response["parent_exchange_id"] = result["parent_exchange_id"]
        response["model"] = result.get("model")
    response.update({
        "answer_md": result["answer_md"],
        "answer_mode": result["answer_mode"],
        "citations": result["citations"],
        "manifest": result["manifest"],
        "warmed_surface_ids": result["warmed_surface_ids"],
        "burned_surface_ids": result["burned_surface_ids"],
        "hint_equivalent": result["hint_equivalent"],
        "remaining": result["remaining"],
        # Learner-text gaps: a reader question is read for a named gap too.
        "learner_gap": queue_tutor_question_gap(
            ctx, vault, repository, result["event_id"], result.get("learner_gap"), wake=awake,
        ),
    })
    if result.get("suggested_learning_objects"):
        # Slice 2 T6: labelled nearest-LO suggestions, shown in the Ask overlay
        # (absent when there are none, so the kill switch changes nothing).
        response["suggested_learning_objects"] = result["suggested_learning_objects"]
    # Canonical sources S0 (§6.1): the reader context gets the same practice
    # request; the Reader spec renders it (absent when the offer is off).
    from learnloop_sidecar.handlers.tutor_qa import tutor_practice_request

    # RW1c on (either switch): nothing is offered when the tools are refused,
    # since the Reader runs a practice request's lookup as the answer lands
    # (G59); both off, the wire is the base's.
    practice_request = tutor_practice_request(vault, repository, result["event_id"]) \
        if tools_allowed or (params.cold_active and not restricted.active) else None
    if result.get("tool_requests"):
        response["tool_requests"] = result["tool_requests"]
        if any(entry.get("tool") == "find_practice" for entry in result["tool_requests"]):
            practice_request = None
    if "tutor" in result:
        # RW1c: the answer's modes (absent while reader_tutor.retrieval_enabled is off).
        response["tutor"] = result["tutor"]
        RTU.record_excerpt_exposure(vault, repository, result)
    # No buttons at all during a cold administration (nothing is offered then).
    cold = restricted.cold
    offers = None if cold else RTU.offers(vault, repository, result, extraction_id=params.extraction_id)
    if offers is not None:
        # RW1c: the Reader's own buttons; and, without the sources service, a
        # plain "Practice this" on the learner's question (§4.6).
        if practice_request is None and tools_allowed:
            practice_request = RTU.fallback_practice_request(vault, params.question, result["event_id"])
        response["tutor_offers"] = offers
    if practice_request is not None:
        response["practice_request"] = practice_request
    if not cold and awake:
        # RW5d P5 (spec §10b.2): the answer's explorable offers may be built
        # ahead of the press, quietly (nothing happens with prefetch off).
        from learnloop_sidecar.prefetch_runtime import notify_offer

        notify_offer(ctx, "tutor", result["event_id"])
    return response


@method("reader.ask", ReaderAskInput)
def reader_ask(ctx: SidecarContext, params: ReaderAskInput) -> dict[str, Any]:
    call = prepare_reader_ask(ctx, params)
    return versioned(reader_ask_reply(ctx, call, generate_reader_answer(call)))


def _reader_tool_handler(vault: Any) -> Any:
    from learnloop.instructional.tools import tutor_request_handler

    return tutor_request_handler(vault)


class ReaderAskHistoryInput(ParamsModel):
    extraction_id: str


@method("reader.ask_history", ReaderAskHistoryInput)
def reader_ask_history(ctx: SidecarContext, params: ReaderAskHistoryInput) -> dict[str, Any]:
    """List the durable, completed Ask exchanges for the open source."""

    vault, repository = _require_reader(ctx)
    source_id = _source_id_for_extraction(repository, params.extraction_id)
    if source_id is not None:
        _require_source_reader(repository, source_id)
    from learnloop_sidecar.handlers import reader_tutor as RTU

    exchanges = RD.ask_history(
        repository, extraction_id=params.extraction_id, branches=RD.inquiry_enabled(vault),
        # RW1c's presentation fields only while the contract enables RW1c
        # (either switch); both off, the projection is the base's (fix round 5, R4).
        **({"tutor_views": True} if RTU.retrieval_enabled(vault) or RTU.offers_enabled(vault) else {}),
    )
    if ctx.request_origin is not None:
        # Mobile v2 V4: no exchange grounded on protected material reaches the phone: its anchor, every span
        # its selection named (whose quote it carries), every citation, the tutor's excerpt and what it
        # retrieved (Codex review F4), each read in the reading it names. Judged on the stored event, before
        # the projection above dropped anything under a presentation switch (landing ruling R1); only an
        # exchange that passes is sent, as projected.
        exchanges = _phone_ask_history(vault, repository, params.extraction_id, exchanges)
    return versioned({"exchanges": exchanges})


def _phone_ask_history(vault: Any, repository: Any, extraction_id: str,
                       exchanges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from learnloop_sidecar import phone_reader as PR

    # One judgment for the fresh answer, the history and a completed job read again (K6-5).
    return PR.sendable_exchanges(vault, repository, extraction_id, exchanges)


class ReaderSetAnswerModeInput(ParamsModel):
    extraction_id: str
    span_id: str
    answer_mode: str
    #: Reader follow-ups Nov 1: the passages as ``extraction:span`` keys, formed where
    #: they were taken; each must name this request's reading (None: not sent).
    span_keys: list[str] | None = Field(default=None, max_length=8)


@method("reader.set_answer_mode", ReaderSetAnswerModeInput)
def reader_set_answer_mode(ctx: SidecarContext, params: ReaderSetAnswerModeInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, span_ids=[params.span_id],
                     reading_span_keys=params.span_keys)
    try:
        event_id = RD.set_answer_mode(
            repository,
            extraction_id=params.extraction_id,
            span_id=params.span_id,
            answer_mode=params.answer_mode,
        )
    except RD.ReaderDialogueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"event_id": event_id, "answer_mode": params.answer_mode})


# ---------------------------------------------------------------------------
# reader.present_question / submit / skip (AI -> learner, owner-placed)
# ---------------------------------------------------------------------------

class ReaderPresentQuestionInput(ParamsModel):
    practice_item_id: str
    reading_phase: str
    goal_id: str | None = None
    target_contract_version_id: str | None = None


@method("reader.present_question", ReaderPresentQuestionInput)
def reader_present_question(ctx: SidecarContext, params: ReaderPresentQuestionInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    item = vault.practice_items.get(params.practice_item_id)
    if item is None:
        raise SidecarError("validation_error", f"Practice item {params.practice_item_id} not found.")
    try:
        result = RD.administer_reading_question(
            vault,
            repository,
            item,
            reading_phase=params.reading_phase,
            goal_id=params.goal_id,
            target_contract_version_id=params.target_contract_version_id,
        )
    except RD.ReaderDialogueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderSubmitQuestionInput(ParamsModel):
    administration_id: str
    response: str | None = None
    target_key: str | None = None
    outcome_class: str = "unknown"


@method("reader.submit_question", ReaderSubmitQuestionInput)
def reader_submit_question(ctx: SidecarContext, params: ReaderSubmitQuestionInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    event_id = RD.submit_reading_question(
        repository,
        administration_id=params.administration_id,
        response_md=params.response,
        target_key=params.target_key,
        outcome_class=params.outcome_class,
    )
    return versioned({"event_id": event_id})


class ReaderSkipQuestionInput(ParamsModel):
    administration_id: str


@method("reader.skip_question", ReaderSkipQuestionInput)
def reader_skip_question(ctx: SidecarContext, params: ReaderSkipQuestionInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    event_id = RD.skip_reading_question(repository, administration_id=params.administration_id)
    return versioned({"event_id": event_id, "signal": "interaction_policy"})


# ---------------------------------------------------------------------------
# reader.choose_disposition (four dispositions)
# ---------------------------------------------------------------------------

class ReaderChooseDispositionInput(ParamsModel):
    disposition: str
    subject_id: str
    subject_type: str = "reader_span"
    commitment_target: dict[str, Any] | None = None
    goal_id: str | None = None
    client_idempotency_key: str | None = None


@method("reader.choose_disposition", ReaderChooseDispositionInput)
def reader_choose_disposition(ctx: SidecarContext, params: ReaderChooseDispositionInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    try:
        result = RD.choose_disposition(
            vault,
            repository,
            disposition=params.disposition,
            subject_id=params.subject_id,
            subject_type=params.subject_type,
            commitment_target=params.commitment_target,
            goal_id=params.goal_id,
            client_idempotency_key=params.client_idempotency_key,
        )
    except RD.ReaderDialogueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


# ---------------------------------------------------------------------------
# reader.restore_source
# ---------------------------------------------------------------------------

class ReaderRestoreSourceInput(ParamsModel):
    extraction_id: str
    span_id: str
    cold_surface_id: str | None = None
    cold_administration_id: str | None = None


@method("reader.restore_source", ReaderRestoreSourceInput)
def reader_restore_source(ctx: SidecarContext, params: ReaderRestoreSourceInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    try:
        result = RD.restore_source(
            repository,
            extraction_id=params.extraction_id,
            span_id=params.span_id,
            cold_surface_id=params.cold_surface_id,
            cold_administration_id=params.cold_administration_id,
            exposure_fields=exposure.fields(vault.config, repository, context="other"),
        )
    except RD.ReaderDialogueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


# ---------------------------------------------------------------------------
# reader.routing_prior (read-only projection) + reader.prompt_contract (review)
# ---------------------------------------------------------------------------

class ReaderRoutingPriorInput(ParamsModel):
    target_key: str
    cold_observation_at: str | None = None


@method("reader.routing_prior", ReaderRoutingPriorInput)
def reader_routing_prior(ctx: SidecarContext, params: ReaderRoutingPriorInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    projection = RD.routing_prior_projection_v1(
        repository,
        target_key=params.target_key,
        cold_observation_at=params.cold_observation_at,
    )
    return versioned(projection)


@method("reader.prompt_contract")
def reader_prompt_contract(ctx: SidecarContext, _params: ParamsModel) -> dict[str, Any]:
    vault, _repository = ctx.require_vault()
    inquiry = RD.inquiry_enabled(vault)
    from learnloop_sidecar.handlers.reader_tutor import learner_state_enabled

    # Learner-blindness relax: the contract names the learner state while its switch is on.
    contract = RD.reader_prompt_contract(branches=inquiry, learner_state=learner_state_enabled(vault))
    contract["reader_enabled"] = RD.reader_enabled(vault)
    if inquiry:
        # RW1a's switch, read by the Reader (absent when off: the wire is unchanged).
        contract["inquiry_enabled"] = True
    # RW1b's intent box and active reading (each absent while its switch is off).
    from learnloop_sidecar.handlers.reader_intent import prompt_contract_fields

    contract.update(prompt_contract_fields(vault))
    # RW4a's library answer (absent while its switches are off).
    from learnloop_sidecar.handlers.library_ask import prompt_contract_fields as library_ask_fields

    contract.update(library_ask_fields(vault))
    # RW1c's tutor that looks things up (absent while both its switches are off).
    from learnloop_sidecar.handlers.reader_tutor import prompt_contract_fields as reader_tutor_fields

    contract.update(reader_tutor_fields(vault))

    # RW4b's exercises from my sources (absent while its switch is off).
    from learnloop_sidecar.handlers.library_exercises import prompt_contract_fields as library_exercise_fields

    contract.update(library_exercise_fields(vault))

    # RW4d's kept comparisons (absent while reader_compare.keep_enabled is off).
    from learnloop_sidecar.handlers.kept_comparisons import prompt_contract_fields as kept_comparison_fields

    contract.update(kept_comparison_fields(vault))

    # RW7a's reading paths in the Guide (absent while reading_paths.enabled is off).
    from learnloop_sidecar.handlers.reading_paths import prompt_contract_fields as reading_path_fields

    contract.update(reading_path_fields(vault))
    # RW5a's explorable figures (absent while figures.enabled is off).
    from learnloop_sidecar.handlers.figures import prompt_contract_fields as figure_fields

    contract.update(figure_fields(vault))
    # CA5a's find this section in my other books (absent while
    # reader.correspondence.enabled or curriculum.enabled is off).
    from learnloop_sidecar.handlers.correspondents import prompt_contract_fields as correspondence_fields

    contract.update(correspondence_fields(vault))
    # CA6's side by side (absent while reader.side_by_side.enabled or
    # curriculum.enabled is off).
    from learnloop_sidecar.handlers.side_by_side import prompt_contract_fields as side_by_side_fields

    contract.update(side_by_side_fields(vault))
    # Curriculum C2's notes (absent while notes.enabled is off; C2b: in every vault).
    from learnloop_sidecar.handlers.notes import prompt_contract_fields as notes_fields

    contract.update(notes_fields(vault))
    return versioned(contract)


# ---------------------------------------------------------------------------
# P3 slice 1: render views + crosswalk, block health + crop fallback,
# annotations, and the local-first capture/outbox spine (spec §3-5, §8).
# The Python sidecar owns all anchoring/persistence; TS ships raw display
# selection only (design §A.2). Every P3 reader method gates on reader_enabled
# for parity with the P2 dialogue; local capture never waits for a model job.
# ---------------------------------------------------------------------------

from learnloop.reader import annotations as ANN  # noqa: E402
from learnloop.content.sources import block_health as BH  # noqa: E402
from learnloop.reader import reader_capture as RC  # noqa: E402
from learnloop.reader import source_render_views as RV  # noqa: E402
from learnloop.reader import span_view as SV  # noqa: E402
from learnloop.content.sources.source_outline import resolve_extraction_id  # noqa: E402


class ReaderRenderViewInput(ParamsModel):
    # Accepts an extraction id, a revision id, or a source-artifact id — resolved
    # through ``resolve_extraction_id`` so the library can open a source directly.
    extraction_id: str
    revision_id: str | None = None
    #: Mobile v2 §3.2 (stage V4): only one range's blocks, in the same shape: a guide
    #: section (``reader.guide_plan``'s ``sections[].id``), or the blocks from one span to
    #: another in reading order (either end may be left open). Absent, the reply is
    #: today's, byte for byte.
    section_id: str | None = None
    from_span_id: str | None = None
    to_span_id: str | None = None

    @model_validator(mode="after")
    def _one_range(self) -> "ReaderRenderViewInput":
        if self.section_id is not None and (self.from_span_id is not None or self.to_span_id is not None):
            raise ValueError("Give sectionId, or fromSpanId/toSpanId, not both.")
        return self

    def ranged(self) -> bool:
        return self.section_id is not None or self.from_span_id is not None or self.to_span_id is not None


def _range_blocks(repository: Any, extraction_id: str, blocks: list[dict[str, Any]],
                  params: ReaderRenderViewInput) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Mobile v2 §3.2: the blocks of one range, in reading order, and what the range was."""

    first, last = params.from_span_id, params.to_span_id
    if params.section_id is not None:
        from learnloop.section_map import extraction_sections

        ir = repository.load_document_ir(extraction_id)
        rows = extraction_sections(ir)[0] if ir is not None else []
        section = next((row for row in rows if row["id"] == params.section_id), None)
        if section is None:
            raise SidecarError("validation_error", "That section is not in this reading.",
                               details={"field": "sectionId"})
        first, last = section["start_span_id"], section["end_span_id"]
    order = [block.get("span_id") for block in blocks]
    start = 0
    end = len(blocks) - 1
    if first is not None:
        if first not in order:
            raise SidecarError("validation_error", "That passage is not in this reading.",
                               details={"field": "fromSpanId" if params.section_id is None else "sectionId"})
        start = order.index(first)
    if last is not None:
        if last not in order:
            raise SidecarError("validation_error", "That passage is not in this reading.",
                               details={"field": "toSpanId" if params.section_id is None else "sectionId"})
        end = order.index(last)
    chosen = blocks[start:end + 1] if end >= start else []
    return chosen, {
        "section_id": params.section_id,
        "from_span_id": chosen[0].get("span_id") if chosen else first,
        "to_span_id": chosen[-1].get("span_id") if chosen else last,
        "block_count": len(blocks),
    }


@method("reader.render_view", ReaderRenderViewInput)
def reader_render_view(ctx: SidecarContext, params: ReaderRenderViewInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    resolved = resolve_extraction_id(repository, params.extraction_id)
    if resolved is None:
        raise SidecarError(
            "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
        )
    source_id = _source_id_for_extraction(repository, resolved)
    if source_id is not None:
        _require_source_reader(repository, source_id)
    if ctx.request_origin is not None:
        # Mobile v2 V4: nothing of a reading exam material covers whole reaches the phone
        # (refused before a render view is made for it).
        from learnloop_sidecar import phone_reader as PR

        whole = PR.phone_withheld(vault, repository, resolved)
        if whole.whole:
            raise SidecarError(PR.HELD_OUT_CODE, whole.message or "This reading is held out.")
    try:
        view = RV.resolve_or_create_render_view(
            repository,
            extraction_id=resolved,
            revision_id=params.revision_id if resolved == params.extraction_id else None,
        )
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    # Opening a source is the natural moment to resume draining any synthesis
    # requests left queued by a previous session (spec §6.4).
    ctx.ingest_jobs.kick_reader_drain()
    payload = RV.render_payload(repository, view["id"])
    # Re-read safety: the readings whose spans have aliases into this one, so
    # the Reader knows a saved place from before a re-read needs translating
    # (``reader.saved_place``) while one saved on this reading is used as is.
    payload["aliased_from"] = repository.span_reanchor_origins(resolved)
    # The book's other readings, whether or not aliases were recorded (Codex
    # review F5): a bare saved span id is this reading's only when there are
    # none.
    from learnloop.content.sources.span_aliases import other_readings

    payload["other_readings"] = other_readings(repository, resolved)
    every_span = [block.get("span_id") for block in payload.get("blocks") or []]
    if params.ranged():
        payload["blocks"], payload["range"] = _range_blocks(repository, resolved, payload.get("blocks") or [], params)
    # reader-pdf-selection: what the model actions must not touch here, so a
    # selection on held-out material offers none (exam_material decides).
    payload["protection"] = RG.reading_protection(
        vault, repository, resolved, [block.get("span_id") for block in payload.get("blocks") or []]
    )
    if ctx.request_origin is not None:
        # Mobile v2 V4: a withheld passage's text never reaches the phone, and its
        # protection names every passage withheld here (a superset of the desktop's).
        from learnloop_sidecar import phone_reader as PR

        # The protection is the whole reading's, whatever the range: one value per reading, which the phone
        # keeps beside what it cached of it and compares at every load, so a new mark drops that cache.
        phone = PR.phone_withheld(vault, repository, resolved, every_span)
        if phone.whole:  # marked between the check above and here
            raise SidecarError(PR.HELD_OUT_CODE, phone.message or "This reading is held out.")
        payload["blocks"] = PR.redact_blocks(payload.get("blocks") or [], phone)
        payload["protection"] = phone.as_protection(
            RG.reading_protection(vault, repository, resolved, every_span) if params.ranged() else payload["protection"])
        # The phone has no PDF.js (D4): each block names its page (zero-based, as the page endpoint
        # takes it), so *View the page* asks the host for that page's image.
        ir = repository.load_document_ir(resolved)
        pages = {block.span_id: block.page for block in ir.blocks} if ir is not None else {}
        payload["blocks"] = [{**block, "page": pages.get(block.get("span_id"))} for block in payload["blocks"]]
    # The source's own TeX macros, for the renderers (desktop and phone): the extraction keeps the formulas
    # but not the page's definitions, so without them ``\vvec`` shows as a red raw command. Read from the
    # stored original, beside the view: the stored blocks and the view's hash stay as they were. Absent when the
    # source defines none, so every other reading's reply is byte for byte what it was.
    from learnloop.reader.source_macros import extraction_math_macros

    macros = extraction_math_macros(vault, repository, resolved)
    if macros:
        payload["math_macros"] = macros
    return versioned(payload)


class ReaderSavedPlaceInput(ParamsModel):
    source_id: str
    span_id: str
    # The reading the place was saved on; None for a place saved before the
    # Reader recorded it (a bare span id).
    extraction_id: str | None = None
    # The reading the Reader has open, which the place is translated onto
    # (Codex re-review F10: another reading may complete after it opened);
    # None: the book's current reading.
    to_extraction_id: str | None = None


@method("reader.saved_place", ReaderSavedPlaceInput)
def reader_saved_place(ctx: SidecarContext, params: ReaderSavedPlaceInput) -> dict[str, Any]:
    """Where a saved reading place lands on the reading the Reader has open
    (``to_extraction_id``; the book's current reading when not given).

    Re-read safety (2026-10-14): a place saved on another reading is
    translated through the one alias authority (``span_aliases``): ``current``
    is the same text, ``needs_reanchor`` the same place with changed text (the
    Reader says the place is approximate), ``stale`` no place (the Reader
    falls back to the reading history). A bare span id saved before places
    recorded their reading is read on the reading it can only have been saved
    on (``span_aliases.legacy_place_origin``); when that is unknown (a re-read
    made before aliases were recorded, one that matched nothing, more than one
    earlier reading) it is ``stale``: never declared a place on the current
    reading (Codex review F5). The answer names the reading it lands on, and
    a Reader applies it only to that reading (Codex re-review F10)."""

    from learnloop.content.sources.span_aliases import STATUS_STALE, legacy_place_origin, resolve_span

    _vault, repository = _require_reader(ctx)
    if params.to_extraction_id:
        current = str(params.to_extraction_id)
        if repository.get_extraction_run(current) is None:
            raise SidecarError("extraction_not_found", f"No extraction {current!r}.")
        if _source_id_for_extraction(repository, current) != params.source_id:
            raise SidecarError("validation_error", "That reading is of another book.")
    else:
        current = resolve_extraction_id(repository, params.source_id)
    if current is None:
        raise SidecarError("extraction_not_found", f"No extraction resolves for {params.source_id!r}.")
    origin = params.extraction_id
    if not origin:
        origin = legacy_place_origin(repository, current)
        if origin is None:
            return versioned({
                "source_id": params.source_id, "from_extraction_id": None, "from_span_id": params.span_id,
                "extraction_id": current, "span_id": None, "status": STATUS_STALE, "match_kind": None,
                "reason": "unknown_reading",
            })
    elif _source_id_for_extraction(repository, origin) != _source_id_for_extraction(repository, current):
        raise SidecarError("validation_error", "That place was saved on another book.")
    resolution = resolve_span(repository, origin, params.span_id, current)
    return versioned({"source_id": params.source_id, **resolution.as_dict()})


class ReaderGuidePlanInput(ParamsModel):
    # Accepts the same extraction/revision/source identifiers as render_view.
    extraction_id: str


@method("reader.guide_plan", ReaderGuidePlanInput)
def reader_guide_plan(ctx: SidecarContext, params: ReaderGuidePlanInput) -> dict[str, Any]:
    """Return optional section-break checks and a personalized second pass.

    Questions come only from reviewed TaskBlueprint placements. Learner state
    ranks restorative passages and supplies plain-language context locally; no
    posterior values enter an AI prompt or the response. A question is not
    administered until the learner elects to answer it.
    """

    vault, repository = _require_reader(ctx)
    resolved = resolve_extraction_id(repository, params.extraction_id)
    if resolved is None:
        raise SidecarError(
            "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
        )
    source_id = _source_id_for_extraction(repository, resolved)
    if source_id is not None:
        _require_source_reader(repository, source_id)
    if ctx.request_origin is not None:
        # Mobile v2 V4: nothing of a reading exam material covers whole reaches the phone.
        from learnloop_sidecar import phone_reader as PR

        whole = PR.phone_withheld(vault, repository, resolved)
        if whole.whole:
            raise SidecarError(PR.HELD_OUT_CODE, whole.message or "This reading is held out.")
    try:
        plan = RG.build_guide_plan(vault, repository, extraction_id=resolved)
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    # Only when there is one: a plan with no failed check keeps its bytes (the stage pins of the plan hold them).
    failed_checks = _failed_section_checks(repository, resolved, plan["sections"])
    if failed_checks:
        plan["check_failed_section_ids"] = failed_checks
    # Reader workbench RW3a: the plan's own misunderstanding passages as margin
    # cues, within the learner's choices. Switched off, the plan is unchanged.
    if RCU.cues_enabled(vault):
        from learnloop.source_retrieval import passage_cues as PC

        if PC.discovery_enabled(vault):
            # Reader workbench RW3b: the discovered cues merged with the
            # Guide's (value order, holdout, budget); kept for the taps and
            # impressions of this reading. Off, the cues are RW3a's.
            from learnloop_sidecar.handlers.reader_cue_discovery import remember

            plan["cues"] = PC.merged_cues(vault, repository, extraction_id=resolved, plan=plan)
            remember(ctx, resolved, plan["cues"], vault=vault, repository=repository)
        else:
            plan["cues"] = RCU.guide_cues(vault, repository, extraction_id=resolved, plan=plan)
    if ctx.request_origin is not None:
        plan = _phone_guide_plan(vault, repository, resolved, plan)
    return versioned(plan)


def _failed_section_checks(repository: Any, extraction_id: str, sections: list[dict[str, Any]]) -> list[str]:
    """The sections with no question whose newest quick-check job failed. Without this the Reader, which polls the
    plan while a check is written, read a failed job as still writing until its poll gave up, and after a reopen as
    nothing; a newer job for the section (Try again) replaces the failure."""

    newest: dict[str, str] = {}
    for job in repository.ingest_jobs_by_payload("reader_quick_check", "extraction_id", extraction_id):
        section_id = (job.get("payload") or {}).get("section_id")
        # Passage and selection checks carry no section; only the newest job of a section counts.
        if section_id and section_id not in newest:
            newest[str(section_id)] = str(job.get("status") or "")
    return [
        str(section["id"]) for section in sections
        if not section.get("question") and newest.get(str(section["id"])) == "failed"
    ]


def _phone_guide_plan(vault: Any, repository: Any, extraction_id: str, plan: dict[str, Any]) -> dict[str, Any]:
    """Mobile v2 V4: the guide plan as a phone gets it. No quote, question or cue of a
    passage exam material covers reaches the phone; the sections and their span ids stay,
    so its section list, progress and place line up with the desktop's."""

    from learnloop_sidecar import phone_reader as PR

    def spans_of(entry: Any) -> list[str]:
        if not isinstance(entry, dict):
            return []
        found = [str(entry["span_id"])] if entry.get("span_id") else []
        found += [str(span) for span in entry.get("span_ids") or [] if span]
        return found

    sections = plan.get("sections") or []
    every = [span for section in sections for span in section.get("span_ids") or []]
    # Landing ruling R1: a question is judged on what it is stored with (an authored check's anchors as well as
    # the spans it cites; a placed item's own source), not only on what the plan projects of it.
    stored = [_stored_question_places(vault, repository, extraction_id, section.get("question"))
              for section in sections]
    by_reading: dict[str, set[str]] = {extraction_id: set(every)}
    for places in stored:
        for reading, span in (places or (set(), set()))[0]:
            by_reading.setdefault(reading, set()).add(span)
        for reading in (places or (set(), set()))[1]:
            by_reading.setdefault(reading, set())
    readings = {reading: PR.phone_withheld(vault, repository, reading, sorted(spans))
                for reading, spans in by_reading.items()}
    withheld = readings[extraction_id]

    def question_withheld(section: dict[str, Any], places: Any) -> bool:
        question = section.get("question")
        if question is None:
            return False
        if places is None:  # its stored row or item can't be read (fail closed)
            return True
        keys, whole = places
        return (withheld.any(spans_of(question) or section.get("span_ids") or [])
                or any(readings[reading].covers(span) for reading, span in keys)
                or any(readings[reading].whole for reading in whole))

    dropped = [question_withheld(section, places) for section, places in zip(sections, stored, strict=True)]
    if not withheld.spans and not any(dropped):
        return plan
    out = dict(plan)
    out["sections"] = []
    for number, (section, drop) in enumerate(zip(sections, dropped, strict=True), start=1):
        section = dict(section)
        if withheld.any(section.get("span_ids") or []):
            # The label is the section's heading, which is its first block: text the phone is not sent.
            section["label"] = f"Section {number}"
        section["suggested_passages"] = [passage for passage in section.get("suggested_passages") or []
                                         if not withheld.any(spans_of(passage))]
        if drop:
            section["question"] = None
        out["sections"].append(section)
    if isinstance(out.get("cues"), list):
        out["cues"] = [cue for cue in out["cues"] if not withheld.any(spans_of(cue))]
    return out


def _stored_question_places(vault: Any, repository: Any, extraction_id: str,
                            question: Any) -> tuple[set[tuple[str, str]], set[str]] | None:
    """Every ``(reading, span)`` and whole reading a guide question is stored with, or None when it can't be
    read: an authored check's row (its anchors and its cited spans, as the dose offer judges them), or a placed
    question's practice item (its canonical exercise and source refs)."""

    import json as _json

    from learnloop.content.sources.exam_material import item_source_keys, reference_keys

    if not isinstance(question, dict):
        return set(), set()
    if question.get("authored_question_id"):
        row = repository.get_reader_authored_question(str(question["authored_question_id"]))
        if row is None:
            return None
        spans: list[str] = []
        for column in ("anchor_span_ids_json", "span_ids_json"):
            try:
                spans += [str(span) for span in _json.loads(row.get(column) or "[]") if span]
            except (TypeError, ValueError):
                return None
        return reference_keys({"extraction_id": str(row.get("extraction_id") or extraction_id), "span_ids": spans})
    if question.get("practice_item_id"):
        item = vault.practice_items.get(str(question["practice_item_id"]))
        return item_source_keys(item) if item is not None else None
    return set(), set()


class ReaderBlockHealthInput(ParamsModel):
    extraction_id: str
    span_id: str


@method("reader.block_health", ReaderBlockHealthInput)
def reader_block_health(ctx: SidecarContext, params: ReaderBlockHealthInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    row = repository.block_health(params.extraction_id, params.span_id)
    if row is None:
        ir = repository.load_document_ir(params.extraction_id)
        block = ir.block_by_span(params.span_id) if ir is not None else None
        if block is None:
            raise SidecarError("validation_error", "unknown block")
        page_health = None
        if block.page is not None and ir is not None:
            page_health = next((p for p in ir.health.pages if p.page == block.page), None)
        computed = BH.analyze_block_health(block, page_health)
        repository.upsert_block_health({**computed, "extraction_id": params.extraction_id})
        row = repository.block_health(params.extraction_id, params.span_id)
    return versioned(dict(row or {}))


class ReaderBlockRegionInput(ParamsModel):
    extraction_id: str
    span_id: str | None = None
    #: Reader CA1 (ux_reader_compare_ask_v1 §12.4): the multi-block form, a
    #: problem's own blocks, one crop per page in reading order and never a
    #: neighbouring block (``learnloop.reader.as_printed.printed_crops``).
    span_ids: list[str] | None = Field(default=None, min_length=1, max_length=64)
    #: The multi-block form only: ``False`` answers whether (and where) a crop
    #: can be made without drawing it (a host's cheap first read, Codex review F3).
    render: bool = True
    #: The multi-block form only: a learner-drawn sub-box of one block
    #: (``ReaderSelection.region``: span, page, box), the crop shown for it (§12.4).
    region: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _one_form(self) -> "ReaderBlockRegionInput":
        if (self.span_id is None) == (self.span_ids is None):
            raise ValueError("Give spanId (one block) or spanIds (a problem's blocks), not both.")
        if self.span_ids is None and ("render" in self.model_fields_set or self.region is not None):
            raise ValueError("render and region belong to the multi-block form (spanIds).")
        return self


@method("reader.block_original_region", ReaderBlockRegionInput)
def reader_block_original_region(ctx: SidecarContext, params: ReaderBlockRegionInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    if params.span_ids is not None:
        from learnloop.reader.as_printed import printed_crops, region_for

        if not bool(vault.config.practice.as_printed.enabled):
            # Reader CA1's kill switch (F3): the multi-block form is CA1's; off,
            # it crops nothing and every host shows no *as printed*.
            return versioned({"extraction_id": params.extraction_id, "span_ids": list(params.span_ids),
                              "status": "disabled", "crops": [], "skipped_span_ids": []})
        regions = region_for(params.region, params.span_ids)
        printed = printed_crops(repository, extraction_id=params.extraction_id, span_ids=params.span_ids,
                                render=params.render, regions=regions)
        return versioned({"extraction_id": params.extraction_id, "span_ids": list(params.span_ids), **printed})
    return versioned(SV.build_block_region(repository, params.extraction_id, params.span_id))


class ReaderPdfViewInput(ParamsModel):
    # Same resolution rules as reader.render_view: extraction, revision, or
    # source-artifact id.
    extraction_id: str


@method("reader.pdf_view", ReaderPdfViewInput)
def reader_pdf_view(ctx: SidecarContext, params: ReaderPdfViewInput) -> dict[str, Any]:
    """Tier-2 embedded PDF reader manifest: whether the revision's original PDF
    is available in the vault's content-addressed store (backfilling it from a
    still-present local original on demand), the store file name the llpdf://
    protocol serves, and per-block page/bbox geometry (PDF points, origin
    top-left) for highlight overlay + selection→span hit-testing."""

    from learnloop.ingest.originals import backfill_original, is_pdf_file, stored_original_path

    vault, repository = _require_reader(ctx)
    resolved = resolve_extraction_id(repository, params.extraction_id)
    run = repository.get_extraction_run(resolved) if resolved is not None else None
    # UX Phase 1 (§6.3): a book added a moment ago has its original stored but
    # no finished extraction yet. The Reader shows the original PDF at once,
    # with no block geometry, and says it is still being prepared.
    preparing = run is None or run.get("status") != "completed"
    if preparing:
        revision = _revision_for_ref(repository, params.extraction_id, run)
        if revision is None:
            raise SidecarError(
                "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
            )
        source_id = revision["source_id"]
    else:
        source_id = _source_id_for_extraction(repository, resolved)
        revision = repository.get_source_revision(run.get("revision_id")) if run.get("revision_id") else None
    if source_id is not None:
        _require_source_reader(repository, source_id)
    digest = (revision or {}).get("asset_hash")
    stored = stored_original_path(vault.root, digest)
    if stored is None and digest:
        _status, stored = backfill_original(
            vault.root, digest=digest, original_uri=(revision or {}).get("original_uri")
        )
    available = stored is not None and is_pdf_file(stored)
    blocks: list[dict[str, Any]] = []
    # Every passage's page, geometry or not (UX Phase 1 usability round 1, U2):
    # a text-only (pypdf) extraction has no boxes to paint, but the Reader
    # still needs the page to jump to a section, follow the reading position
    # through the original and resume it.
    page_spans: list[dict[str, Any]] = []
    ir = repository.load_document_ir(resolved) if available and not preparing else None
    if available and not preparing:
        for block in sorted(ir.blocks, key=lambda b: b.ordinal) if ir is not None else []:
            if block.page is not None:
                page_spans.append({"span_id": block.span_id, "page": block.page})
            if block.page is None or not block.bbox:
                continue
            blocks.append(
                {
                    "span_id": block.span_id,
                    "page": block.page,
                    "bbox": list(block.bbox),
                    "block_type": block.block_type,
                    # Extraction text rides along so block-snapped selections can
                    # send the source-owned text as the quote — glyph text off the
                    # pdf.js layer diverges from extraction text (dropped/LaTeX
                    # math) and can never anchor exactly.
                    "text": block.text,
                }
            )
    # reader-pdf-selection: the held-out passages (or the whole reading, rule 4)
    # a selection on the original offers no model action on. With no original
    # stored the span ids come from a narrow query, not a long book's whole IR.
    protection = None
    if not preparing:
        span_ids = ([block.span_id for block in ir.blocks] if ir is not None
                    else list(repository.block_content_hashes(resolved)))
        protection = RG.reading_protection(vault, repository, resolved, span_ids)
    return versioned(
        {
            "available": available,
            "preparing": preparing,
            "file_name": stored.name if available and stored is not None else None,
            "extraction_id": None if preparing else resolved,
            "source_id": source_id,
            "revision_id": (revision or {}).get("id"),
            "blocks": blocks,
            "page_spans": page_spans,
            "protection": protection,
        }
    )


def _revision_for_ref(repository, ref: str, run: dict[str, Any] | None) -> dict[str, Any] | None:
    """The revision behind an extraction / revision / source reference, for a
    source that has no finished extraction yet."""

    if run is not None and run.get("revision_id"):
        return repository.get_source_revision(run["revision_id"])
    revision = repository.get_source_revision(ref)
    if revision is not None:
        return revision
    artifact = repository.get_source_artifact(ref)
    if artifact is None:
        return None
    revision_id = artifact.get("current_revision_id")
    if revision_id is None:
        revisions = repository.source_revisions_for(ref)
        revision_id = revisions[-1]["id"] if revisions else None
    return repository.get_source_revision(revision_id) if revision_id else None


class ReaderTranslateSelectionInput(ParamsModel):
    extraction_id: str
    raw_selection: dict[str, Any]
    render_view_id: str | None = None


@method("reader.translate_selection", ReaderTranslateSelectionInput)
def reader_translate_selection(ctx: SidecarContext, params: ReaderTranslateSelectionInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    return versioned(
        ANN.translate_selection(
            repository, extraction_id=params.extraction_id,
            raw_selection=params.raw_selection, render_view_id=params.render_view_id,
        )
    )


class ReaderCaptureInput(ParamsModel):
    source_id: str
    revision_id: str
    extraction_id: str
    action: str
    client_idempotency_key: str
    raw_selection: dict[str, Any] | None = None
    render_view_id: str | None = None
    learner_text: str = ""
    what_i_think_is_going_on: str | None = None
    session_id: str | None = None


@method("reader.capture", ReaderCaptureInput)
def reader_capture(ctx: SidecarContext, params: ReaderCaptureInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, raw_selection=params.raw_selection,
                     source_id=params.source_id, revision_id=params.revision_id, render_view_id=params.render_view_id)
    if ctx.request_origin is not None:
        # Mobile v2 V4: a phone's Save names no protected passage (it was never sent its text).
        from learnloop_sidecar.phone_reader import refuse_if_withheld

        selection = params.raw_selection or {}
        nodes = [selection, *(node for node in selection.get("nodes") or [] if isinstance(node, dict))]
        refuse_if_withheld(ctx, _vault, repository, params.extraction_id,
                           [node.get("span_id") or node.get("spanId") for node in nodes])
    # A highlight or margin note on exam or held-out material is stored (the learner marking their own reading): a
    # plain capture queues no model work, and every reader of stored annotations withholds one beside protected
    # material. What sends words on is refused where it does (a preset when sent, the menus' verbs at destination).
    try:
        receipt = RC.capture(
            repository, source_id=params.source_id, revision_id=params.revision_id,
            extraction_id=params.extraction_id, action=params.action,
            client_idempotency_key=params.client_idempotency_key, raw_selection=params.raw_selection,
            render_view_id=params.render_view_id, learner_text=params.learner_text,
            what_i_think_is_going_on=params.what_i_think_is_going_on, session_id=params.session_id)
    except (RC.CaptureError, ANN.AnnotationError) as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(receipt)


class ReaderCreateAnnotationInput(ParamsModel):
    source_id: str
    revision_id: str
    extraction_id: str
    annotation_type: str
    raw_selection: dict[str, Any]
    learner_text: str = ""
    what_i_think_is_going_on: str | None = None
    render_view_id: str | None = None
    client_idempotency_key: str | None = None


@method("reader.create_annotation", ReaderCreateAnnotationInput)
def reader_create_annotation(ctx: SidecarContext, params: ReaderCreateAnnotationInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, raw_selection=params.raw_selection,
                     source_id=params.source_id, revision_id=params.revision_id, render_view_id=params.render_view_id)
    translation = ANN.translate_selection(
        repository, extraction_id=params.extraction_id,
        raw_selection=params.raw_selection, render_view_id=params.render_view_id,
    )
    try:
        result = ANN.append_annotation(
            repository, source_id=params.source_id, revision_id=params.revision_id,
            extraction_id=params.extraction_id, annotation_type=params.annotation_type,
            learner_text=params.learner_text, what_i_think_is_going_on=params.what_i_think_is_going_on,
            translation=translation, render_view_id=params.render_view_id,
            client_idempotency_key=params.client_idempotency_key,
        )
    except ANN.AnnotationError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderEditAnnotationInput(ParamsModel):
    annotation_id: str
    learner_text: str | None = None
    what_i_think_is_going_on: str | None = None
    annotation_type: str | None = None


@method("reader.edit_annotation", ReaderEditAnnotationInput)
def reader_edit_annotation(ctx: SidecarContext, params: ReaderEditAnnotationInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = ANN.edit_annotation(
            repository, annotation_id=params.annotation_id, learner_text=params.learner_text,
            what_i_think_is_going_on=params.what_i_think_is_going_on, annotation_type=params.annotation_type,
        )
    except ANN.AnnotationError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderDeleteIntentInput(ParamsModel):
    annotation_id: str
    reason: str | None = None


@method("reader.delete_intent_annotation", ReaderDeleteIntentInput)
def reader_delete_intent_annotation(ctx: SidecarContext, params: ReaderDeleteIntentInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    event_id = ANN.delete_intent_annotation(repository, annotation_id=params.annotation_id, reason=params.reason)
    return versioned({"event_id": event_id})


class ReaderRestoreAnnotationInput(ParamsModel):
    annotation_id: str
    # The delete being undone: the ``event_id`` reader.delete_intent_annotation
    # returned. Only that delete is withdrawn (Codex review F3).
    delete_event_id: str


@method("reader.restore_annotation", ReaderRestoreAnnotationInput)
def reader_restore_annotation(ctx: SidecarContext, params: ReaderRestoreAnnotationInput) -> dict[str, Any]:
    """Undo a delete (reader-pdf-selection): the annotation is listed again
    unless another delete of it stands (``listed``)."""

    _vault, repository = _require_reader(ctx)
    try:
        result = ANN.restore_annotation(repository, annotation_id=params.annotation_id,
                                        delete_event_id=params.delete_event_id)
    except ANN.AnnotationError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderReanchorInput(ParamsModel):
    annotation_id: str
    new_extraction_id: str


@method("reader.reanchor", ReaderReanchorInput)
def reader_reanchor(ctx: SidecarContext, params: ReaderReanchorInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 6: an annotation moves only to a reading of its own book.
    require_identity(repository, extraction_id=params.new_extraction_id, annotation_id=params.annotation_id)
    try:
        result = ANN.reanchor_annotation(
            repository, annotation_id=params.annotation_id, new_extraction_id=params.new_extraction_id
        )
    except ANN.AnnotationError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderAnnotationHistoryInput(ParamsModel):
    annotation_id: str


@method("reader.annotation_history", ReaderAnnotationHistoryInput)
def reader_annotation_history(ctx: SidecarContext, params: ReaderAnnotationHistoryInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    head = repository.annotation_head(params.annotation_id)
    history = repository.annotation_history(params.annotation_id)
    return versioned({"head": head, "history": history})


class ReaderSourceAnnotationsInput(ParamsModel):
    source_id: str
    # reader-pdf-selection: the reading the Reader has open. With it, every
    # head also says where it lands on that reading (``placement``), resolved
    # through the one alias authority; without it, the wire is unchanged.
    extraction_id: str | None = None


@method("reader.source_annotations", ReaderSourceAnnotationsInput)
def reader_source_annotations(ctx: SidecarContext, params: ReaderSourceAnnotationsInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    heads = repository.annotations_for_source(params.source_id)
    if params.extraction_id:
        placements = ANN.annotation_placements(repository, heads, params.extraction_id)
        heads = [{**head, "placement": placement} for head, placement in zip(heads, placements, strict=True) if head is not None]
    return versioned({"annotations": heads})


class ReaderOutboxStatusInput(ParamsModel):
    client_idempotency_key: str


@method("reader.outbox_status", ReaderOutboxStatusInput)
def reader_outbox_status(ctx: SidecarContext, params: ReaderOutboxStatusInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    row = RC.outbox_status(repository, client_idempotency_key=params.client_idempotency_key)
    return versioned({"outbox": row})


@method("reader.drain_outbox")
def reader_drain_outbox(ctx: SidecarContext, _params: ParamsModel) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    result = RC.drain_outbox(repository)
    # Outbox conversion may have enqueued demand-paged synthesis requests; make
    # sure the background worker is up to drain them (spec §6.4).
    ctx.ingest_jobs.kick_reader_drain()
    return versioned(result)


# ---------------------------------------------------------------------------
# P3 slice 2: nine-preset palette + mode/question controls, demand-paged
# synthesis (reader_background_requests), and source objects / proposals
# (spec §5-§7, design B steps 5-7). Local capture NEVER waits on a model job;
# synthesis is enqueued and drained by a separate worker; results are reviewable
# proposals, never auto-admitted into pools/evidence (§6.4).
# ---------------------------------------------------------------------------

from learnloop.reader import reader_requests as RR  # noqa: E402
from learnloop.reader import source_objects as SO  # noqa: E402


class ReaderInvokePresetInput(ParamsModel):
    preset: str
    source_id: str
    revision_id: str
    extraction_id: str
    client_idempotency_key: str
    raw_selection: dict[str, Any] | None = None
    render_view_id: str | None = None
    learner_text: str = ""
    what_i_think_is_going_on: str | None = None
    subject_id: str | None = None
    session_id: str | None = None


@method("reader.invoke_preset", ReaderInvokePresetInput)
def reader_invoke_preset(ctx: SidecarContext, params: ReaderInvokePresetInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, raw_selection=params.raw_selection,
                     subject_id=params.subject_id, source_id=params.source_id, revision_id=params.revision_id,
                     render_view_id=params.render_view_id)
    try:
        receipt = RC.invoke_preset(
            repository,
            preset=params.preset,
            source_id=params.source_id,
            revision_id=params.revision_id,
            extraction_id=params.extraction_id,
            client_idempotency_key=params.client_idempotency_key,
            raw_selection=params.raw_selection,
            render_view_id=params.render_view_id,
            learner_text=params.learner_text,
            what_i_think_is_going_on=params.what_i_think_is_going_on,
            subject_id=params.subject_id,
            session_id=params.session_id,
        )
    except (RC.CaptureError, ANN.AnnotationError) as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(receipt)


class ReaderSetModeInput(ParamsModel):
    mode: str
    extraction_id: str | None = None
    session_id: str | None = None


@method("reader.set_mode", ReaderSetModeInput)
def reader_set_mode(ctx: SidecarContext, params: ReaderSetModeInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = RD.set_mode(
            repository, mode=params.mode, extraction_id=params.extraction_id, session_id=params.session_id
        )
    except RD.ReaderDialogueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderQuestionControlInput(ParamsModel):
    control: str
    administration_id: str | None = None
    subject_id: str | None = None
    subject_type: str = "reader_span"


@method("reader.question_control", ReaderQuestionControlInput)
def reader_question_control(ctx: SidecarContext, params: ReaderQuestionControlInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = RD.question_control(
            repository, control=params.control, administration_id=params.administration_id,
            subject_id=params.subject_id, subject_type=params.subject_type,
        )
    except RD.ReaderDialogueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderEnqueueRequestInput(ParamsModel):
    source_id: str
    revision_id: str
    extraction_id: str
    span_id: str
    preset: str
    provider: str = "stub"
    model: str = "stub-1"
    annotation_id: str | None = None
    commitment_id: str | None = None
    client_idempotency_key: str | None = None
    #: Reader follow-ups Nov 1: the passages as ``extraction:span`` keys, formed where
    #: they were taken; each must name this request's reading (None: not sent).
    span_keys: list[str] | None = Field(default=None, max_length=8)


@method("reader.enqueue_request", ReaderEnqueueRequestInput)
def reader_enqueue_request(ctx: SidecarContext, params: ReaderEnqueueRequestInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, span_ids=[params.span_id],
                     source_id=params.source_id, revision_id=params.revision_id, reading_span_keys=params.span_keys)
    try:
        result = RR.enqueue_request(
            repository, source_id=params.source_id, revision_id=params.revision_id,
            extraction_id=params.extraction_id, span_id=params.span_id, preset=params.preset,
            provider=params.provider, model=params.model, annotation_id=params.annotation_id,
            commitment_id=params.commitment_id, client_idempotency_key=params.client_idempotency_key,
        )
    except RR.ReaderRequestError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    ctx.ingest_jobs.kick_reader_drain()
    return versioned(result)


class ReaderRequestStatusInput(ParamsModel):
    request_id: str


@method("reader.request_status", ReaderRequestStatusInput)
def reader_request_status(ctx: SidecarContext, params: ReaderRequestStatusInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    return versioned({"request": RR.request_status(repository, request_id=params.request_id)})


@method("reader.cancel_request", ReaderRequestStatusInput)
def reader_cancel_request(ctx: SidecarContext, params: ReaderRequestStatusInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    return versioned({"request": RR.cancel_request(repository, request_id=params.request_id)})


@method("reader.retry_request", ReaderRequestStatusInput)
def reader_retry_request(ctx: SidecarContext, params: ReaderRequestStatusInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    result = RR.retry_request(repository, request_id=params.request_id)
    ctx.ingest_jobs.kick_reader_drain()
    return versioned({"request": result})


class ReaderSourceRequestsInput(ParamsModel):
    source_id: str


@method("reader.source_requests", ReaderSourceRequestsInput)
def reader_source_requests(ctx: SidecarContext, params: ReaderSourceRequestsInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    return versioned({"requests": repository.reader_requests_for_source(params.source_id)})


@method("reader.drain_requests")
def reader_drain_requests(ctx: SidecarContext, _params: ParamsModel) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    return versioned(RR.drain_requests(repository))


class ReaderSourceObjectsInput(ParamsModel):
    source_id: str


#: Every registered RPC that returns source objects (their versions and
#: citations) and its read path: each goes through the guarded service call
#: (exam protection, failing closed) and none reads the repository's raw rows.
#: tests/test_compare_sources_keep.py enumerates the registered handlers of
#: every entry point against it (Codex verify of RW4d fix round 2, F2).
SOURCE_OBJECT_READ_PATHS: dict[str, str] = {"reader.source_objects": "SO.source_objects_for_source(vault, ...)"}


@method("reader.source_objects", ReaderSourceObjectsInput)
def reader_source_objects(ctx: SidecarContext, params: ReaderSourceObjectsInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    # Exam protection, fail closed: an object whose material is held out now is
    # not returned (its quotes, content and citations; the rows stay).
    return versioned({"source_objects": SO.source_objects_for_source(vault, repository, source_id=params.source_id)})


class ReaderReviewSourceObjectInput(ParamsModel):
    source_object_id: str
    status: str


@method("reader.review_source_object", ReaderReviewSourceObjectInput)
def reader_review_source_object(ctx: SidecarContext, params: ReaderReviewSourceObjectInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = SO.review_source_object(
            repository, source_object_id=params.source_object_id, status=params.status
        )
    except SO.SourceObjectError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderLinkRelationInput(ParamsModel):
    source_object_id: str
    related_object_id: str | None = None
    relation_type: str = SO.CONNECT_IT_RELATION
    learner_text: str | None = None


@method("reader.link_relation", ReaderLinkRelationInput)
def reader_link_relation(ctx: SidecarContext, params: ReaderLinkRelationInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = SO.link_relation(
            repository, source_object_id=params.source_object_id,
            related_object_id=params.related_object_id, relation_type=params.relation_type,
            learner_text=params.learner_text,
        )
    except SO.SourceObjectError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderProposalInboxInput(ParamsModel):
    status: str = "proposed"
    source_object_id: str | None = None


@method("reader.proposal_inbox", ReaderProposalInboxInput)
def reader_proposal_inbox(ctx: SidecarContext, params: ReaderProposalInboxInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    return versioned(SO.proposal_inbox(vault, repository, status=params.status,
                                       source_object_id=params.source_object_id))


class ReaderDecideProposalInput(ParamsModel):
    proposal_id: str


@method("reader.accept_proposal", ReaderDecideProposalInput)
def reader_accept_proposal(ctx: SidecarContext, params: ReaderDecideProposalInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = SO.accept_mapping(repository, proposal_id=params.proposal_id)
    except SO.SourceObjectError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"proposal": result})


@method("reader.reject_proposal", ReaderDecideProposalInput)
def reader_reject_proposal(ctx: SidecarContext, params: ReaderDecideProposalInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        result = SO.reject_mapping(repository, proposal_id=params.proposal_id)
    except SO.SourceObjectError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"proposal": result})


# ---------------------------------------------------------------------------
# P3 slice 3: learner Q+A authoring + coach + maintenance, commitment arcs +
# depth controls + primes, and post-cold reader restoration (spec §9-§11,
# design B steps 8-10). Authoring persists Q+A BEFORE any AI; arcs compose the P1
# commitment/depth substrate and never widen an envelope or create an edge; reading
# events remain salience-only (firewall §C).
# ---------------------------------------------------------------------------

from learnloop.curriculum import commitment_arcs as ARC  # noqa: E402
from learnloop.curriculum import commitments as CMT  # noqa: E402
from learnloop.reader import reader_authoring as AUTH  # noqa: E402
from learnloop.reader import reader_restoration as REST  # noqa: E402

# Commitment-layer domain errors surfaced by authoring (§9): validation, not a crash.
C_ERR = (CMT.InvalidTarget, CMT.PassiveActionCannotCommit, CMT.UnknownCommitment)


class ReaderAuthorQAInput(ParamsModel):
    question: str
    answer: str
    source_id: str | None = None
    revision_id: str | None = None
    annotation_id: str | None = None
    subject_id: str | None = None
    depth_preset: str = "remember_key_ideas"
    client_idempotency_key: str | None = None
    learning_object_id: str | None = None


@method("reader.author_qa", ReaderAuthorQAInput)
def reader_author_qa(ctx: SidecarContext, params: ReaderAuthorQAInput) -> dict[str, Any]:
    """Save the learner's Q+A verbatim and adopt it into practice (§9.1).

    ``practiceStatus`` tells the reader the truth: ``scheduled`` (a Practice Item
    the scheduler serves) or ``reference_only`` (no active Learning Object fits
    the passage, so it is kept as a reference)."""

    vault, repository = _require_reader(ctx)
    try:
        result = AUTH.author_qa(
            repository, question=params.question, answer=params.answer,
            source_id=params.source_id, revision_id=params.revision_id,
            annotation_id=params.annotation_id, subject_id=params.subject_id,
            depth_preset=params.depth_preset, client_idempotency_key=params.client_idempotency_key,
            root=vault.root, learning_object_id=params.learning_object_id,
        )
    except (AUTH.AuthoringError, C_ERR) as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    if result.get("practice_item_id") and result["practice_item_id"] not in vault.practice_items:
        # The card is vault YAML; reload so it schedules immediately.
        ctx.reload(maintenance=False)
    return versioned(result)


class ReaderCoachLintInput(ParamsModel):
    question: str
    answer: str
    level: str = "expert"


@method("reader.coach_lint", ReaderCoachLintInput)
def reader_coach_lint(ctx: SidecarContext, params: ReaderCoachLintInput) -> dict[str, Any]:
    _require_reader(ctx)
    try:
        result = AUTH.coach_lint(question=params.question, answer=params.answer, level=params.level)
    except AUTH.AuthoringError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


class ReaderMaintainInput(ParamsModel):
    action: str
    lineage_id: str | None = None
    from_card_version_id: str | None = None
    to_card_version_id: str | None = None
    prev_contract: dict[str, Any] | None = None
    new_contract: dict[str, Any] | None = None
    into_lineage_id: str | None = None
    merged_card_version_id: str | None = None
    split_card_version_id: str | None = None
    forked_card_version_id: str | None = None
    commitment_id: str | None = None
    policy: str | None = None
    bounds: dict[str, Any] | None = None


@method("reader.maintain", ReaderMaintainInput)
def reader_maintain(ctx: SidecarContext, params: ReaderMaintainInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    try:
        result = AUTH.maintain(
            repository, action=params.action, lineage_id=params.lineage_id,
            from_card_version_id=params.from_card_version_id,
            to_card_version_id=params.to_card_version_id,
            prev_contract=params.prev_contract, new_contract=params.new_contract,
            into_lineage_id=params.into_lineage_id, merged_card_version_id=params.merged_card_version_id,
            split_card_version_id=params.split_card_version_id,
            forked_card_version_id=params.forked_card_version_id,
            commitment_id=params.commitment_id, policy=params.policy, bounds=params.bounds,
            root=vault.root,
        )
    except (AUTH.AuthoringError, C_ERR) as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    if result.get("retired_practice_item_ids"):
        # The retired cards are vault YAML; reload so Today drops them at once.
        ctx.reload(maintenance=False)
    return versioned(result)


class ReaderArcInput(ParamsModel):
    arc_id: str | None = None
    commitment_id: str | None = None
    source_id: str | None = None


@method("reader.arc", ReaderArcInput)
def reader_arc(ctx: SidecarContext, params: ReaderArcInput) -> dict[str, Any]:
    """Create an arc (with ``commitment_id``) or project an existing one (``arc_id``)."""
    _vault, repository = _require_reader(ctx)
    try:
        if params.arc_id is not None:
            return versioned(ARC.project_arc(repository, arc_id=params.arc_id))
        if params.commitment_id is None:
            raise ARC.ArcError("arc requires arc_id or commitment_id")
        return versioned(
            ARC.create_arc(repository, commitment_id=params.commitment_id, source_id=params.source_id)
        )
    except ARC.ArcError as exc:
        raise SidecarError("validation_error", str(exc)) from exc


class ReaderSetDepthPolicyInput(ParamsModel):
    arc_id: str
    policy: str


@method("reader.set_depth_policy", ReaderSetDepthPolicyInput)
def reader_set_depth_policy(ctx: SidecarContext, params: ReaderSetDepthPolicyInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        return versioned(ARC.set_depth_policy(repository, arc_id=params.arc_id, policy=params.policy))
    except ARC.ArcError as exc:
        raise SidecarError("validation_error", str(exc)) from exc


class ReaderArcIdInput(ParamsModel):
    arc_id: str
    reason: str | None = None


@method("reader.pause_arc", ReaderArcIdInput)
def reader_pause_arc(ctx: SidecarContext, params: ReaderArcIdInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        return versioned(ARC.pause_arc(repository, arc_id=params.arc_id, reason=params.reason))
    except ARC.ArcError as exc:
        raise SidecarError("validation_error", str(exc)) from exc


class ReaderShrinkEnvelopeInput(ParamsModel):
    arc_id: str
    bounds: dict[str, Any]
    reviewed_edges: list[dict[str, Any]] = []


@method("reader.shrink_envelope", ReaderShrinkEnvelopeInput)
def reader_shrink_envelope(ctx: SidecarContext, params: ReaderShrinkEnvelopeInput) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    try:
        return versioned(
            ARC.shrink_envelope(
                repository, arc_id=params.arc_id, bounds=params.bounds,
                reviewed_edges=params.reviewed_edges,
            )
        )
    except (ARC.ArcError, CMT.EnvelopeWideningRejected) as exc:
        raise SidecarError("validation_error", str(exc)) from exc


class ReaderPrimeInput(ParamsModel):
    arc_id: str
    question_ref: str
    section: str | None = None
    answer: bool = False
    gave_up: bool = False


@method("reader.prime", ReaderPrimeInput)
def reader_prime(ctx: SidecarContext, params: ReaderPrimeInput) -> dict[str, Any]:
    """Offer (default) or answer (``answer=True``) an opt-in pretest prime (§10.3)."""
    _vault, repository = _require_reader(ctx)
    try:
        if params.answer:
            return versioned(
                ARC.answer_prime(repository, arc_id=params.arc_id, question_ref=params.question_ref,
                                 gave_up=params.gave_up)
            )
        return versioned(
            ARC.offer_prime(repository, arc_id=params.arc_id, question_ref=params.question_ref,
                            section=params.section)
        )
    except ARC.ArcError as exc:
        raise SidecarError("validation_error", str(exc)) from exc


class ReaderRestoreInput(ParamsModel):
    source_id: str
    extraction_id: str | None = None
    run_id: str | None = None
    idempotency_key: str | None = None


@method("reader.restore", ReaderRestoreInput)
def reader_restore(ctx: SidecarContext, params: ReaderRestoreInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    try:
        return versioned(
            REST.restore(
                repository, source_id=params.source_id, extraction_id=params.extraction_id,
                run_id=params.run_id, idempotency_key=params.idempotency_key,
                exposure_fields=exposure.fields(vault.config, repository, context="reader_restoration"),
                vault=vault,
            )
        )
    except REST.ReaderRestorationError as exc:
        raise SidecarError("validation_error", str(exc)) from exc


# ---------------------------------------------------------------------------
# reader.watch_plan — YouTube watch mode (owner request 2026-07-20). Returns the
# embeddable video id plus tutor pause points derived from practice items whose
# provenance cites this video with time_range locators: the player pauses after
# a cited segment ends and administers that item as an instructional reading
# question (never certification-eligible).
# ---------------------------------------------------------------------------

_TIME_LOCATOR_RE = __import__("re").compile(r"^t=(\d+(?:\.\d+)?)(?:-(\d+(?:\.\d+)?))?$")


def _parse_time_locator(locator: str | None) -> tuple[float, float | None] | None:
    if not locator:
        return None
    match = _TIME_LOCATOR_RE.match(locator.strip())
    if match is None:
        return None
    start = float(match.group(1))
    end = float(match.group(2)) if match.group(2) is not None else None
    return start, end


class ReaderWatchPlanInput(ParamsModel):
    source_id: str


@method("reader.watch_plan", ReaderWatchPlanInput)
def reader_watch_plan(ctx: SidecarContext, params: ReaderWatchPlanInput) -> dict[str, Any]:
    from learnloop.ingest.youtube import youtube_video_id
    from learnloop.ingest.models import UnsupportedSourceError

    vault, repository = _require_reader(ctx)
    artifact = _require_source_reader(repository, params.source_id)
    uri = artifact.get("canonical_uri") or ""
    try:
        video_id = youtube_video_id(uri)
    except UnsupportedSourceError as exc:
        raise SidecarError(
            "not_a_video", f"Source {params.source_id!r} is not a YouTube video."
        ) from exc

    # Canonical notes for this video (provenance refs cite the NOTE id/path).
    note_ids: set[str] = set()
    note_paths: set[str] = set()
    for note in vault.notes.values():
        metadata = getattr(note, "model_extra", {}) or {}
        canonical = metadata.get("canonical_source")
        canonical = canonical if isinstance(canonical, dict) else {}
        if canonical.get("kind") != "youtube_video":
            continue
        note_uri = canonical.get("original_uri") or canonical.get("canonical_uri") or ""
        try:
            if youtube_video_id(note_uri) != video_id:
                continue
        except UnsupportedSourceError:
            continue
        note_ids.add(note.id)
        if note.path:
            note_paths.add(note.path)

    points: dict[str, dict[str, Any]] = {}
    for item in vault.practice_items.values():
        if getattr(item, "status", "active") not in (None, "active"):
            continue
        for ref in item.provenance.source_refs:
            ref_extra = getattr(ref, "model_extra", None) or {}
            direct_source = (
                ref.ref_id == params.source_id
                or ref_extra.get("source_id") == params.source_id
            )
            if not direct_source and ref.ref_id not in note_ids and getattr(ref, "path", None) not in note_paths:
                continue
            time_range = _parse_time_locator(getattr(ref, "locator", None))
            if time_range is None:
                continue
            start, end = time_range
            # Pause AFTER the cited segment so the question lands on watched
            # material; keep the earliest citation per item.
            pause_at = end if end is not None else start
            existing = points.get(item.id)
            if existing is None or pause_at < existing["time_seconds"]:
                learning_object = vault.learning_objects.get(item.learning_object_id)
                goal = RG.goal_for_item(vault, learning_object, item) if learning_object is not None else None
                golden_run = repository.golden_path_run_for_goal(goal.id) if goal is not None else None
                points[item.id] = {
                    "time_seconds": round(pause_at, 1),
                    "segment_start_seconds": round(start, 1),
                    "practice_item_id": item.id,
                    "learning_object_id": item.learning_object_id,
                    # The question as presented: a required method's
                    # instruction stays whole (method-explicit items).
                    "prompt_preview": fit_presented_prompt(item.prompt or "", item.required_method, 120,
                                                           lambda text, limit: text.strip()[:limit]),
                    "goal_id": goal.id if goal is not None else None,
                    "goal_title": goal.title if goal is not None else None,
                    "golden_path_run_id": golden_run.get("id") if golden_run else None,
                    "target_contract_version_id": golden_run.get("goal_contract_version_id") if golden_run else None,
                }
            break
    pause_points = sorted(points.values(), key=lambda p: (p["time_seconds"], p["practice_item_id"]))
    return versioned(
        {
            "source_id": params.source_id,
            "video_id": video_id,
            "embed_url": f"https://www.youtube-nocookie.com/embed/{video_id}?enablejsapi=1",
            "pause_points": pause_points,
        }
    )


# ---------------------------------------------------------------------------
# Reader quick-check producer: authoring as the learner approaches a section
# boundary in anchor mode (spec_reader_quick_check_producer.md). The RPC only
# enqueues a durable interactive-priority job — the reading hot path never
# blocks on a model — and the guide plan surfaces the authored question.
# ---------------------------------------------------------------------------

from learnloop.reader import reader_quick_check as RQC  # noqa: E402


def _authored_question_payload(row: dict[str, Any]) -> dict[str, Any]:
    import json as _json_mod

    try:
        span_ids = _json_mod.loads(row.get("span_ids_json") or "[]")
    except (TypeError, ValueError):
        span_ids = []
    payload = {
        "id": row["id"],
        "extraction_id": row["extraction_id"],
        "section_id": row["section_id"],
        "status": row["status"],
        "question_md": row.get("question_md") or "",
        "expected_answer_md": row.get("expected_answer_md") or "",
        "span_ids": [str(span_id) for span_id in span_ids if isinstance(span_id, str)],
        "practice_item_id": row.get("practice_item_id"),
        "answered_at": row.get("answered_at"),
    }
    if (row.get("scope_kind") or "section") != "section":
        # RW1a scoped rows only: section quick checks stay byte-identical.
        try:
            anchors = _json_mod.loads(row.get("anchor_span_ids_json") or "[]")
        except (TypeError, ValueError):
            anchors = []
        payload.update({
            "scope_kind": row.get("scope_kind"),
            "question_style": row.get("question_style"),
            "anchor_span_ids": [str(span_id) for span_id in anchors if isinstance(span_id, str)],
            "inquiry_root_event_id": row.get("inquiry_root_event_id"),
            "response_md": row.get("response_md"),
            "self_check": row.get("self_check"),
            # The route the check came from, for the Reader's funnel (F8).
            "model": row.get("model"),
            "prompt_version": row.get("prompt_version"),
        })
    return payload


class ReaderAuthorSectionQuestionInput(ParamsModel):
    span_ids: list[str] = Field(default_factory=list)
    extraction_id: str
    section_id: str


@method("reader.author_section_question", ReaderAuthorSectionQuestionInput)
def reader_author_section_question(
    ctx: SidecarContext, params: ReaderAuthorSectionQuestionInput
) -> dict[str, Any]:
    from learnloop.content.sources.source_outline import resolve_extraction_id as _resolve
    from learnloop_sidecar.handlers.ai_providers import ready_canonical_ingest_provider

    vault, repository = _require_reader(ctx)
    resolved = _resolve(repository, params.extraction_id)
    if resolved is None:
        raise SidecarError(
            "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
        )
    source_id = _source_id_for_extraction(repository, resolved)
    if source_id is not None:
        _require_source_reader(repository, source_id)
    # Exam protection composed with the one check-offer rule (reading-hardening
    # landing): a section in held-out material gets no check, neither a new one
    # (the job would refuse it before any model call) nor one authored before
    # the mark (the guide plan withholds it too, RG.held_out_sections).
    ir = repository.load_document_ir(resolved)
    section_rows = [row for row in (RG.extraction_sections(ir)[0] if ir is not None else [])
                    if row["id"] == params.section_id]
    if RG.held_out_sections(vault, repository, resolved, section_rows):
        refusal = HELD_BACK_REFUSAL if reading_held_back(vault, repository, resolved) else HELD_OUT_REFUSAL
        raise SidecarError("exam_material", refusal,
                           details={"extraction_id": resolved, "section_id": params.section_id})
    refuse_protected(vault, repository, reading_places(resolved, params.span_ids), surface="reader_checks",
                     message=HELD_OUT_REFUSAL)

    existing = repository.latest_reader_authored_question(
        extraction_id=resolved, section_id=params.section_id
    )
    if existing is not None:
        return versioned({"status": "exists", "question": _authored_question_payload(existing)})

    require_ai_ok(vault.root)
    # Gate on the same canonical_ingest route the reader_quick_check job resolves
    # (RunnerServices.quick_check_client), so readiness matches the provider that
    # will actually author the question.
    _provider, runtime, client = ready_canonical_ingest_provider(vault)
    if client is None:
        raise SidecarError(
            "provider_unavailable",
            getattr(runtime, "message", None) or "The AI provider is unavailable for quick-check authoring.",
            retryable=True,
        )
    batch_id = ctx.ingest_jobs.enqueue_reader_quick_check(
        extraction_id=resolved, section_id=params.section_id, **({"selection_span_ids": params.span_ids} if params.span_ids else {}))
    return versioned({"status": "queued", "batch_id": batch_id, "question": None})


def _progress_payload(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "extraction_id": row["extraction_id"],
        "section_id": row["section_id"],
        "spans_seen": row.get("spans_seen") or 0,
        "span_count": row.get("span_count") or 0,
        "revealed_at": row.get("revealed_at"),
        "completed_at": row.get("completed_at"),
        # How it was finished (``reached_end`` or ``learner_said``; null below algorithm tag mvp-0.63): a section read
        # to its end shows its position at the end and says the reading finished it, after a restart too. Display only.
        "completion_cause": row.get("completion_cause"),
        "generation_batch_id": row.get("generation_batch_id"),
    }


class ReaderGetProgressInput(ParamsModel):
    extraction_id: str


@method("reader.get_progress", ReaderGetProgressInput)
def reader_get_progress(ctx: SidecarContext, params: ReaderGetProgressInput) -> dict[str, Any]:
    """Durable per-section reading progress for one extraction (migration 106)."""

    from learnloop.content.sources.source_outline import resolve_extraction_id as _resolve
    from learnloop_sidecar.section_questions import drain_owed_section_questions

    vault, repository = _require_reader(ctx)
    resolved = _resolve(repository, params.extraction_id) or params.extraction_id
    # A section the phone finished, or one finished before the book's topics were in, gets its
    # questions started when the desktop's Reader opens the book (and on its start, and on a read
    # of the books). Nothing runs for a book with no such section, nor on the phone host.
    drain_owed_section_questions(ctx, vault, repository, extraction_id=resolved)
    rows = repository.reader_section_progress_for(resolved)
    return versioned({"extraction_id": resolved, "sections": [_progress_payload(r) for r in rows]})


class ReaderMarkSectionProgressInput(ParamsModel):
    extraction_id: str
    section_id: str
    spans_seen: int | None = None
    span_count: int | None = None
    revealed: bool = False
    completed: bool = False
    # The passages the Reader observed during the learner's own reading (never a
    # restore, a jump or a completion), and whether the section's last readable passage was among them.
    # Recorded (``learnloop.reader.seen_passages``); a topic whose every cited passage is seen gets its first set
    # of questions (``learnloop.reader.part_read``). An end finishes nothing.
    # No length bound: a list too long must never refuse the count and completion beside it (the phone host's
    # body limit bounds it).
    seen_span_ids: list[str] | None = None
    reached_end: bool = False
    # What sent ``completed``: the learner's "I've read this section" (``learner``, the default: the phone and every
    # older client), a quick check's "Done with this check" (``check_closed``) or the choice of what to do with its
    # idea (``idea_chosen``). From mvp-0.63 only the learner's word and the section's end finish a section; below it
    # every completion does, as it always has, so the Reader sends each and the tag decides.
    completed_by: Literal["learner", "check_closed", "idea_chosen"] | None = None


@method("reader.mark_section_progress", ReaderMarkSectionProgressInput)
def reader_mark_section_progress(
    ctx: SidecarContext, params: ReaderMarkSectionProgressInput
) -> dict[str, Any]:
    """Persist section progress; on first completion, trigger progressive
    practice generation for the section's provenance-linked Learning Objects.

    Idempotent per section via ``generation_batch_id`` (NULL = untriggered,
    else the stamps of ``learnloop.reader.section_generation``: ``topic_managed``
    for work claimed per topic, or a section job's batch id from before) — a
    re-completed section never enqueues twice, and its reply's ``batch_id`` is
    the batch queued for the topics it claimed. A section finished before its
    chapter's topics are in waits for them (``waiting_for_build``)."""

    from learnloop.content.sources.source_outline import resolve_extraction_id as _resolve
    from learnloop.reader.section_generation import DEFERRED_TO_PRIMARY, TOPIC_MANAGED, WAITING_FOR_BUILD
    from learnloop.reader.section_end import section_finish
    from learnloop.reader.seen_passages import check_report
    from learnloop_sidecar.section_questions import reconcile_part_read, start_section_questions

    vault, repository = _require_reader(ctx)
    resolved = _resolve(repository, params.extraction_id) or params.extraction_id
    # Only the section's own passages are kept; the rest are left out, never refused: the passages are optional,
    # and the count, reveal and completion beside them must land as they did before the field existed.
    seen = check_report(repository, extraction_id=resolved, section_id=params.section_id,
                        seen_span_ids=params.seen_span_ids, reached_end=params.reached_end)
    before = repository.reader_section_progress_row(resolved, params.section_id)
    finish = section_finish(vault.config, params.completed, params.completed_by, seen.end_span_id)
    completed = finish.completed
    # The first completion of the section: what starts its questions and ends a plan's reading block. A repeated
    # finish (an end reported again, the button after the end) returns the original completion and starts nothing.
    first_finish = completed and not (before or {}).get("completed_at")
    # UX Phase 1 (§6.4, Q6): reaching a section keeps an Add's questions one
    # chapter ahead. The Reader reports how far into each section the learner
    # has read (``spans_seen``, usability round 1 U4): reaching a section is
    # reading progress too, not only a reveal or a finished check. Reading on
    # inside a section it already reached plans nothing new, so only the first
    # report for a section asks (round-2 review F1), unless the book's reading
    # request failed and has not settled: then every report asks again with the
    # newest position (F8), while the reading sweep retries it off this RPC.
    # Both are read from the book's durable request, so they hold across a
    # restart (finishing pass, F8).
    first_reach = int((before or {}).get("spans_seen") or 0) <= 0 and (params.spans_seen or 0) > 0
    keep_ahead = bool(params.revealed or completed or first_reach)
    if not keep_ahead:
        try:
            keep_ahead = ctx.ingest_jobs.reading_advance_pending(resolved)
        except Exception:  # pragma: no cover - a read failure asks, never fails the Reader
            keep_ahead = True
    # The ask is recorded as the book's reading request in the same
    # transaction as the progress, so a saved report never loses it.
    row = repository.upsert_reader_section_progress(
        extraction_id=resolved,
        section_id=params.section_id,
        spans_seen=params.spans_seen,
        span_count=params.span_count,
        revealed=params.revealed,
        completed=completed,
        completion_cause=finish.cause,
        completion_version=finish.version,
        keep_ahead_request=keep_ahead,
        seen_span_ids=seen.seen_span_ids,
        end_span_id=seen.end_span_id,
        # Who observed them: the phone host sets the origin from the paired token, never a parameter.
        observed_by="phone" if ctx.request_origin is not None else "desktop",
    )

    enqueued = False
    batch_id: str | None = None
    queued_from_reading = False
    stamp = row.get("generation_batch_id")
    # A section whose part read already claimed topics is ``topic_managed`` before it is finished: its first finish
    # claims what is left through the same claims (a claimed topic is never written again).
    if completed and (stamp is None or (first_finish and stamp == TOPIC_MANAGED)):
        if getattr(ctx, "secondary", False):
            # Mobile v2 D6: the phone host runs only the phone's own work, so a section
            # finished there leaves its generation to the primary (the desktop app, or later
            # the hub), which takes it from this stamp (``drain_owed_section_questions``).
            # The stamp is the same once-only claim, so it is never enqueued twice.
            if stamp is None:
                repository.mark_section_generation(
                    extraction_id=resolved, section_id=params.section_id, batch_id=DEFERRED_TO_PRIMARY
                )
            else:
                repository.swap_section_generation(extraction_id=resolved, section_id=params.section_id,
                                                   from_batch_id=TOPIC_MANAGED, batch_id=DEFERRED_TO_PRIMARY)
        else:
            batch_id = start_section_questions(ctx, vault, repository, resolved, params.section_id, from_stamp=stamp)
            enqueued = batch_id is not None
        row = repository.upsert_reader_section_progress(
            extraction_id=resolved, section_id=params.section_id
        )
    elif seen.seen_span_ids and not getattr(ctx, "secondary", False):
        # New passage evidence: a topic whose every cited passage is now seen gets its first set, the section
        # unfinished. The reply stays a progress report's (the Reader's finish is unchanged).
        try:
            from learnloop_sidecar.handlers.ingest import _reload_applied_batches

            # A build that applied in the background since the vault was loaded wrote the topics to qualify: read
            # them, as the books' reads do (once per applied job).
            _reload_applied_batches(ctx, ctx.ingest_jobs.list_batches(limit=10))
            vault, repository = _require_reader(ctx)
            queued_from_reading = bool(reconcile_part_read(ctx, vault, repository, extraction_id=resolved))
        except Exception:  # noqa: BLE001 - claiming never fails the report; the next read claims it
            import logging

            logging.getLogger(__name__).warning("questions from the part read were not queued", exc_info=True)
        row = repository.upsert_reader_section_progress(extraction_id=resolved, section_id=params.section_id)

    # Act on the recorded request now. Best effort, like the plan receipt
    # below: it never fails the Reader (a failure is kept and retried). Never on
    # the phone host's secondary attach (mobile v2 D6): its ingest is the desktop's,
    # whose reading sweep acts on the request recorded above.
    if keep_ahead and not getattr(ctx, "secondary", False):
        try:
            from learnloop.ai import plan_fallback
            from learnloop.content.pipeline import add_source as auto_build

            # Scrolling is not pressing (round 2): keep-ahead asks nothing and
            # carries no grant (a second guard; this RPC is no press).
            with plan_fallback.quiet():
                auto_build.keep_ahead_for_reader(ctx.ingest_jobs, resolved, params.section_id)
        except Exception:  # pragma: no cover - background planning boundary
            import logging

            logging.getLogger(__name__).warning("failed to keep questions a chapter ahead", exc_info=True)
        # RW5d P5 (spec §10b.2): the next section's figures, ahead of need
        # (quiet, background, a no-op with figures.prefetch_enabled off).
        from learnloop_sidecar.prefetch_runtime import notify

        notify(ctx, "section", f"{resolved}:{params.section_id}", extraction_id=resolved,
               section_id=params.section_id, learner_activity=True)

    # Daily-loop DL1 (§6.10): while a plan's reading block is current for this
    # section, the progress is also a `reading_progress` block event, and a
    # completion ends the block (`section_completed`). Workflow receipts only;
    # a no-op while the plan is off, and a failure here never fails the reader.
    try:
        from learnloop.daily_plan.engine import PlanEnv, note_reading_progress

        device = None
        if ctx.request_origin is not None:
            # Mobile v2 V4: the phone's reading block is the one its Reader was served, which can
            # follow work it left for the desktop; the desktop's (None) is the plan's current block.
            from learnloop.scheduling.device_eligibility import PlanStepFilter
            from learnloop_sidecar.handlers.daily_plan import phone_reading_check

            device = PlanStepFilter(device_filter=None, reading=phone_reading_check(ctx, vault, repository))
        note_reading_progress(
            PlanEnv(vault=vault, repository=repository, **({"device": device} if device is not None else {})),
            extraction_id=resolved,
            section_id=params.section_id,
            spans_seen=row.get("spans_seen"),
            span_count=row.get("span_count"),
            # Below mvp-0.63 every completion report is passed on, as before; from it only the first ends the block.
            completed=first_finish if finish.versioned else completed,
        )
    except Exception:  # pragma: no cover - telemetry boundary
        import logging

        logging.getLogger(__name__).warning("failed to record plan reading progress", exc_info=True)

    return versioned(
        {
            "progress": _progress_payload(row),
            "enqueued_generation": enqueued,
            # Finished before the book's topics for it were in: its questions are written once they are.
            "waiting_for_build": completed and row.get("generation_batch_id") == WAITING_FOR_BUILD,
            "batch_id": batch_id,
            # The passages of this report qualified topics whose first questions were queued: the Reader's line
            # about the book's questions reads its card again, so it can start while the section is unfinished.
            "queued_from_reading": queued_from_reading,
        }
    )


class ReaderAuthoredQuestionActionInput(ParamsModel):
    question_id: str
    action: str
    response: str | None = None


@method("reader.authored_question_action", ReaderAuthoredQuestionActionInput)
def reader_authored_question_action(
    ctx: SidecarContext, params: ReaderAuthoredQuestionActionInput
) -> dict[str, Any]:
    _vault, repository = _require_reader(ctx)
    if ctx.request_origin is not None:
        # Mobile v2 V4 (Codex review F9): the phone answers the dose arm's extra question here, as the desktop's
        # card does; never one on a passage withheld from the phone.
        import json as _json

        from learnloop_sidecar.phone_reader import refuse_if_withheld

        asked = repository.get_reader_authored_question(params.question_id) or {}
        # Codex re-review F14: the source's own Reader switch (an exam opted out at ingest) holds here too.
        extraction = asked.get("extraction_id")
        source_id = asked.get("source_id") or (_source_id_for_extraction(repository, str(extraction))
                                               if extraction else None)
        if source_id is not None:
            _require_source_reader(repository, str(source_id))
        # Codex re-review F13: the anchors as well as the cited spans, as the dose offer judges them (F23): a
        # prompt quotes its anchor.
        spans: list[str] = []
        for column in ("anchor_span_ids_json", "span_ids_json"):
            try:
                spans += [str(span) for span in _json.loads(asked.get(column) or "[]")]
            except (TypeError, ValueError):
                continue
        refuse_if_withheld(ctx, _vault, repository, extraction, spans)
    try:
        row = RQC.record_action(
            repository,
            question_id=params.question_id,
            action=params.action,
            response_md=params.response,
        )
    except RQC.ReaderQuickCheckError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"question": _authored_question_payload(row)})


class ReaderEscalateAuthoredQuestionInput(ParamsModel):
    question_id: str
    learning_object_id: str


class ReaderImportExerciseInput(ParamsModel):
    extraction_id: str
    raw_selection: dict[str, Any]
    render_view_id: str | None = None
    source_id: str | None = None
    revision_id: str | None = None
    learning_object_id: str | None = None
    client_idempotency_key: str | None = None


@method("reader.import_exercise", ReaderImportExerciseInput)
def reader_import_exercise(ctx: SidecarContext, params: ReaderImportExerciseInput) -> dict[str, Any]:
    """Queue the exact-exercise slice: the learner's selection (ordered
    per-block nodes) becomes one background authoring job that writes complete,
    schedulable PracticeItems around the verbatim exercise text."""

    vault, repository = _require_reader(ctx)
    batch_id = enqueue_exercise_import(ctx, vault, repository, params)
    return versioned({"status": "queued", "batch_id": batch_id})


def enqueue_exercise_import(ctx: SidecarContext, vault, repository, params: ReaderImportExerciseInput) -> str:
    """Queue one exercise-import job and return its batch id (raises
    ``SidecarError`` when it cannot start). Shared by ``reader.import_exercise``
    and the workbench's "work through this" on a selection (RW2a, UX S2),
    which opens the problem at once and binds it when this job lands."""

    from learnloop.ai import plan_fallback
    from learnloop.content.authoring.source_exercise_import import PRICE_SETTING
    from learnloop.content.sources.source_outline import resolve_extraction_id as _resolve
    from learnloop_sidecar.handlers.ai_providers import ready_canonical_ingest_provider

    resolved = _resolve(repository, params.extraction_id)
    if resolved is None:
        raise SidecarError(
            "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
        )
    nodes = list((params.raw_selection or {}).get("nodes") or [])
    if not nodes:
        raise SidecarError("validation_error", "The selection has no anchorable nodes.")
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=resolved, raw_selection=params.raw_selection,
                     source_id=params.source_id, revision_id=params.revision_id, render_view_id=params.render_view_id)
    check_selection(vault, repository, resolved, params.raw_selection or {}, params.render_view_id, surface="reader_import")
    source_id = params.source_id or _source_id_for_extraction(repository, resolved)
    if source_id is not None:
        _require_source_reader(repository, source_id)

    # Gate on the same canonical_ingest route the exercise-import job resolves
    # (RunnerServices.exercise_import_client), so readiness honors the configured
    # provider instead of hardcoding Codex. It is resolved under the import's
    # own price, as the job is (fix round L1): no offer or grant the job refuses.
    with plan_fallback.priced_by(PRICE_SETTING):
        _provider, runtime, client = ready_canonical_ingest_provider(vault)
    if client is None:
        raise SidecarError(
            "provider_unavailable",
            getattr(runtime, "message", None) or "The AI provider is unavailable for exercise authoring.",
            retryable=True,
        )
    batch_id = ctx.ingest_jobs.enqueue_reader_exercise_import(
        extraction_id=resolved,
        raw_selection=dict(params.raw_selection),
        render_view_id=params.render_view_id,
        source_id=source_id,
        revision_id=params.revision_id,
        learning_object_hint=params.learning_object_id,
    )
    return batch_id


class ReaderExerciseImportStatusInput(ParamsModel):
    batch_id: str


@method("reader.exercise_import_status", ReaderExerciseImportStatusInput)
def reader_exercise_import_status(
    ctx: SidecarContext, params: ReaderExerciseImportStatusInput
) -> dict[str, Any]:
    """Poll one exercise-import batch. On completion the vault is reloaded
    (once) so the authored cards schedule immediately, then the job's result
    payload — written-card summaries, skips, warnings — rides back to the UI."""

    _vault, repository = _require_reader(ctx)
    jobs = repository.ingest_jobs_for_batch(params.batch_id)
    if not jobs:
        raise SidecarError("batch_not_found", f"No jobs found for batch {params.batch_id!r}.")
    from learnloop.ai import plan_fallback

    # Redesign D: the batch's own offer (its action's, never this read's), once.
    plan_fallback.relay_batch_offer(params.batch_id)
    job = jobs[0]
    if job.get("status") == "completed" and ctx.ingest_jobs.needs_reload(job["id"]):
        ctx.reload(maintenance=False)
        ctx.ingest_jobs.mark_reloaded(job["id"])
    return versioned(
        {
            "status": job.get("status"),
            "phase": job.get("phase"),
            "message": job.get("message"),
            "result": job.get("result"),
            "error": job.get("error"),
        }
    )


@method("reader.escalate_authored_question", ReaderEscalateAuthoredQuestionInput)
def reader_escalate_authored_question(
    ctx: SidecarContext, params: ReaderEscalateAuthoredQuestionInput
) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    try:
        result = RQC.escalate(
            vault.root,
            repository,
            question_id=params.question_id,
            learning_object_id=params.learning_object_id,
        )
    except RQC.ReaderQuickCheckError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    # The escalated card is vault YAML; reload so it schedules immediately.
    ctx.reload(maintenance=False)
    return versioned(
        {
            "practice_item_id": result["practice_item_id"],
            "question": _authored_question_payload(result["question"]),
        }
    )


# ---------------------------------------------------------------------------
# Across-source text search ("where did I read that?") + manual re-anchor.
# Both are deterministic and local — no model, no evidence.
# ---------------------------------------------------------------------------

from learnloop.reader import source_search as SS  # noqa: E402


class ReaderSearchSourcesInput(ParamsModel):
    query: str
    limit: int = SS.MAX_HITS
    # Slice 2 T6: the learner pressed Enter. Also search by meaning (stored
    # source-block vectors, one cached query embedding) and rewrite a
    # conceptual question with the source_query_rewrite route.
    deep: bool = False


@method("reader.search_sources", ReaderSearchSourcesInput)
def reader_search_sources(ctx: SidecarContext, params: ReaderSearchSourcesInput) -> dict[str, Any]:
    vault, repository = _require_reader(ctx)
    from learnloop.source_retrieval.library import search_library

    return versioned(search_library(vault, repository, query=params.query, limit=params.limit,
                                    deep=params.deep))


class ReaderRetrievalOpenInput(ParamsModel):
    receipt_id: str
    extraction_id: str
    span_id: str


@method("reader.retrieval_open", ReaderRetrievalOpenInput)
def reader_retrieval_open(ctx: SidecarContext, params: ReaderRetrievalOpenInput) -> dict[str, Any]:
    """The learner opened a passage from a library search result (local
    contextual retrieval P1, spec §9.2, Codex review F11): an ``opened``
    signal on the span that result's receipt delivered. While no new
    embedding space is on nothing is read or written."""

    vault, repository = _require_reader(ctx)
    from learnloop.source_retrieval.spaces import resolver_active

    if not resolver_active(vault.config) or not vault.config.embedding.source_space.log_feedback:
        return versioned({"recorded": False})
    from learnloop.source_retrieval.feedback import record_open

    return versioned({"recorded": record_open(repository, receipt_id=params.receipt_id,
                                              extraction_id=params.extraction_id, span_id=params.span_id)})


class ReaderSpanLearningObjectsInput(ParamsModel):
    extraction_id: str
    span_id: str


@method("reader.span_learning_objects", ReaderSpanLearningObjectsInput)
def reader_span_learning_objects(ctx: SidecarContext, params: ReaderSpanLearningObjectsInput) -> dict[str, Any]:
    """Provenance-linked LOs for a span, else labelled nearest-LO suggestions (T6)."""

    vault, repository = _require_reader(ctx)
    from learnloop.source_retrieval.suggest import suggest_learning_objects

    return versioned(suggest_learning_objects(vault, repository, extraction_id=params.extraction_id,
                                              span_id=params.span_id))


class ReaderManualAnchorInput(ParamsModel):
    annotation_id: str
    extraction_id: str
    raw_selection: dict[str, Any]
    render_view_id: str | None = None


@method("reader.manual_anchor", ReaderManualAnchorInput)
def reader_manual_anchor(ctx: SidecarContext, params: ReaderManualAnchorInput) -> dict[str, Any]:
    """Repair a needs_reanchor annotation with a learner-chosen passage (§4.4).

    The raw display selection is translated through the crosswalk into block
    anchor segments, then appended as a ``manually_anchored`` successor — every
    prior anchor version is preserved."""

    _vault, repository = _require_reader(ctx)
    run = repository.get_extraction_run(params.extraction_id)
    revision = repository.get_source_revision(str((run or {}).get("revision_id") or "")) if run else None
    if run is None or revision is None:
        raise SidecarError(
            "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
        )
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, raw_selection=params.raw_selection,
                     render_view_id=params.render_view_id, annotation_id=params.annotation_id)
    translation = ANN.translate_selection(
        repository,
        extraction_id=params.extraction_id,
        raw_selection=params.raw_selection,
        render_view_id=params.render_view_id,
    )
    segments = translation.get("segments") or []
    if not segments:
        raise SidecarError(
            "validation_error",
            "The selected passage could not be anchored — select text directly in the source.",
        )
    try:
        result = ANN.manual_anchor(
            repository,
            annotation_id=params.annotation_id,
            source_id=str(revision["source_id"]),
            revision_id=str(revision["id"]),
            extraction_id=params.extraction_id,
            segments=segments,
        )
    except ANN.AnnotationError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(result)


# ---------------------------------------------------------------------------
# Reader workbench RW1a: inquiry status, reconnect and its passage-scoped quick
# check, and the reader activity the funnel report reads
# (spec_reader_workbench_v1 §4.1, §4.3). Every RPC here is gated on
# reader_inquiry.enabled as well as the reader: switched off, the feature is
# absent (no RPC answers), and every RPC RW1a extends answers as before.
# Desktop only (pinned in tests/test_mobile_allowlist.py).
# ---------------------------------------------------------------------------

from learnloop.reader import reader_inquiry as RI  # noqa: E402
from learnloop.tutor import question_queue as _QQ  # noqa: E402


def _require_inquiry(ctx: SidecarContext):
    vault, repository = _require_reader(ctx)
    if not RD.inquiry_enabled(vault):
        raise SidecarError(
            "inquiry_disabled",
            "Reader inquiries are switched off (reader_inquiry.enabled = false).",
        )
    return vault, repository


def _inquiry_question_payload(vault, repository, row: dict[str, Any]) -> dict[str, Any]:
    """An inquiry check's wire shape, with the Learning Object "add to
    practice" would file it under (the anchor's provenance-linked LO, if any)."""

    from learnloop.reader.reader_progression import learning_objects_for_span

    payload = _authored_question_payload(row)
    anchors = payload.get("anchor_span_ids") or payload.get("span_ids") or []
    learning_object_id = None
    for span_id in anchors:
        linked = learning_objects_for_span(
            vault, repository, extraction_id=row["extraction_id"], span_id=span_id
        )
        if linked:
            learning_object_id = linked[0]
            break
    payload["escalation_learning_object_id"] = learning_object_id
    return payload


class ReaderSetInquiryStatusInput(ParamsModel):
    extraction_id: str
    # Any exchange in the inquiry; the status lands on its root's question.
    exchange_id: str
    resolution: str
    trigger: str = "chip"


@method("reader.set_inquiry_status", ReaderSetInquiryStatusInput)
def reader_set_inquiry_status(ctx: SidecarContext, params: ReaderSetInquiryStatusInput) -> dict[str, Any]:
    """Open, resolve, dismiss or reopen an inquiry (its root question's resolution)."""

    _vault, repository = _require_inquiry(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, exchange_id=params.exchange_id)
    try:
        result = RI.set_inquiry_status(
            repository,
            extraction_id=params.extraction_id,
            exchange_id=params.exchange_id,
            resolution=params.resolution,
            trigger=params.trigger,
        )
    except RI.InquiryError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({**result, "open_count": _QQ.count_open_questions(repository)})


class ReaderReconnectAnswerInput(ParamsModel):
    extraction_id: str
    exchange_id: str
    answer: str
    via: str = "rail"


@method("reader.reconnect_answer", ReaderReconnectAnswerInput)
def reader_reconnect_answer(ctx: SidecarContext, params: ReaderReconnectAnswerInput) -> dict[str, Any]:
    """The reconnect line's answer: yes resolves the root; quick check queues the
    passage-scoped question (never on the request path: a durable job writes it)."""

    vault, repository = _require_inquiry(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, exchange_id=params.exchange_id)
    try:
        result = RI.answer_reconnect(
            repository,
            extraction_id=params.extraction_id,
            exchange_id=params.exchange_id,
            answer=params.answer,
            via=params.via,
        )
    except RI.InquiryError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    response: dict[str, Any] = {
        "root_exchange_id": result["root_exchange_id"],
        "question_event_id": result["question_event_id"],
        "answer": result["answer"],
        "resolution": result["resolution"],
        "status": None,
        "batch_id": None,
        "message": None,
        "question": None,
    }
    if params.answer == "quick_check":
        existing = repository.inquiry_reader_authored_question(
            inquiry_root_event_id=result["root_exchange_id"], prompt_version=RQC.INQUIRY_PROMPT_VERSION
        )
        if existing is not None:
            response["status"] = "exists"
            response["question"] = _inquiry_question_payload(vault, repository, existing)
        else:
            from learnloop.ai import plan_fallback

            # Under the passage check's own price, as its job resolves it (fix
            # round L1): no offer or grant the job would refuse.
            with plan_fallback.priced_by(RQC.PASSAGE_CHECK_PRICE_SETTING):
                _provider, runtime, client = ready_canonical_ingest_provider(vault)
            if client is None:
                response["status"] = "provider_unavailable"
                response["message"] = (
                    getattr(runtime, "message", None)
                    or "LearnLoop's model is unavailable for a quick check."
                )
            else:
                response["status"] = "queued"
                response["batch_id"] = ctx.ingest_jobs.enqueue_reader_inquiry_check(
                    extraction_id=params.extraction_id,
                    inquiry_root_event_id=result["root_exchange_id"],
                    anchor_span_ids=result["anchor_span_ids"],
                )
    return versioned(response)


class ReaderInquiryQuestionInput(ParamsModel):
    extraction_id: str
    exchange_id: str
    # The batch reader.reconnect_answer queued: its job's state rides along,
    # so a failed, capped or unreachable check is said in place (F4).
    batch_id: str | None = None


def _inquiry_check_job(repository, batch_id: str, root_event_id: str) -> dict[str, Any] | None:
    """The state of the quick-check job ``batch_id`` -- only when it is this
    inquiry's (any other batch reads as None)."""

    jobs = repository.ingest_jobs_for_batch(batch_id)
    job = jobs[0] if jobs else None
    if (
        job is None
        or job.get("job_type") != "reader_quick_check"
        or (job.get("payload") or {}).get("inquiry_root_event_id") != root_event_id
    ):
        return None
    error = job.get("error") or {}
    ended = job.get("status") in ("failed", "cancelled")
    details = (error.get("details") if isinstance(error, dict) else None) or {}
    return {
        "status": job.get("status"),
        "error_code": error.get("code") if isinstance(error, dict) else None,
        "message": (error.get("message") if isinstance(error, dict) else None) if ended else None,
        # Which spend refusal it was (no_price or over_cap), so the Reader
        # names the right one (re-review F15).
        "refusal": (details.get("refusal") if isinstance(details, dict) else None) if ended else None,
    }


@method("reader.inquiry_question", ReaderInquiryQuestionInput)
def reader_inquiry_question(ctx: SidecarContext, params: ReaderInquiryQuestionInput) -> dict[str, Any]:
    """The inquiry's passage-scoped quick check, once authored (a cheap local
    read), and the state of the job writing it when ``batchId`` names one."""

    vault, repository = _require_inquiry(ctx)
    # Reader CA6b fix round 5: the passages named are this reading's (fail closed).
    require_identity(repository, extraction_id=params.extraction_id, exchange_id=params.exchange_id)
    try:
        root = RI.resolve_inquiry_root(
            repository, extraction_id=params.extraction_id, exchange_id=params.exchange_id
        )
    except RI.InquiryError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    row = repository.inquiry_reader_authored_question(
        inquiry_root_event_id=root["event_id"], prompt_version=RQC.INQUIRY_PROMPT_VERSION
    )
    response: dict[str, Any] = {"question": _inquiry_question_payload(vault, repository, row) if row else None}
    if params.batch_id:
        response["job"] = _inquiry_check_job(repository, params.batch_id, root["event_id"])
    return versioned(response)


class ReaderInquiryQuestionActionInput(ParamsModel):
    question_id: str
    action: str
    response: str | None = None
    self_check: str | None = None


@method("reader.inquiry_question_action", ReaderInquiryQuestionActionInput)
def reader_inquiry_question_action(
    ctx: SidecarContext, params: ReaderInquiryQuestionActionInput
) -> dict[str, Any]:
    """Answer, self-check (matches · partly · no) or dismiss an inquiry check.
    Formative: the row is the record; no attempt is written."""

    vault, repository = _require_inquiry(ctx)
    try:
        row = RQC.record_inquiry_action(
            repository,
            question_id=params.question_id,
            action=params.action,
            response_md=params.response,
            self_check=params.self_check,
        )
    except RQC.ReaderQuickCheckError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned({"question": _inquiry_question_payload(vault, repository, row)})


class ReaderLogActivityInput(ParamsModel):
    events: list[dict[str, Any]]


@method("reader.log_activity", ReaderLogActivityInput)
def reader_log_activity(ctx: SidecarContext, params: ReaderLogActivityInput) -> dict[str, Any]:
    """Record the Reader's funnel events (salience only; ids, kinds and timings,
    never learner text). All-or-nothing per call."""

    vault, repository = _require_inquiry(ctx)
    # Mobile v2 §3.4: under a phone origin each event records the device surface
    # ``phone_reader`` (from the origin, never the payload); the desktop's rows are unchanged.
    extra: dict[str, Any] = {}
    if ctx.request_origin is None:
        try:
            ids = RI.record_activity(repository, params.events, config=vault.config, **extra)
        except RI.InquiryError as exc:
            raise SidecarError("validation_error", str(exc)) from exc
        return versioned({"recorded": len(ids)})
    from learnloop_sidecar.phone_reader import PHONE_READER_SURFACE, once_per_job

    extra["device_surface"] = PHONE_READER_SURFACE

    def record() -> dict[str, Any]:
        try:
            ids = RI.record_activity(repository, params.events, config=vault.config, **extra)
        except RI.InquiryError as exc:
            raise SidecarError("validation_error", str(exc)) from exc
        return versioned({"recorded": len(ids)})

    # Codex review F5: an outbox intent's events and its job's receipt commit together, so a restart's re-run of
    # the job records nothing twice.
    return once_per_job(ctx, repository, record)


# ---------------------------------------------------------------------------
# Reader workbench RW3a: margin cues from the Guide (spec §6)
# ---------------------------------------------------------------------------

from learnloop.reader import reader_cues as RCU  # noqa: E402


def _require_cues(ctx: SidecarContext):
    vault, repository = _require_reader(ctx)
    if not RCU.cues_enabled(vault):
        raise SidecarError("cues_disabled", "Margin cues are switched off (cues.enabled = false).")
    return vault, repository


def _check_me_clip(text: str, limit: int) -> str:
    flat = " ".join(str(text or "").split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def check_me_proposal(vault: Any, repository: Any, extraction_id: str, cue: dict[str, Any]) -> dict[str, Any]:
    """"Check me" on a cue (spec §6.1): one short item on the cue's Learning
    Object, through ``find_practice`` under the Reader's caller (the
    question the learner answered left out). It proposes only: the plan's
    learner pick (or, with the plan off, the open) serves it."""

    from learnloop.instructional.policy import caller_for
    from learnloop.instructional.practice import propose_practice, service_enabled
    from learnloop.instructional.wiring import find_practice_injections
    from learnloop.practice_index.retrieval import IntentUnavailable, PracticeConstraints, find_practice
    from learnloop.source_retrieval.policy import PolicyRefused
    from learnloop_sidecar.handlers.practice_index import plan_minutes_estimator

    request = RCU.check_me_request(vault, cue)
    try:
        constraints = PracticeConstraints.from_mapping(request["constraints"])
        if service_enabled(vault):
            caller = caller_for(repository, "reader", extraction_id,
                                learning_object_ids=[str(cue["learning_object_id"])])
            result = propose_practice(
                vault, repository, request["query"], constraints, caller=caller, origin="rpc",
                **find_practice_injections(vault, estimator=plan_minutes_estimator(vault, repository)),
            )
        else:
            result = find_practice(vault, repository, request["query"], constraints, origin="rpc")
    except (PolicyRefused, IntentUnavailable, ValueError) as exc:
        return {"status": "failed", "reason": str(exc), "proposal_id": None}
    item = next((entry for entry in result.get("items") or [] if entry.get("practice_item_id")), None)
    if item is None:
        return {"status": "none", "proposal_id": result.get("proposal_id")}
    # The question as presented (method-explicit items): find_practice's
    # prompt carries a required method's instruction after the statement, so
    # the clip shortens only the statement and keeps the sentence whole.
    practice_item = vault.practice_items.get(str(item["practice_item_id"]))
    if practice_item is not None:
        prompt = fit_presented_prompt(practice_item.prompt, practice_item.required_method, 220, _check_me_clip)
    else:
        prompt = _check_me_clip(str(item.get("prompt") or ""), 220)
    return {
        "status": "found",
        "practice_item_id": item["practice_item_id"],
        "learning_object_id": item.get("learning_object_id") or cue.get("learning_object_id"),
        "prompt": prompt,
        "proposal_id": result.get("proposal_id"),
    }


class ReaderCueActionInput(ParamsModel):
    extraction_id: str
    cue_id: str
    action: str
    # "Not relevant, because…" (optional): judge feedback only.
    text: str | None = None


@method("reader.cue_action", ReaderCueActionInput)
def reader_cue_action(ctx: SidecarContext, params: ReaderCueActionInput) -> dict[str, Any]:
    """A tap on a margin cue: open, check me, not relevant (and its undo).

    One salience-only event and a ``learner_card`` verdict (task
    ``passage_cue``); "check me" also proposes one item for an ordinary
    attempt on your own. Display only: nothing reaches evidence."""

    vault, repository = _require_cues(ctx)
    resolved = resolve_extraction_id(repository, params.extraction_id)
    if resolved is None:
        raise SidecarError(
            "extraction_not_found", f"No extraction resolves for {params.extraction_id!r}."
        )
    try:
        plan = RG.build_guide_plan(vault, repository, extraction_id=resolved)
        cue = RCU.find_cue(vault, repository, extraction_id=resolved, cue_id=params.cue_id, plan=plan)
        result = RCU.record_cue_tap(
            repository, extraction_id=resolved, cue=cue, action=params.action, text=params.text,
        )
    except RCU.CueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    response: dict[str, Any] = {**result, "check": None}
    if params.action == "check_me":
        response["check"] = check_me_proposal(vault, repository, resolved, cue)
    return versioned(response)


class ReaderCuePreferencesInput(ParamsModel):
    source_id: str | None = None


@method("reader.cue_preferences", ReaderCuePreferencesInput)
def reader_cue_preferences(ctx: SidecarContext, params: ReaderCuePreferencesInput) -> dict[str, Any]:
    """The learner's cue preferences (Settings, the Guide's footer). Reports
    the kill switch, like ``reader.prompt_contract``: switched off it says so."""

    vault, _repository = ctx.require_vault()
    return versioned(RCU.preferences(vault, source_id=params.source_id))


class ReaderSetCuePreferencesInput(ParamsModel):
    extraction_id: str | None = None
    source_id: str | None = None
    density: str | None = None
    source_off: bool | None = None
    via: str = "footer"


@method("reader.set_cue_preferences", ReaderSetCuePreferencesInput)
def reader_set_cue_preferences(ctx: SidecarContext, params: ReaderSetCuePreferencesInput) -> dict[str, Any]:
    """Change the margin-mark density, or switch cues off (or back on) for a
    book. Remembered in the vault's ``[cues]`` config, so it holds across
    devices; logged as a salience-only event. No change, no write."""

    from learnloop.ops.settings_store import SettingsStoreError, apply_config_updates

    vault, repository = _require_cues(ctx)
    try:
        updates, events = RCU.preference_changes(
            vault, density=params.density, source_id=params.source_id, source_off=params.source_off,
            via=params.via,
        )
    except RCU.CueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    if updates:
        try:
            apply_config_updates(vault.root / "learnloop.toml", updates)
        except SettingsStoreError as exc:
            raise SidecarError(exc.code, str(exc)) from exc
        ctx.reload(maintenance=False)
        vault, repository = ctx.require_vault()
        RCU.log_preference_events(repository, events, extraction_id=params.extraction_id)
    return versioned(RCU.preferences(vault, source_id=params.source_id))
