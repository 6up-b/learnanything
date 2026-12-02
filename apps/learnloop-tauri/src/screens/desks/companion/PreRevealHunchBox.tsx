// WB3 DA2: Gentle System-2 Cognitive Forcing Function — optional 1-line pre-reveal hunch
// inside Companion `c`. Pressing Enter on an empty input skips in 1 keystroke; never reaches
// the blind grader.
import { useState, type KeyboardEvent } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";

export interface PreRevealHunchBoxProps {
  /** Automatically skipped for factual/definition lookups. */
  isFactualLookup?: boolean;
  /** Per-desk toggle (default on for conceptual questions). */
  enabled?: boolean;
  onToggleEnabled?: (next: boolean) => void;
  onSubmitHunch: (hunch: string) => void;
  onSkip: () => void;
}

export function PreRevealHunchBox({
  isFactualLookup = false,
  enabled = true,
  onToggleEnabled,
  onSubmitHunch,
  onSkip
}: PreRevealHunchBoxProps) {
  const [value, setValue] = useState("");

  if (isFactualLookup || !enabled) {
    return null;
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter") {
      event.preventDefault();
      const cleaned = value.trim();
      if (!cleaned) {
        onSkip();
      } else {
        onSubmitHunch(cleaned);
        setValue("");
      }
    } else if (event.key === "Escape") {
      event.preventDefault();
      onSkip();
    }
  };

  return (
    <div
      data-testid="pre-reveal-hunch-box"
      style={{
        border: `1px solid ${COLOR.border}`,
        background: COLOR.bgElev,
        borderRadius: 6,
        padding: "8px 10px",
        display: "flex",
        flexDirection: "column",
        gap: 6,
        fontFamily: FONT_MONO
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
        <label htmlFor="companion-pre-reveal-hunch" style={{ fontSize: 11, color: COLOR.textDim }}>
          Quick hunch before I answer? <span style={{ color: COLOR.textFaint }}>(press Enter to skip)</span>
        </label>
        {onToggleEnabled ? (
          <button
            type="button"
            data-testid="hunch-disable-toggle"
            onClick={() => onToggleEnabled(false)}
            style={{
              border: "none",
              background: "transparent",
              color: COLOR.textFaint,
              fontSize: 10,
              fontFamily: FONT_MONO,
              cursor: "pointer"
            }}
          >
            turn off for desk
          </button>
        ) : null}
      </div>
      <div style={{ display: "flex", gap: 6 }}>
        <input
          id="companion-pre-reveal-hunch"
          data-testid="pre-reveal-hunch-input"
          type="text"
          maxLength={600}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="One-line guess or intuition..."
          style={{
            flex: 1,
            background: COLOR.bgInput,
            border: `1px solid ${COLOR.borderStrong}`,
            borderRadius: 4,
            padding: "5px 8px",
            color: COLOR.text,
            fontSize: 12,
            fontFamily: FONT_MONO
          }}
        />
        <button
          type="button"
          data-testid="pre-reveal-hunch-skip"
          onClick={onSkip}
          style={{
            border: `1px solid ${COLOR.border}`,
            background: "transparent",
            color: COLOR.textDim,
            borderRadius: 4,
            padding: "4px 8px",
            fontSize: 11,
            fontFamily: FONT_MONO,
            cursor: "pointer"
          }}
        >
          Skip ↵
        </button>
      </div>
    </div>
  );
}
