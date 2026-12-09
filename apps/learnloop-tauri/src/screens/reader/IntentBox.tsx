// The intent box (reader workbench RW1b; spec §4.2; UX §4.1, W2): a small box
// under the selection -- "what do you want to do with this?" -- with its key row,
// the routed line once an action is chosen (with "change"), the model-action
// states (W14) and, on Tab, the palette grouped by the five intentions plus Mark.
// Highlight and note show as buttons under the words before any list opens, and
// what is typed narrows the list to the actions it names.
// Presentational: useIntentBox owns the behaviour. No animation, no modal, and
// focus moves only on the learner's key (W12).
import { COLOR, FONT_MONO } from "../../components/term";
import type { ReaderIntentActionDto } from "../../api/dto";
import { filterPalette, firstChoices, INTENT_COPY, onlyNamesAnAction, routedLine } from "./intentPalette";
import { ModelActionState } from "./ModelActionState";
import type { IntentBoxController } from "./useIntentBox";
import { LearnerQuote, MeaningLabel } from "./voices";

const linkStyle = {
  border: 0,
  background: "transparent",
  color: COLOR.amberLink,
  fontFamily: FONT_MONO,
  fontSize: 11,
  padding: 0,
  cursor: "pointer",
  textDecoration: "underline",
  textUnderlineOffset: 2,
} as const;

export function IntentBox({ box }: { box: IntentBoxController }) {
  if (!box.open || !box.position) return null;
  const { position, routed, phase } = box;
  const words = box.text.trim();
  return (
    <div
      ref={box.boxRef}
      data-intent-box=""
      data-above={position.above ? "" : undefined}
      // The box sits over the text column without taking it over (U2): a
      // learner-requested element, closed by Esc or a click elsewhere.
      style={{
        position: "absolute", zIndex: 30, top: position.top, left: position.left, width: 360, maxWidth: "calc(100% - 16px)", boxSizing: "border-box",
        background: COLOR.bgElev, border: `1px solid ${COLOR.border}`, padding: "6px 8px", display: "flex",
        flexDirection: "column", gap: 4, fontFamily: FONT_MONO, fontSize: 12,
        // Taller than the window shows: the list inside gives up the height and scrolls on its own.
        ...(position.maxHeight ? { maxHeight: position.maxHeight, overflow: "hidden" } : {}),
      }}
      onMouseUp={(event) => event.stopPropagation()}
    >
      {routed ? (
        <>
          <span style={{ color: COLOR.text }}>
            <span aria-hidden="true">› </span>
            <LearnerQuote>{words}</LearnerQuote>
          </span>
          <div role="status" aria-live="polite" style={{ display: "flex", gap: 8, alignItems: "baseline", color: COLOR.textDim }}>
            <span>→ {routedLine(routed.action, words)}</span>
            {routed.reason && routed.action.id === "ask" ? (
              <MeaningLabel style={{ fontSize: 10 }}>{routed.reason === "not_offered"
                ? "(that isn't on offer here, so this asks)"
                : "(LearnLoop's model couldn't choose, so this asks)"}</MeaningLabel>
            ) : null}
            <button type="button" onClick={box.change} style={{ ...linkStyle, marginLeft: "auto" }}>{INTENT_COPY.change}</button>
          </div>
        </>
      ) : (
        <>
          <input
            ref={box.inputRef}
            aria-label={INTENT_COPY.label}
            placeholder={INTENT_COPY.placeholder}
            value={box.text}
            onChange={(event) => box.setText(event.target.value)}
            disabled={phase === "pending"}
            style={{ fontFamily: FONT_MONO, fontSize: 12, background: COLOR.bgInput, border: `1px solid ${COLOR.border}`, color: COLOR.text, padding: "4px 6px" }}
          />
          {phase === "pending" ? (
            <ModelActionState phase="pending" verb={INTENT_COPY.routing} onCancel={box.close} />
          ) : phase === "offline" ? (
            <ModelActionState phase="offline" verb={INTENT_COPY.routing} />
          ) : (
            <>
              <FirstChoices box={box} />
              {box.protectedSelection && words ? (
                <MeaningLabel style={{ fontSize: 10 }}>{INTENT_COPY.protected}</MeaningLabel>
              ) : (
                <span style={{ display: "flex", gap: 8, color: COLOR.textDim, fontSize: 10 }}>
                  <span>{INTENT_COPY.keys}</span>
                  <span style={{ marginLeft: "auto" }} title={INTENT_COPY.whereThisGoes}>ⓘ where this goes</span>
                </span>
              )}
            </>
          )}
        </>
      )}
      {box.paletteOpen ? <IntentPalette box={box} /> : null}
    </div>
  );
}

// Highlight and note, the choices a reader makes most, as buttons that need no list: each runs the list's own action
// (the same call, the box's words kept as the note by the same rule).
function FirstChoices({ box }: { box: IntentBoxController }) {
  const choices = firstChoices(box.groups);
  if (!choices.length) return null;
  return (
    <span data-intent-first="" style={{ display: "flex", gap: 6 }}>
      {choices.map((action) => (
        <button key={action.id} type="button" className="ll-intent-first" data-intent-first-choice={action.id} onClick={() => box.pick(action)}>
          {action.label}
        </button>
      ))}
    </span>
  );
}

// The palette as a context menu (owner, Dec 7: "tabular like right click"):
// one column of full-width rows under each intention's header, separated by
// rules, the row under the pointer or the keys lit (app.css `.ll-intent-menu`).
// ↑↓ move row by row, ←→ jump to the previous or next intention.
// What is typed narrows the rows to the actions it names (all of them when it names none).
function IntentPalette({ box }: { box: IntentBoxController }) {
  const words = box.text.trim();
  const groups = filterPalette(box.groups, words);
  return (
    <div role="group" aria-label={INTENT_COPY.paletteLabel} className="ll-intent-menu">
      <div className="ll-intent-menu-rows ll-scroll">
        {groups.map((group, index) => (
          <div key={group.group} className="ll-intent-menu-group" data-intent-group={index}>
            {index > 0 ? <div className="ll-intent-menu-sep" aria-hidden="true" /> : null}
            <h3>{group.label}</h3>
            {group.actions.map((action: ReaderIntentActionDto) => (
              <button key={action.id} type="button" className="ll-intent-menu-row" data-intent-action={action.id}
                data-intent-group={index} onClick={() => box.pick(action)}>
                {action.label}
              </button>
            ))}
          </div>
        ))}
      </div>
      {words ? (
        <MeaningLabel style={{ fontSize: 10, padding: "0 4px" }}>
          {onlyNamesAnAction(words, box.groups) ? INTENT_COPY.findsOnly(words) : INTENT_COPY.keptAsNote}
        </MeaningLabel>
      ) : null}
      <MeaningLabel style={{ fontSize: 10, padding: "0 4px" }}>{INTENT_COPY.paletteKeys}</MeaningLabel>
    </div>
  );
}
