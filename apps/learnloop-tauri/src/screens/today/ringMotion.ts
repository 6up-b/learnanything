// The Calm Daily Rings move only when the learner did something since they last looked (owner, 2026-12-07): each
// ring remembers, per day and on this device, the progress last shown, and on the next showing its arc runs from
// that value to the current one (about 700 ms, ease-out). A ring that has just closed glows once and its line then
// says "closed". Nothing moves when nothing changed, the first showing of a day moves nothing (there is no "last
// seen" to run from), and under prefers-reduced-motion nothing moves at all. No animation loops.
import { useEffect, useMemo, useState } from "react";
import { reducedMotion } from "../../components/Waiting";

export type RingKey = "showUp" | "activeRecall" | "readingSynthesis";
export const RING_KEYS: readonly RingKey[] = ["showUp", "activeRecall", "readingSynthesis"];
export type RingProgress = Record<RingKey, number>;

/** How long an arc takes to run from the last-seen progress to today's. */
export const RING_MOTION_MS = 700;
/** Ease-out: fast at first, settling into place. */
export const RING_EASING = "cubic-bezier(0.22, 1, 0.36, 1)";
/** localStorage keys, one per day: `learnloop.today.rings-seen.<YYYY-MM-DD>`. Older days' keys are removed. */
export const RINGS_SEEN_PREFIX = "learnloop.today.rings-seen.";

export interface RingMotion {
  /** The progress the arc starts from (the last seen) and the one it ends on (now). Equal when it does not move. */
  from: number;
  to: number;
  moving: boolean;
  /** It reached closed since last seen: one glow, then its line says "closed". */
  justClosed: boolean;
}

function storage(): Storage | null {
  try {
    return typeof window !== "undefined" ? window.localStorage : null;
  } catch {
    return null;
  }
}

function clamp(value: number): number {
  return Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : 0;
}

/** The progress last shown on `day` on this device, or null when the rings were not shown yet that day. */
export function readSeen(day: string): RingProgress | null {
  const store = storage();
  if (!store || !day) return null;
  try {
    const raw = store.getItem(RINGS_SEEN_PREFIX + day);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<Record<RingKey, unknown>>;
    const out = {} as RingProgress;
    for (const key of RING_KEYS) {
      const value = parsed[key];
      if (typeof value !== "number") return null;
      out[key] = clamp(value);
    }
    return out;
  } catch {
    return null;
  }
}

/** Remember what was shown on `day`, and forget other days' (only today's last-seen is ever read). */
export function writeSeen(day: string, progress: RingProgress): void {
  const store = storage();
  if (!store || !day) return;
  try {
    for (let index = (typeof store.key === "function" ? store.length : 0) - 1; index >= 0; index -= 1) {
      const key = store.key(index);
      if (key && key.startsWith(RINGS_SEEN_PREFIX) && key !== RINGS_SEEN_PREFIX + day) store.removeItem(key);
    }
    store.setItem(RINGS_SEEN_PREFIX + day, JSON.stringify(progress));
  } catch {
    /* a full or blocked storage only costs the next showing its motion */
  }
}

/** Each ring's run: from the last seen to now when it grew; still otherwise (and always under reduced motion). */
export function planMotion(seen: RingProgress | null, now: RingProgress, still: boolean): Record<RingKey, RingMotion> {
  const out = {} as Record<RingKey, RingMotion>;
  for (const key of RING_KEYS) {
    const to = clamp(now[key]);
    const from = seen ? clamp(seen[key]) : to;
    const moving = !still && seen !== null && to > from + 1e-6;
    out[key] = { from: moving ? from : to, to, moving, justClosed: moving && from < 1 && to >= 1 };
  }
  return out;
}

export type RingPhase = "from" | "to" | "settled";

function nextFrame(run: () => void): () => void {
  if (typeof window !== "undefined" && typeof window.requestAnimationFrame === "function") {
    // Two frames: the first paints the arc where it was last seen, the second starts the transition from there.
    let inner = 0;
    const outer = window.requestAnimationFrame(() => {
      inner = window.requestAnimationFrame(run);
    });
    return () => {
      window.cancelAnimationFrame(outer);
      if (inner) window.cancelAnimationFrame(inner);
    };
  }
  const timer = setTimeout(run, 16);
  return () => clearTimeout(timer);
}

/** The rings' motion for `day` at `now`, and where in it they are: "from" (drawn at the last seen), "to" (running to
 *  now) and "settled" (arrived; a just-closed ring glows and its line says "closed"). What is shown is remembered as
 *  seen as soon as it is shown, so leaving and coming back does not replay it. */
export function useRingMotion(day: string, now: RingProgress): { motion: Record<RingKey, RingMotion>; phase: RingPhase } {
  const signature = `${day}|${RING_KEYS.map((key) => clamp(now[key]).toFixed(4)).join("|")}`;
  // Read once per signature, before what is shown is written back below.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const motion = useMemo(() => planMotion(readSeen(day), now, reducedMotion()), [signature]);
  const anyMoving = RING_KEYS.some((key) => motion[key].moving);
  const [state, setState] = useState<{ signature: string; phase: RingPhase }>({ signature, phase: anyMoving ? "from" : "settled" });

  useEffect(() => {
    writeSeen(day, { showUp: clamp(now.showUp), activeRecall: clamp(now.activeRecall), readingSynthesis: clamp(now.readingSynthesis) });
    if (!anyMoving) {
      setState({ signature, phase: "settled" });
      return;
    }
    setState({ signature, phase: "from" });
    let settle: ReturnType<typeof setTimeout> | undefined;
    const cancel = nextFrame(() => {
      setState({ signature, phase: "to" });
      settle = setTimeout(() => setState({ signature, phase: "settled" }), RING_MOTION_MS);
    });
    return () => {
      cancel();
      if (settle !== undefined) clearTimeout(settle);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [signature]);

  const phase: RingPhase = state.signature === signature ? state.phase : anyMoving ? "from" : "settled";
  return { motion, phase };
}
