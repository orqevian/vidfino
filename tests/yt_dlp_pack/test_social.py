import pytest

from yt_dlp_pack.social import isVideoUrl, extractionUrl
from yt_dlp_pack.task import buildYtDlpOptions, probeFormats, buildFormatPair, YouTubeTask


@pytest.mark.parametrize("url", [
    "https://www.facebook.com/reel/12345/",
    "https://m.facebook.com/watch/?v=12345",
    "https://www.facebook.com/user/videos/12345/",
    "https://www.facebook.com/stories/678/12345/",
    "https://www.facebook.com/share/r/Abc/",
    "https://fb.watch/abc/",
    "https://www.tiktok.com/@someone/video/12345",
    "https://vt.tiktok.com/abc/",
    "https://www.youtube.com/watch?v=abc",
])
def test_social_urls(url):
    assert isVideoUrl(url)


@pytest.mark.parametrize("url", [
    "https://facebook.com.evil.test/reel/123",
    "https://evilfacebook.com/reel/123",
    "https://facebook.com/",
    "https://tiktok.com/@someone",
    "file://facebook.com/reel/123",
])
def test_reject_unrelated_urls(url):
    assert not isVideoUrl(url)


def test_cookies_scoped_to_source_domain():
    opts = buildYtDlpOptions(url="https://facebook.com/reel/123", headers={"Cookie": "c_user=1; xs=secret", "User-Agent": "Browser"})
    jar = opts["cookiefile"].getvalue()
    assert ".facebook.com\tTRUE" in jar
    assert "youtube.com" not in jar
    assert "cookie" not in opts["http_headers"]
    assert opts["http_headers"]["user-agent"] == "Browser"
    assert not opts["remote_components"]
    unrelated = buildYtDlpOptions(url="https://example.com/video", headers={"cookie": "xs=secret"})
    assert "cookiefile" not in unrelated


def test_story_id_passed_to_facebook_extractor():
    seen = []
    def extract(url, opts):
        seen.append(url)
        return {"id": "123", "formats": []}
    probeFormats("https://facebook.com/stories/456/123/", extract=extract)
    assert seen == ["https://www.facebook.com/video.php?v=123"]
    import base64
    encoded = base64.b64encode(b"S:_ISC:12345").decode()
    assert extractionUrl(f"https://www.facebook.com/stories/678/{encoded}/?source=story_tray") == "https://www.facebook.com/video.php?v=12345"


def test_combined_social_video_has_no_duplicate_audio(tmp_path):
    task = YouTubeTask(name="reel.mp4", url="https://facebook.com/reel/123", outputFolder=tmp_path)
    combined = {"format_id": "mp4", "protocol": "https", "vcodec": "h264", "acodec": "aac", "height": 720}
    audio = {"format_id": "audio", "protocol": "https", "vcodec": "none", "acodec": "aac"}
    videoFmt, audioFmt = buildFormatPair({"formats": [combined, audio]}, task)
    assert videoFmt is combined
    assert audioFmt is None


def test_facebook_unknown_codec_combined_fallback(tmp_path):
    task = YouTubeTask(name="reel.mp4", url="https://facebook.com/reel/123", outputFolder=tmp_path)
    hd = {"format_id": "hd", "protocol": "https", "quality": -2}
    separate = {"format_id": "dash", "protocol": "https", "vcodec": "vp9", "acodec": "none", "height": 1080}
    assert buildFormatPair({"formats": [hd, separate]}, task) == (hd, None)


def test_bundled_extractors_accept_reel_and_tiktok():
    from yt_dlp_pack.task import loadYtDlpToPath
    loadYtDlpToPath()
    from yt_dlp.extractor.facebook import FacebookIE, FacebookReelIE
    from yt_dlp.extractor.tiktok import TikTokIE, TikTokVMIE
    assert FacebookReelIE.suitable("https://www.facebook.com/reel/12345")
    assert FacebookIE.suitable(extractionUrl("https://facebook.com/stories/678/12345/"))
    assert TikTokIE.suitable("https://www.tiktok.com/@someone/video/12345")
    assert TikTokVMIE.suitable("https://vt.tiktok.com/abc/")


async def test_social_task_downloads_extracted_media_locally(tmp_path, startServer, monkeypatch):
    from pathlib import Path
    import subprocess
    import json
    from tests.helpers import buildRangeHandler
    from yt_dlp_pack.pack import YouTubeParser
    from app.models.task import TaskOptions, TaskStatus
    import yt_dlp_pack.task as module
    from yt_dlp_pack.config import youTubeRuntime

    runtime = Path(__file__).resolve().parents[2] / "runtime/FFmpeg"
    sample = Path(__file__).resolve().parents[1] / "fixtures/morrow-social-sample.mp4"
    content = sample.read_bytes()
    from ffmpeg_pack.config import ffmpegRuntime
    monkeypatch.setattr(ffmpegRuntime, "path", lambda: str(runtime / "ffmpeg.exe"))
    mediaUrl = await startServer(buildRangeHandler(content))
    originalProbe = module.probeFormats
    calls = []
    def extract(url, opts):
        calls.append((url, opts["cookiefile"].getvalue()))
        return {"id": "123", "title": "Local Reel", "formats": [{
            "url": mediaUrl, "protocol": "http", "ext": "mp4", "format_id": "mp4",
            "vcodec": "h264", "acodec": "aac", "height": 720, "filesize": len(content),
        }]}
    monkeypatch.setattr(module, "probeFormats", lambda url, *, headers: originalProbe(url, headers=headers, extract=extract))
    monkeypatch.setattr(youTubeRuntime, "path", lambda: "bundled-runtime")
    task = await YouTubeParser().parse(TaskOptions(url="https://facebook.com/reel/123", outputFolder=tmp_path, headers={"cookie": "c_user=test"}))
    task.partPath.mkdir(parents=True, exist_ok=True)
    task.setStatus(TaskStatus.RUNNING)
    async def waitForSpeedLimit():
        pass
    await task.run(lambda n: None, waitForSpeedLimit)
    output = Path(task.toFilePath(0))
    result = subprocess.run([str(runtime / "ffprobe.exe"), "-v", "error", "-show_streams", "-of", "json", str(output)], check=True, capture_output=True)
    streams = json.loads(result.stdout)["streams"]
    assert {s["codec_type"] for s in streams} == {"audio", "video"}
    assert calls[0][0] == task.url
    assert ".facebook.com" in calls[0][1]
