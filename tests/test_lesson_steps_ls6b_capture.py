"""Submission records: one per (source, key, revision), where the revision is the payload and the effective assessment
it is bound to (an inherited default rubric included); an unkeyed live invocation is its own identity; a lesson's
check references are the lesson's own; a resend to an applied key captures nothing; a self-grade's final submission
stands on its newest freeze record only when key, item, trace, interpretation and assessment all match; the CLI's
preflight captures nothing; the cold-submission admission names a record only when it is created. Each part of a
record says where its values came from (decided at the door, read at capture, observed by the door, not evaluated),
and its anchors say which were read. No record is ever applied or linked; a record is found for its attempt by its
key and item. Replay and a rebuild write none. Fakes only."""

from __future__ import annotations

import json

import pytest

from learnloop.attempts import evidence_capture
from learnloop.attempts.attempts import AttemptDraft, EligibilityRefused, validate_attempt_draft
from tests.lesson_steps_ls6a_helpers import admissions
from tests.lesson_steps_ls6b_helpers import (
    ITEM,
    LO,
    applications,
    basic,
    deterministic,
    due_cold_task,
    help_rows,
    live_submit,
    records,
    rows,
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


def test_unchanged_words_under_a_changed_default_rubric_are_another_revision(tmp_path):
    """An item with no rubric of its own is graded by its practice mode's default rubric: a change there changes the
    assessment, so the same words are another revision."""

    env = basic(tmp_path)
    inherited = env.vault.practice_items[ITEM].model_copy(update={"grading_rubric": None})
    default = env.vault.rubric_for_item(env.vault.practice_items[ITEM])
    env.vault.default_rubrics[inherited.practice_mode] = default
    assert env.vault.rubric_for_item(inherited) is default
    first = evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_d", check_ref="c1",
                                             item=inherited, answer="the same words")
    env.vault.default_rubrics[inherited.practice_mode] = default.model_copy(update={"max_points": default.max_points + 1})
    second = evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_d", check_ref="c1",
                                              item=inherited, answer="the same words")
    assert None not in (first, second) and first != second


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
    attempts = rows(env.repository, "SELECT submission_id FROM practice_attempts")
    assert [row["submission_id"] for row in attempts] == [None, None]  # the draft's own key is never changed


def test_the_cli_preflight_captures_nothing(tmp_path):
    env = basic(tmp_path)
    validate_attempt_draft(env.vault, env.repository, _draft())
    assert records(env.repository) == []


def test_an_admission_names_the_record_only_when_it_creates_the_row(tmp_path):
    env = _exposed_cold(tmp_path)
    with pytest.raises(EligibilityRefused):
        live_submit(env, _draft())
    # The same words, a changed declaration: another record, and the existing admission for those words.
    with pytest.raises(EligibilityRefused):
        live_submit(env, _draft(answer_confidence=2))
    first, second = records(env.repository)
    (admission,) = admissions(env.repository)
    assert admission["evidence_submission_id"] == first["id"] != second["id"]


def test_a_failed_capture_leaves_the_admission_without_a_record(tmp_path, monkeypatch):
    env = _exposed_cold(tmp_path)
    monkeypatch.setattr(evidence_capture, "revision_hash", lambda *args: 1 / 0)
    with pytest.raises(EligibilityRefused):
        live_submit(env, _draft())
    (admission,) = admissions(env.repository)
    assert admission["evidence_submission_id"] is None and records(env.repository) == []


def test_a_practice_record_is_found_by_its_attempts_key_and_item_and_nothing_is_linked(tmp_path):
    env = basic(tmp_path)
    due_cold_task(env)
    live_submit(env, _draft(submission_id="sub_found"))
    (record,) = records(env.repository)
    (attempt,) = rows(env.repository, "SELECT id, submission_id, practice_item_id FROM practice_attempts")
    assert (record["submission_key"], record["practice_item_id"]) == (attempt["submission_id"],
                                                                      attempt["practice_item_id"])
    assert record["measurement_key"].startswith("followup_task:")
    assert applications(env.repository) == []


def test_each_part_of_a_record_says_where_its_values_came_from(tmp_path):
    env = basic(tmp_path)
    due_cold_task(env)
    live_submit(env, _draft())
    (record,) = records(env.repository)
    help_json, measurement = json.loads(record["help_json"]), json.loads(record["measurement_json"])
    assert help_json["door"]["status"] == "door_decision"
    assert {help_json[part]["status"] for part in ("fold_rows", "held_rows", "question_hints")} == {"not_evaluated"}
    assert measurement["decision"]["status"] == "door_decision"
    assert measurement["key"] == {"status": "read_at_capture", "value": record["measurement_key"]}
    assert json.loads(record["anchors_json"]) == {"legacy_position_anchor": "read_at_capture",
                                                  "last_attempt": "read_at_capture", "frontier_cutoff": "not_evaluated",
                                                  "time_anchor": "not_evaluated"}
    assert record["frontier_cutoff"] is None and record["time_anchor_at"] is None


def test_a_hint_delivered_after_the_doors_count_is_a_row_read_at_capture_beside_the_doors_count(tmp_path,
                                                                                                monkeypatch):
    """The door folds its hints; another hint is shown before the capture; the record keeps the door's count as the
    door decided it and the new row as read at capture, each labelled, never merged into one observation."""

    from tests.lesson_steps_ls6b_helpers import JOURNEYS

    with monkeypatch.context() as patch:
        deterministic(patch)
        JOURNEYS["hinted_practice"](tmp_path, patch)
    from learnloop.db.repositories import Repository

    repository = Repository(tmp_path / "vault" / "state.sqlite")
    practice = [row for row in records(repository) if row["source"] == "practice_door"]
    assert practice
    help_json = json.loads(practice[-1]["help_json"])
    assert help_json["door"]["status"] == "door_decision" and help_json["fold_rows"]["status"] == "read_at_capture"
    counted = {row["counted_as"] for row in help_rows(repository) if row["submission_id"] == practice[-1]["id"]}
    assert counted <= {"hint", "primed", "none", "held", "worked"}


def _sidecar_session(tmp_path):
    from tests.not_right_now_helpers import call, sidecar

    env = basic(tmp_path)
    ctx = sidecar(env.root)
    ctx.post_attempt_worker.autostart = False
    return env, ctx, call(ctx, "start_session", {"availableMinutes": 25})["sessionId"], call


def _submit_rpc(call, ctx, session_id, answer, key):
    return call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": ITEM, "answerMd": answer, "attemptType": "independent_attempt",
        "hintsUsed": 0, "selfGrade": {"criterionPoints": {"correctness": 4}, "confidence": 4}, "submissionId": key})


def _freeze(call, ctx, session_id, key, answer):
    call(ctx, "save_practice_draft", {"sessionId": session_id, "practiceItemId": ITEM, "answerMd": answer,
                                      "submissionId": key})
    call(ctx, "record_self_grade_disclosure", {"sessionId": session_id, "practiceItemId": ITEM, "submissionId": key,
                                               "answerMd": answer})


def test_a_resend_to_an_applied_key_returns_todays_result_and_captures_nothing(tmp_path):
    env, ctx, session_id, call = _sidecar_session(tmp_path)
    first = _submit_rpc(call, ctx, session_id, "U Sigma V transpose", "sub_resend")
    again = _submit_rpc(call, ctx, session_id, "an edited answer under the same key", "sub_resend")
    assert again["attemptId"] == first["attemptId"]
    assert [row["submission_key"] for row in records(env.repository)] == ["sub_resend"]


def test_a_self_grade_final_stands_on_its_freeze_when_everything_matches(tmp_path):
    env, ctx, session_id, call = _sidecar_session(tmp_path)
    _freeze(call, ctx, session_id, "sub_same", "frozen words")
    _submit_rpc(call, ctx, session_id, "frozen words", "sub_same")
    assert [row["source"] for row in records(env.repository)] == ["self_grade_freeze"]


def test_an_edited_self_grade_final_is_captured_anew_beside_its_freeze(tmp_path):
    env, ctx, session_id, call = _sidecar_session(tmp_path)
    _freeze(call, ctx, session_id, "sub_edited", "frozen words")
    _submit_rpc(call, ctx, session_id, "words edited after the key was shown", "sub_edited")
    assert sorted(row["source"] for row in records(env.repository)) == ["practice_door", "self_grade_freeze"]


def test_an_item_edited_between_the_freeze_and_the_final_is_captured_anew(tmp_path):
    from learnloop.vault.writer import upsert_practice_item

    env, ctx, session_id, call = _sidecar_session(tmp_path)
    _freeze(call, ctx, session_id, "sub_item", "frozen words")
    payload = env.vault.practice_items[ITEM].model_dump(mode="json", exclude_none=True)
    upsert_practice_item(env.root, {**payload, "expected_answer": "An edited model answer."})
    ctx.load(env.root)
    _submit_rpc(call, ctx, session_id, "frozen words", "sub_item")
    assert sorted(row["source"] for row in records(env.repository)) == ["practice_door", "self_grade_freeze"]


def test_a_final_stands_on_the_freeze_of_its_own_assessment_never_an_older_one(tmp_path):
    """Two freezes of the same words under one key, before and after an edit of the item: a final graded under the
    edited item stands on the later freeze (the older one is under another assessment), and under the original item
    on the earlier one."""

    from types import SimpleNamespace

    env = basic(tmp_path)
    item = env.vault.practice_items[ITEM]
    edited = item.model_copy(update={"expected_answer": "Another model answer."})
    before, after = (evidence_capture.at_self_grade_freeze(env.vault, env.repository, item=version, session_id="sess",
                                                           submission_id="sub_twice", answer_md="frozen words",
                                                           explanation_md=None) for version in (item, edited))
    assert None not in (before, after) and before != after

    def final(version):
        return evidence_capture.at_practice_door(
            env.vault, env.repository, _draft(submission_id="sub_twice", learner_answer_md="frozen words"),
            item=version, rubric=env.vault.rubric_for_item(version), learning_object_id=LO,
            inputs=SimpleNamespace(at="2026-12-10T09:00:00Z"),
            decision=SimpleNamespace(verdict="admit", reason=None, task_ids=()), measurement_key=lambda: None)

    assert final(edited).evidence_submission_id == after
    assert final(item).evidence_submission_id == before


def test_replay_and_a_rebuild_write_no_record(tmp_path):
    from learnloop.substrate.replay import rebuild_derived_state

    env = basic(tmp_path)
    due_cold_task(env)
    live_submit(env, _draft())
    before = (records(env.repository), help_rows(env.repository))
    rebuild_derived_state(env.vault, env.repository)
    assert (records(env.repository), help_rows(env.repository)) == before
