// PaperWeaver "Bridge from what you know" collapsible section header (WB3 FI3).
// Grounds an unread/in-progress section in the learner's demonstrated ● LOs.

import { useState } from "react";
import { COLOR, FONT_MONO } from "../../../components/term";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { FitMath } from "../fitMath";

export interface BridgeConceptRef {
  loId: string;
  title: string;
  dot?: string;
  extractionId?: string | null;
  spanId?: string | null;
  sectionLabel?: string | null;
  veiled?: boolean;
}

export interface PaperWeaverBridgeData {
  sectionId?: string;
  bridgeMd: string;
  citedConcepts: BridgeConceptRef[];
  veiled?: boolean;
}

export function PaperWeaverBridge({
  bridge,
  defaultCollapsed = false,
  onConceptClick,
}: {
  bridge: PaperWeaverBridgeData;
  defaultCollapsed?: boolean;
  onConceptClick?: (concept: BridgeConceptRef) => void;
}) {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);

  return (
    <div
      data-paperweaver-bridge=""
      data-veiled={bridge.veiled ? "true" : "false"}
      style={{
        margin: "4px 0 10px 0",
        padding: "7px 10px",
        background: COLOR.bgElev,
        border: `1px solid ${COLOR.border}`,
        borderLeft: `3px solid ${COLOR.green}`,
        borderRadius: 4,
        fontFamily: FONT_MONO,
        fontSize: 11,
        color: COLOR.text,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
        <button
          type="button"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((v) => !v)}
          style={{
            border: 0,
            background: "transparent",
            color: COLOR.textDim,
            fontFamily: FONT_MONO,
            fontSize: 11,
            fontWeight: 600,
            padding: 0,
            cursor: "pointer",
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
          }}
        >
          <span>{collapsed ? "▸" : "▾"}</span>
          <span>Bridge from what you know</span>
        </button>

        {bridge.citedConcepts.length > 0 ? (
          <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
            {bridge.citedConcepts.map((concept) => {
              const isVeiled = Boolean(concept.veiled || bridge.veiled);
              return (
                <button
                  key={concept.loId}
                  type="button"
                  disabled={isVeiled}
                  data-bridge-concept={concept.loId}
                  onClick={() => {
                    if (!isVeiled) onConceptClick?.(concept);
                  }}
                  style={{
                    border: `1px solid ${COLOR.border}`,
                    background: COLOR.bg,
                    color: isVeiled ? COLOR.textFaint : COLOR.green,
                    fontFamily: FONT_MONO,
                    fontSize: 10,
                    padding: "1px 6px",
                    borderRadius: 2,
                    cursor: isVeiled ? "not-allowed" : "pointer",
                  }}
                >
                  {isVeiled ? "· veiled" : `${concept.dot ?? "●"} ${concept.title}`}
                  {!isVeiled && concept.sectionLabel ? ` (${concept.sectionLabel})` : ""}
                </button>
              );
            })}
          </div>
        ) : null}
      </div>

      {!collapsed ? (
        <div
          data-paperweaver-body=""
          style={{
            marginTop: 5,
            color: bridge.veiled ? COLOR.textFaint : COLOR.textDim,
            lineHeight: 1.5,
            fontStyle: bridge.veiled ? "italic" : "normal",
          }}
        >
          <FitMath><MarkdownMath value={bridge.bridgeMd} /></FitMath>
        </div>
      ) : null}
    </div>
  );
}
