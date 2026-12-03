import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { api } from "../api/client";
import { useCachedQuery } from "../api/useCachedQuery";
import { TAG } from "../api/queryTags";
import type {
  CommandError,
  ConceptGraphEdge,
  ConceptGraphNode,
  ConceptGraphSnapshot,
  GoalDto,
  GoalReportSnapshot,
  KnowledgeMapPreviewDto
} from "../api/dto";
import { EntityLink } from "../components/ui";
import { BlockBar, COLOR, Dim, Faint, FONT_MONO, KeyBar, Meta, Pill, SectionHeader, type PillColor } from "../components/term";
import { masteryTone } from "../app/algoConfig";
import { KnowledgeMapView } from "./KnowledgeMapScreen";
import {
  compileEdits,
  effectivePrereqEdges,
  inferReorderEdits,
  newPid,
  previewInput,
  resolvePending,
  topoOrder,
  type PendingEdit
} from "../components/graphedit/pending";
import { EdgePopover, RelationPicker } from "../components/graphedit/EditPopovers";
import { PendingStrip } from "../components/graphedit/PendingStrip";
import { GeometryPreview } from "../components/graphedit/GeometryPreview";
import { SyllabusColumn, type ReorderPrompt } from "../components/graphedit/SyllabusColumn";
import { screenLeavesKey } from "../app/keymap";
import { ProgressWords } from "../components/ProgressWords";

const NODE_W = 200;
const NODE_H = 36;
const COL_GAP = 80;
const ROW_GAP = 24;
const PAD = 24;

type Relation = "prerequisite" | "confusable_with" | "related" | "part_of";

const RELATION_STYLE: Record<Relation, { stroke: string; dash: string; label: string; marker: string }> = {
  prerequisite: { stroke: COLOR.amber, dash: "0", label: "comes first", marker: "arrow" },
  confusable_with: { stroke: COLOR.red, dash: "4 4", label: "confused with", marker: "arrow-red" },
  related: { stroke: COLOR.cyan, dash: "1 4", label: "related", marker: "arrow-cyan" },
  part_of: { stroke: COLOR.green, dash: "8 2 1 2", label: "part of", marker: "arrow-green" }
};

function relationStyle(relation: string) {
  return RELATION_STYLE[relation as Relation] ?? RELATION_STYLE.related;
}

function conceptPillColor(type: string): PillColor {
  return type === "misconception" ? "red" : type === "procedure" ? "green" : type === "skill" ? "amber" : "purple";
}

// A concept's kind as the map shows it outside details: a misconception is a mix-up (glossary §9); the other kinds
// add nothing a learner needs to read, so they show only under details.
function conceptKindWords(type: string, details: boolean): string {
  if (details) return type;
  return type === "misconception" ? "mix-up" : "";
}

function masteryColor(mastery: number): string {
  return masteryTone(mastery, COLOR);
}

type Position = { x: number; y: number };

// Layered layout: column = longest prerequisite-chain depth, row = order within
// that depth. Non-prerequisite edges don't influence placement.
function layoutConcepts(concepts: ConceptGraphNode[], edges: ConceptGraphEdge[]): {
  positions: Record<string, Position>;
  width: number;
  height: number;
} {
  const depth: Record<string, number> = {};
  concepts.forEach((c) => {
    depth[c.id] = 0;
  });
  const prereq = edges.filter((edge) => edge.relationType === "prerequisite" && edge.source in depth && edge.target in depth);
  for (let iter = 0; iter < concepts.length; iter += 1) {
    let changed = false;
    for (const edge of prereq) {
      if (depth[edge.target] < depth[edge.source] + 1) {
        depth[edge.target] = depth[edge.source] + 1;
        changed = true;
      }
    }
    if (!changed) break;
  }

  const byColumn = new Map<number, ConceptGraphNode[]>();
  for (const concept of concepts) {
    const col = depth[concept.id] ?? 0;
    const bucket = byColumn.get(col) ?? [];
    bucket.push(concept);
    byColumn.set(col, bucket);
  }

  const positions: Record<string, Position> = {};
  for (const [col, bucket] of byColumn) {
    bucket.sort((a, b) => (a.title || a.id).localeCompare(b.title || b.id));
    bucket.forEach((concept, row) => {
      positions[concept.id] = {
        x: col * (NODE_W + COL_GAP),
        y: row * (NODE_H + ROW_GAP)
      };
    });
  }

  // Crop to the bounding box of the actually-placed nodes: shift the top-left
  // node to (PAD, PAD) and size width/height to wrap the nodes tightly. Depth
  // (the column index) can start above 0 — a prerequisite cycle makes the
  // longest-path layering increment every node's depth, so nothing lands in
  // column 0 — which would otherwise push the whole graph off to the right and
  // leave a wide empty band (premature horizontal scroll, graph not visible).
  const placed = Object.values(positions);
  if (placed.length === 0) {
    return { positions, width: PAD * 2, height: PAD * 2 };
  }
  const minX = Math.min(...placed.map((p) => p.x));
  const minY = Math.min(...placed.map((p) => p.y));
  let maxX = 0;
  let maxY = 0;
  for (const id of Object.keys(positions)) {
    const x = positions[id].x - minX + PAD;
    const y = positions[id].y - minY + PAD;
    positions[id] = { x, y };
    maxX = Math.max(maxX, x + NODE_W);
    maxY = Math.max(maxY, y + NODE_H);
  }

  return { positions, width: maxX + PAD, height: maxY + PAD };
}

// Orthogonal connector: exit the source's right edge, enter the target's left
// edge, with a vertical bend at the midpoint (mirrors the handoff design).
function edgePath(source: Position, target: Position): string {
  const sy = source.y + NODE_H / 2;
  const ty = target.y + NODE_H / 2;
  if (target.x < source.x) {
    const sx = source.x;
    const tx = target.x + NODE_W;
    const mid = (sx + tx) / 2;
    return `M ${sx} ${sy} L ${mid} ${sy} L ${mid} ${ty} L ${tx} ${ty}`;
  }
  const sx = source.x + NODE_W;
  const tx = target.x;
  const mid = (sx + tx) / 2;
  return `M ${sx} ${sy} L ${mid} ${sy} L ${mid} ${ty} L ${tx} ${ty}`;
}

// Center point between two nodes — used to anchor the edge popover and the
// retire marker over an existing edge.
function edgeMidpoint(source: Position, target: Position): Position {
  return {
    x: (source.x + target.x) / 2 + NODE_W / 2,
    y: (source.y + target.y) / 2 + NODE_H / 2
  };
}

type GraphView = "map" | "knowledge";

export function GraphScreen({
  onInspect,
  onError,
  simple = false
}: {
  onInspect: (id: string) => void;
  onError: (message: string) => void;
  /** The simple shell: the map's machinery (the field, edits, the goal overlay, numbers, ids) waits behind details. */
  simple?: boolean;
}) {
  const [view, setView] = useState<GraphView>("map");
  const [details, setDetails] = useState(!simple);
  // The concept graph is read through the query cache: returning to this tab
  // repaints the last graph at once and revalidates in the background. A
  // minute of freshness keeps the full-vault-walk RPC off the serialised
  // sidecar pipe while the learner is only flipping between tabs.
  const graphQuery = useCachedQuery(["get_concept_graph"], () => api.getConceptGraph(), {
    tags: [TAG.graph],
    staleAfterMs: 60_000
  });
  const snapshot: ConceptGraphSnapshot | null = graphQuery.data ?? null;
  const [selected, setSelected] = useState<string | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);
  // Goal overlay: tint concept nodes by whether they fall in the active goal's
  // scope and are at risk. Off by default → exactly the prior rendering.
  const [goalOverlay, setGoalOverlay] = useState(false);
  const [goal, setGoal] = useState<GoalDto | null>(null);
  const [goalReport, setGoalReport] = useState<GoalReportSnapshot | null>(null);
  const [goalError, setGoalError] = useState<string | null>(null);

  // ── Edit mode ─────────────────────────────────────────────────────────────
  const [editMode, setEditMode] = useState(false);
  const [pending, setPending] = useState<PendingEdit[]>([]);
  const [rationale, setRationale] = useState("");
  // Edge-creation gesture: the armed source node, then a relation picker over the
  // target. `edgePopover` is the flip/retype/retire menu for an existing edge.
  const [armedSource, setArmedSource] = useState<string | null>(null);
  const [relationPicker, setRelationPicker] = useState<{ source: string; target: string; x: number; y: number } | null>(null);
  const [edgePopover, setEdgePopover] = useState<{ edge: ConceptGraphEdge; x: number; y: number } | null>(null);
  // Filing state + per-item receipts.
  const [filing, setFiling] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<{ batchId: string } | null>(null);
  const [errorsByPid, setErrorsByPid] = useState<Map<string, string[]>>(new Map());
  // Syllabus column + geometry preview.
  const [syllabusCollapsed, setSyllabusCollapsed] = useState(false);
  const [reorderPrompt, setReorderPrompt] = useState<ReorderPrompt | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [preview, setPreview] = useState<KnowledgeMapPreviewDto | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  const cancelGesture = () => {
    setArmedSource(null);
    setRelationPicker(null);
    setEdgePopover(null);
  };

  // Stage a create edit (append). Update/delete edits are keyed by the live edge
  // id, so a fresh gesture on the same edge replaces the earlier staged one.
  const stageEdit = (edit: PendingEdit) => {
    setConfirmation(null);
    setPending((prev) => {
      if (edit.op === "create") return [...prev, edit];
      const filtered = prev.filter((p) => (p.op === "create" ? true : p.edgeId !== edit.edgeId));
      return [...filtered, edit];
    });
  };

  const removePending = (pid: string) => setPending((prev) => prev.filter((p) => p.pid !== pid));
  const clearPending = () => {
    setPending([]);
    setErrorsByPid(new Map());
    setReorderPrompt(null);
  };

  // Lazily load the active goal + its at-risk report the first time the overlay
  // is switched on. Failures degrade to a dim legend note (never crash).
  useEffect(() => {
    if (!goalOverlay || goal) return;
    let cancelled = false;
    setGoalError(null);
    api
      .goalsList()
      .then((snap) => {
        if (cancelled) return null;
        const active = snap.goals.find((g) => g.status === "active") ?? snap.goals[0] ?? null;
        if (!active) {
          setGoalError("no goals defined");
          return null;
        }
        setGoal(active);
        return api.getGoalReport(active.id);
      })
      .then((report) => {
        if (!cancelled && report) setGoalReport(report);
      })
      .catch((error) => {
        if (!cancelled) setGoalError((error as CommandError).message);
      });
    return () => {
      cancelled = true;
    };
  }, [goalOverlay, goal]);

  useEffect(() => {
    if (snapshot) setSelected((current) => current ?? snapshot.concepts[0]?.id ?? null);
  }, [snapshot]);

  useEffect(() => {
    if (graphQuery.error) onError(graphQuery.error.message);
  }, [graphQuery.error, onError]);

  const order = useMemo(() => snapshot?.concepts.map((c) => c.id) ?? [], [snapshot]);
  const layout = useMemo(
    () => (snapshot ? layoutConcepts(snapshot.concepts, snapshot.edges) : { positions: {}, width: 0, height: 0 }),
    [snapshot]
  );

  // Resolved pending state for ghost rendering, and the syllabus order derived
  // from committed + pending prerequisite edges.
  const resolved = useMemo(() => resolvePending(pending), [pending]);
  const syllabusOrder = useMemo(() => {
    if (!snapshot) return [] as string[];
    return topoOrder(snapshot.concepts, effectivePrereqEdges(snapshot.edges, pending));
  }, [snapshot, pending]);

  const conceptTitle = useMemo(() => {
    const map = new Map((snapshot?.concepts ?? []).map((c) => [c.id, c.title || c.id] as const));
    return (id: string) => map.get(id) ?? id;
  }, [snapshot]);

  // File the staged batch through the one write path. All-valid → clear + confirm;
  // any invalid item → keep pending and surface its errors inline (aligned by the
  // order the edits were sent).
  const fileEdits = () => {
    if (!snapshot || pending.length === 0 || !rationale.trim() || filing) return;
    setFiling(true);
    setFileError(null);
    setErrorsByPid(new Map());
    const batch = [...pending];
    api
      .proposeGraphEdits({ rationale: rationale.trim(), edits: compileEdits(batch) })
      .then((result) => {
        const invalid = result.items.filter((item) => item.validationStatus === "invalid");
        if (invalid.length > 0) {
          const map = new Map<string, string[]>();
          result.items.forEach((item, index) => {
            const pid = batch[index]?.pid;
            if (pid && item.validationErrors.length > 0) map.set(pid, item.validationErrors);
          });
          setErrorsByPid(map);
          setFileError(`${invalid.length} item(s) rejected — fix or drop them, then re-file.`);
          return;
        }
        setConfirmation({ batchId: result.batchId });
        setPending([]);
        setRationale("");
        setErrorsByPid(new Map());
        setPreviewOpen(false);
      })
      .catch((error) => setFileError((error as CommandError).message))
      .finally(() => setFiling(false));
  };

  const runGeometryPreview = () => {
    if (pending.length === 0) return;
    setPreviewOpen(true);
    setPreviewLoading(true);
    setPreviewError(null);
    api
      .previewKnowledgeMap(previewInput(pending))
      .then((dto) => setPreview(dto))
      .catch((error) => setPreviewError((error as CommandError).message))
      .finally(() => setPreviewLoading(false));
  };

  const handleReorderDrop = (movedId: string, fromIndex: number, toIndex: number) => {
    if (!snapshot) return;
    const { edits, error } = inferReorderEdits({
      movedId,
      fromIndex,
      toIndex,
      ordered: syllabusOrder,
      edges: snapshot.edges,
      pending
    });
    setReorderPrompt({ movedId, edits, error });
  };

  const confirmReorder = () => {
    if (reorderPrompt) {
      setConfirmation(null);
      setPending((prev) => [...prev, ...reorderPrompt.edits]);
    }
    setReorderPrompt(null);
  };

  // Per-concept goal status: a concept is in-scope if it's named in the goal's
  // facet scope or owns a learning object with an at-risk facet; "at risk" if any
  // owned LO has an at-risk (non-solid) facet, else "on track". Concepts outside
  // the scope get no entry (rendered dimmed while the overlay is on).
  const goalScope = useMemo(() => {
    if (!goalOverlay || !goal || !snapshot) return null;
    const scopeConcepts = new Set(goal.facetScope.concepts);
    const atRiskLos = new Set(
      (goalReport?.report.atRisk ?? []).filter((f) => f.label !== "solid").map((f) => f.learningObjectId)
    );
    const status = new Map<string, "atRisk" | "onTrack">();
    let atRiskCount = 0;
    for (const concept of snapshot.concepts) {
      const risky = concept.learningObjects.some((lo) => atRiskLos.has(lo.id));
      const inScope = scopeConcepts.has(concept.id) || risky;
      if (!inScope) continue;
      status.set(concept.id, risky ? "atRisk" : "onTrack");
      if (risky) atRiskCount += 1;
    }
    return { status, atRiskCount, total: status.size, title: goal.title };
  }, [goalOverlay, goal, goalReport, snapshot]);

  useEffect(() => {
    if (view !== "map") return;
    const onKey = (event: KeyboardEvent) => {
      if (screenLeavesKey(event)) return;
      const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase();
      if (tag === "input" || tag === "textarea") return;
      if (event.key !== "Tab" || order.length === 0) return;
      event.preventDefault();
      const index = selected ? order.indexOf(selected) : -1;
      const next = event.shiftKey ? (index - 1 + order.length) % order.length : (index + 1) % order.length;
      setSelected(order[next]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [order, selected, view]);

  // Esc cancels an in-progress edit gesture (armed source, open picker/popover).
  useEffect(() => {
    if (!editMode) return;
    const onEsc = (event: KeyboardEvent) => {
      if (screenLeavesKey(event)) return;
      if (event.key !== "Escape") return;
      if (armedSource || relationPicker || edgePopover) {
        event.preventDefault();
        cancelGesture();
      }
    };
    window.addEventListener("keydown", onEsc);
    return () => window.removeEventListener("keydown", onEsc);
  }, [editMode, armedSource, relationPicker, edgePopover]);

  const viewToggle = (
    <div
      style={{
        display: "flex",
        gap: 4,
        padding: "8px 14px",
        borderBottom: `1px solid ${COLOR.border}`,
        background: COLOR.bg,
        flexShrink: 0,
        fontFamily: FONT_MONO,
        fontSize: 12
      }}
    >
      {!details ? (
        <span style={{ color: COLOR.text, padding: "3px 0" }}>Connections</span>
      ) : (["map", "knowledge"] as const).map((id) => (
        <button
          key={id}
          type="button"
          onClick={() => setView(id)}
          style={{
            background: view === id ? "#241d12" : "transparent",
            border: `1px solid ${view === id ? COLOR.amber : COLOR.border}`,
            color: view === id ? COLOR.amber : COLOR.textDim,
            font: "inherit",
            padding: "3px 12px",
            cursor: "pointer"
          }}
        >
          {id === "map" ? "connections" : "knowledge field"}
        </button>
      ))}
      <span style={{ flex: 1 }} />
      {simple ? (
        <button
          type="button"
          aria-expanded={details}
          onClick={() => {
            setDetails((open) => {
              if (open) {
                setView("map");
                setEditMode(false);
                setGoalOverlay(false);
                cancelGesture();
              }
              return !open;
            });
          }}
          style={{ background: "transparent", border: "none", color: COLOR.amberLink, font: "inherit", padding: "3px 8px", cursor: "pointer" }}
        >
          details {details ? "▾" : "▸"}
        </button>
      ) : null}
      {/* Edit mode is only meaningful on the concept-map view. */}
      {view === "map" && details ? (
        <>
          <button
            type="button"
            onClick={() => {
              setEditMode((on) => {
                if (on) cancelGesture();
                return !on;
              });
            }}
            style={{
              background: editMode ? "#241d12" : "transparent",
              border: `1px solid ${editMode ? COLOR.amber : COLOR.border}`,
              color: editMode ? COLOR.amber : COLOR.textDim,
              font: "inherit",
              padding: "3px 12px",
              cursor: "pointer"
            }}
          >
            {editMode ? "● edit mode" : "edit"}
          </button>
        </>
      ) : null}
    </div>
  );

  if (view === "knowledge") {
    return (
      <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
        <ProgressWords />
        {viewToggle}
        <KnowledgeMapView onInspect={onInspect} onError={onError} />
      </div>
    );
  }

  if (!snapshot) {
    return (
      <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
        <ProgressWords />
        {viewToggle}
        <div style={{ padding: 30, color: COLOR.textFaint, fontSize: 13 }}>Drawing your map…</div>
      </div>
    );
  }

  const conceptById = new Map(snapshot.concepts.map((concept) => [concept.id, concept] as const));
  const selectedConcept = selected ? conceptById.get(selected) ?? null : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      <ProgressWords />
      {viewToggle}
      <div style={{ flex: 1, display: "flex", minHeight: 0 }}>
        {/* Canvas */}
        <div style={{ flex: 1, position: "relative", overflow: "hidden", background: COLOR.bg }}>
          {/* Grid lines — full canvas backdrop, independent of graph content size */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              backgroundImage: [
                `linear-gradient(to right, ${COLOR.border} 1px, transparent 1px)`,
                `linear-gradient(to bottom, ${COLOR.border} 1px, transparent 1px)`,
              ].join(", "),
              backgroundSize: "24px 24px",
              opacity: 0.22,
              pointerEvents: "none",
              zIndex: 0
            }}
          />
          {/* Dots at intersections */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              backgroundImage: `radial-gradient(circle at 0 0, ${COLOR.border} 1.5px, transparent 1.5px)`,
              backgroundSize: "24px 24px",
              opacity: 0.5,
              pointerEvents: "none",
              zIndex: 0
            }}
          />
          {/* Scrollable content layer */}
          <div style={{ position: "absolute", inset: 0, overflow: "auto", padding: 24 }}>

          <div style={{ position: "sticky", top: 0, marginBottom: 8, zIndex: 4, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div>
              <span style={{ color: COLOR.amber, fontSize: 13 }}>{details ? "concept graph" : "How your topics connect"}</span>{" "}
              {/* Subject ids are for details (glossary §9: a subject shows only in details and filters). */}
              {details ? <Meta>{snapshot.subjects.join(", ") || "all subjects"}</Meta> : null}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 14, fontSize: 12 }}>
              {details && goalOverlay ? (
                <span>
                  {goalError ? (
                    <Faint>goal: {goalError}</Faint>
                  ) : goalScope ? (
                    <span style={{ color: COLOR.textDim }}>
                      goal: <span style={{ color: COLOR.amber }}>{goalScope.title}</span>:{" "}
                      <span style={{ color: COLOR.amber }}>{goalScope.atRiskCount}</span> of {goalScope.total} need work
                    </span>
                  ) : (
                    <Faint>goal: loading…</Faint>
                  )}
                </span>
              ) : null}
              {details ? (
              <button
                type="button"
                onClick={() => setGoalOverlay((on) => !on)}
                style={{
                  background: goalOverlay ? "#241d12" : "transparent",
                  border: `1px solid ${goalOverlay ? COLOR.amber : COLOR.border}`,
                  color: goalOverlay ? COLOR.amber : COLOR.textDim,
                  fontFamily: FONT_MONO,
                  fontSize: 12,
                  padding: "2px 10px",
                  cursor: "pointer"
                }}
              >
                mark my goal's topics
              </button>
              ) : null}
              <span>
                <Faint>tab/shift+tab</Faint> <Dim>{details ? "walk concepts" : "move between ideas"}</Dim>
              </span>
            </div>
          </div>

          <div style={{ position: "relative", width: layout.width, height: layout.height }}>
            {/* Grid lines — clipped to the actual content bounds */}
            <div
              style={{
                position: "absolute",
                inset: 0,
                backgroundImage: [
                  `linear-gradient(to right, ${COLOR.border} 1px, transparent 1px)`,
                  `linear-gradient(to bottom, ${COLOR.border} 1px, transparent 1px)`,
                ].join(", "),
                backgroundSize: "24px 24px",
                opacity: 0.22,
                pointerEvents: "none",
                zIndex: 0
              }}
            />
            {/* Dots at intersections — clipped to the actual content bounds */}
            <div
              style={{
                position: "absolute",
                inset: 0,
                backgroundImage: `radial-gradient(circle at 0 0, ${COLOR.border} 1.5px, transparent 1.5px)`,
                backgroundSize: "24px 24px",
                opacity: 0.5,
                pointerEvents: "none",
                zIndex: 0
              }}
            />
            <svg width={layout.width} height={layout.height} overflow="visible" style={{ position: "absolute", inset: 0, zIndex: 1, pointerEvents: "none" }}>
              <defs>
                {["arrow", "arrow-red", "arrow-cyan", "arrow-green"].map((id) => {
                  const fill =
                    id === "arrow-red" ? COLOR.red : id === "arrow-cyan" ? COLOR.cyan : id === "arrow-green" ? COLOR.green : COLOR.amber;
                  return (
                    <marker key={id} id={id} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                      <path d="M 0 0 L 10 5 L 0 10 z" fill={fill} />
                    </marker>
                  );
                })}
              </defs>
              {snapshot.edges.map((edge) => {
                const source = layout.positions[edge.source];
                const target = layout.positions[edge.target];
                if (!source || !target) return null;
                const style = relationStyle(edge.relationType);
                const incidentHover = hovered != null && (edge.source === hovered || edge.target === hovered);
                const incidentSelected = selected != null && (edge.source === selected || edge.target === selected);
                const incident = incidentHover || incidentSelected;
                // A pending retire/rewrite fades the committed edge to a ghost of
                // its former self so the staged replacement reads clearly.
                const isRetired = resolved.deletedById.has(edge.id);
                const isUpdated = resolved.updatedById.has(edge.id);
                const touched = isRetired || isUpdated;
                return (
                  <path
                    key={edge.id}
                    d={edgePath(source, target)}
                    fill="none"
                    stroke={style.stroke}
                    strokeWidth={touched ? 1 : incidentHover ? 2.2 : incident ? 1.8 : 1}
                    strokeDasharray={isRetired ? "2 3" : style.dash}
                    opacity={touched ? 0.18 : incidentHover ? 0.6 : incident ? 0.9 : hovered ? 0.15 : 0.45}
                    markerEnd={touched || edge.relationType === "confusable_with" ? undefined : `url(#${style.marker})`}
                    style={incidentHover && !touched ? { filter: `drop-shadow(0 0 6px ${style.stroke})` } : undefined}
                  />
                );
              })}

              {/* Ghost overlays for pending edits: retire markers, rewritten edges,
                  and freshly-created edges — all dashed so nothing looks committed. */}
              {editMode
                ? snapshot.edges
                    .filter((edge) => resolved.deletedById.has(edge.id))
                    .map((edge) => {
                      const source = layout.positions[edge.source];
                      const target = layout.positions[edge.target];
                      if (!source || !target) return null;
                      const mid = edgeMidpoint(source, target);
                      return (
                        <g key={`retire-${edge.id}`}>
                          <line
                            x1={source.x + NODE_W}
                            y1={source.y + NODE_H / 2}
                            x2={target.x}
                            y2={target.y + NODE_H / 2}
                            stroke={COLOR.red}
                            strokeWidth={1.4}
                            opacity={0.7}
                          />
                          <text x={mid.x} y={mid.y} fill={COLOR.red} fontSize={11} fontFamily={FONT_MONO} textAnchor="middle">
                            ✕ retire
                          </text>
                        </g>
                      );
                    })
                : null}
              {editMode
                ? [...resolved.updatedById.values()].map((up) => {
                    const source = layout.positions[up.source];
                    const target = layout.positions[up.target];
                    if (!source || !target) return null;
                    const style = relationStyle(up.relationType);
                    return (
                      <path
                        key={`ghost-up-${up.pid}`}
                        d={edgePath(source, target)}
                        fill="none"
                        stroke={style.stroke}
                        strokeWidth={1.8}
                        strokeDasharray="5 4"
                        opacity={0.95}
                        markerEnd={up.relationType === "confusable_with" ? undefined : `url(#${style.marker})`}
                        style={{ filter: `drop-shadow(0 0 4px ${style.stroke})` }}
                      />
                    );
                  })
                : null}
              {editMode
                ? resolved.creates.map((create) => {
                    const source = layout.positions[create.source];
                    const target = layout.positions[create.target];
                    if (!source || !target) return null;
                    const style = relationStyle(create.relationType);
                    return (
                      <path
                        key={`ghost-new-${create.pid}`}
                        d={edgePath(source, target)}
                        fill="none"
                        stroke={style.stroke}
                        strokeWidth={2}
                        strokeDasharray="6 4"
                        opacity={0.95}
                        markerEnd={create.relationType === "confusable_with" ? undefined : `url(#${style.marker})`}
                        style={{ filter: `drop-shadow(0 0 5px ${style.stroke})` }}
                      />
                    );
                  })
                : null}

              {/* Wide invisible hit-paths so 1px edges are clickable in edit mode. */}
              {editMode
                ? snapshot.edges.map((edge) => {
                    const source = layout.positions[edge.source];
                    const target = layout.positions[edge.target];
                    if (!source || !target) return null;
                    return (
                      <path
                        key={`hit-${edge.id}`}
                        d={edgePath(source, target)}
                        fill="none"
                        stroke="transparent"
                        strokeWidth={14}
                        style={{ pointerEvents: "stroke", cursor: "pointer" }}
                        onClick={(e) => {
                          e.stopPropagation();
                          const mid = edgeMidpoint(source, target);
                          cancelGesture();
                          setEdgePopover({ edge, x: mid.x + 10, y: mid.y });
                        }}
                      />
                    );
                  })
                : null}
            </svg>

            {snapshot.concepts.map((concept) => {
              const pos = layout.positions[concept.id];
              if (!pos) return null;
              const isMisc = concept.type === "misconception";
              const isSelected = selected === concept.id;
              const isHovered = hovered === concept.id;
              const hoverAccent = isMisc ? "rgba(224,126,126,0.6)" : "rgba(255, 161, 67, 0.6)";
              // Goal overlay: ring on-scope concepts (amber = at risk, green = on
              // track), dim off-goal ones. Null when the overlay is off → no change.
              const gstat = goalScope?.status.get(concept.id) ?? null;
              const dimmed = goalScope != null && gstat == null;
              const isArmed = armedSource === concept.id;
              const goalRing =
                gstat === "atRisk" ? `0 0 0 2px ${COLOR.amber}` : gstat === "onTrack" ? `0 0 0 2px ${COLOR.green}` : null;
              // In edit mode the armed source gets a cyan ring; a live target
              // candidate (armed + hovered) previews the edge direction.
              const armedRing = isArmed
                ? `0 0 0 2px ${COLOR.cyan}`
                : editMode && armedSource && isHovered
                  ? `0 0 0 2px ${COLOR.green}`
                  : null;
              const boxShadow =
                [isSelected ? `0 0 0 1px ${COLOR.amber}` : null, goalRing, armedRing].filter(Boolean).join(", ") || "none";
              const onNodeClick = () => {
                if (!editMode) {
                  setSelected(concept.id);
                  return;
                }
                setEdgePopover(null);
                if (!armedSource) {
                  setSelected(concept.id);
                  setArmedSource(concept.id);
                  setRelationPicker(null);
                  return;
                }
                if (armedSource === concept.id) {
                  setArmedSource(null);
                  return;
                }
                setRelationPicker({ source: armedSource, target: concept.id, x: pos.x + NODE_W + 8, y: pos.y });
              };
              return (
                <div
                  key={concept.id}
                  onClick={onNodeClick}
                  onMouseEnter={() => setHovered(concept.id)}
                  onMouseLeave={() => setHovered(null)}
                  style={{
                    position: "absolute",
                    left: pos.x,
                    top: pos.y,
                    width: NODE_W,
                    height: NODE_H,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "0 10px",
                    border: `1px solid ${isArmed ? COLOR.cyan : isSelected ? COLOR.amber : isHovered ? hoverAccent : isMisc ? COLOR.red : COLOR.borderStrong}`,
                    background: isSelected ? "#241d12" : isHovered ? COLOR.bgElev : COLOR.bg,
                    color: isSelected ? COLOR.amber : isHovered ? hoverAccent : COLOR.text,
                    fontFamily: FONT_MONO,
                    fontSize: 12,
                    cursor: "pointer",
                    boxShadow,
                    opacity: dimmed ? 0.4 : 1,
                    filter: isHovered
                      ? `drop-shadow(0 0 10px ${isMisc ? "rgba(224,126,126,0.27)" : "rgba(227,160,99,0.24)"})`
                      : "none",
                    transition: "border-color 0.12s ease, background 0.12s ease, color 0.12s ease, filter 0.15s ease, opacity 0.15s ease",
                    zIndex: isHovered ? 4 : isSelected ? 3 : 2
                  }}
                >
                  <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{concept.title}</span>
                  <span style={{ fontSize: 10, color: isMisc ? COLOR.red : isSelected ? COLOR.amber : COLOR.textFaint, marginLeft: 6, fontStyle: "italic" }}>
                    {conceptKindWords(concept.type, details)}
                  </span>
                </div>
              );
            })}

            {/* Edge-creation relation picker (over the chosen target). */}
            {editMode && relationPicker ? (
              <RelationPicker
                x={relationPicker.x}
                y={relationPicker.y}
                sourceTitle={conceptTitle(relationPicker.source)}
                targetTitle={conceptTitle(relationPicker.target)}
                onPick={(relation: Relation) => {
                  stageEdit({
                    pid: newPid(),
                    op: "create",
                    source: relationPicker.source,
                    target: relationPicker.target,
                    relationType: relation
                  });
                  cancelGesture();
                }}
                onCancel={cancelGesture}
              />
            ) : null}

            {/* Existing-edge flip / retype / retire popover. */}
            {editMode && edgePopover ? (
              <EdgePopover
                x={edgePopover.x}
                y={edgePopover.y}
                sourceTitle={conceptTitle(edgePopover.edge.source)}
                targetTitle={conceptTitle(edgePopover.edge.target)}
                relationType={edgePopover.edge.relationType as Relation}
                onFlip={() => {
                  const edge = edgePopover.edge;
                  stageEdit({
                    pid: newPid(),
                    op: "update",
                    edgeId: edge.id,
                    source: edge.target,
                    target: edge.source,
                    relationType: edge.relationType as Relation,
                    kind: "flip"
                  });
                  setEdgePopover(null);
                }}
                onRetype={(relation: Relation) => {
                  const edge = edgePopover.edge;
                  stageEdit({
                    pid: newPid(),
                    op: "update",
                    edgeId: edge.id,
                    source: edge.source,
                    target: edge.target,
                    relationType: relation,
                    kind: "retype"
                  });
                  setEdgePopover(null);
                }}
                onRetire={() => {
                  const edge = edgePopover.edge;
                  stageEdit({
                    pid: newPid(),
                    op: "delete",
                    edgeId: edge.id,
                    source: edge.source,
                    target: edge.target,
                    relationType: edge.relationType as Relation
                  });
                  setEdgePopover(null);
                }}
                onClose={() => setEdgePopover(null)}
              />
            ) : null}
          </div>
          </div>{/* end scrollable content */}

          {/* Geometry-preview overlay (pending semantic edges → item-map shift). */}
          {editMode && previewOpen ? (
            <GeometryPreview
              preview={preview}
              loading={previewLoading}
              error={previewError}
              onClose={() => setPreviewOpen(false)}
            />
          ) : null}
          {/* Vignette overlay — last child so it paints above the scroll layer without a z-index war */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: `radial-gradient(ellipse at 50% 50%, rgba(14,14,14,0) 40%, rgba(14,14,14,0.55) 75%, ${COLOR.bg} 100%)`,
              pointerEvents: "none"
            }}
          />
        </div>

        <ConceptDetail concept={selectedConcept} edges={snapshot.edges} conceptTitle={conceptTitle} details={details} onInspect={onInspect} />

        {editMode ? (
          <SyllabusColumn
            concepts={snapshot.concepts}
            ordered={syllabusOrder}
            conceptTitle={conceptTitle}
            collapsed={syllabusCollapsed}
            onToggleCollapse={() => setSyllabusCollapsed((c) => !c)}
            onDrop={handleReorderDrop}
            prompt={reorderPrompt}
            onConfirm={confirmReorder}
            onCancel={() => setReorderPrompt(null)}
          />
        ) : null}
      </div>

      {editMode ? (
        <PendingStrip
          pending={pending}
          conceptTitle={conceptTitle}
          rationale={rationale}
          onRationale={setRationale}
          filing={filing}
          onFile={fileEdits}
          onPreview={runGeometryPreview}
          onRemove={removePending}
          onClear={clearPending}
          errorsByPid={errorsByPid}
          confirmation={confirmation}
          fileError={fileError}
        />
      ) : null}

      <Legend counts={snapshot.counts} details={details} />

      <KeyBar
        keys={[
          { key: "tab", label: "Next" },
          { key: "shift+tab", label: "Prev" },
          { key: "click", label: "Select" }
        ]}
        right={{ key: "^p", label: "palette" }}
      />
    </div>
  );
}

function Legend({ counts, details }: { counts: ConceptGraphSnapshot["counts"]; details: boolean }) {
  return (
    <div
      style={{
        display: "flex",
        gap: 18,
        padding: "8px 14px",
        borderTop: `1px solid ${COLOR.border}`,
        fontSize: 12,
        color: COLOR.textDim,
        background: COLOR.bg,
        flexShrink: 0,
        flexWrap: "wrap"
      }}
    >
      <Faint>{details ? "edge types:" : "lines:"}</Faint>
      {(Object.keys(RELATION_STYLE) as Relation[]).map((relation) => {
        const style = RELATION_STYLE[relation];
        return (
          <span key={relation} style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <svg width="24" height="6">
              <line x1="0" y1="3" x2="24" y2="3" stroke={style.stroke} strokeWidth="1.5" strokeDasharray={style.dash} />
            </svg>
            <span style={{ color: COLOR.text }}>{style.label}</span>
          </span>
        );
      })}
      <span style={{ flex: 1 }} />
      {details ? (
        <Faint>
          {counts.concepts} concepts · {counts.edges} edges · {counts.misconceptions} misconception{counts.misconceptions === 1 ? "" : "s"}
        </Faint>
      ) : null}
    </div>
  );
}

const DETAIL_WIDTH_KEY = "ll.graph.detailWidth";
const DETAIL_WIDTH_MIN = 240;
const DETAIL_WIDTH_MAX = 720;

function ConceptDetail({
  concept,
  edges,
  conceptTitle,
  details,
  onInspect
}: {
  concept: ConceptGraphNode | null;
  edges: ConceptGraphEdge[];
  conceptTitle: (id: string) => string;
  /** Ids, kinds, numbers and counts show only under details. */
  details: boolean;
  onInspect: (id: string) => void;
}) {
  const [width, setWidth] = useState(() => {
    const saved = Number(window.localStorage.getItem(DETAIL_WIDTH_KEY));
    return Number.isFinite(saved) && saved >= DETAIL_WIDTH_MIN && saved <= DETAIL_WIDTH_MAX ? saved : 360;
  });
  const dragStart = useRef<{ x: number; width: number } | null>(null);

  const onHandlePointerDown = useCallback(
    (event: ReactPointerEvent<HTMLDivElement>) => {
      dragStart.current = { x: event.clientX, width };
      event.currentTarget.setPointerCapture(event.pointerId);
      event.preventDefault();
    },
    [width]
  );
  const onHandlePointerMove = useCallback((event: ReactPointerEvent<HTMLDivElement>) => {
    const start = dragStart.current;
    if (!start) return;
    const next = Math.min(DETAIL_WIDTH_MAX, Math.max(DETAIL_WIDTH_MIN, start.width + (start.x - event.clientX)));
    setWidth(next);
  }, []);
  const onHandlePointerUp = useCallback((event: ReactPointerEvent<HTMLDivElement>) => {
    if (!dragStart.current) return;
    dragStart.current = null;
    event.currentTarget.releasePointerCapture(event.pointerId);
    setWidth((w) => {
      window.localStorage.setItem(DETAIL_WIDTH_KEY, String(w));
      return w;
    });
  }, []);

  const resizeHandle = (
    <div
      onPointerDown={onHandlePointerDown}
      onPointerMove={onHandlePointerMove}
      onPointerUp={onHandlePointerUp}
      style={{
        position: "absolute",
        left: -3,
        top: 0,
        bottom: 0,
        width: 7,
        cursor: "col-resize",
        zIndex: 5
      }}
    />
  );

  if (!concept) {
    return (
      <div style={{ position: "relative", width, flexShrink: 0, borderLeft: `1px solid ${COLOR.border}`, background: COLOR.bg, padding: "16px 18px", color: COLOR.textFaint, fontSize: 13 }}>
        {resizeHandle}
        {details ? "no concept selected" : "Pick an idea on the map to see its topics."}
      </div>
    );
  }
  const incoming = edges.filter((edge) => edge.target === concept.id);
  const outgoing = edges.filter((edge) => edge.source === concept.id);

  return (
    <div style={{ position: "relative", width, flexShrink: 0, minWidth: 0, borderLeft: `1px solid ${COLOR.border}`, background: COLOR.bg }}>
      {resizeHandle}
      <div className="ll-scroll" style={{ height: "100%", overflowY: "auto", padding: "16px 18px", fontSize: 13, overflowWrap: "break-word" }}>
      {details ? (
        <div style={{ fontSize: 11, color: COLOR.textFaint, marginBottom: 4 }}>
          <EntityLink id={concept.id} onInspect={onInspect}>
            {concept.id}
          </EntityLink>
        </div>
      ) : null}
      <div style={{ fontSize: 15, fontWeight: 600, color: COLOR.text }}>{concept.title}</div>
      <div style={{ marginTop: 4, display: "flex", gap: 6, flexWrap: "wrap" }}>
        {conceptKindWords(concept.type, details) ? (
          <Pill color={conceptPillColor(concept.type)}>{conceptKindWords(concept.type, details)}</Pill>
        ) : null}
        {concept.aliases.map((alias) => (
          <Pill key={alias} color="slate">
            {alias}
          </Pill>
        ))}
      </div>

      {concept.description ? <div style={{ marginTop: 12, color: COLOR.text, lineHeight: 1.55 }}>{concept.description}</div> : null}

      <SectionHeader>{details ? "Edges" : "Connections"}</SectionHeader>
      <div style={{ display: "grid", gap: 4 }}>
        {incoming.map((edge) => (
          <div key={`in-${edge.id}`} style={{ display: "flex", gap: 8, alignItems: "baseline", fontSize: 12 }}>
            <span style={{ color: relationStyle(edge.relationType).stroke, width: 78, flexShrink: 0 }}>← {relationStyle(edge.relationType).label}</span>
            <Dim style={{ minWidth: 0, overflowWrap: "anywhere" }}>{details ? edge.source : conceptTitle(edge.source)}</Dim>
          </div>
        ))}
        {outgoing.map((edge) => (
          <div key={`out-${edge.id}`} style={{ display: "flex", gap: 8, alignItems: "baseline", fontSize: 12 }}>
            <span style={{ color: relationStyle(edge.relationType).stroke, width: 78, flexShrink: 0 }}>→ {relationStyle(edge.relationType).label}</span>
            <Dim style={{ minWidth: 0, overflowWrap: "anywhere" }}>{details ? edge.target : conceptTitle(edge.target)}</Dim>
          </div>
        ))}
        {incoming.length === 0 && outgoing.length === 0 ? <Faint>{details ? "no edges" : "none yet"}</Faint> : null}
      </div>

      <SectionHeader>{details ? "Learning objects · mastery estimates" : "Topics"}</SectionHeader>
      {concept.learningObjects.length === 0 ? <Faint>none</Faint> : null}
      {concept.learningObjects.map((lo) => (
        <div
          key={lo.id}
          style={{ display: "grid", gridTemplateColumns: details ? "1fr 80px 40px" : "1fr", gap: 8, alignItems: "center", padding: "6px 0", borderTop: `1px solid ${COLOR.border}`, fontSize: 12 }}
        >
          <span>
            <div style={{ color: COLOR.text }}>{lo.title}</div>
            {details ? (
              <EntityLink id={lo.id} onInspect={onInspect}>
                <Meta>{lo.id}</Meta>
              </EntityLink>
            ) : (
              // The topic's own card holds "I know this" and "Check what I already know" (F28: once only behind its id).
              <span
                role="button"
                data-testid="progress-topic-open"
                onClick={() => onInspect(lo.id)}
                style={{ color: COLOR.amberLink, cursor: "pointer", fontSize: 11 }}
              >
                I know this · Check what I already know ▸
              </span>
            )}
          </span>
          {!details ? null : lo.mastery == null ? (
            <Faint>—</Faint>
          ) : (
            <BlockBar value={lo.mastery} width={8} color={masteryColor(lo.mastery)} />
          )}
          {details ? <Dim style={{ textAlign: "right" }}>{lo.mastery == null ? "" : lo.mastery.toFixed(2)}</Dim> : null}
        </div>
      ))}

      {details ? (
        <>
          <SectionHeader>State</SectionHeader>
          <div style={{ display: "grid", gap: 4, fontSize: 12 }}>
            <div>
              <Faint>questions</Faint> <Dim>{concept.practiceItemCount}</Dim>
            </div>
            <div>
              <Faint>mistakes not yet resolved</Faint>{" "}
              <span style={{ color: concept.openErrorEventCount > 0 ? COLOR.red : COLOR.green }}>{concept.openErrorEventCount}</span>
            </div>
          </div>
        </>
      ) : null}
      </div>
    </div>
  );
}
