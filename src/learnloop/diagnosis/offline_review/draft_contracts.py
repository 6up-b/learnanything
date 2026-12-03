"""Completeness of offline generated probe drafts, before reusable stage writes."""
import time

from learnloop.ai.errors import AIInvalidOutput, AITurnTimeout
from learnloop.ai.structured_contracts import LastAnswer, RecoveryAllowance, checked_structured_call, last_answer_or


def generate_draft(client, prompt, contract, request, admission):
    timeout = getattr(getattr(client, "profile", None), "timeout_seconds", None)
    deadline = None if timeout is None else time.monotonic() + timeout

    def remaining():
        return None if deadline is None else deadline - time.monotonic()

    def send(attempt, check):
        with admission(attempt.prompt, bool(attempt.ordinal)):
            return request(client, attempt.prompt, check=check,
                           timeout_seconds=attempt.timeout_seconds if attempt.ordinal else None)

    def failure(info):
        if info.reason == "deadline":
            return AITurnTimeout("The probe draft deadline expired")
        return AIInvalidOutput("The probe draft is unusable")

    try:
        return checked_structured_call(
            first_prompt=prompt, contract=contract, send=send, checkpoint=None,
            recovery=RecoveryAllowance(admit=lambda: True, remaining_seconds=remaining),
            failure=last_answer_or(failure),
        )
    except LastAnswer as last:
        # Still blank: saved as drafted under its own probe id and taken by the verifier or the exclusion checks,
        # as every draft was before the correction (a settled outcome, never generated again).
        return last.answer
