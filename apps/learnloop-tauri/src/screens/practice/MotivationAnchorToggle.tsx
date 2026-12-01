// WB3 DA8: Strictly post-answer collapsed autobiographical Motivation Anchor toggle
// ("why I saved this ▸"), scoped to user-authored or goal/Quest-linked items only.
// Completely hidden pre-answer to preserve cold blindness.
import { useState } from "react";
import { COLOR, FONT_MONO } from "../../components/term";

export interface MotivationAnchorData {
  practiceItemId: string;
  toggleLabel?: string;
  originSummary: string;
  excerpt?: string | null;
  originKind?: string;
  createdAt?: string | null;
}

export interface MotivationAnchorToggleProps {
  answered: boolean;
  anchor: MotivationAnchorData | null | undefined;
}

export function MotivationAnchorToggle({ answered, anchor }: MotivationAnchorToggleProps) {
  const [expanded, setExpanded] = useState(false);

  // Strict DA8 invariant: never render anything before the learner has answered.
  if (!answered || !anchor) {
    return null;
  }

  return (
    <div
      data-testid="motivation-anchor"
      style={{ fontFamily: FONT_MONO, fontSize: 11, color: COLOR.textDim, marginTop: 6 }}
    >
      <button
        type="button"
        data-testid="motivation-anchor-toggle"
        aria-expanded={expanded}
        onClick={() => setExpanded((prev) => !prev)}
        style={{
          border: "none",
          background: "transparent",
          padding: 0,
          color: COLOR.textFaint,
          fontFamily: FONT_MONO,
          fontSize: 11,
          cursor: "pointer"
        }}
      >
        {expanded ? "why I saved this ▾" : anchor.toggleLabel || "why I saved this ▸"}
      </button>
      {expanded ? (
        <div
          data-testid="motivation-anchor-body"
          style={{
            marginTop: 4,
            padding: "6px 10px",
            borderLeft: `2px solid ${COLOR.borderStrong}`,
            color: COLOR.textDim,
            lineHeight: 1.45
          }}
        >
          {anchor.originSummary}
        </div>
      ) : null}
    </div>
  );
}
