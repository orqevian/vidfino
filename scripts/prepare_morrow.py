"""Prepare local branding/resources. No runtime requests or publishing."""
from __future__ import annotations

import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "app/assets"

def buildIcon(mark: Image.Image, size: int) -> Image.Image:
    # The website mark already includes clear space; avoid padding it twice.
    return mark.resize((size, size), Image.Resampling.LANCZOS)


def main():
    from PySide6.QtCore import QByteArray, QBuffer, QIODevice, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    source = ASSETS / "vidfino-mark.svg"
    renderer = QSvgRenderer(str(source))
    assert renderer.isValid(), "Invalid VidFino SVG mark"
    rendered = QImage(1024, 1024, QImage.Format.Format_ARGB32)
    rendered.fill(Qt.GlobalColor.transparent)
    painter = QPainter(rendered)
    renderer.render(painter)
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    rendered.save(buffer, "PNG")
    mark = Image.open(io.BytesIO(bytes(data))).convert("RGBA")
    icon = buildIcon(mark, 1024)
    buf = io.BytesIO()
    icon.save(buf, format="PNG")
    png = buf.getvalue()
    for name in ("logo.png", "logo_withoutBackground.png", "logo_macOS.png"):
        (ASSETS / name).write_bytes(png)
    template = buildIcon(mark, 128)
    template.putdata([(255, 255, 255, pixel[3]) for pixel in template.getdata()])
    template.save(ASSETS / "logo_menubar_template.png")
    sizes = (16, 24, 32, 48, 64, 128, 256)
    variants = [buildIcon(mark, size) for size in sizes]
    for size, variant in zip(sizes, variants):
        variant.save(ASSETS / f"logo-{size}.png")
    for name in ("logo.ico", "installer_logo.ico", "favicon.ico"):
        icon.save(ASSETS / name, sizes=[(s, s) for s in sizes], append_images=variants)
    for size in (16, 32, 48, 128):
        buildIcon(mark, size).save(ROOT / f"browser_extension/app/public/icon{size}.png")
    tools = Path(sys.executable).parent
    for ts in (ASSETS / "i18n").glob("*.ts"):
        subprocess.run([str(tools / "pyside6-lrelease.exe"), str(ts)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["npm.cmd", "run", "build", "--prefix", "browser_extension/app"], cwd=ROOT, check=True)
    extension = ROOT / "browser_extension/chromium"
    manifest = json.loads((extension / "manifest.json").read_text())
    assert not manifest.get("update_url")
    # Desktop consumes only the zip payload and opens Chrome's unpacked-extension flow.
    # This is a local container, not a signed Web Store CRX.
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in extension.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(extension))
    (ASSETS / "chrome_extension.crx").write_bytes(struct.pack("<4sII", b"Cr24", 3, 0) + payload.getvalue())
    subprocess.run([str(tools / "pyside6-rcc.exe"), "--binary", str(ASSETS / "resources.qrc"), "-o", str(ASSETS / "resources.rcc")], check=True)
    print("VidFino resources and local browser extension ready.")


if __name__ == "__main__":
    main()
