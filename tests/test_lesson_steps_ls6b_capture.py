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


def _check_revision(env, item):
    return evidence_capture.at_lesson_check(env.vault, env.repository, lesson_id="les_i", check_ref="c1", item=item,
                                            answer="the same words")


def test_two_error_hunts_alike_but_for_their_worked_solution_are_two_revisions(tmp_path):
    """Same prompt, expected answer and rubric; the grader reads the worked solution, so the identity does too."""

    from learnloop.vault.models import ErrorHuntContract

    env = basic(tmp_path)
    item = env.vault.practice_items[ITEM]
    right, wrong = (item.model_copy(update={"error_hunt": ErrorHuntContract(worked_solution_md=solution)})
                    for solution in ("2 + 2 = 4", "2 + 2 = 5"))
    first, second = _check_revision(env, right), _check_revision(env, wrong)
    assert None not in (first, second) and first != second
    assert _check_revision(env, right) == first  # the same item again is the same revision


def test_a_changed_trace_contract_is_another_revision(tmp_path):
    from learnloop.vault.models import TraceContract, TraceRecipe

    env = basic(tmp_path)
    item = env.vault.practice_items[ITEM]
    traced = [item.model_copy(update={"trace_contract": TraceContract(recipes=[TraceRecipe(id="r1", checkpoints=steps)])})
              for steps in (["factor", "scale"], ["factor", "rotate", "scale"])]
    first, second = (_check_revision(env, version) for version in traced)
    assert None not in (first, second) and first != second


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
    # A cold task's key is the task the door's decision answered: derived from the door's inputs, not read later.
    assert measurement["key"] == {"status": "derived_from_door_inputs", "value": record["measurement_key"]}
    assert json.loads(record["anchors_json"]) == {"legacy_position_anchor": "read_at_capture",
                                                  "last_attempt": "read_at_capture", "frontier_cutoff": "not_evaluated",
                                                  "time_anchor": "not_evaluated"}
    assert record["frontier_cutoff"] is None and record["time_anchor_at"] is None


def test_a_delayed_checks_key_is_labelled_as_read_at_capture(tmp_path):
    from types import SimpleNamespace

    env = basic(tmp_path)
    keys = {}
    for key in ("delayed_check:dc_1", None):
        draft = evidence_capture.at_practice_door(
            env.vault, env.repository, _draft(submission_id=f"sub_{key}"), item=env.vault.practice_items[ITEM],
            rubric=env.vault.rubric_for_item(env.vault.practice_items[ITEM]), learning_object_id=LO,
            inputs=SimpleNamespace(at="2026-12-10T09:00:00Z"),
            decision=SimpleNamespace(verdict="admit", reason=None, task_ids=()), measurement_key=lambda key=key: key)
        (record,) = rows(env.repository, "SELECT measurement_json FROM evidence_submissions WHERE id = ?",
                         (draft.evidence_submission_id,))
        keys[key] = json.loads(record["measurement_json"])["key"]
    assert keys == {"delayed_check:dc_1": {"status": "read_at_capture", "value": "delayed_check:dc_1"},
                    None: {"status": "read_at_capture", "value": None}}


def test_a_simulated_teach_back_captures_nothing(tmp_path, monkeypatch):
    from learnloop.tutor.teach_back import begin_teach_back, finish_teach_back, next_question, record_answer
    from tests.lesson_steps_ls6b_helpers import teach_back_client
    from tests.teach_back_helpers import TEACH_ITEM_ID, _setup

    with monkeypatch.context() as patch:
        deterministic(patch)
        _root, vault, repository = _setup(tmp_path)
        client = teach_back_client()
        state = begin_teach_back(vault, repository, vault.practice_items[TEACH_ITEM_ID],
                                 opening_md="SVD factors any matrix into rotate, scale, rotate.")
        state, _question = next_question(vault, state, client)
        record_answer(state, "Because the singular values are nonnegative.")
        finish_teach_back(vault, repository, state, client, conversation_id="conv_sim", evidence_origin="simulator")
    assert records(repository) == []
    assert rows(repository, "SELECT COUNT(*) AS n FROM practice_attempts")[0]["n"] == 1  # the close itself went on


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


def test_a_self_grade_final_captures_its_own_record_beside_its_freeze_unchanged_or_edited(tmp_path):
    env, ctx, session_id, call = _sidecar_session(tmp_path)
    _freeze(call, ctx, session_id, "sub_same", "frozen words")
    _submit_rpc(call, ctx, session_id, "frozen words", "sub_same")
    _freeze(call, ctx, session_id, "sub_edited", "frozen words")
    _submit_rpc(call, ctx, session_id, "words edited after the key was shown", "sub_edited")
    assert sorted((row["submission_key"], row["source"]) for row in records(env.repository)) == [
        ("sub_edited", "practice_door"), ("sub_edited", "self_grade_freeze"),
        ("sub_same", "practice_door"), ("sub_same", "self_grade_freeze")]


def test_replay_and_a_rebuild_write_no_record(tmp_path):
    from learnloop.substrate.replay import rebuild_derived_state

    env = basic(tmp_path)
    due_cold_task(env)
    live_submit(env, _draft())
    before = (records(env.repository), help_rows(env.repository))
    rebuild_derived_state(env.vault, env.repository)
    assert (records(env.repository), help_rows(env.repository)) == before
