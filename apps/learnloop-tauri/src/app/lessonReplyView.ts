// What the practice screen says about a new lesson reply, from the serve and the latest re-read.
//
// Two places can name the reply: the server's Check once banner (a Check once made practice says "a new lesson reply
// covers this" as its cause when the reply alone did it) and, elsewhere, the screen's own quiet line. The serve words
// the banner for its answer; the re-read (`practice.lesson_reply_line`) gives back the answer and the banner worded
// for it now, so the two change together: a reply that is no longer new takes the cause back to today's words, and a
// reply that became new rewords it. While the answer is unknown (from a return until a read succeeds, or after one
// fails) nothing affirmative is said: no quiet line, and a banner that names the reply keeps only its consequence. A
// read that finds the item no longer a Check once (answered or ended elsewhere) keeps only the consequence too, whatever
// cause the banner gave: its promise of a later check may no longer hold. Pure: no reads, no state.
import { PRACTICE_CONSEQUENCE_ONLY } from "../copy/lessonReplies";

/** A successful re-read: the answer and the Check once banner worded for it (null when the item is not a Check once
 *  made practice now). */
export interface LessonReplyReading {
  line: boolean;
  practiceBanner: string | null;
}

/** The serve's own intent view, as far as this needs it. */
export interface ServedCheckView {
  banner?: string | null;
  cold?: boolean;
  beingAnsweredIn?: string | null;
}

export function lessonReplyView(input: {
  /** The screen is one the line belongs on (ordinary practice, not a short check, a held item, teach-back, a check on
   *  your own, or an answer already taken with help). */
  mayShow: boolean;
  /** The serve's `lessonReplyLine`. */
  servedLine: boolean;
  /** The serve's intent view when it is the one on screen (not a short check's own), else null. */
  servedCheck: ServedCheckView | null;
  /** Any banner is on screen (where one is, it already says what the quiet line would). */
  bannerOnScreen: boolean;
  /** The latest successful re-read since this serve, or null. */
  reading: LessonReplyReading | null;
  unknown: boolean;
}): { line: boolean; banner: string | null } {
  const { mayShow, servedLine, servedCheck, bannerOnScreen, reading, unknown } = input;
  const knownLine = reading ? reading.line : servedLine;
  // A Check once made practice: the one banner whose cause can name the reply (a cold banner never does, and "being
  // answered in the Reader" only shows while an inline check is open, when the answer is no).
  const practiceMade = servedCheck !== null && Boolean(servedCheck.banner) && !servedCheck.cold && !servedCheck.beingAnsweredIn;
  let banner: string | null = null;
  if (practiceMade) {
    if (reading && reading.practiceBanner == null) {
      // Read since the serve: not a Check once made practice any more.
      banner = PRACTICE_CONSEQUENCE_ONLY;
    } else {
      const latest = reading?.practiceBanner ?? servedCheck.banner ?? null;
      // The server words the banner by the answer it read with it.
      const namesReply = reading ? reading.line : servedLine;
      banner = namesReply && (unknown || !knownLine) ? PRACTICE_CONSEQUENCE_ONLY : latest;
    }
  }
  // A banner reduced to its consequence names no reply, so it does not stand in for the line.
  const bannerSaysIt = bannerOnScreen && banner !== PRACTICE_CONSEQUENCE_ONLY;
  return { line: mayShow && !unknown && knownLine && !bannerSaysIt, banner };
}
