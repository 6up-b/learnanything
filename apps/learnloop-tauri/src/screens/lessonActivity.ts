// The lesson screen's activity intervals.
//
// The screen cuts its own time into intervals, each "in the foreground with
// input" or not, on its own clock, and sends them to lesson.activity at natural
// boundaries (before every lesson step, when the window hides, when the screen
// closes). Active time is the window visible and focused, with input (a key, a
// pointer, a scroll) at gaps shorter than the Reader's idle gap (VISIT_IDLE_MS,
// reused: no new constant); a longer gap is open but not active, from the last
// input on (as the Reader counts it). Only times and a yes/no are sent, never the
// learner's words. Logging never blocks the lesson: a failed send is kept and
// sent again with the next batch (the sidecar writes each (lesson, screen
// session, seq) once, so a batch it already took is never counted twice).
//
// Closing the screen ends new intervals, not sending: whatever is queued when a
// pending send completes is sent too, so the minutes up to the close arrive.
// What still fails after the close is handed, once, to the next tracker of this
// app session in the same vault (a new screen, the next send of one already
// open, or the close of one), which sends it beside its own intervals and keeps
// retrying it with its own sends; if it is still undelivered when that tracker
// stops too, it is dropped. One hand-over keeps the holding place to the
// leftovers of screens closed since the last live send, without a retry count or
// a timer. A screen's own intervals never wait behind another screen's leftover:
// before a lesson step the screen's own request is issued at once, so the step
// that closes a lesson follows its last intervals. Everything is sent only to the
// vault it was gathered in (app/vaultTransition.ts): a copied vault holds the
// same lesson ids, so a batch sent into the next vault would count there. An
// interval that never arrives (the app was closed or crashed, or the vault
// changed first) stays missing on the server, never filled in.
import { VISIT_IDLE_MS } from "./reader/useReaderVisit";
import type { LessonActivityIntervalDto } from "../api/dto";
import { onVaultActive, vaultKey } from "../app/vaultTransition";

export interface LessonActivityBatch {
  lessonId: string;
  intervals: LessonActivityIntervalDto[];
  occurredAt: string;
}

export interface LessonActivityTracker {
  /** The learner did something (a key, a pointer, a scroll). */
  input(): void;
  /** The window became foreground (visible and focused) or not. */
  foreground(on: boolean): void;
  /** Close the interval in progress (the next one continues it) and send everything pending. */
  flush(): void;
  /** Close the interval in progress and stop making intervals; everything queued is still sent. */
  stop(): void;
}

type Kind = "active" | "idle" | "hidden";

/** A closed screen's undelivered intervals, waiting for the next tracker. */
export interface HeldLessonActivity {
  /** The vault the intervals were gathered in (`vaultKey()` when the screen opened): the only one they go to. */
  vault: string | null;
  lessonId: string;
  intervals: LessonActivityIntervalDto[];
}

// Module-level so it outlives the screen that failed to send; it lasts as long
// as the app session (nothing goes to disk: a crash loses it, as it loses an
// interval in progress).
const heldAfterStop: HeldLessonActivity[] = [];

// The rounds of sends that carry closed screens' last intervals, while they are on their way. A screen that reads
// what these intervals decide (Today's "new reply", the practice screen's line) waits for them after a lesson screen
// closes: otherwise it could read before the close's last intervals arrive and keep saying "new" of a reply the
// learner just had on screen. Only closed screens' rounds: a screen still open sends again later anyway, and its
// pending send must not hold up a read for a lesson that closed.
const closingRounds = new Set<Promise<void>>();

/**
 * Settles once no closed lesson screen's last intervals are on their way (delivered or failed: a failed round ends,
 * its intervals held for a later screen), or null when none is now. A close issues its last intervals at once, or
 * queues them behind the send already pending in the same round, so called after a close it covers that screen.
 * It also settles when another vault is loaded: those intervals are never sent there, and whatever waits on them
 * belongs to the vault left. There is no other bound: a send that never answers is bounded by the desktop's own
 * request timeout, and a reader meanwhile only goes on holding back its label.
 */
export function lessonActivityInFlight(): Promise<void> | null {
  if (closingRounds.size === 0) return null;
  const here = vaultKey();
  let stopListening = () => {};
  const left = new Promise<void>((resolve) => {
    stopListening = onVaultActive((key) => { if (key !== here) resolve(); });
  });
  const delivered = Promise.all([...closingRounds]).then(() => undefined);
  return Promise.race([delivered, left]).finally(() => stopListening());
}

function newSessionId(): string {
  try {
    return crypto.randomUUID();
  } catch {
    return `lesson-screen-${Date.now()}-${Math.random().toString(36).slice(2)}`;
  }
}

export function createLessonActivity(options: {
  lessonId: string;
  send: (batch: LessonActivityBatch) => Promise<unknown>;
  now?: () => number;
  foreground?: boolean;
  screenSession?: string;
  /** Where a closed screen's undelivered intervals wait; the app session's own list unless given (tests). */
  held?: HeldLessonActivity[];
}): LessonActivityTracker {
  const now = options.now ?? (() => Date.now());
  const session = options.screenSession ?? newSessionId();
  const held = options.held ?? heldAfterStop;
  // The vault this screen's intervals belong to; they are sent only while it is the one selected.
  const vault = vaultKey();
  let seq = 0;
  let stopped = false;
  let sendingOwn = false;
  // This screen's round of sends now on its way (the last one started), so its close can say when it ends.
  let ownRound: Promise<void> = Promise.resolve();
  let sendingCarried = false;
  let pending: LessonActivityIntervalDto[] = [];
  // Other screens' leftovers this tracker took over: each is its own request (its own lesson and session).
  let carried: HeldLessonActivity[] = [];
  let start = now();
  let kind: Kind = options.foreground === false ? "hidden" : "active";
  let lastInput = start;

  function emit(from: number, to: number, foreground: boolean): void {
    if (to <= from) return;
    seq += 1;
    pending.push({ screenSession: session, seq, startedAt: new Date(from).toISOString(),
                   endedAt: new Date(to).toISOString(), foreground });
  }

  /** An active stretch with no input for the idle gap ended at its last input; from there it is idle. */
  function settle(at: number): void {
    if (kind === "active" && at - lastInput >= VISIT_IDLE_MS) {
      const last = Math.max(start, lastInput);
      emit(start, last, true);
      start = last;
      kind = "idle";
    }
  }

  /** Close the interval in progress at `at`; the next one starts there with the same kind. */
  function cut(at: number): void {
    emit(start, at, kind === "active");
    start = at;
  }

  /** The vault selected now is the one these intervals were gathered in (never while a selection is on its way). */
  function inVault(gatheredIn: string | null): boolean {
    return gatheredIn !== null && vaultKey() === gatheredIn;
  }

  /**
   * Take over what closed screens left in this vault. A leftover of another vault is dropped: the app has moved away
   * from it, and keeping it for a return would let the list outlast live sends. Nothing is taken (or dropped) while
   * a selection is on its way, and a stopped tracker takes nothing, so nothing is handed over twice.
   */
  function adopt(): void {
    if (stopped || held.length === 0 || !inVault(vault)) return;
    for (const leftover of held.splice(0)) if (leftover.vault === vault) carried.push(leftover);
  }

  function deliver(lessonId: string, intervals: LessonActivityIntervalDto[]): Promise<unknown> {
    return Promise.resolve(options.send({ lessonId, intervals, occurredAt: new Date(now()).toISOString() }));
  }

  /**
   * This screen's own intervals, one request at a time, including what is queued while one is on its way and after
   * stop(), so a close during a pending send still sends its last intervals. The first request goes out synchronously
   * (an async function runs to its first await), so a caller that flushes and then sends a lesson step has issued
   * the intervals first. After a failure the round ends: later intervals wait behind the failed ones (in order), and
   * a sidecar that is down is not asked again until the next round.
   */
  async function drainOwn(): Promise<void> {
    while (pending.length > 0 && inVault(vault)) {
      const batch = pending;
      pending = [];
      try {
        await deliver(options.lessonId, batch);
      } catch {
        // Kept, in order, for the next round: a resend the sidecar already took writes nothing.
        pending = [...batch, ...pending];
        break;
      }
    }
    // No await from the loop's end to here: a stop() cannot slip in between, so nothing is left unsent and unheld.
    sendingOwn = false;
    if (stopped && pending.length > 0) {
      held.push({ vault, lessonId: options.lessonId, intervals: pending });
      pending = [];
    }
  }

  /**
   * Other screens' leftovers, in a lane of their own so they never hold up this screen's requests; each is tried at
   * most once per round, and one that fails (its lesson may be refused) does not stop the others.
   */
  async function drainCarried(): Promise<void> {
    const failed: HeldLessonActivity[] = [];
    for (;;) {
      adopt();
      const other = carried.shift();
      if (!other) break;
      // The vault changed since it was taken over: never into the next vault.
      if (!inVault(other.vault)) continue;
      try {
        await deliver(other.lessonId, other.intervals);
      } catch {
        failed.push(other);
      }
    }
    sendingCarried = false;
    // Taken over once already: dropped at stop rather than passed on again, which keeps the holding place bounded.
    carried = stopped ? [] : [...failed, ...carried];
  }

  function send(): void {
    // This screen's own request first, so it is never issued after a leftover's.
    if (!sendingOwn && pending.length > 0) {
      sendingOwn = true;
      ownRound = drainOwn();
    }
    // A lane already running sends whatever is queued now before it ends (unless its send failed in this round).
    adopt();
    if (!sendingCarried && carried.length > 0) {
      sendingCarried = true;
      void drainCarried();
    }
  }

  adopt();

  return {
    input() {
      if (stopped) return;
      const at = now();
      settle(at);
      if (kind === "idle") {
        cut(at);
        kind = "active";
      }
      if (kind === "active") lastInput = at;
    },
    foreground(on: boolean) {
      if (stopped) return;
      const at = now();
      settle(at);
      if (on && kind === "hidden") {
        cut(at);
        kind = "active";
        lastInput = at;
      } else if (!on && kind !== "hidden") {
        cut(at);
        kind = "hidden";
        send();
      }
    },
    flush() {
      if (stopped) return;
      const at = now();
      settle(at);
      cut(at);
      send();
    },
    stop() {
      if (stopped) return;
      const at = now();
      settle(at);
      cut(at);
      // A leftover that arrived after this screen opened is still taken over by its close, its last chance to send.
      adopt();
      stopped = true;
      send();
      // The round now on its way carries the last intervals (started here, or already running and sending what was
      // queued before it ends); readers waiting on the close wait for it.
      if (sendingOwn) {
        const round = ownRound;
        closingRounds.add(round);
        const done = () => { closingRounds.delete(round); };
        void round.then(done, done);
      }
    },
  };
}
