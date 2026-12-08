// UX Phase 4.2: the feedback surface (docs/specs/ux_learnloop_v1.md §7.5, W5b).
//
// Was I right? What does a full answer look like next to mine? What is the one
// thing to do now? Then Next. The surface holds a verdict in words, the
// question, the learner's answer beside a full answer, the criteria as plain
// ✓ / ✗ lines, one sentence on what went wrong (the diagnosis when it lands,
// the grader's note until then, updated in place), ONE next step and Next.
// Everything else (the score in numbers, what the grader looked for, the
// diagnosis, causal attribution, provenance) is one click away, behind
// "details ▸", which the screen renders below.
//
// A grade held for review is the grader's provisional score and counts for
// nothing: it says "Held for review" and never shows a score.
//
// The question is the one the learner was given. The full answer and the
// criteria are the ones the grade stands on, as the bundle sends them
// (`answeredSource`): the assessment contract its grading epoch cites (Codex
// review F5); never today's key beside an older grade, nor the original key
// beside a regrade that read the corrected item (re-review F9). When the question has changed
// since it was graded and nothing recorded gives back what it was graded
// against, the surface says so and shows no full answer and no maximum of the
// later question (final verification F9). Showing the full answer is an
// exposure, charged to the reveal ledger for as long as it is on screen
// (`useAnswerExposure`, Codex review F1, re-review F1, final verification F1).
import { useRef, useEffect } from "react";
import type { CriterionEvidenceRowDto, FeedbackBundle, GuidedRedoDto, PracticeItemDetail } from "../../api/dto";
import { criterionAssessed } from "../../api/dto";
import type { DiagnosisCardState } from "../../components/DiagnosisCard";
import { ItemPresentation } from "../../components/ItemPresentation";
import { DetailsToggle, PrimaryAction, QuietAction, VoicePanel, quietLine, quietLink } from "../../components/PlainParts";
import { useAnswerExposure, type ExposureStatus } from "./answerExposure";
import { HelpLines } from "./HelpReveals";
import { hasQuotes, helpCountLines, helpRevealView, withoutHelp } from "../../app/helpReveals";
import { COLOR } from "../../components/term";
import { Waiting } from "../../components/Waiting";
import { WAITING_COPY } from "../../copy/waiting";
import { MarkdownMath } from "../../render/MarkdownMath";
import {
  expectedAnswerText,
  type FeedbackOrigin,
  HELD_GRADE_LINE,
  ORIGIN_LABEL,
  PROVISIONAL_GRADE_LINE,
  unestablishedRepairCopy,
  VERDICT_TEXT,
  type Verdict
} from "../../app/practiceFeedback";

/** The quiet link beside the one step that opens a lesson on the question's topic. */
export const TEACH_ME_LABEL = "Teach me this ▸";

/** The one next step the surface offers besides Next (§7.5). */
export interface FeedbackNextStep {
  label: string;
  busy?: boolean;
  onRun: () => void;
}

/** "I think I was right": a one-line box, and the regrade in place. */
export interface FeedbackContest {
  available: boolean;
  open: boolean;
  reason: string;
  busy: boolean;
  note: string | null;
  onOpen: () => void;
  onCancel: () => void;
  onReason: (reason: string) => void;
  onSend: () => void;
}

export interface FeedbackWhy {
  open: boolean;
  onToggle: () => void;
  causes: string[];
  showed: string[];
  mechanism: string | null;
  madeBefore: { attemptId: string; date: string | null; quote: string | null }[];
  /** "this doesn't sound right": the single diagnosis verdict. */
  onNotRight: (() => void) | null;
  notRightRecorded: boolean;
}

function fmtDay(iso: string | null): string {
  if (!iso) return "earlier";
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? "earlier"
    : date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

/** Nothing recorded says which version of the question this grade read
 *  (round 3 F9, `answeredSource: "unrecorded"`): no key, criteria or maximum
 *  is presented as graded. */
export function gradedVersionUnrecorded(f: FeedbackBundle): boolean {
  return f.answeredSource === "unrecorded";
}

/** The plain line that says so, and the label of the current answer shown instead. */
export const UNRECORDED_VERSION_LINE = "The version of this question it was graded against wasn't kept.";
export const CURRENT_ANSWER_TITLE = "The answer as the question reads now";
export const CURRENT_ANSWER_NOTE = "It may not be the one this was graded against.";

/** The full answer the grade stands on, as the bundle sends it (the contract
 *  its grading epoch cites, or what a regrade that just ran read); none when
 *  that is unrecorded. Only a bundle that sends no source (an older sidecar)
 *  leaves the screen to read the item, which it re-reads after a regrade. */
export function answeredFullAnswer(f: FeedbackBundle, item: PracticeItemDetail | null): string {
  if (gradedVersionUnrecorded(f)) return "";
  const frozen = f.answeredExpectedAnswer;
  if (frozen !== undefined && frozen !== null) return expectedAnswerText(frozen).trim();
  return item ? expectedAnswerText(item.expectedAnswer).trim() : "";
}

/** The current answer, shown (labelled as such) when the graded one is unrecorded. */
export function currentAnswerForUnrecorded(f: FeedbackBundle, item: PracticeItemDetail | null): string {
  return gradedVersionUnrecorded(f) && item ? expectedAnswerText(item.expectedAnswer).trim() : "";
}

/** The criteria rows with the descriptions and points the grade stands on
 *  (Codex review F5); a criterion the record does not name keeps the row's
 *  own. Matched on the id each frozen row carries (re-review F8). */
export function answeredCriterionRows(f: FeedbackBundle): CriterionEvidenceRowDto[] {
  const frozen = f.answeredCriteria;
  if (!frozen) return f.criterionEvidence;
  const byId = new Map(frozen.map((criterion) => [criterion.criterionId, criterion]));
  return f.criterionEvidence.map((row) => {
    const criterion = byId.get(row.criterionId);
    return criterion
      ? { ...row, criterionDescription: criterion.description, pointsPossible: criterion.pointsPossible }
      : row;
  });
}

/** A rubric line the answer did not fully meet, as the feedback showed it (✗, or ◐ when it earned part). */
export type MissedRubricLine = { text: string; partly: boolean };

/** A guided redo as the practice screen shows it: the sidecar's context, and the rubric lines the answer missed, which
 *  the screen that started the redo had on show. The context's `redoInstruction` is the repair suggestion's rationale,
 *  written for the system, so it is never shown; these lines are what to fix. */
export type RedoContext = GuidedRedoDto & { missedLines?: readonly MissedRubricLine[] };

/** The lines the feedback marked ✗ or ◐, in its words; none where it showed no lines (a held grade, an unrecorded
 *  version). */
export function missedRubricLines(f: FeedbackBundle): MissedRubricLine[] {
  if (f.heldForReview === true || gradedVersionUnrecorded(f)) return [];
  return answeredCriterionRows(f)
    .filter((row) => criterionAssessed(row) && row.pointsAwarded < row.pointsPossible && row.criterionDescription.trim())
    .map((row) => ({ text: row.criterionDescription.trim(), partly: row.pointsAwarded > 0 }));
}

/** The maximum the grade is out of: the one the bundle sends (re-review F9);
 *  without one, the item's, unless the graded version is unrecorded, when only
 *  a maximum recorded with the grade is given (never the item's: round 3 F9). */
export function answeredMaxPoints(f: FeedbackBundle): number | null {
  if (typeof f.answeredMaxPoints === "number") return f.answeredMaxPoints;
  return gradedVersionUnrecorded(f) ? null : f.maxPoints;
}

/** "6 / 8", or "6 points" when no maximum is known. */
export function scoreOutOf(score: number, max: number | null, digits = 0): string {
  const points = digits > 0 ? score.toFixed(digits) : String(score);
  if (max !== null) return `${points} / ${digits > 0 ? max.toFixed(digits) : String(max)}`;
  return `${points} point${score === 1 ? "" : "s"}`;
}

/** What shows in the answer's place while no committed row covers it. */
export function AnswerWaiting({ status, onShow }: { status: ExposureStatus; onShow: () => void }) {
  if (status === "away") {
    return (
      <span style={{ color: COLOR.textDim, fontSize: 13 }}>
        Hidden while you were away.{" "}
        <button type="button" style={quietLink} onClick={onShow}>Show it ▸</button>
      </span>
    );
  }
  if (status === "unavailable") {
    return (
      <span style={{ color: COLOR.textDim, fontSize: 13 }}>
        It can't be shown right now.{" "}
        <button type="button" style={quietLink} onClick={onShow}>Try again ▸</button>
      </span>
    );
  }
  return <span style={{ color: COLOR.textDim, fontSize: 13 }}>One moment…</span>;
}

/** The quiet honesty lines that qualify the grade, in a few plain words. */
function honestyLines(f: FeedbackBundle, followupHeld: boolean): string[] {
  // Practice with help, by a read of the tutor's help or by the word count, and what a late read means; nothing of
  // what help showed while a follow-up holds the feedback.
  const lines: string[] = helpCountLines(withoutHelp(f, followupHeld));
  const check = f.coldCheckResult;
  if (check) {
    const when = fmtDay(check.instructedAt);
    lines.push(
      check.claim === "repair_confirmed"
        ? `This was the check on your own for the fix from ${when}: it held.`
        : check.claim === "escalated_unrepaired"
          ? `This was the check on your own for the fix from ${when}: it didn't hold yet, so the fix comes back with more support.`
          : check.claim === "repair_effect_unestablished"
            ? unestablishedRepairCopy(check)
            : `This was the check on your own for the fix from ${when}: no verdict this time.`
    );
  }
  return lines;
}

export function FeedbackSurface({
  feedback: f,
  item,
  verdict,
  origin,
  diagnosis,
  matchedCorrection,
  onBack,
  nextLabel,
  nextNote = null,
  advancing,
  onNext,
  step,
  contest,
  why,
  provisional,
  onShowProvisional,
  detailsOpen,
  onToggleDetails,
  recordAnswerDisplay,
  answerCovered = false,
  followupHeld = false,
  teach = null
}: {
  feedback: FeedbackBundle;
  item: PracticeItemDetail | null;
  verdict: Verdict;
  origin: FeedbackOrigin;
  diagnosis: DiagnosisCardState;
  /** A matched mix-up's authored correction, when one is matched. */
  matchedCorrection: string | null;
  onBack: () => void;
  /** Where Next goes (the plan's next step, the next item, the book). */
  nextLabel: string;
  /** A line under Next about what became of a question Today offered (kept for a later check), or null. */
  nextNote?: string | null;
  advancing: boolean;
  onNext: () => void;
  step: FeedbackNextStep | null;
  contest: FeedbackContest;
  why: FeedbackWhy;
  provisional: boolean;
  onShowProvisional: () => void;
  detailsOpen: boolean;
  onToggleDetails: () => void;
  /** Write one routine display row for the full answer (its display id names
   *  the row; a retry reuses it). The answer shows only while a committed row
   *  covers it (round 3 F1). */
  recordAnswerDisplay?: (attemptId: string, displayId: string) => Promise<unknown>;
  /** An overlay covers the surface (the repair step, the inspector, Ask). */
  answerCovered?: boolean;
  /** A follow-up holds this feedback: nothing of what tutor help showed is shown (the server blanks it too). */
  followupHeld?: boolean;
  /** "Teach me this ▸" after the one step: a lesson on this question's topic, as the learner's own request. The host
   *  passes it only where help may be given (a miss, not held, no check open, lessons able to open). */
  teach?: FeedbackNextStep | null;
}) {
  const held = verdict === "held";
  const unrecorded = gradedVersionUnrecorded(f);
  const presentation = f.answeredPresentation ?? item?.presentation ?? null;
  const fullAnswer = answeredFullAnswer(f, item);
  const currentAnswer = currentAnswerForUnrecorded(f, item);
  const shownAnswer = fullAnswer || currentAnswer;
  const criteria = answeredCriterionRows(f);
  const criteriaShown = !held && !unrecorded && criteria.length > 0;
  // What tutor help showed, under the criterion it covered (UX audit P6); the rest in lines below the criteria.
  const help = helpRevealView(withoutHelp(f, followupHeld), criteriaShown ? criteria.map((row) => row.criterionId) : []);
  const quotes = hasQuotes(help);
  const learnerAnswer = (f.learnerAnswerMd ?? "").trim();
  // The answer shown (the graded one, or the current one labelled as such) is
  // an exposure: it is on screen only while a committed row covers it. A quote
  // of what tutor help showed is the answer's own words: the same gate shows it.
  const exposure = useAnswerExposure(
    f.attemptId,
    (Boolean(shownAnswer) || quotes) && !answerCovered,
    recordAnswerDisplay ? (displayId) => recordAnswerDisplay(f.attemptId, displayId) : undefined
  );
  const diagnosisSummary =
    diagnosis.status === "done" && diagnosis.card?.cardEnabled !== false ? diagnosis.card?.summaryMd?.trim() || null : null;
  const sentence = diagnosisSummary
    ?? (matchedCorrection ? `You may be mixing two ideas up. ${matchedCorrection}` : null)
    ?? (f.feedbackMd?.trim() || null);
  const prerequisite = diagnosis.status === "done" ? diagnosis.card?.prerequisiteGap ?? null : null;
  const whyHasContent =
    why.causes.length > 0 ||
    why.showed.length > 0 ||
    Boolean(why.mechanism) ||
    why.madeBefore.length > 0 ||
    why.onNotRight !== null ||
    why.notRightRecorded;
  const contestBox = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (contest.open) contestBox.current?.focus();
  }, [contest.open]);
  const tone = verdict === "right" ? COLOR.green : verdict === "partly" ? COLOR.amber : COLOR.text;

  return (
    <div style={{ maxWidth: 900 }} data-testid="feedback-surface">
      {/* The header: where the attempt came from, and the topic. */}
      <div style={{ display: "flex", alignItems: "baseline", gap: 12, marginBottom: 16, fontSize: 13 }}>
        <button type="button" onClick={onBack} style={{ ...quietLink, fontSize: 13, color: COLOR.amberLink }}>
          ← {ORIGIN_LABEL[origin]}
        </button>
        <span style={{ flex: 1 }} />
        <span style={{ color: COLOR.textDim }}>{f.learningObjectTitle}</span>
      </div>

      {/* The verdict in words, and who graded it. */}
      <div style={{ display: "flex", alignItems: "baseline", gap: 14, flexWrap: "wrap" }}>
        <div style={{ fontSize: 24, fontWeight: 600, color: tone }} data-testid="feedback-verdict">
          {VERDICT_TEXT[verdict]}
        </div>
        <span style={{ flex: 1 }} />
        {f.gradingSource === "self" ? (
          <span style={quietLine}>graded by you</span>
        ) : (
          <span style={{ ...quietLine, display: "inline-flex", gap: 6, alignItems: "baseline" }}>
            <span>◇ graded by AI</span>
            {contest.available && !contest.open ? (
              <>
                <span aria-hidden="true">·</span>
                <button type="button" style={quietLink} onClick={contest.onOpen}>I think I was right ▸</button>
              </>
            ) : null}
          </span>
        )}
      </div>
      {held ? (
        <div style={{ ...quietLine, marginTop: 6 }}>
          {HELD_GRADE_LINE}
        </div>
      ) : null}
      {provisional ? (
        <div style={{ marginTop: 6 }}>
          <button type="button" style={quietLink} onClick={onShowProvisional}>
            {`${PROVISIONAL_GRADE_LINE} ▸`}
          </button>
        </div>
      ) : null}
      {honestyLines(f, followupHeld).map((line) => (
        <div key={line} style={{ ...quietLine, marginTop: 4 }}>{line}</div>
      ))}
      {unrecorded ? (
        <div style={{ ...quietLine, marginTop: 4 }} data-testid="graded-version-unrecorded">{UNRECORDED_VERSION_LINE}</div>
      ) : null}

      {/* "I think I was right": one line, the regrade in place. */}
      {contest.open ? (
        <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 10, flexWrap: "wrap" }}>
          <input
            ref={contestBox}
            className="text-input"
            aria-label="Why you think you were right (optional)"
            placeholder="Why? One line, optional"
            value={contest.reason}
            disabled={contest.busy}
            onChange={(event) => contest.onReason(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                contest.onSend();
              } else if (event.key === "Escape") {
                event.preventDefault();
                contest.onCancel();
              }
            }}
            style={{ flex: "1 1 320px", fontSize: 13 }}
          />
          <QuietAction onClick={contest.onSend} disabled={contest.busy}>
            {contest.busy ? "Looking again…" : "Look again"}
          </QuietAction>
          <button type="button" style={quietLink} onClick={contest.onCancel} disabled={contest.busy}>never mind</button>
        </div>
      ) : null}
      {contest.note ? <div style={{ ...quietLine, marginTop: 8 }} role="status">{contest.note}</div> : null}

      {/* The question, as it was given. */}
      {presentation ? (
        <div style={{ marginTop: 16, color: COLOR.textDim, fontSize: 13 }} data-testid="feedback-question">
          <ItemPresentation presentation={presentation} />
        </div>
      ) : null}

      {/* The learner's answer beside a full answer. */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
          gap: 12,
          marginTop: 14
        }}
      >
        <VoicePanel mark="›" title="You wrote">
          {learnerAnswer ? <MarkdownMath value={learnerAnswer} /> : <span style={{ color: COLOR.textDim }}>(nothing written)</span>}
          {f.learnerExplanationMd ? (
            <div style={{ marginTop: 6, color: COLOR.textDim, fontSize: 12 }}>
              Why: <MarkdownMath value={f.learnerExplanationMd} />
            </div>
          ) : null}
        </VoicePanel>
        {shownAnswer ? (
          <VoicePanel mark="◇" title={fullAnswer ? "A full answer" : CURRENT_ANSWER_TITLE}>
            {exposure.shown ? (
              <>
                <MarkdownMath value={shownAnswer} />
                {fullAnswer ? null : (
                  <div style={{ marginTop: 6, color: COLOR.textDim, fontSize: 12 }}>{CURRENT_ANSWER_NOTE}</div>
                )}
              </>
            ) : (
              <AnswerWaiting status={exposure.status} onShow={exposure.show} />
            )}
          </VoicePanel>
        ) : null}
      </div>

      {/* The criteria as plain ✓ / ✗ lines; a criterion the answer's route
          never exercised is a quiet "·" line. */}
      {criteriaShown ? (
        <div style={{ marginTop: 14, display: "grid", gap: 4, fontSize: 13 }}>
          {criteria.map((row) => {
            const assessed = criterionAssessed(row);
            const full = row.pointsAwarded >= row.pointsPossible;
            const some = row.pointsAwarded > 0;
            const mark = !assessed ? "·" : full ? "✓" : some ? "◐" : "✗";
            const color = !assessed ? COLOR.textFaint : full ? COLOR.green : some ? COLOR.amber : COLOR.red;
            return (
              <div key={row.criterionId} data-criterion={row.criterionId}>
                <div style={{ display: "flex", gap: 10 }}>
                  <span aria-hidden="true" style={{ color, width: 14, textAlign: "center" }}>{mark}</span>
                  <span style={{ color: assessed ? COLOR.text : COLOR.textDim }}>
                    {row.criterionDescription}
                    {!assessed ? <span style={{ color: COLOR.textFaint }}> · not judged</span> : null}
                  </span>
                </div>
                <HelpLines lines={help.byCriterion[row.criterionId]} quotes={exposure.shown} indent={24} />
              </div>
            );
          })}
        </div>
      ) : null}

      {help.replyLines.length > 0 ? (
        <div style={{ marginTop: 10 }}>
          <HelpLines lines={help.replyLines} quotes={exposure.shown} testId="help-reply-lines" />
        </div>
      ) : null}
      {/* With no full answer on screen, the quotes' own way back after "away" (the panel above has its own). */}
      {quotes && !shownAnswer && !exposure.shown ? (
        <div style={{ marginTop: 4 }} data-testid="help-quotes-waiting">
          <AnswerWaiting status={exposure.status} onShow={exposure.show} />
        </div>
      ) : null}

      {/* The look into a miss is still running: the sentence below changes when it lands, and nothing said so
          (the phone says it in these words). No time is claimed: the walks timed it at 1 to 10 s, too few to say. */}
      {diagnosis.status === "pending" ? (
        <Waiting testId="diagnosis-wait" line={WAITING_COPY.lookingIntoAnswer} style={{ marginTop: 14 }} />
      ) : null}

      {/* One sentence on what went wrong; it updates in place when the
          diagnosis lands. */}
      {sentence || prerequisite || (whyHasContent && verdict !== "right") ? (
        <div style={{ marginTop: 14, fontSize: 13, lineHeight: 1.6, color: COLOR.text }} data-testid="feedback-sentence">
          {sentence ? <MarkdownMath value={sentence} /> : null}
          {prerequisite ? <div style={{ marginTop: 4 }}>This needs {prerequisite.title} first.</div> : null}
          {whyHasContent ? (
            <div style={{ marginTop: 4 }}>
              <DetailsToggle open={why.open} onToggle={why.onToggle} label="why?" />
            </div>
          ) : null}
        </div>
      ) : null}
      {why.open && whyHasContent ? (
        <div style={{ marginTop: 8, padding: "10px 14px", borderLeft: `2px solid ${COLOR.border}`, ...quietLine }}>
          {why.causes.length > 0 ? (
            <div>
              <div>Possible causes</div>
              {why.causes.map((cause) => <div key={cause} style={{ color: COLOR.text }}>· {cause}</div>)}
            </div>
          ) : null}
          {why.showed.length > 0 ? (
            <div style={{ marginTop: 6 }}>
              <div>What you already showed</div>
              {why.showed.map((line) => <div key={line} style={{ color: COLOR.text }}>✓ {line}</div>)}
            </div>
          ) : null}
          {why.mechanism ? (
            <div style={{ marginTop: 6 }}>How it happens: <span style={{ color: COLOR.text }}>{why.mechanism}</span></div>
          ) : null}
          {why.madeBefore.length > 0 ? (
            <div style={{ marginTop: 6 }}>
              <div>You've made this mistake before</div>
              {why.madeBefore.map((citation) => (
                <div key={citation.attemptId}>
                  {fmtDay(citation.date)}
                  {citation.quote ? <span style={{ color: COLOR.text }}> “{citation.quote}”</span> : null}
                </div>
              ))}
            </div>
          ) : null}
          {why.onNotRight || why.notRightRecorded ? (
            <div style={{ marginTop: 8 }}>
              {why.notRightRecorded || !why.onNotRight ? (
                <span>Noted. Thanks.</span>
              ) : (
                <button type="button" style={quietLink} onClick={why.onNotRight}>this doesn't sound right</button>
              )}
            </div>
          ) : null}
        </div>
      ) : null}

      {/* Next, the one next step, and details. */}
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 20, flexWrap: "wrap" }}>
        <PrimaryAction hotkey="↵" onClick={onNext} disabled={advancing}>
          {advancing ? "Opening…" : "Next"}
        </PrimaryAction>
        {step ? (
          <QuietAction onClick={step.onRun} disabled={step.busy}>
            {step.busy ? "One moment…" : step.label}
          </QuietAction>
        ) : null}
        {teach ? (
          <button type="button" data-testid="feedback-teach-me" disabled={teach.busy} onClick={teach.onRun}
                  style={{ ...quietLink, color: COLOR.amberLink, textDecoration: "none" }}>
            {teach.busy ? "One moment…" : teach.label}
          </button>
        ) : null}
        <span style={{ ...quietLine, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
          {nextLabel}
        </span>
        <span style={{ flex: 1 }} />
        <DetailsToggle open={detailsOpen} onToggle={onToggleDetails} />
      </div>
      {nextNote ? (
        <div data-testid="feedback-next-note" role="status" style={{ ...quietLine, marginTop: 8 }}>
          {nextNote}
        </div>
      ) : null}
      {/* Next until the next step opens (the plan's choice can take seconds): "Opening…" on the button alone
          was the only sign. */}
      {advancing ? <Waiting testId="next-wait" line={WAITING_COPY.choosingNext} style={{ marginTop: 8 }} /> : null}
    </div>
  );
}
