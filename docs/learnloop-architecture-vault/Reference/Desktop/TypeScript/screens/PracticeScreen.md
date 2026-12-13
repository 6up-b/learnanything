---
title: "Desktop module · src/screens/PracticeScreen.tsx"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.screens.PracticeScreen"
language: "TypeScript"
area: "TypeScript/screens"
source_path: "apps/learnloop-tauri/src/screens/PracticeScreen.tsx"
source_paths:
  - "apps/learnloop-tauri/src/screens/PracticeScreen.tsx"
activation_kind: "entry-reachable build graph"
activation_evidence: "A static TypeScript import path reaches this file from the Vite entry src/main.tsx."
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/reference/module"
  - "learnloop/desktop"
  - "learnloop/desktop/typescript"
  - "refactor/active"
---

# `src/screens/PracticeScreen.tsx`

Area: [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Implements the `PracticeScreen` routed desktop screen and coordinates its learner-facing workflow state.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/screens/PracticeScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.tsx) |
| Source lines | 3468 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/screens/_area|TypeScript/screens]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/screens/PracticeScreen|src/screens/PracticeScreen.tsx]]

## Public API

- `export const DEFERRED_COPY = Object.freeze(` — const, line 143
- `export function notRightNowLabel(options:` — function, line 149
- `export function PracticeScreen(` — function, line 153
- `export function helpRecordLine(` — function, line 3357

## Internal implementation anchors

- `const WORK_IN_STEPS_KEY = "ll.workbench.workInSteps"` — const, line 63
- `function rememberedWorkInSteps(): boolean` — function, line 64
- `function rememberWorkInSteps(on: boolean): void` — function, line 71
- `type CommittedAttemptRecovery =` — type, line 80
- `type PracticeCheckpointIdentity =` — type, line 86
- `function committedAttemptRecovery(error: unknown): CommittedAttemptRecovery | null` — function, line 91
- `const command = getCommandError(error)` — const, line 92
- `const details = command.details as` — const, line 96
- `const attemptId = details.attempt_id ?? details.attemptId` — const, line 102
- `const attemptType = details.attempt_type ?? details.attemptType` — const, line 104
- `function activeProbeContract(contract: ProbeContractDto): ProbeContractDto | null` — function, line 115
- `const restrictions = contract.restrictions` — const, line 125
- `const originalPageOpen = useRef(false)` — const, line 297
- `const ratingTap = algoConfig().ratingTap` — const, line 324
- `const firstHint = useFirstHintProgress(` — const, line 331
- `const firstHintRef = useRef(firstHint.value)` — const, line 333
- `const hintSeenRef = useRef(hintSeen)` — const, line 340
- `const seeHint = useCallback(()` — const, line 342
- `const fallbackRequired = !item?.assessmentHold && fallbackRequested` — const, line 344
- `const selfGradeVisible = !item?.assessmentHold && selfGradeRequested` — const, line 349
- `const simple = simplePracticeFeedback()` — const, line 360
- `const disclosedRef = useRef(disclosed)` — const, line 373
- `const mountedRef = useRef(true)` — const, line 379
- `const proposalOriginRef = useRef(proposalOrigin)` — const, line 381
- `const submissionId = useRef(restoredSubmissionId?.trim() || crypto.randomUUID())` — const, line 383
- `const latestDraft = useRef(` — const, line 384
- `const suppressDraftFlush = useRef(false)` — const, line 401
- `const vaultFrozen = useRef(false)` — const, line 402
- `const reloadOnResume = useRef(false)` — const, line 406
- `const deferAvailable = typeof api.practiceDeferNotNow === "function"` — const, line 415
- `const draftWrites = useRef<Promise<unknown>>(Promise.resolve())` — const, line 416
- `const isTeachBack = item?.practiceMode === "teach_back"` — const, line 417
- `const teachBackRef = useRef(true)` — const, line 422
- `const teachBackActive = item ? item.practiceMode === "teach_back" : Boolean(restoredTeachBack)` — const, line 427
- `const openedAtMs = useRef(Date.now())` — const, line 434
- `const elapsedSeconds = ()` — const, line 440
- `const activeClock = useAttemptClock()` — const, line 448
- `const attemptProgressRef = useRef<AttemptProgress>("no_draft")` — const, line 457
- `const stepsWorkRef = useRef<string | null>(null)` — const, line 461
- `const onStepsWork = useCallback((workMd: string)` — const, line 462
- `const askState = ():` — const, line 463
- `const steps = stepsWorkRef.current` — const, line 464
- `const askStateRef = useRef(askState)` — const, line 471
- `const panelOn = algoConfig().ask !== null` — const, line 482
- `const openAsk = (options?:` — const, line 499
- `const openAskRef = useRef(openAsk)` — const, line 525
- `const editorSlotRef = useRef<HTMLDivElement>(null)` — const, line 539
- `const belowRef = useRef<HTMLDivElement>(null)` — const, line 540
- `const recomputeEditorMax = useCallback(()` — const, line 543
- `const slot = editorSlotRef.current` — const, line 544
- `const below = belowRef.current?.offsetHeight ?? 0` — const, line 546
- `const sessionMovedRef = useRef(sessionMoved)` — const, line 570
- `const deferralFreeze = useRef(false)` — const, line 575
- `const draftSavingDisabled = ()` — const, line 579
- `const saveDraft = useCallback(()` — const, line 583
- `const draft = latestDraft.current` — const, line 584
- `const write = draftWrites.current.catch(()` — const, line 585
- `const flushDraft = useCallback(async ()` — const, line 591
- `const settleDraftForVaultSwitch = useCallback(async ()` — const, line 603
- `const adaptive = algoConfig().adaptiveHints` — const, line 615
- `const answerRef = useRef(answer)` — const, line 617
- `const adaptiveHints = useAdaptiveHints(` — const, line 619
- `const deliveredHints = adaptiveHints.entries.length` — const, line 639
- `const frozen = restoredDisclosure ?` — const, line 675
- `let cancelled = false` — let, line 697
- `const abandonLoad = ()` — const, line 709
- `const recoverOrLoad = async ()` — const, line 716
- `const retryKey = restoredSubmissionId?.trim()` — const, line 717
- `const recovery = await api.recoverPracticeSubmission(` — const, line 720
- `const recoveredItem = await api.getPracticeItem(practiceItemId).catch(()` — const, line 730
- `const routed = await routeAfterAttempt(recovery.result, recoveredItem, abandonLoad)` — const, line 735
- `const recovery = committedAttemptRecovery(error)` — const, line 748
- `const timer = setTimeout(()` — const, line 792
- `const frozen = disclosedRef.current` — const, line 809
- `const practiceReady = item !== null && probeLoadState === "ready"` — const, line 821
- `const probeActive = Boolean(probe?.active && probe.presentationId)` — const, line 822
- `const notRightNow = item?.notRightNow ?? null` — const, line 826
- `const canDefer = deferAvailable && Boolean(notRightNow?.offered) && !isTeachBack && !probeActive && !selfGradeVisible` — const, line 827
- `const deferReplacesSkip = canDefer && Boolean(notRightNow?.letsGo)` — const, line 829
- `const deferKeys = [ ...(canDefer ? [` — const, line 830
- `const interactionReady = practiceReady && committedRecovery === null && !vaultChanging && !sessionMoved` — const, line 835
- `const workbenchAvailable = algoConfig().workbench && practiceReady && committedRecovery === null && !probeActive && !isTeachBack && !redo && !primed` — const, line 841
- `const workbenchOffered = workbenchAvailable && !vaultChanging` — const, line 842
- `const wbAutoOpened = useRef(false)` — const, line 851
- `const wbOrigin = planPresentationId ? "plan" : "practice"` — const, line 852
- `const wbEntry = wbOrigin === "plan" ? "plan" : "practice_screen"` — const, line 853
- `const hintsUsedRef = useRef(hintsUsed)` — const, line 857
- `const carriedRef = useRef(` — const, line 861
- `const serveRef = useRef(` — const, line 864
- `const enteringSteps = useRef(false)` — const, line 873
- `const transition = useRef(` — const, line 878
- `const stepsShown = useRef(false)` — const, line 879
- `const beginTransition = useCallback((): number | null` — const, line 880
- `const endTransition = useCallback((token: number)` — const, line 885
- `const handOff = useCallback(async (): Promise<number>` — const, line 888
- `const handOffFailed = useCallback((token: number, heldAt: number | undefined)` — const, line 893
- `const showSteps = useCallback((next: WorkbenchSessionDto)` — const, line 898
- `const openWorkbench = useCallback(async ()` — const, line 902
- `const token = beginTransition()` — const, line 904
- `let heldAt: number | undefined` — let, line 906
- `const result = await api.workbenchOpen(` — const, line 909
- `const resumeWorkbench = useCallback(async (entry: WorkbenchSummaryDto)` — const, line 925
- `const token = beginTransition()` — const, line 926
- `let heldAt: number | undefined` — let, line 928
- `const result = await api.workbenchOpen(` — const, line 933
- `const backToAnswerBox = useCallback((closing: WorkbenchSessionDto | null)` — const, line 947
- `const carried = closing?.carriedHints ?? 0` — const, line 950
- `const earlier = closing?.earlierOpened === true` — const, line 958
- `const refreshWbItemSessions = useCallback(()` — const, line 969
- `const itemId = item.id` — const, line 971
- `const wbItemSessions = item && wbItems.itemId === item.id ? wbItems.sessions : []` — const, line 989
- `const assistPending = workbenchOffered && item !== null && (wbItems.itemId !== item.id || wbItems.state === "pending")` — const, line 991
- `const assistLookupFailed = workbenchOffered && item !== null && wbItems.itemId === item.id && wbItems.state === "failed"` — const, line 992
- `const assistPendingRef = useRef(assistPending)` — const, line 993
- `const wbOpenEntry = wbItemSessions.find((entry)` — const, line 995
- `const stepsMode = workbenchAvailable && wbSession !== null` — const, line 996
- `const bookCarried = bookLeft || wbItemSessions.some((entry)` — const, line 1008
- `const bookCounts = bookCarried || pageSeen` — const, line 1012
- `const earlierCounted = earlierCountedFor !== null && earlierCountedFor === submissionId.current` — const, line 1016
- `const answerHints = hintsUsed + (bookCounts ? 1 : 0)` — const, line 1017
- `const onKey = (event: KeyboardEvent)` — const, line 1041
- `const ctrl = event.ctrlKey || event.metaKey` — const, line 1072
- `const onResize = ()` — const, line 1128
- `const observer = new ResizeObserver(()` — const, line 1130
- `const scorePreview = useMemo(()` — const, line 1138
- `let score = Math.round(Object.values(selfGrade.criterionPoints).reduce((sum, value)` — let, line 1140
- `const fatal = item.rubric.fatalErrors.find((candidate)` — const, line 1143
- `const assessmentHold = item?.assessmentHold ?? null` — const, line 1154
- `const onYourOwnCheck = item?.activeFollowupKind === "cold_retry" || item?.activeFollowupKind === "certification_cold_probe" || assessmentHold !== null` — const, line 1157
- `const intentCheck = (probeActive ? probe?.intentCheck : undefined) ?? item?.intentCheck ?? null` — const, line 1170
- `const asPrinted = useAsPrinted(assessmentHold ? undefined : item?.id)` — const, line 1178
- `const originalPageOffered = !probeActive && !onYourOwnCheck && !isTeachBack && !intentCheck?.locatorsHidden` — const, line 1179
- `function openOriginalPage(target:` — function, line 1180
- `const coldTakeStep = onYourOwnCheck && Boolean(intentCheck?.helpHeader) && assessmentHold === null` — const, line 1191
- `const coldCheck = Boolean(intentCheck?.cold) || onYourOwnCheck` — const, line 1192
- `const lessonReplyLineMayShow = item !== null && probeLoadState === "ready" && !probeActive && !assessmentHold && !isTeachBack && !onYourOwnCheck && !intentCheck?.cold && !primed` — const, line 1203
- `const readLessonReplyLine = useCallback( ()` — const, line 1208
- `const showLessonReplyLine = lessonReplyLineMayShow && !intentCheck?.banner && (lessonReplyReadAgain ?? item?.lessonReplyLine) === true` — const, line 1215
- `function practiceAskTarget(extra?: Partial<AskTarget>): AskTarget` — function, line 1220
- `function onFigureEvent(event: PanelFigureEvent)` — function, line 1239
- `function onAskAnswered(answered:` — function, line 1244
- `const refreshHelpRecord = useCallback(()` — const, line 1252
- `const key = submissionId.current` — const, line 1254
- `const shownHintCount = adaptiveHints.entries.length` — const, line 1268
- `const takeWorkedFromAsk = adaptive && !probeActive && !isTeachBack ? (level: 4 | 5)` — const, line 1275
- `const askReturnFocus = useRef<HTMLElement | null>(null)` — const, line 1280
- `function closeDockedAsk()` — function, line 1284
- `const back = askReturnFocus.current` — const, line 1286
- `function onEarlierOpened()` — function, line 1291
- `const key = submissionId.current` — const, line 1293
- `function revealHint()` — function, line 1302
- `function revealAuthoredHint()` — function, line 1334
- `async function revealAuthoredAt(index: number): Promise<string | null>` — function, line 1350
- `const recorded = await Promise.resolve(api.recordHintReveal?.(` — const, line 1359
- `async function stopDiagnosing()` — function, line 1369
- `const stopped = await api.stopProbeDiagnosing(item.id)` — const, line 1372
- `const askTutor = ()` — const, line 1376
- `async function routeAfterAttempt( result: AttemptResultDto, recoveredItem: PracticeItemDetail | null = item, cancelled: ()` — function, line 1389
- `const learningObjectId = recoveredItem?.learningObjectId ?? result.learningObjectId` — const, line 1395
- `const learningObjectTitle = recoveredItem?.learningObjectTitle ?? result.learningObjectId` — const, line 1396
- `let next: Awaited<ReturnType<typeof nextDiagnosticItem>> | null = null` — let, line 1411
- `const blockEnd = await api.endProbeBlockForAnswer(result.attemptId)` — const, line 1431
- `const ended = getCommandError(error)?.code === "probe_block_not_open"` — const, line 1440
- `function pressStuck()` — function, line 1452
- `const editor = editorSlotRef.current?.querySelector<HTMLElement>("[role=textbox]")` — const, line 1455
- `async function freezeBeforeSelfGrade(itemId: string, key: string): Promise<void>` — function, line 1462
- `const frozen =` — const, line 1464
- `async function submit(gradeOverride?: SelfGradeInputDto)` — function, line 1483
- `const submittedItemId = item.id` — const, line 1485
- `const submittedKey = submissionId.current` — const, line 1486
- `const grade = gradeOverride ?? selfGrade` — const, line 1489
- `const emptyStuck = stuck && !answer.trim() && !whyLine.trim() && !redo` — const, line 1492
- `const validation = emptyStuck ?` — const, line 1505
- `const result = await api.submitAttempt(` — const, line 1515
- `const routed = await routeAfterAttempt(result, item, ()` — const, line 1565
- `const recovery = committedAttemptRecovery(error)` — const, line 1568
- `const command = getCommandError(error)` — const, line 1577
- `async function skip()` — function, line 1598
- `const skippedIdentity =` — const, line 1600
- `async function deferNotNow()` — function, line 1614
- `const deferredIdentity =` — const, line 1616
- `const raw = await api.practiceDeferNotNow(` — const, line 1625
- `const result = parseDeferralResult(raw)` — const, line 1631
- `async function acknowledgeCheckpoint(practiceItemId: string, expectedSubmissionId: string): Promise<boolean>` — function, line 1648
- `const result = await api.acknowledgePracticeSubmission(` — const, line 1651
- `const loadError = itemLoadError ?? probeLoadError` — const, line 1666
- `const wait = deferredWait` — const, line 1668
- `const diagnostic = committedRecovery.attemptType === "diagnostic_probe" || probeActive` — const, line 1717
- `const dockedPanel = dockedAsk && panelOn && !stepsMode ? ( <AskOverlay variant="docked" target=` — const, line 1807
- `const on = answerConfidence === level` — const, line 2632
- `const locked = submitting || selfGradeVisible` — const, line 2633
- `function TeachBackConversation(` — function, line 2751
- `const startedRef = useRef(false)` — const, line 2780
- `const transcriptRef = useRef<HTMLDivElement | null>(null)` — const, line 2781
- `const activeClock = useAttemptClock()` — const, line 2784
- `const clockKey = `teach_back:$` — const, line 2785
- `const lastRole = turns.length > 0 ? turns[turns.length - 1].role : null` — const, line 2790
- `const needsText = turns.length === 0 || lastRole === "ai"` — const, line 2794
- `const start = useCallback(()` — const, line 2796
- `const node = transcriptRef.current` — const, line 2826
- `async function send(finish = false)` — function, line 2830
- `const text = input.trim()` — const, line 2832
- `const result = await api.submitTeachBackTurn(` — const, line 2838
- `const onKey = (event: KeyboardEvent)` — const, line 2866
- `const submitLabel = turns.length === 0 ? "Start teaching" : lastRole === "learner" ? "Continue" : "Send answer"` — const, line 2877
- `const questionsAnswered = asked > 0 && lastRole === "learner"` — const, line 2879
- `function gradeFromParts( item: PracticeItemDetail, base: SelfGradeInputDto, got: (criterionId: string)` — function, line 2996
- `function PlainSelfGrade(` — function, line 3015
- `const criteria = item.rubric?.criteria ?? []` — const, line 3052
- `const fullAnswer = expectedAnswerText(item.expectedAnswer).trim()` — const, line 3053
- `const exposure = useAnswerExposure(exposureKey, showFullAnswer && Boolean(fullAnswer), recordDisplay)` — const, line 3058
- `function SelfGradePanel(` — function, line 3114
- `const awarded = value.criterionPoints[criterion.id] ?? 0` — const, line 3145
- `const docked = awarded < criterion.points` — const, line 3146
- `const points = Number(event.target.value)` — const, line 3162
- `const stillDocked = points < criterion.points` — const, line 3163
- `function CriterionErrorPicker(` — function, line 3227
- `const selected = new Set( (value.errorAttributions ?? []).filter((a)` — const, line 3238
- `const toggle = (errorType: string)` — const, line 3241
- `const list = value.errorAttributions ?? []` — const, line 3242
- `const exists = list.some((a)` — const, line 3243
- `const relevant = candidates.filter((c)` — const, line 3251
- `const others = candidates.filter((c)` — const, line 3252
- `const chip = (c: CandidateErrorTypeDto)` — const, line 3253
- `function prunedAttributions(item: PracticeItemDetail, grade: SelfGradeInputDto): SelfGradeErrorAttributionDto[]` — function, line 3290
- `const docked = new Set( (item.rubric?.criteria ?? []) .filter((criterion)` — const, line 3291
- `const NON_RECORDING_ATTEMPT_TYPES: ReadonlySet<AttemptType> = new Set(["guided_walkthrough", "skip"])` — const, line 3302
- `function defaultAttemptType(allowed: readonly AttemptType[]): AttemptType` — function, line 3304
- `function RedoWhatToFix(` — function, line 3317
- `function composeRedoAnswer(prefix: string, redoText: string): string` — function, line 3335
- `const suffix = redoText.replace(/^[ \t]+/, "")` — const, line 3336
- `function recordHintReveal(input: Parameters<typeof api.recordHintReveal>[0]): void` — function, line 3345
- `const parts: string[] = []` — const, line 3371
- `const worked = (entries ?? []).filter((entry)` — const, line 3376
- `const plain = Math.max(0, hints - worked.length)` — const, line 3377
- `let clientOnly: number` — let, line 3390
- `let clientWorked: number[] = []` — let, line 3391
- `const listedIds = new Set(server.items.map((entry)` — const, line 3396
- `const unlisted = entries.filter((entry)` — const, line 3397
- `const serverHints = server.items.filter((entry)` — const, line 3401
- `const listed = new Set<string>()` — const, line 3405
- `function chooseAttemptType(allowed: readonly AttemptType[], hintsUsed: number): AttemptType` — function, line 3436
- `const allows = (type: AttemptType)` — const, line 3437
- `function validateSelfGrade( item: PracticeItemDetail, value: SelfGradeInputDto, required: boolean ): Record<string, string>` — function, line 3442
- `const errors: Record<string, string> =` — const, line 3448
- `const points = value.criterionPoints[criterion.id]` — const, line 3450
- `function answerBoxCap(slot: HTMLElement, below: number): number` — function, line 3463
- `const scroller = slot.closest(".screen-scroll") as HTMLElement | null` — const, line 3464
- `const keybar = (document.querySelector(".keybar") as HTMLElement | null)?.offsetHeight ?? 36` — const, line 3465
- `const visible = scroller && scroller.clientHeight > 0 ? scroller.clientHeight : window.innerHeight - keybar` — const, line 3466

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `PracticeScreen`; references `PracticeScreen`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `AttemptProgress`, `AttemptResultDto`, `AttemptType`, `CandidateErrorTypeDto`, `DifficultyRating`, `FirstHintProgress`, `HelpRecordDto`, `NotRightNowDto`, `PracticeItemDetail`, `ProbeBlockEndDto`, `ProbeContractDto`, `RubricCriterionDto`, `SelfGradeDisclosureDto`, `SelfGradeErrorAttributionDto`, `SelfGradeInputDto`, `SessionSnapshot`, `TeachBackStateDto`, `TeachBackTurnDto`, `WorkbenchSessionDto`, `WorkbenchSummaryDto`
- [[Reference/Desktop/TypeScript/app/algoConfig|src/app/algoConfig.ts]] — import-or-re-export; imports `STUCK_PROMPT_TEXT`, `STUCK_TO_TEACH_LINE`, `algoConfig`, `masteryTone`, `setAdaptiveHelpStyle`
- [[Reference/Desktop/TypeScript/app/checkHandoff|src/app/checkHandoff.ts]] — import-or-re-export; imports `CheckHandoff`, `STOP_AND_TEACH_LABEL`, `handoffOpensLesson`
- [[Reference/Desktop/TypeScript/app/keyboard|src/app/keyboard.ts]] — import-or-re-export; imports `isTypingTarget`
- [[Reference/Desktop/TypeScript/app/keymap|src/app/keymap.ts]] — import-or-re-export; imports `screenLeavesKey`
- [[Reference/Desktop/TypeScript/app/practiceFeedback|src/app/practiceFeedback.ts]] — import-or-re-export; imports `expectedAnswerText`, `simplePracticeFeedback`
- [[Reference/Desktop/TypeScript/app/routerDecisionPoll|src/app/routerDecisionPoll.ts]] — import-or-re-export; imports `nextDiagnosticItem`
- [[Reference/Desktop/TypeScript/app/useCloseWithFlush|src/app/useCloseWithFlush.ts]] — import-or-re-export; imports `useCloseWithFlush`
- [[Reference/Desktop/TypeScript/app/useReadAgainOnReturn|src/app/useReadAgainOnReturn.ts]] — import-or-re-export; imports `useReadAgainOnReturn`
- [[Reference/Desktop/TypeScript/app/vaultTransition|src/app/vaultTransition.ts]] — import-or-re-export; imports `registerVaultDraft`
- [[Reference/Desktop/TypeScript/components/AsPrinted|src/components/AsPrinted.tsx]] — import-or-re-export; imports `AS_PRINTED_COPY`, `AsPrinted`, `OriginalPageLink`, `printedPageLabel`, `useAsPrinted`
- [[Reference/Desktop/TypeScript/components/AskOverlay|src/components/AskOverlay.tsx]] — import-or-re-export; imports `AskOverlay`, `AskTarget`
- [[Reference/Desktop/TypeScript/components/CardControls|src/components/CardControls.tsx]] — import-or-re-export; imports `CardControls`
- [[Reference/Desktop/TypeScript/components/DockedAsk|src/components/DockedAsk.tsx]] — import-or-re-export; imports `DockedAsk`
- [[Reference/Desktop/TypeScript/components/HeldNotice|src/components/HeldNotice.tsx]] — import-or-re-export; imports `HeldNotice`
- [[Reference/Desktop/TypeScript/components/ItemPresentation|src/components/ItemPresentation.tsx]] — import-or-re-export; imports `ItemPresentation`
- [[Reference/Desktop/TypeScript/components/OpenInSource|src/components/OpenInSource.tsx]] — import-or-re-export; imports `OpenInSource`
- [[Reference/Desktop/TypeScript/components/PlainParts|src/components/PlainParts.tsx]] — import-or-re-export; imports `DetailsToggle`, `PrimaryAction`, `QuietAction`, `VoicePanel`, `quietLine`, `quietLink`
- [[Reference/Desktop/TypeScript/components/Waiting|src/components/Waiting.tsx]] — import-or-re-export; imports `Waiting`
- [[Reference/Desktop/TypeScript/components/askFigures|src/components/askFigures.tsx]] — import-or-re-export; imports `PANEL_FIGURE_COPY`, `PanelFigureEvent`
- [[Reference/Desktop/TypeScript/components/askPanel|src/components/askPanel.tsx]] — import-or-re-export; imports `ASK_COPY`
- [[Reference/Desktop/TypeScript/components/term|src/components/term.tsx]] — import-or-re-export; imports `BlockBar`, `COLOR`, `FONT_MONO`, `Faint`, `TermSelect`, `modePillColor`
- [[Reference/Desktop/TypeScript/components/ui|src/components/ui.tsx]] — import-or-re-export; imports `Card`, `EntityLink`, `KeyBar`, `Pill`, `SectionHeader`
- [[Reference/Desktop/TypeScript/copy/heldNotice|src/copy/heldNotice.ts]] — import-or-re-export; imports `HELD_GRADING_UNAVAILABLE`
- [[Reference/Desktop/TypeScript/copy/lessonReplies|src/copy/lessonReplies.ts]] — import-or-re-export; imports `LESSON_REPLY_PRACTICE_LINE`
- [[Reference/Desktop/TypeScript/copy/refusals|src/copy/refusals.ts]] — import-or-re-export; imports `NO_ASK_SHORT_CHECK`, `NO_ASK_TEACH_BACK`, `NO_HINTS_ON_YOUR_OWN`, `NO_HINTS_SHORT_CHECK`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`
- [[Reference/Desktop/TypeScript/errors|src/errors.ts]] — import-or-re-export; imports `errorMessage`, `getCommandError`
- [[Reference/Desktop/TypeScript/render/MarkdownMath|src/render/MarkdownMath.tsx]] — import-or-re-export; imports `MarkdownMath`
- [[Reference/Desktop/TypeScript/render/MathLiveEditor|src/render/MathLiveEditor.tsx]] — import-or-re-export; imports `MathLiveEditor`
- [[Reference/Desktop/TypeScript/screens/feedback/FeedbackSurface|src/screens/feedback/FeedbackSurface.tsx]] — import-or-re-export; imports `AnswerWaiting`, `RedoContext`
- [[Reference/Desktop/TypeScript/screens/feedback/answerExposure|src/screens/feedback/answerExposure.ts]] — import-or-re-export; imports `RecordDisplay`, `useAnswerExposure`
- [[Reference/Desktop/TypeScript/screens/practice/DifficultyRatingTap|src/screens/practice/DifficultyRatingTap.tsx]] — import-or-re-export; imports `DifficultyRatingTap`
- [[Reference/Desktop/TypeScript/screens/practice/HintPanel|src/screens/practice/HintPanel.tsx]] — import-or-re-export; imports `HintPanel`
- [[Reference/Desktop/TypeScript/screens/practice/WhyThisItem|src/screens/practice/WhyThisItem.tsx]] — import-or-re-export; imports `WhyThisItem`
- [[Reference/Desktop/TypeScript/screens/practice/useAdaptiveHints|src/screens/practice/useAdaptiveHints.ts]] — import-or-re-export; imports `useAdaptiveHints`
- [[Reference/Desktop/TypeScript/screens/practice/useFirstHintProgress|src/screens/practice/useFirstHintProgress.ts]] — import-or-re-export; imports `useFirstHintProgress`
- [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|src/screens/today/useAdherenceSurface.ts]] — import-or-re-export; imports `PracticeDeferralResult`, `parseDeferralResult`
- [[Reference/Desktop/TypeScript/screens/useAttemptClock|src/screens/useAttemptClock.ts]] — import-or-re-export; imports `useAttemptClock`
- [[Reference/Desktop/TypeScript/screens/workbench/Workbench|src/screens/workbench/Workbench.tsx]] — import-or-re-export; imports `Workbench`

### Assets, platform, and third-party dependencies

- Imported packages/crates: `react`

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/workbench/switchOff.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/workbench/switchOff.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/today/AdherenceWiring.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/AdherenceWiring.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.workbench.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.workbench.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.waiting.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.waiting.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.refusals.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.refusals.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.phase4.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.phase4.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/PracticeScreen.ownerCapture1025.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.ownerCapture1025.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [tests/test_large_practice_flow.py](../../../../../../tests/test_large_practice_flow.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_sidecar_contract.py](../../../../../../tests/test_sidecar_contract.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.
- [tests/test_practice_information.py](../../../../../../tests/test_practice_information.py) — related cross-boundary behavior contract; it does **not** directly execute this source module.

## Modification guidance

- Change rendering, local interaction state, accessibility, or screen composition here; keep learning policy in the Python owning domain.
- When a request or response shape changes, update `src/api/dto.ts`, `src/api/client.ts`, the Rust command bridge, and the matching Python sidecar handler as one contract change.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/screens/PracticeScreen.tsx](../../../../../../apps/learnloop-tauri/src/screens/PracticeScreen.tsx) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
