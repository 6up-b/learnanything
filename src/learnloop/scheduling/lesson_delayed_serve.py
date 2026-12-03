"""A lesson's generated delayed check, served: its sealed question becomes an ordinary item (teacher TE6, §7.2 step 4).

Until its check is served, a generated question lives only in the sealed store (``db.stores.lesson_delayed_sealed``):
no practice item, file or state row holds it, so no door has to remember to refuse it. On or after its date, the
first serving build of Today (``scheduler.serve_due_queue``, the build that puts the day's checks in front of the
learner) publishes it here, the sealed store's third reader: FG1's single-use identity and its parking family link
in the transaction that records the check ``served``, then the item's file and its inactive state row
(``followup_serve.publish``, the mint's order). From then the existing rules for a served, unanswered cold item
apply (``followup_serve.delayed_access``, the item door's own-check rule, the burn at first open).

A check exposed since its commitment is recorded ``exposed`` and never published. A ``served`` check whose file is
missing (a crash between the transaction and the file) is published again from its seal, the same bytes.
"""

from __future__ import annotations

from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.scheduling import lesson_delayed as LD


def publish_due(vault: Any, repository: Any, *, session_id: str | None = None,
                clock: Clock | None = None) -> list[str]:
    """Publish every ready generated check due now and not exposed (and repair a served one's missing file); the
    vault snapshot gains each item. Returns the published ids."""

    from learnloop.db.stores import lesson_delayed_sealed as sealed

    with repository.connection() as connection:
        if not sealed.any_sealed(connection):
            return []
    now = utc_now_iso(clock)
    version = vault.config.algorithms.algorithm_version
    published: list[str] = []
    for check in LD.checks(repository).values():
        if check.source != LD.GENERATED or not check.item_id or check.recorded_state()[0] != LD.READY:
            continue
        item_id = check.item_id
        if LD.SERVED in check.events:
            if item_id in vault.practice_items or LD.answer_after(repository, item_id, check.ready_at) is not None:
                continue
        elif not LD.due_now(check, now):
            continue
        else:
            why = LD.exposure_since(repository, check, now=now)
            if why is not None:
                LD.write_event(repository, algorithm_version=version, lesson_id=check.lesson_id,
                               node_id=check.node_id, learning_object_id=check.learning_object_id, event=LD.EXPOSED,
                               source=LD.GENERATED, item_id=item_id, commitment_id=check.commitment_id,
                               due=check.due, reason=why, detail={"at": "serve"}, clock=clock)
                continue
        with repository.connection() as connection:
            content = sealed.sealed_content(connection, item_id)
        if content is None:
            continue
        if _publish(vault, repository, check, content, session_id=session_id, version=version, clock=clock):
            published.append(item_id)
    return published


def _publish(vault: Any, repository: Any, check: LD.DelayedCheck, content: dict[str, Any], *,
             session_id: str | None, version: str, clock: Clock | None) -> bool:
    from learnloop.followup_serve import identity
    from learnloop.followup_serve.publish import register_parked, write_parked_file

    payload = content["payload"]
    if LD.SERVED not in check.events:
        with repository.atomic():
            # The event first: a second build racing this one finds it written and publishes nothing twice.
            if not LD.write_event(repository, algorithm_version=version, lesson_id=check.lesson_id,
                                  node_id=check.node_id, learning_object_id=check.learning_object_id,
                                  event=LD.SERVED, source=LD.GENERATED, item_id=check.item_id,
                                  commitment_id=check.commitment_id, due=check.due,
                                  detail={"session_id": session_id}, clock=clock):
                return False
            register_parked(repository, family=content["family"], revision=identity.item_revision(payload),
                            source=identity.LESSON_DELAYED_SOURCE, clock=clock)
    item = write_parked_file(vault, repository, payload, clock=clock)
    vault.practice_items[item.id] = item
    return True


__all__ = ["publish_due"]
