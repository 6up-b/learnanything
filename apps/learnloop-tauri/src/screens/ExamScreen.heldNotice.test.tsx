// The exam screen and a later check share one no-help line (HeldNotice): in a sitting it says, in the exam's words,
// that there are no hints, tutor or worked help, and that help comes back once the exam is finished. Answers stay
// final, as before.
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { HELD_NOTICE } from "../copy/heldNotice";
import { ExamScreen } from "./ExamScreen";

const { api } = vi.hoisted(() => ({ api: { startExam: vi.fn(), submitExamAnswer: vi.fn(), finishExam: vi.fn() } }));
vi.mock("../api/client", () => ({ api }));
vi.mock("../render/MathLiveEditor", () => ({
  MathLiveEditor: (props: { value: string; onChange: (value: string) => void }) => (
    <textarea aria-label="answer" value={props.value} onChange={(event) => props.onChange(event.target.value)} />
  )
}));
vi.mock("../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));

beforeEach(() => {
  for (const mock of Object.values(api)) mock.mockReset();
  api.startExam.mockResolvedValue({
    version: 1, sessionId: "ex_1", goalId: "g_1", status: "in_progress", answeredItemIds: [], gradedItemIds: [],
    pendingItemIds: [],
    items: [{ practiceItemId: "pi_1", index: 0, total: 1, prompt: "Find the eigenvalues.", practiceMode: "short_answer",
              presentation: { practiceItemId: "pi_1", blocks: [{ kind: "prompt", markdown: "Find the eigenvalues.", label: null }] } }]
  });
});
afterEach(cleanup);

it("a sitting shows the shared no-help line in the exam's words", async () => {
  render(<ExamScreen goalId="g_1" onExit={vi.fn()} onError={vi.fn()} />);
  const notice = await screen.findByTestId("held-notice");
  expect(notice.textContent).toBe(HELD_NOTICE.exam);
  expect(notice.getAttribute("data-kind")).toBe("exam");
  expect(screen.getByText(/answers are final/)).toBeTruthy();
});
