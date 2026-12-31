import json
import os
import re
import subprocess
import sys

from tests.support import ConfigCase, agent_home, copy_checkout, fixture_pythonpath, hang_guard, run_checkout

PROFILE = 'default_permissions = "restricted"\n[permissions.restricted.filesystem]\n":root" = "read"\n'
SSH = '"~/.ssh" = "deny"\n'
AWS = '"~/.aws" = "deny"\n'
AWS_LEFT = "Commands could still read AWS credential files in ~/.aws."
SSH_LEFT = "Commands could still read SSH credential files in ~/.ssh."
BOTH_LEFT = "Commands could still read SSH and AWS credential files in ~/.ssh and ~/.aws."
LOGINS = "Next: find and cancel old logins: python3 -m stay_safe logins"
CLAUDE = {"permissions": {"defaultMode": "default",
                          "allow": ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)"]}}


class CodexProfileShortScreen(ConfigCase):
    def setUp(self):
        super().setUp()
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, codex=None, claude=None, *args):
        home = self.root / "home"
        for folder, name, text in ((".codex", "config.toml", codex), (".claude", "settings.json", claude)):
            path = home / folder / name
            if text is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
        home.mkdir(exist_ok=True)
        result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                                env={"HOME": str(home), "USERPROFILE": str(home), "PATH": os.defpath,
                                     "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()},
                                capture_output=True, text=True, timeout=hang_guard())
        return result

    def codex_screen(self, entries):
        return self.scan(PROFILE + entries, None, "--agent", "codex")

    # Why: #1907
    def test_each_single_deny_names_the_folder_still_readable(self):
        ssh_denied, aws_denied = self.codex_screen(SSH), self.codex_screen(AWS)
        self.assertEqual((ssh_denied.returncode, aws_denied.returncode), (2, 2))
        self.assertEqual(ssh_denied.stdout.splitlines(), [
            AWS_LEFT,
            "Also found: 1 finding in Codex settings.",
            "Not checked: 2.",
            "",
            "See it all: python3 -m stay_safe --agent codex --full",
            LOGINS])
        self.assertEqual(aws_denied.stdout.splitlines(), [
            SSH_LEFT,
            "Also found: 1 finding in Codex settings.",
            "Not checked: 2.",
            "",
            "See it all: python3 -m stay_safe --agent codex --full",
            LOGINS])
        self.assertNotEqual(ssh_denied.stdout, aws_denied.stdout)
        no_deny, both = self.codex_screen(""), self.codex_screen(SSH + AWS)
        self.assertEqual((no_deny.returncode, both.returncode), (2, 2))
        self.assertTrue(no_deny.stdout.startswith(BOTH_LEFT + "\nAlso found: 1 finding in Codex settings.\n"),
                        no_deny.stdout)
        self.assertIn(LOGINS, no_deny.stdout)
        self.assertNotIn("Commands could still read", both.stdout)
        self.assertNotIn(LOGINS, both.stdout)
        self.assertIn("Also found: 1 finding in Codex settings.\nNot checked: 2.\n", both.stdout)
        for entries, folders in ((SSH, "~/.aws"), (AWS, "~/.ssh"), ("", "~/.ssh and ~/.aws")):
            full = self.scan(PROFILE + entries, None, "--agent", "codex", "--full").stdout
            self.assertIn(f"including files in {folders}.", full)

    # Why: #1907
    def test_partial_child_scoped_and_inherited_denies_follow_the_profile_reader(self):
        cases = (
            ('"~/.ssh/id_example" = "deny"\n', BOTH_LEFT),
            ('"~" = "deny"\n"~/.ssh" = "read"\n', SSH_LEFT),
            ('"~" = { ".ssh" = "deny" }\n', AWS_LEFT),
            ('"~/.aws/" = "none"\n', SSH_LEFT),
        )
        for entries, line in cases:
            with self.subTest(entries=entries):
                result = self.codex_screen(entries)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout.splitlines()[0], line)
                self.assertEqual(result.stdout.count("credential files"), 1)
        inherited = self.scan('default_permissions = "restricted"\n[permissions.restricted]\nextends = ":workspace"\n'
                              '[permissions.restricted.filesystem]\n' + AWS, None, "--agent", "codex")
        self.assertEqual(inherited.stdout.splitlines()[0], SSH_LEFT)

    # Why: #1907
    def test_an_unresolved_deny_keeps_the_gap_and_names_no_folder(self):
        for entries in ('"~/**" = "deny"\n', '"/Users/example/.ssh" = "deny"\n'):
            with self.subTest(entries=entries):
                result = self.codex_screen(entries)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("credential files", result.stdout)
                self.assertIn("Not checked: 2.", result.stdout)

    # Why: #1907
    def test_combined_screen_counts_the_exposure_once_beside_three_actions_and_overflow(self):
        claude = json.dumps(CLAUDE)
        screens = {}
        for name, entries in (("ssh", SSH), ("aws", AWS), ("none", ""), ("both", SSH + AWS)):
            result = self.scan('approval_policy = "never"\n' + PROFILE + entries, claude)
            self.assertEqual(result.returncode, 2)
            lines = result.stdout.splitlines()
            self.assertLessEqual(len(lines), 24, result.stdout)
            self.assertLessEqual(max(map(len, lines)), 80, result.stdout)
            self.assertEqual(re.findall(r"^(\d+)\. ", result.stdout, re.M), ["1", "2", "3"])
            self.assertIn("1 more like these.", result.stdout)
            screens[name] = result.stdout
        self.assertIn("Codex: " + AWS_LEFT + "\n", screens["ssh"].splitlines(True))
        self.assertIn("Codex: " + SSH_LEFT + "\n", screens["aws"].splitlines(True))
        self.assertTrue(re.sub(r"\n    ", " ", screens["none"]).startswith("Codex: " + BOTH_LEFT + "\n"),
                        screens["none"])
        self.assertNotIn("credential files", screens["both"])
        also = {name: re.search(r"Also found: (\d+) more\.", text)[1] for name, text in screens.items()}
        self.assertEqual(set(also.values()), {also["both"]}, also)
        self.assertIn("Not checked: 1.", screens["both"])
        for name in ("ssh", "aws", "none"):
            self.assertIn("Not checked: 1.", screens[name])
            self.assertIn(LOGINS, screens[name])

    # Why: #1907
    def test_separately_selected_files_keep_their_own_lines(self):
        first, second = self.config(PROFILE + SSH, "first.toml"), self.config(PROFILE + AWS, "second.toml")
        result = self.scan(None, None, "--config", str(first), "--config", str(second))
        self.assertEqual(result.returncode, 2)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[:2], ["config-1: " + AWS_LEFT, "config-2: " + SSH_LEFT])
        self.assertEqual(result.stdout.count("credential files"), 2)
        same = self.scan(None, None, "--config", str(first), "--config", str(first))
        self.assertEqual(same.stdout.splitlines()[:2], ["config-1: " + AWS_LEFT, "config-2: " + AWS_LEFT])
        self.assertIn("Not checked: 4.", result.stdout)
        unresolved = self.config(PROFILE + '"~/**" = "deny"\n', "unresolved.toml")
        mixed = self.scan(None, None, "--config", str(first), "--config", str(unresolved))
        self.assertEqual(mixed.returncode, 2)
        self.assertEqual(mixed.stdout.splitlines()[0], "config-1: " + AWS_LEFT)
        self.assertEqual(mixed.stdout.count("credential files"), 1)
        self.assertIn("Not checked: 4.", mixed.stdout)

    # Why: #1907
    def test_full_formats_stay_free_of_the_short_line_and_private_paths(self):
        home = agent_home(self.root, codex=PROFILE + SSH)
        checkout = copy_checkout(self.root / "checkout")
        outputs = {}
        for name, args in (("markdown", ("--full",)), ("json", ("--format", "json")),
                           ("sarif", ("--format", "sarif")), ("saved", ("--format", "markdown", "--save"))):
            result = run_checkout(checkout, "--agent", "codex", *args, cwd=self.project, env={"HOME": str(home)})
            self.assertEqual(result.returncode, 2, result.stderr)
            outputs[name] = result.stdout
        outputs["html"] = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
        for name, text in outputs.items():
            with self.subTest(format=name):
                self.assertNotIn("Commands could still read", text)
                self.assertNotIn("_credential_directories", text)
                self.assertNotIn(str(home), text)
                self.assertIn("~/.aws", text)
