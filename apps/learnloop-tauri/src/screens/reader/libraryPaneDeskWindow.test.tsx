// Owner bug, Dec 7: "show in other sources" in a narrow desk window opened the
// library answer at half the APP window (never under 480 px), squeezing the PDF
// into a sliver, and never stacked because the breakpoint read the app window
// too. The comparing posture now measures the row it shares with the book.
// Its passages were also headed by the source's file:///home/... address.
import { cleanup, render, renderHook } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { useComparingStacked } from "./LibraryPane";
import { SourceVoice } from "./voices";

afterEach(cleanup);

it("a passage from a source with no display title is headed by its file name in words, never its file: address", () => {
  const { container } = render(
    <SourceVoice source="file:///home/someone/new_textbooks/welch_labs_ai_guide.pdf" locator="p.116">the passage</SourceVoice>,
  );
  expect(container.textContent).not.toContain("file:");
  expect(container.textContent).toContain("Welch Labs Ai Guide · p.116");
});

it("a desk window's row too narrow for both columns stacks, whatever the app window's width", () => {
  Object.defineProperty(window, "innerWidth", { configurable: true, value: 1920 });
  // CA4 on: below the breakpoint by the row's width, though the app window is wide.
  expect(renderHook(() => useComparingStacked(true, 560, true)).result.current).toBe(true);
  // CA4 off (RW4a's split): a 560 px row still cannot hold 480 px of answer beside a 360 px book.
  expect(renderHook(() => useComparingStacked(true, 560, false)).result.current).toBe(true);
});

it("a wide row keeps the split, and a closed posture never stacks", () => {
  Object.defineProperty(window, "innerWidth", { configurable: true, value: 1920 });
  expect(renderHook(() => useComparingStacked(true, 1400, true)).result.current).toBe(false);
  expect(renderHook(() => useComparingStacked(true, 900, false)).result.current).toBe(false);
  expect(renderHook(() => useComparingStacked(false, 560, true)).result.current).toBe(false);
});

it("unmeasured (no ResizeObserver), the app window stands in, as before", () => {
  Object.defineProperty(window, "innerWidth", { configurable: true, value: 1024 });
  expect(renderHook(() => useComparingStacked(true, null, true)).result.current).toBe(true);
  expect(renderHook(() => useComparingStacked(true, null, false)).result.current).toBe(false);
});
