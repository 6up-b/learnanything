// What tutor help showed, on the phone's feedback through the fake host (the desktop's words): the
// reply's own words under the criterion they covered (when the judged criterion is the graded one), shown only under
// the full answer's recorded display, asked on a tap; a reply not read yet or that couldn't be read says the word
// count read that reply; a late read is marked; practice with help is said; while
// a follow-up holds the feedback nothing of it shows; an older answer (no list) says nothing new.
import { findJargon } from "@desktop/copy/denyList";
import { COUNTED_BY_CHECK_LINE, COUNTED_BY_WORDS_LINE, FOUND_AFTER_LINE, LESSON_REPLY_FEEDBACK_LINE, shownAt } from "@desktop/app/helpReveals";
import { answers, beginSession, called, describe, expect, feedback, fireEvent, installFakeHost, it, screen, waitFor } from "../test/fakeHost";

installFakeHost();

const AT = "2026-12-08T18:04:00Z";
const QUOTE = "Count the aces, then divide by all the cards.";

function reply(extra: Record<string, unknown> = {}) {
  return { displayId: "q1", displayedAt: AT, status: "ok", gaveAwayAnswer: false, criteria: [], inForceAtSubmit: true,
           arrivedAfterSubmit: false, keyStated: false, shownLength: 300, matchingCriteria: ["c"], ...extra };
}

const quoted = (extra: Record<string, unknown> = {}) =>
  reply({ gaveAwayAnswer: true, criteria: [{ criterionId: "c", revealed: "true", quote: QUOTE, start: 3, end: 3 + QUOTE.length }], ...extra });

const HELD = { workflowId: "w1", state: "pending", held: true, line: "Preparing a question on this…", canShowAnyway: true,
               canContinueWithout: true, shownAnyway: false, routerDecision: null };

async function submitAnAnswer() {
  await beginSession();
  fireEvent.click(screen.getByRole("button", { name: /^Next: Topic i1/ }));
  await screen.findByText("Define it.");
  const editor = screen.getByRole("textbox", { name: "Your answer" });
  editor.textContent = "My answer";
  fireEvent.input(editor);
  fireEvent.click(screen.getByRole("button", { name: "Submit" }));
  await screen.findByText("3 / 4");
}

function plain(text: string) {
  expect(findJargon(text)).toEqual([]);
  expect(text).not.toMatch(/verdict|decider|adjudicat|rubric/i);
}

describe("what tutor help showed, on the phone", () => {
  it("says help was shown under the criterion, and shows the reply's own words only once their display is recorded", async () => {
    answers.get_feedback = { ...feedback(), autoPrimed: true, primed: true, autoPrimedRevealTotal: 0, revealPrimedBy: "verdict",
      helpReveals: [quoted()] };
    answers.record_answer_display = () => ({ recorded: true, recordedAt: new Date().toISOString() });
    await submitAnAnswer();
    const line = await screen.findByTestId("help-line");
    expect(line.closest(".criterion")).toBeTruthy();
    expect(line.textContent).toBe(`◌ with help: the tutor showed you this step at ${shownAt(AT)}`);
    expect(screen.queryByTestId("help-quote")).toBeNull();
    expect(called("record_answer_display")).toEqual([]);
    expect(screen.getByTestId("help-count").textContent).toBe(COUNTED_BY_CHECK_LINE);
    fireEvent.click(screen.getByRole("button", { name: "Show the tutor's words" }));
    expect((await screen.findByTestId("help-quote")).textContent).toContain(`“${QUOTE}”`);
    expect(screen.getByTestId("help-line").textContent).toContain(`at ${shownAt(AT)} —`);
    expect(called("record_answer_display").length).toBeGreaterThan(0);
    plain(screen.getByTestId("help-line").textContent ?? "");
  });

  it("with a full answer, one tap shows the answer and the reply's words under the same display", async () => {
    answers.get_feedback = { ...feedback(), answeredExpectedAnswer: "The whole answer.", helpReveals: [quoted()] };
    answers.record_answer_display = () => ({ recorded: true, recordedAt: new Date().toISOString() });
    await submitAnAnswer();
    expect(await screen.findByTestId("help-line")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Show the tutor's words" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Show the full answer" }));
    expect(await screen.findByText("The whole answer.")).toBeTruthy();
    expect((await screen.findByTestId("help-quote")).textContent).toContain(`“${QUOTE}”`);
  });

  it("keeps the reply's words off screen when their display can't be recorded", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [quoted()] };
    answers.record_answer_display = { status: 409, body: { ok: false, error: { code: "followup_feedback_held", message: "held", retryable: false } } };
    await submitAnAnswer();
    fireEvent.click(await screen.findByRole("button", { name: "Show the tutor's words" }));
    await waitFor(() => expect(screen.getByTestId("help-quotes-waiting").textContent).toBe("The tutor's words can't be shown right now."));
    expect(screen.queryByTestId("help-quote")).toBeNull();
  });

  it("opens a quote that is the whole reply on a tap, once its display is recorded", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [reply({ shownLength: QUOTE.length, criteria: [
      { criterionId: "c", revealed: "partial", quote: QUOTE, start: 0, end: QUOTE.length }] })] };
    answers.record_answer_display = () => ({ recorded: true, recordedAt: new Date().toISOString() });
    await submitAnAnswer();
    expect(await screen.findByTestId("help-line")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "the whole reply ▸" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Show the tutor's words" }));
    fireEvent.click(await screen.findByRole("button", { name: "the whole reply ▸" }));
    expect(screen.getByTestId("help-quote").textContent).toContain(`“${QUOTE}”`);
  });

  it("shows nothing of what help showed while a follow-up holds the feedback", async () => {
    answers.get_feedback = { ...feedback(), followup: HELD, autoPrimed: true, primed: true, revealPrimedBy: "verdict",
      helpReveals: [quoted()] };
    answers.followup_status = { enabled: true, ...HELD };
    await submitAnAnswer();
    expect(await screen.findByText("Preparing a question on this…")).toBeTruthy();
    expect(screen.queryByTestId("help-line")).toBeNull();
    expect(screen.queryByTestId("help-reply-lines")).toBeNull();
    expect(screen.queryByRole("button", { name: "Show the tutor's words" })).toBeNull();
    expect(document.body.textContent).not.toContain(QUOTE);
    expect(document.body.textContent).not.toContain(COUNTED_BY_CHECK_LINE);
    expect(called("record_answer_display")).toEqual([]);
  });

  it("puts help judged against an earlier version of the criterion apart", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [quoted({ matchingCriteria: [] })] };
    await submitAnAnswer();
    const lines = await screen.findByTestId("help-reply-lines");
    expect(lines.textContent).toBe(`◌ with help on an earlier version of this question: the tutor showed you a step at ${shownAt(AT)}`);
    expect(lines.closest(".criterion")).toBeNull();
  });

  it("says a reply counted as containing the full answer, never 'word for word'", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [reply({ keyStated: true })] };
    await submitAnAnswer();
    expect((await screen.findByTestId("help-reply-lines")).textContent)
      .toBe(`The tutor's reply at ${shownAt(AT)} was counted as containing the full answer.`);
  });

  it("marks a read that came after the submit", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [reply({ arrivedAfterSubmit: true, inForceAtSubmit: false })] };
    await submitAnAnswer();
    expect((await screen.findByTestId("help-reply-lines")).textContent)
      .toBe(`The tutor's reply at ${shownAt(AT)} didn't give any of this answer away. · found after you submitted`);
    expect(screen.getByTestId("help-count").textContent).toBe(FOUND_AFTER_LINE);
  });

  it("says a reply not read yet was read by its shared words, and not how the whole answer counted", async () => {
    answers.get_feedback = { ...feedback(), autoPrimed: true, primed: true, autoPrimedRevealTotal: 0.5, revealPrimedBy: "count",
      helpReveals: [reply({ status: "pending", gaveAwayAnswer: null, inForceAtSubmit: false })] };
    await submitAnAnswer();
    const lines = (await screen.findByTestId("help-reply-lines")).textContent ?? "";
    expect(lines).toBe(`LearnLoop hasn't yet read what the tutor's reply at ${shownAt(AT)} gave away, so that reply was read by the words it shares with the full answer.`);
    expect(screen.getByTestId("help-count").textContent).toBe(COUNTED_BY_WORDS_LINE);
    plain(lines);
  });

  it.each(["unavailable", "refused", "failed", "invalid", "no_rubric", "too_many_criteria", "no_input", "budget_spent"])(
    "says a reply that couldn't be read (%s) was read by its shared words", async (status) => {
      answers.get_feedback = { ...feedback(), helpReveals: [reply({ status, gaveAwayAnswer: null, inForceAtSubmit: false })] };
      await submitAnAnswer();
      const lines = (await screen.findByTestId("help-reply-lines")).textContent ?? "";
      expect(lines).toMatch(/^LearnLoop couldn't tell what the tutor's reply at .* gave away \(.+\), so that reply was read by the words it shares with the full answer\.$/);
      plain(lines);
    });

  it("an older answer (no list) says nothing new, and still says practice with help", async () => {
    answers.get_feedback = { ...feedback(), autoPrimed: true, primed: true, autoPrimedRevealTotal: 0.5 };
    await submitAnAnswer();
    expect(await screen.findByTestId("help-count")).toBeTruthy();
    expect(screen.getByTestId("help-count").textContent).toBe(COUNTED_BY_WORDS_LINE);
    expect(screen.queryByTestId("help-line")).toBeNull();
    expect(screen.queryByTestId("help-reply-lines")).toBeNull();
  });

  it.each([true, false])("a new lesson reply that made the answer practice is said in place of the tutor line (autoPrimed=%s)", async (autoPrimed) => {
    // The phone renders the desktop's shared lines: the lesson line, never "the tutor had already shown".
    answers.get_feedback = { ...feedback(), autoPrimed, primed: true, autoPrimedRevealTotal: autoPrimed ? 0.5 : null,
      revealPrimedBy: "count", helpReveals: [], lessonReplyPrimed: true };
    await submitAnAnswer();
    const line = await screen.findByTestId("help-count");
    expect(line.textContent).toBe(LESSON_REPLY_FEEDBACK_LINE);
    expect(screen.getAllByTestId("help-count")).toHaveLength(1);
    expect(document.body.textContent).not.toMatch(/already shown|Practice with help\./);
    plain(line.textContent ?? "");
  });

  it("an answer with no help says nothing about help", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [] };
    await submitAnAnswer();
    expect(screen.queryByTestId("help-count")).toBeNull();
    expect(screen.queryByTestId("help-line")).toBeNull();
  });
});
