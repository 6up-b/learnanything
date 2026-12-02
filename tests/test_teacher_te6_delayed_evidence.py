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
from tests.teacher_te6_helpers import DelayedLesson, force_arm


def _ready(tmp_path, monkeypatch, **kwargs):
    force_arm(monkeypatch, "generated")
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
    # Replayed twice, the same bytes (the rebuild reproduces the live projection).
    again = LW._state_rows(LW.replay_state(lesson.vault(), lesson.repository))
    assert again == LW._state_rows(after)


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
