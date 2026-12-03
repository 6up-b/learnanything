// What a learner can read in a source file, found statically: the scans that hold the workbench's words to the owner's
// nouns (screens/desks/workbenchNouns.test.ts) and to the glossary (copy/denyList.workbench.test.ts) share it. It reads
// string literals that read as words (a space, or a capital first) outside class names, imports, data attributes, CSS
// selectors and identifiers, and JSX text. A test fixture, not app code: it reads files with node:fs.
import { readdirSync, statSync } from "node:fs";
import { join } from "node:path";

// vitest gives every module `__dirname` (its import.meta.url is not a file URL under the desktop's jsdom); the
// phone's tsconfig, which typechecks this file through its scan, has no Node types to name it.
declare const __dirname: string;

/** The desktop app's src directory. */
export const SRC = join(__dirname, "..");

/** Every file under `path` (relative to src), or the file itself. */
export function files(path: string): string[] {
  const full = join(SRC, path);
  if (!statSync(full).isDirectory()) return [path];
  return readdirSync(full).flatMap((entry) => files(join(path, entry)));
}

/** The source with its comments blanked (line count kept), so a comment never reads as learner text. */
export function withoutComments(source: string): string {
  let out = "";
  let i = 0;
  let quote: string | null = null;
  while (i < source.length) {
    const ch = source[i];
    if (quote) {
      out += ch;
      if (ch === "\\") {
        out += source[i + 1] ?? "";
        i += 2;
        continue;
      }
      if (ch === quote) quote = null;
      i += 1;
      continue;
    }
    if (ch === '"' || ch === "'" || ch === "`") {
      quote = ch;
      out += ch;
      i += 1;
      continue;
    }
    if (ch === "/" && source[i + 1] === "/" && source[i - 1] !== ":") {
      while (i < source.length && source[i] !== "\n") i += 1;
      continue;
    }
    if (ch === "/" && source[i + 1] === "*") {
      const end = source.indexOf("*/", i + 2);
      const body = source.slice(i, end < 0 ? source.length : end + 2);
      out += body.replace(/[^\n]/g, " ");
      i += body.length;
      continue;
    }
    out += ch;
    i += 1;
  }
  return out;
}

/** What a learner can read in a file: its word-like string literals (not class names or imports) and its JSX text. */
export function learnerText(source: string): Array<{ line: number; text: string }> {
  const code = withoutComments(source);
  const lineAt = (offset: number) => code.slice(0, offset).split("\n").length;
  const out: Array<{ line: number; text: string }> = [];
  for (const match of code.matchAll(/"((?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*)'|`((?:[^`\\]|\\.)*)`/g)) {
    const text = (match[1] ?? match[2] ?? match[3] ?? "").replace(/\$\{[^}]*\}/g, " ");
    const before = code.slice(Math.max(0, (match.index ?? 0) - 24), match.index);
    if (/className[=:]\s*\{?\s*$|classList\.\w+\(\s*$|from\s*$|import\(\s*$|data-[\w-]+[=:]\s*$/.test(before)) continue;
    // Words a learner reads: two words or more, or a capitalised label; a key or an id is neither.
    if ((text.match(/[A-Za-z]{2,}/g) ?? []).length < 2 && !/^[A-Z]/.test(text)) continue;
    // A snake_case key ("probe_question") or a CSS selector ("[data-desk-window] [data-rendered-extraction]") is code.
    if (/^[a-z0-9]+(?:_[a-z0-9]+)+$/.test(text.trim()) || /^\s*\[data-|^\s*data-[\w-]+\s*$/.test(text)) continue;
    out.push({ line: lineAt(match.index ?? 0), text });
  }
  // JSX text: between a tag's end and the next tag (an arrow's `=>` or a generic's `<T>` is not one).
  for (const match of code.matchAll(/(?<![=-])>([^<>{}]*[A-Za-z][^<>{}]*)(?=<[/A-Za-z]|\{)/g)) {
    // A type's closing `>` followed by more type is code, not text.
    if (/\[\]|\):|=>|\b(?:const|return|function)\b/.test(match[1])) continue;
    // A comparison or a chain between two expressions is code too ("> 0 && render?.extractionId ? ("), and so is a
    // type's `>;` running on into the next declaration's comment (an apostrophe in JSX text can hide that comment
    // from the blanking above).
    if (/&&|\|\||\?\.|!==|===/.test(match[1]) || /^\s*;|\/\*|\*\//.test(match[1])) continue;
    out.push({ line: lineAt(match.index ?? 0), text: match[1] });
  }
  // ...and the words after an expression, up to the closing tag ("{n}c</kbd> carry “{line}”</button>").
  for (const match of code.matchAll(/\}([^<>{}\n;=()]*[A-Za-z][^<>{}\n;=()]*)(?=<\/)/g)) {
    out.push({ line: lineAt(match.index ?? 0), text: match[1] });
  }
  return out;
}

