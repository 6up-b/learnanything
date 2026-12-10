"""The reveal verdict of a shown tutor reply bound to a practice item: the job, and its sweep.

After a tutor reply on a practice item is shown (practice, feedback, or a Reader answer bound to the item), its
judgment input is recorded (``tutor.reveal_inputs``) and the job asks the Decider whether it gave part of the answer
away (:mod:`learnloop.attempts.reveal_judgment`), storing the verdict once (``reveal_verdicts``). It runs off the
reply's path: the reply is shown whatever the job does, and until its verdict is stored (or when the Decider gives no
answer) the word count decides as it always did. A display with no recorded input (a reply shown before the upgrade)
is never judged on less: its verdict is ``no_input`` and the count decides.

Each execution claims a display under an owner of its own (``judgment_work_claims``), so a second job on the same
display while the first holds a live lease (two sweeps after a reload) is refused, not paid for twice. Every request is
admitted under the shared, durable daily envelope the worker hands in (the service's,
``source_retrieval.service_spend.daily_envelope``, which every worker and process reserves in); when it refuses,
nothing is stored and the display waits for the next sweep, and the sweep stops. A display's call budget (the
request and its re-ask) holds across such deferrals and restarts: the calls already made for it, counted from their
receipts, are spent, and with none left its verdict is ``budget_spent`` and the count decides. A request whose start
receipt cannot be stored is not sent, and the display is deferred like a spend refusal. A crash between a response and
its verdict loses that response (its call stays spent). Only at the reveal adjudication's tag; below it
nothing is judged.

:func:`open_displays` is the start-up sweep's list: displays never judged whose window is still open, that is, no
attempt on the item at or after the instant the display was shown (the read's own window convention, ``(since,
until]``: an attempt in the display's second took that display into its own window).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from contextlib import closing
from typing import Any

from learnloop.ai.execution import content_key
from learnloop.algorithm_versions import reveal_verdicts_judged
from learnloop.attempts import reveal_judgment as RJ
from learnloop.attempts.reveal_decisions import recorded_primed_by
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import reveal_verdicts as store
from learnloop.db.stores.judgment_claims import CLAIMED, claim_work, complete_claim, holds_claim, release_claim
from learnloop.db.stores.judgments import append_judgment
from learnloop.ids import new_ulid

LOG = logging.getLogger(__name__)

DISPLAY_KIND = "tutor_answer"
#: The claim's task and producer in ``judgment_work_claims``.
CLAIM_TASK = "reveal_verdict"
#: A guardrail, not a judgment parameter: longer than any one Decider request, so a worker that died is taken over.
LEASE_SECONDS = 900
#: The status of a display whose input was never recorded.
NO_INPUT = "no_input"
#: Feedback's status for a display whose input was recorded and that has no verdict yet (never stored as a verdict).
PENDING = "pending"


class SpendDeferred(Exception):
    """The shared daily envelope refused the request: nothing was sent or stored; the display waits."""


def judged_here(vault: Any) -> bool:
    return reveal_verdicts_judged(getattr(getattr(vault.config, "algorithms", None), "algorithm_version", None))


def _displayed_at(repository: Any, event: dict[str, Any]) -> str:
    """When the reply was shown, as the ledger placed it: its ``tutor_answer`` row's instant when it wrote one, else
    when the answer completed."""

    with repository.connection() as connection:
        row = connection.execute(
            "SELECT MIN(created_at) FROM reveal_events WHERE question_event_id = ? AND practice_item_id = ? "
            "AND source_kind = 'tutor_answer'", (event["id"], event["practice_item_id"])).fetchone()
    return str(row[0] if row and row[0] else event.get("answered_at") or event.get("created_at"))


def _judgment_input(payload: dict[str, Any]) -> RJ.JudgmentInput:
    return RJ.JudgmentInput(shown=str(payload.get("shown") or ""), stem=str(payload.get("stem") or ""),
                            answer_key=payload.get("answer_key") or "",
                            criteria=tuple((str(cid), str(text)) for cid, text in payload.get("criteria") or ()),
                            prior_work=tuple(str(text) for text in payload.get("prior_work") or ()))


def _ledger_rows(repository: Any, event_id: str, judged: RJ.JudgmentInput, outcome: RJ.Judgment,
                 clock: Clock | None) -> list[str]:
    """One ``judgment_ledger`` row per question answered (every distribution kept), or one naming the status when the
    Decider was asked and gave no answer. A judgment never asked writes none."""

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


def _paid(repository: Any, event_id: str) -> int:
    """The calls already made for a display under this question set (its input is recorded once, so they were made
    on this same input), counted from their receipts."""

    return int(repository.model_call_roots_for(owner_kind=RJ.TASK, owner_id=event_id,
                                               question_set_version=RJ.QUESTION_SET_VERSION))


def _ask(vault: Any, repository: Any, judged: RJ.JudgmentInput, event_id: str, client_factory: Any,
         envelope: Any, paid: int = 0) -> RJ.Judgment:
    """The judgment under the shared daily envelope; :class:`SpendDeferred` when it refuses."""

    from learnloop.ai.errors import AIInterrupted
    from learnloop.ai.spend import spend_envelopes
    from learnloop.decider_judgments import ROUTE, client_for

    if envelope.remaining() <= 0:
        raise SpendDeferred("the daily envelope is spent")
    try:
        client = (client_factory or (lambda: client_for(vault.root, vault.config)))()
    except AIInterrupted:
        raise
    except Exception as exc:  # noqa: BLE001 - no Decider routed or ready: no answer, the count decides
        return RJ.Judgment(RJ.UNAVAILABLE, RJ.input_hash(judged), error=type(exc).__name__)
    with spend_envelopes(envelope):
        outcome = RJ.judge(judged, client=client, config=vault.config, repository=repository, owner_id=event_id,
                           route=ROUTE, already_paid=paid)
    if outcome.status == RJ.REFUSED:
        raise SpendDeferred(outcome.error or "refused")
    return outcome


def judge_display(vault: Any, repository: Any, event_id: str, *, envelope: Any,
                  client_factory: Callable[[], Any] | None = None, owner: str,
                  clock: Clock | None = None) -> dict[str, Any] | None:
    """Judge one shown tutor reply once from its recorded input, and store its verdict; the stored row (an earlier
    one when it was judged already), or None when nothing was stored: not a judged display, below the tag, a live
    claim of another execution, or a cancellation (which leaves it unjudged for the sweep). Raises
    :class:`SpendDeferred`, storing nothing, when ``envelope`` (the shared daily one) refuses."""

    from learnloop.ai.errors import AIInterrupted

    if not judged_here(vault):
        return None
    event = repository.question_event(event_id)
    if event is None or not event.get("practice_item_id"):
        return None
    item_id = str(event["practice_item_id"])
    with repository.connection() as connection:
        stored = store.verdict_for_display(connection, display_kind=DISPLAY_KIND, display_id=event_id,
                                           practice_item_id=item_id)
        recorded = store.input_for(connection, display_kind=DISPLAY_KIND, display_id=event_id,
                                   practice_item_id=item_id)
    if stored is not None:
        return stored
    if recorded is None:
        return _store_unasked(vault, repository, event, status=NO_INPUT, clock=clock)
    payload = recorded.get("input") or {}
    judged = _judgment_input(payload)
    digest = RJ.input_hash(judged)
    claim_key = f"{CLAIM_TASK}:{event_id}:{item_id}"
    if _paid(repository, event_id) >= RJ.CALL_BUDGET:
        return _store_unasked(vault, repository, event, status=RJ.BUDGET_SPENT, judged=judged, digest=digest,
                              contract_version_id=recorded.get("contract_version_id"), claim_key=claim_key,
                              clock=clock)
    # One owner per execution: a second job on this display while this one's lease lives is refused.
    owner = f"{owner}:{new_ulid()}"
    with repository.atomic():
        state, epoch = claim_work(repository.connection(), claim_key=claim_key, task=CLAIM_TASK, producer=DISPLAY_KIND,
                                  prompt_version=RJ.QUESTION_SET_VERSION, input_hash=digest, owner=owner,
                                  now=utc_now_iso(), lease_seconds=LEASE_SECONDS)
    if state != CLAIMED or epoch is None:
        return None

    def release() -> None:
        with repository.atomic():
            release_claim(repository.connection(), claim_key=claim_key, owner=owner, epoch=epoch, now=utc_now_iso())

    # The calls an earlier execution made for this display (a deferral, a crash) count against its budget.
    paid = _paid(repository, event_id)
    if paid >= RJ.CALL_BUDGET:
        spent = _store_unasked(vault, repository, event, status=RJ.BUDGET_SPENT, judged=judged, digest=digest,
                               contract_version_id=recorded.get("contract_version_id"), claim_key=claim_key,
                               holder=owner, clock=clock)
        release()
        return spent
    try:
        outcome = _ask(vault, repository, judged, event_id, client_factory, envelope, paid)
    except (AIInterrupted, SpendDeferred):
        release()
        raise
    item = vault.practice_items.get(item_id)
    with repository.atomic():
        connection = repository.connection()
        if not holds_claim(connection, claim_key=claim_key, owner=owner, epoch=epoch, now=utc_now_iso()):
            return None  # fenced out: another execution took the display over
        verdict_id = store.insert_verdict(connection, {
            "display_kind": DISPLAY_KIND, "display_id": event_id, "practice_item_id": item_id,
            "learning_object_id": getattr(item, "learning_object_id", None) if item is not None else None,
            "contract_version_id": recorded.get("contract_version_id"), "attempt_id": event.get("attempt_id"),
            "basis": f"tutor_qa:{event.get('context')}", "shown_hash": content_key(judged.shown),
            "input_hash": digest, "displayed_at": _displayed_at(repository, event), "status": outcome.status,
            "gave_away_answer": outcome.gave_away, "criteria": outcome.criteria,
            "key_stated": bool(payload.get("key_stated")),
            "judgment_ids": _ledger_rows(repository, event_id, judged, outcome, clock), "model": outcome.model,
            "question_set_version": RJ.QUESTION_SET_VERSION, "latency_ms": outcome.latency_ms,
            "known_at": utc_now_iso(clock),
        })
        complete_claim(connection, claim_key=claim_key, owner=owner, epoch=epoch, judgment_id=verdict_id,
                       now=utc_now_iso())
        return store.verdict_for_display(connection, display_kind=DISPLAY_KIND, display_id=event_id,
                                         practice_item_id=item_id)


def _store_unasked(vault: Any, repository: Any, event: dict[str, Any], *, status: str,
                   judged: RJ.JudgmentInput | None = None, digest: str | None = None,
                   contract_version_id: str | None = None, claim_key: str | None = None, holder: str | None = None,
                   clock: Clock | None) -> dict[str, Any] | None:
    """A verdict that asks nothing and claims nothing: ``no_input`` (no input was recorded) or ``budget_spent`` (the
    display's calls were already made, by an execution that stored nothing). The count decides for it. Two writers of
    the same row meet the table's identity guard, and the second keeps the first's.

    ``budget_spent`` is stored only after a recheck in its own write transaction: still no verdict, the calls still
    all made, and no live claim of another execution (``holder`` is the caller's own, when it holds one). An execution
    whose last request is still in flight keeps its chance to publish; nothing is stored then (None), and a later sweep
    takes the display up if that execution dies."""

    import sqlite3

    from learnloop.db.stores.judgment_claims import lease_holder, live_lease
    from learnloop.db.stores.model_calls import root_calls

    item_id = str(event["practice_item_id"])
    item = vault.practice_items.get(item_id)
    try:
        with repository.atomic():
            connection = repository.connection()
            existing = store.verdict_for_display(connection, display_kind=DISPLAY_KIND, display_id=str(event["id"]),
                                                 practice_item_id=item_id)
            if existing is not None:
                return existing
            if status == RJ.BUDGET_SPENT and (
                    root_calls(connection, owner_kind=RJ.TASK, owner_id=str(event["id"]),
                               question_set_version=RJ.QUESTION_SET_VERSION) < RJ.CALL_BUDGET
                    or (claim_key is not None and live_lease(connection, claim_key=claim_key, now=utc_now_iso())
                        and lease_holder(connection, claim_key=claim_key) != holder)):
                return None
            store.insert_verdict(connection, {
                "display_kind": DISPLAY_KIND, "display_id": str(event["id"]), "practice_item_id": item_id,
                "learning_object_id": getattr(item, "learning_object_id", None) if item is not None else None,
                "contract_version_id": contract_version_id,
                "attempt_id": event.get("attempt_id"), "basis": f"tutor_qa:{event.get('context')}",
                "shown_hash": content_key(judged.shown if judged is not None else ""),
                "input_hash": digest or str(content_key({"no_input": str(event["id"])})),
                "displayed_at": _displayed_at(repository, event), "status": status, "criteria": [],
                "judgment_ids": [], "question_set_version": RJ.QUESTION_SET_VERSION, "known_at": utc_now_iso(clock),
            })
    except sqlite3.IntegrityError:
        pass
    with repository.connection() as connection:
        return store.verdict_for_display(connection, display_kind=DISPLAY_KIND, display_id=str(event["id"]),
                                         practice_item_id=item_id)


def open_displays(vault: Any, repository: Any) -> list[str]:
    """The sweep's displays: answered tutor replies on a practice item with no verdict, whose window is still open (no
    attempt on the item at or after the display's instant), oldest first. Empty below the tag."""

    if not judged_here(vault):
        return []
    from learnloop.db.connection import connect

    shown_at = ("COALESCE((SELECT MIN(r.created_at) FROM reveal_events r WHERE r.question_event_id = q.id "
                "AND r.practice_item_id = q.practice_item_id AND r.source_kind = 'tutor_answer'), "
                "q.answered_at, q.created_at)")
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        rows = connection.execute(
            "SELECT q.id FROM question_events q WHERE q.practice_item_id IS NOT NULL AND q.answer_status = 'answered' "
            "AND COALESCE(q.answer_md, '') != '' AND json_extract(COALESCE(q.source_context_json, '{}'), "
            "'$.withheld') IS NULL "
            "AND NOT EXISTS (SELECT 1 FROM reveal_verdicts v WHERE v.display_kind = ? AND v.display_id = q.id) "
            "AND NOT EXISTS (SELECT 1 FROM practice_attempts a WHERE a.practice_item_id = q.practice_item_id "
            f"AND a.created_at >= {shown_at}) "
            f"ORDER BY {shown_at}, q.id", (DISPLAY_KIND,)).fetchall()
    return [str(row[0]) for row in rows]


def sweep(vault: Any, repository: Any, *, envelope: Any, client_factory: Callable[[], Any] | None = None,
          owner: str, clock: Clock | None = None, cancelled: Callable[[], bool] | None = None) -> int:
    """Judge every open display (:func:`open_displays`) in turn; how many verdicts were stored. Stops when
    ``cancelled`` says so or the daily envelope refuses (the rest wait for the next sweep); a display that fails
    otherwise is logged and left for the next sweep."""

    stored = 0
    for event_id in open_displays(vault, repository):
        if cancelled is not None and cancelled():
            break
        try:
            if judge_display(vault, repository, event_id, envelope=envelope, client_factory=client_factory,
                             owner=owner, clock=clock) is not None:
                stored += 1
        except SpendDeferred:
            LOG.info("reveal judgment sweep stopped: the daily envelope is spent")
            break
        except Exception:  # noqa: BLE001 - one display's failure never stops the others
            LOG.warning("reveal judgment of %s failed", event_id, exc_info=True)
    return stored


#: The pending read, statement by statement (:func:`pending_read_statements` hands them to a plan check). Candidates
#: come from the item's own question rows (its index), never from every recorded input; each candidate's judgment
#: input and verdict are looked up by their full identity (their unique indexes); the instant it was shown is its
#: ``tutor_answer`` row's, searched by item and a time range bounded below by when the question was asked.
_CANDIDATES_SQL = ("SELECT id, created_at, answered_at FROM question_events WHERE practice_item_id = ? "
                   "AND answer_status = 'answered' AND created_at <= ?")
_INPUT_SQL = (f"SELECT input_json FROM {store.INPUTS} WHERE display_kind = ? AND display_id = ? "
              "AND practice_item_id = ?")
_VERDICT_SQL = (f"SELECT 1 FROM {store.TABLE} WHERE display_kind = ? AND display_id = ? AND practice_item_id = ?")
_SHOWN_AT_SQL = ("SELECT MIN(created_at) FROM reveal_events WHERE practice_item_id = ? AND created_at >= ? "
                 "AND created_at <= ? AND question_event_id = ? AND source_kind = 'tutor_answer'")


def pending_read_statements(practice_item_id: str, *, until: str) -> list[tuple[str, list[Any]]]:
    """Every statement the pending read runs, with representative parameters (for a query-plan check)."""

    return [
        (_CANDIDATES_SQL, [practice_item_id, until]),
        (_INPUT_SQL, [DISPLAY_KIND, "qe", practice_item_id]),
        (_VERDICT_SQL, [DISPLAY_KIND, "qe", practice_item_id]),
        (_SHOWN_AT_SQL, [practice_item_id, until, until, "qe"]),
    ]


def _unjudged_between(connection: Any, *, practice_item_id: str, since: str | None,
                      until: str) -> list[dict[str, Any]]:
    """The displays of the item shown in ``(since, until]`` whose judgment input was recorded and that have no verdict
    yet, with the instant each was shown (as :func:`open_displays` places it) and its recorded input, oldest first. A
    display with no recorded input (shown before the tag) is never judged on less, so it is not pending: the count
    decides it."""

    pending = []
    for event_id, created_at, answered_at in connection.execute(_CANDIDATES_SQL, (practice_item_id, until)).fetchall():
        identity = (DISPLAY_KIND, str(event_id), practice_item_id)
        recorded = connection.execute(_INPUT_SQL, identity).fetchone()
        if recorded is None or connection.execute(_VERDICT_SQL, identity).fetchone() is not None:
            continue
        row = connection.execute(_SHOWN_AT_SQL, (practice_item_id, str(created_at), until, str(event_id))).fetchone()
        shown_at = str(row[0] if row and row[0] else answered_at or created_at)
        if shown_at > until or (since is not None and shown_at <= since):
            continue
        pending.append({"display_id": str(event_id), "input": json.loads(recorded[0]), "displayed_at": shown_at})
    return sorted(pending, key=lambda display: (display["displayed_at"], display["display_id"]))


def _shown_length(recorded: dict[str, Any] | None) -> int | None:
    """The length of what the display showed, as its judgment read it (a quote from 0 to it is the whole reply)."""

    return len(str(recorded.get("shown") or "")) if recorded is not None else None


def _matches_graded(criterion_id: str, recorded: dict[str, Any] | None, graded: dict[str, str]) -> bool:
    """Whether a judged criterion is the one the grade stands on: the same id with the same wording in the judgment's
    recorded input and in the graded contract."""

    judged = {str(cid): str(text) for cid, text in (recorded or {}).get("criteria") or ()}
    return criterion_id in judged and criterion_id in graded and judged[criterion_id] == graded[criterion_id]


def _window(repository: Any, attempt: dict[str, Any]) -> tuple[str, str, str | None]:
    submitted_at, item_id = str(attempt["created_at"]), str(attempt["practice_item_id"])
    earlier = [row for row in repository.list_recent_attempts_by_practice_item(item_id, limit=5, until=submitted_at)
               if str(row["id"]) != str(attempt["id"])]
    return item_id, submitted_at, (str(earlier[0]["created_at"]) if earlier else None)


def _entries(repository: Any, attempt: dict[str, Any],
             graded_criteria: list[dict[str, Any]] | None) -> tuple[list[dict[str, Any]], bool]:
    """The feedback entries of :func:`help_reveals`, and whether any display in the window had a judgment input. With
    none, the entries are exactly the count-only entries (their keys, in the verdicts' order): nothing recorded adds
    to them."""

    item_id, submitted_at, since = _window(repository, attempt)
    with repository.connection() as connection:
        rows = store.verdicts_between(connection, practice_item_id=item_id, since=since, until=submitted_at)
        watermark = store.watermark_of(connection, "attempt", str(attempt["id"])) or 0
        recorded = {str(row["display_id"]): store.input_for(connection, display_kind=DISPLAY_KIND,
                                                             display_id=str(row["display_id"]),
                                                             practice_item_id=item_id) for row in rows}
        pending = _unjudged_between(connection, practice_item_id=item_id, since=since, until=submitted_at)
    any_input = bool(pending) or any(found is not None for found in recorded.values())
    graded = (None if graded_criteria is None else
              {str(row.get("criterion_id")): str(row.get("description")) for row in graded_criteria})
    shown = []
    for row in rows:
        ok = row["status"] == RJ.OK
        known = int(row["seq"]) <= watermark
        found = recorded.get(str(row["display_id"]))
        payload = found["input"] if found is not None else None
        criteria = [{key: entry.get(key) for key in ("criterion_id", "revealed", "quote", "start", "end")
                     if key in entry} for entry in store.decoded_criteria(row)] if ok else []
        entry = {
            "display_id": row["display_id"], "displayed_at": row["displayed_at"], "status": row["status"],
            "gave_away_answer": bool(row["gave_away_answer"]) if ok else None, "criteria": criteria,
            "in_force_at_submit": ok and known,
            "arrived_after_submit": not known,
        }
        if any_input:
            entry.update(key_stated=bool(row["key_stated"]), shown_length=_shown_length(payload),
                         matching_criteria=None if graded is None else [
                             str(criterion.get("criterion_id")) for criterion in criteria
                             if _matches_graded(str(criterion.get("criterion_id")), payload, graded)])
        shown.append(entry)
    if not any_input:
        return shown, False
    for display in pending:
        shown.append({
            "display_id": display["display_id"], "displayed_at": display["displayed_at"], "status": PENDING,
            "gave_away_answer": None, "criteria": [], "in_force_at_submit": False, "arrived_after_submit": False,
            "key_stated": bool(display["input"].get("key_stated")), "shown_length": _shown_length(display["input"]),
        })
    return sorted(shown, key=lambda entry: (str(entry["displayed_at"]), str(entry["display_id"]))), True


def help_reveals(repository: Any, attempt: dict[str, Any],
                 graded_criteria: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """What each tutor reply shown in an attempt's window (after the item's previous attempt, up to the attempt) was
    judged to show, for its feedback, oldest first: each display's status, whether it gave the answer away, and per
    criterion its judgment with the quote that proves it. ``in_force_at_submit``: the submission knew the verdict (its
    sequence at or below the attempt's watermark); ``arrived_after_submit``: it came later and changed nothing about how
    this answer was counted. Where the window holds a judgment input: a display not judged yet is listed as
    ``pending`` (the count read it); ``key_stated`` (its shown text was counted as stating the key, so its own rows
    decide whatever the verdict says); ``shown_length`` (the length of the shown text the quotes' offsets index);
    ``matching_criteria`` (the ids of the judged criteria that are the graded ones, by id and wording; None: the grade's
    version is unrecorded, so nothing can be matched)."""

    return _entries(repository, attempt, graded_criteria)[0]


def feedback_fields(repository: Any, attempt: dict[str, Any], *, debug_payload: Mapping[str, Any],
                    graded_criteria: list[dict[str, Any]] | None) -> dict[str, Any]:
    """What feedback carries at the tag about tutor help: ``help_reveals``, and ``reveal_primed_by`` (what made the
    answer practice with help: the verdict, the count, or nothing) only when the window held a judgment input, so an
    attempt with none serializes as it would without verdicts."""

    entries, any_input = _entries(repository, attempt, graded_criteria)
    fields: dict[str, Any] = {"help_reveals": entries}
    if any_input:
        fields["reveal_primed_by"] = recorded_primed_by(debug_payload)
    return fields


__all__ = [
    "CLAIM_TASK",
    "DISPLAY_KIND",
    "LEASE_SECONDS",
    "NO_INPUT",
    "PENDING",
    "SpendDeferred",
    "feedback_fields",
    "help_reveals",
    "judge_display",
    "judged_here",
    "open_displays",
    "pending_read_statements",
    "sweep",
]
