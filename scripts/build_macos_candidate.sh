#!/bin/bash
# CANDIDATE native-window macOS build (ad-hoc signed unless MACOS_SIGN_IDENTITY is set; for local verification only).
# Builds build_out/candidate/dist/SaveWaveEditor.app as universal2 with the pywebview native window.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
OUT="build_out/candidate"
[ "$(uname -s)" = Darwin ] || { echo "build_macos_candidate.sh must run on macOS" >&2; exit 1; }
rm -rf "$OUT"
mkdir -p "$OUT"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller "pywebview==6.2.1" "pyobjc==11.1"

.venv/bin/python -m PyInstaller "$ROOT/engine/main.py" --name SaveWaveEditor --windowed --onedir --noconfirm --clean --target-arch universal2 \
  --icon "$ROOT/assets/icon.icns" --osx-bundle-identifier com.clsenterprises.savewaveeditor \
  --distpath "$OUT/dist" --workpath "$OUT/work" --specpath "$OUT" \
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

APP="$OUT/dist/SaveWaveEditor.app"
PLIST="$APP/Contents/Info.plist"
# Native window: a normal app with a Dock icon and menu bar (NOT LSUIElement), so it looks like a program and can be quit.
plutil -replace LSUIElement -bool false "$PLIST"
plutil -replace NSLocalNetworkUsageDescription -string "Finds your PS5 and moves your save over your home network." "$PLIST"
plutil -replace NSHighResolutionCapable -bool true "$PLIST"
bash scripts/sign_macos.sh "$APP"
echo "=== app binary arch ==="
lipo -archs "$APP/Contents/MacOS/SaveWaveEditor"
echo "Built $APP"
