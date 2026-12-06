// A thread window while an inline check is open (the server's door sends each exchange's place and no words): it says
// the exchange is closed (no empty bubbles, no error), and it reads again when the check's read epoch moves (an
// opening, the answer, "not now"), also after a failed read, without retrying on its own.
import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ReaderAskHistoryDto, ReaderAskHistoryExchangeDto } from "../../../api/dto";

const readerAskHistory = vi.fn<(extractionId: string) => Promise<ReaderAskHistoryDto>>();
vi.mock("../../../api/client", () => ({ api: { readerAskHistory: (extractionId: string) => readerAskHistory(extractionId) } }));
vi.mock("../../../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

import { THREAD_CLOSED_WORDS, ThreadWindow } from "./ThreadWindow";

afterEach(() => {
  cleanup();
  readerAskHistory.mockReset();
});

const flush = () => act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)); });

function exchange(over: Partial<ReaderAskHistoryExchangeDto> = {}): ReaderAskHistoryExchangeDto {
  return { eventId: "ie_1", parentExchangeId: null, extractionId: "ext_book", spanId: "s1", questionMd: "Why does it hold?",
    answerMd: "Because the factors are orthogonal.", answerMode: "answer_directly", citations: [], createdAt: "2026-12-01T09:00:00Z", ...over };
}

/** The door's reply while cold: the exchange's ids and place, its words empty. */
const HELD = exchange({ questionMd: "", answerMd: "", checkHidden: true });

describe("a thread window while a check is open", () => {
  it("shows a closed line for an exchange the server holds, and its words once the read epoch moves", async () => {
    readerAskHistory.mockResolvedValueOnce({ exchanges: [HELD] }).mockResolvedValueOnce({ exchanges: [exchange()] });
    const view = render(<ThreadWindow rootExchangeId="ie_1" extractionId="ext_book" onOpenClaim={() => undefined} readEpoch={1} />);
    await flush();
    expect(screen.getByText(THREAD_CLOSED_WORDS)).toBeTruthy();
    expect(view.container.querySelector(".bub")).toBeNull();
    expect(readerAskHistory).toHaveBeenCalledTimes(1);
    view.rerender(<ThreadWindow rootExchangeId="ie_1" extractionId="ext_book" onOpenClaim={() => undefined} readEpoch={2} />);
    await flush();
    expect(readerAskHistory).toHaveBeenCalledTimes(2);
    expect(screen.queryByText(THREAD_CLOSED_WORDS)).toBeNull();
    expect(screen.getByText("Because the factors are orthogonal.")).toBeTruthy();
  });

  it("a failed read is read again when the epoch moves, and not before", async () => {
    readerAskHistory.mockRejectedValueOnce({ code: "internal", message: "x" }).mockResolvedValueOnce({ exchanges: [exchange()] });
    const view = render(<ThreadWindow rootExchangeId="ie_1" extractionId="ext_book" onOpenClaim={() => undefined} readEpoch={1} />);
    await flush();
    await flush();
    expect(screen.getByText(/Couldn’t load this conversation/)).toBeTruthy();
    expect(readerAskHistory).toHaveBeenCalledTimes(1);
    view.rerender(<ThreadWindow rootExchangeId="ie_1" extractionId="ext_book" onOpenClaim={() => undefined} readEpoch={2} />);
    await flush();
    expect(readerAskHistory).toHaveBeenCalledTimes(2);
    expect(screen.getByText("Because the factors are orthogonal.")).toBeTruthy();
  });
});
