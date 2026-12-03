"""Mandatory capture runs before physical wrappers and correction sends."""

import json

from learnloop.ai.execution import model_call
from learnloop.db.migrate import apply_migrations
from learnloop.db.repositories import Repository
from learnloop.db.stores import input_captures
from learnloop.db.stores.write_provenance import WriteRecord
from learnloop import input_capture
from learnloop.diagnosis.input_capture import Fragment, capture_context


def test_physical_and_corrected_requests_freeze_before_send(tmp_path):
    path = tmp_path / "capture.sqlite"
    apply_migrations(path)
    repository = Repository(path)
    initial = capture_context(
        repository, owner_kind="job", owner_id="one", owner_revision="1", purpose="diagnosis",
        algorithm_version="synthetic", builder_version="test", prompt_version="v1", cutoff={},
        read=lambda connection: (Fragment(id="input", text="original", record=WriteRecord()),),
        render=lambda values: values[0], owner_guard=lambda connection: None, recorded_at="now",
    )

    class Client:
        provider_name = "fake"
        provider_type = "codex_sdk"
        model = "fake"

    sent = []
    with input_capture.capture_requests(repository, initial, owner_guard=lambda: None, recorded_at="now") as dispatch:
        for prompt in ("transport wrapper: original", "transport wrapper: original\nCORRECTION"):
            with model_call(Client(), purpose="diagnosis:sdk_turn", prompt=prompt, schema={"type": "object"}):
                with repository.connection() as connection:
                    frozen = input_captures.require(connection, dispatch.capture_id)
                    rendering = json.loads(frozen.rendering_json)
                    assert rendering["request"]["sha256"] == input_captures.digest(prompt)
                    assert rendering["parent_capture_id"] == (sent[-1] if sent else initial.capture_id)
                sent.append(dispatch.capture_id)
    assert len(set(sent)) == 2


def test_capture_failure_prevents_physical_send(tmp_path, monkeypatch):
    import pytest

    path = tmp_path / "capture.sqlite"
    apply_migrations(path)
    repository = Repository(path)
    initial = capture_context(
        repository, owner_kind="job", owner_id="one", owner_revision="1", purpose="diagnosis",
        algorithm_version="synthetic", builder_version="test", prompt_version="v1", cutoff={},
        read=lambda connection: (Fragment(id="input", text="original", record=WriteRecord()),),
        render=lambda values: values[0], owner_guard=lambda connection: None, recorded_at="now",
    )

    def refuse(*args, **kwargs):
        raise RuntimeError("capture unavailable")

    monkeypatch.setattr(input_capture, "insert", refuse)
    sent = []
    with pytest.raises(RuntimeError, match="capture unavailable"):
        with input_capture.capture_requests(repository, initial, owner_guard=lambda: None, recorded_at="now"):
            with model_call(object(), purpose="diagnosis", prompt="wrapped", wrapper=True):
                sent.append(True)
    assert sent == []


def test_physical_envelope_includes_instructions_outside_input(tmp_path):
    path = tmp_path / "capture.sqlite"
    apply_migrations(path)
    repository = Repository(path)
    initial = capture_context(
        repository, owner_kind="job", owner_id="one", owner_revision="1", purpose="diagnosis",
        algorithm_version="synthetic", builder_version="test", prompt_version="v1", cutoff={},
        read=lambda connection: (Fragment(id="input", text="original", record=WriteRecord()),),
        render=lambda values: values[0], owner_guard=lambda connection: None, recorded_at="now",
    )
    body = {"input": "original", "instructions": "physical wrapper instructions", "model": "fake"}
    with input_capture.capture_requests(repository, initial, owner_guard=lambda: None, recorded_at="now") as dispatched:
        with model_call(object(), purpose="responses_request", prompt=body["input"], capture_payload=body):
            with repository.connection() as connection:
                frozen = input_captures.require(connection, dispatched.capture_id)
                assert json.loads(frozen.rendering_json)["request"]["sha256"] == input_captures.digest(input_captures.canonical(body))
