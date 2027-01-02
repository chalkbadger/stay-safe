import json
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.claude_launcher_support import NATIVE_PLATFORM, NativeLauncherFixture

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home


class FileAllows(ConfigCase):
    def settings(self, name="settings.json", **rules):
        return self.config(json.dumps({"permissions": {"defaultMode": "default", **rules}}), name)

    def grants(self, report):
        return [risk for risk in report["risks"] if ":permissions.allow." in risk["entry"]]

    def managed(self, rules, **user):
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", {"permissions": {"allow": rules}})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            return inspect([self.settings(**user)], discovered=True, scopes=["user"],
                           discovered_files={"settings-1": "~/.claude/settings.json"})

    # Why: #2025
    def test_managed_file_approvals_are_reported_and_sent_to_the_administrator(self):
        for rule, covered in (("Read(~/.ssh/**)", "Read covers SSH."), ("Edit(~/.aws/credentials)", "Edit covers AWS."),
                              ("Read(//**/.env)", "Read covers project .env."), ("Read", "Read covers SSH and AWS.")):
            with self.subTest(rule=rule):
                report = self.managed([rule])
                risk, = self.findings_for_rule(report, "file_grant")
                self.assertEqual(risk["explanation"], f"`managed-policy-1:permissions.allow.1` — {covered}")
                self.assertEqual(risk["advice"], "Ask your administrator to remove or narrow the listed rules.")
                self.assertIn(risk["advice"], render(report))
        self.assertEqual(self.findings_for_rule(self.managed(["Read(~/.ssh/**)"], deny=["Read(~/.ssh/**)"]), "file_grant"), [])

    # Why: #1502
    def test_numbered_grants_share_one_fix_and_withhold_paths(self):
        rules = ["Read(~/.ssh/**)", "Edit(~/.aws/credentials)", "Edit(./.env)", "Read(~/private-marker/**)"]
        path = self.settings(allow=rules)
        home = agent_home(self.root)
        for output in ("markdown", "json", "sarif"):
            with self.subTest(output=output):
                run = run_home(home, "--agent", "claude", "--config", str(path), "--format", output)
                self.assertEqual(run.returncode, 2)
                for hidden in ("private-marker", "~/.ssh/**", "~/.aws/credentials", "./.env"):
                    self.assertNotIn(hidden, run.stdout + run.stderr)
                for number, tool, location in ((1, "Read", "SSH"), (2, "Edit", "AWS"), (3, "Edit", ".env")):
                    self.assertIn(f"settings-1:permissions.allow.{number}", run.stdout)
                    self.assertIn(tool, run.stdout)
                    self.assertIn(location, run.stdout)
                if output == "markdown":
                    self.assertEqual(run.stdout.count("Remove or narrow"), 1)
                    self.assertIn("Rule 4", run.stdout)
        self.assertEqual(self.grants(inspect([self.settings(allow=[])])), [])

    # Why: #1502
    def test_only_the_uncovered_location_survives_a_partial_block(self):
        for kind in ("deny", "ask"):
            with self.subTest(kind=kind):
                path = self.settings(allow=["Read(~/.ssh/**)", "Edit(~/.aws/credentials)", "Edit(.env)"],
                                     **{kind: ["Read(~/.ssh/config)", "Edit(~/.aws/**)", "Edit(**/.env)"]})
                report = inspect([path])
                self.assertEqual([risk["entry"] for risk in self.grants(report)], ["settings-1:permissions.allow.1"])
                self.assertIn("SSH", render(report))

    # Why: #1502
    def test_edit_rules_cover_write_but_path_specific_write_rules_do_not_match(self):
        path = self.settings(allow=["Write", "Write(~/.ssh/**)"], ask=["Edit(~/.aws/**)", "Edit(.env)"])
        report = inspect([path])
        self.assertEqual([risk["entry"] for risk in self.grants(report)], ["settings-1:permissions.allow.1"])
        text = render(report)
        self.assertIn("Write", text)
        self.assertIn("SSH", text)
        self.assertNotIn("AWS", text)
        self.assertNotIn(".env", text)
        self.assertEqual(self.grants(inspect([self.settings(allow=["Write"], deny=["Edit"])])), [])

    # Why: #1502
    def test_a_user_read_deny_covers_project_edits_only_in_discovery(self):
        user = self.settings("user.json", deny=["Read(~/.ssh/**)"])
        project = self.settings("project.json", allow=["Edit(~/.ssh/**)"])
        paths = [user, project]
        selected = inspect(paths)
        self.assertEqual([risk["entry"] for risk in self.grants(selected)], ["settings-2:permissions.allow.1"])
        discovered = inspect(paths, discovered=True, scopes=["user", "project"],
                             discovered_files={"settings-1": "~/.claude/settings.json",
                                               "settings-2": ".claude/settings.json"})
        self.assertEqual(self.grants(discovered), [])

    # Why: #1502
    def test_unresolved_file_rules_keep_their_positions(self):
        path = self.settings(allow=["Read(~/.ssh/**)", "Edit(~/private-marker/**)"],
                             ask=["Read(~/.ssh/[ab]*)"])
        report = inspect([path])
        gaps = " ".join(report["inspection_gaps"])
        self.assertIn("Rule 2 in permissions.allow", gaps)
        self.assertIn("Rule 1 in permissions.ask", gaps)
        self.assertNotIn("private-marker", render(report))

    # Why: #1502
    def test_unknown_write_version_keeps_the_grant_and_names_the_read_deny(self):
        path = self.settings(allow=["Write"], deny=["Read(~/.ssh/**)"])
        report = inspect([path])
        grant, = self.grants(report)
        self.assertIn("SSH", grant["explanation"])
        self.assertIn("2.1.228", grant["explanation"])
        self.assertIn("Rule 1 in permissions.deny", " ".join(report["inspection_gaps"]))

    # Why: #1502
    def test_supported_paths_keep_only_tool_and_location_in_the_catalog(self):
        path = self.settings(allow=["Read(~/.ssh/id_ed25519)", "Edit(~/.aws/**)", "Read(**/.env)",
                                    "Write", "Write(~/.aws/credentials)", "Read(/.env)"])
        report = inspect([path])
        self.assertEqual([(item["name"], item["observations"]) for item in report["catalog"]
                          if item["name"].startswith("permissions.allow.")], [
            ("permissions.allow.1", ["tool: Read", "SSH"]),
            ("permissions.allow.2", ["tool: Edit", "AWS"]),
            ("permissions.allow.3", ["tool: Read", "project .env"]),
            ("permissions.allow.4", ["tool: Write", "SSH", "AWS", "project .env"]),
        ])
        self.assertEqual(report["inspection_gaps"], [
            "settings-1: Rule 5 in permissions.allow was not checked (Write).",
            "settings-1: Rule 6 in permissions.allow was not checked (Read).",
        ])
        for output in ("markdown", "json", "sarif"):
            self.assertNotIn("id_ed25519", render(report, output))

    # Why: #1502
    def test_a_matching_block_removes_only_its_own_grant_from_the_catalog(self):
        for kind in ("ask", "deny"):
            with self.subTest(kind=kind):
                path = self.settings(allow=["Read(~/.ssh/id_rsa)", "Edit(~/.aws/**)", "Read(.env)"],
                                     **{kind: ["Read(~/.ssh/**)", "Edit(~/.aws/credentials)", "Read(**/.env)"]})
                report = inspect([path])
                self.assertEqual([entry["name"] for entry in report["catalog"]
                                  if entry["name"].startswith("permissions.allow.")], ["permissions.allow.2"])

    # Why: #1502
    @skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
    def test_native_release_resolves_the_read_deny_for_write(self):
        fixture = NativeLauncherFixture(self.root)
        settings = fixture.home / ".claude/settings.json"
        settings.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": ["Write"],
                                                       "deny": ["Read(~/.ssh/**)"]}}))
        for version, expected in (("2.1.227", ["SSH", "AWS", "project .env"]), ("2.1.228", ["AWS", "project .env"])):
            with self.subTest(version=version):
                fixture.point_to(fixture.executable(fixture.versions / version))
                run, audit = fixture.scan("--format", "json")
                self.assertEqual(audit, {"started": [], "status": 0})
                self.assertEqual(run.returncode, 0)
                report = json.loads(run.stdout)
                grant, = self.grants(report)
                self.assertEqual(grant["configured_evidence"], ["tool: Write", *expected])
                self.assertNotIn("2.1.228", grant["explanation"])
                self.assertEqual("SSH" in grant["explanation"], version == "2.1.227")

    # Why: #1502
    def test_mixed_project_keeps_one_file_fix_and_one_trust_explanation(self):
        path = self.settings(allow=["Bash(git status)", "Read(~/.ssh/**)", "Edit(~/.aws/**)", "Edit(./.env)"])
        report = inspect([path], discovered=True, scopes=["project"],
                         discovered_files={"settings-1": ".claude/settings.json"})
        text = render(report)
        self.assertEqual(text.count("Trusting a parent folder does not count."), 1)
        self.assertIn("exact-folder trust", text)
        self.assertEqual(text.count("Remove or narrow"), 1)
        self.assertIn("Command permissions and file access", text)
        risk, = [item for item in report["risks"] if item["rule"] == "file_grant"]
        self.assertEqual([risk["entry"], *risk["related_entries"]],
                         [f"settings-1:permissions.allow.{n}" for n in (2, 3, 4)])
        self.assertIn("trust", risk["workspace_trust"])

    # Why: #1502
    def test_the_same_file_clears_after_removing_the_grants(self):
        path = self.settings(allow=["Read(~/.ssh/**)", "Edit(./.env)"])
        before, = self.grants(inspect([path]))
        self.assertEqual(before["rule"], "file_grant")
        path.write_text('{"permissions":{"defaultMode":"default","allow":[]}}')
        after = inspect([path])
        self.assertEqual((after["risks"], after["inspection_gaps"]), ([], []))

    # Why: #1502
    def test_env_block_must_cover_the_grants_anchor_and_depth(self):
        for kind in ("ask", "deny"):
            for grant, block, remains in (("**/.env", "./.env", True), (".env", "./.env", True),
                                          ("./**/.env", "/.env", True), ("//**/.env", "./.env", True),
                                          ("//**/.env", "**/.env", True), ("**/.env", "**/.env", False),
                                          ("./.env", "/.env", False), ("/.env", ".env", False),
                                          ("./**/.env", ".env", False), ("//**/.env", "//**/.env", False),
                                          (".env", "//**/.env", False)):
                with self.subTest(kind=kind, grant=grant, block=block):
                    path = self.settings(allow=[f"Read({grant})"], **{kind: [f"Read({block})"]})
                    report = inspect([path], discovered=True, scopes=["project"],
                                     discovered_files={"settings-1": ".claude/settings.json"})
                    self.assertEqual([risk["entry"] for risk in self.grants(report)],
                                     ["settings-1:permissions.allow.1"] if remains else [])
                    if remains:
                        self.assertEqual(self.grants(report)[0]["configured_evidence"], ["tool: Read", "project .env"])
                    for output in ("markdown", "json", "sarif"):
                        self.assertNotIn(f"Read({grant})", render(report, output))

    # Why: #1502
    def test_read_ask_leaves_edit_and_write_grants(self):
        path = self.settings(allow=["Edit(~/.ssh/**)", "Write"], ask=["Read(~/.ssh/**)"])
        risk, = self.grants(inspect([path]))
        self.assertEqual((risk["entry"], risk["related_entries"]),
                         ("settings-1:permissions.allow.1", ["settings-1:permissions.allow.2"]))
        self.assertIn("Edit covers SSH", risk["explanation"])
        self.assertIn("Write covers SSH", risk["explanation"])
        self.assertNotIn("2.1.228", risk["explanation"])

    # Why: #1972
    def test_whole_home_reads_name_only_the_unblocked_credentials(self):
        for rule in ("Read", "Read(//**)", "Read(//Users/violet/**)", "Read(//home/violet/**)",
                     "Read(//c/Users/violet/**)"):
            with self.subTest(rule=rule):
                report = inspect([self.settings(allow=[rule])])
                for fmt in ("markdown", "json", "html", "sarif"):
                    text = render(report, fmt)
                    self.assertIn("Read covers SSH and AWS", text)
                    self.assertNotIn("violet", text)
                for key in ("ask", "deny"):
                    self.assertFalse(self.grants(inspect([self.settings(allow=[rule], **{key: [rule]})])))
                    if "violet" not in rule:
                        partial = inspect([self.settings(allow=[rule], **{key: ["Read(~/.ssh/**)"]})])
                        self.assertIn("Read covers AWS", render(partial))
                        self.assertNotIn("Read covers SSH", render(partial))

    # Why: #1972
    def test_current_read_star_adds_no_grant_or_gap(self):
        report = inspect([self.settings(allow=["Read(*)"])])
        self.assertFalse(self.grants(report))
        self.assertEqual(report["inspection_gaps"], [])
        self.assertNotIn("Read(*)", render(report))
