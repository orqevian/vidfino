import {IS_STORE_BUILD, PUBLIC_REQUEST_HEADERS} from "./distribution";

export function socialVideoUrl(value: string): boolean {
  try {
    const url = new URL(value);
    if (!/^https?:$/.test(url.protocol)) { return false; }
    const host = url.hostname.toLowerCase();
    if (host === "fb.watch" || host.endsWith(".fb.watch")) { return true; }
    if (host === "facebook.com" || host.endsWith(".facebook.com")) {
      return /\/(reel|reels|videos|stories|share\/[rv])(?:\/|$)/.test(url.pathname)
        || (/^\/(watch\/?|video\.php|story\.php|permalink\.php)$/.test(url.pathname)
          && ["v", "video_id", "story_fbid"].some(key => url.searchParams.has(key)));
    }
    if (host === "tiktok.com" || host.endsWith(".tiktok.com")) {
      return /\/video\/\d+|^\/t\//.test(url.pathname) || host === "vm.tiktok.com" || host === "vt.tiktok.com";
    }
  } catch { /* Invalid page URL. */ }
  return false;
}

// Called only after the user clicks Download; never added to capture-cache storage.
export async function socialHeaders(url: string, headers: Record<string, string>): Promise<Record<string, string>> {
  if (IS_STORE_BUILD) { return Object.fromEntries(Object.entries(headers).filter(([name]) => PUBLIC_REQUEST_HEADERS.has(name.toLowerCase()))); }
  if (!socialVideoUrl(url)) { return headers; }
  const cookies = await chrome.cookies.getAll({url});
  const result = {...headers};
  for (const key of Object.keys(result)) {
    if (key.toLowerCase() === "cookie") { delete result[key]; }
  }
  if (cookies.length) { result.cookie = cookies.map(cookie => `${cookie.name}=${cookie.value}`).join("; "); }
  return result;
}
