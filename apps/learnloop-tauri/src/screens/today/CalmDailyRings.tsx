// WB3 DA4: Apple-style 3-arc SVG Calm Daily Rings, explicit Pause / Rest Day toggle,
// 14-day rolling rhythm dot strip, and 28-day capability trend arrows.
// Owner, 2026-12-07: an open Reading & Synthesis line is a hint with one click (into the Reader, where the last
// source or desk is), a closed one says what closed it, and an arc moves only after something was done since the
// rings were last seen (ringMotion.ts).
import { useState, type CSSProperties } from "react";
import { COLOR, FONT_MONO } from "../../components/term";
import { RING_EASING, RING_MOTION_MS, useRingMotion, type RingMotion, type RingPhase } from "./ringMotion";

export type PauseReason = "rest" | "travel" | "crunch" | "other";

/** What closed Reading & Synthesis today (the sidecar's `sources`, in its order). */
export type SynthesisSource = "pad" | "ink" | "note" | "teach_back" | "reading_time" | "section";
export const SYNTHESIS_SOURCES: readonly SynthesisSource[] = ["pad", "ink", "note", "teach_back", "reading_time", "section"];

export interface RingMetric {
  label: string;
  current: number;
  target: number;
  progress: number;
  closed: boolean;
  /** Reading & Synthesis only: which kinds counted today, minutes of active reading and the minutes that close it. */
  sources?: SynthesisSource[];
  readingMinutes?: number | null;
  readingMinutesToClose?: number | null;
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
  /** The open Reading & Synthesis line's one click: the Reader, on the last-read source (or the learner's desk). */
  onOpenReading?: () => void;
  busy?: boolean;
}

/** The owner-approved reading minutes when an older sidecar does not say (rings.py READING_MINUTES_TO_CLOSE). */
const DEFAULT_READING_MINUTES = 5;

function sourcePhrase(source: SynthesisSource, ring: RingMetric): string {
  switch (source) {
    case "pad":
      return "a line in a pad";
    case "ink":
      return "your handwriting";
    case "note":
      return "a note in the Reader";
    case "teach_back":
      return "a teach-back";
    case "reading_time":
      return `${Math.floor(ring.readingMinutes ?? ring.readingMinutesToClose ?? DEFAULT_READING_MINUTES)} min reading`;
    case "section":
      return "a section read";
  }
}

/** "closed · a note in the Reader, 6 min reading", or "closed" when the sidecar names nothing. */
export function synthesisClosedLine(ring: RingMetric): string {
  const phrases = (ring.sources ?? []).map((source) => sourcePhrase(source, ring));
  return phrases.length ? `closed · ${phrases.join(", ")}` : "closed";
}

/** "write a line in a pad, note a passage, or read 5 min" (what is left of the minutes once reading has begun). */
export function synthesisHint(ring: RingMetric): string {
  const toClose = ring.readingMinutesToClose ?? DEFAULT_READING_MINUTES;
  const read = ring.readingMinutes ?? 0;
  const left = Math.max(1, Math.ceil(toClose - read));
  return `write a line in a pad, note a passage, or read ${read > 0 ? `${left} more` : toClose} min`;
}

/** A ring's line says "closed" once its arc has arrived (straight away when it did not move). */
function shownClosed(closed: boolean, motion: RingMotion, phase: RingPhase): boolean {
  return closed && !(motion.justClosed && phase !== "settled");
}

function RingArc({
  radius,
  strokeWidth,
  motion,
  phase,
  color,
  trackColor,
  testId
}: {
  radius: number;
  strokeWidth: number;
  motion: RingMotion;
  phase: RingPhase;
  color: string;
  trackColor: string;
  testId: string;
}) {
  const circumference = 2 * Math.PI * radius;
  const shown = motion.moving && phase === "from" ? motion.from : motion.to;
  const dashOffset = circumference * (1 - Math.max(0, Math.min(1, shown)));
  const running = motion.moving && phase !== "from";
  const arcStyle: CSSProperties = {
    transition: running ? `stroke-dashoffset ${RING_MOTION_MS}ms ${RING_EASING}` : "none"
  };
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
        data-motion={motion.moving ? (phase === "settled" ? "arrived" : "moving") : "still"}
        data-from={motion.from.toFixed(4)}
        data-to={motion.to.toFixed(4)}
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
        style={arcStyle}
      />
      {motion.justClosed && phase === "settled" ? (
        // One brief glow when the ring has just closed (app.css .ll-ring-glow; no loop, none under reduced motion).
        <circle
          data-testid={`${testId}-glow`}
          className="ll-ring-glow"
          cx={44}
          cy={44}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth + 4}
          aria-hidden="true"
        />
      ) : null}
    </g>
  );
}

const hintButton: CSSProperties = {
  border: "none",
  background: "transparent",
  padding: 0,
  fontFamily: FONT_MONO,
  fontSize: 11,
  color: COLOR.textDim,
  cursor: "pointer",
  textAlign: "left"
};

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
  onOpenReading,
  busy = false
}: CalmDailyRingsProps) {
  // No reason is chosen until the learner picks one: a reason shown pressed before any pause reads as being on a rest
  // day already. A pause taken without one is recorded as rest, the plain kind.
  const [reason, setReason] = useState<PauseReason | null>(null);
  const { showUp, activeRecall, readingSynthesis } = rings.rings;
  const { motion, phase } = useRingMotion(rings.day || streak.today, {
    showUp: showUp.progress,
    activeRecall: activeRecall.progress,
    readingSynthesis: readingSynthesis.progress
  });
  const showUpClosed = shownClosed(showUp.closed, motion.showUp, phase);
  const recallClosed = shownClosed(activeRecall.closed, motion.activeRecall, phase);
  const synthesisClosed = shownClosed(readingSynthesis.closed, motion.readingSynthesis, phase);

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
            motion={motion.readingSynthesis}
            phase={phase}
            color={COLOR.cyan}
            trackColor={COLOR.borderStrong}
            testId="ring-arc-reading-synthesis"
          />
          <RingArc
            radius={25}
            strokeWidth={6}
            motion={motion.activeRecall}
            phase={phase}
            color={COLOR.green}
            trackColor={COLOR.borderStrong}
            testId="ring-arc-active-recall"
          />
          <RingArc
            radius={15}
            strokeWidth={6}
            motion={motion.showUp}
            phase={phase}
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
            <span data-testid="ring-line-show-up" data-closed={showUpClosed ? "true" : "false"}>
              <span style={{ color: COLOR.amber }}>●</span> Show Up: {showUpClosed ? "closed" : "60s to close"}
            </span>
            <span data-testid="ring-line-active-recall" data-closed={recallClosed ? "true" : "false"}>
              <span style={{ color: COLOR.green }}>●</span> Active Recall: {activeRecall.current}/{activeRecall.target}
              {recallClosed ? " · closed" : ""}
            </span>
            <span data-testid="ring-line-reading-synthesis" data-closed={synthesisClosed ? "true" : "false"}>
              {synthesisClosed ? (
                <>
                  <span style={{ color: COLOR.cyan }}>●</span> Reading &amp; Synthesis: {synthesisClosedLine(readingSynthesis)}
                </>
              ) : onOpenReading ? (
                <button
                  type="button"
                  data-testid="reading-synthesis-hint"
                  onClick={onOpenReading}
                  title="Open the Reader where you left off"
                  style={hintButton}
                >
                  <span style={{ color: COLOR.cyan }}>●</span> Reading &amp; Synthesis · {synthesisHint(readingSynthesis)}{" "}
                  <span style={{ color: COLOR.amberLink }}>▸</span>
                </button>
              ) : (
                <>
                  <span style={{ color: COLOR.cyan }}>●</span> Reading &amp; Synthesis · {synthesisHint(readingSynthesis)}
                </>
              )}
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
                void onTogglePauseDay(streak.today, streak.todayPaused ? "cancel" : "pause", reason ?? "rest")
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
