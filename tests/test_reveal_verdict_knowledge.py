"""What a decision knew of the reveal verdicts, and the work around the judgment.

Knowledge is ordered by the verdicts' sequence and recorded with the attempt (its watermark), never by a clock; a
read as of an attempt applies only the verdicts it recorded knowing. Below the tag the verdicts' table is never read.
The judgment reads the input recorded when the reply was shown; one execution owns a display at a time; every request
is admitted under the shared daily envelope. Every Decider here is the in-process double.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import timedelta

import pytest

from learnloop import serve_eligibility as se
from learnloop.attempts import reveal_verdict_job as RV
from learnloop.clock import FrozenClock, utc_now_iso
from learnloop.db.connection import connect

from tests.helpers import NOW, set_algorithm_version
from tests.reveal_verdict_fakes import (
    ITEM,
    LO,
    SVD_ITEM,
    SVD_VOCABULARY,
    RevealDecider,
    Verdict,
    ask,
    envelope,
    at,
    judge,
    reveal_vault,
    submit,
)

PARAPHRASE = "Count the aces, then divide that count by how many cards there are in total."


def _watermark(repository, attempt_id):
    from learnloop.db.stores.reveal_verdicts import watermark_of

    with repository.connection() as connection:
        return watermark_of(connection, "attempt", attempt_id)


# -- knowledge by sequence -----------------------------------------------------------------------------------------------


def test_a_verdict_stored_in_the_submits_second_but_after_it_is_not_what_the_attempt_knew(tmp_path):
    from learnloop.attempts.reveal_ledger import production_admissibility

    _paths, vault, repository = reveal_vault(tmp_path)
    earlier = ask(vault, repository, SVD_VOCABULARY, minutes=0, item=SVD_ITEM)
    judge(vault, repository, earlier, RevealDecider(Verdict()), minutes=0.5)  # watermark 1 exists before the submit
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    attempt, debug = submit(vault, repository, minutes=2)
    stored = judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=2)  # the same second
    assert stored["known_at"] == attempt["created_at"]
    assert attempt["primed"] == 0 and _watermark(repository, attempt["id"]) == stored["seq"] - 1
    # Read again as of the attempt (an independence read, a check-once), it still did not know the verdict.
    assert production_admissibility(repository, practice_item_id=ITEM, learning_object_id=LO,
                                    produced_at=attempt["created_at"], production_id=attempt["id"]).admissible
    decision = se.check_once_at_attempt(repository, practice_item_id=ITEM, learning_object_id=LO,
                                        attempt_id=attempt["id"], attempt_at=attempt["created_at"],
                                        check_created_at=utc_now_iso(at(0)))
    assert decision.verdict == se.SERVE
    # A live read now knows it.
    assert se.read_answer_shown(repository, practice_item_id=ITEM).reaches(se.AUTO_PRIME_REVEAL_THRESHOLD)


def test_a_verdict_stored_in_the_submits_second_before_it_decides_the_attempt(tmp_path):
    from learnloop.attempts.reveal_ledger import production_admissibility

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    stored = judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=2)
    attempt, debug = submit(vault, repository, minutes=2)  # the same second, after the verdict
    assert stored["known_at"] == attempt["created_at"]
    assert attempt["primed"] == 1 and debug["reveal_watermark"] == stored["seq"]
    assert _watermark(repository, attempt["id"]) == stored["seq"]
    assert not production_admissibility(repository, practice_item_id=ITEM, learning_object_id=LO,
                                        produced_at=attempt["created_at"], production_id=attempt["id"]).admissible


def test_a_historical_independence_read_never_uses_a_later_verdict(tmp_path):
    """A zero-count paraphrase precedes an unprimed answer; its revealing verdict arrives afterwards. The answer's
    independence, read later as of itself (field memory, placement), stays as it was decided."""

    from learnloop.attempts.reveal_ledger import production_admissibility

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    attempt, _debug = submit(vault, repository, minutes=2)
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=3)
    verdict = production_admissibility(repository, practice_item_id=ITEM, learning_object_id=LO,
                                       produced_at=attempt["created_at"], production_id=attempt["id"], strict=True,
                                       read_at=utc_now_iso(at(60)))
    assert verdict.admissible


def test_the_lesson_weight_read_applies_what_each_attempt_knew(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    shown = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)
    judge(vault, repository, shown, RevealDecider(Verdict()), minutes=2)  # known before the answer, in its second
    attempt, _debug = submit(vault, repository, minutes=2, item=SVD_ITEM, answer="U Sigma V transpose")
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        from learnloop.db.stores.reveal_verdicts import connection_knowledge

        clause = se.shown_before_sql(alias="r", item="a.practice_item_id", before="a.created_at", attempt="a.id",
                                     knowledge=connection_knowledge(connection))
        revealed = connection.execute(f"SELECT {clause} FROM practice_attempts a WHERE a.id = ?",
                                      (attempt["id"],)).fetchone()[0]
        ledger_only = se.shown_before_sql(alias="r", item="a.practice_item_id", before="a.created_at",
                                          attempt="a.id", knowledge=se.NO_VERDICTS)
        counted = connection.execute(f"SELECT {ledger_only} FROM practice_attempts a WHERE a.id = ?",
                                     (attempt["id"],)).fetchone()[0]
    assert revealed == 0 and counted == 1


def test_the_sweep_counts_a_window_closed_by_an_attempt_in_the_displays_second(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    ask(vault, repository, PARAPHRASE, minutes=1)
    submit(vault, repository, minutes=1)
    assert RV.open_displays(vault, repository) == []


# -- below the tag -------------------------------------------------------------------------------------------------------


class _Recording:
    """A connection that records every statement and its parameters, so a test can say which tables a read named."""

    def __init__(self, connection):
        self.connection, self.seen = connection, []

    def execute(self, sql, parameters=()):
        self.seen.append(f"{sql} {tuple(parameters)!r}")
        return self.connection.execute(sql, parameters)


def _assert_collector_names_no_verdicts(connection, version):
    """The intervention outcomes' collector below the tag: with the vault's knowledge, and with the connection's own,
    it never looks for or reads the verdicts or the watermarks."""

    from learnloop.db.stores.reveal_verdicts import knowledge_for
    from learnloop.substrate.intervention_outcomes import exposure_evidence

    recording = _Recording(connection)
    for evidence in (exposure_evidence(recording, knowledge=knowledge_for(version)), exposure_evidence(recording)):
        assert "reveal_verdicts" not in evidence and evidence["watermarks"] == {}
    assert recording.seen and not [sql for sql in recording.seen
                                   if "reveal_verdicts" in sql or "reveal_watermarks" in sql]


def test_below_the_tag_no_reader_reads_verdicts_on_a_migrated_copy(tmp_path):
    from learnloop.attempts.reveal_ledger import production_admissibility
    from learnloop.db.stores.reveal_verdicts import connection_knowledge
    from learnloop.vault.loader import load_vault

    paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=2)
    set_algorithm_version(paths, "mvp-0.85")  # a predecessor analysis over the migrated copy
    old = load_vault(paths.root)
    from learnloop.db.repositories import Repository

    old_repository = Repository(paths.sqlite_path)
    assert se.repository_knowledge(old_repository) == se.NO_VERDICTS
    assert not se.read_answer_shown(old_repository, practice_item_id=ITEM).any_shown
    assert production_admissibility(old_repository, practice_item_id=ITEM, learning_object_id=LO,
                                    produced_at=utc_now_iso(at(3))).admissible
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        assert connection_knowledge(connection) == se.NO_VERDICTS
        assert se.items_shown(connection, knowledge=connection_knowledge(connection)) == set()
        _assert_collector_names_no_verdicts(connection, old.config.algorithms.algorithm_version)
    assert old.config.algorithms.algorithm_version == "mvp-0.85"


def test_below_the_tag_an_unmigrated_read_only_database_reads_as_before(tmp_path):
    """A read-only mvp-0.85 database without migration 281: the lesson-weight read, the twin and the repository read
    never name the verdicts' tables."""

    from learnloop.db.repositories import Repository
    from learnloop.db.stores.reveal_verdicts import connection_knowledge

    paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    submit(vault, repository, minutes=1)
    with sqlite3.connect(paths.sqlite_path) as raw:
        for table in ("reveal_verdicts", "reveal_judgment_inputs", "reveal_watermarks"):
            raw.execute(f"DROP TABLE {table}")
        raw.execute("DELETE FROM schema_migrations WHERE version = 281")
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        known = connection_knowledge(connection)
        assert known == se.NO_VERDICTS
        clause = se.shown_before_sql(alias="r", item="a.practice_item_id", before="a.created_at", attempt="a.id",
                                     knowledge=known)
        connection.execute(f"SELECT {clause} FROM practice_attempts a").fetchall()
        assert se.items_shown(connection, knowledge=known, cutoff=se.AUTO_PRIME_REVEAL_THRESHOLD) == set()
        _assert_collector_names_no_verdicts(connection, vault.config.algorithms.algorithm_version)
    reader = Repository(paths.sqlite_path, read_only=True) if "read_only" in Repository.__init__.__code__.co_varnames \
        else repository
    assert not se.read_answer_shown(reader, practice_item_id=ITEM).any_shown


# -- the input, the owner, the spend -------------------------------------------------------------------------------------


def test_the_job_and_the_sweep_judge_the_same_recorded_input(tmp_path):
    from learnloop.db.stores.reveal_verdicts import input_for

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1, draft="I counted two aces")
    with repository.connection() as connection:
        recorded = input_for(connection, display_kind="tutor_answer", display_id=event, practice_item_id=ITEM)
    assert recorded["input"]["prior_work"] == ["How do I start?", "I counted two aces"]
    decider = RevealDecider(Verdict(gave_away=True))
    assert RV.sweep(vault, repository, envelope=envelope(vault, repository), client_factory=lambda: decider, owner="w", clock=at(2)) == 1
    assert decider.calls[0]["state"]["learner_prior_work"] == ["How do I start?", "I counted two aces"]


def test_a_display_without_a_recorded_input_is_never_judged_on_less(tmp_path):
    paths, vault, repository = reveal_vault(tmp_path, version="mvp-0.85")
    event = ask(vault, repository, PARAPHRASE, minutes=1)  # shown before the upgrade: no input recorded
    set_algorithm_version(paths, "mvp-0.86")
    from learnloop.vault.loader import load_vault

    vault = load_vault(paths.root)
    decider = RevealDecider(Verdict(gave_away=True))
    assert RV.open_displays(vault, repository) == [event]
    RV.sweep(vault, repository, envelope=envelope(vault, repository), client_factory=lambda: decider, owner="w", clock=at(2))
    with repository.connection() as connection:
        status = connection.execute("SELECT status, shows_any FROM reveal_verdicts WHERE display_id = ?",
                                    (event,)).fetchone()
    assert tuple(status) == (RV.NO_INPUT, 0) and decider.calls == []


def test_an_overlapping_sweep_never_pays_twice_for_one_display(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    ask(vault, repository, PARAPHRASE, minutes=1)
    calls: list[int] = []

    class Overlapping(RevealDecider):
        def decide(self, state, questions, **kwargs):
            calls.append(1)
            if len(calls) == 1:  # a reload's sweep starts while this request is in flight
                RV.sweep(vault, repository, envelope=envelope(vault, repository), client_factory=lambda: self, owner="sidecar:same", clock=at(2))
            return super().decide(state, questions, **kwargs)

    decider = Overlapping(Verdict(gave_away=True))
    assert RV.sweep(vault, repository, envelope=envelope(vault, repository), client_factory=lambda: decider, owner="sidecar:same", clock=at(2)) == 1
    assert len(calls) == 1


def test_a_reload_during_a_sweep_starts_no_second_sweep(tmp_path, monkeypatch):
    import threading

    from learnloop_sidecar import reveal_judgments
    from learnloop_sidecar.context import SidecarContext

    paths, vault, repository = reveal_vault(tmp_path)
    ask(vault, repository, PARAPHRASE, minutes=1)
    release, entered = threading.Event(), threading.Event()
    calls: list[int] = []

    class Slow(RevealDecider):
        def decide(self, state, questions, **kwargs):
            calls.append(1)
            entered.set()
            release.wait(10)
            return super().decide(state, questions, **kwargs)

    decider = Slow(Verdict(gave_away=True))
    first = SidecarContext()
    first.reveal_decider = lambda vault: decider
    first.load(paths.root)
    assert entered.wait(10)
    reveal_judgments.sweep_at_open(first)  # the vault opened again while its sweep waits on the Decider
    release.set()
    for thread in first.background_jobs.running:
        thread.join(10)
    assert len(calls) == 1
    first.close()


def test_the_sweep_stops_when_the_daily_envelope_refuses(tmp_path):
    from tests.ux_phase1_support import set_config

    paths, vault, repository = reveal_vault(tmp_path)
    first = ask(vault, repository, PARAPHRASE, minutes=1)
    second = ask(vault, repository, SVD_VOCABULARY, minutes=2, item=SVD_ITEM)
    set_config(paths.root, {("source_service", "max_daily_cost_usd"): 0.0})
    from learnloop.vault.loader import load_vault

    capped = load_vault(paths.root)
    decider = RevealDecider(Verdict(gave_away=True))
    assert RV.sweep(capped, repository, envelope=envelope(capped, repository), client_factory=lambda: decider, owner="w", clock=at(3)) == 0
    assert decider.calls == []
    assert set(RV.open_displays(capped, repository)) == {first, second}
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM reveal_verdicts").fetchone()[0] == 0


def _claims(repository):
    with repository.connection() as connection:
        return connection.execute("SELECT COUNT(*) FROM judgment_work_claims").fetchone()[0]


def test_a_deferral_after_a_paid_call_resumes_with_what_is_left_of_the_budget(tmp_path, monkeypatch):
    """The first response breaks the contract and the envelope refuses the re-ask: nothing is stored. Reopened, the
    judgment sends only the re-ask, never the first request again."""

    from learnloop import decider_judgments
    from learnloop.ai.spend import SpendLimitExceeded

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    real = decider_judgments.ask_decider
    asked: list[int] = []

    def refusing_the_re_ask(*args, **kwargs):
        asked.append(1)
        if len(asked) == 2:
            raise SpendLimitExceeded("the daily envelope is spent")
        return real(*args, **kwargs)

    monkeypatch.setattr(decider_judgments, "ask_decider", refusing_the_re_ask)
    broken = RevealDecider(Verdict(drop="gave_away_answer"))
    with pytest.raises(RV.SpendDeferred):
        judge(vault, repository, event, broken, minutes=2)
    assert len(broken.calls) == 1 and RV.open_displays(vault, repository) == [event]
    monkeypatch.setattr(decider_judgments, "ask_decider", real)
    resumed = RevealDecider(Verdict(gave_away=True))
    stored = judge(vault, repository, event, resumed, minutes=3)
    assert len(resumed.calls) == 1 and "correction" in resumed.calls[0]["state"]
    assert stored["status"] == "ok"


def test_a_display_whose_calls_were_all_made_is_never_asked_again(tmp_path):
    from learnloop.ai.errors import AIInterrupted
    from learnloop.attempts import reveal_judgment as RJ

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    for minute in (2, 3):  # two executions, each cut off after its request was sent
        with pytest.raises(AIInterrupted):
            judge(vault, repository, event, RevealDecider(error=AIInterrupted("closed")), minutes=minute)
    claims = _claims(repository)
    decider = RevealDecider(Verdict(gave_away=True))
    stored = judge(vault, repository, event, decider, minutes=4)
    assert decider.calls == [] and stored["status"] == RJ.BUDGET_SPENT and stored["shows_any"] == 0
    assert _claims(repository) == claims and RV.open_displays(vault, repository) == []
    # The count decides that display, as while it was pending.
    assert se.read_answer_shown(repository, practice_item_id=ITEM).verdict_ids == ()


def test_a_sweep_never_spends_the_budget_of_a_display_whose_last_request_is_in_flight(tmp_path, monkeypatch):
    """Worker A's first response breaks the contract and its re-ask is in flight (both calls' receipts written, its
    claim live) when another worker sweeps: the sweep stores nothing, and A's valid response is the verdict."""

    from tests import reveal_verdict_fakes

    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    worker_a = RevealDecider(Verdict(drop="gave_away_answer"), Verdict(gave_away=True))
    swept: list[int] = []
    usage = reveal_verdict_fakes.report_call_usage

    def in_flight(report):
        if len(worker_a.calls) == 2 and not swept:  # inside the re-ask: its receipt written, its response not back
            other = RevealDecider(Verdict(gave_away=True))
            swept.append(RV.sweep(vault, repository, envelope=envelope(vault, repository),
                                  client_factory=lambda: other, owner="sidecar:other", clock=at(2)))
            swept.append(len(other.calls))
        return usage(report)

    monkeypatch.setattr(reveal_verdict_fakes, "report_call_usage", in_flight)
    stored = judge(vault, repository, event, worker_a, minutes=2)
    assert swept == [0, 0] and len(worker_a.calls) == 2
    assert stored["status"] == "ok" and stored["gave_away_answer"] == 1


def _failing_start_receipts(monkeypatch, repository):
    """A receipt store whose start writes fail as a busy database past its timeout does; the rest are stored."""

    stored = repository.record_model_event

    def record(action, event, **kwargs):
        if action == "start":
            raise sqlite3.OperationalError("database is locked")
        return stored(action, event, **kwargs)

    monkeypatch.setattr(repository, "record_model_event", record)


def test_a_start_receipt_that_cannot_be_stored_sends_nothing_and_defers_the_display(tmp_path, monkeypatch):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    _failing_start_receipts(monkeypatch, repository)
    decider = RevealDecider(Verdict(gave_away=True))
    with pytest.raises(RV.SpendDeferred):
        judge(vault, repository, event, decider, minutes=2)
    assert decider.calls == []
    with repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM reveal_verdicts").fetchone()[0] == 0
    assert RV.open_displays(vault, repository) == [event]


def test_other_callers_still_send_when_a_receipt_cannot_be_stored(tmp_path, monkeypatch):
    """Receipts stay telemetry for every other Decider caller: a failed start write never stops its request."""

    from learnloop.ai.decisions import DecisionResult
    from learnloop.ai.execution import model_call
    from learnloop.decider_judgments import ROUTE, ask_decider

    _paths, vault, repository = reveal_vault(tmp_path)
    _failing_start_receipts(monkeypatch, repository)

    class Plain(RevealDecider):
        def decide(self, state, questions, *, purpose, timeout_seconds=None):
            with model_call(self, purpose=purpose, prompt="p"):
                self.calls.append({"state": state, "purpose": purpose})
                return DecisionResult(answers={}, model=self.model, input_tokens=3, output_tokens=0, cost=0.0,
                                      response_id="r", provider="Fake")

    client = Plain()
    result = ask_decider(client, config=vault.config, repository=repository, task="hint_choice", state={},
                         questions={}, owner_id="hint_1", route=ROUTE)
    assert result.model == client.model and len(client.calls) == 1


def test_a_replacing_insert_that_reuses_a_verdicts_sequence_is_refused(tmp_path):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    stored = judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=2)
    columns = [name for name in stored if name != "id"]
    values = {**stored, "display_id": "q_other"}
    with pytest.raises(sqlite3.DatabaseError, match="immutable"):
        with repository.atomic():
            connection = repository.connection()
            connection.execute("PRAGMA recursive_triggers = OFF")
            connection.execute(
                f"INSERT OR REPLACE INTO reveal_verdicts (id, {', '.join(columns)}) "
                f"VALUES ('rvd_other', {', '.join('?' for _ in columns)})", [values[name] for name in columns])
    with repository.connection() as connection:
        assert [tuple(row) for row in connection.execute("SELECT id, seq FROM reveal_verdicts")] == [
            (stored["id"], stored["seq"])]


# -- a delayed check's answer decides by its own watermark ---------------------------------------------------------------


def _ready_generated_check(repository, *, item: str, created_at: str) -> None:
    from learnloop.db.stores.lessons import insert_delayed_event

    version = "mvp-0.86"
    with repository.atomic():
        connection = repository.connection()
        connection.execute(
            "INSERT INTO lessons (id, driver, origin, entry, goal_text, goal_json, learning_object_ids_json, "
            "doctrine_version, brief_version, algorithm_version, opened_at) VALUES "
            "('lsn_dc', 'desktop', 'learner_pick', 'learning_object', 'g', '{}', ?, 'd', 'b', ?, ?)",
            (f'["{LO}"]', version, created_at))
        insert_delayed_event(connection, {
            "lesson_id": "lsn_dc", "node_id": "n1", "purpose": "retention", "learning_object_id": LO,
            "event": "ready", "source": "generated", "item_id": item, "commitment_id": "c1",
            "generation_job_id": None, "due": created_at, "reason": None, "detail": {},
            "algorithm_version": version, "created_at": created_at})


def test_a_verdict_arriving_while_a_delayed_check_answer_is_graded_does_not_prime_it(tmp_path):
    from types import SimpleNamespace

    from learnloop.attempts import delayed_check_exposure as DC
    from learnloop.attempts.attempts import AttemptDraft
    from learnloop.attempts.reveal_decisions import stamp_watermark

    _paths, vault, repository = reveal_vault(tmp_path)
    _ready_generated_check(repository, item=ITEM, created_at=utc_now_iso(at(0)))
    event = ask(vault, repository, PARAPHRASE, minutes=1)  # the count sees nothing
    draft = stamp_watermark(repository, AttemptDraft(practice_item_id=ITEM, learner_answer_md="two over thirteen",
                                                     attempt_type="independent_attempt"))
    stored = judge(vault, repository, event, RevealDecider(Verdict(gave_away=True)), minutes=2)  # while graded
    assert stored["seq"] == draft.reveal_watermark + 1
    assert DC.for_live_answer(vault, repository, SimpleNamespace(replace_existing=False, draft=draft),
                              clock=at(3)) is None
    # A serving door reads every verdict known now, and finds the check's topic shown.
    assert DC.answer_exposure(repository, ITEM, at=utc_now_iso(at(3)))["reason"] == DC.ANSWER_SHOWN_SINCE


# -- a rebuild keeps what decided each attempt ---------------------------------------------------------------------------


def _tables(path):
    skip = {"reveal_verdicts", "judgment_ledger", "judgment_work_claims", "model_call_receipts",
            "derived_state_rebuilds", "decision_records", "sqlite_sequence", "source_service_spend"}
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE '%_fts%' ORDER BY name")]
        return {name: sorted(map(repr, connection.execute(f'SELECT * FROM "{name}"').fetchall()))
                for name in names if name not in skip}


def test_a_rebuild_keeps_every_attempts_decision_facts_and_a_late_verdict_moves_no_table(tmp_path):
    from learnloop.substrate.replay import rebuild_derived_state

    paths, vault, repository = reveal_vault(tmp_path)
    kept_cold = ask(vault, repository, SVD_VOCABULARY, minutes=1, item=SVD_ITEM)
    judge(vault, repository, kept_cold, RevealDecider(Verdict()), minutes=2)  # a verdict keeps it unprimed
    cold, cold_debug = submit(vault, repository, minutes=3, item=SVD_ITEM, answer="U Sigma V transpose")
    late = ask(vault, repository, PARAPHRASE, minutes=4)
    attempt, _debug = submit(vault, repository, minutes=5)
    assert cold["primed"] == 0 and cold_debug["reveal_verdict_ids"] and cold_debug["reveal_primed_by"] is None
    rebuild_derived_state(vault, repository, clock=FrozenClock(NOW + timedelta(days=1)))
    assert repository.attempt_debug_payload(cold["id"]) == cold_debug
    before = _tables(paths.sqlite_path)
    judge(vault, repository, late, RevealDecider(Verdict(gave_away=True)), minutes=6)  # after its attempt
    rebuild_derived_state(vault, repository, clock=FrozenClock(NOW + timedelta(days=1)))
    after = _tables(paths.sqlite_path)
    assert [name for name in before if before[name] != after.get(name)] == []
    assert repository.fetch_practice_attempt(attempt["id"])["primed"] == 0


# -- intervention outcomes read the answer's knowledge ------------------------------------------------------------------


def _outcome(vault, repository, attempt, item):
    from learnloop.substrate.intervention_outcomes import exposure_evidence, outcome_for
    from tests.reveal_verdict_fakes import parse_iso as _parse_iso

    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        evidence = exposure_evidence(connection)
    created = _parse_iso(attempt["created_at"]) - timedelta(days=2)
    intervention = {"id": f"iv_{item}", "created_at": created.isoformat().replace("+00:00", "Z"),
                    "assets": {"practice_item_ids": [item]}, "targets": {"facets": ["recall"]}, "valuation": {},
                    "session_id": None}
    row = {**attempt, "facets": {"recall"}}
    return outcome_for(intervention, [row], vault, as_of=_parse_iso(attempt["created_at"]) + timedelta(days=1),
                       signals=[], evidence=evidence)["cold_outcome_state"]


SVD_PARAPHRASE = "Write it as three factors: two rotations around a stretch."


@pytest.mark.parametrize("reply, verdict, cold", [
    # On the answered item: the count reads a reveal, the verdict says nothing was shown.
    (SVD_VOCABULARY, Verdict(), True),
    # On a sibling item of the same topic (no priming of the answer): the count reads nothing, the verdict says the
    # help gave that sibling's answer away.
    (SVD_PARAPHRASE, Verdict(gave_away=True), False),
], ids=["count_yes_verdict_no", "count_no_verdict_yes"])
def test_intervention_outcomes_read_the_verdicts_the_answer_knew(tmp_path, reply, verdict, cold):
    _paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, reply, minutes=1, item=SVD_ITEM)
    judge(vault, repository, event, RevealDecider(verdict), minutes=2)
    item = SVD_ITEM if cold else ITEM
    attempt, _debug = submit(vault, repository, minutes=3, item=item,
                             answer="U Sigma V transpose" if item == SVD_ITEM else "two over thirteen")
    assert attempt["primed"] == 0
    state = _outcome(vault, repository, attempt, item)
    assert (state != "contaminated_or_assisted") is cold, state
