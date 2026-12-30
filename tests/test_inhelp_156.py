"""Fork help and error links: error cards and steps point to the fork issue tracker.

SaveWave Editor is a fork of Save Garage. It does not use the upstream savegarage.dev guide. These tests check that
every guide link and step help link points to the fork issue tracker, that the labels say GitHub, and that the old
upstream guide labels are no longer used in the page.
"""
import json
import pathlib
import re
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
UI = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
I18N = ROOT / 'ui' / 'i18n'
LANGS = ['de', 'nl', 'fr', 'es', 'pt-BR', 'it', 'pl', 'ru', 'ar', 'ja', 'ko', 'zh-CN', 'zh-TW', 'tr']
FORK_ISSUES = 'https://github.com/clsbanks/savewave-editor/issues/new/choose'

EXPECTED_ERR = {
    'pair_failed': FORK_ISSUES,
    'ps5_auth_timeout': FORK_ISSUES,
    'power_closed': FORK_ISSUES,
    'upload_stalled': FORK_ISSUES,
    'upload_failed': FORK_ISSUES,
    'decrypt_failed': FORK_ISSUES,
    'key_rate_limited': FORK_ISSUES,
    'garlic_unreachable': FORK_ISSUES,
    'save_item_limit': FORK_ISSUES,
    'xbox_cloud_locked': FORK_ISSUES,
    'xbox_cloud_changed': FORK_ISSUES,
    'xbox_not_jsav': FORK_ISSUES,
    'permission': FORK_ISSUES,
}
EXPECTED_STEPS = {t: FORK_ISSUES for t in ('signin', 'pair', 'download', 'edit', 'send')}

NODE = r"""
const GUIDE_SITE = 'https://github.com/clsbanks/savewave-editor/issues/new/choose';
%s
%s
const guideUrl = topic => GUIDE[topic] ? GUIDE_SITE : '';
const err = {};
for (const code of Object.keys(GUIDE_ERR)) err[code] = guideUrl(GUIDE_ERR[code]);
const steps = {};
for (const t of ['signin','pair','download','edit','send']) steps[t] = guideUrl(t);
console.log(JSON.stringify({err, steps}));
"""


def literal(name):
    """The `const NAME = { ... };` object literal text from app.js (single level, no nested braces)."""
    m = re.search(r'const %s = (\{[^{}]*\});' % re.escape(name), UI, re.S)
    assert m, name
    return 'const %s = %s;' % (name, m.group(1))


class GuideLinks(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node is not on this computer')
    def test_error_cards_resolve_to_the_fork_issue_tracker(self):
        self.assertIn(f"const GUIDE_SITE = '{FORK_ISSUES}';", UI)
        guide = UI[UI.index('  const GUIDE = {'):UI.index('  const GUIDE_ERR = {')]
        self.assertNotIn('savegarage.dev', guide)
        out = json.loads(nodescript.run(['node', '-e', NODE % (literal('GUIDE'), literal('GUIDE_ERR'))],
                                        capture_output=True, text=True, check=True).stdout)
        for code, url in EXPECTED_ERR.items():
            self.assertEqual(out['err'].get(code), url, code)
        for topic, url in EXPECTED_STEPS.items():
            self.assertEqual(out['steps'].get(topic), url, topic)
        for code, url in out['err'].items():
            self.assertEqual(url, FORK_ISSUES, code)
        for topic, url in out['steps'].items():
            self.assertEqual(url, FORK_ISSUES, topic)

    def test_card_renders_the_fork_help_link(self):
        self.assertIn('p.guide ||= GUIDE_ERR[raw] || GUIDE_ERR[code]', UI)
        self.assertIn("p.guide && !opts.noHelp ? guideLink(p.guide) : ''", UI)
        self.assertIn("const guideLink = (topic, text = 'Get help on GitHub')", UI)
        self.assertIn('href="${u}" target="_blank" rel="noopener noreferrer"', UI)
        self.assertIn("guideLink(topic, 'Get help on GitHub')", UI)

    def test_key_steps_carry_the_affordance(self):
        for topic in EXPECTED_STEPS:
            self.assertIn("stepGuide('%s')" % topic, UI, topic)
        self.assertNotIn('See this step on savegarage.dev', UI)
        self.assertNotIn('Read more on savegarage.dev', UI)

    def test_firewall_and_garlicsaves_cards_link_out(self):
        self.assertEqual(UI.count("guide: 'firewall'"), 2)
        self.assertRegex(UI, r"guideLink\(k\.why === 'unreachable' \? 'signin' : 'garlicsaves'\)")

    def test_no_upstream_guide_url_in_the_page(self):
        self.assertNotIn("GUIDE_SITE = 'https://savegarage.dev", UI)
        self.assertNotIn('savegarage.dev/guide', UI)
        self.assertNotIn('savegarage.dev/faq', UI)
        self.assertNotIn('savegarage.dev/guides', UI)

    def test_language_files_stay_valid_and_keep_no_upstream_guide_link(self):
        self.assertEqual(len(sorted(I18N.glob('*.json'))), 16)
        for code in LANGS:
            d = json.loads((I18N / (code + '.json')).read_text(encoding='utf-8'))
            self.assertNotIn('https://savegarage.dev/guide', json.dumps(d, ensure_ascii=False), code)
            # New English strings fall back to English through i18n.js; a translation is optional.
            for s in ('Get help on GitHub',):
                if s in d:
                    self.assertTrue(d[s].strip(), (code, s))
                    self.assertNotIn('—', d[s], (code, s))


if __name__ == '__main__':
    unittest.main()
