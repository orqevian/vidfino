# VidFino Extension 1.0.0

Local desktop companion for VidFino. Compatible with Morrow Fetch 1.0.3+;
VidFino 1.1.3 is the current Windows desktop release.

## Install or update

1. Extract the archive. Open `chrome://extensions` and enable Developer mode.
2. Choose Load unpacked and select the extracted `VidFino-Extension-1.0.0`
   folder containing `manifest.json`.
3. Open the desktop app. Click Pair app in the extension and approve in the app.
4. Reload existing video tabs. Play a video and use its download button,
   or right-click a link and choose Download with VidFino.

For an existing unpacked installation, replace files inside its current folder
and click Reload to preserve its identity and saved pairing. Loading a different
folder may require pairing again. Disable the old copy if installing separately.

The extension connects to the paired app on loopback. Cookies and request
headers needed for selected downloads go to that local app, not VidFino servers.
The desktop app contacts the selected download sources. Opening the website
link in Settings opens a normal browser tab.

## Changes

- VidFino name, website mark, and teal palette; refreshed header and spacing.
- Explicit local connection status and pairing button.
- Custom dropdowns, keyboard focus, light/dark modes, EN/VI text.
- Existing pairing protocol, storage keys, and download behavior retained.

This is a modified GPL-3.0 fork of Ghost Downloader with Cat Catch components.
See LICENSE, LICENSE-CAT-CATCH, and THIRD-PARTY-NOTICES.md. Public distribution
must include access to the matching corresponding source and build instructions.
This unpacked build is not a Chrome Web Store publication.

## Open-app confirmation fix (1.0.0)

Open app now opens a full browser tab with an explicit Open VidFino button.
Confirming the external-app launch there avoids the clipped confirmation shown
inside Chrome's small action popup. The popup no longer automatically opens
an external protocol when a download is queued. Queued tasks still wait for
the local app. You may also start VidFino.exe directly and reopen the extension.
Works with desktop VidFino 1.1.0; no desktop reinstall is needed.

## Connection handling and responsiveness

When the app is not running, the extension shows an offline status and retains
queued tasks. Select the connection status under the brand to open setup.
The top-right launch icon opens the desktop app. Pairing, retry and the video
button / download capture switches are available in Settings.
Automatic retries slow down gradually to avoid repeated work in the background.
Task progress arrives from the app directly. Hidden extension pages and Settings
do not poll continuously. Chromium may still record refused localhost attempts
in its developer console; these are handled connection failures, not an uncaught
extension exception.

The compact interface uses a single status line, flat text tabs and a short empty
state. Connection labels fall back to existing locale strings if Chrome retains
an older message cache until Reload. No permissions or download behavior changed.
