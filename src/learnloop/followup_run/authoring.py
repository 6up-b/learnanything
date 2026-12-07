"""The one new authoring operation (spec §4.1), on a frontier LLM.

It takes the router's decision and the rival causes, and writes the question, the key, an
independently authored criterion contract and a manipulation contract. There is no
template fallback on this lane: parametric templates can't aim at specific hypotheses,
so a failure here is a typed failure (§6.2).

The context builder is where exam material is kept out (§4.1, §8): it reads the one
authority (``learner_protection.withheld_items``), fails closed when that can't be read,
and an authored question is then checked, locally, against what was withheld.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
import re
from typing import Any

from learnloop.ai.structured_contracts import Predicate, contract_of, correction_prompt
from learnloop.ai.transport import execute_structured_operation
from learnloop.clock import Clock, SystemClock
from learnloop.db.repositories import Repository
from learnloop.diagnosis.ai_contracts import (
    FollowupProbeAuthored,
    FollowupProbeContext,
    followup_probe_prompt,
)

AUTHORING_PURPOSE = "followup_probe_authoring"
#: The structured route's task: a frontier LLM, not the Decider (owner, Nov 3).
AUTHOR_ROUTE = "followup_probe_author"
#: The axes an author may declare; the rest are the system's to write.
AUTHOR_AXES: frozenset[str] = frozenset({"surface_wording", "answer_contract", "rubric"})
#: Why a miss takes the practice lane on the owner's ruling of Nov 4, 2026: a cause, or the
#: question written for it, reproduces a question still reserved.
CAUSE_MATCHES_RESERVED = "cause_matches_reserved_question"
QUESTION_MATCHES_RESERVED = "question_matches_reserved_question"
RESERVED_MATCHES: frozenset[str] = frozenset({CAUSE_MATCHES_RESERVED, QUESTION_MATCHES_RESERVED})

# Only broken output contracts get a correction; unusable content still fails its existing checks.
CONTRACT_REASK_REQUIREMENTS: Mapping[str, str] = {
    "empty_question_or_key": "Supply a nonblank prompt_md question and a nonblank expected_answer_md full answer.",
    "criteria_contract_invalid": "Supply at least two criteria with distinct nonblank IDs and positive points.",
    "prediction_names_unknown_hypothesis": "Use only hypothesis_ref values from the supplied hypotheses.",
    "prediction_not_over_the_criteria": "Each prediction must fail a nonempty set of IDs from your criteria.",
    "a_hypothesis_has_no_prediction": "Supply a prediction for every supplied hypothesis_ref.",
    "manipulation_contract_invalid": (
        "Declare changes only on surface_wording, answer_contract or rubric; "
        "do not also list a changed axis in held_constant."
    ),
}


class AuthoringRejected(ValueError):
    """An authored question failed an output check: nothing was written, nothing is served."""


@dataclass(frozen=True)
class AuthoredProbe:
    authored: FollowupProbeAuthored
    #: hypothesis id -> the criteria a learner with only that cause would miss.
    failing: Mapping[str, tuple[str, ...]]
    #: The transparent reference the prompt used -> hypothesis id.
    refs: Mapping[str, str]


def protection_view(vault: Any, repository: Repository) -> Any:
    """The withheld items; raises when they can't be read, so no prompt is built."""

    from learnloop.learner_protection import withheld_items

    withheld = withheld_items(vault, repository)
    if not withheld.available:
        raise AuthoringRejected("protection_unavailable")
    return withheld


def admissible_item(withheld: Any, item: Any) -> bool:
    return withheld.reason(str(item.id)) is None


def reserved_view(vault: Any, repository: Repository) -> Any:
    """The questions still reserved or withheld, as ``protection_view`` says; raises when they
    can't be read, so nothing is compared against half a list and no prompt is built."""

    from learnloop.content.authoring.practice_leakage import reserved_questions

    withheld = protection_view(vault, repository)
    try:
        return reserved_questions(vault, repository, withheld)
    except Exception as error:  # noqa: BLE001 - fail closed, as an unreadable predicate does
        raise AuthoringRejected("protection_unavailable") from error


def _cause_words(hypothesis: Mapping[str, Any]) -> str:
    """What the router's card and the author's prompt would show of a cause."""

    target = hypothesis.get("target_ref")
    quoted = [str(value) for value in target.values() if isinstance(value, str)] if isinstance(target, Mapping) else []
    return "\n".join([str(hypothesis.get("statement") or ""), *quoted])


def causes_match_reserved(vault: Any, repository: Repository, hypothesis_ids: Sequence[str]) -> bool:
    """The owner's ruling of Nov 4, 2026: a cause stops its probe only by reproducing a question
    still reserved, read by its words. What it was written from no longer decides, so past exam
    answers can inform a cause and an old record doesn't block one (:func:`causes_coverage` says
    what each record covered, on the receipt). Raises when protection can't be read."""

    from learnloop.content.authoring.practice_leakage import reserved_findings

    reserved = reserved_view(vault, repository)
    return any(
        reserved_findings(_cause_words(hypothesis), reserved)
        for hypothesis_id in hypothesis_ids
        if (hypothesis := repository.causal_hypothesis(str(hypothesis_id))) is not None
    )


def causes_coverage(vault: Any, repository: Repository, hypothesis_ids: Sequence[str]) -> list[dict[str, Any]]:
    """For the admission receipt: what each cause's write-time record covers. Counts, no words."""

    from learnloop.db.stores.write_provenance import Inputs, stored_record, text_sha256
    from learnloop.learner_protection import EXAM_ATTEMPT_TYPES, PastWork, hypothesis_answers

    out: list[dict[str, Any]] = []
    with repository.connection() as connection:
        past = PastWork(connection, vault, repository, withheld=protection_view(vault, repository))
        behind = hypothesis_answers(connection, hypothesis_ids)
        for hypothesis_id in hypothesis_ids:
            hypothesis = repository.causal_hypothesis(str(hypothesis_id)) or {}
            stored = stored_record(connection, "hypothesis", str(hypothesis_id))
            if stored is None:
                state = "missing"
            elif stored.text_sha256 != text_sha256(hypothesis.get("statement")):
                state = "stale"
            else:
                state = "complete" if stored.record.complete else "incomplete"
            inputs = stored.record.inputs if stored is not None else Inputs()
            answers = {*behind.get(str(hypothesis_id), ()), *(str(value) for value in inputs.answers)}
            past.load(answers)
            exam = sum(1 for answer in answers if (past.attempt(answer) or {}).get("type") in EXAM_ATTEMPT_TYPES)
            out.append({"hypothesis_id": str(hypothesis_id), "record": state, "answers": len(answers),
                        "exam_answers": exam, "items": len(inputs.items) + len(inputs.solution_items),
                        "sources": len(inputs.sources), "questions": len(inputs.questions)})
    return out


def build_context(
    vault: Any,
    repository: Repository,
    *,
    learning_object_id: str,
    hypotheses: Sequence[Mapping[str, Any]],
    router_decision: Mapping[str, Any],
    target_facets: Sequence[str],
    source_item_id: str | None,
    measurement_pattern: str | None = None,
    avoid_phrases: Sequence[str] = (),
) -> tuple[FollowupProbeContext, dict[str, str]]:
    """The prompt's context, and the reference -> hypothesis id map.

    Only what ``protection_view`` admits reaches it, a cause reproducing a reserved question
    stops it here (:func:`causes_match_reserved`), and any other line that quotes one is left
    out. The hypotheses carry their statement, scope and typed target: never a postdictive
    claim, and never the learner's answer.
    """

    from learnloop.content.authoring.practice_leakage import reserved_findings

    withheld = protection_view(vault, repository)
    if causes_match_reserved(vault, repository, [str(hypothesis["id"]) for hypothesis in hypotheses]):
        raise AuthoringRejected(CAUSE_MATCHES_RESERVED)
    reserved = reserved_view(vault, repository)
    learning_object = vault.learning_objects[learning_object_id]
    existing = sorted(
        item.prompt.strip()
        for item in vault.practice_items.values()
        if item.learning_object_id == learning_object_id and item.prompt and admissible_item(withheld, item)
        and not reserved_findings(item.prompt, reserved)
    )
    source = vault.practice_items.get(source_item_id) if source_item_id else None
    if source is not None and reserved_findings(source.prompt or "", reserved):
        source = None
    summary = learning_object.summary
    if summary and reserved_findings(str(summary), reserved):
        summary = ""
    from learnloop.db.evidence_cutoff import Cutoff
    from learnloop.diagnosis.claims import ClaimHead, claim_cards

    refs: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    # The rival causes are read as claim cards (evidence packets §4.2), each under its packet-local name; the
    # prompt shows what it showed before, never a postdictive claim or the learner's answer.
    with repository.connection() as connection:
        claims = claim_cards(connection, Cutoff.current(), [ClaimHead.from_stored(row) for row in hypotheses])
    for claim in claims:
        refs[claim.ref] = claim.id
        rows.append({
            "hypothesis_ref": claim.ref,
            "statement": str(claim.statement or ""),
            "cause_scope": str(claim.cause_class or ""),
            "target_ref": claim.head.target_ref,
        })
    return (
        FollowupProbeContext(
            learning_object_title=learning_object.title,
            learning_object_concept=learning_object.concept,
            learning_object_summary=summary,
            target_facets=[str(value) for value in target_facets],
            hypotheses=rows,
            router_decision=dict(router_decision),
            measurement_pattern=measurement_pattern,
            source_question_md=source.prompt if source is not None and admissible_item(withheld, source) else None,
            existing_prompts=existing,
            avoid_phrases=[str(value) for value in avoid_phrases],
        ),
        refs,
    )


def request_authored_probe(client: Any, context: FollowupProbeContext, *, rejection_reason: str | None = None,
                           retry_deadline: datetime | None = None, clock: Clock | None = None) -> FollowupProbeAuthored:
    prompt = followup_probe_prompt(context)
    if rejection_reason is not None:
        predicate = next(value for value in authoring_contract({}) if value.name == rejection_reason)
        prompt = correction_prompt(prompt, predicate)
    timeout_seconds = None
    if retry_deadline is not None:
        timeout_seconds = (retry_deadline - (clock or SystemClock()).now()).total_seconds()
        # Context building and queue delay consume the budget too; chat transports floor requests at one second.
        if timeout_seconds < 1.0:
            raise AuthoringRejected(str(rejection_reason))
    return execute_structured_operation(
        client,
        purpose=AUTHORING_PURPOSE,
        prompt=prompt,
        result_model=FollowupProbeAuthored,
        timeout_seconds=timeout_seconds,
    )


def _normalized(text: str) -> str:
    return re.sub(r"\W+", " ", str(text or "")).strip().casefold()


def check_structure(authored: FollowupProbeAuthored, refs: Mapping[str, str]) -> dict[str, tuple[str, ...]]:
    """The original ordered pipeline, including its interleaved terminal checks."""

    prompt = authored.prompt_md.strip()
    expected = authored.expected_answer_md.strip()
    if not prompt or not expected:
        raise AuthoringRejected("empty_question_or_key")
    if _normalized(prompt) == _normalized(expected):
        raise AuthoringRejected("prompt_equals_key")
    ids = [criterion.id.strip() for criterion in authored.criteria]
    if len(ids) < 2 or len(set(ids)) != len(ids) or any(not value for value in ids):
        raise AuthoringRejected("criteria_contract_invalid")
    if any(criterion.points <= 0 for criterion in authored.criteria):
        raise AuthoringRejected("criteria_contract_invalid")
    failing: dict[str, tuple[str, ...]] = {}
    known = set(ids)
    for prediction in authored.predictions:
        hypothesis_id = refs.get(prediction.hypothesis_ref.strip())
        if hypothesis_id is None:
            raise AuthoringRejected("prediction_names_unknown_hypothesis")
        wanted = tuple(sorted({value.strip() for value in prediction.fails_criteria}))
        if not wanted or not set(wanted) <= known:
            raise AuthoringRejected("prediction_not_over_the_criteria")
        failing[hypothesis_id] = wanted
    if set(failing) != set(refs.values()):
        raise AuthoringRejected("a_hypothesis_has_no_prediction")
    if len(set(failing.values())) != len(failing):
        raise AuthoringRejected("predictions_do_not_discriminate")
    declared = {entry.axis for entry in authored.intended_manipulations} | set(authored.incidental_changes)
    if not declared <= AUTHOR_AXES or set(authored.held_constant) & declared:
        raise AuthoringRejected("manipulation_contract_invalid")
    return failing


def authoring_contract(refs: Mapping[str, str]) -> tuple[Predicate[FollowupProbeAuthored], ...]:
    """Adapt only the pipeline's retryable failures; terminal failures still raise.

    Every predicate observes the first failure of the same ordered pipeline.
    Hoisting the six checks out of that pipeline would reorder terminal checks
    and the per-prediction reference/criteria checks.
    """

    def holds(answer: FollowupProbeAuthored, name: str) -> bool:
        try:
            check_structure(answer, refs)
        except AuthoringRejected as rejected:
            reason = str(rejected)
            if reason not in CONTRACT_REASK_REQUIREMENTS:
                raise
            return reason != name
        return True

    return contract_of(*(Predicate(name, lambda answer, name=name: holds(answer, name), requirement)
                         for name, requirement in CONTRACT_REASK_REQUIREMENTS.items()))


def check_output(
    vault: Any,
    repository: Repository,
    authored: FollowupProbeAuthored,
    *,
    refs: Mapping[str, str],
    learning_object_id: str,
) -> AuthoredProbe:
    """Check structure, then protection, before anything is written (§4.1)."""

    failing = check_structure(authored, refs)
    prompt = authored.prompt_md.strip()
    # A reserved question's echo is admission's to refuse (``admission.persist_item``), over
    # everything the learner would see, and it takes the practice lane. What's left here holds an
    # item from the learner for another reason.
    from learnloop.learner_protection import WITHHELD_EXAM, WITHHELD_RESERVED

    withheld = protection_view(vault, repository)
    shown = _normalized(prompt)
    for item in vault.practice_items.values():
        if admissible_item(withheld, item) or item.learning_object_id != learning_object_id:
            continue
        if withheld.reason(str(item.id)) in {WITHHELD_EXAM, WITHHELD_RESERVED}:
            continue
        if item.practice_mode == "diagnostic_probe":
            # Not exam material: the structural gate's duplicate rule covers it.
            continue
        other = _normalized(item.prompt)
        if other and (other in shown or shown in other):
            raise AuthoringRejected("repeats_protected_material")
    return AuthoredProbe(authored=authored, failing=failing, refs=dict(refs))


def resolve_author_client(vault: Any) -> Any | None:
    """The route's client, or None when it is not ready (nothing is spent)."""

    from learnloop.ai.routing import ready_client_for_task

    resolved = ready_client_for_task(vault.root, vault.config, AUTHOR_ROUTE)
    return resolved.client if resolved.ready else None


__all__ = [
    "AUTHORING_PURPOSE", "AUTHOR_AXES", "AUTHOR_ROUTE", "AuthoredProbe", "AuthoringRejected", "CAUSE_MATCHES_RESERVED",
    "CONTRACT_REASK_REQUIREMENTS",
    "QUESTION_MATCHES_RESERVED", "RESERVED_MATCHES", "admissible_item", "authoring_contract", "build_context", "causes_coverage",
    "causes_match_reserved", "check_output", "check_structure", "reserved_view", "protection_view", "request_authored_probe", "resolve_author_client",
]
