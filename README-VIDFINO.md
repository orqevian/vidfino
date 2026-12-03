# VidFino 1.1.3 for Windows

Website: https://vidfino.com

Extract the complete portable ZIP, then run `VidFino.exe`. English is the default
for new profiles. Choose another language in Settings if preferred.

The bundled VidFino browser extension connects to this app on localhost with
explicit pairing approval. Open Settings > Browser extension > Open folder to
prepare its local files, then use Load unpacked in your browser. No Chrome Web
Store installation is required. Both the app and extension use the VidFino mark.

The portable data folder remains `MorrowFetch` to preserve compatibility.
To reuse an earlier portable profile, close the old app and copy its
`MorrowFetch` folder into this extracted release. Keep a backup of the old
folder. Its selected language and pairing token are preserved. Run one copy
at a time. Existing `morrowfetch://` launch links remain supported.

The app does not automatically download updates, plugins or runtimes. Bundled
tools are provided locally. Downloads, source login, source CDNs and optional
torrent/eD2k peers still use the network. The website opens only when selected.
The local companion does not need a VidFino web account.

Modified from Ghost Downloader 4.6.2 under GPL-3.0. See LICENSE and
THIRD-PARTY-NOTICES.md. Corresponding source:
https://github.com/orqevian/vidfino

Build with the repository's Python environment: run
`python scripts/prepare_morrow.py`, `python scripts/deploy.py`, and
`python scripts/package_morrow.py`. After packaged verification and removing
the test profile from the new release, run
`python scripts/package_morrow.py --archive`.
