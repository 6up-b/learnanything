"""Paid LLM calls for the practice index, admitted one by one under spend caps.

Two billing modes (Slice A §5 rule 6):

* **subscription** (Codex: ``codex_sdk`` and the Codex HTTP adapter; and the
  ``chatgpt_plan`` provider) runs on the owner's ChatGPT subscription. It has no marginal dollar cost and its
  app-server turns expose no physical-request bound, so no token or dollar cap
  applies. Tokens and cost are still estimated, from reported usage when the
  turn reports it and from the input + output estimate otherwise, and are
  labelled ``estimated_only``. Call, candidate, pair and retry caps still apply,
  so a runaway loop stops.
* **metered** (OpenRouter, OpenAI-compatible keys, anything else) keeps every
  cap. An unknown price fails closed unless the owner supplies one. Each
  admitted attempt runs under ``single_request()``: exactly one physical
  request, with no hidden transport retry and no hidden JSON repair. A retry or
  repair is a new attempt, admitted and charged on its own under the retry
  cap. A metered transport that cannot bound its physical requests is refused
  before any request, and a second physical request inside one admitted
  attempt is stopped before it is sent. Reported usage reconciles upward and
  never refunds.

Every attempt is admitted by ``SpendBudget.request`` before it is sent, and its
receipts carry the caps plus a ``practice_index`` block naming the task,
billing, cost basis, prompt version and input hash.

A validated answer is checkpointed (``model_work_checkpoints``) under its full
request identity before the caller writes it anywhere, so a crash or a failed
write after a paid response never pays for it again: the rerun recovers the
answer and materializes it idempotently.

The completed receipt commits before that checkpoint, so a crash or a failed
checkpoint write between the two leaves the paid answer only on its receipt.
Each root receipt therefore names its request key (and the caller's context)
in its ``practice_index`` block, written before the request is sent. Before
paying, a call with no checkpoint looks for a completed receipt with the same
request identity (request key, prompt hash, schema hash and output budget)
whose answer still validates; it recovers that answer and checkpoints it.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import closing, nullcontext
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import sqlite3
import time
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from learnloop.ai.errors import AIInterrupted, AIInvalidOutput, AIOutputTruncated, AIProviderUnavailable, AITurnTimeout
from learnloop.ai.execution import (
    content_key,
    generation_limit,
    observe_model_calls,
    requested_reasoning_effort,
    single_request,
)
from learnloop.ai.output_budget import (
    TRUNCATION_RETRY_FACTOR,
    TruncationRetry,
    output_budget,
    output_ceiling,
    reasoning_effort,
)
from learnloop.ai import plan_fallback
from learnloop.ai.routing import (
    MANUAL_PROVIDER,
    AIProviderSelection,
    AITask,
    fallback_provider_for,
    is_plan_profile,
    provider_for_task,
    ready_client_for_task,
    runtime_for_provider,
)
from learnloop.ai.spend import SpendBudget, SpendEstimate, SpendLimitExceeded
from learnloop.ai.structured_contracts import (
    Attempt, Contract, RecoveryAllowance, RecoveryState, checked_structured_call, recover_from_receipts,
)
from learnloop.ai.transport import (
    BOUNDED_STRUCTURED_COMPLETION,
    STRUCTURED_COMPLETION,
    execute_structured_operation,
)
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.db.stores.practice_index import completed_root_receipts
from learnloop.practice_index import paid_contracts
from learnloop.vault.models import LoadedVault
from learnloop.vault.paths import VaultPaths
from learnloop.vault.repository import vault_repository


Billing = Literal["subscription", "metered"]
SUBSCRIPTION_PROFILE_TYPES = frozenset({"codex_sdk", "http", "http_adapter", "chatgpt_plan"})
#: Framing allowance for system prompts and transport envelopes, in tokens.
FRAMING_TOKENS = 512
#: Physical requests per admitted metered attempt (``single_request()``).
METERED_REQUESTS_PER_CALL = 1


class UnboundedTransport(AIProviderUnavailable):
    """A metered transport that cannot bound its physical requests."""


def transport_problem(route: PaidRoute, client: Any) -> str | None:
    """Why ``client`` cannot run this route's paid calls, or None.

    A metered route needs ``BOUNDED_STRUCTURED_COMPLETION``: one physical
    request per admitted attempt. Codex (subscription) is exempt by the owner's
    decision (Slice A §5 rule 6).
    """
    name = getattr(client, "provider_name", None) or route.provider or "the provider"
    if not client.supports(STRUCTURED_COMPLETION):
        return f"{name} cannot run structured completions"
    if route.billing == "metered" and not client.supports(BOUNDED_STRUCTURED_COMPLETION):
        return (f"{name} cannot bound physical requests; a metered route needs one request per "
                "admitted call (openai_chat or openrouter), or route the role to Codex.")
    return None


def billing_for(profile_type: str | None) -> Billing:
    return "subscription" if (profile_type or "").strip().lower() in SUBSCRIPTION_PROFILE_TYPES else "metered"


@dataclass(frozen=True)
class PaidRoute:
    """The planned route of one paid role; resolved without any network call."""

    task: AITask
    provider: str | None
    profile_type: str | None
    model: str | None
    billing: Billing
    #: The route's output budget (``learnloop.ai.output_budget``): every call
    #: on it asks for and reserves this many output tokens.
    output_tokens: int = output_budget(None)
    #: The route's requested reasoning effort (``ai.route_reasoning_effort``).
    reasoning_effort: str | None = None

    @property
    def available(self) -> bool:
        return self.provider not in (None, "", MANUAL_PROVIDER)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def plan_route(vault: LoadedVault, task: AITask, client: Any | None = None) -> PaidRoute:
    """The route a paid role will use: an injected client, or ai.routing.<task>."""
    providers = vault.config.ai.providers
    effort = reasoning_effort(vault.config, task)
    if client is not None:
        provider = getattr(client, "provider_name", None) or "injected"
        profile = providers.get(provider)
        profile_type = getattr(client, "provider_type", None) or (profile.type if profile else None)
        model = getattr(client, "model", None) or (getattr(profile, "model", None) if profile else None)
        return PaidRoute(task, provider, profile_type, model, billing_for(profile_type),
                         output_budget(vault.config, task, provider=provider), effort)
    selection = provider_for_task(vault.config, task)
    provider = _granted_provider(vault, task, selection) or selection.provider_name or None
    if provider in (None, MANUAL_PROVIDER):
        return PaidRoute(task, None, None, None, "metered", output_budget(vault.config, task), effort)
    profile = providers.get(provider)
    profile_type = profile.type if profile is not None else None
    model = getattr(profile, "model", None) if profile is not None else None
    return PaidRoute(task, provider, profile_type, model, billing_for(profile_type),
                     output_budget(vault.config, task, provider=provider), effort)


def _routed_plan(vault: LoadedVault, task: AITask, selection: AIProviderSelection) -> bool:
    """Whether ``selection`` is a routed (not pinned) ChatGPT-plan route."""
    return (not (selection.explicit or selection.from_env)
            and is_plan_profile(vault.config, selection.provider_name))


def _granted_provider(vault: LoadedVault, task: AITask, selection: AIProviderSelection) -> str | None:
    """The OpenRouter profile when the learner chose it for ``task`` and the plan cannot serve, else None.

    Plan-first transport T1, landing onto main: a paid role plans its route
    here, so the route names the profile that serves and its billing is that
    profile's (a granted OpenRouter call is metered, held to every cap; never
    "subscription"). Mirrors routing's ``_plan_unavailable``: a routed plan
    route only (a pinned selection is never replaced), a configured offer, no
    blocker (the feature's price is set), a grant (only in the learner's
    request or a job carrying their grant: ``plan_fallback.is_granted``; none
    inside a readiness probe), no ``manual`` fallback, and a plan that is not
    ready (a ready plan always serves first).
    The plan's readiness reads local files only, so planning stays offline.
    """
    if not _routed_plan(vault, task, selection):
        return None
    if fallback_provider_for(vault.config, selection) == MANUAL_PROVIDER:
        # ``ai.fallback_provider = "manual"``: routing answers manual before any
        # grant (``ready_client_for_task``), so the paid path does too.
        return None
    offered = plan_fallback.offer_profile(vault.config)
    if offered is None or plan_fallback.offer_blocker(vault.config, task) is not None:
        return None
    if not plan_fallback.is_granted(task, vault.root):
        return None
    if runtime_for_provider(vault.root, vault.config, selection.provider_name, task=task).ready:
        return None
    return offered


def resolve_client(vault: LoadedVault, route: PaidRoute) -> tuple[Any | None, str | None]:
    """Build the planned route's client, pinned: no silent fallback to another model.

    A routed ChatGPT-plan route resolves through routing's unpinned path
    (T1, landing onto main), so an unavailable plan reports "unavailable"
    and asks about OpenRouter like every other route, and a ready one notes
    its route for a mid-call availability failure. Whatever that path picks
    must be the planned profile: a grant planned onto OpenRouter arrives
    here as that profile (pinned), and anything else (a grant given after
    planning, a configured fallback) is refused rather than served under the
    planned route's billing.
    """
    if not route.available:
        return None, f"No provider is routed for {route.task}; set ai.routing.{route.task} or ai.active_provider."
    selection = provider_for_task(vault.config, route.task)
    if selection.provider_name == route.provider and _routed_plan(vault, route.task, selection):
        resolved = ready_client_for_task(vault.root, vault.config, route.task)
        if resolved.ready and resolved.provider_name != route.provider:
            return None, (f"{route.task} was planned on {route.provider} but would be served by "
                          f"{resolved.provider_name}; try again.")
    else:
        if (route.provider != selection.provider_name and _routed_plan(vault, route.task, selection)
                and _granted_provider(vault, route.task, selection) != route.provider):
            # Planned onto OpenRouter under a grant that has since ended (or a
            # plan that is ready again): never served on the old plan.
            return None, f"{route.task} was planned on {route.provider}, which no longer serves it; try again."
        resolved = ready_client_for_task(vault.root, vault.config, route.task, explicit=route.provider)
    if not resolved.ready or resolved.client is None:
        return None, resolved.runtime.message or f"{route.provider} is not ready"
    problem = transport_problem(route, resolved.client)
    if problem is not None:
        return None, problem
    return resolved.client, None


def planning_repository(paths: VaultPaths, *, dry_run: bool) -> Repository:
    """The repository a paid batch command plans with.

    A dry run attaches read-only and never migrates, so planning an older
    database changes neither its schema nor its journal mode; tables it does
    not have yet read as empty. A real run opens the vault as usual
    (``vault_repository``: through the coordinator when an upgrade is due).
    """
    if not dry_run:
        return vault_repository(paths)
    sqlite_path = paths.sqlite_path
    if not Path(sqlite_path).exists():
        raise ValueError(f"No database at {sqlite_path}; open the vault once before planning.")
    return Repository.attach(sqlite_path, read_only=True)


def estimated_call_tokens(prompt: str, result_model: type[BaseModel], output_tokens: int) -> int:
    """UTF-8 bytes upper-bound ordinary tokenizer input; output is bounded."""
    schema = json.dumps(result_model.model_json_schema(), sort_keys=True)
    return len(prompt.encode("utf-8")) + len(schema.encode("utf-8")) + FRAMING_TOKENS + output_tokens


@dataclass
class UsageTotals:
    calls: int = 0
    receipts: int = 0
    reported_input_tokens: int = 0
    reported_output_tokens: int = 0
    reported_cost_usd: float = 0.0
    estimated_only_tokens: int = 0
    estimated_only_usd: float | None = 0.0
    #: Every attempt's reported tokens, or its estimate when it reported none,
    #: whatever the billing (``estimated_only_tokens`` on a subscription). A
    #: metered run's token estimate (Codex re-review F6 on RW4e): the budget
    #: charges ``max(estimate, reported)``, never this.
    usage_tokens: int = 0
    #: Answers recovered (from a checkpoint or a receipt) instead of being paid for again.
    recovered: int = 0
    #: Of those, answers whose checkpoint never committed: recovered from the receipt.
    recovered_from_receipts: int = 0
    resolved_models: set[str] = field(default_factory=set)
    #: Truncated attempts (``finish_reason = length``), each logged as an event
    #: and retried once at double the budget (``learnloop.ai.output_budget``).
    truncations: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        values = asdict(self)
        values["resolved_models"] = sorted(self.resolved_models)
        return values


_MISSING = object()
CHECKPOINT_PREFIX = "practice_index:"


def checkpoint_key(route: PaidRoute, *, purpose: str, prompt: str,
                   result_model: type[BaseModel], output_tokens: int) -> str:
    """A paid answer's request identity: purpose, prompt, schema, output budget,
    provider and model (the identity its destination rows are keyed by)."""
    identity: dict[str, Any] = {
        "purpose": purpose, "prompt": prompt, "schema": result_model.model_json_schema(),
        "output_tokens": output_tokens, "provider": route.provider, "model": route.model,
    }
    if route.reasoning_effort:
        # A requested effort changes what the model produces; unset keeps the
        # keys of every answer checkpointed before efforts existed.
        identity["reasoning_effort"] = route.reasoning_effort
    return CHECKPOINT_PREFIX + content_key(identity)


_UNUSABLE = (KeyError, TypeError, ValueError, ValidationError, AIInvalidOutput)


def receipt_answer(
    connection: sqlite3.Connection, route: PaidRoute, *, purpose: str, prompt: str,
    result_model: type[BaseModel], output_tokens: int,
    validate: Callable[[Any], Any] | None = None,
    contract: Contract | None = None,
) -> tuple[Any, BaseModel, dict[str, Any]] | None:
    """A paid answer left only on its completed receipt, or None.

    The receipt must carry the same request identity: the request key it
    declared before the request was sent, the prompt hash, the schema hash and
    the output budget. Its answer must parse and pass ``validate``; a receipt
    whose answer fails (an attempt that was retried) is skipped. Newest first.
    Returns ``(value, answer, receipt)``.
    """
    key = checkpoint_key(route, purpose=purpose, prompt=prompt, result_model=result_model,
                         output_tokens=output_tokens)
    schema_hash = content_key(result_model.model_json_schema())
    receipts = completed_root_receipts(connection, purpose=purpose,
                                       prompt_hash=content_key(prompt) if contract is None else None)
    # A truncation retry ran the same request with a larger budget: double,
    # or less when the transport's ceiling held it.
    for receipt in receipts:
        budget = receipt["output_budget_tokens"]
        if (receipt["declared"].get("request_key") != key or receipt["schema_hash"] != schema_hash
                or not isinstance(budget, int)
                or not output_tokens <= budget <= output_tokens * TRUNCATION_RETRY_FACTOR):
            continue
        try:
            if contract is not None and recover_from_receipts(
                [receipt], first_prompt=prompt, request_key=key, contract=contract,
                read=result_model.model_validate_json,
            ) is None:
                continue
            answer = result_model.model_validate_json(receipt["output_text"])
            value = validate(answer) if validate is not None else answer
        except _UNUSABLE:
            continue
        return value, answer, receipt
    return None


def receipt_answers(connection: sqlite3.Connection, *, purpose: str) -> list[dict[str, Any]]:
    """Every completed root receipt of one paid role that declared a request key
    (newest first): for roles whose rerun cannot rebuild the request, such as
    query-writer batches, which a rerun plans differently."""
    return [receipt for receipt in completed_root_receipts(connection, purpose=purpose)
            if str(receipt["declared"].get("request_key") or "").startswith(CHECKPOINT_PREFIX)]


class PaidCalls:
    """Serial paid calls for one command, under one ``SpendBudget``."""

    def __init__(self, *, route: PaidRoute, budget: SpendBudget,
                 price_per_million: float | None, repository: Repository | None,
                 owner_kind: str, owner_id: str,
                 admit: Callable[[SpendEstimate], None] | None = None):
        self.route = route
        self.budget = budget
        #: A caller's own admission of each attempt (a benchmark's shared caps
        #: across billing classes): called with the attempt's estimate before
        #: ``budget`` charges it; raises ``SpendLimitExceeded`` to refuse.
        self.admit = admit
        self.price = price_per_million
        self.repository = repository
        self.owner_kind = owner_kind
        self.owner_id = owner_id
        self.totals = UsageTotals(estimated_only_usd=0.0 if price_per_million is not None else None)
        self.last_resolved_model: str | None = None

    @property
    def subscription(self) -> bool:
        return self.route.billing == "subscription"

    def estimate(self, tokens: int, *, candidates: int = 0, pairs: int = 0,
                 calls: int = 1, retries: int = 0) -> SpendEstimate:
        """What the budget is charged before sending ``calls`` calls of ``tokens`` total."""
        if self.subscription:
            return SpendEstimate(candidates=candidates, pairs=pairs, retries=retries,
                                 calls=calls, total_tokens=0, estimated_usd=0.0)
        worst = tokens * METERED_REQUESTS_PER_CALL
        usd = worst * self.price / 1_000_000 if self.price is not None else (None if calls else 0.0)
        return SpendEstimate(candidates=candidates, pairs=pairs, retries=retries,
                             calls=calls, total_tokens=worst, estimated_usd=usd)

    def plan(self, token_counts: list[int], *, candidates: int = 0,
             pairs: int = 0) -> dict[str, Any]:
        """The dry-run view of a whole plan: the budget charge and the estimate."""
        tokens = sum(token_counts)
        estimate = self.estimate(tokens, candidates=candidates, pairs=pairs,
                                 calls=len(token_counts))
        return {
            "billing": self.route.billing,
            "cost_basis": "estimated_only" if self.subscription else "metered_estimate",
            "calls": len(token_counts),
            "estimated_tokens": tokens if self.subscription else estimate.total_tokens,
            "estimated_usd": (
                (tokens * self.price / 1_000_000 if self.price is not None else None)
                if self.subscription else estimate.estimated_usd
            ),
            "marginal_usd": 0.0 if self.subscription else estimate.estimated_usd,
            "budget_charge": asdict(estimate),
        }

    def report(self) -> dict[str, Any]:
        return {
            "route": self.route.as_dict(),
            "billing": self.route.billing,
            "cost_basis": "estimated_only" if self.subscription else "metered_estimate",
            "price_per_million": self.price,
            "charged": asdict(self.budget.used),
            "usage": self.totals.as_dict(),
        }

    def checkpoint_key(self, *, purpose: str, prompt: str, result_model: type[BaseModel],
                       output_tokens: int) -> str:
        """The full request identity a paid answer is checkpointed under."""
        return checkpoint_key(self.route, purpose=purpose, prompt=prompt,
                              result_model=result_model, output_tokens=output_tokens)

    def call(self, client: Any, *, purpose: str, prompt: str,
             result_model: type[BaseModel], output_tokens: int,
             metadata: Mapping[str, Any], candidates: int = 0, pairs: int = 0,
             validate: Callable[[Any], Any] | None = None,
             contract: Contract | None = None,
             retry_failures: bool = True,
             incomplete: str = "fail",
             readmit: Callable[[], None] | None = None,
             owed: str | None = None,
             context: Mapping[str, Any] | None = None,
             deadline: float | None = None,
             request_timeout_seconds: float | None = None,
             images: tuple[tuple[str, bytes], ...] = (),
             isolated: bool = False) -> Any:
        """One logical call, retried on provider failure within the retry cap.

        ``isolated`` sends it as an isolated turn (only its prompt: no files,
        tools, workspace or vault; a transport that cannot isolate refuses it
        before any request, ``execute_structured_operation``).

        ``validate`` may raise ``AIInvalidOutput`` for a semantically unusable
        answer; it is then retried like a provider failure. A validated answer
        is checkpointed (with ``context``) before it is returned, and an
        existing checkpoint for the same request is returned without a request.

        ``contract`` opts into one shared correction inside the same caps. Its
        check runs inside the operation receipt and on every reusable answer;
        exhaustion exits this method without entering the provider retry loop.

        ``retry_failures=False`` retains a caller's terminal provider-failure
        policy when its former semantic retry is moved into this method.

        Only a fresh answer is checked against ``contract``: a saved one (a
        checkpoint, else a completed receipt) is reused through ``validate``
        alone, as before the contract, and never paid for again.

        ``incomplete="default"`` is for a caller whose own handling takes an
        incomplete answer (the reading and deliverable paths default it, the
        retrieval questions filter it): once the correction is spent, or was
        not sent for want of a slot or time, the last answer is returned to
        that handling instead of failing, as before contracts. Both requests
        keep their receipts.

        ``readmit`` reads the protection of the prompt's material again
        before a correction is sent and raises the caller's own refusal when
        it changed (``RecoveryAllowance.readmit``).

        ``owed`` names the predicate a saved first answer already failed (the
        caller read it with :meth:`saved_answer`): nothing is reused and the
        correction is sent at once, in place of the first request.

        ``deadline`` (a ``time.monotonic()`` value) time-boxes a live caller:
        each attempt's request carries the remaining time as its timeout (every
        transport enforces ``StructuredRequest.timeout_seconds``), and no attempt
        starts once it has passed (``AITurnTimeout``, never a retry).

        ``request_timeout_seconds`` bounds each attempt's request on its own
        (with ``deadline``, the smaller bound). A caller that must know when
        its request is over (reader RW6b part 2, final verify F3: a claim's
        lease that outlives its request) passes the route's configured
        timeout here instead of trusting the transport's default.

        ``images`` (reader RW5a) go with the prompt to a transport that
        declares ``image_input`` (refused before sending otherwise). The
        request identity is the prompt's, so a caller with images names their
        digests in the prompt: a checkpoint never answers another image.
        """
        key = self.checkpoint_key(purpose=purpose, prompt=prompt, result_model=result_model,
                                  output_tokens=output_tokens)
        defaults = contract is not None and incomplete == "default"
        recovered: Any = _MISSING
        if owed is None:
            recovered = self._reuse(key, purpose=purpose, prompt=prompt, result_model=result_model,
                                    output_tokens=output_tokens, validate=validate, context=context,
                                    contract=contract)
        if recovered is not _MISSING:
            return recovered
        problem = transport_problem(self.route, client)
        if problem is not None:
            raise UnboundedTransport(problem)
        truncation = TruncationRetry(output_tokens, role=purpose, provider=self.route.provider,
                                     model=self.route.model, owner_kind=self.owner_kind,
                                     owner_id=self.owner_id, ceiling=output_ceiling(client))
        return self._send_new(client, key=key, purpose=purpose, prompt=prompt, result_model=result_model,
                              truncation=truncation, metadata=metadata, candidates=candidates, pairs=pairs,
                              validate=validate, contract=contract, retry_failures=retry_failures,
                              defaults=defaults, readmit=readmit, owed=owed, context=context,
                              deadline=deadline, request_timeout_seconds=request_timeout_seconds,
                              images=images, isolated=isolated)

    def _reuse(self, key: str, *, purpose: str, prompt: str, result_model: type[BaseModel], output_tokens: int,
               validate: Callable[[Any], Any] | None, context: Mapping[str, Any] | None,
               contract: Contract | None) -> Any:
        # A saved answer (a checkpoint, else a completed receipt) goes through the caller's own ``validate`` only, as
        # before its contract: a predicate never turns an answer already paid for into a new request.
        recovered = self._recover(key, result_model, validate)
        if recovered is _MISSING and contract is not None:
            # A correction's receipt is found only through the contract that names its predicate.
            recovered = self._recover_receipt(key, purpose=purpose, prompt=prompt,
                                              result_model=result_model,
                                              output_tokens=output_tokens, validate=validate,
                                              context=context, contract=contract)
        if recovered is _MISSING:
            recovered = self._recover_receipt(key, purpose=purpose, prompt=prompt,
                                              result_model=result_model,
                                              output_tokens=output_tokens, validate=validate,
                                              context=context, contract=None)
        return recovered

    def saved_answer(self, *, purpose: str, prompt: str, result_model: type[BaseModel],
                     output_tokens: int) -> BaseModel | None:
        """The answer this request was already paid for (its checkpoint, else its completed receipt), read only: no
        validation, nothing discarded or written. For a caller whose own handling of a saved answer decides what is
        sent next (the figure prefetch judges' first and legacy second prompts)."""
        if self.repository is None:
            return None
        key = self.checkpoint_key(purpose=purpose, prompt=prompt, result_model=result_model,
                                  output_tokens=output_tokens)
        saved = self.repository.model_checkpoint(key)
        if saved is not None:
            try:
                return result_model.model_validate(saved["result"]["answer"])
            except (KeyError, TypeError, ValidationError):
                pass
        with closing(connect(self.repository.sqlite_path, read_only=True)) as connection:
            found = receipt_answer(connection, self.route, purpose=purpose, prompt=prompt,
                                   result_model=result_model, output_tokens=output_tokens)
        return None if found is None else found[1]

    def _send_new(self, client: Any, *, key: str, purpose: str, prompt: str, result_model: type[BaseModel],
                  truncation: TruncationRetry, metadata: Mapping[str, Any], candidates: int, pairs: int,
                  validate: Callable[[Any], Any] | None, contract: Contract | None, retry_failures: bool,
                  defaults: bool, readmit: Callable[[], None] | None, owed: str | None,
                  context: Mapping[str, Any] | None, deadline: float | None,
                  request_timeout_seconds: float | None, images: tuple[tuple[str, bytes], ...],
                  isolated: bool) -> Any:
        attempt = 0
        value: Any = None
        sending = False
        contract_deadline = deadline
        if contract is not None and contract_deadline is None:
            configured = getattr(getattr(client, "profile", None), "timeout_seconds", None)
            timeout = request_timeout_seconds if request_timeout_seconds is not None else configured
            if timeout is not None:
                contract_deadline = time.monotonic() + timeout

        def remaining():
            return None if contract_deadline is None else contract_deadline - time.monotonic()

        def send(sent: Attempt, check):
            nonlocal attempt, value, sending
            if sent.ordinal:
                attempt += 1
            while True:
                tokens = estimated_call_tokens(sent.prompt, result_model, truncation.budget)
                timeout_seconds = request_timeout_seconds
                if sent.ordinal and sent.timeout_seconds is not None:
                    timeout_seconds = (sent.timeout_seconds if timeout_seconds is None
                                       else min(timeout_seconds, sent.timeout_seconds))
                at = contract_deadline if contract is not None and (attempt or sent.ordinal) else deadline
                if at is not None:
                    seconds_left = at - time.monotonic()
                    if seconds_left <= 0:
                        raise AITurnTimeout(f"{purpose}: the time box ran out before the request")
                    timeout_seconds = seconds_left if timeout_seconds is None else min(timeout_seconds, seconds_left)
                estimate = self.estimate(
                    tokens, candidates=0 if attempt else candidates,
                    pairs=0 if attempt else pairs, retries=1 if attempt else 0,
                )
                events: list[dict[str, Any]] = []
                try:
                    if self.admit is not None:
                        self.admit(estimate)
                    with self.budget.request(estimate, subscription_route=self.subscription) as charge:
                        # Metered: exactly one physical request per admitted attempt.
                        bound = nullcontext() if self.subscription else single_request()
                        try:
                            with observe_model_calls(self._observer(metadata, events, key, context)), \
                                    generation_limit(truncation.budget), truncation.receipts(), \
                                    requested_reasoning_effort(self.route.reasoning_effort), bound:
                                sending = True
                                raw = execute_structured_operation(
                                    client, purpose=purpose, prompt=sent.prompt, result_model=result_model,
                                    timeout_seconds=timeout_seconds, images=images, isolated=isolated, check=check,
                                )
                        finally:
                            sending = False
                            self._reconcile(charge, tokens, events)
                    try:
                        result = result_model.model_validate(
                            raw.model_dump(mode="json") if isinstance(raw, BaseModel) else raw
                        )
                    except ValidationError as exc:
                        raise AIInvalidOutput(f"{purpose} returned an invalid {result_model.__name__}") from exc
                    value = validate(result) if validate is not None else result
                    if contract is None:
                        self._checkpoint(key, purpose, result, context)
                    return result
                except AIInterrupted:
                    raise
                except AIOutputTruncated:
                    # Never accepted: logged, then retried once at double the budget
                    # (admitted and charged like any retry), else the call fails.
                    retry = truncation.after_truncation(allowed=retry_failures and self._retry_allowed())
                    self.totals.truncations.append(truncation.events[-1])
                    if not retry:
                        raise
                    attempt += 1
                except AIProviderUnavailable:
                    if not retry_failures or not self._retry_allowed():
                        raise
                    attempt += 1

        def admit_recovery():
            if sending and self.subscription:
                # A provider repair stays inside its admitted operation. Checking
                # the operation retry cap here would suppress the correction's repair.
                if self.admit is not None:
                    self.admit(SpendEstimate(calls=0, retries=0, estimated_usd=0.0))
                return True
            return self._retry_allowed()

        if contract is None:
            result = send(Attempt(0, prompt, None), None)
        else:
            try:
                result = checked_structured_call(
                    first_prompt=prompt, contract=contract, send=send,
                    recovery=RecoveryAllowance(admit=admit_recovery, remaining_seconds=remaining, readmit=readmit,
                                               state=RecoveryState(0, owed)),
                    checkpoint=None, request_key=key,
                    failure=paid_contracts.defaulted_failure if defaults else paid_contracts.failure,
                )
            except paid_contracts.LastAnswer as last:
                result = result_model.model_validate(
                    last.answer.model_dump(mode="json") if isinstance(last.answer, BaseModel) else last.answer
                )
                value = validate(result) if validate is not None else result
        if contract is not None:
            self._checkpoint(key, purpose, result, context)
        return value

    def _retry_allowed(self) -> bool:
        """Whether one more attempt fits the retry caps (this budget's and the caller's)."""
        if self.budget.used.retries >= self.budget.caps.max_retries:
            return False
        if self.admit is None:
            return True
        try:
            self.admit(SpendEstimate(calls=1, retries=1, estimated_usd=0.0))
        except SpendLimitExceeded:
            return False
        return True

    def _recover(self, key: str, result_model: type[BaseModel],
                 validate: Callable[[Any], Any] | None) -> Any:
        if self.repository is None:
            return _MISSING
        saved = self.repository.model_checkpoint(key)
        if saved is None:
            return _MISSING
        try:
            result = result_model.model_validate(saved["result"]["answer"])
            value = validate(result) if validate is not None else result
        except (KeyError, TypeError, ValidationError, AIInvalidOutput):
            # Write-once checkpoints: an unusable one would block every rerun.
            self.repository.discard_model_checkpoint(key, result=saved["result"])
            return _MISSING
        self.totals.recovered += 1
        model = saved["result"].get("resolved_model")
        self.last_resolved_model = str(model) if model else None
        if self.last_resolved_model:
            self.totals.resolved_models.add(self.last_resolved_model)
        return value

    def _recover_receipt(self, key: str, *, purpose: str, prompt: str,
                         result_model: type[BaseModel], output_tokens: int,
                         validate: Callable[[Any], Any] | None,
                         context: Mapping[str, Any] | None, contract: Contract | None = None) -> Any:
        """A paid answer whose receipt committed but whose checkpoint did not.

        It is checkpointed now, so the caller materializes it like any other
        recovered answer (its destination writes are idempotent)."""
        if self.repository is None:
            return _MISSING
        with closing(connect(self.repository.sqlite_path, read_only=True)) as connection:
            found = receipt_answer(connection, self.route, purpose=purpose, prompt=prompt,
                                   result_model=result_model, output_tokens=output_tokens,
                                   validate=validate, contract=contract)
        if found is None:
            return _MISSING
        value, answer, receipt = found
        self.last_resolved_model = str(receipt["resolved_model"]) if receipt["resolved_model"] else None
        if self.last_resolved_model:
            self.totals.resolved_models.add(self.last_resolved_model)
        self._checkpoint(key, purpose, answer, context)
        self.totals.recovered += 1
        self.totals.recovered_from_receipts += 1
        return value

    def _checkpoint(self, key: str, purpose: str, result: BaseModel,
                    context: Mapping[str, Any] | None) -> None:
        if self.repository is None:
            return
        self.repository.save_model_checkpoint(key, purpose=purpose, result={
            "answer": result.model_dump(mode="json"),
            "resolved_model": self.last_resolved_model,
            "route": {"provider": self.route.provider, "model": self.route.model},
            "context": dict(context or {}),
        })

    def _observer(self, metadata: Mapping[str, Any], events: list[dict[str, Any]],
                  request_key: str, context: Mapping[str, Any] | None = None):
        declared_block = {
            **metadata,
            # Written before the request is sent: a completed receipt whose
            # checkpoint never committed is recoverable by this identity.
            "request_key": request_key,
            **({"context": dict(context)} if context else {}),
            "task": self.route.task,
            "billing": self.route.billing,
            "cost_basis": "estimated_only" if self.subscription else "metered_estimate",
            "price_per_million": self.price,
            "requests_reserved_per_call": None if self.subscription else METERED_REQUESTS_PER_CALL,
        }

        physical = [0]

        def observe(action: str, event: dict[str, Any]) -> None:
            if action == "start" and event.get("parent_call_id") is None:
                declared = json.loads(event.get("budget_json") or "{}")
                declared["practice_index"] = declared_block
                event = {**event, "budget_json": json.dumps(declared, sort_keys=True, default=str)}
            elif action == "start" and not self.subscription:
                # Raised before the request is sent: an admitted metered attempt
                # never carries a second physical request.
                physical[0] += 1
                if physical[0] > METERED_REQUESTS_PER_CALL:
                    raise SpendLimitExceeded(
                        "A metered transport tried a second physical request inside one "
                        "admitted call"
                    )
            if action == "finish":
                events.append(event)
            if self.repository is not None:
                self.repository.record_model_event(
                    action, event, owner_kind=self.owner_kind, owner_id=self.owner_id,
                )

        return observe

    def _reconcile(self, charge, tokens_estimate: int, events: list[dict[str, Any]]) -> None:
        self.totals.calls += 1
        self.totals.receipts += len(events)
        reported_in = [e.get("input_tokens") for e in events if e.get("input_tokens") is not None]
        reported_out = [e.get("output_tokens") for e in events if e.get("output_tokens") is not None]
        reported_cost = [float(e["cost"]) for e in events if e.get("cost") is not None]
        for event in events:
            if event.get("resolved_model"):
                self.last_resolved_model = str(event["resolved_model"])
                self.totals.resolved_models.add(self.last_resolved_model)
        reported = (sum(reported_in) + sum(reported_out)) if (reported_in or reported_out) else None
        self.totals.reported_input_tokens += sum(reported_in)
        self.totals.reported_output_tokens += sum(reported_out)
        self.totals.reported_cost_usd += sum(reported_cost)
        used = reported if reported is not None else tokens_estimate
        self.totals.usage_tokens += used
        if self.subscription:
            self.totals.estimated_only_tokens += used
            if self.totals.estimated_only_usd is not None and self.price is not None:
                self.totals.estimated_only_usd += used * self.price / 1_000_000
            # Shared envelopes tally subscription usage (estimated_only); never a refusal.
            charge.note_estimated_only(total_tokens=used, estimated_usd=(
                used * self.price / 1_000_000 if self.price is not None else None))
            return
        cost = sum(reported_cost) if reported_cost else None
        if reported is not None and self.price is not None:
            cost = max(cost or 0.0, reported * self.price / 1_000_000)
        charge.reconcile(total_tokens=reported, estimated_usd=cost)


__all__ = [
    "CHECKPOINT_PREFIX",
    "FRAMING_TOKENS",
    "METERED_REQUESTS_PER_CALL",
    "SUBSCRIPTION_PROFILE_TYPES",
    "PaidCalls",
    "PaidRoute",
    "UnboundedTransport",
    "billing_for",
    "checkpoint_key",
    "estimated_call_tokens",
    "plan_route",
    "planning_repository",
    "receipt_answer",
    "receipt_answers",
    "resolve_client",
    "transport_problem",
]
