"""Behaviour of the offline AD-surprise experiment on synthetic helper vaults."""
from __future__ import annotations

import json
from contextlib import closing
from dataclasses import replace

import numpy as np
import pytest

from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault

from tests.difficulty_replay_helpers import build_vault, file_digests, forbid_model_clients, load_script
from tests.helpers import allow_below_floor


@pytest.fixture(scope="module")
def script():
    return load_script("ad_surprise_kl")


@pytest.fixture(scope="module")
def measured(script, tmp_path_factory):
    paths = build_vault(tmp_path_factory.mktemp("ad-kl") / "copy")
    before = file_digests(paths.root)
    with pytest.MonkeyPatch.context() as patch:
        forbid_model_clients(patch)
        report = script.run([paths.root], seed=41)
    return paths, before, report


@pytest.fixture(autouse=True)
def _vault_below_the_floor(measured):
    """The module's vault (built at mvp-0.70 by ``build_vault``, below the second floor) and the copies a test makes
    of it open in every test: the suite's allowance is per test, and the test that built the vault registered it."""

    allow_below_floor(measured[0].root)


def test_observation_kl_is_zero_for_repeats_and_positive_for_updates(script, measured):
    paths, _, _ = measured
    vault = load_vault(paths.root, load_environment=False)
    repo = Repository.attach(paths.sqlite_path, read_only=True)
    events, settings = script.shared.load_ad_events(vault, repo)
    scores = script.ad_scores(events, settings)
    updates = [v for v in scores.values() if v["updated"]]
    repeats = [scores[e.attempt_id] for e in events.attempts if e.reason == "repeat_surface" and e.spec is not None]
    assert updates and repeats
    assert all(v["kl_post_prior"] > 0 and v["kl_prior_post"] > 0 for v in updates)
    assert all(v["kl_variance_normalised"] == pytest.approx(v["kl_post_prior"] / v["prior_variance"])
               for v in updates)
    assert all(v["kl_post_prior"] == v["kl_prior_post"] == v["kl_variance_normalised"] == 0 for v in repeats)
    disabled = script.ad_scores(events, replace(settings, updates=False))
    assert all(v["kl_post_prior"] == 0 for v in disabled.values() if v["p_success"] is not None)


def test_kl_matches_production_observation_trace_and_prefix_forecasts(script, measured):
    from learnloop.adaptive_difficulty import replay as rp

    paths, _, _ = measured
    vault = load_vault(paths.root, load_environment=False)
    events, settings = script.shared.load_ad_events(vault, Repository.attach(paths.sqlite_path, read_only=True))
    scores = script.ad_scores(events, settings)
    replay = rp.run(events, replace(settings, kl_measure=True), trace=True)
    compared = 0
    for row in replay.trace:
        if row["view"] == "subject" and "kl_observation" in row["detail"]:
            assert scores[row["attempt_id"]]["kl_post_prior"] == pytest.approx(row["detail"]["kl_observation"]["total"], abs=1e-10)
            compared += 1
    assert compared > 0
    forecasts = script.shared.ad_predictive(events, settings)
    assert {aid: score["p_success"] for aid, score in scores.items()} == pytest.approx(
        {aid: value.p for aid, value in forecasts.items()})


def test_forward_and_reverse_kl_and_variance_normalisation_have_explicit_units(script):
    weights = np.array([1.0])
    m0, v0, m1, v1 = map(np.array, ([0.0], [4.0], [1.0], [2.0]))
    assert script.joint_kl(weights, m1, v1, weights, m0, v0) == pytest.approx(.5 * (np.log(2) + .75 - 1))
    assert script.joint_kl(weights, m0, v0, weights, m1, v1) == pytest.approx(.5 * (np.log(.5) + 2.5 - 1))
    assert script.joint_kl(weights, m0, v0, weights, m0, v0) == 0


def test_run_is_deterministic_and_input_files_never_change(script, measured):
    paths, before, report = measured
    assert script.run([paths.root], seed=41) == report
    assert file_digests(paths.root) == before
    assert report["input_databases_unchanged"] is True
    assert report["vaults"][0] == report["pooled"]
    assert report["pooled"]["attempts"] == 12


def test_json_and_markdown_export_only_aggregates(script, measured, tmp_path, capsys):
    paths, _, _ = measured
    out = tmp_path / "private.json"
    assert script.main([str(paths.root), "--out", str(out), "--seed", "41"]) == 0
    output = out.read_text() + capsys.readouterr().out
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        for row in connection.execute("SELECT id, practice_item_id, learner_answer_md FROM practice_attempts"):
            for value in row:
                assert value not in output
    for secret in (str(paths.root), "State the spectral theorem.", "An answer."):
        assert secret not in output
    assert "censored sample" in output
    assert "LU" in output
    assert out.stat().st_mode & 0o777 == 0o600


def insert(connection, table, **values):
    keys = list(values)
    connection.execute(f"INSERT INTO {table} ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})",
                       [values[key] for key in keys])


@pytest.fixture(scope="module")
def labelled(script, tmp_path_factory):
    paths = build_vault(tmp_path_factory.mktemp("ad-kl-labels") / "copy")
    with closing(connect(paths.sqlite_path)) as c:
        base = dict(c.execute("SELECT * FROM practice_attempts ORDER BY created_at LIMIT 1").fetchone())
        origin_time, later_time, cold_time = "2027-01-01T00:00:00Z", "2027-01-02T00:00:00Z", "2027-01-04T00:00:00Z"
        names = ("confirmed", "marked", "cleared", "empty", "unresolved", "failed", "skipped", "shadow",
                 "unknown", "malformed", "repaired", "warm", "wrong_target", "too_early", "legacy", "adjudicated")
        for name in names:
            insert(c, "practice_attempts", **{**base, "id": name, "correctness": 0.0, "created_at": origin_time})
        empty = {k: [] for k in ("event_diagnoses", "repair_suggestions", "pattern_claims", "prerequisite_gap_hypotheses")}
        for name in names:
            if name == "unknown":
                continue
            status = name if name in ("failed", "skipped") else "completed"
            proposal = {**empty, "analysis_md": "PRIVATE DIAGNOSIS TEXT"}
            if name == "unresolved":
                proposal["event_diagnoses"] = [{"candidate_causes": [{"statement": "PRIVATE CAUSE"}]}]
            insert(c, "attempt_diagnoses", id=f"d-{name}", attempt_id=name, diagnosis_prompt_version="test",
                   mode="shadow" if name == "shadow" else "live", history_mode="exact", status=status,
                   proposal_json="not-json" if name == "malformed" else json.dumps(proposal), created_at=later_time)
        for name in ("confirmed", "marked", "cleared", "repaired", "warm", "wrong_target", "too_early", "legacy", "adjudicated"):
            insert(c, "causal_hypotheses", id=f"h-{name}", episode_key=f"episode-{name}", attempt_id=name,
                   learning_object_id=base["learning_object_id"], cause_scope="learner_state", statement="PRIVATE CAUSE",
                   statement_normalized="private cause", status="validated", created_at=later_time)
        # A validated proposal is not a confirmation. Only explicit confirmation evidence qualifies.
        insert(c, "unresolved_cause_factors", id="factor", attempt_id="confirmed",
               candidate_causes_json="[]", status="open", algorithm_version="test",
               created_at=later_time, updated_at=later_time)
        insert(c, "causal_attribution_reports", id="report", factor_id="factor", attempt_id="confirmed",
               response="believed_candidate", candidate_index=0, created_at=later_time)
        insert(c, "causal_hypotheses", id="h-confirmed-v2", episode_key="episode-confirmed", version=2,
               supersedes_id="h-confirmed", attempt_id="confirmed", learning_object_id=base["learning_object_id"],
               cause_scope="learner_state", statement="PRIVATE CAUSE", statement_normalized="private cause",
               status="candidate", evidence_json=json.dumps({"learner_confirmation": {"report_id": "report"}}), created_at=cold_time)
        for name in ("marked", "cleared"):
            insert(c, "hypothesis_marks", id=f"mark-{name}", attempt_id=name, learning_object_id=base["learning_object_id"],
                   hypothesis_version_id=f"h-{name}", hypothesis_key=f"episode-{name}", mark="my_gap",
                   display_order_json="[]", surface="test", probe_answered=0, created_at=later_time)
        insert(c, "hypothesis_marks", id="mark-cleared-again", attempt_id="cleared", learning_object_id=base["learning_object_id"],
               hypothesis_version_id="h-cleared", hypothesis_key="episode-cleared", mark="cleared",
               display_order_json="[]", surface="test", probe_answered=0, created_at=cold_time)
        insert(c, "diagnosis_adjudications", id="adj", attempt_id="adjudicated", diagnosis_receipt_id="receipt",
               verdict="correct", system_abstained=0, adjudicated_anchor_json="{}", queue_reason="sampled",
               adjudicator_source="human_owner", system_snapshot_json="{}", created_at=later_time)
        for name in ("repaired", "warm", "wrong_target", "too_early", "legacy"):
            insert(c, "practice_attempts", **{**base, "id": f"cold-{name}", "correctness": 1.0,
                   "primed": int(name == "warm"), "hints_used": 0,
                   "learning_object_id": "different-target" if name == "wrong_target" else base["learning_object_id"],
                   "created_at": origin_time if name == "too_early" else cold_time})
            insert(c, "remediation_episodes", id=f"repair-{name}", case_kind="diagnosis", case_ref=f"h-{name}",
                   state="completed", cold_attempt_id=f"cold-{name}", created_at=later_time, updated_at=cold_time)
            if name != "legacy":
                insert(c, "causal_cold_verifications", id=f"verify-{name}", source_attempt_id=name,
                       cold_attempt_id=f"cold-{name}", repair_class_id="repair-class", hypothesis_ids_json=json.dumps([f"h-{name}"]),
                       source_surface_family="source", cold_surface_family="cold", avoided_affordances_json="[]",
                       success=1, capability_update_json="{}", diagnosis_support_update_json="{}",
                       repair_effect_support_json="{}", created_at=cold_time)
        c.commit()
        labels = script.outcome_labels(c)
    return paths, labels


def test_labels_require_explicit_confirmation_and_verified_cold_repair(labelled):
    _, labels = labelled
    assert labels["confirmed"]["label"] == labels["marked"]["label"] == labels["adjudicated"]["label"] == "L1"
    assert labels["repaired"]["label"] == "L2"
    assert labels["empty"]["label"] == "L0"
    for name in ("cleared", "unresolved", "failed", "malformed", "warm", "wrong_target", "too_early", "legacy"):
        assert labels[name]["label"] == "LX", name
    for name in ("unknown", "skipped", "shadow"):
        assert labels[name]["label"] == "LU", name


def test_diagnosis_prose_and_hypothesis_statements_never_reach_the_report(script, labelled):
    paths, _ = labelled
    report = script.run([paths.root], seed=41)
    exported = json.dumps(report) + "\n".join(script.summary_lines(report))
    for content in ("PRIVATE DIAGNOSIS TEXT", "PRIVATE CAUSE", "private cause", "h-confirmed-v2", str(paths.root)):
        assert content not in exported
    assert report["pooled"]["L1_inclusive"] == 3
    assert report["pooled"]["L2_inclusive"] == 1


def test_task_timing_cannot_be_bypassed_through_a_completed_episode(script, labelled, tmp_path):
    from learnloop.db.copies import copy_tree_with_databases

    paths, _ = labelled
    copy_tree_with_databases(paths.root, tmp_path / "copy")
    with closing(connect(tmp_path / "copy" / paths.sqlite_path.relative_to(paths.root))) as c:
        insert(c, "followup_tasks", id="late-task", kind="cold_retry", case_kind="diagnosis",
               case_ref="h-repaired", source_attempt_id="repaired", remediation_episode_id="repair-repaired",
               not_before="2027-02-01T00:00:00Z", status="consumed", consumed_attempt_id="cold-repaired",
               created_at="2027-01-02T00:00:00Z", updated_at="2027-01-04T00:00:00Z")
        assert script.outcome_labels(c)["repaired"]["label"] == "LX"
        c.execute("UPDATE followup_tasks SET not_before='2027-01-03T00:00:00Z' WHERE id='late-task'")
        assert script.outcome_labels(c)["repaired"]["label"] == "L2"
        insert(c, "hypothesis_marks", id="repair-confirmation", attempt_id="repaired",
               learning_object_id=c.execute("SELECT learning_object_id FROM practice_attempts WHERE id='repaired'").fetchone()[0],
               hypothesis_version_id="h-repaired", hypothesis_key="episode-repaired", mark="my_gap",
               display_order_json="[]", surface="test", probe_answered=0, created_at="2027-01-05T00:00:00Z")
        assert script.outcome_labels(c)["repaired"]["label"] == "L1+L2"


def test_newer_nonempty_diagnosis_does_not_leave_an_old_negative_label(script, labelled, tmp_path):
    from learnloop.db.copies import copy_tree_with_databases

    paths, _ = labelled
    copy_tree_with_databases(paths.root, tmp_path / "copy")
    with closing(connect(tmp_path / "copy" / paths.sqlite_path.relative_to(paths.root))) as c:
        prior = dict(c.execute("SELECT * FROM attempt_diagnoses WHERE attempt_id='empty'").fetchone())
        proposal = json.loads(prior["proposal_json"])
        proposal["repair_suggestions"] = [{"repair": "private recommendation"}]
        insert(c, "attempt_diagnoses", **{**prior, "id": "rediagnosis", "supersedes_id": prior["id"],
               "proposal_json": json.dumps(proposal), "created_at": "2027-02-01T00:00:00Z"})
        assert script.outcome_labels(c)["empty"]["label"] == "LX"


def test_gate_history_is_read_not_inferred_from_surprise(script):
    assert script.gate_fired({"bayesian_surprise": 100}) is None
    for outcome in ("queued", "need_recorded"):
        assert script.gate_fired({"gate_diagnostics_json": json.dumps({"outcome": outcome})}) is True
    for outcome in ("suppressed", "not_triggered"):
        assert script.gate_fired({"gate_diagnostics_json": json.dumps({"outcome": outcome}), "bayesian_surprise": 100}) is False
    assert script.gate_fired({"gate_diagnostics_json": "[]"}) is None


def scored_row(script, index, label, score, sent):
    return {**dict.fromkeys(script.SCORES, score), "attempt_hash": str(index), "miss": True,
            "label": label, "positive": label in ("L1", "L2", "L1+L2"), "gate_fired": sent,
            "diagnosis_ran": label != "LU", "confirmation_channels": [], "updated": True}


def test_metrics_handle_ties_and_bootstrap_is_seeded_and_paired(script):
    assert script.metrics([1, 0], [1, 1]) == {"auroc": .5, "average_precision": .5}
    assert script.metrics([1, 0, 1, 0], [4, 1, 3, 2]) == {"auroc": 1, "average_precision": 1}
    cohort = [scored_row(script, i, "L1" if i % 2 else "L0", float(i), True) for i in range(8)]
    one = script.performance(cohort, 123)
    assert script.performance(cohort, 123) == one
    for metrics in one.values():
        for value in metrics.values():
            assert 1900 < value["valid_resamples"] <= 2000
            assert value["ci95"][0] <= value["estimate"] <= value["ci95"][1]
            assert value["delta_vs_stored"] == 0 and value["delta_ci95"] == [0, 0]


def test_unlabelled_misses_are_not_negatives_and_same_budget_includes_unknown_yield(script):
    cohort = [scored_row(script, i, label, float(i), sent) for i, (label, sent) in enumerate(
        (("L0", True), ("L1", True), ("LU", False), ("LX", False), ("LU", None)))]
    summary = script.summarize(cohort, 5)
    assert summary["common_score_labelled"] == 2
    assert summary["gate"] == {"sent": 2, "not_sent": 2, "unknown": 1, "recorded_firing_rate": .5,
                               "diagnosis_ran_but_not_recorded_sent": 1}
    assert summary["top_k"]["budget"] == 2
    assert summary["top_k"]["scores"]["stored_surprise"]["unlabelled_LU_or_LX"] == 2
    assert summary["ad_kl_by_old_gate"]["not_sent"]["kl_post_prior"]["n"] == 2
    assert summary["metrics_common_cohort"]["stored_surprise"]["auroc"]["estimate"] == 1


def test_missing_scores_and_one_class_report_unavailable_metrics(script):
    row = scored_row(script, 0, "L1", 1.0, True)
    result = script.summarize([row], 2)
    assert result["metrics_common_cohort"]["stored_surprise"]["auroc"]["estimate"] is None
    row["surprisal"] = None
    result = script.summarize([row], 2)
    assert result["common_score_labelled"] == 0
    assert result["missing_scores_on_misses"]["surprisal"] == 1


@pytest.mark.parametrize("directory", ["learnloop-vaults", "learnloop-retired"])
def test_live_vault_is_refused_even_when_wrapper_replaces_home(script, tmp_path, monkeypatch, directory):
    monkeypatch.setenv("HOME", str(tmp_path / "empty-home"))
    with pytest.raises(SystemExit, match="live vault"):
        script.run([tmp_path / directory / "vault"])


def test_out_inside_copy_and_scratch_inside_copy_are_refused_before_reading(script, measured):
    paths, before, _ = measured
    with pytest.raises(SystemExit, match="inside the input copy"):
        script.main([str(paths.root), "--out", str(paths.root / "report.json")])
    with pytest.raises(SystemExit, match="scratch must be outside"):
        script.run([paths.root], scratch_root=paths.root)
    assert file_digests(paths.root) == before


def test_existing_output_and_output_symlink_are_never_overwritten(script, measured, tmp_path):
    paths, _, _ = measured
    existing = tmp_path / "existing"
    existing.write_text("keep")
    symlink = tmp_path / "link"
    symlink.symlink_to(existing)
    for out in (existing, symlink):
        with pytest.raises(SystemExit, match="exists"):
            script.main([str(paths.root), "--out", str(out)])
    assert existing.read_text() == "keep"


def test_output_refuses_every_input_and_aliases_that_escape_through_symlinks(script, measured, tmp_path):
    paths, _, _ = measured
    alias = tmp_path / "alias"
    alias.symlink_to(paths.root, target_is_directory=True)
    with pytest.raises(SystemExit, match="inside the input copy"):
        script.main([str(paths.root), "--out", str(alias / "out.json")])


def test_escaping_database_path_is_refused_before_copying(script, tmp_path):
    (tmp_path / "learnloop.toml").write_text('[storage]\nsqlite_path = "../outside.sqlite"\n')
    with pytest.raises(SystemExit, match="relative .sqlite path"):
        script.run([tmp_path])


def test_pool_uses_all_copies_without_double_counting(script, measured, tmp_path):
    paths, _, _ = measured
    with pytest.raises(SystemExit, match="distinct"):
        script.run([paths.root, paths.root])
    other = build_vault(tmp_path / "other")
    pooled = script.run([paths.root, other.root], seed=41)
    assert pooled["pooled"]["attempts"] == sum(v["attempts"] for v in pooled["vaults"]) == 24
    assert pooled["pooled"]["misses"] == sum(v["misses"] for v in pooled["vaults"])
