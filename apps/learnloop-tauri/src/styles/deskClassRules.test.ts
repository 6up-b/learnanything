// Every class name the desks' components write has a rule in a stylesheet that can apply to it (WB3V-2: WB3 shipped
// about a hundred class names with no CSS, so its toggles read as one word and its rail sat over the footer). A
// component that needs no style of its own uses no class, or a data attribute for its hooks.
import { beforeAll, describe, expect, it } from "vitest";

const DESK_COMPONENTS: Record<string, string> = import.meta.glob(
  ["../screens/desks/**/*.tsx", "!../screens/desks/**/*.test.tsx"],
  { query: "?raw", import: "default", eager: true },
);
const DESK_TESTS: Record<string, string> = import.meta.glob(
  ["../screens/desks/**/*.test.tsx", "../screens/desks/**/*.test.ts"],
  { query: "?raw", import: "default", eager: true },
);

/** Classes the desks wrote before WB3 that no rule applies through, each with every file that writes it and what it
 *  is for: a hook a test or the desk harness reads (checked below: the hook must still name it), or null for a name
 *  that styles nothing and that nothing reads (a dead name, kept here until a change that touches its file removes
 *  it; its listing says so rather than calling it a hook). Frozen: a name leaves when a rule applies through it or it
 *  goes, and nothing joins (the count only falls). Before this list read conditional classes, five of them
 *  (accepted, folded, hassub, inkjot, reanchor) were not seen at all. */
const PRE_V3_UNSTYLED: Record<string, { files: string[]; hook: string | null }> = {
  accepted: { files: ["../screens/desks/video/ChaptersPanel.tsx"], hook: null },
  answer: { files: ["../screens/desks/pads/PadStackWindow.tsx"], hook: null },
  asking: { files: ["../screens/desks/companion/Companion.tsx"], hook: null },
  "cfig-source-note": { files: ["../screens/desks/companion/companionFigures.tsx"], hook: null },
  cfigs: { files: ["../screens/desks/companion/companionFigures.tsx"], hook: null },
  "ck-groups": { files: ["../screens/desks/checks/CheckCard.tsx"], hook: null },
  "desk-goalband": { files: ["../screens/desks/goal/GoalBand.tsx"], hook: null },
  "desk-ink-none": { files: ["../screens/desks/pen/InkLine.tsx"], hook: null },
  "desk-link": { files: ["../screens/desks/problem/ProblemPad.tsx"], hook: null },
  "desk-links": { files: ["../screens/desks/overview/Card.tsx"], hook: null },
  exchange: { files: ["../screens/desks/companion/Companion.tsx", "../screens/desks/windows/ThreadWindow.tsx"], hook: null },
  folded: { files: ["../screens/desks/pads/PadStackWindow.tsx"], hook: null },
  "gp-grp": { files: ["../screens/desks/goal/PathView.tsx"], hook: null },
  "gp-lesson": { files: ["../screens/desks/lesson/PathLessonRow.tsx"], hook: null },
  hassub: { files: ["../screens/desks/menu/ContextMenu.tsx"], hook: null },
  hdayblock: { files: ["../screens/desks/companion/Companion.tsx"], hook: null },
  inkjot: { files: ["../screens/desks/pads/PadStackWindow.tsx"], hook: null },
  ll: { files: ["../screens/desks/pads/PadStackWindow.tsx"], hook: "the visual comparison's pad_mark_ll region (.desk-pads .mark.ll)" },
  reanchor: { files: ["../screens/desks/pads/PassageMarks.tsx"], hook: "DeskShell.test.tsx reads it with classList.contains" },
  stopped: { files: ["../screens/desks/companion/Companion.tsx"], hook: null },
};
const PRE_V3_COUNT = 20;

interface Fs {
  readFileSync: (path: string, encoding: string) => string;
  readdirSync: (path: string, options: { withFileTypes: true }) => { name: string; isDirectory(): boolean }[];
}

/** The desk harness's selectors (the visual comparison's regions), as text. */
async function harnessSources(): Promise<string> {
  const fsModule = "node:fs";
  const fs = (await import(/* @vite-ignore */ fsModule)) as Fs;
  const cwd = (globalThis as unknown as { process: { cwd(): string } }).process.cwd();
  return fs.readFileSync(`${cwd}/../../scripts/desk_harness/visual_reference.py`, "utf8");
}

/** Every stylesheet under src, as text (vitest stubs CSS imports, and jsdom applies none). */
async function stylesheets(): Promise<string> {
  const fsModule = "node:fs";
  const fs = (await import(/* @vite-ignore */ fsModule)) as Fs;
  // Tests run from the app's folder (vitest's root).
  const cwd = (globalThis as unknown as { process: { cwd(): string } }).process.cwd();
  const walk = (dir: string): string[] => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? walk(`${dir}/${entry.name}`) : entry.name.endsWith(".css") ? [`${dir}/${entry.name}`] : []);
  return walk(`${cwd}/src`).map((path) => fs.readFileSync(path, "utf8")).join("\n");
}

const CLASS_NAME = /^-?[_a-zA-Z][\w-]*[a-zA-Z0-9]$|^[a-zA-Z]$/;

/** The rules with declarations, as [selector list, body]; at-rule blocks (media, supports, layer) are entered. */
function cssRules(css: string): Array<[string, string]> {
  const text = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const rules: Array<[string, string]> = [];
  const stack: Array<{ prelude: string; at: number }> = [];
  let start = 0;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (ch === "{") {
      stack.push({ prelude: text.slice(start, i).trim(), at: i + 1 });
      start = i + 1;
    } else if (ch === "}") {
      const open = stack.pop();
      if (open && !open.prelude.startsWith("@")) {
        const body = text.slice(open.at, i);
        // A rule with nested blocks is a container; one with no declaration styles nothing.
        if (!body.includes("{") && /[\w-]+\s*:/.test(body)) rules.push([open.prelude, body]);
      }
      start = i + 1;
    } else if (ch === ";") {
      start = i + 1;
    }
  }
  return rules;
}

function splitAt(selector: string, separator: RegExp): string[] {
  const parts: string[] = [];
  let depth = 0;
  let current = "";
  for (const ch of selector) {
    if (ch === "(" || ch === "[") depth += 1;
    if (ch === ")" || ch === "]") depth -= 1;
    if (depth === 0 && separator.test(ch)) {
      if (current.trim()) parts.push(current.trim());
      current = "";
    } else current += ch;
  }
  if (current.trim()) parts.push(current.trim());
  return parts;
}

/** The classes a selector's declarations can land on: those of its last compound (the subject), never of an ancestor
 *  context or of a :not()/:has() argument; an :is()/:where() argument in the subject counts. */
function subjectClasses(selector: string): string[] {
  return splitAt(selector, /,/).flatMap((one) => {
    const compounds = splitAt(one.replace(/:(not|has)\((?:[^()]|\([^()]*\))*\)/g, ""), /[\s>+~]/);
    return [...(compounds[compounds.length - 1] ?? "").matchAll(/\.(-?[_a-zA-Z][\w-]*)/g)].map((match) => match[1]);
  });
}

/** The classes a selector needs on an ancestor (or sibling) of its subject: a parent marker the rule applies through.
 *  A :not()/:has() argument is no such condition (the rule applies without it). */
function contextClasses(selector: string): string[] {
  return splitAt(selector, /,/).flatMap((one) => {
    const compounds = splitAt(one.replace(/:(not|has)\((?:[^()]|\([^()]*\))*\)/g, ""), /[\s>+~]/);
    return compounds.slice(0, -1).flatMap((compound) => [...compound.matchAll(/\.(-?[_a-zA-Z][\w-]*)/g)].map((match) => match[1]));
  });
}

/** The expression of each className attribute: `className="…"` and `className={…}` (its braces balanced). */
function classNameExpressions(source: string): string[] {
  const out: string[] = [];
  for (const match of source.matchAll(/className=/g)) {
    let i = (match.index ?? 0) + "className=".length;
    if (source[i] === '"') {
      out.push(source.slice(i, source.indexOf('"', i + 1) + 1));
      continue;
    }
    if (source[i] !== "{") continue;
    const from = i;
    for (let depth = 0; i < source.length; i += 1) {
      if (source[i] === "{") depth += 1;
      if (source[i] === "}" && --depth === 0) break;
    }
    out.push(source.slice(from, i + 1));
  }
  return out;
}

/** The class tokens an expression can write: every string literal in it (each branch of a condition), a template's
 *  literal parts and the literals inside its interpolations; a name built from an interpolation (`rd-${x}`) is not
 *  one, and a literal compared against (`tab === "history"`) is a value, not a class. */
function classTokens(expression: string): string[] {
  const tokens: string[] = [];
  // A literal inside an interpolation glued to a name (`rd-${x ?? "untested"}`) completes that name: its leading
  // fragment is not a class of its own, only what follows a space is (`mi${on ? " sel" : ""}` writes sel).
  const add = (literal: string, glued = false) => {
    const words = literal.split(/\s+/);
    if (glued && !/^\s/.test(literal)) words.shift();
    for (const token of words) if (CLASS_NAME.test(token)) tokens.push(token);
  };
  const compared = (at: number, end: number) =>
    /(===|!==|==|!=)\s*$/.test(expression.slice(Math.max(0, at - 5), at)) || /^\s*(===|!==|==|!=)/.test(expression.slice(end, end + 5));
  const scan = (from: number, to: number, glued = false): void => {
    for (let i = from; i < to; i += 1) {
      const ch = expression[i];
      if (ch === '"' || ch === "'") {
        const end = expression.indexOf(ch, i + 1);
        if (!compared(i, end + 1)) add(expression.slice(i + 1, end), glued);
        i = end;
      } else if (ch === "`") {
        let part = "";
        let j = i + 1;
        for (; j < to && expression[j] !== "`"; j += 1) {
          if (expression[j] === "$" && expression[j + 1] === "{") {
            let depth = 0;
            let k = j + 1;
            for (; k < to; k += 1) {
              if (expression[k] === "{") depth += 1;
              if (expression[k] === "}" && --depth === 0) break;
            }
            scan(j + 2, k, /\S$/.test(part));
            // A name glued to an interpolation is built, not written: drop the fragment on either side of it.
            part = part.replace(/\S+$/, "") + "\u0000";
            j = k;
          } else part += expression[j];
        }
        add(part.replace(/\S*\u0000\S*/g, " "));
        i = j;
      }
    }
  };
  scan(0, expression.length);
  return tokens;
}

function usedClasses(): Map<string, string[]> {
  const used = new Map<string, string[]>();
  for (const [path, source] of Object.entries(DESK_COMPONENTS)) {
    for (const name of classNameExpressions(source).flatMap(classTokens)) {
      const files = used.get(name) ?? [];
      if (!files.includes(path)) used.set(name, [...files, path]);
    }
  }
  return used;
}

describe("the desks' class names", () => {
  let styled = new Set<string>();
  let contexts = new Set<string>();
  const used = usedClasses();
  beforeAll(async () => {
    const rules = cssRules(await stylesheets());
    styled = new Set(rules.flatMap(([selector]) => subjectClasses(selector)));
    contexts = new Set(rules.flatMap(([selector]) => contextClasses(selector)));
  });

  it("each has a rule in a stylesheet that can apply to it", () => {
    // Both reads found what they look for (an empty glob would pass everything).
    expect(used.size).toBeGreaterThan(400);
    expect(styled.size).toBeGreaterThan(400);
    // A rule applies through a class as its subject, or as the parent marker its subject sits under.
    const missing = [...used.keys()].filter((name) => !styled.has(name) && !contexts.has(name) && !(name in PRE_V3_UNSTYLED)).sort();
    expect(missing.map((name) => `${name} (${used.get(name)!.join(", ")})`)).toEqual([]);
  });

  it("the unstyled pre-v3 names: frozen, still unstyled, written only where listed, each claimed hook still read", async () => {
    expect(Object.keys(PRE_V3_UNSTYLED).length).toBeLessThanOrEqual(PRE_V3_COUNT);
    const readers = [Object.values(DESK_TESTS).join("\n"), await harnessSources()].join("\n");
    const problems = Object.entries(PRE_V3_UNSTYLED).flatMap(([name, { files, hook: claimed }]) => {
      const where = (used.get(name) ?? []).slice().sort();
      const hook = claimed === null || new RegExp(`\\.${name}(?![\\w-])|classList\\.contains\\(["']${name}["']\\)`).test(readers);
      return [
        ...(where.length === 0 ? [`${name}: no longer used`] : []),
        ...(styled.has(name) || contexts.has(name) ? [`${name}: a rule applies through it now, so it leaves the list`] : []),
        ...(where.length && where.join() !== files.slice().sort().join() ? [`${name}: written in ${where.join(", ")}`] : []),
        ...(hook ? [] : [`${name}: its claimed hook (${claimed}) no longer reads it`]),
      ];
    });
    expect(problems).toEqual([]);
  });

  it("reads a condition's branches and counts only a rule's subject", () => {
    expect(classTokens('{cond ? "wb3-ct-col source" : `wb3-ct-col rd-${kind} you`}')).toEqual(["wb3-ct-col", "source", "wb3-ct-col", "you"]);
    expect(classTokens('{`gm${open === spanId ? " on" : ""}`}')).toEqual(["on"]);
    expect(classTokens('{tab === "history" ? "on" : ""}')).toEqual(["on"]);
    expect(classTokens('{`spine-dot rd-${spine.readiness ?? "untested"}`}')).toEqual(["spine-dot"]);
    expect(subjectClasses(".desk-goalband .gb-row:not(.muted) > .gb-chip")).toEqual(["gb-chip"]);
    expect(subjectClasses(".a, .b:is(.c)")).toEqual(["a", "b", "c"]);
    expect(cssRules("@media (x) { .a { color: red } .b {} }").map(([selector]) => selector)).toEqual([".a"]);
  });
});
