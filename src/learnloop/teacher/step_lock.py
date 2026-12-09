"""Who may change a vault's lessons, and when: the lesson lock.

One advisory ``flock`` on ``lesson-step.lock`` beside the database, one per database however its path is spelled (as
``attempts/completion_lock``), released on close, on exit and on process death, never on a timer.

* **Exclusive** for a lesson step: every action of ``lesson.turn`` (Close included) and an opening, bounded by
  :data:`ADMISSION_WAIT_S` (the connection's ``busy_timeout``: other holders keep it for one transaction), then
  :class:`LessonBusy` with nothing written; and a ``lesson.view`` that would write (recovery, a recorded answer's
  result, a quick question's serve), without waiting, which falls back to the read-only view. Both take it inside the
  short admission lock (:func:`acquire_admitted`), one deadline for the two.
* **Shared** for short holders that must not overlap a step but may overlap each other: the probe worker's report,
  which waits for it after generation, holding nothing else, before its transaction; the worker's screen of a due
  delayed check, which does not wait; and a desktop boundary, which tries it without waiting and, when a step holds it
  (or ownership cannot be established), records a debt instead (``teacher.boundary_debts``). No answer outside a lesson
  takes it, in either mode: an answer never waits for a step, and a step's admission never waits for an answer.

Holding it is a :class:`StepToken`. ``flock`` excludes every other open of the file, in this process too, so a job and
the loop exclude each other as two processes do: re-entrancy is by the explicit token (``token=``), never by thread. A
second acquire on a thread that already holds the lock without its token is refused (:class:`LockOrderViolation`)
rather than waiting on itself.

**Order**: the admission lock, then the lesson lock, then the completion lock and the vault mutation lock in the order
the code already uses, then SQLite's writer last. :func:`acquire` refuses to start inside a transaction of the
repository it is given, inside the vault mutation lock or inside the completion lock (:class:`LockOrderViolation`).

**The words.** An exclusive holder writes ``{pid, mode, kind, lesson_id, request_id, started_at}`` into the file, for the
words only, and blanks them before it lets go; a reader trusts them only after its own non-blocking attempt failed
(:func:`running_step`). Shared holders write no words of their own (several hold at once, and none of them is a step);
each clears words a killed step left behind, since no exclusive holder can coexist with it.

**Where the guarantee holds.** On a POSIX host it is cross-process. Without ``fcntl`` (Windows) the lock is in-process
only and :func:`background_capable` is false: two instances on one vault can still buy one turn twice (a scoped
guarantee, not a fail-closed one). A lock file that cannot be opened refuses every holder (:class:`StepLockUnavailable`):
lesson writers say *Lessons can't be changed on this vault right now*, views are read-only, and nothing infers from it
that no step runs. Synced or network folders are out of scope (``flock`` covers one machine's inode).
"""

from __future__ import annotations

import errno
import json
import os
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from learnloop import vault_lock
from learnloop.attempts import completion_lock
from learnloop.clock import utc_now_iso
from learnloop.db.connection import BUSY_TIMEOUT_MS

try:  # POSIX advisory locks; the app targets local-first POSIX hosts.
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX degradation (§7.6)
    fcntl = None  # type: ignore[assignment]

LOCK_NAME = "lesson-step.lock"
#: The short lock a boundary and an exclusive admission each take first (:func:`admission`), so a boundary's failed
#: shared attempt and its debt's commit are one act as an admission sees them.
ADMISSION_LOCK_NAME = "lesson-admission.lock"
EXCLUSIVE = "exclusive"
SHARED = "shared"
#: §16 ``admission_wait``: the connection's ``busy_timeout`` (other holders hold the lock briefly: one transaction, or
#: one submission).
ADMISSION_WAIT_S = BUSY_TIMEOUT_MS / 1000.0
#: How often a waiting acquire tries again: the vault mutation lock's own poll.
_POLL_INTERVAL_S = vault_lock._POLL_INTERVAL_S

#: What a lesson writer says when the lock file cannot be opened (§7.6).
UNAVAILABLE_MESSAGE = "Lessons can't be changed on this vault right now."


class StepLockError(RuntimeError):
    """The lesson lock could not be taken."""


@dataclass(frozen=True)
class Holder:
    """Who holds the lock exclusively, as its file says (words only; ``lesson_id`` None when it says nothing)."""

    pid: int | None = None
    mode: str | None = None
    kind: str | None = None
    lesson_id: str | None = None
    request_id: str | None = None
    started_at: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"pid": self.pid, "mode": self.mode, "kind": self.kind, "lesson_id": self.lesson_id,
                "request_id": self.request_id, "started_at": self.started_at}


class LessonBusy(StepLockError):
    """Another holder kept the lock past the wait: a step runs (``holder``), or shared holders kept a step out."""

    def __init__(self, message: str, *, holder: Holder | None) -> None:
        super().__init__(message)
        self.holder = holder


class StepLockUnavailable(StepLockError):
    """The lock file cannot be created or opened: every holder is refused (§7.6)."""


class StepWaitCancelled(StepLockError):
    """A waiting acquire was told to stop (its context closed) before it got the lock."""


class LockOrderViolation(RuntimeError):
    """The lesson lock was asked for out of order (§7.3), or again on a thread that holds it, without its token."""


def lock_path(sqlite_path: Path | str) -> Path:
    """One lock per database file, however its path is spelled (a relative path, a symlink)."""

    return Path(sqlite_path).resolve().parent / LOCK_NAME


def background_capable() -> bool:
    """Whether lesson steps may run in the background here (§7.6): only with cross-process ``flock``."""

    return fcntl is not None


# -- the order (§7.3) ------------------------------------------------------------------------------------------------


def check_order(repository: Any | None) -> None:
    """Refuse to take the lesson lock inside a transaction of ``repository``, inside the vault mutation lock or inside
    the completion lock: those are taken after it, never before (§7.3)."""

    if repository is not None and _in_transaction(repository):
        raise LockOrderViolation("the lesson lock is taken before any transaction, never inside one")
    if vault_lock.held_by_this_thread():
        raise LockOrderViolation("the lesson lock is taken before the vault mutation lock, never inside it")
    if completion_lock.held_by_this_thread():
        raise LockOrderViolation("the lesson lock is taken before the completion lock, never inside it")


def _in_transaction(repository: Any) -> bool:
    """This thread is inside ``repository.atomic()``, or the connection it pinned holds an open transaction (read through
    the repository's per-thread pin, which has no public reader beside ``in_atomic``)."""

    in_atomic = getattr(repository, "in_atomic", None)
    if callable(in_atomic) and in_atomic():
        return True
    pinned = getattr(getattr(repository, "_pin", None), "connection", None)
    return bool(getattr(getattr(pinned, "_connection", None), "in_transaction", False))


# -- the token -------------------------------------------------------------------------------------------------------


@dataclass(eq=False)
class StepToken:
    """The lock, held: handed from the admitting request to its work and passed to internal calls."""

    path: Path
    mode: str
    kind: str
    lesson_id: str | None = None
    request_id: str | None = None
    _fd: int | None = field(default=None, repr=False)
    _memory: Any = field(default=None, repr=False)
    _released: bool = field(default=False, repr=False)
    #: The process and thread that acquired it: the order check's "this thread holds it" and the fork check.
    _pid: int = field(default_factory=os.getpid, repr=False)
    _thread: int = field(default_factory=threading.get_ident, repr=False)

    @property
    def held(self) -> bool:
        return not self._released

    def covers(self, path: Path, mode: str) -> bool:
        """Whether this token already holds what ``mode`` on ``path`` needs (exclusive covers shared)."""

        return self.held and self.path == path and (self.mode == EXCLUSIVE or mode == SHARED)

    def release(self) -> None:
        """Let the lock go, from whichever thread holds the token now (a handoff releases where the work ends). In a
        forked child the token is only dropped: the child's copy of the descriptor is closed without unlocking, since
        ``flock`` belongs to the open file the parent still holds (no fork caller exists; this keeps one harmless)."""

        if self._released:
            return
        self._released = True
        _LIVE.discard(self)
        if os.getpid() != self._pid:
            if self._fd is not None:
                os.close(self._fd)
                self._fd = None
            return
        if self._memory is not None:
            self._memory.release(self.mode)
            return
        if self._fd is None:
            return
        try:
            if self.mode == EXCLUSIVE:
                # Blank the words before letting go, so a later reader never names a holder that left.
                os.ftruncate(self._fd, 0)
        except OSError:
            pass
        try:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            os.close(self._fd)
            self._fd = None



class _LiveTokens:
    """Every token not yet released, in this process, whichever thread holds it now (review fix: a token handed to
    another thread and released there no longer counts as held by the thread that acquired it)."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._tokens: set[StepToken] = set()

    def add(self, token: StepToken) -> None:
        with self._guard:
            self._tokens.add(token)

    def discard(self, token: StepToken) -> None:
        with self._guard:
            self._tokens.discard(token)

    def acquired_here(self, path: Path) -> bool:
        pid, thread = os.getpid(), threading.get_ident()
        with self._guard:
            return any(token.path == path and token._pid == pid and token._thread == thread for token in self._tokens)


_LIVE = _LiveTokens()


def held_here(sqlite_path: Path | str) -> bool:
    """This thread took the lesson lock of this database and the token it got is not released (by any thread)."""

    return _LIVE.acquired_here(lock_path(sqlite_path))


# -- acquiring -------------------------------------------------------------------------------------------------------


def acquire(repository: Any, *, mode: str, wait_s: float | None, kind: str, lesson_id: str | None = None,
            request_id: str | None = None, token: StepToken | None = None,
            cancelled: Callable[[], bool] | None = None) -> StepToken:
    """Take the lesson lock of ``repository``'s database in ``mode``.

    ``wait_s``: 0 tries once (non-blocking), a positive bound waits that long, None waits until it is free (a
    background holder; ``cancelled`` is asked between tries and :class:`StepWaitCancelled` raised when it says stop).
    ``token``: a token the caller already holds for this database in a covering mode is returned as it is (re-entrancy
    by token). Raises :class:`LessonBusy` when the wait ends without the lock, :class:`StepLockUnavailable` when the
    file cannot be opened, and :class:`LockOrderViolation` out of order (§7.3)."""

    if mode not in (EXCLUSIVE, SHARED):
        raise ValueError(f"unknown lock mode {mode!r}")
    path = lock_path(repository.sqlite_path)
    if token is not None:
        if token.covers(path, mode):
            return token
        raise LockOrderViolation("the token given does not hold this lock in a mode that covers the request")
    if held_here(repository.sqlite_path):
        raise LockOrderViolation("this thread already holds the lesson lock: pass its token")
    check_order(repository)
    deadline = None if wait_s is None else time.monotonic() + max(0.0, float(wait_s))
    if fcntl is None:
        made = _memory_lock(path).acquire(mode, deadline=deadline, cancelled=cancelled,
                                          holder=_holder_record(mode, kind, lesson_id, request_id))
        made_token = StepToken(path, mode, kind, lesson_id, request_id, _memory=made)
        _LIVE.add(made_token)
        return made_token
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError as exc:
        raise StepLockUnavailable(UNAVAILABLE_MESSAGE) from exc
    try:
        _flock(descriptor, path, mode, deadline=deadline, cancelled=cancelled)
    except BaseException:
        os.close(descriptor)
        raise
    if mode == EXCLUSIVE:
        _write_holder(descriptor, _holder_record(mode, kind, lesson_id, request_id))
    else:
        # No exclusive holder can exist now, so words left in the file are stale (a step killed before it blanked
        # them): cleared, so a reader whose exclusive attempt fails on shared holders never names a step.
        _clear_holder(descriptor)
    made_token = StepToken(path, mode, kind, lesson_id, request_id, _fd=descriptor)
    _LIVE.add(made_token)
    return made_token


@contextmanager
def hold(repository: Any, *, mode: str, wait_s: float | None, kind: str, lesson_id: str | None = None,
         request_id: str | None = None, token: StepToken | None = None,
         cancelled: Callable[[], bool] | None = None) -> Iterator[StepToken]:
    """:func:`acquire` for the block; a token passed in is left held (its owner releases it)."""

    held = acquire(repository, mode=mode, wait_s=wait_s, kind=kind, lesson_id=lesson_id, request_id=request_id,
                   token=token, cancelled=cancelled)
    try:
        yield held
    finally:
        if held is not token:
            held.release()


# -- the admission handshake ----------------------------------------------------------------------------------------


def admission_lock_path(sqlite_path: Path | str) -> Path:
    return Path(sqlite_path).resolve().parent / ADMISSION_LOCK_NAME


@contextmanager
def admission(repository: Any, *, wait_s: float | None = ADMISSION_WAIT_S) -> Iterator[bool]:
    """The admission lock, exclusive, for the block: yields True when held, False when ``wait_s`` passed without it
    (None: waits until it is free).

    A boundary holds it across "try the lesson lock shared; on failure, commit a debt", and an exclusive admission
    across "take the lesson lock exclusively" (both before the lesson lock: the order is the admission lock, then the
    lesson lock, then the rest). So a debt whose boundary found a step running is committed before the next step's
    admission gets the lesson lock, and that step repays it before its first write. Held for those acts only, never
    across model work or a drain. Released on close, exit and process death, like the lesson lock. A file that cannot be
    opened raises :class:`StepLockUnavailable`: nobody can be shown not to hold it."""

    check_order(repository)
    path = admission_lock_path(repository.sqlite_path)
    deadline = None if wait_s is None else time.monotonic() + max(0.0, float(wait_s))
    if fcntl is None:
        gate = _admission_gate(path)
        held = gate.acquire(timeout=-1 if wait_s is None else max(0.0, float(wait_s)))
        try:
            yield held
        finally:
            if held:
                gate.release()
        return
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError as exc:
        raise StepLockUnavailable(UNAVAILABLE_MESSAGE) from exc
    held = False
    try:
        while True:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = True
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN):
                    break
            if deadline is not None and time.monotonic() >= deadline:
                break
            time.sleep(_POLL_INTERVAL_S)
        yield held
    finally:
        try:
            if held:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(descriptor)


_ADMISSION_GATES: dict[Path, threading.Lock] = {}


def _admission_gate(path: Path) -> threading.Lock:
    with _MEMORY_GUARD:
        found = _ADMISSION_GATES.get(path)
        if found is None:
            found = _ADMISSION_GATES[path] = threading.Lock()
        return found


def acquire_admitted(repository: Any, *, wait_s: float | None, kind: str, lesson_id: str | None = None,
                     request_id: str | None = None) -> StepToken:
    """:func:`acquire` exclusively for a step's admission, inside :func:`admission`, one deadline (``wait_s``; None:
    none, for either) for the two: every boundary debt committed before this returns is visible to the step's drain, which runs before its first
    write. An admission lock still held when the deadline passes (another admission waiting for a running step, or a
    boundary in its two acts) is :class:`LessonBusy`: a view that may not wait falls back at once."""

    deadline = None if wait_s is None else time.monotonic() + max(0.0, float(wait_s))
    with admission(repository, wait_s=wait_s) as held:
        if not held:
            raise LessonBusy("the lesson admission is held", holder=_read_holder_path(lock_path(repository.sqlite_path)))
        remaining = None if deadline is None else max(0.0, deadline - time.monotonic())
        return acquire(repository, mode=EXCLUSIVE, wait_s=remaining, kind=kind, lesson_id=lesson_id,
                       request_id=request_id)


def _flock(descriptor: int, path: Path, mode: str, *, deadline: float | None,
           cancelled: Callable[[], bool] | None) -> None:
    operation = (fcntl.LOCK_EX if mode == EXCLUSIVE else fcntl.LOCK_SH) | fcntl.LOCK_NB
    while True:
        # Asked before every attempt: a stop that came while this waiter slept is honoured even if the lock is free now.
        if cancelled is not None and cancelled():
            raise StepWaitCancelled("stopped while waiting for the lesson lock")
        try:
            fcntl.flock(descriptor, operation)
            return
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN):
                raise StepLockUnavailable(UNAVAILABLE_MESSAGE) from exc
        if deadline is not None and time.monotonic() >= deadline:
            raise LessonBusy("the lesson lock is held", holder=_read_holder_path(path))
        time.sleep(_POLL_INTERVAL_S)


def _holder_record(mode: str, kind: str, lesson_id: str | None, request_id: str | None) -> dict[str, Any]:
    return {"pid": os.getpid(), "mode": mode, "kind": kind, "lesson_id": lesson_id, "request_id": request_id,
            "started_at": utc_now_iso()}


def _write_holder(descriptor: int, record: dict[str, Any]) -> None:
    try:
        os.ftruncate(descriptor, 0)
        os.lseek(descriptor, 0, os.SEEK_SET)
        os.write(descriptor, json.dumps(record, sort_keys=True).encode("utf-8"))
    except OSError:
        pass  # the words are a courtesy; the lock is the flock


def _clear_holder(descriptor: int) -> None:
    try:
        os.ftruncate(descriptor, 0)
    except OSError:
        pass


def _holder_of(text: str) -> Holder:
    try:
        data = json.loads(text)
    except ValueError:
        return Holder()
    if not isinstance(data, dict):
        return Holder()
    pid = data.get("pid")
    return Holder(pid=pid if isinstance(pid, int) else None,
                  **{key: (str(data[key]) if data.get(key) is not None else None)
                     for key in ("mode", "kind", "lesson_id", "request_id", "started_at")})


def _read_holder_path(path: Path) -> Holder:
    try:
        return _holder_of(path.read_text(encoding="utf-8"))
    except OSError:
        return Holder()


def running_step(sqlite_path: Path | str) -> Holder | None:
    """The step holding this database's lesson lock now, or None (no model call, nothing written, no waiting).

    A non-blocking shared attempt that succeeds means no step runs (shared holders never exclude it); one that fails
    means an exclusive holder, whose words are read only then. A lock file that does not exist means no step."""

    path = lock_path(sqlite_path)
    if fcntl is None:
        return _memory_lock(path).exclusive_holder()
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return None
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN):
                return None
            return _read_holder_path(path)
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        return None
    finally:
        os.close(descriptor)


# -- without fcntl: in-process only (§7.6) ---------------------------------------------------------------------------


class _MemoryLock:
    """A readers-writer lock in this process only: what the lesson lock is without ``fcntl``."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._readers = 0
        self._writer = False
        self._holder: Holder | None = None

    def acquire(self, mode: str, *, deadline: float | None, cancelled: Callable[[], bool] | None,
                holder: dict[str, Any]) -> "_MemoryLock":
        with self._condition:
            if cancelled is not None and cancelled():
                raise StepWaitCancelled("stopped while waiting for the lesson lock")
            while self._writer or (mode == EXCLUSIVE and self._readers):
                if deadline is not None and time.monotonic() >= deadline:
                    raise LessonBusy("the lesson lock is held", holder=self._holder if self._writer else None)
                if cancelled is not None and cancelled():
                    raise StepWaitCancelled("stopped while waiting for the lesson lock")
                remaining = None if deadline is None else max(0.0, deadline - time.monotonic())
                self._condition.wait(_POLL_INTERVAL_S if remaining is None else min(_POLL_INTERVAL_S, remaining))
            if mode == EXCLUSIVE:
                self._writer = True
                self._holder = _holder_of(json.dumps(holder))
            else:
                self._readers += 1
        return self

    def release(self, mode: str) -> None:
        with self._condition:
            if mode == EXCLUSIVE:
                self._writer = False
                self._holder = None
            else:
                self._readers = max(0, self._readers - 1)
            self._condition.notify_all()

    def exclusive_holder(self) -> Holder | None:
        with self._condition:
            return self._holder if self._writer else None


_MEMORY: dict[Path, _MemoryLock] = {}
_MEMORY_GUARD = threading.Lock()


def _memory_lock(path: Path) -> _MemoryLock:
    with _MEMORY_GUARD:
        found = _MEMORY.get(path)
        if found is None:
            found = _MEMORY[path] = _MemoryLock()
        return found


__all__ = ["ADMISSION_LOCK_NAME", "ADMISSION_WAIT_S", "EXCLUSIVE", "LOCK_NAME", "SHARED", "UNAVAILABLE_MESSAGE",
           "Holder", "LessonBusy", "LockOrderViolation", "StepLockError", "StepLockUnavailable", "StepToken",
           "StepWaitCancelled", "acquire", "acquire_admitted", "admission", "admission_lock_path", "background_capable",
           "check_order", "held_here", "hold", "lock_path", "running_step"]
