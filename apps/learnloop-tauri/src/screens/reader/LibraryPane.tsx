// The comparing posture (reader workbench RW4a; UX §3.1, §4.5, W9): the
// library answer beside the open source, at half the window, resizable and
// remembered on this device (never under 480 px). Ctrl+Shift+F opens it with
// an ask box (the learner's key, so the box may take focus); Esc peels one
// layer (the peek, then the posture). The source keeps its place.
// Reader CA4 (`libraryAsk.compareByPoint`): below the app's 1,040 px
// breakpoint the posture stacks (`stacked`: the comparison above the book, as
// UX §3.1 asks), and a resized window re-clamps the remembered width; off, the
// pane is RW4a's (side by side, its width computed once at mount).
// Owner, Dec 7: on the desks the posture lives inside a window far narrower
// than the app, so it measures the row it shares with the book (`rowWidth`),
// not the app window: a row too narrow for both columns always stacks, and the
// split never takes more than the row leaves the book.
import { useEffect, useRef, useState, type RefObject } from "react";
import type { LibraryHitDto, ProposedItemDto } from "../../api/dto";
import { COLOR, FONT_MONO } from "../../components/term";
import { MIN_SOURCE_WIDTH, MIN_WORKBENCH_WIDTH, SPLIT_STEP, clampSplitWidth, isNarrow } from "../workbench/splitWidth";
import { LibraryAnswer, type ExplorableOutcome, type LibraryExercisesProps } from "./LibraryAnswer";
import { LIBRARY_COPY, type LibraryAskController } from "./useLibraryAsk";
import { screenLeavesKey } from "../../app/keymap";
import { useListenerHub } from "../desks/lifecycle";

const WIDTH_KEY = "ll.library.splitWidth";

function readWidth(): number | null {
  try {
    const value = Number(window.localStorage.getItem(WIDTH_KEY) ?? Number.NaN);
    return Number.isFinite(value) ? value : null;
  } catch {
    return null;
  }
}

function writeWidth(width: number): void {
  try {
    window.localStorage.setItem(WIDTH_KEY, String(width));
  } catch {
    /* a per-device preference; the pane works without it */
  }
}

/** The width of the row the posture shares with the book, re-read as it resizes; null until measured or
 *  where there is no ResizeObserver (the app window's width stands in then). */
export function useRowWidth(ref: RefObject<HTMLElement | null>, enabled: boolean): number | null {
  const [width, setWidth] = useState<number | null>(null);
  useEffect(() => {
    const row = ref.current;
    if (!enabled || !row || typeof ResizeObserver === "undefined") return undefined;
    const read = () => setWidth(row.clientWidth > 0 ? row.clientWidth : null);
    read();
    const observer = new ResizeObserver(read);
    observer.observe(row);
    return () => observer.disconnect();
  }, [ref, enabled]);
  return enabled ? width : null;
}

/** Reader CA4: whether the comparing posture stacks now, re-read on resize; always false while `enabled` is
 *  false. With `byPoint` (CA4 on) it stacks below the app's breakpoint; on or off, it stacks when the row
 *  (`rowWidth`, else the app window) cannot hold the answer and a readable book column side by side. */
export function useComparingStacked(enabled: boolean, rowWidth: number | null = null, byPoint = true): boolean {
  const [windowWidth, setWindowWidth] = useState(() => window.innerWidth);
  const hub = useListenerHub();
  useEffect(() => {
    if (!enabled) return undefined;
    const onResize = () => setWindowWidth(window.innerWidth);
    onResize();
    return hub.listen("window", "resize", onResize);
  }, [enabled, hub]);
  if (!enabled) return false;
  const width = rowWidth ?? windowWidth;
  return (byPoint && isNarrow(width)) || width < MIN_WORKBENCH_WIDTH + MIN_SOURCE_WIDTH;
}

export function LibraryPane({
  ctl,
  compose,
  onCompose,
  onAsk,
  onOpenHit,
  onPracticePick,
  onClose,
  exercises = null,
  onMakeExplorable = null,
  onReword = null,
  stacked = false,
  rowWidth = null,
}: {
  /** The row's width the pane shares with the book (null: the app window's). */
  rowWidth?: number | null;
  /** CA4: stacked above the book (the window below the breakpoint). */
  stacked?: boolean;
  ctl: LibraryAskController;
  /** The ask box's text while composing (null: an answer is shown). */
  compose: string | null;
  onCompose: (text: string) => void;
  onAsk: (query: string) => void;
  onOpenHit: ((hit: LibraryHitDto) => void) | null;
  onPracticePick: ((item: ProposedItemDto, proposalId: string | null) => void) | null;
  onClose: () => void;
  /** RW4b's candidate view (absent while library_exercises is off). */
  exercises?: LibraryExercisesProps | null;
  /** RW5b: an offered figure's press (absent while figures.offers_enabled is off). */
  onMakeExplorable?: ((hit: LibraryHitDto, offerRef: string) => Promise<ExplorableOutcome> | void) | null;
  /** CA3: "change" on the ask box's routed line reopens the box with these words. */
  onReword?: ((words: string) => void) | null;
}) {
  const [preferred, setWidth] = useState(() => clampSplitWidth(readWidth() ?? Math.floor((rowWidth ?? window.innerWidth) / 2), rowWidth ?? window.innerWidth));
  // Never wider than the row leaves the book (a desk window shrinks under a remembered width).
  const width = rowWidth === null ? preferred : clampSplitWidth(preferred, rowWidth);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const reclamp = ctl.byPoint;
  const hub = useListenerHub();
  useEffect(() => {
    // CA4: a resized window re-clamps the pane (RW4a computed it once, at mount).
    if (!reclamp) return undefined;
    const onResize = () => setWidth((current) => clampSplitWidth(current, window.innerWidth));
    return hub.listen("window", "resize", onResize);
  }, [reclamp, hub]);
  const composing = compose !== null;
  useEffect(() => {
    // Ctrl+Shift+F was the learner's key: the ask box takes the cursor.
    if (composing) window.requestAnimationFrame(() => inputRef.current?.focus({ preventScroll: true }));
  }, [composing]);
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (screenLeavesKey(event)) return;
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      if (ctl.state?.peek) ctl.closePeek();
      else onClose();
    };
    return hub.listen("window", "keydown", onKey);
  }, [ctl, onClose, hub]);
  const resize = (next: number) => {
    const clamped = clampSplitWidth(next, rowWidth ?? window.innerWidth);
    setWidth(clamped);
    writeWidth(clamped);
  };
  return (
    <>
      {stacked ? null : <div
        role="separator"
        aria-orientation="vertical"
        aria-label="resize the library answer"
        aria-valuemin={MIN_WORKBENCH_WIDTH}
        aria-valuenow={width}
        tabIndex={0}
        onKeyDown={(event) => {
          if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
            event.preventDefault();
            resize(width + (event.key === "ArrowLeft" ? SPLIT_STEP : -SPLIT_STEP));
          }
        }}
        onMouseDown={(event) => {
          event.preventDefault();
          const startX = event.clientX;
          const startWidth = width;
          const onMove = (move: MouseEvent) => resize(startWidth + (startX - move.clientX));
          const offs: Array<() => void> = [];
          const onUp = () => offs.forEach((off) => off());
          offs.push(hub.listen("window", "mousemove", onMove), hub.listen("window", "mouseup", onUp));
        }}
        style={{ width: 6, flexShrink: 0, cursor: "col-resize", borderLeft: `1px solid ${COLOR.border}`, background: COLOR.bg }}
      />}
      <div data-comparing-pane="" data-layout={stacked ? "stacked" : "split"} className="ll-scroll"
        style={stacked
          ? { width: "100%", order: 0, flex: "1 1 50%", minHeight: 0, overflowY: "auto", borderBottom: `1px solid ${COLOR.border}` }
          : { width, flexShrink: 0, minHeight: 0, height: "100%", overflowY: "auto" }}>
        {composing ? (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              if (compose.trim()) onAsk(compose.trim());
            }}
            style={{ padding: "16px 18px 0", display: "flex", flexDirection: "column", gap: 6 }}
          >
            <span style={{ fontFamily: FONT_MONO, fontSize: 10, letterSpacing: "0.12em", color: COLOR.textDim }}>{LIBRARY_COPY.title}</span>
            <input
              ref={inputRef}
              value={compose}
              onChange={(event) => onCompose(event.target.value)}
              placeholder={LIBRARY_COPY.placeholder}
              aria-label="ask your library"
              style={{ fontFamily: FONT_MONO, fontSize: 12, background: COLOR.bgInput, border: `1px solid ${COLOR.border}`, color: COLOR.text, padding: "5px 10px" }}
            />
            <span style={{ fontFamily: FONT_MONO, fontSize: 10, color: COLOR.textDim }}>↵ ask · {LIBRARY_COPY.close}</span>
          </form>
        ) : null}
        <LibraryAnswer ctl={ctl} onOpenHit={onOpenHit} onPracticePick={onPracticePick} onClose={onClose} exercises={exercises}
          onMakeExplorable={onMakeExplorable} onReword={onReword} />
      </div>
    </>
  );
}
