// A later check from a lesson, held as an exam item is (owner, 2026-12-03): the phone shows the desktop's one no-help
// line (copy/heldNotice) where its Check once banner would be, and offers no Hint, whatever hints the item had.
import { HELD_GRADING_UNAVAILABLE, HELD_NOTICE } from "@desktop/copy/heldNotice";
import {
  answers, beginSession, called, describe, expect, fireEvent, getAnswers, installFakeHost, it, item, screen, type Call
} from "../test/fakeHost";

installFakeHost();

const BANNER = "A check on your own. Help is still here — using it makes this practice with help.";

describe("a held check on the phone", () => {
  it("keeps its answer and key for an automatic retry after grader unavailability", async () => {
    answers.get_practice_item = { ...item(), assessmentHold: { kind: "check" }, expectedAnswer: null, rubric: null };
    const error = { code: "grading_unavailable_held", message: HELD_GRADING_UNAVAILABLE, retryable: true };
    answers.submit_attempt = { status: 409, body: { ok: false, error } };
    await beginSession();
    fireEvent.click(screen.getByRole("button", { name: /^Next: Topic i1/ }));
    await screen.findByText("Define it.");
    const editor = screen.getByRole("textbox", { name: "Your answer" });
    editor.textContent = "My kept answer";
    fireEvent.input(editor);
    fireEvent.click(screen.getByRole("button", { name: "Submit" }));
    await screen.findByText(error.message);
    expect(editor.textContent).toBe("My kept answer");
    const first = called("submit_attempt")[0].params;
    getAnswers[`/api/v1/submissions/${String(first.submissionId)}`] = { state: "failed", error };
    answers.submit_attempt = { attemptId: "a1", practiceItemId: "i1" };
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await screen.findByText("3 / 4");
    expect(called("submit_attempt")[1].params).toEqual(first);
    expect(first.selfGrade).toBeUndefined();
    expect(called("record_self_grade_disclosure")).toEqual([]);
  });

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
