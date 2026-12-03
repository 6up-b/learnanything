// Cross-Source Clip Accumulator rail (WB3 WC6, spec §4.6; `a` in READING scope):
// Thin collapsible bottom rail showing `N clips staged` with one-click
// "drop as a comparison table", "drop as quotes" and "clear" actions.
import { useState } from "react";

export interface StagedClip {
  clipId: string;
  extractionId: string;
  spanId: string;
  sourceId?: string | null;
  sourceTitle: string;
  quote: string;
  page?: number | null;
}

export interface ClipAccumulatorRailProps {
  clips: StagedClip[];
  defaultCollapsed?: boolean;
  onDropAsCompareTable: (clips: StagedClip[]) => void;
  onDropAsQuotes: (clips: StagedClip[]) => void;
  onRemoveClip?: (clipId: string) => void;
  onClear: () => void;
}

export function ClipAccumulatorRail({
  clips,
  defaultCollapsed = false,
  onDropAsCompareTable,
  onDropAsQuotes,
  onRemoveClip,
  onClear,
}: ClipAccumulatorRailProps) {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);

  if (clips.length === 0) return null;

  const label = clips.length === 1 ? "1 clip staged" : `${clips.length} clips staged`;

  return (
    <div className="wb3-clip-rail" role="region" aria-label="Clip accumulator" data-clip-count={clips.length}>
      <div className="wb3-clip-bar">
        <button
          type="button"
          className="wb3-clip-toggle"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((now) => !now)}
        >
          {collapsed ? "▸" : "▾"} {label}
        </button>
        <div className="wb3-clip-actions">
          <button type="button" onClick={() => onDropAsCompareTable(clips)}>
            drop as a comparison table
          </button>
          <button type="button" onClick={() => onDropAsQuotes(clips)}>
            drop as quotes
          </button>
          <button type="button" onClick={onClear}>
            clear
          </button>
        </div>
      </div>
      {!collapsed ? (
        <div className="wb3-clip-chips">
          {clips.map((clip) => (
            <span key={clip.clipId} className="wb3-clip-chip" data-clip-id={clip.clipId}>
              <span className="wb3-clip-src">§ {clip.sourceTitle}</span>
              <span className="wb3-clip-snippet">{clip.quote.slice(0, 64)}</span>
              {onRemoveClip ? (
                <button
                  type="button"
                  className="wb3-clip-rm"
                  aria-label={`Remove clip from ${clip.sourceTitle}`}
                  onClick={() => onRemoveClip(clip.clipId)}
                >
                  ×
                </button>
              ) : null}
            </span>
          ))}
        </div>
      ) : null}
    </div>
  );
}
