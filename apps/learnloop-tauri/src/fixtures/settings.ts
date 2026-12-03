// A Settings payload with every part filled, for the Settings screen's tests. A test fixture, not app code: the key
// hints are made-up four-character endings, never a real key.
import type { ChatGPTPlanDto, SettingsDto } from "../api/dto";

export function chatgptPlanFixture(overrides: Partial<ChatGPTPlanDto> = {}): ChatGPTPlanDto {
  return {
    signedIn: true, planUsageEnabled: true, email: "learner@example.com", clientId: null, secretStore: "file",
    accessExpiresAt: null, pausedUntil: null, welcomePending: false, signedOutReason: null, state: "ready",
    message: "", manageUsageUrl: "https://chatgpt.com/settings/usage", attempt: null, usingPlan: true,
    profiles: [{
      name: "chatgpt_low", model: "gpt-test-fast", enabled: true, responseFormat: "json_schema", reasoningEffort: "low",
      usageLimitPauseMinutes: 15, routes: ["grading", "tutor_qa"], activeProvider: true, fallbackProvider: false,
      inUse: true
    }],
    openrouterGrantedTasks: [],
    ...overrides
  };
}

export function settingsFixture(overrides: { animationEnabled?: boolean; embeddingEnabled?: boolean } = {}): SettingsDto {
  const enabled = overrides.embeddingEnabled ?? false;
  const key = { keyPresent: false, keyHint: null };
  const bounds = { min: 1, max: 100000 };
  return {
    version: 1,
    ai: {
      activeProvider: "codex", fallbackProvider: null, routing: { grading: "chatgpt_low" }, useCases: [],
      envProviderOverride: null,
      providers: [
        ["codex", "codex"], ["openrouter", "openrouter"], ["chatgpt_low", "chatgpt_plan"],
        ["openrouter_embedding", "openai_embedding"], ["custom_vectors", "openai_embedding"],
        ["openrouter_decider", "decider"], ["perplexity_direct", "decider"]
      ].map(([name, type]) => ({
        name, type, model: "test-model", baseUrl: null, apiKeyEnv: null, inputModalities: []
      }))
    },
    openrouter: { keyPresent: true, keyHint: "wxyz", settingsEnvPath: "/test/settings.env" },
    chatgptPlan: chatgptPlanFixture(),
    embedding: {
      enabled, backfillEnabled: !enabled, model: "qwen/qwen3-embedding-8b", dimensions: 4096,
      mapNeighborsEnabled: !enabled,
      privacyDisclosure: "When enabled, remote embeddings send learner-derived text to OpenRouter "
        + "and its upstream provider with data_collection=deny. Vectors approximate "
        + "plaintext: protect them like practice attempts in backups, exports and sync; "
        + "never share them across vaults."
    },
    judges: [
      {
        route: "llm_probability_decider", judge: "decider", consumer: "llm_probability",
        provider: "openrouter_decider", providerType: "decider", model: "perplexity/pplx-decider-v1.2",
        ready: true, disclosure: "Learner text goes to OpenRouter, which forwards it to Perplexity."
      },
      {
        route: "router_llm", judge: "llm", consumer: "router", provider: "codex", providerType: "codex_sdk",
        model: "gpt-5.6-sol", ready: false, disclosure: "Nothing is sent yet: the router has no live consumer."
      }
    ],
    ingest: {
      pdfEngine: "auto", audioMode: "transcription",
      native: {
        modalities: [], fallbackWhenUnavailable: true, maxPdfMb: 10, maxAudioMb: 10,
        knownModalities: [], catalog: { cached: false, fetchedAt: null, stale: false, path: "" }
      },
      transcriptionProvider: "openai_compatible", transcriptionModel: "whisper-1",
      transcriptionBaseUrl: "", transcriptionKey: key,
      textRecognition: { keyPresent: true, keyHint: "abcd", envName: "ZAI_API_KEY", backend: "auto", selectedBackend: "api" },
      budgets: {
        inventoryInputTokens: 1000, inventoryOutputTokens: 1000, synthesisShardInputTokens: 1000,
        synthesisShardOutputTokens: 1000, synthesisTotalInputCeiling: 1000
      },
      budgetBounds: {
        inventoryInputTokens: bounds, inventoryOutputTokens: bounds, synthesisShardInputTokens: bounds,
        synthesisShardOutputTokens: bounds, synthesisTotalInputCeiling: bounds, synthesisOutputTokens: bounds
      },
      pdfEnginesRefusingPageRanges: [],
      providerLimits: { provider: "codex", contextTokens: null, maxOutputTokens: null },
      costPause: { dailyCapUsd: 5, thresholdUsd: 1 }
    },
    animation: {
      enabled: overrides.animationEnabled ?? true, renderer: "manim", rendererOptions: ["manim", "video_model"],
      video: { ready: false, provider: null, model: null, reason: null, maxShots: 1, timeoutSeconds: 60, resolution: "720p" },
      quality: "qm", qualityOptions: ["ql", "qm", "qh"], minDurationSeconds: 10, maxDurationSeconds: 60,
      timeoutSeconds: 120, durationBounds: { min: 1, max: 120 }, timeoutBounds: { min: 1, max: 600 }
    }
  };
}
