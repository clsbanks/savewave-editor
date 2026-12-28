#!/bin/bash
# Signs a macOS .app bundle and optionally notarizes it.
# Without a Developer ID identity (MACOS_SIGN_IDENTITY unset or "-"), signs ad-hoc for local and test builds.
# With a Developer ID Application identity, uses the hardened runtime, a secure timestamp and the fork entitlements.
# --notarize requires MACOS_NOTARY_KEYCHAIN_PROFILE (and MACOS_NOTARY_KEYCHAIN when the profile is in a custom keychain)
# and submits a temporary zip to Apple's notary service, checks it was accepted, staples the ticket to the app, and
# verifies it with stapler and Gatekeeper.
# --zip writes a zip of the signed (and stapled, when notarized) app.
set -euo pipefail

usage() {
  sed -n '2,8p' "$0"
  echo "usage: $0 <SaveWaveEditor.app> [--identity ID] [--notarize] [--zip FILE]"
}

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENT="$ROOT/scripts/macos_candidate.entitlements"
APP=""
IDENT="${MACOS_SIGN_IDENTITY:--}"
NOTARIZE=0
ZIP=""

while [ $# -gt 0 ]; do
  case "$1" in
    --identity) [ $# -ge 2 ] || { usage >&2; exit 2; }; IDENT="$2"; shift 2 ;;
    --notarize) NOTARIZE=1; shift ;;
    --zip) [ $# -ge 2 ] || { usage >&2; exit 2; }; ZIP="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
    *)
      [ -z "$APP" ] || { echo "more than one app path given" >&2; usage >&2; exit 2; }
      APP="$1"; shift ;;
  esac
done

[ -n "$APP" ] && [ -d "$APP" ] || { echo "not an .app folder: ${APP:-<missing>}" >&2; usage >&2; exit 2; }
[ "$(uname -s)" = Darwin ] || { echo "sign_macos.sh must run on macOS" >&2; exit 1; }

if [ "$IDENT" = "-" ] || [ -z "$IDENT" ]; then
  IDENT="-"
  echo "== ad-hoc code sign (local and test builds; not for release)"
  codesign --force --deep --sign - "$APP"
else
  [ -f "$ENT" ] || { echo "missing entitlements file: $ENT" >&2; exit 1; }
  echo "== Developer ID code sign: $IDENT"
  codesign --force --deep --options runtime --timestamp --entitlements "$ENT" --sign "$IDENT" "$APP"
fi

echo "== verify code signature"
codesign --verify --deep --strict --verbose=2 "$APP"

if [ "$NOTARIZE" = 1 ]; then
  if [ "$IDENT" = "-" ]; then
    echo "--notarize needs a Developer ID Application identity (MACOS_SIGN_IDENTITY or --identity)" >&2
    exit 1
  fi
  PROFILE="${MACOS_NOTARY_KEYCHAIN_PROFILE:-}"
  [ -n "$PROFILE" ] || { echo "MACOS_NOTARY_KEYCHAIN_PROFILE is required for --notarize" >&2; exit 1; }
  NOTARY_ARGS=(--keychain-profile "$PROFILE")
  if [ -n "${MACOS_NOTARY_KEYCHAIN:-}" ]; then
    [ -f "$MACOS_NOTARY_KEYCHAIN" ] || { echo "notary keychain not found: $MACOS_NOTARY_KEYCHAIN" >&2; exit 1; }
    NOTARY_ARGS+=(--keychain "$MACOS_NOTARY_KEYCHAIN")
  fi
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "== notarize with keychain profile $PROFILE"
  ditto -c -k --keepParent "$APP" "$TMP/notarize.zip"
  NOTARY_OUT="$TMP/notary-submit.json"
  if ! xcrun notarytool submit "$TMP/notarize.zip" "${NOTARY_ARGS[@]}" --wait --output-format json > "$NOTARY_OUT"; then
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
  echo "== staple and validate the notarization ticket"
  xcrun stapler staple "$APP"
  xcrun stapler validate "$APP"
  spctl --assess --type execute --verbose=4 "$APP"
fi

if [ -n "$ZIP" ]; then
  mkdir -p "$(dirname "$ZIP")"
  rm -f "$ZIP"
  ditto -c -k --keepParent "$APP" "$ZIP"
  echo "packaged $ZIP"
fi
