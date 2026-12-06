// Whether an inline check holds the desks now, for the parts that must act on it themselves: a player stops and
// will not start (a hidden frame can still play its sound), whatever the page's hold covers.
//
// And the check's read epoch, for every part of a window that reads what the check veils (a book's passages, its
// notes, its source objects, its original, a video's chapters, a pen layer's notes): when it moves (the begin, an
// opening, the close) each reads again in place. Windows are not remounted for it: a remount would drop what the
// learner is typing (a note being edited, a question being written).
import { createContext, useContext } from "react";

export const CheckHoldContext = createContext(false);

export function useCheckHeld(): boolean {
  return useContext(CheckHoldContext);
}

export const CheckReadsContext = createContext(0);

/** The check's read epoch (0 outside the desks): a read of veiled content lists it in its effect's dependencies. */
export function useCheckReads(): number {
  return useContext(CheckReadsContext);
}
