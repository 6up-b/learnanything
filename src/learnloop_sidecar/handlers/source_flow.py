"""Reader Workbench v3 RPCs for In-Text Flow Instruments & FormulaDAG (FI1–FI4).

Registers:
- ``source.flow.ensure_symbols``: polled background job extracting/caching
  ``source_symbol_defs`` + ``source_formula_dags`` for a section (short-circuits
  immediately on cache hit).
- ``source.flow.symbol_job``: non-blocking poll of an ``ensure_symbols`` job.
- ``source.flow.get_symbols``: instant cached read (<20ms) of section symbols,
  glosses, and FormulaDAGs with strict active cold-check veil filtering.
- ``source.flow.section_bridge``: PaperWeaver 1–2 line bridge grounded in
  demonstrated ``●`` LOs (cached in ``source_section_scaffolds``).
- ``source.flow.skim_facets``: Scim structural skim tags
  (``definition | core_claim | assumption | limit_or_counterexample``).
- ``source.flow.fluid_peek``: Fluid Documents inline interline peek resolver
  (veil-aware).
- ``source.flow.citesee_badges``: CiteSee inline ``○ / ◌ / ●`` personal
  provenance badge resolver (veil-aware).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from learnloop.ids import new_ulid
from learnloop.reader import flow_scaffolds as FS
from learnloop.reader import formula_dag as FD
from learnloop_sidecar import polled_jobs as PJ
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.registry import method

SOURCE_FLOW_RPCS: tuple[str, ...] = (
    "source.flow.ensure_symbols",
    "source.flow.symbol_job",
    "source.flow.get_symbols",
    "source.flow.section_bridge",
    "source.flow.skim_facets",
    "source.flow.fluid_peek",
    "source.flow.citesee_badges",
)

KIND = "source.flow.ensure_symbols"
_REGISTRY = "source_flow_symbol_jobs"
MAX_RUNNING_FLOW_JOBS = 4


class EnsureSymbolsInput(ParamsModel):
    extraction_id: str = Field(min_length=1, max_length=256)
    section_id: str = Field(min_length=1, max_length=256)
    request_id: str | None = Field(default=None, min_length=1, max_length=128)


class SymbolJobInput(ParamsModel):
    job_id: str = Field(min_length=1, max_length=128)


class GetSymbolsInput(ParamsModel):
    extraction_id: str = Field(min_length=1, max_length=256)
    section_id: str = Field(min_length=1, max_length=256)


class SectionBridgeInput(ParamsModel):
    extraction_id: str = Field(min_length=1, max_length=256)
    section_id: str = Field(min_length=1, max_length=256)


class SkimFacetsInput(ParamsModel):
    extraction_id: str = Field(min_length=1, max_length=256)
    section_id: str = Field(min_length=1, max_length=256)


class FluidPeekInput(ParamsModel):
    extraction_id: str = Field(min_length=1, max_length=256)
    target_span_id: str | None = Field(default=None, min_length=1, max_length=256)
    target_ref: str | None = Field(default=None, min_length=1, max_length=256)
    lo_id: str | None = Field(default=None, min_length=1, max_length=256)


class CiteSeeBadgesInput(ParamsModel):
    extraction_id: str = Field(min_length=1, max_length=256)
    section_id: str = Field(min_length=1, max_length=256)


def _jobs(ctx: SidecarContext) -> PJ.PolledJobs:
    return PJ.registry(ctx, _REGISTRY, running=MAX_RUNNING_FLOW_JOBS, remember_ids=False)


def _job_payload(job_id: str, state: dict[str, Any]) -> dict[str, Any]:
    status = state["status"]
    result = state["result"] if status == PJ.DONE else None
    error = state["error"] if status == PJ.FAILED else None
    return versioned(
        {
            "job_id": job_id,
            "status": status,
            "done": bool(state["finished"]) or status == PJ.EXPIRED,
            "result": result,
            "error": (
                None
                if error is None
                else {
                    "code": error.code,
                    "message": error.message,
                    "retryable": error.retryable,
                    "details": error.details,
                }
            ),
        }
    )


def _known_payload(known: PJ.PolledJob | PJ.Receipt) -> dict[str, Any]:
    if isinstance(known, PJ.PolledJob):
        return _job_payload(known.job_id, known.state())
    status = PJ.CANCELLED if known.status == PJ.CANCELLED else PJ.EXPIRED
    return _job_payload(
        known.job_id,
        {
            "status": status,
            "finished": True,
            "result": None,
            "error": None,
            "notes": known.notes,
        },
    )


@method("source.flow.ensure_symbols", EnsureSymbolsInput)
def source_flow_ensure_symbols(ctx: SidecarContext, params: EnsureSymbolsInput) -> dict[str, Any]:
    """Ensure symbol definitions and FormulaDAGs exist for a section (polled job on miss)."""
    _vault, repository = ctx.require_vault()
    jobs = _jobs(ctx)
    vault_k = PJ.vault_key(ctx)
    job_id = params.request_id or f"sflow_{new_ulid()}"
    request_key = {"extraction_id": params.extraction_id, "section_id": params.section_id}

    if params.request_id is not None:
        known = jobs.known(vault_k, params.request_id)
        if known is not None:
            if known.request_key != request_key:
                raise SidecarError(
                    "request_reused",
                    "That request id was already used for another section.",
                    details={"request_id": params.request_id},
                )
            return _known_payload(known)

    # Fast path: if already cached, return done immediately without spawning a thread.
    cached_check = FD.get_section_symbols_and_dags(
        repository, params.extraction_id, params.section_id, apply_veil=True
    )
    if cached_check["cached"]:
        return versioned(
            {
                "job_id": job_id,
                "status": PJ.DONE,
                "done": True,
                "result": cached_check,
                "error": None,
            }
        )

    def work(_job: PJ.PolledJob) -> dict[str, Any]:
        return FD.ensure_section_symbols_and_dags(
            repository,
            params.extraction_id,
            params.section_id,
            apply_veil=True,
        )

    job = jobs.start(
        ctx,
        kind=KIND,
        job_id=job_id,
        work=work,
        request_key=request_key,
        supersede_key=f"{params.extraction_id}:{params.section_id}",
    )
    return _job_payload(job.job_id, job.state())


@method("source.flow.symbol_job", SymbolJobInput)
def source_flow_symbol_job(ctx: SidecarContext, params: SymbolJobInput) -> dict[str, Any]:
    """Non-blocking poll of a ``source.flow.ensure_symbols`` job."""
    ctx.require_vault()
    known = _jobs(ctx).known(PJ.vault_key(ctx), params.job_id)
    if known is None:
        raise SidecarError(
            "job_not_found",
            "That symbol extraction job is no longer running.",
            details={"job_id": params.job_id},
        )
    return _known_payload(known)


@method("source.flow.get_symbols", GetSymbolsInput)
def source_flow_get_symbols(ctx: SidecarContext, params: GetSymbolsInput) -> dict[str, Any]:
    """Instant cached read of symbols, glosses, and FormulaDAGs for an active section."""
    _vault, repository = ctx.require_vault()
    data = FD.get_section_symbols_and_dags(
        repository,
        params.extraction_id,
        params.section_id,
        apply_veil=True,
    )
    return versioned(data)


@method("source.flow.section_bridge", SectionBridgeInput)
def source_flow_section_bridge(ctx: SidecarContext, params: SectionBridgeInput) -> dict[str, Any]:
    """Return cached or freshly built PaperWeaver bridge for a section."""
    vault, repository = ctx.require_vault()
    data = FS.get_or_build_section_bridge(
        repository,
        params.extraction_id,
        params.section_id,
        vault=vault,
        apply_veil=True,
    )
    return versioned(data)


@method("source.flow.skim_facets", SkimFacetsInput)
def source_flow_skim_facets(ctx: SidecarContext, params: SkimFacetsInput) -> dict[str, Any]:
    """Return cached or freshly extracted Scim faceted skim tags for a section."""
    _vault, repository = ctx.require_vault()
    data = FS.get_or_build_skim_facets(
        repository,
        params.extraction_id,
        params.section_id,
        apply_veil=True,
    )
    return versioned(data)


@method("source.flow.fluid_peek", FluidPeekInput)
def source_flow_fluid_peek(ctx: SidecarContext, params: FluidPeekInput) -> dict[str, Any]:
    """Resolve an inline Fluid Documents peek for a span or cross-reference (veil-aware)."""
    vault, repository = ctx.require_vault()
    if not params.target_span_id and not params.target_ref:
        raise SidecarError(
            "invalid_params",
            "fluid_peek requires target_span_id or target_ref.",
        )
    data = FS.resolve_fluid_peek(
        repository,
        params.extraction_id,
        target_span_id=params.target_span_id,
        target_ref=params.target_ref,
        lo_id=params.lo_id,
        vault=vault,
        apply_veil=True,
    )
    return versioned(data)


@method("source.flow.citesee_badges", CiteSeeBadgesInput)
def source_flow_citesee_badges(ctx: SidecarContext, params: CiteSeeBadgesInput) -> dict[str, Any]:
    """Resolve CiteSee inline personal provenance badges for a section (veil-aware)."""
    vault, repository = ctx.require_vault()
    data = FS.resolve_citesee_badges(
        repository,
        params.extraction_id,
        params.section_id,
        vault=vault,
        apply_veil=True,
    )
    return versioned(data)


__all__ = ["SOURCE_FLOW_RPCS"]
