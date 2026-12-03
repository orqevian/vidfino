import assert from "node:assert/strict";
import {readFile, readdir} from "node:fs/promises";
import {build} from "../browser_extension/app/node_modules/esbuild/lib/main.js";
import {fileURLToPath} from "node:url";
import vm from "node:vm";

const root = new URL("../", import.meta.url);
const source = path => fileURLToPath(new URL(`browser_extension/app/src/${path}`, root));
async function load(path, store = false) {
  const result = await build({entryPoints:[source(path)], bundle:true, write:false, format:"esm", platform:"node",
    define:{__VIDFINO_STORE__:JSON.stringify(store)}});
  return import("data:text/javascript;base64," + Buffer.from(result.outputFiles[0].text).toString("base64") + `#${path}-${store}`);
}
let state = {};
const storage = {
  async get(defaults) {return typeof defaults === "string" ? {[defaults]:structuredClone(state[defaults])} : {...defaults,...structuredClone(state)};},
  async set(value) {Object.assign(state,structuredClone(value));},
};
globalThis.chrome = {storage:{session:storage}, i18n:{getMessage:key=>key},runtime:{getManifest:()=>({version:"1.0.0"})}};
const queue = await load("background/task-queue.ts");
await Promise.all(Array.from({length:20},(_,id)=>queue.enqueue({id})));
assert.equal(await queue.pendingCount(),20);
assert.equal(new Set(state.pendingTasks.map(entry=>entry.payload.id)).size,20);
state = {pendingTasks:[{id:"old"}]};
await queue.flush(async payload => {assert.equal(payload.id,"old");await queue.enqueue({id:"new"});return {ok:true};});
assert.deepEqual(state.pendingTasks.map(entry=>entry.payload.id),["new"]);
let sends=0, release;
const hold = new Promise(resolve=>release=resolve);
const first = queue.flush(async()=>{sends++; await hold;return {ok:true};});
const second = queue.flush(async()=>{sends++;return {ok:true};});
release(); await Promise.all([first,second]);
assert.equal(sends,1); assert.equal(await queue.pendingCount(),0);
await queue.enqueue({id:"retry"});
await queue.flush(async()=>{throw new Error("offline");});
assert.equal(await queue.pendingCount(),1);
await queue.flush(async()=>({ok:false}));
assert.equal(await queue.pendingCount(),1);
await queue.flush(async()=>({ok:true}));
assert.equal(await queue.pendingCount(),0);
await Promise.all(Array.from({length:100},(_,id)=>queue.enqueue({id})));
await assert.rejects(()=>queue.enqueue({id:101}),/queueFull/);
assert.equal(await queue.pendingCount(),100);

let cookieReads=0;
globalThis.chrome.cookies={getAll:async()=>{cookieReads++;return [{name:"session",value:"secret"}];}};
const policy = await load("shared/distribution.ts",true);
for (const url of ["https://youtube.com/watch?v=test","https://m.youtube.com/shorts/1","https://a.googlevideo.com/file","https://youtu.be/test","file:///secret","https://youtubei.googleapis.com/data"]) {
  assert.equal(policy.isAllowedResource(url),false,url);
}
assert.equal(policy.isAllowedResource("https://example.com/video.mp4"),true);
assert.equal(policy.isAllowedResource("https://notyoutube.com/video.mp4"),true);
assert.throws(()=>policy.prepareDownloadTask({payload:{url:"https://a.googlevideo.com/video"}}),/storeUnsupported/);
assert.deepEqual(policy.prepareDownloadTask({payload:{url:"https://example.com/video",headers:{Cookie:"secret",Authorization:"secret",referer:"https://example.com"},decryptionKeys:["secret"]}}),
  {payload:{url:"https://example.com/video",headers:{Cookie:"secret",Authorization:"secret",referer:"https://example.com"}}});
assert.deepEqual(policy.prepareDownloadTask({payload:{resources:[{url:"https://example.com/video",headers:{Cookie:"secret"}}]}}),
  {payload:{resources:[{url:"https://example.com/video",headers:{Cookie:"secret"}}]}});
const cache = await load("background/resource-cache.ts",true);
assert.deepEqual(cache.selectAllowedHeaders({Cookie:"secret",Authorization:"Bearer secret","X-Auth":"secret",referer:"https://example.com",accept:"video/mp4",host:"other.example",connection:"keep-alive"}),
  {cookie:"secret",authorization:"Bearer secret","x-auth":"secret",referer:"https://example.com",accept:"video/mp4"});
const social = await load("shared/social.ts",true);
assert.deepEqual(await social.socialHeaders("https://www.facebook.com/reel/123",{referer:"https://example.com",Cookie:"secret",Authorization:"secret"}),{referer:"https://example.com",Cookie:"secret",Authorization:"secret"});
assert.equal(cookieReads,0);
const browserSpec=await load("shared/browser.ts",true);
assert.deepEqual(browserSpec.onSendHeadersExtraInfoSpec(),["requestHeaders","extraHeaders"]);
assert.deepEqual(browserSpec.onResponseStartedExtraInfoSpec(),["responseHeaders","extraHeaders"]);
assert.equal(policy.PRIVACY_CONSENT_KEY,"privacyConsentV2");

// Both synchronous invalid-context throws and asynchronous messaging failures
// must resolve safely, clean up once, and stop sending from old page scripts.
const previousChrome = globalThis.chrome;
for (const asyncFailure of [false,true]) {
  let sends=0,cleaned=0;
  globalThis.chrome={runtime:{id:"test",sendMessage:()=>{
    sends++;
    const error=new Error("Extension context invalidated.");
    if(asyncFailure){return Promise.reject(error);}throw error;
  }},i18n:{getMessage:()=>{throw new Error("Should not translate after invalidation");}}};
  const lifecycle=await load("shared/content-runtime.ts",asyncFailure);
  lifecycle.onContextInvalidated(()=>cleaned++);
  assert.equal(await lifecycle.sendContentMessage({type:"test"}),undefined);
  assert.equal(await lifecycle.sendContentMessage({type:"test"}),undefined);
  assert.equal(lifecycle.contentText("test"),"");
  assert.equal(sends,1);assert.equal(cleaned,1);assert.equal(lifecycle.extensionAlive(),false);
}
globalThis.chrome=previousChrome;

// Run the actual background with a small Chrome API double: no capture, injection
// or sockets before consent; page-origin consent is rejected; extension consent activates.
const event = () => ({listeners:[],addListener(fn){this.listeners.push(fn);}});
for (const store of [false,true]) {
  state=store?{privacyConsentV1:true}:{}; // Prior no-auth consent must not enable new Store capture.
  const consentKey=store?"privacyConsentV2":"privacyConsentV1";
  const scripts=[], injections=[], sockets=[];
  const api={
    i18n:{getMessage:key=>key}, management:{getSelf:async()=>({installType:"normal"})},
    storage:{local:storage,session:storage,onChanged:event()},
    runtime:{id:"test-extension",getURL:path=>`chrome-extension://test-extension/${path}`,
      getManifest:()=>({version:"1.0.0"}),onMessage:event(),onInstalled:event(),onConnect:event(),onSuspend:event(),sendMessage:async()=>({})},
    alarms:{onAlarm:event(),create(){}},contextMenus:{create(){},onClicked:event()},
    tabs:{query:async()=>[{id:1,url:"https://example.com"}],get:async()=>({id:1,url:"https://example.com"}),
      onActivated:event(),onRemoved:event(),sendMessage:async()=>({})},
    windows:{WINDOW_ID_NONE:-1,onFocusChanged:event()},
    webNavigation:{onCommitted:event(),onCompleted:event()},
    webRequest:{onSendHeaders:event(),onResponseStarted:event()},
    downloads:{onDeterminingFilename:event(),onCreated:event()},
    scripting:{getRegisteredContentScripts:async()=>structuredClone(scripts),
      unregisterContentScripts:async({ids})=>{assert.ok(ids.every(id=>scripts.some(script=>script.id===id)));for(let i=scripts.length-1;i>=0;i--){if(ids.includes(scripts[i].id))scripts.splice(i,1);}},
      registerContentScripts:async value=>{assert.ok(!value.some(script=>scripts.some(existing=>existing.id===script.id)));scripts.push(...value);},
      executeScript:async value=>{injections.push(value);return [];},},
    action:{setIcon(){},openPopup:async()=>{}},
  };
  const bundle=await build({entryPoints:[source("background.ts")],bundle:true,write:false,format:"iife",platform:"browser",
    define:{__VIDFINO_STORE__:JSON.stringify(store)}});
  const context={chrome:api,crypto,URL,console,structuredClone,atob,
    fetch:async()=>{throw new Error("no external requests");},
    setTimeout:()=>1,clearTimeout(){},setInterval:()=>1,clearInterval(){},
    WebSocket:class {constructor(url){sockets.push(url);throw new Error("offline");}}};
  context.self=context;
  vm.runInNewContext(bundle.outputFiles[0].text,context);
  const drain=async()=>{for(let i=0;i<100;i++)await Promise.resolve();};
  await drain();
  assert.equal(scripts.length,0);assert.equal(injections.length,0);assert.equal(sockets.length,0);
  api.webRequest.onSendHeaders.listeners[0]({url:"https://example.com",method:"GET",requestHeaders:[{name:"Cookie",value:"secret"}]});
  await drain();assert.equal(state.bridgeHeaderSnapshots,undefined);
  const listener=api.runtime.onMessage.listeners[0];
  listener({type:"privacy_accept"},{id:"test-extension",url:"https://evil.example"},()=>{});
  await drain();assert.equal(state[consentKey],undefined);
  const approved=await new Promise(resolve=>listener({type:"privacy_accept"},{id:"test-extension",url:api.runtime.getURL("popup.html")},resolve));
  assert.equal(approved.ok,true);await drain();
  assert.equal(state[consentKey],true);
  assert.equal(scripts.length,store?1:2);
  assert.ok(injections.length>0);
  if(store){assert.ok(!scripts.flatMap(script=>script.js).some(file=>/cat-catch|probe/.test(file)));}
  const ownPageState=await new Promise(resolve=>listener({type:"popup_get_state",view:"tasks"},
    {id:"test-extension",url:api.runtime.getURL("popup.html"),tab:{id:2,url:api.runtime.getURL("popup.html")}},resolve));
  assert.ok(ownPageState.taskCounters); // Store URL filters must not reject our own UI.
  vm.runInNewContext(bundle.outputFiles[0].text,{...context});
  await drain();
  assert.equal(scripts.length,store?1:2); // Suspension/restart re-registers only existing IDs.
}

const product=JSON.parse(await readFile(new URL("product.json",root),"utf8"));
for(const folder of ["chromium","chromium-store"]){
  const dir=new URL(`browser_extension/${folder}/`,root);
  const manifest=JSON.parse(await readFile(new URL("manifest.json",dir),"utf8"));
  assert.equal(manifest.version,product.extensionVersion);assert.equal(manifest.manifest_version,3);
  assert.equal(manifest.content_scripts,undefined);
  await readFile(new URL("PRIVACY.html",dir));
  for(const filename of await readdir(new URL("assets/",dir))){
    if(filename.endsWith(".js")){assert.ok(!(await readFile(new URL("assets/"+filename,dir),"utf8")).includes("slider-vertical"));}
  }
  if(folder==="chromium"){
    const legacy=await readFile(new URL("cat-catch-content-script.js",dir),"utf8");
    assert.ok(!legacy.includes("Port.onDisconnect.addListener(connect)"));
    assert.ok(legacy.includes("if (!chrome.runtime?.id)"));
  }
  if(folder==="chromium-store"){
    for(const p of ["cookies","tabs","declarativeNetRequest"]){assert.ok(!manifest.permissions.includes(p));}
    const files=await readdir(dir);assert.ok(!files.includes("catch-script")&&!files.includes("cat-catch-content-script.js")&&!files.includes("page-media-probe.js"));
  }
}
console.log(JSON.stringify({passed:true,queueRaces:true,queueRetryAndCapacity:true,storeCookieStoreReads:cookieReads,
  observedAuthHeadersPreserved:true,renewedStoreConsentRequired:true,storeResourcePolicy:true,
  consentBeforeCapture:true,forgedConsentRejected:true,variants:2,productVersion:product.version}));
