// What tutor help showed of the answer, in feedback's words (UX audit P6, criterion O11; the reveal design §2.4-§2.5).
//
// The sidecar sends, per tutor reply shown before this answer, what it was judged to show: per rubric criterion
// "showed", "showed part of" or "didn't show", with the reply's own words that showed it (`helpReveals`). Feedback puts
// each quote under the criterion it covered, in the reply's own words and with the time the reply was shown; a reply
// that wasn't checked (not yet, or the check gave no answer) says so in one line, because then the old word count
// decided how the answer was counted. A check that came after the submit changed nothing about this answer, and is
// marked so. The desktop and the phone render the same lines from this module; the words are the UX audit's to change.
//
// Display only: nothing here is read by grading, scheduling, evidence or replay. Plain words: no "rubric", no
// "verdict", no internal names.
import type { FeedbackBundle, HelpRevealDto, HelpRevealStatus } from "../api/dto";

/** One line about what a reply showed: the lead words, and the reply's own words (`quote`) when there are some. */
export interface HelpLine {
  /** The reply it is about. */
  displayId: string;
  /** What the line says, in full, before any quote. */
  text: string;
  /** The reply's own words that showed it, or null. */
  quote: string | null;
  /** The quote is the reply's whole shown text (the screen may fold it behind "the whole reply"). */
  wholeReply: boolean;
}

/** Everything feedback says about what help showed. */
export interface HelpRevealView {
  /** Lines under each criterion the screen shows, by criterion id, oldest reply first. */
  byCriterion: Record<string, HelpLine[]>;
  /** Lines about a reply as a whole, below the criteria: not checked, nothing shown, gave the answer away, the answer
   *  word for word, or a quote whose criterion the screen doesn't show. Oldest first. */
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
const COUNTED_BY_WORDS = "so this answer was counted by the words that reply shares with the full answer";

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

/** The line under a criterion one reply covered. */
function criterionLine(partial: boolean, whole: boolean, at: string, onScreen: boolean): string {
  const help = partial ? `${HELP_MARK} with some help:` : `${HELP_MARK} with help:`;
  const what = onScreen
    ? partial ? "part of this step" : "this step"
    : partial ? "part of a step of the answer" : "a step of the answer";
  return whole
    ? `${help} the tutor's whole reply at ${at} showed you ${what}`
    : `${help} the tutor showed you ${what} at ${at}`;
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
      view.replyLines.push(line(`LearnLoop hasn't yet read what the tutor's reply at ${at} gave away, ${COUNTED_BY_WORDS}.`));
      continue;
    }
    if (reply.status !== "ok") {
      const reason = NOT_CHECKED_REASON[reply.status as keyof typeof NOT_CHECKED_REASON] ?? NOT_CHECKED_FALLBACK;
      view.replyLines.push(line(`LearnLoop couldn't tell what the tutor's reply at ${at} gave away (${reason}), ${COUNTED_BY_WORDS}.`));
      continue;
    }
    const covered = reply.criteria.filter((row) => row.revealed === "true" || row.revealed === "partial");
    for (const row of covered) {
      const quote = row.quote?.trim() ? row.quote : null;
      const whole = wholeReply(reply, row.start, row.end);
      const shown = onScreen.has(row.criterionId);
      const text = late(reply, criterionLine(row.revealed === "partial", whole, at, shown));
      if (shown) (view.byCriterion[row.criterionId] ??= []).push(line(text, quote, whole));
      else view.replyLines.push(line(text, quote, whole));
    }
    if (reply.keyStated) {
      view.replyLines.push(line(late(reply, `The tutor's reply at ${at} had the full answer in it, word for word.`)));
    } else if (covered.length === 0) {
      view.replyLines.push(line(late(reply, reply.gaveAwayAnswer
        ? `The tutor's reply at ${at} gave the answer away.`
        : `The tutor's reply at ${at} didn't give any of this answer away.`)));
    }
  }
  return view;
}

/** The lines that say how help counted toward this answer, for the top of feedback: practice with help (by the check
 *  or by the word count), and what a check that came after the submit means. */
export function helpCountLines(
  f: Pick<FeedbackBundle, "autoPrimed" | "primed" | "revealPrimedBy" | "helpReveals">
): string[] {
  const lines: string[] = [];
  if (f.autoPrimed) {
    lines.push(f.revealPrimedBy === "verdict" ? COUNTED_BY_CHECK_LINE : COUNTED_BY_WORDS_LINE);
  } else if (f.primed) {
    lines.push(PRACTICE_WITH_HELP_LINE);
  }
  if ((f.helpReveals ?? []).some((reply) => reply.status === "ok" && reply.arrivedAfterSubmit)) {
    lines.push(FOUND_AFTER_LINE);
  }
  return lines;
}
