// Ephemeral Marimo/Python sandbox popover (WB3 WC6, spec §4.6; `alt+shift+x`):
// Floating paper-styled scratch cell. `Esc` discards cleanly (zero pad clutter);
// `alt+p` or `Keep in pad` promotes to a permanent `cell` block in the active pad.
import { useEffect, useState } from "react";

export interface SandboxEvalResult {
  ok: boolean;
  stdout: string;
  stderr: string;
  resultRepr?: string | null;
  result_repr?: string | null;
  variables?: Record<string, string>;
  error?: string | null;
  elapsedMs?: number;
}

export interface EphemeralSandboxPopoverProps {
  open: boolean;
  initialCode?: string;
  onEval: (code: string) => Promise<SandboxEvalResult>;
  onKeepInPad: (code: string, summary: string) => void;
  onDiscard: () => void;
}

function summarizeOutput(result: SandboxEvalResult | null): string {
  if (!result) return "";
  const repr = result.resultRepr ?? result.result_repr;
  if (result.ok && repr) return `✓ ${repr.slice(0, 80)}`;
  if (result.ok && result.stdout.trim()) return `✓ ${result.stdout.trim().split("\n")[0].slice(0, 80)}`;
  return "";
}

export function EphemeralSandboxPopover({
  open,
  initialCode = "",
  onEval,
  onKeepInPad,
  onDiscard,
}: EphemeralSandboxPopoverProps) {
  const [code, setCode] = useState(initialCode);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<SandboxEvalResult | null>(null);

  useEffect(() => {
    if (open) {
      setCode(initialCode);
      setResult(null);
    }
  }, [open, initialCode]);

  if (!open) return null;

  const runCode = async () => {
    const trimmed = code.trim();
    if (!trimmed || running) return;
    setRunning(true);
    try {
      const out = await onEval(trimmed);
      setResult(out);
    } catch (error) {
      setResult({
        ok: false,
        stdout: "",
        stderr: "",
        error: error instanceof Error ? error.message : String(error),
      });
    } finally {
      setRunning(false);
    }
  };

  const keep = () => {
    const trimmed = code.trim();
    if (!trimmed) return;
    onKeepInPad(trimmed, summarizeOutput(result));
  };

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      onDiscard();
      return;
    }
    if (event.altKey && (event.key === "p" || event.key === "P")) {
      event.preventDefault();
      event.stopPropagation();
      keep();
      return;
    }
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      void runCode();
    }
  };

  const repr = result ? (result.resultRepr ?? result.result_repr ?? null) : null;
  const vars = result?.variables ? Object.entries(result.variables) : [];

  return (
    <div
      className="wb3-sandbox-popover"
      role="dialog"
      aria-label="Ephemeral Python sandbox"
      data-desk-typing=""
      onKeyDown={handleKeyDown}
    >
      <div className="wb3-sandbox-head">
        <span>◆ Ephemeral sandbox</span>
        <span className="wb3-sandbox-hint">Ctrl+↵ run · Alt+P keep · Esc discard</span>
      </div>
      <textarea
        className="wb3-sandbox-code"
        data-desk-typing=""
        aria-label="Sandbox Python code"
        value={code}
        rows={5}
        placeholder="import numpy as np, sympy as sp&#10;# Quick numerical sanity check…"
        onChange={(event) => setCode(event.target.value)}
      />
      <div className="wb3-sandbox-actions">
        <button type="button" onClick={() => void runCode()} disabled={running || !code.trim()}>
          {running ? "Running…" : "Run"}
        </button>
        <button type="button" onClick={keep} disabled={!code.trim()}>
          Keep in pad
        </button>
        <button type="button" onClick={onDiscard}>
          Discard
        </button>
      </div>
      {result ? (
        <div className={`wb3-sandbox-out${result.ok ? "" : " err"}`} data-sandbox-ok={result.ok ? "yes" : "no"}>
          {result.stdout ? <pre className="wb3-sandbox-stdout">{result.stdout}</pre> : null}
          {repr ? <div className="wb3-sandbox-repr">= {repr}</div> : null}
          {vars.length > 0 ? (
            <div className="wb3-sandbox-vars">
              {vars.map(([name, val]) => (
                <span key={name} className="wb3-sandbox-var">{name} = {val}</span>
              ))}
            </div>
          ) : null}
          {result.error ? <div className="wb3-sandbox-err">{result.error}</div> : null}
        </div>
      ) : null}
    </div>
  );
}
