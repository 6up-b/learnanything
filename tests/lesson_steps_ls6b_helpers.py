"""Shared by the submission-record and evidence-order tests: reading the new tables, the switch that stubs capture out
(the arm the differential proof compares with), a deterministic clock and id stream (so authoritative ids are compared
as they are, never normalized), every table that existed before the record tables as rows, and the journeys the
differential proof runs (each through the code's real entry points, fakes for every model)."""

from __future__ import annotations

import random
import uuid
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import learnloop.clock as clock_module
import learnloop.ids as ids_module
from learnloop.attempts import evidence_capture
from learnloop.db import evidence_order
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault
from tests.helpers import create_basic_vault

#: The journeys' instant (every clock read and every id's time).
FIXED = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
RECORDS = "evidence_submissions"
HELP = "evidence_submission_help"
APPLICATIONS = "evidence_submission_applications"
NEW_TABLES = frozenset({RECORDS, HELP, APPLICATIONS})
NEW_COLUMNS = frozenset({evidence_order.COLUMN, "evidence_submission_id"})
ITEM, LO = "pi_svd_define_001", "lo_svd_definition"


def rows(repository: Any, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with repository.connection() as connection:
        cursor = connection.execute(sql, params)
        names = [description[0] for description in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def records(repository: Any) -> list[dict[str, Any]]:
    return rows(repository, f"SELECT * FROM {RECORDS} ORDER BY finalized_at, id")


def applications(repository: Any) -> list[dict[str, Any]]:
    return rows(repository, f"SELECT * FROM {APPLICATIONS} ORDER BY applied_position, owner_id")


def help_rows(repository: Any) -> list[dict[str, Any]]:
    return rows(repository, f"SELECT * FROM {HELP} ORDER BY submission_id, help_kind, help_id")


def stub_capture(monkeypatch: Any) -> None:
    """The test switch: every capture entry point writes nothing and returns what a skipped capture returns, and no
    ordered insert takes a place. The arm the differential proof compares the landed code with."""

    from learnloop.goals import exam_session
    from learnloop.tutor import teach_back

    monkeypatch.setattr(evidence_order, "NEXT", "NULL")
    monkeypatch.setattr(evidence_capture, "at_practice_door", lambda vault, repository, draft, **_: draft)
    for name in ("at_self_grade_freeze", "at_exam_answer", "staged_exam_record", "at_teach_back_close",
                 "at_lesson_check", "at_lesson_probe", "at_eliciting_response", "link_application"):
        monkeypatch.setattr(evidence_capture, name, lambda *args, **kwargs: None)
    monkeypatch.setattr(exam_session, "capture_exam_answer", lambda *args, **kwargs: None)
    monkeypatch.setattr(exam_session, "staged_exam_record", lambda *args, **kwargs: None)
    monkeypatch.setattr(teach_back, "capture_teach_back_close", lambda *args, **kwargs: None)


def deterministic(monkeypatch: Any, *, seed: int = 1729) -> None:
    """Every system clock read at :data:`FIXED`, and :func:`learnloop.ids.new_ulid` restarted from a seeded source:
    two runs that draw the same authoritative ids in the same order get the same ids."""

    source = random.Random(seed)
    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: FIXED)
    monkeypatch.setattr(ids_module, "_wall_clock_ms", lambda: int(FIXED.timestamp() * 1000))
    monkeypatch.setattr(ids_module, "secrets", SimpleNamespace(randbits=source.getrandbits))
    monkeypatch.setattr(ids_module, "_last_timestamp_ms", -1)
    monkeypatch.setattr(ids_module, "_last_randomness", 0)
    # The streams of their own (decision records, repeat receipts, the submission records) restart too.
    from learnloop import provenance
    from learnloop.adaptive_difficulty import repeat_receipts

    for owner, name, offset in ((provenance, "_RECORD_IDS", 1), (repeat_receipts, "_RECEIPT_IDS", 2),
                                (evidence_capture, "_IDS", 3)):
        monkeypatch.setattr(owner, name, _seeded_stream(seed + offset))
    # Stamps and ids taken outside the injected clock and the ULID streams: a decision record's instant, a model
    # call's receipt id and instants, a paid answer's checkpoint instant.
    from learnloop.ai import execution
    from learnloop.db.stores import model_calls

    monkeypatch.setattr(provenance, "datetime", _FrozenDatetime)
    monkeypatch.setattr(execution, "datetime", _FrozenDatetime)
    monkeypatch.setattr(model_calls, "datetime", _FrozenDatetime)
    calls = random.Random(seed + 4)
    monkeypatch.setattr(execution, "uuid4", lambda: uuid.UUID(int=calls.getrandbits(128)))


class _FrozenDatetime(datetime):
    @classmethod
    def now(cls, tz: Any = None) -> datetime:  # type: ignore[override]
        return FIXED if tz is not None else FIXED.replace(tzinfo=None)


def _seeded_stream(seed: int) -> ids_module.UlidStream:
    stream = ids_module.UlidStream()
    stream._random = random.Random(seed)  # type: ignore[assignment]  # a test's seeded source for the same stream
    return stream


def pre_record_tables(sqlite_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Every table that existed before the record tables, every row, every column but the two the order and the
    admission's record added: what capture must leave exactly as the stub does."""

    with closing(connect(sqlite_path, read_only=True)) as connection:
        tables = [str(row[0]) for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        out: dict[str, list[tuple[Any, ...]]] = {}
        for table in tables:
            if table in NEW_TABLES:
                continue
            columns = [str(row[1]) for row in connection.execute(f'PRAGMA table_info("{table}")')
                       if str(row[1]) not in NEW_COLUMNS]
            listed = ", ".join(f'"{column}"' for column in columns)
            out[table] = sorted((tuple(row) for row in connection.execute(f'SELECT {listed} FROM "{table}"')),
                                key=repr)
        return out


# -- A second process --------------------------------------------------------------------------------------------------

CHILD = r"""
import json, sys, time
from pathlib import Path

from learnloop.db.repositories import Repository

job = json.loads(sys.argv[1])
repository = Repository.attach(Path(job["db"]))
event = {"id": job["id"], "practice_item_id": job["item"], "learning_object_id": job.get("lo"),
         "source_kind": "tutor_answer", "amount": 0.5, "basis": "lesson:les_child"}
if job["op"] == "insert":
    # Another process's display: its marker, then its row (which waits for any writer holding the lock).
    Path(job["marker"]).write_text("inserting", encoding="utf-8")
    repository.insert_reveal_event(event)
elif job["op"] == "hold":
    # A transaction that places its row, then holds the write lock until the test lets it commit.
    with repository.atomic():
        repository.insert_reveal_event(event)
        Path(job["marker"]).write_text("holding", encoding="utf-8")
        go = Path(job["go"])
        deadline = time.monotonic() + 120
        while not go.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
print(json.dumps(True))
"""


def start_child(op: str, **job: Any) -> Any:
    import json
    import os
    import subprocess
    import sys

    repo = Path(__file__).resolve().parents[1]
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join([str(repo), str(repo / "src"), environment.get("PYTHONPATH", "")])
    return subprocess.Popen([sys.executable, "-c", CHILD, json.dumps({"op": op, **job})], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=environment, cwd=str(repo))


def child_done(child: Any) -> None:
    _out, err = child.communicate(timeout=240)
    assert child.returncode == 0, err[-4000:]


# -- Journeys -----------------------------------------------------------------------------------------------------------


def _iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def basic(tmp_path: Path) -> SimpleNamespace:
    paths = create_basic_vault(tmp_path / "vault")
    return SimpleNamespace(paths=paths, root=paths.root, vault=load_vault(paths.root),
                           repository=Repository(paths.sqlite_path))


def due_cold_task(env: SimpleNamespace) -> dict[str, Any]:
    return env.repository.create_followup_task(
        kind="cold_retry", case_kind="misconception", case_ref="ep_ls6b", not_before=_iso(FIXED - timedelta(hours=1)),
        expires_at=_iso(FIXED + timedelta(days=30)), selected_item_id=ITEM,
        clock=clock_module.FrozenClock(FIXED - timedelta(days=1)))


def live_submit(env: SimpleNamespace, draft: Any, grade: Any = None) -> Any:
    """A live submission through the tracked agent door, its grader unavailable (the self-grade is used)."""

    from learnloop.ai.runtime import AIRuntimeReport
    from learnloop.attempts.attempts import SelfGradeInput, complete_attempt_with_ai_fallback

    return complete_attempt_with_ai_fallback(
        env.vault, env.repository, draft, grade or SelfGradeInput(criterion_points={"correctness": 4}, confidence=4),
        runtime=AIRuntimeReport(status="provider_unavailable", active_provider="none"), ai_client=None)


def _outcome(call: Callable[[], Any]) -> str:
    try:
        return "ok:" + repr(call())
    except Exception as error:  # noqa: BLE001 - the error is part of what the two arms must share
        return f"error:{type(error).__name__}:{error}"


def journey_cold_answered(tmp_path: Path) -> list[str]:
    from learnloop.attempts.attempts import AttemptDraft

    env = basic(tmp_path)
    due_cold_task(env)
    return [_outcome(lambda: live_submit(env, AttemptDraft(
        practice_item_id=ITEM, learner_answer_md="U Sigma V transpose", submission_id="sub_cold",
        entry_surface="desktop_practice")))]


def journey_cold_refused_then_unkeyed(tmp_path: Path) -> list[str]:
    from learnloop.attempts.attempts import AttemptDraft

    env = basic(tmp_path)
    due_cold_task(env)
    env.repository.insert_reveal_event({"practice_item_id": ITEM, "learning_object_id": LO,
                                        "source_kind": "tutor_answer", "amount": 1.0, "basis": "lesson:les_x"})
    refused = _outcome(lambda: live_submit(env, AttemptDraft(
        practice_item_id=ITEM, learner_answer_md="U Sigma V transpose", submission_id="sub_refused",
        entry_surface="desktop_practice")))
    unkeyed = _outcome(lambda: live_submit(env, AttemptDraft(
        practice_item_id=ITEM, learner_answer_md="an answer with no key", entry_surface="cli")))
    return [refused, unkeyed]


def journey_exam_sitting(tmp_path: Path) -> list[str]:
    from learnloop.goals.exam_session import finish_exam, queue_exam_answer, record_exam_answer
    from tests.exam_session_helpers import _grade, _reserved_and_started

    vault, repository, session = _reserved_and_started(tmp_path)
    session_id = session["session_id"]
    out = [_outcome(lambda: queue_exam_answer(vault, repository, session_id, "pi_exam_a", answer_md="A"))]
    out.append(_outcome(lambda: record_exam_answer(vault, repository, session_id, "pi_exam_a", answer_md="A",
                                                   resolved_grade=_grade(4))))
    out.append(_outcome(lambda: record_exam_answer(vault, repository, session_id, "pi_exam_b", answer_md="B",
                                                   resolved_grade=_grade(2))))
    out.append(_outcome(lambda: finish_exam(vault, repository, session_id,
                                            clock=clock_module.FrozenClock(FIXED))))
    return out


def journey_eliciting(tmp_path: Path) -> list[str]:
    from learnloop.diagnosis.causal_attribution import record_eliciting_response
    from tests.lesson_steps_ls6a_helpers import eliciting_attempt

    env = basic(tmp_path)
    eliciting_attempt(env.repository, "att_eliciting")
    return [_outcome(lambda: record_eliciting_response(env.vault, env.repository, attempt_id="att_eliciting",
                                                       suggestion_index=0, response_md="Because the order matters."))]


def journey_exam_seeding(tmp_path: Path) -> list[str]:
    from learnloop.goals.exam_seeding import seed_exam_attempts
    from tests.exam_seeding_helpers import _exam_vault, _outcomes

    _root, loaded, repository = _exam_vault(tmp_path)
    return [_outcome(lambda: seed_exam_attempts(loaded, repository, outcomes=_outcomes()).seeded_count)]


def journey_lesson_check(tmp_path: Path) -> list[str]:
    from learnloop.teacher import service as S
    from tests.lesson_steps_ls3_helpers import Lesson
    from tests.teacher_fakes import check_turn

    lesson = Lesson(tmp_path, [check_turn(), {"message": "Noted."}])
    state = S.load_state(lesson.repository, lesson.lesson_id)
    ref = (state.open_check or {}).get("check_ref")
    return [_outcome(lambda: sorted(lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"})))]


def journey_lesson_probe(tmp_path: Path) -> list[str]:
    from tests.teacher_fakes import close_turn
    from tests.teacher_te2_probes_helpers import _Lesson, probe_turn

    lesson = _Lesson(tmp_path, [probe_turn])
    lesson.generate()
    lesson.look()
    return [_outcome(lambda: sorted(lesson.act("answer_probe", {"answer": "(1, 0) by three"},
                                               turns=[close_turn()])))]


def journey_self_grade_freeze(tmp_path: Path) -> list[str]:
    from tests.not_right_now_helpers import call, sidecar

    env = basic(tmp_path)
    ctx = sidecar(env.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    key, answer = "sub_frozen", "U Sigma V transpose"
    out = [_outcome(lambda: call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": ITEM,
                                                              "answerMd": answer, "submissionId": key}))]
    disclosure = {"sessionId": session_id, "practiceItemId": ITEM, "submissionId": key, "answerMd": answer}
    out.append(_outcome(lambda: call(ctx, "record_self_grade_disclosure", disclosure)))
    out.append(_outcome(lambda: call(ctx, "record_self_grade_disclosure", {**disclosure, "displayId": "display_1"})))
    out.append(_outcome(lambda: sorted(call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": ITEM, "answerMd": answer, "attemptType": "independent_attempt",
        "hintsUsed": 0, "selfGrade": {"criterionPoints": {"correctness": 4}, "confidence": 4},
        "submissionId": key}).items())))
    return out


def _teach_back_client() -> Any:
    from learnloop.attempts.ai_contracts import GradingProposal
    from learnloop.tutor.ai_contracts import TeachBackQuestion
    from tests.structured_ai import JointGraderAlsoBlind, StructuredClientFake

    class TeachBackFake(JointGraderAlsoBlind, StructuredClientFake):
        """Canned naive-student questions and full points on every asked criterion."""

        provider_name = "fake_teach_back"
        provider_type = "fake"
        model = "fake-model"

        def run_teach_back_question(self, context: Any) -> Any:
            return TeachBackQuestion(question_md=f"Wait, why {context.criterion_id}?")

        def run_grading_proposal(self, context: Any) -> Any:
            criteria = context.rubric["criteria"]
            return GradingProposal.model_validate({
                "attempt_id": context.attempt_id, "practice_item_id": context.practice_item_id,
                "rubric_score": max(0, min(4, int(round(sum(float(c["points"]) for c in criteria))))),
                "criterion_evidence": [{"criterion_id": c["id"], "points_awarded": float(c["points"]),
                                        "evidence": "Covered."} for c in criteria],
                "fatal_errors": [], "error_attributions": [], "grader_confidence": 0.9})

    return TeachBackFake()


def journey_teach_back(tmp_path: Path) -> list[str]:
    from learnloop.tutor.teach_back import begin_teach_back, finish_teach_back, next_question, record_answer
    from tests.teach_back_helpers import TEACH_ITEM_ID, _setup

    _root, vault, repository = _setup(tmp_path)
    client = _teach_back_client()
    clock = clock_module.FrozenClock(FIXED)
    state = begin_teach_back(vault, repository, vault.practice_items[TEACH_ITEM_ID],
                             opening_md="SVD factors any matrix into rotate, scale, rotate.", clock=clock)
    for answer in ("Because the singular values are nonnegative.", "U and V are orthogonal."):
        state, _question = next_question(vault, state, client)
        record_answer(state, answer)
    return [_outcome(lambda: finish_teach_back(vault, repository, state, client, conversation_id="conv_ls6b",
                                               clock=clock).attempt)]


JOURNEYS: dict[str, Callable[[Path], list[str]]] = {
    "teach_back": journey_teach_back,
    "cold_answered": journey_cold_answered,
    "cold_refused_then_unkeyed": journey_cold_refused_then_unkeyed,
    "exam_sitting": journey_exam_sitting,
    "eliciting": journey_eliciting,
    "exam_seeding": journey_exam_seeding,
    "lesson_check": journey_lesson_check,
    "lesson_probe": journey_lesson_probe,
    "self_grade_freeze": journey_self_grade_freeze,
}


def first_difference(left: dict[str, list[tuple[Any, ...]]],
                     right: dict[str, list[tuple[Any, ...]]]) -> str | None:
    """The first differing table, with its first differing row pair (for an assertion's message)."""

    for table in sorted(set(left) | set(right)):
        if left.get(table) != right.get(table):
            pairs = [(a, b) for a, b in zip(left.get(table, []), right.get(table, []), strict=False) if a != b]
            return f"{table}: {pairs[:1] or (len(left.get(table, [])), len(right.get(table, [])))}"
    return None


__all__ = ["APPLICATIONS", "CHILD", "child_done", "first_difference", "start_child", "FIXED", "HELP", "ITEM", "JOURNEYS", "LO", "NEW_COLUMNS", "NEW_TABLES", "RECORDS",
           "applications", "basic", "deterministic", "due_cold_task", "help_rows", "live_submit",
           "pre_record_tables", "records", "rows", "stub_capture"]
