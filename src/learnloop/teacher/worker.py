"""One worker per lesson: at most one model-capable execution of a lesson at a time.

A worker is whatever may call a model for a lesson or write its turns: an opening, a later step (on the request loop or
as a polled job), ``resume``, and the recovery an action runs first. It holds the lesson's claim, a row in
``model_work_checkpoints`` keyed by the lesson id, from before the lesson row is published (an opening reserves the id
it is about to write) until it finishes, so a second worker, in this process or another, is refused (``lesson_busy``)
rather than run beside it. ``lesson.view`` takes the claim only when it is free: while a worker owns the lesson it
reads, and writes nothing.

The claim is durable: a crashed process leaves its row, and it is taken over once its process is gone (the row names
the process id and this process's start token; a row whose process no longer runs, or which an earlier start of this
same process id wrote, is stale). In this process a row is live exactly while its claim is held: a release that could
not delete its row (a closed vault) leaves a row nothing holds, which is stale. A claim is reentrant in the context that holds it: the opening a step job runs, and
the turn inside it, use the claim the job was started with.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from learnloop.clock import utc_now_iso
from learnloop.ids import new_ulid

#: The checkpoint purpose (and key prefix) of a lesson's claim.
WORKER_PURPOSE = "lesson_worker"
#: Said when a second worker is refused: the first one's turn is still being written.
LESSON_BUSY_MESSAGE = "The teacher is still finishing this lesson's last step. Try again in a moment."

#: This process's start: a row with this process id and another start token was left by an earlier process.
_START = new_ulid()
#: The lessons whose claim the current context holds.
_HELD: ContextVar[frozenset[str]] = ContextVar("lesson_worker_held", default=frozenset())
#: The tokens of the claims this process holds now.
_LIVE: set[str] = set()
_LIVE_LOCK = threading.Lock()
LOG = logging.getLogger(__name__)


class LessonBusy(Exception):
    """Another worker owns the lesson."""

    def __init__(self, lesson_id: str) -> None:
        super().__init__(LESSON_BUSY_MESSAGE)
        self.lesson_id = lesson_id


def _key(lesson_id: str) -> str:
    return f"{WORKER_PURPOSE}:{lesson_id}"


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _stale(record: Any) -> bool:
    """A claim no running worker holds: its process is gone, or it is this process id's from an earlier start."""

    if not isinstance(record, dict):
        return True
    try:
        pid = int(record.get("pid"))
    except (TypeError, ValueError):
        return True
    if pid == os.getpid():
        with _LIVE_LOCK:
            return record.get("start") != _START or record.get("token") not in _LIVE
    return not _alive(pid)


@dataclass
class Claim:
    """A held claim: released once, by whoever finishes the work it was taken for."""

    repository: Any
    lesson_id: str
    record: dict[str, Any]
    released: bool = False

    def release(self) -> None:
        if self.released:
            return
        self.released = True
        with _LIVE_LOCK:
            _LIVE.discard(str(self.record["token"]))
        try:
            self.repository.discard_model_checkpoint(_key(self.lesson_id), result=self.record)
        except Exception:  # noqa: BLE001 - the row is stale already (no live token); the next claim takes it over
            LOG.warning("lesson worker: the claim on %s was released but its row stays", self.lesson_id, exc_info=True)


def held(lesson_id: str) -> bool:
    """Whether the current context holds the lesson's claim."""

    return lesson_id in _HELD.get()


def owner(repository: Any, lesson_id: str) -> dict[str, Any] | None:
    """The live claim on the lesson, or None (none, or a stale one)."""

    saved = repository.model_checkpoint(_key(lesson_id))
    record = saved["result"] if saved is not None else None
    return None if record is None or _stale(record) else dict(record)


def reserve(repository: Any, lesson_id: str) -> Claim:
    """Take the lesson's claim, or raise :class:`LessonBusy`. The caller releases it (``Claim.release``)."""

    record = {"pid": os.getpid(), "start": _START, "token": new_ulid(), "claimed_at": utc_now_iso()}
    key = _key(lesson_id)
    with _LIVE_LOCK:
        _LIVE.add(record["token"])
    try:
        repository.save_model_checkpoint(key, purpose=WORKER_PURPOSE, result=record)
        saved = repository.model_checkpoint(key)
        current = saved["result"] if saved is not None else None
        if current == record or (current is not None and _stale(current)
                                 and repository.update_model_checkpoint(key, expected=current, result=record)):
            return Claim(repository, lesson_id, record)
    except BaseException:
        with _LIVE_LOCK:
            _LIVE.discard(record["token"])
        raise
    with _LIVE_LOCK:
        _LIVE.discard(record["token"])
    raise LessonBusy(lesson_id)


@contextmanager
def working_on(claim: Claim) -> Iterator[None]:
    """Run under a claim taken elsewhere (a step job's thread): the work inside reuses it."""

    token = _HELD.set(_HELD.get() | {claim.lesson_id})
    try:
        yield
    finally:
        _HELD.reset(token)


@contextmanager
def lesson_worker(repository: Any, lesson_id: str) -> Iterator[None]:
    """Be the lesson's one worker for the block: reuse the claim this context holds, else take it (refused with
    :class:`LessonBusy` while another worker owns the lesson) and release it after."""

    if held(lesson_id):
        yield
        return
    claim = reserve(repository, lesson_id)
    try:
        with working_on(claim):
            yield
    finally:
        claim.release()


def try_lesson_worker(repository: Any, lesson_id: str) -> Claim | None:
    """The claim when it is free (``lesson.view``'s recovery), else None: the caller then only reads."""

    try:
        return reserve(repository, lesson_id)
    except LessonBusy:
        return None
