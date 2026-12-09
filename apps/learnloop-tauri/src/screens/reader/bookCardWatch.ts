// The library's cards, kept current for every source window that says something about its book's questions.
//
// Each window's line ("being got ready for questions", "3 questions … are ready") is read from the book's card in the
// shared library entry that Today and the shelf read too. Two things keep that card current, both shared by every
// window on screen, so two windows never cost two reads:
//
// - While some window's book has work under way, one poller reads the library at the pace the Reader reads a book's
//   readiness. Its reads go through the query cache's one in-flight request, so a read already running (Today's, the
//   shelf's) is joined, not repeated. A read that fails is tried again after a growing pause (the client poller's own
//   backoff), and the windows say the check failed instead of showing a waiting line nobody can vouch for. While the
//   document is hidden nothing is read; the poll resumes when it is shown.
// - After something the learner did that can change a card (reading progress that queued questions, an answer), one
//   read now, if any window is watching: that is how a line starts for a book that had nothing under way, and how a
//   ready count keeps up with the questions answered.
//
// A library read is not a cheap per-book status call (the sidecar may load applied builds and start owed work on it),
// which is why nothing here reads while no window needs it.
import { useEffect, useSyncExternalStore } from "react";
import { api } from "../../api/client";
import { Poller } from "../../api/poller";
import { getOrFetch, type QueryKey } from "../../api/queryCache";
import { TAG } from "../../api/queryTags";
import { subscribeBookCardsStale } from "../../queueEvents";

/** How often the Reader reads a book's card while something about it is on its way: its text (the preparing view),
 *  and its questions in the open Reader. The shelf reads its cards at the same pace while one works. */
export const READINESS_POLL_MS = 3000;

const LIBRARY_KEY: QueryKey = ["get_source_library"];
const POLL_KEY = "book-cards";
/** The poll's owner: the document, paused while it is hidden. */
const DOCUMENT_OWNER = "document";

const poller = new Poller({ tickMs: READINESS_POLL_MS });

function readCards(): Promise<unknown> {
  return getOrFetch(LIBRARY_KEY, () => api.getSourceLibrary(), { tags: [TAG.sources], force: true });
}

// What the windows show: whether the last read of the cards failed.
let failed = false;
const listeners = new Set<() => void>();
function setFailed(value: boolean): void {
  if (failed === value) return;
  failed = value;
  for (const listener of listeners) listener();
}

let watchers = 0;
let stopShared: (() => void) | null = null;

function onVisibility(): void {
  poller.setOwnerPaused(DOCUMENT_OWNER, document.hidden);
}

function readNow(): void {
  void readCards().then(() => setFailed(false), () => setFailed(true));
}

/** The first watcher starts what every window shares (the stale signal, the visibility); the last stops it. */
function watch(): () => void {
  watchers += 1;
  if (watchers === 1) {
    onVisibility();
    document.addEventListener("visibilitychange", onVisibility);
    const unsubscribe = subscribeBookCardsStale(readNow);
    stopShared = () => {
      document.removeEventListener("visibilitychange", onVisibility);
      unsubscribe();
    };
  }
  return () => {
    watchers -= 1;
    if (watchers > 0) return;
    stopShared?.();
    stopShared = null;
    setFailed(false);
  };
}

/**
 * A source window's share of the watch: `live` while it is on screen with a book open, `waiting` while that book's
 * questions are on their way. Returns whether the last read of the cards failed.
 */
export function useBookCardWatch(live: boolean, waiting: boolean): { failed: boolean } {
  useEffect(() => (live ? watch() : undefined), [live]);
  useEffect(() => {
    if (!live || !waiting) return undefined;
    return poller.register({
      key: POLL_KEY,
      owner: DOCUMENT_OWNER,
      request: readCards,
      onResult: () => setFailed(false),
      onError: () => setFailed(true),
    });
  }, [live, waiting]);
  const shownFailed = useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => failed,
  );
  return { failed: live && shownFailed };
}
