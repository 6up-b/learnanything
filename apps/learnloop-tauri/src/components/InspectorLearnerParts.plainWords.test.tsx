// Plain words on a topic's card (docs/specs/ux_learnloop_v1.md §9): the inspector is the owner's glass box, but its
// top is a learner's: "Teach me this", the starting point with "I know this" and "Check what I already know" (F28's
// way in from Progress), and the topic's intent. Those parts meet the deny-list, rendered in every starting-point state
// and scanned statically, and say "comes back for review" where they said the plan's lane word "maintenance".
import { cleanup, render, screen } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, expect, it, vi } from "vitest";
import type { LearningObjectPlacementDto } from "../api/dto";
import { findJargon } from "../copy/denyList";
import { SRC, learnerText } from "../fixtures/learnerText";
import { ADDED_FROM_QUESTION_LABEL, ASSUMED_LABEL, PlacementSection } from "./PlacementControls";

vi.mock("../api/client", () => ({ api: { placementSelfReport: vi.fn() } }));

afterEach(cleanup);

const BASE: LearningObjectPlacementDto = {
  active: true, algorithmVersion: "mvp-0.11", quickCheckK: 4, quickCheckBudgetMinutes: 8, learningObjectId: "lo_diag",
  intent: null, intentReason: null, assumed: false, label: null, source: null, firstReviewDue: null, firstReviewIsDue: false,
  lastOutcome: null, returnedByLearner: false
};

const STATES: LearningObjectPlacementDto[] = [
  BASE,
  { ...BASE, assumed: true, label: ASSUMED_LABEL, source: "self_report", firstReviewDue: "2026-10-26T12:00:00Z" },
  { ...BASE, assumed: true, label: ASSUMED_LABEL, firstReviewIsDue: true, awaitingDiagnosis: true },
  { ...BASE, addedFromQuestion: true, firstReviewDue: "2026-10-26T12:00:00Z" } as LearningObjectPlacementDto,
  { ...BASE, intent: "maintenance", outcomeReason: "slip" } as LearningObjectPlacementDto,
  { ...BASE, intent: "maintenance" } as LearningObjectPlacementDto,
  { ...BASE, intent: "maintenance", awaitingDiagnosis: true } as LearningObjectPlacementDto,
  { ...BASE, intent: "learning", intentReason: "check_missed", outcomeReason: "knowledge_gap" } as LearningObjectPlacementDto,
  { ...BASE, intent: "learning", intentReason: "i_dont_know_this" } as LearningObjectPlacementDto
];

it("the starting point says each state in plain words", () => {
  for (const placement of STATES) {
    const { container, unmount } = render(
      <PlacementSection learningObjectId="lo_diag" placement={placement} onChanged={vi.fn()} onQuickCheck={vi.fn()} onError={vi.fn()} />
    );
    const text = container.textContent ?? "";
    expect(findJargon(text), text).toEqual([]);
    expect(text).not.toMatch(/maintenance|placement/);
    unmount();
  }
  expect(ADDED_FROM_QUESTION_LABEL).toBe("added from your question");
});

it("a topic kept for review says so, and what that means for its new questions", () => {
  render(<PlacementSection learningObjectId="lo_diag" placement={{ ...BASE, intent: "maintenance" } as LearningObjectPlacementDto}
    onChanged={vi.fn()} onError={vi.fn()} />);
  expect(screen.getByText("its first review passed: now it only comes back for review, and its other new questions are skipped")).toBeTruthy();
});

it("the topic card's learner parts carry no internal term in any string", () => {
  const found: string[] = [];
  for (const file of ["components/PlacementControls.tsx", "components/IntentControl.tsx"]) {
    for (const { line, text } of learnerText(readFileSync(join(SRC, file), "utf8"))) {
      const terms = findJargon(text);
      if (terms.length) found.push(`${file}:${line}: ${text.trim()} (${terms.join(", ")})`);
    }
  }
  expect(found).toEqual([]);
});
