"""Fork support: custom roles, VIP and tips are not part of SaveWave Editor.

SaveWave Editor is free software maintained by CLS Enterprises. Its Help and Support views point to the fork issue
tracker, releases and private security reporting, and do not sell or link to Save Garage Discord custom roles, VIP or
tips.
"""
import json
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
HTML = (ROOT / 'ui' / 'index.html').read_text('utf-8')
CSS = (ROOT / 'ui' / 'styles.css').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
NODE = shutil.which('node')
SUPPORT_URL = 'https://github.com/clsbanks/savewave-editor/issues/new/choose'
RELEASES_URL = 'https://github.com/clsbanks/savewave-editor/releases'
SECURITY_URL = 'https://github.com/clsbanks/savewave-editor/security/advisories/new'

CODE = APP[APP.index('  const SUPPORT_URL = '):APP.index('  // the dialog is in the page only while it is open')]
HARNESS = r"""
const S = {state: {version: '1.69.1'}};
const ic = (id, flip) => `<svg class="icon" aria-hidden="true"><use href="#i-${id}"/></svg>`;
const running = () => false;
%s
console.log(JSON.stringify({panel: supportBody('panel'), ask: supportBody('ask'), card: supportCard()}));
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Rendered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([NODE, '-e', HARNESS % CODE], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr or r.stdout)
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_support_views_have_no_custom_role_block(self):
        for name, html in self.out.items():
            with self.subTest(view=name):
                self.assertNotIn('custom role', html.lower())
                self.assertNotIn('roles-pick', html)
                self.assertNotIn('data-act="roles"', html)
                self.assertNotIn('savegarage.dev/custom-roles', html)
                for url in (SUPPORT_URL, RELEASES_URL, SECURITY_URL):
                    self.assertIn(url, html)


class Source(unittest.TestCase):
    def test_custom_role_code_is_removed(self):
        for old in ('ROLES_URL', 'rolesChoice', 'get a custom role', 'custom-roles', 'data-act="roles"'):
            self.assertNotIn(old, APP, old)
        self.assertNotIn('custom role', HTML.lower())
        self.assertNotIn('savegarage.dev/custom-roles', HTML)
        self.assertNotIn('roles-pick', APP)

    def test_help_says_there_are_no_paid_options(self):
        start = APP.index("      ['tips', 'How do I get help or download SaveWave Editor?',")
        help_tips = APP[start:APP.index(']]]];', start)]
        self.assertIn('has no paid version, tips, VIP or custom roles', help_tips)
        self.assertIn(SUPPORT_URL, help_tips)
        self.assertIn(RELEASES_URL, help_tips)
        self.assertIn(SECURITY_URL, help_tips)
        self.assertNotIn('custom-roles', help_tips)

    def test_support_link_is_the_fork_issue_tracker(self):
        self.assertIn(f"const SUPPORT_URL = '{SUPPORT_URL}';", APP)
        self.assertEqual(APP.count('savegarage.dev/custom-roles'), 0)
        self.assertEqual(HTML.count('savegarage.dev/custom-roles'), 0)

    def test_old_upstream_translations_are_not_used_for_custom_roles(self):
        self.assertEqual(len(LANGS), 15)
        for code, d in LANGS.items():
            self.assertNotIn('https://savegarage.dev/custom-roles', json.dumps(d, ensure_ascii=False), code)


if __name__ == '__main__':
    unittest.main()
