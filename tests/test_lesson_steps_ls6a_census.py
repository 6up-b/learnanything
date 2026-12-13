"""Answers and lessons beside each other: no answer outside a lesson takes the lesson lock (a step held in another
process does not hold an answer up, and an answer being graded does not hold a step's admission up); every new attempt
is written through the one application step with its exposure read before the write, and every door that reaches it is
classified (an unclassified one fails); the eliciting repair answer reads its independence and inserts its report in
one transaction; and the export carries the cold-submission receipts (no learner words) and never a boundary debt.
Fakes only."""

from __future__ import annotations

import ast
import json
import threading
from contextlib import closing
from pathlib import Path

import pytest

from learnloop.attempts import attempts as A
from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput
from learnloop.teacher import step_lock as SL
from tests.lesson_steps_ls2_helpers import start_child as start_ls2_child
from tests.lesson_steps_ls2_helpers import wait_for_file
from tests.lesson_steps_ls6a_helpers import WAIT, admissions, cold_item, dispositions, eliciting_attempt, submit

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
GRADE = SelfGradeInput(criterion_points={"correctness": 4}, confidence=4)

#: The evidence doors (every function under ``src/`` that calls a door into the one application step), each with its
#: class: how exposure is decided for the evidence it writes.
DOORS = {
    # A new attempt through a grading door: decided at the door before grading and again in the application's
    # transaction (the graded door also checks once more before it applies).
    "learnloop_sidecar.handlers.practice.submit_attempt_on": "grading door (practice, Check once, cold and delayed "
    "checks, the phone host, diagnostic probes and placement through the practice RPC)",
    "learnloop_sidecar.handlers.practice._record_empty_stuck": "grading door (an empty stuck answer)",
    "learnloop_sidecar.handlers.inline_checks.check_submit_inline": "grading door (the inline check)",
    "learnloop_sidecar.handlers.pads._hand_to_attempt": "grading door (a pad block)",
    "learnloop_sidecar.handlers.workbench.workbench_submit": "grading door (the workbench)",
    "learnloop_sidecar.handlers.practice.submit_attempt": "grading door (the practice RPC)",
    "learnloop.tui.screens.feedback.FeedbackScreen._submit": "grading door (the TUI)",
    "learnloop.tui.screens.practice.PracticeScreen.submit_stuck_empty": "grading door (the TUI's empty stuck answer)",
    "learnloop.cli.app.attempt": "grading door (the CLI; its validate_attempt_draft preflight is not a submission)",
    "learnloop.attempts.attempts._complete_attempt_with_agent_fallback": "grading door (inner: the self-grade fallback)",
    "learnloop.attempts.attempts._complete_attempt_with_agent_required": "grading door (inner)",
    "learnloop.attempts.attempts._complete_blind_graded_attempt": "grading door (inner: the graded door's own check)",
    "learnloop.attempts.attempts._try_deterministic_grade": "grading door (inner: a deterministic grade)",
    "learnloop.attempts.attempts.complete_self_graded_attempt": "grading door (inner: an empty stuck answer)",
    "learnloop.attempts.attempts.complete_codex_graded_attempt": "grading door (the application step)",
    "learnloop.attempts.attempts.complete_empty_stuck_attempt": "grading door (the application step)",
    # Exam: an immutable saved answer at Next, applied at Finish, each in its own transaction, window bounded at it.
    "learnloop.goals.exam_session._apply_and_complete": "exam Finish (window bounded at each answer's instant)",
    # Teach-back: one attempt for the transcript, decided at application.
    "learnloop.tutor.teach_back._grade_and_apply_transcript": "teach-back grading (at application)",
    # A lesson's own check and probe answers: attempts inside the lesson's step, decided after grading.
    "learnloop.teacher.checks.record_answered_check": "a lesson's check answer (inside its step)",
    "learnloop.teacher.probes.record_answer": "a lesson's probe answer (inside its step, with its overlap row)",
    # Historical writers: bounded windows at their own instants, or existing evidence.
    "learnloop.goals.exam_seeding.seed_exam_attempts": "exam seeding (historical, bounded at its own instant)",
    "learnloop.attempts.observations._emit_attempt": "an observation import (historical)",
    "learnloop.content.authoring.rung_variants.request_rung_variant": "self-report (a rung-variant request)",
    "learnloop.learner.recall_calibration._attempt": "a measurement correction (recall calibration)",
    "learnloop.sim.runner._simulate_one_attempt": "a simulation",
    "learnloop.sim.diagnostic_validation._submit_response": "a simulation",
    "learnloop.attempts.attempts.replay_existing_attempt": "replay (historical priming and knowledge kept)",
    "learnloop.attempts.attempts.apply_attempt": "the application step itself",
}
DOOR_CALLS = frozenset({
    "apply_attempt", "_apply_attempt_in_transaction", "complete_attempt_with_ai_fallback",
    "complete_attempt_with_codex_fallback", "complete_attempt_with_ai_required", "complete_attempt_with_codex_required",
    "complete_self_graded_attempt", "complete_empty_stuck_attempt", "complete_codex_graded_attempt",
    "submit_attempt_on"})
#: Modules on an answer's way that must never take the lesson lock.
ANSWER_MODULES = (
    "learnloop_sidecar/handlers/practice.py", "learnloop_sidecar/handlers/inline_checks.py",
    "learnloop_sidecar/handlers/pads.py", "learnloop_sidecar/handlers/workbench.py",
    "learnloop_sidecar/handlers/exams.py", "learnloop_sidecar/handlers/teach_back.py",
    "learnloop_sidecar/handlers/feedback.py", "learnloop/goals/exam_session.py", "learnloop/tutor/teach_back.py",
    "learnloop/diagnosis/causal_attribution.py", "learnloop/tui/screens/practice.py", "learnloop/tui/screens/feedback.py",
)


def _callers(names: frozenset[str]) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in sorted(SRC.rglob("*.py")):
        module = ".".join(path.relative_to(SRC).with_suffix("").parts)
        tree = ast.parse(path.read_text(encoding="utf-8"))

        def visit(node, owner, module=module):
            for child in ast.iter_child_nodes(node):
                name = owner
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and owner is None:
                    name = child.name
                elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and isinstance(node, ast.ClassDef):
                    name = f"{owner}.{child.name}"
                if isinstance(child, ast.Call):
                    func = child.func
                    called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
                    if called in names:
                        found.setdefault(called, set()).add(f"{module}.{owner}")
                visit(child, name, module)

        visit(tree, None)
    return found


def test_every_evidence_door_is_classified():
    callers = set().union(*_callers(DOOR_CALLS).values())
    assert callers - set(DOORS) == set(), "unclassified evidence doors: classify each in DOORS"
    assert set(DOORS) - callers - {"learnloop.attempts.attempts.apply_attempt"} == set(), "a classified door is gone"


def test_every_new_attempt_is_written_by_the_one_application_step_with_its_exposure_read_before_the_write():
    callers = _callers(frozenset({"record_attempt_outcome", "_persist_attempt_application",
                                  "_apply_attempt_in_transaction", "insert_practice_attempt"}))
    assert callers["record_attempt_outcome"] == {"learnloop.attempts.attempts._persist_attempt_application"}
    assert callers["_persist_attempt_application"] == {"learnloop.attempts.attempts._apply_attempt_in_transaction"}
    assert callers["_apply_attempt_in_transaction"] == {"learnloop.attempts.attempts.apply_attempt"}
    assert "insert_practice_attempt" not in callers  # the non-transactional insert has no production caller
    tree = ast.parse((SRC / "learnloop/attempts/attempts.py").read_text(encoding="utf-8"))
    step = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                and node.name == "_apply_attempt_in_transaction")
    lines = {getattr(call.func, "id", getattr(call.func, "attr", None)): call.lineno
             for call in ast.walk(step) if isinstance(call, ast.Call)}
    # The exposure reads (auto-prime, the delayed check's exposure, and the eligibility decision inside the
    # computation) all come before the persisted rows. The delayed check's exposure is read through the wrapper that
    # also records whether unopened lesson replies decided it; the wrapper reads the exposure itself.
    assert lines["auto_primed_draft"] < lines["primed_and_recorded"] < lines["compute_attempt_application"] \
        < lines["_persist_attempt_application"]
    exposure_module = ast.parse((SRC / "learnloop/attempts/delayed_check_exposure.py").read_text(encoding="utf-8"))
    wrapper = next(node for node in exposure_module.body if isinstance(node, ast.FunctionDef)
                   and node.name == "primed_and_recorded")
    assert "primed_if_exposed" in {getattr(call.func, "id", None) for call in ast.walk(wrapper)
                                   if isinstance(call, ast.Call)}


def test_no_module_on_an_answers_way_takes_the_lesson_lock():
    for relative in ANSWER_MODULES:
        tree = ast.parse((SRC / relative).read_text(encoding="utf-8"))
        imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                    and node.module == "learnloop.teacher" for alias in node.names}
        imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
        assert "step_lock" not in imported and "learnloop.teacher.step_lock" not in imported, relative
    for path in sorted((SRC / "learnloop" / "attempts").glob("*.py")):
        assert "step_lock" not in {node.module.rsplit(".", 1)[-1] for node in ast.walk(ast.parse(path.read_text()))
                                   if isinstance(node, ast.ImportFrom) and node.module}, path.name


@pytest.fixture
def lock_calls(monkeypatch):
    """Every lesson-lock and admission-lock call made on this test's threads."""

    calls: list[str] = []
    real_acquire, real_admission = SL.acquire, SL.admission

    def acquire(*args, **kwargs):
        calls.append(f"acquire:{kwargs.get('kind')}")
        return real_acquire(*args, **kwargs)

    def admission(*args, **kwargs):
        calls.append("admission")
        return real_admission(*args, **kwargs)

    monkeypatch.setattr(SL, "acquire", acquire)
    monkeypatch.setattr(SL, "admission", admission)
    return calls


def test_answers_complete_beside_a_step_held_in_another_process_without_the_lesson_lock(tmp_path, lock_calls):
    from learnloop.diagnosis.causal_attribution import record_eliciting_response
    from learnloop.goals.exam_session import finish_exam, record_exam_answer
    from learnloop.clock import FrozenClock
    from tests.exam_session_helpers import _grade, _reserved_and_started
    from tests.helpers import NOW

    env = cold_item(tmp_path)
    exam_vault, exam_repository, session = _reserved_and_started(tmp_path / "exam")
    marker, release = tmp_path / "held", tmp_path / "release"
    holders = [start_ls2_child("hold", db=str(repository.sqlite_path), marker=str(marker.with_suffix(f".{n}")),
                               release=str(release))
               for n, repository in enumerate((env.repository, exam_repository))]
    try:
        for n, holder in enumerate(holders):
            wait_for_file(marker.with_suffix(f".{n}"), holder)
        assert SL.running_step(env.repository.sqlite_path) is not None
        # A practice submission (a cold one: its record is written too) and an empty stuck answer.
        submit(env, AttemptDraft(practice_item_id=env.item, learner_answer_md="An answer.",
                                 submission_id="sub_beside"))
        A.complete_empty_stuck_attempt(env.vault, env.repository, AttemptDraft(
            practice_item_id=env.item, learner_answer_md="", declared_stuck=True, submission_id="sub_stuck"))
        # An eliciting repair answer.
        eliciting_attempt(env.repository, "att_elicit_beside")
        record_eliciting_response(env.vault, env.repository, attempt_id="att_elicit_beside", suggestion_index=0,
                                  response_md="Because the factors are orthogonal.")
        # An exam's Next and Finish.
        for item in session["item_order"]:
            record_exam_answer(exam_vault, exam_repository, session["session_id"], item, answer_md="A",
                               resolved_grade=_grade(3))
        finish_exam(exam_vault, exam_repository, session["session_id"], clock=FrozenClock(NOW))
    finally:
        release.write_text("go", encoding="utf-8")
        for holder in holders:
            holder.communicate(timeout=WAIT)
    assert lock_calls == [], f"an answer took the lesson lock: {lock_calls}"
    assert len(dispositions(env.repository)) == 1
    assert exam_repository.exam_session(session["session_id"])["status"] == "completed"


def test_a_step_is_admitted_at_once_while_an_answer_is_being_graded(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    admitted: list[bool] = []
    real = A.calculate_rubric_score

    def grading(*args, **kwargs):
        def admit():
            token = SL.acquire_admitted(env.repository, wait_s=0, kind="lesson.turn", lesson_id="les_beside")
            admitted.append(True)
            token.release()

        thread = threading.Thread(target=admit)
        thread.start()
        thread.join(WAIT)
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "calculate_rubric_score", grading)
    A.complete_self_graded_attempt(env.vault, env.repository, AttemptDraft(
        practice_item_id=env.item, learner_answer_md="An answer.", submission_id="sub_graded"), GRADE)
    assert admitted == [True]


def test_the_eliciting_answer_reads_its_independence_and_inserts_its_report_in_one_transaction(tmp_path, monkeypatch):
    from learnloop.attempts import reveal_ledger
    from learnloop.diagnosis.causal_attribution import record_eliciting_response

    env = cold_item(tmp_path)
    eliciting_attempt(env.repository, "att_elicit")
    seen: list[tuple[str, bool, int | None]] = []
    real_read = reveal_ledger.production_admissibility
    real_insert = env.repository.insert_causal_attribution_report

    def transaction() -> int | None:
        pinned = getattr(env.repository._pin, "connection", None)
        return id(pinned) if env.repository.in_atomic() else None

    def read(*args, **kwargs):
        seen.append(("read", env.repository.in_atomic(), transaction()))
        return real_read(*args, **kwargs)

    def insert(*args, **kwargs):
        seen.append(("insert", env.repository.in_atomic(), transaction()))
        return real_insert(*args, **kwargs)

    monkeypatch.setattr(reveal_ledger, "production_admissibility", read)
    monkeypatch.setattr(env.repository, "insert_causal_attribution_report", insert)
    record_eliciting_response(env.vault, env.repository, attempt_id="att_elicit", suggestion_index=0,
                              response_md="Because the factors are orthogonal.")
    (read_kind, read_in, read_tx), (insert_kind, insert_in, insert_tx) = seen
    assert (read_kind, insert_kind) == ("read", "insert") and read_in and insert_in
    assert read_tx is not None and read_tx == insert_tx


def test_the_export_carries_the_cold_submission_receipts_without_words_and_never_a_boundary_debt(tmp_path):
    from learnloop.db.connection import connect
    from learnloop.db.copies import backup_database
    from learnloop.substrate.dataset import export_dataset
    from learnloop.teacher import boundary_debts as BD

    env = cold_item(tmp_path)
    words = "Unmistakable learner words about U and V."
    submit(env, AttemptDraft(practice_item_id=env.item, learner_answer_md=words, submission_id="sub_export"))
    debt = BD.record(env.repository, boundary="open", origin="desktop")
    out = tmp_path / "export"
    export_dataset(env.repository.sqlite_path, out)
    admitted = [json.loads(line) for line in (out / "cold_submission_admissions.jsonl").read_text().splitlines()]
    decided = [json.loads(line) for line in (out / "cold_submission_dispositions.jsonl").read_text().splitlines()]
    assert [row["submission_id"] for row in admitted] == ["sub_export"]
    assert [row["admission_id"] for row in decided] == [admitted[0]["id"]]
    assert not (out / "lesson_boundary_debts.jsonl").exists()
    for path in sorted(out.rglob("*.jsonl")):
        if path.name.startswith("cold_submission_"):
            assert words not in path.read_text(encoding="utf-8"), path.name
        assert debt not in path.read_text(encoding="utf-8"), path.name
    # A database backup keeps all three, as the export's own snapshot does.
    copy = tmp_path / "backup.sqlite"
    backup_database(env.repository.sqlite_path, copy)
    for database in (copy, out / "snapshot.sqlite"):
        with closing(connect(database, read_only=True)) as connection:
            counts = [connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in (
                "cold_submission_admissions", "cold_submission_dispositions", "lesson_boundary_debts")]
        assert counts == [1, 1, 1], database.name
    assert len(admissions(env.repository)) == 1


@pytest.mark.parametrize("action", ["answer_check", "answer_probe"])
def test_a_lessons_own_answer_from_a_second_window_while_a_step_runs_is_lesson_busy(tmp_path, monkeypatch, action):
    """A lesson's own answers stay lesson steps: beside a running step they are refused, nothing written (a stale one
    is returned by its binding check: ``test_lesson_steps_ls3_table``'s ``answer_check-refusal`` and
    ``answer_probe-refusal`` cells)."""

    from learnloop.teacher import service as S
    from tests.lesson_steps_ls6a_helpers import step_held
    from tests.teacher_fakes import TeacherFake, clients
    from tests.teacher_te8a_helpers import open_lesson

    lesson = open_lesson(tmp_path, monkeypatch)
    with step_held(lesson.repository):
        with pytest.raises(S.LessonError) as refused:
            S.take_turn(lesson.vault(), lesson.repository, lesson_id=lesson.lesson_id, action=action,
                        payload={"text": "My answer."}, clients=clients(TeacherFake([])), clock=lesson.clock())
    assert refused.value.code == "lesson_busy"
