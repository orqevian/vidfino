"""Opt-in live social-source test. Does not read a browser session or user profile."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "features")]
import app.config.paths as paths
OUTPUT = ROOT / "verification" / f"live-social-{int(time.time())}"
OUTPUT.mkdir(parents=True)
paths.APP_DATA_DIR = OUTPUT / "profile"
paths.APP_DATA_DIR.mkdir()

from app.models.task import TaskOptions, TaskStatus
from yt_dlp_pack.pack import YouTubeParser
from yt_dlp_pack.config import ytDlpConfig
from ffmpeg_pack.config import ffmpegConfig

ytDlpConfig.installFolder.value = str(ROOT / "runtime/YtDlp")
ffmpegConfig.installFolder.value = str(ROOT / "runtime/FFmpeg")


async def main():
    url = sys.argv[1]
    parser = YouTubeParser()
    options = TaskOptions(url=url, outputFolder=OUTPUT)
    assert parser.match(options)
    task = await parser.parse(options)
    task.partPath.mkdir(parents=True, exist_ok=True)
    task.setStatus(TaskStatus.RUNNING)
    async def waitForSpeedLimit():
        pass
    await asyncio.wait_for(task.run(lambda n: None, waitForSpeedLimit), timeout=120)
    output = Path(task.toFilePath(0))
    probe = subprocess.run([str(ROOT / "runtime/FFmpeg/ffprobe.exe"), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)], capture_output=True, check=True)
    data = json.loads(probe.stdout)
    result = {"url": url, "file": str(output), "size": output.stat().st_size,
              "duration": data["format"].get("duration"),
              "streams": [s["codec_type"] for s in data["streams"]]}
    assert "video" in result["streams"]
    (OUTPUT / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result))


asyncio.run(main())
