"""A session idle longer than the limit is never resumed: it is ended at its last activity.

``Repository.end_idle_sessions`` ends every open session whose last attempt or
checkpoint write (else its start) is more than ``SESSION_IDLE_LIMIT`` old, at
that activity, the rule a start ends the other open sessions by, and keeps its
checkpoint in ``session_handoffs`` as starting fresh does. A start, the
desktop's open and attach (``load_vault``) and a session read (``get_session``,
how the phone resumes and how the desktop rechecks its session) apply it first,
so no surface takes such a session as the current one. The TUI and the CLI
record and resume no practice session, so they have nothing to apply it to.

The store tests run on the injected clock. The sidecar's handlers read the
system clock, so their sessions are written with times relative to now, with
an hour's margin either side of the limit.
"""

from __future__ import annotations

import json
import multiprocessing
import traceback
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.clock import FrozenClock, utc_now_iso
from learnloop.db.repositories import Repository
from learnloop.db.stores.session_ownership import SESSION_IDLE_LIMIT, SessionOwnershipError
from learnloop.router_objective import sessions as session_receipts
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY
from learnloop_sidecar.request_origin import RequestOrigin

from tests.helpers import create_basic_vault

ITEM = "pi_svd_define_001"
PHONE = "dev_phone"
T0 = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)


def _at(instant: datetime) -> FrozenClock:
    return FrozenClock(instant)


def _iso(instant: datetime) -> str:
    return utc_now_iso(FrozenClock(instant))


def _call(ctx: SidecarContext, name: str, params: dict):
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def _vault(tmp_path: Path, *, fresh: bool = False):
    paths = create_basic_vault(tmp_path / "vault", fresh=fresh)
    repository = Repository(paths.sqlite_path)
    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO mobile_devices (id, label, scope, token_hash, created_at) "
            "VALUES (?, 'Phone', 'app', 'hash', '2026-10-01T00:00:00Z')",
            (PHONE,),
        )
        connection.commit()
    return paths, repository


def _desktop(paths) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load_secondary(paths.root)
    ctx.grading_provider_override = "manual"
    return ctx


def _session(repository: Repository, session_id: str) -> dict:
    session = repository.fetch_session(session_id)
    assert session is not None
    return session


def _draft(repository: Repository, session_id: str, at: datetime, answer: str = "my half-written answer") -> None:
    repository.update_session_checkpoint(
        session_id, current_practice_item_id=ITEM, current_answer=answer, clock=_at(at)
    )


def _backdate(repository: Repository, session_id: str, *, started: datetime, last_activity: datetime) -> None:
    """A session the sidecar started now, moved back to ``started`` with its checkpoint last written at
    ``last_activity``: the handlers read the system clock, so their sessions are aged by rewriting the rows."""

    with repository.connection() as connection:
        connection.execute(
            "UPDATE sessions SET started_at = ?, updated_at = ? WHERE id = ?",
            (_iso(started), _iso(started), session_id),
        )
        connection.execute(
            "UPDATE session_checkpoints SET updated_at = ? WHERE session_id = ?", (_iso(last_activity), session_id)
        )
        connection.commit()


# -- the rule, on the injected clock ------------------------------------------


def test_a_session_idle_just_under_the_limit_stays_open_and_just_over_ends_at_its_last_activity(tmp_path):
    _paths, repository = _vault(tmp_path)
    session_id = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    last = T0 + timedelta(minutes=15)
    _draft(repository, session_id, last)

    assert repository.end_idle_sessions(None, clock=_at(last + SESSION_IDLE_LIMIT - timedelta(seconds=1))) == []
    assert repository.end_idle_sessions(None, clock=_at(last + SESSION_IDLE_LIMIT)) == []
    assert _session(repository, session_id)["ended_at"] is None

    now = last + SESSION_IDLE_LIMIT + timedelta(seconds=1)
    assert repository.end_idle_sessions(None, clock=_at(now)) == [session_id]
    session = _session(repository, session_id)
    assert session["ended_at"] == _iso(last)
    assert session["updated_at"] == _iso(now)
    assert repository.most_recent_open_session() is None


def test_a_session_with_no_activity_ends_at_its_start(tmp_path):
    _paths, repository = _vault(tmp_path)
    untouched = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))

    assert repository.end_idle_sessions(None, clock=_at(T0 + SESSION_IDLE_LIMIT + timedelta(hours=1))) == [untouched]
    assert _session(repository, untouched)["ended_at"] == _iso(T0)


def test_the_idle_limit_and_a_start_end_a_session_at_the_same_instant(tmp_path):
    """One rule: a session a start ends and one the idle limit ends, with the same activity, end at the same time."""

    _paths, repository = _vault(tmp_path)
    last = T0 + timedelta(minutes=20)
    by_start = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    _draft(repository, by_start, last)
    repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0 + timedelta(hours=2)))
    assert _session(repository, by_start)["ended_at"] == _iso(last)

    _paths2, other = _vault(tmp_path / "second")
    by_limit = other.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    _draft(other, by_limit, last)
    other.end_idle_sessions(None, clock=_at(last + SESSION_IDLE_LIMIT + timedelta(hours=1)))
    assert _session(other, by_limit)["ended_at"] == _session(repository, by_start)["ended_at"]


def test_the_checkpoint_is_kept_as_a_handoff_as_starting_fresh_keeps_one(tmp_path):
    _paths, repository = _vault(tmp_path)
    session_id = repository.start_session_exclusive({"available_minutes": 25}, PHONE, clock=_at(T0))
    _draft(repository, session_id, T0 + timedelta(minutes=5), answer="First line\nsecond line")
    now = T0 + SESSION_IDLE_LIMIT + timedelta(days=1)

    repository.end_idle_sessions(None, clock=_at(now))

    [handoff] = repository.session_handoffs(session_id)
    assert handoff["kind"] == "replace"
    assert handoff["from_device_id"] == PHONE
    assert handoff["to_device_id"] is None
    assert handoff["generation"] == 0
    assert handoff["at"] == _iso(now)
    assert handoff["checkpoint"]["current_practice_item_id"] == ITEM
    assert handoff["checkpoint"]["current_answer"] == "First line\nsecond line"
    # The checkpoint row itself is untouched, as a start leaves the ones it ends.
    assert repository.fetch_session_checkpoint(session_id)["current_answer"] == "First line\nsecond line"


def test_a_pending_self_grade_disclosure_is_settled_as_a_start_settles_one(tmp_path):
    _paths, repository = _vault(tmp_path)
    session_id = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    _draft(repository, session_id, T0)
    settled: list[str] = []

    repository.end_idle_sessions(
        None,
        settle_checkpoint=lambda checkpoint: settled.append(checkpoint["session_id"]),
        clock=_at(T0 + SESSION_IDLE_LIMIT + timedelta(hours=1)),
    )

    assert settled == [session_id]


def test_ending_idle_sessions_is_idempotent(tmp_path):
    _paths, repository = _vault(tmp_path)
    session_id = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    first = T0 + SESSION_IDLE_LIMIT + timedelta(hours=1)
    assert repository.end_idle_sessions(None, clock=_at(first)) == [session_id]
    ended = _session(repository, session_id)

    assert repository.end_idle_sessions(None, clock=_at(first + timedelta(days=30))) == []
    assert _session(repository, session_id) == ended
    assert len(repository.session_handoffs(session_id)) == 1


def test_a_start_from_another_device_is_not_blocked_by_a_session_idle_past_the_limit(tmp_path):
    _paths, repository = _vault(tmp_path)
    stale = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    _draft(repository, stale, T0 + timedelta(minutes=10))

    fresh = repository.start_session_exclusive(
        {"available_minutes": 10}, PHONE, clock=_at(T0 + SESSION_IDLE_LIMIT + timedelta(days=2))
    )

    assert _session(repository, stale)["ended_at"] == _iso(T0 + timedelta(minutes=10))
    assert repository.most_recent_open_session()["id"] == fresh
    [handoff] = repository.session_handoffs(stale)
    assert (handoff["kind"], handoff["from_device_id"], handoff["to_device_id"]) == ("replace", None, PHONE)


def test_a_start_from_another_device_still_reports_a_session_in_use(tmp_path):
    _paths, repository = _vault(tmp_path)
    held = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    _draft(repository, held, T0 + timedelta(minutes=10))

    with pytest.raises(SessionOwnershipError) as refused:
        repository.start_session_exclusive(
            {"available_minutes": 10}, PHONE, clock=_at(T0 + SESSION_IDLE_LIMIT - timedelta(hours=1))
        )

    assert refused.value.code == "session_open_elsewhere"
    assert _session(repository, held)["ended_at"] is None
    assert repository.session_handoffs(held) == []


def _close_in_process(sqlite_path: str, now_iso: str, barrier, pipe) -> None:
    try:
        repository = Repository.attach(Path(sqlite_path))
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
        barrier.wait(timeout=30)
        pipe.send(("ok", repository.end_idle_sessions(None, clock=FrozenClock(now))))
    except BaseException:  # noqa: BLE001 - reported to the parent
        pipe.send(("error", traceback.format_exc()))
    finally:
        pipe.close()


@pytest.mark.durability
def test_two_processes_closing_the_same_session_end_it_once(tmp_path):
    paths, repository = _vault(tmp_path, fresh=True)
    session_id = repository.start_session_exclusive({"available_minutes": 25}, None, clock=_at(T0))
    _draft(repository, session_id, T0 + timedelta(minutes=5))
    now = _iso(T0 + SESSION_IDLE_LIMIT + timedelta(days=1))

    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    processes, pipes = [], []
    for _ in range(2):
        parent, child = context.Pipe()
        process = context.Process(target=_close_in_process, args=(str(paths.sqlite_path), now, barrier, child))
        process.start()
        child.close()
        processes.append(process)
        pipes.append(parent)
    replies = []
    try:
        for parent in pipes:
            assert parent.poll(120), "a closing process did not reply"
            replies.append(parent.recv())
        for process in processes:
            process.join(timeout=10)
            assert process.exitcode == 0
    finally:
        for process in processes:
            if process.is_alive():
                process.kill()

    assert all(reply[0] == "ok" for reply in replies), replies
    assert sorted(reply[1] for reply in replies) == [[], [session_id]]
    assert _session(repository, session_id)["ended_at"] == _iso(T0 + timedelta(minutes=5))
    assert len(repository.session_handoffs(session_id)) == 1


# -- the surfaces, on the system clock -----------------------------------------


def _desktop_session(ctx: SidecarContext, repository: Repository, *, idle: timedelta, length: timedelta) -> str:
    """A desktop session with a draft, its last activity ``idle`` ago and ``length`` after its start."""

    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    _call(ctx, "update_session_checkpoint", {"sessionId": session_id, "currentPracticeItemId": ITEM,
                                             "currentAnswer": "left in July"})
    last = datetime.now(UTC) - idle
    _backdate(repository, session_id, started=last - length, last_activity=last)
    return session_id


def test_the_desktop_opens_on_today_instead_of_a_session_idle_past_the_limit(tmp_path):
    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    session_id = _desktop_session(ctx, repository, idle=SESSION_IDLE_LIMIT + timedelta(hours=1),
                                  length=timedelta(minutes=15))
    last_activity = repository.fetch_session_checkpoint(session_id)["updated_at"]

    snapshot = _call(ctx, "load_vault", {})

    assert snapshot["activeSession"] is None
    assert _session(repository, session_id)["ended_at"] == last_activity
    assert repository.session_handoffs(session_id)[0]["checkpoint"]["current_answer"] == "left in July"
    # A start afterwards is a new session; nothing asks to replace the old one.
    fresh = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    assert fresh != session_id


def test_the_desktop_resumes_a_session_idle_under_the_limit(tmp_path):
    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    session_id = _desktop_session(ctx, repository, idle=SESSION_IDLE_LIMIT - timedelta(hours=1),
                                  length=timedelta(minutes=15))

    snapshot = _call(ctx, "reload_vault", {})

    assert snapshot["activeSession"]["sessionId"] == session_id
    assert _session(repository, session_id)["ended_at"] is None


def test_opening_the_vault_as_primary_ends_a_session_idle_past_the_limit(tmp_path):
    paths, repository = _vault(tmp_path)
    session_id = _desktop_session(_desktop(paths), repository, idle=SESSION_IDLE_LIMIT + timedelta(hours=1),
                                  length=timedelta(minutes=15))

    ctx = SidecarContext()
    ctx.load(paths.root, maintenance=False)
    try:
        assert _session(repository, session_id)["ended_at"] is not None
        assert ctx.app_snapshot()["activeSession"] is None
    finally:
        ctx.close()


def test_the_phone_does_not_resume_its_session_idle_past_the_limit(tmp_path):
    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    phone = RequestOrigin(device_id=PHONE)
    with ctx.acting_as(phone):
        session_id = _call(ctx, "start_session", {"availableMinutes": 10})["sessionId"]
        _call(ctx, "update_session_checkpoint", {"sessionId": session_id, "currentPracticeItemId": ITEM,
                                                 "currentAnswer": "on the bus"})
    last = datetime.now(UTC) - SESSION_IDLE_LIMIT - timedelta(hours=1)
    _backdate(repository, session_id, started=last - timedelta(minutes=8), last_activity=last)
    revision = repository.queue_revision()["revision"]

    with ctx.acting_as(phone):
        snapshot = _call(ctx, "get_session", {"sessionId": session_id})

    assert snapshot["endedAt"] == _iso(last)
    [handoff] = repository.session_handoffs(session_id)
    assert (handoff["from_device_id"], handoff["to_device_id"]) == (PHONE, PHONE)
    assert handoff["checkpoint"]["current_answer"] == "on the bus"
    # The desktop's poll is told: the session it may show has ended.
    assert repository.queue_revision()["revision"] != revision


def test_the_phone_resumes_its_session_idle_under_the_limit(tmp_path):
    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    phone = RequestOrigin(device_id=PHONE)
    with ctx.acting_as(phone):
        session_id = _call(ctx, "start_session", {"availableMinutes": 10})["sessionId"]
    last = datetime.now(UTC) - SESSION_IDLE_LIMIT + timedelta(hours=1)
    _backdate(repository, session_id, started=last, last_activity=last)
    revision = repository.queue_revision()["revision"]

    with ctx.acting_as(phone):
        snapshot = _call(ctx, "get_session", {"sessionId": session_id})

    assert snapshot["endedAt"] is None
    assert repository.queue_revision()["revision"] == revision


def test_the_phone_starts_without_being_asked_about_a_desktop_session_idle_past_the_limit(tmp_path):
    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    stale = _desktop_session(ctx, repository, idle=SESSION_IDLE_LIMIT + timedelta(days=100),
                             length=timedelta(minutes=15))

    with ctx.acting_as(RequestOrigin(device_id=PHONE)):
        fresh = _call(ctx, "start_session", {"availableMinutes": 10})["sessionId"]

    assert fresh != stale
    assert _session(repository, stale)["ended_at"] is not None


def test_a_closed_session_s_end_reads_its_own_length(tmp_path):
    """What ``SessionFinishHud.sessionLengthLine`` subtracts: the session's own start and last activity, never the
    break after it, even when the screen that still held it ends it afterwards."""

    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    session_id = _desktop_session(ctx, repository, idle=SESSION_IDLE_LIMIT + timedelta(days=120),
                                  length=timedelta(minutes=15))
    _call(ctx, "get_session", {"sessionId": session_id})

    finish = _call(ctx, "end_session", {"sessionId": session_id})

    started = datetime.fromisoformat(finish["startedAt"].replace("Z", "+00:00"))
    ended = datetime.fromisoformat(finish["endedAt"].replace("Z", "+00:00"))
    assert ended - started == timedelta(minutes=15)


def _end_receipt(repository: Repository, session_id: str) -> dict:
    with repository.connection() as connection:
        [end] = [dict(row) for row in connection.execute(
            "SELECT * FROM session_receipts WHERE session_id = ? AND kind = ?", (session_id, session_receipts.END))]
    end["detail"] = json.loads(end.pop("detail_json"))
    return end


def test_the_end_receipt_of_a_closed_session_records_an_abandoned_session_at_its_last_activity(tmp_path):
    """The router objective's receipts: the next start's sweep records the closed session's end where the learner
    stopped, as a session nobody ended (inferred), never as one a start replaced, although its checkpoint was kept
    as a ``replace`` handoff."""

    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    session_id = _desktop_session(ctx, repository, idle=SESSION_IDLE_LIMIT + timedelta(hours=3),
                                  length=timedelta(minutes=15))
    last_activity = repository.fetch_session_checkpoint(session_id)["updated_at"]
    _call(ctx, "load_vault", {})

    _call(ctx, "start_session", {"availableMinutes": 25})

    end = _end_receipt(repository, session_id)
    assert end["ended_at"] == last_activity
    assert (end["end_reason"], end["end_basis"]) == (session_receipts.APP_CLOSED, session_receipts.INFERRED)
    assert end["detail"] == {"recovered_by": "start_session", "idle_limit": True}


@pytest.mark.parametrize("idle", [timedelta(minutes=10), SESSION_IDLE_LIMIT - timedelta(hours=1)],
                         ids=["just_left", "just_under_the_limit"])
def test_a_session_another_device_started_fresh_over_is_still_recorded_as_replaced(tmp_path, idle):
    paths, repository = _vault(tmp_path)
    ctx = _desktop(paths)
    session_id = _desktop_session(ctx, repository, idle=idle, length=timedelta(minutes=15))
    last_activity = repository.fetch_session_checkpoint(session_id)["updated_at"]

    with ctx.acting_as(RequestOrigin(device_id=PHONE)):
        _call(ctx, "start_session", {"availableMinutes": 10, "replace": session_id})

    end = _end_receipt(repository, session_id)
    assert end["ended_at"] == last_activity
    assert (end["end_reason"], end["end_basis"]) == (session_receipts.RULE, session_receipts.EXPLICIT)
    assert end["detail"] == {"recovered_by": "start_session", "replaced": True}


def test_a_replace_handoff_exactly_the_limit_after_the_end_is_a_start_fresh(tmp_path):
    """The boundary the sweep reads: the limit leaves open a session idle exactly the limit, so only a start fresh
    can have replaced it; one second later only the idle limit can have."""

    from learnloop.router_objective.sessions import _replace_handoffs

    _paths, repository = _vault(tmp_path)
    found = {}
    for name, offset in (("at", SESSION_IDLE_LIMIT), ("after", SESSION_IDLE_LIMIT + timedelta(seconds=1))):
        session_id = repository.create_session(clock=_at(T0))
        with repository.connection() as connection:
            connection.execute("UPDATE sessions SET ended_at = ? WHERE id = ?", (_iso(T0), session_id))
            connection.execute(
                "INSERT INTO session_handoffs (id, session_id, kind, from_device_id, to_device_id, generation, "
                "checkpoint_json, at) VALUES (?, ?, 'replace', NULL, NULL, 0, NULL, ?)",
                (f"sho_{name}", session_id, _iso(T0 + offset)),
            )
            connection.commit()
            found[name] = _replace_handoffs(connection, session_id, _iso(T0))

    assert found == {"at": (True, False), "after": (False, True)}
