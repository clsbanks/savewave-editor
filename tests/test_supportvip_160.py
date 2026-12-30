"""Fork support dialog and links.

SaveWave Editor is maintained by CLS Enterprises. It has no tips, VIP or custom-role promotion. The Support dialog,
Done card, Help answer, masthead and footer point to the fork issue tracker, releases and private security reporting.
The original Save Garage credit and its own support link stay clearly labeled as upstream.
"""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CSS = (ROOT / 'ui' / 'styles.css').read_text('utf-8')
HTML = (ROOT / 'ui' / 'index.html').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
NODE = shutil.which('node')

SUPPORT_URL = 'https://github.com/clsbanks/savewave-editor/issues/new/choose'
RELEASES_URL = 'https://github.com/clsbanks/savewave-editor/releases'
SOURCE_URL = 'https://github.com/clsbanks/savewave-editor'
SECURITY_URL = 'https://github.com/clsbanks/savewave-editor/security/advisories/new'
OUT = 'target="_blank" rel="noopener noreferrer"'
OLD_URLS = ('savegarage.dev/vip', 'savegarage.dev/custom-roles', 'savegarage.dev/support')


def cut(js, start, end):
    i = js.index(start)
    return js[i:js.index(end, i)]


CODE = cut(APP, '  const SUPPORT_URL = ', '  // the dialog is in the page only while it is open')
HARNESS = r"""
const S = {state: {version: '1.69.1'}};
const ic = (id, flip) => `<svg class="icon" aria-hidden="true"><use href="#i-${id}"/></svg>`;
const running = () => false;
%s
console.log(JSON.stringify({panel: supportBody('panel'), ask: supportBody('ask'), card: supportCard()}));
"""


def render():
    r = nodescript.run([NODE, '-e', HARNESS % CODE], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr or r.stdout)
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Rendered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = render()

    def test_all_support_views_use_the_fork_links(self):
        for name, html in self.out.items():
            with self.subTest(view=name):
                self.assertIn('Support SaveWave Editor', html)
                self.assertIn('CLS Enterprises', html)
                for url in (SUPPORT_URL, RELEASES_URL, SECURITY_URL):
                    self.assertIn(f'href="{url}"', html)
                self.assertIn(OUT, html)
                self.assertIn('Report a problem', html)
                self.assertIn('Downloads', html)
                self.assertIn('Report a security problem', html)

    def test_no_upstream_payment_or_community_links_in_the_views(self):
        for name, html in self.out.items():
            with self.subTest(view=name):
                for old in OLD_URLS + ('data-act="tip"', 'data-act="vip"', 'data-act="roles"', 'tip-pick', 'vip-pick',
                                       'roles-pick', '£', 'Leave a tip', 'Get VIP', 'custom role'):
                    self.assertNotIn(old, html)
                self.assertNotIn('—', html)

    def test_the_send_back_question_offers_fork_links_and_not_now(self):
        html = self.out['ask']
        self.assertIn('Your save is back on the PS5', html)
        self.assertIn('data-act="support-later" data-first>Not now</button>', html)
        self.assertNotIn('data-act="support-open"', html)


class Source(unittest.TestCase):
    def test_support_constants_and_nudge(self):
        self.assertIn(f"const SUPPORT_URL = '{SUPPORT_URL}';", APP)
        self.assertIn(f"const RELEASES_URL = '{RELEASES_URL}';", APP)
        self.assertIn(f"const SOURCE_URL = '{SOURCE_URL}';", APP)
        self.assertIn(f"const SECURITY_URL = '{SECURITY_URL}';", APP)
        self.assertIn('const SUPPORT_KEY = \'save-garage-support\';', APP)
        self.assertIn('const SUPPORT_WAIT = 3800;', APP)
        self.assertIn("const vipNudge = () => '';", APP)
        self.assertIn("const SUPPORT_LEAD = 'SaveWave Editor is free software maintained by CLS Enterprises.", APP)
        self.assertIn("const supportNudgeShow = () => { const v = S.state?.version, p = prefs(); return !!(v && p && "
                      "!firstRun() && !running() && p.nudged !== v && p.asked !== v); };", APP)

    def test_upstream_vip_tips_and_custom_roles_code_is_removed(self):
        for old in ('VIP_URL', 'ROLES_URL', 'vipSteps', 'vipChoice', 'rolesChoice', 'tipChoices', 'supportTip',
                    'data-act="tip"', 'data-act="vip"', 'data-act="roles"', 'data-act="tip-custom"',
                    "if (a === 'tip' || a === 'vip' || a === 'roles')"):
            self.assertNotIn(old, APP, old)
        self.assertNotIn('savegarage.dev/vip', APP)
        self.assertNotIn('savegarage.dev/custom-roles', APP)
        self.assertNotIn('supportSeen();', cut(APP, "if (a === 'support-nudge-dismiss')", 'if (a === \'art-preview\')'))

    def test_help_answer_gives_fork_help_and_downloads(self):
        help_tips = cut(APP, "      ['tips', 'How do I get help or download SaveWave Editor?',", ']]]];')
        for url in (RELEASES_URL, SUPPORT_URL, SECURITY_URL):
            self.assertIn(url, help_tips)
        self.assertIn('has no paid version, tips, VIP or custom roles', help_tips)
        self.assertIn('Do not send SaveWave Editor problems to NotHGM', help_tips)
        self.assertNotIn('savegarage.dev', help_tips)
        self.assertIn("data-act=\"support\"", help_tips)

    def test_masthead_and_footer_point_to_fork(self):
        side = cut(HTML, '<div class="nav-links">', '</div>')
        self.assertIn('id="help-pill"', side)
        self.assertIn('id="discord-pill"', side)                   # clearly the upstream community
        self.assertIn('Save Garage Discord', side)
        support = re.search(r'<button [^>]*id="support-pill"[^>]*>.*?</button>', side).group(0)
        self.assertIn('data-act="support"', support)
        self.assertIn('Get help with SaveWave Editor', support)
        self.assertIn('>Support</span>', support)
        download = re.search(r'<a [^>]*id="download-pill"[^>]*>.*?</a>', side).group(0)
        self.assertIn(f'href="{RELEASES_URL}"', download)
        self.assertIn(OUT, download)
        self.assertIn('>Download</span>', download)
        self.assertNotIn('vip-pill', HTML)
        self.assertNotIn('savegarage.dev/vip', HTML)
        self.assertIn(f'href="{RELEASES_URL}"', HTML)
        self.assertIn(f'href="{SOURCE_URL}"', HTML)
        self.assertIn('Support the original Save Garage at <a href="https://savegarage.dev/support"', HTML)

    def test_required_credit_and_modified_notice(self):
        credit = 'Based on Save Garage by NotHGM (<a href="https://github.com/NotHGM/save-garage"'
        self.assertIn(credit, HTML)
        self.assertIn('SaveWave Editor is a modified version of Save Garage and is not the official Save Garage. '
                      'NotHGM does not make, check or support SaveWave Editor.', HTML)
        self.assertIn(credit, APP)

    def test_styles_cover_fork_pills(self):
        self.assertIn('a.mast-pill { text-decoration: none; }', CSS)
        phone = CSS[CSS.index('#support-pill .mast-pill-label { position: absolute;'):]
        phone = phone[:phone.index('}\n/* Clickable')]
        self.assertIn('#download-pill { position: relative; z-index: 1; inset: auto; width: 2rem; padding: 0; justify-content: center; }', phone)
        self.assertIn('#download-pill .mast-pill-label { position: absolute; width: 1px; height: 1px;', phone)
        self.assertNotIn('#vip-pill', CSS)

    def test_language_files_stay_valid(self):
        self.assertEqual(len(LANGS), 16)
        for code, d in LANGS.items():
            self.assertNotIn('savegarage.dev/vip', json.dumps(d, ensure_ascii=False), code)
            self.assertNotIn('savegarage.dev/custom-roles', json.dumps(d, ensure_ascii=False), code)


if __name__ == '__main__':
    unittest.main()
