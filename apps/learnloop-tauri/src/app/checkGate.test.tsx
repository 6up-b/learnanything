// The shell's notices when an inline check starts holding (RD7-78): a notice or toast already in the shell may quote
// what the check asks, so it is cleared once when the check starts holding, and notices raised while it is open stay.
import { act, cleanup, render, screen } from "@testing-library/react";
import { useCallback, useState } from "react";
import { afterEach, expect, it } from "vitest";
import { useNoticesClearedWhenACheckHolds } from "./checkGate";

afterEach(cleanup);

function Shell({ holding }: { holding: boolean }) {
  const [notices, setNotices] = useState<string[]>(["the tutor said: p minus the one-hot vector"]);
  const [toast, setToast] = useState<string | null>("copied: softmax weighs the scores");
  useNoticesClearedWhenACheckHolds(holding, useCallback(() => {
    setNotices([]);
    setToast(null);
  }, []));
  return (
    <div>
      <ul>{notices.map((notice) => <li key={notice}>{notice}</li>)}</ul>
      {toast ? <p>{toast}</p> : null}
      <button type="button" onClick={() => setNotices((now) => [...now, "the companion waits · after your check"])}>raise</button>
    </div>
  );
}

it("a notice or toast already shown goes when a check starts holding; one raised while it is open shows", () => {
  const view = render(<Shell holding={false} />);
  expect(screen.getByText("the tutor said: p minus the one-hot vector")).toBeTruthy();
  view.rerender(<Shell holding />);
  expect(screen.queryByText("the tutor said: p minus the one-hot vector")).toBeNull();
  expect(screen.queryByText("copied: softmax weighs the scores")).toBeNull();
  act(() => screen.getByText("raise").click());
  expect(screen.getByText("the companion waits · after your check")).toBeTruthy();
});
