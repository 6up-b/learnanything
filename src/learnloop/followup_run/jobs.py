"""The follow-up generation worker (spec §5 item 1, §8).

Its own slot, apart from the strictly ordered diagnosis worker, so later diagnoses are
never delayed. One job per deduplicated key: a workflow, an entered episode, a recorded
need. That is the structural bound on physical generation on a subscription route, where
dollar reservations bound nothing; retries are admitted by the workflow, up to
:data:`MAX_GENERATION_ATTEMPTS`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import timedelta
import logging
from typing import Any

from learnloop.clock import Clock, SystemClock, parse_utc, utc_now_iso
from learnloop.daily_plan.router_runtime import FOLLOWUP_GENERATION_OWNER
from learnloop.db.repositories import Repository
from learnloop.db.stores import followup_serve as store
from learnloop.db.stores import provenance as decision_store
from learnloop.followup_serve import identity
from learnloop.followup_serve import workflow as wf
from learnloop.followup_serve import queue
from learnloop.followup_serve.gates import generate_and_serve_on
from learnloop.followup_serve.queue import LESSON_DELAYED_KIND
from learnloop.followup_run.lesson_delayed import Parked

LOG = logging.getLogger(__name__)

#: The model-call receipts of one generation job: calls and cost per probe are read from these,
#: and the router's daily guard counts them, so several jobs can't pass its cap between them.
RECEIPT_OWNER = FOLLOWUP_GENERATION_OWNER

#: A job's lease: a generation is one structured model call with its checks.
LEASE_SECONDS = 900.0
#: One generation per workflow or need, and at most this many physical runs of it:
#: the first, and one retry after a transient failure. A structural bound (spec §8).
MAX_GENERATION_ATTEMPTS = 2
#: The pause before that retry: long enough for a transient provider failure to pass,
#: short against the learner's wait.
RETRY_BACKOFF_SECONDS = 20.0
#: A failed lane's need is tried again later, not now: what just failed would fail again.
NEED_RETRY_DELAY_SECONDS = 3_600.0
#: A crash doesn't requeue a job, its lease lapses: each lease counts, and past the limit no more is paid.
ATTEMPTS_EXHAUSTED = "generation_attempts_exhausted"


class GenerationDeferred(RuntimeError):
    """The route is not ready: nothing was spent, and the job may run again."""


class QuestionEcho(RuntimeError):
    """R10: a draft reproduced a reserved question and the job has its one retry left. Nothing
    was written, the phrases are noted, and the retry runs at once: no provider failed."""


class AuthoringContractRetry(RuntimeError):
    """The job's remaining attempt corrects an incomplete answer, inside its original deadline."""


@dataclass
class JobOutcome:
    job_id: str
    kind: str
    state: str
    error: str | None = None
    workflow_id: str | None = None


def _iso_after(clock: Clock | None, seconds: float) -> str:
    now = parse_utc(utc_now_iso(clock))
    return (now + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def process_next_job(
    vault: Any,
    repository: Repository,
    *,
    owner: str,
    clients: Any = None,
    cancelled: Callable[[], bool] | None = None,
    clock: Clock | None = None,
) -> JobOutcome | None:
    """Lease and run the next runnable job; None when none is."""

    from learnloop.teacher import step_lock as SL

    if cancelled is not None and cancelled():
        return None
    _record_delayed_exposures(vault, repository, clock)
    now = utc_now_iso(clock)
    with repository.atomic(), repository.connection() as connection:
        job = store.lease_next_generation_job(
            connection, owner=owner, now=now, lease_expires_at=_iso_after(clock, LEASE_SECONDS),
        )
    if job is None:
        return None
    try:
        return _process_leased(vault, repository, job, clients=clients, cancelled=cancelled, clock=clock)
    except SL.StepWaitCancelled:
        # Lesson steps LS2 §7.5: the worker was stopped while a lesson's report waited for the lesson lock. The job
        # stays leased and non-terminal; its lease expires and it runs again (nothing is owed elsewhere).
        return JobOutcome(job_id=str(job["id"]), kind=str(job["kind"]), state="interrupted",
                          error="stopped_waiting_for_lesson_lock", workflow_id=job.get("workflow_id"))
    except SL.StepLockUnavailable:
        # §7.6: the lesson lock file cannot be opened, so nothing may be written into the lesson; the job ends failed
        # (a job-table write only) rather than generating again on every lease.
        # The lesson's next step or writing view records the probe's refusal (``probes.reconcile_lock_failures``).
        from learnloop.teacher.probes import LOCK_UNAVAILABLE_ERROR

        _finish(repository, job, "failed", LOCK_UNAVAILABLE_ERROR, clock)
        return JobOutcome(job_id=str(job["id"]), kind=str(job["kind"]), state="failed",
                          error=LOCK_UNAVAILABLE_ERROR, workflow_id=job.get("workflow_id"))


def _process_leased(vault: Any, repository: Repository, job: Mapping[str, Any], *, clients: Any,
                    cancelled: Callable[[], bool] | None, clock: Clock | None) -> JobOutcome:
    """Run one leased job to its outcome."""

    from learnloop.teacher import step_lock as SL

    # The generation continues the trace that queued it (the attempt's diagnosis, or a re-decision).
    decision_store.continue_job_trace(repository, str(job["id"]))
    outcome = JobOutcome(job_id=str(job["id"]), kind=str(job["kind"]), state="done",
                         workflow_id=job.get("workflow_id"))
    try:
        # Teacher TE2: a lesson's probe is the teacher's (lessons on), not FG1's switch.
        from learnloop.followup_run import lesson_probe
        from learnloop.teacher import delayed_generated

        lesson_job = job["kind"] == "lesson"
        # Teacher TE6: a lesson's delayed check is the lesson's record, gated by its tag alone (no switch).
        delayed_job = job["kind"] == LESSON_DELAYED_KIND
        enabled = (lesson_probe.enabled(vault) if lesson_job else delayed_generated.on(vault) if delayed_job
                   else generate_and_serve_on(vault.config))
        if not enabled:
            # LS2 §7.5: a lesson's refusal and the job's terminal state commit together, under the shared lesson lock.
            if not (lesson_job and lesson_probe.refuse(vault, repository, job, "switch_off", clock=clock,
                                                       finish=("skipped", "switch_off"), cancelled=cancelled)):
                _finish(repository, job, "skipped", "switch_off", clock)
            outcome.state, outcome.error = "skipped", "switch_off"
            return outcome
        if job["kind"] != "workflow" and int(job.get("attempt_count") or 0) > MAX_GENERATION_ATTEMPTS:
            # F20: no learner waits on an entry or a need, so its job just ends. A workflow's ends in
            # ``_run_probe_lane``, where other ways out cost nothing and it has feedback to release.
            finished = lesson_job and lesson_probe.refuse(vault, repository, job, "generation_failed", clock=clock,
                                                          finish=("failed", ATTEMPTS_EXHAUSTED), cancelled=cancelled)
            if delayed_job:
                delayed_generated.refuse(vault, repository, job, "generation_failed", clock=clock)
            if not finished:
                _finish(repository, job, "failed", ATTEMPTS_EXHAUSTED, clock)
            outcome.state, outcome.error = "failed", ATTEMPTS_EXHAUSTED
            return outcome
        if not _run(vault, repository, job, clients=clients, clock=clock, cancelled=cancelled):
            _finish(repository, job, "done", None, clock)
        return outcome
    except Parked as parked:
        # Teacher TE6: the plan route is down and nothing was sent; the check waits for it (until its date).
        with repository.atomic(), repository.connection() as connection:
            store.park_generation_job(connection, job, at=utc_now_iso(clock), not_before=parked.not_before,
                                      error=parked.reason)
        outcome.state, outcome.error = "parked", parked.reason
        return outcome
    except (QuestionEcho, AuthoringContractRetry) as echo:
        _finish(repository, job, "queued", str(echo), clock)
        outcome.state, outcome.error = "retry", str(echo)
        return outcome
    except GenerationDeferred as deferred:
        return _retry_or_fail(vault, repository, job, outcome, str(deferred), clock, cancelled=cancelled)
    except (SL.StepWaitCancelled, SL.StepLockUnavailable):
        raise  # LS2: answered by process_next_job (the job left leased, or ended failed), never retried here
    except Exception as exc:  # noqa: BLE001 - a job's failure is a typed outcome, never the worker's
        LOG.warning("follow-up generation job %s failed", job["id"], exc_info=True)
        # A failure that carries only its kind (``lesson_delayed.AuthorFailed``) is recorded as that kind.
        return _retry_or_fail(vault, repository, job, outcome,
                              str(getattr(exc, "failure_kind", "") or type(exc).__name__), clock, cancelled=cancelled)


def _record_delayed_exposures(vault: Any, repository: Repository, clock: Clock | None) -> None:
    """Teacher TE6: this worker writes the delayed checks' lifecycle, so each pass records the exposures of ready
    questions no door has reached (every queue leaves an exposed one out, so no door would)."""

    from learnloop.teacher import delayed_generated

    if not delayed_generated.on(vault):
        return
    from learnloop.scheduling.lesson_delayed import record_exposures

    record_exposures(repository, algorithm_version=vault.config.algorithms.algorithm_version, clock=clock)


def _finish(repository: Repository, job: Mapping[str, Any], state: str, error: str | None, clock: Clock | None,
            *, not_before: str | None = None) -> bool:
    with repository.atomic(), repository.connection() as connection:
        return store.finish_generation_job(
            connection, job, state=state, at=utc_now_iso(clock), error=error, not_before=not_before,
        )


def _retry_or_fail(vault: Any, repository: Repository, job: Mapping[str, Any], outcome: JobOutcome, error: str,
                   clock: Clock | None, *, cancelled: Callable[[], bool] | None = None) -> JobOutcome:
    outcome.error = error
    if int(job.get("attempt_count") or 0) < MAX_GENERATION_ATTEMPTS:
        _finish(repository, job, "queued", error, clock, not_before=_iso_after(clock, RETRY_BACKOFF_SECONDS))
        outcome.state = "retry"
        return outcome
    finished = False
    if job.get("kind") == "lesson":
        # Teacher TE2: its two runs failed; the lesson is told "couldn't prepare that question" (LS2 §7.5: with the
        # job's terminal state, under the shared lesson lock).
        from learnloop.followup_run import lesson_probe

        finished = lesson_probe.refuse(vault, repository, job, lesson_probe.failure_reason(error), clock=clock,
                                       finish=("failed", error), cancelled=cancelled)
    if not finished:
        _finish(repository, job, "failed", error, clock)
    outcome.state = "failed"
    if job.get("workflow_id"):
        fail_workflow(vault, repository, str(job["workflow_id"]), reason=error, clock=clock)
    if job.get("kind") == LESSON_DELAYED_KIND:
        # Teacher TE6: its two runs failed; the check is missing, with the last error as its reason.
        from learnloop.teacher import delayed_generated

        delayed_generated.refuse(vault, repository, job, lesson_probe_failure(error), clock=clock)
    return outcome


def lesson_probe_failure(error: str) -> str:
    from learnloop.followup_run import lesson_probe

    return lesson_probe.failure_reason(error)


def fail_workflow(vault: Any, repository: Repository, workflow_id: str, *, reason: str, clock: Clock | None) -> None:
    """§6.2: nothing passed. Next continues the plan, feedback is released, and the need
    stays open for background generation, deduplicated, cancelled if the hypotheses close."""

    row = wf.get(repository, workflow_id)
    if row is None:
        return
    with repository.atomic():
        # What its last run left closes with it, or it would block the need's own question
        # (``duplicate_instrument_class``).
        if not wf.finish(repository, workflow_id, to_state=wf.FAILED, reason=reason,
                         release=wf.RELEASE_GENERATION_FAILED, clock=clock):
            return
        if row.get("factor_id"):
            queue.enqueue_factor(repository, str(row["factor_id"]), workflow_id=workflow_id,
                                 not_before=_iso_after(clock, NEED_RETRY_DELAY_SECONDS), clock=clock)


def recover_workflow(vault: Any, repository: Repository, row: Mapping[str, Any], *, clock: Clock | None = None) -> bool:
    """§6.2's "Next never strands": a pending workflow whose diagnosis ended and whose job a
    crash lost gets that job; one whose job ended with the workflow still pending fails, with
    its failure line. Idempotent, and nothing happens while the diagnosis is still out."""

    from learnloop.diagnosis.split.jobs import PENDING, diagnosis_status

    if row["state"] != wf.PENDING:
        return False
    attempt_id = str(row["source_attempt_id"])
    if (repository.latest_blind_grade_record(attempt_id) is not None
            and diagnosis_status(repository, attempt_id)["status"] == PENDING):
        return False
    workflow_id = str(row["id"])
    with repository.connection() as connection:
        job = store.generation_job(connection, f"workflow:{workflow_id}")
    if job is None:
        return queue.enqueue_workflow(repository, workflow_id, clock=clock) is not None
    if job["state"] in {"done", "failed", "skipped"}:
        fail_workflow(vault, repository, workflow_id, reason="generation_job_ended", clock=clock)
        return True
    return False


def recover_pending_workflows(vault: Any, repository: Repository, *, clock: Clock | None = None) -> int:
    """At startup: what a previous process committed and never handed off."""

    if not generate_and_serve_on(vault.config):
        return 0
    with repository.connection() as connection:
        rows = store.open_workflows(connection, states=(wf.PENDING,)) if store.present(connection) else []
    return sum(1 for row in rows if recover_workflow(vault, repository, row, clock=clock))


def _run(vault: Any, repository: Repository, job: Mapping[str, Any], *, clients: Any, clock: Clock | None,
         cancelled: Callable[[], bool] | None = None) -> bool:
    """Run the job's work; True when the work itself wrote the job's terminal state (a lesson probe's report, LS2)."""

    from learnloop.daily_plan.router_runtime import default_runtime

    kind = str(job["kind"])
    # Every physical call of this job, retries and optional review included, is admitted
    # and recorded through the existing envelope: subscription requests are recorded and
    # never refused, a metered one needs the budget (spec §8).
    runtime = getattr(clients, "runtime", None) or default_runtime()
    with runtime.spend.metered(repository, vault.config, owner_kind=RECEIPT_OWNER, owner_id=str(job["id"])):
        if kind == "workflow":
            _run_workflow(vault, repository, str(job["workflow_id"]), clients=clients, clock=clock,
                          attempt=int(job.get("attempt_count") or 0), cancelled=cancelled)
        elif kind == "entry_episode":
            _run_entry(vault, repository, str(job["probe_episode_id"]), clients=clients, clock=clock)
        elif kind == "lesson":
            # Teacher TE2 (spec_teacher_v1 §11.3): a lesson's probe, through FG1's authoring and admission.
            from learnloop.followup_run import lesson_probe

            return lesson_probe.run(vault, repository, job, clients=clients, clock=clock, cancelled=cancelled)
        elif kind == LESSON_DELAYED_KIND:
            # Teacher TE6 (spec_teacher_v2 §7.2): a lesson's generated delayed check, through FG1's authoring.
            from learnloop.followup_run import lesson_delayed

            lesson_delayed.run(vault, repository, job, author_client=_author_client(vault, clients),
                               max_attempts=MAX_GENERATION_ATTEMPTS, wait_seconds=NEED_RETRY_DELAY_SECONDS, clock=clock)
        elif job.get("need_id"):
            _run_need(vault, repository, str(job["need_id"]), clients=clients, clock=clock)
        else:
            _run_factor_need(vault, repository, str(job["dedupe_key"]).split(":", 1)[1], clients=clients, clock=clock)
    return False


def _run_entry(vault: Any, repository: Repository, episode_id: str, *, clients: Any, clock: Clock | None) -> None:
    """§4.3: the worker chooses the contract. With concrete rival causes it is §4.1;
    otherwise the family's question pattern, written by the model. Single use either way."""

    from learnloop.diagnosis.probe_instance_generation import mint_single_use_probe_surface
    from learnloop.followup_run.lanes import concrete_rivals

    episode = repository.probe_episode(episode_id)
    if episode is None or episode.status != "pending_items":
        return
    factor_id = _causal_factor_of(episode)
    factor = repository.unresolved_cause_factor(factor_id) if factor_id else None
    if factor is not None and factor.get("status") == "open" and len(concrete_rivals(repository, factor)) >= 2:
        _author_for_factor(vault, repository, factor_id=str(factor_id), learning_object_id=episode.learning_object_id,
                           attempt_id=str(factor.get("attempt_id") or ""), episode_id=episode_id, clients=clients,
                           clock=clock)
        return
    client = _author_client(vault, clients)
    if client is None:
        raise GenerationDeferred("author_route_not_ready")
    if mint_single_use_probe_surface(repository, vault, episode_id, ai_client=client, clock=clock) is None:
        raise GenerationDeferred("no_surface_passed")


def _causal_factor_of(episode: Any) -> str | None:
    from learnloop.diagnosis.probe_hard_stops import causal_origin_factor

    return causal_origin_factor(str(episode.origin or ""))


def _author_for_factor(vault: Any, repository: Repository, *, factor_id: str, learning_object_id: str, attempt_id: str,
                       episode_id: str | None, clients: Any, clock: Clock | None) -> str | None:
    """§4.1's contract with no workflow: an active candidate on the factor, unreserved."""

    from learnloop.followup_run import admission

    client = _author_client(vault, clients)
    if client is None:
        raise GenerationDeferred("author_route_not_ready")
    row = {"id": None, "learning_object_id": learning_object_id, "source_attempt_id": attempt_id}
    probe, template, card = admission.author_probe(
        vault, repository, workflow=row, factor_id=factor_id, decision={"chosen": "background", "timing": "later"},
        client=client,
    )
    item_id = admission.persist_item(vault, repository, probe, template=template, card=card, workflow_id=None,
                                     episode_id=episode_id, source="entry", client=client, clock=clock)
    admission.commission_only(reloaded(vault), repository, probe, factor_id=factor_id, practice_item_id=item_id,
                              client=client, clock=clock)
    return item_id


def _run_factor_need(vault: Any, repository: Repository, factor_id: str, *, clients: Any, clock: Clock | None) -> None:
    """§6.2: a failed probe lane's need, deduplicated by factor and cancelled if it closed."""

    factor = repository.unresolved_cause_factor(factor_id)
    if factor is None or factor.get("status") != "open":
        return
    attempt = repository.fetch_practice_attempt(str(factor.get("attempt_id") or "")) or {}
    _author_for_factor(vault, repository, factor_id=factor_id,
                       learning_object_id=str(attempt.get("learning_object_id") or ""),
                       attempt_id=str(factor.get("attempt_id") or ""), episode_id=None, clients=clients, clock=clock)


def _run_need(vault: Any, repository: Repository, need_id: str, *, clients: Any, clock: Clock | None) -> None:
    """§4: a recorded need fills in the background, S2b's order kept: an existing item was
    the chooser's, then a textbook exercise, then a generated practice item."""

    from learnloop.ai.routing import ready_client_for_task
    from learnloop.content.authoring.practice_generation import generate_diagnostic_practice_proposal
    from learnloop.content.proposals.proposals import accept_items
    from learnloop.instructional.needs import fulfil_need_from_sources, pending_causal_decision

    need = next((row for row in repository.pending_intervention_needs(None) if str(row["id"]) == need_id), None)
    if need is None:
        return
    outcome = fulfil_need_from_sources(
        vault, repository, need, path="background",
        pending_decision=pending_causal_decision(vault, repository, need), clock=clock,
    )
    if outcome.get("outcome") != "generate":
        return
    injected = getattr(clients, "authoring", None)
    if injected is not None:
        client = injected
    else:
        resolved = ready_client_for_task(vault.root, vault.config, "authoring")
        client = resolved.client if resolved.ready else None
    if client is None:
        raise GenerationDeferred("authoring_route_not_ready")
    result = generate_diagnostic_practice_proposal(
        vault.root, client, learning_object_id=str(need["learning_object_id"]), max_needs=1,
    )
    # Practice items, not probes: filled without a click or a CLI command (§4).
    accept_items(vault.root, result.patch_id)


def _run_workflow(vault: Any, repository: Repository, workflow_id: str, *, clients: Any, clock: Clock | None,
                  attempt: int = MAX_GENERATION_ATTEMPTS, cancelled: Callable[[], bool] | None = None) -> None:
    from learnloop.diagnosis.split.jobs import DONE, diagnosis_status
    from learnloop.followup_run.lanes import open_rival_factor, select_lane, settle_practice_lane
    row = wf.get(repository, workflow_id)
    if row is None or row["state"] != wf.PENDING:
        return
    if wf.superseded(repository, row):
        wf.finish(repository, workflow_id, to_state=wf.SKIPPED, reason="newer_grade", release=wf.RELEASE_FALLBACK,
                  clock=clock)
        return
    attempt_id = str(row["source_attempt_id"])
    blind = repository.latest_blind_grade_record(attempt_id) is not None
    if blind and diagnosis_status(repository, attempt_id)["status"] != DONE:
        # §6.2: failed, skipped or released for readiness: one fallback, from the grade alone.
        settle_practice_lane(vault, repository, row, reason="diagnosis_unavailable", release=wf.RELEASE_FALLBACK,
                                clock=clock)
        return
    open_rival_factor(vault, repository, row, clock=clock)
    choice = select_lane(repository, row)
    if choice.lane != wf.LANE_PROBE:
        settle_practice_lane(vault, repository, row, reason=choice.reason, clock=clock)
        return
    # §4.1, §8: a cause reproducing a reserved question sends its words to neither the router
    # nor the author, so this miss takes the practice lane. Before anything is spent.
    from learnloop.followup_run import authoring

    try:
        matched = authoring.causes_match_reserved(vault, repository, choice.hypothesis_ids)
    except authoring.AuthoringRejected as rejected:
        fail_workflow(vault, repository, workflow_id, reason=str(rejected), clock=clock)
        return
    if matched:
        settle_practice_lane(vault, repository, row, reason=authoring.CAUSE_MATCHES_RESERVED, clock=clock)
        return
    wf.set_fields(repository, workflow_id, lane=wf.LANE_PROBE, factor_id=choice.factor_id, clock=clock)
    row = wf.get(repository, workflow_id) or row
    _run_probe_lane(vault, repository, row, choice=choice, clients=clients, clock=clock, attempt=attempt,
                    cancelled=cancelled)


def _author_client(vault: Any, clients: Any) -> Any:
    """The test seam's client, else the route's; never the Decider."""

    from learnloop.followup_run.authoring import resolve_author_client

    injected = getattr(clients, "author", None)
    return injected if injected is not None else resolve_author_client(vault)


def _run_probe_lane(vault: Any, repository: Repository, row: Mapping[str, Any], *, choice: Any, clients: Any,
                    clock: Clock | None, attempt: int = MAX_GENERATION_ATTEMPTS,
                    cancelled: Callable[[], bool] | None = None) -> None:
    """§5: the decision first and the item after it. One physical authoring call, on a plan route."""

    from learnloop.followup_run import admission, router
    from learnloop.followup_run.authoring import QUESTION_MATCHES_RESERVED, RESERVED_MATCHES
    from learnloop.followup_run.contract_job import CorrectionDeferred, JobContract, has_saved_correction
    from learnloop.followup_run.lanes import settle_practice_lane

    workflow_id = str(row["id"])
    factor_id = str(choice.factor_id)
    if attempt > MAX_GENERATION_ATTEMPTS and not has_saved_correction(repository, workflow_id):
        # F20, R11: the limit holds across crashes, before anything is paid. It settles like any
        # other exit: what the crashed runs prepared closes, feedback is released, Next goes on.
        with repository.atomic():
            settle_practice_lane(vault, repository, row, reason=ATTEMPTS_EXHAUSTED, clock=clock)
            if row.get("decision_id"):
                router.append_outcome(repository, str(row["decision_id"]), workflow_id, outcome="generation_failed",
                                      clock=clock)
        return
    # §4.2: what an interrupted run published and never bound is never served, whatever this run decides.
    identity.retire_unbound(repository, workflow_id, clock=clock)
    # Retry and lease recovery run under the decision already drawn, never a fresh draw.
    decision = router.decide_once(vault, repository, row, choice=choice, clients=clients, clock=clock)
    if decision.refused:
        with repository.atomic():
            wf.finish(repository, workflow_id, to_state=wf.REFUSED, reason=decision.reason, release=wf.RELEASE_REFUSED,
                      clock=clock)
            router.record_outcome(repository, row, decision, outcome="refused", clock=clock)
        return
    if decision.no_intervention:
        # §5 item 4: nothing is generated, the screen shows the decision, and what was held is released.
        with repository.atomic():
            wf.finish(repository, workflow_id, to_state=wf.SETTLED, reason="no_intervention",
                      release=wf.RELEASE_NO_INTERVENTION, lane=wf.LANE_PROBE, clock=clock)
            router.record_outcome(repository, row, decision, outcome="no_intervention", clock=clock)
        return
    if decision.lesson_offer:
        # IH2 (spec_instruct_handoff_v1 §5 item 3): a lesson won before anything was generated, so nothing is. What was
        # held is released now, so nobody waits on a question nobody will serve; a later decision has the follow-up once
        # the offer is answered or passed (``daily_plan.engine._settle_lost_followups``).
        with repository.atomic():
            wf.lose_to_lesson(repository, row, offer_ref=decision.chosen_ref, offer_decision_id=decision.decision_id,
                              clock=clock)
            wf.set_fields(repository, workflow_id, lane=wf.LANE_PROBE, decision_id=decision.decision_id, clock=clock)
            router.record_outcome(repository, row, decision, outcome="lesson_offer", clock=clock)
        return
    if decision.wait:
        # §6.0: released now, and the later probe is labelled exposed, so it can't resolve the cause.
        wf.release_feedback(repository, workflow_id, reason=wf.RELEASE_WAIT, exposed=True, clock=clock)
    client = _author_client(vault, clients)
    if client is None:
        raise GenerationDeferred("author_route_not_ready")
    item_id: str | None = None
    fresh = vault
    retry = wf.noted(repository, workflow_id, reason="authoring_contract_retry")
    author_clock = clock or SystemClock()
    timeout = float(getattr(getattr(client, "profile", None), "timeout_seconds", None) or vault.config.ai.timeout_seconds)
    deadline = parse_utc(retry["deadline"]) if retry else author_clock.now() + timedelta(seconds=timeout)
    try:
        probe, template, card = admission.author_probe(
            vault, repository, workflow=row, factor_id=factor_id, decision=decision.for_author(), client=client,
            avoid_phrases=wf.noted(repository, workflow_id, reason=QUESTION_MATCHES_RESERVED).get("phrases") or (),
            clock=clock, contract_job=JobContract(repository, workflow_id, attempt, MAX_GENERATION_ATTEMPTS,
                                                  deadline, author_clock, cancelled),
        )
        # The learner may have said "Not now" while the model wrote; nothing further was paid for.
        refusal = router.hard_refusal(vault, repository, row, factor_id=factor_id)
        if refusal is not None:
            raise admission.OfferRefused(refusal)
        item_id = admission.persist_item(vault, repository, probe, template=template, card=card, workflow_id=workflow_id,
                                         client=client, clock=clock)
        fresh = reloaded(vault)
        admitted = admission.commission_and_pin(
            fresh, repository, probe, workflow=row, factor_id=factor_id, router_decision_id=decision.decision_id,
            practice_item_id=item_id, client=client, clock=clock,
        )
    except CorrectionDeferred as deferred:
        raise AuthoringContractRetry(str(deferred)) from deferred
    except admission.OfferRefused as refused:
        with repository.atomic():
            _withdraw(repository, item_id, reason=refused.reason, workflow_id=workflow_id, clock=clock)
            wf.finish(repository, workflow_id, to_state=wf.REFUSED, reason=refused.reason, release=wf.RELEASE_REFUSED,
                      clock=clock)
            router.record_outcome(repository, row, decision, outcome="refused", clock=clock)
        return
    except admission.AdmissionFailed as failed:
        if failed.reason == QUESTION_MATCHES_RESERVED and attempt < MAX_GENERATION_ATTEMPTS:
            # R10: the job's one retry, told only the draft's own words. Nothing was written.
            wf.note(repository, workflow_id, reason=failed.reason, detail={"phrases": failed.detail.get("phrases") or []},
                    clock=clock)
            raise QuestionEcho(failed.reason) from failed
        if failed.reason in RESERVED_MATCHES:
            # §8, the owner's ruling: the miss takes the practice lane, and nothing was served.
            with repository.atomic():
                _withdraw(repository, item_id, reason=failed.reason, workflow_id=workflow_id, clock=clock)
                settle_practice_lane(vault, repository, row, reason=failed.reason, clock=clock)
                router.record_outcome(repository, row, decision, outcome="refused", clock=clock)
            return
        with repository.atomic():
            _withdraw(repository, item_id, reason=failed.reason, workflow_id=workflow_id, clock=clock)
            fail_workflow(vault, repository, workflow_id, reason=failed.reason, clock=clock)
            router.record_outcome(repository, row, decision, outcome="generation_failed", clock=clock)
        return
    with repository.atomic():
        moved = wf.move(
            repository, workflow_id, to_state=wf.WAITING if decision.wait else wf.READY, reason=decision.chosen_ref,
            from_states=(wf.PENDING,),
            practice_item_id=admitted.practice_item_id, probe_candidate_id=admitted.candidate_id,
            hypothesis_set_id=admitted.hypothesis_set_id, probe_episode_id=admitted.episode_id,
            presentation_id=admitted.presentation_id, clock=clock,
        )
        if moved:
            router.bind_item(repository, row, decision, admitted, clock=clock)
        else:
            # A late generator: the skip or fallback already settled it, and this adds nothing.
            wf.close_probe(repository, {**row, "practice_item_id": admitted.practice_item_id,
                                        "presentation_id": admitted.presentation_id,
                                        "probe_episode_id": admitted.episode_id},
                           reason="workflow_settled", clock=clock)


def reloaded(vault: Any) -> Any:
    """The vault with the item just written; its config stays the run's."""

    from learnloop.vault.loader import load_vault

    fresh = load_vault(vault.root)
    fresh.config = vault.config
    return fresh


def _withdraw(repository: Repository, item_id: str | None, *, reason: str, workflow_id: str, clock: Clock | None) -> None:
    if item_id is not None:
        identity.withdraw(repository, item_id, reason=reason, workflow_id=workflow_id, clock=clock)


__all__ = [
    "ATTEMPTS_EXHAUSTED", "GenerationDeferred", "JobOutcome", "LEASE_SECONDS", "MAX_GENERATION_ATTEMPTS", "NEED_RETRY_DELAY_SECONDS",
    "RETRY_BACKOFF_SECONDS",
    "fail_workflow", "process_next_job", "recover_pending_workflows", "recover_workflow", "reloaded",
]
