""""Not right now" is never offered on a question that is a measurement with a deadline, and the server refuses it.

Before, a deferral of an open check either ended it on the learner's word (recorded as a declined cold opportunity,
whether or not the learner had seen the question) or held it past the moment it fell due; the phone's waiting room
offered "Not right now" on such a question with nothing said. Now a due cold retry or certification check taken cold,
a due "Check once", the day's randomized check and an exam-class item refuse the deferral on every surface (the
practice serve offers no control and says why, the RPC refuses with ``not_deferrable`` and writes nothing, the waiting
room never lists one), and a check falling due later is served when it falls due, whatever the backoff of the
question put off. The refusal is decided before the queue is prepared (a refused deferral leaves every stored value as
it was), reads a frozen self-grade's own disclosure as submit does, and applies from the successor tag only: below
it every deferral is accepted and recorded, as before.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.algorithm_versions import (
    DELAYED_GENERATED_ALGORITHM_VERSION,
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION,
    REVISED_PROBE_READING_ALGORITHM_VERSION,
)
from learnloop.attempts.reveal_ledger import record_reveal
from learnloop.db.repositories import Repository
from learnloop.vault.yaml_io import read_yaml, write_yaml
from learnloop_sidecar.errors import SidecarError
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import NO_CHECKS
from tests.not_right_now_helpers import (
    DAY1, ITEMS, at, call, check_on, iso, later, queue_ids, sidecar, stored_rows, task_status,
)
from tests.router_model_fakes import never_stop_or_offer_draws

CHECK_SENTENCE = "This is a check: answer it now, or leave it and it stays due."


@pytest.fixture
def vault(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    at(monkeypatch, DAY1)
    return create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)


def _refused_and_nothing_written(root, ctx, session_id: str | None, item_id: str) -> None:
    before = stored_rows(root)
    with pytest.raises(SidecarError) as refused:
        call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id})
    assert refused.value.code == "not_deferrable"
    assert str(refused.value.message) == CHECK_SENTENCE
    assert stored_rows(root) == before


@pytest.mark.parametrize("kind", ["certification_cold_probe", "cold_retry"])
def test_a_due_cold_check_offers_no_deferral_says_why_and_the_server_refuses_it(vault, kind):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(vault.root, "pi_extra_1", kind=kind, due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert served["notRightNow"] == {"offered": False, "refusal": "check", "reason": CHECK_SENTENCE, "letsGo": True}
    _refused_and_nothing_written(vault.root, ctx, session_id, "pi_extra_1")
    _refused_and_nothing_written(vault.root, ctx, None, "pi_extra_1")
    assert task_status(vault.root, task_id) in ("pending", "served")


def test_a_check_whose_answer_was_shown_is_practice_now_and_may_be_put_off(vault):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    check_on(vault.root, "pi_extra_1", due=later(DAY1, hours=-2), expires=later(DAY1, hours=6))
    # A tutor answer after the check was set: the item cannot be taken cold, so this serve is ordinary practice.
    record_reveal(Repository(vault.root / "state.sqlite"), practice_item_id="pi_extra_1", source_kind="tutor_answer",
                  amount=1.0, learning_object_id="lo_extra")

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert served["notRightNow"]["offered"] is True
    assert call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})["backoffDays"] == 1


def test_a_put_off_question_is_held_from_serving_for_its_backoff_and_served_again_after(vault, monkeypatch):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    first = call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]["practiceItemId"]

    deferral = call(ctx, "practice.defer_not_now", {"practiceItemId": first, "sessionId": session_id})

    # During the backoff neither the plan nor Today's list serves it.
    assert call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"].get("practiceItemId") != first
    assert first not in queue_ids(ctx, session_id)
    at(monkeypatch, later(DAY1, hours=12))
    assert first not in queue_ids(sidecar(vault.root), session_id)
    # After it, it is served again.
    at(monkeypatch, later(DAY1, days=deferral["backoffDays"], hours=1))
    returned = sidecar(vault.root)
    later_session = call(returned, "start_session", {"availableMinutes": 25})["sessionId"]
    assert first in queue_ids(returned, later_session)


def test_a_check_falling_due_during_the_backoff_is_served_when_it_falls_due(vault, monkeypatch):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=3), expires=later(DAY1, hours=8))

    at(monkeypatch, later(DAY1, hours=4))
    due = sidecar(vault.root)

    assert "pi_extra_1" in queue_ids(due, session_id)
    served = call(due, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    assert served["intentCheck"]["kind"] == "cold_followup"
    assert served["notRightNow"]["offered"] is False
    assert task_status(vault.root, task_id) in ("pending", "served")


def test_an_exam_reserved_item_is_never_put_off(vault):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    Repository(vault.root / "state.sqlite").insert_exam_pool_items([{
        "id": "pool_1", "goal_id": "goal_exam", "practice_item_id": "pi_extra_2", "reserved_at": "2026-10-11T09:00:00Z",
    }])

    # Practice never serves it (the exam stays a fair test); a deferral naming it is refused all the same.
    _refused_and_nothing_written(vault.root, ctx, session_id, "pi_extra_2")
    _refused_and_nothing_written(vault.root, ctx, None, "pi_extra_2")


@pytest.mark.parametrize("state", ["published", "opened"])
def test_a_delayed_check_an_assessment_holds_is_a_check_and_never_put_off(tmp_path, monkeypatch, state):
    # A lesson's delayed check published by its serve is held as an exam item is (the one held class): a deferral of
    # it is the check refusal, with the check's sentence, not the diagnosis probe's, and writes nothing.
    from learnloop.content.sources.exam_material import HELD_CHECK, held_item
    from learnloop_sidecar.deferral_view import deferral_view
    from tests.assessment_hold_helpers import make_held
    from tests.assessment_hold_helpers import sidecar as held_sidecar

    held = make_held(state, tmp_path, monkeypatch)
    assert held_item(held.lesson.repository, held.item_id) == HELD_CHECK
    at(monkeypatch, held.clock.now())
    ctx = held_sidecar(held.lesson)

    # The item door opens it only through its own Check once; the control's view is the same predicate.
    view = deferral_view(held.lesson.vault(), held.lesson.repository, held.item_id)
    assert view == {"offered": False, "refusal": "check", "reason": CHECK_SENTENCE, "lets_go": True}
    _refused_and_nothing_written(held.lesson.paths.root, ctx, None, held.item_id)


def test_a_due_check_once_is_never_put_off(tmp_path, monkeypatch):
    from tests.intent_fakes import NOW, make_intent_vault

    iv = make_intent_vault(tmp_path / "vault")
    at(monkeypatch, NOW)
    ctx = sidecar(iv.root)
    call(ctx, "set_intent", {"scopeKind": "practice_item", "scopeId": "pi_b1", "choice": "check_once"})
    at(monkeypatch, NOW + timedelta(days=8))
    session_id = call(ctx, "start_session", {})["sessionId"]

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_b1", "sessionId": session_id})

    assert served["intentCheck"]["cold"] is True
    assert served["notRightNow"]["refusal"] == "check"
    _refused_and_nothing_written(iv.root, ctx, session_id, "pi_b1")


def test_the_days_randomized_check_is_a_measurement_with_a_deadline(tmp_path):
    from learnloop.daily_plan import engine
    from learnloop.router_objective import checks as C
    from learnloop_sidecar.deferral_view import RANDOMIZED_CHECK, deadline_check

    from tests.daily_plan_fakes import record_attempt
    from tests.ro5_checks_helpers import _env

    env = _env(tmp_path)
    for _ in range(30):
        _record, step = engine.advance(env, serve=True)
        if step is None or step["kind"] != "item":
            pytest.skip("no check was administered")  # pragma: no cover
        with env.repository.connection() as connection:
            drawn = {str(entry["practice_item_id"]) for entry in C.administered(connection).values()}
        if step["practice_item_id"] in drawn:
            break
        assert deadline_check(env.vault, env.repository, step["practice_item_id"], now=env.clock.now()) is None
        env.clock.advance(2)
        record_attempt(env.repository, step["practice_item_id"], step["learning_object_id"], env.clock.now(),
                       session_id=env.session_id)

    assert deadline_check(env.vault, env.repository, step["practice_item_id"], now=env.clock.now()) == RANDOMIZED_CHECK


@pytest.fixture
def drills(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    at(monkeypatch, DAY1)
    paths = create_daily_plan_vault(tmp_path / "vault", learning_objects={"lo_extra": [("pi_d1", 1.0), ("pi_d2", 1.0)]},
                                    plan_toml=NO_CHECKS)
    for item_path in paths.root.rglob("*.yaml"):
        item = read_yaml(item_path)
        if isinstance(item, dict) and "practice_mode" in item:
            item["practice_mode"] = "spoken_explain_back"
            item["expected_minutes"] = 1.0
            write_yaml(item_path, item)
    return paths


def test_the_phones_waiting_room_never_lists_a_check_with_a_deadline(drills):
    ctx = sidecar(drills.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    call(ctx, "set_plan_minutes", {"sessionId": session_id, "minutes": 25})
    listed = {entry["practiceItemId"] for entry in call(ctx, "adherence.launch_surface", {})["waitingRoom"]}
    assert listed
    checked = sorted(listed)[0]
    check_on(drills.root, checked, kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6),
             learning_object_id=ctx.require_vault()[0].practice_items[checked].learning_object_id)

    room = {entry["practiceItemId"] for entry in call(sidecar(drills.root), "adherence.launch_surface", {})["waitingRoom"]}

    assert checked not in room
    assert room == listed - {checked}


def test_a_refused_deferral_prepares_no_queue_settles_nothing_and_starts_no_job(tmp_path, monkeypatch):
    # The refusal is decided before the plan's environment is built: building it prepares the queue (a "Check once"
    # an attempt answered is satisfied there, measurement states settled, follow-ups queued, background work
    # started), and a refusal that came after would leave those written.
    import learnloop_sidecar.handlers.daily_plan as plan_handlers
    from tests.daily_plan_fakes import record_attempt
    from tests.intent_fakes import NOW, make_intent_vault

    iv = make_intent_vault(tmp_path / "vault")
    at(monkeypatch, NOW)
    ctx = sidecar(iv.root)
    for item_id in ("pi_b1", "pi_c1"):
        call(ctx, "set_intent", {"scopeKind": "practice_item", "scopeId": item_id, "choice": "check_once"})
    at(monkeypatch, NOW + timedelta(days=8))
    ctx = sidecar(iv.root)
    session_id = call(ctx, "start_session", {})["sessionId"]
    # pi_c1's check is answered and not yet settled: the next queue preparation would satisfy it.
    record_attempt(iv.repository, "pi_c1", "lo_c", NOW + timedelta(days=8))
    prepared: list[str | None] = []
    prepare = plan_handlers.prepare_queue_build
    monkeypatch.setattr(plan_handlers, "prepare_queue_build",
                        lambda *args: prepared.append(args[-1]) or prepare(*args))

    _refused_and_nothing_written(iv.root, ctx, session_id, "pi_b1")

    assert prepared == []
    # The same deferral of an ordinary question prepares the queue as before (the spy sees it).
    call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_a1", "sessionId": session_id})
    assert prepared == [session_id]


@pytest.mark.parametrize("version", [PROBE_ROUTER_FIXES_ALGORITHM_VERSION, REVISED_PROBE_READING_ALGORITHM_VERSION,
                                     DELAYED_GENERATED_ALGORITHM_VERSION])
def test_below_the_tag_a_due_check_and_a_probe_are_put_off_and_recorded_as_before(tmp_path, monkeypatch, version):
    # Below the successor tag every deferral is accepted and its row written, as the predecessor did: the rows are
    # what the backoff and the third deferral's triage count, so refusing one would change an older vault's records.
    import learnloop.followup_serve.identity as identity

    never_stop_or_offer_draws(monkeypatch)
    at(monkeypatch, DAY1)
    older = create_daily_plan_vault(tmp_path / "older", learning_objects=ITEMS, plan_toml=NO_CHECKS, version=version)
    monkeypatch.setattr(identity, "is_generated_probe", lambda _repository, item_id: item_id == "pi_extra_2")
    ctx = sidecar(older.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(older.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))
    for item_id in ("pi_extra_1", "pi_extra_2"):
        served = call(ctx, "get_practice_item", {"practiceItemId": item_id, "sessionId": session_id})
        assert served["notRightNow"] == {"offered": True, "refusal": None, "reason": None, "letsGo": False}

    counts = []
    for _ in range(3):
        before = stored_rows(older.root)
        reply = call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
        after = stored_rows(older.root)
        added = [row for row in after["item_deferrals"] if row not in before["item_deferrals"]]
        assert len(added) == 1 and added[0][1] == "pi_extra_1"
        assert {**after, "item_deferrals": before["item_deferrals"]} == before
        counts.append((reply["backoffDays"], reply["needsTriage"]))
    # The rows drive the backoff and the third deferral's triage, as before.
    assert counts == [(1, False), (3, False), (7, True)]
    assert task_status(older.root, task_id) in ("pending", "served")
    assert call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_2", "sessionId": session_id})["backoffDays"] == 1


def test_a_frozen_self_grades_own_disclosure_is_judged_by_the_deferral_as_submit_judges_it(vault):
    # The key shown after the trace was frozen is no exposure of that trace: submit takes the frozen answer as the
    # check, so the deferral reads the same check and refuses it. Without the draft's identity it read the display as
    # an exposure, called the check practice and put it off.
    from learnloop.attempts.attempts import submit_eligibility_inputs
    from learnloop.serve_eligibility import ELIGIBLE, SERVE, SUBMIT, decide
    from learnloop_sidecar.deferral_view import COLD_FOLLOWUP, deadline_check, frozen_self_grade

    ctx = sidecar(vault.root)
    vault_now, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))
    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    assert served["notRightNow"]["refusal"] == "check"
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": "pi_extra_1", "answerMd": "my answer",
                                      "submissionId": "sub_1"})
    disclosure = {"sessionId": session_id, "practiceItemId": "pi_extra_1", "submissionId": "sub_1", "answerMd": "my answer"}
    call(ctx, "record_self_grade_disclosure", disclosure)
    call(ctx, "record_self_grade_disclosure", {**disclosure, "displayId": "display_1"})

    from learnloop_sidecar.handlers.sessions import draft_self_grade_disclosure

    frozen = draft_self_grade_disclosure(repository.fetch_session_checkpoint(session_id))
    key, trace = frozen_self_grade(frozen, "pi_extra_1", "sub_1")
    assert key == "sub_1"
    for words in (trace, "an answer changed after the key was shown"):
        submitted = decide(submit_eligibility_inputs(repository, "pi_extra_1", at=iso(DAY1), learning_object_id="lo_extra",
                                                     submission_id=key, learner_answer_md=words), SUBMIT)
        taken_cold = submitted.verdict == SERVE and submitted.reason == ELIGIBLE and task_id in submitted.task_ids
        deadline = deadline_check(vault_now, repository, "pi_extra_1", now=DAY1, submission_id=key, learner_answer_md=words)
        assert (deadline == COLD_FOLLOWUP) == taken_cold, words
        assert taken_cold is (words == trace)

    before = stored_rows(vault.root)
    with pytest.raises(SidecarError) as refused:
        call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id,
                                             "submissionId": "sub_1"})
    assert refused.value.code == "not_deferrable"
    assert stored_rows(vault.root) == before



def _frozen_and_displayed(ctx, session_id: str) -> None:
    # A plain self-grade freezes the draft's trace, then shows its key (the display's reveal row is written).
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": "pi_extra_1", "answerMd": "my answer",
                                      "submissionId": "sub_1"})
    disclosure = {"sessionId": session_id, "practiceItemId": "pi_extra_1", "submissionId": "sub_1", "answerMd": "my answer"}
    call(ctx, "record_self_grade_disclosure", disclosure)
    call(ctx, "record_self_grade_disclosure", {**disclosure, "displayId": "display_1"})


def _submit_takes_it_cold(repository, task_id: str, at) -> None:
    from learnloop.attempts.attempts import submit_eligibility_inputs
    from learnloop.serve_eligibility import ELIGIBLE, SERVE, SUBMIT, decide

    submitted = decide(submit_eligibility_inputs(repository, "pi_extra_1", at=iso(at), learning_object_id="lo_extra",
                                                 submission_id="sub_1", learner_answer_md="my answer"), SUBMIT)
    assert (submitted.verdict, submitted.reason, submitted.task_ids) == (SERVE, ELIGIBLE, (task_id,))


@pytest.mark.parametrize("door", ["get_practice_item", "get_today_queue", "next_plan_item"])
def test_a_serve_after_a_frozen_self_grades_own_key_display_judges_the_check_as_submit_does(vault, door):
    # The other order of the test above: the key is shown first, then the session serves the item. Submit takes the
    # frozen answer as the check (its own display is exempt), so the serve reads the same check: the task keeps its
    # time and stays due, and the item is served as the check. Read without the draft, the display pushed the check
    # past the display's coverage, out of its window.
    ctx = sidecar(vault.root)
    _vault, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))
    not_before = repository.followup_task(task_id)["not_before"]
    _frozen_and_displayed(ctx, session_id)

    if door == "get_practice_item":
        served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
        assert "eligibility" not in served
        assert served["notRightNow"]["refusal"] == "check"
    elif door == "get_today_queue":
        assert "pi_extra_1" in queue_ids(ctx, session_id)
    else:
        call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})

    assert repository.followup_task(task_id)["not_before"] == not_before
    assert task_status(vault.root, task_id) in ("pending", "served")
    _submit_takes_it_cold(repository, task_id, DAY1)


def test_a_check_not_yet_due_is_not_listed_as_held_back_by_its_drafts_own_key_display(vault, monkeypatch):
    # The queue lists a cold check as held back when a reveal since it was set will hold it. The draft's own display
    # will not: when the check falls due inside the display's coverage the session serves it as the check.
    ctx = sidecar(vault.root)
    _vault, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=2), expires=later(DAY1, hours=8))
    _frozen_and_displayed(ctx, session_id)

    queue = call(ctx, "get_today_queue", {"sessionId": session_id})
    assert task_id not in {row["followupTaskId"] for row in queue["deferredColdChecks"]}

    at(monkeypatch, later(DAY1, hours=3))
    due = sidecar(vault.root)
    served = call(due, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    assert "eligibility" not in served
    _submit_takes_it_cold(repository, task_id, later(DAY1, hours=3))


def test_a_put_off_question_whose_check_falls_due_is_kept_by_the_plan_after_its_drafts_own_key_display(vault, monkeypatch):
    # A question put off before its check fell due stays in the plan once the check is due and taken cold; the draft's
    # own display does not make it practice there either (submit takes the frozen answer as the check).
    from learnloop.daily_plan.put_off import deferrals
    from learnloop_sidecar.handlers.daily_plan import plan_env_for_write

    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=3), expires=later(DAY1, hours=8))
    at(monkeypatch, later(DAY1, hours=4))
    due = sidecar(vault.root)
    _vault, repository = due.require_vault()
    _frozen_and_displayed(due, session_id)

    assert "pi_extra_1" not in deferrals(plan_env_for_write(due, session_id))
    _submit_takes_it_cold(repository, task_id, later(DAY1, hours=4))


def test_the_serves_reading_of_its_own_draft_is_never_replayed(vault, monkeypatch):
    # Why the fix needs no algorithm tag: the serve's judgment of its draft (a hold, a re-time) is a live decision on a
    # workflow row, and no replayer asks it. The frozen answer, served after its own key display, is taken cold and
    # answers the check; a rebuild of every derived table over that history never reaches the serve's decision or the
    # session's draft, and gives what the rebuild before it gave.
    from learnloop.attempts import reveal_ledger
    from learnloop.db.table_roles import TableRole, tables_for_role
    from learnloop.scheduling import scheduler
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state

    ctx = sidecar(vault.root)
    vault_now, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))
    _frozen_and_displayed(ctx, session_id)
    assert "eligibility" not in call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    result = call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": "pi_extra_1", "answerMd": "my answer",
        "attemptType": "independent_attempt", "submissionId": "sub_1",
        "selfGrade": {"criterionPoints": {}, "confidence": 3}})
    assert repository.fetch_practice_attempt(result["attemptId"])["primed"] == 0
    assert task_status(vault.root, task_id) not in ("pending", "served")

    derived = tables_for_role(TableRole.DERIVED)

    def rebuilt() -> dict[str, list[tuple]]:
        rebuild_all_derived_state(vault_now, repository)
        return {table: rows for table, rows in stored_rows(vault.root).items() if table in derived}

    before = rebuilt()
    asked: list[str] = []
    for module, name in ((scheduler, "cold_check_decision"), (reveal_ledger, "session_frozen_self_grade"),
                         (reveal_ledger, "frozen_self_grade")):
        original = getattr(module, name)
        monkeypatch.setattr(module, name, lambda *args, _name=name, _original=original, **kwargs:
                            asked.append(_name) or _original(*args, **kwargs))

    assert rebuilt() == before
    assert asked == []
