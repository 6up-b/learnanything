"""Knowledge Map Transparency v3 RPCs (spec §5 KM, §9, WB3-6).

Strictly display-only, pure deterministic SQL/replay queries, zero model calls.
Registers:
- ``knowledge_map.progress_summary``
- ``knowledge_map.delta_snapshot``
- ``knowledge_map.capability_receipts``
- ``knowledge_map.dependency_cone``
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from pydantic import Field, model_validator

from learnloop.curriculum.knowledge_map_transparency import (
    capability_receipts,
    delta_snapshot,
    dependency_cone,
    progress_summary,
)
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, versioned
from learnloop_sidecar.registry import method

#: Every RPC this module registers.
KNOWLEDGE_MAP_V3_RPCS: tuple[str, ...] = (
    "knowledge_map.progress_summary",
    "knowledge_map.delta_snapshot",
    "knowledge_map.capability_receipts",
    "knowledge_map.dependency_cone",
)


class ProgressSummaryInput(ParamsModel):
    days: int = Field(default=7, ge=1, le=365)
    limit: int = Field(default=4, ge=1, le=20)


class DeltaSnapshotInput(ParamsModel):
    window_days: int = Field(default=7, ge=1, le=365)


class CapabilityReceiptsInput(ParamsModel):
    facet_or_lo_id: str | None = Field(default=None, min_length=1)
    target_id: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _require_target(self) -> CapabilityReceiptsInput:
        if not self.facet_or_lo_id and not self.target_id:
            raise ValueError("facet_or_lo_id (or target_id) is required")
        return self

    @property
    def resolved_id(self) -> str:
        return str(self.facet_or_lo_id or self.target_id)


class DependencyConeInput(ParamsModel):
    lo_id: str = Field(min_length=1)


def certified_since(vault: Any, repository: Any) -> Callable[[str, Iterable[str]], dict[str, dict[str, Any]]]:
    """Certification crossings as the knowledge map and the wrap-up read them: the LOs demonstrated now that were not
    at ``after``, each dated by its certifying attempt, from a replay of the grading ledger as it stood
    (``reader.recap.demonstrated_since``), never from a ledger cell's last update."""

    from learnloop.reader.recap import demonstrated_since

    def read(after: str, lo_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
        rows = demonstrated_since(vault, repository, list(lo_ids), after=after)
        return {str(row["learning_object_id"]): row for row in rows}

    return read


@method("knowledge_map.progress_summary", ProgressSummaryInput)
def knowledge_map_progress_summary_handler(
    ctx: SidecarContext, params: ProgressSummaryInput
) -> dict[str, Any]:
    """Return ``Recently Moved to ●`` strip items and pending cold check count."""

    vault, repository = ctx.require_vault()
    with repository.connection() as connection:
        result = progress_summary(connection, days=params.days, vault=vault, limit=params.limit,
                                  certified_since=certified_since(vault, repository))
    return versioned(result)


@method("knowledge_map.delta_snapshot", DeltaSnapshotInput)
def knowledge_map_delta_snapshot_handler(
    ctx: SidecarContext, params: DeltaSnapshotInput
) -> dict[str, Any]:
    """Return before-depth at ``now - window_days`` vs. current depth per facet and LO."""

    vault, repository = ctx.require_vault()
    with repository.connection() as connection:
        result = delta_snapshot(connection, window_days=params.window_days, vault=vault,
                                certified_since=certified_since(vault, repository))
    return versioned(result)


@method("knowledge_map.capability_receipts", CapabilityReceiptsInput)
def knowledge_map_capability_receipts_handler(
    ctx: SidecarContext, params: CapabilityReceiptsInput
) -> dict[str, Any]:
    """Return ordered capability receipt timeline for a facet or learning object."""

    vault, repository = ctx.require_vault()
    with repository.connection() as connection:
        result = capability_receipts(connection, params.resolved_id, vault=vault,
                                     certified_since=certified_since(vault, repository))
    return versioned(result)


@method("knowledge_map.dependency_cone", DependencyConeInput)
def knowledge_map_dependency_cone_handler(
    ctx: SidecarContext, params: DependencyConeInput
) -> dict[str, Any]:
    """Return upstream prerequisite cone and downstream unlock cone IDs."""

    vault, repository = ctx.require_vault()
    with repository.connection() as connection:
        result = dependency_cone(connection, params.lo_id, vault=vault)
    return versioned(result)
