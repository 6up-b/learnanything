"""The reveal verdict of a shown tutor reply bound to a practice item: what is judged, the job, and its sweep.

After a tutor reply on a practice item is shown (practice, feedback, or a Reader answer bound to the item), the job
asks the Decider whether it gave part of the answer away (:mod:`learnloop.attempts.reveal_judgment`) and stores the
verdict once (``reveal_verdicts``). It runs off the reply's path: the reply is shown whatever the job does, and until
its verdict is stored (or when the Decider gives no answer) the word count decides as it always did. A claim
(``judgment_work_claims``) gives each display one paid judgment across workers; a verdict, once stored, is never asked
again, and replay only ever reads it.

Only at the reveal adjudication's tag (``algorithm_versions.reveal_verdicts_judged``); below it nothing is judged.
:func:`open_displays` is the start-up sweep: displays never judged (a process that ended between the reply and the
verdict, or a reply shown before the upgrade) whose window is still open, that is, with no attempt on their item since
they were shown. A display whose window has closed is never judged: the attempt that closed it was decided by the
count, and nothing open reads it.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from contextlib import closing
from typing import Any

from learnloop.ai.execution import content_key
from learnloop.algorithm_versions import reveal_verdicts_judged
from learnloop.attempts import reveal_judgment as RJ
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import reveal_verdicts as store
from learnloop.db.stores.judgment_claims import CLAIMED, claim_work, complete_claim, holds_claim, release_claim
from learnloop.db.stores.judgments import append_judgment

LOG = logging.getLogger(__name__)

DISPLAY_KIND = "tutor_answer"
#: The claim's task and producer in ``judgment_work_claims``.
CLAIM_TASK = "reveal_verdict"
#: A guardrail, not a judgment parameter: longer than any one Decider request, so a worker that died is taken over.
LEASE_SECONDS = 900


def judged_here(vault: Any) -> bool:
    return reveal_verdicts_judged(getattr(getattr(vault.config, "algorithms", None), "algorithm_version", None))


def _contract(vault: Any, repository: Any, event: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """The question as the reply's display was pinned to it, or the item as it is when the reply pinned nothing."""

    version_id = event.get("assessment_contract_version_id")
    if version_id:
        stored = repository.fetch_assessment_contract_version(str(version_id))
        if stored is not None and isinstance(stored.get("contract"), dict):
            return stored["contract"], str(version_id)
    item = vault.practice_items.get(str(event.get("practice_item_id") or ""))
    if item is None:
        return None, None
    from learnloop.learner.assessment_contracts import compile_assessment_contract

    return compile_assessment_contract(vault, item), None


def judgment_input(vault: Any, repository: Any, event: dict[str, Any], *,
                   draft_md: str | None = None) -> tuple[RJ.JudgmentInput, str | None] | None:
    """The judgment's input for a stored tutor reply, and the contract it was pinned to; None when the reply is not a
    judged display (no item, not answered, or a withheld worked answer, which showed nothing)."""

    from learnloop.tutor.reader_modes import displayed_text
    from learnloop.tutor.tutor_qa import answer_withheld

    if not event.get("practice_item_id") or event.get("answer_status") != "answered" or answer_withheld(event):
        return None
    answer_md = str(event.get("answer_md") or "")
    if not answer_md.strip():
        return None
    context = event.get("source_context") or {}
    shown = RJ.shown_text(answer_md, [citation for citation in context.get("citations") or ()
                                      if isinstance(citation, dict)],
                          displayed_text(answer_md, context.get("reader_tutor")))
    contract, contract_id = _contract(vault, repository, event)
    contract = contract or {}
    prior = [str(event.get("question_md") or "")]
    if event.get("context") == "feedback" and event.get("attempt_id"):
        attempt = repository.fetch_practice_attempt(str(event["attempt_id"])) or {}
        prior.append(str(attempt.get("learner_answer_md") or ""))
    if draft_md:
        prior.append(draft_md)
    return RJ.JudgmentInput(
        shown=shown, stem=str(contract.get("prompt") or ""), answer_key=contract.get("expected_answer") or "",
        criteria=RJ.criteria_of(contract), prior_work=tuple(text for text in prior if text.strip()),
    ), contract_id


def _displayed_at(repository: Any, event: dict[str, Any]) -> str:
    """When the reply was shown, as the ledger placed it: its ``tutor_answer`` row's instant when it wrote one, else
    when the answer completed."""

    with repository.connection() as connection:
        row = connection.execute(
            "SELECT MIN(created_at) FROM reveal_events WHERE question_event_id = ? AND practice_item_id = ? "
            "AND source_kind = 'tutor_answer'", (event["id"], event["practice_item_id"])).fetchone()
    return str(row[0] if row and row[0] else event.get("answered_at") or event.get("created_at"))


def _ledger_rows(repository: Any, event_id: str, judged: RJ.JudgmentInput, outcome: RJ.Judgment,
                 clock: Clock | None) -> list[str]:
    """One ``judgment_ledger`` row per question answered (every distribution kept), or one naming the status when the
    Decider was asked and gave no answer. A judgment never asked (no rubric, too many criteria) writes none."""

    import json

    if outcome.asked == 0:
        return []
    connection = repository.connection()
    common = dict(task=RJ.TASK, left_kind="question_event", left_id=event_id, judge="decider",
                  judge_model=outcome.model or "unknown", prompt_version=RJ.QUESTION_SET_VERSION,
                  input_hash=outcome.input_hash, created_at=utc_now_iso(clock))
    if outcome.status != RJ.OK:
        return [append_judgment(connection, verdict=outcome.status, score=None, rationale=json.dumps(
            {"status": outcome.status, "error": outcome.error, "asked": outcome.asked}, sort_keys=True), **common)]
    names = {f"criterion_{index}": criterion_id for index, (criterion_id, _d) in enumerate(judged.criteria)}
    ids = []
    for name, answer in outcome.answers.items():
        ids.append(append_judgment(
            connection, right_kind="criterion" if name in names else "overall", right_id=names.get(name, name),
            verdict=str(answer["choice"]), score=answer["probabilities"].get(answer["choice"]),
            rationale=json.dumps({"probabilities": answer["probabilities"], "asked": outcome.asked}, sort_keys=True),
            **common))
    return ids


def judge_display(vault: Any, repository: Any, event_id: str, *, client_factory: Callable[[], Any] | None = None,
                  draft_md: str | None = None, owner: str, clock: Clock | None = None) -> dict[str, Any] | None:
    """Judge one stored tutor reply once, and store its verdict; the stored row (an earlier one when it was judged
    already), or None when nothing was stored: not a judged display, below the tag, another worker's live claim, or a
    cancellation (which leaves it unjudged for the sweep)."""

    from learnloop.ai.errors import AIInterrupted
    from learnloop.decider_judgments import ROUTE, client_for

    if not judged_here(vault):
        return None
    event = repository.question_event(event_id)
    if event is None:
        return None
    built = judgment_input(vault, repository, event, draft_md=draft_md)
    if built is None:
        return None
    judged, contract_id = built
    item_id = str(event["practice_item_id"])
    with repository.connection() as connection:
        stored = store.verdict_for_display(connection, display_kind=DISPLAY_KIND, display_id=event_id,
                                           practice_item_id=item_id)
    if stored is not None:
        return stored
    digest = RJ.input_hash(judged)
    claim_key = f"{CLAIM_TASK}:{event_id}:{item_id}"
    with repository.atomic():
        state, epoch = claim_work(repository.connection(), claim_key=claim_key, task=CLAIM_TASK, producer=DISPLAY_KIND,
                                  prompt_version=RJ.QUESTION_SET_VERSION, input_hash=digest, owner=owner,
                                  now=utc_now_iso(), lease_seconds=LEASE_SECONDS)
    if state != CLAIMED or epoch is None:
        return None
    try:
        try:
            client = (client_factory or (lambda: client_for(vault.root, vault.config)))()
        except AIInterrupted:
            raise
        except Exception as exc:  # noqa: BLE001 - no Decider routed or ready: no answer, the count decides
            client, outcome = None, RJ.Judgment(RJ.UNAVAILABLE, digest, error=type(exc).__name__)
        if client is not None:
            outcome = RJ.judge(judged, client=client, config=vault.config, repository=repository, owner_id=event_id,
                               route=ROUTE)
    except AIInterrupted:
        with repository.atomic():
            release_claim(repository.connection(), claim_key=claim_key, owner=owner, epoch=epoch, now=utc_now_iso())
        return None
    item = vault.practice_items.get(item_id)
    with repository.atomic():
        connection = repository.connection()
        if not holds_claim(connection, claim_key=claim_key, owner=owner, epoch=epoch, now=utc_now_iso()):
            return None  # fenced out: another worker took the display over
        verdict_id = store.insert_verdict(connection, {
            "display_kind": DISPLAY_KIND, "display_id": event_id, "practice_item_id": item_id,
            "learning_object_id": getattr(item, "learning_object_id", None) if item is not None else None,
            "contract_version_id": contract_id, "attempt_id": event.get("attempt_id"),
            "basis": f"tutor_qa:{event.get('context')}", "shown_hash": content_key(judged.shown),
            "input_hash": digest, "displayed_at": _displayed_at(repository, event), "status": outcome.status,
            "gave_away_answer": outcome.gave_away, "criteria": outcome.criteria,
            "judgment_ids": _ledger_rows(repository, event_id, judged, outcome, clock), "model": outcome.model,
            "question_set_version": RJ.QUESTION_SET_VERSION, "latency_ms": outcome.latency_ms,
            "known_at": utc_now_iso(clock),
        })
        complete_claim(connection, claim_key=claim_key, owner=owner, epoch=epoch, judgment_id=verdict_id,
                       now=utc_now_iso())
        return store.verdict_for_display(connection, display_kind=DISPLAY_KIND, display_id=event_id,
                                         practice_item_id=item_id)


def open_displays(vault: Any, repository: Any) -> list[str]:
    """The sweep's displays: answered tutor replies on a practice item with no verdict, whose window is still open (no
    attempt on the item since), oldest first. Empty below the tag."""

    if not judged_here(vault):
        return []
    from learnloop.db.connection import connect

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        rows = connection.execute(
            "SELECT q.id FROM question_events q WHERE q.practice_item_id IS NOT NULL AND q.answer_status = 'answered' "
            "AND COALESCE(q.answer_md, '') != '' AND json_extract(COALESCE(q.source_context_json, '{}'), "
            "'$.withheld') IS NULL "
            "AND NOT EXISTS (SELECT 1 FROM reveal_verdicts v WHERE v.display_kind = ? AND v.display_id = q.id) "
            "AND NOT EXISTS (SELECT 1 FROM practice_attempts a WHERE a.practice_item_id = q.practice_item_id "
            "AND a.created_at > COALESCE(q.answered_at, q.created_at)) "
            "ORDER BY COALESCE(q.answered_at, q.created_at), q.id", (DISPLAY_KIND,)).fetchall()
    return [str(row[0]) for row in rows]


def sweep(vault: Any, repository: Any, *, client_factory: Callable[[], Any] | None = None, owner: str,
          clock: Clock | None = None, cancelled: Callable[[], bool] | None = None) -> int:
    """Judge every open display (:func:`open_displays`) in turn; how many verdicts were stored. Stops when
    ``cancelled`` says so; a display that fails is logged and left for the next sweep."""

    stored = 0
    for event_id in open_displays(vault, repository):
        if cancelled is not None and cancelled():
            break
        try:
            if judge_display(vault, repository, event_id, client_factory=client_factory, owner=owner,
                             clock=clock) is not None:
                stored += 1
        except Exception:  # noqa: BLE001 - one display's failure never stops the others
            LOG.warning("reveal judgment of %s failed", event_id, exc_info=True)
    return stored


def help_reveals(repository: Any, attempt: dict[str, Any]) -> list[dict[str, Any]]:
    """The verdicts on the tutor replies shown in an attempt's window (after the item's previous attempt, up to the
    attempt), for its feedback: each display's status, whether it gave the answer away, and per criterion its judgment
    with the quote that proves it. ``in_force_at_submit`` says the verdict was known when the answer was submitted (it
    decided with the count's rows it replaced); ``arrived_after_submit`` that it came later and changed nothing about
    how this answer was counted."""

    submitted_at, item_id = str(attempt["created_at"]), str(attempt["practice_item_id"])
    earlier = [row for row in repository.list_recent_attempts_by_practice_item(item_id, limit=5, until=submitted_at)
               if str(row["id"]) != str(attempt["id"])]
    since = str(earlier[0]["created_at"]) if earlier else None
    with repository.connection() as connection:
        rows = store.verdicts_between(connection, practice_item_id=item_id, since=since, until=submitted_at)
    shown = []
    for row in rows:
        ok = row["status"] == RJ.OK
        shown.append({
            "display_id": row["display_id"], "displayed_at": row["displayed_at"], "status": row["status"],
            "gave_away_answer": bool(row["gave_away_answer"]) if ok else None,
            "criteria": [{key: entry.get(key) for key in ("criterion_id", "revealed", "quote", "start", "end")
                          if key in entry} for entry in store.decoded_criteria(row)] if ok else [],
            "in_force_at_submit": ok and str(row["known_at"]) <= submitted_at,
            "arrived_after_submit": str(row["known_at"]) > submitted_at,
        })
    return shown


__all__ = [
    "CLAIM_TASK",
    "DISPLAY_KIND",
    "LEASE_SECONDS",
    "help_reveals",
    "judge_display",
    "judged_here",
    "judgment_input",
    "open_displays",
    "sweep",
]
