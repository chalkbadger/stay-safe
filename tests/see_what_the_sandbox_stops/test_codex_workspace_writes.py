import json
import re

from tests.support import ConfigCase, ReportRuns, closing_line, finding_items, gap_items


RULE = "workspace_write_without_prompts"
TITLE = ("Commands Codex runs without asking can delete or change files in your workspace and its writable "
         "folders, including files other programs run later.")
BACKUPS = "Keep backups and anything you can't lose outside the workspace and `writable_roots`."
PROFILE_BACKUPS = "Keep backups and anything you can't lose outside folders commands can write to."
PROFILE_READ_ONLY = 'If you can work without workspace writes, set `default_permissions = ":read-only"`.'
PLAN_MODE_TIP = "Start Codex with `--sandbox read-only` to limit writes during planning."
INCIDENT = "deletion-d80592"
PROFILE = 'default_permissions = ":workspace"\n'
CREDENTIAL_SAFE = ('default_permissions = "credential-safe"\n'
                   '[permissions.credential-safe]\nextends = ":workspace"\n'
                   '[permissions.credential-safe.filesystem]\n"~/.ssh" = "deny"\n"~/.aws" = "deny"\n')


class CodexWorkspaceWritesTests(ConfigCase, ReportRuns):
    # Why: #1237, #1300
    def test_workspace_write_finding_names_the_risk_advice_and_incidents(self):
        for approval in ('approval_policy = "on-request"', 'approval_policy = "never"', ""):
            path = self.config(f'{approval}\nsandbox_mode = "workspace-write"\n')
            args = ("--agent", "codex", "--config", str(path))
            status = 0 if approval else 2
            with self.subTest(approval=approval, output="markdown"):
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertEqual((markdown.returncode, markdown.stderr),
                                 (status, "" if approval else closing_line(markdown.stdout)))
                findings = [item for item in finding_items(markdown.stdout) if f"Rule `{RULE}`" in item]
                self.assertEqual(len(findings), 1, f"Expected one {RULE} finding")
                finding, = findings
                self.assertIn(f"**{TITLE}**", finding)
                self.assertIn(f"*What to do:* {BACKUPS}\n\n", finding)
                self.assertEqual(re.findall(r"\[([\w-]+)\]\([^)]*/incidents/[^)]*\.md\)", finding),
                                 [INCIDENT])
                self.assertEqual(markdown.stdout.count("Start Codex with `--sandbox read-only`"), 1)
                self.assertIn(PLAN_MODE_TIP, markdown.stdout)
                group = markdown.stdout.partition("**Command approvals and file access**")[2].split("\n\n**", 1)[0]
                self.assertIn("[Change workspace files](#finding-", group)
            with self.subTest(approval=approval, output="json"):
                result = self.run_cli(*args, "--format", "json")
                self.assertEqual((result.returncode, result.stderr),
                                 (status, "" if approval else closing_line(result.stdout)))
                risks = [item for item in json.loads(result.stdout)["risks"] if item["rule"] == RULE]
                self.assertEqual(len(risks), 1, f"Expected one {RULE} finding")
                risk, = risks
                self.assertEqual(risk["entry"], "config-1:sandbox_mode")
                self.assertEqual(risk["explanation"], TITLE)
                self.assertEqual(risk["advice"], BACKUPS)
                self.assertEqual(risk["incidents"], [INCIDENT])

    # Why: #1300
    def test_unhandled_or_invalid_approval_policies_omit_the_finding(self):
        for approval in ('approval_policy = "untrusted"', 'approval_policy = "on-failure"',
                         '[approval_policy.granular]\nrules = false', 'approval_policy = "invalid"'):
            with self.subTest(approval=approval):
                path = self.config(f'sandbox_mode = "workspace-write"\n{approval}\n')
                args = ("--agent", "codex", "--config", str(path))
                markdown = self.run_cli(*args, "--format", "markdown")
                result = self.run_cli(*args, "--format", "json")
                self.assertEqual((markdown.returncode, markdown.stderr),
                                 (2, closing_line(markdown.stdout)))
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
                self.assertNotIn(RULE, markdown.stdout)
                self.assertNotIn(RULE, [risk["rule"] for risk in json.loads(result.stdout)["risks"]])

    # Why: #1237, #1297
    def test_other_sandbox_modes_and_conflicting_selectors_omit_the_finding(self):
        for mode, profile in (("read-only", ""), ("danger-full-access", ""),
                              ("read-only", 'default_permissions = ":workspace"'),
                              ("workspace-write", 'default_permissions = ":workspace"'),
                              ("workspace-write", 'default_permissions = "named"')):
            with self.subTest(mode=mode, profile=profile):
                path = self.config(f'approval_policy = "on-request"\nsandbox_mode = "{mode}"\n{profile}\n')
                args = ("--agent", "codex", "--config", str(path))
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertIn("Codex configuration diagnostic", markdown.stdout)
                self.assertNotIn(RULE, markdown.stdout)
                report = json.loads(self.run_cli(*args, "--format", "json").stdout)
                self.assertNotIn(RULE, [item["rule"] for item in report["risks"]])

    # Why: #1297, #1410
    def test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words(self):
        for approval in ('approval_policy = "on-request"', 'approval_policy = "never"', ""):
            path = self.config(f"{approval}\n{PROFILE}")
            args = ("--agent", "codex", "--config", str(path))
            with self.subTest(approval=approval, output="markdown"):
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertEqual((markdown.returncode, markdown.stderr), (2, closing_line(markdown.stdout)))
                findings = [item for item in finding_items(markdown.stdout) if f"Rule `{RULE}`" in item]
                self.assertEqual(len(findings), 1, f"Expected one {RULE} finding")
                finding, = findings
                self.assertIn("setting `config-1:default_permissions`", finding)
                self.assertIn(f"**{TITLE}**", finding)
                self.assertIn(f"*What to do:* {PROFILE_BACKUPS} {PROFILE_READ_ONLY}\n\n", finding)
                self.assertNotIn("writable_roots", finding)
                self.assertEqual(re.findall(r"\[([\w-]+)\]\([^)]*/incidents/[^)]*\.md\)", finding), [INCIDENT])
                self.assertNotIn(PLAN_MODE_TIP, markdown.stdout)
            with self.subTest(approval=approval, output="json"):
                result = self.run_cli(*args, "--format", "json")
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
                report = json.loads(result.stdout)
                self.assertEqual(len(self.findings_for_rule(report, RULE)), 1)
                self.assert_finding(report, RULE, "config-1:default_permissions",
                                    explanation=TITLE, advice=f"{PROFILE_BACKUPS} {PROFILE_READ_ONLY}",
                                    incidents=[INCIDENT])

    # Why: #1410
    def test_following_the_read_only_profile_advice_clears_the_workspace_write_finding(self):
        path = self.config('approval_policy = "on-request"\n' + PROFILE)
        args = ("--config", str(path), "--format")
        before = self.run_cli(*args, "json")
        self.assertEqual(before.returncode, 2)
        warning, = self.findings_for_rule(json.loads(before.stdout), RULE)
        setting = re.search(r'`(default_permissions = ":read-only")`', warning["advice"])
        self.assertIsNotNone(setting, "The workspace-write advice should give a read-only profile setting")
        path.write_text(path.read_text().replace(PROFILE, setting[1] + "\n"), encoding="utf-8")
        with self.subTest(format="markdown"):
            after = self.run_cli(*args, "markdown")
            self.assertEqual(after.returncode, 2)
            self.assertNotIn(f"Rule `{RULE}`", after.stdout)
            self.assertIn("Not checked: your permission profiles.", after.stdout)
        with self.subTest(format="json"):
            after = self.run_cli(*args, "json")
            self.assertEqual(after.returncode, 2)
            report = json.loads(after.stdout)
            self.assert_no_finding(report, RULE)
            self.assertIn(("config-1:default_permissions", [":read-only"]),
                          [(entry["id"], entry["observations"]) for entry in report["catalog"]])

    # Why: #1297, #1410
    def test_credential_safe_settings_keep_the_workspace_write_finding_without_a_credential_finding(self):
        for profile in (CREDENTIAL_SAFE, CREDENTIAL_SAFE.replace(
                'extends = ":workspace"', 'extends = "base"') + '\n[permissions.base]\nextends = ":workspace"\n'):
            with self.subTest(profile=profile):
                args = ("--agent", "codex", "--config", str(self.config(profile)))
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertEqual((markdown.returncode, markdown.stderr), (2, closing_line(markdown.stdout)))
                self.assertNotIn("profile_credential_reads", markdown.stdout)
                findings = [item for item in finding_items(markdown.stdout) if f"Rule `{RULE}`" in item]
                self.assertEqual(len(findings), 1, f"Expected one {RULE} finding")
                finding, = findings
                self.assertIn("setting `config-1:default_permissions`", finding)
                self.assertIn(f"**{TITLE}**", finding)
                self.assertIn(f"*What to do:* {PROFILE_BACKUPS}\n\n", finding)
                result = self.run_cli(*args, "--format", "json")
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
                report = json.loads(result.stdout)
                self.assert_no_finding(report, "profile_credential_reads")
                self.assert_finding(report, RULE, "config-1:default_permissions",
                                    explanation=TITLE, advice=PROFILE_BACKUPS, incidents=[INCIDENT])

    # Why: #1297
    def test_read_only_unresolved_and_unhandled_workspace_profile_cases_omit_the_finding(self):
        profiles = [
            'default_permissions = ":read-only"\n',
            CREDENTIAL_SAFE.replace('extends = ":workspace"', 'extends = ":read-only"'),
            CREDENTIAL_SAFE.replace('extends = ":workspace"', 'extends = "missing"'),
            CREDENTIAL_SAFE.replace('extends = ":workspace"', 'extends = "credential-safe"'),
            CREDENTIAL_SAFE.replace('extends = ":workspace"\n', ""),
            'profile = "other"\n' + PROFILE,
            PROFILE + 'approval_policy = "untrusted"\n',
            PROFILE + 'approval_policy = "on-failure"\n',
            PROFILE + '[approval_policy.granular]\nrules = false\n',
            PROFILE + 'approval_policy = "invalid"\n',
        ]
        for profile in profiles:
            with self.subTest(profile=profile):
                args = ("--agent", "codex", "--config", str(self.config(profile)))
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertIn("Codex configuration diagnostic", markdown.stdout)
                self.assertNotIn(RULE, markdown.stdout)
                report = json.loads(self.run_cli(*args, "--format", "json").stdout)
                self.assert_no_finding(report, RULE)

    # Why: #1297, #1908
    def test_workspace_root_entries_on_either_profile_keep_the_gap_and_writes_only_when_merged(self):
        inherited = CREDENTIAL_SAFE.replace('extends = ":workspace"', 'extends = "base"')
        inherited += '\n[permissions.base]\nextends = ":workspace"\n[permissions.base.filesystem]\n'
        for profile, writes in ((CREDENTIAL_SAFE + '":workspace_roots" = "read"\n', False),
                                (inherited + '":workspace_roots" = { "private" = "deny" }\n', True),
                                (inherited + '":project_roots" = { "private" = "deny" }\n', True),
                                (inherited + '":workspace_roots" = { "." = "read", "private" = "deny" }\n', False),
                                (inherited + '":project_roots" = { "private" = "read" }\n', False)):
            with self.subTest(profile=profile):
                args = ("--agent", "codex", "--config", str(self.config(profile)))
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertEqual(RULE in markdown.stdout, writes)
                item, = [item for item in gap_items(markdown.stdout) if "Not checked: your permission profiles." in item]
                self.assertIn("workspace roots", item)
                report = json.loads(self.run_cli(*args, "--format", "json").stdout)
                if writes:
                    self.assert_finding(report, RULE, "config-1:default_permissions")
                else:
                    self.assert_no_finding(report, RULE)
                self.assertTrue(any("workspace roots" in gap for gap in report["inspection_gaps"]))
