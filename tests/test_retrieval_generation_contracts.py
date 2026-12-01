import pytest

from learnloop.source_retrieval import student_data as D
from tests.generated_content_helpers import AnswerSequence
from tests.path_contract_helpers import receipts
from tests.retrieval_generation_contract_helpers import generation_case


def test_empty_generation_gets_one_correction_before_progress_is_saved(tmp_path):
    repo, vault, bad, good, run = generation_case(tmp_path)
    client = AnswerSequence(bad, good)
    result = run(client)
    assert result["status"] == "complete"
    assert result["questions_written"] > 0
    assert len(client.requests) == 2
    assert result["usage"]["charged"]["calls"] == 2
    assert result["usage"]["charged"]["retries"] == 1
    assert result["usage"]["charged"]["candidates"] == result["passages"]["planned"]
    roots = [r for r in receipts(repo, D.TASK) if r["parent_call_id"] is None]
    assert [r["status"] for r in roots] == ["failed", "completed"]
    assert roots[0]["error_type"] == "ContractRejected"
    assert run(client)["calls"] == 0
    assert len(client.requests) == 2


def test_a_cancelled_correction_marks_nothing_done(tmp_path):
    stopped = []
    repo, vault, bad, good, run = generation_case(tmp_path, cancelled=lambda: bool(stopped))
    client = AnswerSequence(bad, bad, good, after_send=lambda: stopped.append(True))
    result = run(client)
    assert result["status"] == "cancelled"
    assert result["passages_written"] == result["questions_written"] == 0
    assert len(client.requests) == 1
    directory = D.data_dir(tmp_path / "data", "synthetic", vault)
    assert D.done_passages(directory) == set()


def first_passage_only(good):
    return good.model_copy(update={"passages": good.passages[:1]})


@pytest.mark.parametrize("budgeted", [False, True])
def test_a_still_uncovered_answer_keeps_its_covered_passages_as_before(tmp_path, budgeted):
    # After the correction (or when the dollar budget refuses it) the last answer goes through the old filter: the
    # covered passage's questions and every supplied passage's progress are written, as for every answer before.
    repo, vault, bad, good, run = generation_case(tmp_path)
    partial = first_passage_only(good)
    client = AnswerSequence(partial, partial, good, input_tokens=10**10 if budgeted else 100)
    result = run(client)
    assert result["status"] == "complete"
    assert len(client.requests) == (1 if budgeted else 2)
    assert result["questions_written"] == 1
    assert result["passages_written"] == len(good.passages) == result["passages"]["planned"]
    directory = D.data_dir(tmp_path / "data", "synthetic", vault)
    assert len(D.done_passages(directory)) == len(good.passages)
    roots = [r for r in receipts(repo, D.TASK) if r["parent_call_id"] is None]
    assert {r["error_type"] for r in roots} == {"ContractRejected"}


def test_a_saved_uncovered_answer_is_reused_free(tmp_path):
    # A raw checkpoint whose progress write never happened goes through the old filter on resume, never bought again.
    repo, vault, bad, good, run = generation_case(tmp_path)
    partial = first_passage_only(good)
    assert run(AnswerSequence(partial, partial))["questions_written"] == 1
    directory = D.data_dir(tmp_path / "data", "synthetic", vault)
    for name in ("queries.jsonl", "passages.jsonl"):
        (directory / name).unlink()
    client = AnswerSequence(good)
    result = run(client)
    assert client.requests == [] and result["questions_written"] == 1
    assert result["passages_written"] == len(good.passages)
