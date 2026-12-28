#!/bin/bash
# Builds build_out/dist/SaveWaveEditor.app (native WKWebView window via pywebview) and
# build_out/dist/SaveWaveEditor-macos.zip on a Mac.
# MACOS_TARGET_ARCH defaults to universal2 (Intel and Apple Silicon) for local builds with a universal2 Python.
# The GitHub CI workflows set it to `uname -m` because setup-python on macos-latest provides arm64-only Python, so CI
# builds a native arm64 app, not universal2. To build for this Mac only, set it to `uname -m`.
# Signing: set MACOS_SIGN_IDENTITY to your Developer ID Application identity and MACOS_NOTARY_KEYCHAIN_PROFILE to notarize
# (MACOS_NOTARIZE=1); otherwise the app is ad-hoc signed for local and test builds. See CODE_SIGNING.md.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PY="${PYTHON:-python3}"
TARGET_ARCH="${MACOS_TARGET_ARCH:-universal2}"
[ "$(uname -s)" = Darwin ] || { echo "build_macos.sh must run on macOS" >&2; exit 1; }
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller

# Universal2 (Intel and Apple Silicon), for local builds with a universal2 Python (not the CI path): PyInstaller only
# makes a universal2 app when every bundled binary extension is universal2. cryptography ships a universal2 wheel, but
# cffi and psutil ship per-arch wheels, so rebuild just those two from source as universal2 (ARCHFLAGS makes clang emit
# both slices). The venv uses the system's universal2 Python.
if [ "$TARGET_ARCH" = universal2 ]; then
  CFFI_V=$(.venv/bin/pip show cffi 2>/dev/null | awk '/^Version/{print $2}')
  PSUTIL_V=$(.venv/bin/pip show psutil 2>/dev/null | awk '/^Version/{print $2}')
  ARCHFLAGS="-arch arm64 -arch x86_64" .venv/bin/pip install -q --force-reinstall --no-deps --no-binary :all: \
    "cffi==$CFFI_V" "psutil==$PSUTIL_V"
fi

# The native window (engine/macwindow.py): pywebview on a WKWebView, so the packaged app opens in its own window
# instead of the browser. pyobjc ships universal2 wheels, so they work for both universal2 and native arm64 builds.
.venv/bin/pip install -q "pywebview==6.2.1" "pyobjc==11.1"

.venv/bin/python -m PyInstaller "$ROOT/engine/main.py" --name SaveWaveEditor --windowed --onedir --noconfirm --clean \
  --target-arch "$TARGET_ARCH" \
  --icon "$ROOT/assets/icon.icns" --osx-bundle-identifier com.clsenterprises.savewaveeditor \
  --distpath build_out/dist --workpath build_out/work --specpath build_out \
  --paths "$ROOT/engine" \
  --add-data "$ROOT/vendor:vendor" --add-data "$ROOT/ui:ui" --add-data "$ROOT/engine/workers:engine/workers" --add-data "$ROOT/engine/bodysliders.json:." --add-data "$ROOT/engine/npcclothes.json:." \
  --add-data "$ROOT/LICENSE:." --add-data "$ROOT/CREDITS.md:." --add-data "$ROOT/README.md:." \
  --hidden-import app --hidden-import money --hidden-import garlic --hidden-import savedit --hidden-import statnames \
  --hidden-import sqlite3 --hidden-import ipaddress --hidden-import select --hidden-import uuid --hidden-import hashlib \
  --hidden-import tempfile --hidden-import argparse --hidden-import contextlib --hidden-import stat --hidden-import zipfile \
  --hidden-import runpy --hidden-import urllib.parse \
  --hidden-import macwindow --hidden-import webview.platforms.cocoa --hidden-import bottle --hidden-import proxy_tools \
  --collect-all cryptography --collect-all psutil \
  --collect-all webview --collect-all objc --collect-all AppKit --collect-all Foundation --collect-all WebKit \
  --collect-all Quartz --collect-all Security --collect-all UniformTypeIdentifiers --collect-submodules PyObjCTools

APP=build_out/dist/SaveWaveEditor.app
PLIST="$APP/Contents/Info.plist"
# A normal app with a Dock icon and menu bar (the native window, not a background browser launcher), so it looks like
# a program and can be quit. macOS asks before the app reaches the PS5 on the local network.
plutil -replace LSUIElement -bool false "$PLIST"
plutil -replace NSHighResolutionCapable -bool true "$PLIST"
plutil -replace NSLocalNetworkUsageDescription -string "Finds your PS5 and moves your save over your home network." "$PLIST"
echo "=== app binary arch ==="; lipo -archs "$APP/Contents/MacOS/SaveWaveEditor"
if [ "${MACOS_NOTARIZE:-0}" = 1 ]; then
  bash scripts/sign_macos.sh "$APP" --notarize --zip build_out/dist/SaveWaveEditor-macos.zip
else
  bash scripts/sign_macos.sh "$APP" --zip build_out/dist/SaveWaveEditor-macos.zip
fi
echo "Built $APP"
