// Focused unit + DeskShell integration tests for WB3 Reader Workbench wiring (useWb3Desk + DeskShell + Companion).
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { PadOpDto } from "../../api/dto";
import { FixtureGoal } from "../../fixtures/desks/goal";
import { FIXTURE_LIBRARY, FIXTURE_SOURCES } from "../../fixtures/desks/sources";
import { FixtureDeskServer } from "../../fixtures/desks/workspace";
import { deskEventBus, resetDeskEventBusForTests } from "./deskEventBus";
import { DeskShell, type CompanionTransport, type DeskTransport, type PaneRenderInput } from "./DeskShell";
import type { GoalTransport } from "./goal/controller";
import { REAL_TIMERS, type Timers } from "./keys/router";
import { useWb3Desk, type Wb3DeskApi } from "./useWb3Desk";
import type { WhisperStorage } from "./whispers";

vi.mock("../../api/client", () => ({
  api: {
    checkOpenInline: async () => ({ administration: null }),
    readerPromptContract: async () => ({
      version: "test",
      context: "reader",
      readerEnabled: true,
      notSocraticByDefault: true,
      defaultAnswerMode: "answer_directly",
      answerModes: ["answer_directly"],
      mayReveal: [],
      manifestIncludes: [],
      manifestNeverIncludes: [],
      citations: "spans",
      exposureOnCommit: "none",
      inquiryEnabled: true,
    }),
  },
}));
vi.mock("./windows/SourceWindow", () => ({ SourceWindow: () => null }));
vi.mock("./windows/PanelWindow", () => ({
  PANEL_TITLES: { guide: "Guide", notes: "Notes", path: "Reading path", library: "Library" },
  LibraryPanel: () => null,
  PathPanel: () => null,
  RailHostPanel: () => null,
}));

function memoryWhisperStorage(): WhisperStorage {
  const map = new Map<string, string>();
  return {
    getItem: (key) => map.get(key) ?? null,
    setItem: (key, value) => void map.set(key, value),
  };
}

function makeFakeTimers() {
  let currentMs = 10_000;
  let nextId = 1;
  const tasks = new Map<number, { fn: () => void; at: number }>();
  const timers: Timers = {
    set: (fn, ms) => {
      const id = nextId++;
      tasks.set(id, { fn, at: currentMs + ms });
      return id;
    },
    clear: (handle) => {
      tasks.delete(handle as number);
    },
    now: () => currentMs,
  };
  const advance = (ms: number) => {
    currentMs += ms;
    for (const [id, task] of [...tasks.entries()]) {
      if (task.at <= currentMs) {
        tasks.delete(id);
        task.fn();
      }
    }
  };
  return { timers, advance };
}

function makeWb3ApiMock(): Wb3DeskApi {
  return {
    deskSetPosture: vi.fn(async () => ({ ok: true })),
    goalSetPosture: vi.fn(async () => ({ ok: true })),
    pathDependencyTrace: vi.fn(async () => ({
      upstream_blockers: [{ learning_object_id: "lo_prereq", title: "Prereq", readiness: "untested" }],
      downstream_unlocks: [{ learning_object_id: "lo_next", title: "Next", readiness: "untested" }],
    })),
    pathPassState: vi.fn(async () => ({
      current_pass: 1,
      pass2_eligible: false,
      pre_questions: ["Why normalize?"],
    })),
    pathCompletePass1: vi.fn(async () => ({
      current_pass: 2,
      pass2_eligible: true,
      connect_with_section: "4 Cross-entropy",
      contrast_prompt: "Contrast softmax with cross-entropy.",
    })),
    sourceFlowGetSymbols: vi.fn(async () => ({
      cached: false,
      symbols: [],
      dags: [],
    })),
    sourceFlowEnsureSymbols: vi.fn(async () => ({
      done: true,
      result: {
        cached: true,
        symbols: [
          {
            symbol_latex: "\\tau",
            short_gloss: "temperature",
            defining_span_id: "sp_1",
            readiness: "demonstrated",
          },
        ],
        dags: [],
      },
    })),
    sourceFlowSectionBridge: vi.fn(async () => ({
      section_id: "sec_1",
      bridge_md: "Builds on **exponentiation**.",
      cited_concepts: [{ lo_id: "lo_exp", title: "Exponentiation", dot: "●" }],
    })),
    sourceFlowSkimFacets: vi.fn(async () => ({
      facets: [{ span_id: "sp_1", facet: "definition" }],
    })),
    sourceFlowFluidPeek: vi.fn(async () => ({
      extraction_id: "ext_1",
      span_id: "sp_2",
      title: "Lemma 1",
      excerpt_md: "Sum of weights equals 1.",
      provenance: { status: "demonstrated", dot: "●" },
    })),
    sourceFlowCiteseeBadges: vi.fn(async () => ({ badges: [] })),
    padCompareTableCreateFromCompare: vi.fn(async () => ({ block_id: "blk_ct" })),
    padSalienceDrop: vi.fn(async () => ({ annotation_id: "ann_sal_1" })),
    padSpokenTranscribe: vi.fn(async () => ({ block_id: "blk_sp_1" })),
    notebookSandboxEval: vi.fn(async ({ code }) => ({
      ok: true,
      stdout: `ran: ${code}\n`,
      stderr: "",
      result_repr: "42",
      variables: { x: "42" },
    })),
  };
}

let idCounter = 0;
const mintId = (prefix: string) => `${prefix}_${++idCounter}`;

beforeEach(() => {
  idCounter = 0;
  resetDeskEventBusForTests();
  const storage = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (k: string) => storage.get(k) ?? null,
    setItem: (k: string, v: string) => void storage.set(k, v),
    removeItem: (k: string) => void storage.delete(k),
    clear: () => storage.clear(),
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.getSelection()?.removeAllRanges();
});

describe("useWb3Desk hook", () => {
  it("handles posture toggle, path rail/full toggle, dependency trace, and Timeful pass state", async () => {
    const wb3Api = makeWb3ApiMock();
    const { timers } = makeFakeTimers();
    const toast = vi.fn();
    let pathOpen = false;

    const { result } = renderHook(() =>
      useWb3Desk({
        deskId: "desk_1",
        goalId: "goal_1",
        timers,
        mintId,
        toast,
        wb3Api,
        whisperStorage: memoryWhisperStorage(),
        ensureRunningPad: async () => ({ padId: "pad_1", nextPositionKey: () => "a1" }),
        commitPadOps: vi.fn(() => true),
        ensurePathOpen: () => {
          pathOpen = true;
          return true;
        },
      }),
    );

    expect(result.current.posture).toBe("syllabus");
    act(() => result.current.setPosture("quest"));
    expect(result.current.posture).toBe("quest");
    expect(wb3Api.deskSetPosture).toHaveBeenCalledWith({ deskId: "desk_1", posture: "quest" });
    expect(wb3Api.goalSetPosture).toHaveBeenCalledWith({ goalId: "goal_1", posture: "quest" });

    // shift+p when closed opens PathView in non-modal rail mode; pressing again expands to full
    act(() => {
      expect(result.current.handlePathExpandAction(pathOpen)).toBe(true);
    });
    expect(pathOpen).toBe(true);
    expect(result.current.pathMode).toBe("rail");
    act(() => {
      expect(result.current.handlePathExpandAction(true)).toBe(true);
    });
    expect(result.current.pathMode).toBe("full");

    // Dependency trace & Pass 1/2 state
    act(() => result.current.requestDependencyTrace("lo_target", "upstream"));
    await waitFor(() => expect(result.current.dependencyTrace["lo_target"]?.upstreamBlockers).toHaveLength(1));
    expect(wb3Api.pathDependencyTrace).toHaveBeenCalledWith({ goalId: "goal_1", targetLoId: "lo_target" });

    act(() => result.current.loadPassState("ext_1", "sec_1"));
    await waitFor(() => expect(result.current.passInfo["ext_1/sec_1"]?.currentPass).toBe(1));
    act(() => result.current.completePass1("ext_1", "sec_1"));
    await waitFor(() => expect(result.current.passInfo["ext_1/sec_1"]?.pass2Eligible).toBe(true));
  });

  it("stages clips, drops as compare_table or quotes, and evaluates/promotes ephemeral sandbox", async () => {
    const wb3Api = makeWb3ApiMock();
    const { timers } = makeFakeTimers();
    const committed: Array<{ padId: string; ops: PadOpDto[] }> = [];
    let pos = 0;

    const { result } = renderHook(() =>
      useWb3Desk({
        deskId: "desk_1",
        goalId: null,
        timers,
        mintId,
        toast: vi.fn(),
        wb3Api,
        whisperStorage: memoryWhisperStorage(),
        ensureRunningPad: async () => ({ padId: "pad_run", nextPositionKey: () => `k_${++pos}` }),
        commitPadOps: (padId, ops) => {
          committed.push({ padId, ops });
          return true;
        },
      }),
    );

    act(() => {
      result.current.stageClip({ extractionId: "ext_a", spanId: "s1", sourceTitle: "Book A", quote: "First insight" });
      result.current.stageClip({ extractionId: "ext_b", spanId: "s2", sourceTitle: "Book B", quote: "Second insight" });
    });
    expect(result.current.stagedClips).toHaveLength(2);

    await act(async () => {
      await result.current.dropClipsAsCompareTable(result.current.stagedClips);
    });
    expect(wb3Api.padCompareTableCreateFromCompare).toHaveBeenCalledWith(
      expect.objectContaining({ padId: "pad_run" }),
    );
    expect(result.current.stagedClips).toHaveLength(0);

    // Stage and drop as quotes
    act(() => {
      result.current.stageClip({ extractionId: "ext_a", spanId: "s3", sourceTitle: "Book A", quote: "Quote line" });
    });
    await act(async () => {
      await result.current.dropClipsAsQuotes(result.current.stagedClips);
    });
    expect(committed[0]?.padId).toBe("pad_run");
    expect(committed[0]?.ops[0]).toMatchObject({ op: "insert_block", kind: "source_quote", bodyMd: "Quote line" });
    expect(result.current.stagedClips).toHaveLength(0);

    // Ephemeral sandbox eval + Keep in pad
    act(() => result.current.toggleSandbox());
    expect(result.current.sandboxOpen).toBe(true);
    let evalOut: Awaited<ReturnType<typeof result.current.evalSandbox>> | null = null;
    await act(async () => {
      evalOut = await result.current.evalSandbox("x = 42\nx");
    });
    expect(evalOut).toMatchObject({ ok: true, resultRepr: "42" });

    await act(async () => {
      await result.current.keepSandboxInPad("x = 42\nx", "✓ 42");
    });
    expect(result.current.sandboxOpen).toBe(false);
    expect(committed[1]?.ops[0]).toMatchObject({ op: "insert_block", kind: "cell", bodyMd: "x = 42\nx" });
  });

  it("loads source flow instruments, saves checkpoint synthesis, and triggers auto-dismissing whispers", async () => {
    const wb3Api = makeWb3ApiMock();
    const { timers, advance } = makeFakeTimers();
    const committed: PadOpDto[] = [];

    const { result } = renderHook(() =>
      useWb3Desk({
        deskId: "desk_1",
        goalId: null,
        timers,
        mintId,
        toast: vi.fn(),
        wb3Api,
        whisperStorage: memoryWhisperStorage(),
        ensureRunningPad: async () => ({ padId: "pad_run", nextPositionKey: () => "k_1" }),
        commitPadOps: (_padId, ops) => {
          committed.push(...ops);
          return true;
        },
      }),
    );

    // Flow instruments
    await act(async () => {
      await result.current.loadSectionFlow("ext_1", "sec_1");
    });
    expect(wb3Api.sourceFlowGetSymbols).toHaveBeenCalledWith({ extractionId: "ext_1", sectionId: "sec_1" });
    expect(wb3Api.sourceFlowEnsureSymbols).toHaveBeenCalledWith({ extractionId: "ext_1", sectionId: "sec_1" });
    expect(wb3Api.sourceFlowSectionBridge).toHaveBeenCalledWith({ extractionId: "ext_1", sectionId: "sec_1" });
    expect(wb3Api.sourceFlowCiteseeBadges).toHaveBeenCalledWith({ extractionId: "ext_1", sectionId: "sec_1" });
    expect(result.current.flowPropsFor("ext_1").bridge?.bridgeMd).toContain("exponentiation");

    act(() => {
      result.current.toggleSkimMode("ext_1", "sec_1");
    });
    await waitFor(() => expect(result.current.flowPropsFor("ext_1").skimFacets).toHaveLength(1));
    expect(result.current.flowPropsFor("ext_1").skimEnabled).toBe(true);

    await act(async () => {
      await result.current.openFluidPeek("ext_1", "sp_1", { targetSpanId: "sp_2" });
    });
    expect(result.current.flowPropsFor("ext_1").activeFluidPeek?.peek.title).toBe("Lemma 1");

    await act(async () => {
      await result.current.saveCheckpointSynthesis("ext_1", {
        sectionId: "sec_1",
        text: "Softmax normalizes logits via exponentials into a probability distribution.",
      });
    });
    expect(committed[0]).toMatchObject({
      op: "insert_block",
      kind: "text",
      provenance: "learner",
    });

    // Whisper: 4 alternating slot switches trigger slot_ping_pong, then auto-dismisses after 10s
    act(() => {
      result.current.recordSlotSwitch("w1", "w2");
      result.current.recordSlotSwitch("w2", "w1");
      result.current.recordSlotSwitch("w1", "w2");
      result.current.recordSlotSwitch("w2", "w1");
    });
    expect(result.current.activeWhisper?.id).toBe("slot_ping_pong");
    act(() => advance(10_000));
    expect(result.current.activeWhisper).toBeNull();
  });
});

describe("DeskShell WB3 integration", () => {
  function mountDesk(options: {
    wb3Api?: Wb3DeskApi;
    companionAsk?: ReturnType<typeof vi.fn>;
    withGoal?: boolean;
  } = {}) {
    const server = new FixtureDeskServer();
    const goal = new FixtureGoal();
    const companionAsk = options.companionAsk ?? vi.fn(async (input: { requestId: string }) => ({
      version: 1,
      requestId: input.requestId,
      status: "queued" as const,
      done: false,
      partialMd: "",
      citations: [],
      streamedPieces: 0,
      questionEventId: null,
      kept: false,
      answer: null,
      error: null,
    }));
    const transport: DeskTransport = {
      state: async () => server.state(),
      apply: async (input) => server.apply(input),
      library: async () => FIXTURE_LIBRARY,
      resolveExtraction: async (sourceId: string) =>
        Object.values(FIXTURE_SOURCES).find((s) => s.sourceId === sourceId)?.extractionId ?? sourceId,
    };
    const goalTransport: GoalTransport | undefined = options.withGoal
      ? {
          goals: async () => goal.goals(),
          choices: async () => goal.goalChoices(),
          band: async () => goal.band(),
          lens: async (input) => goal.lens(input.extractionId),
          sectionChoice: async (input) => goal.sectionChoice(input as never) as never,
          path: async () => goal.band().path,
          setDepth: async (input) => goal.setDepth(input.depth),
          override: async (input) => goal.override(input as never),
          setScope: async () => ({}),
          scopeDecide: async () => ({}),
        }
      : undefined;
    const companion: CompanionTransport = {
      companionAsk,
      companionAskJob: vi.fn(async ({ requestId }) => ({
        version: 1,
        requestId,
        status: "running" as const,
        done: false,
        partialMd: "",
        citations: [],
        streamedPieces: 0,
        questionEventId: null,
        kept: false,
        answer: null,
        error: null,
      })),
      companionAskCancel: vi.fn(async ({ requestId }) => ({
        version: 1,
        requestId,
        status: "cancelled" as const,
        done: true,
        partialMd: "",
        citations: [],
        streamedPieces: 0,
        questionEventId: null,
        kept: false,
        answer: null,
        error: null,
      })),
      companionHistory: async () => ({ version: 1, days: [], cursor: null }),
      searchEverything: vi.fn(async () => ({ version: 1, requestId: "s", status: "done", done: true, hits: [], error: null }) as never),
      searchJob: vi.fn(async () => ({ version: 1, requestId: "s", status: "done", done: true, hits: [], error: null }) as never),
    };
    const wb3Api = options.wb3Api ?? makeWb3ApiMock();

    render(
      <DeskShell
        vaultKey={`wb3-test-${Math.random()}`}
        onError={vi.fn()}
        transport={transport}
        goalTransport={goalTransport}
        companion={companion}
        wb3Api={wb3Api}
        timers={REAL_TIMERS}
        mintId={mintId}
        initialViewport={{ width: 1600, height: 960 }}
        renderPane={(input: PaneRenderInput) => (
          <div data-testid={`pane-${input.window.windowId}`}>
            <p data-span-id={`${input.window.windowId}_s1`}>
              Softmax turns raw scores into normalized probabilities.
            </p>
          </div>
        )}
      />,
    );
    return { server, wb3Api, companionAsk };
  }

  it("handles shift+p rail/full toggle, GoalBand posture switch, alt+shift+x sandbox, salience *, clip accumulator, and footer whisper", async () => {
    const { wb3Api } = mountDesk({ withGoal: true });
    await screen.findByTestId("pane-fx_w_book");
    await waitFor(() => expect(screen.getByRole("region", { name: "your goal" })).toBeTruthy());

    // GoalBand posture toggle -> calls deskSetPosture + goalSetPosture
    fireEvent.click(screen.getByRole("button", { name: "problems first" }));
    expect(wb3Api.deskSetPosture).toHaveBeenCalledWith({ deskId: "fx_desk_softmax", posture: "quest" });
    expect(wb3Api.goalSetPosture).toHaveBeenCalledWith({ goalId: "fx_goal_softmax", posture: "quest" });

    // shift+p opens PathView in non-modal rail mode; shift+p again expands to full dialog
    act(() => {
      fireEvent.keyDown(window, { key: "P", code: "KeyP", shiftKey: true });
    });
    const rail = await screen.findByRole("complementary", { name: "your path" });
    expect(rail.getAttribute("data-path-mode")).toBe("rail");
    act(() => {
      fireEvent.keyDown(window, { key: "P", code: "KeyP", shiftKey: true });
    });
    const full = await screen.findByRole("dialog", { name: "your path" });
    expect(full.getAttribute("data-path-mode")).toBe("full");
    act(() => {
      fireEvent.keyDown(full, { key: "Escape" });
    });
    expect(screen.queryByRole("dialog", { name: "your path" })).toBeNull();

    // `*` drops salience mark on focused source
    act(() => {
      fireEvent.keyDown(window, { key: "*", code: "Digit8", shiftKey: true });
    });
    expect(wb3Api.padSalienceDrop).toHaveBeenCalledWith(
      expect.objectContaining({
        sourceId: FIXTURE_SOURCES.book.sourceId,
        extractionId: FIXTURE_SOURCES.book.extractionId,
        spanId: "fx_w_book_s1",
      }),
    );

    // Select text and press `a` to stage a clip in ClipAccumulatorRail
    const span = document.querySelector<HTMLElement>('[data-span-id="fx_w_book_s1"]')!;
    const range = document.createRange();
    range.selectNodeContents(span);
    window.getSelection()!.removeAllRanges();
    window.getSelection()!.addRange(range);
    act(() => {
      fireEvent.keyDown(window, { key: "a", code: "KeyA" });
    });
    const clipRail = await screen.findByRole("region", { name: "Clip accumulator" });
    expect(within(clipRail).getByText(/1 clip staged/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "clear" }));
    expect(screen.queryByRole("region", { name: "Clip accumulator" })).toBeNull();

    // `alt+shift+x` opens EphemeralSandboxPopover, runs code, and discards on button click
    act(() => {
      fireEvent.keyDown(window, { key: "X", code: "KeyX", altKey: true, shiftKey: true });
    });
    const sandbox = await screen.findByRole("dialog", { name: "Ephemeral Python sandbox" });
    expect(sandbox).toBeTruthy();
    fireEvent.change(screen.getByLabelText("Sandbox Python code"), { target: { value: "2 + 2" } });
    fireEvent.click(screen.getByRole("button", { name: "Run" }));
    await waitFor(() => expect(wb3Api.notebookSandboxEval).toHaveBeenCalledWith({ code: "2 + 2" }));
    expect(await screen.findByText("= 42")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Discard" }));
    expect(screen.queryByRole("dialog", { name: "Ephemeral Python sandbox" })).toBeNull();

    // 4 alternating alt+l / alt+h switches trigger the quiet 1-line footer whisper
    act(() => {
      fireEvent.keyDown(window, { key: "l", code: "KeyL", altKey: true });
      fireEvent.keyDown(window, { key: "h", code: "KeyH", altKey: true });
      fireEvent.keyDown(window, { key: "l", code: "KeyL", altKey: true });
      fireEvent.keyDown(window, { key: "h", code: "KeyH", altKey: true });
    });
    const whisper = await screen.findByText(/Tip: alt\+, stacks two windows in one slot\./);
    expect(whisper).toBeTruthy();
    fireEvent.click(whisper);
    expect(screen.queryByText(/Tip: alt\+, stacks two windows in one slot\./)).toBeNull();
  });

  it("sends learnerHunch, pinnedSpanIds, and recentSymbolLookups with companionAsk when present", async () => {
    const companionAsk = vi.fn(async (input: { requestId: string }) => ({
      version: 1,
      requestId: input.requestId,
      status: "queued" as const,
      done: false,
      partialMd: "",
      citations: [],
      streamedPieces: 0,
      questionEventId: null,
      kept: false,
      answer: null,
      error: null,
    }));
    mountDesk({ companionAsk });
    await screen.findByTestId("pane-fx_w_book");

    // Emit pin + symbol lookup on deskEventBus
    deskEventBus.emit("flow:pinChange", {
      extractionId: FIXTURE_SOURCES.book.extractionId,
      pinnedSpanIds: ["fx_pin_1"],
    });
    deskEventBus.emit("flow:symbolLookup", {
      symbolLatex: "\\tau",
      extractionId: FIXTURE_SOURCES.book.extractionId,
      spanId: "fx_w_book_s1",
    });

    // Open Companion: nothing is asked yet, so no hunch is asked for (WB3V-6); typing the question brings it.
    act(() => {
      fireEvent.keyDown(window, { key: "C", code: "KeyC", shiftKey: true });
    });
    const askInput = await screen.findByLabelText("ask about this");
    expect(screen.queryByTestId("pre-reveal-hunch-box")).toBeNull();
    fireEvent.change(askInput, { target: { value: "Why does temperature scale logits?" } });
    const hunchInput = await screen.findByTestId("pre-reveal-hunch-input");
    fireEvent.change(hunchInput, { target: { value: "Higher temperature flattens the weights." } });
    fireEvent.keyDown(hunchInput, { key: "Enter" });

    await waitFor(() => expect(companionAsk).toHaveBeenCalled());
    expect(companionAsk).toHaveBeenCalledWith(
      expect.objectContaining({
        question: "Why does temperature scale logits?",
        learnerHunch: "Higher temperature flattens the weights.",
        pinnedSpanIds: ["fx_pin_1"],
        recentSymbolLookups: ["\\tau"],
      }),
    );
  });
});
