# VidFino Extension 1.0.2

Local desktop companion for VidFino. Use VidFino 1.1.4 to display the correct
desktop product version. Internal engine compatibility remains separate.

## Install or update

1. Extract the archive. Open `chrome://extensions` and enable Developer mode.
2. Choose Load unpacked and select the extracted extension
   folder containing `manifest.json`.
3. Review and agree to the extension privacy notice. Open VidFino, click Pair app
   in the extension and approve in the app.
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
an older message cache until Reload.

## Store companion and privacy

The separate Chrome Store ZIP uses webRequest + extraHeaders to retain observed
Cookie/authentication headers for a selected download in the paired local app.
It does not request the cookies permission or read the browser cookie store.
YouTube routes and advanced interception/recording/key-discovery scripts remain
excluded. It is prepared for review, not submitted or approved. Do not upload the local ZIP.
Both editions require agreement before capture/page injection/pairing begins.
Privacy policy: https://github.com/orqevian/vidfino/blob/main/PRIVACY.md
Waiting downloads are serialized, retried and limited to 100 per browser session.
New tasks are preserved when a queue flush is already running.

## 1.0.1 popup and Reload fixes

- Give the actual Chrome action popup an intrinsic 440 x 600 size; side panels
  remain responsive. Avoid viewport-dependent caps during popup initialization.
- Stop old content-script work after context invalidation; remove upstream
  recursive heartbeat reconnects and handle stale-page messages safely.
- Replace the deprecated slider styling with accessible range inputs.
- Reload existing video tabs once after updating from an older extension to
  remove scripts that were already running before this fix.
- Desktop 1.1.4 remains compatible; product versions do not have to match.

## 1.0.2 observed download headers

- Store capture uses webRequest + extraHeaders, as in the inspected official
  Ghost companion 2.3.5 package, retaining needed Cookie/Set-Cookie/Authorization
  headers from actual requests without reading the cookie store.
- A new Store privacy agreement is required before enabling this changed data
  handling. Previous no-auth consent is not silently reused. Local consent stays unchanged.
- Data goes to the paired local app; no VidFino processing server or analytics.
- Store permission declarations now explicitly cover authentication information.
- Site/source restrictions still apply; this does not guarantee every Facebook
  video, Reel or Story can be downloaded. Store approval is not guaranteed.
