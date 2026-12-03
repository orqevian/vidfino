# VidFino 1.1.4 - Windows x64

Prepared locally on 2026-12-03. Product version 1.1.4, engine compatibility
version 4.6.2, bundled extension 1.0.0. No Store submission performed.
Public source: https://github.com/orqevian/vidfino (desktop and extension only).

## Standalone companion 1.0.2

- Restore observed authentication headers in the Store build through webRequest
  + extraHeaders. Retain needed Cookie/Set-Cookie/Authorization values for the
  paired local app without requesting cookies or calling chrome.cookies.
- Store data handling requires a new privacy agreement; the old no-auth
  agreement does not enable capture after upgrade. Local agreement is unchanged.
- Update privacy policy, UI disclosure and Store authentication-data declarations.
- Native popup/Reload fixes remain in place. Desktop stays at 1.1.4.

## Standalone companion 1.0.1

- Fix native action popup sizing: the former viewport caps could shrink the
  initial Chrome popup to 26 x 26 px. Popup sizing is now intrinsic 440 x 600;
  panel/tab surfaces retain responsive viewport sizing.
- Guard stale content contexts, stop their observers/listeners, remove the
  upstream recursive heartbeat and prevent retired page bridges swallowing events.
- Replace deprecated slider CSS with standard, labelled range inputs.
- Actual unpacked Chrome tests passed for local and Store variants: initial
  popup, privacy acceptance, Reload with an existing page, no captured JS
  exceptions, public resource visible in the Resources UI, and popup reopened.
- Desktop 1.1.4 does not need a matching extension version. Its existing ZIP
  predates this standalone fix; use the latest separate companion release.
- Reload existing video tabs once when upgrading from the older extension.

## 1.1.4 changes

- product.json centralizes product, extension and engine compatibility versions.
- Pairing and CLI expose the VidFino version, not the engine version.
- EN/VI pairing help uses the current brand; Images uses a custom Dropdown.
- Waiting-queue mutations are serialized; concurrent tasks and failed sends survive.
- Explicit privacy agreement precedes capture, page scripts and pairing.
- Separate Store build excludes cookie access, sensitive headers, YouTube routes
  and advanced/key-discovery assets. Store submission has not been performed.
- See CHROME-STORE.md for permission declarations and transport review limits.

Current verification:
- 61 focused Python tests and TypeScript checks passed.
- Queue concurrency/retry/capacity tests and consent-before-capture checks passed
  for both variants, including a simulated service-worker restart.
- Store headers/cookies/domain restrictions and artifact contents passed.
- Eight Chromium popup fixture cases passed across EN/VI, light/dark and
  320/440 px: consent, custom Images dropdown and desktop version labels.
- Source Qt smoke and isolated compiled download checksum passed. The compiled
  handshake and CLI both reported desktop product version 1.1.4.

## Source and licenses

- About links to the VidFino public source repository and website.
- Copyright, attribution and full GPL text remain accessible offline through
  Open-source licenses in both the desktop app and extension.
- The public source export excludes the online web app, credentials, profiles,
  release binaries and private Git history.

## Responsiveness and motion

- Keep the main window and built pages when closing to the tray, instead of
  destroying and reconstructing the UI on every reopen. Explicit Quit still exits.
- Stop forcing Windows EmptyWorkingSet; let the OS manage resident pages.
- Prepare Settings after the first frame, using small UI-thread steps with event
  processing between them. Pause construction during page transitions.
- Construct optional browser-profile menus when opened; preserve choice callbacks.
- Page entrance uses a 12 px movement, 160 ms OutCubic easing; interrupting it with
  another navigation settles to the correct page and restores layout.
- Vertical wheel scrolling is 180 ms instead of the previous 500 ms. Setting
  group expansion is 160 ms. New motion honors Windows client-area animations.
- UI source benchmark, fresh isolated profiles on this machine: initial Settings
  content readiness 575.30 ms before vs 40.29 ms after idle preparation; synchronous
  tray reopen call 121.64 ms before vs 22.53 ms after. Single controlled samples;
  these are not cold EXE startup time or a frame-rate guarantee. Navigation motion
  has a separate configured 160 ms duration.

## Extension UI

- Compact wordmark and localized connection status, simple underline tabs,
  and capture switches in Settings. Connection help opens from the status.
- Larger dropdown options and buttons, clearer borders and selected states.
- Legacy Chinese connection errors are translated; tooltips use localized labels.
- 20 actual Chromium fixture cases across EN/VI, 320/440 px and connection states
  passed. Narrow media-control rows wrap between controls, not inside labels.
- Existing push updates, retry backoff and local-only paired connection retained.
- Opening the desktop app uses a full browser tab for Chrome's confirmation.

## Validation

- 60 focused CLI, bridge, browser service and privacy tests passed. A separate Qt
  regression verifies deferred menus still select the requested profile and reuse
  the built menu on subsequent opens.
- Source Qt smoke: exact local download checksum, hidden card timer stopped,
  immediate update on returning, English default, About website and no observed
  unsolicited HTTP requests.
- Source interaction benchmark: cached Settings retained after tray close/reopen,
  rapid navigation settled with zero offset and enabled layout, reduced motion
  switches instantly. No Qt exceptions in the final runs.
- Existing engine protocols, launch scheme, task data, GPL notices and legacy
  profile folder remain compatible. Existing language selection is preserved.

The build is unsigned. Corresponding source and license notices are required for
public distribution. See README-VIDFINO.md and THIRD-PARTY-NOTICES.md.

The prior 1.1.3 package passed the isolated CLI/download smoke. The 1.1.4
package must pass the same smoke before archiving; measurements are recorded
locally in verification/packaged-smoke.json.
