// Lightweight typed pub/sub event bus for Desk cross-window coupling (WB3 FI1, FI5).
// Drives Elastic prose <-> Show Me / Marimo highlights and captures recent symbol lookups
// + pinned spans for Companion context without polluting Tier-1 evidence.

export interface ElasticHighlightPayload {
  symbol: string;
  regime?: string | null;
  extractionId?: string | null;
  spanId?: string | null;
  source?: "prose" | "formula_dag" | "figure" | "pad";
}

export interface ElasticClearPayload {
  symbol?: string | null;
  source?: "prose" | "formula_dag" | "figure" | "pad";
}

export interface FlowSymbolLookupPayload {
  symbolLatex: string;
  normalizedKey?: string;
  shortGloss?: string | null;
  dagNodeId?: string | null;
  extractionId?: string | null;
  spanId?: string | null;
  timestampMs?: number;
}

export interface FlowPinChangePayload {
  extractionId: string;
  pinnedSpanIds: string[];
}

export interface DeskEventMap {
  "elastic:highlight": ElasticHighlightPayload;
  "elastic:clear": ElasticClearPayload;
  "flow:symbolLookup": FlowSymbolLookupPayload;
  "flow:pinChange": FlowPinChangePayload;
}

export type DeskEventName = keyof DeskEventMap;
type Listener<K extends DeskEventName> = (payload: DeskEventMap[K]) => void;

const LOOKUP_WINDOW_MS = 120_000;
const MAX_RECENT_LOOKUPS = 3;

class DeskEventBus {
  private listeners = new Map<DeskEventName, Set<Listener<DeskEventName>>>();
  private recentLookups: Array<FlowSymbolLookupPayload & { timestampMs: number }> = [];
  private activePins = new Map<string, string[]>();

  emit<K extends DeskEventName>(event: K, payload: DeskEventMap[K]): void {
    if (event === "flow:symbolLookup") {
      const item = payload as FlowSymbolLookupPayload;
      const now = item.timestampMs ?? Date.now();
      this.recentLookups = [
        ...this.recentLookups.filter((entry) => now - entry.timestampMs <= LOOKUP_WINDOW_MS),
        { ...item, timestampMs: now },
      ].slice(-MAX_RECENT_LOOKUPS);
    } else if (event === "flow:pinChange") {
      const pin = payload as FlowPinChangePayload;
      if (pin.pinnedSpanIds.length === 0) {
        this.activePins.delete(pin.extractionId);
      } else {
        this.activePins.set(pin.extractionId, [...pin.pinnedSpanIds]);
      }
    }

    const set = this.listeners.get(event);
    if (!set) return;
    for (const listener of [...set]) {
      try {
        (listener as Listener<K>)(payload);
      } catch {
        // One faulty subscriber never breaks other desk windows.
      }
    }
  }

  on<K extends DeskEventName>(event: K, listener: Listener<K>): () => void {
    let set = this.listeners.get(event);
    if (!set) {
      set = new Set();
      this.listeners.set(event, set);
    }
    const wrapped = listener as Listener<DeskEventName>;
    set.add(wrapped);
    return () => {
      set?.delete(wrapped);
    };
  }

  once<K extends DeskEventName>(event: K, listener: Listener<K>): () => void {
    const off = this.on(event, (payload) => {
      off();
      listener(payload);
    });
    return off;
  }

  /** Returns up to the last 3 symbol/DAG lookups within 120s for Companion context. */
  getRecentSymbolLookups(nowMs: number = Date.now()): Array<FlowSymbolLookupPayload & { timestampMs: number }> {
    this.recentLookups = this.recentLookups.filter((entry) => nowMs - entry.timestampMs <= LOOKUP_WINDOW_MS);
    return [...this.recentLookups];
  }

  /** Returns currently pinned span IDs for one extraction (or across all extractions if omitted). */
  getActivePins(extractionId?: string): string[] {
    if (extractionId) {
      return [...(this.activePins.get(extractionId) ?? [])];
    }
    const all: string[] = [];
    for (const ids of this.activePins.values()) {
      all.push(...ids);
    }
    return all;
  }

  reset(): void {
    this.listeners.clear();
    this.recentLookups = [];
    this.activePins.clear();
  }
}

export const deskEventBus = new DeskEventBus();

export function resetDeskEventBusForTests(): void {
  deskEventBus.reset();
}
