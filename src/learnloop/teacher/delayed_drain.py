"""Every lesson step's admission first screens and publishes the vault's due generated delayed checks.

A generated check a partial receipt committed is published only while its lesson's latest turn is the turn of its
latest passing screen (``scheduling.lesson_delayed_serve``). A lesson the learner keeps working in moves that turn
again and again, so a check left to the serving build and the screen job could wait behind it indefinitely. Under a
step's exclusive lock no lesson's journal can move, so every exclusive admission (any lesson, any process), after its
item inventory and before its step's first write, attempts each due generated check on the vault whose question is
written: ``ready``, or written and waiting for its screen at serve. Checks whose question is still being written are
left to their job: there is nothing to screen.

Each check is attempted once per drain, isolated from the others, with one of three outcomes:

* **published**: screened if it needs one (written and never screened, or screened before its lesson's latest turn),
  passed, claimed, its file written (the vault lock, then the database), and added to the step's item snapshot;
* **rejected by its screen**: recorded ``exposed`` (or ``missing`` for a closed lesson's check, as its close's screen
  records), a screening verdict;
* **operational failure** (its content or learning object unreadable for the moment, a file write that raises):
  nothing is recorded as a verdict, the check stays in its durable state (ready, due and unpublished, or claimed and
  unfiled), which is its retry for every later drain and serving build; the failure is logged by the check's id and
  the failure's kind, and the admission goes on.

A check claimed whose file a crash lost is repaired by the next drain (the publisher repairs a served check's missing
file from its seal), before any later turn.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from learnloop.clock import Clock, utc_now_iso

LOG = logging.getLogger(__name__)

PUBLISHED = "published"
REJECTED = "rejected"


@dataclass
class DrainOutcome:
    """What one drain did, by check item id."""

    published: list[str] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)
    #: ``(item id, failure kind)`` of each check left as it was by an operational failure.
    failed: list[tuple[str, str]] = field(default_factory=list)


def drain_due(vault: Any, repository: Any, *, clock: Clock | None = None) -> DrainOutcome:
    """The drain (module docstring), on ``vault``: the step's own item snapshot, refreshed at its admission; each
    publication is added to it. The caller holds the lesson lock exclusively."""

    from learnloop.db.stores import lesson_delayed_sealed as sealed
    from learnloop.db.stores import lessons as lesson_store
    from learnloop.scheduling import lesson_delayed as LD

    outcome = DrainOutcome()
    with repository.connection() as connection:
        if not sealed.any_sealed(connection):
            return outcome
        at_serve = lesson_store.partial_retention_dues(connection)
    now = utc_now_iso(clock)
    for check in LD.checks(repository).values():
        if check.source != LD.GENERATED or not check.item_id:
            continue
        try:
            result = _attempt(vault, repository, check, at_serve=(check.lesson_id, check.node_id) in at_serve,
                              now=now, clock=clock)
        except Exception as failure:  # noqa: BLE001 - one check never stops the admission or the others
            # Its id and the failure's kind only: a failure's message may quote the sealed question.
            LOG.warning("lesson delayed check %s not drained at a step's admission: %s", check.item_id,
                        type(failure).__name__)
            outcome.failed.append((str(check.item_id), type(failure).__name__))
            continue
        if result == PUBLISHED:
            outcome.published.append(str(check.item_id))
        elif result == REJECTED:
            outcome.rejected.append(str(check.item_id))
    return outcome


def _attempt(vault: Any, repository: Any, check: Any, *, at_serve: bool, now: str, clock: Clock | None) -> str | None:
    from learnloop.db.stores import lessons as lesson_store
    from learnloop.scheduling import lesson_delayed as LD
    from learnloop.scheduling import lesson_delayed_serve as SERVE
    from learnloop.teacher import inventory as IV

    state = check.recorded_state()[0]
    if state == LD.BEING_WRITTEN:
        # Written and waiting for its screen at serve (a partial receipt's check on or after its date, or a closed
        # lesson's check no screen could decide); a question not written yet has no item id and never reaches here.
        verdict = screen_due_now(vault, repository, check, clock=clock)
        if verdict is None or verdict == LD.BEING_WRITTEN:
            return None  # not due yet, or its content could not be compared now: tried again by the next drain
        if verdict != LD.READY:
            return REJECTED
        check = _current(repository, check)
    elif state == LD.READY and at_serve and LD.SERVED not in check.events:
        with repository.connection() as connection:
            screened = lesson_store.latest_passing_screen(connection, check.lesson_id, check.node_id)
            latest = connection.execute("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?",
                                        (check.lesson_id,)).fetchone()[0]
        if screened is None or int(latest or 0) != screened:
            # Its lesson showed something after its latest passing screen: screened again now, at the latest turn.
            verdict = screen_due_now(vault, repository, check, clock=clock)
            if verdict is None:
                return None
            if verdict != LD.READY:
                return REJECTED
            check = _current(repository, check)
    elif state != LD.READY:
        return None
    if check is None or (LD.SERVED not in check.events and not LD.due_now(check, now)):
        return None
    if not SERVE.publish_check(vault, repository, check, now=now, clock=clock, at_serve=at_serve):
        current = _current(repository, check)
        exposed = current is not None and LD.EXPOSED in current.events and LD.EXPOSED not in check.events
        return REJECTED if exposed else None
    item = vault.practice_items.get(str(check.item_id))
    if item is not None:
        IV.add_item(vault, item)
    return PUBLISHED


def screen_due_now(items: Any, repository: Any, check: Any, *, clock: Clock | None) -> str | None:
    """A written generated check whose screen is due, screened now against ``items`` (the caller's item view, read
    before this call): a partial receipt's check against its lesson's journal as it stands, on or after its date (one
    write transaction, recorded with the turn it read); a closed lesson's check that no screen could decide, against
    what its close kept. Returns the check's state after it, or None when no screen applies (not written, not due, or
    already decided). The worker's screen job and a lesson step's admission drain both screen through here."""

    from learnloop.teacher import delayed_generated as DG
    from learnloop.teacher.displays import screen_exposure

    partial = DG.partial_commitment(repository, check.lesson_id, check.node_id)
    if partial is not None:
        due = str(partial.get("due") or "")
        if not due or due[:10] > utc_now_iso(clock)[:10]:
            return None
        with repository.atomic():
            exposure, turn = screen_exposure(items, repository, check.lesson_id)
            return DG.screen_at_serve(items, repository, check, exposure=exposure, turn=turn, due=due,
                                      dated_by=partial.get("dated_by"), clock=clock)
    if DG.deferred_commitment(repository, check.lesson_id, check.node_id) is None:
        return None
    receipt, entry = DG.closed_entry(repository, check.lesson_id, check.node_id)
    if entry is None:
        return None
    return DG.screen_and_commit(items, repository, check, exposure=DG.closed_exposure(items, receipt),
                                due=str(entry.get("due") or ""), dated_by=entry.get("dated_by"), clock=clock)


def _current(repository: Any, check: Any) -> Any:
    from learnloop.scheduling import lesson_delayed as LD

    return LD.checks(repository, check.lesson_id).get((check.lesson_id, check.node_id, check.purpose))


__all__ = ["DrainOutcome", "PUBLISHED", "REJECTED", "drain_due", "screen_due_now"]
