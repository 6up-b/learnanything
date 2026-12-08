---
title: "Desktop area · TypeScript/screens/today"
type: "desktop-area-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "apps/learnloop-tauri/src/screens/today"
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/moc"
  - "learnloop/desktop"
  - "learnloop/desktop/area"
---

# TypeScript/screens/today

Parent: [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]] · Source: [apps/learnloop-tauri/src/screens/today](../../../../../../../apps/learnloop-tauri/src/screens/today)

## Responsibility

The Today place: the daily plan view and re-entry after time away.

> [!note] Ownership boundary
> This map inventories code organization. End-to-end behavior remains in the linked workflow and concept notes.

## Child areas

No nested ownership area.

## Direct modules

| Module | Status | Purpose | Imports | Imported by |
|---|---|---|---:|---:|
| [[Reference/Desktop/TypeScript/screens/today/CalmDailyRings|CalmDailyRings.tsx]] | `ACTIVE` | Implements the `CalmDailyRings` routed desktop screen and coordinates its learner-facing workflow state. | 2 | 3 |
| [[Reference/Desktop/TypeScript/screens/today/ContinueLessonCard|ContinueLessonCard.tsx]] | `ACTIVE` | Implements the `ContinueLessonCard` routed desktop screen and coordinates its learner-facing workflow state. | 6 | 1 |
| [[Reference/Desktop/TypeScript/screens/today/DailyPlanView|DailyPlanView.tsx]] | `ACTIVE` | Implements the `DailyPlanView` routed desktop screen and coordinates its learner-facing workflow state. | 9 | 2 |
| [[Reference/Desktop/TypeScript/screens/today/IgnitionLaunchCard|IgnitionLaunchCard.tsx]] | `ACTIVE` | Implements the `IgnitionLaunchCard` routed desktop screen and coordinates its learner-facing workflow state. | 1 | 3 |
| [[Reference/Desktop/TypeScript/screens/today/LessonOfferBlock|LessonOfferBlock.tsx]] | `ACTIVE` | Implements the `LessonOfferBlock` routed desktop screen and coordinates its learner-facing workflow state. | 6 | 3 |
| [[Reference/Desktop/TypeScript/screens/today/LessonOfferPage|LessonOfferPage.tsx]] | `ACTIVE` | Implements the `LessonOfferPage` routed desktop screen and coordinates its learner-facing workflow state. | 8 | 1 |
| [[Reference/Desktop/TypeScript/screens/today/LessonSuggestionCard|LessonSuggestionCard.tsx]] | `ACTIVE` | Implements the `LessonSuggestionCard` routed desktop screen and coordinates its learner-facing workflow state. | 6 | 2 |
| [[Reference/Desktop/TypeScript/screens/today/QuestionInProgress|QuestionInProgress.tsx]] | `ACTIVE` | Implements the `QuestionInProgress` routed desktop screen and coordinates its learner-facing workflow state. | 5 | 2 |
| [[Reference/Desktop/TypeScript/screens/today/SomethingElse|SomethingElse.tsx]] | `ACTIVE` | Implements the `SomethingElse` routed desktop screen and coordinates its learner-facing workflow state. | 9 | 6 |
| [[Reference/Desktop/TypeScript/screens/today/TodayPlace|TodayPlace.tsx]] | `ACTIVE` | Implements the `TodayPlace` routed desktop screen and coordinates its learner-facing workflow state. | 32 | 1 |
| [[Reference/Desktop/TypeScript/screens/today/ZeroSighWrapUp|ZeroSighWrapUp.tsx]] | `ACTIVE` | Implements the `ZeroSighWrapUp` routed desktop screen and coordinates its learner-facing workflow state. | 1 | 3 |
| [[Reference/Desktop/TypeScript/screens/today/offerWords|offerWords.tsx]] | `ACTIVE` | Implements the `offerWords` routed desktop screen and coordinates its learner-facing workflow state. | 3 | 4 |
| [[Reference/Desktop/TypeScript/screens/today/reentry|reentry.ts]] | `ACTIVE` | Provides `reentryRefreshers`, `reentryRefresherLine` within the desktop's TypeScript/screens/today ownership area. | 1 | 1 |
| [[Reference/Desktop/TypeScript/screens/today/ringMotion|ringMotion.ts]] | `ACTIVE` | Provides `RingKey`, `RING_KEYS`, `RingProgress`, `RING_MOTION_MS` and related exports within the desktop's TypeScript/screens/today ownership area. | 1 | 1 |
| [[Reference/Desktop/TypeScript/screens/today/useAdherenceSurface|useAdherenceSurface.ts]] | `ACTIVE` | Provides `AdherenceLaunchSurface`, `PracticeDeferralResult`, `parseHumaneStreak`, `parseLaunchSurface` and related exports within the desktop's TypeScript/screens/today ownership area. | 6 | 4 |

## Modification guidance

Follow a module note's inbound consumers and dependencies before moving ownership. Update architecture/workflow authority only when behavior—not merely file layout—changes.

## Related notes

- [[Architecture/Adapter Architecture#Request flow|Adapter request flow]]
- [[Architecture/Architecture Overview#Runtime composition|Runtime composition]]
- [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]]
