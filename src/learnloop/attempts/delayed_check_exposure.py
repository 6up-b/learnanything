"""Whether a lesson's generated delayed check can still be taken cold.

The one exposure rule, read by the serving doors (``scheduling.lesson_delayed``) and by the answer's own transaction
(``attempts.attempts.apply_attempt``): a check's topic counts as shown once an answer was shown on its item or its
learning object since its commitment (the reveal ledger's topic-wide check), or another lesson checked its learning
object since then (re-teaching). The window opens at the commitment, not at ``ready``: while the question is still
being written another lesson may re-teach the LO. The committing lesson's own checks are not counted: what that
lesson displayed is the screen's to judge (``teacher.delayed_generated.screen``).

It sits in the attempts package, below the serving doors, because an answer must be classified where it is written.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from learnloop.attempts.reveal_ledger import production_admissibility, production_reveal_ids, production_reveal_rows
from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import lessons as store

ANSWER_SHOWN_SINCE = "answer_shown_since"
RETAUGHT_SINCE = "retaught_since"


def topic_exposure(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str,
                   now: str, submission: tuple[str | None, str | None] | None = None,
                   knowledge: Any = None, observed: dict[str, Any] | None = None) -> str | None:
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
    record states exactly what decided it; a serving door passes none and reads every verdict known now.

    ``observed``, when given, is filled with what this very decision read (:func:`_note_branch`): each branch it
    evaluated, in order, whether it held and the rows it counted, so the record of an end names the evidence that
    decided it rather than a later reading. The rule and its answer are the same either way; the after-close read
    then takes its clock once, here, and names that instant. A writer about to end the check also sets
    :data:`READ_LATER` in it: once a branch decides, the branches the rule did not need are read too, in this call and
    at the same instant (:func:`_read_later`), for the record only. Nothing more is read without that, and never on a
    check the rule leaves cold."""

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
    lesson_basis = f"lesson:{lesson_id}"
    after_close = closed is not None and closed < now
    if observed is not None:
        observed.update(at=now, since=since, lesson_end=lesson_end, branches=[])

    def read_topic() -> Any:
        return read_answer_shown(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                                 since=since, until=lesson_end,
                                 rule=lambda row: (row.get("basis") or "") != lesson_basis and not own(row),
                                 knowledge=knowledge)

    def read_after_close(read_at: str) -> list[Any]:
        # The same read as the admissibility verdict, with its rows: admissible exactly when it finds none (a failed
        # lookup finds none and admits, as the verdict does).
        return production_reveal_rows(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                                      produced_at=now, since=max(str(closed), since), exempt=own,
                                      knowledge=knowledge, read_at=read_at)

    def decided(reason: str) -> str:
        if observed is not None and observed.get(READ_LATER):
            _read_later(observed, read_topic=read_topic, read_after_close=read_after_close,
                        after_close=after_close, retaught=lambda connection: _note_retaught(
                            observed, connection, learning_object_id=learning_object_id, lesson_id=lesson_id,
                            since=since, now=now, into="later"), repository=repository)
        return reason

    on_item = read_answer_shown(repository, practice_item_id=item_id, since=since, until=now,
                                rule=lambda row: not own(row), knowledge=knowledge)
    _note_branch(observed, "own_item", on_item.any_shown, on_item.rows, verdicts=on_item.verdict_ids)
    if on_item.any_shown:
        return decided(ANSWER_SHOWN_SINCE)
    during = read_topic()
    _note_branch(observed, "topic", during.reaches(AUTO_PRIME_REVEAL_THRESHOLD), during.rows, total=during.total,
                 verdicts=during.verdict_ids)
    if during.reaches(AUTO_PRIME_REVEAL_THRESHOLD):
        return decided(ANSWER_SHOWN_SINCE)
    if after_close:
        if observed is None:
            admissible = production_admissibility(
                repository, practice_item_id=item_id, learning_object_id=learning_object_id, produced_at=now,
                since=max(str(closed), since), exempt=own, knowledge=knowledge).admissible
        else:
            # At the live clock read once here and kept with the rows, so the record names the instant it used.
            read_at = utc_now_iso()
            counted = read_after_close(read_at)
            admissible = not counted
            observed["after_close_read_at"] = read_at
            _note_branch(observed, "after_close", not admissible, counted)
        if not admissible:
            return decided(ANSWER_SHOWN_SINCE)
    with repository.connection() as connection:
        retaught = connection.execute(
            "SELECT 1 FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
            "AND created_at <= ? LIMIT 1",
            (learning_object_id, lesson_id, since, now)).fetchone()
        if observed is not None and retaught:
            _note_retaught(observed, connection, learning_object_id=learning_object_id, lesson_id=lesson_id,
                           since=since, now=now)
            if observed.get(READ_LATER):
                # Re-teaching is the rule's last branch: nothing comes after it to read.
                observed.update(later=[], later_failed=[])
    return RETAUGHT_SINCE if retaught else None


#: Set in ``observed`` by a writer about to end the check: after the deciding branch, read the branches the rule did
#: not need (:func:`_read_later`), so its record can say whether the deciding cause decided alone.
READ_LATER = "read_later"


def _read_later(observed: dict[str, Any], *, read_topic: Any, read_after_close: Any, after_close: bool,
                retaught: Any, repository: Any) -> None:
    """The branches after the deciding one, read the way the rule reads them, at the decision's instant, into
    ``observed["later"]``: whether each held and what it counted (a record keeps ids up to its cap and their count).
    Only a writer that ends the check asks; a branch whose read fails is marked and the rest go on, so the decision and
    the end never wait on it (the record then says the deciding cause's sole part is unknown)."""

    from learnloop.serve_eligibility import AUTO_PRIME_REVEAL_THRESHOLD

    read = [branch["name"] for branch in observed["branches"]]
    observed["later"] = []
    observed["later_failed"] = []
    if "topic" not in read:
        try:
            during = read_topic()
            _note_branch(observed, "topic", during.reaches(AUTO_PRIME_REVEAL_THRESHOLD), during.rows,
                         total=during.total, verdicts=during.verdict_ids, into="later")
        except Exception:  # noqa: BLE001 - a record's later read never fails the end
            observed["later_failed"].append("topic")
    if after_close and "after_close" not in read:
        try:
            read_at = observed.get("after_close_read_at") or utc_now_iso()
            counted = read_after_close(read_at)
            observed["after_close_read_at"] = read_at
            _note_branch(observed, "after_close", bool(counted), counted, into="later")
        except Exception:  # noqa: BLE001 - a record's later read never fails the end
            observed["later_failed"].append("after_close")
    if "retaught" not in read:
        try:
            with repository.connection() as connection:
                retaught(connection)
        except Exception:  # noqa: BLE001 - a record's later read never fails the end
            observed["later_failed"].append("retaught")


def _note_branch(observed: dict[str, Any] | None, name: str, holds: bool, rows: Any, *, total: float | None = None,
                 verdicts: Any = (), into: str = "branches") -> None:
    """One branch as the decision read it: whether it held, and each counted row's id and kind (the kinds name its
    cause for the record without a second read). Nothing when no record is asked for."""

    if observed is None:
        return
    counted = []
    for row in rows:
        if isinstance(row, str):
            counted.append((row, None, None))
        else:
            get = row.get if isinstance(row, dict) else (lambda key, _row=row: getattr(_row, key, None))
            counted.append((str(get("id") or ""), get("source_kind"), get("basis")))
    observed[into].append({"name": name, "holds": bool(holds), "rows": counted, "total": total,
                           "verdicts": tuple(str(value) for value in verdicts or ())})


def _note_retaught(observed: dict[str, Any], connection: Any, *, learning_object_id: str, lesson_id: str, since: str,
                   now: str, into: str = "branches") -> None:
    """The re-teaching branch for the record: the other lessons' checks it found, at most as many as a record keeps,
    and how many there were (the decision itself reads only whether one exists)."""

    from learnloop import provenance

    window = (learning_object_id, lesson_id, since, now)
    checks = [str(found[0]) for found in connection.execute(
        "SELECT id FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
        f"AND created_at <= ? ORDER BY created_at, id LIMIT {int(provenance.MAX_ALTERNATIVES)}", window)]
    found = connection.execute(
        "SELECT COUNT(*) FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
        "AND created_at <= ?", window).fetchone()
    count = int(found[0]) if found else len(checks)
    observed[into].append({"name": "retaught", "holds": count > 0, "rows": [(check, None, None) for check in checks],
                           "count": count, "total": None, "verdicts": ()})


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
                      knowledge: Any = None) -> dict[str, Any] | None:
    """:func:`answer_exposure`'s question with its provenance, for the record of a cold submission: the ready generated
    check on the item (None when there is none), whether its topic counts as shown at ``at`` (``why``: the same rule,
    the same reads, the same precedence), and what the rule counted, by identity: ``reveal_ids``, the reveal rows on
    the item or its learning object it counted (the verdict stand-ins too), and ``check_ids``, another lesson's checks
    on the learning object since the commitment (re-teaching). A recorded ``exposed`` is terminal: it decides ``why``
    and is named by its event in ``check_ids``, and the rows that caused it are read as the rule read them when it was
    recorded. Every read is made, whatever decides first, so two readings can be compared row by row."""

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
        recorded = events.get("exposed")
        if recorded is not None:
            # What the rule counted when the exposure was recorded: its causes, beside the terminal event itself.
            at = min(at, str(recorded.get("created_at") or at))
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
        closed_ids = (production_reveal_ids(repository, practice_item_id=item_id,
                                            learning_object_id=learning_object_id, produced_at=at,
                                            since=max(closed, since), exempt=own, knowledge=knowledge)
                      if closed is not None and closed < at else ())
        ids = {str(row.get("id") if isinstance(row, dict) else getattr(row, "id", "")) for row in
               (*on_item.rows, *during.rows)}
        ids.update(closed_ids)
        if recorded is not None:
            out["why"] = str(recorded.get("reason") or ANSWER_SHOWN_SINCE)
            checks = [*checks, f"exposed:{recorded.get('id')}"]
        elif on_item.any_shown or during.reaches(AUTO_PRIME_REVEAL_THRESHOLD) or closed_ids:
            out["why"] = ANSWER_SHOWN_SINCE
        elif checks:
            out["why"] = RETAUGHT_SINCE
        out.update(reveal_ids=frozenset(ids - {""}), check_ids=frozenset(checks))
        return out
    return None


@dataclass(frozen=True)
class Branch:
    """One branch of the exposure rule as read: whether it holds, what it counted (reveal rows, or for re-teaching
    another lesson's checks) and, for the topic sum, its total."""

    holds: bool
    ids: tuple[str, ...] = ()
    total: float | None = None


@dataclass(frozen=True)
class ExposureReading:
    """Every branch of :func:`topic_exposure`'s rule read at once, each with what it counted, in the rule's order: a
    row on the check's own item; the topic's rows summed against the threshold (the committing lesson's own displays
    left out while it was open); after the lesson's close, the ledger's admissibility; another lesson checking the
    topic. Every branch is read whichever holds first, so two readings can be compared branch by branch."""

    own_item: Branch
    topic: Branch
    after_close: Branch
    retaught: Branch
    #: The reveal verdicts the reads applied (in scope and window).
    verdict_ids: tuple[str, ...]
    at: str
    since: str
    lesson_end: str

    @property
    def reason(self) -> str | None:
        """The rule's answer: the first branch that holds (``topic_exposure``'s reason on the same reads)."""

        if self.own_item.holds or self.topic.holds or self.after_close.holds:
            return ANSWER_SHOWN_SINCE
        return RETAUGHT_SINCE if self.retaught.holds else None

    @property
    def holding(self) -> tuple[str, ...]:
        names = ("own_item", "topic", "after_close", "retaught")
        return tuple(name for name in names if getattr(self, name).holds)


def exposure_reading(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str, now: str,
                     submission: tuple[str | None, str | None] | None = None, knowledge: Any = None,
                     leave_out: frozenset[str] = frozenset(),
                     leave_out_checks: frozenset[str] = frozenset()) -> ExposureReading:
    """:func:`topic_exposure`'s rule as an :class:`ExposureReading`, reading only (it writes nothing and never reads
    the check's recorded events). ``leave_out`` names reveal rows and ``leave_out_checks`` other lessons' checks
    removed from every branch: with them, the reading asks whether those rows decided the exposure (left empty, it is
    the rule itself)."""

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

    def left_out(row: Any) -> bool:
        return str(row.get("id") or "") in leave_out

    def ids(rows: Any) -> tuple[str, ...]:
        return tuple(value for row in rows if (value := str(row.get("id") if isinstance(row, dict)
                                                             else getattr(row, "id", "") or "")))

    with repository.connection() as connection:
        row = connection.execute("SELECT closed_at FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
        checks = [str(found[0]) for found in connection.execute(
            "SELECT id FROM lesson_checks WHERE learning_object_id = ? AND lesson_id != ? AND created_at > ? "
            "AND created_at <= ? ORDER BY created_at, id", (learning_object_id, lesson_id, since, now))]
    closed = str(row[0]) if row and row[0] else None
    lesson_end = min(closed, now) if closed else now
    on_item = read_answer_shown(repository, practice_item_id=item_id, since=since, until=now,
                                rule=lambda row: not own(row) and not left_out(row), knowledge=knowledge)
    lesson_basis = f"lesson:{lesson_id}"
    during = read_answer_shown(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                               since=since, until=lesson_end,
                               rule=lambda row: (row.get("basis") or "") != lesson_basis and not own(row)
                               and not left_out(row), knowledge=knowledge)
    after = Branch(holds=False)
    after_verdicts: tuple[str, ...] = ()
    if closed is not None and closed < now:
        after_since = max(closed, since)
        # Read once, strictly: a failed lookup must not look like "nothing exposed after the close" (the ledger's
        # admissibility admits on failure, which would make a removal look decisive). The reader's own clock is the
        # instant asked about, so the same reading gives the same rows however long after it is taken.
        counted = production_reveal_ids(
            repository, practice_item_id=item_id, learning_object_id=learning_object_id, produced_at=now,
            since=after_since, exempt=lambda row: own(row) or left_out(row), knowledge=knowledge, strict=True,
            read_at=now)
        after = Branch(holds=bool(counted), ids=counted)
        after_verdicts = _verdicts_applied(repository, item_id=item_id, learning_object_id=learning_object_id,
                                           since=after_since, until=now, counted=counted, knowledge=knowledge)
    kept_checks = tuple(check for check in checks if check not in leave_out_checks)
    return ExposureReading(
        own_item=Branch(holds=on_item.any_shown, ids=ids(on_item.rows)),
        topic=Branch(holds=during.reaches(AUTO_PRIME_REVEAL_THRESHOLD), ids=ids(during.rows), total=during.total),
        after_close=after, retaught=Branch(holds=bool(kept_checks), ids=kept_checks),
        verdict_ids=tuple(dict.fromkeys((*on_item.verdict_ids, *during.verdict_ids, *after_verdicts))),
        at=now, since=since, lesson_end=lesson_end)


def _verdicts_applied(repository: Any, *, item_id: str, learning_object_id: str, since: str, until: str,
                      counted: tuple[str, ...], knowledge: Any) -> tuple[str, ...]:
    """The verdicts the after-close read applied: those it counted (a verdict standing in for its display) and every
    other admitted verdict on a display in its window, as the ledger reads report theirs."""

    from learnloop.serve_eligibility import repository_knowledge, verdict_rows

    known = knowledge if knowledge is not None else repository_knowledge(repository)
    rows = verdict_rows(repository, practice_item_id=item_id, learning_object_id=learning_object_id, knowledge=known)
    in_window = {str(row["id"]) for row in rows if since < str(row.get("created_at") or "") <= until}
    return tuple(str(row["id"]) for row in rows if str(row["id"]) in in_window or str(row["id"]) in counted)


def answer_lesson_priming(repository: Any, item_id: str, *, at: str,
                          submission: tuple[str | None, str | None] | None = None,
                          knowledge: Any = None) -> Any:
    """For an answer whose own reads found its generated check exposed at ``at`` (the instant the decision read):
    whether lesson replies the learner had not opened then decided that, as a ``lesson_priming.PrimingFact``; None
    when the reading finds no exposure.

    The rule is read again (:func:`exposure_reading`) without the lesson rows the branches counted that were not
    opened, and without the other lessons' checks it counted that were saved after their lesson was last opened. It
    never reads the check's recorded events: an ``exposed`` recorded earlier (by a door, the worker or the serve) ended
    the check for causes that event does not store, so such an answer is ``unknown``, and :func:`answer_provenance`'s
    terminal branch is never taken here. Nothing is written. A read that fails raises (the caller records ``unknown``).

    Removing only rows keeps the rest of the rule fixed, so ``decided`` is sound whatever else counted. When the check
    stays exposed without the unopened rows but a lesson that does not record its screen's intervals has a row or a
    check in a branch that holds, those might have been unopened too: ``unknown``."""

    from learnloop.db import lesson_replies as LR
    from learnloop.attempts import lesson_priming as LP
    from learnloop.serve_eligibility import repository_knowledge, verdict_rows

    with repository.connection() as connection:
        rows = store.delayed_events(connection, item_id=item_id)
    by_check: dict[tuple[str, str, str], dict[str, dict[str, Any]]] = {}
    for row in rows:
        by_check.setdefault((str(row["lesson_id"]), str(row["node_id"]), str(row["purpose"])), {})[
            str(row["event"])] = row
    for (lesson_id, _node_id, _purpose), events in by_check.items():
        ready = events.get("ready")
        if ready is None or ready.get("item_id") != item_id or ready.get("source") != "generated":
            continue
        if events.get("exposed") is not None:
            return LP.UNKNOWN_FACT
        learning_object_id = str(ready["learning_object_id"])
        since = str((events.get("committed") or ready)["created_at"])
        common = {"item_id": item_id, "learning_object_id": learning_object_id, "lesson_id": lesson_id,
                  "since": since, "now": at, "submission": submission, "knowledge": knowledge}
        reading = exposure_reading(repository, **common)
        if reading.reason is None:
            return None
        branches = (reading.own_item, reading.topic, reading.after_close)
        counted = {row_id for branch in branches for row_id in branch.ids}
        holding = {row_id for branch in branches if branch.holds for row_id in branch.ids}
        # Only the rows a branch counted: a display the rule exempts (the committing lesson's own, while it was open)
        # is no candidate.
        candidates = [row for row in [
            *repository.reveal_events_for_target(practice_item_id=item_id, learning_object_id=learning_object_id),
            *verdict_rows(repository, practice_item_id=item_id, learning_object_id=learning_object_id,
                          knowledge=knowledge if knowledge is not None else repository_knowledge(repository))]
            if str(row.get("id") or "") in counted and LR.lesson_of(row.get("basis")) is not None]
        with repository.connection() as connection:
            checks = _checks(connection, reading.retaught.ids)
            openings = LR.opening(connection, {*LP.lessons_in(candidates), *(lesson for _, lesson, _ in checks)}, at)
        found = LP.unopened_rows(candidates, openings, at)
        unopened_checks = {(check, lesson) for check, lesson, created_at in checks
                           if openings.get(lesson, LR.NOT_JUDGED).unopened(created_at, at)}
        if (found.ids or unopened_checks) and exposure_reading(
                repository, **common, leave_out=found.ids,
                leave_out_checks=frozenset(check for check, _ in unopened_checks)).reason is None:
            lessons = {LR.lesson_of(row.get("basis")) for row in candidates
                       if str(row.get("id") or "") in found.ids and str(row.get("id") or "") in holding}
            if reading.retaught.holds:
                lessons |= {lesson for _, lesson in unopened_checks}
            return LP.PrimingFact(LP.DECIDED, tuple(sorted(lesson for lesson in lessons if lesson)))
        unjudged = any(not openings.get(LR.lesson_of(row.get("basis")) or "", LR.NOT_JUDGED).judged
                       for row in candidates if str(row.get("id") or "") in holding) or (
            reading.retaught.holds and any(not openings.get(lesson, LR.NOT_JUDGED).judged for _, lesson, _ in checks))
        return LP.UNKNOWN_FACT if unjudged else LP.PrimingFact(LP.NOT_DECIDED)
    return None


def _checks(connection: Any, check_ids: Any) -> list[tuple[str, str, str]]:
    """``(id, lesson_id, created_at)`` of the lesson checks named."""

    wanted = sorted({str(check) for check in check_ids})
    out: list[tuple[str, str, str]] = []
    for start in range(0, len(wanted), 500):
        chunk = wanted[start:start + 500]
        out += [(str(row[0]), str(row[1]), str(row[2])) for row in connection.execute(
            f"SELECT id, lesson_id, created_at FROM lesson_checks WHERE id IN ({','.join('?' * len(chunk))})", chunk)]
    return out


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


def for_live_answer(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None = None,
                    observed: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """``apply_attempt``'s question for a live answer (its ``ApplyAttemptInput``): :func:`answer_exposure` at the
    vault's tag from mvp-0.80; None on replay, which reads the recorded attempt (``primed``) instead. It reads the
    verdicts at or below the draft's watermark, the one the attempt records."""

    from learnloop.algorithm_versions import delayed_generated_on
    from learnloop.attempts.reveal_decisions import decision_knowledge

    if attempt.replace_existing or not delayed_generated_on(vault.config.algorithms.algorithm_version):
        return None
    at = utc_now_iso(clock)
    if observed is not None:
        # The instant the decision read, for a record of what decided it (never a second clock read).
        observed["at"] = at
    return answer_exposure(repository, attempt.draft.practice_item_id, at=at,
                           submission=(attempt.draft.submission_id, attempt.draft.learner_answer_md),
                           knowledge=decision_knowledge(repository, attempt.draft))


def primed_if_exposed(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None = None,
                      observed: dict[str, Any] | None = None) -> tuple[Any, dict[str, Any] | None]:
    """The attempt to apply (recorded ``primed`` when its check was exposed since its commitment) and the exposure
    found (:func:`for_live_answer`), for :func:`record` once the attempt is written. ``observed``: filled with the
    instant the exposure was read (``at``)."""

    exposure = for_live_answer(vault, repository, attempt, clock=clock, observed=observed)
    if exposure is not None and not attempt.draft.primed:
        attempt = replace(attempt, draft=replace(attempt.draft, primed=True))
    return attempt, exposure


def primed_and_recorded(vault: Any, repository: Any, attempt: Any, *,
                        clock: Clock | None = None) -> tuple[Any, dict[str, Any] | None]:
    """:func:`primed_if_exposed`, and where that exposure primed an answer the learner did not prime themselves, whether
    lesson replies the learner had not opened decided it (on the draft's ``lesson_reply_record``), evaluated at the
    instant the exposure was read and in the same transaction. A priming the learner chose is never a lesson's; a fact
    that cannot be evaluated is ``unknown`` and never fails the answer. The decision itself is unchanged."""

    from learnloop.attempts import lesson_priming as LP
    from learnloop.attempts.reveal_decisions import decision_knowledge

    chosen = attempt.draft.primed and attempt.draft.auto_primed_reveal_total is None
    observed: dict[str, Any] = {}
    attempt, exposure = primed_if_exposed(vault, repository, attempt, clock=clock, observed=observed)
    if exposure is None or chosen or not observed.get("at"):
        return attempt, exposure
    draft, at = attempt.draft, str(observed["at"])
    fact = LP.evaluate_quietly(
        lambda: answer_lesson_priming(
            repository, draft.practice_item_id, at=at, submission=(draft.submission_id, draft.learner_answer_md),
            knowledge=decision_knowledge(repository, draft)) or LP.UNKNOWN_FACT,
        what=draft.practice_item_id)
    record = LP.with_delayed(draft.lesson_reply_record, fact)
    return replace(attempt, draft=replace(draft, lesson_reply_record=record)), exposure


def record(vault: Any, repository: Any, exposure: dict[str, Any], attempt_id: str, *,
           clock: Clock | None = None) -> bool:
    return record_answer_exposure(repository, exposure, attempt_id=attempt_id,
                                  algorithm_version=vault.config.algorithms.algorithm_version, clock=clock)


__all__ = ["ANSWER_SHOWN_SINCE", "RETAUGHT_SINCE", "Branch", "ExposureReading", "answer_exposure",
           "READ_LATER", "answer_lesson_priming", "answer_provenance", "exposure_reading", "for_live_answer", "primed_and_recorded", "primed_if_exposed", "record", "record_answer_exposure", "topic_exposure"]
