// One lesson step as a polled job (lesson.step): started, polled until done, and its wait cancellable at once.
//
// The sidecar answers one request at a time, so a step sent as one request (lesson.turn) held every other read
// behind a 30 to 83 s turn and could not be cancelled. Here the step answers at once with its job; the screen polls
// it. Cancel stops waiting immediately (the poll stops, the screen is free) and tells the sidecar, which refuses the
// step's next model request; a request already sent finishes and its turn is kept, shown when the learner continues.
// A sidecar without the job (an older one), or a host without it, takes the step as one request, as before.
import { api } from "../api/client";
import type { LessonStepJobDto, LessonSubmittedDto, LessonTurnInput, LessonViewDto } from "../api/dto";
import { getCommandError } from "../errors";

/** How often a running step is read back (each read answers at once; a turn takes tens of seconds). */
export const STEP_POLL_MS = 1000;

export type StepOutcome =
  | { kind: "view"; view: LessonViewDto }
  /** The learner stopped waiting (or the step was cancelled): the lesson, when it exists, is where to continue. */
  | { kind: "cancelled"; lessonId: string | null };

/** What the screen holds of the step in flight: its id once started, whether the learner stopped waiting, and what
 *  the sidecar acknowledged when it started the step (the lesson it is for, and whether the input was kept). */
export interface StepControl {
  requestId: string | null;
  cancelled: boolean;
  /** The sidecar kept the step's input before anything else ran: only then may the screen say it is kept. */
  keptInput?: boolean;
  /** The lesson the step is for, as the sidecar named it when it started (an opening's reserved id included). */
  lessonId?: string | null;
}

/** A new control for one step. */
export function newControl(): StepControl {
  return { requestId: null, cancelled: false, keptInput: false, lessonId: null };
}

function newRequestId(): string {
  const c = (globalThis as { crypto?: { randomUUID?: () => string } }).crypto;
  return c?.randomUUID ? `step_${c.randomUUID()}` : `step_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/** The step's failure as the one-request call raised it, so the screen's outage handling reads it the same way. */
function failure(job: LessonStepJobDto): Record<string, unknown> {
  const error = job.error ?? { code: "internal", message: "LearnLoop couldn't finish this. Try again.", retryable: true };
  const details = { ...(error.details ?? {}), ...(job.lessonId && !(error.details ?? {}).lesson_id ? { lesson_id: job.lessonId } : {}) };
  return { code: error.code, message: error.message, retryable: error.retryable, details };
}

/** Run one step. `control.cancelled` set by the screen ends the wait at once with a cancelled outcome. `onStarted`
 *  hears the sidecar's acknowledgement once the step is started (its input kept, its lesson named). */
export async function runStep(input: LessonTurnInput, control: StepControl,
                              pollMs: number = STEP_POLL_MS,
                              onStarted?: (control: StepControl) => void): Promise<StepOutcome> {
  if (typeof api.lessonStep !== "function") return { kind: "view", view: await api.lessonTurn(input) };
  const requestId = newRequestId();
  let job: LessonStepJobDto;
  try {
    job = await api.lessonStep({ ...input, requestId });
  } catch (error) {
    if (getCommandError(error)?.code === "method_not_found") return { kind: "view", view: await api.lessonTurn(input) };
    throw error;
  }
  control.requestId = requestId;
  control.keptInput = Boolean(job.keptInput);
  control.lessonId = job.lessonId ?? input.lessonId ?? null;
  onStarted?.(control);
  if (control.cancelled) {
    // Cancelled while the step was being started: the sidecar learns it now.
    control.cancelled = false;
    cancelStep(control);
  }
  while (!job.done && !control.cancelled) {
    await sleep(pollMs);
    if (control.cancelled) break;
    job = await api.lessonStepJob({ requestId });
  }
  if (control.cancelled || job.status === "cancelled") {
    return { kind: "cancelled", lessonId: job.lessonId ?? input.lessonId ?? null };
  }
  if (job.status === "done" && job.view) return { kind: "view", view: job.view };
  if (job.status === "expired" && job.lessonId) {
    // Its result was dropped from memory: the lesson's own record has what it wrote.
    return { kind: "view", view: await api.lessonView({ lessonId: job.lessonId, ...(input.frame ? { frame: input.frame } : {}) }) };
  }
  throw failure(job);
}

/** The code a cancelled step is thrown with through a host that shares an opening (a desk window's). */
export const STEP_CANCELLED = "step_cancelled";

/** How a cancelled step ended once it settled: `settled` false when that could not be learned (the poll failed or
 *  ran out), which says nothing about what was saved. */
export interface Settled {
  settled: boolean;
  lessonId: string | null;
}

/** Keep reading a step the learner stopped waiting for until it has ended (its work goes on in the background: a
 *  request already sent finishes and is kept), so the screen re-reads the lesson as it then stands. */
export async function settleStep(control: StepControl, pollMs: number = STEP_POLL_MS, tries = 600): Promise<Settled> {
  for (let attempt = 0; attempt < tries && control.requestId === null; attempt += 1) await sleep(pollMs / 4);
  const known = control.lessonId ?? null;
  if (!control.requestId) return { settled: false, lessonId: known };
  for (let attempt = 0; attempt < tries; attempt += 1) {
    let job: LessonStepJobDto | undefined;
    try {
      job = await api.lessonStepJob({ requestId: control.requestId });
    } catch {
      return { settled: false, lessonId: known };
    }
    if (job?.done) return { settled: true, lessonId: job.lessonId ?? known };
    await sleep(pollMs);
  }
  return { settled: false, lessonId: known };
}

/** What the screen says once the learner stopped waiting, by what they had sent, whether the sidecar acknowledged
 *  keeping it (`kept`), and whether the step has ended yet (`settled`; until then what it sent is still finishing). */
export function stoppedWords(action: LessonTurnInput["action"], lessonId: string | null, known: boolean,
                             kept = true, settled = true, owed = true): string {
  const finishing = settled ? "" : " What was already sent is still finishing.";
  // Ended with nothing owed the teacher (its request finished and its turn is shown): no promise of a Continue.
  if (settled && !owed && kept && (action === "reply" || action === "answer_prediction")) {
    return action === "reply" ? "You stopped waiting. Your reply is kept." : "You stopped waiting. Your prediction is kept.";
  }
  if (action === "answer_check" || action === "answer_probe") {
    return kept ? `You stopped waiting. Your answer is kept.${finishing}`
                : "You stopped waiting. Your answer wasn't sent; it's still in the box.";
  }
  if (action === "open") {
    if (!known) return "You stopped waiting.";
    return lessonId
      ? `You stopped waiting. Your lesson is kept; the teacher starts it when you continue.${finishing}`
      : "You stopped waiting. The lesson didn't start, and nothing was saved.";
  }
  if (action === "reply") {
    return kept ? `You stopped waiting. Your reply is kept; the teacher answers it when you continue.${finishing}`
                : "You stopped waiting. Your reply wasn't sent; it's still in the box.";
  }
  if (action === "answer_prediction") {
    return kept ? `You stopped waiting. Your prediction is kept; the teacher answers it when you continue.${finishing}`
                : "You stopped waiting. Your prediction wasn't sent; it's still in the box.";
  }
  return `You stopped waiting. Your lesson is kept; the teacher goes on when you continue.${finishing}`;
}

/** Stop waiting for the step: at once on the screen, and the sidecar told (best effort: the wait is over either way). */
export function cancelStep(control: StepControl | null): void {
  if (!control || control.cancelled) return;
  control.cancelled = true;
  if (control.requestId && typeof api.lessonStepCancel === "function") {
    void Promise.resolve(api.lessonStepCancel({ requestId: control.requestId })).catch(() => undefined);
  }
}

/** A saved answer's button: what it does when the fields still hold the answer as it was saved. */
export const GRADE_SAVED = "Grade my saved answer";

/** The submit button's words: "Grade my saved answer" while the field is the saved, ungraded answer, else "Submit
 *  answer" (a different answer is a new one; the earlier stays kept until the check is resolved). */
export function submitWords(current: string, saved: LessonSubmittedDto | null | undefined): string {
  const answer = (saved?.answer ?? "").trim();
  return answer && current.trim() === answer ? GRADE_SAVED : "Submit answer";
}
