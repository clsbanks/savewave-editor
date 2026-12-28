#!/bin/bash
# Finishes a macOS .app build: Developer ID sign (hardened runtime), build a dmg, sign it, notarize and staple it.
# Run on a Mac with the Developer ID identity in the keychain and a notarytool keychain profile set up.
# Required:
#   MACOS_SIGN_IDENTITY            Developer ID Application identity, for example "Developer ID Application: CLS Enterprises (TEAMID)"
#   MACOS_NOTARY_KEYCHAIN_PROFILE  notarytool profile made with: xcrun notarytool store-credentials <profile> ...
#   MACOS_NOTARY_KEYCHAIN          optional keychain path when the profile is in a custom keychain
# Usage: scripts/finalize_macos_candidate.sh [SaveWaveEditor.app]
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
OUT="build_out/candidate"
APP="${1:-$OUT/dist/SaveWaveEditor.app}"
[ -d "$APP" ] || { echo "app not found: $APP (build it with scripts/build_macos_candidate.sh first)" >&2; exit 1; }
IDENT="${MACOS_SIGN_IDENTITY:-}"
PROFILE="${MACOS_NOTARY_KEYCHAIN_PROFILE:-}"
[ -n "$IDENT" ] || { echo "set MACOS_SIGN_IDENTITY to your Developer ID Application identity" >&2; exit 1; }
[ -n "$PROFILE" ] || { echo "set MACOS_NOTARY_KEYCHAIN_PROFILE to your notarytool keychain profile" >&2; exit 1; }
NOTARY_ARGS=(--keychain-profile "$PROFILE")
if [ -n "${MACOS_NOTARY_KEYCHAIN:-}" ]; then
  [ -f "$MACOS_NOTARY_KEYCHAIN" ] || { echo "notary keychain not found: $MACOS_NOTARY_KEYCHAIN" >&2; exit 1; }
  NOTARY_ARGS+=(--keychain "$MACOS_NOTARY_KEYCHAIN")
fi
VERSION=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['version'])" "$APP/Contents/Resources/app/build.json" 2>/dev/null || echo "0.0.0")
DMG="$OUT/dist/SaveWaveEditor-$VERSION-macos.dmg"

echo "== Developer ID sign (hardened runtime, timestamp, entitlements) =="
bash scripts/sign_macos.sh "$APP" --identity "$IDENT"

echo "== build dmg =="
rm -f "$DMG"
STAGE="$OUT/dist/dmgstage_final"; rm -rf "$STAGE"; mkdir -p "$STAGE"
cp -R "$APP" "$STAGE/"; ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "SaveWave Editor" -srcfolder "$STAGE" -ov -format UDZO "$DMG"
rm -rf "$STAGE"

echo "== sign dmg =="
codesign --force --timestamp --sign "$IDENT" "$DMG"

echo "== notarize (keychain profile $PROFILE) =="
NOTARY_OUT="$(mktemp -t savewave-notary)"
trap 'rm -f "$NOTARY_OUT"' EXIT
if ! xcrun notarytool submit "$DMG" "${NOTARY_ARGS[@]}" --wait --output-format json > "$NOTARY_OUT"; then
  cat "$NOTARY_OUT" >&2 || true
  exit 1
fi
cat "$NOTARY_OUT"
STATUS="$(plutil -extract status raw -o - "$NOTARY_OUT" 2>/dev/null || true)"
SUBMISSION_ID="$(plutil -extract id raw -o - "$NOTARY_OUT" 2>/dev/null || true)"
if [ "$STATUS" != Accepted ]; then
  echo "notarization was not accepted (status: ${STATUS:-unknown})" >&2
  if [ -n "$SUBMISSION_ID" ]; then
    xcrun notarytool log "$SUBMISSION_ID" "${NOTARY_ARGS[@]}" || true
  fi
  exit 1
fi
echo "== notarization accepted (submission $SUBMISSION_ID)"
echo "== staple + validate =="
xcrun stapler staple "$DMG"
xcrun stapler validate "$DMG"
spctl -a -t open --context context:primary-signature -v "$DMG"
shasum -a 256 "$DMG"
ls -la "$DMG"
