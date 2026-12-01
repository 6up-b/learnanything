"""K9.17 (mvp-0.79, ``docs/reviews/algorithm-mvp-0.79.md``): a presented probe answer whose grade a later grading
revision released (a hold an adjudication or a regrade cleared) or replaced (a regrade) is read, at its own place in
the episode, as the observation that revision would have made. Below the tag the observation as recorded, exactly."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from learnloop.algorithm_versions import (
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION as BEFORE,
    REVISED_PROBE_READING_ALGORITHM_VERSION as AT,
    SUCCESSOR_CHAIN,
    revised_probe_readings_on,
)
from learnloop.attempts.grade_resolution import append_adjudication_evidence_revision
from learnloop.clock import FrozenClock
from learnloop.diagnosis.probe_episodes import enter_episode, episode_posterior

from learnloop.vault.loader import load_vault

from tests.held_grade_evidence_helpers import _held_apply, attempt_grade_held
from tests.helpers import NOW, append_config_toml
from tests.probe_block_end_helpers import _commit, _submit
from tests.probe_episodes_helpers import ITEM_ID, _setup
from tests.regrade_contract_replay_helpers import _regrade

LO = "lo_svd_definition"
OTHER_ITEM = "pi_svd_define_002"
CLOCK = FrozenClock(NOW)
LATER = NOW + timedelta(hours=1)


def _presented(tmp_path, tag, *, name="vault", block=None, misconception=False):
    """An episode on the LO with the first item's probe served, at ``tag`` (``block``: answers per block, and no
    value stop, so the episode is still open after the first)."""

    root, vault, repository = _setup(tmp_path / name, extra_item=True, algorithm_version=tag)
    if misconception:
        # A misconception on record, so the episode's locked set has a registry hypothesis whose marginal is stored.
        repository.insert_misconception(
            id="mc_svd_eigen", learning_object_id=LO, statement="Confuses SVD with eigendecomposition.",
            facet_ids=["recall"], severity=0.8, clock=CLOCK,
        )
    if block is not None:
        append_config_toml(root, f"[probe.block]\ndefault_block_observations = {block}\n[voi_stopping]\nenabled = false\n")
        vault = load_vault(root)
    episode = enter_episode(vault, repository, LO, clock=CLOCK)
    presentation = _commit(vault, repository, episode, item_id=ITEM_ID)
    return vault, repository, episode, presentation


def _posterior(vault, repository, episode):
    return episode_posterior(vault, repository, repository.probe_episode(episode.id))


def _twin(tmp_path, tag, score):
    """The same episode with the first probe answered once, unheld, at ``score``: what a revision to that score reads
    as."""

    vault, repository, episode, presentation = _presented(tmp_path, tag, name=f"twin_{score}")
    _submit(vault, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=score)
    return _posterior(vault, repository, episode)


def _held(vault, repository, presentation, *, attempt_id="att_held_probe"):
    result = _held_apply(vault, repository, ITEM_ID, {"correctness": 0.0}, attempt_id=attempt_id, when=NOW,
                         attempt_type="diagnostic_probe", presentation_id=presentation.id)
    assert attempt_grade_held(repository, result.attempt_id)
    return result.attempt_id


def _release(vault, repository, attempt_id, *, fraction=1.0, when=LATER, adjudication_id="adj_probe"):
    revision = append_adjudication_evidence_revision(
        repository, attempt_id=attempt_id, resolved_fraction=fraction, adjudication_id=adjudication_id,
        adjudicator_source="human_owner", rationale="valid route", vault=vault, clock=FrozenClock(when),
    )
    assert revision["status"] == "revised" and not attempt_grade_held(repository, attempt_id)


def test_the_tag():
    assert AT == "mvp-0.79" == SUCCESSOR_CHAIN[-1] and SUCCESSOR_CHAIN[-2] == BEFORE == "mvp-0.77"


    assert revised_probe_readings_on(_config(AT)) and not revised_probe_readings_on(_config(BEFORE))


def _config(tag):
    from learnloop.config.schema import LearnLoopConfig

    config = LearnLoopConfig()
    return config.model_copy(update={"algorithms": config.algorithms.model_copy(update={"algorithm_version": tag})})


#: The discriminating card's posterior after one cold full-score answer, and after one low answer (the twins below
#: reach the same values; literal so a change of the twin path cannot move both sides together).
FULL = {"other_or_unknown": 0.013370224952315815, "recall_without_mechanism": 0.02776892874711746,
        "robust_initial_grasp": 0.911239569370203, "unfamiliar": 0.04762127693036372}
LOW = {"other_or_unknown": 0.20488252573146756, "recall_without_mechanism": 0.42552524574997114,
       "robust_initial_grasp": 0.05010940210477623, "unfamiliar": 0.3194828264137851}


# -- the two fail-first tests the design names -------------------------------------------------------------------


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_a_released_hold_moves_the_episode_posterior(tmp_path, tag):
    vault, repository, episode, presentation = _presented(tmp_path, tag)
    prior = _posterior(vault, repository, episode).posterior
    attempt_id = _held(vault, repository, presentation)
    assert _posterior(vault, repository, episode).posterior == prior

    _release(vault, repository, attempt_id)
    released = _posterior(vault, repository, episode)
    if tag == AT:
        # The released answer reads as the full-score answer the adjudication made it, at its place.
        assert released.posterior == pytest.approx(FULL)
        assert released.posterior == pytest.approx(_twin(tmp_path, tag, 4).posterior)
    else:
        assert released.posterior == prior
    # A released hold qualifies as recorded (nothing) on both sides; it was answered.
    assert (released.qualifying_observations, released.total_observations) == (0, 1)


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_a_regrade_of_a_probe_answer_moves_the_episode_posterior(tmp_path, tag):
    vault, repository, episode, presentation = _presented(tmp_path, tag)
    attempt_id = _submit(vault, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=1).attempt_id
    assert _posterior(vault, repository, episode).posterior == pytest.approx(LOW)

    _regrade(vault, repository, attempt_id, {"correctness": 4.0}, when=LATER)
    regraded = _posterior(vault, repository, episode)
    assert regraded.posterior == pytest.approx(FULL if tag == AT else LOW)
    assert (regraded.qualifying_observations, regraded.total_observations) == (1, 1)


# -- what contributes nothing, what is read once --------------------------------------------------------------------


def _expose_before_answering(repository):
    """A tutor answer on the learning object an hour before the probe's answer: every later answer on it is exposed
    (the reveal ledger's window), the probe's included, without priming the probe item."""

    repository.insert_reveal_event(
        {"practice_item_id": OTHER_ITEM, "learning_object_id": LO, "source_kind": "tutor_answer", "amount": 1.0,
         "basis": "tutor_answer"},
        clock=FrozenClock(NOW - timedelta(hours=1)),
    )


def test_a_hold_in_force_and_an_exposed_answer_contribute_nothing(tmp_path):
    # Still held: no revision released it.
    vault, repository, episode, presentation = _presented(tmp_path, AT, name="held")
    prior = _posterior(vault, repository, episode).posterior
    _held(vault, repository, presentation)
    assert _posterior(vault, repository, episode).posterior == prior

    # A hold released after the answer was exposed: the release cannot make it a cold answer.
    vault, repository, episode, presentation = _presented(tmp_path, AT, name="held_exposed")
    _expose_before_answering(repository)
    attempt_id = _held(vault, repository, presentation)
    _release(vault, repository, attempt_id)
    assert _posterior(vault, repository, episode).posterior == prior

    # An exposed answer regraded: still nothing.
    vault, repository, episode, presentation = _presented(tmp_path, AT, name="exposed")
    _expose_before_answering(repository)
    attempt_id = _submit(vault, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=1).attempt_id
    assert _posterior(vault, repository, episode).posterior == prior
    _regrade(vault, repository, attempt_id, {"correctness": 4.0}, when=LATER)
    assert _posterior(vault, repository, episode).posterior == prior


def test_the_latest_revision_is_read_once_and_a_retry_adds_nothing(tmp_path):
    vault, repository, episode, presentation = _presented(tmp_path, AT)
    attempt_id = _submit(vault, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=1).attempt_id
    _regrade(vault, repository, attempt_id, {"correctness": 4.0}, when=LATER)
    _regrade(vault, repository, attempt_id, {"correctness": 4.0}, when=LATER + timedelta(minutes=1))
    twice = _posterior(vault, repository, episode)
    assert twice.posterior == pytest.approx(FULL) and twice.total_observations == 1

    _regrade(vault, repository, attempt_id, {"correctness": 0.0}, when=LATER + timedelta(minutes=2))
    assert _posterior(vault, repository, episode).posterior == pytest.approx(LOW)

    # A second adjudication of a released hold: the latest stands, once.
    vault, repository, episode, presentation = _presented(tmp_path, AT, name="readjudicated")
    held = _held(vault, repository, presentation)
    _release(vault, repository, held)
    _release(vault, repository, held, fraction=0.0, when=LATER + timedelta(minutes=1), adjudication_id="adj_again")
    again = _posterior(vault, repository, episode)
    assert again.posterior == pytest.approx(LOW) and again.total_observations == 1


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_the_recorded_observation_is_never_rewritten(tmp_path, tag):
    vault, repository, episode, presentation = _presented(tmp_path, tag)
    held = _held(vault, repository, presentation)
    recorded = [row["observation"] for row in repository.probe_observations_for_episode(episode.id, as_recorded=True)]
    _release(vault, repository, held)
    assert [row["observation"] for row in repository.probe_observations_for_episode(episode.id, as_recorded=True)] == recorded
    assert recorded[0].grader_channel["observed_outcome"] is None and not recorded[0].updates_belief


# -- the fold, the as-of reader, the stored marginals ---------------------------------------------------------------


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_a_later_answer_folds_against_the_revised_belief(tmp_path, tag):
    vault, repository, episode, presentation = _presented(tmp_path, tag, block=3)
    first = _submit(vault, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=1).attempt_id
    _regrade(vault, repository, first, {"correctness": 4.0}, when=LATER)

    second = _commit(vault, repository, repository.probe_episode(episode.id), item_id=OTHER_ITEM)
    answer = _submit(vault, repository, item_id=OTHER_ITEM, presentation_id=second.id, score=4).attempt_id
    stored = repository.probe_observation_for_attempt(answer)
    assert stored.posterior_before == pytest.approx(FULL if tag == AT else LOW)


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_a_current_decision_reads_a_revision_only_once_it_was_published(tmp_path, tag):
    from learnloop.diagnosis.probe_episodes import effective_posterior_as_of

    vault, repository, episode, presentation = _presented(tmp_path, tag)
    attempt_id = _submit(vault, repository, item_id=ITEM_ID, presentation_id=presentation.id, score=1).attempt_id
    _regrade(vault, repository, attempt_id, {"correctness": 4.0}, when=LATER)

    before = (LATER - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    after = (LATER + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert effective_posterior_as_of(vault, repository, episode.id, before) is None
    read = effective_posterior_as_of(vault, repository, episode.id, after)
    if tag == AT:
        at, posterior = read
        assert posterior == pytest.approx(FULL)
        # The as-of instant is the one the stored reading names (the observation's), so identity marks do not move.
        assert at == repository.probe_observation_for_attempt(attempt_id).created_at
    else:
        assert read is None


def _stored_marginals(repository):
    return {row["scope_id"]: (row["mean"], row["algorithm_version"])
            for row in repository.state_beliefs(scope_type="misconception", belief_key=LO)}


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_a_revision_persists_the_episodes_misconception_marginals_again(tmp_path, tag):
    vault, repository, episode, presentation = _presented(tmp_path, tag, misconception=True)
    held = _held(vault, repository, presentation)
    at_submission = _stored_marginals(repository)
    assert set(at_submission) == {"mc_svd_eigen"}

    # A regrade that validates the route releases the hold (its new grade assesses the criteria): the production
    # door that persists the marginals again in its own transaction.
    _regrade(vault, repository, held, {"correctness": 4.0}, when=LATER)
    assert not attempt_grade_held(repository, held)
    released = _posterior(vault, repository, episode)
    if tag == AT:
        label = next(h.label for h in released.hypothesis_set.hypotheses if h.channel_key == "mc_svd_eigen")
        assert released.posterior != released.prior
        assert _stored_marginals(repository) == {"mc_svd_eigen": (pytest.approx(released.posterior[label]), AT)}
    else:
        assert _stored_marginals(repository) == at_submission


# -- the upgrade, and a rebuild, on a vault with a released hold and a regrade ----------------------------------------


@pytest.fixture
def _cli_process(monkeypatch):
    """This process as the CLI is: the upgrade table's completion is installed."""

    from learnloop import activation_journal
    from learnloop.ops import upgrades

    monkeypatch.setattr(activation_journal, "_COMPLETER", upgrades.complete_interrupted_activation)


#: The ledgers and receipts the revisions are read from: neither the upgrade nor a rebuild writes them.
RAW = ("probe_observations", "probe_presentations", "probe_episodes", "grading_evidence", "raw_grade_events",
       "grade_interpretations", "error_events", "blind_grade_records", "grade_adjudications", "hypothesis_sets")


def _seeded(tmp_path, tag, name):
    """One episode, misconception on record, two answers: the first held and released by a regrade that validates
    its route, the second answered low and regraded to full marks."""

    vault, repository, episode, presentation = _presented(tmp_path, tag, name=name, block=3, misconception=True)
    held = _held(vault, repository, presentation)
    _regrade(vault, repository, held, {"correctness": 4.0}, when=LATER)
    second = _commit(vault, repository, repository.probe_episode(episode.id), item_id=OTHER_ITEM)
    answer = _submit(vault, repository, item_id=OTHER_ITEM, presentation_id=second.id, score=1).attempt_id
    _regrade(vault, repository, answer, {"correctness": 4.0}, when=LATER + timedelta(minutes=5))
    return vault, repository, episode


def _reading(vault, repository, episode):
    """The episode's posterior and its stored misconception marginal, by label (ids differ between vaults)."""

    posterior = _posterior(vault, repository, episode)
    return posterior.posterior, {scope: mean for scope, (mean, _tag) in _stored_marginals(repository).items()}


def _tables(repository, names=None):
    from tests.diagnosis_journey_helpers import snapshot

    return {
        name: sorted((json.dumps(row, sort_keys=True, default=str) for row in rows.values()))
        for name, rows in snapshot(repository).items()
        if (name in names if names else name != "derived_state_rebuilds")
    }


def _rebuild(vault, repository):
    from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state

    rebuild_all_derived_state(load_vault(vault.root), repository, clock=FrozenClock(NOW + timedelta(days=1)))


def test_the_upgrade_reads_the_revisions_already_on_record(tmp_path, _cli_process):
    from learnloop.ops.upgrades import upgrade

    vault, repository, episode = _seeded(tmp_path, BEFORE, "upgraded")
    below_posterior, below_marginals = _reading(vault, repository, episode)
    raw = _tables(repository, RAW)

    result = upgrade(vault.root, to=AT, clock=FrozenClock(NOW + timedelta(days=2)))
    assert result.upgraded and (result.from_version, result.to_version) == (BEFORE, AT)
    upgraded = load_vault(vault.root)
    posterior, marginals = _reading(upgraded, repository, episode)

    # The vault that lived at the tag reads and stores the same.
    live_vault, live_repository, live_episode = _seeded(tmp_path, AT, "live")
    live_posterior, live_marginals = _reading(live_vault, live_repository, live_episode)
    assert posterior == pytest.approx(live_posterior) and posterior != pytest.approx(below_posterior)
    assert marginals == pytest.approx(live_marginals) and marginals != pytest.approx(below_marginals)
    assert {row["algorithm_version"] for row in repository.state_beliefs(scope_type="misconception")} == {AT}
    # No ledger or receipt row is written or rewritten: the upgrade only reads them again.
    assert _tables(repository, RAW) == raw


@pytest.mark.parametrize("tag", [BEFORE, AT])
def test_a_rebuild_reproduces_the_live_rows(tmp_path, tag):
    from learnloop.substrate.shadow_rebuild import shadow_rebuild

    vault, repository, episode = _seeded(tmp_path, tag, "vault")
    reading = _reading(vault, repository, episode)
    raw = _tables(repository, RAW)
    shadow = shadow_rebuild(load_vault(vault.root), observe=lambda v, r: _reading(v, r, episode))
    assert shadow.learner_state_diff["summary"] == {"mastery": 0, "facet": 0, "schedule": 0}
    assert shadow.live_database_unchanged
    # The replay appends none of the ledgers the revisions are read from (the activity tables' first-run backfill
    # shows on both sides of the tag and is not this step's).
    assert not set(shadow.ledger_rows_added) & set(RAW)
    # The replayed copy reads the revisions as the live database does (its stored marginals are the live rows: a
    # rebuild neither clears nor writes them).
    assert shadow.observed_after == shadow.observed_before == reading

    _rebuild(vault, repository)
    assert _tables(repository, RAW) == raw
    assert _reading(load_vault(vault.root), repository, episode) == reading


def test_a_writer_bound_to_another_tag_cannot_commit_a_revisions_marginals(tmp_path, _cli_process):
    from learnloop.db import writer_fence
    from learnloop.db.repositories import Repository
    from learnloop.ops.upgrades import upgrade
    from learnloop.vault.paths import VaultPaths

    vault, repository, episode, presentation = _presented(tmp_path, BEFORE, misconception=True)
    held = _held(vault, repository, presentation)
    assert upgrade(vault.root, to=AT).upgraded
    upgraded = load_vault(vault.root)
    database = VaultPaths(upgraded.root, upgraded.config).sqlite_path
    marginals, raw = _stored_marginals(repository), _tables(repository, RAW)

    # The release and the marginals it persists again commit in one transaction, under the database's tag or not at
    # all: the revision's fenced write (its grading evidence) refuses the whole of it.
    with writer_fence.writing_under(database, BEFORE):
        with pytest.raises(writer_fence.WriterFenceRefusal):
            _regrade(upgraded, Repository(database), held, {"correctness": 4.0}, when=LATER)
    assert _stored_marginals(repository) == marginals and _tables(repository, RAW) == raw

    _regrade(upgraded, Repository(database), held, {"correctness": 4.0}, when=LATER)
    assert _stored_marginals(repository) != marginals
