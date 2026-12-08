// A lesson step whose outcome is unknown (the local service timed out, or the connection to it broke after the request
// left): the learner's words, kept until the lesson shows them recorded or the learner discards them
// (spec_lesson_steps_background_v1 §13.1, LS0). One store for the app, in memory, keyed by lesson: leaving the lesson
// screen (Back) or closing a desk window keeps them; quitting LearnLoop does not (durable input is the spec's LS3).
//
// While a lesson has unresolved words nothing else is sent in it from its answer boxes: the screen offers the words
// back (send again, continue, or discard) and blocks Send, Say it and Submit with a line saying why. That keeps one
// entry per lesson and never lets a new step silently replace an unresolved one.
import type { LessonTurnInput, LessonViewDto } from "../api/dto";

export type UnresolvedKind = "reply" | "prediction" | "check" | "probe";

export interface UnresolvedStep {
  lessonId: string;
  input: LessonTurnInput;
  text: string;
  kind: UnresolvedKind;
  /** The question the words answer: a check's or quick question's ref, a prediction's node and prompt; null for a
   *  reply (a reply answers no one question). */
  ref: string | null;
  /** How many of the learner's own entries the lesson showed when the words were sent: a later read with more shows
   *  that a learner step was recorded after the send. */
  learnersBefore: number;
  /** Whether the lesson has been read since the outcome became unknown (until then nothing is offered but waiting). */
  checked: boolean;
}

/** Where unresolved words stand against the lesson as last read. */
export type UnresolvedState =
  /** The lesson has not been read since: nothing is offered yet. */
  | "checking"
  /** A learner step was recorded after the send and waits for the teacher: Continue asks the teacher about it. */
  | "recorded"
  /** The question the words were written for is no longer the open one: kept for copying, or discarded. */
  | "moved_on"
  /** Nothing shows the step recorded: Send again (which may add a second copy and a second payment) or discard. */
  | "unconfirmed"
  /** Recorded and already answered: nothing is left to do. */
  | "resolved";

export function learnerCount(view: LessonViewDto | null | undefined): number {
  return (view?.feed ?? []).filter((entry) => entry.kind === "learner").length;
}

/** The ref of the question a step answers, read from the view it was sent from. */
export function questionRef(kind: UnresolvedKind, view: LessonViewDto | null | undefined): string | null {
  if (kind === "check") return view?.openCheck?.checkRef ?? null;
  if (kind === "probe") return view?.probe?.probeRef ?? null;
  if (kind === "prediction") return view?.openPrediction ? `${view.openPrediction.node}\u0000${view.openPrediction.prompt}` : null;
  return null;
}

/** The words' state against ``view`` (the lesson as last read). Recorded comes first: a step the lesson recorded is
 *  the lesson's now, whatever is open. The count of learner entries is the screen's interim evidence; the outbox's
 *  exact acknowledgment by request id is LS3's. */
export function unresolvedState(step: UnresolvedStep, view: LessonViewDto | null | undefined): UnresolvedState {
  if (!step.checked || !view) return "checking";
  if (learnerCount(view) > step.learnersBefore) return view.awaitingTeacher ? "recorded" : "resolved";
  if (step.kind !== "reply" && questionRef(step.kind, view) !== step.ref) return "moved_on";
  return "unconfirmed";
}

class LessonRecoveryStore {
  private steps = new Map<string, UnresolvedStep>();
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  get = (lessonId: string | null | undefined): UnresolvedStep | null => (lessonId ? this.steps.get(lessonId) ?? null : null);

  put(step: UnresolvedStep): void {
    this.steps.set(step.lessonId, step);
    this.emit();
  }

  /** The lesson was read after the outcome became unknown. */
  markChecked(lessonId: string): void {
    const step = this.steps.get(lessonId);
    if (!step || step.checked) return;
    this.steps.set(lessonId, { ...step, checked: true });
    this.emit();
  }

  /** The words were confirmed accepted, or the learner discarded them. */
  drop(lessonId: string): void {
    if (this.steps.delete(lessonId)) this.emit();
  }

  /** Tests only: start from nothing. */
  clearAll(): void {
    this.steps.clear();
    this.emit();
  }

  private emit(): void {
    for (const listener of this.listeners) listener();
  }
}

/** The app's one store of unresolved lesson words. */
export const lessonRecovery = new LessonRecoveryStore();
