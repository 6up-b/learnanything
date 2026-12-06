// A finished request's result in the Notes rail while a check open on the desks holds it: the server's door sends the
// source object's place and no quote or content, and the rail says it is closed (no empty quote, no error).
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { NotesRail, SOURCE_OBJECT_CLOSED_WORDS, type NotesRailProps } from "./NotesRail";
import type { SynthesizedObject } from "./useReaderRequests";

vi.mock("../../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <div>{value}</div> }));
afterEach(cleanup);

const noop = () => undefined;

function rail(object: SynthesizedObject): NotesRailProps {
  return {
    visible: true, offline: false, busy: false, pdfSurfaceActive: false, activeSpan: null, activeBlock: null,
    selection: null, selectionActions: [], editingCapture: false, setEditingCapture: noop, clearSelection: noop,
    editCaptureText: noop, resetCaptureText: noop, note: "", setNote: noop, captureHighlight: noop,
    invokePreset: noop, importExercise: noop, exerciseImport: null, setExerciseImport: noop,
    exerciseImportActive: false, authoringOpen: false, setAuthoringOpen: noop, setAuthoringSpanId: noop,
    authoringQuote: "", setAuthoringQuote: noop, authoredQuestion: "", setAuthoredQuestion: noop,
    authoredAnswer: "", setAuthoredAnswer: noop, authoredCardId: null, setAuthoredCardId: noop,
    authoredStatus: undefined, authoringBusy: false, saveOwnQuestion: noop, coach: null, setCoach: noop, runCoach: noop,
    requests: [{ id: "req_1", status: "complete", preset: "explain_simply", resultJson: JSON.stringify({ proposals: [{ kind: "source_object", source_object_id: object.objectId }] }) }],
    requestLoadError: null, refreshRequests: noop, synthesizedObjects: new Map([[object.objectId, object]]),
    openProposalIds: new Set(), proposalCount: 0, expandedRequests: new Set(["req_1"]), setExpandedRequests: noop,
    retryRequest: noop, decideProposal: noop, jumpToSpan: noop, arc: null, pauseArc: noop, setArcPolicy: noop,
    annotations: [], jumpToAnnotation: noop, reanchorAnnotation: noop, manualAnchorToSelection: noop,
    reanchorNotes: {}, editingAnnotationId: null, setEditingAnnotationId: noop, editingAnnotationText: "",
    setEditingAnnotationText: noop, saveAnnotationEdit: noop, deleteAnnotation: noop,
  } as unknown as NotesRailProps;
}

it("a held result says it is closed while you answer, and its words show once the server sends them", () => {
  const held: SynthesizedObject = { objectId: "so_1", objectType: "definition", status: "proposed", contentMd: "", exactText: "", spanId: "s1", held: true };
  const view = render(<NotesRail {...rail(held)} />);
  expect(screen.getByText(SOURCE_OBJECT_CLOSED_WORDS)).toBeTruthy();
  expect(screen.queryByText("“”")).toBeNull();
  view.rerender(<NotesRail {...rail({ ...held, held: undefined, contentMd: "The mean of a sum is the sum of the means." })} />);
  expect(screen.queryByText(SOURCE_OBJECT_CLOSED_WORDS)).toBeNull();
  expect(screen.getByText("The mean of a sum is the sum of the means.")).toBeTruthy();
});
