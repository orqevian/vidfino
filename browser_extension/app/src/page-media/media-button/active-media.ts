// Hit-test the pointer instead of enumerating every video in a growing feed.

export type ActiveMedia = { media: HTMLVideoElement; rect: DOMRect };

export function mediaRect(media: HTMLVideoElement): DOMRect | null {
  const rect = media.getBoundingClientRect();
  if (rect.width < 120 || rect.height < 80 || rect.bottom <= 0 || rect.right <= 0 || rect.top >= innerHeight || rect.left >= innerWidth) {
    return null;
  }
  return rect;
}

export function findMediaAtPoint(x: number, y: number): ActiveMedia | null {
  for (const media of document.elementsFromPoint(x, y)) {
    if (!(media instanceof HTMLVideoElement)) { continue; }
    const rect = mediaRect(media);
    if (!rect) { continue; }
    if (x >= rect.left && x <= rect.right && y >= rect.top && y <= rect.bottom) {
      return { media, rect };
    }
  }
  return null;
}
