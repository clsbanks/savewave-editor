"""Focused tests for scripts/publish_release.py with a fake gh command: a good upload and notes update,
an unsigned folder, a wrong tag and a wrong remote asset size. No live release is touched."""
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import ed25519  # noqa: E402
import updater  # noqa: E402

SPEC = importlib.util.spec_from_file_location('publish_release_script', ROOT / 'scripts' / 'publish_release.py')
publish_release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(publish_release)

VERSION = '1.0.0'
TAG = 'v' + VERSION
PREFIX = 'SaveWaveEditor-' + VERSION
PAYLOAD = [PREFIX + '-windows-x64.zip', PREFIX + '-macos.zip', PREFIX + '-linux-x64.tar.gz', PREFIX + '-source.tar.gz']
SUMS, SIG = 'SHA256SUMS.txt', 'SHA256SUMS.txt.sig'
URL = 'https://github.com/clsbanks/savewave-editor/releases/tag/' + TAG


class FakeGh:
    """Stands in for the gh command. It keeps a small release state in memory and records every call."""

    def __init__(self, bad_size=False, mirror_fails=False):
        self.calls = []
        self.uploads = []
        self.edits = 0
        self.bad_size = bad_size
        self.mirror_fails = mirror_fails
        self.state = {'url': URL, 'isDraft': False, 'isPrerelease': False, 'assets': {}, 'body': 'old notes'}

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ('release', 'view'):
            fields = args[args.index('--json') + 1].split(',')
            data = {}
            for field in fields:
                if field == 'assets':
                    items = []
                    for name, asset in sorted(self.state['assets'].items()):
                        size = asset['size'] + (1 if self.bad_size and name.endswith('.zip') else 0)
                        items.append({'name': name, 'size': size, 'state': 'uploaded'})
                    data['assets'] = items
                else:
                    data[field] = self.state[field]
            return json.dumps(data)
        if args[:2] == ('release', 'upload'):
            files = []
            i = 3
            while i < len(args):
                if args[i] == '--repo':
                    i += 2
                elif args[i] == '--clobber':
                    i += 1
                else:
                    files.append(Path(args[i]))
                    i += 1
            for path in files:
                if not path.is_file():
                    raise AssertionError('gh upload got a missing file: %s' % path)
                self.state['assets'][path.name] = {'size': path.stat().st_size}
            self.uploads.append([path.name for path in files])
            return ''
        if args[:2] == ('release', 'edit'):
            notes = Path(args[args.index('--notes-file') + 1])
            self.state['body'] = notes.read_text(encoding='utf-8')
            self.edits += 1
            return ''
        if args[:2] == ('workflow', 'run'):
            if self.mirror_fails:
                raise publish_release.Refused('gh workflow failed: mirror workflow is disabled')
            return ''
        raise AssertionError('unexpected gh call: %r' % (args,))


class PublishReleaseTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.base = Path(self.td.name)

        # A test-only signing key, patched in as the pinned public key. The real private key is never read.
        self.seed = bytes(range(32))
        key_patch = mock.patch.object(updater, 'PUBLIC_KEY', ed25519.public_key(self.seed))
        key_patch.start()
        self.addCleanup(key_patch.stop)

        self.folder = self.base / 'release'
        self.make_folder(self.folder, signed=True)
        self.notes = self.base / 'release-notes.md'
        self.notes.write_text('# SaveWave Editor 1.0.0\n\nTest release notes.\n', encoding='utf-8')
        self.fake = FakeGh()
        gh_patch = mock.patch.object(publish_release, 'gh', self.fake)
        gh_patch.start()
        self.addCleanup(gh_patch.stop)

    def make_folder(self, folder, signed):
        folder.mkdir(parents=True)
        lines = []
        for name in PAYLOAD:
            data = ('test data for ' + name).encode()
            (folder / name).write_bytes(data)
            lines.append('%s  %s' % (hashlib.sha256(data).hexdigest(), name))
        sums = ('\n'.join(lines) + '\n').encode('ascii')
        (folder / SUMS).write_bytes(sums)
        if signed:
            (folder / SIG).write_bytes(ed25519.sign(self.seed, sums))

    def run_main(self, folder=None, tag=TAG):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = publish_release.main([tag, str(folder or self.folder), '--notes', str(self.notes)])
        return code, buf.getvalue()

    def test_good_upload_updates_notes(self):
        code, printed = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(len(self.fake.uploads), 2)
        self.assertEqual(sorted(self.fake.uploads[0]), sorted(PAYLOAD))
        self.assertEqual(self.fake.uploads[1], [SUMS, SIG])
        self.assertEqual(sorted(self.fake.state['assets']), sorted(PAYLOAD + [SUMS, SIG]))
        for name, asset in self.fake.state['assets'].items():
            self.assertEqual(asset['size'], (self.folder / name).stat().st_size, name)
        self.assertEqual(self.fake.state['body'], self.notes.read_text(encoding='utf-8'))
        self.assertEqual(self.fake.edits, 1)
        self.assertIn('Uploaded 6 files and updated the release notes for ' + TAG, printed)
        self.assertIn(URL, printed)
        self.assertEqual(
            self.fake.calls[-1],
            ('workflow', 'run', 'mirror-latest-release.yml', '--repo', 'clsbanks/savewave-mirror', '--ref', 'main'),
        )
        self.assertIn('Started the mirror copy for ' + TAG, printed)

    def test_mirror_start_failure_is_reported(self):
        self.fake.mirror_fails = True
        with self.assertRaisesRegex(publish_release.Refused, 'mirror copy could not start'):
            self.run_main()
        self.assertEqual(self.fake.state['body'], self.notes.read_text(encoding='utf-8'))
        self.assertEqual(self.fake.calls[-1][:2], ('workflow', 'run'))

    def test_unsigned_folder_is_refused(self):
        unsigned = self.base / 'unsigned'
        self.make_folder(unsigned, signed=False)
        with self.assertRaisesRegex(publish_release.Refused, 'not a prepared and signed release folder'):
            with redirect_stdout(io.StringIO()):
                publish_release.main([TAG, str(unsigned), '--notes', str(self.notes)])
        self.assertEqual(self.fake.calls, [])

    def test_wrong_tag_is_refused(self):
        with self.assertRaisesRegex(publish_release.Refused, 'does not match the signed release version'):
            with redirect_stdout(io.StringIO()):
                publish_release.main(['v1.0.1', str(self.folder), '--notes', str(self.notes)])
        self.assertEqual(self.fake.calls, [])

    def test_wrong_remote_size_is_refused(self):
        self.fake.bad_size = True
        with self.assertRaisesRegex(publish_release.Refused, 'bytes; the local file has'):
            with redirect_stdout(io.StringIO()):
                publish_release.main([TAG, str(self.folder), '--notes', str(self.notes)])
        self.assertEqual(len(self.fake.uploads), 2)
        self.assertEqual(self.fake.edits, 0)
        self.assertEqual(self.fake.state['body'], 'old notes')


if __name__ == '__main__':
    unittest.main()
