// What tutor help showed, on the desktop's feedback (UX audit P6): under each criterion line the help covered (when
// the judged criterion is the graded one), the reply's own words and when it was shown, only while the answer's
// display is acknowledged; a reply that wasn't read says the word count read that reply; a late read is marked; while
// a follow-up holds the feedback nothing of it shows; an attempt below the checks shows today's line. Through the real
// client and query cache (only the Tauri transport is faked), with server-shaped replies.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { FeedbackBundle, HelpRevealDto } from "../api/dto";
import { clear } from "../api/queryCache";
import { COUNTED_BY_CHECK_LINE, COUNTED_BY_WORDS_LINE, FOUND_AFTER_LINE, LESSON_REPLY_FEEDBACK_LINE, shownAt } from "../app/helpReveals";
import { findJargon } from "../copy/denyList";
import { setAlgoConfig } from "../app/algoConfig";

const { invoke } = vi.hoisted(() => ({ invoke: vi.fn() }));
vi.mock("@tauri-apps/api/core", () => ({ invoke }));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));
vi.mock("../components/ClaimSurface", () => ({ ClaimSurface: () => null, mintVisitId: () => "visit" }));
vi.mock("../components/KnowledgeModel", () => ({ AttemptTraceView: () => null, UnresolvedCauseCard: () => null }));
vi.mock("../components/CardControls", () => ({ CardControls: () => null, ProbeRemintAction: () => null }));
vi.mock("../components/RepairTrace", () => ({ RepairTraceBlocks: () => null }));
vi.mock("../components/RepairAffordances", () => ({ CommonRepairCard: () => null, GuidedRedoAffordance: () => null }));

import { FeedbackScreen } from "./FeedbackScreen";

const AT = "2026-12-08T18:04:00Z";
const QUOTE = "an orthonormal basis of eigenvectors, so A = QDQᵀ";

function row(criterionId: string, description: string, awarded: number) {
  return { criterionId, criterionDescription: description, pointsAwarded: awarded, pointsPossible: 2, evidence: null,
           notes: null, graderTier: 1 };
}

const FEEDBACK = {
  version: 1, attemptId: "att_1", practiceItemId: "pi_1", learningObjectId: "lo_eigen", learningObjectTitle: "Eigenvalues",
  rubricScore: 4, maxPoints: 4, correctness: 1, graderConfidence: 0.9, gradingSource: "manual", fallbackReason: null,
  manualReviewReason: null, fsrsRating: "good", nextDueAt: "2026-12-09T00:00:00Z",
  criterionEvidence: [row("why", "Says why, in a line.", 2), row("result", "States the result.", 2)], fatalErrors: [],
  errorAttributions: [],
  surprise: {
    predictiveSurprise: null, bayesianSurprise: null, surpriseDirection: null, fsrsIntervalFactor: null,
    followupThresholdNats: null, triggeredActions: [], suppressedActions: [], gateDiagnostics: null
  },
  masteryBefore: null, masteryAfter: null, masteryStep: null, feedbackMd: null, repairSuggestions: [],
  guidedRedoAvailable: false, interventionNeed: null, primed: false, sourceRefs: [], followupQueued: false,
  learnerAnswerMd: "Q diagonalizes A."
} as unknown as FeedbackBundle;

function reply(over: Partial<HelpRevealDto> = {}): HelpRevealDto {
  return { displayId: "q1", displayedAt: AT, status: "ok", gaveAwayAnswer: false, criteria: [], inForceAtSubmit: true,
           arrivedAfterSubmit: false, keyStated: false, shownLength: 300, matchingCriteria: ["why", "result"], ...over };
}

const HELD = { workflowId: "fw_1", state: "pending", held: true, line: "Preparing a question on this…", canShowAnyway: true,
               canContinueWithout: true, shownAnyway: false };

let bundle: FeedbackBundle;
/** How the answer's display write answers: acknowledged (the default), never, or refused. */
let display: "acknowledged" | "never" | "refused";
let displays: number;
beforeEach(() => {
  bundle = FEEDBACK;
  display = "acknowledged";
  displays = 0;
  invoke.mockImplementation(async (command: string) => {
    switch (command) {
      case "get_feedback":
        return bundle;
      case "get_practice_item":
        return new Promise(() => undefined);
      case "followup_status":
        return { version: 1, enabled: true, ...HELD };
      case "record_answer_display":
        displays += 1;
        if (display === "never") return new Promise(() => undefined);
        if (display === "refused") throw { code: "followup_feedback_held", message: "held", retryable: false };
        return { recordedAt: new Date().toISOString(), alreadyRecorded: false };
      default:
        throw new Error(`${command} not faked`);
    }
  });
});
afterEach(() => { cleanup(); clear(); vi.clearAllMocks(); });

async function show(over: Record<string, unknown>) {
  bundle = { ...FEEDBACK, ...over } as FeedbackBundle;
  render(
    <FeedbackScreen attemptId="att_1" sessionId="s1" onNext={vi.fn()} onBack={vi.fn()} onOpenNotes={vi.fn()}
                    onPrimedRetry={vi.fn()} onInspect={vi.fn()} onAsk={vi.fn()} onError={vi.fn()} />
  );
  return screen.findByTestId("feedback-surface");
}

function criterionLine(surface: HTMLElement, id: string): HTMLElement {
  return surface.querySelector(`[data-criterion="${id}"]`) as HTMLElement;
}

function plain(text: string) {
  expect(findJargon(text)).toEqual([]);
  expect(text).not.toMatch(/verdict|decider|adjudicat|rubric/i);
}

describe("feedback says what tutor help showed", () => {
  it("puts the reply's own words under the criterion it covered, with the time it was shown", async () => {
    const surface = await show({
      autoPrimed: true, primed: true, autoPrimedRevealTotal: 0, revealPrimedBy: "verdict",
      helpReveals: [reply({ gaveAwayAnswer: true, criteria: [
        { criterionId: "why", revealed: "true", quote: QUOTE, start: 4, end: 4 + QUOTE.length },
        { criterionId: "result", revealed: "false" }
      ] })]
    });
    const why = criterionLine(surface, "why");
    await waitFor(() => expect(within(why).getByTestId("help-line").textContent)
      .toBe(`◌ with help: the tutor showed you this step at ${shownAt(AT)} —“${QUOTE}”`));
    expect(displays).toBeGreaterThan(0);
    expect(within(criterionLine(surface, "result")).queryByTestId("help-line")).toBeNull();
    // The check decided, so the line says the answer was shown, not the word count's share.
    expect(surface.textContent).toContain(COUNTED_BY_CHECK_LINE);
    expect(surface.textContent).not.toContain(COUNTED_BY_WORDS_LINE);
    expect(screen.queryByTestId("help-reply-lines")).toBeNull();
    plain(surface.textContent ?? "");
  });

  it("folds a quote that is the whole reply behind 'the whole reply'", async () => {
    const surface = await show({ helpReveals: [reply({ shownLength: QUOTE.length, criteria: [
      { criterionId: "result", revealed: "partial", quote: QUOTE, start: 0, end: QUOTE.length }
    ] })] });
    const result = criterionLine(surface, "result");
    const toggle = await within(result).findByRole("button", { name: "the whole reply ▸" });
    expect(within(result).queryByTestId("help-quote")).toBeNull();
    await act(async () => { fireEvent.click(toggle); });
    expect(within(result).getByTestId("help-quote").textContent).toBe(`“${QUOTE}”`);
    expect(within(result).getByTestId("help-line").textContent)
      .toContain(`◌ with some help: the tutor's whole reply at ${shownAt(AT)} showed you part of this step`);
  });

  it("marks a read that came after the submit, and says it changed nothing about this answer", async () => {
    const surface = await show({ helpReveals: [reply({ arrivedAfterSubmit: true, inForceAtSubmit: false, criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 4, end: 4 + QUOTE.length }
    ] })] });
    await waitFor(() => expect(within(criterionLine(surface, "why")).getByTestId("help-line").textContent).toContain("· found after you submitted"));
    expect(surface.textContent).toContain(FOUND_AFTER_LINE);
  });

  it("says a reply showed nothing when it was read and showed nothing", async () => {
    await show({ helpReveals: [reply()] });
    expect(screen.getByTestId("help-reply-lines").textContent)
      .toBe(`The tutor's reply at ${shownAt(AT)} didn't give any of this answer away.`);
  });

  it("says a reply not read yet left the word count deciding", async () => {
    await show({ autoPrimed: true, primed: true, autoPrimedRevealTotal: 0.5, revealPrimedBy: "count",
                 helpReveals: [reply({ status: "pending", gaveAwayAnswer: null, inForceAtSubmit: false })] });
    const lines = screen.getByTestId("help-reply-lines").textContent ?? "";
    expect(lines).toContain(`LearnLoop hasn't yet read what the tutor's reply at ${shownAt(AT)} gave away`);
    expect(lines).toContain("so that reply was read by the words it shares with the full answer");
    expect(lines).not.toContain("this answer was counted");
    expect(screen.getByTestId("feedback-surface").textContent).toContain(COUNTED_BY_WORDS_LINE);
    plain(lines);
  });

  it.each(["unavailable", "refused", "failed", "invalid", "no_rubric", "too_many_criteria", "no_input", "budget_spent"] as const)(
    "says a reply that couldn't be read (%s) left the word count deciding", async (status) => {
      await show({ helpReveals: [reply({ status, gaveAwayAnswer: null, inForceAtSubmit: false })] });
      const lines = screen.getByTestId("help-reply-lines").textContent ?? "";
      expect(lines).toMatch(/^LearnLoop couldn't tell what the tutor's reply at .* gave away \(.+\), so that reply was read by the words it shares with the full answer\.$/);
      plain(lines);
    });

  it("says a reply quoted for a criterion it can't show (a grade held for review) below, not under a line", async () => {
    await show({ heldForReview: true, helpReveals: [reply({ criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 4, end: 4 + QUOTE.length }
    ] })] });
    await waitFor(() => expect(screen.getByTestId("help-reply-lines").textContent)
      .toBe(`◌ with help: the tutor showed you a step of the answer at ${shownAt(AT)} —“${QUOTE}”`));
  });

  it("keeps the answer's words off screen until their display is acknowledged, and still says help was shown", async () => {
    display = "never";
    const surface = await show({ helpReveals: [reply({ criteria: [
      { criterionId: "why", revealed: "true", quote: QUOTE, start: 4, end: 4 + QUOTE.length }
    ] })] });
    await waitFor(() => expect(displays).toBeGreaterThan(0));
    expect(within(criterionLine(surface, "why")).getByTestId("help-line").textContent)
      .toBe(`◌ with help: the tutor showed you this step at ${shownAt(AT)}`);
    expect(surface.textContent).not.toContain(QUOTE);
    expect(screen.getByTestId("help-quotes-waiting").textContent).toBe("One moment…");
  });

  it("keeps them off screen when the display can't be recorded", async () => {
    display = "refused";
    const surface = await show({ helpReveals: [reply({ shownLength: QUOTE.length, criteria: [
      { criterionId: "result", revealed: "partial", quote: QUOTE, start: 0, end: QUOTE.length }
    ] })] });
    await waitFor(() => expect(screen.getByTestId("help-quotes-waiting").textContent).toContain("It can't be shown right now."));
    expect(surface.textContent).not.toContain(QUOTE);
    expect(within(criterionLine(surface, "result")).queryByRole("button", { name: /the whole reply/ })).toBeNull();
  });

  it("puts help judged against an earlier version of a criterion apart, never under today's line", async () => {
    const surface = await show({ helpReveals: [reply({ matchingCriteria: ["why"], criteria: [
      { criterionId: "result", revealed: "true", quote: QUOTE, start: 4, end: 4 + QUOTE.length }
    ] })] });
    expect(within(criterionLine(surface, "result")).queryByTestId("help-line")).toBeNull();
    await waitFor(() => expect(screen.getByTestId("help-reply-lines").textContent)
      .toBe(`◌ with help on an earlier version of this question: the tutor showed you a step at ${shownAt(AT)} —“${QUOTE}”`));
  });

  it("says a reply counted as containing the full answer without claiming it matched word for word", async () => {
    await show({ helpReveals: [reply({ keyStated: true })] });
    expect(screen.getByTestId("help-reply-lines").textContent)
      .toBe(`The tutor's reply at ${shownAt(AT)} was counted as containing the full answer.`);
  });

  it("shows nothing of what help showed while a follow-up holds the feedback, and writes no display for it", async () => {
    const surface = await show({ followup: HELD, autoPrimed: true, primed: true, autoPrimedRevealTotal: 0, revealPrimedBy: "verdict",
      helpReveals: [reply({ gaveAwayAnswer: true, criteria: [
        { criterionId: "why", revealed: "true", quote: QUOTE, start: 4, end: 4 + QUOTE.length }
      ] })] });
    await screen.findByTestId("followup-held");
    await act(async () => undefined);
    expect(screen.queryByTestId("help-line")).toBeNull();
    expect(screen.queryByTestId("help-reply-lines")).toBeNull();
    expect(surface.textContent).not.toContain(QUOTE);
    expect(surface.textContent).not.toContain(COUNTED_BY_CHECK_LINE);
    expect(displays).toBe(0);
  });

  it("below the checks (an older answer), keeps today's line and says nothing else", async () => {
    const surface = await show({ autoPrimed: true, primed: true, autoPrimedRevealTotal: 0.5 });
    expect(surface.textContent).toContain(COUNTED_BY_WORDS_LINE);
    expect(screen.queryByTestId("help-line")).toBeNull();
    expect(screen.queryByTestId("help-reply-lines")).toBeNull();
  });

  it("in details, the word count's share is not shown when a read of the help decided", async () => {
    await show({ autoPrimed: true, primed: true, autoPrimedRevealTotal: 0, revealPrimedBy: "verdict", helpReveals: [] });
    await act(async () => { fireEvent.keyDown(window, { key: "." }); });
    const details = await screen.findByTestId("feedback-details");
    expect(details.textContent).toContain("had already shown the answer");
    expect(details.textContent).not.toMatch(/% of the answer already shown/);
  });

  it("in details, the word count's share stays when the word count decided", async () => {
    await show({ autoPrimed: true, primed: true, autoPrimedRevealTotal: 0.5, revealPrimedBy: "count", helpReveals: [] });
    await act(async () => { fireEvent.keyDown(window, { key: "." }); });
    expect((await screen.findByTestId("feedback-details")).textContent).toContain("(50% of the answer already shown)");
  });

  it.each([true, false])("a new lesson reply that made it practice replaces the tutor note whole (autoPrimed=%s)", async (autoPrimed) => {
    const surface = await show({ autoPrimed, primed: true, autoPrimedRevealTotal: autoPrimed ? 0.5 : null,
                                 revealPrimedBy: "count", helpReveals: [], lessonReplyPrimed: true });
    expect(surface.textContent).toContain(LESSON_REPLY_FEEDBACK_LINE);
    expect(surface.textContent).not.toContain(COUNTED_BY_WORDS_LINE);
    expect(surface.textContent).not.toContain("Practice with help.");
    await act(async () => { fireEvent.keyDown(window, { key: "." }); });
    const details = await screen.findByTestId("feedback-details");
    expect(within(details).getByTestId("lesson-reply-note").textContent).toBe(LESSON_REPLY_FEEDBACK_LINE);
    // Neither the share "already shown" nor the promise of a later check.
    expect(details.textContent).not.toMatch(/already shown|Counted as assisted|unassisted check will confirm/);
    plain(surface.textContent ?? "");
    plain(details.textContent ?? "");
  });

  it.each([true, false])("on the classic screen too, the lesson note replaces the tutor note whole (autoPrimed=%s)", async (autoPrimed) => {
    setAlgoConfig({ ui: { practiceFeedback: "classic" } });
    try {
      bundle = { ...FEEDBACK, autoPrimed, primed: true, autoPrimedRevealTotal: autoPrimed ? 0.5 : null,
                 revealPrimedBy: "count", helpReveals: [], lessonReplyPrimed: true } as FeedbackBundle;
      render(
        <FeedbackScreen attemptId="att_1" sessionId="s1" onNext={vi.fn()} onBack={vi.fn()} onOpenNotes={vi.fn()}
                        onPrimedRetry={vi.fn()} onInspect={vi.fn()} onAsk={vi.fn()} onError={vi.fn()} />
      );
      const note = await screen.findByTestId("lesson-reply-note");
      expect(note.textContent).toBe(LESSON_REPLY_FEEDBACK_LINE);
      const page = document.body.textContent ?? "";
      expect(page).not.toMatch(/already shown|Counted as assisted|unassisted check will confirm/);
      // The classic screen's own words are its business; the note's are checked.
      plain(note.textContent ?? "");
    } finally {
      setAlgoConfig(undefined);
    }
  });
});
