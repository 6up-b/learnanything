// The read generation of an inline check's veiled book reads: which word of the server's on what a book read may send
// is current. Each recorded opening and the check's close start a new one, in the same synchronous step as the state
// change, before any window reads again. A veiled read (a book's render view, its original's blocks) carries the
// generation in its cache key and is stamped with it when sent; a reply from an older generation is replaced by one
// read at the current one, so a passage held before an opening is never shown as held after it (nor the reverse).
let current = 0;

/** The current generation. */
export function readGeneration(): number {
  return current;
}

/** A new generation (the check store calls this; nothing else should). */
export function advanceReadGeneration(): number {
  current += 1;
  return current;
}

/** `key` under the current generation: how a veiled read is cached, and how a reader of that entry names it. */
export function generationKey<K extends readonly unknown[]>(key: K): K {
  return [...key, { readGeneration: current }] as unknown as K;
}
