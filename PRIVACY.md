# VidFino Browser Companion — Privacy Policy

Effective: 3 December 2026

This policy covers the VidFino browser companion and its transfer of download
requests to the desktop app. The separate VidFino online downloader is not covered
by this extension policy.

## Before collection begins

The extension asks for agreement in its popup before enabling resource capture,
page scripts or desktop pairing. Closing that notice leaves those features off.
Chrome's permission prompt is separate from this agreement.

## Information handled

Both editions handle website and resource URLs, page titles, resource type and
size, basic request details, download/task status and extension preferences.
URLs may themselves contain access tokens or other sensitive information.

**Store companion:** reads request and response headers through Chrome's
webRequest API, including extraHeaders. Headers can include Cookie, Set-Cookie,
Authorization and site-specific authentication information observed on actual
requests. Necessary download headers are retained temporarily and passed to the
paired local desktop app for the selected download. It does not request the
cookies permission or enumerate the browser cookie store with chrome.cookies.
YouTube download routes, key discovery, recording and advanced page interception
tools are not included. Having a link or session does not guarantee that a
resource is accessible, supported or legally downloadable.

Store 1.0.2 asks for a new agreement before handling authentication headers,
even if an earlier Store build was already enabled. The earlier agreement
explicitly excluded these headers and does not authorize the changed handling.

**Local edition:** request headers can include cookies, authorization tokens and
other access information required by the source. On a user-triggered download
from a supported social website, the extension may also read that site's cookies
through the browser cookies API. These details can confer access to a logged-in
session; only pair with a desktop app you trust.

## Use and destinations

Information is used only to discover resources, prepare user-requested downloads,
hand browser downloads to the paired app, and show download status. After
agreement, resource discovery runs on supported HTTP/HTTPS pages; users can turn
off the video overlay and browser download interception in Settings.

Download details are sent to the authenticated desktop app on this computer
through a loopback WebSocket. Current loopback transport is ws://127.0.0.1,
not a connection to a VidFino cloud server and not TLS-encrypted. Pairing limits
access but does not encrypt transport. The desktop app contacts source websites,
redirects and CDNs to fetch files; those services have their own policies.
Remote thumbnails can contact their image hosts when displayed. Opening website,
source or support links also contacts those websites.

There is no extension analytics, advertising, data sale, remote processing
endpoint or upload of browser cookies/headers to a VidFino server.

## Storage and retention

In Chrome, captured resources, short-lived header snapshots and up to 100 waiting
downloads use browser session storage. Header snapshots expire after two minutes
when accessed; other session data is removed when the browser session ends.
Successful handoffs are removed from the waiting queue; failed handoffs remain
for retry during that session. Queued requests may contain sensitive URLs and
authentication headers in either edition.

Preferences, privacy agreement and pairing credentials use extension local
storage and persist across browser restarts. Browser-managed storage is not
application-level encrypted by VidFino. The Firefox local edition falls back to
local storage for captured resources when session storage is unavailable; clear
extension data to remove it. This policy's Store edition refers to Chrome only.

The desktop app maintains separate download files and task history, which may
include URLs and request details. Closing the browser or removing the extension
does not delete desktop data. Manage completed tasks and files in the app and
your operating system.

## Your controls

You can decline initial agreement, turn off browser download interception/video
buttons, close the browser to clear Chrome session capture data, disconnect the
desktop app, or remove the extension to delete its extension storage. To stop
all discovery and page hooks immediately, disable/remove the extension and
reload open pages. Delete desktop history and downloaded files separately.

Only download content you own or have permission to save. The companion does
not grant permission to access private, paid, restricted or protected content.

## Limited Use and contact

VidFino's use of information received from Google APIs adheres to the Chrome
Web Store User Data Policy, including the Limited Use requirements. Data is used
only for the disclosed download-companion functionality.

Privacy questions and deletion guidance:
https://github.com/orqevian/vidfino/issues

Do not post cookies, tokens, private URLs or other secrets in public issues.
Material changes to these practices will be reflected here and, when required,
presented in the extension before the changed processing begins.
