// The check's read generation: which word of the server's on what a desk read may send is current. An inline check's
// begin (or its recovery after a restart), each recorded opening and its close each start a new generation, set in
// the same synchronous step as the state change, before any window can fetch. A protected read carries the generation
// in its cache key and is stamped with it when sent; a completion from an older generation is discarded and replaced
// by one fetch at the current one, so nothing read under an earlier word (whole before a begin, veiled before a
// release) is ever shown under a later one.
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

/** `key` under the current generation: how a protected read is cached (``cachedSourceRead``), and how a reader of
 *  that cache entry (a peek, an invalidation) names it. */
export function generationKey<K extends readonly unknown[]>(key: K): K {
  return [...key, { readGeneration: current }] as unknown as K;
}
