// WB3 DA3: Mobile "2-Minute Waiting Room" pen-free micro-session view.
// Its entries are the server's (adherence.launch_surface's waitingRoom): today's planned pen-free, <= 90s micro-drills
// (RE3 Setup-Only, Spot-It, 1-sentence spoken Explain-Back, light Pass-2 contrast checks), each named by its title and
// kind, never by its stem: the question is shown only once the plan serves it. Pure mobile component with zero Tauri
// imports (verified by desktopImports.test.ts).
import { useMemo } from "react";

export type WaitingRoomItemKind =
  | "re3_setup_only"
  | "re3_spot_it"
  | "spoken_explain_back"
  | "pass2_contrast"
  | "long_derivation"
  | "full_proof";

export interface WaitingRoomCandidate {
  id: string;
  title: string;
  kind: WaitingRoomItemKind;
  estimatedSeconds: number;
  penFree: boolean;
}

const ALLOWED_KINDS = new Set<WaitingRoomItemKind>([
  "re3_setup_only",
  "re3_spot_it",
  "spoken_explain_back",
  "pass2_contrast"
]);

export const MAX_WAITING_ROOM_SECONDS = 90;

export function filterWaitingRoomItems(items: readonly WaitingRoomCandidate[]): WaitingRoomCandidate[] {
  return items.filter(
    (item) =>
      item.penFree &&
      item.estimatedSeconds <= MAX_WAITING_ROOM_SECONDS &&
      ALLOWED_KINDS.has(item.kind)
  );
}

export interface WaitingRoomProps {
  items: readonly WaitingRoomCandidate[];
  onStartItem: (item: WaitingRoomCandidate) => void;
  onDeferNotNow?: (item: WaitingRoomCandidate) => void;
  onExit?: () => void;
}

export function WaitingRoom({ items, onStartItem, onDeferNotNow, onExit }: WaitingRoomProps) {
  const eligible = useMemo(() => filterWaitingRoomItems(items), [items]);

  return (
    <section className="screen" data-testid="mobile-waiting-room" aria-label="2-Minute Waiting Room">
      <div className="waiting-room-head">
        <h2>2-Minute Waiting Room</h2>
        {onExit ? (
          <button type="button" className="plain" onClick={onExit}>
            Back
          </button>
        ) : null}
      </div>
      <p className="dim">
        Pen-free micro-drills under 90 seconds — no desk or scratchpad needed.
      </p>

      {eligible.length === 0 ? (
        <p className="dim" data-testid="waiting-room-empty">
          No pen-free 90s drills queued right now. Open a quick spoken note or return on desktop.
        </p>
      ) : (
        <div className="waiting-room-list">
          {eligible.map((item) => (
            <article
              key={item.id}
              className="card waiting-room-item"
              data-testid={`waiting-room-item-${item.id}`}
            >
              <div className="waiting-room-item-head">
                <strong>{item.title}</strong>
                <span className="dim">{item.estimatedSeconds}s · pen-free</span>
              </div>
              <div className="row">
                <button
                  type="button"
                  className="primary"
                  data-testid={`waiting-room-start-${item.id}`}
                  onClick={() => onStartItem(item)}
                >
                  {item.kind === "spoken_explain_back" ? "Speak 1 sentence" : "Start micro-drill"}
                </button>
                {onDeferNotNow ? (
                  <button
                    type="button"
                    className="plain"
                    data-testid={`waiting-room-defer-${item.id}`}
                    onClick={() => onDeferNotNow(item)}
                  >
                    Not right now
                  </button>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
