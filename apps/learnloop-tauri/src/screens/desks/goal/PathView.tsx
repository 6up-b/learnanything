// The path view (spec §12.5 + WB3 §2.1–§2.4 RP1/RP3/RP4):
// Supports both non-modal dockable Side-Peek rail mode (`mode="rail"`) and full 2-column overview (`mode="full"`),
// toggled via `shift+p`. Includes `Spine | DAG | Trace` tabs, Marimo asymmetric `↑ What blocks this?` /
// `↓ What does this unlock?` tracing, direct inline `answer it here` launch, and Timeful Pass-1 / Pass-2 strips.
import { useEffect, useMemo, useRef, useState, type KeyboardEvent as ReactKeyboardEvent, type ReactNode } from "react";
import type { DeliverableSectionDto, GoalBandDto, GoalBandLoDto, GoalLensSectionDto, ReadingPathDepth } from "../../../api/dto";
import { formatDay, goalLabel, readOrNot } from "./model";

export interface NotNeeded {
  extractionId: string;
  book: string;
  section: GoalLensSectionDto;
}

export type PathViewMode = "rail" | "full";
export type PathTab = "spine" | "dag" | "trace";
export type TraceDirection = "upstream" | "downstream";

export interface PathDependencyNode {
  learningObjectId: string;
  title?: string;
  readiness?: "demonstrated" | "in_progress" | "untested";
  primarySection?: { extractionId: string; sectionId: string; reason?: string } | null;
}

export interface PathDependencyTrace {
  upstreamBlockers: PathDependencyNode[];
  upstreamSatisfied?: string[];
  downstreamUnlocks: PathDependencyNode[];
}

export interface PathSectionPassInfo {
  currentPass: 1 | 2;
  pass2Eligible: boolean;
  pass2Reason?: string;
  preQuestions?: string[];
  nextPassEligibleAt?: string | null;
  connectWithSection?: string | null;
  contrastPrompt?: string | null;
}

export interface PathTraceEntry {
  extractionId: string;
  sectionId: string;
  title: string;
  book?: string;
  visitedAt?: string;
  startSpanId?: string | null;
}

type Line = NonNullable<GoalBandDto["path"]>["lines"][number];

function readiness(dot: GoalBandLoDto): string {
  if (dot.readiness === "demonstrated") return "demonstrated";
  if (dot.readiness === "likely") return "likely · LearnLoop's prediction";
  return "untested";
}

function readinessGlyph(dot: GoalBandLoDto): string {
  if (dot.readiness === "demonstrated") return "●";
  if (dot.readiness === "likely") return "◌";
  return "○";
}

function paceLine(band: GoalBandDto): string {
  const pace = band.pace;
  if (!band.goal.dueAt) {
    return pace ? `No deadline, so no pace target; you've averaged ${pace.attemptsPerDay} attempts a day over 14 days.` : "No deadline, so no pace target.";
  }
  if (!pace || pace.neededPerDay === null) return `Due ${formatDay(band.goal.dueAt)}.`;
  return `Due ${formatDay(band.goal.dueAt)}: about ${pace.neededPerDay} attempts a day needed; you've averaged ${pace.attemptsPerDay}.`;
}

/** "change: type what's missing or not needed": a press opens a line for the learner's words, which go to the goal as
 *  a correction of its scope (curriculum.set_scope); without a way to send them, the line is not offered. */
function ScopeCorrection({ onCorrect }: { onCorrect?: (text: string) => void }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  if (!onCorrect) return null;
  if (!open) {
    return <> · <button type="button" className="faint gp-change" data-gp-change="" onClick={() => setOpen(true)}>change: type what's missing or not needed</button></>;
  }
  return (
    <> · <input
      className="gp-change-in" data-gp-change="" autoFocus value={text} aria-label="what's missing or not needed"
      placeholder="what's missing, or not needed"
      onChange={(event) => setText(event.target.value)}
      onKeyDown={(event) => {
        // Its keys are the learner's words: the path's own p and esc do not close the path from here.
        event.stopPropagation();
        if (event.key === "Escape") { setOpen(false); setText(""); }
        if (event.key === "Enter" && text.trim()) { onCorrect(text.trim()); setOpen(false); setText(""); }
      }} /></>
  );
}

export function PathView({
  band,
  here,
  notNeeded,
  onClose,
  onDepth,
  onOpen,
  onUseInstead,
  onReadAnyway,
  onAddPhrase,
  onCorrect,
  lessonRow,
  mode,
  docked,
  onToggleMode,
  onDockAsSlot,
  initialTab = "spine",
  dependencyTrace,
  onRequestTrace,
  onStartColdCheck,
  passInfo,
  onCompletePass1,
  onOpenPass2,
  traceEntries,
}: {
  band: GoalBandDto;
  here: string | null;
  notNeeded: NotNeeded[];
  onClose: () => void;
  onDepth: (depth: ReadingPathDepth) => void;
  onOpen: (section: { extractionId: string; sourceId?: string; startSpanId: string | null }) => void;
  onUseInstead: (learningObjectId: string, section: DeliverableSectionDto) => void;
  onReadAnyway: (extractionId: string, sectionId: string, on: boolean) => void;
  onAddPhrase: (phrase: string) => void;
  /** The learner's correction of the goal's scope, in their words (absent: no change line). */
  onCorrect?: (text: string) => void;
  /** The Teacher lesson on an LO, if one exists (opens its window): the desks' lesson windows render it. */
  lessonRow?: (learningObjectId: string) => ReactNode;
  /** Non-modal dockable Side-Peek rail ("rail") vs. full 2-column overview ("full"). */
  mode?: PathViewMode;
  /** When docked into a desk rail without an explicit `mode`, defaults to `"rail"`. */
  docked?: boolean;
  /** Invoked when the user presses `shift+p` or clicks the expand/collapse toggle. */
  onToggleMode?: () => void;
  /** Invoked when the user clicks `Dock as slot` to pin as a desk `reading_path` window. */
  onDockAsSlot?: () => void;
  /** Active view tab inside the path rail (`spine` | `dag` | `trace`). */
  initialTab?: PathTab;
  /** Optional server-provided dependency trace keyed by target LO ID (RP3). */
  dependencyTrace?: Record<string, PathDependencyTrace>;
  /** Optional callback when the learner activates upstream/downstream trace on a row. */
  onRequestTrace?: (learningObjectId: string, direction: TraceDirection) => void;
  /** Direct inline cold-check launch (replaces punting to Today, RP1). */
  onStartColdCheck?: (learningObjectId: string) => void;
  /** Optional Timeful Pass-1 / Pass-2 metadata keyed by `${extractionId}/${sectionId}` or `sectionId` (RP4). */
  passInfo?: Record<string, PathSectionPassInfo>;
  /** Callback when the learner completes Pass 1 on a section. */
  onCompletePass1?: (extractionId: string, sectionId: string) => void;
  /** Callback when the learner opens a Pass 2 contrast prompt. */
  onOpenPass2?: (extractionId: string, sectionId: string) => void;
  /** Optional chronological reading trail for the `Trace` tab. */
  traceEntries?: readonly PathTraceEntry[];
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [uncontrolledMode, setUncontrolledMode] = useState<PathViewMode>(() => mode ?? (docked ? "rail" : "full"));
  const activeMode: PathViewMode = mode ?? uncontrolledMode;
  const [tab, setTab] = useState<PathTab>(initialTab);
  const [activeTrace, setActiveTrace] = useState<{ loId: string; direction: TraceDirection } | null>(null);

  useEffect(() => {
    if (activeMode === "full") {
      ref.current?.focus({ preventScroll: true });
    }
  }, [activeMode]);

  const lines = useMemo(
    () => new Map<string, Line>((band.path?.lines ?? []).map((line) => [line.learningObjectId, line])),
    [band.path?.lines],
  );
  const dots = band.learningObjects ?? [];
  const needed = dots.filter((dot) => dot.kind === "needed").length;
  const prerequisites = dots.filter((dot) => dot.kind === "prerequisite").length;
  const depthLabel = band.depths?.find((depth) => depth.id === band.depth)?.label ?? "";

  const handleToggleMode = () => {
    if (mode === undefined) {
      setUncontrolledMode((prev) => (prev === "rail" ? "full" : "rail"));
    }
    onToggleMode?.();
  };

  const handleTraceToggle = (loId: string, direction: TraceDirection) => {
    setActiveTrace((prev) => {
      if (prev && prev.loId === loId && prev.direction === direction) {
        return null;
      }
      onRequestTrace?.(loId, direction);
      return { loId, direction };
    });
  };

  // Compute highlighted LO IDs when an asymmetric trace filter is active (RP3).
  const highlightedIds = useMemo<Set<string> | null>(() => {
    if (!activeTrace) return null;
    const { loId, direction } = activeTrace;
    const result = new Set<string>([loId]);
    const trace = dependencyTrace?.[loId];
    if (trace) {
      const list = direction === "upstream" ? trace.upstreamBlockers : trace.downstreamUnlocks;
      for (const item of list) result.add(item.learningObjectId);
      return result;
    }
    // Safe fallback using path ordering when server dependencyTrace isn't provided.
    const idx = dots.findIndex((d) => d.learningObjectId === loId);
    if (idx < 0) return result;
    if (direction === "upstream") {
      for (let i = 0; i < idx; i += 1) {
        const candidate = dots[i];
        if (candidate.kind === "prerequisite" && candidate.readiness !== "demonstrated") {
          result.add(candidate.learningObjectId);
        }
      }
    } else {
      for (let i = idx + 1; i < dots.length; i += 1) {
        const candidate = dots[i];
        if (candidate.kind === "needed") {
          result.add(candidate.learningObjectId);
        }
      }
    }
    return result;
  }, [activeTrace, dependencyTrace, dots]);

  // Derived Trace list when `traceEntries` is not explicitly supplied.
  const derivedTrace = useMemo<readonly PathTraceEntry[]>(() => {
    if (traceEntries) return traceEntries;
    const out: PathTraceEntry[] = [];
    for (const line of band.path?.lines ?? []) {
      if (line.section.read) {
        out.push({
          extractionId: line.section.extractionId,
          sectionId: line.section.sectionId,
          title: line.section.title,
          book: line.section.book,
          startSpanId: line.section.startSpanId,
        });
      }
    }
    return out;
  }, [traceEntries, band.path?.lines]);

  const onKeyDown = (event: ReactKeyboardEvent) => {
    // Shift+P expands/collapses between Side-Peek rail and full overview (spec §2.1, §10).
    if (event.shiftKey && event.key.toLowerCase() === "p" && !event.altKey && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      event.stopPropagation();
      handleToggleMode();
      return;
    }
    // Esc clears an active asymmetric trace filter first; otherwise closes the path view.
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      if (activeTrace) {
        setActiveTrace(null);
      } else {
        onClose();
      }
      return;
    }
    if (event.key === "p" && !event.shiftKey && !event.altKey && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      event.stopPropagation();
      onClose();
    }
  };

  const resolvePassInfo = (line: Line | undefined): PathSectionPassInfo | null => {
    if (!passInfo || !line) return null;
    const compositeKey = `${line.section.extractionId}/${line.section.sectionId}`;
    return passInfo[compositeKey] ?? passInfo[line.section.sectionId] ?? null;
  };

  const isRail = activeMode === "rail";
  const containerClass = isRail ? "gpath desk-gpath gpath-rail" : "ovl gpath desk-gpath";
  const containerStyle = isRail
    ? { width: "clamp(280px, 28vw, 380px)", display: "flex", flexDirection: "column" as const }
    : undefined;

  return (
    <div
      ref={ref}
      className={containerClass}
      style={containerStyle}
      role={isRail ? "complementary" : "dialog"}
      aria-label="your path"
      tabIndex={-1}
      onKeyDown={onKeyDown}
      data-goal-path=""
      data-path-mode={activeMode}
    >
      {!isRail ? (
        <div className="gp-l">
          <div className="gb-lab">{goalLabel(band)} <span className="gb-prov">your words, {formatDay(band.goal.setAt)}</span></div>
          <h3>“{band.goal.sentence}”</h3>
          <div className="gp-scope"><b>{needed} topic{needed === 1 ? "" : "s"} for your goal</b> and {prerequisites} background topic{prerequisites === 1 ? "" : "s"}<ScopeCorrection onCorrect={onCorrect} /></div>
          {(band.unmatched ?? []).map((phrase) => (
            <div key={phrase.phrase} className="gp-unm">
              “<i>{phrase.phrase}</i>” isn't in your library yet{phrase.proposedTitle ? <> → {phrase.proposedTitle}</> : null}
              {/* A phrase the server masked (it names a topic whose check is due) is not offered to add as it reads. */}
              {phrase.held ? null : <button type="button" className="act" onClick={() => onAddPhrase(phrase.phrase)}>add it</button>}
            </div>
          ))}
          <div className="gp-depth">
            <div className="gb-lab">how deep for this? · one depth per goal</div>
            {(band.depths ?? []).map((depth) => (
              <button key={depth.id} type="button" className={`gp-d${depth.id === band.depth ? " on" : ""}`} aria-pressed={depth.id === band.depth} onClick={() => onDepth(depth.id)}>
                <b>{depth.label}</b>
                {depth.sections !== null ? <span className="len"> · {depth.sections} section{depth.sections === 1 ? "" : "s"} · {depth.minutes} min</span> : null}
                <span className="t">{depth.means}</span>
              </button>
            ))}
          </div>
          <div className="gp-ready">
            <div className="gb-lab">am I ready?</div>
            Cold checks give you a chance to answer on your own. Readiness reflects your answers and LearnLoop’s estimates.
            <span className="faint">{paceLine(band)}</span>
          </div>
          <div className="gp-key">
            <div className="gb-lab">What the margin marks mean</div>
            <div><i className="b core" />Main reading for a goal topic</div>
            <div><i className="b sup" />Background, another explanation, or an example</div>
            <div><i className="b skip" />Not needed for your goal</div>
            <div className="faint">Some sections are needed only at a deeper level. Others cover topics treated as familiar.</div>
          </div>
        </div>
      ) : null}

      <div className="gp-r-wrap">
        <div className="gp-toolbar" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, marginBottom: 6 }}>
          <div className="gp-tabs" role="tablist" aria-label="how the path shows" style={{ display: "flex", gap: 4 }}>
            {(["spine", "dag", "trace"] as const).map((tabId) => (
              <button
                key={tabId}
                type="button"
                role="tab"
                aria-selected={tab === tabId}
                className={`gp-tab${tab === tabId ? " on" : ""}`}
                data-gp-tab={tabId}
                onClick={() => setTab(tabId)}
              >
                {tabId === "spine" ? "path" : tabId === "dag" ? "what needs what" : "read so far"}
              </button>
            ))}
          </div>
          <div className="gp-mode-actions" style={{ display: "flex", gap: 6, alignItems: "center" }}>
            <button
              type="button"
              className="gp-mode-btn"
              data-gp-mode-toggle=""
              title="keep the path beside the desk, or expand it (shift+p)"
              onClick={handleToggleMode}
            >
              {isRail ? "expand" : "keep beside"}
            </button>
            {onDockAsSlot ? (
              <button
                type="button"
                className="gp-dock-btn"
                data-gp-dock=""
                onClick={onDockAsSlot}
              >
                open as a window
              </button>
            ) : null}
          </div>
        </div>

        {activeTrace ? (
          <div className="gp-trace-banner" data-gp-trace-banner="" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 12, marginBottom: 6 }}>
            <span>
              {activeTrace.direction === "upstream" ? "↑ What blocks this?" : "↓ What does this unlock?"}
            </span>
            <button type="button" className="gp-trace-clear" onClick={() => setActiveTrace(null)}>
              Clear
            </button>
          </div>
        ) : null}

        <div className="gp-gh">your path · background topics first · {depthLabel}</div>

        {tab === "spine" ? (
          <>
            {dots.map((dot, index) => {
              const line = lines.get(dot.learningObjectId);
              const later = dot.kind === "later";
              const isHere = here === dot.learningObjectId;
              const isDimmedByTrace = highlightedIds !== null && !highlightedIds.has(dot.learningObjectId);
              const isTraceSource = activeTrace?.loId === dot.learningObjectId;
              const secPass = resolvePassInfo(line);

              return (
                <div
                  key={dot.learningObjectId}
                  className={`gp-lo${later ? " later" : ""}${isHere ? " here" : ""}`}
                  style={isDimmedByTrace ? { opacity: 0.3 } : undefined}
                  aria-current={isHere ? "location" : undefined}
                  data-gp-lo={dot.learningObjectId}
                  data-trace-state={highlightedIds === null ? undefined : isDimmedByTrace ? "dimmed" : "highlighted"}
                >
                  <div className="gp-h">
                    <span className={`gp-n rd-${dot.readiness}${dot.kind === "prerequisite" ? " pre" : ""}`} />
                    <span className="gp-ord">{index + 1}</span>
                    <span className="gp-ti">{dot.title ?? "a topic with a cold check due"}</span>
                    <span className={`gp-tag ${later ? "later" : dot.kind === "needed" ? "core" : "prerequisite"}`}>{later ? "Deeper study" : dot.kind === "needed" ? "Goal topic" : "Background"}</span>
                    {isHere ? <span className="gp-tag here">In view</span> : null}
                    <span className="grow" />
                    {!dot.held ? (
                      <span className="gp-trace-btns" style={{ display: "inline-flex", gap: 2, marginRight: 6 }}>
                        <button
                          type="button"
                          className={`gp-trace-btn${isTraceSource && activeTrace?.direction === "upstream" ? " on" : ""}`}
                          aria-label="What blocks this?"
                          aria-pressed={isTraceSource && activeTrace?.direction === "upstream"}
                          title="↑ What blocks this?"
                          data-gp-trace-up={dot.learningObjectId}
                          onClick={() => handleTraceToggle(dot.learningObjectId, "upstream")}
                        >
                          ↑
                        </button>
                        <button
                          type="button"
                          className={`gp-trace-btn${isTraceSource && activeTrace?.direction === "downstream" ? " on" : ""}`}
                          aria-label="What does this unlock?"
                          aria-pressed={isTraceSource && activeTrace?.direction === "downstream"}
                          title="↓ What does this unlock?"
                          data-gp-trace-down={dot.learningObjectId}
                          onClick={() => handleTraceToggle(dot.learningObjectId, "downstream")}
                        >
                          ↓
                        </button>
                      </span>
                    ) : null}
                    <span className={`gp-rd rd-${dot.readiness}`}>{readiness(dot)}</span>
                  </div>
                  {line ? (
                    <button type="button" className="gp-prim" onClick={() => onOpen({ extractionId: line.section.extractionId, sourceId: line.section.sourceId, startSpanId: line.section.startSpanId })}>
                      <span className="g">§</span>
                      <span className="gp-src">{line.section.book}</span>
                      <span className="gp-at">{line.section.title}</span>
                      <span className="gp-why">{line.section.treatmentWords}{line.reason ? ` · ${line.reason}` : ""}</span>
                      <span className="gp-st">{readOrNot(line.section.read)}{line.override ? ` · ${{ use_instead: "You chose this section", read_anyway: "You chose to read it anyway", skip: "You chose to skip it", check_later: "You asked for a cold check later" }[line.override]}` : ""}</span>
                    </button>
                  ) : dot.primary ? (
                    <button type="button" className="gp-prim" onClick={() => onOpen({ extractionId: dot.primary!.extractionId, startSpanId: dot.primary!.startSpanId })}>
                      <span className="g">§</span>
                      <span className="gp-src">{dot.primary.book}</span>
                      <span className="gp-at">{dot.primary.title}</span>
                      <span className="gp-why">{later ? "Needed only at a deeper level" : "Suggested reading"}</span>
                      <span className="gp-st" />
                    </button>
                  ) : null}
                  {secPass && line ? (
                    <div className="gp-pass-strip" data-gp-pass={line.section.sectionId}>
                      {secPass.pass2Eligible ? (
                        <>
                          <span className="gp-pass-label">
                            Pass 2 · Connect with {secPass.connectWithSection ? `§${secPass.connectWithSection}` : "later reading"}
                          </span>
                          {secPass.contrastPrompt ? <span className="gp-pass-prompt"> — {secPass.contrastPrompt}</span> : null}
                          {onOpenPass2 ? (
                            <button
                              type="button"
                              className="gp-pass-act"
                              onClick={() => onOpenPass2(line.section.extractionId, line.section.sectionId)}
                            >
                              Open Pass 2
                            </button>
                          ) : null}
                        </>
                      ) : (
                        <>
                          <span className="gp-pass-label">Pass 1</span>
                          {secPass.preQuestions && secPass.preQuestions.length > 0 ? (
                            <span className="gp-pass-preq"> · {secPass.preQuestions.length} pre-question{secPass.preQuestions.length === 1 ? "" : "s"}</span>
                          ) : null}
                          {onCompletePass1 ? (
                            <button
                              type="button"
                              className="gp-pass-act"
                              onClick={() => onCompletePass1(line.section.extractionId, line.section.sectionId)}
                            >
                              Complete Pass 1
                            </button>
                          ) : null}
                        </>
                      )}
                    </div>
                  ) : null}
                  {(line?.alternates ?? []).map((alternate) => (
                    <div key={`${alternate.extractionId}/${alternate.sectionId}`} className="gp-alt" role="group">
                      <button type="button" className="gp-alt-open" onClick={() => onOpen({ extractionId: alternate.extractionId, sourceId: alternate.sourceId, startSpanId: alternate.startSpanId })}>
                        <span className="g">§</span>
                        <span className="gp-src">Another explanation · {alternate.book}</span>
                        <span className="gp-at">{alternate.title}</span>
                        <span className="gp-why">{alternate.difference || alternate.treatmentWords}</span>
                      </button>
                      {alternate.canUseInstead ? (
                        <button type="button" className="gp-st gp-use" onClick={() => onUseInstead(dot.learningObjectId, alternate)}>use this one instead</button>
                      ) : <span className="gp-st" />}
                    </div>
                  ))}
                  {dot.check ? (
                    <div className={`gp-chk${dot.check === "answered" ? " done" : ""}`}>
                      <span className="g">◇</span>
                      <span className="gp-src">cold check</span>
                      <span className="gp-at">{dot.check === "due" ? "Due" : "Answered today"}</span>
                      <span className="gp-why">
                        {dot.check === "due" ? (
                          <button
                            type="button"
                            className="gp-cold-launch"
                            data-gp-cold-check={dot.learningObjectId}
                            onClick={() => onStartColdCheck?.(dot.learningObjectId)}
                          >
                            answer it here
                          </button>
                        ) : "answered on your own"}
                      </span>
                      <span className="gp-st" />
                    </div>
                  ) : null}
                  {line?.exercise ? (
                    <button type="button" className="gp-alt" onClick={() => onOpen({ extractionId: line.exercise!.extractionId, startSpanId: line.exercise!.spanIds[0] ?? null })}>
                      <span className="g">§</span>
                      <span className="gp-src">exercise worth trying</span>
                      <span className="gp-at">{line.exercise.label}</span>
                      <span className="gp-why">From the main reading</span>
                      <span className="gp-st" />
                    </button>
                  ) : null}
                  {lessonRow ? lessonRow(dot.learningObjectId) : null}
                </div>
              );
            })}
            <div className="gp-grp skipg">
              <div className="gp-gh">┊ Not needed for your goal · read it anyway</div>
              {notNeeded.length === 0 ? <div className="gp-s"><span className="g" /><span className="gp-why">nothing in the readings on your desk</span></div> : null}
              {notNeeded.map((entry) => (
                <div key={`${entry.extractionId}/${entry.section.sectionId}`} className="gp-s" data-gp-skip={entry.section.sectionId}>
                  <span className="g">§</span>
                  <span className="gp-src">{entry.book}</span>
                  <span className="gp-at">{entry.section.title}</span>
                  <span className="gp-why">
                    {entry.section.level === "later" ? "Needed only at a deeper level. " : ""}{entry.section.reasonMd}
                    <button type="button" className="gp-anyway" onClick={() => onReadAnyway(entry.extractionId, entry.section.sectionId, entry.section.choice !== "read_anyway")}>
                      {entry.section.choice === "read_anyway" ? "dim it again" : "read it anyway"}
                    </button>
                  </span>
                </div>
              ))}
            </div>
          </>
        ) : tab === "dag" ? (
          <div className="gp-dag" data-gp-dag="" aria-label="prerequisite dependency graph">
            {dots.map((dot, idx) => {
              const line = lines.get(dot.learningObjectId);
              const isDimmedByTrace = highlightedIds !== null && !highlightedIds.has(dot.learningObjectId);
              return (
                <div
                  key={dot.learningObjectId}
                  className="gp-dag-node"
                  data-gp-dag-node={dot.learningObjectId}
                  style={{ opacity: isDimmedByTrace ? 0.3 : 1, padding: "4px 0" }}
                >
                  <button
                    type="button"
                    className="gp-dag-btn"
                    onClick={() => {
                      if (line) {
                        onOpen({ extractionId: line.section.extractionId, sourceId: line.section.sourceId, startSpanId: line.section.startSpanId });
                      } else if (dot.primary) {
                        onOpen({ extractionId: dot.primary.extractionId, startSpanId: dot.primary.startSpanId });
                      }
                    }}
                  >
                    <span className="gp-dag-glyph">{readinessGlyph(dot)}</span>{" "}
                    <span className="gp-dag-title">{dot.title ?? "a topic with a cold check due"}</span>{" "}
                    <span className="gp-dag-kind">({dot.kind === "prerequisite" ? "prereq" : "goal"})</span>
                  </button>
                  {idx < dots.length - 1 ? <div className="gp-dag-edge" aria-hidden="true">↓</div> : null}
                </div>
              );
            })}
          </div>
        ) : (
          <div className="gp-trace-view" data-gp-trace-view="" aria-label="reading trace">
            {derivedTrace.length === 0 ? (
              <div className="gp-why">No sections traversed on this path yet.</div>
            ) : (
              derivedTrace.map((entry, idx) => (
                <button
                  key={`${entry.extractionId}/${entry.sectionId}/${idx}`}
                  type="button"
                  className="gp-prim"
                  data-gp-trace-item={entry.sectionId}
                  onClick={() => onOpen({ extractionId: entry.extractionId, startSpanId: entry.startSpanId ?? null })}
                >
                  <span className="g">§</span>
                  <span className="gp-src">{entry.book ?? entry.extractionId}</span>
                  <span className="gp-at">{entry.title}</span>
                  {entry.visitedAt ? <span className="gp-st">{formatDay(entry.visitedAt)}</span> : null}
                </button>
              ))
            )}
          </div>
        )}
      </div>
      <button type="button" className="gp-close" aria-label="close your path" onClick={onClose}>esc</button>
    </div>
  );
}
