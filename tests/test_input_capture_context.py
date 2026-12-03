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
