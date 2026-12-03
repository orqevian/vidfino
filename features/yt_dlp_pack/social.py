from urllib.parse import parse_qs, urlparse
from urllib.parse import unquote
import base64
import re


def sourceDomain(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return ""
    host = (parsed.hostname or "").lower()
    for domain in ("youtube.com", "youtu.be", "facebook.com", "fb.watch", "tiktok.com"):
        if host == domain or host.endswith("." + domain):
            return domain
    return ""


def isVideoUrl(url: str) -> bool:
    domain = sourceDomain(url)
    parsed = urlparse(url)
    if domain in ("youtube.com", "youtu.be", "fb.watch"):
        return True
    if domain == "facebook.com":
        return bool(re.search(r"/(?:reel|reels|videos|stories|share/[rv])(?:/|$)", parsed.path)
                    or (parsed.path in ("/watch", "/watch/", "/video.php", "/story.php", "/permalink.php")
                        and any(k in parse_qs(parsed.query) for k in ("v", "video_id", "story_fbid"))))
    if domain == "tiktok.com":
        return bool(re.search(r"/video/\d+|^/t/", parsed.path)
                    or (parsed.hostname or "").lower() in ("vm.tiktok.com", "vt.tiktok.com"))
    return False


def extractionUrl(url: str) -> str:
    if sourceDomain(url) == "facebook.com":
        if urlparse(url).path.startswith("/reels/"):
            return url.replace("/reels/", "/reel/", 1)
        story = re.fullmatch(r"/stories/[^/]+/([^/]+)/?", urlparse(url).path)
        if story:
            storyId = unquote(story[1])
            if not storyId.isdigit():
                try:
                    decoded = base64.b64decode(storyId + "=" * (-len(storyId) % 4), validate=True).decode("ascii")
                except (ValueError, UnicodeError):
                    decoded = ""
                match = re.fullmatch(r"S:_ISC:(\d+)", decoded)
                storyId = match[1] if match else ""
            if storyId:
                return "https://www.facebook.com/video.php?v=" + storyId
    return url
