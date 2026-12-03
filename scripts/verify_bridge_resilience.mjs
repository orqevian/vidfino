// Deterministic failure/backoff checks of the actual bridge, without browser profiles.
import assert from "node:assert/strict";
import {readFile, writeFile, mkdir} from "node:fs/promises";
import {resolve} from "node:path";
import {build} from "../browser_extension/app/node_modules/esbuild/lib/main.js";
await mkdir(resolve("verification"), {recursive: true});

let now = 0, timerId = 0, sockets = [], timers = new Map(), behavior = "refused";
const realNow = Date.now;
globalThis.self = globalThis;
Date.now = () => now;
globalThis.setTimeout = (callback, delay = 0) => {
  const id = ++timerId; timers.set(id, {at: now + delay, callback}); return id;
};
globalThis.clearTimeout = id => timers.delete(id);
const drain = async () => { for (let i = 0; i < 20; i++) await Promise.resolve(); };
async function advance(ms) {
  const until = now + ms;
  while (true) {
    await drain();
    const next = [...timers].filter(([,t]) => t.at <= until).sort((a,b) => a[1].at-b[1].at)[0];
    if (!next) break;
    now = next[1].at; timers.delete(next[0]); next[1].callback();
  }
  now = until; await drain();
}
class Socket extends EventTarget {
  static OPEN = 1;
  readyState = 0;
  constructor(url) {
    super();
    if (behavior === "constructor") throw new SyntaxError("Invalid URL");
    sockets.push(this); this.url = url;
    queueMicrotask(() => {
      if (behavior === "refused") { this.dispatchEvent(new Event("error")); this.close(); }
      else { this.readyState = 1; this.dispatchEvent(new Event("open")); }
    });
  }
  send(raw) {
    if (behavior === "send") throw new Error("Socket closed while sending");
    const request = JSON.parse(raw);
    if (request.type === "hello" && ["unauthorized","protocol_mismatch"].includes(behavior)) {
      queueMicrotask(() => this.dispatchEvent(new MessageEvent("message", {data: JSON.stringify({type:"error",code:behavior,message:"配对令牌无效"})})));
    }
    if (request.type === "pair_request" && ["pair_busy","pair_rejected"].includes(behavior)) {
      queueMicrotask(() => this.dispatchEvent(new MessageEvent("message", {data: JSON.stringify({type:"pair_result",ok:false,message:behavior==="pair_busy"?"已有配对请求待处理":"已拒绝配对请求"})})));
    }
    if (request.type === "hello" && behavior === "success") {
      queueMicrotask(() => this.dispatchEvent(new MessageEvent("message", {data: JSON.stringify({type:"hello_ack",appVersion:"4.6.2"})})));
    }
  }
  close() {
    if (this.readyState === 3) return;
    this.readyState = 3;
    queueMicrotask(() => this.dispatchEvent(new Event("close")));
  }
}
globalThis.WebSocket = Socket;
let storage = {};
globalThis.chrome = {
  i18n:{getMessage:key=>key},
  storage:{local:{get:async defaults=>({...defaults,...storage}),set:async values=>Object.assign(storage,values)}},
  runtime:{getManifest:()=>({version:"1.0.0"})},alarms:{create(){}}
};
async function loadModule(source) {
  const bundled = await build({stdin:{contents:source,resolveDir:resolve("browser_extension/app/src/background"),loader:"ts"},bundle:true,platform:"node",format:"esm",write:false});
  return import("data:text/javascript;base64,"+Buffer.from(bundled.outputFiles[0].text).toString("base64"));
}
const current = await loadModule(await readFile("browser_extension/app/src/background/desktop-bridge.ts","utf8"));
async function fresh(module = current, token = "test-token") {
  timers.clear(); now = 0; sockets = []; behavior = "refused";
  storage = {pairToken:token,desktopServerUrl:"ws://127.0.0.1:14370",shouldAutoSelectPort:true};
  const bridge = module.createDesktopBridge(); await bridge.loadPersistentState(); return bridge;
}
async function failedPolls(module) {
  const bridge = await fresh(module);
  for (let i=0;i<60;i++) { await bridge.connect(); await advance(1000); }
  return sockets.length;
}
try {
  const results = {};
  results.failedSocketsPerMinuteAfter = await failedPolls(current);
  assert.ok(results.failedSocketsPerMinuteAfter <= 10, results.failedSocketsPerMinuteAfter);
  let bridge = await fresh();
  await bridge.connect();
  const first = sockets.length;
  await bridge.connect();
  assert.equal(sockets.length,first,"ordinary polling must respect backoff");
  await bridge.connect(true);
  assert.ok(sockets.length>first,"manual retry must bypass backoff");
  results.manualRetry = true;
  for (const mode of ["constructor","send","silent"]) {
    bridge = await fresh(); behavior=mode;
    let done=false;
    const pending=bridge.connect().then(()=>{done=true});
    await drain(); await advance(5001); await pending;
    assert.ok(done);
    assert.equal(bridge.buildSnapshot().connectionState,"disconnected");
    results[mode+"Handled"]=true;
  }
  bridge=await fresh(current,"");
  await bridge.connect();
  assert.equal(bridge.buildSnapshot().connectionState,"missing_token");
  assert.equal(bridge.buildSnapshot().connectionMessage,"localAppUnavailable");
  results.noTokenOfflineHandled=true;
  for (const [mode,key,token] of [["unauthorized","errorInvalidPairToken","test-token"],
      ["protocol_mismatch","errorProtocolMismatch","test-token"],
      ["pair_busy","pendingPairing",""],["pair_rejected","errorPairingRejected",""]]) {
    bridge=await fresh(current,token);behavior=mode;
    await bridge.connect(false,false);
    assert.equal(bridge.buildSnapshot().connectionMessage,key);
  }
  results.legacyChinesePairMessagesLocalized=true;
  bridge=await fresh(); await bridge.connect(); behavior="success";
  await advance(2501);
  assert.ok(bridge.isReady(),"app starting after extension must reconnect");
  results.recovery=true;
  if (process.env.BRIDGE_BASELINE) {
    const baseline=await loadModule(await readFile(process.env.BRIDGE_BASELINE,"utf8"));
    results.failedSocketsPerMinuteBefore=await failedPolls(baseline);
    assert.ok(results.failedSocketsPerMinuteBefore>results.failedSocketsPerMinuteAfter*5);
  }
  await writeFile("verification/bridge-resilience.json",JSON.stringify(results,null,2));
  console.log(JSON.stringify({passed:true,...results}));
} finally {
  Date.now=realNow;
}
