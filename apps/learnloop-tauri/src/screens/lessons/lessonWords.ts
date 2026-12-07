// Small words a lesson's place in time and in its plan is said with, shared by Today's line and the Lessons place.
import type { LessonStepDto } from "../../api/dto";

/** Where a lesson is in its plan, from the outline's positions, by the sidecar's own rule (teacher.service.lesson_step):
 *  the current node, else the first not reached, else the last; null before a plan. */
export function stepOfPlan(plan: ReadonlyArray<{ position: string }>): LessonStepDto | null {
  if (plan.length === 0) return null;
  for (const wanted of ["current", "upcoming"]) {
    const index = plan.findIndex((node) => node.position === wanted);
    if (index >= 0) return { at: index + 1, of: plan.length };
  }
  return { at: plan.length, of: plan.length };
}

/** "step 2 of 3": where the lesson is, never what is done. */
export function stepWords(step: LessonStepDto | null | undefined): string | null {
  return step ? `step ${step.at} of ${step.of}` : null;
}

/** "today", "yesterday", or "Dec 1" (with the year when it is not this year's), on the learner's own clock. */
export function dayWords(iso: string | null | undefined, now: Date = new Date()): string | null {
  if (!iso) return null;
  const when = new Date(iso);
  if (Number.isNaN(when.getTime())) return null;
  const midnight = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
  const days = Math.round((midnight(now) - midnight(when)) / 86_400_000);
  if (days === 0) return "today";
  if (days === 1) return "yesterday";
  const month = when.toLocaleDateString("en-US", { month: "short" });
  return when.getFullYear() === now.getFullYear() ? `${month} ${when.getDate()}` : `${month} ${when.getDate()}, ${when.getFullYear()}`;
}
