import { useEffect, useRef, type ReactNode } from "react";
import type { ReadingPathChoice, ReadingPathDepth, ReadingPathDto, ReadingPathExerciseDto, ReadingPathSectionDto, ReaderGuideSectionDto } from "../../api/dto";
import { offeredChoice, READING_PATH_COPY as COPY } from "./readingPath";
import { sectionWords } from "./readerShared";

export interface ReadingPathMapContext {
  title: string;
  sections: ReaderGuideSectionDto[];
  currentId: string | null;
  readIds: ReadonlySet<string>;
  location: (section: ReaderGuideSectionDto) => string | null;
  enabled: boolean;
  onClose: () => void;
  onGuide: () => void;
  alternatives?: ReactNode;
}

export function ReadingPathMap({ context, path, busy, onDepth, onJump, onOverride, onExercise, status }: {
  context: ReadingPathMapContext;
  path: ReadingPathDto | null;
  busy: boolean;
  onDepth: (depth: ReadingPathDepth) => void;
  onJump: (spanId: string, continueReading?: boolean) => void;
  onOverride: (section: ReadingPathSectionDto, choice: ReadingPathChoice) => void;
  onExercise: (exercise: ReadingPathExerciseDto, sectionId: string) => void;
  status: ReactNode;
}) {
  const dialog = useRef<HTMLDivElement>(null);
  const currentRow = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const previous = document.activeElement;
    dialog.current?.focus({ preventScroll: true });
    const row = currentRow.current;
    if (row?.offsetTop && row.offsetParent instanceof HTMLElement) {
      row.offsetParent.scrollTop = Math.max(0, row.offsetTop - 40);
    }
    return () => {
      if (previous instanceof HTMLElement && previous.isConnected && document.activeElement === document.body) {
        previous.focus({ preventScroll: true });
      }
    };
  }, []);

  const { title, sections, currentId, readIds, location, enabled, onClose, onGuide, alternatives } = context;
  const withheld = path?.status === "withheld";
  const byId = new Map(path?.sections.map((section) => [section.sectionId, section]));
  const current = sections.find((section) => section.id === currentId);
  const next = path?.next ? sections.find((section) => section.id === path.next?.sectionId) : undefined;
  const resume = next ?? current ?? sections[0];
  const nextEntry = next ? byId.get(next.id) : undefined;

  return (
    <div ref={dialog} className="ovl gpath desk-book-path" role="dialog" aria-label="Reading path" tabIndex={-1}
      data-window-path="" onKeyDown={(event) => {
        const typing = event.target instanceof HTMLElement && Boolean(event.target.closest("input, textarea, [contenteditable]"));
        if (event.defaultPrevented || typing || (event.key !== "Escape" && !(event.key === "p" && !event.altKey && !event.ctrlKey && !event.metaKey))) return;
        event.preventDefault();
        event.stopPropagation();
        onClose();
      }}>
      <div className="gp-l">
        <span className="gb-lab">Reading path</span>
        <h3>{title}</h3>
        {!withheld && path && path.depths.length > 0 ? (
          <div className="gp-depth" role="group" aria-label={COPY.ask}>
            <div className="gb-lab">{COPY.ask}</div>
            {path.depths.map((depth) => (
              <button key={depth.id} type="button" className={`gp-d${path.depth === depth.id ? " on" : ""}`}
                aria-pressed={path.depth === depth.id} disabled={busy} onClick={() => onDepth(depth.id)}>
                <b>{depth.label}</b><span className="t">{depth.means}</span>
              </button>
            ))}
          </div>
        ) : null}
        {enabled ? status : null}
        {!withheld ? <button type="button" className="act" onClick={onGuide}>Reading guide</button> : null}
      </div>
      <div className="desk-book-path-route">
        {withheld ? null : <>
          {resume ? (
            <div className="desk-book-path-next">
              {current ? <div className="desk-book-path-here">You’re here · {sectionWords(current.label)}{location(current) ? ` · ${location(current)}` : ""}</div> : null}
              <button type="button" className="act" onClick={() => {
                if (current && (!next || next.id === current.id)) onClose();
                else onJump(path?.next?.spanId ?? resume.startSpanId, true);
              }}>{next && next.id !== current?.id ? `Continue with ${sectionWords(next.label)}` : "Continue reading"}</button>
              {nextEntry?.reason ? <p>{nextEntry.reasonBy === "model" ? "LearnLoop suggests this · " : ""}{nextEntry.reason}</p> : null}
            </div>
          ) : null}
          <div className="desk-book-path-outline">
            <div className="gb-lab">Sections in reading order</div>
            {sections.length === 0 ? <p>Section headings aren’t available yet.</p> : sections.map((section) => {
              const entry = byId.get(section.id);
              const here = currentId === section.id;
              const read = readIds.has(section.id);
              const recommended = entry?.effectiveLabel === "core" || entry?.effectiveLabel === "prerequisite";
              const choice = entry?.override ? "none" : entry ? offeredChoice(entry) : null;
              const label = entry?.effectiveLabel === "core" ? "Recommended"
                : entry?.effectiveLabel === "prerequisite" ? "Background"
                : entry?.effectiveLabel === "enrichment" ? "Optional" : entry?.chip;
              return (
                <div key={section.id} ref={here ? currentRow : null} data-reading-path-section={section.id}
                  className={`desk-book-path-row${here ? " here" : ""}${entry && !recommended ? " optional" : ""}`}>
                  <button type="button" aria-current={here ? "location" : undefined} onClick={() => onJump(section.startSpanId)}>
                    <span className="desk-book-path-location">{location(section)}</span>
                    <span>{sectionWords(section.label)}</span>
                    <span className="desk-book-path-state">{[read ? "Read" : null, label].filter(Boolean).join(" · ")}</span>
                  </button>
                  {entry ? (
                    <details>
                      <summary aria-label={`Why this section? ${sectionWords(section.label)}`}>Why?</summary>
                      <p>{entry.reasonBy === "model" ? "LearnLoop’s suggestion · " : ""}{entry.reason}</p>
                      {choice ? <button type="button" disabled={busy} onClick={() => onOverride(entry, choice)}>
                        {choice === "none" ? "Undo your choice" : choice === "skip" ? "Skip it" : "Read it anyway"}
                      </button> : null}
                      {entry.exercise ? <button type="button" onClick={() => onExercise(entry.exercise!, section.id)}>{entry.exercise.label}</button> : null}
                    </details>
                  ) : null}
                </div>
              );
            })}
            {alternatives}
          </div>
        </>}
      </div>
      <button type="button" className="gp-close" aria-label="Close reading path" onClick={onClose}>esc</button>
    </div>
  );
}
