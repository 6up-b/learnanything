"""Whether a lesson's generated delayed check can still be taken cold (teacher TE6; spec_teacher_v2 §7.2 step 4).

The one exposure rule, read by the serving doors (``scheduling.lesson_delayed``) and by the answer's own transaction
(``attempts.attempts.apply_attempt``): a check's topic counts as shown once an answer was shown on its item or its
learning object since its commitment (the reveal ledger's topic-wide check), or another lesson checked its learning
object since then (re-teaching). The window opens at the commitment, not at ``ready``: while the question is still
being written another lesson may re-teach the LO. The committing lesson's own checks are not counted: what that
lesson displayed is the screen's to judge (``teacher.delayed_generated.screen``).

It sits in the attempts package, below the serving doors, because an answer must be classified where it is written.
"""

from __future__ import annotations

from typing import Any

from learnloop.attempts.reveal_ledger import production_admissibility
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import lessons as store

ANSWER_SHOWN_SINCE = "answer_shown_since"
RETAUGHT_SINCE = "retaught_since"


def topic_exposure(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str,
                   now: str) -> str | None:
    """Why the check can no longer be taken cold at ``now`` (its topic shown since ``since``), or None.

    While the committing lesson is open its own displays (reveals with basis ``lesson:<id>``) are the screen's to
    judge, so they are left out of that window; every other reveal on the item or the LO counts. From its close on, the
    reveal ledger's own admissibility reads the rest."""

    from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD

    with repository.connection() as connection:
        row = connection.execute("SELECT closed_at FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
        closed = str(row[0]) if row and row[0] else None
        lesson_end = min(closed, now) if closed else now
        other = connection.execute(
            "SELECT 1 FROM reveal_events WHERE (practice_item_id = ? OR learning_object_id = ?) AND created_at > ? "
            "AND created_at <= ? AND COALESCE(basis, '') != ? AND amount >= ? LIMIT 1",
            (item_id, learning_object_id, since, lesson_end, f"lesson:{lesson_id}",
             AUTO_PRIME_REVEAL_THRESHOLD)).fetchone()
    if other is not None:
        return ANSWER_SHOWN_SINCE
    if closed is not None and closed < now:
        verdict = production_admissibility(repository, practice_item_id=item_id,
                                           learning_object_id=learning_object_id, produced_at=now,
                                           since=max(closed, since))
        if not verdict.admissible:
            return ANSWER_SHOWN_SINCE
    with repository.connection() as connection:
        retaught = connection.execute(
            "SELECT 1 FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
            "AND created_at <= ? LIMIT 1",
            (learning_object_id, lesson_id, since, now)).fetchone()
    return RETAUGHT_SINCE if retaught else None


def answer_exposure(repository: Any, item_id: str, *, at: str) -> dict[str, Any] | None:
    """An answer to a ready generated delayed check, at ``at``: the check and why the answer is not cold, or None (not
    such a check, or cold). Asked in the answer's transaction, so an exposure between opening the check and
    submitting it counts."""

    with repository.connection() as connection:
        rows = store.delayed_events(connection, item_id=item_id)
    by_check: dict[tuple[str, str, str], dict[str, dict[str, Any]]] = {}
    for row in rows:
        by_check.setdefault((str(row["lesson_id"]), str(row["node_id"]), str(row["purpose"])), {})[
            str(row["event"])] = row
    for (lesson_id, node_id, purpose), events in by_check.items():
        ready = events.get("ready")
        if ready is None or ready.get("item_id") != item_id or ready.get("source") != "generated":
            continue
        since = str((events.get("committed") or ready)["created_at"])
        why = topic_exposure(repository, item_id=item_id, learning_object_id=str(ready["learning_object_id"]),
                             lesson_id=lesson_id, since=since, now=at)
        if why is None:
            return None
        return {"lesson_id": lesson_id, "node_id": node_id, "purpose": purpose,
                "learning_object_id": str(ready["learning_object_id"]), "commitment_id": ready.get("commitment_id"),
                "due": ready.get("due"), "item_id": item_id, "reason": why}
    return None


def record_answer_exposure(repository: Any, exposure: dict[str, Any], *, attempt_id: str, algorithm_version: str,
                           clock: Clock | None = None) -> bool:
    """The exposure an answer found, on the check's ledger with the attempt (``exposed``, at most once)."""

    with repository.atomic(), repository.connection() as connection:
        return store.insert_delayed_event(connection, {
            "lesson_id": exposure["lesson_id"], "node_id": exposure["node_id"], "purpose": exposure["purpose"],
            "learning_object_id": exposure["learning_object_id"], "event": "exposed", "source": "generated",
            "item_id": exposure["item_id"], "commitment_id": exposure["commitment_id"], "generation_job_id": None,
            "due": exposure["due"], "reason": exposure["reason"],
            "detail": {"attempt_id": attempt_id, "at": "answer"}, "algorithm_version": algorithm_version,
            "created_at": utc_now_iso(clock)})


def for_live_answer(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None = None) -> dict[str, Any] | None:
    """``apply_attempt``'s question for a live answer (its ``ApplyAttemptInput``): :func:`answer_exposure` at the
    vault's tag from mvp-0.80; None on replay, which reads the recorded attempt (``primed``) instead."""

    from learnloop.algorithm_versions import delayed_generated_on

    if attempt.replace_existing or not delayed_generated_on(vault.config.algorithms.algorithm_version):
        return None
    return answer_exposure(repository, attempt.draft.practice_item_id, at=utc_now_iso(clock))


def record(vault: Any, repository: Any, exposure: dict[str, Any], attempt_id: str, *,
           clock: Clock | None = None) -> bool:
    return record_answer_exposure(repository, exposure, attempt_id=attempt_id,
                                  algorithm_version=vault.config.algorithms.algorithm_version, clock=clock)


__all__ = ["ANSWER_SHOWN_SINCE", "RETAUGHT_SINCE", "answer_exposure", "for_live_answer", "record",
           "record_answer_exposure", "topic_exposure"]
