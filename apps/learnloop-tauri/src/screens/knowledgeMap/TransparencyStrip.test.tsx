import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { KnowledgeFacetField, KnowledgeFacetPoint, KnowledgeMapHistory, KnowledgeMapPoint } from "../../api/dto";
import { KnowledgeStrataView } from "../KnowledgeStrataView";
import { KnowledgeWellView } from "../KnowledgeWellView";
import {
  CapabilityReceiptsPanel,
  TransparencyStrip,
  type CapabilityReceiptItem,
  type ProgressSummaryData,
} from "./TransparencyStrip";

afterEach(cleanup);

const baseFacet = {
  x: 0,
  y: 0,
  evidenceMass: 3,
  demonstratedMass: 1,
  ready: 0.8,
  readyGhost: 0.8,
  readyVariance: 0.02,
  requiredCapabilities: ["recall"],
  demonstratedCapabilities: ["recall"],
  hasBlueprints: true,
  capabilityArcs: [],
  learningObjectIds: ["lo_elbo"],
  ambiguityCandidates: [],
  ambiguityAttemptId: null,
  correction: null,
};

const facetA: KnowledgeFacetPoint = { ...baseFacet, id: "f_elbo", title: "ELBO Identity" };
const facetB: KnowledgeFacetPoint = {
  ...baseFacet,
  id: "f_kl",
  title: "KL Divergence",
  demonstratedMass: 0,
  demonstratedCapabilities: [],
  learningObjectIds: ["lo_kl"],
};

const field: KnowledgeFacetField = {
  points: [facetA, facetB],
  graphNodes: ["f_elbo", "f_kl"],
  edges: [{ source: "f_elbo", target: "f_kl", weight: 1 }],
  layoutVersion: "v-test",
  stress: 0,
  layoutValid: true,
  layoutWarning: null,
  nextGap: null,
};

describe("Knowledge Map TransparencyStrip & CapabilityReceiptsPanel (KM)", () => {
  it("renders Recently Moved to ● items, pending checks, scope and delta controls", () => {
    const summary: ProgressSummaryData = {
      since: "2026-11-18T00:00:00Z",
      days: 7,
      movedToDemonstrated: [
        { id: "f_elbo", kind: "facet", title: "ELBO Identity", movedAt: "2026-11-23T10:00:00Z", facetId: "f_elbo" },
      ],
      pendingColdCheckCount: 2,
    };
    const onSelectMovedItem = vi.fn();
    const onScopeChange = vi.fn();
    const onDeltaWindowChange = vi.fn();

    render(
      <TransparencyStrip
        summary={summary}
        scope="library"
        onScopeChange={onScopeChange}
        hasActiveGoal={true}
        goalReadinessCounts={{ demonstrated: 5, inProgress: 2, untested: 1 }}
        deltaWindow="off"
        onDeltaWindowChange={onDeltaWindowChange}
        onSelectMovedItem={onSelectMovedItem}
      />,
    );

    expect(screen.getByText(/Lately shown on your own ●:/)).toBeTruthy();
    // WB3V-7: the strip's words a learner met unexplained are plain now.
    expect(screen.queryByText(/Recently Moved|Delta/)).toBeNull();
    expect(screen.getByText("Change:")).toBeTruthy();
    expect(screen.getByText(/2 cold checks pending ◌/)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "ELBO Identity" }));
    expect(onSelectMovedItem).toHaveBeenCalledWith(summary.movedToDemonstrated[0]);

    fireEvent.click(screen.getByRole("button", { name: "Active Goal/Quest" }));
    expect(onScopeChange).toHaveBeenCalledWith("goal");

    fireEvent.click(screen.getByRole("button", { name: "7d" }));
    expect(onDeltaWindowChange).toHaveBeenCalledWith("7d");
  });

  it("renders CapabilityReceipts timeline with deep links and ↑ Prereqs / ↓ Unlocks toggles", () => {
    const receipts: CapabilityReceiptItem[] = [
      {
        receiptId: "r1",
        createdAt: "2026-11-18T10:00:00Z",
        stage: "worked_with_help",
        symbol: "◌",
        label: "worked with help",
        surface: "today",
        deepLink: "learnloop://attempt/att_1",
      },
      {
        receiptId: "r2",
        createdAt: "2026-11-24T10:00:00Z",
        stage: "demonstrated_cold",
        symbol: "●",
        label: "demonstrated cold",
        surface: "reader_inline",
        deepLink: "learnloop://attempt/att_2",
      },
      {
        receiptId: "r3",
        createdAt: "2026-11-25T10:00:00Z",
        stage: "teach_back",
        symbol: "◈",
        label: "spoken teach-back",
        surface: "pad",
        spoken: true,
        deepLink: "learnloop://pad/pad_1/blk_1",
      },
    ];
    const onConeDirectionChange = vi.fn();
    const onOpenDeepLink = vi.fn();

    render(
      <CapabilityReceiptsPanel
        targetLabel="ELBO Identity"
        receipts={receipts}
        coneDirection="none"
        onConeDirectionChange={onConeDirectionChange}
        upstreamCount={2}
        downstreamCount={1}
        onOpenDeepLink={onOpenDeepLink}
      />,
    );

    expect(screen.getByText(/worked with help/)).toBeTruthy();
    expect(screen.getByText(/demonstrated cold/)).toBeTruthy();
    expect(screen.getByText(/spoken teach-back/)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /↑ Prereqs \(2\)/ }));
    expect(onConeDirectionChange).toHaveBeenCalledWith("upstream");

    fireEvent.click(screen.getByRole("button", { name: /↓ Unlocks \(1\)/ }));
    expect(onConeDirectionChange).toHaveBeenCalledWith("downstream");

    fireEvent.click(document.querySelector("[data-km-receipt-link='r3']")!);
    expect(onOpenDeepLink).toHaveBeenCalledWith("learnloop://pad/pad_1/blk_1", receipts[2]);
  });

  it("renders delta before-depth ghost rings, newly demonstrated double ring, and cone dimming in KnowledgeWellView", () => {
    const { container } = render(
      <KnowledgeWellView
        field={field}
        selected="f_elbo"
        onSelect={vi.fn()}
        onInspect={vi.fn()}
        deltaBeforeDepths={{ f_elbo: 0.15 }}
        newlyDemonstratedIds={["f_elbo"]}
        highlightedFacetIds={["f_elbo"]}
      />,
    );

    expect(container.querySelector("[data-delta-ghost='f_elbo']")).toBeTruthy();
    expect(container.querySelector("[data-newly-demonstrated='f_elbo']")).toBeTruthy();
    expect(container.querySelector("[data-cone-dimmed='true']")).toBeTruthy();
  });

  it("renders ● cold-check graduation and ◈ teach-back ticks plus cone dimming in KnowledgeStrataView", () => {
    const points: KnowledgeMapPoint[] = [
      {
        id: "item_1",
        title: "ELBO proof",
        learningObjectId: "lo_elbo",
        conceptId: "c_vi",
        x: 0,
        y: 0,
        mastery: 0.85,
        variance: 0.04,
        predictedCorrect: 0.85,
        isProbe: false,
        queued: false,
        difficulty: 0,
        facets: ["f_elbo"],
        neighbors: [],
        neighborBasis: "facet_graph",
      },
      {
        id: "item_2",
        title: "KL sign",
        learningObjectId: "lo_kl",
        conceptId: "c_vi",
        x: 1,
        y: 0,
        mastery: 0.4,
        variance: 0.08,
        predictedCorrect: 0.4,
        isProbe: false,
        queued: false,
        difficulty: 0,
        facets: ["f_kl"],
        neighbors: [],
        neighborBasis: "facet_graph",
      },
    ];
    const history: KnowledgeMapHistory = {
      version: 1,
      attempts: [
        {
          id: "a1",
          t: "2026-11-22T10:00:00Z",
          practiceItemId: "item_1",
          learningObjectId: "lo_elbo",
          attemptType: "free_response",
          correctness: 0.92,
          rubricScore: 0.92,
          hintsUsed: 0,
        },
        {
          id: "a2",
          t: "2026-11-23T10:00:00Z",
          practiceItemId: "item_1",
          learningObjectId: "lo_elbo",
          attemptType: "teach_back",
          correctness: 0.9,
          rubricScore: 0.9,
          hintsUsed: 0,
        },
      ],
      learningObjects: [
        {
          id: "lo_elbo",
          series: [{ t: "2026-11-22T10:00:00Z", mastery: 0.85 }],
        },
      ],
      range: { start: "2026-11-22T10:00:00Z", end: "2026-11-23T10:00:00Z" },
    };

    const { container } = render(
      <KnowledgeStrataView
        points={points}
        history={history}
        selected="item_1"
        onSelect={vi.fn()}
        onInspect={vi.fn()}
        highlightedLoIds={["lo_elbo"]}
      />,
    );

    expect(container.querySelector("[data-strata-tick='cold_check']")?.textContent).toBe("●");
    expect(container.querySelector("[data-strata-tick='teach_back']")?.textContent).toBe("◈");
    expect(container.querySelector("[data-strata-lo='lo_kl']")?.getAttribute("data-cone-dimmed")).toBe("true");
    expect(container.querySelector("[data-strata-lo='lo_elbo']")?.getAttribute("data-cone-dimmed")).toBeNull();
  });
});
