// The Lessons place: every lesson the learner took, open ones first, then finished ones, newest first. One action
// per row: Continue an open lesson (it resumes; a reply still waiting for the teacher is sent on), or Look back ▸ at
// a finished one (its replay: lesson.view, no model call, nothing written). Stopping is inside the lesson, not here.
//
// Each row says where the lesson is from what the sidecar read (lesson.list): its step, a position never a completion;
// when it was last used; and for a finished lesson the close card's own sentence for its later cold check, so the row
// never promises a check the card does not. A lesson on a topic a begun check covers names nothing and has no action
// until the check is done. With lessons switched off the list is the open lessons only (lesson.open_lessons), each
// still readable and closable (opened read only: no teacher call, the lesson's own close). A read that fails says so,
// with Retry.
import { useEffect, useState, type CSSProperties } from "react";
import { api } from "../../api/client";
import type { LessonLaterCheckDto, LessonSummaryDto, OpenLessonDto } from "../../api/dto";
import { COLOR, FONT_MONO } from "../../components/term";
import { quietLink } from "../../components/PlainParts";
import { NO_LATER_CHECK, delayedCheckWords, type LessonEntry } from "../LessonView";
import { dayWords, stepWords } from "./lessonWords";

export const LESSONS_TITLE = "Your lessons";
export const LESSONS_EMPTY = "No lessons yet. Press “Teach me this” after a miss, or learn something new.";
export const LESSONS_OFF = "Lessons are switched off. You can still read or close a lesson.";
export const LESSONS_FAILED = "Your lessons couldn't be read just now.";
export const HELD_ROW_NAME = "A lesson on a topic a check is waiting on";
export const HELD_ROW_LINE = "shown after the check";
export const LEARN_SOMETHING_NEW = "Learn something new ▸";
export { NO_LATER_CHECK };

const MADE_FROM: Record<LessonSummaryDto["madeFrom"], string> = {
  selection: "from a passage you picked",
  check: "from a check",
  question: "from a question you typed",
  suggestion: "from Today's suggestion",
  topic: "from a topic you picked",
};

/** An open lesson's line: "step 2 of 3 · used yesterday", or "started today · not planned yet" before its plan. */
export function openRowWords(lesson: Pick<LessonSummaryDto, "step" | "lastActiveAt" | "openedAt">, now?: Date): string {
  const step = stepWords(lesson.step);
  if (step) {
    const used = dayWords(lesson.lastActiveAt ?? lesson.openedAt, now);
    return used ? `${step} · used ${used}` : step;
  }
  const started = dayWords(lesson.openedAt, now);
  return started ? `started ${started} · not planned yet` : "not planned yet";
}

/** A finished lesson's line: how it ended and when, then what its close card says of the later cold check. */
export function finishedRowWords(lesson: Pick<LessonSummaryDto, "closeReason" | "lastActiveAt" | "openedAt" | "laterChecks">,
                                 now?: Date): string {
  const verb = lesson.closeReason === "goal_reached" ? "finished" : lesson.closeReason === "learner_stop" ? "stopped" : "ended";
  const day = dayWords(lesson.lastActiveAt ?? lesson.openedAt, now);
  const head = day ? `${verb} ${day}` : verb;
  const checks: LessonLaterCheckDto[] = lesson.laterChecks ?? [];
  if (lesson.laterChecks === undefined) return head;
  const later = checks.length ? checks.map((check) => delayedCheckWords(check, now?.getTime())).join(" ") : NO_LATER_CHECK;
  return `${head} · ${later}`;
}

type Row = LessonSummaryDto & { readOnly?: boolean };

function fromOpenLesson(lesson: OpenLessonDto): Row {
  return { ...lesson, closed: false, closeReason: null, madeFrom: "topic", additionsPadId: null, readOnly: true };
}

export function LessonsPage({
  lessonsOn,
  lessonShown,
  onOpenLesson,
}: {
  /** Lessons are switched on: the full list, and "Learn something new ▸". Off: the open lessons only. */
  lessonsOn: boolean;
  /** A lesson is on screen over this place: the list is read again when it closes (a Continue may have finished it). */
  lessonShown: boolean;
  /** Continue (resume), Look back ▸ (the replay) and Learn something new ▸ (the typed start). */
  onOpenLesson: (entry: LessonEntry) => void;
}) {
  const [rows, setRows] = useState<Row[] | null>(null);
  // A read that failed is said as one, with Retry: never the empty page's words over lessons that exist.
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (lessonShown) return;
    let cancelled = false;
    const read = lessonsOn
      ? api.lessonList({}).then((result) => result.lessons ?? [])
      : api.lessonOpenLessons().then((result) => (result.lessons ?? []).map(fromOpenLesson));
    read.then((next) => { if (!cancelled) { setRows(next); setFailed(false); } })
      .catch(() => { if (!cancelled) { setRows(null); setFailed(true); } });
    return () => { cancelled = true; };
  }, [lessonsOn, lessonShown, attempt]);

  const open = (rows ?? []).filter((row) => !row.closed);
  const finished = (rows ?? []).filter((row) => row.closed);
  const firstOpen = open.find((row) => !row.held)?.lessonId ?? null;
  return (
    <div data-testid="lessons-page" className="screen" style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      <div style={{ flex: 1, overflowY: "auto", padding: "20px 28px", display: "flex", flexDirection: "column", gap: 14,
                    maxWidth: 860, width: "100%", alignSelf: "center", boxSizing: "border-box", fontFamily: FONT_MONO }}>
        <h2 style={{ fontSize: 15, fontWeight: 400, color: COLOR.text, margin: 0 }}>{LESSONS_TITLE}</h2>
        {!lessonsOn ? <div data-testid="lessons-off" style={{ color: COLOR.textDim, fontSize: 13 }}>{LESSONS_OFF}</div> : null}
        {failed ? (
          <div data-testid="lessons-failed" role="status" style={{ color: COLOR.textDim, fontSize: 13 }}>
            {LESSONS_FAILED}{" "}
            <button type="button" className="plain-action" data-testid="lessons-retry" onClick={() => setAttempt((n) => n + 1)}>
              Retry
            </button>
          </div>
        ) : null}
        {rows !== null && rows.length === 0 && lessonsOn ? (
          <div data-testid="lessons-empty" style={{ color: COLOR.textDim, fontSize: 13 }}>{LESSONS_EMPTY}</div>
        ) : null}
        {open.length ? (
          <>
            <div style={groupLabel}>Open</div>
            <div style={rowsBox}>
              {open.map((row) => (
                <LessonRow key={row.lessonId} row={row} line={openRowWords(row)}
                           action={row.readOnly ? "Open" : "Continue"} primary={row.lessonId === firstOpen}
                           onAct={() => onOpenLesson({ kind: "resume", lessonId: row.lessonId,
                                                       ...(row.readOnly ? { readOnly: true } : {}) })} />
              ))}
            </div>
          </>
        ) : null}
        {finished.length ? (
          <>
            <div style={groupLabel}>Finished</div>
            <div style={rowsBox}>
              {finished.map((row) => (
                <LessonRow key={row.lessonId} row={row} line={finishedRowWords(row)} action="Look back ▸"
                           onAct={() => onOpenLesson({ kind: "resume", lessonId: row.lessonId })} />
              ))}
            </div>
          </>
        ) : null}
        {lessonsOn && rows !== null ? (
          <div>
            <button type="button" data-testid="lessons-learn-new" style={quietLink} onClick={() => onOpenLesson({ kind: "typed" })}>
              {LEARN_SOMETHING_NEW}
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );
}

function LessonRow({ row, line, action, primary = false, onAct }: {
  row: Row; line: string; action: "Continue" | "Open" | "Look back ▸"; primary?: boolean; onAct: () => void;
}) {
  if (row.held) {
    return (
      <div data-testid="lessons-row" data-held="true" style={rowStyle}>
        <span style={{ color: COLOR.textFaint }}>{HELD_ROW_NAME}</span>
        <span style={lineStyle}>{HELD_ROW_LINE}</span>
        <span />
      </div>
    );
  }
  const made = !row.closed && !row.readOnly ? MADE_FROM[row.madeFrom] : null;
  return (
    <div data-testid="lessons-row" data-lesson-id={row.lessonId} style={rowStyle}>
      <span style={{ color: COLOR.text, overflowWrap: "anywhere" }}>{row.title || row.goal || "Lesson"}</span>
      <span data-testid="lessons-row-line" style={lineStyle}>{made ? `${line} · ${made}` : line}</span>
      {action === "Look back ▸" ? (
        <button type="button" style={{ ...quietLink, color: COLOR.amberLink, textDecoration: "none" }} onClick={onAct}>{action}</button>
      ) : (
        <button type="button" className={primary ? "plain-action primary" : "plain-action"} onClick={onAct}>{action}</button>
      )}
    </div>
  );
}

const groupLabel: CSSProperties = { fontSize: 10, letterSpacing: "0.14em", textTransform: "uppercase", color: COLOR.textFaint, marginBottom: -6 };
const rowsBox: CSSProperties = { borderTop: `1px solid ${COLOR.border}` };
const rowStyle: CSSProperties = {
  display: "grid", gridTemplateColumns: "minmax(150px, 1.1fr) 2fr auto", gap: 14, alignItems: "baseline",
  padding: "11px 4px", borderBottom: `1px solid ${COLOR.border}`, fontSize: 13,
};
const lineStyle: CSSProperties = { color: COLOR.textDim, fontSize: 12 };
