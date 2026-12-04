// One no-help presentation for an item an assessment holds: an exam item in its sitting, and a lesson's later check
// from the day it is served until it is answered (owner, 2026-12-03: a later check is held as an exam item is). The
// server says which (`assessmentHold.kind`, and the same words on a refused help request); the desktop's HeldNotice
// and the phone's practice screen both show these sentences where the help would be. A pure module: the phone reads it
// through `@desktop`.

/** What holds the item: an exam, or a lesson's later check. */
export type AssessmentHoldKind = "check" | "exam";

/** The server's DTO field on a held item's detail. */
export interface AssessmentHoldDto {
  readonly kind: AssessmentHoldKind;
}

/** One plain sentence: what is off, and when it comes back. */
export const HELD_NOTICE: Readonly<Record<AssessmentHoldKind, string>> = {
  check: "This is a check: no hints, tutor or worked help. Help comes back once you answer.",
  exam: "This is an exam: no hints, tutor or worked help. Help comes back once you finish it."
};

/** A held item's answer that could not be graded now: kept in its draft and sent again, never self-graded (the
 * server's own words, exam_material.HELD_GRADING_UNAVAILABLE). */
export const HELD_GRADING_UNAVAILABLE = "Grading isn't available right now. Your answer is kept: send it again in a little while.";

/** The sentence for a hold, or null for an item nothing holds. */
export function heldNoticeLine(hold: AssessmentHoldDto | null | undefined): string | null {
  return hold ? HELD_NOTICE[hold.kind] : null;
}
