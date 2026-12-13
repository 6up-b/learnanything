"""Generated delayed checks: a lesson's generated delayed check across a job retry, its exposure rule and its readings.

A retry that read an admitted check before the close never screens it again after the close did. The self-grade
disclosure of the exact frozen, unchanged submission is not an exposure of the check it answers. Exposure while the
committing lesson is open is cumulative over the window, not judged row by row. Answering an inline check after the
upgrade keeps a node closed before it on its predecessor's allocation. A delivery read as of an instant never sees a
later answer.
"""

from __future__ import annotations

import json
from datetime import timedelta

from learnloop.clock import FrozenClock
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import check_turn, close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import (
    DelayedAuthor, DelayedLesson, answer_check, due_clock, force_arm, is_sealed, serve_today,
)

WORKED = ("Worked example: Find the eigenvalues of [[2,0],[0,5]] using the characteristic polynomial. "
          "They are 2 and 5.")


def _landed(tmp_path, monkeypatch, *, author=None, **kwargs) -> DelayedLesson:
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=author, **kwargs)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    return lesson


def _ready(tmp_path, monkeypatch) -> tuple[DelayedLesson, LD.DelayedCheck]:
    lesson = _landed(tmp_path, monkeypatch)
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events
    return lesson, check


def _iso(clock) -> str:
    return clock.now().isoformat().replace("+00:00", "Z")


# --- a retry across the close -------------------------------------------------------------------------------------


def test_a_retry_that_read_the_check_before_the_close_never_screens_it_again(tmp_path, monkeypatch):
    """The job admitted the question while the lesson was open; a retry of the job read it as still being written,
    and the learner closed the lesson (whose close screened it: it restates the lesson's worked example) before the
    retry screened it. The retry's screen, handed the check it read before the close and an empty exposure (against
    which the question would pass), must not screen it a second time."""

    from learnloop.teacher import delayed_generated as DG

    author = DelayedAuthor({"prompt": "Find the eigenvalues of [[2,0],[0,5]] using the characteristic polynomial.",
                            "key": "they are two and five"})
    lesson = _landed(tmp_path, monkeypatch, author=author)
    lesson.act("reply", {"text": "show me one"}, turns=[{"message": WORKED}])
    lesson.run_jobs()
    read_by_the_retry = lesson.check()
    assert LD.ADMITTED in read_by_the_retry.events and LD.READY not in read_by_the_retry.events
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    vault = lesson.vault()
    state = DG.screen_and_commit(vault, lesson.repository, read_by_the_retry,
                                 exposure=DG.exposure_of(vault, (), (), ()), due="2026-11-20", clock=lesson.clock())
    assert state == LD.MISSING
    check = lesson.check()
    assert check.events[LD.MISSING]["reason"] == "restates_lesson"
    assert LD.READY not in check.events
    assert lesson.rows("SELECT COUNT(*) FROM commitments WHERE created_action = 'test_me_later' AND id IN "
                       "(SELECT commitment_id FROM lesson_delayed_checks WHERE commitment_id IS NOT NULL)") == [(0,)]
    assert is_sealed(lesson, check.item_id)


def test_the_receipt_keeps_the_screen_inputs_of_every_generated_check(tmp_path, monkeypatch):
    """Whatever a retry needs to screen is on the receipt, for a check screened at the close as for one still being
    written: no screen ever runs against an empty lesson."""

    lesson = _landed(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "show me one"}, turns=[{"message": WORKED}])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    [raw] = lesson.rows("SELECT receipt_json FROM lesson_receipts WHERE lesson_id = ?", (lesson.lesson_id,))
    screen = json.loads(raw[0]).get("delayed_screen") or {}
    assert any("[[2,0],[0,5]]" in text for text in screen.get("texts") or ())


# --- the own self-grade ----------------------------------------------------------------------------------------


def _self_graded_answer(lesson, check, *, trace: str, submitted: str, waited: timedelta = timedelta(minutes=5)):
    """The check served and opened; its trace frozen under a retry key and the key shown for a plain self-grade;
    then the answer committed ``waited`` after the opening (``submitted``: the frozen trace unchanged, or edited)."""

    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.attempts.reveal_ledger import record_self_grade_disclosure_display
    from learnloop.followup_serve import identity
    from learnloop.ids import new_ulid
    from learnloop.serve_eligibility import trace_hash
    from learnloop.teacher.checks import grade_answer

    due = due_clock(check)
    serve_today(lesson, due)
    assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                clock=due).granted
    shown = FrozenClock(due.now() + timedelta(minutes=2))
    record_self_grade_disclosure_display(lesson.repository, practice_item_id=check.item_id, submission_id="sub-1",
                                         frozen_hash=trace_hash(trace), display_id="d1",
                                         learning_object_id="lo_eigen", clock=shown)
    # A worker pass while the self-grade is pending withdraws nothing: the display is this administration's own.
    assert LD.record_exposures(lesson.repository, algorithm_version=lesson.vault().config.algorithms.algorithm_version,
                               clock=FrozenClock(due.now() + timedelta(minutes=3))) == 0
    vault = lesson.vault()
    attempt_id = new_ulid()
    grade = grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[check.item_id],
                         attempt_id=attempt_id, answer=submitted)[0]
    apply_attempt(vault, lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=check.item_id, learner_answer_md=submitted,
                           attempt_type="independent_attempt", hints_used=0, submission_id="sub-1"),
        attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()), clock=FrozenClock(due.now() + waited))
    [(primed,)] = lesson.rows("SELECT primed FROM practice_attempts WHERE id = ?", (attempt_id,))
    return primed, lesson.check()


def _answer_at(lesson, check, at, *, answer: str = "(1, 0), by four") -> int:
    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    vault = lesson.vault()
    attempt_id = new_ulid()
    grade = grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[check.item_id],
                         attempt_id=attempt_id, answer=answer)[0]
    apply_attempt(vault, lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=check.item_id, learner_answer_md=answer,
                           attempt_type="independent_attempt", hints_used=0),
        attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()), clock=at)
    [(primed,)] = lesson.rows("SELECT primed FROM practice_attempts WHERE id = ?", (attempt_id,))
    return primed


def test_the_self_grade_of_the_frozen_unchanged_submission_is_not_an_exposure(tmp_path, monkeypatch):
    lesson, check = _ready(tmp_path, monkeypatch)
    primed, after = _self_graded_answer(lesson, check, trace="(1, 0), by four", submitted="(1, 0), by four")
    assert primed == 0 and LD.EXPOSED not in after.events


def test_an_answer_edited_after_the_key_was_shown_is_exposed(tmp_path, monkeypatch):
    lesson, check = _ready(tmp_path, monkeypatch)
    primed, after = _self_graded_answer(lesson, check, trace="(1, 0)", submitted="(1, 0), by four")
    assert primed == 1 and after.events[LD.EXPOSED]["reason"] == "answer_shown_since"


def test_an_answer_edited_after_the_key_was_shown_stays_exposed_however_long_it_waited(tmp_path, monkeypatch):
    """The key of this very question was shown while the draft waited; a routine display's coverage (about a day)
    ending before the edited answer is sent does not make the answer cold again."""

    lesson, check = _ready(tmp_path, monkeypatch)
    primed, after = _self_graded_answer(lesson, check, trace="(1, 0)", submitted="(1, 0), by four",
                                        waited=timedelta(days=2))
    assert primed == 1 and after.events[LD.EXPOSED]["reason"] == "answer_shown_since"


def test_a_recorded_exposure_holds_in_the_answers_transaction(tmp_path, monkeypatch):
    """The worker recorded the check exposed (a sibling's key shown on its LO from another surface); the answer,
    sent after that display's coverage ended, is still not cold: the recorded exposure is terminal."""

    from learnloop.attempts.reveal_ledger import record_self_grade_disclosure_display
    from learnloop.followup_serve import identity
    from learnloop.serve_eligibility import trace_hash

    lesson, check = _ready(tmp_path, monkeypatch)
    due = due_clock(check)
    serve_today(lesson, due)
    assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                clock=due).granted
    record_self_grade_disclosure_display(lesson.repository, practice_item_id="pi_eig_1", submission_id="other",
                                         frozen_hash=trace_hash("x"), display_id="d-other",
                                         learning_object_id="lo_eigen",
                                         clock=FrozenClock(due.now() + timedelta(minutes=1)))
    assert LD.record_exposures(lesson.repository, algorithm_version=lesson.vault().config.algorithms.algorithm_version,
                               clock=FrozenClock(due.now() + timedelta(minutes=2))) == 1
    assert LD.EXPOSED in lesson.check().events
    assert _answer_at(lesson, check, FrozenClock(due.now() + timedelta(days=2))) == 1


# --- cumulative exposure while the lesson is open --------------------------------------------------------------


def test_exposure_while_the_lesson_is_open_is_cumulative_over_the_window(tmp_path, monkeypatch):
    """Two reveals on sibling items of the LO from another surface during the lesson, each below the house
    threshold, together over it: the check is exposed. The lesson's own displays stay the screen's."""

    from learnloop.attempts.reveal_ledger import record_reveal_strict

    lesson = _landed(tmp_path, monkeypatch)
    lesson.run_jobs()
    for item_id in ("pi_eig_1", "pi_eig_2"):
        record_reveal_strict(lesson.repository, practice_item_id=item_id, source_kind="tutor_answer", amount=0.2,
                             learning_object_id="lo_eigen", basis="tutor", clock=lesson.clock())
    # The lesson's own display, however large, is the screen's and is not counted.
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_3", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis=f"lesson:{lesson.lesson_id}", clock=lesson.clock())
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.exposure_since(lesson.repository, check, now=_iso(due_clock(check))) == "answer_shown_since"


def test_one_small_reveal_while_the_lesson_is_open_does_not_expose_it(tmp_path, monkeypatch):
    from learnloop.attempts.reveal_ledger import record_reveal_strict

    lesson = _landed(tmp_path, monkeypatch)
    lesson.run_jobs()
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=0.2,
                         learning_object_id="lo_eigen", basis="tutor", clock=lesson.clock())
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_3", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis=f"lesson:{lesson.lesson_id}", clock=lesson.clock())
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.exposure_since(lesson.repository, check, now=_iso(due_clock(check))) is None


# --- an inline check after the upgrade --------------------------------------------------------------------------


def test_an_inline_check_answered_after_the_upgrade_keeps_the_predecessors_allocation(tmp_path, monkeypatch):
    from learnloop.algorithm_versions import DELAYED_GENERATED_ALGORITHM_VERSION, REVISED_PROBE_READING_ALGORITHM_VERSION
    from tests.helpers import set_algorithm_version

    lesson = _landed(tmp_path, monkeypatch, version=REVISED_PROBE_READING_ALGORITHM_VERSION)
    set_algorithm_version(lesson.paths, DELAYED_GENERATED_ALGORITHM_VERSION)
    lesson.act("reply", {"text": "Go on."}, turns=[check_turn("n1")])
    lesson.act("answer_check", {"answer": "det(A - tI) = 0"}, turns=[close_turn("That is all for today.")],
               right=True)
    [(raw,)] = lesson.rows("SELECT weight_inputs_json FROM lesson_checks WHERE node_id = 'n1'")
    reference = json.loads(raw)["pool"]["reference"]
    # The forecast's reference, as it was committed: a vault item, no draw (the node closed below the tag).
    assert "draw" not in reference and reference["item_id"] in {"pi_eig_1", "pi_eig_2", "pi_eig_3"}
    assert lesson.rows("SELECT COUNT(*) FROM lesson_delayed_checks") == [(0,)]


# --- a reading as of an instant ---------------------------------------------------------------------------------


def test_a_later_answer_never_changes_an_earlier_delivery_reading(tmp_path, monkeypatch):
    from learnloop.attempts.reveal_ledger import record_reveal_strict
    from learnloop.daily_plan import check_delivery as CD
    from learnloop.followup_serve import identity

    lesson, check = _ready(tmp_path, monkeypatch)
    due = due_clock(check)
    serve_today(lesson, due)
    assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                clock=due).granted
    # An answer on the LO is shown from another surface; no door or worker records it on the ledger yet.
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis="tutor",
                         clock=FrozenClock(due.now() + timedelta(hours=1)))
    as_of = _iso(FrozenClock(due.now() + timedelta(hours=2)))

    def reading():
        [trial] = [t for t in CD.classify(lesson.repository, as_of=as_of, config=lesson.vault().config)
                   if t.regime == CD.GENERATED_REGIME]
        return trial.outcome, trial.reason

    before = reading()
    assert before == (CD.FAILURE, "generated_exposed")
    answer_check(lesson, check.item_id, FrozenClock(due.now() + timedelta(days=1)))
    assert reading() == before
    assert LD.state(lesson.repository, lesson.check(), now=as_of)["state"] != LD.ANSWERED
