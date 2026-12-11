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
// app session (a new screen, or the next send of one already open), which sends
// it first and keeps retrying it with its own sends; if it is still undelivered
// when that tracker stops too, it is dropped. One hand-over keeps the holding
// place to the leftovers of screens closed since the last live send, without a
// retry count or a timer. An interval that never arrives (the app was closed or
// crashed) stays missing on the server, never filled in.
import { VISIT_IDLE_MS } from "./reader/useReaderVisit";
import type { LessonActivityIntervalDto } from "../api/dto";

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
  lessonId: string;
  intervals: LessonActivityIntervalDto[];
}

// Module-level so it outlives the screen that failed to send; it lasts as long
// as the app session (nothing goes to disk: a crash loses it, as it loses an
// interval in progress).
const heldAfterStop: HeldLessonActivity[] = [];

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
  let seq = 0;
  let stopped = false;
  let sending = false;
  let pending: LessonActivityIntervalDto[] = [];
  // Other screens' leftovers this tracker took over: each is its own request (its own lesson and session), sent
  // before this screen's intervals.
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

  /** Take over what closed screens left; a stopped tracker takes nothing, so nothing is handed over twice. */
  function adopt(): void {
    if (!stopped && held.length > 0) carried.push(...held.splice(0));
  }

  function deliver(lessonId: string, intervals: LessonActivityIntervalDto[]): Promise<unknown> {
    return Promise.resolve(options.send({ lessonId, intervals, occurredAt: new Date(now()).toISOString() }));
  }

  /**
   * One round: every queued request is tried at most once, including what is queued while the round runs, so a
   * close during a pending send still sends its last intervals. A failed request is not tried again in the same
   * round (a sidecar that is down is not hammered); it waits for the next round, or is held if the tracker stopped.
   */
  async function drain(): Promise<void> {
    const failed: HeldLessonActivity[] = [];
    let ownFailed = false;
    for (;;) {
      adopt();
      const other = carried.shift();
      if (other) {
        try {
          await deliver(other.lessonId, other.intervals);
        } catch {
          // Another screen's leftover fails on its own (its lesson may be refused); this screen's go on.
          failed.push(other);
        }
        continue;
      }
      // After a failure this screen's later intervals wait behind the failed ones, so they stay in order.
      if (ownFailed || pending.length === 0) break;
      const batch = pending;
      pending = [];
      try {
        await deliver(options.lessonId, batch);
      } catch {
        // Kept, in order, for the next round: a resend the sidecar already took writes nothing.
        pending = [...batch, ...pending];
        ownFailed = true;
      }
    }
    // No await from the loop's end to here: a stop() cannot slip in between, so nothing is left unsent and unheld.
    sending = false;
    if (stopped) {
      // Taken over once already: dropped rather than passed on again, which keeps the holding place bounded.
      carried = [];
      if (pending.length > 0) held.push({ lessonId: options.lessonId, intervals: pending });
      pending = [];
    } else {
      carried = [...failed, ...carried];
    }
  }

  function send(): void {
    // A round already running sends whatever is queued now before it ends (unless this screen's send already
    // failed in it: then the new intervals wait behind the failed ones for the next round, or the hand-over).
    if (sending) return;
    sending = true;
    void drain();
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
      stopped = true;
      send();
    },
  };
}
