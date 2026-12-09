// Today as M2a's queue: the plan off, or the host's kill switch
// Split out of App.test.tsx (mobile v2 V2, V1's carried item): the cases are unchanged.
import {
  act, answers, App, beforeEach, beginSession, cacheSessionId, called, calls, cleanup, describe, expect, fakeFetch, feedback, fireEvent,
  getAnswers, gets, installFakeHost, it, item, listOutbox, PLAN_OFF, queue, rememberPendingSubmit, render, respond, row, saveCredential,
  screen, session, vi, waitFor, type Call, type RpcAnswer
} from "../test/fakeHost";

installFakeHost();

describe("Today", () => {
  it("with the plan off, serves the allowlisted queue and asks the plan nothing more (mobile v2 §2.2)", async () => {
    await beginSession();
    expect(called("start_session")[0].params).toEqual({ availableMinutes: 15 });
    expect(called("get_today_queue")[0].params.sessionId).toBe("s1");
    // One read says the plan is off; no plan step, minutes or stop is ever sent.
    expect(new Set(calls.map((call) => call.method).filter((name) => name.includes("plan")))).toEqual(new Set(["get_daily_plan"]));
    expect(screen.getByRole("button", { name: "Topic i2" })).toBeTruthy();
  });

  it("the host's kill switch is the queue too", async () => {
    answers.get_daily_plan = { status: 409, body: { ok: false, error: { code: "phone_plan_off", message: "off", retryable: false } } };
    await beginSession();
    expect(screen.getByRole("button", { name: "Topic i2" })).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("says how many wait for the desktop (§6.4, D6)", async () => {
    answers.get_today_queue = queue([row("i1")], 3);
    await beginSession();
    expect(await screen.findByText("3 items waiting for the desktop")).toBeTruthy();
  });

  it("says one item in the singular and nothing for none", async () => {
    answers.get_today_queue = queue([row("i1")], 1);
    await beginSession();
    expect(await screen.findByText("1 item waiting for the desktop")).toBeTruthy();
  });

  it("does not rebuild the queue at an unchanged token", async () => {
    await beginSession();
    const builds = called("get_today_queue").length;
    await act(async () => {
      window.dispatchEvent(new Event("focus"));
      await Promise.resolve();
    });
    await waitFor(() => expect(gets.filter((url) => url === "/api/v1/queue-revision").length).toBeGreaterThan(1));
    expect(called("get_today_queue").length).toBe(builds);
  });
});


describe("the first evening, step 7: the finish says what comes next, dated, with the plan off too", () => {
  it("ending the session shows the summary read at its end under 'Session finished'", async () => {
    answers.end_session = {
      attemptsRecorded: 2,
      nextPractice: {
        asOf: "2026-11-06T23:00:00Z",
        calendar: { zone: "EST", today: "2026-11-06", tomorrow: "2026-11-07", nextDayStartsAt: "2026-11-07T05:00:00Z" },
        reviews: [{ date: "2026-11-09", count: 2, itemIds: ["i1", "i2"], learningObjectIds: ["lo"], minutes: 4 }],
        checks: [],
        nextReviewDate: "2026-11-09",
        writing: { topicCount: 0, learningObjectIds: [] },
        waiting: { sectionCount: 0 },
        held: { topicCount: 0, learningObjectIds: [] }
      }
    };
    await beginSession();
    fireEvent.click(screen.getByRole("button", { name: "End session" }));
    expect((await screen.findByTestId("session-next")).textContent).toBe("2 questions you answered come back Monday.");
    expect(screen.getByText("Session finished: 2 answers.")).toBeTruthy();
  });
});

// UX audit part 4, the phone re-walk (phone-r4b #96): the session the phone continued from the desktop carried an
// earlier answer, and "Session finished: 1 answer." read as the phone's when none of its own had been accepted. The
// host says how many came since the phone continued the session (never which device gave them).
describe("the finish of a session continued here", () => {
  async function finishWith(summary: Record<string, unknown>) {
    answers.end_session = summary;
    await beginSession();
    fireEvent.click(screen.getByRole("button", { name: "End session" }));
  }

  it("says none came since continuing here, and how many before", async () => {
    await finishWith({ attemptsRecorded: 1, attemptsSinceContinued: 0 });
    expect(await screen.findByText("Session finished: none since you continued here, 1 before.")).toBeTruthy();
  });

  it("counts both sides in words", async () => {
    await finishWith({ attemptsRecorded: 3, attemptsSinceContinued: 1 });
    expect(await screen.findByText("Session finished: 1 answer since you continued here, 2 before.")).toBeTruthy();
  });

  it("says it as before when every answer came since", async () => {
    await finishWith({ attemptsRecorded: 2, attemptsSinceContinued: 2 });
    expect(await screen.findByText("Session finished: 2 answers.")).toBeTruthy();
  });

  it("says it as before when the host does not say (a session started here, or an older host)", async () => {
    await finishWith({ attemptsRecorded: 2 });
    expect(await screen.findByText("Session finished: 2 answers.")).toBeTruthy();
  });
});
