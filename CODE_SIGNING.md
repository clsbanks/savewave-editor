# Code signing

SaveWave Editor is a modified fork of Save Garage by NotHGM, maintained by CLS Enterprises.

## Status

SaveWave Editor builds are not Authenticode signed, so Windows SmartScreen may warn the first time you run the
installer or app. The upstream Save Garage SignPath workflow in `.github/workflows/windows-release.yml` is kept from
upstream and is not used by this fork.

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
3. Put the packages and a source archive made from the tag (`SaveWaveEditor-X.Y.Z-source.tar.gz`) in one release
   folder. Make a `SHA256SUMS.txt` that lists every file in the folder except `SHA256SUMS.txt` and
   `SHA256SUMS.txt.sig`, with LF line endings. Do not use the workflow's unsigned list as it is.
4. Sign and check the folder:

   ```
   python scripts/sign_release.py sign <release folder>
   python scripts/sign_release.py verify <release folder>
   ```

5. On GitHub, create a published release for the tag (not a draft or prerelease). Upload the Windows, macOS and Linux
   packages, the source archive, `SHA256SUMS.txt` and `SHA256SUMS.txt.sig`. Write the release notes.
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
