"""Export an allowlisted source tree, without private Git history or local data."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
DIRECTORIES = ("app/", "features/", "browser_extension/app/", "scripts/", "tests/", "tools/")
ROOT_FILES = {"LICENSE", "LICENSES.html", "THIRD-PARTY-NOTICES.md", "README.md",
    "README-VIDFINO.md", "README-UPSTREAM.md", "BUILD-NOTES-VIDFINO.md",
    "Morrow-Fetch.py", "Morrow-Fetch-Guide.html", "pyproject.toml", "uv.lock",
    "versions.json", ".python-version", ".gitignore", ".gitattributes", ".gitmodules",
    "browser_extension/README-VIDFINO.md", "PRIVACY.md", "PRIVACY.html",
    "CHROME-STORE.md", "product.json"}
SECRET_PATTERNS = {
    "private_key": rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "github_token": rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})",
    "aws_access_key": rb"AKIA[0-9A-Z]{16}",
    "google_api_key": rb"AIza[0-9A-Za-z_-]{30,}",
    "slack_token": rb"xox[baprs]-[0-9A-Za-z-]{20,}",
}


def exportSource(output: Path) -> dict:
    output = output.resolve()
    if output.exists():
        raise ValueError(f"Refusing to overwrite an existing export: {output}")
    candidates = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT).decode().split("\0")
    selected = sorted({p for p in candidates if p in ROOT_FILES or p.startswith(DIRECTORIES)})
    files = []
    hits = []
    for relative in selected:
        source = ROOT / relative
        if not source.is_file():
            continue
        if not source.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError(f"Source escapes the workspace: {relative}")
        if any(part in {".git", "node_modules", "__pycache__", ".venv"} for part in source.relative_to(ROOT).parts):
            continue
        if source.name.startswith(".env") or source.suffix in {".key", ".pfx", ".p12"}:
            raise ValueError(f"Sensitive filename in export: {relative}")
        data = source.read_bytes()
        if len(data) > 95 * 1024 * 1024:
            raise ValueError(f"File too large for source repository: {relative}")
        for label, pattern in SECRET_PATTERNS.items():
            if re.search(pattern, data):
                hits.append({"path": relative, "kind": label})
        files.append((relative, source, hashlib.sha256(data).hexdigest()))
    if hits:
        raise ValueError("Credential-like material found; values redacted: " + json.dumps(hits))
    assert files and not any(p.startswith("web/") or p.startswith("releases/") for p, _, _ in files)
    for relative, source, _ in files:
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    submodule = subprocess.check_output(["git", "-C", str(ROOT / "browser_extension/upstream"), "rev-parse", "HEAD"], text=True).strip()
    return {"output": str(output), "files": len(files), "bytes": sum(p.stat().st_size for _, p, _ in files),
        "webIncluded": False, "privateHistoryIncluded": False, "credentialPatternHits": 0,
        "submoduleCommit": submodule, "sha256": {p: digest for p, _, digest in files}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    receipt = exportSource(args.output)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in receipt.items() if key != "sha256"}))
