<p align="center"><img src="app/assets/logo-128.png" width="80" height="80" alt="VidFino logo"></p>
<h1 align="center">VidFino</h1>
<p align="center">A Windows download manager with a browser companion that works on your computer.</p>
<p align="center">
  <a href="https://github.com/orqevian/vidfino/releases/latest">Download for Windows</a> ·
  <a href="https://github.com/orqevian/vidfino/releases/tag/extension-v1.0.2">Browser companion</a> ·
  <a href="https://vidfino.com">Website</a> ·
  <a href="https://github.com/orqevian/vidfino/issues">Support</a>
</p>

VidFino brings file downloads, supported media resources and browser download
handoff into one desktop app. The browser companion pairs with VidFino on the
same computer: browsing cookies and request headers are not uploaded to a
VidFino server.

This public repository contains the **Windows desktop app, browser extension,
build scripts and release packages**. The online VidFino website/backend is a
separate project; its code and deployment configuration are not included here.

## What you can do

- Manage download progress and queues; pause/resume where the source supports it.
- Send a link or browser download to the paired desktop app.
- Find supported page media and choose resources to save.
- Scan and filter page images by size/format, then send selected images to VidFino.
- Keep the app in the system tray while downloads run.
- Use English by default or switch to Vietnamese and other available languages.

Compatibility depends on the source website and available media formats. Only
download content you own or have permission to save. VidFino does not grant
access to private, paid, DRM-protected or otherwise restricted content.

## Install and pair

1. Download the complete **Windows x64 ZIP** from [Releases](https://github.com/orqevian/vidfino/releases/latest).
2. Extract it to a folder and run **VidFino.exe**. Keep the supporting files together.
3. Download/extract the [browser companion](https://github.com/orqevian/vidfino/releases/tag/extension-v1.0.2).
4. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**,
   and select the extension folder containing `manifest.json`.
5. Open the extension, review its privacy notice, then choose **Agree and continue**.
6. Select the connection status, choose **Pair app**, and approve the request in VidFino.

The Windows build is unsigned. The Chrome Store companion is prepared separately
and **has not been submitted or approved**. A ZIP filename does not mean Store approval.

### Two extension packages

| | Local edition | Store companion |
| --- | --- | --- |
| Intended installation | Load unpacked | Future Chrome Web Store review |
| Download destination | Paired desktop app | Paired desktop app |
| Public file/media handoff and images | Yes, when supported | Yes, when supported |
| Observed Cookie/authentication request headers | Forward to local app when needed for a requested download | Forward to local app when needed for a requested download |
| Direct cookie-store API | May read site cookies for supported social downloads | Not requested; uses observed network headers |
| YouTube download routes | Available subject to source restrictions and download rights | Excluded |
| Advanced interception/recording/key discovery | Included from upstream; use only with authorization | Not included |
| Consent notice and offline privacy policy | Included | Included |

The newest standalone companion can be newer than the extension bundled in an
older desktop ZIP. For an unpacked update, replace files in the same extension
folder and click **Reload** in Chrome; this preserves the extension ID and pairing.

## Local integration

```mermaid
flowchart LR
    Browser[Browser companion] <-->|Authenticated localhost connection| App[VidFino on your PC]
    App -->|Download request| Source[Source website / CDN]
    App --> Files[Your download folder]
```

The extension has no cloud processing endpoint or analytics. Downloads still
contact source websites, redirects/CDNs and, when explicitly used in the desktop
app, optional torrent/eD2k peers. Thumbnail hosts can receive image requests.
Current local pairing uses a loopback WebSocket; it authenticates the app but
does not provide TLS encryption. See the [privacy policy](PRIVACY.md) for data,
retention and deletion details.

Automatic upstream updates/runtime downloads are disabled in the desktop build;
required video tools are bundled. Installed apps are not silently upgraded.

## Build from source

Requirements: Windows, Python 3.13+, Node.js/npm, uv and MSVC Build Tools.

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

**Version source:** edit [product.json](product.json). Desktop branding/version
and browser manifest/package versions are derived from it. `engineVersion`
preserves internal compatibility; the extension displays the desktop product
version returned by the pairing handshake.

Build the separate Store variant with:

```powershell
npm run build:store --prefix browser_extension/app
```

See [build notes](BUILD-NOTES-VIDFINO.md), [usage guide](README-VIDFINO.md),
[extension guide](browser_extension/README-VIDFINO.md) and
[Store preparation notes](CHROME-STORE.md). Portable binaries belong in Releases.

## Checks

```powershell
.venv/Scripts/python.exe -m pytest tests/test_morrow_privacy.py tests/test_morrow_bridge.py tests/test_browser_service.py tests/test_cli.py tests/test_deferred_profile_menu.py -q
npm run typecheck --prefix browser_extension/app
node scripts/verify_extension_release.mjs
node scripts/verify_bridge_resilience.mjs
.venv/Scripts/python.exe scripts/smoke_packaged.py
```

To verify Chrome's actual action popup and content behavior across Reload, install
`agent-browser` and its test browser, then run:

```powershell
.venv/Scripts/python.exe scripts/verify_native_extension.py --extension browser_extension/chromium
.venv/Scripts/python.exe scripts/verify_native_extension.py --extension browser_extension/chromium-store
```

These checks use isolated browser profiles and a loopback fixture; they do not
open or alter an existing user's browser profile.

The packaged smoke uses a fresh isolated profile. Move its test profile out of
the release and retain only `.portable` before archiving. Legacy internal names
such as `MorrowFetch` and `morrowfetch://` preserve existing installs.

## Tiếng Việt

VidFino là app quản lý tải xuống trên Windows, kèm extension kết nối trực tiếp
với app trên máy. Repo này chỉ chứa **app, extension và các bản phát hành**,
không chứa mã nguồn web online. Tải ZIP Windows ở Releases, giải nén rồi mở
`VidFino.exe`; cài extension bằng **Load unpacked**, đọc thông báo quyền riêng tư
và ghép nối với app. Bản Store được tách riêng, hiện chưa được Chrome phê duyệt.

## License and credits

VidFino is an independent, modified **GPL-3.0** fork of
[Ghost Downloader](https://github.com/XiaoYouChR/Ghost-Downloader-3), with
[Cat Catch](https://github.com/xifangczy/cat-catch) capture components.
Original copyright: XiaoYouChR and contributors. It is not an official upstream release.

See [LICENSE](LICENSE), [third-party notices](THIRD-PARTY-NOTICES.md),
[offline licenses](LICENSES.html) and [upstream README](README-UPSTREAM.md).
Copyright and license information remain accessible in app/extension Settings.
Public binaries must have the matching corresponding source and applicable notices.
