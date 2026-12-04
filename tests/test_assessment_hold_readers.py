"""Live-vault readers must ask the assessment class, including maintenance and evaluation tools."""

from types import SimpleNamespace
from unittest import mock

import pytest

from tests.assessment_hold_helpers import ORDINARY, STATES, RecordingModel, code, make_held, rpc, sidecar


def commit_with_fake_grader(vault, repository, draft, **kwargs):
    from learnloop.attempts.attempts import ApplyAttemptInput, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    attempt_id = new_ulid()
    grade = grade_answer(vault, repository, kwargs["ai_client"], item=vault.practice_items[draft.practice_item_id],
                         attempt_id=attempt_id, answer=draft.learner_answer_md)[0]
    return apply_attempt(vault, repository, ApplyAttemptInput(
        draft=draft, attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()))


@pytest.fixture(params=STATES)
def held(request, tmp_path, monkeypatch):
    return make_held(request.param, tmp_path, monkeypatch)


def test_core_self_grade_refuses_held_item(held):
    from learnloop.attempts.attempts import AttemptDraft, AttemptValidationError, SelfGradeInput, complete_self_graded_attempt

    with pytest.raises(AttemptValidationError, match="assessment"):
        complete_self_graded_attempt(
            held.lesson.vault(), held.lesson.repository,
            AttemptDraft(practice_item_id=held.item_id, learner_answer_md="My draft"),
            SelfGradeInput(criterion_points={}, confidence=3), clock=held.clock,
        )
    assert held.lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (held.item_id,)) == [(0,)]


@pytest.mark.parametrize("judge", ["heuristic", "llm", "decider"])
def test_method_phrasing_excludes_held_from_models_reports_and_proposals(held, judge):
    from learnloop.content.proposals.method_phrasing import candidate_items, run_method_phrasing

    vault = held.lesson.vault()
    # YAML activity is not membership: exercise the same active item on every kind of hold.
    item = vault.practice_items[held.item_id]
    vault.practice_items[item.id] = item.model_copy(update={"status": "active"})
    llm = RecordingModel()
    decider = SimpleNamespace(provider_name="openrouter_decider", model="fake",
                              settings=SimpleNamespace(price_per_million_input=0.02), decide=mock.Mock())
    assert held.item_id not in {row.id for row in candidate_items(vault)}
    assert ORDINARY in {row.id for row in candidate_items(vault)}
    for dry_run in (True, False):
        report = run_method_phrasing(vault, judge=judge, item_ids=[held.item_id], propose=True,
                                    dry_run=dry_run, clients={"llm": llm, "decider": decider})
        assert report["items"] == 0
        assert not report.get("repairs") and not report.get("flagged") and not report.get("heuristic_flags")
    assert not llm.prompts and not decider.decide.called


def test_tui_keeps_a_held_draft_and_retries_automatic_grading_without_showing_the_key(tmp_path, monkeypatch):
    import asyncio

    from textual.app import App
    from textual.widgets import Button

    from learnloop.attempts.attempts import AttemptDraft
    from learnloop.content.sources.exam_material import HELD_GRADING_UNAVAILABLE
    from learnloop.scheduling.scheduler import ScheduledItem
    from learnloop.tui.screens.feedback import FeedbackScreen
    from learnloop.tui.state import TuiState
    from tests.tui_helpers import wait_for_feedback_result

    held = make_held("opened", tmp_path, monkeypatch)
    vault = held.lesson.vault()
    item = vault.practice_items[held.item_id]
    state = TuiState(vault.root, vault, held.lesson.repository)
    scheduled = ScheduledItem(item.id, item.learning_object_id, 1, {}, None, "short_answer", [])
    draft = AttemptDraft(practice_item_id=item.id, learner_answer_md="My kept draft", submission_id="tui-held")
    grader = {"ready": False}
    monkeypatch.setattr(FeedbackScreen, "_grading_provider", lambda self: (
        "fake", SimpleNamespace(ready=grader["ready"]), held.lesson.fake if grader["ready"] else None))

    def attempts() -> list:
        return held.lesson.rows("SELECT submission_id FROM practice_attempts WHERE practice_item_id = ?", (item.id,))

    def shown(feedback) -> str:
        return " ".join(str(widget.render()) for widget in feedback.query("*") if hasattr(widget, "render"))

    async def try_again(pilot, feedback, grading):
        # The learner's own door: the screen's button starts the grading worker; wait on that work.
        with mock.patch("learnloop.tui.screens.feedback.complete_attempt_with_ai_required", grading):
            feedback.query_one("#grade-button", Button).press()
            result = await wait_for_feedback_result(pilot, feedback, started=lambda: grading.called)
        assert grading.call_count == 1
        return result

    async def scenario():
        feedback = FeedbackScreen(state, scheduled, draft)
        app = App()
        async with app.run_test() as pilot:
            await app.push_screen(feedback)
            await pilot.pause()
            # No grader: no self-grade form, no key or rubric, the draft kept.
            for widget in ("#expected-answer", "#rubric", "#criterion-correctness", "#confidence-input"):
                assert not feedback.query(widget), widget
            assert str(feedback.query_one("#grade-button", Button).label) == "Try again"
            assert HELD_GRADING_UNAVAILABLE in str(feedback.query_one("#grading-status").render())
            assert held.key not in shown(feedback)
            assert feedback.draft == draft and not feedback.graded and attempts() == []
            # The grader times out mid-call: still no self-grade and nothing recorded.
            grader["ready"] = True
            assert await try_again(pilot, feedback, mock.Mock(side_effect=TimeoutError)) is None
            assert not feedback.graded and feedback.draft == draft and attempts() == []
            assert HELD_GRADING_UNAVAILABLE in str(feedback.query_one("#grading-status").render())
            assert held.key not in shown(feedback)
            # It answers: the same submission is graded once, and the key is still not on the screen.
            result = await try_again(pilot, feedback, mock.Mock(side_effect=commit_with_fake_grader))
            assert result is not None and feedback.graded
            assert attempts() == [(draft.submission_id,)]
            assert held.key not in str(feedback.query_one("#worked-answer").render())

    asyncio.run(scenario())


def test_planted_candidates_and_prompt_exclude_live_held_item(held):
    from learnloop.diagnosis.offline_review.planted import candidate_items, scenario_request

    vault = held.lesson.vault()
    lo_id = vault.practice_items[held.item_id].learning_object_id
    assert held.item_id not in {item.id for item in candidate_items(vault, lo_id)}
    prompt, allowed = scenario_request(vault, "changed_cause", lo_id)
    assert held.item_id not in allowed and held.key not in prompt
    assert ORDINARY in allowed


def test_mid_call_timeout_is_retryable_without_self_grade(tmp_path, monkeypatch):
    held = make_held("opened", tmp_path, monkeypatch)
    ctx = sidecar(held.lesson)
    session = rpc(ctx, "start_session", {"energy": "medium"})["result"]["sessionId"]
    params = {"session_id": session, "practice_item_id": held.item_id, "submission_id": "retry-held",
              "answer_md": "My draft", "attempt_type": "independent_attempt", "hints_used": 0}
    with mock.patch("learnloop_sidecar.handlers.practice.ready_grading_provider",
                    return_value=("fake", SimpleNamespace(ready=True), object())), mock.patch(
                        "learnloop_sidecar.handlers.practice.complete_attempt_with_ai_required", side_effect=TimeoutError):
        response = rpc(ctx, "submit_attempt", params)
    assert code(response) == "grading_unavailable_held", response
    assert response["error"]["data"]["retryable"] is True
    assert held.lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (held.item_id,)) == [(0,)]
    with mock.patch("learnloop_sidecar.handlers.practice.ready_grading_provider",
                    return_value=("fake", SimpleNamespace(ready=True), held.lesson.fake)), mock.patch(
                        "learnloop_sidecar.handlers.practice.complete_attempt_with_ai_required",
                        side_effect=commit_with_fake_grader):
        result = rpc(ctx, "submit_attempt", params)
    assert "result" in result, result
    assert held.lesson.rows("SELECT submission_id FROM practice_attempts WHERE practice_item_id = ?",
                            (held.item_id,)) == [("retry-held",)]


def _released_exam_item(tmp_path, monkeypatch):
    """The exam item with its pool released (no hold), and a function that reserves it again (the hold begins)."""

    held = make_held("exam", tmp_path, monkeypatch)
    repository = held.lesson.repository
    [(goal_id,)] = held.lesson.rows("SELECT goal_id FROM exam_pool_items WHERE practice_item_id = ?", (held.item_id,))
    repository.release_exam_pool(goal_id)

    def reserve() -> None:
        repository.insert_exam_pool_items([{"id": "epi_again", "goal_id": goal_id, "practice_item_id": held.item_id,
                                            "reserved_at": "2026-11-01T00:00:00Z"}])

    return held, reserve


def test_method_phrasing_sends_nothing_of_an_item_held_after_selection(tmp_path, monkeypatch):
    from learnloop.content.proposals.method_phrasing import run_method_phrasing
    from learnloop.content.sources.exam_material import held_item

    held, reserve = _released_exam_item(tmp_path, monkeypatch)
    assert held_item(held.lesson.repository, held.item_id) is None
    llm = RecordingModel()
    polls = []

    def cancelled() -> bool:
        # The run polls before each item: the exam pool is reserved after the item was selected.
        if not polls:
            reserve()
        polls.append(1)
        return False

    report = run_method_phrasing(held.lesson.vault(), judge="llm", item_ids=[held.item_id], propose=True,
                                 cancelled=cancelled, clients={"llm": llm})
    assert polls and held_item(held.lesson.repository, held.item_id) == "exam"
    assert llm.prompts == []
    assert report["items"] == 0 and not report["repairs"] and not report["flagged"]


def test_the_rubric_writer_refuses_an_item_held_after_the_deciders_reading(tmp_path, monkeypatch):
    from learnloop.content.proposals.method_phrasing import run_method_phrasing

    held, reserve = _released_exam_item(tmp_path, monkeypatch)
    llm = RecordingModel()

    def decide(state, questions, *, purpose):
        # The Decider flags every criterion; the hold begins before the writer's call for the same item.
        reserve()
        return SimpleNamespace(answers={key: SimpleNamespace(choice="method", probabilities={"method": 0.99})
                                        for key in questions})

    decider = SimpleNamespace(provider_name="openrouter_decider", model="fake",
                              settings=SimpleNamespace(price_per_million_input=0.02), decide=mock.Mock(side_effect=decide))
    report = run_method_phrasing(held.lesson.vault(), judge="decider", item_ids=[held.item_id], propose=True,
                                 clients={"llm": llm, "decider": decider})
    assert decider.decide.called and llm.prompts == []
    assert report["items"] == 0 and not report["repairs"] and not report["flagged"]


def test_a_planted_prompt_built_before_its_item_became_held_is_never_sent_or_paid_for(tmp_path, monkeypatch):
    import sqlite3
    from contextlib import closing

    from learnloop.diagnosis.offline_review import runner
    from learnloop.diagnosis.offline_review.runner import ReviewOptions
    from tests.diagnose_review_helpers import _run
    from tests.diagnosis_fakes import ReviewFakeClient
    from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history

    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, repository = seed_history(paths)
    built: list[tuple[str, set[str]]] = []
    real_request = runner.scenario_request

    def hold_once_the_prompt_is_built(*args, **kwargs):
        prompt, allowed = real_request(*args, **kwargs)
        if not built:
            # The first scenario's prompt is built from items nothing held; then an exam reserves one of them.
            held_id = sorted(allowed)[0]
            repository.insert_exam_pool_items([{"id": "epi_after", "goal_id": "goal_after", "practice_item_id": held_id,
                                                "reserved_at": "2026-11-01T00:00:00Z"}])
            built.append((held_id, allowed))
        return prompt, allowed

    monkeypatch.setattr(runner, "scenario_request", hold_once_the_prompt_is_built)
    options = ReviewOptions(sample_size=4, arms=("b",), planted_per_shape=1, generate_planted=True, judge=False,
                            sweep=False, joint_repeat=False, repeat_subset=0, probes=False)
    client, result = _run(paths, vault, tmp_path / "run", client=ReviewFakeClient(), options=options)
    assert result["status"] == "complete"
    [(held_id, _allowed)] = built
    scenarios = [prompt for purpose, prompt in zip(client.calls, client.prompts, strict=True) if purpose == "diagnosis_planted_scenario"]
    assert scenarios and not [prompt for prompt in scenarios if held_id in prompt]
    with closing(sqlite3.connect(tmp_path / "run" / "scratch.sqlite")) as connection:
        [(receipts,)] = connection.execute("SELECT COUNT(*) FROM review_calls WHERE stage = 'planted'").fetchall()
    # One paid-call receipt per request sent: none for the refused one.
    assert receipts == len(scenarios)
    assert [row for row in result["manifest"]["notes"]["planted_rejected"] if held_id in row["detail"]]


def _recording_ladder(monkeypatch):
    """The key ladder's model boundary, recorded: the reference (key) and statement it would send."""

    from learnloop.content.authoring import source_exercise_import as imports

    sent: list[str] = []

    def ladder(*args, **kwargs):
        sent.extend([kwargs["stem"], kwargs["reference"]])
        return imports.LadderResult("model_answer", "skipped", skip_reason="recording double")

    def solution(*args, **kwargs):
        sent.append(kwargs["statement"])
        return {"status": "none", "reason": "recording double"}

    monkeypatch.setattr(imports, "run_key_ladder", ladder)
    monkeypatch.setattr(imports, "find_book_solution", solution)
    return sent


def test_key_verification_sends_nothing_of_a_held_item(held, monkeypatch):
    from learnloop.content.authoring.source_exercise_import import HELD_FOR_ASSESSMENT, verify_item_key

    sent = _recording_ladder(monkeypatch)
    root, repository = held.lesson.paths.root, held.lesson.repository
    result = verify_item_key(root, repository, held.item_id, trigger="edit")
    assert result["skip_reason"] == HELD_FOR_ASSESSMENT and result["check_id"] is None
    assert sent == []
    # An ordinary item's key still goes to the ladder.
    verify_item_key(root, repository, ORDINARY, trigger="edit")
    assert sent


def test_a_pending_import_check_on_a_held_item_waits_for_the_hold_to_end(held, monkeypatch):
    from learnloop.clock import utc_now_iso
    from learnloop.content.authoring import source_exercise_import as imports
    from learnloop.db.stores.judgment_claims import CLAIMED
    from learnloop.db.stores.source_service import import_row, insert_import
    from learnloop.vault.hashes import reference_content_hash

    sent = _recording_ladder(monkeypatch)
    root, repository = held.lesson.paths.root, held.lesson.repository
    content_hash = reference_content_hash(held.lesson.vault().practice_items[held.item_id])
    pending = {"content_hash": content_hash, "trigger": "background"}
    with repository.connection() as connection:
        insert_import(connection, id="sei_held", created_at=utc_now_iso(), caller="reader", extraction_id="ext_x",
                      span_ids=["b1"], status="written", practice_item_id=held.item_id, content_hash=content_hash,
                      key_status="checking", verification={"pending_check": pending})
    assert imports.resume_import(root, repository, "sei_held")["action"] == imports.HELD_FOR_ASSESSMENT
    assert sent == []
    with repository.connection() as connection:
        assert import_row(connection, "sei_held")["verification"]["pending_check"] == pending
    # Not dropped and not left claimed: the next recovery finds it, and its claim is free.
    assert "sei_held" in imports.pending_import_checks(repository)
    status, claim = imports.claim_check(repository, "sei_held", content_hash)
    assert status == CLAIMED
    imports.release_check(repository, claim)


def test_a_pending_import_check_on_an_item_held_for_good_ends_not_verified(tmp_path, monkeypatch):
    from datetime import timedelta

    from learnloop.attempts.reveal_ledger import record_reveal_strict
    from learnloop.clock import FrozenClock, utc_now_iso
    from learnloop.content.authoring import source_exercise_import as imports
    from learnloop.db.stores.source_service import import_row, insert_import
    from learnloop.followup_serve import delayed_access
    from learnloop.vault.hashes import reference_content_hash

    held = make_held("published", tmp_path, monkeypatch)
    # Exposed before its answer: the check is withdrawn, so it is held for good (never served or answered again).
    record_reveal_strict(held.lesson.repository, practice_item_id=ORDINARY, source_kind="tutor_answer", amount=1.0,
                         learning_object_id="lo_eigen", basis="test",
                         clock=FrozenClock(held.clock.now() - timedelta(hours=1)))
    from learnloop.followup_serve import identity
    from learnloop.scheduling import lesson_delayed

    assert lesson_delayed.serve_refusal(held.lesson.repository, held.item_id, clock=held.clock) \
        == identity.GENERATED_PROBE_CLOSED
    assert delayed_access.access(held.lesson.repository, held.item_id) == delayed_access.WITHDRAWN
    sent = _recording_ladder(monkeypatch)
    root, repository = held.lesson.paths.root, held.lesson.repository
    content_hash = reference_content_hash(held.lesson.vault().practice_items[held.item_id])
    with repository.connection() as connection:
        insert_import(connection, id="sei_for_good", created_at=utc_now_iso(), caller="reader", extraction_id="ext_x",
                      span_ids=["b1"], status="written", practice_item_id=held.item_id, content_hash=content_hash,
                      key_status="checking", verification={"pending_check": {"content_hash": content_hash,
                                                                              "trigger": "background"}})
    assert imports.resume_import(root, repository, "sei_for_good")["action"] == imports.NOT_VERIFIED_HELD
    assert sent == []
    with repository.connection() as connection:
        row = import_row(connection, "sei_for_good")
    # A terminal, visible state: not verified, and why; never pending again, and the key was never checked.
    assert "pending_check" not in row["verification"]
    assert (row["key_status"], row["reason"]) == ("model_answer", imports.NOT_VERIFIED_HELD)
    assert "sei_for_good" not in imports.pending_import_checks(repository, include_held=True)


def test_an_offline_review_never_targets_or_probes_an_item_an_assessment_holds(tmp_path):
    import sqlite3
    from contextlib import closing

    from learnloop.diagnosis.offline_review.probes import is_reference_bearing
    from learnloop.diagnosis.offline_review.runner import ReviewOptions, eligible_attempts
    from tests.diagnose_review_helpers import _run
    from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history

    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, repository = seed_history(paths)
    eligible = eligible_attempts(vault, repository)
    # An item with model-graded attempts the review would target and probe, then held for an exam: membership, not
    # how its attempts were graded, keeps it out (an interrupted exam finish leaves exactly this shape).
    item_id = next(str(row["practice_item_id"]) for row in eligible
                   if is_reference_bearing(vault.practice_items[str(row["practice_item_id"])]))
    repository.insert_exam_pool_items([{"id": "epi_review", "goal_id": "goal_review", "practice_item_id": item_id,
                                        "reserved_at": "2026-11-01T00:00:00Z"}])
    options = ReviewOptions(sample_size=len(eligible), arms=("b",), planted_per_shape=0, generate_planted=False,
                            judge=False, sweep=False, joint_repeat=False, repeat_subset=0, probe_items=len(eligible))
    client, result = _run(paths, vault, tmp_path / "run", options=options)
    assert result["status"] == "complete"
    with closing(sqlite3.connect(tmp_path / "run" / "scratch.sqlite")) as connection:
        targets = {row[0] for row in connection.execute("SELECT practice_item_id FROM review_targets")}
        probed = {row[0] for row in connection.execute("SELECT practice_item_id FROM review_probes")}
    assert targets and probed and item_id not in targets | probed
    key = str(vault.practice_items[item_id].expected_answer)
    assert not [prompt for prompt in client.prompts if item_id in prompt or key in prompt]


def test_the_pfc_report_and_the_valid_alternative_suite_never_take_a_held_item(held, tmp_path):
    from learnloop.diagnosis.split.pfc_report import plan_pfc
    from learnloop.ops.embedding_compare import CompareRequest, ValidAlternativeSuite

    vault = held.lesson.vault()
    # Both read every reference-bearing item of the vault (no attempt needed): give each item a family, as the
    # suite requires one.
    for item_id, item in list(vault.practice_items.items()):
        vault.practice_items[item_id] = item.model_copy(update={"family_id": f"fam_{item_id}", "status": "active"})
    planned = plan_pfc(vault, held.lesson.repository, max_items=100)["items"]
    assert held.item_id not in planned and ORDINARY in planned
    suite = ValidAlternativeSuite().load(vault, CompareRequest(suite="valid_alternative", output_dir=tmp_path,
                                                               max_items=100))
    loaded = {row.item_id for row in suite.items}
    assert held.item_id not in loaded and ORDINARY in loaded


def test_the_rung_backfill_sends_nothing_of_a_held_item(held):
    from learnloop.curriculum.rung_backfill import backfill_item_rungs
    from tests.assessment_hold_helpers import Stopped

    item = held.lesson.vault().practice_items[held.item_id]
    # Without the class it would be classified: active, with no rung metadata.
    assert item.status == "active" and not (item.capability and item.task_features)
    model = RecordingModel()
    with pytest.raises(Stopped):
        backfill_item_rungs(held.lesson.paths.root, held.lesson.repository, model, dry_run=True)
    assert model.prompts and not [prompt for prompt in model.prompts if held.key in prompt or held.item_id in prompt]


def test_a_diagnostic_authoring_context_carries_no_held_source_item(held):
    from learnloop.content.proposals.proposals import build_diagnostic_authoring_context

    vault = held.lesson.vault()

    def context(item_id: str) -> str:
        need = {"id": "need_after_a_miss", "practice_item_id": item_id,
                "learning_object_id": vault.practice_items[item_id].learning_object_id}
        return repr(build_diagnostic_authoring_context(vault, held.lesson.repository, need))

    assert held.key not in context(held.item_id) and held.item_id not in context(held.item_id)
    assert vault.practice_items[ORDINARY].prompt[:40] in context(ORDINARY)


def test_an_authoring_request_lists_no_held_item_among_the_existing_ones(held):
    from learnloop.content.proposals.proposals import generate_authoring_proposal
    from tests.assessment_hold_helpers import Stopped

    model = RecordingModel()
    with pytest.raises(Stopped):
        generate_authoring_proposal(held.lesson.paths.root, model, instructions="Write one more question.")
    [prompt] = model.prompts
    assert ORDINARY in prompt
    assert held.item_id not in prompt and held.key not in prompt


@pytest.mark.parametrize("which", ["target", "history"])
def test_a_resumed_offline_review_sends_nothing_of_a_planted_case_whose_item_became_held(tmp_path, which):
    import json
    import sqlite3
    from contextlib import closing

    from learnloop.diagnosis.offline_review.runner import ReviewOptions
    from tests.diagnose_review_helpers import _run
    from tests.diagnosis_fakes import ReviewFakeClient
    from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history

    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, repository = seed_history(paths)
    run = tmp_path / "run"
    options = ReviewOptions(sample_size=4, arms=("b",), planted_per_shape=1, generate_planted=True, judge=True,
                            sweep=False, joint_repeat=False, repeat_subset=0, probe_items=0)
    state = {"cancel": False}

    def interrupt_after_the_first_case(purpose, _prompt):
        if purpose == "diagnosis_planted_scenario":
            state["cancel"] = True  # the next admission is refused: one case is checkpointed, none graded
        return False

    first = ReviewFakeClient(fail_when=interrupt_after_the_first_case)
    _client, interrupted = _run(paths, vault, run, client=first, options=options, cancelled=lambda: state["cancel"])
    assert interrupted["status"] == "cancelled"

    def scratch(sql: str, params=()):
        with closing(sqlite3.connect(run / "scratch.sqlite")) as connection:
            return connection.execute(sql, params).fetchall()

    [(target_attempt, history_json)] = scratch("SELECT target_attempt_id, history_json FROM review_planted_cases")
    case = json.loads(history_json)
    target_item = case["target"]["practice_item_id"]
    history_items = {row["practice_item_id"] for row in case["history"]} - {target_item}
    item_id = target_item if which == "target" else sorted(history_items)[0]
    assert scratch("SELECT COUNT(*) FROM review_blind_grades") == [(0,)]
    # The hold begins while the run is stopped: reserving an exam pool changes no vault file, so the resume is
    # accepted as the same run.
    repository.insert_exam_pool_items([{"id": "epi_resume", "goal_id": "goal_resume", "practice_item_id": item_id,
                                        "reserved_at": "2026-11-01T00:00:00Z"}])
    calls_before = scratch("SELECT COUNT(*) FROM review_calls")[0][0]
    client, resumed = _run(paths, vault, run, client=ReviewFakeClient(), options=options)
    assert resumed["status"] == "complete"
    # The case's synthetic answers are its own text: no prompt carries one (the held item's key text is shared with
    # another item of this vault).
    answers = [row["learner_answer_md"] for row in (*case["history"], case["target"])]
    assert client.prompts and not [prompt for prompt in client.prompts if any(answer in prompt for answer in answers)]
    # Nothing of the held case was admitted: no paid-call receipt names its target, and it has no grade or diagnosis.
    held_targets = {row[0] for row in scratch("SELECT id FROM review_targets WHERE practice_item_id = ?", (item_id,))}
    held_targets.add(target_attempt)
    receipts = scratch(f"SELECT subject_id FROM review_calls LIMIT -1 OFFSET {calls_before}")
    assert receipts and not held_targets & {row[0] for row in receipts}
    assert not scratch("SELECT attempt_id FROM review_blind_grades WHERE attempt_id = ?", (target_attempt,))
    assert not scratch("SELECT id FROM review_diagnoses WHERE target_id = ?", (target_attempt,))
    assert item_id in json.dumps(resumed["manifest"]["notes"].get("held_targets"))


def test_an_exam_answer_awaiting_its_pools_release_shows_nothing_of_the_item_by_its_attempt_id(tmp_path, monkeypatch):
    from tests.assessment_hold_helpers import exam_answer_awaiting_release, sidecar

    held = make_held("exam", tmp_path, monkeypatch)
    attempt_id = exam_answer_awaiting_release(held)
    repository = held.lesson.repository
    repository.upsert_attempt_feedback_metadata(
        attempt_id=attempt_id, grading_source="ai", feedback_md="Answer matches the expected answer",
        repair_suggestions=[{"id": "held_repair", "operator": "targeted_repair", "answer_reveal_budget": 0.4}])
    before = repository.fetch_attempt_feedback_metadata(attempt_id)
    reveals_before = repository.reveal_events(practice_item_id=held.item_id)
    assert before["shown_count"] == 0 and before["first_shown_at"] is None and before["last_shown_at"] is None
    assert not [row for row in reveals_before if row.get("attempt_id") == attempt_id]
    ctx = sidecar(held.lesson)
    feedback = rpc(ctx, "get_feedback", {"attempt_id": attempt_id})["result"]
    assert repository.fetch_attempt_feedback_metadata(attempt_id) == before
    assert repository.reveal_events(practice_item_id=held.item_id) == reveals_before
    attempt = rpc(ctx, "get_attempt", {"attempt_id": attempt_id})["result"]
    inspected = rpc(ctx, "inspect_entity", {"id": attempt_id})["result"]
    for shown in (feedback, attempt, inspected):
        # The key, the question (an exam's is shown only in its sitting), the criteria and the feedback.
        assert held.key not in str(shown) and "Answer matches the expected answer" not in str(shown)
    # The safe fields stay: whose answer it is, what was written, and why the rest waits.
    assert feedback["attemptId"] == attempt_id and feedback["learnerAnswerMd"] == "My exam answer."
    assert feedback["assessmentHold"] == {"kind": "exam"} and feedback["answeredCriteria"] == []
    # A door that would act on the attempt is refused until the pool is released.
    assert code(rpc(ctx, "record_answer_display", {"attempt_id": attempt_id, "display_id": "display_1"})) \
        == "assessment_held"
    [(goal_id,)] = held.lesson.rows("SELECT goal_id FROM exam_pool_items WHERE practice_item_id = ?", (held.item_id,))
    repository.release_exam_pool(goal_id, clock=held.clock)
    released = rpc(ctx, "get_feedback", {"attempt_id": attempt_id})["result"]
    assert held.key in str(released["answeredExpectedAnswer"])
    opened = repository.fetch_attempt_feedback_metadata(attempt_id)
    assert opened["shown_count"] == 1
    assert opened["first_shown_at"] and opened["last_shown_at"] == opened["first_shown_at"]
    reveals_after = repository.reveal_events(practice_item_id=held.item_id)
    [charge] = [row for row in reveals_after if row not in reveals_before]
    assert (charge["attempt_id"], charge["source_kind"], charge["amount"], charge["basis"]) == (
        attempt_id, "repair_display", 0.4, "repair_display:held_repair")
    rpc(ctx, "get_feedback", {"attempt_id": attempt_id})
    assert repository.fetch_attempt_feedback_metadata(attempt_id)["shown_count"] == 2
    assert repository.reveal_events(practice_item_id=held.item_id) == reveals_after


def test_a_delayed_checks_answered_attempt_shows_its_feedback(tmp_path, monkeypatch):
    from tests.assessment_hold_helpers import sidecar
    from tests.teacher_te6_helpers import answer_check

    held = make_held("opened", tmp_path, monkeypatch)
    attempt_id = answer_check(held.lesson, held.item_id, held.clock)
    ctx = sidecar(held.lesson)
    # Its membership ended with its answer: the feedback shows the key it was graded against.
    feedback = rpc(ctx, "get_feedback", {"attempt_id": attempt_id})["result"]
    assert held.key in str(feedback["answeredExpectedAnswer"]) and feedback.get("assessmentHold") is None
    assert held.key in str(rpc(ctx, "get_attempt", {"attempt_id": attempt_id})["result"])
