// Living compare_table pad block (WB3 WC1, spec §4.1): gutter `⇄`, source columns with verbatim `§` quote,
// 1-line summary, per-cell `↻` refresh, cold-check veil, editable `› you` synthesis column, and `+ book` / `+ point`.
import { useEffect, useRef, useState } from "react";
import type { CellDraft } from "../store";

export interface CompareTableColumn {
  col_id: string;
  kind: "source" | "learner";
  title: string;
  extraction_id?: string;
  source_id?: string;
}

export interface CompareTableSourceCell {
  quote?: string;
  summary?: string;
  span_id?: string | null;
  extraction_id?: string;
  anchor?: Record<string, unknown>;
  refreshed_at?: string;
  veiled?: boolean;
}

export interface CompareTableLearnerCell {
  body_md?: string;
}

export interface CompareTableRow {
  row_id: string;
  prompt: string;
  prompt_provenance?: "learner" | "model" | "source" | "unknown";
  veiled?: boolean;
  cells: Record<string, CompareTableSourceCell & CompareTableLearnerCell>;
}

export interface CompareTablePayload {
  title?: string;
  columns: CompareTableColumn[];
  rows: CompareTableRow[];
}

/** What became of one save of a `› you` cell: stored; refused because another window wrote the cell since the edit
 *  began (`current`: its words now); or still waiting to reach the server. */
export type CellSaveOutcome = { status: "saved" } | { status: "conflict"; current: string } | { status: "unsaved" };

/** One `› you` cell being edited: the learner's words, the cell's words when the edit began (the base the save
 *  names; a later render never replaces it), and, after a refused save, the other window's words shown beside. */
interface CellEdit {
  draft: string;
  base: string;
  theirs?: string;
  saving?: boolean;
}

export interface CompareTableBlockProps {
  blockId: string;
  payload: CompareTablePayload;
  editable?: boolean;
  veiled?: boolean;
  /** `expectedBodyMd`: the cell's words when the edit began (another window may have written it since). The learner's
   *  words stay in the editor until the outcome says they were stored. */
  onEditYouCell?: (rowId: string, colId: string, bodyMd: string, expectedBodyMd: string) => Promise<CellSaveOutcome> | void;
  /** Where unresolved cell edits outlive this editor (the desk store): read once as it mounts, written as they change.
   *  Closing the window or leaving the desks unmounts the editor, and the words exist nowhere else. */
  held?: { drafts: Record<string, CellDraft>; hold: (drafts: Record<string, CellDraft>) => void };
  onAddSource?: (title: string) => void;
  onAddRow?: (prompt: string) => void;
  onRefreshCell?: (rowId: string, colId: string) => void;
  onOpenPassage?: (extractionId: string, spanId: string | null, sourceId?: string | null) => void;
}

export function CompareTableBlock({
  blockId,
  payload,
  editable = true,
  veiled = false,
  onEditYouCell,
  held,
  onAddSource,
  onAddRow,
  onRefreshCell,
  onOpenPassage,
}: CompareTableBlockProps) {
  const columns = Array.isArray(payload?.columns) ? payload.columns : [];
  const rows = Array.isArray(payload?.rows) ? payload.rows : [];
  const [edits, setEdits] = useState<Record<string, CellEdit>>(() => ({ ...(held?.drafts ?? {}) }));
  const editsRef = useRef(edits);
  editsRef.current = edits;
  const heldRef = useRef(held);
  heldRef.current = held;
  useEffect(() => {
    // Only words not stored: an edit merely focused (its draft its base) is nothing to keep.
    const unresolved: Record<string, CellDraft> = {};
    for (const [key, { draft, base, theirs }] of Object.entries(edits)) {
      if (draft !== base || theirs !== undefined) unresolved[key] = theirs === undefined ? { draft, base } : { draft, base, theirs };
    }
    heldRef.current?.hold(unresolved);
  }, [edits]);
  const [addingPoint, setAddingPoint] = useState(false);
  const [pointDraft, setPointDraft] = useState("");
  const [addingBook, setAddingBook] = useState(false);
  const [bookDraft, setBookDraft] = useState("");

  const cellKey = (rowId: string, colId: string) => `${rowId}:${colId}`;

  const settle = (key: string, saved: string, outcome: CellSaveOutcome) => {
    setEdits((prev) => {
      const edit = prev[key];
      if (!edit) return prev;
      if (outcome.status === "conflict") return { ...prev, [key]: { draft: edit.draft, base: outcome.current, theirs: outcome.current } };
      if (outcome.status === "unsaved") return { ...prev, [key]: { ...edit, saving: false } };
      // Stored: words typed while it was on its way are a new edit on top of what was stored.
      if (edit.draft === saved) {
        const { [key]: _done, ...rest } = prev;
        return rest;
      }
      return { ...prev, [key]: { draft: edit.draft, base: saved } };
    });
  };

  const save = (rowId: string, colId: string) => {
    const key = cellKey(rowId, colId);
    const edit = editsRef.current[key];
    // One save at a time: a second blur while one is on its way would name the same base again.
    if (!edit || edit.saving) return;
    if (edit.draft === edit.base) {
      setEdits(({ [key]: _same, ...rest }) => rest);
      return;
    }
    const outcome = onEditYouCell?.(rowId, colId, edit.draft, edit.base);
    if (!outcome) {
      setEdits(({ [key]: _sent, ...rest }) => rest);
      return;
    }
    setEdits((prev) => ({ ...prev, [key]: { ...edit, saving: true } }));
    void outcome.then((result) => settle(key, edit.draft, result), () => settle(key, edit.draft, { status: "unsaved" }));
  };

  const submitPoint = () => {
    const trimmed = pointDraft.trim();
    if (!trimmed) return;
    onAddRow?.(trimmed);
    setPointDraft("");
    setAddingPoint(false);
  };

  const submitBook = () => {
    const trimmed = bookDraft.trim();
    if (!trimmed) return;
    onAddSource?.(trimmed);
    setBookDraft("");
    setAddingBook(false);
  };

  return (
    <div className="wb3-compare-table" data-compare-table={blockId}>
      {payload?.title ? <div className="wb3-ct-title">⇄ {payload.title}</div> : null}
      <div className="wb3-ct-scroll">
        <table className="wb3-ct-grid">
          <thead>
            <tr>
              <th scope="col" className="wb3-ct-col-point">Point</th>
              {columns.map((col) => (
                <th
                  key={col.col_id}
                  scope="col"
                  className={col.kind === "learner" ? "wb3-ct-col-you" : "wb3-ct-col-src"}
                >
                  {col.kind === "learner" ? `› ${col.title || "you"}` : `§ ${col.title || col.col_id}`}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.row_id} data-ct-row={row.row_id} data-veiled={veiled || row.veiled ? "yes" : "no"}>
                <th scope="row" className="wb3-ct-prompt">
                  <span>{row.prompt}</span>
                </th>
                {columns.map((col) => {
                  const cell = row.cells?.[col.col_id] ?? {};
                  if (col.kind === "learner") {
                    const key = cellKey(row.row_id, col.col_id);
                    const shown = cell.body_md ?? "";
                    const edit = edits[key];
                    return (
                      <td key={col.col_id} className="wb3-ct-cell-you" data-emits="yes">
                        <textarea
                          className="wb3-ct-you-input"
                          data-desk-typing=""
                          aria-label={`Your synthesis for ${row.prompt}`}
                          value={edit ? edit.draft : shown}
                          readOnly={!editable}
                          placeholder="› your synthesis…"
                          rows={2}
                          onFocus={() => {
                            // The base is the cell as the edit begins; a read arriving while typing never moves it.
                            setEdits((prev) => (prev[key] ? prev : { ...prev, [key]: { draft: shown, base: shown } }));
                          }}
                          onChange={(event) => {
                            const next = event.target.value;
                            setEdits((prev) => ({ ...prev, [key]: { ...(prev[key] ?? { base: shown }), draft: next } }));
                          }}
                          onBlur={() => save(row.row_id, col.col_id)}
                        />
                        {edit?.theirs !== undefined ? (
                          <div className="wb3-ct-conflict" role="status">
                            <p>This cell changed in another window. Yours is kept here until you save again.</p>
                            <div className="wb3-ct-theirs" aria-label="The other window's words">{edit.theirs || "(empty)"}</div>
                          </div>
                        ) : null}
                      </td>
                    );
                  }
                  const isVeiled = Boolean(veiled || row.veiled || cell.veiled);
                  if (isVeiled) {
                    return (
                      <td key={col.col_id} className="wb3-ct-cell-src veiled" data-veiled="yes">
                        <span className="wb3-ct-veil">veiled during cold check</span>
                      </td>
                    );
                  }
                  const extId = cell.extraction_id ?? col.extraction_id ?? null;
                  const spanId = cell.span_id ?? null;
                  return (
                    <td key={col.col_id} className="wb3-ct-cell-src" data-ct-cell={`${row.row_id}:${col.col_id}`}>
                      {cell.quote ? (
                        <div className="wb3-ct-quote">
                          {extId && onOpenPassage ? (
                            <button
                              type="button"
                              className="wb3-ct-quote-link"
                              onClick={() => onOpenPassage(extId, spanId, col.source_id ?? null)}
                            >
                              § “{cell.quote}”
                            </button>
                          ) : (
                            <span>§ “{cell.quote}”</span>
                          )}
                        </div>
                      ) : null}
                      {cell.summary ? <div className="wb3-ct-summary">{cell.summary}</div> : null}
                      {editable && onRefreshCell ? (
                        <button
                          type="button"
                          className="wb3-ct-refresh"
                          aria-label={`Refresh ${col.title} for ${row.prompt}`}
                          title="Refresh this cell"
                          onClick={() => onRefreshCell(row.row_id, col.col_id)}
                        >
                          ↻
                        </button>
                      ) : null}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {editable ? (
        <div className="wb3-ct-actions">
          {addingBook ? (
            <span className="wb3-ct-inline-form">
              <input
                type="text"
                data-desk-typing=""
                aria-label="Book or source title"
                placeholder="Book or section title…"
                value={bookDraft}
                onChange={(e) => setBookDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    submitBook();
                  } else if (e.key === "Escape") {
                    setAddingBook(false);
                    setBookDraft("");
                  }
                }}
              />
              <button type="button" onClick={submitBook}>Add</button>
              <button type="button" onClick={() => { setAddingBook(false); setBookDraft(""); }}>Cancel</button>
            </span>
          ) : (
            <button type="button" className="wb3-ct-add-book" onClick={() => setAddingBook(true)}>+ book</button>
          )}
          {addingPoint ? (
            <span className="wb3-ct-inline-form">
              <input
                type="text"
                data-desk-typing=""
                aria-label="New comparison point"
                placeholder="Comparison point…"
                value={pointDraft}
                onChange={(e) => setPointDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    submitPoint();
                  } else if (e.key === "Escape") {
                    setAddingPoint(false);
                    setPointDraft("");
                  }
                }}
              />
              <button type="button" onClick={submitPoint}>Add</button>
              <button type="button" onClick={() => { setAddingPoint(false); setPointDraft(""); }}>Cancel</button>
            </span>
          ) : (
            <button type="button" className="wb3-ct-add-point" onClick={() => setAddingPoint(true)}>+ point</button>
          )}
        </div>
      ) : null}
    </div>
  );
}
