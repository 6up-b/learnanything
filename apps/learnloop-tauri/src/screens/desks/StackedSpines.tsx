// Matuschak stacked vertical detour spines (spec §2.2 RP2):
// Up to 4 compressed 36px vertical paper spines pinned to the left edge when branching into
// prerequisites or opening beside. Clicking any spine snaps focus back to that parent at its exact anchor.
import type { CSSProperties } from "react";

export type SpineReadiness = "untested" | "in_progress" | "demonstrated";

export interface StackedSpineItem {
  windowId: string;
  title: string;
  readiness?: SpineReadiness;
  /** Compact page or paragraph anchor label, e.g. "p. 42" or "¶14". */
  locationLabel?: string;
  scrollAnchor?: string | null;
}

export interface StackedSpinesProps {
  spines: readonly StackedSpineItem[];
  /** Maximum visible spines pinned to the left edge (default 4; older ones fold into shelf). */
  maxVisible?: number;
  onSelectSpine: (windowId: string) => void;
  onShowOverflow?: (hidden: readonly StackedSpineItem[]) => void;
}

const MAX_SPINES_DEFAULT = 4;

function readinessDot(readiness: SpineReadiness | undefined): string {
  if (readiness === "demonstrated") return "●";
  if (readiness === "in_progress") return "◌";
  return "○";
}

const RAIL_STYLE: CSSProperties = {
  display: "flex",
  flexDirection: "row",
  alignItems: "stretch",
  flexShrink: 0,
  height: "100%",
  userSelect: "none",
};

const SPINE_BUTTON_STYLE: CSSProperties = {
  width: 36,
  minWidth: 36,
  maxWidth: 36,
  height: "100%",
  padding: "10px 4px",
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "space-between",
  gap: 8,
  // The desk's own paper and rule (desk.css): the spine is the book's edge, so it takes the book's sheet.
  background: "var(--desk-paper)",
  color: "var(--desk-ink)",
  border: "none",
  borderRight: "1px solid var(--desk-rule)",
  cursor: "pointer",
  overflow: "hidden",
};

const ROTATED_TITLE_STYLE: CSSProperties = {
  writingMode: "vertical-rl",
  transform: "rotate(180deg)",
  overflow: "hidden",
  textOverflow: "ellipsis",
  whiteSpace: "nowrap",
  fontSize: 12,
  lineHeight: 1.2,
  flex: 1,
  textAlign: "left",
};

export function StackedSpines({
  spines,
  maxVisible = MAX_SPINES_DEFAULT,
  onSelectSpine,
  onShowOverflow,
}: StackedSpinesProps) {
  if (spines.length === 0) return null;

  const limit = Math.max(1, maxVisible);
  const overflowCount = Math.max(0, spines.length - limit);
  const hiddenSpines = overflowCount > 0 ? spines.slice(0, overflowCount) : [];
  const visibleSpines = overflowCount > 0 ? spines.slice(overflowCount) : spines;

  return (
    <nav
      className="desk-stacked-spines"
      aria-label="stacked detour spines"
      data-stacked-spines=""
      style={RAIL_STYLE}
    >
      {hiddenSpines.length > 0 ? (
        <button
          type="button"
          className="desk-spine-overflow"
          data-spine-overflow=""
          title={`${hiddenSpines.length} older parent${hiddenSpines.length === 1 ? "" : "s"} folded into shelf`}
          aria-label={`${hiddenSpines.length} older parent${hiddenSpines.length === 1 ? "" : "s"} in shelf`}
          onClick={() => onShowOverflow?.(hiddenSpines)}
          style={{
            ...SPINE_BUTTON_STYLE,
            width: 28,
            minWidth: 28,
            maxWidth: 28,
            justifyContent: "center",
            fontSize: 11,
            opacity: 0.78,
          }}
        >
          +{hiddenSpines.length}
        </button>
      ) : null}
      {visibleSpines.map((spine) => {
        const dot = readinessDot(spine.readiness);
        const label = [spine.title, spine.locationLabel].filter(Boolean).join(" · ");
        return (
          <button
            key={spine.windowId}
            type="button"
            className="desk-spine"
            data-spine-window={spine.windowId}
            title={`Return to ${label} (alt+h)`}
            aria-label={`Return to ${label}`}
            onClick={() => onSelectSpine(spine.windowId)}
            style={SPINE_BUTTON_STYLE}
          >
            <span className={`spine-dot rd-${spine.readiness ?? "untested"}`} aria-hidden="true">
              {dot}
            </span>
            <span className="spine-title" style={ROTATED_TITLE_STYLE}>
              {spine.title}
            </span>
            {spine.locationLabel ? (
              <span
                className="spine-loc"
                style={{ fontSize: 10, opacity: 0.72, writingMode: "vertical-rl", transform: "rotate(180deg)" }}
              >
                {spine.locationLabel}
              </span>
            ) : null}
          </button>
        );
      })}
    </nav>
  );
}
