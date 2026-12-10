"""Submission records: one per (source, key, revision), where the revision is the payload and the assessment it is
bound to; an unkeyed live invocation is its own identity; a lesson's check references are the lesson's own; a resend
to an applied key captures nothing; a self-grade's final submission stands on its freeze's record only when key, item,
trace and interpretation match; the CLI's preflight captures nothing; LS6a's admission names a record only when it is
created. Every source's new attempt (or report) is linked to a record of its own source, every historical writer's to
a historical one; an answer staged before records existed, or whose capture was skipped, has none; replay, a regrade
and a rebuild capture and link nothing. Fakes only."""

from __future__ import annotations

import pytest

from learnloop.attempts import evidence_capture
from learnloop.attempts.attempts import AttemptDraft, EligibilityRefused, validate_attempt_draft
from learnloop.ids import UlidStream
from tests.lesson_steps_ls6a_helpers import admissions
from tests.lesson_steps_ls6b_helpers import (
    ITEM,
    JOURNEYS,
    LO,
    applications,
    basic,
    due_cold_task,
    help_rows,
    live_submit,
    records,
    rows,
    stub_capture,
)


def _draft(**overrides):
    return AttemptDraft(**{"practice_item_id": ITEM, "learner_answer_md": "U Sigma V transpose",
                           "submission_id": "sub_1", "entry_surface": "desktop_practice", **overrides})


def _exposed_cold(tmp_path):
    env = basic(tmp_path)
    due_cold_task(env)
    env.repository.insert_reveal_event({"practice_item_id": ITEM, "learning_object_id": LO,
                                        "source_kind": "tutor_answer", "amount": 1.0, "basis": "lesson:les_x"})
    return env


def test_a_resend_of_the_same_revision_finds_its_record_and_changed_words_make_another(tmp_path):
    env = _exposed_cold(tmp_path)  # every submission is refused before grading: no attempt ever owns the key
    for answer in ("U Sigma V transpose", "U Sigma V transpose", "U S V^T"):
        with pytest.raises(EligibilityRefused):
            live_submit(env, _draft(learner_answer_md=answer))
    stored = records(env.repository)
    assert [(row["source"], row["submission_key"], row["keyed"]) for row in stored] == [
        ("practice_door", "sub_1", 1), ("practice_door", "sub_1", 1)]
    assert stored[0]["revision_hash"] != stored[1]["revision_hash"]
    assert {row["interpretation"] for row in stored} == {"legacy"}
    assert {row["capture_version"] for row in stored} == {evidence_capture.CAPTURE_VERSION}
    assert all(row["id"].startswith("es_") for row in stored)


def test_unchanged_words_under_an_edited_item_are_another_revision(tmp_path):
    env = basic(tmp_path)
    item = env.vault.practice_items[ITEM]
    edited = item.model_copy(update={"expected_answer": "A different model answer."})
    first = evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_a", check_ref="c1", item=item,
                                             answer="the same words")
    again = evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_a", check_ref="c1", item=item,
                                             answer="the same words")
    other = evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_a", check_ref="c1",
                                             item=edited, answer="the same words")
    assert first == again and other not in (None, first)


def test_two_lessons_check_references_are_their_own(tmp_path):
    env = basic(tmp_path)
    item = env.vault.practice_items[ITEM]
    ids = {evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id=lesson, check_ref="c1", item=item,
                                            answer="the same words") for lesson in ("les_a", "les_b")}
    assert len(ids) == 2 and None not in ids
    assert sorted(row["submission_key"] for row in records(env.repository)) == [
        "lesson:les_a:check:c1", "lesson:les_b:check:c1"]


def test_an_unkeyed_invocation_is_its_own_identity_and_its_nested_doors_capture_nothing_more(tmp_path):
    env = basic(tmp_path)
    for _ in range(2):  # the agent door decides, then its self-grade fallback decides again: one record each time
        live_submit(env, _draft(submission_id=None, entry_surface="cli"))
    stored = records(env.repository)
    assert len(stored) == 2 and {row["keyed"] for row in stored} == {0}
    assert all(row["submission_key"].startswith("unkeyed:") for row in stored)
    assert len({row["submission_key"] for row in stored}) == 2
    attempts = rows(env.repository, "SELECT id, submission_id FROM practice_attempts ORDER BY created_at, id")
    assert [row["submission_id"] for row in attempts] == [None, None]  # the draft's own key is never changed
    assert sorted(row["submission_id"] for row in applications(env.repository)) == sorted(
        row["id"] for row in stored)


def test_the_cli_preflight_captures_nothing(tmp_path):
    env = basic(tmp_path)
    validate_attempt_draft(env.vault, env.repository, _draft())
    assert records(env.repository) == []


def test_an_admission_names_the_record_only_when_it_creates_the_row(tmp_path):
    env = _exposed_cold(tmp_path)
    with pytest.raises(EligibilityRefused):
        live_submit(env, _draft())
    # The same words, a changed declaration: another record, and LS6a's existing admission for those words.
    with pytest.raises(EligibilityRefused):
        live_submit(env, _draft(answer_confidence=2))
    first, second = records(env.repository)
    (admission,) = admissions(env.repository)
    assert admission["evidence_submission_id"] == first["id"] != second["id"]


def test_a_failed_capture_leaves_the_admission_without_a_record(tmp_path, monkeypatch):
    env = _exposed_cold(tmp_path)
    monkeypatch.setattr(evidence_capture, "_item_reference_hash", lambda item: 1 / 0)
    with pytest.raises(EligibilityRefused):
        live_submit(env, _draft())
    (admission,) = admissions(env.repository)
    assert admission["evidence_submission_id"] is None and records(env.repository) == []


def test_record_ids_come_from_their_own_stream(tmp_path, monkeypatch):
    env = basic(tmp_path)
    drawn: list[str] = []

    class Spy(UlidStream):
        def __call__(self) -> str:
            value = super().__call__()
            drawn.append(value)
            return value

    monkeypatch.setattr(evidence_capture, "_IDS", Spy())
    live_submit(env, _draft())
    (record,) = records(env.repository)
    assert record["id"] == f"es_{drawn[-1].lower()}"


def _journey(tmp_path, name):
    from learnloop.db.repositories import Repository

    JOURNEYS[name](tmp_path)
    return Repository(tmp_path / "vault" / "state.sqlite")


def _linked(repository):
    return {row["owner_id"]: (row["owner_kind"], row["interpretation"]) for row in applications(repository)}


def _sources(repository):
    return {row["id"]: row["source"] for row in records(repository)}


def test_every_live_door_links_its_new_attempt_to_a_practice_door_record(tmp_path):
    repository = _journey(tmp_path, "cold_answered")
    (attempt,) = rows(repository, "SELECT id FROM practice_attempts WHERE submission_id = 'sub_cold'")
    (application,) = applications(repository)
    assert application["owner_id"] == attempt["id"] and application["interpretation"] == "legacy"
    assert _sources(repository)[application["submission_id"]] == "practice_door"
    (record,) = records(repository)
    assert record["measurement_key"].startswith("followup_task:")


@pytest.mark.parametrize("name, source, count", [
    ("exam_sitting", "exam_answer", 2), ("teach_back", "teach_back_close", 1),
    ("lesson_check", "lesson_check_answer", 1), ("lesson_probe", "lesson_probe_answer", 1),
    ("exam_seeding", "historical", 3)])
def test_each_source_links_its_attempts_to_records_of_its_own_source(tmp_path, name, source, count):
    repository = _journey(tmp_path, name)
    sources = _sources(repository)
    linked = [row for row in applications(repository) if sources[row["submission_id"]] == source]
    assert len(linked) == count
    expected = "historical" if source == "historical" else "legacy"
    assert {(row["owner_kind"], row["interpretation"]) for row in linked} == {("attempt", expected)}
    attempts = {row["id"] for row in rows(repository, "SELECT id FROM practice_attempts")}
    assert {row["owner_id"] for row in linked} <= attempts


def test_the_eliciting_answer_links_its_report(tmp_path):
    repository = _journey(tmp_path, "eliciting")
    (record,) = records(repository)
    (application,) = applications(repository)
    report = rows(repository, "SELECT id FROM causal_attribution_reports")[-1]
    assert record["source"] == "eliciting_response" and record["owner_kind"] == "causal_report"
    assert (application["owner_kind"], application["owner_id"]) == ("causal_report", report["id"])


def test_a_self_grade_final_stands_on_its_freeze_and_an_edited_one_is_captured_anew(tmp_path):
    repository = _journey(tmp_path, "self_grade_freeze")
    sources = _sources(repository)
    assert sorted(sources.values()) == ["self_grade_freeze"]
    (application,) = applications(repository)
    assert sources[application["submission_id"]] == "self_grade_freeze"
    (freeze,) = records(repository)
    assert freeze["help_json"] == '{"status":"not_evaluated"}' and help_rows(repository) == []


def test_an_exam_answer_staged_before_records_existed_is_applied_without_a_link(tmp_path, monkeypatch):
    from learnloop.clock import FrozenClock
    from learnloop.goals.exam_session import finish_exam, queue_exam_answer, record_exam_answer
    from tests.exam_session_helpers import _grade, _reserved_and_started
    from tests.lesson_steps_ls6b_helpers import FIXED

    vault, repository, session = _reserved_and_started(tmp_path)
    session_id = session["session_id"]
    with monkeypatch.context() as patch:  # staged by a binary that captured nothing
        stub_capture(patch)
        queue_exam_answer(vault, repository, session_id, "pi_exam_a", answer_md="A")
    record_exam_answer(vault, repository, session_id, "pi_exam_a", answer_md="A", resolved_grade=_grade(4))
    finish_exam(vault, repository, session_id, clock=FrozenClock(FIXED))
    assert records(repository) == [] and applications(repository) == []
    assert rows(repository, "SELECT COUNT(*) AS n FROM practice_attempts WHERE attempt_type = 'exam_attempt'")[0][
        "n"] == 1


def test_a_skipped_live_capture_is_never_recorded_historical(tmp_path, monkeypatch):
    env = basic(tmp_path)
    monkeypatch.setattr(evidence_capture, "_item_reference_hash", lambda item: 1 / 0)
    live_submit(env, _draft())
    assert records(env.repository) == [] and applications(env.repository) == []


def test_replay_a_regrade_and_a_rebuild_capture_and_link_nothing(tmp_path):
    from learnloop.substrate.replay import rebuild_derived_state
    from learnloop.vault.loader import load_vault

    repository = _journey(tmp_path, "exam_seeding")
    before = (records(repository), applications(repository), help_rows(repository))
    rebuild_derived_state(load_vault(tmp_path / "vault"), repository)
    assert (records(repository), applications(repository), help_rows(repository)) == before


def _sidecar_session(tmp_path):
    from tests.not_right_now_helpers import call, sidecar

    env = basic(tmp_path)
    ctx = sidecar(env.root)
    return env, ctx, call(ctx, "start_session", {"availableMinutes": 25})["sessionId"], call


def _submit_rpc(call, ctx, session_id, answer, key):
    return call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": ITEM, "answerMd": answer, "attemptType": "independent_attempt",
        "hintsUsed": 0, "selfGrade": {"criterionPoints": {"correctness": 4}, "confidence": 4}, "submissionId": key})


def test_a_resend_to_an_applied_key_returns_todays_result_and_captures_nothing(tmp_path):
    env, ctx, session_id, call = _sidecar_session(tmp_path)
    first = _submit_rpc(call, ctx, session_id, "U Sigma V transpose", "sub_resend")
    again = _submit_rpc(call, ctx, session_id, "an edited answer under the same key", "sub_resend")
    assert again["attemptId"] == first["attemptId"]
    assert [row["submission_key"] for row in records(env.repository)] == ["sub_resend"]
    assert len(applications(env.repository)) == 1


def test_an_edited_self_grade_final_is_captured_anew_beside_its_freeze(tmp_path):
    env, ctx, session_id, call = _sidecar_session(tmp_path)
    key = "sub_edited"
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": ITEM, "answerMd": "frozen words",
                                      "submissionId": key})
    call(ctx, "record_self_grade_disclosure", {"sessionId": session_id, "practiceItemId": ITEM, "submissionId": key,
                                               "answerMd": "frozen words"})
    _submit_rpc(call, ctx, session_id, "words edited after the key was shown", key)
    sources = _sources(env.repository)
    assert sorted(sources.values()) == ["practice_door", "self_grade_freeze"]
    (application,) = applications(env.repository)
    assert sources[application["submission_id"]] == "practice_door"
