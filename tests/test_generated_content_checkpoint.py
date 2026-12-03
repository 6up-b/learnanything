"""A stored draft resumes its creation as before the contract: reuse never pays and never changes the outcome.

A blank saved draft still creates a blank-titled concept, as it did before; that is the pre-existing defect the
ledger's SC-25 leaves to the owner, not something a resumed draft decides on its own."""

from learnloop.diagnosis.text_gaps.pipeline import PipelineClients, process_learner_text
from learnloop.diagnosis.text_gaps.sources import tutor_question_text
from learnloop.vault.loader import load_vault
from tests.generated_content_helpers import AnswerSequence, prerequisite_draft
from tests.learner_text_gaps_review_helpers import EIGENVECTOR_GAP, _ask, _vault
from tests.text_gap_fakes import GapTutor


def test_a_saved_blank_draft_resumes_its_creation_as_before(tmp_path):
    root, repo = _vault(tmp_path)
    event = _ask(root, repo, GapTutor(EIGENVECTOR_GAP))
    vault = load_vault(root)
    text = tutor_question_text(vault, repo, event)
    bad = prerequisite_draft(concept_title=" ")
    client = AnswerSequence(prerequisite_draft())
    progress = {"created": {
        "draft": bad.model_dump(mode="json"), "concept_id": "blank_saved_concept",
        "learning_object_id": "lo_ltg_blank_saved", "subject_id": text.subject_id, "edge_id": None,
    }}
    row = process_learner_text(root, repo, text, progress=progress,
                               clients=PipelineClients(drafter=lambda: client))
    assert row["action"] == "created_prerequisite"
    assert client.requests == []
    after = load_vault(root)
    assert "blank_saved_concept" in after.concepts
    assert "lo_ltg_blank_saved" in after.learning_objects
