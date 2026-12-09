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
| Source lines | 3417 |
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

- `export const DEFERRED_COPY = Object.freeze(` — const, line 141
- `export function notRightNowLabel(options:` — function, line 147
- `export function PracticeScreen(` — function, line 151
- `export function helpRecordLine(` — function, line 3306

## Internal implementation anchors

- `const WORK_IN_STEPS_KEY = "ll.workbench.workInSteps"` — const, line 61
- `function rememberedWorkInSteps(): boolean` — function, line 62
- `function rememberWorkInSteps(on: boolean): void` — function, line 69
- `type CommittedAttemptRecovery =` — type, line 78
- `type PracticeCheckpointIdentity =` — type, line 84
- `function committedAttemptRecovery(error: unknown): CommittedAttemptRecovery | null` — function, line 89
- `const command = getCommandError(error)` — const, line 90
- `const details = command.details as` — const, line 94
- `const attemptId = details.attempt_id ?? details.attemptId` — const, line 100
- `const attemptType = details.attempt_type ?? details.attemptType` — const, line 102
- `function activeProbeContract(contract: ProbeContractDto): ProbeContractDto | null` — function, line 113
- `const restrictions = contract.restrictions` — const, line 123
- `const originalPageOpen = useRef(false)` — const, line 292
- `const ratingTap = algoConfig().ratingTap` — const, line 319
- `const firstHint = useFirstHintProgress(` — const, line 326
- `const firstHintRef = useRef(firstHint.value)` — const, line 328
- `const hintSeenRef = useRef(hintSeen)` — const, line 335
- `const seeHint = useCallback(()` — const, line 337
- `const fallbackRequired = !item?.assessmentHold && fallbackRequested` — const, line 339
- `const selfGradeVisible = !item?.assessmentHold && selfGradeRequested` — const, line 344
- `const simple = simplePracticeFeedback()` — const, line 355
- `const disclosedRef = useRef(disclosed)` — const, line 368
- `const mountedRef = useRef(true)` — const, line 374
- `const proposalOriginRef = useRef(proposalOrigin)` — const, line 376
- `const submissionId = useRef(restoredSubmissionId?.trim() || crypto.randomUUID())` — const, line 378
- `const latestDraft = useRef(` — const, line 379
- `const suppressDraftFlush = useRef(false)` — const, line 396
- `const vaultFrozen = useRef(false)` — const, line 397
- `const reloadOnResume = useRef(false)` — const, line 401
- `const deferAvailable = typeof api.practiceDeferNotNow === "function"` — const, line 410
- `const draftWrites = useRef<Promise<unknown>>(Promise.resolve())` — const, line 411
- `const isTeachBack = item?.practiceMode === "teach_back"` — const, line 412
- `const teachBackRef = useRef(true)` — const, line 417
- `const teachBackActive = item ? item.practiceMode === "teach_back" : Boolean(restoredTeachBack)` — const, line 422
- `const openedAtMs = useRef(Date.now())` — const, line 429
- `const elapsedSeconds = ()` — const, line 435
- `const activeClock = useAttemptClock()` — const, line 443
- `const attemptProgressRef = useRef<AttemptProgress>("no_draft")` — const, line 452
- `const stepsWorkRef = useRef<string | null>(null)` — const, line 456
- `const onStepsWork = useCallback((workMd: string)` — const, line 457
- `const askState = ():` — const, line 458
- `const steps = stepsWorkRef.current` — const, line 459
- `const askStateRef = useRef(askState)` — const, line 466
- `const panelOn = algoConfig().ask !== null` — const, line 477
- `const openAsk = (options?:` — const, line 494
- `const openAskRef = useRef(openAsk)` — const, line 520
- `const editorSlotRef = useRef<HTMLDivElement>(null)` — const, line 534
- `const belowRef = useRef<HTMLDivElement>(null)` — const, line 535
- `const recomputeEditorMax = useCallback(()` — const, line 538
- `const slot = editorSlotRef.current` — const, line 539
- `const below = belowRef.current?.offsetHeight ?? 0` — const, line 541
- `const sessionMovedRef = useRef(sessionMoved)` — const, line 565
- `const deferralFreeze = useRef(false)` — const, line 570
- `const draftSavingDisabled = ()` — const, line 574
- `const saveDraft = useCallback(()` — const, line 578
- `const draft = latestDraft.current` — const, line 579
- `const write = draftWrites.current.catch(()` — const, line 580
- `const flushDraft = useCallback(async ()` — const, line 586
- `const settleDraftForVaultSwitch = useCallback(async ()` — const, line 598
- `const adaptive = algoConfig().adaptiveHints` — const, line 610
- `const answerRef = useRef(answer)` — const, line 612
- `const adaptiveHints = useAdaptiveHints(` — const, line 614
- `const deliveredHints = adaptiveHints.entries.length` — const, line 634
- `const frozen = restoredDisclosure ?` — const, line 670
- `let cancelled = false` — let, line 692
- `const abandonLoad = ()` — const, line 704
- `const recoverOrLoad = async ()` — const, line 711
- `const retryKey = restoredSubmissionId?.trim()` — const, line 712
- `const recovery = await api.recoverPracticeSubmission(` — const, line 715
- `const recoveredItem = await api.getPracticeItem(practiceItemId).catch(()` — const, line 725
- `const routed = await routeAfterAttempt(recovery.result, recoveredItem, abandonLoad)` — const, line 730
- `const recovery = committedAttemptRecovery(error)` — const, line 743
- `const timer = setTimeout(()` — const, line 787
- `const frozen = disclosedRef.current` — const, line 804
- `const practiceReady = item !== null && probeLoadState === "ready"` — const, line 816
- `const probeActive = Boolean(probe?.active && probe.presentationId)` — const, line 817
- `const notRightNow = item?.notRightNow ?? null` — const, line 821
- `const canDefer = deferAvailable && Boolean(notRightNow?.offered) && !isTeachBack && !probeActive && !selfGradeVisible` — const, line 822
- `const deferReplacesSkip = canDefer && Boolean(notRightNow?.letsGo)` — const, line 824
- `const deferKeys = [ ...(canDefer ? [` — const, line 825
- `const interactionReady = practiceReady && committedRecovery === null && !vaultChanging && !sessionMoved` — const, line 830
- `const workbenchAvailable = algoConfig().workbench && practiceReady && committedRecovery === null && !probeActive && !isTeachBack && !redo && !primed` — const, line 836
- `const workbenchOffered = workbenchAvailable && !vaultChanging` — const, line 837
- `const wbAutoOpened = useRef(false)` — const, line 846
- `const wbOrigin = planPresentationId ? "plan" : "practice"` — const, line 847
- `const wbEntry = wbOrigin === "plan" ? "plan" : "practice_screen"` — const, line 848
- `const hintsUsedRef = useRef(hintsUsed)` — const, line 852
- `const carriedRef = useRef(` — const, line 856
- `const serveRef = useRef(` — const, line 859
- `const enteringSteps = useRef(false)` — const, line 868
- `const transition = useRef(` — const, line 873
- `const stepsShown = useRef(false)` — const, line 874
- `const beginTransition = useCallback((): number | null` — const, line 875
- `const endTransition = useCallback((token: number)` — const, line 880
- `const handOff = useCallback(async (): Promise<number>` — const, line 883
- `const handOffFailed = useCallback((token: number, heldAt: number | undefined)` — const, line 888
- `const showSteps = useCallback((next: WorkbenchSessionDto)` — const, line 893
- `const openWorkbench = useCallback(async ()` — const, line 897
- `const token = beginTransition()` — const, line 899
- `let heldAt: number | undefined` — let, line 901
- `const result = await api.workbenchOpen(` — const, line 904
- `const resumeWorkbench = useCallback(async (entry: WorkbenchSummaryDto)` — const, line 920
- `const token = beginTransition()` — const, line 921
- `let heldAt: number | undefined` — let, line 923
- `const result = await api.workbenchOpen(` — const, line 928
- `const backToAnswerBox = useCallback((closing: WorkbenchSessionDto | null)` — const, line 942
- `const carried = closing?.carriedHints ?? 0` — const, line 945
- `const earlier = closing?.earlierOpened === true` — const, line 953
- `const refreshWbItemSessions = useCallback(()` — const, line 964
- `const itemId = item.id` — const, line 966
- `const wbItemSessions = item && wbItems.itemId === item.id ? wbItems.sessions : []` — const, line 984
- `const assistPending = workbenchOffered && item !== null && (wbItems.itemId !== item.id || wbItems.state === "pending")` — const, line 986
- `const assistLookupFailed = workbenchOffered && item !== null && wbItems.itemId === item.id && wbItems.state === "failed"` — const, line 987
- `const assistPendingRef = useRef(assistPending)` — const, line 988
- `const wbOpenEntry = wbItemSessions.find((entry)` — const, line 990
- `const stepsMode = workbenchAvailable && wbSession !== null` — const, line 991
- `const bookCarried = bookLeft || wbItemSessions.some((entry)` — const, line 1003
- `const bookCounts = bookCarried || pageSeen` — const, line 1007
- `const earlierCounted = earlierCountedFor !== null && earlierCountedFor === submissionId.current` — const, line 1011
- `const answerHints = hintsUsed + (bookCounts ? 1 : 0)` — const, line 1012
- `const onKey = (event: KeyboardEvent)` — const, line 1036
- `const ctrl = event.ctrlKey || event.metaKey` — const, line 1067
- `const onResize = ()` — const, line 1123
- `const observer = new ResizeObserver(()` — const, line 1125
- `const scorePreview = useMemo(()` — const, line 1133
- `let score = Math.round(Object.values(selfGrade.criterionPoints).reduce((sum, value)` — let, line 1135
- `const fatal = item.rubric.fatalErrors.find((candidate)` — const, line 1138
- `const assessmentHold = item?.assessmentHold ?? null` — const, line 1149
- `const onYourOwnCheck = item?.activeFollowupKind === "cold_retry" || item?.activeFollowupKind === "certification_cold_probe" || assessmentHold !== null` — const, line 1152
- `const intentCheck = (probeActive ? probe?.intentCheck : undefined) ?? item?.intentCheck ?? null` — const, line 1165
- `const asPrinted = useAsPrinted(assessmentHold ? undefined : item?.id)` — const, line 1173
- `const originalPageOffered = !probeActive && !onYourOwnCheck && !isTeachBack && !intentCheck?.locatorsHidden` — const, line 1174
- `function openOriginalPage(target:` — function, line 1175
- `const coldTakeStep = onYourOwnCheck && Boolean(intentCheck?.helpHeader) && assessmentHold === null` — const, line 1186
- `const coldCheck = Boolean(intentCheck?.cold) || onYourOwnCheck` — const, line 1187
- `function practiceAskTarget(extra?: Partial<AskTarget>): AskTarget` — function, line 1191
- `function onFigureEvent(event: PanelFigureEvent)` — function, line 1210
- `function onAskAnswered(answered:` — function, line 1215
- `const refreshHelpRecord = useCallback(()` — const, line 1223
- `const key = submissionId.current` — const, line 1225
- `const shownHintCount = adaptiveHints.entries.length` — const, line 1239
- `const takeWorkedFromAsk = adaptive && !probeActive && !isTeachBack ? (level: 4 | 5)` — const, line 1246
- `const askReturnFocus = useRef<HTMLElement | null>(null)` — const, line 1251
- `function closeDockedAsk()` — function, line 1255
- `const back = askReturnFocus.current` — const, line 1257
- `function onEarlierOpened()` — function, line 1262
- `const key = submissionId.current` — const, line 1264
- `function revealHint()` — function, line 1273
- `function revealAuthoredHint()` — function, line 1305
- `async function revealAuthoredAt(index: number): Promise<string | null>` — function, line 1321
- `const recorded = await Promise.resolve(api.recordHintReveal?.(` — const, line 1330
- `async function stopDiagnosing()` — function, line 1340
- `const stopped = await api.stopProbeDiagnosing(item.id)` — const, line 1343
- `const askTutor = ()` — const, line 1347
- `async function routeAfterAttempt( result: AttemptResultDto, recoveredItem: PracticeItemDetail | null = item, cancelled: ()` — function, line 1360
- `const learningObjectId = recoveredItem?.learningObjectId ?? result.learningObjectId` — const, line 1366
- `const learningObjectTitle = recoveredItem?.learningObjectTitle ?? result.learningObjectId` — const, line 1367
- `let next: Awaited<ReturnType<typeof nextDiagnosticItem>> | null = null` — let, line 1382
- `function pressStuck()` — function, line 1404
- `const editor = editorSlotRef.current?.querySelector<HTMLElement>("[role=textbox]")` — const, line 1407
- `async function freezeBeforeSelfGrade(itemId: string, key: string): Promise<void>` — function, line 1414
- `const frozen =` — const, line 1416
- `async function submit(gradeOverride?: SelfGradeInputDto)` — function, line 1435
- `const submittedItemId = item.id` — const, line 1437
- `const submittedKey = submissionId.current` — const, line 1438
- `const grade = gradeOverride ?? selfGrade` — const, line 1441
- `const emptyStuck = stuck && !answer.trim() && !whyLine.trim() && !redo` — const, line 1444
- `const validation = emptyStuck ?` — const, line 1457
- `const result = await api.submitAttempt(` — const, line 1467
- `const routed = await routeAfterAttempt(result, item, ()` — const, line 1517
- `const recovery = committedAttemptRecovery(error)` — const, line 1520
- `const command = getCommandError(error)` — const, line 1529
- `async function skip()` — function, line 1550
- `const skippedIdentity =` — const, line 1552
- `async function deferNotNow()` — function, line 1566
- `const deferredIdentity =` — const, line 1568
- `const raw = await api.practiceDeferNotNow(` — const, line 1577
- `const result = parseDeferralResult(raw)` — const, line 1583
- `async function acknowledgeCheckpoint(practiceItemId: string, expectedSubmissionId: string): Promise<boolean>` — function, line 1600
- `const result = await api.acknowledgePracticeSubmission(` — const, line 1603
- `const loadError = itemLoadError ?? probeLoadError` — const, line 1618
- `const wait = deferredWait` — const, line 1620
- `const diagnostic = committedRecovery.attemptType === "diagnostic_probe" || probeActive` — const, line 1669
- `const dockedPanel = dockedAsk && panelOn && !stepsMode ? ( <AskOverlay variant="docked" target=` — const, line 1759
- `const on = answerConfidence === level` — const, line 2581
- `const locked = submitting || selfGradeVisible` — const, line 2582
- `function TeachBackConversation(` — function, line 2700
- `const startedRef = useRef(false)` — const, line 2729
- `const transcriptRef = useRef<HTMLDivElement | null>(null)` — const, line 2730
- `const activeClock = useAttemptClock()` — const, line 2733
- `const clockKey = `teach_back:$` — const, line 2734
- `const lastRole = turns.length > 0 ? turns[turns.length - 1].role : null` — const, line 2739
- `const needsText = turns.length === 0 || lastRole === "ai"` — const, line 2743
- `const start = useCallback(()` — const, line 2745
- `const node = transcriptRef.current` — const, line 2775
- `async function send(finish = false)` — function, line 2779
- `const text = input.trim()` — const, line 2781
- `const result = await api.submitTeachBackTurn(` — const, line 2787
- `const onKey = (event: KeyboardEvent)` — const, line 2815
- `const submitLabel = turns.length === 0 ? "Start teaching" : lastRole === "learner" ? "Continue" : "Send answer"` — const, line 2826
- `const questionsAnswered = asked > 0 && lastRole === "learner"` — const, line 2828
- `function gradeFromParts( item: PracticeItemDetail, base: SelfGradeInputDto, got: (criterionId: string)` — function, line 2945
- `function PlainSelfGrade(` — function, line 2964
- `const criteria = item.rubric?.criteria ?? []` — const, line 3001
- `const fullAnswer = expectedAnswerText(item.expectedAnswer).trim()` — const, line 3002
- `const exposure = useAnswerExposure(exposureKey, showFullAnswer && Boolean(fullAnswer), recordDisplay)` — const, line 3007
- `function SelfGradePanel(` — function, line 3063
- `const awarded = value.criterionPoints[criterion.id] ?? 0` — const, line 3094
- `const docked = awarded < criterion.points` — const, line 3095
- `const points = Number(event.target.value)` — const, line 3111
- `const stillDocked = points < criterion.points` — const, line 3112
- `function CriterionErrorPicker(` — function, line 3176
- `const selected = new Set( (value.errorAttributions ?? []).filter((a)` — const, line 3187
- `const toggle = (errorType: string)` — const, line 3190
- `const list = value.errorAttributions ?? []` — const, line 3191
- `const exists = list.some((a)` — const, line 3192
- `const relevant = candidates.filter((c)` — const, line 3200
- `const others = candidates.filter((c)` — const, line 3201
- `const chip = (c: CandidateErrorTypeDto)` — const, line 3202
- `function prunedAttributions(item: PracticeItemDetail, grade: SelfGradeInputDto): SelfGradeErrorAttributionDto[]` — function, line 3239
- `const docked = new Set( (item.rubric?.criteria ?? []) .filter((criterion)` — const, line 3240
- `const NON_RECORDING_ATTEMPT_TYPES: ReadonlySet<AttemptType> = new Set(["guided_walkthrough", "skip"])` — const, line 3251
- `function defaultAttemptType(allowed: readonly AttemptType[]): AttemptType` — function, line 3253
- `function RedoWhatToFix(` — function, line 3266
- `function composeRedoAnswer(prefix: string, redoText: string): string` — function, line 3284
- `const suffix = redoText.replace(/^[ \t]+/, "")` — const, line 3285
- `function recordHintReveal(input: Parameters<typeof api.recordHintReveal>[0]): void` — function, line 3294
- `const parts: string[] = []` — const, line 3320
- `const worked = (entries ?? []).filter((entry)` — const, line 3325
- `const plain = Math.max(0, hints - worked.length)` — const, line 3326
- `let clientOnly: number` — let, line 3339
- `let clientWorked: number[] = []` — let, line 3340
- `const listedIds = new Set(server.items.map((entry)` — const, line 3345
- `const unlisted = entries.filter((entry)` — const, line 3346
- `const serverHints = server.items.filter((entry)` — const, line 3350
- `const listed = new Set<string>()` — const, line 3354
- `function chooseAttemptType(allowed: readonly AttemptType[], hintsUsed: number): AttemptType` — function, line 3385
- `const allows = (type: AttemptType)` — const, line 3386
- `function validateSelfGrade( item: PracticeItemDetail, value: SelfGradeInputDto, required: boolean ): Record<string, string>` — function, line 3391
- `const errors: Record<string, string> =` — const, line 3397
- `const points = value.criterionPoints[criterion.id]` — const, line 3399
- `function answerBoxCap(slot: HTMLElement, below: number): number` — function, line 3412
- `const scroller = slot.closest(".screen-scroll") as HTMLElement | null` — const, line 3413
- `const keybar = (document.querySelector(".keybar") as HTMLElement | null)?.offsetHeight ?? 36` — const, line 3414
- `const visible = scroller && scroller.clientHeight > 0 ? scroller.clientHeight : window.innerHeight - keybar` — const, line 3415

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
