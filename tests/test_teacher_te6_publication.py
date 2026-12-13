"""Generated delayed checks: the serve step publishes a delayed check only while it is ready, and only what the vault
can hold.

Today's serving build publishes a due, ready, unexposed check (``scheduling.lesson_delayed_serve.publish_due``). Its
claim reads the check's lifecycle and exposure again in the transaction that records ``served``, so an exposure the
worker recorded after the build first read the check is never published over; the file step reads them again
before it writes, so a ``served`` check whose file a crash lost is not repaired once it is exposed. The file step takes
the vault lock before its transaction (the codebase's order) and writes inside it. A sealed question whose learning
object has left the vault is recorded missing with its reason instead of breaking the build, but only once a settled
reading under the vault lock agrees: a file unreadable for a moment is retried, and a served check keeps its
administration meanwhile. One check's failure never stops Today.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from learnloop.clock import FrozenClock
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedLesson, due_clock, force_arm, is_sealed, serve_today


def _ready(tmp_path, monkeypatch) -> tuple[DelayedLesson, LD.DelayedCheck]:
    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn])
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events
    return lesson, check


def _expose_meanwhile(lesson: DelayedLesson, at) -> None:
    """Another surface shows the key of a sibling on the check's LO, and the worker records the check exposed."""

    from learnloop.attempts.reveal_ledger import record_reveal_strict

    record_reveal_strict(lesson.repository, practice_item_id="pi_eig_1", source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis="tutor", clock=at)
    LD.record_exposures(lesson.repository, algorithm_version=lesson.vault().config.algorithms.algorithm_version,
                        clock=at)


def _worker_before(monkeypatch, lesson: DelayedLesson, nth: int, at) -> list[bool]:
    """The worker records the check exposed (a sibling's key shown on its LO) just before the serve step's ``nth``
    transaction begins: as another process would, between what the step read and what it writes."""

    repository = lesson.repository
    real = repository.atomic
    entered: list[bool] = []
    raced: list[bool] = []

    def atomic():
        entered.append(True)
        if len(entered) == nth and not raced:
            raced.append(True)
            _expose_meanwhile(lesson, at)
        return real()

    monkeypatch.setattr(repository, "atomic", atomic)
    return raced


def _publish_due(lesson: DelayedLesson, clock) -> list[str]:
    from learnloop.scheduling.lesson_delayed_serve import publish_due

    return publish_due(lesson.vault(), lesson.repository, clock=clock)


def test_an_exposure_recorded_after_the_build_read_the_check_is_never_published_over(tmp_path, monkeypatch):
    lesson, check = _ready(tmp_path, monkeypatch)
    due = due_clock(check)
    raced = _worker_before(monkeypatch, lesson, 1, FrozenClock(due.now() - timedelta(minutes=1)))
    assert _publish_due(lesson, due) == []
    after = lesson.check()
    assert raced and after.events[LD.EXPOSED]["detail"]["at"] == "worker"
    assert LD.SERVED not in after.events
    assert check.item_id not in lesson.vault().practice_items
    assert lesson.rows("SELECT COUNT(*) FROM generated_probe_items WHERE practice_item_id = ?",
                       (check.item_id,)) == [(0,)]


def test_an_exposure_recorded_after_the_claim_keeps_the_file_unwritten(tmp_path, monkeypatch):
    lesson, check = _ready(tmp_path, monkeypatch)
    due = due_clock(check)
    raced = _worker_before(monkeypatch, lesson, 2, FrozenClock(due.now() + timedelta(seconds=1)))
    assert _publish_due(lesson, due) == []
    after = lesson.check()
    assert raced and LD.SERVED in after.events and LD.EXPOSED in after.events
    assert check.item_id not in lesson.vault().practice_items


def test_a_lost_file_is_not_repaired_once_the_check_is_exposed(tmp_path, monkeypatch):
    from learnloop.followup_serve import publish

    lesson, check = _ready(tmp_path, monkeypatch)
    due = due_clock(check)

    def crash(*args, **kwargs):
        raise OSError("disk full")

    with monkeypatch.context() as crashing:
        crashing.setattr(publish, "write_parked_file", crash)
        try:
            _publish_due(lesson, due)
        except OSError:
            pass  # the crash, wherever it surfaces: the claim committed and the file was not written
    assert LD.SERVED in lesson.check().events and check.item_id not in lesson.vault().practice_items
    # The repairing build reads the check served and unanswered; the worker records it exposed before the file step.
    later = FrozenClock(due.now() + timedelta(minutes=2))
    raced = _worker_before(monkeypatch, lesson, 2, FrozenClock(due.now() + timedelta(minutes=1)))
    assert _publish_due(lesson, later) == []
    assert raced and LD.EXPOSED in lesson.check().events
    assert check.item_id not in lesson.vault().practice_items


def _remove_learning_object(lesson: DelayedLesson, learning_object_id: str) -> None:
    import yaml

    vault = lesson.vault()
    for item in vault.practice_items.values():
        if item.learning_object_id == learning_object_id:
            path = next(lesson.paths.root.rglob(f"practice-items/{item.id}.yaml"))
            path.unlink()
    lo_path = next(lesson.paths.root.rglob(f"learning-objects/{learning_object_id}.yaml"))
    lo_path.unlink()
    assert yaml  # the vault's own loader reads what is left
    assert learning_object_id not in lesson.vault().learning_objects


def test_a_check_whose_learning_object_left_the_vault_is_missing_and_today_still_builds(tmp_path, monkeypatch, caplog):
    lesson, check = _ready(tmp_path, monkeypatch)
    _remove_learning_object(lesson, "lo_eigen")
    caplog.set_level(logging.DEBUG)
    queue = serve_today(lesson, due_clock(check))
    assert isinstance(queue, list)
    after = lesson.check()
    assert after.events[LD.MISSING]["reason"] == LD.CONTENT_GONE
    assert LD.SERVED not in after.events and is_sealed(lesson, check.item_id)
    # The next build neither retries nor fails.
    assert isinstance(serve_today(lesson, FrozenClock(due_clock(check).now() + timedelta(hours=1))), list)
    shown = LD.lifecycle(lesson.repository, lesson.lesson_id, lesson.receipt_entries(),
                         now=due_clock(check).now().isoformat())
    assert [(row["state"], row["reason"]) for row in shown if row["node_id"] == "n1"
            and row["purpose"] == LD.PURPOSE] == [(LD.MISSING, LD.CONTENT_GONE)]


def test_one_checks_publication_failure_never_stops_today(tmp_path, monkeypatch, caplog):
    from learnloop.followup_serve import publish

    lesson, check = _ready(tmp_path, monkeypatch)

    def broken(*args, **kwargs):
        raise RuntimeError("ZQSECRETFRAGMENT a sealed question's words")

    monkeypatch.setattr(publish, "register_parked", broken)
    caplog.set_level(logging.DEBUG)
    queue = serve_today(lesson, due_clock(check))
    assert isinstance(queue, list)
    logged = [record.getMessage() + str(record.exc_text or "") for record in caplog.records]
    assert not any("ZQSECRETFRAGMENT" in line for line in logged)
    assert any(check.item_id in record.getMessage() for record in caplog.records)


def test_the_file_step_takes_the_vault_lock_before_its_transaction_and_writes_inside_it(tmp_path, monkeypatch):
    """The codebase's order is vault lock, then database: a publisher holding ``BEGIN IMMEDIATE`` while it waits for
    the vault lock deadlocks against a proposal acceptance holding the lock while it writes SQLite. And the file is
    written inside the transaction, so no other writer records anything (an exposure) between its recheck and the
    write."""

    import sqlite3

    from learnloop.followup_serve import publish
    from learnloop.vault_lock import read_lock_holder

    lesson, check = _ready(tmp_path, monkeypatch)
    repository = lesson.repository
    real_atomic = repository.atomic
    held_at_entry: list[bool] = []

    def atomic():
        held_at_entry.append(read_lock_holder(lesson.paths.root) is not None)
        return real_atomic()

    real_write = publish.write_parked_file
    while_writing: list[str] = []

    def write(*args, **kwargs):
        other = sqlite3.connect(repository.sqlite_path, timeout=0)
        try:
            other.execute("BEGIN IMMEDIATE")
            other.rollback()
            while_writing.append("another writer got in")
        except sqlite3.OperationalError:
            while_writing.append("locked")
        finally:
            other.close()
        while_writing.append("vault lock held" if read_lock_holder(lesson.paths.root) is not None else "no vault lock")
        return real_write(*args, **kwargs)

    monkeypatch.setattr(repository, "atomic", atomic)
    monkeypatch.setattr(publish, "write_parked_file", write)
    assert _publish_due(lesson, due_clock(check)) == [check.item_id]
    assert while_writing == ["locked", "vault lock held"]
    # The claim's transaction needs no vault lock; the file step's begins holding it.
    assert held_at_entry[-1] is True


def _break_learning_object(lesson: DelayedLesson, learning_object_id: str) -> tuple[object, bytes]:
    """Its file caught mid-write (an editor saving, a sync): the loader cannot read it and leaves the LO out."""

    path = next(lesson.paths.root.rglob(f"learning-objects/{learning_object_id}.yaml"))
    original = path.read_bytes()
    path.write_text("id: [unclosed\n")
    assert learning_object_id not in lesson.vault().learning_objects
    return path, original


def test_a_learning_object_unreadable_for_a_moment_is_retried_not_recorded_missing(tmp_path, monkeypatch):
    lesson, check = _ready(tmp_path, monkeypatch)
    path, original = _break_learning_object(lesson, "lo_eigen")
    due = due_clock(check)
    serve_today(lesson, due)
    after = lesson.check()
    assert LD.MISSING not in after.events and LD.SERVED not in after.events and is_sealed(lesson, check.item_id)
    path.write_bytes(original)
    serve_today(lesson, FrozenClock(due.now() + timedelta(hours=1)))
    assert LD.SERVED in lesson.check().events and check.item_id in lesson.vault().practice_items


def test_a_served_checks_administration_survives_a_moment_its_learning_object_is_unreadable(tmp_path, monkeypatch):
    from learnloop.followup_serve import publish

    lesson, check = _ready(tmp_path, monkeypatch)
    due = due_clock(check)

    def crash(*args, **kwargs):
        raise OSError("disk full")

    with monkeypatch.context() as crashing:
        crashing.setattr(publish, "write_parked_file", crash)
        try:
            _publish_due(lesson, due)
        except OSError:
            pass
    assert LD.SERVED in lesson.check().events and check.item_id not in lesson.vault().practice_items
    path, original = _break_learning_object(lesson, "lo_eigen")
    serve_today(lesson, FrozenClock(due.now() + timedelta(minutes=5)))
    after = lesson.check()
    assert LD.MISSING not in after.events
    assert lesson.rows("SELECT COUNT(*) FROM generated_probe_burns WHERE practice_item_id = ? AND kind = 'retired'",
                       (check.item_id,)) == [(0,)]
    path.write_bytes(original)
    serve_today(lesson, FrozenClock(due.now() + timedelta(minutes=10)))
    assert check.item_id in lesson.vault().practice_items
