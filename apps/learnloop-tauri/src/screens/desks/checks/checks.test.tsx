// Inline cold checks on the desks (spec §12.6 as the owner's decisions corrected it; RD7's frontend half): the pure
// rules (where a veil lands, what is sent as visible, the words), the store (one administration at a time, the server's
// refusals in plain words, protect_more only for a change, exposure at once, a submission minted once, not now,
// restart), the veils in the page (marked again after a re-render, "show it anyway" with its cost, lifted after), and
// the cards (no cues before a check opens; the reason in plain words after).
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useState } from "react";
import type { CheckCardDto, CheckVeilRefDto } from "../../../api/dto";
import { CheckDesk, type CheckTransport } from "./controller";
import { CheckCardInline, CheckCardOverlay, DeskCheckMarker, markerWords } from "./CheckCard";
import { CLOSED_LABEL, PRIMED_BY_NOTE_WORDS, REASON_WORDS, SHOW_ANYWAY_COST, SHOW_NOTE_COST, VEIL_LABEL, labelOf, answeredHead, groupsLine, lookedLine, refKey, veilIsNote, veilTargets, visibleNow } from "./model";
import { VeilLayer, dialogPlace } from "./VeilLayer";
import { Holder, type HoldInput } from "./hold";

vi.mock("../../../api/client", () => ({ api: {} }));
vi.mock("../../../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));
afterEach(cleanup);

const flush = () => act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)); });

const PAD: CheckVeilRefDto = { group: "pads", kind: "window", window_id: "w_pad", pad_block_ids: ["b1"] };
const SPAN: CheckVeilRefDto = { group: "source passages", kind: "span", window_id: "w_book", extraction_id: "ext_book", span_id: "s2" };
const COMPANION: CheckVeilRefDto = { group: "the companion", kind: "companion", exchange_ids: [] };

function card(over: Partial<CheckCardDto> = {}): CheckCardDto {
  return {
    administrationToken: "cad_1", commitmentId: "cm_1", itemRef: "pi_1", contractHash: "h", cold: true, state: "open",
    protection: { veilSetId: "cvs_1", method: "structural+notes_by_default", veiled: [PAD, SPAN], opened: [], groups: ["pads", "source passages"] },
    prompt: { prompt: "What is $\\partial L/\\partial h_k$?" }, host: { extractionId: "ext_book", sectionId: "sec_1", spanId: "s1" }, ...over,
  };
}

function fake(over: Partial<CheckTransport> = {}) {
  const calls: Record<string, unknown[]> = {};
  const log = <T,>(name: string, answer: (input: never) => T) => vi.fn(async (input?: unknown) => { (calls[name] ??= []).push(input); return answer(input as never); });
  const transport: CheckTransport = {
    dueFor: log("dueFor", () => ({ version: 1, checks: [{ handle: "chk_1" }] })),
    begin: log("begin", () => card()),
    protectMore: log("protectMore", () => ({ veilAdditions: [COMPANION] })),
    expose: log("expose", () => ({ protectionStatus: { exposure: [], coldNow: false } })),
    submit: log("submit", () => ({ administrationToken: "cad_1", attemptId: "at_1", cold: true, reason: "on_your_own" as const, feedbackMd: "Right." })),
    abandon: log("abandon", () => ({})),
    openInline: log("openInline", () => ({ administration: null })),
    ...over,
  };
  let n = 0;
  const desk = new CheckDesk(transport, (prefix) => `${prefix}_${++n}`);
  return { desk, transport, calls };
}

describe("the pure rules", () => {
  it("land each veil where the server named it, keep the window's head, and say the groups once", () => {
    const stage = document.createElement("div");
    stage.innerHTML = `<div data-desk-window="w_pad"><div class="head">pads</div><div data-desk-pane-body="" id="pad_body"></div></div>
      <div data-desk-window="w_book"><p data-span-id="s1" id="s1"></p><p data-span-id="s2" id="s2"></p><div data-figure="f1" id="f1"></div>
        <div data-annotation-id="ann_1" id="note"></div></div>
      <div data-span-id="s2" id="elsewhere"></div><div data-desk-card="w_pad" id="card"></div>
      <div data-companion-dock=""><div data-companion-body="" id="companion"></div></div>`;
    const ids = (ref: CheckVeilRefDto) => veilTargets(stage, ref).map((element) => element.id);
    expect(ids(PAD)).toEqual(["pad_body"]);
    expect(ids(SPAN)).toEqual(["s2"]);
    expect(ids({ group: "notes", kind: "note", window_id: "w_book", note_id: "ann_1" })).toEqual(["note"]);
    expect(ids({ group: "figures", kind: "figure", window_id: "w_book", figure_id: "f1" })).toEqual(["f1"]);
    expect(ids(COMPANION)).toEqual(["companion"]);
    expect(ids({ group: "previews", kind: "preview", window_id: "w_pad" })).toEqual(["card"]);
    expect(groupsLine([PAD, SPAN, { ...SPAN, span_id: "s3" }])).toBe("pads · source passages (2)");
    expect(refKey({ ...SPAN, group: "other" })).toBe(refKey(SPAN));
  });

  it("say the reply's reason in plain words and what opening a veil turned out to cost", () => {
    expect(Object.keys(REASON_WORDS).sort()).toEqual(["already_answered", "on_your_own", "practice", "primed", "seen_before", "with_help"]);
    expect(answeredHead(true)).toBe("› your answer · just now · on your own");
    expect(answeredHead(false)).toBe("› your answer · just now · counts as practice");
    expect(lookedLine([], null)).toBeNull();
    expect(lookedLine(["pads"], false)).toBe("you looked at pads first · this answer counts as practice");
    expect(lookedLine(["pads"], true)).toContain("it said nothing of the answer");
    // The cost before opening says it may, not that it always does (the owner's overlap rule).
    expect(SHOW_ANYWAY_COST).toContain("If it shows what the answer says") ;
    expect(SHOW_ANYWAY_COST).toContain("If it doesn't, nothing changes");
  });

  it("send what is on screen: a source window's passages, notes and figures; another window's blocks; the rest by kind", () => {
    const root = document.createElement("div");
    root.innerHTML = `
      <div data-desk-window="w_book"><p data-span-id="s1">one</p><p data-span-id="s2">two</p>
        <span data-annotation-id="ann_1" data-annotation-kind="note">n</span><span data-annotation-id="hl_1" data-annotation-kind="highlight">h</span>
        <div data-figures-under="s2"><figure data-figure="f1"></figure></div></div>
      <div data-desk-window="w_pad"><div data-block="b1"></div><div data-block="b2"></div></div>`;
    const visible = visibleNow(root, [
      { windowId: "w_book", kind: "source", content: { kind: "source", extractionId: "ext_book" } },
      { windowId: "w_pad", kind: "pad_stack", content: null },
      { windowId: "w_far", kind: "lesson", content: { kind: "lesson" } },
    ], { companionOpen: true, companionExchangeIds: ["qe_1"], previewWindowIds: [] });
    expect(visible.windows).toEqual([
      { windowId: "w_book", kind: "source", extractionId: "ext_book", spanIds: ["s1", "s2"], noteIds: ["ann_1"], figures: [{ figureId: "f1", spanId: "s2" }] },
      { windowId: "w_pad", kind: "pad_stack", padBlockIds: ["b1", "b2"] },
      { windowId: "w_far", kind: "lesson" },
    ]);
    expect(visible.companionOpen).toBe(true);
  });

  it("a passage that carries a note's id as its anchor is not the note: its veil and its inventory name the note's own surface", () => {
    const root = document.createElement("div");
    root.innerHTML = `<div data-desk-window="w_book"><div data-span-id="s1" data-annotation-id="ann_1" data-annotation-kind="note">the book's words</div></div>`;
    const visible = visibleNow(root, [{ windowId: "w_book", kind: "source", content: { kind: "source", extractionId: "ext_book" } }],
      { companionOpen: false, companionExchangeIds: [], previewWindowIds: [] });
    expect(visible.windows[0].noteIds).toEqual([]);
    expect(veilTargets(root, { group: "notes", kind: "note", window_id: "w_book", note_id: "ann_1" })).toEqual([]);
  });
});

describe("where a veil lands", () => {
  it("is matched by the id's value in code: an id holding quotes, brackets, backslashes or newlines names exactly its own element", () => {
    const odd = ['n"] , [data-desk-window', "n\\x", "line\nbreak", "tab\there", "nul\u0000"];
    const stage = document.createElement("div");
    for (const windowId of ["w", 'w"]']) {
      const host = document.createElement("div");
      host.setAttribute("data-desk-window", windowId);
      host.innerHTML = '<div data-annotation-id="other">x</div>';
      for (const id of odd) {
        const note = document.createElement("div");
        note.setAttribute("data-annotation-id", id);
        host.appendChild(note);
      }
      stage.appendChild(host);
    }
    for (const windowId of ["w", 'w"]']) {
      for (const id of odd) {
        const found = veilTargets(stage, { group: "notes", kind: "note", window_id: windowId, note_id: id });
        expect(found.map((element) => [element.parentElement?.getAttribute("data-desk-window"), element.getAttribute("data-annotation-id")])).toEqual([[windowId, id]]);
      }
    }
  });
});

describe("the store", () => {
  it("opens one administration with what is visible, refuses a second in plain words, and says the server's refusals", async () => {
    const { desk, calls } = fake();
    desk.readDue();
    await flush();
    expect(calls.dueFor).toEqual([undefined]);
    expect(desk.dueChecks()).toEqual([{ handle: "chk_1" }]);
    const visible = { windows: [{ windowId: "w_pad", kind: "pad_stack" }] };
    expect(await desk.begin("chk_1", "s_1", visible)).toBe(true);
    expect(calls.begin).toEqual([{ requestId: "creq_1", handle: "chk_1", sessionId: "s_1", visible }]);
    expect(desk.holding()).toBe(true);
    expect(desk.open()?.host).toEqual({ extractionId: "ext_book", sectionId: "sec_1", spanId: "s1" });
    expect(desk.heldReason()).toBe("after your check · it is open on this desk");
    expect(await desk.begin("chk_2", "s_1", visible)).toBe(false);
    expect(desk.notice).toBe("another check is open · answer it or say not now first");
    expect(calls.begin).toHaveLength(1);
    const refused = fake({ begin: vi.fn(async () => { throw { code: "being_answered_in_today", message: "x" }; }) });
    expect(await refused.desk.begin("chk_1", "s_1", visible)).toBe(false);
    expect(refused.desk.notice).toBe("this check is being answered in Today");
    // With no practice session yet, the server picks one (none is named).
    const fresh = fake();
    expect(await fresh.desk.begin("chk_1", null, visible)).toBe(true);
    expect(fresh.calls.begin).toEqual([{ requestId: "creq_1", handle: "chk_1", visible }]);
  });

  it("asks protect_more only when the view changed, adds the new veils, and records an opened veil at once", async () => {
    const { desk, calls } = fake();
    const visible = { windows: [] };
    await desk.begin("chk_1", "s_1", visible);
    await desk.protectMore(visible);
    expect(calls.protectMore).toBeUndefined();
    await desk.protectMore({ windows: [], companionOpen: true });
    expect(calls.protectMore).toHaveLength(1);
    expect(desk.veils().map((ref) => ref.kind)).toEqual(["window", "span", "companion"]);
    await desk.expose(PAD);
    expect(calls.expose).toEqual([{ administrationToken: "cad_1", ref: PAD, kind: "opened_veil", exposureId: "cexp_3" }]);
    expect(desk.veils().map((ref) => ref.kind)).toEqual(["span", "companion"]);
    expect(desk.open()?.looked).toEqual(["pads"]);
    expect(desk.open()?.coldNow).toBe(false);
  });

  it("submits once per administration (a retry is the same submission), keeps the answer on a failure, and lifts the veils after", async () => {
    let fail = true;
    const { desk, calls } = fake({ submit: vi.fn(async (input) => {
      if (fail) throw { message: "offline" };
      return { administrationToken: input.administrationToken, attemptId: "at_1", cold: false, reason: "primed" as const };
    }) });
    await desk.begin("chk_1", "s_1", { windows: [] });
    desk.setAnswer("p_k - [k = y]");
    await desk.submit();
    expect(desk.open()?.phase).toBe("open");
    expect(desk.open()?.error).toContain("it is kept here");
    expect(desk.open()?.answer).toBe("p_k - [k = y]");
    fail = false;
    await desk.submit();
    expect(desk.open()?.phase).toBe("answered");
    expect(desk.reason()).toBe("primed");
    expect(desk.veils()).toEqual([]);
    expect(desk.holding()).toBe(false);
    void calls;
    desk.close();
    expect(desk.open()).toBeNull();
  });

  it("not now closes with no attempt; a restart reopens the open card; later folds a marker for the session", async () => {
    const { desk, transport } = fake({ openInline: vi.fn(async () => ({ administration: card({ administrationToken: "cad_9" }) })) });
    desk.restart();
    desk.restart();
    await flush();
    expect(transport.openInline).toHaveBeenCalledTimes(1);
    expect(desk.open()?.card.administrationToken).toBe("cad_9");
    await desk.abandon();
    expect(transport.abandon).toHaveBeenCalledWith({ administrationToken: "cad_9" });
    expect(desk.open()).toBeNull();
    desk.defer();
    expect(desk.deferred()).toBe(true);
  });

  it("moves the read epoch at the begin, at a restart that finds the check open, at each opening and at the close", async () => {
    const { desk } = fake();
    const visible = { windows: [] };
    const start = desk.readEpoch();
    // A refused begin reads nothing again (nothing was veiled).
    const refused = fake({ begin: vi.fn(async () => { throw { code: "not_due", message: "x" }; }) });
    await refused.desk.begin("chk_1", null, visible);
    expect(refused.desk.readEpoch()).toBe(0);
    expect(await desk.begin("chk_1", null, visible)).toBe(true);
    const begun = desk.readEpoch();
    expect(begun).toBe(start + 1);
    await desk.expose(SPAN);
    expect(desk.readEpoch()).toBe(begun + 1);
    await desk.abandon();
    expect(desk.readEpoch()).toBe(begun + 2);
    const restarted = fake({ openInline: vi.fn(async () => ({ administration: card({ administrationToken: "cad_9" }) })) });
    restarted.desk.restart();
    await flush();
    expect(restarted.desk.readEpoch()).toBe(1);
    // A restart with no check open reads nothing again.
    const quiet = fake();
    quiet.desk.restart();
    await flush();
    expect(quiet.desk.readEpoch()).toBe(0);
  });
});

const WINDOWS: HoldInput["windows"] = new Map([["w_pad", { kind: "pad_stack", extractionId: null }], ["w_book", { kind: "source", extractionId: "ext_book" }]]);

function holdInput(named: CheckVeilRefDto[], judged: string[] = ["s1", "s2"], over: Partial<HoldInput> = {}): HoldInput {
  return { named, opened: [], openedRegions: new Map(), windows: WINDOWS, passageJudged: (_w, _e, spanId) => judged.includes(spanId), ...over };
}

describe("the veils in the page", () => {
  function page() {
    const root = document.createElement("div");
    root.innerHTML = `<div data-desk-window="w_pad"><div class="desk-pane-head" data-check-safe="">pad</div><div data-desk-pane-body="" class="desk-pane-body">p_k − 1</div></div>
      <div data-desk-window="w_book"><div class="desk-pane-head" data-check-safe="">book</div><div data-desk-pane-body="">
        <div data-span-id="s1"><div data-passage-text="">plain</div></div><div data-span-id="s2" class="p"><div data-passage-text="">the answer</div></div></div></div>`;
    document.body.appendChild(root);
    return root;
  }

  it("mark exactly what is named (not the head, not a judged passage it does not name), and lift what is no longer veiled", () => {
    const root = page();
    const holder = new Holder();
    const result = holder.apply(root, holdInput([PAD, SPAN]));
    expect(result.named.map((each) => each.ref.kind)).toEqual(["window", "span"]);
    const body = root.querySelector("[data-desk-pane-body]")!;
    expect(body.className).toContain("veiled");
    expect(body.getAttribute("data-veil")).toBe(VEIL_LABEL);
    expect(root.querySelector(".desk-pane-head")!.className).not.toContain("veiled");
    expect(root.querySelector('[data-span-id="s1"]')!.className).toBe("");
    // Opened through show it anyway: the pad's body shows (it is not held by default either).
    holder.apply(root, holdInput([SPAN], ["s1", "s2"], { opened: [{ ref: PAD, print: "" }] }));
    expect(body.className).not.toContain("veiled");
    expect(body.className).not.toContain("ck-held");
    expect(body.className).toContain("unveil");
    holder.releaseAll();
    root.remove();
  });

  it("marks again an element a re-render rewrote, and opens a veil only after saying what it can cost", async () => {
    const { desk, transport } = fake();
    await desk.begin("chk_1", "s_1", { windows: [{ windowId: "w_book", kind: "source", extractionId: "ext_book", spanIds: ["s2"] }] });
    function Page() {
      const [n, setN] = useState(0);
      return (
        <div>
          <div data-desk-window="w_book"><div data-check-safe="">book</div><div data-span-id="s2" className={`p n${n}`}><div data-passage-text="">the answer</div></div></div>
          <button type="button" data-check-safe="" onClick={() => setN((value) => value + 1)}>rerender</button>
          <VeilLayer desk={desk} root={document.body} windows={WINDOWS} />
        </div>
      );
    }
    render(<Page />);
    await flush();
    const span = document.querySelector('[data-span-id="s2"]')!;
    expect(span.className).toContain("veiled");
    fireEvent.click(screen.getByText("rerender"));
    await flush();
    expect(span.className).toContain("n1");
    expect(span.className).toContain("veiled");
    const pills = screen.getAllByText(VEIL_LABEL);
    fireEvent.click(pills[0]);
    expect(screen.getByRole("dialog", { name: "show it anyway?" }).textContent).toContain(SHOW_ANYWAY_COST);
    expect(transport.expose).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText("keep it hidden"));
    expect(transport.expose).not.toHaveBeenCalled();
    fireEvent.click(screen.getAllByText(VEIL_LABEL)[0]);
    fireEvent.click(screen.getByText("show it"));
    await flush();
    expect(transport.expose).toHaveBeenCalledWith({ administrationToken: "cad_1", ref: SPAN, kind: "opened_veil", exposureId: expect.stringMatching(/^cexp_/) });
    expect(span.className).not.toContain("veiled");
  });
});

describe("an opening covers only what it showed", () => {
  it("the companion opened on its tutor tab is held again when it shows its history", () => {
    const root = document.createElement("div");
    root.innerHTML = `<div data-companion-dock="br" data-check-region="the companion"><div data-check-safe="">tabs</div>
      <div data-companion-body="" data-check-content="tutor:r1">an exchange</div></div>`;
    document.body.appendChild(root);
    const holder = new Holder();
    const opened = [{ ref: COMPANION, print: "tutor:r1" }];
    let result = holder.apply(root, holdInput([], [], { opened }));
    expect(result.changed).toEqual([]);
    expect(root.querySelector("[data-companion-body]")!.closest("[inert]")).toBeNull();
    root.querySelector("[data-companion-body]")!.setAttribute("data-check-content", "history:q1");
    result = holder.apply(root, holdInput([], [], { opened }));
    expect(result.changed).toEqual([refKey(COMPANION)]);
    expect(root.querySelector("[data-companion-body]")!.closest("[inert]")).toBeTruthy();
    holder.releaseAll();
    root.remove();
  });
});

describe("the layer's dialogs stay inside the viewport", () => {
  it("below its pill when it fits, above it when not, never past an edge, at any size", () => {
    const size = { width: 300, height: 150 };
    expect(dialogPlace({ left: 800, top: 100 }, size, { width: 1600, height: 960 })).toEqual({ left: 800, top: 118 });
    // Near the bottom: above its pill.
    expect(dialogPlace({ left: 800, top: 900 }, size, { width: 1600, height: 960 })).toEqual({ left: 800, top: 732 });
    // Near the right edge: its centre moves in so all of it shows.
    expect(dialogPlace({ left: 1590, top: 100 }, size, { width: 1600, height: 960 }).left).toBe(1600 - 8 - 150);
    // A viewport too short for either side: against the bottom edge, its top still inside.
    const tiny = dialogPlace({ left: 100, top: 120 }, size, { width: 400, height: 260 });
    expect(tiny.top).toBeGreaterThanOrEqual(8);
    expect(tiny.top + size.height).toBeLessThanOrEqual(260 - 8);
    expect(tiny.left - size.width / 2).toBeGreaterThanOrEqual(8);
  });
});

describe("the cards", () => {
  it("the desk's marker names and places nothing: no question, topic, reading, id or handle; check now and later", async () => {
    const { desk } = fake({ dueFor: vi.fn(async () => ({ version: 1, checks: [{ handle: "chk_secret_handle" }] })) });
    desk.readDue();
    await flush();
    const onCheckNow = vi.fn();
    const { container } = render(<DeskCheckMarker desk={desk} onCheckNow={onCheckNow} />);
    const marker = container.querySelector("[data-check-marker]")!;
    expect(marker.textContent).toContain("◇ a cold check is due on this desk · on your own");
    expect(marker.getAttribute("data-check-marker")).toBe("");
    // Nothing in the marker's text, title, label or data attributes carries the handle or anything of the check.
    const said = [container.innerHTML];
    for (const word of ["chk_secret_handle", "cm_1", "lo_1", "ext_book", "s1", "∂"]) expect(said.join(" ")).not.toContain(word);
    fireEvent.click(screen.getByText("check now"));
    expect(onCheckNow).toHaveBeenCalledWith();
    fireEvent.click(screen.getByText("later"));
    expect(document.querySelector("[data-check-folded]")).toBeTruthy();
    expect(markerWords(2)).toBe("2 cold checks are due on this desk");
  });

  it("a lost begin reply holds the desks until the restart read says, and a retry sends the same request", async () => {
    let reachable = false;
    const { desk, calls } = fake({
      begin: vi.fn(async (input: { requestId: string }) => {
        (calls.beginSent ??= []).push(input.requestId);
        throw new Error("the connection dropped");
      }),
      openInline: vi.fn(async () => {
        if (!reachable) throw new Error("still unreachable");
        return { administration: card({ administrationToken: "cad_lost" }) };
      }),
    });
    const begun = desk.begin("chk_1", "s_1", { windows: [] });
    expect(desk.holding()).toBe(true);
    expect(desk.openingNow()).toBe(true);
    expect(await desk.begin("chk_1", "s_1", { windows: [] })).toBe(false);
    expect(await begun).toBe(false);
    // Unknown whether the server opened it: everything stays held.
    expect(desk.holding()).toBe(true);
    expect(desk.openingNow()).toBe(false);
    await desk.begin("chk_1", "s_1", { windows: [] });
    expect(calls.beginSent).toEqual(["creq_1", "creq_1"]);
    reachable = true;
    await desk.begin("chk_1", "s_1", { windows: [] });
    expect(desk.open()?.card.administrationToken).toBe("cad_lost");
    expect(calls.beginSent).toEqual(["creq_1", "creq_1", "creq_1"]);
  });

  it("reads the due checks again when the next one falls due", async () => {
    vi.useFakeTimers();
    try {
      const at = new Date(Date.now() + 60_000).toISOString();
      let reads = 0;
      const { desk } = fake({ dueFor: vi.fn(async () => ({ version: 1, checks: reads++ === 0 ? [] : [{ handle: "chk_new" }], nextDue: reads === 1 ? at : null })) });
      desk.readDue();
      await vi.advanceTimersByTimeAsync(0);
      expect(desk.dueChecks()).toEqual([]);
      await vi.advanceTimersByTimeAsync(62_000);
      expect(desk.dueChecks()).toEqual([{ handle: "chk_new" }]);
    } finally {
      vi.useRealTimers();
    }
  });

  it("a dead handle (the sidecar restarted) is read again once and the check now due is opened", async () => {
    let reads = 0;
    const { desk, calls } = fake({
      dueFor: vi.fn(async () => ({ version: 1, checks: [{ handle: reads++ === 0 ? "chk_old" : "chk_new" }] })),
      begin: vi.fn(async (input: { handle: string }) => {
        if (input.handle === "chk_old") throw { code: "check_unknown", message: "This check changed since the desk last looked." };
        return card();
      }),
    });
    desk.readDue();
    await flush();
    expect(await desk.begin(null, "s_1", { windows: [] })).toBe(true);
    expect(desk.open()?.card.administrationToken).toBe("cad_1");
    expect(calls.begin).toBeUndefined();
    const gone = fake({ dueFor: vi.fn(async () => ({ version: 1, checks: [] })),
      begin: vi.fn(async () => { throw { code: "check_unknown", message: "x" }; }) });
    expect(await gone.desk.begin("chk_dead", "s_1", { windows: [] })).toBe(false);
    expect(gone.desk.notice).toBe("no cold check is due now");
  });

  it("the open card takes the answer, sends it with ↵, and says the reason in plain words after", async () => {
    const { desk, transport } = fake({ submit: vi.fn(async () => ({ administrationToken: "cad_1", attemptId: "at_1", cold: false, reason: "already_answered" as const })) });
    await desk.begin("chk_1", "s_1", { windows: [] });
    render(<CheckCardInline desk={desk} />);
    expect(document.querySelector('[data-check-card="inline"]')!.textContent).toContain("veiled while you answer · pads · source passages");
    const box = screen.getByLabelText("your answer");
    fireEvent.change(box, { target: { value: "p_k" } });
    fireEvent.keyDown(box, { key: "Enter" });
    await flush();
    expect(transport.submit).toHaveBeenCalledWith({ administrationToken: "cad_1", submissionId: "csub_2", answerMd: "p_k", veilsRevision: 0 });
    const answered = document.querySelector('[data-check-phase="answered"]')!;
    expect(answered.textContent).toContain("› your answer · just now · counts as practice");
    expect(document.querySelector('[data-check-reason="already_answered"]')!.textContent).toBe(REASON_WORDS.already_answered);
    expect(answered.textContent).toContain("2 things were veiled while you answered");
  });

  it("the card centred near the top has not now, and closes the administration with it", async () => {
    const { desk, transport } = fake();
    await desk.begin("chk_1", "s_1", { windows: [] });
    render(<CheckCardOverlay desk={desk} />);
    expect(screen.getByRole("dialog", { name: "a cold check" })).toBeTruthy();
    fireEvent.click(screen.getByText("not now"));
    await flush();
    expect(transport.abandon).toHaveBeenCalled();
    expect(document.querySelector('[data-check-card="overlay"]')).toBeNull();
  });
});

describe("what comes into view during a check", () => {
  it("a passage that comes into view is held until a reply covers the request that listed it; another reading in its place is judged again", async () => {
    let answer!: (value: { veilAdditions: CheckVeilRefDto[]; standing: CheckVeilRefDto[]; revision: number }) => void;
    const { desk } = fake({ protectMore: vi.fn(() => new Promise<{ veilAdditions: CheckVeilRefDto[]; standing: CheckVeilRefDto[]; revision: number }>((resolve) => { answer = resolve; })) });
    await desk.begin("chk_1", "s_1", { windows: [{ windowId: "w_book", kind: "source", extractionId: "ext_book", spanIds: ["s1"] }] });
    expect(desk.passageJudged("w_book", "ext_book", "s1")).toBe(true);
    const asked = desk.protectMore({ windows: [{ windowId: "w_book", kind: "source", extractionId: "ext_book", spanIds: ["s1", "s3"] }] });
    expect(desk.judging()).toBe(true);
    expect(desk.passageJudged("w_book", "ext_book", "s3")).toBe(false);
    answer({ veilAdditions: [], standing: [PAD, SPAN], revision: 2 });
    await asked;
    expect(desk.passageJudged("w_book", "ext_book", "s3")).toBe(true);
    expect(desk.judging()).toBe(false);
    expect(desk.passageJudged("w_book", "ext_other", "s1")).toBe(false);
  });

  it("after a restart the card sits at the host passage its own card names (no due read names one)", async () => {
    const { desk } = fake({ openInline: vi.fn(async () => ({ administration: card() })) });
    desk.restart();
    await flush();
    expect(desk.open()?.host).toEqual({ extractionId: "ext_book", sectionId: "sec_1", spanId: "s1" });
  });
});

describe("opening one of your notes", () => {
  const NOTE: CheckVeilRefDto = { group: "notes", kind: "note", window_id: "w_book", note_id: "ann_1" };

  it("says before it opens that a note always makes the answer practice (its words are never read)", async () => {
    const { desk } = fake({ begin: vi.fn(async () => card({ protection: { veilSetId: "v", method: "m", veiled: [NOTE, SPAN], opened: [], groups: ["notes"] } })) });
    await desk.begin("chk_1", "s_1", { windows: [] });
    document.body.innerHTML = `<div data-desk-window="w_book"><div data-check-safe="">book</div><span data-annotation-id="ann_1">n</span><p data-span-id="s2">the answer</p></div>`;
    render(<VeilLayer desk={desk} root={document.body} windows={WINDOWS} />);
    await flush();
    // A note is closed while the answer can be cold, a book's passage hidden: each pill says which.
    const notePill = screen.getAllByText(CLOSED_LABEL).find((pill) => pill.getAttribute("data-veil-ref") === refKey(NOTE));
    fireEvent.click(notePill as HTMLElement);
    expect(screen.getByRole("dialog", { name: "show it anyway?" }).textContent).toContain(SHOW_NOTE_COST);
    fireEvent.click(screen.getByText("keep it hidden"));
    fireEvent.click(screen.getByText(VEIL_LABEL));
    expect(screen.getByRole("dialog", { name: "show it anyway?" }).textContent).toContain(SHOW_ANYWAY_COST);
    expect(veilIsNote(NOTE)).toBe(true);
    expect(veilIsNote({ group: "pads", kind: "window", window_id: "w_pad" })).toBe(false);
    expect(veilIsNote({ group: "search results", kind: "search_row", row_kind: "note", ref_id: "n1" })).toBe(true);
  });

  it("the answered card says why in plain words when a note was opened", async () => {
    const { desk } = fake({ submit: vi.fn(async () => ({ administrationToken: "cad_1", attemptId: "at_1", cold: false, reason: "primed" as const, primedBy: "unmeasured_note" })) });
    await desk.begin("chk_1", "s_1", { windows: [] });
    render(<CheckCardInline desk={desk} />);
    fireEvent.change(screen.getByLabelText("your answer"), { target: { value: "p_k" } });
    fireEvent.keyDown(screen.getByLabelText("your answer"), { key: "Enter" });
    await flush();
    const line = document.querySelector('[data-check-reason="primed"]')!;
    expect(line.getAttribute("data-check-primed-by")).toBe("unmeasured_note");
    expect(line.textContent).toBe(PRIMED_BY_NOTE_WORDS);
  });
});

describe("the server's placeholders", () => {
  it("names a book's passage hidden and every other surface closed, and says practice only where it is sure", () => {
    expect(labelOf({ group: "source passages", kind: "span", window_id: "w", extraction_id: "e", span_id: "s" })).toBe(VEIL_LABEL);
    expect(labelOf({ group: "figures", kind: "figure", window_id: "w", figure_id: "f" })).toBe(VEIL_LABEL);
    expect(labelOf({ group: "search results", kind: "search_row", row_kind: "span", span_id: "s" })).toBe(VEIL_LABEL);
    for (const ref of [{ group: "pads", kind: "window", window_id: "w_pad" }, { group: "notes", kind: "note", note_id: "n" },
      { group: "the companion", kind: "companion" }, null] as Array<CheckVeilRefDto | null>) expect(labelOf(ref)).toBe(CLOSED_LABEL);
    // A measured surface may cost nothing: its pill never says the answer then counts as practice.
    expect(VEIL_LABEL).not.toContain("practice");
    expect(CLOSED_LABEL).not.toContain("practice");
  });

  it("reads the windows again after an opening the server recorded and after the check closes, not after a refusal", async () => {
    const { desk, transport } = fake({});
    await desk.begin("chk_1", "s_1", { windows: [] });
    const before = desk.readEpoch();
    expect(await desk.expose(SPAN)).toBe(true);
    expect(desk.readEpoch()).toBe(before + 1);
    transport.expose = vi.fn(async () => { throw Object.assign(new Error("no"), { code: "submission_in_flight" }); });
    expect(await desk.expose(PAD)).toBe(false);
    expect(desk.readEpoch()).toBe(before + 1);
    await desk.abandon();
    expect(desk.readEpoch()).toBe(before + 2);
  });
});
