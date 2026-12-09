// The intent box's palette and copy (reader workbench RW1b; spec §4.2; UX §4.1, W2).
//
// The palette comes from the sidecar (reader.prompt_contract's `intent`), so the
// actions that exist, their intentions and their effects are one table
// (learnloop.reader.reader_intent). This file only filters what this selection
// may offer (a held-out passage shows nothing to a model; "work through this"
// needs the workbench here) and words the routed line.
import type { ReaderIntentActionDto, ReaderIntentContractDto, ReaderIntentGroupDto } from "../../api/dto";

export const INTENT_COPY = {
  placeholder: "what do you want to do with this?",
  label: "What do you want to do with this?",
  keys: "↵ ask · tab actions · esc",
  paletteLabel: "what do you want to do?",
  paletteKeys: "↑↓ move · ←→ group · ↵ · esc",
  routing: "choosing",
  change: "change",
  // UX §4.10: where the box's words go.
  whereThisGoes: "Used to pick the action you meant. If it becomes a question or a note, it's kept like one; an action's name typed only to find it is not kept.",
  // Under the list while the box has words: whether a highlight or note would keep them.
  findsOnly: (words: string) => `“${words}” only finds an action: it isn't kept as a note.`,
  keptAsNote: "A highlight or a note keeps your words as its note.",
  protected: "This passage is held out of LearnLoop's models. You can still highlight it, mark it and keep notes.",
} as const;

/** The groups this selection may offer: none emptied, none disabled (U13). */
export function visiblePalette(
  contract: ReaderIntentContractDto,
  options: { notes: boolean; protectedSelection: boolean; canWorkThrough: boolean; canAnotherWay?: boolean },
): ReaderIntentGroupDto[] {
  const groups = options.notes ? contract.notesPalette : contract.palette;
  return groups
    .map((group) => ({
      ...group,
      actions: group.actions.filter((action) => {
        if (options.protectedSelection && action.model) return false;
        if (action.effect.kind === "work_through" && !options.canWorkThrough) return false;
        if (action.effect.kind === "another_way" && options.canAnotherWay === false) return false;
        return true;
      }),
    }))
    .filter((group) => group.actions.length > 0);
}

/** Words typed only to find an action: the start of an action's or a group's
 *  name ("highl", "highlight", "Mark"), or a whole name with "this", "it" or
 *  "that" after it. A highlight or a mark does not keep them as its note:
 *  someone looking for "highlight" in the list has written no note. */
export function onlyNamesAnAction(words: string, groups: ReaderIntentGroupDto[]): boolean {
  const said = words.toLowerCase().replace(/\s+/g, " ").trim().replace(/[.!?…:;,]+$/, "").trim();
  if (!said) return false;
  const names = groups.flatMap((group) => [group.label, ...group.actions.map((action) => action.label)]).map((name) => name.toLowerCase());
  if (names.some((name) => name.startsWith(said))) return true;
  const bare = said.replace(/ (this|it|that)$/, "");
  return bare !== said && names.includes(bare);
}

/** The words of a name or of what the learner typed, for matching one against the other. */
function nameWords(text: string): string[] {
  return text.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean);
}

/** The list narrowed to the actions the typed words name: every word typed is the start of a word of the action's
 *  name ("remember" finds "help me remember" and "not worth remembering"), or the words start its group's name.
 *  Words that name no action are a question or a note, which any action may take, so the whole list stays. */
export function filterPalette(groups: ReaderIntentGroupDto[], words: string): ReaderIntentGroupDto[] {
  const typed = nameWords(words);
  if (!typed.length) return groups;
  const names = (label: string) => {
    const own = nameWords(label);
    return typed.every((word) => own.some((part) => part.startsWith(word)));
  };
  const narrowed = groups
    .map((group) => (names(group.label) ? group : { ...group, actions: group.actions.filter((action) => names(action.label)) }))
    .filter((group) => group.actions.length > 0);
  return narrowed.length ? narrowed : groups;
}

/** The choices the box shows first, before any list: keeping the passage (a highlight) and writing about it (a
 *  note), the two things a reader does most and the two a long list buried. Absent where the list lacks them. */
export function firstChoices(groups: ReaderIntentGroupDto[]): ReaderIntentActionDto[] {
  const actions = paletteActions(groups).filter((action) => action.effect.kind === "highlight");
  const highlight = actions.find((action) => action.effect.kind === "highlight" && !action.effect.note);
  const note = actions.find((action) => action.effect.kind === "highlight" && action.effect.note);
  return [highlight, note].filter((action): action is ReaderIntentActionDto => Boolean(action));
}

export function paletteActions(groups: ReaderIntentGroupDto[]): ReaderIntentActionDto[] {
  return groups.flatMap((group) => group.actions);
}

const GROUP_WORDS: Record<string, string> = {
  understand: "Understand", apply: "Apply", consolidate: "Consolidate", transfer: "Transfer", orient: "Orient",
};

/** RW5d P1: the figure action's label while figures.show_me_enabled is on (the sidecar's palette). */
export const SHOW_ME_LABEL = "show me…";

/** The routed line, in the palette's own words (UX §4.1 microcopy): "Understand · ask · help me reason".
 *  RW5d P1: "show me" says what it will use ("from your selection and your words"). */
export function routedLine(action: Pick<ReaderIntentActionDto, "label" | "intention"> & { effect?: ReaderIntentActionDto["effect"] },
                           words?: string): string {
  const intention = action.intention ? GROUP_WORDS[action.intention] : null;
  const showMe = action.label === SHOW_ME_LABEL && action.effect?.kind === "figure";
  const label = showMe ? "show me" : action.label;
  const uses = showMe ? (words?.trim() ? "from your selection and your words" : "from your selection") : null;
  return [intention, label, uses].filter(Boolean).join(" · ");
}
