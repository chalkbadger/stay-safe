import json
import os
import re
import sys
from unittest import skipUnless
from unittest.mock import patch

from scripts.report_size import write_project
from tests.fix_support import FixCase
from tests.support import ROOT


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class RiskGroups(FixCase):
    def sample(self):
        source = ROOT / "tests/overview_lists_findings_first/sample"
        for name, path in (("user", self.settings), ("project", self.shared),
                           ("local", self.local), ("mcp", self.project / ".mcp.json")):
            path.write_bytes((source / (name + ".json")).read_bytes())

    # Why: #1878
    def test_rescan_keeps_unrated_approvals_and_project_scripts(self):
        script = "Claude can run project scripts it may be able to change."
        for rules, warning in (
            (["cargo *", "docker *"], "2 approvals run without asking. We can't tell how risky they are."),
            (["cargo build", "go vet"], "2 approvals run without asking. We can't tell how risky they are."),
            (["npm test", "cargo *", "go vet"], "2 approvals run without asking. We can't tell how risky they are."),
            (["npm run violet"], ""),
            (["cargo *"], "1 approval runs without asking. We can't tell how risky it is."),
        ):
            with self.subTest(rules=rules):
                self.write(self.settings, "Bash(python3 *)", *(f"Bash({rule})" for rule in rules))
                code, text = self.command("\n")
                self.assertEqual(code, 0, text)
                self.assertIn("Now:    1 of those 1", text)
                after = text.split("Now:")[-1]
                self.assertIn("Run any code", after)
                if warning:
                    self.assertEqual(after.splitlines().count(warning), 1, after)
                self.assertEqual(after.splitlines().count(script), int(rules[0].startswith("npm ")), after)
                self.assertNotRegex(text, "other finding|violet|didn't find anything risky")

    # Why: #1839
    def test_sample_names_three_groups_and_the_newly_visible_web_approval(self):
        self.sample()
        self.settings.chmod(0o644)
        before = self.settings.read_bytes()
        code, text = self.command("yes\n", "yes\n", "yes\n", name="stay-safe")
        self.assertIn("These changes apply in projects that load your user settings.", text)
        self.assertIn("Only you will be able to read the settings file afterward.", text)
        self.assertNotIn(str(self.home), text)
        self.assertEqual(len(self.questions), 3, text)
        groups = [("run any code", ["Bash(python3 *)", "Bash(npm *)"]),
                  ("publish and merge code", ["Bash(git push *)", "Bash(gh pr merge *)"]),
                  ("delete files", ["Bash(rm *)"])]
        for i, (title, rules) in enumerate(groups, 1):
            question = " ".join(self.questions[i - 1])
            self.assertIn(f"{i} of 3. Your agent can {title} without asking you.", question)
            self.assertIn("Change: ask me before", question)
            self.assertIn(" and ".join(rules), question)
            self.assertIn("~/.claude/settings.json", question)
            self.assertIn("Make this change?", question)
        self.assertIn("Change: ask me before python3 and npm commands", text)
        self.assertIn("Backed up your settings. Made 3 changes. Checking again...", text)
        self.assertIn("Before: 3 risky things without asking", text)
        self.assertIn("Now:    0 of those 3", text)
        self.assertIn("Still open, change by hand: fetch any web page (you approved it)", text)
        self.assertNotIn("Also found", text)
        self.assertIn("Undo:   stay-safe fix --undo", text)
        self.assertIn("2 other findings: stay-safe --include-private --full", text)
        self.assertEqual(self.scans, 2)
        self.assertEqual(code, 0)
        self.assertNotIn("Not checked:", text)
        self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), before)
        self.assertEqual(list(self.settings.parent.iterdir()), [self.settings])
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], sum([g[1] for g in groups], []))

    # Why: #1839
    def test_mixed_groups_and_rerun_keep_the_first_backup_and_existing_ask(self):
        self.sample()
        self.settings.chmod(0o600)
        data = json.loads(self.settings.read_bytes())
        data["permissions"]["ask"] = ["Bash(npm *)"]
        self.settings.write_text(json.dumps(data))
        before = self.settings.read_bytes()
        _, text = self.command("no\n", "yes\n", "no\n")
        self.assertNotIn("Only you", text)
        self.assertNotIn("Bash(npm *)", text)
        self.assertIn("Now:    2 of those 3", text)
        self.assertIn("Run any code", text.split("Now:")[-1])
        self.assertIn("Delete files", text.split("Now:")[-1])
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"],
                         ["Bash(npm *)", "Bash(git push *)", "Bash(gh pr merge *)"])
        self.command("yes\n", "yes\n")
        self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), before)
        self.assertEqual(len(self.backups()), 2)
        self.assertNotIn("Type yes", self.command("yes\n")[1])
        self.assertEqual(len(self.backups()), 2)
        _, undo = self.command("yes\n", undo=True)
        self.assertNotIn(str(self.home), undo)
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"],
                         ["Bash(npm *)", "Bash(git push *)", "Bash(gh pr merge *)"])

        self.assertIn("Removed", self.command("yes\n", undo=True)[1])
        self.assertEqual(json.loads(self.settings.read_bytes()), data)
        self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])
        self.assertEqual(json.loads(self.settings.read_bytes()), data)

    # Why: #1839
    def test_existing_backup_and_interruption_before_write_keep_both_files(self):
        self.sample()
        backup = self.home / "claude-settings-backup.json"
        backup.write_bytes(b"keep me")
        before = self.settings.read_bytes()
        def interrupt(*args):
            self.assertEqual(backup.read_bytes(), b"keep me")
            copies = list(self.home.glob("claude-settings-backup-*.json"))
            self.assertEqual(len(copies), 1)
            saved, = copies
            self.assertEqual(saved.read_bytes(), before)
            self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
            raise KeyboardInterrupt
        with patch("stay_safe.fix_files.exchange", side_effect=interrupt) as attempt:
            code, text = self.command("yes\n", "yes\n", "yes\n")
        attempt.assert_called_once()
        self.assertEqual(code, 1)
        self.assertIn("Stopped", text)
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertEqual(backup.read_bytes(), b"keep me")
        self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])

    # Why: #1839
    def test_read_only_and_non_object_permissions_stop_both_paths(self):
        self.sample()
        self.command("yes\n", "yes\n", "yes\n")
        for bad, mode in ((self.settings.read_bytes(), 0o444), (b'{"permissions":[]}', 0o600),
                          (b'{/*comment*/}', 0o600), (b'{"permissions":{},"permissions":{}}', 0o600)):
            self.settings.chmod(0o600)
            self.settings.write_bytes(bad)
            self.settings.chmod(mode)
            for undo in (False, True):
                code, text = self.command("yes\n", undo=undo)
                self.assertEqual(code, 1, text)
                self.assertEqual(self.settings.read_bytes(), bad)
                self.assertEqual(self.settings.stat().st_mode & 0o777, mode)

    # Why: #1839
    def test_one_declined_group_can_split_into_two_remaining_action_names(self):
        self.sample()
        _, text = self.command("yes\n", "no\n", "yes\n")
        self.assertIn("Now:    1 of those 3", text)
        after = text.split("Now:")[-1]
        self.assertIn("Publish code", after)
        self.assertIn("Merge code", after)
        self.assertIn("Publish code and Merge code", after)
        self.assertIn("fetch any web page", after)
        self.assertEqual(self.scans, 2)

    # Why: #1839, #1948
    def test_remaining_count_accounts_for_the_full_report_across_agents(self):
        tokens = 'Read tokens your terminal passes to commands (set inherit = "core")'
        fixtures = ROOT / "tests/report_size_fixtures"
        listed = {
            "cc-auto.json": ["Share code", "Delete files", "Install plugins", "Read credentials and change files",
                             "Stop programs", "Rewrite global instructions", "Messages from other sessions", "approval runs"],
            "cc-default.json": ["Share code", "Delete files", "Install plugins", "Read credentials and change files",
                                "Stop programs", "Rewrite global instructions"],
            "cc-bypass.json": ["Run any command", "Read credentials and change files", "Rewrite global instructions"],
            "cc-discovery.project": ["Run a program"],
            "cc-hooks-mcp.json": ["Edit files", "Run a program"],
            "cc-http-hook-allowlist.json": ["Send hook data", "Run a program"],
            "cc-pretool-hooks.json": ["Send hook data", "Run a program"],
            "cc-multi-warning.project": ["Run a program"],
            "codex-default.toml": [tokens],
            "codex-profile.toml": ["Run any command anywhere on your computer", tokens],
            "codex-ww.toml": ["Reach the network", tokens],
        }
        self.assertEqual(set(listed), {p.name for p in fixtures.iterdir()})
        for name, titles in listed.items():
            with self.subTest(name=name):
                fixture = fixtures / name
                folder = self.root / name
                folder.mkdir()
                os.chdir(folder)
                self.settings.write_text('{"permissions":{"defaultMode":"default"}}')
                if fixture.suffix == ".project":
                    write_project(fixture, folder)
                elif name.startswith("cc-"):
                    self.settings.write_bytes(fixture.read_bytes())
                else:
                    codex = self.home / ".codex"
                    codex.mkdir(exist_ok=True)
                    (codex / "config.toml").write_bytes(fixture.read_bytes())
                _, output = self.command(*["no\n"] * 8, name="stay-safe")
                ending = output.split("No changes.")[-1]
                for title in titles:
                    self.assertIn(title, ending)
                agent = "claude" if name.startswith("cc-") else "codex"
                full = self.command(args=["--full", "--agent", agent])[1]
                total = int(re.search(r"(?m)^(\d+) findings?\b", full)[1])
                self.assert_count(ending, total - len(titles))
        os.chdir(self.project)
        self.settings.write_text('{"permissions":{"defaultMode":"default","allow":["Bash(python3 *)"]},'
                                 '"env":{"ANTHROPIC_BASE_URL":"https://example.invalid"}}')
        for combined in (True, False):
            if not combined:
                (self.home / ".codex/config.toml").unlink()
                (self.home / ".codex").rmdir()
                self.write(self.settings, "Bash(python3 *)")
                data = json.loads(self.settings.read_bytes())
                data["env"] = {"ANTHROPIC_BASE_URL": "https://example.invalid"}
                self.settings.write_text(json.dumps(data))
            codex = self.home / ".codex/config.toml"
            if combined:
                original = codex.read_bytes()
            text = self.command("yes\n", name="stay-safe")[1]
            self.assertEqual(self.scans, 2)
            self.assertIn("Now:    0 of those 1", text)
            self.assertNotIn("example.invalid", text)
            self.assertIn("Send model requests to the configured address", self.command(args=["--agent", "claude", "--full"])[1])
            if combined:
                self.assertIn("Codex: Reach the network", text)
                self.assertEqual(codex.read_bytes(), original)
                self.assertIn("Codex: " + tokens, text.partition("Still open, change by hand:")[2])
            else:
                self.assertNotIn(tokens, text)
            self.assert_count(text, 6 if combined else 1)

    def assert_count(self, text, expected):
        if expected:
            noun = "finding" if expected == 1 else "findings"
            self.assertIn(f"{expected} other {noun}: stay-safe --full", text)
            self.assertNotIn("To change this by hand", text)
        else:
            self.assertNotRegex(text, r"\d+ other findings?:")

    # Why: #1880
    def test_fix_leaves_login_for_manual_removal_and_only_adds_safe_ask(self):
        login = "Bash(npm run ghp_OrchidSynthetic1234567890987654321Petal)"
        header = "Bash(curl -H 'x-api-key: sk-ant-api03-" + "Dahlia" * 5 + "Lily' Daisy.invalid)"
        (self.project / "package.json").write_text(json.dumps({"scripts": {login.removeprefix("Bash(npm run ").removesuffix(")"): "gemini --yolo"}}))
        self.write(self.shared, header, "Bash(npm test)")
        self.write(self.settings, login, "Bash(rm *)")
        code, text = self.command("yes\n", "yes\n")
        self.assertIn(code, (0, 2))
        self.assertIn("contains a credential", text)
        self.assertIn("revoke", text.lower())
        self.assertIn(".claude/settings.json: 1 rule contains a credential.", text.splitlines())
        self.assertIn("~/.claude/settings.json: 1 rule contains a credential.", text.splitlines())
        after = text.split("Checking again...")[-1].splitlines()
        self.assertEqual(after.count("Claude can run project scripts it may be able to change."), 1)
        self.assertEqual(after.count("~/.claude/settings.json: 1 rule contains a credential."), 1)
        self.assertEqual(json.loads(self.shared.read_bytes())["permissions"]["allow"], [header, "Bash(npm test)"])
        self.assertNotRegex(text, "Orchid|Petal|ghp_|npm run|sk-ant-|Dahlia|Lily|Daisy")
        data = json.loads(self.settings.read_bytes())["permissions"]
        self.assertEqual(data["allow"], [login, "Bash(rm *)"])
        self.assertEqual(data["ask"], ["Bash(rm *)"])
        self.assertIn("contains a login", self.command(args=["--agent", "claude"])[1])
