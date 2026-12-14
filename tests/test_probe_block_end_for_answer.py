"""The desktop's request to end a check whose answer kept its grade when no next question came (ledger UX-142: such a
check ended on Today with no grade).

The server ends the block only when its own records find no next question, and then records exactly what the block
end an answer closing its block records (the terminal client's reveal runs the same): the block's answers settled,
outstanding presentations invalidated, the feedback-reveal segment opened. A next question, an undecided one, a
dialogue in the block, or an answer outside any check refuses with nothing written. Two callers are serialized, and
an answer whose block already ended gets that block's review back without anything settled again.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from learnloop import ids
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
from learnloop.db.repositories import Repository
from learnloop.diagnosis import probe_controls
from learnloop.diagnosis.probe_blocks import end_diagnostic_block
from learnloop.diagnosis.probe_controls import end_block_after_answer, router_next
from learnloop.diagnosis.probe_episodes import (
    EligibleInstrument,
    enter_episode,
    episode_hypothesis_set,
    resolve_instrument,
)
from learnloop.diagnosis.probe_presentations import commit_presentation
from learnloop.ids import new_ulid
from learnloop.vault.loader import load_vault
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import METHOD_REGISTRY

import learnloop_sidecar.handlers  # noqa: F401 - registers every method
from tests.helpers import NOW, admit_probe_instrument_card, append_config_toml, create_basic_vault
from tests.probe_block_end_helpers import CLOCK, ITEM_2, ITEM_ID, LO_ID, _commit, _grade, _setup, _submit

METHOD = "end_probe_block_for_answer"


def _answered_mid_block(root: Path, *, another_question: bool):
    """A check whose first answer kept its grade (a two-answer block); with ``another_question`` a second instrument
    is still there to serve, otherwise nothing is left to ask."""

    if another_question:
        loaded, repository = _setup(root)
    else:
        paths = create_basic_vault(root / "vault")
        repository = Repository(paths.sqlite_path)
        admit_probe_instrument_card(repository, items=(ITEM_ID,))
        loaded = load_vault(paths.root)
    # A block of two answers, so that the first one leaves it open (value stopping would end it there).
    append_config_toml(loaded.root, "[voi_stopping]\nenabled = false")
    loaded = load_vault(loaded.root)
    episode = enter_episode(loaded, repository, LO_ID, clock=CLOCK)
    presentation = _commit(loaded, repository, episode, item_id=ITEM_ID)
    result = _submit(loaded, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=3)
    assert result.probe_block_end is None
    assert repository.probe_episode(episode.id).status == "in_progress"
    return loaded, repository, episode, result.attempt_id


def _context(root: Path) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(root)
    ctx.post_attempt_worker.autostart = False
    return ctx


def _call(ctx: SidecarContext, attempt_id: str):
    spec = METHOD_REGISTRY[METHOD]
    return spec.handler(ctx, spec.params_model.model_validate({"attemptId": attempt_id}))


class _VaultIds:
    """Each vault mints its ULIDs from a stream of its own, every stream started alike at the test's instant: twin
    vaults whose steps draw ids in the same order get the same ids however the test interleaves them, and no vault
    mints an id it already holds.

    Twins with different ids differ in more than ids: a check's robust ensemble is seeded from its episode's id, so
    each twin's selection rows carry its own seed and robust score, numbers no mask can tell from a real difference.
    """

    def __init__(self, monkeypatch) -> None:
        monkeypatch.setattr(ids, "_wall_clock_ms", lambda: int(NOW.timestamp() * 1000))
        monkeypatch.setattr(ids, "secrets", SimpleNamespace(randbits=lambda bits: 0))
        monkeypatch.setattr(ids, "_last_timestamp_ms", -1)
        monkeypatch.setattr(ids, "_last_randomness", 0)
        self._positions: dict[str, tuple[int, int]] = {}

    @contextmanager
    def of(self, vault: str):
        ids._last_timestamp_ms, ids._last_randomness = self._positions.get(vault, (-1, 0))
        try:
            yield
        finally:
            self._positions[vault] = (ids._last_timestamp_ms, ids._last_randomness)


_ULID = re.compile(r"[0-9A-HJKMNP-TV-Z]{26}")
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}[T ][0-9:.]+(?:Z|[+-]\d{2}:?\d{2})?")
# A digest is a run of hex with a letter in it, never the digits of a number: a bare run of 16 hex characters also
# matched a float's fraction and a long integer, so twins differing in a number compared equal unless it printed short.
_DIGEST = re.compile(r"(?<![0-9.])(?=[0-9]*[a-f])[0-9a-f]{16,}")


def _contents(sqlite_path: Path) -> dict[str, list[str]]:
    """Every table's rows, normalized so twin vaults compare: ids, times and digests (which fold ids) masked, numbers
    kept whole, hash columns dropped, each table's rows sorted."""

    connection = sqlite3.connect(sqlite_path)
    try:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        out: dict[str, list[str]] = {}
        for name in names:
            cursor = connection.execute(f'SELECT * FROM "{name}"')
            columns = [column[0] for column in cursor.description]
            rows = []
            for row in cursor.fetchall():
                kept = {column: value for column, value in zip(columns, row, strict=True) if "hash" not in column}
                text = json.dumps(kept, sort_keys=True, default=str)
                rows.append(_DIGEST.sub("<h>", _TIME.sub("<t>", _ULID.sub("<id>", text))))
            out[name] = sorted(rows)
        return out
    finally:
        connection.close()


def _block_facts(repository: Repository, episode_id: str) -> dict:
    episode = repository.probe_episode(episode_id)
    return {
        "status": episode.status,
        "completion_reason": episode.completion_reason,
        "presentations": sorted((p.practice_item_id, p.status, p.end_reason)
                                for p in repository.probe_presentations_for_episode(episode_id)),
        "segments": sorted(segment.reason for segment in repository.state_segments_for_learning_object(LO_ID)),
    }


def test_with_no_next_question_the_block_ends_with_the_rows_the_existing_block_end_writes(tmp_path, monkeypatch):
    # Twin checks in the same state: one ended by the block end the terminal client's reveal runs, one by the method.
    vault_ids = _VaultIds(monkeypatch)
    with vault_ids.of("direct"):
        direct_vault, direct_repo, direct_episode, direct_attempt = _answered_mid_block(tmp_path / "direct",
                                                                                       another_question=False)
    with vault_ids.of("served"):
        served_vault, served_repo, served_episode, served_attempt = _answered_mid_block(tmp_path / "served",
                                                                                       another_question=False)
    # Opening a library writes its own rows (projections, a rebuild record): both twins are opened first.
    with vault_ids.of("direct"):
        _context(direct_vault.root)
    with vault_ids.of("served"):
        served = _context(served_vault.root)
    assert _contents(direct_repo.sqlite_path) == _contents(served_repo.sqlite_path)

    with vault_ids.of("direct"):
        expected = end_diagnostic_block(direct_vault, direct_repo, direct_episode, ai_client=None)
    with vault_ids.of("served"):
        payload = _call(served, served_attempt)

    assert _contents(served_repo.sqlite_path) == _contents(direct_repo.sqlite_path)
    assert _block_facts(served_repo, served_episode.id) == _block_facts(direct_repo, direct_episode.id)
    assert payload["status"] == expected["status"] and payload["route"] == expected["route"]
    assert payload["completionReason"] == expected["completion_reason"]
    assert payload["recovered"] is False
    # The answer's grade comes back in the block end the desktop's review reads, marked as a block end's always is.
    released = payload["releasedFeedback"]
    assert [entry["attemptId"] for entry in released] == [served_attempt]
    assert [entry["attempt_id"] for entry in expected["released_feedback"]] == [direct_attempt]
    assert released[0]["rubricScore"] == 3 and released[0]["heldForReview"] is False


def test_a_repeat_after_a_lost_response_returns_the_ended_blocks_review_and_settles_nothing(tmp_path):
    loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path, another_question=False)
    ctx = _context(loaded.root)
    first = _call(ctx, attempt_id)
    contents = _contents(repository.sqlite_path)

    again = _call(ctx, attempt_id)

    assert _contents(repository.sqlite_path) == contents
    assert again["recovered"] is True
    assert [(entry["attemptId"], entry["rubricScore"], entry["feedbackMd"]) for entry in again["releasedFeedback"]] == [
        (entry["attemptId"], entry["rubricScore"], entry["feedbackMd"]) for entry in first["releasedFeedback"]]
    assert (again["status"], again["route"]) == (first["status"], first["route"])


def test_a_second_caller_racing_the_first_writes_nothing_more(tmp_path, monkeypatch):
    """Another process asks for the same block while this one has validated it and not yet ended it: the second
    waits for the first's transaction, then finds the block ended and reads its review back."""

    vault_ids = _VaultIds(monkeypatch)
    with vault_ids.of("raced"):
        loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path / "raced", another_question=False)
    with vault_ids.of("single"):
        single_vault, single_repo, _single_episode, single_attempt = _answered_mid_block(tmp_path / "single",
                                                                                        another_question=False)
        end_block_after_answer(single_vault, single_repo, single_attempt)

    second: dict = {}
    real_next = probe_controls.next_probe_item

    def other_caller() -> None:
        second["result"] = end_block_after_answer(load_vault(loaded.root), Repository(repository.sqlite_path),
                                                  attempt_id)

    def next_while_another_caller_asks(*args, **kwargs):
        if "thread" not in second:
            second["thread"] = threading.Thread(target=other_caller)
            second["thread"].start()
            # The other caller gets as far as it can before this one ends the block.
            second["thread"].join(timeout=1.0)
        return real_next(*args, **kwargs)

    monkeypatch.setattr(probe_controls, "next_probe_item", next_while_another_caller_asks)
    with vault_ids.of("raced"):
        first = end_block_after_answer(loaded, repository, attempt_id)
        second["thread"].join(timeout=30)

    # One block end's rows, as a single caller leaves them: the second settled and segmented nothing again.
    assert _contents(repository.sqlite_path) == _contents(single_repo.sqlite_path)
    assert first.block_end is not None and not first.recovered
    assert second["result"].recovered is True


def test_a_next_question_refuses_and_nothing_is_written(tmp_path):
    loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path, another_question=True)
    ctx = _context(loaded.root)
    contents = _contents(repository.sqlite_path)

    with pytest.raises(SidecarError) as refused:
        _call(ctx, attempt_id)

    assert (refused.value.code, refused.value.retryable) == ("probe_block_continues", True)
    assert refused.value.message == "This check has another question. Its grades are shown together when it ends."
    assert _contents(repository.sqlite_path) == contents


def _instrument(loaded, repository, episode, item_id: str) -> EligibleInstrument:
    item = loaded.practice_items[item_id]
    instrument, slot_map = resolve_instrument(loaded, repository, item, episode_hypothesis_set(repository, episode))
    return EligibleInstrument(item=item, instrument=instrument, slot_map=slot_map, expected_information_gain=0.0,
                              selection_objective="dialogue_block")


def _answer_independently(loaded, repository, item_id: str) -> None:
    """An ordinary answer on the item: from then on it is never a probe instrument (the never-before-seen rule)."""

    apply_attempt(loaded, repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=item_id, learner_answer_md="answer", attempt_type="independent_attempt"),
        attempt_id=new_ulid(), grade=_grade(4), grading_source="ai"), clock=CLOCK)


def test_a_dialogue_in_the_block_refuses_though_no_instrument_is_left(tmp_path):
    """The answer is an ordinary probe's; a dialogue was opened in the same block after it. Dialogue turns are kept out
    of instrument selection, so "nothing left to serve" does not mean the dialogue is done."""

    loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path, another_question=True)
    episode = repository.probe_episode(episode.id)
    commit_presentation(loaded, repository, episode, _instrument(loaded, repository, episode, ITEM_2),
                        extra_selection_components={"dialogue_block_id": "blk_1"}, clock=CLOCK)
    _answer_independently(loaded, repository, ITEM_2)
    assert probe_controls.next_probe_item(loaded, repository, LO_ID) is None
    ctx = _context(loaded.root)
    contents = _contents(repository.sqlite_path)

    with pytest.raises(SidecarError) as refused:
        _call(ctx, attempt_id)

    assert refused.value.code == "probe_block_continues"
    assert _contents(repository.sqlite_path) == contents


def _router_decision(repository: Repository) -> str:
    decision_id = new_ulid()
    with repository.connection() as connection:
        connection.execute(
            "INSERT INTO router_decisions(id, receipt_key, decision_kind, surface, mode, policy, algorithm_version, "
            "log_version, snapshot_hash, candidates_json, exclusions_json, candidate_count, chosen_ref, propensity, "
            "propensity_kind, detail_json, created_at) VALUES (?, ?, 'learner_pick', 'learner_probe', 'objective', "
            "'p', ?, 'v', 'h', '[]', '[]', 0, 'probe', 1, 'deterministic', '{}', '2026-10-12T09:00:00Z')",
            (decision_id, decision_id, LATEST_ALGORITHM_VERSION))
        connection.commit()
    return decision_id


def test_an_undecided_router_question_refuses_and_the_lookup_writes_nothing(tmp_path):
    """The router's pin stands on an item that has since become ineligible: the router's own resolver retires that pin
    as it reads (and says it is undecided). The admission check reads the same state without retiring anything."""

    loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path, another_question=True)
    episode = repository.probe_episode(episode.id)
    pin = commit_presentation(loaded, repository, episode, _instrument(loaded, repository, episode, ITEM_2),
                              extra_selection_components={"causal_probe": {"router_decision_id": _router_decision(
                                  repository)}}, clock=CLOCK)
    _answer_independently(loaded, repository, ITEM_2)
    ctx = _context(loaded.root)
    contents = _contents(repository.sqlite_path)

    with pytest.raises(SidecarError) as refused:
        _call(ctx, attempt_id)

    assert (refused.value.code, refused.value.retryable) == ("probe_block_uncertain", True)
    assert refused.value.message == "LearnLoop couldn’t tell whether this check has another question. Try again."
    assert _contents(repository.sqlite_path) == contents
    assert repository.probe_presentation(pin.id).status in ("selected", "served")
    # The real resolver, by contrast, retires the pin as it reads: why the check above does not call it.
    assert router_next(loaded, repository, LO_ID, episode_id=episode.id).state == "pending"
    assert repository.probe_presentation(pin.id).status not in ("selected", "served")


def test_an_answer_outside_any_check_refuses(tmp_path):
    loaded, repository, episode, _ = _answered_mid_block(tmp_path, another_question=False)
    ordinary = apply_attempt(loaded, repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=ITEM_ID, learner_answer_md="answer", attempt_type="independent_attempt"),
        attempt_id=new_ulid(), grade=_grade(4), grading_source="ai"), clock=CLOCK)
    ctx = _context(loaded.root)
    contents = _contents(repository.sqlite_path)

    with pytest.raises(SidecarError) as refused:
        _call(ctx, ordinary.attempt_id)

    assert (refused.value.code, refused.value.retryable) == ("probe_block_not_open", False)
    assert _contents(repository.sqlite_path) == contents
