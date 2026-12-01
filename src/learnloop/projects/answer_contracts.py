"""Completeness of project answers, before a stage can be persisted."""

from learnloop.ai.structured_contracts import Predicate, contract_of


def candidate_contract(requested: int):
    # Individual candidates still need local citation and validity checks.
    return contract_of(Predicate(
        "candidate_batch", lambda answer: requested <= 0 or bool(answer.candidates),
        "Return at least one candidate when candidates were requested; fewer than candidate_count is allowed.",
    ))


def closed_book_contract(ids):
    expected = frozenset(ids)
    # An explicit blank answer is still evidence for the existing grader.
    return contract_of(Predicate(
        "closed_book_coverage",
        lambda answer: len(answer.answers) == len(expected) and {row.id for row in answer.answers} == expected,
        "Return exactly one answer for each supplied question id, with no duplicate or unknown ids.",
    ))


def grade_contract(ids):
    expected = frozenset(ids)
    # Zero scores, incorrect verdicts and blank feedback are valid grades.
    return contract_of(Predicate(
        "grade_coverage",
        lambda answer: len(answer.grades) == len(expected) and {row.id for row in answer.grades} == expected,
        "Return exactly one grade for each supplied item id, with no duplicate or unknown ids.",
    ))
