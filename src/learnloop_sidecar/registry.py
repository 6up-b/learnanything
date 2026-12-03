from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from learnloop_sidecar.dto import EmptyParams, ParamsModel


Handler = Callable[[Any, ParamsModel], dict[str, Any] | None]

#: The parameters that name a practice item a method acts on.
ITEM_ID_FIELDS = ("practice_item_id", "item_id")


@dataclass(frozen=True)
class MethodSpec:
    name: str
    params_model: type[ParamsModel]
    handler: Handler


METHOD_REGISTRY: dict[str, MethodSpec] = {}


def _item_door(name: str, handler: Handler) -> Handler:
    """``handler`` behind the delayed-check refusal (``serving.refuse_withheld_delayed_check``): a method that takes an
    item id is refused a lesson's delayed check whose question no door shows yet, unless it is one of the methods
    open to it, before anything it does. Every host dispatches through the registry, so no handler needs a rule of
    its own and a method added later starts refused."""

    @functools.wraps(handler)
    def guarded(ctx: Any, params: ParamsModel) -> dict[str, Any] | None:
        from learnloop_sidecar.serving import refuse_withheld_delayed_check

        refuse_withheld_delayed_check(ctx, name, params)
        return handler(ctx, params)

    guarded.refuses_withheld_delayed_checks = True  # type: ignore[attr-defined]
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
        takes_item = any(field in getattr(params_model, "model_fields", {}) for field in ITEM_ID_FIELDS)
        METHOD_REGISTRY[name] = MethodSpec(name=name, params_model=params_model,
                                           handler=_item_door(name, handler) if takes_item else handler)
        return handler

    return register
