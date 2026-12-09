// The Read list (UX audit part 4, the phone re-walk): a "Continue reading" row above the books appeared once a book
// had been read on this phone and pushed every book down by one row, so a tap aimed by where the list had been opened
// another book (phone-r4b #86); and a title that is a web address ran off the screen with a sideways scrollbar (#51).
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { answers, App, describe, expect, fireEvent, installFakeHost, it, render, screen, within } from "../test/fakeHost";
import { rememberPlace } from "./readerCache";

installFakeHost();

const BOOKS = [
  { sourceId: "src0", title: "https://example.invalid/a/very/long/address/that/has/no/spaces/in/it", extractionId: "ext0", readerEnabled: true },
  { sourceId: "src1", title: "Linear Algebra Done Right", extractionId: "ext1", readerEnabled: true, subjectTitle: "Algebra" },
  { sourceId: "src2", title: "Probability", extractionId: "ext2", readerEnabled: true }
];

async function readList(): Promise<HTMLElement[]> {
  answers.get_source_library = { sources: BOOKS };
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Read" }));
  const list = await screen.findByRole("list", { name: "Your books" });
  return within(list).getAllByRole("button");
}

describe("the Read list", () => {
  it("marks the book last read here in its own row, so no row moves when there is one", async () => {
    rememberPlace({ extractionId: "ext1", sectionId: "u1", spanId: null, title: "Linear Algebra Done Right", sourceId: "src1" });
    const rows = await readList();
    expect(rows).toHaveLength(BOOKS.length);
    expect(rows.map((row) => row.textContent)).toEqual([
      BOOKS[0].title, "Continue reading · Linear Algebra Done Right · Algebra", "Probability"
    ]);
    // Nothing above the list takes a row's place.
    expect(screen.getAllByRole("button", { name: /Continue reading/ })).toEqual([rows[1]]);
  });

  it("with no book read here, the same rows in the same places", async () => {
    const rows = await readList();
    expect(rows.map((row) => row.textContent)).toEqual([BOOKS[0].title, "Linear Algebra Done Right · Algebra", "Probability"]);
    expect(screen.queryByRole("button", { name: /Continue reading/ })).toBeNull();
  });

  it("a title with no spaces wraps inside its row instead of running off the screen", () => {
    const css = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "..", "styles.css"), "utf8");
    const rule = css.match(/\n\.list button \{([^}]*)\}/)?.[1] ?? "";
    expect(rule).toMatch(/overflow-wrap:\s*anywhere/);
  });
});
