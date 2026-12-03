# Chrome Web Store submission notes

Status: packaged for review preparation, not submitted or approved.

## Artifact and single purpose

Use **VidFino-Chrome-Store-1.0.2.zip**, built from `chromium-store`.
Do not upload the local extension ZIP or the desktop's bundled extension.

Single purpose: connect Chrome to the user's VidFino desktop app on the same
computer to hand off authorized file/media downloads and display their status.
The desktop app must be installed and running. The extension is not a cloud
downloader and does not grant access to restricted content.

The Store edition observes network headers with webRequest + extraHeaders,
including cookies/authentication headers required to repeat a selected download
in the paired local app. It does not request the cookies permission or use
chrome.cookies to read the cookie store. YouTube download routes, key discovery,
recording and advanced interception scripts remain excluded.

## Permission justifications

| Permission | Current use |
| --- | --- |
| `alarms` | Recover the local desktop connection after worker suspension. |
| `contextMenus` | User-triggered Send to VidFino/Save as actions. |
| `downloads` | Hand browser downloads to the desktop app when enabled. |
| `scripting` | Register media-overlay scripts after consent and scan images on request. |
| `sidePanel` | Offer the same companion UI in Chrome's side panel. |
| `storage` | Consent/preferences/pairing locally; capture data and queue in session storage. |
| `webNavigation` | Clear per-tab captures on navigation and manage current-page context. |
| `webRequest` | Detect file/media requests and retain needed request/response headers (including Cookie/Set-Cookie/Authorization via extraHeaders) for local download handoff. |
| `http://*/*`, `https://*/*` | Continuous resource discovery and download handoff on user-visited websites, described in the consent UI. No file:// or other schemes. |

The Store edition does not request `cookies`, `tabs` or `declarativeNetRequest`.
Site access is broad because this is a cross-site download companion; it must
not be described as active-tab-only. Optional per-site access would require a
different capture workflow, not merely changing the manifest.

## Privacy fields

Public privacy URL:
https://github.com/orqevian/vidfino/blob/main/PRIVACY.md

Report the actual handling of authentication information (cookies/tokens), web
history/activity (visited resource/page URLs), website content/metadata and
download-related activity, even though it stays local. Do not certify "no user
data handled" or "no authentication information". The desktop task list can also
contain private paths, names and URLs. Review every current Dashboard category
against actual behavior before signing the declarations.

Store 1.0.2 requires a fresh in-product agreement before this header handling;
the no-auth agreement in older builds is deliberately not reused.

No advertising, analytics, sale or unrelated use. No remotely hosted executable
code. All scripts are packaged. Thumbnail images can load from source hosts.
Loopback pairing currently uses unencrypted ws://127.0.0.1; disclose this and
assess the current User Data transport requirements before submission. Pairing
authentication is not transport encryption. Native Messaging is a possible
future transport if review or security requirements require it; it is not yet
implemented.

## Reviewer instructions

1. Use Windows 10/11 x64 and download/extract the desktop ZIP from Releases.
2. Run VidFino.exe and enable browser integration if needed.
3. Install the Store companion; open the popup and review/accept its privacy notice.
4. Choose Pair app and approve the prompt in VidFino.
5. Use a self-hosted public MP4 or other public file that the reviewer is
   authorized to download. The extension should show/send it and display status.
6. With the app closed, queue requests, reopen the app and verify recovery.
7. YouTube is intentionally unsupported; no account or test credentials are needed.

## Remaining owner/review steps

- Developer account registration/verification and accurate support identity.
- Current screenshots, Store description and required promotional assets.
- Complete privacy declarations and explain every permission above.
- Assess local ws:// transport against current handling requirements; do not
  claim Store approval or guaranteed compliance on the basis of a local test.
- Submit through the developer Dashboard and address review feedback.

Build: `npm ci --prefix browser_extension/app`, then `npm run build:store --prefix
browser_extension/app`. An initial Store submission may use this 1.0.2 version;
later Store uploads must increase the extension version.
