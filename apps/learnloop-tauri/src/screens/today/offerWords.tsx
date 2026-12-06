// A lesson offer's words, shared by Today's card, the plan's offer block and the offer page: the headline
// ("Learn X now? · about 15 min"), the one line of the stored reason, and "why? ▸" holding the planner's tail.
//
// The reason line is picked by the stored reason's code, which every offer carries. The server's sentence is kept
// for every code but `below_band`: its "LearnLoop expects it to be hard for you right now." reads as a verdict on the
// learner, and changing it on the server would change the planner model's prompt, which reads those words. So the
// learner's screens say it their own way, and the dated `cold_missed` sentence (the server's, from the miss itself)
// is shown as it comes.
import { useState, type ReactNode } from "react";
import type { LessonSuggestionEntryDto } from "../../api/dto";
import { DetailsToggle } from "../../components/PlainParts";
import { COLOR } from "../../components/term";

/** The words a learner's screen shows for a stored reason, where they differ from the server's. */
export const OFFER_REASON_DISPLAY: Readonly<Partial<Record<LessonSuggestionEntryDto["reason"], string>>> = Object.freeze({
  below_band: "Questions on it are likely to be hard right now.",
});

/** The offer's one reason line, from its stored reason (empty when the record carries none). */
export function offerReasonLine(entry: { reason?: LessonSuggestionEntryDto["reason"] | null; why?: string | null }): string {
  return (entry.reason ? OFFER_REASON_DISPLAY[entry.reason] : undefined) ?? entry.why ?? "";
}

/** "Learn X now? · about 15 min". */
export function OfferHeadline({ title, minutes }: { title: string; minutes: number }) {
  return (
    <div data-testid="lesson-offer-headline" style={{ color: COLOR.text }}>
      Learn <strong>{title}</strong> now? <span style={{ color: COLOR.textDim }}>· about {minutes} min</span>
    </div>
  );
}

/** "why? ▸": the planner's tail ("Suggested by LearnLoop's planner."), and anything else the line above left out. */
export function OfferWhy({ label, extra }: { label: string; extra?: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <div style={{ marginTop: 4 }}>
      <DetailsToggle open={open} onToggle={() => setOpen((was) => !was)} label="why?" style={{ textDecoration: "none" }} />
      {open ? (
        <div data-testid="lesson-offer-why" style={{ marginTop: 6, padding: "6px 12px", borderLeft: `2px solid ${COLOR.border}`,
                                                    color: COLOR.textDim, fontSize: 12 }}>
          {extra ? <div>{extra}</div> : null}
          <div>{label.endsWith(".") ? label : `${label}.`}</div>
        </div>
      ) : null}
    </div>
  );
}
