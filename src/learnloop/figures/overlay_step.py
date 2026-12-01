"""Companion "Test My Step" learner overlay for Show Me / Marimo figures (WB3 DA8).

Evaluates a learner's expression (through the safe ``learnloop.figures.grammar`` parser,
zero ``eval``/``exec``) OR parameter overrides against a ``Show Me`` / ``InteractiveFigureSpecV1``
figure spec and emits an amber-dashed overlay series directly comparable to the ground-truth curve.

Strictly help only — never writes attempts, FSRS, mastery, or certification.
"""

from __future__ import annotations

import math
import uuid
from collections.abc import Mapping
from typing import Any

from learnloop.figures import grammar as G
from learnloop.figures import spec as F

AMBER_DASHED_STYLE: dict[str, Any] = {
    "stroke": "#d97706",
    "stroke_dasharray": "6 4",
    "stroke_width": 2.25,
    "opacity": 0.95,
    "role": "learner_step_overlay",
}


class OverlayStepError(ValueError):
    """Raised when a learner step expression or parameter override cannot be plotted."""


def _compile_figure(figure_spec: F.CompiledFigure | Mapping[str, Any] | str) -> F.CompiledFigure:
    if isinstance(figure_spec, F.CompiledFigure):
        return figure_spec
    try:
        return F.parse_spec(figure_spec)
    except F.SpecError as exc:
        raise OverlayStepError(f"Invalid figure spec: {exc}") from exc


def _resolve_target_panel(compiled: F.CompiledFigure, panel_index: int) -> tuple[int, F.CompiledPanel]:
    if 0 <= panel_index < len(compiled.panels):
        candidate = compiled.panels[panel_index]
        if candidate.kind in ("function_plot", "pmf_bars"):
            return panel_index, candidate
    for idx, panel in enumerate(compiled.panels):
        if panel.kind in ("function_plot", "pmf_bars"):
            return idx, panel
    raise OverlayStepError("Figure has no function_plot or pmf_bars panel to overlay onto.")


def _sample_expression(
    node: G.Node,
    *,
    var_name: str,
    xs: list[float],
    env: Mapping[str, float],
    definitions: Mapping[str, G.Node],
) -> list[float | None]:
    scope = dict(env)
    ys: list[float | None] = []
    for x_val in xs:
        scope[var_name] = float(x_val)
        value = G.evaluate(node, scope, definitions)
        ys.append(G.canonical(value) if math.isfinite(value) else None)
    return ys


def build_learner_step_overlay(
    expression_or_params: str | Mapping[str, Any],
    figure_spec: F.CompiledFigure | Mapping[str, Any] | str,
    *,
    label: str = "Your step",
    panel_index: int = 0,
    parameters: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Produce an amber-dashed overlay series for a learner's expression or parameter estimate.

    Parameters
    ----------
    expression_or_params:
        Either a math expression string parsed by :mod:`learnloop.figures.grammar` (e.g.
        ``"x^2 - 1"``), or a mapping of parameter overrides (e.g. ``{"mu": 1.0, "sigma": 0.5}``
        or ``{"expression": "x^2", "params": {"a": 2}}``).
    figure_spec:
        A :class:`CompiledFigure`, JSON string, or raw ``ifs-v1`` dict.
    """

    compiled = _compile_figure(figure_spec)
    idx, panel = _resolve_target_panel(compiled, panel_index)
    env = compiled.defaults
    if parameters:
        for k, v in parameters.items():
            if k in env:
                env[k] = float(v)

    expression: str | None = None
    param_overrides: dict[str, float] = {}
    if isinstance(expression_or_params, str):
        expression = expression_or_params.strip()
        if not expression:
            raise OverlayStepError("Learner expression must not be empty.")
    elif isinstance(expression_or_params, Mapping):
        if "expression" in expression_or_params and expression_or_params["expression"] is not None:
            expression = str(expression_or_params["expression"]).strip()
        raw_params = (
            expression_or_params.get("params")
            if isinstance(expression_or_params.get("params"), Mapping)
            else {k: v for k, v in expression_or_params.items() if k != "expression"}
        )
        for key, raw_val in raw_params.items():
            if key not in env:
                raise OverlayStepError(f"Unknown figure parameter {key!r}.")
            val = float(raw_val)
            if not math.isfinite(val):
                raise OverlayStepError(f"Parameter {key!r} must be finite.")
            param_overrides[key] = val
            env[key] = val
        if not expression and not param_overrides:
            raise OverlayStepError("Provide either a learner expression or at least one parameter override.")
    else:
        raise OverlayStepError("expression_or_params must be a string expression or parameter mapping.")

    if panel.kind == "function_plot":
        axis = panel.model.x
        xs = F.plot_xs(axis)
    else:
        axis = panel.model.k
        xs = F.bar_ks(axis)
    var_name = axis.var

    if expression:
        try:
            node = G.parse(expression)
            allowed = frozenset(set(env) | {var_name} | set(compiled.variables))
            G.check_names(node, known=allowed, definitions=compiled.definitions)
        except G.GrammarError as exc:
            raise OverlayStepError(f"Could not parse learner expression: {exc}") from exc
        missing = F.expanded_free(node, compiled.definitions) - (set(env) | {var_name})
        if missing:
            raise OverlayStepError(f"Expression references unknown symbol(s): {', '.join(sorted(missing))}")
        ys = _sample_expression(node, var_name=var_name, xs=xs, env=env, definitions=compiled.definitions)
        overlay_kind = "expression"
    else:
        primary_node = panel.nodes["series"][0]
        ys = _sample_expression(primary_node, var_name=var_name, xs=xs, env=env, definitions=compiled.definitions)
        overlay_kind = "parameters"

    finite_count = sum(1 for y in ys if y is not None)
    clean_label = " ".join(str(label or "Your step").split())[:80] or "Your step"

    return {
        "overlay_id": f"ovl_{uuid.uuid4().hex[:12]}",
        "label": clean_label,
        "kind": overlay_kind,
        "panel_index": idx,
        "panel_kind": panel.kind,
        "x_var": var_name,
        "xs": xs,
        "ys": ys,
        "finite_count": finite_count,
        "style": dict(AMBER_DASHED_STYLE),
        "expression": expression,
        "parameter_overrides": param_overrides or None,
        "help_only": True,
        "certification_eligible": False,
    }


__all__ = [
    "AMBER_DASHED_STYLE",
    "OverlayStepError",
    "build_learner_step_overlay",
]
