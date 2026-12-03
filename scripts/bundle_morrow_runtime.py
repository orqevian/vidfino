"""Build-time downloads only. The installed application never invokes this file."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / "runtime"
CACHE = ROOT / ".build-downloads"
TARGETS = [
    ("XiaoYouChR/Ghost-Downloader-FFmpeg", "8.1.2.2", "ffmpeg-win64.zip", "FFmpeg", None),
    ("quickjs-ng/quickjs", "v0.18.0", "qjs-windows-x86_64.exe", "YtDlp", "qjs.exe"),
    ("nilaoda/N_m3u8DL-RE", "v0.6.0-beta", "N_m3u8DL-RE_v0.6.0-beta_win-x64_20260629.zip", "M3U8DL", None),
    ("XiaoYouChR/Kelpie", "v0.2.0", "kelpie-windows-amd64.exe", "kelpie", "kelpie.exe"),
]


def download(target):
    repo, tag, name, folder, binary = target
    url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
    cache = CACHE / name
    CACHE.mkdir(exist_ok=True)
    destination = RUNTIME / folder
    destination.mkdir(parents=True, exist_ok=True)
    if not cache.exists():
        urllib.request.urlretrieve(url, cache)
    digest = hashlib.sha256(cache.read_bytes()).hexdigest()
    with urllib.request.urlopen(f"https://api.github.com/repos/{repo}/releases/tags/{tag}") as response:
        release = json.load(response)
    expected = next(asset for asset in release["assets"] if asset["name"] == name).get("digest")
    if expected:
        assert expected == "sha256:" + digest, name
    if folder == "FFmpeg":
        with urllib.request.urlopen(url + ".sha256") as response:
            checksum = response.read().decode().split()[0]
        assert checksum == digest, name
    if binary:
        shutil.copy2(cache, destination / binary)
    else:
        with zipfile.ZipFile(cache) as archive:
            archive.extractall(destination)
        # Different releases sometimes add one top-level directory.
        for executable in destination.rglob("*.exe"):
            if executable.parent != destination:
                shutil.copy2(executable, destination / executable.name)
    return {"repo": repo, "version": tag, "source": url, "sha256": digest, "upstreamDigestVerified": bool(expected) or folder == "FFmpeg"}


def main():
    RUNTIME.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        manifest = list(pool.map(download, TARGETS))
    for package, module in [("yt-dlp", "yt_dlp"), ("yt-dlp-ejs", "yt_dlp_ejs")]:
        distribution = importlib.metadata.distribution(package)
        source = Path(distribution.locate_file(module))
        shutil.copytree(source, RUNTIME / "YtDlp" / module, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        for file in distribution.files or []:
            if "license" in str(file).lower() or "copying" in str(file).lower():
                path = Path(distribution.locate_file(file))
                if path.is_file():
                    target = RUNTIME / "licenses" / package / path.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, target)
        manifest.append({"package": package, "version": distribution.version, "source": f"https://pypi.org/project/{package}/{distribution.version}/"})
    hashes = {path.relative_to(RUNTIME).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in RUNTIME.rglob("*") if path.is_file() and path.name != "manifest.json"}
    (RUNTIME / "manifest.json").write_text(json.dumps({"components": manifest, "files": hashes}, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
