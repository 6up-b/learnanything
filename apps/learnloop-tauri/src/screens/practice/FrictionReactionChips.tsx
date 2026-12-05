// WB3 DA7: Optional 1-tap Metacognitive Friction Chips shown post-grading on both
// passes and misses (parroting · fuzzy why · wall of text · already solid), plus a
// 1-click "Return to passage + c" bridge for parroting / fuzzy_why. Never touches FSRS.
import { useState } from "react";
import { COLOR, FONT_MONO } from "../../components/term";

export type AttemptReactionCode = "parroting" | "fuzzy_why" | "wall_of_text" | "already_solid";

export interface ReturnBridgeInfo {
  available: boolean;
  label: string;
  extractionId?: string | null;
  spanId?: string | null;
  deskId?: string | null;
  deepLink?: string | null;
}

export const FRICTION_CHIPS: { code: AttemptReactionCode; label: string }[] = [
  { code: "parroting", label: "I repeated it" },
  { code: "fuzzy_why", label: "not sure why" },
  { code: "wall_of_text", label: "too much text" },
  { code: "already_solid", label: "knew it already" }
];

export interface FrictionReactionChipsProps {
  attemptId: string;
  selected?: AttemptReactionCode | null;
  returnBridge?: ReturnBridgeInfo | null;
  onSelect: (attemptId: string, reaction: AttemptReactionCode) => void | Promise<ReturnBridgeInfo | null | void>;
  onOpenReturnBridge?: (bridge: ReturnBridgeInfo) => void;
}

export function FrictionReactionChips({
  attemptId,
  selected: controlledSelected,
  returnBridge: initialBridge = null,
  onSelect,
  onOpenReturnBridge
}: FrictionReactionChipsProps) {
  const [localSelected, setLocalSelected] = useState<AttemptReactionCode | null>(null);
  const [bridge, setBridge] = useState<ReturnBridgeInfo | null>(initialBridge);
  const active = controlledSelected !== undefined ? controlledSelected : localSelected;
  const effectiveBridge = initialBridge ?? bridge;
  const showBridge = (active === "parroting" || active === "fuzzy_why") && Boolean(effectiveBridge?.available);

  const handleClick = async (code: AttemptReactionCode) => {
    setLocalSelected(code);
    const result = await onSelect(attemptId, code);
    if (result && typeof result === "object" && "available" in result) {
      setBridge(result);
    }
  };

  return (
    <div
      data-testid="friction-reaction-chips"
      role="group"
      aria-label="How did your understanding feel? (optional)"
      style={{
        display: "flex",
        alignItems: "center",
        flexWrap: "wrap",
        gap: 8,
        fontSize: 11,
        fontFamily: FONT_MONO,
        color: COLOR.textDim
      }}
    >
      <span style={{ color: COLOR.textFaint }}>Note:</span>
      {FRICTION_CHIPS.map((chip, index) => {
        const isSelected = active === chip.code;
        return (
          <span key={chip.code} style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            {index > 0 ? <span aria-hidden="true">·</span> : null}
            <button
              type="button"
              data-testid={`reaction-chip-${chip.code}`}
              aria-pressed={isSelected}
              onClick={() => void handleClick(chip.code)}
              style={{
                border: `1px solid ${isSelected ? COLOR.amber : COLOR.border}`,
                background: isSelected ? COLOR.washAmber : "transparent",
                color: isSelected ? COLOR.amberLink : COLOR.textDim,
                borderRadius: 12,
                padding: "2px 8px",
                fontSize: 11,
                fontFamily: FONT_MONO,
                cursor: "pointer"
              }}
            >
              {chip.label}
            </button>
          </span>
        );
      })}
      {showBridge && effectiveBridge ? (
        <button
          type="button"
          data-testid="reaction-return-bridge"
          onClick={() => onOpenReturnBridge?.(effectiveBridge)}
          style={{
            border: `1px solid ${COLOR.cyan}`,
            background: COLOR.washCyan,
            color: COLOR.text,
            borderRadius: 4,
            padding: "2px 8px",
            fontSize: 11,
            fontFamily: FONT_MONO,
            cursor: "pointer",
            marginLeft: 4
          }}
        >
          {effectiveBridge.label || "Return to passage + c"}
        </button>
      ) : null}
    </div>
  );
}
