// The no-help line is one component for both holds (a later check, an exam item): its sentence says what is off and
// when it comes back, meets the glossary's deny-list, and is the server's own refusal text word for word
// (exam_material.HELD_REFUSALS), so a refused help request and the screen never say different things.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { SRC, learnerText } from "../fixtures/learnerText";
import { findJargon } from "../copy/denyList";
import { HELD_GRADING_UNAVAILABLE, HELD_NOTICE, heldNoticeLine } from "../copy/heldNotice";
import { HeldNotice } from "./HeldNotice";

afterEach(cleanup);

describe("HeldNotice", () => {
  it.each(["check", "exam"] as const)("says what is off and when it comes back (%s)", (kind) => {
    render(<HeldNotice kind={kind} />);
    const notice = screen.getByTestId("held-notice");
    expect(notice.textContent).toBe(HELD_NOTICE[kind]);
    expect(notice.textContent).toMatch(/no hints, tutor or worked help\. Help comes back once you/);
    expect(notice.getAttribute("data-kind")).toBe(kind);
  });

  it("is absent for an item nothing holds", () => {
    expect(heldNoticeLine(null)).toBeNull();
    expect(heldNoticeLine({ kind: "check" })).toBe(HELD_NOTICE.check);
  });

  it("meets the glossary's deny-list", () => {
    for (const file of ["copy/heldNotice.ts", "components/HeldNotice.tsx"]) {
      for (const { text } of learnerText(readFileSync(join(SRC, file), "utf8"))) {
        expect(findJargon(text)).toEqual([]);
      }
    }
    for (const sentence of [...Object.values(HELD_NOTICE), HELD_GRADING_UNAVAILABLE]) expect(findJargon(sentence)).toEqual([]);
  });

  it("is the server's refusal word for word", () => {
    const server = readFileSync(join(SRC, "..", "..", "..", "src", "learnloop", "content", "sources", "exam_material.py"), "utf8");
    for (const sentence of [...Object.values(HELD_NOTICE), HELD_GRADING_UNAVAILABLE]) expect(server).toContain(`"${sentence}"`);
  });
});
