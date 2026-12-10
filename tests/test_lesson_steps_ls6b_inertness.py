"""Submission records are inert: the same journeys, run with capture as it lands and with capture and the evidence
order stubbed out, return the same results and errors and leave every table that existed before the record tables
equal row for row, authoritative ids included (a seeded id stream and a frozen clock, never a normalization); a
capture that fails, finds the process stale or meets a busy database changes nothing either. Fakes only."""

from __future__ import annotations

import sqlite3

import pytest

from learnloop.attempts import evidence_capture
from learnloop.db import writer_fence
from learnloop.ids import new_ulid
from tests.lesson_steps_ls6b_helpers import (
    JOURNEYS,
    applications,
    basic,
    deterministic,
    due_cold_task,
    live_submit,
    first_difference,
    pre_record_tables,
    records,
    stub_capture,
)


def _run(tmp_path, name, *, stubbed, monkeypatch):
    with monkeypatch.context() as patch:
        deterministic(patch)
        if stubbed:
            stub_capture(patch)
        directory = tmp_path / ("stubbed" if stubbed else "landed")
        directory.mkdir(parents=True)
        outcome = JOURNEYS[name](directory)
        following = new_ulid()  # the next authoritative id after the journey
    database = directory / "vault" / "state.sqlite"
    return outcome, following, pre_record_tables(database), database


@pytest.mark.parametrize("name", sorted(JOURNEYS))
def test_a_journey_leaves_every_existing_table_and_result_as_the_stub_does(tmp_path, monkeypatch, name):
    # Once first, thrown away: a process builds its vault templates and fresh schemas lazily, on first use, and that
    # build draws ids; neither compared arm may pay for it.
    _run(tmp_path / "warm", name, stubbed=True, monkeypatch=monkeypatch)
    landed = _run(tmp_path, name, stubbed=False, monkeypatch=monkeypatch)
    stubbed = _run(tmp_path, name, stubbed=True, monkeypatch=monkeypatch)
    assert landed[0] == stubbed[0], "a returned result or error differs"
    assert landed[1] == stubbed[1], "capture moved the next authoritative id"
    assert first_difference(landed[2], stubbed[2]) is None
    assert set(landed[2]) == set(stubbed[2])
    # The landed arm did capture (so the comparison is not of two stubs).
    from learnloop.db.repositories import Repository

    assert records(Repository(landed[3])), f"{name} captured no record"


def _cold(tmp_path):
    env = basic(tmp_path)
    due_cold_task(env)
    return env


def _draft(**overrides):
    from learnloop.attempts.attempts import AttemptDraft

    return AttemptDraft(**{"practice_item_id": "pi_svd_define_001", "learner_answer_md": "U Sigma V transpose",
                           "submission_id": "sub_fault", "entry_surface": "desktop_practice", **overrides})


def _faulted_and_clean(tmp_path, monkeypatch, fault):
    """The cold journey with ``fault`` applied to the landed code, and stubbed out: (result, tables) of each."""

    results = []
    for arm in ("warm", "faulted", "stubbed"):
        with monkeypatch.context() as patch:
            deterministic(patch)
            (fault if arm == "faulted" else stub_capture)(patch)
            env = _cold(tmp_path / arm)
            try:
                outcome = "ok:" + repr(live_submit(env, _draft()))
            except Exception as error:  # noqa: BLE001 - compared between the arms
                outcome = f"error:{type(error).__name__}"
            results.append((outcome, pre_record_tables(env.paths.sqlite_path), env))
    return results[1:]  # the first run only built what a process builds once


def _raising(*_args, **_kwargs):
    raise sqlite3.IntegrityError("injected")


@pytest.mark.parametrize("where", ["record", "help", "link", "build", "measure"])
def test_a_shadow_write_that_fails_changes_neither_the_answer_nor_any_existing_table(tmp_path, monkeypatch, where):
    from learnloop.db.stores import evidence_submissions as store
    from learnloop.db.stores import help_assists

    def fault(patch):
        if where == "record":
            patch.setattr(store, "insert_record", _raising)
        elif where == "help":
            # The record's insert goes through; its help rows fail: the whole unit rolls back, the record with them.
            original = store.insert_record

            def insert_record(connection, record, help_rows):
                original(connection, record, ())
                connection.execute(f"INSERT INTO {store.HELP} VALUES ('es_missing', 'help_assist', 'x', 'hint')")

            patch.setattr(store, "insert_record", insert_record)
        elif where == "link":
            patch.setattr(store, "insert_application", _raising)
        elif where == "build":
            patch.setattr(evidence_capture, "_item_reference_hash", _raising)
        else:
            patch.setattr(help_assists, "fold_row_levels", _raising)
            patch.setattr(evidence_capture, "_door_measurement", lambda *a, **k: _raising)

    (faulted, faulted_tables, env), (clean, clean_tables, _env) = _faulted_and_clean(tmp_path, monkeypatch, fault)
    assert faulted == clean and faulted.startswith("ok:")
    assert first_difference(faulted_tables, clean_tables) is None
    if where in {"record", "help", "build", "measure"}:
        assert records(env.repository) == [] and applications(env.repository) == []
    else:  # the record stands; only its link was skipped, so the attempt is read legacy
        assert len(records(env.repository)) == 1 and applications(env.repository) == []


def test_a_stale_process_skips_its_shadow_writes_and_raises_no_refusal_of_its_own(tmp_path, monkeypatch):
    def fault(patch):
        patch.setattr(writer_fence, "would_refuse", lambda _connection: True)

    (faulted, faulted_tables, env), (clean, clean_tables, _env) = _faulted_and_clean(tmp_path, monkeypatch, fault)
    assert faulted == clean and faulted_tables == clean_tables
    assert records(env.repository) == [] and applications(env.repository) == []
    assert writer_fence.refusals(env.paths.sqlite_path) == 0


def test_a_busy_database_skips_the_capture_and_the_answer_goes_on(tmp_path, monkeypatch):
    def fault(patch):
        original = evidence_capture._write

        def busy(repository, source, build, *, clock):
            if source == "practice_door":
                return original(_Busy(repository), source, build, clock=clock)
            return original(repository, source, build, clock=clock)

        patch.setattr(evidence_capture, "_write", busy)

    (faulted, faulted_tables, env), (clean, clean_tables, _env) = _faulted_and_clean(tmp_path, monkeypatch, fault)
    assert faulted == clean and faulted_tables == clean_tables
    assert records(env.repository) == []


class _Busy:
    """A repository whose next transaction cannot get the writer lock (as after the busy timeout)."""

    def __init__(self, repository):
        self._repository = repository

    def atomic(self):
        raise sqlite3.OperationalError("database is locked")

    def __getattr__(self, name):
        return getattr(self._repository, name)


def test_an_outer_rollback_takes_the_shadow_writes_with_it(tmp_path):
    from learnloop.diagnosis.causal_attribution import record_eliciting_response
    from tests.lesson_steps_ls6a_helpers import eliciting_attempt

    env = basic(tmp_path)
    eliciting_attempt(env.repository, "att_rollback")
    original = env.repository.insert_causal_attribution_report

    class Abort(Exception):
        pass

    def insert_then_abort(**kwargs):
        original(**kwargs)

    env.repository.insert_causal_attribution_report = insert_then_abort
    import learnloop.attempts.evidence_capture as capture_module

    real = capture_module.at_eliciting_response

    def capture_then_abort(*args, **kwargs):
        real(*args, **kwargs)
        assert len(records(env.repository)) == 1  # inside the report's transaction, the record is there
        raise Abort

    capture_module.at_eliciting_response = capture_then_abort
    try:
        with pytest.raises(Abort):
            record_eliciting_response(env.vault, env.repository, attempt_id="att_rollback", suggestion_index=0,
                                      response_md="Because the order matters.")
    finally:
        capture_module.at_eliciting_response = real
    assert records(env.repository) == [] and applications(env.repository) == []


def _differs(tmp_path, monkeypatch, mutation):
    """Whether the differential comparison of the cold journey tells the landed code, with ``mutation`` applied,
    from the stub."""

    _run(tmp_path / "warm", "cold_answered", stubbed=True, monkeypatch=monkeypatch)
    with monkeypatch.context() as patch:
        mutation(patch)
        landed = _run(tmp_path / "mutated", "cold_answered", stubbed=False, monkeypatch=patch)
    stubbed = _run(tmp_path / "clean", "cold_answered", stubbed=True, monkeypatch=monkeypatch)
    return landed[0] != stubbed[0] or landed[1] != stubbed[1] or first_difference(landed[2], stubbed[2]) is not None


def test_the_proof_detects_a_capture_that_draws_an_authoritative_id(tmp_path, monkeypatch):
    def mutation(patch):
        patch.setattr(evidence_capture, "_unkeyed", lambda: f"unkeyed:{new_ulid()}")
        original = evidence_capture._write

        def drawing(repository, source, build, *, clock):
            new_ulid()
            return original(repository, source, build, clock=clock)

        patch.setattr(evidence_capture, "_write", drawing)

    assert _differs(tmp_path, monkeypatch, mutation)


def test_the_proof_detects_a_capture_that_writes_an_existing_table(tmp_path, monkeypatch):
    def mutation(patch):
        original = evidence_capture._practice_help

        def writing(draft):
            read = original(draft)

            def help_and_write(connection):
                connection.execute("INSERT INTO reveal_events(id, practice_item_id, source_kind, amount, created_at) "
                                   "VALUES ('rev_injected', ?, 'tutor_answer', 0.1, '2026-12-10T09:00:00Z')",
                                   (draft.practice_item_id,))
                return read(connection)

            return help_and_write

        patch.setattr(evidence_capture, "_practice_help", writing)

    assert _differs(tmp_path, monkeypatch, mutation)


def test_the_proof_detects_a_decision_that_branches_on_the_record(tmp_path, monkeypatch):
    from dataclasses import replace

    def mutation(patch):
        original = evidence_capture.at_practice_door

        def priming(vault, repository, draft, **kwargs):
            captured = original(vault, repository, draft, **kwargs)
            return replace(captured, primed=True) if captured.evidence_submission_id else captured

        patch.setattr(evidence_capture, "at_practice_door", priming)

    assert _differs(tmp_path, monkeypatch, mutation)
