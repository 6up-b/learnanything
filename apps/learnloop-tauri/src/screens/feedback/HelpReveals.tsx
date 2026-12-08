// What tutor help showed of the answer, as feedback lines (UX audit P6): the line's words, then the reply's own words
// in quotes. A quote that is the whole reply folds behind "the whole reply ▸". A quote is the answer's own words, so it
// shows only while the full answer may (`quotes`: the acknowledged answer display covers the screen); without it the
// line still says help was shown. The words come from app/helpReveals.
import { useState } from "react";
import { type HelpLine, WHOLE_REPLY_LABEL } from "../../app/helpReveals";
import { COLOR } from "../../components/term";
import { quietLine, quietLink } from "../../components/PlainParts";
import { MarkdownMath } from "../../render/MarkdownMath";

function Quote({ quote }: { quote: string }) {
  return (
    <div className="markdown" data-testid="help-quote" style={{ color: COLOR.text, fontSize: 12, lineHeight: 1.55, marginLeft: 14 }}>
      <MarkdownMath value={`“${quote}”`} />
    </div>
  );
}

function Line({ line, quotes }: { line: HelpLine; quotes: boolean }) {
  const [open, setOpen] = useState(false);
  if (!quotes || !line.quote) {
    return <div data-testid="help-line" data-display={line.displayId} style={quietLine}><span>{line.text}</span></div>;
  }
  return (
    <div data-testid="help-line" data-display={line.displayId} style={quietLine}>
      <span>{line.text}{line.quote && !line.wholeReply ? " —" : ""}</span>
      {line.quote && line.wholeReply ? (
        <>
          {" "}
          <button type="button" style={quietLink} aria-expanded={open} onClick={() => setOpen((value) => !value)}>
            {`${WHOLE_REPLY_LABEL} ${open ? "▾" : "▸"}`}
          </button>
          {open ? <Quote quote={line.quote} /> : null}
        </>
      ) : null}
      {line.quote && !line.wholeReply ? <Quote quote={line.quote} /> : null}
    </div>
  );
}

/** Lines about what help showed; nothing when there are none. */
export function HelpLines({ lines, quotes, indent = 0, testId }: {
  lines: readonly HelpLine[] | undefined;
  /** The answer may show now (its display acknowledged and covering): the quotes show too. */
  quotes: boolean;
  indent?: number;
  testId?: string;
}) {
  if (!lines || lines.length === 0) return null;
  return (
    <div data-testid={testId} style={{ display: "grid", gap: 2, marginLeft: indent }}>
      {lines.map((line, index) => <Line key={`${line.displayId}-${index}`} line={line} quotes={quotes} />)}
    </div>
  );
}
