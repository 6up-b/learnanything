"""A paid grading result that outlives a failed publication: one mechanism for every grading door.

A door pays for a grade, validates it, then publishes it in a transaction of its own. When the publication fails
after the payment, the door's retry must publish the result it paid for, never pay again for the same request, and
never publish a result that answered another request. Every door keeps its paid result here, as one row per paid
call (``model_work_checkpoints``), keyed by

* the door's **operation**: what one retry names (a submission, the regrade of one grading epoch, a conversation's
  finish, a lesson check's attempt, an offline run's answer), and
* the **request hash** (:func:`request_hash`): the complete request the door paid for, its prompt bytes, output
  schema, sample count, model route and the revisions it was rendered from.

A changed request (an edited rubric criterion under the same ids, another required method, another route) hashes
differently, so it never matches a result paid for the old one, and its own result is kept under its own key: the
key also names the paid call, so no two calls ever share one. A row is in one state:

* ``retained``: the response as it came back, kept before the door validated it, as evidence that it was paid for;
* ``validated``: the door's validation accepted it and publication has not committed; the only restorable state;
* ``rejected``: the door's validation refused it; kept as evidence, never restored (the retry asks again);
* ``published``: set in the publication's own transaction, so a committed result is never published twice;
* ``superseded``: a retry found that this operation's request changed since; kept as evidence, never restored.

A restored result supplies only the model's output and which paid call produced it. Everything the publication
records about the submission itself (its timing, its admission, its coldness, its instant) is computed by the try
that publishes it, exactly as for a first try: the mechanism changes nothing but whether the retry pays again.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Callable, Mapping

from learnloop.db.stores.model_calls import checkpoints_under, update_checkpoint
from learnloop.ids import new_ulid

#: The checkpoint purpose of every paid grading result.
PURPOSE = "paid_grading_result"
RETAINED, VALIDATED, REJECTED, PUBLISHED, SUPERSEDED = "retained", "validated", "rejected", "published", "superseded"


@dataclass(frozen=True)
class Operation:
    """What one retry of a door names. Two retries of one operation may still send different requests."""

    door: str
    operation: str

    @property
    def prefix(self) -> str:
        return f"paid-result:{self.door}:{self.operation}:"

    def owns(self, stored: Mapping[str, Any]) -> bool:
        # An operation is a prefix of another's key when it is a prefix of its name ("a" and "a:b"): the row says.
        return stored.get("door") == self.door and stored.get("operation") == self.operation


@dataclass(frozen=True)
class Paid:
    """One paid call's row: its key and what is stored under it."""

    key: str
    stored: dict[str, Any]

    @property
    def result(self) -> dict[str, Any]:
        return self.stored["result"]

    @property
    def binding(self) -> dict[str, Any]:
        """The ids the door minted for the paid request (the attempt, the run): a restore publishes under them."""
        return self.stored["binding"]

    @property
    def state(self) -> str:
        return self.stored["state"]


def request_hash(*, prompt: str, schema: Any, sample_count: int, route: Mapping[str, Any],
                 revisions: Mapping[str, Any]) -> str:
    """The identity of one complete grading request. Everything that could make a paid answer answer another
    question is in it: the prompt bytes (question, answer, rubric texts and points, key, method rules), the output
    schema, the number of samples, the model route and the revision identities it was rendered from."""

    payload = {"prompt": prompt, "schema": schema, "sample_count": int(sample_count), "route": dict(route),
               "revisions": dict(revisions)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _rows(rows: list[dict[str, Any]], operation: Operation) -> list[Paid]:
    return [Paid(row["key"], row["result"]) for row in rows if operation.owns(row["result"])]


def restorable(repository: Any, operation: Operation, request_now: Callable[[Mapping[str, Any]], str], *,
               retained: bool = False) -> Paid | None:
    """The operation's validated result whose request is the one the door would send now, oldest first, if any.

    ``request_now`` renders, for a row's binding (the ids its request was rendered with), the hash of the request
    the door would send now. A validated or retained row whose request no longer matches is marked superseded: the
    retry pays for the new request, and the old row is never restored. A retained row of the unchanged request
    stays as it is (a crash before validation, or a call still in flight): it is not restorable, unless the door
    says ``retained``: a door whose call cannot be in flight elsewhere (a lesson's grade, under the lesson lock) and
    whose validation is pure validates such a row again and never asks again (lesson steps spec §8.1)."""

    found = None
    wanted = (RETAINED, VALIDATED) if retained else (VALIDATED,)
    for paid in _rows(repository.model_checkpoints_under(operation.prefix), operation):
        if paid.state not in (RETAINED, VALIDATED):
            continue
        current = paid.stored["request_hash"] == request_now(paid.binding)
        if not current:
            _move(repository, paid, SUPERSEDED, reason="request_changed")
        elif paid.state in wanted and found is None:
            found = paid
    return found


def awaiting(repository: Any, operation: Operation) -> bool:
    """Whether the operation holds a validated result awaiting publication."""

    return any(paid.state == VALIDATED
               for paid in _rows(repository.model_checkpoints_under(operation.prefix), operation))


def retain(repository: Any, operation: Operation, *, request: str, binding: Mapping[str, Any],
           result: Mapping[str, Any]) -> Paid:
    """Keep a response the door has not validated yet."""

    return _insert(repository, operation, RETAINED, request=request, binding=binding, result=result)


def keep_validated(repository: Any, operation: Operation, *, request: str, binding: Mapping[str, Any],
                   result: Mapping[str, Any]) -> Paid:
    """Keep a response the door validated as it returned, awaiting publication."""

    return _insert(repository, operation, VALIDATED, request=request, binding=binding, result=result)


def validated(repository: Any, paid: Paid | None) -> Paid | None:
    """The retained response passed the door's validation: restorable until it is published."""

    if paid is None or paid.state == VALIDATED:
        return paid
    return _move(repository, paid, VALIDATED)


def reject(repository: Any, paid: Paid | None, *, reason: str) -> None:
    """The door's validation refused the response: kept as evidence, never restored. The retry asks again; how
    often a client retries is the client's (a deterministic refusal is refused again, as before results were kept)."""

    if paid is not None:
        _move(repository, paid, REJECTED, reason=reason)


class AlreadyPublished(Exception):
    """The selected paid result was published (or superseded) since it was restored: another retry got there
    first. Raised inside the publication's transaction, so nothing of this publication is kept."""


def claim(connection: Any, paid: Paid | None) -> None:
    """Move exactly this paid result from validated to published, on the publication's connection inside its
    transaction, or raise :class:`AlreadyPublished`: two retries that restored one result publish it once."""

    if paid is None:
        return
    row = connection.execute("SELECT result_json FROM model_work_checkpoints WHERE cache_key = ?",
                             (paid.key,)).fetchone()
    stored = json.loads(row[0]) if row is not None else None
    if stored is None or stored.get("state") != VALIDATED or not update_checkpoint(
            connection, paid.key, expected=stored, result={**stored, "state": PUBLISHED}):
        raise AlreadyPublished(paid.key)


def published(connection: Any, operation: Operation | None) -> None:
    """Mark the operation's validated results published, on the publication's own connection inside its
    transaction: the mark commits with the rows it published or not at all, so a committed result is never
    restored again."""

    if operation is None:
        return
    for paid in _rows(checkpoints_under(connection, operation.prefix), operation):
        if paid.state == VALIDATED:
            update_checkpoint(connection, paid.key, expected=paid.stored, result={**paid.stored, "state": PUBLISHED})


def retained_row(operation: Operation, *, request: str, binding: Mapping[str, Any], result: Mapping[str, Any]) -> Paid:
    """A ``retained`` row as it would be stored, not yet written: what a capture writes in the transaction that finishes
    the paid call's receipt (``learnloop.db.stores.model_calls.PaidCapture``)."""

    return _row(operation, RETAINED, request=request, binding=binding, result=result)


def _row(operation: Operation, state: str, *, request: str, binding: Mapping[str, Any],
         result: Mapping[str, Any]) -> Paid:
    paid_id = new_ulid()
    key = f"{operation.prefix}{request}:{paid_id}"
    stored = {"state": state, "door": operation.door, "operation": operation.operation, "request_hash": request,
              "paid_id": paid_id, "binding": dict(binding), "result": dict(result)}
    return Paid(key, stored)


def _insert(repository: Any, operation: Operation, state: str, *, request: str, binding: Mapping[str, Any],
            result: Mapping[str, Any]) -> Paid:
    paid = _row(operation, state, request=request, binding=binding, result=result)
    repository.save_model_checkpoint(paid.key, purpose=PURPOSE, result=paid.stored)
    return paid


def _move(repository: Any, paid: Paid, state: str, **fields: Any) -> Paid:
    moved = {**paid.stored, "state": state, **fields}
    # Lost to a concurrent change (another retry superseded it, its publication committed): that change stands.
    repository.update_model_checkpoint(paid.key, expected=paid.stored, result=moved)
    return Paid(paid.key, moved)


__all__ = [
    "AlreadyPublished", "Operation", "PUBLISHED", "awaiting", "claim", "PURPOSE", "Paid", "REJECTED", "RETAINED", "SUPERSEDED", "VALIDATED", "keep_validated",
    "published", "reject", "request_hash", "restorable", "retain", "retained_row", "validated",
]
