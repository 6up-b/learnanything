// A pad stack window (spec §10): it reads its pads and their proposals only while live, writes through the
// store (pad.apply), edits in place with the editor's keys, shows provenance (a quote is kept, never read as
// the learner's words), lifts a block out, submits only the learner's words, and labels proposals.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { PadOpDto, PadProposalDto, PadViewDto } from "../../../api/dto";
import { FixtureDeskServer } from "../../../fixtures/desks/workspace";
import { isTypingTarget, type Timers } from "../keys/router";
import { DIRECT_HUB, WindowScope, type WindowState } from "../lifecycle";
import { Poller } from "../../../api/poller";
import { DeskStore, type DeskStoreTransport } from "../store";
import { objectAt } from "../menu/model";
import { PadsHostContext, PendingFigures, type PadsApi, type PadsHost, type PadStackHandle } from "./host";
import { PadStackWindow, tabMeta } from "./PadStackWindow";

class ManualTimers implements Timers {
  queue: Array<{ fn: () => void; id: number }> = [];
  private next = 1;
  set(fn: () => void): unknown {
    const id = this.next++;
    this.queue.push({ fn, id });
    return id;
  }
  clear(handle: unknown): void {
    this.queue = this.queue.filter((entry) => entry.id !== handle);
  }
  now(): number {
    return 0;
  }
  fire(): void {
    const due = this.queue;
    this.queue = [];
    for (const entry of due) entry.fn();
  }
}

const PROPOSAL: PadProposalDto = {
  proposalId: "p1", blockId: "fx_b_r1", blockVersionId: "fx_b_r1_v1", foundBy: "passage_link",
  target: { content: { kind: "source", extraction_id: "fx_ext_softmax" }, target: { span_id: "fx_ext_softmax_s2_1" } },
  reasonMd: "a passage takes this further", quote: "a project-authored line", judgmentRef: null,
  createdAt: "2026-11-23T09:00:00Z", current: true, labels: [], shown: true,
} as PadProposalDto;
/** The running pad's proposal the fake server answers with (a test may swap it). */
const proposalNow = { value: PROPOSAL };

function fakeApi(): PadsApi & { calls: Array<[string, unknown]> } {
  const calls: Array<[string, unknown]> = [];
  const log = <T,>(name: string, value: T) => async (input?: unknown) => {
    calls.push([name, input]);
    return value;
  };
  return {
    calls,
    padProposals: async (input) => {
      calls.push(["padProposals", input]);
      return { version: 1, padId: input.padId, proposals: input.padId === "fx_pad_running" ? [proposalNow.value] : [] } as never;
    },
    proposalLabel: log("proposalLabel", {}),
    padSubmitBlock: async (input) => {
      calls.push(["padSubmitBlock", input]);
      return { version: 1, submissionId: input.submissionId, blockId: input.blockId, versionId: input.versionId, as: input.as, practiceItemId: input.target.practiceItemId, attemptId: "att1", teachBackId: null, created: true } as never;
    },
    carriedCarry: log("carriedCarry", { carried: {} as never, created: true }),
    requestTeachBack: log("requestTeachBack", { practiceItemId: "tb_item" }),
    passageUnionRange: log("passageUnionRange", { sections: [] } as never),
    authorPracticeItem: log("authorPracticeItem", { practiceItemId: "new_item" }),
    workbenchOpenProblems: log("workbenchOpenProblems", { problems: [{ sessionId: "wb1", practiceItemId: "item_problem" }] }),
    submitTeachBackTurn: log("submitTeachBackTurn", { done: true } as never),
    getSession: log("getSession", { checkpoint: null } as never),
    passageContent: async (input) => {
      calls.push(["passageContent", input]);
      const span = (input as { fromSpanId: string }).fromSpanId;
      return { version: 1, extractionId: input.extractionId, sourceId: "src_other", title: "Another book", withheld: false,
        spans: [{ spanId: span, text: "The whole passage, as the source has it, unclipped and with $x^2$ intact.", page: 12, t0: null, t1: null, sectionId: "sec3", sectionLabel: "3 Temperature", withheld: false }] } as never;
    },
  };
}

let minted = 0;
const TOASTS = new WeakMap<object, string[]>();
const toastsOf = (host: PadsHost) => TOASTS.get(host) ?? [];

/** The mounted stack's handle (the desks reach a stack through it). */
let stackHandleOf: () => PadStackHandle | null = () => null;

function mount(options: { state?: WindowState; server?: FixtureDeskServer; padIds?: string[]; practiceSessionId?: string | null; view?: Record<string, unknown>;
  /** Stand-ins for the transport's calls (a reply held back, a read that fails). */
  transport?: Partial<DeskStoreTransport> } = {}) {
  const server = options.server ?? new FixtureDeskServer();
  const timers = new ManualTimers();
  const store = new DeskStore("me", {
    state: async () => server.state(),
    apply: async (input) => server.apply(input),
    applyPad: async (input) => server.applyPad(input),
    padGet: async ({ padId }) => server.padGet(padId),
    ...options.transport,
  }, timers);
  const api = fakeApi();
  const views: Array<Record<string, unknown>> = [];
  const toasts: string[] = [];
  const host: PadsHost = {
    store,
    deskId: "fx_desk_softmax",
    mintId: (prefix) => `${prefix}_${++minted}`,
    today: () => "2026-11-23",
    api,
    practiceSessionId: options.practiceSessionId === undefined ? "session1" : options.practiceSessionId,
    openPassage: vi.fn(),
    openSearch: vi.fn(),
    askAbout: vi.fn(),
    toast: (text) => toasts.push(text),
    setView: (_windowId, view) => views.push(view),
    sourcePieces: () => [],
    menu: {
      promoted: { passagePromoted: async () => ({ rows: [], withheld: false }) as never,
        passagePromotedJob: vi.fn(), passagePromotedCancel: vi.fn(), label: vi.fn() },
      poller: new Poller({ setInterval: () => 1, clearInterval: () => undefined }),
      onPromoted: () => false, knows: vi.fn(),
    },
    register: (_windowId, handle) => {
      stackHandle = handle;
    },
    carry: vi.fn(),
    figures: new PendingFigures(),
    addToStack: vi.fn(),
  };
  const padIds = options.padIds ?? ["fx_pad_running", "fx_pad_deriving"];
  let stackHandle: PadStackHandle | null = null;
  stackHandleOf = () => stackHandle;
  // The desks' one right-click listener, as the shell has it: a pad line's menu opens in its window.
  const onContextMenuCapture = (event: React.MouseEvent) => {
    const object = objectAt(event.target as Element, () => "pad_stack", () => null, { x: event.clientX, y: event.clientY });
    if (object?.kind !== "pad_line" || !object.padId || !stackHandle) return;
    event.preventDefault();
    stackHandle.openMenu(object.padId, object.blockId ?? null, object.at, object.selection);
  };
  const ui = (state: WindowState) => (
    <WindowScope lifecycle={{ windowId: "w1", state }} hub={DIRECT_HUB}>
      <PadsHostContext.Provider value={host}>
        <div data-desk-window="w1" onContextMenuCapture={onContextMenuCapture}>
          <PadStackWindow windowId="w1" stack={padIds.map((padId) => ({ kind: "pad" as const, padId }))} view={options.view ?? {}} />
        </div>
      </PadsHostContext.Provider>
    </WindowScope>
  );
  let view = render(ui(options.state ?? "active"));
  const flush = async () => {
    for (let i = 0; i < 4; i += 1) {
      timers.fire();
      await act(async () => {
        await store.flush();
      });
    }
  };
  TOASTS.set(host, toasts);
  // The window closed and brought back (Undo Close), or the desks left and shown again: the same store, a new editor.
  const reopen = () => {
    view.unmount();
    view = render(ui("active"));
  };
  return { server, store, api, host, views, toasts, view, flush, reopen, rerender: (state: WindowState) => view.rerender(ui(state)) };
}

const sentOps = (server: FixtureDeskServer): PadOpDto[] => server.padBatches.flatMap((batch) => batch.ops as PadOpDto[]);
const block = (id: string) => document.querySelector<HTMLElement>(`[data-block="${id}"]`) as HTMLElement;
const textarea = () => document.querySelector<HTMLTextAreaElement>("[data-pad-editor] textarea");

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  proposalNow.value = PROPOSAL;
});

describe("a pad stack window", () => {
  it("shows the running pad's day headings and every block's provenance; a quote is kept, never read as your words", async () => {
    mount();
    await screen.findByText("SUN 22 NOV");
    expect(screen.getByText("MON 23 NOV · TODAY")).toBeTruthy();
    expect(block("fx_b_r1").getAttribute("data-emits")).toBe("yes");
    for (const id of ["fx_b_r2", "fx_b_r3", "fx_b_r5"]) {
      expect(block(id).getAttribute("data-emits"), id).toBe("no");
      expect(block(id).getAttribute("title"), id).toBe(id === "fx_b_r2" ? "From a source" : "From LearnLoop");
    }
    expect(within(block("fx_b_r4")).getByText("submitted · teach-back")).toBeTruthy();
    expect(within(block("fx_b_r2")).getByRole("button", { name: /Softmax, a short book p\.1 ↩/ })).toBeTruthy();
  });

  it("a pad holding only quotes says in its ⓘ that nothing on it is read as your words", async () => {
    const server = new FixtureDeskServer();
    const running = server.pads.fx_pad_running as PadViewDto;
    server.pads.fx_pad_quotes = { ...running, pad: { ...running.pad, padId: "fx_pad_quotes", kind: "named", title: "quotes" }, blocks: running.blocks.filter((each) => each.kind === "source_quote"), anchors: [] };
    mount({ server, padIds: ["fx_pad_quotes"] });
    await screen.findByText("write here");
    expect(document.querySelector("[data-pad-tab]")).toBeNull();
    for (const element of document.querySelectorAll("[data-block]")) expect(element.getAttribute("data-emits")).toBe("no");
    fireEvent.click(screen.getByRole("button", { name: "where your words go" }));
    expect(screen.getByText(/These pads have no writing that counts as your own words yet/)).toBeTruthy();
  });

  it("the jot line opens a new block in the editor; ↵ keeps it and opens the next; esc takes back a line never written", async () => {
    const { server, store, flush } = mount();
    await screen.findByText("jot · it lands here by default");
    fireEvent.click(screen.getByText("jot · it lands here by default"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    // The editor's frame and box are a typing scope: the desks' bare keys do not act while it is open.
    expect(document.querySelector("[data-pad-editor]")?.hasAttribute("data-desk-typing")).toBe(true);
    expect(isTypingTarget(textarea())).toBe(true);
    fireEvent.change(textarea() as HTMLTextAreaElement, { target: { value: "my own line" } });
    fireEvent.keyDown(textarea() as HTMLTextAreaElement, { key: "Enter" });
    await waitFor(() => expect(textarea()?.value).toBe(""));
    const blocks = store.pads.fx_pad_running.blocks;
    expect(blocks.some((each) => each.bodyMd === "my own line" && each.provenance === "learner" && each.day === "2026-11-23")).toBe(true);
    const fresh = blocks[blocks.length - 1];
    expect(fresh.bodyMd).toBe("");
    fireEvent.keyDown(textarea() as HTMLTextAreaElement, { key: "Escape" });
    await waitFor(() => expect(textarea()).toBeNull());
    expect(store.pads.fx_pad_running.blocks.some((each) => each.blockId === fresh.blockId)).toBe(false);
    await flush();
    const ops = sentOps(server).map((op) => op.op);
    expect(ops).toEqual(["insert_block", "edit_block", "insert_block", "remove_block"]);
  });

  it("UX-149: esc on a new line keeps the words typed on it, and its hint says so", async () => {
    // UX journey audit part 4 (beginner-r4 #70-71): the person pressed Escape to finish and the note vanished.
    const { store } = mount();
    await screen.findByText("jot · it lands here by default");
    fireEvent.click(screen.getByText("jot · it lands here by default"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    expect(document.querySelector("[data-pad-editor] .hintline")?.textContent).toContain("esc keeps it");
    fireEvent.change(textarea() as HTMLTextAreaElement, { target: { value: "a note I meant to keep" } });
    fireEvent.keyDown(textarea() as HTMLTextAreaElement, { key: "Escape" });
    await waitFor(() => expect(textarea()).toBeNull());
    expect(store.pads.fx_pad_running.blocks.some((each) => each.bodyMd === "a note I meant to keep")).toBe(true);
    // An existing line still puts it back, and says so.
    fireEvent.click(block("fx_b_r1"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    expect(document.querySelector("[data-pad-editor] .hintline")?.textContent).toContain("esc puts it back");
  });

  it("UX-149: an empty line reopened later is not a new line: esc still puts it back", async () => {
    // Only a line opened in this editing session keeps its words on Escape; an existing empty one reverts.
    const { store } = mount();
    await screen.findByText("jot · it lands here by default");
    fireEvent.click(screen.getByText("jot · it lands here by default"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    const fresh = store.pads.fx_pad_running.blocks[store.pads.fx_pad_running.blocks.length - 1];
    fireEvent.blur(textarea() as HTMLTextAreaElement);
    await waitFor(() => expect(textarea()).toBeNull());
    expect(store.pads.fx_pad_running.blocks.some((each) => each.blockId === fresh.blockId)).toBe(true);
    fireEvent.click(block(fresh.blockId));
    await waitFor(() => expect(textarea()).toBeTruthy());
    expect(document.querySelector("[data-pad-editor] .hintline")?.textContent).toContain("esc puts it back");
    fireEvent.change(textarea() as HTMLTextAreaElement, { target: { value: "words I did not mean" } });
    fireEvent.keyDown(textarea() as HTMLTextAreaElement, { key: "Escape" });
    await waitFor(() => expect(textarea()).toBeNull());
    expect(store.pads.fx_pad_running.blocks.some((each) => each.bodyMd === "words I did not mean")).toBe(false);
  });

  it("esc restores a block as it was, and blur keeps the edit", async () => {
    const { store } = mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.click(block("fx_b_r1"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    fireEvent.change(textarea() as HTMLTextAreaElement, { target: { value: "changed my mind" } });
    fireEvent.keyDown(textarea() as HTMLTextAreaElement, { key: "Escape" });
    await waitFor(() => expect(textarea()).toBeNull());
    expect(store.pads.fx_pad_running.blocks[0].bodyMd).toMatch(/^softmax keeps the winner/);
    fireEvent.click(block("fx_b_r1"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    fireEvent.change(textarea() as HTMLTextAreaElement, { target: { value: "kept on blur" } });
    fireEvent.blur(textarea() as HTMLTextAreaElement);
    await waitFor(() => expect(store.pads.fx_pad_running.blocks[0].bodyMd).toBe("kept on blur"));
  });

  it("a quote does not open in the editor: it is the source's words", async () => {
    mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.click(block("fx_b_r2"));
    expect(textarea()).toBeNull();
  });

  it("a pad the server has not made yet is asked for its proposals only once its creation is acknowledged", async () => {
    // WB3V-11: every desk's first pad was asked for before it existed (pad_not_found, once per walk).
    const server = new FixtureDeskServer();
    const order: string[] = [];
    const applyPad = server.applyPad.bind(server);
    server.applyPad = (input) => {
      order.push(`applyPad:${input.padId}`);
      return applyPad(input);
    };
    const { api, rerender, store } = mount({ state: "hidden", server, padIds: ["fx_pad_new"] });
    store.commitPad("fx_pad_new", [{ op: "create_pad", kind: "running", title: "notes", homeDeskId: "fx_desk_softmax" }]);
    const asked = api.padProposals.bind(api);
    api.padProposals = async (input) => {
      order.push(`padProposals:${input.padId}`);
      return asked(input);
    };
    rerender("active");
    await waitFor(() => expect(order).toContain("padProposals:fx_pad_new"));
    expect(order.indexOf("applyPad:fx_pad_new")).toBeGreaterThanOrEqual(0);
    expect(order.indexOf("applyPad:fx_pad_new")).toBeLessThan(order.indexOf("padProposals:fx_pad_new"));
  });

  it("a paused window reads no pad and no proposal and writes nothing; back on screen it reads them", async () => {
    const { server, api, rerender, store } = mount({ state: "hidden" });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });
    expect(api.calls.filter(([name]) => name === "padProposals")).toEqual([]);
    expect(store.pads.fx_pad_running).toBeUndefined();
    rerender("active");
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    await waitFor(() => expect(api.calls.filter(([name]) => name === "padProposals").length).toBe(2));
    // Paused again with the pads read: a click on the jot line writes nothing.
    rerender("hidden");
    const before = store.pads.fx_pad_running.blocks.length;
    fireEvent.click(screen.getByText("jot · it lands here by default"));
    expect(store.pads.fx_pad_running.blocks.length).toBe(before);
    expect(textarea()).toBeNull();
    expect(server.padBatches).toEqual([]);
  });

  it("lift out makes the block its own pad in this stack, leaving a stub", async () => {
    const { store, views, server, flush, host } = mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.click(within(block("fx_b_r1")).getByRole("button", { name: "lift out" }));
    const stub = store.pads.fx_pad_running.blocks.find((each) => each.blockId === "fx_b_r1");
    expect(stub?.kind).toBe("lifted");
    const newPadId = String(stub?.payload.lifted_to_pad_id);
    // Membership by its own op (add_to_stack), never a whole-view write.
    expect(host.addToStack).toHaveBeenCalledWith("w1", newPadId);
    expect(views).toEqual([]);
    expect(store.pads[newPadId]?.blocks[0].bodyMd).toMatch(/^softmax keeps the winner/);
    await flush();
    expect(sentOps(server).map((op) => op.op)).toEqual(["lift_out"]);
  });

  it("the pad menu offers submit only on the learner's words, and its marimo row is live (notebooks are in)", async () => {
    mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r2"));
    let menu = screen.getByRole("menu", { name: "the pad menu" });
    expect(within(menu).queryByText("Submit this block as…")).toBeNull();
    expect((within(menu).getByText("Python cell").closest("button") as HTMLButtonElement).disabled).toBe(false);
    expect(within(menu).queryByText(/arrives with notebooks/)).toBeNull();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("menu")).toBeNull();
    fireEvent.contextMenu(block("fx_b_r1"));
    menu = screen.getByRole("menu", { name: "the pad menu" });
    expect(await within(menu).findByText("Submit this block as…")).toBeTruthy();
  });

  it("the marimo row inserts an empty cell of the learner's below the line", async () => {
    const { store, flush } = mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(screen.getByText("Python cell"));
    await flush();
    const blocks = store.pads.fx_pad_running.blocks;
    const at = blocks.findIndex((each) => each.blockId === "fx_b_r1");
    expect(blocks[at + 1]).toMatchObject({ kind: "cell", provenance: "learner", bodyMd: "" });
  });

  it("Teach me on a line linked to two readings teaches the first reading's passages only (never its spans under another reading)", async () => {
    const { store, host, flush } = mount();
    const teachMe = vi.fn();
    host.teachMe = teachMe;
    await waitFor(() => expect(block("fx_b_r2")).toBeTruthy());
    store.commitPad("fx_pad_running", [
      { op: "link_anchor", blockId: "fx_b_r2", extractionId: "fx_ext_attention", spanId: "fx_ext_attention_s1_1", eventId: "lnk_other", expectedAnchorHead: null, annotationId: null },
      { op: "link_anchor", blockId: "fx_b_r2", extractionId: "fx_ext_softmax", spanId: "fx_ext_softmax_s1_4", eventId: "lnk_same", expectedAnchorHead: null, annotationId: null },
    ]);
    await flush();
    fireEvent.contextMenu(block("fx_b_r2"));
    fireEvent.click(await screen.findByText("Teach me this"));
    expect(teachMe).toHaveBeenCalledWith("fx_ext_softmax", ["fx_ext_softmax_s1_3", "fx_ext_softmax_s1_4"], ["fx_b_r2"]);
  });

  it("a notebook frame's right-click opens the pad menu labelled for its owner, without exposing unplaced frame text", async () => {
    const { store, flush } = mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    act(() => {
      stackHandleOf()?.openFrameMenu({ owner: "pad:fx_pad_running", padId: "fx_pad_running", lessonId: null, text: "<b>bold</b> words", x: 40, y: 40,
        label: "your pad", insertLabel: "insert at the end of this pad" });
    });
    const menu = screen.getByRole("menu", { name: "the pad menu" });
    expect(within(menu).getByText("your pad")).toBeTruthy();
    expect(menu.textContent).not.toContain("<b>bold</b> words");
    expect(menu.querySelector("b")).toBeNull();
    expect(within(menu).getByText("insert at the end of this pad")).toBeTruthy();
    // A pad's inserts from the frame land at the pad's end.
    fireEvent.click(within(menu).getByText("Python cell"));
    await flush();
    expect(store.pads.fx_pad_running.blocks.slice(-1)[0]).toMatchObject({ kind: "cell", provenance: "learner" });
    act(() => {
      stackHandleOf()?.openFrameMenu({ owner: "lesson:les9", padId: null, lessonId: "les9", text: "a cell's words", x: 40, y: 40,
        label: "the lesson", insertLabel: "add under this lesson (the notebook stays as the teacher made it)" });
    });
    const lesson = screen.getByRole("menu", { name: "the pad menu" });
    expect(within(lesson).getByText("the lesson")).toBeTruthy();
    expect(lesson.textContent).not.toContain("a cell's words");
    expect(within(lesson).getByText("add under this lesson (the notebook stays as the teacher made it)")).toBeTruthy();
    // Nothing of a pad's own (muting its suggestions) on a lesson's menu.
    expect(within(lesson).queryByText(/suggestions on this pad/)).toBeNull();
  });

  it("a piece of a source inserted from the menu lands below the line, linked to its passage in the same write", async () => {
    const { store, host, server, flush } = mount();
    host.sourcePieces = () => [{ label: "the passage in view · a book", extractionId: "fx_ext_x", spanId: "fx_ext_x_s4", text: "a passage's words", sourceTitle: "a book" }];
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(screen.getByText("the passage in view · a book"));
    // The piece's words are the passage's own, read whole (not the page's rendered text).
    await waitFor(() => expect(store.pads.fx_pad_running.blocks[1]?.kind).toBe("source_piece"));
    const blocks = store.pads.fx_pad_running.blocks;
    expect(blocks[1]).toMatchObject({ kind: "source_piece", provenance: "source", bodyMd: "The whole passage, as the source has it, unclipped and with $x^2$ intact." });
    expect(store.pads.fx_pad_running.anchors.some((anchor) => anchor.blockId === blocks[1].blockId && anchor.spanId === "fx_ext_x_s4")).toBe(true);
    await flush();
    expect(server.padBatches.map((batch) => (batch.ops as PadOpDto[]).map((op) => op.op))).toEqual([["insert_block", "link_anchor"]]);
  });

  it("a problem pad's block is submitted as my answer to its item, in the session, and shows its tag", async () => {
    const server = new FixtureDeskServer();
    const deriving = server.pads.fx_pad_deriving as PadViewDto;
    server.pads.fx_pad_problem = {
      ...deriving,
      pad: { ...deriving.pad, padId: "fx_pad_problem", kind: "problem", title: "a problem", workbenchSessionId: "wb1" },
      blocks: [{ ...deriving.blocks[0], blockId: "fx_b_p1", headVersionId: "fx_b_p1_v1", kind: "text", provenance: "learner", bodyMd: "my working", submissions: [] }],
      anchors: [],
    };
    const { api } = mount({ server, padIds: ["fx_pad_problem"] });
    await waitFor(() => expect(block("fx_b_p1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_p1"));
    fireEvent.click(await screen.findByText("Submit this block as…"));
    fireEvent.click(await screen.findByRole("button", { name: "my answer to this problem" }));
    await waitFor(() => expect(within(block("fx_b_p1")).getByText(/^submitted · attempt/)).toBeTruthy());
    const submitted = api.calls.find(([name]) => name === "padSubmitBlock")?.[1];
    expect(submitted).toMatchObject({ blockId: "fx_b_p1", versionId: "fx_b_p1_v1", as: "attempt", target: { sessionId: "session1", practiceItemId: "item_problem" } });
  });

  it("with no practice session a submission is not sent, and says why", async () => {
    const server = new FixtureDeskServer();
    const deriving = server.pads.fx_pad_deriving as PadViewDto;
    server.pads.fx_pad_problem = {
      ...deriving,
      pad: { ...deriving.pad, padId: "fx_pad_problem", kind: "problem", title: "a problem", workbenchSessionId: "wb1" },
      blocks: [{ ...deriving.blocks[0], blockId: "fx_b_p1", headVersionId: "fx_b_p1_v1", kind: "text", provenance: "learner", bodyMd: "my working", submissions: [] }],
      anchors: [],
    };
    const { api } = mount({ server, padIds: ["fx_pad_problem"], practiceSessionId: null });
    await waitFor(() => expect(block("fx_b_p1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_p1"));
    fireEvent.click(await screen.findByText("Submit this block as…"));
    fireEvent.click(await screen.findByRole("button", { name: "my answer to this problem" }));
    expect(await screen.findByText(/Open Practice to start a session/)).toBeTruthy();
    expect(api.calls.some(([name]) => name === "padSubmitBlock")).toBe(false);
  });

  it("a proposal's card opens after 160 ms; not this is a label; a card closed with nothing chosen is labelled ignored", async () => {
    const { api } = mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    const mark = await waitFor(() => {
      const found = within(block("fx_b_r1")).getByRole("button", { name: "Show suggestion" });
      return found;
    });
    vi.useFakeTimers();
    fireEvent.mouseEnter(mark);
    act(() => {
      vi.advanceTimersByTime(150);
    });
    expect(document.querySelector("[data-pad-card]")).toBeNull();
    act(() => {
      vi.advanceTimersByTime(20);
    });
    expect(document.querySelector('[data-pad-card="proposal"]')).toBeTruthy();
    fireEvent.mouseLeave(mark);
    act(() => {
      vi.advanceTimersByTime(230);
    });
    expect(document.querySelector("[data-pad-card]")).toBeNull();
    expect(api.calls.filter(([name]) => name === "proposalLabel").map(([, input]) => (input as { label: string }).label)).toEqual(["ignored"]);
    fireEvent.click(mark);
    fireEvent.click(screen.getByRole("button", { name: "not this" }));
    expect(api.calls.filter(([name]) => name === "proposalLabel").map(([, input]) => (input as { label: string }).label)).toEqual(["ignored", "not_this"]);
    expect(within(block("fx_b_r1")).queryByRole("button", { name: "Show suggestion" })).toBeNull();
  });
});

describe("a suggestion's card after the beginner's re-walk (UX-153)", () => {
  const openCard = async () => {
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    const mark = await waitFor(() => within(block("fx_b_r1")).getByRole("button", { name: "Show suggestion" }));
    fireEvent.click(mark);
    return document.querySelector<HTMLElement>('[data-pad-card="proposal"]')!;
  };

  it("a passage found by search has no quote, and its card shows no empty quote marks", async () => {
    // As the sidecar stores one: a search or another book's section carries no quote, only a passage link does.
    proposalNow.value = { ...PROPOSAL, foundBy: "search", reasonMd: "found by search, not checked", quote: "" };
    mount();
    const card = await openCard();
    expect(card.textContent).toContain("◇ found by search, not checked");
    expect(card.textContent).not.toContain("“”");
    expect(within(card).getByRole("button", { name: "open beside" })).toBeTruthy();
  });

  it("a quote, where there is one, is still shown", async () => {
    mount();
    const card = await openCard();
    expect(card.textContent).toContain("“a project-authored line”");
  });

  it("dismissed with the pointer on the card, the card leaves nothing behind", async () => {
    const { api } = mount();
    const card = await openCard();
    vi.useFakeTimers();
    fireEvent.mouseEnter(card);
    fireEvent.click(within(card).getByRole("button", { name: "dismiss" }));
    act(() => {
      vi.advanceTimersByTime(400);
    });
    expect(document.querySelector("[data-pad-card]")).toBeNull();
    expect(api.calls.filter(([name]) => name === "proposalLabel").map(([, input]) => (input as { label: string }).label)).toEqual(["dismiss"]);
  });
});

describe("what the pads' view toggle names (UX-150, the beginner's re-walk)", () => {
  it("says it shows these pads whole or in summary, and the pads say where highlights and passage notes are kept", async () => {
    mount();
    const toggle = await screen.findByRole("group", { name: "what the pads show" });
    // Highlights and notes on a passage are the book's annotations, kept beside the passage: "all notes" promised them here.
    expect(within(toggle).queryByRole("button", { name: "all notes" })).toBeNull();
    expect(within(toggle).getByRole("button", { name: "whole pads" }).getAttribute("aria-pressed")).toBe("true");
    expect(within(toggle).getByRole("button", { name: "summary" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "where your words go" }));
    expect(screen.getByRole("dialog", { name: "where your words go" }).textContent)
      .toContain("Your highlights and notes on a passage stay beside that passage in the book, not in these pads.");
  });
});

describe("the fix round (RD4 review)", () => {
  it("a click inside the editor (moving the caret) keeps the draft; blur writes it", async () => {
    const { store, server, flush } = mount();
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.click(block("fx_b_r1"));
    await waitFor(() => expect(textarea()).toBeTruthy());
    fireEvent.change(textarea() as HTMLTextAreaElement, { target: { value: "my new words" } });
    // The learner clicks inside the box to move the caret: the click bubbles to the block.
    fireEvent.mouseDown(textarea() as HTMLTextAreaElement);
    fireEvent.click(textarea() as HTMLTextAreaElement);
    expect(textarea()?.value).toBe("my new words");
    fireEvent.blur(textarea() as HTMLTextAreaElement);
    await waitFor(() => expect(textarea()).toBeNull());
    expect(store.pads.fx_pad_running.blocks[0].bodyMd).toBe("my new words");
    await flush();
    const edits = sentOps(server).filter((op) => op.op === "edit_block");
    expect(edits.map((op) => (op as { bodyMd?: string }).bodyMd)).toEqual(["my new words"]);
  });

  function anchoredRunning() {
    const server = new FixtureDeskServer();
    const running = server.pads.fx_pad_running as PadViewDto;
    running.anchors = [...running.anchors, { eventId: "fx_an_r1", blockId: "fx_b_r1", extractionId: "fx_ext_softmax", spanId: "fx_ext_softmax_s1_1", anchor: {}, annotationId: null, createdAt: "2026-11-22T09:00:00Z" }];
    return server;
  }
  async function openTeachBack(api: PadsApi) {
    api.passageUnionRange = (async () => ({ sections: [{ learningObjects: [{ learningObjectId: "lo1" }] }] })) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(await screen.findByText("Submit this block as…"));
    return screen.findByRole("button", { name: /a teach-back of the idea/ });
  }

  it("Make it practice saves once: a second press while the first save is on its way authors nothing more", async () => {
    const { api } = mount({ server: anchoredRunning() });
    api.passageUnionRange = (async () => ({ sections: [{ learningObjects: [{ learningObjectId: "lo1" }] }] })) as never;
    let finish: () => void = () => undefined;
    const authored: unknown[] = [];
    api.authorPracticeItem = ((input: unknown) => {
      authored.push(input);
      return new Promise((resolve) => { finish = () => resolve({ practiceItemId: "pi1" }); });
    }) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(await screen.findByText("Make it practice"));
    const sheet = await screen.findByRole("dialog", { name: "make it practice" });
    fireEvent.change(within(sheet).getAllByRole("textbox")[1], { target: { value: "the largest score wins" } });
    await waitFor(() => expect((within(sheet).getByText("save to my queue") as HTMLButtonElement).disabled).toBe(false));
    const save = within(sheet).getByText("save to my queue");
    fireEvent.click(save);
    fireEvent.click(within(sheet).getByRole("button", { name: "saving…" }));
    expect(authored).toHaveLength(1);
    await act(async () => {
      finish();
      await Promise.resolve();
    });
  });

  it("Make it practice sends one key per sheet with every save of it (a retry after a lost reply reuses it)", async () => {
    const { api } = mount({ server: anchoredRunning() });
    api.passageUnionRange = (async () => ({ sections: [{ learningObjects: [{ learningObjectId: "lo1" }] }] })) as never;
    const authored: Array<{ clientIdempotencyKey?: string }> = [];
    let lost = true;
    api.authorPracticeItem = (async (input: { clientIdempotencyKey?: string }) => {
      authored.push(input);
      if (lost) {
        lost = false;
        throw { code: "sidecar_unavailable", message: "the reply was lost" };
      }
      return { practiceItemId: "pi1" };
    }) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(await screen.findByText("Make it practice"));
    const sheet = await screen.findByRole("dialog", { name: "make it practice" });
    fireEvent.change(within(sheet).getAllByRole("textbox")[1], { target: { value: "the largest score wins" } });
    await waitFor(() => expect((within(sheet).getByText("save to my queue") as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(within(sheet).getByText("save to my queue"));
    await waitFor(() => expect((within(sheet).getByText("save to my queue") as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(within(sheet).getByText("save to my queue"));
    await waitFor(() => expect(authored).toHaveLength(2));
    expect(authored[0].clientIdempotencyKey).toBeTruthy();
    expect(authored[1].clientIdempotencyKey).toBe(authored[0].clientIdempotencyKey);
  });

  it("the Make it practice sheet takes the focus, and escape lets it go", async () => {
    const { api } = mount({ server: anchoredRunning() });
    api.passageUnionRange = (async () => ({ sections: [{ learningObjects: [{ learningObjectId: "lo1" }] }] })) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(await screen.findByText("Make it practice"));
    const sheet = await screen.findByRole("dialog", { name: "make it practice" });
    expect(sheet.contains(document.activeElement)).toBe(true);
    fireEvent.keyDown(document.body, { key: "Escape" });
    expect(screen.queryByRole("dialog", { name: "make it practice" })).toBeNull();
  });

  it("a submission retried after a lost reply resends the same frozen request: one submission id, one teach-back target", async () => {
    const { api } = mount({ server: anchoredRunning() });
    const sent: unknown[] = [];
    let first = true;
    api.padSubmitBlock = async (input) => {
      sent.push(input);
      if (first) {
        first = false;
        throw { code: "sidecar_unavailable", message: "the reply was lost" };
      }
      return { version: 1, submissionId: input.submissionId, blockId: input.blockId, versionId: input.versionId, as: input.as, practiceItemId: input.target.practiceItemId, attemptId: null, teachBackId: "tb1", duplicate: true, entry: null } as never;
    };
    const row = await openTeachBack(api);
    fireEvent.click(row);
    expect(await screen.findByText(/the reply was lost/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /a teach-back of the idea/ }));
    await waitFor(() => expect(sent).toHaveLength(2));
    const [a, b] = sent as Array<{ submissionId: string; versionId: string; target: { practiceItemId: string } }>;
    expect(b.submissionId).toBe(a.submissionId);
    expect(b.versionId).toBe(a.versionId);
    expect(b.target).toEqual(a.target);
    expect(api.calls.filter(([name]) => name === "requestTeachBack")).toHaveLength(1);
  });

  it("a teach-back that asks a follow-up shows the question and continues the conversation", async () => {
    const { api } = mount({ server: anchoredRunning() });
    api.padSubmitBlock = (async (input: { submissionId: string; blockId: string; versionId: string; as: string; target: { practiceItemId: string } }) => ({
      version: 1, submissionId: input.submissionId, blockId: input.blockId, versionId: input.versionId, as: input.as, practiceItemId: input.target.practiceItemId,
      attemptId: null, teachBackId: "tb1", duplicate: false,
      entry: { done: false, questionMd: "why do the weights stay positive?", questionNumber: 1, remaining: 1, asked: 1, budget: 2 },
    })) as never;
    const turns: unknown[] = [];
    api.submitTeachBackTurn = (async (input: unknown) => {
      turns.push(input);
      return { done: true };
    }) as never;
    fireEvent.click(await openTeachBack(api));
    expect(await screen.findByText("why do the weights stay positive?")).toBeTruthy();
    fireEvent.change(screen.getByLabelText("your answer"), { target: { value: "the exponential is positive" } });
    fireEvent.click(screen.getByRole("button", { name: "answer" }));
    await waitFor(() => expect(turns).toHaveLength(1));
    expect(turns[0]).toMatchObject({ sessionId: "session1", practiceItemId: "tb_item", answerMd: "the exponential is positive" });
    await waitFor(() => expect(screen.queryByRole("dialog", { name: "submit this block" })).toBeNull());
  });

  it("a duplicate reply resumes the conversation the submission reserved (its stored state's open question)", async () => {
    const { api } = mount({ server: anchoredRunning() });
    api.padSubmitBlock = (async (input: { submissionId: string; blockId: string; versionId: string; as: string; target: { practiceItemId: string } }) => ({
      version: 1, submissionId: input.submissionId, blockId: input.blockId, versionId: input.versionId, as: input.as, practiceItemId: input.target.practiceItemId,
      attemptId: null, teachBackId: "tb1", duplicate: true, entry: null,
      teachBack: { status: "ongoing", conversationId: "conv1", state: { practice_item_id: "tb_item", turns: [{ role: "learner", content_md: "mine" }, { role: "ai", content_md: "what if all scores are equal?" }] } },
    })) as never;
    fireEvent.click(await openTeachBack(api));
    expect(await screen.findByText("what if all scores are equal?")).toBeTruthy();
    expect(api.calls.some(([name]) => name === "getSession")).toBe(false);
  });

  it("a duplicate reply from an older sidecar (no conversation in it) resumes from the session's checkpoint", async () => {
    const { api } = mount({ server: anchoredRunning() });
    api.padSubmitBlock = (async (input: { submissionId: string; blockId: string; versionId: string; as: string; target: { practiceItemId: string } }) => ({
      version: 1, submissionId: input.submissionId, blockId: input.blockId, versionId: input.versionId, as: input.as, practiceItemId: input.target.practiceItemId,
      attemptId: null, teachBackId: "tb1", duplicate: true, entry: null,
    })) as never;
    api.getSession = (async () => ({ checkpoint: { currentPracticeItemId: "tb_item", hintsUsed: 0, submissionId: null,
      currentAnswer: JSON.stringify({ mode: "teach_back", state: { practice_item_id: "tb_item", turns: [{ role: "learner", content_md: "mine" }, { role: "ai", content_md: "and for a negative score?" }] } }) } })) as never;
    fireEvent.click(await openTeachBack(api));
    expect(await screen.findByText("and for a negative score?")).toBeTruthy();
  });

  it("a figure Show me asked for, finished while the pad is paused, writes nothing until the pad is back, then lands", async () => {
    const { host, store, rerender } = mount({ server: anchoredRunning() });
    let finish: (figure: { figureId: string; line: string }) => void = () => undefined;
    host.showMe = (() => new Promise((resolve) => { finish = resolve; })) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(await screen.findByText("Show me"));
    const before = store.pads.fx_pad_running.blocks.length;
    rerender("hidden");
    await act(async () => {
      finish({ figureId: "fig9", line: "softmax at two temperatures" });
      await Promise.resolve();
    });
    expect(store.pads.fx_pad_running.blocks.length).toBe(before);
    rerender("active");
    await waitFor(() => expect(store.pads.fx_pad_running.blocks.some((each) => each.kind === "figure" && each.payload.figure_id === "fig9")).toBe(true));
  });

  it("in split view a gutter mark still opens its card", async () => {
    mount({ view: { split: { pads: ["fx_pad_running", "fx_pad_deriving"], ratios: [1, 1] } } });
    await waitFor(() => expect(block("fx_b_r2")).toBeTruthy());
    expect(document.querySelector(".desk-pads .split")).not.toBeNull();
    const mark = within(block("fx_b_r2")).getByRole("button", { name: "Show source details" });
    vi.useFakeTimers();
    fireEvent.mouseEnter(mark);
    act(() => {
      vi.advanceTimersByTime(200);
    });
    expect(document.querySelector('[data-pad-card="source"]')).not.toBeNull();
    fireEvent.mouseLeave(mark);
    act(() => {
      vi.advanceTimersByTime(300);
    });
    fireEvent.click(mark);
    expect(document.querySelector('[data-pad-card="source"]')).not.toBeNull();
  });

  it("a piece of another source is the passage's own words (fetched whole), with its title and page apart; a whole source is not a piece", async () => {
    const { host, store } = mount();
    let insert: ((row: never) => void) | undefined;
    host.openSearch = ((_query: string, callback?: (row: never) => void) => { insert = callback; }) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(screen.getByText("a piece of another source…"));
    expect(insert).toBeDefined();
    // A source row (no passage) inserts nothing and says why.
    await act(async () => {
      insert!({ kind: "result", key: "s", group: "sources", text: "Another book", where: "source", byMeaning: false, ref: { kind: "source", sourceId: "src_other", extractionId: "ext_other" }, target: null, raw: {} } as never);
    });
    expect(store.pads.fx_pad_running.blocks.some((each) => each.kind === "source_piece")).toBe(false);
    expect(toastsOf(host).some((text) => /choose a passage/.test(text))).toBe(true);
    // A passage row inserts the passage's canonical words, never the row's clipped label.
    await act(async () => {
      insert!({ kind: "result", key: "p", group: "passages", text: "Another book p.12 · The whole passage, as the…", where: "passage", byMeaning: false, ref: { kind: "source", sourceId: "src_other", extractionId: "ext_other" }, target: { spanId: "ext_other_s9" }, raw: {} } as never);
      await Promise.resolve();
    });
    const piece = await waitFor(() => {
      const found = store.pads.fx_pad_running.blocks.find((each) => each.kind === "source_piece");
      expect(found).toBeTruthy();
      return found!;
    });
    expect(piece.bodyMd).toBe("The whole passage, as the source has it, unclipped and with $x^2$ intact.");
    expect(piece.payload).toMatchObject({ source_title: "Another book", page: 12, extraction_id: "ext_other", span_id: "ext_other_s9", source_id: "src_other", section_label: "3 Temperature" });
  });

  it("a held-out passage is not copied into a pad, and says so", async () => {
    const { host, store, api } = mount();
    api.passageContent = (async (input: { extractionId: string; fromSpanId: string }) => ({ version: 1, extractionId: input.extractionId, sourceId: "src_other", title: "An exam", withheld: true,
      spans: [{ spanId: input.fromSpanId, text: null, page: 1, t0: null, t1: null, sectionId: null, sectionLabel: null, withheld: true }] })) as never;
    let insert: ((row: never) => void) | undefined;
    host.openSearch = ((_query: string, callback?: (row: never) => void) => { insert = callback; }) as never;
    await waitFor(() => expect(block("fx_b_r1")).toBeTruthy());
    fireEvent.contextMenu(block("fx_b_r1"));
    fireEvent.click(screen.getByText("a piece of another source…"));
    await act(async () => {
      insert!({ kind: "result", key: "p", group: "passages", text: "An exam · question 1", where: "passage", byMeaning: false, ref: { kind: "source", sourceId: "src_other", extractionId: "ext_exam" }, target: { spanId: "ext_exam_s1" }, raw: {} } as never);
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(store.pads.fx_pad_running.blocks.some((each) => each.kind === "source_piece")).toBe(false);
    expect(toastsOf(host).some((text) => /held out/.test(text))).toBe(true);
  });
});

describe("a comparison table read under a check's veil", () => {
  it("the learner's cell is sent alone: the veiled copy of the table is never written back", async () => {
    const server = new FixtureDeskServer();
    server.applyPad({ clientId: "seed", seq: 1, padId: "fx_pad_running", ops: [{
      op: "insert_block", blockId: "ct1", versionId: "ct1_v1", kind: "compare_table", provenance: "learner", positionKey: "z9",
      bodyMd: "VI", payload: {
        columns: [{ col_id: "src_1", kind: "source", extraction_id: "ext_bishop", title: "Bishop" }, { col_id: "you", kind: "learner", title: "you" }],
        rows: [{ row_id: "r1", prompt: "Factorization", prompt_provenance: "learner", cells: {
          src_1: { veiled: true, quote: "", summary: "veiled during cold check", span_id: null }, you: { body_md: "" } } }],
      },
    }] });
    const { flush } = mount({ server, padIds: ["fx_pad_running"] });
    await flush();

    const youBox = await screen.findByLabelText("Your synthesis for Factorization") as HTMLTextAreaElement;
    fireEvent.change(youBox, { target: { value: "Both drop covariance." } });
    fireEvent.blur(youBox);
    await flush();

    const sent = sentOps(server).filter((op) => op.op !== "insert_block" && "blockId" in op && op.blockId === "ct1");
    expect(sent).toEqual([expect.objectContaining({ op: "set_table_cell", blockId: "ct1", rowId: "r1", colId: "you", bodyMd: "Both drop covariance.",
      expectedBodyMd: "" })]);
    expect(JSON.stringify(sent)).not.toContain("veiled during cold check");
  });

  it("a copy left veiled by a lost read is read again before a whole-table write, and the write goes once", async () => {
    const server = new FixtureDeskServer();
    const columns = [{ col_id: "src_1", kind: "source", extraction_id: "ext_bishop", title: "Bishop" }, { col_id: "you", kind: "learner", title: "you" }];
    const stale = [{ block_id: "fx_b_r1", updated_at: "2026-11-23T10:00:00Z" }];
    server.applyPad({ clientId: "seed", seq: 1, padId: "fx_pad_running", ops: [{
      op: "insert_block", blockId: "ct1", versionId: "ct1_v1", kind: "compare_table", provenance: "learner", positionKey: "z9",
      bodyMd: "VI", payload: { columns, stale_upstream: stale, rows: [{ row_id: "r1", prompt: "Factorization", prompt_provenance: "learner", cells: {
        src_1: { veiled: true, quote: "", summary: "veiled during cold check", span_id: null }, you: { body_md: "" } } }] },
    }] });
    const { flush, toasts } = mount({ server, padIds: ["fx_pad_running"] });
    await flush();
    // The check lifts on the server; the read that would have shown it never arrived.
    server.applyPad({ clientId: "seed", seq: 2, padId: "fx_pad_running", ops: [{
      op: "edit_block", blockId: "ct1", expectedHead: "ct1_v1", versionId: "ct1_v2", payload: { columns, stale_upstream: stale, rows: [
        { row_id: "r1", prompt: "Factorization", prompt_provenance: "learner", cells: { src_1: { quote: "Q", summary: "Product form", span_id: "s10" }, you: { body_md: "" } } }] },
    }] });

    fireEvent.click(within(block("ct1")).getByText("↻ changed above"));
    await act(async () => {
      fireEvent.click(within(block("ct1")).getByText("Mark still valid"));
    });
    const writtenNow = () => sentOps(server).filter((op) => op.op === "edit_block" && op.blockId === "ct1" && op.expectedHead !== "ct1_v1");
    await waitFor(async () => {
      await flush();
      expect(writtenNow()).toHaveLength(1);
    });

    const written = writtenNow();
    expect(written).toHaveLength(1);
    expect(written[0]).toMatchObject({ expectedHead: "ct1_v2" });
    expect(JSON.stringify(written)).not.toContain("veiled during cold check");
    expect(toasts.some((text) => /hidden during this check/.test(text))).toBe(false);
  });
});

describe("one table cell written in two windows", () => {
  const seed = (server: FixtureDeskServer, you: string) => server.applyPad({ clientId: "seed", seq: 1, padId: "fx_pad_running", ops: [{
    op: "insert_block", blockId: "ct1", versionId: "ct1_v1", kind: "compare_table", provenance: "learner", positionKey: "z9", bodyMd: "VI",
    payload: { columns: [{ col_id: "src_1", kind: "source", extraction_id: "ext_bishop", title: "Bishop" }, { col_id: "you", kind: "learner", title: "you" }],
      rows: [{ row_id: "r1", prompt: "Factorization", prompt_provenance: "learner", cells: { src_1: { quote: "Q", summary: "S", span_id: "s10" }, you: { body_md: you } } }] },
  }] });
  const storedCell = (server: FixtureDeskServer) => {
    const table = server.pads.fx_pad_running.blocks.find((each) => each.blockId === "ct1");
    return (table?.payload as { rows: { cells: Record<string, { body_md?: string }> }[] }).rows[0].cells.you.body_md;
  };
  const otherWindowWrites = (server: FixtureDeskServer, words: string, base: string) => server.applyPad({ clientId: "other", seq: 1,
    padId: "fx_pad_running", ops: [{ op: "set_table_cell", blockId: "ct1", rowId: "r1", colId: "you", bodyMd: words, expectedBodyMd: base }] });
  const mine = (server: FixtureDeskServer) => server.padBatches.filter((batch) => batch.clientId === "me").flatMap((batch) => batch.ops as PadOpDto[])
    .filter((op) => op.op === "set_table_cell");
  const SENTENCE = "This cell changed in another window. Yours is kept here until you save again.";

  it("a read arriving while typing and a second blur never overwrite the other window: the words stay in the editor", async () => {
    const server = new FixtureDeskServer();
    seed(server, "seen");
    const { flush, store } = mount({ server, padIds: ["fx_pad_running"] });
    await flush();
    const youBox = await screen.findByLabelText("Your synthesis for Factorization") as HTMLTextAreaElement;

    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "B's words" } });
    otherWindowWrites(server, "A's words", "seen");
    // The pad is read again while B types: the editor keeps B's words, and the edit's base stays "seen".
    await act(async () => {
      await store.refreshPad("fx_pad_running");
    });
    expect(youBox.value).toBe("B's words");
    fireEvent.blur(youBox);
    fireEvent.blur(youBox);
    await flush();

    await waitFor(() => expect(screen.getByText(SENTENCE)).toBeTruthy());
    // The copy read meanwhile already holds A's words, so the write names "seen" and is refused before it is sent.
    expect(mine(server)).toEqual([]);
    expect(storedCell(server)).toBe("A's words");
    expect(youBox.value).toBe("B's words");
    expect(screen.getByLabelText("The other window's words").textContent).toBe("A's words");
    // No block of B's words beside the table: they are only in B's editor until B saves again.
    expect(server.pads.fx_pad_running.blocks.filter((each) => each.bodyMd.includes("B's words"))).toEqual([]);
  });

  it("a save after the other window's words were shown names them as its base and lands; nothing typed is lost", async () => {
    const server = new FixtureDeskServer();
    seed(server, "seen");
    const { flush } = mount({ server, padIds: ["fx_pad_running"] });
    await flush();
    const youBox = await screen.findByLabelText("Your synthesis for Factorization") as HTMLTextAreaElement;
    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "B's words" } });
    otherWindowWrites(server, "A's words", "seen");
    fireEvent.blur(youBox);
    await flush();
    await waitFor(() => expect(screen.getByText(SENTENCE)).toBeTruthy());

    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "B's words, and A's point" } });
    fireEvent.blur(youBox);
    await flush();

    await waitFor(() => expect(storedCell(server)).toBe("B's words, and A's point"));
    expect(mine(server).map((op) => (op as { expectedBodyMd?: string }).expectedBodyMd)).toEqual(["seen", "A's words"]);
    await waitFor(() => expect(screen.queryByText(SENTENCE)).toBeNull());
    expect(youBox.value).toBe("B's words, and A's point");
  });

  const youBoxNow = () => screen.findByLabelText("Your synthesis for Factorization") as Promise<HTMLTextAreaElement>;
  const theirsShown = () => screen.getByLabelText("The other window's words").textContent;

  it("the edit's base is the cell as it was focused, even when a read lands before the first keystroke", async () => {
    const server = new FixtureDeskServer();
    seed(server, "seen");
    const { flush, store } = mount({ server, padIds: ["fx_pad_running"] });
    await flush();
    const youBox = await youBoxNow();

    fireEvent.focus(youBox);
    otherWindowWrites(server, "A's words", "seen");
    await act(async () => {
      await store.refreshPad("fx_pad_running");
    });
    fireEvent.change(youBox, { target: { value: "B's words" } });
    fireEvent.blur(youBox);
    await flush();

    // The write names "seen" (what B looked at), so A's words are refused over, not overwritten.
    await waitFor(() => expect(screen.getByText(SENTENCE)).toBeTruthy());
    expect(storedCell(server)).toBe("A's words");
    expect(youBox.value).toBe("B's words");
  });

  it("one save at a time: refocusing, typing and leaving while a save is unanswered commits nothing more", async () => {
    const server = new FixtureDeskServer();
    seed(server, "seen");
    let release: () => void = () => undefined;
    let sent = 0;
    const { flush, store } = mount({ server, padIds: ["fx_pad_running"], transport: {
      applyPad: async (input) => {
        if (input.ops.some((op) => op.op === "set_table_cell")) {
          sent += 1;
          await new Promise<void>((resolve) => {
            release = resolve;
          });
        }
        return server.applyPad(input);
      },
    } });
    await flush();
    const commits = vi.spyOn(store, "commitPad");
    const cellWrites = () => commits.mock.calls.filter(([, ops]) => ops.some((op) => op.op === "set_table_cell"));
    const youBox = await youBoxNow();

    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "first" } });
    fireEvent.blur(youBox);
    await waitFor(() => expect(sent).toBe(1));
    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "second" } });
    fireEvent.blur(youBox);
    await act(async () => {
      await Promise.resolve();
    });

    expect(cellWrites()).toHaveLength(1);
    expect(sent).toBe(1);
    expect(screen.queryByText(SENTENCE)).toBeNull();
    await act(async () => {
      release();
    });
    await flush();
    await waitFor(() => expect(storedCell(server)).toBe("first"));
    expect(mine(server)).toHaveLength(1);
    expect(cellWrites()).toHaveLength(1);
    // The words typed while it was out are a new edit on top of what was stored, kept for the next save.
    expect(youBox.value).toBe("second");
    expect(screen.queryByText(SENTENCE)).toBeNull();
  });

  it("refused words outlive the window: closed and brought back, the words and the notice are there until a save lands", async () => {
    const server = new FixtureDeskServer();
    seed(server, "seen");
    const { flush, reopen } = mount({ server, padIds: ["fx_pad_running"] });
    await flush();
    const youBox = await youBoxNow();
    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "B's words" } });
    otherWindowWrites(server, "A's words", "seen");
    fireEvent.blur(youBox);
    await flush();
    await waitFor(() => expect(screen.getByText(SENTENCE)).toBeTruthy());

    reopen();
    await flush();
    const reopened = await youBoxNow();
    expect(reopened.value).toBe("B's words");
    expect(screen.getByText(SENTENCE)).toBeTruthy();
    expect(theirsShown()).toBe("A's words");
    expect(storedCell(server)).toBe("A's words");

    fireEvent.focus(reopened);
    fireEvent.change(reopened, { target: { value: "B's words, and A's point" } });
    fireEvent.blur(reopened);
    await flush();
    await waitFor(() => expect(storedCell(server)).toBe("B's words, and A's point"));
    await waitFor(() => expect(screen.queryByText(SENTENCE)).toBeNull());

    // Stored: nothing is held any more, and the window shows the cell as stored.
    reopen();
    await flush();
    expect((await youBoxNow()).value).toBe("B's words, and A's point");
    expect(screen.queryByText(SENTENCE)).toBeNull();
  });

  it("a refused save whose read-back fails stays refused: the words are kept, never reported saved, and a later read does not replace them", async () => {
    const server = new FixtureDeskServer();
    seed(server, "seen");
    let reads = true;
    const { flush, store } = mount({ server, padIds: ["fx_pad_running"], transport: {
      state: async () => {
        if (!reads) throw new Error("the sidecar is restarting");
        return server.state();
      },
    } });
    await flush();
    const youBox = await youBoxNow();
    fireEvent.focus(youBox);
    fireEvent.change(youBox, { target: { value: "B's words" } });
    // This client's copy still says "seen", so the write is sent, and the server refuses it.
    otherWindowWrites(server, "A's words", "seen");
    reads = false;
    fireEvent.blur(youBox);
    await flush();

    await waitFor(() => expect(screen.getByText(SENTENCE)).toBeTruthy());
    expect(mine(server)).toHaveLength(1);
    expect(storedCell(server)).toBe("A's words");
    expect(youBox.value).toBe("B's words");
    // The other window's words come from the refusal itself: no read succeeded.
    expect(theirsShown()).toBe("A's words");

    reads = true;
    await act(async () => {
      await store.refreshPad("fx_pad_running");
    });
    expect(youBox.value).toBe("B's words");
    expect(screen.getByText(SENTENCE)).toBeTruthy();
  });
});


describe("a pad tab's date", () => {
  it("UX-151: reads the learner's own day, not the UTC one, in the evening west of UTC", () => {
    // UX journey audit part 4 (retainer-r4 #98): "running · 9 Dec" under "TUE 8 DEC · TODAY".
    const zone = process.env.TZ;
    process.env.TZ = "America/New_York";
    try {
      const evening = "2026-12-09T03:30:00Z"; // 22:30 on 8 December in New York
      const state = (kind: string) => ({ pad: { padId: "p", kind, title: "t", updatedAt: evening } }) as unknown as Parameters<typeof tabMeta>[0];
      expect(tabMeta(state("running"), "2026-12-08")).toBe("running · today");
      expect(tabMeta(state("named"), "2026-12-08")).toBe("today");
      expect(tabMeta(state("running"), "2026-12-10")).toBe("running · 8 Dec");
    } finally {
      if (zone === undefined) delete process.env.TZ;
      else process.env.TZ = zone;
    }
  });
});
