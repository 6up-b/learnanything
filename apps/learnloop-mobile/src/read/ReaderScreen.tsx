// The phone Reader (mobile v2 §3; owner decision D4): the book's extracted text, one section at a time, in the
// book's face, with KaTeX math; the original page as the host's image on demand; progress, activity and the
// end of a section recorded exactly as the desktop's Reader records them, through the outbox (§5.4), so a
// section read on the train counts when the phone is back in reach.
//
// What the host withholds never reaches this screen (a held-out passage arrives with no text and says so),
// and a selection on it offers no Ask, by the desktop's own rule.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CommandError, ReaderDoseOfferDto, ReaderGuidePlanDto, ReaderProgressListDto } from "@desktop/api/dto";
import { WAITING_COPY } from "@desktop/copy/waiting";
import { Waiting } from "../components/Waiting";
import { MathMacrosProvider } from "@desktop/render/mathMacros";
import { accrueVisit, visitSeconds, type VisitClock } from "@desktop/screens/reader/visitClock";
import {
  BACK_TO_TODAY, CHECK_DONE, closedCheckSummary, END_PRESS_GUARD_MS, READ_NEXT_SECTION, SECTION_DONE, SECTION_DONE_LINE,
  SECTION_ENDED_LINE, sectionWords,
} from "@desktop/screens/reader/readerShared";
import { selectionQuote } from "@desktop/render/mathSnippet";
import { phone, type PhoneReaderBlock, type PhoneSectionDto } from "../api/phone";
import { addReaderIntent, flushOutbox } from "../store/outbox";
import { newUlid } from "../util/ulid";
import { PageImage, PhoneMarkdown } from "./PageImage";
import { cachedGuide, cachedSection, loadGuide, loadProgress, loadSection, prefetchSection, readPlaces, rememberPlace } from "./readerCache";
import { nextSectionId, resumeSection, selectionProtected } from "./readerModel";
import { SectionList } from "./SectionList";
import { SelectionSheet, type PhoneSelection } from "./SelectionSheet";

/** How long the Reader waits after the last span came into view before it reports progress (a `keep` bound:
 *  a report per pause in scrolling, not per span). */
export const PROGRESS_DEBOUNCE_MS = 1500;
/** The desktop's rule: a scroll this soon after the learner's own touch, wheel or scroll key is theirs; any other
 *  (a section loading, the page settling) is not reading. */
export const USER_SCROLL_MS = 1200;
const SCROLL_KEYS = new Set(["ArrowDown", "ArrowUp", "PageDown", "PageUp", "Home", "End", " ", "Spacebar"]);

export interface ReaderTarget {
  readonly extractionId: string;
  readonly sourceId: string | null;
  readonly title: string;
  /** A section to open (the plan's reading block, a section picked from the list); else *Continue reading*. */
  readonly sectionId?: string | null;
  /** Opened by the plan's reading block (DL1 §6.10): *Back to today's plan* ends it as the desktop's banner does. */
  readonly plan?: { readonly sessionId: string | null; readonly sectionTitle: string | null } | null;
}

export function ReaderScreen({
  target,
  onSection,
  onPlanBack,
  onError
}: {
  target: ReaderTarget;
  /** The open section, for the URL fragment (§4.2). */
  onSection?: (sectionId: string | null) => void;
  /** The plan's reading was left (`left_reader`), skipped or finished: Today takes over. */
  onPlanBack: () => void;
  onError: (error: unknown) => void;
}) {
  const { extractionId } = target;
  const [guide, setGuide] = useState<ReaderGuidePlanDto | null>(null);
  const [progress, setProgress] = useState<ReaderProgressListDto | null>(null);
  const [sectionId, setSectionId] = useState<string | null>(target.sectionId ?? null);
  const [section, setSection] = useState<PhoneSectionDto | null>(null);
  const [stale, setStale] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [listOpen, setListOpen] = useState(false);
  const [selection, setSelection] = useState<PhoneSelection | null>(null);
  const [pageOf, setPageOf] = useState<string | null>(null);
  const [dose, setDose] = useState<ReaderDoseOfferDto["offer"] | null>(null);
  const [leaving, setLeaving] = useState(false);
  // The quick check closed with "Done with this check" in this section: what it showed stays, folded (held here only).
  const [closedCheck, setClosedCheck] = useState<{ prompt: string; response: string; expected: string } | null>(null);
  // The end finished the section under the learner's thumb: the first tap on the way on, this soon, was meant for
  // "I've read this section", which just went, and does nothing.
  const endGuard = useRef(0);
  const visitId = useMemo(() => newUlid(), [extractionId]);
  const seen = useRef<Set<string>>(new Set());
  const reported = useRef<Record<string, number>>({});
  // WHICH passages were read, beside the count (which counts what came on screen, whoever moved the page): the
  // passages on screen now (in the viewport, through the scroller's
  // clip), those on screen once the learner has moved the page themselves in this visit to the section, and per
  // section the passages and the end already handed to the outbox. Opening a section (from the list, Continue
  // reading, Next) moves nothing by the learner's hand, so it observes nothing until they scroll.
  const onScreen = useRef<Set<string>>(new Set());
  const observed = useRef<Set<string>>(new Set());
  const moved = useRef(false);
  const inputAt = useRef(0);
  const queuedPassages = useRef<Record<string, Set<string>>>({});
  const queuedEnds = useRef<Set<string>>(new Set());
  // The sections whose reading-dose offer was drawn in this visit: drawn once a section is finished (by the learner's
  // word, or by its end once the host has it), never a second time for the same section.
  const doseDrawn = useRef<Set<string>>(new Set());
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const body = useRef<HTMLDivElement>(null);
  // This phone's place in the book (each device keeps its own): the first passage on screen once the learner has moved
  // the page themselves, kept as they read, and the passage the section opens at again when it was left there.
  const placed = useRef<string | null>(null);
  const restoreTo = useRef<string | null>(null);

  // §3.4: activity carries its own `occurredAt`, so the outbox keeps its time (RO0 row 5).
  const activity = useCallback((kind: string, payload: Record<string, unknown>) => {
    void addReaderIntent({
      id: newUlid(), method: "reader.log_activity",
      params: { events: [{ kind, occurredAt: new Date().toISOString(), payload: { visitId, extractionId, ...payload } }] }
    }).then(() => flushOutbox()).catch(() => undefined);
  }, [extractionId, visitId]);

  // The visit, as the desktop's Reader records it (`useReaderVisit`; Codex review F8): opened with its surface, its
  // book, whether Ask is there and who sent the learner here (RO0 rows 3, 4), and closed with its active and idle
  // seconds on the desktop's own clock (`visitClock`), which the router's activity clock reads.
  const clock = useRef<VisitClock | null>(null);
  const touch = useCallback(() => {
    if (clock.current) accrueVisit(clock.current, Date.now());
  }, []);
  const initiator = target.plan ? "plan" : "learner";
  useEffect(() => {
    const visit: VisitClock = { lastActive: Date.now(), active: 0, idle: 0 };
    clock.current = visit;
    activity("reader_view_opened", {
      surface: "text", sourceId: target.sourceId, initiator,
      askAvailable: typeof navigator === "undefined" || navigator.onLine !== false
    });
    return () => {
      accrueVisit(visit, Date.now());
      const seconds = visitSeconds(visit);
      activity("reader_view_closed", { activeSeconds: seconds.active_seconds, idleSeconds: seconds.idle_seconds });
      if (clock.current === visit) clock.current = null;
    };
    // One visit per opened book (its visit id); the book's source and who opened it don't start another.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activity]);

  // This phone's own place in this book, as kept on the phone (matched by source, which a book read again keeps).
  const keptPlace = useCallback(() => readPlaces().find((one) => (one.sourceId && target.sourceId ? one.sourceId === target.sourceId
    : one.extractionId === extractionId)) ?? null, [extractionId, target.sourceId]);
  // Where an ordinary open lands: the section this phone was last in, while the book still has it, before the shared
  // history's furthest section, which can be ahead of where the learner went back to. A section the opener names (the
  // plan's reading, a link, the section list) comes before both.
  const opening = useCallback((sections: ReaderGuidePlanDto["sections"], history: ReaderProgressListDto | null) => {
    const own = keptPlace()?.sectionId;
    return own && sections.some((one) => one.id === own) ? own : resumeSection(sections, history);
  }, [keptPlace]);

  // The section list and the shared reading history: where *Continue reading* lands.
  useEffect(() => {
    let cancelled = false;
    void cachedGuide(extractionId).then((cached) => {
      if (cancelled || !cached.guide) return;
      const kept = cached.guide;
      setGuide((current) => current ?? kept);
      setProgress((current) => current ?? cached.progress);
      setSectionId((current) => current ?? opening(kept.sections, cached.progress));
    });
    (async () => {
      try {
        const [loaded, history] = await Promise.all([loadGuide(extractionId), loadProgress(extractionId)]);
        if (cancelled) return;
        setGuide(loaded.guide);
        setProgress(history);
        setSectionId((current) => current ?? opening(loaded.guide.sections, history));
      } catch (error) {
        if (cancelled) return;
        const command = error as CommandError;
        if (command?.code === "desktop_offline") {
          // The list kept on this phone stays; with none, say when the book opens.
          setGuide((current) => {
            if (!current) setProblem("This book isn't on this phone yet. It opens when the desktop is reachable.");
            return current;
          });
        } else {
          setGuide(null);
          setProblem(command?.code === "held_out_material" ? command.message : "This book couldn't be opened.");
        }
        onError(error);
      }
    })();
    return () => {
      cancelled = true;
    };
    // Once per book.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [extractionId]);

  const sections = guide?.sections ?? [];
  const current = sections.find((one) => one.id === sectionId) ?? null;
  const following = sectionId ? nextSectionId(sections, sectionId) : null;

  useEffect(() => {
    onSection?.(sectionId);
  }, [onSection, sectionId]);

  // §3.2: the open section, from the host or the display cache, and the next one prefetched.
  useEffect(() => {
    if (!sectionId) return undefined;
    let cancelled = false;
    setSection(null);
    setProblem(null);
    seen.current = new Set();
    onScreen.current = new Set();
    observed.current = new Set();
    moved.current = false;
    setDose(null);
    setClosedCheck(null);
    // §4.5: the copy on this phone at once, then the host's (which replaces it, and drops it if a mark changed).
    void cachedSection(extractionId, sectionId).then((cached) => {
      if (cancelled || !cached) return;
      setSection((current) => current ?? cached);
      setStale((current) => current || true);
    });
    loadSection(extractionId, sectionId).then(
      (loaded) => {
        if (cancelled) return;
        const place = keptPlace();
        const kept = place?.sectionId === sectionId ? place.spanId : null;
        const here = kept && loaded.section.blocks.some((one) => one.spanId === kept) ? kept : null;
        placed.current = here;
        restoreTo.current = here;
        setSection(loaded.section);
        setStale(loaded.stale);
        rememberPlace({ extractionId, sectionId, spanId: here, title: target.title, sourceId: target.sourceId });
        if (!here) body.current?.scrollTo?.({ top: 0 });
      },
      (error) => {
        if (cancelled) return;
        const command = error as CommandError;
        if (command?.code === "desktop_offline") {
          // The copy on this phone, if there is one, stays on screen and says so.
          setSection((current) => {
            if (!current) setProblem("This section isn't on this phone yet. It opens when the desktop is reachable.");
            return current;
          });
          return;
        }
        // Refused now (a new mark, say): nothing kept of it is shown.
        setSection(null);
        setProblem(command?.code === "held_out_material" ? command.message : "This section couldn't be opened.");
      }
    );
    return () => {
      cancelled = true;
    };
  }, [extractionId, sectionId, target.title, target.sourceId, keptPlace]);

  // Back at the place this phone left the section: its passage at the top of the screen, once it is laid out. Nothing
  // here is the learner's own movement, so it reads nothing.
  useEffect(() => {
    const span = restoreTo.current;
    if (!span || !section) return;
    const node = [...(body.current?.querySelectorAll<HTMLElement>("[data-span]") ?? [])].find((one) => one.dataset.span === span);
    if (!node) return;
    restoreTo.current = null;
    node.scrollIntoView?.({ block: "start" });
  }, [section]);

  // One section ahead, into the display cache, once the open one is here (never the whole book, §5.4).
  const loadedId = section ? sectionId : null;
  useEffect(() => {
    if (loadedId && following) void prefetchSection(extractionId, following);
  }, [extractionId, loadedId, following]);

  const readable = useMemo(() => new Set(current?.spanIds ?? []), [current]);
  // Finished as far as this phone knows: the learner's word, queued durably, or the host's progress.
  const finished = Boolean(current && progress?.sections.find((one) => one.sectionId === current.id)?.completedAt);
  // Finished by the learner's own reading reaching its end (the host's stored cause): said so, where the control was.
  const ended = finished && progress?.sections.find((one) => one.sectionId === current?.id)?.completionCause === "reached_end";

  /** §3.4: progress as the desktop reports it: how many of the section's spans were seen, debounced, monotonic; and
   *  which passages the learner's own reading had on screen and whether the section's last one was among them, each
   *  queued once (the outbox and the host union them). A completion is never turned into passages. */
  const report = useCallback((completed: boolean) => {
    if (!current) return;
    const spansSeen = completed ? current.spanIds.length : Math.min(seen.current.size, current.spanIds.length);
    const before = reported.current[current.id] ?? 0;
    const queued = (queuedPassages.current[current.id] ??= new Set());
    const passages = current.spanIds.filter((span) => observed.current.has(span) && !queued.has(span));
    const last = current.spanIds[current.spanIds.length - 1];
    const end = last !== undefined && observed.current.has(last) && !queuedEnds.current.has(current.id);
    if (!completed && spansSeen <= before && passages.length === 0 && !end) return;
    reported.current[current.id] = Math.max(before, spansSeen);
    for (const span of passages) queued.add(span);
    if (end) queuedEnds.current.add(current.id);
    const sectionId = current.id;
    void addReaderIntent({
      id: newUlid(), method: "reader.mark_section_progress", coalesce: `${extractionId}:${sectionId}`,
      params: {
        extractionId, sectionId, spansSeen, spanCount: current.spanIds.length,
        ...(passages.length > 0 ? { seenSpanIds: passages } : {}), ...(end ? { reachedEnd: true } : {}),
        ...(completed ? { completed: true } : {})
      }
    }).then(() => flushOutbox()).then((stop) => {
      // The end waits in the outbox until the host has it; only then can the host's progress say whether it finished
      // the section (from algorithm tag mvp-0.63 it does). Nothing is shown finished before that.
      if (end && !completed && stop.reason === "drained") endDelivered.current(sectionId);
    }).catch(() => undefined);
    setProgress((list) => {
      const rows = list?.sections ?? [];
      const row = rows.find((one) => one.sectionId === current.id);
      const next = { extractionId, sectionId: current.id, spansSeen: Math.max(row?.spansSeen ?? 0, spansSeen),
        spanCount: current.spanIds.length, revealedAt: row?.revealedAt ?? null,
        completedAt: row?.completedAt ?? (completed ? new Date().toISOString() : null), generationBatchId: row?.generationBatchId ?? null };
      return { extractionId, sections: [...rows.filter((one) => one.sectionId !== current.id), next] };
    });
  }, [current, extractionId]);

  // A delivered end: read the host's progress back; a section it finished shows finished and draws its dose once.
  const endDelivered = useRef<(sectionId: string) => void>(() => undefined);
  endDelivered.current = (sectionId: string) => {
    void loadProgress(extractionId).then((loaded) => {
      const row = loaded?.sections.find((one) => one.sectionId === sectionId);
      if (!row?.completedAt) return;
      setProgress((list) => {
        const rows = list?.sections ?? [];
        const before = rows.find((one) => one.sectionId === sectionId);
        return { extractionId, sections: [...rows.filter((one) => one.sectionId !== sectionId),
          { ...(before ?? row), completedAt: row.completedAt, completionCause: row.completionCause ?? null }] };
      });
      if (sectionId === current?.id) {
        endGuard.current = Date.now() + END_PRESS_GUARD_MS;
        void offerDose(sectionId);
      }
    });
  };

  // A span is seen when it scrolls into view. The observer has no root: what is on screen in the viewport, through
  // the app frame's clip (a root at the section's own box, which never scrolls, would count every laid-out passage).
  useEffect(() => {
    const root = body.current;
    if (!root || !section || typeof IntersectionObserver === "undefined") return undefined;
    const observer = new IntersectionObserver((entries) => {
      touch();
      for (const entry of entries) {
        const span = (entry.target as HTMLElement).dataset.span;
        if (entry.isIntersecting && span && readable.has(span)) seen.current.add(span);
      }
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => report(false), PROGRESS_DEBOUNCE_MS);
    });
    for (const node of root.querySelectorAll<HTMLElement>("[data-span]")) observer.observe(node);
    return () => {
      observer.disconnect();
      if (timer.current) clearTimeout(timer.current);
    };
  }, [section, readable, report, touch]);

  // The place moves with the learner's own reading only: what a section's opening or a restore puts on screen is not
  // where they were.
  const currentRef = useRef(current);
  currentRef.current = current;
  const placeHere = useCallback(() => {
    const open = currentRef.current;
    if (!moved.current || !open) return;
    const first = open.spanIds.find((span) => onScreen.current.has(span));
    if (!first || first === placed.current) return;
    placed.current = first;
    rememberPlace({ extractionId, sectionId: open.id, spanId: first, title: target.title, sourceId: target.sourceId });
  }, [extractionId, target.title, target.sourceId]);

  // What is on screen once the learner has moved the page themselves is read; nothing before.
  const noteObserved = useCallback((): boolean => {
    if (!moved.current) return false;
    let added = false;
    for (const span of onScreen.current) {
      if (observed.current.has(span)) continue;
      observed.current.add(span);
      added = true;
    }
    return added;
  }, []);
  const reportRef = useRef(report);
  reportRef.current = report;
  const schedule = useCallback(() => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => reportRef.current(false), PROGRESS_DEBOUNCE_MS);
  }, []);

  // On screen is the viewport, through the scroller's clip: an observer with no root, as the count's.
  useEffect(() => {
    const root = body.current;
    if (!root || !section || typeof IntersectionObserver === "undefined") return undefined;
    const viewport = new IntersectionObserver((entries) => {
      let addedHere = false;
      for (const entry of entries) {
        const node = entry.target as HTMLElement;
        const span = node.dataset.span;
        // A passage held out from the phone shows a placeholder, never its words: it is not read here.
        if (!span || !readable.has(span) || node.dataset.withheld !== undefined) continue;
        if (entry.isIntersecting) onScreen.current.add(span);
        else onScreen.current.delete(span);
        // A busy page hands over a passage's coming on screen and its leaving in one delivery (a fast fling): what
        // is on screen after the delivery no longer holds it, though it was shown during the learner's movement.
        if (entry.isIntersecting && moved.current && !observed.current.has(span)) {
          observed.current.add(span);
          addedHere = true;
        }
      }
      if (noteObserved() || addedHere) schedule();
      placeHere();
    });
    for (const node of root.querySelectorAll<HTMLElement>("[data-span]")) viewport.observe(node);
    return () => viewport.disconnect();
  }, [section, readable, noteObserved, schedule, placeHere]);

  // The learner's own hand on the page: a scroll soon after their touch, wheel or scroll key (the page scrolls in
  // the app's frame, so it is heard on the document as it passes).
  useEffect(() => {
    const hand = (event: Event) => {
      if (event.type === "keydown" && !SCROLL_KEYS.has((event as KeyboardEvent).key)) return;
      inputAt.current = Date.now();
    };
    const scrolled = () => {
      if (Date.now() - inputAt.current >= USER_SCROLL_MS) return;
      moved.current = true;
      if (noteObserved()) schedule();
      placeHere();
    };
    const options = { capture: true, passive: true } as const;
    const kinds = ["touchmove", "wheel", "keydown"] as const;
    for (const kind of kinds) window.addEventListener(kind, hand, options);
    document.addEventListener("scroll", scrolled, options);
    return () => {
      for (const kind of kinds) window.removeEventListener(kind, hand, options);
      document.removeEventListener("scroll", scrolled, options);
    };
  }, [noteObserved, schedule, placeHere]);

  /** "I've read this section": the learner's word finishes it (through the outbox, durably), then the dose arm draws
   *  once (the server's, before anything shows). It moves nowhere: navigation has its own button. */
  async function finishSection() {
    if (!current) return;
    report(true);
    await offerDose(current.id);
  }

  /** The reading dose, drawn once per finished section in a visit, by the learner's word or by the section's end. */
  async function offerDose(sectionId: string) {
    if (doseDrawn.current.has(sectionId)) return;
    doseDrawn.current.add(sectionId);
    let offer: ReaderDoseOfferDto["offer"] | null = null;
    try {
      offer = (await phone.doseOffer(extractionId, sectionId, visitId)).offer ?? null;
    } catch {
      offer = null; // Offline: no dose is drawn (§3.4); the section's progress waits in the outbox.
    }
    if (offer) {
      setDose(offer);
      doseEvent(offer.drawId, "delivered");
    }
  }

  function doseEvent(drawId: string, event: "delivered" | "taken" | "dismissed" | "not_delivered") {
    void addReaderIntent({ id: newUlid(), method: "reader.dose_offer_event", params: { drawId, event } })
      .then(() => flushOutbox()).catch(() => undefined);
  }

  /** Navigation only (finishing has its own event): the next section, or back to Today at the book's end; under the
   *  plan, back to the plan (its reading ended with the section: the host records `section_completed`). */
  function goOn() {
    if (Date.now() < endGuard.current) {
      endGuard.current = 0;
      return;
    }
    setDose(null);
    if (target.plan || !following) {
      onPlanBack();
      return;
    }
    setSectionId(following);
  }

  /** The desktop's banner (`left_reader`) and its skip (`skipped`): the block ends, its estimate counts as used. */
  async function backToPlan(outcome: "left_reader" | "skipped" = "left_reader") {
    if (leaving) return;
    setLeaving(true);
    try {
      await phone.planReadingEnded(outcome, target.plan?.sessionId ?? null);
    } catch (error) {
      onError(error);
    } finally {
      setLeaving(false);
      onPlanBack();
    }
  }

  /** The extra was taken: a worked example opens where it is; a question stays on screen to try. */
  function takeDose(offer: NonNullable<ReaderDoseOfferDto["offer"]>) {
    doseEvent(offer.drawId, "taken");
    if (offer.variant !== "extra_worked_example") return;
    const span = offer.content.spanId;
    const holder = span ? sections.find((one) => one.spanIds.includes(span)) : null;
    setDose(null);
    if (holder && holder.id !== sectionId) setSectionId(holder.id);
  }

  function onSelectEnd() {
    touch();
    const picked = readSelection(body.current);
    if (picked) setSelection(picked);
  }

  const askOff = selection ? selectionProtected(section?.protection, selection.spanIds) : false;

  // The book's own TeX macros (the desktop's reader.render_view sends them): its formulas write \vvec, defined
  // where the extraction does not keep it.
  return (
    <MathMacrosProvider macros={section?.mathMacros ?? null}>
    <div className="screen reader">
      {target.plan ? (
        <div className="banner" role="status">
          <div>Reading for today's plan · {sectionWords(target.plan.sectionTitle ?? current?.label ?? "this section")}</div>
          <div className="row">
            <button className="plain" type="button" disabled={leaving} onClick={() => void backToPlan()}>Back to today's plan</button>
            <button className="plain" type="button" disabled={leaving} onClick={() => void backToPlan("skipped")}>Skip this reading</button>
          </div>
        </div>
      ) : null}
      <div className="reader-head">
        <button className="link" type="button" onClick={() => setListOpen(true)} aria-label="Sections">
          {current ? sectionWords(current.label) : target.title}
        </button>
        {stale ? <span className="dim">· the copy on this phone</span> : null}
      </div>
      {problem ? <p className="dim" role="status">{problem}</p> : null}
      {!section && !problem ? <Waiting testId="section-wait" line={WAITING_COPY.openingSection} /> : null}
      {section ? (
        <div className="book" ref={body} onMouseUp={onSelectEnd} onTouchEnd={onSelectEnd} onScroll={touch}>
          {section.blocks.map((block) => (
            <Block key={block.displayNodeId} block={block} extractionId={extractionId}
              pageOpen={pageOf === block.displayNodeId} onPage={() => setPageOf((open) => open === block.displayNodeId ? null : block.displayNodeId)} />
          ))}
        </div>
      ) : null}
      {section && current && finished ? (
        <p className="dim" role="status" data-testid="section-finished">{ended ? SECTION_ENDED_LINE : SECTION_DONE_LINE}</p>
      ) : null}
      {dose ? (
        <DoseOffer offer={dose} onTake={() => { endGuard.current = 0; takeDose(dose); }}
          onDismiss={() => { endGuard.current = 0; doseEvent(dose.drawId, "dismissed"); setDose(null); }}
          onDone={(kept) => { setDose(null); if (kept) setClosedCheck(kept); }} onError={onError} />
      ) : section && current ? (
        <div className="actions">
          {finished ? null : (
            <button className="primary block" type="button" onClick={() => void finishSection()}>{SECTION_DONE}</button>
          )}
          {target.plan && !finished ? null : (
            <button className={finished ? "primary block" : "plain block"} type="button" onClick={goOn}>
              {target.plan ? "Back to today's plan" : following ? READ_NEXT_SECTION : BACK_TO_TODAY}
            </button>
          )}
        </div>
      ) : null}
      {closedCheck && current ? (
        <details className="dim closed-check" data-testid="closed-check">
          <summary>{closedCheckSummary(current.label)}</summary>
          <div className="markdown"><PhoneMarkdown value={closedCheck.prompt} /></div>
          <p className="dim">› your answer</p>
          <p className="learner-words">{closedCheck.response}</p>
          <p className="dim">◇ the intended answer · compare, don't grade</p>
          <div className="markdown"><PhoneMarkdown value={closedCheck.expected} /></div>
        </details>
      ) : null}
      {listOpen && guide ? (
        <SectionList sections={sections} progress={progress} current={sectionId}
          onPick={(id) => { setListOpen(false); setSectionId(id); }} onClose={() => setListOpen(false)} />
      ) : null}
      {selection && section ? (
        <SelectionSheet selection={selection} section={section} askOff={askOff}
          protectionMessage={section.protection?.message ?? null} onClose={() => setSelection(null)} onError={onError} />
      ) : null}
    </div>
    </MathMacrosProvider>
  );
}

type DoseOfferContent = NonNullable<ReaderDoseOfferDto["offer"]>;
type OfferedQuestion = NonNullable<DoseOfferContent["question"]>;

/** §3.4: the dose arm's offer, as the desktop words it, with its glass-box line. Help, never evidence. The offer
 *  comes first and shows nothing of the extra; a taken question is then the desktop's quick check (Codex review F9:
 *  `DoseOffer` opens `AuthoredQuestionCard`), answered in the learner's words before the intended answer shows. */
type KeptCheck = { prompt: string; response: string; expected: string };

function DoseOffer({ offer, onTake, onDismiss, onDone, onError }: {
  offer: DoseOfferContent;
  onTake: () => void;
  onDismiss: () => void;
  /** The check closed; with what it showed when the learner compared (skipped: nothing). */
  onDone: (kept?: KeptCheck) => void;
  onError: (error: unknown) => void;
}) {
  const [taken, setTaken] = useState(false);
  const question = offer.variant === "extra_question" ? offer.question ?? null : null;
  if (taken && question) return <ExtraQuestion question={question} onDone={onDone} onError={onError} />;
  return (
    <div className="banner dose" role="status">
      <p>{offer.text}</p>
      <p className="dim">{offer.why}</p>
      <div className="row">
        <button className="primary" type="button" onClick={() => { onTake(); if (question) setTaken(true); }}>
          {question ? "Try it" : "Show me"}
        </button>
        <button className="plain" type="button" onClick={onDismiss}>Not now</button>
      </div>
    </div>
  );
}

/** The desktop's quick-check card for the extra question the draw chose: optional, a self-check, never a grade.
 *  *Compare with the source* records the learner's answer on the question (`reader.authored_question_action`,
 *  `answered`) and only then shows the intended one beside it; *Skip* records nothing, as the desktop's does. */
function ExtraQuestion({ question, onDone, onError }: {
  question: OfferedQuestion;
  onDone: (kept?: KeptCheck) => void;
  onError: (error: unknown) => void;
}) {
  const [response, setResponse] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [busy, setBusy] = useState(false);
  async function compare() {
    const words = response.trim();
    if (!words || busy) return;
    setBusy(true);
    try {
      await phone.authoredQuestionAction(question.questionId, words);
      setSubmitted(true);
    } catch (error) {
      onError(error);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="banner dose" role="group" aria-label="Quick check">
      <p className="dim">Quick check · optional, a self-check, never a grade</p>
      <p className="dim">One more question on this section, offered at random.</p>
      <div className="markdown"><PhoneMarkdown value={question.prompt} /></div>
      {!submitted ? (
        <>
          <textarea aria-label="Your answer" value={response} placeholder="Answer in your own words…"
            onChange={(event) => setResponse(event.target.value)} />
          <div className="row">
            <button className="primary" type="button" disabled={busy || !response.trim()} onClick={() => void compare()}>
              Compare with the source
            </button>
            <button className="plain" type="button" disabled={busy} onClick={() => onDone()}>Skip</button>
          </div>
        </>
      ) : (
        <>
          <p className="dim">› your answer</p>
          <p className="learner-words">{response.trim()}</p>
          <p className="dim">◇ the intended answer · compare, don't grade</p>
          <div className="markdown"><PhoneMarkdown value={question.expectedAnswer} /></div>
          <div className="actions">
            <button className="primary block" type="button"
              onClick={() => onDone({ prompt: question.prompt, response: response.trim(), expected: question.expectedAnswer })}>{CHECK_DONE}</button>
          </div>
        </>
      )}
    </div>
  );
}

function Block({ block, extractionId, pageOpen, onPage }: {
  block: PhoneReaderBlock & { page?: number | null };
  extractionId: string;
  pageOpen: boolean;
  onPage: () => void;
}) {
  const page = typeof block.page === "number" ? block.page : null;
  if (block.withheld) {
    return <p className="dim withheld" data-span={block.spanId ?? undefined} data-withheld="">A passage held out for your exam. It isn't shown here.</p>;
  }
  const view = block.health?.recommendedView ?? "derived";
  // §3.1: a block whose text doesn't read well shows its page instead, and says so; never garbled text silently.
  if (view === "crop_default" && page !== null) {
    return (
      <figure className="as-printed" data-span={block.spanId ?? undefined}>
        <PageImage ref_={extractionId} page={page} />
        <figcaption className="dim">as printed</figcaption>
      </figure>
    );
  }
  return (
    <div className="block" data-span={block.spanId ?? undefined}>
      <div className="markdown book-text"><PhoneMarkdown value={block.markdown} /></div>
      {page !== null ? (
        <button className="link quiet" type="button" aria-expanded={pageOpen} onClick={onPage}>
          {view === "warn_link" ? "This text may not read well · View the page" : "View the page"}
        </button>
      ) : null}
      {pageOpen && page !== null ? <PageImage ref_={extractionId} page={page} alt={view === "derived" ? block.markdown : null} /> : null}
    </div>
  );
}

/** The selected passages, by their blocks' spans (the server checks they are this reading's, §3.5). */
function readSelection(root: HTMLElement | null): PhoneSelection | null {
  if (!root || typeof window.getSelection !== "function") return null;
  const picked = window.getSelection();
  const asSelected = picked?.toString().trim() ?? "";
  if (!picked || !asSelected || picked.rangeCount === 0) return null;
  const range = picked.getRangeAt(0);
  // A formula in the passage is drawn several times over (KaTeX's layers): the quote takes it once, as its TeX.
  const quote = selectionQuote(range, asSelected).trim();
  const spans: string[] = [];
  for (const node of root.querySelectorAll<HTMLElement>("[data-span]")) {
    if (range.intersectsNode(node) && node.dataset.span) spans.push(node.dataset.span);
  }
  return spans.length ? { spanIds: spans, quote, ...(quote !== asSelected ? { anchorQuote: asSelected } : {}) } : null;
}
