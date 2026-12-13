// Reading a lesson-dependent label again when the learner comes back to the screen.
//
// Today's "has a new reply" row and the practice screen's "a new lesson reply covers this" line depend on whether the
// learner has had the lesson on screen since its last reply, which the lesson screen's activity intervals record. The
// lesson opens as an overlay, so the screen under it stays mounted and would keep a stale label. So the label is read
// again when a lesson over this screen closes, and when the window comes back to the foreground (a lesson can answer,
// or be read in another window, while this one is away).
//
// After a close the read waits for that lesson screen's last intervals to be delivered (`lessonActivityInFlight`):
// read earlier, the sidecar would not yet know the learner just had the lesson on screen, and the label would linger.
// A failed delivery ends the wait too (the label then stays until a later read, which is honest: nothing recorded
// the visit). Only the latest read is applied, so a slow earlier answer never overwrites a newer one; a failed read
// keeps what is on screen (the label is optional and never blocks the screen).
import { useCallback, useEffect, useRef } from "react";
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
  }
): void {
  const readRef = useRef(read);
  readRef.current = read;
  const applyRef = useRef(apply);
  applyRef.current = apply;
  const openRef = useRef(options.lessonOpen);
  openRef.current = options.lessonOpen;
  const latest = useRef(0);
  // Whether a lesson was open at the last render that changed it; null before the first.
  const wasOpen = useRef<boolean | null>(null);

  const readNow = useCallback(() => {
    const fetch = readRef.current;
    if (!fetch || openRef.current) return;
    latest.current += 1;
    const ticket = latest.current;
    fetch()
      .then((value) => { if (ticket === latest.current) applyRef.current(value); })
      .catch(() => undefined);
  }, []);

  const { lessonOpen, onMount } = options;
  useEffect(() => {
    const before = wasOpen.current;
    wasOpen.current = lessonOpen;
    if (lessonOpen) return;
    if (before === null) {
      if (onMount) readNow();
      return;
    }
    if (!before) return;
    // The lesson over this screen closed. Its screen's cleanup stops its activity tracker in this same commit, which
    // issues the last intervals (or queues them behind a send already on its way); looking one microtask later
    // makes sure that has happened whatever order React runs the cleanups in.
    let live = true;
    void Promise.resolve().then(() => {
      if (!live) return;
      const waiting = lessonActivityInFlight();
      if (!waiting) readNow();
      else void waiting.then(() => { if (live) readNow(); });
    });
    return () => { live = false; };
  }, [lessonOpen, onMount, readNow]);

  useEffect(() => {
    const back = () => {
      if (document.visibilityState !== "hidden") readNow();
    };
    window.addEventListener("focus", back);
    document.addEventListener("visibilitychange", back);
    return () => {
      window.removeEventListener("focus", back);
      document.removeEventListener("visibilitychange", back);
    };
  }, [readNow]);
}
