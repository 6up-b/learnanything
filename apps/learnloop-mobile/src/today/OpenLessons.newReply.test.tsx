// The phone's Today line for a lesson that answered after the learner last had it on the desktop's screen: it says so
// and where to read it, with no button and nothing for a held lesson; and it is never said from an answer that may no
// longer hold (while the line is read again, after a read fails, or from a cache older than the screen).
import { findJargon } from "@desktop/copy/denyList";
import { lessonNewReplyOnDesktopLine } from "@desktop/copy/lessonReplies";
import type { PhoneOpenLessonDto } from "@desktop/api/dto";
import { useLayoutEffect } from "react";
import { afterEach } from "vitest";
import { answers, called, cleanup, describe, expect, installFakeHost, it, render, screen, vi, waitFor } from "../test/fakeHost";
import { phone } from "../api/phone";
import { HELD_LESSON_LINE, OpenLessonsOnDesktop } from "./OpenLessons";

installFakeHost();
// Each test installs its own pending reads.
afterEach(() => vi.restoreAllMocks());

const NEW = { title: "Dot product", held: false, newReply: true };
const OPENED = { title: "Dot product", held: false, newReply: false };
const CONTINUE = "Your lesson on Dot product is open · continue it on your desktop.";

const nextTask = () => new Promise((resolve) => setTimeout(resolve, 0));
/** The phone goes away and comes back: hidden, then shown (a visibility change) and focused, each in its own task. */
async function back() {
  window.dispatchEvent(new Event("blur"));
  await nextTask();
  document.dispatchEvent(new Event("visibilitychange"));
  await nextTask();
  window.dispatchEvent(new Event("focus"));
  await nextTask();
}

/** The next `count` reads of the open lessons, each answered when the test says. */
function pendingReads(count = 1) {
  const answers: Array<(value: { lessons: PhoneOpenLessonDto[] }) => void> = [];
  const spy = vi.spyOn(phone, "lessonOpenLessons");
  for (let index = 0; index < count; index += 1) {
    spy.mockReturnValueOnce(new Promise((done) => { answers.push(done); }));
  }
  return { spy, answer: (index: number, lessons: PhoneOpenLessonDto[]) => answers[index]({ lessons }) };
}

describe("a lesson with a new reply, on the phone's Today", () => {
  it("a new reply says read it on your desktop", async () => {
    answers["lesson.open_lessons"] = { version: 1, lessons: [NEW] };
    render(<OpenLessonsOnDesktop />);
    const line = await screen.findByTestId("open-lesson");
    expect(line.textContent).toBe("Your lesson on Dot product has a new reply · read it on your desktop.");
    expect(line.textContent).toBe(lessonNewReplyOnDesktopLine("Dot product"));
    expect(line.dataset.newReply).toBe("true");
    expect(line.querySelector("strong")?.textContent).toBe("Dot product");
    // The phone opens no lesson: no button, no link.
    expect(line.querySelector("button, a")).toBeNull();
    expect(findJargon(line.textContent ?? "")).toEqual([]);
  });

  it("a reply already had on the desktop's screen, or one that cannot be judged, keeps the ordinary line", async () => {
    answers["lesson.open_lessons"] = { version: 1, lessons: [OPENED, { title: "Eigenvalues", held: false }] };
    render(<OpenLessonsOnDesktop />);
    await waitFor(() => expect(screen.getAllByTestId("open-lesson")).toHaveLength(2));
    const [opened, older] = screen.getAllByTestId("open-lesson");
    expect(opened.textContent).toBe(CONTINUE);
    // An older host sends no flag: nothing is claimed.
    expect(older.textContent).toBe("Your lesson on Eigenvalues is open · continue it on your desktop.");
    expect(screen.queryByText(/new reply/)).toBeNull();
  });

  it("held or being read again keeps the neutral line", async () => {
    // A held lesson: the host names nothing and sends no flag; a stray one beside `held` is not trusted either.
    answers["lesson.open_lessons"] = { version: 1, lessons: [{ title: null, held: true, newReply: false }, { title: "Dot product", held: true, newReply: true }] };
    render(<OpenLessonsOnDesktop />);
    await waitFor(() => expect(screen.getAllByTestId("open-lesson")).toHaveLength(2));
    for (const line of screen.getAllByTestId("open-lesson")) {
      expect(line.textContent).toBe(HELD_LESSON_LINE);
      expect(line.dataset.held).toBe("true");
    }
    cleanup();

    // Being read again on the way back to the foreground: neutral until the new answer lands, then that answer.
    answers["lesson.open_lessons"] = { version: 1, lessons: [NEW] };
    render(<OpenLessonsOnDesktop />);
    expect((await screen.findByTestId("open-lesson")).dataset.newReply).toBe("true");
    const reread = pendingReads();
    await back();
    await waitFor(() => expect(reread.spy).toHaveBeenCalled());
    expect(screen.getByTestId("open-lesson").textContent).toBe(HELD_LESSON_LINE);
    expect(screen.queryByText(/new reply/)).toBeNull();
    reread.answer(0, [OPENED]);
    await waitFor(() => expect(screen.getByTestId("open-lesson").textContent).toBe(CONTINUE));
  });

  it("a failed read again says nothing, until a read succeeds", async () => {
    answers["lesson.open_lessons"] = { version: 1, lessons: [NEW] };
    render(<OpenLessonsOnDesktop />);
    expect((await screen.findByTestId("open-lesson")).dataset.newReply).toBe("true");
    answers["lesson.open_lessons"] = { status: 500, body: { ok: false, error: { code: "internal", message: "broke", retryable: false } } };
    await back();
    await waitFor(() => expect(called("lesson.open_lessons")).toHaveLength(2));
    await waitFor(() => expect(screen.queryByTestId("open-lesson")).toBeNull());
    expect(screen.queryByText(/new reply/)).toBeNull();
    answers["lesson.open_lessons"] = { version: 1, lessons: [OPENED] };
    await back();
    await waitFor(() => expect(screen.getByTestId("open-lesson").textContent).toBe(CONTINUE));
  });

  it("an answer read before a later return is not shown: the read after it decides", async () => {
    answers["lesson.open_lessons"] = { version: 1, lessons: [OPENED] };
    render(<OpenLessonsOnDesktop />);
    expect((await screen.findByTestId("open-lesson")).textContent).toBe(CONTINUE);
    const reads = pendingReads(2);
    // One return (its visibility change and focus in separate tasks): one read.
    await back();
    expect(reads.spy).toHaveBeenCalledTimes(1);
    // Away and back again while that read is on its way (a reply read on the desktop meanwhile): one more read
    // follows it.
    await back();
    reads.answer(0, [NEW]);
    await waitFor(() => expect(reads.spy).toHaveBeenCalledTimes(2));
    // The first answer predates the second return: still neutral, never "new reply".
    expect(screen.getByTestId("open-lesson").textContent).toBe(HELD_LESSON_LINE);
    reads.answer(1, [OPENED]);
    await waitFor(() => expect(screen.getByTestId("open-lesson").textContent).toBe(CONTINUE));
    expect(screen.queryByText(/new reply/)).toBeNull();
  });

  it("Today shown again says nothing it cannot stand behind from its first render, before any effect runs", async () => {
    answers["lesson.open_lessons"] = { version: 1, lessons: [NEW] };
    render(<OpenLessonsOnDesktop />);
    expect((await screen.findByTestId("open-lesson")).dataset.newReply).toBe("true");
    cleanup();
    // What the first commit puts on screen, seen from a layout effect: after the DOM is written, before the passive
    // effects that start the read.
    const painted: string[] = [];
    function FirstPaint() {
      useLayoutEffect(() => {
        painted.push(document.body.textContent ?? "");
      }, []);
      return null;
    }
    const reread = pendingReads();
    render(<><OpenLessonsOnDesktop /><FirstPaint /></>);
    expect(painted).toHaveLength(1);
    expect(painted[0]).toContain(HELD_LESSON_LINE);
    expect(painted[0]).not.toMatch(/new reply|Dot product/);
    reread.answer(0, [NEW]);
    await waitFor(() => expect(screen.getByTestId("open-lesson").dataset.newReply).toBe("true"));
  });

  it("Today shown again over a cached answer reads it again first, once, and says nothing new meanwhile", async () => {
    answers["lesson.open_lessons"] = { version: 1, lessons: [NEW] };
    render(<OpenLessonsOnDesktop />);
    expect((await screen.findByTestId("open-lesson")).dataset.newReply).toBe("true");
    cleanup();
    const reread = pendingReads();
    render(<OpenLessonsOnDesktop />);
    await waitFor(() => expect(reread.spy).toHaveBeenCalledTimes(1));
    expect(screen.getByTestId("open-lesson").textContent).toBe(HELD_LESSON_LINE);
    reread.answer(0, [OPENED]);
    await waitFor(() => expect(screen.getByTestId("open-lesson").textContent).toBe(CONTINUE));
    expect(reread.spy).toHaveBeenCalledTimes(1);
  });
});
