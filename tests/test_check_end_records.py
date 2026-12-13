"""What ended a check on your own before any attempt: one decision record per end, at the writer that ended it.

The delayed checks' worker, a serving door and the serving build each end a lesson's generated delayed check when its
topic was shown since its commitment; the end's own row stores one reason for three branches of the rule. The record
beside it keeps which branches held, the rows and checks each counted, the verdicts applied and the instant, so a later
reader can say which rule ended it and whether lesson replies the learner had not opened alone decided it. A
certification probe withdrawn in the cold lane keeps the decision it acted on. Recording never changes the end.
"""

from __future__ import annotations

import pytest

from learnloop import provenance
from learnloop.attempts import check_end_records as CE
from learnloop.attempts import delayed_check_exposure as DC
from learnloop.db.stores import lessons as store
from learnloop.scheduling import lesson_delayed as LD
from tests.lesson_replies_helpers import (
    ITEM, LO, SIBLING, TAG, at, basic, iso, lesson, reading_fixtures, ready_check, reveal, turn,
)


def _records(repository, *, kind: str = CE.KIND) -> list[provenance.DecisionRecord]:
    with repository.connection() as connection:
        return [record for record in provenance.read_kind(connection, kind)]


def _retaught(repository, *, seconds: float, check_id: str = "lc_other") -> str:
    lesson(repository, "les_other")
    with repository.atomic():
        store.insert_check(repository.connection(), {
            "id": check_id, "lesson_id": "les_other", "node_id": "n1", "check_ref": "c1", "learning_object_id": LO,
            "minted_item_id": "pi_minted", "status": "withdrawn", "created_at": iso(seconds)})
    return check_id


def _ready(tmp_path, *, sibling: bool = True, closed_at: str | None = None):
    env = basic(tmp_path, sibling=sibling)
    lesson(env.repository, "les_c", closed_at=closed_at)
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    return env


def _check(repository) -> LD.DelayedCheck:
    return LD.checks(repository, item_id=ITEM)[("les_c", "n1", "retention")]


def _exposed_id(repository) -> str:
    with repository.connection() as connection:
        return CE.event_id(connection, lesson_id="les_c", node_id="n1", purpose="retention", event=LD.EXPOSED)


# -- the three exposure writers ----------------------------------------------------------------------------------------


def test_the_worker_records_every_holding_branch_with_the_rows_each_counted(tmp_path):
    env = _ready(tmp_path)
    own = reveal(env.repository, 10, item=ITEM, amount=0.5)
    lesson_row = reveal(env.repository, 11, item=SIBLING, amount=0.3, lesson_id="les_other_display")
    check_id = _retaught(env.repository, seconds=12)
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = _records(env.repository)
    assert (record.status, record.decided_by, record.rule) == ("withdrawn", CE.WORKER, DC.ANSWER_SHOWN_SINCE)
    assert (record.subject_kind, record.subject_id) == ("item", ITEM)
    assert (record.detail_table, record.detail_id) == ("lesson_delayed_checks", _exposed_id(env.repository))
    facts = record.facts
    # Every branch that holds, not only the first; each with what it counted.
    assert facts["holding"] == ["own_item", "topic", "retaught"]
    assert facts["own_item"] == [own] and set(facts["topic"]) == {own, lesson_row}
    assert facts["retaught"] == [check_id] and "after_close" not in facts
    assert facts["topic_total"] == pytest.approx(0.8)
    assert (facts["at"], facts["since"], facts["lesson_end"]) == (iso(100), iso(0), iso(100))
    assert facts["agrees"] is True and (facts["lesson"], facts["node"], facts["learning_object"]) == (
        "les_c", "n1", LO)
    assert facts["causes"] == [CE.LESSON_REPLY, CE.RE_TEACHING, CE.TUTOR_ANSWER]
    assert record.versions == {"algorithm_version": TAG}
    # The end itself is as it always was.
    exposed = _check(env.repository).events[LD.EXPOSED]
    assert exposed["reason"] == DC.ANSWER_SHOWN_SINCE and exposed["detail"] == {"at": "worker"}


def test_a_door_records_the_cause_it_never_stored_before(tmp_path):
    from learnloop.followup_serve import identity

    env = _ready(tmp_path)
    check_id = _retaught(env.repository, seconds=10)
    assert LD.serve_refusal(env.repository, ITEM, clock=at(100)) == identity.GENERATED_PROBE_CLOSED
    [record] = _records(env.repository)
    assert (record.decided_by, record.rule) == (CE.DOOR, DC.RETAUGHT_SINCE)
    assert record.facts["holding"] == ["retaught"] and record.facts["retaught"] == [check_id]
    assert record.facts["causes"] == [CE.RE_TEACHING] and record.detail_id == _exposed_id(env.repository)
    # The event keeps no detail, as before: the record is where the cause lives.
    assert _check(env.repository).events[LD.EXPOSED]["detail"] == {}
    # A second door finds it closed and records nothing more.
    assert LD.serve_refusal(env.repository, ITEM, clock=at(200)) == identity.GENERATED_PROBE_CLOSED
    assert len(_records(env.repository)) == 1


def test_the_serving_build_records_its_exposure(tmp_path):
    from learnloop.scheduling.lesson_delayed_serve import publish_check

    env = _ready(tmp_path, closed_at=iso(5))
    shown = reveal(env.repository, 10, item=SIBLING, amount=0.1, source_kind="answer_display",
                   basis="feedback_full_answer:desktop:d1")
    assert publish_check(env.vault, env.repository, _check(env.repository), now=iso(100), clock=at(100),
                         at_serve=False) is False
    [record] = _records(env.repository)
    assert (record.decided_by, record.rule) == (CE.SERVING_BUILD, DC.ANSWER_SHOWN_SINCE)
    assert record.facts["holding"] == ["after_close"] and record.facts["after_close"] == [shown]
    assert record.facts["lesson_end"] == iso(5) and record.facts["causes"] == [CE.FEEDBACK_DISPLAY]
    assert _check(env.repository).events[LD.EXPOSED]["detail"] == {"at": "serve"}


def test_a_claimed_check_whose_lesson_went_on_records_the_turns(tmp_path):
    from learnloop.scheduling.lesson_delayed_serve import SHOWN_BEFORE_PUBLICATION, publish_check

    env = _ready(tmp_path)
    turn(env.repository, "les_c", "teacher_turn", 1)
    with env.repository.atomic():
        store.insert_delayed_event(env.repository.connection(), {
            "lesson_id": "les_c", "node_id": "n1", "purpose": "retention", "learning_object_id": LO,
            "event": LD.SERVED, "source": "generated", "item_id": ITEM, "commitment_id": "c1",
            "generation_job_id": None, "due": iso(0), "reason": None, "detail": {"screened_at_turn": 1},
            "algorithm_version": TAG, "created_at": iso(2)})
    turn(env.repository, "les_c", "teacher_turn", 3)
    vault = env.vault
    vault.practice_items.pop(ITEM, None)
    assert publish_check(vault, env.repository, _check(env.repository), now=iso(100), clock=at(100),
                         at_serve=True) is False
    [record] = _records(env.repository)
    assert (record.decided_by, record.rule) == (CE.SERVING_BUILD, SHOWN_BEFORE_PUBLICATION)
    assert (record.facts["claimed_turn"], record.facts["latest_turn"]) == (1, 2)
    assert record.facts["causes"] == [CE.LESSON_REPLY] and record.detail_id == _exposed_id(env.repository)


def test_each_writers_record_agrees_with_topic_exposure_on_every_fixture(tmp_path):
    for env, expected, holding in reading_fixtures(tmp_path):
        recorded = LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
        records = _records(env.repository)
        if expected is None:
            assert recorded == 0 and records == [], env.paths.root
            continue
        [record] = records
        assert record.rule == expected and record.facts["agrees"] is True, env.paths.root
        assert tuple(record.facts["holding"]) == holding, (env.paths.root, record.facts)
        # The first holding branch is the rule's reason.
        first = "retaught" if holding[0] == "retaught" else "shown"
        assert (first == "retaught") == (expected == DC.RETAUGHT_SINCE)


def test_a_failed_reading_still_ends_the_check_and_records_the_error(tmp_path, monkeypatch):
    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)

    def broken(*_args, **_kwargs):
        raise RuntimeError("the reading failed")

    monkeypatch.setattr(LD, "exposure_reading", broken)
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    assert _check(env.repository).events[LD.EXPOSED]["reason"] == DC.ANSWER_SHOWN_SINCE
    [record] = _records(env.repository)
    assert record.error_type == "RuntimeError" and record.error_where
    assert record.rule == DC.ANSWER_SHOWN_SINCE and "holding" not in record.facts
    assert (record.facts["at"], record.facts["since"]) == (iso(100), iso(0))


def test_a_record_that_cannot_be_written_never_changes_the_end(tmp_path, monkeypatch):
    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)

    def refused(*_args, **_kwargs):
        raise RuntimeError("no record")

    monkeypatch.setattr(CE, "exposure_end", refused)
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    assert LD.EXPOSED in _check(env.repository).events and _records(env.repository) == []


def test_long_id_lists_are_capped_with_their_overflow_counted(tmp_path):
    env = _ready(tmp_path)
    rows = [reveal(env.repository, 10, item=SIBLING, amount=0.01) for _ in range(provenance.MAX_ALTERNATIVES + 3)]
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = _records(env.repository)
    assert record.facts["topic"] == rows[:provenance.MAX_ALTERNATIVES] and record.facts["topic_overflow"] == 3


# -- the certification probe ---------------------------------------------------------------------------------------


def test_a_certification_withdrawal_writes_the_decision_it_acted_on(tmp_path):
    from learnloop.scheduling.scheduler import cold_check_serve_decision
    from learnloop.serve_eligibility import COLD_CHECK_ANSWER_SHOWN, SERVE_AS_ORDINARY

    env = basic(tmp_path)
    task = env.repository.create_followup_task(
        kind="certification_cold_probe", case_kind="certification", case_ref="cert_1", learning_object_id=LO,
        not_before=iso(-60), selected_item_id=ITEM, expires_at=iso(86400 * 9), clock=at(-120))
    shown = reveal(env.repository, 10, item=ITEM, amount=1.0, basis="tutor_qa:practice")
    decision = cold_check_serve_decision(env.vault, env.repository, ITEM, clock=at(100))
    assert decision.verdict == SERVE_AS_ORDINARY and decision.reason == COLD_CHECK_ANSWER_SHOWN
    assert env.repository.followup_task(str(task["id"]))["status"] == "expired"
    [record] = _records(env.repository)
    assert (record.decided_by, record.rule, record.status) == (
        CE.CERTIFICATION_WITHDRAWAL, COLD_CHECK_ANSWER_SHOWN, "withdrawn")
    assert (record.subject_kind, record.subject_id) == ("item", ITEM)
    assert (record.detail_table, record.detail_id) == ("followup_tasks", str(task["id"]))
    facts = record.facts
    assert facts["at"] == decision.at and facts["reveal_events"] == [shown] and facts["primed"] is True
    assert facts["verdict"] == SERVE_AS_ORDINARY and facts["task_kind"] == "certification_cold_probe"
    assert facts["causes"] == [CE.TUTOR_ANSWER]
    # The serve-eligibility record's shape: its keys, beside the end's own.
    plan_keys = set(CE.eligibility_facts(decision, ids_kept=10)) - {"block"}
    assert plan_keys <= set(facts)


def test_the_plans_serve_eligibility_record_is_unchanged_by_the_move():
    from learnloop.daily_plan import plan_records
    from learnloop.serve_eligibility import EligibilityDecision

    decision = EligibilityDecision(
        request="cold_check", verdict="serve_as_ordinary", reason="cold_check_answer_shown", practice_item_id="pi 1",
        at=iso(0), reveal_total=0.7, primed=True, reveal_event_ids=tuple(f"r{n}" for n in range(12)),
        task_ids=("t1",), retimes=(("t2", iso(5)),), withdrawals=(("t1", "cold_check_answer_shown"),))
    record = plan_records.serve_eligibility(decision, block_id="b1", displaced=False)
    assert record.kind == "serve_eligibility" and record.status == "fallback" and record.decided_by == "serve_eligibility"
    assert record.subject_id == provenance.ref("pi 1") == record.chosen_ref
    assert record.facts == {
        "verdict": "serve_as_ordinary", "request": "cold_check", "block": "b1", "reveal_total": 0.7, "primed": True,
        "reveal_events": [f"r{n}" for n in range(10)], "tasks": ["t1"], "retimed": ["t2"],
        "task_withdrawals": ["cold_check_answer_shown"]}


# -- reading the records -------------------------------------------------------------------------------------------


def test_why_item_shows_the_records_by_subject(tmp_path):
    from learnloop.why import reader

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    explanation = reader.answer(env.repository, f"item:{ITEM}")
    assert explanation is not None and explanation["source"] == "decision_records"
    [shown] = [record for record in explanation["records"] if record["kind"] == CE.KIND]
    assert shown["decided_by"] == CE.WORKER and shown["facts"]["holding"] == ["own_item", "topic"]


def test_records_hold_ids_and_codes_only(tmp_path):
    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    [record] = _records(env.repository)
    assert provenance.check_no_prose(record) == []


def test_a_rebuild_writes_no_end_record_and_keeps_them(tmp_path):
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    before = [record.as_dict() for record in _records(env.repository)]
    rebuild_all_derived_state(env.vault, env.repository)
    assert [record.as_dict() for record in _records(env.repository)] == before and len(before) == 1


def test_writing_a_record_draws_no_id_from_the_decisions_stream(tmp_path, monkeypatch):
    """The router's decision id (and so its seeded draw) is the next ``ids.new_ulid``: a record drawing from it would
    move every pinned draw after it."""

    from learnloop import ids

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    end = LD.exposure_end(env.repository, _check(env.repository), now=iso(100), why=DC.ANSWER_SHOWN_SINCE,
                          writer=CE.WORKER, algorithm_version=TAG)
    drawn: list[str] = []
    real = ids.new_ulid
    monkeypatch.setattr(ids, "new_ulid", lambda: drawn.append("x") or real())
    assert CE.write(env.repository, end) is not None
    assert drawn == []


# -- the cause classes ---------------------------------------------------------------------------------------------


def test_each_row_kind_that_occurs_has_its_class():
    assert CE.row_class("tutor_answer", "lesson:les_1") == CE.LESSON_REPLY
    assert CE.row_class("source_review", "lesson:les_1") == CE.LESSON_REPLY
    assert CE.row_class("tutor_answer", "tutor_qa:practice") == CE.TUTOR_ANSWER
    assert CE.row_class("tutor_answer", "hint:nudge:L2") == CE.HELP
    assert CE.row_class("tutor_answer", "workbench_hint:nudge:L1") == CE.HELP
    assert CE.row_class("tutor_answer", "figure:fig_1") == CE.HELP
    assert CE.row_class("answer_display", "compare_methods:a1") == CE.HELP
    assert CE.row_class("source_review", "check_inline:opened_veil") == CE.READER_PASSAGE
    assert CE.row_class("answer_display", "feedback_full_answer:desktop:d1") == CE.FEEDBACK_DISPLAY
    assert CE.row_class("answer_display", "worked_answer:stuck_empty:tui") == CE.FEEDBACK_DISPLAY
    assert CE.row_class("repair_display", "repair_display:r1") == CE.REPAIR
    assert CE.row_class("something_new", None) == CE.UNCLASSIFIED


def test_the_rule_codes_the_classes_read_are_the_writers_own():
    from learnloop import serve_eligibility
    from learnloop.scheduling.lesson_delayed_serve import SHOWN_BEFORE_PUBLICATION
    from learnloop.teacher import delayed_generated as DG

    assert CE.LESSON_WENT_ON == SHOWN_BEFORE_PUBLICATION
    assert CE.PRACTISED_SINCE_SCHEDULED == serve_eligibility.COLD_CHECK_PRACTISED_SINCE_SCHEDULED
    assert CE.RETAUGHT_SINCE == DC.RETAUGHT_SINCE and CE.SCREEN_UNCERTAIN == DG.UNCERTAIN_GATE
    assert CE.BRANCHES == ("own_item", "topic", "after_close", "retaught")


def test_the_screen_gates_and_withdrawal_reasons_have_their_classes():
    assert CE.cause_classes("restates_lesson", screen={"lineage": ["fam"], "question_overlap": 0.1,
                                                       "threshold": 0.35}) == (CE.LINEAGE,)
    assert CE.cause_classes("restates_lesson", screen={"lineage": [], "question_overlap": 0.5,
                                                       "threshold": 0.35}) == (CE.LESSON_REPLY,)
    assert CE.cause_classes("same_as_lesson_check") == (CE.OWN_CHECK,)
    assert CE.cause_classes("answer_shown") == (CE.LESSON_REPLY,)
    assert CE.cause_classes("screen_uncertain") == (CE.SCREEN_LIMIT,)
    assert CE.cause_classes("cold_check_practised_since_scheduled") == (CE.PRACTISED,)
    assert CE.cause_classes("answer_shown_since", [("repair_display", "repair_display")], retaught=True) == (
        CE.RE_TEACHING, CE.REPAIR)
