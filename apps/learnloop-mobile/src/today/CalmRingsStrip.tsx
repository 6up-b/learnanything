// WB3 DA1/DA4: Compact phone 3-arc Calm Daily Rings strip + 1-tap 60s Ignition button.
// Pure mobile React component with zero Tauri imports (verified by desktopImports.test.ts).

export interface CompactRingState {
  showUp: number;
  activeRecall: number;
  readingSynthesis: number;
}

export interface CalmRingsStripProps {
  rings: CompactRingState;
  streakLabel: string;
  ignitionLabel?: string;
  onStartIgnition: () => void;
  onOpenWaitingRoom?: () => void;
  busy?: boolean;
}

function MiniArc({ radius, progress, color }: { radius: number; progress: number; color: string }) {
  const clamped = Math.max(0, Math.min(1, progress));
  const c = 2 * Math.PI * radius;
  const offset = c * (1 - clamped);
  return (
    <g>
      <circle cx={24} cy={24} r={radius} fill="none" stroke="currentColor" strokeWidth={3.5} opacity={0.18} />
      <circle
        cx={24}
        cy={24}
        r={radius}
        fill="none"
        stroke={color}
        strokeWidth={3.5}
        strokeLinecap="round"
        strokeDasharray={`${c.toFixed(2)} ${c.toFixed(2)}`}
        strokeDashoffset={offset.toFixed(2)}
        transform="rotate(-90 24 24)"
      />
    </g>
  );
}

export function CalmRingsStrip({
  rings,
  streakLabel,
  ignitionLabel = "Start 60s Ignition",
  onStartIgnition,
  onOpenWaitingRoom,
  busy = false
}: CalmRingsStripProps) {
  return (
    <div
      data-testid="mobile-calm-rings-strip"
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 12,
        padding: "10px 12px",
        borderRadius: 8,
        border: "1px solid var(--border, #333)"
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <svg
          width={48}
          height={48}
          viewBox="0 0 48 48"
          role="img"
          aria-label="Calm Daily Rings"
          data-testid="mobile-rings-svg"
        >
          <MiniArc radius={19} progress={rings.readingSynthesis} color="#38bdf8" />
          <MiniArc radius={13.5} progress={rings.activeRecall} color="#34d399" />
          <MiniArc radius={8} progress={rings.showUp} color="#f59e0b" />
        </svg>
        <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
          <span data-testid="mobile-streak-label" style={{ fontSize: 13, fontWeight: 600 }}>
            {streakLabel}
          </span>
          {onOpenWaitingRoom ? (
            <button
              type="button"
              className="plain"
              data-testid="mobile-waiting-room-btn"
              onClick={onOpenWaitingRoom}
              style={{ padding: 0, textAlign: "left", fontSize: 12 }}
            >
              2-Min Waiting Room ▸
            </button>
          ) : null}
        </div>
      </div>
      <button
        type="button"
        className="primary"
        data-testid="mobile-ignition-btn"
        disabled={busy}
        onClick={onStartIgnition}
      >
        {ignitionLabel}
      </button>
    </div>
  );
}
