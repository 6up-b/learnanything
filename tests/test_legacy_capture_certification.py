"""The capture tag's activation freezes every historical text write once, and certifies one only from retained exact
payloads: the model call's prompt as it was sent proves the names it showed and the revisions it read.

Everything else is frozen as a labelled, incomplete reconstruction with the original row kept verbatim. Nothing is
read from today's content in place of what was shown (a current title or contract is never evidence), and no model
is called.
"""

from __future__ import annotations

import json

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations
from learnloop.db.stores import input_captures, legacy_captures
from learnloop.db.stores.write_provenance import Inputs, WriteRecord, record_text_write, stored_record, text_sha256
from tests.mcp_world import c4_receipt

SUMMARY = "The learner reads the trace as the determinant."
PROMPT = "Explain why the determinant of a triangular matrix is the product of its diagonal."
KEY = "The diagonal entries multiply; the entries below it never enter the expansion."
PROMPT_V2 = "Explain the triangular determinant, second wording."
TITLE = "Products along a diagonal"
RENAMED = "A later title nobody sent"


@pytest.fixture
def connection(tmp_path):
    path = tmp_path / "legacy.sqlite"
    apply_migrations(path)
    with connect(path) as connection:
        _contract(connection, "acv_1", PROMPT)
        _contract(connection, "acv_2", PROMPT_V2)
        yield connection


def _contract(connection, contract_id, prompt):
    connection.execute(
        "INSERT INTO assessment_contract_versions(id, practice_item_id, contract_hash, contract_json, schema_version, "
        "created_at) VALUES (?, 'pi_tri', ?, ?, 1, '2026-09-01T00:00:00Z')",
        (contract_id, f"h_{contract_id}", json.dumps({"prompt": prompt, "expected_answer": KEY})))


def _receipt(connection, receipt_id, *, prompt, output, owner_id="att_a"):
    connection.execute(
        "INSERT INTO model_call_receipts(id, owner_kind, owner_id, purpose, input_text, output_text, status, "
        "started_at) VALUES (?, 'attempt_diagnosis', ?, 'diagnosis', ?, ?, 'completed', '2026-09-02T00:00:00Z')",
        (receipt_id, owner_id, prompt, output))


def _diagnosis(connection, *, contract="acv_1", topics=(), derived=(), answers=None, diagnosis_id="dg_a"):
    record = WriteRecord(Inputs.of(answers=answers or {"att_a": contract}, items=["pi_tri"], solution_items=["pi_tri"],
                                   topics=list(topics)),
                         derived_from=(("grading", "att_a"), *derived))
    return record_text_write(connection, kind="diagnosis", record_id=diagnosis_id, text=SUMMARY, writer="diagnoser",
                             record=record)


def _grading(connection, attempt="att_a", contract="acv_1"):
    return record_text_write(connection, kind="grading", record_id=attempt, text=None, writer="blind_grader",
                             record=WriteRecord(Inputs.of(answers={attempt: contract}, items=["pi_tri"])))


def _sent(*extra):
    return "\n".join((f"Question: {PROMPT}", f"Reference: {KEY}", "Answer: the trace", *extra))


def _reconstruct(connection, titles=None):
    added = legacy_captures.reconstruct_legacy(connection, algorithm_version="synthetic", recorded_at="activation",
                                               titles=titles or {})
    return added


def _frozen(connection, row_id):
    return input_captures.legacy_for_write(connection, row_id)


def test_a_write_its_retained_prompt_proves_is_certified(connection):
    grading = _grading(connection)
    row = _diagnosis(connection)
    _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.basis == "legacy_reconstructed" and frozen.record.complete
    (node,) = json.loads(frozen.dependencies_json)["nodes"]
    assert node["certification"]["proof"] == "retained_payload"
    assert node["certification"]["receipt_ids"] == ["call_a"]
    assert _frozen(connection, grading).record.complete
    assert stored_record(connection, "diagnosis", "dg_a", capture_only=True).record.complete


@pytest.mark.parametrize("receipt", ["missing", "input_withheld", "prompt_trimmed", "two_calls_one_withheld"])
def test_a_missing_or_partial_payload_leaves_the_write_labelled_incomplete(connection, receipt):
    _grading(connection)
    row = _diagnosis(connection)
    output = json.dumps({"analysis_md": SUMMARY})
    if receipt == "input_withheld":
        _receipt(connection, "call_a", prompt=None, output=output)
    elif receipt == "prompt_trimmed":
        _receipt(connection, "call_a", prompt="Answer: the trace", output=output)
    elif receipt == "two_calls_one_withheld":
        _receipt(connection, "call_a", prompt=_sent(), output=output)
        _receipt(connection, "call_b", prompt=None, output=output)
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert not frozen.record.complete
    assert {"legacy_shown_names_unknown", "legacy_dependency_revision_unknown"} <= set(frozen.record.missing)
    # The original row is kept verbatim as evidence, whatever the verdict.
    (node,) = json.loads(frozen.dependencies_json)["nodes"]
    assert node["original_evidence"]["id"] == row and node["original_evidence"]["complete"] == 1


@pytest.mark.parametrize("shown, certified", [(TITLE, True), (RENAMED, False)])
def test_a_generated_topic_s_name_is_proven_only_by_the_title_its_own_record_certifies(connection, shown, certified):
    """The topic was renamed after both writes. Its drafter's record keeps the original title's hash; the
    diagnosis is certified only when its retained prompt shows that title, never by today's title."""

    record_text_write(connection, kind="learning_object", record_id="lo_gen", text=TITLE,
                      writer="prerequisite_drafter",
                      record=WriteRecord(Inputs.of(answers={"att_a": "acv_1"}), derived_from=(("grading", "att_a"),)))
    _receipt(connection, "call_draft", prompt=_sent(), output=json.dumps({"title": TITLE}))
    _grading(connection)
    row = _diagnosis(connection, topics=["lo_gen"], derived=(("learning_object", "lo_gen"),))
    _receipt(connection, "call_a", prompt=_sent(f"Topic: {shown}"), output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection, titles={"lo_gen": RENAMED})
    frozen = _frozen(connection, row)
    assert frozen.record.complete is certified
    if not certified:
        assert "legacy_shown_name_unproven:lo_gen" in frozen.record.missing


@pytest.mark.parametrize("claimed, certified", [("acv_1", True), ("acv_2", False)])
def test_a_contract_claim_is_certified_only_when_the_prompt_shows_that_revision(connection, claimed, certified):
    """The answer was regraded under acv_2 after the diagnosis read it under acv_1. A record claiming acv_1, the
    revision its prompt shows, is certified (release still checks the pin as it is now); one claiming acv_2, a
    revision resolved later (F3's shape), is not."""

    _grading(connection, contract=claimed)
    row = _diagnosis(connection, contract=claimed)
    _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.record.complete is certified
    if not certified:
        assert "legacy_revision_unproven:att_a" in frozen.record.missing


def test_a_c4_history_answer_is_never_certified_even_with_a_payload(connection):
    """Nested C4: the answer's joint grading was shown att_b, whose own grading was shown att_c. The id-only
    receipts cannot say which revision either was graded under then."""

    _grading(connection)
    record_text_write(connection, kind="grading", record_id="att_b", text=None, writer="blind_grader",
                      record=WriteRecord(Inputs.of(answers={"att_b": "acv_1"})))
    c4_receipt(connection, "att_a", ["att_b"])
    c4_receipt(connection, "att_b", ["att_c"])
    row = _diagnosis(connection, answers={"att_a": "acv_1", "att_b": "acv_1"},
                     derived=(("grading", "att_b"),))
    _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert not frozen.record.complete
    assert "legacy_dependency_revision_unknown:c4:att_a" in frozen.record.missing


@pytest.mark.parametrize("origin_proven", [True, False])
def test_a_copy_is_certified_exactly_when_every_origin_is(connection, origin_proven):
    _grading(connection)
    _diagnosis(connection)
    if origin_proven:
        _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}))
    copy = record_text_write(
        connection, kind="hypothesis", record_id="hyp_a", text="Reads the trace.", writer="causal_materialization",
        record=WriteRecord(Inputs.of(answers={"att_a": "acv_1"}),
                           derived_from=(("diagnosis", "dg_a"), ("grading", "att_a"))))
    orphan = record_text_write(connection, kind="hypothesis", record_id="hyp_b", text="No origin.",
                               writer="causal_materialization", record=WriteRecord(Inputs.of(topics=["lo_x"])))
    _reconstruct(connection)
    assert _frozen(connection, copy).record.complete is origin_proven
    assert "legacy_copy_origin_unknown" in _frozen(connection, orphan).record.missing


def test_reconstruction_runs_once_reads_no_current_title_as_evidence_and_keeps_rows_verbatim(connection):
    _grading(connection)
    _diagnosis(connection)
    before = connection.execute("SELECT * FROM text_write_provenance ORDER BY id").fetchall()
    first = _reconstruct(connection)
    assert first == 2
    assert _reconstruct(connection) == 0
    assert connection.execute("SELECT * FROM text_write_provenance ORDER BY id").fetchall() == before
    assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 2
    # A text hash alone (the stored row) is no proof of the current title either way.
    assert text_sha256(TITLE) != text_sha256(RENAMED)
