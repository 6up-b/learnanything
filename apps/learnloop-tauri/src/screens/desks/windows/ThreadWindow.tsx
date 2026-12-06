// A thread window (spec §7.8): one Reader thread, its root question and every follow-up under it, read from
// the source's ask history. A thread names only its root exchange; the window's view carries the reading it
// was asked in (set when it is opened from the companion or a search), without which it says where to find it.
import { useEffect, useState } from "react";
import { api } from "../../../api/client";
import type { ReaderAskHistoryExchangeDto, TutorCitationDto } from "../../../api/dto";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { FitMath } from "../fitMath";
import { useWindowPaused } from "../lifecycle";

/** The exchanges of the thread `rootExchangeId` belongs to, in the order they were asked. */
export function threadExchanges(exchanges: ReaderAskHistoryExchangeDto[], rootExchangeId: string): ReaderAskHistoryExchangeDto[] {
  const byId = new Map(exchanges.map((exchange) => [exchange.eventId, exchange]));
  const rootOf = (exchange: ReaderAskHistoryExchangeDto): string => {
    let current = exchange;
    for (let step = 0; step < 64 && current.parentExchangeId && byId.has(current.parentExchangeId); step += 1) {
      current = byId.get(current.parentExchangeId) as ReaderAskHistoryExchangeDto;
    }
    return current.eventId;
  };
  // The ref may name any exchange of the thread (a follow-up opened from the companion): its root is the thread's.
  const named = byId.get(rootExchangeId);
  const root = named ? rootOf(named) : rootExchangeId;
  return exchanges.filter((exchange) => rootOf(exchange) === root);
}

/** What a thread window says while a check holds its exchanges (the server sends their places, not their words). */
export const THREAD_CLOSED_WORDS = "closed while you answer · back when you answer";

export function ThreadWindow({ rootExchangeId, extractionId, onOpenClaim, readEpoch = 0 }: {
  rootExchangeId: string;
  extractionId: string | null;
  onOpenClaim: (citation: TutorCitationDto) => void;
  /** The check's read epoch: when it moves (a begin, an opening, the answer) the thread is read again. */
  readEpoch?: number;
}) {
  const paused = useWindowPaused();
  const [exchanges, setExchanges] = useState<ReaderAskHistoryExchangeDto[] | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [readAt, setReadAt] = useState(readEpoch);
  if (readAt !== readEpoch) {
    // Read again (also after a failure): what was read under a check's veil, or before it, never stays.
    setReadAt(readEpoch);
    setExchanges(null);
    setFailure(null);
  }
  useEffect(() => {
    // A preview or a hidden window reads nothing; it reads once it is shown.
    if (!extractionId || paused || exchanges !== null || failure !== null) return;
    let live = true;
    api.readerAskHistory(extractionId).then(
      (found) => {
        if (live) setExchanges(threadExchanges(found.exchanges, rootExchangeId));
      },
      (error: unknown) => {
        if (live) setFailure(error && typeof error === "object" && "message" in error ? String((error as { message: unknown }).message) : String(error));
      },
    );
    return () => {
      live = false;
    };
  }, [extractionId, rootExchangeId, paused, exchanges, failure, readAt]);

  if (!extractionId) {
    return <div className="desk-panel desk-quiet">This conversation can’t open here. Look for it in the companion’s History.</div>;
  }
  if (failure) return <div className="desk-panel desk-quiet">Couldn’t load this conversation. Reopen it or look in the companion’s History.</div>;
  if (exchanges === null) return <div className="desk-panel desk-quiet">◐ Loading replies…</div>;
  if (exchanges.length === 0) return <div className="desk-panel desk-quiet">No replies to show here. Look in the companion’s History.</div>;
  return (
    <div className="desk-thread" data-thread-window={rootExchangeId}>
      {exchanges.map((exchange) => exchange.checkHidden ? (
        // A check holds this exchange: its place in the thread, no words (and no empty bubbles).
        <div key={exchange.eventId} className="exchange desk-quiet" data-check-closed="">{THREAD_CLOSED_WORDS}</div>
      ) : (
        <div key={exchange.eventId} className="exchange">
          <div className="bub you"><span className="who">› you{exchange.createdAt ? ` · ${new Date(exchange.createdAt).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}` : ""}</span><p>{exchange.questionMd}</p></div>
          <div className="bub ai">
            <span className="who">◇ LearnLoop</span>
            <FitMath className="md"><MarkdownMath value={exchange.answerMd} /></FitMath>
            {exchange.citations.length ? (
              <div className="claims">
                {exchange.citations.map((citation, index) => (
                  <button key={index} type="button" className="claim" onClick={() => onOpenClaim(citation)}>§ {citation.label ?? "the passage"} ↗</button>
                ))}
              </div>
            ) : null}
          </div>
        </div>
      ))}
    </div>
  );
}
