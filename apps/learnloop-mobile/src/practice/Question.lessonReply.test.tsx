// The question screen's "a new lesson reply covers this" line on the phone: one quiet line, naming no lesson and with
// no button, shown only where no reworded server sentence already says it; the server's banner, the withdrawn
// check's message and the line read again together when the phone comes back to the foreground, through a read that
// serves nothing; nothing affirmative while that read is on its way or after it fails; and an answer counts only for
// the serve it was asked for.
import { afterEach } from "vitest";
import { findJargon } from "@desktop/copy/denyList";
import { LESSON_REPLY_PRACTICE_LINE, PRACTICE_CONSEQUENCE_ONLY, WITHDRAWN_CONSEQUENCE_ONLY } from "@desktop/copy/lessonReplies";
import type { LessonReplyLineDto } from "@desktop/api/dto";
import {
  answers, beginSession, called, describe, expect, fireEvent, installFakeHost, it, item, screen, vi, waitFor, type Call
} from "../test/fakeHost";
import { phone } from "../api/phone";

installFakeHost();
afterEach(() => vi.restoreAllMocks());

// The server's own sentences (src/learnloop/intent/checks.py, src/learnloop/serve_eligibility.py,
// src/learnloop_sidecar/lesson_reply_line.py).
const PRACTICE_BANNER = "Practice: you've seen this answer, so this one is practice, not your check on your own. Your check comes back later.";
const LESSON_REPLY_BANNER = "Practice: a new lesson reply covers this, so this one is practice, not your check on your own. Your check comes back later.";
const ANSWER_SHOWN = "Practice: you've seen this answer, so this question no longer counts as a check.";
const LESSON_REPLY_WITHDRAWN = "Practice: a new lesson reply covers this, so this question no longer counts as a check.";

const reading = (line: boolean, extra: Partial<LessonReplyLineDto> = {}): LessonReplyLineDto => ({
  lessonReplyLine: line, practiceBanner: null, withdrawnMessage: line ? LESSON_REPLY_WITHDRAWN : ANSWER_SHOWN, readFailed: false, ...extra
});
const checkOnce = (banner: string) => ({ kind: "check_once", commitmentId: "c1", cold: false, banner });
const withdrawn = (message: string) => ({ verdict: "withdrawn", reason: "cold_check_answer_shown", message, checkDueAt: null });

async function openQuestion(served: Record<string, unknown>) {
  answers.get_practice_item = (call: Call) => ({ ...item(String(call.params.practiceItemId)), ...served });
  await beginSession();
  fireEvent.click(screen.getByRole("button", { name: /^Next: Topic i1/ }));
  await screen.findByText("Define it.");
}

const line = () => screen.queryByTestId("lesson-reply-line");
/** The next task, as a browser delivers each event of a return in its own task. */
const nextTask = () => new Promise((resolve) => setTimeout(resolve, 0));
/** The phone goes away and comes back: the page hides, then shows again (a visibility change) and gets the focus, each
 *  in its own task, as a real return delivers them. */
async function back() {
  window.dispatchEvent(new Event("blur"));
  await nextTask();
  document.dispatchEvent(new Event("visibilitychange"));
  await nextTask();
  window.dispatchEvent(new Event("focus"));
  await nextTask();
}

/** The next `count` re-reads, each answered (or failed) when the test says. */
function pendingReads(count = 1) {
  const settle: Array<{ done: (value: LessonReplyLineDto) => void; fail: (error: unknown) => void }> = [];
  const spy = vi.spyOn(phone, "lessonReplyLine");
  for (let index = 0; index < count; index += 1) {
    spy.mockReturnValueOnce(new Promise((done, fail) => { settle.push({ done, fail }); }));
  }
  return { spy, answer: (index: number, value: LessonReplyLineDto) => settle[index].done(value), fail: (index: number) => settle[index].fail({ code: "desktop_offline", message: "x", retryable: true }) };
}

describe("a new lesson reply on the phone's question screen", () => {
  it("the question line has no name and no button and is read again on foreground", async () => {
    await openQuestion({ lessonReplyLine: true });
    const shown = line();
    expect(shown?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE);
    expect(shown?.querySelector("button, a")).toBeNull();
    // No lesson is named: the line's words are the shared sentence, nothing else.
    expect(shown?.textContent).not.toMatch(/Topic|lesson on/);
    expect(findJargon(shown?.textContent ?? "")).toEqual([]);
    // Nothing is asked until the phone comes back.
    expect(called("practice.lesson_reply_line")).toEqual([]);
    // Back from the desktop, where the learner read the reply: read again, and the line goes.
    answers["practice.lesson_reply_line"] = reading(false);
    await back();
    await waitFor(() => expect(called("practice.lesson_reply_line")).toHaveLength(1));
    expect(called("practice.lesson_reply_line")[0].params).toEqual({ practiceItemId: "i1", sessionId: "s1" });
    await waitFor(() => expect(line()).toBeNull());
    // The re-read serves nothing: the question was served once.
    expect(called("get_practice_item")).toHaveLength(1);
  });

  it("a reply that became new while the phone was away makes the line appear on return", async () => {
    await openQuestion({ lessonReplyLine: false });
    expect(line()).toBeNull();
    answers["practice.lesson_reply_line"] = reading(true);
    await back();
    await waitFor(() => expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE));
  });

  it("one return is one read; a later return while it is on its way gets one more after it", async () => {
    await openQuestion({ lessonReplyLine: false });
    const reads = pendingReads(3);
    // The visibility change and the focus of one return, in separate tasks: one read, and none after it.
    await back();
    reads.answer(0, reading(true));
    await waitFor(() => expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE));
    await nextTask();
    expect(reads.spy).toHaveBeenCalledTimes(1);
    // A stray focus with no departure before it is not a return either.
    window.dispatchEvent(new Event("focus"));
    await nextTask();
    expect(reads.spy).toHaveBeenCalledTimes(1);
    // Away and back: a read. Away and back again while it is on its way: one more after it.
    await back();
    expect(reads.spy).toHaveBeenCalledTimes(2);
    await back();
    reads.answer(1, reading(true));
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(3));
    // The second answer may predate the later return: nothing affirmative until the read after it.
    expect(line()).toBeNull();
    reads.answer(2, reading(true));
    await waitFor(() => expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE));
    expect(reads.spy).toHaveBeenCalledTimes(3);
  });

  it("says nothing while the read is on its way, and through failed reads until one succeeds", async () => {
    await openQuestion({ lessonReplyLine: true });
    expect(line()).not.toBeNull();
    const reads = pendingReads(2);
    await back();
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(1));
    expect(line()).toBeNull();
    // The transport fails: still nothing.
    reads.fail(0);
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(line()).toBeNull();
    // The host says it could not read it: not an answer, still nothing.
    await back();
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(2));
    reads.answer(1, reading(false, { readFailed: true }));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(line()).toBeNull();
    // A read that succeeds decides again.
    answers["practice.lesson_reply_line"] = reading(true);
    await back();
    await waitFor(() => expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE));
  });

  it("under the reworded Check once banner there is no second line, and banner and line refresh together", async () => {
    await openQuestion({ lessonReplyLine: true, intentCheck: checkOnce(LESSON_REPLY_BANNER) });
    expect(screen.getByText(LESSON_REPLY_BANNER)).toBeTruthy();
    expect(line()).toBeNull();
    // While the re-read is on its way, the banner keeps only its consequence.
    const reads = pendingReads();
    await back();
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(1));
    expect(screen.getByText(PRACTICE_CONSEQUENCE_ONLY)).toBeTruthy();
    expect(screen.queryByText(LESSON_REPLY_BANNER)).toBeNull();
    // The reply is no longer new: the cause goes back to today's words.
    reads.answer(0, reading(false, { practiceBanner: PRACTICE_BANNER }));
    await waitFor(() => expect(screen.getByText(PRACTICE_BANNER)).toBeTruthy());
    expect(line()).toBeNull();
    // It became new again: reworded, and still no second line.
    answers["practice.lesson_reply_line"] = reading(true, { practiceBanner: LESSON_REPLY_BANNER });
    await back();
    await waitFor(() => expect(screen.getByText(LESSON_REPLY_BANNER)).toBeTruthy());
    expect(line()).toBeNull();
  });

  it("a Check once answered or ended elsewhere keeps only that this one is practice, promising no later check", async () => {
    await openQuestion({ lessonReplyLine: false, intentCheck: checkOnce(PRACTICE_BANNER) });
    expect(screen.getByText(PRACTICE_BANNER)).toBeTruthy();
    answers["practice.lesson_reply_line"] = reading(false, { practiceBanner: null });
    await back();
    await waitFor(() => expect(screen.getByText(PRACTICE_CONSEQUENCE_ONLY)).toBeTruthy());
    expect(screen.queryByText(PRACTICE_BANNER)).toBeNull();
    expect(document.body.textContent).not.toMatch(/comes back later/);
    // A new reply now covers it: the consequence names no reply, so the quiet line says it.
    answers["practice.lesson_reply_line"] = reading(true, { practiceBanner: null });
    await back();
    await waitFor(() => expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE));
    expect(screen.getByText(PRACTICE_CONSEQUENCE_ONLY)).toBeTruthy();
    expect(findJargon(PRACTICE_CONSEQUENCE_ONLY)).toEqual([]);
  });

  it("under the reworded withdrawn check's message there is no second line, and message and line refresh together", async () => {
    await openQuestion({ lessonReplyLine: true, eligibility: withdrawn(LESSON_REPLY_WITHDRAWN) });
    expect(screen.getByText(LESSON_REPLY_WITHDRAWN)).toBeTruthy();
    expect(line()).toBeNull();
    const reads = pendingReads();
    await back();
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(1));
    expect(screen.getByText(WITHDRAWN_CONSEQUENCE_ONLY)).toBeTruthy();
    expect(screen.queryByText(LESSON_REPLY_WITHDRAWN)).toBeNull();
    reads.answer(0, reading(false));
    await waitFor(() => expect(screen.getByText(ANSWER_SHOWN)).toBeTruthy());
    expect(line()).toBeNull();
    answers["practice.lesson_reply_line"] = reading(true);
    await back();
    await waitFor(() => expect(screen.getByText(LESSON_REPLY_WITHDRAWN)).toBeTruthy());
    expect(line()).toBeNull();
    expect(findJargon(WITHDRAWN_CONSEQUENCE_ONLY)).toEqual([]);
  });

  it("another eligibility message is left as served, and the quiet line still shows beside it", async () => {
    const other = { verdict: "practice", reason: "cold_check_attempted_since", message: "Practice for now." };
    await openQuestion({ lessonReplyLine: true, eligibility: other });
    expect(screen.getByText("Practice for now.")).toBeTruthy();
    expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE);
  });

  it.each([
    ["an item an assessment holds", { assessmentHold: { kind: "check" } }],
    ["the day's randomized check", { noHelp: true }],
    ["a check on your own", { activeFollowupKind: "cold_retry" }],
    ["a cold Check once", { intentCheck: { kind: "check_once", commitmentId: "c1", cold: true, banner: "A check on your own." } }],
    ["teach-back", { practiceMode: "teach_back" }]
  ])("no line and no re-read on %s", async (_name, served) => {
    await openQuestion({ lessonReplyLine: true, ...served });
    expect(line()).toBeNull();
    answers["practice.lesson_reply_line"] = reading(true);
    await back();
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(called("practice.lesson_reply_line")).toEqual([]);
    expect(line()).toBeNull();
  });

  it("no line and no re-read on a short check the phone answers", async () => {
    answers.get_probe_contract = {
      version: 1, active: true, phoneAnswers: true, presentationId: "pres_1", forcedAttemptType: "diagnostic_probe",
      restrictions: { hintsDisabled: true, askTutorDisabled: true, workedExampleDisabled: true, answerRevealDisabled: true, feedbackDeferred: true }
    };
    await openQuestion({ lessonReplyLine: true });
    expect(screen.getByTestId("probe-line")).toBeTruthy();
    expect(line()).toBeNull();
    answers["practice.lesson_reply_line"] = reading(true);
    await back();
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(called("practice.lesson_reply_line")).toEqual([]);
    expect(line()).toBeNull();
  });

  it("a failed read is one request, not a burst of retries; the next return reads again", async () => {
    await openQuestion({ lessonReplyLine: true });
    answers["practice.lesson_reply_line"] = { status: 503, body: { ok: false, error: { code: "desktop_offline", message: "x", retryable: true } } };
    await back();
    await new Promise((resolve) => setTimeout(resolve, 1200));
    expect(called("practice.lesson_reply_line")).toHaveLength(1);
    expect(line()).toBeNull();
    answers["practice.lesson_reply_line"] = reading(true);
    await back();
    await waitFor(() => expect(line()?.textContent).toBe(LESSON_REPLY_PRACTICE_LINE));
    expect(called("practice.lesson_reply_line")).toHaveLength(2);
  });

  it("an answer asked for an earlier serve is dropped", async () => {
    await openQuestion({ lessonReplyLine: false });
    const reads = pendingReads();
    await back();
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(1));
    // The learner leaves and opens the question again: a new serve, which says no.
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    fireEvent.click(await screen.findByRole("button", { name: /^Next: Topic i1/ }));
    await waitFor(() => expect(called("get_practice_item")).toHaveLength(2));
    await screen.findByText("Define it.");
    // The earlier read now answers yes: it describes the earlier serve, so nothing is said.
    reads.answer(0, reading(true));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(line()).toBeNull();
  });
});
