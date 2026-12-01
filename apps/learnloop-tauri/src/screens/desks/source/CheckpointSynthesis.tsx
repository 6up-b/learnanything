// Optional 1-sentence (~15 words) Checkpoint Synthesis gate at the end of core sections (WB3 FI6).
// Never forced, dismissible with Esc or Skip; submits a Tier-2 learner pad block (never graded).

import { useState } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";

export function CheckpointSynthesis({
  sectionId,
  sectionTitle,
  onSaveToPad,
  onStartMic,
  onSkip,
}: {
  sectionId: string;
  sectionTitle?: string | null;
  onSaveToPad: (payload: { sectionId: string; text: string }) => void;
  onStartMic?: (sectionId: string) => void;
  onSkip?: (sectionId: string) => void;
}) {
  const [text, setText] = useState("");
  const [dismissed, setDismissed] = useState(false);
  const [saved, setSaved] = useState(false);

  if (dismissed) return null;

  const trimmed = text.trim();
  const wordCount = trimmed ? trimmed.split(/\s+/).length : 0;

  const handleSave = () => {
    if (!trimmed) return;
    onSaveToPad({ sectionId, text: trimmed });
    setSaved(true);
  };

  const handleSkip = () => {
    setDismissed(true);
    onSkip?.(sectionId);
  };

  if (saved) {
    return (
      <div
        role="status"
        data-checkpoint-synthesis={sectionId}
        data-saved="true"
        style={{
          margin: "10px 0",
          padding: "6px 10px",
          background: COLOR.bgElev,
          border: `1px solid ${COLOR.border}`,
          borderLeft: `2px solid ${COLOR.green}`,
          borderRadius: 4,
          fontFamily: FONT_MONO,
          fontSize: 11,
          color: COLOR.textDim,
        }}
      >
        ✓ Saved synthesis to desk pad.
      </div>
    );
  }

  return (
    <div
      data-checkpoint-synthesis={sectionId}
      style={{
        margin: "10px 0",
        padding: "8px 10px",
        background: COLOR.bgElev,
        border: `1px solid ${COLOR.border}`,
        borderRadius: 4,
        fontFamily: FONT_MONO,
        fontSize: 11,
        color: COLOR.text,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6 }}>
        <span style={{ color: COLOR.textDim, fontStyle: "italic" }}>
          One sentence (~15 words) capturing the core move{sectionTitle ? ` in ${sectionTitle}` : " here"}?
        </span>
        {wordCount > 0 ? (
          <span
            data-checkpoint-words=""
            style={{ fontSize: 10, color: wordCount > 24 ? COLOR.amber : COLOR.textFaint }}
          >
            {wordCount} words
          </span>
        ) : null}
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <input
          type="text"
          aria-label="One-sentence section synthesis"
          placeholder="e.g. Factorizing q(Z) turns intractable marginalization into coordinate ascent on the ELBO…"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && trimmed) {
              e.preventDefault();
              handleSave();
            } else if (e.key === "Escape") {
              e.preventDefault();
              handleSkip();
            }
          }}
          style={{
            flex: 1,
            background: COLOR.bgInput,
            border: `1px solid ${COLOR.border}`,
            borderRadius: 3,
            padding: "4px 8px",
            color: COLOR.text,
            fontFamily: FONT_MONO,
            fontSize: 11,
          }}
        />
        <button
          type="button"
          disabled={!trimmed}
          onClick={handleSave}
          style={{
            border: `1px solid ${trimmed ? COLOR.amber : COLOR.border}`,
            background: "transparent",
            color: trimmed ? COLOR.amber : COLOR.textFaint,
            fontFamily: FONT_MONO,
            fontSize: 10,
            padding: "4px 8px",
            borderRadius: 3,
            cursor: trimmed ? "pointer" : "not-allowed",
            whiteSpace: "nowrap",
          }}
        >
          ↵ save to pad
        </button>
        {onStartMic ? (
          <button
            type="button"
            onClick={() => onStartMic(sectionId)}
            style={{
              border: `1px solid ${COLOR.border}`,
              background: "transparent",
              color: COLOR.cyan,
              fontFamily: FONT_MONO,
              fontSize: 10,
              padding: "4px 7px",
              borderRadius: 3,
              cursor: "pointer",
            }}
          >
            mic
          </button>
        ) : null}
        <button
          type="button"
          onClick={handleSkip}
          style={{
            border: 0,
            background: "transparent",
            color: COLOR.textDim,
            fontFamily: FONT_MONO,
            fontSize: 10,
            padding: "4px 6px",
            cursor: "pointer",
          }}
        >
          skip
        </button>
      </div>
    </div>
  );
}
