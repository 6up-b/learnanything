// A source window reads on paper (spec §4.2, §7.1): the Reader palette's variables are remapped inside it, so a
// component drawn with `COLOR` keeps its meaning on the light sheet. A wash is a faint tint of the surface under it:
// one left at its dark-shell value draws a near-black band on the paper. Found by the workbench v3 walk (WB3V-3):
// skim mode's "Limits" chip and every limit-tagged passage sat on the shell's #241315, in light red text.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";

const SRC = join(__dirname, "..", "..");

/** The declarations of the source window's paper block in desk.css. */
function paperBlock(): Map<string, string> {
  const css = readFileSync(join(SRC, "styles", "desk.css"), "utf8");
  const start = css.indexOf('.desk-pane[data-window-kind="source"] > .desk-pane-body,');
  const body = css.slice(css.indexOf("{", start) + 1, css.indexOf("}", start));
  return new Map([...body.matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/g)].map((match) => [match[1], match[2].trim()]));
}

/** The palette variables `COLOR` names, read from term.tsx. */
function colorVariables(): string[] {
  const term = readFileSync(join(SRC, "components", "term.tsx"), "utf8");
  const color = term.slice(term.indexOf("export const COLOR"), term.indexOf("};", term.indexOf("export const COLOR")));
  return [...color.matchAll(/var\((--[a-z0-9-]+)\)/g)].map((match) => match[1]);
}

it("WB3V-3: every wash COLOR names is remapped for the paper, as is the red its text is drawn in", () => {
  const paper = paperBlock();
  const washes = colorVariables().filter((name) => name.startsWith("--wash-"));
  expect(washes.length).toBeGreaterThan(4);
  expect(washes.filter((name) => !paper.has(name))).toEqual([]);
  expect(paper.has("--red")).toBe(true);
});
