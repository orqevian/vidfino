# VidFino third-party notices

VidFino is a modified personal build of Ghost Downloader 4.6.2.
Original copyright © 2023–2026 XiaoYouChR and contributors, GPL-3.0.
The original GPL text is included as `LICENSE`.

Corresponding source: https://github.com/orqevian/vidfino

Upstream source:
https://github.com/XiaoYouChR/Ghost-Downloader-3/tree/v4.6.2

Bundled runtime components (versions, URLs and SHA-256 hashes are recorded
in `runtime/manifest.json`):

| Component | Source | License |
| --- | --- | --- |
| FFmpeg custom build | https://github.com/XiaoYouChR/Ghost-Downloader-FFmpeg | LGPL/GPL depending on compiled components; inspect `ffmpeg -L` and `ffmpeg -buildconf` |
| N_m3u8DL-RE | https://github.com/nilaoda/N_m3u8DL-RE | MIT |
| QuickJS-NG | https://github.com/quickjs-ng/quickjs | MIT |
| yt-dlp | https://github.com/yt-dlp/yt-dlp | Unlicense; bundled dependency notices apply |
| yt-dlp-ejs | https://github.com/yt-dlp/ejs | Unlicense |
| Kelpie | https://github.com/XiaoYouChR/Kelpie | See upstream LICENSE |
| libtorrent | https://github.com/arvidn/libtorrent | BSD-3-Clause |
| PySide6 / Qt | https://www.qt.io/qt-for-python | LGPL-3.0 / GPL-3.0 and Qt module licenses |
| PySide6 Fluent Widgets | https://github.com/XiaoYouChR/PyQt-Fluent-Widgets | GPL-3.0 |
| Cat Catch browser scripts | https://github.com/xifangczy/cat-catch | GPL-3.0 |

Python dependencies are recorded in `pyproject.toml` and `uv.lock`.
Browser dependencies are recorded in `browser_extension/app/package-lock.json`.
Their original copyright and license notices remain applicable.
No upstream signing identity, service endorsement or official affiliation is used.
