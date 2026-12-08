// What tutor help showed of the answer, in feedback's words (app/helpReveals): every state of a reply and the lines
// that say how help counted. The words are plain: none of the glossary's internal terms, and never the names the
// design uses for the check itself.
import { describe, expect, it } from "vitest";
import type { FeedbackBundle, HelpRevealDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import {
  COUNTED_BY_CHECK_LINE,
  COUNTED_BY_WORDS_LINE,
  FOUND_AFTER,
  FOUND_AFTER_LINE,
  NOT_CHECKED_REASON,
  PRACTICE_WITH_HELP_LINE,
  hasQuotes,
  helpCountLines,
  helpRevealView,
  shownAt,
  withoutHelp
} from "./helpReveals";

const NOW = new Date("2026-12-08T18:30:00Z");
const AT = "2026-12-08T18:04:00Z";
const QUOTE = "an orthonormal basis of eigenvectors, so A = QDQᵀ";
const T = shownAt(AT, NOW);

function reply(over: Partial<HelpRevealDto> = {}): HelpRevealDto {
  return {
    displayId: "q1", displayedAt: AT, status: "ok", gaveAwayAnswer: false, criteria: [], inForceAtSubmit: true,
    arrivedAfterSubmit: false, keyStated: false, shownLength: 200, matchingCriteria: ["why", "result", "other"], ...over
  };
}

function view(replies: HelpRevealDto[] | undefined, shown: string[] = ["why", "result"]) {
  return helpRevealView({ helpReveals: replies }, shown, NOW);
}

/** Every word a view would put on screen. */
function words(v: ReturnType<typeof view>): string[] {
  return [...Object.values(v.byCriterion).flat(), ...v.replyLines].flatMap((line) => [line.text, line.quote ?? ""]);
}

function plain(texts: string[]) {
  for (const text of texts) {
    expect(findJargon(text)).toEqual([]);
    expect(text).not.toMatch(/verdict|decider|adjudicat|rubric|criteri/i);
  }
}

describe("the time a reply was shown", () => {
  it("is the time alone today and the day with the time before today", () => {
    expect(shownAt(AT, NOW)).not.toMatch(/Dec/);
    expect(shownAt("2026-12-03T18:04:00Z", NOW)).toMatch(/Dec 3/);
    expect(shownAt("not a time", NOW)).toBe("earlier");
  });
});

describe("a judged reply", () => {
  it("puts each quote under the criterion it covered, fully or in part", () => {
    const v = view([reply({ criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 10, end: 10 + QUOTE.length },
      { criterionId: "result", revealed: "partial", quote: "so A = QDQᵀ", start: 40, end: 51 },
      { criterionId: "other", revealed: "false" }
    ] })]);
    expect(v.byCriterion.why).toEqual([{ displayId: "q1", text: `◌ with help: the tutor showed you this step at ${T}`,
                                         quote: QUOTE, wholeReply: false }]);
    expect(v.byCriterion.result[0].text).toBe(`◌ with some help: the tutor showed you part of this step at ${T}`);
    expect(v.byCriterion.other).toBeUndefined();
    // A reply whose quotes are all on screen needs no line of its own.
    expect(v.replyLines).toEqual([]);
    plain(words(v));
  });

  it("names a quote that is the whole reply as the whole reply", () => {
    const v = view([reply({ shownLength: QUOTE.length, criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 0, end: QUOTE.length }
    ] })]);
    expect(v.byCriterion.why[0]).toMatchObject({ wholeReply: true, quote: QUOTE,
                                                 text: `◌ with help: the tutor's whole reply at ${T} showed you this step` });
  });

  it("says a quote whose criterion is not on screen below the criteria", () => {
    const v = view([reply({ criteria: [{ criterionId: "why", revealed: "true", quote: QUOTE, start: 1, end: 2 }] })], []);
    expect(v.byCriterion).toEqual({});
    expect(v.replyLines).toEqual([{ displayId: "q1", quote: QUOTE, wholeReply: false,
                                    text: `◌ with help: the tutor showed you a step of the answer at ${T}` }]);
  });

  it("that showed nothing says so, and one that gave the answer away without a quote says that", () => {
    expect(view([reply()]).replyLines.map((line) => line.text))
      .toEqual([`The tutor's reply at ${T} didn't give any of this answer away.`]);
    expect(view([reply({ gaveAwayAnswer: true })]).replyLines.map((line) => line.text))
      .toEqual([`The tutor's reply at ${T} gave the answer away.`]);
  });

  it("counted as containing the full answer says what was recorded, never that it matched word for word", () => {
    const v = view([reply({ keyStated: true })]);
    expect(v.replyLines.map((line) => line.text)).toEqual([`The tutor's reply at ${T} was counted as containing the full answer.`]);
    expect(words(v).join(" ")).not.toMatch(/word for word/);
  });

  it("puts a quote judged against an earlier version of a criterion apart, never under today's line", () => {
    const v = view([reply({ matchingCriteria: ["why"], criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 1, end: 2 },
      { criterionId: "result", revealed: "partial", quote: "so A = QDQᵀ", start: 40, end: 51 }
    ] })]);
    expect(Object.keys(v.byCriterion)).toEqual(["why"]);
    expect(v.replyLines).toEqual([{ displayId: "q1", quote: "so A = QDQᵀ", wholeReply: false,
      text: `◌ with some help on an earlier version of this question: the tutor showed you part of a step at ${T}` }]);
    plain(words(v));
  });

  it("with the grade's version unrecorded (nothing to match), puts no quote under a line", () => {
    const v = view([reply({ matchingCriteria: null, criteria: [{ criterionId: "why", revealed: "true", quote: QUOTE, start: 1, end: 2 }] })]);
    expect(v.byCriterion).toEqual({});
    expect(v.replyLines[0].text).toBe(`◌ with help: the tutor showed you a step of the answer at ${T}`);
  });

  it("checked after the submit is marked on every line it makes", () => {
    const v = view([reply({ arrivedAfterSubmit: true, inForceAtSubmit: false, criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 1, end: 2 }
    ] }), reply({ displayId: "q2", arrivedAfterSubmit: true, inForceAtSubmit: false })]);
    expect(v.byCriterion.why[0].text).toBe(`◌ with help: the tutor showed you this step at ${T} · ${FOUND_AFTER}`);
    expect(v.replyLines[0].text).toBe(`The tutor's reply at ${T} didn't give any of this answer away. · ${FOUND_AFTER}`);
  });
});

describe("a reply that wasn't checked", () => {
  it("not yet: says the word count decided", () => {
    const v = view([reply({ status: "pending", gaveAwayAnswer: null, inForceAtSubmit: false })]);
    expect(v.replyLines.map((line) => line.text)).toEqual([
      `LearnLoop hasn't yet read what the tutor's reply at ${T} gave away, so that reply was read by the words it shares with the full answer.`
    ]);
    plain(words(v));
  });

  it.each(Object.entries(NOT_CHECKED_REASON))("with no answer (%s): says why, and that the word count decided", (status, reason) => {
    const v = view([reply({ status: status as HelpRevealDto["status"], gaveAwayAnswer: null, inForceAtSubmit: false })]);
    expect(v.replyLines.map((line) => line.text)).toEqual([
      `LearnLoop couldn't tell what the tutor's reply at ${T} gave away (${reason}), so that reply was read by the words it shares with the full answer.`
    ]);
    plain(words(v));
  });
});

describe("a reply's fallback is that reply's alone", () => {
  it("never says how the whole answer was counted", () => {
    const v = view([reply({ status: "pending", gaveAwayAnswer: null }), reply({ displayId: "q2", status: "failed", gaveAwayAnswer: null })]);
    for (const line of v.replyLines) expect(line.text).not.toMatch(/this answer was counted/);
  });
});

describe("quotes and holds", () => {
  it("knows which lines carry the answer's own words", () => {
    expect(hasQuotes(view([reply({ criteria: [{ criterionId: "why", revealed: "true", quote: QUOTE, start: 1, end: 2 }] })]))).toBe(true);
    expect(hasQuotes(view([reply(), reply({ displayId: "q2", status: "pending", gaveAwayAnswer: null })]))).toBe(false);
  });

  it("reads nothing of what help showed while a follow-up holds the feedback", () => {
    const f = { helpReveals: [reply()], revealPrimedBy: "verdict" as const };
    expect(withoutHelp(f, true)).toEqual({ helpReveals: undefined, revealPrimedBy: undefined });
    expect(withoutHelp(f, false)).toBe(f);
  });
});

describe("no checks", () => {
  it("below the checks (no list) or with no reply in the window, nothing is said", () => {
    expect(view(undefined)).toEqual({ byCriterion: {}, replyLines: [] });
    expect(view([])).toEqual({ byCriterion: {}, replyLines: [] });
  });
});

describe("how help counted", () => {
  const base = { autoPrimed: false, primed: false } as Pick<FeedbackBundle, "autoPrimed" | "primed" | "revealPrimedBy" | "helpReveals">;

  it("by a check, by the word count, by the learner's choice, or not at all", () => {
    expect(helpCountLines({ ...base, autoPrimed: true, primed: true, revealPrimedBy: "verdict" })).toEqual([COUNTED_BY_CHECK_LINE]);
    expect(helpCountLines({ ...base, autoPrimed: true, primed: true, revealPrimedBy: "count" })).toEqual([COUNTED_BY_WORDS_LINE]);
    // Below the checks (no field), today's words.
    expect(helpCountLines({ ...base, autoPrimed: true, primed: true })).toEqual([COUNTED_BY_WORDS_LINE]);
    expect(helpCountLines({ ...base, primed: true })).toEqual([PRACTICE_WITH_HELP_LINE]);
    expect(helpCountLines(base)).toEqual([]);
    plain([COUNTED_BY_CHECK_LINE, COUNTED_BY_WORDS_LINE, FOUND_AFTER_LINE]);
  });

  it("adds one line on what a late check means, only when a check came after the submit", () => {
    expect(helpCountLines({ ...base, helpReveals: [reply({ arrivedAfterSubmit: true, inForceAtSubmit: false })] }))
      .toEqual([FOUND_AFTER_LINE]);
    expect(helpCountLines({ ...base, helpReveals: [reply()] })).toEqual([]);
    // A reply with no answer that came late changed nothing either way: the word count decided it.
    expect(helpCountLines({ ...base, helpReveals: [reply({ status: "failed", arrivedAfterSubmit: true, gaveAwayAnswer: null })] }))
      .toEqual([]);
  });
});
