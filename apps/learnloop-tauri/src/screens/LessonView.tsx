// Teacher TE1: a lesson (spec_teacher_v1 §19), as the lesson screen and as a lesson window show it.
//
// Reader workbench RD9a (spec_reader_workbench_v2 §11.1): this is the lesson screen's content, extracted, and used
// by both: `frame="screen"` is the full-screen lesson as it always was (LessonScreen); `frame="window"` is the same
// lesson inside a desk's window or stack tab, with the window's lifecycle (§3.6): a paused window starts no turn,
// reads nothing and polls nothing until it is live again, and its activity listeners go through the window's hub.
// The window sets the colour variables to the paper's, so the same markup reads as a pad; display math is fitted
// there (a pad is narrower than the screen). A finished lesson reopened is its review: lesson.view replays what was
// recorded, with no model call and nothing new written, and no control that would start a turn.
//
// Document typography, not chat bubbles: the teacher's text runs as a page;
// the learner's words sit in interjection cards. A plan map beside it shows
// where the lesson is (current, visited, upcoming): a position, never a
// completion. Predictions arrive open; a check stays collapsed until the
// learner opens it. Each check has an optional "your thinking" field (it goes
// to the teacher, never to the grader) and the confidence tap, shown once a
// draft exists. The close card promises only the checks that were actually
// set. "Check what I already know first" is offered at open and never
// prompted. Forecasts, receipts and routes stay in the inspector strip.
//
// Outages (review F11): when the teacher is unavailable the step that failed
// stays retryable. "Try again" resumes the saved lesson (an opening that failed
// after the lesson was saved carries its id, so it is resumed, never opened
// twice) or repeats an opening that saved nothing; after choosing "Use
// OpenRouter instead" the learner presses it to continue.
//
// Reader RW5d P4b (spec_reader_show_me_figures_v1 §6.5): the teacher's visual
// lands inline in its turn, drawn by the Reader's FigureInline (grammar or
// sketch). Its own predictions are suppressed in a lesson (the teacher poses
// the prediction or the check): the lesson's figure controller has the
// predictions contract off, and the server sends none. No "not right?", no
// region and no rich version in a lesson; a figure that couldn't be built or
// isn't shown says so in one quiet line.
//
// Teacher TE2-log (spec_teacher_v1 §11.6): while the view says `activityLog`, the
// screen reports its own activity intervals (foreground with input, or not) to
// lesson.activity, before every lesson step, when the window hides and when the
// screen closes (lessonActivity.ts). Times only; logging never blocks a step.
//
// Teacher TE2 (spec_teacher_v1 §11.3, §11.5, §19): a quick question the teacher asks for is written while the
// learner reads ("Preparing a question on this…", with "Teach it anyway"); the screen checks back until it is
// ready, then it opens like any question on your own: no sources, no help, the reply box away, until it is
// answered. A lesson can start from what the learner types ("What do you want to learn?"): the topics it needs are
// listed, and each part nothing in their books covers is offered once ("Not in your books yet: … Add it as a
// topic?"); a topic added that way is taught from LearnLoop's model.

import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore, type CSSProperties, type KeyboardEvent as ReactKeyboardEvent, type ReactNode } from "react";
import { api } from "../api/client";
import { poller } from "../api/poller";
import { createLessonActivity, type LessonActivityTracker } from "./lessonActivity";
import {
  inputFromRow, lessonRecovery, newRequestId, questionRef, resendable, type NotSentReason, type UnresolvedKind,
  type UnresolvedState, type UnresolvedStep,
} from "./lessonRecovery";

/** Each lesson view's own name in the shared input slot (lessonRecovery.ts). */
let viewCount = 0;

/** LS1b: what the goal box says when its job ended without a resolution or an error of its own. */
const GOAL_STOPPED = "Finding these topics stopped. Select Find again.";

/** LS1b: a typed goal's request id (the client's, so a repeat of the same request never resolves twice). */
function newGoalRequestId(): string {
  try {
    return `goal_${crypto.randomUUID()}`;
  } catch {
    return `goal_${Date.now()}_${Math.random().toString(36).slice(2)}`;
  }
}
import type {
  FigureViewDto, LessonDelayedCheckDto, LessonFeedEntryDto, LessonFigureStatus, LessonGoalDto, LessonGoalJobDto,
  LessonPendingInputDto, LessonPendingInputsDto, LessonTurnInput, LessonViewDto,
} from "../api/dto";
import { getCommandError } from "../errors";
import { COLOR, FONT_MONO, Faint } from "../components/term";
import { Waiting } from "../components/Waiting";
import { WAITING_COPY } from "../copy/waiting";
import { DIAGNOSIS_POLL_MS } from "../components/DiagnosisCard";
import { MarkdownMath } from "../render/MarkdownMath";
import { FigureInline } from "./reader/figures/FigureInline";
import { figurePlacementKey, type FiguresContract, type FiguresCtl } from "./reader/figures/useFigures";
import { useListenerHub, useWhenLive, useWindowPaused } from "./desks/lifecycle";
import { FitMath } from "./desks/fitMath";
import { DetailsToggle } from "../components/PlainParts";
import { stepOfPlan, stepWords } from "./lessons/lessonWords";
import "../styles/lessonScreen.css";
import "@fontsource-variable/literata";
import "@fontsource-variable/literata/wght-italic.css";

export type LessonEntry =
  | { kind: "open"; entry: "learning_object" | "reader_selection" | "new_topic"; learningObjectIds?: string[];
      selection?: { extractionId: string; spanIds: string[]; blockIds?: string[] }; title?: string;
      /** Teacher TE1b: the Start of Today's suggestion card (its decision and the lesson id its response recorded). */
      suggestion?: { decisionId: string; lessonId: string };
      /** IH7 (the owner's decision 2): the "learn this" preference this lesson was asked for with. */
      preferenceId?: string;
      /** A lesson opened from a diagnostic check: its episode, so the brief carries what the check found. */
      probeEpisodeId?: string }
  /** `readOnly`: opened with lessons switched off (the Lessons place's open lessons): it is read and may be closed,
   *  nothing is sent to the teacher (no resume, no reply, no answer, no stop). */
  | { kind: "resume"; lessonId: string; readOnly?: boolean }
  /** Teacher TE2: start from what the learner types. */
  | { kind: "typed" }
  /** Lessons LS3 (§5.5): an opening that never reached its lesson row, started again from Today under its own request id
   *  (the outbox opens it once, with the lesson id minted for it). */
  | { kind: "reopen"; input: LessonTurnInput; title?: string };

/** How often the screen checks back on a question being prepared (the diagnosis card's own interval, reused). */
export const PROBE_POLL_MS = DIAGNOSIS_POLL_MS;
/** LS2: a quick question held back while the vault's lesson lock was held (on the lesson screen itself). */
export const PROBE_LOCK_WAITING = "A quick question is waiting. It appears here as soon as the teacher has finished writing.";
/** LS4: LearnLoop was upgraded while the teacher was writing, after the step's words were saved in the lesson. */
export const UPGRADED_AFTER_JOURNAL = "LearnLoop was upgraded while the teacher was writing, so the reply wasn't saved. "
  + "Your words are in the lesson. Try again asks the teacher again, which may be paid a second time.";

const TAP_LABELS = ["1", "2", "3", "4", "5"];
const CLOSE_WORDS: Record<string, string> = {
  goal_reached: "Lesson finished.",
  learner_stop: "Lesson stopped.",
  budget: "This lesson reached its spending cap.",
  plan_unavailable: "The teacher became unavailable, so the lesson closed.",
  teacher_contract_failure: "The lesson couldn’t continue. Return to Path to choose what to study next.",
  protection_changed: "This lesson ended. Everything so far is saved; start a new lesson to continue.",
};

function dueWords(due: string | null | undefined, now: number = Date.now()): string | null {
  if (!due) return null;
  const day = new Date(`${due}T12:00:00`);
  if (Number.isNaN(day.getTime())) return due;
  const days = Math.round((day.getTime() - now) / 86_400_000);
  if (days <= 0) return "now";
  return days <= 1 ? "in about a day" : `in about ${days} days`;
}

/** Why a later cold check won't happen, in plain words (the lifecycle's reasons; anything else: the general line). */
const MISSING_WORDS: Record<string, string> = {
  not_written_by_its_date: "the question couldn’t be written in time",
  screen_uncertain: "we couldn’t be sure the question was different enough from the lesson to test you fairly",
  restates_lesson: "the question we wrote repeated the lesson’s own words",
  same_as_lesson_check: "the question we wrote repeated one of the lesson’s own questions",
  // A reply's text covered the answer; whether the learner had read that reply is not known, so never "shown".
  answer_shown: "a lesson reply covered the answer to this question",
  displayed_content_unrecoverable: "we couldn’t check the question against everything the lesson wrote",
  question_lost: "the question we wrote was lost",
  reserved_match: "the question we wrote was too close to one kept for a test",
  content_gone: "the topic the question was written for has since been removed",
};
const EXPOSED_WORDS: Record<string, string> = {
  answer_shown_since: "an answer on this topic was shown after the lesson, so it couldn’t test your memory",
  retaught_since: "this topic was taught again after the lesson, so it couldn’t test your memory",
};

/** What the lesson's close says about one later cold check: every state, never a promise of a check that won't come.
 *  The Lessons place shows the same sentence on the lesson's row. */
export function delayedCheckWords(check: Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason">,
                                  now: number = Date.now()): string {
  const when = dueWords(check.due, now);
  const newSituation = check.purpose === "transfer" ? ", in a new situation" : "";
  switch (check.state) {
    case "being_written":
      return when
        ? `A cold check is being written. It comes ${when}; answer it on your own${newSituation}.`
        : "A cold check is being written. Its day is set once it’s ready.";
    case "answered":
      return "You answered the cold check.";
    case "missing":
      return `No cold check this time: ${MISSING_WORDS[check.reason ?? ""] ?? "it couldn’t be set"}.`;
    case "exposed":
      return `No cold check this time: ${EXPOSED_WORDS[check.reason ?? ""] ?? "the topic came up again before it, so it couldn’t test your memory"}.`;
    default:
      return when
        ? `A cold check comes ${when}. Answer it on your own${newSituation}.`
        : `A cold check is set. Answer it on your own${newSituation}.`;
  }
}

/** What a later check is for, said before its sentence when several are listed: a lesson sets one per step it
 *  landed and one in a new situation, and their sentences side by side read as contradicting each other. */
export function delayedCheckLabel(check: Pick<LessonDelayedCheckDto, "purpose" | "step">): string | null {
  if (check.step?.at) {
    const words = check.step.statement?.trim();
    return words ? `Step ${check.step.at}, “${words}”` : `Step ${check.step.at}`;
  }
  return check.purpose === "transfer" ? "In a new situation" : null;
}

/** Each later check's line: its sentence, labelled with what it is for when there is more than one. */
export function delayedCheckLines(checks: ReadonlyArray<Pick<LessonDelayedCheckDto, "purpose" | "due" | "state" | "reason" | "step">>,
                                  now: number = Date.now()): string[] {
  return checks.map((check) => {
    const words = delayedCheckWords(check, now);
    const label = checks.length > 1 ? delayedCheckLabel(check) : null;
    return label ? `${label}: ${words}` : words;
  });
}

/** The teacher's passage markers ("[S3]", with the space before them): they let the citation guard check its quotes,
 *  but name nothing the learner can open. */
const PASSAGE_MARKERS = /\s*\[S\d+\](?:\s*\[S\d+\])*/g;

/** Choices as shown: without the passage markers, except where dropping them would make two choices read alike. The
 *  choice's own text, markers included, stays its value: it is what is submitted, saved and graded. */
export function choiceLabels(choices: readonly string[]): string[] {
  const bare = choices.map((choice) => choice.replace(PASSAGE_MARKERS, "").trim());
  return bare.map((label, index) => (bare.filter((other) => other === label).length > 1 ? choices[index] : label));
}

/** Beside a lesson's reply box: how to send from the keyboard. */
export const REPLY_KEYS = "↵ sends · shift+↵ new line";

/** A lesson opened with lessons switched off: it can be read and closed, nothing more. */
export const READ_ONLY_LINE = "Lessons are switched off: you can read this lesson or close it.";

/** The close card's line when its lesson set no later cold check. */
export const NO_LATER_CHECK = "No later cold check could be set this time.";

/** A lesson whose last step still waits for the teacher: it is continued only when the learner asks, never by opening
 *  it (that step's first request may have been sent, and paid for, before LearnLoop closed or lost contact). */
export const CONTINUE_COPY = Object.freeze({
  line: "The teacher hasn’t answered your last step yet.",
  afterRefusedQuestion: "The question couldn’t be prepared. Continue, and the teacher goes on without it.",
  note: "Continue asks the teacher now. If LearnLoop closed or lost contact while the teacher was writing, that answer "
    + "may already have been paid for, so continuing can be paid for a second time.",
});

/** Unsent words, by where they stand in the lesson's outbox (lessonRecovery.ts, LS3). They are kept until the lesson
 *  holds them or the learner discards them; nothing sends them by itself. */
export const UNSENT_COPY = Object.freeze({
  checking: { line: "This may not have been sent.", note: "Checking whether it reached the lesson…" },
  pending: {
    line: "This didn’t reach the lesson.",
    note: "Nothing of it was recorded. Send it again? It is sent once, however often LearnLoop was interrupted.",
  },
  stale_revision: {
    line: "The teacher said something new.",
    note: "Read it, then send your message again.",
  },
  lesson_closed: {
    line: "This lesson closed before these words reached it.",
    note: "They weren’t sent. Copy them if you want them.",
  },
  probe_open: {
    line: "This wasn’t sent: a quick question comes first.",
    note: "Answer the quick question first, then send this again.",
  },
  returned: {
    line: "This wasn’t sent.",
    note: "Read the lesson as it is now, then send it again.",
  },
  not_sent: {
    line: "This wasn’t sent: the lesson was busy.",
    note: "The teacher was writing in another lesson or another LearnLoop window, so nothing reached this lesson. "
      + "Send it again when that’s done, or discard it.",
  },
  not_sent_unsettled: {
    line: "This wasn’t sent: one of your files was being saved.",
    note: "Nothing reached this lesson. Send it again in a moment, or discard it.",
  },
  not_sent_unavailable: {
    line: "This wasn’t sent.",
    note: "Lessons can’t be changed right now, so nothing reached this lesson. Send it again later, or "
      + "discard it.",
  },
  moved_on: {
    line: "The question has moved on.",
    note: "These words were written for a question that is no longer open, so they can’t be sent. Copy them if you "
      + "want them.",
  },
  blocked: "Nothing else is sent in this lesson until you send these words again or discard them.",
  elsewhere: "Another window of this lesson is sending a step. Nothing else is sent here until it is answered.",
  lessonsOff: "Lessons are switched off, so these words can’t be sent. Copy them or discard them.",
  /** Words the lesson's outbox keeps (pending or returned): they come back after LearnLoop restarts. */
  kept: "Kept until you send or discard them, even if LearnLoop closes.",
  /** Words refused before anything was written (the lesson was busy): kept here only. */
  keptHere: "Kept until you send or discard them, while LearnLoop stays open.",
});

/** The copy for returned words, by why the lesson's outbox refused them (a question that moved on: kept for copying). */
function returnedCopy(disposition: string | null | undefined): { line: string; note: string } {
  if (disposition === "stale_revision") return UNSENT_COPY.stale_revision;
  if (disposition === "lesson_closed") return UNSENT_COPY.lesson_closed;
  if (disposition === "probe_open") return UNSENT_COPY.probe_open;
  if (disposition && disposition.startsWith("stale_")) return UNSENT_COPY.moved_on;
  return UNSENT_COPY.returned;
}

/** An opening whose outcome is unknown: shown again by any later view of the same opening, sent again only on a press,
 *  under the same request id (LS3), so a lesson that did begin is opened, never begun twice. */
export const OPENING_UNSURE_COPY = Object.freeze({
  line: "This lesson may have started.",
  note: "LearnLoop lost contact while starting it. Start it again: if it began, it opens; if not, it starts now, and "
    + "whatever the teacher was already asked may be paid for again.",
});

/** A lesson read (model-free) that failed: read it again; nothing is sent to the teacher. */
export const READ_FAILED_LINE = "Couldn’t read this lesson just now.";

/** A step whose outcome is unknown: the local service timed out or the connection to it broke after the request left
 *  (the desktop host's `outcome: "unknown"`), so the step may have been recorded, and paid for, or not. */
export function outcomeUnknown(error: { code?: string; details?: unknown } | null | undefined): boolean {
  if (!error) return false;
  const details = (error.details ?? {}) as Record<string, unknown>;
  return error.code === "sidecar_timeout" || details.outcome === "unknown";
}

/** The panel's words for unsent words, by where they stand (lessonRecovery.ts). */
function unsentWords(step: UnresolvedStep): { line: string; note: string } {
  if (step.state === "not_sent") {
    if (step.reason === "lessons_unavailable") return UNSENT_COPY.not_sent_unavailable;
    return step.reason === "vault_unsettled" ? UNSENT_COPY.not_sent_unsettled : UNSENT_COPY.not_sent;
  }
  if (step.state === "returned") return returnedCopy(step.disposition);
  return UNSENT_COPY[step.state];
}

/** An answer as the outbox identifies it (LS3): its words, its thinking and its confidence, normalized as the sidecar
 *  records them. Two inputs are the same only when all three are. */
export interface SubmittedAnswer { answer: string; thinking: string | null; tap: number | null }

export function submittedAnswer(fields: { answer?: string | null; thinking?: string | null; tap?: number | null }):
SubmittedAnswer {
  const tap = typeof fields.tap === "number" && fields.tap >= 1 && fields.tap <= 5 ? fields.tap : null;
  return { answer: String(fields.answer ?? "").trim(), thinking: String(fields.thinking ?? "").trim() || null, tap };
}

function sameAnswer(a: SubmittedAnswer, b: SubmittedAnswer): boolean {
  return a.answer === b.answer && a.thinking === b.thinking && a.tap === b.tap;
}

/** Where a saved, ungraded answer's request id is remembered: per vault, lesson, kind and question. */
export function pendingKey(vault: string, lessonId: string, kind: UnresolvedKind, ref: string | null): string {
  return [vault, lessonId, kind, ref ?? ""].join("\u0000");
}

/** Per question, the request a saved, ungraded answer was sent as (exactly: its id, binding, words and the input it
 *  replaces), with the submission it carries: Submit with that same submission sends it again verbatim. */
type PendingIds = Map<string, { request: LessonTurnInput; answer: SubmittedAnswer }>;

/** A pending answer whose own field shows its words back (the question it answers is still open with exactly this
 *  saved, ungraded submission: answer, thinking and confidence): not a panel of its own; Submit sends it again under
 *  its id (LS3, §5.3 "Submit resends the same id"), which is remembered here. */
function savedInField(vault: string, input: LessonPendingInputDto, shown: LessonViewDto | null,
                      pendingIds: PendingIds): boolean {
  if (input.state !== "pending" || !shown || input.lessonId !== shown.lessonId) return false;
  const kept = submittedAnswer(input.payload ?? {});
  const check = input.action === "answer_check" && shown.openCheck && shown.openCheck.checkRef === input.ref.checkRef
    && shown.openCheck.submitted && sameAnswer(submittedAnswer(shown.openCheck.submitted), kept)
    ? shown.openCheck.checkRef : null;
  const probe = input.action === "answer_probe" && shown.probe && shown.probe.probeRef === input.ref.probeRef
    && shown.probe.submitted && sameAnswer(submittedAnswer({ ...shown.probe.submitted, thinking: null }),
                                           { ...kept, thinking: null })
    ? shown.probe.probeRef : null;
  const ref = check ?? probe;
  if (!ref) return false;
  pendingIds.set(pendingKey(vault, shown.lessonId, check ? "check" : "probe", ref),
                 { request: inputFromRow(input), answer: check ? kept : { ...kept, thinking: null } });
  return true;
}

/** Where the lesson is shown: the full screen (its own place), or a desk's window or stack tab. */
export type LessonFrame = "screen" | "window";

export interface LessonViewProps {
  entry: LessonEntry;
  /** `kept`: the lesson is still open (Close never stops one), so the host can say where it is now. A window closes
   *  through its own head, so it passes none. */
  onClose?: (kept: boolean) => void;
  /** "Check what I already know first" over the lesson's topics (the existing quick check). */
  onQuickCheck?: (learningObjectIds: string[]) => void;
  /** TE2 landing ruling R2 (spec_teacher_v1 rev 5 §11.5): a typed goal's leftover offers "Look in my library"
   *  first, opening the Library search with its phrase, before "Create it". */
  onLookInLibrary?: (phrase: string) => void;
  /** A hand-off from a diagnostic check: an opening that fails for any reason (the teacher's route down, lessons
   *  switched off, a refusal) goes back to the caller, which opens the tutor instead of leaving this screen's retry. */
  onOpenFailed?: (message: string) => void;
  onError: (message: string) => void;
  /** Default "screen". */
  frame?: LessonFrame;
  /** Each lesson state shown (a window learns its lesson's id from the first: an opening has none before). */
  onView?: (view: LessonViewDto) => void;
  /** A window's "Start a fresh lesson" (ruling R1) opens the new lesson beside this one; without it a window, which
   *  replays this lesson, offers none. */
  onStartFresh?: (learningObjectIds: string[]) => void;
  /** Whether a step is in flight (a window's opening tab offers to let a failed opening go only once it is not). */
  onBusy?: (busy: boolean) => void;
  /** A desk window's way to the lesson screen for a quick question, settled when the screen closes (the owner's
   *  interim until RD7's administration guard: a quick question is never answered in a window). */
  onProbe?: () => Promise<void>;
  /** A window's opening turn goes through its host, which sends it once and shares it with any later view of the same
   *  opening (a window closed and brought back). Without it, the turn is sent here. */
  shareOpening?: (send: () => Promise<LessonViewDto>, again?: boolean) => Promise<LessonViewDto>;
  /** The screen's way back, by the place it was opened over ("← Today"; the close card's "Back to Today"). */
  backTo?: string;
}

export function LessonView({
  entry,
  onClose,
  onQuickCheck,
  onLookInLibrary,
  onOpenFailed,
  onError,
  frame = "screen",
  onView,
  onStartFresh,
  onBusy,
  shareOpening,
  onProbe,
  backTo = "Today",
}: LessonViewProps) {
  const windowed = frame === "window";
  // Every read and step says where the lesson is shown: a window's never serves or answers a quick question.
  const framed = windowed ? { frame: "window" as const } : {};
  // The window's lifecycle (outside the desks: never paused, listeners straight on the window, as before).
  const paused = useWindowPaused();
  const pausedRef = useRef(paused);
  pausedRef.current = paused;
  const whenLive = useWhenLive();
  const hub = useListenerHub();
  const [view, setViewState] = useState<LessonViewDto | null>(null);
  // A recovery read a failed step asks for (the lesson that exists, the step that was saved): made only while the view
  // is mounted and live, so a closed, hidden or folded window reads nothing (a read can serve a ready question).
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);
  const [recover, setRecover] = useState<string | null>(null);
  const readWhenLive = useCallback((lessonId: string) => { if (mounted.current) setRecover(lessonId); }, []);
  const onViewRef = useRef(onView);
  onViewRef.current = onView;
  const viewRef = useRef<LessonViewDto | null>(null);
  const owner = useRef<string>("");
  if (!owner.current) owner.current = `lesson-view-${(viewCount += 1)}`;
  /** A lesson read: the view shows it, and it judges the lesson's unresolved words for every view when it started
   *  after their unknown outcome (the store orders reads and outcomes by ticket). */
  /** A saved, ungraded answer's request id, by its question (LS3): Submit with the same words sends the same id; edited
   *  words are a new input that replaces it. */
  const pendingIds = useRef<PendingIds>(new Map());
  const readLesson = useCallback((lessonId: string) => {
    return api.lessonView({ lessonId, ...framed });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const setView = useCallback((next: LessonViewDto) => {
    // A late answer from before a vault change is never shown (the lesson it names may be another vault's copy).
    if (lessonRecovery.generation() !== openedIn.current) return;
    viewRef.current = next;
    setViewState(next);
    setReadFailed(null);
    onViewRef.current?.(next);
  }, []);
  const [busy, setBusy] = useState(false);
  const onBusyRef = useRef(onBusy);
  onBusyRef.current = onBusy;
  useEffect(() => {
    onBusyRef.current?.(busy);
  }, [busy]);
  // Which wait `busy` is, so the waiting line says the true one (the goal lookup is not the teacher writing).
  const [busyFor, setBusyFor] = useState<"turn" | "goal" | "check">("turn");
  const [unavailable, setUnavailable] = useState<string | null>(null);
  const [reply, setReply] = useState("");
  // What the learner just sent (a reply, a prediction), shown in the thread until the lesson shows it: the box is
  // cleared at Send and a turn takes up to a minute or more, and without this the words vanished meanwhile.
  const [sent, setSent] = useState<string | null>(null);
  // How the last step ended when it returned nothing: "error" lost the step (its words go back in the box),
  // "unavailable" kept it for Try again, "unknown" may or may not have reached the lesson (its words are offered back).
  // "refused": the sidecar refused the step before writing anything (LS2: the lesson lock); its words are kept.
  // "returned": the lesson's outbox refused it (LS3), its words kept there and in the store, never put in the box.
  const lastFailure = useRef<"error" | "unavailable" | "unknown" | "refused" | "returned" | null>(null);
  /** What the outbox said of the last failed step's input (LS3): `pending` means nothing used it. */
  const lastInput = useRef<string | null>(null);
  /** The last failed step's error code. */
  const lastCode = useRef<string | null>(null);
  /** The vault this view was opened in (its generation): an answer arriving after a vault change is not shown. */
  const openedIn = useRef(lessonRecovery.generation());
  // An opening whose outcome is unknown (kept by the desks' host across a window's remount): Start it again, pressed.
  const [openingUnsure, setOpeningUnsure] = useState<LessonTurnInput | null>(null);
  // A lesson read that failed: the lesson to read again (a model-free Retry).
  const [readFailed, setReadFailed] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [thinking, setThinking] = useState("");
  const [tap, setTap] = useState<number | null>(null);
  const [checkOpen, setCheckOpen] = useState(false);
  const [predictionAnswer, setPredictionAnswer] = useState("");
  /** What "Try again" sends after an outage (null: nothing to retry). */
  const [retry, setRetry] = useState<LessonTurnInput | null>(null);
  /** TE2-log: the screen's activity intervals (null while the view doesn't ask for them). */
  const activity = useRef<LessonActivityTracker | null>(null);
  /** TE2: the quick question's answer, and the typed goal before the lesson opens. */
  const [probeAnswer, setProbeAnswer] = useState("");
  const [probeTap, setProbeTap] = useState<number | null>(null);
  const [goalText, setGoalText] = useState("");
  const [goal, setGoal] = useState<LessonGoalDto | null>(null);
  /** LS1b: the typed goal's resolution job being polled (its removal), so a new Find or leaving the screen stops it. */
  const goalPoll = useRef<(() => void) | null>(null);
  /** Which Find is current: leaving the screen or a new Find makes an earlier one's late answer register nothing. */
  const goalRequest = useRef(0);
  useEffect(() => () => { goalRequest.current += 1; goalPoll.current?.(); goalPoll.current = null; }, []);
  const [addTopics, setAddTopics] = useState<Record<string, boolean>>({});
  const [subjectId, setSubjectId] = useState<string>("");
  /** The screen's outline list under the strip (narrow windows), and its "How this lesson was made". */
  const [outlineOpen, setOutlineOpen] = useState(false);
  const [detailsOpen, setDetailsOpen] = useState(false);

  const run = useCallback(async (input: LessonTurnInput, options: { onUnknown?: () => void; again?: boolean;
                                                                   onRefused?: (reason: NotSentReason) => void;
                                                                   onReturned?: (disposition: string) => void } = {}) => {
    const { onUnknown, again = false, onRefused, onReturned } = options;
    // LS3: every input carries its request id, minted once before it is sent; a resend of the same input reuses it.
    const sending: LessonTurnInput = input.requestId ? input : { ...input, requestId: newRequestId() };
    const vault = lessonRecovery.vault();
    setBusy(true);
    // An answer to a check or a probe is graded before the teacher writes: the wait says which.
    setBusyFor(input.action === "answer_check" || input.action === "answer_probe" ? "check" : "turn");
    setUnavailable(null);
    setRetry(null);
    lastFailure.current = null;
    lastInput.current = null;
    lastCode.current = null;
    if (input.action === "open") setOpeningUnsure(null);
    // TE2-log: the intervals so far reach the sidecar before the step (a close's receipt counts them).
    activity.current?.flush();
    try {
      const next = input.action === "open" && shareOpening ? await shareOpening(() => api.lessonTurn({ ...sending, ...framed }), again) : await api.lessonTurn({ ...sending, ...framed });
      // Words whose own id the lesson now holds are done with, in every view (LS3: exact, by id).
      const held = next.input && next.input.state && ["journaled", "done", "settled"].includes(next.input.state);
      if (held && next.input) lessonRecovery.drop(next.lessonId, next.input.requestId, vault);
      if (lessonRecovery.generation() !== openedIn.current) return null;
      setView(next);
      return next;
    } catch (error) {
      // After a vault change the words are still filed under their own vault by the callbacks below (each step carries
      // it); only this view's own state is no longer shown.
      const err = getCommandError(error);
      const code = err?.code ?? "";
      const message = err?.message ?? String(error);
      const failed = (err?.details ?? {}) as Record<string, unknown>;
      lastInput.current = typeof failed.input === "string" ? failed.input : null;
      lastCode.current = code;
      const existing = failed.lesson_id;
      if (code === "lesson_exists" && typeof existing === "string" && existing) {
        // TE1b: a suggested lesson already opened (a second Start): show it, never another.
        readWhenLive(existing);
        return null;
      }
      if (input.action === "open" && onOpenFailed) {
        onOpenFailed(message);
        return null;
      }
      if (outcomeUnknown(err)) {
        // The step may have been recorded (and paid for) or not: nothing is sent again by itself. The lesson as it
        // stands is read, so a step that did reach it shows (and one still waiting for the teacher offers Continue).
        lastFailure.current = "unknown";
        // The same id again, on the press: the outbox opens a lesson that began, and starts one that did not (LS3).
        if (input.action === "open") setOpeningUnsure(sending);
        else if (onUnknown) onUnknown();
        else onError(message);
        if (input.action !== "open" && input.lessonId) readWhenLive(input.lessonId);
        return null;
      }
      if ((code === "lesson_busy" || code === "lessons_unavailable" || code === "vault_unsettled") && onRefused
          && failed.input == null) {
        // LS2: refused before anything was written (another step holds the lesson lock, or it can't be opened): the
        // words are known not sent and kept in the shared store, never dropped and never put over a newer draft.
        // An item file caught mid-save refuses the same way, before the input is written. Only an input the outbox
        // has never held is "not sent": a retry of one it holds pending stays pending (its Discard lets the outbox
        // row go), so it takes the general path below.
        lastFailure.current = "refused";
        onRefused(code);
        return null;
      }
      if (failed.input === "returned" && onReturned) {
        // LS3: the lesson's outbox refused the input (newer output, a question that moved on, a closed lesson…); its
        // words are kept there and offered back, never put over a newer draft and never sent by themselves.
        lastFailure.current = "returned";
        onReturned(typeof failed.disposition === "string" ? failed.disposition : code);
        // The lesson as it is now (the newer output the words were refused for, §5.2), read without a model.
        if (input.lessonId) readWhenLive(input.lessonId);
        return null;
      }
      // LS4: a paid answer that arrived but couldn't be saved (`result_unsaved`) is shown as an outage is, with its own
      // words: its step's words are already in the lesson (or saved with its question), never put back in the box, and
      // Try again does what the sidecar says (`resume`, or the same input again), never by itself.
      // A writer-fence refusal of a step whose words the lesson already holds (`input` journaled, done or settled,
      // from the outbox) is reconciled the same way, with words that say so; one whose input never journaled keeps the
      // generic path below (its words go back, sendable).
      const upgradedAfterJournal = code === "vault_upgraded_while_open"
        && typeof failed.input === "string" && ["journaled", "done", "settled"].includes(failed.input);
      if (code === "plan_unavailable" || code === "teacher_unavailable" || code === "provider_unavailable"
          || code === "result_unsaved" || upgradedAfterJournal) {
        lastFailure.current = "unavailable";
        setUnavailable(upgradedAfterJournal ? UPGRADED_AFTER_JOURNAL : message);
        const details = (err?.details ?? {}) as Record<string, unknown>;
        const saved = details.lesson_id ?? details.lessonId;
        // Only the sidecar's own word that the lesson was saved makes a resume possible. An opening's
        // `lessonId` is the id a suggestion's Start reserved, which names no lesson until the open
        // succeeds (codex review F2): its retry repeats the (idempotent) open.
        const lessonId = typeof saved === "string" && saved ? saved : input.action === "open" ? undefined : input.lessonId;
        if (lessonId) {
          // The sidecar says what Try again does: `repeat` when nothing of the failed step was recorded (an
          // Add whose topic check failed), so the same step is sent again; otherwise the recorded step is resumed.
          // LS3: a repeat sends the same input under the same id (it was not used); a resume is a new input.
          setRetry(details.retry === "repeat" && input.action !== "open" ? sending : { action: "resume", lessonId });
          readWhenLive(lessonId);
        } else {
          // Nothing was saved (the opening never reached the teacher): repeat it, under the same id.
          setRetry(sending);
        }
      } else {
        lastFailure.current = "error";
        onError(message);
      }
      return null;
    } finally {
      setBusy(false);
    }
  }, [onError, onOpenFailed, shareOpening, readWhenLive]);
  useEffect(() => {
    if (!recover || paused) return;
    const lessonId = recover;
    setRecover(null);
    void readLesson(lessonId).then((next) => { if (mounted.current) setView(next); })
      .catch(() => { if (mounted.current) setReadFailed(lessonId); });
  }, [recover, paused, setView, readLesson]);

  /** Send a step the learner wrote, keeping a reply's or prediction's words on screen while the teacher writes. A step
   *  that failed outright puts them back in their box (unless something new was typed there); one kept for Try again
   *  stays shown. One whose outcome is unknown goes to the app's recovery store (lessonRecovery.ts): offered back
   *  until the lesson shows it recorded or the learner discards it, never put back in the box, never sent by itself. */
  const sendStep = useCallback(async (input: LessonTurnInput, text: string, kind: UnresolvedKind,
                                      restore?: (text: string) => void) => {
    const lessonId = input.lessonId;
    const vault = lessonRecovery.vault();
    // The lesson's one input slot: refused while another view's step is in flight or words are unresolved.
    if (!lessonId || !lessonRecovery.reserve(lessonId, owner.current, false, vault)) {
      restore?.(text);
      return;
    }
    const before = viewRef.current;
    const ref = questionRef(kind, before);
    // LS3: an answer saved under an id that nothing used yet (its grading failed) is sent again under that id only
    // when the whole input is the same (answer, thinking, confidence, lesson); any change is a new input replacing it.
    const key = pendingKey(vault, lessonId, kind, ref);
    const answered = submittedAnswer(kind === "probe" ? { ...input, thinking: null } : input);
    const prior = kind === "check" || kind === "probe" ? pendingIds.current.get(key) : undefined;
    const same = prior !== undefined && sameAnswer(prior.answer, answered);
    // The same submission again is the same request, verbatim (its `replaces` included); any change is a new request
    // replacing it.
    const sending: LessonTurnInput = prior && same ? { ...prior.request }
      : { ...input, requestId: newRequestId(), ...(prior ? { replaces: prior.request.requestId } : {}) };
    const shown = kind === "reply" || kind === "prediction";
    if (shown) setSent(text);
    try {
      const step = { vault, lessonId, input: sending, text, kind, ref };
      const next = await run(sending, { onUnknown: () => lessonRecovery.unresolved(step),
                                        onRefused: (reason) => lessonRecovery.notSent(step, reason),
                                        onReturned: (disposition) => lessonRecovery.returned(step, disposition) });
      if (next) pendingIds.current.delete(key);
      else if (lastInput.current === "pending" && (kind === "check" || kind === "probe")) {
        pendingIds.current.set(key, { request: sending, answer: answered });
      }
      if (!next && lastCode.current === "replacement_refused") {
        // The input it replaced can no longer be replaced (another window used it, say): forget it, keep the fields,
        // and read the lesson as it is now; the next Submit is a new input of its own, sent only on the press.
        pendingIds.current.delete(key);
        readWhenLive(lessonId);
      }
      if (shown && (next || lastFailure.current === "error" || lastFailure.current === "unknown"
                    || lastFailure.current === "refused" || lastFailure.current === "returned")) setSent(null);
      if (!next && lastFailure.current === "error") restore?.(text);
    } finally {
      lessonRecovery.release(lessonId, owner.current, vault);
    }
  }, [run]);

  useEffect(() => {
    let cancelled = false;
    const start = () => {
    if (entry.kind === "typed") {
      // TE2: nothing opens until the learner says what they want to learn.
    } else if (entry.kind === "resume") {
      // Opening a lesson only reads it. A step still waiting for the teacher is continued only by the learner's own
      // Continue (below), with its words: that step's first request may already have been sent and paid for.
      void readLesson(entry.lessonId).then((next) => {
        if (cancelled) return;
        setView(next);
      }).catch((error: unknown) => {
        if (cancelled) return;
        setReadFailed(entry.lessonId);
        onError(getCommandError(error)?.message ?? String(error));
      });
    } else if (entry.kind === "reopen") {
      void run(entry.input);
    } else {
      void run({ action: "open", entry: entry.entry, learningObjectIds: entry.learningObjectIds ?? [],
                 ...(entry.selection ? { selection: entry.selection } : {}),
                 ...(entry.suggestion ? { origin: "router_suggestion" as const,
                                          suggestionDecisionId: entry.suggestion.decisionId,
                                          lessonId: entry.suggestion.lessonId } : {}),
                 ...(entry.preferenceId && !entry.suggestion ? { preferenceId: entry.preferenceId } : {}),
                 ...(entry.probeEpisodeId && !entry.suggestion ? { probeEpisodeId: entry.probeEpisodeId } : {}) });
    }
    };
    // A window opened while paused (a stack tab out of view, another desk) opens or reads its lesson only once it is
    // live: a paused window starts no turn. Outside the desks nothing is ever paused, so this starts at once.
    if (pausedRef.current) void whenLive().then(() => { if (!cancelled) start(); });
    else start();
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const lessonId = view?.lessonId;
  const openCheck = view?.openCheck ?? null;
  // The lesson's unresolved words (an unknown outcome), kept outside this view: Back or a closed window keeps them.
  const recoveryKey = lessonId ?? (entry.kind === "resume" ? entry.lessonId : null);
  const unresolved = useSyncExternalStore(lessonRecovery.subscribe, () => lessonRecovery.get(recoveryKey));
  // The lesson's outbox (LS3, model-free): what became of unsent words whose outcome was unknown (asked again at the
  // probe poll's cadence while a step works on them, and after a failed read); and, while the lesson has none here, its
  // words still pending or returned (after LearnLoop restarted they are only there), fetched again after each one is
  // resolved, so a second one is shown next. An answer is filed under the vault its read was made in.
  const [outboxTick, setOutboxTick] = useState(0);
  const unresolvedState = unresolved?.state ?? null;
  const unresolvedId = unresolved?.input.requestId ?? null;
  const shownLesson = view?.lessonId ?? null;
  useEffect(() => {
    const id = recoveryKey;
    if (!id || paused) return;
    const step = lessonRecovery.get(id);
    if (step ? step.state !== "checking" : shownLesson !== id) return;
    const vault = lessonRecovery.vault();
    const asking = step && step.input.requestId ? [step.input.requestId] : [];
    let live = true;
    let timer: number | undefined;
    const again = () => { if (live) timer = window.setTimeout(() => setOutboxTick((tick) => tick + 1), PROBE_POLL_MS); };
    const ticket = lessonRecovery.ticket();
    void Promise.resolve()
      .then(() => api.lessonPendingInputs({ lessonId: id, requestIds: asking }) as Promise<LessonPendingInputsDto | undefined>)
      .then((found) => {
        if (!live) return;
        const inputs = found?.inputs ?? [];
        if (asking.length) {
          lessonRecovery.reconcile(vault, id, found?.known ?? [], ticket,
                                   new Set(inputs.filter((input) => input.running).map((input) => input.requestId)));
          if (lessonRecovery.get(id, vault)?.state === "checking") again();  // a step still works on it
          return;
        }
        lessonRecovery.restore(vault, id, inputs, ticket,
                               (input) => savedInField(vault, input, viewRef.current, pendingIds.current));
      })
      .catch(again);
    return () => { live = false; if (timer !== undefined) window.clearTimeout(timer); };
  }, [recoveryKey, paused, unresolvedState, unresolvedId, shownLesson, outboxTick]);
  // How they stand is the entry's, judged once from a read made after their unknown outcome: every view shows the same.
  const unresolvedNow: UnresolvedState | null = unresolved ? unresolved.state : null;
  const reservedBy = useSyncExternalStore(lessonRecovery.subscribe, () => lessonRecovery.reservedBy(recoveryKey));
  // Another view of this lesson is sending a step: nothing is sent from here until it is answered.
  const sendingElsewhere = Boolean(reservedBy && reservedBy !== owner.current);
  // While a step is in flight anywhere or words are unresolved, the answer boxes send nothing (one slot per lesson).
  const held = Boolean(unresolved) || sendingElsewhere;
  // A finished lesson reopened is its review: it records no new activity. One that closes while shown keeps its
  // tracker, so its last interval still reaches the sidecar.
  const [seenOpen, setSeenOpen] = useState(false);
  useEffect(() => { if (view && !view.closed) setSeenOpen(true); }, [view]);
  const activityLog = Boolean(view?.activityLog) && seenOpen;
  useEffect(() => {
    if (!lessonId || !activityLog) return;
    // A paused window is not in the foreground, whatever the page's focus.
    const inForeground = () => document.visibilityState === "visible" && document.hasFocus() && !pausedRef.current;
    const tracker = createLessonActivity({
      lessonId, foreground: inForeground(),
      send: (batch) => api.lessonActivity(batch),
    });
    activity.current = tracker;
    const onInput = () => tracker.input();
    const onForeground = () => tracker.foreground(inForeground());
    const inputs = ["keydown", "pointerdown", "wheel", "scroll"] as const;
    // Through the window's hub: in the desks only the active window hears input, and N windows never mean N
    // handlers on the page (spec §3.6).
    const removals = [
      ...inputs.map((name) => hub.listen("window", name, onInput, { capture: true, passive: true })),
      hub.listen("document", "visibilitychange", onForeground),
      hub.listen("window", "focus", onForeground),
      hub.listen("window", "blur", onForeground),
    ];
    return () => {
      for (const remove of removals) remove();
      tracker.stop();
      activity.current = null;
    };
  }, [lessonId, activityLog, hub]);
  // A window paused or live again changes whether the lesson is in the foreground.
  useEffect(() => {
    activity.current?.foreground(document.visibilityState === "visible" && document.hasFocus() && !paused);
  }, [paused]);
  useEffect(() => {
    setAnswer("");
    setThinking("");
    setTap(null);
    setCheckOpen(false);
  }, [openCheck?.checkRef]);
  // An answer saved before an interruption comes back in its fields, so Submit grades the same text; a field the
  // learner has typed in is never overwritten.
  const savedCheck = openCheck?.submitted ?? null;
  useEffect(() => {
    if (!savedCheck) return;
    if (savedCheck.answer) setAnswer((typed) => (typed.trim() ? typed : savedCheck.answer ?? ""));
    if (savedCheck.thinking) setThinking((typed) => (typed.trim() ? typed : savedCheck.thinking ?? ""));
    if (typeof savedCheck.tap === "number") setTap((typed) => typed ?? savedCheck.tap ?? null);
  }, [openCheck?.checkRef, savedCheck?.answer, savedCheck?.thinking, savedCheck?.tap]);
  const probe = view?.probe ?? null;
  // The quick questions this screen has seen being prepared, and those whose refusal it has already gone on after.
  const preparingSeen = useRef(new Set<string>());
  const wentOnAfter = useRef(new Set<string>());
  if (probe?.status === "preparing" && probe.probeRef) preparingSeen.current.add(probe.probeRef);
  // In a window a quick question only waits: it is answered on the lesson screen.
  const probeOpen = Boolean(probe && probe.status === "open" && !windowed);
  const probeWaiting = Boolean(probe && (probe.status === "waiting" || (probe.status === "open" && windowed)));
  // LS2: waiting only because the vault's lesson lock was held when this view was read (on the lesson screen itself):
  // read the lesson again until a view with the lock serves the question.
  const probeLockWaiting = Boolean(probe && probe.status === "waiting" && probe.heldBy === "lesson_lock" && !windowed);
  useEffect(() => {
    setProbeAnswer("");
    setProbeTap(null);
  }, [probe?.probeRef]);
  const savedProbe = probe?.submitted ?? null;
  useEffect(() => {
    if (!savedProbe) return;
    if (savedProbe.answer) setProbeAnswer((typed) => (typed.trim() ? typed : savedProbe.answer ?? ""));
    if (typeof savedProbe.tap === "number") setProbeTap((typed) => typed ?? savedProbe.tap ?? null);
  }, [probe?.probeRef, savedProbe?.answer, savedProbe?.tap]);
  useEffect(() => {
    // TE2: check back on a question being prepared (no model call: lesson.view), until it is ready.
    // A paused window polls nothing; live again, it checks back on the same question.
    // LS2: likewise a question held back only because the lesson lock was held when the lesson was read.
    if (!lessonId || !probe || (probe.status !== "preparing" && !probeLockWaiting) || busy || paused) return;
    const timer = window.setTimeout(() => {
      void readLesson(lessonId).then(setView).catch(() => undefined);
    }, PROBE_POLL_MS);
    return () => window.clearTimeout(timer);
  }, [lessonId, view, probe, probeLockWaiting, busy, paused]);

  const findGoal = useCallback(async () => {
    const text = goalText.trim();
    if (!text) return;
    goalPoll.current?.();
    goalPoll.current = null;
    setBusy(true);
    setBusyFor("goal");
    // LS1b: the resolution runs as a job off the sidecar's loop (the rest of the app answers meanwhile); this screen
    // reads it back through the one poller. The id is minted here, once per Find, so a repeat never resolves twice.
    const requestId = newGoalRequestId();
    goalRequest.current += 1;
    const generation = goalRequest.current;
    const settle = (job: LessonGoalJobDto): boolean => {
      if (generation !== goalRequest.current) return true;  // left or superseded: nothing of it is shown
      if (!job.done) return false;
      if (job.status === "done" && job.result) {
        const found = job.result;
        setGoal(found);
        setAddTopics({});
        setSubjectId(found.subjectId ?? found.subjects[0]?.subjectId ?? "");
      } else {
        onError(job.error?.message ?? GOAL_STOPPED);
      }
      setBusy(false);
      return true;
    };
    try {
      const first = await api.lessonGoal({ text, requestId });
      if (generation !== goalRequest.current) return;  // the screen was left (or Find pressed again) meanwhile
      if (settle(first)) return;
      goalPoll.current = poller.register<LessonGoalJobDto>({
        key: `lesson-goal:${requestId}`,
        request: () => api.lessonGoalJob({ requestId }),
        onResult: (job) => {
          const done = settle(job);
          if (done) goalPoll.current = null;
          return { done };
        },
        onError: (error) => {
          // A lost poll is asked again (the poller backs off); a job the sidecar no longer knows (it restarted, or
          // another vault is open) ends the wait with its words.
          const err = getCommandError(error);
          if (err?.code !== "job_not_found") return;
          goalPoll.current?.();
          goalPoll.current = null;
          onError(err.message);
          setBusy(false);
        },
      });
    } catch (error) {
      if (generation !== goalRequest.current) return;
      onError(getCommandError(error)?.message ?? String(error));
      setBusy(false);
    }
  }, [goalText, onError]);

  const startTyped = useCallback(async () => {
    const text = goalText.trim();
    if (!text) return;
    const accepted = Object.entries(addTopics).filter(([, yes]) => yes).map(([phrase]) => phrase);
    await run({ action: "open", entry: "typed_goal", goalText: text, addTopics: accepted,
                ...(accepted.length && subjectId ? { subjectId } : {}) });
  }, [goalText, addTopics, subjectId, run]);

  const submitProbe = useCallback(async () => {
    if (!lessonId || !probe || !probeAnswer.trim()) return;
    await sendStep({ action: "answer_probe", lessonId, probeRef: probe.probeRef, answer: probeAnswer.trim(),
                     ...(probeTap !== null ? { tap: probeTap } : {}) }, probeAnswer.trim(), "probe");
  }, [lessonId, probe, probeAnswer, probeTap, sendStep]);

  const teachAnyway = useCallback(async () => {
    if (!lessonId) return;
    // LS3: it names the question being prepared, so it never retires another.
    await run({ action: "teach_anyway", lessonId, ...(probe?.probeRef ? { probeRef: probe.probeRef } : {}) });
  }, [lessonId, probe, run]);

  const send = useCallback(async () => {
    if (!lessonId || !reply.trim()) return;
    const text = reply.trim();
    setReply("");
    // LS3: based on the lesson as this view last showed it; newer output returns the words to be read first.
    const revision = viewRef.current?.revision;
    await sendStep({ action: "reply", lessonId, text, ...(typeof revision === "number" ? { basedOnSeq: revision } : {}) },
                   text, "reply", (lost) => setReply((box) => (box.trim() ? box : lost)));
  }, [lessonId, reply, sendStep]);

  /** Enter sends the reply and Shift+Enter starts a new line, as the tutor's and the companion's boxes do; Send's own
   *  rule (nothing while a step runs, while the lesson is held, or with no words) applies, and then Enter types a
   *  new line as before. A key that finishes a composed character never sends. */
  const replyKey = (event: ReactKeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    if (busy || held || !reply.trim()) return;
    event.preventDefault();
    void send();
  };

  const submitCheck = useCallback(async () => {
    if (!lessonId || !openCheck || !answer.trim()) return;
    await sendStep({ action: "answer_check", lessonId, checkRef: openCheck.checkRef, answer: answer.trim(),
                     ...(tap !== null ? { tap } : {}), ...(thinking.trim() ? { thinking: thinking.trim() } : {}) },
                   answer.trim(), "check");
  }, [lessonId, openCheck, answer, tap, thinking, sendStep]);

  const submitPrediction = useCallback(async () => {
    if (!lessonId || !predictionAnswer.trim()) return;
    const value = predictionAnswer.trim();
    setPredictionAnswer("");
    // LS3: it names the prediction it answers, so it never attaches to another opened since.
    const predictionRef = viewRef.current?.openPrediction?.predictionRef;
    await sendStep({ action: "answer_prediction", lessonId, answer: value, ...(predictionRef ? { predictionRef } : {}) },
                   value, "prediction", (lost) => setPredictionAnswer((box) => (box.trim() ? box : lost)));
  }, [lessonId, predictionAnswer, sendStep]);

  const stop = useCallback(async () => {
    if (!lessonId) return;
    await run({ action: "stop", lessonId });
  }, [lessonId, run]);
  /** The learner's Continue on a step still waiting for the teacher (never sent by opening the lesson). */
  const continueLesson = useCallback(async () => {
    const id = lessonId ?? recoveryKey;
    const vault = lessonRecovery.vault();
    if (!id || !lessonRecovery.reserve(id, owner.current, false, vault)) return;
    try {
      await run({ action: "resume", lessonId: id });
    } finally {
      lessonRecovery.release(id, owner.current, vault);
    }
  }, [lessonId, recoveryKey, run]);
  /** Send again, on the press (LS3, §5.5): pending or not-sent words under their own id; returned words as a new input,
   *  bound to the lesson as it is now, that replaces them (their old words are let go once these are recorded).
   *  Confirmed only by the outbox: an answered failure or another unknown outcome keeps the words and the panel. */
  const sendAgain = useCallback(async () => {
    if (!unresolved || !resendable(unresolved)
        || !lessonRecovery.reserve(unresolved.lessonId, owner.current, true, unresolved.vault)) return;
    const step = unresolved;
    try {
      const revision = viewRef.current?.revision;
      const input: LessonTurnInput = step.state !== "returned" ? step.input : {
        ...step.input, requestId: newRequestId(), replaces: step.input.requestId,
        ...(typeof revision === "number" ? { basedOnSeq: revision } : {}),
      };
      const again = { vault: step.vault, lessonId: step.lessonId, input, text: step.text, kind: step.kind, ref: step.ref };
      const next = await run(input, { onUnknown: () => lessonRecovery.unresolved(again),
                                      onRefused: (reason) => lessonRecovery.notSent(again, reason),
                                      onReturned: (disposition) => lessonRecovery.returned(again, disposition) });
      if (next) lessonRecovery.drop(step.lessonId, undefined, step.vault);
    } finally {
      lessonRecovery.release(step.lessonId, owner.current, step.vault);
    }
  }, [unresolved, run]);
  /** Discard (LS3, §5.4): the outbox lets the words go (a pending input is never sent after); refused before anything
   *  was written, they were only ever here. Kept, and said, if the outbox could not be reached. */
  const discard = useCallback(async () => {
    const step = unresolved;
    if (!step) return;
    if (step.state === "not_sent" || !step.input.requestId) {
      lessonRecovery.drop(step.lessonId, step.input.requestId, step.vault);
      return;
    }
    try {
      await api.lessonInputRelease({ requestId: step.input.requestId });
      lessonRecovery.drop(step.lessonId, step.input.requestId, step.vault);
    } catch (error) {
      onError(getCommandError(error)?.message ?? String(error));
    }
  }, [unresolved, onError]);
  // With lessons switched off a lesson is only read, and closed with the lesson's own close (no teacher call, its
  // delayed checks committed), as Today's "Close it" does: stop asks the teacher for a recap and is refused then.
  const readOnly = entry.kind === "resume" && entry.readOnly === true;
  const closeIt = useCallback(async () => {
    if (!lessonId) return;
    await run({ action: "close", lessonId });
  }, [lessonId, run]);
  const endButton = (className?: string) => readOnly
    ? <button type="button" className={className} data-testid="lesson-close-it" onClick={() => void closeIt()} disabled={busy}>Close the lesson</button>
    : <button type="button" className={className} onClick={() => void stop()} disabled={busy}>Stop the lesson</button>;
  const readOnlyLine = readOnly && view && !view.closed ? (
    <div role="status" data-testid="lesson-read-only" style={{ color: COLOR.textDim, margin: "10px 0" }}>{READ_ONLY_LINE}</div>
  ) : null;

  /** Ruling R1: a lesson ended by a protection change restarts as a fresh lesson with a fresh brief. */
  const startFresh = useCallback(async () => {
    const learningObjectIds = view?.learningObjectIds ?? [];
    if (!learningObjectIds.length) return;
    await run({ action: "open", entry: "learning_object", learningObjectIds });
  }, [view, run]);

  const feed = useMemo(() => view?.feed ?? [], [view]);
  // The lesson (a turn's reply, or the saved lesson read after an outage) shows the sent words itself now.
  useEffect(() => {
    if (sent !== null && feed.some((item) => item.kind === "learner" && item.text === sent)) setSent(null);
  }, [feed, sent]);
  const title = entry.kind === "open" ? entry.title : undefined;
  const heading = view?.goal ?? title ?? null;

  // TE2's typed start: nothing opens until the learner says what they want to learn.
  const goalStart = entry.kind === "typed" && !view ? (
    <section data-testid="lesson-goal-start">
      <label htmlFor="lesson-goal-text" style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>
        What do you want to learn?
      </label>
      <textarea id="lesson-goal-text" aria-label="What do you want to learn?" value={goalText}
                placeholder="e.g. how do I diagonalize a matrix, and when can't I"
                onChange={(e) => { setGoalText(e.target.value); setGoal(null); }}
                style={{ width: "100%", minHeight: 60 }} />
      <div style={{ marginTop: 6 }}>
        <button type="button" data-testid="lesson-goal-find" disabled={busy || !goalText.trim()}
                className={windowed ? undefined : "plain-action"} onClick={() => void findGoal()}>
          Find it in my books
        </button>
      </div>
      {goal && (goal.status === "unavailable" || goal.status === "no_inputs") ? (
        <div role="status" style={{ color: COLOR.textDim, marginTop: 8 }}>{goal.message}</div>
      ) : null}
      {goal && goal.topics.length ? (
        <div data-testid="lesson-goal-topics" style={{ marginTop: 10 }}>
          <Faint>This lesson covers</Faint>
          <ul>{goal.topics.map((topic) => <li key={topic.learningObjectId}>{topic.title}</li>)}</ul>
        </div>
      ) : null}
      {goal ? goal.unmatched.map((left) => (
        <div key={left.phrase} data-testid="lesson-goal-unmatched" style={{ marginTop: 8 }}>
          Not in your books yet: “{left.phrase}”. Add it as a topic?{" "}
          {onLookInLibrary ? (
            <>
              <button type="button" data-testid="lesson-goal-look-in-library"
                      onClick={() => onLookInLibrary(left.phrase)}>Look in my library</button>{" "}
            </>
          ) : null}
          <button type="button" aria-pressed={addTopics[left.phrase] === true}
                  onClick={() => setAddTopics((prev) => ({ ...prev, [left.phrase]: true }))}>Create it</button>{" "}
          <button type="button" aria-pressed={addTopics[left.phrase] === false}
                  onClick={() => setAddTopics((prev) => ({ ...prev, [left.phrase]: false }))}>No</button>
          {addTopics[left.phrase] ? (
            <Faint style={{ display: "block" }}>
              It will be taught from LearnLoop&apos;s model, not from your books.
            </Faint>
          ) : null}
        </div>
      )) : null}
      {goal && Object.values(addTopics).some(Boolean) && !goal.subjectId && goal.subjects.length > 1 ? (
        <label style={{ display: "block", marginTop: 8 }}>
          <Faint>Which subject is it part of?</Faint>{" "}
          <select aria-label="Subject" value={subjectId} onChange={(e) => setSubjectId(e.target.value)}>
            {goal.subjects.map((s) => <option key={s.subjectId} value={s.subjectId}>{s.title}</option>)}
          </select>
        </label>
      ) : null}
      {goal && (goal.topics.length || Object.values(addTopics).some(Boolean)) ? (
        <div style={{ marginTop: 10 }}>
          <button type="button" data-testid="lesson-goal-start-button" disabled={busy}
                  className={windowed ? undefined : "plain-action primary"} onClick={() => void startTyped()}>
            Start the lesson
          </button>
        </div>
      ) : null}
    </section>
  ) : null;

  // Ruling R1's restart: a lesson ended by a protection change starts again as a fresh lesson with a fresh brief.
  const startFreshAction = view && view.closed && view.closeReason === "protection_changed" && view.learningObjectIds?.length
    && (!windowed || onStartFresh) ? (
    <div style={{ marginTop: 10 }}>
      <button type="button" data-testid="lesson-start-fresh" disabled={busy} className={windowed ? undefined : "plain-action"}
              onClick={() => (windowed && onStartFresh ? onStartFresh(view.learningObjectIds ?? []) : void startFresh())}>
        Start a fresh lesson
      </button>
    </div>
  ) : null;

  // TE2's quick question: being prepared, waiting (a window asks it on the screen), or open on the screen, on your own.
  const probeSections = (
    <>
      {view && !view.closed && probe && probe.status === "preparing" ? (
        <section data-testid="lesson-probe-preparing" role="status" style={{ margin: "10px 0" }}>
          <Faint>{probe.label}</Faint>
          {probe.teachAnyway ? (
            <div style={{ marginTop: 6 }}>
              <button type="button" data-testid="lesson-teach-anyway" disabled={busy} className={windowed ? undefined : "plain-action"}
                      onClick={() => void teachAnyway()}>
                Teach it anyway
              </button>
            </div>
          ) : null}
        </section>
      ) : null}
      {view && !view.closed && probe && probeWaiting ? (
        <section data-testid="lesson-probe-waiting" role="status" style={{ margin: "10px 0" }}>
          <Faint>{probeLockWaiting ? PROBE_LOCK_WAITING : "A quick question is waiting · it is asked on the lesson screen, on your own."}</Faint>
          {onProbe && lessonId && !probeLockWaiting ? (
            <div style={{ marginTop: 6 }}>
              <button type="button" data-testid="lesson-probe-screen" disabled={busy}
                      onClick={() => void onProbe().then(() => readWhenLive(lessonId))}>
                Answer it on the lesson screen
              </button>
            </div>
          ) : null}
        </section>
      ) : null}
      {view && !view.closed && probe && probeOpen ? (
        <section data-testid="lesson-probe" className={windowed ? undefined : "ls-check"}
                 style={windowed ? { margin: "10px 0", padding: 10, border: `1px solid ${COLOR.border}` } : undefined}>
          {windowed ? <Faint>{probe.label}</Faint> : <div className="ls-check-head">{probe.label}</div>}
          <Prose windowed={windowed} value={probe.question ?? ""} />
          <Faint style={{ display: "block", marginTop: 4 }}>On your own: no notes or help for this one.</Faint>
          <textarea aria-label="Your answer to the question" value={probeAnswer}
                    onChange={(e) => setProbeAnswer(e.target.value)} style={{ width: "100%", minHeight: 70, marginTop: 6 }} />
          {/* Submit stays where it is: the confidence row, which appears once the answer has words, comes after it. */}
          <button type="button" data-testid="lesson-probe-submit" disabled={busy || held || !probeAnswer.trim()}
                  className={windowed ? undefined : "plain-action primary"}
                  onClick={() => void submitProbe()} style={{ marginTop: 8 }}>
            Submit answer
          </button>
          {probeAnswer.trim() ? (
            <div data-testid="lesson-probe-tap" className={windowed ? undefined : "ls-taps"}
                 style={windowed ? { display: "flex", gap: 6, alignItems: "center", marginTop: 6 } : undefined}>
              <Faint>How sure are you?</Faint>
              {TAP_LABELS.map((label, index) => (
                <button key={label} type="button" aria-pressed={probeTap === index + 1}
                        onClick={() => setProbeTap(index + 1)}>{label}</button>
              ))}
            </div>
          ) : null}
        </section>
      ) : null}
    </>
  );

  // The wait: what is happening in plain words (a lesson turn took 11 to 83 s in the walks; finding a typed goal in the
  // books is a lookup, not the teacher).
  const waitLine = busy ? (
    busyFor === "goal"
      ? <Waiting testId="lesson-wait" line={WAITING_COPY.lookingInBooks} />
      : busyFor === "check"
        ? <Waiting testId="lesson-wait" line="Checking your answer…" later={WAITING_COPY.teacherWritingLater} />
        : <Waiting testId="lesson-wait" line={WAITING_COPY.teacherWriting} later={WAITING_COPY.teacherWritingLater} />
  ) : null;

  // A step still waiting for the teacher (a reply saved before LearnLoop closed, or one whose outcome was unknown) is
  // continued only by this Continue, with its honest words, never by opening the lesson. Not while Try again stands
  // for it after an outage, not while a step runs, never with lessons switched off, and not beside unresolved words
  // (their own panel offers Continue when the lesson recorded them).
  const retryStands = Boolean(unavailable && retry);
  const continuing = Boolean(view && !view.closed && !readOnly && view.awaitingTeacher && !retryStands && !busy && !unresolved
    && !sendingElsewhere);
  // One exception to "only by Continue": a quick question this screen watched being prepared that could not be
  // prepared. The learner was told the lesson goes on without it and has nothing of their own waiting, so the
  // teacher's next turn is asked for once. "Once" is the lesson's: the request names the refusal and the lesson
  // claims it under its lock before calling the teacher, so another view, or this one after a failed try, sends
  // nothing that does work; a claimed continuation (`claimed`) is not even asked for. A lesson opened later with such
  // a refusal waits for Continue.
  const refused = view?.goesOnAfterRefusedQuestion ?? null;
  const refusedRef = refused?.probeRef ?? null;
  const refusalTurn = refused?.turn ?? null;
  const goesOnByItself = Boolean(continuing && refused && !refused.claimed && refusedRef
    && preparingSeen.current.has(refusedRef) && refusalTurn && !wentOnAfter.current.has(refusalTurn));
  useEffect(() => {
    if (!goesOnByItself || !refusalTurn || !lessonId) return;
    wentOnAfter.current.add(refusalTurn);
    const vault = lessonRecovery.vault();
    if (!lessonRecovery.reserve(lessonId, owner.current, false, vault)) return;
    void run({ action: "resume", lessonId, afterRefusal: refusalTurn, requestId: `auto_continue_${refusalTurn}` })
      .finally(() => lessonRecovery.release(lessonId, owner.current, vault));
  }, [goesOnByItself, refusalTurn, lessonId, run]);
  const continueBlock = (primary: boolean) => continuing && !goesOnByItself ? (
    <section role="status" data-testid="lesson-continue-waiting" style={{ margin: "10px 0" }}>
      <div>{refusedRef ? CONTINUE_COPY.afterRefusedQuestion : CONTINUE_COPY.line}</div>
      <Faint style={{ display: "block", marginTop: 4 }}>{CONTINUE_COPY.note}</Faint>
      <div style={{ marginTop: 8 }}>
        <button type="button" data-testid="lesson-continue" disabled={busy}
                className={windowed ? undefined : primary ? "plain-action primary" : "plain-action"}
                onClick={() => void continueLesson()}>
          Continue
        </button>
      </div>
    </section>
  ) : null;
  const buttonClass = (primary: boolean) => (windowed ? undefined : primary ? "plain-action primary" : "plain-action");
  // Unresolved words, by where they stand: being checked, recorded and waiting (Continue), unconfirmed (Send again),
  // or written for a question that has moved on (kept for copying). Shown with or without a lesson read.
  // Words known not sent say why: the lesson was busy, or lessons can't be changed now (LS2).
  const unsentCopy = unresolved && unresolvedNow ? unsentWords(unresolved) : null;
  const unresolvedBlock = (primary: boolean) => unresolved && unresolvedNow && unsentCopy ? (
    <section role="status" data-testid="lesson-unsent" data-state={unresolvedNow} style={{ margin: "10px 0" }}>
      <div style={{ fontWeight: 600 }}>{unsentCopy.line}</div>
      <div data-testid="lesson-unsent-text" className={windowed ? undefined : "ls-you"}
           style={windowed ? { margin: "6px 0", padding: "8px 12px", border: `1px solid ${COLOR.border}`, userSelect: "text" }
             : { userSelect: "text" }}>
        {unresolved.text}
      </div>
      <Faint style={{ display: "block" }}>{unsentCopy.note}</Faint>
      <div style={{ marginTop: 8, display: "flex", gap: 8 }}>
        {resendable(unresolved) && !readOnly ? (
          <button type="button" data-testid="lesson-send-again" disabled={busy} className={buttonClass(primary)}
                  onClick={() => void sendAgain()}>
            Send again
          </button>
        ) : null}
        <button type="button" data-testid="lesson-discard" disabled={busy} className={buttonClass(false)}
                onClick={() => void discard()}>
          Discard
        </button>
      </div>
      <Faint style={{ display: "block", marginTop: 6 }}>
        {readOnly ? UNSENT_COPY.lessonsOff : UNSENT_COPY.blocked}{" "}
        {unresolvedNow === "not_sent" ? UNSENT_COPY.keptHere : UNSENT_COPY.kept}
      </Faint>
    </section>
  ) : null;
  // A step in flight from another view of this lesson: the same words in every view that waits for it.
  const heldBlock = sendingElsewhere && !unresolved && !readOnly ? (
    <div role="status" data-testid="lesson-held" style={{ color: COLOR.textDim, margin: "10px 0" }}>{UNSENT_COPY.elsewhere}</div>
  ) : null;
  // An opening whose outcome is unknown: started again only on this press (the desks keep it across a remount).
  const openingUnsureBlock = openingUnsure && !busy ? (
    <section role="status" data-testid="lesson-opening-unsure" style={{ margin: "10px 0" }}>
      <div style={{ fontWeight: 600 }}>{OPENING_UNSURE_COPY.line}</div>
      <Faint style={{ display: "block" }}>{OPENING_UNSURE_COPY.note}</Faint>
      <div style={{ marginTop: 8 }}>
        <button type="button" data-testid="lesson-start-again" className={buttonClass(true)}
                onClick={() => void run(openingUnsure, { again: true })}>
          Start it again
        </button>
      </div>
    </section>
  ) : null;
  // A failed lesson read: read it again (model-free), so a waiting step's Continue is never out of reach.
  const readFailedBlock = readFailed && !busy ? (
    <div role="status" data-testid="lesson-read-failed" style={{ color: COLOR.textDim, margin: "10px 0" }}>
      {READ_FAILED_LINE}{" "}
      <button type="button" data-testid="lesson-read-again" className={buttonClass(false)}
              onClick={() => { const again = readFailed; setReadFailed(null); readWhenLive(again); }}>
        Read it again
      </button>
    </div>
  ) : null;

  if (!windowed) {
    // The lesson screen in the app's own look: one primary action at a time (below), Back to <place> once finished.
    const plan = view?.plan ?? [];
    const step = stepOfPlan(plan);
    const current = step ? plan[step.at - 1] : null;
    const closed = Boolean(view?.closed);
    const answering = Boolean(view && !closed && ((openCheck && checkOpen) || probeOpen));
    const predicting = Boolean(view && !closed && view.openPrediction);
    const retrying = Boolean(unavailable && retry);
    // One primary, by what the learner is in the middle of: Try again after an outage, then Submit answer, then Say it,
    // then Continue on a step waiting for the teacher, then Send again on words that may not have been sent, else Send.
    const answerIsPrimary = !retrying && answering && !held;
    const sayIsPrimary = !retrying && !answering && predicting && !held;
    const continueIsPrimary = !retrying && !answering && !predicting && continuing;
    const unresolvedIsPrimary = !retrying && !readOnly && Boolean(unresolved && resendable(unresolved));
    const sendIsPrimary = !answering && !predicting && !retrying && !continuing && !unresolved;
    return (
      <LessonRoot windowed={false}>
        <div className="ls-bar">
          {onClose ? (
            <button type="button" className="ls-link" data-testid="lesson-back"
                    onClick={() => onClose(Boolean(view && !view.closed))}>← {backTo}</button>
          ) : null}
          <span className="ls-title">Lesson{heading ? ` · ${heading}` : ""}</span>
          {step ? <span className="ls-step" data-testid="lesson-step">{stepWords(step)}</span> : null}
          <span style={{ flex: 1 }} />
          {view && !closed && !readOnly && onQuickCheck && view.feed.length <= 2 ? (
            <button type="button" className="ls-quiet" data-testid="lesson-quick-check" disabled={busy}
                    onClick={() => onQuickCheck(view.quickCheck.learningObjectIds)}>
              Check what I already know first
            </button>
          ) : null}
          {view && !closed ? endButton("ls-quiet") : null}
        </div>
        {step && current ? (
          <div className="ls-strip" data-testid="lesson-strip">
            <span>Step {step.at} of {step.of}:</span>
            <span className="ls-current">{current.statement ?? `Lesson step ${step.at}`}</span>
            <button type="button" className="ls-quiet ls-outline-link" aria-expanded={outlineOpen}
                    onClick={() => setOutlineOpen((open) => !open)}>
              outline {outlineOpen ? "▾" : "▸"}
            </button>
          </div>
        ) : null}
        {outlineOpen && plan.length ? <OutlineList plan={plan} className="ls-strip-list" /> : null}
        <div className="ls-grid">
          <div className="ls-main">
            <article className="ls-read">
              {goalStart}
              {feed.map((item, index) => (
                <FeedEntry key={index} item={item} openCheckRef={openCheck?.checkRef ?? null} checkOpen={checkOpen}
                           onOpenCheck={() => setCheckOpen(true)} windowed={false}
                           teacherSpeaks={item.kind === "message" && (index === 0 || feed[index - 1].kind !== "message")} />
              ))}
              {sent !== null ? (
                <div data-testid="lesson-learner-sent" className="ls-you">
                  <div className="ls-voice-head"><span className="ls-mark" aria-hidden="true">›</span>you wrote</div>
                  {sent}
                  <div className="ls-sent">{busy ? "Sending…" : "sent"}</div>
                </div>
              ) : null}
              {startFreshAction}
              {readOnly ? readOnlyLine : probeSections}
              {waitLine}
              {readFailedBlock}
              {openingUnsureBlock}
              {continueBlock(continueIsPrimary)}
              {unresolvedBlock(unresolvedIsPrimary)}
              {heldBlock}
              {unavailable ? (
                <div role="status" data-testid="lesson-unavailable" style={{ color: COLOR.textDim }}>
                  {unavailable}
                  {retry && !readOnly ? (
                    <div style={{ marginTop: 10 }}>
                      <button type="button" className="plain-action primary" data-testid="lesson-retry" disabled={busy}
                              onClick={() => void run(retry, { again: true })}>
                        Try again
                      </button>
                    </div>
                  ) : null}
                </div>
              ) : null}
              {view && !closed && !readOnly && openCheck && checkOpen ? (
                <section data-testid="lesson-check-answer" style={{ marginTop: 6 }}>
                  {openCheck.form === "choices" ? (
                    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                      {openCheck.choices.map((choice, index) => (
                        <label key={index}>
                          <input type="radio" name="lesson-check" checked={answer === choice} onChange={() => setAnswer(choice)} />{" "}
                          {String.fromCharCode(65 + index)}. {choiceLabels(openCheck.choices)[index]}
                        </label>
                      ))}
                    </div>
                  ) : (
                    <textarea aria-label="Your answer" value={answer} onChange={(e) => setAnswer(e.target.value)}
                              style={{ minHeight: 70 }} />
                  )}
                  <textarea aria-label="Your thinking (optional)"
                            placeholder="Your thinking (optional): the teacher can use it; only your answer is graded."
                            value={thinking} onChange={(e) => setThinking(e.target.value)} style={{ minHeight: 40, marginTop: 6 }} />
                  <div className="ls-row">
                    <button type="button" className={answerIsPrimary ? "plain-action primary" : "plain-action"} disabled={busy || held || !answer.trim()}
                            onClick={() => void submitCheck()}>
                      Submit answer
                    </button>
                  </div>
                  {answer.trim() ? (
                    <div data-testid="lesson-tap" className="ls-taps">
                      <Faint>How sure are you?</Faint>
                      {TAP_LABELS.map((label, index) => (
                        <button key={label} type="button" aria-pressed={tap === index + 1} onClick={() => setTap(index + 1)}>{label}</button>
                      ))}
                    </div>
                  ) : null}
                </section>
              ) : null}
              {predicting && !readOnly && view?.openPrediction ? (
                <section data-testid="lesson-prediction-answer" className="ls-row" style={{ marginTop: 0 }}>
                  <input aria-label="Your prediction" value={predictionAnswer} onChange={(e) => setPredictionAnswer(e.target.value)}
                         style={{ flex: 1, width: "auto" }} />
                  <button type="button" className={sayIsPrimary ? "plain-action primary" : "plain-action"} disabled={busy || held || !predictionAnswer.trim()}
                          onClick={() => void submitPrediction()}>
                    Say it
                  </button>
                </section>
              ) : null}
              {view && !closed && !readOnly && !probeOpen && !probeWaiting ? (
                <section className="ls-reply">
                  <textarea aria-label="Reply to the teacher"
                            placeholder={openCheck ? "Ask for help with the check…" : "Reply, or ask about this step…"}
                            value={reply} onChange={(e) => setReply(e.target.value)} onKeyDown={replyKey} style={{ minHeight: 54 }} />
                  <div className="ls-row" style={{ marginTop: 0 }}>
                    <button type="button" className={sendIsPrimary ? "plain-action primary" : "plain-action"}
                            disabled={busy || held || !reply.trim()} onClick={() => void send()}>Send</button>
                    <span data-testid="lesson-reply-keys" style={{ color: COLOR.textFaint, fontSize: 12 }}>{REPLY_KEYS}</span>
                  </div>
                </section>
              ) : null}
              {view && closed && onClose ? (
                <div className="ls-row" style={{ marginTop: 14 }}>
                  <button type="button" className="plain-action primary" data-testid="lesson-back-after-close"
                          onClick={() => onClose(false)}>Back to {backTo}</button>
                </div>
              ) : null}
              {view ? (
                <div style={{ marginTop: 16 }}>
                  <DetailsToggle open={detailsOpen} onToggle={() => setDetailsOpen((open) => !open)} />
                  {detailsOpen ? (
                    <div className="ls-details" data-testid="lesson-details">
                      <div>How this lesson was made</div>
                      <div>Teaching rules · {view.inspector.doctrine}</div>
                      <div>AI service and model · {view.inspector.route ?? "–"} · {view.inspector.model ?? "–"}</div>
                      <div>Learning estimates · {view.inspector.forecasts.length}</div>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </article>
          </div>
          <aside data-testid="lesson-plan" className="ls-rail">
            {/* The pane's heading and its empty state as their own elements, as the windowed pane has them (owner, Dec 7). */}
            <h2 className="ls-label" data-testid="lesson-plan-heading" style={{ display: "block", margin: 0, fontWeight: 400 }}>Lesson outline</h2>
            {plan.length === 0 ? (
              <p data-testid="lesson-plan-empty" style={{ margin: "8px 0 0", color: COLOR.textFaint }}>The outline appears after the teacher plans the lesson.</p>
            ) : null}
            <OutlineList plan={plan} />
            {plan.length ? <Faint style={{ display: "block", marginTop: 10 }}>Where the lesson is, not what you&apos;ve finished.</Faint> : null}
          </aside>
        </div>
      </LessonRoot>
    );
  }

  // A desk's lesson window: its paper look (lesson.css), unchanged by the screen's remake.
  const look = WINDOW_LOOK;
  return (
    <LessonRoot windowed={windowed}>
      <div {...look.bar}>
        <span className="ll-heading">{heading ?? "Lesson"}</span>
        <span style={{ flex: 1 }} />
        {view && !view.closed && !readOnly && onQuickCheck && view.feed.length <= 2 ? (
          <button type="button" data-testid="lesson-quick-check" disabled={busy}
                  onClick={() => onQuickCheck(view.quickCheck.learningObjectIds)}>
            Check what I already know first
          </button>
        ) : null}
        {view && !view.closed ? endButton() : null}
        {onClose ? <button type="button" onClick={() => onClose(Boolean(view && !view.closed))}>Close</button> : null}
      </div>
      <div {...look.body}>
        <article {...look.article}>
          {goalStart}
          {feed.map((item, index) => (
            <FeedEntry key={index} item={item} openCheckRef={openCheck?.checkRef ?? null} checkOpen={checkOpen}
                       onOpenCheck={() => setCheckOpen(true)} windowed={windowed} />
          ))}
          {sent !== null ? (
            <div data-testid="lesson-learner-sent" style={{ margin: "10px 0 10px 40px", padding: "8px 12px", border: `1px solid ${COLOR.border}`,
                                                       fontFamily: FONT_MONO, fontSize: 12 }}>
              {sent}
              <Faint style={{ display: "block", marginTop: 2 }}>{busy ? "Sending…" : "Your reply"}</Faint>
            </div>
          ) : null}
          {startFreshAction}
          {readOnly ? readOnlyLine : probeSections}
          {waitLine}
          {readFailedBlock}
          {openingUnsureBlock}
          {continueBlock(false)}
          {unresolvedBlock(false)}
          {heldBlock}
          {unavailable ? (
            <div role="status" data-testid="lesson-unavailable" style={{ color: COLOR.textDim }}>
              {unavailable}
              {retry && !readOnly ? (
                <div style={{ marginTop: 6 }}>
                  <button type="button" data-testid="lesson-retry" disabled={busy} onClick={() => void run(retry, { again: true })}>
                    Try again
                  </button>
                </div>
              ) : null}
            </div>
          ) : null}
          {view && !view.closed && !readOnly && openCheck && checkOpen ? (
            <section data-testid="lesson-check-answer" style={{ borderTop: `1px solid ${COLOR.border}`, paddingTop: 10, marginTop: 10 }}>
              {openCheck.form === "choices" ? (
                <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                  {openCheck.choices.map((choice, index) => (
                    <label key={index}>
                      <input type="radio" name="lesson-check" checked={answer === choice} onChange={() => setAnswer(choice)} />{" "}
                      {String.fromCharCode(65 + index)}. {choiceLabels(openCheck.choices)[index]}
                    </label>
                  ))}
                </div>
              ) : (
                <textarea aria-label="Your answer" value={answer} onChange={(e) => setAnswer(e.target.value)}
                          style={{ width: "100%", minHeight: 70 }} />
              )}
              <textarea aria-label="Your thinking (optional)" placeholder="Your thinking is optional. The teacher can use it. Only your answer is graded."
                        value={thinking} onChange={(e) => setThinking(e.target.value)} style={{ width: "100%", minHeight: 40, marginTop: 6 }} />
              <button type="button" disabled={busy || held || !answer.trim()} onClick={() => void submitCheck()} style={{ marginTop: 8 }}>
                Submit answer
              </button>
              {answer.trim() ? (
                <div data-testid="lesson-tap" style={{ display: "flex", gap: 6, alignItems: "center", marginTop: 6 }}>
                  <Faint>How sure are you?</Faint>
                  {TAP_LABELS.map((label, index) => (
                    <button key={label} type="button" aria-pressed={tap === index + 1} onClick={() => setTap(index + 1)}>{label}</button>
                  ))}
                </div>
              ) : null}
            </section>
          ) : null}
          {view && !view.closed && !readOnly && view.openPrediction ? (
            <section data-testid="lesson-prediction-answer" style={{ marginTop: 10 }}>
              <input aria-label="Your prediction" value={predictionAnswer} onChange={(e) => setPredictionAnswer(e.target.value)}
                     style={{ width: "100%" }} />
              <button type="button" disabled={busy || held || !predictionAnswer.trim()} onClick={() => void submitPrediction()}>
                Say it
              </button>
            </section>
          ) : null}
          {view && !view.closed && !readOnly && !probeOpen && !probeWaiting ? (
            <section style={{ marginTop: 14 }}>
              <textarea aria-label="Reply to the teacher" placeholder={openCheck ? "ask for help with the check…" : "reply…"}
                        value={reply} onChange={(e) => setReply(e.target.value)} onKeyDown={replyKey}
                        style={{ width: "100%", minHeight: 50 }} />
              <button type="button" disabled={busy || held || !reply.trim()} onClick={() => void send()}>Send</button>
              <span data-testid="lesson-reply-keys" style={{ color: COLOR.textFaint, fontSize: 12, marginLeft: 8 }}>{REPLY_KEYS}</span>
            </section>
          ) : null}
        </article>
        <aside data-testid="lesson-plan" {...look.plan}>
          {/* The pane's heading is its own line (a block, not an inline span the empty-state text runs into), in the
              screens' small spaced label; the empty state is a quiet line at the pane's own body size. */}
          <h2 data-testid="lesson-plan-heading" style={PLAN_HEADING}>Lesson outline</h2>
          {(view?.plan ?? []).length === 0 ? (
            <p data-testid="lesson-plan-empty" style={{ margin: "0 0 4px", color: COLOR.textDim, lineHeight: 1.5 }}>
              The outline appears after the teacher plans the lesson.
            </p>
          ) : null}
          <ol style={{ paddingLeft: 18 }}>
            {(view?.plan ?? []).map((node, index) => (
              <li key={node.id} data-position={node.position}
                  style={{ color: node.position === "current" ? COLOR.text : node.position === "visited" ? COLOR.textDim : COLOR.textFaint,
                           fontWeight: node.position === "current" ? 600 : 400 }}>
                {node.statement ?? `Lesson step ${index + 1}`}
              </li>
            ))}
          </ol>
          {view ? (
            <details style={{ marginTop: 16 }}>
              <summary><Faint>How this lesson was made</Faint></summary>
              <div style={{ fontFamily: FONT_MONO, fontSize: 11, color: COLOR.textFaint }}>
                <div>Teaching rules · {view.inspector.doctrine}</div>
                <div>AI service and model · {view.inspector.route ?? "–"} · {view.inspector.model ?? "–"}</div>
                <div>Learning estimates · {view.inspector.forecasts.length}</div>
              </div>
            </details>
          ) : null}
        </aside>
      </div>
    </LessonRoot>
  );
}

/** The screen is a full-screen dialog; a window's lesson fills its window or tab (the window owns its place). */
function LessonRoot({ windowed, children }: { windowed: boolean; children: ReactNode }) {
  if (windowed) return <section className="desk-lesson" aria-label="Lesson" data-testid="lesson-view">{children}</section>;
  return (
    <div role="dialog" aria-label="Lesson" data-testid="lesson-screen" className="lesson-screen"
         style={{ position: "fixed", inset: 0, background: COLOR.bg, zIndex: 40, display: "flex", flexDirection: "column" }}>
      {children}
    </div>
  );
}

/** The side pane's section heading: the app's small spaced uppercase label (Today's and Proposals' section labels). */
const PLAN_HEADING: CSSProperties = {
  display: "block", margin: "0 0 6px", fontFamily: FONT_MONO, fontSize: 10, fontWeight: 400, lineHeight: 1.4,
  letterSpacing: "0.14em", textTransform: "uppercase", color: COLOR.textFaint,
};

type Look = Record<"bar" | "body" | "article" | "plan", { style?: CSSProperties; className?: string }>;
/** A window's: one column (a pad is too narrow for the map beside the lesson), styled by the desk's sheet. */
const WINDOW_LOOK: Look = {
  bar: { className: "ll-bar" },
  body: { className: "ll-body" },
  article: { className: "ll-article" },
  plan: { className: "ll-plan" },
};

/** The lesson's Markdown and math; in a window display math is fitted to the pad's width, never clipped. */
function Prose({ value, windowed }: { value: string; windowed: boolean }) {
  if (!windowed) return <MarkdownMath value={value} />;
  return <FitMath><MarkdownMath value={value} /></FitMath>;
}

/** Reader RW5d P4b: what a lesson figure that isn't drawn says (code-owned words). */
export const LESSON_FIGURE_COPY: Readonly<Record<Exclude<LessonFigureStatus, "shown">, string>> = Object.freeze({
  failed: "Couldn’t make a figure for this step. You can continue the lesson.",
  withheld: "No figure for this step: it would give an answer away, or its passage is held out now.",
  unavailable: "The figure model isn’t available right now, so this step has no figure.",
});

/** The lesson's figure contract: no predictions (the teacher poses them), no region, no "not right?". */
export const LESSON_FIGURE_CONTRACT: FiguresContract = Object.freeze({ predictions: false, region: false, revisions: false });

/** One lesson figure's controller: drawn and expanded in place, nothing requested, predicted or revised. */
function useLessonFigureCtl(figure: FigureViewDto): FiguresCtl {
  const [expandedKey, setExpandedKey] = useState<string | null>(figurePlacementKey(figure));
  return useMemo<FiguresCtl>(() => ({
    enabled: true,
    contract: LESSON_FIGURE_CONTRACT,
    figures: [figure],
    pending: [],
    expandedKey,
    setExpanded: (target) => setExpandedKey(target ? figurePlacementKey(target) : null),
    request: async () => "skipped",
    revise: () => undefined,
    predict: async () => null,
    explain: async () => null,
    under: () => ({ figures: [], pending: [], richPending: [], followed: [] }),
    followed: [],
    follow: async () => false,
    richPending: [],
    cancelRich: () => undefined,
    retryRich: () => undefined,
    manimOptIn: null,
    optInSpanId: null,
    answerManimOptIn: () => undefined,
  }), [figure, expandedKey]);
}

function LessonFigure({ figure }: { figure: FigureViewDto }) {
  // Suppressed in a lesson, whatever the figure carries (the server sends none; belt and braces).
  const shown = useMemo(() => ({ ...figure, predictions: [], fuller: null }), [figure]);
  const ctl = useLessonFigureCtl(shown);
  return <FigureInline figure={shown} ctl={ctl} />;
}

/** The plan as a list of positions (current, visited, upcoming): where the lesson is, never what is finished. */
function OutlineList({ plan, className }: { plan: LessonViewDto["plan"]; className?: string }) {
  return (
    <ol className={className} style={className ? undefined : { paddingLeft: 18 }}>
      {plan.map((node, index) => (
        <li key={node.id} data-position={node.position}
            style={{ color: node.position === "current" ? COLOR.text : node.position === "visited" ? COLOR.textDim : COLOR.textFaint,
                     fontWeight: node.position === "current" ? 600 : 400 }}>
          {node.statement ?? `Lesson step ${index + 1}`}
        </li>
      ))}
    </ol>
  );
}

function FeedEntry({ item, openCheckRef, checkOpen, onOpenCheck, windowed, teacherSpeaks = false }: {
  item: LessonFeedEntryDto; openCheckRef: string | null; checkOpen: boolean; onOpenCheck: () => void; windowed: boolean;
  /** The screen marks the teacher's voice once per turn: on the first of its messages in a row. */
  teacherSpeaks?: boolean;
}) {
  if (!windowed) {
    // The screen's voices: ◇ the teacher in the reading face, › you in a panel, Predict and Check set off.
    switch (item.kind) {
      case "message":
        return (
          <div>
            {teacherSpeaks ? <div className="ls-who" data-testid="lesson-teacher-voice">◇ the teacher</div> : null}
            <div className="ls-prose"><Prose windowed={false} value={item.text} /></div>
            {item.choices.length ? <Faint>{choiceLabels(item.choices).join(" · ")}</Faint> : null}
          </div>
        );
      case "prediction":
        return (
          <div data-testid="lesson-prediction" className="ls-predict">
            <div className="ls-predict-head">Predict</div>
            <div className="ls-prose" style={{ margin: "2px 0 0" }}><Prose windowed={false} value={item.prompt} /></div>
          </div>
        );
      case "check": {
        if (item.checkRef === openCheckRef && !checkOpen) {
          return (
            <button type="button" data-testid="lesson-check-collapsed" className="ls-check-row" onClick={onOpenCheck}>
              ▸ A check on this step · open it when you&apos;re ready
            </button>
          );
        }
        return (
          <div data-testid="lesson-check" className="ls-check">
            <div className="ls-check-head">Check</div>
            <div className="ls-prose" style={{ margin: "4px 0 0" }}><Prose windowed={false} value={item.question} /></div>
          </div>
        );
      }
      case "learner":
        return (
          <div data-testid="lesson-learner" className="ls-you">
            <div className="ls-voice-head"><span className="ls-mark" aria-hidden="true">›</span>you wrote</div>
            {item.text}
            {/* An answer kept when the lesson's spending limit stopped its grading says it didn't count. */}
            {item.note ? <div data-testid="lesson-learner-note" style={{ color: COLOR.textDim, marginTop: 4 }}>{item.note}</div> : null}
          </div>
        );
      case "notice":
        return <div role="status" className="ls-notice">{item.text}</div>;
      default:
        break;
    }
  }
  switch (item.kind) {
    case "message":
      return (
        <div style={{ marginBottom: 14 }}>
          <Prose windowed={windowed} value={item.text} />
          {item.choices.length ? <Faint>{choiceLabels(item.choices).join(" · ")}</Faint> : null}
        </div>
      );
    case "prediction":
      return (
        <div data-testid="lesson-prediction" style={{ margin: "10px 0", paddingLeft: 10, borderLeft: `2px solid ${COLOR.border}` }}>
          <Faint>Predict</Faint>
          <Prose windowed={windowed} value={item.prompt} />
        </div>
      );
    case "check": {
      const open = item.checkRef === openCheckRef;
      if (open && !checkOpen) {
        return (
          <button type="button" data-testid="lesson-check-collapsed" onClick={onOpenCheck} style={{ margin: "10px 0" }}>
            ▸ A check on this step (open it when you're ready)
          </button>
        );
      }
      return (
        <div data-testid="lesson-check" style={{ margin: "10px 0", padding: 10, border: `1px solid ${COLOR.border}` }}>
          <Faint>Check</Faint>
          <Prose windowed={windowed} value={item.question} />
        </div>
      );
    }
    case "learner":
      return (
        <div data-testid="lesson-learner" style={{ margin: "10px 0 10px 40px", padding: "8px 12px", border: `1px solid ${COLOR.border}`,
                                                  fontFamily: FONT_MONO, fontSize: 12 }}>
          {item.text}
          {/* An answer kept when the lesson's spending limit stopped its grading says it didn't count. */}
          {item.note ? <div data-testid="lesson-learner-note" style={{ color: COLOR.textDim, marginTop: 4 }}>{item.note}</div> : null}
        </div>
      );
    case "check_result":
      return (
        <div data-testid="lesson-check-result" style={{ margin: "6px 0 12px", color: COLOR.textDim }}>
          <strong>{item.result}</strong>
          {item.graderFeedback ? <div><Prose windowed={windowed} value={item.graderFeedback} /></div> : null}
          {item.answerLabel ? <Faint>{item.answerLabel}</Faint> : null}
        </div>
      );
    case "probe_question":
      return (
        <div data-testid="lesson-probe-question" style={{ margin: "10px 0", padding: 10, border: `1px solid ${COLOR.border}` }}>
          <Faint>A quick question</Faint>
          <Prose windowed={windowed} value={item.question} />
        </div>
      );
    case "probe_result":
      return (
        <div data-testid="lesson-probe-result" style={{ margin: "6px 0 12px", color: COLOR.textDim }}>
          <strong>{item.result}</strong>
          {item.graderFeedback ? <div><Prose windowed={windowed} value={item.graderFeedback} /></div> : null}
        </div>
      );
    case "notice":
      return <div role="status" style={{ color: COLOR.textDim, margin: "8px 0" }}>{item.text}</div>;
    case "figure":
      return (
        <div data-testid="lesson-figure" data-status={item.status} style={{ margin: "6px 0 14px" }}>
          {item.status === "shown" && item.figure ? (
            <LessonFigure figure={item.figure} />
          ) : (
            <Faint>{LESSON_FIGURE_COPY[item.status === "shown" ? "withheld" : item.status] ?? LESSON_FIGURE_COPY.failed}</Faint>
          )}
        </div>
      );
    case "close":
      return (
        <div data-testid="lesson-close" className={windowed ? undefined : "ls-close"}
             style={windowed ? { marginTop: 18, padding: 12, border: `1px solid ${COLOR.border}` } : undefined}>
          <div style={{ fontWeight: 600 }}>{CLOSE_WORDS[item.reason] ?? "Lesson closed."}</div>
          {item.recap ? (windowed ? <Prose windowed value={item.recap} />
            : <div className="ls-prose" style={{ margin: "6px 0 0", fontSize: 14 }}><Prose windowed={false} value={item.recap} /></div>) : null}
          {item.delayedChecks.length ? (
            <ul>
              {delayedCheckLines(item.delayedChecks).map((line, index) => (
                <li key={index} data-testid="lesson-delayed-check" data-state={item.delayedChecks[index].state ?? "ready"}>
                  {line}
                </li>
              ))}
            </ul>
          ) : (
            <Faint>{NO_LATER_CHECK}</Faint>
          )}
        </div>
      );
  }
}
