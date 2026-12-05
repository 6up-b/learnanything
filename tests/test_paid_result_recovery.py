"""A paid grade outlives a failed publication through one mechanism, at every grading door (capture tag).

Each door keeps its paid result under its operation (what a retry names) and the hash of the complete request it
paid for. These tests drive the real doors and read what they PUBLISHED. A restored grade supplies only the model's
output: an unchanged retry pays nothing again, and everything about the submission itself (its timing, instant,
priming) is the retry's, exactly as a first try at that moment would record it. A request that changed (a rubric
criterion's text edited under the same ids, another reasoning effort) never restores the old result, pays once for
the new request and keeps that result, so a second interruption recovers the new one without a third payment; a
response the door's validation refuses is never restored, and the retry asks again.
"""

from __future__ import annotations

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from learnloop.attempts import attempts, input_capture
from learnloop.attempts.attempts import AttemptValidationError
from learnloop.clock import FrozenClock, utc_now_iso
from learnloop.vault.loader import load_vault
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.paid_result_helpers import (
    RejectedThenValid, attempt_row, count, edit_criterion, fails_once, paid_rows, published_request,
)
from tests.split_live_helpers import ReadyRuntime, at, split_vault

ITEM = "pi_svd_compute_001"
SETUP, EDITED = "setup is right.", "setup is right, with the last factor transposed."


def _submit(vault, repository, client, when, *, latency=60, active=30, submission="retry-this-submission"):
    draft = attempts.AttemptDraft(practice_item_id=ITEM, learner_answer_md="A = U Sigma V wrong",
                                  submission_id=submission, latency_seconds=latency, active_seconds=active)
    return attempts.complete_attempt_with_ai_required(vault, repository, draft, runtime=ReadyRuntime(),
                                                       ai_client=client, clock=FrozenClock(when))


def test_an_unchanged_retry_pays_once_and_publishes_the_retry_s_own_timing_and_instant(tmp_path, monkeypatch):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        _submit(vault, repository, client, at(1))
    paid = list(client.calls)
    assert paid and count(paths.sqlite_path, "practice_attempts") == 0
    (first,) = paid_rows(paths.sqlite_path, "practice_submit")
    assert first["state"] == "validated"
    # The retry, a day later, sends its own latency and active time.
    result = _submit(vault, repository, client, at(2), latency=75, active=40)
    assert client.calls == paid
    row = attempt_row(paths.sqlite_path, result.attempt_id)
    assert (row["latency_seconds"], row["active_seconds"]) == (75, 40)
    assert row["created_at"] == utc_now_iso(FrozenClock(at(2))) and row["received_at"] is None
    with repository.connection() as connection:
        dated = {value for (value,) in connection.execute(
            "SELECT created_at FROM grading_evidence WHERE attempt_id = ?", (result.attempt_id,))}
    assert dated == {utc_now_iso(FrozenClock(at(2)))}
    assert published_request(paths.sqlite_path, result.attempt_id) == first["binding"]["request_id"]
    assert [stored["state"] for stored in paid_rows(paths.sqlite_path, "practice_submit")] == ["published"]


def test_an_answer_revealed_between_the_failure_and_the_retry_primes_the_retry(tmp_path, monkeypatch):
    """The retry is admitted as any submit at its moment: the answer was in view by then, so it is primed."""

    from learnloop.attempts.reveal_ledger import record_reveal_strict

    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        _submit(vault, repository, client, at(1))
    paid = list(client.calls)
    item = vault.practice_items[ITEM]
    record_reveal_strict(repository, practice_item_id=ITEM, source_kind="tutor_answer", amount=1.0,
                         learning_object_id=item.learning_object_id, basis="test:reveal", clock=FrozenClock(at(2)))
    result = _submit(vault, repository, client, at(3))
    assert client.calls == paid
    assert attempt_row(paths.sqlite_path, result.attempt_id)["primed"]


def test_a_retry_under_another_reasoning_effort_pays_once_more_and_supersedes_the_kept_grade(tmp_path, monkeypatch):
    from learnloop.ai.execution import requested_reasoning_effort

    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        _submit(vault, repository, client, at(1))
    one_call = len(client.calls)
    with requested_reasoning_effort("high"):
        result = _submit(vault, repository, client, at(2))
    assert len(client.calls) == 2 * one_call
    old, new = paid_rows(paths.sqlite_path, "practice_submit")
    assert (old["state"], new["state"]) == ("superseded", "published")
    assert published_request(paths.sqlite_path, result.attempt_id) == new["binding"]["request_id"]


def test_a_retry_after_the_rubric_changed_under_the_same_ids_pays_once_for_the_new_request(tmp_path, monkeypatch):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        _submit(vault, repository, client, at(1))
    one_call = len(client.calls)
    edit_criterion(paths.root, ITEM, SETUP, EDITED)
    vault = load_vault(paths.root)
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        _submit(vault, repository, client, at(2))
    # The old result answered another request: not restored; the new request is paid for once and kept.
    assert len(client.calls) == 2 * one_call
    old, new = paid_rows(paths.sqlite_path, "practice_submit")
    assert (old["state"], new["state"]) == ("superseded", "validated")
    assert old["request_hash"] != new["request_hash"]
    result = _submit(vault, repository, client, at(3))
    assert len(client.calls) == 2 * one_call
    assert published_request(paths.sqlite_path, result.attempt_id) == new["binding"]["request_id"]
    assert [stored["state"] for stored in paid_rows(paths.sqlite_path, "practice_submit")] == ["superseded",
                                                                                               "published"]


def test_a_response_validation_refuses_is_kept_as_evidence_and_the_retry_asks_again(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = RejectedThenValid()
    with pytest.raises(AttemptValidationError):
        _submit(vault, repository, client, at(1))
    assert count(paths.sqlite_path, "practice_attempts") == 0
    result = _submit(vault, repository, client, at(2))
    assert client.blind_grades == 2
    rejected, kept = paid_rows(paths.sqlite_path, "practice_submit")
    assert (rejected["state"], kept["state"]) == ("rejected", "published")
    assert published_request(paths.sqlite_path, result.attempt_id) == kept["binding"]["request_id"]
    assert published_request(paths.sqlite_path, result.attempt_id) != rejected["binding"]["request_id"]


def test_a_regrade_interrupted_twice_across_a_rubric_edit_recovers_the_new_grade_without_a_third_payment(
        tmp_path, monkeypatch):
    from learnloop.attempts.regrade import regrade_attempt

    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    graded = _submit(vault, repository, client, at(1))

    def regrade(vault, when):
        return regrade_attempt(vault, repository, repository.fetch_practice_attempt(graded.attempt_id),
                               runtime=ReadyRuntime(), client=client, grading_source="ai", clock=FrozenClock(when))

    before = len(client.calls)
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        regrade(vault, at(2))
    one_call = len(client.calls) - before
    edit_criterion(paths.root, ITEM, SETUP, EDITED)
    vault = load_vault(paths.root)
    fails_once(monkeypatch, input_capture, "publish")
    with pytest.raises(RuntimeError, match="publication interrupted"):
        regrade(vault, at(3))
    assert len(client.calls) - before == 2 * one_call
    old, new = paid_rows(paths.sqlite_path, "regrade_blind")
    assert (old["state"], new["state"]) == ("superseded", "validated")
    regrade(vault, at(4))
    assert len(client.calls) - before == 2 * one_call
    assert published_request(paths.sqlite_path, graded.attempt_id) == new["binding"]["request_id"]
    # Its evidence is dated by the regrade that published it.
    with repository.connection() as connection:
        dated = {row[0] for row in connection.execute(
            "SELECT created_at FROM grading_evidence WHERE attempt_id = ? AND agent_run_id = ?",
            (graded.attempt_id, new["binding"]["request_id"]))}
    assert dated == {utc_now_iso(FrozenClock(at(4)))}
    assert [stored["state"] for stored in paid_rows(paths.sqlite_path, "regrade_blind")] == ["superseded",
                                                                                             "published"]


def test_a_lesson_check_grade_is_kept_per_request_and_a_rubric_edit_is_a_new_request(tmp_path):
    from learnloop.teacher import checks as CK

    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    item = vault.practice_items[ITEM]
    CK.grade_answer(vault, repository, client, item=item, attempt_id="lesson-attempt", answer="U Sigma V",
                    clock=FrozenClock(at(1)))
    paid = len(client.calls)
    # The answer's write never committed: the same check, answered again, records the grade it paid for.
    CK.grade_answer(vault, repository, client, item=item, attempt_id="lesson-attempt", answer="U Sigma V",
                    clock=FrozenClock(at(2)))
    assert len(client.calls) == paid
    edit_criterion(paths.root, ITEM, SETUP, EDITED)
    vault = load_vault(paths.root)
    CK.grade_answer(vault, repository, client, item=vault.practice_items[ITEM], attempt_id="lesson-attempt",
                    answer="U Sigma V", clock=FrozenClock(at(3)))
    assert len(client.calls) == 2 * paid
    assert [stored["state"] for stored in paid_rows(paths.sqlite_path, "lesson_check")] == ["superseded",
                                                                                            "validated"]


def test_an_offline_review_grade_whose_row_was_not_written_is_restored_not_paid_again(tmp_path, monkeypatch):
    from learnloop.ai.review_spend import ReviewSpend
    from learnloop.diagnosis.offline_review import runner
    from learnloop.diagnosis.offline_review.runner import ReviewClients, ReviewOptions, ReviewRun
    from tests.diagnose_review_helpers import CAPS

    paths, vault, _ = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    spend = ReviewSpend(CAPS, config=vault.config)
    spend.register("grading", client)
    run = ReviewRun(vault, tmp_path / "run", ReviewOptions(), ReviewClients(grading=client), spend)
    run.open(paths.sqlite_path)
    args = dict(attempt_id="offline-attempt", item=vault.practice_items[ITEM], answer="wrong", purpose="test",
                stage="grades")
    original, left = runner.insert_review_row, [1]

    def grade_row_not_written(connection, table, row, **kwargs):
        # The grade's own row (its publication), not the spend ledger's rows the paid call writes.
        if table == "review_blind_grades" and left:
            left.pop()
            raise RuntimeError("row not written")
        return original(connection, table, row, **kwargs)

    monkeypatch.setattr(runner, "insert_review_row", grade_row_not_written)
    with pytest.raises(RuntimeError, match="row not written"):
        run.blind_grade(**args)
    paid = list(client.calls)
    record = run.blind_grade(**args)
    assert record and client.calls == paid
    assert [stored["state"] for stored in paid_rows(run.scratch_path, "offline_review")] == ["published"]
