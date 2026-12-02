"""Response coverage obligations, separate from path labels and primary selection.

Only missing coverage asks again: a supplied id the answer left out. An extra, unknown or duplicate id is the
validator's to drop (``reading_paths.validate``, ``deliverable_path``), as it always did, so it never costs a request.
"""

from learnloop.ai.structured_contracts import Predicate, contract_of


def reading_contract(inputs):
    expected = {section.section_id for section in inputs.sections}
    return contract_of(Predicate(
        "section_coverage",
        lambda answer: expected <= {row.section_id for row in answer.sections},
        "Return every supplied section_id, with its label and reason.",
    ))


def deliverable_contract(inputs):
    supplied = {lo.learning_object_id for lo in inputs.los if lo.treatments}
    required = {lo.learning_object_id for lo in inputs.los if any(t.primary_eligible for t in lo.treatments)}

    def covered(answer):
        ids = {row.learning_object_id for row in answer.entries}
        # An empty answer to supplied topics is missing coverage even when none of them has a primary section.
        return required <= ids and (bool(ids) or not supplied)

    return contract_of(Predicate(
        "topic_coverage", covered,
        "Return each supplied topic with an eligible primary section by learning_object_id. "
        "Topics without an eligible primary section may be omitted.",
    ))
