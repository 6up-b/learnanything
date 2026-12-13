// What tutor help showed of the answer, in feedback's words.
//
// The sidecar sends, per tutor reply shown before this answer, what it was judged to show: per rubric criterion
// "showed", "showed part of" or "didn't show", with the reply's own words that showed it (`helpReveals`). Feedback puts
// each quote under the criterion it covered (only when the judged criterion is the graded one, by id and wording; help
// judged against an earlier version of the question is said apart), in the reply's own words and with the time the
// reply was shown; a reply that wasn't read (not yet, or no answer came) says that the old word count read that reply.
// How the whole answer counted is the top line's (`revealPrimedBy`). A read that came after the submit changed nothing
// about this answer, and is marked so. The desktop and the phone render the same lines from this module.
//
// A quote is the answer's own words: the screens show it only while the full answer may show (the acknowledged answer
// display, `answerExposure`), and nothing of this while a follow-up holds the feedback (`withoutHelp`).
//
// Display only: nothing here is read by grading, scheduling, evidence or replay. Plain words: no "rubric", no
// "verdict", no internal names.
import type { FeedbackBundle, HelpRevealDto, HelpRevealStatus } from "../api/dto";
import { LESSON_REPLY_FEEDBACK_LINE } from "../copy/lessonReplies";

// Feedback's lesson-reply line sits with the lines it replaces; its words live with the other lesson-reply copy.
export { LESSON_REPLY_FEEDBACK_LINE };

/** One line about what a reply showed: the lead words, and the reply's own words (`quote`) when there are some. */
export interface HelpLine {
  /** The reply it is about. */
  displayId: string;
  /** What the line says, in full, before any quote. */
  text: string;
  /** The reply's own words that showed it, or null. The screen shows it only while the answer may show. */
  quote: string | null;
  /** The quote is the reply's whole shown text (the screen may fold it behind "the whole reply"). */
  wholeReply: boolean;
}

/** Everything feedback says about what help showed. */
export interface HelpRevealView {
  /** Lines under each criterion the screen shows, by criterion id, oldest reply first. */
  byCriterion: Record<string, HelpLine[]>;
  /** Lines about a reply as a whole, below the criteria: not read, nothing shown, gave the answer away, counted as
   *  containing the full answer, or a quote whose criterion the screen doesn't show (or that was judged against an
   *  earlier version of the question). Oldest first. */
  replyLines: HelpLine[];
}

/** The mark of help on a criterion's line (the same ◌ the practice screen uses for "practice with help"). */
export const HELP_MARK = "◌";
/** The suffix on a line whose check came after the submit. */
export const FOUND_AFTER = "found after you submitted";
/** The one line that says what the suffix means. */
export const FOUND_AFTER_LINE = `Anything marked “${FOUND_AFTER}” didn't change how this answer was counted.`;
/** The label of the fold that holds a quote that is the whole reply. */
export const WHOLE_REPLY_LABEL = "the whole reply";
/** Today's words when the word count made the answer practice with help (unchanged from before the checks). */
export const COUNTED_BY_WORDS_LINE = "Counted as practice with help: the tutor had already shown part of this answer.";
/** The words when a check of the tutor's help made it so. */
export const COUNTED_BY_CHECK_LINE = "Counted as practice with help: the tutor had already shown you the answer.";
/** An answer the learner chose to take as practice with help. */
export const PRACTICE_WITH_HELP_LINE = `${HELP_MARK} Practice with help.`;

/** Why a reply couldn't be checked, in a few plain words. */
export const NOT_CHECKED_REASON: Record<Exclude<HelpRevealStatus, "ok" | "pending">, string> = {
  unavailable: "the model that reads it wasn't available",
  refused: "today's spending limit was reached",
  failed: "the model that reads it failed",
  invalid: "the model's answer wasn't clear",
  no_rubric: "this question has nothing to compare it against",
  too_many_criteria: "this question has too many parts",
  no_input: "what it showed wasn't kept",
  budget_spent: "it ran out of tries"
};
const NOT_CHECKED_FALLBACK = "no answer came";
const READ_BY_WORDS = "so that reply was read by the words it shares with the full answer";

/** When the reply was shown: its time today, else its day and time. */
export function shownAt(iso: string, now: Date = new Date()): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "earlier";
  const time = date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
  return date.toDateString() === now.toDateString()
    ? time
    : `${date.toLocaleDateString(undefined, { month: "short", day: "numeric" })}, ${time}`;
}

function late(reply: HelpRevealDto, text: string): string {
  return reply.arrivedAfterSubmit ? `${text} · ${FOUND_AFTER}` : text;
}

function wholeReply(reply: HelpRevealDto, start: number | null | undefined, end: number | null | undefined): boolean {
  return typeof reply.shownLength === "number" && reply.shownLength > 0 && start === 0 && end === reply.shownLength;
}

/** Where a criterion's quote goes: under its line, below the criteria (its line isn't on screen), or below them as
 *  help on an earlier version (the judged criterion isn't the graded one). */
type Place = "here" | "elsewhere" | "earlier";

/** The line about a criterion one reply covered. */
function criterionLine(partial: boolean, whole: boolean, at: string, place: Place): string {
  const some = partial ? "some help" : "help";
  const help = place === "earlier"
    ? `${HELP_MARK} with ${some} on an earlier version of this question:`
    : `${HELP_MARK} with ${some}:`;
  const what = place === "here"
    ? partial ? "part of this step" : "this step"
    : place === "earlier"
      ? partial ? "part of a step" : "a step"
      : partial ? "part of a step of the answer" : "a step of the answer";
  return whole
    ? `${help} the tutor's whole reply at ${at} showed you ${what}`
    : `${help} the tutor showed you ${what} at ${at}`;
}

/** The bundle as feedback may read it while a follow-up holds it: nothing about what help showed (the server blanks
 *  it too). */
export function withoutHelp<T extends Pick<FeedbackBundle, "helpReveals" | "revealPrimedBy">>(f: T, held: boolean): T {
  return held ? { ...f, helpReveals: undefined, revealPrimedBy: undefined } : f;
}

/** Whether any line carries a quote (the answer's own words). */
export function hasQuotes(view: HelpRevealView): boolean {
  return [...Object.values(view.byCriterion).flat(), ...view.replyLines].some((line) => line.quote !== null);
}

/** What feedback says about the help shown before this answer; empty below the checks' tag or with no reply. */
export function helpRevealView(
  f: Pick<FeedbackBundle, "helpReveals">,
  shownCriterionIds: readonly string[],
  now: Date = new Date()
): HelpRevealView {
  const onScreen = new Set(shownCriterionIds);
  const view: HelpRevealView = { byCriterion: {}, replyLines: [] };
  for (const reply of f.helpReveals ?? []) {
    const at = shownAt(reply.displayedAt, now);
    const line = (text: string, quote: string | null = null, whole = false): HelpLine => ({
      displayId: reply.displayId, text, quote, wholeReply: whole
    });
    if (reply.status === "pending") {
      view.replyLines.push(line(`LearnLoop hasn't yet read what the tutor's reply at ${at} gave away, ${READ_BY_WORDS}.`));
      continue;
    }
    if (reply.status !== "ok") {
      const reason = NOT_CHECKED_REASON[reply.status as keyof typeof NOT_CHECKED_REASON] ?? NOT_CHECKED_FALLBACK;
      view.replyLines.push(line(`LearnLoop couldn't tell what the tutor's reply at ${at} gave away (${reason}), ${READ_BY_WORDS}.`));
      continue;
    }
    const covered = reply.criteria.filter((row) => row.revealed === "true" || row.revealed === "partial");
    // The graded criteria the judgment's own are (by id and wording); none known (an older sidecar, or the grade's
    // version unrecorded): no line is placed under a criterion.
    const graded = new Set(reply.matchingCriteria ?? []);
    for (const row of covered) {
      const quote = row.quote?.trim() ? row.quote : null;
      const whole = wholeReply(reply, row.start, row.end);
      const place: Place = reply.matchingCriteria && !graded.has(row.criterionId)
        ? "earlier"
        : graded.has(row.criterionId) && onScreen.has(row.criterionId) ? "here" : "elsewhere";
      const text = late(reply, criterionLine(row.revealed === "partial", whole, at, place));
      if (place === "here") (view.byCriterion[row.criterionId] ??= []).push(line(text, quote, whole));
      else view.replyLines.push(line(text, quote, whole));
    }
    if (reply.keyStated) {
      view.replyLines.push(line(late(reply, `The tutor's reply at ${at} was counted as containing the full answer.`)));
    } else if (covered.length === 0) {
      view.replyLines.push(line(late(reply, reply.gaveAwayAnswer
        ? `The tutor's reply at ${at} gave the answer away.`
        : `The tutor's reply at ${at} didn't give any of this answer away.`)));
    }
  }
  return view;
}

/** The lines that say how help counted toward this answer, for the top of feedback: practice with help (by the check
 *  or by the word count), and what a check that came after the submit means. When a lesson reply the learner had not
 *  had on screen is what made it practice (recorded when the answer was counted), that is said instead of the tutor
 *  line or the help line: those would say the tutor "showed" something the learner may never have had in front of
 *  them. It is said whether or not the reveal count made it practice, since a later check's own reading can too. */
export function helpCountLines(
  f: Pick<FeedbackBundle, "autoPrimed" | "primed" | "revealPrimedBy" | "helpReveals" | "lessonReplyPrimed">
): string[] {
  const lines: string[] = [];
  if (f.lessonReplyPrimed) {
    lines.push(LESSON_REPLY_FEEDBACK_LINE);
  } else if (f.autoPrimed) {
    lines.push(f.revealPrimedBy === "verdict" ? COUNTED_BY_CHECK_LINE : COUNTED_BY_WORDS_LINE);
  } else if (f.primed) {
    lines.push(PRACTICE_WITH_HELP_LINE);
  }
  if ((f.helpReveals ?? []).some((reply) => reply.status === "ok" && reply.arrivedAfterSubmit)) {
    lines.push(FOUND_AFTER_LINE);
  }
  return lines;
}
