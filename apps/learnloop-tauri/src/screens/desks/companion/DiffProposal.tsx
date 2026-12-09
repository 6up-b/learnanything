// An answer's proposed change to a pad: what it would add, previewed in green, with a button that says
// what it does and one that declines. The desks supply the proposals and the accept (writing blocks with
// `provenance: tutor` into the desk's running pad); without a handler, the copy is not offered and the preview says
// so. The preview is rendered as the reply itself is (Markdown and maths), never as raw text with diff marks: the
// learner reads the reply, not its source.
import { useState } from "react";
import { MarkdownMath } from "../../../render/MarkdownMath";
import { FitMath } from "../fitMath";

export interface ProposedDiff {
  id: string;
  /** The pad it would change, by its title. */
  target: string;
  /** What accepting does, as a verb phrase: "Copy the reply". */
  label: string;
  /** The start of what it would add, as Markdown. */
  preview: string;
  /** Settles once the write is acknowledged (rejects when it was refused or could not be sent): the preview says it
   *  was copied only then. */
  onAccept?: () => Promise<void> | void;
  onDecline?: () => void;
}

export const DIFF_COPY = {
  head: (label: string, target: string) => `◇ ${label} into your pad “${target}”? It starts:`,
  accept: "copy it into the pad",
  decline: "don't copy",
  declined: "Not copied. Nothing was written.",
  // Until the pad has acknowledged the write: the reply is on the pad's screen copy, not yet kept.
  accepting: (target: string) => `Copying the reply into “${target}”…`,
  accepted: (target: string) => `The whole reply was copied into “${target}”.`,
  failed: "Couldn’t add the reply. Open the running pad and try again.",
  unavailable: "Copying to this pad is unavailable. Open a pad to write your own note.",
} as const;

export function DiffProposal({ proposal }: { proposal: ProposedDiff }) {
  const [state, setState] = useState<"open" | "accepting" | "accepted" | "declined" | "failed">("open");
  if (state === "declined") return <div className="desk-diff declined" data-diff={proposal.id}>{DIFF_COPY.declined}</div>;
  return (
    <div className={`desk-diff ${state}`} data-diff={proposal.id}>
      <div className="head">{DIFF_COPY.head(proposal.label, proposal.target)}</div>
      <div className="lines ins">
        <FitMath className="md"><MarkdownMath value={proposal.preview} /></FitMath>
      </div>
      {state === "accepting" ? <div className="done" role="status">{DIFF_COPY.accepting(proposal.target)}</div> : null}
      {state === "accepted" ? <div className="done" role="status">{DIFF_COPY.accepted(proposal.target)}</div> : null}
      {state === "failed" ? <div className="done">{DIFF_COPY.failed}</div> : null}
      {state === "open" || state === "failed" ? (
        <div className="acts">
          {proposal.onAccept ? (
            <button type="button" onClick={() => {
              setState("accepting");
              void Promise.resolve(proposal.onAccept?.()).then(() => setState("accepted"), () => setState("failed"));
            }}>{DIFF_COPY.accept}</button>
          ) : (
            <span className="later">{DIFF_COPY.unavailable}</span>
          )}
          <button type="button" onClick={() => {
            proposal.onDecline?.();
            setState("declined");
          }}>{DIFF_COPY.decline}</button>
        </div>
      ) : null}
    </div>
  );
}
