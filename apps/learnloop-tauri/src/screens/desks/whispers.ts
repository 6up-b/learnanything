// Scott Jenson Just-in-Time Mechanic Whispers (WB3 WC7, spec §4.7):
// Client-side behavior detector backed by persistent dismissal (`ui_mechanic_whispers`).
// Rules: max 1 whisper per session, never modal, auto-dismisses after 10s or on click,
// never repeats once dismissed or adopted.

export type WhisperId = "slot_ping_pong" | "repeated_scroll_back" | "repeated_notation_ask";

export interface MechanicWhisper {
  id: WhisperId;
  text: string;
  autoDismissMs: number;
}

export interface WhisperStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export type WhisperTelemetryEvent =
  | { kind: "whisper_shown"; whisperId: WhisperId; atMs: number }
  | { kind: "whisper_adopted"; whisperId: WhisperId; atMs: number };

export const WHISPER_STORAGE_KEY = "ui_mechanic_whispers";
export const WHISPER_AUTO_DISMISS_MS = 10_000;

export const WHISPER_CATALOG: Readonly<Record<WhisperId, MechanicWhisper>> = {
  slot_ping_pong: {
    id: "slot_ping_pong",
    text: "Tip: alt+, stacks two windows in one slot.",
    autoDismissMs: WHISPER_AUTO_DISMISS_MS,
  },
  repeated_scroll_back: {
    id: "repeated_scroll_back",
    text: "Tip: select an equation and click Pin to keep it at the top.",
    autoDismissMs: WHISPER_AUTO_DISMISS_MS,
  },
  repeated_notation_ask: {
    id: "repeated_notation_ask",
    text: "Tip: hover any symbol for an inline gloss & formula map.",
    autoDismissMs: WHISPER_AUTO_DISMISS_MS,
  },
};

function defaultStorage(): WhisperStorage | null {
  try {
    return typeof window !== "undefined" && window.localStorage ? window.localStorage : null;
  } catch {
    return null;
  }
}

export function loadSeenWhispers(storage: WhisperStorage | null = defaultStorage()): Set<WhisperId> {
  if (!storage) return new Set();
  try {
    const raw = storage.getItem(WHISPER_STORAGE_KEY);
    if (!raw) return new Set();
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return new Set();
    return new Set(parsed.filter((v): v is WhisperId => typeof v === "string" && v in WHISPER_CATALOG));
  } catch {
    return new Set();
  }
}

export function saveSeenWhispers(seen: Iterable<WhisperId>, storage: WhisperStorage | null = defaultStorage()): void {
  if (!storage) return;
  try {
    storage.setItem(WHISPER_STORAGE_KEY, JSON.stringify([...new Set(seen)]));
  } catch {
    // Storage quota or private browsing never interrupts study flow.
  }
}

interface SlotSwitchRecord {
  fromWindowId: string;
  toWindowId: string;
  atMs: number;
}

interface ScrollBackRecord {
  targetKey: string;
  viewportsMoved: number;
  atMs: number;
}

export class WhisperDetector {
  private readonly storage: WhisperStorage | null;
  private readonly onEvent?: (event: WhisperTelemetryEvent) => void;
  private readonly seen: Set<WhisperId>;
  private shownThisSession: WhisperId | null = null;
  private slotSwitches: SlotSwitchRecord[] = [];
  private scrollBacks: ScrollBackRecord[] = [];
  private notationAskCount = 0;

  constructor(options: { storage?: WhisperStorage | null; onEvent?: (event: WhisperTelemetryEvent) => void } = {}) {
    this.storage = options.storage === undefined ? defaultStorage() : options.storage;
    this.onEvent = options.onEvent;
    this.seen = loadSeenWhispers(this.storage);
  }

  private canShow(id: WhisperId): boolean {
    return this.shownThisSession === null && !this.seen.has(id);
  }

  private trigger(id: WhisperId, nowMs: number): MechanicWhisper | null {
    if (!this.canShow(id)) return null;
    this.shownThisSession = id;
    this.onEvent?.({ kind: "whisper_shown", whisperId: id, atMs: nowMs });
    return WHISPER_CATALOG[id];
  }

  /** Record an `alt+h` / `alt+l` switch between two windows. >=4 alternating switches between the same pair in 30s triggers `slot_ping_pong`. */
  recordSlotSwitch(fromWindowId: string, toWindowId: string, nowMs: number = Date.now()): MechanicWhisper | null {
    if (!fromWindowId || !toWindowId || fromWindowId === toWindowId) return null;
    const cutoff = nowMs - 30_000;
    this.slotSwitches = this.slotSwitches.filter((entry) => entry.atMs >= cutoff);
    this.slotSwitches.push({ fromWindowId, toWindowId, atMs: nowMs });
    if (this.slotSwitches.length < 4) return null;
    const tail = this.slotSwitches.slice(-4);
    const pair = new Set([tail[0].fromWindowId, tail[0].toWindowId]);
    const alternating = tail.every((entry, idx) => {
      if (!pair.has(entry.fromWindowId) || !pair.has(entry.toWindowId)) return false;
      if (idx === 0) return true;
      const prev = tail[idx - 1];
      return entry.fromWindowId === prev.toWindowId && entry.toWindowId === prev.fromWindowId;
    });
    return alternating ? this.trigger("slot_ping_pong", nowMs) : null;
  }

  /** Record scrolling up >= 3 viewports to a target equation/span. >=2 such scroll-backs to the same target in 90s triggers `repeated_scroll_back`. */
  recordScrollBack(targetKey: string, viewportsMoved: number, nowMs: number = Date.now()): MechanicWhisper | null {
    if (!targetKey || viewportsMoved < 3) return null;
    const cutoff = nowMs - 90_000;
    this.scrollBacks = this.scrollBacks.filter((entry) => entry.atMs >= cutoff);
    this.scrollBacks.push({ targetKey, viewportsMoved, atMs: nowMs });
    const countForTarget = this.scrollBacks.filter((entry) => entry.targetKey === targetKey).length;
    return countForTarget >= 2 ? this.trigger("repeated_scroll_back", nowMs) : null;
  }

  /** Record a Companion `wording_or_notation` ask. >=2 in one session triggers `repeated_notation_ask`. */
  recordNotationAsk(nowMs: number = Date.now()): MechanicWhisper | null {
    this.notationAskCount += 1;
    return this.notationAskCount >= 2 ? this.trigger("repeated_notation_ask", nowMs) : null;
  }

  /** Permanently dismiss a whisper (never repeats in future sessions). */
  dismiss(id: WhisperId): void {
    this.seen.add(id);
    saveSeenWhispers(this.seen, this.storage);
  }

  /** Record that the learner used the hinted mechanic; permanently suppresses the whisper and emits `whisper_adopted`. */
  markAdopted(id: WhisperId, nowMs: number = Date.now()): void {
    this.seen.add(id);
    saveSeenWhispers(this.seen, this.storage);
    this.onEvent?.({ kind: "whisper_adopted", whisperId: id, atMs: nowMs });
  }

  hasShownThisSession(): boolean {
    return this.shownThisSession !== null;
  }

  isDismissed(id: WhisperId): boolean {
    return this.seen.has(id);
  }
}
