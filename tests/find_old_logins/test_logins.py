from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
FILES = (
    'AppData/Roaming/GitHub CLI/hosts.yml' if os.name == 'nt' else '.config/gh/hosts.yml',
    '.git-credentials', '.config/git/credentials', '.npmrc', '.pypirc', '.docker/config.json',
    '.ssh/id_rsa', '.ssh/id_dsa', '.ssh/id_ecdsa', '.ssh/id_ecdsa_sk',
    '.ssh/id_ed25519', '.ssh/id_ed25519_sk', '.netrc',
)
DRIVER = """
import os, runpy, sys
from pathlib import Path
home = Path.home()
def audit(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes)):
        if Path(os.fsdecode(args[0])).absolute().is_relative_to(home):
            sys.exit(81)
    if event.startswith(('socket.', 'subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn',
                         'os.system', 'os.startfile', 'webbrowser.')):
        sys.exit(82)
sys.addaudithook(audit)
stat = os.stat
def guarded_stat(path, *args, **kwargs):
    if isinstance(path, (str, os.PathLike)) and Path(path) == home / '.npmrc' and (home / 'deny').exists():
        raise PermissionError('synthetic-account')
    return stat(path, *args, **kwargs)
os.stat = guarded_stat
runpy.run_module('stay_safe', run_name='__main__')
"""


class Logins(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / 'synthetic-account'
        self.home.mkdir()

    def invoke(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, '-B', '-c', DRIVER, 'logins', *args], cwd=self.home,
            env={'HOME': str(self.home), 'USERPROFILE': str(self.home), 'PYTHONPATH': str(ROOT),
                 'PATH': os.defpath}, capture_output=True, text=True, timeout=15,
        )
        for value in ('synthetic-token', 'synthetic-account'):
            self.assertNotIn(value, result.stdout + result.stderr)
        self.assertEqual(result.returncode, status, result.stderr)
        if status:
            self.assertEqual(result.stdout, '')
            return result.stderr
        self.assertEqual(result.stderr, '')
        return result.stdout

    def test_file_months_without_opening_files_or_contacting_accounts(self):
        expected = []
        for index, name in enumerate(FILES):
            path = self.home / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('synthetic-account synthetic-token')
            date = datetime(2010 + index, 2, 1, tzinfo=timezone.utc)
            os.utime(path, (date.timestamp(), date.timestamp()))
            expected.append(f'~/{name}  {date:%Y-%m}')
        for other in ('.ssh/custom', '.ssh/id_rsa.pub', '.config/gh/config.yml'):
            path = self.home / other
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        output = self.invoke()
        listing = output.split('Not checked')[0]
        self.assertIn('may hold a login', listing)
        self.assertCountEqual(listing.strip().splitlines()[1:], expected)
        self.assertNotRegex(listing.lower(), r'active|expired|unused|last used|old login')

    def test_denied_and_non_file_locations(self):
        (self.home / '.npmrc').touch()
        (self.home / 'deny').touch()
        (self.home / '.netrc').mkdir()
        (self.home / '.pypirc').touch()
        listing, gaps = self.invoke().split('Not checked')
        self.assertIn('~/.pypirc', listing)
        for name in ('~/.npmrc', '~/.netrc'):
            self.assertNotIn(name, listing)
            self.assertIn(name, gaps)
        self.assertNotIn('~/.git-credentials', listing + gaps)

    def test_empty_home_still_points_to_account_controls(self):
        output = self.invoke()
        self.assertIn('No familiar files found', output)
        self.assertNotIn('~/', output.replace('https://www.npmjs.com/settings/~/tokens', ''))
        gaps = output.split('Not checked')[1]
        self.assertIn('macOS Keychain', gaps)
        self.assertIn('system credential stores', gaps)
        for page in ('tokens', 'personal-access-tokens', 'applications', 'apps/authorizations', 'keys'):
            self.assertIn('https://github.com/settings/' + page, output.split())
        self.assertIn('gh auth logout', output)
        self.assertIn('https://cli.github.com/manual/gh_auth_logout', output.split())
        self.assertRegex(output, r'older versions.*https://github.com/settings/applications')
        self.assertIn('npm token list', output)
        self.assertIn('npm token revoke <id>', output)
        self.assertRegex(output, r'E401.*https://www.npmjs.com/settings/~/tokens')

    def test_priorities_and_revocation_with_files_present(self):
        (self.home / '.git-credentials').touch()
        output = self.invoke()
        for advice in ('still work', "don't recognize or need", 'no expiry', 'broad access',
                       'no recorded use', 'Expired tokens can wait', 'past the first page',
                       'permissions', 'name', 'Deleting a local file does not revoke a copy',
                       'https://github.com/settings/tokens', 'npm token revoke <id>'):
            self.assertIn(advice, output)

    def test_rejects_scan_options_and_paths(self):
        for args in (('--format', 'json'), ('--config', 'synthetic-account'), ('.',)):
            with self.subTest(args=args):
                self.assertIn('Run stay-safe logins on its own', self.invoke(*args, status=1))
