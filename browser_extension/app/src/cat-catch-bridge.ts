import {extensionAlive, onContextInvalidated, sendContentMessage} from "./shared/content-runtime";

// Separate from the page-media controller so cat-catch's message lifecycle stays
// decoupled from our attribution lifecycle.

export function installCatCatchBridge(): void {
  const lifecycle = new AbortController();
  onContextInvalidated(() => lifecycle.abort());
  window.addEventListener("message", (event) => {
    if (!extensionAlive()) { return; }
    const payload = event.data;
    if (!payload || typeof payload !== "object" || payload.action !== "catCatchToBackground") {
      return;
    }
    void sendContentMessage({
      type: "bridge_page_command",
      payload,
    });
  }, {signal: lifecycle.signal});
}
