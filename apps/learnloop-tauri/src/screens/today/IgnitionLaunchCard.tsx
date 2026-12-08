// WB3 DA1: Zero-decision System-1 launch card with Zeigarnik cliffhanger headline,
// 60–90s Ignition Step CTA (Enter key), Fresh-Start framing, and honest Minimum Viable Day exit.
// Owner, 2026-12-07: with a session under way the card stays, its one step continuing the session (`resume`).
import type { KeyboardEvent } from "react";
import { COLOR, FONT_MONO } from "../../components/term";

/** The step names no question: `plan_next` serves the plan's next step through the router when pressed (the
 *  decision and its exposure are recorded there), and `deskId` is the desk to open when the plan has none today. */
export interface IgnitionStepData {
  kind: "plan_next" | "desk_resume" | "quick_reflection";
  title: string;
  ctaLabel: string;
  estimatedSeconds: number;
  penFree: boolean;
  prompt?: string | null;
  deskId?: string | null;
}

export interface FreshStartData {
  needed: boolean;
  unpausedGapDays: number;
  message?: string | null;
}

/** The resume variant's one step: its words ("Continue · 3 questions left") and the session's own Continue. */
export interface IgnitionResume {
  label: string;
  onResume: () => void;
}

export interface IgnitionLaunchCardProps {
  headline: string;
  headlineSource?: "cliffhanger" | "active_desk" | "default";
  eventAnchor?: string | null;
  ignitionStep: IgnitionStepData;
  freshStart?: FreshStartData | null;
  plannedMinutes?: number | null;
  ignitionCompleted?: boolean;
  onStartIgnition: (step: IgnitionStepData) => void;
  onOpenFullPlan?: () => void;
  onAdjustMinutes?: () => void;
  onKeepGoing?: () => void;
  onDoneForToday?: () => void;
  /** A session is under way: the step continues it instead of starting the cold 60-second step. */
  resume?: IgnitionResume | null;
  busy?: boolean;
}

export function IgnitionLaunchCard({
  headline,
  headlineSource = "default",
  eventAnchor,
  ignitionStep,
  freshStart,
  plannedMinutes,
  ignitionCompleted = false,
  onStartIgnition,
  onOpenFullPlan,
  onAdjustMinutes,
  onKeepGoing,
  onDoneForToday,
  resume = null,
  busy = false
}: IgnitionLaunchCardProps) {
  const resuming = resume !== null;
  const handleKeyDown = (event: KeyboardEvent<HTMLElement>) => {
    if (event.key !== "Enter" || busy || event.target !== event.currentTarget) return;
    if (resuming) {
      event.preventDefault();
      resume.onResume();
    } else if (!ignitionCompleted) {
      event.preventDefault();
      onStartIgnition(ignitionStep);
    }
  };

  return (
    <section
      data-testid="ignition-launch-card"
      data-variant={resuming ? "resume" : "start"}
      tabIndex={0}
      onKeyDown={handleKeyDown}
      aria-label={resuming ? "Continue today's session" : "Start today's session"}
      style={{
        border: `1px solid ${COLOR.borderStrong}`,
        background: COLOR.bgElev,
        borderRadius: 8,
        padding: "18px 20px",
        display: "flex",
        flexDirection: "column",
        gap: 12,
        fontFamily: FONT_MONO
      }}
    >
      {freshStart?.needed && !resuming ? (
        <div
          data-testid="fresh-start-banner"
          role="status"
          style={{
            background: COLOR.washAmber,
            border: `1px solid ${COLOR.amber}`,
            color: COLOR.text,
            borderRadius: 4,
            padding: "8px 10px",
            fontSize: 12
          }}
        >
          <strong>Fresh Start</strong> ·{" "}
          {freshStart.message ?? "One calm 60-second warm-up is enough to begin again."}
        </div>
      ) : null}

      {eventAnchor ? (
        <div data-testid="event-anchor-cue" style={{ fontSize: 11, color: COLOR.textFaint }}>
          Cue · {eventAnchor}
        </div>
      ) : null}

      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        <div style={{ fontSize: 10, color: COLOR.textFaint, textTransform: "uppercase", letterSpacing: 0.6 }}>
          {resuming
            ? "Under way"
            : headlineSource === "cliffhanger"
            ? "Yesterday's handle"
            : headlineSource === "active_desk"
              ? "Active thread"
              : "Today's first move"}
        </div>
        <h2
          data-testid="ignition-headline"
          style={{ margin: 0, fontSize: 18, lineHeight: 1.35, color: COLOR.text, fontWeight: 600 }}
        >
          {headline}
        </h2>
      </div>

      {ignitionStep.prompt && !resuming ? (
        <p data-testid="ignition-prompt-preview" style={{ margin: 0, fontSize: 12, color: COLOR.textDim, lineHeight: 1.5 }}>
          {ignitionStep.prompt}
        </p>
      ) : null}

      {resuming ? (
        <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap", paddingTop: 2 }}>
          <button
            type="button"
            data-testid="ignition-resume-btn"
            disabled={busy}
            onClick={resume.onResume}
            style={{
              border: `1px solid ${COLOR.amber}`,
              background: COLOR.washAmber,
              color: COLOR.text,
              borderRadius: 4,
              padding: "9px 16px",
              fontSize: 13,
              fontWeight: 600,
              fontFamily: FONT_MONO,
              cursor: busy ? "default" : "pointer"
            }}
          >
            {busy ? "opening…" : resume.label} <span style={{ fontSize: 11, color: COLOR.textDim }}>(↵)</span>
          </button>
          {onOpenFullPlan ? (
            <button
              type="button"
              data-testid="open-full-plan-link"
              onClick={onOpenFullPlan}
              style={{
                border: "none",
                background: "transparent",
                color: COLOR.textDim,
                fontSize: 12,
                fontFamily: FONT_MONO,
                textDecoration: "underline",
                cursor: "pointer",
                padding: 0
              }}
            >
              Open full plan
            </button>
          ) : null}
        </div>
      ) : ignitionCompleted ? (
        <div
          data-testid="ignition-mvd-done"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 10,
            paddingTop: 4,
            borderTop: `1px solid ${COLOR.border}`
          }}
        >
          <div style={{ fontSize: 12, color: COLOR.green }}>
            ● Show Up ring closed — minimum viable day complete.
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            {onKeepGoing ? (
              <button
                type="button"
                data-testid="ignition-keep-going"
                onClick={onKeepGoing}
                style={{
                  border: `1px solid ${COLOR.amber}`,
                  background: COLOR.washAmber,
                  color: COLOR.text,
                  borderRadius: 4,
                  padding: "8px 14px",
                  fontSize: 12,
                  fontFamily: FONT_MONO,
                  cursor: "pointer"
                }}
              >
                Keep going (next block)
              </button>
            ) : null}
            {onDoneForToday ? (
              <button
                type="button"
                data-testid="ignition-done-today"
                onClick={onDoneForToday}
                style={{
                  border: `1px solid ${COLOR.borderStrong}`,
                  background: "transparent",
                  color: COLOR.textDim,
                  borderRadius: 4,
                  padding: "8px 14px",
                  fontSize: 12,
                  fontFamily: FONT_MONO,
                  cursor: "pointer"
                }}
              >
                Done for today
              </button>
            ) : null}
          </div>
        </div>
      ) : (
        <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap", paddingTop: 2 }}>
          <button
            type="button"
            data-testid="start-ignition-btn"
            disabled={busy}
            onClick={() => onStartIgnition(ignitionStep)}
            style={{
              border: `1px solid ${COLOR.amber}`,
              background: COLOR.washAmber,
              color: COLOR.text,
              borderRadius: 4,
              padding: "9px 16px",
              fontSize: 13,
              fontWeight: 600,
              fontFamily: FONT_MONO,
              cursor: busy ? "default" : "pointer"
            }}
          >
            {ignitionStep.ctaLabel || "Start 60s Ignition"}{" "}
            <span style={{ fontSize: 11, color: COLOR.textDim }}>
              ({ignitionStep.estimatedSeconds}s{ignitionStep.penFree ? " · pen-free" : ""} · ↵)
            </span>
          </button>

          {onOpenFullPlan ? (
            <button
              type="button"
              data-testid="open-full-plan-link"
              onClick={onOpenFullPlan}
              style={{
                border: "none",
                background: "transparent",
                color: COLOR.textDim,
                fontSize: 12,
                fontFamily: FONT_MONO,
                textDecoration: "underline",
                cursor: "pointer",
                padding: 0
              }}
            >
              {plannedMinutes ? `Open full plan (~${plannedMinutes} min)` : "Open full plan"}
            </button>
          ) : null}

          {onAdjustMinutes ? (
            <button
              type="button"
              data-testid="adjust-minutes-link"
              onClick={onAdjustMinutes}
              style={{
                border: "none",
                background: "transparent",
                color: COLOR.textFaint,
                fontSize: 11,
                fontFamily: FONT_MONO,
                cursor: "pointer",
                padding: 0
              }}
            >
              Adjust minutes
            </button>
          ) : null}
        </div>
      )}
    </section>
  );
}
