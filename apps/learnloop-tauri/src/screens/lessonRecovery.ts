// A lesson's input slot and its unsent words (spec_lesson_steps_background_v1 §5.5; LS0, then LS3). One store for the
// app, in memory, keyed by lesson, shared by every view of the lesson (the lesson screen and any desk windows showing
// it). Since LS3 the lesson outbox (`lesson_inputs`) is the truth: every step carries a request id minted here before it
// is sent, and the words' standing is read from the outbox by that id, never guessed from the feed.
//
// The slot: a view reserves its lesson's slot before it sends a step the learner wrote (a reply, a prediction, a check
// or quick-question answer). While one view's step is in flight, or the lesson has unsent words, every view of that
// lesson holds its Send, Say it and Submit. The reservation ends on the step's answer; on an unknown outcome the words
// stay here, `checking`, until the outbox says what became of their id. So two unknown outcomes can never overwrite
// each other. (An opening has no lesson yet: the desks' host shares one opening turn among all views of it.)
//
// The words stand as their id stands (§5.5):
// * `checking`: the outcome was unknown; the outbox has not been read since.
// * `pending`: the outbox holds the input but nothing used it (or never received it): Send sends the **same** id.
// * `returned`: the outbox refused it (`disposition`); its words are kept there. Send sends a **new** id that
//   `replaces` it, bound to the lesson as it is now; Discard releases the old words.
// * `not_sent`: refused before anything was written (the lesson lock was busy or cannot be opened): Send again, same id.
// Journaled, done or settled: the lesson holds the words; they are dropped. Pending and returned words are in the
// outbox, so they come back after LearnLoop restarts (`restore`); words refused as busy were never written and are kept
// here only while LearnLoop stays open.
//
// Everything here is keyed by the vault as well as the lesson (the app sets the open vault, `setVault`): a copy of a
// vault holds the same lesson ids, and words or a reservation of one vault must never show, or be sent, in another. An
// asynchronous answer is filed under the vault its request was made in, never the one open when it arrives.
import type { LessonInputDto, LessonPendingInputDto, LessonTurnInput, LessonViewDto } from "../api/dto";

export type UnresolvedKind = "reply" | "prediction" | "check" | "probe";

/** Where unsent words stand, as the lesson outbox says (or `checking` until it has been read). */
export type UnresolvedState = "checking" | "pending" | "returned" | "not_sent";

/** Why words are known not sent (the sidecar's refusal codes; nothing reached the outbox). */
export type NotSentReason = "lesson_busy" | "lessons_unavailable" | "vault_unsettled";

export interface UnresolvedStep {
  /** The vault the words belong to (the open vault when they were sent). */
  vault: string;
  lessonId: string;
  /** The input as it was sent, its `requestId` included: a resend of a pending or not-sent input sends it as it is. */
  input: LessonTurnInput;
  text: string;
  kind: UnresolvedKind;
  /** The question the words answer: a check's or quick question's ref, a prediction's turn; null for a reply. */
  ref: string | null;
  /** Reads (and outbox reads) started before this ticket are older than the words' last outcome and judge nothing. */
  since: number;
  state: UnresolvedState;
  /** Set with `returned`: why the outbox refused the words. */
  disposition?: string | null;
  /** Set with `not_sent`: the refusal that kept the words out of the lesson. */
  reason?: NotSentReason;
}

/** Terminal states whose lesson row holds the words: nothing is left for the learner to act on. */
const HELD = new Set(["journaled", "done", "settled"]);

/** Crockford's base-32, as a ULID spells it. */
const ULID_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";

/** A new request id (a ULID: the time, then randomness), minted once per input before it is sent (§5.1). */
export function newRequestId(now: number = Date.now()): string {
  let time = "";
  let rest = now;
  for (let i = 0; i < 10; i += 1) {
    time = ULID_ALPHABET[rest % 32] + time;
    rest = Math.floor(rest / 32);
  }
  const bytes = new Uint8Array(16);
  try {
    crypto.getRandomValues(bytes);
  } catch {
    for (let i = 0; i < bytes.length; i += 1) bytes[i] = Math.floor(Math.random() * 256);
  }
  return `req_${time}${Array.from(bytes, (byte) => ULID_ALPHABET[byte % 32]).join("")}`;
}

/** The ref of the question a step answers, read from the view it was sent from. */
/** A pending or returned input as the outbox keeps it, rebuilt as the request it was: its id, its binding, its words
 *  and the input it replaces, exactly, so a resend under the same id is the same input (the outbox's identity). */
export function inputFromRow(row: LessonPendingInputDto): LessonTurnInput {
  const text = String(row.payload?.text ?? row.payload?.answer ?? "");
  return {
    action: row.action, lessonId: row.lessonId ?? undefined, requestId: row.requestId,
    ...(row.action === "reply" ? { text } : { answer: text }),
    ...(row.basedOnSeq !== null && row.basedOnSeq !== undefined ? { basedOnSeq: row.basedOnSeq } : {}),
    ...(row.replaces ? { replaces: row.replaces } : {}),
    ...(row.ref.checkRef ? { checkRef: String(row.ref.checkRef) } : {}),
    ...(row.ref.probeRef ? { probeRef: String(row.ref.probeRef) } : {}),
    ...(row.ref.predictionRef ? { predictionRef: String(row.ref.predictionRef) } : {}),
    ...(typeof row.payload?.tap === "number" ? { tap: row.payload.tap } : {}),
    ...(row.payload?.thinking ? { thinking: row.payload.thinking } : {}),
  };
}

export function questionRef(kind: UnresolvedKind, view: LessonViewDto | null | undefined): string | null {
  if (kind === "check") return view?.openCheck?.checkRef ?? null;
  if (kind === "probe") return view?.probe?.probeRef ?? null;
  if (kind === "prediction") return view?.openPrediction?.predictionRef ?? null;
  return null;
}

/** Whether unsent words can be sent again: pending or not-sent ones under their own id; a returned reply as a new input
 *  bound to the lesson as it is now (the learner has read what was new); never an answer written for a question that
 *  moved on (it would answer another), and nothing into a closed lesson. */
export function resendable(step: UnresolvedStep): boolean {
  if (step.state === "pending" || step.state === "not_sent") return true;
  return step.state === "returned" && step.kind === "reply" && step.disposition !== "lesson_closed";
}

const KINDS: Partial<Record<LessonTurnInput["action"], UnresolvedKind>> = {
  reply: "reply", answer_prediction: "prediction", answer_check: "check", answer_probe: "probe",
};

const key = (vault: string, lessonId: string): string => `${vault}\u0000${lessonId}`;

class LessonRecoveryStore {
  private steps = new Map<string, UnresolvedStep>();
  private slots = new Map<string, string>();
  private tickets = 0;
  private listeners = new Set<() => void>();
  private openVault = "";
  private vaultGeneration = 0;

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** The open vault (its root), set by the app as it opens one; "" outside it (tests, a screen on its own). */
  setVault(vault: string | null | undefined): void {
    const next = vault ?? "";
    if (next !== this.openVault) this.vaultGeneration += 1;
    this.openVault = next;
  }

  vault = (): string => this.openVault;

  /** Moves on every change of the open vault (to another, or to none while one is being opened): a lesson screen's
   *  late answer from before the change is not shown. */
  generation = (): number => this.vaultGeneration;

  get = (lessonId: string | null | undefined, vault: string = this.openVault): UnresolvedStep | null =>
    (lessonId ? this.steps.get(key(vault, lessonId)) ?? null : null);

  /** Which view holds the lesson's slot for a step in flight (null: none). */
  reservedBy = (lessonId: string | null | undefined, vault: string = this.openVault): string | null =>
    (lessonId ? this.slots.get(key(vault, lessonId)) ?? null : null);

  /** A ticket taken when a read starts: reads are ordered against outcomes by it. */
  ticket(): number {
    this.tickets += 1;
    return this.tickets;
  }

  /** Reserve the lesson's slot for `owner`'s step. Refused while another step is in flight, and while words are unsent
   *  unless `overUnresolved` (Send again and Continue act on those words themselves). */
  reserve(lessonId: string, owner: string, overUnresolved = false, vault: string = this.openVault): boolean {
    const at = key(vault, lessonId);
    if (this.slots.has(at) || (this.steps.has(at) && !overUnresolved)) return false;
    this.slots.set(at, owner);
    this.emit();
    return true;
  }

  release(lessonId: string, owner: string, vault: string = this.openVault): void {
    const at = key(vault, lessonId);
    if (this.slots.get(at) !== owner) return;
    this.slots.delete(at);
    this.emit();
  }

  /** Words whose step had an unknown outcome: `checking` until the outbox is read for their id. */
  unresolved(step: Omit<UnresolvedStep, "since" | "state">): void {
    this.set({ ...step, since: this.ticket(), state: "checking" });
  }

  /** Words the sidecar refused before writing anything (the lesson lock): kept, offered back with the same id. */
  notSent(step: Omit<UnresolvedStep, "since" | "state" | "reason">, reason: NotSentReason): void {
    this.set({ ...step, since: this.ticket(), state: "not_sent", reason });
  }

  /** Words the outbox returned (an answered refusal): kept there and here, until a replacement or a discard. */
  returned(step: Omit<UnresolvedStep, "since" | "state" | "disposition">, disposition: string): void {
    this.set({ ...step, since: this.ticket(), state: "returned", disposition });
  }

  /** What the outbox says of the lesson's unsent words' id, from a read that started at `ticket`. Held by the lesson:
   *  dropped. Returned: kept with why. Pending, or never received: `pending` (the same id may be sent). A step working
   *  on it now: still `checking`. Only the words' own id ever changes them. */
  reconcile(vault: string, lessonId: string, known: LessonInputDto[], ticket: number,
            running: Set<string> = new Set()): void {
    const step = this.steps.get(key(vault, lessonId));
    if (!step || ticket <= step.since || step.state === "not_sent") return;
    const found = known.find((entry) => entry.requestId === step.input.requestId);
    if (!found) return;
    if (found.state && HELD.has(found.state)) {
      this.drop(lessonId, step.input.requestId, vault);
      return;
    }
    if (found.state === "returned") {
      this.set({ ...step, state: "returned", disposition: found.disposition });
      return;
    }
    const state: UnresolvedState = running.has(found.requestId) ? "checking" : "pending";
    if (state !== step.state) this.set({ ...step, state });
  }

  /** After LearnLoop restarted (or another window sent them), the lesson's unsent words as the outbox keeps them: the
   *  oldest is shown when the lesson has none here. Skipped (`skip`): an answer whose own field shows its words back (a
   *  saved, ungraded answer, which Submit sends again under the same id). */
  restore(vault: string, lessonId: string, inputs: LessonPendingInputDto[], ticket: number,
          skip: (input: LessonPendingInputDto) => boolean = () => false): void {
    if (this.steps.has(key(vault, lessonId))) return;
    const row = inputs.find((entry) => entry.lessonId === lessonId && entry.lessonExists && KINDS[entry.action]
                            && !skip(entry));
    if (!row) return;
    const kind = KINDS[row.action] as UnresolvedKind;
    const text = String(row.payload?.text ?? row.payload?.answer ?? "");
    const ref = (row.ref.checkRef ?? row.ref.probeRef ?? row.ref.predictionRef ?? null) as string | null;
    const input: LessonTurnInput = { ...inputFromRow(row), lessonId };
    this.set({ vault, lessonId, input, text, kind, ref, since: ticket,
               state: row.state === "returned" ? "returned" : row.running ? "checking" : "pending",
               disposition: row.disposition });
  }

  /** The words reached a terminal state, or the learner discarded them. With `requestId`, only if they are still those
   *  words (another view may have replaced them meanwhile). */
  drop(lessonId: string, requestId?: string, vault: string = this.openVault): void {
    const step = this.steps.get(key(vault, lessonId));
    if (!step || (requestId && step.input.requestId !== requestId)) return;
    this.steps.delete(key(vault, lessonId));
    this.emit();
  }

  /** Tests only: start from nothing. */
  clearAll(): void {
    this.steps.clear();
    this.slots.clear();
    this.openVault = "";
    this.vaultGeneration = 0;
    this.emit();
  }

  private set(step: UnresolvedStep): void {
    this.steps.set(key(step.vault, step.lessonId), step);
    this.emit();
  }

  private emit(): void {
    for (const listener of this.listeners) listener();
  }
}

/** The app's one store of lesson input slots and unsent lesson words. */
export const lessonRecovery = new LessonRecoveryStore();
