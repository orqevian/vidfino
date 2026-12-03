import {access, cp, mkdir, readFile, writeFile, rm} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";

import {build as esbuild} from "esbuild";
import {build as viteBuild} from "vite";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const appRoot = path.resolve(__dirname, "..");
const upstreamDir = path.resolve(appRoot, "../upstream");
const catchScriptDir = path.resolve(upstreamDir, "catch-script");
const upstreamContentScript = path.resolve(upstreamDir, "js/content-script.js");
const firefoxAddonId = "ghostdownloader@github.com";
const isStore = process.argv.includes("--store");
process.env.VIDFINO_STORE = isStore ? "true" : "false";
const manifestTemplate = JSON.parse(
  await readFile(path.resolve(appRoot, "public/manifest.json"), "utf8"),
);
const product = JSON.parse(await readFile(path.resolve(appRoot, "../../product.json"), "utf8"));
manifestTemplate.version = product.extensionVersion;
manifestTemplate.homepage_url = product.website;
// product.json is the only manually edited version source.
await writeFile(path.resolve(appRoot, "public/manifest.json"), JSON.stringify(manifestTemplate, null, 2) + "\n");
for (const filename of ["package.json", "package-lock.json"]) {
  const file = path.resolve(appRoot, filename);
  const metadata = JSON.parse(await readFile(file, "utf8"));
  metadata.version = product.extensionVersion;
  if (metadata.packages?.[""]) { metadata.packages[""].version = product.extensionVersion; }
  await writeFile(file, JSON.stringify(metadata, null, 2) + "\n");
}

const buildTargets = {
  chromium: {
    outDir: path.resolve(appRoot, "../chromium"),
    runtimeTarget: "chrome114",
  },
  firefox: {
    outDir: path.resolve(appRoot, "../firefox"),
    runtimeTarget: "firefox113",
  },
};

function createManifest(target) {
  const manifest = structuredClone(manifestTemplate);
  delete manifest.content_scripts; // Registered only after explicit privacy consent.
  manifest.host_permissions = ["http://*/*", "https://*/*"];
  if (isStore) {
    manifest.permissions = manifest.permissions.filter(p => !["cookies", "declarativeNetRequest", "tabs"].includes(p));
  }

  if (target === "firefox") {
    manifest.background = {
      scripts: ["background.js"],
      type: "module",
    };
    manifest.browser_specific_settings = {
      gecko: {
        id: firefoxAddonId,
        strict_min_version: "113.0",
        data_collection_permissions: {
          required: ["browsingActivity", "websiteContent"],
        },
      },
    };
    delete manifest.minimum_chrome_version;
    delete manifest.side_panel;
    manifest.permissions = manifest.permissions.filter(p => p !== "sidePanel");
    return manifest;
  }

  manifest.background = {
    service_worker: "background.js",
    type: "module",
  };
  manifest.minimum_chrome_version = "114";
  delete manifest.browser_specific_settings;
  return manifest;
}

try {
  await access(catchScriptDir);
  await access(upstreamContentScript);
} catch {
  throw new Error(
    "Missing browser_extension/upstream files. Run `git submodule update --init --recursive browser_extension/upstream` first.",
  );
}

for (const [target, config] of Object.entries(buildTargets)) {
  if (isStore && target !== "chromium") { continue; }
  if (isStore) { config.outDir = path.resolve(appRoot, "../chromium-store"); }
  process.env.GD4B_BROWSER_TARGET = target;
  const define = {__VIDFINO_STORE__: JSON.stringify(isStore)};

  await viteBuild({
    configFile: path.resolve(appRoot, "vite.config.ts"),
    mode: "production",
    define,
    build: {
      outDir: config.outDir,
      emptyOutDir: true,
      target: config.runtimeTarget,
    },
  });
  if (isStore) {
    const generated = path.resolve(config.outDir, "catch-script");
    if (path.dirname(generated) !== path.resolve(appRoot, "../chromium-store")) { throw new Error("Unexpected Store build path"); }
    await rm(generated, {recursive: true, force: true});
  }

  await esbuild({
    entryPoints: [path.resolve(appRoot, "src/background.ts")],
    define,
    bundle: true,
    format: "esm",
    target: config.runtimeTarget,
    platform: "browser",
    outfile: path.resolve(config.outDir, "background.js"),
  });

  await esbuild({
    entryPoints: [path.resolve(appRoot, "src/content-script.ts")],
    define,
    bundle: true,
    format: "iife",
    target: config.runtimeTarget,
    platform: "browser",
    outfile: path.resolve(config.outDir, "content-script.js"),
  });

  // GD3's own page-media probe (MAIN world) and download button (ISOLATED world). Authored
  // in TS under src/page-media — kept out of the vendored catch-script/ directory on purpose.
  if (!isStore) { await esbuild({
    entryPoints: [path.resolve(appRoot, "src/page-media/attribution/mse-probe.ts")],
    define,
    bundle: true,
    format: "iife",
    target: config.runtimeTarget,
    platform: "browser",
    outfile: path.resolve(config.outDir, "page-media-probe.js"),
  }); }

  await esbuild({
    entryPoints: [path.resolve(appRoot, "src/page-media/media-button/media-button.ts")],
    define,
    bundle: true,
    format: "iife",
    target: config.runtimeTarget,
    platform: "browser",
    outfile: path.resolve(config.outDir, "page-media-overlay.js"),
  });

  await mkdir(config.outDir, { recursive: true });
  await cp(path.resolve(appRoot, "../../LICENSE"), path.resolve(config.outDir, "LICENSE"));
  await cp(path.resolve(appRoot, "../../LICENSES.html"), path.resolve(config.outDir, "LICENSES.html"));
  await cp(path.resolve(appRoot, "../../PRIVACY.html"), path.resolve(config.outDir, "PRIVACY.html"));
  await cp(path.resolve(upstreamDir, "LICENSE"), path.resolve(config.outDir, "LICENSE-CAT-CATCH"));
  if (!isStore) {
    await cp(catchScriptDir, path.resolve(config.outDir, "catch-script"), { recursive: true });
    const original = await readFile(upstreamContentScript, "utf8");
    const heartbeat = /    \/\/ Heart Beat[\s\S]*?    function secToTime/;
    if (!heartbeat.test(original)) { throw new Error("Review the updated upstream content lifecycle before building"); }
    // VidFino modification: MV3 events/WebSocket already wake the worker. The
    // upstream recursive heartbeat reconnects into invalid contexts on Reload.
    const patched = original.replace(heartbeat, "    // VidFino: no recursive heartbeat port.\n    function secToTime")
      .replaceAll("chrome.runtime.sendMessage(", "sendMessage(")
      .replace('window.addEventListener("message", (event) => {', `window.addEventListener("message", (event) => {
        try { if (!chrome.runtime?.id) { return; } } catch { return; }`)
      .replace("(function () {", `(function () {
    // VidFino: obsolete content contexts stop sending after extension Reload.
    const sendMessage = (message) => {
        try {
            if (!chrome.runtime?.id) { return; }
            const pending = chrome.runtime.sendMessage(message);
            pending?.catch(() => {});
        } catch { /* Extension context invalidated. */ }
    };`);
    await writeFile(path.resolve(config.outDir, "cat-catch-content-script.js"), patched);
  }
  await writeFile(
    path.resolve(config.outDir, "manifest.json"),
    `${JSON.stringify(createManifest(target), null, 2)}\n`,
  );
}

delete process.env.GD4B_BROWSER_TARGET;
