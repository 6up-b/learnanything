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

from dataclasses import replace
from typing import Any

from learnloop.attempts.reveal_ledger import production_admissibility
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import lessons as store

ANSWER_SHOWN_SINCE = "answer_shown_since"
RETAUGHT_SINCE = "retaught_since"


def topic_exposure(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str,
                   now: str, submission: tuple[str | None, str | None] | None = None,
                   knowledge: Any = None) -> str | None:
    """Why the check can no longer be taken cold at ``now`` (its topic shown since ``since``), or None.

    While the committing lesson is open its own displays (reveals with basis ``lesson:<id>``) are the screen's to
    judge, so they are left out of that window; every other reveal on the item or the LO counts, summed over the
    whole window against the house exposure threshold (auto-prime's: two small reveals that together show the
    answer expose it as one large one does). From its close on, the reveal ledger's own admissibility reads the rest.

    The check's own self-grade disclosure is no exposure of it. ``submission`` is the answer being judged (its retry
    key and its trace): its own disclosure, exactly that frozen and unchanged trace, is exempt, and any other
    counts. Without one (a door, the worker, a reader of the lifecycle), a disclosure on the check's own item is its
    administration's self-grade still pending, which its answer's own transaction judges.

    A reveal on the check's own item counts however small and however long ago within the window: a routine
    display's coverage ends after about a day, which suits a sibling's key seen on the LO, but this question's own
    key stays seen, and an edited answer sent two days after it was shown is not cold.

    ``knowledge`` is what the deciding answer knew of the reveal verdicts (its draft's watermark), so the answer's
    record states exactly what decided it; a serving door passes none and reads every verdict known now."""

    from learnloop.serve_eligibility import (
        AUTO_PRIME_REVEAL_THRESHOLD,
        disclosure_identity,
        is_own_disclosure,
        read_answer_shown,
    )

    def own(row: Any) -> bool:
        if str(row.get("practice_item_id") or "") != str(item_id):
            return False
        if submission is not None:
            return is_own_disclosure(row, submission[0], submission[1])
        return disclosure_identity(row) is not None

    with repository.connection() as connection:
        row = connection.execute("SELECT closed_at FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    closed = str(row[0]) if row and row[0] else None
    lesson_end = min(closed, now) if closed else now
    if read_answer_shown(repository, practice_item_id=item_id, since=since, until=now,
                         rule=lambda row: not own(row), knowledge=knowledge).any_shown:
        return ANSWER_SHOWN_SINCE
    lesson_basis = f"lesson:{lesson_id}"
    during = read_answer_shown(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                               since=since, until=lesson_end,
                               rule=lambda row: (row.get("basis") or "") != lesson_basis and not own(row),
                               knowledge=knowledge)
    if during.reaches(AUTO_PRIME_REVEAL_THRESHOLD):
        return ANSWER_SHOWN_SINCE
    if closed is not None and closed < now:
        verdict = production_admissibility(repository, practice_item_id=item_id,
                                           learning_object_id=learning_object_id, produced_at=now,
                                           since=max(closed, since), exempt=own, knowledge=knowledge)
        if not verdict.admissible:
            return ANSWER_SHOWN_SINCE
    with repository.connection() as connection:
        retaught = connection.execute(
            "SELECT 1 FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
            "AND created_at <= ? LIMIT 1",
            (learning_object_id, lesson_id, since, now)).fetchone()
    return RETAUGHT_SINCE if retaught else None


def answer_exposure(repository: Any, item_id: str, *, at: str,
                    submission: tuple[str | None, str | None] | None = None,
                    knowledge: Any = None) -> dict[str, Any] | None:
    """An answer to a ready generated delayed check, at ``at``: the check and why the answer is not cold, or None (not
    such a check, or cold). Asked in the answer's transaction, so an exposure between opening the check and
    submitting it counts. ``submission``: the answer's retry key and trace (its own self-grade disclosure);
    ``knowledge``: the verdicts the answer decides by (:func:`topic_exposure`).

    An ``exposed`` already recorded (by a door, the worker or the serve) is terminal: the answer is not cold whatever
    the reveal ledger reads now (a sibling's display that exposed it may have ended its coverage since)."""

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
        recorded = events.get("exposed")
        if recorded is not None:
            why = str(recorded.get("reason") or ANSWER_SHOWN_SINCE)
        else:
            since = str((events.get("committed") or ready)["created_at"])
            why = topic_exposure(repository, item_id=item_id, learning_object_id=str(ready["learning_object_id"]),
                                 lesson_id=lesson_id, since=since, now=at, submission=submission,
                                 knowledge=knowledge)
        if why is None:
            return None
        return {"lesson_id": lesson_id, "node_id": node_id, "purpose": purpose,
                "learning_object_id": str(ready["learning_object_id"]), "commitment_id": ready.get("commitment_id"),
                "due": ready.get("due"), "item_id": item_id, "reason": why}
    return None


def answer_provenance(repository: Any, item_id: str, *, at: str,
                      submission: tuple[str | None, str | None] | None = None,
                      knowledge: Any = None, as_recorded: bool = True) -> dict[str, Any] | None:
    """:func:`answer_exposure`'s question with its provenance, for the record of a cold submission: the ready generated
    check on the item (None when there is none), whether its topic counts as shown at ``at`` (``why``: the same rule,
    the same reads, the same precedence), and what the rule counted, by identity: ``reveal_ids``, the reveal rows on
    the item or its learning object it counted (the verdict stand-ins too), and ``check_ids``, another lesson's checks
    on the learning object since the commitment (re-teaching). A recorded ``exposed`` is terminal and named by its
    event, unless ``as_recorded`` is False (what the rule read at ``at``, for the moment a recorded ``exposed`` was
    written). Every read is made, whatever decides first, so two readings can be compared row by row."""

    from learnloop.serve_eligibility import (
        AUTO_PRIME_REVEAL_THRESHOLD,
        disclosure_identity,
        is_own_disclosure,
        read_answer_shown,
    )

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
        out: dict[str, Any] = {"lesson_id": lesson_id, "node_id": node_id, "purpose": purpose, "why": None,
                               "reveal_ids": frozenset(), "check_ids": frozenset()}
        recorded = events.get("exposed") if as_recorded else None
        if recorded is not None:
            out.update(why=str(recorded.get("reason") or ANSWER_SHOWN_SINCE),
                       check_ids=frozenset({f"exposed:{recorded.get('id')}"}))
            return out
        learning_object_id = str(ready["learning_object_id"])
        since = str((events.get("committed") or ready)["created_at"])

        def own(row: Any) -> bool:
            if str(row.get("practice_item_id") or "") != str(item_id):
                return False
            if submission is not None:
                return is_own_disclosure(row, submission[0], submission[1])
            return disclosure_identity(row) is not None

        with repository.connection() as connection:
            closed_row = connection.execute("SELECT closed_at FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
            checks = [str(row[0]) for row in connection.execute(
                "SELECT id FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
                "AND created_at <= ? ORDER BY created_at, id", (learning_object_id, lesson_id, since, at))]
        closed = str(closed_row[0]) if closed_row and closed_row[0] else None
        lesson_end = min(closed, at) if closed else at
        on_item = read_answer_shown(repository, practice_item_id=item_id, since=since, until=at,
                                    rule=lambda row: not own(row), knowledge=knowledge)
        lesson_basis = f"lesson:{lesson_id}"
        during = read_answer_shown(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                                   since=since, until=lesson_end,
                                   rule=lambda row, basis=lesson_basis: (row.get("basis") or "") != basis
                                   and not own(row), knowledge=knowledge)
        verdict = (production_admissibility(repository, practice_item_id=item_id,
                                            learning_object_id=learning_object_id, produced_at=at,
                                            since=max(closed, since), exempt=own, knowledge=knowledge)
                   if closed is not None and closed < at else None)
        ids = {str(row.get("id") if isinstance(row, dict) else getattr(row, "id", "")) for row in
               (*on_item.rows, *during.rows)}
        if verdict is not None and not verdict.admissible and verdict.reveal_event_id:
            ids.add(str(verdict.reveal_event_id))
        if on_item.any_shown or during.reaches(AUTO_PRIME_REVEAL_THRESHOLD) or (
                verdict is not None and not verdict.admissible):
            out["why"] = ANSWER_SHOWN_SINCE
        elif checks:
            out["why"] = RETAUGHT_SINCE
        out.update(reveal_ids=frozenset(ids - {""}), check_ids=frozenset(checks))
        return out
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
    vault's tag from mvp-0.80; None on replay, which reads the recorded attempt (``primed``) instead. It reads the
    verdicts at or below the draft's watermark, the one the attempt records."""

    from learnloop.algorithm_versions import delayed_generated_on
    from learnloop.attempts.reveal_decisions import decision_knowledge

    if attempt.replace_existing or not delayed_generated_on(vault.config.algorithms.algorithm_version):
        return None
    return answer_exposure(repository, attempt.draft.practice_item_id, at=utc_now_iso(clock),
                           submission=(attempt.draft.submission_id, attempt.draft.learner_answer_md),
                           knowledge=decision_knowledge(repository, attempt.draft))


def primed_if_exposed(vault: Any, repository: Any, attempt: Any, *,
                      clock: Clock | None = None) -> tuple[Any, dict[str, Any] | None]:
    """The attempt to apply (recorded ``primed`` when its check was exposed since its commitment) and the exposure
    found (:func:`for_live_answer`), for :func:`record` once the attempt is written."""

    exposure = for_live_answer(vault, repository, attempt, clock=clock)
    if exposure is not None and not attempt.draft.primed:
        attempt = replace(attempt, draft=replace(attempt.draft, primed=True))
    return attempt, exposure


def record(vault: Any, repository: Any, exposure: dict[str, Any], attempt_id: str, *,
           clock: Clock | None = None) -> bool:
    return record_answer_exposure(repository, exposure, attempt_id=attempt_id,
                                  algorithm_version=vault.config.algorithms.algorithm_version, clock=clock)


__all__ = ["ANSWER_SHOWN_SINCE", "RETAUGHT_SINCE", "answer_exposure", "answer_provenance", "for_live_answer", "primed_if_exposed",
           "record", "record_answer_exposure", "topic_exposure"]
