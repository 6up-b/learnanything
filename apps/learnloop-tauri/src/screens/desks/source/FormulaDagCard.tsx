// Interactive inline paper-token SVG + KaTeX FormulaDAG mirroring wigglystuff.FormulaDAG (WB3 FI1).
// Base formulas sit on row 0 at the top; dependent formulas cascade downward by topological depth.
// \use{name} edges share producer color coding; hover highlights upstream ancestors (amber) and
// downstream dependents (cyan/ink); veiled nodes mask all tex/symbol/label with zero leakage.

import { useMemo, useState } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { deskEventBus } from "../deskEventBus";
import type { ReadinessStatus } from "./SymbolGlossPopover";

export interface FormulaDagNodeSpec {
  id?: string;
  tex: string;
  symbol: string;
  label: string;
  definingSpanId?: string | null;
  defining_span_id?: string | null;
  loId?: string | null;
  lo_id?: string | null;
  row: number;
  color?: { light: string; dark: string };
  uses?: string[];
  tangles?: string[];
  notesUsed?: string[];
  notes_used?: string[];
  readiness?: ReadinessStatus;
  veiled?: boolean;
}

export interface FormulaDagEdge {
  from: string;
  to: string;
  role?: string;
}

export interface FormulaDagPayload {
  dagId?: string;
  rootSpanId?: string | null;
  root_span_id?: string | null;
  title?: string;
  formulas: Record<string, FormulaDagNodeSpec>;
  layers: string[][];
  edges: FormulaDagEdge[];
  notes?: Record<string, string>;
  parameters?: Record<string, { value: number; min_value?: number; max_value?: number; step?: number }>;
  rootVeiled?: boolean;
  root_veiled?: boolean;
}

const READINESS_DOT: Record<ReadinessStatus, { dot: string; color: string }> = {
  demonstrated: { dot: "●", color: COLOR.green },
  in_progress: { dot: "◌", color: COLOR.amber },
  unread: { dot: "○", color: COLOR.textDim },
  veiled: { dot: "·", color: COLOR.textFaint },
};

const NODE_WIDTH = 220;
const NODE_HEIGHT = 76;
const H_GAP = 28;
const V_GAP = 42;
const PAD_X = 16;
const PAD_Y = 14;

/** Expand \use{name}, \note{name}{body}, and \tangle{name} into clean KaTeX for inline display. */
function renderableTex(
  tex: string,
  formulas: Record<string, FormulaDagNodeSpec>,
  parameters?: FormulaDagPayload["parameters"],
  liveValues?: Record<string, number | string>,
): string {
  // Replace \use{producer} with producer's symbol (or veiled placeholder if producer is veiled).
  let out = tex.replace(/\\use\{([^}]+)\}/g, (_m, rawName: string) => {
    const key = rawName.trim();
    const prod = formulas[key];
    if (!prod) return key;
    if (prod.veiled) return "\\bullet";
    return prod.symbol || key;
  });
  // Unwrap \note{name}{body} -> body.
  out = out.replace(/\\note\{[A-Za-z][A-Za-z0-9_-]*\}\{([^{}]*)\}/g, "$1");
  // Replace \tangle{param} with live value or configured parameter value.
  out = out.replace(/\\tangle\{([A-Za-z][A-Za-z0-9_-]*)\}/g, (_m, name: string) => {
    if (liveValues && liveValues[name] !== undefined) return String(liveValues[name]);
    const param = parameters?.[name];
    if (param && param.value !== undefined) return String(param.value);
    return name;
  });
  return out;
}

function collectReachable(
  start: string,
  edges: FormulaDagEdge[],
  direction: "upstream" | "downstream",
): Set<string> {
  const adj = new Map<string, string[]>();
  for (const edge of edges) {
    const [a, b] = direction === "upstream" ? [edge.to, edge.from] : [edge.from, edge.to];
    const list = adj.get(a) ?? [];
    list.push(b);
    adj.set(a, list);
  }
  const visited = new Set<string>();
  const stack = [start];
  while (stack.length > 0) {
    const cur = stack.pop()!;
    for (const next of adj.get(cur) ?? []) {
      if (!visited.has(next)) {
        visited.add(next);
        stack.push(next);
      }
    }
  }
  return visited;
}

export function FormulaDagCard({
  dag,
  extractionId,
  liveValues,
  onPeek,
  onAskCompanion,
  onClose,
}: {
  dag: FormulaDagPayload;
  extractionId?: string | null;
  liveValues?: Record<string, number | string>;
  onPeek?: (nodeId: string, node: FormulaDagNodeSpec) => void;
  onAskCompanion?: (nodeId: string, node: FormulaDagNodeSpec) => void;
  onClose?: () => void;
}) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeNote, setActiveNote] = useState<{ key: string; text: string } | null>(null);

  const rootVeiled = Boolean(dag.rootVeiled ?? dag.root_veiled);
  const activeId = hoveredId ?? selectedId;

  const { upstream, downstream } = useMemo(() => {
    if (!activeId) return { upstream: new Set<string>(), downstream: new Set<string>() };
    return {
      upstream: collectReachable(activeId, dag.edges, "upstream"),
      downstream: collectReachable(activeId, dag.edges, "downstream"),
    };
  }, [activeId, dag.edges]);

  // Compute deterministic pixel coordinates for the SVG edge layer & cards.
  const layout = useMemo(() => {
    const layers = dag.layers.length > 0 ? dag.layers : [Object.keys(dag.formulas)];
    const maxCols = Math.max(1, ...layers.map((row) => row.length));
    const totalWidth = PAD_X * 2 + maxCols * NODE_WIDTH + Math.max(0, maxCols - 1) * H_GAP;
    const totalHeight = PAD_Y * 2 + layers.length * NODE_HEIGHT + Math.max(0, layers.length - 1) * V_GAP;

    const coords = new Map<string, { x: number; y: number; row: number }>();
    layers.forEach((rowNames, rowIndex) => {
      const rowWidth = rowNames.length * NODE_WIDTH + Math.max(0, rowNames.length - 1) * H_GAP;
      const startX = (totalWidth - rowWidth) / 2;
      const y = PAD_Y + rowIndex * (NODE_HEIGHT + V_GAP);
      rowNames.forEach((name, colIndex) => {
        coords.set(name, { x: startX + colIndex * (NODE_WIDTH + H_GAP), y, row: rowIndex });
      });
    });

    return { layers, coords, totalWidth, totalHeight };
  }, [dag.formulas, dag.layers]);

  const handleHover = (name: string | null) => {
    setHoveredId(name);
    if (!name) {
      deskEventBus.emit("elastic:clear", { source: "formula_dag" });
      return;
    }
    const node = dag.formulas[name];
    if (!node || node.veiled || rootVeiled) return;
    deskEventBus.emit("elastic:highlight", {
      symbol: node.symbol,
      extractionId: extractionId ?? null,
      spanId: node.definingSpanId ?? node.defining_span_id ?? null,
      source: "formula_dag",
    });
  };

  const handleSelect = (name: string) => {
    setSelectedId((prev) => (prev === name ? null : name));
    const node = dag.formulas[name];
    if (!node || node.veiled || rootVeiled) return;
    deskEventBus.emit("flow:symbolLookup", {
      symbolLatex: node.symbol,
      shortGloss: node.label,
      dagNodeId: name,
      extractionId: extractionId ?? null,
      spanId: node.definingSpanId ?? node.defining_span_id ?? null,
    });
  };

  return (
    <section
      aria-label={rootVeiled ? "formula map veiled during cold check" : `formula map: ${dag.title ?? "Equation dependencies"}`}
      data-formula-dag=""
      data-root-veiled={rootVeiled ? "true" : "false"}
      style={{
        margin: "8px 0 12px 0",
        padding: "10px 12px",
        background: COLOR.bgElev,
        border: `1px solid ${COLOR.border}`,
        borderRadius: 4,
        fontFamily: FONT_MONO,
        fontSize: 11,
        color: COLOR.text,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 8,
          gap: 8,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ color: COLOR.amber, fontWeight: 600 }}>◇ formula map</span>
          <span style={{ color: COLOR.textDim }}>
            {rootVeiled ? "veiled during cold check" : (dag.title ?? "equation dependencies")}
          </span>
          {activeId ? (
            <span data-dag-trace-legend="" style={{ fontSize: 10, color: COLOR.textDim }}>
              <span style={{ color: COLOR.amber }}>↑ {upstream.size} upstream</span>
              {" · "}
              <span style={{ color: COLOR.cyan }}>↓ {downstream.size} downstream</span>
            </span>
          ) : null}
        </div>
        {onClose ? (
          <button
            type="button"
            aria-label="Collapse the formula map"
            onClick={onClose}
            style={{
              border: 0,
              background: "transparent",
              color: COLOR.textDim,
              fontFamily: FONT_MONO,
              fontSize: 11,
              cursor: "pointer",
            }}
          >
            close ×
          </button>
        ) : null}
      </div>

      {/* Topological rows with SVG curved dependency edges */}
      <div style={{ position: "relative", overflowX: "auto", paddingBottom: 4 }}>
        <div
          style={{
            position: "relative",
            width: layout.totalWidth,
            height: layout.totalHeight,
            minWidth: "100%",
          }}
        >
          <svg
            aria-hidden="true"
            width={layout.totalWidth}
            height={layout.totalHeight}
            style={{ position: "absolute", inset: 0, pointerEvents: "none", overflow: "visible" }}
          >
            {dag.edges.map((edge) => {
              const src = layout.coords.get(edge.from);
              const dst = layout.coords.get(edge.to);
              if (!src || !dst) return null;
              const x1 = src.x + NODE_WIDTH / 2;
              const y1 = src.y + NODE_HEIGHT;
              const x2 = dst.x + NODE_WIDTH / 2;
              const y2 = dst.y;
              const midY = (y1 + y2) / 2;
              const prod = dag.formulas[edge.from];
              const isHighlighted =
                !activeId ||
                (activeId === edge.to && upstream.has(edge.from)) ||
                (activeId === edge.from && downstream.has(edge.to)) ||
                (upstream.has(edge.to) && upstream.has(edge.from)) ||
                (downstream.has(edge.from) && downstream.has(edge.to));
              const stroke =
                activeId && (edge.to === activeId || upstream.has(edge.to))
                  ? COLOR.amber
                  : activeId && (edge.from === activeId || downstream.has(edge.from))
                    ? COLOR.cyan
                    : prod?.color?.dark ?? COLOR.borderStrong;
              return (
                <path
                  key={`${edge.from}->${edge.to}`}
                  data-dag-edge={`${edge.from}->${edge.to}`}
                  d={`M ${x1} ${y1} C ${x1} ${midY}, ${x2} ${midY}, ${x2} ${y2}`}
                  fill="none"
                  stroke={stroke}
                  strokeWidth={isHighlighted && activeId ? 2 : 1.3}
                  strokeOpacity={isHighlighted ? 0.85 : 0.2}
                />
              );
            })}
          </svg>

          {layout.layers.map((rowNames, rowIndex) =>
            rowNames.map((name) => {
              const node = dag.formulas[name];
              const pos = layout.coords.get(name);
              if (!node || !pos) return null;
              const isVeiled = rootVeiled || Boolean(node.veiled);
              const isFocused = activeId === name;
              const isUpstream = upstream.has(name);
              const isDownstream = downstream.has(name);
              const dimmed = Boolean(activeId && !isFocused && !isUpstream && !isDownstream);
              const status: ReadinessStatus = isVeiled ? "veiled" : (node.readiness ?? "unread");
              const readiness = READINESS_DOT[status];
              const accent = isUpstream
                ? COLOR.amber
                : isDownstream
                  ? COLOR.cyan
                  : node.color?.dark ?? COLOR.borderStrong;
              const noteKeys = node.notesUsed ?? node.notes_used ?? [];
              const liveVal = !isVeiled && liveValues ? liveValues[name] : undefined;
              const displayTex = isVeiled ? "" : renderableTex(node.tex, dag.formulas, dag.parameters, liveValues);

              return (
                <div
                  key={name}
                  data-dag-node={name}
                  data-dag-row={rowIndex}
                  data-dag-veiled={isVeiled ? "true" : "false"}
                  data-dag-relation={
                    isFocused ? "focused" : isUpstream ? "upstream" : isDownstream ? "downstream" : "neutral"
                  }
                  tabIndex={0}
                  onMouseEnter={() => handleHover(name)}
                  onMouseLeave={() => handleHover(null)}
                  onFocus={() => handleHover(name)}
                  onBlur={() => handleHover(null)}
                  onClick={() => handleSelect(name)}
                  style={{
                    position: "absolute",
                    left: pos.x,
                    top: pos.y,
                    width: NODE_WIDTH,
                    minHeight: NODE_HEIGHT,
                    padding: "6px 8px",
                    boxSizing: "border-box",
                    background: COLOR.bg,
                    borderLeft: `1px solid ${isFocused || isUpstream || isDownstream ? accent : COLOR.border}`,
                    borderRight: `1px solid ${isFocused || isUpstream || isDownstream ? accent : COLOR.border}`,
                    borderBottom: `1px solid ${isFocused || isUpstream || isDownstream ? accent : COLOR.border}`,
                    borderTop: `3px solid ${accent}`,
                    borderRadius: 4,
                    opacity: dimmed ? 0.35 : 1,
                    transition: "opacity 120ms ease, border-color 120ms ease",
                    cursor: "pointer",
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "space-between",
                    gap: 4,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                    <span
                      style={{
                        color: isVeiled ? COLOR.textFaint : COLOR.textDim,
                        fontSize: 10,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      <span style={{ color: readiness.color, marginRight: 4 }}>{readiness.dot}</span>
                      {isVeiled ? "veiled during cold check" : node.label}
                    </span>
                    {liveVal !== undefined ? (
                      <span
                        data-dag-live-value={name}
                        style={{
                          fontSize: 10,
                          color: COLOR.green,
                          background: COLOR.washGreen,
                          padding: "0 4px",
                          borderRadius: 2,
                          whiteSpace: "nowrap",
                        }}
                      >
                        = {String(liveVal)}
                      </span>
                    ) : null}
                  </div>

                  <div style={{ fontSize: 11, overflowX: "auto", whiteSpace: "nowrap" }}>
                    {isVeiled ? (
                      <span style={{ color: COLOR.textFaint, fontStyle: "italic" }}>•••</span>
                    ) : (
                      <MarkdownMath value={`$${displayTex}$`} />
                    )}
                  </div>

                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 4, flexWrap: "wrap" }}>
                      {!isVeiled &&
                        noteKeys.map((nKey) => {
                          const noteText = dag.notes?.[nKey];
                          if (!noteText) return null;
                          return (
                            <button
                              key={nKey}
                              type="button"
                              title={noteText}
                              data-dag-note={nKey}
                              onClick={(e) => {
                                e.stopPropagation();
                                setActiveNote((cur) => (cur?.key === nKey ? null : { key: nKey, text: noteText }));
                              }}
                              style={{
                                border: `1px solid ${COLOR.border}`,
                                background: "transparent",
                                color: COLOR.textDim,
                                fontFamily: FONT_MONO,
                                fontSize: 9,
                                padding: "0 4px",
                                borderRadius: 2,
                                cursor: "pointer",
                              }}
                            >
                              note: {nKey}
                            </button>
                          );
                        })}
                    </div>

                    {!isVeiled ? (
                      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                        {onPeek ? (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              onPeek(name, node);
                            }}
                            style={{
                              border: 0,
                              background: "transparent",
                              color: COLOR.amberLink,
                              fontFamily: FONT_MONO,
                              fontSize: 10,
                              padding: 0,
                              cursor: "pointer",
                              textDecoration: "underline",
                            }}
                          >
                            Peek
                          </button>
                        ) : null}
                        {onAskCompanion ? (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              onAskCompanion(name, node);
                            }}
                            style={{
                              border: 0,
                              background: "transparent",
                              color: COLOR.cyan,
                              fontFamily: FONT_MONO,
                              fontSize: 10,
                              padding: 0,
                              cursor: "pointer",
                              textDecoration: "underline",
                            }}
                          >
                            Ask c
                          </button>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                </div>
              );
            }),
          )}
        </div>
      </div>

      {activeNote ? (
        <div
          role="note"
          data-dag-active-note={activeNote.key}
          style={{
            marginTop: 6,
            padding: "4px 8px",
            background: COLOR.bg,
            borderLeft: `2px solid ${COLOR.amber}`,
            fontSize: 11,
            color: COLOR.textDim,
          }}
        >
          <strong style={{ color: COLOR.text }}>{activeNote.key}:</strong> {activeNote.text}
        </div>
      ) : null}
    </section>
  );
}
