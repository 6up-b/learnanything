"""Lesson steps LS3 (spec_lesson_steps_background_v1 §5): durable input, the lesson's outbox.

What the learner sends to a lesson step goes into ``lesson_inputs`` before any work, keyed by the request id the client
mints before it sends and reuses on every resend of the same input, bound to its lesson, its exact reference (the open
check, probe, prediction or offer it answers, an opening's entry) and its revision (the lesson's last row the screen had
shown). The row is admitted under the vault's lesson lock (§7), then validated there (§5.2); its terminal state is
written in the transaction of the lesson row it names (§5.3), through :class:`Intake`:

* ``journaled``: the input itself is recorded in a journal row (``acknowledge(connection, JOURNALED, row_id)``);
* ``done``: a control action, naming the durable row its work produced;
* ``settled``: the lesson already holds exactly this input or decision (decided by exact identity, never by "a later
  row"), naming that row;
* ``returned``: the input cannot be used; the disposition says why. Its words stay until the learner discards them or a
  replacement naming it in ``replaces`` is journaled (§5.4).

A ``pending`` row is work that never reached a terminal state (a failure before journaling, or a run that ended): the
same id is resent only then, and only by the learner's act (§5.5). The same id with another input is
``request_reused``. Terminal rows lose their words and are kept indefinitely (tombstones), so a retry of a lost response
is answered exactly, after any restart or from another instance.

No lesson row gains a key, so no transcript, prompt, checkpoint key or identity pin moves. Transport state: no rule and
no AD reader reads the outbox, and it takes no algorithm tag.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import lesson_inputs as store
from learnloop.ids import new_ulid
from learnloop.teacher import step_lock as SL

JOURNALED, DONE, SETTLED, RETURNED, PENDING = store.JOURNALED, store.DONE, store.SETTLED, store.RETURNED, store.PENDING

#: This process's run: a ``pending`` row admitted by another run, with no step working on it, is orphaned (§5.1).
RUN_ID = f"run_{new_ulid().lower()}"

#: The keys of each action's reference (§5.1 ``ref_json``) and of its words (``payload_json``), as the client sends them.
REFERENCE_KEYS: dict[str, tuple[str, ...]] = {
    "answer_prediction": ("prediction_ref",),
    "answer_check": ("check_ref",),
    "answer_probe": ("probe_ref",),
    "teach_anyway": ("probe_ref",),
}
WORD_KEYS: dict[str, tuple[str, ...]] = {
    "reply": ("text",),
    "answer_prediction": ("answer",),
    "answer_check": ("answer", "thinking", "tap"),
    "answer_probe": ("answer", "tap"),
    "open": ("goal_text",),
}

#: The binding each referenced action must carry when it has a request id (§5.2): a resend under the same id is then
#: bound to exactly what it was written for, never to whatever is open by then. Without an id (older callers) a missing
#: binding is accepted as before.
REQUIRED_BINDINGS: dict[str, str] = {
    "reply": "based_on_seq",
    "answer_prediction": "prediction_ref",
    "answer_check": "check_ref",
    "answer_probe": "probe_ref",
    "teach_anyway": "probe_ref",
}

#: The checkpoint purpose of a submitted lesson answer awaiting its grade (the service saves it; a discard drops it).
SUBMISSION_PURPOSE = "lesson_answer_submission"
#: The actions whose words are saved as such a submission, and the reference key it is saved under.
SUBMITTED_ACTIONS: dict[str, str] = {"answer_check": "check_ref", "answer_probe": "probe_ref"}


def submission_key(lesson_id: str, ref: str) -> str:
    return f"{SUBMISSION_PURPOSE}:{lesson_id}:{ref}"


#: What a returned input says, by its disposition, when it is answered again (a retry of a lost response, §5.5).
RETURNED_WORDS: dict[str, str] = {
    "empty": "Write something first.",
    "probe_open": "Submit your answer to the quick question to continue the lesson.",
    "stale_revision": "The teacher said something new. Read it, then send your message again.",
    "stale_check": "This question closed. Reopen the lesson to see what’s next.",
    "stale_probe": "That question is no longer open.",
    "stale_prediction": "The prediction these words answer is no longer open.",
    "stale_offer": "That topic offer is no longer open.",
    "lesson_closed": "This lesson is closed.",
    "discarded": "These words were discarded.",
    "replaced": "These words were sent again as a new message.",
}
#: The error code a disposition is answered with when it is not its own (the screen's existing words).
DISPOSITION_CODES: dict[str, str] = {"empty": "validation_error"}


class InputReused(ValueError):
    """The request id was already used for another input (§5.5)."""


class ReplacementRefused(ValueError):
    """``replaces`` names no input these words may replace: another lesson's, another action's or another question's, or
    one already used. Nothing is written."""


class IntakeLost(RuntimeError):
    """The input's row was no longer pending when its terminal state was written: the transaction rolls back."""


def split(action: str, payload: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(the action's reference, its words) from what the client sent."""

    ref = {key: payload.get(key) for key in REFERENCE_KEYS.get(action, ()) if payload.get(key) is not None}
    words = {key: payload.get(key) for key in WORD_KEYS.get(action, ()) if payload.get(key) is not None}
    return ref, words


def missing_binding(action: str, ref: Mapping[str, Any], based_on_seq: int | None) -> str | None:
    """The binding an input under a request id lacks (§5.2), or None."""

    key = REQUIRED_BINDINGS.get(action)
    if key is None:
        return None
    present = based_on_seq is not None if key == "based_on_seq" else bool(ref.get(key))
    return None if present else key


def input_hash(*, lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None,
               payload: Mapping[str, Any], replaces: str | None = None) -> str:
    """The input's identity (§5.1): lesson, action, reference, revision, words, and the input it replaces. The same id
    with another one is ``request_reused``; an opening's minted lesson id is not part of it (the client never saw it)."""

    body = json.dumps({"lesson_id": lesson_id, "action": action, "ref": dict(ref), "based_on_seq": based_on_seq,
                       "payload": dict(payload), "replaces": replaces}, sort_keys=True, ensure_ascii=False,
                      default=str)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def find(repository: Any, request_id: str) -> dict[str, Any] | None:
    with repository.connection() as connection:
        if not store.tables_present(connection):
            return None
        return store.get(connection, request_id)


def answer(row: Mapping[str, Any]) -> dict[str, Any]:
    """What the screen is told of an input: its id, its state and what it names."""

    return {"request_id": row["request_id"], "lesson_id": row["lesson_id"], "state": row["state"],
            "disposition": row.get("disposition"), "result_turn_id": row.get("result_turn_id")}


def refusal(row: Mapping[str, Any]) -> tuple[str, str]:
    """(error code, words) a ``returned`` input is answered with."""

    disposition = str(row.get("disposition") or "returned")
    return (DISPOSITION_CODES.get(disposition, disposition),
            RETURNED_WORDS.get(disposition, "This couldn't be used. Read the lesson, then send it again."))


@dataclass
class Intake:
    """The handle a lesson step's sites write the input's terminal state through (§5.3)."""

    request_id: str
    lesson_id: str
    action: str
    replaces: str | None = None
    clock: Clock | None = None
    #: The terminal state this step wrote (its transaction may still roll back; the row is the truth).
    resolved: str | None = None

    def acknowledge(self, connection: Any, state: str, row_id: str | None, *, disposition: str | None = None) -> None:
        """Inside the caller's transaction: the input's terminal state, naming ``row_id``. A journaled replacement
        releases the words of the input it replaces (§5.4)."""

        now = utc_now_iso(self.clock)
        if not store.resolve(connection, self.request_id, state=state, result_turn_id=row_id, disposition=disposition,
                             resolved_at=now):
            raise IntakeLost(f"lesson input {self.request_id} is no longer pending")
        if state == JOURNALED and self.replaces:
            replace(connection, self.replaces, lesson_id=self.lesson_id, action=self.action, clock=self.clock)
        self.resolved = state

    def journaled(self, connection: Any, row_id: str) -> None:
        self.acknowledge(connection, JOURNALED, row_id)

    def settle(self, connection: Any, row_id: str | None) -> None:
        self.acknowledge(connection, SETTLED, row_id)

    def done(self, connection: Any, row_id: str | None) -> None:
        self.acknowledge(connection, DONE, row_id)

    def refuse(self, repository: Any, disposition: str) -> None:
        """``returned`` with ``disposition``, in its own transaction; the words stay (§5.4)."""

        with repository.atomic():
            self.acknowledge(repository.connection(), RETURNED, None, disposition=disposition)


def replacement_problem(connection: Any, replaces: str, *, lesson_id: str, action: str,
                        ref: Mapping[str, Any]) -> str | None:
    """Why ``replaces`` cannot be replaced by an input of ``lesson_id``, ``action`` and ``ref`` (None: it can). Only a
    pending or returned input of the same lesson and action, written for the same question, may be replaced."""

    row = store.get(connection, replaces)
    if row is None:
        return "unknown"
    if row["lesson_id"] != lesson_id or row["action"] != action:
        return "another_input"
    if action != "reply" and dict(row["ref"]) != dict(ref):
        return "another_question"
    if row["state"] not in (PENDING, RETURNED):
        return "already_used"
    return None


def replace(connection: Any, request_id: str, *, lesson_id: str, action: str, clock: Clock | None) -> None:
    """A journaled replacement's predecessor: a returned one's words are released; one still pending (the learner sent
    edited words under a new id) is returned ``replaced`` and released, since its words were sent again. Only an input of
    the same lesson and action (admission checked it; checked again here, so nothing else is ever released)."""

    row = store.get(connection, request_id)
    if row is None or row["lesson_id"] != lesson_id or row["action"] != action:
        return
    if row["state"] == PENDING:
        store.resolve(connection, request_id, state=RETURNED, result_turn_id=None, disposition="replaced",
                      resolved_at=utc_now_iso(clock))
    store.release_payload(connection, request_id)


def resolve_other(connection: Any, request_id: str | None, state: str, row_id: str | None, *,
                  disposition: str | None = None, clock: Clock | None = None) -> bool:
    """Inside the caller's transaction: another pending input's terminal state (the close's rule, §5.3). Nothing when
    the row is absent or no longer pending."""

    if not request_id:
        return False
    return store.resolve(connection, request_id, state=state, result_turn_id=row_id, disposition=disposition,
                         resolved_at=utc_now_iso(clock))


def admit(repository: Any, *, request_id: str, lesson_id: str, hash_lesson_id: str | None, action: str,
          ref: Mapping[str, Any], based_on_seq: int | None, replaces: str | None, payload: Mapping[str, Any],
          clock: Clock | None, run: str = RUN_ID) -> Intake | dict[str, Any]:
    """Under the lesson lock: the input's row, written before any work (§5.2). A new id is inserted ``pending``; a
    ``pending`` row of the same input is taken up again by this run (its opening keeps the lesson id minted for it); a
    terminal row is returned as it is, to be answered from (a retry of a lost response). Raises :class:`InputReused`
    for the same id with another input, and :class:`ReplacementRefused` for a ``replaces`` naming no input these words
    may replace (nothing written either way)."""

    digest = input_hash(lesson_id=hash_lesson_id, action=action, ref=ref, based_on_seq=based_on_seq, payload=payload,
                        replaces=replaces)
    with repository.atomic():
        connection = repository.connection()
        row = store.get(connection, request_id)
        if row is None:
            if replaces:
                problem = replacement_problem(connection, replaces, lesson_id=lesson_id, action=action, ref=ref)
                if problem is not None:
                    raise ReplacementRefused(problem)
            store.insert(connection, request_id=request_id, lesson_id=lesson_id, action=action, ref=ref,
                         based_on_seq=based_on_seq, replaces=replaces, payload=payload, input_hash=digest,
                         admitted_by=run, created_at=utc_now_iso(clock))
            return Intake(request_id, lesson_id, action, replaces=replaces, clock=clock)
        if row["input_hash"] != digest or row["action"] != action:
            raise InputReused(request_id)
        if row["state"] != PENDING:
            return row
        store.readmit(connection, request_id, admitted_by=run)
        return Intake(request_id, str(row["lesson_id"]), action, replaces=row.get("replaces"), clock=clock)


def reused_or_terminal(repository: Any, *, request_id: str, hash_lesson_id: str | None, action: str,
                       ref: Mapping[str, Any], based_on_seq: int | None, payload: Mapping[str, Any],
                       replaces: str | None = None) -> dict[str, Any] | None:
    """Before the lock: a terminal row of the same input (answered from at once, whatever step runs), or None. Raises
    :class:`InputReused` for the same id with another input. A pending row is taken up only under the lock."""

    row = find(repository, request_id)
    if row is None:
        return None
    digest = input_hash(lesson_id=hash_lesson_id, action=action, ref=ref, based_on_seq=based_on_seq, payload=payload,
                        replaces=replaces)
    if row["input_hash"] != digest or row["action"] != action:
        raise InputReused(request_id)
    return row if row["state"] != PENDING else None


def pending_inputs(repository: Any, *, lesson_id: str | None = None,
                   request_ids: Sequence[str] = ()) -> dict[str, Any]:
    """``lesson.pending_inputs`` (§5.5), model-free and read-only: every input whose words are still the learner's to act
    on (``pending``, or ``returned`` with its words), one lesson's or the vault's, each with whether its lesson exists
    (an opening that died before its lesson row) and whether a step is working on it now; and, for ``request_ids``, each
    one's state (None: the outbox never received it)."""

    from learnloop.db.stores import lessons as lessons_store

    with repository.connection() as connection:
        if not store.tables_present(connection):
            return {"inputs": [], "known": [_unknown(request_id) for request_id in request_ids]}
        rows = store.unresolved(connection, lesson_id=lesson_id)
        known = store.many(connection, list(request_ids))
        existing = {row["lesson_id"] for row in rows if lessons_store.lesson(connection, row["lesson_id"]) is not None}
    holder = SL.running_step(repository.sqlite_path) if any(row["state"] == PENDING for row in rows) else None
    working = holder.request_id if holder is not None else None
    inputs = [{**answer(row), "action": row["action"], "ref": row["ref"], "based_on_seq": row["based_on_seq"],
               "replaces": row.get("replaces"), "payload": row["payload"], "created_at": row["created_at"],
               "lesson_exists": row["lesson_id"] in existing,
               "running": row["state"] == PENDING and working is not None and working == row["request_id"],
               "outcome": _outcome(repository, row, exists=row["lesson_id"] in existing, working=working)}
              for row in rows]
    return {"inputs": inputs,
            "known": [answer(known[request_id]) if request_id in known else _unknown(request_id)
                      for request_id in request_ids]}


def _outcome(repository: Any, row: Mapping[str, Any], *, exists: bool, working: str | None) -> dict[str, Any] | None:
    """LS4 (§8.3): what resending a pending input would meet, from the receipts its own work started: a typed command's
    retrieval or resolution (``input:<id>``) and an opening's plan before its lesson row (``opening:<lesson>``, under the
    lesson id minted for it). None while a step works on it, once it is not pending, or when no receipt names it."""

    from learnloop.teacher import paid_work as PW

    if row["state"] != PENDING or working == row["request_id"]:
        return None
    works = [PW.input_work(row["request_id"])]
    if row["action"] == "open" and not exists:
        works.append(PW.opening_work(row["lesson_id"]))
    return PW.continue_note(repository, str(row["lesson_id"]), [], optional=works)


def _unknown(request_id: str) -> dict[str, Any]:
    """A request id the outbox never received (``state`` None): nothing of it reached the lesson."""

    return {"request_id": request_id, "lesson_id": None, "state": None, "disposition": None, "result_turn_id": None}


def _drop_own_submission(connection: Any, row: Mapping[str, Any]) -> None:
    """A discarded pending answer's saved submission goes with it, in the discard's transaction, only while the saved
    one is still this request's (a newer submission under the same question is kept)."""

    from learnloop.db.stores.model_calls import delete_checkpoint

    key_name = SUBMITTED_ACTIONS.get(str(row["action"]))
    ref = (row.get("ref") or {}).get(key_name) if key_name else None
    if not ref:
        return
    key = submission_key(str(row["lesson_id"]), str(ref))
    stored = connection.execute("SELECT result_json FROM model_work_checkpoints WHERE cache_key = ?", (key,)).fetchone()
    if stored is None:
        return
    saved = json.loads(stored[0])
    if isinstance(saved, Mapping) and saved.get("request_id") == row["request_id"]:
        delete_checkpoint(connection, key, result=saved)


def release(repository: Any, request_id: str, *, clock: Clock | None = None) -> dict[str, Any]:
    """``lesson.input_release`` (§5.4): the learner discards an input's words. A ``returned`` row's words are released;
    a ``pending`` row is returned ``discarded`` with its words released, so it is never resent; a row already terminal
    keeps what it is. Holds the lesson lock shared (bounded by the admission wait), so no step working on the input can
    overlap it. Raises :class:`step_lock.LessonBusy` / :class:`step_lock.StepLockUnavailable`."""

    with SL.hold(repository, mode=SL.SHARED, wait_s=SL.ADMISSION_WAIT_S, kind="lesson.input_release",
                 request_id=request_id):
        with repository.atomic():
            connection = repository.connection()
            row = store.get(connection, request_id) if store.tables_present(connection) else None
            if row is None:
                return {"request_id": request_id, "released": False, "state": None}
            released = False
            if row["state"] == PENDING:
                store.resolve(connection, request_id, state=RETURNED, result_turn_id=None, disposition="discarded",
                              resolved_at=utc_now_iso(clock))
                _drop_own_submission(connection, row)
            if row["state"] in (PENDING, RETURNED):
                released = store.release_payload(connection, request_id)
            after = store.get(connection, request_id)
    return {"request_id": request_id, "released": released, "state": after["state"] if after else None}


__all__ = [
    "DONE", "JOURNALED", "PENDING", "REQUIRED_BINDINGS", "RETURNED", "RUN_ID", "SETTLED", "SUBMISSION_PURPOSE",
    "SUBMITTED_ACTIONS", "InputReused", "Intake", "IntakeLost", "ReplacementRefused", "admit", "answer", "find",
    "input_hash", "missing_binding", "pending_inputs", "refusal", "release", "replace", "replacement_problem",
    "resolve_other", "reused_or_terminal", "split", "submission_key",
]
