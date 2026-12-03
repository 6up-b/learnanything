"""Offline grading retains request captures in its existing scratch checkpoints."""

import pytest

from learnloop.ai.review_spend import ReviewSpend
from learnloop.db.stores import input_captures
from learnloop.diagnosis.offline_review.runner import ReviewRun, ReviewClients, ReviewOptions
from learnloop import input_capture as capture
from tests.diagnose_review_helpers import CAPS
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.split_live_helpers import split_vault


@pytest.mark.parametrize("joint", [False, True])
@pytest.mark.parametrize("prepared", [False, True])
def test_offline_grade_checkpoint_carries_capture_without_changing_predecessor(tmp_path, monkeypatch, joint, prepared):
    paths, vault, _ = split_vault(tmp_path, seed=False)
    if prepared:
        monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = ProvenanceFake()
    spend = ReviewSpend(CAPS, config=vault.config)
    spend.register("grading", client)
    run = ReviewRun(vault, tmp_path / "run", ReviewOptions(), ReviewClients(grading=client), spend)
    run.open(paths.sqlite_path)
    item = vault.practice_items["pi_svd_compute_001"]
    args = dict(attempt_id="offline-attempt", item=item, answer="wrong", purpose="test", stage="grades")
    if joint:
        _, record = run.joint_grade(**args, prior=[])
    else:
        record = run.blind_grade(**args)
    assert record
    calls = list(client.calls)
    if joint:
        _, again = run.joint_grade(**args, prior=[])
    else:
        again = run.blind_grade(**args)
    assert again == record
    assert client.calls == calls
    with run.repository.connection() as connection:
        if prepared:
            frozen = input_captures.require(connection, record["input_capture_id"])
            assert frozen.owner_id == "offline-attempt"
            assert frozen.owner_revision.startswith(run.run_id)
        else:
            assert "input_capture_id" not in record
            assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_planted_joint_evaluation_retains_actual_request_capture(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from learnloop.db.repositories import Repository
    from learnloop.diagnosis.diagnostic_augmentation import PlantedDiagnosticCase, run_planted_diagnostic_evaluation
    from learnloop.vault.loader import load_vault
    from tests.helpers import create_basic_vault
    from tests.diagnostic_augmentation_helpers import _SequenceDiagnostician, _proposal

    paths = create_basic_vault(tmp_path / "vault")
    vault, repository = load_vault(paths.root), Repository(paths.sqlite_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    case = PlantedDiagnosticCase(case_key="one", regression_shape="exhibit", practice_item_id="pi_svd_define_001",
                                 learner_trace_md="A = U Sigma V wrong", should_abstain=False)
    client = _SequenceDiagnostician([_proposal("placeholder")])
    result = run_planted_diagnostic_evaluation(vault, repository, generator_client=SimpleNamespace(provider_name="generator", model="gpt-5"),
                                               diagnostician_client=client, cases=[case], sample_count=1,
                                               personas_pre_generated=True)
    assert result.cases
    with repository.connection() as connection:
        rows = connection.execute("SELECT id FROM diagnosis_input_captures WHERE purpose = 'grading_request'").fetchall()
        assert rows


@pytest.mark.parametrize("joint", [False, True])
def test_unbound_offline_checkpoint_is_reread_and_repair_recorded(tmp_path, monkeypatch, joint):
    import json

    paths, vault, _ = split_vault(tmp_path, seed=False)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = ProvenanceFake()
    spend = ReviewSpend(CAPS, config=vault.config)
    spend.register("grading", client)
    run = ReviewRun(vault, tmp_path / "run", ReviewOptions(), ReviewClients(grading=client), spend)
    run.open(paths.sqlite_path)
    args = dict(attempt_id="offline-attempt", item=vault.practice_items["pi_svd_compute_001"], answer="wrong",
                purpose="test", stage="grades")

    def grade():
        return run.joint_grade(**args, prior=[])[1] if joint else run.blind_grade(**args)

    record = grade()
    old = record.pop("input_capture_id")
    with run._write() as connection:
        connection.execute("UPDATE review_blind_grades SET record_json = ? WHERE attempt_id = ?",
                           (json.dumps(record), "offline-attempt"))
    calls = len(client.calls)
    again = grade()
    assert len(client.calls) > calls
    assert again["capture_repairs"][0]["reason"] == "capture_missing"
    assert again["input_capture_id"] == old


@pytest.mark.parametrize("prepared", [False, True])
def test_offline_diagnosis_receipts_retain_captures(tmp_path, monkeypatch, prepared):
    import json
    from learnloop.db.repositories import Repository
    from tests.diagnose_review_helpers import _run
    from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history

    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, _ = seed_history(paths)
    if prepared:
        monkeypatch.setattr(capture, "enabled", lambda vault: True)
    options = ReviewOptions(sample_size=1, planted_per_shape=0, repeat_subset=0, arms=("b", "e"), probe_items=0)
    _, result = _run(paths, vault, tmp_path / "run", options=options)
    assert result["status"] == "complete"
    repository = Repository(tmp_path / "run" / "scratch.sqlite")
    with repository.connection() as connection:
        rows = connection.execute("SELECT retrieval_json FROM review_context_receipts").fetchall()
        assert rows
        for row in rows:
            receipt = json.loads(row[0])
            if prepared:
                frozen = input_captures.require(connection, receipt["input_capture_id"])
                assert frozen.owner_kind == "diagnosis_job"
                assert "input_capture_selection" in receipt
            else:
                assert "input_capture_id" not in receipt
                assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0
