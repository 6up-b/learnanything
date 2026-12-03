// A later check from a lesson, held as an exam item is (owner, 2026-12-03): the phone shows the desktop's one no-help
// line (copy/heldNotice) where its Check once banner would be, and offers no Hint, whatever hints the item had.
import { HELD_NOTICE } from "@desktop/copy/heldNotice";
import {
  answers, beginSession, describe, expect, fireEvent, installFakeHost, it, item, screen, type Call
} from "../test/fakeHost";

installFakeHost();

const BANNER = "A check on your own. Help is still here — using it makes this practice with help.";

describe("a held check on the phone", () => {
  it("shows the shared no-help line and no Hint", async () => {
    answers.get_practice_item = (call: Call) => ({
      ...item(String(call.params.practiceItemId)), hints: ["Look at the diagonal."],
      assessmentHold: { kind: "check" }, intentCheck: { kind: "check_once", banner: BANNER }
    });
    await beginSession();
    fireEvent.click(screen.getByRole("button", { name: /^Next: Topic i1/ }));
    await screen.findByText("Define it.");
    expect(screen.getByText(HELD_NOTICE.check)).toBeTruthy();
    expect(screen.queryByText(BANNER)).toBeNull();
    expect(screen.queryByRole("button", { name: "Hint" })).toBeNull();
  });

  it("an ordinary Check once keeps its banner", async () => {
    answers.get_practice_item = (call: Call) => ({
      ...item(String(call.params.practiceItemId)), intentCheck: { kind: "check_once", banner: BANNER }
    });
    await beginSession();
    fireEvent.click(screen.getByRole("button", { name: /^Next: Topic i1/ }));
    await screen.findByText("Define it.");
    expect(screen.getByText(BANNER)).toBeTruthy();
    expect(screen.queryByText(HELD_NOTICE.check)).toBeNull();
  });
});
