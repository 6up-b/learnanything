// WB3 DA4: Apple-style 3-arc SVG Calm Daily Rings, explicit Pause / Rest Day toggle,
// 14-day rolling rhythm dot strip, and 28-day capability trend arrows.
import { useState } from "react";
import { COLOR, FONT_MONO } from "../../components/term";

export type PauseReason = "rest" | "travel" | "crunch" | "other";

export interface RingMetric {
  label: string;
  current: number;
  target: number;
  progress: number;
  closed: boolean;
}

export interface DailyRingsData {
  day: string;
  rings: {
    showUp: RingMetric;
    activeRecall: RingMetric;
    readingSynthesis: RingMetric;
  };
  allClosed: boolean;
}

export interface RhythmDot {
  day: string;
  status: "active" | "paused" | "missed" | "today_open";
  reason?: string | null;
}

export interface HumaneStreakData {
  today: string;
  streakDays: number;
  pausedDaysInStreak: number;
  todayActive: boolean;
  todayPaused: boolean;
  unpausedGapDays: number;
  freshStartNeeded: boolean;
  label: string;
  rhythm14d: RhythmDot[];
}

export interface Trends28dData {
  windowDays: number;
  coldCheckFluency: {
    direction: "up" | "down" | "steady" | "insufficient_data";
    arrow: string;
    recentMean: number | null;
    priorMean: number | null;
  };
  practiceRhythm: {
    direction: "up" | "down" | "steady" | "insufficient_data";
    arrow: string;
    recentActiveDays: number;
    priorActiveDays: number;
  };
  summaryLine: string;
}

interface CalmDailyRingsProps {
  rings: DailyRingsData;
  streak: HumaneStreakData;
  trends28d?: Trends28dData | null;
  onTogglePauseDay?: (day: string, action: "pause" | "cancel", reason: PauseReason) => void | Promise<void>;
  busy?: boolean;
}

function RingArc({
  radius,
  strokeWidth,
  progress,
  color,
  trackColor,
  testId
}: {
  radius: number;
  strokeWidth: number;
  progress: number;
  color: string;
  trackColor: string;
  testId: string;
}) {
  const clamped = Math.max(0, Math.min(1, progress));
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - clamped);
  return (
    <g>
      <circle
        cx={44}
        cy={44}
        r={radius}
        fill="none"
        stroke={trackColor}
        strokeWidth={strokeWidth}
        opacity={0.28}
      />
      <circle
        data-testid={testId}
        cx={44}
        cy={44}
        r={radius}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={`${circumference.toFixed(2)} ${circumference.toFixed(2)}`}
        strokeDashoffset={dashOffset.toFixed(2)}
        transform="rotate(-90 44 44)"
      />
    </g>
  );
}

const PAUSE_REASONS: { value: PauseReason; label: string }[] = [
  { value: "rest", label: "rest" },
  { value: "travel", label: "travel" },
  { value: "crunch", label: "crunch" },
  { value: "other", label: "other" }
];

export function CalmDailyRings({
  rings,
  streak,
  trends28d,
  onTogglePauseDay,
  busy = false
}: CalmDailyRingsProps) {
  const [reason, setReason] = useState<PauseReason>("rest");
  const { showUp, activeRecall, readingSynthesis } = rings.rings;

  return (
    <section
      data-testid="calm-daily-rings"
      aria-label="Daily rhythm and calm rings"
      style={{
        border: `1px solid ${COLOR.border}`,
        background: COLOR.bgElev,
        borderRadius: 6,
        padding: "14px 16px",
        display: "flex",
        flexDirection: "column",
        gap: 12,
        fontFamily: FONT_MONO
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
        <svg
          width={88}
          height={88}
          viewBox="0 0 88 88"
          role="img"
          aria-label={`Calm Daily Rings: Show Up ${Math.round(showUp.progress * 100)}%, Active Recall ${Math.round(activeRecall.progress * 100)}%, Reading & Synthesis ${Math.round(readingSynthesis.progress * 100)}%`}
          data-testid="calm-rings-svg"
        >
          <RingArc
            radius={35}
            strokeWidth={6}
            progress={readingSynthesis.progress}
            color={COLOR.cyan}
            trackColor={COLOR.borderStrong}
            testId="ring-arc-reading-synthesis"
          />
          <RingArc
            radius={25}
            strokeWidth={6}
            progress={activeRecall.progress}
            color={COLOR.green}
            trackColor={COLOR.borderStrong}
            testId="ring-arc-active-recall"
          />
          <RingArc
            radius={15}
            strokeWidth={6}
            progress={showUp.progress}
            color={COLOR.amber}
            trackColor={COLOR.borderStrong}
            testId="ring-arc-show-up"
          />
        </svg>

        <div style={{ flex: 1, minWidth: 200, display: "flex", flexDirection: "column", gap: 6 }}>
          <div
            data-testid="humane-streak-label"
            style={{ fontSize: 13, color: COLOR.text, fontWeight: 600 }}
          >
            {streak.label}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 3, fontSize: 11, color: COLOR.textDim }}>
            <span>
              <span style={{ color: COLOR.amber }}>●</span> Show Up: {showUp.closed ? "closed" : "60s to close"}
            </span>
            <span>
              <span style={{ color: COLOR.green }}>●</span> Active Recall: {activeRecall.current}/{activeRecall.target}
            </span>
            <span>
              <span style={{ color: COLOR.cyan }}>●</span> Reading &amp; Synthesis: {readingSynthesis.current}/{readingSynthesis.target}
            </span>
          </div>
          {trends28d ? (
            <div
              data-testid="trends-28d-line"
              style={{ fontSize: 11, color: COLOR.textFaint, marginTop: 2 }}
            >
              28d · {trends28d.summaryLine}
            </div>
          ) : null}
        </div>

        {onTogglePauseDay ? (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 6 }}>
            <button
              type="button"
              data-testid="pause-day-toggle"
              aria-pressed={streak.todayPaused}
              disabled={busy}
              onClick={() =>
                void onTogglePauseDay(streak.today, streak.todayPaused ? "cancel" : "pause", reason)
              }
              style={{
                border: `1px solid ${streak.todayPaused ? COLOR.amber : COLOR.borderStrong}`,
                background: streak.todayPaused ? COLOR.washAmber : "transparent",
                color: streak.todayPaused ? COLOR.amber : COLOR.textDim,
                borderRadius: 4,
                padding: "5px 10px",
                fontSize: 11,
                fontFamily: FONT_MONO,
                cursor: busy ? "default" : "pointer"
              }}
            >
              {streak.todayPaused ? "Cancel rest day" : "Pause / Rest Day"}
            </button>
            {!streak.todayPaused ? (
              <div style={{ display: "flex", gap: 4 }}>
                {PAUSE_REASONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    data-testid={`pause-reason-${opt.value}`}
                    aria-pressed={reason === opt.value}
                    onClick={() => setReason(opt.value)}
                    style={{
                      border: "none",
                      background: "transparent",
                      padding: "0 3px",
                      fontSize: 10,
                      fontFamily: FONT_MONO,
                      cursor: "pointer",
                      color: reason === opt.value ? COLOR.amberLink : COLOR.textFaint,
                      textDecoration: reason === opt.value ? "underline" : "none"
                    }}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
        <span style={{ fontSize: 10, color: COLOR.textFaint }}>14-day rhythm</span>
        <div
          data-testid="rhythm-14d-strip"
          role="list"
          aria-label="14-day rolling rhythm"
          style={{ display: "flex", alignItems: "center", gap: 6 }}
        >
          {streak.rhythm14d.map((dot) => {
            const isPaused = dot.status === "paused";
            const isActive = dot.status === "active";
            const isOpen = dot.status === "today_open";
            const title = isPaused
              ? `${dot.day}: paused (${dot.reason ?? "rest"})`
              : `${dot.day}: ${dot.status}`;
            return (
              <span
                key={dot.day}
                role="listitem"
                data-testid={`rhythm-dot-${dot.day}`}
                data-status={dot.status}
                title={title}
                style={{
                  width: 10,
                  height: 10,
                  borderRadius: "50%",
                  display: "inline-block",
                  background: isActive ? COLOR.green : "transparent",
                  border: isPaused
                    ? `1.5px dashed ${COLOR.amber}`
                    : isOpen
                      ? `1.5px solid ${COLOR.textDim}`
                      : isActive
                        ? `1.5px solid ${COLOR.green}`
                        : `1px solid ${COLOR.borderStrong}`,
                  opacity: dot.status === "missed" ? 0.35 : 1
                }}
              />
            );
          })}
        </div>
      </div>
    </section>
  );
}
