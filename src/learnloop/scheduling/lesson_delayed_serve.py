"""A lesson's generated delayed check, served: its sealed question becomes an ordinary item.

Until its check is served, a generated question lives only in the sealed store (``db.stores.lesson_delayed_sealed``):
no practice item, file or state row holds it, so no door has to remember to refuse it. On or after its date, the
first serving build of Today (``scheduler.serve_due_queue``, the build that puts the day's checks in front of the
learner) publishes it here, the sealed store's third reader: the generated probes' single-use identity and its parking
family link in the transaction that records the check ``served``, then the item's file and its inactive state row
(``followup_serve.publish``, the mint's order). From then the existing rules for a served, unanswered cold item
apply (``followup_serve.delayed_access``, the item door's own-check rule, the burn at first open).

Each step reads the check again under the database's write lock: the claim reads its lifecycle and its exposure in
the transaction that records ``served`` (a worker that recorded it exposed after this build first read it wins), and
the file step reads them again before it writes (a ``served`` check whose file a crash lost is repaired from its
seal, the same bytes, only while it is still ready and unanswered). A check exposed since its commitment is recorded
``exposed`` and never published. A sealed question the vault can no longer hold (its learning object or subject gone)
is recorded ``missing`` with :data:`~learnloop.scheduling.lesson_delayed.CONTENT_GONE` only when a settled reading of
the vault, made holding the vault lock, agrees; a file that could not be read for a moment leaves the check as it was
(served or not) for the next build. The vault lock is always taken before the database's write lock. One check's
failure is logged by its id and kind and never stops the build.

**Open lessons: a check a partial receipt committed is screened when it is served,** by its job, each screen
recorded with the lesson turn it read (``teacher.delayed_generated.screen_at_serve``). Its lesson may still be going
on. This build is its only publisher: it claims such a check only while it is ready and its lesson's latest turn
(``lesson_turns``) is the turn of its latest passing screen (``lesson_delayed_screens``); otherwise, and whenever such a
check is due with its question written and not screened, it serves nothing of it and queues the check's job to screen
it again (one pending run per check). A claim records that turn, and a claimed check whose file is still to be written
is published only while the turn has not moved; after a move it is recorded ``exposed`` and never published
(:data:`SHOWN_BEFORE_PUBLICATION`). From publication on, its item exists and the lesson's displays are accounted against
it as against any item (``teacher.service._record_reveals``).
"""

from __future__ import annotations

import logging
from typing import Any

from learnloop.attempts import check_end_records as CE
from learnloop.clock import Clock, utc_now_iso
from learnloop.content.sources.exam_material import SNAPSHOT_UNSETTLED
from learnloop.scheduling import lesson_delayed as LD
from learnloop.vault_lock import vault_mutation_lock

LOG = logging.getLogger(__name__)
#: Why a claimed check whose file was not written yet is never published: its lesson went on after its screen.
SHOWN_BEFORE_PUBLICATION = "lesson_went_on_before_publication"
#: The vault lock's purpose while a check's file is published (or its absence confirmed).
PUBLISH_PURPOSE = "lesson_delayed_publish"


def publish_due(vault: Any, repository: Any, *, session_id: str | None = None,
                clock: Clock | None = None) -> list[str]:
    """Publish every ready generated check due now and not exposed (and repair a served one's missing file); the
    vault snapshot gains each item. Returns the published ids."""

    from learnloop.db.stores import lesson_delayed_sealed as sealed

    from learnloop.db.stores import lessons as lesson_store

    with repository.connection() as connection:
        if not sealed.any_sealed(connection):
            return []
        at_serve = lesson_store.partial_retention_dues(connection)
    now = utc_now_iso(clock)
    published: list[str] = []
    for check in LD.checks(repository).values():
        if check.source != LD.GENERATED or not check.item_id:
            continue
        due = at_serve.get((check.lesson_id, check.node_id))
        if due is None and check.recorded_state()[0] == LD.BEING_WRITTEN:
            # A closed lesson's written question that no screen could decide: its job screens it again.
            due = _undecided_closed_due(repository, check)
        if due is not None and check.recorded_state()[0] == LD.BEING_WRITTEN:
            # Written, due and not screened: its job screens it now.
            if str(due)[:10] <= now[:10]:
                _screen_again(repository, check, clock=clock)
            continue
        if check.recorded_state()[0] != LD.READY:
            continue
        if LD.SERVED not in check.events and not LD.due_now(check, now):
            continue
        try:
            if _publish(vault, repository, check, now=now, session_id=session_id, clock=clock,
                        at_serve=due is not None):
                published.append(check.item_id)
        except Exception as failure:  # noqa: BLE001 - one check never stops Today
            # Its id and the failure's kind only: a failure's message may quote the sealed question.
            LOG.warning("lesson delayed check %s not published: %s", check.item_id, type(failure).__name__)
    return published


def _undecided_closed_due(repository: Any, check: LD.DelayedCheck) -> str | None:
    """The date of a closed lesson's generated check whose question was written and that no screen decided (its close
    or its job could not compare it: a served probe's item unreadable then), else None. Only for a lesson opened at the
    open-lessons tag; below it such a question is missing at its date."""

    from learnloop.algorithm_versions import open_lessons_on
    from learnloop.db.stores import lessons as lesson_store

    if LD.ADMITTED not in check.events or {LD.READY, LD.MISSING, LD.EXPOSED, LD.SERVED} & set(check.events):
        return None
    with repository.connection() as connection:
        lesson = lesson_store.lesson(connection, check.lesson_id) or {}
        if not lesson.get("closed_at") or not open_lessons_on(lesson.get("algorithm_version")):
            return None
        receipt = lesson_store.receipt(connection, check.lesson_id) or {}
    return next((str(entry["due"]) for entry in receipt.get("delayed_checks") or ()
                 if entry.get("purpose") == "retention" and str(entry.get("node_id")) == check.node_id
                 and entry.get("due")), None)


def _current(repository: Any, check: LD.DelayedCheck) -> LD.DelayedCheck | None:
    return LD.checks(repository, check.lesson_id).get((check.lesson_id, check.node_id, check.purpose))


def _still_ready(repository: Any, check: LD.DelayedCheck | None) -> bool:
    """Ready and not withdrawn (retired, missing or exposed), as the ledgers read now."""

    from learnloop.followup_serve import delayed_access

    if check is None or check.recorded_state()[0] != LD.READY or not check.item_id:
        return False
    return delayed_access.access(repository, check.item_id) != delayed_access.WITHDRAWN


def _write_event(repository: Any, check: LD.DelayedCheck, event: str, *, reason: str | None = None,
                 detail: dict[str, Any], clock: Clock | None) -> bool:
    # The tag the check was made ready under: the writer fence checks the connection's.
    return LD.write_event(repository, algorithm_version=str(check.events[LD.READY]["algorithm_version"]),
                          lesson_id=check.lesson_id, node_id=check.node_id,
                          learning_object_id=check.learning_object_id, event=event, source=LD.GENERATED,
                          item_id=check.item_id, commitment_id=check.commitment_id, due=check.due, reason=reason,
                          detail=detail, clock=clock)


def _latest_turn(repository: Any, lesson_id: str) -> int:
    with repository.connection() as connection:
        row = connection.execute("SELECT MAX(seq) FROM lesson_turns WHERE lesson_id = ?", (lesson_id,)).fetchone()
    return int(row[0] or 0)


def _screened_turn(repository: Any, check: LD.DelayedCheck) -> int | None:
    from learnloop.db.stores import lessons as lesson_store

    with repository.connection() as connection:
        return lesson_store.latest_passing_screen(connection, check.lesson_id, check.node_id)


def _moved_since_claim(repository: Any, check: Any) -> bool:
    """Whether the lesson's latest turn is not the one the claim recorded (its latest passing screen's)."""

    claimed = ((check.events.get(LD.SERVED) or {}).get("detail") or {}).get("screened_at_turn")
    return _latest_turn(repository, check.lesson_id) != claimed


def _record_went_on(repository: Any, check: LD.DelayedCheck) -> None:
    """The record of a claimed check never published because its lesson's journal moved (``attempts.check_end_
    records``): the turn its claim recorded, the lesson's latest turn, and whether a turn the learner is shown came
    after the claim (one indexed query: any turn may move the journal, and only a displayed one is a lesson reply).
    Its instant is the event's. Never raises."""

    from learnloop.db import lesson_replies as LR

    def common() -> dict[str, Any]:
        return {"item_id": check.item_id, "lesson_id": check.lesson_id, "node_id": check.node_id,
                "learning_object_id": check.learning_object_id, "at": None,
                "claimed_turn": ((check.events.get(LD.SERVED) or {}).get("detail") or {}).get("screened_at_turn"),
                "algorithm_version": str(check.events[LD.READY]["algorithm_version"])}

    def build() -> Any:
        facts = common()
        claimed = facts["claimed_turn"]
        displays = sorted(LR.DISPLAY_ACTIONS - {LR.TEACHER_TURN})
        with repository.connection() as connection:
            displayed = connection.execute(
                f"SELECT EXISTS (SELECT 1 FROM lesson_turns WHERE lesson_id = ? AND seq > ? AND (action IN "
                f"({', '.join('?' for _ in displays)}) OR (action = ? AND validation = 'ok')))",
                (check.lesson_id, int(claimed or 0), *displays, LR.TEACHER_TURN)).fetchone()[0]
        return CE.publication_end(**facts, latest_turn=_latest_turn(repository, check.lesson_id),
                                  displayed_after_claim=bool(displayed) if claimed is not None else None)

    LD.write_end(repository, check, LD.EXPOSED, build, lambda error: CE.publication_end(
        **common(), latest_turn=None, displayed_after_claim=None, error=error))


def _screen_again(repository: Any, check: LD.DelayedCheck, *, clock: Clock | None) -> None:
    """The check's job queued to screen it again; a job already queued or running is left as it is."""

    from learnloop.followup_serve import queue

    queue.screen_lesson_delayed_again(repository, check.lesson_id, check.node_id, clock=clock)


def unpublishable(vault: Any, payload: dict[str, Any]) -> str | None:
    """Why the vault cannot hold the sealed item now (the vault writer's own checks, asked of the snapshot), or
    None. A kind, never the validator's message, which may quote the question."""

    from pydantic import ValidationError

    from learnloop.vault.models import PracticeItem

    learning_object = vault.learning_objects.get(str(payload.get("learning_object_id") or ""))
    if learning_object is None:
        return "learning_object_missing"
    subjects = payload.get("subjects") or learning_object.subjects
    if not subjects or subjects[0] not in vault.subjects:
        return "subject_missing"
    try:
        PracticeItem.model_validate(dict(payload))
    except ValidationError:
        return "item_invalid"
    return None


def _publish(vault: Any, repository: Any, check: LD.DelayedCheck, *, now: str, session_id: str | None,
             clock: Clock | None, at_serve: bool = False) -> bool:
    from learnloop.db.stores import lesson_delayed_sealed as sealed
    from learnloop.followup_serve import identity
    from learnloop.followup_serve.publish import register_parked, write_parked_file

    item_id = str(check.item_id)
    with repository.atomic():
        current = _current(repository, check)
        if not _still_ready(repository, current):
            return False
        assert current is not None
        served = LD.SERVED in current.events
        # The turn of its latest passing screen (a check screened when served), else None.
        screened = _screened_turn(repository, current) if at_serve else None
        if served:
            if item_id in vault.practice_items or LD.answer_after(repository, item_id, current.ready_at) is not None:
                return False
            if at_serve and _moved_since_claim(repository, current):
                identity.withdraw(repository, item_id, reason=f"lesson_delayed_{SHOWN_BEFORE_PUBLICATION}", clock=clock)
                if _write_event(repository, current, LD.EXPOSED, reason=SHOWN_BEFORE_PUBLICATION,
                                detail={"at": "serve"}, clock=clock):
                    _record_went_on(repository, current)
                return False
        elif at_serve and (screened is None or _latest_turn(repository, current.lesson_id) != screened):
            # Its lesson showed something after its latest passing screen: screened again before anything.
            _screen_again(repository, current, clock=clock)
            return False
        else:
            # Under the write lock: the decision's own evidence only, never the branches it did not need (the
            # record then says whether the deciding cause decided alone is unknown).
            observed: dict[str, Any] = {}
            why = LD.exposure_since(repository, current, now=now, observed=observed)
            if why is not None:
                if _write_event(repository, current, LD.EXPOSED, reason=why, detail={"at": "serve"}, clock=clock):
                    LD.write_end(repository, current, LD.EXPOSED, lambda: LD.exposure_end(
                        current, observed=observed, why=why, writer=CE.SERVING_BUILD,
                        algorithm_version=str(current.events[LD.READY]["algorithm_version"])))
                return False
        with repository.connection() as connection:
            content = sealed.sealed_content(connection, item_id)
        if content is None:
            return False
        payload = content["payload"]
        problem = unpublishable(vault, payload)
        if problem is None and not served:
            # The event first: a second build racing this one finds it written and publishes nothing twice.
            turn = {"screened_at_turn": screened} if at_serve else {}
            if not _write_event(repository, current, LD.SERVED, detail={"session_id": session_id, **turn}, clock=clock):
                return False
            register_parked(repository, family=content["family"], revision=identity.item_revision(payload),
                            source=identity.LESSON_DELAYED_SOURCE, clock=clock)
    if problem is not None:
        _record_content_gone(vault, repository, check, payload, clock=clock)
        return False
    # The identity is committed before the file exists, so a crash between them leaves a parked question the next
    # build repairs, never a file state sync would activate. The vault lock comes first, then the database's (the
    # codebase's order: a proposal acceptance holds the vault lock while it writes SQLite, so taking them the other
    # way round deadlocks until a timeout). The file is written inside the transaction, after reading the check once
    # more: no exposure or withdrawal recorded since the claim is published over.
    with vault_mutation_lock(vault.root, purpose=PUBLISH_PURPOSE):
        with repository.atomic():
            current = _current(repository, check)
            if not _still_ready(repository, current):
                return False
            if at_serve and _moved_since_claim(repository, current):
                return False  # the next build records it exposed (the claimed branch above)
            item = write_parked_file(vault, repository, payload, clock=clock, from_snapshot=True)
    vault.practice_items[item.id] = item
    return True


def publish_check(vault: Any, repository: Any, check: LD.DelayedCheck, *, now: str, clock: Clock | None,
                  at_serve: bool) -> bool:
    """One ready check published now, as the serving build publishes it (claim, then file; or the file a crash lost,
    repaired from its seal), outside any serving session: a lesson step's admission drain (``teacher.delayed_drain``).
    True when its file was written here."""

    return _publish(vault, repository, check, now=now, session_id=None, clock=clock, at_serve=at_serve)


#: Loader issues that say a vault file could not be read as it stands (an editor mid-save, a sync mid-copy): a
#: snapshot carrying one cannot say that a learning object or subject is gone.
_UNREADABLE_SUFFIXES = (":invalid", ":invalid_frontmatter", ":missing_metadata", ":missing_graph", ":duplicate_id")


def unsettled(vault: Any) -> bool:
    """Whether the snapshot's loader could not read some vault file (or saw the vault change while it read)."""

    return any(issue.code == SNAPSHOT_UNSETTLED or str(issue.code).endswith(_UNREADABLE_SUFFIXES)
               for issue in getattr(vault, "issues", None) or ())


def _record_content_gone(vault: Any, repository: Any, check: LD.DelayedCheck, payload: dict[str, Any], *,
                         clock: Clock | None) -> None:
    """Record the check missing (``content_gone``) only when a settled reading of the vault, made holding the vault
    lock, still cannot hold its question; withdraw its identity if it was served and not answered. A snapshot that
    could not read some file is a moment, not an absence: nothing is recorded, an existing administration is kept,
    and the next build tries again."""

    from learnloop.followup_serve import identity
    from learnloop.vault.loader import load_vault

    with vault_mutation_lock(vault.root, purpose=PUBLISH_PURPOSE):
        fresh = load_vault(vault.root)
        if unsettled(fresh):
            LOG.info("lesson delayed check %s: the vault could not be read whole; tried again later", check.item_id)
            return
        problem = unpublishable(fresh, payload)
        if problem is None:
            return
        with repository.atomic():
            current = _current(repository, check)
            if not _still_ready(repository, current):
                return
            assert current is not None
            if LD.SERVED in current.events:
                if LD.answer_after(repository, str(check.item_id), current.ready_at) is not None:
                    return
                identity.withdraw(repository, str(check.item_id), reason=f"lesson_delayed_{LD.CONTENT_GONE}",
                                  clock=clock)
            _write_event(repository, current, LD.MISSING, reason=LD.CONTENT_GONE,
                         detail={"at": "serve", "problem": problem}, clock=clock)


__all__ = ["publish_check", "publish_due", "unpublishable"]
