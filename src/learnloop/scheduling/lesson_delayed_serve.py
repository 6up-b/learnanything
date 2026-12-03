"""A lesson's generated delayed check, served: its sealed question becomes an ordinary item (teacher TE6, §7.2 step 4).

Until its check is served, a generated question lives only in the sealed store (``db.stores.lesson_delayed_sealed``):
no practice item, file or state row holds it, so no door has to remember to refuse it. On or after its date, the
first serving build of Today (``scheduler.serve_due_queue``, the build that puts the day's checks in front of the
learner) publishes it here, the sealed store's third reader: FG1's single-use identity and its parking family link
in the transaction that records the check ``served``, then the item's file and its inactive state row
(``followup_serve.publish``, the mint's order). From then the existing rules for a served, unanswered cold item
apply (``followup_serve.delayed_access``, the item door's own-check rule, the burn at first open).

Each step reads the check again under the database's write lock: the claim reads its lifecycle and its exposure in
the transaction that records ``served`` (a worker that recorded it exposed after this build first read it wins), and
the file step reads them again before it writes (a ``served`` check whose file a crash lost is repaired from its
seal, the same bytes, only while it is still ready and unanswered). A check exposed since its commitment is recorded
``exposed`` and never published. A sealed question the vault can no longer hold (its learning object or subject gone)
is recorded ``missing`` with :data:`~learnloop.scheduling.lesson_delayed.CONTENT_GONE` before anything is claimed,
and one check's failure is logged by its id and kind and never stops the build.
"""

from __future__ import annotations

import logging
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.scheduling import lesson_delayed as LD

LOG = logging.getLogger(__name__)


def publish_due(vault: Any, repository: Any, *, session_id: str | None = None,
                clock: Clock | None = None) -> list[str]:
    """Publish every ready generated check due now and not exposed (and repair a served one's missing file); the
    vault snapshot gains each item. Returns the published ids."""

    from learnloop.db.stores import lesson_delayed_sealed as sealed

    with repository.connection() as connection:
        if not sealed.any_sealed(connection):
            return []
    now = utc_now_iso(clock)
    published: list[str] = []
    for check in LD.checks(repository).values():
        if check.source != LD.GENERATED or not check.item_id or check.recorded_state()[0] != LD.READY:
            continue
        if LD.SERVED not in check.events and not LD.due_now(check, now):
            continue
        try:
            if _publish(vault, repository, check, now=now, session_id=session_id, clock=clock):
                published.append(check.item_id)
        except Exception as failure:  # noqa: BLE001 - one check never stops Today
            # Its id and the failure's kind only: a failure's message may quote the sealed question.
            LOG.warning("lesson delayed check %s not published: %s", check.item_id, type(failure).__name__)
    return published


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
             clock: Clock | None) -> bool:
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
        if served:
            if item_id in vault.practice_items or LD.answer_after(repository, item_id, current.ready_at) is not None:
                return False
        else:
            why = LD.exposure_since(repository, current, now=now)
            if why is not None:
                _write_event(repository, current, LD.EXPOSED, reason=why, detail={"at": "serve"}, clock=clock)
                return False
        with repository.connection() as connection:
            content = sealed.sealed_content(connection, item_id)
        if content is None:
            return False
        payload = content["payload"]
        problem = unpublishable(vault, payload)
        if problem is not None:
            if served:
                identity.withdraw(repository, item_id, reason=f"lesson_delayed_{LD.CONTENT_GONE}", clock=clock)
            _write_event(repository, current, LD.MISSING, reason=LD.CONTENT_GONE,
                         detail={"at": "serve", "problem": problem}, clock=clock)
            return False
        if not served:
            # The event first: a second build racing this one finds it written and publishes nothing twice.
            if not _write_event(repository, current, LD.SERVED, detail={"session_id": session_id}, clock=clock):
                return False
            register_parked(repository, family=content["family"], revision=identity.item_revision(payload),
                            source=identity.LESSON_DELAYED_SOURCE, clock=clock)
    # The identity is committed before the file exists, so a crash between them leaves a parked question the next
    # build repairs, never a file state sync would activate. The file is written holding the write lock, after
    # reading the check once more: no exposure or withdrawal recorded since the claim is published over.
    with repository.atomic():
        if not _still_ready(repository, _current(repository, check)):
            return False
        item = write_parked_file(vault, repository, payload, clock=clock, from_snapshot=True)
    vault.practice_items[item.id] = item
    return True


__all__ = ["publish_due", "unpublishable"]
