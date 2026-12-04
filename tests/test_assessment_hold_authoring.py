"""A generated practice question never repeats one still held from the learner (an exam item, a lesson's delayed check
sealed or published), on any authoring route: the author is not shown a held item, but nothing stopped it returning
one under a new id. The generic held-question matcher screens every generated practice payload before it is repaired,
gated by a model, or persisted where the learner sees it (the review queue, auto-apply)."""

from __future__ import annotations

import json

import pytest

from tests.assessment_hold_helpers import ORDINARY, QUESTION_STATES, held_question
from tests.held_authoring_helpers import _Author, _duplicate, _ordinary, _proposal, _safe_batch_text


@pytest.fixture(params=QUESTION_STATES)
def question(request, tmp_path, monkeypatch):
    return held_question(request.param, tmp_path, monkeypatch)


def _persisted(question) -> list[dict]:
    """Every generated row waiting in the review queue or applied from it."""

    return [{"payload": json.loads(payload), "validation_status": status}
            for payload, status in question.lesson.rows(
                "SELECT payload_json, validation_status FROM proposed_patch_items")]


def _repeats(question, rows: list[dict]) -> list[dict]:
    return [row for row in rows
            if question.prompt in json.dumps(row["payload"]) or question.key in json.dumps(row["payload"])]


def _vault_repeats(question) -> list[str]:
    """Items written to the vault (auto-applied) carrying the held question."""

    held_ids = {ORDINARY}
    return [item.id for item in question.lesson.vault().practice_items.values()
            if item.id.startswith("pi_dup") or (item.id.startswith("pi_fresh") and item.prompt == question.prompt)
            if item.id not in held_ids]


def test_generic_authoring_leaves_out_a_returned_held_question(question):
    from learnloop.content.proposals.proposals import generate_authoring_proposal

    author = _Author(_proposal(_duplicate(question), _ordinary(question)), _proposal(_ordinary(question)))
    patch_id = generate_authoring_proposal(question.lesson.paths.root, author, instructions="Write two more.")
    rows = _persisted(question)
    assert rows and not _repeats(question, rows)
    assert any(row["payload"]["prompt"].startswith("What is the trace") for row in rows)
    # Not auto-applied, and no repair request carried it back to the model.
    assert not _vault_repeats(question)
    assert not [prompt for prompt in author.prompts[1:] if question.prompt in prompt or question.key in prompt]
    [(summary,)] = question.lesson.rows("SELECT summary FROM proposed_patches WHERE id = ?", (patch_id,))
    assert "1 generated question(s) left out" in summary
    _safe_batch_text(question.lesson.repository, patch_id)


def test_a_repair_that_returns_a_held_question_keeps_the_item_it_would_replace(question):
    from learnloop.content.proposals.proposals import generate_authoring_proposal

    broken = _ordinary(question)
    # Fails deterministic validation (an audit owing its trace), so the repair round trip runs.
    broken["payload"]["tags"] = ["generated"]
    broken["audit"] = {"audit_type": "deterministic_validator", "status": "not_applicable_with_trace",
                       "summary": "Conceptual item; no numeric validation."}
    repaired = _duplicate(question)
    repaired["client_item_id"] = broken["client_item_id"]
    author = _Author(_proposal(broken), _proposal(repaired))
    patch_id = generate_authoring_proposal(question.lesson.paths.root, author, instructions="Write one more.")
    _safe_batch_text(question.lesson.repository, patch_id)
    assert len(author.prompts) == 2
    rows = _persisted(question)
    assert rows and not _repeats(question, rows)
    assert not _vault_repeats(question)


def test_an_imported_proposal_leaves_out_a_held_question(question):
    from learnloop.content.proposals.proposals import persist_authoring_proposal

    patch_id = persist_authoring_proposal(question.lesson.paths.root, _proposal(_duplicate(question), _ordinary(question)))
    _safe_batch_text(question.lesson.repository, patch_id)
    rows = _persisted(question)
    assert rows and not _repeats(question, rows)
    assert not _vault_repeats(question)


def test_diagnostic_authoring_leaves_out_a_held_question_and_keeps_its_need_open(question):
    from learnloop.clock import utc_now_iso
    from learnloop.content.proposals.proposals import generate_diagnostic_proposal

    repository = question.lesson.repository
    repository.insert_misconception(id="mc_held", learning_object_id=question.learning_object_id,
                                    statement="confuses the factor", signature="the wrong factor",
                                    facet_ids=[], severity=0.9, status="active")
    now = utc_now_iso()
    need_id = repository.upsert_intervention_need({
        "attempt_id": "att_need", "learning_object_id": question.learning_object_id, "practice_item_id": ORDINARY,
        "desired_intent": "repair", "trigger_reason": "severe_error_event", "target_facets": [], "error_types": [],
        "priority": 0.9, "status": "pending", "blocked_reason": "no_suitable_item", "candidate_requirements": {},
        "diagnostic_focus": {"misconception_ids": ["mc_held"], "misconception_statements": {"mc_held": "x"},
                             "source_practice_item_id": ORDINARY},
        "created_at": now, "updated_at": now})
    duplicate = _duplicate(question)
    duplicate["review_route"] = "review_required"
    patch_id = generate_diagnostic_proposal(question.lesson.paths.root, _Author(_proposal(duplicate)),
                                            need_id=need_id)
    assert not _repeats(question, _persisted(question))
    _safe_batch_text(repository, patch_id)
    assert repository.proposal_items(patch_id) == []
    assert repository.intervention_need(need_id)["status"] == "pending"


def test_source_ingestion_leaves_out_a_held_question(question, tmp_path):
    from learnloop.content.pipeline.source_ingestion import ingest_canonical_source
    from tests.source_ingestion_helpers import _FakeCanonicalClient, _source_file

    class Ingest(_FakeCanonicalClient):
        def run_canonical_ingest(self, context):
            proposal = super().run_canonical_ingest(context)
            items = []
            for item in proposal.items:
                if item.item_type == "practice_item":
                    payload = item.payload.model_copy(update={"prompt": question.prompt,
                                                              "expected_answer": question.key})
                    item = item.model_copy(update={"payload": payload})
                items.append(item)
            return proposal.model_copy(update={"items": [item.model_copy(update={"rationale": "AUTHOR_FREE_TEXT"})
                                                       for item in items], "summary": "AUTHOR_FREE_TEXT"})

    result = ingest_canonical_source(question.lesson.paths.root, str(_source_file(tmp_path)), Ingest(),
                            subject_id="linear-algebra")
    _safe_batch_text(question.lesson.repository, result.patch_id)
    rows = _persisted(question)
    assert rows and not _repeats(question, rows)
    assert not _vault_repeats(question)


@pytest.mark.parametrize("check", ["batch_text", "identifiability", "aliases"])
def test_study_map_synthesis_leaves_out_a_held_question(tmp_path, check):
    from learnloop.content.synthesis.source_set_synthesis import create_study_map
    from learnloop.vault.writer import upsert_learning_object, upsert_practice_item
    from tests.helpers import NOW_ISO as NOW
    from tests.source_set_synthesis_helpers import _CLOCK, FakeSynthesisClient, _default_payload, _setup

    root, repository = _setup(tmp_path)
    upsert_learning_object(root, {"id": "lo_held", "title": "Held", "subjects": ["linear-algebra"],
                                  "concept": "symmetric_matrix", "knowledge_type": "definition",
                                  "summary": "Held topic.", "created_at": NOW, "updated_at": NOW})
    prompt = "Explain why every real symmetric matrix has an orthonormal eigenbasis, held for the exam."
    upsert_practice_item(root, {"id": "pi_held_exam", "learning_object_id": "lo_held", "practice_mode": "short_answer",
                                "attempt_types_allowed": ["independent_attempt"], "evidence_facets": [],
                                "prompt": prompt, "expected_answer": "By the spectral theorem.",
                                "grading_rubric": {"max_points": 4, "criteria": [
                                    {"id": "correctness", "points": 4, "description": "Cites the theorem."}]},
                                "created_at": NOW, "updated_at": NOW})
    repository.insert_exam_pool_items([{"id": "epi_synth", "goal_id": "goal_synth", "practice_item_id": "pi_held_exam",
                                        "reserved_at": "2026-11-01T00:00:00Z"}])

    from tests.facet_identity_fakes import FakeFacetJudge
    from tests.facet_identity_ingest_helpers import DEF_CLAIM, DUP_CLAIM, DUP_ID, _with_duplicate

    def repeating(context, _call):
        payload = _with_duplicate(context, _call) if check == "aliases" else _default_payload(context)
        payload.summary = "AUTHOR_FREE_TEXT"
        payload.practice_items[0] = payload.practice_items[0].model_copy(update={"prompt": prompt})
        return payload

    result = create_study_map(root, "set_la", client=FakeSynthesisClient(builder=repeating), brief={"depth": "intro"},
                              repository=repository, clock=_CLOCK,
                              facet_identity_client=FakeFacetJudge(clusters=[[DEF_CLAIM, DUP_CLAIM]]) if check == "aliases" else None)
    rows = repository.proposal_items(result.proposal_id)
    assert rows and not [row for row in rows if prompt in json.dumps(row["payload"])]
    assert any(diagnostic.get("gate") == "held_questions" for diagnostic in result.gate_diagnostics)

    if check == "batch_text":
        _safe_batch_text(repository, result.proposal_id)
        with repository.connection() as connection:
            saved = [row[0] for row in connection.execute("SELECT result_json FROM model_work_checkpoints")]
        assert all("AUTHOR_FREE_TEXT" not in row for row in saved)
    else:
        assert any("facet_symmetry_definition" in need["facet_ids"] for need in result.generation_needs)

    if check == "aliases":
        assert result.facet_identity["in_run_retired"] == 1
        assert any(target["facet"] == DUP_ID for row in rows if row["item_type"] == "practice_item"
                   for criterion in row["payload"]["grading_rubric"]["criteria"] for target in criterion["targets"])
        assert not any(need["capability"] == "retrieval" or DUP_ID in need["facet_ids"]
                       for need in result.generation_needs)
