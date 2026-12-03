// Every class name the desks' components write has a rule in a stylesheet (WB3V-2: WB3 shipped about a hundred
// class names with no CSS, so its toggles read as one word and its rail sat over the footer). A component that
// needs no style of its own uses no class, or a data attribute for its hooks.
import { beforeAll, describe, expect, it } from "vitest";

const DESK_COMPONENTS: Record<string, string> = import.meta.glob(
  ["../screens/desks/**/*.tsx", "!../screens/desks/**/*.test.tsx"],
  { query: "?raw", import: "default", eager: true },
);

/** Classes the desks used before WB3 that carry no style of their own (hooks for tests and the harness, or parent
 *  markers). Frozen: a name leaves this list when it gets a rule or goes, and nothing joins it. */
const PRE_V3_UNSTYLED = new Set([
  "answer", "asking", "cfig-source-note", "cfigs", "ck-groups", "desk-goalband", "desk-ink-none", "desk-link",
  "desk-links", "exchange", "gp-grp", "gp-lesson", "hdayblock", "ll", "stopped",
]);

interface Fs {
  readFileSync: (path: string, encoding: string) => string;
  readdirSync: (path: string, options: { withFileTypes: true }) => { name: string; isDirectory(): boolean }[];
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

function styledClasses(css: string): Set<string> {
  return new Set([...css.replace(/\/\*[\s\S]*?\*\//g, "").matchAll(/\.(-?[_a-zA-Z][\w-]*)/g)].map((match) => match[1]));
}

/** Each static class name a component writes: `className="a b"` and the literal parts of a template; a name built
 *  from an expression (`rd-${x}`) is not one. */
function usedClasses(): Map<string, string[]> {
  const used = new Map<string, string[]>();
  const add = (name: string, path: string) => used.set(name, [...(used.get(name) ?? []), path]);
  for (const [path, source] of Object.entries(DESK_COMPONENTS)) {
    for (const match of source.matchAll(/className="([^"]+)"/g)) match[1].split(/\s+/).filter(Boolean).forEach((name) => add(name, path));
    for (const match of source.matchAll(/className=\{`([^`]+)`\}/g)) {
      match[1].replace(/\$\{[^}]*\}/g, " ").split(/\s+/).filter((name) => /^[a-zA-Z][\w-]*[a-zA-Z0-9]$/.test(name)).forEach((name) => add(name, path));
    }
  }
  return used;
}

describe("the desks' class names", () => {
  let styled = new Set<string>();
  const used = usedClasses();
  beforeAll(async () => {
    styled = styledClasses(await stylesheets());
  });

  it("each has a rule in a stylesheet", () => {
    // Both reads found what they look for (an empty glob would pass everything).
    expect(used.size).toBeGreaterThan(400);
    expect(styled.size).toBeGreaterThan(400);
    const missing = [...used.keys()].filter((name) => !styled.has(name) && !PRE_V3_UNSTYLED.has(name)).sort();
    expect(missing.map((name) => `${name} (${used.get(name)!.join(", ")})`)).toEqual([]);
  });

  it("the frozen list of unstyled pre-v3 names holds only names still used and still unstyled", () => {
    const stale = [...PRE_V3_UNSTYLED].filter((name) => !used.has(name) || styled.has(name)).sort();
    expect(stale).toEqual([]);
  });
});
