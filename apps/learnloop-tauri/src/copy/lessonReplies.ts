// What the app says about a lesson reply the learner has not had on screen yet.
//
// A lesson can answer while the learner is elsewhere, and that reply already counts as help on its topic: an answer
// there counts as practice. "A new reply" claims only that the reply came after the learner last had that lesson on
// screen, never that they did or did not read it, so nothing here says "shown", "seen", "read" or "opened" about the
// learner. Only Today names the lesson, because there the button leads to that lesson itself; the practice screen and
// feedback name none (two lessons can share a topic, and the question is already on screen). The server's own
// sentences for the same case (the practice banner, the withdrawn check, the refused check) live beside their
// decisions in Python. A pure module: the phone reads it through `@desktop`.

/** Today's row for a lesson with a new reply: the words before and after its title (the title is set in bold). */
export const NEW_REPLY_LEAD = "Your lesson on";
export const NEW_REPLY_TAIL = "has a new reply";

/** Today's row for a lesson with a new reply, as one sentence. */
export function lessonNewReplyLine(title: string): string {
  return `${NEW_REPLY_LEAD} ${title} ${NEW_REPLY_TAIL}`;
}

/** The phone's Today has no way to open a lesson (the phone serves none, and only the desktop's lesson screen counts
 *  as having it on screen), so its row says where to read the reply instead of offering a button. */
export const READ_IT_ON_YOUR_DESKTOP = "· read it on your desktop.";

/** The phone's row for a lesson with a new reply, as one sentence. */
export function lessonNewReplyOnDesktopLine(title: string): string {
  return `${lessonNewReplyLine(title)} ${READ_IT_ON_YOUR_DESKTOP}`;
}

/** The button on that row. It opens the lesson exactly as Continue does; only its name says why to open it now. */
export const READ_IT = "Read it";

/** The quiet line above a question that a new lesson reply alone makes practice. No button: the question is already
 *  on screen, and the way to the lesson is Today's row. */
export const LESSON_REPLY_PRACTICE_LINE = "A new lesson reply covers this, so this answer will count as practice.";

/** The Check once made practice banner's consequence alone, said while it is not known whether a new lesson reply is
 *  still its cause (from a return until a read succeeds, or after one fails), and when a read finds the item is no
 *  longer a Check once (answered or ended elsewhere): the cause the server gave may no longer hold, and this question
 *  is still practice. It promises nothing about a later check, which may no longer exist. */
export const PRACTICE_CONSEQUENCE_ONLY = "Practice: this one isn't your check on your own.";

/** The withdrawn check's message reduced to its consequence, said on the phone (the one screen that shows that
 *  message) while it is not known whether a new lesson reply is still its cause, for the same reason as above. */
export const WITHDRAWN_CONSEQUENCE_ONLY = "Practice: this question no longer counts as a check.";

/** Feedback's line when the reply the learner had not had on screen is what made the answer practice. */
export const LESSON_REPLY_FEEDBACK_LINE = "A new lesson reply covered this answer, so it counts as practice.";

/** Every sentence above, for the plain-words checks. */
export const LESSON_REPLY_SENTENCES: readonly string[] = [
  lessonNewReplyLine("Dot product"),
  lessonNewReplyOnDesktopLine("Dot product"),
  READ_IT,
  LESSON_REPLY_PRACTICE_LINE,
  PRACTICE_CONSEQUENCE_ONLY,
  WITHDRAWN_CONSEQUENCE_ONLY,
  LESSON_REPLY_FEEDBACK_LINE
];
