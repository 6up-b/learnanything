---
title: "Desktop area · TypeScript/screens/knowledgeMap"
type: "desktop-area-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "apps/learnloop-tauri/src/screens/knowledgeMap"
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/moc"
  - "learnloop/desktop"
  - "learnloop/desktop/area"
---

# TypeScript/screens/knowledgeMap

Parent: [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]] · Source: [apps/learnloop-tauri/src/screens/knowledgeMap](../../../../../../../apps/learnloop-tauri/src/screens/knowledgeMap)

## Responsibility

Knowledge Map transparency overlays: the Recently Moved to ● top strip, Goal/Quest and 7d/30d ghost-ring delta filters, Capability Receipts, and asymmetric dependency cones.

> [!note] Ownership boundary
> This map inventories code organization. End-to-end behavior remains in the linked workflow and concept notes.

## Child areas

No nested ownership area.

## Direct modules

| Module | Status | Purpose | Imports | Imported by |
|---|---|---|---:|---:|
| [[Reference/Desktop/TypeScript/screens/knowledgeMap/TransparencyStrip|TransparencyStrip.tsx]] | `ACTIVE` | Implements the `TransparencyStrip` routed desktop screen and coordinates its learner-facing workflow state. | 1 | 1 |

## Modification guidance

Follow a module note's inbound consumers and dependencies before moving ownership. Update architecture/workflow authority only when behavior—not merely file layout—changes.

## Related notes

- [[Architecture/Adapter Architecture#Request flow|Adapter request flow]]
- [[Architecture/Architecture Overview#Runtime composition|Runtime composition]]
- [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]]
