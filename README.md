# VidFino Desktop

Windows download app and its local browser companion.

- Website: https://vidfino.com
- Source: https://github.com/orqevian/vidfino
- Desktop: **1.1.3**; browser extension: **1.0.0**.

This repository contains the desktop app, extension, build scripts and tests.
The VidFino online downloader/backend is a separate project and is not included.
Portable ZIPs belong in GitHub Releases, not in the source tree.

## Use

Extract the complete Windows archive and run `VidFino.exe`. New profiles use
English; Vietnamese and other languages are available in Settings.

Load the bundled `browser-extension` folder through your browser's Load unpacked
flow. Select the connection status in the extension, pair, then approve in the
desktop app. The extension uses authenticated localhost WebSocket connections.
It does not send browser cookies or download headers to a VidFino server.

Downloads still contact the selected source, redirects/CDNs and optional
torrent/eD2k peers. Automatic vendor updates and runtime downloads are disabled.
Bundled video tools are supplied locally. Not every video or Story is accessible
or supported; live authenticated social-site behavior needs source-specific tests.

See [usage/build guide](README-VIDFINO.md),
[extension guide](browser_extension/README-VIDFINO.md), and
[build notes](BUILD-NOTES-VIDFINO.md).

## Build on Windows

Use Python 3.13+, Node.js/npm, uv, and MSVC Build Tools for the native build.

```powershell
git clone --recurse-submodules https://github.com/orqevian/vidfino.git
cd vidfino
uv sync --group dev
npm ci --prefix browser_extension/app
.venv/Scripts/python.exe scripts/bundle_morrow_runtime.py
.venv/Scripts/python.exe scripts/prepare_morrow.py
.venv/Scripts/python.exe scripts/deploy.py
.venv/Scripts/python.exe scripts/package_morrow.py
```

Run the focused checks and compiled smoke before archiving. The packaged smoke
uses a fresh portable test profile; move that profile out and retain only the
portable marker before creating a distribution ZIP.

```powershell
.venv/Scripts/python.exe -m pytest tests/test_morrow_privacy.py tests/test_morrow_bridge.py tests/test_browser_service.py tests/test_cli.py tests/test_deferred_profile_menu.py -q
npm run typecheck --prefix browser_extension/app
node scripts/verify_bridge_resilience.mjs
.venv/Scripts/python.exe scripts/smoke_packaged.py
.venv/Scripts/python.exe scripts/package_morrow.py --archive
```

Some internal filenames, the profile folder `MorrowFetch`, launch scheme and
engine version 4.6.2 are retained for compatibility with existing data/extensions.

## License and attribution

VidFino is a modified **GPL-3.0** fork of Ghost Downloader 4.6.2, with Cat Catch
browser capture components. Original copyright: XiaoYouChR and contributors.
This is an independent fork, not an official upstream release.

See [LICENSE](LICENSE), [open-source notices](THIRD-PARTY-NOTICES.md),
[offline license page](LICENSES.html), and [upstream README](README-UPSTREAM.md).
The app and extension expose copyright/license information through Settings.
Public binaries must have access to the matching corresponding source and
applicable third-party notices.
