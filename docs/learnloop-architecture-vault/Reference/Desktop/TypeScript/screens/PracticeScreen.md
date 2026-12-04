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
| Source lines | 3342 |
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

- `export function notRightNowLabel(options:` — function, line 139
- `export function PracticeScreen(` — function, line 143
- `export function helpRecordLine(` — function, line 3231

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
- `const originalPageOpen = useRef(false)` — const, line 284
- `const ratingTap = algoConfig().ratingTap` — const, line 307
- `const firstHint = useFirstHintProgress(` — const, line 314
- `const firstHintRef = useRef(firstHint.value)` — const, line 316
- `const hintSeenRef = useRef(hintSeen)` — const, line 323
- `const seeHint = useCallback(()` — const, line 325
- `const simple = simplePracticeFeedback()` — const, line 340
- `const disclosedRef = useRef(disclosed)` — const, line 353
- `const mountedRef = useRef(true)` — const, line 359
- `const proposalOriginRef = useRef(proposalOrigin)` — const, line 361
- `const submissionId = useRef(restoredSubmissionId?.trim() || crypto.randomUUID())` — const, line 363
- `const latestDraft = useRef(` — const, line 364
- `const suppressDraftFlush = useRef(false)` — const, line 381
- `const vaultFrozen = useRef(false)` — const, line 382
- `const reloadOnResume = useRef(false)` — const, line 386
- `const deferAvailable = typeof api.practiceDeferNotNow === "function"` — const, line 395
- `const draftWrites = useRef<Promise<unknown>>(Promise.resolve())` — const, line 396
- `const isTeachBack = item?.practiceMode === "teach_back"` — const, line 397
- `const teachBackRef = useRef(true)` — const, line 402
- `const teachBackActive = item ? item.practiceMode === "teach_back" : Boolean(restoredTeachBack)` — const, line 407
- `const openedAtMs = useRef(Date.now())` — const, line 414
- `const elapsedSeconds = ()` — const, line 420
- `const activeClock = useAttemptClock()` — const, line 428
- `const attemptProgressRef = useRef<AttemptProgress>("no_draft")` — const, line 437
- `const stepsWorkRef = useRef<string | null>(null)` — const, line 441
- `const onStepsWork = useCallback((workMd: string)` — const, line 442
- `const askState = ():` — const, line 443
- `const steps = stepsWorkRef.current` — const, line 444
- `const askStateRef = useRef(askState)` — const, line 451
- `const panelOn = algoConfig().ask !== null` — const, line 462
- `const openAsk = (options?:` — const, line 479
- `const openAskRef = useRef(openAsk)` — const, line 503
- `const editorSlotRef = useRef<HTMLDivElement>(null)` — const, line 517
- `const belowRef = useRef<HTMLDivElement>(null)` — const, line 518
- `const recomputeEditorMax = useCallback(()` — const, line 521
- `const slot = editorSlotRef.current` — const, line 522
- `const below = belowRef.current?.offsetHeight ?? 0` — const, line 524
- `const sessionMovedRef = useRef(sessionMoved)` — const, line 548
- `const deferralFreeze = useRef(false)` — const, line 553
- `const draftSavingDisabled = ()` — const, line 557
- `const saveDraft = useCallback(()` — const, line 561
- `const draft = latestDraft.current` — const, line 562
- `const write = draftWrites.current.catch(()` — const, line 563
- `const flushDraft = useCallback(async ()` — const, line 569
- `const settleDraftForVaultSwitch = useCallback(async ()` — const, line 581
- `const adaptive = algoConfig().adaptiveHints` — const, line 593
- `const answerRef = useRef(answer)` — const, line 595
- `const adaptiveHints = useAdaptiveHints(` — const, line 597
- `const deliveredHints = adaptiveHints.entries.length` — const, line 617
- `const frozen = restoredDisclosure ?` — const, line 648
- `let cancelled = false` — let, line 670
- `const abandonLoad = ()` — const, line 682
- `const recoverOrLoad = async ()` — const, line 689
- `const retryKey = restoredSubmissionId?.trim()` — const, line 690
- `const recovery = await api.recoverPracticeSubmission(` — const, line 693
- `const recoveredItem = await api.getPracticeItem(practiceItemId).catch(()` — const, line 703
- `const routed = await routeAfterAttempt(recovery.result, recoveredItem, abandonLoad)` — const, line 708
- `const recovery = committedAttemptRecovery(error)` — const, line 721
- `const timer = setTimeout(()` — const, line 765
- `const frozen = disclosedRef.current` — const, line 782
- `const practiceReady = item !== null && probeLoadState === "ready"` — const, line 794
- `const probeActive = Boolean(probe?.active && probe.presentationId)` — const, line 795
- `const notRightNow = item?.notRightNow ?? null` — const, line 799
- `const canDefer = deferAvailable && Boolean(notRightNow?.offered) && !isTeachBack && !probeActive && !selfGradeVisible` — const, line 800
- `const deferReplacesSkip = canDefer && Boolean(notRightNow?.letsGo)` — const, line 802
- `const deferKeys = [ ...(canDefer ? [` — const, line 803
- `const interactionReady = practiceReady && committedRecovery === null && !vaultChanging && !sessionMoved` — const, line 808
- `const workbenchAvailable = algoConfig().workbench && practiceReady && committedRecovery === null && !probeActive && !isTeachBack && !redo && !primed` — const, line 814
- `const workbenchOffered = workbenchAvailable && !vaultChanging` — const, line 815
- `const wbAutoOpened = useRef(false)` — const, line 824
- `const wbOrigin = planPresentationId ? "plan" : "practice"` — const, line 825
- `const wbEntry = wbOrigin === "plan" ? "plan" : "practice_screen"` — const, line 826
- `const hintsUsedRef = useRef(hintsUsed)` — const, line 830
- `const carriedRef = useRef(` — const, line 834
- `const serveRef = useRef(` — const, line 837
- `const enteringSteps = useRef(false)` — const, line 846
- `const transition = useRef(` — const, line 851
- `const stepsShown = useRef(false)` — const, line 852
- `const beginTransition = useCallback((): number | null` — const, line 853
- `const endTransition = useCallback((token: number)` — const, line 858
- `const handOff = useCallback(async (): Promise<number>` — const, line 861
- `const handOffFailed = useCallback((token: number, heldAt: number | undefined)` — const, line 866
- `const showSteps = useCallback((next: WorkbenchSessionDto)` — const, line 871
- `const openWorkbench = useCallback(async ()` — const, line 875
- `const token = beginTransition()` — const, line 877
- `let heldAt: number | undefined` — let, line 879
- `const result = await api.workbenchOpen(` — const, line 882
- `const resumeWorkbench = useCallback(async (entry: WorkbenchSummaryDto)` — const, line 898
- `const token = beginTransition()` — const, line 899
- `let heldAt: number | undefined` — let, line 901
- `const result = await api.workbenchOpen(` — const, line 906
- `const backToAnswerBox = useCallback((closing: WorkbenchSessionDto | null)` — const, line 920
- `const carried = closing?.carriedHints ?? 0` — const, line 923
- `const earlier = closing?.earlierOpened === true` — const, line 931
- `const refreshWbItemSessions = useCallback(()` — const, line 942
- `const itemId = item.id` — const, line 944
- `const wbItemSessions = item && wbItems.itemId === item.id ? wbItems.sessions : []` — const, line 962
- `const assistPending = workbenchOffered && item !== null && (wbItems.itemId !== item.id || wbItems.state === "pending")` — const, line 964
- `const assistLookupFailed = workbenchOffered && item !== null && wbItems.itemId === item.id && wbItems.state === "failed"` — const, line 965
- `const assistPendingRef = useRef(assistPending)` — const, line 966
- `const wbOpenEntry = wbItemSessions.find((entry)` — const, line 968
- `const stepsMode = workbenchAvailable && wbSession !== null` — const, line 969
- `const bookCarried = bookLeft || wbItemSessions.some((entry)` — const, line 981
- `const bookCounts = bookCarried || pageSeen` — const, line 985
- `const earlierCounted = earlierCountedFor !== null && earlierCountedFor === submissionId.current` — const, line 989
- `const answerHints = hintsUsed + (bookCounts ? 1 : 0)` — const, line 990
- `const onKey = (event: KeyboardEvent)` — const, line 1014
- `const ctrl = event.ctrlKey || event.metaKey` — const, line 1045
- `const onResize = ()` — const, line 1101
- `const observer = new ResizeObserver(()` — const, line 1103
- `const scorePreview = useMemo(()` — const, line 1111
- `let score = Math.round(Object.values(selfGrade.criterionPoints).reduce((sum, value)` — let, line 1113
- `const fatal = item.rubric.fatalErrors.find((candidate)` — const, line 1116
- `const onYourOwnCheck = item?.activeFollowupKind === "cold_retry" || item?.activeFollowupKind === "certification_cold_probe"` — const, line 1124
- `const intentCheck = (probeActive ? probe?.intentCheck : undefined) ?? item?.intentCheck ?? null` — const, line 1136
- `const asPrinted = useAsPrinted(item?.id)` — const, line 1144
- `const originalPageOffered = !probeActive && !onYourOwnCheck && !isTeachBack && !intentCheck?.locatorsHidden` — const, line 1145
- `function openOriginalPage(target:` — function, line 1146
- `const coldTakeStep = onYourOwnCheck && Boolean(intentCheck?.helpHeader)` — const, line 1157
- `const coldCheck = Boolean(intentCheck?.cold) || onYourOwnCheck` — const, line 1158
- `function practiceAskTarget(extra?: Partial<AskTarget>): AskTarget` — function, line 1162
- `function onFigureEvent(event: PanelFigureEvent)` — function, line 1181
- `function onAskAnswered(answered:` — function, line 1186
- `const refreshHelpRecord = useCallback(()` — const, line 1194
- `const key = submissionId.current` — const, line 1196
- `const shownHintCount = adaptiveHints.entries.length` — const, line 1210
- `const takeWorkedFromAsk = adaptive && !probeActive && !isTeachBack ? (level: 4 | 5)` — const, line 1217
- `const askReturnFocus = useRef<HTMLElement | null>(null)` — const, line 1222
- `function closeDockedAsk()` — function, line 1226
- `const back = askReturnFocus.current` — const, line 1228
- `function onEarlierOpened()` — function, line 1233
- `const key = submissionId.current` — const, line 1235
- `function revealHint()` — function, line 1244
- `function revealAuthoredHint()` — function, line 1275
- `async function revealAuthoredAt(index: number): Promise<string | null>` — function, line 1291
- `const recorded = await Promise.resolve(api.recordHintReveal?.(` — const, line 1300
- `async function stopDiagnosing()` — function, line 1310
- `const stopped = await api.stopProbeDiagnosing(item.id)` — const, line 1313
- `const askTutor = ()` — const, line 1317
- `async function routeAfterAttempt( result: AttemptResultDto, recoveredItem: PracticeItemDetail | null = item, cancelled: ()` — function, line 1330
- `const learningObjectId = recoveredItem?.learningObjectId ?? result.learningObjectId` — const, line 1336
- `const learningObjectTitle = recoveredItem?.learningObjectTitle ?? result.learningObjectId` — const, line 1337
- `const next = await nextDiagnosticItem(learningObjectId, null, cancelled)` — const, line 1349
- `function pressStuck()` — function, line 1370
- `const editor = editorSlotRef.current?.querySelector<HTMLElement>("[role=textbox]")` — const, line 1373
- `async function freezeBeforeSelfGrade(itemId: string, key: string): Promise<void>` — function, line 1380
- `const frozen =` — const, line 1382
- `async function submit(gradeOverride?: SelfGradeInputDto)` — function, line 1401
- `const submittedItemId = item.id` — const, line 1403
- `const submittedKey = submissionId.current` — const, line 1404
- `const grade = gradeOverride ?? selfGrade` — const, line 1407
- `const emptyStuck = stuck && !answer.trim() && !whyLine.trim() && !redo` — const, line 1410
- `const validation = emptyStuck ?` — const, line 1423
- `const result = await api.submitAttempt(` — const, line 1433
- `const routed = await routeAfterAttempt(result, item, ()` — const, line 1483
- `const recovery = committedAttemptRecovery(error)` — const, line 1486
- `const command = getCommandError(error)` — const, line 1495
- `async function skip()` — function, line 1514
- `const skippedIdentity =` — const, line 1516
- `async function deferNotNow()` — function, line 1530
- `const deferredIdentity =` — const, line 1532
- `const raw = await api.practiceDeferNotNow(` — const, line 1541
- `const result = parseDeferralResult(raw)` — const, line 1547
- `async function acknowledgeCheckpoint(practiceItemId: string, expectedSubmissionId: string): Promise<boolean>` — function, line 1564
- `const result = await api.acknowledgePracticeSubmission(` — const, line 1567
- `const loadError = itemLoadError ?? probeLoadError` — const, line 1582
- `const diagnostic = committedRecovery.attemptType === "diagnostic_probe" || probeActive` — const, line 1608
- `const dockedPanel = dockedAsk && panelOn && !stepsMode ? ( <AskOverlay variant="docked" target=` — const, line 1698
- `const on = answerConfidence === level` — const, line 2506
- `const locked = submitting || selfGradeVisible` — const, line 2507
- `function TeachBackConversation(` — function, line 2625
- `const startedRef = useRef(false)` — const, line 2654
- `const transcriptRef = useRef<HTMLDivElement | null>(null)` — const, line 2655
- `const activeClock = useAttemptClock()` — const, line 2658
- `const clockKey = `teach_back:$` — const, line 2659
- `const lastRole = turns.length > 0 ? turns[turns.length - 1].role : null` — const, line 2664
- `const needsText = turns.length === 0 || lastRole === "ai"` — const, line 2668
- `const start = useCallback(()` — const, line 2670
- `const node = transcriptRef.current` — const, line 2700
- `async function send(finish = false)` — function, line 2704
- `const text = input.trim()` — const, line 2706
- `const result = await api.submitTeachBackTurn(` — const, line 2712
- `const onKey = (event: KeyboardEvent)` — const, line 2740
- `const submitLabel = turns.length === 0 ? "Start teaching" : lastRole === "learner" ? "Continue" : "Send answer"` — const, line 2751
- `const questionsAnswered = asked > 0 && lastRole === "learner"` — const, line 2753
- `function gradeFromParts( item: PracticeItemDetail, base: SelfGradeInputDto, got: (criterionId: string)` — function, line 2870
- `function PlainSelfGrade(` — function, line 2889
- `const criteria = item.rubric?.criteria ?? []` — const, line 2926
- `const fullAnswer = expectedAnswerText(item.expectedAnswer).trim()` — const, line 2927
- `const exposure = useAnswerExposure(exposureKey, showFullAnswer && Boolean(fullAnswer), recordDisplay)` — const, line 2932
- `function SelfGradePanel(` — function, line 2988
- `const awarded = value.criterionPoints[criterion.id] ?? 0` — const, line 3019
- `const docked = awarded < criterion.points` — const, line 3020
- `const points = Number(event.target.value)` — const, line 3036
- `const stillDocked = points < criterion.points` — const, line 3037
- `function CriterionErrorPicker(` — function, line 3101
- `const selected = new Set( (value.errorAttributions ?? []).filter((a)` — const, line 3112
- `const toggle = (errorType: string)` — const, line 3115
- `const list = value.errorAttributions ?? []` — const, line 3116
- `const exists = list.some((a)` — const, line 3117
- `const relevant = candidates.filter((c)` — const, line 3125
- `const others = candidates.filter((c)` — const, line 3126
- `const chip = (c: CandidateErrorTypeDto)` — const, line 3127
- `function prunedAttributions(item: PracticeItemDetail, grade: SelfGradeInputDto): SelfGradeErrorAttributionDto[]` — function, line 3164
- `const docked = new Set( (item.rubric?.criteria ?? []) .filter((criterion)` — const, line 3165
- `const NON_RECORDING_ATTEMPT_TYPES: ReadonlySet<AttemptType> = new Set(["guided_walkthrough", "skip"])` — const, line 3176
- `function defaultAttemptType(allowed: readonly AttemptType[]): AttemptType` — function, line 3178
- `function RedoWhatToFix(` — function, line 3191
- `function composeRedoAnswer(prefix: string, redoText: string): string` — function, line 3209
- `const suffix = redoText.replace(/^[ \t]+/, "")` — const, line 3210
- `function recordHintReveal(input: Parameters<typeof api.recordHintReveal>[0]): void` — function, line 3219
- `const parts: string[] = []` — const, line 3245
- `const worked = (entries ?? []).filter((entry)` — const, line 3250
- `const plain = Math.max(0, hints - worked.length)` — const, line 3251
- `let clientOnly: number` — let, line 3264
- `let clientWorked: number[] = []` — let, line 3265
- `const listedIds = new Set(server.items.map((entry)` — const, line 3270
- `const unlisted = entries.filter((entry)` — const, line 3271
- `const serverHints = server.items.filter((entry)` — const, line 3275
- `const listed = new Set<string>()` — const, line 3279
- `function chooseAttemptType(allowed: readonly AttemptType[], hintsUsed: number): AttemptType` — function, line 3310
- `const allows = (type: AttemptType)` — const, line 3311
- `function validateSelfGrade( item: PracticeItemDetail, value: SelfGradeInputDto, required: boolean ): Record<string, string>` — function, line 3316
- `const errors: Record<string, string> =` — const, line 3322
- `const points = value.criterionPoints[criterion.id]` — const, line 3324
- `function answerBoxCap(slot: HTMLElement, below: number): number` — function, line 3337
- `const scroller = slot.closest(".screen-scroll") as HTMLElement | null` — const, line 3338
- `const keybar = (document.querySelector(".keybar") as HTMLElement | null)?.offsetHeight ?? 36` — const, line 3339
- `const visible = scroller && scroller.clientHeight > 0 ? scroller.clientHeight : window.innerHeight - keybar` — const, line 3340

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `PracticeScreen`; references `PracticeScreen`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/client|src/api/client.ts]] — import-or-re-export; imports `api`
- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `AttemptProgress`, `AttemptResultDto`, `AttemptType`, `CandidateErrorTypeDto`, `DifficultyRating`, `FirstHintProgress`, `HelpRecordDto`, `NotRightNowDto`, `PracticeItemDetail`, `ProbeBlockEndDto`, `ProbeContractDto`, `RubricCriterionDto`, `SelfGradeDisclosureDto`, `SelfGradeErrorAttributionDto`, `SelfGradeInputDto`, `SessionSnapshot`, `TeachBackStateDto`, `TeachBackTurnDto`, `WorkbenchSessionDto`, `WorkbenchSummaryDto`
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
