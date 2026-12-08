"""Synthetic-copy readiness audit; no live vaults or model calls."""
from __future__ import annotations

import json
from contextlib import closing
from datetime import timedelta
from types import SimpleNamespace

import pytest

from learnloop.db.connection import connect
from tests.difficulty_replay_helpers import build_vault, file_digests, forbid_model_clients, load_script
from tests.helpers import allow_below_floor, create_basic_vault
from tests.router_mixture_helpers import rows as mixture_rows


@pytest.fixture(scope="module")
def script():
    return load_script("offline_policy_readiness")


OPTIONS = dict(as_of="2028-01-01T00:00:00Z", source_revision="abcdef123", block_days=7, seed=19)


@pytest.fixture(scope="module")
def empty(tmp_path_factory):
    return create_basic_vault(tmp_path_factory.mktemp("readiness-empty") / "copy")


@pytest.fixture(scope="module")
def served(tmp_path_factory):
    return build_vault(tmp_path_factory.mktemp("readiness-served") / "copy", served=True)


@pytest.fixture(autouse=True)
def _vault_below_the_floor(served):
    """The module's vault (built at mvp-0.70 by ``build_vault``, below the second floor) and the copies a test makes
    of it open in every test: the suite's allowance is per test, and the test that built the vault registered it."""

    allow_below_floor(served.root)


def test_empty_readonly_deterministic(script, empty, monkeypatch):
    forbid_model_clients(monkeypatch)
    before = file_digests(empty.root)
    report = script.run([empty.root], **OPTIONS)
    assert report == script.run([empty.root], **OPTIONS)
    assert report["pooled"]["verdict"] == "insufficient evidence"
    assert report["vaults"][0]["counts"]["unique_attempts"] == 0
    assert report["pooled"]["mixture"] is None
    assert before == file_digests(empty.root)


def test_counts_and_private_output(script, served, tmp_path, capsys, monkeypatch):
    forbid_model_clients(monkeypatch)
    out = tmp_path / "report.json"
    before = file_digests(served.root)
    assert script.main([str(served.root), "--out", str(out), "--as-of", OPTIONS["as_of"],
                        "--source-revision", OPTIONS["source_revision"], "--block-days", "7"]) == 0
    report = json.loads(out.read_text())
    counts = report["vaults"][0]["counts"]
    assert counts["unique_attempts"] == 12
    assert sum(counts["propensities"].values()) == counts["decisions"]
    obs = counts["forecast_eligibility"]
    assert sum(obs["disposition"].values()) == obs["receipts"]
    assert sum(counts["check_statuses"].values()) == counts["check_assignments"]
    assert before == file_digests(served.root)
    output = out.read_text() + capsys.readouterr().out
    with closing(connect(served.sqlite_path, read_only=True)) as c:
        for row in c.execute("SELECT id, practice_item_id, learner_answer_md FROM practice_attempts"):
            assert all(not value or value not in output for value in row)
    assert str(served.root) not in output
    assert "State the spectral theorem." not in output
    assert out.stat().st_mode & 0o777 == 0o600


def test_prequential_uses_only_strictly_earlier_available_labels(script):
    now = script.moment("2026-01-03T00:00:00Z")
    rows = [{"attempt": "self", "issued": now, "p": .8, "y": 1}]
    labels = [{"attempt": "past", "known": now - timedelta(days=1), "y": 0},
              {"attempt": "same-time", "known": now, "y": 1},
              {"attempt": "future", "known": now + timedelta(days=1), "y": 1},
              {"attempt": "self", "known": now - timedelta(days=1), "y": 1}]
    got = script.prequential(rows, labels)[0]
    assert got["baseline"] == .25
    assert got["baseline_n"] == 1
    assert script.prequential(rows, [])[0]["baseline"] == .5


def decision(script, design, *, stop=False, probe=False):
    support = ["block-a", script.SC.STOP] if stop else ["block-a", "block-b"]
    record = {"support": support, "staged_ref": support[0], "epsilon": .05, "w": .6,
              "failed": [], "llm_distribution": dict(zip(support, [.8, .2], strict=True)),
              "numeric_choice": support[1]}
    if design == script.MX.DESIGN:
        weights = script.MX.effective_weights(.6, [])
        parts = script.MX.components(support, support[0], llm=record["llm_distribution"], numeric_ref=support[1])
        draw = script.MX.draw(support, parts, weights, .05, "seed")
    else:
        weights = {"staged": .2, "decider": .3, "llm": .5}
        record["distributions"] = {"decider": {support[0]: .2, support[1]: .8}, "llm": record["llm_distribution"]}
        parts = script.R2.component_distributions(support, support[0], record["distributions"])
        draw = script.R2.draw(support, parts, weights, .05, "seed")
    record.update(effective_weights=weights, pi=draw.pi, u1=draw.u1, u2=draw.u2, drawn_component=draw.component)
    chosen, propensity = draw.chosen, draw.propensity
    if stop:
        coin = script.SC.flip("seed", .1, support=support, mu=draw.pi, drawn=chosen, availability={})
        record.update(stop_coin=coin.as_dict(), mix_pi=draw.pi,
                      pi=script.SC.served_distribution(draw.pi, .1, support))
        chosen, propensity = coin.served, coin.served_propensity
    if probe:
        coin = script.PC.flip("coin-seed", .1, probe_ref="probe", mu=draw.pi, drawn=chosen)
        record.update(probe_coin=coin.as_dict(), mix_pi=draw.pi,
                      pi=script.PC.served_distribution(draw.pi, .1, probe_ref="probe"))
        chosen, propensity = coin.served, coin.served_propensity
    return {"design": design, "seed": "seed", "detail_json": json.dumps({"mixture": record}),
            "chosen_ref": chosen, "propensity": propensity}


@pytest.mark.parametrize("design_name,stop,probe", [("MX", False, False), ("R2", False, False),
                                                     ("MX", True, False), ("MX", False, True)])
def test_recorded_design_and_corruption(script, design_name, stop, probe):
    row = decision(script, getattr(script, design_name).DESIGN, stop=stop, probe=probe)
    assert script.validate_decision(row)["status"] == "validated"
    row["propensity"] /= 2
    assert "chosen_probability" in script.validate_decision(row)["issues"]


def test_probability_discrepancy_on_synthetic_vault(script, tmp_path):
    empty = create_basic_vault(tmp_path / "corrupted")
    row = decision(script, script.MX.DESIGN)
    # The shared router reader decodes exactly the stored R2/objective columns.
    with closing(connect(empty.sqlite_path)) as c:
        c.execute("INSERT INTO router_decisions(id, receipt_key, decision_kind, surface, mode, policy, "
                  "algorithm_version, log_version, snapshot_hash, design, seed, candidates_json, exclusions_json, "
                  "candidate_count, chosen_ref, propensity, propensity_kind, detail_json, created_at) "
                  "VALUES ('audit', 'audit', 'plan_block', 'daily_plan', 'mixture', 'test', 'test', 'test', 'hash', "
                  "?, ?, '[]', '[]', 2, ?, ?, 'exact', ?, '2026-01-01T00:00:00Z')",
                  (row["design"], row["seed"], row["chosen_ref"], row["propensity"] / 2, row["detail_json"]))
        c.commit()
    from learnloop.db.repositories import Repository
    assert len(mixture_rows(SimpleNamespace(repository=Repository.attach(empty.sqlite_path, read_only=True)))) == 1
    result = script.run([empty.root], **OPTIONS)
    assert result["vaults"][0]["probability_validation"]["discrepancies"]["chosen_probability"] == 1


@pytest.mark.parametrize("outcome,expected", [("queued", True), ("need_recorded", True), ("suppressed", False),
                                             ("not_triggered", False), (None, None)])
def test_old_gate_is_attempt_record_not_diagnosis_execution(script, outcome, expected):
    stored = {"gate_diagnostics_json": json.dumps({"outcome": outcome}),
              "triggered_actions_json": "[]", "suppressed_actions_json": "[]"}
    assert script.old.gate_fired(stored) is expected
    assert script.old.gate_fired({}) is None


def test_refusals(script, empty, tmp_path):
    with pytest.raises(SystemExit, match="inside"):
        script.main([str(empty.root), "--out", str(empty.root / "report.json"), "--as-of", OPTIONS["as_of"],
                     "--source-revision", OPTIONS["source_revision"], "--block-days", "7"])
    with pytest.raises(SystemExit, match="live"):
        script.run([tmp_path / "learnloop-vaults" / "live"], **OPTIONS)
    with pytest.raises(SystemExit, match="distinct"):
        script.run([empty.root, empty.root], **OPTIONS)
    link = empty.root / "symlink-test"
    link.symlink_to("learnloop.toml")
    try:
        with pytest.raises(SystemExit, match="symlinks"):
            script.run([empty.root], **OPTIONS)
    finally:
        link.unlink()


def test_block_uncertainty_never_treats_one_day_as_independent(script):
    when = script.moment("2026-01-01T00:00:00Z")
    rows = [{"ll": .1 + i / 100, "block_time": when} for i in range(100)]
    assert script.temporal(rows, "ll", 7)["ci95"] is None
    for i, row in enumerate(rows):
        row["block_time"] = when + timedelta(days=14 * i)
    assert script.temporal(rows, "ll", 7)["ci95"][0] > 0


def add_checks(script, paths):
    with closing(connect(paths.sqlite_path)) as c:
        presentations = [dict(r) for r in c.execute(
            "SELECT p.*, a.learning_object_id FROM plan_presentations p JOIN practice_attempts a "
            "ON a.plan_presentation_id = p.id ORDER BY p.served_at")]
        for p in presentations:
            day = p["served_at"][:10]
            lo, item = p["learning_object_id"], p["practice_item_id"]
            draw = script.C.draw(day, "embedded", 1, {lo: [item]}, [lo])
            script.A.insert(c, experiment_id=script.A.CHECK, unit_id=script.C.day_unit(day), variant="day",
                            propensity=1, seed=draw.seed, draw=None, candidate_refs=[lo],
                            detail={**draw.as_dict(), "eligible_items": {lo: 1}}, at=p["served_at"])
            slot = draw.slots[0]
            aid = script.A.insert(c, experiment_id=script.A.CHECK, unit_id=script.C.slot_unit(day, 0), variant=lo,
                                 propensity=1, seed=draw.seed, draw=slot["u"], candidate_refs=[lo],
                                 detail={**slot, "mode": "embedded", "local_date": day, "r": dict(draw.r)}, at=p["served_at"])
            c.execute("INSERT INTO attention_block_events(id, block_id, event_ordinal, kind, detail_json, created_at) VALUES (?, ?, 1, 'item_planned', ?, ?)",
                      ("check-" + p["id"], p["block_id"], json.dumps({"practice_item_id": item,
                       "ro5_check": {"assignment_id": aid, "topic": lo, "r": 1, "slot": 0}}), p["served_at"]))
        c.commit()
    return len(presentations)


def test_actual_saved_forecasts_score_once_and_validate_snapshots(script, tmp_path, monkeypatch):
    paths = build_vault(tmp_path / "randomized", served=True)
    count = add_checks(script, paths)
    forbid_model_clients(monkeypatch)
    report = script.run([paths.root], **OPTIONS)
    first = report["vaults"][0]
    assert first["counts"]["check_assignments"] == count
    assert first["counts"]["check_administrations"] == count
    assert first["counts"]["check_completions"] > 0
    assert first["prediction"]["primary"]["model"]["n"] > 0, first["counts"]["forecast_eligibility"]
    assert first["prediction"]["primary"]["model"]["n"] <= first["counts"]["unique_check_outcomes"]
    assert first["probability_validation"]["assignments"]["discrepancies"] == {}
    assert first["prediction"]["primary"]["baseline_prior_observations"]["min"] == 0


def test_snapshot_rejects_wrong_revision_future_inputs_and_missing_provenance(script, served):
    with closing(connect(served.sqlite_path, read_only=True)) as c:
        receipt = dict(c.execute("SELECT * FROM forecast_receipts WHERE forecaster = 'ad_threshold@subject' LIMIT 1").fetchone())
        presentation = dict(c.execute("SELECT * FROM plan_presentations WHERE id = ?", (receipt["plan_presentation_id"],)).fetchone())
        inputs = [dict(r) for r in c.execute("SELECT * FROM item_serve_inputs")]
    assert script.snapshot_reason(receipt, presentation, inputs) is None
    assert script.snapshot_reason(receipt, presentation, []) == "item_revision_mismatch"
    changed = {**receipt, "inputs_as_of": "2099-01-01T00:00:00Z"}
    assert script.snapshot_reason(changed, presentation, inputs) == "future_inputs"
    changed = {**receipt, "versions_json": "{}"}
    assert script.snapshot_reason(changed, presentation, inputs) == "missing_or_malformed_snapshot"


def test_dose_probability_reconstruction(script):
    pi = {"none": .8, "extra_question": .1, "extra_worked_example": .1}
    u = script.ADS.uniform("dose")
    row = {"base_version": "reading_dose_base_none_v1", "feasible": list(pi), "floor": .1,
           "propensities": pi, "seed": "dose", "u": u, "chosen_variant": script.draw_from(pi, u)}
    assert script.validate_dose(row)["status"] == "validated"
    row["propensities"] = {**pi, "none": .7}
    assert script.validate_dose(row)["issues"] == ["dose_distribution"]


def test_gate_execution_survives_without_gate_record(script, tmp_path):
    paths = build_vault(tmp_path / "gate")
    with closing(connect(paths.sqlite_path)) as c:
        attempt = dict(c.execute("SELECT * FROM practice_attempts WHERE correctness = 0 LIMIT 1").fetchone())
        c.execute("INSERT INTO attempt_diagnoses(id, attempt_id, diagnosis_prompt_version, mode, history_mode, status, "
                  "proposal_json, created_at) VALUES ('diagnosis-test', ?, 'test', 'live', 'exact', 'completed', ?, ?)",
                  (attempt["id"], json.dumps({k: [] for k in ("event_diagnoses", "repair_suggestions", "pattern_claims",
                                                            "prerequisite_gap_hypotheses")}), attempt["created_at"]))
        c.commit()
        stored = dict(c.execute("SELECT * FROM attempt_surprise WHERE attempt_id = ?", (attempt["id"],)).fetchone())
        assert script.old.outcome_labels(c)[attempt["id"]]["diagnosis_ran"] is True
        assert script.old.gate_fired(stored) is None


def test_count_precision_is_optimistic_and_arm_specific(script):
    result = script.arm_summary({"a": 100, "b": 10}, {"a": 25, "b": 5}, "a", "b")
    assert result["assignment_optimistic_binary_half_width95"] == pytest.approx(1.959963984540054 * .5 * (1 / 100 + 1 / 10) ** .5)
    assert result["resolved_optimistic_binary_half_width95"] > result["assignment_optimistic_binary_half_width95"]
    assert script.half_width(10, 0) is None


def test_pooled_counts_are_sums_and_copy_order_does_not_matter(script, served, empty):
    report = script.run([served.root, empty.root], **OPTIONS)
    assert report == script.run([empty.root, served.root], **OPTIONS)
    assert report["pooled"]["counts"]["unique_attempts"] == 12
    assert report["pooled"]["counts"]["check_assignments"] == sum(r["counts"]["check_assignments"] for r in report["vaults"])
    assert report["pooled"]["experiments"]["dose"]["draws"] == 0


def test_only_an_adequate_primary_opens_the_policy_phase(script, empty, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("policy evaluation ran without adequate primary prediction")
    monkeypatch.setattr(script, "policy_data", fail)
    assert script.run([empty.root], **OPTIONS)["pooled"]["mixture"] is None


def test_three_verdicts_follow_paired_temporal_bounds(script):
    start = script.moment("2026-01-01T00:00:00Z")
    rows = [{"p": .8, "y": 1, "baseline": .5, "baseline_n": i, "last": 1,
             "issued": start + timedelta(days=30*i), "known": start + timedelta(days=30*i, minutes=1),
             "block_time": start + timedelta(days=30*i), "session": str(i), "version": "v",
             "ll": .3 + .01 * (i % 2), "bs": .2} for i in range(20)]
    assert script.prediction(rows, 7)["verdict"] == "adequate prediction"
    assert script.prediction([{**r, "ll": -r["ll"]} for r in rows], 7)["verdict"] == "inadequate prediction"
    assert script.prediction([{**r, "ll": (-1)**i} for i, r in enumerate(rows)], 7)["verdict"] == "insufficient evidence"


def test_mixture_ess_and_shared_outcomes(script):
    from learnloop.router_objective.scores import Detail
    from learnloop.router_objective.weight import Scored
    from tests.ro5_checks_helpers import _trace
    scored, logged = [], []
    for i in range(4):
        at = f"2026-0{i+1}-01T00:00:00Z"
        close = f"2026-0{i+1}-03T00:00:00Z"
        scored.append(Detail(Scored(str(i), at, close, .1 + i / 100), assessments=("shared",)))
        logged.append(SimpleNamespace(decision_id=str(i), generator="g", support=("a", "b"),
                                      served_dist={"a": .5, "b": .5}, numeric_choice="a",
                                      row={"probability_status": "validated", "trace_json": json.dumps(_trace()),
                                           "llm_status": "answered", "numeric_status": "answered"}))
    report = script.mixture_precision(scored, logged, 1)
    assert report["unique_assessments"] == 1
    assert report["numeric_weights"]["ess"] == 4
    assert report["llm_weights"]["mean"] == pytest.approx(.4)
    assert report["temporal_precision"]["block_days"] == 4
    assert report["detectable_effect_80pct"] > 0


def test_plan_logger_shape_without_redundant_pi(script):
    row = decision(script, script.MX.DESIGN, probe=True)
    detail = json.loads(row["detail_json"])
    pi = detail["mixture"].pop("pi")
    row["detail_json"] = json.dumps(detail)
    row["candidates_json"] = json.dumps([{"ref": k, "propensity": v} for k, v in pi.items()])
    assert script.validate_decision(row)["status"] == "validated"


def test_duplicate_backup_and_overlapping_history_refused(script, served, tmp_path):
    from learnloop.db.copies import copy_tree_with_databases
    duplicate = tmp_path / "duplicate"
    copy_tree_with_databases(served.root, duplicate)
    twin = tmp_path / "twin"
    copy_tree_with_databases(served.root, twin)
    with pytest.raises(SystemExit, match="duplicate database"):
        script.run([twin, duplicate], **OPTIONS)
    with closing(connect(duplicate / "state.sqlite")) as c:
        c.execute("CREATE TABLE audit_extra(value INTEGER)")
        c.commit()
    with pytest.raises(SystemExit, match="overlapping attempt"):
        script.run([served.root, duplicate], **OPTIONS)


def test_output_existing_and_scratch_inside_copy_refused(script, empty, tmp_path):
    out = tmp_path / "exists.json"
    out.write_text("preserve")
    with pytest.raises(SystemExit, match="exists"):
        script.shared.check_private_output(out, inputs=[empty.root])
    assert out.read_text() == "preserve"
    with pytest.raises(SystemExit, match="scratch"):
        script.run([empty.root], scratch_root=empty.root / "scratch", **OPTIONS)
