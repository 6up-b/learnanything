// WB3 DA5: "Zero-Sigh" whole-library retention wrap-up, Peak-End ● Capability Receipts,
// Zeigarnik "Handle for tomorrow?" cliffhanger input, and periodic 90s Evergreen revisit card.
import { useState, type FormEvent } from "react";
import { COLOR, FONT_MONO } from "../../components/term";

export interface PeakReceipt {
  receiptId: string;
  /** The answer that made the certification, when it is this session's; null for the learning object's own receipt. */
  attemptId: string | null;
  practiceItemId: string;
  label: string;
  badge: string;
  kind: string;
}

export interface EvergreenRevisitData {
  kind: "pad_block" | "carried_question";
  blockId?: string | null;
  padId?: string | null;
  carriedId?: string | null;
  excerpt: string;
  ageDays: number;
  prompt: string;
  estimatedSeconds: number;
}

export interface WrapUpSummaryData {
  today: string;
  wholeLibrarySolidPct: number | null;
  sessionAttempts: number;
  hardestSharePct: number | null;
  contextLine: string;
  peakReceipts: PeakReceipt[];
  cliffhangerPrompt: string;
  latestCliffhanger?: { text: string } | null;
}

export interface ZeroSighWrapUpProps {
  summary: WrapUpSummaryData;
  evergreenRevisit?: EvergreenRevisitData | null;
  onSaveCliffhanger?: (text: string) => void | Promise<void>;
  onEvergreenAction?: (action: "edit" | "keep" | "not_now", revisit: EvergreenRevisitData) => void;
  onClose?: () => void;
}

export function ZeroSighWrapUp({
  summary,
  evergreenRevisit,
  onSaveCliffhanger,
  onEvergreenAction,
  onClose
}: ZeroSighWrapUpProps) {
  const [handleText, setHandleText] = useState("");
  const [savedHandle, setSavedHandle] = useState<string | null>(null);
  const [evergreenDismissed, setEvergreenDismissed] = useState(false);

  const submitHandle = (event: FormEvent) => {
    event.preventDefault();
    const cleaned = handleText.trim();
    if (!cleaned || !onSaveCliffhanger) return;
    void onSaveCliffhanger(cleaned);
    setSavedHandle(cleaned);
    setHandleText("");
  };

  return (
    <section
      data-testid="zero-sigh-wrap-up"
      aria-label="Session wrap-up"
      style={{
        border: `1px solid ${COLOR.borderStrong}`,
        background: COLOR.bgElev,
        borderRadius: 8,
        padding: "18px 20px",
        display: "flex",
        flexDirection: "column",
        gap: 14,
        fontFamily: FONT_MONO
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 }}>
        <h3 style={{ margin: 0, fontSize: 15, color: COLOR.text }}>Session Wrap-Up</h3>
        {onClose ? (
          <button
            type="button"
            data-testid="wrap-up-close"
            onClick={onClose}
            style={{
              border: "none",
              background: "transparent",
              color: COLOR.textFaint,
              fontSize: 11,
              fontFamily: FONT_MONO,
              cursor: "pointer"
            }}
          >
            Done
          </button>
        ) : null}
      </div>

      <p
        data-testid="whole-library-context"
        style={{ margin: 0, fontSize: 13, lineHeight: 1.5, color: COLOR.text }}
      >
        {summary.contextLine}
      </p>

      {summary.peakReceipts.length > 0 ? (
        <div
          data-testid="peak-end-receipts"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 6,
            padding: "10px 12px",
            borderRadius: 4,
            background: COLOR.washGreen,
            border: `1px solid ${COLOR.green}`
          }}
        >
          <div style={{ fontSize: 11, color: COLOR.green, fontWeight: 600 }}>
            Newly demonstrated on your own
          </div>
          <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: COLOR.text }}>
            {summary.peakReceipts.map((receipt) => (
              <li key={receipt.receiptId} data-testid={`peak-receipt-${receipt.attemptId ?? receipt.receiptId}`}>
                <span style={{ color: COLOR.green }}>{receipt.badge}</span> {receipt.label}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {evergreenRevisit && !evergreenDismissed ? (
        <div
          data-testid="evergreen-revisit-card"
          style={{
            border: `1px solid ${COLOR.border}`,
            borderRadius: 4,
            padding: "10px 12px",
            display: "flex",
            flexDirection: "column",
            gap: 6
          }}
        >
          <div style={{ fontSize: 11, color: COLOR.textFaint }}>
            90s Evergreen revisit · from {evergreenRevisit.ageDays}d ago
          </div>
          <div style={{ fontSize: 12, color: COLOR.text }}>“{evergreenRevisit.excerpt}”</div>
          <div style={{ fontSize: 11, color: COLOR.textDim }}>{evergreenRevisit.prompt}</div>
          <div style={{ display: "flex", gap: 8, marginTop: 2 }}>
            {(["edit", "keep", "not_now"] as const).map((action) => (
              <button
                key={action}
                type="button"
                data-testid={`evergreen-${action}`}
                onClick={() => {
                  onEvergreenAction?.(action, evergreenRevisit);
                  setEvergreenDismissed(true);
                }}
                style={{
                  border: `1px solid ${COLOR.borderStrong}`,
                  background: "transparent",
                  color: COLOR.textDim,
                  borderRadius: 4,
                  padding: "4px 9px",
                  fontSize: 11,
                  fontFamily: FONT_MONO,
                  cursor: "pointer"
                }}
              >
                {action === "edit" ? "Edit" : action === "keep" ? "Keep" : "Not now"}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      {onSaveCliffhanger ? (
        <form
          onSubmit={submitHandle}
          data-testid="cliffhanger-form"
          style={{ display: "flex", flexDirection: "column", gap: 6 }}
        >
          <label htmlFor="cliffhanger-handle-input" style={{ fontSize: 11, color: COLOR.textDim }}>
            {summary.cliffhangerPrompt || "Handle for tomorrow?"}
          </label>
          <div style={{ display: "flex", gap: 8 }}>
            <input
              id="cliffhanger-handle-input"
              data-testid="cliffhanger-input"
              type="text"
              maxLength={280}
              value={handleText}
              onChange={(event) => setHandleText(event.target.value)}
              placeholder="e.g., Check why the KL term drops in §10.1.2"
              style={{
                flex: 1,
                background: COLOR.bgInput,
                border: `1px solid ${COLOR.borderStrong}`,
                borderRadius: 4,
                padding: "6px 10px",
                color: COLOR.text,
                fontSize: 12,
                fontFamily: FONT_MONO
              }}
            />
            <button
              type="submit"
              data-testid="cliffhanger-save-btn"
              disabled={!handleText.trim()}
              style={{
                border: `1px solid ${COLOR.amber}`,
                background: COLOR.washAmber,
                color: COLOR.text,
                borderRadius: 4,
                padding: "6px 12px",
                fontSize: 12,
                fontFamily: FONT_MONO,
                cursor: handleText.trim() ? "pointer" : "default"
              }}
            >
              Save handle
            </button>
          </div>
          {savedHandle ? (
            <div data-testid="cliffhanger-saved-status" style={{ fontSize: 11, color: COLOR.green }}>
              Saved for tomorrow: “{savedHandle}”
            </div>
          ) : null}
        </form>
      ) : null}
    </section>
  );
}
