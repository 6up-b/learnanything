"""Who a request comes from.

The device and surface of a request come from the authenticated token, carried
on the handler context, and never from request parameters. The phone host sets
``SidecarContext.request_origin`` around each call
(:meth:`SidecarContext.acting_as`); the desktop sidecar leaves it ``None``, which
means the desktop, so every desktop write and response is what it is without a phone host.

Four things read it:

* **provenance:** an attempt's ``entry_surface`` and an offer's or a binding's
  surface (:func:`practice_surface`, :func:`offer_surface`). A session's
  ``owner_device_id`` changes on handoff, so it never says which device made an
  attempt: the request does;
* **session ownership:** ``SidecarContext.origin_device_id``;
* **device eligibility:** :func:`device_class`;
* **desktop freshness:** :func:`host_mutation`.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps
from typing import Any

from learnloop.scheduling.device_eligibility import DESKTOP, PHONE, PHONE_PLAN
from learnloop_sidecar.errors import SidecarError

#: The surfaces the desktop has always recorded (the stores' own defaults).
DESKTOP_PRACTICE = "desktop_practice"
DESKTOP_QUEUE = "desktop_queue"
#: The surfaces of a phone request (its plan step records :func:`plan_surface`'s).
PHONE_PRACTICE = "phone_practice"
PHONE_QUEUE = "phone_queue"


@dataclass(frozen=True)
class RequestOrigin:
    """One authenticated caller: the paired device and the surface it runs."""

    device_id: str
    surface: str = PHONE
    #: A job the host accepted for this session: its acceptance checked the owner, in the
    #: transaction that committed the job, and a handoff since does not refuse it.
    #: Only the host's job worker sets it, from the accepted row; never a parameter.
    accepted_session_id: str | None = None
    #: The phone host's kill switch ``phone_probes`` (mobile.toml), which the host sets from its own
    #: config, never a parameter. False (an origin made without it): the phone serves no probes.
    phone_probes: bool = False
    #: The phone host's kill switch ``phone_reader`` (mobile.toml), set by the host from its own
    #: config, never a parameter. On, the phone's Reader takes the plan's reading blocks it can show, and the
    #: image, page and asset prompts whose targets the host serves. False: the phone has no Reader.
    phone_reader: bool = False
    #: The host's job this request runs as (``mobile_jobs.id``), set only by the
    #: host's job worker from the accepted row, never a parameter. An outbox intent's handler commits its rows and
    #: this job's receipt in one transaction (``phone_reader.once_per_job``), so a restart's re-run writes nothing
    #: twice. None for a short request and for the desktop.
    job_id: str | None = None

    def __post_init__(self) -> None:
        if not self.device_id or not self.device_id.strip():
            raise ValueError("A request origin names a device.")
        if self.surface != PHONE:
            raise ValueError(f"Unknown request surface {self.surface!r}.")


def device_class(origin: RequestOrigin | None) -> str:
    """The class the eligibility module asks about; None is the desktop."""

    return DESKTOP if origin is None else origin.surface


def phone_probes_on(origin: RequestOrigin | None) -> bool:
    """A phone origin serves and answers phone-eligible probes, diagnostic and generated follow-up
    ones, under the probe contract. The host's switch (``phone_probes``, from the successor mvp-0.54);
    switched off, the phone serves no probes. Never true for the desktop, whose serving doesn't change."""

    return origin is not None and bool(origin.phone_probes)


def phone_reader_on(origin: RequestOrigin | None) -> bool:
    """A phone origin whose host has its Reader on (``phone_reader``). Never the desktop."""

    return origin is not None and bool(origin.phone_reader)


def practice_surface(origin: RequestOrigin | None) -> str:
    """``entry_surface`` of an attempt and of a submission's binding."""

    return DESKTOP_PRACTICE if origin is None else PHONE_PRACTICE


def offer_surface(origin: RequestOrigin | None) -> str:
    """``entry_surface`` of a published scheduler offer."""

    return DESKTOP_QUEUE if origin is None else PHONE_QUEUE


def plan_surface(origin: RequestOrigin) -> str:
    """The surface a phone's plan step and its boundary decisions record. The
    desktop's plan decisions keep their own (``router.plan_log.SURFACE``); this is never asked
    for a None origin."""

    if origin is None:
        raise ValueError("The desktop's plan surface is the plan log's own.")
    return PHONE_PLAN


#: A refusal whose mutation committed all the same: the attempt is in, and only
#: the completion's receipt is missing (``practice._submission_committed``).
_COMMITTED_REFUSALS = frozenset({"submission_committed"})


def bump_for_host(ctx: Any) -> None:
    """Tell the desktop a host request changed what it shows.

    Attempts and session rows carry no revision of their own, so ``queue_revision``
    is what the desktop's poll sees. The mutation has committed by now: a failed
    bump is logged, never raised, because the learner's write stands. It stays
    owed on its own vault (``SidecarContext.host_bumps_owed``) and the host's next
    request on that vault pays it (:meth:`SidecarContext.acting_as`). Nothing else
    recovers it: the desktop's poll refetches on a token change or a reload, and a
    window's return only reads. A debt dies with the
    process, so the phone host bumps once at start, which moves the token. The
    desktop's own writes do not bump (no origin): its mutation wrappers
    invalidate.
    """

    if ctx.request_origin is None:
        return
    _vault, repository = ctx.require_vault()
    try:
        repository.bump_queue_revision()
    except sqlite3.Error:
        ctx.host_bumps_owed.add(ctx.vault_root)
        logging.getLogger(__name__).warning("host mutation committed; queue revision not bumped", exc_info=True)
    else:
        ctx.host_bumps_owed.discard(ctx.vault_root)


def host_mutation(handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
    """A handler whose committed work changes what the desktop shows.

    The shared operation is the one place the host and the desktop both go, so the
    bump is here and the phone host has nothing to remember: its job completions
    (``submit_*``, a clarification's regrade), a skip, a session start, an adopt or
    an end each bump once, after the handler's commit. A typed refusal changed
    nothing and does not bump. A long job with no RPC of its own would call
    :func:`bump_for_host` when it completes; none exists.
    """

    @wraps(handler)
    def wrapped(ctx: Any, params: Any) -> Any:
        try:
            result = handler(ctx, params)
        except SidecarError as error:
            if error.code in _COMMITTED_REFUSALS:
                bump_for_host(ctx)
            raise
        bump_for_host(ctx)
        return result

    return wrapped
