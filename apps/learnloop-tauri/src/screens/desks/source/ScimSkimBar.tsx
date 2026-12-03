// Scim faceted structural skim bar & span tint helper (WB3 FI4).
// Toggles Definitions · Core Claims · Assumptions · Limits; dims untagged prose to 45%.

import type { CSSProperties } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";

export type SkimFacetKind =
  | "definition"
  | "core_claim"
  | "assumption"
  | "limit_or_counterexample";

export interface SkimFacetTag {
  spanId: string;
  facet: SkimFacetKind;
  confidence?: number;
  excerpt?: string;
  veiled?: boolean;
}

export const SKIM_FACET_META: Record<
  SkimFacetKind,
  { label: string; color: string; wash: string }
> = {
  definition: { label: "Definitions", color: COLOR.cyan, wash: COLOR.washCyan },
  core_claim: { label: "Main points", color: COLOR.amber, wash: COLOR.washAmber },
  assumption: { label: "Assumptions", color: COLOR.purpleText, wash: COLOR.washPurple },
  limit_or_counterexample: { label: "Where it fails", color: COLOR.red, wash: COLOR.washRed },
};

export const ALL_SKIM_FACETS: SkimFacetKind[] = [
  "definition",
  "core_claim",
  "assumption",
  "limit_or_counterexample",
];

/** Compute subtle editorial margin tint or 45% prose dim when Scim skim mode is active. */
export function skimStyleForSpan(
  spanId: string | null | undefined,
  facets: SkimFacetTag[],
  activeFacets: ReadonlySet<SkimFacetKind>,
  skimEnabled: boolean,
): CSSProperties | undefined {
  if (!skimEnabled || !spanId || activeFacets.size === 0) return undefined;
  const match = facets.find((tag) => tag.spanId === spanId && activeFacets.has(tag.facet));
  if (!match) {
    return { opacity: 0.45, transition: "opacity 120ms ease" };
  }
  const meta = SKIM_FACET_META[match.facet];
  return {
    opacity: 1,
    borderLeft: `3px solid ${meta.color}`,
    background: meta.wash,
    transition: "opacity 120ms ease",
  };
}

export function ScimSkimBar({
  activeFacets,
  counts,
  onToggleFacet,
  onExit,
}: {
  activeFacets: ReadonlySet<SkimFacetKind>;
  counts?: Partial<Record<SkimFacetKind, number>>;
  onToggleFacet: (facet: SkimFacetKind) => void;
  onExit?: () => void;
}) {
  return (
    <div
      role="toolbar"
      aria-label="Skim highlights"
      data-scim-skim-bar=""
      style={{
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 8,
        padding: "6px 10px",
        marginBottom: 8,
        background: COLOR.bgElev,
        border: `1px solid ${COLOR.border}`,
        borderRadius: 4,
        fontFamily: FONT_MONO,
        fontSize: 11,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
        <span style={{ color: COLOR.textDim, fontSize: 10, fontWeight: 600 }}>SKIM</span>
        {ALL_SKIM_FACETS.map((facet) => {
          const meta = SKIM_FACET_META[facet];
          const active = activeFacets.has(facet);
          const count = counts?.[facet];
          return (
            <button
              key={facet}
              type="button"
              aria-pressed={active}
              data-skim-chip={facet}
              onClick={() => onToggleFacet(facet)}
              style={{
                border: `1px solid ${active ? meta.color : COLOR.border}`,
                background: active ? meta.wash : "transparent",
                color: active ? meta.color : COLOR.textDim,
                fontFamily: FONT_MONO,
                fontSize: 10,
                padding: "2px 7px",
                borderRadius: 3,
                cursor: "pointer",
              }}
            >
              {meta.label}
              {typeof count === "number" ? ` (${count})` : ""}
            </button>
          );
        })}
      </div>

      {onExit ? (
        <button
          type="button"
          onClick={onExit}
          style={{
            border: 0,
            background: "transparent",
            color: COLOR.textDim,
            fontFamily: FONT_MONO,
            fontSize: 10,
            cursor: "pointer",
          }}
        >
          exit skim (s)
        </button>
      ) : null}
    </div>
  );
}
