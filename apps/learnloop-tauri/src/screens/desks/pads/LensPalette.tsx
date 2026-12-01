// Thinking Move `/lens` palette (WB3 WC6, spec §4.6):
// Typing `/` inside a pad surfaces built-in study lenses (`/dissect-proof`, `/paper-to-code`)
// alongside saved personal & ThinkFlow-extracted lenses.
import { useEffect, useMemo, useState } from "react";

export interface PadLensStage {
  stage_id: string;
  label: string;
  kind: string;
  prompt: string;
}

export interface PadLensItem {
  lens_id?: string;
  slug: string;
  title: string;
  origin: "builtin" | "extracted" | "learner";
  stages: PadLensStage[];
}

export const BUILTIN_LENSES: readonly PadLensItem[] = [
  {
    lens_id: "builtin_dissect_proof",
    slug: "dissect-proof",
    title: "Dissect Proof",
    origin: "builtin",
    stages: [
      { stage_id: "assumptions", label: "1. Assumptions & Regime", kind: "text", prompt: "## Assumptions & Regime\n" },
      { stage_id: "concrete_case", label: "2. Smallest Concrete Case", kind: "cell", prompt: "# Smallest concrete case\n" },
      { stage_id: "core_move", label: "3. Core Move in 1 Sentence", kind: "text", prompt: "## Core Move\n" },
    ],
  },
  {
    lens_id: "builtin_paper_to_code",
    slug: "paper-to-code",
    title: "Paper to Code",
    origin: "builtin",
    stages: [
      { stage_id: "inputs_shapes", label: "1. Inputs & Shapes", kind: "text", prompt: "## Inputs & Shapes\n" },
      { stage_id: "equations", label: "2. Equations", kind: "text", prompt: "## Equations\n" },
      { stage_id: "sanity_check", label: "3. Numerical Sanity Check", kind: "cell", prompt: "# Numerical sanity check\n" },
      { stage_id: "failure_modes", label: "4. Known Failure Modes", kind: "text", prompt: "## Known Failure Modes\n" },
    ],
  },
];

export interface LensPaletteProps {
  open: boolean;
  lenses?: readonly PadLensItem[];
  filter?: string;
  onSelect: (lens: PadLensItem) => void;
  onClose: () => void;
}

export function LensPalette({
  open,
  lenses = BUILTIN_LENSES,
  filter = "",
  onSelect,
  onClose,
}: LensPaletteProps) {
  const [query, setQuery] = useState(filter);
  const [selectedIndex, setSelectedIndex] = useState(0);

  useEffect(() => {
    setQuery(filter);
  }, [filter]);

  const matching = useMemo(() => {
    const q = query.trim().replace(/^\/+/, "").toLowerCase();
    if (!q) return [...lenses];
    return lenses.filter(
      (lens) =>
        lens.slug.toLowerCase().includes(q) ||
        lens.title.toLowerCase().includes(q) ||
        lens.stages.some((s) => s.label.toLowerCase().includes(q)),
    );
  }, [lenses, query]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [matching.length, query]);

  if (!open) return null;

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      onClose();
    } else if (event.key === "ArrowDown" && matching.length > 0) {
      event.preventDefault();
      setSelectedIndex((i) => (i + 1) % matching.length);
    } else if (event.key === "ArrowUp" && matching.length > 0) {
      event.preventDefault();
      setSelectedIndex((i) => (i - 1 + matching.length) % matching.length);
    } else if (event.key === "Enter" && matching[selectedIndex]) {
      event.preventDefault();
      onSelect(matching[selectedIndex]);
    }
  };

  return (
    <div
      className="wb3-lens-palette"
      role="dialog"
      aria-label="Thinking Move lens palette"
      data-desk-typing=""
      onKeyDown={handleKeyDown}
    >
      <div className="wb3-lens-search">
        <span aria-hidden="true">/</span>
        <input
          type="text"
          data-desk-typing=""
          aria-label="Filter lenses"
          placeholder="dissect-proof, paper-to-code…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>
      <div className="wb3-lens-list" role="listbox" aria-label="Available lenses">
        {matching.length === 0 ? (
          <div className="wb3-lens-empty">No matching lenses</div>
        ) : (
          matching.map((lens, idx) => (
            <button
              key={lens.slug}
              type="button"
              role="option"
              aria-selected={idx === selectedIndex}
              className={`wb3-lens-item${idx === selectedIndex ? " selected" : ""}`}
              data-lens-slug={lens.slug}
              onClick={() => onSelect(lens)}
            >
              <span className="wb3-lens-slug">/{lens.slug}</span>
              <span className="wb3-lens-title">{lens.title}</span>
              <span className="wb3-lens-origin">
                {lens.origin === "builtin" ? "built-in" : lens.origin === "extracted" ? "pattern" : "saved"}
              </span>
              <span className="wb3-lens-stages">{lens.stages.map((s) => s.label).join(" → ")}</span>
            </button>
          ))
        )}
      </div>
    </div>
  );
}
