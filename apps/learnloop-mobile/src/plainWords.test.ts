// Plain words on the phone (docs/specs/ux_learnloop_v1.md §9): every string a learner can read on the phone app meets
// the desktop's deny-list, found statically by the desktop's learner-text scan. A term is allowed only with its reason.
// The pairing page the host serves itself (src/learnloop_mobile/static/pair.*) is not this app's, and its words wait
// for the phone's pairing stage (stage 4b).
import { readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { findJargon } from "@desktop/copy/denyList";
import { learnerText } from "@desktop/fixtures/learnerText";

const PHONE_SRC = dirname(fileURLToPath(import.meta.url));

function sources(dir = PHONE_SRC): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return name === "test" ? [] : sources(path);
    return /\.tsx?$/.test(name) && !/\.test\.tsx?$/.test(name) && !name.endsWith(".d.ts") ? [path] : [];
  });
}

/** A deny-list term a phone file may use, and why. */
const ALLOWED: Array<{ term: string; where: RegExp; why: string }> = [];

describe("the phone's words meet the glossary", () => {
  const files = sources();

  it("scans the phone's screens", () => {
    expect(files.length).toBeGreaterThan(20);
  });

  it("no learner-facing string shows an internal term", () => {
    const found: string[] = [];
    for (const file of files) {
      const name = relative(PHONE_SRC, file);
      const allowed = Object.fromEntries(ALLOWED.filter((entry) => entry.where.test(name)).map((entry) => [entry.term, entry.why]));
      for (const { line, text } of learnerText(readFileSync(file, "utf8"))) {
        const terms = findJargon(text, allowed);
        if (terms.length) found.push(`${name}:${line}: “${text.trim().slice(0, 90)}” (${terms.join(", ")})`);
      }
    }
    expect(found).toEqual([]);
  });
});
