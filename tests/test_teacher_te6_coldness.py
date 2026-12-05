"""Teacher TE6: a generated delayed check is a cold measurement only if nothing on its topic was shown from the
moment it was committed to the moment it is answered (spec_teacher_v2 §7.2 step 4).

Exposure is tracked from the commitment, so another lesson that re-teaches the LO while the question is still being
written counts, and it is checked again in the answer's transaction, so something shown between opening the check and
submitting it counts too. A non-cold answer is recorded as what it is: primed (the attempt row every reader of
assistance reads: mastery, the lesson weight, delivery and replay), with the exposure on the check's ledger.
"""

from __future__ import annotations

from datetime import timedelta

from learnloop.clock import FrozenClock, parse_utc, utc_now_iso
from learnloop.followup_serve import identity
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedLesson, force_arm, serve_today


def _another_lesson_checks_the_lo(lesson, at: str) -> None:
    """Lesson B, on the same LO, checks it (re-teaching): its lesson row and one answered check."""

    from learnloop.db.stores import lessons as store

    with lesson.repository.atomic(), lesson.repository.connection() as connection:
        other = store.insert_lesson(connection, {
            "driver": "desktop", "origin": "learner_pick", "entry": "learning_object", "goal_text": "eigenvectors again",
            "goal": {}, "learning_object_ids": ["lo_eigen"], "doctrine_version": "d", "brief_version": "b",
            "algorithm_version": lesson.vault().config.algorithms.algorithm_version, "opened_at": at})
        store.insert_check(connection, {
            "lesson_id": other, "node_id": "m1", "check_ref": "c1", "learning_object_id": "lo_eigen",
            "minted_item_id": "pi_eig_2", "status": "withdrawn", "created_at": at})


def _due(check) -> FrozenClock:
    return FrozenClock(parse_utc(f"{check.due}T12:00:00Z"))


def test_another_lesson_on_the_lo_before_the_question_was_ready_exposes_it(tmp_path, monkeypatch):
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    # While the question is still being written (the job not run yet), another lesson re-teaches the LO.
    _another_lesson_checks_the_lo(lesson, utc_now_iso(lesson.clock()))
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events
    due = _due(check)
    assert check.item_id not in LD.due_items(lesson.repository, now=due.now().isoformat())
    assert LD.serve_refusal(lesson.repository, check.item_id, clock=due) == identity.GENERATED_PROBE_CLOSED
    assert lesson.check().events[LD.EXPOSED]["reason"] == "retaught_since"


def test_an_exposure_between_opening_and_submitting_makes_the_answer_primed_and_the_check_exposed(tmp_path,
                                                                                                   monkeypatch):
    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    due = _due(check)
    serve_today(lesson, due)
    assert LD.serve_refusal(lesson.repository, check.item_id, clock=due) is None
    assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                clock=due).granted
    # Opened; before the learner submits, another lesson re-teaches the LO on another device.
    _another_lesson_checks_the_lo(lesson, (due.now() + timedelta(minutes=1)).isoformat().replace("+00:00", "Z"))
    submitted = FrozenClock(due.now() + timedelta(minutes=5))
    vault = lesson.vault()
    attempt_id = new_ulid()
    grade = grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[check.item_id],
                         attempt_id=attempt_id, answer="(1, 0), by four")[0]
    apply_attempt(vault, lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=check.item_id, learner_answer_md="(1, 0), by four",
                           attempt_type="independent_attempt", hints_used=0),
        attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()), clock=submitted)
    [(primed,)] = lesson.rows("SELECT primed FROM practice_attempts WHERE id = ?", (attempt_id,))
    assert primed == 1
    after = lesson.check()
    assert after.events[LD.EXPOSED]["reason"] == "retaught_since"
    assert after.events[LD.EXPOSED]["detail"].get("attempt_id") == attempt_id
    # The lesson weight's difficulty offset learns nothing from a non-cold answer.
    from learnloop.learner import lesson_weight as LW

    assert LW.replay_state(lesson.vault(), lesson.repository).source_offset_updates == 0


def test_the_committing_lessons_own_display_is_the_screens_not_an_exposure(tmp_path, monkeypatch):
    """A reveal the lesson itself recorded on the LO after the commitment (its teaching text, basis ``lesson:<id>``)
    was judged by the screen; the same reveal from any other surface during the lesson exposes the check."""

    from learnloop.attempts.reveal_ledger import record_reveal_strict

    def run(basis_of):
        force_arm(monkeypatch, "generated")
        lesson = DelayedLesson(tmp_path / basis_of("x"), [plan_turn])
        lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
        record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=1.0,
                             learning_object_id="lo_eigen", basis=basis_of(lesson.lesson_id), clock=lesson.clock())
        lesson.run_jobs()
        lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
        check = lesson.check()
        return LD.serve_refusal(lesson.repository, check.item_id, clock=_due(check))

    assert run(lambda lesson_id: f"lesson:{lesson_id}") is None
    assert run(lambda lesson_id: "tutor") == identity.GENERATED_PROBE_CLOSED
