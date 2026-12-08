// Teacher TE2 (spec_teacher_v1 §11.5, §11.8, §19): Today's lesson card.
//
// Each open lesson shows as "Continue your lesson on X", with "Close it" beside it (the lesson closes as
// stopped and its later checks are set, as any close does; nothing closes a lesson on a timer). Below, a quiet
// "Learn something new" opens the lesson start, where the learner types what they want to learn. Rendered only
// while the sidecar says TE2 serves (`teacher.te2`), so with the switch off Today is exactly what it was.
//
// Lessons LS3 (spec_lesson_steps_background_v1 §5.5): a lesson the learner started that never opened (LearnLoop closed
// while it was being set up, before the lesson existed) is listed from the lesson outbox, vault-wide, with "Start it
// again" (the same request id: it opens once, under the id minted for it) and "Discard". Plain words; LS8 restyles.
import { useEffect, useState } from "react";
import { api } from "../../api/client";
import type { LessonPendingInputDto, LessonTurnInput, OpenLessonDto } from "../../api/dto";
import { getCommandError } from "../../errors";
import { COLOR, FONT_MONO } from "../../components/term";
import type { LessonEntry } from "../LessonScreen";
import { newRequestId } from "../lessonRecovery";

export function ContinueLessonCard({
  onStartLesson,
  onError,
}: {
  onStartLesson: (entry: LessonEntry) => void;
  onError: (message: string) => void;
}) {
  const [lessons, setLessons] = useState<OpenLessonDto[]>([]);
  const [openings, setOpenings] = useState<LessonPendingInputDto[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api.lessonOpenLessons()
      .then((result) => { if (!cancelled) setLessons(result.lessons ?? []); })
      // Optional: a failed read shows no card and never blocks Today.
      .catch(() => undefined);
    void Promise.resolve()
      .then(() => api.lessonPendingInputs({}))
      .then((found) => {
        if (cancelled || !found) return;
        setOpenings((found.inputs ?? []).filter((input) => input.action === "open" && !input.lessonExists));
      })
      .catch(() => undefined);
    return () => { cancelled = true; };
  }, []);

  async function discardOpening(opening: LessonPendingInputDto) {
    setBusy(true);
    try {
      await api.lessonInputRelease({ requestId: opening.requestId });
      setOpenings((current) => current.filter((entry) => entry.requestId !== opening.requestId));
    } catch (error) {
      onError(getCommandError(error)?.message ?? String(error));
    } finally {
      setBusy(false);
    }
  }

  async function closeLesson(lesson: OpenLessonDto) {
    setBusy(true);
    try {
      // Lessons LS3: Close from Today carries its request id (no revision: a control action), so the outbox records it
      // exactly and a lost answer can be asked again.
      await api.lessonTurn({ action: "close", lessonId: lesson.lessonId, requestId: newRequestId() });
      setLessons((current) => current.filter((entry) => entry.lessonId !== lesson.lessonId));
    } catch (error) {
      onError(getCommandError(error)?.message ?? String(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Your lessons" data-testid="continue-lesson-card"
             style={{ margin: "0 18px 10px", padding: "10px 12px", border: `1px solid ${COLOR.border}`,
                      background: COLOR.bgElev, fontFamily: FONT_MONO, fontSize: 13 }}>
      {lessons.map((lesson) => (
        <div key={lesson.lessonId} data-testid="continue-lesson" style={{ display: "flex", flexWrap: "wrap", gap: 8,
                                                                         alignItems: "center", marginBottom: 6 }}>
          <span style={{ color: COLOR.text }}>Continue your lesson on <strong>{lesson.title}</strong></span>
          <button type="button" disabled={busy} onClick={() => onStartLesson({ kind: "resume", lessonId: lesson.lessonId })}>
            Continue
          </button>
          <button type="button" disabled={busy} onClick={() => void closeLesson(lesson)}>Close it</button>
        </div>
      ))}
      {openings.map((opening) => (
        <div key={opening.requestId} data-testid="pending-opening" style={{ display: "flex", flexWrap: "wrap", gap: 8,
                                                                           alignItems: "center", marginBottom: 6 }}>
          <span style={{ color: COLOR.text }}>{openingLine(opening)}</span>
          <button type="button" disabled={busy}
                  onClick={() => onStartLesson({ kind: "reopen", input: reopening(opening) })}>
            Start it again
          </button>
          <button type="button" disabled={busy} onClick={() => void discardOpening(opening)}>Discard</button>
        </div>
      ))}
      <button type="button" data-testid="learn-something-new" disabled={busy}
              onClick={() => onStartLesson({ kind: "typed" })}>
        Learn something new
      </button>
    </section>
  );
}

/** What Today says of an opening that never opened: the words the learner typed for it, when there are any. */
export function openingLine(opening: LessonPendingInputDto): string {
  const words = String(opening.payload?.goalText ?? "").trim();
  return words ? `A lesson you started didn’t open: “${words}”` : "A lesson you started didn’t open.";
}

/** The opening as it was sent, under its own request id (the outbox reproduces the same input, so it opens once). */
export function reopening(opening: LessonPendingInputDto): LessonTurnInput {
  const ref = opening.ref as Record<string, unknown>;
  const list = (value: unknown): string[] => (Array.isArray(value) ? value.map(String) : []);
  const selection = ref.selection as { extractionId?: string; spanIds?: string[] } | null | undefined;
  const suggested = ref.origin === "router";
  return {
    action: "open", requestId: opening.requestId,
    entry: ref.entry as LessonTurnInput["entry"],
    learningObjectIds: list(ref.learningObjectIds),
    ...(selection?.extractionId ? { selection: { extractionId: selection.extractionId, spanIds: list(selection.spanIds) } } : {}),
    ...(opening.payload?.goalText ? { goalText: String(opening.payload.goalText) } : {}),
    ...(list(ref.addTopics).length ? { addTopics: list(ref.addTopics) } : {}),
    ...(ref.subjectId ? { subjectId: String(ref.subjectId) } : {}),
    ...(suggested ? { origin: "router_suggestion" as const, suggestionDecisionId: String(ref.originRef ?? ""),
                      lessonId: String(ref.lessonId ?? "") } : {}),
    ...(ref.preferenceId ? { preferenceId: String(ref.preferenceId) } : {}),
    ...(ref.probeEpisodeId ? { probeEpisodeId: String(ref.probeEpisodeId) } : {}),
  };
}
