"""A serve exempts its session's draft's own key display only while that draft is exactly the one the self-grade froze.

The serve names the draft it would submit (``reveal_ledger.serving_draft``): the session's checkpoint, while its
current draft has the frozen self-grade's retry key and its answer hashes to the frozen trace. Anything else (an
answer edited after the display, as the phone allows on a restored draft; another key; another session; another item;
a disclosure row with no frozen self-grade behind it; a checkpoint that cannot be read) exempts nothing, and the serve
decides exactly as a serve with no draft. Another reveal in the window still holds the check. The draft is read once
per serving batch, and replay never reads it.
"""

from __future__ import annotations

from contextlib import closing

import pytest

from learnloop.attempts.reveal_ledger import frozen_trace_hash, record_self_grade_disclosure_display, record_reveal
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.serve_eligibility import ELIGIBLE, SERVE
from learnloop_sidecar.request_origin import RequestOrigin
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import NO_CHECKS
from tests.not_right_now_helpers import (
    DAY1, at, call, check_on, freeze_and_display, later, not_before, queue_ids, sidecar, submitted, task_status,
)
from tests.router_model_fakes import never_stop_or_offer_draws

ITEMS = {"lo_extra": [("pi_extra_1", 2.0), ("pi_extra_2", 2.0), ("pi_extra_3", 2.0)]}
PHONE = RequestOrigin(device_id="dev_phone", phone_probes=True)


@pytest.fixture
def vault(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    at(monkeypatch, DAY1)
    return create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)


def _due_check(root, item_id: str = "pi_extra_1") -> str:
    return check_on(root, item_id, kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))


def _sessionless(ctx, item_id: str = "pi_extra_1"):
    """The decision a serve naming no draft makes now (read: nothing is written)."""

    from learnloop.scheduling.scheduler import cold_check_decision

    vault_now, repository = ctx.require_vault()
    return cold_check_decision(vault_now, repository, item_id)


def _as_served(decision) -> dict:
    return {"verdict": decision.verdict, "reason": decision.reason, "message": decision.message,
            "checkDueAt": decision.until}


def test_a_plan_pick_names_its_sessions_draft(vault):
    # The pick revalidates the cold check before the plan serves it: it reads the session's draft too, so the pick
    # leaves the check's time as submit would, where a sessionless revalidation pushed it past the display's coverage.
    ctx = sidecar(vault.root)
    _vault, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = _due_check(vault.root)
    due_at = not_before(vault.root, task_id)
    freeze_and_display(ctx, session_id)
    assert _sessionless(ctx).verdict != SERVE

    call(ctx, "plan_learner_pick", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert not_before(vault.root, task_id) == due_at
    assert task_status(vault.root, task_id) in ("pending", "served")
    decision = submitted(repository, "pi_extra_1", DAY1, key="sub_1", trace="my answer")
    assert (decision.verdict, decision.reason, decision.task_ids) == (SERVE, ELIGIBLE, (task_id,))


def _edited_on_the_phone(ctx, session_id: str) -> tuple[str, str]:
    # The phone adopts the session, restores the draft (its key kept, its answer editable), changes the answer and
    # saves it: the checkpoint keeps the frozen self-grade (same item, same key), the ledger keeps the display.
    freeze_and_display(ctx, session_id)
    _vault, repository = ctx.require_vault()
    generation = int(repository.fetch_session(session_id).get("owner_generation") or 0)
    with ctx.acting_as(PHONE):
        call(ctx, "adopt_session", {"sessionId": session_id, "expectedGeneration": generation})
        call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": "pi_extra_1",
                                          "answerMd": "an answer edited after the key", "submissionId": "sub_1"})
    return "sub_1", "an answer edited after the key"


def _another_key(ctx, session_id: str) -> tuple[str, str]:
    freeze_and_display(ctx, session_id)
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": "pi_extra_1", "answerMd": "my answer",
                                      "submissionId": "sub_2"})
    return "sub_2", "my answer"


def _another_session(ctx, session_id: str) -> tuple[str, str]:
    freeze_and_display(ctx, session_id)
    return "sub_9", "my answer"


def _another_item(ctx, session_id: str) -> tuple[str, str] | None:
    freeze_and_display(ctx, session_id, item_id="pi_extra_2")
    return None


def _no_frozen_self_grade(ctx, session_id: str) -> tuple[str, str] | None:
    # A disclosure row with this draft's exact identity, but no self-grade froze the draft: nothing says the display
    # came after this trace.
    _vault, repository = ctx.require_vault()
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": "pi_extra_1", "answerMd": "my answer",
                                      "submissionId": "sub_1"})
    record_self_grade_disclosure_display(repository, practice_item_id="pi_extra_1", submission_id="sub_1",
                                         frozen_hash=frozen_trace_hash("my answer", None), display_id="d1",
                                         learning_object_id="lo_extra")
    return None


NO_EXEMPTION = {
    "edited_on_the_phone": _edited_on_the_phone,
    "another_key": _another_key,
    "another_session": _another_session,
    "another_item": _another_item,
    "no_frozen_self_grade": _no_frozen_self_grade,
}


@pytest.mark.parametrize("case", sorted(NO_EXEMPTION))
def test_a_draft_that_is_not_the_frozen_one_exempts_nothing(vault, case):
    ctx = sidecar(vault.root)
    _vault, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = _due_check(vault.root)
    submission = NO_EXEMPTION[case](ctx, session_id)
    serving = session_id
    if case == "another_session":
        serving = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    expected = _sessionless(ctx)
    assert expected.verdict != SERVE

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": serving})

    assert served["eligibility"] == _as_served(expected)
    assert not_before(vault.root, task_id) == dict(expected.retimes).get(task_id, not_before(vault.root, task_id))
    if submission is not None:
        # Submit sends this draft and counts the display against it: serve and submit agree it is no cold check.
        key, trace = submission
        decision = submitted(repository, "pi_extra_1", DAY1, key=key, trace=trace)
        assert not (decision.verdict == SERVE and task_id in decision.task_ids)


def test_another_reveal_in_the_window_still_holds_the_check(vault, monkeypatch):
    # The draft's own display is exempt; a tutor's reply after the check was set is not: it holds the check for one
    # cold delay, by itself (the hold's reason is the reveal since the check was set, not the display's coverage, and
    # it lifts when the reveal's delay ends, not the display's). Held, the check is not due when the answer comes.
    from learnloop.serve_eligibility import COLD_CHECK_REVEALED_SINCE_SCHEDULED, DEFER_UNTIL

    ctx = sidecar(vault.root)
    _vault, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    at(monkeypatch, later(DAY1, hours=-2))
    task_id = _due_check(vault.root)  # set before the reveal: a reveal after it holds it
    at(monkeypatch, DAY1)
    freeze_and_display(ctx, session_id)
    record_reveal(repository, practice_item_id="pi_extra_1", source_kind="tutor_answer", amount=0.2,
                  learning_object_id="lo_extra")
    assert _sessionless(ctx).reason != COLD_CHECK_REVEALED_SINCE_SCHEDULED  # with no draft the display covers it

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert (served["eligibility"]["verdict"], served["eligibility"]["reason"]) == (
        DEFER_UNTIL, COLD_CHECK_REVEALED_SINCE_SCHEDULED)
    assert served["eligibility"]["checkDueAt"] == not_before(vault.root, task_id) == "2026-10-13T09:00:00Z"
    decision = submitted(repository, "pi_extra_1", DAY1, key="sub_1", trace="my answer")
    assert task_id not in decision.task_ids


def _corrupt_checkpoint(root, session_id: str) -> None:
    with closing(connect(root / "state.sqlite")) as connection:
        connection.execute("UPDATE session_checkpoints SET focus_block_state_json = '{not json' WHERE session_id = ?",
                           (session_id,))
        connection.commit()


@pytest.mark.parametrize("door", ["get_practice_item", "get_today_queue", "next_plan_item", "held_back", "put_off"])
def test_an_unreadable_checkpoint_exempts_nothing_and_the_ledger_is_read_as_usual(vault, door):
    from learnloop.daily_plan.put_off import deferrals
    from learnloop_sidecar.handlers.daily_plan import plan_env_for_write

    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    if door == "put_off":
        call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    task_id = _due_check(vault.root)
    if door == "held_back":
        check_on(vault.root, "pi_extra_2", kind="cold_retry", due=later(DAY1, hours=2), expires=later(DAY1, hours=8))
    freeze_and_display(ctx, session_id)
    _corrupt_checkpoint(vault.root, session_id)
    expected = _sessionless(ctx)
    retimed = dict(expected.retimes)[task_id]

    if door == "get_practice_item":
        served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
        assert served["eligibility"] == _as_served(expected)
    elif door == "get_today_queue":
        queue_ids(ctx, session_id)
    elif door == "next_plan_item":
        call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})
    elif door == "held_back":
        from learnloop.scheduling.scheduler import deferred_cold_followups

        vault_now, repository = ctx.require_vault()
        listed = {row["practice_item_id"] for row in deferred_cold_followups(vault_now, repository,
                                                                            session_id=session_id)}
        assert "pi_extra_2" in listed  # the display on the LO holds the sibling's check, unexempted
        return
    else:
        # The put-off question's check is due but its display makes it practice: the plan displaces it.
        assert "pi_extra_1" in deferrals(plan_env_for_write(ctx, session_id))
        return
    assert not_before(vault.root, task_id) == retimed


def test_a_serving_batch_reads_the_sessions_draft_once_however_many_items(vault, monkeypatch):
    from learnloop.attempts import reveal_ledger
    from learnloop.daily_plan.put_off import deferrals
    from learnloop.scheduling.scheduler import SchedulerSession, cold_check_holds_until, deferred_cold_followups, read_due_queue
    from learnloop_sidecar.handlers.daily_plan import plan_env_for_write

    ctx = sidecar(vault.root)
    vault_now, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    items = sorted(vault_now.practice_items)
    for item_id in items:
        call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id})
        _due_check(vault.root, item_id)
        check_on(vault.root, item_id, kind="certification_cold_probe", due=later(DAY1, hours=2),
                 expires=later(DAY1, hours=8))
    freeze_and_display(ctx, session_id)
    env = plan_env_for_write(ctx, session_id)
    reads: list[str] = []
    fetch = Repository.fetch_session_checkpoint
    monkeypatch.setattr(Repository, "fetch_session_checkpoint",
                        lambda self, sid: reads.append(sid) or fetch(self, sid))

    batches = {
        "queue": lambda: read_due_queue(vault_now, repository, session=SchedulerSession(session_id=session_id)),
        "held_back": lambda: deferred_cold_followups(vault_now, repository, session_id=session_id),
        "plan_holds": lambda: cold_check_holds_until(vault_now, repository, items, persist=False,
                                                     session_id=session_id),
        "put_off": lambda: deferrals(env),
    }
    drafts: list[str] = []
    read = reveal_ledger.serving_draft
    monkeypatch.setattr(reveal_ledger, "serving_draft", lambda *args: drafts.append(args[1]) or read(*args))
    counted = {}
    for name, batch in batches.items():
        reads.clear()
        drafts.clear()
        batch()
        counted[name] = (len(drafts), len(reads))
    assert {name: drafts for name, (drafts, _reads) in counted.items()} == dict.fromkeys(batches, 1), counted
    # No other read of the checkpoint per item: at most the one the draft read made.
    assert all(reads_ <= 1 for _drafts, reads_ in counted.values()), counted


def test_the_serves_reading_of_its_own_draft_is_never_replayed(vault, monkeypatch):
    # Beside the base comparison of the record (``docs/reviews/algorithm-mvp-0.85.md``): the frozen answer, served
    # after its own key display, is taken cold and answers the check; a rebuild of every derived table over that
    # history never reaches the serve's decision or the session's draft, and gives what the rebuild before it gave.
    from learnloop.attempts import reveal_ledger
    from learnloop.db.table_roles import TableRole, tables_for_role
    from learnloop.scheduling import scheduler
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
    from tests.not_right_now_helpers import stored_rows

    ctx = sidecar(vault.root)
    vault_now, repository = ctx.require_vault()
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = _due_check(vault.root)
    freeze_and_display(ctx, session_id)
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
    for module, name in ((scheduler, "cold_check_decision"), (reveal_ledger, "serving_draft")):
        original = getattr(module, name)
        monkeypatch.setattr(module, name, lambda *args, _name=name, _original=original, **kwargs:
                            asked.append(_name) or _original(*args, **kwargs))

    assert rebuilt() == before
    assert asked == []
