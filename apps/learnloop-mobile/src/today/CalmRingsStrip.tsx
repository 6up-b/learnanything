// The phone's compact three-arc Calm Daily Rings strip and its one-tap 60-second Ignition button.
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

// Each arc's colour is a class, so it takes the theme's cyan, green and amber.
function MiniArc({ radius, progress, ring }: { radius: number; progress: number; ring: string }) {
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
        className={ring}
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
      className="calm-strip"
      data-testid="mobile-calm-rings-strip"
    >
      <div className="calm-strip-left">
        <svg
          width={48}
          height={48}
          viewBox="0 0 48 48"
          role="img"
          aria-label="Calm Daily Rings"
          data-testid="mobile-rings-svg"
        >
          <MiniArc radius={19} progress={rings.readingSynthesis} ring="ring-reading" />
          <MiniArc radius={13.5} progress={rings.activeRecall} ring="ring-recall" />
          <MiniArc radius={8} progress={rings.showUp} ring="ring-show-up" />
        </svg>
        <div className="calm-strip-words">
          <span className="calm-strip-label" data-testid="mobile-streak-label">
            {streakLabel}
          </span>
          {onOpenWaitingRoom ? (
            <button
              type="button"
              className="link"
              data-testid="mobile-waiting-room-btn"
              onClick={onOpenWaitingRoom}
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
