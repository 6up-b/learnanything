"""Whether lesson replies the learner had not opened decided an answer's priming (``attempts.lesson_priming``),
recorded when the decision is taken and carried by replay; the delayed check's own reading; the practice screen's
line and the reworded server sentences; the refusal's words; and the feedback flag. No decision, admission or
disposition changes. Fakes only; no model call."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

from learnloop.db import lesson_replies as LR
from learnloop import serve_eligibility as SE
from learnloop.attempts import attempts as A
from learnloop.attempts import cold_outcomes as CO
from learnloop.attempts import delayed_check_exposure as DC
from learnloop.attempts import lesson_priming as LP
from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput, complete_self_graded_attempt
from learnloop.db.stores import lessons as store
from tests.lesson_replies_helpers import (
    ITEM, LO, SIBLING, at, basic, exposed_event, interval, iso, lesson, ready_check, reveal,
)
from tests.lesson_steps_ls6a_helpers import admissions, cold_item, submit

GRADE = SelfGradeInput(criterion_points={"correctness": 4}, confidence=4)


def _answer(env, seconds, *, primed=False, submission="sub_1", answer="U, Sigma and V transpose."):
    draft = AttemptDraft(practice_item_id=ITEM, learner_answer_md=answer, submission_id=submission, primed=primed,
                         entry_surface="desktop_practice", evidence_origin="human")
    result = complete_self_graded_attempt(env.vault, env.repository, draft, GRADE, clock=at(seconds))
    return result.attempt_id, env.repository.attempt_debug_payload(result.attempt_id)


# -- the door's record ------------------------------------------------------------------------------------------------


def test_priming_that_unopened_rows_alone_tipped_is_recorded_decided(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    interval(env.repository, "les_a", 0, 5)  # in front of the learner until 12:00:05, before the reply
    shown = reveal(env.repository, 10, lesson_id="les_a", amount=0.3)
    tutor = reveal(env.repository, 11, amount=0.1)
    _attempt, payload = _answer(env, 100)
    assert payload["primed"] is True and payload["auto_primed_reveal_total"] == pytest.approx(0.4)
    assert payload[LP.DOOR_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_a"]}
    assert sorted(payload[LP.COUNTED_IDS_KEY]) == sorted([shown, tutor])
    assert payload[LP.READ_AT_KEY] == iso(100)
    assert LP.recorded_lesson_reply_primed(payload)


def test_priming_that_holds_without_them_is_recorded_not_decided(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.3)
    reveal(env.repository, 11, amount=0.5)
    _attempt, payload = _answer(env, 100)
    assert payload[LP.DOOR_KEY] == {"outcome": LP.NOT_DECIDED, "lessons": []}
    assert not LP.recorded_lesson_reply_primed(payload)


def test_a_reply_opened_before_the_answer_decides_nothing(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.4)
    interval(env.repository, "les_a", 8, 10.4)  # the screen was in front of the learner within the reply's second
    _attempt, payload = _answer(env, 100)
    assert payload["primed"] is True and payload[LP.DOOR_KEY]["outcome"] == LP.NOT_DECIDED


def test_a_lesson_that_records_no_intervals_is_unknown_unless_the_rest_already_decided_it(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_plain", episodes=False)
    reveal(env.repository, 10, lesson_id="les_plain", amount=0.4)
    _attempt, payload = _answer(env, 100)
    assert payload[LP.DOOR_KEY]["outcome"] == LP.UNKNOWN
    # Removing a judged lesson's unopened rows already un-primes it: decided, whatever the other lesson's rows were.
    env = basic(tmp_path / "second")
    lesson(env.repository, "les_plain", episodes=False)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_plain", amount=0.1)
    reveal(env.repository, 11, lesson_id="les_a", amount=0.3)
    _attempt, payload = _answer(env, 100)
    assert payload[LP.DOOR_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_a"]}


def test_a_draft_the_learner_primed_records_nothing(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.9)
    _attempt, payload = _answer(env, 100, primed=True)
    assert payload["primed"] is True and payload["auto_primed_reveal_total"] is None
    for key in (LP.DOOR_KEY, LP.COUNTED_IDS_KEY, LP.READ_AT_KEY, LP.DELAYED_KEY):
        assert key not in payload


def test_an_answer_nothing_primed_keeps_its_payload_unchanged(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.1)
    _attempt, payload = _answer(env, 100)
    assert payload["primed"] is False
    assert not {LP.DOOR_KEY, LP.COUNTED_IDS_KEY, LP.READ_AT_KEY, LP.DELAYED_KEY} & set(payload)


def _now_reveal(env, *, lesson_id=None, amount=1.0, basis=None):
    return env.repository.insert_reveal_event(
        {"practice_item_id": ITEM, "learning_object_id": LO, "source_kind": "tutor_answer", "amount": amount,
         "basis": f"lesson:{lesson_id}" if lesson_id else (basis or "tutor_answer")})


def _during_grading(monkeypatch, action):
    real = A.calculate_rubric_score
    done: list[bool] = []

    def grading(*args, **kwargs):
        if not done:
            done.append(True)
            action()
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "calculate_rubric_score", grading)


def _plain_draft(answer="U, Sigma and V transpose.", submission="sub_1"):
    return AttemptDraft(practice_item_id=ITEM, learner_answer_md=answer, submission_id=submission,
                        entry_surface="desktop_practice", evidence_origin="human")


def test_the_door_records_the_counted_ids_and_the_application_keeps_them_when_the_door_primed(tmp_path, monkeypatch):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    shown = _now_reveal(env, lesson_id="les_a", amount=0.5)
    calls: list[str] = []
    real = LP.at_door

    def counting(repository, inputs, exposure):
        calls.append(inputs.at)
        return real(repository, inputs, exposure)

    monkeypatch.setattr(LP, "at_door", counting)
    result = submit(env, _plain_draft())
    payload = env.repository.attempt_debug_payload(result.attempt_id)
    # Evaluated once, at the door: the application's own pass found the draft primed and kept the door's record.
    assert len(calls) == 1 and payload[LP.READ_AT_KEY] == calls[0]
    assert payload[LP.COUNTED_IDS_KEY] == [shown]
    assert payload[LP.DOOR_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_a"]}


def test_rows_arriving_during_grading_never_change_what_the_door_recorded(tmp_path, monkeypatch):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    shown = _now_reveal(env, lesson_id="les_a", amount=0.5)

    def meanwhile():
        # A tutor display that would make the lesson rows unnecessary, and the lesson opened, both after the door.
        _now_reveal(env, amount=1.0)
        later = datetime.now(UTC) + timedelta(seconds=5)
        with env.repository.atomic():
            store.insert_interval(env.repository.connection(), {
                "lesson_id": "les_a", "screen_session": "s", "seq": 1,
                "started_at": later.isoformat().replace("+00:00", "Z"),
                "ended_at": (later + timedelta(seconds=1)).isoformat().replace("+00:00", "Z"), "seconds": 1.0,
                "foreground": True, "occurred_at": "x", "received_at": "x", "receipt_version": "v"})

    _during_grading(monkeypatch, meanwhile)
    result = submit(env, _plain_draft())
    payload = env.repository.attempt_debug_payload(result.attempt_id)
    assert payload[LP.COUNTED_IDS_KEY] == [shown]
    assert payload[LP.DOOR_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_a"]}
    assert payload["auto_primed_reveal_total"] == pytest.approx(0.5)


def test_a_failed_opening_read_records_unknown_and_the_answer_is_still_recorded(tmp_path, monkeypatch):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.5)

    def broken(*args, **kwargs):
        raise RuntimeError("the intervals could not be read")

    monkeypatch.setattr(LR, "opening", broken)
    attempt_id, payload = _answer(env, 100)
    assert env.repository.fetch_practice_attempt(attempt_id) is not None
    assert payload["primed"] is True and payload[LP.DOOR_KEY] == {"outcome": LP.UNKNOWN, "lessons": []}


# -- the counterfactual against the real rule -------------------------------------------------------------------------


def test_the_counterfactual_keeps_a_separately_sufficient_verdict_and_routine_coverage():
    def row(id_, amount, basis, at_="2026-05-19T12:00:10Z", source_kind="tutor_answer"):
        return SE.RevealRow(id=id_, practice_item_id=ITEM, learning_object_id=LO, source_kind=source_kind,
                            basis=basis, amount=amount, created_at=at_)

    base = SE.EligibilityInputs(practice_item_id=ITEM, learning_object_id=LO, at="2026-05-19T12:01:00Z")
    lesson_row = row("r_lesson", 0.3, "lesson:les_a")
    routine = row("r_routine", 0.1, "feedback_reference", source_kind="answer_display")
    inputs = SE.EligibilityInputs(**{**base.__dict__, "reveals": (lesson_row, routine)})
    assert LP.primed(inputs) and LP.decided_by(inputs, {"r_lesson"})
    stronger = SE.EligibilityInputs(**{**base.__dict__, "reveals": (lesson_row, row("r_tutor", 0.4, "tutor_answer"))})
    assert not LP.decided_by(stronger, {"r_lesson"})
    # A tutor display a verdict judged to have given the answer away: the verdict primes on its own (its display's own
    # small row replaced by the verdict's stand-in), so the lesson row decided nothing.
    tutor_row = SE.RevealRow(id="r_small_tutor", practice_item_id=ITEM, learning_object_id=LO,
                             source_kind="tutor_answer", basis="tutor_answer", amount=0.01,
                             created_at="2026-05-19T12:00:20Z", question_event_id="qe_1")
    verdict = SE.RevealVerdict(id="rvd_1", display_id="qe_1", practice_item_id=ITEM, seq=1, gave_away=True)
    stand_in = SE.RevealRow(id="rvd_1", practice_item_id=ITEM, learning_object_id=LO, source_kind="tutor_answer",
                            basis="tutor_answer", amount=0.0, created_at="2026-05-19T12:00:20Z",
                            question_event_id="qe_1", verdict=verdict)
    judged = SE.EligibilityInputs(**{**base.__dict__, "reveals": (lesson_row, tutor_row, stand_in)})
    exposure = SE.submit_exposure(judged)
    assert exposure.primed_by_ledger and exposure.given and "rvd_1" in {r.id for r in exposure.counted}
    assert not LP.decided_by(judged, {"r_lesson"})
    # Without the verdict the small tutor row and the lesson row stay under the threshold: nothing primes.
    unjudged = SE.EligibilityInputs(**{**base.__dict__, "reveals": (lesson_row, tutor_row)})
    assert not LP.primed(unjudged)
    assert LP.sufficient([lesson_row, routine], {"r_lesson"}) is False
    assert LP.sufficient([row("r_big", 0.35, "lesson:les_a")], {"r_big"}) is True


# -- the delayed check's reading and its record -----------------------------------------------------------------------


def test_a_delayed_answer_found_exposed_by_an_unopened_reply_on_a_sibling_item_is_recorded_decided(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")  # the lesson that committed the check
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, lesson_id="les_other", item=SIBLING, amount=0.5)
    _attempt, payload = _answer(env, 100)
    # Submit's own rule reads only the item's rows: the check's exposure primed it.
    assert payload["primed"] is True and payload["auto_primed_reveal_total"] is None
    assert LP.DOOR_KEY not in payload
    assert payload[LP.DELAYED_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_other"]}
    assert LP.recorded_lesson_reply_primed(payload)


def test_an_opened_sibling_reply_records_the_delayed_priming_not_decided(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, lesson_id="les_other", item=SIBLING, amount=0.5)
    interval(env.repository, "les_other", 9, 30)
    _attempt, payload = _answer(env, 100)
    assert payload[LP.DELAYED_KEY] == {"outcome": LP.NOT_DECIDED, "lessons": []}


def test_the_committing_lessons_display_on_the_checks_own_item_counts_and_its_topic_displays_do_not(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    # The committing lesson's display on a sibling, while it is open: the screen's to judge, not counted.
    reveal(env.repository, 10, lesson_id="les_c", item=SIBLING, amount=1.0)
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) is None
    # Its display on the check's own item counts however small.
    reveal(env.repository, 20, lesson_id="les_c", item=ITEM, amount=0.05)
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) == LP.PrimingFact(LP.DECIDED, ("les_c",))


def test_another_lessons_unopened_check_on_the_topic_decides_a_retaught_exposure(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    with env.repository.atomic():
        store.insert_check(env.repository.connection(), {
            "id": "lc_other", "lesson_id": "les_other", "node_id": "n1", "check_ref": "c1", "learning_object_id": LO,
            "minted_item_id": "pi_minted", "status": "withdrawn", "created_at": iso(10)})
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) == LP.PrimingFact(LP.DECIDED, ("les_other",))
    interval(env.repository, "les_other", 9, 30)
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) == LP.PrimingFact(LP.NOT_DECIDED)


def test_an_answer_on_a_check_an_earlier_event_ended_records_unknown(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, lesson_id="les_other", item=SIBLING, amount=0.5)
    exposed_event(env.repository, "les_c", item=ITEM, seconds=20)
    _attempt, payload = _answer(env, 100)
    assert payload["primed"] is True and payload[LP.DELAYED_KEY] == {"outcome": LP.UNKNOWN, "lessons": []}


def _reading_fixtures(tmp_path):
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
    cases.append((env, DC.ANSWER_SHOWN_SINCE, ("own_item",)))
    env = fresh("topic")
    reveal(env.repository, 10, item=SIBLING, amount=0.2)
    reveal(env.repository, 11, item=SIBLING, amount=0.2)
    cases.append((env, DC.ANSWER_SHOWN_SINCE, ("topic",)))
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
    cases.append((env, DC.ANSWER_SHOWN_SINCE, ("after_close",)))
    env = fresh("retaught")
    lesson(env.repository, "les_other")
    with env.repository.atomic():
        store.insert_check(env.repository.connection(), {
            "id": "lc_other", "lesson_id": "les_other", "node_id": "n1", "check_ref": "c1", "learning_object_id": LO,
            "minted_item_id": "pi_minted", "status": "withdrawn", "created_at": iso(10)})
    cases.append((env, DC.RETAUGHT_SINCE, ("retaught",)))
    return cases


def test_the_readings_first_holding_branch_equals_topic_exposures_reason(tmp_path):
    for env, expected, holding in _reading_fixtures(tmp_path):
        common = {"item_id": ITEM, "learning_object_id": LO, "lesson_id": "les_c", "since": iso(0), "now": iso(100)}
        reading = DC.exposure_reading(env.repository, **common)
        reason = DC.topic_exposure(env.repository, **common)
        assert reading.reason == reason == expected, (env.paths.root, reading)
        assert reading.holding == holding, (env.paths.root, reading)
        assert reading.at == iso(100) and reading.since == iso(0)
        # Every branch is read: the holding branches name what they counted.
        for name in reading.holding:
            assert getattr(reading, name).ids, (name, reading)


def test_the_reading_leaves_out_the_rows_it_is_given_and_lists_every_holding_branch(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    own = reveal(env.repository, 10, item=ITEM, amount=0.5)
    common = {"item_id": ITEM, "learning_object_id": LO, "lesson_id": "les_c", "since": iso(0), "now": iso(100)}
    reading = DC.exposure_reading(env.repository, **common)
    assert reading.holding == ("own_item", "topic") and reading.topic.total == pytest.approx(0.5)
    assert reading.own_item.ids == (own,) and reading.topic.ids == (own,)
    assert DC.exposure_reading(env.repository, **common, leave_out=frozenset({own})).reason is None


def test_answer_provenance_is_unchanged_for_every_existing_caller(tmp_path):
    for env, _expected, _holding in _reading_fixtures(tmp_path):
        provenance = DC.answer_provenance(env.repository, ITEM, at=iso(100))
        reading = DC.exposure_reading(env.repository, item_id=ITEM, learning_object_id=LO, lesson_id="les_c",
                                      since=iso(0), now=iso(100))
        assert provenance["why"] == DC.topic_exposure(env.repository, item_id=ITEM, learning_object_id=LO,
                                                      lesson_id="les_c", since=iso(0), now=iso(100))
        counted = set(reading.own_item.ids) | set(reading.topic.ids) | set(reading.after_close.ids)
        assert counted <= set(provenance["reveal_ids"])
        assert set(reading.retaught.ids) == set(provenance["check_ids"])
    # Its terminal branch still restores a recorded exposure whatever the reads find.
    env = basic(tmp_path / "terminal")
    lesson(env.repository, "les_c")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    exposed_event(env.repository, "les_c", item=ITEM, seconds=20)
    provenance = DC.answer_provenance(env.repository, ITEM, at=iso(100))
    assert provenance["why"] == DC.ANSWER_SHOWN_SINCE and any(c.startswith("exposed:") for c in provenance["check_ids"])


# -- replay -----------------------------------------------------------------------------------------------------------


def _set_payload(repository, attempt_id, payload):
    with repository.atomic():
        repository.connection().execute("UPDATE attempt_debug_payloads SET payload_json = ? WHERE attempt_id = ?",
                                        (json.dumps(payload, sort_keys=True, separators=(",", ":")), attempt_id))


def test_replay_carries_the_recorded_priming_facts_verbatim(tmp_path):
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
    from learnloop.substrate.shadow_rebuild import learner_state_snapshot

    env = basic(tmp_path, sibling=True)
    lesson(env.repository, "les_a")
    lesson(env.repository, "les_c")
    lesson(env.repository, "les_other")
    # The door's route alone.
    reveal(env.repository, 10, lesson_id="les_a", amount=0.3)
    reveal(env.repository, 11, amount=0.1)
    door_only, _door_payload = _answer(env, 100)
    # The delayed route alone: a sibling's unopened display exposes the check on another item.
    ready_check(env.repository, "les_c", item=SIBLING, seconds=200)
    reveal(env.repository, 210, lesson_id="les_other", item=ITEM, amount=0.2)
    reveal(env.repository, 211, lesson_id="les_other", item="pi_svd_define_003", amount=0.2)
    draft = AttemptDraft(practice_item_id=SIBLING, learner_answer_md="U, Sigma and V transpose.",
                         submission_id="sub_delayed", entry_surface="desktop_practice", evidence_origin="human")
    delayed_only = complete_self_graded_attempt(env.vault, env.repository, draft, GRADE, clock=at(300)).attempt_id
    # Both routes: the item's own unopened display primes at the door and exposes a check on the item.
    lesson(env.repository, "les_d")
    ready_check(env.repository, "les_d", item=ITEM, seconds=400)
    reveal(env.repository, 410, lesson_id="les_other", item=ITEM, amount=0.5)
    both, _both_payload = _answer(env, 500, submission="sub_both")
    payloads = {attempt_id: env.repository.attempt_debug_payload(attempt_id)
                for attempt_id in (door_only, delayed_only, both)}
    assert set(LP.PAYLOAD_KEYS) & set(payloads[door_only]) == {LP.COUNTED_IDS_KEY, LP.DOOR_KEY, LP.READ_AT_KEY}
    assert set(LP.PAYLOAD_KEYS) & set(payloads[delayed_only]) == {LP.DELAYED_KEY}
    assert set(LP.PAYLOAD_KEYS) <= set(payloads[both])
    # A field a later writer adds survives, and a record from before these keys (here: the door's keys removed) gets
    # none synthesized.
    extended = {**payloads[door_only], LP.DOOR_KEY: {**payloads[door_only][LP.DOOR_KEY], "later_field": [1, 2]}}
    legacy = {key: value for key, value in payloads[both].items() if key not in (LP.DOOR_KEY, LP.COUNTED_IDS_KEY,
                                                                                LP.READ_AT_KEY)}
    _set_payload(env.repository, door_only, extended)
    _set_payload(env.repository, both, legacy)
    expected = {door_only: extended, delayed_only: payloads[delayed_only], both: legacy}
    # Opening the lessons afterwards changes nothing recorded: replay reads the record, never the intervals.
    for lesson_id in ("les_a", "les_other"):
        interval(env.repository, lesson_id, 600, 620)

    def answer_details():
        snapshot = learner_state_snapshot(env.repository, include_calibration_effects=True)["answer_details"]
        return {key: row for key, row in snapshot.items() if any(attempt_id in key for attempt_id in expected)}

    before = answer_details()
    rebuild_all_derived_state(env.vault, env.repository)
    # The rebuild comparison's answer details (each payload whole) are equal.
    assert answer_details() == before and len(before) == 3
    for attempt_id, recorded in expected.items():
        replayed = env.repository.attempt_debug_payload(attempt_id)
        assert {key: replayed[key] for key in LP.PAYLOAD_KEYS if key in replayed} == {
            key: recorded[key] for key in LP.PAYLOAD_KEYS if key in recorded}, attempt_id
        assert set(LP.PAYLOAD_KEYS) & set(replayed) == set(LP.PAYLOAD_KEYS) & set(recorded), attempt_id


# -- feedback ---------------------------------------------------------------------------------------------------------


def test_feedback_uses_the_recorded_fact_including_a_delayed_only_priming(tmp_path):
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.4)
    door_attempt, _payload = _answer(env, 100)
    bundle = feedback_bundle(env.vault, env.repository, door_attempt)
    assert bundle["lessonReplyPrimed"] is True and bundle["autoPrimed"] is True
    # The lesson opened since: the recorded fact still stands, so a reload says the same.
    interval(env.repository, "les_a", 101, 130)
    assert feedback_bundle(env.vault, env.repository, door_attempt)["lessonReplyPrimed"] is True

    env = basic(tmp_path / "delayed")
    lesson(env.repository, "les_c")
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, lesson_id="les_other", item=SIBLING, amount=0.5)
    delayed_attempt, _payload = _answer(env, 100)
    bundle = feedback_bundle(env.vault, env.repository, delayed_attempt)
    assert bundle["autoPrimed"] is False and bundle["lessonReplyPrimed"] is True

    env = basic(tmp_path / "other")
    reveal(env.repository, 10, amount=0.5)
    tutor_attempt, _payload = _answer(env, 100)
    assert feedback_bundle(env.vault, env.repository, tutor_attempt)["lessonReplyPrimed"] is False


def test_protected_feedback_never_says_a_lesson_reply_covered_the_answer(tmp_path, monkeypatch):
    from learnloop.content.sources import exam_material
    from learnloop_sidecar.handlers import serializers
    from learnloop_sidecar.handlers.serializers import feedback_bundle

    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.4)
    attempt_id, payload = _answer(env, 100)
    assert feedback_bundle(env.vault, env.repository, attempt_id)["lessonReplyPrimed"] is True
    # While an inline check is being taken (it may hold the lesson's topic).
    _open_inline_check(env.repository)
    assert feedback_bundle(env.vault, env.repository, attempt_id)["lessonReplyPrimed"] is False
    with env.repository.atomic():
        env.repository.connection().execute(
            "UPDATE check_administrations SET state = 'abandoned', closed_at = '2026-05-19T12:05:00Z'")
    assert feedback_bundle(env.vault, env.repository, attempt_id)["lessonReplyPrimed"] is True
    # An answer an assessment still holds (an exam answer whose pool is not released).
    held = lambda repository, item_id: "exam" if item_id == ITEM else None  # noqa: E731
    monkeypatch.setattr(exam_material, "held_item", held)
    monkeypatch.setattr(serializers, "held_item", held, raising=False)
    bundle = feedback_bundle(env.vault, env.repository, attempt_id)
    assert bundle["assessmentHold"] == {"kind": "exam"} and bundle["lessonReplyPrimed"] is False
    # The stored fact never changed.
    assert env.repository.attempt_debug_payload(attempt_id)[LP.DOOR_KEY] == payload[LP.DOOR_KEY]


def test_an_answer_primed_by_both_routes_counts_only_when_both_are_decided():
    decided = {"outcome": LP.DECIDED, "lessons": ["les_a"]}
    assert LP.recorded_lesson_reply_primed({LP.DOOR_KEY: decided, LP.DELAYED_KEY: decided})
    assert not LP.recorded_lesson_reply_primed({LP.DOOR_KEY: decided,
                                                LP.DELAYED_KEY: {"outcome": LP.UNKNOWN, "lessons": []}})
    assert not LP.recorded_lesson_reply_primed({})


def test_a_submissions_own_disclosure_is_never_counted_and_another_is(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.4)
    answer = "U, Sigma and V transpose."

    def disclosure(seconds, submission):
        identity = {"v": SE.DISCLOSURE_IDENTITY_VERSION, "submission": submission, "trace": SE.trace_hash(answer),
                    "display": None}
        return reveal(env.repository, seconds, basis=SE.DISCLOSURE_PREFIX + json.dumps(identity), amount=1.0,
                      source_kind="answer_display")

    own = disclosure(20, "sub_1")
    _attempt, payload = _answer(env, 100, submission="sub_1", answer=answer)
    # Its own self-grade disclosure is exempt: the unopened reply alone decided the priming.
    assert own not in payload[LP.COUNTED_IDS_KEY]
    assert payload[LP.DOOR_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_a"]}
    env = basic(tmp_path / "another")
    lesson(env.repository, "les_a")
    reveal(env.repository, 10, lesson_id="les_a", amount=0.4)
    other = disclosure(20, "sub_other")
    _attempt, payload = _answer(env, 100, submission="sub_1", answer=answer)
    assert other in payload[LP.COUNTED_IDS_KEY] and payload[LP.DOOR_KEY]["outcome"] == LP.NOT_DECIDED


class _Advancing:
    """A clock that moves on a second at every read."""

    def __init__(self, start):
        self.moment = start

    def now(self):
        self.moment = self.moment + timedelta(seconds=1)
        return self.moment


def test_the_delayed_record_reads_at_the_instant_the_decision_read(tmp_path, monkeypatch):
    from tests.helpers import NOW

    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, lesson_id="les_other", item=SIBLING, amount=0.5)
    decided_at: list[str] = []
    recorded_at: list[str] = []
    real_exposure, real_priming = DC.answer_exposure, DC.answer_lesson_priming

    def exposure(repository, item_id, *, at, **kwargs):
        decided_at.append(at)
        return real_exposure(repository, item_id, at=at, **kwargs)

    def priming(repository, item_id, *, at, **kwargs):
        recorded_at.append(at)
        return real_priming(repository, item_id, at=at, **kwargs)

    monkeypatch.setattr(DC, "answer_exposure", exposure)
    monkeypatch.setattr(DC, "answer_lesson_priming", priming)
    draft = AttemptDraft(practice_item_id=ITEM, learner_answer_md="U, Sigma and V transpose.", submission_id="sub_1",
                         entry_surface="desktop_practice", evidence_origin="human")
    result = complete_self_graded_attempt(env.vault, env.repository, draft, GRADE, clock=_Advancing(NOW + timedelta(
        seconds=100)))
    assert recorded_at and recorded_at == decided_at[-1:]
    assert env.repository.attempt_debug_payload(result.attempt_id)[LP.DELAYED_KEY]["outcome"] == LP.DECIDED


def test_a_failed_after_close_read_records_unknown_never_decided(tmp_path, monkeypatch):
    env = basic(tmp_path)
    lesson(env.repository, "les_c", closed_at=iso(5))
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    # An unopened reply exposes the check's own item; a sibling display after the close exposes it independently.
    reveal(env.repository, 10, lesson_id="les_other", item=ITEM, amount=0.05)
    reveal(env.repository, 11, item=SIBLING, amount=0.1)
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) == LP.PrimingFact(LP.NOT_DECIDED)

    def broken(*args, **kwargs):
        raise RuntimeError("the after-close lookup failed")

    monkeypatch.setattr(DC, "production_reveal_ids", broken)
    with pytest.raises(RuntimeError):
        DC.answer_lesson_priming(env.repository, ITEM, at=iso(100))
    attempt_id, payload = _answer(env, 100)
    assert env.repository.fetch_practice_attempt(attempt_id) is not None
    assert payload[LP.DELAYED_KEY] == {"outcome": LP.UNKNOWN, "lessons": []}


def test_an_exempt_display_of_a_lesson_without_intervals_is_no_reason_for_unknown(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c", episodes=False)  # commits the check; records no intervals
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    # Its own display while open is the screen's to judge (exempt); a tutor display alone exposes the topic.
    reveal(env.repository, 10, lesson_id="les_c", item=SIBLING, amount=0.9)
    reveal(env.repository, 11, item=SIBLING, amount=0.5)
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) == LP.PrimingFact(LP.NOT_DECIDED)
    # With a separate, decisive unopened reply of a judged lesson, only that lesson is named.
    env = basic(tmp_path / "decisive")
    lesson(env.repository, "les_c", episodes=False)
    lesson(env.repository, "les_other")
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    reveal(env.repository, 10, lesson_id="les_c", item=SIBLING, amount=0.9)
    reveal(env.repository, 11, lesson_id="les_other", item=SIBLING, amount=0.5)
    assert DC.answer_lesson_priming(env.repository, ITEM, at=iso(100)) == LP.PrimingFact(LP.DECIDED, ("les_other",))


def test_the_readings_verdicts_include_the_after_close_branchs(tmp_path, monkeypatch):
    from learnloop import serve_eligibility

    env = basic(tmp_path)
    lesson(env.repository, "les_c", closed_at=iso(5))
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    verdict = SE.RevealVerdict(id="rvd_after", display_id="qe_after", practice_item_id=SIBLING, seq=1, gave_away=True)
    stand_in = {"id": "rvd_after", "practice_item_id": SIBLING, "learning_object_id": LO, "remediation_episode_id": None,
                "source_kind": "tutor_answer", "amount": 0.0, "basis": "tutor_answer", "question_event_id": "qe_after",
                "attempt_id": None, "created_at": iso(20), SE.REVEAL_VERDICT_KEY: verdict}
    monkeypatch.setattr(serve_eligibility, "verdict_rows",
                        lambda repository, **kwargs: [dict(stand_in)] if kwargs.get("knowledge") is not None else [])
    reading = DC.exposure_reading(env.repository, item_id=ITEM, learning_object_id=LO, lesson_id="les_c",
                                  since=iso(0), now=iso(100), knowledge=SE.LIVE)
    assert reading.holding == ("after_close",) and reading.after_close.ids == ("rvd_after",)
    assert reading.verdict_ids == ("rvd_after",)


# -- the refusal's words ----------------------------------------------------------------------------------------------


def test_a_refusal_before_grading_decided_by_unopened_replies_says_so_and_its_decision_record_is_unchanged(tmp_path):
    env = cold_item(tmp_path)
    lesson(env.repository, "les_a")
    shown = _now_reveal(env, lesson_id="les_a", amount=1.0)
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _plain_draft())
    assert refused.value.stage == "door" and str(refused.value) == CO.LESSON_REPLY_REFUSAL
    assert "shown" not in str(refused.value)
    decision = refused.value.decision
    assert decision.reason == SE.COLD_CHECK_PRIMED and shown in decision.reveal_event_ids
    assert decision.message.startswith(SE.COLD_CHECK_REFUSAL)  # the decision's own words, untouched
    [admission] = admissions(env.repository)
    assert admission["decision"] == CO.REFUSED_BEFORE_GRADING and admission["refusal_reason"] == "cold_check_primed"
    assert shown in json.loads(admission["refusal_reveal_ids_json"])


def test_a_refusal_on_a_reply_the_learner_had_opened_keeps_todays_words(tmp_path):
    env = cold_item(tmp_path)
    lesson(env.repository, "les_a")
    _now_reveal(env, lesson_id="les_a", amount=1.0)
    with env.repository.atomic():
        now = datetime.now(UTC)
        store.insert_interval(env.repository.connection(), {
            "lesson_id": "les_a", "screen_session": "s", "seq": 1,
            "started_at": (now - timedelta(seconds=5)).isoformat().replace("+00:00", "Z"),
            "ended_at": (now + timedelta(seconds=1)).isoformat().replace("+00:00", "Z"), "seconds": 6.0,
            "foreground": True, "occurred_at": "x", "received_at": "x", "receipt_version": "v"})
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _plain_draft())
    assert str(refused.value).startswith(SE.COLD_CHECK_REFUSAL)


def test_a_resend_refused_at_its_door_keeps_the_doors_words(tmp_path, monkeypatch):
    env = cold_item(tmp_path)
    lesson(env.repository, "les_a")
    real = A.calculate_rubric_score
    failures = [RuntimeError("the grade could not be computed")]

    def flaky(*args, **kwargs):
        if failures:
            raise failures.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(A, "calculate_rubric_score", flaky)
    with pytest.raises(RuntimeError):
        submit(env, _plain_draft())  # admitted, then lost while graded
    _now_reveal(env, lesson_id="les_a", amount=1.0)
    with pytest.raises(A.EligibilityRefused) as refused:
        submit(env, _plain_draft())  # the same words again
    assert str(refused.value).startswith(SE.COLD_CHECK_REFUSAL)
    assert len(admissions(env.repository)) == 1


# -- the practice screen ----------------------------------------------------------------------------------------------


@pytest.fixture()
def ctx(tmp_path):
    import learnloop_sidecar.handlers  # noqa: F401
    from learnloop_sidecar.context import SidecarContext
    from tests.helpers import create_basic_vault

    paths = create_basic_vault(tmp_path / "vault")
    context = SidecarContext()
    context.load(paths.root)
    context.grading_provider_override = "manual"
    return context


def _call(ctx, name: str, params: dict):
    from learnloop_sidecar.registry import METHOD_REGISTRY

    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def _serve(ctx):
    session = _call(ctx, "start_session", {"availableMinutes": 20})
    detail = _call(ctx, "get_practice_item", {"practiceItemId": ITEM, "sessionId": session["sessionId"]})
    return detail, session["sessionId"]


def _open_now(repository, lesson_id):
    now = datetime.now(UTC)
    with repository.atomic():
        store.insert_interval(repository.connection(), {
            "lesson_id": lesson_id, "screen_session": "s", "seq": 1,
            "started_at": (now - timedelta(seconds=2)).isoformat().replace("+00:00", "Z"),
            "ended_at": (now + timedelta(seconds=1)).isoformat().replace("+00:00", "Z"), "seconds": 3.0,
            "foreground": True, "occurred_at": "x", "received_at": "x", "receipt_version": "v"})


def test_the_practice_line_needs_unopened_rows_sufficient_alone(ctx):
    repository = ctx.repository
    lesson(repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.4)
    detail, session_id = _serve(ctx)
    assert detail["lessonReplyLine"] is True
    assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id}) == {
        "version": 1, "lessonReplyLine": True, "practiceBanner": None,
        "withdrawnMessage": "Practice: a new lesson reply covers this, so this question no longer counts as a check.",
        "readFailed": False}
    # Read again after the lesson was opened: the line goes.
    _open_now(repository, "les_a")
    assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM})["lessonReplyLine"] is False


def test_a_pending_tutor_verdict_cannot_make_the_practice_line_appear(ctx):
    lesson(ctx.repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.2)
    _now_reveal(ctx, amount=0.2)  # a tutor display a verdict could still drop before Submit
    detail, _session = _serve(ctx)
    assert detail["lessonReplyLine"] is False


def _open_inline_check(repository):
    with repository.atomic():
        repository.connection().execute(
            "INSERT INTO check_administrations (administration_token, request_id, commitment_id, surface, session_id, "
            "practice_item_id, cold, state, protection_method, opened_at) VALUES "
            "('tok_1', 'req_1', 'cm_1', 'reader_inline', 'ses_1', 'pi_other', 1, 'open', 'mask', '2026-05-19T12:00:00Z')")


def test_no_practice_line_for_a_held_lesson_an_exam_a_short_check_or_the_randomized_check(ctx, monkeypatch):
    from types import SimpleNamespace

    from learnloop.content.sources import exam_material
    from learnloop_sidecar import lesson_reply_line as LRL

    lesson(ctx.repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.4)
    detail, session_id = _serve(ctx)
    assert detail["lessonReplyLine"] is True
    # An item an assessment holds (an exam item, a lesson's delayed check), on the serve's actual DTO and the re-read.
    monkeypatch.setattr(exam_material, "held_item", lambda repository, item_id: "exam" if item_id == ITEM else None)
    detail, session_id = _serve(ctx)
    assert detail["assessmentHold"] == {"kind": "exam"} and detail["lessonReplyLine"] is False
    assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id})[
        "lessonReplyLine"] is False
    monkeypatch.undo()
    # While an inline check is being taken the goal lens may hold the lesson: no line, on the serve or the re-read.
    _open_inline_check(ctx.repository)
    detail, session_id = _serve(ctx)
    assert detail["lessonReplyLine"] is False
    assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM})["lessonReplyLine"] is False
    item = SimpleNamespace(practice_mode="free_text")
    ordinary = {"assessment_hold": None, "intent_check": None, "cold_followup": False, "no_help": False,
                "diagnostic": False}
    assert not LRL.excluded(item, **ordinary)
    assert LRL.excluded(item, **{**ordinary, "no_help": True})  # the day's randomized check
    assert LRL.excluded(item, **{**ordinary, "intent_check": {"cold": True}})  # a check on your own, still cold
    assert LRL.excluded(item, **{**ordinary, "cold_followup": True})
    assert LRL.excluded(item, **{**ordinary, "diagnostic": True})  # a short check (on an actual serve below)
    assert LRL.excluded(SimpleNamespace(practice_mode="teach_back"), **ordinary)


def test_a_short_check_served_through_the_desktops_item_serve_gets_no_line_and_no_reworded_banner(tmp_path, monkeypatch):
    """The desktop serves a diagnostic short check through ``get_practice_item`` (with its session) beside
    ``get_probe_contract``, so the line's own reads must tell one apart, read only (the re-read never asks the probe
    contract, which commits and serves). A probe is served only where the eligibility decision admits one, and a
    lesson reply that alone makes the answer practice forbids it: such an item stays ordinary practice and keeps its
    line. An item that is a short check gets no line, on the serve or the re-read, whatever else would say it."""

    from types import SimpleNamespace

    import learnloop_sidecar.handlers  # noqa: F401
    from learnloop.clock import FrozenClock
    from learnloop.diagnosis.probe_episodes import enter_episode
    from learnloop.intent.checks import LESSON_REPLY_PRACTICE_BANNER
    from learnloop.intent.control import Scope, apply_choice
    from learnloop_sidecar import lesson_reply_line as LRL
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.handlers import practice as practice_handlers
    from tests.helpers import admit_probe_instrument_card

    monkeypatch.setattr(practice_handlers, "ready_grading_provider",
                        lambda _vault, override=None: ("test", SimpleNamespace(ready=True), object()))
    contract_calls: list[str] = []
    real_contract = practice_handlers._probe_contract

    def counted_contract(*args, **kwargs):
        contract_calls.append("probe contract")
        return real_contract(*args, **kwargs)

    monkeypatch.setattr(practice_handlers, "_probe_contract", counted_contract)

    # A Check once made practice by an unopened lesson reply alone, on a topic whose diagnosis is in progress (after a
    # mix-up: placement leaves an opening diagnosis unserved), nothing committed yet.
    env = basic(tmp_path / "covered")
    admit_probe_instrument_card(env.repository)
    apply_choice(env.vault, env.repository, Scope("practice_item", ITEM), "check_once",
                 clock=FrozenClock(datetime.now(UTC) - timedelta(days=8)))
    lesson(env.repository, "les_a")
    _now_reveal(env, lesson_id="les_a", amount=0.4)
    assert enter_episode(env.vault, env.repository, LO, trigger="misconception").status == "in_progress"
    context = SidecarContext()
    context.load(env.paths.root)
    detail, session_id = _serve(context)
    reread = _call(context, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id})
    assert contract_calls == []
    # The desktop's probe contract call, after the serve: refused, the reply covers the answer. Ordinary practice.
    contract = _call(context, "get_probe_contract", {"practiceItemId": ITEM, "sessionId": session_id})
    assert contract["active"] is False and contract["reason"] == "probe_item_answer_shown"
    assert detail["lessonReplyLine"] is True and detail["intentCheck"]["banner"] == LESSON_REPLY_PRACTICE_BANNER
    assert reread["lessonReplyLine"] is True and reread["practiceBanner"] == LESSON_REPLY_PRACTICE_BANNER

    # An item the probe contract has committed and served as a short check: no line on the serve or the re-read, even
    # were the replies alone to make it practice (as if the eligibility decision stopped counting them).
    env = basic(tmp_path / "short_check")
    admit_probe_instrument_card(env.repository)
    enter_episode(env.vault, env.repository, LO, trigger="misconception")
    context = SidecarContext()
    context.load(env.paths.root)
    session = _call(context, "start_session", {"availableMinutes": 20})["sessionId"]
    assert _call(context, "get_probe_contract", {"practiceItemId": ITEM, "sessionId": session})["active"] is True
    item = context.vault.practice_items[ITEM]
    assert LRL.diagnostic_presentation(context.vault, context.repository, item, session_id=session)
    assert LRL.diagnostic_presentation(context.vault, context.repository, item, session_id=None)
    # The serve asks covered_by_new_replies and the re-read covered_now (which can also say "cannot tell"): both forced.
    monkeypatch.setattr(LRL, "covered_by_new_replies", lambda *args, **kwargs: True)
    monkeypatch.setattr(LRL, "covered_now", lambda *args, **kwargs: True)
    contract_calls.clear()
    detail = _call(context, "get_practice_item", {"practiceItemId": ITEM, "sessionId": session})
    assert detail["lessonReplyLine"] is False
    for reread_session in (session, None):
        assert _call(context, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": reread_session})[
            "lessonReplyLine"] is False
    assert contract_calls == []
    # Without the diagnosis the same forced answer would say the line: the short check is what took it away.
    monkeypatch.setattr(LRL, "diagnostic_presentation", lambda *args, **kwargs: False)
    assert _call(context, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session})[
        "lessonReplyLine"] is True


def test_the_re_read_words_the_check_once_banner_for_its_answer_now_both_ways(tmp_path):
    """The re-read gives back the Check once banner worded for its answer now: a reply that is no longer new takes back
    "a new lesson reply covers this", and a reply that became new rewords "you've seen this answer". The consequence
    stays; only the cause changes. Nothing is written."""

    import learnloop_sidecar.handlers  # noqa: F401
    from learnloop.clock import FrozenClock
    from learnloop.intent.control import Scope, apply_choice
    from learnloop.intent.checks import LESSON_REPLY_PRACTICE_BANNER, PRACTICE_BANNER
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.lesson_reply_line import LESSON_REPLY_WITHDRAWN_MESSAGE

    env = basic(tmp_path)
    apply_choice(env.vault, env.repository, Scope("practice_item", ITEM), "check_once",
                 clock=FrozenClock(datetime.now(UTC) - timedelta(days=8)))
    lesson(env.repository, "les_a")
    _now_reveal(env, lesson_id="les_a", amount=0.4)
    context = SidecarContext()
    context.load(env.paths.root)
    detail, session_id = _serve(context)
    assert detail["intentCheck"]["banner"] == LESSON_REPLY_PRACTICE_BANNER
    before = _database_contents(context.repository)
    reread = _call(context, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id})
    assert (reread["lessonReplyLine"], reread["practiceBanner"]) == (True, LESSON_REPLY_PRACTICE_BANNER)
    assert reread["withdrawnMessage"] == LESSON_REPLY_WITHDRAWN_MESSAGE
    # The learner has the lesson on screen: the reply is no longer new, the explanation goes back to today's.
    _open_now(context.repository, "les_a")
    reread = _call(context, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id})
    assert (reread["lessonReplyLine"], reread["practiceBanner"]) == (False, PRACTICE_BANNER)
    assert reread["withdrawnMessage"] == SE.COLD_CHECK_ANSWER_SHOWN_MESSAGE
    assert reread["readFailed"] is False
    # Words only: the Check once and everything else stand as they were.
    after = _database_contents(context.repository)
    assert {name: rows for name, rows in after.items() if name != "lesson_activity_intervals"} == {
        name: rows for name, rows in before.items() if name != "lesson_activity_intervals"}


def test_the_shared_wording_goes_both_ways_and_leaves_other_sentences_alone():
    from learnloop.intent.checks import COLD_BANNER, LESSON_REPLY_PRACTICE_BANNER, PRACTICE_BANNER
    from learnloop_sidecar import lesson_reply_line as LRL
    from learnloop_sidecar.lesson_reply_line import LESSON_REPLY_WITHDRAWN_MESSAGE

    shown = {"reason": SE.COLD_CHECK_ANSWER_SHOWN, "message": SE.COLD_CHECK_ANSWER_SHOWN_MESSAGE}
    check, withdrawal = LRL.worded(True, intent_check={"banner": PRACTICE_BANNER}, eligibility=shown)
    assert check == {"banner": LESSON_REPLY_PRACTICE_BANNER} and withdrawal["message"] == LESSON_REPLY_WITHDRAWN_MESSAGE
    check, withdrawal = LRL.worded(False, intent_check=check, eligibility=withdrawal)
    assert check == {"banner": PRACTICE_BANNER} and withdrawal == shown
    other = {"reason": SE.COLD_CHECK_PRACTISED_SINCE_SCHEDULED, "message": "kept"}
    assert LRL.worded(True, intent_check={"banner": COLD_BANNER}, eligibility=other) == ({"banner": COLD_BANNER}, other)
    assert LRL.worded(True, intent_check=None, eligibility=None) == (None, None)


def test_a_failing_read_never_fails_the_serve_or_the_re_read(ctx, monkeypatch):
    from learnloop_sidecar import lesson_reply_line as LRL

    lesson(ctx.repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.4)

    def broken(*args, **kwargs):
        raise RuntimeError("a read failed")

    for target, name in ((LRL, "_inputs"), (LRL, "a_check_is_open"), (LRL, "_lesson_rows_since_last_attempt"),
                         (LR, "opening")):
        monkeypatch.setattr(target, name, broken)
        detail, session_id = _serve(ctx)
        assert detail["lessonReplyLine"] is False and detail["id"] == ITEM, name
        # The re-read says it could not tell, with no sentence: never a confident "no" that would put back "you've
        # seen this answer" for a reply the learner may not have had on screen.
        assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id}) == {
            "version": 1, "lessonReplyLine": False, "practiceBanner": None, "withdrawnMessage": None,
            "readFailed": True}, name
        monkeypatch.undo()
    assert _serve(ctx)[0]["lessonReplyLine"] is True
    assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM})["readFailed"] is False


def test_an_open_inline_check_leaves_the_re_read_without_an_answer_and_the_serve_without_a_line(ctx):
    """With an inline check being taken the goal lens may hold the reply's lesson, so whether the reply is new cannot
    be said either way: the serve shows no line and keeps its sentences; the re-read gives no answer and no sentence."""

    lesson(ctx.repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.4)
    _open_inline_check(ctx.repository)
    detail, session_id = _serve(ctx)
    assert detail["lessonReplyLine"] is False
    assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session_id}) == {
        "version": 1, "lessonReplyLine": False, "practiceBanner": None, "withdrawnMessage": None, "readFailed": True}


def _todays_randomized_check(monkeypatch, item_id: str) -> list:
    """Today's plan holds ``item_id`` open as its randomized check (whatever presentation a caller names); returns
    the presentations it was asked about."""

    import learnloop.daily_plan.engine as engine

    asked: list = []

    def held(env, practice_item_id, *, presentation_id=None):
        asked.append(presentation_id)
        return practice_item_id == item_id

    monkeypatch.setattr(engine, "open_randomized_check", held)
    return asked


def test_the_randomized_check_gets_no_line_on_the_desktop_serve_or_any_re_read_whatever_session_is_named(ctx, monkeypatch):
    lesson(ctx.repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.4)
    detail, session_id = _serve(ctx)
    assert detail["lessonReplyLine"] is True
    asked = _todays_randomized_check(monkeypatch, ITEM)
    # The desktop's serve (no device origin, so no ``noHelp``) still says no line and keeps its sentences.
    detail, session_id = _serve(ctx)
    assert detail["lessonReplyLine"] is False and "noHelp" not in detail
    # The re-read, with the session, without one, with an empty one and with one that names nothing of this item.
    for params in ({"sessionId": session_id}, {}, {"sessionId": None}, {"sessionId": ""}, {"sessionId": "ses_other"}):
        assert _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM, **params}) == {
            "version": 1, "lessonReplyLine": False, "practiceBanner": None, "withdrawnMessage": None,
            "readFailed": True}, params
    assert asked, "the plan was never asked"


def _database_contents(repository):
    """Every row of every table, so an update shows as well as an insert."""

    with repository.connection() as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE '%_fts%' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name")]
        return {name: sorted(json.dumps(list(row), default=str) for row in connection.execute(f'SELECT * FROM "{name}"'))
                for name in names}


def test_the_line_read_serves_nothing(ctx):
    lesson(ctx.repository, "les_a")
    _now_reveal(ctx, lesson_id="les_a", amount=0.4)
    session = _call(ctx, "start_session", {"availableMinutes": 20})
    before = _database_contents(ctx.repository)
    reply = _call(ctx, "practice.lesson_reply_line", {"practiceItemId": ITEM, "sessionId": session["sessionId"]})
    assert reply["lessonReplyLine"] is True  # the whole positive path ran
    assert _database_contents(ctx.repository) == before


def test_the_line_read_leaves_an_open_cold_follow_up_open(tmp_path):
    import learnloop_sidecar.handlers  # noqa: F401
    from learnloop_sidecar.context import SidecarContext

    env = cold_item(tmp_path)
    lesson(env.repository, "les_a")
    _now_reveal(env, lesson_id="les_a", amount=0.4)
    context = SidecarContext()
    context.load(env.paths.root)
    before = _database_contents(context.repository)
    # A serve would have withdrawn the follow-up; the read leaves it, so the screen it describes is still a check.
    assert _call(context, "practice.lesson_reply_line", {"practiceItemId": ITEM})["lessonReplyLine"] is False
    assert _database_contents(context.repository) == before


def test_the_check_once_banner_and_the_withdrawal_message_name_a_lesson_reply_only_when_sufficient_alone(tmp_path):
    import learnloop_sidecar.handlers  # noqa: F401
    from learnloop.intent.checks import LESSON_REPLY_PRACTICE_BANNER, PRACTICE_BANNER
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.handlers.practice import _say_lesson_reply
    from learnloop_sidecar.lesson_reply_line import LESSON_REPLY_WITHDRAWN_MESSAGE

    # A due cold follow-up whose answer an unopened lesson reply alone has shown: withdrawn at the serve, its message
    # names the reply.
    env = cold_item(tmp_path / "withdrawn")
    lesson(env.repository, "les_a")
    _now_reveal(env, lesson_id="les_a", amount=0.4)
    context = SidecarContext()
    context.load(env.paths.root)
    detail, _session = _serve(context)
    assert detail["eligibility"]["reason"] == SE.COLD_CHECK_ANSWER_SHOWN
    assert detail["eligibility"]["message"] == LESSON_REPLY_WITHDRAWN_MESSAGE
    assert detail["lessonReplyLine"] is True
    # The same withdrawal by a tutor reply keeps today's words.
    env = cold_item(tmp_path / "tutor")
    _now_reveal(env, amount=0.4)
    context = SidecarContext()
    context.load(env.paths.root)
    detail, _session = _serve(context)
    assert detail["eligibility"]["reason"] == SE.COLD_CHECK_ANSWER_SHOWN
    assert "you've seen this answer" in detail["eligibility"]["message"] and detail["lessonReplyLine"] is False
    # A Check once made practice: the banner names the reply only when the lesson rows alone did it.
    for amounts, expected in (((0.4, 0.0), LESSON_REPLY_PRACTICE_BANNER), ((0.2, 0.2), PRACTICE_BANNER)):
        env = basic(tmp_path / f"check_once_{amounts[0]}")
        lesson(env.repository, "les_a")
        _now_reveal(env, lesson_id="les_a", amount=amounts[0])
        if amounts[1]:
            _now_reveal(env, amount=amounts[1])
        item = env.vault.practice_items[ITEM]
        served = {"intentCheck": {"kind": "check_once", "cold": False, "banner": PRACTICE_BANNER},
                  "assessment_hold": None, "active_followup_kind": None}
        _say_lesson_reply(env.vault, env.repository, item, served, session_id="s")
        assert served["intentCheck"]["banner"] == expected
