export function launchDesktop(): void {
  // External-protocol confirmation can be clipped inside an action popup.
  // Launch from a full tab with a fresh user gesture instead.
  void chrome.tabs.create({ url: chrome.runtime.getURL("launch.html") }).then(() => window.close());
}
