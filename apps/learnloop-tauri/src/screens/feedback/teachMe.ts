// "Teach me this ▸" on feedback: a lesson on the answer's own topic, the learner's own start.
//
// While the plan serves, it is a request through IH3's ledger: the options are read naming this answer, so their lesson
// option is its topic, and that option is chosen; the lesson then opens with the request (its brief reads this miss).
// Without a plan session, where the plan offers no lesson on this topic, or where the request can't be logged, the
// lesson opens directly, as the check's "Teach me this" does: being taught never waits on the ledger, and a lesson on
// another topic is never opened in its place.
import { api } from "../../api/client";
import type { SomethingElseChosenDto } from "../../api/dto";
import type { LessonEntry } from "../LessonScreen";
import { newKey } from "../today/SomethingElse";

export type TeachMeRoute =
  | { kind: "request"; chosen: SomethingElseChosenDto }
  | { kind: "direct"; entry: LessonEntry };

export async function teachMeRoute({ sessionId, attemptId, learningObjectId, title }: {
  /** The plan's session while it serves, else null. */
  sessionId: string | null;
  attemptId: string;
  learningObjectId: string;
  title: string;
}): Promise<TeachMeRoute> {
  const direct: TeachMeRoute = { kind: "direct", entry: { kind: "open", entry: "learning_object",
                                                         learningObjectIds: [learningObjectId], title } };
  if (!sessionId) return direct;
  try {
    const offered = await api.planSomethingElseOptions(sessionId, attemptId);
    const lesson = offered.enabled
      ? (offered.options ?? []).find((option) => option.kind === "lesson" && option.ref === `lesson_offer:${learningObjectId}`)
      : undefined;
    if (!lesson) return direct;
    const chosen = await api.planSomethingElse({ kind: "lesson", ref: lesson.ref, surface: "feedback", attemptId, sessionId,
                                                 preferenceId: newKey() });
    return { kind: "request", chosen };
  } catch {
    return direct;
  }
}
