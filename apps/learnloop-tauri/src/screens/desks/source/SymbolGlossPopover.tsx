// ScholarPhi position-sensitive hover gloss pill (WB3 FI1).
// Renders <100ms from the cached section symbol index and strictly masks veiled entries.

import { useEffect } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { deskEventBus } from "../deskEventBus";

export type ReadinessStatus = "demonstrated" | "in_progress" | "unread" | "veiled";

export interface SymbolGlossEntry {
  defId?: string;
  symbolLatex: string;
  normalizedKey?: string;
  shortGloss: string;
  conventionNote?: string | null;
  definingSpanId: string;
  definingEqLabel?: string | null;
  learningObjectId?: string | null;
  readiness?: ReadinessStatus;
  veiled?: boolean;
  hasFormulaDag?: boolean;
}

const READINESS_META: Record<ReadinessStatus, { dot: string; label: string; color: string }> = {
  demonstrated: { dot: "●", label: "demonstrated", color: COLOR.green },
  in_progress: { dot: "◌", label: "in progress", color: COLOR.amber },
  unread: { dot: "○", label: "unread", color: COLOR.textDim },
  veiled: { dot: "·", label: "veiled", color: COLOR.textFaint },
};

export function SymbolGlossPopover({
  entry,
  extractionId,
  onOpenDag,
  onJump,
  onClose,
}: {
  entry: SymbolGlossEntry;
  extractionId?: string | null;
  onOpenDag?: (entry: SymbolGlossEntry) => void;
  onJump?: (spanId: string) => void;
  onClose?: () => void;
}) {
  const isVeiled = Boolean(entry.veiled || entry.readiness === "veiled");
  const status: ReadinessStatus = isVeiled ? "veiled" : (entry.readiness ?? "unread");
  const badge = READINESS_META[status];

  useEffect(() => {
    if (isVeiled) return;
    deskEventBus.emit("flow:symbolLookup", {
      symbolLatex: entry.symbolLatex,
      normalizedKey: entry.normalizedKey,
      shortGloss: entry.shortGloss,
      extractionId: extractionId ?? null,
      spanId: entry.definingSpanId,
    });
    deskEventBus.emit("elastic:highlight", {
      symbol: entry.symbolLatex,
      extractionId: extractionId ?? null,
      spanId: entry.definingSpanId,
      source: "prose",
    });
    return () => {
      deskEventBus.emit("elastic:clear", { symbol: entry.symbolLatex, source: "prose" });
    };
  }, [entry.definingSpanId, entry.normalizedKey, entry.shortGloss, entry.symbolLatex, extractionId, isVeiled]);

  return (
    <div
      role="tooltip"
      aria-label={isVeiled ? "Symbol gloss veiled" : `Symbol gloss for ${entry.symbolLatex}`}
      data-symbol-gloss=""
      data-veiled={isVeiled ? "true" : "false"}
      style={{
        display: "inline-flex",
        flexWrap: "wrap",
        alignItems: "center",
        gap: 8,
        padding: "6px 10px",
        background: COLOR.bgElev,
        border: `1px solid ${isVeiled ? COLOR.border : COLOR.borderStrong}`,
        borderRadius: 4,
        fontFamily: FONT_MONO,
        fontSize: 11,
        color: COLOR.text,
        boxShadow: "0 4px 14px rgba(0, 0, 0, 0.22)",
        maxWidth: 520,
      }}
    >
      {isVeiled ? (
        <span style={{ color: COLOR.textDim, fontStyle: "italic" }}>
          ••• · veiled during cold check
        </span>
      ) : (
        <>
          <span
            data-gloss-symbol=""
            style={{
              fontWeight: 600,
              color: COLOR.amber,
              display: "inline-flex",
              alignItems: "center",
            }}
          >
            <MarkdownMath value={`$${entry.symbolLatex}$`} />
          </span>
          <span style={{ color: COLOR.textFaint }}>·</span>
          <span data-gloss-text="" style={{ fontWeight: 500 }}>
            {entry.shortGloss}
          </span>
          {entry.conventionNote ? (
            <span
              data-gloss-convention=""
              style={{
                fontSize: 10,
                padding: "1px 5px",
                borderRadius: 2,
                background: COLOR.washAmber,
                color: COLOR.amber,
              }}
            >
              {entry.conventionNote}
            </span>
          ) : null}
          {entry.definingEqLabel ? (
            <span data-gloss-eq="" style={{ color: COLOR.textDim }}>
              defined {entry.definingEqLabel}
            </span>
          ) : null}
          <span
            data-gloss-readiness={status}
            title={badge.label}
            style={{ color: badge.color, whiteSpace: "nowrap" }}
          >
            {badge.dot} {badge.label}
          </span>
          {onOpenDag && entry.hasFormulaDag !== false ? (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onOpenDag(entry);
              }}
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
              formula map ▾
            </button>
          ) : null}
          {onJump ? (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onJump(entry.definingSpanId);
              }}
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
              jump
            </button>
          ) : null}
        </>
      )}
      {onClose ? (
        <button
          type="button"
          aria-label="Close symbol gloss"
          onClick={(e) => {
            e.stopPropagation();
            onClose();
          }}
          style={{
            border: 0,
            background: "transparent",
            color: COLOR.textFaint,
            fontFamily: FONT_MONO,
            fontSize: 11,
            padding: "0 2px",
            cursor: "pointer",
          }}
        >
          ×
        </button>
      ) : null}
    </div>
  );
}
