// Instruct hand-off IH1 (spec_instruct_handoff_v1 §4): the full page feedback's Next opens when the plan's next step
// is a lesson offer. Before this the step fell through to Today, where the card was one element among others and the
// learner may never have seen it.
//
// The sentence is fixed: "This looks like something to learn. Start a {minutes} minute lesson on {topic}?" with the
// offer's own duration (already rounded for display by the sidecar) and its topic's title. Under it, the router's own
// words, but only a model's rationale when its guard let it through (`whyKind === "model_written"`); otherwise the
// plain reason for the lesson. Start answers the offer's own decision and opens the lesson at once, in one tap;
// nothing else ever starts a lesson. Never a modal, and nothing on it starts anything by itself.
import { useId, type CSSProperties } from "react";
import type { PlanLessonOfferStepDto, SomethingElseChosenDto } from "../../api/dto";
import { PrimaryAction, QuietAction } from "../../components/PlainParts";
import { COLOR, FONT_MONO } from "../../components/term";
import { ModelVoice } from "../reader/voices";
import type { LessonEntry } from "../LessonScreen";
import { useLessonOfferActions, useOfferShown, type OfferResponse } from "./LessonOfferBlock";
import { OfferWhy, offerReasonLine } from "./offerWords";
import { SomethingElse } from "./SomethingElse";

/** The sentence's first clause, shown as its own quiet line above the ask. */
const OFFER_LEAD = "This looks like something to learn.";

/** The page's one sentence, kept in one place so the wording is pinned by a test. */
export function offerSentence(minutes: number, topic: string): string {
  return `${OFFER_LEAD} Start a ${minutes} minute lesson on ${topic}?`;
}

export function LessonOfferPage({
  step,
  sessionId,
  onStartLesson,
  onAnswered,
  onGone,
  onError,
  onSomethingElse
}: {
  step: PlanLessonOfferStepDto;
  sessionId: string | null;
  /** Opens the lesson the learner started (a TE1 lesson whose origin is this block's decision). */
  onStartLesson?: (entry: LessonEntry) => void;
  /** The offer was answered: the plan goes on (or, after Start, the lesson has opened). */
  onAnswered: (response: OfferResponse) => void;
  /** IH2: a newer decision replaced this offer while the page was up, so no answer can land: the host closes the page. */
  onGone?: () => void;
  onError: (message: string) => void;
  /** IH3: "Something else would help" was chosen and served (the offer ends superseded). The host opens what it served. */
  onSomethingElse?: (result: SomethingElseChosenDto) => void;
}) {
  const offer = step.offer;
  const { busy, respond } = useLessonOfferActions({ offer, sessionId, onStartLesson, onAnswered, onGone, onError });
  useOfferShown(offer, "offer_page", sessionId);
  const altLabelId = useId();

  const { suggestion, alternatives } = offer;
  const rationale = step.whyKind === "model_written" && step.why ? step.why : null;
  const stored = offerReasonLine(suggestion);
  return (
    <section aria-label="A lesson you could take now" data-testid="lesson-offer-page"
             style={{ maxWidth: 640, margin: "48px auto", padding: "0 16px", fontFamily: FONT_MONO, color: COLOR.text }}>
      <div data-testid="lesson-offer-card"
           style={{ border: `1px solid ${COLOR.border}`, background: COLOR.bgElev, padding: "18px 20px 16px" }}>
        <div data-testid="lesson-offer-kicker" style={KICKER}>
          Lesson offer
        </div>
        {/* The spec's one sentence, verbatim (its text is `offerSentence`): the lead is the quiet first line, the ask
            the large second one with the topic emphasised. */}
        <div data-testid="lesson-offer-sentence" style={{ marginTop: 10 }}>
          <span style={{ display: "block", fontSize: 13, color: COLOR.textDim, lineHeight: 1.5 }}>{OFFER_LEAD}</span>
          {" "}
          <span data-testid="lesson-offer-ask" style={{ display: "block", fontSize: 18, lineHeight: 1.45, marginTop: 2 }}>
            {"Start a "}
            <span data-testid="lesson-offer-minutes" style={{ color: COLOR.amber }}>{offer.minutes} minute</span>
            {" lesson on "}
            <strong data-testid="lesson-offer-topic" style={{ fontWeight: 700, color: COLOR.text }}>{suggestion.title}</strong>
            {"?"}
          </span>
        </div>
        {/* Why: a model's rationale in the model's voice (only when its guard let it through), else the plain reason;
            who suggested it, always, as a meaning label under it. */}
        <div data-testid="lesson-offer-reason" style={{ display: "flex", flexDirection: "column", gap: 4, marginTop: 12 }}>
          {rationale ? (
            <ModelVoice first>{rationale}</ModelVoice>
          ) : (
            <span style={{ fontSize: 13, color: COLOR.textDim, lineHeight: 1.5 }}>{stored}</span>
          )}
          {/* L0: the planner's tail under why? ▸, and the stored reason there when a model's rationale took the line. */}
          <OfferWhy label={offer.whyLabel} extra={rationale && stored ? stored : undefined} />
        </div>
        <div data-testid="lesson-offer-actions" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 10, marginTop: 18 }}>
          <PrimaryAction disabled={busy} onClick={() => void respond("accepted")}>Start</PrimaryAction>
          <QuietAction disabled={busy} onClick={() => void respond("declined")}>Not right now</QuietAction>
        </div>
        {alternatives.length > 0 ? (
          <div data-testid="lesson-offer-alternatives"
               style={{ marginTop: 18, paddingTop: 12, borderTop: `1px solid ${COLOR.border}` }}>
            <div id={altLabelId} style={{ ...KICKER, color: COLOR.textFaint, fontWeight: 400, marginBottom: 4 }}>
              Or another topic
            </div>
            <ul aria-labelledby={altLabelId} style={{ listStyle: "none", margin: 0, padding: 0 }}>
              {alternatives.map((alternative, index) => (
                <li key={alternative.ref}>
                  <button type="button" className="lesson-offer-alt" disabled={busy}
                          aria-label={`Or: ${alternative.title}`}
                          aria-describedby={offerReasonLine(alternative) ? `${altLabelId}-why-${index}` : undefined}
                          onClick={() => void respond("chose_alternative", alternative)}>
                    <span aria-hidden="true" className="lesson-offer-alt-mark">›</span>
                    <span className="lesson-offer-alt-title">{alternative.title}</span>
                    {offerReasonLine(alternative) ? (
                      <span id={`${altLabelId}-why-${index}`} className="lesson-offer-alt-why">{offerReasonLine(alternative)}</span>
                    ) : null}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>
      {/* IH3 (spec §6): the quiet "Something else would help" link, under the actions. The page is the plan's own
          pick, so that option is left off it. */}
      <div data-testid="lesson-offer-something-else-slot" style={{ marginTop: 12, padding: "0 2px" }}>
        {onSomethingElse ? (
          <SomethingElse sessionId={sessionId} surface="offer_page" hidePlansPick canStartLesson={Boolean(onStartLesson)}
                         onChosen={onSomethingElse} onError={onError} />
        ) : null}
      </div>
    </section>
  );
}

/** The page's small spaced label (the app's section labels: Today's and Proposals' kickers). */
const KICKER: CSSProperties = {
  fontSize: 10, letterSpacing: "0.14em", textTransform: "uppercase", fontWeight: 700, color: COLOR.amber
};
