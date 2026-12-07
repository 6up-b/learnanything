"""A plan boundary's decision records (ADR-017; refactor strategy §3.6, case 1): what was chosen, what each model said.

Built by a pure function from what the boundary already holds (the decision, the chooser's record, what the router
saw), and written by the container in the block's own transaction (``engine._boundary``, ``engine._close``), after
the decision is made. So a record never changes what is served, and never waits on the write lock by itself: a router
path with a deadline has already decided when it writes.

* **plan_block**, one per boundary decision the container persists: ``chosen``, or ``fallback`` with the rule that
  made it (``chooser_error``, ``not_offered``, ``continue_current_at_boundary``, a malformed choice). It names the
  support with each option's probability and why it lost, the configured waits and how long the decision waited,
  the boundary key, the trace that started the prefetch, and the versions and seed. A chooser's exception adds its
  type and ``module:function:line``, never its message.
* **model_answer**, one per component of the decision (the Decider, the LLM, the numeric policy, the staged rule),
  a child of the plan_block: ``chosen`` when it answered in time (its answer entered the decision, or was logged as
  advice), ``timeout`` when it was still out at the decision, ``failed``, ``refused`` (the spend guard), ``excluded``
  (not set up), or ``discarded`` when a chooser's exception threw its answer away.

A late answer needs no write of its own: a plan_block's ``created_at`` is the wall time the answers were taken, and
``why`` lists the receipts of its traces that finished after it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, timezone
import math
import re
from typing import Any

from learnloop import provenance
from learnloop.db.evidence_cutoff import Cutoff
from learnloop.db.stores import packets
from learnloop.provenance import DecisionRecord, ref

PLAN_BLOCK = "plan_block"
MODEL_ANSWER = "model_answer"
#: The attribute a chooser's exception carries the router's view on (``router_runtime.note_failure``): the chooser's
#: own record dies with the exception, and the container's fallback record is the only place its models can go.
FAILURE_NOTE = "learnloop_router_seen"

#: A component's status (``router_runtime``) as a record's.
_STATUS = {"answered": "chosen", "timeout": "timeout", "failed": "failed", "invalid": "failed",
           "unreachable": "failed", "spend": "refused", "not_ready": "excluded"}
#: Who answered, as ``decided_by``: the AI route for a model, the policy otherwise.
_DECIDED_BY = {"llm": "router_llm", "decider": "router_decider", "numeric": "numeric_policy", "staged": "staged_rule"}
#: The exception class at the head of a component's error ("TimeoutError: ..."), never what follows it.
_ERROR_TYPE = re.compile(r"(?:^|: )([A-Z][A-Za-z0-9_]{0,79})(?::|$)")
_NOT_CODE = re.compile(r"[^A-Za-z0-9_.:/@+#=\-]")
#: The router's two models read the learner's evidence as it stands at the decision (spec §5.2, ``Cutoff.current()``
#: at the decision's commit version); a manifest names the preset and its serialization's hash.
_CURRENT_CUTOFF = {"preset": Cutoff.current().preset, "sha256": packets.sha256(Cutoff.current().to_json())}


def wall_now() -> str:
    """The wall clock in the receipts' format (``ai.execution``): a record's time is compared with theirs."""

    return datetime.now(timezone.utc).isoformat()


def _code(value: Any) -> str | None:
    return value if provenance.is_code(value) else None


def _number(value: Any) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(float(value)) else None


def _where(value: Any) -> str | None:
    # ``<lambda>`` or ``<listcomp>`` would fail the record's code check; the frame stays findable without the brackets.
    return _NOT_CODE.sub("_", value)[:160] if isinstance(value, str) and value else None


def _error_type(error: Any) -> str | None:
    match = _ERROR_TYPE.search(error) if isinstance(error, str) else None
    return match.group(1) if match else None


def _compact(values: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def _favoured(distribution: Mapping[str, Any]) -> str | None:
    numbers = {key: float(value) for key, value in distribution.items() if _number(value) is not None}
    if not numbers:
        return None
    top = max(numbers.values())
    leaders = [key for key, value in numbers.items() if value >= top - 1e-12]
    return leaders[0] if len(leaders) == 1 else None


#: Ids kept in a list fact; the rest are only counted.
IDS_KEPT = 10


def forced_entry(item_id: Any, *, origin: Any, workflow: Mapping[str, Any] | None) -> dict[str, Any]:
    """One forced item as a record names it: its id and origin, and its follow-up workflow, source attempt and state
    when a workflow holds it (a follow-up from a recorded need has none)."""

    workflow = workflow or {}
    return _compact({
        "ref": ref(item_id),
        "origin": _code(origin),
        "workflow": ref(workflow.get("id")),
        "source_attempt": ref(workflow.get("source_attempt_id")),
        "workflow_state": _code(workflow.get("state")),
        "workflow_decision": ref(workflow.get("decision_id")),
    })


def forced_facts(entries: Any) -> dict[str, Any]:
    """The forced items' ids, workflows and source attempts as lists (capped), and how many there were."""

    entries = [dict(entry) for entry in entries or ()]
    if not entries:
        return {}
    attempts = sorted({entry["source_attempt"] for entry in entries if entry.get("source_attempt")})
    return _compact({
        "forced_n": len(entries),
        "forced": [entry["ref"] for entry in entries[:IDS_KEPT] if entry.get("ref")] or None,
        "workflows": [entry["workflow"] for entry in entries[:IDS_KEPT] if entry.get("workflow")] or None,
        "source_attempts": attempts[:IDS_KEPT] or None,
        "forced_origin": next((entry["origin"] for entry in entries if entry.get("origin")), None),
    })


_forced = forced_facts


def _superseding(value: Any) -> dict[str, Any]:
    """IH2's contest: the open offer this decision replaces (its block and its decision)."""

    if not isinstance(value, Mapping):
        return {}
    return _compact({"superseding_offer_block": ref(value.get("block_id")),
                     "superseding_offer_decision": ref(value.get("decision_id"))})


def plan_block_records(decision: Any, *, block_id: str, detail_id: str | None, config: Any, stop: bool,
                       trace_id: str | None = None, parent_id: str | None = None,
                       trigger_attempt: str | None = None) -> list[DecisionRecord]:
    """A boundary decision's plan_block record, its components' model_answer records and any failed step's record,
    oldest first.

    ``decision`` is ``engine.Decision``; ``block_id`` the block (or a stop's receipt) it placed; ``detail_id`` the
    router's ``plan_block`` row, when one was logged. All records share one trace, the serving request's.
    ``parent_id``: the record that caused this boundary (an offer taken back for forced items, or the triggering
    attempt's record); ``trigger_attempt``: the newest attempt as of the decision, the one its boundary key names.
    ``decision.seen`` may add the forced items (``forced``), an offer this decision replaces (``superseding``), the
    steps that failed before it (``failures``) and the decision's own failed steps (``decision_failures``: its record's
    construction, the chooser's).
    """

    router = dict(decision.router_record or {})
    mixture = dict(router.get("mixture") or {})
    seen = dict(decision.seen or {})
    choice = decision.choice
    trace = trace_id or provenance.current_trace() or provenance.new_trace_id()
    decided_at = seen.get("decided_wall") or wall_now()
    crashed = decision.fallback_reason == "chooser_error"
    chosen = choice.candidate_id
    support = [str(option) for option in mixture.get("support") or ()]

    own = getattr(choice, "decision_record", None)
    if own is not None and not decision.fallback and own.chosen_ref == ref(chosen):
        # The decision's core built its own part of the record (the support's alternatives, the draw's facts and the
        # versions), so a branch the core gains is recorded without this module learning it. A fallback replaced
        # the core's choice, so its record is not this decision's then.
        part, taken = own, {chosen, *support}
    else:
        part, taken = _derived_part(decision, router, mixture, seen, config=config, chosen=chosen, support=support,
                                    crashed=crashed)

    alternatives = list(part.alternatives)
    feasible_ids = [candidate.candidate_id for candidate in decision.feasible]
    for option in feasible_ids:
        if option not in taken:
            alternatives.append({"ref": ref(option), "lost_by": "outside_support" if support else "not_chosen"})
            taken.add(option)
    for candidate in decision.candidates:
        if candidate.candidate_id not in taken:
            alternatives.append({"ref": ref(candidate.candidate_id), "lost_by": "infeasible"})
            taken.add(candidate.candidate_id)

    timeouts = {"timeout_s": _number(config.router.timeout_seconds),
                "prefetch_timeout_s": _number(config.router.prefetch_timeout_seconds)}
    waited_ms = _number(mixture.get("waited_ms")) if "waited_ms" in mixture else _number(seen.get("waited_ms"))
    block = replace(
        part,
        subject_kind="block",
        subject_id=block_id,
        alternatives=tuple(alternatives),
        facts=_compact({
            **part.facts,
            "stop": bool(stop),
            "stop_offered": bool(decision.stop_offered),
            "feasible_n": len(feasible_ids),
            "candidates_n": len(decision.candidates),
            **timeouts,
            "waited_ms": waited_ms,
            "may_defer": seen.get("may_defer"),
            "prefetch_trace": _code(seen.get("prefetch_trace")),
            "card_error": _code(router.get("card_error")),
            "trigger_attempt": ref(trigger_attempt),
            **_forced(seen.get("forced") or ()),
            **_superseding(seen.get("superseding")),
        }),
        detail_table="router_decisions" if detail_id else None,
        detail_id=detail_id,
        error_type=_code(seen.get("error_type")) if crashed else None,
        error_where=_where(seen.get("error_where")) if crashed else None,
        parent_id=parent_id,
        trace_id=trace,
        id=provenance.new_record_id(),
        created_at=decided_at,
    )
    records = [block]
    records += component_records(block, router, mixture, timeouts=timeouts, waited_ms=waited_ms, crashed=crashed,
                                 models=seen.get("models"))
    # Refactor B3: the boundary's steps that failed before its decision (the day's check, the lesson offer's builder),
    # then the decision's own (its record's construction), as its children.
    for failure in (*(seen.get("failures") or ()), *(seen.get("decision_failures") or ())):
        records.append(replace(failure, parent_id=block.id, trace_id=block.trace_id, subject_kind=block.subject_kind,
                               subject_id=block.subject_id, created_at=block.created_at, id=failure.id or provenance.new_record_id()))
    return records


def _derived_part(decision: Any, router: Mapping[str, Any], mixture: Mapping[str, Any], seen: Mapping[str, Any], *,
                  config: Any, chosen: str, support: list[str], crashed: bool) -> tuple[DecisionRecord, set[str]]:
    """The decision's own part of its record, read off the chooser's record dict, for a chooser with no core that
    returns one (staged, the R2 mixture) and for every fallback; with the refs it names, which the container's
    alternatives then skip."""

    choice = decision.choice
    pi = dict(mixture.get("pi") or {})
    fallback_from = decision.fallback_from if decision.fallback and not crashed else None
    alternatives: list[dict[str, Any]] = []
    if fallback_from is not None and fallback_from != chosen:
        alternatives.append({"ref": ref(fallback_from), "lost_by": _code(decision.fallback_reason)})
    taken = {chosen, *(item["ref"] for item in alternatives)}
    for option in support:
        if option not in taken:
            alternatives.append(_compact({"ref": ref(option), "p": _number(pi.get(option)), "lost_by": "not_drawn"}))
            taken.add(option)
    model_ids = dict(router.get("model_ids") or {})
    part = DecisionRecord(
        kind=PLAN_BLOCK,
        status="fallback" if decision.fallback else "chosen",
        chosen_ref=ref(chosen),
        decided_by="lane_quota" if decision.fallback else _code(router.get("decided_by") or choice.chosen_by),
        rule=_code(decision.fallback_reason) if decision.fallback else _code(router.get("why_code")),
        alternatives=tuple(alternatives),
        facts=_compact({
            "propensity": _number(choice.propensity),
            "boundary_key": _code(mixture.get("boundary_key") or seen.get("boundary_key")),
            "chooser_decided_by": _code(router.get("decided_by")) if decision.fallback else None,
            "drawn_component": _code(mixture.get("drawn_component") or router.get("drawn_component")),
            "mix_fallback": _code(router.get("fallback")),
            "option_count": _number(router.get("option_count")),
        }),
        versions=_compact({
            "algorithm_version": _code(getattr(config.algorithms, "algorithm_version", None)),
            "policy": _code(router.get("policy")),
            "design": _code(router.get("design")),
            "seed": _code(router.get("seed")),
            "why_version": _code(router.get("why_version")),
            "question_set_version": _code(router.get("question_set_version")),
            "llm_schema_version": _code(model_ids.get("llm_schema_version")),
        }),
    )
    return part, taken


def component_records(block: DecisionRecord, router: Mapping[str, Any], mixture: Mapping[str, Any], *,
                      timeouts: Mapping[str, Any], waited_ms: Any, crashed: bool,
                      models: Mapping[str, Any] | None = None) -> list[DecisionRecord]:
    """One ``model_answer`` per component of ``block``'s decision (the Decider, the LLM, the numeric policy, the staged
    rule), from the router's record of it: a plan block's (B2) or a follow-up's ``plan_interrupt`` (B3)."""

    records: list[DecisionRecord] = []
    models = mixture.get("models") or router.get("models") or models or {}
    distributions = dict(router.get("model_distributions") or {})
    # A component that failed or timed out reports no model of its own; the route as the decision logged it does.
    route_models = dict(router.get("model_ids") or {})
    drawn = mixture.get("drawn_component") or router.get("drawn_component")
    for name, summary in sorted(models.items()):
        summary = dict(summary or {})
        raw = str(summary.get("status") or "")
        status = "discarded" if crashed and raw == "answered" else _STATUS.get(raw, "failed")
        distribution = dict(distributions.get(name) or {})
        favoured = mixture.get("numeric_choice") if name == "numeric" else _favoured(distribution)
        model, provider = _code(summary.get("model")), _code(summary.get("provider"))
        model_basis = "answer" if model else None
        if model is None and _code(route_models.get(name)):
            model, model_basis = _code(route_models.get(name)), "route_at_decision"
        asked = name in {"llm", "decider"}
        answer = _answer(
            name, status=status, raw=raw, chosen_ref=favoured, block=block, distribution=distribution,
            facts={"latency_ms": _number(summary.get("latency_ms")), "cost_usd": _number(summary.get("cost_usd")),
                   "subscription": summary.get("subscription") if isinstance(summary.get("subscription"), bool)
                   else None, "drew": drawn == name if drawn else None, **timeouts, "waited_ms": waited_ms,
                   "reason": _code(summary.get("error")) if raw == "not_ready" else None,
                   "discarded_by": "chooser_error" if status == "discarded" else None,
                   "model_basis": (model_basis or "not_stored") if asked else None,
                   "provider_basis": ("answer" if provider else "not_stored") if asked else None},
            versions={"model": model, "provider": provider},
            error_type=_error_type(summary.get("error")) if status in {"failed", "timeout"} else None,
        )
        packet = packets.router_packet(name, answer=answer, router=router, cutoff=_CURRENT_CUTOFF) if asked else None
        stages = (packet.facts.get("stages") or {}) if packet is not None else {}
        if packet is not None and (stages.get("offered") or stages.get("sent")):
            # What this model was shown (evidence packets EP2), under the answer it fed. Only a call with a packet
            # takes its record id early, so every other record's id is drawn as before.
            answer = replace(answer, id=provenance.new_record_id())
            records += [answer, replace(packet, parent_id=answer.id)]
        else:
            records.append(answer)
    if mixture.get("staged_ref") is not None:
        records.append(_answer(
            "staged", status="chosen", raw="answered", chosen_ref=mixture.get("staged_ref"), block=block,
            distribution={}, facts={"drew": drawn == "staged" if drawn else None}, versions={}, error_type=None,
        ))
    return records


def _answer(name: str, *, status: str, raw: str, chosen_ref: Any, block: DecisionRecord,
            distribution: Mapping[str, Any], facts: Mapping[str, Any], versions: Mapping[str, Any],
            error_type: str | None) -> DecisionRecord:
    return DecisionRecord(
        kind=MODEL_ANSWER,
        status=status,
        subject_kind=block.subject_kind,
        subject_id=block.subject_id,
        chosen_ref=ref(chosen_ref),
        decided_by=_DECIDED_BY.get(name, _code(name)),
        rule=_code(raw) or "unknown",
        alternatives=tuple(_compact({"ref": ref(option), "p": _number(p)}) for option, p in distribution.items()),
        facts=_compact({"component": _code(name), **facts}),
        versions=_compact(versions),
        detail_table=block.detail_table,
        detail_id=block.detail_id,
        error_type=error_type,
        parent_id=block.id,
        trace_id=block.trace_id,
        created_at=block.created_at,
    )


__all__ = ["FAILURE_NOTE", "IDS_KEPT", "MODEL_ANSWER", "PLAN_BLOCK", "component_records", "forced_entry",
           "forced_facts", "plan_block_records", "ref", "wall_now"]
