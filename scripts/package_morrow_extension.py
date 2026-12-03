"""Package an independent local extension update without changing app releases."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "browser_extension/chromium"
STORE_SOURCE = ROOT / "browser_extension/chromium-store"
assert (STORE_SOURCE / "manifest.json").is_file(), "Build the Store companion with npm run build:store first"
manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
version = manifest["version"]
storeManifest = json.loads((STORE_SOURCE / "manifest.json").read_text(encoding="utf-8"))
assert storeManifest["version"] == version
assert "cookies" not in storeManifest["permissions"]
assert not (STORE_SOURCE / "catch-script").exists()
output = ROOT / "releases" / f"VidFino-Extension-{version}"
assert not output.exists(), f"Release folder already exists: {output}"
shutil.copytree(SOURCE, output)
shutil.copy2(ROOT / "browser_extension/README-VIDFINO.md", output / "README-VIDFINO.md")
archive = output.parent / f"VidFino-Browser-Extension-{version}.zip"
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
    for path in output.rglob("*"):
        if path.is_file():
            bundle.write(path, path.relative_to(output.parent))
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
storeArchive = output.parent / f"VidFino-Chrome-Store-{version}.zip"
with zipfile.ZipFile(storeArchive, "w", zipfile.ZIP_DEFLATED) as bundle:
    for path in STORE_SOURCE.rglob("*"):
        if path.is_file():
            bundle.write(path, path.relative_to(STORE_SOURCE))
storeDigest = hashlib.sha256(storeArchive.read_bytes()).hexdigest()
storeArchive.with_suffix(".zip.sha256").write_text(f"{storeDigest}  {storeArchive.name}\n", encoding="utf-8")
print(json.dumps({"folder": str(output), "archive": str(archive), "sha256": digest,
                  "storeArchive": str(storeArchive), "storeSha256": storeDigest}))
