"""Teacher TE2: probes inside a lesson (spec_teacher_v1 rev 5 §11.3, §9 ``serve_probe``, §9.1, §11.9, §18.2).

``serve_probe {node, readings, p}`` asks LearnLoop for one question, written for this learner, served cold:

1. **The request** (:func:`request`), in one transaction with the accepted turn's other effects: a ``serve_probe``
   ledger entry (the readings' words, after the output guards; the probe's ref and the attempt id minted now), the
   ``lesson_probe_correct`` forecast receipt (bound to that attempt id, so written BEFORE the probe can be served),
   FG1's generation job (kind ``lesson``, deduplicated on (lesson, node)) and one ``probe`` episode row (TE2-log's
   log, behind ``teacher.episode_log``).
2. **Generation** is FG1's authoring operation on the frontier route, in the background worker
   (``learnloop.followup_run.lesson_probe``); it reports back through :func:`record_ready` (the item, FG1's
   single-use identity with ``source = 'lesson'``, and its admission receipt) or :func:`record_refused` (why no
   question: a reserved-question match, protection unreadable, not admitted, the route, its two runs failed).
3. **Serving** (:func:`serve`): when the lesson shows a ready probe, FG1's atomic first-serve claim burns it (surface
   ``lesson``) and the question opens like any cold question: no sources, no tutor, the teacher silent (§9.1
   ``cold_attempt``: no teacher call is made and no read action runs until the grade is back).
4. **The answer** (:func:`record_answer`): the blind grader sees the answer only; one ``diagnostic_probe`` attempt
   through the attempts path (full evidence under the existing admissibility rule), its independence read from the
   reveal ledger's topic-wide check (an answer after the lesson showed text on the topic is recorded as not
   independent, as FG1 records an exposed probe answer), then the item is retired so no door ever opens it again.
5. **Retired unused** (:func:`retire`) on "Teach it anyway" or at the lesson's close: its queued job never runs, a
   generated item is retired, a late generator's item is retired when it lands.

A probe's readings are not ``causal_hypotheses`` rows: they live in the lesson's payloads and its episode row, and a
lesson probe never resolves a cause factor. Ids, enums and numbers only in every row.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import lessons as store
from learnloop.ids import new_ulid

#: The ledger's probe steps (``lesson_turns.action``).
REQUEST = "serve_probe"
READY = "probe_ready"
REFUSED = "probe_refused"
SERVED = "probe_served"
ANSWER = "probe_answer"
RESULT = "probe_result"
RETIRED = "probe_retired"
#: Why a probe was not prepared (``lesson_episodes.refusal_reason``, migration 248).
REFUSAL_REASONS: tuple[str, ...] = ("reserved_match", "protection_unavailable", "not_admitted", "generation_failed",
                                    "route_unavailable", "lesson_closed", "switch_off")
ATTEMPT_TYPE = "diagnostic_probe"
ENTRY_SURFACE = "lesson"
EVIDENCE_ORIGIN = "lesson_probe"
#: What the learner reads (code-owned words, no jargon).
PREPARING = "Preparing a question on this…"
#: A ready question shown to a desk window (spec §11.1; the owner's interim until RD7's administration guard): it is
#: administered on the full lesson screen, never in a window, so a window's read leaves it unserved.
WAITING = "A quick question is waiting · it is asked on the lesson screen"
#: A ready question while a lesson step holds the lesson lock (lesson steps LS2 §7.4): the read-only view serves nothing.
WAITING_FOR_STEP = "A quick question is waiting"

_HELD = ContextVar("lesson_probe_serving_held", default=False)


@contextmanager
def held_serving(held: bool) -> Iterator[None]:
    """Reads made for a desk window (``held``): a ready probe is not served (no first-serve claim, no question)."""

    token = _HELD.set(bool(held))
    try:
        yield
    finally:
        _HELD.reset(token)


def serving_held() -> bool:
    return _HELD.get()
NOT_PREPARED = "couldn't prepare that question"


@dataclass
class Probe:
    """One probe of a lesson, read back from its ledger."""

    ref: str
    node: str
    learning_object_id: str | None
    readings: list[str]
    p: float
    attempt_id: str
    forecast_key: str | None
    requested_by: str
    status: str = "preparing"  # preparing | ready | served | answered | refused | retired
    item_id: str | None = None
    reason: str | None = None
    result: dict[str, Any] = field(default_factory=dict)

    @property
    def unanswered(self) -> bool:
        return self.status in ("preparing", "ready", "served")


def probes(turns: Sequence[Mapping[str, Any]]) -> list[Probe]:
    """Every probe of a lesson, in request order, with its current status."""

    out: dict[str, Probe] = {}
    for entry in turns:
        data = entry.get("payload") or {}
        action = entry["action"]
        ref = str(data.get("probe_ref") or "")
        if action == REQUEST and ref:
            out[ref] = Probe(ref=ref, node=str(data.get("node")), learning_object_id=data.get("learning_object_id"),
                             readings=[str(text) for text in data.get("readings") or []], p=float(data.get("p") or 0.0),
                             attempt_id=str(data.get("attempt_id")), forecast_key=data.get("forecast_key"),
                             requested_by=str(entry["id"]))
            continue
        probe = out.get(ref)
        if probe is None:
            continue
        if action == READY and probe.status == "preparing":
            probe.status, probe.item_id = "ready", str(data.get("item_id"))
        elif action == REFUSED and probe.status == "preparing":
            probe.status, probe.reason = "refused", str(data.get("reason") or "not_admitted")
        elif action == SERVED and probe.status in ("ready", "served"):
            probe.status = "served"
        elif action == RESULT:
            probe.status, probe.result = "answered", dict(data)
        elif action == RETIRED and probe.unanswered:
            probe.status, probe.reason = "retired", str(data.get("reason") or "")
    return list(out.values())


def unanswered(turns: Sequence[Mapping[str, Any]]) -> Probe | None:
    return next((probe for probe in probes(turns) if probe.unanswered), None)


def open_probe(turns: Sequence[Mapping[str, Any]]) -> Probe | None:
    """The probe being answered (served, no answer yet): the teacher is silent until its grade is back."""

    return next((probe for probe in probes(turns) if probe.status == "served"), None)


# =============================================================================
# The request (the accepted turn's effect)
# =============================================================================


def contract_problem(vault: Any, state: Any, turn_obj: Any, index: int, request: Any) -> str | None:
    """A correctable problem with a ``serve_probe`` request, named by location (never by text), or None."""

    from learnloop.teacher import episodes as E

    at = f"requests[{index}]"
    readings = [str(text).strip() for text in getattr(request, "readings", None) or []]
    if not request.node or request.p is None or not readings or any(not text for text in readings):
        return f"{at}: serve_probe needs node, one to four readings and p"
    if not E.node_known(state, turn_obj, str(request.node)):
        return f"{at}.node: not a node of your plan; name one of the plan's node ids"
    if E.node_lo(vault.learning_objects, state, turn_obj, str(request.node)) is None:
        return f"{at}.node: a probe needs a node on one of the lesson's topics (its lo_id)"
    if state.open_check is not None or turn_obj.check is not None:
        return f"{at}: a check is open; ask for a question before or after it, not during it"
    known = probes(state.turns)
    if any(probe.unanswered for probe in known) or sum(1 for r in turn_obj.requests if r.action == REQUEST) > 1:
        return f"{at}: a question is already being prepared or answered; wait for it"
    if any(probe.node == str(request.node) for probe in known):
        return f"{at}.node: this node already had its question; one question per node"
    if len(known) >= int(vault.config.teacher.placement.max_probes):
        return f"{at}: this lesson has asked all the questions it may ({vault.config.teacher.placement.max_probes})"
    return None


def logged_fields(turn_obj: Any) -> list[tuple[str, str]]:
    """``(location, text)`` of a TE2 request's words a ledger entry or a row keeps: a probe's readings and node, a
    gap's words and ref. They pass the output guards and the identifier guard before the turn is accepted."""

    out: list[tuple[str, str]] = []
    for index, request in enumerate(getattr(turn_obj, "requests", None) or []):
        at = f"requests[{index}]"
        if request.action == REQUEST:
            out.append((f"{at}.node", str(request.node or "")))
            out.extend((f"{at}.readings[{position}]", str(text or ""))
                       for position, text in enumerate(getattr(request, "readings", None) or []))
        elif request.action == "propose_gap":
            out.append((f"{at}.gap", str(getattr(request, "gap", None) or "")))
            out.append((f"{at}.ref", str(getattr(request, "ref", None) or "")))
    return [(location, text) for location, text in out if text]


def request(vault: Any, repository: Any, state: Any, turn_obj: Any, req: Any, *, append: Callable[..., Any],
            effect_refs: Mapping[str, Any] | None, family: str, prompt: str, doctrine: str, model: str | None,
            clock: Clock | None) -> dict[str, Any]:
    """The probe's request: the ledger entry, the forecast receipt (before any serve), the generation job and the
    episode row, in the caller's transaction. Returns the entry's payload."""

    from learnloop.followup_serve import queue
    from learnloop.scheduling.forecast_receipts import (
        LESSON_PROBE_ATTEMPT,
        LESSON_PROBE_CORRECT,
        ForecastReceipt,
        record_receipts,
    )
    from learnloop.teacher import episodes as E

    node = str(req.node)
    lo = E.node_lo(vault.learning_objects, state, turn_obj, node)
    ref = f"p{len(probes(state.turns)) + 1}"
    attempt_id = new_ulid()
    readings = [" ".join(str(text).split()) for text in req.readings]
    p = float(req.p)
    now = utc_now_iso(clock)
    key = f"{LESSON_PROBE_CORRECT}:{state.lesson_id}:{ref}"
    receipt = ForecastReceipt(
        receipt_key=key, kind=LESSON_PROBE_CORRECT, forecaster="teacher", forecaster_version=family,
        scope="lesson_probe", decision_kind="lesson", binding_kind=LESSON_PROBE_ATTEMPT, event="lesson_probe_correct",
        forecast={"emission_alphabet": ["success", "failure"],
                  "predicted_outcomes": {"success": round(p, 8), "failure": round(1.0 - p, 8)}},
        inputs={"lesson_id": state.lesson_id, "probe_ref": ref, "node_id": node, "learning_object_id": lo,
                "attempt_id": attempt_id, "readings": len(readings), "family": family},
        parameters=[{"name": "p", "value": p, "provenance": "model"}],
        versions={"doctrine": doctrine, "prompt": prompt}, inputs_as_of=now, p=p,
        columns={"decision_ref": state.lesson_id, "learning_object_id": lo})
    written = record_receipts(repository, [receipt], vault=vault, clock=clock, created_at=now)
    job_id = queue.enqueue_lesson(repository, state.lesson_id, node, clock=clock)
    data = {"probe_ref": ref, "node": node, "learning_object_id": lo, "readings": readings, "p": p,
            "attempt_id": attempt_id, "forecast_key": key if written else None, "generation_job_id": job_id,
            "model": model}
    entry = append(actor="teacher", action=REQUEST, refs=effect_refs, payload=data)
    if "episodes" in state.capabilities:
        E.open_episode(repository, lesson=state.lesson, brief=state.brief, kind="probe", opened_by=str(entry["id"]),
                       opened_at=now, node_id=node, learning_object_id=lo, hypotheses=readings,
                       hypothesis_payload_id=str(entry["id"]), teacher_p=p,
                       teacher_forecast_receipt_id=key if written else None, refs={"generation_job_id": job_id})
    return data


# =============================================================================
# The worker's report (followup_run.lesson_probe)
# =============================================================================


def _probe_of(connection: Any, lesson_id: str, node_id: str) -> tuple[dict[str, Any] | None, Probe | None]:
    lesson = store.lesson(connection, lesson_id)
    if lesson is None:
        return None, None
    turns = store.turns(connection, lesson_id)
    return lesson, next((probe for probe in probes(turns) if probe.node == node_id), None)


def pending_request(repository: Any, lesson_id: str, node_id: str) -> tuple[dict[str, Any] | None, Probe | None]:
    """The lesson and its probe on ``node_id`` (the worker's read), or Nones."""

    with repository.connection() as connection:
        return _probe_of(connection, lesson_id, node_id)


def record_ready(vault: Any, repository: Any, *, lesson_id: str, node_id: str, item_id: str,
                 receipt: Mapping[str, Any], clock: Clock | None = None,
                 terminal: Callable[[Any], Any] | None = None) -> bool:
    """The generated question is admitted: its ``probe_ready`` entry with the admission receipt. A late generator
    (the probe was retired, or its lesson closed, while the model wrote) retires the item at once: it is never
    served. Returns whether the probe can now be served.

    ``terminal`` (lesson steps LS2 §7.5, the worker's): the generation job's terminal state, written in the same
    transaction as the entry (or the late retirement), so no outcome is left owed once the job is terminal."""

    from learnloop.followup_serve import identity

    with repository.atomic():
        connection = repository.connection()
        lesson, probe = _probe_of(connection, lesson_id, node_id)
        ready = not (lesson is None or probe is None or probe.status != "preparing"
                     or lesson.get("closed_at") is not None)
        if not ready:
            identity.retire(repository, item_id, reason="lesson_probe_unused", clock=clock)
        else:
            store.append_turn(connection, lesson_id=lesson_id, actor="code", action=READY, validation="ok",
                              refs={"item": item_id}, payload={"probe_ref": probe.ref, "item_id": item_id,
                                                               "admission": dict(receipt)},
                              created_at=utc_now_iso(clock))
        if terminal is not None:
            terminal(repository.connection())
    return ready


def record_refused(vault: Any, repository: Any, *, lesson_id: str, node_id: str, reason: str,
                   clock: Clock | None = None, terminal: Callable[[Any], Any] | None = None,
                   check: str | None = None) -> bool:
    """No question passed: the ``probe_refused`` entry and its episode closed ``refused`` with the reason. The
    teacher is told "couldn't prepare that question". ``terminal``: as :func:`record_ready`'s (written whether or not
    the probe was still preparing). ``check``: which check refused it, as a code (one reason covers several checks,
    and without it a refusal cannot be traced afterwards); kept on the entry only, never shown to the teacher."""

    reason = reason if reason in REFUSAL_REASONS else "not_admitted"
    now = utc_now_iso(clock)
    payload: dict[str, Any] = {"probe_ref": None, "reason": reason}
    if check:
        payload["check"] = str(check)
    with repository.atomic():
        connection = repository.connection()
        lesson, probe = _probe_of(connection, lesson_id, node_id)
        written = not (lesson is None or probe is None or probe.status != "preparing")
        if written:
            payload["probe_ref"] = probe.ref
            store.append_turn(connection, lesson_id=lesson_id, actor="code", action=REFUSED, validation="ok",
                              refs={}, payload=payload, created_at=now)
            _close_episode(repository, lesson_id, probe, closed_at=now, reason="refused",
                           outcome={"refusal_reason": reason})
        if terminal is not None:
            terminal(repository.connection())
    return written


#: The job error the probe worker records when the lesson lock file could not be opened (lesson steps LS2, §7.6).
LOCK_UNAVAILABLE_ERROR = "lesson_lock_unavailable"


def reconcile_lock_failures(vault: Any, repository: Any, lesson_id: str, turns: Sequence[Mapping[str, Any]], *,
                            clock: Clock | None = None) -> bool:
    """LS2 review fix: a probe whose generation job ended ``failed`` because the lesson lock could not be opened is
    still ``preparing`` (nothing could be written into the lesson then). Called by a lesson step or a writing view, under
    the lesson lock: its refusal is recorded now (``generation_failed``: the teacher is told "couldn't prepare that
    question"), with no new generation. Returns whether one was recorded."""

    from learnloop.followup_serve.queue import lesson_dedupe_key

    stranded = [probe for probe in probes(turns) if probe.status == "preparing"]
    if not stranded:
        return False
    recorded = False
    for probe in stranded:
        with repository.connection() as connection:
            found = connection.execute(
                "SELECT state, last_error FROM followup_generation_jobs WHERE dedupe_key = ?",
                (lesson_dedupe_key(lesson_id, probe.node),)).fetchone()
        if found is not None and found[0] == "failed" and found[1] == LOCK_UNAVAILABLE_ERROR:
            recorded = record_refused(vault, repository, lesson_id=lesson_id, node_id=probe.node,
                                      reason="generation_failed", clock=clock) or recorded
    return recorded


def _close_episode(repository: Any, lesson_id: str, probe: Probe, *, closed_at: str, reason: str,
                   outcome: Mapping[str, Any]) -> None:
    """Close the probe's own episode row (opened by its request), once."""

    from learnloop.teacher import episodes as E

    fields = dict(outcome)
    if probe.item_id and "generated_item_id" not in fields:
        fields["generated_item_id"] = probe.item_id
    E.close_one(repository, lesson_id, probe.requested_by, closed_at=closed_at, reason=reason, outcome=fields)


# =============================================================================
# Serving, answering, retiring (the lesson's own steps)
# =============================================================================


def serve(vault: Any, repository: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], *,
          clock: Clock | None = None, account: Callable[..., list[dict[str, Any]]] | None = None
          ) -> dict[str, Any] | None:
    """The question the screen may show now: a served probe again (the same administration), or a ready one served
    now (FG1's atomic first-serve claim, surface ``lesson``, and its ``probe_served`` entry, before any text leaves).
    None when no probe is open or ready, the lesson is closed, or the claim is refused (then the probe is retired).
    Only the question: never its key or rubric.

    ``account`` (teacher v2 TE8a, the lesson service's, from the open-lessons tag): the display accounting the question
    gets when it is first served, in the ``probe_served`` entry's transaction. It writes the reveals of the other items
    whose answers the question states (the lesson's committed vault items, its published generated checks), linked
    to the probe's own attempt (its answer's independence leaves them out, :func:`record_answer`), and their frozen
    identities join the probe's own on the entry. Below the tag (None) only the probe's own identity."""

    from learnloop.followup_serve import identity
    from learnloop.teacher import inventory as IV
    from learnloop.teacher.te2 import LESSON_SURFACE

    if lesson.get("closed_at") is not None:
        return None
    probe = next((p for p in probes(turns) if p.status in ("served", "ready")), None)
    if probe is None or not probe.item_id:
        return None
    if probe.status == "served" and repository.fetch_practice_attempt(probe.attempt_id) is not None:
        # Its answer is recorded (an interrupted earlier write): never retired unused; :func:`finish_recorded`
        # delivers its result.
        return None
    if probe.status == "served":
        # Shown again: the question as its first serve displayed and accounted it, never the item as it reads now (an
        # edited prompt would be shown without accounting). A row written before questions were recorded falls back
        # to the item.
        pinned = served_question(turns, probe.ref)
        if pinned is not None:
            return {"probe_ref": probe.ref, "node": probe.node, "question": pinned, "item_id": probe.item_id}
    # A first serve is a boundary: the question shown and its accounting read the items from the files now.
    loaded = IV.at_boundary(vault)
    item = loaded.practice_items.get(probe.item_id)
    claim = identity.claim_serve(repository, probe.item_id, surface=LESSON_SURFACE, presentation_id=None,
                                 reason="lesson_first_serve", clock=clock)
    if item is None or not claim.granted:
        retire(vault, repository, lesson, turns, probe, reason="not_servable", clock=clock)
        return None
    if probe.status == "ready":
        from learnloop.teacher.exposure import EXPOSURE_KEY, exposed_identities

        with repository.atomic():
            # Teacher TE3a landing ruling R1: the served question's revision, frozen on the record that shows it.
            identities = exposed_identities(loaded, [probe.item_id])
            if account is not None:
                shown = account(item.prompt, exclude=(probe.item_id,), vault_now=loaded, attempt_id=probe.attempt_id)
                own = {identity["practice_item_id"] for identity in identities}
                identities = sorted([*identities, *(i for i in shown if i["practice_item_id"] not in own)],
                                    key=lambda identity: str(identity["practice_item_id"]))
            store.append_turn(repository.connection(), lesson_id=str(lesson["id"]), actor="code", action=SERVED,
                              validation="ok", refs={"item": probe.item_id},
                              payload={"probe_ref": probe.ref, "item_id": probe.item_id, "first": bool(claim.first),
                                       "question": item.prompt, EXPOSURE_KEY: identities},
                              created_at=utc_now_iso(clock))
    return {"probe_ref": probe.ref, "node": probe.node, "question": item.prompt, "item_id": probe.item_id}


def served_question(turns: Sequence[Mapping[str, Any]], probe_ref: str) -> str | None:
    """The question a probe's first serve displayed (recorded on its ``probe_served`` row), or None for a row written
    before the question was recorded."""

    for entry in turns:
        data = entry.get("payload") or {}
        if entry["action"] == SERVED and str(data.get("probe_ref")) == str(probe_ref) and data.get("question"):
            return str(data["question"])
    return None


def retire(vault: Any, repository: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]],
           probe: Probe, *, reason: str, clock: Clock | None = None,
           on_retired: Callable[[Any, str], None] | None = None) -> None:
    """Retire an unanswered probe unused ("Teach it anyway", the lesson's close, an unservable item): its queued job
    is skipped, a generated item retired (FG1's ledger: no door opens it again), a ``probe_retired`` entry, and its
    episode closed ``retired``. ``on_retired(connection, turn_id)`` runs in the ``probe_retired`` entry's transaction
    (lesson steps LS3: "Teach it anyway"'s input is done, naming it)."""

    from learnloop.followup_serve import identity, queue

    if not probe.unanswered:
        return
    now = utc_now_iso(clock)
    lesson_id = str(lesson["id"])
    queue.skip_lesson_job(repository, lesson_id, probe.node, reason=reason, clock=clock)
    if probe.item_id:
        identity.retire(repository, probe.item_id, reason=f"lesson_{reason}", clock=clock)
    with repository.atomic():
        retired = store.append_turn(repository.connection(), lesson_id=lesson_id, actor="code", action=RETIRED,
                                    validation="ok", refs={"item": probe.item_id} if probe.item_id else {},
                                    payload={"probe_ref": probe.ref, "reason": reason}, created_at=now)
        if on_retired is not None:
            on_retired(repository.connection(), str(retired["id"]))
    _close_episode(repository, lesson_id, probe, closed_at=now, reason="retired", outcome={})


class StaleProbe(ValueError):
    """The prepared answer lost its probe before it could commit."""


def _current(connection: Any, lesson_id: str, ref: str) -> Probe | None:
    return next((p for p in probes(store.turns(connection, lesson_id)) if p.ref == ref), None)


def _stored_feedback(repository: Any, attempt_id: str) -> str | None:
    """The grader's feedback an already-recorded attempt was shown with (its saved completion), or None."""

    try:
        saved = repository.attempt_completion(attempt_id) or {}
    except Exception:  # noqa: BLE001 - the feedback is a courtesy; the result stands without it
        return None
    result = saved.get("result") if isinstance(saved, Mapping) else None
    return (result or {}).get("feedback_md") if isinstance(result, Mapping) else None


def record_answer(vault: Any, repository: Any, lesson: Mapping[str, Any], probe: Probe, *, answer: str | None,
                  tap: int | None, grading_client: Any, grading_source: str,
                  clock: Clock | None = None, taught: Sequence[str] = (),
                  account: Callable[..., list[dict[str, Any]]] | None = None,
                  on_answer: Callable[[Any, str], None] | None = None) -> dict[str, Any]:
    """The learner's answer to the open probe: blind-graded (the answer only), one ``diagnostic_probe`` attempt at
    full evidence through the attempts path, its independence from the reveal ledger's topic-wide check (carried
    into the attempt's activity class), the item retired (never served again), the ``probe_result`` entry and the
    episode closed ``answered``, all in ONE transaction (Codex review F3). Returns the result as the teacher and the
    screen read it.

    Idempotent: a probe already answered returns its recorded result; an attempt already recorded under the probe's
    attempt id (an interrupted earlier write) is finished from the stored row, with no second grade and no second
    insert. ``answer`` None (the view's recovery) never grades: only such a stored attempt is finished.

    ``account`` (teacher v2 TE8a, the lesson service's, from the open-lessons tag): the display accounting the shown
    feedback gets in this transaction (its reveals), its frozen identities kept on the result.

    ``on_answer(connection, turn_id)`` (lesson steps LS3): runs in that one transaction with the learner's answer turn
    (the one written now, or the one already recording this text), so the answer's input is journaled with it."""

    from learnloop.attempts.attempts import with_grade_forecast, ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.attempts.reveal_decisions import decision_knowledge, stamp_watermark
    from learnloop.attempts.reveal_ledger import production_admissibility
    from learnloop.followup_serve import identity
    from learnloop.serve_eligibility import repository_knowledge
    from learnloop.teacher import checks as CK
    from learnloop.teacher import guards as G
    from learnloop.teacher import inventory as IV

    lesson_id = str(lesson["id"])
    with repository.connection() as connection:
        current = _current(connection, lesson_id, probe.ref)
    if current is not None and current.status == "answered":
        return dict(current.result)
    # The answer is graded and applied against the items as read now, pinned: the feedback's own boundary below refreshes
    # after the grader returns, and must not change the contract this answer is graded under.
    loaded = IV.pinned(IV.at_boundary(vault))
    item = loaded.practice_items[str(probe.item_id)]
    prepared = None
    grade = run_id = None
    if repository.fetch_practice_attempt(probe.attempt_id) is None:
        if answer is None:
            raise ValueError("no recorded answer to finish")
        from learnloop.attempts import evidence_capture

        # The answer's record at its acceptance, before grading (best effort; no decision reads it).
        record_id = evidence_capture.at_lesson_probe(loaded, repository, lesson_id=lesson_id, probe_id=str(probe.ref),
                                                     attempt_id=probe.attempt_id, item=item, answer=str(answer),
                                                     clock=clock)
        # The model call, outside any write transaction.
        grade, run_id = CK.grade_answer(loaded, repository, grading_client, item=item, attempt_id=probe.attempt_id,
                                        answer=answer, clock=clock)
        prepared = with_grade_forecast(loaded, repository, ApplyAttemptInput(
                draft=AttemptDraft(practice_item_id=item.id, learner_answer_md=str(answer), attempt_type=ATTEMPT_TYPE,
                                   hints_used=0, answer_confidence=tap, entry_surface=ENTRY_SURFACE,
                                   evidence_origin=EVIDENCE_ORIGIN, awaits_completion=False,
                                   evidence_submission_id=record_id),
                attempt_id=probe.attempt_id, grade=grade, grading_source=grading_source, grading_agent_run_id=run_id,
                grader_identity=vault_grading_calibration_identity(),
            ), clock=clock)
    max_points = max(int(getattr(loaded.rubric_for_item(item), "max_points", 1) or 1), 1)
    # The feedback is a display: screened and accounted against one view read after the grader returned, so an item
    # written while it waited is accounted if the feedback states its answer.
    shown = IV.at_boundary(vault)
    reserved = G.reserved_book(shown, repository)  # read before the write lock
    with repository.atomic():
        connection = repository.connection()
        current = _current(connection, lesson_id, probe.ref)
        if current is not None and current.status == "answered":
            return dict(current.result)  # a concurrent submit finished it first
        if (current is None or current.status != "served" or current.attempt_id != probe.attempt_id
                or current.item_id != probe.item_id):
            raise StaleProbe("That question is no longer open.")
        stored = repository.fetch_practice_attempt(probe.attempt_id)
        now = utc_now_iso(clock)
        if stored is None and taught:
            # The lesson's reveal rows are measured against the items that existed when its words were shown,
            # so a question generated afterwards (on a topic with no item yet, or on one whose items the words did
            # not touch) had none. Its own answer is measured against everything the lesson showed, before the
            # topic-wide check reads the ledger: teaching that gave this answer away is exposure.
            from learnloop.attempts.reveal_ledger import record_reveal_strict
            from learnloop.tutor.tutor_qa import answer_leak_overlap

            amount = max(answer_leak_overlap(text, item.expected_answer) for text in taught)
            record_reveal_strict(repository, practice_item_id=item.id, source_kind="tutor_answer", amount=amount,
                                 learning_object_id=item.learning_object_id, basis=f"lesson:{lesson_id}", clock=clock)
        # The reveal ledger's topic-wide check, as of this answer (FG1 records an exposed probe answer the same
        # way; a stored attempt as of its own instant), read inside the write lock so no reveal lands between it
        # and the attempt.
        produced_at = str(stored["created_at"]) if stored is not None else now
        # What the answer decides by of the reveal verdicts: the watermark its attempt records (stamped here, under
        # the same lock), or, for an answer already stored, what that attempt recorded knowing.
        if prepared is not None:
            prepared = replace(prepared, draft=stamp_watermark(repository, prepared.draft))
            known = decision_knowledge(repository, prepared.draft)
        else:
            known = repository_knowledge(repository, attempt_id=probe.attempt_id)
        # From the open-lessons tag the reveals its own question wrote (linked to its attempt, :func:`serve`) are
        # the probe itself, never exposure before it.
        independence = production_admissibility(repository, practice_item_id=item.id,
                                                 learning_object_id=item.learning_object_id,
                                                 produced_at=produced_at, clock=clock, knowledge=known,
                                                 excluding_attempt_id=probe.attempt_id if account is not None else None)
        answered_turn = None if answer is None else next((
            turn for turn in store.turns(connection, lesson_id)
            if turn["action"] == ANSWER and (turn.get("payload") or {}).get("probe_ref") == probe.ref
            and (turn.get("payload") or {}).get("answer") == answer), None)
        if answer is not None and answered_turn is None:
            # The learner's answer turn, with the grade it is graded by; one per probe and text, a retry's included
            # (an answer edited after a stranded one is journaled as the revision that was graded).
            answered_turn = store.append_turn(connection, lesson_id=lesson_id, actor="learner", action=ANSWER,
                                              validation="ok", refs={"item": probe.item_id},
                                              payload={"probe_ref": probe.ref, "answer": answer, "tap": tap},
                                              created_at=now)
        if on_answer is not None and answered_turn is not None:
            on_answer(connection, str(answered_turn["id"]))
        if stored is None:
            assert grade is not None
            correctness = max(0.0, min(1.0, float(grade.rubric_score) / max_points))
            feedback = grade.feedback_md
            apply_attempt(loaded, repository, replace(prepared, diagnostic_exposure=(
                None if independence.admissible else (independence.reason or "exposed"))),
                forecast_prepared=True, clock=clock)
            from learnloop.attempts import paid_grades, paid_results

            # The kept grade (``CK.grade_answer``) is published with the probe's attempt, or not at all.
            paid_results.published(connection, paid_grades.operation(loaded, "lesson_check", probe.attempt_id))
        else:
            correctness = max(0.0, min(1.0, float(stored.get("correctness") or 0.0)))
            feedback = _stored_feedback(repository, probe.attempt_id)
        # The grader's feedback as the lesson shows it and the teacher reads it: none when it quotes a question kept
        # for an exam or held out (teacher exam-question guard); the grade and the attempt are unchanged.
        feedback = G.shown_feedback(feedback, reserved)
        identity.retire(repository, item.id, reason="lesson_probe_answered", clock=clock)
        result = {"probe_ref": probe.ref, "node": probe.node, "attempt_id": probe.attempt_id, "item_id": item.id,
                  "correctness": correctness,
                  "result": "right" if correctness >= 1.0 else ("wrong" if correctness <= 0.0 else "partly right"),
                  "grader_feedback": feedback, "independent": bool(independence.admissible),
                  "independence": independence.reason}
        if account is not None:
            from learnloop.teacher.exposure import EXPOSURE_KEY

            result[EXPOSURE_KEY] = account(feedback or "", vault_now=shown)
        store.append_turn(repository.connection(), lesson_id=lesson_id, actor="code", action=RESULT,
                          validation="ok", refs={"attempt": probe.attempt_id, "item": item.id}, payload=result,
                          created_at=now)
        _close_episode(repository, lesson_id, probe, closed_at=now, reason="answered",
                       outcome={"outcome_attempt_id": probe.attempt_id, "outcome_correctness": correctness})
    return result


def finish_recorded(vault: Any, repository: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], *,
                    clock: Clock | None = None, account: Callable[..., list[dict[str, Any]]] | None = None) -> bool:
    """The view's recovery (no model call): a served probe whose attempt is already recorded but whose result is
    not (an interrupted write before Codex review F3's one transaction) is finished from the stored attempt, so
    its result reaches the feed and the teacher (``probe_result`` is a teacher-call boundary). Returns whether one
    was finished."""

    if lesson.get("closed_at") is not None:
        return False
    probe = next((p for p in probes(turns) if p.status == "served"), None)
    if probe is None or not probe.item_id or repository.fetch_practice_attempt(probe.attempt_id) is None:
        return False
    record_answer(vault, repository, lesson, probe, answer=None, tap=None, grading_client=None, grading_source="",
                  clock=clock, account=account)
    return True


def transcript_entry(entry: Mapping[str, Any]) -> dict[str, Any] | None:
    """A probe step as the teacher reads it (TE2 lessons only), or None: never the question's key or rubric."""

    data = entry.get("payload") or {}
    action = entry["action"]
    if action == REQUEST:
        return {"by": "code", "probe_requested": {k: data.get(k) for k in ("probe_ref", "node", "p")}}
    if action == READY:
        return {"by": "code", "probe_ready": data.get("probe_ref")}
    if action == REFUSED:
        return {"by": "code", "probe_not_prepared": {"probe_ref": data.get("probe_ref"), "why": NOT_PREPARED}}
    if action == SERVED:
        return {"by": "code", "probe_opened": data.get("probe_ref"),
                "note": "the learner is answering it on their own; you are silent until its grade is back"}
    if action == RESULT:
        return {"by": "code", "probe_result": {k: data.get(k) for k in (
            "probe_ref", "node", "result", "correctness", "grader_feedback", "independent")}}
    if action == RETIRED:
        return {"by": "code", "probe_retired": data.get("probe_ref"),
                "why": ("the learner chose to be taught without it" if data.get("reason") == "teach_anyway"
                        else "it was not asked")}
    if action == ANSWER:
        return {"by": "learner", "probe_answer": data.get("answer"), "probe_ref": data.get("probe_ref"),
                "confidence_tap": data.get("tap")}
    return None


__all__ = [
    "ANSWER", "ATTEMPT_TYPE", "LOCK_UNAVAILABLE_ERROR", "NOT_PREPARED", "PREPARING", "Probe", "READY", "REFUSAL_REASONS", "REFUSED", "REQUEST",
    "RESULT", "RETIRED", "SERVED", "contract_problem", "finish_recorded", "logged_fields", "open_probe",
    "pending_request", "probes",
    "record_answer", "record_ready", "record_refused", "request", "retire", "serve", "transcript_entry", "unanswered",
]
