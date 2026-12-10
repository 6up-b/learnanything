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

    from learnloop.tutor import teach_back

    monkeypatch.setattr(evidence_order, "NEXT", "NULL")
    monkeypatch.setattr(evidence_capture, "at_practice_door", lambda vault, repository, draft, **_: draft)
    for name in ("at_self_grade_freeze", "at_teach_back_close", "at_lesson_check", "at_lesson_probe"):
        monkeypatch.setattr(evidence_capture, name, lambda *args, **kwargs: None)
    monkeypatch.setattr(teach_back, "capture_teach_back_close", lambda *args, **kwargs: None)


def deterministic(monkeypatch: Any, *, seed: int = 1729) -> None:
    """Every system clock read at :data:`FIXED`, :func:`learnloop.ids.new_ulid` restarted from a seeded source
    (``normalize_helpers.seed_ids``) and the streams of their own restarted too: two runs that draw the same
    authoritative ids in the same order get the same ids."""

    from tests.normalize_helpers import seed_ids

    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: FIXED)
    seed_ids(monkeypatch)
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
    # A sidecar's background threads (post-attempt work, figure prefetch) draw ids whenever the scheduler runs them:
    # the post-attempt work waits for its request instead, and a background job runs where it is started.
    from learnloop_sidecar.background_jobs import BackgroundJobs
    from learnloop_sidecar.context import SidecarContext

    original_load = SidecarContext.load

    def load_without_workers(self: Any, *args: Any, **kwargs: Any) -> Any:
        self.post_attempt_worker.autostart = False
        return original_load(self, *args, **kwargs)

    def spawn_inline(self: Any, target: Any, *, name: str, epoch: Any = None) -> Any:
        import threading

        target()
        return threading.current_thread()

    monkeypatch.setattr(SidecarContext, "load", load_without_workers)
    monkeypatch.setattr(BackgroundJobs, "spawn", spawn_inline)
    # A hint's delivery measures its own latency on the monotonic clock: held still, both runs measure the same.
    from learnloop.hints import chooser as hint_chooser
    from learnloop.hints import service as hint_service

    for module in (hint_service, hint_chooser):
        monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=lambda: 0.0, perf_counter=lambda: 0.0))
    monkeypatch.setattr(execution, "datetime", _FrozenDatetime)
    monkeypatch.setattr(model_calls, "datetime", _FrozenDatetime)
    from learnloop.db.stores import judgments as judgment_store

    if hasattr(judgment_store, "datetime"):
        monkeypatch.setattr(judgment_store, "datetime", _FrozenDatetime)
    from learnloop.db.stores import judgments

    calls = random.Random(seed + 4)
    for module in (execution, judgments):
        monkeypatch.setattr(module, "uuid4", lambda: uuid.UUID(int=calls.getrandbits(128)))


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
    """A step's whole returned value (or its error), as text: the two arms must return the same values, not only the
    same keys."""

    try:
        return "ok:" + repr(call())
    except Exception as error:  # noqa: BLE001 - the error is part of what the two arms must share
        return f"error:{type(error).__name__}:{error}"


def _vault_db(directory: Path) -> Path:
    return directory / "vault" / "state.sqlite"


def journey_cold_answered(directory: Path, patch: Any) -> list[str]:
    from learnloop.attempts.attempts import AttemptDraft

    env = basic(directory)
    due_cold_task(env)
    return [_outcome(lambda: live_submit(env, AttemptDraft(
        practice_item_id=ITEM, learner_answer_md="U Sigma V transpose", submission_id="sub_cold",
        entry_surface="desktop_practice")))]


def journey_cold_refused_then_unkeyed(directory: Path, patch: Any) -> list[str]:
    from learnloop.attempts.attempts import AttemptDraft

    env = basic(directory)
    due_cold_task(env)
    env.repository.insert_reveal_event({"practice_item_id": ITEM, "learning_object_id": LO,
                                        "source_kind": "tutor_answer", "amount": 1.0, "basis": "lesson:les_x"})
    refused = _outcome(lambda: live_submit(env, AttemptDraft(
        practice_item_id=ITEM, learner_answer_md="U Sigma V transpose", submission_id="sub_refused",
        entry_surface="desktop_practice")))
    unkeyed = _outcome(lambda: live_submit(env, AttemptDraft(
        practice_item_id=ITEM, learner_answer_md="an answer with no key", entry_surface="cli")))
    return [refused, unkeyed]


def journey_lesson_check(directory: Path, patch: Any) -> list[str]:
    from learnloop.teacher import service as S
    from tests.lesson_steps_ls3_helpers import Lesson
    from tests.teacher_fakes import check_turn

    lesson = Lesson(directory, [check_turn(), {"message": "Noted."}])
    state = S.load_state(lesson.repository, lesson.lesson_id)
    ref = (state.open_check or {}).get("check_ref")
    return [_outcome(lambda: lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"}))]


def journey_lesson_probe(directory: Path, patch: Any) -> list[str]:
    from tests.teacher_fakes import close_turn
    from tests.teacher_te2_probes_helpers import _Lesson, probe_turn

    lesson = _Lesson(directory, [probe_turn])
    lesson.generate()
    lesson.look()
    return [_outcome(lambda: lesson.act("answer_probe", {"answer": "(1, 0) by three"}, turns=[close_turn()]))]


def journey_self_grade_freeze(directory: Path, patch: Any) -> list[str]:
    from tests.not_right_now_helpers import call, sidecar

    env = basic(directory)
    ctx = sidecar(env.root)
    ctx.post_attempt_worker.autostart = False
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    key, answer = "sub_frozen", "U Sigma V transpose"
    out = [_outcome(lambda: call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": ITEM,
                                                              "answerMd": answer, "submissionId": key}))]
    disclosure = {"sessionId": session_id, "practiceItemId": ITEM, "submissionId": key, "answerMd": answer}
    out.append(_outcome(lambda: call(ctx, "record_self_grade_disclosure", disclosure)))
    out.append(_outcome(lambda: call(ctx, "record_self_grade_disclosure", {**disclosure, "displayId": "display_1"})))
    out.append(_outcome(lambda: call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": ITEM, "answerMd": answer, "attemptType": "independent_attempt",
        "hintsUsed": 0, "selfGrade": {"criterionPoints": {"correctness": 4}, "confidence": 4},
        "submissionId": key})))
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


def journey_teach_back(directory: Path, patch: Any) -> list[str]:
    from learnloop.tutor.teach_back import begin_teach_back, finish_teach_back, next_question, record_answer
    from tests.teach_back_helpers import TEACH_ITEM_ID, _setup

    _root, vault, repository = _setup(directory)
    client = _teach_back_client()
    clock = clock_module.FrozenClock(FIXED)
    state = begin_teach_back(vault, repository, vault.practice_items[TEACH_ITEM_ID],
                             opening_md="SVD factors any matrix into rotate, scale, rotate.", clock=clock)
    for answer in ("Because the singular values are nonnegative.", "U and V are orthogonal."):
        state, _question = next_question(vault, state, client)
        record_answer(state, answer)
    return [_outcome(lambda: finish_teach_back(vault, repository, state, client, conversation_id="conv_ls6b",
                                               clock=clock))]


def _grader(patch: Any) -> None:
    """A blind grader double behind the sidecar's grading provider."""

    import learnloop_sidecar.handlers.practice as practice
    from tests.split_live_helpers import ReadyRuntime
    from tests.stuck_prompt_helpers import StuckFake

    client = StuckFake()
    patch.setattr(practice, "ready_grading_provider", lambda vault, override=None: ("fake", ReadyRuntime(), client))


def _hint_sidecar(directory: Path, patch: Any) -> tuple[Any, Any, str]:
    """A sidecar on the hint vault with inline hints, a scripted writer and a blind grader double."""

    from tests.hint_h2b_review_helpers import _sidecar

    _grader(patch)
    paths, ctx, session = _sidecar(directory)
    # The post-attempt work waits for its next request: run on its own thread it would race the journey's ids.
    ctx.post_attempt_worker.autostart = False
    return paths, ctx, session


def journey_hinted_practice(directory: Path, patch: Any) -> list[str]:
    """A practice answer after a server hint: the fold's rows exist when the record is captured."""

    from tests.hint_h2b_review_helpers import PARTIAL, _call, _hint
    from tests.hint_fakes import ITEM as HINT_ITEM
    from tests.hint_fakes import WORK

    _paths, ctx, session = _hint_sidecar(directory, patch)
    out = [_outcome(lambda: _hint(ctx, session, "k_hint"))]
    out.append(_outcome(lambda: _call(ctx, "submit_attempt", {
        "sessionId": session, "practiceItemId": HINT_ITEM, "answerMd": WORK, "attemptType": "independent_attempt",
        "hintsUsed": 0, "selfGrade": PARTIAL, "submissionId": "k_hint"})))
    return out


def journey_workbench(directory: Path, patch: Any) -> list[str]:
    """A hint on the answer box carried into the workbench's steps, then the workbench's submit."""

    from tests.hint_h2b_review_helpers import _hint, _into_steps, _wb_submit

    _paths, ctx, session = _hint_sidecar(directory, patch)
    out = [_outcome(lambda: _hint(ctx, session, "k_wb"))]
    view = _into_steps(ctx, session, "k_wb", carried=1)
    out.append(_outcome(lambda: _wb_submit(ctx, view["sessionId"], session)))
    return out


def journey_pad(directory: Path, patch: Any) -> list[str]:
    """A problem pad's block handed to the ordinary submit."""

    from tests.hint_fakes import ITEM as HINT_ITEM
    from tests.workbench_help_fakes import call

    _paths, ctx, session = _hint_sidecar(directory, patch)
    view = call(ctx, "workbench.open", {"origin": "practice", "entry": "practice_screen", "practiceItemId": HINT_ITEM,
                                        "stemMd": "Find P(X <= 1/2)."})["session"]
    call(ctx, "pad.apply", {"clientId": "c", "seq": 1, "padId": "pad_ls6b", "ops": [
        {"op": "create_pad", "kind": "problem", "title": "the CDF", "workbenchSessionId": view["sessionId"]},
        {"op": "insert_block", "blockId": "b1", "versionId": "v1", "kind": "text", "provenance": "learner",
         "positionKey": "a0", "bodyMd": "P(X <= 1/2) = F(1/2) = 1/4", "payload": {}}]})
    return [_outcome(lambda: call(ctx, "pad.submit_block", {
        "submissionId": "sub_pad", "blockId": "b1", "versionId": "v1", "as": "attempt",
        "target": {"sessionId": session, "practiceItemId": HINT_ITEM}}))]


def journey_inline_check(directory: Path, patch: Any) -> list[str]:
    """An inline check begun and answered on its own."""

    from learnloop.intent import inline_administration as IA
    from tests.check_door_helpers import veil_vault

    from learnloop.db.stores import check_administrations as administrations
    from learnloop.intent.inline_checks import handle_of

    from tests import check_door_helpers

    patch.setattr(check_door_helpers, "datetime", _FrozenDatetime)  # its check is dated from now: the journeys' now
    _grader(patch)
    vault = veil_vault(directory, patch)
    with vault.repository.connection() as connection:
        count = administrations.administration_counts(connection).get(vault.commitment, 0)
    # The request id named here, not drawn from a counter shared across runs.
    token = vault.call("check.begin_inline", {"requestId": "req_ls6b", "sessionId": vault.session,
                                              "handle": handle_of(vault.commitment, count)})["administrationToken"]
    revision = IA.veils(vault.repository, token)["revision"]
    return [_outcome(lambda: vault.call("check.submit_inline", {
        "administrationToken": token, "submissionId": "sub_inline", "answerMd": "F(x) = x^2, so 1/4.",
        "veilsRevision": revision}))]


def journey_stuck_empty(directory: Path, patch: Any) -> list[str]:
    """An empty answer after "I'm stuck": recorded at once as a zero, through the tracked empty-stuck door."""

    from tests.not_right_now_helpers import call, sidecar

    env = basic(directory)
    ctx = sidecar(env.root)
    ctx.post_attempt_worker.autostart = False
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    return [_outcome(lambda: call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": ITEM, "answerMd": "", "attemptType": "independent_attempt",
        "hintsUsed": 0, "declaredStuck": True, "submissionId": "sub_stuck"}))]


def journey_cli(directory: Path, patch: Any) -> list[str]:
    """``learnloop attempt`` with its answer and self-grade on the command line (its preflight, then the door)."""

    from typer.testing import CliRunner

    from learnloop.cli import app

    env = basic(directory)
    result = CliRunner().invoke(app, ["attempt", ITEM, "--vault", str(env.root), "--answer", "SVD is U Sigma V^T.",
                                      "--criterion-points", "correctness=4", "--confidence", "5", "--json"])
    return [f"{result.exit_code}:{result.output}"]


def journey_tui(directory: Path, patch: Any) -> list[str]:
    """The terminal app's practice and feedback screens: an answer self-graded through its door."""

    import asyncio

    from learnloop.tui.app import LearnLoopApp
    from tests.helpers import seed_due_item
    from tests.helpers import begin_session

    paths = create_basic_vault(directory / "vault")
    seed_due_item(paths)
    results: list[str] = []

    async def scenario() -> None:
        app = LearnLoopApp(paths.root)
        async with app.run_test() as pilot:
            await pilot.pause()
            today = await begin_session(app, pilot)
            await today.open_practice()
            await pilot.pause()
            practice = app.screen
            practice.set_answer("An answer.")
            feedback = await practice.open_feedback()
            await pilot.pause()
            feedback.set_points("correctness", 3)
            feedback.set_confidence(4)
            results.append(_outcome(feedback.submit))

    asyncio.run(scenario())
    return results


def journey_delayed_check(directory: Path, patch: Any) -> list[str]:
    """An answer to a published generated delayed check: its measurement key is the check's."""

    from learnloop.ai.runtime import AIRuntimeReport
    from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput, complete_attempt_with_ai_fallback
    from learnloop.scheduling import lesson_delayed as LD
    from tests.lesson_steps_ls6a_helpers import boundary
    from tests.teacher_fakes import landed_turn
    from tests.teacher_te8a_helpers import jobs_on_its_date, open_lesson, serve_on_its_date

    lesson = open_lesson(directory, patch, arm="generated")
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    boundary(lesson)
    lesson.run_jobs()
    serve_on_its_date(lesson)
    jobs_on_its_date(lesson, hours=1)
    serve_on_its_date(lesson, hours=2)
    check = lesson.check("n1")
    if LD.SERVED not in check.events:
        return ["the check was not published"]
    vault = lesson.vault()
    return [_outcome(lambda: complete_attempt_with_ai_fallback(
        vault, lesson.repository, AttemptDraft(practice_item_id=check.item_id, learner_answer_md="Stretched by four.",
                                               submission_id="sub_delayed", entry_surface="desktop_practice"),
        SelfGradeInput(criterion_points={c.id: c.points for c in vault.rubric_for_item(
            vault.practice_items[check.item_id]).criteria}, confidence=4),
        runtime=AIRuntimeReport(status="provider_unavailable", active_provider="none"), ai_client=None))]


# -- Sources that capture nothing: their own transactions are the answer's ---------------------------------------------


def journey_exam_sitting(directory: Path, patch: Any) -> list[str]:
    from learnloop.goals.exam_session import finish_exam, queue_exam_answer, record_exam_answer
    from tests.exam_session_helpers import _grade, _reserved_and_started

    vault, repository, session = _reserved_and_started(directory)
    session_id = session["session_id"]
    out = [_outcome(lambda: queue_exam_answer(vault, repository, session_id, "pi_exam_a", answer_md="A"))]
    out.append(_outcome(lambda: record_exam_answer(vault, repository, session_id, "pi_exam_a", answer_md="A",
                                                   resolved_grade=_grade(4))))
    out.append(_outcome(lambda: record_exam_answer(vault, repository, session_id, "pi_exam_b", answer_md="B",
                                                   resolved_grade=_grade(2))))
    out.append(_outcome(lambda: finish_exam(vault, repository, session_id,
                                            clock=clock_module.FrozenClock(FIXED))))
    return out


def journey_eliciting(directory: Path, patch: Any) -> list[str]:
    from learnloop.diagnosis.causal_attribution import record_eliciting_response
    from tests.lesson_steps_ls6a_helpers import eliciting_attempt

    env = basic(directory)
    eliciting_attempt(env.repository, "att_eliciting")
    return [_outcome(lambda: record_eliciting_response(env.vault, env.repository, attempt_id="att_eliciting",
                                                       suggestion_index=0, response_md="Because the order matters."))]


def journey_exam_seeding(directory: Path, patch: Any) -> list[str]:
    from learnloop.goals.exam_seeding import seed_exam_attempts
    from tests.exam_seeding_helpers import _exam_vault, _outcomes

    _root, loaded, repository = _exam_vault(directory)
    return [_outcome(lambda: seed_exam_attempts(loaded, repository, outcomes=_outcomes()))]


def journey_recall_calibration(directory: Path, patch: Any) -> list[str]:
    """A recall calibration's attempt (a measurement correction, written at its own instant)."""

    from learnloop.learner import recall_calibration

    env = basic(directory)
    return [_outcome(lambda: recall_calibration._attempt(env.repository, env.vault, points=2.0,
                                                         practice_item_id=ITEM))]


def journey_rung_self_report(directory: Path, patch: Any) -> list[str]:
    """A rung-variant request's self-report attempt."""

    from learnloop.content.authoring.rung_variants import request_rung_variant

    env = basic(directory)
    return [_outcome(lambda: request_rung_variant(env.vault, env.repository, practice_item_id=ITEM,
                                                             direction="easier"))]


_EMITTING_TEMPLATE = """
schema_version: 1
fields:
  - id: answer
    type: text
  - id: confidence
    type: scale
emits:
  attempt_type: independent_attempt
  answer_field: answer
  criterion_points_field: criterion_points
  confidence_field: confidence
"""


def journey_observation_import(directory: Path, patch: Any) -> list[str]:
    """An observation recorded through an emitting template: its attempt goes through the attempt service."""

    from learnloop.attempts.observations import record_observation, register_observation_template

    env = basic(directory)
    clock = clock_module.FrozenClock(FIXED)
    template_id = register_observation_template(env.repository, domain="linear-algebra", version="2",
                                                title="Spoken recall", template_yaml=_EMITTING_TEMPLATE, clock=clock)
    vault = load_vault(env.root)
    return [_outcome(lambda: record_observation(
        vault, env.repository, template_id=template_id,
        response={"answer": "U, Sigma, V transpose", "criterion_points": {"correctness": 4}, "confidence": 5},
        related_practice_item_id=ITEM, related_learning_object_id=LO, clock=clock))]


JOURNEYS: dict[str, Callable[[Path, Any], list[str]]] = {
    "observation_import": journey_observation_import,
    "cold_answered": journey_cold_answered,
    "cold_refused_then_unkeyed": journey_cold_refused_then_unkeyed,
    "lesson_check": journey_lesson_check,
    "lesson_probe": journey_lesson_probe,
    "self_grade_freeze": journey_self_grade_freeze,
    "teach_back": journey_teach_back,
    "hinted_practice": journey_hinted_practice,
    "workbench": journey_workbench,
    "pad": journey_pad,
    "inline_check": journey_inline_check,
    "stuck_empty": journey_stuck_empty,
    "cli": journey_cli,
    "tui": journey_tui,
    "delayed_check": journey_delayed_check,
    "exam_sitting": journey_exam_sitting,
    "eliciting": journey_eliciting,
    "exam_seeding": journey_exam_seeding,
    "recall_calibration": journey_recall_calibration,
    "rung_self_report": journey_rung_self_report,
}
#: The journeys whose sources capture: each must leave a record. The rest must leave none.
CAPTURING = frozenset({"cold_answered", "cold_refused_then_unkeyed", "lesson_check", "lesson_probe",
                       "self_grade_freeze", "teach_back", "hinted_practice", "workbench", "pad", "inline_check",
                       "stuck_empty", "cli", "tui", "delayed_check"})


JOURNEY_CHILD = r"""
import json, sys
from pathlib import Path

from _pytest.monkeypatch import MonkeyPatch

from learnloop.ids import new_ulid
from tests.lesson_steps_ls6b_helpers import JOURNEYS, deterministic, pre_record_tables, records, stub_capture
from learnloop.db.repositories import Repository

job = json.loads(sys.argv[1])
patch = MonkeyPatch()
deterministic(patch)
if job["stubbed"]:
    stub_capture(patch)
directory = Path(job["directory"])
directory.mkdir(parents=True)
outcome = JOURNEYS[job["name"]](directory, patch)
following = new_ulid()
patch.undo()
database = directory / "vault" / "state.sqlite"
tables = {table: [[repr(value) for value in row] for row in rows] for table, rows in pre_record_tables(database).items()}
try:
    count = len(records(Repository(database)))
except Exception:
    count = None
Path(job["out"]).write_text(json.dumps({"outcome": outcome, "following": following, "tables": tables,
                                         "records": count}), encoding="utf-8")
"""


def run_isolated(directory: Path, name: str, *, stubbed: bool) -> dict[str, Any]:
    """One journey in a fresh process (its own caches, templates and id streams, as the other arm's are), with the
    deterministic clock and ids; returns its values, the next authoritative id, every pre-record table as text, and
    how many records it left."""

    import json
    import os
    import subprocess
    import sys

    repo = Path(__file__).resolve().parents[1]
    out = directory.parent / f"{directory.name}.json"
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join([str(repo), str(repo / "src"), environment.get("PYTHONPATH", "")])
    job = {"name": name, "stubbed": stubbed, "directory": str(directory), "out": str(out)}
    done = subprocess.run([sys.executable, "-c", JOURNEY_CHILD, json.dumps(job)], capture_output=True, text=True,
                          env=environment, cwd=str(repo), timeout=900)
    assert done.returncode == 0, done.stderr[-4000:]
    return json.loads(out.read_text(encoding="utf-8"))


def first_difference(left: dict[str, list[tuple[Any, ...]]],
                     right: dict[str, list[tuple[Any, ...]]]) -> str | None:
    """The first differing table, with its first differing row pair (for an assertion's message)."""

    for table in sorted(set(left) | set(right)):
        if left.get(table) != right.get(table):
            pairs = [(a, b) for a, b in zip(left.get(table, []), right.get(table, []), strict=False) if a != b]
            if not pairs:
                return f"{table}: {len(left.get(table, []))} rows against {len(right.get(table, []))}"
            first, second = pairs[0]
            cells = [(index, x, y) for index, (x, y) in enumerate(zip(first, second, strict=False)) if x != y]
            return f"{table}: row {first[0]!r}, cells {cells}"
    return None


__all__ = ["CAPTURING", "JOURNEY_CHILD", "run_isolated", "APPLICATIONS", "CHILD", "child_done", "first_difference", "start_child", "FIXED", "HELP", "ITEM", "JOURNEYS", "LO", "NEW_COLUMNS", "NEW_TABLES", "RECORDS",
           "applications", "basic", "deterministic", "due_cold_task", "help_rows", "live_submit",
           "pre_record_tables", "records", "rows", "stub_capture"]
