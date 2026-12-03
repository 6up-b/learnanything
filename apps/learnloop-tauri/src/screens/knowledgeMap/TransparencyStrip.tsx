// Knowledge Map Transparency Strip & Capability Receipts Panel (spec §5 KM, WB3-6):
// Calm `Recently Moved to ●` top strip, `Whole Library | Active Goal/Quest` & `Off | 7d | 30d` controls,
// `CapabilityReceipts` timeline panel, and Marimo asymmetric `↑ Prereqs / ↓ Unlocks` buttons.
import type { CSSProperties } from "react";
import { COLOR, Faint, FONT_MONO } from "../../components/term";

export type KnowledgeMapScope = "library" | "goal";
export type DeltaWindow = "off" | "7d" | "30d";
export type ConeDirection = "none" | "upstream" | "downstream";

export interface ProgressMovedItem {
  id: string;
  kind: "facet" | "lo";
  title: string;
  movedAt: string;
  facetId?: string | null;
  learningObjectId?: string | null;
}

export interface ProgressSummaryData {
  since: string;
  days: number;
  movedToDemonstrated: readonly ProgressMovedItem[];
  allMovedCount?: number;
  pendingColdCheckCount: number;
}

export interface DeltaEntry {
  id: string;
  title?: string;
  beforeDepth: number;
  currentDepth: number;
  delta: number;
  beforeDemonstrated: boolean;
  currentDemonstrated: boolean;
  newlyDemonstrated: boolean;
}

export interface DeltaSnapshotData {
  windowDays: number;
  beforeAt?: string;
  facets: readonly DeltaEntry[];
  learningObjects: readonly DeltaEntry[];
}

export interface CapabilityReceiptItem {
  receiptId: string;
  createdAt: string;
  stage: "attempted" | "worked_with_help" | "demonstrated_cold" | "teach_back";
  symbol: string;
  label: string;
  surface?: string;
  spoken?: boolean;
  padId?: string | null;
  blockId?: string | null;
  attemptId?: string | null;
  deepLink?: string | null;
}

export interface DependencyConeData {
  targetId: string;
  upstreamLoIds: readonly string[];
  downstreamLoIds: readonly string[];
  upstreamFacetIds: readonly string[];
  downstreamFacetIds: readonly string[];
}

function shortDate(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso.slice(0, 10);
  return parsed.toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
}

function chipButtonStyle(active: boolean): CSSProperties {
  return {
    background: active ? "#241d12" : "transparent",
    border: `1px solid ${active ? COLOR.amber : COLOR.border}`,
    color: active ? COLOR.amber : COLOR.textDim,
    fontFamily: FONT_MONO,
    fontSize: 11,
    padding: "1px 7px",
    cursor: "pointer",
  };
}

export function TransparencyStrip({
  summary,
  scope,
  onScopeChange,
  hasActiveGoal = false,
  goalReadinessCounts,
  deltaWindow,
  onDeltaWindowChange,
  onSelectMovedItem,
}: {
  summary: ProgressSummaryData | null;
  scope: KnowledgeMapScope;
  onScopeChange: (scope: KnowledgeMapScope) => void;
  hasActiveGoal?: boolean;
  goalReadinessCounts?: { demonstrated: number; inProgress: number; untested: number } | null;
  deltaWindow: DeltaWindow;
  onDeltaWindowChange: (window: DeltaWindow) => void;
  onSelectMovedItem?: (item: ProgressMovedItem) => void;
}) {
  const moved = (summary?.movedToDemonstrated ?? []).slice(0, 4);
  const pendingCount = summary?.pendingColdCheckCount ?? 0;

  return (
    <div
      data-km-transparency-strip=""
      style={{
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 10,
        padding: "6px 10px",
        marginBottom: 8,
        border: `1px solid ${COLOR.border}`,
        background: COLOR.bgElev,
        fontFamily: FONT_MONO,
        fontSize: 11,
        flexShrink: 0,
      }}
    >
      {/* Calm top strip: Recently Moved to ● */}
      <div
        data-km-recently-moved=""
        style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 6, minWidth: 0 }}
      >
        <Faint>
          {summary ? `Since ${shortDate(summary.since)}` : "Recent progress"} ·
        </Faint>
        <span style={{ color: COLOR.green }}>Lately shown on your own ●:</span>
        {moved.length === 0 ? (
          <Faint>none yet</Faint>
        ) : (
          moved.map((item, idx) => (
            <span key={`${item.kind}:${item.id}`}>
              <button
                type="button"
                data-km-moved-item={item.id}
                onClick={() => onSelectMovedItem?.(item)}
                style={{
                  background: "transparent",
                  border: "none",
                  padding: 0,
                  color: COLOR.text,
                  fontFamily: FONT_MONO,
                  fontSize: 11,
                  textDecoration: "underline",
                  textDecorationColor: COLOR.borderStrong,
                  cursor: "pointer",
                }}
              >
                {item.title}
              </button>
              {idx < moved.length - 1 ? <Faint>, </Faint> : null}
            </span>
          ))
        )}
        <Faint>·</Faint>
        <span data-km-pending-checks="" style={{ color: pendingCount > 0 ? COLOR.amber : COLOR.textFaint }}>
          {pendingCount} cold check{pendingCount === 1 ? "" : "s"} pending ◌
        </span>
      </div>

      {/* Scope & Delta controls */}
      <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
        <span role="group" aria-label="knowledge map scope" style={{ display: "inline-flex", gap: 3, alignItems: "center" }}>
          <button
            type="button"
            aria-pressed={scope === "library"}
            data-km-scope="library"
            onClick={() => onScopeChange("library")}
            style={chipButtonStyle(scope === "library")}
          >
            Whole Library
          </button>
          <button
            type="button"
            aria-pressed={scope === "goal"}
            data-km-scope="goal"
            disabled={!hasActiveGoal && scope !== "goal"}
            onClick={() => onScopeChange("goal")}
            style={{
              ...chipButtonStyle(scope === "goal"),
              opacity: !hasActiveGoal && scope !== "goal" ? 0.5 : 1,
            }}
          >
            Active Goal/Quest
          </button>
          {scope === "goal" && goalReadinessCounts ? (
            <span data-km-goal-counts="" style={{ marginLeft: 4, color: COLOR.textDim }}>
              {goalReadinessCounts.demonstrated} ● · {goalReadinessCounts.inProgress} ◌ · {goalReadinessCounts.untested} ○
            </span>
          ) : null}
        </span>

        <span role="group" aria-label="delta overlay window" style={{ display: "inline-flex", gap: 3, alignItems: "center" }}>
          <Faint>Change:</Faint>
          {(["off", "7d", "30d"] as const).map((win) => (
            <button
              key={win}
              type="button"
              aria-pressed={deltaWindow === win}
              data-km-delta={win}
              onClick={() => onDeltaWindowChange(win)}
              style={chipButtonStyle(deltaWindow === win)}
            >
              {win === "off" ? "Off" : win}
            </button>
          ))}
        </span>
      </div>
    </div>
  );
}

export function CapabilityReceiptsPanel({
  targetLabel,
  receipts,
  coneDirection,
  onConeDirectionChange,
  upstreamCount,
  downstreamCount,
  onOpenDeepLink,
}: {
  targetLabel?: string;
  receipts: readonly CapabilityReceiptItem[];
  coneDirection: ConeDirection;
  onConeDirectionChange: (direction: ConeDirection) => void;
  upstreamCount?: number;
  downstreamCount?: number;
  onOpenDeepLink?: (deepLink: string, receipt: CapabilityReceiptItem) => void;
}) {
  const toggleCone = (dir: "upstream" | "downstream") => {
    onConeDirectionChange(coneDirection === dir ? "none" : dir);
  };

  return (
    <div data-km-receipts-panel="" style={{ marginTop: 10 }}>
      {/* Marimo asymmetric dependency cone buttons */}
      <div
        role="group"
        aria-label="dependency cone highlight"
        style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 8 }}
      >
        <button
          type="button"
          aria-pressed={coneDirection === "upstream"}
          data-km-cone-btn="upstream"
          onClick={() => toggleCone("upstream")}
          style={chipButtonStyle(coneDirection === "upstream")}
        >
          ↑ Prereqs{upstreamCount != null ? ` (${upstreamCount})` : ""}
        </button>
        <button
          type="button"
          aria-pressed={coneDirection === "downstream"}
          data-km-cone-btn="downstream"
          onClick={() => toggleCone("downstream")}
          style={chipButtonStyle(coneDirection === "downstream")}
        >
          ↓ Unlocks{downstreamCount != null ? ` (${downstreamCount})` : ""}
        </button>
      </div>

      {/* Capability Receipts timeline */}
      <div style={{ fontSize: 11, color: COLOR.textDim, marginBottom: 4, fontFamily: FONT_MONO }}>
        Capability Receipts{targetLabel ? ` · ${targetLabel}` : ""}
      </div>
      {receipts.length === 0 ? (
        <Faint style={{ fontSize: 11 }}>No capability receipts recorded yet.</Faint>
      ) : (
        <ol
          data-km-receipts-list=""
          style={{ listStyle: "none", margin: 0, padding: 0, display: "flex", flexDirection: "column", gap: 4 }}
        >
          {receipts.map((receipt) => {
            const color =
              receipt.stage === "demonstrated_cold"
                ? COLOR.green
                : receipt.stage === "teach_back"
                  ? COLOR.cyan
                  : receipt.stage === "worked_with_help"
                    ? COLOR.amber
                    : COLOR.textFaint;
            return (
              <li
                key={receipt.receiptId}
                data-km-receipt-stage={receipt.stage}
                style={{
                  display: "flex",
                  alignItems: "baseline",
                  justifyContent: "space-between",
                  gap: 6,
                  fontSize: 11,
                  fontFamily: FONT_MONO,
                  padding: "2px 0",
                  borderBottom: `1px dashed ${COLOR.border}`,
                }}
              >
                <span>
                  <Faint>{shortDate(receipt.createdAt)} </Faint>
                  <span style={{ color }}>{receipt.symbol}</span>{" "}
                  <span style={{ color: COLOR.text }}>{receipt.label}</span>
                  {receipt.surface ? <Faint> ({receipt.surface})</Faint> : null}
                </span>
                {receipt.deepLink ? (
                  <button
                    type="button"
                    data-km-receipt-link={receipt.receiptId}
                    onClick={() => onOpenDeepLink?.(receipt.deepLink!, receipt)}
                    style={{
                      background: "transparent",
                      border: "none",
                      color: COLOR.amberLink,
                      fontFamily: FONT_MONO,
                      fontSize: 10,
                      cursor: "pointer",
                      padding: 0,
                      flexShrink: 0,
                    }}
                    title={receipt.deepLink}
                  >
                    open ↗
                  </button>
                ) : null}
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
