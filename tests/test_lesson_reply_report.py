"""The teacher report's two counters of lesson replies the learner had not opened (``teacher.lesson_reply_report``).

Attempts: what the attempt's own transaction recorded when a rule primed it, each class shown with its count, an
attempt counted once however many lessons and rows decided it. Checks on your own ended before any answer: each end
classified from what its writer stored (a repair cold retry's outcome; a generated check's or a certification probe's
end record: the deciding branch without the unopened rows, whether it decided alone, how a screen's inputs compare
with its last pass, what followed a claim), an end without a record shown as cannot be attributed, "before any answer"
with the same second unknown. The two lists are never summed. The report's statements and the rows its folds visit
grow linearly. Fakes and written rows only; no model call.
"""

from __future__ import annotations

import json
import random
import re
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from learnloop import provenance
from learnloop import serve_eligibility as SE
from learnloop.attempts import check_end_records as CE
from learnloop.attempts import delayed_check_exposure as DC
from learnloop.attempts import lesson_priming as LP
from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput, complete_self_graded_attempt
from learnloop.db import lesson_replies as LR
from learnloop.db.stores import lessons as store
from learnloop.scheduling import lesson_delayed as LD
from learnloop.teacher import lesson_reply_report as R
from tests.lesson_replies_helpers import (
    ITEM, LO, SIBLING, TAG, at, basic, exposed_event, interval, iso, lesson, ms, ready_check, reveal, turn,
)

GRADE = SelfGradeInput(criterion_points={"correctness": 4}, confidence=4)
MONTH = iso(0)[:7]
STAGE_RECORD = Path(__file__).resolve().parents[1] / "docs" / "reviews" / "lessons-ls6a-followup-check-ends.md"


def _answer(env, seconds, *, primed=False, submission=None, surface="desktop_practice", item=ITEM):
    draft = AttemptDraft(practice_item_id=item, learner_answer_md="U, Sigma and V transpose.",
                         submission_id=submission or f"sub_{seconds}", primed=primed, entry_surface=surface,
                         evidence_origin="human")
    return complete_self_graded_attempt(env.vault, env.repository, draft, GRADE, clock=at(seconds)).attempt_id


def _month(env):
    out = R.report(env.repository)
    return out, out["months"][MONTH]


def _bare_attempt(repository, attempt_id, seconds, *, item=ITEM):
    """An unprimed attempt row on ``item`` at ``seconds``, written straight to the table (nothing else runs)."""

    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO practice_attempts(id, practice_item_id, learning_object_id, practice_mode, attempt_type, "
            "learner_answer_md, hints_used, created_at, session_id, primed) VALUES (?, ?, ?, 'short_answer', "
            "'independent_attempt', 'my answer', 0, ?, 'sess_report', 0)", (attempt_id, item, LO, iso(seconds)))
        connection.commit()


def _ready(tmp_path, **kwargs):
    env = basic(tmp_path, sibling=True)
    lesson(env.repository, "les_c", **kwargs)
    ready_check(env.repository, "les_c", item=ITEM, seconds=0)
    return env


def _event(repository, *, event="exposed", reason="answer_shown_since", seconds=100, node="n1", lesson_id="les_c",
           detail=None, item=ITEM) -> str:
    with repository.atomic():
        store.insert_delayed_event(repository.connection(), {
            "lesson_id": lesson_id, "node_id": node, "purpose": "retention", "learning_object_id": LO, "event": event,
            "source": "generated", "item_id": item, "commitment_id": "c1", "generation_job_id": None,
            "due": iso(seconds), "reason": reason, "detail": detail if detail is not None else {"at": "worker"},
            "algorithm_version": TAG, "created_at": iso(seconds)})
    with repository.connection() as connection:
        return str(connection.execute(
            "SELECT id FROM lesson_delayed_checks WHERE lesson_id = ? AND node_id = ? AND event = ?",
            (lesson_id, node, event)).fetchone()[0])


def _cold_retry(env, *, case_ref="ep_report") -> str:
    return str(env.repository.create_followup_task(
        kind="cold_retry", case_kind="misconception", case_ref=case_ref, not_before=iso(-60), selected_item_id=ITEM,
        expires_at=iso(86400 * 9), clock=at(-120))["id"])


def _withdraw(env, task, ids, *, seconds=100, reason=SE.COLD_CHECK_ANSWER_SHOWN, stage="serve"):
    from learnloop.diagnosis.remediation import withdraw_cold_measurement

    decision = {"at": iso(seconds), "practice_item_id": ITEM, "reason": reason, "reveal_event_ids": list(ids)}
    assert withdraw_cold_measurement(None, env.repository, task, reason=reason, reveal_event_ids=list(ids),
                                     decision=decision, stage=stage, clock=at(seconds)) is not None


# -- attempts ---------------------------------------------------------------------------------------------------------


def test_an_attempt_recorded_decided_is_counted_once_however_many_lessons_and_rows(tmp_path):
    env = basic(tmp_path)
    for lesson_id in ("les_a", "les_b"):
        lesson(env.repository, lesson_id)
        interval(env.repository, lesson_id, 0, 5)
    for seconds, lesson_id in ((10, "les_a"), (11, "les_a"), (12, "les_b"), (13, "les_b")):
        reveal(env.repository, seconds, lesson_id=lesson_id, amount=0.1)
    attempt = _answer(env, 100)
    payload = env.repository.attempt_debug_payload(attempt)
    assert payload[LP.DOOR_KEY] == {"outcome": LP.DECIDED, "lessons": ["les_a", "les_b"]}
    out, month = _month(env)
    assert month["attempts"]["decided"] == 1 and month["attempts"]["lessons"] == ["les_a", "les_b"]
    assert sum(month["attempts"][name] for name in R.ATTEMPT_CLASSES) == 1
    assert "1 counted as practice because of lesson replies not opened before them (lessons: les_a, les_b)" in \
        out["lines"][0]


def test_recorded_not_decided_help_unknown_before_the_record_and_other_writers_are_each_shown_with_their_count(
        tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    lesson(env.repository, "les_plain", episodes=False)
    reveal(env.repository, 10, lesson_id="les_a", amount=0.3)
    reveal(env.repository, 11, amount=0.5)
    not_decided = _answer(env, 100)
    _answer(env, 200, primed=True)                                  # the learner primed it: no rule did
    reveal(env.repository, 250, lesson_id="les_plain", amount=0.4)
    unknown = _answer(env, 300)
    reveal(env.repository, 350, amount=0.5)
    before = _answer(env, 400)
    _answer(env, 500, primed=True, surface="exam")                 # an exam's answer is not your own practice
    assert env.repository.attempt_debug_payload(not_decided)[LP.DOOR_KEY]["outcome"] == LP.NOT_DECIDED
    assert env.repository.attempt_debug_payload(unknown)[LP.DOOR_KEY]["outcome"] == LP.UNKNOWN
    # An attempt written before the record began: the door's total, and none of the record's keys.
    payload = env.repository.attempt_debug_payload(before)
    assert isinstance(payload["auto_primed_reveal_total"], float)
    with env.repository.connection() as connection:
        connection.execute("UPDATE attempt_debug_payloads SET payload_json = ? WHERE attempt_id = ?",
                           (json.dumps({k: v for k, v in payload.items() if k not in LP.PAYLOAD_KEYS}), before))
        connection.commit()
    out, month = _month(env)
    assert {name: month["attempts"][name] for name in R.ATTEMPT_CLASSES} == {
        "decided": 0, "not_decided": 1, "help_or_choice": 1, "unknown": 1, "before_record": 1, "not_live": 1}
    words = out["lines"][0]
    for phrase in ("0 counted as practice", "1 primed for other reasons", "1 primed by help or by choice",
                   "1 unknown", "1 from before this was recorded", "1 primed outside your own practice"):
        assert phrase in words, phrase


def test_the_live_door_filter_names_codes_their_writers_actually_write():
    source = "\n".join(path.read_text(encoding="utf-8") for path in
                       (Path(__file__).resolve().parents[1] / "src").rglob("*.py"))
    for code in (R.LIVE_ORIGIN, *R.NOT_LIVE_ATTEMPT_TYPES, *R.NOT_LIVE_SURFACES):
        assert f'"{code}"' in source, code
    assert R.live_door("human", "independent_attempt", "desktop_practice")
    assert not R.live_door("unknown", "independent_attempt", "desktop_practice")
    assert not R.live_door("lesson_check", None, "lesson_check")


# -- checks on your own: the cold lane --------------------------------------------------------------------------------


def test_a_cold_retry_withdrawn_on_unopened_replies_before_any_attempt_is_counted_once_and_one_attempted_first_is_not(
        tmp_path):
    from learnloop.scheduling.scheduler import cold_check_serve_decision

    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    task = _cold_retry(env)
    reveal(env.repository, 10, lesson_id="les_a", amount=1.0)
    decision = cold_check_serve_decision(env.vault, env.repository, ITEM, clock=at(100))
    assert decision.reason == SE.COLD_CHECK_ANSWER_SHOWN and env.repository.followup_task(task)["status"] == "expired"
    cold_check_serve_decision(env.vault, env.repository, ITEM, clock=at(110))   # nothing left to withdraw
    _out, month = _month(env)
    assert month["checks"][R.BY_REPLY] == 1
    assert sum(month["checks"][name] for name in R.CHECK_CLASSES) == 1

    first = basic(tmp_path / "first")
    lesson(first.repository, "les_a")
    task = _cold_retry(first)
    _bare_attempt(first.repository, "att_first", 50)
    shown = reveal(first.repository, 60, lesson_id="les_a", amount=1.0)
    _withdraw(first, task, [shown])
    _out, month = _month(first)
    assert month["checks"][R.ANSWERED_FIRST] == 1 and month["checks"][R.BY_REPLY] == 0


def test_a_cold_retry_withdrawn_on_an_opened_reply_or_another_row_is_not_by_such_a_reply(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    interval(env.repository, "les_a", 8, 10.4)
    opened = reveal(env.repository, 10, lesson_id="les_a", amount=1.0)
    _withdraw(env, _cold_retry(env), [opened])
    tutor = basic(tmp_path / "tutor")
    lesson(tutor.repository, "les_a")
    rows = [reveal(tutor.repository, 10, lesson_id="les_a", amount=0.3), reveal(tutor.repository, 11, amount=0.5)]
    _withdraw(tutor, _cold_retry(tutor), rows)
    for case in (env, tutor):
        _out, month = _month(case)
        assert month["checks"][R.NOT_BY_REPLY] == 1 and month["checks"][R.BY_REPLY] == 0


def test_a_withdrawal_naming_a_verdict_stand_in_is_unknown(tmp_path):
    env = basic(tmp_path)
    with env.repository.connection() as connection:
        connection.execute(
            "INSERT INTO reveal_verdicts(id, seq, display_kind, display_id, practice_item_id, learning_object_id, "
            "basis, shown_hash, input_hash, displayed_at, status, gave_away_answer, shows_any, key_stated, "
            "criteria_json, judgment_ids_json, question_set_version, known_at) VALUES ('rvd_1', 1, 'tutor_answer', "
            "'rvl_x', ?, ?, 'tutor_answer', 'h', 'h', ?, 'ok', 1, 1, 1, '[]', '[]', 'q1', ?)",
            (ITEM, LO, iso(10), iso(20)))
        connection.commit()
    _withdraw(env, _cold_retry(env), ["rvd_1"])
    _out, month = _month(env)
    assert month["checks"][R.UNKNOWN] == 1 and month["checks"]["unknown_by_reason"][R.STAND_IN] == 1


def test_a_certification_withdrawal_with_a_record_is_classified_and_its_stated_exclusion_is_said(tmp_path):
    from learnloop.scheduling.scheduler import cold_check_serve_decision

    env = basic(tmp_path)
    lesson(env.repository, "les_a")
    env.repository.create_followup_task(
        kind="certification_cold_probe", case_kind="certification", case_ref="cert_1", learning_object_id=LO,
        not_before=iso(-60), selected_item_id=ITEM, expires_at=iso(86400 * 9), clock=at(-120))
    reveal(env.repository, 10, lesson_id="les_a", amount=1.0)
    cold_check_serve_decision(env.vault, env.repository, ITEM, clock=at(100))
    out, month = _month(env)
    assert month["checks"][R.BY_REPLY] == 1 and month["checks"]["records_by_evidence"]["complete"] == 1
    assert "certification checks that expired without a record are not counted" in out["lines"][0]


# -- checks on your own: a lesson's generated check -------------------------------------------------------------------


def test_recorded_exposure_ends_are_classified_alone_not_alone_and_unknown_from_their_records(tmp_path):
    from learnloop.scheduling.lesson_delayed_serve import publish_check

    # The committing lesson's own reply on the check's item, never opened: it decides, and nothing else held.
    alone = _ready(tmp_path / "alone")
    reveal(alone.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    # The same, opened within the reply's second: something the learner had in front of them ended it.
    opened = _ready(tmp_path / "opened")
    reveal(opened.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    interval(opened.repository, "les_c", 8, 10.4)
    # Another lesson's reply on the item: the topic's sum held too, but only through that same reply.
    same = _ready(tmp_path / "same")
    lesson(same.repository, "les_o")
    reveal(same.repository, 10, item=ITEM, amount=0.5, lesson_id="les_o")
    # Beside it a tutor's answer on a sibling: the topic held without the reply.
    beside = _ready(tmp_path / "beside")
    lesson(beside.repository, "les_o")
    reveal(beside.repository, 10, item=ITEM, amount=0.5, lesson_id="les_o")
    reveal(beside.repository, 11, item=SIBLING, amount=0.5)
    # A lesson that does not record its screen's intervals: nothing can be said.
    plain = _ready(tmp_path / "plain")
    lesson(plain.repository, "les_plain", episodes=False)
    reveal(plain.repository, 10, item=ITEM, amount=0.05, lesson_id="les_plain")
    for env in (alone, opened, same, beside, plain):
        assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
        assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(150)) == 0
    # The serving build decides under its write lock and reads no later branch: whether it was alone is unknown.
    build = _ready(tmp_path / "build")
    reveal(build.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    check = LD.checks(build.repository, item_id=ITEM)[("les_c", "n1", "retention")]
    assert publish_check(build.vault, build.repository, check, now=iso(100), clock=at(100), at_serve=False) is False
    expected = [(alone, R.BY_REPLY), (opened, R.NOT_BY_REPLY), (same, R.BY_REPLY_OTHERS_SAME),
                (beside, R.BY_REPLY_NOT_ALONE), (build, R.BY_REPLY_ALONE_UNKNOWN), (plain, R.UNKNOWN)]
    for env, name in expected:
        _out, month = _month(env)
        assert month["checks"][name] == 1, (env.paths.root, month["checks"])
        assert sum(month["checks"][other] for other in R.CHECK_CLASSES) == 1
    assert _month(plain)[1]["checks"]["unknown_by_reason"][R.NOT_JUDGED] == 1
    [record] = _records(same)
    assert record.facts["decided_alone"] is False and record.facts["also_held"] == ["topic"]


def _records(env):
    with env.repository.connection() as connection:
        return list(provenance.read_kind(connection, CE.KIND))


def test_re_teaching_by_another_lessons_unopened_check_is_attributed_from_its_check_ids(tmp_path):
    env = _ready(tmp_path)
    lesson(env.repository, "les_other")
    with env.repository.atomic():
        store.insert_check(env.repository.connection(), {
            "id": "lc_other", "lesson_id": "les_other", "node_id": "n1", "check_ref": "c1", "learning_object_id": LO,
            "minted_item_id": "pi_minted", "status": "withdrawn", "created_at": iso(10)})
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    [record] = _records(env)
    assert record.facts["deciding_branch"] == "retaught" and record.facts["decided_alone"] is True
    assert _month(env)[1]["checks"][R.BY_REPLY] == 1


def test_an_attempt_in_the_same_second_as_the_end_makes_it_unknown(tmp_path):
    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    _bare_attempt(env.repository, "att_same", 100)
    _out, month = _month(env)
    assert month["checks"][R.SAME_SECOND] == 1 and month["checks"][R.BY_REPLY] == 0
    later = _ready(tmp_path / "later")
    reveal(later.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    assert LD.record_exposures(later.repository, algorithm_version=TAG, clock=at(100)) == 1
    _bare_attempt(later.repository, "att_after", 101)               # after the end: it was ended before any answer
    assert _month(later)[1]["checks"][R.BY_REPLY] == 1


def _went_on(tmp_path, *, opened: bool, bookkeeping: bool = False, display: bool = True):
    from learnloop.scheduling.lesson_delayed_serve import publish_check

    env = _ready(tmp_path)
    turn(env.repository, "les_c", "teacher_turn", 1)
    with env.repository.atomic():
        store.insert_delayed_event(env.repository.connection(), {
            "lesson_id": "les_c", "node_id": "n1", "purpose": "retention", "learning_object_id": LO,
            "event": LD.SERVED, "source": "generated", "item_id": ITEM, "commitment_id": "c1",
            "generation_job_id": None, "due": iso(0), "reason": None, "detail": {"screened_at_turn": 1},
            "algorithm_version": TAG, "created_at": iso(2)})
    if display:
        turn(env.repository, "les_c", "teacher_turn", 30)
    if bookkeeping:
        turn(env.repository, "les_c", "usage", 31)
    if opened:
        interval(env.repository, "les_c", 29, 40)
    vault = env.vault
    vault.practice_items.pop(ITEM, None)
    check = LD.checks(env.repository, item_id=ITEM)[("les_c", "n1", "retention")]
    assert publish_check(vault, env.repository, check, now=iso(100), clock=at(100), at_serve=True) is False
    return env


def test_a_generated_check_withdrawn_because_its_lesson_went_on_while_unopened_is_counted_and_one_open_is_not(
        tmp_path):
    expected = [
        (_went_on(tmp_path / "unopened", opened=False), R.BY_REPLY),
        (_went_on(tmp_path / "open", opened=True), R.NOT_BY_REPLY),
        # Bookkeeping after the claim moves the journal too: it would have ended without the reply.
        (_went_on(tmp_path / "bookkeeping", opened=False, bookkeeping=True), R.BY_REPLY_NOT_ALONE),
        (_went_on(tmp_path / "nothing_shown", opened=False, bookkeeping=True, display=False), R.JOURNAL_ADVANCED),
    ]
    for env, name in expected:
        _out, month = _month(env)
        assert month["checks"][name] == 1, (env.paths.root, month["checks"])


def _screen(env, *, inputs, last_passing_inputs, opened: bool, node="n1"):
    turn(env.repository, "les_c", "teacher_turn", 1)                # seq 1: the last passing screen read this
    turn(env.repository, "les_c", "teacher_turn", 30)               # seq 2: the reply it refused on
    if opened:
        interval(env.repository, "les_c", 29, 40)
    event_id = _event(env.repository, reason="answer_shown", detail={"at": "serve"}, node=node)
    record = CE.screen_end(writer=CE.SCREEN_AT_SERVE, gate="answer_shown", item_id=ITEM, lesson_id="les_c",
                           node_id=node, learning_object_id=LO, receipt={"inputs": inputs}, turn_read=2,
                           last_passing_turn=1, last_passing_inputs=last_passing_inputs)
    record = replace(record, detail_id=event_id, facts={**record.facts, "at": iso(100)})
    assert CE.write(env.repository, record) is not None


def test_screen_refusals_are_classified_same_different_and_unknown_from_their_records(tmp_path):
    fingerprint = {"version": "screen_inputs_v1", "digest": "sha256:aa", "source": "journal"}
    cases = {
        R.SCREEN_SAME_UNOPENED: {"inputs": fingerprint, "last_passing_inputs": fingerprint, "opened": False},
        R.SCREEN_SAME_OPENED: {"inputs": fingerprint, "last_passing_inputs": fingerprint, "opened": True},
        R.SCREEN_DIFFERENT: {"inputs": fingerprint, "last_passing_inputs": {**fingerprint, "digest": "sha256:bb"},
                             "opened": False},
        R.SCREEN_UNKNOWN: {"inputs": fingerprint, "last_passing_inputs": None, "opened": False},
    }
    for name, case in cases.items():
        env = basic(tmp_path / name)
        lesson(env.repository, "les_c")
        _screen(env, **case)
        _out, month = _month(env)
        assert month["checks"][name] == 1 and month["checks"][R.BY_REPLY] == 0, (name, month["checks"])


def test_an_end_without_a_record_cannot_be_attributed_and_matches_the_stage_records_count(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_d")
    exposed_event(env.repository, "les_d", item=SIBLING, seconds=150)
    _event(env.repository, event="missing", reason="restates_lesson", lesson_id="les_d", node="n2", item=None,
           detail={})
    _out, month = _month(env)
    assert month["checks"][R.NO_RECORD] == 2
    queries = re.findall(r"```sql\n(.*?)```", STAGE_RECORD.read_text(encoding="utf-8"), flags=re.S)
    with env.repository.connection() as connection:
        unrecorded = connection.execute(queries[-1]).fetchall()
    assert sum(row[3] for row in unrecorded) == month["checks"][R.NO_RECORD]


def test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why(tmp_path):
    env = basic(tmp_path)
    lesson(env.repository, "les_c")
    pruned = _event(env.repository, node="n1")
    errored = _event(env.repository, node="n2", reason=CE.LESSON_WENT_ON)
    missing = _event(env.repository, node="n3")
    records = [
        provenance.DecisionRecord(kind=CE.KIND, status="withdrawn", subject_kind="item", subject_id=ITEM,
                                  decided_by=CE.WORKER, rule=DC.ANSWER_SHOWN_SINCE, facts={"payload_pruned": True},
                                  detail_table="lesson_delayed_checks", detail_id=pruned),
        replace(CE.publication_end(item_id=ITEM, lesson_id="les_c", node_id="n2", learning_object_id=LO,
                                   claimed_turn=1, latest_turn=None, displayed_after_claim=None, at=iso(100),
                                   error=RuntimeError("no turns")), detail_id=errored),
        replace(CE.exposure_end(writer=CE.DOOR, rule=DC.ANSWER_SHOWN_SINCE, item_id=ITEM, lesson_id="les_c",
                                node_id="n3", learning_object_id=LO, observed=None), detail_id=missing),
    ]
    for record in records:
        assert CE.write(env.repository, record) is not None
    out, month = _month(env)
    assert month["checks"][R.UNKNOWN] == 3
    assert {reason: n for reason, n in month["checks"]["unknown_by_reason"].items() if n} == {
        R.PRUNED: 1, R.ERRORED: 1, R.MISSING: 1}
    assert {name: n for name, n in month["checks"]["records_by_evidence"].items() if n} == {
        "unknown:pruned": 1, "unknown:errored": 1, "unknown:missing": 1}
    assert "1 pruned, 1 with a failed read, 1 with no deciding evidence" in out["lines"][0]


# -- the two lists, the words, the shared reads, the cost -------------------------------------------------------------


def test_a_check_and_its_later_primed_answer_appear_in_both_lists_and_the_words_say_not_to_add_them(tmp_path):
    env = _ready(tmp_path)
    lesson(env.repository, "les_o")
    reveal(env.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    assert LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100)) == 1
    attempt = _answer(env, 200)
    payload = env.repository.attempt_debug_payload(attempt)
    assert payload["primed"] is True and payload[LP.DELAYED_KEY]["outcome"] == LP.UNKNOWN
    out, month = _month(env)
    assert month["checks"][R.BY_REPLY] == 1
    assert month["attempts"]["unknown"] == 1
    assert "The two lists can include the same check and its later answer: don't add them." in out["lines"][0]


def test_the_words_state_the_proxys_limits_and_the_teacher_report_carries_them(tmp_path):
    from learnloop.teacher.report import lesson_report

    env = _ready(tmp_path)
    reveal(env.repository, 10, item=ITEM, amount=0.05, lesson_id="les_c")
    LD.record_exposures(env.repository, algorithm_version=TAG, clock=at(100))
    out = R.report(env.repository)
    assert out["lines"][-1] == R.LIMITS
    for phrase in ("does not show whether the reply was read", "A clock change during a session",
                   "not judged", "Checks ended before their ends were recorded cannot be attributed",
                   "No acceptable rate has been set"):
        assert phrase in R.LIMITS
    full = lesson_report(env.vault, env.repository)
    assert full["lesson_replies_not_opened"] == out["months"] and R.LIMITS in full["lines"]
    assert R.report(basic(tmp_path / "empty").repository) == {"months": {}, "lines": []}


def test_the_stage_records_sql_opens_with_the_reports_shared_reads():
    def flat(text):
        return " ".join(text.split())

    queries = re.findall(r"```sql\n(.*?)```", STAGE_RECORD.read_text(encoding="utf-8"), flags=re.S)
    assert len(queries) == 7
    for query in queries[:-1]:
        assert flat(query).startswith(flat(R.ENDS_CTE)), query
    assert flat(R.GENERATED_ENDS) in flat(queries[-1])


def test_opened_through_for_many_instants_is_the_definitions_answer():
    rng = random.Random(7)
    for _case in range(200):
        intervals = []
        for _n in range(rng.randrange(0, 6)):
            start = rng.uniform(0, 60)
            intervals.append({"started_at": ms(start), "ended_at": ms(start + rng.uniform(0, 20)), "foreground": 1})
        index = R.Openings({"les": True}, {"les": [(row["started_at"], row["ended_at"]) for row in intervals]})
        for _ask in range(5):
            moment = rng.uniform(-5, 90)
            asked = iso(moment) if rng.random() < 0.5 else ms(moment)
            assert index.at("les", asked).opened_through == LR.opened_through(intervals, asked), (intervals, asked)
    assert R.Openings({}, {}).at("les", iso(0)) == LR.NOT_JUDGED


def _scaled(tmp_path, n):
    """``n`` primed attempts and ``n`` ended checks over the same three lessons, two items and their rows."""

    env = _ready(tmp_path, closed_at=None)
    lessons = ("les_c", "les_p", "les_q")
    for lesson_id in lessons[1:]:
        lesson(env.repository, lesson_id)
    for lesson_id in lessons:
        interval(env.repository, lesson_id, 0, 5)
        interval(env.repository, lesson_id, 1, 3)
    rows = [reveal(env.repository, 10 + i, item=ITEM, amount=0.05, lesson_id=lessons[i % 3]) for i in range(3)]
    template = _answer(env, 50, item=SIBLING, primed=True)
    with env.repository.connection() as connection:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(practice_attempts)")]
        fresh = ("id", "created_at", "submission_id", "plan_presentation_id")
        picks = ", ".join("?" if column in fresh else column for column in columns)
        for i in range(1, n):
            values = {"id": f"att_scaled_{i}", "created_at": iso(50 + i), "submission_id": f"sub_scaled_{i}",
                      "plan_presentation_id": None}
            connection.execute(f"INSERT INTO practice_attempts({', '.join(columns)}) SELECT {picks} "
                               "FROM practice_attempts WHERE id = ?",
                               [*(values[column] for column in columns if column in fresh), template])
            connection.execute("INSERT INTO attempt_debug_payloads(attempt_id, payload_json, algorithm_version, "
                               "created_at) SELECT ?, payload_json, algorithm_version, created_at FROM "
                               "attempt_debug_payloads WHERE attempt_id = ?", (f"att_scaled_{i}", template))
        connection.commit()
    observed = {"at": iso(100), "since": iso(0), "lesson_end": iso(100), "branches": [
        {"name": "own_item", "holds": True, "rows": [(row, "tutor_answer", f"lesson:{lessons[i]}")
                                                      for i, row in enumerate(rows)], "total": None, "verdicts": ()}],
        "later": [], "later_failed": []}
    for i in range(n):
        node = f"m{i}"
        lesson_id = lessons[i % 3]
        _event(env.repository, event="committed", reason=None, seconds=0, node=node, lesson_id=lesson_id,
               detail={})
        event_id = _event(env.repository, seconds=100, node=node, lesson_id=lesson_id)
        record = CE.exposure_end(writer=CE.WORKER, rule=DC.ANSWER_SHOWN_SINCE, item_id=ITEM, lesson_id=lesson_id,
                                 node_id=node, learning_object_id=LO, observed=observed)
        assert CE.write(env.repository, replace(record, detail_id=event_id)) is not None
    return env


def test_statements_and_folded_rows_grow_linearly_with_events(tmp_path):
    def measure(n):
        env = _scaled(tmp_path / str(n), n)
        statements: list[str] = []

        class Traced:
            def connection(self):
                connection = sqlite3.connect(env.paths.sqlite_path)
                connection.row_factory = sqlite3.Row
                connection.set_trace_callback(statements.append)
                return closing(connection)

        cost: Counter = Counter()
        out = R.report(Traced(), cost=cost)
        month = out["months"][MONTH]
        assert month["attempts"]["help_or_choice"] == n and month["checks"][R.BY_REPLY] == n
        return len(statements), sum(cost.values())

    small, large = measure(10), measure(200)
    # Linear: what each further event costs at 200 is no more than what each cost on average at 10 (fixed reads
    # included); a cost of events times rows would make the marginal cost grow with the fixture.
    for at_small, at_large in zip(small, large, strict=True):
        assert (at_large - at_small) / 190 <= at_small / 10, (small, large)
