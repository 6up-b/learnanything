"""Read the historical kernel admission state for the open-world CLI gate."""

from __future__ import annotations

from typing import Any

from learnloop.db.repositories import Repository

DEFAULT_MODEL_VERSION = "kinship_heuristic_v1"

# Removing this registered value would change parameter manifests for existing vaults.
ADMISSION_MIN_DISCOUNT_SHIFT: float = 0.05


def model_row(repository: Repository, model_id: str) -> dict[str, Any] | None:
    with repository.connection() as connection:
        row = connection.execute(
            "SELECT * FROM familiarity_kernel_models WHERE id = ?", (model_id,)
        ).fetchone()
    return dict(row) if row is not None else None


def active_model_id(
    repository: Repository, *, version: str = DEFAULT_MODEL_VERSION
) -> str | None:
    with repository.connection() as connection:
        row = connection.execute(
            "SELECT id FROM familiarity_kernel_models WHERE version = ?", (version,)
        ).fetchone()
    return row["id"] if row is not None else None


def is_admitted(repository: Repository, *, model_id: str | None = None) -> bool:
    """True iff the kernel model has passed its sim admission gate
    (status ``simulation_validated``). This is the single predicate every consumer must
    check before consulting the feature."""

    if model_id is None:
        model_id = active_model_id(repository)
        if model_id is None:
            return False
    row = model_row(repository, model_id)
    return bool(row) and row["status"] == "simulation_validated"
