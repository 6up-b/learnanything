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

    def covered(answer):
        returned = [row.id for row in answer.grades]
        # The stage's own checks: a supplied id without a grade, or two grades for one id. An extra unique id is
        # left unread downstream, so it is no reason to ask again. Zero scores, incorrect verdicts and blank
        # feedback are valid grades.
        return expected <= set(returned) and len(set(returned)) == len(returned)

    return contract_of(Predicate(
        "grade_coverage", covered,
        "Return exactly one grade for each supplied item id, with no duplicate or unknown ids.",
    ))
