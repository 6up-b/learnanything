// Fluid Documents inline interline peek card with CiteSee ○/◌/● provenance (WB3 FI2).
// Splits the reading flow softly under the current paragraph and collapses cleanly on Esc.

import { useEffect } from "react";
import { screenLeavesKey } from "../../../app/keymap";
import { COLOR, FONT_MONO } from "../../../components/term";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { FitMath } from "../fitMath";
import type { ReadinessStatus } from "./SymbolGlossPopover";

export interface FluidPeekData {
  extractionId: string;
  spanId?: string | null;
  targetRef?: string | null;
  title: string;
  excerptMd: string;
  veiled?: boolean;
  message?: string | null;
  provenance?: {
    status: ReadinessStatus;
    dot: string;
    seen?: boolean;
    loId?: string | null;
  };
}

const PROVENANCE_COLOR: Record<ReadinessStatus, string> = {
  demonstrated: COLOR.green,
  in_progress: COLOR.amber,
  unread: COLOR.textDim,
  veiled: COLOR.textFaint,
};

export function FluidPeekCard({
  peek,
  onOpenBeside,
  onAskCompanion,
  onClose,
}: {
  peek: FluidPeekData;
  onOpenBeside?: (peek: FluidPeekData) => void;
  onAskCompanion?: (peek: FluidPeekData) => void;
  onClose: () => void;
}) {
  const isVeiled = Boolean(peek.veiled || peek.provenance?.status === "veiled");
  const status: ReadinessStatus = isVeiled ? "veiled" : (peek.provenance?.status ?? "unread");
  const dot = peek.provenance?.dot ?? (status === "demonstrated" ? "●" : status === "in_progress" ? "◌" : "○");

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (screenLeavesKey(event)) return;
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  return (
    <aside
      aria-label={isVeiled ? "Fluid peek veiled" : `Inline peek: ${peek.title}`}
      data-fluid-peek=""
      data-veiled={isVeiled ? "true" : "false"}
      style={{
        margin: "8px 0 12px 12px",
        padding: "10px 12px",
        background: COLOR.bgElev,
        border: `1px solid ${COLOR.border}`,
        borderLeft: `3px solid ${PROVENANCE_COLOR[status]}`,
        borderRadius: 4,
        fontFamily: FONT_MONO,
        fontSize: 12,
        color: COLOR.text,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, marginBottom: 6 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <span
            data-citesee-dot={status}
            title={status}
            style={{ color: PROVENANCE_COLOR[status], fontSize: 12 }}
          >
            {dot}
          </span>
          <span style={{ fontWeight: 600 }}>
            {isVeiled ? "veiled during cold check" : peek.title}
          </span>
          <span style={{ fontSize: 10, color: COLOR.textDim }}>
            {status.replace("_", " ")}
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {!isVeiled && onOpenBeside && peek.spanId ? (
            <button
              type="button"
              onClick={() => onOpenBeside(peek)}
              style={{
                border: `1px solid ${COLOR.border}`,
                background: "transparent",
                color: COLOR.amberLink,
                fontFamily: FONT_MONO,
                fontSize: 10,
                padding: "1px 6px",
                borderRadius: 2,
                cursor: "pointer",
              }}
            >
              Open beside
            </button>
          ) : null}
          {!isVeiled && onAskCompanion ? (
            <button
              type="button"
              onClick={() => onAskCompanion(peek)}
              style={{
                border: `1px solid ${COLOR.border}`,
                background: "transparent",
                color: COLOR.cyan,
                fontFamily: FONT_MONO,
                fontSize: 10,
                padding: "1px 6px",
                borderRadius: 2,
                cursor: "pointer",
              }}
            >
              Ask c
            </button>
          ) : null}
          <button
            type="button"
            aria-label="Collapse inline peek"
            onClick={onClose}
            style={{
              border: 0,
              background: "transparent",
              color: COLOR.textFaint,
              fontFamily: FONT_MONO,
              fontSize: 10,
              cursor: "pointer",
            }}
          >
            Esc ×
          </button>
        </div>
      </div>

      {isVeiled ? (
        <div style={{ color: COLOR.textDim, fontStyle: "italic", fontSize: 11 }}>
          {peek.message ?? "Protected while an inline cold check is open."}
        </div>
      ) : (
        <div data-fluid-peek-body="" style={{ lineHeight: 1.6 }}>
          <FitMath><MarkdownMath value={peek.excerptMd} /></FitMath>
        </div>
      )}
    </aside>
  );
}
