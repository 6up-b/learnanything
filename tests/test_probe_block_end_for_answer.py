"""The desktop's request to end a check whose answer kept its grade when no next question came (UX journey audit part
4, UX-142: retainer-r4 #32-34 ended on Today with no grade).

The server ends the block only when its own records find no next question, and then records exactly what the block
end an answer closing its block records (the terminal client's reveal runs the same): the block's answers settled,
outstanding presentations invalidated, the feedback-reveal segment opened. A next question, an undecided one, or an
answer outside the open block refuses with nothing written.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from learnloop.db.repositories import Repository
from learnloop.diagnosis import probe_controls
from learnloop.diagnosis.probe_blocks import end_diagnostic_block
from learnloop.diagnosis.probe_controls import PENDING, RouterNext
from learnloop.diagnosis.probe_episodes import enter_episode
from learnloop.vault.loader import load_vault
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import METHOD_REGISTRY

import learnloop_sidecar.handlers  # noqa: F401 - registers every method
from tests.helpers import admit_probe_instrument_card, append_config_toml, create_basic_vault
from tests.probe_block_end_helpers import CLOCK, ITEM_2, ITEM_ID, LO_ID, _commit, _setup, _submit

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


def _table_counts(sqlite_path: Path) -> dict[str, int]:
    connection = sqlite3.connect(sqlite_path)
    try:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
        return {name: connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0] for name in names}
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


def test_with_no_next_question_the_block_ends_with_the_rows_the_existing_block_end_writes(tmp_path):
    # Twin checks in the same state: one ended by the block end the terminal client's reveal runs, one by the method.
    direct_root, served_root = tmp_path / "direct", tmp_path / "served"
    direct_vault, direct_repo, direct_episode, direct_attempt = _answered_mid_block(direct_root, another_question=False)
    served_vault, served_repo, served_episode, served_attempt = _answered_mid_block(served_root, another_question=False)
    # Opening a library writes its own rows (projections, a rebuild record): both twins are opened first.
    _context(direct_vault.root)
    served = _context(served_vault.root)
    assert _table_counts(direct_repo.sqlite_path) == _table_counts(served_repo.sqlite_path)

    expected = end_diagnostic_block(direct_vault, direct_repo, direct_episode, ai_client=None)
    payload = _call(served, served_attempt)

    assert _table_counts(served_repo.sqlite_path) == _table_counts(direct_repo.sqlite_path)
    assert _block_facts(served_repo, served_episode.id) == _block_facts(direct_repo, direct_episode.id)
    assert payload["status"] == expected["status"] and payload["route"] == expected["route"]
    assert payload["completionReason"] == expected["completion_reason"]
    # The answer's grade comes back in the block end the desktop's review reads, marked as a block end's always is.
    released = payload["releasedFeedback"]
    assert [entry["attemptId"] for entry in released] == [served_attempt]
    assert [entry["attempt_id"] for entry in expected["released_feedback"]] == [direct_attempt]
    assert released[0]["rubricScore"] == 3 and released[0]["heldForReview"] is False
    # Asking again finds the block ended: refused, nothing more written.
    counts = _table_counts(served_repo.sqlite_path)
    with pytest.raises(SidecarError) as again:
        _call(served, served_attempt)
    assert (again.value.code, again.value.retryable) == ("probe_block_not_open", False)
    assert _table_counts(served_repo.sqlite_path) == counts


def test_a_next_question_refuses_and_nothing_is_written(tmp_path):
    loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path, another_question=True)
    ctx = _context(loaded.root)
    counts, facts = _table_counts(repository.sqlite_path), _block_facts(repository, episode.id)

    with pytest.raises(SidecarError) as refused:
        _call(ctx, attempt_id)

    assert (refused.value.code, refused.value.retryable) == ("probe_block_continues", True)
    assert refused.value.message == "This check has another question. Its grades are shown together when it ends."
    assert _table_counts(repository.sqlite_path) == counts
    assert _block_facts(repository, episode.id) == facts
    assert ITEM_2 not in {p.practice_item_id for p in repository.probe_presentations_for_episode(episode.id)}


def test_an_undecided_next_question_refuses_and_nothing_is_written(tmp_path, monkeypatch):
    loaded, repository, episode, attempt_id = _answered_mid_block(tmp_path, another_question=False)
    # The probe router owns the episode and has not decided its next question yet.
    monkeypatch.setattr(probe_controls, "router_next",
                        lambda *_args, **_kwargs: RouterNext(PENDING, str(episode.id)))
    ctx = _context(loaded.root)
    counts, facts = _table_counts(repository.sqlite_path), _block_facts(repository, episode.id)

    with pytest.raises(SidecarError) as refused:
        _call(ctx, attempt_id)

    assert (refused.value.code, refused.value.retryable) == ("probe_block_uncertain", True)
    assert refused.value.message == "LearnLoop couldn’t tell whether this check has another question. Try again."
    assert _table_counts(repository.sqlite_path) == counts
    assert _block_facts(repository, episode.id) == facts


def test_an_answer_outside_any_check_refuses(tmp_path):
    from learnloop.attempts.attempts import ApplyAttemptInput, AttemptDraft, apply_attempt
    from learnloop.ids import new_ulid
    from tests.probe_block_end_helpers import _grade

    loaded, repository, episode, _ = _answered_mid_block(tmp_path, another_question=False)
    ordinary = apply_attempt(loaded, repository, ApplyAttemptInput(
        draft=AttemptDraft(practice_item_id=ITEM_ID, learner_answer_md="answer", attempt_type="independent_attempt"),
        attempt_id=new_ulid(), grade=_grade(4), grading_source="ai"), clock=CLOCK)
    facts = _block_facts(repository, episode.id)

    with pytest.raises(SidecarError) as refused:
        _call(_context(loaded.root), ordinary.attempt_id)

    assert (refused.value.code, refused.value.retryable) == ("probe_block_not_open", False)
    assert _block_facts(repository, episode.id) == facts
