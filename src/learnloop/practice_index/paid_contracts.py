"""Opt-in structured contracts for paid calls and their reusable answers."""

__all__ = ["LastAnswer", "defaulted_failure", "failure", "validated"]

from collections.abc import Callable
from typing import Any

from learnloop.ai.errors import AIInvalidOutput, AITurnTimeout
from learnloop.ai.structured_contracts import Contract, ContractFailure, LastAnswer, first_failure, last_answer_or


def validated(contract: Contract, validate: Callable[[Any], Any] | None):
    """Check saved answers before the existing validator can return a usable value."""
    def check(answer):
        failed = first_failure(contract, answer)
        if failed is not None:
            raise AIInvalidOutput(f"The structured answer failed {failed.name}")
        return validate(answer) if validate is not None else answer

    return check


def failure(info: ContractFailure) -> Exception:
    if info.reason == "deadline":
        return AITurnTimeout("The time box ran out before the contract correction")
    return AIInvalidOutput(f"The structured answer could not satisfy its contract: {info.reason}")



#: A spent correction returns its last answer (``PaidCalls.call(incomplete="default")``).
defaulted_failure = last_answer_or(failure)
