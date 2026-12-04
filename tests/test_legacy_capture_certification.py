"""The capture tag's activation freezes every historical text write once, and certifies one only from evidence bound
to the field it proves: the one retained call of the write's own producer (its purpose, the owner the write's row
names, the output field the writer stored), read as that producer's prompt structure. A name is proven only in a
topic's title field, a revision only in its own answer's question field; a string found elsewhere in a prompt (the
learner's answer quoting an old title or a question) proves nothing, and another call's output never stands in for a
call whose record is gone.

Everything else is frozen as a labelled, incomplete reconstruction with the original row kept verbatim. Nothing is
read from today's content in place of what was shown, and no model is called. The prompts are rendered by the
producers' own renderers, so the structure read is the one each producer sent.
"""

from __future__ import annotations

import json

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations
from learnloop.db.stores import input_captures, legacy_captures
from learnloop.db.stores.write_provenance import Inputs, WriteRecord, record_text_write, stored_record, text_sha256
from learnloop.diagnosis.split.context import AssembledContext, KnownIds
from learnloop.diagnosis.split.contract import diagnosis_prompt
from learnloop.diagnosis.text_gaps.contract import LearnerText
from learnloop.diagnosis.text_gaps.judges import draft_prompt, reader_prompt
from tests.mcp_world import c4_receipt

SUMMARY = "The learner reads the trace as the determinant."
PROMPT = "Explain why the determinant of a triangular matrix is the product of its diagonal."
KEY = "The diagonal entries multiply; the entries below it never enter the expansion."
PROMPT_V2 = "Explain the triangular determinant, second wording."
TITLE = "Products along a diagonal"
RENAMED = "A later title nobody certified"
BELIEF = "Thinks the trace is the determinant"


@pytest.fixture
def connection(tmp_path):
    path = tmp_path / "legacy.sqlite"
    apply_migrations(path)
    with connect(path) as connection:
        # The matrix writes only the rows the certifier reads (no attempt, item or session around them).
        connection.execute("PRAGMA foreign_keys = OFF")
        _contract(connection, "acv_1", PROMPT)
        _contract(connection, "acv_2", PROMPT_V2)
        yield connection


def _contract(connection, contract_id, prompt, **fields):
    connection.execute(
        "INSERT INTO assessment_contract_versions(id, practice_item_id, contract_hash, contract_json, schema_version, "
        "created_at) VALUES (?, 'pi_tri', ?, ?, 1, '2026-09-01T00:00:00Z')",
        (contract_id, f"h_{contract_id}", json.dumps({"prompt": prompt, "expected_answer": KEY, **fields})))


def _receipt(connection, receipt_id, *, prompt, output, owner_kind="attempt_diagnosis", owner_id="att_a",
             purpose="diagnosis"):
    connection.execute(
        "INSERT INTO model_call_receipts(id, owner_kind, owner_id, purpose, input_text, output_text, status, "
        "started_at) VALUES (?, ?, ?, ?, ?, ?, 'completed', '2026-09-02T00:00:00Z')",
        (receipt_id, owner_kind, owner_id, purpose, prompt, output))


def _diagnosis_row(connection, diagnosis_id, mode):
    connection.execute(
        "INSERT INTO attempt_diagnoses(id, attempt_id, diagnosis_prompt_version, mode, history_mode, status, "
        "proposal_json, causal_view_json, validation_report_json, created_at) "
        "VALUES (?, 'att_a', 'v', 'live', ?, 'completed', '{}', '{}', '{}', '2026-09-02T00:00:00Z')",
        (diagnosis_id, mode))


def _diagnosis(connection, *, contract="acv_1", topics=(), derived=(), answers=None, diagnosis_id="dg_a", mode="full"):
    _diagnosis_row(connection, diagnosis_id, mode)
    record = WriteRecord(Inputs.of(answers=answers or {"att_a": contract}, items=["pi_tri"], solution_items=["pi_tri"],
                                   topics=list(topics)),
                         derived_from=(("grading", "att_a"), *derived))
    return record_text_write(connection, kind="diagnosis", record_id=diagnosis_id, text=SUMMARY, writer="diagnoser",
                             record=record)


def _evidence(connection, attempt, contract):
    connection.execute(
        "INSERT INTO grading_evidence(id, attempt_id, criterion_id, points_awarded, grader_tier, created_at, "
        "assessment_contract_version_id) VALUES (?, ?, 'correct', 0, 1, '2026-09-01T00:00:00Z', ?)",
        (f"ge_{attempt}_{contract}", attempt, contract))


def _grading(connection, attempt="att_a", contract="acv_1", pinned=None):
    _evidence(connection, attempt, pinned or contract)
    return record_text_write(connection, kind="grading", record_id=attempt, text=None, writer="blind_grader",
                             record=WriteRecord(Inputs.of(answers={attempt: contract}, items=["pi_tri"])))


def _sent(*, question=PROMPT, answer="the trace", neighborhood=(), mode="full", rubric=()):
    """The diagnosis prompt as the diagnoser rendered it: the neighbourhood's topics, the current attempt (its
    question as presented, the key and the rubric it was graded under)."""

    current = {"attempt_id": "att_a", "learning_object_id": "lo_tri", "practice_item_id": "pi_tri",
               "item_prompt": question, "reference_solution": KEY, "rubric": list(rubric), "learner_answer_md": answer}
    blocks = {"neighborhood": {"learning_object_id": "lo_tri", "learning_objects": [
        {"learning_object_id": topic, "title": title, "relation": "prerequisite"} for topic, title in neighborhood]}}
    known = KnownIds(*(frozenset() for _ in range(6)))
    return diagnosis_prompt(AssembledContext(mode=mode, blocks=blocks, current=current, known=known, receipt={},
                                             context_hash="h", tokens=0))


def _drafted(connection, *, receipt=True, read_answer=False):
    """A generated topic, its drafter's row and (with ``receipt``) the one draft call that wrote its title. With
    ``read_answer`` the drafter read the stuck answer's revision, which its prompt shows by the question alone."""

    connection.execute(
        "INSERT INTO learner_text_gaps(id, source_kind, source_id, learner_text, chooser, context_judge, kind, action, "
        "created_learning_object_id, algorithm_version, pipeline_version, created_at) VALUES ('gap_draft', "
        "'stuck_answer', 'att_d', 'stuck', 'context_model', 'gap_reader', 'prerequisite', 'created_prerequisite', "
        "'lo_gen', 'v', 'v', '2026-09-01T00:00:00Z')")
    _grading(connection, attempt="att_d")
    read = Inputs.of(answers={"att_d": "acv_1"}, items=["pi_tri"]) if read_answer else Inputs.of()
    record_text_write(connection, kind="learning_object", record_id="lo_gen", text=TITLE,
                      writer="prerequisite_drafter", record=WriteRecord(read, derived_from=(("grading", "att_d"),)))
    if receipt:
        context = {"about": {"surface": "stuck_answer", "item_prompt": PROMPT}, "learner_text": "stuck",
                   "asking_learning_objective": None, "named": {"name": TITLE, "line": "x"}}
        _receipt(connection, "call_draft", prompt=draft_prompt(context), owner_kind="learner_text_gap",
                 owner_id="stuck_answer:att_d", purpose="learner_gap_prerequisite_draft",
                 output=json.dumps({"learning_object_title": TITLE, "concept_title": "c"}))


def _reconstruct(connection):
    from learnloop.vault.required_method import presented_prompt

    return legacy_captures.reconstruct_legacy(connection, algorithm_version="synthetic", recorded_at="activation",
                                              presented=presented_prompt)


def _frozen(connection, row_id):
    return input_captures.legacy_for_write(connection, row_id)


def _row_node(frozen):
    """The frozen row's own node (a certified write also names each item and topic it proved)."""

    (node,) = [node for node in json.loads(frozen.dependencies_json)["nodes"] if node["kind"] == "text_write_provenance"]
    return node


def test_a_write_its_one_producing_call_proves_is_certified(connection):
    grading = _grading(connection)
    row = _diagnosis(connection)
    _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.basis == "legacy_reconstructed" and frozen.record.complete
    node = _row_node(frozen)
    assert node["certification"]["proof"] == "retained_payload"
    assert node["certification"]["receipt_ids"] == ["call_a"]
    assert json.loads(frozen.rendering_json)["request"]["payload_state"] == "exact"
    assert _frozen(connection, grading).record.complete
    assert stored_record(connection, "diagnosis", "dg_a", capture_only=True).record.complete


@pytest.mark.parametrize("receipt, reason", [
    ("missing", "legacy_payload_missing"),
    ("input_withheld", "legacy_payload_missing"),
    ("prompt_trimmed", "legacy_payload_unparsed"),
    ("two_calls", "legacy_producing_call_ambiguous"),
    ("another_attempts_call", "legacy_payload_missing"),
    ("text_only_in_another_field", "legacy_payload_missing"),
    ("snapshot", "legacy_snapshot_workspace_unretained"),
])
def test_a_missing_partial_or_unbound_payload_leaves_the_write_labelled_incomplete(connection, receipt, reason):
    _grading(connection)
    row = _diagnosis(connection, mode="snapshot" if receipt == "snapshot" else "full")
    output = json.dumps({"analysis_md": SUMMARY})
    if receipt == "input_withheld":
        _receipt(connection, "call_a", prompt=None, output=output)
    elif receipt == "prompt_trimmed":
        _receipt(connection, "call_a", prompt=_sent()[-400:], output=output)
    elif receipt == "two_calls":
        _receipt(connection, "call_a", prompt=_sent(), output=output)
        _receipt(connection, "call_b", prompt=_sent(), output=output)
    elif receipt == "another_attempts_call":
        _receipt(connection, "call_a", prompt=_sent(), output=output, owner_id="att_other")
    elif receipt == "text_only_in_another_field":
        _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": "x", "notes": SUMMARY}))
    elif receipt == "snapshot":
        _receipt(connection, "call_a", prompt=_sent(mode="snapshot"), output=output)
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert not frozen.record.complete
    assert reason in frozen.record.missing
    assert {"legacy_shown_names_unknown", "legacy_dependency_revision_unknown"} <= set(frozen.record.missing)
    assert json.loads(frozen.rendering_json)["request"]["payload_state"] == "missing"
    # The original row is kept verbatim as evidence, whatever the verdict.
    node = _row_node(frozen)
    assert node["original_evidence"]["id"] == row and node["original_evidence"]["complete"] == 1


def test_an_unrelated_retained_output_never_supplies_a_missing_call_s_evidence(connection):
    """The diagnosis's own call kept nothing. A tutor call, and another purpose under the same attempt, that
    returned the same text with a prompt that would prove every input are not its producer: still incomplete."""

    _grading(connection)
    row = _diagnosis(connection)
    _receipt(connection, "call_t", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}),
             owner_kind="sidecar_rpc", owner_id="tutor.ask:att_a", purpose="tutor_answer")
    _receipt(connection, "call_c", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}),
             purpose="diagnosis_card")
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert not frozen.record.complete and "legacy_payload_missing" in frozen.record.missing


@pytest.mark.parametrize("shown, answer, drafter_kept, drafter_read_answer, certified", [
    (TITLE, "the trace", True, False, True),
    (RENAMED, "the trace", True, False, False),
    # The review's case: the renamed topic's original title is only in the learner's answer, quoted.
    (RENAMED, f"I thought '{TITLE}' meant the trace", True, False, False),
    # The title shown is the drafter's, but nothing proves the drafter's own call wrote it.
    (TITLE, "the trace", False, False, False),
    # The drafter read an answer whose revision its prompt shows by the question alone: its title is uncertified.
    (TITLE, "the trace", True, True, False),
])
def test_a_generated_topic_s_name_is_proven_only_in_its_title_field_under_a_certified_title(
        connection, shown, answer, drafter_kept, drafter_read_answer, certified):
    _drafted(connection, receipt=drafter_kept, read_answer=drafter_read_answer)
    _grading(connection)
    row = _diagnosis(connection, topics=["lo_gen"], derived=(("learning_object", "lo_gen"),) if certified else ())
    _receipt(connection, "call_a", prompt=_sent(answer=answer, neighborhood=[("lo_gen", shown)]),
             output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.record.complete is certified
    if not certified:
        assert "legacy_shown_name_unproven:lo_gen" in frozen.record.missing


def _belief(connection, *, shown, learner_text, read_answer=False):
    """A gap reader's belief from a stuck answer on the generated topic, its gap row and its one reading call,
    rendered by the reader's own renderer."""

    _drafted(connection)
    _grading(connection)
    connection.execute(
        "INSERT INTO learner_text_gaps(id, source_kind, source_id, learner_text, chooser, context_judge, kind, action, "
        "target_kind, target_id, algorithm_version, pipeline_version, created_at) VALUES ('gap_belief', "
        "'stuck_answer', 'att_a', ?, 'context_model', 'gap_reader', 'misconception', 'belief_candidate', "
        "'candidate', 'cand_a', 'v', 'v', '2026-09-02T00:00:00Z')", (learner_text,))
    read = Inputs.of(answers={"att_a": "acv_1"}, items=["pi_tri"], topics=["lo_gen"]) if read_answer else (
        Inputs.of(topics=["lo_gen"]))
    row = record_text_write(
        connection, kind="candidate", record_id="cand_a", text=BELIEF, writer="gap_reader",
        record=WriteRecord(read, derived_from=(("learning_object", "lo_gen"),)))
    text = LearnerText(source_kind="stuck_answer", source_id="att_a", text=learner_text, context_judge="gap_reader",
                       created_at="2026-09-02T00:00:00Z", anchor_learning_object_ids=("lo_gen",),
                       practice_item_id="pi_tri", attempt_id="att_a",
                       context={"surface": "stuck_answer", "item_prompt": PROMPT, "learning_objects": [shown]})
    _receipt(connection, "call_r", prompt=reader_prompt(text), owner_kind="learner_text_gap",
             owner_id="stuck_answer:att_a", purpose="learner_gap_reading",
             output=json.dumps({"belief_statement": BELIEF, "kind": "misconception"}))
    return row


@pytest.mark.parametrize("shown, learner_text, read_answer, certified", [
    (TITLE, "stuck", False, True),
    # F2's shape: the reader was shown the renamed title; the learner's own words quote the original one.
    (RENAMED, f"I mixed up '{TITLE}' with the trace", False, False),
    # The reader read the answer, whose revision its prompt shows by the question alone (no key, no rubric).
    (TITLE, "stuck", True, False),
])
def test_a_gap_reading_proves_the_name_only_in_its_context_s_title_field(connection, shown, learner_text,
                                                                        read_answer, certified):
    row = _belief(connection, shown=shown, learner_text=learner_text, read_answer=read_answer)
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.record.complete is certified
    if not certified:
        assert ("legacy_revision_unproven:att_a" if read_answer else "legacy_shown_name_unproven:lo_gen") in (
            frozen.record.missing)


@pytest.mark.parametrize("claimed, answer, certified", [
    ("acv_1", "the trace", True),
    ("acv_2", "the trace", False),
    # The learner pasted the second wording into their answer: still not the question field of their attempt.
    ("acv_2", PROMPT_V2, False),
])
def test_a_contract_claim_is_certified_only_when_its_attempt_s_question_field_shows_that_revision(
        connection, claimed, answer, certified):
    """The answer was regraded under acv_2 after the diagnosis read it under acv_1. A record claiming acv_1, the
    revision its prompt shows, is certified (release still checks the pin as it is now); one claiming acv_2, a
    revision resolved later (F3's shape), is not."""

    _grading(connection, contract=claimed)
    row = _diagnosis(connection, contract=claimed)
    _receipt(connection, "call_a", prompt=_sent(answer=answer), output=json.dumps({"analysis_md": SUMMARY}))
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


@pytest.mark.parametrize("case, certified", [
    ("pinned", True), ("pinned_elsewhere", False), ("history", False), ("pinned_twice", False),
])
def test_a_grading_row_is_certified_by_its_own_evidence_rows_pin(connection, case, certified):
    """The grade's own evidence rows, written in its transaction, pin exactly the contract the row claims; with a
    second pin (a regrade under another revision) which grading the row records is not established; a grader shown
    another answer read a revision nothing kept."""

    if case == "pinned_twice":
        _evidence(connection, "att_a", "acv_2")
    if case == "history":
        _evidence(connection, "att_a", "acv_1")
        row = record_text_write(connection, kind="grading", record_id="att_a", text=None, writer="joint_grader",
                                record=WriteRecord(Inputs.of(answers={"att_a": "acv_1", "att_b": "acv_1"},
                                                             items=["pi_tri"])))
    else:
        row = _grading(connection, pinned="acv_2" if case == "pinned_elsewhere" else None)
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.record.complete is certified
    if certified:
        assert _row_node(frozen)["certification"]["proof"] == "grading_transaction"


@pytest.mark.parametrize("origin_proven, text, certified", [
    # The copy's words are the proven origin's own stored text.
    (True, SUMMARY, True),
    # The words are in the origin's producing call's output, in a field the copy was not proven to come from.
    (True, "Reads the trace as the determinant.", False),
    (False, SUMMARY, False),
])
def test_a_copy_is_certified_only_when_its_words_are_a_proven_origin_s_own_text(
        connection, origin_proven, text, certified):
    _grading(connection)
    _diagnosis(connection)
    if origin_proven:
        output = {"analysis_md": SUMMARY, "hypotheses": [{"statement": "Reads the trace as the determinant."}]}
        _receipt(connection, "call_a", prompt=_sent(), output=json.dumps(output))
    copy = record_text_write(
        connection, kind="hypothesis", record_id="hyp_a", text=text, writer="causal_materialization",
        record=WriteRecord(Inputs.of(answers={"att_a": "acv_1"}),
                           derived_from=(("diagnosis", "dg_a"), ("grading", "att_a"))))
    orphan = record_text_write(connection, kind="hypothesis", record_id="hyp_b", text="No origin.",
                               writer="causal_materialization", record=WriteRecord(Inputs.of(topics=["lo_x"])))
    _reconstruct(connection)
    assert _frozen(connection, copy).record.complete is certified
    if origin_proven and not certified:
        assert "legacy_copy_text_unbound" in _frozen(connection, copy).record.missing
    assert "legacy_copy_origin_unknown" in _frozen(connection, orphan).record.missing


RUBRIC = [{"id": "setup", "max_points": 2, "description": "Expands along the first column."},
          {"id": "result", "max_points": 2, "description": "Multiplies the diagonal entries."}]
SHOWN_RUBRIC = [{"id": row["id"], "points": row["max_points"], "description": row["description"], "facets": []}
                for row in RUBRIC]
METHOD = {"name": "cofactor expansion", "criterion_ids": ["setup"]}


@pytest.mark.parametrize("case, certified", [
    ("whole", True),
    # The same question and key, another rubric (a criterion's text changed under the same id and points).
    ("other_rubric", False),
    ("rubric_not_shown", False),
    # The method's exact instruction is the presented question's last paragraph: another method's is not it.
    ("other_method", False),
    # The bare statement of a contract that froze a required method is not the question it presented.
    ("bare_question", False),
    ("fatal_errors", False),
])
def test_a_contract_revision_is_established_only_by_every_field_it_retains_shown_whole(connection, case, certified):
    from learnloop.vault.required_method import presented_prompt

    fields = {"criteria": RUBRIC, "required_method": METHOD}
    if case == "fatal_errors":
        fields["fatal_errors"] = [{"id": "sign", "description": "Drops a sign.", "max_grade": 1}]
    _contract(connection, "acv_m", PROMPT, **fields)
    _grading(connection, contract="acv_m")
    row = _diagnosis(connection, contract="acv_m")
    question = presented_prompt(PROMPT, METHOD)
    rubric = SHOWN_RUBRIC
    if case == "other_rubric":
        rubric = [dict(SHOWN_RUBRIC[0], description="Expands along any row."), SHOWN_RUBRIC[1]]
    elif case == "rubric_not_shown":
        rubric = []
    elif case == "other_method":
        question = presented_prompt(PROMPT, {"name": "row reduction", "criterion_ids": ["setup"]})
    elif case == "bare_question":
        question = PROMPT
    _receipt(connection, "call_a", prompt=_sent(question=question, rubric=rubric),
             output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert frozen.record.complete is certified
    if not certified:
        assert "legacy_revision_unproven:att_a" in frozen.record.missing


def test_a_write_naming_an_authored_topic_is_incomplete_whatever_title_its_prompt_shows(connection):
    """Vault text keeps no history: which title an authored topic had when the prompt showed it is unproven."""

    _grading(connection)
    row = _diagnosis(connection, topics=["lo_authored"])
    _receipt(connection, "call_a", prompt=_sent(neighborhood=[("lo_authored", "Triangular determinants")]),
             output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    frozen = _frozen(connection, row)
    assert not frozen.record.complete
    assert "legacy_shown_name_unproven:lo_authored" in frozen.record.missing


def test_a_learner_text_and_a_source_are_never_certified_by_origin_or_payload(connection):
    gap = record_text_write(connection, kind="learner_text_gap", record_id="gap_note", text="my note",
                            writer="gap_reader", record=WriteRecord(Inputs.of(topics=["lo_x"])))
    _grading(connection)
    _diagnosis_row(connection, "dg_a", "full")
    sourced = record_text_write(
        connection, kind="diagnosis", record_id="dg_a", text=SUMMARY, writer="diagnoser",
        record=WriteRecord(Inputs.of(answers={"att_a": "acv_1"}, items=["pi_tri"], solution_items=["pi_tri"],
                                     sources=[{"extraction_id": "ext_1", "span_ids": ["s1"]}]),
                           derived_from=(("grading", "att_a"),)))
    _receipt(connection, "call_a", prompt=_sent(), output=json.dumps({"analysis_md": SUMMARY}))
    _reconstruct(connection)
    assert "legacy_learner_text_context_unproven" in _frozen(connection, gap).record.missing
    assert "legacy_source_payload_unproven" in _frozen(connection, sourced).record.missing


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
