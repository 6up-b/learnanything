// LiquidText frozen same-book pin strip (WB3 FI5).
// Holds up to 2 pinned excerpts, collapsible, max height 140px, synced to deskEventBus.

import { useEffect, useState } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { deskEventBus } from "../deskEventBus";

export const MAX_PINNED_EXCERPTS = 2;

export interface PinnedExcerpt {
  spanId: string;
  label?: string | null;
  excerptMd: string;
}

export function PinStrip({
  extractionId,
  pins,
  onUnpin,
  onJump,
}: {
  extractionId: string;
  pins: PinnedExcerpt[];
  onUnpin: (spanId: string) => void;
  onJump?: (spanId: string) => void;
}) {
  const [collapsed, setCollapsed] = useState(false);
  const visiblePins = pins.slice(0, MAX_PINNED_EXCERPTS);

  useEffect(() => {
    deskEventBus.emit("flow:pinChange", {
      extractionId,
      pinnedSpanIds: visiblePins.map((p) => p.spanId),
    });
  }, [extractionId, visiblePins.map((p) => p.spanId).join("|")]);

  if (visiblePins.length === 0) return null;

  return (
    <div
      role="region"
      aria-label="Pinned excerpts"
      data-pin-strip=""
      style={{
        position: "sticky",
        top: 0,
        zIndex: 7,
        maxHeight: 140,
        overflowY: "auto",
        background: COLOR.bgElev,
        borderBottom: `1px solid ${COLOR.borderStrong}`,
        padding: "6px 10px",
        fontFamily: FONT_MONO,
        fontSize: 11,
        color: COLOR.text,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: collapsed ? 0 : 6 }}>
        <button
          type="button"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((v) => !v)}
          style={{
            border: 0,
            background: "transparent",
            color: COLOR.amber,
            fontFamily: FONT_MONO,
            fontSize: 10,
            fontWeight: 600,
            padding: 0,
            cursor: "pointer",
          }}
        >
          {collapsed ? "▸" : "▾"} Pinned ({visiblePins.length}/{MAX_PINNED_EXCERPTS})
        </button>
      </div>

      {!collapsed ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {visiblePins.map((pin) => (
            <div
              key={pin.spanId}
              data-pinned-span={pin.spanId}
              style={{
                display: "flex",
                alignItems: "flex-start",
                justifyContent: "space-between",
                gap: 8,
                padding: "4px 8px",
                background: COLOR.bg,
                border: `1px solid ${COLOR.border}`,
                borderLeft: `2px solid ${COLOR.amber}`,
                borderRadius: 3,
              }}
            >
              <div style={{ flex: 1, minWidth: 0, overflow: "hidden" }}>
                {pin.label ? (
                  <div style={{ fontSize: 10, color: COLOR.textDim, marginBottom: 2 }}>{pin.label}</div>
                ) : null}
                <div style={{ fontSize: 11, lineHeight: 1.4 }}>
                  <MarkdownMath value={pin.excerptMd} />
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
                {onJump ? (
                  <button
                    type="button"
                    onClick={() => onJump(pin.spanId)}
                    style={{
                      border: 0,
                      background: "transparent",
                      color: COLOR.amberLink,
                      fontFamily: FONT_MONO,
                      fontSize: 10,
                      cursor: "pointer",
                      padding: 0,
                    }}
                  >
                    jump
                  </button>
                ) : null}
                <button
                  type="button"
                  aria-label={`Unpin ${pin.label ?? pin.spanId}`}
                  onClick={() => onUnpin(pin.spanId)}
                  style={{
                    border: 0,
                    background: "transparent",
                    color: COLOR.textFaint,
                    fontFamily: FONT_MONO,
                    fontSize: 11,
                    cursor: "pointer",
                    padding: "0 2px",
                  }}
                >
                  ×
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
