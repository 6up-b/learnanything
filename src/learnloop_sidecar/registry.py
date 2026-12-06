from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from learnloop_sidecar.assessment_doors import ATTEMPT_ID_FIELDS, ITEM_ID_FIELDS, refuse_held_attempt, refuse_held_item
from learnloop_sidecar.check_door import door as check_door
from learnloop_sidecar.dto import EmptyParams, ParamsModel


Handler = Callable[[Any, ParamsModel], dict[str, Any] | None]


@dataclass(frozen=True)
class MethodSpec:
    name: str
    params_model: type[ParamsModel]
    handler: Handler


METHOD_REGISTRY: dict[str, MethodSpec] = {}


def _held_door(name: str, handler: Handler, *, items: bool, attempts: bool) -> Handler:
    """``handler`` behind the held-item door (``assessment_doors``): a method that takes an item id is refused an
    item an assessment holds (an exam item, a lesson's delayed check until it is answered) unless it administers it,
    and one that takes an attempt id is refused an attempt on such an item unless it shows only the learner's own
    submission, before anything it does. Every host dispatches through the registry, so no handler needs a rule of
    its own and a method added later starts refused."""

    @functools.wraps(handler)
    def guarded(ctx: Any, params: ParamsModel) -> dict[str, Any] | None:
        if items:
            refuse_held_item(ctx, name, params)
        if attempts:
            refuse_held_attempt(ctx, name, params)
        return handler(ctx, params)

    guarded.refuses_held_items = items  # type: ignore[attr-defined]
    guarded.refuses_held_attempts = attempts  # type: ignore[attr-defined]
    return guarded


def method(name: str, params_model: type[ParamsModel] = EmptyParams) -> Callable[[Handler], Handler]:
    def register(handler: Handler) -> Handler:
        existing = METHOD_REGISTRY.get(name)
        if existing is not None:
            existing_name = f"{existing.handler.__module__}.{existing.handler.__qualname__}"
            replacement_name = f"{handler.__module__}.{handler.__qualname__}"
            raise RuntimeError(
                f"Duplicate sidecar method {name!r}: {replacement_name} would replace "
                f"{existing_name}."
            )
        fields = getattr(params_model, "model_fields", {})
        takes_item = any(field in fields for field in ITEM_ID_FIELDS)
        takes_attempt = any(field in fields for field in ATTEMPT_ID_FIELDS)
        # The check's door runs inside the held-item door: a held item is refused in its own words first.
        checked = check_door(name, handler)
        guarded = (_held_door(name, checked, items=takes_item, attempts=takes_attempt)
                   if takes_item or takes_attempt else checked)
        METHOD_REGISTRY[name] = MethodSpec(name=name, params_model=params_model, handler=guarded)
        return handler

    return register
