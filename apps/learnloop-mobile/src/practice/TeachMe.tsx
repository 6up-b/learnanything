// "Teach me this" on the phone's feedback after a miss (the owner's Q5 of Dec 6): the phone serves no lesson, so the
// request is logged as the learner's own pick (IH3's ledger, the options named with this answer, so the lesson is its
// topic) and the phone says, in today's words, that lessons wait on the desktop. Where the plan offers no lesson on
// this topic, nothing is logged, and the phone says only where lessons are.
import { useRef, useState } from "react";
import { phone } from "../api/phone";
import { newUlid } from "../util/ulid";
import { waitsOnDesktop } from "./SomethingElse";

export const TEACH_ME_LABEL = "Teach me this";

export function TeachMeOnPhone({ sessionId, attemptId, learningObjectId, title, onError }: {
  sessionId: string;
  attemptId: string;
  learningObjectId: string;
  title: string;
  onError: (error: unknown) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [said, setSaid] = useState<string | null>(null);
  // The act's own key, kept across a failed send so a retry writes once.
  const key = useRef<string | null>(null);

  async function ask() {
    if (busy) return;
    setBusy(true);
    try {
      const offered = await phone.planSomethingElseOptions(sessionId, attemptId);
      const lesson = (offered.options ?? []).find((option) => option.kind === "lesson" && option.ref === `lesson_offer:${learningObjectId}`);
      if (!lesson) {
        setSaid(`${title} is a lesson, and lessons wait on the desktop.`);
        return;
      }
      key.current = key.current ?? newUlid();
      await phone.planSomethingElse({ sessionId, kind: "lesson", ref: lesson.ref, surface: "phone_feedback", attemptId,
                                      preferenceId: key.current });
      key.current = null;
      setSaid(waitsOnDesktop("lesson", title));
    } catch (error) {
      onError(error);
    } finally {
      setBusy(false);
    }
  }

  if (said) return <p className="dim" role="status" data-testid="teach-me-saved">{said}</p>;
  return (
    <button className="plain" type="button" data-testid="teach-me" disabled={busy} onClick={() => void ask()}>
      {TEACH_ME_LABEL}
    </button>
  );
}
