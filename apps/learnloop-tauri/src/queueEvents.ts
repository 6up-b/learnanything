import { invalidate } from "./api/queryCache";
import { TAG } from "./api/queryTags";

const QUEUE_CHANGED_EVENT = "learnloop:queue-changed";

/**
 * Broadcast that the practice queue (or something feeding it) changed. Cached
 * queue reads are marked stale first, so screens reading through the query
 * cache refetch, then the legacy window listeners run.
 */
export function notifyQueueChanged(): void {
  invalidate({ tags: [TAG.queue] });
  window.dispatchEvent(new Event(QUEUE_CHANGED_EVENT));
}

export function subscribeQueueChanged(listener: () => void): () => void {
  window.addEventListener(QUEUE_CHANGED_EVENT, listener);
  return () => window.removeEventListener(QUEUE_CHANGED_EVENT, listener);
}

const BOOK_CARDS_STALE_EVENT = "learnloop:book-cards-stale";

/**
 * Something the learner did may have changed a book's card (reading progress that queued its questions, an answer
 * given): a window saying how that book's questions are coming along reads the cards again. Nothing is invalidated
 * here, so no screen that is not watching a book reads the whole library for it.
 */
export function notifyBookCardsStale(): void {
  window.dispatchEvent(new Event(BOOK_CARDS_STALE_EVENT));
}

export function subscribeBookCardsStale(listener: () => void): () => void {
  window.addEventListener(BOOK_CARDS_STALE_EVENT, listener);
  return () => window.removeEventListener(BOOK_CARDS_STALE_EVENT, listener);
}
