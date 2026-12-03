// The workbench's nouns (the owner's naming decision, 2026-11-23: "companion, pad, saved question, cold check"): what a
// learner reads on the desks and in the lesson view says pad (never scratchpad), saved question and save for later
// (never carried question or carry), the companion for the ask surface (the tutor only as who answers), and cold check
// for a check on your own. The code keeps its own names (carried_*, the scratchpad classes, the "carry" verb id); only
// what a learner reads is scanned: string literals that read as words (a space, or a capital first) outside class
// names and imports, and JSX text. The glossary is in docs/reviews/reader-workbench-copy-audit.md.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { SRC, files, learnerText } from "../../fixtures/learnerText";
const ROOTS = ["screens/desks", "screens/LessonView.tsx"];

/** Each retired word, with what replaced it. */
const RETIRED: Array<{ pattern: RegExp; instead: string }> = [
  { pattern: /scratch ?pads?/i, instead: "pad / pads" },
  { pattern: /\bcarr(?:y|ies|ied|ying)\b/i, instead: "save for later / saved question" },
  { pattern: /\b(?:checks?|questions?) on your own\b/i, instead: "cold check" },
  { pattern: /\b(?:in|to|ask|open it in) the tutor\b|\bthe tutor waits\b|◇ tutor\b/i, instead: "the companion (the tutor only names who answers)" },
];

describe("the workbench's nouns", () => {
  const sources = ROOTS.flatMap(files).filter((file) => /\.tsx?$/.test(file) && !/\.test\.tsx?$/.test(file));

  it("scans the desks and the lesson view", () => {
    expect(sources.length).toBeGreaterThan(50);
    expect(sources).toContain("screens/LessonView.tsx");
  });

  it("no learner-facing string uses a retired word", () => {
    const found: string[] = [];
    for (const file of sources) {
      for (const { line, text } of learnerText(readFileSync(join(SRC, file), "utf8"))) {
        for (const { pattern, instead } of RETIRED) {
          if (pattern.test(text)) found.push(`${file}:${line}: “${text.trim().slice(0, 80)}” (say ${instead})`);
        }
      }
    }
    expect(found).toEqual([]);
  });

  it("the scan reads what a learner reads, and leaves the code's names alone", () => {
    const sample = [
      'const a = <button type="button" title="Open carried question">◌</button>;',
      'const b = { id: "carry", kind: "carried", className: "desk-pmark carried" };',
      "const c = <h4><span>Carried</span></h4>;",
      'import { CarriedList } from "./carried/related";',
      "// a carried question in a comment",
      "const d = `move to scratchpad ${x}`;",
      "const e = (f: () => void) => g<T>(f);",
      "function h(w: Array<{ id: string }>, links: Link[], carried: Carried[]): Placed[] {}",
      "const k = `carried:${a}:${b}`;",
      "const m = <div>you carried: {q.text} · since {when}</div>;",
      "const n = <button><kbd>{i}c</kbd> carry “{line}”</button>;",
    ].join("\n");
    const texts = learnerText(sample).map((each) => each.text.trim());
    expect(texts).toEqual(expect.arrayContaining(["Open carried question", "Carried", "move to scratchpad", "you carried:", "carry “"]));
    expect(texts.some((text) => /desk-pmark|carry$|^carried$|related|comment/.test(text))).toBe(false);
  });
});
