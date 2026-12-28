"""Static checks for the macOS release signing and notarization workflow.

These guard two gaps that would stop a macOS release build:
* the sign job must pass the temporary notary keychain to notarytool;
* sign_macos.sh must fail unless Apple returns an Accepted result.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github' / 'workflows' / 'macos-release.yml'
SIGN = ROOT / 'scripts' / 'sign_macos.sh'


class MacOSReleaseSigning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = WORKFLOW.read_text('utf-8')
        cls.sign = SIGN.read_text('utf-8')

    def test_workflow_exports_the_temporary_notary_keychain(self):
        self.assertRegex(self.workflow,
                         r'(?m)^[ \t]+KEYCHAIN="\$RUNNER_TEMP/savewave-signing\.keychain-db"[ \t]*$')
        self.assertRegex(self.workflow,
                         r'(?m)^[ \t]+xcrun notarytool store-credentials .*--keychain "\$KEYCHAIN"[ \t]*$')
        self.assertRegex(self.workflow,
                         r'(?m)^[ \t]+echo "MACOS_NOTARY_KEYCHAIN=\$KEYCHAIN" >> "\$GITHUB_ENV"[ \t]*$')
        self.assertRegex(self.workflow,
                         r'(?m)^[ \t]+bash scripts/sign_macos\.sh "\$APP" --identity "\$MACOS_SIGN_IDENTITY" '
                         r'--notarize --zip "\$ZIP"[ \t]*$')

    def test_sign_script_passes_the_keychain_to_notarytool(self):
        self.assertIn('NOTARY_ARGS=(--keychain-profile "$PROFILE")', self.sign)
        self.assertIn('NOTARY_ARGS+=(--keychain "$MACOS_NOTARY_KEYCHAIN")', self.sign)
        self.assertRegex(self.sign,
                         r'xcrun notarytool submit [^\n]*"\$\{NOTARY_ARGS\[@\]\}"[^\n]*--wait '
                         r'--output-format json')
        self.assertRegex(self.sign,
                         r'xcrun notarytool log "\$SUBMISSION_ID" "\$\{NOTARY_ARGS\[@\]\}"')

    def test_sign_script_rejects_a_non_accepted_result(self):
        self.assertIn('STATUS="$(plutil -extract status raw -o - "$NOTARY_OUT"', self.sign)
        guard = re.search(
            r'^  if \[ "\$STATUS" != Accepted \]; then\n(?P<body>.*?)^  fi$',
            self.sign,
            re.M | re.S,
        )
        self.assertIsNotNone(guard, 'sign_macos.sh must fail unless the status is Accepted')
        self.assertIn('exit 1', guard.group('body'))
        self.assertIn('xcrun notarytool log "$SUBMISSION_ID" "${NOTARY_ARGS[@]}"', guard.group('body'))
        staple = self.sign.index('xcrun stapler staple "$APP"')
        self.assertLess(guard.end(), staple, 'the Accepted check must run before stapling')


if __name__ == '__main__':
    unittest.main()
