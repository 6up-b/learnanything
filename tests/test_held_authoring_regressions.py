"""Held-question screening preserves unrelated practice and retryable topic work."""

from __future__ import annotations

import pytest

from learnloop.content.proposals.proposals import generate_authoring_proposal, persist_authoring_proposal
from tests.assessment_hold_helpers import held_question
from tests.held_authoring_helpers import _Author, _duplicate, _item, _ordinary, _proposal, _safe_batch_text


@pytest.mark.parametrize("state", ["exam", "sealed", "legacy_sealed"])
@pytest.mark.parametrize(("held_prompt", "held_key", "prompt", "key"), [
    ("Name the chance of a fair coin landing heads.", "1/2", "Integrate 1/2 with respect to x.", "x/2 + C"),
    ("Name the chance of a fair coin landing heads.", "0.5", "Integrate 0.5 with respect to x.", "0.5x + C"),
    ("Compute 3+4", "7", "Compute 3×4", "12"),
    ("Compute 3+4", "7", "Compute 3x4", "12"),
    ("Solve x < 4", "x < 4", "Solve x > 4", "x > 4"),
])
def test_unrelated_numbers_and_distinct_operators_survive_import(
    tmp_path, monkeypatch, state, held_prompt, held_key, prompt, key,
):
    from learnloop.content.authoring.practice_leakage import sealed_digests_of
    from learnloop.vault.writer import upsert_practice_item
    from tests.teacher_fakes import RESERVED_ITEM

    question = held_question("sealed" if state == "legacy_sealed" else state, tmp_path, monkeypatch)
    if state == "exam":
        payload = question.lesson.vault().practice_items[RESERVED_ITEM].model_dump(mode="json")
        upsert_practice_item(question.lesson.paths.root, {**payload, "prompt": held_prompt, "expected_answer": held_key})
    else:
        from learnloop.db.stores import lesson_delayed_sealed
        payload = {"prompt": held_prompt, "expected_answer": held_key}
        with question.lesson.repository.atomic(), question.lesson.repository.connection() as connection:
            [original] = lesson_delayed_sealed.index(connection)
            digests = sealed_digests_of(payload)
            if state == "legacy_sealed":
                digests.pop("authoring")
            lesson_delayed_sealed.insert(connection, {
                **original, "item_id": "pi_numeric_sealed", "node_id": "numeric_node",
                "digests": digests, "sealed": {"payload": payload, "family": {}},
            })
    patch = persist_authoring_proposal(question.lesson.paths.root, _proposal(
        _item("unrelated", question.learning_object_id, prompt, key)))
    rows = question.lesson.repository.proposal_items(patch)
    assert len(rows) == 1 and rows[0]["payload"]["prompt"] == prompt
    assert question.lesson.repository.proposal_batch(patch)["summary"] == "AUTHOR_FREE_TEXT"


@pytest.mark.parametrize("legacy_receipt", [False, True])
def test_filtered_topic_retries_with_a_new_checkpoint_and_keeps_successful_parts(tmp_path, monkeypatch, legacy_receipt):
    question = held_question("exam", tmp_path, monkeypatch)
    author = _Author(_proposal(_ordinary(question)), _proposal(_duplicate(question)), _proposal(_ordinary(question)))
    states = []
    kwargs = dict(
        part_requests=[{"topic_id": "good", "instructions": "First topic"},
                       {"topic_id": "filtered", "instructions": "Second topic"}],
        checkpoint_scope="held-topic-test", part_status=lambda rows: states.append([dict(row) for row in rows]),
    )
    with pytest.raises(ValueError, match="No new questions were written for filtered this time"):
        generate_authoring_proposal(question.lesson.paths.root, author, **kwargs)
    repository = question.lesson.repository
    batches = repository.proposal_batches()
    assert len(batches) == 1
    good_patch = batches[0]["id"]
    assert states[-1][1]["status"] == "all_questions_filtered"
    assert "patch_id" not in states[-1][1]
    if legacy_receipt:
        key = "held-topic-test:part:1"
        saved = repository.model_checkpoint(key)["result"]
        repository.discard_model_checkpoint(key, result=saved)
        repository.save_model_checkpoint(key, purpose="authoring_part",
                                         result={name: value for name, value in saved.items()
                                                 if name != "all_questions_filtered"})
    generate_authoring_proposal(question.lesson.paths.root, author, **kwargs)
    assert len(author.prompts) == 3 and author.prompts[1] == author.prompts[2]
    assert len(repository.proposal_batches()) == 2
    assert states[-1][0]["patch_id"] == good_patch
    with repository.connection() as connection:
        keys = [row[0] for row in connection.execute("SELECT cache_key FROM model_work_checkpoints WHERE purpose = 'authoring'")]
    assert len(keys) == 3 and len(set(keys)) == 3


def test_filtered_topic_replaces_summary_and_rationale_before_checkpointing(tmp_path, monkeypatch):
    question = held_question("exam", tmp_path, monkeypatch)
    author = _Author(_proposal(_duplicate(question), _ordinary(question)))
    patch = generate_authoring_proposal(
        question.lesson.paths.root, author,
        part_requests=[{"topic_id": "mixed", "instructions": "More practice"}], checkpoint_scope="mixed-test")
    _safe_batch_text(question.lesson.repository, patch)
    from tests.assessment_hold_helpers import rpc, sidecar
    shown = rpc(sidecar(question.lesson), "get_proposals", {})["result"]
    [batch] = [batch for batch in shown["batches"] if batch["id"] == patch]
    assert batch["items"] and all(item["rationale"] == batch["summary"] for item in batch["items"])
    assert "AUTHOR_FREE_TEXT" not in batch["summary"]
    with question.lesson.repository.connection() as connection:
        saved = [row[0] for row in connection.execute("SELECT result_json FROM model_work_checkpoints WHERE purpose = 'authoring'")]
    assert saved and all("AUTHOR_FREE_TEXT" not in row for row in saved)


def test_reader_topic_retry_writes_only_the_filtered_part(tmp_path):
    from learnloop.vault.writer import upsert_practice_item
    from tests.helpers import NOW_ISO
    from tests.section_question_parts_helpers import TOPICS, Writer, answer, enqueue, jobs_for, live_questions, section

    paths, repository = section(tmp_path, count=2)
    reserved = answer([TOPICS[1]]).items[0].payload.model_dump(mode="json", exclude_none=True)
    upsert_practice_item(paths.root, {
        **reserved, "id": "pi_reserved_topic", "surface_family": "reserved_private_family",
        "created_at": NOW_ISO, "updated_at": NOW_ISO,
    })
    repository.insert_exam_pool_items([{
        "id": "epi_topic", "goal_id": "goal_topic", "practice_item_id": "pi_reserved_topic", "reserved_at": NOW_ISO,
    }])

    class FreshOnRetry(Writer):
        def complete(self, request):
            result = super().complete(request)
            if len(self.calls) == 1:
                result.items[0].payload.expected_answer = "Every vector is mapped to zero."
                result.items[0].payload.grading_rubric.criteria[0].description = "Identifies the zero map."
            if len(self.calls) > 2:
                item = result.items[0]
                item.payload.prompt = "Describe how a linear map acts on the zero vector."
                item.payload.expected_answer = "It sends zero to zero."
            return result

    writer = FreshOnRetry()
    jobs = jobs_for(paths, repository, writer)
    batch = enqueue(jobs, count=2)
    [job] = repository.ingest_jobs_for_batch(batch)
    assert job["status"] == "failed" and "No new questions were written" in job["error"]["message"]
    assert live_questions(paths) == {f"pi_{TOPICS[0]}"}
    [successful] = repository.proposal_batches()
    assert writer.calls == [[TOPICS[0]], [TOPICS[1]]]
    assert job["payload"]["question_parts"][1]["status"] == "all_questions_filtered"
    jobs.resume_batch(batch)
    assert repository.ingest_jobs_for_batch(batch)[0]["status"] == "completed"
    assert writer.calls == [[TOPICS[0]], [TOPICS[1]], [TOPICS[1]]]
    assert live_questions(paths) == {f"pi_{TOPICS[0]}", f"pi_{TOPICS[1]}"}
    assert successful in repository.proposal_batches()


def test_a_filtered_batch_never_sends_its_rationale_to_the_repair_model(tmp_path, monkeypatch):
    question = held_question("exam", tmp_path, monkeypatch)
    broken = _ordinary(question)
    broken["payload"]["tags"] = ["generated"]
    broken["audit"] = {"audit_type": "deterministic_validator", "status": "not_applicable_with_trace",
                       "summary": "Conceptual item; no numeric validation."}
    author = _Author(_proposal(_duplicate(question), broken), _proposal(_ordinary(question)))
    patch = generate_authoring_proposal(question.lesson.paths.root, author)
    assert len(author.prompts) == 2
    assert "AUTHOR_FREE_TEXT" not in author.prompts[1]
    _safe_batch_text(question.lesson.repository, patch)


def test_legacy_sealed_prompt_hash_still_drops_an_exact_duplicate(tmp_path, monkeypatch):
    from learnloop.content.authoring.practice_leakage import sealed_digests_of
    from learnloop.db.stores import lesson_delayed_sealed

    question = held_question("sealed", tmp_path, monkeypatch)
    payload = {"prompt": "Compute 8+5", "expected_answer": "13"}
    digests = sealed_digests_of(payload)
    digests.pop("authoring")
    with question.lesson.repository.atomic(), question.lesson.repository.connection() as connection:
        [original] = lesson_delayed_sealed.index(connection)
        lesson_delayed_sealed.insert(connection, {
            **original, "item_id": "pi_legacy", "node_id": "legacy_node",
            "digests": digests, "sealed": {"payload": payload, "family": {}},
        })
    patch = persist_authoring_proposal(question.lesson.paths.root, _proposal(
        _item("legacy_copy", question.learning_object_id, payload["prompt"], payload["expected_answer"])))
    assert question.lesson.repository.proposal_items(patch) == []
    _safe_batch_text(question.lesson.repository, patch)
