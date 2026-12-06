---
title: "Desktop area · TypeScript/components"
type: "desktop-area-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "apps/learnloop-tauri/src/components"
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/moc"
  - "learnloop/desktop"
  - "learnloop/desktop/area"
---

# TypeScript/components

Parent: [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]] · Source: [apps/learnloop-tauri/src/components](../../../../../../apps/learnloop-tauri/src/components)

## Responsibility

Reusable learner-facing controls and composite interaction surfaces.

> [!note] Ownership boundary
> This map inventories code organization. End-to-end behavior remains in the linked workflow and concept notes.

## Child areas

- [[Reference/Desktop/TypeScript/components/goldenpath/_area|TypeScript/components/goldenpath]] — Shared Reader controls (the two buttons, the disposition picker, the affect tap), first built for the retired Golden Path.
- [[Reference/Desktop/TypeScript/components/graphedit/_area|TypeScript/components/graphedit]] — Study-map editing widgets, pending edits, and geometry previews.
- [[Reference/Desktop/TypeScript/components/pdfSelection/_area|TypeScript/components/pdfSelection]] — The PDF text-layer selection model: tokens, geometry, highlights, and the selection layer over a rendered page.
- [[Reference/Desktop/TypeScript/components/recipeedit/_area|TypeScript/components/recipeedit]] — Recipe-tree editing for structured learning plans.

## Direct modules

| Module | Status | Purpose | Imports | Imported by |
|---|---|---|---:|---:|
| [[Reference/Desktop/TypeScript/components/AddSource|AddSource.tsx]] | `ACTIVE` | Provides the reusable `AddSource` interaction surface used by one or more desktop workflows. | 7 | 3 |
| [[Reference/Desktop/TypeScript/components/AddToCollection|AddToCollection.tsx]] | `ACTIVE` | Provides the reusable `AddToCollection` interaction surface used by one or more desktop workflows. | 6 | 2 |
| [[Reference/Desktop/TypeScript/components/AdjudicationOverlay|AdjudicationOverlay.tsx]] | `ACTIVE` | Provides the reusable `AdjudicationOverlay` interaction surface used by one or more desktop workflows. | 6 | 1 |
| [[Reference/Desktop/TypeScript/components/AnimationPlayer|AnimationPlayer.tsx]] | `ACTIVE` | Provides the reusable `AnimationPlayer` interaction surface used by one or more desktop workflows. | 1 | 2 |
| [[Reference/Desktop/TypeScript/components/AsPrinted|AsPrinted.tsx]] | `ACTIVE` | Provides the reusable `AsPrinted` interaction surface used by one or more desktop workflows. | 5 | 6 |
| [[Reference/Desktop/TypeScript/components/AsciiLoadingBar|AsciiLoadingBar.tsx]] | `ACTIVE` | Provides the reusable `AsciiLoadingBar` interaction surface used by one or more desktop workflows. | 1 | 2 |
| [[Reference/Desktop/TypeScript/components/AskOverlay|AskOverlay.tsx]] | `ACTIVE` | Provides the reusable `AskOverlay` interaction surface used by one or more desktop workflows. | 17 | 9 |
| [[Reference/Desktop/TypeScript/components/BookCard|BookCard.tsx]] | `ACTIVE` | Provides the reusable `BookCard` interaction surface used by one or more desktop workflows. | 4 | 2 |
| [[Reference/Desktop/TypeScript/components/BookShelf|BookShelf.tsx]] | `ACTIVE` | Provides the reusable `BookShelf` interaction surface used by one or more desktop workflows. | 4 | 1 |
| [[Reference/Desktop/TypeScript/components/CapturePhoto|CapturePhoto.tsx]] | `ACTIVE` | Provides the reusable `CapturePhoto` interaction surface used by one or more desktop workflows. | 4 | 2 |
| [[Reference/Desktop/TypeScript/components/CardControls|CardControls.tsx]] | `ACTIVE` | Provides the reusable `CardControls` interaction surface used by one or more desktop workflows. | 4 | 5 |
| [[Reference/Desktop/TypeScript/components/CausalAttribution|CausalAttribution.tsx]] | `ACTIVE` | Provides the reusable `CausalAttribution` interaction surface used by one or more desktop workflows. | 6 | 4 |
| [[Reference/Desktop/TypeScript/components/ChatGPTPlanSettings|ChatGPTPlanSettings.tsx]] | `ACTIVE` | Provides the reusable `ChatGPTPlanSettings` interaction surface used by one or more desktop workflows. | 5 | 1 |
| [[Reference/Desktop/TypeScript/components/ClaimCheckFeedback|ClaimCheckFeedback.tsx]] | `ACTIVE` | Provides the reusable `ClaimCheckFeedback` interaction surface used by one or more desktop workflows. | 2 | 1 |
| [[Reference/Desktop/TypeScript/components/ClaimSurface|ClaimSurface.tsx]] | `ACTIVE` | Provides the reusable `ClaimSurface` interaction surface used by one or more desktop workflows. | 3 | 4 |
| [[Reference/Desktop/TypeScript/components/CommandOverlayFrame|CommandOverlayFrame.tsx]] | `ACTIVE` | Provides the reusable `CommandOverlayFrame` interaction surface used by one or more desktop workflows. | 2 | 6 |
| [[Reference/Desktop/TypeScript/components/CommandPalette|CommandPalette.tsx]] | `ACTIVE` | Provides the reusable `CommandPalette` interaction surface used by one or more desktop workflows. | 4 | 1 |
| [[Reference/Desktop/TypeScript/components/ConceptAnimationSection|ConceptAnimationSection.tsx]] | `ACTIVE` | Provides the reusable `ConceptAnimationSection` interaction surface used by one or more desktop workflows. | 5 | 1 |
| [[Reference/Desktop/TypeScript/components/ConnectAI|ConnectAI.tsx]] | `ACTIVE` | Provides the reusable `ConnectAI` interaction surface used by one or more desktop workflows. | 5 | 1 |
| [[Reference/Desktop/TypeScript/components/DiagnosisCard|DiagnosisCard.tsx]] | `ACTIVE` | Provides the reusable `DiagnosisCard` interaction surface used by one or more desktop workflows. | 6 | 3 |
| [[Reference/Desktop/TypeScript/components/DialogueProbe|DialogueProbe.tsx]] | `ACTIVE` | Provides the reusable `DialogueProbe` interaction surface used by one or more desktop workflows. | 10 | 1 |
| [[Reference/Desktop/TypeScript/components/DockedAsk|DockedAsk.tsx]] | `ACTIVE` | Provides the reusable `DockedAsk` interaction surface used by one or more desktop workflows. | 1 | 2 |
| [[Reference/Desktop/TypeScript/components/FacetIdentityPanel|FacetIdentityPanel.tsx]] | `ACTIVE` | Provides the reusable `FacetIdentityPanel` interaction surface used by one or more desktop workflows. | 3 | 1 |
| [[Reference/Desktop/TypeScript/components/FacetInspector|FacetInspector.tsx]] | `ACTIVE` | Provides the reusable `FacetInspector` interaction surface used by one or more desktop workflows. | 7 | 1 |
| [[Reference/Desktop/TypeScript/components/GoalBanner|GoalBanner.tsx]] | `ACTIVE` | Provides the reusable `GoalBanner` interaction surface used by one or more desktop workflows. | 9 | 3 |
| [[Reference/Desktop/TypeScript/components/GoalCard|GoalCard.tsx]] | `ACTIVE` | Provides the reusable `GoalCard` interaction surface used by one or more desktop workflows. | 5 | 1 |
| [[Reference/Desktop/TypeScript/components/GoalReviewCard|GoalReviewCard.tsx]] | `ACTIVE` | Provides the reusable `GoalReviewCard` interaction surface used by one or more desktop workflows. | 3 | 1 |
| [[Reference/Desktop/TypeScript/components/GoalTrajectoryChart|GoalTrajectoryChart.tsx]] | `ACTIVE` | Provides the reusable `GoalTrajectoryChart` interaction surface used by one or more desktop workflows. | 2 | 1 |
| [[Reference/Desktop/TypeScript/components/GoalWizard|GoalWizard.tsx]] | `ACTIVE` | Provides the reusable `GoalWizard` interaction surface used by one or more desktop workflows. | 4 | 3 |
| [[Reference/Desktop/TypeScript/components/HeldNotice|HeldNotice.tsx]] | `ACTIVE` | Provides the reusable `HeldNotice` interaction surface used by one or more desktop workflows. | 2 | 2 |
| [[Reference/Desktop/TypeScript/components/InboxStrip|InboxStrip.tsx]] | `ACTIVE` | Provides the reusable `InboxStrip` interaction surface used by one or more desktop workflows. | 8 | 2 |
| [[Reference/Desktop/TypeScript/components/IngestActivity|IngestActivity.tsx]] | `ACTIVE` | Provides the reusable `IngestActivity` interaction surface used by one or more desktop workflows. | 7 | 1 |
| [[Reference/Desktop/TypeScript/components/InspectorOverlay|InspectorOverlay.tsx]] | `ACTIVE` | Provides the reusable `InspectorOverlay` interaction surface used by one or more desktop workflows. | 17 | 1 |
| [[Reference/Desktop/TypeScript/components/IntentCheckFeedback|IntentCheckFeedback.tsx]] | `ACTIVE` | Provides the reusable `IntentCheckFeedback` interaction surface used by one or more desktop workflows. | 2 | 1 |
| [[Reference/Desktop/TypeScript/components/IntentControl|IntentControl.tsx]] | `ACTIVE` | Provides the reusable `IntentControl` interaction surface used by one or more desktop workflows. | 4 | 2 |
| [[Reference/Desktop/TypeScript/components/ItemPresentation|ItemPresentation.tsx]] | `ACTIVE` | Provides the reusable `ItemPresentation` interaction surface used by one or more desktop workflows. | 4 | 7 |
| [[Reference/Desktop/TypeScript/components/KeyboardHelp|KeyboardHelp.tsx]] | `ACTIVE` | Provides the reusable `KeyboardHelp` interaction surface used by one or more desktop workflows. | 2 | 1 |
| [[Reference/Desktop/TypeScript/components/KnowledgeModel|KnowledgeModel.tsx]] | `ACTIVE` | Provides the reusable `KnowledgeModel` interaction surface used by one or more desktop workflows. | 4 | 5 |
| [[Reference/Desktop/TypeScript/components/NativeMediaSettings|NativeMediaSettings.tsx]] | `ACTIVE` | Provides the reusable `NativeMediaSettings` interaction surface used by one or more desktop workflows. | 4 | 2 |
| [[Reference/Desktop/TypeScript/components/NewSubjectControl|NewSubjectControl.tsx]] | `ACTIVE` | Provides the reusable `NewSubjectControl` interaction surface used by one or more desktop workflows. | 3 | 2 |
| [[Reference/Desktop/TypeScript/components/NewVaultWizard|NewVaultWizard.tsx]] | `ACTIVE` | Provides the reusable `NewVaultWizard` interaction surface used by one or more desktop workflows. | 11 | 1 |
| [[Reference/Desktop/TypeScript/components/NoticeHost|NoticeHost.tsx]] | `ACTIVE` | Provides the reusable `NoticeHost` interaction surface used by one or more desktop workflows. | 1 | 1 |
| [[Reference/Desktop/TypeScript/components/OpenInSource|OpenInSource.tsx]] | `ACTIVE` | Provides the reusable `OpenInSource` interaction surface used by one or more desktop workflows. | 4 | 9 |
| [[Reference/Desktop/TypeScript/components/OutlineAndPlan|OutlineAndPlan.tsx]] | `ACTIVE` | Provides the reusable `OutlineAndPlan` interaction surface used by one or more desktop workflows. | 6 | 1 |
| [[Reference/Desktop/TypeScript/components/PageRangeSelector|PageRangeSelector.tsx]] | `ACTIVE` | Provides the reusable `PageRangeSelector` interaction surface used by one or more desktop workflows. | 1 | 3 |
| [[Reference/Desktop/TypeScript/components/PdfReaderPane|PdfReaderPane.tsx]] | `ACTIVE` | Provides the reusable `PdfReaderPane` interaction surface used by one or more desktop workflows. | 13 | 6 |
| [[Reference/Desktop/TypeScript/components/PlacementControls|PlacementControls.tsx]] | `ACTIVE` | Provides the reusable `PlacementControls` interaction surface used by one or more desktop workflows. | 3 | 4 |
| [[Reference/Desktop/TypeScript/components/PlainParts|PlainParts.tsx]] | `ACTIVE` | Provides the reusable `PlainParts` interaction surface used by one or more desktop workflows. | 1 | 24 |
| [[Reference/Desktop/TypeScript/components/PlanFallbackOffer|PlanFallbackOffer.tsx]] | `ACTIVE` | Provides the reusable `PlanFallbackOffer` interaction surface used by one or more desktop workflows. | 4 | 1 |
| [[Reference/Desktop/TypeScript/components/PlanReadingBanner|PlanReadingBanner.tsx]] | `ACTIVE` | Provides the reusable `PlanReadingBanner` interaction surface used by one or more desktop workflows. | 4 | 1 |
| [[Reference/Desktop/TypeScript/components/ProbeBlockResult|ProbeBlockResult.tsx]] | `ACTIVE` | Provides the reusable `ProbeBlockResult` interaction surface used by one or more desktop workflows. | 8 | 2 |
| [[Reference/Desktop/TypeScript/components/ProgressWords|ProgressWords.tsx]] | `ACTIVE` | Provides the reusable `ProgressWords` interaction surface used by one or more desktop workflows. | 5 | 1 |
| [[Reference/Desktop/TypeScript/components/ProvenancePanel|ProvenancePanel.tsx]] | `ACTIVE` | Provides the reusable `ProvenancePanel` interaction surface used by one or more desktop workflows. | 3 | 2 |
| [[Reference/Desktop/TypeScript/components/QuestionQueue|QuestionQueue.tsx]] | `ACTIVE` | Provides the reusable `QuestionQueue` interaction surface used by one or more desktop workflows. | 7 | 2 |
| [[Reference/Desktop/TypeScript/components/QuickAddDialog|QuickAddDialog.tsx]] | `ACTIVE` | Provides the reusable `QuickAddDialog` interaction surface used by one or more desktop workflows. | 11 | 3 |
| [[Reference/Desktop/TypeScript/components/ReadinessLine|ReadinessLine.tsx]] | `ACTIVE` | Provides the reusable `ReadinessLine` interaction surface used by one or more desktop workflows. | 3 | 1 |
| [[Reference/Desktop/TypeScript/components/RectUnionOverlay|RectUnionOverlay.tsx]] | `ACTIVE` | Provides the reusable `RectUnionOverlay` interaction surface used by one or more desktop workflows. | 0 | 1 |
| [[Reference/Desktop/TypeScript/components/RepairAffordances|RepairAffordances.tsx]] | `ACTIVE` | Provides the reusable `RepairAffordances` interaction surface used by one or more desktop workflows. | 3 | 2 |
| [[Reference/Desktop/TypeScript/components/RepairTrace|RepairTrace.tsx]] | `ACTIVE` | Provides the reusable `RepairTrace` interaction surface used by one or more desktop workflows. | 3 | 3 |
| [[Reference/Desktop/TypeScript/components/RewordConfirms|RewordConfirms.tsx]] | `ACTIVE` | Provides the reusable `RewordConfirms` interaction surface used by one or more desktop workflows. | 3 | 3 |
| [[Reference/Desktop/TypeScript/components/SessionElsewherePrompt|SessionElsewherePrompt.tsx]] | `ACTIVE` | Provides the reusable `SessionElsewherePrompt` interaction surface used by one or more desktop workflows. | 2 | 1 |
| [[Reference/Desktop/TypeScript/components/SessionFinishHud|SessionFinishHud.tsx]] | `ACTIVE` | Provides the reusable `SessionFinishHud` interaction surface used by one or more desktop workflows. | 8 | 1 |
| [[Reference/Desktop/TypeScript/components/SessionMovedBanner|SessionMovedBanner.tsx]] | `ACTIVE` | Provides the reusable `SessionMovedBanner` interaction surface used by one or more desktop workflows. | 2 | 1 |
| [[Reference/Desktop/TypeScript/components/ShellNav|ShellNav.tsx]] | `ACTIVE` | Provides the reusable `ShellNav` interaction surface used by one or more desktop workflows. | 3 | 1 |
| [[Reference/Desktop/TypeScript/components/SourceLibrarySidebar|SourceLibrarySidebar.tsx]] | `ACTIVE` | Provides the reusable `SourceLibrarySidebar` interaction surface used by one or more desktop workflows. | 9 | 1 |
| [[Reference/Desktop/TypeScript/components/SourceOffers|SourceOffers.tsx]] | `ACTIVE` | Provides the reusable `SourceOffers` interaction surface used by one or more desktop workflows. | 3 | 1 |
| [[Reference/Desktop/TypeScript/components/StudyMapBriefWizard|StudyMapBriefWizard.tsx]] | `ACTIVE` | Provides the reusable `StudyMapBriefWizard` interaction surface used by one or more desktop workflows. | 3 | 4 |
| [[Reference/Desktop/TypeScript/components/TrackRecordView|TrackRecordView.tsx]] | `ACTIVE` | Provides the reusable `TrackRecordView` interaction surface used by one or more desktop workflows. | 3 | 1 |
| [[Reference/Desktop/TypeScript/components/Waiting|Waiting.tsx]] | `ACTIVE` | Provides the reusable `Waiting` interaction surface used by one or more desktop workflows. | 1 | 11 |
| [[Reference/Desktop/TypeScript/components/WriteCardDialog|WriteCardDialog.tsx]] | `ACTIVE` | Provides the reusable `WriteCardDialog` interaction surface used by one or more desktop workflows. | 5 | 2 |
| [[Reference/Desktop/TypeScript/components/askFigures|askFigures.tsx]] | `ACTIVE` | Provides the reusable `askFigures` interaction surface used by one or more desktop workflows. | 9 | 3 |
| [[Reference/Desktop/TypeScript/components/askPanel|askPanel.tsx]] | `ACTIVE` | Provides the reusable `askPanel` interaction surface used by one or more desktop workflows. | 5 | 3 |
| [[Reference/Desktop/TypeScript/components/askSuggestions|askSuggestions.ts]] | `ACTIVE` | Provides shared `askSuggestions` state or utility behavior for desktop components. | 1 | 1 |
| [[Reference/Desktop/TypeScript/components/frameFocus|frameFocus.ts]] | `ACTIVE` | Provides shared `frameFocus` state or utility behavior for desktop components. | 0 | 2 |
| [[Reference/Desktop/TypeScript/components/highlight|highlight.tsx]] | `ACTIVE` | Provides the reusable `highlight` interaction surface used by one or more desktop workflows. | 1 | 1 |
| [[Reference/Desktop/TypeScript/components/pdfDocumentCache|pdfDocumentCache.ts]] | `ACTIVE` | Provides shared `pdfDocumentCache` state or utility behavior for desktop components. | 0 | 2 |
| [[Reference/Desktop/TypeScript/components/pdfPages|pdfPages.ts]] | `ACTIVE` | Provides shared `pdfPages` state or utility behavior for desktop components. | 0 | 1 |
| [[Reference/Desktop/TypeScript/components/quickAddConsent|quickAddConsent.ts]] | `ACTIVE` | Provides shared `quickAddConsent` state or utility behavior for desktop components. | 1 | 1 |
| [[Reference/Desktop/TypeScript/components/scrollWithin|scrollWithin.ts]] | `ACTIVE` | Provides shared `scrollWithin` state or utility behavior for desktop components. | 0 | 8 |
| [[Reference/Desktop/TypeScript/components/sourceTail|sourceTail.ts]] | `ACTIVE` | Provides shared `sourceTail` state or utility behavior for desktop components. | 0 | 3 |
| [[Reference/Desktop/TypeScript/components/term|term.tsx]] | `ACTIVE` | Provides the reusable `term` interaction surface used by one or more desktop workflows. | 0 | 184 |
| [[Reference/Desktop/TypeScript/components/ui|ui.tsx]] | `ACTIVE` | Provides the reusable `ui` interaction surface used by one or more desktop workflows. | 3 | 23 |
| [[Reference/Desktop/TypeScript/components/useSourceFileDrop|useSourceFileDrop.ts]] | `ACTIVE` | Provides shared `useSourceFileDrop` state or utility behavior for desktop components. | 1 | 5 |

## Modification guidance

Follow a module note's inbound consumers and dependencies before moving ownership. Update architecture/workflow authority only when behavior—not merely file layout—changes.

## Related notes

- [[Architecture/Adapter Architecture#Request flow|Adapter request flow]]
- [[Architecture/Architecture Overview#Runtime composition|Runtime composition]]
- [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]]
