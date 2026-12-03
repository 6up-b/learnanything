// WB3's learner-facing words are plain (WB3V-7): the deny-list's terms and the code's own names (Syllabus, Quest,
// Working, Distilled, Spine, Side-Peek, Turn Into, Core Claims, parroting, Whole Library, Active Goal/Quest) stay
// out of the labels a learner reads.
import { describe, expect, it } from "vitest";
import { findJargon } from "../../copy/denyList";
import { FRICTION_CHIPS } from "../practice/FrictionReactionChips";
import { SKIM_FACET_META } from "./source/ScimSkimBar";

const SOURCES: Record<string, string> = import.meta.glob(
  ["./goal/GoalBand.tsx", "./goal/PathView.tsx", "./pads/PadStackWindow.tsx", "../knowledgeMap/TransparencyStrip.tsx"],
  { query: "?raw", import: "default", eager: true },
);

const CODE_NAMES = /^\s*(Syllabus|Quest|Working|Distilled|Spine|Side-Peek|Dock as slot|Whole Library|Active Goal\/Quest|Turn into \{kind\})\s*$/m;

describe("WB3's words", () => {
  it("the reaction chips and the skim facets pass the deny-list and use no code names", () => {
    const labels = [...FRICTION_CHIPS.map((chip) => chip.label), ...Object.values(SKIM_FACET_META).map((meta) => meta.label)];
    expect(labels.flatMap((label) => findJargon(label))).toEqual([]);
    expect(labels.filter((label) => /parroting|fuzzy why|wall of text|already solid|Core Claims/i.test(label))).toEqual([]);
  });

  it("no WB3 surface shows a code name as a button's or tab's text", () => {
    expect(Object.keys(SOURCES).length).toBe(4);
    const shown = Object.entries(SOURCES).filter(([, source]) => CODE_NAMES.test(source)).map(([path]) => path);
    expect(shown).toEqual([]);
  });
});
