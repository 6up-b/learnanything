"""Shared by the lesson-reply tests: a basic vault, a lesson written straight to its ledger (with or without the
capability that makes its screen record intervals), its turns, the screen's intervals and lesson reveal rows at chosen
instants. Nothing here calls a model."""

from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any

from learnloop.attempts.delayed_check_exposure import ANSWER_SHOWN_SINCE, RETAUGHT_SINCE
from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.db.stores import lessons as store
from learnloop.vault.loader import load_vault

from tests.helpers import NOW, create_basic_vault

ITEM = "pi_svd_define_001"
SIBLING = "pi_svd_define_002"
LO = "lo_svd_definition"
TAG = "mvp-0.86"


def at(seconds: float) -> FrozenClock:
    """A frozen clock ``seconds`` after the tests' base instant."""

    return FrozenClock(NOW + timedelta(seconds=seconds))


def iso(seconds: float) -> str:
    """The ledger's whole-second form of an instant ``seconds`` after the base."""

    return (NOW + timedelta(seconds=seconds)).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ms(seconds: float) -> str:
    """The intervals' millisecond form of an instant ``seconds`` after the base."""

    moment: datetime = NOW + timedelta(seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def basic(tmp_path: Any, *, sibling: bool = False) -> SimpleNamespace:
    from tests.helpers import add_followup_item

    paths = create_basic_vault(tmp_path / "vault")
    if sibling:
        add_followup_item(paths.root, SIBLING)
    return SimpleNamespace(paths=paths, vault=load_vault(paths.root), repository=Repository(paths.sqlite_path))


def lesson(repository: Any, lesson_id: str, *, los: tuple[str, ...] = (LO,), episodes: bool | None = True,
           saved: bool = True, closed_at: str | None = None) -> str:
    """A lesson row. ``saved``: its capabilities are saved on it (``episodes`` among them when true); otherwise it is an
    older lesson whose capabilities are read from its accepted teacher turn (:func:`turn` with ``episodes``)."""

    goal: dict[str, Any] = {}
    if saved:
        goal["capabilities"] = ["episodes"] if episodes else []
    with repository.atomic():
        connection = repository.connection()
        store.insert_lesson(connection, {
            "id": lesson_id, "driver": "desktop", "origin": "learner_pick", "entry": "learning_object",
            "goal_text": "the singular value decomposition", "goal": goal, "learning_object_ids": list(los),
            "doctrine_version": "d", "brief_version": "b", "algorithm_version": TAG, "opened_at": iso(-3600)})
        if closed_at is not None:
            store.close_lesson(connection, lesson_id, reason="goal_reached", closed_at=closed_at)
    return lesson_id


def turn(repository: Any, lesson_id: str, action: str, seconds: float, *, validation: str = "ok",
         actor: str = "teacher", payload: Any = None) -> None:
    with repository.atomic():
        store.append_turn(repository.connection(), lesson_id=lesson_id, actor=actor, action=action,
                          validation=validation, refs=None, payload=payload, created_at=iso(seconds))


def interval(repository: Any, lesson_id: str, start: float, end: float, *, foreground: bool = True,
             session: str = "screen_1", seq: int | None = None) -> None:
    with repository.atomic():
        connection = repository.connection()
        if seq is None:
            seq = int(connection.execute(
                "SELECT COALESCE(MAX(seq), 0) + 1 FROM lesson_activity_intervals WHERE lesson_id = ? "
                "AND screen_session = ?", (lesson_id, session)).fetchone()[0])
        store.insert_interval(connection, {
            "lesson_id": lesson_id, "screen_session": session, "seq": seq, "started_at": ms(start), "ended_at": ms(end),
            "seconds": end - start, "foreground": foreground, "occurred_at": ms(end), "received_at": ms(end),
            "receipt_version": "lesson_activity_interval_v1"})


def reveal(repository: Any, seconds: float, *, lesson_id: str | None = None, basis: str | None = None,
           item: str = ITEM, amount: float = 1.0, source_kind: str = "tutor_answer") -> str:
    """A reveal row on ``item`` stamped ``seconds`` after the base: a lesson's display when ``lesson_id`` is given."""

    return repository.insert_reveal_event(
        {"practice_item_id": item, "learning_object_id": LO, "source_kind": source_kind, "amount": amount,
         "basis": f"lesson:{lesson_id}" if lesson_id is not None else (basis or "tutor_answer")},
        clock=at(seconds))


def ready_check(repository: Any, lesson_id: str, *, item: str, seconds: float) -> None:
    """A generated delayed check of ``lesson_id`` ready on ``item``, committed at ``seconds``."""

    with repository.atomic():
        store.insert_delayed_event(repository.connection(), {
            "lesson_id": lesson_id, "node_id": "n1", "purpose": "retention", "learning_object_id": LO,
            "event": "ready", "source": "generated", "item_id": item, "commitment_id": "c1",
            "generation_job_id": None, "due": iso(seconds), "reason": None, "detail": {},
            "algorithm_version": TAG, "created_at": iso(seconds)})


def exposed_event(repository: Any, lesson_id: str, *, item: str, seconds: float) -> None:
    with repository.atomic():
        store.insert_delayed_event(repository.connection(), {
            "lesson_id": lesson_id, "node_id": "n1", "purpose": "retention", "learning_object_id": LO,
            "event": "exposed", "source": "generated", "item_id": item, "commitment_id": "c1",
            "generation_job_id": None, "due": iso(seconds), "reason": "answer_shown_since",
            "detail": {"at": "worker"}, "algorithm_version": TAG, "created_at": iso(seconds)})


def reading_fixtures(tmp_path: Any) -> list[tuple[SimpleNamespace, str | None, tuple[str, ...]]]:
    """Each a vault, the reason the rule should give and the branches that should hold: nothing, a row on the item, a
    topic sum, a topic sum under the threshold, the committing lesson's topic display, after the close, re-teaching."""

    def fresh(name):
        env = basic(tmp_path / name)
        lesson(env.repository, "les_c")
        ready_check(env.repository, "les_c", item=ITEM, seconds=0)
        return env

    cases = []
    env = fresh("nothing")
    cases.append((env, None, ()))
    env = fresh("own_item")
    reveal(env.repository, 10, item=ITEM, amount=0.01)
    cases.append((env, ANSWER_SHOWN_SINCE, ("own_item",)))
    env = fresh("topic")
    reveal(env.repository, 10, item=SIBLING, amount=0.2)
    reveal(env.repository, 11, item=SIBLING, amount=0.2)
    cases.append((env, ANSWER_SHOWN_SINCE, ("topic",)))
    env = fresh("topic_small")
    reveal(env.repository, 10, item=SIBLING, amount=0.2)
    cases.append((env, None, ()))
    env = fresh("committing_topic")
    reveal(env.repository, 10, lesson_id="les_c", item=SIBLING, amount=0.9)
    cases.append((env, None, ()))
    env = basic(tmp_path / "after_close")
    lesson(env.repository, "les_c", closed_at=iso(5))
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, item=SIBLING, amount=0.1)
    cases.append((env, ANSWER_SHOWN_SINCE, ("after_close",)))
    env = fresh("retaught")
    lesson(env.repository, "les_other")
    with env.repository.atomic():
        store.insert_check(env.repository.connection(), {
            "id": "lc_other", "lesson_id": "les_other", "node_id": "n1", "check_ref": "c1", "learning_object_id": LO,
            "minted_item_id": "pi_minted", "status": "withdrawn", "created_at": iso(10)})
    cases.append((env, RETAUGHT_SINCE, ("retaught",)))
    return cases


__all__ = ["ITEM", "LO", "SIBLING", "TAG", "at", "basic", "exposed_event", "interval", "iso", "lesson", "ms",
           "reading_fixtures", "ready_check", "reveal", "turn"]
