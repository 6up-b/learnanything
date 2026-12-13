// Feedback's top line when a lesson reply the learner had not had on screen is what made the answer practice (the fact
// recorded when the answer was counted): it replaces the tutor line and the help line, whether the reveal count or a
// later check's own reading made it practice. Every other answer keeps today's words.
import { describe, expect, it } from "vitest";
import type { FeedbackBundle, HelpRevealDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { LESSON_REPLY_SENTENCES } from "../copy/lessonReplies";
import {
  COUNTED_BY_CHECK_LINE,
  COUNTED_BY_WORDS_LINE,
  FOUND_AFTER_LINE,
  LESSON_REPLY_FEEDBACK_LINE,
  PRACTICE_WITH_HELP_LINE,
  helpCountLines
} from "./helpReveals";

type Counted = Pick<FeedbackBundle, "autoPrimed" | "primed" | "revealPrimedBy" | "helpReveals" | "lessonReplyPrimed">;
const base: Counted = { autoPrimed: false, primed: false };

function lateReply(): HelpRevealDto {
  return { displayId: "q1", displayedAt: "2026-12-13T09:00:00Z", status: "ok", gaveAwayAnswer: false, criteria: [],
           inForceAtSubmit: false, arrivedAfterSubmit: true, keyStated: false, shownLength: 100, matchingCriteria: [] };
}

describe("feedback on an answer a new lesson reply made practice", () => {
  it("the lesson line replaces the tutor line and the help line, also when autoPrimed is false", () => {
    // The reveal count made it practice: the lesson line, never "the tutor had already shown".
    expect(helpCountLines({ ...base, autoPrimed: true, primed: true, lessonReplyPrimed: true }))
      .toEqual([LESSON_REPLY_FEEDBACK_LINE]);
    expect(helpCountLines({ ...base, autoPrimed: true, primed: true, revealPrimedBy: "count", lessonReplyPrimed: true }))
      .toEqual([LESSON_REPLY_FEEDBACK_LINE]);
    // A later check's own reading made it practice (no reveal count): the lesson line, never "◌ Practice with help."
    expect(helpCountLines({ ...base, autoPrimed: false, primed: true, lessonReplyPrimed: true }))
      .toEqual([LESSON_REPLY_FEEDBACK_LINE]);
    // What a late read of tutor help means is still said beside it.
    expect(helpCountLines({ ...base, autoPrimed: true, primed: true, lessonReplyPrimed: true, helpReveals: [lateReply()] }))
      .toEqual([LESSON_REPLY_FEEDBACK_LINE, FOUND_AFTER_LINE]);
    const said = helpCountLines({ ...base, autoPrimed: true, primed: true, lessonReplyPrimed: true }).join(" ");
    expect(said).not.toMatch(/\b(shown|seen|read|opened)\b/i);
  });

  it("other answers keep today's constants", () => {
    for (const flag of [false, undefined]) {
      const f = { ...base, lessonReplyPrimed: flag };
      expect(helpCountLines({ ...f, autoPrimed: true, primed: true, revealPrimedBy: "verdict" })).toEqual([COUNTED_BY_CHECK_LINE]);
      expect(helpCountLines({ ...f, autoPrimed: true, primed: true, revealPrimedBy: "count" })).toEqual([COUNTED_BY_WORDS_LINE]);
      expect(helpCountLines({ ...f, autoPrimed: true, primed: true })).toEqual([COUNTED_BY_WORDS_LINE]);
      expect(helpCountLines({ ...f, primed: true })).toEqual([PRACTICE_WITH_HELP_LINE]);
      expect(helpCountLines(f)).toEqual([]);
    }
    // The constants themselves are today's words.
    expect(COUNTED_BY_WORDS_LINE).toBe("Counted as practice with help: the tutor had already shown part of this answer.");
    expect(COUNTED_BY_CHECK_LINE).toBe("Counted as practice with help: the tutor had already shown you the answer.");
    expect(PRACTICE_WITH_HELP_LINE).toBe("◌ Practice with help.");
  });

  it("every lesson-reply sentence is in plain words", () => {
    for (const sentence of LESSON_REPLY_SENTENCES) expect(findJargon(sentence)).toEqual([]);
    expect(LESSON_REPLY_SENTENCES).toContain(LESSON_REPLY_FEEDBACK_LINE);
  });
});
