"""'Teach me this' on feedback: a lesson on the answer's own topic, asked for through IH3's request ledger.

``plan_something_else_options`` and ``learner_action.options`` take the answer the feedback is on; its topic is then the
lesson option (one option per kind as ever), with the reason the router stored for it where it scored it. The choice
reads that same list, so it never opens the router's topic instead; the preference row names the answer, so the lesson's
brief reads this miss (IH7). The acceptance model's inputs are frozen only for a topic the router scored. Nothing stored
is read differently: rows written without an answer are byte for byte what they were, a learner-state replay finds no
difference, and the acceptance model gains an observation only for a scored topic. Fakes only; no model call.
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Any

import pytest

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.daily_plan import learner_action as LA
from learnloop.daily_plan.engine import advance
from learnloop.db.stores import router as router_store
from learnloop.router import lesson_suggestions as LS
from learnloop.router_objective import preferences as PF

from tests.daily_plan_fakes import record_attempt
from tests.router_mixture_helpers import mixture_env
from tests.router_model_fakes import fake_runtime
from tests.te3b_offers_helpers import offerable  # noqa: F401 - the fixture

QUIET = "[router_objective]\nstop_coin = 0.0\n"
#: The pinned candidates (tests/te3b_offers_helpers.py): lo_diag, lo_m2 (cold_failing) and lo_p1. lo_r1 is in the vault
#: and no candidate.
SCORED, UNSCORED = "lo_m2", "lo_r1"

pytestmark = pytest.mark.usefixtures("offerable")


def _env(tmp_path):
    env = mixture_env(tmp_path, fake_runtime(), version=LATEST_ALGORITHM_VERSION, toml=QUIET, session_id="s1")
    _record, step = advance(env, serve=True)  # the plan is open, mid-block: no draw is waiting
    assert step["kind"] == "item"
    return env


def _missed(env, lo: str, item: str) -> str:
    env.clock.advance(1)
    return record_attempt(env.repository, item, lo, env.clock.now() - timedelta(seconds=5), session_id=env.session_id)


def _lesson(live: LA.Options) -> LA.Option:
    return next(option for option in live.options if option.kind == LA.LESSON)


def _preferences(env) -> list[dict[str, Any]]:
    with env.repository.connection() as connection:
        return router_store.learner_preference_rows(connection)


def test_on_feedback_the_lesson_option_is_the_answers_own_topic_with_its_reason(tmp_path):
    env = _env(tmp_path)
    plain = LA.options(env)
    router_lesson = _lesson(plain)
    assert router_lesson.ref != f"lesson_offer:{UNSCORED}"
    unscored = LA.options(env, attempt_id=_missed(env, UNSCORED, "pi_r1a"))
    lesson = _lesson(unscored)
    assert lesson.ref == f"lesson_offer:{UNSCORED}"
    assert lesson.label == f"Learn {env.vault.learning_objects[UNSCORED].title}"
    # Nothing on record says why beyond the learner asking: no reason line.
    assert lesson.why is None and lesson.reason is None and not lesson.plans_pick
    assert lesson.minutes == router_lesson.minutes
    # One option per kind; every other option is the plan's own, as without the answer.
    kinds = [option.kind for option in unscored.options]
    assert len(kinds) == len(set(kinds))
    assert [(o.kind, o.ref) for o in unscored.options if o.kind != LA.LESSON] == \
        [(o.kind, o.ref) for o in plain.options if o.kind != LA.LESSON]
    scored = _lesson(LA.options(env, attempt_id=_missed(env, SCORED, "pi_m2a")))
    assert scored.ref == f"lesson_offer:{SCORED}"
    assert scored.why == "Your last two checks on it didn't come out right." and scored.reason == "cold_failing"
    # The router's own lesson carries its reason too, and an answer that names nothing in the vault changes nothing.
    assert router_lesson.why and router_lesson.reason in ("new_goal", "cold_failing", "below_band", "cold_missed")
    assert unscored.view()["options"][[o.kind for o in unscored.options].index(LA.LESSON)]["why"] is None
    assert _lesson(LA.options(env, attempt_id="att_nowhere")).ref == router_lesson.ref


def test_the_choice_reads_the_same_list_and_writes_the_request_naming_the_answer(tmp_path):
    env = _env(tmp_path)
    attempt = _missed(env, UNSCORED, "pi_r1a")
    lesson = _lesson(LA.options(env, attempt_id=attempt))
    made = LA.choose(env, kind=LA.LESSON, ref=lesson.ref, surface="feedback", attempt_id=attempt, note_md=None,
                     preference_id="p_teach")
    assert made.outcome == "lesson" and made.ref == f"lesson_offer:{UNSCORED}"
    assert made.lesson == {"learning_object_ids": [UNSCORED], "title": env.vault.learning_objects[UNSCORED].title}
    [row] = _preferences(env)
    assert row["attempt_id"] == attempt and row["chosen_kind"] == LA.LESSON and row["chosen_ref"] == lesson.ref
    assert row["surface"] == "feedback" and row["served_decision_id"] == made.served_decision_id
    with env.repository.connection() as connection:
        decision = dict(connection.execute("SELECT * FROM router_decisions WHERE id = ?",
                                           (made.served_decision_id,)).fetchone())
    assert decision["decision_kind"] == "learner_pick" and decision["chosen_learning_object_id"] == UNSCORED
    assert json.loads(decision["detail_json"])["self_selected"] is True


def test_a_client_that_showed_the_routers_topic_gets_that_topic_and_a_stale_lesson_is_never_another(tmp_path):
    env = _env(tmp_path)
    attempt = _missed(env, UNSCORED, "pi_r1a")
    router_ref = _lesson(LA.options(env)).ref
    # Options read without the answer (an older client), the choice sent with it: the topic it named is opened.
    made = LA.choose(env, kind=LA.LESSON, ref=router_ref, surface="feedback", attempt_id=attempt, note_md=None,
                     preference_id="p_old_client")
    assert made.ref == router_ref
    # A lesson the plan can no longer offer is refused, never swapped for another topic.
    with pytest.raises(LA.PreferenceError) as refused:
        LA.choose(env, kind=LA.LESSON, ref="lesson_offer:lo_gone", surface="feedback", attempt_id=attempt, note_md=None,
                  preference_id="p_stale")
    assert refused.value.code == "no_longer_available"
    assert [row["id"] for row in _preferences(env)] == ["p_old_client"]


@pytest.fixture
def offer_first(monkeypatch):
    """The mix serves the pinned offer (lo_diag) whenever it is in the support, at its exact logged probability."""

    from dataclasses import replace

    from learnloop.router_objective import mix

    real = mix.draw

    def fake(support, parts, weights, epsilon, seed):
        drawn = real(support, parts, weights, epsilon, seed)
        match = next((option for option in support if str(option).startswith("lesson_offer:lo_diag")), None)
        return replace(drawn, chosen=match, propensity=drawn.pi[match]) if match is not None else drawn

    monkeypatch.setattr(mix, "draw", fake)


def _waiting_offer(env) -> dict[str, Any]:
    """Serve and answer until the feedback prefetch draws the first boundary: the offer, open and unanswered."""

    from learnloop.router_objective import mix
    from tests.router_mixture_helpers import rows

    for _ in range(8):
        env.clock.advance(2)
        _record, step = advance(env, serve=False)
        if any(row["policy"] == mix.POLICY for row in rows(env)):
            assert step["kind"] == "lesson_offer"
            return step
        _record, step = advance(env, serve=True)
        record_attempt(env.repository, step["practice_item_id"], step["learning_object_id"], env.clock.now(),
                       session_id=env.session_id)
    raise AssertionError("the objective never decided a boundary")


def test_with_an_offer_waiting_on_another_topic_the_asked_lesson_replaces_it(tmp_path, offer_first):
    from learnloop.daily_plan import engine as E
    from learnloop.router.outcomes import derive_router_outcomes

    env = _env(tmp_path)
    step = _waiting_offer(env)
    # On the offer's own topic the lesson option is the plan's own pick: choosing it agrees, nothing new is served.
    same = _lesson(LA.options(env, attempt_id=_missed(env, "lo_diag", "pi_diag_easy")))
    assert same.plans_pick and same.ref == "lesson_offer:lo_diag"
    attempt = _missed(env, SCORED, "pi_m2a")
    live = LA.options(env, attempt_id=attempt)
    lesson = _lesson(live)
    assert lesson.ref == f"lesson_offer:{SCORED}" and not lesson.plans_pick and live.parent_is_offer
    made = LA.choose(env, kind=LA.LESSON, ref=lesson.ref, surface="feedback", attempt_id=attempt, note_md=None,
                     preference_id="p_over_offer")
    assert made.outcome == "lesson" and made.lesson["learning_object_ids"] == [SCORED]
    # The waiting offer on lo_diag ended superseded (the plan's act, never the learner's answer), as a placed block ends
    # it, and its decision reads overridden.
    record = E.latest_today(env)
    assert record.open_lesson_offer() is None and any(b.id == step["block_id"] for b in record.blocks)
    with env.repository.connection() as connection:
        status = {row["decision_id"]: row["action_status"] for row in derive_router_outcomes(connection, reader_exposures=())}
    assert status[live.decision_id] == "overridden"


def test_the_ih7_brief_reads_the_miss_the_learner_asked_from(tmp_path):
    from learnloop.teacher import diagnosed_sources as DS

    env = _env(tmp_path)
    attempt = _missed(env, UNSCORED, "pi_r1a")
    with env.repository.connection() as connection:
        # The miss's live diagnosis is still being written (a queued job), as after any graded miss.
        connection.execute(
            "INSERT INTO post_attempt_jobs (id, attempt_id, kind, job_key, attempt_completed_at, state, payload_json, "
            "created_at, updated_at) VALUES (?, ?, 'diagnose', ?, ?, 'queued', '{\"mode\": \"live\"}', ?, ?)",
            (f"j_{attempt}", attempt, f"k_{attempt}", env.now_iso(), env.now_iso(), env.now_iso()))
        connection.commit()
    LA.choose(env, kind=LA.LESSON, ref=f"lesson_offer:{UNSCORED}", surface="feedback", attempt_id=attempt, note_md=None,
              preference_id="p_ih7")
    with env.repository.connection() as connection:
        asked = DS._asked_lesson(connection, "p_ih7", [UNSCORED])
        assert asked is not None and asked["attempt_id"] == attempt
        found, _live, _why_none, passed = DS._asked_miss(connection, env.repository, env.vault.config, asked, [UNSCORED],
                                                         env.now_iso())
    # The answer the feedback was on is the miss read first, by name.
    assert found is not None and found["attempt_id"] == attempt and found["chosen_as"] == DS.ASKED_FROM
    assert passed == []


def test_acceptance_inputs_are_frozen_only_for_a_topic_the_router_scored(tmp_path):
    env = _env(tmp_path)
    unscored = _missed(env, UNSCORED, "pi_r1a")
    LA.choose(env, kind=LA.LESSON, ref=f"lesson_offer:{UNSCORED}", surface="feedback", attempt_id=unscored,
              note_md=None, preference_id="p_unscored")
    scored = _missed(env, SCORED, "pi_m2a")
    LA.choose(env, kind=LA.LESSON, ref=f"lesson_offer:{SCORED}", surface="feedback", attempt_id=scored, note_md=None,
              preference_id="p_scored")
    rows = {row["id"]: json.loads(row["offered_json"]) for row in _preferences(env)}
    # The choice model's features are frozen either way; the acceptance model's inputs only for a scored topic, and
    # then that topic's own entry, never the router's top one.
    assert PF.FEATURES_KEY in rows["p_unscored"] and LS.LESSON_INPUTS not in rows["p_unscored"]
    assert rows["p_scored"][LS.LESSON_INPUTS]["candidate"]["learning_object_ids"] == [SCORED]
    observed = LS.unprompted_observations(_preferences(env))
    assert [obs.candidate.learning_object_ids for obs in observed] == [(SCORED,)]


def test_nothing_stored_is_read_differently(tmp_path):
    from learnloop.substrate.shadow_rebuild import shadow_rebuild
    from learnloop.vault.loader import load_vault

    env = _env(tmp_path)
    plain = LA.options(env)
    # A row written without an answer keeps IH3's shape: no reason line, no label.
    assert {key for option in plain.offered()["options"] for key in option} == {
        "kind", "ref", "minutes", "propensity", "plans_pick", "servable"}
    assert plain.offered() == LA.options(env, attempt_id=None).offered()
    attempt = _missed(env, UNSCORED, "pi_r1a")
    before = LS.unprompted_observations(_preferences(env))
    # The fixture's history is raw rows (no grade records), so a replay differs from the live state already; what the
    # request must not do is change that replay.
    replay_before = shadow_rebuild(load_vault(env.vault.root))
    LA.choose(env, kind=LA.LESSON, ref=f"lesson_offer:{UNSCORED}", surface="feedback", attempt_id=attempt, note_md=None,
              preference_id="p_replay")
    # An unscored request adds no acceptance observation: the model replays as before.
    assert LS.unprompted_observations(_preferences(env)) == before
    replay_after = shadow_rebuild(load_vault(env.vault.root))
    assert replay_before.live_database_unchanged and replay_after.live_database_unchanged
    assert replay_after.learner_state_diff == replay_before.learner_state_diff


def test_gap_a_question_written_for_the_topic_before_a_lesson_on_it_is_still_admitted_on_your_own(tmp_path):
    """The gap the spec's author named (refactor-bug-ledger row UX-LF-1): a cold follow-up already written for the
    missed topic is still a check on your own after a lesson the learner asked for on that topic. The lesson's displays
    are recorded as reveals of other items on the topic, and the follow-up's own item counts none of them, so an answer
    to that follow-up is admitted as independent. This test confirms today's behaviour; the fix needs its own tagged
    step."""

    from learnloop import serve_eligibility as SE
    from learnloop.teacher import service as S
    from learnloop.vault.loader import load_vault
    from tests.teacher_fakes import TeacherFake, build_teacher_vault, check_turn, clients, close_turn, plan_turn

    paths, repository = build_teacher_vault(tmp_path / "vault")
    with repository.connection() as connection:
        # Written for the miss before the lesson: a pending cold follow-up on an item of the topic.
        connection.execute(
            "INSERT INTO followup_tasks(id, kind, case_kind, case_ref, not_before, status, selected_item_id, "
            "created_at, updated_at) VALUES ('task_cold', 'cold_retry', 'misconception', 'case_1', "
            "'2026-10-31T08:00:00Z', 'pending', 'pi_eig_2', '2026-10-31T08:00:00Z', '2026-10-31T08:00:00Z')")
        connection.commit()
    fake = TeacherFake([plan_turn, check_turn()])
    view = S.open_lesson(load_vault(paths.root), repository, entry="learning_object", learning_object_ids=["lo_eigen"],
                         clients=clients(fake))
    lesson_id = view["lesson_id"]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="reply", payload={"text": "go"},
                clients=clients(fake))
    fake.turns = [close_turn()]
    S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="answer_check",
                payload={"answer": "det(A - tI) = 0"}, clients=clients(fake))
    assert S.take_turn(load_vault(paths.root), repository, lesson_id=lesson_id, action="stop", payload={},
                       clients=clients(fake))["closed"]
    with repository.connection() as connection:
        closed_at = connection.execute("SELECT closed_at FROM lessons WHERE id = ?", (lesson_id,)).fetchone()[0]
    inputs = SE.gather(repository, practice_item_id="pi_eig_2", learning_object_id="lo_eigen", at=closed_at)
    task = SE.active_task(inputs)
    assert task is not None and task.cold
    decision = SE.decide(inputs, SE.SUBMIT)
    # The lesson's displays are on record as reveals of other items on the topic, and none of them counts against this
    # item: the cold follow-up is served, claimed and admitted as a check on your own.
    assert inputs.reveals and all(row.practice_item_id != "pi_eig_2" for row in inputs.reveals)
    assert all(str(row.basis).startswith(f"lesson:{lesson_id}") for row in inputs.reveals)
    assert decision.verdict == SE.SERVE and decision.reason == SE.ELIGIBLE and not decision.primed
    assert decision.reveal_total == 0.0 and decision.task_ids == ("task_cold",)
