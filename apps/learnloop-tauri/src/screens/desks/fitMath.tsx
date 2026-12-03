// Display math that is never clipped (spec §13.4, an owner rule): room above and below inside the equation's
// own box, no clipping box between it and the window's scroller, and a wide equation fitted to its column
// (scaled down to at least 0.75) or, below that, given a horizontal scroller with a visible bar that keeps
// its full height. Measured after KaTeX renders and after the web fonts load, and again on resize.
import { useLayoutEffect, useRef, type ReactNode } from "react";

/** The least scale a wide equation is fitted to before it scrolls instead (§13.4 rule 2). */
export const MIN_MATH_SCALE = 0.75;

/** Fit every display equation inside `root` to its column. Returns how each one was handled (for tests). */
export function fitDisplayMath(root: HTMLElement): Array<"fits" | "scaled" | "scrolls"> {
  const out: Array<"fits" | "scaled" | "scrolls"> = [];
  for (const display of root.querySelectorAll<HTMLElement>(".katex-display")) {
    const math = display.querySelector<HTMLElement>(":scope > .katex");
    if (!math) continue;
    // Measure at the natural size.
    math.style.fontSize = "";
    display.classList.remove("desk-math-scroll");
    const column = display.clientWidth;
    const natural = math.scrollWidth;
    if (!column || natural <= column + 0.5) {
      out.push("fits");
      continue;
    }
    let scale = column / natural;
    let fitted = false;
    for (let attempt = 0; attempt < 2 && scale >= MIN_MATH_SCALE; attempt += 1) {
      // KaTeX sizes everything in em from `.katex`'s font size (1.21em by default): scaling it scales the
      // whole equation and its line box, so the height follows (a transform would leave the old height).
      math.style.fontSize = `${(1.21 * scale).toFixed(4)}em`;
      const scaledWidth = math.scrollWidth;
      if (scaledWidth <= column) {
        fitted = true;
        break;
      }
      // Glyph widths can round differently at the new font size. Correct the measured overflow.
      scale *= (column - 1) / scaledWidth;
    }
    if (fitted) {
      out.push("scaled");
    } else {
      math.style.fontSize = "";
      display.classList.add("desk-math-scroll");
      out.push("scrolls");
    }
  }
  return out;
}

/** A container whose display math is fitted: on render, when the web fonts are ready and on resize. */
export function FitMath({ children, className, as: Tag = "div" }: { children: ReactNode; className?: string; as?: "div" | "span" }) {
  const ref = useRef<HTMLElement | null>(null);
  useFitDisplayMath(ref);
  return <Tag ref={ref as never} className={`desk-math${className ? ` ${className}` : ""}`}>{children}</Tag>;
}

/** A book passage's words in a source window, display math fitted like every other container's. It keeps the
 *  book's own equation layout (centred), so it does not take `.desk-math`; `data-passage-text` is what an open
 *  check and the selection read as the source's own words. Refitted when its text changes, not on every render:
 *  a long book has hundreds of passages and re-renders as the learner scrolls. */
export function FitPassageMath({ text, children }: { text: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement | null>(null);
  useFitDisplayMath(ref, [text]);
  return <div ref={ref} data-passage-text="">{children}</div>;
}

function useFitDisplayMath(ref: { current: HTMLElement | null }, deps?: readonly unknown[]): void {
  useLayoutEffect(() => {
    const node = ref.current;
    if (!node) return;
    let live = true;
    const fit = () => {
      if (live && ref.current) fitDisplayMath(ref.current);
    };
    fit();
    const fonts = typeof document !== "undefined" ? (document as Document & { fonts?: { ready?: Promise<unknown> } }).fonts : undefined;
    void fonts?.ready?.then(fit);
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(fit);
    observer?.observe(node);
    // KaTeX output can land after this render (a lazy MarkdownMath): watch for it.
    const mutations = typeof MutationObserver === "undefined" ? null : new MutationObserver(fit);
    mutations?.observe(node, { childList: true, subtree: true });
    return () => {
      live = false;
      observer?.disconnect();
      mutations?.disconnect();
    };
  }, deps);
}
