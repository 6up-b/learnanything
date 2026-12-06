import { getOrFetch, type QueryKey, type QueryTag } from "../../api/queryCache";
import { generationKey, readGeneration } from "../../api/readGeneration";
import { readerTag } from "../../api/queryTags";

// Per-source reads the Reader opens imperatively (render view, guide plan,
// progress, PDF/watch manifests, ask history, annotations) go through the
// query cache with a freshness window instead of a hook: openSource is a
// sequence with side effects, not a render-time subscription. Reader mutation
// wrappers invalidate the `reader:<sourceId>` tag, so a re-read after a
// mutation always fetches; within the window a re-open (returning to this
// tab) is served from memory.
export const READER_CACHE_MS = 10 * 60_000;

export interface SourceReadOptions {
  /** Learner or vault state the read depends on besides its source. */
  readonly tags?: readonly QueryTag[];
  /** Fetch even when the cached result is still fresh. */
  readonly force?: boolean;
}

/** The reads an inline check's door veils per passage (a book's render view, its original's blocks). */
const VEILED_READS: ReadonlySet<string> = new Set(["reader_render_view", "reader_pdf_view"]);

export function cachedSourceRead<T>(
  sourceId: string,
  key: QueryKey,
  fetcher: () => Promise<T>,
  options: SourceReadOptions = {}
): Promise<T> {
  const fetchOptions = { tags: [readerTag(sourceId), ...(options.tags ?? [])], staleAfterMs: READER_CACHE_MS, force: options.force };
  if (!VEILED_READS.has(key[0])) return getOrFetch(key, fetcher, fetchOptions);
  // A veiled read is kept per read generation (an opening or a check's close starts a new one): one read under an
  // earlier word is never served under a later one, cached or still in flight; one that lands after the generation
  // moved is replaced by a read at the current generation.
  const generation = readGeneration();
  return getOrFetch(generationKey(key), fetcher, fetchOptions)
    .then((result) => (readGeneration() === generation ? result : cachedSourceRead(sourceId, key, fetcher, options)));
}
