// One lesson step as a polled job (lesson.step): started, polled until done, and its wait cancellable at once.
//
// The sidecar answers one request at a time, so a step sent as one request (lesson.turn) held every other read
// behind a 30 to 83 s turn and could not be cancelled. Here the step answers at once with its job; the screen polls
// it. Cancel stops waiting immediately (the poll stops, the screen is free) and tells the sidecar, which refuses the
// step's next model request; a request already sent finishes and its turn is kept, shown when the learner continues.
// A sidecar without the job (an older one), or a host without it, takes the step as one request, as before.
import { api } from "../api/client";
import type { LessonStepJobDto, LessonTurnInput, LessonViewDto } from "../api/dto";
import { getCommandError } from "../errors";

/** How often a running step is read back (each read answers at once; a turn takes tens of seconds). */
export const STEP_POLL_MS = 1000;

export type StepOutcome =
  | { kind: "view"; view: LessonViewDto }
  /** The learner stopped waiting (or the step was cancelled): the lesson, when it exists, is where to continue. */
  | { kind: "cancelled"; lessonId: string | null };

/** What the screen holds of the step in flight: its id once started, and whether the learner stopped waiting. */
export interface StepControl {
  requestId: string | null;
  cancelled: boolean;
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

/** Run one step. `control.cancelled` set by the screen ends the wait at once with a cancelled outcome. */
export async function runStep(input: LessonTurnInput, control: StepControl,
                              pollMs: number = STEP_POLL_MS): Promise<StepOutcome> {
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

/** After an opening was cancelled: the lesson it saved, once its step has ended (null: nothing was saved). */
export async function settleOpening(control: StepControl, pollMs: number = STEP_POLL_MS, tries = 120): Promise<string | null> {
  for (let attempt = 0; attempt < tries && control.requestId === null; attempt += 1) await sleep(pollMs / 4);
  if (!control.requestId) return null;
  for (let attempt = 0; attempt < tries; attempt += 1) {
    let job: LessonStepJobDto | undefined;
    try {
      job = await api.lessonStepJob({ requestId: control.requestId });
    } catch {
      return null;
    }
    if (job?.done) return job.lessonId ?? null;
    await sleep(pollMs);
  }
  return null;
}

/** What the screen says once the learner stopped waiting, by what they had sent. */
export function stoppedWords(action: LessonTurnInput["action"], lessonId: string | null, known: boolean): string {
  if (action === "answer_check" || action === "answer_probe") {
    return "You stopped waiting. Your answer is kept; submit it again when you're ready.";
  }
  if (action === "open") {
    if (!known) return "You stopped waiting.";
    return lessonId
      ? "You stopped waiting. Your lesson is kept; the teacher starts it when you continue."
      : "You stopped waiting. The lesson didn't start, and nothing was saved.";
  }
  if (action === "reply") return "You stopped waiting. Your reply is kept; the teacher answers it when you continue.";
  if (action === "answer_prediction") {
    return "You stopped waiting. Your prediction is kept; the teacher answers it when you continue.";
  }
  return "You stopped waiting. Your lesson is kept; the teacher goes on when you continue.";
}

/** Stop waiting for the step: at once on the screen, and the sidecar told (best effort: the wait is over either way). */
export function cancelStep(control: StepControl | null): void {
  if (!control || control.cancelled) return;
  control.cancelled = true;
  if (control.requestId && typeof api.lessonStepCancel === "function") {
    void Promise.resolve(api.lessonStepCancel({ requestId: control.requestId })).catch(() => undefined);
  }
}
