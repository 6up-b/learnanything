// Reading a lesson-dependent label again when the learner comes back to the screen.
//
// Today's "has a new reply" row and the practice screen's "a new lesson reply covers this" line depend on whether the
// learner has had the lesson on screen since its last reply, which the lesson screen's activity intervals record. The
// lesson opens as an overlay, so the screen under it stays mounted and would keep a stale label. So the label is read
// again when a lesson over this screen closes, and when the window comes back to the foreground (a lesson can answer,
// or be read in another window, while this one is away).
//
// Every return goes through one refresh. It first waits for any closed lesson screen's last intervals to be delivered
// (`lessonActivityInFlight`): read earlier, the sidecar would not yet know the learner just had the lesson on screen.
// Returns that arrive while it waits are covered by the read it is about to make (a window coming back fires both a
// focus and a visibility change: one read); one that arrives while the read is on its way gets one more read after
// it, since the read may predate what changed.
//
// From a return until a read succeeds the label is unknown (`unknown`), and the screen says nothing affirmative about a
// new reply meanwhile: the reply may have been read in another window, or a check begun since may now hold its lesson,
// and an invitation to read it then could turn that check into practice. A failed read leaves it unknown (the
// surrounding screen stays; only the claim is held back until a read succeeds). A result counts only for the screen
// state it was asked for: a newer serve (`generation`), a lesson opening, the read no longer applying, or the screen
// going away each make an outstanding read's answer stale, and it is dropped.
import { useCallback, useEffect, useRef, useState } from "react";
import { lessonActivityInFlight } from "../screens/lessonActivity";

export function useReadAgainOnReturn<T>(
  /** The read, or null when this screen has nothing to read (the label cannot belong on it). */
  read: (() => Promise<T>) | null,
  apply: (value: T) => void,
  options: {
    /** A lesson is open over this screen: nothing is read until it closes. */
    lessonOpen: boolean;
    /** Read on mount too (Today), or only on a return (the practice screen, whose serve carried the first answer). */
    onMount: boolean;
    /** Changes when the screen's own first answer is replaced (a newer serve): earlier reads no longer apply. */
    generation?: unknown;
  }
): { unknown: boolean } {
  const readRef = useRef(read);
  readRef.current = read;
  const applyRef = useRef(apply);
  applyRef.current = apply;
  const openRef = useRef(options.lessonOpen);
  openRef.current = options.lessonOpen;
  const onMountRef = useRef(options.onMount);
  const [unknown, setUnknown] = useState(false);
  // Bumped whenever an outstanding read's answer would no longer describe the screen.
  const era = useRef(0);
  const phase = useRef<"idle" | "waiting" | "reading">("idle");
  const again = useRef(false);

  const invalidate = useCallback(() => {
    era.current += 1;
    phase.current = "idle";
    again.current = false;
  }, []);

  const refresh = useCallback(() => {
    if (!readRef.current || openRef.current) return;
    setUnknown(true);
    // Waiting: the read that follows the wait covers this return too.
    if (phase.current === "waiting") return;
    // Reading: it may predate what this return brings, so one more read after it.
    if (phase.current === "reading") {
      again.current = true;
      return;
    }
    const mine = era.current;
    phase.current = "waiting";
    void (async () => {
      // One microtask: a lesson screen closing in this same commit stops its tracker in its cleanup, which issues its
      // last intervals; looking now finds them whatever order React runs the cleanups in.
      await Promise.resolve();
      const delivering = lessonActivityInFlight();
      if (delivering) await delivering;
      if (mine !== era.current) return;
      const fetch = readRef.current;
      if (!fetch || openRef.current) {
        phase.current = "idle";
        return;
      }
      phase.current = "reading";
      again.current = false;
      let value: T | undefined;
      let ok = false;
      try {
        value = await fetch();
        ok = true;
      } catch {
        // Stays unknown until a later read succeeds.
      }
      if (mine !== era.current) return;
      phase.current = "idle";
      if (ok) {
        applyRef.current(value as T);
        setUnknown(false);
      }
      if (again.current) {
        again.current = false;
        refresh();
      }
    })();
  }, []);

  // The mount's read (Today's first one); the screen going away drops whatever is still on its way.
  useEffect(() => {
    if (onMountRef.current) refresh();
    return invalidate;
  }, [refresh, invalidate]);

  const { lessonOpen, generation } = options;
  const wasOpen = useRef<boolean | null>(null);
  useEffect(() => {
    const before = wasOpen.current;
    wasOpen.current = lessonOpen;
    if (lessonOpen) {
      // Whatever is on its way describes the screen before the lesson; until it closes and is read again, nothing
      // affirmative is said.
      invalidate();
      setUnknown(true);
    } else if (before === true) {
      refresh();
    }
  }, [lessonOpen, invalidate, refresh]);

  const lastGeneration = useRef(generation);
  useEffect(() => {
    if (Object.is(lastGeneration.current, generation)) return;
    lastGeneration.current = generation;
    // A newer serve is itself the newest answer.
    invalidate();
    setUnknown(false);
  }, [generation, invalidate]);

  const reads = read !== null;
  useEffect(() => {
    if (reads) return;
    // Nothing to read here any more (the label cannot be on this screen): no answer on its way applies.
    invalidate();
    setUnknown(false);
  }, [reads, invalidate]);

  useEffect(() => {
    const back = () => {
      if (document.visibilityState !== "hidden") refresh();
    };
    window.addEventListener("focus", back);
    document.addEventListener("visibilitychange", back);
    return () => {
      window.removeEventListener("focus", back);
      document.removeEventListener("visibilitychange", back);
    };
  }, [refresh]);

  return { unknown };
}
