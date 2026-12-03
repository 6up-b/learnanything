"""Teacher TE6: what a generated delayed check's answer is evidence of (spec_teacher_v2 §7.2-§7.3).

The lesson weight reads a generated check's answer with a learned difficulty offset δ_gen (prior N(0, 0.5²), basis
simulation), learned from those answers against the mastery model's own prediction; a vault-item check and every vault
below the tag read exactly as before. The delivery reader pools generated checks apart from the vault picker's, and
the router's population sees a generated check once it is ready.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.clock import FrozenClock, parse_utc
from learnloop.daily_plan import check_delivery as CD
from learnloop.learner import lesson_weight as LW
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedLesson, force_arm, is_sealed, serve_today


def _ready(tmp_path, monkeypatch, arm="generated", **kwargs):
    force_arm(monkeypatch, arm)
    lesson = DelayedLesson(tmp_path, [plan_turn], **kwargs)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    return lesson, lesson.check()


def _answer(lesson, check, *, right: bool):
    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt, with_grade_forecast
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    at = FrozenClock(parse_utc(f"{check.due}T12:00:00Z"))
    serve_today(lesson, at)
    vault = lesson.vault()
    lesson.fake.full = right
    attempt_id = new_ulid()
    grade, run_id = grade_answer(vault, lesson.repository, lesson.fake, item=vault.practice_items[check.item_id],
                                 attempt_id=attempt_id, answer="(1, 0), by four")
    prepared = with_grade_forecast(vault, lesson.repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=check.item_id, learner_answer_md="(1, 0), by four",
                           attempt_type="independent_attempt", hints_used=0),
        attempt_id=attempt_id, grade=grade, grading_source="ai", grading_agent_run_id=run_id,
        grader_identity=vault_grading_calibration_identity()), clock=at)
    apply_attempt(vault, lesson.repository, prepared, clock=at)
    return attempt_id


@pytest.mark.parametrize("right", [True, False])
def test_a_generated_answer_moves_the_difficulty_offset_the_way_it_points(tmp_path, monkeypatch, right):
    lesson, check = _ready(tmp_path, monkeypatch)
    before = LW.replay_state(lesson.vault(), lesson.repository)
    assert before.source_offset_updates == 0 and before.source_offset_mean() == pytest.approx(0.0, abs=1e-9)
    attempt_id = _answer(lesson, check, right=right)
    after = LW.replay_state(lesson.vault(), lesson.repository)
    assert after.source_offset_updates == 1
    [trace] = after.source_offset_trace
    assert trace["attempt_id"] == attempt_id and trace["moved"] is True
    # A right answer says generated questions are easier than the LO's parameters say (δ below 0), a wrong one harder.
    assert (after.source_offset_mean() < 0) if right else (after.source_offset_mean() > 0)
    states, _trace, _calibration = LW._state_rows(after)
    assert LW.SOURCE_OFFSET_FAMILY in {row[0] for row in states}


#: Written only by a rebuild (``field.outcomes``: "Only ``rebuild_outcome_view`` writes"), never by a live answer.
REBUILD_ONLY = frozenset({"facet_outcome_observations"})


def _live_then_rebuilt(tmp_path, monkeypatch, arm: str):
    """A lesson's check answered live (``arm``: its question generated, or the vault's), then a full rebuild: the
    derived tables the rebuild rewrote, the raw ledger and receipt rows before and after, and the lesson."""

    from learnloop.db.table_roles import TableRole, tables_for_role
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state

    lesson, check = _ready(tmp_path / arm, monkeypatch, arm=arm)
    _answer(lesson, check, right=True)

    def rows(tables):
        out = {}
        with lesson.repository.connection() as connection:
            present = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            for table in sorted(set(tables) & present):
                out[table] = sorted((tuple(row) for row in connection.execute(f'SELECT * FROM "{table}"')), key=repr)
        return out

    derived = tables_for_role(TableRole.DERIVED)
    raw = tables_for_role(TableRole.RAW_LEDGER) | tables_for_role(TableRole.RECEIPT)
    live_derived, live_raw = rows(derived), rows(raw)
    rebuild_all_derived_state(lesson.vault(), lesson.repository)
    rebuilt = rows(derived)
    moved = frozenset(table for table, values in rebuilt.items() if values != live_derived.get(table))
    raw_after = rows(raw)
    written = frozenset(table for table, values in raw_after.items() if values != live_raw.get(table))
    return moved, written, live_derived, rebuilt, lesson


def test_the_live_rows_are_what_a_rebuild_writes_and_a_rebuild_writes_no_ledger_row(tmp_path, monkeypatch):
    """The rows the live path persisted after a generated check's answer against a full rebuild of the derived
    state: the lesson-weight tables (where the difficulty offset lands) are the same rows; the replay writes none of
    the ledger rows the check's evidence rests on and no ledger row it would not write for a vault item's check; and
    it rewrites no derived table for a generated question that it does not rewrite for a vault item's check, but the
    field outcome view, which only a rebuild ever writes (what a rebuild rewrites after either answer is ledger row
    TE6-R11b's)."""

    from learnloop.learner import lesson_weight as LW_

    moved, written, live, rebuilt, lesson = _live_then_rebuilt(tmp_path, monkeypatch, "generated")
    for table in LW_.DERIVED_TABLES:
        assert rebuilt.get(table) == live.get(table), table
    control, control_written, *_ = _live_then_rebuilt(tmp_path, monkeypatch, "vault")
    # The replay writes none of the rows this check's evidence rests on, and no ledger row a vault item's check
    # would not see written too (the rebuild's own receipt and the catalogue rows it ensures are the same in both).
    assert not written & {"lesson_delayed_checks", "lesson_delayed_sealed", "generated_probe_items",
                          "generated_probe_burns", "practice_attempts", "lesson_checks", "lesson_receipts",
                          "followup_generation_jobs"}
    assert written == control_written
    assert moved - REBUILD_ONLY == control - REBUILD_ONLY
    # The offset the answer moved is read by replay from the ledger the rebuild left as it was.
    assert LW.replay_state(lesson.vault(), lesson.repository).source_offset_updates == 1


def test_a_rebuild_neither_publishes_a_sealed_check_early_nor_loses_a_served_one(tmp_path, monkeypatch):
    """Before its date the question stays sealed through a rebuild and a state sync (no file, identity or state row
    appears); once served, a rebuild and a sync reproduce its parked item's state row exactly."""

    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
    from learnloop.substrate.state_sync import sync_vault_state

    lesson, check = _ready(tmp_path, monkeypatch)
    rebuild_all_derived_state(lesson.vault(), lesson.repository)
    sync_vault_state(lesson.vault(), lesson.repository)
    assert is_sealed(lesson, check.item_id)
    serve_today(lesson, FrozenClock(parse_utc(f"{check.due}T12:00:00Z")))
    live = lesson.rows("SELECT * FROM practice_item_state WHERE practice_item_id = ?", (check.item_id,))
    assert live and not lesson.repository.practice_item_state(check.item_id).active
    rebuild_all_derived_state(lesson.vault(), lesson.repository)
    sync_vault_state(lesson.vault(), lesson.repository)
    assert lesson.rows("SELECT * FROM practice_item_state WHERE practice_item_id = ?", (check.item_id,)) == live
    assert check.item_id in lesson.vault().practice_items


def test_a_vault_without_a_generated_answer_writes_no_offset_row(tmp_path, monkeypatch):
    lesson, _check = _ready(tmp_path, monkeypatch)
    states, _trace, _calibration = LW._state_rows(LW.replay_state(lesson.vault(), lesson.repository))
    assert LW.SOURCE_OFFSET_FAMILY not in {row[0] for row in states}


def test_below_the_tag_a_generated_answer_moves_nothing(tmp_path, monkeypatch):
    from learnloop.algorithm_versions import REVISED_PROBE_READING_ALGORITHM_VERSION
    from tests.helpers import set_algorithm_version

    lesson, check = _ready(tmp_path, monkeypatch)
    _answer(lesson, check, right=True)
    set_algorithm_version(lesson.paths, REVISED_PROBE_READING_ALGORITHM_VERSION)
    state = LW.replay_state(lesson.vault(), lesson.repository)
    assert state.source_offset_updates == 0 and state.source_offset_trace == []


def test_the_delivery_reader_pools_generated_checks_apart(tmp_path, monkeypatch):
    lesson, check = _ready(tmp_path, monkeypatch)
    after_due = (parse_utc(f"{check.due}T12:00:00Z") + timedelta(hours=1)).isoformat().replace("+00:00", "Z")
    trials = CD.classify(lesson.repository, as_of=after_due)
    [generated] = [t for t in trials if t.purpose == "retention"]
    assert generated.regime == CD.GENERATED_REGIME and generated.item_id == check.item_id
    assert generated.outcome == CD.CENSORED
    # The offer's valuation reads the vault picker's regime alone: a generated trial never enters it.
    assert CD.statistics(lesson.repository, as_of=after_due)["retention"].regime == CD.LEGACY_REGIME
    legacy = CD.counts(trials, purpose="retention", as_of=after_due)
    assert (legacy.successes, legacy.failures, dict(legacy.censored_by_reason)) == (0, 0, {})
    _answer(lesson, check, right=True)
    later = (parse_utc(f"{check.due}T12:00:00Z") + timedelta(days=1)).isoformat().replace("+00:00", "Z")
    [answered] = [t for t in CD.classify(lesson.repository, as_of=later) if t.purpose == "retention"]
    assert answered.regime == CD.GENERATED_REGIME and answered.outcome == CD.SUCCESS
    trials = CD.classify(lesson.repository, as_of=later)
    generated_counts = CD.counts(trials, purpose="retention", as_of=later, regime=CD.GENERATED_REGIME)
    legacy_counts = CD.counts(trials, purpose="retention", as_of=later)
    assert (generated_counts.successes, generated_counts.failures) == (1, 0)
    assert (legacy_counts.successes, legacy_counts.failures) == (0, 0)


def test_a_missing_generated_check_is_a_delivery_failure(tmp_path, monkeypatch):
    from tests.teacher_te6_helpers import DelayedAuthor

    broken = {"criteria": [("", 2), ("names_factor", 2)]}
    lesson, check = _ready(tmp_path, monkeypatch, author=DelayedAuthor(broken, broken))
    assert LD.MISSING in check.events
    [entry] = [e for e in lesson.receipt_entries() if e["purpose"] == "retention"]
    [trial] = [t for t in CD.classify(lesson.repository, as_of="2027-01-01T00:00:00Z") if t.purpose == "retention"]
    assert trial.regime == CD.GENERATED_REGIME and trial.outcome == CD.FAILURE and trial.reason == CD.MISSING
    assert entry["state"] == LD.MISSING


def test_the_routers_population_sees_a_generated_check_once_it_is_ready(tmp_path, monkeypatch):
    from learnloop.db.stores import lessons as store

    lesson, check = _ready(tmp_path, monkeypatch)
    with lesson.repository.connection() as connection:
        pending = store.pending_delayed_checks(connection, at="2027-01-01T00:00:00Z")
        before_ready = store.pending_delayed_checks(connection, at=check.events[LD.COMMITTED]["created_at"])
    assert [(p["item_id"], p["purpose"]) for p in pending if p["item_id"] == check.item_id] == [
        (check.item_id, "retention")]
    assert all(p["item_id"] != check.item_id for p in before_ready)
