// Custom hook encapsulating WB3 Reader Workbench state, RPC calls, whispers, clip accumulator,
// ephemeral sandbox, stacked detour spines, PathView rail/full mode, source flow instruments,
// and deskEventBus subscriptions so DeskShell.tsx stays clean and modular.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "../../api/client";
import type { PadOpDto } from "../../api/dto";
import { deskEventBus, type ElasticHighlightPayload } from "./deskEventBus";
import type { DeskPosture } from "./goal/GoalBand";
import type {
  PathDependencyNode,
  PathDependencyTrace,
  PathSectionPassInfo,
  PathViewMode,
  TraceDirection,
} from "./goal/PathView";
import type { Timers } from "./keys/router";
import type { StagedClip } from "./pads/ClipAccumulatorRail";
import type { SandboxEvalResult } from "./pads/EphemeralSandboxPopover";
import { localDay } from "./pads/host";
import type { FluidPeekData } from "./source/FluidPeekCard";
import type { FormulaDagNodeSpec, FormulaDagPayload } from "./source/FormulaDagCard";
import type { BridgeConceptRef, PaperWeaverBridgeData } from "./source/PaperWeaverBridge";
import { MAX_PINNED_EXCERPTS, type PinnedExcerpt } from "./source/PinStrip";
import { ALL_SKIM_FACETS, type SkimFacetKind, type SkimFacetTag } from "./source/ScimSkimBar";
import type { SourceFlowProps } from "./source/ScopedSource";
import type { SymbolGlossEntry } from "./source/SymbolGlossPopover";
import type { StackedSpineItem } from "./StackedSpines";
import {
  WhisperDetector,
  type MechanicWhisper,
  type WhisperId,
  type WhisperStorage,
} from "./whispers";

/** Optional WB3 API subset (every method guarded so unit tests with partial mock clients stay green). */
export interface Wb3DeskApi {
  deskSetPosture?: (input: { deskId: string; posture: DeskPosture }) => Promise<Record<string, unknown>>;
  goalSetPosture?: (input: { goalId: string; posture: DeskPosture }) => Promise<Record<string, unknown>>;
  pathDependencyTrace?: (input: { goalId: string; targetLoId: string }) => Promise<Record<string, unknown>>;
  pathPassState?: (input: { extractionId: string; sectionId: string; goalId?: string | null }) => Promise<Record<string, unknown>>;
  pathCompletePass1?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  sourceFlowEnsureSymbols?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  sourceFlowSymbolJob?: (input: { jobId: string }) => Promise<Record<string, unknown>>;
  sourceFlowGetSymbols?: (input: { extractionId: string; sectionId: string }) => Promise<Record<string, unknown>>;
  sourceFlowSectionBridge?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  sourceFlowSkimFacets?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  sourceFlowFluidPeek?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  sourceFlowCiteseeBadges?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  padCompareTableCreateFromCompare?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  padSalienceDrop?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  padSpokenTranscribe?: (input: Record<string, unknown>) => Promise<Record<string, unknown>>;
  notebookSandboxEval?: (input: { code: string }) => Promise<Record<string, unknown>>;
}

function liveWb3Api(): Wb3DeskApi {
  // Read lazily from the live `api` object so vi.mock("../../api/client") with partial stubs never throws.
  const target = api as unknown as Partial<Wb3DeskApi> | undefined;
  if (!target) return {};
  return {
    deskSetPosture: typeof target.deskSetPosture === "function" ? (i) => target.deskSetPosture!(i) : undefined,
    goalSetPosture: typeof target.goalSetPosture === "function" ? (i) => target.goalSetPosture!(i) : undefined,
    pathDependencyTrace: typeof target.pathDependencyTrace === "function" ? (i) => target.pathDependencyTrace!(i) : undefined,
    pathPassState: typeof target.pathPassState === "function" ? (i) => target.pathPassState!(i) : undefined,
    pathCompletePass1: typeof target.pathCompletePass1 === "function" ? (i) => target.pathCompletePass1!(i) : undefined,
    sourceFlowEnsureSymbols: typeof target.sourceFlowEnsureSymbols === "function" ? (i) => target.sourceFlowEnsureSymbols!(i) : undefined,
    sourceFlowSymbolJob: typeof target.sourceFlowSymbolJob === "function" ? (i) => target.sourceFlowSymbolJob!(i) : undefined,
    sourceFlowGetSymbols: typeof target.sourceFlowGetSymbols === "function" ? (i) => target.sourceFlowGetSymbols!(i) : undefined,
    sourceFlowSectionBridge: typeof target.sourceFlowSectionBridge === "function" ? (i) => target.sourceFlowSectionBridge!(i) : undefined,
    sourceFlowSkimFacets: typeof target.sourceFlowSkimFacets === "function" ? (i) => target.sourceFlowSkimFacets!(i) : undefined,
    sourceFlowFluidPeek: typeof target.sourceFlowFluidPeek === "function" ? (i) => target.sourceFlowFluidPeek!(i) : undefined,
    sourceFlowCiteseeBadges: typeof target.sourceFlowCiteseeBadges === "function" ? (i) => target.sourceFlowCiteseeBadges!(i) : undefined,
    padCompareTableCreateFromCompare: typeof target.padCompareTableCreateFromCompare === "function" ? (i) => target.padCompareTableCreateFromCompare!(i) : undefined,
    padSalienceDrop: typeof target.padSalienceDrop === "function" ? (i) => target.padSalienceDrop!(i) : undefined,
    padSpokenTranscribe: typeof target.padSpokenTranscribe === "function" ? (i) => target.padSpokenTranscribe!(i) : undefined,
    notebookSandboxEval: typeof target.notebookSandboxEval === "function" ? (i) => target.notebookSandboxEval!(i) : undefined,
  };
}

export interface ActiveSourceSnapshot {
  windowId: string;
  sourceId: string;
  extractionId: string;
  title: string;
  spanId: string | null;
  sectionId?: string | null;
  quote?: string;
  videoTimestamp?: number | null;
}

export interface UseWb3DeskOptions {
  deskId: string | null;
  goalId: string | null;
  /** Optional lazy getter for the active lens goalId (handles goal resolution happening later in render). */
  getGoalId?: () => string | null;
  timers: Timers;
  mintId: (prefix: string) => string;
  toast: (text: string) => void;
  /** Optional custom API (for tests); defaults to live `api` with defensive guards. */
  wb3Api?: Wb3DeskApi;
  /** Optional storage override for whisper dismissal persistence (for tests). */
  whisperStorage?: WhisperStorage | null;
  /** Ensure a running pad exists for the current desk and return its padId + last positionKey helper. */
  ensureRunningPad: () => Promise<{ padId: string; nextPositionKey: () => string } | null>;
  /** Commit pad ops to a pad (through the desk store's outbox / pad.apply). */
  commitPadOps: (padId: string, ops: PadOpDto[]) => boolean;
  /** Reload a pad after a direct server-side WB3 RPC mutates it (e.g. compare_table or spoken). */
  reloadPad?: (padId: string) => Promise<void>;
  /** Open a passage beside on the desk (for FluidPeek / PaperWeaver / Pass 2). */
  openPassage?: (target: { extractionId: string; spanId?: string | null; sourceId?: string | null }) => void;
  /** Summon the companion asking about a symbol / DAG node / peek excerpt. */
  askCompanionWithPrompt?: (prompt: string) => void;
  /** Focus an existing window (for clicking a stacked detour spine). */
  focusWindow?: (windowId: string, scrollAnchor?: string | null) => void;
  /** Open or focus the current desk's path view when `shift+p` is pressed while closed. */
  ensurePathOpen?: () => boolean;
}

interface SectionFlowCache {
  symbols: SymbolGlossEntry[];
  dagsBySpan: Record<string, FormulaDagPayload>;
  bridge: PaperWeaverBridgeData | null;
  skimFacets: SkimFacetTag[];
  skimCounts: Partial<Record<SkimFacetKind, number>>;
  citeseeBadges: Record<string, unknown>;
}

const EMPTY_FLOW_CACHE: SectionFlowCache = {
  symbols: [],
  dagsBySpan: {},
  bridge: null,
  skimFacets: [],
  skimCounts: {},
  citeseeBadges: {},
};

function normalizeDepNode(raw: Record<string, unknown>): PathDependencyNode {
  const primaryRaw = (raw.primarySection ?? raw.primary_section ?? null) as Record<string, unknown> | null;
  return {
    learningObjectId: String(raw.learningObjectId ?? raw.learning_object_id ?? ""),
    title: typeof raw.title === "string" ? raw.title : undefined,
    readiness:
      raw.readiness === "demonstrated" || raw.readiness === "in_progress" || raw.readiness === "untested"
        ? raw.readiness
        : undefined,
    primarySection: primaryRaw
      ? {
          extractionId: String(primaryRaw.extractionId ?? primaryRaw.extraction_id ?? ""),
          sectionId: String(primaryRaw.sectionId ?? primaryRaw.section_id ?? ""),
          reason: typeof primaryRaw.reason === "string" ? primaryRaw.reason : undefined,
        }
      : null,
  };
}

function normalizeDependencyTrace(raw: Record<string, unknown>): PathDependencyTrace {
  const upRaw = (raw.upstreamBlockers ?? raw.upstream_blockers ?? []) as Array<Record<string, unknown>>;
  const downRaw = (raw.downstreamUnlocks ?? raw.downstream_unlocks ?? []) as Array<Record<string, unknown>>;
  const satRaw = (raw.upstreamSatisfied ?? raw.upstream_satisfied ?? []) as unknown[];
  return {
    upstreamBlockers: Array.isArray(upRaw) ? upRaw.map(normalizeDepNode).filter((n) => Boolean(n.learningObjectId)) : [],
    upstreamSatisfied: Array.isArray(satRaw) ? satRaw.map(String) : [],
    downstreamUnlocks: Array.isArray(downRaw) ? downRaw.map(normalizeDepNode).filter((n) => Boolean(n.learningObjectId)) : [],
  };
}

function normalizePassState(raw: Record<string, unknown>): PathSectionPassInfo {
  const currentRaw = Number(raw.currentPass ?? raw.current_pass ?? 1);
  const currentPass: 1 | 2 = currentRaw === 2 ? 2 : 1;
  return {
    currentPass,
    pass2Eligible: Boolean(raw.pass2Eligible ?? raw.pass2_eligible ?? false),
    pass2Reason: typeof (raw.pass2Reason ?? raw.pass2_reason) === "string" ? String(raw.pass2Reason ?? raw.pass2_reason) : undefined,
    preQuestions: Array.isArray(raw.preQuestions ?? raw.pre_questions)
      ? ((raw.preQuestions ?? raw.pre_questions) as unknown[]).map(String)
      : undefined,
    nextPassEligibleAt:
      typeof (raw.nextPassEligibleAt ?? raw.next_pass_eligible_at) === "string"
        ? String(raw.nextPassEligibleAt ?? raw.next_pass_eligible_at)
        : null,
    connectWithSection:
      typeof (raw.connectWithSection ?? raw.connect_with_section) === "string"
        ? String(raw.connectWithSection ?? raw.connect_with_section)
        : null,
    contrastPrompt:
      typeof (raw.contrastPrompt ?? raw.contrast_prompt) === "string"
        ? String(raw.contrastPrompt ?? raw.contrast_prompt)
        : null,
  };
}

function normalizeSymbolEntry(raw: Record<string, unknown>): SymbolGlossEntry {
  return {
    defId: typeof (raw.defId ?? raw.def_id) === "string" ? String(raw.defId ?? raw.def_id) : undefined,
    symbolLatex: String(raw.symbolLatex ?? raw.symbol_latex ?? raw.symbol ?? ""),
    normalizedKey: typeof (raw.normalizedKey ?? raw.normalized_key) === "string" ? String(raw.normalizedKey ?? raw.normalized_key) : undefined,
    shortGloss: String(raw.shortGloss ?? raw.short_gloss ?? ""),
    conventionNote: typeof (raw.conventionNote ?? raw.convention_note) === "string" ? String(raw.conventionNote ?? raw.convention_note) : null,
    definingSpanId: String(raw.definingSpanId ?? raw.defining_span_id ?? ""),
    definingEqLabel: typeof (raw.definingEqLabel ?? raw.defining_eq_label) === "string" ? String(raw.definingEqLabel ?? raw.defining_eq_label) : null,
    learningObjectId: typeof (raw.learningObjectId ?? raw.learning_object_id) === "string" ? String(raw.learningObjectId ?? raw.learning_object_id) : null,
    readiness:
      raw.readiness === "demonstrated" || raw.readiness === "in_progress" || raw.readiness === "unread" || raw.readiness === "veiled"
        ? raw.readiness
        : "unread",
    veiled: Boolean(raw.veiled),
    hasFormulaDag: Boolean(raw.hasFormulaDag ?? raw.has_formula_dag),
  };
}

function normalizeSkimFacetTag(raw: Record<string, unknown>): SkimFacetTag | null {
  const facet = String(raw.facet ?? raw.kind ?? "");
  if (
    facet !== "definition" &&
    facet !== "core_claim" &&
    facet !== "assumption" &&
    facet !== "limit_or_counterexample"
  ) {
    return null;
  }
  const spanId = String(raw.spanId ?? raw.span_id ?? "");
  if (!spanId) return null;
  return {
    spanId,
    facet,
    confidence: typeof raw.confidence === "number" ? raw.confidence : undefined,
    excerpt: typeof raw.excerpt === "string" ? raw.excerpt : undefined,
    veiled: Boolean(raw.veiled),
  };
}

function normalizeBridge(raw: Record<string, unknown>): PaperWeaverBridgeData | null {
  const bridgeMd = String(raw.bridgeMd ?? raw.bridge_md ?? "").trim();
  if (!bridgeMd) return null;
  const rawConcepts = (raw.citedConcepts ?? raw.cited_concepts ?? []) as Array<Record<string, unknown>>;
  const citedConcepts: BridgeConceptRef[] = Array.isArray(rawConcepts)
    ? rawConcepts.map((c) => ({
        loId: String(c.loId ?? c.lo_id ?? ""),
        title: String(c.title ?? ""),
        dot: typeof c.dot === "string" ? c.dot : undefined,
        extractionId: typeof (c.extractionId ?? c.extraction_id) === "string" ? String(c.extractionId ?? c.extraction_id) : null,
        spanId: typeof (c.spanId ?? c.span_id) === "string" ? String(c.spanId ?? c.span_id) : null,
        sectionLabel: typeof (c.sectionLabel ?? c.section_label) === "string" ? String(c.sectionLabel ?? c.section_label) : null,
        veiled: Boolean(c.veiled),
      })).filter((c) => Boolean(c.loId))
    : [];
  return {
    sectionId: typeof (raw.sectionId ?? raw.section_id) === "string" ? String(raw.sectionId ?? raw.section_id) : undefined,
    bridgeMd,
    citedConcepts,
    veiled: Boolean(raw.veiled),
  };
}

function normalizeFluidPeek(raw: Record<string, unknown>, fallbackExtractionId: string): FluidPeekData {
  const provRaw = (raw.provenance ?? null) as Record<string, unknown> | null;
  const statusRaw = String(provRaw?.status ?? (raw.veiled ? "veiled" : "unread"));
  const status =
    statusRaw === "demonstrated" || statusRaw === "in_progress" || statusRaw === "unread" || statusRaw === "veiled"
      ? statusRaw
      : "unread";
  return {
    extractionId: String(raw.extractionId ?? raw.extraction_id ?? fallbackExtractionId),
    spanId: typeof (raw.spanId ?? raw.span_id ?? raw.targetSpanId ?? raw.target_span_id) === "string"
      ? String(raw.spanId ?? raw.span_id ?? raw.targetSpanId ?? raw.target_span_id)
      : null,
    targetRef: typeof (raw.targetRef ?? raw.target_ref) === "string" ? String(raw.targetRef ?? raw.target_ref) : null,
    title: String(raw.title ?? raw.label ?? "Excerpt"),
    excerptMd: String(raw.excerptMd ?? raw.excerpt_md ?? raw.bodyMd ?? raw.body_md ?? ""),
    veiled: Boolean(raw.veiled),
    message: typeof raw.message === "string" ? raw.message : null,
    provenance: provRaw
      ? {
          status,
          dot: typeof provRaw.dot === "string" ? provRaw.dot : status === "demonstrated" ? "●" : status === "in_progress" ? "◌" : "○",
          seen: typeof provRaw.seen === "boolean" ? provRaw.seen : undefined,
          loId: typeof (provRaw.loId ?? provRaw.lo_id) === "string" ? String(provRaw.loId ?? provRaw.lo_id) : null,
        }
      : undefined,
  };
}

function isNotationAskQuestion(question: string): boolean {
  return /\b(symbol|notation|stand\s+for|what\s+is\s+[a-z\\]|mean\s+in\s+this\s+equation|subscript|superscript)\b/i.test(question);
}

export function useWb3Desk({
  deskId,
  goalId,
  getGoalId,
  timers,
  mintId,
  toast,
  wb3Api: customApi,
  whisperStorage,
  ensureRunningPad,
  commitPadOps,
  reloadPad,
  openPassage,
  askCompanionWithPrompt,
  focusWindow,
  ensurePathOpen,
}: UseWb3DeskOptions) {
  const client = useMemo<Wb3DeskApi>(() => customApi ?? liveWb3Api(), [customApi]);
  const goalIdRef = useRef<string | null>(goalId);
  goalIdRef.current = goalId;
  const getGoalIdRef = useRef(getGoalId);
  getGoalIdRef.current = getGoalId;
  const resolveGoalId = useCallback(() => getGoalIdRef.current?.() ?? goalIdRef.current, []);

  // -- 1. Desk posture (Syllabus vs Quest) ----------------------------------------------------------
  const [posturesByDesk, setPosturesByDesk] = useState<Record<string, DeskPosture>>({});
  const posture: DeskPosture = deskId ? (posturesByDesk[deskId] ?? "syllabus") : "syllabus";

  const setPosture = useCallback(
    (next: DeskPosture) => {
      if (deskId) {
        setPosturesByDesk((prev) => ({ ...prev, [deskId]: next }));
        if (client.deskSetPosture) {
          void client.deskSetPosture({ deskId, posture: next }).catch(() => undefined);
        }
      }
      const activeGoalId = resolveGoalId();
      if (activeGoalId && client.goalSetPosture) {
        void client.goalSetPosture({ goalId: activeGoalId, posture: next }).catch(() => undefined);
      }
    },
    [client, deskId, resolveGoalId],
  );

  // -- 2. PathView non-modal rail vs full mode, dependency trace & Timeful Pass 1/2 -----------------
  // Defaults to "full" so `p` preserves existing modal dialog behavior; `shift+p` toggles "rail" <-> "full".
  const [pathMode, setPathMode] = useState<PathViewMode>("full");
  const pathModeRef = useRef<PathViewMode>(pathMode);
  pathModeRef.current = pathMode;

  const togglePathMode = useCallback(() => {
    setPathMode((prev) => {
      const next: PathViewMode = prev === "rail" ? "full" : "rail";
      pathModeRef.current = next;
      return next;
    });
  }, []);

  const handlePathExpandAction = useCallback(
    (pathCurrentlyOpen: boolean): boolean => {
      if (!pathCurrentlyOpen) {
        const opened = ensurePathOpen?.() ?? false;
        if (!opened) return false;
        setPathMode("rail");
        pathModeRef.current = "rail";
        return true;
      }
      togglePathMode();
      return true;
    },
    [ensurePathOpen, togglePathMode],
  );

  const [dependencyTrace, setDependencyTrace] = useState<Record<string, PathDependencyTrace>>({});
  const requestDependencyTrace = useCallback(
    (targetLoId: string, _direction: TraceDirection) => {
      const activeGoalId = resolveGoalId();
      if (!activeGoalId || !client.pathDependencyTrace) return;
      void client
        .pathDependencyTrace({ goalId: activeGoalId, targetLoId })
        .then((res) => {
          if (!res) return;
          const normalized = normalizeDependencyTrace(res);
          setDependencyTrace((prev) => ({ ...prev, [targetLoId]: normalized }));
        })
        .catch(() => undefined);
    },
    [client, resolveGoalId],
  );

  const [passInfo, setPassInfo] = useState<Record<string, PathSectionPassInfo>>({});
  const loadPassState = useCallback(
    (extractionId: string, sectionId: string) => {
      if (!client.pathPassState || !extractionId || !sectionId) return;
      const key = `${extractionId}/${sectionId}`;
      void client
        .pathPassState({ extractionId, sectionId, goalId: resolveGoalId() })
        .then((res) => {
          if (!res) return;
          setPassInfo((prev) => ({ ...prev, [key]: normalizePassState(res) }));
        })
        .catch(() => undefined);
    },
    [client, resolveGoalId],
  );

  const completePass1 = useCallback(
    (extractionId: string, sectionId: string) => {
      if (!client.pathCompletePass1) return;
      void client
        .pathCompletePass1({ extractionId, sectionId, goalId: resolveGoalId() })
        .then((res) => {
          const key = `${extractionId}/${sectionId}`;
          if (res) {
            setPassInfo((prev) => ({ ...prev, [key]: normalizePassState(res) }));
          } else {
            loadPassState(extractionId, sectionId);
          }
          toast("Pass 1 complete · Pass 2 contrast unlocks after spacing.");
        })
        .catch(() => undefined);
    },
    [client, loadPassState, resolveGoalId, toast],
  );

  const openPass2 = useCallback(
    (extractionId: string, sectionId: string) => {
      const info = passInfo[`${extractionId}/${sectionId}`];
      openPassage?.({ extractionId, spanId: null });
      toast(info?.contrastPrompt ? `Pass 2 · ${info.contrastPrompt}` : "Opened section for Pass 2 synthesis.");
    },
    [openPassage, passInfo, toast],
  );

  // -- 3. Stacked Detour Spines ---------------------------------------------------------------------
  const [spines, setSpines] = useState<StackedSpineItem[]>([]);

  const pushDetourSpine = useCallback((spine: StackedSpineItem) => {
    setSpines((prev) => {
      const filtered = prev.filter((item) => item.windowId !== spine.windowId);
      return [...filtered, spine];
    });
  }, []);

  const selectDetourSpine = useCallback(
    (windowId: string) => {
      let targetAnchor: string | null | undefined = null;
      setSpines((prev) => {
        const idx = prev.findIndex((item) => item.windowId === windowId);
        if (idx < 0) return prev;
        targetAnchor = prev[idx].scrollAnchor ?? null;
        return prev.slice(0, idx);
      });
      focusWindow?.(windowId, targetAnchor);
    },
    [focusWindow],
  );

  const pruneSpines = useCallback((validWindowIds: ReadonlySet<string>) => {
    setSpines((prev) => {
      const next = prev.filter((item) => validWindowIds.has(item.windowId));
      return next.length === prev.length ? prev : next;
    });
  }, []);

  // -- 4. Cross-Source Clip Accumulator (`a`) -------------------------------------------------------
  const [stagedClips, setStagedClips] = useState<StagedClip[]>([]);

  const stageClip = useCallback(
    (clip: Omit<StagedClip, "clipId">) => {
      const cleanedQuote = clip.quote.trim();
      if (!cleanedQuote) {
        toast("Select text in a source window, then press a to stage a clip.");
        return false;
      }
      setStagedClips((prev) => {
        const dup = prev.some(
          (c) => c.extractionId === clip.extractionId && c.spanId === clip.spanId && c.quote === cleanedQuote,
        );
        if (dup) return prev;
        const next = [...prev, { ...clip, quote: cleanedQuote, clipId: mintId("clip") }];
        toast(`${next.length} ${next.length === 1 ? "clip" : "clips"} staged`);
        return next;
      });
      return true;
    },
    [mintId, toast],
  );

  const removeClip = useCallback((clipId: string) => {
    setStagedClips((prev) => prev.filter((c) => c.clipId !== clipId));
  }, []);

  const clearClips = useCallback(() => {
    setStagedClips([]);
  }, []);

  const dropClipsAsCompareTable = useCallback(
    async (clips: StagedClip[]) => {
      if (clips.length === 0) return;
      const target = await ensureRunningPad();
      if (!target) {
        toast("Open a running pad on this desk to drop clips.");
        return;
      }
      const sourceCols = new Map<string, { col_id: string; kind: "source"; title: string; extraction_id: string; source_id?: string | null }>();
      for (const clip of clips) {
        if (!sourceCols.has(clip.extractionId)) {
          sourceCols.set(clip.extractionId, {
            col_id: `src_${sourceCols.size + 1}`,
            kind: "source",
            title: clip.sourceTitle,
            extraction_id: clip.extractionId,
            source_id: clip.sourceId ?? null,
          });
        }
      }
      const columns = [
        ...sourceCols.values(),
        { col_id: "you", kind: "learner", title: "You" },
      ];
      const rows = clips.map((clip, index) => {
        const col = sourceCols.get(clip.extractionId)!;
        return {
          row_id: `row_${index + 1}`,
          prompt: `Clip ${index + 1} (${clip.sourceTitle})`,
          prompt_provenance: "source",
          cells: {
            [col.col_id]: {
              body_md: clip.quote,
              provenance: "source",
              extraction_id: clip.extractionId,
              span_id: clip.spanId,
              source_id: clip.sourceId ?? null,
            },
            you: {
              body_md: "",
              provenance: "learner",
            },
          },
        };
      });

      if (client.padCompareTableCreateFromCompare) {
        try {
          await client.padCompareTableCreateFromCompare({
            padId: target.padId,
            blockId: mintId("blk"),
            versionId: mintId("ver"),
            positionKey: target.nextPositionKey(),
            title: `Comparison (${clips.length} clips)`,
            columns,
            rows,
          });
          await reloadPad?.(target.padId);
          setStagedClips([]);
          toast(`Dropped ${clips.length} clips as a comparison table.`);
          return;
        } catch {
          // Fall back to local pad commit below if RPC unavailable.
        }
      }
      const blockId = mintId("blk");
      const ok = commitPadOps(target.padId, [
        {
          op: "insert_block",
          blockId,
          versionId: mintId("ver"),
          kind: "compare_table" as PadOpDto extends { op: "insert_block"; kind: infer K } ? K : never,
          provenance: "source",
          positionKey: target.nextPositionKey(),
          day: localDay(),
          bodyMd: `Comparison (${clips.length} clips)`,
          payload: { title: `Comparison (${clips.length} clips)`, columns, rows },
        },
      ]);
      if (ok) {
        setStagedClips([]);
        toast(`Dropped ${clips.length} clips as a comparison table.`);
      }
    },
    [client, commitPadOps, ensureRunningPad, mintId, reloadPad, toast],
  );

  const dropClipsAsQuotes = useCallback(
    async (clips: StagedClip[]) => {
      if (clips.length === 0) return;
      const target = await ensureRunningPad();
      if (!target) {
        toast("Open a running pad on this desk to drop clips.");
        return;
      }
      const ops: PadOpDto[] = [];
      for (const clip of clips) {
        const blockId = mintId("blk");
        ops.push({
          op: "insert_block",
          blockId,
          versionId: mintId("ver"),
          kind: "source_quote",
          provenance: "source",
          positionKey: target.nextPositionKey(),
          day: localDay(),
          bodyMd: clip.quote,
          payload: {
            source_title: clip.sourceTitle,
            extraction_id: clip.extractionId,
            span_id: clip.spanId,
            ...(clip.page != null ? { page: clip.page } : {}),
          },
        });
        ops.push({
          op: "link_anchor",
          blockId,
          extractionId: clip.extractionId,
          spanId: clip.spanId,
          eventId: mintId("lnk"),
          expectedAnchorHead: null,
        });
      }
      if (commitPadOps(target.padId, ops)) {
        setStagedClips([]);
        toast(`Dropped ${clips.length} ${clips.length === 1 ? "quote" : "quotes"} into running pad.`);
      }
    },
    [commitPadOps, ensureRunningPad, mintId, toast],
  );

  // -- 5. Ephemeral Sandbox Popover (`alt+shift+x`) -------------------------------------------------
  const [sandboxOpen, setSandboxOpen] = useState(false);
  const toggleSandbox = useCallback(() => setSandboxOpen((open) => !open), []);
  const closeSandbox = useCallback(() => setSandboxOpen(false), []);

  const evalSandbox = useCallback(
    async (code: string): Promise<SandboxEvalResult> => {
      if (!client.notebookSandboxEval) {
        return {
          ok: false,
          stdout: "",
          stderr: "",
          error: "Sandbox evaluation is unavailable.",
        };
      }
      const raw = await client.notebookSandboxEval({ code });
      return {
        ok: Boolean(raw.ok),
        stdout: typeof raw.stdout === "string" ? raw.stdout : "",
        stderr: typeof raw.stderr === "string" ? raw.stderr : "",
        resultRepr: typeof (raw.resultRepr ?? raw.result_repr) === "string" ? String(raw.resultRepr ?? raw.result_repr) : null,
        variables: raw.variables && typeof raw.variables === "object" ? (raw.variables as Record<string, string>) : undefined,
        error: typeof raw.error === "string" ? raw.error : null,
        elapsedMs: typeof (raw.elapsedMs ?? raw.elapsed_ms) === "number" ? Number(raw.elapsedMs ?? raw.elapsed_ms) : undefined,
      };
    },
    [client],
  );

  const keepSandboxInPad = useCallback(
    async (code: string, summary: string) => {
      const target = await ensureRunningPad();
      if (!target) {
        toast("Open a running pad to keep this sandbox cell.");
        return;
      }
      const blockId = mintId("blk");
      const ok = commitPadOps(target.padId, [
        {
          op: "insert_block",
          blockId,
          versionId: mintId("ver"),
          kind: "cell",
          provenance: "learner",
          positionKey: target.nextPositionKey(),
          day: localDay(),
          bodyMd: code,
          payload: {
            code,
            summary,
            origin: "ephemeral_sandbox",
          },
        },
      ]);
      if (ok) {
        setSandboxOpen(false);
        toast("Kept sandbox cell in running pad.");
      }
    },
    [commitPadOps, ensureRunningPad, mintId, toast],
  );

  // -- 6. Salience Clicker (`*`) & Spoken Explain-Back (`v`) ----------------------------------------
  const dropSalienceMark = useCallback(
    (active: ActiveSourceSnapshot | null): boolean => {
      if (!active || !active.spanId) {
        toast("Focus a source window to drop a salience mark (*).");
        return true;
      }
      if (client.padSalienceDrop) {
        void client
          .padSalienceDrop({
            sourceId: active.sourceId,
            extractionId: active.extractionId,
            spanId: active.spanId,
            quote: active.quote ?? "",
            deskId,
            ...(active.videoTimestamp != null ? { videoTimestamp: active.videoTimestamp } : {}),
            clientIdempotencyKey: mintId("sal"),
          })
          .catch(() => undefined);
      }
      toast("★ Salience mark dropped");
      return true;
    },
    [client, deskId, mintId, toast],
  );

  const [spokenRecording, setSpokenRecording] = useState(false);
  const toggleSpokenExplainBack = useCallback(
    (active: ActiveSourceSnapshot | null): boolean => {
      if (!spokenRecording) {
        setSpokenRecording(true);
        toast("🎙 Recording spoken explain-back · press v again to finish");
        return true;
      }
      setSpokenRecording(false);
      void (async () => {
        const target = await ensureRunningPad();
        if (!target) {
          toast("Spoken explain-back stopped (no running pad available).");
          return;
        }
        const anchor = active?.spanId
          ? { extraction_id: active.extractionId, span_id: active.spanId }
          : undefined;
        if (client.padSpokenTranscribe) {
          try {
            await client.padSpokenTranscribe({
              padId: target.padId,
              blockId: mintId("blk"),
              versionId: mintId("ver"),
              positionKey: target.nextPositionKey(),
              transcriptHint: active?.quote ? `Explain-back on: ${active.quote.slice(0, 120)}` : "",
              ...(anchor ? { anchor } : {}),
            });
            await reloadPad?.(target.padId);
            toast("🎙 Spoken explain-back saved to running pad.");
            return;
          } catch {
            // Fall through to local spoken block commit.
          }
        }
        commitPadOps(target.padId, [
          {
            op: "insert_block",
            blockId: mintId("blk"),
            versionId: mintId("ver"),
            kind: "spoken" as PadOpDto extends { op: "insert_block"; kind: infer K } ? K : never,
            provenance: "spoken_transcription" as PadOpDto extends { op: "insert_block"; provenance: infer P } ? P : never,
            positionKey: target.nextPositionKey(),
            day: localDay(),
            bodyMd: "",
            payload: { ...(anchor ? { anchor } : {}), duration_seconds: 0 },
          },
        ]);
        toast("🎙 Spoken explain-back added to running pad.");
      })();
      return true;
    },
    [client, commitPadOps, ensureRunningPad, mintId, reloadPad, spokenRecording, toast],
  );

  // -- 7. Scott Jenson Just-in-Time Mechanic Whispers -----------------------------------------------
  const whisperDetector = useMemo(
    () => new WhisperDetector({ storage: whisperStorage }),
    [whisperStorage],
  );
  const [activeWhisper, setActiveWhisper] = useState<MechanicWhisper | null>(null);
  const whisperTimer = useRef<unknown>(null);

  const showWhisper = useCallback(
    (whisper: MechanicWhisper | null) => {
      if (!whisper) return;
      setActiveWhisper(whisper);
      if (whisperTimer.current !== null) timers.clear(whisperTimer.current);
      whisperTimer.current = timers.set(() => {
        whisperTimer.current = null;
        whisperDetector.dismiss(whisper.id);
        setActiveWhisper((curr) => (curr?.id === whisper.id ? null : curr));
      }, whisper.autoDismissMs);
    },
    [timers, whisperDetector],
  );

  useEffect(() => () => {
    if (whisperTimer.current !== null) timers.clear(whisperTimer.current);
  }, [timers]);

  const dismissWhisper = useCallback(() => {
    if (whisperTimer.current !== null) {
      timers.clear(whisperTimer.current);
      whisperTimer.current = null;
    }
    setActiveWhisper((curr) => {
      if (curr) whisperDetector.dismiss(curr.id);
      return null;
    });
  }, [timers, whisperDetector]);

  const markWhisperAdopted = useCallback(
    (id: WhisperId) => {
      whisperDetector.markAdopted(id, timers.now());
      setActiveWhisper((curr) => (curr?.id === id ? null : curr));
    },
    [timers, whisperDetector],
  );

  const recordSlotSwitch = useCallback(
    (fromWindowId: string, toWindowId: string) => {
      showWhisper(whisperDetector.recordSlotSwitch(fromWindowId, toWindowId, timers.now()));
    },
    [showWhisper, timers, whisperDetector],
  );

  const recordScrollBack = useCallback(
    (targetKey: string, viewportsMoved: number) => {
      showWhisper(whisperDetector.recordScrollBack(targetKey, viewportsMoved, timers.now()));
    },
    [showWhisper, timers, whisperDetector],
  );

  const recordCompanionAsk = useCallback(
    (question: string) => {
      if (isNotationAskQuestion(question)) {
        showWhisper(whisperDetector.recordNotationAsk(timers.now()));
      }
    },
    [showWhisper, timers, whisperDetector],
  );

  // -- 8. deskEventBus subscriptions & Companion context helpers ------------------------------------
  const [elasticHighlight, setElasticHighlight] = useState<ElasticHighlightPayload | null>(null);
  const [hunchEnabledByDesk, setHunchEnabledByDesk] = useState<Record<string, boolean>>({});
  const hunchEnabled = deskId ? (hunchEnabledByDesk[deskId] ?? true) : true;
  const setHunchEnabled = useCallback(
    (next: boolean) => {
      if (!deskId) return;
      setHunchEnabledByDesk((prev) => ({ ...prev, [deskId]: next }));
    },
    [deskId],
  );

  useEffect(() => {
    const offHighlight = deskEventBus.on("elastic:highlight", (payload) => {
      setElasticHighlight(payload);
    });
    const offClear = deskEventBus.on("elastic:clear", () => {
      setElasticHighlight(null);
    });
    const offSymbol = deskEventBus.on("flow:symbolLookup", () => {
      markWhisperAdopted("repeated_notation_ask");
    });
    const offPin = deskEventBus.on("flow:pinChange", (payload) => {
      if (payload.pinnedSpanIds.length > 0) {
        markWhisperAdopted("repeated_scroll_back");
      }
    });
    return () => {
      offHighlight();
      offClear();
      offSymbol();
      offPin();
    };
  }, [markWhisperAdopted]);

  const getCompanionContext = useCallback((extractionId?: string): { pinnedSpanIds: string[]; recentSymbolLookups: string[] } => {
    const pinnedSpanIds = deskEventBus.getActivePins(extractionId);
    const recentSymbolLookups = deskEventBus
      .getRecentSymbolLookups()
      .map((entry) => entry.symbolLatex || entry.normalizedKey || "")
      .filter(Boolean);
    return { pinnedSpanIds, recentSymbolLookups };
  }, []);

  // -- 9. In-Text Flow Instruments & FormulaDAG state per extraction --------------------------------
  const [flowCache, setFlowCache] = useState<Record<string, SectionFlowCache>>({});
  const [pinsByExtraction, setPinsByExtraction] = useState<Record<string, PinnedExcerpt[]>>({});
  const [skimEnabledByExtraction, setSkimEnabledByExtraction] = useState<Record<string, boolean>>({});
  const skimEnabledRef = useRef<Record<string, boolean>>(skimEnabledByExtraction);
  skimEnabledRef.current = skimEnabledByExtraction;
  const [activeSkimFacets, setActiveSkimFacets] = useState<Set<SkimFacetKind>>(() => new Set(ALL_SKIM_FACETS));
  const [activeGlossByExtraction, setActiveGlossByExtraction] = useState<Record<string, { spanId: string; entry: SymbolGlossEntry } | null>>({});
  const [openDagsByExtraction, setOpenDagsByExtraction] = useState<Record<string, Record<string, FormulaDagPayload>>>({});
  const [activePeekByExtraction, setActivePeekByExtraction] = useState<Record<string, { anchorSpanId: string; peek: FluidPeekData } | null>>({});
  const [checkpointByExtraction, setCheckpointByExtraction] = useState<Record<string, { sectionId: string; sectionTitle?: string | null; endSpanId: string } | null>>({});

  const pinExcerpt = useCallback((extractionId: string, excerpt: PinnedExcerpt) => {
    setPinsByExtraction((prev) => {
      const list = prev[extractionId] ?? [];
      const deduped = list.filter((p) => p.spanId !== excerpt.spanId);
      const next = [...deduped, excerpt].slice(-MAX_PINNED_EXCERPTS);
      deskEventBus.emit("flow:pinChange", { extractionId, pinnedSpanIds: next.map((p) => p.spanId) });
      return { ...prev, [extractionId]: next };
    });
  }, []);

  const unpinExcerpt = useCallback((extractionId: string, spanId: string) => {
    setPinsByExtraction((prev) => {
      const next = (prev[extractionId] ?? []).filter((p) => p.spanId !== spanId);
      deskEventBus.emit("flow:pinChange", { extractionId, pinnedSpanIds: next.map((p) => p.spanId) });
      return { ...prev, [extractionId]: next };
    });
  }, []);

  const loadSectionFlow = useCallback(
    async (extractionId: string, sectionId: string) => {
      if (!extractionId || !sectionId) return;
      const updates: Partial<SectionFlowCache> = {};

      if (client.sourceFlowGetSymbols) {
        try {
          let symRes = await client.sourceFlowGetSymbols({ extractionId, sectionId });
          if (symRes && symRes.cached === false && client.sourceFlowEnsureSymbols) {
            const job = await client.sourceFlowEnsureSymbols({ extractionId, sectionId });
            if (job?.done && job.result && typeof job.result === "object") {
              symRes = job.result as Record<string, unknown>;
            }
          }
          if (symRes) {
            const rawSymbols = (symRes.symbols ?? []) as Array<Record<string, unknown>>;
            updates.symbols = Array.isArray(rawSymbols) ? rawSymbols.map(normalizeSymbolEntry) : [];
            const rawDags = (symRes.dags ?? symRes.formula_dags ?? []) as Array<Record<string, unknown>>;
            const dagsBySpan: Record<string, FormulaDagPayload> = {};
            if (Array.isArray(rawDags)) {
              for (const d of rawDags) {
                const spanKey = String(d.rootSpanId ?? d.root_span_id ?? d.spanId ?? d.span_id ?? "");
                if (spanKey) dagsBySpan[spanKey] = d as unknown as FormulaDagPayload;
              }
            }
            updates.dagsBySpan = dagsBySpan;
          }
        } catch {
          // Optional flow call never interrupts reading.
        }
      }

      if (client.sourceFlowSectionBridge) {
        try {
          const bridgeRes = await client.sourceFlowSectionBridge({ extractionId, sectionId });
          if (bridgeRes) {
            updates.bridge = normalizeBridge(bridgeRes);
          }
        } catch {
          // ignore
        }
      }

      if (client.sourceFlowCiteseeBadges) {
        try {
          const badgeRes = await client.sourceFlowCiteseeBadges({ extractionId, sectionId });
          if (badgeRes) {
            updates.citeseeBadges = badgeRes;
          }
        } catch {
          // ignore
        }
      }

      if (Object.keys(updates).length > 0) {
        setFlowCache((prev) => ({
          ...prev,
          [extractionId]: { ...(prev[extractionId] ?? EMPTY_FLOW_CACHE), ...updates },
        }));
      }
    },
    [client],
  );

  const toggleSkimMode = useCallback(
    (extractionId: string | null, sectionId?: string | null): boolean => {
      if (!extractionId) {
        toast("Focus a source window to toggle skim highlights (s).");
        return false;
      }
      const nextOn = !skimEnabledRef.current[extractionId];
      skimEnabledRef.current = { ...skimEnabledRef.current, [extractionId]: nextOn };
      setSkimEnabledByExtraction((prev) => ({ ...prev, [extractionId]: nextOn }));
      if (nextOn && client.sourceFlowSkimFacets) {
        const sec = sectionId || extractionId;
        void client
          .sourceFlowSkimFacets({ extractionId, sectionId: sec })
          .then((res) => {
            if (!res) return;
            const rawTags = (res.facets ?? res.tags ?? []) as Array<Record<string, unknown>>;
            const tags = Array.isArray(rawTags)
              ? rawTags.map(normalizeSkimFacetTag).filter((t): t is SkimFacetTag => t !== null)
              : [];
            const counts: Partial<Record<SkimFacetKind, number>> = {};
            for (const tag of tags) counts[tag.facet] = (counts[tag.facet] ?? 0) + 1;
            setFlowCache((prev) => ({
              ...prev,
              [extractionId]: {
                ...(prev[extractionId] ?? EMPTY_FLOW_CACHE),
                skimFacets: tags,
                skimCounts: counts,
              },
            }));
          })
          .catch(() => undefined);
      }
      return true;
    },
    [client, toast],
  );

  const toggleSkimFacet = useCallback((facet: SkimFacetKind) => {
    setActiveSkimFacets((prev) => {
      const next = new Set(prev);
      if (next.has(facet)) next.delete(facet);
      else next.add(facet);
      return next;
    });
  }, []);

  const openFluidPeek = useCallback(
    async (
      extractionId: string,
      anchorSpanId: string,
      target: { targetSpanId?: string; targetRef?: string; loId?: string },
    ) => {
      if (!client.sourceFlowFluidPeek) return;
      try {
        const raw = await client.sourceFlowFluidPeek({
          extractionId,
          ...(target.targetSpanId ? { targetSpanId: target.targetSpanId } : {}),
          ...(target.targetRef ? { targetRef: target.targetRef } : {}),
          ...(target.loId ? { loId: target.loId } : {}),
        });
        if (!raw) return;
        const peek = normalizeFluidPeek(raw, extractionId);
        setActivePeekByExtraction((prev) => ({
          ...prev,
          [extractionId]: { anchorSpanId, peek },
        }));
      } catch {
        // ignore
      }
    },
    [client],
  );

  const openSymbolGloss = useCallback((extractionId: string, spanId: string, entry: SymbolGlossEntry) => {
    setActiveGlossByExtraction((prev) => ({
      ...prev,
      [extractionId]: { spanId, entry },
    }));
  }, []);

  const openFormulaDag = useCallback((extractionId: string, spanId: string, dag: FormulaDagPayload) => {
    setOpenDagsByExtraction((prev) => ({
      ...prev,
      [extractionId]: { ...(prev[extractionId] ?? {}), [spanId]: dag },
    }));
  }, []);

  const saveCheckpointSynthesis = useCallback(
    async (extractionId: string, payload: { sectionId: string; text: string }) => {
      const cleaned = payload.text.trim();
      if (!cleaned) return;
      const target = await ensureRunningPad();
      if (!target) {
        toast("Open a running pad to save your section synthesis.");
        return;
      }
      const ok = commitPadOps(target.padId, [
        {
          op: "insert_block",
          blockId: mintId("blk"),
          versionId: mintId("ver"),
          kind: "text",
          provenance: "learner",
          positionKey: target.nextPositionKey(),
          day: localDay(),
          bodyMd: cleaned,
          payload: {
            checkpoint_synthesis: true,
            section_id: payload.sectionId,
            extraction_id: extractionId,
          },
        },
      ]);
      if (ok) {
        setCheckpointByExtraction((prev) => ({ ...prev, [extractionId]: null }));
        toast("Saved section synthesis to running pad.");
      }
    },
    [commitPadOps, ensureRunningPad, mintId, toast],
  );

  const flowPropsFor = useCallback(
    (extractionId: string): SourceFlowProps => {
      const cached = flowCache[extractionId] ?? EMPTY_FLOW_CACHE;
      const pins = pinsByExtraction[extractionId] ?? [];
      const skimEnabled = Boolean(skimEnabledByExtraction[extractionId]);
      const activeSymbolGloss = activeGlossByExtraction[extractionId] ?? null;
      const openFormulaDags = openDagsByExtraction[extractionId];
      const activeFluidPeek = activePeekByExtraction[extractionId] ?? null;
      const checkpointSection = checkpointByExtraction[extractionId] ?? null;

      return {
        pins,
        onUnpin: (spanId) => unpinExcerpt(extractionId, spanId),
        bridge: cached.bridge,
        onBridgeConceptClick: (concept) => {
          if (concept.extractionId && concept.spanId) {
            void openFluidPeek(extractionId, concept.spanId, {
              targetSpanId: concept.spanId,
              loId: concept.loId,
            });
          }
        },
        skimEnabled,
        skimFacets: cached.skimFacets,
        skimCounts: cached.skimCounts,
        activeSkimFacets,
        onToggleSkimFacet: toggleSkimFacet,
        onExitSkim: () => setSkimEnabledByExtraction((prev) => ({ ...prev, [extractionId]: false })),
        activeSymbolGloss,
        onOpenDag: (entry) => {
          const dag = cached.dagsBySpan[entry.definingSpanId];
          if (dag) {
            openFormulaDag(extractionId, entry.definingSpanId, dag);
          }
        },
        onCloseSymbolGloss: () => setActiveGlossByExtraction((prev) => ({ ...prev, [extractionId]: null })),
        openFormulaDags,
        onPeekDagNode: (_nodeId: string, node: FormulaDagNodeSpec) => {
          const targetSpan = node.definingSpanId ?? node.defining_span_id ?? null;
          if (targetSpan) {
            void openFluidPeek(extractionId, targetSpan, {
              targetSpanId: targetSpan,
              loId: node.loId ?? node.lo_id ?? undefined,
            });
          }
        },
        onAskDagNode: (_nodeId: string, node: FormulaDagNodeSpec) => {
          askCompanionWithPrompt?.(`Explain ${node.symbol} (${node.label}) in this derivation.`);
        },
        onCloseFormulaDag: (spanId: string) => {
          setOpenDagsByExtraction((prev) => {
            const current = prev[extractionId];
            if (!current) return prev;
            const { [spanId]: _removed, ...rest } = current;
            return { ...prev, [extractionId]: rest };
          });
        },
        activeFluidPeek,
        onCloseFluidPeek: () => setActivePeekByExtraction((prev) => ({ ...prev, [extractionId]: null })),
        onOpenPeekBeside: (peek) => {
          openPassage?.({ extractionId: peek.extractionId, spanId: peek.spanId ?? null });
        },
        onAskPeekCompanion: (peek) => {
          askCompanionWithPrompt?.(`How does "${peek.title}" connect to the passage I'm reading?`);
        },
        checkpointSection,
        onSaveCheckpoint: (payload) => {
          void saveCheckpointSynthesis(extractionId, payload);
        },
        onCheckpointMic: () => {
          toggleSpokenExplainBack({
            windowId: "",
            sourceId: extractionId,
            extractionId,
            title: "",
            spanId: checkpointSection?.endSpanId ?? null,
          });
        },
        onSkipCheckpoint: () => {
          setCheckpointByExtraction((prev) => ({ ...prev, [extractionId]: null }));
        },
      };
    },
    [
      flowCache,
      pinsByExtraction,
      skimEnabledByExtraction,
      activeGlossByExtraction,
      openDagsByExtraction,
      activePeekByExtraction,
      checkpointByExtraction,
      activeSkimFacets,
      unpinExcerpt,
      openFluidPeek,
      toggleSkimFacet,
      openFormulaDag,
      askCompanionWithPrompt,
      openPassage,
      saveCheckpointSynthesis,
      toggleSpokenExplainBack,
    ],
  );

  return {
    // Posture
    posture,
    setPosture,
    // PathView v3
    pathMode,
    pathModeRef,
    setPathMode,
    togglePathMode,
    handlePathExpandAction,
    dependencyTrace,
    requestDependencyTrace,
    passInfo,
    loadPassState,
    completePass1,
    openPass2,
    // Detour spines
    spines,
    pushDetourSpine,
    selectDetourSpine,
    pruneSpines,
    // Clip accumulator
    stagedClips,
    stageClip,
    removeClip,
    clearClips,
    dropClipsAsCompareTable,
    dropClipsAsQuotes,
    // Ephemeral sandbox
    sandboxOpen,
    toggleSandbox,
    closeSandbox,
    evalSandbox,
    keepSandboxInPad,
    // Salience & spoken
    dropSalienceMark,
    spokenRecording,
    toggleSpokenExplainBack,
    // Whispers
    activeWhisper,
    dismissWhisper,
    markWhisperAdopted,
    recordSlotSwitch,
    recordScrollBack,
    recordCompanionAsk,
    // Companion hunch & event bus context
    hunchEnabled,
    setHunchEnabled,
    getCompanionContext,
    elasticHighlight,
    // Source flow instruments
    flowCache,
    pinExcerpt,
    unpinExcerpt,
    loadSectionFlow,
    toggleSkimMode,
    openFluidPeek,
    openSymbolGloss,
    openFormulaDag,
    saveCheckpointSynthesis,
    setCheckpointSection: (extractionId: string, section: { sectionId: string; sectionTitle?: string | null; endSpanId: string } | null) =>
      setCheckpointByExtraction((prev) => ({ ...prev, [extractionId]: section })),
    flowPropsFor,
  };
}
