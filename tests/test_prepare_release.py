"""Focused tests for scripts/prepare_release.py: a good release folder, a bad tag, a missing package and a bad checksum."""
import hashlib
import importlib.util
import io
import subprocess
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('prepare_release_script', ROOT / 'scripts' / 'prepare_release.py')
prepare_release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare_release)

VERSION = '1.0.0'
TAG = 'v' + VERSION
PREFIX = 'SaveWaveEditor-' + VERSION
PACKAGES = [
    (PREFIX + '-windows-x64.zip', b'windows package'),
    (PREFIX + '-macos.zip', b'macos package'),
    (PREFIX + '-linux-x64.tar.gz', b'linux package'),
]
SOURCE = PREFIX + '-source.tar.gz'
SUMS = 'SHA256SUMS.txt'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        base = Path(self.td.name)

        # A tiny git repository with a release tag, so tag checking and git archive run for real.
        self.repo = base / 'repo'
        (self.repo / 'engine').mkdir(parents=True)
        (self.repo / 'engine' / 'app.py').write_bytes(b"VERSION = '1.0.0'\n")
        for args in (['init', '-q'], ['config', 'user.name', 'Test'], ['config', 'user.email', 'test@example.com'],
                     ['add', 'engine/app.py'], ['commit', '-q', '-m', 'init'], ['tag', '-a', TAG, '-m', TAG]):
            subprocess.run(['git'] + args, cwd=self.repo, check=True, capture_output=True)

        self.artifact = base / 'artifact'
        self.artifact.mkdir()
        for name, data in PACKAGES:
            (self.artifact / name).write_bytes(data)
        self.out = base / 'release'

        for patcher in (
            mock.patch.object(prepare_release, 'ROOT', self.repo),
            mock.patch.object(prepare_release.updater, 'unpack',
                              side_effect=lambda path, td, kind, skip=None: ({'file': '0' * 64}, {})),
            mock.patch.object(prepare_release.updater, 'check_package',
                              side_effect=lambda top, flavour, version, files, skipped:
                              {'flavour': flavour, 'version': version}),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def main(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = prepare_release.main([TAG, str(self.artifact), '--out', str(self.out)] + list(extra))
        return code, buf.getvalue()

    def test_good_release_folder(self):
        code, printed = self.main()
        self.assertEqual(code, 0)

        expected = sorted([name for name, _ in PACKAGES] + [SOURCE, SUMS])
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), expected)
        text = (self.out / SUMS).read_bytes()
        self.assertTrue(text.endswith(b'\n'))
        self.assertNotIn(b'\r', text)
        version, listed = prepare_release.updater.parse_sums(text)
        self.assertEqual(version, VERSION)
        self.assertEqual(sorted(listed), sorted([name for name, _ in PACKAGES] + [SOURCE]))
        for name, digest in listed.items():
            self.assertEqual(hashlib.sha256((self.out / name).read_bytes()).hexdigest(), digest, name)

        with tarfile.open(self.out / SOURCE, 'r:gz') as t:
            app = t.extractfile(PREFIX + '/engine/app.py').read().decode('utf-8')
        self.assertIn("VERSION = '1.0.0'", app)
        self.assertFalse((self.out / 'SHA256SUMS.txt.sig').exists())
        self.assertIn('sign_release.py sign', printed)

    def test_bad_tag(self):
        for bad in ('1.0.0', 'v9.9.9'):
            with self.subTest(tag=bad):
                with self.assertRaisesRegex(prepare_release.Refused, 'tag'):
                    with redirect_stdout(io.StringIO()):
                        prepare_release.main([bad, str(self.artifact), '--out', str(self.out)])
                self.assertFalse(self.out.exists())

    def test_missing_package(self):
        missing = PREFIX + '-linux-x64.tar.gz'
        (self.artifact / missing).unlink()
        with self.assertRaisesRegex(prepare_release.Refused, 'missing ' + missing.replace('.', r'\.')):
            self.main()
        self.assertFalse(self.out.exists())

    def test_bad_checksum(self):
        bad_name = PACKAGES[0][0]
        lines = []
        for name, data in PACKAGES:
            digest = ('0' * 64) if name == bad_name else sha256(data)
            lines.append('%s  %s\n' % (digest, name))
        (self.artifact / SUMS).write_bytes(''.join(lines).encode('ascii'))
        with self.assertRaisesRegex(prepare_release.Refused, 'does not match the artifact SHA256SUMS.txt'):
            self.main()
        self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()
