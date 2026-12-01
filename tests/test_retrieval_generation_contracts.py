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


@pytest.mark.parametrize("cancel", [False, True])
def test_failed_generation_never_marks_empty_passages_done(tmp_path, cancel):
    stopped = []
    repo, vault, bad, good, run = generation_case(tmp_path, cancelled=lambda: bool(stopped))
    client = AnswerSequence(bad, bad, good, after_send=(lambda: stopped.append(True)) if cancel else None)
    result = run(client)
    assert result["status"] == ("cancelled" if cancel else "failed")
    assert result["passages_written"] == result["questions_written"] == 0
    assert len(client.requests) == (1 if cancel else 2)
    directory = D.data_dir(tmp_path / "data", "synthetic", vault)
    assert D.done_passages(directory) == set()


def test_generation_correction_is_refused_by_the_existing_dollar_budget(tmp_path):
    repo, vault, bad, good, run = generation_case(tmp_path)
    client = AnswerSequence(bad, good, input_tokens=10**10)
    result = run(client)
    assert result["status"] == "capped"
    assert len(client.requests) == 1
    assert result["questions_written"] == result["passages_written"] == 0
    roots = [r for r in receipts(repo, D.TASK) if r["parent_call_id"] is None]
    assert len(roots) == 1 and roots[0]["status"] == "failed"
