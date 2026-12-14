import { useCallback, useEffect, useRef, useState } from "react";
import type { AttemptResultDto, CommandError, PracticeItemDetail, ProbeContractDto, SessionSnapshot } from "@desktop/api/dto";
import { MarkdownMath } from "@desktop/render/MarkdownMath";
import { presentedBlocks } from "@desktop/app/presentedBlocks";
import { useAttemptClock } from "@desktop/screens/useAttemptClock";
import { MathLiveEditor } from "@desktop/render/MathLiveEditor";
import { committedAttempt, staleRefusal } from "../api/http";
import { phone, type SubmitInput } from "../api/phone";
import { phoneAttemptType } from "../util/attemptType";
import { newUlid } from "../util/ulid";
import {
  clearQuestionDraft,
  NO_ASSIST,
  phoneClockKey,
  readQuestionDraft,
  rememberPendingSubmit,
  writeQuestionDraft,
  type DraftAssist,
  type SubmitOutcome
} from "../store/sessionCache";
import { RemoteImageAsLink } from "../components/RemoteImageAsLink";
import { PhoneMarkdown } from "../read/PageImage";
import { Sheet } from "../shell/Sheet";
import { WAITING_COPY } from "@desktop/copy/waiting";
import { heldNoticeLine } from "@desktop/copy/heldNotice";
import { Waiting, CAN_LEAVE } from "../components/Waiting";
import { LESSON_REPLY_PRACTICE_LINE } from "@desktop/copy/lessonReplies";
import { phoneLessonReplyView, readingOf, type PhoneLessonReplyReading, type ServedEligibility } from "./lessonReplyLine";
import { useLessonReplyOnReturn } from "./useLessonReplyOnReturn";

/** Plain LaTeX entry with a small bar of common commands; a real math keyboard is later. */
const SYMBOLS = ["$", "^{}", "_{}", "\\frac{}{}", "\\sqrt{}", "\\sum", "\\int", "\\infty", "\\pi", "\\theta", "\\lambda", "\\le", "\\ge", "\\ne", "\\to"];
const DRAFT_DEBOUNCE_MS = 800;

export interface QuestionTarget {
  readonly practiceItemId: string;
  readonly schedulerCandidateId: string | null;
  /** A draft the checkpoint holds for this item. */
  readonly restored?: { answer: string; submissionId: string | null; stuck: boolean; assist: DraftAssist } | null;
  /** The plan presentation this serve is, which the answer binds to. */
  readonly planPresentationId?: string | null;
  /** A randomized check is answered cold. No help is offered, and no label says why. */
  readonly noHelp?: boolean;
}

/** The phone's serve of a plan question also says when it is the day's randomized check (`noHelp`). */
type PhoneItemDetail = PracticeItemDetail & { readonly noHelp?: boolean };

/** The host says the phone answers this probe itself (`phoneAnswers`); otherwise an active
 *  contract waits for the desktop. */
type PhoneProbeContract = ProbeContractDto & { readonly phoneAnswers?: boolean };

/** The desktop's runtime guard (`PracticeScreen.activeProbeContract`): a malformed or incomplete contract never
 *  enables help or an ordinary submit during a probe. */
/** The request's active seconds, left out (so stored as missing) before the clock was opened. */
function activeSecondsField(seconds: number | null): { activeSeconds?: number } {
  return seconds === null ? {} : { activeSeconds: seconds };
}

export function phoneProbe(contract: PhoneProbeContract | null): PhoneProbeContract | null {
  if (!contract || !contract.active || !contract.phoneAnswers) return null;
  const restrictions = contract.restrictions;
  if (
    typeof contract.presentationId !== "string" ||
    !contract.presentationId.trim() ||
    contract.forcedAttemptType !== "diagnostic_probe" ||
    !restrictions ||
    restrictions.hintsDisabled !== true ||
    restrictions.askTutorDisabled !== true ||
    restrictions.workedExampleDisabled !== true ||
    restrictions.answerRevealDisabled !== true ||
    restrictions.feedbackDeferred !== true
  ) {
    throw { code: "probe_contract_incomplete", message: "This check's rules didn't come through. Try again before answering.", retryable: true };
  }
  return contract;
}

/** The probe's cold line on the phone: the desktop's own words (`PracticeScreen`, simple shell). */
export const PROBE_LINE = "Feedback comes when this short check ends · hints are off for now";

/** Into the focused editor at the caret; at the end of the answer if it isn't focused. */
function insertSymbol(symbol: string, append: (text: string) => void): void {
  const editor = document.activeElement;
  const inserted =
    editor instanceof HTMLElement && editor.isContentEditable && typeof document.execCommand === "function"
      ? document.execCommand("insertText", false, symbol)
      : false;
  if (!inserted) append(symbol);
}

export const GRADING_DOWN = "AI grading is unavailable; your answer is saved. Retry later or finish on the desktop.";
/** A submit refused until the learner's OK to use AI: the phone cannot record the OK, so it says where to give it. */
export const WAITING_FOR_OK = `${WAITING_COPY.aiOkOnDesktop} Your answer stays here.`;

/** A refused submit in the learner's words: the host's own message only where no plainer line exists. */
function failureLine(failure: CommandError): string {
  if (failure.code === "grading_fallback_required") return GRADING_DOWN;
  if (failure.code === "waiting_for_ok") return WAITING_FOR_OK;
  return failure.message;
}

/** A skip sent: the host says it did it, the host says it didn't, or no reply says either. */
export type SkipOutcome = "recorded" | "refused" | "unknown";
/** An `unknown` skip, once the checkpoint has been read, if it could be. */
export type SkipSettled = "landed" | "landed_written_since" | "not_landed" | "unreachable";

const SKIP_UNSETTLED: CommandError = {
  code: "desktop_offline",
  message: "The desktop can't be reached, so this skip isn't settled. Your answer stays on this phone.",
  retryable: false
};
const SKIP_LANDED_WRITTEN_SINCE: CommandError = {
  code: "skip_landed",
  message: "That skip went through, and what you wrote since is kept as a new draft.",
  retryable: false
};
const SKIP_NOT_RECORDED: CommandError = {
  code: "skip_not_recorded",
  message: "The skip didn't reach the desktop, and the question is still open.",
  retryable: false
};

/** What this screen opens on: its own copy if it has one, else the checkpoint's draft, else nothing. */
function openedDraft(sessionId: string, target: QuestionTarget) {
  const own = readQuestionDraft(sessionId, target.practiceItemId);
  if (own) return { ...own, schedulerCandidateId: own.schedulerCandidateId ?? target.schedulerCandidateId, own: true };
  const restored = target.restored;
  const assist = restored?.assist ?? NO_ASSIST;
  return {
    answer: restored?.answer ?? "",
    stuck: restored?.stuck ?? false,
    submissionId: restored?.submissionId ?? newUlid(),
    schedulerCandidateId: target.schedulerCandidateId,
    // A plan step names its presentation; a checkpoint's own wins (it is the serve this draft is to).
    assist: target.planPresentationId && !assist.planPresentationId ? { ...assist, planPresentationId: target.planPresentationId } : assist,
    sentInput: null as SubmitInput | null,
    // A key that came with the checkpoint may have a job or an attempt behind it.
    outcome: (restored?.submissionId ? "unknown" : "none") as SubmitOutcome,
    revision: 0,
    skipRevision: null as number | null,
    own: false
  };
}

export function QuestionScreen({
  session,
  target,
  frozen,
  onFeedback,
  onWaiting,
  onDesktopOnly,
  onSkipped,
  onSkipUnknown,
  onBack,
  onBusy,
  onError
}: {
  session: SessionSnapshot;
  target: QuestionTarget;
  /** The session moved to another device: nothing here writes. */
  frozen: boolean;
  onFeedback: (attemptId: string, practiceItemId: string) => void;
  /** The host is already working on this key: wait for it there, not here. */
  onWaiting: (submissionId: string, practiceItemId: string) => void;
  onDesktopOnly: (practiceItemId: string) => void;
  /** A refusal is the App's to report. */
  onSkipped: (practiceItemId: string) => Promise<SkipOutcome>;
  /** Landed, the App has dropped the phone's copy and moved on, unless `writtenSince` says there's more to keep. */
  onSkipUnknown: (practiceItemId: string, writtenSince: () => boolean) => Promise<SkipSettled>;
  onBack: () => void;
  /** A submit or a skip on its way, so the frame's Back waits too. */
  onBusy?: (busy: boolean) => void;
  onError: (error: unknown) => void;
}) {
  const { practiceItemId } = target;
  const sessionId = session.sessionId;
  const [opened] = useState(() => openedDraft(session.sessionId, target));
  // The help this draft has had: an item's own hint revealed here adds to it.
  const [assist, setAssist] = useState<DraftAssist>(opened.assist);
  const assistRef = useRef(assist);
  assistRef.current = assist;
  const [helpOpen, setHelpOpen] = useState(false);
  // A fresh draft after a landed skip answers no offer: that serve's went with the skip.
  const schedulerCandidateId = useRef(opened.schedulerCandidateId);
  const [item, setItem] = useState<PracticeItemDetail | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [probeActive, setProbeActive] = useState(false);
  // The active contract the phone answers itself (cold: no hints, no Ask, no tutor).
  const [probe, setProbe] = useState<PhoneProbeContract | null>(null);
  const [loadRevision, setLoadRevision] = useState(0);
  const [answer, setAnswer] = useState(opened.answer);
  const [stuck, setStuck] = useState(opened.stuck);
  const [submitting, setSubmitting] = useState(false);
  const [skipping, setSkipping] = useState(false);
  const [failure, setFailure] = useState<CommandError | null>(null);
  const submissionId = useRef(opened.submissionId);
  const sentInput = useRef<SubmitInput | null>(opened.sentInput);
  const outcome = useRef<SubmitOutcome>(opened.outcome);
  // A skip on its way ends this draft if it lands: no save may put the draft back meanwhile.
  const skipInFlight = useRef(false);
  const revision = useRef(opened.revision ?? 0);
  // A skip with no reply and no read of the checkpoint since: the revision it was sent at. It may have
  // landed, so no write yet, and landing would discard only that revision.
  const skipRevision = useRef<number | null>(opened.skipRevision ?? null);
  const shownAt = useRef(Date.now());
  // The attempt's active seconds, the desktop's own clock (the router objective's), kept
  // under this draft's session and item so a resumed question carries them. Sent beside `latencySeconds`, never blended.
  const activeClock = useAttemptClock();
  // Its own copy may hold what never reached the checkpoint, or the checkpoint may have moved on to
  // another item since. A request already sent settles that at the submit.
  const dirty = useRef(opened.own && !opened.sentInput);
  const latest = useRef({ answer, stuck, frozen, ready: false });
  // A probe the phone answers keeps its draft as any question does; one waiting for the desktop writes nothing.
  const waitsForDesktop = probeActive && probe === null;
  latest.current = { answer, stuck, frozen, ready: item !== null && !waitsForDesktop };

  // "A new lesson reply covers this": a lesson on the desktop answered after the learner last had it on screen there,
  // and that reply alone makes this answer count as practice (the serve's `lessonReplyLine`, true only when nothing
  // before Submit can reverse it). Ordinary practice only: never a short check, an item an assessment holds,
  // teach-back, a check on your own, or the day's randomized check (answered with no help); the host says the same,
  // and the screen checks anyway. One quiet line, naming no lesson and with no button: the phone opens no lesson, and
  // the way to read it is on the desktop. Read again with the server's two sentences that can name the reply whenever
  // the phone comes back to the foreground (lessonReplyLine.ts).
  const servedEligibility = (item as unknown as { eligibility?: ServedEligibility | null } | null)?.eligibility ?? null;
  const lessonReplyMayShow = item !== null && !probeActive && item.assessmentHold == null
    && item.practiceMode !== "teach_back" && !item.activeFollowupKind && !item.intentCheck?.cold
    && !target.noHelp && !(item as PhoneItemDetail).noHelp;
  const [lessonReplyReading, setLessonReplyReading] = useState<PhoneLessonReplyReading | null>(null);
  // A new serve's answer replaces an earlier re-read.
  useEffect(() => setLessonReplyReading(null), [item]);
  const readLessonReply = useCallback(
    () => phone.lessonReplyLine(practiceItemId, sessionId).then(readingOf),
    [practiceItemId, sessionId]
  );
  const { unknown: lessonReplyUnknown } = useLessonReplyOnReturn(
    lessonReplyMayShow ? readLessonReply : null, setLessonReplyReading, item);
  const lessonReply = phoneLessonReplyView({
    mayShow: lessonReplyMayShow,
    servedLine: item?.lessonReplyLine === true,
    servedCheck: lessonReplyMayShow ? item?.intentCheck ?? null : null,
    servedEligibility,
    reading: lessonReplyReading,
    unknown: lessonReplyUnknown
  });

  const busy = submitting || skipping;
  useEffect(() => {
    onBusy?.(busy);
  }, [busy, onBusy]);
  // Gone from the screen, it holds nothing back.
  useEffect(() => () => onBusy?.(false), [onBusy]);

  /** The phone's copy of all this, written as it changes. */
  function remember(next: { answer?: string; stuck?: boolean } = {}) {
    writeQuestionDraft({
      sessionId,
      practiceItemId,
      answer: next.answer ?? latest.current.answer,
      stuck: next.stuck ?? latest.current.stuck,
      submissionId: submissionId.current,
      schedulerCandidateId: schedulerCandidateId.current,
      assist: assistRef.current,
      sentInput: sentInput.current,
      outcome: outcome.current,
      revision: revision.current,
      skipRevision: skipRevision.current
    });
  }

  useEffect(() => {
    let cancelled = false;
    setLoadError(null);
    // The serve, and the serve event: committing a presentation is what the desktop's screen does
    // too. Only an inactive contract means ordinary practice.
    Promise.all([phone.getPracticeItem(practiceItemId, sessionId), phone.getProbeContract(practiceItemId, sessionId)])
      .then(([detail, contract]) => {
        if (cancelled) return;
        const answered = phoneProbe(contract as PhoneProbeContract);
        setItem(detail);
        setProbeActive(Boolean(contract.active));
        setProbe(answered);
        shownAt.current = Date.now();
        activeClock.open(phoneClockKey(sessionId, practiceItemId));
      })
      .catch((error: CommandError) => {
        if (cancelled) return;
        // A single-use question served on the desktop (or not yet the phone's to open) is the
        // desktop's, as an item the phone can't show is: Next goes on past it.
        if (error.code === "desktop_only" || error.code === "generated_probe_closed" || error.code === "generated_probe_reserved") {
          onDesktopOnly(practiceItemId);
          return;
        }
        onError(error);
        // A stale app: the connection line says so and offers Reload; Try again and Back stay.
        setLoadError(staleRefusal(error) ? "" : error.message);
      });
    return () => {
      cancelled = true;
    };
    // One load per item and per retry.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [practiceItemId, sessionId, loadRevision]);

  const saveDraft = useCallback(async () => {
    if (!dirty.current || skipInFlight.current || skipRevision.current !== null || latest.current.frozen || !latest.current.ready) return;
    dirty.current = false;
    const assist = assistRef.current;
    try {
      await phone.saveDraft({
        sessionId,
        practiceItemId,
        answerMd: latest.current.answer,
        submissionId: submissionId.current,
        schedulerCandidateId: schedulerCandidateId.current,
        // Each save replaces the count, and the flags live under the key they were set with.
        hintsUsed: assist.hintsUsed,
        ...(assist.planPresentationId ? { planPresentationId: assist.planPresentationId } : {}),
        ...(assist.firstHintProgress ? { firstHintProgress: assist.firstHintProgress } : {}),
        ...(assist.hintSeen ? { hintSeen: true } : {}),
        ...(assist.pageSeen ? { pageSeen: true } : {}),
        ...(latest.current.stuck ? { declaredStuck: true } : {})
      });
    } catch (error) {
      dirty.current = true;
      throw error;
    }
  }, [practiceItemId, sessionId]);

  useEffect(() => {
    if (!item || waitsForDesktop) return undefined;
    const timer = window.setTimeout(() => void saveWhenSettled().catch(onError), DRAFT_DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [answer, stuck, assist, item, waitsForDesktop, saveDraft]);

  // Leaving the screen is no reason to lose the last 800 ms of typing.
  const flushOnLeave = useRef(() => undefined as void);
  flushOnLeave.current = () => void saveDraft().catch(onError);
  useEffect(() => () => flushOnLeave.current(), []);

  function edit(next: string) {
    setFailure(null);
    dirty.current = true;
    revision.current += 1;
    setAnswer(next);
    remember({ answer: next });
  }

  /**
   * The item's next own hint. The sheet said what it changes before this (◌ with help);
   * the count rides on the draft and the submit as the desktop's does, and the reveal row is telemetry
   * the screen never waits on (`practice.record_hint_reveal`, which the server refuses in a probe).
   */
  function revealHint() {
    const current = assistRef.current;
    const index = current.hintsUsed;
    const next: DraftAssist = {
      ...current,
      hintsUsed: index + 1,
      hintSeen: true,
      firstHintProgress: current.firstHintProgress ?? (latest.current.answer.trim() ? "draft_started" : "no_draft")
    };
    assistRef.current = next;
    setAssist(next);
    dirty.current = true;
    revision.current += 1;
    remember();
    void phone
      .recordHintReveal({
        sessionId, practiceItemId, submissionId: submissionId.current, authoredIndex: index,
        answerMd: latest.current.answer, revealedAt: new Date().toISOString()
      })
      .catch(() => undefined);
  }

  /** Reads the checkpoint for a skip with no reply. Unreachable, the question stays and nothing is written. */
  async function settleSkip(): Promise<SkipSettled> {
    const sentAt = skipRevision.current ?? revision.current;
    const settled = await onSkipUnknown(practiceItemId, () => revision.current !== sentAt);
    if (settled === "unreachable") {
      skipRevision.current = sentAt;
      remember();
      setFailure(SKIP_UNSETTLED);
    } else if (settled === "not_landed") {
      skipRevision.current = null;
      remember();
    } else if (settled === "landed_written_since") {
      // The skip took the checkpoint, its key and its offer with it. What's on screen is a new draft.
      skipRevision.current = null;
      submissionId.current = newUlid();
      schedulerCandidateId.current = null;
      sentInput.current = null;
      outcome.current = "none";
      dirty.current = true;
      // A new draft: the skipped attempt's active time is not its.
      activeClock.forget();
      activeClock.open(phoneClockKey(sessionId, practiceItemId));
      remember();
      setFailure(null);
      onError(SKIP_LANDED_WRITTEN_SINCE);
    }
    return settled;
  }

  /** The debounce's save. Past a skip with no reply it asks first, whenever this screen next has cause to write. */
  async function saveWhenSettled(): Promise<void> {
    if (skipRevision.current === null) return saveDraft();
    if (skipInFlight.current) return;
    skipInFlight.current = true;
    const settled = await settleSkip();
    if (settled === "landed") {
      activeClock.forget();
      return;
    }
    skipInFlight.current = false;
    if (settled !== "unreachable") await saveDraft();
  }

  async function finish(attemptId: string, key: string) {
    // What was typed since is not this attempt's, and a flush on the way out would put it back.
    dirty.current = false;
    rememberPendingSubmit(null);
    clearQuestionDraft(sessionId, practiceItemId);
    activeClock.forget();
    await phone.acknowledge(sessionId, practiceItemId, key).catch(() => undefined);
    onFeedback(attemptId, practiceItemId);
  }

  /**
   * The key's last request may have reached the host. Ask before sending anything under it or
   * under another: true means the host had it, and the screen has moved on. This read is the
   * only thing that settles a key: a submit's own error may be the job's end or a refusal that never
   * reached it, and the two look the same from here (a lost response, then host_busy on each retry).
   * An error here sends nothing, and the question stays as it is.
   */
  async function settledByTheHost(): Promise<boolean> {
    const key = submissionId.current;
    const status = await phone.submissionStatus(key);
    if (status.state === "completed") {
      await finish((status.result as AttemptResultDto).attemptId, key);
      return true;
    }
    if (status.state === "recorded" && status.attempt_id) {
      await finish(status.attempt_id, key);
      return true;
    }
    if (status.state === "accepted" || status.state === "running") {
      dirty.current = false;
      onWaiting(key, practiceItemId);
      return true;
    }
    outcome.current = status.state === "failed" ? "failed" : "none";
    remember();
    return false;
  }

  function nextRequest(key: string, currentItem: PracticeItemDetail): SubmitInput {
    // The desktop's count (`answerHints`): the authored reveals and one for the book. What the server
    // counts itself (its own hints, an earlier attempt's help) stays out of it.
    const assist = assistRef.current;
    const hints = assist.hintsUsed + (assist.pageSeen ? 1 : 0);
    if (probe) {
      // A probe's answer consumes its presentation, with no help (the contract offered none).
      return {
        sessionId,
        practiceItemId,
        answerMd: latest.current.answer,
        attemptType: "diagnostic_probe",
        submissionId: key,
        latencySeconds: Math.round((Date.now() - shownAt.current) / 1000),
        ...activeSecondsField(activeClock.seconds()),
        schedulerCandidateId: schedulerCandidateId.current,
        assessmentContractVersionId: currentItem.assessmentContractVersionId,
        hintsUsed: 0,
        authoredHints: 0,
        bookCounted: false,
        probePresentationId: probe.presentationId ?? null,
        ...(assist.planPresentationId ? { planPresentationId: assist.planPresentationId } : {}),
        ...(latest.current.stuck ? { declaredStuck: true } : {})
      };
    }
    return {
      sessionId,
      practiceItemId,
      answerMd: latest.current.answer,
      attemptType: phoneAttemptType(currentItem.attemptTypesAllowed, hints),
      submissionId: key,
      latencySeconds: Math.round((Date.now() - shownAt.current) / 1000),
      ...activeSecondsField(activeClock.seconds()),
      schedulerCandidateId: schedulerCandidateId.current,
      assessmentContractVersionId: currentItem.assessmentContractVersionId,
      hintsUsed: hints,
      authoredHints: assist.hintsUsed,
      bookCounted: assist.pageSeen,
      ...(assist.planPresentationId ? { planPresentationId: assist.planPresentationId } : {}),
      ...(assist.firstHintProgress ? { firstHintProgress: assist.firstHintProgress } : {}),
      ...(latest.current.stuck ? { declaredStuck: true } : {})
    };
  }

  async function submit() {
    if (!item || submitting) return;
    setSubmitting(true);
    setFailure(null);
    let sending = false;
    try {
      if (skipRevision.current !== null) {
        const settled = await settleSkip();
        if (settled === "landed") activeClock.forget();
        if (settled === "landed" || settled === "unreachable") return;
      }
      if (outcome.current === "unknown") {
        if (await settledByTheHost()) return;
        // Whatever it was, the checkpoint gets this draft again before the request goes.
        dirty.current = true;
      }
      const sent = sentInput.current;
      const changed = sent !== null && (sent.answerMd !== latest.current.answer || Boolean(sent.declaredStuck) !== latest.current.stuck);
      if (outcome.current === "failed" && (changed || sent === null)) {
        // That key's job is over and its params are not these, so this is a new request. Short of
        // that, the host compares a retry's params, so a retry resends the same one, field for field.
        submissionId.current = newUlid();
        sentInput.current = null;
        outcome.current = "none";
        dirty.current = true;
      } else if (changed) {
        // Nothing of the old request is on the host, so its key is free. If it still arrives, the
        // new one is a typed conflict and not a second grade.
        sentInput.current = null;
      }
      const key = submissionId.current;
      // The retry key is durable before grading begins, so a dead phone or host recovers this attempt.
      await saveDraft();
      const input = sentInput.current ?? nextRequest(key, item);
      sentInput.current = input;
      outcome.current = "unknown";
      remember();
      sending = true;
      const result: AttemptResultDto = await phone.submitAttempt(input, {
        // A closed or killed app finds its way back from here.
        onAccepted: (job) => rememberPendingSubmit({ jobId: job.jobId, submissionId: key, sessionId, practiceItemId })
      });
      await finish(result.attemptId, key);
    } catch (error) {
      rememberPendingSubmit(null);
      const command = error as CommandError;
      // The outcome stays `unknown`, whatever the error says. A conflict does say one thing: the key
      // belongs to some other request, so resending this one could only conflict again.
      if (sending && command.code === "submission_conflict") {
        sentInput.current = null;
        remember();
      }
      // The attempt is in; only its completion's receipt is missing, and the host goes on trying.
      const committed = committedAttempt(error);
      if (committed) {
        await finish(committed, submissionId.current);
        return;
      }
      // The App's banner says where the session went, and the connection line that this app is
      // stale; this screen has nothing to add.
      if (command.code === "session_moved" || staleRefusal(command)) {
        onError(error);
      } else {
        setFailure(command);
        // A desktop gone away also has to show on the shell; the rest is said here, once.
        if (command.code === "desktop_offline") onError(error);
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function skip() {
    if (skipInFlight.current) return;
    skipInFlight.current = true;
    setSkipping(true);
    let result: SkipOutcome = "refused";
    // Skip again means all of this, so a landed skip discards all of it.
    if (skipRevision.current !== null) skipRevision.current = revision.current;
    let settled: SkipSettled | null = skipRevision.current !== null ? await settleSkip() : null;
    if (settled !== "landed" && settled !== "unreachable") {
      try {
        // A skip forgets the key, and reopening would then mint another over a job that may still land.
        result = outcome.current === "unknown" && (await settledByTheHost()) ? "recorded" : await onSkipped(practiceItemId);
      } catch (error) {
        onError(error);
      }
      if (result === "unknown") {
        // Saving now could put back what a skip that landed cleared, so the checkpoint says first.
        settled = await settleSkip();
        if (settled === "not_landed") onError(SKIP_NOT_RECORDED);
      }
    }
    // Landed, it stays set: the skip ended this draft, and a flush on the way out would put it back.
    if (result === "recorded" || settled === "landed") {
      // The skip ended this attempt: its active time goes with it, and an unmount must not write it back.
      activeClock.forget();
      return;
    }
    skipInFlight.current = false;
    setSkipping(false);
    // The question stays open, so what the skip held back is due now, unless it may still have landed.
    if (settled !== "unreachable") void saveDraft().catch(onError);
  }

  if (loadError !== null) {
    return (
      <div className="screen">
        {loadError ? <p className="bad" role="alert">{loadError}</p> : null}
        <div className="actions">
          <button className="primary block" type="button" onClick={() => setLoadRevision((value) => value + 1)}>Try again</button>
          <div className="row">
            <button className="plain" type="button" onClick={onBack}>Back</button>
          </div>
        </div>
      </div>
    );
  }
  if (!item) return <div className="screen"><Waiting testId="question-wait" line={WAITING_COPY.openingQuestion} /></div>;
  // A serve's honest label when its cold check could not be taken (`queue.eligibility_dto`), its cause worded for the
  // latest answer about a new lesson reply.
  const eligibilityMessage = lessonReply.eligibilityMessage;
  if (waitsForDesktop) {
    // The serve is committed and the check waits on the desktop; no skip is recorded. Only while the
    // phone answers no probe (the host's phone_probes off, or the vault below the tag that opens them to it).
    return (
      <div className="screen">
        <h1>{item.learningObjectTitle}</h1>
        <p className="banner" role="status">This is a diagnostic check. Continue it on the desktop.</p>
        <div className="actions">
          <button className="primary block" type="button" onClick={() => onDesktopOnly(practiceItemId)}>Next</button>
        </div>
      </div>
    );
  }
  // An item's own hints, unless this answer is to be cold (a randomized check, a check on your
  // own, a cold follow-up lane), where help would make it a non-success: none is offered then. The
  // serve itself says so for the randomized check (`noHelp`), so a question restored from a checkpoint
  // (a reload, another device) is as cold as the step that opened it.
  const ownHints = item.hints ?? [];
  // A probe answered here is cold too. Its contract disables hints, Ask, worked examples and the
  // answer; the phone offers none of them (it has no Ask or tutor at all), and the server refuses a hint during it.
  // An item an assessment holds (a later check from a lesson) offers no help at all, and says so in the desktop's own
  // words in place of the Check once banner (whose "help is still here" does not hold for it).
  const held = heldNoticeLine(item.assessmentHold);
  const cold = Boolean(target.noHelp) || Boolean((item as PhoneItemDetail).noHelp) || probe !== null || held !== null;
  const helpOffered = !cold && !item.intentCheck && !item.activeFollowupKind && ownHints.length > 0;
  const revealed = helpOffered ? ownHints.slice(0, Math.min(assist.hintsUsed, ownHints.length)) : [];
  const checkBanner = held ? null : lessonReply.banner ?? (probe?.intentCheck ?? item.intentCheck)?.banner;
  // The symbol bar and Submit sit together in the thumb zone, kept above the
  // keyboard by the shell's visual-viewport inset; the secondary actions wrap beneath.
  return (
    <div className="screen">
      <h1>{item.learningObjectTitle}</h1>
      {probe ? (
        <p className="banner" role="status" data-testid="probe-line">
          {PROBE_LINE}
          {probe.followupWhy ? <span className="dim"> · {probe.followupWhy}</span> : null}
        </p>
      ) : null}
      {held ? <p className="banner" role="note" data-testid="held-notice">{held}</p> : null}
      {checkBanner ? <p className="banner">{checkBanner}</p> : null}
      {eligibilityMessage ? <p className="dim">{eligibilityMessage}</p> : null}
      {lessonReply.line ? <p className="dim" role="note" data-testid="lesson-reply-line">{LESSON_REPLY_PRACTICE_LINE}</p> : null}
      {/* An error hunt's work already in its prompt is shown once (the desktop's rule). */}
      {presentedBlocks(item.presentation.blocks).map((block, index) => (
        <div key={`${block.kind}:${index}`}>
          {block.label ? <div className="dim">{block.label}</div> : null}
          {/* A stored image and a page link render from the host; a remote image stays a link. */}
          <div className="markdown"><PhoneMarkdown value={block.markdown} /></div>
        </div>
      ))}
      {revealed.length ? (
        <section className="banner" aria-label="Hints">
          <p className="dim">◌ with help</p>
          {revealed.map((hint, index) => (
            <div key={index} className="markdown"><MarkdownMath value={hint} components={RemoteImageAsLink} /></div>
          ))}
        </section>
      ) : null}
      {helpOpen ? (
        <Sheet title="A hint" onClose={() => setHelpOpen(false)}>
          {assist.hintsUsed < ownHints.length ? (
            <>
              <p>With a hint, this answer counts as answered with help (◌), not on your own.</p>
              <div className="actions">
                <button className="primary block" type="button" onClick={() => { revealHint(); setHelpOpen(false); }}>Show a hint</button>
              </div>
            </>
          ) : (
            <p className="dim">That's every hint this question has.</p>
          )}
        </Sheet>
      ) : null}
      <MathLiveEditor
        value={answer}
        onChange={edit}
        disabled={submitting || skipping || frozen}
        ariaLabel="Your answer"
        placeholder={stuck ? "Write what you can, or what's confusing you." : "Your answer. $…$ for math."}
      />
      {failure ? (
        <p className="bad" role="alert">{failureLine(failure)}</p>
      ) : null}
      {/* The grading wait in the desktop's words; that the learner can leave is the phone's own true line. */}
      {submitting ? <Waiting testId="grading-wait" line={WAITING_COPY.checkingAnswer} later={`${WAITING_COPY.checkingAnswerLater} ${CAN_LEAVE}`} /> : null}
      {/* A skip rebuilds what comes next on the host, which can take seconds; the buttons are off meanwhile. */}
      {skipping ? <Waiting testId="skip-wait" line={WAITING_COPY.choosingNext} /> : null}
      <div className="actions">
        <div className="symbols" aria-label="Math symbols">
          {SYMBOLS.map((symbol) => (
            <button
              key={symbol}
              type="button"
              disabled={submitting || skipping || frozen}
              // Keep the caret in the editor.
              onPointerDown={(event) => event.preventDefault()}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => insertSymbol(symbol, (text) => edit(latest.current.answer + text))}
            >
              {symbol}
            </button>
          ))}
        </div>
        <button className="primary block" type="button" disabled={submitting || skipping || frozen || (!stuck && !answer.trim())} onClick={() => void submit()}>
          {failure?.retryable ? "Try again" : "Submit"}
        </button>
        <div className="row">
          {stuck ? null : (
            <button className="plain" type="button" disabled={submitting || skipping || frozen} onClick={() => { dirty.current = true; revision.current += 1; setStuck(true); remember({ stuck: true }); }}>I'm stuck</button>
          )}
          {helpOffered ? (
            <button className="plain" type="button" disabled={submitting || skipping || frozen} onClick={() => setHelpOpen(true)}>Hint</button>
          ) : null}
          <button className="plain" type="button" disabled={submitting || skipping || frozen} onClick={() => void skip()}>Skip</button>
          <button className="plain" type="button" disabled={submitting || skipping} onClick={onBack}>Back</button>
        </div>
      </div>
    </div>
  );
}
