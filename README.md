**SaveWave Editor fork notice**

SaveWave Editor is a modified version of Save Garage. It is not the official Save Garage. NotHGM does not make, check or support SaveWave Editor.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

- Fork owner: CLS Enterprises
- Fork source code: https://github.com/clsbanks/savewave-editor
- Downloads: https://github.com/clsbanks/savewave-editor/releases
- Help, bug reports and feature requests: https://github.com/clsbanks/savewave-editor/issues/new/choose
- Private security reports: https://github.com/clsbanks/savewave-editor/security/advisories/new
- Licence: [LICENSE](LICENSE) · Notice: [NOTICE](NOTICE) · Changes: [CHANGES.md](CHANGES.md) · Upstream sync: [UPSTREAM.md](UPSTREAM.md) · Source note: [SOURCE.txt](SOURCE.txt) · Signing: [CODE_SIGNING.md](CODE_SIGNING.md) · Credits: [CREDITS.md](CREDITS.md)

The original Save Garage project is by NotHGM at https://github.com/NotHGM/save-garage. Its own support page is https://savegarage.dev/support. Support for SaveWave Editor comes from the fork links above, not from NotHGM.

## Download SaveWave Editor

Download SaveWave Editor only from the fork's [Releases page](https://github.com/clsbanks/savewave-editor/releases).

Each release includes:

- `SaveWaveEditor-<version>-windows-x64.zip` for Windows 10 and 11 (x64).
- `SaveWaveEditor-<version>-macos.zip` for macOS.
- `SaveWaveEditor-<version>-linux-x64.tar.gz` for Linux (x86-64).
- `SaveWaveEditor-<version>-source.tar.gz` with the source code for that release.
- `SHA256SUMS.txt` and `SHA256SUMS.txt.sig`, signed with the SaveWave Editor release key.

See [CODE_SIGNING.md](CODE_SIGNING.md) for the signing key fingerprint and how to check a download. Releases are free software under the GNU GPL v3 with the terms in [NOTICE](NOTICE). There is no paid version.

## What SaveWave Editor is

SaveWave Editor is a free, open-source editor for GTA VI story-mode saves on PS5 and Xbox, and for VIctory and Whiplash saves. It runs on your own computer. For PS5, your console sends the save through Data Transfer and [GarlicSaves](https://garlicsaves.com) decrypts it. For Xbox on Windows, it uses the Xbox app and cloud saves. It edits money, weapons, clothes, vehicles, stats, the 100% checklist, cheats and more.

SaveWave Editor is a fan-made tool. It is not made, approved or endorsed by Rockstar Games or Take-Two Interactive.

## Fork changes

This fork is maintained by CLS Enterprises. It uses a new name, logo and app icon, a separate release signing key, its own release files on GitHub, and fork help and support links. See [CHANGES.md](CHANGES.md) for the full list.

The app keeps the required notice that it is a modified version of Save Garage, and the credit line above, in its footer and Credits page.

## Help and support

For help with SaveWave Editor, use these fork links:

- Read the in-app **Help** page first. It answers common questions and error messages.
- Report a bug or ask for a feature in the [fork issue tracker](https://github.com/clsbanks/savewave-editor/issues/new/choose).
- Report a security problem privately through [GitHub private vulnerability reporting](https://github.com/clsbanks/savewave-editor/security/advisories/new).
- Check for a newer version on the [fork Releases page](https://github.com/clsbanks/savewave-editor/releases).

Do not send SaveWave Editor problems to NotHGM, the Save Garage issue tracker or the Save Garage Discord. Those belong to the original Save Garage project.

## Save Garage services that are not in this fork

SaveWave Editor is not the official Save Garage, so these upstream-only services are not part of this fork and are not available here:

- Save Garage's backup service and key relay at savegarage.dev.
- The Save Garage waiting line and community PS5 pool.
- Save Garage's hosted 3D models at savegarage.dev/assets3d. The 3D views that need them are off in this fork.
- Save Garage Discord, VIP, tips, custom roles and official Save Garage releases.

GarlicSaves remains a separate third-party service with its own terms. A jailbroken PS5 of your own can still do the save work locally where SaveWave Editor supports it.

## Updates

SaveWave Editor checks the fork's GitHub releases for updates and verifies the release signature with the fork key pinned in `engine/updater.py`. With automatic updates on, it downloads a new version in the background and installs it after you choose **Update and restart**. Updates do not change your saves, backups or sign-in.

If you run from source or cannot update in place, download the new package from the [fork Releases page](https://github.com/clsbanks/savewave-editor/releases).

## Privacy and network services

SaveWave Editor runs on your computer. It uses GarlicSaves for save decryption and encryption, and GitHub for release downloads, updates and issue reports. It does not send your saves to the fork owner.

Because the hosted Save Garage 3D models are upstream-only, the 3D views that download those models do not work in this fork. Other parts of the editor still work.

## Credits and licence

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

SaveWave Editor is a modified version of Save Garage and is not the official Save Garage. NotHGM does not make, check or support SaveWave Editor.

Save Garage, Copyright (C) 2026 NotHGM. SaveWave Editor is free software under the [GNU GPL v3](LICENSE), with the additional terms in [NOTICE](NOTICE). Keep the credit line above and [NOTICE](NOTICE) with any copy or modified version.

The project builds on other open-source work and community contributions. See [CREDITS.md](CREDITS.md) and the app's Credits page for the full credits. GTA VI artwork belongs to Rockstar Games and Take-Two Interactive, as described in [NOTICE](NOTICE) and the app's Credits page.

The original Save Garage project has its own support page at https://savegarage.dev/support. That page supports NotHGM's original project, not CLS Enterprises or SaveWave Editor.
