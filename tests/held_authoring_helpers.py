"""Proposal fakes and assertions for held-question route tests."""

import json

from learnloop.content.proposals.ai_contracts import AuthoringProposal
from tests.structured_ai import StructuredClientFake


def _item(client_id: str, learning_object_id: str, prompt: str, key: str) -> dict:
    return {
        "client_item_id": client_id, "item_type": "practice_item", "operation": "create",
        "proposed_entity_id": f"pi_{client_id}", "source_ref_ids": ["manual"],
        "rationale": "AUTHOR_FREE_TEXT", "review_route": "auto_apply",
        "payload": {
            "learning_object_id": learning_object_id, "practice_mode": "short_answer",
            "attempt_types_allowed": ["independent_attempt"], "prompt": prompt, "expected_answer": key,
            "evidence_facets": [], "grading_rubric": {"max_points": 4, "criteria": [
                {"id": "correctness", "points": 4, "description": "Gives the value."}], "fatal_errors": []},
        },
    }


def _proposal(*items: dict) -> AuthoringProposal:
    return AuthoringProposal.model_validate({
        "summary": "AUTHOR_FREE_TEXT", "source_refs": [{"ref_type": "manual_context", "ref_id": "manual"}],
        "items": list(items)})


def _duplicate(question) -> dict:
    """The held question returned exactly, under a new id."""

    return _item("dup", question.learning_object_id, question.prompt, question.key)


def _ordinary(question) -> dict:
    return _item("fresh", question.learning_object_id, "What is the trace of the 2x2 identity matrix?", "2")


class _Author(StructuredClientFake):
    provider_name = "codex"
    provider_type = "test"
    model = "test-model"

    def __init__(self, *answers: AuthoringProposal) -> None:
        self.answers = list(answers)
        self.prompts: list[str] = []

    def run_authoring_proposal(self, context):
        self.prompts.append(json.dumps(context.instructions or ""))
        return self.answers.pop(0)


def _safe_batch_text(repository, patch_id):
    batch = repository.proposal_batch(patch_id)
    assert "AUTHOR_FREE_TEXT" not in batch["summary"]
    assert "generated question(s) left out" in batch["summary"]


