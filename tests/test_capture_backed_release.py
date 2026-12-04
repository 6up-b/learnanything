"""Above the capture tag a model-written text is released only by the capture of what its writer was shown.

Below the tag the predecessor's rule stands: ``diagnosis.chat_shows_recorded_text`` (off by default) releases a
complete write-time record. At the tag the switch no longer decides anything: a text whose record resolves through
an immutable input capture is checked as before (complete, covers the stored text, every input safe), and a text
whose writer kept only the old inline record (an unaccounted producer, or history before the tag) is held back.
"""

from __future__ import annotations

from typing import Any

import pytest

from learnloop.algorithm_versions import (
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG,
    REVISED_PROBE_READING_ALGORITHM_VERSION as OLD,
)
from learnloop.learner_context import HELD_BACK, ContextLimits, RecordedText, learning_context
from learnloop.vault.loader import load_vault
from tests.diagnosis_input_provenance_helpers import (
    SVD_RIGHT,
    SVD_WRONG,
    ProvenanceFake,
    _belief,
    _f2_belief_from_a_renamed_topic,
    _f3_summary_over_a_c4_history_regraded_before_the_freeze,
    _misconception_from,
    _solve_pi_own,
    _trace,
    _wp,
)
from tests.helpers import set_algorithm_version
from tests.mcp_world import build_world, hold_att_held, no_model_calls
from tests.split_live_helpers import at, drain_jobs, split_vault, submit

STATEMENT = "Thinks a cofactor's sign never alternates."


def _switch_on(root) -> None:
    config = root / "learnloop.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[diagnosis]\nchat_shows_recorded_text = true\n",
                      encoding="utf-8")


def _read(root, repository) -> dict[str, Any]:
    return learning_context(load_vault(root), repository, limits=ContextLimits(traces=40))


def _world(tmp_path, monkeypatch, tag):
    no_model_calls(monkeypatch)
    hold_att_held(monkeypatch)
    world = build_world(tmp_path / "w")
    set_algorithm_version(world.paths, tag)
    return world


def test_a_captured_diagnosis_is_released_at_the_tag_without_the_switch(tmp_path):
    """The real doors at the tag: the blind grade, the diagnosis and its hypotheses capture what they were shown.
    With the switch at its default (off) the summary and cause are held while the item can be answered cold, and
    released once it cannot, by their captures alone."""

    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    wrong = submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    held = _trace(_read(paths.root, repository), wrong.attempt_id)
    assert held["diagnosis"]["summary"] is None

    submit(vault, repository, client, answer=SVD_RIGHT, when=at(2))
    shown = _read(paths.root, repository)
    trace = _trace(shown, wrong.attempt_id)
    assert trace["diagnosis"]["summary"] == "The learner keeps the last factor untransposed."
    assert isinstance(trace["diagnosis"]["summary"], RecordedText)
    (cause,) = [entry for entry in shown["open_hypotheses"] if entry["kind"] == "diagnosed_cause"]
    assert cause["statement"] == "The answer goes wrong because the learner misapplies the rule."


@pytest.mark.parametrize("tag, released", [(OLD, True), (TAG, False)])
def test_the_old_switch_releases_an_inline_record_only_below_the_tag(tmp_path, monkeypatch, tag, released):
    """A complete inline record (no capture) from a writer the capture boundary does not account for: the switch
    releases it below the tag; at the tag it is held back whatever the switch says."""

    world = _world(tmp_path, monkeypatch, tag)
    _misconception_from(world, "mc_inline", STATEMENT, attempt_id="att_own")
    _solve_pi_own(world)
    _switch_on(world.root)
    entry = _belief(_read(world.root, world.repository), "mc_inline")
    if released:
        assert entry["statement"] == STATEMENT
    else:
        assert entry["statement"] is None and entry["statement_note"] == HELD_BACK


def test_f2_a_belief_from_a_renamed_generated_topic_is_withheld_at_the_tag(tmp_path, monkeypatch):
    world = _world(tmp_path, monkeypatch, TAG)
    candidate_id = _f2_belief_from_a_renamed_topic(world)
    _solve_pi_own(world)
    _switch_on(world.root)
    entry = next(entry for entry in _read(world.root, world.repository)["misconception_candidates"]
                 if entry["candidate_id"] == candidate_id)
    assert entry["statement"] is None and entry["statement_note"] == HELD_BACK


def test_f3_a_summary_over_a_regraded_c4_child_is_withheld_at_the_tag(tmp_path, monkeypatch):
    world = _world(tmp_path, monkeypatch, TAG)
    _f3_summary_over_a_c4_history_regraded_before_the_freeze(world)
    _solve_pi_own(world)
    _switch_on(world.root)
    trace = _trace(_read(world.root, world.repository), "att_own")
    assert trace["diagnosis"]["summary"] is None and trace["diagnosis"]["summary_note"] == HELD_BACK
    with world.repository.connection() as connection:
        # The old inline record still claims completeness; at the tag it no longer speaks for the text.
        assert _wp().stored_record(connection, "diagnosis", "dg_f3").record.complete
        assert not _wp().stored_record(connection, "diagnosis", "dg_f3", capture_only=True).record.complete
