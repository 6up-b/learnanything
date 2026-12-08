// A Teacher lesson as a pad in a stack (spec §11.1): "a pad like any other", yours to keep. Above the lesson, its
// mode buttons (review, or "lesson" while it is open, and "your additions"); then the lesson itself, LessonView in
// its window frame (or, for a notebook lesson, RD9b's frame through the host's seam); then the learner's own notes
// under it, a `lesson_additions` pad written through RD4's pad ops (the stack renders those blocks, so every pad
// insert, edit and menu works there).
//
// A finished lesson reopened is its review: LessonView reads it with lesson.view only, so nothing is regenerated,
// no model is called and nothing new is written.
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import type { LessonViewDto } from "../../../api/dto";
import { LessonView, type LessonEntry } from "../../LessonView";
import { PausedPart } from "../lifecycle";
import type { LessonsHost } from "./host";
import { lessonMedium, modeButtons, modeLine, type LessonMode } from "./model";

export interface LessonPaperProps {
  host: LessonsHost;
  /** The stack item's key (an opening's until its lesson exists). */
  itemKey: string;
  lessonId: string | null;
  entry: LessonEntry;
  /** The learner's notes under the lesson (the stack renders the additions pad's blocks and its "write here" line). */
  additions: ReactNode;
  /** Whether the additions pad has anything in it (shown under the lesson in review too, then). */
  hasAdditions: boolean;
}

export function LessonPaper({ host, itemKey, lessonId, entry, additions, hasAdditions }: LessonPaperProps) {
  const [mode, setMode] = useState<LessonMode>("lesson");
  // Whether the paper is in view in its stack (scrolled away, it reads, polls and counts nothing, as a paused window).
  const paper = useRef<HTMLDivElement | null>(null);
  const [inView, setInView] = useState(true);
  useEffect(() => {
    const node = paper.current;
    if (!node || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver((entries) => setInView(entries.some((each) => each.isIntersecting)));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  const [view, setView] = useState<LessonViewDto | null>(null);
  // An opening's step: not started (a paused window), in flight, or over (failed outright when there is no view).
  const [step, setStep] = useState<"waiting" | "busy" | "over">("waiting");
  const onBusy = useCallback((busy: boolean) => setStep((now) => (busy ? "busy" : now === "busy" ? "over" : now)), []);
  const { desk } = host;
  const onView = useCallback((next: LessonViewDto) => {
    setView(next);
    if (!lessonId) desk.opened(itemKey, next.lessonId);
    else desk.noteView(lessonId, next);
  }, [desk, itemKey, lessonId]);
  const shareOpening = useCallback((send: () => Promise<LessonViewDto>, again?: boolean) => desk.shareOpening(itemKey, send, again),
    [desk, itemKey]);
  // With lessons off a restored lesson is only read and closed (no Continue, no Stop: both need the teacher).
  const shownEntry: LessonEntry = host.lessonsOff && entry.kind === "resume" ? { ...entry, readOnly: true } : entry;
  const closed = Boolean(view?.closed ?? (lessonId ? desk.summary(lessonId)?.closed : false));
  const shownId = lessonId ?? view?.lessonId ?? null;
  const notebook = view && shownId && lessonMedium(view) === "notebook" && host.notebookFrame ? host.notebookFrame(shownId, view) : null;
  return (
    <div className="lessonnb" data-lesson-paper={shownId ?? itemKey} ref={paper}>
      <div className="lhead">
        <span className="lg">◇</span>
        <span className="lt">Teacher lesson <span className="faint">· yours to keep, like your other pads</span></span>
        {!shownId && !view && step === "over" ? (
          // An opening that failed outright has no lesson to show: the learner lets its tab go.
          <button type="button" className="lclose" onClick={() => desk.dropOpening(itemKey)}>let it go</button>
        ) : null}
      </div>
      <div className="lmodes" role="group" aria-label="lesson modes">
        {modeButtons(closed).map((button) => (
          <button key={button.mode} type="button" className={mode === button.mode ? "on" : ""} aria-pressed={mode === button.mode}
                  data-lmode={button.mode} onClick={() => setMode(button.mode)} disabled={button.mode === "additions" && !shownId}>
            {button.label}
          </button>
        ))}
        <span className="lmd">{modeLine(mode, closed)}</span>
      </div>
      {/* Folded, not unmounted, under "your additions": a reply being written or a turn in flight stays as it was. */}
      <div className="lframe" hidden={mode !== "lesson"}>
        {notebook ?? (
          // Folded under "your additions", or scrolled out of view: paused, its drafts kept.
          <PausedPart paused={mode !== "lesson" || !inView}>
          <LessonView
            entry={shownEntry}
            frame="window"
            onView={onView}
            onBusy={onBusy}
            {...(lessonId ? {} : { shareOpening })}
            {...(host.openProbeScreen && shownId ? { onProbe: () => host.openProbeScreen!(shownId) } : {})}
            onError={host.onError}
            {...(host.onQuickCheck ? { onQuickCheck: host.onQuickCheck } : {})}
            {...(host.onLookInLibrary ? { onLookInLibrary: host.onLookInLibrary } : {})}
            onStartFresh={(learningObjectIds) => host.openLesson({ kind: "open", entry: "learning_object", learningObjectIds })}
          />
          </PausedPart>
        )}
      </div>
      {mode === "lesson" && !hasAdditions ? null : (
        <div className="laddl">
          <div className="lah">{mode === "additions" ? "your additions under this lesson · the lesson stays as the teacher made it" : "your additions under this lesson"}</div>
          {additions}
        </div>
      )}
    </div>
  );
}
