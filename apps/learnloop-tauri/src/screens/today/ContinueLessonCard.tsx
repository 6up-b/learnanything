// Today's lesson card.
//
// Each open lesson shows as "Continue your lesson on X", with "Close it" beside it (the lesson closes as
// stopped and its later checks are set, as any close does; nothing closes a lesson on a timer). A lesson that
// answered after the learner last had it on screen says "Your lesson on X has a new reply" with "Read it": the same
// button as Continue under a name that says why to open it now (opening a lesson is its ordinary flow, so it does
// exactly what Continue does). That reply already counts as help on its topic, so reading it before practising there
// is the learner's choice to make. Never for a lesson a begun check holds (the server says no, and its title is
// neutral then): a prompt to read it could turn that check into practice. The list is read again when a lesson over
// Today closes, after that lesson screen's last activity is delivered, and when the window comes back, so the row
// goes once the reply has been on screen (app/useReadAgainOnReturn.ts). From a return until a read succeeds (and
// after a failed one) the rows stay as they were but say only Continue: whether the reply is still new, and whether
// a check begun meanwhile holds the lesson, is not known then. Below, a quiet
// "Learn something new" opens the lesson start, where the learner types what they want to learn. Rendered only
// while the sidecar serves `teacher.te2`, so with the switch off Today shows none of it.
//
// A lesson the learner started that never opened is listed from the
// lesson outbox, vault-wide, by where it stands: still being set up in another window (said so, nothing offered, read
// again until it settles); stopped before it existed (LearnLoop closed meanwhile): "Start it again" under the same
// request id, which opens it once under the id minted for it, and "Discard"; refused (its words kept for copying, and
// "Discard"; a new start is a new request). Plain words.
import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import type { LessonPendingInputDto, LessonTurnInput, OpenLessonDto } from "../../api/dto";
import { getCommandError } from "../../errors";
import { COLOR, FONT_MONO } from "../../components/term";
import { DIAGNOSIS_POLL_MS } from "../../components/DiagnosisCard";
import type { LessonEntry } from "../LessonScreen";
import { newRequestId } from "../lessonRecovery";
import { useReadAgainOnReturn } from "../../app/useReadAgainOnReturn";
import { NEW_REPLY_LEAD, NEW_REPLY_TAIL, READ_IT } from "../../copy/lessonReplies";

/** Whether Today says the lesson has a new reply: only when the server says so, and never for a held lesson. */
export function saysNewReply(lesson: Pick<OpenLessonDto, "newReply" | "held">): boolean {
  return lesson.newReply === true && !lesson.held;
}

export function ContinueLessonCard({
  onStartLesson,
  onError,
  lessonOpen = false,
}: {
  onStartLesson: (entry: LessonEntry) => void;
  onError: (message: string) => void;
  /** A lesson is open over Today: the list is read again when it closes. */
  lessonOpen?: boolean;
}) {
  const [lessons, setLessons] = useState<OpenLessonDto[]>([]);
  const [openings, setOpenings] = useState<LessonPendingInputDto[]>([]);
  const [busy, setBusy] = useState(false);
  const [readAgain, setReadAgain] = useState(0);

  // Optional: a first read that fails shows no rows and never blocks Today; a later one that fails keeps the rows
  // and holds back "new reply" until a read succeeds.
  const readLessons = useCallback(() => api.lessonOpenLessons(), []);
  const showLessons = useCallback((result: { lessons: OpenLessonDto[] }) => setLessons(result.lessons ?? []), []);
  const { unknown } = useReadAgainOnReturn(readLessons, showLessons, { lessonOpen, onMount: true });
  const newReply = (lesson: OpenLessonDto) => !unknown && saysNewReply(lesson);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;
    void Promise.resolve()
      .then(() => api.lessonPendingInputs({}))
      .then((found) => {
        if (cancelled || !found) return;
        const listed = (found.inputs ?? []).filter((input) => input.action === "open" && !input.lessonExists);
        setOpenings(listed);
        // One still being set up elsewhere is read again until it settles (opened, stopped or refused).
        if (listed.some((input) => input.running)) {
          timer = window.setTimeout(() => setReadAgain((count) => count + 1), DIAGNOSIS_POLL_MS);
        }
      })
      .catch(() => undefined);
    return () => { cancelled = true; if (timer !== undefined) window.clearTimeout(timer); };
  }, [readAgain]);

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
      // Close from Today carries its request id (no revision: a control action), so the outbox records it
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
          {newReply(lesson) ? (
            <span style={{ color: COLOR.text }} data-new-reply="true">
              {NEW_REPLY_LEAD} <strong>{lesson.title}</strong> {NEW_REPLY_TAIL}
            </span>
          ) : (
            <span style={{ color: COLOR.text }}>Continue your lesson on <strong>{lesson.title}</strong></span>
          )}
          <button type="button" disabled={busy} onClick={() => onStartLesson({ kind: "resume", lessonId: lesson.lessonId })}>
            {newReply(lesson) ? READ_IT : "Continue"}
          </button>
          <button type="button" disabled={busy} onClick={() => void closeLesson(lesson)}>Close it</button>
        </div>
      ))}
      {openings.map((opening) => (
        <div key={opening.requestId} data-testid="pending-opening" data-state={openingState(opening)}
             style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center", marginBottom: 6 }}>
          <span style={{ color: COLOR.text, userSelect: "text" }}>{openingLine(opening)}</span>
          {openingState(opening) === "stopped" ? (
            <button type="button" disabled={busy}
                    onClick={() => onStartLesson({ kind: "reopen", input: reopening(opening) })}>
              Start it again
            </button>
          ) : null}
          {openingState(opening) !== "running" ? (
            <button type="button" disabled={busy} onClick={() => void discardOpening(opening)}>Discard</button>
          ) : null}
        </div>
      ))}
      <button type="button" data-testid="learn-something-new" disabled={busy}
              onClick={() => onStartLesson({ kind: "typed" })}>
        Learn something new
      </button>
    </section>
  );
}

/** Where an opening that never opened stands: being set up in another window, stopped before it existed (it can be
 *  started again under its own id), or refused (its words kept for copying). */
export function openingState(opening: LessonPendingInputDto): "running" | "stopped" | "refused" {
  if (opening.state === "returned") return "refused";
  return opening.running ? "running" : "stopped";
}

/** What Today says of an opening that never opened, by where it stands, with the words the learner typed for it. */
export function openingLine(opening: LessonPendingInputDto): string {
  const words = String(opening.payload?.goalText ?? "").trim();
  const quoted = words ? `: “${words}”` : "";
  const state = openingState(opening);
  if (state === "running") return `A lesson you started is still being set up in another LearnLoop window${quoted}`;
  if (state === "refused") return `A lesson you started couldn’t open${quoted}. Start a new one to try again.`;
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
