import type {
    CommandResult,
    TaskSummary,
    PopupState,
    PopupView,
} from "./shared/types";
import type {PopupCommand} from "./shared/popup-protocol";
import {socialHeaders} from "./shared/social";
import {IS_STORE_BUILD, isAllowedResource, prepareDownloadTask, PRIVACY_CONSENT_KEY} from "./shared/distribution";
import {createDesktopBridge} from "./background/desktop-bridge";
import {createFeatureBridge} from "./background/feature-bridge";
import {createMediaBridge} from "./background/media-bridge";
import {createResourceBridge} from "./background/resource-bridge";
import {
    IS_MEDIA_BUTTON_ENABLED_KEY,
    MIN_TAKE_SIZE_KB_KEY,
    SKIP_EXTENSIONS_KEY,
    SKIP_DOMAINS_KEY,
    SHOULD_TAKE_UNKNOWN_SIZE_KEY,
    SHOULD_TAKE_DOWNLOADS_KEY,
} from "./background/constants";
import {
    cancelDownload,
    eraseDownloadFromHistory,
    findTab,
    loadLocalState,
    openActionPopup,
    queryTabs,
} from "./background/chrome-helpers";
import {onResponseStartedExtraInfoSpec, onSendHeadersExtraInfoSpec, supportsDownloadDeterminingFilename,} from "./shared/browser";
import {domainFromUrl} from "./shared/utils";
import {loadBaseIcons, updateIconForTasks} from "./background/icon-progress";
import {enqueue, flush, pendingCount} from "./background/task-queue";

let hasPrivacyConsent = false;
let isActivated = false;

async function activateCapture(): Promise<void> {
  if (!hasPrivacyConsent || isActivated) { return; }
  isActivated = true;
  try {
    const registered = await chrome.scripting.getRegisteredContentScripts();
    const ownIds = registered.filter(script => ["vidfino-page", "vidfino-probe"].includes(script.id)).map(script => script.id);
    if (ownIds.length) { await chrome.scripting.unregisterContentScripts({ids: ownIds}); }
    const scripts: chrome.scripting.RegisteredContentScript[] = [{
      id: "vidfino-page", matches: ["http://*/*", "https://*/*"], allFrames: true,
      js: IS_STORE_BUILD ? ["content-script.js", "page-media-overlay.js"]
        : ["cat-catch-content-script.js", "content-script.js", "page-media-overlay.js"],
      runAt: "document_idle", persistAcrossSessions: false,
      excludeMatches: IS_STORE_BUILD ? ["*://*.youtube.com/*", "*://youtu.be/*", "*://*.youtube-nocookie.com/*", "*://*.googlevideo.com/*"] : [],
    }];
    if (!IS_STORE_BUILD) {
      scripts.push({id: "vidfino-probe", matches: ["http://*/*", "https://*/*"],
        js: ["page-media-probe.js"], world: "MAIN", runAt: "document_start",
        allFrames: true, persistAcrossSessions: false});
    }
    await chrome.scripting.registerContentScripts(scripts);
    if (!IS_STORE_BUILD) { await featureBridge.loadPersistentState(); }
    await resourceBridge.loadPersistentState();
    const activeTabId = await resourceBridge.currentTabId();
    if (activeTabId != null) { void injectMediaButton(activeTabId); }
    void desktopBridge.connect();
    desktopBridge.setupReconnectAlarm();
  } catch (error) {
    isActivated = false;
    throw error;
  }
}

function parseExtensions(raw: string): Set<string> {
  const result = new Set<string>();
  for (const part of raw.split(",")) {
    const ext = part.trim().replace(/^\./, "").toLowerCase();
    if (ext) { result.add(ext); }
  }
  return result;
}

async function flushQueue(): Promise<void> {
  const results = await flush((payload) => desktopBridge.sendRequest<CommandResult>(prepareDownloadTask(payload)));
  await openActionPopup(...results);
}

async function sendTaskOrEnqueue<T extends CommandResult>(payload: Record<string, unknown>, timeoutMs?: number): Promise<T> {
  if (!hasPrivacyConsent) { throw new Error(chrome.i18n.getMessage("privacyRequired")); }
  payload = prepareDownloadTask(payload);
  const resource = payload.payload as Record<string, unknown> | undefined;
  if (resource && [resource.url, resource.pageUrl].some(url => typeof url === "string" && url && !isAllowedResource(url))) {
    return {ok: false, message: chrome.i18n.getMessage("storeUnsupported")} as T;
  }
  if (desktopBridge.isReady()) {
    try {
      return await desktopBridge.sendRequest<T>(payload, timeoutMs);
    } catch (error) {
      if (desktopBridge.isReady()) {
        throw error;
      }
    }
  }
  await enqueue(payload);
  void desktopBridge.connect();
  return { ok: true, message: chrome.i18n.getMessage("taskQueued") } as T;
}

const openWhenDoneIds = new Set<string>();

function onTaskSnapshotChanged(tasks: TaskSummary[]): void {
  updateIconForTasks(tasks);
  void chrome.runtime.sendMessage({
    type: "desktop_tasks_changed",
    tasks: tasks.map(task => ({ ...task, shouldOpenWhenDone: openWhenDoneIds.has(task.taskId) })),
    taskCounters: buildTaskCounters(tasks),
  }).catch(() => {
    // No popup is listening while it is closed.
  });
  for (const task of tasks) {
    if (task.status === "completed" && openWhenDoneIds.has(task.taskId)) {
      openWhenDoneIds.delete(task.taskId);
      void desktopBridge.sendRequest({
        type: "task_action",
        taskId: task.taskId,
        action: "open_file",
      });
    }
  }
}

const desktopBridge = createDesktopBridge({
  onTaskSnapshotChanged,
  onConnectionChanged: (state) => {
    void chrome.runtime.sendMessage({ type: "desktop_connection_changed", ...state }).catch(() => {
      // There may be no popup open to receive this state change.
    });
  },
  onConnected: () => void flushQueue(),
});
const resourceBridge = createResourceBridge({
  sendDesktopRequest: (payload) => sendTaskOrEnqueue(payload),
});
const featureBridge = createFeatureBridge();
const mediaBridge = createMediaBridge();

let shouldTakeDownloads = true;
let isMediaButtonEnabled = true;
let minTakeSizeKB = 0;
let shouldTakeUnknownSize = true;
let skipExtensions: Set<string> = new Set();
let skipDomains: Set<string> = new Set();

function toImageFilename(url: string): string {
  try {
    const segments = new URL(url).pathname.split("/").filter(Boolean).map(decodeURIComponent);
    const basename = segments.pop() || "";
    if (basename && /\.\w{2,5}$/.test(basename)) {
      const parent = segments.pop();
      const name = parent ? `${parent}_${basename}` : basename;
      return name.slice(0, 160);
    }
  } catch { /* invalid URL */ }
  return "";
}

async function injectMediaButton(tabId: number) {
  if (!hasPrivacyConsent || !isMediaButtonEnabled) {
    return;
  }
  const tab = await findTab(tabId);
  if (!tab?.url || !isAllowedResource(tab.url)) {
    return;
  }

  try {
    await chrome.scripting.executeScript({
      files: ["content-script.js", "page-media-overlay.js"],
      injectImmediately: false,
      target: { tabId, allFrames: true },
    });
  } catch {
    // chrome:// and similar reject injection.
  }
}

async function setMediaButtonEnabled(enabled: boolean) {
  isMediaButtonEnabled = enabled;
  await chrome.storage.local.set({ [IS_MEDIA_BUTTON_ENABLED_KEY]: enabled });

  const tabs = await queryTabs({});
  for (const tab of tabs) {
    if (!tab.id || !tab.url || !/^https?:/i.test(tab.url)) {
      continue;
    }
    chrome.tabs.sendMessage(tab.id, {
      type: "media_button_set_enabled",
      enabled,
    }, () => {
      const lastError = chrome.runtime.lastError;
      if (enabled && lastError && tab.id) {
        void injectMediaButton(tab.id);
      }
    });
  }
}

function buildTaskCounters(tasks: TaskSummary[]) {
  return {
    total: tasks.length,
    active: tasks.filter((task) => task.status !== "completed").length,
    completed: tasks.filter((task) => task.status === "completed").length,
  };
}

async function buildPopupState(options: {
  preferredTabId?: number | null;
  currentView?: PopupView;
} = {}): Promise<PopupState> {
  const activeTabId = await resourceBridge.currentTabId(options.preferredTabId ?? null);
  const activeTab = activeTabId != null ? await findTab(activeTabId) : null;
  const desktopState = desktopBridge.buildSnapshot();
  const resourceState = resourceBridge.buildPopupStateData(activeTabId, activeTab);

  const mediaPanelState = await mediaBridge.buildPanelState(
    options.currentView === "advanced" ? activeTabId : null,
  );

  return {
    connectionState: desktopState.connectionState,
    connectionMessage: desktopState.connectionMessage,
    desktopVersion: desktopState.desktopVersion,
    token: desktopState.token,
    serverUrl: desktopState.serverUrl,
    shouldTakeDownloads,
    isMediaButtonEnabled,
    tasks: desktopState.tasks.map((t) => ({ ...t, shouldOpenWhenDone: openWhenDoneIds.has(t.taskId) })),
    taskCounters: buildTaskCounters(desktopState.tasks),
    tabId: activeTabId,
    featureStates: featureBridge.createFeatureStateMap(activeTabId),
    mediaItems: mediaPanelState.mediaItems,
    mediaPlaybackState: mediaPanelState.playbackState,
    pendingTaskCount: await pendingCount(),
    ...resourceState,
  };
}

async function setupBackground() {
  const localState = await loadLocalState<{
    [PRIVACY_CONSENT_KEY]: boolean;
    [SHOULD_TAKE_DOWNLOADS_KEY]: boolean;
    [IS_MEDIA_BUTTON_ENABLED_KEY]: boolean;
    [MIN_TAKE_SIZE_KB_KEY]: number;
    [SHOULD_TAKE_UNKNOWN_SIZE_KEY]: boolean;
    [SKIP_EXTENSIONS_KEY]: string;
    [SKIP_DOMAINS_KEY]: string[];
  }>({
    [PRIVACY_CONSENT_KEY]: false,
    [SHOULD_TAKE_DOWNLOADS_KEY]: true,
    [IS_MEDIA_BUTTON_ENABLED_KEY]: true,
    [MIN_TAKE_SIZE_KB_KEY]: 0,
    [SHOULD_TAKE_UNKNOWN_SIZE_KEY]: true,
    [SKIP_EXTENSIONS_KEY]: "",
    [SKIP_DOMAINS_KEY]: [],
  });

  shouldTakeDownloads = Boolean(localState[SHOULD_TAKE_DOWNLOADS_KEY] ?? true);
  isMediaButtonEnabled = Boolean(localState[IS_MEDIA_BUTTON_ENABLED_KEY] ?? true);
  minTakeSizeKB = Number(localState[MIN_TAKE_SIZE_KB_KEY]) || 0;
  shouldTakeUnknownSize = Boolean(localState[SHOULD_TAKE_UNKNOWN_SIZE_KEY] ?? true);
  skipExtensions = parseExtensions(String(localState[SKIP_EXTENSIONS_KEY] ?? ""));
  skipDomains = new Set(localState[SKIP_DOMAINS_KEY] ?? []);
  hasPrivacyConsent = localState[PRIVACY_CONSENT_KEY] === true;

  try {
    const selfInfo = await chrome.management.getSelf();
    desktopBridge.setInstallType(selfInfo.installType);
  } catch {
    desktopBridge.setInstallType("normal");
  }

  await loadBaseIcons();
  await desktopBridge.loadPersistentState();
  await activateCapture();
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "gd-download",
    title: chrome.i18n.getMessage("downloadWithMorrowFetch"),
    contexts: ["page", "link", "image", "video", "audio"],
  });
  chrome.contextMenus.create({
    id: "gd-save-as",
    title: chrome.i18n.getMessage("saveAsWithMorrowFetch"),
    contexts: ["link", "image", "video", "audio"],
  });
});

chrome.contextMenus.onClicked.addListener((info) => {
  void (async () => {
    await ready;
    if (!hasPrivacyConsent) { await chrome.action.openPopup(); return; }
    const url = info.linkUrl || info.srcUrl || info.pageUrl;
    if (!url) { return; }
    const draft = info.menuItemId === "gd-save-as";
    const headers = await socialHeaders(url, resourceBridge.headersForUrl(url, info.pageUrl ?? ""));
    const result = await sendTaskOrEnqueue({
      type: "create_task",
      source: "download",
      draft,
      title: "",
      payload: { url, headers, filename: "", size: 0, supportsRange: false },
    });
    void openActionPopup(result);
  })();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  void ready.then(() => { if (hasPrivacyConsent) { desktopBridge.onReconnectAlarm(alarm); } });
});

chrome.runtime.onConnect.addListener((port) => {
  if (port.name === "HeartBeat") {
    port.postMessage("HeartBeat");
  }
});

chrome.storage.onChanged.addListener((changes, areaName) => {
  if (areaName !== "local") {
    return;
  }
  desktopBridge.onLocalStorageChanged(changes);
  if (changes[SHOULD_TAKE_DOWNLOADS_KEY]) {
    shouldTakeDownloads = Boolean(changes[SHOULD_TAKE_DOWNLOADS_KEY].newValue ?? true);
  }
  if (changes[IS_MEDIA_BUTTON_ENABLED_KEY]) {
    isMediaButtonEnabled = Boolean(changes[IS_MEDIA_BUTTON_ENABLED_KEY].newValue ?? true);
  }
  if (changes[MIN_TAKE_SIZE_KB_KEY]) {
    minTakeSizeKB = Number(changes[MIN_TAKE_SIZE_KB_KEY].newValue) || 0;
  }
  if (changes[SHOULD_TAKE_UNKNOWN_SIZE_KEY]) {
    shouldTakeUnknownSize = Boolean(changes[SHOULD_TAKE_UNKNOWN_SIZE_KEY].newValue ?? true);
  }
  if (changes[SKIP_EXTENSIONS_KEY]) {
    skipExtensions = parseExtensions(String(changes[SKIP_EXTENSIONS_KEY].newValue ?? ""));
  }
  if (changes[SKIP_DOMAINS_KEY]) {
    skipDomains = new Set((changes[SKIP_DOMAINS_KEY].newValue as string[]) ?? []);
  }
});

chrome.tabs.onActivated.addListener((activeInfo) => {
  if (!hasPrivacyConsent) { return; }
  void resourceBridge.setLastActiveTab(activeInfo.tabId);
  void injectMediaButton(activeInfo.tabId);
});

chrome.windows.onFocusChanged.addListener((windowId) => {
  if (!hasPrivacyConsent) { return; }
  if (windowId === chrome.windows.WINDOW_ID_NONE) {
    return;
  }
  void resourceBridge.refreshActiveTabFromBrowser().then((tabId) => {
    if (tabId != null) {
      void injectMediaButton(tabId);
    }
  });
});

chrome.tabs.onRemoved.addListener((tabId) => {
  resourceBridge.onTabRemoved(tabId);
  mediaBridge.onTabRemoved(tabId);
  featureBridge.onTabRemoved(tabId);
});

chrome.webNavigation.onCommitted.addListener((details) => {
  if (!hasPrivacyConsent) { return; }
  resourceBridge.onNavigationCommitted(details);
  if (!IS_STORE_BUILD) { featureBridge.onNavigationCommitted(details); }
});

chrome.webNavigation.onCompleted.addListener((details) => {
  if (ffmpegCache.tab && details.tabId === ffmpegCache.tab) {
    self.setTimeout(() => {
      for (const item of ffmpegCache.data) {
        chrome.tabs.sendMessage(details.tabId, item);
      }
      ffmpegCache.data = [];
      ffmpegCache.tab = 0;
    }, 500);
  }
});

chrome.webRequest.onSendHeaders.addListener(
  (details) => {
    // CORS preflight shares the media URL; its access-control-request-* headers would merge into the snapshot.
    if (!hasPrivacyConsent || details.method === "OPTIONS" || !isAllowedResource(details.url)
      || (IS_STORE_BUILD && details.initiator && !isAllowedResource(details.initiator))) { return; }
    resourceBridge.onRequestHeaders(details);
  },
  { urls: ["<all_urls>"] },
  onSendHeadersExtraInfoSpec(),
);

chrome.webRequest.onResponseStarted.addListener(
  (details) => {
    if (!hasPrivacyConsent || details.method === "OPTIONS" || !isAllowedResource(details.url)
      || (IS_STORE_BUILD && details.initiator && !isAllowedResource(details.initiator))) { return; }
    void resourceBridge.captureNetworkResource(details);
  },
  { urls: ["<all_urls>"] },
  onResponseStartedExtraInfoSpec(),
);

let isBypassKeyHeld = false;
let hasBypassBeenPressed = false;
const BYPASS_TS_KEY = "bypassTs";

const ffmpegCache: { tab: number; data: Record<string, unknown>[] } = { tab: 0, data: [] };

async function shouldBypassDownload(): Promise<boolean> {
  if (isBypassKeyHeld) return true;
  if (hasBypassBeenPressed) return false;
  try {
    const result = await chrome.storage.session.get(BYPASS_TS_KEY);
    return typeof result[BYPASS_TS_KEY] === "number" && Date.now() - result[BYPASS_TS_KEY] < 2000;
  } catch {
    return false;
  }
}

async function takeBrowserDownload(
  downloadItem: chrome.downloads.DownloadItem,
  suggest?: () => void,
) {
  let isCancelled = false;
  try {
    if (await shouldBypassDownload()) {
      return;
    }

    const finalUrl = downloadItem.finalUrl || downloadItem.url;
    await ready;

    if (!hasPrivacyConsent || !shouldTakeDownloads || !isAllowedResource(finalUrl)
      || (IS_STORE_BUILD && downloadItem.referrer && !isAllowedResource(downloadItem.referrer))) {
      return;
    }

    if (skipDomains.size > 0 && downloadItem.referrer) {
      const referrerDomain = domainFromUrl(downloadItem.referrer);
      if (referrerDomain && skipDomains.has(referrerDomain)) { return; }
    }

    if (skipExtensions.size > 0) {
      const filename = downloadItem.filename || new URL(finalUrl).pathname.split("/").pop() || "";
      const ext = filename.includes(".") ? filename.split(".").pop()!.toLowerCase() : "";
      if (ext && skipExtensions.has(ext)) { return; }
    }

    if (minTakeSizeKB > 0) {
      const totalBytes = downloadItem.totalBytes ?? -1;
      if (totalBytes < 0 && !shouldTakeUnknownSize) { return; }
      if (totalBytes >= 0 && totalBytes < minTakeSizeKB * 1024) { return; }
    }

    try {
      await cancelDownload(downloadItem.id);
      isCancelled = true;
      await eraseDownloadFromHistory(downloadItem.id);
    } catch {
      // Cleanup failed but the browser will still finish the download as fallback.
    }
  } finally {
    if (!isCancelled) {
      suggest?.();
    }
  }

  await resourceBridge.routeBrowserDownload(downloadItem);
}

function sendReply(sendResponse: (response?: unknown) => void, response: Promise<unknown>) {
  void response.then(sendResponse).catch(error => sendResponse({ok: false,
    message: error instanceof Error ? error.message : chrome.i18n.getMessage("errorConnectionFailed")}));
  return true;
}

if (supportsDownloadDeterminingFilename()) {
  chrome.downloads.onDeterminingFilename.addListener((downloadItem, suggest) => {
    void takeBrowserDownload(downloadItem, suggest);
    return true;
  });
} else if (chrome.downloads.onCreated?.addListener) {
  chrome.downloads.onCreated.addListener((downloadItem) => {
    void takeBrowserDownload(downloadItem);
  });
}

// The typed receiver half of the popup command seam (shared/popup-protocol.ts): one
// exhaustive switch over the command union. Each case narrows the command to its own shape
// (no cast); the never-typed default makes a missing case a compile error.
async function runPopupCommand(command: PopupCommand): Promise<PopupState | CommandResult> {
  switch (command.type) {
    case "popup_get_state":
      return buildPopupState({
        preferredTabId: typeof command.tabId === "number" ? command.tabId : null,
        currentView: command.view,
      });
    case "popup_set_token":
      await desktopBridge.setToken(command.token.trim());
      return buildPopupState({ currentView: command.view });
    case "popup_set_server_url":
      await desktopBridge.setServerUrl(command.serverUrl);
      return buildPopupState({ currentView: command.view });
    case "popup_refresh_connection":
      await desktopBridge.connect(true);
      return buildPopupState({ currentView: command.view });
    case "popup_set_take_downloads":
      shouldTakeDownloads = command.enabled;
      await chrome.storage.local.set({ [SHOULD_TAKE_DOWNLOADS_KEY]: shouldTakeDownloads });
      return buildPopupState({ currentView: command.view });
    case "popup_set_media_button":
      await setMediaButtonEnabled(command.enabled);
      return buildPopupState({ currentView: command.view });
    case "popup_set_media_index":
      await mediaBridge.setMediaIndex(command.tabId, command.index);
      return buildPopupState({ currentView: "advanced" });
    case "popup_request_pairing":
      void desktopBridge.requestPairing();
      return { ok: true, message: chrome.i18n.getMessage("confirmPairing") };
    case "popup_task_action":
      if (command.action === "open_when_done") {
        if (openWhenDoneIds.has(command.taskId)) {
          openWhenDoneIds.delete(command.taskId);
        } else {
          openWhenDoneIds.add(command.taskId);
        }
        return { ok: true };
      }
      try {
        return await desktopBridge.sendRequest<CommandResult>({
          type: "task_action",
          taskId: command.taskId,
          action: command.action,
        });
      } catch (error) {
        return { ok: false, message: error instanceof Error ? error.message : chrome.i18n.getMessage("errorTaskActionFailed") };
      }
    case "popup_send_resource":
      return resourceBridge.sendResource(command.resourceId);
    case "popup_merge_resources":
      return resourceBridge.mergeResources(command.resourceIds);
    case "popup_toggle_feature":
      if (IS_STORE_BUILD) { return {ok: false, message: chrome.i18n.getMessage("storeUnsupported")}; }
      try {
        const infoMessage = await featureBridge.toggleFeature(command.feature, command.tabId);
        return { ok: true, message: infoMessage };
      } catch (error) {
        return { ok: false, message: error instanceof Error ? error.message : chrome.i18n.getMessage("errorFeatureToggleFailed") };
      }
    case "popup_media_action":
      try {
        const playbackState = await mediaBridge.runAction(command.action, command.value);
        return { ok: true, message: "", playbackState };
      } catch (error) {
        return { ok: false, message: error instanceof Error ? error.message : chrome.i18n.getMessage("errorMediaActionFailed") };
      }
    case "popup_send_images": {
      let count = 0;
      for (const image of command.images) {
        const filename = toImageFilename(image.src);
        await sendTaskOrEnqueue({
          type: "create_task",
          source: "download",
          title: filename || image.alt.trim(),
          payload: {
            url: image.src,
            headers: { referer: command.pageUrl },
            filename,
            size: 0,
            supportsRange: false,
          },
        });
        count += 1;
      }
      return { ok: true, message: chrome.i18n.getMessage("imagesProcessed", [String(count)]) };
    }
    default:
      return unknownPopupCommand(command);
  }
}

// Reached only by a popup_ message whose type is not a known command. The `never` parameter
// makes the switch above exhaustive at compile time; at runtime it returns a structured
// error instead of throwing, so the caller still gets a response.
function unknownPopupCommand(command: never): CommandResult {
  return { ok: false, message: chrome.i18n.getMessage("errorUnknownCommand", [String((command as { type?: string }).type ?? "")]) };
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || typeof message !== "object") {
    return;
  }

  if (message.type === "privacy_accept") {
    if (sender.id !== chrome.runtime.id || !sender.url?.startsWith(chrome.runtime.getURL(""))) { return; }
    return sendReply(sendResponse, (async () => {
      await ready;
      await chrome.storage.local.set({[PRIVACY_CONSENT_KEY]: true});
      hasPrivacyConsent = true;
      await activateCapture();
      return {ok: true};
    })());
  }
  if (!hasPrivacyConsent) {
    sendResponse({ok: false, message: chrome.i18n.getMessage("privacyRequired")});
    return false;
  }
  const isOwnSurface = sender.id === chrome.runtime.id && sender.url?.startsWith(chrome.runtime.getURL(""));
  if (IS_STORE_BUILD && !isOwnSurface && sender.tab?.url && !isAllowedResource(sender.tab.url)) { return; }

  if (message.Message === "addMedia" && typeof message.url === "string") {
    void resourceBridge.capturePageResource(sender, {
      url: message.url,
      href: message.href,
      mime: message.mime,
      ext: message.extraExt,
      requestHeaders: message.requestHeaders,
    });
    sendResponse("ok");
    return true;
  }

  if (message.Message === "popupAddKey" && typeof message.data === "string") {
    if (IS_STORE_BUILD) { return; }
    const tabId = sender.tab?.id;
    if (tabId) { resourceBridge.addKey(tabId, message.data); }
    return;
  }

  if (message.Message === "catCatchFFmpeg") {
    sendResponse({ error: "VidFino uses local FFmpeg. Online conversion is disabled." });
    return false;
  }

  if (typeof message.type !== "string") {
    return;
  }

  if (message.type === "bridge_page_command") {
    if (IS_STORE_BUILD) { return; }
    void featureBridge.onBridgeScriptCommand(message.payload, sender);
    sendResponse({ ok: true });
    return true;
  }

  if (message.type === "page_download_media") {
    return sendReply(sendResponse, resourceBridge.downloadPageMedia(sender, {
      selection: message.selection,
      href: String(message.href ?? ""),
      title: String(message.title ?? ""),
    }));
  }

  if (message.type === "media_metadata" && Array.isArray(message.tracks)) {
    const meta = {
      duration: message.duration,
      videoWidth: message.videoWidth,
      videoHeight: message.videoHeight,
      posterUrl: message.posterUrl,
    };
    resourceBridge.enrichResource(message.tracks, meta);
    if (sender.tab?.id && meta.posterUrl) {
      resourceBridge.enrichTabPoster(sender.tab.id, meta.posterUrl);
    }
    return;
  }

  if (message.type === "request_tab_video_resources") {
    const tabId = sender.tab?.id;
    sendResponse({ urls: tabId ? resourceBridge.videoResourcesByTab(tabId) : [] });
    return true;
  }

  if (message.type === "page_poster" && message.posterUrl && sender.tab?.id) {
    resourceBridge.enrichTabPoster(sender.tab.id, String(message.posterUrl));
    return;
  }

  if (message.type === "bypass_key_state") {
    isBypassKeyHeld = Boolean(message.pressed);
    hasBypassBeenPressed = true;
    if (message.pressed) {
      void chrome.storage.session.set({ [BYPASS_TS_KEY]: Date.now() });
    }
    return;
  }

  if (message.type === "page_media_button_state") {
    sendResponse({ enabled: isMediaButtonEnabled });
    return;
  }

  // popup_ commands are privileged (set token / server URL / merge resources). A page can
  // forward arbitrary runtime messages through cat-catch's content script, so the sender —
  // not just the type prefix — is the guard: only the extension's own popup (a
  // chrome-extension:// page, never a tab) may reach the dispatcher. That lets the cast trust
  // the payload, since the popup is the sole, typed caller.
  if (message.type.startsWith("popup_")) {
    if (!sender.url?.startsWith("chrome-extension://") && !sender.url?.startsWith("moz-extension://")) { return; }
    return sendReply(sendResponse, runPopupCommand(message as PopupCommand));
  }
});

chrome.runtime.onSuspend.addListener(() => {
  void resourceBridge.flushState();
});

const ready = setupBackground();
