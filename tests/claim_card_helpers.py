"""A vault whose hypotheses have a whole case file (claim cards, evidence packets EP1): two topics, four causal
episodes (one in two versions, one retired), cold verifications with and without a diagnosis delta, repairs on a
version, an episode and a promoted misconception, the learner's feedback and marks, a recurrence group, and
discriminating observations that pinned bundles of two hypotheses. Shared by the claim card tests."""

from __future__ import annotations

import hashlib
import json
import re
from contextlib import closing
from datetime import UTC, datetime, timedelta
from typing import Any

from learnloop.daily_plan.types import BlockCandidate, PlanState
from learnloop.db.connection import connect

from tests.router_card_helpers import _attempt, _card_world

NOW = "2026-10-12T09:00:00Z"
NOW_DT = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)
ALIAS_KEY = b"claim-card-tests"

#: (id, episode, version, attempt, lo, status, statement, created_at, evidence)
HYPOTHESES = (
    ("h1v1", "ep1", 1, "att_a", "lo_m1", "candidate", "Adds the vectors instead of scaling them",
     "2026-09-20T10:00:00Z", {"prior_weight": 0.6, "prior_weight_basis": "verbalized"}),
    ("h1v2", "ep1", 2, "att_b", "lo_m1", "validated", "Adds the vectors instead of scaling them, twice",
     "2026-09-22T10:00:00Z", {"prior_weight": 0.7, "prior_weight_basis": "verbalized"}),
    ("h2", "ep2", 1, "att_a", "lo_m1", "candidate", "Confuses a span with a basis",
     "2026-09-20T10:00:01Z", {"prior_weight": 0.3, "prior_weight_basis": "verbalized"}),
    ("h3", "ep3", 1, "att_c", "lo_m2", "validated", "Forgets that a basis is independent",
     "2026-09-21T10:00:00Z", {"prior_weight": 1.0, "promoted_misconception_id": "mis_1"}),
    ("h4", "ep4", 1, "att_c", "lo_m2", "retired", "Retired cause", "2026-09-21T11:00:00Z", {}),
)


def seed_case_files(sqlite_path) -> None:
    with closing(connect(sqlite_path)) as connection:
        connection.execute("PRAGMA foreign_keys = OFF")
        for hypothesis_id, episode, version, attempt, lo, status, statement, created, evidence in HYPOTHESES:
            connection.execute(
                "INSERT INTO causal_hypotheses(id, episode_key, version, attempt_id, learning_object_id, cause_scope, "
                "statement, statement_normalized, status, evidence_json, created_at) "
                "VALUES (?, ?, ?, ?, ?, 'learner_state', ?, ?, ?, ?, ?)",
                (hypothesis_id, episode, version, attempt, lo, statement, statement.lower(), status,
                 json.dumps(evidence), created))
        connection.execute(
            "INSERT INTO misconceptions(id, learning_object_id, statement, status, created_at, updated_at) "
            "VALUES ('mis_1', 'lo_m2', 'Independence is optional', 'active', ?, ?)", (NOW, NOW))
        for vid, cold, hypotheses, success, update, created in (
            ("v1", "att_d", ["h2"], 1, {"delta": 0.0, "reason": "repair success does not retroactively prove"},
             "2026-09-25T09:00:00Z"),
            ("v2", "att_e", ["h1v2"], 0, {"delta": -0.3, "basis": "blind_probe_match", "observation_id": "o1"},
             "2026-09-26T09:00:00Z"),
            ("v3", "att_f", ["h3"], 1, {"delta": 0.2, "basis": "blind_probe_match", "observation_id": "o1"},
             "2026-09-27T09:00:00Z"),
        ):
            connection.execute(
                "INSERT INTO causal_cold_verifications(id, source_attempt_id, cold_attempt_id, repair_class_id, "
                "hypothesis_ids_json, source_surface_family, cold_surface_family, avoided_affordances_json, success, "
                "capability_update_json, diagnosis_support_update_json, repair_effect_support_json, created_at) "
                "VALUES (?, 'att_a', ?, 'rc_1', ?, 'fam_a', 'fam_b', '[]', ?, '{}', ?, '{}', ?)",
                (vid, cold, json.dumps(hypotheses), success, json.dumps(update), created))
        for rid, kind, ref, state, created, completed in (
            ("rep_1", "diagnosis", "h2", "completed", "2026-09-24T09:00:00Z", "2026-09-25T09:00:00Z"),
            ("rep_2", "diagnosis", "ep1", "treatment", "2026-09-23T09:00:00Z", None),
            ("rep_3", "misconception", "mis_1", "cold_scheduled", "2026-09-22T09:00:00Z", None),
        ):
            connection.execute(
                "INSERT INTO remediation_episodes(id, case_kind, case_ref, state, created_at, updated_at, "
                "completed_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (rid, kind, ref, state, created, created, completed))
        for did, attempt in (("dg_a", "att_a"), ("dg_b", "att_b")):
            connection.execute(
                "INSERT INTO attempt_diagnoses(id, attempt_id, diagnosis_prompt_version, mode, history_mode, status, "
                "proposal_json, created_at) VALUES (?, ?, 'v', 'live', 'exact', 'completed', '{}', ?)",
                (did, attempt, NOW))
        for fid, did, attempt, response in (("fb_1", "dg_a", "att_a", "believed_candidate"),
                                            ("fb_2", "dg_b", "att_b", "diagnosis_wrong"),
                                            ("fb_3", "dg_b", "att_b", "partly")):
            connection.execute(
                "INSERT INTO diagnosis_feedback(id, diagnosis_id, attempt_id, response, responded_at) "
                "VALUES (?, ?, ?, ?, '2026-09-23T12:00:00Z')", (fid, did, attempt, response))
        connection.execute(
            "INSERT INTO hypothesis_recurrence_groups(episode_key, statement_normalized, group_key, root_episode_key, "
            "class_count, joined_by, builder_version) VALUES ('ep1', 's', 'g1', 'ep1', 3, 'root', 'b1')")
        connection.execute(
            "INSERT INTO hypothesis_marks(id, attempt_id, learning_object_id, hypothesis_version_id, hypothesis_key, "
            "mark, display_position, display_order_json, surface, probe_answered, created_at) "
            "VALUES ('mk_1', 'att_a', 'lo_m1', 'h2', 'ep2', 'my_gap', 1, '[]', 'desktop', 0, '2026-09-23T13:00:00Z')")
        for bundle, hypothesis in (("b_h2", "h2"), ("b_h1", "h1v2")):
            connection.execute(
                "INSERT INTO causal_blind_prediction_bundles(id, hypothesis_id, hypothesis_version, practice_item_id, "
                "input_hash, predictions_json, model_revision, outcome_schema_version, created_at) "
                "VALUES (?, ?, 1, 'pi_a', 'ih', '{}', 'm', 'o', ?)", (bundle, hypothesis, NOW))
        for oid, outcome, classified, admitted, created in (
            ("o1", "matched_single", ["h2"], 1, "2026-09-24T12:00:00Z"),
            ("o2", "matched_single", ["h2"], 0, "2026-09-24T13:00:00Z"),
            ("o3", "no_bundle_matched", ["other_or_unknown"], 1, "2026-09-24T14:00:00Z"),
        ):
            connection.execute(
                "INSERT INTO causal_discriminating_observations(id, factor_id, attempt_id, probe_attempt_id, "
                "presentation_id, hypothesis_set_id, blind_bundle_ids_json, outcome, classified_as_json, "
                "supports_open_set, feature_source, observed_features_json, declared_keys_observed, admitted, "
                "admission_reason, support_authority, support_scores_json, resolved_factor, detail_json, "
                "decision_policy_version, formula_version, created_at) "
                "VALUES (?, 'f1', 'att_a', 'att_d', 'pp1', 'hs1', ?, ?, ?, ?, 'deterministic', '{}', 1, ?, 'r', "
                "?, '{}', 0, '{}', 'p', 'f', ?)",
                (oid, json.dumps(["b_h2", "b_h1"]), outcome, json.dumps(classified),
                 int(outcome == "no_bundle_matched"), admitted, "validator_owned" if admitted else None, created))
        connection.commit()


def claim_world(tmp_path, monkeypatch):
    """The router card's two-topic world (``router_card_helpers._card_world``) with six attempts and the case
    files above."""

    env = _card_world(tmp_path, monkeypatch)
    for attempt_id, item, lo, at, correctness in (
        ("att_a", "pi_a", "lo_m1", "2026-09-20T09:00:00Z", 0.0), ("att_b", "pi_a", "lo_m1", "2026-09-22T09:00:00Z", 0.0),
        ("att_c", "pi_b", "lo_m2", "2026-09-21T09:00:00Z", 0.0), ("att_d", "pi_a", "lo_m1", "2026-09-24T09:00:00Z", 1.0),
        ("att_e", "pi_a", "lo_m1", "2026-09-26T08:00:00Z", 0.0), ("att_f", "pi_b", "lo_m2", "2026-09-27T08:00:00Z", 1.0),
    ):
        _attempt(env, attempt_id, item, lo, at, answer="an answer", correctness=correctness)
    seed_case_files(env.repository.sqlite_path)
    return env


def plan_inputs(los=("lo_m1", "lo_m2")):
    state = PlanState(plan_id="p", kind="normal", minutes_budget=25.0, minutes_left=25.0,
                      lane_minutes_left={"maintain": 10.0}, days_since_last_activity=0, streak_days=1,
                      current_block_id=None)
    candidate = BlockCandidate(
        candidate_id="maintain:x", lane="maintain", action="maintain", subtype=None, learning_object_ids=tuple(los),
        item_ids=("pi_a",), reading=None, est_minutes=4.0, planner_value=1.0, reason="review",
        annotations={"reason_code": "review", "reversible": True})
    return state, [candidate]


_ULID = re.compile(r"\b01[0-9A-HJKMNP-TV-Z]{24}\b")


def digest(value: Any) -> str:
    """The sha256 of a rendering, with each minted id (a ULID) replaced by its order of first appearance: the
    seeded vaults mint new ids every run, and the order is what a rendering fixes."""

    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=repr)
    seen: dict[str, str] = {}
    text = _ULID.sub(lambda match: seen.setdefault(match.group(0), f"<id:{len(seen)}>"), text)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


#: The Slice 1 diagnosis vault's attempts and their completion times (``diagnosis_split_helpers.at``), as the
#: probability-arm tests record their starts.
_STARTED = {"att_02_svd_fail": 1, "att_03_svd_pass": 2, "att_04_unrelated_fail": 3, "att_05_eigen_fail": 4,
            "att_06_svd_fail": 5, "att_07_svd_future": 10}


def record_starts(sqlite_path) -> None:
    """What the desktop app writes for an item opened from the queue (the offer five seconds before it was shown,
    the submission intent a minute before the graded row, a five-minute latency), so the research arm's states know
    each attempt's start: the same seeding as the probability-arm tests."""

    from tests.diagnosis_split_helpers import at

    def iso(instant: datetime) -> str:
        return instant.isoformat().replace("+00:00", "Z")

    with closing(connect(sqlite_path)) as connection:
        connection.execute("INSERT OR IGNORE INTO sessions(id, started_at) VALUES ('session-1', ?)", (iso(at(-1)),))
        for attempt_id, hours in _STARTED.items():
            completed = at(hours)
            intent_at = completed - timedelta(seconds=60)
            offered_at = intent_at - timedelta(seconds=300) - timedelta(seconds=5)
            item, lo = connection.execute(
                "SELECT practice_item_id, learning_object_id FROM practice_attempts WHERE id=?", (attempt_id,)
            ).fetchone()
            connection.execute(
                "INSERT INTO scheduler_slates(id, session_id, generated_at, selection_policy, session_context_json, "
                "config_snapshot_json, algorithm_version, created_at, updated_at) "
                "VALUES (?, 'session-1', ?, 'test', '{}', '{}', 'test', ?, ?)",
                (f"slate-{attempt_id}", iso(offered_at), iso(offered_at), iso(offered_at)))
            connection.execute(
                "INSERT INTO scheduler_slate_candidates(id, slate_id, practice_item_id, learning_object_id, rank, "
                "returned_rank, was_returned, selected_mode, priority, components_json, algorithm_version, "
                "created_at) VALUES (?, ?, ?, ?, 1, 1, 1, 'test', 1.0, '{}', 'test', ?)",
                (f"cand-{attempt_id}", f"slate-{attempt_id}", item, lo, iso(offered_at)))
            connection.execute(
                "INSERT INTO submission_intents(submission_id, session_id, practice_item_id, scheduler_candidate_id, "
                "entry_surface, created_at) VALUES (?, 'session-1', ?, ?, 'desktop_practice', ?)",
                (f"sub-{attempt_id}", item, f"cand-{attempt_id}", iso(intent_at)))
            connection.execute("UPDATE practice_attempts SET submission_id=?, latency_seconds=300 WHERE id=?",
                               (f"sub-{attempt_id}", attempt_id))
        connection.commit()
