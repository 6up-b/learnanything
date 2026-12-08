"""What tests/test_lesson_steps_ls3*.py share (lesson steps LS3: durable input), kept beside them.

* :func:`crash_at`: a crash (a ``BaseException``, which skips every ``except Exception`` as a process death skips
  everything) at the commit of the transaction that writes one input's terminal state: ``before`` inside it, after the
  state is written (so the whole transaction rolls back), ``after`` just after it commits.
* The lesson builders the §5.3 table's cases start from, and :func:`step` / :func:`opening`, which send an input under a
  request id through the service as the sidecar calls it.
* ``CHILD``: what a second process (another instance, or the app after a restart) runs on the same vault.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from learnloop.db.repositories import Repository
from learnloop.db.stores import lesson_inputs as inputs
from learnloop.db.stores import lessons as store
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.teacher_fakes import TeacherFake, build_teacher_vault, clients, plan_turn

REPO = Path(__file__).resolve().parents[1]
WAIT = 60.0
PHRASE = "when diagonalization fails"


class Crash(BaseException):
    """A process death, as the default lane can make one: no handler catches it, every ``finally`` (the lock's
    release, as the OS releases it) runs, and an open transaction rolls back."""


@contextmanager
def crash_at(monkeypatch: Any, request_id: str, when: str) -> Iterator[dict[str, bool]]:
    """Crash at the commit of the transaction that writes ``request_id``'s terminal state (``before`` or ``after``).
    The yielded dict says whether it fired."""

    assert when in ("before", "after")
    fired = {"crashed": False}
    armed = {"after": False}
    real_resolve = inputs.resolve
    real_atomic = Repository.atomic

    def resolve(connection, rid, **kwargs):
        changed = real_resolve(connection, rid, **kwargs)
        if changed and rid == request_id and not fired["crashed"]:
            if when == "before":
                fired["crashed"] = True
                raise Crash(f"crashed before the commit naming {rid}")
            armed["after"] = True
        return changed

    @contextmanager
    def atomic(self):
        outermost = not self.in_atomic()
        with real_atomic(self):
            yield
        if outermost and armed["after"]:
            armed["after"] = False
            fired["crashed"] = True
            raise Crash(f"crashed after the commit naming {request_id}")

    monkeypatch.setattr(inputs, "resolve", resolve)
    monkeypatch.setattr(Repository, "atomic", atomic)
    try:
        yield fired
    finally:
        monkeypatch.setattr(inputs, "resolve", real_resolve)
        monkeypatch.setattr(Repository, "atomic", real_atomic)


def outbox(repository: Any, request_id: str) -> dict[str, Any] | None:
    with repository.connection() as connection:
        return inputs.get(connection, request_id)


def turns(repository: Any, lesson_id: str) -> list[dict[str, Any]]:
    with repository.connection() as connection:
        return store.turns(connection, lesson_id)


def actions(repository: Any, lesson_id: str) -> list[str]:
    return [turn["action"] for turn in turns(repository, lesson_id)]


def turn_by_id(repository: Any, lesson_id: str, turn_id: str | None) -> dict[str, Any] | None:
    return next((turn for turn in turns(repository, lesson_id) if turn["id"] == turn_id), None)


class Lesson:
    """A lesson opened through the service, its steps sent under request ids (``turns``: the scripted teacher)."""

    def __init__(self, tmp_path: Path, turns_: list[Any], *, resolver: Any = None, version: str | None = None) -> None:
        self.paths, self.repository = build_teacher_vault(tmp_path / "vault", version=version)
        self.fake = TeacherFake(turns_)
        self.clients = clients(self.fake)
        if resolver is not None:
            self.clients.resolver = lambda: resolver
        self.view = S.open_lesson(self.vault(), self.repository, entry="learning_object",
                                  learning_object_ids=["lo_eigen"], clients=self.clients)
        self.lesson_id = self.view["lesson_id"]

    def vault(self) -> Any:
        return load_vault(self.paths.root)

    def read(self) -> dict[str, Any]:
        self.view = S.view_lesson(self.vault(), self.repository, self.lesson_id)
        return self.view

    def step(self, action: str, payload: dict[str, Any] | None = None, *, request_id: str | None = None,
             based_on_seq: int | None = None, replaces: str | None = None, script: list[Any] | None = None,
             teacher: Any = None, unbound: bool = False) -> dict[str, Any]:
        if script is not None:
            self.fake.turns = list(script)
        if request_id and action == "reply" and based_on_seq is None and not unbound:
            # As the screen does: a reply under an id is based on the lesson as last shown (§5.2's binding).
            based_on_seq = self.view.get("revision")
        used = self.clients if teacher is None else clients(teacher)
        if teacher is not None and self.clients.resolver is not None:
            used.resolver = self.clients.resolver
        self.view = S.take_turn(self.vault(), self.repository, lesson_id=self.lesson_id, action=action,
                                payload=payload or {}, clients=used, request_id=request_id,
                                based_on_seq=based_on_seq, replaces=replaces)
        return self.view

    def teacher_calls(self) -> int:
        return sum(1 for purpose, _prompt in self.fake.prompts if purpose == "teacher_turn")

    def grader_calls(self) -> int:
        return len(self.fake.grading_contexts)


def prediction_turn(prompt: str = "What will A do to (1, 0)?", node: str = "n1") -> dict[str, Any]:
    return {"message": "Predict first.", "prediction": {"node": node, "prompt": prompt, "choices": []}}


def proposal(context: dict[str, Any]) -> dict[str, Any]:
    """A turn whose ``create_goal_lo`` the resolver finds unmatched: a topic offer (*Library / Add / Skip tN*)."""

    return {"message": "Here is another topic you could study.", "requests": [
        {"action": "create_goal_lo", "phrase": PHRASE, "title": "Defective matrices",
         "statement": "Recognize a missing eigenvector.",
         "anchors": [context["brief"]["sources"]["sections"][0]["passages"][0]["alias"]]}]}


def offer_of(repository: Any, lesson_id: str) -> dict[str, Any]:
    (offer,) = [turn for turn in turns(repository, lesson_id) if turn["action"] == "topic_offer"]
    return offer


class Down(TeacherFake):
    """A teacher whose every turn fails at the transport (an outage); the grader, too, when ``grading``."""

    def __init__(self, *, grading: bool = False) -> None:
        super().__init__([])
        self.grading = grading

    def complete(self, request: Any) -> Any:
        if request.purpose == "teacher_turn":
            raise RuntimeError("the teacher is unavailable")
        return super().complete(request)

    def run_blind_grading_proposal(self, context: Any) -> Any:
        if self.grading:
            raise RuntimeError("the grader is unavailable")
        return super().run_blind_grading_proposal(context)


CHILD = r"""
import json, sys, time
from pathlib import Path

from learnloop.db.repositories import Repository

job = json.loads(sys.argv[1])
repository = Repository.attach(Path(job["db"]))

from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.deliverable_fixtures import DeliverableFake
from tests.teacher_fakes import TeacherFake, clients, plan_turn


class Logged(TeacherFake):
    def complete(self, request):
        with open(job["log"], "a", encoding="utf-8") as log:
            log.write(job["name"] + ":" + request.purpose + "\n")
        return super().complete(request)

    def run_blind_grading_proposal(self, context):
        with open(job["log"], "a", encoding="utf-8") as log:
            log.write(job["name"] + ":grader\n")
        return super().run_blind_grading_proposal(context)


class Held(Logged):
    # A grader whose request writes the marker, then waits for the release file (the lock held meanwhile, the answer's
    # input still pending: it is journaled only with the grade).

    def run_blind_grading_proposal(self, context):
        with open(job["log"], "a", encoding="utf-8") as log:
            log.write(job["name"] + ":grader\n")
        Path(job["marker"]).write_text("in the grader", encoding="utf-8")
        deadline = time.monotonic() + 120
        while not Path(job["release"]).exists():
            if time.monotonic() > deadline:
                raise SystemExit("never released")
            time.sleep(0.02)
        return TeacherFake.run_blind_grading_proposal(self, context)


if job["op"] in ("step", "step_held"):
    fake = (Held if job["op"] == "step_held" else Logged)([{"message": "A reply that must not be bought twice."}])
    if job.get("attempting"):
        # The handshake: this process says when it tries to take the lesson lock (its admission), so the parent knows
        # it tried while the other process still held it.
        from learnloop.teacher import step_lock as SL

        real_acquire = SL.acquire

        def acquire(*args, **kwargs):
            Path(job["attempting"]).write_text("trying", encoding="utf-8")
            return real_acquire(*args, **kwargs)

        SL.acquire = acquire

    # Another instance (or LearnLoop after a restart) sends an input again under its id.
    try:
        view = S.take_turn(load_vault(Path(job["root"])), repository, lesson_id=job["lesson_id"],
                           action=job["action"], payload=job["payload"], clients=clients(fake),
                           request_id=job["request_id"], based_on_seq=job.get("based_on_seq"))
    except S.LessonError as refused:
        print(json.dumps({"code": refused.code, "details": refused.details}))
    else:
        print(json.dumps({"input": view.get("input"), "awaiting": view["awaiting_teacher"]}))
elif job["op"] == "open_typed":
    # An opening from typed words whose resolution is held until this process is killed.
    class Held(DeliverableFake):
        def complete(self, request):
            Path(job["marker"]).write_text("resolving", encoding="utf-8")
            time.sleep(600)
            return super().complete(request)

    providers = clients(TeacherFake([plan_turn]))
    providers.resolver = lambda: Held(needs=("lo_eigen",))
    S.open_lesson(load_vault(Path(job["root"])), repository, entry="typed_goal", goal_text=job["goal_text"],
                  clients=providers, request_id=job["request_id"])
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
    "CHILD", "Crash", "Down", "Lesson", "PHRASE", "REPO", "WAIT", "actions", "child_result", "crash_at", "offer_of",
    "outbox", "plan_turn", "prediction_turn", "proposal", "start_child", "turn_by_id", "turns", "wait_for_file",
]
