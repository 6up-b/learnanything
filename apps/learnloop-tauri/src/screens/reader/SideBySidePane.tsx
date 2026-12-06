// Reader CA6: side by side's second pane, and the narrow window's peek sheet
// (ux_reader_compare_ask_v1 §6.4, X9).
//
//   § Axler · 5.C Eigenspaces…        follow along ● (^⇧L)   ✕
//   (no matching section here · stays put)
//   the section's text …
//   ‹ 5.B …                                          5.D … ›
//
// The pane says when it leads (the learner last scrolled, clicked or selected
// in it) and when it found no matching section and stays put. Nothing in it
// animates or takes focus on its own (C5): a follow-along move swaps the
// section and puts the pane at its top, instantly. Selecting in it offers
// highlight and note, which go to this pane's own book (reader.capture on its
// reading), and CA3's selection verb, naming the other pane's book. The
// learner's own highlights and notes in this book are marked in the margin.
//
// Reader CA6b: with the intent box on (reader_intent), selecting here shows
// the intent box exactly as in the main pane, its actions acting on this
// pane's book, reading and selection (screens/reader/useSidePane); the
// one-line bar above is then the box's palette. The pane also draws, as the
// Reader alone would, RW3a/RW3b's margin cues for this book in its gutter
// (static, out of the text column), figures under their passages, the
// next-step fold and the active-reading card.
import { forwardRef, useCallback, useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { useCheckReads } from "../desks/checks/holdContext";
import { api } from "../../api/client";
import { COLOR, FONT_MONO } from "../../components/term";
import { errorMessage } from "../../errors";
import { newActivityId } from "./activity";
import { MarkdownMath } from "../../render/MarkdownMath";
import { MathMacrosProvider } from "../../render/mathMacros";
import { clip, sectionWords } from "./readerShared";
import { selectionQuote } from "../../render/mathSnippet";
import { MeaningLabel } from "./voices";
import { IntentBox } from "./IntentBox";
import type { IntentBoxController } from "./useIntentBox";
import { SIDE_BY_SIDE_COPY, SIDE_BY_SIDE_SCROLL_KEYS, type SideBySide } from "./useSideBySide";

const LINK: CSSProperties = {
  border: 0, background: "transparent", padding: 0, cursor: "pointer", fontFamily: FONT_MONO, fontSize: 10,
  color: COLOR.amberLink, textDecoration: "underline", textUnderlineOffset: 2,
};

/** A selection inside the pane: its passages (the anchor) and its words (the question). */
export interface PaneSelection {
  spanIds: string[];
  quote: string;
  /** Per passage, the words selected in it (a capture's anchor). */
  nodes: Array<{ spanId: string; quote: string }>;
}

export interface SideBySidePaneProps {
  ctl: SideBySide;
  /** The main pane's book (CA3's verb names it as the source). */
  otherTitle: string;
  /** CA3's "how do my other books treat this?" on a selection here (null: off). */
  onCompareSelection: ((selection: PaneSelection) => void) | null;
  /** The pane's share of the width (two panes, a flex grow against the main pane's); ignored by the sheet. */
  grow?: number;
  /** Highlight and note on a selection here, saved to this pane's book (null: not offered, as in the peek sheet). */
  onCaptured?: ((kind: "highlight" | "annotate") => void) | null;
  onError?: (message: string) => void;
  /** Reader CA6b: the intent box on a selection here (null: off, CA6's bar instead). */
  intent?: { box: IntentBoxController; onSelection: (selection: PaneSelection | null) => void } | null;
  /** Reader CA6b: the cue mark in a passage's gutter (null: none). */
  marginFor?: ((spanId: string) => ReactNode) | null;
  /** Reader CA6b: what lands under a passage (its figures). */
  under?: ((spanId: string) => ReactNode) | null;
  /** Reader CA6b: the next-step fold over this book's following lines. */
  fold?: { spans: ReadonlySet<string>; line: ReactNode } | null;
  /** Reader CA6b: the active-reading card for a selection here, under the text
   *  (and, re-review F7, this book's reading path after "what matters here?"). */
  card?: ReactNode;
  /** Reader CA6b: a line under the text (a cue preference's receipt). */
  foot?: ReactNode;
  /** Reader CA6b: bumps when a capture made through the intent box should re-read the margin marks. */
  marksVersion?: number;
}

export const SIDE_PANE_COPY = {
  highlight: "highlight",
  note: "note",
  notePlaceholder: "a note on this passage (↵ saves, esc cancels)",
  saved: (title: string) => `saved to ${title}`,
  marked: "your highlight or note",
} as const;

/** The learner's highlights and notes in this book, by passage (the margin marks). */
function useOwnMarks(sourceId: string | null, extractionId: string | null, enabled: boolean, version = 0): [Map<string, string>, () => void] {
  const [marks, setMarks] = useState<Map<string, string>>(new Map());
  const [tick, setTick] = useState(0);
  // An inline check's read epoch: the marks are read again under its current word when it moves.
  const checkReads = useCheckReads();
  useEffect(() => {
    if (!enabled || !sourceId || !extractionId) {
      setMarks(new Map());
      return undefined;
    }
    let live = true;
    Promise.resolve()
      .then(() => api.readerSourceAnnotations({ sourceId, extractionId }))
      .then((result) => {
        if (!live) return;
        const next = new Map<string, string>();
        for (const row of (result?.annotations as Array<Record<string, unknown>> | undefined) ?? []) {
          const version = (row.version as Record<string, unknown>) ?? {};
          for (const segment of (row.segments as Array<Record<string, unknown>>) ?? []) {
            const spanId = String(segment.spanId ?? "");
            if (spanId && !next.has(spanId)) next.set(spanId, String(version.learnerText ?? ""));
          }
        }
        setMarks(next);
      })
      .catch(() => undefined);
    return () => { live = false; };
  }, [sourceId, extractionId, enabled, tick, version, checkReads]);
  return [marks, () => setTick((value) => value + 1)];
}

function selectionIn(root: HTMLElement | null): PaneSelection | null {
  const sel = window.getSelection();
  if (!root || !sel || sel.isCollapsed || sel.rangeCount === 0) return null;
  const range = sel.getRangeAt(0);
  if (!root.contains(range.commonAncestorContainer)) return null;
  // The question's quote takes each formula once, as its TeX; the nodes (the anchor) keep the words as selected.
  const asSelected = sel.toString();
  const quote = selectionQuote(range, asSelected).replace(/\s+/g, " ").trim();
  if (!quote) return null;
  const spans: string[] = [];
  const nodes: PaneSelection["nodes"] = [];
  root.querySelectorAll<HTMLElement>("[data-sbs-span]").forEach((node) => {
    if (!range.intersectsNode(node) || !node.dataset.sbsSpan) return;
    spans.push(node.dataset.sbsSpan);
    const part = document.createRange();
    part.selectNodeContents(node);
    if (part.compareBoundaryPoints(Range.START_TO_START, range) < 0) part.setStart(range.startContainer, range.startOffset);
    if (part.compareBoundaryPoints(Range.END_TO_END, range) > 0) part.setEnd(range.endContainer, range.endOffset);
    const words = part.toString().replace(/\s+/g, " ").trim();
    if (words) nodes.push({ spanId: node.dataset.sbsSpan, quote: words });
  });
  return spans.length
    ? { spanIds: spans, quote, nodes: nodes.length ? nodes : [{ spanId: spans[0], quote: asSelected.replace(/\s+/g, " ").trim() }] }
    : null;
}

export const SideBySidePane = forwardRef<HTMLDivElement, SideBySidePaneProps>(function SideBySidePane(
  { ctl, otherTitle, onCompareSelection, grow = 1, onCaptured = null, onError, intent = null, marginFor = null, under = null, fold = null, card = null, foot = null, marksVersion = 0 },
  bodyRef,
) {
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const target = ctl.target;
  const section = ctl.section && target && ctl.section.sectionId === target.sectionId ? ctl.section : null;
  // Fix round 6 (verify finding 3): the selection and the unfinished note
  // live in side by side's controller (kept while a comparison unmounts this
  // pane), for the section they were made in.
  const draftKey = section ? `${section.extractionId}::${section.sectionId}` : null;
  const { draft, setDraft } = ctl;
  const selection = draft && draft.key === draftKey ? draft.selection : null;
  const noting = draft && draft.key === draftKey ? draft.noting : null;
  const setSelection = useCallback((picked: PaneSelection | null) => {
    if (!draftKey) return;
    setDraft((current) => ({ key: draftKey, selection: picked, noting: current && current.key === draftKey ? current.noting : null }));
  }, [draftKey, setDraft]);
  const setNoting = useCallback((text: string | null) => {
    if (!draftKey) return;
    setDraft((current) => ({ key: draftKey, selection: current && current.key === draftKey ? current.selection : null, noting: text }));
  }, [draftKey, setDraft]);
  const canCapture = Boolean(onCaptured && section?.revisionId);
  const [marks, refreshMarks] = useOwnMarks(section?.sourceId ?? null, section?.extractionId ?? null, Boolean(onCaptured), marksVersion);
  const sheet = ctl.sheet;
  const leads = ctl.panes && ctl.leader === "side";

  // A new section starts at its top (its jump locator), instantly: no
  // animation. The section the pane was already reading (the pane unmounted
  // while a comparison took the right side) comes back where the learner was.
  const sectionKey = section ? `${section.extractionId}::${section.sectionId}` : null;
  const { scrollFor, rememberScroll } = ctl;
  useEffect(() => {
    const node = scrollRef.current;
    if (node) node.scrollTop = sectionKey ? scrollFor(sectionKey) : 0;
    // The selection and note stay with their section (the draft is keyed by it).
    setSaved(false);
  }, [sectionKey, scrollFor]);

  // Highlight or note: the ordinary capture, on this pane's own book.
  const capture = async (kind: "highlight" | "annotate", picked: PaneSelection, learnerText: string) => {
    if (!section?.revisionId || saving) return;
    setSaving(true);
    try {
      await api.readerCapture({
        sourceId: section.sourceId, revisionId: section.revisionId, extractionId: section.extractionId,
        action: kind, clientIdempotencyKey: newActivityId(), renderViewId: null,
        rawSelection: { extractionId: section.extractionId, nodes: picked.nodes }, learnerText,
      });
      onCaptured?.(kind);
      setSelection(null);
      setNoting(null);
      setSaved(true);
      window.getSelection()?.removeAllRanges();
      refreshMarks();
    } catch (error) {
      onError?.(errorMessage(error));
    } finally {
      setSaving(false);
    }
  };

  const setRefs = useCallback((node: HTMLDivElement | null) => {
    scrollRef.current = node;
    if (typeof bodyRef === "function") bodyRef(node);
    else if (bodyRef) bodyRef.current = node;
  }, [bodyRef]);

  if (!target) return null;
  const touch = () => ctl.touch("side");
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape" && !event.defaultPrevented) {
      event.preventDefault();
      event.stopPropagation();
      ctl.close();
      return;
    }
    // Scrolling the pane with the keyboard is the learner's hand on it too.
    if (!event.ctrlKey && !event.metaKey && !event.altKey && SIDE_BY_SIDE_SCROLL_KEYS.has(event.key)) touch();
  };

  const header: ReactNode = (
    <div data-sbs-header="" style={{ display: "flex", alignItems: "baseline", gap: 8, padding: "6px 14px", borderBottom: `1px solid ${COLOR.border}`, fontFamily: FONT_MONO, fontSize: 11, color: COLOR.textDim, flexShrink: 0 }}>
      <span style={{ color: COLOR.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", minWidth: 0 }} title={`${target.sourceTitle} · ${sectionWords(target.title)}`}>
        § {target.sourceTitle} · {clip(sectionWords(target.title), 60)}
      </span>
      {leads ? <span data-sbs-lead="" style={{ color: COLOR.amber }}>{SIDE_BY_SIDE_COPY.lead}</span> : null}
      <span style={{ marginLeft: "auto", display: "inline-flex", gap: 10, alignItems: "baseline", flexShrink: 0 }}>
        {ctl.panes ? (
          <button type="button" onClick={ctl.toggleFollow} aria-pressed={ctl.follow} title="follow along (Ctrl+Shift+L)" style={LINK}>
            {ctl.follow ? SIDE_BY_SIDE_COPY.followOn : SIDE_BY_SIDE_COPY.followOff} {SIDE_BY_SIDE_COPY.followKey}
          </button>
        ) : null}
        <button type="button" onClick={ctl.close} aria-label={SIDE_BY_SIDE_COPY.close} title={`${SIDE_BY_SIDE_COPY.close} (Ctrl+\\ or Esc)`} style={{ ...LINK, textDecoration: "none", fontSize: 12 }}>✕</button>
      </span>
    </div>
  );

  // The other book's own macros, never the open book's: the Reader's provider would otherwise reach this pane.
  return (
    <MathMacrosProvider macros={section?.mathMacros ?? null}>
    <div
      data-side-by-side-pane={sheet ? "sheet" : "pane"}
      role="region"
      aria-label={`${target.sourceTitle}, ${sectionWords(target.title)}`}
      onKeyDown={onKeyDown}
      style={sheet ? {
        position: "absolute", left: 0, right: 0, bottom: 0, height: "50%", zIndex: 30, background: COLOR.bg,
        borderTop: `1px solid ${COLOR.borderStrong}`, display: "flex", flexDirection: "column", minHeight: 0,
      } : {
        flex: `${grow} 1 0`, minWidth: 0, minHeight: 0, display: "flex", flexDirection: "column",
        borderLeft: `1px solid ${COLOR.border}`,
      }}
    >
      {header}
      {sheet ? <div style={{ padding: "4px 14px" }}><MeaningLabel>{SIDE_BY_SIDE_COPY.narrow}</MeaningLabel></div> : null}
      {ctl.staysPut === "side" ? <div data-sbs-stays-put="" style={{ padding: "4px 14px" }}><MeaningLabel>{SIDE_BY_SIDE_COPY.staysPut}</MeaningLabel></div> : null}
      {target.by === "search" ? <div style={{ padding: "4px 14px" }}><MeaningLabel>{SIDE_BY_SIDE_COPY.unchecked}</MeaningLabel></div> : null}
      <div
        ref={setRefs}
        tabIndex={-1}
        data-sbs-body=""
        className="ll-scroll"
        onScroll={(event) => {
          if (sectionKey) rememberScroll(sectionKey, event.currentTarget.scrollTop);
        }}
        onWheel={touch}
        onTouchMove={touch}
        onMouseDown={touch}
        onMouseUp={() => {
          const picked = selectionIn(scrollRef.current);
          if (picked) {
            touch();
            setSaved(false);
          }
          setSelection(picked);
          if (!picked) setNoting(null);
          intent?.onSelection(picked);
        }}
        // CA6b: the box sits over this pane's text (positioned in it); the gutter holds the cue marks.
        style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: marginFor ? "14px 24px 14px 34px" : "14px 24px", display: "flex", flexDirection: "column", gap: 10, outline: "none", position: "relative" }}
      >
        {intent ? <IntentBox box={intent.box} /> : null}
        {ctl.phase === "failed" ? (
          <MeaningLabel>{SIDE_BY_SIDE_COPY.failed}</MeaningLabel>
        ) : !section ? (
          <MeaningLabel>{SIDE_BY_SIDE_COPY.loading}</MeaningLabel>
        ) : (
          section.blocks.map((block, index) => {
            const folded = Boolean(fold?.spans.has(block.spanId));
            const firstFolded = folded && !(index > 0 && fold?.spans.has(section.blocks[index - 1].spanId));
            const cue = folded ? null : marginFor?.(block.spanId) ?? null;
            return (
              <div key={block.spanId} style={{ display: "contents" }}>
                {firstFolded ? <div data-next-step-fold="">{fold?.line}</div> : null}
                <div
                  data-sbs-span={block.spanId}
                  {...(folded ? { "data-folded": "" } : {})}
                  {...(marks.has(block.spanId) ? { "data-sbs-marked": "", title: marks.get(block.spanId) || SIDE_PANE_COPY.marked } : {})}
                  style={{
                    ...(block.blockType === "SectionHeader" ? { fontWeight: 600 } : {}),
                    // The learner's own highlight or note here: a quiet margin mark, as in the main pane.
                    ...(marks.has(block.spanId) ? { borderLeft: `2px solid ${COLOR.amber}`, paddingLeft: 8, marginLeft: -10 } : {}),
                    // CA6b: a cue mark sits in the gutter beside its passage, as in the main pane.
                    ...(cue ? { position: "relative" as const } : {}),
                  }}
                >
                  {folded ? null : (<>
                    {cue}
                    <MarkdownMath value={block.text} />
                  </>)}
                </div>
                {folded ? null : under?.(block.spanId) ?? null}
              </div>
            );
          })
        )}
        {section && !sheet && (section.previous || section.next) ? (
          <div style={{ display: "flex", gap: 8, paddingTop: 8, borderTop: `1px solid ${COLOR.border}` }}>
            {section.previous ? (
              <button type="button" onClick={() => ctl.goSide(section.previous!.sectionId)} style={LINK} aria-label={`previous section: ${section.previous.title}`}>
                {SIDE_BY_SIDE_COPY.previous} {clip(sectionWords(section.previous.title), 40)}
              </button>
            ) : null}
            {section.next ? (
              <button type="button" onClick={() => ctl.goSide(section.next!.sectionId)} style={{ ...LINK, marginLeft: "auto" }} aria-label={`next section: ${section.next.title}`}>
                {clip(sectionWords(section.next.title), 40)} {SIDE_BY_SIDE_COPY.next}
              </button>
            ) : null}
          </div>
        ) : null}
      </div>
      {selection && section && noting !== null ? (
        <div data-sbs-note="" style={{ display: "flex", gap: 8, alignItems: "baseline", padding: "6px 14px", borderTop: `1px solid ${COLOR.border}` }}>
          <input
            autoFocus
            aria-label={SIDE_PANE_COPY.note}
            placeholder={SIDE_PANE_COPY.notePlaceholder}
            value={noting}
            onChange={(event) => setNoting(event.target.value)}
            onKeyDown={(event) => {
              event.stopPropagation();
              if (event.key === "Enter" && noting.trim()) {
                event.preventDefault();
                void capture("annotate", selection, noting.trim());
              } else if (event.key === "Escape") {
                event.preventDefault();
                setNoting(null);
              }
            }}
            style={{ flex: 1, minWidth: 0, fontFamily: FONT_MONO, fontSize: 11, background: "transparent", color: COLOR.text, border: `1px solid ${COLOR.border}`, padding: "2px 6px" }}
          />
          <MeaningLabel>{target.sourceTitle}</MeaningLabel>
        </div>
      ) : selection && section && !intent && (canCapture || onCompareSelection) ? (
        <div data-sbs-selection="" style={{ display: "flex", gap: 10, alignItems: "baseline", padding: "6px 14px", borderTop: `1px solid ${COLOR.border}`, flexWrap: "wrap" }}>
          {canCapture ? (
            <>
              <button type="button" disabled={saving} onClick={() => void capture("highlight", selection, "")} style={LINK}>{SIDE_PANE_COPY.highlight}</button>
              <button type="button" disabled={saving} onClick={() => setNoting("")} style={LINK}>{SIDE_PANE_COPY.note}</button>
            </>
          ) : null}
          {onCompareSelection ? (
            <>
              <button type="button" onClick={() => { onCompareSelection(selection); setSelection(null); }} style={LINK}>
                how do my other books treat this?
              </button>
              <MeaningLabel>{otherTitle}</MeaningLabel>
            </>
          ) : null}
        </div>
      ) : saved && section ? (
        <div data-sbs-saved="" style={{ padding: "4px 14px", borderTop: `1px solid ${COLOR.border}` }}>
          <MeaningLabel>{SIDE_PANE_COPY.saved(target.sourceTitle)}</MeaningLabel>
        </div>
      ) : null}
      {card ? <div data-sbs-card="" className="ll-scroll" style={{ maxHeight: "45%", overflowY: "auto", padding: "4px 14px", borderTop: `1px solid ${COLOR.border}` }}>{card}</div> : null}
      {foot ? <div data-sbs-foot="" style={{ padding: "4px 14px", borderTop: `1px solid ${COLOR.border}` }}>{foot}</div> : null}
      {sheet ? null : <div style={{ padding: "4px 14px", borderTop: `1px solid ${COLOR.border}` }}><MeaningLabel>{SIDE_BY_SIDE_COPY.keys}</MeaningLabel></div>}
    </div>
    </MathMacrosProvider>
  );
});
