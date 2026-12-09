"""Lesson steps LS4-3 (spec_lesson_steps_background_v1 §8.1, §13.6): no receipt of a teacher or grader purpose is
``completed`` without its restorable envelope, under a fault at every write.

One paid step (a check's answer: the grader, then the teacher) is run once to count its writes; then, for each of
those writes in turn, the step runs again on a fresh copy of the same lesson and the process "dies" at that write (a
``BaseException`` raised as the statement is executed: no handler takes it, the open transaction rolls back). After
each death every completed teacher or grader receipt must name its capture and either still have it (the turn
checkpoint, the paid-result row) or have had it consumed by the transaction that published or refused it (the turn
recorded); a paid-result row is never removed, so a grade's must always be there. And a recorded turn's checkpoint is
never still kept: the publication discards it in the turn's own transaction. Then LearnLoop resumes (the answer sent
again under its id, Continue): an answer that was kept is published with no second request.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from learnloop.db import writer_fence
from learnloop.db.copies import copy_tree_with_databases
from learnloop.db.repositories import Repository
from learnloop.db.scopes import _is_write_statement
from learnloop.db.stores import lessons as store
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.lesson_steps_ls4_helpers import GRADER, TEACHER, Crash, Observed, roots
from tests.teacher_fakes import TeacherFake, check_turn, clients, plan_turn

REPLY = {"message": "Right: the roots of det(A - tI) = 0.", "requests": [
    {"action": "forecast", "forecast_kind": "lesson_step_retained", "node": "n1", "p": 0.6}]}


class _Faults:
    """Counts the writes made through this code's writable connections; dies at the ``at``-th one (0: never)."""

    def __init__(self, monkeypatch, at: int = 0) -> None:
        self.at, self.count, self.statements = at, 0, []
        for name in ("execute", "executemany"):
            real = getattr(writer_fence.FencedCursor, name)
            monkeypatch.setattr(writer_fence.FencedCursor, name, self._wrap(real))

    def _wrap(self, real):
        def call(cursor, sql, *args, **kwargs):
            if _is_write_statement(sql):
                self.count += 1
                self.statements.append(" ".join(str(sql).split())[:80])
                if self.count == self.at:
                    raise Crash(f"died at write {self.at}: {self.statements[-1]}")
            return real(cursor, sql, *args, **kwargs)

        return call


def _step(root: Path, lesson_id: str, answer: dict) -> None:
    from learnloop.ai.execution import record_model_calls

    repository = Repository.attach(root / "state.sqlite")
    fake = TeacherFake([REPLY])
    with record_model_calls(repository, owner_kind="sidecar_rpc", owner_id="ls4-3"):
        S.take_turn(load_vault(root), repository, lesson_id=lesson_id, action="answer_check", payload=answer,
                    clients=clients(fake), request_id="req_answer")


def _kept(root: Path) -> dict[str, list]:
    """The captured answers still unpublished: teacher turns (their messages) and grades (retained or validated)."""

    repository = Repository.attach(root / "state.sqlite")
    with repository.connection() as connection:
        rows = [(row[0], json.loads(row[1])) for row in connection.execute(
            "SELECT purpose, result_json FROM model_work_checkpoints")]
    return {"teacher": [stored["message"] for purpose, stored in rows if purpose == S.TURN_CHECKPOINT_PURPOSE],
            "grader": [stored for purpose, stored in rows
                       if purpose == "paid_grading_result" and stored["state"] in ("retained", "validated")]}


def _resume(root: Path, lesson_id: str, answer: dict) -> tuple[int, int, str | None]:
    """LearnLoop after the death: the answer sent again under its own id (answered from the outbox if it was recorded),
    then Continue if the lesson waits for the teacher. Returns the grader's and the teacher's requests, and the last
    message the lesson shows."""

    from learnloop.ai.execution import record_model_calls

    repository = Repository.attach(root / "state.sqlite")
    fake = TeacherFake([{"message": "A SECOND PURCHASE."}])
    with record_model_calls(repository, owner_kind="sidecar_rpc", owner_id="ls4-3-resume"):
        try:
            view = S.take_turn(load_vault(root), repository, lesson_id=lesson_id, action="answer_check",
                               payload=answer, clients=clients(fake), request_id="req_answer")
        except S.LessonError:
            view = S.view_lesson(load_vault(root), repository, lesson_id)
        if view["awaiting_teacher"]:
            view = S.take_turn(load_vault(root), repository, lesson_id=lesson_id, action="resume", payload={},
                               clients=clients(fake), request_id="req_resume")
    messages = [entry["text"] for entry in view["feed"] if entry["kind"] == "message"]
    teacher = sum(1 for purpose, _prompt in fake.prompts if purpose == TEACHER)
    return len(fake.grading_contexts), teacher, messages[-1] if messages else None


def _violations(root: Path, lesson_id: str) -> list[str]:
    repository = Repository.attach(root / "state.sqlite")
    with repository.connection() as connection:
        kept = {row[0]: json.loads(row[1]) for row in connection.execute(
            "SELECT cache_key, result_json FROM model_work_checkpoints")}
        turns = store.turns(connection, lesson_id)
    recorded = [turn["payload"].get("turn") for turn in turns if turn["action"] == TEACHER]
    # Publication consumes the envelope in its own transaction (§8.1): a recorded turn is never still kept.
    problems = [f"turn checkpoint {key}: its turn is recorded and the checkpoint is still kept"
                for key, result in kept.items() if key.startswith(S.TURN_CHECKPOINT_PURPOSE) and result in recorded]
    for receipt in roots(repository):
        if receipt["purpose"] not in (TEACHER, GRADER) or receipt["status"] != "completed":
            continue
        key = receipt["budget"].get("capture_key")
        if key is None:
            problems.append(f"{receipt['purpose']} {receipt['id']}: completed, naming no capture")
        elif key in kept:
            continue
        elif receipt["purpose"] == GRADER:
            problems.append(f"grader {receipt['id']}: completed, its paid-result row gone")
        elif json.loads(receipt["output_text"]) not in recorded:
            problems.append(f"teacher {receipt['id']}: completed, its turn neither kept nor recorded")
    return problems


@pytest.mark.slow
def test_ls4_3_no_teacher_or_grader_receipt_completes_without_its_envelope_under_a_fault_at_every_write(
        tmp_path, monkeypatch):
    lesson = Observed(tmp_path / "base", [plan_turn, check_turn()])
    lesson.step("reply", {"text": "A check, please."})
    answer = lesson.check_answer()
    base = lesson.paths.root

    def fresh(name: str) -> Path:
        copy = tmp_path / name
        copy_tree_with_databases(base, copy)
        return copy

    with monkeypatch.context() as patch:
        counting = _Faults(patch)
        clean = fresh("clean")
        _step(clean, lesson.lesson_id, answer)
    assert not _violations(clean, lesson.lesson_id)
    completed = [r["purpose"] for r in roots(Repository.attach(clean / "state.sqlite")) if r["status"] == "completed"
                 and r["purpose"] in (TEACHER, GRADER)]
    # The base lesson's two turns, then this step's grade and turn.
    assert completed.count(GRADER) == 1 and completed.count(TEACHER) == 3
    total = counting.count
    assert total > 20, counting.statements
    failures, died, resumed = [], 0, 0
    for at in range(1, total + 1):
        root = fresh(f"fault_{at}")
        with monkeypatch.context() as patch:
            faults = _Faults(patch, at)
            try:
                _step(root, lesson.lesson_id, answer)
            except Crash:
                died += 1
            except S.LessonError:
                pass  # a later write failed under a handler that reports it; the state is still checked
        where = f"write {at} ({faults.statements[at - 1] if at <= len(faults.statements) else '?'})"
        failures.extend(f"{where}: {problem}" for problem in _violations(root, lesson.lesson_id))
        # Each captured answer is resumed with no second request (review item 6).
        kept = _kept(root)
        graded, taught, last = _resume(root, lesson.lesson_id, answer)
        if kept["grader"] and graded:
            failures.append(f"{where}: a kept grade was asked for again")
        if kept["teacher"] and (taught or last != kept["teacher"][-1]):
            failures.append(f"{where}: a kept turn was bought again or not shown ({taught} requests, shown {last!r})")
        resumed += bool(kept["grader"] or kept["teacher"])
    assert died == total  # every write of the step was reached, and the process died there
    assert resumed >= 10  # deaths after a capture and before its publication, each resumed
    assert not failures, "\n".join(failures)
