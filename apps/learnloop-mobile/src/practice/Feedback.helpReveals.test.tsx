// What tutor help showed, on the phone's feedback through the fake host (UX audit P6, the desktop's words): the
// reply's own words under the criterion they covered; a reply not read yet or that couldn't be read says the word
// count decided; a late read is marked; practice with help is said, which the phone did not say before; an older
// answer (no list) says nothing new.
import { findJargon } from "@desktop/copy/denyList";
import { COUNTED_BY_CHECK_LINE, COUNTED_BY_WORDS_LINE, FOUND_AFTER_LINE, shownAt } from "@desktop/app/helpReveals";
import { answers, beginSession, describe, expect, feedback, fireEvent, installFakeHost, it, screen } from "../test/fakeHost";

installFakeHost();

const AT = "2026-12-08T18:04:00Z";
const QUOTE = "Count the aces, then divide by all the cards.";

function reply(extra: Record<string, unknown> = {}) {
  return { displayId: "q1", displayedAt: AT, status: "ok", gaveAwayAnswer: false, criteria: [], inForceAtSubmit: true,
           arrivedAfterSubmit: false, keyStated: false, shownLength: 300, ...extra };
}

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
  it("puts the reply's own words under the criterion they covered, and says the answer counts as practice with help", async () => {
    answers.get_feedback = { ...feedback(), autoPrimed: true, primed: true, autoPrimedRevealTotal: 0, revealPrimedBy: "verdict",
      helpReveals: [reply({ gaveAwayAnswer: true, criteria: [{ criterionId: "c", revealed: "true", quote: QUOTE, start: 3, end: 3 + QUOTE.length }] })] };
    await submitAnAnswer();
    const line = await screen.findByTestId("help-line");
    expect(line.closest(".criterion")).toBeTruthy();
    expect(line.textContent).toContain(`◌ with help: the tutor showed you this step at ${shownAt(AT)} —`);
    expect(screen.getByTestId("help-quote").textContent).toContain(`“${QUOTE}”`);
    expect(screen.getByTestId("help-count").textContent).toBe(COUNTED_BY_CHECK_LINE);
    plain(line.textContent ?? "");
  });

  it("opens a quote that is the whole reply on a tap", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [reply({ shownLength: QUOTE.length, criteria: [
      { criterionId: "c", revealed: "partial", quote: QUOTE, start: 0, end: QUOTE.length }] })] };
    await submitAnAnswer();
    expect(await screen.findByTestId("help-line")).toBeTruthy();
    expect(screen.queryByTestId("help-quote")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "the whole reply ▸" }));
    expect(screen.getByTestId("help-quote").textContent).toContain(`“${QUOTE}”`);
  });

  it("marks a read that came after the submit", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [reply({ arrivedAfterSubmit: true, inForceAtSubmit: false })] };
    await submitAnAnswer();
    expect((await screen.findByTestId("help-reply-lines")).textContent)
      .toBe(`The tutor's reply at ${shownAt(AT)} didn't give any of this answer away. · found after you submitted`);
    expect(screen.getByTestId("help-count").textContent).toBe(FOUND_AFTER_LINE);
  });

  it("says a reply not read yet left the word count deciding", async () => {
    answers.get_feedback = { ...feedback(), autoPrimed: true, primed: true, autoPrimedRevealTotal: 0.5, revealPrimedBy: "count",
      helpReveals: [reply({ status: "pending", gaveAwayAnswer: null, inForceAtSubmit: false })] };
    await submitAnAnswer();
    const lines = (await screen.findByTestId("help-reply-lines")).textContent ?? "";
    expect(lines).toContain(`LearnLoop hasn't yet read what the tutor's reply at ${shownAt(AT)} gave away`);
    expect(screen.getByTestId("help-count").textContent).toBe(COUNTED_BY_WORDS_LINE);
    plain(lines);
  });

  it.each(["unavailable", "refused", "failed", "invalid", "no_rubric", "too_many_criteria", "no_input", "budget_spent"])(
    "says a reply that couldn't be read (%s) left the word count deciding", async (status) => {
      answers.get_feedback = { ...feedback(), helpReveals: [reply({ status, gaveAwayAnswer: null, inForceAtSubmit: false })] };
      await submitAnAnswer();
      const lines = (await screen.findByTestId("help-reply-lines")).textContent ?? "";
      expect(lines).toMatch(/^LearnLoop couldn't tell what the tutor's reply at .* gave away \(.+\), so this answer was counted/);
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

  it("an answer with no help says nothing about help", async () => {
    answers.get_feedback = { ...feedback(), helpReveals: [] };
    await submitAnAnswer();
    expect(screen.queryByTestId("help-count")).toBeNull();
    expect(screen.queryByTestId("help-line")).toBeNull();
  });
});
