"""Response coverage obligations, separate from path labels and primary selection."""

from learnloop.ai.structured_contracts import Predicate, contract_of


def reading_contract(inputs):
    expected = {section.section_id for section in inputs.sections}
    return contract_of(Predicate(
        "section_coverage",
        lambda answer: (len(answer.sections) == len(expected)
                        and {row.section_id for row in answer.sections} == expected),
        "Return every supplied section_id exactly once, with its label and reason, and no other section IDs.",
    ))


def deliverable_contract(inputs):
    supplied = {lo.learning_object_id for lo in inputs.los if lo.treatments}
    required = {lo.learning_object_id for lo in inputs.los if any(t.primary_eligible for t in lo.treatments)}

    def covered(answer):
        ids = [row.learning_object_id for row in answer.entries]
        return len(ids) == len(set(ids)) and required <= set(ids) <= supplied

    return contract_of(Predicate(
        "topic_coverage", covered,
        "Return each supplied topic with an eligible primary section exactly once by learning_object_id; "
        "use only supplied topic IDs. Topics without an eligible primary section may be omitted.",
    ))
