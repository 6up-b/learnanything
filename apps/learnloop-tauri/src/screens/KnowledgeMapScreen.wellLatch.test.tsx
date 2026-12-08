// Owner report: "while looking in the well (in the Progress page), after
// clicking a node it opens up a learnloop floating window. after i close it,
// the well is frozen until i move my mouse to the right window pane, then it
// unfreezes". The click hard-selects (latches) the facet and opens the
// `learnloop show` inspector; the latch only released when the pointer entered
// the sidebar, so after the inspector closed the field ignored every hover.
// Handing the pick to the inspector now releases the latch; a click that opens
// nothing keeps it, as before.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { KnowledgeFacetPoint } from "../api/dto";
import { clear } from "../api/queryCache";

const facet = (id: string, title: string, learningObjectIds: string[]): KnowledgeFacetPoint => ({
  id, title, x: id === "facet-a" ? -0.4 : 0.4, y: 0,
  evidenceMass: 2, demonstratedMass: 0.2,
  ready: 0.6, readyGhost: 0.6, readyVariance: 0.02,
  requiredCapabilities: ["recall"], demonstratedCapabilities: [],
  hasBlueprints: true, capabilityArcs: [],
  learningObjectIds, ambiguityCandidates: [], ambiguityAttemptId: null,
  correction: null
});

const control = vi.hoisted(() => ({ points: [] as unknown[] }));

const api = vi.hoisted(() => ({
  getKnowledgeMap: vi.fn(async () => ({
    version: 1,
    points: [],
    counts: { items: 0, learningObjects: 0, concepts: 0, facets: control.points.length },
    stress: 0,
    facetField: {
      points: control.points, graphNodes: [], edges: [], layoutVersion: "v1",
      stress: 0, layoutValid: true, layoutWarning: null, nextGap: null
    },
    itemTextNeighbors: {}
  })),
  getKnowledgeMapHistory: vi.fn(async () => ({ version: 1, attempts: [], learningObjects: [] })),
  getDecayPressure: vi.fn(async () => ({ version: 1, pressure: null }))
}));
vi.mock("../api/client", () => ({ api }));

import { KnowledgeMapView } from "./KnowledgeMapScreen";

beforeEach(() => {
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  // The 3D views render only once their pane has a measured box.
  vi.spyOn(Element.prototype, "getBoundingClientRect").mockReturnValue({
    x: 0, y: 0, top: 0, left: 0, right: 800, bottom: 600, width: 800, height: 600, toJSON: () => ({})
  } as DOMRect);
});
afterEach(() => {
  cleanup();
  clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const bead = (title: string) => {
  const node = Array.from(document.querySelectorAll("svg g")).find(
    (g) => g.querySelector(":scope > title")?.textContent?.startsWith(`${title}\n`)
  );
  if (!node) throw new Error(`no bead for ${title}`);
  return node;
};
const sidebarTitle = () => screen.getByText("evidence facet").closest("div")?.nextElementSibling?.textContent;
const pinnedBadge = () => screen.queryByTitle("click latched this facet — move here to unlatch");

async function openWell(onInspect = vi.fn()) {
  const onError = vi.fn();
  render(<KnowledgeMapView onInspect={onInspect} onError={onError} />);
  const wellTab = await screen.findByRole("button", { name: "well" });
  expect(onError).not.toHaveBeenCalled();
  await act(async () => {
    fireEvent.click(wellTab);
  });
  await screen.findByRole("img", { name: /Knowledge well/ });
  return onInspect;
}

it("a node click that opens the inspector leaves the well answering hover once it closes", async () => {
  control.points = [facet("facet-a", "Alpha", ["lo-a"]), facet("facet-b", "Beta", ["lo-b"])];
  const onInspect = await openWell();
  // The facet the pick hands to the inspector (then the inspector closes: the
  // owner's state, App's InspectorOverlay unmounts and leaves nothing behind).
  act(() => {
    fireEvent.click(bead("Beta"));
  });
  expect(onInspect).toHaveBeenCalledWith("lo-b");
  expect(sidebarTitle()).toBe("Beta");
  expect(pinnedBadge()).toBeNull();
  // Back in the field, hover follows the pointer again without visiting the sidebar.
  act(() => {
    fireEvent.mouseEnter(bead("Alpha"));
  });
  expect(sidebarTitle()).toBe("Alpha");
});

it("a node click that opens nothing still latches until the pointer reaches the sidebar", async () => {
  control.points = [facet("facet-a", "Alpha", []), facet("facet-b", "Beta", [])];
  const onInspect = await openWell();
  act(() => {
    fireEvent.click(bead("Beta"));
  });
  expect(onInspect).not.toHaveBeenCalled();
  expect(pinnedBadge()).not.toBeNull();
  act(() => {
    fireEvent.mouseEnter(bead("Alpha"));
  });
  expect(sidebarTitle()).toBe("Beta");
  act(() => {
    fireEvent.mouseEnter(screen.getByText("evidence facet").closest(".ll-scroll")!);
  });
  expect(pinnedBadge()).toBeNull();
  act(() => {
    fireEvent.mouseEnter(bead("Alpha"));
  });
  expect(sidebarTitle()).toBe("Alpha");
});
