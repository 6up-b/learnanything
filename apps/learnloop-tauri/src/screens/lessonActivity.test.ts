import { describe, expect, it, vi } from "vitest";
import type { HeldLessonActivity, LessonActivityBatch } from "./lessonActivity";
import { createLessonActivity } from "./lessonActivity";
import { VISIT_IDLE_MS } from "./reader/useReaderVisit";

const T0 = Date.parse("2026-11-05T15:00:00.000Z");
const at = (ms: number) => new Date(T0 + ms).toISOString();

function tracker(options: { foreground?: boolean; fail?: boolean } = {}) {
  let clock = T0;
  const batches: LessonActivityBatch[] = [];
  const send = vi.fn(async (batch: LessonActivityBatch) => {
    if (options.fail) throw new Error("sidecar down");
    batches.push(batch);
    return { recorded: batch.intervals.length, enabled: true };
  });
  // Each test its own holding place, so one test's leftovers never reach another's tracker.
  const t = createLessonActivity({ lessonId: "les1", send, now: () => clock, foreground: options.foreground,
                                   screenSession: "s1", held: [] });
  return { t, send, batches, advance: (ms: number) => { clock += ms; } };
}

const flushPromises = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("the lesson screen's activity intervals", () => {
  it("cuts foreground time at a flush and numbers the intervals from 1", async () => {
    const { t, batches, advance } = tracker();
    advance(30_000);
    t.input();
    advance(30_000);
    t.flush();
    await flushPromises();
    expect(batches).toHaveLength(1);
    expect(batches[0].lessonId).toBe("les1");
    expect(batches[0].intervals).toEqual([
      { screenSession: "s1", seq: 1, startedAt: at(0), endedAt: at(60_000), foreground: true }]);
  });

  it("counts a gap of the Reader's idle length as open but not active, from the last input", async () => {
    const { t, batches, advance } = tracker();
    advance(10_000);
    t.input();
    advance(VISIT_IDLE_MS + 5_000);
    t.input();
    advance(1_000);
    t.stop();
    await flushPromises();
    const intervals = batches.flatMap((batch) => batch.intervals);
    expect(intervals.map((i) => [i.seq, i.startedAt, i.endedAt, i.foreground])).toEqual([
      [1, at(0), at(10_000), true],
      [2, at(10_000), at(10_000 + VISIT_IDLE_MS + 5_000), false],
      [3, at(10_000 + VISIT_IDLE_MS + 5_000), at(10_000 + VISIT_IDLE_MS + 6_000), true],
    ]);
  });

  it("marks hidden time as not foreground and sends when the window hides", async () => {
    const { t, batches, advance } = tracker();
    advance(5_000);
    t.foreground(false);
    await flushPromises();
    expect(batches).toHaveLength(1);
    advance(20_000);
    t.foreground(true);
    advance(5_000);
    t.stop();
    await flushPromises();
    const intervals = batches.flatMap((batch) => batch.intervals);
    expect(intervals.map((i) => [i.startedAt, i.endedAt, i.foreground])).toEqual([
      [at(0), at(5_000), true], [at(5_000), at(25_000), false], [at(25_000), at(30_000), true]]);
  });

  it("never sends the same interval twice when sends succeed, and resends a failed batch", async () => {
    const failing = tracker({ fail: true });
    failing.advance(1_000);
    failing.t.flush();
    await flushPromises();
    failing.advance(1_000);
    failing.t.flush();
    await flushPromises();
    // The first batch failed: the second send carries it again with the new interval.
    const second = failing.send.mock.calls[1][0] as LessonActivityBatch;
    expect(second.intervals.map((i) => i.seq)).toEqual([1, 2]);
  });

  it("sends nothing after it stops", async () => {
    const { t, send, advance } = tracker();
    advance(1_000);
    t.stop();
    await flushPromises();
    advance(1_000);
    t.input();
    t.flush();
    await flushPromises();
    expect(send).toHaveBeenCalledTimes(1);
  });

  it("sends a batch queued while a send is pending as soon as that send completes", async () => {
    const sidecar = controlledSidecar();
    const t = sidecar.tracker("les1", "s1");
    sidecar.advance(1_000);
    t.flush();
    sidecar.advance(1_000);
    t.flush();
    expect(sidecar.calls).toHaveLength(1);
    sidecar.answer(0, "accept");
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(2));
    expect(seqs(sidecar.calls[1].batch)).toEqual([2]);
  });

  it("still delivers the last intervals when the screen closes during a pending send", async () => {
    const sidecar = controlledSidecar();
    const t = sidecar.tracker("les1", "s1");
    sidecar.advance(1_000);
    t.flush();
    sidecar.advance(2_000);
    t.stop();
    sidecar.answer(0, "accept");
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(2));
    sidecar.answer(1, "accept");
    await sidecar.settled();
    expect(sidecar.accepted().map((i) => [i.seq, i.startedAt, i.endedAt])).toEqual([
      [1, at(0), at(1_000)], [2, at(1_000), at(3_000)]]);
    expect(sidecar.held).toEqual([]);
  });

  it("hands a batch that fails after the screen closes to the next tracker, which sends it first and once", async () => {
    const sidecar = controlledSidecar();
    const first = sidecar.tracker("les1", "s1");
    sidecar.advance(1_000);
    first.stop();
    sidecar.answer(0, "fail");
    await sidecar.settled();
    expect(sidecar.held.map((h) => [h.lessonId, seqs(h)])).toEqual([["les1", [1]]]);

    const next = sidecar.tracker("les2", "s2");
    expect(sidecar.held).toEqual([]);
    sidecar.advance(1_000);
    next.flush();
    // The closed screen's batch goes first, as its own request under its own lesson.
    expect(sidecar.calls).toHaveLength(2);
    expect(sidecar.calls[1].batch.lessonId).toBe("les1");
    expect(sidecar.calls[1].batch.intervals.map((i) => [i.screenSession, i.seq])).toEqual([["s1", 1]]);
    sidecar.answer(1, "accept");
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(3));
    expect(sidecar.calls[2].batch.lessonId).toBe("les2");
    sidecar.answer(2, "accept");
    sidecar.advance(1_000);
    next.stop();
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(4));
    sidecar.answer(3, "accept");
    await sidecar.settled();
    // After the first screen's own failed send, its batch went out exactly once more.
    expect(sidecar.calls.slice(1).filter((c) => c.batch.lessonId === "les1")).toHaveLength(1);
    expect(sidecar.accepted().map((i) => [i.screenSession, i.seq])).toEqual([["s1", 1], ["s2", 1], ["s2", 2]]);
  });

  it("keeps retrying a handed-over batch while the next screen is open, and drops it if that screen closes without delivering it", async () => {
    const sidecar = controlledSidecar();
    const first = sidecar.tracker("les1", "s1");
    sidecar.advance(1_000);
    first.stop();
    sidecar.answer(0, "fail");
    await sidecar.settled();

    const next = sidecar.tracker("les2", "s2");
    sidecar.advance(1_000);
    next.flush();
    sidecar.answer(1, "fail");
    // Its own batch is still tried in the same round: another screen's leftover never blocks this one's.
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(3));
    expect(sidecar.calls[2].batch.lessonId).toBe("les2");
    sidecar.answer(2, "accept");
    await sidecar.settled();
    next.stop();
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(4));
    expect(sidecar.calls[3].batch.lessonId).toBe("les1");
    sidecar.answer(3, "fail");
    await sidecar.settled();
    // Handed over once already: not passed on again, so the holding place stays bounded.
    expect(sidecar.held).toEqual([]);
    const later = sidecar.tracker("les3", "s3");
    later.stop();
    await sidecar.settled();
    expect(sidecar.calls).toHaveLength(4);
  });

  it("never sends a batch the sidecar accepted again", async () => {
    const sidecar = controlledSidecar();
    const first = sidecar.tracker("les1", "s1");
    for (let round = 0; round < 3; round += 1) {
      sidecar.advance(1_000);
      first.flush();
    }
    sidecar.answer(0, "accept");
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(2));
    sidecar.advance(1_000);
    first.stop();
    sidecar.answer(1, "fail");
    await sidecar.settled();
    // Only what failed is held: the accepted first interval is not among it.
    expect(sidecar.held.map(seqs)).toEqual([[2, 3, 4]]);
    const next = sidecar.tracker("les1", "s2");
    sidecar.advance(1_000);
    next.stop();
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(3));
    sidecar.answer(2, "accept");
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(4));
    sidecar.answer(3, "accept");
    await sidecar.settled();
    expect(sidecar.calls).toHaveLength(4);
    const sent = sidecar.calls.filter((c) => c.outcome === "accept").flatMap((c) => c.batch.intervals)
      .map((i) => `${i.screenSession}:${i.seq}`);
    expect(new Set(sent).size).toBe(sent.length);
    // Every accepted interval was in exactly one accepted request, and every interval arrived.
    expect(sent).toEqual(["s1:1", "s1:2", "s1:3", "s1:4", "s2:1"]);
  });

  it("keeps each screen's intervals in order across a failed send and a pending one", async () => {
    const sidecar = controlledSidecar();
    const t = sidecar.tracker("les1", "s1");
    sidecar.advance(1_000);
    t.flush();
    sidecar.advance(1_000);
    t.flush();
    sidecar.answer(0, "fail");
    await sidecar.settled();
    // The failed interval waits; the one queued behind it was not sent ahead of it.
    expect(sidecar.calls).toHaveLength(1);
    sidecar.advance(1_000);
    t.flush();
    expect(seqs(sidecar.calls[1].batch)).toEqual([1, 2, 3]);
    sidecar.advance(1_000);
    t.stop();
    sidecar.answer(1, "accept");
    await vi.waitFor(() => expect(sidecar.calls).toHaveLength(3));
    sidecar.answer(2, "accept");
    await sidecar.settled();
    expect(sidecar.accepted().map((i) => i.seq)).toEqual([1, 2, 3, 4]);
  });

  it("sends nothing when it stops with nothing queued", async () => {
    const sidecar = controlledSidecar();
    const t = sidecar.tracker("les1", "s1");
    t.stop();
    await sidecar.settled();
    expect(sidecar.calls).toHaveLength(0);
    expect(sidecar.held).toEqual([]);
  });
});

type Outcome = "accept" | "fail";

/** A sidecar whose every answer the test gives by hand, so a send stays pending until the test says otherwise. */
function controlledSidecar() {
  let clock = T0;
  const held: HeldLessonActivity[] = [];
  const calls: { batch: LessonActivityBatch; outcome?: Outcome; answer: (outcome: Outcome) => void;
                 done: Promise<unknown> }[] = [];
  const send = (batch: LessonActivityBatch) => {
    let answer!: (outcome: Outcome) => void;
    const done = new Promise((resolve, reject) => {
      answer = (outcome) => (outcome === "accept" ? resolve({ recorded: batch.intervals.length, enabled: true })
                                                  : reject(new Error("sidecar down")));
    });
    calls.push({ batch, answer, done });
    return done;
  };
  return {
    calls,
    held,
    advance: (ms: number) => { clock += ms; },
    tracker: (lessonId: string, screenSession: string) =>
      createLessonActivity({ lessonId, send, now: () => clock, screenSession, held }),
    answer(index: number, outcome: Outcome) {
      calls[index].outcome = outcome;
      calls[index].answer(outcome);
    },
    /** Waits until every answered request's continuation has run (the tracker's next step is taken). */
    settled: () => flushPromises(),
    accepted: () => calls.filter((c) => c.outcome === "accept").flatMap((c) => c.batch.intervals),
  };
}

function seqs(batch: { intervals: { seq: number }[] }): number[] {
  return batch.intervals.map((i) => i.seq);
}
