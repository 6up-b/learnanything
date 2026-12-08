"""Lesson steps in the background, LS3 (spec_lesson_steps_background_v1 §5, §13.5): durable input, the lesson outbox.

* LS3-1: the input is in the outbox before any model request of its action (default).
* LS3-3: the same id twice is one row and one request; another input under it is ``request_reused`` (default).
* LS3-4: a P1 answer from a second window after P2 opened is ``returned(stale_prediction)``; a reply based on an old
  revision is ``returned(stale_revision)`` (default).
* LS3-5: a retry of a journaled id after a restart and from another instance is answered from its tombstone
  (subprocess).
* LS3-6: an opening killed during its resolution is listed vault-wide and resent under its id (subprocess).
* LS3-7 (default half; the screen's half is the desktop's ``LessonScreen.inputs.test.tsx``): returned words survive a
  crash and being read back, and are released only by a discard or a journaled replacement.
* LS3-8: Close resolves its own request, the saved submission's and the lesson's other pending inputs in one
  transaction (default, with a crash on either side of that commit).
* LS3-9: no JSONL file of the export contains an outbox row; the export's database copy keeps them (default).

The table of §5.3 (LS3-2) is ``tests/test_lesson_steps_ls3_table.py``. Fakes only; no model call, no network.
"""

from __future__ import annotations

import os
import signal
from contextlib import closing

import pytest

from learnloop.db.connection import connect
from learnloop.db.stores import lesson_inputs as inputs
from learnloop.teacher import intake as I
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.lesson_steps_ls3_helpers import (
    Crash,
    Down,
    Lesson,
    actions,
    child_result,
    crash_at,
    outbox,
    prediction_turn,
    start_child,
    turn_by_id,
    wait_for_file,
)
from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, clients, plan_turn


# -- LS3-1: in the outbox before any model request -------------------------------------------------------------------


class _Watching(TeacherFake):
    """Records, at each model request, the state of the watched input's outbox row (None: not there yet)."""

    repository = None
    request_id = ""

    def __init__(self, turns, seen):
        super().__init__(turns)
        self.seen = seen

    def _look(self, purpose):
        self.seen.append((purpose, (outbox(self.repository, self.request_id) or {}).get("state")))

    def complete(self, request):
        self._look(request.purpose)
        return super().complete(request)

    def run_blind_grading_proposal(self, context):
        self._look("grader")
        return super().run_blind_grading_proposal(context)


@pytest.mark.parametrize("action", ["reply", "answer_check", "stop", "resume", "open"])
def test_ls3_1_the_input_is_in_the_outbox_before_any_model_request_of_its_action(tmp_path, action):
    seen: list[tuple[str, str | None]] = []
    paths, repository = build_teacher_vault(tmp_path / "vault")
    first = [check_turn()] if action == "answer_check" else [plan_turn]
    lesson_id = None
    if action != "open":
        lesson_id = S.open_lesson(load_vault(paths.root), repository, entry="learning_object",
                                  learning_object_ids=["lo_eigen"], clients=clients(TeacherFake(first)))["lesson_id"]
        if action == "resume":
            with pytest.raises(S.LessonError):
                S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="reply",
                            payload={"text": "Go on."}, clients=clients(Down()))
    fake = _Watching([plan_turn if action == "open" else {"message": "Noted."}], seen)
    fake.repository, fake.request_id = repository, f"req_{action}"
    if action == "open":
        S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                      clients=clients(fake), request_id=fake.request_id)
    else:
        state = S.load_state(repository, lesson_id)
        payload = {"reply": {"text": "Tell me more."}, "stop": {}, "resume": {},
                   "answer_check": {"check_ref": (state.open_check or {}).get("check_ref"),
                                    "answer": "det(A - tI) = 0"}}[action]
        revision = S.view(load_vault(paths.root), repository, lesson_id)["revision"]
        S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action=action, payload=payload,
                    clients=clients(fake), request_id=fake.request_id,
                    based_on_seq=revision if action == "reply" else None)
    assert seen, "the action made no model request"
    # At the first request the input is already there, and not yet anything but what that request decides.
    assert seen[0][1] is not None, f"the {seen[0][0]} request came before the input reached the outbox"
    assert outbox(repository, fake.request_id)["state"] in ("journaled", "done")


# -- LS3-3: one row, one request; another input under the same id -----------------------------------------------------


def test_ls3_3_the_same_id_twice_is_one_row_and_one_request(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn, {"message": "Here is more."}, {"message": "Must not be bought."}])
    revision = lesson.view["revision"]
    first = lesson.step("reply", {"text": "Tell me more."}, request_id="req_twice", based_on_seq=revision)
    calls = lesson.teacher_calls()
    again = lesson.step("reply", {"text": "Tell me more."}, request_id="req_twice", based_on_seq=revision)
    assert lesson.teacher_calls() == calls
    assert actions(lesson.repository, lesson.lesson_id).count("learner_reply") == 1
    assert again["input"] == first["input"] and again["input"]["state"] == "journaled"
    with closing(connect(lesson.repository.sqlite_path, read_only=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM lesson_inputs").fetchone()[0] == 1


@pytest.mark.parametrize("change", ["words", "revision", "action", "reference"])
def test_ls3_3_another_input_under_the_same_id_is_request_reused_and_writes_nothing(tmp_path, change):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Noted."}])
    ref = lesson.view["open_check"]["check_ref"]
    revision = lesson.view["revision"]
    lesson.step("reply", {"text": "A hint please."}, request_id="req_one", based_on_seq=revision,
                script=[{"message": "Think of the determinant."}])
    before = actions(lesson.repository, lesson.lesson_id)
    calls = lesson.teacher_calls()
    other = {"words": ("reply", {"text": "Something else."}, revision),
             "revision": ("reply", {"text": "A hint please."}, revision - 1),
             "action": ("answer_check", {"check_ref": ref, "answer": "A hint please."}, None),
             "reference": ("reply", {"text": "A hint please.", "check_ref": ref}, revision)}[change]
    if change == "reference":
        # A reply carries no reference of its own: its words and revision are its identity. The same id with a check's
        # reference is a check answer, refused as another action.
        other = ("answer_check", {"check_ref": ref, "answer": "x"}, revision)
    with pytest.raises(S.LessonError) as reused:
        lesson.step(other[0], other[1], request_id="req_one", based_on_seq=other[2])
    assert reused.value.code == "request_reused"
    assert actions(lesson.repository, lesson.lesson_id) == before and lesson.teacher_calls() == calls
    assert outbox(lesson.repository, "req_one")["state"] == "journaled"


# -- LS3-4: exact references and revisions ----------------------------------------------------------------------------


def test_ls3_4_an_answer_to_p1_from_a_second_window_after_p2_opened_is_returned_stale_prediction(tmp_path):
    lesson = Lesson(tmp_path, [prediction_turn("P1: what will A do to (1, 0)?")])
    p1 = lesson.view["open_prediction"]["prediction_ref"]
    # The second window: a reply that the teacher answers with a new prediction, P2.
    lesson.step("reply", {"text": "Why that vector?"}, request_id="req_window_b",
                based_on_seq=lesson.view["revision"], script=[prediction_turn("P2: and to (0, 1)?")])
    p2 = lesson.view["open_prediction"]["prediction_ref"]
    assert p2 != p1
    before = actions(lesson.repository, lesson.lesson_id)
    with pytest.raises(S.LessonError) as stale:
        lesson.step("answer_prediction", {"answer": "It doubles it.", "prediction_ref": p1}, request_id="req_window_a")
    assert stale.value.code == "stale_prediction" and stale.value.details["input"] == "returned"
    assert actions(lesson.repository, lesson.lesson_id) == before, "the P1 answer attached somewhere"
    row = outbox(lesson.repository, "req_window_a")
    assert row["state"] == "returned" and row["disposition"] == "stale_prediction"
    assert row["payload"] == {"answer": "It doubles it."}, "returned words are kept"
    assert S.load_state(lesson.repository, lesson.lesson_id).open_prediction_ref == p2
    # P2 itself is answered normally.
    done = lesson.step("answer_prediction", {"answer": "It triples it.", "prediction_ref": p2}, request_id="req_p2")
    assert done["input"]["state"] == "journaled"


def test_ls3_4_a_reply_based_on_an_old_revision_is_returned_stale_revision(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn])
    old = lesson.view["revision"]
    lesson.step("reply", {"text": "Go on."}, request_id="req_other_window", based_on_seq=old,
                script=[{"message": "Something new you have not read."}])
    before = actions(lesson.repository, lesson.lesson_id)
    with pytest.raises(S.LessonError) as stale:
        lesson.step("reply", {"text": "About the first part..."}, request_id="req_stale", based_on_seq=old)
    assert stale.value.code == "stale_revision"
    assert stale.value.args[0] == "The teacher said something new. Read it, then send your message again."
    assert actions(lesson.repository, lesson.lesson_id) == before
    assert outbox(lesson.repository, "req_stale")["payload"] == {"text": "About the first part..."}
    # Based on the latest revision, the same words (a new id) are taken.
    fresh = lesson.step("reply", {"text": "About the first part..."}, request_id="req_fresh",
                        based_on_seq=lesson.read()["revision"], replaces="req_stale",
                        script=[{"message": "Sure."}])
    assert fresh["input"]["state"] == "journaled"


def test_ls3_4_the_revision_counts_only_the_learners_own_rows_after_it_as_seen(tmp_path):
    """The screen's own reply and its teacher turn come back in the same view, so the next reply based on that view's
    revision is taken (no false staleness)."""

    lesson = Lesson(tmp_path, [plan_turn, {"message": "One."}, {"message": "Two."}])
    for index in range(2):
        view = lesson.step("reply", {"text": f"Next {index}."}, request_id=f"req_seq_{index}",
                           based_on_seq=lesson.view["revision"])
        assert view["input"]["state"] == "journaled"


# -- LS3-5: tombstones answer a retry after a restart and from another instance (subprocess) --------------------------


@pytest.mark.slow
def test_ls3_5_a_retry_of_a_journaled_id_is_answered_from_its_tombstone_after_a_restart_and_elsewhere(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn, {"message": "Here is more."}])
    revision = lesson.view["revision"]
    lesson.step("reply", {"text": "Tell me more."}, request_id="req_lost", based_on_seq=revision)
    row = outbox(lesson.repository, "req_lost")
    assert row["state"] == "journaled" and row["payload"] is None  # a tombstone: no words
    log = tmp_path / "requests.log"
    job = {"root": str(lesson.paths.root), "db": str(lesson.repository.sqlite_path), "lesson_id": lesson.lesson_id,
           "action": "reply", "payload": {"text": "Tell me more."}, "request_id": "req_lost",
           "based_on_seq": revision, "log": str(log)}
    # Another instance, while this one is still running.
    elsewhere = child_result(start_child("step", name="other", **job))
    # LearnLoop after a restart: a new process, this one's first request.
    restarted = child_result(start_child("step", name="restart", **job))
    for answer in (elsewhere, restarted):
        assert answer["input"] == {"request_id": "req_lost", "lesson_id": lesson.lesson_id, "state": "journaled",
                                   "disposition": None, "result_turn_id": row["result_turn_id"]}
    assert not log.exists(), f"a retry made a model request: {log.read_text(encoding='utf-8')}"
    assert actions(lesson.repository, lesson.lesson_id).count("learner_reply") == 1
    # The same id with other words is refused in the other process too.
    other = child_result(start_child("step", name="other", **{**job, "payload": {"text": "Different."}}))
    assert other["code"] == "request_reused"


# -- LS3-6: an opening killed during its resolution (subprocess) ------------------------------------------------------


@pytest.mark.slow
def test_ls3_6_an_opening_killed_during_its_resolution_is_listed_vault_wide_and_resent_under_its_id(tmp_path):
    from tests.deliverable_fixtures import DeliverableFake

    paths, repository = build_teacher_vault(tmp_path / "vault")
    marker = tmp_path / "resolving"
    words = "how do I find eigenvalues"
    child = start_child("open_typed", root=str(paths.root), db=str(repository.sqlite_path), marker=str(marker),
                        goal_text=words, request_id="req_typed", log=str(tmp_path / "log"), name="typed")
    try:
        wait_for_file(marker, child)
        os.kill(child.pid, signal.SIGKILL)
        child.wait(timeout=30)
    finally:
        if child.poll() is None:
            child.kill()
        child.communicate()
    assert child.returncode == -signal.SIGKILL
    listed = I.pending_inputs(repository)
    (opening,) = [entry for entry in listed["inputs"] if entry["request_id"] == "req_typed"]
    assert opening["state"] == "pending" and opening["action"] == "open" and not opening["lesson_exists"]
    assert opening["payload"] == {"goal_text": words} and opening["running"] is False
    assert opening["lesson_id"].startswith("les_")
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 0
    # *Start it again*: the same id, the same words.
    providers = clients(TeacherFake([plan_turn]))
    providers.resolver = lambda: DeliverableFake(needs=("lo_eigen",))
    view = S.open_lesson(load_vault(paths.root), repository, entry="typed_goal", goal_text=words, clients=providers,
                         request_id="req_typed")
    assert view["lesson_id"] == opening["lesson_id"], "the opening keeps the lesson id minted for it"
    assert view["input"]["state"] == "journaled"
    assert not [entry for entry in I.pending_inputs(repository)["inputs"] if entry["request_id"] == "req_typed"]
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 1


# -- LS3-7 (default half): returned words survive, released only by a discard or a journaled replacement --------------


def _returned(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn])
    old = lesson.view["revision"]
    lesson.step("reply", {"text": "Go on."}, script=[{"message": "Something new."}])
    with pytest.raises(S.LessonError):
        lesson.step("reply", {"text": "My returned words."}, request_id="req_back", based_on_seq=old)
    lesson.old_revision = old
    return lesson


def test_ls3_7_returned_words_survive_a_crash_and_reads_and_are_released_only_by_a_discard(tmp_path, monkeypatch):
    lesson = _returned(tmp_path)
    # Read back as the screen does (the lesson's inputs, the lesson itself), then a crash of the next step: kept.
    listed = I.pending_inputs(lesson.repository, lesson_id=lesson.lesson_id, request_ids=["req_back"])
    assert [entry["payload"] for entry in listed["inputs"]] == [{"text": "My returned words."}]
    assert [(entry["request_id"], entry["state"]) for entry in listed["known"]] == [("req_back", "returned")]
    lesson.read()
    with crash_at(monkeypatch, "req_next", "before"), pytest.raises(Crash):
        lesson.step("reply", {"text": "Another message."}, request_id="req_next",
                    based_on_seq=lesson.view["revision"], script=[{"message": "x"}])
    reopened = type(lesson.repository).attach(lesson.repository.sqlite_path)  # as after a restart
    assert outbox(reopened, "req_back")["payload"] == {"text": "My returned words."}
    # A retry of the returned id (a lost response) is answered with its refusal again, its words kept (never resent).
    count = len(actions(reopened, lesson.lesson_id))
    with pytest.raises(S.LessonError) as again:
        lesson.step("reply", {"text": "My returned words."}, request_id="req_back", based_on_seq=lesson.old_revision)
    assert again.value.code == "stale_revision" and again.value.details["input"] == "returned"
    assert len(actions(reopened, lesson.lesson_id)) == count
    assert outbox(reopened, "req_back")["payload"] == {"text": "My returned words."}
    released = I.release(reopened, "req_back")
    assert released == {"request_id": "req_back", "released": True, "state": "returned"}
    row = outbox(reopened, "req_back")
    assert row["payload"] is None and row["state"] == "returned" and row["disposition"] == "stale_revision"
    assert "req_back" not in [entry["request_id"] for entry in
                              I.pending_inputs(reopened, lesson_id=lesson.lesson_id)["inputs"]]


def test_ls3_7_a_journaled_replacement_releases_the_words_it_replaces_and_a_returned_one_does_not(tmp_path):
    lesson = _returned(tmp_path)
    stale = lesson.view["revision"] - 100
    with pytest.raises(S.LessonError):
        lesson.step("reply", {"text": "My returned words."}, request_id="req_again_stale", based_on_seq=stale + 1,
                    replaces="req_back")
    assert outbox(lesson.repository, "req_back")["payload"] == {"text": "My returned words."}
    lesson.read()
    lesson.step("reply", {"text": "My returned words."}, request_id="req_replacement",
                based_on_seq=lesson.view["revision"], replaces="req_back", script=[{"message": "Sure."}])
    assert outbox(lesson.repository, "req_replacement")["state"] == "journaled"
    assert outbox(lesson.repository, "req_back")["payload"] is None
    assert outbox(lesson.repository, "req_back")["state"] == "returned"


def test_ls3_7_discarding_a_pending_input_returns_it_without_words(tmp_path, monkeypatch):
    lesson = Lesson(tmp_path, [plan_turn])
    with crash_at(monkeypatch, "req_lost_words", "before"), pytest.raises(Crash):
        lesson.step("reply", {"text": "Words that never arrived."}, request_id="req_lost_words",
                    based_on_seq=lesson.view["revision"], script=[{"message": "x"}])
    listed = I.pending_inputs(lesson.repository, lesson_id=lesson.lesson_id)["inputs"]
    assert [(entry["state"], entry["payload"], entry["running"]) for entry in listed] == [
        ("pending", {"text": "Words that never arrived."}, False)]
    assert I.release(lesson.repository, "req_lost_words")["released"] is True
    row = outbox(lesson.repository, "req_lost_words")
    assert row["state"] == "returned" and row["disposition"] == "discarded" and row["payload"] is None
    with pytest.raises(S.LessonError) as resent:
        lesson.step("reply", {"text": "Words that never arrived."}, request_id="req_lost_words",
                    based_on_seq=lesson.read()["revision"] - 0)
    assert resent.value.code in ("discarded", "request_reused")
    assert "learner_reply" not in actions(lesson.repository, lesson.lesson_id)


def test_ls3_7_a_discard_waits_out_no_step_it_cannot_overlap(tmp_path):
    """The discard holds the lesson lock shared: while another holder keeps it exclusively past the admission wait the
    discard is refused (``lesson_busy``) and the words stay."""

    from learnloop.teacher import step_lock as SL

    lesson = _returned(tmp_path)
    token = SL.acquire(lesson.repository, mode=SL.EXCLUSIVE, wait_s=0, kind="test")
    try:
        import threading

        outcome: list[object] = []

        def discard():
            try:
                outcome.append(I.release(lesson.repository, "req_back"))
            except SL.LessonBusy as busy:
                outcome.append(busy)

        worker = threading.Thread(target=discard)
        worker.start()
        worker.join(timeout=60)
    finally:
        token.release()
    assert isinstance(outcome[0], SL.LessonBusy)
    assert outbox(lesson.repository, "req_back")["payload"] == {"text": "My returned words."}


# -- LS3-8: Close resolves three kinds of input in one transaction -----------------------------------------------------


def _close_setup(tmp_path):
    """A lesson with a check whose answer was saved but not graded (request A, pending), and another input of the
    lesson left pending by a run that ended (request B, an orphan)."""

    lesson = Lesson(tmp_path, [check_turn()])
    ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError):
        lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"}, request_id="req_a",
                    teacher=Down(grading=True))
    with lesson.repository.atomic():
        inputs.insert(lesson.repository.connection(), request_id="req_b", lesson_id=lesson.lesson_id, action="reply",
                      ref={}, based_on_seq=1, replaces=None, payload={"text": "Orphaned words."}, input_hash="h",
                      admitted_by="run_gone", created_at="2026-12-08T10:00:00Z")
    return lesson


def _close_states(lesson):
    return {rid: (outbox(lesson.repository, rid)["state"], outbox(lesson.repository, rid)["disposition"])
            for rid in ("req_a", "req_b", "req_c") if outbox(lesson.repository, rid) is not None}


def test_ls3_8_close_resolves_its_own_the_saved_answers_and_every_other_pending_input_together(tmp_path):
    lesson = _close_setup(tmp_path)
    view = lesson.step("close", request_id="req_c")
    assert view["input"]["state"] == "done"
    assert _close_states(lesson) == {"req_a": ("journaled", None), "req_b": ("returned", "lesson_closed"),
                                     "req_c": ("done", None)}
    close = turn_by_id(lesson.repository, lesson.lesson_id, outbox(lesson.repository, "req_c")["result_turn_id"])
    assert close["action"] == "close"
    kept = turn_by_id(lesson.repository, lesson.lesson_id, outbox(lesson.repository, "req_a")["result_turn_id"])
    assert kept["action"] == "check_answer" and kept["payload"]["assessed"] is False
    assert outbox(lesson.repository, "req_a")["payload"] is None
    assert outbox(lesson.repository, "req_b")["payload"] == {"text": "Orphaned words."}, "returned words are kept"


@pytest.mark.parametrize("when", ["before", "after"])
def test_ls3_8_the_three_resolutions_commit_with_the_close_or_not_at_all(tmp_path, monkeypatch, when):
    lesson = _close_setup(tmp_path)
    with crash_at(monkeypatch, "req_c", when), pytest.raises(Crash):
        lesson.step("close", request_id="req_c")
    states = _close_states(lesson)
    closed = S.load_state(lesson.repository, lesson.lesson_id).closed
    if when == "before":
        assert not closed
        assert states == {"req_a": ("pending", None), "req_b": ("pending", None), "req_c": ("pending", None)}
    else:
        assert closed
        assert states == {"req_a": ("journaled", None), "req_b": ("returned", "lesson_closed"),
                          "req_c": ("done", None)}


def test_ls3_8_a_budget_close_journals_the_answer_it_keeps_in_the_same_transaction(tmp_path):
    """The lesson's envelope refuses the grader (a metered grader with the lesson's price unset, so it is never sent):
    the lesson closes keeping the answer unassessed, and the answer's own input is journaled naming that row."""

    from tests.teacher_te1_review_fixes_helpers import MeteredTeacher

    class PlanTeacher(TeacherFake):
        provider_name, provider_type = "plan_teacher", "chatgpt_plan"

    class MeteredGrader(MeteredTeacher):
        provider_name, provider_type = "openrouter_grader", "openrouter"

    paths, repository = build_teacher_vault(tmp_path / "vault")
    teacher, grader = PlanTeacher([plan_turn, check_turn()]), MeteredGrader()
    providers = S.Clients(teacher=lambda: teacher, grading=lambda: grader, grading_source="ai")
    lesson_id = S.open_lesson(load_vault(paths.root), repository, entry="learning_object",
                              learning_object_ids=["lo_eigen"], clients=providers)["lesson_id"]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="reply", payload={"text": "go"},
                clients=providers)
    ref = S.load_state(repository, lesson_id).open_check["check_ref"]
    closed = S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                         payload={"check_ref": ref, "answer": "det(A - tI) = 0"}, clients=providers,
                         request_id="req_budget")
    assert closed["closed"] and closed["close_reason"] == "budget" and not grader.grading_contexts
    row = outbox(repository, "req_budget")
    assert row["state"] == "journaled" and row["payload"] is None
    kept = turn_by_id(repository, lesson_id, row["result_turn_id"])
    assert kept["action"] == "check_answer" and kept["payload"]["assessed"] is False
    assert closed["input"]["state"] == "journaled"


# -- LS3-9: the export -------------------------------------------------------------------------------------------------


def test_ls3_9_no_jsonl_file_of_the_export_contains_an_outbox_row(tmp_path):
    from learnloop.substrate.dataset import export_dataset

    lesson = _returned(tmp_path)
    lesson.step("reply", {"text": "Journaled words."}, request_id="req_kept", based_on_seq=lesson.read()["revision"],
                script=[{"message": "Fine."}])
    out = tmp_path / "export"
    export_dataset(lesson.repository.sqlite_path, out)
    jsonl = sorted(out.rglob("*.jsonl"))
    assert jsonl, "the export wrote no JSONL"
    assert not (out / "lesson_inputs.jsonl").exists()
    for path in jsonl:
        text = path.read_text(encoding="utf-8")
        for needle in ("req_back", "req_kept", "My returned words."):
            assert needle not in text, f"{path.name} carries {needle!r}"
    # The export's database copy (a backup) keeps the outbox, as it keeps lesson_turns.
    with closing(connect(out / "snapshot.sqlite", read_only=True)) as connection:
        assert {row[0] for row in connection.execute("SELECT request_id FROM lesson_inputs")} >= {"req_back", "req_kept"}


def test_ls3_9_the_exclusion_alone_keeps_the_outbox_out_even_were_its_role_exported(tmp_path, monkeypatch):
    """The capture exclusion is its own guard: with the table's role made one the export renders (a receipt), the
    outbox is still left out of every JSONL file because it is in ``CAPTURE_EXCLUDED_TABLES``."""

    from learnloop.db.table_roles import TABLE_ROLES, TableRole
    from learnloop.substrate import dataset

    lesson = _returned(tmp_path)
    monkeypatch.setattr(dataset, "TABLE_ROLES", {**TABLE_ROLES, "lesson_inputs": TableRole.RECEIPT})
    out = tmp_path / "export"
    dataset.export_dataset(lesson.repository.sqlite_path, out)
    assert not (out / "lesson_inputs.jsonl").exists()
    assert not any("My returned words." in path.read_text(encoding="utf-8") for path in out.rglob("*.jsonl"))
    # The role swap reached the export: another receipt table under that role is still rendered.
    assert (out / "lesson_receipts.jsonl").exists() or (out / "lesson_checks.jsonl").exists()


def test_ls3_9_the_outbox_is_workflow_state_kept_out_of_the_captured_tables():
    from learnloop.db.table_roles import CAPTURE_EXCLUDED_TABLES, TABLE_ROLES, TableRole

    assert TABLE_ROLES["lesson_inputs"] is TableRole.WORKFLOW
    assert "lesson_inputs" in CAPTURE_EXCLUDED_TABLES


# -- the sidecar: request ids through lesson.turn, and the two new RPCs -------------------------------------------------


class _Ctx:
    def __init__(self, paths, repository):
        self.paths, self.repository = paths, repository
        self.request_origin = None
        self.grading_provider_override = None

    def require_vault(self):
        return load_vault(self.paths.root), self.repository

    def reload(self, **_kwargs):
        return None


def test_the_sidecar_carries_the_request_id_and_answers_the_new_rpcs(tmp_path, monkeypatch):
    from learnloop_sidecar.handlers import lesson as H
    from learnloop_sidecar.registry import METHOD_REGISTRY

    assert set(H.LESSON_INPUT_RPCS) <= set(METHOD_REGISTRY)

    paths, repository = build_teacher_vault(tmp_path / "vault")
    fake = TeacherFake([plan_turn, {"message": "More."}])
    monkeypatch.setattr(H, "_clients", lambda ctx, vault: clients(fake))
    ctx = _Ctx(paths, repository)
    opened = H.lesson_turn(ctx, H.LessonTurnInput.model_validate(
        {"action": "open", "entry": "learning_object", "learningObjectIds": ["lo_eigen"], "requestId": "req_open"}))
    assert opened["input"]["state"] == "journaled" and opened["input"]["requestId"] == "req_open"
    lesson_id = opened["lessonId"]
    stale = 1  # the open row: the teacher's first turn came after it
    with pytest.raises(Exception) as refused:
        H.lesson_turn(ctx, H.LessonTurnInput.model_validate(
            {"action": "reply", "lessonId": lesson_id, "text": "Old words.", "requestId": "req_stale",
             "basedOnSeq": stale}))
    assert refused.value.code == "stale_revision"
    assert refused.value.details["input"] == "returned" and refused.value.details["request_id"] == "req_stale"
    listed = H.lesson_pending_inputs(ctx, H.LessonPendingInputsInput.model_validate(
        {"lessonId": lesson_id, "requestIds": ["req_stale", "req_open", "req_never"]}))
    assert [entry["requestId"] for entry in listed["inputs"]] == ["req_stale"]
    assert listed["inputs"][0]["payload"] == {"text": "Old words."}
    assert [(entry["requestId"], entry["state"]) for entry in listed["known"]] == [
        ("req_stale", "returned"), ("req_open", "journaled"), ("req_never", None)]
    released = H.lesson_input_release(ctx, H.LessonInputReleaseInput.model_validate({"requestId": "req_stale"}))
    assert released["released"] is True
    assert H.lesson_pending_inputs(ctx, H.LessonPendingInputsInput.model_validate({"lessonId": lesson_id}))[
        "inputs"] == []
    reply = H.lesson_turn(ctx, H.LessonTurnInput.model_validate(
        {"action": "reply", "lessonId": lesson_id, "text": "New words.", "requestId": "req_new",
         "basedOnSeq": opened["revision"], "replaces": "req_stale"}))
    assert reply["input"]["state"] == "journaled"


def test_pending_inputs_is_read_only(tmp_path):
    """``lesson.pending_inputs`` writes nothing, not even through a callee (it reads the lock's words only)."""

    from tests.lesson_steps_ls2_helpers import dump

    lesson = _returned(tmp_path)
    before = dump(lesson.repository)
    I.pending_inputs(lesson.repository)
    I.pending_inputs(lesson.repository, lesson_id=lesson.lesson_id, request_ids=["req_back", "req_none"])
    assert dump(lesson.repository) == before
