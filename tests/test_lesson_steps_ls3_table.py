"""Lesson steps LS3-2 (spec_lesson_steps_background_v1 §5.3, §13.5): every row of the resolution table.

For each action, each outcome the table names (success, no-op, refusal) reaches exactly its terminal state, naming
exactly its row (or its disposition), written in the transaction of that row; and a crash (a ``BaseException``: no
handler runs, the transaction rolls back, the lock is let go) **before** that row's commit leaves the input ``pending``
with the row absent, the same id then sent again reaching the state once, while a crash **after** it leaves both
committed, the same id then answered from the outbox row with no further model request. The table's "Interrupted"
column is the crash-before case (and, for outages, the ``pending`` cases at the end). Default lane; fakes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import pytest

from learnloop.algorithm_versions import LESSON_SUGGESTIONS_ALGORITHM_VERSION
from learnloop.daily_plan import lesson_suggestion as SG
from learnloop.teacher import probes as PR
from learnloop.teacher import service as S
from learnloop.vault.loader import load_vault
from tests.deliverable_fixtures import DeliverableFake
from tests.lesson_steps_ls3_helpers import (
    Crash,
    Down,
    Lesson,
    actions,
    crash_at,
    offer_of,
    outbox,
    prediction_turn,
    proposal,
    turn_by_id,
    turns,
)
from tests.teacher_fakes import TeacherFake, check_turn, clients, close_turn, plan_turn
from tests.teacher_te1b_suggestions_helpers import _vault as suggestion_vault
from tests.teacher_te1b_suggestions_helpers import shown  # noqa: F401 - a fixture, used by parameter name
from tests.teacher_te2_probes_helpers import _Lesson, probe_turn


@dataclass
class Case:
    """One input of the table, ready to send: what it reaches and what it names."""

    repository: Any
    lesson_id: Any  # a callable for an opening (its lesson id is minted at admission)
    send: Callable[[str], Any]
    calls: Callable[[], int]
    state: str
    named: str | None = None  # the action of the lesson row the terminal state names
    disposition: str | None = None
    code: str | None = None  # the refusal's error code, when it is not the disposition


def _lesson_id(case: Case, rid: str) -> str:
    row = outbox(case.repository, rid)
    return row["lesson_id"] if row is not None else case.lesson_id


# -- the cases -------------------------------------------------------------------------------------------------------


def _reply(tmp_path, outcome):
    lesson = Lesson(tmp_path, [plan_turn])
    revision = lesson.view["revision"]
    if outcome == "success":
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("reply", {"text": "Tell me more about it."}, request_id=rid,
                                            based_on_seq=revision),
                    lesson.teacher_calls, "journaled", "learner_reply")
    lesson.step("reply", {"text": "Go on."}, script=[{"message": "Here is something new."}])
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": "But what about the first part?"}, request_id=rid,
                                        based_on_seq=revision),
                lesson.teacher_calls, "returned", disposition="stale_revision")


def _reply_empty(tmp_path, outcome):
    lesson = Lesson(tmp_path, [plan_turn])
    return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("reply", {"text": "   "}, request_id=rid),
                lesson.teacher_calls, "returned", disposition="empty", code="validation_error")


def _reply_closed(tmp_path, outcome):
    lesson = Lesson(tmp_path, [plan_turn])
    lesson.step("close")
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": "One more thing."}, request_id=rid),
                lesson.teacher_calls, "returned", disposition="lesson_closed")


class _ProbeLesson:
    """TE2's probe lesson (``_Lesson``), its steps sent under request ids."""

    def __init__(self, tmp_path, turns_, *, served=True):
        self.inner = _Lesson(tmp_path, turns_)
        self.repository, self.lesson_id = self.inner.repository, self.inner.lesson_id
        if served:
            self.inner.generate()
            self.inner.look()

    def probe(self):
        with self.repository.connection() as connection:
            from learnloop.db.stores import lessons as store

            return PR.probes(store.turns(connection, self.lesson_id))[0]

    def step(self, action, payload=None, *, request_id=None, teacher=None, based_on_seq=None):
        return S.take_turn(self.inner.vault(), self.repository, lesson_id=self.lesson_id, action=action,
                           payload=payload or {}, clients=clients(teacher or self.inner.fake),
                           clock=self.inner.clock(), request_id=request_id, based_on_seq=based_on_seq)

    def revision(self):
        return S.view(self.inner.vault(), self.repository, self.lesson_id)["revision"]

    def calls(self):
        return sum(1 for purpose, _p in self.inner.fake.prompts if purpose == "teacher_turn") + len(
            self.inner.fake.grading_contexts)


def _reply_probe_open(tmp_path, outcome):
    lesson = _ProbeLesson(tmp_path, [probe_turn])
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": "Can I skip this?"}, request_id=rid,
                                        based_on_seq=lesson.revision()), lesson.calls,
                "returned", disposition="probe_open")


def _offer_lesson(tmp_path, resolver=None):
    resolver = resolver or DeliverableFake(unmatched=("when diagonalization fails",))
    lesson = Lesson(tmp_path, [proposal, {"message": "Library results."}, {"message": "Next."}], resolver=resolver)
    return lesson, f"t{offer_of(lesson.repository, lesson.lesson_id)['seq']}"


def _library(tmp_path, outcome):
    if outcome == "refusal":
        lesson = Lesson(tmp_path, [proposal], resolver=DeliverableFake(needs=("lo_eigen",)))
        ref = f"t{offer_of(lesson.repository, lesson.lesson_id)['seq']}"  # the library already matched it
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("reply", {"text": f"Library {ref}"}, request_id=rid),
                    lesson.teacher_calls, "returned", disposition="stale_offer")
    lesson, ref = _offer_lesson(tmp_path)
    if outcome == "noop":
        lesson.step("reply", {"text": f"Skip {ref}"})
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("reply", {"text": f"Library {ref}"}, request_id=rid),
                    lesson.teacher_calls, "settled", "topic_declined")
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": f"Library {ref}"}, request_id=rid),
                lesson.teacher_calls, "journaled", "library_lookup")


def _add(tmp_path, outcome):
    lesson, ref = _offer_lesson(tmp_path)
    if outcome == "noop":
        lesson.step("reply", {"text": f"Add {ref}"})
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("reply", {"text": f"Add {ref}"}, request_id=rid),
                    lesson.teacher_calls, "settled", "topic_requested")
    if outcome == "refusal":
        lesson.step("reply", {"text": f"Skip {ref}"})
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("reply", {"text": f"Add {ref}"}, request_id=rid),
                    lesson.teacher_calls, "returned", disposition="stale_offer")
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": f"Add {ref}"}, request_id=rid),
                lesson.teacher_calls, "journaled", "topic_requested")


def _skip(tmp_path, outcome):
    lesson, ref = _offer_lesson(tmp_path)
    if outcome == "noop":
        lesson.step("reply", {"text": f"Skip {ref}"})
        named = "topic_declined"
        state = "settled"
    else:
        named, state = "topic_declined", "journaled"
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": f"Skip {ref}"}, request_id=rid),
                lesson.teacher_calls, state, named)


def _add_changed(tmp_path, outcome):
    """An Add whose resolution changed meanwhile: consumed, journaled as ``topic_refused``."""

    from learnloop.source_retrieval.deliverables import create_lesson_topic

    resolver = DeliverableFake(unmatched=("when diagonalization fails",))
    lesson, ref = _offer_lesson(tmp_path, resolver)
    offer = offer_of(lesson.repository, lesson.lesson_id)
    existing = create_lesson_topic(lesson.vault(), lesson.repository, lesson_id="earlier",
                                   phrase="when diagonalization fails", title="Defective matrices",
                                   statement="Recognize a missing eigenvector.",
                                   subject_id=offer["payload"]["subject_id"])
    resolver.unmatched, resolver.needs = (), (existing["learning_object_id"],)
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("reply", {"text": f"Add {ref}"}, request_id=rid),
                lesson.teacher_calls, "journaled", "topic_refused")


def _prediction(tmp_path, outcome):
    lesson = Lesson(tmp_path, [prediction_turn("P1: what will A do to (1, 0)?")])
    first = lesson.view["open_prediction"]["prediction_ref"]
    if outcome == "success":
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("answer_prediction", {"answer": "It doubles it.", "prediction_ref": first},
                                            request_id=rid),
                    lesson.teacher_calls, "journaled", "prediction_answer")
    lesson.step("reply", {"text": "Wait, why?"}, script=[prediction_turn("P2: and to (0, 1)?")])
    assert lesson.view["open_prediction"]["prediction_ref"] != first
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("answer_prediction", {"answer": "It doubles it.", "prediction_ref": first},
                                        request_id=rid),
                lesson.teacher_calls, "returned", disposition="stale_prediction")


def _check(tmp_path, outcome):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Right."}, check_turn(message="Another one.")])
    ref = lesson.view["open_check"]["check_ref"]
    calls = lambda: lesson.teacher_calls() + lesson.grader_calls()  # noqa: E731
    if outcome == "success":
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"},
                                            request_id=rid), calls, "journaled", "check_answer")
    lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"})
    if outcome == "noop":
        # The same answer to the question it was written for, once that question was answered (a lost response).
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"},
                                            request_id=rid), calls, "settled", "check_answer")
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("answer_check", {"check_ref": ref, "answer": "something else"},
                                        request_id=rid), calls, "returned", disposition="stale_check")


def _probe(tmp_path, outcome):
    lesson = _ProbeLesson(tmp_path, [probe_turn, {"message": "Thanks, now the lesson."}])
    ref = lesson.probe().ref
    answer = "(1, 0), stretched by 3"
    if outcome == "success":
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("answer_probe", {"probe_ref": ref, "answer": answer}, request_id=rid),
                    lesson.calls, "journaled", PR.ANSWER)
    lesson.step("answer_probe", {"probe_ref": ref, "answer": answer})
    if outcome == "noop":
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("answer_probe", {"probe_ref": ref, "answer": answer}, request_id=rid),
                    lesson.calls, "settled", PR.ANSWER)
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("answer_probe", {"probe_ref": ref, "answer": "another answer"},
                                        request_id=rid), lesson.calls, "returned", disposition="stale_probe")


def _stop(tmp_path, outcome):
    lesson = Lesson(tmp_path, [plan_turn, close_turn()])
    if outcome == "refusal":
        lesson.step("close")
        return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("stop", request_id=rid),
                    lesson.teacher_calls, "returned", disposition="lesson_closed")
    return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("stop", request_id=rid),
                lesson.teacher_calls, "journaled", "learner_stop")


def _teach_anyway(tmp_path, outcome):
    lesson = _ProbeLesson(tmp_path, [probe_turn, {"message": "Then let me teach it."}], served=False)
    ref = lesson.probe().ref
    if outcome == "success":
        return Case(lesson.repository, lesson.lesson_id,
                    lambda rid: lesson.step("teach_anyway", {"probe_ref": ref}, request_id=rid), lesson.calls,
                    "done", PR.RETIRED)
    return Case(lesson.repository, lesson.lesson_id,
                lambda rid: lesson.step("teach_anyway", {"probe_ref": "probe_other"}, request_id=rid), lesson.calls,
                "returned", disposition="stale_probe")


def _resume(tmp_path, outcome):
    lesson = Lesson(tmp_path, [plan_turn])
    if outcome == "noop":
        last = turns(lesson.repository, lesson.lesson_id)[-1]["action"]  # nothing waits: the lesson's last row
        return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("resume", request_id=rid),
                    lesson.teacher_calls, "done", last)
    if outcome == "refusal":
        lesson.step("close")
        return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("resume", request_id=rid),
                    lesson.teacher_calls, "returned", disposition="lesson_closed")
    with pytest.raises(S.LessonError):
        lesson.step("reply", {"text": "Go on."}, teacher=Down())
    lesson.fake.turns = [{"message": "Here is the answer you waited for."}]
    return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("resume", request_id=rid),
                lesson.teacher_calls, "done", "teacher_turn")


def _close(tmp_path, outcome):
    lesson = Lesson(tmp_path, [plan_turn])
    if outcome == "noop":
        lesson.step("close")
    return Case(lesson.repository, lesson.lesson_id, lambda rid: lesson.step("close", request_id=rid),
                lesson.teacher_calls, "done", "close")


def _open(tmp_path, outcome, request):
    if outcome in ("success", "refusal"):
        from tests.teacher_fakes import build_teacher_vault

        paths, repository = build_teacher_vault(tmp_path / "vault")
        fake = TeacherFake([plan_turn])
        topic = "lo_eigen" if outcome == "success" else "lo_nowhere"

        def send(rid):
            return S.open_lesson(load_vault(paths.root), repository, entry="learning_object",
                                 learning_object_ids=[topic], clients=clients(fake), request_id=rid)

        calls = lambda: len(fake.prompts)  # noqa: E731
        if outcome == "success":
            return Case(repository, None, send, calls, "journaled", "open")
        return Case(repository, None, send, calls, "returned", disposition="unknown_topic")
    # A suggestion's Start whose lesson is already open (a second Start): settled, naming that lesson's open turn.
    request.getfixturevalue("shown")
    paths, repository = suggestion_vault(tmp_path, version=LESSON_SUGGESTIONS_ALGORITHM_VERSION)
    card = SG.today_suggestion(load_vault(paths.root), repository)
    started = SG.respond(load_vault(paths.root), repository, decision_id=card["decision_id"], response="accepted")
    lesson_id = started["lesson"]["lesson_id"]
    fake = TeacherFake([plan_turn])

    def start(rid):
        return S.open_lesson(load_vault(paths.root), repository, entry="learning_object", clients=clients(fake),
                             origin="router", origin_ref=card["decision_id"], lesson_id=lesson_id, request_id=rid)

    start("req_first_start")
    return Case(repository, lesson_id, start, lambda: len(fake.prompts), "settled", "open", code="lesson_exists")


ROWS: dict[str, Callable[..., Case]] = {
    "reply": _reply, "reply_empty": _reply_empty, "reply_closed": _reply_closed, "reply_probe_open": _reply_probe_open,
    "library": _library, "add": _add, "skip": _skip, "add_changed": _add_changed, "answer_prediction": _prediction,
    "answer_check": _check, "answer_probe": _probe, "stop": _stop, "teach_anyway": _teach_anyway, "resume": _resume,
    "close": _close, "open": _open,
}
#: (row, outcome) for every cell of §5.3's table that is not "—".
CELLS = [
    ("reply", "success"), ("reply", "refusal"), ("reply_empty", "refusal"), ("reply_closed", "refusal"),
    ("reply_probe_open", "refusal"),
    ("library", "success"), ("library", "noop"), ("library", "refusal"),
    ("add", "success"), ("add", "noop"), ("add", "refusal"), ("skip", "success"), ("skip", "noop"),
    ("add_changed", "success"),
    ("answer_prediction", "success"), ("answer_prediction", "refusal"),
    ("answer_check", "success"), ("answer_check", "noop"), ("answer_check", "refusal"),
    ("answer_probe", "success"), ("answer_probe", "noop"), ("answer_probe", "refusal"),
    ("stop", "success"), ("stop", "refusal"),
    ("teach_anyway", "success"), ("teach_anyway", "refusal"),
    ("resume", "success"), ("resume", "noop"), ("resume", "refusal"),
    ("close", "success"), ("close", "noop"),
    ("open", "success"), ("open", "noop"), ("open", "refusal"),
]


def _build(row, outcome, tmp_path, request) -> Case:
    builder = ROWS[row]
    return builder(tmp_path, outcome, request) if row == "open" else builder(tmp_path, outcome)


def _named_rows(case: Case, lesson_id: str | None) -> int:
    return actions(case.repository, lesson_id).count(case.named) if lesson_id else 0


def _send(case: Case, rid: str) -> Any:
    """Send; a refusal (or a settled opening's ``lesson_exists``) is raised, and returned here."""

    try:
        return case.send(rid)
    except S.LessonError as exc:
        return exc


def _assert_reached(case: Case, rid: str, result: Any) -> None:
    row = outbox(case.repository, rid)
    assert row is not None, "the input never reached the outbox"
    assert row["state"] == case.state, (row["state"], row["disposition"])
    if case.state == "returned":
        assert isinstance(result, S.LessonError) and result.code == (case.code or case.disposition)
        assert result.details["input"] == "returned" and result.details["request_id"] == rid
        assert row["disposition"] == case.disposition and row["result_turn_id"] is None
        assert row["payload"] is not None or row["action"] in ("stop", "resume", "close", "teach_anyway")
        return
    if case.code:
        assert isinstance(result, S.LessonError) and result.code == case.code
    else:
        assert not isinstance(result, S.LessonError), result
        assert result["input"]["state"] == case.state and result["input"]["request_id"] == rid
    named = turn_by_id(case.repository, _lesson_id(case, rid), row["result_turn_id"])
    assert named is not None and named["action"] == case.named, (named, case.named)
    assert row["payload"] is None, "the journal holds the words: the payload is released"


@pytest.mark.parametrize(("row", "outcome"), CELLS, ids=[f"{r}-{o}" for r, o in CELLS])
def test_ls3_2_each_cell_reaches_its_terminal_state_naming_its_row(tmp_path, request, row, outcome):
    case = _build(row, outcome, tmp_path, request)
    rid = f"req_{row}_{outcome}"
    _assert_reached(case, rid, _send(case, rid))


CRASH_CELLS = [(row, outcome) for row, outcome in CELLS if outcome in ("success", "noop")]


@pytest.mark.parametrize("when", ["before", "after"])
@pytest.mark.parametrize(("row", "outcome"), CRASH_CELLS, ids=[f"{r}-{o}" for r, o in CRASH_CELLS])
def test_ls3_2_a_crash_at_the_named_rows_commit(tmp_path, request, monkeypatch, row, outcome, when):
    case = _build(row, outcome, tmp_path, request)
    rid = f"req_{row}_{outcome}_{when}"
    prior = _named_rows(case, case.lesson_id)
    with crash_at(monkeypatch, rid, when) as fired:
        with pytest.raises(Crash):
            case.send(rid)
    assert fired["crashed"]
    stored = outbox(case.repository, rid)
    assert stored is not None, "the input is in the outbox before its work"
    lesson_id = _lesson_id(case, rid)
    if when == "before":
        # The row and the state were one transaction: neither committed, and the words are kept.
        assert stored["state"] == "pending" and stored["result_turn_id"] is None
        assert stored["payload"] is not None or stored["action"] in ("stop", "resume", "close", "teach_anyway")
        assert _named_rows(case, lesson_id) == prior, "the named row committed without its input's state"
        _assert_reached(case, rid, _send(case, rid))
        # The resend wrote the row once (the crashed attempt left none); a no-op names a row that was there.
        assert _named_rows(case, lesson_id) == prior + (1 if outcome == "success" else 0)
        return
    # Both committed together; the same id again is answered from the row, with no model request.
    assert stored["state"] == case.state
    named = turn_by_id(case.repository, lesson_id, stored["result_turn_id"])
    assert named is not None and named["action"] == case.named
    calls = case.calls()
    again = _send(case, rid)
    # The answer is the lesson as it stands: its read may finish what the interrupted action owed (a view's recovery,
    # model-free), but a second retry finds nothing more to do.
    count = len(actions(case.repository, lesson_id))
    _send(case, rid)
    assert case.calls() == calls, "a retry of a terminal input made a model request"
    assert len(actions(case.repository, lesson_id)) == count, "a retry of a terminal input wrote a row"
    if case.code:
        assert isinstance(again, S.LessonError) and again.code == case.code
    else:
        assert again["input"] == {"request_id": rid, "lesson_id": lesson_id, "state": case.state,
                                  "disposition": None, "result_turn_id": stored["result_turn_id"]}


# -- the "pending" entries: an outage before the input was used ------------------------------------------------------


def test_ls3_2_a_check_whose_grading_failed_stays_pending_with_its_submission_and_the_same_id_journals_it(tmp_path):
    lesson = Lesson(tmp_path, [check_turn(), {"message": "Right."}])
    ref = lesson.view["open_check"]["check_ref"]
    with pytest.raises(S.LessonError) as failed:
        lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"}, request_id="req_check",
                    teacher=Down(grading=True))
    assert failed.value.code == "grading_unavailable" and failed.value.details["input"] == "pending"
    assert outbox(lesson.repository, "req_check")["state"] == "pending"
    state = S.load_state(lesson.repository, lesson.lesson_id)
    assert S.submission(lesson.repository, state, ref)["request_id"] == "req_check"
    assert "check_answer" not in actions(lesson.repository, lesson.lesson_id)
    view = lesson.step("answer_check", {"check_ref": ref, "answer": "det(A - tI) = 0"}, request_id="req_check")
    assert view["input"]["state"] == "journaled"
    assert actions(lesson.repository, lesson.lesson_id).count("check_answer") == 1


def test_ls3_2_a_probe_answer_whose_grading_failed_stays_pending(tmp_path):
    lesson = _ProbeLesson(tmp_path, [probe_turn, {"message": "Thanks."}])
    ref = lesson.probe().ref
    with pytest.raises(S.LessonError) as failed:
        lesson.step("answer_probe", {"probe_ref": ref, "answer": "(1, 0)"}, request_id="req_probe",
                    teacher=Down(grading=True))
    assert failed.value.code == "grading_unavailable"
    assert outbox(lesson.repository, "req_probe")["state"] == "pending"
    assert lesson.step("answer_probe", {"probe_ref": ref, "answer": "(1, 0)"},
                       request_id="req_probe")["input"]["state"] == "journaled"


def test_ls3_2_an_add_whose_resolver_is_down_stays_pending(tmp_path, monkeypatch):
    from learnloop.teacher import topics as TP

    lesson, ref = _offer_lesson(tmp_path)
    with monkeypatch.context() as patch:
        patch.setattr(TP, "resolve", lambda *args, **kwargs: {"status": "unavailable"})
        with pytest.raises(S.LessonError) as failed:
            lesson.step("reply", {"text": f"Add {ref}"}, request_id="req_add")
    assert failed.value.code == "plan_unavailable" and failed.value.details["input"] == "pending"
    assert outbox(lesson.repository, "req_add")["payload"] == {"text": f"Add {ref}"}
    assert "topic_requested" not in actions(lesson.repository, lesson.lesson_id)
    assert lesson.step("reply", {"text": f"Add {ref}"}, request_id="req_add")["input"]["state"] == "journaled"


def test_ls3_2_a_continue_whose_teacher_is_down_stays_pending_text_free(tmp_path):
    lesson = Lesson(tmp_path, [plan_turn])
    with pytest.raises(S.LessonError):
        lesson.step("reply", {"text": "Go on."}, teacher=Down())
    with pytest.raises(S.LessonError):
        lesson.step("resume", request_id="req_resume", teacher=Down())
    row = outbox(lesson.repository, "req_resume")
    assert row["state"] == "pending" and row["payload"] == {}
    assert S.awaiting_teacher(S.load_state(lesson.repository, lesson.lesson_id))


def test_ls3_2_an_opening_whose_route_is_down_stays_pending_and_opens_under_its_minted_id(tmp_path):
    from tests.teacher_fakes import build_teacher_vault

    paths, repository = build_teacher_vault(tmp_path / "vault")
    providers = clients(TeacherFake([plan_turn]))

    def down():
        raise RuntimeError("route not ready")

    with pytest.raises(RuntimeError):
        S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                      clients=S.Clients(teacher=down, grading=providers.grading), request_id="req_open")
    row = outbox(repository, "req_open")
    assert row["state"] == "pending" and row["lesson_id"].startswith("les_")
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=providers, request_id="req_open")
    assert view["lesson_id"] == row["lesson_id"] and view["input"]["state"] == "journaled"


def test_ls3_2_the_probe_lesson_fixture_is_what_the_cases_need(tmp_path):
    """The probe cases start where the table needs them: a served question (and, for Teach it anyway, one being
    prepared). Guards the fixture, so a case cannot pass vacuously."""

    served = _ProbeLesson(tmp_path / "a", [probe_turn])
    assert served.probe().status == "served"
    preparing = _ProbeLesson(tmp_path / "b", [probe_turn], served=False)
    assert preparing.probe().status == "preparing"
