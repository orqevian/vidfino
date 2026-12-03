// Reload leaves old content scripts in open pages with an invalid extension
// context. Stop their work at the next event instead of reconnecting or throwing.
let invalidated = false;
const cleanups = new Set<() => void>();

function invalidate(): void {
  if (invalidated) { return; }
  invalidated = true;
  for (const cleanup of cleanups) { cleanup(); }
  cleanups.clear();
}

export function extensionAlive(): boolean {
  if (invalidated) { return false; }
  try { if (chrome.runtime?.id) { return true; } } catch { /* Old content context. */ }
  invalidate();
  return false;
}

export function onContextInvalidated(cleanup: () => void): void {
  if (invalidated) { cleanup(); } else { cleanups.add(cleanup); }
}

export async function sendContentMessage<T = any>(message: unknown): Promise<T | undefined> {
  if (!extensionAlive()) { return undefined; }
  try { return await chrome.runtime.sendMessage(message) as T; }
  catch (error) {
    if (!extensionAlive() || (error instanceof Error && /context invalidated/i.test(error.message))) { invalidate(); }
    return undefined;
  }
}

export function contentText(key: string, substitutions?: string | string[]): string {
  if (!extensionAlive()) { return ""; }
  try { return chrome.i18n.getMessage(key, substitutions); }
  catch { invalidate(); return ""; }
}
