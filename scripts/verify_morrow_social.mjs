import assert from "node:assert/strict";
import {build} from "../browser_extension/app/node_modules/esbuild/lib/main.js";
import {fileURLToPath} from "node:url";
process.on("uncaughtException", error => {console.error(error.message); process.exitCode = 1;});

const reads = [];
const writes = [];
const storage = {get: async defaults => ({...defaults, shouldOpenPopupOnSent: false}), set: async value => writes.push(value)};
globalThis.self = globalThis;
globalThis.chrome = {
  runtime: {getManifest: () => ({version: "2.3.6"})},
  storage: {session: storage, local: storage},
  i18n: {getMessage: key => key},
  cookies: {getAll: async query => {reads.push(query.url); return [{name: "c_user", value: "test-user"}, {name: "xs", value: "test-session"}];}},
  action: {openPopup: async () => {}},
};
const bundle = await build({entryPoints: [fileURLToPath(new URL("../browser_extension/app/src/background/resource-bridge.ts", import.meta.url))], bundle: true, platform: "node", format: "esm", write: false});
const {createResourceBridge} = await import("data:text/javascript;base64," + Buffer.from(bundle.outputFiles[0].text).toString("base64"));
const sent = [];
const bridge = createResourceBridge({sendDesktopRequest: async request => {sent.push(request); return {ok: true};}});
for (const pageUrl of ["https://www.facebook.com/reel/12345", "https://www.facebook.com/stories/456/12345/", "https://www.tiktok.com/@user/video/12345", "https://facebook.com.evil.test/reel/12345"]) {
  assert.equal((await bridge.downloadPageMedia({tab: {id: 7}}, {selection: {kind: "external", pageUrl}, href: pageUrl, title: "Test video"})).ok, true);
}
assert.equal(reads.length, 3);
assert.equal(sent[0].payload.headers.cookie, "c_user=test-user; xs=test-session");
assert.equal(sent[1].payload.url, "https://www.facebook.com/stories/456/12345/");
assert.equal(sent[3].payload.headers.cookie, undefined);
await bridge.flushState();
assert.ok(!JSON.stringify(writes).includes("test-session"));
console.log(JSON.stringify({ok: true, routed: sent.length, scopedCookieReads: reads.length, cookiesPersistedInCaptureCache: false}));
