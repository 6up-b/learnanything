// Two themes on the desktop's CSS variables, both WCAG AA for text, and a choice that follows the system unless
// the learner picks one. Read from styles.css itself (vitest turns CSS imports into empty modules), so the test
// checks the colours that ship. The base colours are read from the desktop's own stylesheets as well, so the phone
// keeps the desktop's look when the desktop's palette moves.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { applyTheme, readThemeChoice, saveThemeChoice } from "./theme";

const HERE = dirname(fileURLToPath(import.meta.url));
const CSS = readFileSync(join(HERE, "..", "styles.css"), "utf8");
const DESKTOP_STYLES = join(HERE, "..", "..", "..", "learnloop-tauri", "src", "styles");

function tokensIn(text: string): Record<string, string> {
  return Object.fromEntries([...text.matchAll(/--([a-z-]+):\s*(#[0-9a-f]{6})\s*;/gi)].map((one) => [one[1], one[2].toLowerCase()]));
}

function block(name: string): Record<string, string> {
  const match = CSS.match(new RegExp(`/\\* theme:${name} \\*/([\\s\\S]*?)/\\* end \\*/`));
  if (!match) throw new Error(`styles.css has no theme:${name} block`);
  return tokensIn(match[1]);
}

/** The first rule block in a desktop stylesheet that starts with `selector`. */
function desktopRule(file: string, selector: string): Record<string, string> {
  const text = readFileSync(join(DESKTOP_STYLES, file), "utf8");
  const start = text.indexOf(selector);
  if (start < 0) throw new Error(`${file} has no ${selector}`);
  const open = text.indexOf("{", start);
  return tokensIn(text.slice(open, text.indexOf("}", open)));
}

/** The colours both apps paint with; the phone adds only its own chrome tints. */
const SHARED = ["bg", "elev", "input", "border", "border-strong", "text", "dim", "faint", "amber", "wash-amber", "red", "wash-red", "green", "cyan", "purple-text"];
const pick = (tokens: Record<string, string>) => Object.fromEntries(SHARED.map((name) => [name, tokens[name]]));

function luminance(hex: string): number {
  const channel = (offset: number) => {
    const value = parseInt(hex.slice(offset, offset + 2), 16) / 255;
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5);
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

/** Every pair of text colour on the surface it is drawn on. */
const TEXT_PAIRS: ReadonlyArray<[string, string]> = [
  ["text", "bg"], ["text", "elev"], ["text", "input"], ["text", "titlebar-bg"], ["dim", "bg"], ["dim", "elev"], ["dim", "titlebar-bg"],
  ["amber", "bg"], ["amber", "elev"], ["amber", "wash-amber"], ["amber", "titlebar-bg"], ["red", "bg"], ["red", "elev"], ["red", "wash-red"],
  ["purple-text", "bg"], ["purple-text", "elev"]
];

describe.each(["dark", "light"])("the %s theme", (name) => {
  const tokens = block(name);

  it.each(TEXT_PAIRS)("%s on %s is at least 4.5:1 (AA)", (fore, back) => {
    expect(tokens[fore], fore).toBeDefined();
    expect(tokens[back], back).toBeDefined();
    expect(contrast(tokens[fore], tokens[back])).toBeGreaterThanOrEqual(4.5);
  });
});

it("dark is the desktop's default palette", () => {
  expect(pick(block("dark"))).toEqual(pick(desktopRule("app.css", ":root {")));
});

it("light is the paper the desktop's Reader windows use", () => {
  expect(pick(block("light"))).toEqual(pick(desktopRule("desk.css", '.desk-pane[data-window-kind="source"] > .desk-pane-body')));
});

it("the book's paper is the desktop Reader's, in both themes", () => {
  const root = tokensIn(CSS.slice(CSS.indexOf("--paper:"), CSS.indexOf("--motion:")));
  const desk = desktopRule("desk.css", ".desk-shell {");
  expect({ paper: root.paper, ink: root["paper-ink"] }).toEqual({ paper: desk["desk-paper"], ink: desk["desk-ink"] });
});

it("the light theme the system picks is the one the learner picks", () => {
  expect(block("light-system")).toEqual(block("light"));
});

it("the contrast formula is WCAG's", () => {
  expect(contrast("#000000", "#ffffff")).toBeCloseTo(21, 5);
  expect(contrast("#777777", "#ffffff")).toBeCloseTo(4.48, 2);
});

describe("the choice", () => {
  it("follows the system until one is picked, and says so on the root", () => {
    expect(readThemeChoice()).toBe("system");
    saveThemeChoice("light");
    expect(readThemeChoice()).toBe("light");
    expect(document.documentElement.dataset.theme).toBe("light");
    saveThemeChoice("system");
    expect(readThemeChoice()).toBe("system");
    expect(document.documentElement.dataset.theme).toBeUndefined();
  });

  it("applies to any root it is given", () => {
    const root = document.createElement("div");
    applyTheme("dark", root);
    expect(root.dataset.theme).toBe("dark");
    applyTheme("system", root);
    expect(root.dataset.theme).toBeUndefined();
  });
});
