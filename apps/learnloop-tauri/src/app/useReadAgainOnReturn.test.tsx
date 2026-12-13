// Reading a lesson-dependent label again on a return: one coalesced refresh behind any closed lesson screen's last
// intervals (taken from a real React unmount, as the lesson screen's own cleanup stops its tracker), an unknown state
// from a return until a read succeeds, and answers dropped when the screen state they were asked for has gone.
import { act, cleanup, render } from "@testing-library/react";
import { useEffect, useState } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { createLessonActivity } from "../screens/lessonActivity";
import { useReadAgainOnReturn } from "./useReadAgainOnReturn";

afterEach(() => cleanup());

const settle = async () => { await act(async () => { for (let i = 0; i < 5; i += 1) await Promise.resolve(); }); };

/** A read whose answers the test gives by hand. */
function handRead() {
  const calls: { resolve: (value: string) => void; reject: (error: Error) => void }[] = [];
  const read = vi.fn(() => new Promise<string>((resolve, reject) => { calls.push({ resolve, reject }); }));
  return { read, calls };
}

function Probe({ read, lessonOpen = false, onMount = false, generation, shown }: {
  read: (() => Promise<string>) | null; lessonOpen?: boolean; onMount?: boolean; generation?: unknown;
  shown: { value: string | null; unknown: boolean };
}) {
  const [value, setValue] = useState<string | null>(null);
  const { unknown } = useReadAgainOnReturn(read, setValue, { lessonOpen, onMount, generation });
  shown.value = value;
  shown.unknown = unknown;
  return null;
}

/** The lesson screen's activity, as LessonView keeps it: a tracker made on mount and stopped in its effect cleanup. */
function LessonScreenStandIn({ send }: { send: (batch: unknown) => Promise<unknown> }) {
  useEffect(() => {
    let clock = Date.parse("2026-12-13T10:00:00.000Z");
    const tracker = createLessonActivity({ lessonId: "les1", send, now: () => (clock += 10_000), screenSession: "s1",
                                           held: [] });
    tracker.flush();
    return () => tracker.stop();
  }, [send]);
  return null;
}

function Screen({ read, open, send, shown }: {
  read: () => Promise<string>; open: boolean; send: (batch: unknown) => Promise<unknown>;
  shown: { value: string | null; unknown: boolean };
}) {
  return (
    <>
      <Probe read={read} lessonOpen={open} shown={shown} />
      {open ? <LessonScreenStandIn send={send} /> : null}
    </>
  );
}

it("closing the lesson waits for its last intervals, which its own unmount sends, before reading", async () => {
  const { read, calls } = handRead();
  const answers: (() => void)[] = [];
  const send = vi.fn(() => new Promise<void>((resolve) => { answers.push(resolve); }));
  const shown = { value: null as string | null, unknown: false };
  const view = render(<Screen read={read} open send={send} shown={shown} />);
  expect(send).toHaveBeenCalledTimes(1);  // the flush on mount, still pending
  // The lesson closes: the stand-in unmounts, and its cleanup (not the test) stops its tracker.
  view.rerender(<Screen read={read} open={false} send={send} shown={shown} />);
  await settle();
  expect(read).not.toHaveBeenCalled();
  expect(shown.unknown).toBe(true);
  // A focus during the wait does not read early.
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await settle();
  expect(read).not.toHaveBeenCalled();
  await act(async () => { answers[0](); });
  await settle();
  // The close's last interval went behind the first send; still not read.
  expect(send).toHaveBeenCalledTimes(2);
  expect(read).not.toHaveBeenCalled();
  await act(async () => { answers[1](); });
  await settle();
  expect(read).toHaveBeenCalledTimes(1);
  await act(async () => { calls[0].resolve("fresh"); });
  expect(shown).toEqual({ value: "fresh", unknown: false });
});

it("a window coming back reads once, however many of its signals arrive", async () => {
  const { read, calls } = handRead();
  const shown = { value: null as string | null, unknown: false };
  render(<Probe read={read} shown={shown} />);
  await act(async () => {
    document.dispatchEvent(new Event("visibilitychange"));
    window.dispatchEvent(new Event("focus"));
  });
  await settle();
  expect(read).toHaveBeenCalledTimes(1);
  await act(async () => { calls[0].resolve("one"); });
  await settle();
  expect(read).toHaveBeenCalledTimes(1);
  expect(shown).toEqual({ value: "one", unknown: false });
});

it("a return while a read is on its way gets one more read after it", async () => {
  const { read, calls } = handRead();
  const shown = { value: null as string | null, unknown: false };
  render(<Probe read={read} shown={shown} />);
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await settle();
  await act(async () => { window.dispatchEvent(new Event("focus")); window.dispatchEvent(new Event("focus")); });
  await act(async () => { calls[0].resolve("before"); });
  await settle();
  expect(read).toHaveBeenCalledTimes(2);
  expect(shown.unknown).toBe(true);
  await act(async () => { calls[1].resolve("after"); });
  expect(shown).toEqual({ value: "after", unknown: false });
});

it("the label is unknown from a return until a read succeeds, and a failed latest read leaves it unknown", async () => {
  const { read, calls } = handRead();
  const shown = { value: null as string | null, unknown: false };
  render(<Probe read={read} onMount shown={shown} />);
  await settle();
  await act(async () => { calls[0].resolve("first"); });
  expect(shown).toEqual({ value: "first", unknown: false });
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await settle();
  expect(shown).toEqual({ value: "first", unknown: true });
  await act(async () => { calls[1].reject(new Error("sidecar busy")); });
  await settle();
  expect(shown).toEqual({ value: "first", unknown: true });
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await settle();
  await act(async () => { calls[2].resolve("third"); });
  expect(shown).toEqual({ value: "third", unknown: false });
});

it.each([
  ["a newer serve", { generation: "serve 2" }, false],
  ["a lesson opening", { lessonOpen: true }, true],
  ["the read no longer applying", { read: null }, false],
])("%s drops an answer still on its way", async (_name, change, unknownAfter) => {
  const { read, calls } = handRead();
  const shown = { value: "served" as string | null, unknown: false };
  const props = { read: read as (() => Promise<string>) | null, generation: "serve 1" as unknown, lessonOpen: false };
  const view = render(<Probe {...props} shown={shown} />);
  await act(async () => { window.dispatchEvent(new Event("focus")); });
  await settle();
  expect(read).toHaveBeenCalledTimes(1);
  view.rerender(<Probe {...props} {...change} shown={shown} />);
  await act(async () => { calls[0].resolve("stale"); });
  await settle();
  expect(shown.value).toBeNull();  // the stale answer was never applied
  expect(shown.unknown).toBe(unknownAfter);
});

it("an answer that arrives after the screen went away is dropped", async () => {
  const { read, calls } = handRead();
  const apply = vi.fn();
  function Bare() {
    useReadAgainOnReturn(read, apply, { lessonOpen: false, onMount: true });
    return null;
  }
  const view = render(<Bare />);
  await settle();
  view.unmount();
  await act(async () => { calls[0].resolve("late"); });
  expect(apply).not.toHaveBeenCalled();
});
