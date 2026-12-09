---
title: "Desktop area · TypeScript/screens/desks"
type: "desktop-area-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "apps/learnloop-tauri/src/screens/desks"
generated: true
generated_at: "2026-08-18"
tags:
  - "learnloop/docs"
  - "learnloop/moc"
  - "learnloop/desktop"
  - "learnloop/desktop/area"
---

# TypeScript/screens/desks

Parent: [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]] · Source: [apps/learnloop-tauri/src/screens/desks](../../../../../../../apps/learnloop-tauri/src/screens/desks)

## Responsibility

The Reader workbench's desks: the shell, the window lifecycle contract, the shelf, reading-view geometry and the desk outbox.

> [!note] Ownership boundary
> This map inventories code organization. End-to-end behavior remains in the linked workflow and concept notes.

## Child areas

- [[Reference/Desktop/TypeScript/screens/desks/carried/_area|TypeScript/screens/desks/carried]] — Carried questions resurfacing beside related passages: a question's section by the union read, its judged correspondents in the other open readings, and every page of the carried list.
- [[Reference/Desktop/TypeScript/screens/desks/checks/_area|TypeScript/screens/desks/checks]] — Inline cold checks on the desks: a due check's closed marker before its host passage (no cues), check now with what is visible, the server's veils laid on the page with their pills and show it anyway (check.expose at once), check.protect_more for what comes into view, the card at the host passage or centred near the top, submit and its reason in plain words, not now, and restart.
- [[Reference/Desktop/TypeScript/screens/desks/companion/_area|TypeScript/screens/desks/companion]] — The app-wide companion: its docks, summon, dissolve, hand-off and pill (geometry and state machine), its questions as polled companion.ask jobs, the panel with the desk's thread and the history, and previewed diffs.
- [[Reference/Desktop/TypeScript/screens/desks/goal/_area|TypeScript/screens/desks/goal]] — The goal lens on the desks: the goal band under the top bar, criticality marks with their why card, dimming, section callouts, a pad stack's goal line and the path view, all read from goal.band and goal.lens.
- [[Reference/Desktop/TypeScript/screens/desks/keys/_area|TypeScript/screens/desks/keys]] — The desks' key router (the scope and precedence matrix, the bare-Alt hold rule) and the one listener router for every window.
- [[Reference/Desktop/TypeScript/screens/desks/lesson/_area|TypeScript/screens/desks/lesson]] — Teacher lessons as windows and stack tabs: the lesson's paper with its modes (review, your additions), LessonView in its window frame, the additions pad, openings in flight, and the path view's Teacher lesson row, read from lesson.view and lesson.list.
- [[Reference/Desktop/TypeScript/screens/desks/menu/_area|TypeScript/screens/desks/menu]] — The context-aware right-click: one menu and one listener for passages, cues, highlights, margin notes, window headers and pad lines, its promoted rows (passage.promoted and the judged job on the poller, labelled per row), the verbs wired to their server entries, and What this knows.
- [[Reference/Desktop/TypeScript/screens/desks/model/_area|TypeScript/screens/desks/model]] — The client workspace model: desks, windows, slots and pairs, mirroring desk.apply op for op.
- [[Reference/Desktop/TypeScript/screens/desks/notebook/_area|TypeScript/screens/desks/notebook]] — A marimo notebook in a window: the frame served by the sidecar's sandboxed session, its honest states, the window lifecycle, the bridge's four messages checked by source, origin and shape, and a pad's marimo cells with their one live framed group.
- [[Reference/Desktop/TypeScript/screens/desks/overview/_area|TypeScript/screens/desks/overview]] — The desks' overview: the zoom engine (layout, camera, frame function, spring, wheel), its one frame writer, cards, curved links, gather and live miniatures.
- [[Reference/Desktop/TypeScript/screens/desks/pads/_area|TypeScript/screens/desks/pads]] — The scratchpads: pad stack windows (sticky tabs, the running pad, the live editor writing through pad.apply), provenance, gutter marks and hover cards, the pad menu, arrange and split, sketch blocks, submitting a block, passage marks for links and carried questions, and the desk drain.
- [[Reference/Desktop/TypeScript/screens/desks/pen/_area|TypeScript/screens/desks/pen]] — Pen and ink on sources: pen input (pressure, tilt, the barrel eraser, palm rejection), the recognizer (underline, bracket, margin note, lasso, strike), the ink layer inside a source window's scroller, the annotations each mark becomes, ink saved in the one write sequence, the margin note's transcription, and ink pads (lined or dotted paper, ink lines and their readings through the central poller, the learner's corrections).
- [[Reference/Desktop/TypeScript/screens/desks/problem/_area|TypeScript/screens/desks/problem]] — RW2 problems on the desks: one problem pad per workbench session (its id derived from the session's), found from any view of the desks, with the workbench's steps, help ladder, checks and submit.
- [[Reference/Desktop/TypeScript/screens/desks/search/_area|TypeScript/screens/desks/search]] — Search in context: the groups of search.everything with the client's open-on-this-desk group, the meaning job, insert mode and the panel.
- [[Reference/Desktop/TypeScript/screens/desks/sideBySide/_area|TypeScript/screens/desks/sideBySide]] — Side by side on the desks as paired windows: the pair a book opens in, which window leads, follow along between the two, and the way back.
- [[Reference/Desktop/TypeScript/screens/desks/source/_area|TypeScript/screens/desks/source]] — The scoped source: everything a source window mounts (the book's open and identity, selection and capture, inquiry, the PDF, text and video bodies, cues, figures, notes, the lens, pen and windowing seams) and its contracts; the standalone Reader screen mounts the same source with its own branches.
- [[Reference/Desktop/TypeScript/screens/desks/video/_area|TypeScript/screens/desks/video]] — Video windows on the desks: follow-along (a book's chip, its followed passage and the scroll, from reader.follow_along), the suggested chapters under a player (a polled judged job; accept and not this), the accepted chapters' ticks and minimap ranges, and the players' clocks for the timestamp key.
- [[Reference/Desktop/TypeScript/screens/desks/windows/_area|TypeScript/screens/desks/windows]] — Desk windows: the Reader's source pane as a scoped source or video window, thread windows, and the panel windows hosting v1 Reader surfaces.

## Direct modules

| Module | Status | Purpose | Imports | Imported by |
|---|---|---|---:|---:|
| [[Reference/Desktop/TypeScript/screens/desks/DeskShell|DeskShell.tsx]] | `ACTIVE` | Implements the `DeskShell` routed desktop screen and coordinates its learner-facing workflow state. | 84 | 4 |
| [[Reference/Desktop/TypeScript/screens/desks/Shelf|Shelf.tsx]] | `ACTIVE` | Implements the `Shelf` routed desktop screen and coordinates its learner-facing workflow state. | 1 | 1 |
| [[Reference/Desktop/TypeScript/screens/desks/StackedSpines|StackedSpines.tsx]] | `ACTIVE` | Implements the `StackedSpines` routed desktop screen and coordinates its learner-facing workflow state. | 0 | 2 |
| [[Reference/Desktop/TypeScript/screens/desks/deskEventBus|deskEventBus.ts]] | `ACTIVE` | Provides `ElasticHighlightPayload`, `ElasticClearPayload`, `FlowSymbolLookupPayload`, `FlowPinChangePayload` and related exports within the desktop's TypeScript/screens/desks ownership area. | 0 | 4 |
| [[Reference/Desktop/TypeScript/screens/desks/fitMath|fitMath.tsx]] | `ACTIVE` | Implements the `fitMath` routed desktop screen and coordinates its learner-facing workflow state. | 0 | 10 |
| [[Reference/Desktop/TypeScript/screens/desks/geometry|geometry.ts]] | `ACTIVE` | Provides `DESK_SIZES`, `Rect`, `Stage`, `slotWidth` and related exports within the desktop's TypeScript/screens/desks ownership area. | 0 | 8 |
| [[Reference/Desktop/TypeScript/screens/desks/lifecycle|lifecycle.tsx]] | `ACTIVE` | Implements the `lifecycle` routed desktop screen and coordinates its learner-facing workflow state. | 0 | 47 |
| [[Reference/Desktop/TypeScript/screens/desks/outbox|outbox.ts]] | `ACTIVE` | Provides `InkSaveBody`, `InkEraseBody`, `Batch`, `BatchBody` and related exports within the desktop's TypeScript/screens/desks ownership area. | 1 | 3 |
| [[Reference/Desktop/TypeScript/screens/desks/selection|selection.ts]] | `ACTIVE` | Provides `WindowSelection`, `quoteOf`, `clipQuote`, `readWindowSelection` within the desktop's TypeScript/screens/desks ownership area. | 3 | 1 |
| [[Reference/Desktop/TypeScript/screens/desks/store|store.ts]] | `ACTIVE` | Provides `DeskStoreTransport`, `DeskNotice`, `CellDraft`, `FLUSH_IDLE_MS` and related exports within the desktop's TypeScript/screens/desks ownership area. | 5 | 4 |
| [[Reference/Desktop/TypeScript/screens/desks/useWb3Desk|useWb3Desk.ts]] | `ACTIVE` | Provides `Wb3DeskApi`, `ActiveSourceSnapshot`, `UseWb3DeskOptions`, `useWb3Desk` within the desktop's TypeScript/screens/desks ownership area. | 18 | 1 |
| [[Reference/Desktop/TypeScript/screens/desks/whispers|whispers.ts]] | `ACTIVE` | Provides `WhisperId`, `MechanicWhisper`, `WhisperStorage`, `WhisperTelemetryEvent` and related exports within the desktop's TypeScript/screens/desks ownership area. | 0 | 1 |

## Modification guidance

Follow a module note's inbound consumers and dependencies before moving ownership. Update architecture/workflow authority only when behavior—not merely file layout—changes.

## Related notes

- [[Architecture/Adapter Architecture#Request flow|Adapter request flow]]
- [[Architecture/Architecture Overview#Runtime composition|Runtime composition]]
- [[Reference/Desktop/Desktop Module Catalog|Desktop Module Catalog]]
