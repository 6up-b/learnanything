"""Generated delayed checks: a lesson's generated delayed check is sealed until its own Check once, on or after its
date (the follow-up workflow's ``lesson_delayed`` reservation). A leaked delayed check is worthless as a
cold measurement. Before its serve no door has anything to refuse (``tests/test_teacher_te6_sealed_walk.py`` walks
them); from the serving build that publishes it, each door is asked at the date, after an exposure and after the answer.

The doors: the routine serving exclusions every selector reads (the plan pool, the queue, AD's pool, exam pools, the
probe episodes through ``door_sets``); the shared per-item admission (``admission_reason``: a request, i.e. a Check once
or a learner pick, and a routine selector); the plan's queue (``read_due_queue``); the sidecar's (and the phone's) item
door (``refuse_generated_probe_door``) with the follow-up workflow's first-serve claim; the delayed checks' own
candidate rule; the practice index (``find_practice``); remint; the brief and the lesson view; state sync and rebuild.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.clock import FrozenClock, parse_utc
from learnloop.followup_serve import identity
from learnloop.scheduling import lesson_delayed as LD
from learnloop.scheduling.serving_exclusions import admission_reason, routine_serving_exclusions
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import QUESTION, DelayedLesson, force_arm, is_sealed, serve_today


@pytest.fixture
def ready(tmp_path, monkeypatch):
    """A lesson closed with its generated check ready (question admitted, screened, committed)."""

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events
    return lesson, check


def _at(check, days_after_due: int = 0) -> FrozenClock:
    due = parse_utc(f"{check.due}T12:00:00Z")
    return FrozenClock(due + timedelta(days=days_after_due))


def _grade(lesson, item_id, attempt_id):
    """The blind grader's grade (the scripted double, full marks), as the Check once's submit takes it."""

    from learnloop.teacher.checks import grade_answer

    vault = lesson.vault()
    return grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[item_id],
                        attempt_id=attempt_id, answer="(1, 0), by four")[0]


def _gates(lesson, item_id, clock, *, requested):
    vault = lesson.vault()
    exclusions = routine_serving_exclusions(vault, lesson.repository, now=clock.now())
    return exclusions, admission_reason(vault, vault.practice_items[item_id], lesson.repository.practice_item_state(
        item_id), exclusions, None, requested=requested)


def test_before_its_date_it_is_sealed_and_no_build_publishes_it(ready):
    from learnloop.delayed_checks import candidates
    from learnloop.learner_protection import withheld_items
    from learnloop.scheduling.scheduler import read_due_queue

    lesson, check = ready
    item_id = check.item_id
    early = _at(check, -1)
    # The serving build before the date leaves it sealed; a read build never publishes, even on the date.
    serve_today(lesson, early)
    assert item_id not in {s.practice_item_id for s in read_due_queue(lesson.vault(), lesson.repository,
                                                                      clock=_at(check))}
    assert is_sealed(lesson, item_id) and LD.SERVED not in lesson.check().events
    vault = lesson.vault()
    assert item_id not in {s.practice_item_id for s in read_due_queue(vault, lesson.repository, clock=early)}
    assert LD.serve_refusal(lesson.repository, item_id, clock=early) == identity.GENERATED_PROBE_RESERVED
    # Never a vault candidate for any delayed check.
    assert item_id not in {item.id for item in candidates(
        vault, lesson.repository, "lo_eigen", exclude=(), withheld=withheld_items(vault, lesson.repository),
        attempted=set(), revealed=set())}
    # No burn was taken by any of these reads.
    assert lesson.rows("SELECT COUNT(*) FROM generated_probe_burns") == [(0,)]


def test_the_practice_index_remint_and_the_lesson_never_show_it(ready):
    from learnloop.practice_index.admission import PracticeAdmission

    lesson, check = ready
    item_id = check.item_id
    assert item_id not in lesson.vault().practice_items
    serve_today(lesson, _at(check))
    vault = lesson.vault()
    for days in (0, 3):
        # find_practice (and the dossiers it feeds) never lists it once published, on its date or after.
        admission = PracticeAdmission.load(vault, lesson.repository, clock=_at(check, days))
        assert admission.exclusion_reason(vault, vault.practice_items[item_id]) == "inactive_state"
    assert QUESTION not in str(lesson.look()) and QUESTION not in lesson.fake.all_prompts()


def test_on_its_date_only_its_own_check_opens_it_and_the_first_serve_burns_it(ready):
    from learnloop_sidecar.errors import SidecarError
    from learnloop_sidecar.serving import refuse_generated_probe_door

    lesson, check = ready
    due = _at(check)
    # The day's serving build serves it, so it publishes it: an ordinary parked item from here.
    queue = serve_today(lesson, due)
    item_id, vault = check.item_id, lesson.vault()
    assert item_id in {s.practice_item_id for s in queue}
    exclusions, reason = _gates(lesson, item_id, due, requested=True)
    assert item_id in exclusions.lesson_delayed_due_ids and reason is None
    # A routine selector (no request) still never offers it, and it stays in the reserved set for every other one.
    assert _gates(lesson, item_id, due, requested=False)[1] is not None and item_id in exclusions.item_ids
    from learnloop.scheduling.scheduler import read_due_queue

    queue = read_due_queue(vault, lesson.repository, clock=due)
    assert item_id in {s.practice_item_id for s in queue}
    # The item door: its due Check once opens it and burns it on this device.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("learnloop.scheduling.lesson_delayed.utc_now_iso", lambda clock=None: due.now().isoformat())
        refuse_generated_probe_door(None, lesson.repository, vault.practice_items[item_id], serve=True)
        assert lesson.rows("SELECT kind, surface FROM generated_probe_burns WHERE practice_item_id = ?",
                           (item_id,)) == [("served", "desktop")]
        # Another device is refused its one administration.
        with pytest.raises(SidecarError) as refused:
            refuse_generated_probe_door(object(), lesson.repository, vault.practice_items[item_id], serve=True,
                                        phone_probes=True)
        assert refused.value.code == identity.GENERATED_PROBE_CLOSED


def test_an_exposure_since_it_was_ready_withdraws_it_unserved(ready):
    from learnloop.attempts.reveal_ledger import record_reveal_strict

    lesson, check = ready
    item_id = check.item_id
    due = _at(check)
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis="test", clock=FrozenClock(due.now() - timedelta(hours=1)))
    assert item_id not in LD.due_items(lesson.repository, now=due.now().isoformat())
    # The day's serving build finds the exposure, records it and never publishes the question.
    assert item_id not in {s.practice_item_id for s in serve_today(lesson, due)}
    check = lesson.check()
    assert check.events[LD.EXPOSED]["reason"] == "answer_shown_since" and LD.SERVED not in check.events
    assert is_sealed(lesson, item_id)
    assert LD.serve_refusal(lesson.repository, item_id, clock=due) == identity.GENERATED_PROBE_CLOSED
    assert LD.state(lesson.repository, check)["state"] == LD.EXPOSED


def test_after_its_answer_it_is_closed_everywhere_and_stays_closed_after_sync_and_rebuild(ready):
    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
    from learnloop.substrate.state_sync import sync_vault_state

    lesson, check = ready
    item_id = check.item_id
    due = _at(check)
    serve_today(lesson, due)
    assert identity.claim_serve(lesson.repository, item_id, surface="desktop", presentation_id=None,
                                clock=due).granted
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid

    attempt_id = new_ulid()
    grade = _grade(lesson, item_id, attempt_id)
    apply_attempt(lesson.vault(), lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=item_id, learner_answer_md="(1, 0), by four",
                           attempt_type="independent_attempt", hints_used=0),
        attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()), clock=due)
    check = lesson.check()
    assert LD.state(lesson.repository, check)["state"] == LD.ANSWERED
    later = _at(check, 1)
    assert item_id not in LD.due_items(lesson.repository, now=later.now().isoformat())
    assert identity.claim_serve(lesson.repository, item_id, surface="phone", presentation_id=None).granted is False
    assert item_id in identity.door_sets(lesson.repository)[0]
    rebuild_all_derived_state(lesson.vault(), lesson.repository)
    sync_vault_state(lesson.vault(), lesson.repository)
    state = lesson.repository.practice_item_state(item_id)
    assert state is None or not state.active
    assert _gates(lesson, item_id, later, requested=True)[1] is not None
    # Never reminted into a practice item from its answer.
    from learnloop.diagnosis.probe_remint import ProbeRemintError, remint_probe_as_practice_item

    with pytest.raises(ProbeRemintError):
        remint_probe_as_practice_item(lesson.paths.root, lesson.vault(), lesson.repository, attempt_id=attempt_id)
    # Never held out for an exam either (exam pools leave every generated identity out).
    from learnloop.followup_serve.identity import generated_probe_ids

    assert item_id in generated_probe_ids(lesson.repository)
