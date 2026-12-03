"""Rendered fragments, including their names, are the inputs that get frozen."""

import json

import pytest

from learnloop.db.migrate import apply_migrations
from learnloop.db.repositories import Repository
from learnloop.db.stores import input_captures
from learnloop.db.stores.write_provenance import Inputs, WriteRecord, record_text_write
from learnloop.diagnosis.input_capture import Fragment, NamedFragment, capture_context


@pytest.fixture
def repository(tmp_path):
    path = tmp_path / "context.sqlite"
    apply_migrations(path)
    return Repository(path)


def build(repository, fragments, **kwargs):
    return capture_context(
        repository, owner_kind="test_job", owner_id="job", owner_revision="request", purpose="diagnosis",
        algorithm_version="synthetic", builder_version="test-v1", prompt_version="test-prompt-v1",
        cutoff={"policy": "history_v1"}, read=lambda connection: tuple(fragments),
        render=lambda values: "INSTRUCTIONS\n" + "\n".join(values), owner_guard=lambda connection: None,
        recorded_at="now", **kwargs,
    )


def test_shown_name_is_checked_even_if_another_fragment_folded_the_topic(repository):
    with repository.atomic(), repository.connection() as connection:
        record_text_write(connection, kind="learning_object", record_id="topic", text="Original name",
                          writer="drafter", record=WriteRecord())
    fragment = NamedFragment(id="name", text="Changed name", topic_id="topic", name_role="title")
    captured = build(repository, [fragment])
    assert captured.request == "INSTRUCTIONS\nChanged name"
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
        assert not frozen.record.complete
        assert any("name the writer was shown" in reason for reason in frozen.record.missing)
        shown = json.loads(frozen.fragments_json)[0]
        assert shown["shown_name"] == "Changed name"
        assert shown["name_role"] == "title"
        assert json.loads(frozen.rendering_json)["request"]["sha256"] == input_captures.digest(captured.request)


def test_safe_name_and_non_ascii_bytes_are_preserved(repository):
    origin = build(repository, [Fragment(id="origin", text="public source", record=WriteRecord())])
    with repository.atomic(), repository.connection() as connection:
        record_text_write(connection, kind="learning_object", record_id="topic", text="Éigenvalues",
                          writer="drafter", record=WriteRecord(), capture_id=origin.capture_id)
    captured = build(repository, [NamedFragment(id="name", text="Éigenvalues", topic_id="topic", name_role="title")])
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    assert frozen.record.complete
    assert json.loads(frozen.rendering_json)["request"]["bytes"] == len(captured.request.encode("utf-8"))
    assert json.loads(frozen.rendering_json)["request"]["payload_state"] == "missing"


def test_lease_loss_prevents_capture_and_dispatch(repository):
    sent = []

    def lost(connection):
        raise RuntimeError("lease lost")

    with pytest.raises(RuntimeError, match="lease lost"):
        captured = capture_context(
            repository, owner_kind="test_job", owner_id="job", owner_revision="request", purpose="diagnosis",
            algorithm_version="synthetic", builder_version="test-v1", prompt_version="test-prompt-v1",
            cutoff={}, read=lambda connection: (Fragment(id="body", text="body"),),
            render=lambda values: "".join(values), owner_guard=lost, recorded_at="now",
        )
        sent.append(captured.request)
    assert sent == []
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_prior_read_needs_every_dependency_stamp(repository):
    captured = build(repository, [Fragment(
        id="previous", text="old grading", record=WriteRecord(Inputs.of(answers={"answer": "old-contract"})),
        prior_read=True,
    )])
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    assert not frozen.record.complete
    assert "dependency_revision_unstamped:answer" in frozen.record.missing
    assert frozen.record.inputs.answers["answer"] == ("old-contract",)


def test_no_dependency_limit_or_payload_truncation(repository):
    names = [NamedFragment(id=f"name-{i}", text=f"Long shown name {i}", topic_id=f"topic-{i}", name_role="title")
             for i in range(1200)]
    captured = build(repository, names)
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    assert len(json.loads(frozen.fragments_json)) == len(names)
    assert len(frozen.record.inputs.topics) == len(names)
    assert captured.request.endswith(names[-1].text)


def test_non_answer_dependencies_retain_each_shown_revision(repository):
    record = WriteRecord(Inputs.of(items=["item"], solution_items=["item"], topics=["topic"],
                                   questions={"question": "question-contract"},
                                   sources=[{"source_id": "source", "revision_id": "source-revision"}]))
    fragments = [
        Fragment(id="item", text="Shown question and rubric", record=record,
                 source_kind="practice_item", source_id="item", source_revision="item-revision"),
        Fragment(id="question", text="Learner question", record=WriteRecord(),
                 source_kind="question", source_id="question", source_revision="question-contract"),
        Fragment(id="source", text="Retained source excerpt", record=WriteRecord(),
                 source_kind="source", source_id="source", source_revision="source-revision"),
        NamedFragment(id="topic", text="Shown title", topic_id="topic", source_kind="learning_object",
                      source_id="topic", source_revision="topic-revision"),
    ]
    captured = build(repository, fragments)
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    nodes = json.loads(frozen.dependencies_json)["nodes"]
    for kind, source_id, revision, text in (
        ("practice_item", "item", "item-revision", "Shown question and rubric"),
        ("question", "question", "question-contract", "Learner question"),
        ("source", "source", "source-revision", "Retained source excerpt"),
        ("learning_object", "topic", "topic-revision", "Shown title"),
    ):
        node = next(row for row in nodes if row["kind"] == kind and row["id"] == source_id)
        assert node["revision"] == revision
        assert node["payload_hash"] == input_captures.digest(text)


def test_pinned_source_and_question_revisions_are_not_discarded(repository):
    record = WriteRecord(Inputs(questions={"question": ("asked-contract",)}, sources=({
        "source_id": "source", "revision_id": "source-revision", "span_hash": "retained-span-hash",
    },)))
    captured = build(repository, [Fragment(id="context", text="retained rendering", record=record)])
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    nodes = json.loads(frozen.dependencies_json)["nodes"]
    source = next(row for row in nodes if row["kind"] == "source")
    question = next(row for row in nodes if row["kind"] == "question")
    assert source["revision"] == "source-revision"
    assert source["payload_hash"] == "retained-span-hash"
    assert question["revision"] == "asked-contract"
    assert question["payload_hash"] is None
    assert "dependency_payload_unknown:question:question" in frozen.record.missing


def test_authoritative_contract_is_retained_alongside_rendered_item(repository):
    payload = '{"practice_item_id":"item","prompt":"original"}'
    with repository.atomic(), repository.connection() as connection:
        connection.execute(
            "INSERT INTO assessment_contract_versions VALUES (?, ?, ?, ?, ?, ?)",
            ("contract", "item", "contract-hash", payload, 1, "now"),
        )
    record = WriteRecord(Inputs.of(answers={"answer": "contract"}, items=["item"]))
    captured = build(repository, [Fragment(id="shown", text="rendered subset", record=record,
                                           source_kind="practice_item", source_id="item",
                                           source_revision="rendered-subset-hash")])
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    nodes = json.loads(frozen.dependencies_json)["nodes"]
    contract = next(node for node in nodes if node.get("revision") == "contract")
    assert contract["id"] == "item"
    assert contract["payload_hash"] == input_captures.digest(payload)
    assert contract["payload_ref"] == {"table": "assessment_contract_versions", "id": "contract", "column": "contract_json"}
    assert any(node.get("revision") == "rendered-subset-hash" for node in nodes)


def test_source_inventory_keeps_missing_spans_visible(repository):
    with repository.atomic(), repository.connection() as connection:
        connection.execute("INSERT INTO source_artifacts(id, acquisition_kind, created_at, updated_at) VALUES ('s', 'test', 'now', 'now')")
        connection.execute("INSERT INTO source_revisions(id, source_id, asset_hash, created_at) VALUES ('r', 's', 'asset', 'now')")
        connection.execute("INSERT INTO source_extraction_runs(id, revision_id, extractor, extractor_version, ir_schema_version, extraction_request_hash, status, created_at) VALUES ('e', 'r', 'test', '1', 1, 'request', 'completed', 'now')")
        connection.execute("INSERT INTO source_document_blocks(extraction_id, span_id, block_type, text, content_hash, ordinal) VALUES ('e', 'one', 'paragraph', 'retained excerpt', 'block', 1)")
    record = WriteRecord(Inputs.of(sources=[{"source_id": "s", "revision_id": "r", "extraction_id": "e", "span_ids": ["one", "missing"]}]))
    captured = build(repository, [Fragment(id="excerpt", text="retained excerpt", record=record)])
    with repository.connection() as connection:
        frozen = input_captures.require(connection, captured.capture_id)
    nodes = json.loads(frozen.dependencies_json)["nodes"]
    assert any(node.get("span_id") == "one" and node["payload_hash"] == input_captures.digest("retained excerpt") for node in nodes)
    assert not frozen.record.complete
    assert "dependency_payload_unknown:source:s:missing" in frozen.record.missing
