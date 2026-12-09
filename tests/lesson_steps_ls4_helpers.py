"""What tests/test_lesson_steps_ls4*.py share (lesson steps LS4: paid results), kept beside them.

* :class:`Observed`: a lesson whose every step is observed as the sidecar observes a request (``record_model_calls``,
  owner ``sidecar_rpc``), so each model call has its receipt.
* :class:`WriteLockHolder`: another connection holding SQLite's write lock (``BEGIN IMMEDIATE``) for a while, from a
  thread, so a capture meets a busy database.
* :func:`crash_finishing`: a process death at the commit that finishes a receipt of the named purposes (a
  ``BaseException`` raised in that transaction, which rolls back; the receipt stays ``started``).
* ``CHILD``: what a second process runs on the same vault (an activation's two cases, an opening killed in its first
  request).
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import closing
from pathlib import Path
from typing import Any

from learnloop.ai.execution import record_model_calls
from learnloop.db.stores import lessons as store
from learnloop.db.stores import model_calls as MC
from learnloop.ids import new_ulid
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import TeacherFake, build_teacher_vault, clients

REPO = Path(__file__).resolve().parents[1]
WAIT = 60.0
TEACHER = "teacher_turn"
GRADER = "blind_grading"


class Crash(BaseException):
    """A process death, as the default lane can make one: no ``except Exception`` takes it, every ``finally`` runs and
    an open transaction rolls back."""


class Answering(TeacherFake):
    """A scripted teacher that runs ``on_teacher`` (or ``on_grader``) as its answer returns, before it is captured."""

    def __init__(self, turns: list[Any] | None = None, **kwargs: Any) -> None:
        super().__init__(turns, **kwargs)
        self.on_teacher: Any = None
        self.on_grader: Any = None

    def complete(self, request: Any) -> Any:
        answer = super().complete(request)
        if request.purpose == TEACHER and self.on_teacher is not None:
            self.on_teacher()
        return answer

    def run_blind_grading_proposal(self, context: Any) -> Any:
        answer = super().run_blind_grading_proposal(context)
        if self.on_grader is not None:
            self.on_grader()
        return answer


class Counted(TeacherFake):
    """A teacher whose every turn is one physical request with the token counts given (``counts``), as a metered route
    reports them: the compaction forecast reads them from the request's receipt."""

    def __init__(self, turns: list[Any], counts: list[tuple[int, int]]) -> None:
        super().__init__(turns)
        self.counts = iter(counts)

    def complete(self, request: Any) -> Any:
        from learnloop.ai.execution import model_call

        if request.purpose != TEACHER:
            return super().complete(request)
        with model_call(self, purpose="teacher_turn:physical", prompt=request.prompt) as metadata:
            input_count, output_count = next(self.counts)
            metadata.update(input_tokens=input_count, output_tokens=output_count)
            return super().complete(request)


class Observed:
    """A lesson opened through the service, every step observed under its own ``sidecar_rpc`` owner (``teacher``: the
    opening's teacher, when not the lesson's scripted one)."""

    def __init__(self, root: Path, turns: list[Any], *, teacher: Any = None, resolver: Any = None,
                 **vault: Any) -> None:
        self.paths, self.repository = build_teacher_vault(root / "vault", **vault)
        self.fake = Answering(turns)
        self.resolver = resolver
        with self.receipts():
            self.view = S.open_lesson(self.vault(), self.repository, entry="learning_object",
                                      learning_object_ids=["lo_eigen"], clients=self.clients(teacher or self.fake))
        self.lesson_id = self.view["lesson_id"]

    def vault(self) -> Any:
        return load_vault(self.paths.root)

    def clients(self, teacher: Any) -> Any:
        used = clients(teacher)
        if self.resolver is not None:
            used.resolver = lambda: self.resolver
        return used

    def receipts(self) -> Any:
        return record_model_calls(self.repository, owner_kind="sidecar_rpc", owner_id=f"ls4:{new_ulid()}")

    def step(self, action: str, payload: dict[str, Any] | None = None, *, teacher: Any = None,
             request_id: str | None = None, script: list[Any] | None = None) -> dict[str, Any]:
        if script is not None:
            self.fake.turns = list(script)
        based_on = self.view.get("revision") if action == "reply" and request_id else None
        with self.receipts():
            self.view = S.take_turn(self.vault(), self.repository, lesson_id=self.lesson_id, action=action,
                                    payload=payload or {}, clients=self.clients(teacher or self.fake),
                                    request_id=request_id, based_on_seq=based_on)
        return self.view

    def read(self) -> dict[str, Any]:
        self.view = S.view_lesson(self.vault(), self.repository, self.lesson_id)
        return self.view

    def turns(self) -> list[dict[str, Any]]:
        with self.repository.connection() as connection:
            return store.turns(connection, self.lesson_id)

    def accepted(self) -> list[dict[str, Any]]:
        return [turn for turn in self.turns() if turn["action"] == TEACHER and turn["validation"] == "ok"]

    def teacher_calls(self) -> int:
        return sum(1 for purpose, _prompt in self.fake.prompts if purpose == TEACHER)

    def grader_calls(self) -> int:
        return len(self.fake.grading_contexts)

    def check_answer(self) -> dict[str, Any]:
        return {"check_ref": self.view["open_check"]["check_ref"], "answer": "det(A - tI) = 0", "tap": 4}


def roots(repository: Any, purpose: str | None = None) -> list[dict[str, Any]]:
    """Root receipts (one per logical call), oldest first, with their ``budget_json`` read."""

    with repository.connection() as connection:
        rows = connection.execute(
            "SELECT id, purpose, status, budget_json, output_text FROM model_call_receipts "
            "WHERE parent_call_id IS NULL ORDER BY started_at, rowid").fetchall()
    out = [{**dict(row), "budget": json.loads(row["budget_json"] or "{}")} for row in rows]
    return [row for row in out if purpose is None or row["purpose"] == purpose]


def checkpoints(repository: Any, purpose: str) -> list[dict[str, Any]]:
    with repository.connection() as connection:
        return [{"key": row[0], "result": json.loads(row[1])} for row in connection.execute(
            "SELECT cache_key, result_json FROM model_work_checkpoints WHERE purpose = ? ORDER BY rowid", (purpose,))]


class WriteLockHolder:
    """Another connection that takes SQLite's write lock (``BEGIN IMMEDIATE``) and holds it ``seconds``, on a thread.
    :meth:`start` returns once the lock is held."""

    def __init__(self, sqlite_path: Path, seconds: float) -> None:
        self.sqlite_path = Path(sqlite_path)
        self.seconds = seconds
        self.held = threading.Event()
        self.released_at: float | None = None
        self.thread = threading.Thread(target=self._hold, daemon=True)

    def _hold(self) -> None:
        with closing(sqlite3.connect(self.sqlite_path, timeout=30, isolation_level=None)) as connection:
            connection.execute("BEGIN IMMEDIATE")
            self.held.set()
            time.sleep(self.seconds)
            connection.execute("COMMIT")
            self.released_at = time.monotonic()

    def start(self) -> None:
        self.thread.start()
        assert self.held.wait(WAIT), "the write lock was never taken"

    def join(self) -> None:
        self.thread.join(WAIT)


def crash_finishing(monkeypatch: Any, purposes: set[str]) -> dict[str, int]:
    """Crash at the commit that would finish a receipt of ``purposes`` (once per purpose): the transaction rolls back,
    so the receipt stays ``started``, as a process death leaves it. Counts the crashes."""

    real = MC.finish_receipt
    fired: dict[str, int] = {}

    def finish(connection: Any, event: dict[str, Any], **kwargs: Any) -> bool:
        row = connection.execute("SELECT purpose FROM model_call_receipts WHERE id = ?", (event["id"],)).fetchone()
        if row is not None and row[0] in purposes and row[0] not in fired:
            fired[row[0]] = 1
            raise Crash(f"died finishing the {row[0]} receipt")
        return real(connection, event, **kwargs)

    monkeypatch.setattr(MC, "finish_receipt", finish)
    return fired


CHILD = r"""
import json, os, sys, time
from pathlib import Path

from learnloop.ai.execution import record_model_calls
from learnloop.db.repositories import Repository

job = json.loads(sys.argv[1])
repository = Repository.attach(Path(job["db"]))

from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.deliverable_fixtures import DeliverableFake
from tests.teacher_fakes import TeacherFake, clients, plan_turn


def log(line):
    with open(job["log"], "a", encoding="utf-8") as out:
        out.write(job["name"] + ":" + line + "\n")


def held():
    Path(job["marker"]).write_text("in the request", encoding="utf-8")
    deadline = time.monotonic() + 120
    while not Path(job.get("release") or "/nonexistent-release").exists():
        if time.monotonic() > deadline:
            raise SystemExit("never released")
        time.sleep(0.02)


class Logged(TeacherFake):
    def complete(self, request):
        log(request.purpose)
        answer = super().complete(request)
        if request.purpose == "teacher_turn" and job.get("hold") == "teacher":
            held()
        return answer


def receipts():
    return record_model_calls(repository, owner_kind="sidecar_rpc", owner_id=job["name"])


if job["op"] == "step":
    fake = Logged([{"message": job.get("message", "A reply bought once.")}])
    if job.get("doctrine_suffix"):
        # The successor's code: the teacher's instructions differ from the ones the capture was made under.
        real_doctrine = S.doctrine_text
        S.doctrine_text = lambda: real_doctrine() + job["doctrine_suffix"]
    if job.get("die_after_capture") or job.get("hang_after_capture"):
        # After the answer was captured, before its turn is recorded (the accepted turn's exposure rows are written in
        # that turn's transaction): the process dies, or says so and waits to be killed.
        from learnloop.attempts import reveal_ledger

        def die(*_args, **_kwargs):
            if job.get("hang_after_capture"):
                Path(job["hang_after_capture"]).write_text("captured", encoding="utf-8")
                time.sleep(600)
            os._exit(9)

        reveal_ledger.record_reveal_strict = die
    try:
        with receipts():
            view = S.take_turn(load_vault(Path(job["root"])), repository, lesson_id=job["lesson_id"],
                               action=job["action"], payload=job["payload"], clients=clients(fake))
    except S.LessonError as refused:
        print(json.dumps({"code": refused.code}))
    except BaseException as refused:  # the fence's refusal (a BaseException), as the sidecar meets it
        print(json.dumps({"code": type(refused).__name__}))
    else:
        print(json.dumps({"code": None, "awaiting": view["awaiting_teacher"],
                          "last": view["feed"][-1].get("text") if view["feed"] else None}))
elif job["op"] == "open":
    class Resolver(DeliverableFake):
        def complete(self, request):
            log("resolver")
            if job.get("hold") == "resolver":
                held()
            return super().complete(request)

    providers = clients(Logged([plan_turn]))
    providers.resolver = lambda: Resolver(needs=("lo_eigen",))
    with receipts():
        S.open_lesson(load_vault(Path(job["root"])), repository, entry=job["entry"], goal_text=job.get("goal_text"),
                      learning_object_ids=job.get("learning_object_ids") or [], clients=providers,
                      request_id=job["request_id"])
    print(json.dumps("opened"))
"""


def start_child(op: str, **job: Any) -> subprocess.Popen:
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join([str(REPO), str(REPO / "src"), environment.get("PYTHONPATH", "")])
    return subprocess.Popen([sys.executable, "-c", CHILD, json.dumps({"op": op, **job})], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=environment, cwd=str(REPO))


def child_result(child: subprocess.Popen) -> Any:
    out, err = child.communicate(timeout=WAIT * 2)
    assert child.returncode == 0, err[-4000:]
    return json.loads(out.strip().splitlines()[-1])


def wait_for_file(path: Path, child: subprocess.Popen) -> None:
    deadline = time.monotonic() + WAIT
    while not path.exists():
        if child.poll() is not None:
            _out, err = child.communicate()
            raise AssertionError(f"the child ended first: {err[-4000:]}")
        assert time.monotonic() < deadline, f"{path.name} never appeared"
        time.sleep(0.02)


__all__ = [
    "Answering", "CHILD", "Counted", "Crash", "GRADER", "Observed", "REPO", "TEACHER", "WAIT", "WriteLockHolder", "checkpoints",
    "child_result", "crash_finishing", "roots", "start_child", "wait_for_file",
]
