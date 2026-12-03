from __future__ import annotations

import pytest

from tests.helpers import create_basic_vault, seed_due_item


@pytest.fixture()
def ctx(tmp_path):
    import learnloop_sidecar.handlers  # noqa: F401 — registers methods
    from learnloop_sidecar.context import SidecarContext

    paths = create_basic_vault(tmp_path / "vault")
    seed_due_item(paths)
    context = SidecarContext()
    context.load(tmp_path / "vault")
    return context


def _call(ctx, name: str, params: dict):
    from learnloop_sidecar.registry import METHOD_REGISTRY

    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def test_goals_list_includes_report_for_active_goals(ctx):
    out = _call(ctx, "goals_list", {})
    assert out["version"] == 1
    goal = out["goals"][0]
    assert goal["id"] == "goal_linear_algebra_ml"
    assert goal["report"]["total"] > 0
    assert 0 <= goal["report"]["atRiskCount"] <= goal["report"]["total"]
    # Dual-axis + pace fields for the banner.
    report = goal["report"]
    assert {
        "certifiedCount",
        "examinedCount",
        "attainmentFraction",
        "predictedRecallMean",
        "attemptsRemaining",
        "attemptsRemainingIsPartial",
        "attemptsRemainingDetail",
        "pace",
        "latestExam",
    } <= set(report)
    assert set(report["attemptsRemainingDetail"]) == {
        "unreachable",
        "noSupply",
        "lowerBound",
    }
    assert report["attainmentFraction"] is None or 0.0 <= report["attainmentFraction"] <= 1.0
    assert {
        "attemptsPerDay",
        "attemptsLast14d",
        "daysLeft",
        "attemptsRemaining",
        "neededPerDay",
        "onPace",
        "attemptsLogged",
    } <= set(report["pace"])
    assert report["latestExam"] is None  # no exam taken in this fixture


def test_goal_report_lists_at_risk_facets(ctx):
    out = _call(ctx, "get_goal_report", {"goalId": "goal_linear_algebra_ml"})
    report = out["report"]
    assert len(report["atRisk"]) == report["atRiskCount"]
    entry = report["atRisk"][0]
    assert {
        "learningObjectId",
        "facetId",
        "label",
        "currentRecall",
        "projectedRecall",
        "predictedCurrent",
        "predictedAtHorizon",
        "evidenceMass",
        "certified",
        "attemptsToCertify",
        "certificationReachable",
        "attemptsIsLowerBound",
    } <= set(entry)
    # Sorted worst-first: uncertified before certified, low predictions first.
    keys = [(f["certified"], f["predictedAtHorizon"]) for f in report["atRisk"]]
    assert keys == sorted(keys)


def test_goal_report_names_each_skill_by_its_title_not_its_id(ctx):
    from learnloop.vault.models import EvidenceFacet

    vault, _repository = ctx.require_vault()
    entries = _call(ctx, "get_goal_report", {"goalId": "goal_linear_algebra_ml"})["report"]["atRisk"]
    assert entries
    # A skill with no registered title has none in the report (the id is never offered as one).
    untitled = [entry for entry in entries if not getattr(vault.evidence_facets.get(entry["facetId"]), "title", None)]
    assert untitled and all(entry["facetTitle"] is None for entry in untitled)
    named = entries[0]["facetId"]
    vault.evidence_facets[named] = EvidenceFacet(id=named, title="Projecting onto a line")
    entries = _call(ctx, "get_goal_report", {"goalId": "goal_linear_algebra_ml"})["report"]["atRisk"]
    assert [entry["facetTitle"] for entry in entries if entry["facetId"] == named] == ["Projecting onto a line"]


def test_create_goal_writes_yaml_and_reloads(ctx):
    created = _call(
        ctx,
        "create_goal",
        {
            "title": "Exam prep!",
            "intentSentence": "I want to use linear algebra for signal processing.",
            "targetRecall": 0.9,
            "concepts": ["singular_value_decomposition"],
            "facets": [],
            "examEnabled": True,
            "dueAt": "2026-08-15T00:00:00Z",
        },
    )
    goal = created["goal"]
    assert goal["id"] == "goal_exam_prep"
    assert goal["intentSentence"] == "I want to use linear algebra for signal processing."
    assert goal["creationSource"] == "learner"
    assert goal["resolvedQuestSentence"] == "I want to use linear algebra for signal processing."
    assert goal["questBasis"] == "explicit_intent"
    assert goal["targetRecall"] == pytest.approx(0.9)
    assert goal["exam"]["enabled"] is True
    assert goal["report"]["total"] > 0

    vault, _repository = ctx.require_vault()
    persisted = next(entry for entry in vault.goals if entry.id == goal["id"])
    assert persisted.intent_sentence == "I want to use linear algebra for signal processing."

    # Duplicate title gets a distinct id.
    again = _call(
        ctx,
        "create_goal",
        {
            "title": "Exam prep!",
            "targetRecall": 0.8,
            "concepts": ["singular_value_decomposition"],
            "facets": [],
            "examEnabled": False,
        },
    )
    assert again["goal"]["id"] == "goal_exam_prep_2"
    assert again["goal"]["resolvedQuestSentence"] == (
        "Be good at problems covered by the goal “Exam prep!”."
    )
    assert again["goal"]["questBasis"] == "practice_goal"


def test_create_goal_rejects_empty_scope(ctx):
    from learnloop_sidecar.errors import SidecarError

    with pytest.raises(SidecarError):
        _call(
            ctx,
            "create_goal",
            {"title": "Nothing", "targetRecall": 0.8, "concepts": [], "facets": [], "examEnabled": False},
        )


def test_create_goal_enqueues_durable_population_batch(ctx):
    from learnloop.content.pipeline.runner import RunnerServices

    vault, repository = ctx.require_vault()
    ctx.ingest_jobs.bind(
        repository,
        vault.root,
        services=RunnerServices(),
        background=False,
    )
    runner = ctx.ingest_jobs._require_runner()
    runner.handlers["goal_population"] = lambda job_ctx: {
        "goal_id": job_ctx.payload["goal_id"],
        "generated": 2,
        "applied_count": 2,
    }

    created = _call(
        ctx,
        "create_goal",
        {
            "title": "Durable practice",
            "targetRecall": 0.8,
            "concepts": ["singular_value_decomposition"],
            "facets": [],
            "examEnabled": False,
            "populatePractice": True,
        },
    )

    batch = created["populationBatch"]
    assert batch["workflowType"] == "goal_population"
    assert batch["status"] == "completed"
    assert batch["jobs"][0]["result"] == {
        "goalId": created["goal"]["id"],
        "generated": 2,
        "appliedCount": 2,
    }


def test_update_goal_status_and_paused_goals_skip_reports(ctx):
    out = _call(ctx, "update_goal_status", {"goalId": "goal_linear_algebra_ml", "status": "paused"})
    assert out["goal"]["status"] == "paused"
    assert out["goal"]["report"] is None
    listed = _call(ctx, "goals_list", {})
    assert listed["goals"][0]["status"] == "paused"


def test_existing_goal_intent_can_be_added_and_cleared(ctx):
    added = _call(
        ctx,
        "update_goal_intent",
        {
            "goalId": "goal_linear_algebra_ml",
            "intentSentence": "I want to understand the models I deploy.",
        },
    )
    assert added["goal"]["intentSentence"] == (
        "I want to understand the models I deploy."
    )
    assert added["goal"]["resolvedQuestSentence"] == (
        "I want to understand the models I deploy."
    )
    assert added["goal"]["questBasis"] == "explicit_intent"

    cleared = _call(
        ctx,
        "update_goal_intent",
        {"goalId": "goal_linear_algebra_ml", "intentSentence": "  "},
    )
    assert cleared["goal"]["intentSentence"] is None
    assert cleared["goal"]["questBasis"] == "legacy_title"


def test_goal_feasibility_transient_probe(ctx):
    out = _call(
        ctx,
        "goal_feasibility",
        {"concepts": ["singular_value_decomposition"], "facets": [], "targetRecall": 0.8},
    )
    assert out["scopeFacetCount"] > 0
    assert out["uncoveredConcepts"] == []
    # Unknown concept has no LOs -> uncovered.
    missing = _call(
        ctx,
        "goal_feasibility",
        {"concepts": ["concept_nonexistent"], "facets": [], "targetRecall": 0.8},
    )
    assert missing["uncoveredConcepts"] == ["concept_nonexistent"]

    preview = _call(
        ctx,
        "goal_feasibility",
        {
            "title": "Signals exam",
            "intentSentence": "I want to understand Fourier methods.",
            "examEnabled": True,
            "concepts": ["singular_value_decomposition"],
            "facets": [],
            "targetRecall": 0.8,
        },
    )
    assert preview["resolvedQuestSentence"] == (
        "I want to understand Fourier methods."
    )
    assert preview["questBasis"] == "explicit_intent"


def _issue(repository, goal_id, *, kind, snapshot):
    from learnloop.goals.forecast_ledger import issue_forecast

    return issue_forecast(
        repository,
        goal_id=goal_id,
        kind=kind,
        input_snapshot_hash=snapshot,
        algorithm_version="mvp-0.7",
        horizon="2026-08-15T00:00:00Z",
        target_metric="cold_correctness" if kind == "decay" else "qualifying_attempts_per_day",
        predicted_value=0.8 if kind == "decay" else 1.0,
    )


def test_report_omits_active_forecasts_when_none_open(ctx):
    report = _call(ctx, "goals_list", {})["goals"][0]["report"]
    assert "activeForecasts" not in report
    detail = _call(ctx, "get_goal_report", {"goalId": "goal_linear_algebra_ml"})["report"]
    assert "activeForecasts" not in detail


def test_report_exposes_open_forecast_ids_read_only(ctx):
    vault, repository = ctx.require_vault()
    goal_id = "goal_linear_algebra_ml"

    pace = _issue(repository, goal_id, kind="pace", snapshot="snap-pace")

    # Only the pace kind is open: it surfaces, decay stays absent.
    report = _call(ctx, "goals_list", {})["goals"][0]["report"]
    assert report["activeForecasts"]["pace"] == {"id": pace["id"], "issuedAt": pace["issued_at"]}
    assert "decay" not in report["activeForecasts"]

    decay = _issue(repository, goal_id, kind="decay", snapshot="snap-decay")
    detail = _call(ctx, "get_goal_report", {"goalId": goal_id})["report"]
    assert detail["activeForecasts"]["pace"]["id"] == pace["id"]
    assert detail["activeForecasts"]["decay"]["id"] == decay["id"]

    # Rendering references issued rows; it must never issue one. Repeated reads
    # across both handlers leave the ledger row count unchanged (spec §4.1).
    rows_before = len(repository.list_forecasts(goal_id))
    _call(ctx, "goals_list", {})
    _call(ctx, "get_goal_report", {"goalId": goal_id})
    _call(ctx, "goals_list", {})
    assert len(repository.list_forecasts(goal_id)) == rows_before


def test_resolved_forecast_drops_out_of_active_set(ctx):
    vault, repository = ctx.require_vault()
    goal_id = "goal_linear_algebra_ml"
    pace = _issue(repository, goal_id, kind="pace", snapshot="snap-pace")
    repository.update_forecast_resolution(
        pace["id"], status="resolved", resolved_at="2026-08-16T00:00:00Z", resolved_value=1.0
    )
    report = _call(ctx, "goals_list", {})["goals"][0]["report"]
    assert "activeForecasts" not in report


def test_goal_report_series_endpoint(ctx):
    out = _call(
        ctx,
        "get_goal_report_series",
        {"goalId": "goal_linear_algebra_ml", "maxPoints": 3},
    )
    assert out["goalId"] == "goal_linear_algebra_ml"
    assert 1 <= len(out["series"]) <= 3
    assert {
        "at",
        "onTrackCount",
        "total",
        "onTrackFraction",
        "certifiedCount",
        "examinedCount",
        "attainmentFraction",
        "predictedRecallMean",
    } <= set(out["series"][-1])
