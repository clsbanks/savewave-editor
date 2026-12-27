# Changes from Save Garage

Project: SaveWave Editor
Fork owner: CLS Enterprises
Fork started: 27 December 2026
Based on: Save Garage by NotHGM (https://github.com/NotHGM/save-garage), version 1.69.1 (commit 7bd60a4a7d355358bbd26c405b02e1c278445ad9)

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

Next stage: rebrand the app and publish the first fork build with its matching source.
