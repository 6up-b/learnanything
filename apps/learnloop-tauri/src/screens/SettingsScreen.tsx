import { useCallback, useMemo, useState } from "react";
import { api } from "../api/client";
import { useCachedQuery } from "../api/useCachedQuery";
import { TAG } from "../api/queryTags";
import type {
  AnimationRenderer,
  IngestBudgetField,
  IngestBudgetsDto,
  RuntimeHealth,
  SettingsDto,
  UseCaseChoiceInput
} from "../api/dto";
import { activeShell } from "../app/algoConfig";
import { ChatGPTPlanSettings } from "../components/ChatGPTPlanSettings";
import { CommandOverlayFrame } from "../components/CommandOverlayFrame";
import { NativeMediaSettings } from "../components/NativeMediaSettings";
import { DetailsToggle, RefusalLine } from "../components/PlainParts";
import { COLOR, FONT_MONO, TermSelect } from "../components/term";
import { SectionHeader } from "../components/ui";
import { errorMessage } from "../errors";
import { ReaderCueSettings } from "./reader/ReaderCueSettings";
import { ReaderCorrespondenceSettings } from "./reader/ReaderCorrespondenceSettings";
import { HiddenNotesSettings } from "./reader/HiddenNotesSettings";
import { NotesGapsSettings } from "./reader/NotesGapsSettings";
import { HelpStyleSettings } from "./practice/HelpStyleSettings";

// UI metadata for the backend's use-case -> [ai.routing] expansion
// (services/settings_store.USE_CASE_ROUTES). primaryRoute is the camelized
// routing key the current selection is derived from.
const USE_CASES: Array<{ id: string; label: string; hint: string; primaryRoute: string; fallbackRoute?: string }> = [
  { id: "grading", label: "grading", hint: "attempt grading + misconception match", primaryRoute: "grading" },
  // Slice 1 M2: the history-aware diagnoser (blind-graded vaults). Unset, it
  // follows the grading route, which is what the selector shows.
  { id: "diagnosis", label: "diagnosis", hint: "why an answer went wrong, across your history (split vaults)", primaryRoute: "diagnosis", fallbackRoute: "grading" },
  { id: "ingest", label: "ingest / synthesis", hint: "canonical ingest, study-map synthesis, authoring", primaryRoute: "canonicalIngest" },
  { id: "tutor", label: "tutor", hint: "tutor Q&A, teach-back, rung variants", primaryRoute: "tutorQa" },
  { id: "animation", label: "animation", hint: "explainer-scene authoring model (render settings below)", primaryRoute: "animation" }
];

// [ingest.audio] provider: the endpoint path takes any OpenAI-compatible
// /audio/transcriptions server + its own key; openrouter sends audio as chat
// input_audio (audio-capable model slug, reuses the OpenRouter key).
const TRANSCRIPTION_PROVIDERS = [
  { value: "openai_compatible", label: "openai-compatible" },
  { value: "openrouter", label: "openrouter" }
];
const OPENROUTER_TRANSCRIPTION_MODEL_SUGGESTION = "google/gemini-2.5-flash";

const OPENROUTER_VIDEO_MODEL_SUGGESTION = "google/veo-3.1";
// A cleared or fractional number input parses to NaN; only a whole number
// that differs from the saved value is worth sending to the sidecar.
function isNewInteger(draft: number | null, current: number): draft is number {
  return draft !== null && Number.isInteger(draft) && draft !== current;
}
const ANIMATION_RENDERER_OPTIONS = [
  { value: "manim", label: "manim (local render)" },
  { value: "video_model", label: "video model (OpenRouter)" }
];
const ANIMATION_QUALITY_OPTIONS = [
  { value: "ql", label: "ql · 854x480 15fps (fast)" },
  { value: "qm", label: "qm · 1280x720 30fps" },
  { value: "qh", label: "qh · 1920x1080 60fps (slow)" }
];

// The vault's [ingest.budgets] ceilings the build plan charts, in stage order.
// The build-plan screen overrides these per run; here they are the defaults.
const BUDGET_ROWS: Array<{ field: IngestBudgetField; label: string; hint: string }> = [
  { field: "inventoryInputTokens", label: "inventory input", hint: "per unit; larger units are split into windows at this size" },
  { field: "inventoryOutputTokens", label: "inventory output", hint: "per unit inventory response" },
  { field: "synthesisShardInputTokens", label: "synthesis shard in", hint: "units are sharded so no shard exceeds this" },
  { field: "synthesisShardOutputTokens", label: "synthesis shard out", hint: "per shard response" },
  { field: "synthesisTotalInputCeiling", label: "synthesis total in", hint: "whole synthesis refuses above this" }
];

export const PALETTE_STORAGE_KEY = "learnloop.palette";
const PALETTES = [
  { value: "", label: "terminal (default)" },
  { value: "dracula", label: "dracula" },
  { value: "gruvbox", label: "gruvbox" },
  { value: "nord", label: "nord" },
  { value: "catppuccin-mocha", label: "catppuccin mocha" }
];

function applyPalette(palette: string) {
  if (palette) {
    document.documentElement.dataset.palette = palette;
    localStorage.setItem(PALETTE_STORAGE_KEY, palette);
  } else {
    delete document.documentElement.dataset.palette;
    localStorage.removeItem(PALETTE_STORAGE_KEY);
  }
}

type UseCaseDraft = { provider: string; model: string };

type SettingsScreenProps = {
  manualGrading: boolean;
  onSelectGradingProvider: (provider: string) => void;
  onHealthChanged: (health: RuntimeHealth) => void;
  onToast: (message: string) => void;
  onError: (message: string) => void;
  /** Open with details shown: asked for the advanced choices ("Other (advanced)", Under the hood's routes). */
  openDetails?: boolean;
};

const DOLLARS = (usd: number) => `$${usd.toFixed(2)}`;

export function SettingsOverlay({
  onClose,
  notification,
  onDismissNotification,
  ...settingsProps
}: SettingsScreenProps & {
  onClose: () => void;
  notification: string | null;
  onDismissNotification: () => void;
}) {
  return (
    <CommandOverlayFrame
      command="settings"
      footerKeys={(
        <span><span style={{ color: COLOR.text }}>esc</span> close</span>
      )}
      footerRight={<span>choices for this library and this computer</span>}
      onClose={onClose}
      ariaLabel="Settings"
      width="min(880px, 100%)"
      focusOnMount
      onKeyDown={(event) => {
        if (event.key === "Escape" || (event.altKey && event.key.toLowerCase() === "s")) {
          event.preventDefault();
          onClose();
        }
      }}
    >
      {notification ? (
        <div
          className="toast"
          role="status"
          style={{ margin: "10px 16px 0", cursor: "pointer", flexShrink: 0 }}
          onClick={onDismissNotification}
        >
          {notification}
        </div>
      ) : null}
      <SettingsScreen {...settingsProps} />
    </CommandOverlayFrame>
  );
}

export function SettingsScreen({
  manualGrading,
  onSelectGradingProvider,
  onHealthChanged,
  onToast,
  onError,
  openDetails = false
}: SettingsScreenProps) {
  // Settings are cached (a minute of freshness): reopening the overlay paints
  // at once. Mutation wrappers seed this key with the payload they return and
  // invalidate the settings tag, so the overlay never holds its own copy.
  const settingsQuery = useCachedQuery(["get_settings"], () => api.getSettings(), {
    tags: [TAG.settings],
    staleAfterMs: 60_000
  });
  const settings: SettingsDto | null = settingsQuery.data ?? null;
  const [drafts, setDrafts] = useState<Record<string, UseCaseDraft>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [keyDraft, setKeyDraft] = useState("");
  const [transcriptionKeyDraft, setTranscriptionKeyDraft] = useState("");
  const [recognitionKeyDraft, setRecognitionKeyDraft] = useState("");
  const [transcriptionProviderDraft, setTranscriptionProviderDraft] = useState<string | null>(null);
  const [transcriptionModelDraft, setTranscriptionModelDraft] = useState<string | null>(null);
  const [transcriptionUrlDraft, setTranscriptionUrlDraft] = useState<string | null>(null);
  // Ceiling edits are held per-field until "apply", like the transcription row —
  // a half-typed number must not be persisted on every keystroke.
  const [budgetDrafts, setBudgetDrafts] = useState<Partial<Record<IngestBudgetField, number>>>({});
  const [contextDraft, setContextDraft] = useState<number | null>(null);
  const [animationLengthDraft, setAnimationLengthDraft] = useState<number | null>(null);
  const [videoModelDraft, setVideoModelDraft] = useState<string | null>(null);
  const [videoShotsDraft, setVideoShotsDraft] = useState<number | null>(null);
  const [maxOutputDraft, setMaxOutputDraft] = useState<number | null>(null);
  const [palette, setPalette] = useState(() => localStorage.getItem(PALETTE_STORAGE_KEY) ?? "");
  // The simple shell shows the learner's own choices; the machinery waits behind details. The classic shell is the
  // owner's instrument panel and keeps everything open.
  const classic = activeShell() === "classic";
  const [detailsOpen, setDetailsOpen] = useState(openDetails);
  const details = classic || detailsOpen;
  // A refusal is said beside the control that was refused: the page scrolls, and a message at its top is out of
  // sight of the control that caused it. The ChatGPT sign-in keeps its own reporting.
  const [refused, setRefused] = useState<{ at: string; text: string } | null>(null);
  const refuse = useCallback((at: string) => (error: unknown) => setRefused({ at, text: errorMessage(error) }), []);
  const said = (at: string) => <RefusalLine text={refused?.at === at ? refused.text : null} />;

  // The returned payload is already in the cache (seeded by the wrapper);
  // only the runtime-health side channel needs forwarding.
  const acceptSettings = useCallback((next: SettingsDto) => {
    if (next.health) onHealthChanged(next.health);
  }, [onHealthChanged]);

  const providerByName = useMemo(() => {
    const map = new Map<string, { model: string | null; type?: string }>();
    for (const provider of settings?.ai.providers ?? []) map.set(provider.name, provider);
    return map;
  }, [settings]);

  // Selectable backends: generation providers minus the materialized
  // per-use-case openrouter_<usecase> profiles (implementation detail).
  const providerOptions = useMemo(
    () =>
      (settings?.ai.providers ?? [])
        // Embedding and decision-model profiles have no chat transport.
        .filter((provider) => provider.type !== "openai_embedding" && provider.type !== "decider")
        .map((provider) => provider.name)
        .filter((name) => name === "openrouter" || !name.startsWith("openrouter_")),
    [settings]
  );

  const currentForUseCase = useCallback(
    (useCase: (typeof USE_CASES)[number]): UseCaseDraft => {
      const routed =
        settings?.ai.routing[useCase.primaryRoute] ??
        (useCase.fallbackRoute ? settings?.ai.routing[useCase.fallbackRoute] : undefined) ??
        settings?.ai.activeProvider ??
        "codex";
      if (routed && routed.startsWith("openrouter")) {
        const model = providerByName.get(routed)?.model ?? providerByName.get("openrouter")?.model ?? "";
        return { provider: "openrouter", model: model ?? "" };
      }
      return { provider: routed ?? "codex", model: "" };
    },
    [settings, providerByName]
  );

  const draftFor = (useCase: (typeof USE_CASES)[number]): UseCaseDraft =>
    drafts[useCase.id] ?? currentForUseCase(useCase);

  const applyUseCase = async (useCase: (typeof USE_CASES)[number]) => {
    const draft = draftFor(useCase);
    if (useCase.id === "grading" && draft.provider === "manual") {
      onSelectGradingProvider("manual");
      setDrafts((d) => ({ ...d, [useCase.id]: draft }));
      return;
    }
    const choice: UseCaseChoiceInput = { provider: draft.provider };
    if (draft.provider === "openrouter") choice.openrouterModel = draft.model;
    setRefused(null);
    setBusy(useCase.id);
    try {
      const result = await api.updateAiSettings({ useCases: { [useCase.id]: choice } });
      acceptSettings(result);
      setDrafts((d) => {
        const next = { ...d };
        delete next[useCase.id];
        return next;
      });
      onToast(`${useCase.label} → ${draft.provider === "openrouter" ? `openrouter (${draft.model})` : draft.provider}`);
    } catch (error) {
      refuse(useCase.id)(error);
    } finally {
      setBusy(null);
    }
  };

  const saveKey = async (value: string) => {
    setRefused(null);
    setBusy("apikey");
    try {
      // The wrapper invalidates the settings tag; the key row refreshes
      // from the sidecar rather than from a local patch.
      const result = await api.setOpenrouterApiKey(value);
      setKeyDraft("");
      onToast(
        value
          ? result.ready
            ? "OpenRouter key saved"
            : "OpenRouter key saved, but LearnLoop can't use it yet"
          : "OpenRouter key removed"
      );
    } catch (error) {
      refuse("apikey")(error);
    } finally {
      setBusy(null);
    }
  };

  const saveBudgets = async () => {
    if (!settings) return;
    const budgets: Partial<IngestBudgetsDto> = {};
    for (const [field, value] of Object.entries(budgetDrafts)) {
      if (value !== undefined) budgets[field as IngestBudgetField] = value;
    }
    setRefused(null);
    setBusy("budgets");
    try {
      const result = await api.updateIngestSettings({
        ...(Object.keys(budgets).length > 0 ? { budgets } : {}),
        ...(contextDraft !== null ? { providerContextTokens: contextDraft } : {}),
        ...(maxOutputDraft !== null ? { providerMaxOutputTokens: maxOutputDraft } : {})
      });
      acceptSettings(result);
      setBudgetDrafts({});
      setContextDraft(null);
      setMaxOutputDraft(null);
      onToast("token budgets saved");
    } catch (error) {
      refuse("budgets")(error);
    } finally {
      setBusy(null);
    }
  };

  const rowStyle = {
    display: "flex",
    alignItems: "center",
    gap: 10,
    padding: "7px 0",
    borderBottom: `1px solid ${COLOR.border}`,
    fontFamily: FONT_MONO,
    fontSize: 12
  } as const;
  const labelStyle = { width: 170, color: COLOR.text } as const;
  const hintStyle = { color: COLOR.textFaint, fontSize: 10 } as const;
  const inputStyle = {
    background: COLOR.bgInput,
    border: `1px solid ${COLOR.border}`,
    borderRadius: 2,
    color: COLOR.text,
    fontFamily: FONT_MONO,
    fontSize: 12,
    padding: "4px 8px"
  } as const;
  const buttonStyle = (enabled: boolean) =>
    ({
      background: enabled ? COLOR.washAmber : COLOR.bgInput,
      border: `1px solid ${enabled ? COLOR.amber : COLOR.border}`,
      borderRadius: 2,
      color: enabled ? COLOR.amber : COLOR.textFaint,
      fontFamily: FONT_MONO,
      fontSize: 11,
      padding: "3px 10px",
      cursor: enabled ? "pointer" : "default"
    }) as const;

  if (!settings) {
    if (settingsQuery.error) {
      return (
        <div role="alert" style={{ padding: 24, minHeight: 120, fontFamily: FONT_MONO, color: COLOR.red }}>
          Settings couldn't be read: {errorMessage(settingsQuery.error)}
        </div>
      );
    }
    return (
      <div style={{ padding: 24, minHeight: 120, fontFamily: FONT_MONO, color: COLOR.textDim }}>
        loading settings…
      </div>
    );
  }

  const envOverride = settings.ai.envProviderOverride;
  const budgetsDirty =
    BUDGET_ROWS.some(({ field }) => {
      const draft = budgetDrafts[field];
      return draft !== undefined && draft !== settings.ingest.budgets[field];
    }) ||
    (contextDraft !== null && contextDraft !== settings.ingest.providerLimits.contextTokens) ||
    (maxOutputDraft !== null && maxOutputDraft !== settings.ingest.providerLimits.maxOutputTokens);
  const budgetsInvalid =
    BUDGET_ROWS.some(({ field }) => {
      const draft = budgetDrafts[field];
      if (draft === undefined) return false;
      const { min, max } = settings.ingest.budgetBounds[field];
      return !Number.isFinite(draft) || draft < min || draft > max;
    }) ||
    (contextDraft !== null && (!Number.isFinite(contextDraft) || contextDraft < 1)) ||
    (maxOutputDraft !== null && (!Number.isFinite(maxOutputDraft) || maxOutputDraft < 1));
  const transcriptionProvider = transcriptionProviderDraft ?? settings.ingest.transcriptionProvider;
  const transcriptionDirty =
    (transcriptionProviderDraft !== null && transcriptionProviderDraft !== settings.ingest.transcriptionProvider) ||
    (transcriptionModelDraft !== null && transcriptionModelDraft !== settings.ingest.transcriptionModel) ||
    (transcriptionUrlDraft !== null && transcriptionUrlDraft !== settings.ingest.transcriptionBaseUrl);

  return (
    <div
      style={{
        alignSelf: "center",
        flex: 1,
        minHeight: 0,
        width: "100%",
        maxWidth: 820,
        padding: "18px 26px",
        overflowY: "auto"
      }}
    >
      <SectionHeader>AI</SectionHeader>
      <section aria-label="AI">
      {envOverride ? (
        <div
          style={{
            ...rowStyle,
            borderBottom: "none",
            background: COLOR.washRed,
            border: `1px solid ${COLOR.red}`,
            borderRadius: 2,
            padding: "6px 10px",
            color: COLOR.red,
            marginBottom: 8
          }}
        >
          An environment setting chooses the AI for everything here (LEARNLOOP_AI_PROVIDER={envOverride}); the AI
          choices on this page change nothing while it is set.
        </div>
      ) : null}
      {manualGrading ? (
        <div style={{ ...rowStyle, color: COLOR.text }}>
          You&apos;re grading your own answers: LearnLoop&apos;s AI doesn&apos;t grade them for now. To have it grade
          again, choose an AI for grading in “Which AI does each job”{classic ? "" : ", under details"}.
        </div>
      ) : null}
      {settings.chatgptPlan ? (
          <ChatGPTPlanSettings
            plan={settings.chatgptPlan}
            styles={{ row: rowStyle, label: labelStyle, hint: hintStyle, button: buttonStyle }}
            onToast={onToast}
            onError={onError}
            details={details}
          />
      ) : null}
      <div>
      <div data-settings-row="" style={rowStyle}>
        <span style={labelStyle}>
          OpenRouter key
          <div style={hintStyle}>
            pays for AI work with your own OpenRouter account
            {details ? ` · kept in ${settings.openrouter.settingsEnvPath}` : ""}
          </div>
        </span>
        <span style={{ color: settings.openrouter.keyPresent ? COLOR.green : COLOR.textDim, fontSize: 11 }}>
          {settings.openrouter.keyPresent
            ? `saved${settings.openrouter.keyHint ? ` · ends in ····${settings.openrouter.keyHint}` : ""}`
            : "not set"}
        </span>
        <input
          type="password"
          style={{ ...inputStyle, flex: 1 }}
          placeholder="sk-or-…"
          value={keyDraft}
          onChange={(event) => setKeyDraft(event.target.value)}
        />
        <button
          type="button"
          style={buttonStyle(keyDraft.trim().length > 0 && busy === null)}
          disabled={keyDraft.trim().length === 0 || busy !== null}
          onClick={() => void saveKey(keyDraft.trim())}
        >
          {busy === "apikey" ? "…" : "save"}
        </button>
        {settings.openrouter.keyPresent ? (
          <button
            type="button"
            style={buttonStyle(busy === null)}
            disabled={busy !== null}
            onClick={() => void saveKey("")}
          >
            clear
          </button>
        ) : null}
      </div>
      {said("apikey")}
      </div>
      {settings.ingest.costPause ? (
        <div data-settings-row="" style={rowStyle}>
          <span style={labelStyle}>
            daily spending limit
            <div style={hintStyle}>
              {settings.ingest.costPause.dailyCapUsd === null
                ? "nothing stops AI spending on a given day"
                : "when AI paid per use (an OpenRouter or z.ai key) has cost this much today, getting books ready " +
                  "pauses until tomorrow; your ChatGPT plan never pauses it"}
              {` · a book that would cost more than ${DOLLARS(settings.ingest.costPause.thresholdUsd)} to get ready asks you first`}
              {details
                ? " · set in this library's learnloop.toml: [ingest.cost_pause] daily_cap_usd, threshold_usd"
                : ""}
            </div>
          </span>
          <span style={{ fontSize: 11 }}>
            {settings.ingest.costPause.dailyCapUsd === null
              ? "no daily limit"
              : `${DOLLARS(settings.ingest.costPause.dailyCapUsd)} a day`}
          </span>
        </div>
      ) : null}
      </section>

      <SectionHeader>Files you add</SectionHeader>
      <div>
      <div data-settings-row="" style={rowStyle}>
        <span style={labelStyle}>
          text recognition key
          <div style={hintStyle}>
            {settings.ingest.textRecognition.selectedBackend === "local"
              ? "your own text recognition server reads scans and page images"
              : "z.ai reads scans, page images and maths in what you add; LearnLoop asks once before a whole file is sent"}
            {details ? " · GLM-OCR" : ""}
          </div>
        </span>
        <span
          style={{
            fontSize: 11,
            color: settings.ingest.textRecognition.keyPresent ? COLOR.green : COLOR.textDim
          }}
        >
          {settings.ingest.textRecognition.keyPresent
            ? `saved${settings.ingest.textRecognition.keyHint ? ` · ends in ····${settings.ingest.textRecognition.keyHint}` : ""}`
            : "not set"}
        </span>
        <input
          type="password"
          style={{ ...inputStyle, flex: 1 }}
          placeholder="z.ai API key"
          value={recognitionKeyDraft}
          onChange={(event) => setRecognitionKeyDraft(event.target.value)}
        />
        <button
          type="button"
          style={buttonStyle(recognitionKeyDraft.trim().length > 0 && busy === null)}
          disabled={recognitionKeyDraft.trim().length === 0 || busy !== null}
          onClick={() => {
            setRefused(null);
            setBusy("recognition-key");
            api
              .setTextRecognitionApiKey(recognitionKeyDraft.trim())
              .then(() => {
                setRecognitionKeyDraft("");
                onToast("text recognition key saved");
              })
              .catch((error) => refuse("recognition-key")(error))
              .finally(() => setBusy(null));
          }}
        >
          {busy === "recognition-key" ? "…" : "save"}
        </button>
      </div>
      {said("recognition-key")}
      </div>

      <ReaderCueSettings rowStyle={rowStyle} labelStyle={labelStyle} onToast={onToast} />
      <ReaderCorrespondenceSettings rowStyle={rowStyle} labelStyle={labelStyle} onToast={onToast} />
      <HiddenNotesSettings rowStyle={rowStyle} labelStyle={labelStyle} onToast={onToast} />
      <NotesGapsSettings rowStyle={rowStyle} labelStyle={labelStyle} onToast={onToast} />

      <HelpStyleSettings rowStyle={rowStyle} labelStyle={labelStyle} onToast={onToast} />

      <SectionHeader>Appearance</SectionHeader>
      <div style={{ ...rowStyle, borderBottom: "none" }}>
        <span style={labelStyle}>
          color palette
          <div style={hintStyle}>the app&apos;s colors, kept on this computer</div>
        </span>
        <TermSelect
          value={palette}
          options={PALETTES}
          width={200}
          onChange={(next) => {
            setPalette(next);
            applyPalette(next);
            onToast(`palette → ${PALETTES.find((p) => p.value === next)?.label ?? next}`);
          }}
        />
        <span style={{ display: "inline-flex", gap: 4 }} aria-hidden="true">
          {[COLOR.amber, COLOR.green, COLOR.cyan, COLOR.red, COLOR.pink].map((tone, index) => (
            <span
              key={index}
              style={{ width: 14, height: 14, borderRadius: 2, background: tone, border: `1px solid ${COLOR.border}` }}
            />
          ))}
        </span>
      </div>

      {classic ? null : (
        <div style={{ ...rowStyle, borderBottom: "none", paddingTop: 14 }}>
          <DetailsToggle open={detailsOpen} onToggle={() => setDetailsOpen((open) => !open)} />
          <span style={hintStyle}>which AI does each job, how files are read, explainer videos and build limits</span>
        </div>
      )}
      {details ? (
        <>
      <section aria-label="Which AI does each job">
      <SectionHeader>Which AI does each job</SectionHeader>
      {USE_CASES.map((useCase) => {
        const draft = draftFor(useCase);
        const current = currentForUseCase(useCase);
        const isManual = useCase.id === "grading" && manualGrading && !drafts[useCase.id];
        const dirty =
          !isManual && (draft.provider !== current.provider || (draft.provider === "openrouter" && draft.model !== current.model));
        const canApply =
          dirty && busy === null && (draft.provider !== "openrouter" || draft.model.trim().length > 0);
        const options =
          useCase.id === "grading" ? [...providerOptions, "manual"] : providerOptions;
        return (
          <div key={useCase.id}>
          <div style={rowStyle}>
            <span style={labelStyle}>
              {useCase.label}
              <div style={hintStyle}>{useCase.hint}</div>
            </span>
            <TermSelect
              value={isManual ? "manual" : draft.provider}
              options={options}
              width={170}
              onChange={(provider) =>
                setDrafts((d) => ({ ...d, [useCase.id]: { provider, model: draft.model } }))
              }
            />
            {draft.provider === "openrouter" ? (
              <input
                style={{ ...inputStyle, flex: 1, minWidth: 180 }}
                placeholder="model slug, e.g. anthropic/claude-sonnet-4.5"
                value={draft.model}
                onChange={(event) =>
                  setDrafts((d) => ({
                    ...d,
                    [useCase.id]: { provider: "openrouter", model: event.target.value }
                  }))
                }
              />
            ) : (
              <span style={{ flex: 1, color: COLOR.textFaint, fontSize: 11 }}>
                {providerByName.get(draft.provider)?.model ?? ""}
                {providerByName.get(draft.provider)?.type === "chatgpt_plan" ? " · Using ChatGPT plan" : ""}
              </span>
            )}
            <button
              type="button"
              style={buttonStyle(canApply)}
              disabled={!canApply}
              onClick={() => void applyUseCase(useCase)}
            >
              {busy === useCase.id ? "…" : "apply"}
            </button>
          </div>
          {said(useCase.id)}
          </div>
        );
      })}
      <div style={{ ...rowStyle, borderBottom: "none" }}>
        <span style={{ ...hintStyle, fontSize: 10 }}>
          Choices persist to learnloop.toml; an OpenRouter pick materializes a per-use-case provider
          profile so different tasks can run different models.
        </span>
      </div>
      </section>

      <section aria-label="Embeddings">
        <SectionHeader>Embeddings</SectionHeader>
        <div style={rowStyle}>
          <span style={labelStyle}>status</span>
          <span>{settings.embedding.enabled ? "enabled" : "disabled"}</span>
        </div>
        <div style={rowStyle}>
          <span style={labelStyle}>backfill</span>
          <span>{settings.embedding.backfillEnabled ? "enabled" : "disabled"}</span>
        </div>
        <div style={rowStyle}>
          <span style={labelStyle}>model</span>
          <span>{settings.embedding.model}</span>
        </div>
        <div style={rowStyle}>
          <span style={labelStyle}>dimensions</span>
          <span>{settings.embedding.dimensions}</span>
        </div>
        <div style={rowStyle}>
          <span style={labelStyle}>map neighbours</span>
          {/* Display-only; reads stored vectors, so it works with embeddings off. */}
          <span>{settings.embedding.mapNeighborsEnabled ? "item text where embedded" : "facets + concept graph"}</span>
        </div>
        <div style={{ ...rowStyle, borderBottom: "none" }}>
          <span style={hintStyle}>{settings.embedding.privacyDisclosure}</span>
        </div>
      </section>

      {settings.judges && settings.judges.length > 0 ? (
        <section aria-label="Decision models">
          <SectionHeader>Decision models</SectionHeader>
          {settings.judges.map((judge) => (
            <div key={judge.route} style={{ ...rowStyle, flexDirection: "column", alignItems: "stretch", gap: 4 }}>
              <div style={{ display: "flex", gap: 8 }}>
                <span style={labelStyle}>{judge.route}</span>
                <span style={{ flex: 1 }}>
                  {judge.provider ?? "unset"}
                  {judge.model ? ` · ${judge.model}` : ""}
                </span>
                <span style={{ color: judge.ready ? COLOR.green : COLOR.textDim, fontSize: 11 }}>
                  {judge.ready ? "key present" : "not ready"}
                </span>
              </div>
              <span style={hintStyle}>{judge.disclosure}</span>
            </div>
          ))}
        </section>
      ) : null}

      <section aria-label="How files are read">
      <SectionHeader>How files are read</SectionHeader>
      {said("files")}
      <NativeMediaSettings
        settings={settings}
        busy={busy}
        setBusy={setBusy}
        acceptSettings={acceptSettings}
        onToast={onToast}
        onError={refuse("files")}
        styles={{ row: rowStyle, label: labelStyle, hint: hintStyle, button: buttonStyle }}
      />
      <div style={rowStyle}>
        <span style={labelStyle}>
          transcription
          <div style={hintStyle}>
            {(settings.ingest.audioMode === "native" ? "used for formats the native path cannot take · " : "") +
              (transcriptionProvider === "openrouter"
                ? "chat input_audio via the OpenRouter key · model must accept audio · mp3/wav only"
                : "OpenAI-compatible /audio/transcriptions endpoint")}
          </div>
        </span>
        <TermSelect
          value={transcriptionProvider}
          options={TRANSCRIPTION_PROVIDERS}
          width={150}
          disabled={busy !== null}
          onChange={(provider) => {
            setTranscriptionProviderDraft(provider);
            if (provider === "openrouter") {
              const model = transcriptionModelDraft ?? settings.ingest.transcriptionModel;
              if (!model.includes("/")) setTranscriptionModelDraft(OPENROUTER_TRANSCRIPTION_MODEL_SUGGESTION);
            }
          }}
        />
        <input
          style={{
            ...inputStyle,
            ...(transcriptionProvider === "openrouter" ? { flex: 1, minWidth: 180 } : { width: 170 })
          }}
          placeholder={
            transcriptionProvider === "openrouter"
              ? `audio-capable slug, e.g. ${OPENROUTER_TRANSCRIPTION_MODEL_SUGGESTION}`
              : "model, e.g. whisper-1"
          }
          value={transcriptionModelDraft ?? settings.ingest.transcriptionModel}
          onChange={(event) => setTranscriptionModelDraft(event.target.value)}
        />
        {transcriptionProvider === "openrouter" ? null : (
          <input
            style={{ ...inputStyle, flex: 1, minWidth: 160 }}
            placeholder="base URL"
            value={transcriptionUrlDraft ?? settings.ingest.transcriptionBaseUrl}
            onChange={(event) => setTranscriptionUrlDraft(event.target.value)}
          />
        )}
        <button
          type="button"
          style={buttonStyle(busy === null && transcriptionDirty)}
          disabled={busy !== null || !transcriptionDirty}
          onClick={() => {
            setRefused(null);
            setBusy("transcription");
            api
              .updateIngestSettings({
                ...(transcriptionProviderDraft !== null ? { transcriptionProvider: transcriptionProviderDraft } : {}),
                ...(transcriptionModelDraft !== null ? { transcriptionModel: transcriptionModelDraft } : {}),
                ...(transcriptionUrlDraft !== null ? { transcriptionBaseUrl: transcriptionUrlDraft } : {})
              })
              .then((result) => {
                acceptSettings(result);
                setTranscriptionProviderDraft(null);
                setTranscriptionModelDraft(null);
                setTranscriptionUrlDraft(null);
                onToast("transcription settings saved");
              })
              .catch((error) => refuse("transcription")(error))
              .finally(() => setBusy(null));
          }}
        >
          {busy === "transcription" ? "…" : "apply"}
        </button>
      </div>
      {said("transcription")}
      {transcriptionProvider === "openrouter" ? (
        <div style={{ ...rowStyle, borderBottom: "none" }}>
          <span style={labelStyle}>transcription key</span>
          <span
            style={{
              flex: 1,
              fontSize: 11,
              color: settings.openrouter.keyPresent ? COLOR.textFaint : COLOR.red
            }}
          >
            {settings.openrouter.keyPresent
              ? "uses the OpenRouter API key above"
              : "uses the OpenRouter API key above — set it first"}
          </span>
        </div>
      ) : (
        <div style={{ ...rowStyle, borderBottom: "none" }}>
          <span style={labelStyle}>
            transcription key
            <div style={hintStyle}>
              {settings.ingest.transcriptionKey.keyPresent
                ? `saved${settings.ingest.transcriptionKey.keyHint ? ` · ends in ····${settings.ingest.transcriptionKey.keyHint}` : ""}`
                : "not set"}
            </div>
          </span>
          <input
            type="password"
            style={{ ...inputStyle, flex: 1 }}
            placeholder="endpoint API key"
            value={transcriptionKeyDraft}
            onChange={(event) => setTranscriptionKeyDraft(event.target.value)}
          />
          <button
            type="button"
            style={buttonStyle(transcriptionKeyDraft.trim().length > 0 && busy === null)}
            disabled={transcriptionKeyDraft.trim().length === 0 || busy !== null}
            onClick={() => {
              setRefused(null);
              setBusy("transcription-key");
              api
                .setTranscriptionApiKey(transcriptionKeyDraft.trim())
                .then(() => {
                  setTranscriptionKeyDraft("");
                  onToast("transcription key saved");
                })
                .catch((error) => refuse("transcription-key")(error))
                .finally(() => setBusy(null));
            }}
          >
            {busy === "transcription-key" ? "…" : "save"}
          </button>
        </div>
      )}
      {said("transcription-key")}
      </section>

      <section aria-label="Explainer videos">
      <SectionHeader>Explainer videos</SectionHeader>
      {/* Switched off, none of these choices does anything: they are not shown (no control without an effect). */}
      {!settings.animation.enabled ? (
        <div style={{ ...rowStyle, borderBottom: "none" }}>
          <span style={hintStyle}>
            Explainer videos are switched off in this library ([animation] enabled = false in learnloop.toml), so
            their renderer, quality, length and video model change nothing.
          </span>
        </div>
      ) : (
        <>
      {said("animation")}
      <div style={rowStyle}>
        <span style={labelStyle}>
          renderer
          <div style={hintStyle}>
            {settings.animation.renderer === "video_model"
              ? "an LLM writes a short storyboard; a text-to-video model generates each shot; the clips are stitched"
              : "an LLM writes a Manim scene that renders locally in a sandbox"}
          </div>
        </span>
        <TermSelect
          value={settings.animation.renderer}
          options={ANIMATION_RENDERER_OPTIONS}
          width={230}
          disabled={busy !== null}
          onChange={(renderer) => {
            setRefused(null);
            setBusy("animation");
            api
              .updateAnimationSettings({ renderer: renderer as AnimationRenderer })
              .then((result) => {
                acceptSettings(result);
                onToast(`animation renderer → ${renderer}`);
              })
              .catch((error) => refuse("animation")(error))
              .finally(() => setBusy(null));
          }}
        />
        {settings.animation.renderer === "video_model" ? (
          <span style={{ color: settings.animation.video.ready ? COLOR.green : COLOR.red, fontSize: 10 }}>
            {settings.animation.video.ready
              ? `ready · ${settings.animation.video.model}`
              : `not ready · ${settings.animation.video.reason ?? "video model not configured"}`}
          </span>
        ) : null}
      </div>
      {settings.animation.renderer === "video_model" ? (
        <>
          <div style={rowStyle}>
            <span style={labelStyle}>
              video model
              <div style={hintStyle}>
                OpenRouter slug · billed per shot to your OpenRouter account (uses the key above); a storyboard of{" "}
                {settings.animation.video.maxShots} shots usually takes 2–10 minutes
              </div>
            </span>
            <input
              style={{ ...inputStyle, flex: 1 }}
              placeholder={`e.g. ${OPENROUTER_VIDEO_MODEL_SUGGESTION}`}
              value={videoModelDraft ?? settings.animation.video.model ?? ""}
              disabled={busy !== null}
              onChange={(event) => setVideoModelDraft(event.target.value)}
            />
            <button
              type="button"
              style={buttonStyle(
                videoModelDraft !== null &&
                  videoModelDraft.trim().includes("/") &&
                  videoModelDraft.trim() !== (settings.animation.video.model ?? "") &&
                  busy === null
              )}
              disabled={
                videoModelDraft === null ||
                !videoModelDraft.trim().includes("/") ||
                videoModelDraft.trim() === (settings.animation.video.model ?? "") ||
                busy !== null
              }
              onClick={() => {
                if (videoModelDraft === null) return;
                const slug = videoModelDraft.trim();
                setRefused(null);
                setBusy("animation");
                api
                  .updateAiSettings({ useCases: { video: { provider: "openrouter", openrouterModel: slug } } })
                  .then((result) => {
                    acceptSettings(result);
                    setVideoModelDraft(null);
                    onToast(`video model → ${slug}`);
                  })
                  .catch((error) => refuse("animation")(error))
                  .finally(() => setBusy(null));
              }}
            >
              {busy === "animation" ? "…" : "apply"}
            </button>
          </div>
          <div style={rowStyle}>
            <span style={labelStyle}>
              storyboard shots
              <div style={hintStyle}>
                maximum shots per animation · each shot is one billed job; the model&apos;s supported durations cap each
                shot and the target length caps the total
              </div>
            </span>
            <input
              type="number"
              min={1}
              max={6}
              style={{ ...inputStyle, width: 70 }}
              value={videoShotsDraft ?? settings.animation.video.maxShots}
              disabled={busy !== null}
              onChange={(event) => setVideoShotsDraft(Number.parseInt(event.target.value, 10))}
            />
            <button
              type="button"
              style={buttonStyle(
                isNewInteger(videoShotsDraft, settings.animation.video.maxShots) && busy === null
              )}
              disabled={!isNewInteger(videoShotsDraft, settings.animation.video.maxShots) || busy !== null}
              onClick={() => {
                if (!isNewInteger(videoShotsDraft, settings.animation.video.maxShots)) return;
                setRefused(null);
                setBusy("animation");
                api
                  .updateAnimationSettings({ videoMaxShots: videoShotsDraft })
                  .then((result) => {
                    acceptSettings(result);
                    setVideoShotsDraft(null);
                    onToast(`storyboard shots → ${videoShotsDraft}`);
                  })
                  .catch((error) => refuse("animation")(error))
                  .finally(() => setBusy(null));
              }}
            >
              apply
            </button>
          </div>
        </>
      ) : null}
      {settings.animation.renderer === "manim" ? (
      <div style={rowStyle}>
        <span style={labelStyle}>
          render quality
          <div style={hintStyle}>manim output size and frame rate · higher is slower to render</div>
        </span>
        <TermSelect
          value={settings.animation.quality}
          options={ANIMATION_QUALITY_OPTIONS}
          width={230}
          disabled={busy !== null}
          onChange={(quality) => {
            setRefused(null);
            setBusy("animation");
            api
              .updateAnimationSettings({ quality })
              .then((result) => {
                acceptSettings(result);
                onToast(`animation quality → ${quality}`);
              })
              .catch((error) => refuse("animation")(error))
              .finally(() => setBusy(null));
          }}
        />
      </div>
      ) : null}
      <div style={rowStyle}>
        <span style={labelStyle}>
          target length
          <div style={hintStyle}>
            seconds · the scene is paced between {settings.animation.minDurationSeconds}s and this cap · render
            timeout {settings.animation.timeoutSeconds}s
          </div>
        </span>
        <input
          type="number"
          min={Math.max(settings.animation.durationBounds.min, settings.animation.minDurationSeconds)}
          max={settings.animation.durationBounds.max}
          style={{ ...inputStyle, width: 90 }}
          value={animationLengthDraft ?? settings.animation.maxDurationSeconds}
          disabled={busy !== null}
          onChange={(event) => setAnimationLengthDraft(Number.parseInt(event.target.value, 10))}
        />
        <button
          type="button"
          style={buttonStyle(
            isNewInteger(animationLengthDraft, settings.animation.maxDurationSeconds) && busy === null
          )}
          disabled={!isNewInteger(animationLengthDraft, settings.animation.maxDurationSeconds) || busy !== null}
          onClick={() => {
            if (!isNewInteger(animationLengthDraft, settings.animation.maxDurationSeconds)) return;
            setRefused(null);
            setBusy("animation");
            api
              .updateAnimationSettings({ maxDurationSeconds: animationLengthDraft })
              .then((result) => {
                acceptSettings(result);
                setAnimationLengthDraft(null);
                onToast(`animation length → ${animationLengthDraft}s`);
              })
              .catch((error) => refuse("animation")(error))
              .finally(() => setBusy(null));
          }}
        >
          {busy === "animation" ? "…" : "apply"}
        </button>
      </div>
        </>
      )}
      </section>

      <section aria-label="Build limits">
      <SectionHeader>Build limits</SectionHeader>
      {BUDGET_ROWS.map(({ field, label, hint }) => {
        const saved = settings.ingest.budgets[field];
        const { min, max } = settings.ingest.budgetBounds[field];
        const draft = budgetDrafts[field];
        const value = draft ?? saved;
        const invalid = !Number.isFinite(value) || value < min || value > max;
        return (
          <div key={field} style={rowStyle}>
            <span style={labelStyle}>
              {label}
              <div style={hintStyle}>{hint}</div>
            </span>
            <input
              type="number"
              min={min}
              max={max}
              step={1000}
              style={{
                ...inputStyle,
                width: 140,
                borderColor: invalid ? COLOR.red : COLOR.border,
                color: invalid ? COLOR.red : COLOR.text
              }}
              value={Number.isFinite(value) ? value : ""}
              onChange={(event) =>
                setBudgetDrafts((d) => ({ ...d, [field]: Number.parseInt(event.target.value, 10) }))
              }
            />
            <span style={{ flex: 1, ...hintStyle }}>
              {min.toLocaleString()}–{max.toLocaleString()} tokens
              {draft !== undefined && draft !== saved ? ` · saved ${saved.toLocaleString()}` : ""}
            </span>
          </div>
        );
      })}
      <div style={rowStyle}>
        <span style={labelStyle}>
          {settings.ingest.providerLimits.provider} limits
          <div style={hintStyle}>
            {settings.ingest.providerLimits.contextTokens == null
              ? "not set — the build plan cannot check for context overflow"
              : "the model's real context / output limits, used by preflight"}
          </div>
        </span>
        <input
          type="number"
          min={1}
          step={1000}
          style={{ ...inputStyle, width: 140 }}
          placeholder="context tokens"
          value={contextDraft ?? settings.ingest.providerLimits.contextTokens ?? ""}
          onChange={(event) => setContextDraft(Number.parseInt(event.target.value, 10))}
        />
        <input
          type="number"
          min={1}
          step={1000}
          style={{ ...inputStyle, width: 140 }}
          placeholder="max output tokens"
          value={maxOutputDraft ?? settings.ingest.providerLimits.maxOutputTokens ?? ""}
          onChange={(event) => setMaxOutputDraft(Number.parseInt(event.target.value, 10))}
        />
        <span style={{ flex: 1 }} />
      </div>
      <div style={{ ...rowStyle, borderBottom: "none" }}>
        <span style={{ ...hintStyle, fontSize: 10, flex: 1 }}>
          Defaults for every build; the build-plan screen can override them for a single run. Persisted to
          [ingest.budgets] in this vault's learnloop.toml.
        </span>
        <button
          type="button"
          style={buttonStyle(budgetsDirty && !budgetsInvalid && busy === null)}
          disabled={!budgetsDirty || budgetsInvalid || busy !== null}
          onClick={() => void saveBudgets()}
        >
          {busy === "budgets" ? "…" : "apply"}
        </button>
      </div>
      {said("budgets")}
      </section>
        </>
      ) : null}
    </div>
  );
}
