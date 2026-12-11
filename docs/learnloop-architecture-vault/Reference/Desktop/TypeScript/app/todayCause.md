---
title: "Desktop module · src/app/todayCause.ts"
type: "desktop-module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
module: "desktop.src.app.todayCause"
language: "TypeScript"
area: "TypeScript/app"
source_path: "apps/learnloop-tauri/src/app/todayCause.ts"
source_paths:
  - "apps/learnloop-tauri/src/app/todayCause.ts"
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

# `src/app/todayCause.ts`

Area: [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

Provides `QUESTIONS_FROM_READING`, `MORE_AS_YOU_READ`, `NO_QUESTIONS_YET`, `CONSENT_ACTION` and related exports within the desktop's TypeScript/app ownership area.

The system-level behavior stays authoritative in the linked architecture, concept, and workflow notes; this note owns only source-level lookup facts.

^desktop-module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [apps/learnloop-tauri/src/app/todayCause.ts](../../../../../../apps/learnloop-tauri/src/app/todayCause.ts) |
| Source lines | 856 |
| Language | `TypeScript` |
| Area | [[Reference/Desktop/TypeScript/app/_area|TypeScript/app]] |
| Refactor status | `ACTIVE` |
| Activation kind | `entry-reachable build graph` |

## Activation and status evidence

> [!success] ACTIVE
> A static TypeScript import path reaches this file from the Vite entry src/main.tsx.
>
> Build/entry chain: [[Reference/Desktop/TypeScript/main|src/main.tsx]] → [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] → [[Reference/Desktop/TypeScript/app/todayCause|src/app/todayCause.ts]]

## Public API

- `export const QUESTIONS_FROM_READING = "Questions are written from the parts you read."` — const, line 44
- `export const MORE_AS_YOU_READ = "More come as you read on."` — const, line 46
- `export const NO_QUESTIONS_YET = "No questions ready yet."` — const, line 50
- `export const CONSENT_ACTION = "Give your OK"` — const, line 55
- `export const SIDECAR_CONSENT_LABEL = "Review"` — const, line 58
- `export function readableTitle(title: string): string` — function, line 62
- `export type TodayCause = /** Today's list still has questions: the plan stopped with something left. */ |` — type, line 83
- `export function waitingOnList(rows: readonly Pick<ScheduledItemDto, "practiceItemId" | "dueAt" | "dueStatus">[], now: number = Date.now()): string[]` — function, line 190
- `export function partName(labels: readonly string[], sectionCount: number): string | null` — function, line 218
- `export function readingItemIds(cards: readonly SourceLibraryCard[] | null | undefined): string[]` — function, line 283
- `export function todayCause(input:` — function, line 320
- `export function bookQuestionsLine(card: SourceLibraryCard | null | undefined, ai: AiConnectionDto | null):` — function, line 504
- `export function askableReadingQuestion( cards: readonly SourceLibraryCard[] | null | undefined, queue: QueueSnapshot | null | undefined, answered: string | null = null, now: number = Date.now() ): ScheduledItemDto | null` — function, line 527
- `export function causeUnderway(cause: TodayCause | null | undefined): boolean` — function, line 548
- `export function heldLine(cards: readonly SourceLibraryCard[] | null | undefined): string | null` — function, line 555
- `export function notAskableOnList(cards: readonly SourceLibraryCard[] | null | undefined, listItemIds: readonly string[], listWaiting: readonly string[]): string[]` — function, line 565
- `export const ONE_BOOK_AT_A_TIME = "LearnLoop gets one book ready at a time."` — const, line 597
- `export function topicCountWords(topics: TopicCount): string` — function, line 609
- `export function allReadWords(title: string): string` — function, line 616
- `export const ON_TODAY = "They'll be on Today."` — const, line 621
- `export const NOTHING_TO_DO = "You don’t need to do anything for them."` — const, line 624
- `export const KEEP_OPEN = "Leave LearnLoop open meanwhile: closing it stops the work until you try again."` — const, line 629
- `export const KEEP_OPEN_ON_DESKTOP = "Leave LearnLoop open on your desktop meanwhile: closing it there stops the work until you try again."` — const, line 631
- `export const OPEN_THE_BOOK = "Open the book"` — const, line 634
- `export function causeWait(cause: TodayCause):` — function, line 645
- `export const READING_SAVED = "Your reading is saved. Questions will be written when the desktop is running."` — const, line 704
- `export const TOPICS_NOT_WRITTEN = "Not every topic's questions could be written."` — const, line 708
- `export function readyWithWorkSentence(cause: Extract<TodayCause,` — function, line 711
- `export function causeTopicsFailed(cause: TodayCause): string | null` — function, line 726
- `export function causeSentence(cause: TodayCause): string` — function, line 731
- `export const GOAL_NOTHING_LEAD = "Nothing for this goal is ready to practise yet:"` — const, line 785
- `export const GOAL_NOT_UP_TODAY = "Nothing for this goal is up today. Its questions come back on the days they're due."` — const, line 786
- `export function goalCauseSentence(cause: TodayCause): string` — function, line 788
- `export const PLAN_FINISHED = "Nothing else is needed today."` — const, line 797
- `export const PLAN_STOPPED_WITH_MORE = "The plan stopped here, but there's more for today if you'd like it."` — const, line 800
- `export const KEEP_GOING_NOTHING_LEAD = "Nothing more to plan today."` — const, line 803
- `export function continueLessonLine(title: string): string` — function, line 806
- `export const LESSON_KEPT = "Your lesson is kept. It's on Today when you want it."` — const, line 811
- `export function causeActionLabel(cause: TodayCause): string | null` — function, line 814
- `export function causeSecondActionLabel(cause: TodayCause): string | null` — function, line 847
- `export function causeSendsPassages(cause: TodayCause): boolean` — function, line 852
- `export const WHATS_SENT = "what's sent"` — const, line 856

## Internal implementation anchors

- `const trimmed = (title || "").trim()` — const, line 63
- `const name = decodeURIComponent(trimmed.split("/").pop() ?? trimmed).replace(/\.[A-Za-z0-9]` — const, line 65
- `const words = name.split(/[_\-.\s]+/).filter(Boolean)` — const, line 66
- `const lower = words.every((word)` — const, line 68
- `const FAILURE_RETRY_LABELS: ReadonlySet<string> = new Set(["Retry", "Try again"])` — const, line 76
- `type Progress =` — type, line 78
- `type TopicCount =` — type, line 81
- `type AllRead =` — type, line 164
- `function shownLine(card: SourceLibraryCard, ai: AiConnectionDto | null): SourceStatusLineDto | null` — function, line 166
- `function questionsOf(card: SourceLibraryCard): ReadingQuestionsDto | null` — function, line 172
- `function laterOf(questions: ReadingQuestionsDto): ReadonlySet<string>` — function, line 178
- `function askableWritten(questions: ReadingQuestionsDto): number` — function, line 183
- `type Rank = "waiting_ok" | "needs_ai" | "failed" | "no_topics" | "section_failed" | "needs_look" | "on_the_way" | "section_writing" | "section_waiting" | "reading_saved"` — type, line 196
- `const ORDER: readonly Rank[] = ["waiting_ok", "needs_ai", "failed", "no_topics", "section_failed", "needs_look", "on_the_way", "section_writing", "section_waiting", "reading_saved"]` — const, line 197
- `function rankOf(line: SourceStatusLineDto | null, ai: AiConnectionDto | null): Rank | null` — function, line 199
- `const action = line.action` — const, line 201
- `const consent = ai ? ai.needs === "consent" || (ai.needs === null && action.label === SIDECAR_CONSENT_LABEL) : action.label === SIDECAR_CONSENT_LABEL` — const, line 204
- `const named = [...new Set(labels.map((label)` — const, line 219
- `function fromReading(questions: ReadingQuestionsDto, labels: readonly string[]): boolean` — function, line 226
- `const partial = new Set([...(questions.partRead ?? []), ...(questions.owed ?? [])])` — const, line 227
- `function stillWriting(entry:` — function, line 234
- `function stoppedEntries(questions: ReadingQuestionsDto): ReadingQuestionsDto["failed"]` — function, line 239
- `function writingProgress(questions: ReadingQuestionsDto): Progress | null` — function, line 246
- `const progress = questions.progress` — const, line 247
- `const others = questions.sections.some((label)` — const, line 249
- `function bookTopics(questions: ReadingQuestionsDto, part: string | null): TopicCount | null` — function, line 258
- `const topics = questions.topics` — const, line 259
- `const own = [...questions.sections, ...questions.writing].every((label)` — const, line 262
- `function placedDetail(detail: WritingDetailDto, topics: TopicCount | null): WritingDetailDto` — function, line 270
- `const topic = detail.topic` — const, line 271
- `function allReadOf(questions: ReadingQuestionsDto | null, phone: boolean): AllRead` — function, line 276
- `function readyWithSectionWork(card: SourceLibraryCard, questions: ReadingQuestionsDto, count: number, itemId: string | null): TodayCause | null` — function, line 289
- `const stopped = stoppedEntries(questions)` — const, line 291
- `const part = partName(questions.sections, questions.sectionCount)` — const, line 292
- `const topics = bookTopics(questions, part)` — const, line 293
- `const unknown = input.listUnknown === true` — const, line 329
- `const readable = input.cards.filter((card)` — const, line 331
- `const listed = input.listItemIds ?? []` — const, line 334
- `const waiting = new Set(input.listWaiting ?? [])` — const, line 335
- `const notNow = new Set<string>()` — const, line 337
- `const questions = questionsOf(card)` — const, line 339
- `const own = new Set(questions.itemIds)` — const, line 341
- `const later = laterOf(questions)` — const, line 342
- `const mine = listed.filter((id)` — const, line 344
- `const found: Array<` — const, line 356
- `const rank = rankOf(shownLine(card, input.ai), input.ai)` — const, line 358
- `const questions = questionsOf(card)` — const, line 362
- `const rank = rankOf(entry.statusLine, input.ai)` — const, line 371
- `const hits = found.filter((entry)` — const, line 377
- `const first = hits[0]` — const, line 378
- `const line = first.card?.statusLine ?? null` — const, line 380
- `const questions = first.card ? questionsOf(first.card) : null` — const, line 381
- `const written = unknown && questions && askableWritten(questions) > 0 && first.card ? readyWithSectionWork(first.card, questions, askableWritten(questions), null) : null` — const, line 399
- `const stopped = questions ? stoppedEntries(questions) : []` — const, line 403
- `const waiting = questions?.waiting?.length ?` — const, line 410
- `const copied = questions?.progress && line?.progress && questions.progress.done === line.progress.done && questions.progress.total === line.progress.total` — const, line 416
- `const firstBuild = Boolean(line?.progress) && !copied && (line?.minutes ?? null) === null` — const, line 418
- `const behind = (first.line ?? line)?.waitingBehind ?? null` — const, line 420
- `const queued = hits.slice(1).filter((hit)` — const, line 421
- `const written = unknown && questions && askableWritten(questions) > 0 && first.card ? readyWithSectionWork(first.card, questions, askableWritten(questions), null) : null` — const, line 428
- `const labels = questions?.writing.length ? questions.writing : questions?.owed ?? []` — const, line 432
- `const part = partName(labels, questions?.sectionCount ?? 0)` — const, line 433
- `const topics = questions ? bookTopics(questions, part) : null` — const, line 434
- `const finished = questions?.waiting ?? []` — const, line 449
- `const labels = finished.length ? finished : questions?.beforeBuild ?? []` — const, line 450
- `const questions = questionsOf(card)` — const, line 462
- `const withQuestions = readable.find((card)` — const, line 467
- `const askable = unknown ? readable.find((card)` — const, line 468
- `const questions = questionsOf(card)` — const, line 470
- `const questions = questionsOf(askable) as ReadingQuestionsDto` — const, line 475
- `const finishedNone = (card: SourceLibraryCard)` — const, line 482
- `const readSome = readable.find((card)` — const, line 484
- `const questions = questionsOf(readSome) as ReadingQuestionsDto` — const, line 486
- `const to = questions.readTo ?? null` — const, line 487
- `const unfinished = readable.find((card)` — const, line 491
- `const finished = withQuestions ?? readable.find(finishedNone)` — const, line 493
- `const cause = todayCause(` — const, line 506
- `const wait = cause ? causeWait(cause) : null` — const, line 507
- `const questions = questionsOf(card)` — const, line 508
- `const count = questions ? askableWritten(questions) : 0` — const, line 509
- `const waiting = wait !== null` — const, line 512
- `const title = readableTitle(card.title)` — const, line 514
- `const ready = count === 1 ? `1 question on “$` — const, line 515
- `const where = count === 1 ? "It's on Today." : "They're on Today."` — const, line 516
- `const rows = queue.sections.flatMap((section)` — const, line 534
- `const cause = todayCause(` — const, line 535
- `function questionsWord(count: number): string` — function, line 542
- `const readable = (cards ?? []).filter((card)` — const, line 556
- `const held = readable.reduce((sum, card)` — const, line 557
- `const more = readable.some((card)` — const, line 559
- `const later = new Set((cards ?? []).flatMap((card)` — const, line 567
- `const waiting = new Set(listWaiting)` — const, line 568
- `function readToSentence(cause: Extract<TodayCause,` — function, line 573
- `const place = cause.place` — const, line 574
- `const book = `“$` — const, line 575
- `function waitingWords(title: string, part: string | null, fromReading = false): string` — function, line 585
- `function minutesWords(minutes: number): string` — function, line 592
- `function topicsDone(progress: Progress): string` — function, line 599
- `function topicsWord(n: number): string` — function, line 603
- `function allReadBlock(cause:` — function, line 638
- `const amount = cause.progress && cause.progress.total > 0 ? ` · $` — const, line 652
- `const usually = cause.minutes !== null ? ` · $` — const, line 653
- `const queued = cause.queued?.length ? `$` — const, line 654
- `const promise = cause.waiting ? waitingWords(cause.title, cause.waiting.part, cause.waiting.fromReading === true) : null` — const, line 655
- `const amount = cause.topics ? ` · $` — const, line 668
- `const after = cause.allRead ? allReadBlock(cause,` — const, line 670
- `function fromWhatYouRead(cause:` — function, line 690
- `function readySentence(cause:` — function, line 694
- `const progress = cause.writing.progress` — const, line 713
- `const more = cause.writing.topics ? `$` — const, line 714
- `const verb = cause.count === 1 ? "is" : "are"` — const, line 717
- `const failed = causeTopicsFailed(cause)` — const, line 738
- `const wait = causeWait(cause) as` — const, line 766
- `const failed = causeTopicsFailed(cause)` — const, line 767
- `const after = failed ? `$` — const, line 768
- `const sentence = causeSentence(cause)` — const, line 789
- `const joined = sentence.startsWith("LearnLoop") ? sentence : `$` — const, line 791

## Who imports or calls it

> [!note] Static-evidence boundary
> “Calls” here means an import/module edge plus a source reference to the imported name. React render callbacks, props, Tauri string dispatch, macro expansion, browser/Cargo entry points, and data-driven routing can add runtime consumers that static text cannot prove.

- [[Reference/Desktop/TypeScript/app/App|src/app/App.tsx]] — import-or-re-export: `LESSON_KEPT`; references `LESSON_KEPT`
- [[Reference/Desktop/TypeScript/app/autoAdvance|src/app/autoAdvance.ts]] — import-or-re-export: `askableReadingQuestion`; references `askableReadingQuestion`
- [[Reference/Desktop/TypeScript/app/waitDetail|src/app/waitDetail.ts]] — import-or-re-export: `TodayCause`; references `TodayCause`
- [[Reference/Desktop/TypeScript/components/BookCard|src/components/BookCard.tsx]] — import-or-re-export: `CONSENT_ACTION`, `QUESTIONS_FROM_READING`, `SIDECAR_CONSENT_LABEL`, `readableTitle`; references `CONSENT_ACTION`, `QUESTIONS_FROM_READING`, `SIDECAR_CONSENT_LABEL`, `readableTitle`
- [[Reference/Desktop/TypeScript/components/SessionFinishHud|src/components/SessionFinishHud.tsx]] — import-or-re-export: `readingItemIds`; references `readingItemIds`
- [[Reference/Desktop/TypeScript/screens/FeedbackScreen|src/screens/FeedbackScreen.tsx]] — import-or-re-export: `readingItemIds`; references `readingItemIds`
- [[Reference/Desktop/TypeScript/screens/desks/source/ScopedSource|src/screens/desks/source/ScopedSource.tsx]] — import-or-re-export: `bookQuestionsLine`; references `bookQuestionsLine`
- [[Reference/Desktop/TypeScript/screens/reader/GuideRail|src/screens/reader/GuideRail.tsx]] — import-or-re-export: `ON_TODAY`, `QUESTIONS_FROM_READING`, `readableTitle`; references `ON_TODAY`, `QUESTIONS_FROM_READING`, `readableTitle`
- [[Reference/Desktop/TypeScript/screens/reader/LibraryAnswer|src/screens/reader/LibraryAnswer.tsx]] — import-or-re-export: `readableTitle`; references `readableTitle`
- [[Reference/Desktop/TypeScript/screens/reader/voices|src/screens/reader/voices.tsx]] — import-or-re-export: `readableTitle`; references `readableTitle`
- [[Reference/Desktop/TypeScript/screens/today/TodayPlace|src/screens/today/TodayPlace.tsx]] — import-or-re-export: `GOAL_NOT_UP_TODAY`, `KEEP_GOING_NOTHING_LEAD`, `NO_QUESTIONS_YET`, `PLAN_FINISHED`, `PLAN_STOPPED_WITH_MORE`, `TodayCause`, `WHATS_SENT`, `causeActionLabel`, `causeSecondActionLabel`, `causeSendsPassages`, `causeSentence`, `causeTopicsFailed`, `causeUnderway`, `causeWait`, `continueLessonLine`, `goalCauseSentence`, `heldLine`, `notAskableOnList`, `readingItemIds`, `readyWithWorkSentence`, `todayCause`, `waitingOnList`; references `GOAL_NOT_UP_TODAY`, `KEEP_GOING_NOTHING_LEAD`, `NO_QUESTIONS_YET`, `PLAN_FINISHED`, `PLAN_STOPPED_WITH_MORE`, `TodayCause`, `WHATS_SENT`, `causeActionLabel`, `causeSecondActionLabel`, `causeSendsPassages`, `causeSentence`, `causeTopicsFailed`, `causeUnderway`, `causeWait`, `continueLessonLine`, `goalCauseSentence`, `heldLine`, `notAskableOnList`, `readingItemIds`, `readyWithWorkSentence`, `todayCause`, `waitingOnList`

## Dependencies

### Desktop source modules

- [[Reference/Desktop/TypeScript/api/dto|src/api/dto.ts]] — import-or-re-export; imports `AiConnectionDto`, `BuildDetailDto`, `PendingAddDto`, `QueueSnapshot`, `ReadingQuestionsDto`, `ScheduledItemDto`, `SourceLibraryCard`, `SourceStatusLineDto`, `WritingDetailDto`
- [[Reference/Desktop/TypeScript/copy/waiting|src/copy/waiting.ts]] — import-or-re-export; imports `WAITING_COPY`

### Assets, platform, and third-party dependencies

No explicit asset, standard-library, package, or crate dependency was detected.

## Larger desktop and workflow participation

- [[Architecture/Adapter Architecture#Request flow|adapter request flow]] — places this module on the UI/sidecar boundary.
- [[Workflows/Start a Learning Cycle#Desktop|desktop learning cycle]] — shows the user-facing session path.
- [[Concepts/Learning System#One attempt|one-attempt model]] — owns learning semantics.

The workflow note owns end-to-end sequencing; this module note describes only its local participation and edges.

## Tests that define behavior

- [apps/learnloop-tauri/src/screens/today/TodayPlace.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/today/TodayPlace.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/reader/sectionDone.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/reader/sectionDone.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/screens/LibraryPlace.wholeBook.test.tsx](../../../../../../apps/learnloop-tauri/src/screens/LibraryPlace.wholeBook.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/copy/denyList.test.tsx](../../../../../../apps/learnloop-tauri/src/copy/denyList.test.tsx) — vitest test: imports and executes this module under jsdom (`npm test`).
- [apps/learnloop-tauri/src/app/todayCause.test.ts](../../../../../../apps/learnloop-tauri/src/app/todayCause.test.ts) — vitest test: imports and executes this module under jsdom (`npm test`).

## Modification guidance

- Change this source at its stated ownership boundary, then check every inbound consumer and outbound dependency listed above.
- Run `npm run typecheck`, `npm test` and `npm run frontend:build` from `apps/learnloop-tauri`; for Rust changes also run `cargo test` from `apps/learnloop-tauri/src-tauri`.
- Update the canonical concept or workflow note when system semantics change; do not copy that explanation into this generated reference.

### Regeneration checklist

1. Modify [apps/learnloop-tauri/src/app/todayCause.ts](../../../../../../apps/learnloop-tauri/src/app/todayCause.ts) and focused tests.
2. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_generate.py`.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/desktop_validate.py`.
