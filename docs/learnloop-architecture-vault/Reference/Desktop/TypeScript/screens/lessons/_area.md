---
title: "Desktop area · TypeScript/screens/lessons"
type: "desktop-area-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "apps/learnloop-tauri/src/screens/lessons"
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/moc"
  - "learnloop/desktop"
  - "learnloop/desktop/area"
---

# TypeScript/screens/lessons

Parent: [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]] · Source: [apps/learnloop-tauri/src/screens/lessons](../../../../../../../apps/learnloop-tauri/src/screens/lessons)

## Responsibility

The Lessons place: every lesson the learner took, open first then finished, each with where it is (its step, its last use, a finished lesson's later check) and one action, Continue or Look back.

> [!note] Ownership boundary
> This map inventories code organization. End-to-end behavior remains in the linked workflow and concept notes.

## Child areas

No nested ownership area.

## Direct modules

| Module | Status | Purpose | Imports | Imported by |
|---|---|---|---:|---:|
| [[Reference/Desktop/TypeScript/screens/lessons/LessonsPage|LessonsPage.tsx]] | `ACTIVE` | Implements the `LessonsPage` routed desktop screen and coordinates its learner-facing workflow state. | 6 | 1 |
| [[Reference/Desktop/TypeScript/screens/lessons/lessonWords|lessonWords.ts]] | `ACTIVE` | Provides `stepOfPlan`, `stepWords`, `dayWords` within the desktop's TypeScript/screens/lessons ownership area. | 1 | 3 |

## Modification guidance

Follow a module note's inbound consumers and dependencies before moving ownership. Update architecture/workflow authority only when behavior—not merely file layout—changes.

## Related notes

- [[Architecture/Adapter Architecture#Request flow|Adapter request flow]]
- [[Architecture/Architecture Overview#Runtime composition|Runtime composition]]
- [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]]
