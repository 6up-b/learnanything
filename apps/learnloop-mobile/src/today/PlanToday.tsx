// Mobile v2 §2.2, J1/J4/J5: the phone's Today is the shared plan (owner decision D1), filtered at
// the step by the host. One sentence, the router's line, the one count that explains an absence,
// and one primary action in the thumb zone: Begin, Next, or (the plan done) Keep going. Everything
// shown is the plan DTO's; nothing here decides what comes next.
import { useEffect, useMemo, useState } from "react";
import type { CommandError, SessionEndSummary, SessionSnapshot } from "@desktop/api/dto";
import { setQueryData } from "@desktop/api/queryCache";
import { TAG } from "@desktop/api/queryTags";
import { useCachedQuery } from "@desktop/api/useCachedQuery";
import { phone, type LaunchSurfaceDto, type PhonePlanDto, type PhoneSomethingElseDto } from "../api/phone";
import { SomethingElse } from "../practice/SomethingElse";
import { WAITING_COPY } from "@desktop/copy/waiting";
import { Waiting } from "../components/Waiting";
import { RouterLine, WhyLink } from "../practice/RouterLine";
import { CalmRingsStrip } from "./CalmRingsStrip";
import { MAX_WAITING_ROOM_SECONDS, WaitingRoom, type WaitingRoomCandidate, type WaitingRoomItemKind } from "./WaitingRoom";
import { currentWhy, doneLine, planSentence, stepOf, waitingForDesktop } from "./planWords";
import { NO_QUESTIONS_YET, causeSentence, causeUnderway, heldLine, readingItemIds, todayCause } from "@desktop/app/todayCause";
import { nextPracticeLines, useLatestNextPractice, useNextDayRefresh } from "@desktop/app/nextPractice";
import { WAIT_DETAILS_LABEL, useWaitWords, waitDetailOf } from "@desktop/app/waitDetail";

function isReadyLaunchSurface(data: LaunchSurfaceDto | null | undefined): data is LaunchSurfaceDto {
  return Boolean(
    data?.enabled &&
    data.rings?.rings?.showUp &&
    data.rings?.rings?.activeRecall &&
    data.rings?.rings?.readingSynthesis &&
    data.streak &&
    data.ignitionStep
  );
}

function waitingRoomKindOf(practiceMode: string | null | undefined): WaitingRoomItemKind {
  switch (practiceMode) {
    case "spoken_explain_back":
      return "spoken_explain_back";
    case "re3_spot_it":
    case "spot_it":
      return "re3_spot_it";
    case "pass2_contrast":
    case "contrast":
      return "pass2_contrast";
    case "long_derivation":
      return "long_derivation";
    case "full_proof":
      return "full_proof";
    default:
      return "re3_setup_only";
  }
}

function buildWaitingRoomCandidates(
  launchSurface: LaunchSurfaceDto | null,
  plan: PhonePlanDto["plan"] | null | undefined,
  deferredIds: ReadonlySet<string>
): WaitingRoomCandidate[] {
  const candidates: WaitingRoomCandidate[] = [];
  const seen = new Set<string>();
  const ignition = launchSurface?.ignitionStep;
  if (
    ignition &&
    ignition.kind === "re3_setup_only" &&
    ignition.practiceItemId &&
    !deferredIds.has(ignition.practiceItemId)
  ) {
    seen.add(ignition.practiceItemId);
    candidates.push({
      id: ignition.practiceItemId,
      title: ignition.title,
      prompt: ignition.prompt ?? ignition.title,
      kind: "re3_setup_only",
      estimatedSeconds: ignition.estimatedSeconds,
      penFree: ignition.penFree
    });
  }
  for (const block of plan?.blocks ?? []) {
    for (const item of block.items ?? []) {
      const id = item.practiceItemId;
      if (!id || seen.has(id) || deferredIds.has(id) || item.state === "done" || item.doneAt) continue;
      const estimatedSeconds = Math.round((item.estMinutes ?? 0) * 60);
      if (estimatedSeconds <= 0 || estimatedSeconds > MAX_WAITING_ROOM_SECONDS) continue;
      seen.add(id);
      candidates.push({
        id,
        title: item.learningObjectTitle || "Quick check",
        prompt: item.promptPreview || item.learningObjectTitle || "Quick pen-free check",
        kind: waitingRoomKindOf(item.practiceMode),
        estimatedSeconds,
        penFree: true
      });
    }
  }
  return candidates;
}

/** A day whose plan has nothing in it: no question and no reading planned (the desktop's `planWasEmpty`). */
function emptyDay(data: PhonePlanDto | undefined): boolean {
  return Boolean(data?.plan) && (data?.day?.plannedItems ?? 0) === 0 && (data?.day?.readingBlocks ?? 0) === 0;
}

export function planKey(sessionId: string | null): readonly [string, string | null] {
  return ["get_daily_plan", sessionId];
}

/** The plan's off (a vault below its version, `plan.enabled` off) or the host's kill switch says so. */
export function planOff(reply: PhonePlanDto | null | undefined, error?: unknown): boolean {
  if ((error as CommandError | undefined)?.code === "phone_plan_off") return true;
  return reply !== null && reply !== undefined && reply.enabled === false;
}

export function PlanToday({
  session,
  finished,
  busy,
  choosing,
  onBegin,
  onNext,
  onKeepGoing,
  onEnd,
  onMode,
  onSomethingElse,
  onStartIgnition,
  onResume,
  onError
}: {
  session: SessionSnapshot | null;
  finished: SessionEndSummary | null;
  busy: boolean;
  /** Next is with the host: a decision at a boundary can take a while (§2.2). */
  choosing: boolean;
  onBegin: (minutes: number) => void;
  /** The phone's Next; `skip` is the desktop's skip link, for what waits for the desktop. */
  onNext: (skip?: string | null) => void;
  onKeepGoing: (stop: boolean) => void;
  onEnd: () => void;
  /** What the read says Today is: the plan, or (the plan off) M2a's queue. */
  onMode: (mode: "plan" | "queue") => void;
  /** IH3: "Something else would help" was chosen and served (the plan's reply: an item opens, or Today shows it). */
  onSomethingElse?: (reply: PhoneSomethingElseDto) => void;
  /** WB3 DA1/DA3: 1-tap 60s Ignition or Waiting Room micro-drill launch (optional item id). */
  onStartIgnition?: (practiceItemId: string | null) => void;
  /** UX fix stage 4 (F19): a question left for Today has a draft; this reopens it as it was. */
  onResume?: (() => void) | null;
  onError: (error: unknown) => void;
}) {
  const sessionId = session?.sessionId ?? null;
  const query = useCachedQuery<PhonePlanDto>(planKey(sessionId), () => phone.getDailyPlan(sessionId), { tags: [TAG.queue] });
  // A step's reply stored as the plan carries no summary: the last read's stands until Today is read again, which it
  // is when the plan's next day starts.
  const nextPractice = useLatestNextPractice(query.data?.nextPractice);
  useNextDayRefresh(nextPractice?.calendar.nextDayStartsAt, () => void query.refetch().catch(() => undefined));
  const [minutesBusy, setMinutesBusy] = useState(false);
  // WB3 DA1/DA3/DA4: soft fetch of adherence launch surface (calm rings, 60s ignition, pause day, waiting room).
  // Degrades silently when offline or unsupported so Today's plan never blocks or shows an error.
  const [launchSurface, setLaunchSurface] = useState<LaunchSurfaceDto | null>(null);
  const [pauseBusy, setPauseBusy] = useState(false);
  const [waitingRoomOpen, setWaitingRoomOpen] = useState(false);
  const [deferredIds, setDeferredIds] = useState<ReadonlySet<string>>(() => new Set());
  const [waitingNotice, setWaitingNotice] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    void phone
      .launchSurface()
      .then((reply) => {
        if (!cancelled) setLaunchSurface(isReadyLaunchSurface(reply) ? reply : null);
      })
      .catch(() => {
        if (!cancelled) setLaunchSurface(null);
      });
    return () => {
      cancelled = true;
    };
  }, [sessionId]);
  const waitingRoomItems = useMemo(
    () => buildWaitingRoomCandidates(launchSurface, query.data?.plan, deferredIds),
    [launchSurface, query.data?.plan, deferredIds]
  );
  // First questions arrive (P11): an empty day says why, in the desktop's words for the same states (the shared
  // `todayCause`), read from the books' lines as the Read tab gets them. Today's list is not read here, so a book's
  // questions are named by how many were written, and the primary action stays the plan's. A failed read says nothing.
  const empty = emptyDay(query.data) && (query.data?.plan?.blocks.length ?? 0) === 0;
  // The books are read on an empty day (for its cause) and once the plan is done (for the held questions' line).
  const planDone = Boolean(query.data?.plan) && query.data?.plan?.status !== "open";
  const library = useCachedQuery(empty || planDone ? ["get_source_library", "phone_today"] : null, () => phone.library(), { tags: [TAG.sources] });
  const cause = empty && library.data ? todayCause({ cards: library.data.sources, ai: null, listItems: 0, listUnknown: true }) : null;
  // While a book is got ready or its questions are written, what is happening now under the sentence, in the desktop's
  // words, with clock times: this Today is not read again on its own, so an age would grow false as it sat.
  const detail = useWaitWords(waitDetailOf(cause, "phone"), "at");
  const causeLine = cause ? (
    <>
      <p className="dim" role="status" data-testid="today-cause">{causeSentence(cause)}</p>
      {detail ? (
        <div className="dim" data-testid="today-cause-detail">
          {detail.lines.map((line) => <p key={line}>{line}</p>)}
          {detail.details.length ? (
            <details>
              <summary>{WAIT_DETAILS_LABEL}</summary>
              {detail.details.map((line) => <p key={line}>{line}</p>)}
            </details>
          ) : null}
        </div>
      ) : null}
    </>
  ) : null;
  // As on the desktop: a book's questions offered are the day's news, so no "Nothing planned for today." above them;
  // above work under way the heading says no questions are ready yet, never "nothing".
  const offersQuestions = cause?.kind === "questions_ready" || cause?.kind === "questions_ready_with_section_work";
  const nothingPlanned = causeUnderway(cause) ? NO_QUESTIONS_YET : "Nothing planned for today.";
  // Questions held for the learner's OK: their own line, beside whatever the cause is. It opens nothing.
  const heldText = (empty || planDone) && library.data && cause?.kind !== "held" ? heldLine(library.data.sources) : null;
  const heldNote = heldText ? <p className="dim" role="status" data-testid="today-held">{heldText}</p> : null;
  useEffect(() => {
    if (planOff(query.data, query.error)) {
      onMode("queue");
      return;
    }
    if (query.data) onMode("plan");
    if (query.error) onError(query.error);
    // Reported once per failure.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query.data, query.error]);

  // UX fix stage 4 (F19): a draft left for Today is offered in every state of the plan, a failed read included, so it is
  // never behind a screen that does not show it. In the thumb zone, above the primary action, which stays the same.
  const resumeEntry = onResume ? (
    <button className="plain block" type="button" disabled={busy || choosing} onClick={onResume}>
      Resume your answer <span aria-hidden="true">▸</span>
    </button>
  ) : null;

  const data = query.data;
  const plan = data?.plan ?? null;

  async function handleTogglePauseDay() {
    if (!launchSurface) return;
    setPauseBusy(true);
    try {
      const action = launchSurface.streak.todayPaused ? "cancel" : "pause";
      const updated = await phone.setPauseDay({ day: launchSurface.streak.today, action, reason: "rest" });
      setLaunchSurface((current) => (current ? { ...current, streak: updated.streak } : current));
    } catch {
      // Soft adherence action: never block Today if offline or unavailable.
    } finally {
      setPauseBusy(false);
    }
  }

  function handleStartIgnition() {
    const itemId = launchSurface?.ignitionStep.practiceItemId ?? null;
    if (onStartIgnition) {
      onStartIgnition(itemId);
      return;
    }
    if (session) onNext();
    else onBegin(Math.max(1, Math.round(plan?.minutesBudget ?? 10)));
  }

  function handleStartWaitingItem(item: WaitingRoomCandidate) {
    setWaitingRoomOpen(false);
    if (onStartIgnition) {
      onStartIgnition(item.id);
      return;
    }
    if (session) onNext();
    else onBegin(Math.max(1, Math.round(plan?.minutesBudget ?? 10)));
  }

  async function handleDeferNotNow(item: WaitingRoomCandidate) {
    try {
      const res = await phone.deferNotNow({ practiceItemId: item.id, sessionId });
      setDeferredIds((current) => new Set([...current, item.id]));
      setWaitingNotice(
        res.triagePrompt ?? `Deferred for ${res.backoffDays} ${res.backoffDays === 1 ? "day" : "days"} — no penalty.`
      );
    } catch (error) {
      onError(error);
    }
  }

  if (waitingRoomOpen) {
    return (
      <>
        {waitingNotice ? (
          <p className="dim" role="status" data-testid="waiting-room-notice" style={{ maxWidth: "45rem", margin: "0.5rem auto 0" }}>
            {waitingNotice}
          </p>
        ) : null}
        <WaitingRoom
          items={waitingRoomItems}
          onStartItem={handleStartWaitingItem}
          onDeferNotNow={(item) => void handleDeferNotNow(item)}
          onExit={() => setWaitingRoomOpen(false)}
        />
      </>
    );
  }

  const adherenceStrip = launchSurface ? (
    <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 10 }}>
      <CalmRingsStrip
        rings={{
          showUp: launchSurface.rings.rings.showUp.progress,
          activeRecall: launchSurface.rings.rings.activeRecall.progress,
          readingSynthesis: launchSurface.rings.rings.readingSynthesis.progress
        }}
        streakLabel={launchSurface.streak.label}
        ignitionLabel={launchSurface.ignitionStep.ctaLabel || "Start 60s Ignition"}
        onStartIgnition={handleStartIgnition}
        onOpenWaitingRoom={() => {
          setWaitingNotice(null);
          setWaitingRoomOpen(true);
        }}
        busy={busy || choosing || pauseBusy}
      />
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
        {launchSurface.freshStart?.needed && launchSurface.freshStart.message ? (
          <span className="dim" role="status" data-testid="mobile-fresh-start">
            {launchSurface.freshStart.message}
          </span>
        ) : (
          <span />
        )}
        <button
          type="button"
          className="plain"
          data-testid="mobile-pause-day-toggle"
          aria-pressed={launchSurface.streak.todayPaused}
          disabled={busy || pauseBusy}
          onClick={() => void handleTogglePauseDay()}
          style={{ fontSize: 12, padding: "4px 10px", minHeight: "2rem" }}
        >
          {launchSurface.streak.todayPaused ? "Cancel rest day" : "Pause / Rest Day"}
        </button>
      </div>
    </div>
  ) : null;

  if (!data || !plan) {
    return (
      <div className="screen">
        <h1>Today</h1>
        {adherenceStrip}
        {query.error
          ? <p className="dim" role="status">Today's plan couldn't be read.</p>
          : <Waiting testId="plan-wait" line={WAITING_COPY.readingPlan} />}
        {query.error || resumeEntry ? (
          <div className="actions">
            {resumeEntry}
            {query.error ? (
              <button className="primary block" type="button" onClick={() => void query.refetch().catch(() => undefined)}>Try again</button>
            ) : null}
          </div>
        ) : null}
      </div>
    );
  }

  const waiting = waitingForDesktop(data);
  const step = stepOf(data);
  // What comes next, dated. The finish says it as read at the session's end while that is
  // still today in the plan's calendar; otherwise (no finish, or the day has turned) Today says it as read now, once
  // the plan is done or holds nothing, leaving what is being written to a book's own line when one shows.
  const snapshot = finished && !session && finished.nextPractice
    && (!nextPractice || nextPractice.calendar.today === finished.nextPractice.calendar.today) ? finished.nextPractice : null;
  // A question from the reading kept for a check is named as such where the books were read (an empty or done day).
  const keptItemIds = readingItemIds(library.data?.sources);
  const snapshotLines = nextPracticeLines(snapshot, { finish: true, keptItemIds });
  const finishedLine = finished && !session ? (
    <>
      <p className="banner" role="status">
        Session finished: {finished.attemptsRecorded} {finished.attemptsRecorded === 1 ? "answer" : "answers"}.
      </p>
      {snapshotLines.length ? (
        <div className="dim" data-testid="session-next">
          {snapshotLines.map((line) => <p key={line}>{line}</p>)}
        </div>
      ) : null}
    </>
  ) : null;
  const nextLines = (lines: string[]) => (!snapshot && lines.length ? (
    <div className="dim" role="status" data-testid="today-next">
      {lines.map((line) => <p key={line}>{line}</p>)}
    </div>
  ) : null);
  const todayNext = nextLines(nextPracticeLines(nextPractice, { writing: cause === null, keptItemIds }));

  async function chooseMinutes(minutes: number) {
    setMinutesBusy(true);
    try {
      setQueryData(planKey(sessionId), await phone.setPlanMinutes(minutes, sessionId), [TAG.queue]);
    } catch (error) {
      onError(error);
    } finally {
      setMinutesBusy(false);
    }
  }

  const held = step?.kind === "held_for_desktop" ? step : null;
  if (plan.status !== "open" || held?.stopOffer) {
    // J5: the stop offer, in both directions. "Keep going" is the primary action; the stop is the engine's.
    // A stop drawn while work waits for the desktop is offered the same way: the plan stays open for
    // that work, and Keep going overrides the stop in place (Codex re-review of V2, F7).
    return (
      <div className="screen">
        <h1>Today</h1>
        {finishedLine}
        {adherenceStrip}
        {offersQuestions ? null : <p data-testid="today-sentence">{causeLine ? nothingPlanned : doneLine(data)}</p>}
        {causeLine}
        {heldNote}
        {todayNext}
        {waiting ? <p className="dim" role="status">{waiting}</p> : null}
        <div className="actions">
          {resumeEntry}
          <button className="primary block" type="button" disabled={busy} onClick={() => onKeepGoing(false)}>Keep going</button>
          <div className="row">
            {session ? <button className="plain" type="button" disabled={busy} onClick={() => onKeepGoing(true)}>Done for today</button> : null}
          </div>
        </div>
      </div>
    );
  }

  const why = currentWhy(plan);
  const sentence = planSentence(plan);
  return (
    <div className="screen">
      <h1>Today</h1>
      {finishedLine}
      {adherenceStrip}
      <p data-testid="today-sentence">
        {held && !sentence ? "Nothing here for the phone right now." : sentence ?? (offersQuestions ? "" : nothingPlanned)}{" "}
        <WhyLink why={why.why} details={why.details} explainId={why.decisionId} />
      </p>
      {!held && !sentence ? causeLine : null}
      {!held && !sentence && empty ? heldNote : null}
      {!held && !sentence && empty ? todayNext : null}
      <RouterLine decision={data.routerDecision} explainId={why.decisionId} />
      {waiting ? <p className="dim" role="status">{waiting}</p> : null}
      {/* IH6: the desktop's open workbench holds what a read would decide; the phone's Next is an explicit step and decides. */}
      {plan.questionInProgress && !choosing ? (
        <p className="dim" role="status" data-testid="today-in-progress">A question is in progress on the desktop. Next here goes on without it.</p>
      ) : null}
      {choosing ? <Waiting testId="choosing-wait" line={WAITING_COPY.choosingNext} /> : null}
      {!session && plan.minuteChoices.length ? (
        <div className="chips" aria-label="Minutes today">
          {plan.minuteChoices.map((minutes) => (
            <button
              key={minutes}
              className="plain"
              type="button"
              aria-pressed={minutes === plan.rememberedMinutes}
              disabled={busy || minutesBusy || minutes === plan.rememberedMinutes}
              onClick={() => void chooseMinutes(minutes)}
            >
              {minutes} min
            </button>
          ))}
        </div>
      ) : null}
      <div className="actions">
        {resumeEntry}
        {session ? (
          <button className="primary block" type="button" disabled={busy || choosing} onClick={() => onNext()}>Next</button>
        ) : (
          <button className="primary block" type="button" disabled={busy} onClick={() => onBegin(Math.max(1, Math.round(plan.minutesBudget)))}>Begin</button>
        )}
        <div className="row">
          {session && held?.firstHeldItemId ? (
            <button className="plain" type="button" disabled={busy || choosing} onClick={() => onNext(held.firstHeldItemId)}>Skip it</button>
          ) : null}
          {session ? <button className="plain" type="button" disabled={busy} onClick={onEnd}>End session</button> : null}
        </div>
        {session && onSomethingElse && query.data?.somethingElse ? (
          <SomethingElse sessionId={session.sessionId} surface="phone_today" onServed={onSomethingElse}
                         onAgreed={() => onNext()} onError={onError} />
        ) : null}
      </div>
    </div>
  );
}
