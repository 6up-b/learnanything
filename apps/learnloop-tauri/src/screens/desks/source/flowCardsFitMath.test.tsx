// Display math in WB3's flow cards is fitted like every other container's (spec §13.4, an owner rule; WB3V-15): the
// lemma's excerpt in a fluid peek and a bridge's words render inside FitMath, so a wide equation scales or scrolls
// in its own box instead of being clipped by the card.
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { FluidPeekCard } from "./FluidPeekCard";
import { PaperWeaverBridge } from "./PaperWeaverBridge";

const WIDE = "$$\\sum_{i=1}^{n} \\lambda_i u_i u_i^\\top = \\lambda_1 u_1 u_1^\\top + \\lambda_2 u_2 u_2^\\top + \\cdots + \\lambda_n u_n u_n^\\top$$";

afterEach(cleanup);

describe("display math in the flow cards", () => {
  it("a fluid peek's excerpt is fitted", () => {
    const { container } = render(
      <FluidPeekCard peek={{ extractionId: "ext", title: "Lemma 2", excerptMd: WIDE }} onClose={() => undefined} />,
    );
    expect(container.querySelector("[data-fluid-peek-body] > .desk-math")).not.toBeNull();
  });

  it("a bridge's words are fitted", () => {
    const { container } = render(<PaperWeaverBridge bridge={{ bridgeMd: WIDE, citedConcepts: [] }} />);
    expect(container.querySelector("[data-paperweaver-body] > .desk-math")).not.toBeNull();
  });
});
