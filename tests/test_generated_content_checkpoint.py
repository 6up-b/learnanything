"""A stored draft must not bypass the generated-content boundary on resume."""

from learnloop.diagnosis.text_gaps.pipeline import PipelineClients, process_learner_text
from learnloop.diagnosis.text_gaps.sources import tutor_question_text
from learnloop.vault.loader import load_vault
from tests.generated_content_helpers import AnswerSequence, prerequisite_draft
from tests.learner_text_gaps_review_helpers import EIGENVECTOR_GAP, _ask, _vault
from tests.text_gap_fakes import GapTutor


def test_blank_saved_draft_is_not_reused_to_create_content(tmp_path):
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
    assert row["action"] == "unmatched_prerequisite"
    assert row["detail"]["reason"] == "draft_failed: AIInvalidOutput"
    assert client.requests == []
    after = load_vault(root)
    assert "blank_saved_concept" not in after.concepts
    assert "lo_ltg_blank_saved" not in after.learning_objects
