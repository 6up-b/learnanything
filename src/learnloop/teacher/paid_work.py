"""A lesson step's paid results (spec_lesson_steps_background_v1 §8, stage LS4).

**Capture (§8.1).** A teacher's turn is stored restorably, under the turn checkpoint's key (the lesson, the model and
the exact first prompt, unchanged), in the same fenced transaction that finishes its operation's receipt
(:func:`turn_capture`, ``learnloop.db.stores.model_calls.PaidCapture``); the grader's side is
``learnloop.teacher.checks.grade_capture``. A capture that cannot commit within its window raises
``ResultNotSaved``; a lesson action names it ``result_unsaved`` (:data:`RESULT_UNSAVED`).

**Logical work (§8.3).** Every root receipt started inside a lesson action carries the lesson (``lesson_id``) and the
key of the obligation it serves (``lesson_work``) in its ``budget_json`` (``ai.execution.annotate_calls``):

* ``turn:<row>``: a pending teacher call (named by the learner's or code's row that opened it, or by the accepted turn
  whose reads it follows up), an accepted turn's unexecuted effects (its reads and figure), or an unfinished topic
  request (its ``topic_requested`` row);
* ``answer:<attempt>``: a saved, ungraded answer (the grader);
* ``input:<request>``: a typed command's own retrieval or resolution, before its row exists (the outbox request);
* ``opening:<lesson>``: an opening not yet written (a typed goal's plan), under the lesson id minted at admission.

:func:`continue_note` reads only unresolved work: ``outcome_unknown`` when its latest attempt receipt is ``started``
(and, by the legacy rule, when no receipt names it at all), ``may_be_paid_again`` when that attempt failed,
``answer_kept`` when it completed with a captured answer that never reached the learner. A receipt of resolved work
stays truthfully ``started``; it no longer makes anything unknown. :func:`kept_turn` finds an unresolved turn's
captured answer by its work, so Continue restores it before any prompt is built again. Nothing here writes.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager, nullcontext
from typing import Any

from learnloop.ai.execution import annotate_calls, content_key
from learnloop.db.stores import model_calls as MC

#: The ``budget_json`` keys of a lesson action's root receipts.
LESSON_KEY = "lesson_id"
WORK_KEY = "lesson_work"

OUTCOME_UNKNOWN = "outcome_unknown"
MAY_BE_PAID_AGAIN = "may_be_paid_again"
ANSWER_KEPT = "answer_kept"
ANSWER_KEPT_OUTDATED = "answer_kept_outdated"
#: A receipt status that ended its request without an answer: a new request is a new payment.
_FAILED = frozenset({"failed", "truncated", "interrupted"})

#: The step's error code when a paid answer arrived but could not be saved (§8.1, §12 "Reply not saved").
RESULT_UNSAVED = "result_unsaved"
RESULT_UNSAVED_LINE = ("The teacher's reply arrived but couldn't be saved. Continue asks again, which may be paid a "
                       "second time.")
GRADE_UNSAVED_LINE = ("Your answer's grade arrived but couldn't be saved. Submitting it again asks again, which may be "
                      "paid a second time.")


def turn_work(row_id: Any) -> str | None:
    return None if row_id is None else f"turn:{row_id}"


def answer_work(attempt_id: Any) -> str:
    return f"answer:{attempt_id}"


def input_work(request_id: Any) -> str:
    return f"input:{request_id}"


def opening_work(lesson_id: Any) -> str:
    return f"opening:{lesson_id}"


@contextmanager
def lesson_action(lesson_id: str | None) -> Iterator[None]:
    """Every root receipt started inside names the lesson (an opening's: the id minted for it)."""

    with annotate_calls(**{LESSON_KEY: lesson_id}) if lesson_id else nullcontext():
        yield


def working_on(key: str | None):
    """Every root receipt started inside names the logical work ``key`` (the innermost one wins)."""

    return annotate_calls(**{WORK_KEY: key}) if key else nullcontext()


def turn_capture(repository: Any, key: str, purpose: str, *, window_s: float) -> MC.PaidCapture:
    """The capture of one teacher request's turn: the wire turn as returned, under the turn checkpoint's ``key``."""

    return MC.PaidCapture(repository.sqlite_path, window_s=window_s,
                          envelope=lambda answer: (key, purpose, answer.model_dump(mode="json")))


def latest_attempts(repository: Any, lesson_id: str, works: Sequence[str]) -> dict[str, dict[str, Any]]:
    """The newest root receipt naming each of ``works`` for this lesson (absent: none names it), with the capture it
    names (``capture_key``) and whether that capture is still kept unpublished (``kept``). Read-only."""

    wanted = set(works)
    if not wanted:
        return {}
    with repository.connection() as connection:
        rows = connection.execute(
            "SELECT json_extract(budget_json, '$.lesson_work') AS work, json_extract(budget_json, '$.capture_key') "
            "AS capture_key, json_extract(budget_json, '$.capture_context') AS capture_context, id, purpose, status, "
            "started_at "
            "FROM model_call_receipts WHERE parent_call_id IS NULL AND budget_json IS NOT NULL "
            "AND json_valid(budget_json) AND json_extract(budget_json, '$.lesson_id') = ? "
            "ORDER BY started_at, rowid", (lesson_id,)).fetchall()
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row["work"] in wanted:
                latest[str(row["work"])] = {"id": row["id"], "purpose": row["purpose"], "status": row["status"],
                                            "started_at": row["started_at"], "capture_key": row["capture_key"],
                                            "capture_context": row["capture_context"]}
        for attempt in latest.values():
            attempt["kept"] = attempt["capture_key"] is not None and _kept(connection, attempt["capture_key"])
    return latest


def _kept(connection: Any, key: str) -> bool:
    """Whether the capture under ``key`` is still unpublished: a turn checkpoint exists only until its publication or
    refusal deletes it; a paid grade is kept while ``retained`` or ``validated``."""

    row = connection.execute("SELECT result_json FROM model_work_checkpoints WHERE cache_key = ?", (key,)).fetchone()
    if row is None:
        return False
    try:
        stored = json.loads(row[0])
    except (TypeError, ValueError):
        return False
    state = stored.get("state") if isinstance(stored, dict) and "paid_id" in stored else None
    return state is None or state in ("retained", "validated")


#: Ledger rows that a turn's capture tolerates between its capture and its restore: spend bookkeeping and the action's
#: usage row (never in a prompt); a refused teacher turn of the same work is tolerated too (:func:`context_rows`).
BOOKKEEPING = frozenset({"spend_reserved", "spend", "usage"})


def context_rows(turns: Sequence[Mapping[str, Any]], boundary_id: Any) -> list[str]:
    """The ledger rows a turn's answer was produced in context of (the review fix round's identity, §8.1): every row of
    the lesson but spend and usage bookkeeping and the teacher turns refused after the row that opened the work (this
    work's own correction refusals). Any other row written since the capture (a topic decision, a goal, another
    process's row) is a change of context."""

    after = False
    rows: list[str] = []
    for turn in turns:
        if str(turn["id"]) == str(boundary_id):
            after = True
        elif after and turn["action"] == "teacher_turn" and turn.get("validation") != "ok":
            continue
        if turn["action"] in BOOKKEEPING:
            continue
        rows.append(str(turn["id"]))
    return rows


def context_digest(turns: Sequence[Mapping[str, Any]], boundary_id: Any) -> str:
    return content_key(context_rows(turns, boundary_id))


def kept_turn(repository: Any, lesson_id: str, work: str | None, *, purpose: str) -> dict[str, Any] | None:
    """The newest teacher answer captured for exactly this unresolved logical ``work`` and not yet published or refused
    (§8.1, as clarified by the stage's reviews), with the identity it was captured under (``identity``, ``context``) and
    the model that produced it: what Continue considers before it builds or limits a prompt again. It is reused only
    when that identity still matches (the caller compares). Never by the lesson alone: a later reply is other work."""

    if work is None:
        return None
    with repository.connection() as connection:
        rows = connection.execute(
            "SELECT json_extract(budget_json, '$.capture_key'), json_extract(budget_json, '$.capture_identity'), "
            "json_extract(budget_json, '$.capture_context'), model FROM model_call_receipts "
            "WHERE parent_call_id IS NULL AND purpose = ? AND status = 'completed' AND budget_json IS NOT NULL "
            "AND json_valid(budget_json) AND json_extract(budget_json, '$.lesson_id') = ? "
            "AND json_extract(budget_json, '$.lesson_work') = ? "
            "AND json_extract(budget_json, '$.capture_key') IS NOT NULL ORDER BY started_at DESC, rowid DESC",
            (purpose, lesson_id, work)).fetchall()
        for key, identity, context, model in rows:
            if _kept(connection, key):
                return {"key": str(key), "identity": identity, "context": context, "model": model}
    return None


def continue_note(repository: Any, lesson_id: str, works: Sequence[str],
                  optional: Sequence[str] = (), contexts: Mapping[str, str] | None = None) -> dict[str, Any] | None:
    """What *Continue* (or a resend) would meet for the lesson's unresolved ``works``, the first that says anything:
    ``{"kind", "work", "purpose"}`` with ``kind`` ``outcome_unknown`` (the newest attempt's end was never recorded; or,
    by the legacy rule, no receipt names the work), ``may_be_paid_again`` (it failed) or ``answer_kept`` (it completed
    and its answer is captured but never reached the learner: Continue shows it without a new request); None when
    every attempt finished and was published, or nothing is unresolved. ``optional``: work that counts only once a
    receipt names it (a pending command input, an opening's plan), never by the legacy rule. ``contexts``: each turn
    work's current context digest (:func:`context_digest`); a kept answer whose capture context differs reads
    ``answer_kept_outdated`` (the lesson changed since: Continue asks again, which may be paid a second time). A kept
    answer whose context still matches is reused unless the teacher's route or instructions changed since, which this
    read cannot see (Continue then asks again). Read-only; the caller asks only while no step holds the lesson lock."""

    if not works and not optional:
        return None
    latest = latest_attempts(repository, lesson_id, [*works, *optional])
    for work in [*works, *optional]:
        attempt = latest.get(work)
        if attempt is None and work not in works:
            continue
        if attempt is None or attempt["status"] == "started":
            # A started receipt is a request whose end was never recorded; with none at all (work opened before
            # receipts carried their work) the outcome is unknown too.
            return {"kind": OUTCOME_UNKNOWN, "work": work, "purpose": attempt and attempt["purpose"]}
        if attempt["status"] in _FAILED:
            return {"kind": MAY_BE_PAID_AGAIN, "work": work, "purpose": attempt["purpose"]}
        if attempt["kept"]:
            current = (contexts or {}).get(work)
            outdated = current is not None and attempt.get("capture_context") != current
            return {"kind": ANSWER_KEPT_OUTDATED if outdated else ANSWER_KEPT, "work": work,
                    "purpose": attempt["purpose"]}
    return None


__all__ = [
    "ANSWER_KEPT", "ANSWER_KEPT_OUTDATED", "BOOKKEEPING", "GRADE_UNSAVED_LINE", "LESSON_KEY", "MAY_BE_PAID_AGAIN", "OUTCOME_UNKNOWN", "RESULT_UNSAVED", "RESULT_UNSAVED_LINE",
    "WORK_KEY", "answer_work", "context_digest", "context_rows", "continue_note", "input_work", "kept_turn", "latest_attempts", "lesson_action", "opening_work",
    "turn_capture", "turn_work", "working_on",
]
