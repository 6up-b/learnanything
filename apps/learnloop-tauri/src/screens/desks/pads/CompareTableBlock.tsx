// Living compare_table pad block (WB3 WC1, spec §4.1): gutter `⇄`, source columns with verbatim `§` quote,
// 1-line summary, per-cell `↻` refresh, cold-check veil, editable `› you` synthesis column, and `+ book` / `+ point`.
import { useState } from "react";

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

export interface CompareTableBlockProps {
  blockId: string;
  payload: CompareTablePayload;
  editable?: boolean;
  veiled?: boolean;
  /** `expectedBodyMd`: the cell's words as shown when the edit began (another window may have written it since). */
  onEditYouCell?: (rowId: string, colId: string, bodyMd: string, expectedBodyMd: string) => void;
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
  onAddSource,
  onAddRow,
  onRefreshCell,
  onOpenPassage,
}: CompareTableBlockProps) {
  const columns = Array.isArray(payload?.columns) ? payload.columns : [];
  const rows = Array.isArray(payload?.rows) ? payload.rows : [];
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [addingPoint, setAddingPoint] = useState(false);
  const [pointDraft, setPointDraft] = useState("");
  const [addingBook, setAddingBook] = useState(false);
  const [bookDraft, setBookDraft] = useState("");

  const cellKey = (rowId: string, colId: string) => `${rowId}:${colId}`;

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
                    const value = drafts[key] ?? cell.body_md ?? "";
                    return (
                      <td key={col.col_id} className="wb3-ct-cell-you" data-emits="yes">
                        <textarea
                          className="wb3-ct-you-input"
                          data-desk-typing=""
                          aria-label={`Your synthesis for ${row.prompt}`}
                          value={value}
                          readOnly={!editable}
                          placeholder="› your synthesis…"
                          rows={2}
                          onChange={(event) => {
                            const next = event.target.value;
                            setDrafts((prev) => ({ ...prev, [key]: next }));
                          }}
                          onBlur={() => {
                            const committed = drafts[key];
                            if (committed !== undefined && committed !== (cell.body_md ?? "")) {
                              onEditYouCell?.(row.row_id, col.col_id, committed, cell.body_md ?? "");
                            }
                          }}
                        />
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
