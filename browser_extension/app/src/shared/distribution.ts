declare const __VIDFINO_STORE__: boolean;
export const IS_STORE_BUILD = typeof __VIDFINO_STORE__ !== "undefined" && __VIDFINO_STORE__;
export const PRIVACY_CONSENT_KEY = "privacyConsentV1";
export const PUBLIC_REQUEST_HEADERS = new Set(["accept", "accept-language", "referer", "user-agent"]);

export function prepareDownloadTask(task: Record<string, unknown>): Record<string, unknown> {
  if (!IS_STORE_BUILD || !task.payload || typeof task.payload !== "object") { return task; }
  const clean = (resource: Record<string, unknown>): Record<string, unknown> => {
    for (const key of ["url", "pageUrl"]) {
      if (typeof resource[key] === "string" && resource[key] && !isAllowedResource(resource[key])) {
        throw new Error(chrome.i18n.getMessage("storeUnsupported"));
      }
    }
    const {decryptionKeys: _keys, ...result} = resource;
    if (result.headers && typeof result.headers === "object") {
      result.headers = Object.fromEntries(Object.entries(result.headers).filter(([name]) => PUBLIC_REQUEST_HEADERS.has(name.toLowerCase())));
    }
    return result;
  };
  const payload = clean(task.payload as Record<string, unknown>);
  if (Array.isArray(payload.resources)) { payload.resources = payload.resources.map(resource => clean(resource)); }
  return {...task, payload};
}

// The Store companion handles public resources only. Enforce this at capture and send.
export function isAllowedResource(url: string): boolean {
  if (!IS_STORE_BUILD) { return /^(https?:|blob:)/i.test(url); }
  try {
    const parsed = new URL(url);
    if (!/^https?:$/.test(parsed.protocol)) { return false; }
    const host = parsed.hostname.toLowerCase();
    return !["youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com", "youtubei.googleapis.com"]
      .some(domain => host === domain || host.endsWith(`.${domain}`));
  } catch { return false; }
}
