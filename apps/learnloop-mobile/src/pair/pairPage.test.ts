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

// The re-walk (UX audit part 4, phone-r4b #38-47): the way back in was the browser's new-tab tile, which held the QR
// code's own address, its one-time secret long spent. The page skipped the saved-pairing check whenever the address
// carried a secret, and Pair sent the spent secret: "Pairing failed." with nothing leading back to the app.
const spentLink = () => vi.fn(async () => new Response(
  JSON.stringify({ ok: false, error: { code: "invalid_pairing", message: "Pairing is invalid, expired or already used" } }),
  { status: 401 }));

it("UX-161 re-walk: a pairing link whose secret was already used still offers the app to a phone with a saved pairing", async () => {
  await saveCredential({ token: "tok", deviceId: "dev", scope: "app" });
  vi.stubGlobal("fetch", spentLink());
  loadPage("#s=spent-secret");
  await vi.waitFor(() => expect(message()).toBe("This phone has a saved pairing."));
  expect(openApp().hidden).toBe(false);
  expect(new URL(link().href).pathname).toBe("/app/");
  // Pair with the spent link fails, and the way in stays, said plainly.
  (document.getElementById("pair") as HTMLFormElement).requestSubmit();
  await vi.waitFor(() => expect(message()).toBe("This link was already used. This phone has a saved pairing."));
  expect(openApp().hidden).toBe(false);
  expect(new URL(link().href).pathname).toBe("/app/");
  vi.unstubAllGlobals();
});

it("UX-161 re-walk: with no saved pairing, a spent link says so and sends the phone to pair again", async () => {
  vi.stubGlobal("fetch", spentLink());
  loadPage("#s=spent-secret");
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(openApp().hidden).toBe(true);
  (document.getElementById("pair") as HTMLFormElement).requestSubmit();
  await vi.waitFor(() => expect(message()).toBe("This pairing link was already used or has run out. Run pair again on the desktop."));
  expect(openApp().hidden).toBe(true);
  vi.unstubAllGlobals();
});

it("UX-161 re-walk: a stale saved pairing is offered, the app's refusal forgets it, and the page then offers only pairing", async () => {
  // The token is there when the page opens: the page can only say one is saved.
  await saveCredential({ token: "revoked", deviceId: "dev", scope: "app" });
  loadPage("#s=spent-secret");
  await vi.waitFor(() => expect(openApp().hidden).toBe(false));
  // Open LearnLoop: the app's first request is refused, and the app forgets the token.
  vi.stubGlobal("fetch", vi.fn(async () => new Response(
    JSON.stringify({ ok: false, error: { code: "unauthorized", message: "m", retryable: false } }), { status: 401 })));
  await expect(call("get_session", {})).rejects.toMatchObject({ code: "unauthorized" });
  await expect(readCredential()).resolves.toBeNull();
  vi.unstubAllGlobals();
  // Back on the same pairing link, nothing is offered but pairing, and the spent link says to pair again.
  vi.stubGlobal("fetch", spentLink());
  loadPage("#s=spent-secret");
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(openApp().hidden).toBe(true);
  (document.getElementById("pair") as HTMLFormElement).requestSubmit();
  await vi.waitFor(() => expect(message()).toBe("This pairing link was already used or has run out. Run pair again on the desktop."));
  expect(openApp().hidden).toBe(true);
  vi.unstubAllGlobals();
});

it("after a spent link is refused, the code the desktop shows next is what pairs, not the spent link again", async () => {
  const sent: Array<Record<string, unknown>> = [];
  vi.stubGlobal("fetch", vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
    const body = JSON.parse(String(init?.body));
    sent.push(body);
    if (body.secret) return spentLink()();
    return new Response(JSON.stringify({ token: "fresh", device_id: "dev2", scope: "app" }), { status: 200 });
  }));
  loadPage("#s=spent-secret");
  await new Promise((resolve) => setTimeout(resolve, 20));
  const pair = document.getElementById("pair") as HTMLFormElement;
  pair.requestSubmit();
  await vi.waitFor(() => expect(message()).toBe("This pairing link was already used or has run out. Run pair again on the desktop."));
  (document.getElementById("code") as HTMLInputElement).value = "ABCD2345";
  pair.requestSubmit();
  await vi.waitFor(() => expect(message()).toBe("Paired. Keep this token private; it is shown only once."));
  expect(sent).toHaveLength(2);
  expect(sent[1]).toEqual({ device_label: "Phone", code: "ABCD2345" });
  expect(new URL(link().href).hash).toContain("token=fresh");
  vi.unstubAllGlobals();
});
