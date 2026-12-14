// The phone coming back to the foreground, once per return.
//
// A page coming back fires a visibility change and, separately, a focus (each in its own task, in either order), and
// a desktop window switch fires a focus alone. Reading again on each event would make two reads for one return, each
// with its own retries. So a return is the move from away (hidden, or blurred) to shown: the first event of a return
// counts and the others of the same return find the page already back. A genuinely later return needs the page to go
// away first, so it is never mistaken for the same one.
import { useEffect, useRef } from "react";

export function useForegroundReturn(onReturn: () => void): void {
  const callback = useRef(onReturn);
  callback.current = onReturn;
  useEffect(() => {
    let away = document.visibilityState === "hidden";
    const back = () => {
      if (!away || document.visibilityState === "hidden") return;
      away = false;
      callback.current();
    };
    const leave = () => {
      away = true;
    };
    const visibility = () => {
      if (document.visibilityState === "hidden") leave();
      else back();
    };
    window.addEventListener("blur", leave);
    window.addEventListener("focus", back);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      window.removeEventListener("blur", leave);
      window.removeEventListener("focus", back);
      document.removeEventListener("visibilitychange", visibility);
    };
  }, []);
}
