"""Coverage obligations independent of workbench verdict and safety checks."""

from learnloop.ai.structured_contracts import Predicate, contract_of


def check_contract(steps):
    numbers = frozenset(step.number for step in steps)
    return contract_of(Predicate(
        "requested_steps",
        lambda answer: numbers <= {row.step for row in answer.steps},
        "Return a judgment for every supplied step number; unchecked is valid when you cannot judge it.",
    ))


# Both booleans are required by the schema. No differences and either verdict
# are legitimate; requiring prose here would force an invented difference.
METHOD_COMPARISON_CONTRACT = contract_of()
