"""Runtime checks for the macOS release tag guard and notary failure path.

The tag checks run the exact shell/Python blocks from the workflow against a
temporary repository. The notary test runs scripts/sign_macos.sh with fake
macOS tools, so it can run on Linux CI and still catch shell logic errors.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github' / 'workflows' / 'macos-release.yml'
SIGN = ROOT / 'scripts' / 'sign_macos.sh'
VERSION = '1.69.1'
TAG = 'v' + VERSION


def workflow_blocks():
    text = WORKFLOW.read_text('utf-8')
    build = re.search(r"python3 - <<'PY'\n(?P<code>.*?)\n[ \t]+PY\n", text, re.S)
    sign = re.search(
        r"- name: Check the release tag and version before signing\n"
        r"[ \t]+env:\n.*?"
        r"[ \t]+run: \|\n(?P<code>.*?)\n\n[ \t]+- name:",
        text,
        re.S,
    )
    if not build or not sign:
        raise AssertionError('could not find the workflow tag guards')
    return textwrap.dedent(build.group('code')), textwrap.dedent(sign.group('code'))


def make_repo(base):
    repo = Path(base) / 'repo'
    (repo / 'engine').mkdir(parents=True)
    (repo / 'engine' / 'app.py').write_text("VERSION = '%s'\n" % VERSION, encoding='utf-8')
    return repo


class WorkflowTagGuard(unittest.TestCase):
    def test_build_tag_guard_accepts_the_matching_tag(self):
        code, _ = workflow_blocks()
        with tempfile.TemporaryDirectory() as td:
            repo = make_repo(td)
            output = Path(td) / 'github-output'
            output.write_text('', encoding='utf-8')
            result = subprocess.run(
                [sys.executable, '-c', code],
                cwd=repo,
                env=dict(os.environ, TAG=TAG, GITHUB_OUTPUT=str(output)),
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Building SaveWave Editor %s from tag %s' % (VERSION, TAG), result.stdout)
            self.assertIn('version=%s' % VERSION, output.read_text('utf-8'))

    def test_build_tag_guard_rejects_wrong_and_malformed_tags(self):
        code, _ = workflow_blocks()
        with tempfile.TemporaryDirectory() as td:
            repo = make_repo(td)
            for tag, reason in (
                ('v1.69.2', 'does not match engine/app.py VERSION'),
                ('1.69.1', 'must look like v1.2.3'),
            ):
                with self.subTest(tag=tag):
                    output = Path(td) / 'github-output'
                    output.write_text('', encoding='utf-8')
                    result = subprocess.run(
                        [sys.executable, '-c', code],
                        cwd=repo,
                        env=dict(os.environ, TAG=tag, GITHUB_OUTPUT=str(output)),
                        text=True,
                        capture_output=True,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(reason, result.stderr)
                    self.assertEqual(output.read_text('utf-8'), '')

    def test_sign_tag_guard_accepts_match_and_refuses_mismatches(self):
        _, code = workflow_blocks()
        bash = shutil.which('bash')
        self.assertIsNotNone(bash, 'the sign tag guard needs bash')
        with tempfile.TemporaryDirectory() as td:
            repo = make_repo(td)
            for tag, built, ok, text, extra in (
                (TAG, VERSION, True, 'Signing SaveWave Editor %s from tag %s' % (VERSION, TAG), ''),
                ('v1.69.2', VERSION, False, 'does not match engine/app.py VERSION', 'refusing to sign'),
                (TAG, '1.69.2', False, 'Built version 1.69.2 does not match engine/app.py VERSION', 'refusing to sign'),
                ('1.69.1', VERSION, False, 'must look like v1.2.3', ''),
            ):
                with self.subTest(tag=tag, built=built):
                    result = subprocess.run(
                        [bash, '-c', code],
                        cwd=repo,
                        env=dict(os.environ, TAG=tag, BUILT_VERSION=built),
                        text=True,
                        capture_output=True,
                    )
                    if ok:
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn(text, result.stdout)
                    else:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn(text, result.stderr)
                        if extra:
                            self.assertIn(extra, result.stderr)


class SignMacOSRuntime(unittest.TestCase):
    def test_notary_rejection_fails_and_skips_stapler(self):
        bash = shutil.which('bash')
        self.assertIsNotNone(bash, 'the signing runtime test needs bash')
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / 'work'
            bin_dir = Path(td) / 'bin'
            app = work / 'SaveWaveEditor.app'
            app.mkdir(parents=True)
            bin_dir.mkdir()
            (work / 'test.keychain-db').write_text('', encoding='utf-8')

            tools = {
                'uname': '#!/bin/bash\nif [ "${1:-}" = "-s" ]; then echo Darwin; else echo arm64; fi\n',
                'codesign': '#!/bin/bash\nexit 0\n',
                'spctl': '#!/bin/bash\nexit 0\n',
                'ditto': '#!/bin/bash\nfor last in "$@"; do :; done\nmkdir -p "$(dirname "$last")"\n: > "$last"\n',
                'plutil': (
                    '#!/bin/bash\nfor last in "$@"; do :; done\n'
                    'case "$2" in\n'
                    '  status) sed -n \'s/.*"status":"\\([^"]*\\)".*/\\1/p\' "$last" ;;\n'
                    '  id) sed -n \'s/.*"id":"\\([^"]*\\)".*/\\1/p\' "$last" ;;\n'
                    'esac\n'
                ),
                'xcrun': (
                    '#!/bin/bash\nprintf \'%s\\n\' "$*" >> "$XCALL_LOG"\n'
                    'case "${1:-} ${2:-}" in\n'
                    '  "notarytool submit")\n'
                    '    printf \'{"message":"Processing complete","id":"11111111-2222-3333-4444-555555555555","status":"Invalid"}\\n\'\n'
                    '    ;;\n'
                    '  "notarytool log")\n'
                    '    echo \'{"status":"Invalid","issues":[]}\'\n'
                    '    ;;\n'
                    'esac\n'
                ),
            }
            for name, body in tools.items():
                path = bin_dir / name
                path.write_text(body, encoding='utf-8')
                path.chmod(0o755)

            calls = work / 'xcalls.log'
            calls.write_text('', encoding='utf-8')
            env = dict(os.environ)
            env['PATH'] = str(bin_dir) + os.pathsep + env.get('PATH', '')
            env.update({
                'XCALL_LOG': str(calls),
                'MACOS_NOTARY_KEYCHAIN_PROFILE': 'savewave-ci',
                'MACOS_NOTARY_KEYCHAIN': 'test.keychain-db',
            })
            result = subprocess.run(
                [bash, str(SIGN), 'SaveWaveEditor.app', '--identity',
                 'Developer ID Application: Test (TEAMID)', '--notarize', '--zip', 'signed.zip'],
                cwd=work,
                env=env,
                text=True,
                capture_output=True,
            )
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn('notarization was not accepted (status: Invalid)', output)
            logged = calls.read_text('utf-8').splitlines()
            self.assertTrue(any(line.startswith('notarytool submit ') and
                                '--keychain-profile savewave-ci --keychain test.keychain-db' in line
                                for line in logged), logged)
            self.assertTrue(any(line.startswith(
                'notarytool log 11111111-2222-3333-4444-555555555555 '
                '--keychain-profile savewave-ci --keychain test.keychain-db') for line in logged), logged)
            self.assertFalse(any(line.startswith('stapler ') for line in logged), logged)
            self.assertFalse((work / 'signed.zip').exists())


if __name__ == '__main__':
    unittest.main()
