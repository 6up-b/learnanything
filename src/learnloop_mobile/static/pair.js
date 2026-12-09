"use strict";
let secret = new URLSearchParams(location.hash.slice(1)).get("s");
history.replaceState(null, "", "/pair");

// The phone app keeps its device token in this origin's IndexedDB (apps/learnloop-mobile/src/store/db.ts and
// credential.ts: database "learnloop-phone", store "credential", key "device"). A phone that comes back here (the
// browser's Back, a bookmark, a new-tab tile) usually has one, and this page's one-time link is spent by then: it
// offers the app instead of only failing to pair again. A saved token is not proof the pairing still holds (the
// device may have been revoked), so the words say only that one is saved; a revoked one is refused by the host, the
// app forgets it and shows its own pairing screen. The database is opened without a version, so this never creates or
// upgrades it, and closed at once, so it never blocks the app's own upgrade.
function readPaired() {
  return new Promise((resolve) => {
    let request;
    try {
      request = indexedDB.open("learnloop-phone");
    } catch (_) {
      resolve(false);
      return;
    }
    request.onupgradeneeded = () => request.transaction.abort();  // no app database here yet: leave none behind
    request.onerror = () => resolve(false);
    request.onsuccess = () => {
      const db = request.result;
      db.onversionchange = () => db.close();
      if (!db.objectStoreNames.contains("credential")) {
        db.close();
        resolve(false);
        return;
      }
      const read = db.transaction("credential", "readonly").objectStore("credential").get("device");
      read.onsuccess = () => {
        db.close();
        resolve(Boolean(read.result && read.result.token));
      };
      read.onerror = () => {
        db.close();
        resolve(false);
      };
    };
  });
}

const openLink = document.getElementById("open-app-link");
// Opening the app replaces this page in the history, so the browser's Back from the app never lands on a pairing
// page whose link is already spent.
openLink.addEventListener("click", (event) => {
  event.preventDefault();
  location.replace(openLink.href);
});

// Checked whatever the address carries. The ways a phone comes back here (a new-tab tile, the browser's history, a
// tab restored) keep the QR code's own address, whose one-time secret was spent by the first pairing; a fresh secret
// still pairs, with the saved pairing offered beside it.
let savedPairing = false;
readPaired().then((paired) => {
  savedPairing = paired;
  if (!paired || !document.getElementById("token-label").hidden) return;
  if (!document.getElementById("message").textContent) {
    document.getElementById("message").textContent = "This phone has a saved pairing.";
  }
  offerSavedPairing();
});

function offerSavedPairing() {
  openLink.href = "/app/";
  document.getElementById("open-app").hidden = false;
}

// What a refused pairing says. A spent or expired link is the usual case on a phone that comes back to this page, and
// the host says so (`invalid_pairing`); trying the same link again cannot work, so the words never suggest it.
function refusalWords(code, usedSecret) {
  if (code === "invalid_pairing" && usedSecret) {
    return savedPairing ? "This link was already used. This phone has a saved pairing."
      : "This pairing link was already used or has run out. Run pair again on the desktop.";
  }
  return "Pairing failed. Run pair again on the desktop.";
}

document.getElementById("pair").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.target.querySelector("button");
  const message = document.getElementById("message");
  const code = document.getElementById("code").value.trim();
  if (!secret && !code) {
    message.textContent = "Enter the code your desktop shows, or scan its QR code again.";
    return;
  }
  button.disabled = true;
  const usedSecret = Boolean(secret);
  let refusal = null;
  try {
    const payload = {device_label: document.getElementById("label").value};
    if (secret) payload.secret = secret;
    else payload.code = code;
    const response = await fetch("/pair", {
      method: "POST", headers: {"Content-Type": "application/json"},
      credentials: "omit", cache: "no-store", body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) {
      refusal = (result && result.error && result.error.code) || "refused";
      throw new Error(refusal);
    }
    secret = null;
    document.getElementById("code").value = "";
    document.getElementById("token").value = result.token;
    document.getElementById("token-label").hidden = false;
    message.textContent = "Paired. Keep this token private; it is shown only once.";
    if (result.scope === "app") {
      // The app reads its token from this fragment, which never reaches a server or a log.
      const fragment = new URLSearchParams({token: result.token, device: result.device_id});
      openLink.href = "/app/#" + fragment.toString();
      document.getElementById("open-app").hidden = false;
    } else {
      document.getElementById("open-app").hidden = true;
    }
  } catch (_) {
    // A link the host called spent never pairs: forget it, so the code the desktop shows next is what Pair sends,
    // and no further try with the dead link counts toward the host's lock.
    if (refusal === "invalid_pairing" && usedSecret) secret = null;
    message.textContent = refusalWords(refusal, usedSecret);
    if (savedPairing) offerSavedPairing();
    button.disabled = false;
  }
});
