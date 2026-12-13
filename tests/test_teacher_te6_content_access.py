"""Generated delayed checks: one content-access decision for a lesson's generated delayed check, asked by every door
that serves, lists, inspects or puts the question into a model's prompt (the follow-up workflow's ``lesson_delayed``
row).

Until the serving build on its date publishes it, the question is sealed and no door has anything to decide
(``tests/test_teacher_te6_sealed_walk.py``). From then the decision (``followup_serve.delayed_access``) has four
answers: reserved (published, not opened yet), served and unanswered,
answered (its feedback may show the question and key) and withdrawn (failed its screen, never written, or exposed:
never shown, never served). A cold check whose question leaked is worthless as a measurement, so a door that shows
the question or key of a reserved, open or withdrawn check is a defect, and so is one that serves an answered check
again as practice on any device.
"""

from __future__ import annotations

import json
from datetime import timedelta
from types import SimpleNamespace

import pytest

from learnloop.clock import FrozenClock, parse_utc
from learnloop.followup_serve import identity
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import KEY, QUESTION, DelayedLesson, force_arm, is_sealed, serve_today


@pytest.fixture
def ready(tmp_path, monkeypatch):
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events
    return lesson, check


@pytest.fixture
def served(ready):
    """The ready check on its date, after the day's serving build published it (not opened yet)."""

    lesson, check = ready
    serve_today(lesson, _at(check))
    assert LD.SERVED in lesson.check().events
    return lesson, check


def _at(check, days_after_due: int = 0) -> FrozenClock:
    return FrozenClock(parse_utc(f"{check.due}T12:00:00Z") + timedelta(days=days_after_due))


def _inspect(lesson, entity_id: str) -> dict:
    from learnloop_sidecar.handlers.inspector import InspectInput, inspect_entity

    ctx = SimpleNamespace(require_vault=lambda: (lesson.vault(), lesson.repository), request_origin=None)
    return inspect_entity(ctx, InspectInput(id=entity_id))


def _shows_the_question(payload) -> bool:
    text = json.dumps(payload, default=str)
    return QUESTION in text or KEY in text


def _door(lesson, item_id, clock, *, origin=None, serve=True, phone_probes=False):
    from learnloop_sidecar.serving import refuse_generated_probe_door

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("learnloop.scheduling.lesson_delayed.utc_now_iso", lambda clock_=None: clock.now().isoformat())
        refuse_generated_probe_door(origin, lesson.repository, lesson.vault().practice_items[item_id], serve=serve,
                                    phone_probes=phone_probes)


def _answer(lesson, item_id, clock) -> str:
    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    vault = lesson.vault()
    attempt_id = new_ulid()
    grade = grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[item_id],
                         attempt_id=attempt_id, answer="(1, 0), by four")[0]
    apply_attempt(vault, lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=item_id, learner_answer_md="(1, 0), by four",
                           attempt_type="independent_attempt", hints_used=0),
        attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()), clock=clock)
    return attempt_id


def _expose(lesson, check):
    from learnloop.attempts.reveal_ledger import record_reveal_strict

    due = _at(check)
    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis="test", clock=FrozenClock(due.now() - timedelta(hours=1)))
    assert LD.serve_refusal(lesson.repository, check.item_id, clock=due) == identity.GENERATED_PROBE_CLOSED


def test_the_decision_names_each_state(ready):
    from learnloop.followup_serve import delayed_access as DA

    lesson, check = ready
    item_id = check.item_id
    # Sealed: no item and no identity, so nothing for the decision to answer.
    assert is_sealed(lesson, item_id) and DA.access(lesson.repository, item_id) is None
    serve_today(lesson, _at(check))
    assert DA.access(lesson.repository, item_id) == DA.RESERVED
    assert DA.access(lesson.repository, "pi_eig_1") is None
    due = _at(check)
    _door(lesson, item_id, due)
    assert DA.access(lesson.repository, item_id) == DA.SERVED
    _answer(lesson, item_id, due)
    assert DA.access(lesson.repository, item_id) == DA.ANSWERED


def test_the_inspector_neither_shows_nor_suggests_a_reserved_check(ready):
    from learnloop_sidecar.errors import SidecarError

    lesson, check = ready
    item_id = check.item_id
    # Sealed: the inspector has no item by that id (what it finds instead shows nothing of the question).
    found = _inspect(lesson, item_id)
    assert found.get("kind") != "practice_item" and not _shows_the_question(found)
    serve_today(lesson, _at(check))
    with pytest.raises(SidecarError) as refused:
        _inspect(lesson, item_id)
    assert refused.value.code == identity.GENERATED_PROBE_RESERVED
    # Searching the inspector by a word of the question or the key lists nothing that names it.
    for query in ("stretch", "kestrel"):
        assert not _shows_the_question(_inspect(lesson, query)) and item_id not in json.dumps(_inspect(lesson, query))


def test_a_withdrawn_check_stays_unreadable_by_a_sessionless_read(served):
    from learnloop_sidecar.errors import SidecarError

    lesson, check = served
    _expose(lesson, check)
    for clock in (_at(check), _at(check, 3)):
        with pytest.raises(SidecarError) as refused:
            _door(lesson, check.item_id, clock, serve=False)
        assert refused.value.code == identity.GENERATED_PROBE_CLOSED
    with pytest.raises(SidecarError):
        _inspect(lesson, check.item_id)


def test_an_open_check_is_not_readable_without_its_session(served):
    from learnloop_sidecar.errors import SidecarError

    lesson, check = served
    due = _at(check)
    _door(lesson, check.item_id, due)
    with pytest.raises(SidecarError):
        _door(lesson, check.item_id, due, serve=False)


def test_an_answered_check_is_feedback_on_every_read_and_never_practice_again(served):
    from learnloop_sidecar.errors import SidecarError

    lesson, check = served
    item_id = check.item_id
    due = _at(check)
    _door(lesson, item_id, due)
    _answer(lesson, item_id, due)
    # Its feedback may show the question and key: the sessionless read and the inspector pass.
    _door(lesson, item_id, due, serve=False)
    assert _shows_the_question(_inspect(lesson, item_id))
    # The same device's stale link does not open it again as practice, nor does the other device.
    for origin, phone_probes in ((None, False), (object(), True), (object(), False)):
        with pytest.raises(SidecarError) as refused:
            _door(lesson, item_id, _at(check, 1), origin=origin, phone_probes=phone_probes)
        assert refused.value.code == identity.GENERATED_PROBE_CLOSED


def test_the_shared_model_context_withholding_covers_it_until_it_is_answered(ready):
    from learnloop.learner_protection import withheld_items

    lesson, check = ready
    item_id = check.item_id
    # Sealed: no vault item to withhold (the walk shows nothing reaches a model context).
    assert item_id not in lesson.vault().practice_items
    # A second lesson's author on the same LO never sees the first check's question among the prompts not to repeat.
    from learnloop.followup_run.admission import _template_and_card
    from learnloop.followup_run.lesson_delayed import _context

    vault = lesson.vault()
    template, card = _template_and_card(vault, lesson.repository, "lo_eigen", lesson.clock())
    context, _refs = _context(vault, lesson.repository, learning_object_id="lo_eigen", card=card, template=template)
    assert not any(QUESTION in prompt for prompt in context.existing_prompts)
    due = _at(check)
    serve_today(lesson, due)
    assert withheld_items(lesson.vault(), lesson.repository).reason(item_id) is not None
    _door(lesson, item_id, due)
    assert withheld_items(lesson.vault(), lesson.repository).reason(item_id) is not None
    _answer(lesson, item_id, due)
    assert withheld_items(lesson.vault(), lesson.repository).reason(item_id) is None


def test_the_phone_serves_a_due_check_without_the_probe_switch(served):
    """Its own reservation rules and ordinary phone eligibility decide, not ``mobile.phone_probes``."""

    lesson, check = served
    due = _at(check)
    _door(lesson, check.item_id, due, origin=object(), phone_probes=False)
    assert lesson.rows("SELECT kind, surface FROM generated_probe_burns WHERE practice_item_id = ?",
                       (check.item_id,)) == [("served", "phone")]
