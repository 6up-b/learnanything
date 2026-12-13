// What the phone's question screen says about a new lesson reply, from the serve and the latest re-read.
//
// The phone shows both of the server's sentences that can name the reply: the Check once made practice banner and,
// unlike the desktop, a withdrawn check's message ("this question no longer counts as a check"). The server rewords
// either one's cause when lesson replies the learner has not had on the desktop's screen are, alone, what made the
// answer practice. Where a reworded sentence is on screen it already says what the quiet line would, so the quiet line
// appears only where none is. The re-read gives back the answer and both sentences worded for it now, and all three
// change together: a reply no longer new takes the cause back to today's words, and a reply that became new rewords
// it. While the answer is unknown (from a return until a read succeeds, or after one fails) nothing affirmative is
// said: no quiet line, and a sentence that names the reply keeps only its consequence. The banner follows the
// desktop's rule exactly (`lessonReplyView`); the withdrawn message follows the same rule. Pure: no reads, no state.
import type { IntentCheckDto, LessonReplyLineDto } from "@desktop/api/dto";
import { lessonReplyView } from "@desktop/app/lessonReplyView";
import { WITHDRAWN_CONSEQUENCE_ONLY } from "@desktop/copy/lessonReplies";

/** The serve's eligibility decision for a cold check it could not take: the one whose message the server rewords. */
export const ANSWER_SHOWN_REASON = "cold_check_answer_shown";

export interface ServedEligibility {
  reason?: string | null;
  message?: string | null;
}

/** A successful re-read, as the screen keeps it. */
export interface PhoneLessonReplyReading {
  line: boolean;
  practiceBanner: string | null;
  withdrawnMessage: string | null;
}

/** A host's answer as a reading, or a failure when the host says it could not read it (not an answer). */
export function readingOf(result: LessonReplyLineDto): PhoneLessonReplyReading {
  if (result.readFailed) throw new Error("lesson reply line not read");
  return {
    line: result.lessonReplyLine === true,
    practiceBanner: result.practiceBanner ?? null,
    withdrawnMessage: result.withdrawnMessage ?? null
  };
}

export function phoneLessonReplyView(input: {
  /** The screen is one the line belongs on (ordinary practice or a Check once made practice). */
  mayShow: boolean;
  /** The serve's `lessonReplyLine`. */
  servedLine: boolean;
  /** The serve's own intent view, when the line may show; else null (a short check's or a held item's never changes). */
  servedCheck: IntentCheckDto | null;
  /** The serve's eligibility, when it has one. */
  servedEligibility: ServedEligibility | null;
  /** The latest successful re-read since this serve, or null. */
  reading: PhoneLessonReplyReading | null;
  unknown: boolean;
}): { line: boolean; banner: string | null; eligibilityMessage: string | null } {
  const { mayShow, servedLine, servedCheck, servedEligibility, reading, unknown } = input;
  const knownLine = reading ? reading.line : servedLine;
  // The withdrawn check's message is reworded only for its own reason; any other message passes as served.
  const withdrawn = mayShow && servedEligibility?.reason === ANSWER_SHOWN_REASON && Boolean(servedEligibility.message);
  let eligibilityMessage = servedEligibility?.message ?? null;
  if (withdrawn) {
    const latest = reading?.withdrawnMessage ?? eligibilityMessage;
    // The server words the message by the answer it read with it.
    const namesReply = reading?.withdrawnMessage != null ? reading.line : servedLine;
    eligibilityMessage = namesReply && (unknown || !knownLine) ? WITHDRAWN_CONSEQUENCE_ONLY : latest;
  }
  const view = lessonReplyView({
    mayShow,
    servedLine,
    servedCheck,
    // A withdrawn check's message, like a banner, already names the reply when the line is true.
    bannerOnScreen: Boolean(servedCheck?.banner) || withdrawn,
    reading: reading ? { line: reading.line, practiceBanner: reading.practiceBanner } : null,
    unknown
  });
  return { line: view.line, banner: view.banner, eligibilityMessage };
}
