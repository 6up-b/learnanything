"""What tests/test_lesson_steps_ls2.py runs in a second process (lesson steps LS2: the lesson lock), kept beside it.

``in_child(op, ...)`` starts ``python -c CHILD`` on the same vault, with its own connections, its own commits and its own
open of the lock file: what a second sidecar (or a phone host, or the CLI) on one machine is to the lock.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
WAIT = 60.0

CHILD = r"""
import json, sys, time
from pathlib import Path
from types import SimpleNamespace

from learnloop.db.repositories import Repository

job = json.loads(sys.argv[1])
repository = Repository.attach(Path(job["db"]))


def wait_for(path, seconds=60.0):
    deadline = time.monotonic() + seconds
    while not Path(path).exists():
        if time.monotonic() > deadline:
            raise SystemExit("never released")
        time.sleep(0.02)


if job["op"] == "hold":
    # A step's lock, held by this process until the release file exists (or until it is killed).
    from learnloop.teacher import step_lock as SL

    token = SL.acquire(repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.turn", lesson_id=job.get("lesson_id"))
    Path(job["marker"]).write_text(str(__import__("os").getpid()), encoding="utf-8")
    if job.get("release"):
        wait_for(job["release"], 600.0)
    else:
        time.sleep(600)
    token.release()
    print(json.dumps(True))
elif job["op"] == "resume":
    # A second sidecar's Continue on the same pending turn: the service as the sidecar calls it.
    from learnloop.teacher import service as S
    from learnloop.vault.loader import load_vault
    from tests.teacher_fakes import clients
    from tests.teacher_te1_review_fixes_helpers import MeteredTeacher

    class Held(MeteredTeacher):
        def complete(self, request):
            if request.purpose == "teacher_turn":
                with open(job["log"], "a", encoding="utf-8") as log:
                    log.write(job["name"] + "\n")
                Path(job["marker"]).write_text("in the teacher", encoding="utf-8")
                wait_for(job["release"])
            return super().complete(request)

    try:
        view = S.take_turn(load_vault(Path(job["root"])), repository, lesson_id=job["lesson_id"], action="resume",
                           payload={}, clients=clients(Held([{"message": "Here is the answer you waited for."}])))
    except S.LessonError as refused:
        print(json.dumps({"code": refused.code}))
    else:
        print(json.dumps({"awaiting": view["awaiting_teacher"]}))
elif job["op"] == "worker":
    # The post-attempt worker's follow-up slot in another process: a lesson's probe job.
    from learnloop.clock import FrozenClock
    from datetime import datetime
    from learnloop.followup_run.jobs import process_next_job
    from learnloop.vault.loader import load_vault
    from tests.teacher_te2_probes_helpers import ProbeAuthor

    class Marked(ProbeAuthor):
        def run_followup_probe_authoring(self, context):
            authored = super().run_followup_probe_authoring(context)
            Path(job["marker"]).write_text("authored", encoding="utf-8")
            return authored

    outcome = process_next_job(load_vault(Path(job["root"])), repository, owner="ls2-child",
                               clients=SimpleNamespace(author=Marked()),
                               clock=FrozenClock(datetime.fromisoformat(job["at"])))
    print(json.dumps(None if outcome is None else outcome.state))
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


def wait_for_file(path: Path, child: subprocess.Popen | None = None) -> None:
    deadline = time.monotonic() + WAIT
    while not path.exists():
        if child is not None and child.poll() is not None:
            _out, err = child.communicate()
            raise AssertionError(f"the child ended first: {err[-4000:]}")
        assert time.monotonic() < deadline, f"{path.name} never appeared"
        time.sleep(0.02)


def rows(repository: Any, sql: str, params: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    with repository.connection() as connection:
        return [tuple(row) for row in connection.execute(sql, params).fetchall()]


def dump(repository: Any) -> str:
    """Every row of the database, for "wrote nothing" (the lock file is beside it, not in it)."""

    from contextlib import closing

    from learnloop.db.connection import connect

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        return "\n".join(connection.iterdump())


__all__ = ["CHILD", "REPO", "WAIT", "child_result", "dump", "rows", "start_child", "wait_for_file"]
