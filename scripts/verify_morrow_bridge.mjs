// Real bridge code and WebSocket transport; only Chrome's storage/i18n APIs are
// replaced for this integration runner. No browser profile is read or changed.
import {build} from "../browser_extension/app/node_modules/esbuild/lib/main.js";
import {performance} from "node:perf_hooks";
import {fileURLToPath} from "node:url";

const state = {
  pairToken: process.env.MORROW_TEST_TOKEN,
  desktopServerUrl: process.env.MORROW_TEST_URL,
  shouldAutoSelectPort: false,
};
const storage = {
  get: async defaults => ({...defaults, ...state}),
  set: async values => Object.assign(state, values),
};
globalThis.self = globalThis;
globalThis.chrome = {
  i18n: {getMessage: key => key},
  storage: {local: storage, session: storage},
  runtime: {getManifest: () => ({version: "2.3.5"})},
  alarms: {create: () => {}},
};

const bundle = await build({
  entryPoints: [fileURLToPath(new URL("../browser_extension/app/src/background/desktop-bridge.ts", import.meta.url))],
  bundle: true, platform: "node", format: "esm", write: false,
});
const {createDesktopBridge} = await import("data:text/javascript;base64," + Buffer.from(bundle.outputFiles[0].text).toString("base64"));
const events = [];
let resolved = false;
let notifiedBeforeResolution = false;
const started = performance.now();
const bridge = createDesktopBridge({onConnectionChanged: next => {
  if ("token" in next) throw new Error("Connection notification exposed the pairing token");
  events.push({...next, elapsedMs: Math.round(performance.now() - started)});
  if (next.connectionState === "connected" && !resolved) notifiedBeforeResolution = true;
}});
await bridge.loadPersistentState();
await bridge.connect(false, false);
resolved = true;
const waitForReconnect = process.env.MORROW_TEST_RECONNECT === "1";
if (waitForReconnect) {
  const deadline = performance.now() + 8000;
  while (!bridge.isReady() && performance.now() < deadline) await new Promise(resolve => setTimeout(resolve, 20));
}
console.log(JSON.stringify({
  connected: bridge.isReady(), notifiedBeforeResolution,
  events, elapsedMs: Math.round(performance.now() - started),
}));
process.exit(bridge.isReady() ? 0 : 1);
