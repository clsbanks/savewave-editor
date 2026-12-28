# Code signing

SaveWave Editor is a modified fork of Save Garage by NotHGM, maintained by CLS Enterprises.

## Status

The signing code and test verification are in place. Production trusted signatures are NOT enabled yet: this
repository has no SignPath project/token for Windows and no Apple Developer ID certificate or notary credentials for
macOS. Until those credentials are added, published Windows builds are not Authenticode signed (SmartScreen may warn)
and published macOS packages are not Developer ID signed or notarized (Gatekeeper may warn).

What is verified on every push and pull request:

- `tests/test_platform_update_flow.py` runs on `windows-latest` and `macos-latest`: it stages a release with a real
  Ed25519-signed `SHA256SUMS.txt`, refuses a bad checksum, and installs the update over a portable Windows or macOS
  layout with the real `updater.stage()` and `bootstrap.AppPlan` swap/commit path.

What is verified by the manual **Signing verification** workflow (`.github/workflows/signing-verification.yml`):

- Windows: builds `SaveWave Editor.exe`, signs it with a temporary code-signing certificate through
  `scripts/sign_windows.ps1`, checks the Authenticode signature with `signtool verify /pa` and
  `Get-AuthenticodeSignature`, then runs the update flow test.
- macOS: builds the native arm64 `SaveWaveEditor.app` for the `macos-latest` runner (its setup-python provides
  arm64-only Python, so this is not universal2), signs it ad-hoc through `scripts/sign_macos.sh`, checks `codesign
  --verify --deep --strict`, checks the fork bundle identifier, then runs the update flow test.

These checks use temporary or ad-hoc test certificates only. A test signature is not a trusted production signature.

The portable release zips from `scripts/package_release.sh` hold a `.bat` launcher plus embeddable Python (Windows) or a
`.command` launcher plus source (macOS). They have no first-party `.exe` or `.app` bundle that Authenticode or Apple
notarization can sign. They stay protected by the Ed25519 release signature described above. The signed desktop
packages come from `windows-release.yml` (exe and installer) and `macos-release.yml` (`.app` zip).

## Windows production signing (SignPath, gated)

`.github/workflows/windows-release.yml` is the trusted build and SignPath signing workflow (workflow dispatch only). It
stays off until the repository has a SignPath account with the SaveWave Editor project and GitHub App installed. Set
these repository variables:

- `SIGNPATH_ENABLED=true`
- `SIGNPATH_ORGANIZATION_ID`
- `SIGNPATH_PROJECT_SLUG`
- `SIGNPATH_POLICY_SLUG` (`test-signing` first, then `release-signing` when the production certificate is issued)

Set this repository secret:

- `SIGNPATH_API_TOKEN`

The `sign` job submits `SaveWave Editor.exe` and the installer to SignPath. The `verify` job checks both with
`signtool verify /pa`, pins the signer certificate, and checks that the installer embeds the exact signed exe.
`release-signing` refuses a test-signed artifact.

To sign locally or with your own certificate, run `scripts/sign_windows.ps1 -Files <file> -PfxPath <p12> -PfxPassword
<password>` on Windows. It signs with SHA-256, adds an RFC 3161 timestamp, and verifies each signature.

## macOS production signing and notarization (gated)

`.github/workflows/macos-release.yml` is the macOS release workflow (workflow dispatch only). Run it with `tag` set to
the release tag, for example `v1.69.1`. It checks out that tag and refuses to build or sign when the tag does not match
`engine/app.py` VERSION. Its build job compiles the native arm64 `.app` for the `macos-latest` runner: setup-python on
that runner provides arm64-only Python, so the workflow sets `MACOS_TARGET_ARCH="$(uname -m)"` and does not build a
universal2 app. It checks the ad-hoc signature and uploads an ad-hoc test zip. Its `sign` job runs only when the
repository variable `MACOS_SIGNING_ENABLED=true`, then signs with your Developer ID Application identity and notarizes
with Apple.

Add these repository secrets:

- `MACOS_CERTIFICATE_P12`: base64 of the Developer ID Application `.p12` (with its private key and intermediate if needed)
- `MACOS_CERTIFICATE_PASSWORD`: the `.p12` password
- `MACOS_KEYCHAIN_PASSWORD`: any password for the temporary runner keychain
- `MACOS_NOTARY_KEY_BASE64`: base64 of the App Store Connect API key (`.p8`)
- `MACOS_NOTARY_KEY_ID`: the API key ID
- `MACOS_NOTARY_ISSUER_ID`: the API key issuer ID

Add this repository variable:

- `MACOS_SIGNING_ENABLED=true`

The sign job uses `scripts/sign_macos.sh` with `--notarize`: it signs with the hardened runtime and
`scripts/macos_candidate.entitlements`, submits to `xcrun notarytool`, staples and validates the ticket, checks `spctl`,
and uploads the signed zip as `savewave-editor-macos-signed`. Apple cannot notarize a bare zip or an ad-hoc signature;
it needs the Developer ID signed `.app` inside the zip.

For a local Mac build, set `MACOS_SIGN_IDENTITY` and `MACOS_NOTARY_KEYCHAIN_PROFILE`, then run
`MACOS_NOTARIZE=1 scripts/build_macos.sh`. If the notary profile is stored in a custom keychain, also set
`MACOS_NOTARY_KEYCHAIN` to that keychain path. `scripts/finalize_macos_candidate.sh` also signs, packages and notarizes
a dmg when needed.

## Release signing key

Every SaveWave Editor release is protected by its own Ed25519 release key, set up on 27 December 2026. It is separate
from the upstream Save Garage release key.

- The public key is pinned in the app, in `engine/updater.py` (`PUBLIC_KEY`):
  - hex: `7dd9b91eef28c7b6b1846ad170374cf2a40581e338a6a1c596184820327048fa`
  - fingerprint: `SHA256:aeca18bbcadebdef8cf8da980696cbbbe578abcc18dcf237e7700d6215071423`
- The private key is kept by the fork maintainer at `~/.config/savewave-release/ed25519.key` (mode 600). It is never
  put in a repository, a release or a chat. Back it up somewhere safe and private: without it no update can be signed.
- `scripts/sign_release.py` makes and uses the key:
  - `python scripts/sign_release.py keygen` makes the key once (it never replaces an existing key).
  - `python scripts/sign_release.py pubkey` shows the public key and fingerprint.
  - `python scripts/sign_release.py sign <release folder>` signs `SHA256SUMS.txt` into `SHA256SUMS.txt.sig` and
    checks it with the key pinned in `engine/updater.py`.
  - `python scripts/sign_release.py verify <release folder>` checks a signed release folder.

## Release checklist

1. Set the version in `engine/app.py` and update the docs. Commit and push to `main`. Make the release tag for that
   commit (`git tag -a vX.Y.Z -m "SaveWave Editor X.Y.Z"`) and push the tag.
2. On GitHub, run the **Portable packages** workflow with `tag` set to the release tag (for example `v1.69.1`). It
   checks the tag against `engine/app.py`, builds and checks the Windows, macOS and Linux packages, and uploads them as
   `savewave-editor-X.Y.Z-packages`. Download that artifact.
3. Build the release folder from the downloaded artifact and the tag with the helper. It copies the three packages,
   makes `SaveWaveEditor-X.Y.Z-source.tar.gz` from the tag, writes `SHA256SUMS.txt` and checks every file with the
   updater code before signing (use `--out <folder>` to pick another folder or `--force` to replace a non-empty one):

   ```
   python scripts/prepare_release.py vX.Y.Z <artifact zip or folder>
   ```

4. Sign and check the folder:

   ```
   python scripts/sign_release.py sign <release folder>
   python scripts/sign_release.py verify <release folder>
   ```

5. On GitHub, create a published release for the tag (not a draft or prerelease). Then upload the signed folder and
   update the release notes with the helper. It checks the signature before uploading, replaces files with the same
   names, uploads `SHA256SUMS.txt` and `SHA256SUMS.txt.sig` last, and checks the uploaded sizes and notes on GitHub:

   ```
   python scripts/publish_release.py vX.Y.Z <release folder> --notes <notes file>
   ```
6. Download the published files and run `python scripts/sign_release.py verify <download folder>` again. Confirm the
   updater sees the new release and its files before you announce it.

## What protects every release

- Every release carries a `SHA256SUMS.txt` that lists each file and its SHA-256.
- `SHA256SUMS.txt` is signed with the fork's Ed25519 release key into `SHA256SUMS.txt.sig`.
- The in-app updater downloads a new release only from `clsbanks/savewave-editor` on GitHub and only after it has
  checked the Ed25519 signature with the pinned fork key and confirmed every file in the signed list carries the one
  new version. An update that does not verify is refused.

An attacker would have to hold the fork's private Ed25519 key to get the app to install a tampered update.

## Reporting

Please report security issues as described in [SECURITY.md](SECURITY.md).
