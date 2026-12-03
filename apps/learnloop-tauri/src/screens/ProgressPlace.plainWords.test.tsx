// Progress opens in words (P10, F5, F28, F38): walkers who opened Progress for "how am I doing?" met the concept-graph
// editor with bare decimals, ids, "knowledge field", "goal overlay", "open error events" and "Learning objects ·
// mastery estimates", and "I know this" only behind a topic's id. In the simple shell Progress now leads with where
// the learner stands in sentences, names ideas and topics by their titles, offers each topic's "I know this · Check
// what I already know", and keeps the machinery (the field, edits, the goal overlay, numbers, ids) behind details.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { ConceptGraphSnapshot } from "../api/dto";
import { clear } from "../api/queryCache";
import { findJargon } from "../copy/denyList";
import { GraphScreen } from "./GraphScreen";

const { api } = vi.hoisted(() => {
  const known: Record<string, ReturnType<typeof vi.fn>> = {};
  const api = new Proxy(known, {
    get(target, prop: string) {
      if (!(prop in target)) target[prop] = vi.fn(() => new Promise(() => undefined));
      return target[prop];
    }
  });
  return { api };
});
vi.mock("../api/client", () => ({ api }));
vi.mock("./KnowledgeMapScreen", () => ({ KnowledgeMapView: () => <div data-testid="knowledge-field">field</div> }));

const SNAPSHOT: ConceptGraphSnapshot = {
  version: 1,
  subjects: ["linear_algebra"],
  concepts: [
    {
      id: "eigen", title: "Eigenvalues and eigenvectors", type: "concept", aliases: [], description: "Directions a matrix only stretches.",
      learningObjects: [{ id: "lo_eigen_compute", title: "Computing eigenvalues", mastery: 0.62 }], practiceItemCount: 4, openErrorEventCount: 1
    },
    {
      id: "det", title: "Determinants", type: "concept", aliases: [], description: null,
      learningObjects: [{ id: "lo_det", title: "Determinant by cofactors", mastery: null }], practiceItemCount: 2, openErrorEventCount: 0
    },
    {
      id: "mis_eigen_zero", title: "Eigenvectors can be zero", type: "misconception", aliases: [], description: null,
      learningObjects: [], practiceItemCount: 0, openErrorEventCount: 0
    }
  ],
  edges: [
    { id: "e1", source: "det", target: "eigen", relationType: "prerequisite", strength: 1 },
    { id: "e2", source: "mis_eigen_zero", target: "eigen", relationType: "confusable_with", strength: 1 }
  ],
  counts: { concepts: 3, edges: 2, misconceptions: 1 }
} as unknown as ConceptGraphSnapshot;

beforeEach(() => {
  clear();
  vi.stubGlobal("localStorage", { getItem: () => null, setItem: () => undefined, removeItem: () => undefined, clear: () => undefined });
  api.getConceptGraph.mockResolvedValue(SNAPSHOT);
  api.goalsList.mockResolvedValue({ version: 1, goals: [] });
  api.getDecayPressure.mockResolvedValue({
    version: 1,
    pressure: {
      hasHistory: true, heldFlatCount: 0,
      facets: [{ learningObjectId: "lo_det", learningObjectTitle: "Determinant by cofactors", facetId: "det_cof", readyNow: 0.5, crossesInDays: 0, hasHistory: true }]
    }
  });
  api.knowledgeMapProgressSummary.mockResolvedValue({
    version: 1, days: 7, allMovedCount: 1, pendingColdCheckCount: 0,
    movedToDemonstrated: [{ id: "lo_eigen_compute", kind: "lo", title: "Computing eigenvalues", movedAt: "2026-11-16T10:00:00Z" }]
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

async function showProgress(onInspect = vi.fn()) {
  const view = render(<GraphScreen onInspect={onInspect} onError={vi.fn()} simple />);
  await screen.findByText("On your own this week: Computing eigenvalues.");
  await screen.findByText("How your topics connect");
  return { ...view, onInspect };
}

it("leads with where the learner stands, in sentences", async () => {
  await showProgress();
  const words = screen.getByTestId("progress-words");
  expect(words.textContent).toContain("On your own this week: Computing eigenvalues.");
  expect(words.textContent).toContain("Fading: Determinant by cofactors. It is now below what LearnLoop aims for you to recall.");
});

it("the default view is in plain words: no ids, decimals, field or overlay until details", async () => {
  const { container } = await showProgress();
  const text = container.textContent ?? "";
  expect(findJargon(text)).toEqual([]);
  expect(text).not.toMatch(/lo_eigen_compute|mis_eigen_zero|linear_algebra|0\.62|knowledge field|goal overlay|open error events|concept-graph|edges/);
  // A connection names the idea, never its id; a misconception is a mix-up.
  expect(screen.getAllByText("Determinants").length).toBeGreaterThan(0);
  expect(screen.getAllByText("mix-up").length).toBeGreaterThan(0);
  expect(screen.queryByRole("button", { name: /edit/ })).toBeNull();
});

it("each topic offers I know this and Check what I already know, opening the topic's card (F28)", async () => {
  const { onInspect } = await showProgress();
  const open = screen.getAllByTestId("progress-topic-open")[0];
  expect(open.textContent).toBe("I know this · Check what I already know ▸");
  fireEvent.click(open);
  expect(onInspect).toHaveBeenCalledWith("lo_eigen_compute");
});

it("details brings back the machinery: the field, edits, the goal overlay, ids and numbers", async () => {
  await showProgress();
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: /details/ }));
  });
  expect(screen.getByRole("button", { name: "knowledge field" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "edit" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "mark my goal's topics" })).toBeTruthy();
  expect(screen.getByText("lo_eigen_compute")).toBeTruthy();
  expect(screen.getByText("0.62")).toBeTruthy();
  expect(screen.getByText("mistakes not yet resolved")).toBeTruthy();
});

it("the classic shell keeps its map as it was, with the words above it", async () => {
  render(<GraphScreen onInspect={vi.fn()} onError={vi.fn()} />);
  await screen.findByText("On your own this week: Computing eigenvalues.");
  expect(screen.getByRole("button", { name: "knowledge field" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: /details/ })).toBeNull();
});
