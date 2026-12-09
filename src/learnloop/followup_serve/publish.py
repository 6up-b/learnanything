"""A generated question becomes a parked practice item: its identity first, then its file.

Two writers share this: the follow-up mint (``followup_run.admission.persist_item``), at admission, and a lesson's
delayed check's serve step (``scheduling.lesson_delayed_serve``), which publishes its sealed question only when the
check is served. The order is the safety: the identity and the family link whose pending review parks the item from
state sync commit before the file exists, so a crash after them leaves a question no door serves (the retry withdraws
it, or it stays parked), never a file with neither, which state sync would activate as an ordinary item.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from learnloop.clock import Clock
from learnloop.db.repositories import Repository
from learnloop.followup_serve import identity


def register_parked(repository: Repository, *, family: Mapping[str, Any], revision: str, source: str,
                    workflow_id: str | None = None, episode_id: str | None = None,
                    clock: Clock | None = None) -> None:
    """The identity and the parking family link, in the caller's transaction (or one of their own)."""

    with repository.atomic():
        repository.link_probe_item_family(**dict(family), clock=clock)
        identity.register(repository, practice_item_id=str(family["practice_item_id"]), revision=revision,
                          source=source, workflow_id=workflow_id, probe_episode_id=episode_id, clock=clock)


def write_parked_file(vault: Any, repository: Repository, payload: Mapping[str, Any], *,
                      clock: Clock | None = None, from_snapshot: bool = False) -> Any:
    """The item's file and its inactive state row, stamped with the content hash state sync would stamp (so a
    rebuild reproduces the row). Returns the loaded item.

    ``from_snapshot``: resolve the item's learning object and subject from ``vault`` as loaded, not from a fresh load
    of every vault file. A caller that writes while holding the database's write lock passes it, having checked that
    the snapshot can hold the item: the lock is held only as long as the write itself."""

    from learnloop.vault.hashes import practice_item_hash
    from learnloop.vault.models import PracticeItem
    from learnloop.vault.writer import upsert_practice_item

    upsert_practice_item(vault.root, dict(payload), clock=clock, loaded_vault=vault if from_snapshot else None)
    item = PracticeItem.model_validate(dict(payload))
    repository.upsert_practice_item_state(str(payload["id"]), active=False, content_hash=practice_item_hash(item),
                                          clock=clock)
    return item


def publish_parked(vault: Any, repository: Repository, payload: Mapping[str, Any], *, family: Mapping[str, Any],
                   revision: str, source: str, workflow_id: str | None = None, episode_id: str | None = None,
                   clock: Clock | None = None) -> Any:
    """Identity and family link, then the file (the follow-up mint)."""

    register_parked(repository, family=family, revision=revision, source=source, workflow_id=workflow_id,
                    episode_id=episode_id, clock=clock)
    return write_parked_file(vault, repository, payload, clock=clock)


__all__ = ["publish_parked", "register_parked", "write_parked_file"]
