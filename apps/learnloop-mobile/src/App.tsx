// The phone app: the shell of mobile v2 §4.2 (four places, a stack in each, sheets, the URL
// fragment) around M2a's practice, whose logic is unchanged: the same requests with the same
// parameters, the same handoff, the same outbox (spec §6.1, stage V1). What moved is where things
// sit on the screen; `App.test.tsx` and `src/api/contract.test.ts` pin that nothing else did.
import { useCallback, useEffect, useRef, useState } from "react";
import type { AttemptResultDto, CommandError, ScheduledItemDto, SessionSnapshot } from "@desktop/api/dto";
import { invalidate, peek, setQueryData, clear as clearQueries } from "@desktop/api/queryCache";
import { TAG } from "@desktop/api/queryTags";
import { committedAttempt, pollJob, refusedOutright } from "./api/http";
import { phone, type AttemptReaction, type OwnerSnapshot, type PhoneSessionEndDto } from "./api/phone";
import { useVisibleInterval } from "./util/useVisibleInterval";
import { CaptureScreen, settleLastCapture, type LastCapture } from "./capture/CaptureScreen";
import { FeedbackScreen } from "./practice/FeedbackScreen";
import { PairScreen } from "./pair/PairScreen";
import { GRADING_DOWN, QuestionScreen, type QuestionTarget, type SkipOutcome, type SkipSettled } from "./practice/QuestionScreen";
import { ProgressScreen } from "./progress/ProgressScreen";
import { ReadScreen } from "./read/ReadScreen";
import { ReaderScreen, type ReaderTarget } from "./read/ReaderScreen";
import { ConnectionLine } from "./shell/ConnectionLine";
import { markOffline, onReconnect } from "./shell/connection";
import { DbBlockedScreen, useDbBlocked } from "./shell/DbBlocked";
import { DisplaySheet } from "./shell/DisplaySheet";
import { checkFreshness } from "./shell/freshness";
import { parseFragment, TABS, writeFragment, type Tab } from "./shell/navigation";
import { ScreenFrame, type FrameAction } from "./shell/ScreenFrame";
import { Sheet } from "./shell/Sheet";
import { TabBar } from "./shell/TabBar";
import { useVisualViewportInset } from "./shell/viewport";
import { PHONE_QUEUE_LIMIT, queueKey, queueRows, TodayScreen } from "./today/TodayScreen";
import { PlanToday, planKey, planOff } from "./today/PlanToday";
import type { PhonePlanDto } from "./api/phone";
import { newUlid } from "./util/ulid";
import { WAITING_COPY } from "@desktop/copy/waiting";
import { CAN_LEAVE, Waiting } from "./components/Waiting";
import { readCredential, subscribeCredential, type Credential } from "./store/credential";
import { flushOutbox, listOutbox, type FlushStop } from "./store/outbox";
import {
  assistOf,
  cachedSessionId,
  cacheSessionId,
  clearQuestionDraft,
  clearQuestionDrafts,
  pendingSubmit,
  readQuestionDraft,
  rememberPendingSubmit,
  unsentDrafts
} from "./store/sessionCache";

/** A `keep` bound: the desktop's own token poll (`REVISION_POLL_MS`), while Today is on screen. */
const REVISION_POLL_MS = 3000;
/** §7: the outbox is flushed every minute while the app is open. */
const OUTBOX_FLUSH_MS = 60_000;

function useCredential(): Credential | null | undefined {
  const [credential, setCredential] = useState<Credential | null | undefined>(undefined);
  useEffect(() => {
    let cancelled = false;
    const read = () => {
      void readCredential().then((value) => {
        if (!cancelled) setCredential(value);
      });
    };
    read();
    const unsubscribe = subscribeCredential(read);
    return () => {
      cancelled = true;
      unsubscribe();
    };
  }, []);
  return credential;
}

export function App() {
  const credential = useCredential();
  const blocked = useDbBlocked();
  const [waiting, setWaiting] = useState(0);
  useEffect(() => {
    if (credential === null) void listOutbox().then((records) => setWaiting(records.filter((one) => !one.problem).length));
  }, [credential]);
  // An upgrade waiting on another tab: the credential can't be read until it closes (F2).
  if (blocked) return <DbBlockedScreen />;
  if (credential === undefined) return null;
  if (credential === null) {
    return (
      <div className="shell">
        <main className="frame">
          <PairScreen waiting={waiting} />
        </main>
      </div>
    );
  }
  return <Phone credential={credential} />;
}

type View =
  | { name: "today" }
  | { name: "question"; target: QuestionTarget }
  | { name: "waiting"; submissionId: string; practiceItemId: string }
  | { name: "feedback"; attemptId: string; practiceItemId: string | null };

interface Moved {
  readonly sessionId: string;
  readonly reason: "adopted" | "ended";
  readonly ownerLabel: string | null;
  readonly ownerGeneration: number | null;
}

interface Elsewhere {
  readonly details: OwnerSnapshot;
  readonly minutes: number;
  readonly message?: string;
  /** Asked from Today's minutes chips: the plan's minutes change only from the device holding the session, so the
   *  minutes chosen are set once the session is this phone's, whichever way it gets here. */
  readonly applyMinutes?: boolean;
}

function movedFrom(snapshot: SessionSnapshot, deviceId: string | null): Moved | null {
  const ownership = { sessionId: snapshot.sessionId, ownerLabel: snapshot.ownerLabel ?? null, ownerGeneration: snapshot.ownerGeneration ?? 0 };
  if (snapshot.endedAt) return { reason: "ended", ...ownership };
  if ((snapshot.ownerDeviceId ?? null) !== deviceId) return { reason: "adopted", ...ownership };
  return null;
}

/** The draft a checkpoint holds for this item, with the help it has already had. */
function restoredFrom(snapshot: SessionSnapshot, practiceItemId: string): NonNullable<QuestionTarget["restored"]> | null {
  const checkpoint = snapshot.checkpoint;
  if (!checkpoint || checkpoint.currentPracticeItemId !== practiceItemId) return null;
  return {
    answer: checkpoint.currentAnswer ?? "",
    submissionId: checkpoint.submissionId,
    stuck: checkpoint.declaredStuck === true,
    assist: assistOf(checkpoint)
  };
}

/**
 * An unsent answer the session holds, from what is kept rather than what is on screen: this phone's own copy first
 * (saved on every keystroke, also out of the host's reach), then the host's checkpoint. Null when there is none.
 */
function unsentAnswerOf(snapshot: SessionSnapshot): QuestionTarget | null {
  const own = unsentDrafts(snapshot.sessionId)[0];
  if (own) {
    return { practiceItemId: own.practiceItemId, schedulerCandidateId: own.schedulerCandidateId,
      planPresentationId: own.assist.planPresentationId ?? null, restored: restoredFrom(snapshot, own.practiceItemId) };
  }
  const itemId = snapshot.checkpoint?.currentPracticeItemId ?? null;
  const restored = itemId ? restoredFrom(snapshot, itemId) : null;
  return itemId && restored?.answer.trim() ? { practiceItemId: itemId, schedulerCandidateId: null, restored } : null;
}

/** UX fix stage 4 (F19): words typed for a question left for Today. Its own copy wins, as the question opens on it. */
function draftWaits(sessionId: string, target: QuestionTarget): boolean {
  const own = readQuestionDraft(sessionId, target.practiceItemId);
  return Boolean((own ? own.answer : target.restored?.answer ?? "").trim());
}

/**
 * Today's stack, as the fragment names it. Only the tab and the path are mirrored: a question or a
 * feedback is never reopened from the fragment, because opening either writes (the serve, the
 * feedback's open). They come back from the checkpoint and a pending submit, as M2a built it.
 */
function todayPath(view: View): string[] {
  if (view.name === "question") return ["question", view.target.practiceItemId];
  if (view.name === "feedback") return ["feedback", view.attemptId];
  if (view.name === "waiting") return ["waiting"];
  return [];
}

/** Mobile v2 §4.2 (V4): `#/read/<extraction>/<section>` reopens the Reader there; a read writes nothing. */
function readerFromFragment(): ReaderTarget | null {
  const { tab, path } = parseFragment(window.location.hash);
  if (tab !== "read" || !path[0]) return null;
  return { extractionId: path[0], sourceId: null, title: "Reader", sectionId: path[1] ?? null };
}

function Phone({ credential }: { credential: Credential }) {
  const [tab, setTab] = useState<Tab>(() => parseFragment(window.location.hash).tab);
  const [view, setView] = useState<View>({ name: "today" });
  // Mobile v2 V4: the Read place's stack: the book list, or a book open in the Reader (and its open section).
  const [readTarget, setReadTarget] = useState<ReaderTarget | null>(readerFromFragment);
  const [readSection, setReadSection] = useState<string | null>(() => readerFromFragment()?.sectionId ?? null);
  const [session, setSession] = useState<SessionSnapshot | null>(null);
  const [moved, setMoved] = useState<Moved | null>(null);
  const [elsewhere, setElsewhere] = useState<Elsewhere | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [finished, setFinished] = useState<PhoneSessionEndDto | null>(null);
  const [outboxWaiting, setOutboxWaiting] = useState(0);
  // UX fix stage 4 (F13): the last capture and what became of it, kept here so Capture says it again when reopened.
  const [lastCapture, setLastCapture] = useState<LastCapture | null>(null);
  const [display, setDisplay] = useState(false);
  // End session asked while an unsent answer waits behind "Resume your answer": the end clears the session's
  // checkpoint, so the words go with it; the learner says first whether to go back to them.
  // `target` is the answer "Back to your answer" opens; null when Resume already shows it.
  const [confirmEnd, setConfirmEnd] = useState<{ readonly target: QuestionTarget | null } | null>(null);
  // A submit or a skip on its way: the question's own Back is disabled meanwhile, and so are the
  // frame's chevron and edge swipe, or its reply would land on whatever opened after (F1).
  const [questionBusy, setQuestionBusy] = useState(false);
  // UX fix stage 4 (F19): Today's plan in front of an open question, after the Today tab from another place. The
  // question stays mounted under it, hidden, as it does under the other places: its editor, its serve and its draft
  // are as they were, and "Resume your answer" shows it again with no second serve (M2a's F5).
  const [planFront, setPlanFront] = useState(false);
  // F19: the question left by Back. It is gone from the screen (Back saves its draft at once), so "Resume your
  // answer" reopens this same target on the draft. Gone as soon as any other view opens.
  const [parked, setParked] = useState<QuestionTarget | null>(null);
  // Diagnostic checks this session left for the desktop. The next build holds them back and counts
  // them; this covers a list read before that build (§6.4).
  const [held, setHeld] = useState<ReadonlySet<string>>(() => new Set());
  // Mobile v2 §2.2 (D1): Today is the shared plan, unless the plan is off for this vault or the host's
  // kill switch (`phone_plan`) says so; then it is M2a's queue. Unknown until the first plan read.
  const [planMode, setPlanMode] = useState<"unknown" | "plan" | "queue">("unknown");
  const planModeRef = useRef(planMode);
  planModeRef.current = planMode;
  // The plan's Next is with the host: a decision at a boundary can take a while ("Choosing what's next…").
  const [choosing, setChoosing] = useState(false);
  // Mobile v2 V3 (D3): the phone answers probes, until the host says it doesn't (`phone_probes_off`).
  const probesOnPhone = useRef(true);
  // Next on a miss's feedback waits while its question is being written (FG1 §6.1): the line it says.
  const [followupWait, setFollowupWait] = useState<string | null>(null);
  // WB3 DA7: optional 1-tap reaction chip recorded for the active feedback attempt.
  const [attemptReaction, setAttemptReaction] = useState<{ attemptId: string; reaction: AttemptReaction } | null>(null);
  const sessionRef = useRef(session);
  sessionRef.current = session;
  const deviceId = credential.deviceId;
  useVisualViewportInset();

  const reportError = useCallback((error: unknown) => {
    const command = error as CommandError;
    if (command?.code === "desktop_offline") {
      markOffline();
      return;
    }
    if (command?.code === "session_moved") {
      const details = (command.details ?? {}) as Record<string, unknown>;
      setMoved({
        sessionId: String(details.session_id ?? sessionRef.current?.sessionId ?? ""),
        reason: "adopted",
        ownerLabel: typeof details.owner_label === "string" ? details.owner_label : null,
        ownerGeneration: typeof details.owner_generation === "number" ? details.owner_generation : 0
      });
      return;
    }
    if (command?.code === "not_paired" || command?.code === "unauthorized") return;
    // A method this build names and the host no longer allows: the connection line offers the reload (§5.2).
    if (command?.code === "method_not_allowed") return;
    // A job's end read from afar: the phone has no self-grade to offer, whatever the message says.
    if (command?.code === "grading_fallback_required") {
      setNotice(GRADING_DOWN);
      return;
    }
    setNotice(command?.message ?? "Something went wrong.");
  }, []);

  const installSession = useCallback((next: SessionSnapshot | null) => {
    sessionRef.current = next;
    setSession(next);
    cacheSessionId(next ? next.sessionId : null);
    clearQuestionDrafts();
    setParked(null);
    setPlanFront(false);
    setMoved(null);
    setElsewhere(null);
    setHeld(new Set());
    clearQueries();
  }, []);

  // F19: any change of view ends both: the question is open again, or something else came after it.
  useEffect(() => {
    setPlanFront(false);
    if (view.name !== "today") setParked(null);
  }, [view]);

  /** §6.5, a checkpoint that carries a submission id: finished, under way, or a draft. */
  const viewOfCheckpoint = useCallback(async (next: SessionSnapshot): Promise<View> => {
    const checkpoint = next.checkpoint;
    const itemId = checkpoint?.currentPracticeItemId ?? null;
    const restored = itemId ? restoredFrom(next, itemId) : null;
    if (!checkpoint || !itemId || !restored) return { name: "today" };
    if (checkpoint.submissionId) {
      // Out of reach, it is a draft for now: its submit asks again before it sends.
      const status = await phone.submissionStatus(checkpoint.submissionId).catch(() => null);
      if (status?.state === "completed") {
        const result = status.result as AttemptResultDto;
        clearQuestionDraft(next.sessionId, itemId);
        await phone.acknowledge(next.sessionId, itemId, checkpoint.submissionId).catch(() => undefined);
        return { name: "feedback", attemptId: result.attemptId, practiceItemId: itemId };
      }
      if (status?.state === "recorded" && status.attempt_id) {
        clearQuestionDraft(next.sessionId, itemId);
        await phone.acknowledge(next.sessionId, itemId, checkpoint.submissionId).catch(() => undefined);
        return { name: "feedback", attemptId: status.attempt_id, practiceItemId: itemId };
      }
      if (status?.state === "accepted" || status?.state === "running") {
        return { name: "waiting", submissionId: checkpoint.submissionId, practiceItemId: itemId };
      }
    }
    // Help already had is worth reopening for too: it counts on whatever is answered next.
    if (restored.answer.trim() || restored.assist.hintsUsed > 0 || restored.assist.pageSeen) {
      return { name: "question", target: { practiceItemId: itemId, schedulerCandidateId: null, restored } };
    }
    return { name: "today" };
  }, []);

  // Opening the app: the session this phone was in, and a submit it left mid-grade (A4).
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const sessionId = cachedSessionId();
      if (!sessionId) return;
      const snapshot = await phone.getSession(sessionId);
      if (cancelled) return;
      if (snapshot.endedAt) {
        installSession(null);
        return;
      }
      setSession(snapshot);
      sessionRef.current = snapshot;
      const away = movedFrom(snapshot, deviceId);
      if (away) {
        setMoved(away);
        return;
      }
      const pending = pendingSubmit();
      if (pending && pending.sessionId === sessionId) {
        setView({ name: "waiting", submissionId: pending.submissionId, practiceItemId: pending.practiceItemId });
        return;
      }
      const next = await viewOfCheckpoint(snapshot);
      if (cancelled) return;
      setView(next);
      // An answer saved only on this phone (typed out of the host's reach, so the checkpoint is empty) waits behind
      // "Resume your answer" like one left by Back, instead of only in storage where nothing shows it.
      if (next.name === "today") setParked(unsentAnswerOf(snapshot));
    })().catch(reportError);
    return () => {
      cancelled = true;
    };
    // Once per pairing.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // A submit that outlived its screen: the job is still the answer's path to its feedback.
  useEffect(() => {
    if (view.name !== "waiting") return undefined;
    let cancelled = false;
    const { submissionId, practiceItemId } = view;
    const sessionId = sessionRef.current?.sessionId ?? "";
    const pending = pendingSubmit();
    (async () => {
      let attemptId: string | null = null;
      if (pending?.submissionId === submissionId) {
        attemptId = await pollJob<AttemptResultDto>(pending.jobId, () => cancelled).then(
          (result) => result.attemptId,
          (error) => {
            const committed = committedAttempt(error);
            if (committed) return committed;
            throw error;
          }
        );
      } else {
        for (;;) {
          // A lost desktop is no end to the wait: the job runs on, and this finds it after (A4).
          const status = await phone.submissionStatus(submissionId).catch((error: CommandError) => {
            if (error.code === "desktop_offline") return { state: "running" } as const;
            throw error;
          });
          if (status.state === "completed") {
            attemptId = (status.result as AttemptResultDto).attemptId;
            break;
          }
          if (status.state === "recorded" && status.attempt_id) {
            attemptId = status.attempt_id;
            break;
          }
          if (status.state === "failed") throw status.error;
          if (status.state === "unknown") break;
          await new Promise((resolve) => setTimeout(resolve, 2000));
          if (cancelled) return;
        }
      }
      if (cancelled) return;
      rememberPendingSubmit(null);
      if (attemptId) {
        clearQuestionDraft(sessionId, practiceItemId);
        await phone.acknowledge(sessionId, practiceItemId, submissionId).catch(() => undefined);
        setView({ name: "feedback", attemptId, practiceItemId });
      } else {
        setView({ name: "today" });
      }
    })().catch((error) => {
      if (cancelled) return;
      rememberPendingSubmit(null);
      reportError(error);
      setView({ name: "today" });
    });
    return () => {
      cancelled = true;
    };
  }, [reportError, view]);

  // Today's token: a change refetches once, as the desktop's poll does, and re-reads the session.
  const seenRevision = useRef<number | null>(null);
  // F19: the plan in front of a question is Today on screen too.
  const pollToday = (view.name === "today" || planFront) && tab === "today";
  const pollRevision = useCallback(() => {
    void phone.queueRevision().then(
      ({ revision }) => {
        const changed = seenRevision.current !== null && seenRevision.current !== revision;
        seenRevision.current = revision;
        const open = sessionRef.current;
        if (!changed || !open) return;
        invalidate({ tags: [TAG.queue] });
        void phone.getSession(open.sessionId).then((snapshot) => {
          const away = movedFrom(snapshot, deviceId);
          if (away) setMoved(away);
        }, reportError);
      },
      (error) => reportError(error)
    );
  }, [deviceId, reportError]);
  useVisibleInterval(pollRevision, REVISION_POLL_MS, pollToday);

  // §7: on open, on focus and every minute while open. iOS has no Background Sync.
  const flushNow = useCallback(
    (): Promise<void> =>
      flushOutbox()
        .then((stop: FlushStop) => {
          if (stop.reason === "offline") markOffline();
          if (stop.reason === "forbidden") setNotice(stop.message);
          return listOutbox();
        })
        .then((records) => {
          setOutboxWaiting(records.filter((one) => !one.problem).length);
          // Sent while Capture was not on screen: the line says so, and when, once it is opened again.
          setLastCapture((current) => settleLastCapture(current, records, false, Date.now()));
        })
        .catch(() => undefined),
    []
  );
  const flush = useCallback(() => void flushNow(), [flushNow]);
  useVisibleInterval(flush, OUTBOX_FLUSH_MS);

  // Mobile v2 §4.4: back from offline, in this order, each step done before the next starts: the
  // outbox, the session (it may have moved meanwhile), the token, and the screen in view. Today
  // refreshes through its token, so nothing refreshes under an answer being typed.
  // The screen in view when the token's turn comes, not when the reconnect began.
  const readTokenIfToday = useRef(() => undefined as void);
  readTokenIfToday.current = () => {
    if (pollToday) pollRevision();
  };
  const reconnect = useRef(async (): Promise<void> => undefined);
  reconnect.current = async () => {
    await flushNow();
    const open = sessionRef.current;
    if (open) {
      await phone.getSession(open.sessionId).then((snapshot) => {
        const away = movedFrom(snapshot, deviceId);
        if (away) setMoved(away);
      }, () => undefined);
    }
    readTokenIfToday.current();
  };
  useEffect(() => onReconnect(() => void reconnect.current()), []);
  useEffect(() => {
    const online = () => flush();
    window.addEventListener("online", online);
    return () => window.removeEventListener("online", online);
  }, [flush]);

  // §5.2: a cached app built against another allowlist says so, on open and on every return.
  useEffect(() => {
    void checkFreshness();
    const onVisible = () => {
      if (document.visibilityState === "visible") void checkFreshness();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, []);

  // §4.2: the current view, mirrored in the fragment.
  const path = tab === "today" ? (planFront ? [] : todayPath(view))
    : tab === "read" && readTarget ? [readTarget.extractionId, ...(readSection ? [readSection] : [])] : [];
  const pathKey = path.join("/");
  useEffect(() => {
    writeFragment(tab, pathKey ? pathKey.split("/") : []);
  }, [tab, pathKey]);

  /** True once the session started is this phone's. */
  async function begin(minutes: number, replace?: string): Promise<boolean> {
    setBusy(true);
    setNotice(null);
    setFinished(null);
    try {
      installSession(await phone.startSession(minutes, replace));
      setView({ name: "today" });
      return true;
    } catch (error) {
      const command = error as CommandError;
      if (command.code === "session_open_elsewhere") setElsewhere({ details: command.details as unknown as OwnerSnapshot, minutes });
      else reportError(error);
      return false;
    } finally {
      setBusy(false);
    }
  }

  /** True once the adopted session is this phone's. */
  async function adopt(sessionId: string, generation: number): Promise<boolean> {
    setBusy(true);
    setNotice(null);
    try {
      await phone.adoptSession(sessionId, generation);
      const next = await phone.getSession(sessionId);
      // In one step, so a question open before this never renders under the new owner: the
      // generation in its key remounts it on the checkpoint just read (F4).
      const nextView = await viewOfCheckpoint(next);
      installSession(next);
      setView(nextView);
      return true;
    } catch (error) {
      const command = error as CommandError;
      if (command.code === "current_item_desktop_only") {
        // §6.5: adopting never loses a draft. It is finished there, or kept on record by a fresh start.
        setNotice("Its open question has an unsent answer that can only be finished on the desktop. Finish it there, or start fresh; starting fresh keeps that answer on record.");
      } else {
        reportError(error);
      }
      return false;
    } finally {
      setBusy(false);
    }
  }

  /** The minutes a chip chose while another device held the session, set now that this phone holds it. */
  async function applyChosenMinutes(minutes: number | null): Promise<void> {
    const open = sessionRef.current;
    if (minutes === null || !open) return;
    try {
      setQueryData(planKey(open.sessionId), await phone.setPlanMinutes(minutes, open.sessionId), [TAG.queue]);
    } catch (error) {
      reportError(error);
    }
  }

  /** A row of Today: its draft, if this phone or the checkpoint has one (F5). */
  async function openRow(row: ScheduledItemDto) {
    const open = sessionRef.current;
    const target = targetOf(row);
    if (!open || readQuestionDraft(open.sessionId, row.practiceItemId)) {
      setView({ name: "question", target });
      return;
    }
    let restored: QuestionTarget["restored"] = null;
    try {
      const snapshot = await phone.getSession(open.sessionId);
      const away = movedFrom(snapshot, deviceId);
      if (away) {
        setMoved(away);
        return;
      }
      restored = restoredFrom(snapshot, row.practiceItemId);
    } catch {
      // The question's own load will say what is wrong.
    }
    setView({ name: "question", target: { ...target, restored } });
  }

  /** Where a plan reply takes the learner: its item opens; anything else is Today, showing the reply. */
  function openStep(reply: PhonePlanDto, sessionId: string) {
    setQueryData(planKey(sessionId), reply, [TAG.queue]);
    const step = reply.step;
    if (step && step.kind === "reading" && step.reading?.extractionId) {
      // Mobile v2 V4: the plan's reading block opens in the phone's Reader, at its section, as the desktop's does.
      setView({ name: "today" });
      openReader({
        extractionId: step.reading.extractionId, sourceId: step.reading.sourceId ?? null,
        title: step.reading.sectionTitle ?? "Today's reading", sectionId: step.reading.sectionId ?? null,
        plan: { sessionId, sectionTitle: step.reading.sectionTitle ?? null }
      });
      return;
    }
    if (step && step.kind === "item") {
      setView({
        name: "question",
        target: {
          practiceItemId: step.practiceItemId,
          schedulerCandidateId: step.schedulerCandidateId ?? null,
          planPresentationId: step.presentationId ?? null,
          // RO5's randomized check: answered cold, with no help and no label (J6).
          noHelp: step.origin === "randomized_check"
        }
      });
      return;
    }
    setView({ name: "today" });
  }

  function openReader(target: ReaderTarget) {
    setReadTarget(target);
    setReadSection(target.sectionId ?? null);
    setTab("read");
  }

  /** The plan's reading was left or finished in the Reader: Today shows the plan's next step. */
  function planReadingBack() {
    setReadTarget(null);
    setReadSection(null);
    invalidate({ tags: [TAG.queue] });
    setTab("today");
  }

  /** Mobile v2 §2.2: the plan's Next, a serve under this phone's origin (never a peek: a peek can cross a
   *  boundary and write its decision). `skip` is the desktop's skip link, for what waits for the desktop. */
  async function planNext(skip?: string | null): Promise<void> {
    const open = sessionRef.current;
    if (!open) {
      setView({ name: "today" });
      return;
    }
    setChoosing(true);
    try {
      openStep(await phone.nextPlanItem(open.sessionId, newUlid(), skip), open.sessionId);
    } catch (error) {
      if (planOff(null, error)) {
        setPlanMode("queue");
        await queueNext(null);
        return;
      }
      reportError(error);
      setView({ name: "today" });
    } finally {
      setChoosing(false);
    }
  }

  /** Spec_instruct_handoff_v1 §3a: while feedback shows, the next boundary's model calls start, so Next finds their
   *  answer. Nothing depends on this call: a failure is ignored, and Next decides as it did before. */
  function planPrefetch() {
    const open = sessionRef.current;
    if (!open || planModeRef.current !== "plan") return;
    void phone.planPrefetch(open.sessionId).catch(() => undefined);
  }

  /** A plan read says whether Today is the plan (the first read, from wherever the app opened). */
  async function learnPlanMode(): Promise<"plan" | "queue"> {
    if (planModeRef.current !== "unknown") return planModeRef.current;
    try {
      const reply = await phone.getDailyPlan(sessionRef.current?.sessionId ?? null);
      const mode = planOff(reply) ? "queue" : "plan";
      setPlanMode(mode);
      return mode;
    } catch (error) {
      const mode = planOff(null, error) ? "queue" : "plan";
      if (mode === "queue") setPlanMode(mode);
      return mode;
    }
  }

  /**
   * Mobile v2 V3 (owner decision D3; FG1 §6.1): Next on a miss's feedback first asks its follow-up workflow. Its
   * question opens here (burned at that serve as the phone's); while it is being written Next waits on Feedback,
   * whose panel says so and offers *Continue without it*; otherwise the plan or the list goes on. A host that
   * answers no probe (`phone_probes_off`, or an older host) is the plan's or the list's Next, as in V2.
   */
  async function feedbackNext(attemptId: string) {
    setFollowupWait(null);
    if (probesOnPhone.current && sessionRef.current) {
      setChoosing(true);
      try {
        const step = await phone.followupNext(attemptId);
        if (step.action === "open" && step.practiceItemId) {
          setView({ name: "question", target: { practiceItemId: step.practiceItemId, schedulerCandidateId: null } });
          return;
        }
        if (step.action === "wait") {
          setFollowupWait(step.line ?? "Preparing a question on this…");
          return;
        }
      } catch (error) {
        const code = (error as CommandError).code;
        if (code === "phone_probes_off" || code === "method_not_allowed") probesOnPhone.current = false;
        else if (code === "session_moved" || code === "desktop_offline") {
          reportError(error);
          return;
        }
        // Anything else: Next never strands the learner (FG1 §6.2); the plan or the list goes on.
      } finally {
        setChoosing(false);
      }
    }
    await nextAfter(null);
  }

  async function nextAfter(practiceItemId: string | null) {
    if ((await learnPlanMode()) === "plan") {
      await planNext();
      return;
    }
    await queueNext(practiceItemId);
  }

  /** J5: "Keep going" builds one more block of minutes; "Done for today" stops the plan and ends the session. */
  async function keepGoing(stop: boolean) {
    const open = sessionRef.current;
    setBusy(true);
    try {
      setQueryData(planKey(open?.sessionId ?? null), await phone.planKeepGoing(open?.sessionId ?? null, stop), [TAG.queue]);
    } catch (error) {
      reportError(error);
      return;
    } finally {
      setBusy(false);
    }
    if (stop && open) await endSession();
  }

  async function beginPlan(minutes: number) {
    await begin(minutes);
    if (sessionRef.current) await planNext();
  }

  /** WB3 DA1: 60s Ignition, the plan's (or the list's) own next step; starts a short session if none is open. */
  async function startIgnition() {
    if (!sessionRef.current) await begin(5);
    const open = sessionRef.current;
    if (!open) return;
    if (planModeRef.current === "queue") await queueNext(null);
    else await planNext();
  }

  /** WB3 DA3: a waiting-room entry is a planned question, served through the plan's pick (the serve and its
   *  presentation recorded, a randomized check answered cold), never opened by id with no serving record. */
  async function startWaitingItem(practiceItemId: string) {
    if (!sessionRef.current) await begin(5);
    const open = sessionRef.current;
    if (!open) return;
    setChoosing(true);
    try {
      openStep(await phone.planLearnerPick(open.sessionId, practiceItemId, newUlid()), open.sessionId);
    } catch (error) {
      reportError(error);
      setView({ name: "today" });
    } finally {
      setChoosing(false);
    }
  }

  /** WB3 DA7: append-only 1-tap reaction chip on feedback (never mutates scheduling or grading). */
  async function recordAttemptReaction(attemptId: string, reaction: AttemptReaction) {
    setAttemptReaction({ attemptId, reaction });
    try {
      await phone.recordReaction({ attemptId, reaction });
    } catch {
      // Soft metacognitive note: degrades quietly if offline or unsupported.
    }
  }

  async function queueNext(practiceItemId: string | null) {
    const open = sessionRef.current;
    if (!open) {
      setView({ name: "today" });
      return;
    }
    try {
      const queue = await phone.getTodayQueue(open.sessionId, PHONE_QUEUE_LIMIT, open.availableMinutes);
      setQueryData(queueKey(open.sessionId), queue, [TAG.queue]);
      const rows = queueRows(queue, practiceItemId ? new Set([...held, practiceItemId]) : held);
      const head = rows[0];
      if (head) setView({ name: "question", target: targetOf(head) });
      else setView({ name: "today" });
    } catch (error) {
      reportError(error);
      setView({ name: "today" });
    }
  }

  /** Short of `recorded` the question stays open. Only a typed refusal says the skip didn't happen (F11). */
  async function skip(practiceItemId: string): Promise<SkipOutcome> {
    const open = sessionRef.current;
    if (!open) return "refused";
    try {
      const queue = await phone.skipItem(open.sessionId, practiceItemId);
      clearQuestionDraft(open.sessionId, practiceItemId);
      setQueryData(queueKey(open.sessionId), queue, [TAG.queue]);
      setView({ name: "today" });
      if (planModeRef.current === "plan") {
        // The plan's own record of it (the desktop's skip link), so its Next moves on. Its reply is Today's, and until
        // it lands Today says what is being chosen and holds its Next, which would otherwise act on the step skipped.
        setChoosing(true);
        void phone
          .skipPlanItem(open.sessionId, practiceItemId, newUlid())
          .then((reply) => setQueryData(planKey(open.sessionId), reply, [TAG.queue]), reportError)
          .finally(() => setChoosing(false));
      }
      return "recorded";
    } catch (error) {
      if (!refusedOutright(error)) return "unknown";
      reportError(error);
      return "refused";
    }
  }

  /** A skip with no reply: it clears the checkpoint, so what the checkpoint holds says if it landed. */
  async function settleSkip(practiceItemId: string, writtenSince: () => boolean): Promise<SkipSettled> {
    const open = sessionRef.current;
    if (!open) return "unreachable";
    let snapshot: SessionSnapshot;
    try {
      snapshot = await phone.getSession(open.sessionId);
    } catch (error) {
      reportError(error);
      return "unreachable";
    }
    const away = movedFrom(snapshot, deviceId);
    if (away) setMoved(away);
    if (snapshot.checkpoint?.currentPracticeItemId === practiceItemId) return "not_landed";
    invalidate({ tags: [TAG.queue] });
    // Asked only now: the editor stays open during a read that an edit started.
    if (writtenSince()) return "landed_written_since";
    clearQuestionDraft(open.sessionId, practiceItemId);
    setView({ name: "today" });
    return "landed";
  }

  async function endSession(confirmed = false) {
    const open = sessionRef.current;
    if (!open) return;
    if (!confirmed) {
      if (resume) {
        setConfirmEnd({ target: null });
        return;
      }
      // Asked of what the session keeps, not of what Today shows: a fresh read of the checkpoint (the one held here
      // may predate an answer sent since), and this phone's copies, which a read cannot see.
      const fresh = await phone.getSession(open.sessionId).catch(() => null);
      const target = unsentAnswerOf(fresh ?? { ...open, checkpoint: null });
      if (target) {
        setConfirmEnd({ target });
        return;
      }
    }
    setConfirmEnd(null);
    setBusy(true);
    try {
      const summary = await phone.endSession(open.sessionId);
      installSession(null);
      setFinished(summary);
    } catch (error) {
      reportError(error);
    } finally {
      setBusy(false);
    }
  }

  function leftForDesktop(practiceItemId: string) {
    const nextHeld = new Set([...held, practiceItemId]);
    setHeld(nextHeld);
    void nextAfter(practiceItemId);
  }

  const frozen = moved !== null;
  // §4.2: Question and Feedback (and the wait between them) cover the tab bar, so the primary
  // action owns the bottom. Capture stays one tap away in the top bar, and the practice side stays
  // mounted under it, as M2a's tab did: an open question keeps its editor, its serve and a submit.
  const reading = tab === "read" && readTarget !== null;
  // F19: the plan in front of a question is Today's own screen, with the tab bar.
  const covering = (tab === "today" && view.name !== "today" && !planFront) || reading;

  /** UX fix stage 4 (F19): Back from a question shows the plan; its draft waits behind "Resume your answer". */
  function questionToToday() {
    if (view.name === "question") setParked(view.target);
    setView({ name: "today" });
  }

  /**
   * F19 (phone-2 #40-43): the Today tab, from another place, opened whatever Today's stack held, so with a question
   * open it opened the question, while Back to Today opened the plan. It now always opens the plan, the question kept
   * under it, its draft behind "Resume your answer". Not while an answer or a skip is on its way: its reply lands on the
   * question, as Back is disabled then (F1), and the question shows until it does. Feedback and the grading wait are
   * not drafts and keep their place.
   */
  function selectTab(next: Tab) {
    if (next === "today" && tab !== "today" && view.name === "question" && !questionBusy) setPlanFront(true);
    setTab(next);
  }

  /**
   * "Resume your answer" when a draft waits: the question under the plan, shown again as it is; or the question Back
   * left, reopened on its draft (the phone's own copy, or the checkpoint's it opened with).
   */
  const resume = (() => {
    if (!session) return null;
    if (planFront && view.name === "question") {
      return draftWaits(session.sessionId, view.target) ? () => setPlanFront(false) : null;
    }
    const target = view.name === "today" ? parked : null;
    return target && draftWaits(session.sessionId, target) ? () => setView({ name: "question", target }) : null;
  })();

  /** Today's own screen: the plan, or (the plan off) M2a's queue. */
  const todayHome = planMode !== "queue" ? (
    <PlanToday
      session={session}
      finished={finished}
      busy={busy}
      choosing={choosing}
      onBegin={(minutes) => void beginPlan(minutes)}
      onNext={(skipId) => void planNext(skipId)}
      onKeepGoing={(stop) => void keepGoing(stop)}
      onEnd={() => void endSession()}
      onMode={setPlanMode}
      onSomethingElse={(reply) => session && openStep(reply, session.sessionId)}
      onStartIgnition={() => void startIgnition()}
      onStartWaitingItem={(practiceItemId) => void startWaitingItem(practiceItemId)}
      onResume={resume}
      onMinutesElsewhere={(minutes, details) => setElsewhere({ details, minutes, applyMinutes: true })}
      onError={reportError}
    />
  ) : (
    <TodayScreen
      session={session}
      held={held}
      finished={finished}
      busy={busy}
      onBegin={(minutes) => void begin(minutes)}
      onOpen={(row: ScheduledItemDto) => void openRow(row)}
      onResume={resume}
      onEnd={() => void endSession()}
      onError={reportError}
    />
  );
  const toCapture: FrameAction = { label: "+", name: "Capture", onClick: () => setTab("capture") };
  const toDisplay: FrameAction = { label: "Aa", name: "Display", onClick: () => setDisplay(true) };
  const frame = reading
    ? // Mobile v2 §4.2: the Reader covers the tab bar; Back is the book list.
      { title: readTarget?.title ?? "Reader", onBack: () => { setReadTarget(null); setReadSection(null); }, backDisabled: false,
        actions: [toCapture, toDisplay] }
    : covering
    ? view.name === "question"
      ? { title: "Question", onBack: questionToToday, backDisabled: questionBusy, actions: [toCapture] }
      : view.name === "feedback"
        ? // Mobile v2 V2 (V1's carried item 2): Feedback gets the back chevron. It goes to Today and
          // serves nothing; the plan's Next is there, and the feedback stays one Next behind it.
          { title: "Feedback", onBack: () => setView({ name: "today" }), backDisabled: choosing, actions: [toCapture] }
        : { title: "Grading", onBack: null, backDisabled: false, actions: [toCapture] }
    : { title: TABS.find((spec) => spec.tab === tab)?.title ?? "Today", onBack: null, backDisabled: false, actions: [toDisplay] };

  return (
    <div className={covering ? "shell covering" : "shell"}>
      <ScreenFrame
        screenKey={`${tab}:${pathKey}`}
        title={frame.title}
        onBack={frame.onBack}
        backDisabled={frame.backDisabled}
        backName={reading ? "Back to your books" : "Back to Today"}
        actions={frame.actions}
      >
        <ConnectionLine outboxWaiting={outboxWaiting} />
        {moved ? (
          <div className="banner" role="status">
            {moved.reason === "adopted" ? (
              <>
                <div>This session continued on {moved.ownerLabel ?? "the desktop"}.</div>
                <div className="row">
                  <button className="primary" type="button" disabled={busy} onClick={() => void adopt(moved.sessionId, moved.ownerGeneration ?? 0)}>Take it back</button>
                  <button className="plain" type="button" disabled={busy} onClick={() => void begin(sessionRef.current?.availableMinutes ?? 15, moved.sessionId)}>Start fresh</button>
                </div>
              </>
            ) : (
              <>
                <div>This session ended on another device.</div>
                <div className="row">
                  <button className="primary" type="button" onClick={() => { installSession(null); setView({ name: "today" }); }}>OK</button>
                </div>
              </>
            )}
          </div>
        ) : null}
        {notice ? <div className="banner bad" role="alert" onClick={() => setNotice(null)}>{notice}</div> : null}
        {tab === "capture" ? <CaptureScreen onSaved={flushNow} outboxWaiting={outboxWaiting} last={lastCapture} onLast={setLastCapture} /> : null}
        {tab === "read" && readTarget ? (
          // Leaving the Read tab unmounts the Reader: it comes back in the section it last showed (a plan's reading
          // keeps the section the plan named).
          <ReaderScreen key={`${readTarget.extractionId}:${readTarget.plan ? "plan" : "book"}`}
            target={readSection && !readTarget.plan ? { ...readTarget, sectionId: readSection } : readTarget}
            onSection={setReadSection} onPlanBack={planReadingBack} onError={reportError} />
        ) : null}
        {tab === "read" && !readTarget ? <ReadScreen onOpen={openReader} onError={reportError} /> : null}
        {tab === "progress" ? <ProgressScreen /> : null}
        {/* The practice side stays mounted under the other places. */}
        <div style={{ display: tab === "today" ? "contents" : "none" }}>
          {view.name === "question" && session ? (
            <>
              {/* F19: under the plan the question stays mounted, as under the other places; the wrapper never changes. */}
              <div style={{ display: planFront ? "none" : "contents" }}>
                <QuestionScreen
                  key={`${session.sessionId}:${session.ownerGeneration ?? 0}:${view.target.practiceItemId}`}
                  session={session}
                  target={view.target}
                  frozen={frozen}
                  onFeedback={(attemptId, practiceItemId) => setView({ name: "feedback", attemptId, practiceItemId })}
                  onWaiting={(submissionId, practiceItemId) => setView({ name: "waiting", submissionId, practiceItemId })}
                  onDesktopOnly={leftForDesktop}
                  onSkipped={skip}
                  onSkipUnknown={settleSkip}
                  onBack={questionToToday}
                  onBusy={setQuestionBusy}
                  onError={reportError}
                />
              </div>
              {planFront ? todayHome : null}
            </>
          ) : view.name === "waiting" ? (
            // A grade the host still holds (after a reload, a reopened app, or a resend it already had): the same wait as Submit's, said the same way.
            <div className="screen"><Waiting testId="grading-wait" line={WAITING_COPY.checkingAnswer} later={`${WAITING_COPY.checkingAnswerLater} ${CAN_LEAVE}`} /></div>
          ) : view.name === "feedback" ? (
            <>
              <FeedbackScreen
                key={view.attemptId}
                attemptId={view.attemptId}
                choosing={choosing}
                waitLine={followupWait}
                onNext={() => void feedbackNext(view.attemptId)}
                onOpenFeedback={(attemptId) => { setFollowupWait(null); setView({ name: "feedback", attemptId, practiceItemId: null }); }}
                onSettled={planPrefetch}
                // IH3: from the plan the phone already holds, never a read here: a read at a finished block crosses the
                // boundary (§4.5). No plan held, or the host's flag absent: no link.
                somethingElse={session && planMode === "plan" && peek<PhonePlanDto>(planKey(session.sessionId)).data?.somethingElse ? {
                  sessionId: session.sessionId,
                  onServed: (reply) => openStep(reply, session.sessionId),
                  onAgreed: () => void planNext()
                } : null}
                onError={reportError}
              />
              <div
                data-testid="mobile-reaction-chips"
                className="chips"
                aria-label="Quick note on this answer"
                style={{ maxWidth: "45rem", margin: "0 auto 1rem", paddingTop: "0.25rem" }}
              >
                {MOBILE_REACTIONS.map((chip) => {
                  const active = attemptReaction?.attemptId === view.attemptId && attemptReaction.reaction === chip.value;
                  return (
                    <button
                      key={chip.value}
                      type="button"
                      className="plain"
                      data-testid={`mobile-reaction-${chip.value}`}
                      aria-pressed={active}
                      onClick={() => void recordAttemptReaction(view.attemptId, chip.value)}
                      style={{ fontSize: "0.82rem", padding: "0.35rem 0.65rem", minHeight: "2.2rem" }}
                    >
                      {chip.label}
                    </button>
                  );
                })}
              </div>
            </>
          ) : todayHome}
        </div>
      </ScreenFrame>
      {covering ? null : <TabBar current={tab} onSelect={selectTab} />}
      {elsewhere ? (
        <Sheet title="A session is open elsewhere" onClose={() => setElsewhere(null)} closeLabel="Cancel">
          <p>You have a session open on {elsewhere.details.owner_label ?? "the desktop"}.</p>
          {elsewhere.details.has_draft ? (
            <p className="dim">It has an unsent answer{elsewhere.details.draft_first_line ? `: “${elsewhere.details.draft_first_line}”` : "."}</p>
          ) : null}
          {elsewhere.applyMinutes ? <p className="dim">Your {elsewhere.minutes} minutes apply once the session is on this phone.</p> : null}
          <div className="actions">
            <button className="primary block" type="button" disabled={busy} onClick={() => {
              const chosen = elsewhere.applyMinutes ? elsewhere.minutes : null;
              void adopt(elsewhere.details.session_id, elsewhere.details.owner_generation ?? 0).then((ok) => (ok ? applyChosenMinutes(chosen) : undefined));
            }}>Continue it here</button>
            <div className="row">
              <button className="plain" type="button" disabled={busy} onClick={() => {
                const chosen = elsewhere.applyMinutes ? elsewhere.minutes : null;
                void begin(elsewhere.minutes, elsewhere.details.session_id).then((ok) => (ok ? applyChosenMinutes(chosen) : undefined));
              }}>Start fresh</button>
            </div>
          </div>
        </Sheet>
      ) : null}
      {confirmEnd && session ? (
        <Sheet title="End the session?" onClose={() => setConfirmEnd(null)} closeLabel="Cancel">
          <p>Your unsent answer isn't kept once the session ends.</p>
          <div className="actions">
            <button className="primary block" type="button" disabled={busy} onClick={() => {
              const target = confirmEnd.target;
              setConfirmEnd(null);
              if (target) setView({ name: "question", target });
              else resume?.();
            }}>Back to your answer</button>
            <div className="row">
              <button className="plain" type="button" disabled={busy} onClick={() => void endSession(true)}>End session</button>
            </div>
          </div>
        </Sheet>
      ) : null}
      {display ? <DisplaySheet onClose={() => setDisplay(false)} /> : null}
    </div>
  );
}

const MOBILE_REACTIONS: ReadonlyArray<{ value: AttemptReaction; label: string }> = [
  { value: "parroting", label: "Parroting" },
  { value: "fuzzy_why", label: "Fuzzy why" },
  { value: "wall_of_text", label: "Wall of text" },
  { value: "already_solid", label: "Already solid" }
];

function targetOf(row: ScheduledItemDto): QuestionTarget {
  return { practiceItemId: row.practiceItemId, schedulerCandidateId: row.schedulerCandidateId ?? null };
}
