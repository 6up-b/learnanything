// Settings in plain words. The learner's own choices come first, each saying what it changes; the machinery (which AI
// does each job, model names,
// embeddings, decision models, how files are read, explainer videos, build limits, paths, config words) waits behind
// details. The classic shell keeps everything open. A refusal is said beside the control that was refused.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { SettingsDto } from "../api/dto";
import { clear } from "../api/queryCache";
import { setAlgoConfig } from "../app/algoConfig";
import { findJargon } from "../copy/denyList";
import { chatgptPlanFixture, settingsFixture } from "../fixtures/settings";
import { SettingsOverlay, SettingsScreen } from "./SettingsScreen";

const { api } = vi.hoisted(() => ({
  api: {
    getSettings: vi.fn(),
    setOpenrouterApiKey: vi.fn(),
    readerCuePreferences: vi.fn(),
    readerSetCuePreferences: vi.fn(),
    readerCorrespondencePreferences: vi.fn(),
    notesHidden: vi.fn(),
    readerPromptContract: vi.fn(),
    readerSetCorrespondencePreferences: vi.fn(),
    notesDecide: vi.fn(),
    notesSetGaps: vi.fn(),
    setHelpStyle: vi.fn(),
    chatgptPlanStatus: vi.fn()
  }
}));
vi.mock("../api/client", () => ({ api }));
vi.mock("@tauri-apps/plugin-opener", () => ({ openUrl: vi.fn() }));

beforeEach(() => {
  vi.stubGlobal("localStorage", { getItem: vi.fn(() => null), setItem: vi.fn(), removeItem: vi.fn() });
  api.readerCuePreferences.mockResolvedValue({
    enabled: true, density: "normal", budgetPerSection: 2, onePerViewport: true, sourceOff: false, offSourceCount: 0
  });
  api.readerCorrespondencePreferences.mockResolvedValue({
    enabled: true, hideEverywhere: false, hiddenSources: [{ sourceId: "src_1", title: "Linear Algebra Done Right" }]
  });
  api.notesHidden.mockResolvedValue({
    hidden: [{
      linkId: "nl_1", hiddenAt: "2026-11-30T10:00:00Z", targetKind: "passage", learningObjectId: null,
      extractionId: "ex_1", where: "Linear Algebra Done Right › Eigenvalues", byLabel: "linked by you",
      note: { title: "Eigen notes", heading: "Why", dateLabel: "Nov 30", originLabel: null }
    }]
  });
  api.readerPromptContract.mockResolvedValue({
    notes: { enabled: true, meaning: false, pocketNotesLabel: "Pocket Notes", takePrefix: "", gaps: true }
  });
  setAlgoConfig({ hints: { adaptiveEnabled: true, authoredOfferAfterSeconds: 4, helpStyle: "balanced" } });
});

afterEach(() => {
  cleanup();
  clear();
  vi.unstubAllGlobals();
  setAlgoConfig(undefined);
});

function filled(): SettingsDto {
  const value = settingsFixture();
  value.ai.envProviderOverride = "openrouter";
  value.chatgptPlan = chatgptPlanFixture({ openrouterGrantedTasks: ["tutor_qa"] });
  return value;
}

function show(value: SettingsDto, props: { manualGrading?: boolean; openDetails?: boolean; onError?: (m: string) => void } = {}) {
  api.getSettings.mockResolvedValue(value);
  return render(
    <SettingsScreen
      manualGrading={props.manualGrading ?? false} onSelectGradingProvider={vi.fn()} onHealthChanged={vi.fn()}
      onToast={vi.fn()} onError={props.onError ?? vi.fn()} openDetails={props.openDetails}
    />
  );
}

/** Waits for every part of the default view that reads on its own (the Reader's, the notes', the hints'). */
async function settled() {
  await screen.findByText("margin marks");
  await screen.findByText("also in your books");
  await screen.findByText("hidden notes");
  await screen.findByText("your notes");
}

it("the default view is in plain words: no routes, model names, paths, ids or config words until details", async () => {
  const { container } = show(filled(), { manualGrading: true });
  await settled();
  const text = container.textContent ?? "";
  // The one environment variable a developer may set is named, as the shell's own words for a developer situation.
  expect(findJargon(text)).toEqual([]);
  for (const machinery of [
    "learnloop.toml", "/test/settings.env", "test-model", "gpt-test-fast", "chatgpt_low", "chatgpt_plan", "openrouter_",
    "tutor_qa", "grading →", "Embeddings", "Decision models", "Token budgets", "dimensions", "[ingest", "codex",
    "GLM-OCR", "profile", "slug", "model capabilities", "storyboard", "manim", "apply"
  ]) {
    expect(text, machinery).not.toContain(machinery);
  }
  // "route" as a word ("OpenRouter" holds it).
  expect(text).not.toMatch(/\broute[sd]?\b/i);
  expect(screen.queryByRole("region", { name: "Embeddings" })).toBeNull();
  expect(screen.queryByRole("region", { name: "Decision models" })).toBeNull();
  // The account is named once, beside its sign out.
  expect(text.split("learner@example.com")).toHaveLength(2);
  // What each of the learner's choices is, and what it changes.
  expect(screen.getByText(/An environment setting chooses the AI for everything here \(LEARNLOOP_AI_PROVIDER=openrouter\)/)).toBeTruthy();
  expect(screen.getByText(/You're grading your own answers/)).toBeTruthy();
  expect(screen.getByText(/OpenRouter is standing in for ChatGPT/)).toBeTruthy();
  expect(screen.getByText("OpenRouter key")).toBeTruthy();
  expect(screen.getByText(/saved · ends in ····wxyz/)).toBeTruthy();
  expect(screen.getByText("text recognition key")).toBeTruthy();
  expect(screen.getByText(/saved · ends in ····abcd/)).toBeTruthy();
  expect(screen.getByText("color palette")).toBeTruthy();
});

it("says the daily spending limit, which the book card's paused line points to", async () => {
  show(filled());
  await settled();
  const row = screen.getByText("daily spending limit").closest("[data-settings-row]") as HTMLElement;
  expect(row.textContent).toContain("$5.00 a day");
  expect(row.textContent).toContain("getting books ready pauses until tomorrow");
  expect(row.textContent).toContain("asks you first");
  expect(row.textContent).toContain("$1.00");
  expect(row.textContent).not.toContain("daily_cap_usd");
});

it("says there is no daily limit when none is set", async () => {
  const value = filled();
  value.ingest.costPause = { dailyCapUsd: null, thresholdUsd: 1 };
  show(value);
  await settled();
  const row = screen.getByText("daily spending limit").closest("[data-settings-row]") as HTMLElement;
  expect(row.textContent).toContain("no daily limit");
});

it("details brings back the machinery: which AI does each job, embeddings, decision models, files, videos, limits", async () => {
  const { container } = show(filled());
  await settled();
  const toggle = screen.getByRole("button", { name: /details/ });
  expect(toggle.getAttribute("aria-expanded")).toBe("false");
  fireEvent.click(toggle);
  expect(toggle.getAttribute("aria-expanded")).toBe("true");
  expect(screen.getByRole("region", { name: "Which AI does each job" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "Embeddings" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "Decision models" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "How files are read" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "Explainer videos" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "Build limits" })).toBeTruthy();
  const text = container.textContent ?? "";
  expect(text).toContain("/test/settings.env");
  expect(text).toContain("[ingest.cost_pause] daily_cap_usd");
  expect(text).toContain("chatgpt_low");
  expect(text).toContain("tutor_qa");
});

it("opens with details when it is asked for the advanced choices", async () => {
  show(filled(), { openDetails: true });
  await settled();
  expect(screen.getByRole("button", { name: /details/ }).getAttribute("aria-expanded")).toBe("true");
  expect(screen.getByRole("region", { name: "Which AI does each job" })).toBeTruthy();
});

it("the classic shell keeps everything open, with no details control", async () => {
  setAlgoConfig({ ui: { shell: "classic" } });
  show(filled());
  await screen.findByText("margin marks");
  expect(screen.queryByRole("button", { name: /details/ })).toBeNull();
  expect(screen.getByRole("region", { name: "Which AI does each job" })).toBeTruthy();
  expect(screen.getByRole("region", { name: "Embeddings" })).toBeTruthy();
});

it("hides the explainer video choices while explainer videos are off, and says so", async () => {
  const value = settingsFixture({ animationEnabled: false });
  show(value, { openDetails: true });
  const section = await screen.findByRole("region", { name: "Explainer videos" });
  expect(section.textContent).toContain("Explainer videos are switched off in this library");
  expect(section.querySelector("input, select, button, [role=combobox]")).toBeNull();
});

it("says a refused key beside the key, not at the top of the page", async () => {
  const onError = vi.fn();
  api.setOpenrouterApiKey.mockRejectedValue(new Error("That doesn't look like an OpenRouter key."));
  show(filled(), { onError });
  await settled();
  const row = screen.getByText("OpenRouter key").closest("[data-settings-row]") as HTMLElement;
  fireEvent.change(within(row).getByPlaceholderText("sk-or-…"), { target: { value: "not-a-key" } });
  fireEvent.click(within(row).getByRole("button", { name: "save" }));
  const alert = await within(row.parentElement as HTMLElement).findByRole("alert");
  expect(alert.textContent).toContain("That doesn't look like an OpenRouter key.");
  expect(onError).not.toHaveBeenCalled();
});

it("says a settings read that failed, instead of loading for ever", async () => {
  api.getSettings.mockRejectedValue(new Error("LearnLoop's background service isn't answering."));
  render(
    <SettingsScreen manualGrading={false} onSelectGradingProvider={vi.fn()} onHealthChanged={vi.fn()} onToast={vi.fn()} onError={vi.fn()} />
  );
  await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("Settings couldn't be read"));
  expect(screen.queryByText("loading settings…")).toBeNull();
});

it("its footer names a library and this computer, not a vault", async () => {
  api.getSettings.mockResolvedValue(filled());
  render(
    <SettingsOverlay
      manualGrading={false} onSelectGradingProvider={vi.fn()} onHealthChanged={vi.fn()} onToast={vi.fn()} onError={vi.fn()}
      onClose={vi.fn()} notification={null} onDismissNotification={vi.fn()}
    />
  );
  await settled();
  const overlay = screen.getByRole("dialog", { name: "Settings" });
  expect(findJargon(overlay.textContent ?? "")).toEqual([]);
  expect(overlay.textContent).toContain("this library and this computer");
});

it.each([
  ["margin marks", () => api.readerSetCuePreferences, () => screen.getByRole("button", { name: "more" })],
  ["also in your books", () => api.readerSetCorrespondencePreferences,
    () => screen.getByRole("button", { name: "show again: Linear Algebra Done Right" })],
  ["hidden notes", () => api.notesDecide, () => screen.getByRole("button", { name: "show again: Eigen notes › Why" })],
  ["your notes", () => api.notesSetGaps, () => screen.getByRole("checkbox", { name: /let my linked notes steer suggestions/ })],
  ["help style", () => api.setHelpStyle, () => screen.getByRole("button", { name: "guide me" })]
] as const)("says a refused %s change beside it, not as a passing notice", async (label, call, control) => {
  const onToast = vi.fn();
  call().mockRejectedValue(new Error("LearnLoop couldn't save that."));
  api.getSettings.mockResolvedValue(filled());
  render(
    <SettingsScreen manualGrading={false} onSelectGradingProvider={vi.fn()} onHealthChanged={vi.fn()} onToast={onToast} onError={vi.fn()} />
  );
  await settled();
  fireEvent.click(control());
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("LearnLoop couldn't save that.");
  // Beside its own control: the alert and the label share the setting's block.
  expect(alert.closest("[data-setting]")?.textContent).toContain(label);
  expect(onToast).not.toHaveBeenCalled();
});
