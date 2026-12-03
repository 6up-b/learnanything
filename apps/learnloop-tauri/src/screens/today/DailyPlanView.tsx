// Daily-loop DL1: Today as a finite plan (spec_daily_loop_v1.md §6.5, §6.7, §7).
//
// The split line, the current block, the next blocks ("about"), the block line
// at a boundary, the re-entry panel, the optional headline and the done screen.
// Every number shown is read from the plan DTO (gate G3); nothing here counts,
// estimates or sums on its own. No overdue count, no backlog, no capture debt.

import { useEffect, useState, type CSSProperties } from "react";
import type { DailyPlanDto, PlanBlockDto, PlanLane, SomethingElseChosenDto, TodayHeadlineDto } from "../../api/dto";
import { COLOR, FONT_MONO, KeyBar } from "../../components/term";
import { aboutMinutes, minutesPerDay, questionInProgressLine, waitingLine, waitingMinutes, wholeMinutes } from "../../app/dailyPlan";
import { screenLeavesKey } from "../../app/keymap";
import { api } from "../../api/client";
import type { LessonEntry } from "../LessonScreen";
import { LessonOfferBlock } from "./LessonOfferBlock";
import { QuestionInProgress } from "./QuestionInProgress";
import { SomethingElse } from "./SomethingElse";

const LANE_COLOR: Record<PlanLane, string> = {
  repair: COLOR.red,
  maintain: COLOR.amber,
  new: COLOR.cyan,
  push: COLOR.green
};

function laneColor(lane: PlanLane | null | undefined): string {
  return lane ? LANE_COLOR[lane] : COLOR.textDim;
}

const linkButton: CSSProperties = {
  border: 0,
  background: "transparent",
  color: COLOR.amberLink,
  cursor: "pointer",
  fontFamily: FONT_MONO,
  fontSize: 12,
  padding: "0 4px"
};

const actionButton = (primary = false): CSSProperties => ({
  padding: "6px 14px",
  border: `1px solid ${primary ? COLOR.amber : COLOR.border}`,
  background: primary ? "var(--wash-amber)" : "transparent",
  color: primary ? COLOR.amber : COLOR.text,
  cursor: "pointer",
  fontFamily: FONT_MONO,
  fontSize: 12
});

/** "25 min · maintain 13 · repair 4 · new 4 · push 4 (why)". */
export function PlanSplitLine({ plan }: { plan: NonNullable<DailyPlanDto["plan"]> }) {
  const [why, setWhy] = useState(false);
  return (
    <div style={{ fontFamily: FONT_MONO, fontSize: 13 }}>
      <span data-testid="plan-split-line" style={{ color: COLOR.text }}>
        {plan.split.line}
      </span>{" "}
      <button type="button" style={linkButton} onClick={() => setWhy((open) => !open)} aria-expanded={why}>
        (why)
      </button>
      {why ? (
        <ul data-testid="plan-split-why" style={{ margin: "6px 0 0", paddingLeft: 18, color: COLOR.textDim, fontSize: 12 }}>
          {plan.split.lanes.map((lane) => (
            <li key={lane.lane}>
              <span style={{ color: laneColor(lane.lane) }}>{lane.lane}</span> {lane.displayMinutes} min — {lane.reason}
            </li>
          ))}
          {plan.split.requestedMinutes > 0 ? (
            <li>your requests first: {aboutMinutes(plan.split.requestedMinutes)}, before the split</li>
          ) : null}
        </ul>
      ) : null}
    </div>
  );
}

/** "Block 2 of about 3 · maintain · about 8 min · why" (§6.5). */
export function PlanBlockLine({ plan, block }: { plan: NonNullable<DailyPlanDto["plan"]>; block: PlanBlockDto }) {
  const [why, setWhy] = useState(false);
  const total = Math.max(plan.blockCountEstimate, block.ordinal);
  const label = block.reading
    ? `reading ${block.reading.sectionTitle ?? ""}`.trim()
    : block.chosenBy === "learner_pick"
      ? "your pick"
      : block.lane ?? "block";
  return (
    <div data-testid="plan-block-line" style={{ fontFamily: FONT_MONO, fontSize: 13, color: COLOR.text }}>
      Block {block.ordinal} of about {total} · <span style={{ color: laneColor(block.lane) }}>{label}</span> ·{" "}
      {aboutMinutes(block.estMinutes)}
      {block.reading?.partial && block.reading.fullMinutes ? ` (of ${aboutMinutes(block.reading.fullMinutes)})` : ""} ·{" "}
      <button type="button" style={linkButton} onClick={() => setWhy((open) => !open)} aria-expanded={why}>
        why
      </button>
      {why ? (
        <div data-testid="plan-block-why" style={{ color: COLOR.textDim, fontSize: 12, marginTop: 4 }}>
          {block.why}
          {block.fallback ? " (the chooser's pick did not fit; the plan's own rule chose this)" : ""}
          {block.whyDetails ? (
            <details data-testid="plan-block-why-details" style={{ marginTop: 2 }}>
              <summary style={{ cursor: "pointer" }}>details</summary>
              {block.whyDetails}
              {block.whyWorkings ? ` ${block.whyWorkings}` : ""}
            </details>
          ) : null}
          {block.objectiveDecisionId ? <ObjectiveTrace decisionId={block.objectiveDecisionId} /> : null}
        </div>
      ) : null}
    </div>
  );
}

/** Router objective RO4: the trace of the decision behind a block, in plain words, only when asked. */
export function ObjectiveTrace({ decisionId }: { decisionId: string }) {
  const [lines, setLines] = useState<string[] | null>(null);
  const [failed, setFailed] = useState(false);
  const open = async () => {
    try {
      const result = await api.routerObjectiveExplain(decisionId);
      setLines(result.lines);
    } catch {
      setFailed(true);
    }
  };
  if (lines === null) {
    return (
      <div style={{ marginTop: 2 }}>
        <button type="button" data-testid="plan-block-objective-open" style={linkButton} onClick={() => void open()}>
          how was this chosen?
        </button>
        {failed ? <span> (not available right now)</span> : null}
      </div>
    );
  }
  return (
    <ul data-testid="plan-block-objective-trace" style={{ margin: "4px 0 0", paddingLeft: 18 }}>
      {lines.map((line, index) => (
        <li key={index}>{line}</li>
      ))}
    </ul>
  );
}

/** "14 demonstrated · 3 assumed · 9 learning · 6 untested — expected recall today 87%". */
export function PlanHeadline({ headline }: { headline: TodayHeadlineDto | null }) {
  if (!headline?.enabled || !headline.line) return null;
  return (
    <div data-testid="plan-headline" style={{ fontFamily: FONT_MONO, fontSize: 12, color: COLOR.textDim }} title={headline.expectedRecallTooltip}>
      {headline.line}
    </div>
  );
}

/** §7: survival-first. No overdue count, no streak, no debt. */
export function PlanReentryPanel({ reentry }: { reentry: NonNullable<NonNullable<DailyPlanDto["plan"]>["reentry"]> }) {
  const names = reentry.slippedNames.length ? ` (${reentry.slippedNames.join(", ")}${reentry.slippedCount > reentry.slippedNames.length ? ", …" : ""})` : "";
  return (
    <div
      data-testid="plan-reentry"
      role="status"
      style={{ padding: "10px 12px", borderLeft: `3px solid ${COLOR.cyan}`, background: COLOR.washCyan, fontSize: 13, color: COLOR.text }}
    >
      Welcome back — {reentry.gapDays} days. Still solid: {reentry.solidCount}. Slipped below target: {reentry.slippedCount}
      {names}. Today: a short re-entry, {aboutMinutes(reentry.planMinutes)}, {reentry.planItems} item
      {reentry.planItems === 1 ? "" : "s"}.
    </div>
  );
}

function BlockItems({ block }: { block: PlanBlockDto }) {
  const next = block.items.find((item) => item.state === "served") ?? block.items.find((item) => item.state === "planned");
  return (
    <ol style={{ margin: "6px 0 0", paddingLeft: 22, fontSize: 13 }}>
      {block.items.map((item) => {
        const current = item === next;
        const finished = item.state === "done" || item.state === "skipped";
        return (
          <li
            key={item.practiceItemId}
            data-testid="plan-item"
            data-state={item.state}
            aria-current={current ? "step" : undefined}
            style={{
              color: finished ? COLOR.textFaint : current ? COLOR.amber : COLOR.text,
              textDecoration: item.state === "skipped" ? "line-through" : undefined,
              padding: "1px 0"
            }}
          >
            {item.learningObjectTitle}
            <span style={{ color: COLOR.textFaint }}>
              {" "}· {aboutMinutes(item.estMinutes)}
              {item.origin === "followup" ? " · follow-up" : item.origin === "requested" ? " · your request" : ""}
              {item.state === "done" ? " · done" : item.state === "skipped" ? " · skipped" : ""}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export interface DailyPlanViewProps {
  data: DailyPlanDto;
  headline: TodayHeadlineDto | null;
  busy?: boolean;
  /** Serve the next step (Enter / Continue). */
  onContinue: () => void;
  onSetMinutes: (minutes: number) => void;
  onKeepGoing: () => void;
  onDone: () => void;
  onMoreNew: (confirm: boolean) => void;
  moreNewPreview?: DailyPlanDto["preview"] | null;
  onShowList: () => void;
  onSkip?: (practiceItemId: string) => void;
  /** Skip a current reading block from the block line (§6.10). */
  onSkipReading?: () => void;
  /** Teacher TE3b: a lesson offer's block. Its session, the lesson it opens on Start, and the plan's re-read
   *  once it is answered (absent: the block is shown without its card's buttons). */
  sessionId?: string | null;
  onStartLesson?: (entry: LessonEntry) => void;
  onOfferAnswered?: () => void;
  onError?: (message: string) => void;
  /** IH3: "Something else would help" was chosen and served at this plan boundary; Today opens what it served. */
  onSomethingElse?: (result: SomethingElseChosenDto) => void;
  /** IH6: open the question in progress again, when this Today can (a problem on an item). */
  onResumeQuestion?: (practiceItemId: string) => void;
}

/** Today, during the plan and when it is done (§6.5, §6.7). */
export function DailyPlanView({
  data,
  headline,
  busy = false,
  onContinue,
  onSetMinutes,
  onKeepGoing,
  onDone,
  onMoreNew,
  moreNewPreview = null,
  onShowList,
  onSkip,
  onSkipReading,
  sessionId = null,
  onStartLesson,
  onOfferAnswered,
  onError,
  onSomethingElse,
  onResumeQuestion
}: DailyPlanViewProps) {
  const plan = data.plan;
  const done = plan ? plan.status !== "open" : false;
  const current = plan?.blocks.find((block) => block.id === plan.currentBlockId) ?? null;
  // UX Phase 4 round 8: waiting for a hold to lift, there is nothing to begin.
  const waiting = !done && !current && plan?.waiting ? plan.waiting : null;

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (screenLeavesKey(event)) return;
      const tag = (event.target as HTMLElement | null)?.tagName?.toLowerCase();
      if (tag === "input" || tag === "textarea" || event.defaultPrevented || busy) return;
      if (event.key === "Enter") {
        event.preventDefault();
        if (done) onKeepGoing();
        else if (!waiting) onContinue();
      } else if (event.key === "l") {
        event.preventDefault();
        onShowList();
      } else if (done && event.key === "d") {
        event.preventDefault();
        onDone();
      } else if (!done && plan && (event.key === "ArrowLeft" || event.key === "ArrowRight")) {
        event.preventDefault();
        const choices = plan.minuteChoices;
        const index = choices.indexOf(plan.rememberedMinutes);
        const next = choices[Math.max(0, Math.min(choices.length - 1, (index < 0 ? 0 : index) + (event.key === "ArrowLeft" ? -1 : 1)))];
        if (next !== undefined && next !== plan.rememberedMinutes) onSetMinutes(next);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [busy, done, onContinue, onDone, onKeepGoing, onSetMinutes, onShowList, plan, waiting]);

  if (!plan) return null;
  const day = data.day;
  const streak = data.streak;
  const upcoming = plan.projected[0] ?? null;

  return (
    <div data-testid="daily-plan" style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      <div style={{ padding: "16px 22px", display: "flex", flexDirection: "column", gap: 12, overflowY: "auto", flex: 1 }}>
        {plan.kind === "reentry" && plan.reentry && !done ? <PlanReentryPanel reentry={plan.reentry} /> : null}
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <span style={{ fontFamily: FONT_MONO, color: COLOR.amber, fontWeight: 600 }}>
            {plan.kind === "keep_going" ? "Keep going" : plan.kind === "reentry" ? "Re-entry" : "Today"}
          </span>
          <PlanSplitLine plan={plan} />
        </div>
        <div role="radiogroup" aria-label="minutes today" style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {plan.minuteChoices.map((minutes) => {
            const selected = minutes === plan.rememberedMinutes;
            return (
              <span
                key={minutes}
                role="radio"
                aria-checked={selected}
                onClick={() => !selected && onSetMinutes(minutes)}
                style={{
                  padding: "3px 10px",
                  border: `1px solid ${selected ? COLOR.amber : COLOR.border}`,
                  background: selected ? "var(--wash-amber)" : "transparent",
                  color: selected ? COLOR.amber : COLOR.text,
                  cursor: "pointer",
                  fontSize: 12,
                  fontFamily: FONT_MONO
                }}
              >
                {minutes}m
              </span>
            );
          })}
        </div>
        <PlanHeadline headline={data.headlineEnabled === false ? null : headline} />

        {done ? (
          <PlanDone
            data={data}
            day={day}
            streakDays={streak?.current ?? null}
            streakToday={streak?.activeToday ?? false}
            onKeepGoing={onKeepGoing}
            onDone={onDone}
            onMoreNew={onMoreNew}
            moreNewPreview={moreNewPreview}
            busy={busy}
          />
        ) : current ? (
          <div style={{ border: `1px solid ${COLOR.border}`, padding: "10px 14px" }}>
            <PlanBlockLine plan={plan} block={current} />
            {current.lessonOffer && onOfferAnswered ? (
              <div style={{ marginTop: 6 }}>
                <LessonOfferBlock offer={current.lessonOffer} sessionId={sessionId} onStartLesson={onStartLesson}
                                  onAnswered={onOfferAnswered} onError={onError ?? (() => undefined)} />
              </div>
            ) : current.reading ? (
              <div style={{ fontSize: 13, marginTop: 6, color: COLOR.text }}>
                Continue {current.reading.sectionTitle} · {aboutMinutes(current.estMinutes)}
                {current.reading.partial && current.reading.fullMinutes ? ` (of ${aboutMinutes(current.reading.fullMinutes)})` : ""}
                {onSkipReading ? (
                  <button type="button" style={linkButton} onClick={onSkipReading}>
                    skip
                  </button>
                ) : null}
              </div>
            ) : (
              <BlockItems block={current} />
            )}
            <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
              <button type="button" style={actionButton(true)} onClick={onContinue} disabled={busy}>
                {busy ? "opening…" : current.startedAt ? "continue ↵" : "begin ↵"}
              </button>
              {onSkip && !current.reading && !current.lessonOffer ? (
                <button
                  type="button"
                  style={actionButton()}
                  disabled={busy}
                  onClick={() => {
                    const next = current.items.find((item) => item.state === "served" || item.state === "planned");
                    if (next) onSkip(next.practiceItemId);
                  }}
                >
                  skip this item
                </button>
              ) : null}
            </div>
            {/* IH3: the quiet link at a plan boundary, only with a session (the choice is served into it). */}
            {onSomethingElse && sessionId ? (
              <div style={{ marginTop: 10 }}>
                <SomethingElse sessionId={sessionId} surface="today" enabled={Boolean(data.somethingElse)}
                               canStartLesson={Boolean(onStartLesson)} hidePlansPick={Boolean(current.lessonOffer)}
                               onChosen={onSomethingElse} onError={onError ?? (() => undefined)} />
              </div>
            ) : null}
          </div>
        ) : plan.questionInProgress ? (
          <div data-testid="plan-in-progress" style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 13, color: COLOR.text }}>
            {questionInProgressLine(plan.questionInProgress)}
            <QuestionInProgress
              question={plan.questionInProgress}
              onResume={onResumeQuestion && plan.questionInProgress.practiceItemId ? () => onResumeQuestion(plan.questionInProgress!.practiceItemId!) : undefined}
              onError={onError ?? (() => undefined)}
            />
            <div>
              <button type="button" style={actionButton(true)} onClick={onContinue} disabled={busy}>
                {busy ? "opening…" : "begin ↵"}
              </button>
            </div>
          </div>
        ) : plan.waiting ? (
          <div data-testid="plan-waiting" style={{ fontSize: 13, color: COLOR.textDim }}>
            {waitingLine(plan.waiting)}
          </div>
        ) : (
          <div data-testid="plan-choosing" style={{ fontSize: 13, color: COLOR.textDim }}>
            Choosing the next block…
            {plan.deciding ? (
              <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
                <button type="button" style={actionButton(true)} onClick={onContinue} disabled={busy}>
                  {busy ? "opening…" : "begin ↵"}
                </button>
              </div>
            ) : null}
          </div>
        )}

        {!done && upcoming ? (
          <div data-testid="plan-next" style={{ fontFamily: FONT_MONO, fontSize: 12, color: COLOR.textDim }}>
            next: {upcoming.readingTitle ? `reading ${upcoming.readingTitle}` : upcoming.lane} · {aboutMinutes(upcoming.estMinutes)}
            {plan.projected.length > 1 ? ` · then ${plan.projected.length - 1} more` : ""}
          </div>
        ) : null}
      </div>
      <KeyBar
        keys={
          done
            ? [
                { key: "↵", label: "keep going" },
                { key: "d", label: "done" },
                { key: "l", label: "full list" }
              ]
            : waiting
              ? [
                  { key: "←/→", label: "minutes" },
                  { key: "l", label: "full list" }
                ]
              : [
                  { key: "↵", label: current?.startedAt ? "continue" : "begin" },
                  { key: "←/→", label: "minutes" },
                  { key: "l", label: "full list" }
                ]
        }
        right={waiting ? { key: "", label: `back in ${waitingMinutes(waiting.until, waiting.minutes)} min` } : null}
      />
    </div>
  );
}

/** "Today complete · 26 min · 9 items", the streak marked, keep going or done (§6.5). */
export function PlanDone({
  data,
  day,
  streakDays,
  streakToday,
  onKeepGoing,
  onDone,
  onMoreNew,
  moreNewPreview,
  busy
}: {
  data: DailyPlanDto;
  day: DailyPlanDto["day"];
  streakDays: number | null;
  streakToday: boolean;
  onKeepGoing: () => void;
  onDone: () => void;
  onMoreNew: (confirm: boolean) => void;
  moreNewPreview: DailyPlanDto["preview"] | null;
  busy: boolean;
}) {
  const plan = data.plan!;
  const empty = (day?.plannedItems ?? 0) === 0 && (day?.readingBlocks ?? 0) === 0;
  const reentry = plan.kind === "reentry";
  const title = empty
    ? "Nothing due today"
    : reentry
      ? "Re-entry done. Keep going?"
      : "Today complete";
  return (
    <div data-testid="plan-done" style={{ border: `1px solid ${COLOR.border}`, padding: "12px 14px", display: "flex", flexDirection: "column", gap: 10 }}>
      <div style={{ fontSize: 15, color: COLOR.text }}>
        <span data-testid="plan-done-title">{title}</span>
        {!empty && day ? (
          <span data-testid="plan-done-figures" style={{ color: COLOR.textDim }}>
            {" "}· {wholeMinutes(day.actualMinutes)} min · {day.doneItems} item{day.doneItems === 1 ? "" : "s"}
          </span>
        ) : null}
        {streakDays && streakDays > 0 ? (
          <span style={{ color: COLOR.amber, fontFamily: FONT_MONO, fontSize: 12 }}>
            {" "}· ● {streakDays} day{streakDays === 1 ? "" : "s"} streak{streakToday ? " · today ✓" : ""}
          </span>
        ) : null}
      </div>
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
        <button type="button" style={actionButton(true)} onClick={onKeepGoing} disabled={busy}>
          keep going ↵
        </button>
        <button type="button" style={actionButton()} onClick={onDone} disabled={busy}>
          done
        </button>
        {!reentry ? (
          <button type="button" style={actionButton()} onClick={() => onMoreNew(false)} disabled={busy}>
            more new material
          </button>
        ) : null}
      </div>
      {moreNewPreview ? (
        <div data-testid="plan-more-new" style={{ fontSize: 12, color: COLOR.textDim }}>
          {moreNewPreview.available ? (
            <>
              {moreNewPreview.items} new item{moreNewPreview.items === 1 ? "" : "s"}, {aboutMinutes(moreNewPreview.estMinutes)} today ·
              adds about {minutesPerDay(moreNewPreview.addsMinutesPerDay)} min/day of reviews for two weeks.{" "}
              <button type="button" style={linkButton} onClick={() => onMoreNew(true)} disabled={busy}>
                add them
              </button>
            </>
          ) : (
            "No new material is ready to add."
          )}
        </div>
      ) : null}
    </div>
  );
}
