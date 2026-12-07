"""What the phone may call: a frozen mapping, default-deny (spec §4.5, T3).

Each entry names a method that exists in ``METHOD_REGISTRY`` and says how the host
runs it: ``short`` on the RPC worker, ``long`` as a durable accepted job (§6.3).
``retry_safe`` is the client's retry policy (§6.2). Constraints run in the adapter
before dispatch and raise :class:`ParamRejected` (422 ``validation_error``).

Constraints name parameters by their field name; both spellings the sidecar's
``ParamsModel`` accepts (``notes_md_path``, ``notesMdPath``) are the same field.
Anything a phone sends that the method's model does not declare is refused by the
model itself (``extra="forbid"``), so an unknown parameter never reaches a handler.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping


class ParamRejected(ValueError):
    """A parameter the phone may not send; the host answers 422 validation_error."""

    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def _snake(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])([A-Z])", lambda match: "_" + match.group(1).lower(), name)


def _fields(params: Mapping[str, Any]) -> dict[str, Any]:
    return {_snake(str(key)): value for key, value in params.items()}


#: §4.5, last constraint: a parameter naming a vault path, file or directory is
#: rejected for every method. Matched on the field name's words, so ``notes_md_path``
#: matches and ``practice_item_id`` does not.
_PATH_WORDS = frozenset({"path", "paths", "file", "files", "filename", "dir", "directory", "folder", "vault", "root"})


def reject_path_parameters(params: Mapping[str, Any]) -> None:
    for name in _fields(params):
        if _PATH_WORDS.intersection(name.split("_")):
            raise ParamRejected(name, f"{name} is not available from the phone")


def _no_constraint(_params: Mapping[str, Any]) -> None:
    return None


def _reject(*names: str) -> Callable[[Mapping[str, Any]], None]:
    def check(params: Mapping[str, Any]) -> None:
        fields = _fields(params)
        for name in names:
            if fields.get(name) is not None:
                raise ParamRejected(name, f"{name} is not available from the phone")

    return check


def _submission_required(params: Mapping[str, Any]) -> None:
    value = _fields(params).get("submission_id")
    if not isinstance(value, str) or not value.strip():
        raise ParamRejected("submission_id", "submission_id is required")


def _all(*checks: Callable[[Mapping[str, Any]], None]) -> Callable[[Mapping[str, Any]], None]:
    def check(params: Mapping[str, Any]) -> None:
        for one in checks:
            one(params)

    return check


#: The phone has no self-grading UI (§4.5); a stuck or answered submit is graded on
#: the desktop's routes or fails with ``grading_fallback_required``. Photo and voice
#: transcriptions (``answer_transcription_id``) are M2b's and its model has no field yet.
#: A diagnostic probe's presentation (``probe_presentation_id``) is answered on the phone from
#: mobile v2 V3 on (owner decision D3), behind the host's ``phone_probes``: with it off the host
#: refuses it here (:func:`check_probe_parameters`), as M2 and V2 did, and below the vault's
#: successor tag the shared handler refuses it. G10's cap boundary then holds by the admission's
#: transaction (``practice.get_probe_contract`` under a phone origin), not by construction.
_SUBMIT = _all(_submission_required, _reject("self_grade"))


@dataclass(frozen=True)
class MobileMethod:
    name: str
    milestone: str
    kind: Literal["short", "long"]
    retry_safe: bool
    param_constraints: Callable[[Mapping[str, Any]], None]


def _short(name: str, *, retry_safe: bool, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "M2", "short", retry_safe, constraints)


def _long(name: str, constraints=_no_constraint) -> MobileMethod:
    # A long method's acceptance is keyed by request_id, so it is always safe to retry (§6.2).
    return MobileMethod(name, "M2", "long", True, constraints)


_M2 = (
    # Sessions. Starting, adopting and ending are not retried automatically; §6.5's
    # compare-and-swap makes a manual retry safe.
    # ``notes_md_path`` falls to the path rule below; ``replace`` is §6.5's start fresh.
    _short("start_session", retry_safe=False),
    _short("adopt_session", retry_safe=False),
    _short("get_session", retry_safe=True),
    _short("end_session", retry_safe=False),
    _short("update_session_checkpoint", retry_safe=True),
    _short("clear_session_checkpoint", retry_safe=True),
    # Serving: eligibility comes from the origin, never a parameter (§6.4, §6.8).
    # A proposal pick belongs to Find practice, which the phone does not have.
    _short("get_today_queue", retry_safe=True),
    _short("open_queue_item", retry_safe=True),
    _short("get_practice_item", retry_safe=True, constraints=_reject("proposal_id", "source_exercise_import_id")),
    _short("get_probe_contract", retry_safe=True),
    # Answering.
    _short("save_practice_draft", retry_safe=True),
    _long("submit_attempt", _SUBMIT),
    _long("submit_dont_know", _SUBMIT),
    _short("skip_practice_item", retry_safe=False),
    _short("acknowledge_practice_submission", retry_safe=True),
    # Feedback.
    _short("get_feedback", retry_safe=True),
    _short("get_attempt", retry_safe=True),
    _short("get_grading_clarification", retry_safe=True),
    _long("answer_grading_clarification"),
    # Slice 1 landed, so §4.5's "once Slice 1 lands" holds.
    _short("diagnosis_status", retry_safe=True),
    # The diagnosis's follow-up questions. Each call writes a new report, so it is not retried.
    _short("submit_eliciting_response", retry_safe=False),
)

def _v2_short(name: str, *, retry_safe: bool, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "V2", "short", retry_safe, constraints)


def _v2_long(name: str, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "V2", "long", True, constraints)


def _contest_required(params: Mapping[str, Any]) -> None:
    """The phone's regrade is "I think I was right" (UX Phase 4 §7.5): a reason, possibly empty, and
    the contest's own key, which is the job's request id, so a retry records and queues it once."""

    fields = _fields(params)
    if not isinstance(fields.get("learner_reason"), str):
        raise ParamRejected("learner_reason", "learner_reason is required")
    contest = fields.get("contest_id")
    if not isinstance(contest, str) or not contest.strip():
        raise ParamRejected("contest_id", "contest_id is required")


#: Mobile v2 stage V2 (spec §8): Today is the shared plan (J1, J5, J6, owner decision D1), the
#: router's visible decisions (J4), feedback parity without probes (J2, J3 partial) and the item's
#: own hints (J16 partial). ``next_plan_item`` is long-capable (§2.2): a decision at a boundary can
#: call a model (RO4's LLM policy), so it is a job with the 15 s wait. Every plan write that names a
#: session checks its owner in the shared handler (§5.6); the phone's eligibility is the origin's.
#: No generated probe is served or answered (V3), so ``followup_next`` is not here.
_V2 = (
    # J1: Today and the plan with Next.
    _v2_short("get_daily_plan", retry_safe=True),
    _v2_short("get_today_headline", retry_safe=True),
    _v2_short("get_start_summary", retry_safe=True),
    _v2_long("next_plan_item"),
    _v2_short("set_plan_minutes", retry_safe=False),
    _v2_short("plan_keep_going", retry_safe=False),
    _v2_short("plan_more_new", retry_safe=False),
    _v2_short("plan_reading_ended", retry_safe=False),
    # A proposal pick belongs to Find practice, which the phone does not have.
    _v2_short("plan_learner_pick", retry_safe=False,
              constraints=_reject("proposal_id", "source_exercise_import_id")),
    # J4: read only.
    _v2_short("router_objective_explain", retry_safe=True),
    # J2: reveals, the diagnosis card's tap, the contest and the follow-up rating.
    _v2_short("record_answer_display", retry_safe=True),
    _v2_short("record_diagnosis_feedback", retry_safe=False),
    _v2_long("trigger_regrade", _contest_required),
    _v2_short("rate_followup", retry_safe=False),
    # J3 without probes: the held feedback and its ways out, and the optional marks.
    _v2_short("followup_status", retry_safe=True),
    _v2_short("followup_continue_without", retry_safe=False),
    _v2_short("followup_show_anyway", retry_safe=False),
    _v2_short("record_hypothesis_exposure", retry_safe=False),
    _v2_short("record_hypothesis_mark", retry_safe=False),
    # J16 partial: an item's own hint, revealed on the phone (telemetry; submit counts it).
    _v2_short("practice.record_hint_reveal", retry_safe=False),
)

def _v3_short(name: str, *, retry_safe: bool, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "V3", "short", retry_safe, constraints)


#: Mobile v2 stage V3 (spec §8; owner decision D3): probes and cold checks on the phone. A generated
#: follow-up probe is opened by Next on the miss's feedback (FG1 §6.1), burned at that serve on the
#: phone's surface and refused on the desktop; a probe's answer names its presentation (``_SUBMIT``).
#: ``followup_next`` can write (a pending workflow's Next request, a recovery, a retirement), so it is
#: not retried automatically. The kill switch ``phone_probes`` refuses it (``phone_probes_off``).
_V3 = (
    _v3_short("followup_next", retry_safe=False),
)

#: Spec_instruct_handoff_v1 §3a (IH0): start the next boundary's objective job while feedback shows. Writes nothing and
#: returns no step, so it isn't the peek the phone doesn't make (mobile v2 §4.5). Short: it returns once the job is
#: started, and the model calls run on the job's own threads. Not retried: the phone ignores a failure, and the serve
#: decides as it did before.
_IH0 = (
    MobileMethod("plan_prefetch", "IH0", "short", False, _no_constraint),
)

def _preference_key_required(params: Mapping[str, Any]) -> None:
    """IH3: the phone names its choice's own key (``preference_id``), so a retried send is answered as it was made and
    writes once: that is what makes the method safe to retry."""

    key = _fields(params).get("preference_id")
    if not isinstance(key, str) or not key.strip():
        raise ParamRejected("preference_id", "preference_id is required")


#: Instruct hand-off IH3 (spec_instruct_handoff_v1 §6): "Something else would help". The options are a read of what the
#: plan could do (it draws nothing); the choice is a plan write that names its own key, serves a practice block the
#: phone can show and, for a lesson or a reading, only logs it (the phone's lessons are V6's, its reader V4's).
_IH3 = (
    MobileMethod("plan_something_else_options", "IH3", "short", True, _no_constraint),
    MobileMethod("plan_something_else", "IH3", "short", True, _preference_key_required),
)

#: Lessons you can find (the owner's Q5, Dec 6): the phone serves no lesson until V6, but its Today says which lesson is
#: open and that it waits on the desktop. A read (no model call, nothing written); its "Teach me this" is IH3's choice.
_LF = (
    MobileMethod("lesson.open_lessons", "LF", "short", True, _no_constraint),
)


def _v4_short(name: str, *, retry_safe: bool, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "V4", "short", retry_safe, constraints)


def _v4_long(name: str, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "V4", "long", True, constraints)


def _phone_save(params: Mapping[str, Any]) -> None:
    """The selection sheet's *Save* (§3.5) is a plain highlight: the presets that ask for synthesis and the
    session-bound captures stay on the desktop."""

    fields = _fields(params)
    if fields.get("action") != "highlight":
        raise ParamRejected("action", "Only a highlight is saved from the phone")
    _reject("session_id")(params)


def _phone_answer(params: Mapping[str, Any]) -> None:
    """The dose arm's extra question, answered on the phone as the desktop's quick-check card answers it (Codex
    review of V4, F9): ``answered`` with the learner's words. *Don't bring this back* stays on the desktop."""

    if _fields(params).get("action") != "answered":
        raise ParamRejected("action", "Only an answer is sent from the phone")


#: Mobile v2 stage V4 (spec §8; owner decision D4): the phone Reader, text first. Each runs the desktop's handler;
#: under a phone origin the handler withholds protected material (``learnloop_sidecar.phone_reader``) and records
#: the surface. The three outbox intents (§5.4: progress, activity, a dose event) are ``long``: their acceptance is
#: keyed by the phone's ``request_id`` (``mobile_jobs``), so an outbox replay is coalesced, never recorded twice,
#: and the row each writes is exactly the desktop's. ``reader.ask`` is a job too (§2.1 J8): a model call under the
#: desktop's routes and budgets (D2). A cold administration is the server's to know: the phone never sends one.
_V4 = (
    _v4_short("reader.prompt_contract", retry_safe=True),
    _v4_short("reader.render_view", retry_safe=True),
    _v4_short("reader.guide_plan", retry_safe=True),
    _v4_short("reader.get_progress", retry_safe=True),
    _v4_short("reader.saved_place", retry_safe=True),
    _v4_long("reader.mark_section_progress"),
    _v4_long("reader.log_activity"),
    # The dose arm's draw is made once per visit and boundary before anything is shown; not retried automatically.
    _v4_short("reader.dose_offer", retry_safe=False),
    _v4_long("reader.dose_offer_event"),
    # A taken extra question is answered through the desktop's quick-check action (Codex review F9): a state set on
    # the question's row, the same answer twice is the same row, so a retry is safe.
    _v4_short("reader.authored_question_action", retry_safe=True, constraints=_phone_answer),
    _v4_long("reader.ask",_reject("cold_active", "cold_attempt_id", "workbench_session_id")),
    _v4_short("reader.ask_history", retry_safe=True),
    _v4_short("reader.capture", retry_safe=True, constraints=_phone_save),
    # *As printed* after feedback (CA7): the desktop's Feedback reads the item's print through this, whose
    # server decides what may show (the problem's own blocks, the cold rule); a read.
    _v4_short("practice.as_printed", retry_safe=True),
    # The Read tab's books (read only); V7 adds the rest of J15.
    _v4_short("get_source_library", retry_safe=True),
)

# WB3 (spec_reader_workbench_v3_and_daily_adherence.md §9): phone Waiting Room, Calm Rings, Pause/Rest Days,
# Cliffhangers, Zero-Sigh wrap-up, exponential-backoff deferral, friction reaction chips, post-answer motivation
# anchors, and 1-tap spoken Explain-Back blocks.
def _wb3_short(name: str, *, retry_safe: bool, constraints=_no_constraint) -> MobileMethod:
    return MobileMethod(name, "WB3", "short", retry_safe, constraints)


_WB3 = (
    _wb3_short("adherence.launch_surface", retry_safe=True),
    _wb3_short("adherence.set_pause_day", retry_safe=True),
    _wb3_short("adherence.set_cliffhanger", retry_safe=False),
    _wb3_short("adherence.wrap_up_summary", retry_safe=True),
    _wb3_short("practice.defer_not_now", retry_safe=False),
    _wb3_short("practice.record_reaction", retry_safe=False),
    _wb3_short("practice.motivation_anchor", retry_safe=True),
    _wb3_short("pad.spoken.transcribe", retry_safe=False),
)

ALLOWLIST: Mapping[str, MobileMethod] = MappingProxyType({entry.name: entry for entry in (*_M2, *_V2, *_V3, *_V4, *_IH0, *_IH3, *_LF, *_WB3)})

#: Mobile v2 V4: what ``phone_reader`` off refuses (``phone_reader_off``): the phone is V3's.
READER_METHODS = frozenset(entry.name for entry in _V4)

#: Mobile v2 V3: what ``phone_probes`` off refuses (``phone_probes_off``), so the phone is V2's.
PROBE_METHODS = frozenset({"followup_next"})
#: Mobile v2 V3: parameters only a phone that answers probes may send (refused with ``phone_probes`` off).
_PROBE_PARAMETERS = {"submit_attempt": ("probe_presentation_id",), "submit_dont_know": ("probe_presentation_id",)}


def check_probe_parameters(name: str, params: Mapping[str, Any], *, phone_probes: bool) -> None:
    """With the host's ``phone_probes`` off, a submit naming a probe's presentation is refused, as V2 refused it."""

    if phone_probes:
        return
    _reject(*_PROBE_PARAMETERS.get(name, ()))(params)

#: The plan's methods (J1): the kill switch ``phone_plan`` in ``mobile.toml`` refuses them
#: (``phone_plan_off``), and the phone's Today is M2a's queue again.
PLAN_METHODS = frozenset({
    "get_daily_plan", "get_today_headline", "get_start_summary", "next_plan_item", "set_plan_minutes",
    "plan_keep_going", "plan_more_new", "plan_reading_ended", "plan_learner_pick", "plan_prefetch",
    "plan_something_else_options", "plan_something_else",
})

#: The phone's API generation (mobile v2 §5.2). v2 adds methods and endpoints and changes no
#: existing contract, so it stays 1; a breaking change would add ``/api/v2/``.
API_VERSION = 1


def allowlist_digest() -> str:
    """What the client was built against, as one hash (mobile v2 §5.2).

    ``GET /api/v1/meta`` answers it and the PWA build embeds it (``phoneMethods.ts``); a
    mismatch is a stale cached app, which offers a reload. It covers what the client's own
    code depends on: each method's name, kind and retry policy, and the API generation.
    The constraints are the host's alone, so a stricter one does not ask the phone to reload.
    """

    rows = [[entry.name, entry.kind, entry.retry_safe] for entry in sorted(ALLOWLIST.values(), key=lambda one: one.name)]
    encoded = json.dumps({"api_version": API_VERSION, "methods": rows}, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def validate_envelope(value: object) -> dict:
    if (
        not isinstance(value, dict)
        or set(value) - {"method", "params", "request_id"}
        or not isinstance(value.get("method"), str)
        or not value["method"].strip()
        or not isinstance(value.get("params", {}), dict)
        or ("request_id" in value and (
            not isinstance(value["request_id"], str)
            or not value["request_id"].strip()
            or len(value["request_id"]) > 256
        ))
    ):
        raise ValueError("invalid RPC envelope")
    return value


def check_parameters(method: MobileMethod, params: Mapping[str, Any]) -> None:
    """Every constraint on one call (§4.5), before anything is dispatched."""

    reject_path_parameters(params)
    method.param_constraints(params)
