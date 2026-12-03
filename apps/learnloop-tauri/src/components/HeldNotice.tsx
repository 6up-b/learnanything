// The desktop's no-help line for an item an assessment holds, the same on the practice screen (a later check) and the
// exam screen: help controls are absent, and this says why and when they come back (copy/heldNotice).
import { COLOR } from "./term";
import { HELD_NOTICE, type AssessmentHoldKind } from "../copy/heldNotice";

export function HeldNotice({ kind }: { kind: AssessmentHoldKind }) {
  return (
    <div className="hint-banner" role="note" data-testid="held-notice" data-kind={kind} style={{ borderColor: COLOR.amber }}>
      {HELD_NOTICE[kind]}
    </div>
  );
}
