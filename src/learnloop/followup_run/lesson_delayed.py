"""Teacher v2 TE6: a lesson's generated delayed check, written in FG1's worker slot (spec_teacher_v2 §7.2 step 2).

A ``followup_generation_jobs`` row of kind ``lesson_delayed`` (key ``lesson_delayed:<lesson>:<node>:retention``) runs
here, queued when the node landed (``teacher.delayed_generated.commit_at_landing``). It authors one question through
FG1's operation (``followup_probe_author``) under FG1's envelope: every call is recorded as ``followup_generation``,
on the plan route only (a metered client is sent nothing), with at most :data:`jobs.MAX_GENERATION_ATTEMPTS` physical
requests: each is sent under ``single_request()``, so no transport retry, token-refresh retry or JSON repair is a
request the job did not debit. The author's target is the LO and its taught facets, never the lesson's transcript. An answer that parses but
breaks a retryable rule is corrected once through the shared contract step, the correction spending the job's second
run. FG1's output checks admit it (``admission.gated_item``: an ordinary mode answered as a Check once), and it is
sealed (``db.stores.lesson_delayed_sealed``), never published as a practice item: its serve step publishes it when
the check is served. When the lesson has closed, the teacher's screen runs at once.

Teacher v2 TE8a: a check a partial receipt committed is screened only when it is served. The job writes its question
and stops; on or after the check's date the serving build queues the job again (``scheduling.lesson_delayed_serve``),
and it screens the question against the lesson's journal as it stands, in one transaction.

While the plan route is down (no ready client, or only a metered one) or protection cannot be read, nothing is sent:
the job is parked (:class:`Parked`) and tried again later, until the check's date, without spending a run.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.db.stores import lessons as store
from learnloop.teacher import delayed_generated as DG

#: Why a job waits: the plan route is down (or only a metered client is ready).
WAIT_REASON = "route_unavailable"


class Parked(RuntimeError):
    """The plan route is not ready: nothing was sent, and the job waits (``not_before``) without spending a run."""

    def __init__(self, reason: str, not_before: str) -> None:
        super().__init__(reason)
        self.reason = reason
        self.not_before = not_before


class AuthorFailed(RuntimeError):
    """The author's call failed. Only its kind (``failure_kind``, the failure's type name) goes on to the worker's
    log, the job's row and the check's reason: a failure's message, and the errors chained under it, can quote the
    draft (a validator's error quotes what it rejected), and the draft is the sealed question."""

    def __init__(self, failure_kind: str) -> None:
        super().__init__(failure_kind)
        self.failure_kind = failure_kind


def _iso_after(clock: Clock | None, seconds: float) -> str:
    now = parse_utc(utc_now_iso(clock))
    assert now is not None
    return (now + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def _context(vault: Any, repository: Any, *, learning_object_id: str, card: Any, template: Any) -> tuple[Any, dict[str, str]]:
    """FG1's context with one reading, "no longer holds what was taught": the LO and its taught facets as the target.
    Never the lesson's transcript, its checks or its examples (§7.2: the teacher and the author would reach for the
    same canonical example); the existing questions it must not repeat are the vault's admissible, unreserved ones."""

    from learnloop.content.authoring.practice_leakage import reserved_findings
    from learnloop.diagnosis.ai_contracts import FollowupProbeContext
    from learnloop.diagnosis.probe_instance_generation import family_measurement_intent
    from learnloop.followup_run.authoring import admissible_item, protection_view, reserved_view
    from learnloop.teacher.delayed import taught_facets

    withheld = protection_view(vault, repository)
    reserved = reserved_view(vault, repository)
    learning_object = vault.learning_objects[learning_object_id]

    def lesson_minted(item: Any) -> bool:
        extra = getattr(item.provenance, "model_extra", None) or {}
        return extra.get("mechanism") == "teacher_lesson_v1"

    existing = sorted(
        item.prompt.strip() for item in vault.practice_items.values()
        if item.learning_object_id == learning_object_id and item.prompt and admissible_item(withheld, item)
        and not lesson_minted(item) and not reserved_findings(item.prompt, reserved))
    summary = learning_object.summary
    if summary and reserved_findings(str(summary), reserved):
        summary = ""
    facets = sorted(taught_facets(vault, [learning_object_id])) or [str(value) for value in card.target_facets]
    rows = [{"hypothesis_ref": "H1", "statement": f"no longer holds what was taught on {learning_object.title}",
             "cause_scope": "lesson_retention", "target_ref": None}]
    context = FollowupProbeContext(
        learning_object_title=learning_object.title, learning_object_concept=learning_object.concept,
        learning_object_summary=summary, target_facets=facets, hypotheses=rows, router_decision=dict(DG.DECISION),
        measurement_pattern=family_measurement_intent(template.id), source_question_md=None,
        existing_prompts=existing, avoid_phrases=[])
    return context, {"H1": "retained"}


def _author(repository: Any, job: Mapping[str, Any], client: Any, context: Any, refs: Mapping[str, str], *,
            max_attempts: int) -> Any:
    """One logical authoring call under the shared contract step: an answer that parses but breaks a retryable rule
    (an empty question, a missing prediction...) is corrected once, when the job still has a physical run to spend
    (the correction spends it); otherwise the rejection is the call's."""

    from learnloop.ai.execution import single_request, withhold_receipt_text
    from learnloop.ai.structured_contracts import ContractFailure, RecoveryAllowance, checked_structured_call
    from learnloop.ai.transport import execute_structured_operation
    from learnloop.db.stores import followup_serve as jobs_store
    from learnloop.diagnosis.ai_contracts import FollowupProbeAuthored
    from learnloop.followup_run import authoring

    def admit() -> bool:
        with repository.atomic(), repository.connection() as connection:
            return jobs_store.spend_generation_attempt(connection, job, limit=max_attempts)

    def failure(info: ContractFailure) -> BaseException:
        return authoring.AuthoringRejected(str(info.predicate or info.reason))

    def send(attempt: Any, check: Any) -> Any:
        # One physical request per authorized run: the plan transport otherwise retries a transient failure, refreshes
        # a token and repairs JSON inside one complete(), requests this job never debited. A failure raises instead,
        # and the worker's bounded retry (one more leased run) or the correction's spend pays for the next request.
        with single_request():
            return execute_structured_operation(client, purpose=authoring.AUTHORING_PURPOSE, prompt=attempt.prompt,
                                                result_model=FollowupProbeAuthored, check=check)

    # The answer is the sealed question itself: its receipts keep hashes, usage and status, never its words.
    with withhold_receipt_text():
        return checked_structured_call(first_prompt=authoring.followup_probe_prompt(context),
                                       contract=authoring.authoring_contract(refs), send=send,
                                       recovery=RecoveryAllowance(admit=admit), checkpoint=None, failure=failure)


def _exposure(vault: Any, receipt: Any) -> Any:
    """The closed lesson's screen inputs, as its close kept them on the receipt (never re-read from its journal)."""

    inputs = (receipt or {}).get("delayed_screen") or {}
    # An item the close could not read is unrecoverable only while it still cannot be read: back in the vault, its
    # solution and lineage join the comparison, and its question joins the texts (an older row recorded none).
    frozen = [str(item_id) for item_id in inputs.get("unrecoverable") or ()]
    back = [vault.practice_items[item_id] for item_id in frozen if item_id in vault.practice_items]
    texts = [*(inputs.get("texts") or ()), *(str(item.prompt) for item in back if item.prompt)]
    return DG.exposure_of(vault, texts, inputs.get("minted") or (), inputs.get("shown") or (),
                          unrecoverable=[item_id for item_id in frozen if item_id not in vault.practice_items])


def _closed_entry(repository: Any, lesson_id: str, node_id: str) -> tuple[Any, dict[str, Any] | None]:
    """The closed lesson's receipt and the node's retention entry, or (None, None) while the lesson is open."""

    with repository.connection() as connection:
        lesson = store.lesson(connection, lesson_id)
    receipt = DG.lesson_receipt(repository, lesson_id) if lesson and lesson.get("closed_at") else None
    return receipt, (DG.receipt_entry(repository, lesson_id, node_id) if receipt is not None else None)


def run(vault: Any, repository: Any, job: Mapping[str, Any], *, author_client: Any, max_attempts: int,
        wait_seconds: float, clock: Clock | None) -> None:
    """One ``lesson_delayed`` job: the admitted question (screened at once when its lesson has closed), a typed
    ``missing``, or :class:`Parked` while the plan route is down (before the check's date). A transport failure
    raises (the worker's bounded retry, then :func:`refuse`)."""

    from learnloop.ai.spend import is_subscription_transport
    from learnloop.followup_run import admission, authoring

    key = DG.parse_key(str(job.get("dedupe_key") or ""))
    if key is None:
        return
    lesson_id, node_id, _purpose = key
    check = DG.check_of(repository, lesson_id, node_id)
    partial = DG.partial_commitment(repository, lesson_id, node_id)
    if check is not None and partial is not None and check.item_id:
        # Teacher v2 TE8a: written, and committed by a partial receipt: screened only when it is served.
        _screen_at_serve(vault, repository, check, partial, clock=clock)
        return
    if check is None or check.recorded_state()[0] != DG.BEING_WRITTEN:
        return
    entry_receipt, entry = _closed_entry(repository, lesson_id, node_id) if partial is None else (None, partial)
    due = str(entry["due"]) if entry and entry.get("due") else None
    now = utc_now_iso(clock)
    # A written question of a closed lesson that no screen could decide (a served probe's item unreadable then) is
    # screened again whenever its job runs, its date passed or not: it was written, so nothing is late about it.
    undecided = entry is not None and DG.deferred_commitment(repository, lesson_id, node_id) is not None
    if due is not None and DG.past(due, now) and not undecided:
        DG.refuse(vault, repository, job, str(job.get("last_error") or "not_written_by_its_date"), clock=clock)
        return
    if check.item_id:
        # Admitted before the close; the close screens it, or (closed since) it is screened here. The items are read
        # before the screen's write transaction.
        if entry is not None:
            from learnloop.teacher import inventory as IV

            items = IV.at_boundary(vault)
            DG.screen_and_commit(items, repository, check, exposure=_exposure(items, entry_receipt),
                                 due=due or "", dated_by=entry.get("dated_by"), clock=clock)
        return

    def wait(reason: str) -> None:
        later = _iso_after(clock, wait_seconds)
        if due is not None:
            later = min(later, f"{due[:10]}T23:59:59Z")
        raise Parked(reason, later)

    lo = check.learning_object_id
    if lo not in vault.learning_objects:
        DG.refuse(vault, repository, job, "not_admitted", clock=clock)
        return
    try:
        authoring.reserved_view(vault, repository)
    except authoring.AuthoringRejected:
        wait("protection_unavailable")
    try:
        template, card = admission._template_and_card(vault, repository, lo, clock)
        context, refs = _context(vault, repository, learning_object_id=lo, card=card, template=template)
    except admission.AdmissionFailed:
        DG.refuse(vault, repository, job, "not_admitted", clock=clock)
        return
    except authoring.AuthoringRejected:
        wait("protection_unavailable")
    client = author_client
    if client is None or not is_subscription_transport(client=client):
        # The plan route only (spec_teacher_v2 §12): a metered client is sent nothing. The check waits for the plan.
        wait(WAIT_REASON)
    failed: AuthorFailed | None = None
    try:
        authored = _author(repository, job, client, context, refs, max_attempts=max_attempts)
        checked = authoring.check_output(vault, repository, authored, refs=refs, learning_object_id=lo)
    except authoring.AuthoringRejected as rejected:
        DG.refuse(vault, repository, job, "protection_unavailable" if str(rejected) == "protection_unavailable"
                  else f"not_admitted:{rejected}", clock=clock)
        return
    except Exception as error:  # noqa: BLE001 - the worker's bounded retry still runs, on the kind alone
        failed = AuthorFailed(type(error).__name__)
    if failed is not None:
        # Raised outside the handler, so no traceback chains the original error (and its quote of the draft).
        raise failed
    check = DG.check_of(repository, lesson_id, node_id)
    if check is None or check.recorded_state()[0] != DG.BEING_WRITTEN or check.item_id:
        return
    checked = _server_named(checked, str(job["id"]))
    try:
        gated = admission.gated_item(vault, repository, checked, template=template, card=card, workflow_id=None,
                                     client=client, clock=clock, practice_mode=DG.CHECK_MODE,
                                     attempt_types=DG.CHECK_ATTEMPT_TYPES)
    except admission.AdmissionFailed as failed:
        DG.refuse(vault, repository, job, "reserved_match" if failed.reason in authoring.RESERVED_MATCHES
                  else "protection_unavailable" if failed.reason == "protection_unavailable"
                  else f"not_admitted:{failed.reason}", clock=clock)
        return
    # Sealed, not published: until its check is served the question is no practice item, so no reader that lists,
    # searches, embeds, exports or prompts with items can come across it. The seal, its ``admitted`` event and the
    # read of the lesson's close are one transaction, so either the close committed first (its receipt is read here
    # and this run screens the question) or it commits after and finds the question admitted (and screens it
    # itself). The close read before the model call is stale: the learner may have closed while the author wrote.
    with repository.atomic():
        _seal(vault, repository, gated, lesson_id=lesson_id, node_id=node_id, learning_object_id=lo, clock=clock)
        DG.write_event(repository, algorithm_version=vault.config.algorithms.algorithm_version, lesson_id=lesson_id,
                       node_id=node_id, learning_object_id=lo, event=DG.ADMITTED, source=DG.GENERATED,
                       item_id=gated.id, job_id=str(job["id"]),
                       detail={"version": DG.ADMISSION_VERSION, "model": getattr(client, "model", None),
                               "criteria": len(checked.authored.criteria),
                               "instance_gate": "passed", "never_before_seen": "passed", "reserved_check": "passed",
                               "sealed": True},
                       clock=clock)
        # TE8a: a check a partial receipt committed (read in this transaction too) is not screened when written.
        entry_receipt, entry = ((None, None) if DG.partial_commitment(repository, lesson_id, node_id) is not None
                                else _closed_entry(repository, lesson_id, node_id))
    if entry is not None:
        check = DG.check_of(repository, lesson_id, node_id)
        assert check is not None
        DG.screen_and_commit(vault, repository, check, exposure=_exposure(vault, entry_receipt),
                             due=str(entry.get("due") or ""), dated_by=entry.get("dated_by"), clock=clock)


def _screen_at_serve(vault: Any, repository: Any, check: Any, entry: Mapping[str, Any], *,
                     clock: Clock | None) -> None:
    """Teacher v2 TE8a: on or after its date (the serving build queued this run), the check a partial receipt committed
    is screened against its lesson's whole journal as it stands, in one write transaction: no turn is appended between
    the read and the verdict, which is recorded with that turn (``delayed_generated.screen_at_serve``). It never
    publishes: the serving build does. Before its date nothing happens. It needs no receipt or boundary: the journal
    alone decides, so a run always finishes."""

    from learnloop.teacher import inventory as IV
    from learnloop.teacher.displays import screen_exposure

    due = str(entry.get("due") or "")
    if not due or due[:10] > utc_now_iso(clock)[:10]:
        return
    # The items are read before the write transaction: parsing every item file must not hold SQLite's writer. The
    # journal, which decides the verdict with them, is read inside it.
    items = IV.at_boundary(vault)
    with repository.atomic():
        exposure, turn = screen_exposure(items, repository, check.lesson_id)
        DG.screen_at_serve(vault, repository, check, exposure=exposure, turn=turn, due=due,
                           dated_by=entry.get("dated_by"), clock=clock)


def _server_named(checked: Any, job_id: str) -> Any:
    """The authored question with server-assigned names: its criteria ``c1``, ``c2``... in the author's order (the
    predictions follow them) and a surface family named after the job. The author's own names can carry the answer
    (``eigenvalue_is_four``), and an id or a family is metadata that leaves the seal: the ``admitted`` event, the
    sealed store's open index, the instance gate's messages."""

    import hashlib

    from learnloop.followup_run.authoring import AuthoredProbe

    authored = checked.authored
    names = {criterion.id.strip(): f"c{index}" for index, criterion in enumerate(authored.criteria, start=1)}
    renamed = authored.model_copy(update={
        "surface_suffix": "delayed_" + hashlib.sha256(f"lesson_delayed:{job_id}".encode()).hexdigest()[:16],
        "criteria": [criterion.model_copy(update={"id": names[criterion.id.strip()]})
                     for criterion in authored.criteria],
        "predictions": [prediction.model_copy(update={
            "fails_criteria": [names.get(str(value).strip(), str(value)) for value in prediction.fails_criteria]})
            for prediction in authored.predictions],
    })
    failing = {hypothesis: tuple(names.get(str(value).strip(), str(value)) for value in values)
               for hypothesis, values in checked.failing.items()}
    return AuthoredProbe(authored=renamed, failing=failing, refs=dict(checked.refs))


def _seal(vault: Any, repository: Any, gated: Any, *, lesson_id: str, node_id: str, learning_object_id: str,
          clock: Clock | None) -> None:
    """The question into the sealed store (the store's one writer): its payload and family link, and the hashes an
    author's reserved-question check compares against."""

    from learnloop.content.authoring.practice_leakage import sealed_digests_of
    from learnloop.db.stores import lesson_delayed_sealed as sealed

    with repository.connection() as connection:
        sealed.insert(connection, {
            "item_id": gated.id, "lesson_id": lesson_id, "node_id": node_id, "purpose": DG.PURPOSE,
            "learning_object_id": learning_object_id, "surface_family": gated.payload.get("surface_family"),
            "item_revision": gated.revision, "digests": sealed_digests_of(gated.payload),
            "sealed": {"payload": gated.payload, "family": gated.family},
            "algorithm_version": vault.config.algorithms.algorithm_version, "created_at": utc_now_iso(clock)})


__all__ = ["AuthorFailed", "Parked", "WAIT_REASON", "run"]
