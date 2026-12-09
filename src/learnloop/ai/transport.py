"""Small provider-neutral transport contract for structured AI work."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Callable, Generic, Mapping, Protocol, TypeVar, cast, runtime_checkable

from pydantic import BaseModel

from learnloop.ai.errors import AIProviderUnavailable
from learnloop.ai.schemas import WireModel
from learnloop.ai.usage import TokenUsage
from learnloop.ai.execution import (
    PaidAnswerCapture, background_model_work_active, generation_ceiling, limits_under, model_call, model_settings,
    output_limit, reasoning_effort_request,
)
from learnloop.ai.structured_contracts import correction_in_flight

WireResult = TypeVar("WireResult", bound=WireModel)

STRUCTURED_COMPLETION = "structured_completion"
# With execution.single_request(), one complete() sends at most one physical
# model request; no opaque app-server turn, transport retry or JSON repair.
BOUNDED_STRUCTURED_COMPLETION = "bounded_structured_completion"
MEDIA_TRANSCRIPTION = "media_transcription"
MEDIA_MARKDOWN = "media_markdown"
INTERRUPT = "interrupt"
EMBEDDING = "embedding"
# Read-only file access to a prepared directory for the turn (Slice 1 §5.6).
# The directory REPLACES the transport's default working directory; a
# transport advertising this capability guarantees - by an enforced sandbox,
# not by the working directory alone - that the model can read only that
# directory (plus the platform's own system files), cannot write anywhere, and
# has no network, connectors or other tools. A workspace request is always
# also an isolated one.
READ_ONLY_WORKSPACE = "read_only_workspace"
# An isolated turn (Slice 1 §4, §5): the model sees the prompt and nothing
# else - no files, shell, network, connectors, MCP servers or memories, and
# never the vault. A chat-completion transport that offers the model no tools
# is isolated by construction; an agentic transport must enforce it.
ISOLATED_TURN = "isolated_turn"
# Text-to-video generation (an async job API, not a chat completion).
VIDEO_GENERATION = "video_generation"
# Images in the request (reader workbench RW5a: a figure's crop for the
# figure author). Only a transport that declares it receives ``images``; a
# request with images is refused before it is sent anywhere else.
IMAGE_INPUT = "image_input"
#: The image media types a request may carry, and the largest image.
IMAGE_MEDIA_TYPES = frozenset({"image/png", "image/jpeg", "image/webp"})
MAX_IMAGE_BYTES = 8_000_000


@dataclass(frozen=True, slots=True)
class StructuredRequest(Generic[WireResult]):
    """One validated completion request independent of provider mechanics.

    ``purpose`` is the stable provenance/debug label currently used by the
    Codex SDK. ``timeout_seconds`` is carried explicitly for transports that
    can enforce a per-request deadline; provider clients with a configured
    request timeout may leave it unset.
    """

    purpose: str
    prompt: str
    result_model: type[WireResult]
    timeout_seconds: float | None = None
    output_budget_tokens: int | None = None
    #: The most a complete answer may be (``generation_limit``'s ceiling, at
    #: least ``output_budget_tokens``). A transport with a hard output cap
    #: sends this as the cap; one that states the budget in the prompt states
    #: ``output_budget_tokens``.
    output_ceiling_tokens: int | None = None
    #: A directory the model may read (never write) during the turn. Only a
    #: transport that declares :data:`READ_ONLY_WORKSPACE` may receive one.
    workspace: Path | None = None
    #: The turn must be isolated (:data:`ISOLATED_TURN`): only a transport that
    #: declares the capability may receive it. Implied by ``workspace``.
    isolated: bool = False
    #: A route's requested reasoning effort (``ai.route_reasoning_effort``);
    #: None keeps the profile's. Transports without an effort control ignore it.
    reasoning_effort: str | None = None
    #: ``(media type, bytes)`` images sent with the prompt; only to a transport
    #: that declares :data:`IMAGE_INPUT`.
    images: tuple[tuple[str, bytes], ...] = ()
    #: Host ownership, never inferred from purpose; not part of the model body.
    background: bool = False

    @property
    def model_type(self) -> type[WireResult]:
        """Compatibility spelling for callers that describe a Pydantic type."""

        return self.result_model

    @property
    def wire_model(self) -> type[WireResult]:
        """Make the request's wire contract explicit at call sites."""

        return self.result_model


@runtime_checkable
class OperationClient(Protocol):
    """Common identity/capability surface for structured or legacy operations."""

    provider_name: str
    provider_type: str
    model: str | None

    def supports(self, capability: str) -> bool:
        """Declare optional transport capabilities without method probing."""

        ...


@runtime_checkable
class StructuredTransport(OperationClient, Protocol):
    """The complete provider protocol for shared structured operations."""

    def complete(self, request: StructuredRequest[WireResult]) -> WireResult:
        """Return a response validated as ``request.result_model``."""

        ...


class LegacyOperationTransport(OperationClient, Protocol):
    """Endpoint adapter that executes only explicitly supported operations."""

    def complete_legacy(
        self,
        request: StructuredRequest[WireResult],
        *,
        context: object,
    ) -> WireResult:
        """Execute a feature-owned request over a legacy named endpoint."""

        ...

    def consume_usage(self) -> TokenUsage:
        """Read and reset accumulated provider-reported usage."""

        ...


class InterruptibleTransport(Protocol):
    """Narrow typed view activated only after the capability check."""

    def interrupt(self) -> Any:
        ...


@runtime_checkable
class CapabilityTransport(Protocol):
    """The minimum runtime surface needed for optional capabilities."""

    def supports(self, capability: str) -> bool:
        ...


def interrupt_callback(transport: object) -> Callable[[], Any] | None:
    """Return the typed interrupt hook when the transport declares support."""

    if not isinstance(transport, CapabilityTransport) or not transport.supports(INTERRUPT):
        return None
    return cast(InterruptibleTransport, transport).interrupt


def generation_settings(transport: Any, *, allowance: int | None = None) -> dict[str, Any]:
    """The generation settings a structured request in this context is sent under: the transport's own profile
    (endpoint, reasoning effort, thinking, response format, its output cap ``max_tokens``) and the request's (output
    budget and ceiling, the requested reasoning effort). :func:`execute_structured_operation` sends exactly these; a
    paid answer's reuse key reads them here so another setting is another request. ``allowance``: a configured output
    allowance an admission will hold the call to (``execution.generation_limit``), read as that limit would apply it,
    without admitting anything."""

    profile = getattr(transport, "profile", None) or getattr(transport, "config", None)
    budget, ceiling = limits_under(allowance) if allowance is not None else (output_limit(), generation_ceiling())
    return {**model_settings(transport), "provider_type": getattr(transport, "provider_type", None),
            "max_tokens": getattr(profile, "max_tokens", None),
            "output_budget_tokens": budget, "output_ceiling_tokens": ceiling,
            "requested_reasoning_effort": reasoning_effort_request()}


def execute_structured_operation(
    transport: OperationClient,
    *,
    purpose: str,
    prompt: str,
    result_model: type[WireResult],
    timeout_seconds: float | None = None,
    legacy_capability: str | None = None,
    legacy_context: object | None = None,
    workspace: Path | None = None,
    isolated: bool = False,
    images: tuple[tuple[str, bytes], ...] = (),
    check: Callable[[WireResult], WireResult] | None = None,
    receipt_checkpoint: tuple[str, int] | None = None,
    capture: PaidAnswerCapture | None = None,
) -> WireResult:
    """Execute one feature-owned structured operation.

    ``workspace`` asks for read-only file access to one prepared directory.
    It is refused, before any request, unless the transport declares
    :data:`READ_ONLY_WORKSPACE`: silently dropping it would run a
    file-reading prompt with no files, and widening it is never an option.
    ``isolated`` asks for a turn that sees only its prompt (and workspace);
    it is refused unless the transport declares :data:`ISOLATED_TURN`. Legacy
    endpoint adapters never receive an isolated operation.

    SDK and chat providers expose one capability and one method:
    :data:`STRUCTURED_COMPLETION` and :meth:`StructuredTransport.complete`.
    The retained endpoint-per-operation HTTP adapter cannot implement that
    contract without changing its wire protocol, so its eight historical
    operations use its generic ``complete_legacy`` adapter method, guarded by
    their declared capability. No provider-specific branching belongs in a
    feature.

    ``check`` is a checked call's contract (``learnloop.ai.structured_contracts``),
    run on the parsed answer inside this operation's receipt: a rejected answer
    finishes the receipt as failed, with the answer kept on it. Without one,
    nothing changes.

    ``capture`` (lesson steps spec §8.1): the answer that passed ``check`` is
    stored restorably in the same transaction that finishes this operation's
    receipt, fenced; with no receipt store it is committed alone before the
    answer is returned. A capture that cannot commit raises ``ResultNotSaved``.
    """

    if workspace is not None and not transport.supports(READ_ONLY_WORKSPACE):
        provider = getattr(transport, "provider_name", type(transport).__name__)
        raise AIProviderUnavailable(
            f"AI provider {provider!r} does not support a read-only workspace "
            f"for structured operation {purpose!r}"
        )
    if images:
        if not transport.supports(IMAGE_INPUT):
            provider = getattr(transport, "provider_name", type(transport).__name__)
            raise AIProviderUnavailable(
                f"AI provider {provider!r} cannot read images for structured operation {purpose!r}"
            )
        for media_type, data in images:
            if media_type not in IMAGE_MEDIA_TYPES or not isinstance(data, bytes) or not data \
                    or len(data) > MAX_IMAGE_BYTES:
                raise AIProviderUnavailable(f"an image for {purpose!r} is not a png/jpeg/webp within the size limit")
    isolated = isolated or workspace is not None
    if isolated and not transport.supports(ISOLATED_TURN):
        provider = getattr(transport, "provider_name", type(transport).__name__)
        raise AIProviderUnavailable(
            f"AI provider {provider!r} cannot isolate structured operation {purpose!r} "
            "from files, tools and the vault"
        )
    settings = generation_settings(transport)
    request = StructuredRequest(
        purpose=purpose,
        prompt=prompt,
        result_model=result_model,
        timeout_seconds=timeout_seconds,
        output_budget_tokens=settings["output_budget_tokens"],
        output_ceiling_tokens=settings["output_ceiling_tokens"],
        workspace=Path(workspace) if workspace is not None else None,
        isolated=isolated,
        reasoning_effort=settings["requested_reasoning_effort"],
        images=tuple(images),
        background=background_model_work_active(),
    )
    # The operation, not a request: the provider's physical requests inside
    # it (retries and a JSON repair included) are admitted one by one.
    with model_call(transport, purpose=purpose, prompt=prompt, schema=result_model.model_json_schema(), budget=request.output_budget_tokens, wrapper=True) as metadata:
        result = _execute_request(transport, request, legacy_context, legacy_capability)
        if isinstance(result, BaseModel):
            metadata["output_text"] = result.model_dump_json()
        if check is not None:
            result = check(result)
        if receipt_checkpoint is not None:
            metadata["receipt_checkpoint"] = receipt_checkpoint
            metadata["output_text"] = result.model_dump_json()
        if capture is not None:
            capture.bind(result)
            metadata["capture"] = capture
    if capture is not None and not capture.committed:
        # No receipt store finished this operation (no observer, or another database's): the capture commits alone.
        capture.commit_alone()
    return result


def _execute_request(transport, request, legacy_context, legacy_capability):
    purpose = request.purpose
    if transport.supports(STRUCTURED_COMPLETION):
        # Advertising the capability is the transport-level guarantee that the
        # operation client implements the complete() contract.  The cast keeps
        # legacy endpoint adapters honest without runtime method probing.
        return cast(StructuredTransport, transport).complete(request)
    if (
        legacy_context is not None
        and legacy_capability is not None
        and not request.isolated
        and transport.supports(legacy_capability)
    ):
        if correction_in_flight():
            # The adapter builds its request from the legacy context, so the
            # correction's requirement would never reach the model.
            provider = getattr(transport, "provider_name", type(transport).__name__)
            raise AIProviderUnavailable(
                f"AI provider {provider!r} cannot carry a correction of structured operation {purpose!r} "
                "over its legacy endpoint"
            )
        return cast(LegacyOperationTransport, transport).complete_legacy(
            request,
            context=legacy_context,
        )
    provider = getattr(transport, "provider_name", type(transport).__name__)
    raise AIProviderUnavailable(
        f"AI provider {provider!r} does not support structured operation {purpose!r}"
    )


def prompt_safe(value: Any) -> Any:
    """Convert an operation context value into bounded JSON prompt data."""

    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, Mapping):
        return {str(key): prompt_safe(child) for key, child in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [prompt_safe(child) for child in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def render_structured_prompt(
    title: str,
    prompt_version: str,
    payload: Mapping[str, Any],
    *,
    context_tail_fields: tuple[str, ...] = (),
) -> str:
    """Render the byte-stable envelope shared by feature-owned operations."""

    def encode(key: str) -> str:
        value = prompt_safe(payload[key])
        if key == "context" and isinstance(value, dict) and context_tail_fields:
            ordered = sorted(value, key=lambda field: (field in context_tail_fields, field))
            return "{" + ", ".join(f"{json.dumps(field)}: {json.dumps(value[field], sort_keys=True, ensure_ascii=False)}" for field in ordered) + "}"
        return json.dumps(value, sort_keys=True, ensure_ascii=False)

    return (
        f"{title}\n"
        f"prompt_version: {prompt_version}\n\n"
        "Return only JSON that matches the provided output schema. Do not include "
        "Markdown fences or explanatory prose.\n\n"
        # Keep stable instructions before changing source content. Each value
        # remains canonically encoded, so identical prefixes stay byte stable.
        + "{" + ", ".join(f"{json.dumps(key)}: {encode(key)}" for key in sorted(payload, key=lambda key: (key == "context", key))) + "}"
    )

__all__ = [
    "generation_settings",
    "EMBEDDING",
    "INTERRUPT",
    "ISOLATED_TURN",
    "CapabilityTransport",
    "InterruptibleTransport",
    "LegacyOperationTransport",
    "MEDIA_MARKDOWN",
    "MEDIA_TRANSCRIPTION",
    "OperationClient",
    "READ_ONLY_WORKSPACE",
    "STRUCTURED_COMPLETION",
    "StructuredRequest",
    "StructuredTransport",
    "WireResult",
    "execute_structured_operation",
    "interrupt_callback",
    "prompt_safe",
    "render_structured_prompt",
]
