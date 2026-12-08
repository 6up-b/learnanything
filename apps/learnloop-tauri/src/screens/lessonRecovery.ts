// A lesson's input slot and its unresolved words (spec_lesson_steps_background_v1 §13.1, LS0). One store for the app,
// in memory, keyed by lesson, shared by every view of the lesson (the lesson screen and any desk windows showing it).
//
// The slot: a view reserves its lesson's slot before it sends a step the learner wrote (a reply, a prediction, a check
// or quick-question answer). While one view's step is in flight, or its words are unresolved, every view of that
// lesson holds its Send, Say it and Submit. The reservation ends on the step's answer (a success, or an answered
// failure that puts the words back in that view's box), or becomes unresolved words on an unknown outcome; those end
// only when the lesson shows them recorded and answered, or the learner discards them. So two unknown outcomes can
// never overwrite each other. (An opening has no lesson yet: the desks' host shares one opening turn among all views
// of it, keyed by the opening, which serializes it the same way.)
//
// Words known not sent (LS2 fix round): a step the sidecar refused before writing anything because a lesson step held
// the vault's lesson lock (`lesson_busy`) or the lock could not be opened (`lessons_unavailable`). They are kept here as
// well, never put back in a box a newer draft may hold, until Send again is accepted or the learner discards them.
//
// Unresolved words: their words, the question they answer, and how they stand, judged from a lesson read made after
// the unknown outcome and stored here with the facts it was judged from, so every view shows the same panel and the
// same actions, and no view acts on its own older read. Leaving the lesson screen (Back) or closing a desk window keeps
// them; quitting LearnLoop does not (durable input is the spec's LS3).
import type { LessonTurnInput, LessonViewDto } from "../api/dto";

export type UnresolvedKind = "reply" | "prediction" | "check" | "probe";

/** Where unresolved words stand, as judged from the latest lesson read made after their unknown outcome. */
export type UnresolvedState =
  /** No lesson read since the outcome became unknown: nothing is offered yet. */
  | "checking"
  /** A learner step was recorded after the send and waits for the teacher: Continue asks the teacher about it. */
  | "recorded"
  /** The question the words were written for is no longer the open one: kept for copying, or discarded. */
  | "moved_on"
  /** Nothing shows the step recorded: Send again (which may add a second copy and a second payment) or discard. */
  | "unconfirmed"
  /** Known not sent (LS2): refused before anything was written (the lesson was busy, or can't be changed now). */
  | "not_sent";

/** Why words are known not sent (the sidecar's refusal codes). */
export type NotSentReason = "lesson_busy" | "lessons_unavailable";

export interface UnresolvedStep {
  lessonId: string;
  input: LessonTurnInput;
  text: string;
  kind: UnresolvedKind;
  /** The question the words answer: a check's or quick question's ref, a prediction's node and prompt; null for a
   *  reply (a reply answers no one question). */
  ref: string | null;
  /** How many of the learner's own entries the lesson showed when the words were sent. */
  learnersBefore: number;
  /** Reads started before this ticket are older than the unknown outcome and judge nothing. */
  since: number;
  state: UnresolvedState;
  /** The read the state was judged from (absent while checking). */
  judgedFrom?: { learners: number; awaitingTeacher: boolean; openRef: string | null };
  /** Set with ``not_sent``: the refusal that kept the words out of the lesson. */
  reason?: NotSentReason;
}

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

/** The words against a lesson read made after their unknown outcome; "resolved" when the lesson recorded the step and
 *  the teacher already answered it. Recorded comes first: a step the lesson recorded is the lesson's now, whatever is
 *  open. The count of learner entries is the screen's interim evidence; exact acknowledgment by request id is LS3's. */
export function judge(step: UnresolvedStep, view: LessonViewDto): UnresolvedState | "resolved" {
  if (learnerCount(view) > step.learnersBefore) return view.awaitingTeacher ? "recorded" : "resolved";
  if (step.kind !== "reply" && questionRef(step.kind, view) !== step.ref) return "moved_on";
  return "unconfirmed";
}

class LessonRecoveryStore {
  private steps = new Map<string, UnresolvedStep>();
  private slots = new Map<string, string>();
  private tickets = 0;
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  get = (lessonId: string | null | undefined): UnresolvedStep | null => (lessonId ? this.steps.get(lessonId) ?? null : null);

  /** Which view holds the lesson's slot for a step in flight (null: none). */
  reservedBy = (lessonId: string | null | undefined): string | null => (lessonId ? this.slots.get(lessonId) ?? null : null);

  /** A ticket taken when a lesson read starts: reads are ordered against unknown outcomes by it. */
  ticket(): number {
    this.tickets += 1;
    return this.tickets;
  }

  /** Reserve the lesson's slot for ``owner``'s step. Refused while another step is in flight, and while words are
   *  unresolved unless ``overUnresolved`` (Send again and Continue act on those words themselves). */
  reserve(lessonId: string, owner: string, overUnresolved = false): boolean {
    if (this.slots.has(lessonId) || (this.steps.has(lessonId) && !overUnresolved)) return false;
    this.slots.set(lessonId, owner);
    this.emit();
    return true;
  }

  release(lessonId: string, owner: string): void {
    if (this.slots.get(lessonId) !== owner) return;
    this.slots.delete(lessonId);
    this.emit();
  }

  /** Words whose step had an unknown outcome (again, after Send again): to be judged by the next read. */
  unresolved(step: Omit<UnresolvedStep, "since" | "state" | "judgedFrom">): void {
    this.steps.set(step.lessonId, { ...step, since: this.ticket(), state: "checking" });
    this.emit();
  }

  /** Words the sidecar refused before writing anything (LS2: the lesson lock): known not sent, offered back with Send
   *  again and Discard, never judged recorded by a later read (another window's step can add learner entries). */
  notSent(step: Omit<UnresolvedStep, "since" | "state" | "judgedFrom" | "reason">, reason: NotSentReason): void {
    this.steps.set(step.lessonId, { ...step, since: this.ticket(), state: "not_sent", reason });
    this.emit();
  }

  /** A lesson read that started at ``ticket``: if it is newer than the words' unknown outcome, it judges them for
   *  every view; recorded and already answered, they are resolved and dropped. Words known not sent change only when
   *  the question they answer moved on. */
  observe(view: LessonViewDto, ticket: number): void {
    const step = this.steps.get(view.lessonId);
    if (!step || ticket <= step.since) return;
    if (step.state === "not_sent") {
      if (step.kind === "reply" || questionRef(step.kind, view) === step.ref) return;
      this.steps.set(view.lessonId, { ...step, state: "moved_on", judgedFrom: {
        learners: learnerCount(view), awaitingTeacher: Boolean(view.awaitingTeacher), openRef: questionRef(step.kind, view) } });
      this.emit();
      return;
    }
    const state = judge(step, view);
    if (state === "resolved") {
      this.drop(view.lessonId);
      return;
    }
    this.steps.set(view.lessonId, { ...step, state, judgedFrom: {
      learners: learnerCount(view), awaitingTeacher: Boolean(view.awaitingTeacher), openRef: questionRef(step.kind, view) } });
    this.emit();
  }

  /** The words were confirmed accepted, or the learner discarded them. */
  drop(lessonId: string): void {
    if (this.steps.delete(lessonId)) this.emit();
  }

  /** Tests only: start from nothing. */
  clearAll(): void {
    this.steps.clear();
    this.slots.clear();
    this.emit();
  }

  private emit(): void {
    for (const listener of this.listeners) listener();
  }
}

/** The app's one store of lesson input slots and unresolved lesson words. */
export const lessonRecovery = new LessonRecoveryStore();
