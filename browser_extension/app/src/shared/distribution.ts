declare const __VIDFINO_STORE__: boolean;
export const IS_STORE_BUILD = typeof __VIDFINO_STORE__ !== "undefined" && __VIDFINO_STORE__;
// Store 1.0.2 starts handling observed authentication headers. An earlier
// agreement explicitly excluded those, so require a new, informed agreement.
export const PRIVACY_CONSENT_KEY = IS_STORE_BUILD ? "privacyConsentV2" : "privacyConsentV1";

export function prepareDownloadTask(task: Record<string, unknown>): Record<string, unknown> {
  if (!IS_STORE_BUILD || !task.payload || typeof task.payload !== "object") { return task; }
  const clean = (resource: Record<string, unknown>): Record<string, unknown> => {
    for (const key of ["url", "pageUrl"]) {
      if (typeof resource[key] === "string" && resource[key] && !isAllowedResource(resource[key])) {
        throw new Error(chrome.i18n.getMessage("storeUnsupported"));
      }
    }
    const {decryptionKeys: _keys, ...result} = resource;
    return result;
  };
  const payload = clean(task.payload as Record<string, unknown>);
  if (Array.isArray(payload.resources)) { payload.resources = payload.resources.map(resource => clean(resource)); }
  return {...task, payload};
}

// Preserve Store resource restrictions at capture and send. Authentication
// headers observed for supported requests are retained after explicit consent.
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
