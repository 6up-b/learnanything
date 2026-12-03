// Plain words on the workbench (docs/specs/ux_learnloop_v1.md §9; WB3V-7): every string a learner can read on the
// desks, in the lesson view and in the practice workbench meets the glossary's deny-list, found statically as the
// workbench's nouns test finds them (fixtures/learnerText.ts). A term is allowed here only with its reason.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { SRC, files, learnerText } from "../fixtures/learnerText";
import { findJargon } from "./denyList";

const ROOTS = ["screens/desks", "screens/LessonView.tsx", "screens/workbench"];

/** A deny-list term these files may use, where, and why. */
const ALLOWED: Array<{ term: string; where: RegExp; why: string }> = [
  {
    term: "cold check",
    where: /^screens\/(desks|LessonView)/,
    why: "the owner's naming decision of 2026-11-23 for the workbench: cold check is the noun for a check on your own"
  },
  {
    term: "synthesis",
    where: /^screens\/desks\//,
    why: "the reader's own one-sentence summary of a section (the second reading pass), not the question writer the glossary hides"
  },
  {
    term: "marker",
    where: /^screens\/workbench\//,
    why: "the marks the workbench sets on a learner's steps, not the Marker text-recognition engine"
  }
];

/** One line allowed whole: what it is and why. */
const ALLOWED_LINES: Array<{ text: RegExp; why: string }> = [
  {
    text: /^handwriting can't be read yet: text recognition isn't set up/,
    why: "a fix action: it names the Settings section (Ingestion) and the server to run, which the glossary allows in a fix"
  }
];

function exemptions(file: string): Record<string, string> {
  return Object.fromEntries(ALLOWED.filter((entry) => entry.where.test(file)).map((entry) => [entry.term, entry.why]));
}

describe("the workbench's words meet the glossary", () => {
  const sources = ROOTS.flatMap(files).filter((file) => /\.tsx?$/.test(file) && !/\.test\.tsx?$/.test(file));

  it("scans the desks, the lesson view and the practice workbench", () => {
    expect(sources.length).toBeGreaterThan(60);
    expect(sources).toEqual(expect.arrayContaining(["screens/LessonView.tsx", "screens/workbench/Workbench.tsx"]));
  });

  it("no learner-facing string shows an internal term", () => {
    const found: string[] = [];
    for (const file of sources) {
      for (const { line, text } of learnerText(readFileSync(join(SRC, file), "utf8"))) {
        if (ALLOWED_LINES.some((entry) => entry.text.test(text.trim()))) continue;
        const terms = findJargon(text, exemptions(file));
        if (terms.length) found.push(`${file}:${line}: “${text.trim().slice(0, 90)}” (${terms.join(", ")})`);
      }
    }
    expect(found).toEqual([]);
  });
});
