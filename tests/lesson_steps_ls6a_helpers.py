"""Shared by the boundary-debt, drain and cold-submission tests: a lesson that owes a partial receipt, a step's lock held
on a thread of this process, and what a second process runs on the same vault (its own connections, commits and opens
of the lock files: what a second sidecar or the phone host is to them)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from learnloop.db.stores import lesson_boundary_debts as debts_store
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop.teacher import step_lock as SL

REPO = Path(__file__).resolve().parents[1]
WAIT = 60.0

CHILD = r"""
import json, sys, time
from datetime import datetime
from pathlib import Path

from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault

job = json.loads(sys.argv[1])
repository = Repository.attach(Path(job["db"]))
clock = FrozenClock(datetime.fromisoformat(job["at"])) if job.get("at") else None

if job["op"] == "boundary":
    # A desktop boundary in this process while another holds the step: its debt, then its waiter blocks here until the
    # process ends (a test kills it there).
    from learnloop.teacher import service as S

    written = S.partial_receipts_at(load_vault(Path(job["root"])), repository, boundary=job["boundary"],
                                    origin="desktop", clock=clock)
    Path(job["marker"]).write_text(json.dumps(written), encoding="utf-8")
    time.sleep(600)
elif job["op"] == "reveal":
    # Another process's lesson display committing reveal rows on an item.
    repository.insert_reveal_event(
        {"practice_item_id": job["item"], "learning_object_id": job["lo"], "source_kind": "tutor_answer",
         "amount": 1.0, "basis": job["basis"]})
    print(json.dumps(True))
elif job["op"] == "submit_and_hang":
    # A cold submission whose process dies while it is graded: its admission is written, then this process waits at
    # the grade until it is killed.
    from learnloop.attempts import attempts as A

    def hang(*args, **kwargs):
        Path(job["marker"]).write_text("grading", encoding="utf-8")
        time.sleep(600)

    A.calculate_rubric_score = hang
    from learnloop.ai.runtime import AIRuntimeReport

    A.complete_attempt_with_ai_fallback(
        load_vault(Path(job["root"])), repository,
        A.AttemptDraft(practice_item_id=job["item"], learner_answer_md=job["answer"], submission_id=job["submission"],
                       entry_surface="desktop_practice"),
        A.SelfGradeInput(criterion_points={"correctness": 4}, confidence=4),
        runtime=AIRuntimeReport(status="provider_unavailable", active_provider="none"), ai_client=None)
elif job["op"] == "drain_and_die":
    # A drain whose process dies inside its transaction, after its claim and inside a receipt (a test kills it there).
    from learnloop.teacher import boundary_debts as BD
    from learnloop.teacher import service as S

    def stalled(*args, **kwargs):
        Path(job["marker"]).write_text("inside", encoding="utf-8")
        time.sleep(600)

    receipts = BD.Receipts(owed=S.PARTIAL_RECEIPTS.owed, write=S.PARTIAL_RECEIPTS.write, write_in_transaction=stalled)
    BD.drain(load_vault(Path(job["root"])), repository, by=BD.BY_WAITER, receipts=receipts, clock=clock)
elif job["op"] == "close":
    # A lesson step's admission in this process (Close: no model call). What its first write (the outbox row) saw of
    # the boundary debts is written down there.
    from learnloop.db.stores import lesson_boundary_debts as debts
    from learnloop.teacher import intake as I
    from learnloop.teacher import service as S
    from tests.teacher_fakes import TeacherFake, clients

    original = I.admit

    def admit(repository, **kwargs):
        with repository.connection() as connection:
            Path(job["seen"]).write_text(json.dumps(debts.outstanding(connection)), encoding="utf-8")
        return original(repository, **kwargs)

    I.admit = admit
    view = S.take_turn(load_vault(Path(job["root"])), repository, lesson_id=job["lesson_id"], action="close",
                       payload={}, clients=clients(TeacherFake([])), clock=clock, request_id=job["request_id"])
    print(json.dumps({"closed": view.get("closed")}))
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


class HeldStep:
    """A lesson step's exclusive lock, held on a thread of its own until :meth:`release` (flock excludes every other
    open of the file, in this process too, so a boundary on the test's thread meets it as it would another process's)."""

    def __init__(self, repository: Any) -> None:
        self._repository = repository
        self._go = threading.Event()
        self._held = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        assert self._held.wait(WAIT), "the step's lock was never taken"

    def _run(self) -> None:
        token = SL.acquire(self._repository, mode=SL.EXCLUSIVE, wait_s=0, kind="lesson.turn", lesson_id="les_held")
        self._held.set()
        self._go.wait(WAIT * 10)
        token.release()

    def release(self) -> None:
        self._go.set()
        self._thread.join(WAIT)
        assert not self._thread.is_alive()


@contextmanager
def step_held(repository: Any):
    held = HeldStep(repository)
    try:
        yield held
    finally:
        held.release()


class Waiters:
    """A boundary's ``spawn``: each waiter on a thread the test can join (no context cancels it)."""

    def __init__(self) -> None:
        self.threads: list[threading.Thread] = []

    def __call__(self, target: Any, *, name: str) -> threading.Thread:
        thread = threading.Thread(target=target, name=name, daemon=True)
        self.threads.append(thread)
        thread.start()
        return thread

    def join(self) -> None:
        for thread in self.threads:
            thread.join(WAIT)
            assert not thread.is_alive(), "a waiter never finished"


def boundary(lesson: Any, kind: str = OL.AT_OPEN, *, spawn: Any = None) -> list[str]:
    return S.partial_receipts_at(lesson.vault(), lesson.repository, boundary=kind, origin=OL.DESKTOP,
                                 clock=lesson.clock(), spawn=spawn)


def debts(repository: Any) -> list[dict[str, Any]]:
    with repository.connection() as connection:
        ids = [row[0] for row in connection.execute(f"SELECT id FROM {debts_store.TABLE} ORDER BY recorded_at, id")]
        return [debts_store.get(connection, debt_id) for debt_id in ids]


def partial_rows(repository: Any, lesson_id: str) -> list[str]:
    """The boundary each of the lesson's partial receipts names, oldest first."""

    with repository.connection() as connection:
        return [str(row[0]) for row in connection.execute(
            "SELECT json_extract(receipt_json, '$.boundary') FROM lesson_partial_receipts WHERE lesson_id = ? "
            "ORDER BY seq", (lesson_id,)).fetchall()]


def cold_item(tmp_path: Path) -> Any:
    """A basic vault whose one item is a due cold retry's measurement (created a day ago, due an hour ago, on the system
    clock: a second process sees it due as well)."""

    from datetime import UTC, datetime, timedelta
    from types import SimpleNamespace

    from learnloop.clock import FrozenClock
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault
    from tests.helpers import create_basic_vault

    paths = create_basic_vault(tmp_path / "vault")
    repository = Repository(paths.sqlite_path)
    now = datetime.now(UTC).replace(microsecond=0)
    iso = lambda moment: moment.isoformat().replace("+00:00", "Z")  # noqa: E731 - the ledger's form
    task = repository.create_followup_task(
        kind="cold_retry", case_kind="misconception", case_ref="ep_ls6a", not_before=iso(now - timedelta(hours=1)),
        expires_at=iso(now + timedelta(days=30)), selected_item_id="pi_svd_define_001",
        clock=FrozenClock(now - timedelta(days=1)))
    return SimpleNamespace(paths=paths, vault=load_vault(paths.root), repository=repository, item="pi_svd_define_001",
                           lo="lo_svd_definition", task=task)


def eliciting_attempt(repository: Any, attempt_id: str) -> str:
    """An attempt on the basic vault's item with an open causal factor, as an eliciting repair answer needs; returns
    the factor's id."""

    from learnloop.clock import FrozenClock
    from tests.helpers import NOW, NOW_ISO

    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO practice_attempts(id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
            "learner_answer_md, hints_used, created_at, session_id, primed) VALUES (?, 'pi_svd_define_001', "
            "'lo_svd_definition', 'short_answer', 'independent_attempt', 'my answer', 0, ?, 'sess_ls6a', 0)",
            (attempt_id, NOW_ISO))
        connection.commit()
    hypothesis = repository.append_causal_hypothesis(
        episode_key=f"{attempt_id}:seed", attempt_id=attempt_id, learning_object_id="lo_svd_definition",
        cause_scope="learner_state", statement="The factor order was not available.",
        statement_normalized="the factor order was not available",
        applicability={"practice_item_id": "pi_svd_define_001"}, status="candidate", clock=FrozenClock(NOW))
    return repository.insert_unresolved_cause_factor(
        attempt_id=attempt_id, candidate_causes=[{"hypothesis_id": hypothesis["id"], "version": hypothesis["version"]},
                                                 {"hypothesis_id": "H_OTHER", "open_set": True}],
        algorithm_version="causal_attribution_p2", clock=FrozenClock(NOW))


def submit(env: Any, draft: Any, grade: Any = None) -> Any:
    """A live submission (a tracked entry point: the agent door, its grader unavailable, so the self-grade is used)."""

    from learnloop.ai.runtime import AIRuntimeReport
    from learnloop.attempts.attempts import SelfGradeInput, complete_attempt_with_ai_fallback

    runtime = AIRuntimeReport(status="provider_unavailable", active_provider="none")
    return complete_attempt_with_ai_fallback(
        env.vault, env.repository, draft, grade or SelfGradeInput(criterion_points={"correctness": 4}, confidence=4),
        runtime=runtime, ai_client=None)


def admissions(repository: Any) -> list[dict[str, Any]]:
    return _rows(repository, "SELECT * FROM cold_submission_admissions ORDER BY admitted_at, id")


def dispositions(repository: Any) -> list[dict[str, Any]]:
    return _rows(repository, "SELECT * FROM cold_submission_dispositions ORDER BY decided_at, id")


def _rows(repository: Any, sql: str) -> list[dict[str, Any]]:
    with repository.connection() as connection:
        cursor = connection.execute(sql)
        names = [description[0] for description in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


__all__ = ["CHILD", "HeldStep", "WAIT", "Waiters", "boundary", "child_result", "debts", "partial_rows", "start_child",
           "step_held", "admissions", "cold_item", "dispositions", "eliciting_attempt", "submit"]
