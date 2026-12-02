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
| Source lines | 3302 |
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

- `export function PracticeScreen(` — function, line 137
- `export function helpRecordLine(` — function, line 3191

## Internal implementation anchors

- `const WORK_IN_STEPS_KEY = "ll.workbench.workInSteps"` — const, line 58
- `function rememberedWorkInSteps(): boolean` — function, line 59
- `function rememberWorkInSteps(on: boolean): void` — function, line 66
- `type CommittedAttemptRecovery =` — type, line 75
- `type PracticeCheckpointIdentity =` — type, line 81
- `function committedAttemptRecovery(error: unknown): CommittedAttemptRecovery | null` — function, line 86
- `const command = getCommandError(error)` — const, line 87
- `const details = command.details as` — const, line 91
- `const attemptId = details.attempt_id ?? details.attemptId` — const, line 97
- `const attemptType = details.attempt_type ?? details.attemptType` — const, line 99
- `function activeProbeContract(contract: ProbeContractDto): ProbeContractDto | null` — function, line 110
- `const restrictions = contract.restrictions` — const, line 120
- `const originalPageOpen = useRef(false)` — const, line 278
- `const ratingTap = algoConfig().ratingTap` — const, line 301
- `const firstHint = useFirstHintProgress(` — const, line 308
- `const firstHintRef = useRef(firstHint.value)` — const, line 310
- `const hintSeenRef = useRef(hintSeen)` — const, line 317
- `const seeHint = useCallback(()` — const, line 319
- `const simple = simplePracticeFeedback()` — const, line 334
- `const disclosedRef = useRef(disclosed)` — const, line 347
- `const mountedRef = useRef(true)` — const, line 353
- `const proposalOriginRef = useRef(proposalOrigin)` — const, line 355
- `const submissionId = useRef(restoredSubmissionId?.trim() || crypto.randomUUID())` — const, line 357
- `const latestDraft = useRef(` — const, line 358
- `const suppressDraftFlush = useRef(false)` — const, line 375
- `const vaultFrozen = useRef(false)` — const, line 376
- `const reloadOnResume = useRef(false)` — const, line 380
- `const deferAvailable = typeof api.practiceDeferNotNow === "function"` — const, line 389
- `const draftWrites = useRef<Promise<unknown>>(Promise.resolve())` — const, line 390
- `const isTeachBack = item?.practiceMode === "teach_back"` — const, line 391
- `const teachBackRef = useRef(true)` — const, line 396
- `const teachBackActive = item ? item.practiceMode === "teach_back" : Boolean(restoredTeachBack)` — const, line 401
- `const openedAtMs = useRef(Date.now())` — const, line 408
- `const elapsedSeconds = ()` — const, line 414
- `const activeClock = useAttemptClock()` — const, line 422
- `const attemptProgressRef = useRef<AttemptProgress>("no_draft")` — const, line 431
- `const stepsWorkRef = useRef<string | null>(null)` — const, line 435
- `const onStepsWork = useCallback((workMd: string)` — const, line 436
- `const askState = ():` — const, line 437
- `const steps = stepsWorkRef.current` — const, line 438
- `const askStateRef = useRef(askState)` — const, line 445
- `const panelOn = algoConfig().ask !== null` — const, line 456
- `const openAsk = (options?:` — const, line 473
- `const openAskRef = useRef(openAsk)` — const, line 497
- `const editorSlotRef = useRef<HTMLDivElement>(null)` — const, line 511
- `const belowRef = useRef<HTMLDivElement>(null)` — const, line 512
- `const recomputeEditorMax = useCallback(()` — const, line 515
- `const slot = editorSlotRef.current` — const, line 516
- `const below = belowRef.current?.offsetHeight ?? 0` — const, line 518
- `const sessionMovedRef = useRef(sessionMoved)` — const, line 542
- `const draftSavingDisabled = ()` — const, line 544
- `const saveDraft = useCallback(()` — const, line 547
- `const draft = latestDraft.current` — const, line 548
- `const write = draftWrites.current.catch(()` — const, line 549
- `const flushDraft = useCallback(async ()` — const, line 555
- `const settleDraftForVaultSwitch = useCallback(async ()` — const, line 567
- `const adaptive = algoConfig().adaptiveHints` — const, line 579
- `const answerRef = useRef(answer)` — const, line 581
- `const adaptiveHints = useAdaptiveHints(` — const, line 583
- `const deliveredHints = adaptiveHints.entries.length` — const, line 603
- `const frozen = restoredDisclosure ?` — const, line 634
- `let cancelled = false` — let, line 656
- `const abandonLoad = ()` — const, line 668
- `const recoverOrLoad = async ()` — const, line 675
- `const retryKey = restoredSubmissionId?.trim()` — const, line 676
- `const recovery = await api.recoverPracticeSubmission(` — const, line 679
- `const recoveredItem = await api.getPracticeItem(practiceItemId).catch(()` — const, line 689
- `const routed = await routeAfterAttempt(recovery.result, recoveredItem, abandonLoad)` — const, line 694
- `const recovery = committedAttemptRecovery(error)` — const, line 707
- `const timer = setTimeout(()` — const, line 751
- `const frozen = disclosedRef.current` — const, line 768
- `const practiceReady = item !== null && probeLoadState === "ready"` — const, line 780
- `const probeActive = Boolean(probe?.active && probe.presentationId)` — const, line 781
- `const interactionReady = practiceReady && committedRecovery === null && !vaultChanging && !sessionMoved` — const, line 783
- `const workbenchAvailable = algoConfig().workbench && practiceReady && committedRecovery === null && !probeActive && !isTeachBack && !redo && !primed` — const, line 789
- `const workbenchOffered = workbenchAvailable && !vaultChanging` — const, line 790
- `const wbAutoOpened = useRef(false)` — const, line 799
- `const wbOrigin = planPresentationId ? "plan" : "practice"` — const, line 800
- `const wbEntry = wbOrigin === "plan" ? "plan" : "practice_screen"` — const, line 801
- `const hintsUsedRef = useRef(hintsUsed)` — const, line 805
- `const carriedRef = useRef(` — const, line 809
- `const serveRef = useRef(` — const, line 812
- `const enteringSteps = useRef(false)` — const, line 821
- `const transition = useRef(` — const, line 826
- `const stepsShown = useRef(false)` — const, line 827
- `const beginTransition = useCallback((): number | null` — const, line 828
- `const endTransition = useCallback((token: number)` — const, line 833
- `const handOff = useCallback(async (): Promise<number>` — const, line 836
- `const handOffFailed = useCallback((token: number, heldAt: number | undefined)` — const, line 841
- `const showSteps = useCallback((next: WorkbenchSessionDto)` — const, line 846
- `const openWorkbench = useCallback(async ()` — const, line 850
- `const token = beginTransition()` — const, line 852
- `let heldAt: number | undefined` — let, line 854
- `const result = await api.workbenchOpen(` — const, line 857
- `const resumeWorkbench = useCallback(async (entry: WorkbenchSummaryDto)` — const, line 873
- `const token = beginTransition()` — const, line 874
- `let heldAt: number | undefined` — let, line 876
- `const result = await api.workbenchOpen(` — const, line 881
- `const backToAnswerBox = useCallback((closing: WorkbenchSessionDto | null)` — const, line 895
- `const carried = closing?.carriedHints ?? 0` — const, line 898
- `const earlier = closing?.earlierOpened === true` — const, line 906
- `const refreshWbItemSessions = useCallback(()` — const, line 917
- `const itemId = item.id` — const, line 919
- `const wbItemSessions = item && wbItems.itemId === item.id ? wbItems.sessions : []` — const, line 937
- `const assistPending = workbenchOffered && item !== null && (wbItems.itemId !== item.id || wbItems.state === "pending")` — const, line 939
- `const assistLookupFailed = workbenchOffered && item !== null && wbItems.itemId === item.id && wbItems.state === "failed"` — const, line 940
- `const assistPendingRef = useRef(assistPending)` — const, line 941
- `const wbOpenEntry = wbItemSessions.find((entry)` — const, line 943
- `const stepsMode = workbenchAvailable && wbSession !== null` — const, line 944
- `const bookCarried = bookLeft || wbItemSessions.some((entry)` — const, line 956
- `const bookCounts = bookCarried || pageSeen` — const, line 960
- `const earlierCounted = earlierCountedFor !== null && earlierCountedFor === submissionId.current` — const, line 964
- `const answerHints = hintsUsed + (bookCounts ? 1 : 0)` — const, line 965
- `const onKey = (event: KeyboardEvent)` — const, line 989
- `const ctrl = event.ctrlKey || event.metaKey` — const, line 1020
- `const onResize = ()` — const, line 1075
- `const observer = new ResizeObserver(()` — const, line 1077
- `const scorePreview = useMemo(()` — const, line 1085
- `let score = Math.round(Object.values(selfGrade.criterionPoints).reduce((sum, value)` — let, line 1087
- `const fatal = item.rubric.fatalErrors.find((candidate)` — const, line 1090
- `const onYourOwnCheck = item?.activeFollowupKind === "cold_retry" || item?.activeFollowupKind === "certification_cold_probe"` — const, line 1098
- `const intentCheck = (probeActive ? probe?.intentCheck : undefined) ?? item?.intentCheck ?? null` — const, line 1110
- `const asPrinted = useAsPrinted(item?.id)` — const, line 1118
- `const originalPageOffered = !probeActive && !onYourOwnCheck && !isTeachBack && !intentCheck?.locatorsHidden` — const, line 1119
- `function openOriginalPage(target:` — function, line 1120
- `const coldTakeStep = onYourOwnCheck && Boolean(intentCheck?.helpHeader)` — const, line 1131
- `const coldCheck = Boolean(intentCheck?.cold) || onYourOwnCheck` — const, line 1132
- `function practiceAskTarget(extra?: Partial<AskTarget>): AskTarget` — function, line 1136
- `function onFigureEvent(event: PanelFigureEvent)` — function, line 1155
- `function onAskAnswered(answered:` — function, line 1160
- `const refreshHelpRecord = useCallback(()` — const, line 1168
- `const key = submissionId.current` — const, line 1170
- `const shownHintCount = adaptiveHints.entries.length` — const, line 1184
- `const takeWorkedFromAsk = adaptive && !probeActive && !isTeachBack ? (level: 4 | 5)` — const, line 1191
- `const askReturnFocus = useRef<HTMLElement | null>(null)` — const, line 1196
- `function closeDockedAsk()` — function, line 1200
- `const back = askReturnFocus.current` — const, line 1202
- `function onEarlierOpened()` — function, line 1207
- `const key = submissionId.current` — const, line 1209
- `function revealHint()` — function, line 1218
- `function revealAuthoredHint()` — function, line 1249
- `async function revealAuthoredAt(index: number): Promise<string | null>` — function, line 1265
- `const recorded = await Promise.resolve(api.recordHintReveal?.(` — const, line 1274
- `async function stopDiagnosing()` — function, line 1284
- `const stopped = await api.stopProbeDiagnosing(item.id)` — const, line 1287
- `const askTutor = ()` — const, line 1291
- `async function routeAfterAttempt( result: AttemptResultDto, recoveredItem: PracticeItemDetail | null = item, cancelled: ()` — function, line 1304
- `const learningObjectId = recoveredItem?.learningObjectId ?? result.learningObjectId` — const, line 1310
- `const learningObjectTitle = recoveredItem?.learningObjectTitle ?? result.learningObjectId` — const, line 1311
- `const next = await nextDiagnosticItem(learningObjectId, null, cancelled)` — const, line 1323
- `function pressStuck()` — function, line 1344
- `const editor = editorSlotRef.current?.querySelector<HTMLElement>("[role=textbox]")` — const, line 1347
- `async function freezeBeforeSelfGrade(itemId: string, key: string): Promise<void>` — function, line 1354
- `const frozen =` — const, line 1356
- `async function submit(gradeOverride?: SelfGradeInputDto)` — function, line 1375
- `const submittedItemId = item.id` — const, line 1377
- `const submittedKey = submissionId.current` — const, line 1378
- `const grade = gradeOverride ?? selfGrade` — const, line 1381
- `const emptyStuck = stuck && !answer.trim() && !whyLine.trim() && !redo` — const, line 1384
- `const validation = emptyStuck ?` — const, line 1397
- `const result = await api.submitAttempt(` — const, line 1407
- `const routed = await routeAfterAttempt(result, item, ()` — const, line 1457
- `const recovery = committedAttemptRecovery(error)` — const, line 1460
- `const command = getCommandError(error)` — const, line 1469
- `async function skip()` — function, line 1488
- `const skippedIdentity =` — const, line 1490
- `async function deferNotNow()` — function, line 1504
- `const deferredIdentity =` — const, line 1506
- `const raw = await api.practiceDeferNotNow(` — const, line 1509
- `const result = parseDeferralResult(raw)` — const, line 1514
- `async function acknowledgeCheckpoint(practiceItemId: string, expectedSubmissionId: string): Promise<boolean>` — function, line 1529
- `const result = await api.acknowledgePracticeSubmission(` — const, line 1532
- `const loadError = itemLoadError ?? probeLoadError` — const, line 1547
- `const diagnostic = committedRecovery.attemptType === "diagnostic_probe" || probeActive` — const, line 1573
- `const dockedPanel = dockedAsk && panelOn && !stepsMode ? ( <AskOverlay variant="docked" target=` — const, line 1663
- `const on = answerConfidence === level` — const, line 2464
- `const locked = submitting || selfGradeVisible` — const, line 2465
- `function TeachBackConversation(` — function, line 2585
- `const startedRef = useRef(false)` — const, line 2614
- `const transcriptRef = useRef<HTMLDivElement | null>(null)` — const, line 2615
- `const activeClock = useAttemptClock()` — const, line 2618
- `const clockKey = `teach_back:$` — const, line 2619
- `const lastRole = turns.length > 0 ? turns[turns.length - 1].role : null` — const, line 2624
- `const needsText = turns.length === 0 || lastRole === "ai"` — const, line 2628
- `const start = useCallback(()` — const, line 2630
- `const node = transcriptRef.current` — const, line 2660
- `async function send(finish = false)` — function, line 2664
- `const text = input.trim()` — const, line 2666
- `const result = await api.submitTeachBackTurn(` — const, line 2672
- `const onKey = (event: KeyboardEvent)` — const, line 2700
- `const submitLabel = turns.length === 0 ? "Start teaching" : lastRole === "learner" ? "Continue" : "Send answer"` — const, line 2711
- `const questionsAnswered = asked > 0 && lastRole === "learner"` — const, line 2713
- `function gradeFromParts( item: PracticeItemDetail, base: SelfGradeInputDto, got: (criterionId: string)` — function, line 2830
- `function PlainSelfGrade(` — function, line 2849
- `const criteria = item.rubric?.criteria ?? []` — const, line 2886
- `const fullAnswer = expectedAnswerText(item.expectedAnswer).trim()` — const, line 2887
- `const exposure = useAnswerExposure(exposureKey, showFullAnswer && Boolean(fullAnswer), recordDisplay)` — const, line 2892
- `function SelfGradePanel(` — function, line 2948
- `const awarded = value.criterionPoints[criterion.id] ?? 0` — const, line 2979
- `const docked = awarded < criterion.points` — const, line 2980
- `const points = Number(event.target.value)` — const, line 2996
- `const stillDocked = points < criterion.points` — const, line 2997
- `function CriterionErrorPicker(` — function, line 3061
- `const selected = new Set( (value.errorAttributions ?? []).filter((a)` — const, line 3072
- `const toggle = (errorType: string)` — const, line 3075
- `const list = value.errorAttributions ?? []` — const, line 3076
- `const exists = list.some((a)` — const, line 3077
- `const relevant = candidates.filter((c)` — const, line 3085
- `const others = candidates.filter((c)` — const, line 3086
- `const chip = (c: CandidateErrorTypeDto)` — const, line 3087
- `function prunedAttributions(item: PracticeItemDetail, grade: SelfGradeInputDto): SelfGradeErrorAttributionDto[]` — function, line 3124
- `const docked = new Set( (item.rubric?.criteria ?? []) .filter((criterion)` — const, line 3125
- `const NON_RECORDING_ATTEMPT_TYPES: ReadonlySet<AttemptType> = new Set(["guided_walkthrough", "skip"])` — const, line 3136
- `function defaultAttemptType(allowed: readonly AttemptType[]): AttemptType` — function, line 3138
- `function RedoWhatToFix(` — function, line 3151
- `function composeRedoAnswer(prefix: string, redoText: string): string` — function, line 3169
- `const suffix = redoText.replace(/^[ \t]+/, "")` — const, line 3170
- `function recordHintReveal(input: Parameters<typeof api.recordHintReveal>[0]): void` — function, line 3179
- `const parts: string[] = []` — const, line 3205
- `const worked = (entries ?? []).filter((entry)` — const, line 3210
- `const plain = Math.max(0, hints - worked.length)` — const, line 3211
- `let clientOnly: number` — let, line 3224
- `let clientWorked: number[] = []` — let, line 3225
- `const listedIds = new Set(server.items.map((entry)` — const, line 3230
- `const unlisted = entries.filter((entry)` — const, line 3231
- `const serverHints = server.items.filter((entry)` — const, line 3235
- `const listed = new Set<string>()` — const, line 3239
- `function chooseAttemptType(allowed: readonly AttemptType[], hintsUsed: number): AttemptType` — function, line 3270
- `const allows = (type: AttemptType)` — const, line 3271
- `function validateSelfGrade( item: PracticeItemDetail, value: SelfGradeInputDto, required: boolean ): Record<string, string>` — function, line 3276
- `const errors: Record<string, string> =` — const, line 3282
- `const points = value.criterionPoints[criterion.id]` — const, line 3284
- `function answerBoxCap(slot: HTMLElement, below: number): number` — function, line 3297
- `const scroller = slot.closest(".screen-scroll") as HTMLElement | null` — const, line 3298
- `const keybar = (document.querySelector(".keybar") as HTMLElement | null)?.offsetHeight ?? 36` — const, line 3299
- `const visible = scroller && scroller.clientHeight > 0 ? scroller.clientHeight : window.innerHeight - keybar` — const, line 3300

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
