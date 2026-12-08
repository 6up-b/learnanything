// Instruct hand-off IH1 (spec_instruct_handoff_v1 §4): the offer page's wording, its actions, and the `offer_shown`
// call (once per render path, never disturbing the page).
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { PlanLessonOfferDto, PlanLessonOfferStepDto } from "../../api/dto";
import { LessonOfferBlock } from "./LessonOfferBlock";
import { LessonOfferPage, offerSentence } from "./LessonOfferPage";

const { api } = vi.hoisted(() => ({
  api: { lessonSuggestionRespond: vi.fn(), recordOfferShown: vi.fn(async () => ({ version: 1, recorded: true })) }
}));
vi.mock("../../api/client", () => ({ api }));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const OFFER: PlanLessonOfferDto = {
  decisionId: "dec1", blockId: "blk1", minutes: 12, whyLabel: "Suggested by LearnLoop's planner", answered: null,
  suggestion: { ref: "lesson:lo_relu", title: "ReLU", learningObjectIds: ["lo_relu"], reason: "cold_failing",
                why: "Your last two checks on it didn't come out right." },
  alternatives: [
    { ref: "lesson:lo_det", title: "Determinants", learningObjectIds: ["lo_det"], reason: "new_goal", why: "It's on your goal." },
    { ref: "lesson:lo_svd", title: "The SVD", learningObjectIds: ["lo_svd"], reason: "below_band", why: "Within reach." }
  ]
};
const STEP: PlanLessonOfferStepDto = {
  kind: "lesson_offer", planId: "p1", blockId: "blk1", blockOrdinal: 2, offer: OFFER, estMinutes: 12, boundary: true,
  why: "Picked to vary the order today.", whyKind: "computed"
};

function mount(step: PlanLessonOfferStepDto = STEP) {
  const onStartLesson = vi.fn();
  const onAnswered = vi.fn();
  const onError = vi.fn();
  render(<LessonOfferPage step={step} sessionId="sess1" onStartLesson={onStartLesson} onAnswered={onAnswered}
                          onError={onError} />);
  return { onStartLesson, onAnswered, onError };
}

it("says exactly the spec's sentence, with the offer's minutes and topic", () => {
  mount();
  expect(offerSentence(12, "ReLU")).toBe("This looks like something to learn. Start a 12 minute lesson on ReLU?");
  expect(screen.getByTestId("lesson-offer-sentence").textContent)
    .toBe("This looks like something to learn. Start a 12 minute lesson on ReLU?");
  expect(screen.queryByRole("dialog")).toBeNull();
});

it("has Start, Not right now and up to two other topics, and leaves a place for IH3's link", () => {
  mount();
  expect(screen.getByRole("button", { name: "Start" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Not right now" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Or: Determinants" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Or: The SVD" })).toBeTruthy();
  expect(screen.getByTestId("lesson-offer-something-else-slot")).toBeTruthy();
});

it("reads in the app's language: a label, the topic emphasised, Start primary and Not right now quiet, the other topics a list", () => {
  mount();
  // A small label heads the card, apart from the sentence.
  expect(screen.getByTestId("lesson-offer-kicker").textContent).toBe("Lesson offer");
  // The sentence keeps its exact words, with the ask on its own line and the topic and minutes in their own elements.
  const sentence = screen.getByTestId("lesson-offer-sentence");
  expect(screen.getByTestId("lesson-offer-ask").textContent).toBe("Start a 12 minute lesson on ReLU?");
  expect(sentence.contains(screen.getByTestId("lesson-offer-ask"))).toBe(true);
  expect(screen.getByTestId("lesson-offer-topic").tagName).toBe("STRONG");
  expect(screen.getByTestId("lesson-offer-topic").textContent).toBe("ReLU");
  expect(screen.getByTestId("lesson-offer-minutes").textContent).toBe("12 minute");
  // Who suggested it is a meaning label (--dim, never --faint), apart from the reason.
  // L0: the planner's tail is under why? ▸ inside the reason block, not a line of its own.
  expect(within(screen.getByTestId("lesson-offer-reason")).getByRole("button", { name: /why\?/ })).toBeTruthy();
  // One primary action (Start) and a quiet one (Not right now), through the shared actions.
  const start = screen.getByRole("button", { name: "Start" });
  const notNow = screen.getByRole("button", { name: "Not right now" });
  expect(start.className).toBe("plain-action primary");
  expect(notNow.className).toBe("plain-action");
  expect(screen.getByTestId("lesson-offer-page").querySelectorAll(".plain-action.primary")).toHaveLength(1);
  // The other topics are a labelled list of choices, each with its reason visible and as its description.
  const list = screen.getByRole("list", { name: "Or another topic" });
  const items = within(list).getAllByRole("listitem");
  expect(items).toHaveLength(2);
  const det = within(items[0]).getByRole("button", { name: "Or: Determinants" });
  expect(det.className).toBe("lesson-offer-alt");
  expect(det.textContent).toContain("It's on your goal.");
  expect(det.getAttribute("aria-describedby")).toBeTruthy();
  expect(document.getElementById(det.getAttribute("aria-describedby") ?? "")?.textContent).toBe("It's on your goal.");
  expect(within(items[1]).getByRole("button", { name: "Or: The SVD" })).toBeTruthy();
});

it("a model's rationale speaks in the model's voice; an offer with no other topics shows no list", () => {
  mount({ ...STEP, why: "A model wrote: you keep missing the sign.", whyKind: "model_written",
          offer: { ...OFFER, alternatives: [] } });
  const reason = screen.getByTestId("lesson-offer-reason");
  expect(reason.querySelector('[data-voice="model"]')?.textContent).toContain("you keep missing the sign");
  expect(screen.queryByTestId("lesson-offer-alternatives")).toBeNull();
  expect(screen.queryByRole("list")).toBeNull();
});

it("choosing another topic answers chose_alternative with its ref", async () => {
  const { onAnswered } = mount();
  api.lessonSuggestionRespond.mockResolvedValueOnce({ decisionId: "dec1", response: "chose_alternative", candidateRef: "lesson:lo_det", lesson: null });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Or: Determinants" })); });
  expect(api.lessonSuggestionRespond).toHaveBeenCalledWith({ decisionId: "dec1", response: "chose_alternative", sessionId: "sess1",
                                                            candidateRef: "lesson:lo_det" });
  expect(onAnswered).toHaveBeenCalledWith("chose_alternative");
});

it("shows the router's rationale only when its guard let a model's through, else the plain reason", () => {
  mount();
  expect(screen.getByTestId("lesson-offer-reason").textContent).toContain("Your last two checks on it didn't come out right.");
  expect(screen.getByTestId("lesson-offer-reason").textContent).not.toContain("Picked to vary");
  cleanup();
  mount({ ...STEP, why: "A model wrote: you keep missing the sign.", whyKind: "model_written" });
  expect(screen.getByTestId("lesson-offer-reason").textContent).toContain("you keep missing the sign");
  // The stored reason the rationale displaced, and the planner's tail, are under why? ▸.
  expect(screen.getByTestId("lesson-offer-reason").textContent).not.toContain("Suggested by");
  fireEvent.click(screen.getByRole("button", { name: "why? ▸" }));
  expect(screen.getByTestId("lesson-offer-why").textContent)
    .toBe("Your last two checks on it didn't come out right.Suggested by LearnLoop's planner.");
});

it("Start is one tap: it answers the offer's own decision and opens the lesson", async () => {
  const { onStartLesson, onAnswered } = mount();
  api.lessonSuggestionRespond.mockResolvedValueOnce({
    decisionId: "dec1", response: "accepted", candidateRef: "lesson:lo_relu",
    lesson: { lessonId: "les_1", decisionId: "dec1", learningObjectIds: ["lo_relu"], title: "ReLU" }
  });
  expect(api.lessonSuggestionRespond).not.toHaveBeenCalled(); // nothing starts unasked
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Start" })); });
  expect(api.lessonSuggestionRespond).toHaveBeenCalledTimes(1);
  expect(api.lessonSuggestionRespond).toHaveBeenCalledWith({ decisionId: "dec1", response: "accepted", sessionId: "sess1" });
  expect(onAnswered).toHaveBeenCalledWith("accepted");
  expect(onStartLesson).toHaveBeenCalledWith({
    kind: "open", entry: "learning_object", learningObjectIds: ["lo_relu"], title: "ReLU",
    suggestion: { decisionId: "dec1", lessonId: "les_1" }
  });
});

it("Not right now answers declined, opens no lesson and moves the plan on", async () => {
  const { onStartLesson, onAnswered } = mount();
  api.lessonSuggestionRespond.mockResolvedValueOnce({ decisionId: "dec1", response: "declined", candidateRef: "x", lesson: null });
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Not right now" })); });
  expect(api.lessonSuggestionRespond).toHaveBeenCalledWith({ decisionId: "dec1", response: "declined", sessionId: "sess1" });
  expect(onAnswered).toHaveBeenCalledWith("declined");
  expect(onStartLesson).not.toHaveBeenCalled();
});

it("writes offer_shown once for the page, and once for the card, each on its own surface", async () => {
  const { rerender } = render(<LessonOfferPage step={STEP} sessionId="sess1" onAnswered={vi.fn()} onError={vi.fn()} />);
  rerender(<LessonOfferPage step={{ ...STEP }} sessionId="sess1" onAnswered={vi.fn()} onError={vi.fn()} />);
  await act(async () => undefined);
  expect(api.recordOfferShown).toHaveBeenCalledTimes(1);
  expect(api.recordOfferShown).toHaveBeenCalledWith({ blockId: "blk1", surface: "offer_page", sessionId: "sess1" });
  cleanup();
  vi.clearAllMocks();
  render(<LessonOfferBlock offer={OFFER} sessionId="sess1" onAnswered={vi.fn()} onError={vi.fn()} />);
  await act(async () => undefined);
  expect(api.recordOfferShown).toHaveBeenCalledTimes(1);
  expect(api.recordOfferShown).toHaveBeenCalledWith({ blockId: "blk1", surface: "today", sessionId: "sess1" });
});

it("an answered offer's card renders nothing and writes nothing", async () => {
  render(<LessonOfferBlock offer={{ ...OFFER, answered: "declined" }} sessionId="sess1" onAnswered={vi.fn()} onError={vi.fn()} />);
  await act(async () => undefined);
  expect(screen.queryByTestId("lesson-offer-block")).toBeNull();
  expect(api.recordOfferShown).not.toHaveBeenCalled();
});

it("a failing offer_shown call never disturbs the page", async () => {
  api.recordOfferShown.mockRejectedValueOnce(new Error("sidecar down"));
  mount();
  await act(async () => undefined);
  expect(screen.getByTestId("lesson-offer-sentence")).toBeTruthy();
  cleanup();
  api.recordOfferShown.mockImplementationOnce(() => { throw new Error("sync failure"); });
  mount();
  expect(screen.getByTestId("lesson-offer-sentence")).toBeTruthy();
});
