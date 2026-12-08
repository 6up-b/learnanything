"""Evidence packets §4.2, step EP1: the claim card, one read and a pure build.

Support is only what tested this hypothesis version; a repair's cold result with a zero diagnosis delta is context;
an unmeasured rival gets nothing; later work on the skill is derived at read, so an attempt the rebuilt cache does
not hold is there; the read is a fixed handful of queries whatever the number of claims; the cutoff admits records
by its own rule."""

from __future__ import annotations

from contextlib import closing

from learnloop.db.connection import connect
from learnloop.db.evidence_cutoff import Cutoff
from learnloop.diagnosis.claims import (
    FAILED, NOT_READ, READ, ClaimHead, ClaimRows, build_claims, claim_cards, read_claim_rows, unread_claims,
)
from learnloop.diagnosis.split.history import AttemptRef, VaultHistoryStore
from learnloop.field.claim_attempts import skill_attempt_source
from learnloop.field.outcomes import rebuild_outcome_view

from tests.claim_card_helpers import HYPOTHESES, claim_world
from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history


def _heads(ids):
    rows = {row[0]: row for row in HYPOTHESES}
    return [ClaimHead(id=hypothesis_id, learning_object_id=rows[hypothesis_id][4], statement=rows[hypothesis_id][6],
                      cause_scope="learner_state", status=rows[hypothesis_id][5], created_at=rows[hypothesis_id][7],
                      attempt_id=rows[hypothesis_id][3]) for hypothesis_id in ids]


def _cards(env, ids, cutoff=None):
    with closing(connect(env.repository.sqlite_path)) as connection:
        return {claim.id: claim for claim in claim_cards(connection, cutoff or Cutoff.current(), _heads(ids))}


def _ids(entries):
    return [(entry.kind, entry.source_id) for entry in entries]


def test_support_is_only_what_tested_this_version(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    cards = _cards(env, ["h2", "h1v2", "h1v1", "h3"])
    # o1 pinned bundles of h2 and h1v2 and matched h2: support for h2, against its rival.
    assert _ids(cards["h2"].supported_by) == [("discriminating_observation", "o1")]
    # o3 pinned the same two bundles and matched none (open-set evidence): against both.
    assert _ids(cards["h2"].against) == [("discriminating_observation", "o3")]
    # The open set matched (o3): against every hypothesis whose bundle it pinned; a negative delta (v2) too.
    assert _ids(cards["h1v2"].against) == [("discriminating_observation", "o1"), ("discriminating_observation", "o3"),
                                           ("cold_verification", "v2")]
    assert cards["h1v2"].supported_by == () and cards["h1v2"].last_tested == "2026-09-26T09:00:00Z"
    # A positive delta is support.
    assert _ids(cards["h3"].supported_by) == [("cold_verification", "v3")]
    # The episode's earlier version was never measured: nothing tested it, though its episode's later version was.
    assert cards["h1v1"].untested and cards["h1v1"].last_tested is None
    assert cards["h2"].supported_by[0].revision == "h2"


def test_an_unmeasured_rival_gets_no_support_from_a_cold_check_on_its_facet(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    # h3's verification (v3) names h3 alone; h4, on the same topic, is a rival no check measured.
    cards = _cards(env, ["h3", "h4"])
    assert _ids(cards["h3"].supported_by) == [("cold_verification", "v3")]
    assert cards["h4"].untested
    assert all(entry.source_id != "v3" for entry in cards["h4"].context)


def test_a_repair_that_worked_with_no_diagnosis_delta_is_context_not_against(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    card = _cards(env, ["h2"])["h2"]
    assert ("repair_cold_result", "v1") in _ids(card.context)
    assert all(entry.source_id != "v1" for entry in (*card.supported_by, *card.against))
    # An observation that was not admitted is context too, never support.
    assert ("discriminating_observation", "o2") in _ids(card.context)
    assert ("repair", "rep_1") in _ids(card.context) and ("learner_mark", "mk_1") in _ids(card.context)
    assert card.weight.prior == 0.3 and card.weight.learner_mark == "my_gap" and card.weight.posterior is None


def test_the_card_carries_its_episode_and_legacy_counts(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    card = _cards(env, ["h1v2"])["h1v2"]
    assert (card.episode_key, card.version, card.raised_at, card.raised_attempt_id) == (
        "ep1", 2, "2026-09-20T10:00:00Z", "att_a")
    assert card.episode_attempts == frozenset({"att_a", "att_b"})
    assert card.status_since_at_least == "2026-09-22T10:00:00Z"
    assert (card.legacy.answers_in_episode, card.legacy.recurrence_class_count, card.legacy.learner_confirmed,
            card.legacy.learner_disputed, card.legacy.cold_checks_failed) == (2, 3, 2, 1, 1)
    assert [repair.episode_id for repair in card.legacy.repairs_tried] == ["rep_2"]
    assert dict(card.coverage) == {"evidence": READ, "since": NOT_READ}


def test_the_cutoff_admits_records_by_its_own_rule(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    # The diagnoser's history as of an attempt completed before every observation and verification.
    before = Cutoff.history_v1("att_c", "2026-09-23T00:00:00Z")
    cards = _cards(env, ["h2", "h1v2", "h3"], before)
    assert all(card.untested for card in cards.values())
    assert all(entry.kind != "learner_mark" for entry in cards["h2"].context)
    # The legacy counts are what the old renderings show now, whatever the cutoff.
    assert cards["h1v2"].legacy.cold_checks_failed == 1


def test_the_read_is_a_fixed_handful_whatever_the_number_of_claims(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    counts = []
    for ids in (["h2"], ["h2", "h1v2", "h3", "h4"]):
        with closing(connect(env.repository.sqlite_path)) as connection:
            statements: list[str] = []
            connection.set_trace_callback(statements.append)
            read_claim_rows(connection, Cutoff.current(), _heads(ids))
            connection.set_trace_callback(None)
            counts.append(sum(1 for text in statements if text.lstrip().upper().startswith("SELECT")))
    assert counts[0] == counts[1] == 10


def test_a_part_only_the_card_reads_fails_alone(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    with closing(connect(env.repository.sqlite_path)) as connection:
        connection.execute("ALTER TABLE hypothesis_marks RENAME COLUMN mark TO mark_renamed")
        card = claim_cards(connection, Cutoff.current(), _heads(["h2"]))[0]
    assert dict(card.coverage)["marks"] == FAILED
    assert card.weight.learner_mark is None and _ids(card.supported_by) == [("discriminating_observation", "o1")]


def test_a_store_without_a_database_reads_nothing():
    cards = unread_claims(_heads(["h2"]), Cutoff.current())
    assert dict(cards[0].coverage) == {"evidence": NOT_READ, "since": NOT_READ} and cards[0].untested
    # A head the rows do not hold (no such version) keeps its legacy fields and reads as untested.
    built = build_claims(_heads(["h2"]), ClaimRows(tables=frozenset({"causal_hypotheses"})), Cutoff.current())
    assert built[0].untested and built[0].head.statement == "Confuses a span with a basis"


def test_since_lists_later_work_on_the_skill_including_after_the_last_rebuild(tmp_path):
    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, repository = seed_history(paths)
    store = VaultHistoryStore(vault, repository)
    heads = [ClaimHead.from_record(record)
             for record in store.hypotheses_before(AttemptRef("~", "9999-01-01T00:00:00Z"), list(vault.learning_objects))
             if record.target_facets]
    assert heads
    with closing(connect(paths.sqlite_path)) as connection:
        rebuild_outcome_view(connection, vault)
        # The last answer was made after the rebuild: the cache does not hold it.
        connection.execute("DELETE FROM facet_outcome_observations WHERE attempt_id = 'att_07_svd_future'")
        connection.commit()
        cards = claim_cards(connection, Cutoff.current(), heads, since=skill_attempt_source(connection, vault),
                            facts=True)
    svd = next(card for card in cards if card.head.attempt_id == "att_02_svd_fail")
    later = [entry.attempt_id for entry in svd.since]
    assert "att_07_svd_future" in later and "att_02_svd_fail" not in later
    assert all(entry.shares == "facet" for entry in svd.since)
    assert all(entry.facts is not None and entry.facts.produced_as for entry in svd.since)
    assert dict(svd.coverage)["since"] == READ
    relations = {entry.attempt_id: entry.relation for entry in svd.since}
    assert relations["att_06_svd_fail"] == "same_item"
