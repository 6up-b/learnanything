// UX Phase 2 (docs/specs/ux_learnloop_v1.md §5, §7.7, §7.9, §10 2.1–2.5): the
// App shell itself, with every screen a stub (the demoted screens mount
// unchanged; only their entry points move). The classic nav's snapshot was
// recorded on the base shell (c80c54cbb) before any Phase 2 change.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const stubs = vi.hoisted(() => ({
  config: {} as Record<string, unknown>,
  mapError: null as { code: string; message: string; retryable: boolean } | null,
  mapRetry: null as (() => void) | null
}));

vi.mock("@tauri-apps/api/event", () => ({ listen: vi.fn(async () => () => undefined) }));
vi.mock("@tauri-apps/plugin-dialog", () => ({ open: vi.fn(async () => null) }));
vi.mock("../components/useSourceFileDrop", () => ({ useSourceFileDrop: () => false, pickSourceFiles: async () => [] }));

vi.mock("../api/client", () => {
  const card = { sourceId: "src_axler", title: "Linear Algebra Done Right" };
  const api = new Proxy(
    {
      // No inline check is open on the desks (the app reads it before showing any place).
      checkOpenInline: vi.fn(async () => ({ administration: null })),
      loadVault: vi.fn(async () => ({
        vault: { root: "/vault", subjects: [], subjectTitles: [], counts: { learningObjects: 1, practiceItems: 1 }, algorithmVersion: "mvp-0.29" },
        health: { ai: { ready: false, settingsReady: false, manualGrading: false, activeProvider: null }, codex: { ready: false } },
        config: stubs.config,
        activeSession: null,
        streak: null
      })),
      getSourceLibrary: vi.fn(async () => ({ sources: [card], pending: [] })),
      // UX-5: a past exam added through + Add is kept in the Library, with a notice.
      addSource: vi.fn(async () => {
        const exam = { source: "https://example.org/quiz1.pdf", canonical: null, kind: "pdf", kindNoun: "PDF", status: "added",
                       sourceId: "src_exam", revisionId: "rev_exam", title: "Exam 1", batchId: null, preparing: true, message: null };
        return { items: [exam], opened: exam };
      })
    } as Record<string, unknown>,
    { get: (target, name: string) => (name in target ? target[name] : () => new Promise(() => undefined)) }
  );
  return { api };
});

function stub(name: string) {
  return () => <div data-testid={name}>{name}</div>;
}

// The desks' stand-in: a book window kept from before (deskStub.restored) is reported as the book being read once
// they are shown, and deskStub.error as their error.
vi.mock("../screens/desks/DeskShell", async () => ({ DeskShell: (await import("../fixtures/deskShellStub")).DeskShellStub }));
vi.mock("../screens/LibraryPlace", () => ({ LibraryPlace: stub("library-stub") }));
vi.mock("../screens/StartScreen", () => ({ StartScreen: stub("start-stub") }));
vi.mock("../screens/TodayScreen", () => ({ TodayScreen: stub("today-stub") }));
// UX Phase 3: the simple shell's Today (Start and Today merged).
vi.mock("../screens/today/TodayPlace", () => ({ TodayPlace: stub("today-place-stub") }));
vi.mock("../screens/GraphScreen", () => ({ GraphScreen: stub("graph-stub") }));
vi.mock("../screens/KnowledgeMapScreen", async () => {
  const React = await import("react");
  return {
    KnowledgeMapView: ({ onError }: { onError: (message: string, report?: { error?: unknown; retry?: (() => unknown) | null; source?: string }) => void }) => {
      React.useEffect(() => {
        if (stubs.mapError) onError(stubs.mapError.message, { error: stubs.mapError, retry: stubs.mapRetry, source: "query:stub-map" });
      }, [onError]);
      return <div data-testid="knowledge-stub">knowledge</div>;
    }
  };
});
vi.mock("../screens/IngestScreen", () => ({ IngestScreen: stub("ingest-stub") }));
vi.mock("../screens/ProposalsScreen", () => ({ ProposalsScreen: stub("proposals-stub") }));
vi.mock("../screens/RegistryReviewScreen", () => ({ RegistryReviewScreen: stub("registry-stub") }));
vi.mock("../screens/MaintenanceScreen", () => ({ MaintenanceScreen: stub("maintain-stub") }));
vi.mock("../screens/LibraryScreen", () => ({ LibraryScreen: stub("files-stub") }));
vi.mock("../screens/SettingsScreen", () => ({ SettingsOverlay: stub("settings-stub") }));
vi.mock("../screens/ReviewScreen", () => ({
  ReviewScreen: ({ onClose }: { onClose: () => void }) => (
    <button type="button" data-testid="review-stub" onClick={onClose}>
      close review
    </button>
  )
}));
vi.mock("../screens/reader/WrapUpOffer", () => ({ WrapUpOffer: () => null }));
vi.mock("../components/GoalWizard", () => ({ GoalWizard: stub("goal-wizard-stub") }));

import { deskStub, resetDeskStub } from "../fixtures/deskShellStub";
import { App } from "./App";

const AXLER = { sourceId: "src_axler", title: "Linear Algebra Done Right" };

let store: Map<string, string>;

beforeEach(() => {
  stubs.config = {};
  resetDeskStub();
  stubs.mapError = null;
  stubs.mapRetry = null;
  store = new Map<string, string>();
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => {
      store.set(key, value);
    },
    removeItem: (key: string) => {
      store.delete(key);
    },
    clear: () => store.clear()
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function launch() {
  render(<App />);
  // Classic opens on Start; the simple shell on Today (UX Phase 3).
  await screen.findByTestId(/^(start|today-place)-stub$/);
}

async function press(init: KeyboardEventInit) {
  await act(async () => {
    window.dispatchEvent(new KeyboardEvent("keydown", { bubbles: true, cancelable: true, ...init }));
  });
}

describe("classic (ui.shell = 'classic')", () => {
  beforeEach(() => {
    stubs.config = { ui: { shell: "classic" } };
  });

  it("keeps the base shell's nav byte for byte", async () => {
    await launch();
    expect(document.querySelector("nav.top-nav")?.outerHTML).toMatchSnapshot();
  });

  it("keeps the base keys: Alt+3 Graph, Alt+4 Ingest, no Ctrl+K", async () => {
    await launch();
    await press({ key: "3", altKey: true });
    expect(await screen.findByTestId("graph-stub")).toBeTruthy();
    await press({ key: "4", altKey: true });
    expect(await screen.findByTestId("ingest-stub")).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Under the hood" })).toBeNull();
    await press({ key: "k", ctrlKey: true });
    expect(screen.queryByText(/learnloop/, { selector: ".cli-title" })).toBeNull();
    await press({ key: "p", ctrlKey: true });
    expect(screen.getByText(/learnloop/, { selector: ".cli-title" })).toBeTruthy();
  });
});

describe("simple (the default)", () => {
  it("opens on Today with the four places", async () => {
    await launch();
    const nav = screen.getByRole("navigation", { name: "Places" });
    expect(within(nav).getByRole("button", { name: "Today" }).getAttribute("aria-current")).toBe("page");
    expect(within(nav).queryByText(/Ingest|Proposals|Registry|Maintain/)).toBeNull();
  });

  it("goes to the places on Alt+1…4", async () => {
    await launch();
    await press({ key: "4", altKey: true });
    expect(await screen.findByTestId("graph-stub")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Progress" }).getAttribute("aria-current")).toBe("page");
    await press({ key: "2", altKey: true });
    expect(await screen.findByTestId("library-stub")).toBeTruthy();
    await press({ key: "3", altKey: true });
    expect(await screen.findByTestId("reader-stub")).toBeTruthy();
    await press({ key: "1", altKey: true });
    expect(await screen.findByTestId("today-place-stub")).toBeTruthy();
  });

  it("goes to the Lessons tab on Alt+5 and from the nav, and marks it current", async () => {
    await launch();
    await press({ key: "5", altKey: true });
    expect(await screen.findByTestId("lessons-page")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Lessons" }).getAttribute("aria-current")).toBe("page");
    await press({ key: "1", altKey: true });
    await screen.findByTestId("today-place-stub");
    fireEvent.click(within(screen.getByRole("navigation", { name: "Places" })).getByRole("button", { name: "Lessons" }));
    expect(await screen.findByTestId("lessons-page")).toBeTruthy();
  });

  it("opens Under the hood from ⋯, on the last tool used, with the demoted screens unchanged", async () => {
    await launch();
    // Alt+0 was Maintain: it opens System health under the hood.
    await press({ key: "0", altKey: true });
    expect(await screen.findByTestId("maintain-stub")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("System health");
    expect(screen.getByText("was Maintain")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Imports & builds" }));
    expect(await screen.findByTestId("ingest-stub")).toBeTruthy();
    await press({ key: "1", altKey: true });
    await screen.findByTestId("today-place-stub");
    fireEvent.click(screen.getByRole("button", { name: "⋯" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Under the hood" }));
    expect(await screen.findByTestId("ingest-stub")).toBeTruthy();
    // Alt+6 was Registry.
    await press({ key: "6", altKey: true });
    expect(await screen.findByTestId("registry-stub")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Files" }));
    expect(await screen.findByTestId("files-stub")).toBeTruthy();
  });

  it("opens the mistake history when it is picked, not when Under the hood is reopened on it", async () => {
    await launch();
    await press({ key: "0", altKey: true });
    await screen.findByTestId("maintain-stub");
    fireEvent.click(screen.getByRole("button", { name: "Changes to LearnLoop's picture of you" }));
    fireEvent.click(await screen.findByTestId("review-stub"));
    expect(screen.queryByTestId("review-stub")).toBeNull();
    await press({ key: "1", altKey: true });
    await screen.findByTestId("today-place-stub");
    fireEvent.click(screen.getByRole("button", { name: "⋯" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Under the hood" }));
    expect(await screen.findByRole("button", { name: "open the changes" })).toBeTruthy();
    expect(screen.queryByTestId("review-stub")).toBeNull();
  });

  it("remembers the last place across a restart", async () => {
    await launch();
    await press({ key: "4", altKey: true });
    await screen.findByTestId("graph-stub");
    cleanup();
    render(<App />);
    expect(await screen.findByTestId("graph-stub")).toBeTruthy();
  });

  it("reopens the book that was open in the Reader", async () => {
    deskStub.restored = AXLER;
    await launch();
    await press({ key: "3", altKey: true });
    await screen.findByTestId("reader-stub");
    expect(store.get("learnloop.place")).toBe("reader");
    cleanup();
    deskStub.restored = null;
    render(<App />);
    const reader = await screen.findByTestId("reader-stub");
    // The app asks the desks for the remembered book.
    await waitFor(() => expect(reader.getAttribute("data-source")).toBe(AXLER.sourceId));
    expect(Array.from(store.keys()).some((key) => key.startsWith("learnloop.reader.book"))).toBe(true);
  });

  it("opens the palette on Ctrl+K and Ctrl+, opens settings", async () => {
    await launch();
    await press({ key: "k", ctrlKey: true });
    expect(screen.getByRole("listbox", { name: "Commands" })).toBeTruthy();
    fireEvent.keyDown(screen.getByRole("textbox"), { key: "Escape" });
    await press({ key: ",", ctrlKey: true });
    expect(await screen.findByTestId("settings-stub")).toBeTruthy();
  });

  it("holds a notice while a book is open in the Reader and delivers it at the destination", async () => {
    deskStub.restored = AXLER;
    await launch();
    // A notice raised on the way to the Library (a past exam kept there, UX-5) …
    fireEvent.click(screen.getByRole("button", { name: "+ Add" }));
    fireEvent.click(screen.getByRole("button", { name: /More options/ }));
    fireEvent.click(screen.getByRole("checkbox", { name: /past exam or problem set/ }));
    fireEvent.change(screen.getByLabelText("Paste a link"), { target: { value: "https://example.org/quiz1.pdf" } });
    await act(async () => {
      fireEvent.keyDown(screen.getByLabelText("Paste a link"), { key: "Enter" });
    });
    await screen.findByTestId("library-stub");
    expect(screen.getByText(/is in your Library as a past exam/)).toBeTruthy();
    // … waits while a book is open in the Reader …
    await press({ key: "3", altKey: true });
    await screen.findByTestId("reader-stub");
    expect(screen.queryByText(/is in your Library as a past exam/)).toBeNull();
    // … and is back, whole, at the next destination.
    await press({ key: "2", altKey: true });
    await screen.findByTestId("library-stub");
    expect(screen.getByText(/is in your Library as a past exam/)).toBeTruthy();
  });

  // UX journey audit UX-6 (retainer-1 #49-61): "Nothing here to ask about"
  // was held in the Reader and came back on Today after the learner had asked
  // there. It is about the place it was said: it goes once the learner moves.
  it("UX-6: 'Nothing here to ask about' is said where it was asked, as a notice, and is gone once the learner moves on", async () => {
    deskStub.restored = AXLER;
    await launch();
    await press({ key: "2", altKey: true });
    await screen.findByTestId("library-stub");
    await press({ key: "k", ctrlKey: true });
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "ask the tutor" } });
    await act(async () => {
      fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
    });
    expect(screen.getByText(/Nothing here to ask about/)).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
    await press({ key: "3", altKey: true });
    await screen.findByTestId("reader-stub");
    await press({ key: "1", altKey: true });
    await screen.findByTestId("today-place-stub");
    expect(screen.queryByText(/Nothing here to ask about/)).toBeNull();
    await press({ key: "2", altKey: true });
    await screen.findByTestId("library-stub");
    expect(screen.queryByText(/Nothing here to ask about/)).toBeNull();
  });

  // UX audit part 4, UX-144: walkers typed "goal" and "exam" into the palette and met "No command matches".
  it("UX-144: the palette's Set a goal opens the goal wizard", async () => {
    await launch();
    await press({ key: "k", ctrlKey: true });
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "exam" } });
    expect(screen.getByRole("option", { name: /Set a goal/ })).toBeTruthy();
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "goal" } });
    await act(async () => {
      fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
    });
    expect(await screen.findByTestId("goal-wizard-stub")).toBeTruthy();
  });

  // Codex review F5: in the Reader the command closed the palette and did
  // nothing visible; it now opens the Reader's own Ask, with no notice.
  it("opens the Reader's Ask when the tutor is asked for with a book open", async () => {
    deskStub.restored = AXLER;
    await launch();
    await press({ key: "3", altKey: true });
    const reader = await screen.findByTestId("reader-stub");
    expect(reader.getAttribute("data-ask-request")).toBe("0");
    await press({ key: "k", ctrlKey: true });
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "ask the tutor" } });
    await act(async () => {
      fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
    });
    expect(screen.getByTestId("reader-stub").getAttribute("data-ask-request")).toBe("1");
    await press({ key: "2", altKey: true });
    await screen.findByTestId("library-stub");
    expect(screen.queryByText(/Ask tab/)).toBeNull();
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("shows errors in the Reader, red", async () => {
    deskStub.restored = AXLER;
    deskStub.error = "Could not load this section.";
    await launch();
    await press({ key: "3", altKey: true });
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Could not load this section.");
  });

  // Codex review F3: a screen's retryable read failure reached the shell as
  // a bare string, so the error had no code and no Try again.
  async function openAnalystViews() {
    await press({ key: "k", ctrlKey: true });
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "analyst views" } });
    await act(async () => {
      fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
    });
    await screen.findByTestId("knowledge-stub");
  }

  it("offers Try again on a screen's retryable error, with its code under details", async () => {
    stubs.mapError = { code: "sidecar_timeout", message: "The knowledge map timed out.", retryable: true };
    stubs.mapRetry = vi.fn();
    await launch();
    await openAnalystViews();
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("The knowledge map timed out.");
    fireEvent.click(within(alert).getByRole("button", { name: "details ▸" }));
    expect(alert.textContent).toContain("sidecar_timeout");
    fireEvent.click(within(alert).getByRole("button", { name: "Try again" }));
    expect(stubs.mapRetry).toHaveBeenCalledTimes(1);
  });

  it("offers no Try again when the error is not retryable", async () => {
    stubs.mapError = { code: "invalid_input", message: "The knowledge map is unavailable.", retryable: false };
    stubs.mapRetry = vi.fn();
    await launch();
    await openAnalystViews();
    const alert = await screen.findByRole("alert");
    expect(within(alert).queryByRole("button", { name: "Try again" })).toBeNull();
    expect(within(alert).getByRole("button", { name: "details ▸" })).toBeTruthy();
  });
});
