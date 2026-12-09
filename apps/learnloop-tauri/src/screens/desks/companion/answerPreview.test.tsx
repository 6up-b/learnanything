// The pad copy's preview of a companion answer, rendered with the real Markdown and maths renderer: it takes whole
// Markdown blocks from the start of the reply, so a display equation, a code block or a list is never cut in two
// (a three-row matrix cut after six lines lost its closing environment and showed as a red parse error), and the
// reply's own line breaks and indentation reach the renderer as written.
import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { answerPreview } from "./answerPreview";
import { DiffProposal } from "./DiffProposal";

afterEach(cleanup);

const MATRIX_REPLY = [
  "A rotation by a quarter turn sends each axis to the next:",
  "",
  "$$",
  "R = \\begin{bmatrix}",
  "0 & -1 & 0 \\\\",
  "1 & 0 & 0 \\\\",
  "0 & 0 & 1",
  "\\end{bmatrix}",
  "$$",
  "",
  "Its columns are the images of the axes.",
].join("\n");

function shown(reply: string): HTMLElement {
  render(<DiffProposal proposal={{ id: "p1", target: "running pad", label: "Copy the reply", preview: answerPreview(reply) }} />);
  return document.querySelector<HTMLElement>("[data-diff]")!;
}

it("a multiline display equation is never cut: previewed whole and rendered, or left for the whole reply", () => {
  // The intro and the matrix are more than the preview's six lines: the preview stops before the matrix, never in it.
  const cut = shown(MATRIX_REPLY);
  expect(cut.querySelector(".katex-error")).toBeNull();
  expect(answerPreview(MATRIX_REPLY)).toBe("A rotation by a quarter turn sends each axis to the next:");
  cleanup();
  // A reply that opens with the matrix shows it whole, rendered.
  const first = MATRIX_REPLY.split("\n\n").slice(1).join("\n\n");
  const whole = shown(first);
  expect(whole.querySelector(".katex-error")).toBeNull();
  expect(whole.querySelector(".katex")).not.toBeNull();
  expect(answerPreview(first)).toContain("\\end{bmatrix}\n$$");
});

it("keeps the reply's paragraph breaks and a nested list's indentation", () => {
  const reply = "First paragraph.\n\nSecond paragraph.\n\n- A\n  - nested under A\n- B";
  expect(answerPreview(reply)).toBe(reply);
  const diff = shown(reply);
  expect(diff.querySelectorAll(".md p").length).toBe(2);
  expect(diff.querySelector("li li")?.textContent).toBe("nested under A");
});

it("a fenced code block with a blank line in it is one block, never cut", () => {
  const reply = "Run this:\n\n```python\nx = 1\n\nprint(x)\n```\n\nThen the next part.\n\nAnd more.\n\nAnd more still.\n\nAnd the end.";
  expect(answerPreview(reply)).toContain("```python\nx = 1\n\nprint(x)\n```");
});

it("a long reply is cut between blocks, after at most six of its lines, and always keeps its first block whole", () => {
  const reply = ["One.", "Two.", "Three.", "Four.", "Five.", "Six.", "Seven."].join("\n\n");
  expect(answerPreview(reply)).toBe(["One.", "Two.", "Three.", "Four.", "Five.", "Six."].join("\n\n"));
  // A first block longer than the amount is kept whole: half an equation is worse than a long preview.
  expect(answerPreview(MATRIX_REPLY.split("\n\n")[1] + "\n\nAfter.")).toBe(MATRIX_REPLY.split("\n\n")[1]);
});
