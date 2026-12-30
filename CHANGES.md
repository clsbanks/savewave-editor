# Changes from Save Garage

Project: SaveWave Editor
Fork owner: CLS Enterprises
Fork started: 27 December 2026
Based on: Save Garage by NotHGM (https://github.com/NotHGM/save-garage), version 1.70.0 (commit 322b478444895c471fb9e559d1b7aa5b8788d4ab)

SaveWave Editor is a modified version of Save Garage and is not the official Save Garage. NotHGM does not make, check or support SaveWave Editor.

## 27 December 2026 - Stage 1

- Created this public repository for the fork.
- Added the upstream `LICENSE` (GNU GPL v3) and `NOTICE` files, unchanged.
- Added the credit line "Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)" and the modified-version notice to `README.md`.
- Added `SOURCE.txt` with the source-code link, licence links and credit.
- No source-code changes in this stage. No binary release in this stage.

## 27 December 2026 - Stage 2: upstream source import

- Imported the full upstream Save Garage v1.69.1 source tree, build scripts, tests, docs and notices (upstream commit 7bd60a4a7d355358bbd26c405b02e1c278445ad9).
- `LICENSE` and `NOTICE` are the upstream files, unchanged (SHA-256 matches upstream).
- Added the fork notice at the top of `README.md` (credit line, modified-version notice, source and licence links). The upstream README text below it is unchanged.
- Updated `SOURCE.txt` status to Stage 2.
- No app name, logo, code, build script or update key changes in this stage. No rebrand yet.

### Build check on Windows (27 December 2026)

- Python 3.15.3, Node v26.15.1, PyInstaller 6.22.3.
- `scripts/build_windows.bat` completed and made `build_out/dist/SaveGarage/SaveGarage.exe` (about 20.8 MB).
- The built `SaveGarage.exe` started with `--no-browser --port 7398 --host 127.0.0.1`. `GET /` returned HTTP 200 with the Save Garage page title.
- Running from source (`.venv/Scripts/python engine/main.py --no-browser --port 7399 --host 127.0.0.1`) also returned HTTP 200.
- `.venv/Scripts/python -m compileall -q engine` passed with exit code 0.
- `node --check` passed for all 29 `ui/*.js` files.
- Tests: 48 tests for frozen data, boot check, updater and update prompt passed. This is not a full test-suite pass. The full `pytest tests -q` run needs extra test packages not in `requirements.txt` (`pytest`, `numpy`, `Pillow`); 2 test files need macOS-only `pty`/`termios` modules; and the full run was stopped after about 1% in 3 minutes (too slow for this check). A wider set of 10 start and Windows helper test files gave 155 passed and 20 failed; the failures came from tests that expect POSIX paths or a different PowerShell setup than this computer. No app code was changed to make any check pass.

## 27 December 2026 - Stage 3: rebrand to SaveWave Editor

- New name and logo: the app is now SaveWave Editor. New wordmark (`ui/art/wordmark.svg`) and app icon (`assets/icon.svg`, `ui/art/icon.svg`, favicon, PNG sizes, `.ico` and `.icns`). The upstream Save Garage name, wordmark and icon are no longer used as the fork's identity.
- App shell: page title, meta tags, header wordmark, footer and Credits view now show SaveWave Editor. The footer and Credits view show `SaveWave Editor © 2026 CLS Enterprises`.
- Required notices in the app: the footer and the Credits view show the exact line `Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)` with its link, the modified-version notice ("SaveWave Editor is a modified version of Save Garage and is not the official Save Garage. NotHGM does not make, check or support SaveWave Editor."), and links to the fork source, `LICENSE`, `NOTICE` and `CHANGES.md`.
- App text: user-facing strings in `ui/` (English and the 15 translations in `ui/i18n/`) and `engine/` now say SaveWave Editor. Tests were updated to the same strings. Upstream copyright headers in source files, `LICENSE`, `NOTICE`, `README.md` upstream text and `CREDITS.md` history stay as they were.
- Upstream services and community stay named Save Garage: the backup service, key relay, waiting line, community PS5 pool, 3D assets at savegarage.dev, Save Garage Discord, VIP, tips/support and official Save Garage releases keep their upstream names and links. The Support and VIP buttons and the Discord page point to Save Garage's own pages, not to SaveWave Editor or CLS Enterprises.
- Build and package names: `SaveWaveEditor` for the portable app, launchers, archives, Linux build and PyInstaller exe; `SaveWave Editor` for the Windows desktop app exe, project and installer; installer publisher and company `CLS Enterprises`; installer copyright carries the credit line.
- Updates: `engine/updater.py` now checks releases in `clsbanks/savewave-editor`. The fork has no release signing key yet: `PUBLIC_KEY` is still the upstream key and is documented as pending. Until a fork key replaces it, fork releases are refused by the updater (they fail signature checks).
- Internal names kept for compatibility and to limit risk: `SAVEGARAGE_*` environment variables (for example `SAVEGARAGE_DATA`), `savegarage.dev` service endpoints and paths, module and data names, and upstream support/community URLs.
- Docs: `CREDITS.md`, `ui/art/CREDITS.md`, `SOURCE.txt` and this file updated for the rebrand. `README.md` has the fork notice updated for Stage 3; the upstream README below it is unchanged.
- Known follow-ups for the next stage: set a fork release signing key; review help and error text that still tells players to download from savegarage.dev (the fork has no release there); the hosted 3D assets, token-gated relay and community PS5 pool are upstream services and are not available to this fork.
- Not done in this stage: no fork release or binary artifact was published.

### Check after the rebrand (27 December 2026)

- Python 3.15.3, Node v26.15.1, PyInstaller 6.22.3 (in a temporary virtual environment with `requirements.txt` and `pyinstaller`).
- `scripts/build_windows.bat` completed with exit code 0 and made `build_out/dist/SaveWaveEditor/SaveWaveEditor.exe` (about 20.8 MB) with the new icon.
- The built `SaveWaveEditor.exe` started with `--no-browser --port 7411 --host 127.0.0.1`. `GET /` returned HTTP 200 with the title `SaveWave Editor: GTA VI save editor for PS5 and Xbox`. The page HTML contained the new wordmark alt text, `SaveWave Editor © 2026 CLS Enterprises.`, the exact credit line with its link, the modified-version notice and the fork source link.
- `GET /art/wordmark.svg` and `GET /art/icon.svg` returned HTTP 200 as `image/svg+xml`; the wordmark title is `SaveWave Editor`. The new PNG icon was opened and checked by eye (gradient tile, sun and dark waves). The page itself was not opened in a browser for a visual check.
- `.venv/Scripts/python -m compileall -q engine` passed with exit code 0. `node --check` passed for all `ui/*.js` files. All `ui/i18n/*.json` files parse as JSON. `node --test tests/boot_check.test.mjs` gave 16 passed.
- `pytest` on 9 test modules (frozen data, updater on Windows, boot check, update prompt, updater proxy, black page, GarlicSaves header and sign-in, proxy detection) gave 124 passed and 2 failed. The 2 failures are proxy tests in `tests/test_garlic190_signin.py` and `tests/test_signin43_156.py`: they expect uppercase/lowercase proxy variable names that this Windows Python resolves differently. They are not from the rebrand. This is not a full test-suite pass, and no full-suite run was made in this stage.

## 27 December 2026 - Stage 4: fork release signing key

- Created the SaveWave Editor fork release key (Ed25519) with `scripts/sign_release.py keygen`. The private key is at `~/.config/savewave-release/ed25519.key` (mode 600) on the maintainer's computer. It is not in this repository, and it is not printed in logs or chat.
- Public key: `7dd9b91eef28c7b6b1846ad170374cf2a40581e338a6a1c596184820327048fa`
- Fingerprint: `SHA256:aeca18bbcadebdef8cf8da980696cbbbe578abcc18dcf237e7700d6215071423`
- Pinned the fork public key in `engine/updater.py` (`PUBLIC_KEY`) in place of the upstream Save Garage key. The updater checks releases from `clsbanks/savewave-editor` and verifies `SHA256SUMS.txt` signatures with this fork key.
- Updated `scripts/sign_release.py` to use the fork key folder `~/.config/savewave-release/ed25519.key` and the fork PEM example name.
- Rewrote `CODE_SIGNING.md` for the fork: no Authenticode signing yet, the fork Ed25519 release key and how to sign a release.
- Updated `README.md` and `SOURCE.txt` for Stage 4. No release was published in this stage.

### Check after setting up the key (27 December 2026)

- `scripts/sign_release.py pubkey` shows the public key and fingerprint above.
- `scripts/sign_release.py sign` and `verify` passed on a test release folder with the three SaveWave Editor archive names for 1.69.1 (exit 0). `updater.verified_sums` accepted the signed list.
- Tampered sums were refused with `bad_signature`. A changed archive file was refused with `does not match its SHA-256`. A signature from a different key was refused with `bad_signature`. `sign` with a different key was refused because it is not the pinned key.
- Python compile check passed. `node --check ui/app.js` passed. 5 updater and boot test modules gave 48 passed.
- Not done: no release was built, signed or published in this stage. A full test-suite run was not made.

## 27 December 2026 - Stage 5: first public release (v1.69.1)

- Published the first SaveWave Editor release on GitHub: https://github.com/clsbanks/savewave-editor/releases/tag/v1.69.1 . The release tag `v1.69.1` points at the release commit on `main`.
- Release assets:
  - `SaveWaveEditor-1.69.1-windows-x64.zip` (58,512,316 bytes, SHA-256 `eacefa0036c4888a1b4f368f2d1b6275daebd3ff75332d3bb70316417d36f5dc`): the portable Windows 10/11 build. It holds the app files, the official embeddable Python 3.14.10, `cryptography` 44.0.3, `psutil` 7.2.2 and their dependencies, `Start SaveWave Editor.bat`, `README.txt` and `build.json`. Built with the Windows steps of `scripts/package_release.sh`.
  - `SaveWaveEditor-1.69.1-macos.zip` (42,256,734 bytes, SHA-256 `d73dbfd5446bd673f2c1020ef5576cbbbfb9d6cf99fa228f4554b5d3c6d9196c`): the macOS package with the app files, `Start SaveWave Editor.command`, `README.txt` and `build.json`. It uses the Mac's Python 3.9 or newer on first start. Not signed or notarised by Apple.
  - `SaveWaveEditor-1.69.1-linux-x64.tar.gz` (68,125,967 bytes, SHA-256 `f924855250d707ac2841de4b607c3560fcdbdb86be894de20a7d582d271e3a08`): the self-contained Linux PyInstaller build with `SaveWaveEditor`, `_internal`, `README.txt` and `build.json`.
  - `SaveWaveEditor-1.69.1-source.tar.gz`: the matching source at tag `v1.69.1`. GitHub also gives the tag's source zip and tar.gz on the release page.
  - `SHA256SUMS.txt` and `SHA256SUMS.txt.sig`: the SHA-256 of the Windows, macOS and Linux packages and the source archive, signed with the fork Ed25519 release key (fingerprint `SHA256:aeca18bbcadebdef8cf8da980696cbbbe578abcc18dcf237e7700d6215071423`).
- The macOS and Linux packages were added on 27 December 2026 after the first Windows-only upload. They were built from tag `v1.69.1` with `.github/workflows/portable-packages.yml` on Ubuntu, which runs `scripts/package_release.sh`. `SHA256SUMS.txt` and its signature were replaced with the list of all four files. The source archive at tag `v1.69.1` is unchanged.
- The Windows files are not Authenticode signed (see `CODE_SIGNING.md`).
- Updated the fork notice in `README.md` and the status in `SOURCE.txt` for the release.

### Check before publishing (27 December 2026)

- `engine/updater.py` unpacked the Windows zip and `check_package` accepted it as the Windows build of 1.69.1: 896 app files and 208 Python runtime files, with the runtime fingerprint in `build.json` matching.
- Started the app from the unpacked zip with the embedded Python 3.14.10 (`app/engine/main.py --no-browser --port 7433 --host 127.0.0.1`). The embedded Python imported `cryptography` 44.0.3 and `psutil` 7.2.2. `GET /` returned HTTP 200, the title `SaveWave Editor: GTA VI save editor for PS5 and Xbox`, the footer `SaveWave Editor © 2026 CLS Enterprises.`, the exact credit line with its link, and the modified-version notice.
- `python -m compileall -q engine` passed. `node --check` passed for all `ui/*.js` files. 5 updater and boot test modules gave 48 passed.
- After adding the macOS and Linux packages: `updater.unpack` and `check_package` accepted `SaveWaveEditor-1.69.1-macos.zip` (macos 1.69.1, 896 files) and `SaveWaveEditor-1.69.1-linux-x64.tar.gz` (linux 1.69.1, 854 files). The Linux build started on the Ubuntu runner (`--no-browser --port 7444 --host 127.0.0.1`) and served the SaveWave Editor page with the credit line and modified-version notice. The mac launcher passed `bash -n`, and its zip keeps the executable bit. The mac launcher was not run on a Mac.
- Not done in this stage: no full test-suite run; no browser visual check; no console test; no run of the macOS package on a Mac.


## 30 December 2026 - Stage 6: sync with Save Garage 1.70.0 (v1.70.0)

- Imported the full upstream Save Garage v1.70.0 source tree (commit 322b478444895c471fb9e559d1b7aa5b8788d4ab). This adds the 1.70.0 features and fixes: the Map builder, the new Wardrobe with make-up and hairstyles, NPC body and outfit options, Car Editor Studio updates, the Safety page, more story fixes, games and completion changes, and Hungarian as the 17th language.
- Kept the SaveWave Editor identity: app and package names, logo and icon, fork release signing key, fork help and support links, the required credit line and modified-version notice, unchanged LICENSE and NOTICE, and the fork's disabled upstream services (hosted web editor, backup relay, waiting line, community pool and hosted 3D models).
- Rebranded the new upstream UI text and translations to SaveWave Editor, keeping the upstream Save Garage service names where they refer to NotHGM's services and the required attribution.
- Updated the upstream baseline in UPSTREAM.md and SOURCE.txt, and version 1.70.0 in engine/app.py and CITATION.cff.
- Release v1.70.0 is built with the fork release key and fork release files (see CODE_SIGNING.md).
