"""Deliverable judgments coalesce across independent repository connections."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from learnloop.db.repositories import Repository
from learnloop.source_retrieval import deliverable_path as DP
from learnloop.source_retrieval import deliverables as DL
from learnloop.vault.loader import load_vault
from tests.deliverable_fixtures import DeliverableFake, build_deliverable_vault, cover_all


@pytest.fixture
def scoped(tmp_path):
    paths, repository = build_deliverable_vault(tmp_path / "vault")
    cover_all(paths, repository, "lo_eigen")
    goal = DL.create_deliverable(load_vault(paths.root), repository, "eigenvalues for my midterm")["goal_id"]
    DL.resolve(load_vault(paths.root), repository, goal, client=DeliverableFake())
    DL.add_input(load_vault(paths.root), repository, goal, "depth", text="learn_to_use_it")
    return paths, repository, goal, load_vault(paths.root)


def test_two_connections_admit_one_paid_judgment(scoped):
    paths, repository, goal, vault = scoped
    entered, release = threading.Event(), threading.Event()

    class Blocking(DeliverableFake):
        def complete(self, request):
            if not entered.is_set():
                entered.set()
                assert release.wait(15)
            return super().complete(request)

    fake = Blocking()
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(DP.judge, vault, Repository.attach(paths.sqlite_path), goal, client=fake)
        try:
            assert entered.wait(15)
            second = DP.judge(vault, Repository.attach(paths.sqlite_path), goal, client=fake)
            assert second.reason == "coalesced"
            assert fake.calls == 0  # the first is still at the provider boundary
        finally:
            release.set()
        assert first.result(timeout=15).status == "ready"
    assert fake.calls == 1
    assert DP.judge(vault, Repository.attach(paths.sqlite_path), goal, client=fake).status == "fresh"
    assert fake.calls == 1


def test_failed_judgment_releases_work_for_retry(scoped):
    paths, repository, goal, vault = scoped
    failed = DP.judge(vault, repository, goal, client=DeliverableFake(fail=RuntimeError("transient")))
    assert failed.status == "unavailable"
    retry = DeliverableFake()
    assert DP.judge(vault, Repository.attach(paths.sqlite_path), goal, client=retry).status == "ready"
    assert retry.calls == 1


def test_cancelled_judgment_releases_work_for_retry(scoped):
    paths, repository, goal, vault = scoped

    class Cancelled(BaseException):
        pass

    with pytest.raises(Cancelled):
        DP.judge(vault, repository, goal, client=DeliverableFake(fail=Cancelled()))
    assert DP.judge(vault, Repository.attach(paths.sqlite_path), goal, client=DeliverableFake()).status == "ready"


def test_expired_worker_cannot_publish(scoped):
    paths, repository, goal, vault = scoped

    class Expired(DeliverableFake):
        def complete(self, request):
            result = super().complete(request)
            with repository.atomic():
                repository.connection().execute(
                    "UPDATE judgment_work_claims SET lease_expires_at = '2000-01-01T00:00:00Z' "
                    "WHERE task = 'deliverable_path_judge'")
            return result

    assert DP.judge(vault, repository, goal, client=Expired()).reason == "claim_lost"
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM deliverable_path_sections").fetchone()[0] == 0
    assert DP.judge(vault, Repository.attach(paths.sqlite_path), goal, client=DeliverableFake()).status == "ready"


def test_automatic_failure_keeps_the_existing_local_day_retry_policy(tmp_path, monkeypatch):
    from learnloop_sidecar.handlers.deliverables import refresh_for_plan
    from tests.curriculum_c1_plan_follows_path_helpers import _c1
    from tests.deliverable_fixtures import PlanDeliverableFake
    from tests.reading_path_fixtures import context

    c1 = _c1(tmp_path, monkeypatch, due_at="2026-12-20")
    c1.clock.advance(days=1)
    fake = PlanDeliverableFake(fail=RuntimeError("transient"))
    ctx = context(c1.paths.root, deliverable_path_client=fake, deliverable_inline=True)
    refresh_for_plan(ctx, c1.vault, c1.repository)
    calls_after_failure = fake.calls
    assert calls_after_failure > 0
    refresh_for_plan(ctx, c1.vault, c1.repository)
    assert fake.calls == calls_after_failure
    # A new context still starts a new automatic attempt; the day mark is intentionally local.
    retry = PlanDeliverableFake()
    restarted = context(c1.paths.root, deliverable_path_client=retry, deliverable_inline=True)
    refresh_for_plan(restarted, c1.vault, c1.repository)
    assert retry.calls == 1
