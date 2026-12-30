# SaveWave Editor - Copyright (C) 2026 CLS Enterprises - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Upload a prepared and signed release folder to the GitHub release for its tag, and set its notes.

  python scripts/publish_release.py v1.69.1 <release folder> --notes <notes file>

The folder must have been made by scripts/prepare_release.py and signed by scripts/sign_release.py sign. The script
checks the signature and every file before it uploads anything. It needs the GitHub CLI (gh), logged in to an account
that can write releases for the fork. The release for the tag must already exist and be published (not a draft or
prerelease). Uploaded files replace GitHub release files with the same names; the checksum files go last. After the
upload, the script asks the mirror repository (clsbanks/savewave-mirror) to copy the three release files, so the mirror
follows each new release right away."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sign_release  # noqa: E402

REPO = 'clsbanks/savewave-editor'
MIRROR_REPO = 'clsbanks/savewave-mirror'
MIRROR_WORKFLOW = 'mirror-latest-release.yml'
SUMS, SIG = sign_release.SUMS, sign_release.SIG
TAG_RE = re.compile(r'v[0-9]+\.[0-9]+\.[0-9]+')


class Refused(Exception):
    pass


def gh(*args):
    try:
        r = subprocess.run(['gh'] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace')
    except FileNotFoundError:
        raise Refused('the GitHub CLI (gh) is not installed or not on PATH')
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or '').strip().replace('\n', ' ')
        raise Refused('gh %s failed: %s' % (args[0], msg[:500]))
    return r.stdout


def release_view(tag, fields):
    raw = gh('release', 'view', tag, '--repo', REPO, '--json', fields)
    try:
        data = json.loads(raw)
    except ValueError:
        raise Refused('gh returned bad JSON for release %s' % tag)
    if not isinstance(data, dict):
        raise Refused('gh returned no release for %s' % tag)
    return data


def norm(text):
    return (text or '').replace('\r\n', '\n').replace('\r', '\n').strip()


def start_mirror(tag):
    """Ask the mirror repository to copy the three files for this release now."""
    try:
        gh('workflow', 'run', MIRROR_WORKFLOW, '--repo', MIRROR_REPO, '--ref', 'main')
    except Refused as e:
        raise Refused('the release is uploaded, but the mirror copy could not start: %s' % e)
    print('Started the mirror copy for %s: https://github.com/%s/actions/workflows/%s' % (tag, MIRROR_REPO, MIRROR_WORKFLOW))


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('tag', help='release tag, for example v1.69.1')
    p.add_argument('folder', help='prepared and signed release folder')
    p.add_argument('--notes', required=True, metavar='FILE', help='markdown file with the release notes')
    a = p.parse_args(argv)

    if not TAG_RE.fullmatch(a.tag):
        raise Refused('tag must look like vX.Y.Z, got %r' % a.tag)
    folder = Path(a.folder).expanduser().resolve()
    if not folder.is_dir():
        raise Refused('release folder not found: %s' % folder)
    try:
        version = sign_release.check_folder(folder)
    except Exception as e:
        raise Refused('%s is not a prepared and signed release folder: %s' % (folder, e))
    if a.tag != 'v' + version:
        raise Refused('tag %s does not match the signed release version %s' % (a.tag, version))

    notes_path = Path(a.notes).expanduser().resolve()
    if not notes_path.is_file():
        raise Refused('notes file not found: %s' % notes_path)
    notes = norm(notes_path.read_text(encoding='utf-8'))
    if not notes:
        raise Refused('notes file is empty: %s' % notes_path)

    local = {p.name: p.stat().st_size for p in folder.iterdir() if p.is_file()}
    data_files = sorted(p for p in folder.iterdir() if p.is_file() and p.name not in (SUMS, SIG))
    try:
        rel = release_view(a.tag, 'url,isDraft,isPrerelease,assets')
    except Refused as e:
        raise Refused('cannot open the GitHub release for %s: %s' % (a.tag, e))
    if rel.get('isDraft') or rel.get('isPrerelease'):
        raise Refused('release %s is a draft or prerelease; publish it before uploading files' % a.tag)

    print('Signed folder OK for %s. Uploading %d files to release %s...' % (version, len(local), a.tag))
    gh('release', 'upload', a.tag, '--repo', REPO, '--clobber', *[str(p) for p in data_files])
    gh('release', 'upload', a.tag, '--repo', REPO, '--clobber', str(folder / SUMS), str(folder / SIG))

    rel = release_view(a.tag, 'url,assets')
    assets = {x.get('name'): x for x in rel.get('assets') or [] if isinstance(x, dict)}
    for name, size in sorted(local.items()):
        asset = assets.get(name)
        if asset is None:
            raise Refused('the release has no file %s after the upload' % name)
        if asset.get('state') != 'uploaded':
            raise Refused('%s on GitHub is not uploaded (state %r)' % (name, asset.get('state')))
        if asset.get('size') != size:
            raise Refused('%s on GitHub has %r bytes; the local file has %d' % (name, asset.get('size'), size))

    gh('release', 'edit', a.tag, '--repo', REPO, '--notes-file', str(notes_path))
    check = release_view(a.tag, 'url,body')
    if norm(check.get('body')) != notes:
        raise Refused('the release notes on GitHub do not match %s after the update' % notes_path)
    print('Uploaded %d files and updated the release notes for %s.' % (len(local), a.tag))
    print(rel.get('url') or check.get('url') or 'https://github.com/%s/releases/tag/%s' % (REPO, a.tag))
    start_mirror(a.tag)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError, ValueError) as e:
        sys.exit('publish_release.py: %s' % e)
