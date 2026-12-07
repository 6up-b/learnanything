// "Teach me this" on the phone's feedback after a miss (the owner's Q5 of Dec 6): the phone serves no lesson, so the
// request is logged as the learner's own request (the options named with this answer, so the lesson is its topic) and
// the phone says, in today's words, that lessons wait on the desktop. It shows only where the plan offers a lesson on
// this topic (read when the feedback opens: lessons switched off, or no lesson on it, show nothing).
import { useEffect, useRef, useState } from "react";
import type { SomethingElseOptionDto } from "@desktop/api/dto";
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
  const [lesson, setLesson] = useState<SomethingElseOptionDto | null>(null);
  // The act's own key, kept across a failed send so a retry writes once.
  const key = useRef<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    phone.planSomethingElseOptions(sessionId, attemptId)
      .then((offered) => {
        if (cancelled || !offered.enabled) return;
        setLesson((offered.options ?? []).find((option) => option.kind === "lesson"
          && option.ref === `lesson_offer:${learningObjectId}`) ?? null);
      })
      .catch(() => undefined);
    return () => { cancelled = true; };
  }, [sessionId, attemptId, learningObjectId]);

  async function ask() {
    if (busy || !lesson) return;
    setBusy(true);
    try {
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
  if (!lesson) return null;
  return (
    <button className="plain" type="button" data-testid="teach-me" disabled={busy} onClick={() => void ask()}>
      {TEACH_ME_LABEL}
    </button>
  );
}
