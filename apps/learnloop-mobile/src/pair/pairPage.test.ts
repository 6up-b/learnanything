// The host's pairing page (src/learnloop_mobile/static/pair.{html,js}), run in this test environment against the
// app's own credential store: a paired phone that comes back to it (UX audit part 4, UX-161: the browser's Back from
// the app landed there, "Pairing failed", and nothing led back) is offered the app. A saved token may have been
// revoked, so the page claims no more than that one is saved; the app's own 401 handling leads such a phone to pairing.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it, vi } from "vitest";
import { call } from "../api/http";
import { readCredential, saveCredential } from "../store/credential";

const STATIC = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "..", "src", "learnloop_mobile", "static");

function loadPage(hash = ""): void {
  const markup = readFileSync(join(STATIC, "pair.html"), "utf8").replace(/<script[^>]*><\/script>/g, "");
  document.body.innerHTML = new DOMParser().parseFromString(markup, "text/html").body.innerHTML;
  window.history.replaceState(null, "", `/pair${hash}`);
  new Function(readFileSync(join(STATIC, "pair.js"), "utf8"))();
}

const message = () => document.getElementById("message")?.textContent ?? "";
const openApp = () => document.getElementById("open-app") as HTMLElement;
const link = () => document.getElementById("open-app-link") as HTMLAnchorElement;

it("UX-161: a phone with a saved pairing is offered the app, without claiming the pairing still holds", async () => {
  await saveCredential({ token: "tok", deviceId: "dev", scope: "app" });
  loadPage();
  await vi.waitFor(() => expect(message()).toBe("This phone has a saved pairing."));
  expect(openApp().hidden).toBe(false);
  expect(new URL(link().href).pathname).toBe("/app/");
  expect(link().textContent).toBe("Open LearnLoop");
  // Opening the app replaces this page in the history (location.replace, which this environment reports as a
  // navigation it does not perform): the browser's Back from the app does not land here again.
  const navigation = vi.spyOn(console, "error").mockImplementation(() => undefined);
  const click = new MouseEvent("click", { bubbles: true, cancelable: true });
  link().dispatchEvent(click);
  expect(click.defaultPrevented).toBe(true);
  expect(navigation.mock.calls.flat().some((value) => String(value).includes("Location.replace"))).toBe(true);
  navigation.mockRestore();
});

it("UX-161: an unpaired phone is offered nothing to open, and Pair without a code says what to do", async () => {
  const fetchSpy = vi.fn();
  vi.stubGlobal("fetch", fetchSpy);
  loadPage();
  // Nothing was found to open, and the check left no database behind for the app to meet.
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(openApp().hidden).toBe(true);
  expect((await indexedDB.databases()).map((db) => db.name)).not.toContain("learnloop-phone");
  (document.getElementById("pair") as HTMLFormElement).requestSubmit();
  expect(message()).toBe("Enter the code your desktop shows, or scan its QR code again.");
  expect(fetchSpy).not.toHaveBeenCalled();
  vi.unstubAllGlobals();
});

it("UX-161: a revoked saved pairing leads to pairing again, not to a dead end", async () => {
  await saveCredential({ token: "revoked", deviceId: "dev", scope: "app" });
  // The app's first request with it is refused: the app forgets the token (and then shows its own pairing screen).
  vi.stubGlobal("fetch", vi.fn(async () => new Response(
    JSON.stringify({ ok: false, error: { code: "unauthorized", message: "m", retryable: false } }), { status: 401 })));
  await expect(call("get_session", {})).rejects.toMatchObject({ code: "unauthorized" });
  await expect(readCredential()).resolves.toBeNull();
  vi.unstubAllGlobals();
  // Back on the pairing page, nothing saved is offered: the form is what is left, and it pairs.
  loadPage();
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(openApp().hidden).toBe(true);
  expect(message()).toBe("");
});
