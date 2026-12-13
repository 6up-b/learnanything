// Reading the question screen's "a new lesson reply covers this" answer again when the phone comes back to the
// foreground.
//
// The serve carries the first answer. While the phone is away the learner may have read the reply on the desktop (so
// it is no longer new), a lesson may have answered (so it became new), or a check may have begun on its topic (so its
// lesson is held and nothing may be said). So the answer is read again on every return, through a read that serves
// nothing (`practice.lesson_reply_line`), never by serving the question again.
//
// The desktop's rules, without its wait for a closed lesson screen's last intervals (the phone has no lesson screen
// and records none):
// - One refresh per return. Events of the same return (a page coming back fires a visibility change and a focus) are
//   covered by one read; a return while the read is on its way gets one more read after it, since the read may
//   predate what changed.
// - From a return until a read succeeds the answer is unknown (`unknown`), and the screen says nothing affirmative
//   meanwhile. A failed read (the transport, or the host saying it could not read it) leaves it unknown.
// - An answer counts only for the serve it was asked for: a newer serve (`generation`), the read no longer applying,
//   or the screen going away drop an outstanding read's answer.
import { useCallback, useEffect, useRef, useState } from "react";

export function useLessonReplyOnReturn<T>(
  /** The read, or null when the line cannot belong on this screen. */
  read: (() => Promise<T>) | null,
  apply: (value: T) => void,
  /** Changes when the serve is replaced: earlier reads no longer apply. */
  generation: unknown
): { unknown: boolean } {
  const readRef = useRef(read);
  readRef.current = read;
  const applyRef = useRef(apply);
  applyRef.current = apply;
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
    if (!readRef.current) return;
    setUnknown(true);
    // About to read: that read covers this return too.
    if (phase.current === "waiting") return;
    // Reading: it may predate what this return brings, so one more read after it.
    if (phase.current === "reading") {
      again.current = true;
      return;
    }
    const mine = era.current;
    phase.current = "waiting";
    void (async () => {
      // One microtask, so the other events of this same return join this read.
      await Promise.resolve();
      if (mine !== era.current) return;
      const fetch = readRef.current;
      if (!fetch) {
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

  // The screen going away drops whatever is still on its way.
  useEffect(() => invalidate, [invalidate]);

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
    // Nothing to read here any more: no answer on its way applies.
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
