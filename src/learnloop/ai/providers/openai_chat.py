"""OpenAI-compatible chat structured transport."""

from __future__ import annotations

import email.utils
import json
import logging
import os
import random
import socket
import time
from contextvars import ContextVar
from typing import Any

import httpcore
from pydantic import BaseModel, ValidationError

from learnloop.ai.errors import AIInvalidOutput, AIOutputTruncated, CodexUnavailable
from learnloop.ai.isolation import TOOL_FREE
from learnloop.ai.execution import (
    model_call,
    report_call_usage,
    single_request_active,
    truncation_retry_permitted,
)
from learnloop.ai.output_budget import TRUNCATION_RETRY_FACTOR, record_truncation
from learnloop.ai.multimodal import (
    MediaTranscript,
    MediaTranscriptionContext,
    PdfExtractionContextNative,
    audio_content_parts,
    media_transcription_prompt,
    pdf_content_parts,
    pdf_markdown_prompt,
    strip_markdown_fences,
)
from learnloop.ai.strict_schema import strict_output_schema
from learnloop.ai.structured_contracts import claim_schema_repair
from learnloop.ai.transport import (
    BOUNDED_STRUCTURED_COMPLETION,
    IMAGE_INPUT,
    ISOLATED_TURN,
    MEDIA_MARKDOWN,
    MEDIA_TRANSCRIPTION,
    STRUCTURED_COMPLETION,
    StructuredRequest,
)
from learnloop.ai.usage import TokenUsageAccounting, receipt_fields_from_chat_response, usage_from_chat_response
from learnloop.config import AIProviderConfig

logger = logging.getLogger(__name__)

# Retry policy for one HTTP request. The SDK's own retries are disabled so
# that every physical attempt opens its own receipt; the loop below owns them.
# The configured request timeout bounds the whole loop, not each attempt, so a
# caller's deadline (for example the sidecar's) is never exceeded by retries.
_MAX_ATTEMPTS = 3
_BACKOFF_BASE_SECONDS = 1.0
_BACKOFF_CAP_SECONDS = 8.0
# A server that asks for a longer pause than this is treated as unavailable.
_RETRY_AFTER_CAP_SECONDS = 60.0
# Starting an attempt with less time than this left cannot plausibly succeed.
_MIN_ATTEMPT_SECONDS = 1.0
# Request timeout, lock contention and rate limiting; every 5xx is retried too.
_RETRYABLE_STATUS_CODES = frozenset({408, 409, 429})

# Module-level so tests can replace time and randomness.
_sleep = time.sleep
_monotonic = time.monotonic
_random = random.random
_JSON_ONLY_SYSTEM_PROMPT = "Return only valid JSON. Do not include Markdown fences."
# (timeout seconds, remaining output budget, requested reasoning effort) of the
# structured request being served.
_request_options: ContextVar[tuple[float | None, int | None, str | None]] = ContextVar(
    "chat_request_options", default=(None, None, None))
_purpose_label: ContextVar[str | None] = ContextVar("chat_request_purpose", default=None)


# -- the total transport deadline (Reader follow-ups Nov 1; RW6b part 2's F3) --------------
#
# ``timeout`` on an SDK request is httpx's per network operation: a server that
# dribbles bytes keeps every read under it and holds the request open for as
# long as it likes. Each physical request here also has a TOTAL deadline (the
# attempt's timeout, the remaining time of the loop's deadline), enforced in
# the transport itself: the SDK's httpx pool sends through a network backend
# that bounds every operation (connect, TLS, upload, response headers, body)
# by the deadline's remaining time, in the calling thread, and refuses to
# start one once the deadline has passed. The request is therefore over when
# the adapter raises (``TotalDeadlineExceeded``): nothing is left running, so
# a retry or a successor never sends beside it, and a lease that must outlive
# it (reader_digest's narration claim) can rely on the bound (Codex review F2:
# the earlier worker-thread wait abandoned a request whose response headers
# had not arrived). Name resolution is the system resolver's; a deadline that
# passed during it closes the new connection before anything is sent.

#: The deadline's clock: real time, unlike the retry loop's replaceable
#: ``_monotonic`` (the request's operations run in real time).
_deadline_clock = time.monotonic


class TotalDeadlineExceeded(TimeoutError):
    """A physical request reached its total transport deadline and was cancelled."""


class _RequestDeadline:
    """One physical request's total deadline."""

    def __init__(self, seconds: float) -> None:
        self.seconds = float(seconds)
        self.at = _deadline_clock() + self.seconds

    def remaining(self) -> float:
        return self.at - _deadline_clock()

    def passed(self) -> bool:
        return self.remaining() <= 0


#: The deadline of the physical request being sent on this thread.
_active_deadline: ContextVar[_RequestDeadline | None] = ContextVar("chat_transport_deadline", default=None)


def _bounded(timeout: float | None, error: type[Exception]) -> float | None:
    """One network operation's timeout under the active request's deadline:
    its own timeout or the deadline's remaining time, whichever is shorter;
    ``error`` (httpcore's timeout for the operation) once nothing remains."""

    deadline = _active_deadline.get()
    if deadline is None:
        return timeout
    remaining = deadline.remaining()
    if remaining <= 0:
        raise error("the request's total transport deadline passed")
    return remaining if timeout is None else min(float(timeout), remaining)


#: httpcore's plain socket stream (TCP, or TLS directly on it), whose write the
#: deadline stream runs itself. Exact type only: its TLS-in-TLS sibling's
#: socket carries the outer TLS and must not be written raw.
try:
    from httpcore._backends.sync import SyncStream as _SYNC_STREAM
except ImportError:  # pragma: no cover - a test pins the location; every stream then writes in pieces
    _SYNC_STREAM = None
#: A TLS record's maximum plaintext (RFC 8449): the piece size for a stream
#: whose send loop is opaque. keep: a structural bound, not a tuned value.
_WRITE_PIECE_BYTES = 16384


class _DeadlineNetworkStream(httpcore.NetworkStream):
    """A connection whose every operation is bounded by the deadline of the
    request using it (read at the operation: a pooled connection serves
    requests with different deadlines)."""

    def __init__(self, inner: httpcore.NetworkStream) -> None:
        self._inner = inner

    def read(self, max_bytes: int, timeout: float | None = None) -> bytes:
        return self._inner.read(max_bytes, _bounded(timeout, httpcore.ReadTimeout))

    def write(self, buffer: bytes, timeout: float | None = None) -> None:
        # One httpcore write loops over partial sends and gives each the same
        # timeout, so bounding the write once let a slow peer stretch it far
        # past the deadline (Codex re-review F2). The deadline's remaining
        # time is recomputed before every partial send instead.
        if _active_deadline.get() is None:
            self._inner.write(buffer, timeout)
            return
        sock = self._inner.get_extra_info("socket") if type(self._inner) is _SYNC_STREAM else None
        if sock is None:
            # Another stream (TLS-in-TLS through a proxy, a test double): its
            # own send loop is opaque, so it gets the buffer a TLS record at a
            # time, each piece bounded afresh.
            view = memoryview(buffer)
            for start in range(0, len(view), _WRITE_PIECE_BYTES):
                self._inner.write(bytes(view[start:start + _WRITE_PIECE_BYTES]),
                                  _bounded(timeout, httpcore.WriteTimeout))
            return
        # httpcore's plain stream: its socket (TCP, or TLS on it) sends here,
        # httpcore's own loop with the bound recomputed per send.
        view = memoryview(buffer)
        while view:
            bound = _bounded(timeout, httpcore.WriteTimeout)
            try:
                sock.settimeout(bound)
                sent = sock.send(view)
            except socket.timeout as exc:
                raise httpcore.WriteTimeout(exc) from exc
            except OSError as exc:
                raise httpcore.WriteError(exc) from exc
            view = view[sent:]

    def close(self) -> None:
        self._inner.close()

    def start_tls(self, ssl_context: Any, server_hostname: str | None = None,
                  timeout: float | None = None) -> httpcore.NetworkStream:
        return _DeadlineNetworkStream(self._inner.start_tls(
            ssl_context, server_hostname=server_hostname, timeout=_bounded(timeout, httpcore.ConnectTimeout)))

    def get_extra_info(self, info: str) -> Any:
        return self._inner.get_extra_info(info)


class _DeadlineNetworkBackend(httpcore.NetworkBackend):
    """httpcore's network backend with every connection under the deadline."""

    def __init__(self, inner: httpcore.NetworkBackend) -> None:
        self._inner = inner

    def _opened(self, stream: httpcore.NetworkStream) -> httpcore.NetworkStream:
        deadline = _active_deadline.get()
        if deadline is not None and deadline.passed():
            # The deadline passed while connecting (name resolution is not
            # bounded by the timeout): close it before anything is sent.
            stream.close()
            raise httpcore.ConnectTimeout("the request's total transport deadline passed")
        return _DeadlineNetworkStream(stream)

    def connect_tcp(self, host: str, port: int, timeout: float | None = None, local_address: str | None = None,
                    socket_options: Any = None) -> httpcore.NetworkStream:
        return self._opened(self._inner.connect_tcp(
            host, port, timeout=_bounded(timeout, httpcore.ConnectTimeout), local_address=local_address,
            socket_options=socket_options))

    def connect_unix_socket(self, path: str, timeout: float | None = None,
                            socket_options: Any = None) -> httpcore.NetworkStream:
        return self._opened(self._inner.connect_unix_socket(
            path, timeout=_bounded(timeout, httpcore.ConnectTimeout), socket_options=socket_options))

    def sleep(self, seconds: float) -> None:
        self._inner.sleep(seconds)


def _arm_http_client(http_client: Any) -> bool:
    """Put every connection pool of an httpx client (its transport and any
    proxy mounts) behind the deadline backend. True when its default
    transport is armed; False (the deadline is not enforced) when the
    installed httpx/httpcore keep their pool elsewhere, which a test pins."""

    armed = False
    default = getattr(http_client, "_transport", None)
    for transport in (default, *(getattr(http_client, "_mounts", None) or {}).values()):
        pool = getattr(transport, "_pool", None)
        backend = getattr(pool, "_network_backend", None)
        if backend is None:
            continue
        if not isinstance(backend, _DeadlineNetworkBackend):
            pool._network_backend = _DeadlineNetworkBackend(backend)
        armed = armed or transport is default
    return armed


def enforced_total_seconds(timeout_seconds: float) -> float:
    """The total time one physical request may take, from the caller's side,
    when it is sent with ``timeout_seconds`` (the attempt's floor included)."""

    return max(_MIN_ATTEMPT_SECONDS, float(timeout_seconds))


class OpenAIChatProviderClient(TokenUsageAccounting):
    provider_type = "openai_chat"
    # Subclass hooks: a provider type with a fixed endpoint (e.g. openrouter)
    # overrides these so profiles only need a model slug.
    default_base_url: str | None = None
    default_api_key_env = "OPENAI_API_KEY"

    def __init__(self, provider_name: str, profile: AIProviderConfig):
        self.provider_name = provider_name
        self.profile = profile
        self.model = profile.model
        if not self.model:
            raise CodexUnavailable(f"AI provider {provider_name!r} is missing model")
        base_url = profile.base_url or self.default_base_url
        if not base_url:
            raise CodexUnavailable(f"AI provider {provider_name!r} is missing base_url")
        api_key_env = profile.api_key_env or self.default_api_key_env
        api_key = os.environ.get(api_key_env)
        if not api_key:
            raise CodexUnavailable(f"Environment variable {api_key_env} is required for {provider_name}")
        try:
            import openai
        except ImportError as exc:
            raise CodexUnavailable("The openai package is required for openai_chat providers.") from exc
        # The SDK wraps every transport failure (reset, DNS, read timeout) in
        # APIConnectionError; APITimeoutError is a subclass.
        sdk_connection_error = getattr(openai, "APIConnectionError", None)
        self._connection_errors: tuple[type[BaseException], ...] = (ConnectionError, TimeoutError) + (
            (sdk_connection_error,) if isinstance(sdk_connection_error, type) else ()
        )
        client_kwargs: dict[str, Any] = {
            "api_key": api_key,
            "base_url": base_url,
            "timeout": profile.timeout_seconds,
            "max_retries": 0,
        }
        headers = self._default_headers()
        if headers:
            client_kwargs["default_headers"] = headers
        # The total transport deadline (above): the SDK's own httpx client
        # (its defaults), with its connection pools behind the deadline
        # backend. Without the real SDK (an offline stand-in module) the
        # deadline is not armed.
        #
        # No environment proxy (Reader follow-ups Nov 1b, ruling R1): the
        # client does not trust the environment (``trust_env=False``), so
        # HTTPS_PROXY, HTTP_PROXY, ALL_PROXY and .netrc never route or
        # authenticate a metered call. Through an HTTPS proxy a request's TLS
        # runs inside the proxy's TLS, where httpcore loops ``recv`` under one
        # timeout and the total deadline could overshoot (2.0 s for a 1 s
        # deadline). LearnLoop has no proxy setting of its own, so nothing
        # configured is lost; if one is ever added, it must be passed here
        # explicitly and nested TLS reads bounded per ``recv`` first. The
        # certificate store stays the environment's (SSL_CERT_FILE or
        # SSL_CERT_DIR, else certifi, as before): only the proxy is dropped.
        http_client_factory = getattr(openai, "DefaultHttpxClient", None)
        self._enforce_deadline = False
        if http_client_factory is not None:
            import httpx

            http_client = http_client_factory(trust_env=False, verify=httpx.create_ssl_context(trust_env=True))
            self._enforce_deadline = _arm_http_client(http_client)
            if not self._enforce_deadline:
                logger.warning("AI provider %s: the total transport deadline could not be armed on this httpx "
                               "version; requests are bounded per network operation only", provider_name)
            client_kwargs["http_client"] = http_client
        self._client = openai.OpenAI(**client_kwargs)

    def complete(self, request: StructuredRequest[Any]) -> Any:
        """Execute one validated structured request with one bounded repair."""

        # The chat route takes a hard cap: it is sent the ceiling, so a complete
        # answer a little over the working size is not cut off and refused.
        cap = request.output_ceiling_tokens if request.output_ceiling_tokens is not None else request.output_budget_tokens
        token = _request_options.set((request.timeout_seconds, cap, request.reasoning_effort))
        purpose_token = _purpose_label.set(request.purpose)
        try:
            user: Any = request.prompt
            if request.images:
                # Reader RW5a: a figure's crop as image parts beside the prompt
                # (only for a profile that lists "image" in input_modalities).
                import base64

                user = [{"type": "text", "text": request.prompt}] + [
                    {"type": "image_url",
                     "image_url": {"url": f"data:{media_type};base64,{base64.b64encode(data).decode('ascii')}"}}
                    for media_type, data in request.images
                ]
            return self._run_json_messages(
                [
                    {"role": "system", "content": self._system_prompt(request.result_model)},
                    {"role": "user", "content": user},
                ],
                request.result_model,
            )
        finally:
            _request_options.reset(token)
            _purpose_label.reset(purpose_token)

    def supports(self, capability: str) -> bool:
        # A chat completion offers the model no tools, files or network:
        # every request is an isolated turn by construction.
        if capability in {
            STRUCTURED_COMPLETION,
            BOUNDED_STRUCTURED_COMPLETION,
            "complete",
            "structured",
            ISOLATED_TURN,
        }:
            return True
        if capability == TOOL_FREE:
            # A chat completion runs no tools: the request is all it sees.
            return True
        modalities = set(self.profile.input_modalities or [])
        if capability == IMAGE_INPUT:
            return "image" in modalities
        if capability in {MEDIA_TRANSCRIPTION, "audio"}:
            return "audio" in modalities
        if capability in {MEDIA_MARKDOWN, "pdf"}:
            return "pdf" in modalities
        return False

    def run_media_transcription(self, context: MediaTranscriptionContext) -> MediaTranscript:
        """Native-multimodal audio → timestamped transcript ([ingest.native]).

        The user content carries an ``input_audio`` part; the output contract is
        a transcript, never a study map, so downstream IR matches the endpoint
        transcription path exactly. The JSON-repair round is text-only — the
        audio is never re-uploaded."""

        parts = audio_content_parts(
            media_transcription_prompt(context), context.media_bytes, context.media_format
        )
        return self._run_json_messages(
            [
                {"role": "system", "content": "Return only valid JSON. Do not include Markdown fences."},
                {"role": "user", "content": parts},
            ],
            MediaTranscript,
        )

    def run_media_markdown(self, context: PdfExtractionContextNative) -> str:
        """Native-multimodal PDF → GitHub-flavored Markdown ([ingest.pdf] engine
        "native"). Suppresses the profile's JSON response_format — the output is
        a document, not JSON."""

        parts = pdf_content_parts(
            pdf_markdown_prompt(context), context.media_bytes, context.filename
        )
        text = self._chat_messages(
            [
                {
                    "role": "system",
                    "content": "Convert documents to complete GitHub-flavored Markdown. Do not wrap the whole output in code fences.",
                },
                {"role": "user", "content": parts},
            ],
            None,
            use_response_format=False,
        )
        markdown = strip_markdown_fences(text)
        if not markdown:
            raise CodexUnavailable(f"{self.provider_name} returned an empty document")
        return markdown

    def _run_json_messages(self, messages: list[dict[str, Any]], model_type: type[BaseModel]) -> Any:
        text = self._chat_messages(messages, model_type)
        try:
            return model_type.model_validate_json(text)
        except (ValidationError, ValueError, json.JSONDecodeError) as first_exc:
            if single_request_active():
                raise AIInvalidOutput(f"{self.provider_name} returned invalid {model_type.__name__} JSON") from first_exc
            if not claim_schema_repair():
                # A checked call's one recovery is spent or not admitted.
                raise AIInvalidOutput(f"{self.provider_name} returned invalid {model_type.__name__} JSON") from first_exc
            repaired = self._chat(_repair_prompt(text, model_type), model_type)
            try:
                return model_type.model_validate_json(repaired)
            except (ValidationError, ValueError, json.JSONDecodeError) as second_exc:
                raise AIInvalidOutput(f"{self.provider_name} returned invalid {model_type.__name__} JSON") from second_exc

    def _chat(self, prompt: str, model_type: type[BaseModel] | None = None) -> str:
        return self._chat_messages(
            [
                {"role": "system", "content": _JSON_ONLY_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            model_type,
        )

    def _system_prompt(self, model_type: type[BaseModel]) -> str:
        """The system turn for a first structured attempt.

        Feature prompts end with "match the provided output schema", but only
        two routes actually provide one: Codex's Responses API and the
        ``json_schema`` response_format. A ``json_object`` profile (the
        OpenRouter/DeepSeek default) left the model guessing field names from
        prose; every field it did not guess defaulted at validation, so a
        provenance ``span`` arrived as empty strings and the synthesis gates
        rejected it as a citation to nowhere. Carry the same strict schema in
        the prompt whenever the wire does not.
        """

        response_format = self._response_format(model_type) or {}
        if response_format.get("type") == "json_schema":
            return _JSON_ONLY_SYSTEM_PROMPT
        schema = json.dumps(_prompt_schema(model_type), sort_keys=True, ensure_ascii=False)
        return (
            f"{_JSON_ONLY_SYSTEM_PROMPT} The JSON object must validate against this JSON "
            "schema; emit every declared field and no others.\n\n"
            f"Schema:\n{schema}"
        )

    def _chat_messages(
        self,
        messages: list[dict[str, Any]],
        model_type: type[BaseModel] | None = None,
        *,
        use_response_format: bool = True,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }
        request_timeout, request_budget, _effort = _request_options.get()
        if request_timeout is not None:
            kwargs["timeout"] = request_timeout
        if use_response_format:
            response_format = self._response_format(model_type)
            if response_format:
                kwargs["response_format"] = response_format
        limits = [limit for limit in (self.profile.max_tokens, request_budget) if limit is not None]
        if limits:
            if min(limits) <= 0:
                raise AIOutputTruncated("No generation budget remains for JSON repair.")
            kwargs["max_tokens"] = min(limits)
        kwargs.update(self._reasoning_kwargs())
        try:
            response = self._create_with_retry(kwargs)
        except AIOutputTruncated:
            retry_tokens = self._truncation_retry_tokens(kwargs.get("max_tokens"))
            record_truncation(
                role=_purpose_label.get(), provider=self.provider_name, model=self.model,
                budget=kwargs.get("max_tokens"), retry_budget=retry_tokens,
                next_step="caller" if single_request_active() else ("retry" if retry_tokens else "fail"),
            )
            if retry_tokens is None:
                raise
            # A caller that admits each physical request lets the transport
            # retry once at double the budget (owner policy): never a silently
            # cut answer.
            kwargs["max_tokens"] = retry_tokens
            timeout, _budget, effort = _request_options.get()
            _request_options.set((timeout, retry_tokens, effort))
            response = self._create_with_retry(kwargs)
        content = response.choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise CodexUnavailable(f"{self.provider_name} returned an empty response")
        return content.strip()

    def _truncation_retry_tokens(self, sent: Any) -> int | None:
        """The doubled ``max_tokens`` for this transport's own truncation retry, or None.

        Only where the caller allowed it (``truncation_retry_allowed``: it
        admits each physical request as it starts). None inside
        ``single_request()`` (the caller's loop owns the retry and its
        admission), under an owner-set budget, when no ``max_tokens`` was sent
        (the provider's own maximum was reached), or when the profile's
        ``max_tokens`` already bound the request (doubling would exceed the
        provider or profile maximum).
        """

        if single_request_active() or not truncation_retry_permitted() or not isinstance(sent, int) or sent <= 0:
            return None
        doubled = sent * TRUNCATION_RETRY_FACTOR
        ceiling = self.profile.max_tokens
        if isinstance(ceiling, int) and ceiling > 0:
            if sent >= ceiling:
                return None
            doubled = min(doubled, ceiling)
        return doubled

    def _create_with_retry(self, kwargs: dict[str, Any]) -> Any:
        request_timeout = _request_options.get()[0]
        deadline_seconds = request_timeout if request_timeout is not None else self.profile.timeout_seconds
        started = _monotonic()
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            attempt_kwargs = dict(kwargs)
            if deadline_seconds is not None:
                attempt_kwargs["timeout"] = max(_MIN_ATTEMPT_SECONDS, deadline_seconds - (_monotonic() - started))
            try:
                return self._send_once(attempt_kwargs)
            except _RequestFailed as failure:
                error = failure.error
            delay = self._retry_delay(error, attempt, started=started, deadline_seconds=deadline_seconds)
            if delay is None:
                logger.warning("AI provider %s (%s) request failed: %s", self.provider_name, self.model, error)
                raise CodexUnavailable(str(error)) from error
            logger.warning(
                "AI provider %s (%s) request failed with retryable error, retrying in %.1fs: %s",
                self.provider_name,
                self.model,
                delay,
                error,
            )
            _sleep(delay)
        raise AssertionError("unreachable: the final attempt either returns or raises")

    def _send_once(self, kwargs: dict[str, Any]) -> Any:
        """One physical request under its own receipt.

        Only an exception raised by the provider request becomes ``_RequestFailed``
        (a retry candidate). Anything the receipt observer raises, such as a job
        that lost its lease or was cancelled before the request started,
        propagates unchanged so the caller's control flow still sees it.
        """

        request_error: Exception | None = None
        with model_call(self, purpose="chat_request", prompt=kwargs.get("messages"), schema=kwargs.get("response_format"), budget=kwargs.get("max_tokens"), capture_payload=kwargs) as receipt:
            try:
                response = self._create_within_deadline(kwargs)
            except Exception as exc:
                request_error = exc
                receipt.update(status="failed", error_type=type(exc).__name__)
            else:
                # Meter before anything inspects the body: a truncated or
                # unparseable response was still paid for.
                self._meter_response(response)
                if getattr(response.choices[0], "finish_reason", None) == "length":
                    raise AIOutputTruncated(f"{self.provider_name} exhausted its output budget; increase the budget or reduce the window size.")
                return response
        raise _RequestFailed(request_error)

    def _create_within_deadline(self, kwargs: dict[str, Any]) -> Any:
        """The SDK request under its total deadline (``kwargs["timeout"]``), in
        this thread: every network operation is bounded by the deadline's
        remaining time (the deadline backend, above), so when this returns or
        raises the request's transport work is over. Past the deadline the
        request fails with :class:`TotalDeadlineExceeded`."""

        seconds = kwargs.get("timeout")
        if not self._enforce_deadline or not isinstance(seconds, (int, float)) or seconds <= 0:
            return self._client.chat.completions.create(**kwargs)
        deadline = _RequestDeadline(float(seconds))
        token = _active_deadline.set(deadline)
        try:
            return self._client.chat.completions.create(**kwargs)
        except Exception as exc:
            if deadline.passed() and isinstance(exc, self._connection_errors):
                raise TotalDeadlineExceeded(
                    f"{self.provider_name} ({self.model}) request reached its total deadline of "
                    f"{deadline.seconds:.1f}s and was cancelled") from exc
            raise
        finally:
            _active_deadline.reset(token)

    def _meter_response(self, response: Any) -> None:
        """Record usage on the receipt and the run, and spend the request budget."""

        report_call_usage(receipt_fields_from_chat_response(response))
        input_tokens, output_tokens = usage_from_chat_response(response)
        self.record_token_usage(input_tokens, output_tokens)
        timeout, budget, effort = _request_options.get()
        if budget is not None:
            content = response.choices[0].message.content or ""
            spent = output_tokens or max(1, (len(content) + 3) // 4)
            _request_options.set((timeout, max(0, budget - spent), effort))

    def _retry_delay(self, error: Exception, attempt: int, *, started: float, deadline_seconds: float | None) -> float | None:
        """Seconds to wait before the next attempt, or None to give up."""

        if single_request_active() or attempt >= _MAX_ATTEMPTS or not self._is_retryable(error):
            return None
        retry_after = _retry_after_seconds(error)
        if retry_after is not None:
            if retry_after > _RETRY_AFTER_CAP_SECONDS:
                return None
            delay = retry_after
        else:
            # Jitter keeps parallel inventory workers that failed together from
            # retrying in lockstep.
            ceiling = min(_BACKOFF_CAP_SECONDS, _BACKOFF_BASE_SECONDS * 2 ** (attempt - 1))
            delay = ceiling * (0.5 + 0.5 * _random())
        if deadline_seconds is not None:
            elapsed = _monotonic() - started
            if elapsed + delay + _MIN_ATTEMPT_SECONDS > deadline_seconds:
                return None
        return delay

    def _is_retryable(self, error: Exception) -> bool:
        if isinstance(error, self._connection_errors):
            return True
        status_code = getattr(error, "status_code", None)
        if not isinstance(status_code, int):
            return False
        return status_code in _RETRYABLE_STATUS_CODES or status_code >= 500

    def _response_format(self, model_type: type[BaseModel] | None) -> dict[str, Any] | None:
        # Consulted before the first turn to decide whether the schema must
        # ride in the prompt; a profile without response_format sends nothing
        # on the wire.
        configured = (getattr(self.profile, "response_format", None) or "").strip()
        if not configured:
            return None
        if configured == "json_schema":
            if model_type is None:
                return {"type": "json_object"}
            return {
                "type": "json_schema",
                "json_schema": {
                    "name": model_type.__name__,
                    "strict": True,
                    "schema": strict_output_schema(model_type),
                },
            }
        return {"type": configured}

    def _reasoning_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {}
        extra_body: dict[str, Any] = {}
        thinking = (self.profile.thinking or "").strip()
        if thinking:
            extra_body["thinking"] = {"type": thinking}
            effort = _request_options.get()[2] or self.profile.reasoning_effort
            if thinking != "disabled" and effort:
                kwargs["reasoning_effort"] = effort
        if extra_body:
            kwargs["extra_body"] = extra_body
        return kwargs

    def _default_headers(self) -> dict[str, str] | None:
        return None


class _RequestFailed(Exception):
    """The provider request itself failed; ``error`` is what it raised."""

    def __init__(self, error: Exception):
        super().__init__(str(error))
        self.error = error


def _retry_after_seconds(error: Exception) -> float | None:
    """The server's requested pause from ``retry-after-ms`` or ``Retry-After``.

    ``Retry-After`` may be delta-seconds or an HTTP date.
    """

    headers = getattr(getattr(error, "response", None), "headers", None)
    get_header = getattr(headers, "get", None)
    if not callable(get_header):
        return None
    for name, scale in (("retry-after-ms", 0.001), ("retry-after", 1.0)):
        try:
            return max(0.0, float(get_header(name)) * scale)
        except (TypeError, ValueError):
            continue
    parsed = email.utils.parsedate_tz(str(get_header("retry-after") or ""))
    if parsed is None:
        return None
    return max(0.0, email.utils.mktime_tz(parsed) - time.time())


def _prompt_schema(model_type: type[BaseModel]) -> dict[str, Any]:
    # The strict schema is the leaner one (no defaults/titles) and is what the
    # schema-carrying routes send; a plain BaseModel (media transcripts) has no
    # strict form, so its ordinary schema stands in.
    try:
        return strict_output_schema(model_type)
    except TypeError:
        return model_type.model_json_schema()


def _repair_prompt(text: str, model_type: type[BaseModel]) -> str:
    schema = json.dumps(model_type.model_json_schema(), sort_keys=True, ensure_ascii=False)
    return (
        "Repair the following model output into a JSON object that validates against "
        f"this JSON schema. Return only JSON.\n\nSchema:\n{schema}\n\nOutput:\n{text}"
    )
