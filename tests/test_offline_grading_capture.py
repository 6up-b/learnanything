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


@pytest.mark.parametrize("joint", [False, True])
def test_offline_repair_audit_survives_failed_reread(tmp_path, monkeypatch, joint):
    import json
    from learnloop.ai.errors import AIInterrupted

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
    record.pop("input_capture_id")
    with run._write() as connection:
        connection.execute("UPDATE review_blind_grades SET record_json = ?", (json.dumps(record),))
    original = client.complete

    def interrupted(*args, **kwargs):
        raise AIInterrupted("stop reread")

    monkeypatch.setattr(client, "complete", interrupted)
    with pytest.raises(AIInterrupted):
        grade()
    saved = run._rows("review_blind_grades")[0]
    assert saved["status"] == "failed"
    assert saved["record"]["capture_repairs"][0]["reason"] == "capture_missing"
    monkeypatch.setattr(client, "complete", original)
    repaired = grade()
    assert repaired["capture_repairs"] == saved["record"]["capture_repairs"]


@pytest.mark.parametrize("damage", ["missing", "selection"])
def test_completed_offline_diagnosis_is_validated_and_repair_is_durable(tmp_path, monkeypatch, damage):
    import json
    from learnloop.ai.errors import AIInterrupted
    from tests.diagnose_review_helpers import _run
    from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history

    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, _ = seed_history(paths)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    options = ReviewOptions(sample_size=1, planted_per_shape=0, repeat_subset=0, arms=("e",), probe_items=0)
    client, result = _run(paths, vault, tmp_path / "run", options=options)
    assert result["status"] == "complete"
    spend = ReviewSpend(CAPS, config=vault.config)
    spend.register("diagnosis", client)
    run = ReviewRun(vault, tmp_path / "run", options, ReviewClients(diagnosis=client), spend)
    run.open(paths.sqlite_path)
    with run._write() as connection:
        if damage == "missing":
            connection.execute("UPDATE review_context_receipts SET retrieval_json = json_remove(retrieval_json, '$.input_capture_id')")
        else:
            connection.execute("UPDATE review_context_receipts SET retrieval_json = json_set(retrieval_json, '$.input_capture_selection[0].fragments[0]', 'absent.md')")
    original = client._diagnosis

    def interrupted(*args, **kwargs):
        raise AIInterrupted("stop diagnosis reread")

    monkeypatch.setattr(client, "_diagnosis", interrupted)
    with pytest.raises(AIInterrupted):
        run.stage_diagnoses()
    saved = run._rows("review_diagnoses")[0]
    repairs = saved["validation_report"]["capture_repairs"]
    assert repairs[0]["reason"] == ("capture_missing" if damage == "missing" else "capture_selection_invalid")
    monkeypatch.setattr(client, "_diagnosis", original)
    run.stage_diagnoses()
    repaired = run._rows("review_diagnoses")[0]
    assert repaired["status"] == "completed"
    assert repaired["validation_report"]["capture_repairs"] == repairs
    with run.repository.connection() as connection:
        receipt = json.loads(connection.execute("SELECT retrieval_json FROM review_context_receipts WHERE diagnosis_id = ?",
                                                (repaired["id"],)).fetchone()[0])
        assert input_captures.require(connection, receipt["input_capture_id"])
