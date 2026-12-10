"""The router's existing answer parsers as request-local completeness checks."""
from learnloop.ai.errors import AIInvalidOutput, AITurnTimeout
from learnloop.ai.structured_contracts import Predicate, contract_of, last_answer_or
from learnloop.router import requests as rq


def _schema_parser(answer, request):
    version = request.llm_schema_version
    if version == rq.LLM_POLICY_SCHEMA:
        return rq.parse_llm_policy(answer, request)
    if version == rq.LLM_POLICY_RESTRAINT_SCHEMA:
        return rq.parse_llm_policy_restraint(answer)
    if version == rq.LLM_RESTRAINT_SCHEMA:
        return rq.parse_llm_restraint(answer)
    return rq.parse_llm_choice(answer, request)


def answer_contract(request, parse=None):
    """The caller's own parser as the predicate: a correction is asked for exactly what that parser refuses. A
    request object made for one call (the follow-up gate's, which carries no options) is parsed only by its caller's
    parser; the schema's default parser is for callers that pass none."""

    parser = parse or _schema_parser

    def holds(answer):
        try:
            parser(answer, request)
        except rq.RouterResponseInvalid:
            return False
        return True

    return contract_of(Predicate(
        "router_answer", holds,
        "Provide the requested option probabilities and forecasts using only supplied IDs and the requested "
        "probability bounds; a negative decision and blank rationale are valid.",
    ))


def _failure(info):
    if info.reason == "deadline":
        return AITurnTimeout("no time left in the budget")
    if info.reason == "schema_failed":
        return AIInvalidOutput("The corrected router answer did not parse")
    return rq.RouterResponseInvalid("The router answer is unusable")


#: An unusable answer still in hand (the correction spent or not sent) goes back to the caller's parser, which records
#: the component INVALID with the parser's own reason, as it would an answer that was never corrected.
answer_failure = last_answer_or(_failure)


def readmission(vault, repository, request):
    """The correction's protection check (``learner_protection.readmission``) over the past work the card shows:
    read only on an admitted call, the one kind that may send a correction."""

    from learnloop import learner_protection as protection

    return protection.readmission(vault, repository,
                                  [getattr(ref, "attempt_id", ref) for ref in getattr(request, "evidence", ()) or ()])
