// "Teach me this ▸" while the plan serves: a request through IH3's ledger naming this answer, so the lesson option is its
// topic and the lesson opens with the request; directly without a plan session, where the plan offers no lesson on this
// topic (never another topic) or where the request can't be logged. Server-shaped replies.
import { afterEach, expect, it, vi } from "vitest";
import type { SomethingElseChosenDto, SomethingElseOptionsDto } from "../../api/dto";
import { teachMeRoute } from "./teachMe";

const { api } = vi.hoisted(() => ({ api: { planSomethingElseOptions: vi.fn(), planSomethingElse: vi.fn() } }));
vi.mock("../../api/client", () => ({ api }));

afterEach(() => { vi.clearAllMocks(); });

const ASK = { sessionId: "sess1", attemptId: "att_1", learningObjectId: "lo_eigen", title: "Eigenvalues" };
const DIRECT = { kind: "direct", entry: { kind: "open", entry: "learning_object", learningObjectIds: ["lo_eigen"], title: "Eigenvalues" } };
const LESSON = { kind: "lesson", ref: "lesson_offer:lo_eigen", label: "Learn Eigenvalues", minutes: 15, propensity: null,
                 plansPick: false, servable: true, why: null, reason: null } as const;
const OPTIONS = (options: SomethingElseOptionsDto["options"]): SomethingElseOptionsDto =>
  ({ version: 1, enabled: true, drawn: false, decisionId: null, device: "desktop", options } as SomethingElseOptionsDto);
const CHOSEN = {
  version: 1, enabled: true, plan: null, step: null,
  preference: { id: "pref_1", outcome: "lesson", kind: "lesson", ref: "lesson_offer:lo_eigen", servedDecisionId: "d1",
                replayed: false, lesson: { learningObjectIds: ["lo_eigen"], title: "Eigenvalues" } }
} as unknown as SomethingElseChosenDto;

it("while the plan serves, asks through the ledger naming this answer and chooses its own topic's lesson", async () => {
  api.planSomethingElseOptions.mockResolvedValue(OPTIONS([LESSON]));
  api.planSomethingElse.mockResolvedValue(CHOSEN);
  const route = await teachMeRoute(ASK);
  expect(api.planSomethingElseOptions).toHaveBeenCalledWith("sess1", "att_1");
  expect(api.planSomethingElse).toHaveBeenCalledWith(expect.objectContaining({
    kind: "lesson", ref: "lesson_offer:lo_eigen", surface: "feedback", attemptId: "att_1", sessionId: "sess1"
  }));
  expect(api.planSomethingElse.mock.calls[0][0].preferenceId).toBeTruthy();
  expect(route).toEqual({ kind: "request", chosen: CHOSEN });
});

it("opens directly without a plan session, asking nothing", async () => {
  expect(await teachMeRoute({ ...ASK, sessionId: null })).toEqual(DIRECT);
  expect(api.planSomethingElseOptions).not.toHaveBeenCalled();
});

it("opens this topic directly when the plan's lesson is another topic (an older sidecar), never that one", async () => {
  api.planSomethingElseOptions.mockResolvedValue(OPTIONS([{ ...LESSON, ref: "lesson_offer:lo_relu", label: "Learn ReLU" }]));
  expect(await teachMeRoute(ASK)).toEqual(DIRECT);
  expect(api.planSomethingElse).not.toHaveBeenCalled();
});

it("opens directly when the plan is off or the request can't be logged", async () => {
  api.planSomethingElseOptions.mockResolvedValue({ version: 1, enabled: false });
  expect(await teachMeRoute(ASK)).toEqual(DIRECT);
  api.planSomethingElseOptions.mockResolvedValue(OPTIONS([LESSON]));
  api.planSomethingElse.mockRejectedValue(new Error("no_longer_available"));
  expect(await teachMeRoute(ASK)).toEqual(DIRECT);
  api.planSomethingElseOptions.mockRejectedValue(new Error("sidecar down"));
  expect(await teachMeRoute(ASK)).toEqual(DIRECT);
});
