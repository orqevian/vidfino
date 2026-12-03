"""Assemble a portable release without copying development or user profiles."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.config.constants import MORROW_VERSION

RELEASES = ROOT / "releases"
OUTPUT = RELEASES / f"VidFino-{MORROW_VERSION}-Windows-x64"


def main():
    built = ROOT / "dist/Morrow-Fetch.dist"
    assert (built / "VidFino.exe").is_file(), "Build with scripts/deploy.py first"
    assert not OUTPUT.exists(), f"Refusing to overwrite an existing release: {OUTPUT}"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    shutil.copytree(built, OUTPUT, dirs_exist_ok=True)
    shutil.copytree(ROOT / "runtime", OUTPUT / "runtime", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "browser_extension/chromium", OUTPUT / "browser-extension", dirs_exist_ok=True)
    iconsDir = OUTPUT / "icons"
    iconsDir.mkdir(exist_ok=True)
    for path in (ROOT / "app/assets").glob("logo*.png"):
        shutil.copy2(path, iconsDir / path.name)
    for name in ("logo.ico", "favicon.ico", "vidfino-mark.svg"):
        shutil.copy2(ROOT / "app/assets" / name, iconsDir / name)
    for name in ("product.json", "PRIVACY.md", "PRIVACY.html", "LICENSE", "LICENSES.html", "README-VIDFINO.md", "THIRD-PARTY-NOTICES.md", "Morrow-Fetch-Guide.html", "BUILD-NOTES-VIDFINO.md"):
        shutil.copy2(ROOT / name, OUTPUT / name)
    (OUTPUT / "MorrowFetch").mkdir(exist_ok=True)
    (OUTPUT / "MorrowFetch/.portable").write_text("VidFino portable data directory (legacy folder name retained for compatibility).\n")
    # MSVC's native CLI launcher retains the application's existing IPC behavior.
    binDir = OUTPUT / "bin"
    binDir.mkdir(exist_ok=True)
    compiler = ROOT / ".build-downloads/build-ghd.cmd"
    compiler.parent.mkdir(exist_ok=True)
    compiler.write_text(
        '@echo off\ncall "C:\\Program Files (x86)\\Microsoft Visual Studio\\2022\\BuildTools\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul\n'
        f'cl /nologo /O2 /MT /DUNICODE /D_UNICODE "{ROOT / "tools/ghd/ghd.c"}" /Fe:"{binDir / "ghd.exe"}" /Fo:"{compiler.parent / "ghd.obj"}"\n',
        encoding="utf-8",
    )
    subprocess.run(["cmd.exe", "/c", str(compiler)], check=True)
    print(OUTPUT)


def archive():
    # Call after packaged smoke passes and the release profile is reset.
    archivePath = RELEASES / (OUTPUT.name + ".zip")
    with zipfile.ZipFile(archivePath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in OUTPUT.rglob("*"):
            if path.is_file():
                z.write(path, path.relative_to(RELEASES))
    digest = hashlib.sha256(archivePath.read_bytes()).hexdigest()
    archivePath.with_suffix(".zip.sha256").write_text(f"{digest}  {archivePath.name}\n")
    extensionArchive = RELEASES / f"VidFino-Bundled-Extension-{MORROW_VERSION}.zip"
    with zipfile.ZipFile(extensionArchive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in (OUTPUT / "browser-extension").rglob("*"):
            if path.is_file():
                z.write(path, Path("VidFino-Extension") / path.relative_to(OUTPUT / "browser-extension"))
    extensionDigest = hashlib.sha256(extensionArchive.read_bytes()).hexdigest()
    extensionArchive.with_suffix(".zip.sha256").write_text(f"{extensionDigest}  {extensionArchive.name}\n")
    print(json.dumps({"archive": str(archivePath), "sha256": digest, "size": archivePath.stat().st_size}))


if __name__ == "__main__":
    import sys
    archive() if "--archive" in sys.argv else main()
