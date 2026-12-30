# Upstream Save Garage sync process

SaveWave Editor is a modified fork of Save Garage by NotHGM. This process keeps track of Save Garage releases and
ports security and bug fixes into SaveWave Editor without breaking the fork's name, notices or support links.

Current upstream baseline: Save Garage v1.70.0, commit `322b478444895c471fb9e559d1b7aa5b8788d4ab`.

## 1. Track upstream releases

- Check the upstream releases page at least once a month. Also check it when a security report points to a Save Garage
  fix: https://github.com/NotHGM/save-garage/releases
- Do not open SaveWave Editor bug reports or security reports on the upstream repository. Use the fork links in
  [README.md](README.md) and [SECURITY.md](SECURITY.md).
- Add one row to the [sync record](#sync-record) for every upstream release you review. Record the release, commit,
  date and decision (ported, skipped or not relevant).
- Add a read-only upstream remote and fetch tags. Never push to upstream:

  ```sh
  git remote add upstream https://github.com/NotHGM/save-garage.git
  git remote set-url --push upstream DISABLED
  git fetch upstream --tags
  ```

- List the changes since the last recorded commit:

  ```sh
  git log --oneline <last-upstream-commit>..<upstream-tag>
  ```

## 2. Pick the fixes to port

- Port security fixes and bug fixes. Do not port new features, new services or upstream release files unless the
  fork needs them.
- Read each change before you port it. Include its tests and any new credit or licence notice it needs.
- Do not merge upstream `main` into the fork. Port small changes one at a time.
- Skip upstream-only services, community links and paid pages. SaveWave Editor does not provide them.

## 3. Port on a branch

1. Start from the fork's current `main`:

   ```sh
   git switch main
   git pull --ff-only origin main
   git switch -c upstream/vX.Y.Z
   ```

2. Cherry-pick a small commit only when it applies cleanly. Otherwise, make the same fix by hand in the fork's files.
3. Keep one topic per commit or pull request. Do not mix unrelated changes or reformatting.
4. If a fix conflicts with fork work, keep the fork behavior and adapt the fix.

## 4. Keep the fork identity

Check every changed file before you commit:

- Keep the app name **SaveWave Editor** and package name **SaveWaveEditor**. Do not restore the Save Garage name,
  wordmark, icon or bundle ID as the fork identity.
- Keep the exact credit line `Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)` and the
  modified-version notice in the README, page footer and Credits view.
- Do not edit `LICENSE` or `NOTICE`. If either file changes, restore it from `main`.
- Keep fork links for downloads, updates, help, issues and security reports. Do not send users to NotHGM or Save Garage
  for SaveWave Editor help.
- Do not add upstream paid pages, paid buttons or the upstream support link to the app or docs. The upstream support
  link stays only in the attribution text.
- Keep `engine/updater.py` pointed at `clsbanks/savewave-editor` with the fork Ed25519 public key.
- Keep fork-specific files under review when porting: `README.md`, `ui/index.html`, `ui/app.js`, `ui/i18n/`,
  `engine/updater.py`, `scripts/package_release.sh`, `.github/workflows/` and `tests/test_fork_guardrails.py`.
- Keep existing upstream copyright headers and add new upstream contributors to `CREDITS.md` when needed.

## 5. Test and review

1. Run the fork guardrails. They check the credit line, unchanged `LICENSE` and `NOTICE`, and blocked links:

   ```sh
   python3 tests/test_fork_guardrails.py -v
   ```

2. Run the affected tests from `tests/`, and run `node --check` on each changed UI script.
3. If the port changes packaging or updates, run `python3 tests/test_platform_update_flow.py -v` on Windows and macOS.
4. For changes that write to saves, test on a real console before release, as [CONTRIBUTING.md](CONTRIBUTING.md)
   explains. Mark it experimental if it is not tested.
5. Push the branch to `origin` and let **Fork checks** pass.
6. Read the diff for leftover Save Garage names, links, logos, support buttons or service settings. Port only what the
   fork needs.

## 6. Record and release

- Update the [sync record](#sync-record) and add the ported fixes and skipped items to [CHANGES.md](CHANGES.md). Name
  the upstream version, commit and pull request or issue.
- Update the "Based on" line in `CHANGES.md` and the status in `SOURCE.txt` when the baseline moves.
- Add any new upstream contributors to [CREDITS.md](CREDITS.md).
- Release with the fork process in [CODE_SIGNING.md](CODE_SIGNING.md). Use the fork release key and fork release files.
  Do not reuse upstream release keys or upload upstream files as SaveWave Editor releases.

## 7. If a port fails

Revert the port commit or pull request on `main`. Keep the upstream row in the sync record with a note about the
problem. Port the fix again on a new branch.

## Sync record

| Upstream release | Upstream commit | Date checked | Fork release or commit | Decision and notes |
|---|---|---|---|---|
| v1.69.1 | `7bd60a4a7d355358bbd26c405b02e1c278445ad9` | 2026-12-27 | v1.69.1 | Initial fork baseline. |
| v1.70.0 | `322b478444895c471fb9e559d1b7aa5b8788d4ab` | 2026-12-30 | v1.70.0 | Full upstream sync into the fork; fork identity and disabled upstream services kept. |
