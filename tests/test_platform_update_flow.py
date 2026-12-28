"""Platform update flow: a signed release (Ed25519 SHA256SUMS.txt) downloads, verifies, unpacks and installs over a
portable Windows or macOS install with the real updater.stage() and bootstrap.AppPlan swap path. No network is used."""
import hashlib
import json
import os
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))

import bootstrap
import ed25519
import updater

OLD, NEW = '1.0.0', '1.0.1'
SEED = bytes(range(32))
PUBLIC = ed25519.public_key(SEED)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Fetch:
    """Serves the files of one release from memory, like GitHub's release download URLs."""

    def __init__(self, files):
        self.files = files

    def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):
        name = url.rsplit('/', 1)[-1]
        if name not in self.files:
            raise AssertionError('unexpected URL: %s' % url)
        data = self.files[name]
        if sink is not None:
            sink(data)
            return b''
        return data


class PlatformUpdateFlow(unittest.TestCase):
    def setUp(self):
        if updater.PLATFORM not in ('windows', 'macos'):
            self.skipTest('test covers the Windows and macOS portable packages')
        self.flavour = updater.PLATFORM
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.data_dir = self.base / 'data'
        self.env = mock.patch.dict(os.environ, {'SAVEGARAGE_DATA': str(self.data_dir)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def make_install(self, version):
        inst = self.base / 'SaveWaveEditor'
        app = inst / 'app'
        engine = app / 'engine'
        engine.mkdir(parents=True)
        launcher_name = updater.LAUNCHERS[self.flavour]
        launcher = inst / launcher_name
        launcher.write_text('@echo off\n' if self.flavour == 'windows' else '#!/bin/bash\n', 'utf-8')
        launcher.chmod(0o755)
        (inst / 'README.txt').write_text('SaveWave Editor\n', 'utf-8')
        (app / 'engine' / 'main.py').write_text('# launcher\n', 'utf-8')
        (app / 'engine' / 'app.py').write_text("VERSION = '%s'\n" % version, 'utf-8')
        (app / 'engine' / 'feature.py').write_text("from_version = '%s'\n" % version, 'utf-8')
        requirements = b'cryptography\n'
        (app / 'requirements.txt').write_bytes(requirements)
        if self.flavour == 'windows':
            python_dir = app / 'python'
            python_dir.mkdir()
            python_bytes = b'MZ SaveWave test Python runtime\n'
            (python_dir / 'python.exe').write_bytes(python_bytes)
            runtime = updater.runtime_id({'python.exe': sha256(python_bytes)})
        else:
            runtime = sha256(requirements)
        build = {
            'flavour': self.flavour, 'version': version, 'runtime': runtime,
            'files': ['engine', 'requirements.txt'],
            'top': [launcher_name, 'README.txt'],
        }
        (app / 'build.json').write_text(json.dumps(build), 'utf-8')
        return inst, app

    def make_release_zip(self, version):
        pkg = self.base / 'release-src' / 'SaveWaveEditor'
        app = pkg / 'app'
        engine = app / 'engine'
        engine.mkdir(parents=True)
        launcher_name = updater.LAUNCHERS[self.flavour]
        launcher = pkg / launcher_name
        launcher.write_text('@echo off\n' if self.flavour == 'windows' else '#!/bin/bash\n', 'utf-8')
        launcher.chmod(0o755)
        (pkg / 'README.txt').write_text('SaveWave Editor\n', 'utf-8')
        (app / 'engine' / 'main.py').write_text('# launcher\n', 'utf-8')
        (app / 'engine' / 'app.py').write_text("VERSION = '%s'\n" % version, 'utf-8')
        (app / 'engine' / 'feature.py').write_text("from_version = '%s'\n" % version, 'utf-8')
        (app / 'engine' / 'new_in_update.txt').write_text('new file\n', 'utf-8')
        requirements = b'cryptography\n'
        (app / 'requirements.txt').write_bytes(requirements)
        if self.flavour == 'windows':
            python_dir = app / 'python'
            python_dir.mkdir()
            python_bytes = b'MZ SaveWave test Python runtime\n'
            (python_dir / 'python.exe').write_bytes(python_bytes)
            runtime = updater.runtime_id({'python.exe': sha256(python_bytes)})
        else:
            runtime = sha256(requirements)
        build = {
            'flavour': self.flavour, 'version': version, 'runtime': runtime,
            'files': ['engine', 'requirements.txt'],
            'top': [launcher_name, 'README.txt'],
        }
        (app / 'build.json').write_text(json.dumps(build), 'utf-8')

        name = updater.ASSETS[self.flavour].format(v=version)
        archive = self.base / name
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for path in sorted(pkg.rglob('*')):
                if path.is_file():
                    rel = path.relative_to(pkg.parent).as_posix()
                    info = zipfile.ZipInfo.from_file(path, rel)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, path.read_bytes())
        return archive, name, runtime

    def test_signed_update_stages_and_installs(self):
        inst, app = self.make_install(OLD)
        exe = app / 'python' / 'python.exe'
        layout = updater.detect(app, OLD, desktop=True, platform=self.flavour, executable=exe, frozen=False)
        self.assertEqual((layout.mode, layout.why, layout.flavour), ('install', None, self.flavour), repr(layout))

        archive, name, _ = self.make_release_zip(NEW)
        archive_bytes = archive.read_bytes()
        sums = ('%s *%s\n' % (sha256(archive_bytes), name)).encode('ascii')
        sig = ed25519.sign(SEED, sums)
        rel = {'version': NEW, 'assets': {name: len(archive_bytes), updater.SUMS: len(sums), updater.SIG: len(sig)}}
        fetch = Fetch({name: archive_bytes, updater.SUMS: sums, updater.SIG: sig})

        update_dir = self.data_dir / 'update'
        result = updater.stage(fetch, updater.Source(), layout, rel, update_dir, key=PUBLIC)
        self.assertEqual(result, 'ready')
        st = updater.staged_info(update_dir, layout)
        self.assertIsNotNone(st)
        self.assertEqual(st['version'], NEW)
        self.assertEqual(st['asset'], name)
        self.assertEqual(st['sha256'], sha256(archive_bytes))

        # The same check refuses a release whose signed checksum list does not match the download.
        bad_sums = ('%s *%s\n' % ('0' * 64, name)).encode('ascii')
        bad_fetch = Fetch({name: archive_bytes, updater.SUMS: bad_sums, updater.SIG: ed25519.sign(SEED, bad_sums)})
        with self.assertRaises(updater.UpdateError) as caught:
            updater.stage(bad_fetch, updater.Source(), layout, rel, self.data_dir / 'bad-update', key=PUBLIC)
        self.assertEqual(caught.exception.code, 'bad_checksum')

        # Install the staged update with the same AppPlan swap, commit and recovery path bootstrap.py uses.
        staged = dict(st, _dir=update_dir / 'staged')
        plan = bootstrap.plan_for(layout, st=staged)
        plan.prepare(staged)
        plan.swap()
        plan.commit()

        self.assertEqual(updater.app_version(app), NEW)
        self.assertEqual((app / 'engine' / 'feature.py').read_text('utf-8'), "from_version = '%s'\n" % NEW)
        self.assertTrue((app / 'engine' / 'new_in_update.txt').is_file())
        old = bootstrap.AppPlan(inst, [], []).where()
        self.assertEqual(updater.app_version(Path(old) / 'app'), OLD)
        updated = updater.detect(app, NEW, desktop=True, platform=self.flavour, executable=exe, frozen=False)
        self.assertEqual((updated.mode, updated.why, updated.version), ('install', None, NEW))


if __name__ == '__main__':
    unittest.main(verbosity=2)
