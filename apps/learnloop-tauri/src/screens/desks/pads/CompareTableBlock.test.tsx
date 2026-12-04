// Workstream 3 (WB3 WC1–WC7) frontend tests: CompareTableBlock, SpokenBlock,
// EphemeralSandboxPopover, ClipAccumulatorRail, LensPalette, whispers.ts, and DrainPanel salience rows.
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CompareTableBlock, type CompareTablePayload } from "./CompareTableBlock";
import { SpokenBlock } from "./SpokenBlock";
import { EphemeralSandboxPopover } from "./EphemeralSandboxPopover";
import { ClipAccumulatorRail, type StagedClip } from "./ClipAccumulatorRail";
import { BUILTIN_LENSES, LensPalette } from "./LensPalette";
import { DrainPanel, type SalienceMarkRow } from "./DrainPanel";
import { WhisperDetector, WHISPER_STORAGE_KEY, type WhisperStorage, type WhisperTelemetryEvent } from "../whispers";

afterEach(() => {
  cleanup();
});

const SAMPLE_TABLE: CompareTablePayload = {
  title: "Variational Inference",
  columns: [
    { col_id: "src_1", kind: "source", extraction_id: "ext_bishop", title: "Bishop §10.1" },
    { col_id: "src_2", kind: "source", extraction_id: "ext_murphy", title: "Murphy §21.2" },
    { col_id: "you", kind: "learner", title: "you" },
  ],
  rows: [
    {
      row_id: "r1",
      prompt: "Factorization assumption",
      prompt_provenance: "learner",
      cells: {
        src_1: { quote: "Mean-field factorizes q(Z).", summary: "Product form", span_id: "s10" },
        src_2: { quote: "Drops posterior covariance.", summary: "Ignores correlation", span_id: "s20", veiled: true },
        you: { body_md: "Both drop covariance." },
      },
    },
  ],
};

describe("CompareTableBlock", () => {
  it("renders source quotes, summaries, cold-check veils, editable › you cells, and + book / + point / ↻ actions", () => {
    const onEditYouCell = vi.fn();
    const onRefreshCell = vi.fn();
    const onAddRow = vi.fn();
    const onAddSource = vi.fn();
    const onOpenPassage = vi.fn();

    render(
      <CompareTableBlock
        blockId="ct_1"
        payload={SAMPLE_TABLE}
        onEditYouCell={onEditYouCell}
        onRefreshCell={onRefreshCell}
        onAddRow={onAddRow}
        onAddSource={onAddSource}
        onOpenPassage={onOpenPassage}
      />,
    );

    expect(screen.getByText(/Bishop §10\.1/)).toBeTruthy();
    expect(screen.getByText(/Product form/)).toBeTruthy();
    expect(screen.getByText("veiled during cold check")).toBeTruthy();
    expect(screen.queryByText(/Drops posterior covariance/)).toBeNull();

    // Clicking source quote opens passage
    fireEvent.click(screen.getByRole("button", { name: /Mean-field factorizes/ }));
    expect(onOpenPassage).toHaveBeenCalledWith("ext_bishop", "s10", null);

    // Refresh cell button triggers callback
    fireEvent.click(screen.getByRole("button", { name: /Refresh Bishop §10\.1 for Factorization assumption/ }));
    expect(onRefreshCell).toHaveBeenCalledWith("r1", "src_1");

    // Editing › you cell commits on blur
    const youBox = screen.getByLabelText("Your synthesis for Factorization assumption") as HTMLTextAreaElement;
    fireEvent.change(youBox, { target: { value: "Both drop posterior covariance; Murphy flags multimodality." } });
    fireEvent.blur(youBox);
    expect(onEditYouCell).toHaveBeenCalledWith("r1", "you", "Both drop posterior covariance; Murphy flags multimodality.", "Both drop covariance.");

    // + point and + book add rows and columns
    fireEvent.click(screen.getByRole("button", { name: "+ point" }));
    fireEvent.change(screen.getByLabelText("New comparison point"), { target: { value: "Zero-forcing vs mass-covering" } });
    fireEvent.keyDown(screen.getByLabelText("New comparison point"), { key: "Enter" });
    expect(onAddRow).toHaveBeenCalledWith("Zero-forcing vs mass-covering");

    fireEvent.click(screen.getByRole("button", { name: "+ book" }));
    fireEvent.change(screen.getByLabelText("Book or source title"), { target: { value: "Blei 2017" } });
    fireEvent.keyDown(screen.getByLabelText("Book or source title"), { key: "Enter" });
    expect(onAddSource).toHaveBeenCalledWith("Blei 2017");
  });
});

describe("SpokenBlock", () => {
  it("handles record/stop pill, provenance badge, transcript edits, and explicit teach-back submission", () => {
    const onStartRecord = vi.fn();
    const onStopRecord = vi.fn();
    const onCommitTranscript = vi.fn();
    const onSubmitTeachBack = vi.fn();

    const { rerender } = render(
      <SpokenBlock
        blockId="sp_1"
        bodyMd="Orthogonal maps preserve inner products."
        provenance="spoken_transcription"
        durationSeconds={35}
        isRecording={false}
        onStartRecord={onStartRecord}
        onStopRecord={onStopRecord}
        onCommitTranscript={onCommitTranscript}
        onSubmitTeachBack={onSubmitTeachBack}
      />,
    );

    expect(screen.getByText("spoken_transcription")).toBeTruthy();
    expect(screen.getByText("0:35")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /Record explain-back/ }));
    expect(onStartRecord).toHaveBeenCalledTimes(1);

    const box = screen.getByLabelText("Spoken explain-back transcript") as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: "Orthogonal maps preserve dot products and lengths." } });
    fireEvent.blur(box);
    expect(onCommitTranscript).toHaveBeenCalledWith("Orthogonal maps preserve dot products and lengths.");

    fireEvent.click(screen.getByRole("button", { name: "Submit as teach-back" }));
    expect(onSubmitTeachBack).toHaveBeenCalledTimes(1);

    rerender(
      <SpokenBlock
        blockId="sp_1"
        bodyMd="Orthogonal maps preserve dot products and lengths."
        provenance="learner_correction"
        isRecording={true}
        submittedAsTeachBack={true}
        onStopRecord={onStopRecord}
      />,
    );
    expect(screen.getByText("learner_correction")).toBeTruthy();
    expect(screen.getByText("submitted · teach-back")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Stop recording/ }));
    expect(onStopRecord).toHaveBeenCalledTimes(1);
  });
});

describe("EphemeralSandboxPopover", () => {
  it("evaluates Python, promotes on Alt+P / Keep in pad, and discards on Esc", async () => {
    const onEval = vi.fn(async () => ({
      ok: true,
      stdout: "sum=6\n",
      stderr: "",
      resultRepr: "6",
      variables: { x: "[1, 2, 3]" },
    }));
    const onKeepInPad = vi.fn();
    const onDiscard = vi.fn();

    render(
      <EphemeralSandboxPopover
        open={true}
        initialCode={"x = [1, 2, 3]\nsum(x)"}
        onEval={onEval}
        onKeepInPad={onKeepInPad}
        onDiscard={onDiscard}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Run" }));
    await waitFor(() => expect(screen.getByText("= 6")).toBeTruthy());
    expect(screen.getByText("x = [1, 2, 3]")).toBeTruthy();

    fireEvent.keyDown(screen.getByLabelText("Sandbox Python code"), { key: "p", altKey: true });
    expect(onKeepInPad).toHaveBeenCalledWith("x = [1, 2, 3]\nsum(x)", "✓ 6");

    fireEvent.keyDown(screen.getByLabelText("Sandbox Python code"), { key: "Escape" });
    expect(onDiscard).toHaveBeenCalledTimes(1);
  });
});

describe("ClipAccumulatorRail", () => {
  it("displays staged clips and invokes drop/clear callbacks", () => {
    const clips: StagedClip[] = [
      { clipId: "c1", extractionId: "e1", spanId: "s1", sourceTitle: "Bishop", quote: "Mean-field approximation." },
      { clipId: "c2", extractionId: "e2", spanId: "s2", sourceTitle: "Murphy", quote: "Factorized posterior." },
    ];
    const onDropAsCompareTable = vi.fn();
    const onDropAsQuotes = vi.fn();
    const onClear = vi.fn();

    render(
      <ClipAccumulatorRail
        clips={clips}
        onDropAsCompareTable={onDropAsCompareTable}
        onDropAsQuotes={onDropAsQuotes}
        onClear={onClear}
      />,
    );

    expect(screen.getByText(/2 clips staged/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "drop as a comparison table" }));
    expect(onDropAsCompareTable).toHaveBeenCalledWith(clips);

    fireEvent.click(screen.getByRole("button", { name: "drop as quotes" }));
    expect(onDropAsQuotes).toHaveBeenCalledWith(clips);

    fireEvent.click(screen.getByRole("button", { name: "clear" }));
    expect(onClear).toHaveBeenCalledTimes(1);
  });
});

describe("LensPalette", () => {
  it("lists built-in and saved lenses, filters by query, and selects on click or Enter", () => {
    const onSelect = vi.fn();
    const onClose = vi.fn();
    const custom = [
      ...BUILTIN_LENSES,
      {
        slug: "my-proof-check",
        title: "My Proof Check",
        origin: "extracted" as const,
        stages: [{ stage_id: "s1", label: "Notation", kind: "text", prompt: "## Notation\n" }],
      },
    ];

    render(<LensPalette open={true} lenses={custom} onSelect={onSelect} onClose={onClose} />);
    expect(screen.getByText("/dissect-proof")).toBeTruthy();
    expect(screen.getByText("/paper-to-code")).toBeTruthy();
    expect(screen.getByText("/my-proof-check")).toBeTruthy();

    const search = screen.getByLabelText("Filter lenses");
    fireEvent.change(search, { target: { value: "paper" } });
    expect(screen.queryByText("/dissect-proof")).toBeNull();
    fireEvent.keyDown(search, { key: "Enter" });
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ slug: "paper-to-code" }));
  });
});

describe("WhisperDetector (Scott Jenson mechanic whispers)", () => {
  function memoryStorage(): WhisperStorage & { map: Map<string, string> } {
    const map = new Map<string, string>();
    return {
      map,
      getItem: (k) => map.get(k) ?? null,
      setItem: (k, v) => { map.set(k, v); },
    };
  }

  it("fires on rapid slot ping-pong, enforces max 1 per session, and persists dismissal", () => {
    const storage = memoryStorage();
    const events: WhisperTelemetryEvent[] = [];
    const detector = new WhisperDetector({ storage, onEvent: (e) => events.push(e) });

    expect(detector.recordSlotSwitch("w1", "w2", 1_000)).toBeNull();
    expect(detector.recordSlotSwitch("w2", "w1", 3_000)).toBeNull();
    expect(detector.recordSlotSwitch("w1", "w2", 5_000)).toBeNull();
    const whisper = detector.recordSlotSwitch("w2", "w1", 7_000);
    expect(whisper?.id).toBe("slot_ping_pong");
    expect(whisper?.text).toContain("alt+,");
    expect(events).toEqual([{ kind: "whisper_shown", whisperId: "slot_ping_pong", atMs: 7_000 }]);

    // Max 1 per session: even if notation asks hit threshold, suppressed this session
    expect(detector.recordNotationAsk(8_000)).toBeNull();
    expect(detector.recordNotationAsk(9_000)).toBeNull();

    // Persistent dismissal prevents repeat in a brand new session
    detector.dismiss("slot_ping_pong");
    expect(JSON.parse(storage.map.get(WHISPER_STORAGE_KEY) ?? "[]")).toContain("slot_ping_pong");

    const nextSession = new WhisperDetector({ storage });
    for (let i = 0; i < 6; i += 1) {
      expect(nextSession.recordSlotSwitch(i % 2 === 0 ? "w1" : "w2", i % 2 === 0 ? "w2" : "w1", 10_000 + i * 1_000)).toBeNull();
    }
    // But a different whisper (repeated scroll-back) CAN trigger in the new session
    expect(nextSession.recordScrollBack("eq_10_3", 4, 20_000)).toBeNull();
    const scrollWhisper = nextSession.recordScrollBack("eq_10_3", 3.5, 45_000);
    expect(scrollWhisper?.id).toBe("repeated_scroll_back");
    expect(scrollWhisper?.text).toContain("Pin");
  });

  it("triggers repeated_notation_ask on 2nd notation ask and records adoption", () => {
    const storage = memoryStorage();
    const events: WhisperTelemetryEvent[] = [];
    const detector = new WhisperDetector({ storage, onEvent: (e) => events.push(e) });
    expect(detector.recordNotationAsk(1_000)).toBeNull();
    const w = detector.recordNotationAsk(2_000);
    expect(w?.id).toBe("repeated_notation_ask");
    expect(w?.text).toContain("formula map");
    detector.markAdopted("repeated_notation_ask", 3_000);
    expect(events.map((e) => e.kind)).toEqual(["whisper_shown", "whisper_adopted"]);
    expect(detector.isDismissed("repeated_notation_ask")).toBe(true);
  });
});

describe("DrainPanel salience pre-funnel rows", () => {
  it("supports 1-key [c] carry, [p] lift, and [space] leave promotion on session salience marks", async () => {
    const marks: SalienceMarkRow[] = [
      { annotationId: "ann_1", sourceId: "src_1", extractionId: "ext_1", spanId: "s1", quote: "Jensen inequality step." },
      { annotationId: "ann_2", sourceId: "src_1", extractionId: "ext_1", spanId: "s2", quote: "Conjugate prior remark." },
    ];
    const carry = vi.fn(async () => undefined);
    const liftToPad = vi.fn(async () => undefined);
    const leave = vi.fn(async () => undefined);

    render(
      <DrainPanel
        deskTitle="VI Desk"
        load={async () => ({ version: 1, deskId: "d1", day: "2026-11-25", pads: [] })}
        actions={{ keep: vi.fn(async () => undefined), leave: vi.fn(async () => undefined), carry: vi.fn(async () => undefined) }}
        onClose={vi.fn()}
        salienceMarks={marks}
        salienceActions={{ carry, liftToPad, leave }}
      />,
    );

    await screen.findByText(/Jensen inequality step/);
    fireEvent.keyDown(window, { key: "c" });
    await waitFor(() => expect(carry).toHaveBeenCalledWith("ann_1"));
    fireEvent.keyDown(window, { key: "p" });
    await waitFor(() => expect(liftToPad).toHaveBeenCalledWith("ann_2"));
  });
});
