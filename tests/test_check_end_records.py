"""What ended a check on your own before any attempt: one decision record per end, at the writer that ended it.

The delayed checks' worker, a serving door and the serving build each end a lesson's generated delayed check when its
topic was shown since its commitment; the end's own row stores one reason for three branches of the rule. The record
beside it keeps what the deciding read saw (the branch that held, the rows it counted, the branches before it that did
not hold, the verdicts and the instant), so a later reader can say which rule ended it and whether lesson replies the
learner had not opened decided it. A certification probe withdrawn in the cold lane keeps its own reason and evidence.
Recording never changes the end: a record the database refuses leaves the end committed.
"""

from __future__ import annotations

import pytest

from learnloop import provenance
from learnloop.attempts import check_end_records as CE
from learnloop.attempts import delayed_check_exposure as DC
from learnloop.db.stores import lessons as store
from learnloop.scheduling import lesson_delayed as LD
from tests.check_end_records_helpers import records, refuse_records
from tests.lesson_replies_helpers import (
    ITEM, LO, SIBLING, TAG, at, basic, iso, lesson, reading_fixtures, ready_check, reveal, turn,
)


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


def _event_id(repository, event: str = LD.EXPOSED) -> str:
    with repository.connection() as connection:
        found = CE.event_row(connection, lesson_id="les_c", node_id="n1", purpose="retention", event=event)
    assert found is not None
    return found[0]


def _claimed(env, *, claimed_turn: int) -> None:
    with env.repository.atomic():
        store.insert_delayed_event(env.repository.connection(), {
            "lesson_id": "les_c", "node_id": "n1", "purpose": "retention", "learning_object_id": LO,
            "event": LD.SERVED, "source": "generated", "item_id": ITEM, "commitment_id": "c1",
            "generation_job_id": None, "due": iso(0), "reason": None,
            "detail": {"screened_at_turn": claimed_turn}, "algorithm_version": TAG, "created_at": iso(2)})


def _publish(env, *, at_serve: bool):
    from learnloop.scheduling.lesson_delayed_serve import publish_check

    vault = env.vault
    if at_serve:
        vault.practice_items.pop(ITEM, None)
    return publish_check(vault, env.repository, _check(env.repository), now=iso(100), clock=at(100),
                         at_serve=at_serve)


# -- the three exposure writers: the deciding read's own evidence -----------------------------------------------------


def test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held(tmp_path):
    env = _ready(tmp_path)
    own = reveal(env.repository, 10, item=ITEM, amount=0.5)
    other = reveal(env.repository, 11, item=SIBLING, amount=0.3, lesson_id="les_other_display")
    check_id = _retaught(env.repository, seconds=12)
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = records(env.repository)
    assert (record.status, record.decided_by, record.rule) == ("withdrawn", CE.WORKER, DC.ANSWER_SHOWN_SINCE)
    assert (record.subject_kind, record.subject_id) == ("item", ITEM)
    assert (record.detail_table, record.detail_id) == ("lesson_delayed_checks", _event_id(env.repository))
    facts = record.facts
    # The rule stopped at the check's own item; the branches it did not need were read in the same call, and two held.
    assert facts["deciding_branch"] == "own_item" and facts["not_holding"] == [] and facts["own_item"] == [own]
    assert facts["also_held"] == ["topic", "retaught"] and facts["did_not_hold"] == []
    assert set(facts["topic"]) == {own, other} and facts["retaught"] == [check_id] and "after_close" not in facts
    assert facts["topic_total"] == pytest.approx(0.8)
    assert facts["decided_alone"] is False and facts["later_branches"] == "read"
    assert (facts["at"], facts["since"], facts["lesson_end"]) == (iso(100), iso(0), iso(100))
    assert (facts["lesson"], facts["node"], facts["learning_object"]) == ("les_c", "n1", LO)
    assert facts["causes"] == [CE.TUTOR_ANSWER] and "agrees" not in facts
    assert record.versions == {"algorithm_version": TAG}
    exposed = _check(env.repository).events[LD.EXPOSED]
    assert exposed["reason"] == DC.ANSWER_SHOWN_SINCE and exposed["detail"] == {"at": "worker"}


def test_a_topic_decision_names_the_branch_read_before_it_and_its_total(tmp_path):
    env = _ready(tmp_path)
    rows = [reveal(env.repository, 10, item=SIBLING, amount=0.2, lesson_id="les_x"),
            reveal(env.repository, 11, item=SIBLING, amount=0.2)]
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = records(env.repository)
    assert record.facts["deciding_branch"] == "topic" and record.facts["not_holding"] == ["own_item"]
    assert record.facts["topic"] == rows and record.facts["topic_total"] == pytest.approx(0.4)
    assert record.facts["causes"] == [CE.LESSON_REPLY, CE.TUTOR_ANSWER]
    assert record.facts["did_not_hold"] == ["retaught"] and record.facts["decided_alone"] is True


def test_a_committing_lessons_reply_on_the_checks_own_item_decides_alone(tmp_path):
    """The deciding branch alone: the committing lesson's display on the check's own item counts there, and nowhere
    else (its topic displays are the screen's), so no later branch holds."""

    env = _ready(tmp_path)
    own = reveal(env.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = records(env.repository)
    facts = record.facts
    assert facts["deciding_branch"] == "own_item" and facts["own_item"] == [own]
    assert facts["also_held"] == [] and facts["did_not_hold"] == ["topic", "retaught"]
    assert facts["decided_alone"] is True and facts["causes"] == [CE.LESSON_REPLY]


def test_a_later_branch_whose_read_fails_leaves_decided_alone_unknown_and_the_end_standing(tmp_path, monkeypatch):
    from learnloop import serve_eligibility

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    real = serve_eligibility.read_answer_shown
    calls: list[int] = []

    def second_read_fails(*args, **kwargs):
        calls.append(1)
        if len(calls) > 1:
            raise RuntimeError("the topic read failed")
        return real(*args, **kwargs)

    monkeypatch.setattr(serve_eligibility, "read_answer_shown", second_read_fails)
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    assert LD.EXPOSED in _check(env.repository).events
    [record] = records(env.repository)
    assert record.rule == DC.ANSWER_SHOWN_SINCE and record.facts["deciding_branch"] == "own_item"
    assert record.facts["later_failed"] == ["topic"] and record.facts["did_not_hold"] == ["retaught"]
    assert record.facts["decided_alone"] == CE.UNKNOWN_ALONE and record.facts["later_branches"] == "failed"


def test_a_door_records_the_cause_it_never_stored_before(tmp_path):
    from learnloop.followup_serve import identity

    env = _ready(tmp_path)
    check_id = _retaught(env.repository, seconds=10)
    assert LD.serve_refusal(env.repository, ITEM, clock=at(100)) == identity.GENERATED_PROBE_CLOSED
    [record] = records(env.repository)
    assert (record.decided_by, record.rule) == (CE.DOOR, DC.RETAUGHT_SINCE)
    assert record.facts["deciding_branch"] == "retaught" and record.facts["not_holding"] == ["own_item", "topic"]
    assert record.facts["retaught"] == [check_id] and record.facts["causes"] == [CE.RE_TEACHING]
    # Re-teaching is the rule's last branch: nothing comes after it, so it decided alone.
    assert record.facts["also_held"] == [] and record.facts["decided_alone"] is True
    assert record.detail_id == _event_id(env.repository)
    # The event keeps no detail, as before: the record is where the cause lives.
    assert _check(env.repository).events[LD.EXPOSED]["detail"] == {}
    assert LD.serve_refusal(env.repository, ITEM, clock=at(200)) == identity.GENERATED_PROBE_CLOSED
    assert len(records(env.repository)) == 1


def test_the_serving_build_records_its_after_close_decision_at_the_instant_that_read_used(tmp_path):
    env = _ready(tmp_path, closed_at=iso(5))
    shown = reveal(env.repository, 10, item=SIBLING, amount=0.1, source_kind="answer_display",
                   basis="feedback_full_answer:desktop:d1")
    assert _publish(env, at_serve=False) is False
    [record] = records(env.repository)
    assert (record.decided_by, record.rule) == (CE.SERVING_BUILD, DC.ANSWER_SHOWN_SINCE)
    assert record.facts["deciding_branch"] == "after_close" and record.facts["after_close"] == [shown]
    assert record.facts["not_holding"] == ["own_item", "topic"] and record.facts["after_close_read_at"]
    assert record.facts["lesson_end"] == iso(5) and record.facts["causes"] == [CE.FEEDBACK_DISPLAY]
    # Under its write lock the build reads none of the branches the decision did not need.
    assert record.facts["later_branches"] == "not_read" and record.facts["decided_alone"] == CE.UNKNOWN_ALONE
    assert "also_held" not in record.facts and "retaught" not in record.facts
    assert _check(env.repository).events[LD.EXPOSED]["detail"] == {"at": "serve"}


def test_the_decision_with_its_evidence_is_the_decision_without_it_on_every_fixture(tmp_path):
    for env, expected, holding in reading_fixtures(tmp_path):
        common = {"item_id": ITEM, "learning_object_id": LO, "lesson_id": "les_c", "since": iso(0), "now": iso(100)}
        decision: dict = {}
        ending: dict = {DC.READ_LATER: True}
        assert DC.topic_exposure(env.repository, **common, observed=decision) == \
            DC.topic_exposure(env.repository, **common, observed=ending) == \
            DC.topic_exposure(env.repository, **common) == expected, env.paths.root
        # Reading the later branches never changes which branch decided.
        assert decision["branches"] == ending["branches"], env.paths.root
        assert ("later" in ending) == (expected is not None) and "later" not in decision, env.paths.root
        recorded = LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
        if expected is None:
            assert recorded == 0 and records(env.repository) == [], env.paths.root
            continue
        [record] = records(env.repository)
        # The deciding branch is the first branch of the rule that holds.
        assert record.rule == expected and record.facts["deciding_branch"] == holding[0], env.paths.root


def test_a_cause_arriving_after_the_decision_is_not_attributed_to_it(tmp_path, monkeypatch):
    """The same reason, a second cause: a hint shown on the item after the worker decided but before its end is
    written, stamped within the window. The record names only what the decision counted."""

    from learnloop.followup_serve import identity

    env = _ready(tmp_path)
    own = reveal(env.repository, 10, item=ITEM, amount=1.0, lesson_id="les_c")
    real = identity.withdraw

    def late(repository, *args, **kwargs):
        reveal(repository, 50, item=ITEM, amount=1.0, basis="hint:nudge:L2")
        return real(repository, *args, **kwargs)

    monkeypatch.setattr(identity, "withdraw", late)
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = records(env.repository)
    assert record.facts["own_item"] == [own] and record.facts["causes"] == [CE.LESSON_REPLY]


def test_long_id_lists_are_capped_with_their_overflow_counted(tmp_path):
    env = _ready(tmp_path)
    rows = [reveal(env.repository, 10, item=SIBLING, amount=0.01) for _ in range(provenance.MAX_ALTERNATIVES + 3)]
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = records(env.repository)
    assert record.facts["topic"] == rows[:provenance.MAX_ALTERNATIVES] and record.facts["topic_overflow"] == 3


def test_retaught_checks_are_read_up_to_the_cap_with_their_count(tmp_path):
    env = _ready(tmp_path)
    first = _retaught(env.repository, seconds=10, check_id="lc_000")
    with env.repository.atomic():
        for n in range(1, provenance.MAX_ALTERNATIVES + 2):
            store.insert_check(env.repository.connection(), {
                "id": f"lc_{n:03d}", "lesson_id": "les_other", "node_id": f"n{n}", "check_ref": f"c{n}",
                "learning_object_id": LO, "minted_item_id": f"pi_m{n}", "status": "withdrawn",
                "created_at": iso(10 + n)})
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = records(env.repository)
    assert record.facts["retaught"][0] == first and len(record.facts["retaught"]) == provenance.MAX_ALTERNATIVES
    assert record.facts["retaught_overflow"] == 2


# -- lesson went on after the claim -----------------------------------------------------------------------------------


@pytest.mark.parametrize(("action", "validation", "cause", "displayed"), [
    ("teacher_turn", "ok", CE.LESSON_REPLY, True),
    ("usage", "ok", CE.JOURNAL_ADVANCED, False),
    ("teacher_turn", "invalid", CE.JOURNAL_ADVANCED, False),
])
def test_a_claimed_check_whose_journal_moved_names_a_reply_only_when_one_was_displayed(tmp_path, action, validation,
                                                                                      cause, displayed):
    from learnloop.scheduling.lesson_delayed_serve import SHOWN_BEFORE_PUBLICATION

    env = _ready(tmp_path)
    turn(env.repository, "les_c", "teacher_turn", 1)
    _claimed(env, claimed_turn=1)
    turn(env.repository, "les_c", action, 3, validation=validation)
    assert _publish(env, at_serve=True) is False
    [record] = records(env.repository)
    assert (record.decided_by, record.rule) == (CE.SERVING_BUILD, SHOWN_BEFORE_PUBLICATION)
    assert (record.facts["claimed_turn"], record.facts["latest_turn"]) == (1, 2)
    assert record.facts["displayed_after_claim"] is displayed and record.facts["causes"] == [cause]
    assert record.detail_id == _event_id(env.repository)
    assert record.facts["at"] == _check(env.repository).events[LD.EXPOSED]["created_at"]


# -- recording never fails or alters the end -------------------------------------------------------------------------


def test_a_refused_record_leaves_every_ledger_writers_end_committed(tmp_path):
    from learnloop.followup_serve import identity

    worker = _ready(tmp_path / "worker")
    reveal(worker.repository, 10, item=ITEM, amount=1.0)
    refuse_records(worker.repository)
    assert LD.record_exposures(worker.repository, algorithm_version=TAG, clock=at(100)) == 1

    door = _ready(tmp_path / "door")
    reveal(door.repository, 10, item=ITEM, amount=1.0)
    refuse_records(door.repository)
    assert LD.serve_refusal(door.repository, ITEM, clock=at(100)) == identity.GENERATED_PROBE_CLOSED

    build = _ready(tmp_path / "build")
    reveal(build.repository, 10, item=ITEM, amount=1.0)
    refuse_records(build.repository)
    assert _publish(build, at_serve=False) is False

    went_on = _ready(tmp_path / "went_on")
    turn(went_on.repository, "les_c", "teacher_turn", 1)
    _claimed(went_on, claimed_turn=1)
    turn(went_on.repository, "les_c", "teacher_turn", 3)
    refuse_records(went_on.repository)
    assert _publish(went_on, at_serve=True) is False

    # The record is written after the end's event in the same transaction: the event standing shows the
    # transaction survived the refused insert.
    for env in (worker, door, build, went_on):
        assert LD.EXPOSED in _check(env.repository).events, env.paths.root
        assert records(env.repository) == [], env.paths.root


def test_a_failed_read_for_the_record_records_the_error_and_the_end_stands(tmp_path, monkeypatch):
    env = _ready(tmp_path)
    turn(env.repository, "les_c", "teacher_turn", 1)
    _claimed(env, claimed_turn=1)
    turn(env.repository, "les_c", "teacher_turn", 3)
    from learnloop.db import lesson_replies

    monkeypatch.setattr(lesson_replies, "DISPLAY_ACTIONS", None)  # the record's display read raises
    assert _publish(env, at_serve=True) is False
    assert LD.EXPOSED in _check(env.repository).events
    [record] = records(env.repository)
    assert record.error_type == "TypeError" and record.error_where
    assert record.facts["causes"] == [CE.JOURNAL_ADVANCED] and "displayed_after_claim" not in record.facts


# -- the certification probe ---------------------------------------------------------------------------------------


def _certification_task(env, *, item: str = ITEM, case_ref: str = "cert_1") -> str:
    return str(env.repository.create_followup_task(
        kind="certification_cold_probe", case_kind="certification", case_ref=case_ref, learning_object_id=LO,
        not_before=iso(-60), selected_item_id=item, expires_at=iso(86400 * 9), clock=at(-120))["id"])


def test_a_certification_withdrawal_for_an_answer_shown_records_its_rows_as_its_causes(tmp_path):
    from learnloop.scheduling.scheduler import cold_check_serve_decision
    from learnloop.serve_eligibility import COLD_CHECK_ANSWER_SHOWN, SERVE_AS_ORDINARY

    env = basic(tmp_path)
    task = _certification_task(env)
    shown = reveal(env.repository, 10, item=ITEM, amount=1.0, basis="tutor_qa:practice")
    decision = cold_check_serve_decision(env.vault, env.repository, ITEM, clock=at(100))
    assert decision.verdict == SERVE_AS_ORDINARY and decision.reason == COLD_CHECK_ANSWER_SHOWN
    assert env.repository.followup_task(task)["status"] == "expired"
    [record] = records(env.repository)
    assert (record.decided_by, record.rule, record.status) == (
        CE.CERTIFICATION_WITHDRAWAL, COLD_CHECK_ANSWER_SHOWN, "withdrawn")
    assert (record.subject_kind, record.subject_id) == ("item", ITEM)
    assert (record.detail_table, record.detail_id) == ("followup_tasks", task)
    facts = record.facts
    assert facts["at"] == decision.at and facts["reveal_events"] == [shown] and facts["causes"] == [CE.TUTOR_ANSWER]
    assert facts["task_kind"] == "certification_cold_probe" and facts["decision_verdict"] == SERVE_AS_ORDINARY
    assert facts["decision_tasks"] == [task] and facts["decision_primed"] is True


def test_mixed_certification_tasks_keep_another_tasks_rows_as_context_only(tmp_path):
    """Task A is withdrawn as practised since it was set; task B on the same item is held by a recent display, whose
    rows the combined decision names. A's record takes its cause from its own reason; B's rows are context."""

    from learnloop.scheduling.scheduler import apply_eligibility_writes
    from learnloop.serve_eligibility import (
        COLD_CHECK_PRACTISED_SINCE_SCHEDULED, COLD_CHECK_ROUTINE_DISPLAY, DEFER_UNTIL, EligibilityDecision,
    )

    env = basic(tmp_path)
    first, second = _certification_task(env, case_ref="cert_a"), _certification_task(env, case_ref="cert_b")
    hold = reveal(env.repository, 10, item=ITEM, amount=1.0, source_kind="answer_display",
                  basis="feedback_full_answer:desktop:d1")
    decision = EligibilityDecision(
        request="cold_check", verdict=DEFER_UNTIL, reason=COLD_CHECK_ROUTINE_DISPLAY, practice_item_id=ITEM,
        at=iso(100), until=iso(90000), reveal_event_ids=(hold,), task_ids=(second,),
        withdrawals=((first, COLD_CHECK_PRACTISED_SINCE_SCHEDULED),))
    apply_eligibility_writes(env.vault, env.repository, decision, clock=at(100))
    assert env.repository.followup_task(first)["status"] == "expired"
    assert env.repository.followup_task(second)["status"] == "pending"
    [record] = records(env.repository)
    assert (record.detail_id, record.rule) == (first, COLD_CHECK_PRACTISED_SINCE_SCHEDULED)
    assert record.facts["causes"] == [CE.PRACTISED] and "reveal_events" not in record.facts
    assert record.facts["context_reveal_events"] == [hold] and record.facts["decision_tasks"] == [second]


def test_capped_certification_lists_count_what_they_leave_out():
    decision = {"task_ids": [f"t{n}" for n in range(provenance.MAX_ALTERNATIVES + 2)],
                "retimes": {f"r{n}": iso(5) for n in range(provenance.MAX_ALTERNATIVES + 1)}, "at": iso(0)}
    record = CE.certification_withdrawal(decision, task_id="t0", task_kind="certification_cold_probe", item_id=ITEM,
                                         reason="cold_check_practised_since_scheduled", reveal_event_ids=())
    assert record.facts["decision_tasks_overflow"] == 2 and record.facts["decision_retimed_overflow"] == 1


def test_a_refused_certification_record_leaves_the_task_expired(tmp_path):
    from learnloop.scheduling.scheduler import cold_check_serve_decision

    env = basic(tmp_path)
    task = _certification_task(env)
    reveal(env.repository, 10, item=ITEM, amount=1.0, basis="tutor_qa:practice")
    refuse_records(env.repository)
    cold_check_serve_decision(env.vault, env.repository, ITEM, clock=at(100))
    assert env.repository.followup_task(task)["status"] == "expired" and records(env.repository) == []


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


# -- retention, reading and replay -----------------------------------------------------------------------------------


def test_retention_keeps_the_end_records_facts_and_prunes_the_others(tmp_path):
    from dataclasses import replace

    from learnloop.db.stores.provenance import prune_decision_payloads

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    observed: dict = {}
    check = _check(env.repository)
    why = LD.exposure_since(env.repository, check, now=iso(100), observed=observed)
    old = "2020-01-01T00:00:00+00:00"
    end = replace(LD.exposure_end(check, observed=observed, why=why, writer=CE.WORKER, algorithm_version=TAG),
                  created_at=old)
    with env.repository.atomic():
        connection = env.repository.connection()
        provenance.write(connection, end)
        provenance.write(connection, provenance.DecisionRecord(kind="plan_block", status="chosen", facts={"n": 1},
                                                               created_at=old))
    with env.repository.atomic():
        assert prune_decision_payloads(env.repository.connection(), before="2021-01-01T00:00:00") == 1
    [record] = records(env.repository)
    assert record.facts["deciding_branch"] == "own_item" and record.facts["own_item"]
    [plan] = records(env.repository, kind="plan_block")
    assert plan.facts == {"payload_pruned": True}


def test_why_item_shows_the_records_by_subject(tmp_path):
    from learnloop.why import reader

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    explanation = reader.answer(env.repository, f"item:{ITEM}")
    assert explanation is not None and explanation["source"] == "decision_records"
    [shown] = [record for record in explanation["records"] if record["kind"] == CE.KIND]
    assert shown["decided_by"] == CE.WORKER and shown["facts"]["deciding_branch"] == "own_item"


def test_records_hold_ids_and_codes_only(tmp_path):
    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    [record] = records(env.repository)
    assert provenance.check_no_prose(record) == []


def test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record(tmp_path, monkeypatch):
    """An eligible, unended check (its answer shown on its own item, no end recorded): none of the paths that rebuild
    or replay a vault ends it or writes a record."""

    from learnloop.db.migrate import apply_migrations
    from learnloop.ops.upgrades import upgrade
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
    from learnloop.substrate.shadow_rebuild import shadow_rebuild
    from learnloop.vault.loader import load_vault

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    assert LD.exposure_since(env.repository, _check(env.repository), now=iso(100)) == DC.ANSWER_SHOWN_SINCE
    calls: list[str] = []
    real = CE.write
    monkeypatch.setattr(CE, "write", lambda *args, **kwargs: calls.append("write") or real(*args, **kwargs))
    rebuild_all_derived_state(env.vault, env.repository)
    shadow_rebuild(load_vault(env.paths.root))
    apply_migrations(env.paths.sqlite_path)
    result = upgrade(env.paths.root, to=env.vault.config.algorithms.algorithm_version)
    assert result.problems == [] or not result.upgraded
    assert calls == [] and records(env.repository) == []
    assert LD.EXPOSED not in _check(env.repository).events


def test_writing_a_record_draws_no_id_from_the_decisions_stream(tmp_path, monkeypatch):
    """The router's decision id (and so its seeded draw) is the next ``ids.new_ulid``: a record drawing from it would
    move every pinned draw after it."""

    from learnloop import ids

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=1.0)
    observed: dict = {}
    check = _check(env.repository)
    why = LD.exposure_since(env.repository, check, now=iso(100), observed=observed)
    end = LD.exposure_end(check, observed=observed, why=why, writer=CE.WORKER, algorithm_version=TAG)
    drawn: list[str] = []
    real = ids.new_ulid
    monkeypatch.setattr(ids, "new_ulid", lambda: drawn.append("x") or real())
    assert CE.write(env.repository, end) is not None
    assert drawn == []


# -- the cause classes ---------------------------------------------------------------------------------------------


def test_each_row_kind_that_occurs_has_its_class():
    from learnloop.serve_eligibility import VERDICT_STAND_IN_KIND

    assert CE.row_class("tutor_answer", "lesson:les_1") == CE.LESSON_REPLY
    assert CE.row_class("source_review", "lesson:les_1") == CE.LESSON_REPLY
    assert CE.row_class("tutor_answer", "tutor_qa:practice") == CE.TUTOR_ANSWER
    assert CE.row_class(VERDICT_STAND_IN_KIND, "tutor_qa:practice") == CE.TUTOR_ANSWER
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
    from learnloop.db.stores.provenance import PAYLOAD_KEPT_KINDS
    from learnloop.scheduling.lesson_delayed_serve import SHOWN_BEFORE_PUBLICATION
    from learnloop.teacher import delayed_generated as DG

    assert CE.LESSON_WENT_ON == SHOWN_BEFORE_PUBLICATION
    assert CE.PRACTISED_SINCE_SCHEDULED == serve_eligibility.COLD_CHECK_PRACTISED_SINCE_SCHEDULED
    assert CE.COLD_CHECK_ANSWER_SHOWN == serve_eligibility.COLD_CHECK_ANSWER_SHOWN
    assert CE.RETAUGHT_SINCE == DC.RETAUGHT_SINCE and CE.SCREEN_UNCERTAIN == DG.UNCERTAIN_GATE
    assert CE.KIND in PAYLOAD_KEPT_KINDS


def test_the_screen_gates_and_withdrawal_reasons_have_their_classes():
    assert CE.cause_classes("restates_lesson", screen={"lineage": ["fam"], "question_overlap": 0.1,
                                                       "threshold": 0.35}) == (CE.LINEAGE,)
    assert CE.cause_classes("restates_lesson", screen={"lineage": [], "question_overlap": 0.5,
                                                       "threshold": 0.35}) == (CE.LESSON_REPLY,)
    assert CE.cause_classes("same_as_lesson_check") == (CE.OWN_CHECK,)
    assert CE.cause_classes("answer_shown") == (CE.LESSON_REPLY,)
    assert CE.cause_classes("screen_uncertain") == (CE.SCREEN_LIMIT,)
    assert CE.cause_classes("cold_check_practised_since_scheduled") == (CE.PRACTISED,)
    assert CE.cause_classes(CE.LESSON_WENT_ON) == ()
    assert CE.cause_classes("answer_shown_since", [("repair_display", "repair_display")], retaught=True) == (
        CE.RE_TEACHING, CE.REPAIR)


def test_the_stage_records_read_only_sql_counts_ends_and_unknowns_as_written(tmp_path):
    """The seven queries the stage record gives, run as written: complete, overflowed, errored and pruned evidence each
    counted under its own class, months by the decision's instant, and an end without a record counted."""

    import re
    from pathlib import Path

    from learnloop.scheduling.scheduler import cold_check_serve_decision
    from tests.lesson_replies_helpers import exposed_event

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    _certification_task(env, item=SIBLING)
    reveal(env.repository, 110, item=SIBLING, amount=1.0, lesson_id="les_c")
    cold_check_serve_decision(env.vault, env.repository, SIBLING, clock=at(200))
    topic = {"name": "topic", "holds": True, "total": 0.53, "verdicts": (),
             "rows": [(f"rvl_{n:03d}", "tutor_answer", "tutor_qa:practice") for n in range(53)]}
    overflowed = CE.exposure_end(
        writer=CE.WORKER, rule=DC.ANSWER_SHOWN_SINCE, item_id="pi_other", lesson_id="les_o", node_id="n1",
        learning_object_id=LO, observed={"at": iso(400), "since": iso(0), "lesson_end": iso(400), "branches": [
            {"name": "own_item", "holds": False, "rows": [], "total": None, "verdicts": ()}, topic]})
    errored = CE.publication_end(item_id="pi_went", lesson_id="les_w", node_id="n1", learning_object_id=LO,
                                 claimed_turn=1, latest_turn=None, displayed_after_claim=None, at=iso(300),
                                 error=RuntimeError("no turns"))
    pruned = provenance.DecisionRecord(kind=CE.KIND, status="withdrawn", subject_kind="item", subject_id="pi_p",
                                       decided_by=CE.DOOR, rule=DC.ANSWER_SHOWN_SINCE, facts={"payload_pruned": True})
    for record in (overflowed, errored, pruned):
        assert CE.write(env.repository, record) is not None
    lesson(env.repository, "les_d")
    exposed_event(env.repository, "les_d", item="pi_unrecorded", seconds=150)

    stage = Path(__file__).resolve().parents[1] / "docs" / "reviews" / "lessons-ls6a-followup-check-ends.md"
    queries = re.findall(r"```sql\n(.*?)```", stage.read_text(encoding="utf-8"), flags=re.S)
    assert len(queries) == 7
    with env.repository.connection() as connection:
        by_rule, by_branch, by_cause, lesson_only, alone, screens, unrecorded = [
            [tuple(row) for row in connection.execute(query).fetchall()] for query in queries]
    m = iso(0)[:7]
    assert by_rule == [
        (m, CE.CERTIFICATION_WITHDRAWAL, "cold_check_answer_shown", "complete", 1),
        (m, CE.SERVING_BUILD, CE.LESSON_WENT_ON, "unknown:errored", 1),
        (m, CE.WORKER, DC.ANSWER_SHOWN_SINCE, "complete", 1),
        (m, CE.WORKER, DC.ANSWER_SHOWN_SINCE, "ids_overflowed", 1),
        ("unknown", CE.DOOR, DC.ANSWER_SHOWN_SINCE, "unknown:pruned", 1)]
    assert by_branch == [(m, CE.WORKER, "own_item", "complete", 1), (m, CE.WORKER, "topic", "ids_overflowed", 1),
                         ("unknown", CE.DOOR, "unknown", "unknown:pruned", 1)]
    assert by_cause == [
        (m, CE.CERTIFICATION_WITHDRAWAL, CE.LESSON_REPLY, "complete", 1),
        (m, CE.SERVING_BUILD, CE.JOURNAL_ADVANCED, "unknown:errored", 1),
        (m, CE.WORKER, CE.LESSON_REPLY, "complete", 1),
        (m, CE.WORKER, CE.TUTOR_ANSWER, "ids_overflowed", 1),
        ("unknown", CE.DOOR, "unknown", "unknown:pruned", 1)]
    assert lesson_only == [(m, CE.CERTIFICATION_WITHDRAWAL, "complete", 1),
                           (m, CE.SERVING_BUILD, "unknown:errored", 1), (m, CE.WORKER, "complete", 1),
                           ("unknown", CE.DOOR, "unknown:pruned", 1)]
    assert alone == [(m, CE.WORKER, "alone", "complete", 1), ("unknown", CE.DOOR, "unknown", "unknown:pruned", 1)]
    assert screens == []
    assert unrecorded == [(m, "exposed", 2, 1)]
