"""Deterministic materialization carries the captured inputs of its text origins."""

import pytest

from learnloop.algorithm_versions import (
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG,
    NOT_RIGHT_NOW_ALGORITHM_VERSION as OLD,
)

from learnloop.db.stores import input_captures
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.split_live_helpers import at, drain_jobs, split_vault, submit
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")


@pytest.mark.parametrize("prepared", [False, True])
def test_hypothesis_materialization_keeps_original_captures(tmp_path, monkeypatch, prepared):
    _, vault, repository = split_vault(tmp_path, seed=False, version=(TAG if prepared else OLD))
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

    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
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

    _, vault, repository = split_vault(tmp_path, seed=False, version=(TAG if prepared else OLD))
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

    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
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
    original = repository.append_causal_hypothesis

    def missing_version(*args, **kwargs):
        assert kwargs["statement"]
        return original(*args, **{**kwargs, "statement": "Previously unseen interpretation"})

    monkeypatch.setattr(repository, "append_causal_hypothesis", missing_version)
    with pytest.raises(input_captures.CaptureIntegrityError, match="live repair"):
        with repository.atomic():
            causal_attribution.materialize_causal_episode(vault, repository, attempt_id=result.attempt_id, replay=True)
    assert snapshot() == before


def _history_at_the_tag(tmp_path, *, kept):
    """A diagnosis and its causes written by the predecessor (its call's prompt kept or not), then the upgrade. Kept
    or not, the activation freezes the cause labelled incomplete: its words are not the diagnosis's own text (they
    are bound to no field of a proven origin), and the diagnosis names authored topics whose shown titles no record
    keeps."""

    from learnloop.clock import FrozenClock
    from learnloop.db.repositories import Repository
    from learnloop.ops.upgrades import upgrade
    from tests.diagnosis_input_provenance_helpers import SVD_WRONG
    from tests.helpers import NOW

    paths, vault, repository = split_vault(tmp_path, seed=False, version=OLD)
    client = ProvenanceFake()
    submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    if not kept:
        with repository.connection() as connection:
            connection.execute("UPDATE model_call_receipts SET input_text = NULL WHERE purpose = 'diagnosis'")
            connection.commit()
    assert upgrade(paths.root, to=TAG, clock=FrozenClock(NOW)).upgraded
    from learnloop.vault.loader import load_vault

    repository = Repository(paths.sqlite_path)
    with repository.connection() as connection:
        (row_id, hypothesis_id) = connection.execute(
            "SELECT id, record_id FROM text_write_provenance WHERE kind = 'hypothesis' ORDER BY id").fetchone()
        frozen = input_captures.legacy_for_write(connection, row_id)
    assert not frozen.record.complete and "legacy_copy_text_unbound" in frozen.record.missing
    return load_vault(paths.root), repository, hypothesis_id, frozen


@pytest.mark.parametrize("kept", [True, False])
def test_promoting_a_historical_cause_carries_the_activation_s_frozen_record(tmp_path, kept):
    """Upgrade, then the cause (a projected candidate) is promoted: the belief's statement speaks through the
    capture the activation froze for its origin, keeping every label it was frozen with (never "uncaptured", which
    would lose why)."""

    from learnloop.diagnosis.misconceptions import promote_candidate
    from learnloop.learner_context import captured_write_provenance

    vault, repository, hypothesis_id, frozen = _history_at_the_tag(tmp_path, kept=kept)
    learning_object = repository.causal_hypothesis(hypothesis_id)["learning_object_id"]
    candidate = next(row for row in repository.misconception_candidates_for_learning_object(learning_object)
                     if hypothesis_id in (row.get("causal_hypothesis_ids") or [row["id"]]))
    misconception_id = promote_candidate(vault, repository, candidate,
                                         learning_object=vault.learning_objects[learning_object],
                                         reason="independent_recurrence", clock=None)
    with repository.connection() as connection:
        released = captured_write_provenance(connection, "misconception", misconception_id)
    assert released is not None and not released.complete
    assert not any(reason.startswith("copy_origin_uncaptured") for reason in released.missing)
    assert set(frozen.record.missing) <= set(released.missing)


@pytest.mark.parametrize("kept", [True, False])
def test_a_same_text_version_of_a_historical_cause_carries_the_activation_s_frozen_record(tmp_path, kept):
    import inspect

    from learnloop.learner_context import captured_write_provenance

    _vault, repository, hypothesis_id, frozen = _history_at_the_tag(tmp_path, kept=kept)
    old = repository.causal_hypothesis(hypothesis_id)
    args = {key: old[key] for key in inspect.signature(repository.append_causal_hypothesis).parameters if key in old}
    args["status"] = "retired"
    new = repository.append_causal_hypothesis(**args)
    assert new["id"] != old["id"]
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id, capture_selection_json FROM text_write_provenance "
                                 "WHERE kind = 'hypothesis' AND record_id = ?", (new["id"],)).fetchone()
        assert input_captures.resolve_references(connection, *row) == frozen.record
        released = captured_write_provenance(connection, "hypothesis", new["id"])
    assert not released.complete and set(frozen.record.missing) <= set(released.missing)
