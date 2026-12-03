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
| Source lines | 3317 |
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

- `export function PracticeScreen(` — function, line 138
- `export function helpRecordLine(` — function, line 3206

## Internal implementation anchors

- `const WORK_IN_STEPS_KEY = "ll.workbench.workInSteps"` — const, line 59
- `function rememberedWorkInSteps(): boolean` — function, line 60
- `function rememberWorkInSteps(on: boolean): void` — function, line 67
- `type CommittedAttemptRecovery =` — type, line 76
- `type PracticeCheckpointIdentity =` — type, line 82
- `function committedAttemptRecovery(error: unknown): CommittedAttemptRecovery | null` — function, line 87
- `const command = getCommandError(error)` — const, line 88
- `const details = command.details as` — const, line 92
- `const attemptId = details.attempt_id ?? details.attemptId` — const, line 98
- `const attemptType = details.attempt_type ?? details.attemptType` — const, line 100
- `function activeProbeContract(contract: ProbeContractDto): ProbeContractDto | null` — function, line 111
- `const restrictions = contract.restrictions` — const, line 121
- `const originalPageOpen = useRef(false)` — const, line 279
- `const ratingTap = algoConfig().ratingTap` — const, line 302
- `const firstHint = useFirstHintProgress(` — const, line 309
- `const firstHintRef = useRef(firstHint.value)` — const, line 311
- `const hintSeenRef = useRef(hintSeen)` — const, line 318
- `const seeHint = useCallback(()` — const, line 320
- `const simple = simplePracticeFeedback()` — const, line 335
- `const disclosedRef = useRef(disclosed)` — const, line 348
- `const mountedRef = useRef(true)` — const, line 354
- `const proposalOriginRef = useRef(proposalOrigin)` — const, line 356
- `const submissionId = useRef(restoredSubmissionId?.trim() || crypto.randomUUID())` — const, line 358
- `const latestDraft = useRef(` — const, line 359
- `const suppressDraftFlush = useRef(false)` — const, line 376
- `const vaultFrozen = useRef(false)` — const, line 377
- `const reloadOnResume = useRef(false)` — const, line 381
- `const deferAvailable = typeof api.practiceDeferNotNow === "function"` — const, line 390
- `const draftWrites = useRef<Promise<unknown>>(Promise.resolve())` — const, line 391
- `const isTeachBack = item?.practiceMode === "teach_back"` — const, line 392
- `const teachBackRef = useRef(true)` — const, line 397
- `const teachBackActive = item ? item.practiceMode === "teach_back" : Boolean(restoredTeachBack)` — const, line 402
- `const openedAtMs = useRef(Date.now())` — const, line 409
- `const elapsedSeconds = ()` — const, line 415
- `const activeClock = useAttemptClock()` — const, line 423
- `const attemptProgressRef = useRef<AttemptProgress>("no_draft")` — const, line 432
- `const stepsWorkRef = useRef<string | null>(null)` — const, line 436
- `const onStepsWork = useCallback((workMd: string)` — const, line 437
- `const askState = ():` — const, line 438
- `const steps = stepsWorkRef.current` — const, line 439
- `const askStateRef = useRef(askState)` — const, line 446
- `const panelOn = algoConfig().ask !== null` — const, line 457
- `const openAsk = (options?:` — const, line 474
- `const openAskRef = useRef(openAsk)` — const, line 500
- `const editorSlotRef = useRef<HTMLDivElement>(null)` — const, line 514
- `const belowRef = useRef<HTMLDivElement>(null)` — const, line 515
- `const recomputeEditorMax = useCallback(()` — const, line 518
- `const slot = editorSlotRef.current` — const, line 519
- `const below = belowRef.current?.offsetHeight ?? 0` — const, line 521
- `const sessionMovedRef = useRef(sessionMoved)` — const, line 545
- `const draftSavingDisabled = ()` — const, line 547
- `const saveDraft = useCallback(()` — const, line 550
- `const draft = latestDraft.current` — const, line 551
- `const write = draftWrites.current.catch(()` — const, line 552
- `const flushDraft = useCallback(async ()` — const, line 558
- `const settleDraftForVaultSwitch = useCallback(async ()` — const, line 570
- `const adaptive = algoConfig().adaptiveHints` — const, line 582
- `const answerRef = useRef(answer)` — const, line 584
- `const adaptiveHints = useAdaptiveHints(` — const, line 586
- `const deliveredHints = adaptiveHints.entries.length` — const, line 606
- `const frozen = restoredDisclosure ?` — const, line 637
- `let cancelled = false` — let, line 659
- `const abandonLoad = ()` — const, line 671
- `const recoverOrLoad = async ()` — const, line 678
- `const retryKey = restoredSubmissionId?.trim()` — const, line 679
- `const recovery = await api.recoverPracticeSubmission(` — const, line 682
- `const recoveredItem = await api.getPracticeItem(practiceItemId).catch(()` — const, line 692
- `const routed = await routeAfterAttempt(recovery.result, recoveredItem, abandonLoad)` — const, line 697
- `const recovery = committedAttemptRecovery(error)` — const, line 710
- `const timer = setTimeout(()` — const, line 754
- `const frozen = disclosedRef.current` — const, line 771
- `const practiceReady = item !== null && probeLoadState === "ready"` — const, line 783
- `const probeActive = Boolean(probe?.active && probe.presentationId)` — const, line 784
- `const interactionReady = practiceReady && committedRecovery === null && !vaultChanging && !sessionMoved` — const, line 786
- `const workbenchAvailable = algoConfig().workbench && practiceReady && committedRecovery === null && !probeActive && !isTeachBack && !redo && !primed` — const, line 792
- `const workbenchOffered = workbenchAvailable && !vaultChanging` — const, line 793
- `const wbAutoOpened = useRef(false)` — const, line 802
- `const wbOrigin = planPresentationId ? "plan" : "practice"` — const, line 803
- `const wbEntry = wbOrigin === "plan" ? "plan" : "practice_screen"` — const, line 804
- `const hintsUsedRef = useRef(hintsUsed)` — const, line 808
- `const carriedRef = useRef(` — const, line 812
- `const serveRef = useRef(` — const, line 815
- `const enteringSteps = useRef(false)` — const, line 824
- `const transition = useRef(` — const, line 829
- `const stepsShown = useRef(false)` — const, line 830
- `const beginTransition = useCallback((): number | null` — const, line 831
- `const endTransition = useCallback((token: number)` — const, line 836
- `const handOff = useCallback(async (): Promise<number>` — const, line 839
- `const handOffFailed = useCallback((token: number, heldAt: number | undefined)` — const, line 844
- `const showSteps = useCallback((next: WorkbenchSessionDto)` — const, line 849
- `const openWorkbench = useCallback(async ()` — const, line 853
- `const token = beginTransition()` — const, line 855
- `let heldAt: number | undefined` — let, line 857
- `const result = await api.workbenchOpen(` — const, line 860
- `const resumeWorkbench = useCallback(async (entry: WorkbenchSummaryDto)` — const, line 876
- `const token = beginTransition()` — const, line 877
- `let heldAt: number | undefined` — let, line 879
- `const result = await api.workbenchOpen(` — const, line 884
- `const backToAnswerBox = useCallback((closing: WorkbenchSessionDto | null)` — const, line 898
- `const carried = closing?.carriedHints ?? 0` — const, line 901
- `const earlier = closing?.earlierOpened === true` — const, line 909
- `const refreshWbItemSessions = useCallback(()` — const, line 920
- `const itemId = item.id` — const, line 922
- `const wbItemSessions = item && wbItems.itemId === item.id ? wbItems.sessions : []` — const, line 940
- `const assistPending = workbenchOffered && item !== null && (wbItems.itemId !== item.id || wbItems.state === "pending")` — const, line 942
- `const assistLookupFailed = workbenchOffered && item !== null && wbItems.itemId === item.id && wbItems.state === "failed"` — const, line 943
- `const assistPendingRef = useRef(assistPending)` — const, line 944
- `const wbOpenEntry = wbItemSessions.find((entry)` — const, line 946
- `const stepsMode = workbenchAvailable && wbSession !== null` — const, line 947
- `const bookCarried = bookLeft || wbItemSessions.some((entry)` — const, line 959
- `const bookCounts = bookCarried || pageSeen` — const, line 963
- `const earlierCounted = earlierCountedFor !== null && earlierCountedFor === submissionId.current` — const, line 967
- `const answerHints = hintsUsed + (bookCounts ? 1 : 0)` — const, line 968
- `const onKey = (event: KeyboardEvent)` — const, line 992
- `const ctrl = event.ctrlKey || event.metaKey` — const, line 1023
- `const onResize = ()` — const, line 1078
- `const observer = new ResizeObserver(()` — const, line 1080
- `const scorePreview = useMemo(()` — const, line 1088
- `let score = Math.round(Object.values(selfGrade.criterionPoints).reduce((sum, value)` — let, line 1090
- `const fatal = item.rubric.fatalErrors.find((candidate)` — const, line 1093
- `const assessmentHold = item?.assessmentHold ?? null` — const, line 1104
- `const onYourOwnCheck = item?.activeFollowupKind === "cold_retry" || item?.activeFollowupKind === "certification_cold_probe" || assessmentHold !== null` — const, line 1107
- `const intentCheck = (probeActive ? probe?.intentCheck : undefined) ?? item?.intentCheck ?? null` — const, line 1120
- `const asPrinted = useAsPrinted(assessmentHold ? undefined : item?.id)` — const, line 1128
- `const originalPageOffered = !probeActive && !onYourOwnCheck && !isTeachBack && !intentCheck?.locatorsHidden` — const, line 1129
- `function openOriginalPage(target:` — function, line 1130
- `const coldTakeStep = onYourOwnCheck && Boolean(intentCheck?.helpHeader) && assessmentHold === null` — const, line 1141
- `const coldCheck = Boolean(intentCheck?.cold) || onYourOwnCheck` — const, line 1142
- `function practiceAskTarget(extra?: Partial<AskTarget>): AskTarget` — function, line 1146
- `function onFigureEvent(event: PanelFigureEvent)` — function, line 1165
- `function onAskAnswered(answered:` — function, line 1170
- `const refreshHelpRecord = useCallback(()` — const, line 1178
- `const key = submissionId.current` — const, line 1180
- `const shownHintCount = adaptiveHints.entries.length` — const, line 1194
- `const takeWorkedFromAsk = adaptive && !probeActive && !isTeachBack ? (level: 4 | 5)` — const, line 1201
- `const askReturnFocus = useRef<HTMLElement | null>(null)` — const, line 1206
- `function closeDockedAsk()` — function, line 1210
- `const back = askReturnFocus.current` — const, line 1212
- `function onEarlierOpened()` — function, line 1217
- `const key = submissionId.current` — const, line 1219
- `function revealHint()` — function, line 1228
- `function revealAuthoredHint()` — function, line 1260
- `async function revealAuthoredAt(index: number): Promise<string | null>` — function, line 1276
- `const recorded = await Promise.resolve(api.recordHintReveal?.(` — const, line 1285
- `async function stopDiagnosing()` — function, line 1295
- `const stopped = await api.stopProbeDiagnosing(item.id)` — const, line 1298
- `const askTutor = ()` — const, line 1302
- `async function routeAfterAttempt( result: AttemptResultDto, recoveredItem: PracticeItemDetail | null = item, cancelled: ()` — function, line 1315
- `const learningObjectId = recoveredItem?.learningObjectId ?? result.learningObjectId` — const, line 1321
- `const learningObjectTitle = recoveredItem?.learningObjectTitle ?? result.learningObjectId` — const, line 1322
- `const next = await nextDiagnosticItem(learningObjectId, null, cancelled)` — const, line 1334
- `function pressStuck()` — function, line 1355
- `const editor = editorSlotRef.current?.querySelector<HTMLElement>("[role=textbox]")` — const, line 1358
- `async function freezeBeforeSelfGrade(itemId: string, key: string): Promise<void>` — function, line 1365
- `const frozen =` — const, line 1367
- `async function submit(gradeOverride?: SelfGradeInputDto)` — function, line 1386
- `const submittedItemId = item.id` — const, line 1388
- `const submittedKey = submissionId.current` — const, line 1389
- `const grade = gradeOverride ?? selfGrade` — const, line 1392
- `const emptyStuck = stuck && !answer.trim() && !whyLine.trim() && !redo` — const, line 1395
- `const validation = emptyStuck ?` — const, line 1408
- `const result = await api.submitAttempt(` — const, line 1418
- `const routed = await routeAfterAttempt(result, item, ()` — const, line 1468
- `const recovery = committedAttemptRecovery(error)` — const, line 1471
- `const command = getCommandError(error)` — const, line 1480
- `async function skip()` — function, line 1499
- `const skippedIdentity =` — const, line 1501
- `async function deferNotNow()` — function, line 1515
- `const deferredIdentity =` — const, line 1517
- `const raw = await api.practiceDeferNotNow(` — const, line 1520
- `const result = parseDeferralResult(raw)` — const, line 1525
- `async function acknowledgeCheckpoint(practiceItemId: string, expectedSubmissionId: string): Promise<boolean>` — function, line 1540
- `const result = await api.acknowledgePracticeSubmission(` — const, line 1543
- `const loadError = itemLoadError ?? probeLoadError` — const, line 1558
- `const diagnostic = committedRecovery.attemptType === "diagnostic_probe" || probeActive` — const, line 1584
- `const dockedPanel = dockedAsk && panelOn && !stepsMode ? ( <AskOverlay variant="docked" target=` — const, line 1674
- `const on = answerConfidence === level` — const, line 2479
- `const locked = submitting || selfGradeVisible` — const, line 2480
- `function TeachBackConversation(` — function, line 2600
- `const startedRef = useRef(false)` — const, line 2629
- `const transcriptRef = useRef<HTMLDivElement | null>(null)` — const, line 2630
- `const activeClock = useAttemptClock()` — const, line 2633
- `const clockKey = `teach_back:$` — const, line 2634
- `const lastRole = turns.length > 0 ? turns[turns.length - 1].role : null` — const, line 2639
- `const needsText = turns.length === 0 || lastRole === "ai"` — const, line 2643
- `const start = useCallback(()` — const, line 2645
- `const node = transcriptRef.current` — const, line 2675
- `async function send(finish = false)` — function, line 2679
- `const text = input.trim()` — const, line 2681
- `const result = await api.submitTeachBackTurn(` — const, line 2687
- `const onKey = (event: KeyboardEvent)` — const, line 2715
- `const submitLabel = turns.length === 0 ? "Start teaching" : lastRole === "learner" ? "Continue" : "Send answer"` — const, line 2726
- `const questionsAnswered = asked > 0 && lastRole === "learner"` — const, line 2728
- `function gradeFromParts( item: PracticeItemDetail, base: SelfGradeInputDto, got: (criterionId: string)` — function, line 2845
- `function PlainSelfGrade(` — function, line 2864
- `const criteria = item.rubric?.criteria ?? []` — const, line 2901
- `const fullAnswer = expectedAnswerText(item.expectedAnswer).trim()` — const, line 2902
- `const exposure = useAnswerExposure(exposureKey, showFullAnswer && Boolean(fullAnswer), recordDisplay)` — const, line 2907
- `function SelfGradePanel(` — function, line 2963
- `const awarded = value.criterionPoints[criterion.id] ?? 0` — const, line 2994
- `const docked = awarded < criterion.points` — const, line 2995
- `const points = Number(event.target.value)` — const, line 3011
- `const stillDocked = points < criterion.points` — const, line 3012
- `function CriterionErrorPicker(` — function, line 3076
- `const selected = new Set( (value.errorAttributions ?? []).filter((a)` — const, line 3087
- `const toggle = (errorType: string)` — const, line 3090
- `const list = value.errorAttributions ?? []` — const, line 3091
- `const exists = list.some((a)` — const, line 3092
- `const relevant = candidates.filter((c)` — const, line 3100
- `const others = candidates.filter((c)` — const, line 3101
- `const chip = (c: CandidateErrorTypeDto)` — const, line 3102
- `function prunedAttributions(item: PracticeItemDetail, grade: SelfGradeInputDto): SelfGradeErrorAttributionDto[]` — function, line 3139
- `const docked = new Set( (item.rubric?.criteria ?? []) .filter((criterion)` — const, line 3140
- `const NON_RECORDING_ATTEMPT_TYPES: ReadonlySet<AttemptType> = new Set(["guided_walkthrough", "skip"])` — const, line 3151
- `function defaultAttemptType(allowed: readonly AttemptType[]): AttemptType` — function, line 3153
- `function RedoWhatToFix(` — function, line 3166
- `function composeRedoAnswer(prefix: string, redoText: string): string` — function, line 3184
- `const suffix = redoText.replace(/^[ \t]+/, "")` — const, line 3185
- `function recordHintReveal(input: Parameters<typeof api.recordHintReveal>[0]): void` — function, line 3194
- `const parts: string[] = []` — const, line 3220
- `const worked = (entries ?? []).filter((entry)` — const, line 3225
- `const plain = Math.max(0, hints - worked.length)` — const, line 3226
- `let clientOnly: number` — let, line 3239
- `let clientWorked: number[] = []` — let, line 3240
- `const listedIds = new Set(server.items.map((entry)` — const, line 3245
- `const unlisted = entries.filter((entry)` — const, line 3246
- `const serverHints = server.items.filter((entry)` — const, line 3250
- `const listed = new Set<string>()` — const, line 3254
- `function chooseAttemptType(allowed: readonly AttemptType[], hintsUsed: number): AttemptType` — function, line 3285
- `const allows = (type: AttemptType)` — const, line 3286
- `function validateSelfGrade( item: PracticeItemDetail, value: SelfGradeInputDto, required: boolean ): Record<string, string>` — function, line 3291
- `const errors: Record<string, string> =` — const, line 3297
- `const points = value.criterionPoints[criterion.id]` — const, line 3299
- `function answerBoxCap(slot: HTMLElement, below: number): number` — function, line 3312
- `const scroller = slot.closest(".screen-scroll") as HTMLElement | null` — const, line 3313
- `const keybar = (document.querySelector(".keybar") as HTMLElement | null)?.offsetHeight ?? 36` — const, line 3314
- `const visible = scroller && scroller.clientHeight > 0 ? scroller.clientHeight : window.innerHeight - keybar` — const, line 3315

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `PracticeScreen`; references `PracticeScreen`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `AttemptProgress`, `AttemptResultDto`, `AttemptType`, `CandidateErrorTypeDto`, `DifficultyRating`, `FirstHintProgress`, `HelpRecordDto`, `PracticeItemDetail`, `ProbeBlockEndDto`, `ProbeContractDto`, `RubricCriterionDto`, `SelfGradeDisclosureDto`, `SelfGradeErrorAttributionDto`, `SelfGradeInputDto`, `SessionSnapshot`, `TeachBackStateDto`, `TeachBackTurnDto`, `WorkbenchSessionDto`, `WorkbenchSummaryDto`
- [[Reference/Desktop/TypeScript/app/algoConfig|src/app/algoConfig.ts]] — import-or-re-export; imports `STUCK_PROMPT_TEXT`, `algoConfig`, `masteryTone`, `setAdaptiveHelpStyle`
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
