"""Fork guardrails: credit, unchanged upstream licence files and no upstream payment links.

These checks keep the fork's licence and notice obligations in place:
* the exact credit line stays in the README, the page footer and the Credits view;
* LICENSE and NOTICE stay byte-for-byte the upstream files;
* Save Garage's paid and payment pages are not linked from this fork. The
  original Save Garage support page stays only in the attribution notice
  requested by NOTICE.
"""
import hashlib
import re
import sys
import unittest
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CREDIT = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)'
MODIFIED = ('SaveWave Editor is a modified version of Save Garage and is not the official Save Garage. '
            'NotHGM does not make, check or support SaveWave Editor.')
LICENSE_SHA256 = '3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986'
NOTICE_SHA256 = '965b642d708927164ae08556e55541d5c2a73bf3eee6ceb2aee9606cd85e3056'

CREDIT_HTML = re.compile(
    r'Based on Save Garage by NotHGM \(<a href="https://github\.com/NotHGM/save-garage"'
    r'[^>]*>https://github\.com/NotHGM/save-garage</a>\)'
)
SUPPORT_LINK = re.compile(r'(?i)savegarage\.dev/support')
PAYMENT_LINK = re.compile(
    r'(?i)(?:paypal\.(?:com|me)|patreon\.com|ko-fi\.com|kofi\.com|buymeacoffee\.com|'
    r'liberapay\.com|stripe\.com|venmo\.com|cash\.app|wise\.com|gofundme\.com|'
    r'onlyfans\.com|github\.com/sponsors|'
    r'savegarage\.dev/(?:vip|custom-roles|donate|donation|donations|tip|tips|pay|payments?|premium|store))'
)

SCAN_DOCS = ('README.md', 'CREDITS.md', 'SOURCE.txt', 'CHANGES.md', 'CODE_SIGNING.md', 'SECURITY.md',
             'CITATION.cff', 'LICENSE', 'NOTICE')
SCAN_DIRS = ('.github', 'engine', 'ui', 'desktop', 'scripts')
SKIP_DIRS = {'.git', '__pycache__', 'node_modules', 'vendor', 'build_out', 'dist', '.venv'}
BINARY_SUFFIXES = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.woff', '.woff2', '.ttf', '.zip',
                   '.gz', '.pdf', '.cer', '.pyc', '.exe', '.dll'}


@lru_cache(maxsize=None)
def read_text(path):
    data = path.read_bytes()
    if b'\x00' in data[:4096]:
        return None
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return None


def scanned_files():
    paths = [ROOT / name for name in SCAN_DOCS if (ROOT / name).is_file()]
    for folder in SCAN_DIRS:
        base = ROOT / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*')):
            rel = path.relative_to(ROOT)
            if not path.is_file() or any(part in SKIP_DIRS for part in rel.parts):
                continue
            if path.suffix.lower() in BINARY_SUFFIXES:
                continue
            paths.append(path)
    return paths


class CreditAndLicence(unittest.TestCase):
    def test_readme_keeps_the_exact_credit_line_and_modified_notice(self):
        readme = (ROOT / 'README.md').read_text('utf-8')
        self.assertIn(CREDIT, readme)
        self.assertIn(MODIFIED, readme)

    def test_credits_doc_keeps_the_attribution(self):
        credits = (ROOT / 'CREDITS.md').read_text('utf-8')
        self.assertIn('Based on Save Garage by', credits)
        self.assertIn('https://github.com/NotHGM/save-garage', credits)
        self.assertIn(MODIFIED, credits)

    def test_page_footer_keeps_the_credit_line_and_modified_notice(self):
        html = (ROOT / 'ui' / 'index.html').read_text('utf-8')
        self.assertRegex(html, CREDIT_HTML)
        self.assertIn(MODIFIED, html)

    def test_credits_view_keeps_the_credit_line_and_modified_notice(self):
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertRegex(app, CREDIT_HTML)
        self.assertIn('is a modified version of Save Garage and is not the official Save Garage. '
                      'NotHGM does not make, check or support SaveWave Editor.', app)

    def test_license_and_notice_are_unchanged(self):
        self.assertEqual(hashlib.sha256((ROOT / 'LICENSE').read_bytes()).hexdigest(), LICENSE_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / 'NOTICE').read_bytes()).hexdigest(), NOTICE_SHA256)


class NoUpstreamPaymentLinks(unittest.TestCase):
    def test_no_payment_or_upstream_paid_links(self):
        problems = []
        for path in scanned_files():
            text = read_text(path)
            if text is None:
                continue
            rel = path.relative_to(ROOT).as_posix()
            for number, line in enumerate(text.splitlines(), 1):
                if PAYMENT_LINK.search(line):
                    problems.append('%s:%d: %s' % (rel, number, line.strip()[:220]))
        self.assertEqual(problems, [])

    def test_original_support_link_stays_only_in_the_attribution(self):
        problems = []
        for path in scanned_files():
            text = read_text(path)
            if text is None:
                continue
            rel = path.relative_to(ROOT).as_posix()
            for number, line in enumerate(text.splitlines(), 1):
                if not SUPPORT_LINK.search(line):
                    continue
                low = line.lower()
                if rel == 'NOTICE':
                    continue
                if rel == 'README.md' and 'original' in low and (
                        'not from nothgm' in low or 'not cls enterprises' in low):
                    continue
                if rel == 'ui/index.html' and 'Support the original Save Garage at' in line:
                    continue
                if rel == 'ui/app.js' and 'The original Save Garage support page is at' in line and \
                        'not SaveWave Editor' in line:
                    continue
                problems.append('%s:%d: %s' % (rel, number, line.strip()[:220]))
        self.assertEqual(problems, [])

    def test_upstream_payment_actions_are_not_in_the_ui(self):
        ui_files = [ROOT / 'ui' / 'index.html', ROOT / 'ui' / 'app.js']
        old = ('data-act="vip"', 'data-act="tip"', 'data-act="roles"', 'VIP_URL', 'ROLES_URL',
               'Leave a tip', 'Get VIP')
        problems = []
        for path in ui_files:
            text = path.read_text('utf-8')
            for token in old:
                if token in text:
                    problems.append('%s: %s' % (path.relative_to(ROOT).as_posix(), token))
        self.assertEqual(problems, [])


class UpstreamPathsStayDisabled(unittest.TestCase):
    def test_upstream_services_stay_disabled_and_out_of_the_page_policy(self):
        sys.path.insert(0, str(ROOT / 'engine'))
        import app, assetgrant, models3d, relayworker, saveline

        app_src = (ROOT / 'engine' / 'app.py').read_text('utf-8')
        self.assertRegex(app_src, r'(?m)^WEBEDIT = False\b')          # hosted web editor stays off
        self.assertFalse(app.WEBEDIT)

        saved = dict(app.CFG)
        try:
            app.CFG[app.BACKUP_SETTING] = True
            app.CFG[app.LINE_SETTING] = True
            app.CFG[app.POOL_SETTING] = {'keys': True, 'crypt': True}
            with patch.object(relayworker, 'load_token', return_value='ab' * 32):
                self.assertIsNone(app._backup_service())
                self.assertIsNone(app._relay_keys())
            self.assertFalse(app.backup_on())
            self.assertEqual(app.backup_state(), {'available': False, 'on': False})

            self.assertFalse(app.line_on())
            self.assertIsNone(app._line_signer())
            self.assertIsNone(app._line_install_signer())
            self.assertFalse(app.LINE.usable())
            self.assertEqual(app.line_state(),
                             {'on': False, 'available': False, 'forced': False, 'needsQueueWait': False})

            self.assertFalse(app.pool_keys_allowed())
            self.assertFalse(app.pool_crypt_allowed())
            self.assertIsNone(app.POOL_KEYS)
            self.assertIsNone(app.POOL_CRYPT)
            self.assertEqual(app.pool_state(), {'available': False, 'keys': False, 'crypt': False})
        finally:
            app.CFG.clear()
            app.CFG.update(saved)

        self.assertIsNone(relayworker.load_token())
        self.assertEqual(relayworker.RELAY_URL, '')
        self.assertEqual(relayworker.POOL_BASE, '')
        self.assertEqual(relayworker.POOL_KEYS_URL, '')
        self.assertEqual(relayworker.POOL_CRYPT_URL, '')
        self.assertEqual(saveline.URL, '')
        self.assertEqual(assetgrant.URL, '')
        self.assertTrue(assetgrant.off())

        self.assertEqual(models3d.DEFAULT_ASSETS, '')
        self.assertTrue(models3d.is_upstream('https://savegarage.dev/assets3d/'))
        self.assertEqual(models3d.settings({})['assetsBase'], '')
        self.assertEqual(models3d.settings({'models3d': {'assetsBase': 'https://savegarage.dev/assets3d/'}})['assetsBase'], '')
        self.assertEqual(models3d.index({})['assets'], {'base': '', 'default': ''})
        self.assertFalse(models3d.needs_grant({}))

        html = (ROOT / 'ui' / 'index.html').read_bytes()
        self.assertIn("'Content-Security-Policy': models3d.page_csp(data, CFG)", app_src)
        for csp in (models3d.page_csp(html, {}),
                    models3d.page_csp(html, {'models3d': {'assetsBase': 'https://savegarage.dev/assets3d/'}})):
            self.assertIn("connect-src 'self' blob:", csp)
            self.assertNotIn('savegarage.dev', csp)
            self.assertNotIn('discord.com', csp)


if __name__ == '__main__':
    unittest.main()
