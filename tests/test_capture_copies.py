"""Deterministic materialization carries the captured inputs of its text origins."""

import pytest

from learnloop.db.stores import input_captures
from learnloop import input_capture as capture
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.split_live_helpers import at, drain_jobs, split_vault, submit


@pytest.mark.parametrize("prepared", [False, True])
def test_hypothesis_materialization_keeps_original_captures(tmp_path, monkeypatch, prepared):
    _, vault, repository = split_vault(tmp_path, seed=False)
    if prepared:
        monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = ProvenanceFake()
    submit(vault, repository, client, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        rows = connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'hypothesis'").fetchall()
        assert rows
        if prepared:
            for row in rows:
                frozen = input_captures.require(connection, row[0])
                assert frozen.owner_kind == "deterministic_copy"
                assert frozen.record.inputs.answers
        else:
            assert all(row[0] is None for row in rows)
            assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_same_text_version_carries_frozen_reference_without_new_capture(tmp_path, monkeypatch):
    import inspect

    _, vault, repository = split_vault(tmp_path, seed=False)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = ProvenanceFake()
    submit(vault, repository, client, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        row = connection.execute("SELECT record_id, capture_id FROM text_write_provenance WHERE kind = 'hypothesis'").fetchone()
        original = input_captures.require(connection, row[1])
        count = connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0]
    old = repository.causal_hypothesis(row[0])
    args = {key: old[key] for key in inspect.signature(repository.append_causal_hypothesis).parameters if key in old}
    args["status"] = "retired"
    new = repository.append_causal_hypothesis(**args)
    assert new["id"] != old["id"]
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id, capture_selection_json FROM text_write_provenance WHERE kind = 'hypothesis' AND record_id = ?", (new["id"],)).fetchone()
        assert row[0] or row[1]
        assert input_captures.resolve_references(connection, *row) == original.record
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == count


@pytest.mark.parametrize("prepared", [False, True])
def test_authored_correction_keeps_frozen_facet_inputs(tmp_path, monkeypatch, prepared):
    import json
    from learnloop.diagnosis.misconceptions import _authored_correction, _promotion_provenance

    _, vault, repository = split_vault(tmp_path, seed=False)
    if prepared:
        monkeypatch.setattr(capture, "enabled", lambda vault: True)
    target = next(iter(vault.evidence_facets))
    confused = "confused-facet"
    vault.evidence_facets[confused] = vault.evidence_facets[target].model_copy(update={"id": confused})
    vault.evidence_facets[target].claim = "Use the transpose."
    vault.evidence_facets[confused].claim = "Keep the original orientation."
    text, _ = _authored_correction(vault, target, confused)
    candidate = {"id": "candidate", "statement": "A confusion", "learning_object_id": "lo_svd_compute",
                 "target_facet": target, "confused_with_facet": confused}
    _, correction = _promotion_provenance(vault, repository, candidate)
    with repository.connection() as connection:
        if prepared:
            frozen = input_captures.require(connection, correction.capture_id)
            assert json.loads(frozen.rendering_json)["request"]["sha256"] == input_captures.digest(text)
            facets = [fragment for fragment in json.loads(frozen.fragments_json) if fragment["source_kind"] == "facet"]
            assert {fragment["source_id"] for fragment in facets} == {target, confused}
            assert all(fragment["source_revision"] for fragment in facets)
        else:
            assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_replay_refuses_previously_unseen_hypothesis_before_raw_writes(tmp_path, monkeypatch):
    from learnloop.diagnosis import causal_attribution

    _, vault, repository = split_vault(tmp_path, seed=False)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = ProvenanceFake()
    result = submit(vault, repository, client, when=at(1))
    drain_jobs(vault, repository, client)
    tables = ("diagnosis_input_captures", "text_write_provenance", "attempt_diagnoses", "causal_hypotheses")

    def snapshot():
        with repository.connection() as connection:
            return {table: [tuple(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY rowid")]
                    for table in tables}

    before = snapshot()
    assert before["causal_hypotheses"]
    original = causal_attribution._hypothesis_specs

    def missing_version(*args, **kwargs):
        specs, factors = original(*args, **kwargs)
        assert specs
        specs[0] = {**specs[0], "statement": "Previously unseen interpretation"}
        return specs, factors

    monkeypatch.setattr(causal_attribution, "_hypothesis_specs", missing_version)
    with pytest.raises(input_captures.CaptureIntegrityError, match="live repair"):
        with repository.atomic():
            causal_attribution.materialize_causal_episode(vault, repository, attempt_id=result.attempt_id, replay=True)
    assert snapshot() == before
