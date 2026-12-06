// Whether an inline check holds the desks now, for the parts that must act on it themselves: a player stops and
// will not start (a hidden frame can still play its sound), whatever the page's hold covers.
import { createContext, useContext } from "react";

export const CheckHoldContext = createContext(false);

export function useCheckHeld(): boolean {
  return useContext(CheckHoldContext);
}

/** The check's read epoch, for a book window's veiled reads only (its render view and its original's blocks): when it
 *  moves (an opening the server recorded, the check's close) the window reads them again in place. Nothing else in the
 *  window listens to it, and nothing remounts. 0 outside the desks. */
export const CheckBookReadsContext = createContext(0);

export function useCheckBookReads(): number {
  return useContext(CheckBookReadsContext);
}
