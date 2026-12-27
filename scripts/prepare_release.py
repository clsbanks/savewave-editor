# SaveWave Editor - Copyright (C) 2026 CLS Enterprises - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Build a release folder from the Portable packages workflow artifact and the source of a release tag.

  python scripts/prepare_release.py v1.69.1 <artifact>

<artifact> is the zip downloaded from the Portable packages workflow, or its extracted folder. The script checks the
tag against engine/app.py at that tag, copies the Windows, macOS and Linux packages, makes the tag's source archive
(SaveWaveEditor-<version>-source.tar.gz, or uses --source-archive), writes SHA256SUMS.txt and checks all the files with
the updater code before signing. The release folder defaults to build_out/release; use --out to choose another folder
and --force to replace one that is not empty. It does not sign: run scripts/sign_release.py sign after it."""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
import updater  # noqa: E402

SUMS, SIG = 'SHA256SUMS.txt', 'SHA256SUMS.txt.sig'
TAG_RE = re.compile(r'v([0-9]+\.[0-9]+\.[0-9]+)')


class Refused(Exception):
    pass


def git(*args):
    r = subprocess.run(['git', '-C', str(ROOT)] + list(args), capture_output=True)
    if r.returncode != 0:
        raise Refused('git %s failed: %s' % (' '.join(args), r.stderr.decode('utf-8', 'replace').strip()))
    return r.stdout.decode('utf-8', 'replace')


def tag_version(tag):
    if not TAG_RE.fullmatch(tag):
        raise Refused('tag must look like vX.Y.Z, got %r' % tag)
    try:
        git('rev-parse', '-q', '--verify', 'refs/tags/%s^{commit}' % tag)
    except Refused:
        raise Refused('%s is not a tag in this repository. Fetch tags first (git fetch --tags).' % tag)
    try:
        text = git('show', '%s:engine/app.py' % tag)
    except Refused:
        raise Refused('cannot read engine/app.py at tag %s' % tag)
    m = re.search(r"^VERSION = '([0-9]+\.[0-9]+\.[0-9]+)'", text, re.M)
    if not m:
        raise Refused('engine/app.py at %s has no VERSION' % tag)
    version = m.group(1)
    if tag != 'v' + version:
        raise Refused('tag %s does not match engine/app.py VERSION %s' % (tag, version))
    return version


def artifact_files(artifact, tmp):
    if artifact.is_dir():
        return artifact
    if not artifact.is_file():
        raise Refused('artifact not found: %s' % artifact)
    if not zipfile.is_zipfile(artifact):
        raise Refused('artifact is neither a folder nor a zip file: %s' % artifact)
    dest = Path(tmp).resolve()
    with zipfile.ZipFile(artifact) as z:
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if target != dest and dest not in target.parents:
                raise Refused('artifact has an unsafe path: %s' % info.filename)
        z.extractall(dest)
    return dest


def find_one(base, name):
    hits = list(base.rglob(name))
    if not hits:
        raise Refused('artifact is missing %s' % name)
    if len(hits) > 1:
        raise Refused('artifact has more than one %s' % name)
    return hits[0]


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def make_source_archive(tag, version, dest, given=None):
    prefix = 'SaveWaveEditor-%s' % version
    if given is not None:
        given = Path(given).expanduser().resolve()
        if not given.is_file():
            raise Refused('source archive not found: %s' % given)
        shutil.copyfile(given, dest)
        how = 'copied from %s' % given
    else:
        with open(dest, 'wb') as f:
            r = subprocess.run(['git', '-C', str(ROOT), 'archive', '--format=tar.gz', '--prefix=%s/' % prefix, tag],
                               stdout=f, stderr=subprocess.PIPE)
        if r.returncode != 0:
            raise Refused('git archive %s failed: %s' % (tag, r.stderr.decode('utf-8', 'replace').strip()))
        how = 'made from tag %s' % tag
    try:
        with tarfile.open(dest, 'r:gz') as t:
            apps = [n for n in t.getnames() if n.endswith('/engine/app.py')]
            if len(apps) != 1:
                raise Refused('%s has no single engine/app.py' % dest.name)
            text = t.extractfile(apps[0]).read().decode('utf-8', 'replace')
    except (OSError, tarfile.TarError) as e:
        raise Refused('%s is not a readable .tar.gz: %s' % (dest.name, e))
    m = re.search(r"^VERSION = '([0-9]+\.[0-9]+\.[0-9]+)'", text, re.M)
    if not m or m.group(1) != version:
        raise Refused('%s is not the source of version %s' % (dest.name, version))
    print('source archive: %s (%s)' % (dest.name, how))


def check_packages(folder, version):
    prefix = 'SaveWaveEditor-%s' % version
    packages = [(prefix + '-windows-x64.zip', 'zip', 'windows'),
                (prefix + '-macos.zip', 'zip', 'macos'),
                (prefix + '-linux-x64.tar.gz', 'tar', 'linux')]
    for name, kind, flavour in packages:
        with tempfile.TemporaryDirectory() as td:
            skip = (lambda rel: rel.startswith('%s/app/python/' % updater.TOP)) if flavour == 'windows' else None
            try:
                files, skipped = updater.unpack(folder / name, td, kind, skip)
                build = updater.check_package(Path(td) / updater.TOP, flavour, version, files, skipped)
            except updater.UpdateError as e:
                raise Refused('%s did not pass the updater check: %s' % (name, e))
        print('checked %s: %s %s, %d files' % (name, build['flavour'], build['version'], len(files)))


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('tag', help='release tag, for example v1.69.1')
    p.add_argument('artifact', help='Portable packages artifact: the downloaded zip or its extracted folder')
    p.add_argument('--out', help='release folder to make (default: build_out/release)')
    p.add_argument('--source-archive', help='use this source archive instead of making one from the tag with git archive')
    p.add_argument('--force', action='store_true', help='replace the output folder if it is not empty')
    a = p.parse_args(argv)

    version = tag_version(a.tag)
    prefix = 'SaveWaveEditor-%s' % version
    names = [prefix + '-windows-x64.zip', prefix + '-macos.zip', prefix + '-linux-x64.tar.gz']
    artifact = Path(a.artifact).expanduser().resolve()
    with tempfile.TemporaryDirectory() as tmp:
        files = artifact_files(artifact, tmp)
        sums_path = files / SUMS
        if sums_path.is_file():
            try:
                v, listed = updater.parse_sums(sums_path.read_bytes())
            except updater.UpdateError as e:
                raise Refused('artifact SHA256SUMS.txt is not valid: %s' % e)
            if v != version:
                raise Refused('artifact SHA256SUMS.txt is for %s, not %s' % (v, version))
            for name in names:
                found = find_one(files, name)
                if name not in listed or listed[name] != digest(found):
                    raise Refused('%s does not match the artifact SHA256SUMS.txt' % name)
        picked = [(name, find_one(files, name)) for name in names]

        out = Path(a.out).expanduser().resolve() if a.out else ROOT / 'build_out' / 'release'
        if out == ROOT or out in ROOT.parents or out == Path(out.anchor) or out == Path.home():
            raise Refused('refusing to use %s as the release folder' % out)
        if out.exists():
            if not out.is_dir():
                raise Refused('%s exists and is not a folder' % out)
            if any(out.iterdir()) and not a.force:
                raise Refused('%s is not empty. Use --force to replace it.' % out)
            shutil.rmtree(out)
        out.mkdir(parents=True)

        for name, src in picked:
            shutil.copy2(src, out / name)
        make_source_archive(a.tag, version, out / (prefix + '-source.tar.gz'), a.source_archive)

    check_packages(out, version)
    listed_files = sorted(p.name for p in out.iterdir() if p.is_file() and p.name not in (SUMS, SIG))
    text = ''.join('%s  %s\n' % (digest(out / name), name) for name in listed_files)
    (out / SUMS).write_bytes(text.encode('ascii'))
    try:
        v, listed = updater.parse_sums((out / SUMS).read_bytes())
    except updater.UpdateError as e:
        raise Refused('SHA256SUMS.txt is not accepted by the updater: %s' % e)
    if v != version or sorted(listed) != listed_files or any(digest(out / n) != d for n, d in listed.items()):
        raise Refused('SHA256SUMS.txt does not match the release folder')
    print(text, end='')
    print('Release folder is ready: %s' % out)
    print('Next: python scripts/sign_release.py sign "%s"' % out)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError, zipfile.BadZipFile, tarfile.TarError, ValueError) as e:
        sys.exit('prepare_release.py: %s' % e)
