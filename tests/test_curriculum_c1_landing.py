"""The curriculum's path in the plan beside the Reader's automatic follow-ups (mvp-0.39), the tag
it follows (docs/reviews/curriculum-c1-plan-follows-path.md).

(i) The Reader's automatic follow-ups sit in the intent control's maintain lane next to the
    curriculum's reading block: a follow-up the plan serves is a planned check while the reading
    block is the curriculum's step; the follow-up never changes the curriculum's choice or receipt,
    and the curriculum's switch never changes the checks. A follow-up the follow-ups' own gate
    holds (no digest: fail closed) is recorded unplanned, the reading unchanged.
(ii) The activation chain mvp-0.38 -> mvp-0.39 -> mvp-0.40: a bare upgrade from mvp-0.38 activates
    both links; an interrupted mvp-0.40 activation (journal mvp-0.39 -> mvp-0.40) is completed by
    the next CLI command and by ``upgrade``, and refused by an opener without the completion; an
    interrupted mvp-0.39 activation is handed down the chain by the curriculum's completion.

Every model is a fake; nothing leaves the machine.
"""
from __future__ import annotations



from learnloop.algorithm_versions import (
    COLD_RETRY_RESCHEDULE_ALGORITHM_VERSION,
    DELIVERABLE_PLAN_ALGORITHM_VERSION,
    READER_FOLLOWUPS_ALGORITHM_VERSION,
    SUCCESSOR_CHAIN,
)
from learnloop.curriculum import commitments as C
from learnloop.instructional import reader_followups as RF
from tests.helpers import append_config_toml
from tests.reading_path_fixtures import call, context
from tests.curriculum_c1_plan_follows_path_helpers import CURRICULUM_OFF, _at, _c1, _split

C1 = DELIVERABLE_PLAN_ALGORITHM_VERSION
RW6B = READER_FOLLOWUPS_ALGORITHM_VERSION
COLD = COLD_RETRY_RESCHEDULE_ALGORITHM_VERSION
ITEM = "pi_eigen_1"


def test_the_chain_is_rw6b_then_c1():
    assert SUCCESSOR_CHAIN[-50:-47] == (COLD, RW6B, C1) == ("mvp-0.38", "mvp-0.39", "mvp-0.40")


# -- (i) the Reader's follow-ups beside the curriculum's reading block ----------------------------------------


def _followup(c1) -> str:
    """A due ``reader_followup`` Check once on an item of the vault (as the Reader's follow-ups schedule it)."""

    return C.create_commitment(
        c1.repository, action="test_me_later", intent_text="check on your own later", depth_preset="keep_in_touch",
        targets=[{"target_kind": "legacy_practice_item", "target_ref": ITEM}], client_idempotency_key="landing:followup",
        author="learnloop", reason=RF.VIA, due_hint=c1.clock.moment.date().isoformat(),
        provenance={"via": RF.VIA, "purpose": "retention"}).id


def _plan(c1) -> dict:
    call(context(c1.paths.root), "get_daily_plan", {})
    return _split(c1.repository)


def _reset(c1) -> None:
    with c1.repository.connection() as connection:
        connection.execute("DELETE FROM attention_block_events")
        connection.execute("DELETE FROM attention_blocks")
        connection.execute("DELETE FROM daily_plans")
        connection.commit()


def test_i_a_served_follow_up_is_a_planned_check_next_to_c1s_reading(tmp_path, monkeypatch):
    import learnloop.scheduling.intent.followup_gate as G

    c1 = _c1(tmp_path, monkeypatch)
    without = _plan(c1)
    _reset(c1)
    followup = _followup(c1)
    # The follow-ups' serve-time gate passes it (as for a licensed follow-up with no exposure since valuation).
    monkeypatch.setattr(G, "followup_gate", lambda *a, **k: None)
    split = _plan(c1)
    assert any(row["commitment_id"] == followup for row in split["checks"])
    assert _at(split["reading"]) == ("ext_book", "ch_det") and split["reading_path"]["chosen_by"] == "deliverable"
    # The reading and its receipt are the plan's without the follow-up, apart from the build's stamps.
    assert split["reading"] == without["reading"]
    assert {k: v for k, v in split["reading_path"].items()} == without["reading_path"]
    # The curriculum's switch moves the reading, never the checks.
    _reset(c1)
    append_config_toml(c1.paths.root, CURRICULUM_OFF)
    off = _plan(c1)
    assert off["checks"] == split["checks"] and _at(off["reading"]) == ("ext_book", "ch_eigen")


def test_i_a_follow_up_rw6bs_gate_holds_leaves_c1s_reading(tmp_path, monkeypatch):
    c1 = _c1(tmp_path, monkeypatch)
    followup = _followup(c1)
    split = _plan(c1)
    assert [row["commitment_id"] for row in split["checks_unplanned"]] == [followup]  # held: no digest
    assert _at(split["reading"]) == ("ext_book", "ch_det") and split["reading_path"]["chosen_by"] == "deliverable"


# -- (ii) the activation chain -----------------------------------------------------------------------------
