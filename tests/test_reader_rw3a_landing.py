"""Reader RW3a landing onto main after router R2a (docs/reviews/reader-hook-rw3a.md).

RW3a's "check me" proposes one item on the cue's Learning Object
(``reader.cue_action``, under the Reader's caller) and the shell opens it as a
learner pick through ``plan_learner_pick`` (``app/readerCheck.ts``). At
mvp-0.23 ``plan_learner_pick`` logs the pick block's own router decision and
plan presentation (router R2a, review F4). The composition:

* the Reader's tap logs no router decision and no presentation, so the pick's
  is the only one: one decision, one presentation, one delivery naming it;
* the answer, sent with the pick step's ``presentationId`` (``readerCheckOffer``
  carries it since this landing), binds by presentation, not by R1's labelled
  session-rule fallback.
"""

from __future__ import annotations

import sqlite3

import pytest

import learnloop_sidecar.handlers  # noqa: F401 - registers the RPCs
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION, ROUTER_STAGED_FRAME_ALGORITHM_VERSION
from learnloop.db.connection import connect
from learnloop.db.stores.source_service import interventions
from learnloop.router.outcomes import derive_router_outcomes

from tests.reader_rw3a_landing_helpers import CASES, _call, _counts, _picked, _world

def _version(case: str) -> str:
    # A new pick block needs an open plan without the checked item. At this tag the items are valued without their
    # difficulty labels since the second version floor, and no budget gives such a plan (a small one closes at once,
    # a larger one plans the checked item), so that case runs at the head, where the plan holds the other item.
    return LATEST_ALGORITHM_VERSION if case == "new_pick_block" else ROUTER_STAGED_FRAME_ALGORITHM_VERSION


@pytest.mark.parametrize("case", sorted(CASES))
def test_check_me_goes_through_the_plan_path_and_is_logged_once(tmp_path, monkeypatch, case):
    paths, ctx = _world(tmp_path, monkeypatch, version=_version(case))
    _session_id, check, result, before = _picked(ctx, paths, CASES[case])
    step = result["step"]
    assert step["kind"] == "item" and step["practiceItemId"] == check["practiceItemId"]
    assert step["presentationId"]
    after = _counts(paths)
    assert after["plan_presentations"] - before["plan_presentations"] == 1
    with sqlite3.connect(paths.sqlite_path) as connection:
        connection.row_factory = sqlite3.Row
        presentation = connection.execute("SELECT * FROM plan_presentations WHERE id = ?",
                                          (step["presentationId"],)).fetchone()
        decision = connection.execute("SELECT * FROM router_decisions WHERE id = ?",
                                      (presentation["router_decision_id"],)).fetchone()
        repeated = connection.execute(
            "SELECT receipt_key FROM router_decisions GROUP BY receipt_key HAVING COUNT(*) > 1"
        ).fetchall()
        [delivery] = interventions(connection)
    assert presentation["practice_item_id"] == check["practiceItemId"]
    assert repeated == []
    if case == "open_list":
        assert presentation["origin"] == "open_list" and decision is None
        assert after["router_decisions"] == before["router_decisions"]
        assert delivery["router_decision_id"] is None
        return
    assert decision["receipt_key"] == f"plan_block:{step['blockId']}"
    if case == "new_pick_block":
        # R2a review F4: the pick block's own decision, the learner's choice.
        assert presentation["origin"] == "learner_pick"
        assert (decision["learner_pick"], decision["propensity"]) == (1, None)
        assert after["router_decisions"] - before["router_decisions"] == 1
    else:
        # A planned item opened from the list is simply served by its block.
        assert decision["learner_pick"] == 0 and presentation["origin"] != "learner_pick"
    assert decision["chosen_practice_item_id"] == check["practiceItemId"]
    assert delivery["router_decision_id"] == decision["id"]
    assert result["proposalPick"]["routerDecisionId"] == decision["id"]


@pytest.mark.parametrize("case", ["new_pick_block", "planned"])
def test_the_answer_to_a_check_binds_by_the_picks_presentation(tmp_path, monkeypatch, case):
    paths, ctx = _world(tmp_path, monkeypatch)
    session_id, check, result, _before = _picked(ctx, paths, CASES[case])
    step = result["step"]
    # What the shell sends (readerCheckOffer -> planPresentationForServe).
    submitted = _call(ctx, "submit_attempt", {
        "sessionId": session_id, "practiceItemId": check["practiceItemId"], "answerMd": "My answer.",
        "attemptType": "independent_attempt", "hintsUsed": 0,
        "selfGrade": {"criterionPoints": {"correctness": 4}, "confidence": 4},
        "schedulerCandidateId": step.get("schedulerCandidateId"),
        "planPresentationId": step["presentationId"],
    })
    with connect(paths.sqlite_path, read_only=True) as connection:
        bound = connection.execute("SELECT plan_presentation_id FROM practice_attempts WHERE id = ?",
                                   (submitted["attemptId"],)).fetchone()[0]
        decision_id = connection.execute("SELECT router_decision_id FROM plan_presentations WHERE id = ?",
                                         (step["presentationId"],)).fetchone()[0]
        outcomes = {row["decision_id"]: row for row in derive_router_outcomes(connection, reader_exposures=None)}
    assert bound == step["presentationId"]
    outcome = outcomes[decision_id]
    assert (outcome["action_status"], outcome["action_attempt_id"], outcome["action_binding"]) == (
        "taken", submitted["attemptId"], "presentation",
    )
