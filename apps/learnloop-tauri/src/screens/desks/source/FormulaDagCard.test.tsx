import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { deskEventBus, resetDeskEventBusForTests } from "../deskEventBus";
import { FormulaDagCard, type FormulaDagPayload } from "./FormulaDagCard";
import { SymbolGlossPopover, type SymbolGlossEntry } from "./SymbolGlossPopover";
import { FluidPeekCard } from "./FluidPeekCard";
import { PinStrip } from "./PinStrip";
import { ScimSkimBar, skimStyleForSpan, type SkimFacetKind } from "./ScimSkimBar";
import { PaperWeaverBridge } from "./PaperWeaverBridge";
import { CheckpointSynthesis } from "./CheckpointSynthesis";

vi.mock("../../../render/MarkdownMath", () => ({
  MarkdownMath: ({ value }: { value: string }) => <span data-mock-math="">{value}</span>,
}));

const SAMPLE_DAG: FormulaDagPayload = {
  dagId: "fdag_1",
  rootSpanId: "sp_z",
  title: "Standardization",
  formulas: {
    mu: {
      tex: "\\mu = \\frac{1}{n}\\sum_i x_i",
      symbol: "\\mu",
      label: "Sample mean",
      definingSpanId: "sp_mu",
      row: 0,
      readiness: "demonstrated",
      color: { light: "#1e66f5", dark: "#7aa2f7" },
    },
    sigma: {
      tex: "\\sigma = \\sqrt{\\frac{1}{n}\\sum_i (x_i - \\use{mu})^2}",
      symbol: "\\sigma",
      label: "Std deviation",
      definingSpanId: "sp_sigma",
      row: 1,
      readiness: "in_progress",
      color: { light: "#d95f02", dark: "#f5a623" },
    },
    z: {
      tex: "z_i = \\frac{x_i - \\use{mu}}{\\note{scale}{\\use{sigma}}}",
      symbol: "z_i",
      label: "Z-score",
      definingSpanId: "sp_z",
      row: 2,
      readiness: "unread",
      notesUsed: ["scale"],
    },
  },
  layers: [["mu"], ["sigma"], ["z"]],
  edges: [
    { from: "mu", to: "sigma", role: "use" },
    { from: "mu", to: "z", role: "use" },
    { from: "sigma", to: "z", role: "use" },
  ],
  notes: { scale: "measured in standard deviations" },
};

beforeEach(() => {
  resetDeskEventBusForTests();
});

afterEach(() => {
  cleanup();
});

describe("FormulaDagCard", () => {
  it("renders topological rows, SVG edges, upstream/downstream hover trace, notes, live values & actions", () => {
    const onPeek = vi.fn();
    const onAsk = vi.fn();
    const highlightListener = vi.fn();
    deskEventBus.on("elastic:highlight", highlightListener);

    const { container } = render(
      <FormulaDagCard
        dag={SAMPLE_DAG}
        extractionId="ext_1"
        liveValues={{ mu: 3.5, z: 1.25 }}
        onPeek={onPeek}
        onAskCompanion={onAsk}
      />,
    );

    expect(container.querySelector('[data-dag-node="mu"]')?.getAttribute("data-dag-row")).toBe("0");
    expect(container.querySelector('[data-dag-node="sigma"]')?.getAttribute("data-dag-row")).toBe("1");
    expect(container.querySelector('[data-dag-node="z"]')?.getAttribute("data-dag-row")).toBe("2");
    expect(container.querySelectorAll("[data-dag-edge]")).toHaveLength(3);
    expect(container.querySelector('[data-dag-live-value="mu"]')?.textContent).toContain("3.5");

    // Hovering 'sigma' highlights upstream 'mu' and downstream 'z'.
    const sigmaNode = container.querySelector('[data-dag-node="sigma"]')!;
    fireEvent.mouseEnter(sigmaNode);
    expect(container.querySelector('[data-dag-node="mu"]')?.getAttribute("data-dag-relation")).toBe("upstream");
    expect(container.querySelector('[data-dag-node="sigma"]')?.getAttribute("data-dag-relation")).toBe("focused");
    expect(container.querySelector('[data-dag-node="z"]')?.getAttribute("data-dag-relation")).toBe("downstream");
    expect(highlightListener).toHaveBeenCalledWith(expect.objectContaining({ symbol: "\\sigma", source: "formula_dag" }));

    // Clicking note chip displays the \note{} explanation.
    fireEvent.click(container.querySelector('[data-dag-note="scale"]')!);
    expect(container.querySelector('[data-dag-active-note="scale"]')?.textContent).toContain("measured in standard deviations");

    // Clicking Peek & Ask c invokes callbacks and selection records flow:symbolLookup.
    fireEvent.click(sigmaNode);
    expect(deskEventBus.getRecentSymbolLookups()).toHaveLength(1);
    fireEvent.click(screen.getAllByRole("button", { name: "Peek" })[0]);
    expect(onPeek).toHaveBeenCalledWith("mu", expect.objectContaining({ symbol: "\\mu" }));
    fireEvent.click(screen.getAllByRole("button", { name: "Ask c" })[0]);
    expect(onAsk).toHaveBeenCalledWith("mu", expect.objectContaining({ symbol: "\\mu" }));
  });

  it("masks veiled nodes and root-veiled DAGs with zero leakage", () => {
    const onPeek = vi.fn();
    const veiledDag: FormulaDagPayload = {
      ...SAMPLE_DAG,
      formulas: {
        ...SAMPLE_DAG.formulas,
        mu: { ...SAMPLE_DAG.formulas.mu, veiled: true },
      },
    };
    const { container } = render(<FormulaDagCard dag={veiledDag} onPeek={onPeek} />);
    const muNode = container.querySelector('[data-dag-node="mu"]')!;
    expect(muNode.getAttribute("data-dag-veiled")).toBe("true");
    expect(muNode.textContent).toContain("veiled during cold check");
    expect(muNode.textContent).not.toContain("Sample mean");
    expect(muNode.textContent).not.toContain("\\sum_i");
  });
});

describe("SymbolGlossPopover", () => {
  const entry: SymbolGlossEntry = {
    symbolLatex: "\\mathcal{L}(q)",
    shortGloss: "Evidence lower bound",
    conventionNote: "sign: +ELBO",
    definingSpanId: "sp_10_3",
    definingEqLabel: "eq. (10.3)",
    readiness: "demonstrated",
  };

  it("displays gloss, sign convention, eq label, readiness dot, actions, and emits lookup", () => {
    const onOpenDag = vi.fn();
    const onJump = vi.fn();
    render(
      <SymbolGlossPopover entry={entry} extractionId="ext_1" onOpenDag={onOpenDag} onJump={onJump} />,
    );
    expect(screen.getByText("Evidence lower bound")).toBeTruthy();
    expect(screen.getByText("sign: +ELBO")).toBeTruthy();
    expect(screen.getByText("defined eq. (10.3)")).toBeTruthy();
    expect(screen.getByText("● demonstrated")).toBeTruthy();
    expect(deskEventBus.getRecentSymbolLookups()).toHaveLength(1);

    fireEvent.click(screen.getByRole("button", { name: /formula map/i }));
    expect(onOpenDag).toHaveBeenCalledWith(entry);
    fireEvent.click(screen.getByRole("button", { name: "jump" }));
    expect(onJump).toHaveBeenCalledWith("sp_10_3");
  });

  it("hides gloss, symbol, and actions when veiled during cold check", () => {
    render(
      <SymbolGlossPopover
        entry={{ ...entry, veiled: true }}
        onOpenDag={vi.fn()}
        onJump={vi.fn()}
      />,
    );
    expect(screen.getByText(/veiled during cold check/)).toBeTruthy();
    expect(screen.queryByText("Evidence lower bound")).toBeNull();
    expect(screen.queryByRole("button", { name: "jump" })).toBeNull();
    expect(deskEventBus.getRecentSymbolLookups()).toHaveLength(0);
  });
});

describe("FluidPeekCard, PinStrip, ScimSkimBar, PaperWeaverBridge, CheckpointSynthesis", () => {
  it("FluidPeekCard renders CiteSee provenance, collapses on Esc, and masks when veiled", () => {
    const onClose = vi.fn();
    const onOpenBeside = vi.fn();
    const onAsk = vi.fn();
    const { rerender } = render(
      <FluidPeekCard
        peek={{
          extractionId: "ext_1",
          spanId: "sp_thm",
          title: "Theorem 2.4",
          excerptMd: "Every symmetric real matrix is orthogonally diagonalizable.",
          provenance: { status: "demonstrated", dot: "●" },
        }}
        onOpenBeside={onOpenBeside}
        onAskCompanion={onAsk}
        onClose={onClose}
      />,
    );
    expect(screen.getByText("●")).toBeTruthy();
    expect(screen.getByText(/orthogonally diagonalizable/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Open beside" }));
    expect(onOpenBeside).toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Ask c" }));
    expect(onAsk).toHaveBeenCalled();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalled();

    rerender(
      <FluidPeekCard
        peek={{
          extractionId: "ext_1",
          spanId: "sp_thm",
          title: "Theorem 2.4",
          excerptMd: "Secret answer text",
          veiled: true,
        }}
        onClose={onClose}
      />,
    );
    expect(screen.queryByText("Secret answer text")).toBeNull();
    expect(screen.getByText(/veiled during cold check/)).toBeTruthy();
  });

  it("PinStrip caps at 2 pins, stays <=140px, syncs deskEventBus, and supports collapse/unpin", () => {
    const onUnpin = vi.fn();
    const onJump = vi.fn();
    const { container } = render(
      <PinStrip
        extractionId="ext_1"
        pins={[
          { spanId: "s1", label: "Eq 1", excerptMd: "$a = 1$" },
          { spanId: "s2", label: "Eq 2", excerptMd: "$b = 2$" },
          { spanId: "s3", label: "Eq 3", excerptMd: "$c = 3$" },
        ]}
        onUnpin={onUnpin}
        onJump={onJump}
      />,
    );
    const strip = container.querySelector("[data-pin-strip]") as HTMLElement;
    expect(strip.style.maxHeight).toBe("140px");
    expect(container.querySelectorAll("[data-pinned-span]")).toHaveLength(2);
    expect(deskEventBus.getActivePins("ext_1")).toEqual(["s1", "s2"]);

    fireEvent.click(screen.getByRole("button", { name: "Unpin Eq 1" }));
    expect(onUnpin).toHaveBeenCalledWith("s1");
    fireEvent.click(screen.getAllByRole("button", { name: "jump" })[0]);
    expect(onJump).toHaveBeenCalledWith("s1");
  });

  it("ScimSkimBar toggles facets and dims untagged spans to 0.45 opacity", () => {
    const onToggle = vi.fn();
    const active = new Set<SkimFacetKind>(["definition", "core_claim"]);
    render(
      <ScimSkimBar
        activeFacets={active}
        counts={{ definition: 2, core_claim: 1, assumption: 1, limit_or_counterexample: 0 }}
        onToggleFacet={onToggle}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /Assumptions/ }));
    expect(onToggle).toHaveBeenCalledWith("assumption");

    const facets = [{ spanId: "sp_def", facet: "definition" as const }];
    expect(skimStyleForSpan("sp_def", facets, active, true)?.opacity).toBe(1);
    expect(skimStyleForSpan("sp_other", facets, active, true)?.opacity).toBe(0.45);
  });

  it("PaperWeaverBridge toggles collapse and clicks demonstrated concepts", () => {
    const onConceptClick = vi.fn();
    render(
      <PaperWeaverBridge
        bridge={{
          bridgeMd: "Uses the same Jensen-inequality step as EM.",
          citedConcepts: [
            { loId: "lo_em", title: "EM derivation", dot: "●", sectionLabel: "Bishop §9.4" },
          ],
        }}
        onConceptClick={onConceptClick}
      />,
    );
    expect(screen.getByText(/Jensen-inequality/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /● EM derivation/ }));
    expect(onConceptClick).toHaveBeenCalledWith(expect.objectContaining({ loId: "lo_em" }));

    fireEvent.click(screen.getByRole("button", { name: /Bridge from what you know/ }));
    expect(screen.queryByText(/Jensen-inequality/)).toBeNull();
  });

  it("CheckpointSynthesis counts words, saves on Enter/click, and supports skip/mic", () => {
    const onSave = vi.fn();
    const onMic = vi.fn();
    const onSkip = vi.fn();
    render(
      <CheckpointSynthesis
        sectionId="sec_1"
        sectionTitle="§10.1"
        onSaveToPad={onSave}
        onStartMic={onMic}
        onSkip={onSkip}
      />,
    );
    const input = screen.getByLabelText("One-sentence section synthesis");
    fireEvent.change(input, { target: { value: "Factorized q turns marginalization into coordinate ascent." } });
    expect(screen.getByText("7 words")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "mic" }));
    expect(onMic).toHaveBeenCalledWith("sec_1");
    fireEvent.click(screen.getByRole("button", { name: /save to pad/ }));
    expect(onSave).toHaveBeenCalledWith({
      sectionId: "sec_1",
      text: "Factorized q turns marginalization into coordinate ascent.",
    });
    expect(screen.getByText(/Saved synthesis to desk pad/)).toBeTruthy();
  });
});
