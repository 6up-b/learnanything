// Instruct hand-off IH3 (spec_instruct_handoff_v1 §6): "Something else would help", on the phone.
//
// One quiet link; it opens in place, never a modal: what the plan could do now in plain words and an optional note.
// What the phone can serve is served (another question, a review, something new, stop). A lesson or a reading it can't
// serve is still kept as the learner's own pick, and the phone says so plainly: it waits on the desktop. The note and
// the choice are what the learner would take, never counted as knowing something.
//
// The caller decides whether the link shows, from the plan it already holds. This never reads the plan: on the phone a read
// at a finished block crosses the boundary and writes its decision (spec_mobile_frontend_v2 §4.5), which is the peek the
// phone was built not to make.
import { useRef, useState } from "react";
import type { SomethingElseOptionDto } from "@desktop/api/dto";
import { WAITING_COPY } from "@desktop/copy/waiting";
import { Waiting } from "../components/Waiting";
import { phone, type PhoneSomethingElseDto } from "../api/phone";
import { newUlid } from "../util/ulid";

export const SOMETHING_ELSE_LINK = "Something else would help";

/** UX-97: said when the lesson the learner picked is no longer offered (the plan's lesson changed since the panel was
 *  read). The options are read again and the note stays as typed; no other lesson is kept in its place. */
export const STALE_LESSON_LINE = "That lesson is no longer offered. Here is what the plan can do now.";

/** Whether a refused choice was a lesson the plan no longer offers (`no_longer_available`, UX-97). */
export function staleLesson(error: unknown): boolean {
  const details = (error as { details?: { reason?: unknown } } | null | undefined)?.details;
  return details?.reason === "no_longer_available";
}

/** What the phone says when a choice was kept but only the desktop serves it. */
export function waitsOnDesktop(kind: string, label: string): string {
  if (kind === "lesson") return `${label} is a lesson, and lessons wait on the desktop. Your choice is saved.`;
  if (kind === "read") return `${label} waits on the desktop. Your choice is saved.`;
  return `${label} waits on the desktop. Your choice is saved.`;
}

export function SomethingElse({
  sessionId,
  surface,
  attemptId = null,
  onServed,
  onAgreed,
  onError
}: {
  sessionId: string | null;
  surface: "phone_feedback" | "phone_today";
  attemptId?: string | null;
  /** The choice was served: the plan's reply (an item opens, or Today shows it). */
  onServed: (reply: PhoneSomethingElseDto) => void;
  /** The plan had already drawn this kind: nothing new was served, so the phone goes on as Next does. */
  onAgreed: () => void;
  onError: (error: unknown) => void;
}) {
  const [open, setOpen] = useState(false);
  const [options, setOptions] = useState<SomethingElseOptionDto[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [saved, setSaved] = useState<string | null>(null);
  const [stale, setStale] = useState(false);
  // The act's own key, kept across a failed send so a retry of that option writes once. Another option is another act.
  const key = useRef<{ kind: string; id: string } | null>(null);
  if (!sessionId) return null;

  async function show() {
    setOpen(true);
    setSaved(null);
    setStale(false);
    key.current = null;
    setOptions(null);
    try {
      const reply = await phone.planSomethingElseOptions(sessionId);
      setOptions(reply.options ?? []);
    } catch (error) {
      setOpen(false);
      onError(error);
    }
  }

  async function choose(option: SomethingElseOptionDto) {
    if (busy) return;
    setBusy(true);
    if (key.current?.kind !== option.kind) key.current = { kind: option.kind, id: newUlid() };
    try {
      const reply = await phone.planSomethingElse({
        sessionId, kind: option.kind, ref: option.ref, surface, attemptId,
        noteMd: note.trim() ? note.trim() : null, preferenceId: key.current.id
      });
      key.current = null;
      setOpen(false);
      setNote("");
      setStale(false);
      const outcome = reply.preference?.outcome;
      if (outcome === "waits_on_desktop") setSaved(waitsOnDesktop(option.kind, option.label));
      else if (outcome === "agreed") onAgreed();
      else onServed(reply);
    } catch (error) {
      if (option.kind === "lesson" && staleLesson(error)) {
        // UX-97: nothing was kept; the panel stays open on what the plan can do now, the note as typed.
        key.current = null;
        setStale(true);
        setOptions(null);
        try {
          const reply = await phone.planSomethingElseOptions(sessionId);
          setOptions(reply.options ?? []);
        } catch (reread) {
          setOpen(false);
          onError(reread);
        }
        return;
      }
      onError(error);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div data-testid="something-else">
      {saved ? <p className="dim" role="status" data-testid="something-else-saved">{saved}</p> : null}
      {!open ? (
        <div className="row">
          <button className="plain" type="button" data-testid="something-else-link" onClick={() => void show()}>
            {SOMETHING_ELSE_LINK}
          </button>
        </div>
      ) : (
        <section aria-label="What would help" data-testid="something-else-panel">
          <p>What would help right now?</p>
          {stale ? <p className="dim" role="status" data-testid="something-else-stale">{STALE_LESSON_LINE}</p> : null}
          {options === null ? <Waiting testId="options-wait" line={WAITING_COPY.lookingAtOptions} /> : null}
          {options !== null && options.length === 0 ? (
            <p className="dim" data-testid="something-else-none">Nothing else is available right now.</p>
          ) : null}
          <div className="chips">
            {(options ?? []).map((option) => (
              <button key={option.kind} className="plain" type="button" data-testid={`something-else-option-${option.kind}`}
                      disabled={busy} onClick={() => void choose(option)}>
                {option.label}
                {option.servable ? "" : " (on the desktop)"}
              </button>
            ))}
          </div>
          <label htmlFor="something-else-note">Anything you'd like us to know? (optional)</label>
          <textarea id="something-else-note" rows={2} value={note} maxLength={4000} onChange={(event) => setNote(event.target.value)} />
          <p className="dim">This is only what you'd like to do next. It isn't counted as knowing something.</p>
          <div className="row">
            <button className="plain" type="button" disabled={busy} onClick={() => setOpen(false)}>Never mind</button>
          </div>
        </section>
      )}
    </div>
  );
}
